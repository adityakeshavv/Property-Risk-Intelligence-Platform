import re
from pathlib import Path
from typing import List, Dict, Any, Optional
import pymupdf
from backend.app.services.normalizer import (
    normalize_construction, normalize_occupancy, normalize_state,
    parse_currency, parse_boolean, parse_int, parse_float
)

class PDFReportParser:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)

    def _normalize_rect(self, rect: pymupdf.Rect, width: float, height: float) -> Dict[str, float]:
        """
        Converts PyMuPDF rect into normalized ratios [0.0 to 1.0].
        """
        return {
            "x0": round(max(0.0, rect.x0 / width), 4),
            "y0": round(max(0.0, rect.y0 / height), 4),
            "x1": round(min(1.0, rect.x1 / width), 4),
            "y1": round(min(1.0, rect.y1 / height), 4)
        }

    def parse(self, document_id: str) -> List[Dict[str, Any]]:
        """
        Parses a PDF document (Engineering Survey Report or ACORD application)
        and returns detailed observations with exact page numbers, bounding boxes, and snippets.
        """
        doc = pymupdf.open(self.file_path)
        observations: List[Dict[str, Any]] = []

        first_page_text = doc[0].get_text() if len(doc) > 0 else ""
        is_acord = "acord" in first_page_text.lower() or "commercial insurance application" in first_page_text.lower()
        is_eng_report = "engineering" in first_page_text.lower() or "asset condition report" in first_page_text.lower()

        if is_acord:
            observations.extend(self._parse_acord(doc, document_id))
        elif is_eng_report:
            observations.extend(self._parse_engineering_report(doc, document_id))
        else:
            observations.extend(self._parse_generic_pdf(doc, document_id))

        doc.close()
        return observations

    def _parse_acord(self, doc: pymupdf.Document, document_id: str) -> List[Dict[str, Any]]:
        observations = []
        page = doc[0]
        page_num = 1
        width = page.rect.width
        height = page.rect.height
        lines = [l.strip() for l in page.get_text().splitlines() if l.strip()]

        idx = 0
        while idx < len(lines):
            line = lines[idx]
            if line.startswith('#') and len(line) == 3 and line[1:].isdigit():
                prem_num = line[1:]
                prop_ref_id = f"LOC-{int(prem_num):03d}"
                
                street = lines[idx + 1] if idx + 1 < len(lines) else ""
                csz = lines[idx + 2] if idx + 2 < len(lines) else ""
                bldg_raw = lines[idx + 3] if idx + 3 < len(lines) else "$0"
                cont_raw = lines[idx + 4] if idx + 4 < len(lines) else "$0"
                bi_raw = lines[idx + 5] if idx + 5 < len(lines) else "$0"
                sp_raw = lines[idx + 6] if idx + 6 < len(lines) else "NO"

                csz_match = re.search(r'([A-Za-z\s]+?),\s*([A-Z]{2})\s*(\d{5})', csz)
                city = csz_match.group(1).strip() if csz_match else csz
                state = csz_match.group(2).strip() if csz_match else ""
                zip_code = csz_match.group(3).strip() if csz_match else ""

                bldg_val = parse_currency(bldg_raw)
                cont_val = parse_currency(cont_raw)
                bi_val = parse_currency(bi_raw)
                tiv_val = bldg_val + cont_val + bi_val
                sprinkler_bool = "yes" in sp_raw.lower()

                rects = page.search_for(street[:25])
                bbox = self._normalize_rect(rects[0], width, height) if rects else {"x0": 0.05, "y0": 0.3, "x1": 0.95, "y1": 0.35}

                obs_defs = [
                    ("property_ref_id", f"#{prem_num}", prop_ref_id, "key_value", 0.98),
                    ("address_line1", street, street, "tabular_cell", 0.98),
                    ("city", city, city, "tabular_cell", 0.98),
                    ("state_province", state, state, "tabular_cell", 0.99),
                    ("postal_code", zip_code, zip_code, "tabular_cell", 0.99),
                    ("building_value", bldg_raw, bldg_val, "tabular_cell", 0.95),
                    ("contents_value", cont_raw, cont_val, "tabular_cell", 0.95),
                    ("business_interruption_value", bi_raw, bi_val, "tabular_cell", 0.95),
                    ("total_insured_value", f"${tiv_val:,.2f}", tiv_val, "tabular_cell", 0.95),
                    ("sprinkler_system", sp_raw, sprinkler_bool, "tabular_cell", 0.95)
                ]

                for attr_name, raw_v, norm_v, method, conf in obs_defs:
                    sub_rects = page.search_for(str(raw_v)[:30])
                    sub_bbox = self._normalize_rect(sub_rects[0], width, height) if sub_rects else bbox

                    observations.append({
                        "document_id": document_id,
                        "attribute_name": attr_name,
                        "raw_value": str(raw_v),
                        "normalized_value": norm_v,
                        "page_number": page_num,
                        "sheet_name": None,
                        "row_index": None,
                        "column_name": None,
                        "bounding_box": sub_bbox,
                        "snippet_text": f"ACORD Schedule Prem #{prem_num} ({prop_ref_id}): {street}, {city}, {state} {zip_code} | Limits: Bldg {bldg_raw}, Cont {cont_raw}, BI {bi_raw} | Sprinkler: {sp_raw}",
                        "extraction_method": method,
                        "confidence_score": conf,
                        "is_canonical": False,
                        "selection_reason": "ACORD application schedule verification"
                    })

                idx += 7
            else:
                idx += 1

        return observations

    def _parse_engineering_report(self, doc: pymupdf.Document, document_id: str) -> List[Dict[str, Any]]:
        observations = []

        for p_idx, page in enumerate(doc):
            page_num = p_idx + 1
            width = page.rect.width
            height = page.rect.height
            text = page.get_text()

            section_pattern = re.compile(
                r'2\.\d+\s+Facility Evaluation:\s*([^\n\r,]+),\s*([^\n\r,]+),\s*([A-Z]{2})\s*\((LOC-\d{3})\)',
                re.MULTILINE
            )

            # Stop boundary before Section 3 Recommendations if present on the page
            sec3_match = re.search(r'\n3\.\s+Summary of Key Engineering', text)
            sec3_pos = sec3_match.start() if sec3_match else len(text)

            sections = list(section_pattern.finditer(text))
            for i, match in enumerate(sections):
                street = match.group(1).strip()
                city = match.group(2).strip()
                state = match.group(3).strip()
                loc_id = match.group(4).strip()

                start_pos = match.start()
                next_sec_pos = sections[i + 1].start() if i + 1 < len(sections) else len(text)
                end_pos = min(next_sec_pos, sec3_pos) if sec3_pos > start_pos else next_sec_pos
                raw_section_body = text[start_pos:end_pos]
                clean_body = re.sub(r'\s+', ' ', raw_section_body).strip()

                header_rects = page.search_for(match.group(0))
                header_bbox = self._normalize_rect(header_rects[0], width, height) if header_rects else {"x0": 0.1, "y0": 0.2, "x1": 0.9, "y1": 0.25}

                # 1. Facility Identification & Physical Address
                base_obs = [
                    ("property_ref_id", loc_id, loc_id, "Engineering report facility reference"),
                    ("address_line1", street, street, "Engineering on-site verified address"),
                    ("city", city, city, "Engineering on-site verified city"),
                    ("state_province", state, normalize_state(state), "Engineering on-site verified state"),
                ]
                for attr_name, raw_v, norm_v, reason in base_obs:
                    observations.append({
                        "document_id": document_id,
                        "attribute_name": attr_name,
                        "raw_value": raw_v,
                        "normalized_value": norm_v,
                        "page_number": page_num,
                        "sheet_name": None,
                        "row_index": None,
                        "column_name": None,
                        "bounding_box": header_bbox,
                        "snippet_text": match.group(0),
                        "extraction_method": "pdf_text_block",
                        "confidence_score": 1.0,
                        "is_canonical": True,
                        "selection_reason": reason
                    })

                # 2. Extract Construction Observations (avoid matching "ISO Class 5 Cleanroom")
                const_match = re.search(
                    r'(?:STRUCTURAL FINDING|CONSTRUCTION RATING|CONSTRUCTION):\s*([^\.]+(?:\([^\)]+\))?)',
                    clean_body, re.IGNORECASE
                )
                if not const_match:
                    const_match = re.search(
                        r'(ISO Class [1-6](?!\s*Cleanroom)[^\.]+|cast-in-place[^\.]+concrete[^\.]+|unreinforced brick masonry[^\.]+)',
                        clean_body, re.IGNORECASE
                    )
                if const_match:
                    const_raw = const_match.group(1).strip()
                    canon_c, iso_code = normalize_construction(const_raw)
                    # Verify it resolved to an ISO class cleanly before overwriting
                    if iso_code is None:
                        iso_inline = re.search(r'(ISO Class [1-6][^,\.\)]*)', clean_body, re.IGNORECASE)
                        if iso_inline and "cleanroom" not in iso_inline.group(1).lower():
                            const_raw = iso_inline.group(1).strip()
                            canon_c, iso_code = normalize_construction(const_raw)

                    if iso_code is not None:
                        rects = page.search_for(const_raw[:25])
                        bbox = self._normalize_rect(rects[0], width, height) if rects else header_bbox
                        observations.append({
                            "document_id": document_id,
                            "attribute_name": "construction_class",
                            "raw_value": const_raw,
                            "normalized_value": canon_c,
                            "page_number": page_num,
                            "sheet_name": None,
                            "row_index": None,
                            "column_name": None,
                            "bounding_box": bbox,
                            "snippet_text": clean_body[:280],
                            "extraction_method": "narrative_nlp",
                            "confidence_score": 0.99,
                            "is_canonical": True,
                            "selection_reason": "On-site PE engineering inspection supersedes broker schedule"
                        })

                # 3. Extract Occupancy Observations
                occ_match = re.search(
                    r'(?:OCCUPANCY HAZARD ALERT|THERMAL RUNAWAY HAZARD|occupancy is):?\s*([^\.]+(?:\.[^\.]*classified as[^\.]+)?)',
                    clean_body, re.IGNORECASE
                )
                if occ_match:
                    occ_raw = occ_match.group(1).strip()
                    rms_occ, _ = normalize_occupancy(occ_raw)
                    rects = page.search_for(occ_raw[:25])
                    bbox = self._normalize_rect(rects[0], width, height) if rects else header_bbox

                    observations.append({
                        "document_id": document_id,
                        "attribute_name": "occupancy_raw",
                        "raw_value": occ_raw,
                        "normalized_value": rms_occ,
                        "page_number": page_num,
                        "sheet_name": None,
                        "row_index": None,
                        "column_name": None,
                        "bounding_box": bbox,
                        "snippet_text": clean_body[:280],
                        "extraction_method": "narrative_nlp",
                        "confidence_score": 0.98,
                        "is_canonical": True,
                        "selection_reason": "On-site engineering occupancy assessment supersedes broker schedule"
                    })

                # 4. Extract Year Built if explicitly stated
                yr_match = re.search(r'\b(?:built originally in|built in)\s+(\d{4})\b', clean_body, re.IGNORECASE)
                if yr_match:
                    yr_val = parse_int(yr_match.group(1))
                    rects = page.search_for(yr_match.group(0))
                    bbox = self._normalize_rect(rects[0], width, height) if rects else header_bbox
                    observations.append({
                        "document_id": document_id,
                        "attribute_name": "year_built",
                        "raw_value": yr_match.group(1),
                        "normalized_value": yr_val,
                        "page_number": page_num,
                        "sheet_name": None,
                        "row_index": None,
                        "column_name": None,
                        "bounding_box": bbox,
                        "snippet_text": clean_body[:280],
                        "extraction_method": "narrative_nlp",
                        "confidence_score": 0.97,
                        "is_canonical": False,
                        "selection_reason": "Engineering inspection historical year built verification"
                    })

                # 5. Extract Sprinkler System & Detailed Sprinkler Type
                sprinkler_match = re.search(
                    r'(Clean Agent Novec 1230|AFFF foam-water deluge system|double-interlock pre-action system|wet pipe system meeting NFPA 13|water deluge suppression|retrofit wet-pipe sprinkler system|wet pipe[^\.]+|deluge system[^\.]+|pre-action[^\.]+)',
                    clean_body, re.IGNORECASE
                )
                if sprinkler_match:
                    sp_raw = sprinkler_match.group(1).strip()
                    rects = page.search_for(sp_raw[:25])
                    bbox = self._normalize_rect(rects[0], width, height) if rects else header_bbox

                    observations.append({
                        "document_id": document_id,
                        "attribute_name": "sprinkler_system",
                        "raw_value": sp_raw,
                        "normalized_value": True,
                        "page_number": page_num,
                        "sheet_name": None,
                        "row_index": None,
                        "column_name": None,
                        "bounding_box": bbox,
                        "snippet_text": clean_body[:280],
                        "extraction_method": "narrative_nlp",
                        "confidence_score": 0.98,
                        "is_canonical": True,
                        "selection_reason": "On-site verified fire suppression system"
                    })
                    observations.append({
                        "document_id": document_id,
                        "attribute_name": "sprinkler_type",
                        "raw_value": sp_raw,
                        "normalized_value": sp_raw,
                        "page_number": page_num,
                        "sheet_name": None,
                        "row_index": None,
                        "column_name": None,
                        "bounding_box": bbox,
                        "snippet_text": clean_body[:280],
                        "extraction_method": "narrative_nlp",
                        "confidence_score": 0.98,
                        "is_canonical": True,
                        "selection_reason": "Engineering inspection suppression specification"
                    })

        return observations

    def _parse_generic_pdf(self, doc: pymupdf.Document, document_id: str) -> List[Dict[str, Any]]:
        observations = []
        for p_idx, page in enumerate(doc):
            page_num = p_idx + 1
            width = page.rect.width
            height = page.rect.height
            blocks = page.get_text("blocks")
            for b in blocks:
                block_text = b[4].strip()
                if not block_text:
                    continue
                rect = pymupdf.Rect(b[0], b[1], b[2], b[3])
                bbox = self._normalize_rect(rect, width, height)
                observations.append({
                    "document_id": document_id,
                    "attribute_name": "general_text",
                    "raw_value": block_text[:200],
                    "normalized_value": block_text[:200],
                    "page_number": page_num,
                    "sheet_name": None,
                    "row_index": None,
                    "column_name": None,
                    "bounding_box": bbox,
                    "snippet_text": block_text[:200],
                    "extraction_method": "pdf_text_block",
                    "confidence_score": 0.8,
                    "is_canonical": False,
                    "selection_reason": "Generic text block extraction"
                })
        return observations
