# Changelog

## 1.0.0 (2026-11-30)

- First release: one week of measurements, 22 to 30 November 2026 (32 rounds, 3,840 probe results), from Globalping probes in
  Malaysia to the EC2 and S3 API endpoints of `ap-southeast-5` (Malaysia) and `ap-southeast-1` (Singapore).
- Paired check on 30 November 2026: the Singapore endpoint measured from the same probes as the Malaysia endpoint.
- Analysis (`analyse.py`) with the exclusion rule for one mislocated probe, chart and cover scripts, unit tests and CI.
- `collect_v2.py`: paired rounds for Malaysia, Singapore, Jakarta and Bangkok, probe metadata, optional IPv6 and traceroute;
  its December 2026 run is planned as version 1.1.
