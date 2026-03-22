from fastapi import APIRouter, HTTPException
from backend.models.schemas import AnalysisResponse
from backend.services.pdf_parser import PDFParser
from backend.services.text_analyzer import summarize_text
from backend.services.table_analyzer import analyze_table
from backend.services.image_analyzer import analyze_image
from backend.services.report_generator import generate_report
from backend.config import settings
from pathlib import Path
import time

router = APIRouter()

@router.post("/analyze/{file_id}", response_model=AnalysisResponse)
async def analyze_pdf(file_id: str):
    start_time = time.time()
    
    upload_dir = Path(settings.upload_dir) / file_id
    if not upload_dir.exists():
        raise HTTPException(status_code=404, detail="File ID not found")
        
    # Find the PDF file
    pdf_files = list(upload_dir.glob("*.pdf"))
    if not pdf_files:
        raise HTTPException(status_code=404, detail="PDF file not found in directory")
        
    pdf_path = pdf_files[0]
    filename = pdf_path.name
    
    try:
        # Step 1: Parse PDF
        parser = PDFParser(pdf_path, file_id)
        parsed_data = parser.parse_all()
        
        # Step 2: Analyze Text
        text_content = parsed_data["text"]["full_text"]
        text_analysis = await summarize_text(text_content)
        
        # Step 3: Analyze Tables sequentially
        tables = parsed_data["tables"]
        for table in tables:
            analysis = await analyze_table(table)
            table["analysis"] = analysis
            
        # Step 4: Analyze Images sequentially
        images = parsed_data["images"]
        for img in images:
            analysis = await analyze_image(img["image_path"])
            img["analysis"] = analysis
            
        # Step 5: Generate Report
        report = generate_report(filename, text_analysis, tables, images)
        
        processing_time = round(time.time() - start_time, 2)
        
        return AnalysisResponse(
            file_id=file_id,
            filename=filename,
            text_analysis=text_analysis,
            tables=tables,
            images=images,
            unified_report=report,
            processing_time_seconds=processing_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
