from app.ai.chunker import DocumentChunker
from app.ai.loader import KnowledgeBaseLoader

SAMPLE = """# Guide Title

Intro text.

------------------------------------------------------------------------

# 1. Visa Extension

## Why

Because the exchange is 42 days.

## Deadline

Apply before day 30.

# 2. Costs

Costs text.
"""


def chunk(content, chunk_size=1500):
    return DocumentChunker(chunk_size=chunk_size).chunk_document(
        {"content": content, "source": "sample.md"}
    )


def test_document_title_is_dropped_and_sections_become_chunks():
    chunks = chunk(SAMPLE)

    assert [c["section"] for c in chunks] == ["Overview", "Visa Extension", "Costs"]
    assert [c["chunk_id"] for c in chunks] == [0, 1, 2]


def test_chunk_keeps_heading_path_and_subheadings():
    visa = chunk(SAMPLE)[1]["content"]

    assert visa.startswith("Visa Extension\n")
    assert "Why\nBecause the exchange is 42 days." in visa
    assert "Deadline\nApply before day 30." in visa


def test_separator_lines_are_dropped():
    assert all("-----" not in c["content"] for c in chunk(SAMPLE))


def test_large_section_is_split_by_subsection():
    chunks = chunk(SAMPLE, chunk_size=60)
    visa_chunks = [c for c in chunks if c["section"].startswith("Visa Extension")]

    assert len(visa_chunks) == 2
    assert "Because" in visa_chunks[0]["content"]
    assert "Apply before" in visa_chunks[1]["content"]


def test_oversized_subsection_is_split_on_paragraphs_not_mid_word():
    paragraphs = [f"Paragraph {i} " + "word " * 20 for i in range(6)]
    content = "# Doc Title\n\n# Big\n\n## Part\n\n" + "\n\n".join(p.strip() for p in paragraphs)

    chunks = chunk(content, chunk_size=250)

    assert len(chunks) > 1
    for c in chunks:
        assert c["section"] == "Big > Part"
        body = c["content"].split("\n\n", 1)[1]
        # Every piece starts at a paragraph boundary
        assert body.lstrip().startswith(("Part", "Paragraph"))


def test_real_knowledge_base_chunks_stay_within_size():
    chunker = DocumentChunker()
    chunks = chunker.chunk_documents(KnowledgeBaseLoader().load_documents())

    assert len(chunks) > 10
    for c in chunks:
        # Size limit applies to the body; the heading line is added on top
        assert len(c["content"]) <= chunker.chunk_size + len(c["section"]) + 2
        assert c["content"].startswith(c["section"])
