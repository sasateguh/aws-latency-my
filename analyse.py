#!/usr/bin/env python3
"""Summarise the measurements in data/ and write data/summary.json (standard library only, no network).

- data/latensi.jsonl (collect.py): one week, four rounds a day, each target a separate Globalping measurement of up to 30
  probes in Malaysia; TCP ping to port 443, four TCP connections per probe.
- data/paired.jsonl (paired.py, optional): the Singapore endpoint measured from the same probes as the Malaysia endpoint.

Run `python3 analyse.py` to rebuild data/summary.json and print the tables used in the article.
"""
import collections
import json
import pathlib
import statistics as st

D = pathlib.Path(__file__).with_name("data")
REGION = {"ap-southeast-5": "Malaysia", "ap-southeast-1": "Singapore"}
# Probe groups left out of the comparisons, with the reason. Globalping places probes by IP geolocation; this one reports
# Kuching but reached the Malaysia region in 2.8 ms at best, while light in fibre needs more than 7 ms for a round trip from
# Kuching to the peninsula. Its results stay in the data file.
EXCLUDE = {("TM TECHNOLOGY SERVICES", 4788, "Kuching"): "geolocated to Kuching, but faster than physically possible from there"}
MIN_RESULTS = 8          # per region, for a group or network to be compared
NEAR_MS = 2              # differences within this many ms count as "about the same"
SLOT = {"00:17": "08:17", "06:17": "14:17", "12:17": "20:17", "18:17": "02:17"}   # round start UTC -> Malaysia time
CONSUMER = {4788: "TM", 9534: "Maxis", 9930: "TIME", 38466: "U Mobile"}           # tagged "eyeball" by Globalping, 30 Nov 2026


def pct(xs, q):
    """Nearest-rank percentile."""
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def verdict(diff):
    return "malaysia_faster" if diff > NEAR_MS else ("singapore_faster" if diff < -NEAR_MS else "within_2ms")


def load(path):
    return [json.loads(line) for line in path.open()] if path.exists() else []


def clean(rows):
    """Valid results outside EXCLUDE, with service and region added; also the counts of what was dropped."""
    ok, errors, failed, excluded = [], 0, 0, 0
    for r in rows:   # raw field names: sasaran = target, rangkaian = network, bandar = city, hilang = loss %
        if "ralat" in r:
            errors += 1
        elif r.get("avg") is None or (r.get("hilang") or 0) >= 100:
            failed += 1
        elif (r["rangkaian"], r["asn"], r["bandar"]) in EXCLUDE:
            excluded += 1
        else:
            ok.append(dict(r, service=r["sasaran"].split(".")[0].upper(), region=REGION[r["sasaran"].split(".")[1]]))
    return ok, errors, failed, excluded


def compare(ok, key):
    """Median per key and region; keys with at least MIN_RESULTS results on both sides; differences from shown medians."""
    acc = collections.defaultdict(lambda: {"Malaysia": [], "Singapore": []})
    for r in ok:
        k = key(r)
        if k is not None:
            acc[k][r["region"]].append(r["avg"])
    res = []
    for k, d in acc.items():
        if len(d["Malaysia"]) >= MIN_RESULTS and len(d["Singapore"]) >= MIN_RESULTS:
            my, sg = round(st.median(d["Malaysia"]), 1), round(st.median(d["Singapore"]), 1)
            res.append({"key": k, "n_my": len(d["Malaysia"]), "n_sg": len(d["Singapore"]), "my_median": my, "sg_median": sg,
                        "sg_minus_my": round(sg - my, 1), "my_p90": round(pct(d["Malaysia"], 0.9), 1),
                        "sg_p90": round(pct(d["Singapore"], 0.9), 1)})
    return sorted(res, key=lambda x: -x["sg_minus_my"])


def summarise(rows):
    ok, errors, failed, excluded = clean(rows)
    rounds = sorted({r["ts"] for r in rows})
    out = {"rows": len(rows), "valid": len(ok) + excluded, "used": len(ok), "excluded": excluded, "excluded_groups":
           {" / ".join(map(str, k)): v for k, v in EXCLUDE.items()}, "measurement_errors": errors, "failed_probes": failed,
           "rounds": len(rounds), "first": rounds[0], "last": rounds[-1], "networks": len({r["asn"] for r in ok})}

    pooled = collections.defaultdict(list)
    for r in ok:
        pooled[(r["service"], r["region"])].append(r["avg"])
    out["pooled_median_ms"] = {f"{s} {g}": {"n": len(v), "median": round(st.median(v), 1)} for (s, g), v in sorted(pooled.items())}

    for service in ("EC2", "S3"):
        groups = compare(ok, lambda r, s=service: (r["rangkaian"], r["asn"], r["bandar"]) if r["service"] == s else None)
        nets = compare(ok, lambda r, s=service: r["asn"] if r["service"] == s else None)
        out[service] = {
            "groups": [dict({k: v for k, v in g.items() if k != "key"}, network=g["key"][0], asn=g["key"][1], city=g["key"][2])
                       for g in groups],
            "group_count": dict(collections.Counter(verdict(g["sg_minus_my"]) for g in groups), total=len(groups)),
            "network_count": dict(collections.Counter(verdict(n["sg_minus_my"]) for n in nets), total=len(nets)),
            "median_of_group_medians": {"Malaysia": round(st.median(g["my_median"] for g in groups), 1),
                                        "Singapore": round(st.median(g["sg_median"] for g in groups), 1)},
            "median_group_difference_sg_minus_my": round(st.median(g["sg_minus_my"] for g in groups), 1),
            "cities_compared": sorted({g["key"][2] for g in groups})}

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
    return out


def summarise_paired(rows):
    """Same-probe pairs: Singapore minus Malaysia average round trip for every probe that answered both measurements."""
    pairs = [r for r in rows if r.get("avg_ma") is not None and r.get("avg_si") is not None
             and (r.get("loss_ma") or 0) < 100 and (r.get("loss_si") or 0) < 100
             and (r.get("network"), r.get("asn"), r.get("city")) not in EXCLUDE]
    if not pairs:
        return None
    diffs = [round(r["avg_si"], 1) - round(r["avg_ma"], 1) for r in pairs]
    by_tag = collections.defaultdict(list)
    for r, d in zip(pairs, diffs):
        kind = "consumer" if any(t.startswith("eyeball") for t in r.get("tags") or []) else (
            "data_centre" if any(t.startswith("datacenter") for t in r.get("tags") or []) else "untagged")
        by_tag[kind].append(d)
    return {"rounds": len({r["ts"] for r in rows}), "pairs": len(pairs), "probes": len({(r["asn"], r["city"], r["latitude"], r["longitude"])
                                                                                       for r in pairs}),
            "median_difference_sg_minus_my": round(st.median(diffs), 1),
            "count": dict(collections.Counter(verdict(d) for d in diffs)),
            "by_probe_type": {k: {"pairs": len(v), "median_difference": round(st.median(v), 1),
                                  "count": dict(collections.Counter(verdict(d) for d in v))} for k, v in sorted(by_tag.items())}}


def main():
    out = summarise(load(D / "latensi.jsonl"))
    paired = summarise_paired(load(D / "paired.jsonl"))
    if paired:
        out["paired_ec2"] = paired
    (D / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print({k: out[k] for k in ("rows", "valid", "used", "excluded", "rounds", "first", "last", "networks",
                               "rounds_with_different_probe_mix_ec2")})
    print("pooled:", json.dumps(out["pooled_median_ms"]))
    for s in ("EC2", "S3"):
        o = out[s]
        print(s, "groups:", o["group_count"], "| networks:", o["network_count"], "| median of group medians:",
              o["median_of_group_medians"], "| cities:", len(o["cities_compared"]))
    print("time of day (MYT):", json.dumps(out["time_of_day_ec2_median_ms_myt"]))
    print("consumer networks:", json.dumps(out["consumer_networks_ec2"]))
    print("packet loss:", json.dumps(out["results_with_packet_loss"]))
    if paired:
        print("paired:", json.dumps(paired))
    for g in out["EC2"]["groups"]:
        print(f'{g["network"][:28]:<28} AS{g["asn"]:<6} {g["city"][:13]:<13} MY {g["my_median"]:>5} SG {g["sg_median"]:>5} '
              f'SG-MY {g["sg_minus_my"]:>5}  n {g["n_my"]}/{g["n_sg"]}')


if __name__ == "__main__":
    main()
