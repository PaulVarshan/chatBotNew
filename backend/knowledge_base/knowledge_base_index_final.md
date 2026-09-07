# AIESEC IGV Chatbot — Knowledge Base Index

## Purpose

This file is the index and guide for the chatbot's curated knowledge base.

The Markdown files listed below are the human-maintained source documents that should be used when building the RAG pipeline.

---

## Knowledge Base Files

### 1. Visa Guidelines

**File:** `visa_guidelines.md`

**Source:** AIESEC in Colombo North — Visa Guidelines Booklet

**Main topics:**
- Sri Lanka ETA / visa application
- Official visa-related websites
- ETA application steps
- Required information and declaration answers
- ETA approval timing
- ETA validity
- Visa extension process
- Extension documents and deadlines
- Visa extension payment
- Visa Endorsement Notice
- Flight and travel guidance
- Country-specific visa information
- Visa fees
- Free-ETA information
- AIESEC visa contacts

**Important note:**
The source booklet contains conflicting information in some fee sections. The curated document preserves these differences and flags them instead of silently choosing one value.

---

### 2. Sri Lanka Budget

**File:** `sri_lanka_budget.md`

**Source:** AIESEC in Colombo North — The Cost of Living in Sri Lanka — Budget Breakdown Details

**Main topics:**
- Sri Lanka overview
- Currency and money
- ATM / cash information
- Food and meal costs
- Supermarkets and groceries
- Transportation
- Tourist attractions
- Medical facilities and example costs
- Monthly volunteering budget
- Accommodation
- Travel insurance
- Visa-cost notes

**Important note:**
Prices and exchange rates in this document are approximate/reference information from the source material. They should not automatically be treated as current prices.

---

## Recommended RAG Metadata

When these documents are chunked and embedded, useful metadata fields are:

- `source`
- `document_title`
- `category`
- `topic`
- `section`
- `source_type`
- `language`
- `chunk_id`

Example:

```json
{
  "source": "visa_guidelines.md",
  "document_title": "AIESEC in Colombo North — Visa Guidelines",
  "category": "visa",
  "topic": "visa_extension",
  "section": "Visa Extension Process",
  "source_type": "curated_markdown",
  "language": "en",
  "chunk_id": "visa_001"
}
```

---

## Suggested Categories

Use these categories for retrieval and filtering:

- `visa`
- `travel`
- `budget`
- `food`
- `transportation`
- `accommodation`
- `medical`
- `tourism`
- `currency`
- `aiesec_support`

---

## Source Priority

When multiple documents contain information about the same topic:

1. Prefer the most directly relevant document.
2. Prefer specific dedicated guidance over general budget information.
3. Do not silently resolve contradictions.
4. If the source documents conflict, the chatbot should explain the conflict and recommend checking the responsible AIESEC contact or official source where appropriate.
5. Do not invent information that is not present in the knowledge base.

### Example

For a question about **visa fees**, `visa_guidelines.md` should normally be retrieved before `sri_lanka_budget.md`.

For a question about **food prices**, `sri_lanka_budget.md` should normally be retrieved.

---

## RAG Ingestion Structure

Recommended future structure:

```text
knowledge_base/
├── sources/
│   ├── original PDFs
│   └── other source documents
│
├── curated/
│   ├── visa_guidelines.md
│   └── sri_lanka_budget.md
│
└── knowledge_base_index.md
```

The `curated/` Markdown files are the documents that should normally be processed by the RAG ingestion pipeline.

The original PDFs should be retained as source/reference material.

---

## Chatbot Retrieval Rules

The chatbot should:

1. Identify the user's question.
2. Retrieve the most relevant knowledge-base chunks.
3. Use the retrieved chunks as the factual context for the answer.
4. Avoid answering specific AIESEC/IGV questions from general model knowledge when relevant source information exists.
5. Clearly state when the knowledge base does not contain enough information.
6. Preserve important warnings and source limitations.
7. Avoid presenting historical or approximate prices as guaranteed current prices.
8. Avoid inventing visa requirements, fees, deadlines, contact details, or policies.

---

## Current Knowledge Base Status

| Document | Status | Main Use |
|---|---|---|
| `visa_guidelines.md` | Ready | Visa and travel questions |
| `sri_lanka_budget.md` | Ready | Cost-of-living and budget questions |
| `knowledge_base_index.md` | Ready | Knowledge-base organization and RAG guidance |

---

## Next RAG Development Step

Once the curated Markdown files are placed in the project, the next implementation step is:

**Markdown loader → chunking → embeddings → vector database → retriever → RAG service → LLM**

The index file itself does not need to be treated as normal user-facing knowledge. It primarily describes the knowledge base and its retrieval rules.
