"""Tests for paired.py: probes are matched by order, two probes at one location stay two rows, user tags are never stored, the
default output is not the published file, and a rate-limited request waits for the reset header. No network."""
import io
import pathlib
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import paired  # noqa: E402

TERABIX = {"asn": 137552, "network": "Terabix", "city": "Johor Bahru", "latitude": 1.46, "longitude": 103.76,
           "tags": ["datacenter-network", "u-someone:home"]}


def res(avg, mn, addr="203.0.113.1"):
    return {"stats": {"avg": avg, "min": mn, "loss": 0}, "resolvedAddress": addr}


class TestPairing(unittest.TestCase):
    def test_two_probes_at_one_location_stay_two_rows_matched_by_order(self):
        a = {"id": "ma", "results": [{"probe": TERABIX, "result": res(7.94, 7.9)}, {"probe": TERABIX, "result": res(8.20, 8.1)}]}
        b = {"id": "sg", "results": [{"probe": TERABIX, "result": res(3.4, 3.3)}, {"probe": TERABIX, "result": res(3.9, 3.8)}]}
        out = paired.rows("t", a, b)
        self.assertEqual([(r["avg_ma"], r["avg_si"]) for r in out], [(7.94, 3.4), (8.20, 3.9)])
        self.assertEqual(out[0]["tags"], ["datacenter-network"])          # user tag dropped
        self.assertNotIn("u-someone:home", str(out))

    def test_probe_missing_on_one_side_keeps_the_malaysia_row(self):
        a = {"id": "ma", "results": [{"probe": TERABIX, "result": res(8.0, 7.9)}]}
        out = paired.rows("t", a, {"id": "sg", "results": []})
        self.assertEqual((out[0]["avg_ma"], out[0]["avg_si"]), (8.0, None))

    def test_default_output_is_not_the_published_file(self):
        self.assertNotEqual(paired.DEFAULT_OUT.name, "paired.jsonl")

    def test_rate_limit_waits_for_the_reset_header(self):
        err = urllib.error.HTTPError(paired.API, 429, "Too Many Requests", {"X-RateLimit-Reset": "120"}, io.BytesIO(b""))
        slept = []
        with mock.patch("urllib.request.urlopen", side_effect=[err, io.BytesIO(b'{"id": "m1"}')]):
            self.assertEqual(paired.post({"type": "ping"}, sleep=slept.append), "m1")
        self.assertEqual(slept, [121])


if __name__ == "__main__":
    unittest.main()
