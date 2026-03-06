"""
Voice Agent: Generates voice narration using ElevenLabs API.

This agent:
1. Takes script text as input
2. Calls ElevenLabs API for text-to-speech
3. Saves audio files locally
4. Returns audio paths for video composition
"""

from typing import Dict, Any
import os
import aiohttp
from backend.config import get_settings
from backend.agents.base_agent import BaseAgent


class VoiceAgent(BaseAgent):
    """
    Agent responsible for generating voice narration.
    
    Responsibilities:
    - Convert script text to speech
    - Use ElevenLabs API for high-quality voice
    - Save audio files locally
    - Return audio paths for video composition
    """
    
    def __init__(self):
        super().__init__("voice")
        settings = get_settings()
        self.api_key = settings.ELEVENLABS_API_KEY
        self.voice_id = settings.ELEVENLABS_VOICE_ID
        self.audio_path = settings.AUDIO_PATH
        
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate voice narration for a scene.
        
        Args:
            task: Contains 'scene_id', 'script', 'project_id'
            
        Returns:
            Dictionary with 'audio_path' and 'duration'
        """
        self.validate_input(task, ["scene_id", "script", "project_id"])
        
        scene_id = task["scene_id"]
        script = task["script"]
        project_id = task["project_id"]
        
        # Generate audio using ElevenLabs
        audio_path = await self._generate_speech(script, project_id, scene_id)
        
        if not audio_path:
            return {
                "status": "error",
                "error": "Failed to generate voice"
            }
        
        # Get audio duration
        duration = await self._get_audio_duration(audio_path)
        
        self.log_execution(task.get("task_id", "unknown"), "success", {
            "audio_path": audio_path,
            "duration": duration
        })
        
        return {
            "audio_path": audio_path,
            "duration": duration,
            "status": "success"
        }
    
    async def _generate_speech(self, text: str, project_id: str, scene_id: int) -> str:
        """
        Generate speech using ElevenLabs API.
        
        Args:
            text: Script text to convert to speech
            project_id: Project identifier
            scene_id: Scene identifier
            
        Returns:
            Local path to saved audio file
        """
        if not self.api_key:
            # Create placeholder if no API key
            return await self._create_placeholder_audio(project_id, scene_id)
        
        # Create project directory
        project_dir = os.path.join(self.audio_path, project_id)
        os.makedirs(project_dir, exist_ok=True)
        
        # Generate filename
        filename = f"scene_{scene_id}.mp3"
        audio_path = os.path.join(project_dir, filename)
        
        # ElevenLabs API endpoint
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }
        
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=data) as response:
                if response.status == 200:
                    with open(audio_path, 'wb') as f:
                        f.write(await response.read())
                    return audio_path
                else:
                    # Fallback to placeholder
                    return await self._create_placeholder_audio(project_id, scene_id)
    
    async def _create_placeholder_audio(self, project_id: str, scene_id: int) -> str:
        """
        Create a placeholder audio file when API is unavailable.
        
        Args:
            project_id: Project identifier
            scene_id: Scene identifier
            
        Returns:
            Path to placeholder audio
        """
        from pydub import AudioSegment
        
        project_dir = os.path.join(self.audio_path, project_id)
        os.makedirs(project_dir, exist_ok=True)
        
        filename = f"scene_{scene_id}.mp3"
        audio_path = os.path.join(project_dir, filename)
        
        # Create silent audio (3 seconds)
        silence = AudioSegment.silent(duration=3000)
        silence.export(audio_path, format="mp3")
        
        return audio_path
    
    async def _get_audio_duration(self, audio_path: str) -> float:
        """
        Get duration of audio file in seconds.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0  # Convert ms to seconds
        except Exception:
            return 3.0  # Default duration
