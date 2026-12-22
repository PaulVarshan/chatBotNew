"""Retrieval against the real ChromaDB index (rebuild with `python -m app.ai.indexer`)."""
import pytest

from app.ai.retriever import Retriever
from app.config.settings import RAG_MAX_DISTANCE, RAG_TOP_K


@pytest.fixture(scope="module")
def retriever():
    return Retriever()


@pytest.mark.parametrize("question, expected_source, expected_section", [
    ("What documents do I need for the visa extension?", "visa_guidelines.md", "Documents Required"),
    ("How can I extend my visa?", "visa_guidelines.md", "Visa Extension"),
    ("How much is a tuk tuk ride?", "sri_lanka_budget_final.md", "Transportation"),
    ("Is there a hospital nearby?", "sri_lanka_budget_final.md", "Medical"),
    ("Who do I contact at AIESEC?", "visa_guidelines.md", "AIESEC Contacts"),
])
def test_on_topic_questions_find_the_right_section(retriever, question, expected_source, expected_section):
    results = retriever.retrieve(question, n_results=4, max_distance=RAG_MAX_DISTANCE)

    assert results, "expected at least one relevant chunk"
    sources = [r["source"] for r in results]
    assert expected_source in sources or results[0]["source"] == "faqs.md"
    sections = [r["section"] for r in results]
    assert any(expected_section in s for s in sections) or results[0]["source"] == "faqs.md"


@pytest.mark.parametrize("question", [
    "What is the capital of France?",
    "Write me a python script",
    "Who won the world cup?",
    "What's the best laptop to buy?",
])
def test_off_topic_questions_are_filtered_out(retriever, question):
    assert retriever.retrieve(question, n_results=4, max_distance=RAG_MAX_DISTANCE) == []


def test_monthly_budget_question_retrieves_a_budget_total(retriever):
    # Regression: the budget table embeds poorly and used to fall outside the top 4
    results = retriever.retrieve(
        "How much does a month in Sri Lanka cost?", n_results=RAG_TOP_K, max_distance=RAG_MAX_DISTANCE
    )

    sections = [r["section"] for r in results]
    assert any("Average Budget" in s or "Quick Budget" in s or "budget per month" in s.lower() for s in sections)


# --- keyword rescue and topic changes ----------------------------------------

from app.ai.retriever import keywords
from app.config.settings import RAG_KEYWORD_MAX_DISTANCE
from app.services.rag_service import RAGService


def test_keywords_normalise_plurals_and_drop_filler():
    assert keywords("can u tell me about Tuk-Tuks?") == {"tuk"}
    assert keywords("What's the visa fees") == {"visa", "fee"}


@pytest.mark.parametrize("question", [
    "can u tell me about tuk tuks",
    "tuk tuks",
    "whats the deal with pickme",
    "trains?",
    "overstay penalty",
])
def test_casual_questions_with_rare_terms_are_answered(retriever, question):
    # Regression: these scored just past RAG_MAX_DISTANCE and got "not enough information"
    results = retriever.retrieve(
        question, n_results=RAG_TOP_K, max_distance=RAG_MAX_DISTANCE,
        keyword_max_distance=RAG_KEYWORD_MAX_DISTANCE,
    )
    assert results


@pytest.fixture(scope="module")
def rag(retriever):
    service = RAGService.__new__(RAGService)  # retrieval only, no LLM
    service.retriever = retriever
    return service


VISA_HISTORY = [
    {"role": "user", "content": "How can I extend my visa?"},
    {"role": "assistant", "content": "Apply online before your 30 days end."},
]


def test_topic_change_finds_the_new_topic_first(rag):
    results = rag._search("can u tell me about tuk tuks", VISA_HISTORY)
    top = results[0]["section"]
    assert "Transportation" in top or "tuk-tuk" in top.lower()


def test_vague_follow_up_still_finds_the_previous_topic(rag):
    sections = [r["section"] for r in rag._search("how much does it cost?", VISA_HISTORY)]
    assert any("Visa" in s for s in sections)
