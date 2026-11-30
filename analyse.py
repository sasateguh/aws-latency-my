#!/usr/bin/env python3
"""Summarise data/latensi.jsonl (collect.py: Globalping TCP ping to port 443, four TCP connections per probe, up to 30
probes in Malaysia per measurement, one measurement per target). Writes data/summary.json and prints the tables used in
the article. Standard library only, no network."""
import collections
import json
import pathlib
import statistics as st

D = pathlib.Path(__file__).with_name("data")
REGION = {"ap-southeast-5": "Malaysia", "ap-southeast-1": "Singapore"}
# Probe groups left out, with the reason. Globalping places probes by IP geolocation; this one reports Kuching but reached
# the Malaysia region in 2.8 ms at best, while light in fibre needs more than 7 ms for a round trip from Kuching to the
# peninsula. Its results stay in the data file; they are only kept out of the comparisons.
EXCLUDE = {("TM TECHNOLOGY SERVICES", 4788, "Kuching"): "geolocated to Kuching, but faster than physically possible from there"}
MIN_RESULTS = 8   # per region, for a group or network to be compared


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def verdict(diff):
    return "malaysia_faster" if diff > 2 else ("singapore_faster" if diff < -2 else "within_2ms")


rows = [json.loads(line) for line in (D / "latensi.jsonl").open()]
ok, errors, failed, excluded = [], 0, 0, 0
for r in rows:   # raw field names: sasaran = target, rangkaian = network, bandar = city, hilang = loss %
    if "ralat" in r:
        errors += 1
        continue
    if r.get("avg") is None or (r.get("hilang") or 0) >= 100:
        failed += 1
        continue
    if (r["rangkaian"], r["asn"], r["bandar"]) in EXCLUDE:
        excluded += 1
        continue
    ok.append(dict(r, service=r["sasaran"].split(".")[0].upper(), region=REGION[r["sasaran"].split(".")[1]]))

rounds = sorted({r["ts"] for r in rows})
out = {"rows": len(rows), "valid": len(ok) + excluded, "used": len(ok), "excluded": excluded, "excluded_groups":
       {" / ".join(map(str, k)): v for k, v in EXCLUDE.items()}, "measurement_errors": errors, "failed_probes": failed,
       "rounds": len(rounds), "first": rounds[0], "last": rounds[-1], "networks": len({r["asn"] for r in ok})}

pooled = collections.defaultdict(list)
for r in ok:
    pooled[(r["service"], r["region"])].append(r["avg"])
out["pooled_median_ms"] = {f"{s} {g}": {"n": len(v), "median": round(st.median(v), 1)} for (s, g), v in sorted(pooled.items())}


def compare(key):
    acc = collections.defaultdict(lambda: {"Malaysia": [], "Singapore": []})
    for r in ok:
        acc[key(r)][r["region"]].append(r["avg"])
    res = []
    for k, d in acc.items():
        if len(d["Malaysia"]) >= MIN_RESULTS and len(d["Singapore"]) >= MIN_RESULTS:
            my, sg = round(st.median(d["Malaysia"]), 1), round(st.median(d["Singapore"]), 1)
            res.append({"key": k, "n_my": len(d["Malaysia"]), "n_sg": len(d["Singapore"]), "my_median": my, "sg_median": sg,
                        "sg_minus_my": round(sg - my, 1), "my_p90": round(pct(d["Malaysia"], 0.9), 1),
                        "sg_p90": round(pct(d["Singapore"], 0.9), 1)})
    return sorted(res, key=lambda x: -x["sg_minus_my"])


for service in ("EC2", "S3"):
    groups = compare(lambda r, s=service: (r["rangkaian"], r["asn"], r["bandar"]) if r["service"] == s else None)
    groups = [g for g in groups if g["key"] is not None]
    nets = compare(lambda r, s=service: r["asn"] if r["service"] == s else None)
    nets = [n for n in nets if n["key"] is not None]
    out[service] = {
        "groups": [dict(g, network=g["key"][0], asn=g["key"][1], city=g["key"][2]) for g in groups],
        "group_count": dict(collections.Counter(verdict(g["sg_minus_my"]) for g in groups), total=len(groups)),
        "network_count": dict(collections.Counter(verdict(n["sg_minus_my"]) for n in nets), total=len(nets)),
        "median_of_group_medians": {"Malaysia": round(st.median(g["my_median"] for g in groups), 1),
                                    "Singapore": round(st.median(g["sg_median"] for g in groups), 1)},
        "median_group_difference_sg_minus_my": round(st.median(g["sg_minus_my"] for g in groups), 1),
        "cities_compared": sorted({g["key"][2] for g in groups})}
    for g in out[service]["groups"]:
        del g["key"]

daily = collections.defaultdict(list)
for r in ok:
    if r["service"] == "EC2":
        daily[(r["ts"][:10], r["region"])].append(r["avg"])
out["daily_ec2_median_ms"] = {d: {g: round(st.median(daily[(d, g)]), 1) for g in ("Malaysia", "Singapore") if daily.get((d, g))}
                              for d in sorted({d for d, _ in daily})}
mix = collections.defaultdict(lambda: {"Malaysia": collections.Counter(), "Singapore": collections.Counter()})
for r in rows:
    if r.get("avg") is not None and r["sasaran"].startswith("ec2"):
        mix[r["ts"]][REGION[r["sasaran"].split(".")[1]]][(r["asn"], r["bandar"], r["rangkaian"])] += 1
out["rounds_with_different_probe_mix_ec2"] = sum(m["Malaysia"] != m["Singapore"] for m in mix.values())
# Time of day (round start, Malaysia time = UTC+8) and consumer networks (tagged "eyeball" by Globalping on 30 Nov 2026).
SLOT = {"00:17": "08:17", "06:17": "14:17", "12:17": "20:17", "18:17": "02:17"}
CONSUMER = {4788: "TM", 9534: "Maxis", 9930: "TIME", 38466: "U Mobile"}
tod = collections.defaultdict(list)
for r in ok:
    if r["service"] == "EC2" and r["ts"][11:16] in SLOT:
        tod[(SLOT[r["ts"][11:16]], r["region"])].append(r["avg"])
out["time_of_day_ec2_median_ms_myt"] = {t: {g: round(st.median(tod[(t, g)]), 1) for g in ("Malaysia", "Singapore")}
                                        for t in sorted({t for t, _ in tod})}
cons = [g for g in out["EC2"]["groups"] if g["asn"] in CONSUMER]
out["consumer_networks_ec2"] = {"groups": len(cons), "networks": sorted({CONSUMER[g["asn"]] for g in cons}),
                                "median_of_group_medians": {"Malaysia": round(st.median(g["my_median"] for g in cons), 1),
                                                            "Singapore": round(st.median(g["sg_median"] for g in cons), 1)},
                                "median_group_difference_sg_minus_my": round(st.median(g["sg_minus_my"] for g in cons), 1),
                                "count": dict(collections.Counter(verdict(g["sg_minus_my"]) for g in cons))}
loss = collections.defaultdict(lambda: [0, 0])
for r in ok:
    loss[r["region"]][0] += 1
    loss[r["region"]][1] += (r.get("hilang") or 0) > 0
out["results_with_packet_loss"] = {g: {"results": n, "with_loss": k, "share": round(k / n, 4)} for g, (n, k) in loss.items()}
(D / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")

print({k: out[k] for k in ("rows", "valid", "used", "excluded", "rounds", "first", "last", "networks", "rounds_with_different_probe_mix_ec2")})
print("pooled:", json.dumps(out["pooled_median_ms"]))
for s in ("EC2", "S3"):
    o = out[s]
    print(s, "groups:", o["group_count"], "| networks:", o["network_count"], "| median of group medians:", o["median_of_group_medians"],
          "| cities:", len(o["cities_compared"]))
print("time of day (MYT):", json.dumps(out["time_of_day_ec2_median_ms_myt"]))
print("consumer networks:", json.dumps(out["consumer_networks_ec2"]))
print("packet loss:", json.dumps(out["results_with_packet_loss"]))
for g in out["EC2"]["groups"]:
    print(f'{g["network"][:28]:<28} AS{g["asn"]:<6} {g["city"][:13]:<13} MY {g["my_median"]:>5} SG {g["sg_median"]:>5} '
          f'SG-MY {g["sg_minus_my"]:>5}  n {g["n_my"]}/{g["n_sg"]}')
