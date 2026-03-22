import camelot
import pdfplumber
import fitz  # PyMuPDF
from pathlib import Path
import pandas as pd
import re
from collections import Counter
from backend.utils.file_handler import get_images_dir


class PDFParser:
    def __init__(self, pdf_path: str | Path, file_id: str):
        self.pdf_path = str(pdf_path)
        self.file_id = file_id

    # ───────────────────── TEXT EXTRACTION ─────────────────────

    def extract_text(self) -> dict:
        full_text = ""
        page_texts = []

        with pdfplumber.open(self.pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                full_text += text + "\n"
                page_texts.append({"page_number": i + 1, "text": text})

        return {
            "full_text": full_text.strip(),
            "page_texts": page_texts,
            "page_count": len(page_texts),
            "total_characters": len(full_text),
        }

    # ───────────────────── TABLE EXTRACTION ─────────────────────

    def extract_tables(self) -> list:
        """
        Extract tables using camelot (lattice + stream), with a
        text-based fallback for PDFs where camelot finds nothing.
        """
        tables_data = []

        # Get page count
        doc = fitz.open(self.pdf_path)
        num_pages = len(doc)
        doc.close()

        for page_num in range(1, num_pages + 1):
            page_str = str(page_num)
            candidates = []

            # ── Strategy 1: Camelot Lattice (bordered tables) ──
            try:
                lattice_tables = camelot.read_pdf(
                    self.pdf_path,
                    pages=page_str,
                    flavor="lattice",
                )
                for t_idx, table in enumerate(lattice_tables):
                    if table.parsing_report and table.parsing_report.get("accuracy", 0) > 50:
                        processed = self._camelot_table_to_dict(
                            table, page_num, t_idx, tag="lattice"
                        )
                        if processed:
                            candidates.append(processed)
            except Exception:
                pass

            # ── Strategy 2: Camelot Stream (borderless tables) ──
            try:
                stream_tables = camelot.read_pdf(
                    self.pdf_path,
                    pages=page_str,
                    flavor="stream",
                    edge_tol=50,
                )
                for t_idx, table in enumerate(stream_tables):
                    if table.parsing_report and table.parsing_report.get("accuracy", 0) > 30:
                        processed = self._camelot_table_to_dict(
                            table, page_num, t_idx, tag="stream"
                        )
                        if processed:
                            candidates.append(processed)
            except Exception:
                pass

            # ── Strategy 3: Text-based fallback ──
            try:
                with pdfplumber.open(self.pdf_path) as pdf:
                    page = pdf.pages[page_num - 1]
                    page_text = page.extract_text() or ""
                text_tables = self._parse_tables_from_text(page_text)
                for t_idx, rows in enumerate(text_tables):
                    processed = self._build_table_dict(rows, page_num, t_idx)
                    if processed:
                        processed["_tag"] = "text-fallback"
                        candidates.append(processed)
            except Exception:
                pass

            # ── Pick the highest-quality result ──
            best = None
            best_score = -1
            for entry in candidates:
                score = self._quality_score(entry)
                if score > best_score:
                    best_score = score
                    best = entry

            if best and best["row_count"] >= 2:
                best.pop("_tag", None)
                tables_data.append(best)

        return tables_data

    # ───────── Camelot helpers ─────────

    def _camelot_table_to_dict(self, table, page_num: int, table_idx: int, tag: str) -> dict | None:
        """Convert a camelot Table object to our standard dict format."""
        df = table.df

        if df.shape[0] < 2 or df.shape[1] < 2:
            return None

        # Clean the DataFrame: strip whitespace, replace empty with ""
        df = df.applymap(lambda x: str(x).strip() if pd.notna(x) else "")

        # Use first row as header
        header = list(df.iloc[0])
        # Replace empty header names
        header = [h if h else f"Col_{i}" for i, h in enumerate(header)]
        data_df = df.iloc[1:].reset_index(drop=True)
        data_df.columns = header

        # Drop completely empty rows
        data_df = data_df[data_df.apply(lambda row: any(str(v).strip() for v in row), axis=1)]

        if data_df.empty:
            return None

        rows = data_df.to_dict(orient="records")

        # Compute numeric statistics
        stats = {}
        for col in header:
            try:
                numeric_col = pd.to_numeric(
                    data_df[col]
                    .str.replace(",", "", regex=True)
                    .str.replace("$", "", regex=True)
                    .str.replace("~", "", regex=True)
                    .str.replace("%", "", regex=True),
                    errors="coerce",
                )
                if numeric_col.notna().sum() > 0:
                    stats[col] = {
                        "count": int(numeric_col.count()),
                        "min": round(float(numeric_col.min()), 2),
                        "max": round(float(numeric_col.max()), 2),
                        "mean": round(float(numeric_col.mean()), 2),
                        "sum": round(float(numeric_col.sum()), 2),
                    }
            except Exception:
                continue

        result = {
            "page_number": page_num,
            "table_index": table_idx,
            "columns": header,
            "row_count": len(rows),
            "rows": rows,
            "statistics": stats,
            "_tag": tag,
        }

        # Add camelot accuracy if available
        if table.parsing_report:
            result["accuracy"] = table.parsing_report.get("accuracy", 0)

        return result

    # ───────── Quality scoring ─────────

    @staticmethod
    def _quality_score(entry: dict) -> float:
        """
        Score a table by data quality.
        Penalises fragmented text, too many columns, empty cells.
        """
        rows = entry.get("rows", [])
        cols = entry.get("columns", [])
        n_rows = len(rows)
        n_cols = len(cols)

        if n_rows == 0 or n_cols == 0:
            return -1

        col_penalty = 1.0 if n_cols <= 10 else 0.3

        total_cells = 0
        filled_cells = 0
        clean_cells = 0
        for row in rows:
            for col in cols:
                total_cells += 1
                val = str(row.get(col, "")).strip()
                if val:
                    filled_cells += 1
                    if len(val) >= 3 or re.search(r"\d", val):
                        clean_cells += 1

        fill_ratio = filled_cells / total_cells if total_cells else 0
        clean_ratio = clean_cells / total_cells if total_cells else 0

        # Bonus for camelot accuracy
        accuracy_bonus = 1.0 + (entry.get("accuracy", 0) / 200)

        score = n_rows * min(n_cols, 8) * fill_ratio * clean_ratio * col_penalty * accuracy_bonus
        return score

    # ───────── Text-based fallback parser ─────────

    @staticmethod
    def _split_row_right(tokens: list, num_cols: int) -> list:
        if len(tokens) <= num_cols:
            while len(tokens) < num_cols:
                tokens.append("")
            return tokens
        num_right = num_cols - 1
        right = tokens[-num_right:]
        left = " ".join(tokens[:-num_right])
        return [left] + right

    def _parse_tables_from_text(self, page_text: str) -> list:
        lines = page_text.strip().split("\n")
        if not lines:
            return []

        tables = []
        used = set()
        i = 0

        while i < len(lines):
            if i in used:
                i += 1
                continue

            line = lines[i].strip()
            tokens = line.split()
            if len(tokens) < 4:
                i += 1
                continue

            data_lines = []
            j = i + 1
            while j < len(lines):
                candidate = lines[j].strip()
                if not candidate:
                    j += 1
                    continue
                if re.search(r"\d", candidate) and len(candidate) > len(line) * 0.4:
                    data_lines.append(candidate)
                    j += 1
                else:
                    break

            if len(data_lines) < 2:
                i += 1
                continue

            col_counts = []
            for dl in data_lines:
                dt = dl.split()
                num_trailing = 0
                for t in reversed(dt):
                    if re.search(r"\d", t):
                        num_trailing += 1
                    else:
                        break
                if num_trailing >= 2:
                    col_counts.append(1 + num_trailing)

            if not col_counts:
                i += 1
                continue

            num_cols = Counter(col_counts).most_common(1)[0][0]
            if num_cols < 3:
                i += 1
                continue

            header_cells = self._split_row_right(line.split(), num_cols)
            parsed_rows = [header_cells]
            for dl in data_lines:
                parsed_rows.append(self._split_row_right(dl.split(), num_cols))

            if len(parsed_rows) >= 3:
                tables.append(parsed_rows)
                for k in range(i, j):
                    used.add(k)
                i = j
                continue

            i += 1

        return tables

    def _build_table_dict(self, table: list, page_num: int, table_idx: int) -> dict | None:
        if not table or len(table) < 2:
            return None

        header = [
            str(cell).strip() if cell else f"Col_{i}"
            for i, cell in enumerate(table[0])
        ]
        num_cols = len(header)

        non_empty_cols = []
        for col_idx in range(num_cols):
            has_data = any(
                col_idx < len(row) and row[col_idx] and str(row[col_idx]).strip()
                for row in table[1:]
            )
            if has_data or (header[col_idx] and header[col_idx] != f"Col_{col_idx}"):
                non_empty_cols.append(col_idx)

        if not non_empty_cols:
            return None

        header = [header[c] for c in non_empty_cols]
        num_cols = len(header)

        rows = []
        for row in table[1:]:
            cells = []
            for c in non_empty_cols:
                val = str(row[c]).strip() if c < len(row) and row[c] else ""
                cells.append(val)
            if not any(cells):
                continue
            rows.append(dict(zip(header, cells)))

        if not rows:
            return None

        df = pd.DataFrame(rows)
        stats = {}
        for col in df.columns:
            try:
                numeric_col = pd.to_numeric(
                    df[col]
                    .str.replace(",", "", regex=True)
                    .str.replace("$", "", regex=True)
                    .str.replace("~", "", regex=True)
                    .str.replace("%", "", regex=True),
                    errors="coerce",
                )
                if numeric_col.notna().sum() > 0:
                    stats[col] = {
                        "count": int(numeric_col.count()),
                        "min": round(float(numeric_col.min()), 2),
                        "max": round(float(numeric_col.max()), 2),
                        "mean": round(float(numeric_col.mean()), 2),
                        "sum": round(float(numeric_col.sum()), 2),
                    }
            except Exception:
                continue

        return {
            "page_number": page_num,
            "table_index": table_idx,
            "columns": header,
            "row_count": len(rows),
            "rows": rows,
            "statistics": stats,
        }

    # ───────────────────── IMAGE EXTRACTION ─────────────────────

    def extract_images(self) -> list:
        images_data = []
        images_dir = get_images_dir(self.file_id)

        doc = fitz.open(self.pdf_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            image_list = page.get_images(full=True)

            for img_idx, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]

                pix = fitz.Pixmap(doc, xref)
                width, height = pix.width, pix.height
                pix = None

                if width < 50 or height < 50:
                    continue

                image_filename = f"image_p{page_num+1}_{img_idx}.{image_ext}"
                image_path = images_dir / image_filename

                with open(image_path, "wb") as f:
                    f.write(image_bytes)

                size_kb = round(len(image_bytes) / 1024, 2)

                images_data.append({
                    "page_number": page_num + 1,
                    "image_index": img_idx,
                    "image_path": str(image_path),
                    "filename": image_filename,
                    "dimensions": {"width": width, "height": height},
                    "format": image_ext,
                    "size_kb": size_kb,
                })

        doc.close()
        return images_data

    # ───────────────────── PARSE ALL ─────────────────────

    def parse_all(self) -> dict:
        text_data = self.extract_text()
        tables_data = self.extract_tables()
        images_data = self.extract_images()

        return {
            "text": text_data,
            "tables": tables_data,
            "images": images_data,
        }
