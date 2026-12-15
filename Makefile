PY ?= python3 -u

all:
	@rm -rf live
	@$(MAKE) --no-print-directory -j3 viewer train matches

viewer:
	$(PY) live_view.py

train:
	$(PY) train.py

matches:
	$(PY) run_matches.py