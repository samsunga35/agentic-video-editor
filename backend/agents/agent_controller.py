"""
Agent Controller: Orchestrates the entire agent pipeline.

This controller:
1. Routes tasks between agents
2. Tracks dependencies between pipeline stages
3. Manages scene state transitions
4. Triggers selective regeneration on edits
5. Coordinates background job execution
"""

from typing import Dict, Any, List, Optional
import uuid
from datetime import datetime
import asyncio

from backend.agents.planner_agent import PlannerAgent
from backend.agents.script_agent import ScriptAgent
from backend.agents.fact_check_agent import FactCheckAgent
from backend.agents.visual_agent import VisualAgent
from backend.agents.voice_agent import VoiceAgent
from backend.agents.edit_agent import EditAgent
from backend.models.schemas import (
    Scene, SceneStatus, PipelineState, AgentTask, ToneType
)
from backend.utils.redis_utils import RedisManager


class AgentController:
    """
    Central controller for orchestrating AI agents in the video pipeline.
    
    Pipeline Flow:
    1. Document Upload → PlannerAgent
    2. Scene Planning → ScriptAgent (per scene)
    3. Script Generation → FactCheckAgent (per scene)
    4. Fact Checking → VisualAgent (per scene)
    5. Visual Generation → VoiceAgent (per scene)
    6. Voice Generation → VideoBuilder (per scene)
    
    Edit Flow:
    1. Edit Request → EditAgent (analyze changes)
    2. Determine Regeneration → Trigger affected agents only
    3. Update Scene State → Notify completion
    """
    
    def __init__(self):
        """Initialize all agents and Redis connection."""
        self.planner = PlannerAgent()
        self.script_agent = ScriptAgent()
        self.fact_checker = FactCheckAgent()
        self.visual_agent = VisualAgent()
        self.voice_agent = VoiceAgent()
        self.edit_agent = EditAgent()
        
        self.redis = RedisManager()
        
        # Track active pipelines
        self.active_pipelines: Dict[str, PipelineState] = {}
    
    async def create_project(self, document_content: str, document_id: str) -> str:
        """
        Create a new video project from document content.
        
        Args:
            document_content: The uploaded document text
            document_id: Unique document identifier
            
        Returns:
            project_id: Unique project identifier
        """
        project_id = str(uuid.uuid4())
        
        # Initialize pipeline state
        pipeline = PipelineState(
            project_id=project_id,
            document_id=document_id,
            current_stage="planning",
            scenes=[]
        )
        
        # Store in Redis and memory
        self.active_pipelines[project_id] = pipeline
        await self.redis.set_project_state(project_id, pipeline.model_dump())
        
        return project_id
    
    async def run_pipeline(
        self, 
        project_id: str, 
        document_content: str,
        tone: ToneType = ToneType.CONVERSATIONAL
    ) -> Dict[str, Any]:
        """
        Run the full video generation pipeline.
        
        Args:
            project_id: Project identifier
            document_content: Document content for scene generation
            tone: Script tone preference
            
        Returns:
            Pipeline execution results
        """
        pipeline = self.active_pipelines.get(project_id)
        if not pipeline:
            return {"status": "error", "error": "Project not found"}
        
        try:
            # Stage 1: Planning
            pipeline.current_stage = "planning"
            plan_result = await self.planner.execute({
                "task_id": f"{project_id}_plan",
                "document_content": document_content,
                "max_scenes": 10
            })
            
            if plan_result["status"] != "success":
                raise Exception(f"Planning failed: {plan_result.get('error')}")
            
            pipeline.scenes = plan_result["scenes"]
            pipeline.completed_stages.append("planning")
            
            # Stage 2-5: Process each scene
            for i, scene in enumerate(pipeline.scenes):
                await self._process_scene(project_id, scene, document_content, tone, i)
            
            pipeline.current_stage = "completed"
            pipeline.completed_stages.append("pipeline_complete")
            
            # Save final state
            await self.redis.set_project_state(project_id, pipeline.model_dump())
            
            return {
                "status": "success",
                "project_id": project_id,
                "scene_count": len(pipeline.scenes),
                "scenes": [s.model_dump() for s in pipeline.scenes]
            }
            
        except Exception as e:
            pipeline.errors.append(str(e))
            await self.redis.set_project_state(project_id, pipeline.model_dump())
            return {
                "status": "error",
                "error": str(e),
                "project_id": project_id
            }
    
    async def _process_scene(
        self, 
        project_id: str, 
        scene: Scene, 
        document_content: str,
        tone: ToneType,
        scene_index: int
    ):
        """
        Process a single scene through all generation stages.
        
        Args:
            project_id: Project identifier
            scene: Scene to process
            document_content: Source document content
            tone: Script tone
            scene_index: Index in scene list (for continuity)
        """
        # Get previous script for continuity
        previous_script = ""
        if scene_index > 0:
            previous_script = self.active_pipelines[project_id].scenes[scene_index - 1].script
        
        # Stage 2: Script Generation
        scene.status = SceneStatus.SCRIPT_GENERATED
        script_result = await self.script_agent.execute({
            "task_id": f"{project_id}_script_{scene.scene_id}",
            "scene_title": scene.title,
            "scene_description": scene.title,  # Using title as description
            "tone": tone,
            "previous_script": previous_script,
            "document_context": document_content[:2000]
        })
        
        if script_result["status"] == "success":
            scene.script = script_result["script"]
            scene.duration = script_result["estimated_duration"]
        
        # Stage 3: Fact Checking
        scene.status = SceneStatus.FACT_CHECKED
        fact_result = await self.fact_checker.execute({
            "task_id": f"{project_id}_fact_{scene.scene_id}",
            "script": scene.script,
            "project_id": project_id
        })
        
        if fact_result["status"] == "success":
            scene.fact_checks = fact_result["fact_checks"]
        
        # Stage 4: Visual Generation (queued as background task)
        scene.status = SceneStatus.VISUAL_GENERATED
        # Note: In production, this would be queued to Redis
        
        # Stage 5: Voice Generation (queued as background task)
        scene.status = SceneStatus.VOICE_GENERATED
        # Note: In production, this would be queued to Redis
        
        # Update scene
        scene.updated_at = datetime.utcnow()
    
    async def edit_scene(
        self, 
        project_id: str, 
        scene_id: int, 
        edit_request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Handle scene edit with selective regeneration.
        
        Args:
            project_id: Project identifier
            scene_id: Scene to edit
            edit_request: Edit parameters
            
        Returns:
            Edit results with regeneration plan
        """
        pipeline = self.active_pipelines.get(project_id)
        if not pipeline:
            return {"status": "error", "error": "Project not found"}
        
        # Find the scene
        scene = None
        for s in pipeline.scenes:
            if s.scene_id == scene_id:
                scene = s
                break
        
        if not scene:
            return {"status": "error", "error": "Scene not found"}
        
        # Analyze edit with EditAgent
        edit_analysis = await self.edit_agent.execute({
            "task_id": f"{project_id}_edit_{scene_id}",
            "scene": scene.model_dump(),
            "edit_request": edit_request
        })
        
        if edit_analysis["status"] != "success":
            return edit_analysis
        
        # Apply changes
        if "script" in edit_request:
            scene.script = edit_request["script"]
        
        if "visual_prompt" in edit_request:
            scene.visual_prompt = edit_request["visual_prompt"]
        
        scene.updated_at = datetime.utcnow()
        
        # Queue regeneration jobs based on analysis
        jobs_queued = []
        
        if edit_analysis["regenerate_visual"]:
            job_id = await self.redis.queue_job(
                "generate_visual",
                {
                    "project_id": project_id,
                    "scene_id": scene_id,
                    "script": scene.script,
                    "scene_title": scene.title
                }
            )
            jobs_queued.append({"type": "visual", "job_id": job_id})
        
        if edit_analysis["regenerate_voice"]:
            job_id = await self.redis.queue_job(
                "generate_voice",
                {
                    "project_id": project_id,
                    "scene_id": scene_id,
                    "script": scene.script
                }
            )
            jobs_queued.append({"type": "voice", "job_id": job_id})
        
        if edit_analysis["regenerate_video"]:
            job_id = await self.redis.queue_job(
                "render_scene_video",
                {
                    "project_id": project_id,
                    "scene_id": scene_id
                }
            )
            jobs_queued.append({"type": "video", "job_id": job_id})
        
        # Save updated state
        await self.redis.set_project_state(project_id, pipeline.model_dump())
        
        return {
            "status": "success",
            "project_id": project_id,
            "scene_id": scene_id,
            "changes": edit_analysis["changes_detected"],
            "regeneration": {
                "script": edit_analysis["regenerate_script"],
                "visual": edit_analysis["regenerate_visual"],
                "voice": edit_analysis["regenerate_voice"],
                "video": edit_analysis["regenerate_video"]
            },
            "jobs_queued": jobs_queued,
            "reasoning": edit_analysis["reasoning"]
        }
    
    async def get_project_state(self, project_id: str) -> Optional[PipelineState]:
        """
        Get current pipeline state for a project.
        
        Args:
            project_id: Project identifier
            
        Returns:
            PipelineState or None if not found
        """
        # Check memory first
        if project_id in self.active_pipelines:
            return self.active_pipelines[project_id]
        
        # Fallback to Redis
        state_data = await self.redis.get_project_state(project_id)
        if state_data:
            return PipelineState(**state_data)
        
        return None
    
    async def regenerate_scene_component(
        self, 
        project_id: str, 
        scene_id: int, 
        component: str
    ) -> Dict[str, Any]:
        """
        Regenerate a specific component of a scene.
        
        Args:
            project_id: Project identifier
            scene_id: Scene to regenerate
            component: Component to regenerate (visual, voice, video)
            
        Returns:
            Regeneration results
        """
        pipeline = self.active_pipelines.get(project_id)
        if not pipeline:
            return {"status": "error", "error": "Project not found"}
        
        scene = None
        for s in pipeline.scenes:
            if s.scene_id == scene_id:
                scene = s
                break
        
        if not scene:
            return {"status": "error", "error": "Scene not found"}
        
        # Queue appropriate job
        if component == "visual":
            job_id = await self.redis.queue_job(
                "generate_visual",
                {
                    "project_id": project_id,
                    "scene_id": scene_id,
                    "script": scene.script,
                    "scene_title": scene.title
                }
            )
            return {"status": "queued", "job_id": job_id, "component": "visual"}
        
        elif component == "voice":
            job_id = await self.redis.queue_job(
                "generate_voice",
                {
                    "project_id": project_id,
                    "scene_id": scene_id,
                    "script": scene.script
                }
            )
            return {"status": "queued", "job_id": job_id, "component": "voice"}
        
        elif component == "video":
            job_id = await self.redis.queue_job(
                "render_scene_video",
                {
                    "project_id": project_id,
                    "scene_id": scene_id
                }
            )
            return {"status": "queued", "job_id": job_id, "component": "video"}
        
        return {"status": "error", "error": f"Unknown component: {component}"}
