from backend.utils.ollama_client import ollama_client
import pandas as pd

async def analyze_table(table_data: dict) -> str:
    columns = table_data.get("columns", [])
    row_count = table_data.get("row_count", 0)
    stats = table_data.get("statistics", {})
    all_rows = table_data.get("rows", [])

    # Build a clean markdown table so the LLM can read every row clearly
    table_repr = f"Table with {row_count} rows and {len(columns)} columns.\n\n"

    # Markdown header
    table_repr += "| " + " | ".join(columns) + " |\n"
    table_repr += "| " + " | ".join(["---"] * len(columns)) + " |\n"

    # Every single row
    for row in all_rows:
        values = [str(row.get(col, "")) for col in columns]
        table_repr += "| " + " | ".join(values) + " |\n"

    # Append statistics if available
    if stats:
        table_repr += "\nNumeric Column Statistics:\n"
        for col, col_stats in stats.items():
            table_repr += f"  - {col}: "
            stat_strs = [f"{k}={v}" for k, v in col_stats.items()]
            table_repr += ", ".join(stat_strs) + "\n"

    prompt = f"""Analyze the following table data extracted from a PDF document.
The table has {row_count} rows. You MUST mention and compare ALL {row_count} rows in your analysis, not just the first one.

{table_repr}

Instructions:
1. Describe what this table represents.
2. Summarize EVERY row — mention each entry by name/label with its key values.
3. Point out notable trends, rankings, or anomalies across ALL rows.
4. Give a brief overall analysis comparing the entries.
Keep it concise but cover every row.
"""

    response = await ollama_client.generate_text(prompt)
    return response
