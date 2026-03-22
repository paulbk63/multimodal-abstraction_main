import httpx
import json
from typing import Dict, Any, List, Optional
from backend.config import settings

class OllamaClient:
    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.text_model = settings.text_model
        self.vision_model = settings.vision_model

    def check_connection(self) -> bool:
        """Check if Ollama server is running and accessible."""
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False

    async def generate_text(self, prompt: str) -> str:
        """Generate text using the text model."""
        payload = {
            "model": self.text_model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": 0,
            "options": {
                "temperature": 0.3,
                "num_predict": 512,
                "num_ctx": 1024
            }
        }

        
        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                return data.get("response", "")
        except httpx.TimeoutException:
            return "Error: Timeout while generating text analysis. The model may be too slow on the current hardware."
        except Exception as e:
            return f"Error communicating with Ollama: {str(e)}"

    async def analyze_image(self, prompt: str, base64_image: str) -> str:
        """Analyze an image using the vision model."""
        payload = {
            "model": self.vision_model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": 0,
            "options": {
                "num_predict": 512,
                "num_ctx": 1024
            },
            "images": [base64_image]
        }

        
        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                return data.get("response", "")
        except httpx.TimeoutException:
            return "Error: Timeout while analyzing image. The vision model requires significant VRAM and processing time."
        except Exception as e:
            return f"Error communicating with Ollama: {str(e)}"

# Singleton instance
ollama_client = OllamaClient()
