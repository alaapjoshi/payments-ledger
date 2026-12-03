.PHONY: install run test lint

install:
	@echo 'no dependencies (standard library only)'

run:
	python3 demo.py

test:
	python3 -m unittest -q

lint:
	python3 -m py_compile $(wildcard *.py)
