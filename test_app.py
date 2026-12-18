"""Offline tests: external APIs are replaced by fake data so tests are fast and deterministic."""
import pytest
from fastapi.testclient import TestClient

from Backend.config import settings
from Backend.services import assistant
from Backend.utils.errors import ServiceError


def fake_weather(city):
    if city.lower() == "atlantis":
        raise ServiceError("I couldn't find a city named 'Atlantis'. Please check the spelling.", 404)
    base = {"delhi": 30.0, "mumbai": 28.0}.get(city.lower(), 20.0)
    return {"city": city.title(), "country": "X", "region": "", "temperature_c": base, "feels_like_c": base,
            "humidity_pct": 50, "wind_kmh": 10.0, "condition": "Clear sky", "forecast": [],
            "observed_at": "now", "source": "fake", "retrieved_at": "t"}


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "DB_ENGINE", "sqlite")
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    import Backend.database.connection as conn
    from sqlalchemy import create_engine
    conn._engine = create_engine(f"sqlite:///{tmp_path/'t.db'}", connect_args={"check_same_thread": False})
    conn._backend_name = "SQLite"
    conn._SessionLocal = None
    conn._initialised = False
    monkeypatch.setattr(assistant.weather_service, "get_weather", fake_weather)


def test_multi_city_all_processed():
    r = assistant.answer_question("Compare the weather in Delhi and Mumbai")
    assert [c["city"] for c in r["data"]["cities"]] == ["Delhi", "Mumbai"]
    assert "warmest" in r["answer"]


def test_partial_failure_is_reported_not_hidden():
    r = assistant.answer_question("weather in Delhi and Atlantis")
    assert len(r["data"]["cities"]) == 1
    assert any("Atlantis" in e for e in r["errors"])


def test_currency_flow(monkeypatch):
    monkeypatch.setattr(assistant.currency_service, "convert_many", lambda a, f, t: [
        {"from": f, "to": t[0], "amount": a, "rate": 83.0, "converted": a * 83.0, "rate_date": "2026-12-18", "source": "s", "retrieved_at": "t"}])
    monkeypatch.setattr(assistant.currency_service, "trend", lambda f, t: (_ for _ in ()).throw(ServiceError("down")))
    r = assistant.answer_question("Convert 100 USD into INR")
    assert "8,300.00 INR" in r["answer"]
    assert r["errors"]  # chart failure reported, answer still delivered


def test_unexpected_exception_never_leaks_traceback(monkeypatch):
    def boom(_): raise RuntimeError("secret internals")
    monkeypatch.setitem(assistant.HANDLERS, "weather", boom)
    r = assistant.answer_question("weather in Delhi")
    assert "secret internals" not in r["answer"] and "Traceback" not in r["answer"]


def test_empty_and_long_questions():
    assert "type a question" in assistant.answer_question("   ")["answer"].lower()
    assert "too long" in assistant.answer_question("a" * 600)["answer"].lower()


def test_api_health_ask_and_history():
    from Backend.main import app
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        r = client.post("/ask", json={"question": "What is the weather in Delhi?", "session_id": "s1"})
        assert r.status_code == 200 and r.json()["history_saved"] is True
        h = client.get("/history", params={"session_id": "s1"}).json()
        assert len(h) == 1 and h[0]["question"].startswith("What is the weather")
        assert client.get("/history", params={"session_id": "other"}).json() == []
        assert client.delete("/history", params={"session_id": "s1"}).json()["deleted"] == 1
        assert client.post("/ask", json={"question": ""}).status_code == 422


def test_news_parsing(monkeypatch):
    from Backend.services import news
    xml = """<rss><channel><item><title>AI wins - Reuters</title><link>http://x/1</link>
    <source>Reuters</source><pubDate>Sat, 19 Dec 2026 08:00:00 GMT</pubDate></item><item><title></title></item></channel></rss>"""
    monkeypatch.setattr(news, "http_get", lambda *a, **k: xml)
    monkeypatch.setattr(news.settings, "NEWS_API_KEY", "")
    out = news.get_news("ai")
    assert len(out["articles"]) == 1 and out["articles"][0]["published"].startswith("19 Dec 2026")


def test_country_parsing_handles_missing_fields():
    from Backend.services.country import _parse
    c = _parse({"name": {"common": "Nowhere"}})
    assert c["capital"] == "N/A" and c["languages"] == [] and c["population"] is None
