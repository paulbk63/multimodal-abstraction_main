from backend.utils.ollama_client import ollama_client
from pathlib import Path
import base64
import os

async def analyze_image(image_path: str) -> str:
    path = Path(image_path)
    
    # Check if exists and size < 10MB
    if not path.exists():
        return "Image file not found."
        
    file_size_mb = path.stat().st_size / (1024 * 1024)
    if file_size_mb > 10:
        return "Image is too large for processing (>10MB)."
        
    try:
        with open(path, "rb") as bf:
            encoded_string = base64.b64encode(bf.read()).decode('utf-8')
            
        prompt = "Please describe this image or chart. What type of chart/image is it? What data or concept is represented? What are the key values or main takeaways? Keep it concise."
        
        response = await ollama_client.analyze_image(prompt, encoded_string)
        return response
    except Exception as e:
        return f"Failed to analyze image: {str(e)}"
