#!/usr/bin/env python3
"""Collect latency from probes in Malaysia to AWS ap-southeast-5 (Malaysia) and ap-southeast-1 (Singapore) API endpoints
through the Globalping API; appends one round to the output file. Run four times a day (the original ran from cron 00/06/12/18:17 UTC).
Same measurement code as the run of 22-30 Nov 2026; only the host-specific cron housekeeping was removed."""
import json, time, urllib.request, pathlib, datetime
SASARAN = ["ec2.ap-southeast-5.amazonaws.com", "ec2.ap-southeast-1.amazonaws.com",
           "s3.ap-southeast-5.amazonaws.com", "s3.ap-southeast-1.amazonaws.com"]
import sys
# Output file: first argument, else data/new-run.jsonl (the published data/latensi.jsonl is never appended to).
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("data") / "new-run.jsonl"
def ukur(t):
    body = json.dumps({"type": "ping", "target": t, "locations": [{"country": "MY", "limit": 30}],
                       "measurementOptions": {"packets": 4, "protocol": "TCP", "port": 443}}).encode()
    req = urllib.request.Request("https://api.globalping.io/v1/measurements", body, {"Content-Type": "application/json"})
    mid = json.load(urllib.request.urlopen(req, timeout=30))["id"]
    for _ in range(40):
        time.sleep(3)
        d = json.load(urllib.request.urlopen(f"https://api.globalping.io/v1/measurements/{mid}", timeout=30))
        if d["status"] == "finished":
            return d
    raise TimeoutError(t)
OUT.parent.mkdir(exist_ok=True)
ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
with OUT.open("a") as f:
    for t in SASARAN:
        try:
            d = ukur(t)
        except Exception as e:
            f.write(json.dumps({"ts": ts, "sasaran": t, "ralat": str(e)}) + "\n"); continue
        for x in d["results"]:
            p, s = x["probe"], x["result"].get("stats", {})
            f.write(json.dumps({"ts": ts, "sasaran": t, "asn": p["asn"], "rangkaian": p["network"], "bandar": p["city"],
                                "avg": s.get("avg"), "min": s.get("min"), "hilang": s.get("loss")}) + "\n")
