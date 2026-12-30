from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_port: int = 8080
    app_secret_key: str
    internal_api_token: str
    database_url: str
    redis_url: str
    max_upload_mb: int = 20
    max_pdf_pages: int = 20
    max_image_pixels: int = 25_000_000
    ocr_language: str = "ara+eng"
    upload_dir: str = "/var/lib/openmcp/uploads"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
