"""
Base agent class that all specialized agents inherit from.
Provides common functionality for agent execution and logging.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents in the pipeline.
    
    Each agent is responsible for a specific stage of video generation:
    - Planning: Break document into scenes
    - Scripting: Generate narration scripts
    - Fact-checking: Verify claims against source
    - Visual: Generate images
    - Voice: Generate audio narration
    - Edit: Manage regeneration logic
    """
    
    def __init__(self, agent_type: str, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the agent.
        
        Args:
            agent_type: Unique identifier for the agent type
            config: Optional configuration dictionary
        """
        self.agent_type = agent_type
        self.config = config or {}
        self.execution_history: list = []
        
    @abstractmethod
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's primary task.
        
        Args:
            task: Dictionary containing task parameters
            
        Returns:
            Dictionary containing task results
        """
        pass
    
    def log_execution(self, task_id: str, status: str, result: Optional[Dict] = None):
        """Log agent execution for debugging and monitoring."""
        entry = {
            "task_id": task_id,
            "agent_type": self.agent_type,
            "status": status,
            "timestamp": datetime.utcnow().isoformat(),
            "result": result
        }
        self.execution_history.append(entry)
        logger.info(f"[{self.agent_type}] Task {task_id}: {status}")
        
    def validate_input(self, task: Dict[str, Any], required_fields: list) -> bool:
        """
        Validate that task contains all required fields.
        
        Args:
            task: Task dictionary to validate
            required_fields: List of required field names
            
        Returns:
            True if valid, raises ValueError otherwise
        """
        missing = [f for f in required_fields if f not in task]
        if missing:
            raise ValueError(f"Missing required fields: {missing}")
        return True
