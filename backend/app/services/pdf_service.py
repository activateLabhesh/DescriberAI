from dataclasses import dataclass
import re

import fitz
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..config import get_settings


@dataclass
class PageText:
    page_number: int
    text: str
    section: str | None = None


@dataclass
class ChunkPayload:
    page_number: int
    chunk_index: int
    section: str | None
    text: str


class PDFService:
    def __init__(self) -> None:
        settings = get_settings()
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def extract_pages(self, file_path: str) -> list[PageText]:
        document = fitz.open(file_path)
        raw_pages: list[tuple[int, list[str]]] = []
        try:
            for page_number, page in enumerate(document, start=1):
                raw_lines = [line.rstrip() for line in page.get_text("text").splitlines()]
                raw_pages.append((page_number, raw_lines))
        finally:
            document.close()

        header_lines, footer_lines = self._detect_repeated_margin_lines(raw_pages)
        pages: list[PageText] = []
        for page_number, raw_lines in raw_pages:
            cleaned_lines = self._clean_lines(raw_lines, header_lines, footer_lines)
            text = self._merge_lines(cleaned_lines)
            if text:
                pages.append(
                    PageText(
                        page_number=page_number,
                        text=text,
                        section=self._extract_section(cleaned_lines),
                    )
                )
        return pages

    def create_chunks(self, pages: list[PageText]) -> list[ChunkPayload]:
        chunks: list[ChunkPayload] = []
        for page in pages:
            split_text = self.splitter.split_text(page.text)
            for index, chunk in enumerate(split_text, start=1):
                cleaned = chunk.strip()
                if not cleaned:
                    continue
                chunks.append(
                    ChunkPayload(
                        page_number=page.page_number,
                        chunk_index=index,
                        section=page.section,
                        text=cleaned,
                    )
                )
        return chunks

    def _detect_repeated_margin_lines(self, raw_pages: list[tuple[int, list[str]]]) -> tuple[set[str], set[str]]:
        if len(raw_pages) < 3:
            return set(), set()

        header_counts: dict[str, int] = {}
        footer_counts: dict[str, int] = {}
        for _, raw_lines in raw_pages:
            non_empty = [self._normalize_line(line) for line in raw_lines if line.strip()]
            if not non_empty:
                continue
            header = non_empty[0]
            footer = non_empty[-1]
            header_counts[header] = header_counts.get(header, 0) + 1
            footer_counts[footer] = footer_counts.get(footer, 0) + 1

        threshold = max(2, len(raw_pages) // 2)
        headers = {line for line, count in header_counts.items() if count >= threshold and not self._is_page_number(line)}
        footers = {line for line, count in footer_counts.items() if count >= threshold and not self._is_page_number(line)}
        return headers, footers

    def _clean_lines(self, raw_lines: list[str], header_lines: set[str], footer_lines: set[str]) -> list[str]:
        lines = list(raw_lines)
        while lines and self._normalize_line(lines[0]) in header_lines:
            lines.pop(0)
        while lines and self._normalize_line(lines[-1]) in footer_lines:
            lines.pop()

        cleaned: list[str] = []
        previous_blank = True
        for raw_line in lines:
            stripped = raw_line.strip()
            normalized = self._normalize_line(stripped)

            if not stripped:
                if not previous_blank:
                    cleaned.append("")
                previous_blank = True
                continue

            if self._is_page_number(normalized):
                continue

            stripped = re.sub(r"\s+", " ", stripped)
            cleaned.append(stripped)
            previous_blank = False

        while cleaned and cleaned[-1] == "":
            cleaned.pop()
        return cleaned

    def _merge_lines(self, lines: list[str]) -> str:
        paragraphs: list[str] = []
        current: list[str] = []
        for line in lines:
            if not line:
                if current:
                    paragraphs.append(self._join_paragraph(current))
                    current = []
                continue
            current.append(line)

        if current:
            paragraphs.append(self._join_paragraph(current))

        return "\n\n".join(paragraph for paragraph in paragraphs if paragraph)

    def _join_paragraph(self, lines: list[str]) -> str:
        merged = ""
        for line in lines:
            if not merged:
                merged = line
                continue
            if merged.endswith("-"):
                merged = merged[:-1] + line
            elif self._looks_like_heading(merged) or self._looks_like_heading(line):
                merged = f"{merged}\n{line}"
            else:
                merged = f"{merged} {line}"
        return merged.strip()

    def _extract_section(self, lines: list[str]) -> str | None:
        for line in lines:
            if self._looks_like_heading(line):
                return line
        return None

    def _looks_like_heading(self, line: str) -> bool:
        compact = line.strip()
        if not compact or len(compact) > 120:
            return False
        if compact.endswith(":"):
            return True
        if re.match(r"^(\d+(?:\.\d+)*)\s+[A-Z]", compact):
            return True
        words = compact.split()
        if 1 <= len(words) <= 10 and compact == compact.title() and compact[-1].isalnum():
            return True
        return False

    def _is_page_number(self, line: str) -> bool:
        return bool(re.fullmatch(r"(?:page\s+)?\d+(?:\s*/\s*\d+)?", line.strip().lower()))

    def _normalize_line(self, line: str) -> str:
        return re.sub(r"\s+", " ", line.strip()).lower()
