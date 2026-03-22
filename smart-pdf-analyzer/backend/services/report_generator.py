from datetime import datetime

def generate_report(filename: str, text_analysis: dict, tables_analysis: list, images_analysis: list) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report = f"# PDF Analysis Report\n\n"
    report += f"**File:** `{filename}`\n"
    report += f"**Generated:** {timestamp}\n\n"
    
    report += f"---\n\n## 📝 Text Analysis\n\n"
    doc_type = text_analysis.get("document_type", "Unknown")
    report += f"**Document Type:** {doc_type}\n\n"
    
    report += f"### Summary\n"
    report += f"{text_analysis.get('summary', 'No summary available.')}\n\n"
    
    findings = text_analysis.get("key_findings", [])
    if findings:
        report += f"### Key Findings\n"
        for finding in findings:
            report += f"- {finding}\n"
    report += "\n"
    
    report += f"---\n\n## 📊 Tables Analysis\n\n"
    if not tables_analysis:
        report += "No tables were found in the document.\n\n"
    else:
        for idx, table in enumerate(tables_analysis):
            report += f"### Table {idx + 1} (Page {table.get('page_number', '?')})\n"
            report += f"**Dimensions:** {table.get('row_count', 0)} rows x {len(table.get('columns', []))} columns\n\n"
            report += f"**Interpretation:**\n{table.get('analysis', 'No analysis available.')}\n\n"
            
    report += f"---\n\n## 🖼️ Images & Charts Analysis\n\n"
    if not images_analysis:
        report += "No significant images or charts were found in the document.\n\n"
    else:
        for idx, img in enumerate(images_analysis):
            report += f"### Image {idx + 1} (Page {img.get('page_number', '?')})\n"
            report += f"**Interpretation:**\n{img.get('analysis', 'No analysis available.')}\n\n"
            
    return report
