---
license: cc-by-4.0
pretty_name: "aws-latency-my: latency from networks in Malaysia to AWS Malaysia and Singapore"
language:
  - en
tags:
  - network-measurement
  - latency
  - aws
  - malaysia
  - globalping
size_categories:
  - 1K<n<10K
configs:
  - config_name: week
    data_files: data/latensi.jsonl
  - config_name: paired
    data_files: data/paired.jsonl
---

# aws-latency-my

One week of TCP connect measurements (22 to 30 November 2026) from [Globalping](https://globalping.io) probes in Malaysia to
the EC2 and S3 API endpoints of the AWS Asia Pacific (Malaysia) Region, `ap-southeast-5`, and the Asia Pacific (Singapore)
Region, `ap-southeast-1`, plus a paired check in which both regions were measured from the same probes.

From 11 of the 14 networks compared, the Malaysia region answered about 6 ms faster (5.6 to 7.5 ms, EC2 endpoint); one
network was within 2 ms and two were faster to Singapore. In the paired check (137 same-probe pairs) the median difference was
5.7 ms.

- **Code, method, tests and charts:** [github.com/sasateguh/aws-latency-my](https://github.com/sasateguh/aws-latency-my).
- **Field definitions and known issues:** [`data/README.md`](https://github.com/sasateguh/aws-latency-my/blob/main/data/README.md).
- **Config `week`:** `data/latensi.jsonl`, 3,840 probe results, Malay field names as described in the data card.
- **Config `paired`:** `data/paired.jsonl`, one line per probe and round.

Licence: CC BY 4.0. Made by [Aiman Malib](https://aimanmalib.com) at [Sasa Teguh](https://sasateguh.com), Malaysia. The scripts
and text were written with AI assistance (Claude Code); the measurements are real Globalping results.
