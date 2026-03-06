"""
Pydantic models for request/response validation and data structures.
Defines the core data models for scenes, agents, and API interactions.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from enum import Enum
from datetime import datetime


class ToneType(str, Enum):
    """Available tone options for script generation."""
    TECHNICAL = "technical"
    BEGINNER = "beginner"
    CONVERSATIONAL = "conversational"
    FORMAL = "formal"
    HUMOROUS = "humorous"


class SceneStatus(str, Enum):
    """Status of a scene in the pipeline."""
    PENDING = "pending"
    SCRIPT_GENERATED = "script_generated"
    FACT_CHECKED = "fact_checked"
    VISUAL_GENERATED = "visual_generated"
    VOICE_GENERATED = "voice_generated"
    VIDEO_RENDERED = "video_rendered"
    ERROR = "error"


class FactCheck(BaseModel):
    """Fact check result with citation reference."""
    claim: str = Field(..., description="The factual claim being verified")
    source_section: str = Field(..., description="Source document section reference")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    source_chunk: Optional[str] = Field(None, description="Original source text")


class Scene(BaseModel):
    """Core scene model representing a modular video segment."""
    scene_id: int = Field(..., description="Unique scene identifier")
    title: str = Field(..., description="Scene title")
    script: str = Field("", description="Narration script for the scene")
    visual_path: Optional[str] = Field(None, description="Path to generated image")
    voice_path: Optional[str] = Field(None, description="Path to voice audio file")
    video_path: Optional[str] = Field(None, description="Path to rendered video clip")
    source_reference: Optional[str] = Field(None, description="Source document reference")
    timestamps: Optional[Dict[str, float]] = Field(None, description="Start/end timestamps")
    status: SceneStatus = Field(SceneStatus.PENDING, description="Current scene status")
    fact_checks: List[FactCheck] = Field(default_factory=list, description="Fact check results")
    visual_prompt: Optional[str] = Field(None, description="Prompt used for image generation")
    duration: float = Field(0.0, description="Scene duration in seconds")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SceneUpdate(BaseModel):
    """Model for scene update requests."""
    scene_id: int
    script: Optional[str] = None
    visual_prompt: Optional[str] = None
    regenerate_visual: bool = False
    regenerate_voice: bool = False
    tone: Optional[ToneType] = None


class DocumentUpload(BaseModel):
    """Document upload response model."""
    document_id: str
    filename: str
    chunk_count: int
    message: str


class PipelineState(BaseModel):
    """Tracks the overall pipeline state for a project."""
    project_id: str
    document_id: Optional[str] = None
    scenes: List[Scene] = Field(default_factory=list)
    current_stage: str = Field("idle", description="Current pipeline stage")
    completed_stages: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AgentTask(BaseModel):
    """Represents a task for an agent to execute."""
    task_id: str
    agent_type: str
    project_id: str
    scene_id: Optional[int] = None
    payload: Dict[str, Any]
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class JobStatus(BaseModel):
    """Background job status model."""
    job_id: str
    job_type: str
    status: Literal["queued", "processing", "completed", "failed"]
    progress: float = Field(0.0, ge=0.0, le=100.0)
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class VideoExportRequest(BaseModel):
    """Video export request model."""
    project_id: str
    scene_ids: Optional[List[int]] = None  # None = all scenes
    format: Literal["mp4", "webm"] = "mp4"
    quality: Literal["low", "medium", "high"] = "high"
    include_subtitles: bool = True


class VideoExportResponse(BaseModel):
    """Video export response model."""
    export_id: str
    project_id: str
    status: str
    download_url: Optional[str] = None
    progress: float = 0.0


class RegenerateRequest(BaseModel):
    """Scene regeneration request."""
    scene_id: int
    regenerate_script: bool = False
    regenerate_visual: bool = False
    regenerate_voice: bool = False
    regenerate_video: bool = False
    reason: Optional[str] = None
