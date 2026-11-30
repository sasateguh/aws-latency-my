.PHONY: analyse test chart cover collect paired

analyse:  ## rebuild data/summary.json and print the tables
	python3 analyse.py

test:  ## unit tests + the committed summary reproduces
	python3 -m unittest discover -s tests -v

chart:  ## chart-latency.png (needs matplotlib)
	uvx --with matplotlib python chart.py

cover:  ## cover.png (needs matplotlib)
	uvx --with matplotlib python cover.py

collect:  ## one new round into data/new-run.jsonl
	python3 collect.py

paired:  ## four paired rounds, 15 minutes apart, into data/paired-new.jsonl
	python3 paired.py 4 15 data/paired-new.jsonl
