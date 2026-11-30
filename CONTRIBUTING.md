# Contributing

Issues and pull requests are welcome, especially:

- a probe or network that looks wrong (location, routing, an outlier you can explain);
- a re-run from your own network with `collect.py` or `paired.py`, with the output file attached;
- corrections to the method or the analysis.

Before a pull request, run `make test` (the committed `data/summary.json` must still reproduce) and keep `analyse.py` on the
Python standard library. Measurement data files are append-only: add a new file for a new run instead of editing an old one.
