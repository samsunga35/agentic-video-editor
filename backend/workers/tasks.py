"""
Celery Background Tasks

This module defines all background tasks for the video pipeline:
1. generate_visual - Generate images for scenes
2. generate_voice - Generate voice narration
3. render_scene_video - Render individual scene videos
4. export_final_video - Stitch and export final video

Each task updates job status in Redis for progress tracking.
"""

import os
import asyncio
from typing import Dict, Any
from celery import shared_task
from celery.exceptions import MaxRetriesExceededError

from backend.workers.celery_app import celery_app
from backend.agents.visual_agent import VisualAgent
from backend.agents.voice_agent import VoiceAgent
from backend.services.video_builder import VideoBuilder
from backend.utils.redis_utils import RedisManager
from backend.config import get_settings

settings = get_settings()


@celery_app.task(bind=True, max_retries=3)
def generate_visual(self, project_id: str, scene_id: int, script: str, scene_title: str):
    """
    Background task to generate visual for a scene.
    
    Args:
        project_id: Project identifier
        scene_id: Scene identifier
        script: Scene script for prompt generation
        scene_title: Scene title
        
    Returns:
        Dictionary with image path
    """
    job_id = self.request.id
    redis = RedisManager()
    
    async def _generate():
        try:
            # Update job status to processing
            await redis.update_job_status(job_id, "processing", progress=10)
            
            # Create visual agent
            agent = VisualAgent()
            
            # Update progress
            await redis.update_job_status(job_id, "processing", progress=30)
            
            # Generate visual
            result = await agent.execute({
                "task_id": job_id,
                "scene_id": scene_id,
                "script": script,
                "scene_title": scene_title,
                "project_id": project_id
            })
            
            if result["status"] == "success":
                # Update job status to completed
                await redis.update_job_status(
                    job_id, 
                    "completed", 
                    progress=100,
                    result=result
                )
                
                # Update scene state
                await _update_scene_visual(project_id, scene_id, result["image_path"])
                
                return result
            else:
                raise Exception(result.get("error", "Visual generation failed"))
                
        except Exception as exc:
            # Update job status to failed
            await redis.update_job_status(
                job_id,
                "failed",
                error=str(exc)
            )
            
            # Retry with exponential backoff
            retry_count = self.request.retries
            if retry_count < 3:
                raise self.retry(exc=exc, countdown=2 ** retry_count)
            else:
                raise MaxRetriesExceededError(f"Failed after {retry_count} retries")
    
    # Run async function in sync context
    return asyncio.run(_generate())


@celery_app.task(bind=True, max_retries=3)
def generate_voice(self, project_id: str, scene_id: int, script: str):
    """
    Background task to generate voice narration for a scene.
    
    Args:
        project_id: Project identifier
        scene_id: Scene identifier
        script: Scene script to narrate
        
    Returns:
        Dictionary with audio path and duration
    """
    job_id = self.request.id
    redis = RedisManager()
    
    async def _generate():
        try:
            # Update job status
            await redis.update_job_status(job_id, "processing", progress=10)
            
            # Create voice agent
            agent = VoiceAgent()
            
            await redis.update_job_status(job_id, "processing", progress=50)
            
            # Generate voice
            result = await agent.execute({
                "task_id": job_id,
                "scene_id": scene_id,
                "script": script,
                "project_id": project_id
            })
            
            if result["status"] == "success":
                await redis.update_job_status(
                    job_id,
                    "completed",
                    progress=100,
                    result=result
                )
                
                # Update scene state
                await _update_scene_voice(
                    project_id, 
                    scene_id, 
                    result["audio_path"],
                    result["duration"]
                )
                
                return result
            else:
                raise Exception(result.get("error", "Voice generation failed"))
                
        except Exception as exc:
            await redis.update_job_status(job_id, "failed", error=str(exc))
            
            retry_count = self.request.retries
            if retry_count < 3:
                raise self.retry(exc=exc, countdown=2 ** retry_count)
            else:
                raise
    
    return asyncio.run(_generate())


@celery_app.task(bind=True, max_retries=2)
def render_scene_video(
    self, 
    project_id: str, 
    scene_id: int,
    scene_data: Dict[str, Any]
):
    """
    Background task to render video for a scene.
    
    Args:
        project_id: Project identifier
        scene_id: Scene identifier
        scene_data: Scene data including visual_path, voice_path, script
        
    Returns:
        Dictionary with video path
    """
    job_id = self.request.id
    redis = RedisManager()
    
    async def _render():
        try:
            await redis.update_job_status(job_id, "processing", progress=10)
            
            # Create video builder
            builder = VideoBuilder()
            
            # Create scene object from data
            from backend.models.schemas import Scene
            scene = Scene(**scene_data)
            
            await redis.update_job_status(job_id, "processing", progress=30)
            
            # Build scene video
            result = await builder.build_scene_video(scene)
            
            if result["status"] == "success":
                await redis.update_job_status(
                    job_id,
                    "completed",
                    progress=100,
                    result=result
                )
                
                # Update scene state
                await _update_scene_video(project_id, scene_id, result["video_path"])
                
                return result
            else:
                raise Exception(result.get("error", "Video rendering failed"))
                
        except Exception as exc:
            await redis.update_job_status(job_id, "failed", error=str(exc))
            
            retry_count = self.request.retries
            if retry_count < 2:
                raise self.retry(exc=exc, countdown=2 ** retry_count)
            else:
                raise
    
    return asyncio.run(_render())


@celery_app.task(bind=True, max_retries=2)
def export_final_video(
    self,
    project_id: str,
    scene_videos: list,
    output_filename: str = "final_video.mp4"
):
    """
    Background task to export final video by stitching scenes.
    
    Args:
        project_id: Project identifier
        scene_videos: List of scene video paths
        output_filename: Output filename
        
    Returns:
        Dictionary with final video path
    """
    job_id = self.request.id
    redis = RedisManager()
    
    async def _export():
        try:
            await redis.update_job_status(job_id, "processing", progress=10)
            
            # Create video builder
            builder = VideoBuilder()
            
            await redis.update_job_status(job_id, "processing", progress=30)
            
            # Stitch scenes
            result = await builder.stitch_scenes(scene_videos, output_filename)
            
            if result["status"] == "success":
                await redis.update_job_status(job_id, "processing", progress=80)
                
                # Optimize with FFmpeg
                optimize_result = await builder.optimize_with_ffmpeg(result["video_path"])
                
                if optimize_result["status"] == "success":
                    await redis.update_job_status(
                        job_id,
                        "completed",
                        progress=100,
                        result=result
                    )
                else:
                    # Continue even if optimization fails
                    await redis.update_job_status(
                        job_id,
                        "completed",
                        progress=100,
                        result=result
                    )
                
                return result
            else:
                raise Exception(result.get("error", "Video export failed"))
                
        except Exception as exc:
            await redis.update_job_status(job_id, "failed", error=str(exc))
            raise
    
    return asyncio.run(_export())


@celery_app.task
def cleanup_old_jobs():
    """
    Periodic task to clean up old job records from Redis.
    Runs every hour.
    """
    import datetime
    
    async def _cleanup():
        redis = RedisManager()
        r = await redis.get_redis()
        
        # Get all job keys
        job_keys = await r.keys("job:*")
        cleaned = 0
        
        for key in job_keys:
            job_data_raw = await r.hget(key, "data")
            if job_data_raw:
                import json
                job_data = json.loads(job_data_raw)
                created_at = job_data.get("created_at")
                
                if created_at:
                    created = datetime.datetime.fromisoformat(created_at)
                    age = datetime.datetime.utcnow() - created
                    
                    # Delete jobs older than 24 hours
                    if age.total_seconds() > 86400:
                        await r.delete(key)
                        cleaned += 1
        
        return {"cleaned_jobs": cleaned}
    
    return asyncio.run(_cleanup())


# Helper functions to update scene state

async def _update_scene_visual(project_id: str, scene_id: int, image_path: str):
    """Update scene with generated visual path."""
    redis = RedisManager()
    state = await redis.get_project_state(project_id)
    
    if state:
        for scene in state.get("scenes", []):
            if scene["scene_id"] == scene_id:
                scene["visual_path"] = image_path
                scene["status"] = "visual_generated"
                break
        
        await redis.set_project_state(project_id, state)


async def _update_scene_voice(project_id: str, scene_id: int, audio_path: str, duration: float):
    """Update scene with generated voice path."""
    redis = RedisManager()
    state = await redis.get_project_state(project_id)
    
    if state:
        for scene in state.get("scenes", []):
            if scene["scene_id"] == scene_id:
                scene["voice_path"] = audio_path
                scene["duration"] = duration
                scene["status"] = "voice_generated"
                break
        
        await redis.set_project_state(project_id, state)


async def _update_scene_video(project_id: str, scene_id: int, video_path: str):
    """Update scene with rendered video path."""
    redis = RedisManager()
    state = await redis.get_project_state(project_id)
    
    if state:
        for scene in state.get("scenes", []):
            if scene["scene_id"] == scene_id:
                scene["video_path"] = video_path
                scene["status"] = "video_rendered"
                break
        
        await redis.set_project_state(project_id, state)
