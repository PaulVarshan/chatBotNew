import re
from typing import List, Dict

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SEPARATOR_RE = re.compile(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$")


def _clean_heading(text: str) -> str:
    # "6. Visa Extension" -> "Visa Extension", "Step 1 --- Create" -> "Step 1 - Create"
    text = re.sub(r"^\d+\.\s*", "", text)
    return text.replace("---", "-").replace("**", "").strip()


class DocumentChunker:
    """Split markdown documents along their heading structure.

    Each top-level (#) section becomes one chunk when it fits in chunk_size.
    Larger sections are packed subsection by subsection, and any subsection
    that is still too large is split on paragraph boundaries. Every chunk is
    prefixed with its heading path so the embedding knows what it is about.
    """

    def __init__(self, chunk_size: int = 1500):
        self.chunk_size = chunk_size

    def _parse_sections(self, content: str) -> List[Dict]:
        # A section is the text between two headings, with its heading path
        sections = []
        heading_stack: List[tuple[int, str]] = []
        lines: List[str] = []

        def flush():
            body = "\n".join(lines).strip()
            if body or heading_stack:
                # Text before the first real section is the document's preamble
                path = [title for _, title in heading_stack] or ["Overview"]
                sections.append({
                    "path": path,
                    "top": path[0],
                    "body": body,
                })

        seen_heading = False

        for line in content.splitlines():
            if SEPARATOR_RE.match(line):
                continue
            match = HEADING_RE.match(line)
            if match and not seen_heading and not "".join(lines).strip() \
                    and len(match.group(1)) == 1:
                # A leading "# Title" names the whole document, not a section.
                # Keeping it in every heading path made generic titles like
                # "Cost of Living in Sri Lanka" outrank the specific sections.
                seen_heading = True
                continue
            if match:
                seen_heading = True
                flush()
                lines = []
                level = len(match.group(1))
                heading_stack = [h for h in heading_stack if h[0] < level]
                heading_stack.append((level, _clean_heading(match.group(2))))
            else:
                lines.append(line)
        flush()

        return [s for s in sections if s["body"] or s["path"]]

    def _split_paragraphs(self, text: str) -> List[str]:
        # Pack paragraphs into pieces no larger than chunk_size
        pieces, current = [], ""
        for paragraph in re.split(r"\n\s*\n", text):
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            if current and len(current) + len(paragraph) + 2 > self.chunk_size:
                pieces.append(current)
                current = paragraph
            else:
                current = f"{current}\n\n{paragraph}" if current else paragraph
        if current:
            pieces.append(current)
        return pieces

    def chunk_document(self, document: Dict) -> List[Dict]:
        source = document["source"]
        sections = self._parse_sections(document["content"])

        # Group sections by their top-level heading
        groups: List[List[Dict]] = []
        for section in sections:
            if groups and groups[-1][0]["top"] == section["top"]:
                groups[-1].append(section)
            else:
                groups.append([section])

        chunks = []

        def add_chunk(title_path: List[str], text: str):
            text = text.strip()
            if not text:
                return
            title = " > ".join(title_path)
            chunks.append({
                "content": f"{title}\n\n{text}" if title else text,
                "source": source,
                "section": title,
                "chunk_id": len(chunks),
            })

        for group in groups:
            top_path = group[0]["path"][:1]

            # Render each section with its sub-heading so structure survives
            rendered = []
            for section in group:
                sub_path = section["path"][1:]
                heading = " > ".join(sub_path)
                text = f"{heading}\n{section['body']}" if heading else section["body"]
                rendered.append((section["path"], text.strip()))

            whole = "\n\n".join(text for _, text in rendered if text)
            if len(whole) <= self.chunk_size:
                add_chunk(top_path, whole)
                continue

            # Too big: pack consecutive subsections (their sub-headings are
            # already in the text), and split oversized ones by paragraph
            current = ""
            for path, text in rendered:
                if not text:
                    continue
                if len(text) > self.chunk_size:
                    add_chunk(top_path, current)
                    current = ""
                    for piece in self._split_paragraphs(text):
                        add_chunk(path, piece)
                elif current and len(current) + len(text) + 2 > self.chunk_size:
                    add_chunk(top_path, current)
                    current = text
                else:
                    current = f"{current}\n\n{text}" if current else text
            add_chunk(top_path, current)

        return chunks

    def chunk_documents(self, documents: List[Dict]) -> List[Dict]:
        all_chunks = []

        for document in documents:
            chunks = self.chunk_document(document)
            all_chunks.extend(chunks)

        return all_chunks
