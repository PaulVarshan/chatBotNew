import pytest

from app.services.intent_service import IntentService


@pytest.mark.parametrize("message, intent", [
    ("hi", "greeting"),
    ("Hi!", "greeting"),
    ("hello :)", "greeting"),
    ("Good morning.", "greeting"),
    ("Bye 👋", "goodbye"),
    ("see you later", "goodbye"),
    ("thanks", "thanks"),
    ("Thank you so much!", "thanks"),
    ("ok thx", "thanks"),
    ("How can I extend my visa?", "knowledge"),
    ("hi how do I extend my visa", "knowledge"),
    ("thanks, but how much is a tuk tuk?", "knowledge"),
])
def test_classify(message, intent):
    assert IntentService().classify(message) == intent
