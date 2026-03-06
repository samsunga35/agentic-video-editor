"""
Pinecone Vector Database Utilities

This module provides functions for:
1. Document chunking and embedding
2. Storing document chunks in Pinecone
3. Querying for fact-checking and citation grounding
"""

import hashlib
from typing import List, Dict, Any
from langchain_openai import OpenAIEmbeddings
from pinecone import Pinecone, ServerlessSpec
from backend.config import get_settings

# Initialize Pinecone client
settings = get_settings()

# Global Pinecone instance
_pc = None
_index = None


def get_pinecone_client():
    """Get or create Pinecone client singleton."""
    global _pc
    if _pc is None:
        _pc = Pinecone(api_key=settings.PINECONE_API_KEY)
    return _pc


def get_pinecone_index():
    """Get or create Pinecone index singleton."""
    global _index
    if _index is None:
        pc = get_pinecone_client()
        
        # Create index if it doesn't exist
        if settings.PINECONE_INDEX_NAME not in pc.list_indexes().names():
            pc.create_index(
                name=settings.PINECONE_INDEX_NAME,
                dimension=1536,  # OpenAI embedding dimension
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region=settings.PINECONE_ENVIRONMENT
                )
            )
        
        _index = pc.Index(settings.PINECONE_INDEX_NAME)
    return _index


def chunk_document(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Split document into overlapping chunks for embedding.
    
    Args:
        text: Document text to chunk
        chunk_size: Size of each chunk in characters
        overlap: Overlap between chunks in characters
        
    Returns:
        List of text chunks
    """
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    
    return chunks


def generate_chunk_id(document_id: str, chunk_index: int) -> str:
    """
    Generate unique ID for a document chunk.
    
    Args:
        document_id: Document identifier
        chunk_index: Chunk index
        
    Returns:
        Unique chunk ID
    """
    return f"{document_id}_chunk_{chunk_index}"


async def embed_document(document_id: str, document_content: str) -> Dict[str, Any]:
    """
    Embed a document and store in Pinecone.
    
    Args:
        document_id: Unique document identifier
        document_content: Document text content
        
    Returns:
        Dictionary with chunk count and status
    """
    try:
        # Initialize embeddings
        embeddings = OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY
        )
        
        # Chunk the document
        chunks = chunk_document(document_content)
        
        # Get Pinecone index
        index = get_pinecone_index()
        
        # Process chunks in batches
        batch_size = 100
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            
            # Generate embeddings for batch
            vectors = await embeddings.aembed_documents(batch)
            
            # Prepare upsert data
            upsert_data = []
            for j, (chunk, vector) in enumerate(zip(batch, vectors)):
                chunk_index = i + j
                chunk_id = generate_chunk_id(document_id, chunk_index)
                
                upsert_data.append({
                    "id": chunk_id,
                    "values": vector,
                    "metadata": {
                        "text": chunk,
                        "document_id": document_id,
                        "chunk_index": chunk_index,
                        "chunk_count": len(chunks)
                    }
                })
            
            # Upsert to Pinecone
            index.upsert(vectors=upsert_data, namespace=document_id)
        
        return {
            "status": "success",
            "document_id": document_id,
            "chunk_count": len(chunks),
            "message": f"Document embedded into {len(chunks)} chunks"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "document_id": document_id,
            "error": str(e)
        }


async def query_pinecone(
    query: str, 
    namespace: str, 
    top_k: int = 3
) -> List[Dict[str, Any]]:
    """
    Query Pinecone for similar chunks.
    
    Args:
        query: Query text
        namespace: Document namespace (project_id)
        top_k: Number of results to return
        
    Returns:
        List of matching chunks with scores
    """
    try:
        # Initialize embeddings
        embeddings = OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY
        )
        
        # Generate query embedding
        query_vector = await embeddings.aembed_query(query)
        
        # Get Pinecone index
        index = get_pinecone_index()
        
        # Query Pinecone
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            namespace=namespace,
            include_metadata=True
        )
        
        # Format results
        matches = []
        for match in results.matches:
            matches.append({
                "id": match.id,
                "score": match.score,
                "metadata": match.metadata
            })
        
        return matches
        
    except Exception as e:
        print(f"Error querying Pinecone: {e}")
        return []


async def delete_document_embeddings(document_id: str) -> Dict[str, Any]:
    """
    Delete all embeddings for a document.
    
    Args:
        document_id: Document identifier
        
    Returns:
        Deletion status
    """
    try:
        index = get_pinecone_index()
        index.delete(delete_all=True, namespace=document_id)
        
        return {
            "status": "success",
            "document_id": document_id,
            "message": "Document embeddings deleted"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "document_id": document_id,
            "error": str(e)
        }
