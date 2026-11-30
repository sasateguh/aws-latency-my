#!/usr/bin/env python3
"""Paired check: measure the Malaysia EC2 endpoint from up to 30 probes in Malaysia, then the Singapore endpoint from the SAME
probes (Globalping `locations` = the first measurement's id). Appends to the output file, which defaults to
data/paired-new.jsonl so that the published data/paired.jsonl is never changed by accident.

Usage: python3 paired.py [rounds] [minutes between rounds] [output file]

Globalping returns the reused probes in the same order (checked 1 December 2026), so the n-th result for a probe identity on
the Singapore side is paired with the n-th result for that identity on the Malaysia side. Two probes that share network, city
and coordinates therefore stay two rows. Standard library only.
"""
import collections
import datetime
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

API = "https://api.globalping.io/v1/measurements"
HDR = {"Content-Type": "application/json", "User-Agent": "aws-latency-my/1.0 (+https://github.com/sasateguh/aws-latency-my)"}
OPTS = {"packets": 4, "protocol": "TCP", "port": 443}
DEFAULT_OUT = pathlib.Path(__file__).with_name("data") / "paired-new.jsonl"


def post(body, wait_max_s=3600, sleep=time.sleep):
    """POST a measurement; on HTTP 429 wait until the allowance resets (Globalping sends X-RateLimit-Reset in seconds)."""
    waited = 0
    while True:
        try:
            req = urllib.request.Request(API, json.dumps(body).encode(), HDR)
            return json.load(urllib.request.urlopen(req, timeout=30))["id"]
        except urllib.error.HTTPError as e:
            if e.code != 429 or waited >= wait_max_s:
                raise
            pause = min(int(e.headers.get("Retry-After") or e.headers.get("X-RateLimit-Reset") or 60) + 1, wait_max_s - waited)
            sleep(pause)
            waited += pause


def wait(mid):
    for _ in range(60):
        time.sleep(3)
        d = json.load(urllib.request.urlopen(urllib.request.Request(f"{API}/{mid}", headers=HDR), timeout=30))
        if d["status"] == "finished":
            return d
    raise TimeoutError(mid)


def identity(probe):
    """What the stored row knows about a probe. User tags (`u-*`) can carry personal handles, so only system tags are kept."""
    return (probe.get("asn"), probe.get("city"), probe.get("network"), probe.get("latitude"), probe.get("longitude"),
            tuple(t for t in probe.get("tags") or [] if not t.startswith("u-")))


def side(result):
    s = result.get("stats") or {}
    return {"avg": s.get("avg"), "min": s.get("min"), "loss": s.get("loss"), "address": result.get("resolvedAddress")}


def pair(a, b):
    """[(identity, Malaysia side, Singapore side)] for two finished measurements over the same probes, matched by order."""
    queues = collections.defaultdict(collections.deque)
    for x in b["results"]:
        queues[identity(x["probe"])].append(side(x["result"]))
    out = []
    for x in a["results"]:
        k = identity(x["probe"])
        out.append((k, side(x["result"]), queues[k].popleft() if queues[k] else {}))
    return out


def rows(ts, a, b):
    out = []
    for (asn, city, net, lat, lon, tags), ma, si in pair(a, b):
        out.append({"ts": ts, "measurement_my": a["id"], "measurement_sg": b["id"], "asn": asn, "city": city, "network": net,
                    "latitude": lat, "longitude": lon, "tags": list(tags),
                    **{f"{k}_{s}": v.get(k) for s, v in (("ma", ma), ("si", si)) for k in ("avg", "min", "loss", "address")}})
    return out


def main(argv):
    rounds = int(argv[1]) if len(argv) > 1 else 4
    gap = float(argv[2]) if len(argv) > 2 else 15
    out = pathlib.Path(argv[3]) if len(argv) > 3 else DEFAULT_OUT
    for n in range(rounds):
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        a = wait(post({"type": "ping", "target": "ec2.ap-southeast-5.amazonaws.com",
                       "locations": [{"country": "MY", "limit": 30}], "measurementOptions": OPTS}))
        b = wait(post({"type": "ping", "target": "ec2.ap-southeast-1.amazonaws.com", "locations": a["id"], "measurementOptions": OPTS}))
        new = rows(ts, a, b)
        with out.open("a") as f:
            for r in new:
                f.write(json.dumps(r) + "\n")
        print(ts, "round", n + 1, "probes", len(new), "->", out, flush=True)
        if n + 1 < rounds:
            time.sleep(gap * 60)


if __name__ == "__main__":
    main(sys.argv)
