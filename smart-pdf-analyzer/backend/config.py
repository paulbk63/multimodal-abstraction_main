from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Set

class Settings(BaseSettings):
    backend_host: str = Field(default="127.0.0.1")
    backend_port: int = Field(default=8000)
    frontend_port: int = Field(default=8501)
    ollama_base_url: str = Field(default="http://localhost:11434")
    text_model: str = Field(default="llama3")
    vision_model: str = Field(default="llava:7b")
    upload_dir: str = Field(default="backend/static/uploads")
    max_file_size_mb: int = Field(default=20)
    allowed_extensions: str = Field(default=".pdf")
    debug: bool = Field(default=True)
    secret_key: str = Field(default="smart-pdf-analyzer-secret-2024")

    @property
    def allowed_extensions_set(self) -> Set[str]:
        return {ext.strip().lower() for ext in self.allowed_extensions.split(",")}

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
