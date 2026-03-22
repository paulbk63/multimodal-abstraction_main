from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.models.schemas import UploadResponse
from backend.utils.file_handler import generate_file_id, get_upload_path
from backend.config import settings
import fitz
from pathlib import Path

router = APIRouter()

@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    # Validate extension
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in settings.allowed_extensions_set:
        raise HTTPException(status_code=400, detail=f"File extension {file_ext} not allowed. Only PDFs.")
        
    # Generate ID and save path
    file_id = generate_file_id()
    upload_dir = get_upload_path(file_id)
    file_path = upload_dir / file.filename
    
    # Save file and check size
    content = await file.read()
    file_size_mb = len(content) / (1024 * 1024)
    file_size_kb = round(len(content) / 1024, 2)
    
    if file_size_mb > settings.max_file_size_mb:
        raise HTTPException(status_code=400, detail=f"File exceeds maximum size of {settings.max_file_size_mb}MB")
        
    with open(file_path, "wb") as f:
        f.write(content)
        
    # Get page count using PyMuPDF (fitz)
    page_count = 0
    try:
        doc = fitz.open(file_path)
        page_count = len(doc)
        doc.close()
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid PDF file format.")
        
    return UploadResponse(
        filename=file.filename,
        file_id=file_id,
        page_count=page_count,
        file_size_kb=file_size_kb,
        message="File uploaded successfully"
    )
