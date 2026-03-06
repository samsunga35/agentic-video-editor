"""
Planner Agent: Breaks uploaded documents into structured scenes.

This agent analyzes the document content and creates a scene breakdown
that serves as the foundation for the entire video generation pipeline.
"""

from typing import Dict, Any, List
import json
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from backend.config import get_settings
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import Scene, SceneStatus


class PlannerAgent(BaseAgent):
    """
    Agent responsible for planning video scenes from document content.
    
    Responsibilities:
    - Analyze document structure and content
    - Identify logical scene breaks
    - Create scene titles and descriptions
    - Determine scene ordering and flow
    """
    
    def __init__(self):
        super().__init__("planner")
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7
        )
        
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute scene planning from document content.
        
        Args:
            task: Contains 'document_content' and optional 'max_scenes'
            
        Returns:
            Dictionary with 'scenes' list and 'scene_count'
        """
        self.validate_input(task, ["document_content"])
        
        document_content = task["document_content"]
        max_scenes = task.get("max_scenes", get_settings().MAX_SCENES)
        
        # Create planning prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a video production planner. Your task is to break down a document 
            into logical video scenes. Each scene should:
            - Cover a distinct topic or concept
            - Be 30-60 seconds when narrated
            - Flow naturally from one to the next
            - Include a clear title and brief description
            
            Return ONLY a JSON array with this structure:
            [
              {
                "scene_id": 1,
                "title": "Scene Title",
                "description": "Brief description of what this scene covers",
                "key_points": ["point 1", "point 2"]
              }
            ]
            """),
            ("human", "Break this document into up to {max_scenes} scenes:\n\n{document_content}")
        ])
        
        # Generate scene plan
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "document_content": document_content[:8000],  # Limit context
            "max_scenes": max_scenes
        })
        
        # Parse the response
        try:
            content = response.content
            # Extract JSON if wrapped in markdown
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
                
            scene_data = json.loads(content.strip())
            
            # Convert to Scene objects
            scenes = []
            for i, data in enumerate(scene_data):
                scene = Scene(
                    scene_id=data.get("scene_id", i + 1),
                    title=data["title"],
                    script="",  # Will be filled by ScriptAgent
                    source_reference=f"Section {i+1}",
                    status=SceneStatus.PENDING
                )
                scenes.append(scene)
                
            self.log_execution(task.get("task_id", "unknown"), "success", {
                "scene_count": len(scenes)
            })
            
            return {
                "scenes": scenes,
                "scene_count": len(scenes),
                "status": "success"
            }
            
        except json.JSONDecodeError as e:
            self.log_execution(task.get("task_id", "unknown"), "error", {"error": str(e)})
            return {
                "scenes": [],
                "scene_count": 0,
                "status": "error",
                "error": f"Failed to parse scene plan: {str(e)}"
            }
