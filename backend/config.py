"""
Configuration settings for the Agentic Video Editor backend.
All environment variables are loaded from .env file.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Settings
    APP_NAME: str = "Agentic Video Editor"
    DEBUG: bool = False
    API_V1_STR: str = "/api/v1"
    
    # OpenAI API
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # Pinecone Vector DB
    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "video-editor-docs"
    
    # ElevenLabs Voice API
    ELEVENLABS_API_KEY: str = ""
    ELEVENLABS_VOICE_ID: str = "21m00Tcm4TlvDq8ikWAM"
    
    # Stable Diffusion / Replicate
    REPLICATE_API_TOKEN: str = ""
    SD_MODEL: str = "stability-ai/stable-diffusion:ac732df83cea7fff18b8472768c88ad041fa750ff7682a21affe81863cbe77e4"
    
    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_TASK_QUEUE: str = "video_editor_queue"
    
    # Storage Paths
    STORAGE_BASE_PATH: str = "/mnt/okcomputer/output/agentic-video-editor/storage"
    IMAGES_PATH: str = "/mnt/okcomputer/output/agentic-video-editor/storage/images"
    AUDIO_PATH: str = "/mnt/okcomputer/output/agentic-video-editor/storage/audio"
    VIDEOS_PATH: str = "/mnt/okcomputer/output/agentic-video-editor/storage/videos"
    DOCUMENTS_PATH: str = "/mnt/okcomputer/output/agentic-video-editor/storage/documents"
    
    # Video Settings
    VIDEO_FPS: int = 24
    VIDEO_RESOLUTION: tuple = (1920, 1080)
    VIDEO_CODEC: str = "libx264"
    AUDIO_CODEC: str = "aac"
    
    # Agent Settings
    MAX_SCENES: int = 20
    DEFAULT_TONE: str = "conversational"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
