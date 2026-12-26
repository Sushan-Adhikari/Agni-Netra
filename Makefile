.PHONY: test serve evaluate export
test:
	node --test tests/*.test.mjs
	python3 -m unittest discover -s tests
serve:
	python3 -m http.server 8000 --directory web
evaluate:
	python3 evaluation/evaluate.py
export:
	python3 tools/export.py
