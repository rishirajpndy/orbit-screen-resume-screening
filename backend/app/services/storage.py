from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class StorageBackend(ABC):
    """Abstract storage interface so local disk, S3, GCS, or Azure Blob can be swapped."""

    @abstractmethod
    def save(self, filename: str, content: bytes, content_type: str = "application/octet-stream") -> str:
        """Persist bytes and return an opaque storage_key."""

    @abstractmethod
    def read(self, storage_key: str) -> bytes:
        """Retrieve file bytes by storage_key."""

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        """Delete a stored object by storage_key."""


class LocalStorageBackend(StorageBackend):
    """MVP local filesystem storage under UPLOAD_DIR."""

    def __init__(self, upload_dir: str) -> None:
        self.root = Path(upload_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe(self, storage_key: str) -> Path:
        candidate = (self.root / storage_key).resolve()
        if not str(candidate).startswith(str(self.root)):
            raise ValueError("Invalid storage key path traversal detected.")
        return candidate

    def save(self, filename: str, content: bytes, content_type: str = "application/octet-stream") -> str:
        ext = Path(filename).suffix.lower()
        storage_key = f"{uuid.uuid4().hex}{ext}"
        dest = self._resolve_safe(storage_key)
        dest.write_bytes(content)
        logger.info("file_saved_local", storage_key=storage_key, size_bytes=len(content))
        return storage_key

    def read(self, storage_key: str) -> bytes:
        path = self._resolve_safe(storage_key)
        return path.read_bytes()

    def delete(self, storage_key: str) -> None:
        path = self._resolve_safe(storage_key)
        if path.exists():
            path.unlink()
            logger.info("file_deleted_local", storage_key=storage_key)


class S3StorageBackend(StorageBackend):
    """S3-compatible storage backend (AWS S3, MinIO, Cloudflare R2).

    Extension point: set STORAGE_BACKEND=s3, S3_BUCKET_NAME, and optional
    S3_ENDPOINT_URL to swap in without touching route handlers or workers.
    """

    def __init__(
        self,
        bucket_name: str,
        region: str = "us-east-1",
        endpoint_url: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
    ) -> None:
        import boto3

        self.bucket_name = bucket_name
        kwargs: dict = {"region_name": region}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url
        if access_key_id and secret_access_key:
            kwargs["aws_access_key_id"] = access_key_id
            kwargs["aws_secret_access_key"] = secret_access_key
        self.client = boto3.client("s3", **kwargs)

    def save(self, filename: str, content: bytes, content_type: str = "application/octet-stream") -> str:
        ext = Path(filename).suffix.lower()
        storage_key = f"resumes/{uuid.uuid4().hex}{ext}"
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=storage_key,
            Body=content,
            ContentType=content_type,
        )
        logger.info("file_saved_s3", bucket=self.bucket_name, storage_key=storage_key)
        return storage_key

    def read(self, storage_key: str) -> bytes:
        resp = self.client.get_object(Bucket=self.bucket_name, Key=storage_key)
        return resp["Body"].read()

    def delete(self, storage_key: str) -> None:
        self.client.delete_object(Bucket=self.bucket_name, Key=storage_key)
        logger.info("file_deleted_s3", bucket=self.bucket_name, storage_key=storage_key)


def get_storage_backend(settings: Settings) -> StorageBackend:
    if settings.STORAGE_BACKEND == "s3":
        if not settings.S3_BUCKET_NAME:
            logger.warning("s3_bucket_missing_falling_back_to_local")
            return LocalStorageBackend(settings.UPLOAD_DIR)
        return S3StorageBackend(
            bucket_name=settings.S3_BUCKET_NAME,
            region=settings.S3_REGION,
            endpoint_url=settings.S3_ENDPOINT_URL or None,
            access_key_id=settings.AWS_ACCESS_KEY_ID or None,
            secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
        )
    return LocalStorageBackend(settings.UPLOAD_DIR)
