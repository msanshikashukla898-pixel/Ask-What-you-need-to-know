# 🌍 Ask The World
An intelligent real-time information assistant using NLP and API integration.
Ask in plain English about **weather, currency, countries and news**; the system detects the intent,
extracts entities (cities, countries, currencies, topics), calls the right live API(s) and shows a grounded answer with charts.

## Features
- Weather (current + 5-day forecast) for one **or many** cities, with comparison — Open-Meteo, no key
- Currency conversion to one or many currencies + 30-day trend — Frankfurter / ECB, no key
- Country facts (capital, population, region, languages, currencies), multi-country comparison — REST Countries, no key
- News by topic — Google News RSS (no key) or NewsAPI.org (optional free key)
- Hybrid NLP: keyword rules + scikit-learn classifier (TF-IDF + Logistic Regression)
- Optional LLM summary (Anthropic API key). The LLM only sees retrieved data; without a key, template answers are used
- History stored in MySQL (auto-fallback to SQLite), searchable, re-runnable, CSV export; per-answer Markdown report
- Plotly charts, dashboard, follow-up suggestions, friendly errors (no tracebacks shown to users)

## Architecture
```
Streamlit (Frontend/app.py)
    │  API mode: HTTP            Embedded mode: direct Python call
    ▼                                   ▼
FastAPI (Backend/main.py)  ─────►  Backend/services/pipeline.py
                                        │
              NLP parser (intent + entities) ► assistant.py ► weather / currency / country / news / llm services
                                        │
                              SQLAlchemy ► MySQL (or SQLite fallback)
```

## Run locally (Windows / PyCharm terminal)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # then edit .env (set DB_PASSWORD for MySQL)
pytest -v                       # expect all tests to pass
```
**Option A – simplest (embedded mode, one terminal):** keep `BACKEND_URL=` empty in `.env`
```powershell
streamlit run Frontend/app.py
```
**Option B – full FastAPI + Streamlit (two terminals):** set `BACKEND_URL=http://127.0.0.1:8000` in `.env`
```powershell
uvicorn Backend.main:app --reload          # terminal 1  → docs at http://127.0.0.1:8000/docs
streamlit run Frontend/app.py              # terminal 2
```
MySQL: create nothing by hand — the app creates the database `ask_the_world` and table `query_history` automatically.
If MySQL is not reachable it falls back to SQLite and the sidebar shows which one is in use.

## Deploy on Streamlit Community Cloud
1. Upload this project to a **GitHub repo** (unzip, then push; `.env` is git-ignored).
2. share.streamlit.io → **Create app** → choose repo/branch → **Main file path: `Frontend/app.py`**.
3. **Advanced settings → Secrets**: paste
   ```toml
   DB_ENGINE = "sqlite"
   LLM_API_KEY = ""     # optional
   NEWS_API_KEY = ""    # optional
   ```
4. Deploy. Cloud runs in *embedded mode* (no separate FastAPI server and no MySQL there). SQLite history on Streamlit Cloud is temporary and resets when the app restarts.

## API endpoints (FastAPI)
`POST /ask` · `GET /history` · `DELETE /history` · `GET /weather?city=Delhi&city=Mumbai` · `GET /currency?amount=100&from_currency=USD&to_currency=INR` · `GET /country/{name}` · `GET /news?topic=ai` · `GET /health`

## Tests
`pytest -v` — NLP accuracy, multi-entity handling, partial failures, error safety, API + database (external APIs are mocked, so tests run offline).

## Limitations (honest notes)
- Frankfurter gives **daily ECB reference rates**, not tick-by-tick live prices; the app shows the rate date and retrieval time.
- Voice input is not implemented. Entity extraction is rule-based (simple English).
- Only a limited set of currencies is supported by the data source; unsupported ones give a clear message.
