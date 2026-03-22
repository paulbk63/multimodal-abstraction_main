from backend.utils.ollama_client import ollama_client
import re

async def summarize_text(text: str) -> dict:
    # Truncate to 3000 characters to prevent OOM
    truncated_text = text[:3000]
    
    prompt = f"""
Please analyze the following text extracted from a PDF document.
1. Provide a concise summary.
2. Extract the key findings as bullet points.
3. Classify the document type (e.g., Invoice, Report, Academic Paper, etc.).

Text to analyze:
{truncated_text}

Format your response exactly as follows:
Summary: [your summary]
Document Type: [type]
Key Findings:
- [finding 1]
- [finding 2]
"""
    
    response = await ollama_client.generate_text(prompt)
    
    # Parse the response
    summary = ""
    doc_type = "Unknown"
    key_findings = []
    
    # Basic parsing logic
    current_section = None
    for line in response.split("\n"):
        line = line.strip()
        if not line:
            continue
            
        if line.lower().startswith("summary:"):
            summary = line[8:].strip()
            current_section = "summary"
        elif line.lower().startswith("document type:"):
            doc_type = line[14:].strip()
            current_section = "type"
        elif line.lower().startswith("key findings:"):
            current_section = "findings"
        elif current_section == "summary":
            summary += " " + line
        elif current_section == "findings" and line.startswith("-"):
            key_findings.append(line[1:].strip())
            
    # Fallback if parsing fails but we have text
    if not summary and not key_findings and response:
        summary = response
        
    return {
        "summary": summary,
        "document_type": doc_type,
        "key_findings": key_findings,
        "raw_response": response
    }
