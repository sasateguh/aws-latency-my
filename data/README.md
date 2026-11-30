# Data

Measurements from [Globalping](https://globalping.io) probes in Malaysia to the regional API endpoints of the AWS Asia Pacific
(Malaysia) Region, `ap-southeast-5`, and the Asia Pacific (Singapore) Region, `ap-southeast-1`. Licence: CC BY 4.0.

## Files

| File | Rows | Content |
|---|---|---|
| `latensi.jsonl` | 3,840 | The week of 22 to 30 November 2026 (UTC): 32 rounds, four targets per round, one line per probe result. |
| `paired.jsonl` | one per probe and round | The check of 30 November 2026: the Singapore endpoint measured from the same probes as the Malaysia endpoint. |
| `summary.json` | | Output of `analyse.py`; the tests check that it reproduces exactly from the two files above. |

## Fields

`latensi.jsonl` keeps the field names of the original collector, which were written in Malay:

| Field | Meaning |
|---|---|
| `ts` | Start of the round, UTC (ISO 8601). |
| `sasaran` | Target: `ec2.ap-southeast-5.amazonaws.com`, `ec2.ap-southeast-1.amazonaws.com`, `s3.ap-southeast-5.amazonaws.com` or `s3.ap-southeast-1.amazonaws.com`. |
| `asn` | Autonomous system number of the probe's network. |
| `rangkaian` | Network name as reported by Globalping. |
| `bandar` | City as reported by Globalping (IP geolocation). |
| `avg`, `min` | Average and lowest of four TCP connection times, in ms. |
| `hilang` | Packet loss, in percent. |

`paired.jsonl` has one line per probe and round: `ts`, `measurement_my` and `measurement_sg` (Globalping measurement ids, kept
by Globalping for about six months), `asn`, `network`, `city`, `latitude`, `longitude`, `tags` (Globalping probe tags, such as
`eyeball-network` or `datacenter-network`), and for each side (`_ma` Malaysia, `_si` Singapore) `avg`, `min`, `loss` and the
resolved IP `address`.

## Collection

Globalping `ping` with `protocol: TCP`, `port: 443`, `packets: 4`, and up to 30 probes with `country: MY`. In `latensi.jsonl`
each target was a separate measurement with its own draw of probes; one round was started by hand on 22 November at 21:15 UTC,
then four a day at 00:17, 06:17, 12:17 and 18:17 UTC. In `paired.jsonl` the Singapore measurement reuses the probes of the
Malaysia one (`locations` set to the first measurement's id).

## Known issues

- One TM probe geolocated to Kuching reached the Malaysia region in 2.8 ms at best, which is faster than light in fibre allows
  from Kuching. Its 128 results stay in `latensi.jsonl` and are left out of every comparison (`EXCLUDE` in `analyse.py`).
- The network name Globalping reports for AS219206 is a private person's name; in these files it is replaced by the registry
  handle `AS219206 (SVR4U-AS)`.
- Globalping user-defined probe tags (those starting with `u-`) can carry personal handles, so they are not stored; only
  system tags such as `eyeball-network` and `datacenter-network` remain.
- In `paired.jsonl` one DiGi probe had intermittent round trips of about 275 to 320 ms to the Malaysia region; medians are
  not affected, and the rows are kept as measured.
- `latensi.jsonl` does not store probe tags, coordinates or resolved addresses; probes are told apart only by network and
  city. `paired.jsonl` stores tags, coordinates, resolved addresses and the Globalping measurement ids.
- One result failed (no reply); there were no measurement errors.
