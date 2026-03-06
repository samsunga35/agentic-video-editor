"""
Video Builder Service: Composes scenes into final video using MoviePy and FFmpeg.

This service:
1. Creates individual scene video clips
2. Adds subtitles to scenes
3. Stitches all scenes together
4. Optimizes output with FFmpeg
"""

import os
from typing import Dict, Any, List, Optional
from moviepy.editor import (
    ImageClip, AudioFileClip, TextClip, CompositeVideoClip,
    concatenate_videoclips, ColorClip
)
from moviepy.video.fx.all import fadein, fadeout
from backend.config import get_settings
from backend.models.schemas import Scene

settings = get_settings()


class VideoBuilder:
    """
    Service for building video content from scenes.
    
    Responsibilities:
    - Create individual scene clips (image + audio + subtitles)
    - Stitch multiple scenes into final video
    - Apply transitions and effects
    - Optimize output format
    """
    
    def __init__(self):
        """Initialize video builder with settings."""
        self.resolution = settings.VIDEO_RESOLUTION
        self.fps = settings.VIDEO_FPS
        self.videos_path = settings.VIDEOS_PATH
        
    async def build_scene_video(
        self, 
        scene: Scene,
        include_subtitles: bool = True,
        fade_duration: float = 0.5
    ) -> Dict[str, Any]:
        """
        Build a video clip for a single scene.
        
        Args:
            scene: Scene data with image, audio, and script
            include_subtitles: Whether to add subtitle text
            fade_duration: Fade in/out duration in seconds
            
        Returns:
            Dictionary with video path and duration
        """
        try:
            # Validate required files exist
            if not scene.visual_path or not os.path.exists(scene.visual_path):
                return {
                    "status": "error",
                    "error": f"Visual not found: {scene.visual_path}"
                }
            
            if not scene.voice_path or not os.path.exists(scene.voice_path):
                return {
                    "status": "error",
                    "error": f"Voice not found: {scene.voice_path}"
                }
            
            # Load audio to determine duration
            audio = AudioFileClip(scene.voice_path)
            duration = audio.duration
            
            # Create image clip with same duration as audio
            image_clip = ImageClip(scene.visual_path, duration=duration)
            
            # Resize to target resolution
            image_clip = image_clip.resize(self.resolution)
            
            # Add fade effects
            image_clip = fadein(image_clip, fade_duration)
            image_clip = fadeout(image_clip, fade_duration)
            
            # Set audio
            image_clip = image_clip.set_audio(audio)
            
            clips = [image_clip]
            
            # Add subtitles if enabled
            if include_subtitles and scene.script:
                subtitle_clip = self._create_subtitle_clip(
                    scene.script, 
                    duration,
                    self.resolution
                )
                clips.append(subtitle_clip)
            
            # Composite all clips
            final_clip = CompositeVideoClip(clips, size=self.resolution)
            
            # Generate output path
            project_dir = os.path.join(self.videos_path, scene.scene_id)
            os.makedirs(project_dir, exist_ok=True)
            
            output_path = os.path.join(
                self.videos_path,
                f"scene_{scene.scene_id}.mp4"
            )
            
            # Write video file
            final_clip.write_videofile(
                output_path,
                fps=self.fps,
                codec=settings.VIDEO_CODEC,
                audio_codec=settings.AUDIO_CODEC,
                temp_audiofile=f"temp_audio_{scene.scene_id}.m4a",
                remove_temp=True
            )
            
            # Close clips to free memory
            final_clip.close()
            image_clip.close()
            audio.close()
            
            return {
                "status": "success",
                "video_path": output_path,
                "duration": duration,
                "resolution": self.resolution
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _create_subtitle_clip(
        self, 
        script: str, 
        duration: float,
        resolution: tuple
    ) -> TextClip:
        """
        Create a subtitle text clip.
        
        Args:
            script: Script text to display
            duration: Clip duration
            resolution: Video resolution
            
        Returns:
            TextClip for subtitles
        """
        # Wrap text to fit screen
        max_chars = 80
        words = script.split()
        lines = []
        current_line = ""
        
        for word in words:
            if len(current_line) + len(word) + 1 <= max_chars:
                current_line += " " + word if current_line else word
            else:
                lines.append(current_line)
                current_line = word
        
        if current_line:
            lines.append(current_line)
        
        # Join lines with newlines
        subtitle_text = "\n".join(lines[:3])  # Max 3 lines
        
        # Create text clip
        text_clip = TextClip(
            subtitle_text,
            fontsize=36,
            color='white',
            font='Arial-Bold',
            stroke_color='black',
            stroke_width=2,
            size=(resolution[0] - 100, None),
            method='caption',
            align='center'
        )
        
        # Position at bottom center
        text_clip = text_clip.set_position(('center', resolution[1] - 150))
        text_clip = text_clip.set_duration(duration)
        
        return text_clip
    
    async def stitch_scenes(
        self, 
        scene_videos: List[str],
        output_filename: str = "final_video.mp4",
        transition_duration: float = 0.5
    ) -> Dict[str, Any]:
        """
        Stitch multiple scene videos into final video.
        
        Args:
            scene_videos: List of scene video file paths
            output_filename: Name for output file
            transition_duration: Duration of transitions between scenes
            
        Returns:
            Dictionary with final video path
        """
        try:
            # Load all scene clips
            clips = []
            for video_path in scene_videos:
                if os.path.exists(video_path):
                    clip = AudioFileClip(video_path) if video_path.endswith('.mp4') else None
                    if clip:
                        clips.append(clip)
            
            if not clips:
                return {
                    "status": "error",
                    "error": "No valid scene videos found"
                }
            
            # Concatenate clips
            final_clip = concatenate_videoclips(
                clips, 
                method="compose",
                transition=ColorClip(size=self.resolution, color=(0, 0, 0)).set_duration(transition_duration)
            )
            
            # Generate output path
            output_path = os.path.join(self.videos_path, output_filename)
            
            # Write final video
            final_clip.write_videofile(
                output_path,
                fps=self.fps,
                codec=settings.VIDEO_CODEC,
                audio_codec=settings.AUDIO_CODEC,
                temp_audiofile="temp_final_audio.m4a",
                remove_temp=True
            )
            
            # Close clips
            final_clip.close()
            for clip in clips:
                clip.close()
            
            return {
                "status": "success",
                "video_path": output_path,
                "duration": sum(clip.duration for clip in clips),
                "scene_count": len(clips)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def optimize_with_ffmpeg(self, input_path: str) -> Dict[str, Any]:
        """
        Optimize video using FFmpeg for faster rendering and smaller size.
        
        Args:
            input_path: Path to input video
            
        Returns:
            Dictionary with optimized video path
        """
        import subprocess
        
        try:
            output_path = input_path.replace('.mp4', '_optimized.mp4')
            
            # FFmpeg command for optimization
            cmd = [
                'ffmpeg',
                '-i', input_path,
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', '23',
                '-c:a', 'aac',
                '-b:a', '128k',
                '-movflags', '+faststart',
                '-y',
                output_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                # Replace original with optimized
                os.replace(output_path, input_path)
                
                return {
                    "status": "success",
                    "video_path": input_path,
                    "message": "Video optimized successfully"
                }
            else:
                return {
                    "status": "error",
                    "error": result.stderr
                }
                
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
