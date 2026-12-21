import pytest

from app.services.intent_service import IntentService


@pytest.mark.parametrize("message, intent", [
    ("hi", "greeting"),
    ("Hi!", "greeting"),
    ("Hii", "greeting"),
    ("hiiii!!", "greeting"),
    ("heyyy", "greeting"),
    ("hellooo", "greeting"),
    ("hiya", "greeting"),
    ("hello :)", "greeting"),
    ("Good morning.", "greeting"),
    ("Bye 👋", "goodbye"),
    ("byeee", "goodbye"),
    ("see you later", "goodbye"),
    ("thanks", "thanks"),
    ("Thank you so much!", "thanks"),
    ("ok thx", "thanks"),
    ("help", "capabilities"),
    ("who are you?", "capabilities"),
    ("what can you do?", "capabilities"),
    ("how can u help me", "capabilities"),
    ("what are the helo u can do", "capabilities"),
    ("what things can you help me with?", "capabilities"),
    ("How can I extend my visa?", "knowledge"),
    ("can you help me extend my visa?", "knowledge"),
    ("hi how do I extend my visa", "knowledge"),
    ("thanks, but how much is a tuk tuk?", "knowledge"),
])
def test_classify(message, intent):
    assert IntentService().classify(message) == intent
