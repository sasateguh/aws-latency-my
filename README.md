# Latency from Malaysian networks to AWS Malaysia and Singapore

One week of measurements (22 to 30 November 2026, UTC) from probes in Malaysia to the regional API endpoints of the AWS
Asia Pacific (Malaysia) Region, `ap-southeast-5`, and the Asia Pacific (Singapore) Region, `ap-southeast-1`.

## Method

- [Globalping](https://globalping.io) API, `ping` over TCP to port 443: four TCP connections per probe, each timed until the
  connection is established; up to 30 probes in Malaysia per measurement.
- Targets: `ec2.ap-southeast-5.amazonaws.com`, `ec2.ap-southeast-1.amazonaws.com`, `s3.ap-southeast-5.amazonaws.com`,
  `s3.ap-southeast-1.amazonaws.com`, each a separate measurement.
- Four rounds a day at 00:17, 06:17, 12:17 and 18:17 UTC, after a first round started by hand at 21:15 UTC on 22 November:
  32 rounds, 3,840 probe results, 3,839 valid.

## Files

| File | Content |
|---|---|
| `collect.py` | The collector: one round per run, written to `data/new-run.jsonl` or the file given as the first argument. Same measurement code as the original run; the host's cron housekeeping was removed. |
| `analyse.py` | The summary: pooled medians, medians by network and city and by network, counts, daily medians. Standard library only. |
| `chart.py` | The article's chart from `data/summary.json` (needs matplotlib, e.g. `uvx --with matplotlib python chart.py`). |
| `chart-latency.png` | The chart. |
| `paired.py` | Paired check: the Malaysia endpoint from up to 30 probes, then the Singapore endpoint from the same probes (Globalping `locations` = the first measurement's id). Output `data/paired.jsonl` (run of 30 November 2026). |
| `cover.py`, `cover.png` | The article's cover image (no text) from `data/summary.json`. |
| `data/latensi.jsonl` | One line per probe result: `ts` (round start, UTC), `sasaran` (target), `asn`, `rangkaian` (network name as reported by Globalping), `bandar` (city), `avg` and `min` (ms), `hilang` (packet loss, %). The network name of AS219206 is replaced by its registry handle, because the name Globalping reports for it is a private person's name. |
| `data/summary.json` | Output of `analyse.py`. |

Run `python3 analyse.py` to rebuild `data/summary.json` and print the tables.

## Limits

On 30 November Globalping listed 41 probes in Malaysia: 22 tagged as data-centre networks and 19 as consumer internet
providers; none runs on a phone. The targets are regional API endpoints, not instances in a VPC. Each target was measured
separately, so the probe mix differs between targets (19 of 32 rounds for EC2); results are compared by network and city with
at least eight results per region. One TM probe geolocated to Kuching is left out of the comparisons (see `EXCLUDE` in
`analyse.py`): it reached the Malaysia region in 2.8 ms, faster than physically possible from Kuching. Resolved IP addresses
were not stored.

## Licence

Code: MIT. Data: CC BY 4.0. Measurements made through the Globalping API.
