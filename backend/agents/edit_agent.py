"""
Edit Agent: Determines what pipeline components must regenerate after edits.

This agent implements intelligent dependency tracking to:
1. Analyze what changed in a scene
2. Determine which components need regeneration
3. Prevent unnecessary recomputation
4. Optimize the edit workflow
"""

from typing import Dict, Any, List, Set
from backend.agents.base_agent import BaseAgent
from backend.models.schemas import Scene


class EditAgent(BaseAgent):
    """
    Agent responsible for managing scene edits and regeneration.
    
    Responsibilities:
    - Analyze edit changes
    - Determine affected components
    - Prevent unnecessary regeneration
    - Optimize edit workflow
    
    Edit Rules:
    - Script change → regenerate visuals + voice + video
    - Visual change → regenerate video only
    - Voice change → regenerate video only
    """
    
    def __init__(self):
        super().__init__("edit")
        
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Determine regeneration requirements for a scene edit.
        
        Args:
            task: Contains 'scene' (current scene data), 'edit_request'
            
        Returns:
            Dictionary with regeneration flags and reasoning
        """
        self.validate_input(task, ["scene", "edit_request"])
        
        scene = task["scene"]
        edit_request = task["edit_request"]
        
        # Analyze what changed
        changes = self._analyze_changes(scene, edit_request)
        
        # Determine regeneration requirements
        regeneration_plan = self._determine_regeneration(changes)
        
        self.log_execution(task.get("task_id", "unknown"), "success", {
            "changes": list(changes),
            "regenerate": regeneration_plan
        })
        
        return {
            "changes_detected": list(changes),
            "regenerate_script": regeneration_plan["script"],
            "regenerate_visual": regeneration_plan["visual"],
            "regenerate_voice": regeneration_plan["voice"],
            "regenerate_video": regeneration_plan["video"],
            "reasoning": regeneration_plan["reasoning"],
            "status": "success"
        }
    
    def _analyze_changes(self, scene: Dict[str, Any], edit_request: Dict[str, Any]) -> Set[str]:
        """
        Analyze what fields changed in the edit request.
        
        Args:
            scene: Current scene data
            edit_request: Edit request with new values
            
        Returns:
            Set of changed field names
        """
        changes = set()
        
        # Check script change
        if "script" in edit_request:
            if edit_request["script"] != scene.get("script", ""):
                changes.add("script")
        
        # Check visual prompt change
        if "visual_prompt" in edit_request:
            if edit_request["visual_prompt"] != scene.get("visual_prompt", ""):
                changes.add("visual_prompt")
        
        # Check explicit regeneration flags
        if edit_request.get("regenerate_visual"):
            changes.add("visual")
        
        if edit_request.get("regenerate_voice"):
            changes.add("voice")
        
        return changes
    
    def _determine_regeneration(self, changes: Set[str]) -> Dict[str, Any]:
        """
        Determine which components need regeneration based on changes.
        
        Args:
            changes: Set of changed field names
            
        Returns:
            Dictionary with regeneration flags and reasoning
        """
        result = {
            "script": False,
            "visual": False,
            "voice": False,
            "video": False,
            "reasoning": []
        }
        
        # Script changes cascade to visual, voice, and video
        if "script" in changes:
            result["script"] = True
            result["visual"] = True
            result["voice"] = True
            result["video"] = True
            result["reasoning"].append(
                "Script changed: requires visual regeneration (new prompt), "
                "voice regeneration (new narration), and video rebuild"
            )
        
        # Visual prompt changes require visual and video regeneration
        if "visual_prompt" in changes:
            result["visual"] = True
            result["video"] = True
            result["reasoning"].append(
                "Visual prompt changed: requires image regeneration and video rebuild"
            )
        
        # Explicit visual regeneration
        if "visual" in changes and "visual_prompt" not in changes:
            result["visual"] = True
            result["video"] = True
            result["reasoning"].append(
                "Visual regeneration requested: requires image regeneration and video rebuild"
            )
        
        # Explicit voice regeneration
        if "voice" in changes:
            result["voice"] = True
            result["video"] = True
            result["reasoning"].append(
                "Voice regeneration requested: requires voice regeneration and video rebuild"
            )
        
        # If no changes detected but video exists, no regeneration needed
        if not changes:
            result["reasoning"].append("No changes detected: no regeneration needed")
        
        return result
    
    def get_edit_summary(self, original_scene: Scene, updated_scene: Scene) -> Dict[str, Any]:
        """
        Generate a summary of changes between two scene versions.
        
        Args:
            original_scene: Original scene data
            updated_scene: Updated scene data
            
        Returns:
            Summary of changes
        """
        changes = []
        
        if original_scene.script != updated_scene.script:
            changes.append({
                "field": "script",
                "type": "modified",
                "summary": f"Script changed from {len(original_scene.script)} to {len(updated_scene.script)} chars"
            })
        
        if original_scene.visual_path != updated_scene.visual_path:
            changes.append({
                "field": "visual",
                "type": "regenerated",
                "summary": "Visual was regenerated"
            })
        
        if original_scene.voice_path != updated_scene.voice_path:
            changes.append({
                "field": "voice",
                "type": "regenerated",
                "summary": "Voice was regenerated"
            })
        
        return {
            "scene_id": original_scene.scene_id,
            "change_count": len(changes),
            "changes": changes,
            "timestamp": updated_scene.updated_at.isoformat()
        }
