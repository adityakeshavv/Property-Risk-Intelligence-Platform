import re
from pathlib import Path
from typing import List, Dict, Any, Optional
import openpyxl
from backend.app.services.normalizer import (
    normalize_construction, normalize_occupancy, normalize_state,
    parse_currency, parse_boolean, parse_int, parse_float
)

HEADER_MAPPINGS = {
    "property_ref_id": [
        "loc #", "loc_#", "location #", "prop id", "prop_id", "property id", "property_id", "location id", "loc id", "prem #"
    ],
    "property_name": [
        "location / building name", "building name", "location name", "facility name", "facility_name", "property name", "property_name"
    ],
    "address_line1": [
        "street address", "street_address", "address", "street", "address 1", "address line 1", "location address"
    ],
    "city": ["city", "town", "municipality"],
    "state_province": ["st", "state", "province", "state/province"],
    "postal_code": ["zip code", "zip", "postal code", "postal_code", "zipcode"],
    "construction_class": ["const type", "construction type", "construction", "const rating", "construction_rating", "construction class"],
    "occupancy_raw": ["occ description", "occupancy description", "occupancy", "occ", "occupancy class", "occupancy_class"],
    "year_built": ["year built", "year", "yr built", "built year", "year_built"],
    "number_of_stories": ["stories", "number of stories", "story count", "floors", "no of stories", "number_of_stories"],
    "square_footage": ["area (sq ft)", "area", "sq ft", "square footage", "gross area", "sqft", "square_footage"],
    "sprinkler_system": ["sprinklered?", "sprinkler", "sprinklers", "sprinklered", "fire sprinkler", "sprinkler_system"],
    "building_value": ["bldg val ($)", "bldg val", "building value", "building limit", "bldg limit", "bldg", "building_value"],
    "contents_value": ["cont val ($)", "cont val", "contents value", "contents limit", "cont limit", "contents", "contents_value"],
    "business_interruption_value": ["bi val ($)", "bi val", "bi value", "bi limit", "business interruption", "business_interruption_value"],
    "total_insured_value": ["total insured value ($)", "total insured value", "total_insured_value", "tiv ($)", "tiv", "total tiv", "total value"]
}

class ExcelSOVParser:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)

    def parse(self, document_id: str) -> List[Dict[str, Any]]:
        """
        Parses an Excel Statement of Values (.xlsx) and returns a list of raw attribute observations
        with full provenance (sheet name, row, col, raw value, normalized value).
        """
        wb = openpyxl.load_workbook(self.file_path, data_only=True)
        sheet = wb.active
        
        # 1. Identify Header Row (scan first 15 rows for the row with max mapped headers)
        header_row_idx = None
        best_col_to_field: Dict[int, str] = {}
        best_col_names: Dict[int, str] = {}
        max_matches = 0

        for r in range(1, min(20, sheet.max_row + 1)):
            current_col_to_field: Dict[int, str] = {}
            current_col_names: Dict[int, str] = {}

            for c in range(1, sheet.max_column + 1):
                val = sheet.cell(row=r, column=c).value
                if not val:
                    continue
                val_clean = str(val).strip().lower()
                current_col_names[c] = str(val).strip()

                # Pass 1: exact matches
                matched = False
                for field, aliases in HEADER_MAPPINGS.items():
                    if val_clean in aliases:
                        current_col_to_field[c] = field
                        matched = True
                        break
                
                # Pass 2: substring matching if not matched in pass 1
                if not matched:
                    for field, aliases in HEADER_MAPPINGS.items():
                        for alias in aliases:
                            if re.search(r'\b' + re.escape(alias) + r'\b', val_clean):
                                current_col_to_field[c] = field
                                matched = True
                                break
                        if matched:
                            break

            if len(current_col_to_field) > max_matches and len(current_col_to_field) >= 3:
                max_matches = len(current_col_to_field)
                header_row_idx = r
                best_col_to_field = current_col_to_field
                best_col_names = current_col_names

        if not header_row_idx:
            header_row_idx = 1
            col_to_field = {}
            col_names = {}
        else:
            col_to_field = best_col_to_field
            col_names = best_col_names

        # 2. Iterate data rows
        observations: List[Dict[str, Any]] = []

        for r in range(header_row_idx + 1, sheet.max_row + 1):
            row_has_data = any(sheet.cell(row=r, column=c).value is not None for c in range(1, sheet.max_column + 1))
            if not row_has_data:
                continue

            first_cell_val = str(sheet.cell(row=r, column=1).value or "").strip().lower()
            if "total" in first_cell_val or "portfolio" in first_cell_val or "summary" in first_cell_val:
                continue

            row_obs = []
            for c, field in col_to_field.items():
                cell = sheet.cell(row=r, column=c)
                raw_val = cell.value
                if raw_val is None or str(raw_val).strip() == "":
                    continue

                raw_val_str = str(raw_val).strip()
                col_name = col_names.get(c, f"Col_{c}")

                # Calculate normalized value
                norm_val: Any = raw_val_str
                if field in ("building_value", "contents_value", "business_interruption_value", "total_insured_value"):
                    norm_val = parse_currency(raw_val)
                elif field == "sprinkler_system":
                    norm_val = parse_boolean(raw_val)
                elif field in ("year_built", "number_of_stories"):
                    norm_val = parse_int(raw_val)
                elif field == "square_footage":
                    norm_val = parse_float(raw_val)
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
                    "page_number": None,
                    "sheet_name": sheet.title,
                    "row_index": r,
                    "column_name": col_name,
                    "bounding_box": None,
                    "snippet_text": f"Sheet '{sheet.title}' Row {r}, Col '{col_name}': {raw_val_str}",
                    "extraction_method": "tabular_cell",
                    "confidence_score": 1.0,
                    "is_canonical": True,
                    "selection_reason": "Primary broker schedule value"
                }
                row_obs.append(obs)

            observations.extend(row_obs)

        return observations
