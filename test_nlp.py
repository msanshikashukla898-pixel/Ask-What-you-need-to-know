import pytest

from Backend.nlp.parser import parse_question


@pytest.mark.parametrize("q,intent,places", [
    ("What is the weather in Delhi?", "weather", ["Delhi"]),
    ("Compare the weather in Delhi and Mumbai", "weather", ["Delhi", "Mumbai"]),
    ("What is the current temperature in London?", "weather", ["London"]),
    ("weather in new york and los angeles", "weather", ["new york", "los angeles"]),
    ("Is it raining in Paris right now?", "weather", ["Paris"]),
    ("What is the capital of Japan?", "country", ["Japan"]),
    ("What is the population of India?", "country", ["India"]),
    ("Compare population of India and China", "country", ["India", "China"]),
    ("what is the capital of the USA", "country", ["USA"]),
])
def test_intent_and_places(q, intent, places):
    p = parse_question(q)
    assert p["intent"] == intent
    assert p["places"] == places


def test_currency_basic():
    p = parse_question("Convert 100 USD into INR.")
    assert p["intent"] == "currency" and p["amount"] == 100 and p["currencies"] == ["USD", "INR"]


def test_currency_words_and_multiple_targets():
    p = parse_question("how much is 50 euros in rupees")
    assert p["currencies"] == ["EUR", "INR"] and p["amount"] == 50
    p = parse_question("Convert 1,500 USD to INR and EUR")
    assert p["currencies"] == ["USD", "INR", "EUR"] and p["amount"] == 1500


def test_news_topic():
    p = parse_question("Show the latest news about artificial intelligence.")
    assert p["intent"] == "news" and p["topic"] == "artificial intelligence"


def test_general_fallback():
    assert parse_question("hello")["intent"] == "general"
    assert parse_question("tell me a joke")["intent"] == "general"


def test_ml_handles_paraphrase_without_keywords():
    p = parse_question("should I carry an umbrella in Goa")
    assert p["intent"] == "weather"
