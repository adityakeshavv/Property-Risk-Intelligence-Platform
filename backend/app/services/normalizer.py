import re
import difflib
from typing import Optional, Tuple, Dict, Any

# Standard Controlled ISO Construction Classification Mappings
ISO_CONSTRUCTION_MAP = {
    # ISO 1 - Frame
    "frame": ("ISO 1 - Frame", "1"),
    "wood": ("ISO 1 - Frame", "1"),
    "wood frame": ("ISO 1 - Frame", "1"),
    "frame (wood)": ("ISO 1 - Frame", "1"),
    "timber": ("ISO 1 - Frame", "1"),
    "light wood frame": ("ISO 1 - Frame", "1"),
    
    # ISO 2 - Joisted Masonry
    "joisted masonry": ("ISO 2 - Joisted Masonry", "2"),
    "masonry joisted": ("ISO 2 - Joisted Masonry", "2"),
    "masonry block wall": ("ISO 2 - Joisted Masonry", "2"),
    "heavy joisted masonry": ("ISO 2 - Joisted Masonry", "2"),
    "brick joisted": ("ISO 2 - Joisted Masonry", "2"),
    "cmu wood roof": ("ISO 2 - Joisted Masonry", "2"),
    "unreinforced brick masonry building features heavy timber joists": ("ISO 2 - Joisted Masonry", "2"),
    
    # ISO 3 - Non-Combustible
    "non-combustible": ("ISO 3 - Non-Combustible", "3"),
    "non combustible": ("ISO 3 - Non-Combustible", "3"),
    "noncombustible": ("ISO 3 - Non-Combustible", "3"),
    "structural steel & metal sheeting": ("ISO 3 - Non-Combustible", "3"),
    "structural steel and metal sheeting": ("ISO 3 - Non-Combustible", "3"),
    "steel frame / metal walls": ("ISO 3 - Non-Combustible", "3"),
    "non-combustible steel frame": ("ISO 3 - Non-Combustible", "3"),
    "structural steel non-combustible": ("ISO 3 - Non-Combustible", "3"),
    "structural steel & metal panels": ("ISO 3 - Non-Combustible", "3"),
    "insulated metal on steel frame": ("ISO 3 - Non-Combustible", "3"),
    "insulated metal on structural steel": ("ISO 3 - Non-Combustible", "3"),
    "heavy steel frame non-combustible": ("ISO 3 - Non-Combustible", "3"),
    "non-combustible metal": ("ISO 3 - Non-Combustible", "3"),
    "non-combustible metal frame": ("ISO 3 - Non-Combustible", "3"),
    "steel pre-engineered": ("ISO 3 - Non-Combustible", "3"),
    "all steel": ("ISO 3 - Non-Combustible", "3"),
    "unprotected steel": ("ISO 3 - Non-Combustible", "3"),
    
    # ISO 4 - Masonry Non-Combustible
    "masonry non-combustible": ("ISO 4 - Masonry Non-Combustible", "4"),
    "masonry non combustible": ("ISO 4 - Masonry Non-Combustible", "4"),
    "precast concrete tilt-up": ("ISO 4 - Masonry Non-Combustible", "4"),
    "concrete tilt-up": ("ISO 4 - Masonry Non-Combustible", "4"),
    "concrete tilt-up / steel trusses": ("ISO 4 - Masonry Non-Combustible", "4"),
    "insulated concrete tilt-up": ("ISO 4 - Masonry Non-Combustible", "4"),
    "insulated concrete panels": ("ISO 4 - Masonry Non-Combustible", "4"),
    "reinforced tilt-up concrete": ("ISO 4 - Masonry Non-Combustible", "4"),
    "heavy masonry tilt-up": ("ISO 4 - Masonry Non-Combustible", "4"),
    "precast concrete tilt-wall": ("ISO 4 - Masonry Non-Combustible", "4"),
    "precast concrete panels": ("ISO 4 - Masonry Non-Combustible", "4"),
    "heavy masonry block": ("ISO 4 - Masonry Non-Combustible", "4"),
    "structural steel & tilt-up": ("ISO 4 - Masonry Non-Combustible", "4"),
    "reinforced masonry non-combustible": ("ISO 4 - Masonry Non-Combustible", "4"),
    "cmu steel roof": ("ISO 4 - Masonry Non-Combustible", "4"),
    
    # ISO 5 - Modified Fire Resistive
    "modified fire resistive": ("ISO 5 - Modified Fire Resistive", "5"),
    "modified fire-resistive": ("ISO 5 - Modified Fire Resistive", "5"),
    "heavy steel frame with concrete": ("ISO 5 - Modified Fire Resistive", "5"),
    "reinforced concrete & steel": ("ISO 5 - Modified Fire Resistive", "5"),
    "reinforced concrete and steel": ("ISO 5 - Modified Fire Resistive", "5"),
    "modified fire resistive steel & concrete": ("ISO 5 - Modified Fire Resistive", "5"),
    "protected steel frame": ("ISO 5 - Modified Fire Resistive", "5"),
    "seismic steel moment frame": ("ISO 5 - Modified Fire Resistive", "5"),
    "protected steel": ("ISO 5 - Modified Fire Resistive", "5"),
    
    # ISO 6 - Fire Resistive
    "fire resistive": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "fire-resistive": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "reinforced concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "reinforced concrete frame": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "reinforced concrete post-tension": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "cast-in-place concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "cast-in-place reinforced concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "fire-resistive concrete encased": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "fire-resistive concrete core": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "fire resistive precast concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "steel frame fire resistive encased": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "structural steel fire resistive": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "heavy seismic cast-in-place concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "heavy reinforced concrete silo & shed": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "iso class 6 reinforced concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "cast-in-place concrete fire resistive": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "reinforced concrete blast-resistant wall": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "fire resistive concrete": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6"),
    "iso 6 - fire resistive (reinforced concrete)": ("ISO 6 - Fire Resistive (Reinforced Concrete)", "6")
}

ISO_CLASSES_BY_CODE = {
    "1": "ISO 1 - Frame",
    "2": "ISO 2 - Joisted Masonry",
    "3": "ISO 3 - Non-Combustible",
    "4": "ISO 4 - Masonry Non-Combustible",
    "5": "ISO 5 - Modified Fire Resistive",
    "6": "ISO 6 - Fire Resistive (Reinforced Concrete)"
}

# Ordered by domain specificity (high-hazard / specialized terms first, generic assembly/warehouse later)
RMS_OCCUPANCY_KEYWORDS = [
    ("semiconductor", "High-Tech Manufacturing"),
    ("wafer", "High-Tech Manufacturing"),
    ("cleanroom fabrication", "High-Tech Manufacturing"),
    ("high-tech", "High-Tech Manufacturing"),
    ("optical sensor", "High-Tech Manufacturing"),
    ("hardware engineering", "High-Tech Manufacturing"),
    ("lithium-ion battery", "Battery / High-Hazard Manufacturing"),
    ("ev battery", "Automotive Assembly"),
    ("automotive tier 1", "Automotive Assembly"),
    ("automotive assembly", "Automotive Assembly"),
    ("automotive import", "Automotive Staging"),
    ("automotive staging", "Automotive Staging"),
    ("auto parts staging", "Automotive Staging"),
    ("chemical synthesis", "Chemical Processing"),
    ("chemical processing", "Chemical Processing"),
    ("chemical", "Chemical Processing"),
    ("petrochem", "Chemical Processing"),
    ("bulk liquids", "Chemical Processing"),
    ("petrochemical", "Chemical Processing"),
    ("precision aerospace", "Precision Manufacturing"),
    ("aerospace", "Precision Manufacturing"),
    ("heavy machinery", "Heavy Manufacturing"),
    ("heavy manufacturing", "Heavy Manufacturing"),
    ("heavy equipment", "Heavy Equipment"),
    ("data facility", "Data Center"),
    ("data center", "Data Center"),
    ("colocation", "Data Center"),
    ("biotech", "Laboratory / R&D"),
    ("cleanrooms", "Laboratory / R&D"),
    ("life science", "Laboratory / R&D"),
    ("research triangle lab", "Laboratory / R&D"),
    ("laboratory", "Laboratory / R&D"),
    ("energy storage", "Utility / Power Storage"),
    ("power storage", "Utility / Power Storage"),
    ("cold storage", "Cold Storage Warehouse"),
    ("refrigerated", "Cold Storage Warehouse"),
    ("perishable", "Cold Storage Warehouse"),
    ("bottling", "Food Processing"),
    ("food beverage", "Food Processing"),
    ("food processing", "Food Processing"),
    ("grain & agricultural", "Agricultural Storage"),
    ("agricultural", "Agricultural Storage"),
    ("marine terminal", "Terminal / Freight"),
    ("intermodal", "Terminal / Freight"),
    ("rail logistics", "Terminal / Freight"),
    ("air cargo", "Terminal / Freight"),
    ("freight", "Terminal / Freight"),
    ("terminal", "Terminal / Freight"),
    ("cargo depot", "Terminal / Freight"),
    ("light industrial", "Light Manufacturing"),
    ("light assembly", "Light Manufacturing"),
    ("packaging materials", "Light Manufacturing"),
    ("assembly", "Light Manufacturing"),
    ("hotel", "Hospitality / Hotel"),
    ("hospitality", "Hospitality / Hotel"),
    ("inn & suites", "Hospitality / Hotel"),
    ("resort", "Hospitality / Hotel"),
    ("shopping mall", "Shopping Center / Retail"),
    ("retail", "Shopping Center / Retail"),
    ("galleria mall", "Shopping Center / Retail"),
    ("shopping center", "Shopping Center / Retail"),
    ("e-commerce", "General Warehouse"),
    ("distribution", "General Warehouse"),
    ("logistics center", "General Warehouse"),
    ("supply depot", "General Warehouse"),
    ("materials warehouse", "General Warehouse"),
    ("dry goods", "General Warehouse"),
    ("fulfillment", "General Warehouse"),
    ("consumer goods", "General Warehouse"),
    ("plumbing supplies", "General Warehouse"),
    ("medical supplies", "General Warehouse"),
    ("general warehouse", "General Warehouse"),
    ("warehousing", "General Warehouse"),
    ("office", "Commercial Office"),
    ("flex", "Commercial Office"),
    ("banking", "Commercial Office"),
    ("corporate", "Commercial Office"),
    ("headquarters", "Commercial Office"),
    ("consulting", "Commercial Office"),
    ("wealth management", "Commercial Office"),
    ("insurance claims", "Commercial Office"),
    ("commercial office", "Commercial Office"),
]

US_STATES = {
    "alabama": "AL", "al": "AL",
    "alaska": "AK", "ak": "AK",
    "arizona": "AZ", "az": "AZ",
    "arkansas": "AR", "ar": "AR",
    "california": "CA", "ca": "CA",
    "colorado": "CO", "co": "CO",
    "connecticut": "CT", "ct": "CT",
    "delaware": "DE", "de": "DE",
    "florida": "FL", "fl": "FL",
    "georgia": "GA", "ga": "GA",
    "hawaii": "HI", "hi": "HI",
    "idaho": "ID", "id": "ID",
    "illinois": "IL", "il": "IL",
    "indiana": "IN", "in": "IN",
    "iowa": "IA", "ia": "IA",
    "kansas": "KS", "ks": "KS",
    "kentucky": "KY", "ky": "KY",
    "louisiana": "LA", "la": "LA",
    "maine": "ME", "me": "ME",
    "maryland": "MD", "md": "MD",
    "massachusetts": "MA", "ma": "MA",
    "michigan": "MI", "mi": "MI",
    "minnesota": "MN", "mn": "MN",
    "mississippi": "MS", "ms": "MS",
    "missouri": "MO", "mo": "MO",
    "montana": "MT", "mt": "MT",
    "nebraska": "NE", "ne": "NE",
    "nevada": "NV", "nv": "NV",
    "new hampshire": "NH", "nh": "NH",
    "new jersey": "NJ", "nj": "NJ",
    "new mexico": "NM", "nm": "NM",
    "new york": "NY", "ny": "NY",
    "north carolina": "NC", "nc": "NC",
    "north dakota": "ND", "nd": "ND",
    "ohio": "OH", "oh": "OH",
    "oklahoma": "OK", "ok": "OK",
    "oregon": "OR", "or": "OR",
    "pennsylvania": "PA", "pa": "PA",
    "rhode island": "RI", "ri": "RI",
    "south carolina": "SC", "sc": "SC",
    "south dakota": "SD", "sd": "SD",
    "tennessee": "TN", "tn": "TN",
    "texas": "TX", "tx": "TX",
    "utah": "UT", "ut": "UT",
    "vermont": "VT", "vt": "VT",
    "virginia": "VA", "va": "VA",
    "washington": "WA", "wa": "WA",
    "west virginia": "WV", "wv": "WV",
    "wisconsin": "WI", "wi": "WI",
    "wyoming": "WY", "wy": "WY"
}

VALID_USPS_STATES = set(US_STATES.values())

def is_standard_construction_term(raw_text: Optional[str]) -> bool:
    """
    Returns True if raw_text matches a recognized ISO construction vocabulary term
    or explicit ISO Class 1-6 notation.
    """
    if not raw_text:
        return False
    clean = raw_text.strip().lower()
    if clean in ISO_CONSTRUCTION_MAP:
        return True
    if re.search(r'\b(?:iso\s*(?:class)?|class)\s*([1-6])\b', clean) and "cleanroom" not in clean:
        return True
    # Check standard phrase containment from controlled dictionary
    for k in ISO_CONSTRUCTION_MAP.keys():
        if k in clean:
            return True
    return False

def suggest_construction_from_unclassified(raw_text: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Heuristic semantic mapper for unstandardised regional/colloquial broker terms
    (e.g., 'Red Iron Heavy Metal Clad', 'Siporex Aerated Autoclaved Block', 'Pre-fab Insulated Sandwich Metal Panel').
    """
    if not raw_text:
        return None, None
    clean = raw_text.strip().lower()
    if "siporex" in clean or "autoclaved" in clean or "aac" in clean:
        return ISO_CLASSES_BY_CODE["6"], "6"
    if "sandwich" in clean or "tilt" in clean or ("pre-fab" in clean and "panel" in clean):
        return ISO_CLASSES_BY_CODE["4"], "4"
    if "red iron" in clean or "metal clad" in clean or "steel" in clean:
        return ISO_CLASSES_BY_CODE["3"], "3"
    if "brick" in clean or "cmu" in clean or "block" in clean:
        return ISO_CLASSES_BY_CODE["2"], "2"
    if "timber" in clean or "wood" in clean or "frame" in clean:
        return ISO_CLASSES_BY_CODE["1"], "1"
    return None, None

def normalize_construction(raw_text: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Normalizes a standard construction description into:
    (canonical_construction_class, iso_code)
    """
    if not raw_text:
        return None, None
    clean = raw_text.strip().lower()
    
    # 1. Direct dictionary match
    if clean in ISO_CONSTRUCTION_MAP:
        return ISO_CONSTRUCTION_MAP[clean]
        
    # 2. Check for ISO code patterns like "ISO 6", "Class 6", etc. (excluding cleanroom class)
    iso_pattern = re.search(r'\b(?:iso\s*(?:class)?|class)\s*([1-6])\b(?!\s*cleanroom)', clean)
    if iso_pattern:
        code = iso_pattern.group(1)
        return ISO_CLASSES_BY_CODE.get(code), code

    # 3. Longest matching standard keyword scan
    sorted_keys = sorted(ISO_CONSTRUCTION_MAP.keys(), key=len, reverse=True)
    for k in sorted_keys:
        if k in clean:
            return ISO_CONSTRUCTION_MAP[k]

    # 4. Return unmapped raw value if unclassified in controlled vocabulary
    return raw_text.strip(), None

def normalize_occupancy(raw_text: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Normalizes raw occupancy text into (canonical_rms_occupancy, raw_occupancy)
    """
    if not raw_text:
        return None, None
    clean = raw_text.strip().lower()

    for keyword, rms_cat in RMS_OCCUPANCY_KEYWORDS:
        if keyword in clean:
            return rms_cat, raw_text.strip()

    return raw_text.strip(), raw_text.strip()

def normalize_state(raw_text: Optional[str]) -> Optional[str]:
    """
    Normalizes a state string to its 2-letter uppercase USPS code.
    """
    if not raw_text:
        return None
    clean = raw_text.strip().lower()
    return US_STATES.get(clean, raw_text.strip().upper())

def is_valid_state_raw(raw_text: Optional[str]) -> bool:
    """
    Checks if raw state input is a recognized USPS state abbreviation or exact full state name.
    """
    if not raw_text:
        return False
    clean = raw_text.strip().lower()
    return clean in US_STATES

def suggest_state_correction(raw_text: Optional[str]) -> Optional[str]:
    """
    Suggests a canonical 2-letter USPS code for misspelled state strings (e.g. 'New Yrok' -> 'NY').
    """
    if not raw_text:
        return None
    clean = raw_text.strip().lower()
    if clean in US_STATES:
        return US_STATES[clean]
    full_names = [k for k in US_STATES.keys() if len(k) > 2]
    matches = difflib.get_close_matches(clean, full_names, n=1, cutoff=0.7)
    if matches:
        return US_STATES[matches[0]]
    return None

def parse_currency(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace("$", "").replace(",", "")
    if not s or s.lower() in ("none", "null", "n/a", "-"):
        return 0.0
    try:
        multiplier = 1.0
        if s.endswith(("m", "M")):
            multiplier = 1_000_000.0
            s = s[:-1]
        elif s.endswith(("k", "K")):
            multiplier = 1_000.0
            s = s[:-1]
        return float(s) * multiplier
    except ValueError:
        return 0.0

def parse_boolean(val: Any) -> Optional[bool]:
    if val is None or str(val).strip() == "":
        return None
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "yes", "y", "1", "t", "active", "installed"):
        return True
    if s in ("false", "no", "n", "0", "f", "none"):
        return False
    return None

def parse_int(val: Any) -> Optional[int]:
    if val is None or str(val).strip() == "":
        return None
    try:
        f = float(str(val).replace(",", "").strip())
        return int(f)
    except (ValueError, TypeError):
        return None

def parse_float(val: Any) -> Optional[float]:
    if val is None or str(val).strip() == "":
        return None
    try:
        return float(str(val).replace(",", "").strip())
    except (ValueError, TypeError):
        return None
