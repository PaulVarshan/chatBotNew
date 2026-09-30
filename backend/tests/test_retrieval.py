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
    assert results[0]["source"] == expected_source
    assert expected_section in results[0]["section"]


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
    assert any("Average Budget" in s or "Quick Budget" in s for s in sections)
