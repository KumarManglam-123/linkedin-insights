import hashlib
import os
import uuid

import httpx

from app.config import get_settings

settings = get_settings()


class StorageService:
    def __init__(self):
        self._s3_client = None
        if settings.storage_enabled:
            import boto3

            self._s3_client = boto3.client(
                "s3",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
        else:
            os.makedirs(settings.local_media_dir, exist_ok=True)

    async def mirror_image(self, source_url: str) -> str:
        if not source_url:
            return source_url

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(source_url)
                response.raise_for_status()
                content = response.content
                content_type = response.headers.get("content-type", "image/jpeg")
        except Exception:
            return source_url

        extension = content_type.split("/")[-1].split(";")[0] or "jpg"
        file_hash = hashlib.md5(source_url.encode()).hexdigest()
        filename = f"{file_hash}-{uuid.uuid4().hex[:8]}.{extension}"

        if self._s3_client:
            return self._upload_to_s3(content, filename, content_type)
        return self._save_locally(content, filename)

    def _upload_to_s3(self, content: bytes, filename: str, content_type: str) -> str:
        key = f"media/{filename}"
        self._s3_client.put_object(
            Bucket=settings.aws_s3_bucket,
            Key=key,
            Body=content,
            ContentType=content_type,
            ACL="public-read",
        )
        return f"https://{settings.aws_s3_bucket}.s3.{settings.aws_region}.amazonaws.com/{key}"

    def _save_locally(self, content: bytes, filename: str) -> str:
        path = os.path.join(settings.local_media_dir, filename)
        with open(path, "wb") as f:
            f.write(content)
        return f"{settings.base_url}/{settings.local_media_dir}/{filename}"


storage_service = StorageService()
