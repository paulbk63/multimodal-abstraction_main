# Smart PDF Analyzer

A full-stack application for parsing and analyzing PDF documents (text, tables, and images) using locally running Ollama LLMs.

## Prerequisites
- Python 3.11+
- [Ollama](https://ollama.com/) installed and running locally.
- Ollama models pulled:
  - `llama3` (`ollama pull llama3`)
  - `llava:7b` (`ollama pull llava:7b`)

## Setup

1. Create a virtual environment and activate it:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate    # Windows
   # source .venv/bin/activate  # Mac/Linux
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   run.bat
   ```
   Or manually start both servers:
   ```bash
   uvicorn backend.main:app --host 127.0.0.1 --port 8000
   streamlit run frontend/app.py --server.port 8501
   ```
