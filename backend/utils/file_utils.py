"""
File Utilities for Document Processing and Storage

This module provides:
1. Document parsing (PDF, DOCX, TXT)
2. File upload handling
3. Image saving and retrieval
4. Path management
"""

import os
import uuid
from typing import Dict, Any, Optional
from pathlib import Path

# Try to import document parsers
try:
    import pypdf
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

try:
    import docx
    DOCX_SUPPORT = True
except ImportError:
    DOCX_SUPPORT = False

from backend.config import get_settings

settings = get_settings()


async def save_uploaded_file(
    file_content: bytes, 
    filename: str,
    document_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Save uploaded file to storage.
    
    Args:
        file_content: Raw file bytes
        filename: Original filename
        document_id: Optional document ID (generated if not provided)
        
    Returns:
        Dictionary with saved file info
    """
    if document_id is None:
        document_id = str(uuid.uuid4())
    
    # Create documents directory
    doc_dir = settings.DOCUMENTS_PATH
    os.makedirs(doc_dir, exist_ok=True)
    
    # Generate safe filename
    safe_filename = f"{document_id}_{filename}"
    file_path = os.path.join(doc_dir, safe_filename)
    
    # Save file
    with open(file_path, 'wb') as f:
        f.write(file_content)
    
    return {
        "document_id": document_id,
        "filename": filename,
        "saved_path": file_path,
        "size_bytes": len(file_content)
    }


async def parse_document(file_path: str) -> Dict[str, Any]:
    """
    Parse document and extract text content.
    
    Args:
        file_path: Path to document file
        
    Returns:
        Dictionary with extracted text and metadata
    """
    file_ext = Path(file_path).suffix.lower()
    
    if file_ext == '.pdf':
        return await parse_pdf(file_path)
    elif file_ext == '.docx':
        return await parse_docx(file_path)
    elif file_ext == '.txt':
        return await parse_txt(file_path)
    else:
        return {
            "status": "error",
            "error": f"Unsupported file format: {file_ext}",
            "content": ""
        }


async def parse_pdf(file_path: str) -> Dict[str, Any]:
    """
    Parse PDF document.
    
    Args:
        file_path: Path to PDF file
        
    Returns:
        Dictionary with extracted text
    """
    if not PDF_SUPPORT:
        return {
            "status": "error",
            "error": "PDF parsing not available. Install pypdf.",
            "content": ""
        }
    
    try:
        text = ""
        with open(file_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            num_pages = len(reader.pages)
            
            for page in reader.pages:
                text += page.extract_text() + "\n\n"
        
        return {
            "status": "success",
            "content": text.strip(),
            "page_count": num_pages,
            "char_count": len(text)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "content": ""
        }


async def parse_docx(file_path: str) -> Dict[str, Any]:
    """
    Parse DOCX document.
    
    Args:
        file_path: Path to DOCX file
        
    Returns:
        Dictionary with extracted text
    """
    if not DOCX_SUPPORT:
        return {
            "status": "error",
            "error": "DOCX parsing not available. Install python-docx.",
            "content": ""
        }
    
    try:
        doc = docx.Document(file_path)
        
        text = []
        for para in doc.paragraphs:
            text.append(para.text)
        
        full_text = "\n\n".join(text)
        
        return {
            "status": "success",
            "content": full_text.strip(),
            "paragraph_count": len(doc.paragraphs),
            "char_count": len(full_text)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "content": ""
        }


async def parse_txt(file_path: str) -> Dict[str, Any]:
    """
    Parse plain text document.
    
    Args:
        file_path: Path to TXT file
        
    Returns:
        Dictionary with extracted text
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return {
            "status": "success",
            "content": content.strip(),
            "char_count": len(content)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "content": ""
        }


async def save_image(image_data: bytes, project_id: str, scene_id: int) -> str:
    """
    Save image data to storage.
    
    Args:
        image_data: Raw image bytes
        project_id: Project identifier
        scene_id: Scene identifier
        
    Returns:
        Path to saved image
    """
    # Create project directory
    project_dir = os.path.join(settings.IMAGES_PATH, project_id)
    os.makedirs(project_dir, exist_ok=True)
    
    # Generate filename
    filename = f"scene_{scene_id}.png"
    image_path = os.path.join(project_dir, filename)
    
    # Save image
    with open(image_path, 'wb') as f:
        f.write(image_data)
    
    return image_path


def get_file_url(file_path: str) -> str:
    """
    Convert local file path to accessible URL.
    
    Args:
        file_path: Local file path
        
    Returns:
        URL path for accessing the file
    """
    # In production, this would return a proper URL
    # For local development, return relative path
    if file_path.startswith(settings.STORAGE_BASE_PATH):
        relative = file_path[len(settings.STORAGE_BASE_PATH):]
        return f"/storage{relative}"
    
    return file_path


def ensure_directories():
    """Ensure all storage directories exist."""
    directories = [
        settings.IMAGES_PATH,
        settings.AUDIO_PATH,
        settings.VIDEOS_PATH,
        settings.DOCUMENTS_PATH
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
