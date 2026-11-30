# Changelog

## 1.0.1 (2026-12-01)

Corrections after a second independent review. The measurement files are unchanged; `data/summary.json` gains fields.

- Paired check: 27 or 28 probes a round and at least 32 different probes (not "the same 27 probes"); TM's paired median is
  5.9 ms with the mislocated probe left out (1.0.0 said 6.0). Per network and per network-and-city paired medians are now
  computed by `analyse.py` and tested, with the medians of both regions and a median from the fastest connection.
- Two groups did not match the week in the paired check, and the README now says so: IP ServerOne in Kuching (its route to
  Singapore became shorter on 30 November) and DiGi (three retried connections of about a second).
- "5 to 7 ms faster" is now "about 6 ms faster (5.6 to 7.5 ms)" for the 11 networks faster to Malaysia (EC2); S3 ranges added.
- Consumer networks follow Globalping's `eyeball-network` tag, which adds DiGi: 10 of 11 groups faster, median 5.8 ms.
- Failed or retried connections replace "packet loss": 0.75% of results to Malaysia and 0.38% to Singapore.
- `paired.py` matches the two sides by order, so two probes at one location are no longer merged, and it writes to
  `data/paired-new.jsonl` by default instead of the published file. Rate limits wait for `X-RateLimit-Reset`.
- `collect_v2.py`: one mtr per probe instead of traceroute (Globalping traceroute hops carry no ASN), and the IPv6 pair draws
  its own probes with IPv6; rows record `probes_from`. The December run starts on 1 December 2026 (UTC).
- Chart headline, citation abstract and Zenodo description use the corrected figures; `CITATION.cff` lists both licences.

## 1.0.0 (2026-11-30)

- First release: one week of measurements, 22 to 30 November 2026 (32 rounds, 3,840 probe results), from Globalping probes in
  Malaysia to the EC2 and S3 API endpoints of `ap-southeast-5` (Malaysia) and `ap-southeast-1` (Singapore).
- Paired check on 30 November 2026: the Singapore endpoint measured from the same probes as the Malaysia endpoint.
- Analysis (`analyse.py`) with the exclusion rule for one mislocated probe, chart and cover scripts, unit tests and CI.
- `collect_v2.py`: paired rounds for Malaysia, Singapore, Jakarta and Bangkok, probe metadata, optional IPv6 and traceroute;
  its December 2026 run is planned as version 1.1.
