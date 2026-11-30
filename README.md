<p align="center"><img src="https://raw.githubusercontent.com/sasateguh/aws-latency-my/main/brand/logo-512.png" width="112" height="112" alt="aws-latency-my"></p>

<h1 align="center">aws-latency-my</h1>

<p align="center"><a href="https://github.com/sasateguh/aws-latency-my/actions/workflows/ci.yml"><img src="https://github.com/sasateguh/aws-latency-my/actions/workflows/ci.yml/badge.svg" alt="CI"></a> <a href="https://github.com/sasateguh/aws-latency-my/blob/main/LICENSE"><img src="https://img.shields.io/badge/code-MIT-blue" alt="Code: MIT"></a> <a href="https://github.com/sasateguh/aws-latency-my/blob/main/data/README.md"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-blue" alt="Data: CC BY 4.0"></a></p>

<p align="center"><b>How much closer is the AWS Malaysia Region than Singapore, seen from networks in Malaysia?</b> · <i>Sejauh mana region AWS Malaysia lebih dekat berbanding Singapura dari rangkaian di Malaysia?</i><br>
<a href="https://builder.aws.com/content/3MpX2LO5TWaeqpRf67QlDGI8OQC/aws-malaysia-or-singapore-one-week-of-latency-from-malaysian-networks">article</a> · <a href="https://github.com/sasateguh/aws-latency-my/blob/main/data/README.md">data</a> · <a href="https://huggingface.co/datasets/sasateguh/aws-latency-my">Hugging Face</a> · <a href="#cite">cite</a> · Built in Malaysia by <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

AWS opened its Asia Pacific (Malaysia) Region, `ap-southeast-5`, in August 2024. Before that, the usual choice for Malaysian
workloads was Singapore, `ap-southeast-1`, which is already close. This repository holds one week of measurements from
probes on networks in Malaysia to both regions, a paired same-probe check of them, and the scripts that produced every number,
so that anyone can check the result or run it again from their own network.
The write-up is on [AWS Builder Center](https://builder.aws.com/content/3MpX2LO5TWaeqpRf67QlDGI8OQC/aws-malaysia-or-singapore-one-week-of-latency-from-malaysian-networks).

[Bahasa Melayu ↓](#bahasa-melayu)

## Results

![Median TCP connect time per network and city, Malaysia against Singapore](chart-latency.png)

- **From 11 of the 14 networks compared, the Malaysia region answered about 6 ms faster** (5.6 to 7.5 ms, EC2 endpoint): one
  network was within 2 ms and two were faster to Singapore. The S3 endpoint gave 10 networks faster to Malaysia (by 3.6 to
  7.7 ms), 2 within 2 ms and 2 faster to Singapore.
- **Paired check:** on 30 November (14:10 to 14:59 UTC), five rounds each measured Singapore from the same probes as Malaysia,
  28 or 29 probes a round. Leaving out the mislocated probe, that gave 137 pairs from at least 32 different probes. The Malaysia region was more than 2 ms faster in 97
  pairs, within 2 ms in 18 and more than 2 ms slower in 22, with a median difference of 5.7 ms (5.9 ms on consumer probes,
  5.6 ms on data-centre probes). For 20 of the 22 network and city groups the paired median was within 2.2 ms of the week's;
  the two exceptions, IP ServerOne in Kuching and DiGi, are explained below. Per network (Singapore minus Malaysia, so a
  negative value means Singapore was faster): TM 5.9 ms, Maxis 7.2 ms, TIME -0.2 ms, Terabix -4.5 ms and AS219206 -4.7 ms.
- **Across the 23 network and city groups**, the median of the group medians was 5.6 ms to Malaysia against 11.3 ms to
  Singapore, and the median difference was 6.1 ms (EC2).
- **It held over time:** Malaysia was faster on every one of the nine days and at every time of day (02:17, 08:17, 14:17 and
  20:17 Malaysia time), with no evening slowdown for either region.
- **Consumer networks** (those whose probes Globalping tags `eyeball-network`: TM, Maxis, TIME, U Mobile and DiGi): 10 of 11
  groups were faster to Malaysia and TIME was the same; the median gap across the 11 groups was 5.8 ms.
- **Exceptions:** from Terabix in Johor Bahru, Singapore answered in 3.6 ms against 8.2 ms. AS219206 in Cyberjaya, a small
  network with one upstream provider, was faster to Singapore: an mtr from its probe (30 November, 16:10 UTC) passes NTT's
  Singapore router `ae-91.a02.sngpsi07.sg.bb.gin.ntt.net` on the way to both regions.
- **Kuching changed on the last day:** IP ServerOne's probes in Kuching were faster to Malaysia in 31 of the 32 rounds, by
  5.7 ms over the week; the exception was the last round (30 November, 12:17 UTC). In that round and in the paired check two
  hours later, both regions answered in about 17.5 ms from there, which suggests a routing change. TM in Kota Kinabalu was
  still 6.0 ms closer to Malaysia.
- **DiGi in the paired check:** three of its four Malaysia results included one connection of about a second (a retried
  connection), which moves the average; on the fastest of the four connections it was 7.0 ms closer to Malaysia.
- **Failed or retried connections** were rare: 0.75% of results to Malaysia and 0.38% to Singapore had a connection that got
  no answer or had to be retried (with TCP ping, a retried connection shows up as one slow connection, not as loss).

A new HTTPS connection needs about three round trips (TCP, TLS 1.3, then the request), so a workload in Malaysia that opens
many connections to AWS saves roughly 15 to 20 ms per cold connection by using the Malaysia region. For a single page load
the difference is small. Latency is only one input: the services each region offers, price and data residency rules also
decide where a workload should run.

## Quick start

Python 3.11 or later; the analysis uses only the standard library.

```bash
git clone https://github.com/sasateguh/aws-latency-my && cd aws-latency-my
make test       # unit tests; data/summary.json must reproduce exactly
make analyse    # rebuild data/summary.json and print the tables
make chart      # chart-latency.png (matplotlib through uvx)
```

Measure your own connection to both regions:

```bash
curl -o /dev/null -s -w 'dns %{time_namelookup}s  connected %{time_connect}s\n' https://ec2.ap-southeast-5.amazonaws.com
curl -o /dev/null -s -w 'dns %{time_namelookup}s  connected %{time_connect}s\n' https://ec2.ap-southeast-1.amazonaws.com
```

The connect time minus the DNS time is one TCP round trip. Run each a few times and compare the lowest values. To collect
new rounds from Globalping, run `python3 collect.py` (one round, all four endpoints, into `data/new-run.jsonl`) or
`python3 paired.py 4 15` (four paired rounds, 15 minutes apart, into `data/paired-new.jsonl`). Neither touches the published
data.

`collect_v2.py` is the second collector: one round measures the EC2 endpoints of Malaysia, Singapore, Jakarta
(`ap-southeast-3`) and Bangkok (`ap-southeast-7`) and the S3 endpoints of Malaysia and Singapore, all from the same
probes, and stores each probe's tags, coordinates, resolved address and the Globalping measurement id. With `--ipv6` it
adds the dual-stack EC2 endpoints of Malaysia and Singapore over IPv6, from probes in Malaysia that have IPv6, and with
`--trace` one mtr per probe (each hop with its ASN, loss and average). It runs five times a day from 1 to 31 December 2026
(UTC), and that month of data will be released as version 1.1.

## Method

[Globalping](https://globalping.io) is a free network of probes run by volunteers and sponsors. At one check on 30 November
2026 it listed 41 probes in Malaysia, 22 tagged as data-centre networks and 19 as consumer internet providers; the list
changes as probes come and go. Each measurement asked for up to 30 of them and ran Globalping's TCP ping to port 443: four
TCP connections per probe, each timed from the connection request until it is established, which is about one network round
trip. The targets were the regional EC2 and S3 API endpoints of both regions; every address they resolved to in our checks is
listed in AWS's [ip-ranges.json](https://ip-ranges.amazonaws.com/ip-ranges.json) for the same region. "Networks" here means
networks with probes in Malaysia: most are Malaysian providers, but AS47583 is Hostinger's and AS219206 is a small network
registered with RIPE NCC.

The main run had 32 rounds between 22 and 30 November (UTC). Each target was a separate measurement with its own draw of
probes, so in at least 19 rounds the Malaysia and Singapore results came from different probe mixes; that is why results are compared
per network and city, using only groups with at least eight results for each region. One TM probe geolocated to Kuching
reached the Malaysia region in 2.8 ms at best, faster than light in fibre allows from Kuching, so it is left out of every
comparison. The paired check on 30 November measured Singapore from the same probes as Malaysia, which removes the
probe-mix question. Field definitions and known issues are in [`data/README.md`](data/README.md).

## Tests

`tests/test_analyse.py` checks that `data/summary.json` reproduces exactly from the committed data, and that the rules behave
as documented: the eight-result minimum, differences taken from the medians as shown, the 2 ms band, the exclusion rule, the
paired medians per network and city, the count of retried connections, and that the consumer list matches Globalping's tags.
`tests/test_paired.py` and `tests/test_collect_v2.py` check the collectors against a fake Globalping API. CI runs the tests on
Python 3.11, 3.12 and 3.13.

## Limits

- None of the probes runs on a phone, and consumer-network probes may sit on home broadband or other links. Data-centre
  probes pull the pooled medians down; for consumer networks, read the consumer groups.
- These are regional API endpoints, not your own instances or load balancers. An instance in another availability zone of
  the same region can differ by a millisecond or so.
- `latensi.jsonl` does not store probe ids or resolved addresses; one probe's S3 times switched between about 1 to 2 ms and
  7 to 9 ms, probably different S3 front ends.
- Routes can change during a run, as IP ServerOne's times from Kuching suggest. The December run adds one mtr per probe a
  day to show such changes.
- One week, one country, TCP connect time only, and no usable data from the north or the east coast of the peninsula.

## Cite

Citation metadata lives in [`CITATION.cff`](CITATION.cff) (GitHub shows it as "Cite this repository").

## AI use

The collector, the analysis, the charts and this text were written with AI assistance (Claude Code) under the author's
direction. The measurements are real Globalping results. Every figure under Results comes from `data/summary.json`, which
`analyse.py` rebuilds from the data, except the AS219206 route (one Globalping mtr) and the timing of the Kuching change (the
raw rows); the probe counts under
Method come from Globalping's probe list. Two independent AI reviews re-derived the figures from the raw data, checked the
endpoint addresses and traced the outliers; version 1.0.1 corrects what the second review found (see the changelog).

## Bahasa Melayu

Repo ini mengandungi seminggu ukuran (22 hingga 30 November 2026) daripada probe Globalping di Malaysia ke endpoint API EC2
dan S3 bagi region AWS Asia Pacific (Malaysia), `ap-southeast-5`, dan Asia Pacific (Singapore), `ap-southeast-1`, berserta
semakan berpasangan (kedua-dua region diukur dari probe yang sama) dan skrip yang menghasilkan setiap angka.

**Dapatan.** Bagi 11 daripada 14 rangkaian yang dibandingkan, region Malaysia menjawab kira-kira 6 ms lebih cepat (5.6 hingga
7.5 ms). Keputusan ini kekal setiap hari dan pada setiap waktu, termasuk waktu malam. Semakan berpasangan pada 30 November
(probe yang sama untuk kedua-dua region, 137 pasangan) memberi median 5.7 ms. Pengecualian: dari Terabix di Johor Bahru,
Singapura lebih cepat (3.6 lawan 8.2 ms), dan AS219206 di Cyberjaya lebih cepat ke Singapura kerana trafiknya melalui
penghala NTT di Singapura. Dari Kuching, IP ServerOne lebih cepat ke Malaysia dalam 31 daripada 32 pusingan; pada pusingan
terakhir dan dalam semakan berpasangan, kedua-dua region menjawab dalam kira-kira 17.5 ms, petanda laluannya berubah. Bagi
rangkaian pengguna (tag `eyeball-network` Globalping: TM, Maxis, TIME, U Mobile, DiGi), 10 daripada 11 kumpulan lebih cepat
ke Malaysia, dan median beza kesemua 11 kumpulan ialah 5.8 ms.

**Maksudnya.** Sambungan HTTPS baharu perlukan kira-kira tiga perjalanan pergi balik, jadi beban kerja di Malaysia yang membuka
banyak sambungan ke AWS menjimatkan kira-kira 15 hingga 20 ms bagi setiap sambungan baharu. Pilihan region juga bergantung pada
perkhidmatan yang ada, harga dan peraturan lokasi data.

**Had.** Tiada probe pada telefon, probe pusat data menurunkan median gabungan, endpoint API bukan instans anda sendiri, dan
tempoh hanya seminggu. Cara ulang dan ujian: bahagian [Quick start](#quick-start) dan [Tests](#tests) di atas.

![Gambar muka depan: setiap baris satu rangkaian, titik biru = Malaysia, berlian oren = Singapura](cover.png)

## Licence

Code: MIT ([`LICENSE`](LICENSE)). Data (`data/`): CC BY 4.0. © 2026 Aiman Malib (Sasa Teguh).

Made by [Aiman Malib](https://aimanmalib.com) at [Sasa Teguh](https://sasateguh.com), Malaysia.

## Work with Sasa Teguh

[![Work with Sasa Teguh: book a call](https://raw.githubusercontent.com/sasateguh/.github/main/assets/work-with-sasa-teguh.png)](https://sasateguh.com/book)

This project is built and maintained by [Sasa Teguh](https://sasateguh.com), a studio in Malaysia. We build websites that are found on Google and in AI answers, and we set up systems like this one for businesses.

[Book a call](https://sasateguh.com/book) · hello@sasateguh.com · [More from Sasa Teguh](https://github.com/sasateguh)
