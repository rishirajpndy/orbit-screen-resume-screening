import io
import pytest

from app.services.file_validation import FileValidationError, validate_resume_file
from app.services.parser import CompositeResumeParser, ResumeParser


class FailingParser(ResumeParser):
    name = "mock_textract"

    def parse(self, content: bytes, filename: str) -> str:
        raise ConnectionError("Textract unavailable")


class EmptyParser(ResumeParser):
    name = "empty_parser"

    def parse(self, content: bytes, filename: str) -> str:
        return "   "


class WorkingParser(ResumeParser):
    name = "mock_local"

    def parse(self, content: bytes, filename: str) -> str:
        return "Alice Doe\nSenior Python Engineer\nFastAPI, PostgreSQL"


def test_composite_parser_falls_back_on_error():
    composite = CompositeResumeParser([FailingParser(), WorkingParser()])
    result = composite.parse(b"%PDF-1.4 mock", "alice.pdf")
    assert result.parser_used == "mock_local"
    assert "Alice Doe" in result.text


def test_composite_parser_skips_empty_output():
    composite = CompositeResumeParser([EmptyParser(), WorkingParser()])
    result = composite.parse(b"%PDF-1.4 mock", "alice.pdf")
    assert result.parser_used == "mock_local"


def test_composite_parser_raises_when_all_fail():
    composite = CompositeResumeParser([FailingParser(), EmptyParser()])
    with pytest.raises(RuntimeError, match="All resume parsers failed"):
        composite.parse(b"%PDF-1.4 mock", "alice.pdf")


def test_file_validation_accepts_pdf_magic():
    vf = validate_resume_file("My Resume (2025).pdf", b"%PDF-1.7 hello world", 1024 * 1024)
    assert vf.extension == ".pdf"
    assert vf.content_type == "application/pdf"
    assert len(vf.sha256) == 64


def test_file_validation_rejects_bad_extension():
    with pytest.raises(FileValidationError, match="Unsupported file extension"):
        validate_resume_file("malware.exe", b"MZ...", 1024)


def test_file_validation_rejects_spoofed_pdf():
    with pytest.raises(FileValidationError, match="does not match PDF signature"):
        validate_resume_file("fake.pdf", b"not really a pdf", 1024)


def test_file_validation_rejects_oversized_file():
    with pytest.raises(FileValidationError, match="exceeds maximum allowed size"):
        validate_resume_file("big.pdf", b"%PDF-1.4" + b"0" * 200, 100)
