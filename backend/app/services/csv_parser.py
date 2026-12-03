import csv
import re
from pathlib import Path
from typing import List, Dict, Any
from backend.app.services.normalizer import (
    normalize_construction, normalize_occupancy, normalize_state,
    parse_currency, parse_boolean, parse_int, parse_float
)
from backend.app.services.excel_parser import HEADER_MAPPINGS

class CSVParser:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)

    def parse(self, document_id: str) -> List[Dict[str, Any]]:
        """
        Parses a secondary CSV schedule (e.g. Coastal Facilities Update)
        with row/col level provenance tracking.
        """
        observations: List[Dict[str, Any]] = []

        with open(self.file_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header_row = next(reader, None)
            if not header_row:
                return observations

            col_to_field: Dict[int, str] = {}
            col_names: Dict[int, str] = {}

            for c_idx, raw_col in enumerate(header_row):
                col_clean = raw_col.strip().lower()
                col_names[c_idx] = raw_col.strip()

                matched = False
                for field, aliases in HEADER_MAPPINGS.items():
                    if col_clean in aliases:
                        col_to_field[c_idx] = field
                        matched = True
                        break
                
                if not matched:
                    for field, aliases in HEADER_MAPPINGS.items():
                        for alias in aliases:
                            if alias in col_clean:
                                col_to_field[c_idx] = field
                                matched = True
                                break
                        if matched:
                            break

            for r_idx, row in enumerate(reader, start=2):
                if not any(row):
                    continue

                for c_idx, val in enumerate(row):
                    if c_idx not in col_to_field or not val:
                        continue

                    raw_val_str = str(val).strip()
                    if not raw_val_str:
                        continue

                    field = col_to_field[c_idx]
                    col_name = col_names.get(c_idx, f"Col_{c_idx}")

                    norm_val: Any = raw_val_str
                    if field in ("building_value", "contents_value", "business_interruption_value", "total_insured_value"):
                        norm_val = parse_currency(raw_val_str)
                    elif field == "sprinkler_system":
                        norm_val = parse_boolean(raw_val_str)
                    elif field in ("year_built", "number_of_stories"):
                        norm_val = parse_int(raw_val_str)
                    elif field == "square_footage":
                        norm_val = parse_float(raw_val_str)
                    elif field == "state_province":
                        norm_val = normalize_state(raw_val_str)
                    elif field == "construction_class":
                        canon_c, _ = normalize_construction(raw_val_str)
                        norm_val = canon_c
                    elif field == "occupancy_raw":
                        rms_occ, _ = normalize_occupancy(raw_val_str)
                        norm_val = rms_occ

                    obs = {
                        "document_id": document_id,
                        "attribute_name": field,
                        "raw_value": raw_val_str,
                        "normalized_value": norm_val,
                        "page_number": 1,
                        "sheet_name": "CSV",
                        "row_index": r_idx,
                        "column_name": col_name,
                        "bounding_box": None,
                        "snippet_text": f"CSV Row {r_idx}, Col '{col_name}': {raw_val_str}",
                        "extraction_method": "tabular_cell",
                        "confidence_score": 0.95,
                        "is_canonical": False,
                        "selection_reason": "Secondary schedule observation"
                    }
                    observations.append(obs)

        return observations
