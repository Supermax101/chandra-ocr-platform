"""Storage service for file management."""
import os
import shutil
from uuid import UUID
from typing import Optional
import aiofiles

from app.core.config import settings


class StorageService:
    """Service for managing file storage."""
    
    def __init__(self):
        self.upload_path = settings.upload_path
        self.output_path = settings.output_path
        
        # Ensure directories exist
        os.makedirs(self.upload_path, exist_ok=True)
        os.makedirs(self.output_path, exist_ok=True)
    
    async def save_upload(self, job_id: UUID, filename: str, content: bytes) -> str:
        """
        Save an uploaded file.
        
        Args:
            job_id: Job UUID
            filename: Original filename
            content: File content
            
        Returns:
            Path to saved file
        """
        # Create job directory
        job_dir = os.path.join(self.upload_path, str(job_id))
        os.makedirs(job_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(job_dir, filename)
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        return file_path
    
    def get_upload_path(self, job_id: UUID) -> str:
        """Get the upload directory for a job."""
        return os.path.join(self.upload_path, str(job_id))
    
    def get_output_dir(self, job_id: UUID) -> str:
        """Get or create the output directory for a job."""
        output_dir = os.path.join(self.output_path, str(job_id))
        os.makedirs(output_dir, exist_ok=True)
        return output_dir
    
    def get_output_path(self, job_id: UUID, format: str) -> str:
        """Get the path to an output file."""
        output_dir = self.get_output_dir(job_id)
        return os.path.join(output_dir, f"output.{format}")
    
    async def save_output(self, job_id: UUID, content: str, format: str) -> str:
        """
        Save output content.
        
        Args:
            job_id: Job UUID
            content: Output content
            format: Output format (md, html, json)
            
        Returns:
            Path to saved file
        """
        output_path = self.get_output_path(job_id, format)
        async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
            await f.write(content)
        return output_path
    
    def save_output_sync(self, job_id: UUID, content: str, format: str) -> str:
        """Synchronous version of save_output for use in Celery tasks."""
        output_path = self.get_output_path(job_id, format)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return output_path
    
    async def delete_job_files(self, job_id: UUID) -> None:
        """Delete all files for a job."""
        # Delete upload directory
        upload_dir = self.get_upload_path(job_id)
        if os.path.exists(upload_dir):
            shutil.rmtree(upload_dir)
        
        # Delete output directory
        output_dir = os.path.join(self.output_path, str(job_id))
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
    
    def get_input_file(self, job_id: UUID) -> Optional[str]:
        """Get the input PDF file path for a job."""
        upload_dir = self.get_upload_path(job_id)
        if not os.path.exists(upload_dir):
            return None
        
        # Find PDF file in directory
        for filename in os.listdir(upload_dir):
            if filename.lower().endswith('.pdf'):
                return os.path.join(upload_dir, filename)
        
        return None
