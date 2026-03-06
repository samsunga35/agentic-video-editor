"""
FastAPI Routes for Agentic Video Editor

This module defines all REST API endpoints:
- Document upload and processing
- Scene generation and management
- Script, visual, and voice generation
- Scene editing with selective regeneration
- Video export
"""

from typing import List, Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.responses import FileResponse, JSONResponse
import uuid
import os

from backend.models.schemas import (
    Scene, SceneUpdate, PipelineState, VideoExportRequest, 
    VideoExportResponse, RegenerateRequest, JobStatus, ToneType
)
from backend.agents.agent_controller import AgentController
from backend.utils.file_utils import save_uploaded_file, parse_document, ensure_directories
from backend.utils.pinecone_utils import embed_document
from backend.utils.redis_utils import RedisManager
from backend.workers.tasks import (
    generate_visual, generate_voice, render_scene_video, export_final_video
)
from backend.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/api/v1")

# Initialize components
agent_controller = AgentController()
redis_manager = RedisManager()

# Ensure directories exist
ensure_directories()


# ==================== Document Routes ====================

@router.post("/upload-document")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload a document and process it for scene generation.
    
    - Saves the file locally
    - Parses content (PDF, DOCX, TXT)
    - Embeds document in Pinecone for fact-checking
    - Returns document ID for subsequent operations
    """
    try:
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Read file content
        content = await file.read()
        
        # Save file
        file_info = await save_uploaded_file(content, file.filename, document_id)
        
        # Parse document
        parse_result = await parse_document(file_info["saved_path"])
        
        if parse_result["status"] != "success":
            raise HTTPException(status_code=400, detail=parse_result["error"])
        
        # Embed document in Pinecone (background task)
        background_tasks.add_task(
            embed_document,
            document_id,
            parse_result["content"]
        )
        
        return {
            "document_id": document_id,
            "filename": file.filename,
            "content_length": len(parse_result["content"]),
            "chunk_count": len(parse_result["content"]) // 500,  # Approximate
            "message": "Document uploaded and processing started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Scene Generation Routes ====================

@router.post("/generate-scenes")
async def generate_scenes(
    document_id: str,
    tone: ToneType = ToneType.CONVERSATIONAL
):
    """
    Generate scenes from uploaded document.
    
    - Creates a new project
    - Runs PlannerAgent to break document into scenes
    - Returns project ID and scene outline
    """
    try:
        # Get document content (would be retrieved from storage in production)
        # For now, we'll create the project and return ID
        
        project_id = await agent_controller.create_project("", document_id)
        
        return {
            "project_id": project_id,
            "document_id": document_id,
            "status": "created",
            "message": "Project created. Run pipeline to generate scenes."
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/run-pipeline")
async def run_pipeline(
    project_id: str,
    document_content: str,
    tone: ToneType = ToneType.CONVERSATIONAL
):
    """
    Run the full video generation pipeline.
    
    - PlannerAgent: Breaks document into scenes
    - ScriptAgent: Generates narration for each scene
    - FactCheckAgent: Verifies claims
    - Queues visual and voice generation as background tasks
    """
    try:
        result = await agent_controller.run_pipeline(
            project_id=project_id,
            document_content=document_content,
            tone=tone
        )
        
        if result["status"] != "success":
            raise HTTPException(status_code=400, detail=result.get("error"))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Component Generation Routes ====================

@router.post("/generate-script")
async def generate_script(
    project_id: str,
    scene_id: int,
    scene_title: str,
    scene_description: str,
    tone: ToneType = ToneType.CONVERSATIONAL,
    document_context: str = ""
):
    """
    Generate narration script for a specific scene.
    
    Uses ScriptAgent to create engaging narration based on scene content.
    """
    try:
        from backend.agents.script_agent import ScriptAgent
        
        agent = ScriptAgent()
        result = await agent.execute({
            "task_id": f"{project_id}_script_{scene_id}",
            "scene_title": scene_title,
            "scene_description": scene_description,
            "tone": tone,
            "document_context": document_context
        })
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-visuals")
async def generate_visuals(
    project_id: str,
    scene_id: int,
    script: str,
    scene_title: str,
    background_tasks: BackgroundTasks
):
    """
    Queue visual generation for a scene.
    
    Uses background task to generate image via Replicate/Stable Diffusion.
    Returns job ID for tracking progress.
    """
    try:
        # Queue background task
        job = generate_visual.delay(project_id, scene_id, script, scene_title)
        
        return {
            "status": "queued",
            "job_id": job.id,
            "message": "Visual generation queued"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-voice")
async def generate_voice(
    project_id: str,
    scene_id: int,
    script: str,
    background_tasks: BackgroundTasks
):
    """
    Queue voice generation for a scene.
    
    Uses background task to generate narration via ElevenLabs.
    Returns job ID for tracking progress.
    """
    try:
        # Queue background task
        job = generate_voice.delay(project_id, scene_id, script)
        
        return {
            "status": "queued",
            "job_id": job.id,
            "message": "Voice generation queued"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Scene Management Routes ====================

@router.get("/scenes")
async def get_scenes(project_id: str):
    """
    Get all scenes for a project.
    
    Returns complete scene data including script, visual, voice paths, and status.
    """
    try:
        pipeline = await agent_controller.get_project_state(project_id)
        
        if not pipeline:
            raise HTTPException(status_code=404, detail="Project not found")
        
        return {
            "project_id": project_id,
            "scene_count": len(pipeline.scenes),
            "current_stage": pipeline.current_stage,
            "scenes": [scene.model_dump() for scene in pipeline.scenes]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scenes/{scene_id}")
async def get_scene(project_id: str, scene_id: int):
    """
    Get a specific scene by ID.
    """
    try:
        pipeline = await agent_controller.get_project_state(project_id)
        
        if not pipeline:
            raise HTTPException(status_code=404, detail="Project not found")
        
        for scene in pipeline.scenes:
            if scene.scene_id == scene_id:
                return scene.model_dump()
        
        raise HTTPException(status_code=404, detail="Scene not found")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/edit-scene")
async def edit_scene(
    project_id: str,
    update: SceneUpdate
):
    """
    Edit a scene with intelligent regeneration.
    
    EditAgent analyzes changes and determines which components need regeneration:
    - Script change → regenerate visuals + voice + video
    - Visual change → regenerate video only
    - Voice change → regenerate video only
    
    Only affected components are regenerated, preserving unchanged work.
    """
    try:
        edit_request = update.model_dump()
        
        result = await agent_controller.edit_scene(
            project_id=project_id,
            scene_id=update.scene_id,
            edit_request=edit_request
        )
        
        if result["status"] != "success":
            raise HTTPException(status_code=400, detail=result.get("error"))
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/regenerate-scene")
async def regenerate_scene(
    project_id: str,
    request: RegenerateRequest
):
    """
    Regenerate specific components of a scene.
    
    Explicitly triggers regeneration of script, visual, voice, or video.
    """
    try:
        results = []
        
        if request.regenerate_script:
            # Script regeneration would require document context
            results.append({"component": "script", "status": "not_implemented"})
        
        if request.regenerate_visual:
            job = generate_visual.delay(
                project_id, 
                request.scene_id, 
                "",  # Would get from scene
                ""   # Would get from scene
            )
            results.append({"component": "visual", "job_id": job.id, "status": "queued"})
        
        if request.regenerate_voice:
            job = generate_voice.delay(
                project_id,
                request.scene_id,
                ""  # Would get from scene
            )
            results.append({"component": "voice", "job_id": job.id, "status": "queued"})
        
        if request.regenerate_video:
            # Would need scene data
            results.append({"component": "video", "status": "not_implemented"})
        
        return {
            "project_id": project_id,
            "scene_id": request.scene_id,
            "regeneration_results": results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Job Status Routes ====================

@router.get("/job-status/{job_id}")
async def get_job_status(job_id: str):
    """
    Get status of a background job.
    
    Returns current status, progress percentage, and result if completed.
    """
    try:
        status = await redis_manager.get_job_status(job_id)
        
        if not status:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/project-jobs/{project_id}")
async def get_project_jobs(project_id: str):
    """
    Get all jobs for a project.
    """
    try:
        jobs = await redis_manager.get_job_history(project_id)
        return {
            "project_id": project_id,
            "job_count": len(jobs),
            "jobs": jobs
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Video Export Routes ====================

@router.post("/export-video")
async def export_video(
    request: VideoExportRequest,
    background_tasks: BackgroundTasks
):
    """
    Export final video by stitching all scenes.
    
    Queues video export as background task.
    Returns export job ID for tracking.
    """
    try:
        # Get project scenes
        pipeline = await agent_controller.get_project_state(request.project_id)
        
        if not pipeline:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Collect scene video paths
        scene_videos = []
        for scene in pipeline.scenes:
            if scene.video_path and os.path.exists(scene.video_path):
                scene_videos.append(scene.video_path)
        
        if not scene_videos:
            raise HTTPException(status_code=400, detail="No rendered scenes found")
        
        # Queue export task
        job = export_final_video.delay(
            request.project_id,
            scene_videos,
            f"final_video_{request.project_id}.mp4"
        )
        
        return {
            "export_id": job.id,
            "project_id": request.project_id,
            "status": "queued",
            "scene_count": len(scene_videos),
            "message": "Video export queued"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download-video/{project_id}")
async def download_video(project_id: str):
    """
    Download the exported final video.
    """
    try:
        video_path = os.path.join(
            settings.VIDEOS_PATH,
            f"final_video_{project_id}.mp4"
        )
        
        if not os.path.exists(video_path):
            raise HTTPException(status_code=404, detail="Video not found")
        
        return FileResponse(
            video_path,
            media_type="video/mp4",
            filename=f"video_{project_id}.mp4"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Health Check ====================

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Agentic Video Editor API",
        "version": "1.0.0"
    }
