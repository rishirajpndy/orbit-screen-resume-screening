from __future__ import annotations

import io
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ParseResult:
    text: str
    parser_used: str


class ResumeParser(ABC):
    """Pluggable resume parser interface.

    Extension point: implement a subclass (e.g., `AzureFormRecognizerParser`)
    and register it inside `CompositeResumeParser`.
    """

    name: str

    @abstractmethod
    def parse(self, content: bytes, filename: str) -> str:
        """Extract plain text from raw resume bytes."""


class TextractParser(ResumeParser):
    """Primary cloud parser using AWS Textract detect_document_text."""

    name = "aws_textract"

    def __init__(
        self,
        region: str = "us-east-1",
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
    ) -> None:
        import boto3

        kwargs: dict = {"region_name": region}
        if access_key_id and secret_access_key:
            kwargs["aws_access_key_id"] = access_key_id
            kwargs["aws_secret_access_key"] = secret_access_key
        self.client = boto3.client("textract", **kwargs)

    def parse(self, content: bytes, filename: str) -> str:
        response = self.client.detect_document_text(Document={"Bytes": content})
        lines = [
            block["Text"]
            for block in response.get("Blocks", [])
            if block.get("BlockType") == "LINE" and block.get("Text")
        ]
        return "\n".join(lines).strip()


class LocalPdfDocxParser(ResumeParser):
    """Local fallback parser using pdfplumber (PDF) and python-docx (DOCX)."""

    name = "local_pdfplumber_docx"

    def parse(self, content: bytes, filename: str) -> str:
        lower = filename.lower()
        if lower.endswith(".pdf"):
            return self._parse_pdf(content)
        if lower.endswith(".docx"):
            return self._parse_docx(content)
        raise ValueError(f"Unsupported file type for local parser: {filename}")

    def _parse_pdf(self, content: bytes) -> str:
        import pdfplumber

        parts: List[str] = []
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    parts.append(page_text.strip())
        return "\n\n".join(parts).strip()

    def _parse_docx(self, content: bytes) -> str:
        from docx import Document

        doc = Document(io.BytesIO(content))
        lines: List[str] = []
        for para in doc.paragraphs:
            if para.text.strip():
                lines.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    lines.append(row_text)
        return "\n".join(lines).strip()


class CompositeResumeParser:
    """Tries each configured parser in order with graceful fallback on errors."""

    def __init__(self, parsers: List[ResumeParser]) -> None:
        if not parsers:
            raise ValueError("CompositeResumeParser requires at least one parser.")
        self.parsers = parsers

    def parse(self, content: bytes, filename: str) -> ParseResult:
        errors: List[str] = []
        for parser in self.parsers:
            try:
                text = parser.parse(content, filename)
                if text and text.strip():
                    logger.info(
                        "resume_parsed",
                        parser=parser.name,
                        filename=filename,
                        char_count=len(text),
                    )
                    return ParseResult(text=text.strip(), parser_used=parser.name)
                logger.warning(
                    "resume_parser_empty_output",
                    parser=parser.name,
                    filename=filename,
                )
            except Exception as exc:
                logger.warning(
                    "resume_parser_failed_falling_back",
                    parser=parser.name,
                    filename=filename,
                    error=str(exc),
                )
                errors.append(f"{parser.name}: {exc}")

        raise RuntimeError(
            f"All resume parsers failed or returned empty text for '{filename}'. "
            f"Details: {'; '.join(errors) or 'no extractable text found'}"
        )


def build_resume_parser(settings: Settings) -> CompositeResumeParser:
    parsers: List[ResumeParser] = []
    if settings.TEXTRACT_ENABLED:
        try:
            parsers.append(
                TextractParser(
                    region=settings.AWS_REGION,
                    access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                    secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
                )
            )
        except Exception as exc:
            logger.warning("textract_init_failed_using_local", error=str(exc))

    # Local fallback always registered last
    parsers.append(LocalPdfDocxParser())
    return CompositeResumeParser(parsers)
