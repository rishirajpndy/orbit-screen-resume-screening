from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from typing import Tuple

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
PDF_MAGIC = b"%PDF-"
# DOCX files are ZIP archives starting with PK\x03\x04
ZIP_MAGIC_PREFIXES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


@dataclass
class ValidatedFile:
    safe_filename: str
    extension: str
    content_type: str
    size_bytes: int
    sha256: str


class FileValidationError(ValueError):
    """Raised when an uploaded resume fails validation checks."""


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "resume")
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned[:200] or "resume"


def validate_resume_file(
    filename: str,
    content: bytes,
    max_size_bytes: int,
) -> ValidatedFile:
    """Validate uploaded resume extension, size, magic bytes, and compute SHA-256.

    Extension point: integrate ClamAV scanning here (e.g., via `clamd` socket)
    before accepting files in high-security production deployments.
    """
    safe_name = sanitize_filename(filename)
    _, ext = os.path.splitext(safe_name)
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file extension '{ext}'. Only PDF and DOCX files are allowed."
        )

    size_bytes = len(content)
    if size_bytes == 0:
        raise FileValidationError("Uploaded file is empty.")

    if size_bytes > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise FileValidationError(
            f"File exceeds maximum allowed size of {max_mb} MB."
        )

    # Basic magic-byte check to reject spoofed extensions
    content_type = _verify_magic_bytes(ext, content)
    sha256 = hashlib.sha256(content).hexdigest()

    return ValidatedFile(
        safe_filename=safe_name,
        extension=ext,
        content_type=content_type,
        size_bytes=size_bytes,
        sha256=sha256,
    )


def _verify_magic_bytes(ext: str, content: bytes) -> str:
    if ext == ".pdf":
        if not content.startswith(PDF_MAGIC):
            raise FileValidationError("File content does not match PDF signature (%PDF-).")
        return "application/pdf"
    if ext == ".docx":
        if not any(content.startswith(prefix) for prefix in ZIP_MAGIC_PREFIXES):
            raise FileValidationError("File content does not match DOCX/ZIP archive signature.")
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    raise FileValidationError(f"Unsupported extension: {ext}")


def detect_extension_and_mime(filename: str) -> Tuple[str, str]:
    _, ext = os.path.splitext(filename or "")
    ext = ext.lower()
    if ext == ".pdf":
        return ext, "application/pdf"
    if ext == ".docx":
        return ext, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return ext, "application/octet-stream"
