from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"
    s3_endpoint: str = "http://minio:9000"
    s3_access_key: str = "minio"
    s3_secret_key: str = ""
    s3_bucket: str = "textile"
    internal_api_token: str = ""
    max_zip_entries: int = 500
    max_zip_uncompressed_bytes: int = 500 * 1024 * 1024


settings = Settings()
