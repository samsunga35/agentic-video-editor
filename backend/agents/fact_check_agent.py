"""
Fact Check Agent: Verifies claims in scripts against source document.

This agent uses Pinecone vector database to:
1. Extract factual claims from generated scripts
2. Query the vector DB for source evidence
3. Attach citation references to scenes
"""

from typing import Dict, Any, List
import json
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from backend.config import get_settings
from backend.agents.base_agent import BaseAgent
from backend.utils.pinecone_utils import query_pinecone


class FactCheckAgent(BaseAgent):
    """
    Agent responsible for fact-checking script content.
    
    Responsibilities:
    - Extract factual claims from scripts
    - Query vector database for source evidence
    - Calculate confidence scores
    - Attach source references to scenes
    """
    
    def __init__(self):
        super().__init__("fact_check")
        settings = get_settings()
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.3  # Lower temperature for factual tasks
        )
        
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fact-check a script against source document.
        
        Args:
            task: Contains 'script' and 'project_id' (for Pinecone namespace)
            
        Returns:
            Dictionary with 'fact_checks' list
        """
        self.validate_input(task, ["script", "project_id"])
        
        script = task["script"]
        project_id = task["project_id"]
        
        # Step 1: Extract factual claims from script
        claims = await self._extract_claims(script)
        
        # Step 2: Verify each claim against source document
        fact_checks = []
        for claim in claims:
            verification = await self._verify_claim(claim, project_id)
            if verification:
                fact_checks.append(verification)
        
        self.log_execution(task.get("task_id", "unknown"), "success", {
            "claims_found": len(claims),
            "fact_checks": len(fact_checks)
        })
        
        return {
            "fact_checks": fact_checks,
            "claims_count": len(claims),
            "verified_count": len(fact_checks),
            "status": "success"
        }
    
    async def _extract_claims(self, script: str) -> List[str]:
        """
        Extract factual claims from script text.
        
        Args:
            script: The narration script
            
        Returns:
            List of factual claims as strings
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Extract factual claims from the provided script.
            Factual claims are statements that:
            - Contain specific numbers, dates, or statistics
            - Make assertions about reality that can be verified
            - Reference specific studies, research, or findings
            
            Return ONLY a JSON array of claim strings. Example:
            ["Claim 1", "Claim 2", "Claim 3"]
            """),
            ("human", "Script:\n{script}\n\nExtract factual claims:")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"script": script})
        
        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
                
            claims = json.loads(content.strip())
            return claims if isinstance(claims, list) else []
        except json.JSONDecodeError:
            return []
    
    async def _verify_claim(self, claim: str, project_id: str) -> Dict[str, Any]:
        """
        Verify a single claim against the source document.
        
        Args:
            claim: The factual claim to verify
            project_id: Project namespace in Pinecone
            
        Returns:
            Fact check result dictionary or None
        """
        # Query Pinecone for similar chunks
        matches = await query_pinecone(claim, project_id, top_k=3)
        
        if not matches:
            return None
        
        # Use the best match for verification
        best_match = matches[0]
        confidence = best_match.get("score", 0)
        
        # Only return if confidence is above threshold
        if confidence > 0.7:
            return {
                "claim": claim,
                "source_section": f"Section {best_match.get('metadata', {}).get('chunk_index', 'Unknown')}",
                "confidence": round(confidence, 2),
                "source_chunk": best_match.get("metadata", {}).get("text", "")[:200]
            }
        
        return None
