import io
from collections.abc import Iterable
from typing import Protocol

import defusedxml.ElementTree as SafeET
import pdfplumber
import pymupdf

from app.models.artifact import DocumentChunkDocument, TableData


class _XmlElementLike(Protocol):
    def itertext(self) -> Iterable[str]: ...


def extract_first_pages_text(pdf_bytes: bytes, *, max_pages: int = 2) -> str:
    """Extract concatenated text from the opening PDF pages for DOI/title matching."""
    parts: list[str] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        for page_idx in range(min(max_pages, len(doc))):
            parts.append(str(doc[page_idx].get_text("text")))
    return "\n".join(parts)


def parse_pdf_to_chunks(
    paper_id: str,
    artifact_id: str,
    pdf_bytes: bytes,
) -> tuple[int, list[DocumentChunkDocument]]:
    """Parse PDF pages into spatial text blocks and coordinate-anchored table chunks."""
    chunks: list[DocumentChunkDocument] = []
    chunk_index = 0

    with (
        pymupdf.open(stream=pdf_bytes, filetype="pdf") as mupdf_doc,
        pdfplumber.open(io.BytesIO(pdf_bytes)) as plumber_pdf,
    ):
        page_count = len(mupdf_doc)
        for page_idx in range(page_count):
            page_num = page_idx + 1
            m_page = mupdf_doc[page_idx]
            p_page = plumber_pdf.pages[page_idx] if page_idx < len(plumber_pdf.pages) else None

            # 1. Extract structured tables & cell coordinates first
            if p_page is not None:
                tables = p_page.find_tables()
                for t_idx, table in enumerate(tables, start=1):
                    raw_rows = table.extract() or []
                    cleaned_rows = [
                        [" ".join(str(cell or "").split()) for cell in row]
                        for row in raw_rows
                        if any((cell or "").strip() for cell in row)
                    ]
                    if not cleaned_rows:
                        continue

                    headers = cleaned_rows[0]
                    body_rows = cleaned_rows[1:] if len(cleaned_rows) > 1 else []
                    cell_coords: dict[str, list[float]] = {}
                    for r_idx, row_obj in enumerate(table.rows):
                        for c_idx, cell_box in enumerate(row_obj.cells):
                            if cell_box is not None:
                                cell_coords[f"row-{r_idx}-col-{c_idx + 1}"] = [
                                    round(float(v), 2) for v in cell_box
                                ]

                    row_lines = [" | ".join(headers)]
                    for row in body_rows:
                        row_lines.append(" | ".join(row))
                    table_text = "\n".join(row_lines)
                    bbox = [round(float(v), 2) for v in table.bbox]

                    chunks.append(
                        DocumentChunkDocument(
                            paper_id=paper_id,
                            artifact_id=artifact_id,
                            chunk_index=chunk_index,
                            kind="table",
                            section_path=[f"Page {page_num} Table {t_idx}"],
                            page_number=page_num,
                            bbox=bbox,
                            table_data=TableData(
                                table_label=f"Table {t_idx} (p.{page_num})",
                                headers=headers,
                                rows=body_rows,
                                cell_coords=cell_coords,
                            ),
                            text=table_text,
                            char_offset_start=0,
                            char_offset_end=len(table_text),
                        )
                    )
                    chunk_index += 1

            # 2. Extract reading-order text blocks with exact PDF coordinates
            cursor = 0
            for block in m_page.get_text("blocks"):
                x0, y0, x1, y1, raw_text, _block_no, block_type = block
                if block_type != 0:
                    continue
                cleaned_text = " ".join(str(raw_text).split())
                if not cleaned_text:
                    continue
                start_offset = cursor
                end_offset = cursor + len(cleaned_text)
                cursor = end_offset + 1
                chunks.append(
                    DocumentChunkDocument(
                        paper_id=paper_id,
                        artifact_id=artifact_id,
                        chunk_index=chunk_index,
                        kind="section_text",
                        section_path=[f"Page {page_num}"],
                        page_number=page_num,
                        bbox=[
                            round(float(x0), 2),
                            round(float(y0), 2),
                            round(float(x1), 2),
                            round(float(y1), 2),
                        ],
                        text=cleaned_text,
                        char_offset_start=start_offset,
                        char_offset_end=end_offset,
                    )
                )
                chunk_index += 1

    return page_count, chunks


def _flatten_element_text(el: _XmlElementLike | None) -> str:
    """Extract all inline text including formulas and xrefs without dropping children."""
    if el is None:
        return ""
    return " ".join(" ".join(el.itertext()).split())


def parse_jats_xml_to_chunks(
    paper_id: str,
    artifact_id: str,
    xml_bytes: bytes,
) -> list[DocumentChunkDocument]:
    """Parse JATS XML safely preserving `<table-wrap>`, captions, formulas, and xrefs."""
    root = SafeET.fromstring(xml_bytes)
    chunks: list[DocumentChunkDocument] = []
    chunk_index = 0

    for sec in root.findall(".//sec"):
        title_el = sec.find("title")
        sec_title = _flatten_element_text(title_el) or "Section"

        for child in list(sec):
            tag = child.tag.split("}")[-1]
            if tag == "p":
                text = _flatten_element_text(child)
                if text:
                    chunks.append(
                        DocumentChunkDocument(
                            paper_id=paper_id,
                            artifact_id=artifact_id,
                            chunk_index=chunk_index,
                            kind="section_text",
                            section_path=[sec_title],
                            page_number=1,
                            text=text,
                            char_offset_start=0,
                            char_offset_end=len(text),
                        )
                    )
                    chunk_index += 1
            elif tag == "table-wrap":
                label = _flatten_element_text(child.find("label")) or child.attrib.get(
                    "id", "Table"
                )
                caption = _flatten_element_text(child.find("caption"))
                headers = [
                    _flatten_element_text(th) for th in child.findall(".//thead//th")
                ]
                rows: list[list[str]] = []
                for tr in child.findall(".//tbody//tr"):
                    cells = [_flatten_element_text(td) for td in tr.findall("td")]
                    if cells:
                        rows.append(cells)

                summary_lines = [label]
                if caption:
                    summary_lines.append(caption)
                if headers:
                    summary_lines.append(" | ".join(headers))
                for row in rows:
                    summary_lines.append(" | ".join(row))
                text = "\n".join(summary_lines)
                chunks.append(
                    DocumentChunkDocument(
                        paper_id=paper_id,
                        artifact_id=artifact_id,
                        chunk_index=chunk_index,
                        kind="table",
                        section_path=[sec_title, label],
                        page_number=1,
                        table_data=TableData(
                            table_label=label,
                            headers=headers,
                            rows=rows,
                        ),
                        text=text,
                        char_offset_start=0,
                        char_offset_end=len(text),
                    )
                )
                chunk_index += 1

    return chunks
