"""Tests for collect_v2.py with a fake Globalping API: every target reuses the first measurement's probes, optional parts are
dropped when the hourly allowance is short, and rows carry the probe metadata. No network."""
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import collect_v2 as c  # noqa: E402

PROBE = {"asn": 4788, "network": "TM", "city": "Kuala Lumpur", "latitude": 3.1, "longitude": 101.7,
         "tags": ["eyeball-network", "u-someone:home"]}   # user tags must not be stored


class FakeAPI:
    def __init__(self, remaining):
        self.left, self.posts, self.n = remaining, [], 0

    def __call__(self, method, url, body=None):
        if url.endswith("/limits"):
            return {"rateLimit": {"measurements": {"create": {"remaining": self.left}}}}, {}
        if method == "POST":
            self.n += 1
            self.posts.append(body)
            return {"id": f"m{self.n}"}, {}
        mid = url.rsplit("/", 1)[1]
        kind = self.posts[int(mid[1:]) - 1]["type"]
        result = ({"status": "finished", "resolvedAddress": "1.2.3.4", "stats": {"avg": 5.0, "min": 4.0, "max": 6.0, "loss": 0}}
                  if kind == "ping" else {"status": "finished", "resolvedAddress": "1.2.3.4",   # mtr hop shape, measured 1 Dec 2026
                                          "hops": [{"resolvedAddress": "10.0.0.1", "resolvedHostname": "gw", "asn": [4788],
                                                    "stats": {"avg": 0.5, "loss": 0}, "timings": [{"rtt": 0.5}]},
                                                   {"resolvedAddress": None, "resolvedHostname": None, "asn": [], "stats": {},
                                                    "timings": []}]})
        return {"id": mid, "status": "finished", "results": [{"probe": PROBE, "result": result}]}, {}


class TestCollectV2(unittest.TestCase):
    def go(self, remaining, **kw):
        api = FakeAPI(remaining)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(c, "request", api), mock.patch.object(c.time, "sleep"):
            out = pathlib.Path(tmp) / "v2.jsonl"
            n, skipped = c.run(out, **kw)
            lines = [json.loads(line) for line in out.open()]
        return api, n, skipped, lines

    def test_all_targets_reuse_the_first_probes(self):
        api, n, skipped, lines = self.go(1000, ipv6=True, trace=True)
        self.assertEqual(api.posts[0]["locations"], [{"country": "MY", "limit": 30}])
        v4 = [p for p in api.posts[1:] if p["measurementOptions"].get("ipVersion") != 6]
        self.assertTrue(v4 and all(p["locations"] == "m1" for p in v4))
        self.assertEqual(len(api.posts), 1 + len(c.SAME_PROBES) + len(c.IPV6) + len(c.TRACE))
        self.assertEqual(skipped, [])
        self.assertEqual(lines[-1]["kind"], "round")
        v6 = [(i + 1, p) for i, p in enumerate(api.posts) if p["measurementOptions"].get("ipVersion") == 6]
        self.assertEqual([p["target"] for _, p in v6], [t[0] for t in c.IPV6])
        self.assertEqual(v6[0][1]["locations"], [{"country": "MY", "limit": 30}])      # IPv6: own draw of probes with IPv6
        self.assertEqual(v6[1][1]["locations"], f"m{v6[0][0]}")                         # Singapore over IPv6 reuses that draw
        rows6 = [r for r in lines if r.get("ip_version") == 6]
        self.assertEqual([r["probes_from"] for r in rows6], [None, f"m{v6[0][0]}"])
        self.assertEqual({p["type"] for p in api.posts}, {"ping", "mtr"})

    def test_optional_parts_dropped_when_allowance_is_short(self):
        api, n, skipped, lines = self.go(30 * len(c.SAME_PROBES), ipv6=True, trace=True)
        self.assertEqual(len(api.posts), 1 + len(c.SAME_PROBES))          # the core comparison still runs
        self.assertEqual(len(skipped), len(c.IPV6) + len(c.TRACE))

    def test_rows_carry_probe_metadata(self):
        api, n, skipped, lines = self.go(1000, trace=True)
        ping = [r for r in lines if r.get("kind") == "ping"]
        trace = [r for r in lines if r.get("kind") == "mtr"]
        self.assertEqual({r["region"] for r in ping}, {"ap-southeast-5", "ap-southeast-1", "ap-southeast-3", "ap-southeast-7"})
        self.assertEqual((ping[0]["tags"], ping[0]["address"], ping[0]["avg"], ping[0]["round"]), (["eyeball-network"], "1.2.3.4", 5.0, "m1"))
        self.assertEqual(trace[0]["hops"], [{"address": "10.0.0.1", "host": "gw", "asn": [4788], "loss": 0, "avg": 0.5},
                                            {"address": None, "host": None, "asn": [], "loss": None, "avg": None}])
        self.assertEqual((ping[0]["probes_from"], ping[1]["probes_from"]), (None, "m1"))


if __name__ == "__main__":
    unittest.main()
