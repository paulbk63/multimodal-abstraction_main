from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class UploadResponse(BaseModel):
    filename: str
    file_id: str
    page_count: int
    file_size_kb: float
    message: str

class AnalysisResponse(BaseModel):
    file_id: str
    filename: str
    text_analysis: Dict[str, Any]
    tables: List[Dict[str, Any]]
    images: List[Dict[str, Any]]
    unified_report: str
    processing_time_seconds: float
