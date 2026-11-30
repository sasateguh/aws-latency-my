#!/usr/bin/env python3
"""Paired check: measure the Malaysia EC2 endpoint from up to 30 probes in Malaysia, then the Singapore endpoint from the SAME
probes (Globalping `locations` = the first measurement's id). Appends to the output file (default data/paired.jsonl).
Usage: python3 paired.py [rounds] [minutes between rounds] [output file]"""
import datetime
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

API = "https://api.globalping.io/v1/measurements"
HDR = {"Content-Type": "application/json", "User-Agent": "aws-latency-my/1.0"}
OPTS = {"packets": 4, "protocol": "TCP", "port": 443}


def post(body):
    for _ in range(6):
        try:
            req = urllib.request.Request(API, json.dumps(body).encode(), HDR)
            return json.load(urllib.request.urlopen(req, timeout=30))["id"]
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 120))
    raise RuntimeError("rate limited")


def wait(mid):
    for _ in range(60):
        time.sleep(3)
        d = json.load(urllib.request.urlopen(urllib.request.Request(f"{API}/{mid}", headers=HDR), timeout=30))
        if d["status"] == "finished":
            return d
    raise TimeoutError(mid)


rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 4
gap = float(sys.argv[2]) if len(sys.argv) > 2 else 15
out = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else pathlib.Path(__file__).with_name("data") / "paired.jsonl"
for n in range(rounds):
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    a = wait(post({"type": "ping", "target": "ec2.ap-southeast-5.amazonaws.com",
                   "locations": [{"country": "MY", "limit": 30}], "measurementOptions": OPTS}))
    b = wait(post({"type": "ping", "target": "ec2.ap-southeast-1.amazonaws.com", "locations": a["id"], "measurementOptions": OPTS}))
    by_probe = {}
    for side, d in (("Malaysia", a), ("Singapore", b)):
        for x in d["results"]:
            p, s = x["probe"], x["result"].get("stats", {})
            key = (p.get("asn"), p.get("city"), p.get("network"), p.get("latitude"), p.get("longitude"),
                   tuple(t for t in p.get("tags") or [] if not t.startswith("u-")))   # drop user tags: may be personal handles
            by_probe.setdefault(key, {})[side] = {"avg": s.get("avg"), "min": s.get("min"), "loss": s.get("loss"),
                                                  "address": x["result"].get("resolvedAddress")}
    with out.open("a") as f:
        for (asn, city, net, lat, lon, tags), v in by_probe.items():
            f.write(json.dumps({"ts": ts, "measurement_my": a["id"], "measurement_sg": b["id"], "asn": asn, "city": city,
                                "network": net, "latitude": lat, "longitude": lon, "tags": list(tags), **{
                                    f"{k}_{s[:2].lower()}": v.get(s, {}).get(k) for s in ("Malaysia", "Singapore")
                                    for k in ("avg", "min", "loss", "address")}}) + "\n")
    print(ts, "round", n + 1, "probes", len(by_probe), flush=True)
    if n + 1 < rounds:
        time.sleep(gap * 60)
