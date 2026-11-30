# Data

Measurements from [Globalping](https://globalping.io) probes in Malaysia to the regional API endpoints of the AWS Asia Pacific
(Malaysia) Region, `ap-southeast-5`, and the Asia Pacific (Singapore) Region, `ap-southeast-1`. Licence: CC BY 4.0.

## Files

| File | Rows | Content |
|---|---|---|
| `latensi.jsonl` | 3,840 | The week of 22 to 30 November 2026 (UTC): 32 rounds, four targets per round, one line per probe result. |
| `paired.jsonl` | one per probe and round | Five rounds on 30 November 2026 (14:10 to 14:59 UTC), 28 or 29 probes a round (including the mislocated TM probe that `analyse.py` leaves out): the Singapore endpoint measured from the same probes as the Malaysia endpoint. |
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
| `hilang` | Share of the four connections that got no answer, in percent. A connection that was retried and then answered counts as answered: it shows as a slow `avg`, not as loss. |

`paired.jsonl` has one line per probe and round: `ts`, `measurement_my` and `measurement_sg` (Globalping measurement ids, kept
by Globalping for about six months), `asn`, `network`, `city`, `latitude`, `longitude`, `tags` (Globalping probe tags, such as
`eyeball-network` or `datacenter-network`), and for each side (`_ma` Malaysia, `_si` Singapore) `avg`, `min`, `loss` and the
resolved IP `address`.

## Collection

Globalping `ping` with `protocol: TCP`, `port: 443`, `packets: 4`, and up to 30 probes with `country: MY`. In `latensi.jsonl`
each target was a separate measurement with its own draw of probes; one round was started by hand on 22 November at 21:15 UTC,
then four a day at 00:17, 06:17, 12:17 and 18:17 UTC. In `paired.jsonl` the Singapore measurement reuses the probes of the
Malaysia one (`locations` set to the first measurement's id). The published file was collected on 30 November with the
1.0.0 script, which matched the two sides by probe identity including user tags (removed from the file afterwards), so the
probes that share a location stayed separate rows. Since 1.0.1, `paired.py` matches the two sides by order, which Globalping
keeps for reused probes.

## Known issues

- One TM probe geolocated to Kuching reached the Malaysia region in 2.8 ms at best, which is faster than light in fibre allows
  from Kuching. Its 128 results stay in `latensi.jsonl` and are left out of every comparison (`EXCLUDE` in `analyse.py`).
- The network name Globalping reports for AS219206 is a private person's name; in these files it is replaced by the registry
  handle `AS219206 (SVR4U-AS)`.
- Globalping user-defined probe tags (those starting with `u-`) can carry personal handles, so they are not stored; only
  system tags such as `eyeball-network` and `datacenter-network` remain.
- In `paired.jsonl` the DiGi probe had one connection of about a second in three of its four results to the Malaysia region
  (a retried connection: TCP resends an unanswered connection request after about a second), so those averages are 275 to
  322 ms while its fastest connection stayed at 20 to 23 ms. This moves DiGi's paired median (-245.9 ms from the averages,
  7.0 ms from the fastest connections) and accounts for 3 of the 22 pairs that were more than 2 ms slower to Malaysia. The
  rows are kept as measured; `latensi.jsonl` has 4 more retried connections, all to Malaysia (`analyse.py` counts them).
- IP ServerOne's probes in Kuching were faster to Malaysia in 31 of the 32 rounds; in the last round (30 November, 12:17 UTC)
  and in the paired check, both regions answered in about 17.5 ms, which suggests a routing change.
- Consumer networks are those whose probes Globalping tags `eyeball-network` in `paired.jsonl`: TM (AS4788), Maxis (AS9534,
  reported as Binariang), TIME (AS9930, reported as TTNet), U Mobile (AS38466) and DiGi (AS4818). A test checks this list.
- The chart uses short names. AS23678 is registered as MYKRIS-AS-MY (Enterprise Managed Services Sdn. Bhd.), which
  Globalping reports as Enterprise Managed Services.
- AS219206 is a small network registered with RIPE NCC, with one upstream provider (AS30058). An mtr from its probe on
  30 November 2026 (16:10 UTC) passes NTT's Singapore router `ae-91.a02.sngpsi07.sg.bb.gin.ntt.net` on the way to both
  regions, which is why it is faster to Singapore.
- `latensi.jsonl` does not store probe tags, coordinates or resolved addresses; probes are told apart only by network and
  city. `paired.jsonl` stores tags, coordinates, resolved addresses and the Globalping measurement ids; at five locations two
  probes answered in the same round, so the 137 pairs come from at least 32 different probes.
- One result failed (no reply); there were no measurement errors.
