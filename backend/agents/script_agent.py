"""
Script Agent: Generates narration scripts for each scene.

This agent creates engaging narration scripts based on scene descriptions
and supports multiple tone options (technical, beginner, conversational).
"""

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from backend.config import get_settings
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import ToneType


class ScriptAgent(BaseAgent):
    """
    Agent responsible for generating narration scripts.
    
    Responsibilities:
    - Generate engaging narration for each scene
    - Maintain consistent tone throughout
    - Optimize script length for video duration
    - Include smooth transitions between scenes
    """
    
    def __init__(self):
        super().__init__("script")
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7
        )
        
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate narration script for a scene.
        
        Args:
            task: Contains 'scene_title', 'scene_description', 'tone', 
                  'previous_script' (for continuity), 'document_context'
            
        Returns:
            Dictionary with 'script' text and 'estimated_duration'
        """
        self.validate_input(task, ["scene_title", "scene_description"])
        
        scene_title = task["scene_title"]
        scene_description = task["scene_description"]
        tone = task.get("tone", ToneType.CONVERSATIONAL)
        previous_script = task.get("previous_script", "")
        document_context = task.get("document_context", "")
        
        # Tone-specific instructions
        tone_instructions = {
            ToneType.TECHNICAL: "Use precise technical language and industry terminology.",
            ToneType.BEGINNER: "Explain concepts simply. Avoid jargon. Use analogies.",
            ToneType.CONVERSATIONAL: "Be friendly and engaging. Use natural speech patterns.",
            ToneType.FORMAL: "Use professional, academic language.",
            ToneType.HUMOROUS: "Be lighthearted and entertaining while staying informative."
        }
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are a professional video script writer. 
            Write narration scripts that are:
            - 100-150 words (about 45-60 seconds when spoken)
            - Engaging and clear
            - {tone_instructions.get(tone, tone_instructions[ToneType.CONVERSATIONAL])}
            - Suitable for voiceover narration
            
            Return ONLY the script text, no additional commentary.
            """),
            ("human", """Scene Title: {scene_title}
            
Scene Description: {scene_description}

Document Context: {document_context}

Previous Scene Script (for continuity): {previous_script}

Write the narration script for this scene:""")
        ])
        
        # Generate script
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "scene_title": scene_title,
            "scene_description": scene_description,
            "document_context": document_context[:2000],
            "previous_script": previous_script[-500:] if previous_script else "None"
        })
        
        script = response.content.strip()
        
        # Estimate duration (average speaking rate: ~130 words per minute)
        word_count = len(script.split())
        estimated_duration = (word_count / 130) * 60
        
        self.log_execution(task.get("task_id", "unknown"), "success", {
            "word_count": word_count,
            "estimated_duration": estimated_duration
        })
        
        return {
            "script": script,
            "word_count": word_count,
            "estimated_duration": round(estimated_duration, 2),
            "status": "success"
        }
