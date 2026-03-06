"""
Visual Agent: Generates images for scenes using AI image generation.

This agent:
1. Creates optimized prompts for image generation
2. Calls Stable Diffusion or Replicate API
3. Stores generated images locally
4. Returns image paths for video composition
"""

from typing import Dict, Any
import os
import httpx
import aiohttp
from backend.config import get_settings
from backend.agents.base_agent import BaseAgent
from backend.utils.file_utils import save_image


class VisualAgent(BaseAgent):
    """
    Agent responsible for generating visual content for scenes.
    
    Responsibilities:
    - Generate image prompts from scene scripts
    - Call image generation APIs (Replicate/Stable Diffusion)
    - Download and store generated images
    - Return image paths for video composition
    """
    
    def __init__(self):
        super().__init__("visual")
        settings = get_settings()
        self.replicate_token = settings.REPLICATE_API_TOKEN
        self.sd_model = settings.SD_MODEL
        self.images_path = settings.IMAGES_PATH
        
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate visual for a scene.
        
        Args:
            task: Contains 'scene_id', 'script', 'scene_title', 
                  optional 'custom_prompt'
            
        Returns:
            Dictionary with 'image_path' and 'prompt_used'
        """
        self.validate_input(task, ["scene_id", "script", "scene_title"])
        
        scene_id = task["scene_id"]
        script = task["script"]
        scene_title = task["scene_title"]
        custom_prompt = task.get("custom_prompt")
        project_id = task.get("project_id", "default")
        
        # Generate or use custom prompt
        if custom_prompt:
            image_prompt = custom_prompt
        else:
            image_prompt = await self._generate_prompt(scene_title, script)
        
        # Generate image using Replicate
        image_url = await self._generate_image(image_prompt)
        
        if not image_url:
            return {
                "status": "error",
                "error": "Failed to generate image"
            }
        
        # Download and save image
        image_path = await self._download_image(
            image_url, 
            project_id, 
            scene_id
        )
        
        self.log_execution(task.get("task_id", "unknown"), "success", {
            "image_path": image_path,
            "prompt": image_prompt[:100]
        })
        
        return {
            "image_path": image_path,
            "prompt_used": image_prompt,
            "status": "success"
        }
    
    async def _generate_prompt(self, scene_title: str, script: str) -> str:
        """
        Generate an optimized image generation prompt from scene content.
        
        Args:
            scene_title: Title of the scene
            script: Narration script
            
        Returns:
            Optimized prompt for image generation
        """
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate
        
        settings = get_settings()
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7
        )
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Create a detailed image generation prompt for Stable Diffusion.
            The prompt should:
            - Describe a visually engaging scene
            - Include style keywords (cinematic, professional, high quality)
            - Be 50-100 words
            - Focus on visual elements, not text
            
            Return ONLY the prompt text."""),
            ("human", """Scene Title: {scene_title}
            
Script: {script}

Create an image generation prompt:""")
        ])
        
        chain = prompt | llm
        response = await chain.ainvoke({
            "scene_title": scene_title,
            "script": script[:500]
        })
        
        return response.content.strip()
    
    async def _generate_image(self, prompt: str) -> str:
        """
        Generate image using Replicate API.
        
        Args:
            prompt: Image generation prompt
            
        Returns:
            URL of generated image
        """
        if not self.replicate_token:
            # Return placeholder if no API token
            return "https://via.placeholder.com/1920x1080?text=Generated+Image"
        
        headers = {
            "Authorization": f"Token {self.replicate_token}",
            "Content-Type": "application/json"
        }
        
        data = {
            "version": self.sd_model,
            "input": {
                "prompt": prompt,
                "width": 1920,
                "height": 1080,
                "num_outputs": 1,
                "guidance_scale": 7.5,
                "num_inference_steps": 50
            }
        }
        
        async with aiohttp.ClientSession() as session:
            # Start prediction
            async with session.post(
                "https://api.replicate.com/v1/predictions",
                headers=headers,
                json=data
            ) as response:
                if response.status != 201:
                    return None
                    
                result = await response.json()
                prediction_id = result["id"]
                
                # Poll for completion
                while True:
                    async with session.get(
                        f"https://api.replicate.com/v1/predictions/{prediction_id}",
                        headers=headers
                    ) as poll_response:
                        poll_result = await poll_response.json()
                        
                        if poll_result["status"] == "succeeded":
                            return poll_result["output"][0]
                        elif poll_result["status"] == "failed":
                            return None
                        
                        import asyncio
                        await asyncio.sleep(1)
    
    async def _download_image(self, image_url: str, project_id: str, scene_id: int) -> str:
        """
        Download and save generated image locally.
        
        Args:
            image_url: URL of the generated image
            project_id: Project identifier
            scene_id: Scene identifier
            
        Returns:
            Local path to saved image
        """
        # Create project directory
        project_dir = os.path.join(self.images_path, project_id)
        os.makedirs(project_dir, exist_ok=True)
        
        # Generate filename
        filename = f"scene_{scene_id}.png"
        image_path = os.path.join(project_dir, filename)
        
        # Download image
        async with aiohttp.ClientSession() as session:
            async with session.get(image_url) as response:
                if response.status == 200:
                    with open(image_path, 'wb') as f:
                        f.write(await response.read())
        
        return image_path
