import re
import difflib
from typing import List, Dict, Any, Optional, Tuple
from backend.app.services.normalizer import is_standard_construction_term, VALID_USPS_STATES

def normalize_address(addr: str) -> str:
    """
    Normalizes street address string for entity matching:
    lowercased, abbreviations standardized, punctuation and unit numbers removed.
    """
    if not addr:
        return ""
    s = addr.lower().strip()
    # Strip unit/suite/bldg/apt suffixes: e.g. "Suite 100", "Bldg B", "Apt 4"
    s = re.sub(r'\b(suite|ste|bldg|building|unit|apt|apartment|fl|floor)\s*[\w#-]+', '', s)
    s = re.sub(r'[^\w\s]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    
    replacements = {
        " street": " st",
        " avenue": " ave",
        " boulevard": " blvd",
        " road": " rd",
        " drive": " dr",
        " parkway": " pkwy",
        " highway": " hwy",
        " lane": " ln",
        " north": " n",
        " south": " s",
        " east": " e",
        " west": " w"
    }
    for full, abbr in replacements.items():
        if s.endswith(full):
            s = s[:-len(full)] + abbr
        s = s.replace(full + " ", abbr + " ")
    return s

def address_similarity(addr1: str, addr2: str) -> float:
    """
    Combines sequence ratio and token set overlap for fuzzy address matching.
    """
    n1 = normalize_address(addr1)
    n2 = normalize_address(addr2)
    if not n1 or not n2:
        return 0.0
    if n1 == n2:
        return 1.0
    seq_ratio = difflib.SequenceMatcher(None, n1, n2).ratio()
    tokens1 = set(n1.split())
    tokens2 = set(n2.split())
    if not tokens1 or not tokens2:
        return seq_ratio
    jaccard = len(tokens1 & tokens2) / len(tokens1 | tokens2)
    return max(seq_ratio, 0.5 * seq_ratio + 0.5 * jaccard)

class EntityResolver:
    """
    Resolves extracted observations across multiple documents into canonical property entities.
    Links observations by Ref ID, Street Address, and Facility Name.
    Tracks fuzzy duplicate candidates for validation/triage.
    Applies source authority rules to select canonical attributes.
    """
    def __init__(self):
        pass

    def cluster_observations_by_property(
        self,
        document_observations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Groups observations into distinct property clusters.
        Returns a list of canonical property dicts with observations and duplicate_candidates attached.
        """
        # Step 1: Group observations by row / section within each document
        row_groups: Dict[str, Dict[str, Any]] = {}

        for obs in document_observations:
            doc_id = obs["document_id"]
            sh = obs.get("sheet_name")
            r = obs.get("row_index")
            p = obs.get("page_number")

            if r is not None:
                group_key = f"{doc_id}_{sh}_{r}"
            elif p is not None:
                loc_id_match = re.search(r'\b(LOC-\d{3}|#\d{2})\b', obs.get("snippet_text", ""))
                loc_token = loc_id_match.group(1) if loc_id_match else f"p{p}_{obs.get('attribute_name')}"
                group_key = f"{doc_id}_{loc_token}"
            else:
                group_key = f"{doc_id}_{obs.get('id', id(obs))}"

            if group_key not in row_groups:
                row_groups[group_key] = {
                    "group_key": group_key,
                    "document_id": doc_id,
                    "sheet_name": sh,
                    "row_index": r,
                    "page_number": p,
                    "property_ref_id": None,
                    "address_line1": None,
                    "city": None,
                    "state_province": None,
                    "postal_code": None,
                    "property_name": None,
                    "total_insured_value": None,
                    "observations": []
                }
            
            row_groups[group_key]["observations"].append(obs)
            attr = obs["attribute_name"]
            norm_val = obs["normalized_value"]
            if attr == "property_ref_id" and norm_val:
                row_groups[group_key]["property_ref_id"] = str(norm_val)
            elif attr == "address_line1" and norm_val:
                row_groups[group_key]["address_line1"] = str(norm_val)
            elif attr == "city" and norm_val:
                row_groups[group_key]["city"] = str(norm_val)
            elif attr == "state_province" and norm_val:
                row_groups[group_key]["state_province"] = str(norm_val)
            elif attr == "postal_code" and norm_val:
                row_groups[group_key]["postal_code"] = str(norm_val)
            elif attr == "property_name" and norm_val:
                row_groups[group_key]["property_name"] = str(norm_val)
            elif attr == "total_insured_value" and norm_val is not None:
                row_groups[group_key]["total_insured_value"] = norm_val

        # Step 2: Merge row groups into Canonical Property Clusters & detect duplicate candidates
        clusters: Dict[str, Dict[str, Any]] = {}
        address_to_cluster_key: Dict[str, str] = {}

        # Process primary non-suffix groups first so base LOC-XXX clusters are established cleanly
        sorted_groups = sorted(
            row_groups.values(),
            key=lambda g: (
                1 if (g["property_ref_id"] and re.match(r'^LOC-\d{3}-', g["property_ref_id"])) else 0,
                g["document_id"],
                g["row_index"] or 0
            )
        )

        for group in sorted_groups:
            ref_id = group["property_ref_id"]
            addr = group["address_line1"]
            st = group["state_province"]
            norm_addr = normalize_address(addr) if addr else ""
            addr_key = f"{norm_addr}_{st}" if norm_addr and st else None

            # Base ID if suffixed (e.g. LOC-001-B -> LOC-001, LOC-012-DUP -> LOC-012)
            base_ref_id = ref_id
            is_suffixed_id = False
            if ref_id:
                m_base = re.match(r'^(LOC-\d{3})(-[\w]+)$', ref_id)
                if m_base:
                    base_ref_id = m_base.group(1)
                    is_suffixed_id = True

            target_key = None
            match_reason = None
            sim_score = 1.0

            # 2a. Match via exact normalized address + state first (catches duplicates even with different IDs!)
            if addr_key and addr_key in address_to_cluster_key:
                target_key = address_to_cluster_key[addr_key]
                match_reason = "exact_normalized_address"
                sim_score = 1.0
            elif norm_addr and len(norm_addr) > 5:
                # 2b. Fuzzy address similarity
                for existing_addr_key, existing_c_key in address_to_cluster_key.items():
                    existing_norm_addr = existing_addr_key.split("_")[0]
                    existing_st = existing_addr_key.split("_")[1] if "_" in existing_addr_key else ""
                    if st and existing_st and st != existing_st:
                        continue
                    ratio = difflib.SequenceMatcher(None, norm_addr, existing_norm_addr).ratio()
                    if ratio >= 0.88:
                        target_key = existing_c_key
                        match_reason = "fuzzy_address"
                        sim_score = round(ratio, 3)
                        break

            # 2c. Fall back to base property_ref_id match (e.g., P.O. Box in SOV matching Eng Report LOC-017)
            if not target_key and base_ref_id and base_ref_id in clusters:
                target_key = base_ref_id
                match_reason = "property_ref_id"
                sim_score = 1.0

            if not target_key:
                target_key = base_ref_id if base_ref_id else f"PROP_{len(clusters)+1:03d}"
                clusters[target_key] = {
                    "cluster_id": target_key,
                    "property_ref_id": base_ref_id or target_key,
                    "primary_doc_ids": set(),
                    "seen_ref_ids": set(),
                    "duplicate_candidates": [],
                    "observations": []
                }

            cluster = clusters[target_key]

            # Detect suspected duplicates:
            # 1) Another row group has a DIFFERENT raw property_ref_id (like LOC-001-B, LOC-012-DUP, LOC-037-ALT)
            # 2) Or multiple row groups inside the SAME document resolved to the same property
            is_dup_group = False
            if is_suffixed_id or (ref_id and cluster["seen_ref_ids"] and ref_id not in cluster["seen_ref_ids"] and ref_id != cluster["property_ref_id"]):
                is_dup_group = True
            elif group["document_id"] in cluster["primary_doc_ids"] and group["row_index"] is not None:
                is_dup_group = True

            if is_dup_group:
                cluster["duplicate_candidates"].append({
                    "duplicate_ref_id": ref_id,
                    "property_name": group["property_name"],
                    "address_line1": group["address_line1"],
                    "city": group["city"],
                    "state_province": group["state_province"],
                    "total_insured_value": group["total_insured_value"],
                    "document_id": group["document_id"],
                    "sheet_name": group["sheet_name"],
                    "row_index": group["row_index"],
                    "similarity_score": sim_score,
                    "match_reason": match_reason or "ref_and_address_overlap"
                })
                # Tag observations from this duplicate row so canonical values aren't overwritten by it
                for o in group["observations"]:
                    o["is_duplicate_candidate"] = True
            else:
                cluster["primary_doc_ids"].add(group["document_id"])
                if ref_id:
                    cluster["seen_ref_ids"].add(ref_id)

            if addr_key and "p.o. box" not in norm_addr and "po box" not in norm_addr:
                address_to_cluster_key[addr_key] = target_key

            cluster["observations"].extend(group["observations"])

        # Step 3: Consolidate each cluster into a Canonical Property Record
        resolved_properties = []
        for c_key, cluster in clusters.items():
            canonical_record = self._consolidate_cluster(
                cluster["property_ref_id"],
                cluster["observations"],
                cluster["duplicate_candidates"]
            )
            resolved_properties.append(canonical_record)

        resolved_properties.sort(key=lambda p: p.get("property_ref_id", ""))
        return resolved_properties

    def _consolidate_cluster(
        self,
        default_ref_id: str,
        observations: List[Dict[str, Any]],
        duplicate_candidates: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Determines canonical attribute values from observations using source authority rules.
        """
        attr_buckets: Dict[str, List[Dict[str, Any]]] = {}
        for obs in observations:
            name = obs["attribute_name"]
            if name not in attr_buckets:
                attr_buckets[name] = []
            attr_buckets[name].append(obs)

        canonical_data: Dict[str, Any] = {
            "property_ref_id": default_ref_id,
            "property_name": "",
            "address_line1": "",
            "city": "",
            "state_province": "",
            "postal_code": "",
            "county": None,
            "country": "USA",
            "latitude": None,
            "longitude": None,
            "construction_class": None,
            "construction_code_iso": None,
            "construction_description": None,
            "year_built": None,
            "number_of_stories": None,
            "square_footage": None,
            "roof_geometry": None,
            "roof_covering": None,
            "roof_anchor": None,
            "cladding_type": None,
            "occupancy_code_rms": None,
            "occupancy_description": None,
            "occupancy_raw": None,
            "number_of_occupants": None,
            "sprinkler_system": None,
            "sprinkler_type": None,
            "sprinkler_coverage_pct": None,
            "fire_alarm_type": None,
            "distance_to_hydrant_ft": None,
            "distance_to_fire_station_miles": None,
            "flood_protection_barriers": False,
            "building_value": 0.0,
            "contents_value": 0.0,
            "business_interruption_value": 0.0,
            "total_insured_value": 0.0,
            "currency": "USD",
            "effective_date": "2026-01-01",
            "expiration_date": "2027-01-01",
            "last_survey_date": None,
            "surveyor_name": None,
            "hazard_notes": None,
            "observations": observations,
            "duplicate_candidates": duplicate_candidates
        }

        for attr_name, obs_list in attr_buckets.items():
            def priority_key(o):
                is_dup = 1 if o.get("is_duplicate_candidate") else 0
                method = o.get("extraction_method", "")
                conf = o.get("confidence_score", 0.0)
                reason = o.get("selection_reason", "")
                is_eng = "engineering" in reason.lower() or method == "narrative_nlp"
                is_excel = o.get("sheet_name") is not None and o.get("sheet_name") != "CSV"
                is_csv = o.get("sheet_name") == "CSV"

                # Duplicate candidate lines always rank lowest
                if is_dup:
                    return (0, conf)

                # Engineering reports hold highest authority on construction, occupancy, physical address, protection
                if is_eng and attr_name in ("construction_class", "occupancy_raw", "sprinkler_system", "sprinkler_type", "address_line1", "year_built"):
                    return (4, conf)

                # For construction_class, prefer standard ISO-recognized vocabulary over unclassified raw strings
                if attr_name == "construction_class":
                    std_bonus = 1 if is_standard_construction_term(o.get("raw_value", "")) else 0
                    if is_excel:
                        return (2 + std_bonus, conf)
                    if is_csv:
                        return (1 + std_bonus, conf)

                # For postal_code / address_line1, prefer clean formatted values if primary is invalid
                if attr_name == "postal_code":
                    valid_zip = 1 if re.match(r'^\d{5}(-\d{4})?$', str(o.get("raw_value", "")).strip()) else 0
                    return (2 if is_excel else 1, valid_zip, conf)

                if is_excel:
                    return (3, conf)
                return (2, conf)

            sorted_obs = sorted(obs_list, key=priority_key, reverse=True)
            winner = sorted_obs[0]

            for o in obs_list:
                o["is_canonical"] = (o is winner)

            val = winner.get("normalized_value")
            if val is not None:
                if attr_name in canonical_data:
                    canonical_data[attr_name] = val
                if attr_name == "property_ref_id":
                    m = re.match(r'^(LOC-\d{3})', str(val))
                    canonical_data["property_ref_id"] = m.group(1) if m else str(val)
                elif attr_name == "construction_class":
                    canonical_data["construction_class"] = str(val)
                    iso_match = re.search(r'ISO\s*([1-6])', str(val))
                    if iso_match:
                        canonical_data["construction_code_iso"] = iso_match.group(1)
                elif attr_name == "occupancy_raw":
                    canonical_data["occupancy_raw"] = str(winner.get("raw_value", val))
                    canonical_data["occupancy_description"] = str(val)
                    canonical_data["occupancy_code_rms"] = str(val)
                elif attr_name == "sprinkler_system":
                    canonical_data["sprinkler_system"] = bool(val)
                    # Only record sprinkler_type if raw value actually contains specific type beyond YES/NO
                    raw_sp = str(winner.get("raw_value", "")).strip()
                    if raw_sp.lower() not in ("yes", "no", "true", "false", "1", "0", "y", "n"):
                        canonical_data["sprinkler_type"] = raw_sp
                elif attr_name == "sprinkler_type":
                    canonical_data["sprinkler_type"] = str(val)

        return canonical_data
