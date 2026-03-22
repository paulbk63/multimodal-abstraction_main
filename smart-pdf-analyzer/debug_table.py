import sys
sys.path.insert(0, '.')
from backend.services.pdf_parser import PDFParser

parser = PDFParser(
    r"d:\dumpy_based\s2_mini_raw_v2\smart-pdf-analyzer\backend\static\uploads\c84d3f73\llm_benchmark_2025_v2.pdf",
    "test123"
)

tables = parser.extract_tables()
with open("debug_output.txt", "w", encoding="utf-8") as f:
    f.write(f"Found {len(tables)} table(s)\n\n")
    for t in tables:
        f.write(f"Page {t['page_number']}, Index {t['table_index']}\n")
        f.write(f"Columns: {t['columns']}\n")
        f.write(f"Row count: {t['row_count']}\n")
        for r_idx, row in enumerate(t['rows']):
            f.write(f"  Row {r_idx}: {row}\n")
        f.write(f"Stats: {t['statistics']}\n\n")

print("Done: see debug_output.txt")
