"""
Redis Utilities for Task Queue, Caching, and State Management

This module provides:
1. Task queue management for background jobs
2. Pipeline state caching
3. Job status tracking
4. Pub/Sub for real-time updates
"""

import json
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime
import redis.asyncio as redis
from backend.config import get_settings

settings = get_settings()


class RedisManager:
    """
    Manager class for Redis operations.
    
    Handles:
    - Task queue operations
    - Project state storage
    - Job status tracking
    - Pub/Sub messaging
    """
    
    def __init__(self):
        """Initialize Redis connection."""
        self.redis_url = settings.REDIS_URL
        self.task_queue = settings.REDIS_TASK_QUEUE
        self._redis: Optional[redis.Redis] = None
    
    async def get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self._redis is None:
            self._redis = await redis.from_url(
                self.redis_url,
                decode_responses=True
            )
        return self._redis
    
    # Task Queue Operations
    
    async def queue_job(self, job_type: str, payload: Dict[str, Any]) -> str:
        """
        Add a job to the task queue.
        
        Args:
            job_type: Type of job (generate_visual, generate_voice, etc.)
            payload: Job parameters
            
        Returns:
            Job ID
        """
        job_id = str(uuid.uuid4())
        
        job_data = {
            "job_id": job_id,
            "job_type": job_type,
            "payload": payload,
            "status": "queued",
            "progress": 0.0,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        r = await self.get_redis()
        
        # Add to task queue (list)
        await r.lpush(self.task_queue, json.dumps(job_data))
        
        # Store job details (hash)
        await r.hset(f"job:{job_id}", mapping={
            "data": json.dumps(job_data)
        })
        
        return job_id
    
    async def get_next_job(self) -> Optional[Dict[str, Any]]:
        """
        Get the next job from the queue (blocking pop).
        
        Returns:
            Job data or None if queue is empty
        """
        r = await self.get_redis()
        
        # Blocking pop from queue (timeout 1 second)
        result = await r.brpop(self.task_queue, timeout=1)
        
        if result:
            _, job_json = result
            return json.loads(job_json)
        
        return None
    
    async def update_job_status(
        self, 
        job_id: str, 
        status: str, 
        progress: float = None,
        result: Dict[str, Any] = None,
        error: str = None
    ):
        """
        Update job status and progress.
        
        Args:
            job_id: Job identifier
            status: New status (processing, completed, failed)
            progress: Progress percentage (0-100)
            result: Job result data
            error: Error message if failed
        """
        r = await self.get_redis()
        
        # Get current job data
        job_data_raw = await r.hget(f"job:{job_id}", "data")
        if not job_data_raw:
            return
        
        job_data = json.loads(job_data_raw)
        
        # Update fields
        job_data["status"] = status
        job_data["updated_at"] = datetime.utcnow().isoformat()
        
        if progress is not None:
            job_data["progress"] = progress
        
        if result is not None:
            job_data["result"] = result
        
        if error is not None:
            job_data["error"] = error
        
        # Save updated data
        await r.hset(f"job:{job_id}", mapping={
            "data": json.dumps(job_data)
        })
        
        # Publish status update for WebSocket clients
        await r.publish(f"job_updates:{job_id}", json.dumps(job_data))
    
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get current status of a job.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job status data or None
        """
        r = await self.get_redis()
        
        job_data_raw = await r.hget(f"job:{job_id}", "data")
        if job_data_raw:
            return json.loads(job_data_raw)
        
        return None
    
    async def get_job_history(self, project_id: str) -> List[Dict[str, Any]]:
        """
        Get job history for a project.
        
        Args:
            project_id: Project identifier
            
        Returns:
            List of job status data
        """
        r = await self.get_redis()
        
        # Get all job keys for this project
        job_keys = await r.keys(f"job:*")
        jobs = []
        
        for key in job_keys:
            job_data_raw = await r.hget(key, "data")
            if job_data_raw:
                job_data = json.loads(job_data_raw)
                payload = job_data.get("payload", {})
                if payload.get("project_id") == project_id:
                    jobs.append(job_data)
        
        # Sort by creation time
        jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        return jobs
    
    # Project State Operations
    
    async def set_project_state(self, project_id: str, state: Dict[str, Any]):
        """
        Store project pipeline state.
        
        Args:
            project_id: Project identifier
            state: Pipeline state dictionary
        """
        r = await self.get_redis()
        
        await r.hset(f"project:{project_id}", mapping={
            "data": json.dumps(state),
            "updated_at": datetime.utcnow().isoformat()
        })
    
    async def get_project_state(self, project_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve project pipeline state.
        
        Args:
            project_id: Project identifier
            
        Returns:
            Pipeline state dictionary or None
        """
        r = await self.get_redis()
        
        state_raw = await r.hget(f"project:{project_id}", "data")
        if state_raw:
            return json.loads(state_raw)
        
        return None
    
    async def delete_project_state(self, project_id: str):
        """
        Delete project state from Redis.
        
        Args:
            project_id: Project identifier
        """
        r = await self.get_redis()
        await r.delete(f"project:{project_id}")
    
    # Caching Operations
    
    async def cache_agent_output(
        self, 
        agent_type: str, 
        cache_key: str, 
        output: Dict[str, Any],
        ttl: int = 3600
    ):
        """
        Cache agent output to avoid recomputation.
        
        Args:
            agent_type: Type of agent
            cache_key: Unique cache key
            output: Agent output to cache
            ttl: Time-to-live in seconds
        """
        r = await self.get_redis()
        
        cache_data = {
            "output": output,
            "cached_at": datetime.utcnow().isoformat()
        }
        
        await r.setex(
            f"cache:{agent_type}:{cache_key}",
            ttl,
            json.dumps(cache_data)
        )
    
    async def get_cached_output(
        self, 
        agent_type: str, 
        cache_key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve cached agent output.
        
        Args:
            agent_type: Type of agent
            cache_key: Unique cache key
            
        Returns:
            Cached output or None
        """
        r = await self.get_redis()
        
        cached_raw = await r.get(f"cache:{agent_type}:{cache_key}")
        if cached_raw:
            cached_data = json.loads(cached_raw)
            return cached_data.get("output")
        
        return None
    
    # Pub/Sub for Real-time Updates
    
    async def publish_update(self, channel: str, message: Dict[str, Any]):
        """
        Publish message to a channel.
        
        Args:
            channel: Channel name
            message: Message to publish
        """
        r = await self.get_redis()
        await r.publish(channel, json.dumps(message))
    
    async def subscribe_to_channel(self, channel: str):
        """
        Subscribe to a channel for updates.
        
        Args:
            channel: Channel name
            
        Returns:
            Pub/Sub object
        """
        r = await self.get_redis()
        pubsub = r.pubsub()
        await pubsub.subscribe(channel)
        return pubsub
