.PHONY: install run test lint clean

install:
	pip install -r requirements.txt

run:
	streamlit run app/main.py

test:
	pytest tests/ -v

lint:
	ruff check src/ app/

clean:
	rm -f data/uploads/*
	rm -f data/outputs/*
