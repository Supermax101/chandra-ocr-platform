"""OCR service using Chandra OCR."""
import os
import json
import tempfile
import subprocess
from typing import Dict, Optional, List
from dataclasses import dataclass
import structlog

from app.core.config import settings

logger = structlog.get_logger()


@dataclass
class OCRResult:
    """Result of OCR processing."""
    markdown: str
    html: Optional[str] = None
    json_data: Optional[dict] = None
    page_count: int = 0
    images: List[str] = None
    
    def __post_init__(self):
        if self.images is None:
            self.images = []


class ChandraOCRService:
    """Service for OCR processing using Chandra OCR."""
    
    def __init__(self):
        self.method = settings.chandra_method
        self.vllm_api_base = settings.vllm_api_base
        self.vllm_model_name = settings.vllm_model_name
        self.max_output_tokens = settings.max_output_tokens
    
    def process_pdf(
        self,
        input_path: str,
        output_dir: str,
        page_range: Optional[str] = None,
        include_images: bool = True,
    ) -> OCRResult:
        """
        Process a PDF file using Chandra OCR.
        
        Args:
            input_path: Path to input PDF
            output_dir: Directory for output files
            page_range: Optional page range (e.g., "1-5,7,9-12")
            include_images: Whether to extract images
            
        Returns:
            OCRResult with markdown, html, json, and extracted images
        """
        logger.info(
            "Starting OCR processing",
            input_path=input_path,
            method=self.method,
            page_range=page_range,
        )
        
        try:
            # Build command
            cmd = [
                "chandra",
                input_path,
                output_dir,
                "--method", self.method,
            ]
            
            if page_range:
                cmd.extend(["--page-range", page_range])
            
            if not include_images:
                cmd.append("--no-images")
            
            cmd.extend(["--max-output-tokens", str(self.max_output_tokens)])
            
            # Set environment for vLLM if needed
            env = os.environ.copy()
            if self.method == "vllm":
                env["VLLM_API_BASE"] = self.vllm_api_base
                env["VLLM_MODEL_NAME"] = self.vllm_model_name
            
            logger.info("Running Chandra OCR", command=" ".join(cmd))
            
            # Run Chandra OCR
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=600,  # 10 minute timeout
            )
            
            if result.returncode != 0:
                logger.error(
                    "Chandra OCR failed",
                    returncode=result.returncode,
                    stderr=result.stderr,
                )
                raise RuntimeError(f"Chandra OCR failed: {result.stderr}")
            
            logger.info("Chandra OCR completed successfully")
            
            # Read output files
            return self._read_outputs(output_dir, input_path)
            
        except subprocess.TimeoutExpired:
            logger.error("Chandra OCR timed out")
            raise RuntimeError("OCR processing timed out after 10 minutes")
        except Exception as e:
            logger.error("OCR processing failed", error=str(e))
            raise
    
    def _read_outputs(self, output_dir: str, input_path: str) -> OCRResult:
        """Read output files from Chandra OCR."""
        # Get base name from input file
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        
        markdown = ""
        html = None
        json_data = None
        images = []
        page_count = 0
        
        # Read markdown
        md_path = os.path.join(output_dir, f"{base_name}.md")
        if os.path.exists(md_path):
            with open(md_path, 'r', encoding='utf-8') as f:
                markdown = f.read()
        
        # Read HTML
        html_path = os.path.join(output_dir, f"{base_name}.html")
        if os.path.exists(html_path):
            with open(html_path, 'r', encoding='utf-8') as f:
                html = f.read()
        
        # Read metadata JSON
        meta_path = os.path.join(output_dir, f"{base_name}_metadata.json")
        if os.path.exists(meta_path):
            with open(meta_path, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
                page_count = json_data.get("page_count", 0)
        
        # Find extracted images
        images_dir = os.path.join(output_dir, "images")
        if os.path.exists(images_dir):
            images = [
                os.path.join(images_dir, f)
                for f in os.listdir(images_dir)
                if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif'))
            ]
        
        return OCRResult(
            markdown=markdown,
            html=html,
            json_data=json_data,
            page_count=page_count,
            images=images,
        )


# Singleton instance
ocr_service = ChandraOCRService()
