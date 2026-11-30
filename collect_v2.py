#!/usr/bin/env python3
"""Collector v2: one paired round from probes in Malaysia to AWS regional API endpoints, through the Globalping API.

The first measurement picks up to 30 probes in Malaysia (EC2 endpoint of the Malaysia region); every other IPv4 target in the
round reuses exactly those probes (`locations` = the first measurement's id), so all regions are compared from the same probes.
The IPv6 pair draws its own probes in Malaysia with IPv6 (Globalping does not filter reused probes by IP version), and the
Singapore side reuses that draw. Each output line is one probe and one target, with the probe's tags and coordinates, the
resolved address, the Globalping measurement id and `probes_from`, the measurement whose probes were reused (null = own draw).
Globalping returns reused probes in the same order (checked 1 December 2026).

  python3 collect_v2.py OUTPUT.jsonl            EC2 in Malaysia, Singapore, Jakarta and Bangkok + S3 in Malaysia and Singapore
  python3 collect_v2.py OUTPUT.jsonl --ipv6     also the dual-stack EC2 endpoints of Malaysia and Singapore over IPv6
  python3 collect_v2.py OUTPUT.jsonl --trace    also one mtr per probe to the Malaysia and Singapore EC2 endpoints (per-hop
                                                ASN, loss and average; Globalping traceroute hops carry no ASN)

Optional parts are skipped (and logged in the line `skipped`) when Globalping's hourly allowance would not cover them.
Standard library only.
"""
import argparse
import datetime
import json
import pathlib
import time
import urllib.error
import urllib.request

API = "https://api.globalping.io/v1/measurements"
HDR = {"Content-Type": "application/json", "User-Agent": "aws-latency-my/2.0 (+https://github.com/sasateguh/aws-latency-my)"}
PING = {"packets": 4, "protocol": "TCP", "port": 443}
FIRST = ("ec2.ap-southeast-5.amazonaws.com", "ec2", "ap-southeast-5", 4)
SAME_PROBES = [("ec2.ap-southeast-1.amazonaws.com", "ec2", "ap-southeast-1", 4),
               ("ec2.ap-southeast-3.amazonaws.com", "ec2", "ap-southeast-3", 4),
               ("ec2.ap-southeast-7.amazonaws.com", "ec2", "ap-southeast-7", 4),
               ("s3.ap-southeast-5.amazonaws.com", "s3", "ap-southeast-5", 4),
               ("s3.ap-southeast-1.amazonaws.com", "s3", "ap-southeast-1", 4)]
IPV6 = [("ec2.ap-southeast-5.api.aws", "ec2", "ap-southeast-5", 6), ("ec2.ap-southeast-1.api.aws", "ec2", "ap-southeast-1", 6)]
TRACE = [("ec2.ap-southeast-5.amazonaws.com", "ec2", "ap-southeast-5", 4), ("ec2.ap-southeast-1.amazonaws.com", "ec2", "ap-southeast-1", 4)]
TRACE_KIND = "mtr"
PROBES = 30


def request(method, url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, HDR, method=method)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r), r.headers


def create(body, wait_max_s=900):
    """POST a measurement; on HTTP 429 wait for the reset (Globalping sends X-RateLimit-Reset in seconds; at most wait_max_s)."""
    waited = 0
    while True:
        try:
            data, _ = request("POST", API, body)
            return data["id"]
        except urllib.error.HTTPError as e:
            if e.code != 429 or waited >= wait_max_s:
                raise
            pause = min(int(e.headers.get("Retry-After") or e.headers.get("X-RateLimit-Reset") or 60) + 1, wait_max_s - waited)
            time.sleep(pause)
            waited += pause


def finished(mid):
    for _ in range(80):
        time.sleep(3)
        data, _ = request("GET", f"{API}/{mid}")
        if data["status"] == "finished":
            return data
    raise TimeoutError(mid)


def remaining():
    try:
        data, _ = request("GET", "https://api.globalping.io/v1/limits")
        return data["rateLimit"]["measurements"]["create"]["remaining"]
    except Exception:  # noqa: BLE001 - unknown allowance: treat as none left for optional parts
        return 0


def system_tags(probe):
    """Globalping system tags only (such as eyeball-network): user tags start with "u-" and can carry personal handles."""
    return [t for t in probe.get("tags") or [] if not t.startswith("u-")]


def rows_from(measurement, kind, target, service, region, ip_version, ts, round_id, probes_from=None):
    """One output row per probe result of a finished Globalping measurement."""
    out = []
    for x in measurement.get("results", []):
        p, res = x.get("probe", {}), x.get("result", {})
        row = {"ts": ts, "round": round_id, "kind": kind, "target": target, "service": service, "region": region,
               "ip_version": ip_version, "measurement": measurement.get("id"), "probes_from": probes_from, "asn": p.get("asn"),
               "network": p.get("network"), "city": p.get("city"), "latitude": p.get("latitude"),
               "longitude": p.get("longitude"), "tags": system_tags(p), "status": res.get("status"),
               "address": res.get("resolvedAddress")}
        if kind == "ping":
            s = res.get("stats") or {}
            row.update(avg=s.get("avg"), min=s.get("min"), max=s.get("max"), loss=s.get("loss"))
        else:
            row["hops"] = [{"address": h.get("resolvedAddress"), "host": h.get("resolvedHostname"), "asn": h.get("asn") or [],
                            "loss": (h.get("stats") or {}).get("loss"), "avg": (h.get("stats") or {}).get("avg")}
                           for h in res.get("hops") or []]
        out.append(row)
    return out


def body(kind, target, ip_version, locations):
    b = {"type": kind, "target": target, "locations": locations}
    if kind == "ping":
        b["measurementOptions"] = dict(PING, ipVersion=ip_version) if ip_version == 6 else dict(PING)
    else:
        b["measurementOptions"] = {"protocol": "TCP", "port": 443, "packets": 3}
        if ip_version == 6:
            b["measurementOptions"]["ipVersion"] = 6
    return b


def run(out, ipv6=False, trace=False, now=None):
    ts = (now or datetime.datetime.now(datetime.timezone.utc)).isoformat(timespec="seconds")
    first = finished(create(body("ping", FIRST[0], 4, [{"country": "MY", "limit": PROBES}])))
    rows = rows_from(first, "ping", *FIRST, ts, first["id"])
    plan = [("ping", t) for t in SAME_PROBES]
    skipped = []
    for flag, kind, targets in ((ipv6, "ping", IPV6), (trace, TRACE_KIND, TRACE)):
        if flag:
            plan += [(kind, t) for t in targets]
    need = PROBES * len(plan)
    if remaining() < need:   # keep the core comparison; drop optional parts first
        for kind, t in list(plan):
            if t in IPV6 or kind == TRACE_KIND:
                plan.remove((kind, t))
                skipped.append(f"{kind}:{t[0]}")
    v6_draw = None
    for kind, t in plan:
        target, service, region, ipv = t
        if t == IPV6[0]:
            locations, source = [{"country": "MY", "limit": PROBES}], None   # own draw: probes in Malaysia with IPv6
        elif t in IPV6:
            if v6_draw is None:
                skipped.append(f"{kind}:{target}:no-ipv6-draw")
                continue
            locations = source = v6_draw
        else:
            locations = source = first["id"]
        try:
            m = finished(create(body(kind, target, ipv, locations)))
            if t == IPV6[0]:
                v6_draw = m["id"]
            rows += rows_from(m, kind, target, service, region, ipv, ts, first["id"], source)
        except Exception as e:  # noqa: BLE001 - record the failure, keep the rest of the round
            skipped.append(f"{kind}:{target}:{type(e).__name__}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        f.write(json.dumps({"ts": ts, "round": first["id"], "kind": "round", "rows": len(rows), "skipped": skipped}) + "\n")
    return len(rows), skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("output", type=pathlib.Path)
    ap.add_argument("--ipv6", action="store_true")
    ap.add_argument("--trace", action="store_true")
    a = ap.parse_args()
    n, skipped = run(a.output, a.ipv6, a.trace)
    print(f"{n} rows" + (f", skipped: {', '.join(skipped)}" if skipped else ""))


if __name__ == "__main__":
    main()
