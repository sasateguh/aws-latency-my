"""Tests for analyse.py: the committed summary reproduces from the committed data, and the rules (exclusion, minimum
results, differences from shown medians, the 2 ms band, same-probe pairs) behave as documented. No network."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import analyse  # noqa: E402


def row(region, avg, net="Net", asn=1, city="Kuala Lumpur", ts="2026-11-23T00:17:03+00:00", service="ec2", loss=0):
    return {"ts": ts, "sasaran": f"{service}.{region}.amazonaws.com", "asn": asn, "rangkaian": net, "bandar": city,
            "avg": avg, "min": avg, "hilang": loss}


class TestCommittedSummary(unittest.TestCase):
    def test_summary_reproduces(self):
        out = analyse.summarise(analyse.load(ROOT / "data" / "latensi.jsonl"))
        paired = analyse.summarise_paired(analyse.load(ROOT / "data" / "paired.jsonl"))
        if paired:
            out["paired_ec2"] = paired
        committed = json.loads((ROOT / "data" / "summary.json").read_text())
        self.assertEqual(out, committed)


class TestRules(unittest.TestCase):
    def test_percentile(self):
        self.assertEqual(analyse.pct([5, 1, 3, 2, 4], 0.9), 5)
        self.assertEqual(analyse.pct([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.5), 5)   # index round(4.5) = 4: Python rounds half to even

    def test_verdict_band(self):
        self.assertEqual([analyse.verdict(d) for d in (2.1, 2.0, -2.0, -2.1)],
                         ["malaysia_faster", "within_2ms", "within_2ms", "singapore_faster"])

    def test_groups_need_eight_results_and_use_shown_medians(self):
        rows = [row("ap-southeast-5", 5.04) for _ in range(8)] + [row("ap-southeast-1", 11.06) for _ in range(8)]
        rows += [row("ap-southeast-5", 1.0, net="Few") for _ in range(7)] + [row("ap-southeast-1", 9.0, net="Few") for _ in range(8)]
        groups = analyse.compare(analyse.clean(rows)[0], lambda r: r["rangkaian"])
        self.assertEqual([g["key"] for g in groups], ["Net"])            # "Few" has only 7 results to Malaysia
        self.assertEqual((groups[0]["my_median"], groups[0]["sg_median"], groups[0]["sg_minus_my"]), (5.0, 11.1, 6.1))

    def test_excluded_group_is_counted_not_compared(self):
        net, asn, city = next(iter(analyse.EXCLUDE))
        rows = [row("ap-southeast-5", 2.8, net=net, asn=asn, city=city), row("ap-southeast-5", None), row("ap-southeast-1", 9.0)]
        ok, errors, failed, excluded = analyse.clean(rows)
        self.assertEqual((len(ok), failed, excluded), (1, 1, 1))

    def test_paired_differences_by_probe_type(self):
        base = {"ts": "t", "asn": 1, "network": "N", "city": "C", "latitude": 1, "longitude": 1, "loss_ma": 0, "loss_si": 0}
        rows = [dict(base, latitude=i, avg_ma=5.0, avg_si=11.0, tags=["eyeball-network"]) for i in range(3)]
        rows += [dict(base, latitude=9, avg_ma=8.0, avg_si=3.5, tags=["datacenter-network"]), dict(base, avg_ma=None, avg_si=4.0)]
        p = analyse.summarise_paired(rows)
        self.assertEqual((p["pairs"], p["probe_locations"], p["median_difference_sg_minus_my"]), (4, 4, 6.0))
        self.assertEqual(p["by_probe_type"]["consumer"]["count"], {"malaysia_faster": 3})
        self.assertEqual(p["by_probe_type"]["data_centre"]["count"], {"singapore_faster": 1})
        self.assertEqual([(n["asn"], n["pairs"], n["median_difference"]) for n in p["by_network"]], [(1, 4, 6.0)])

    def test_paired_counts_probes_per_round_and_two_probes_at_one_location(self):
        base = {"asn": 1, "network": "N", "city": "C", "latitude": 1, "longitude": 1, "loss_ma": 0, "loss_si": 0,
                "avg_ma": 5.0, "avg_si": 11.0, "min_ma": 4.9, "min_si": 10.9}
        rows = [dict(base, ts="a"), dict(base, ts="a", avg_ma=5.2), dict(base, ts="b")]   # round a: two probes share a location
        p = analyse.summarise_paired(rows)
        self.assertEqual((p["pairs_per_round"], p["probe_locations"], p["distinct_probes_at_least"]), ([2, 1], 1, 2))

    def test_retried_connection_counted_and_fastest_connection_reported(self):
        base = {"ts": "t", "asn": 7, "network": "N", "city": "C", "latitude": 1, "longitude": 1, "loss_ma": 0, "loss_si": 0}
        rows = [dict(base, latitude=i, avg_ma=275.0, min_ma=20.0, avg_si=30.0, min_si=27.0) for i in range(3)]
        rows.append(dict(base, latitude=9, avg_ma=21.0, min_ma=20.5, avg_si=29.0, min_si=28.0))
        p = analyse.summarise_paired(rows)
        net = p["by_network"][0]
        self.assertEqual((p["pairs_with_retried_connection"], net["median_difference"], net["median_difference_fastest"]),
                         (3, -245.0, 7.0))
        week = [row("ap-southeast-5", 270.0), row("ap-southeast-5", 6.0, loss=25), row("ap-southeast-5", 6.0),
                row("ap-southeast-1", 11.0)]
        week[0]["min"] = 20.0
        bad = analyse.failed_or_retried(analyse.clean(week)[0])
        self.assertEqual((bad["Malaysia"]["failed"], bad["Malaysia"]["retried"], bad["Malaysia"]["share"]), (1, 1, 0.6667))

    def test_consumer_list_matches_globalping_tags_in_paired_data(self):
        tagged = {r["asn"] for r in analyse.load(ROOT / "data" / "paired.jsonl") if "eyeball-network" in (r.get("tags") or [])}
        self.assertEqual(set(analyse.CONSUMER), tagged)


if __name__ == "__main__":
    unittest.main()
