# Stock screener

A small web app to screen stocks by financial criteria with live Yahoo Finance data: universe by region, exchange, sector and industry, min/max filters, and computed ROIC, FCF yield and 3-year growth.

## How it works

- Backend: FastAPI (`app.py`). Front end: one HTML page.
- Run: `pip install yfinance fastapi uvicorn` and `python app.py`, then open http://127.0.0.1:8000.

**Stack:** Python, FastAPI, yfinance, HTML/CSS/JavaScript

The agent's code and instructions are in [`agent/`](agent).
