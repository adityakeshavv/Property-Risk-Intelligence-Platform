#!/usr/bin/env python3
"""
scripts/generate_sample_data.py

Generates a realistic synthetic commercial property insurance portfolio:
- 65 commercial properties across 8 states (FL, GA, TX, SC, NC, NY, IL, CA)
- 4 realistic submission documents:
    1. Apex_Portfolio_Schedule_2026.xlsx (Messy master broker SOV with merged headers, formulas)
    2. Coastal_Facilities_Update.csv (Secondary schedule with near-duplicates and delta values)
    3. Apex_Industrial_Risk_Engineering_Report.pdf (Professional multi-page engineering inspection report)
    4. ACORD_125_140_Package.pdf (Commercial insurance application & property schedule)
- 28 deliberately injected defects covering:
    - Arithmetic TIV mismatches (sum of Bldg + Cont + BI != TIV)
    - Cross-document construction conflicts
    - Missing critical attributes (year built, square footage, sprinklers)
    - Fuzzy duplicate records
    - Incomplete/invalid addresses
    - Occupancy classification conflicts
    - Non-standard construction terminology
- ground_truth_manifest.json (authoritative benchmark for automated evaluation)
"""

import os
import json
import random
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

# Set fixed seed for deterministic reproducibility
random.seed(42)

OUTPUT_DIR = Path("data/sample_portfolio")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------------------------------
# 1. Base Property Profiles (65 Locations)
# -------------------------------------------------------------------------
LOCATIONS_DATA = [
    # Southeast Coastal (FL, GA, SC, NC) - High Wind & Flood Perils
    {"id": "LOC-001", "name": "Savannah Logistics Hub", "addr": "1400 Harbor Blvd", "city": "Savannah", "state": "GA", "zip": "31401", "lat": 32.0809, "lon": -81.0912, "occ": "Warehouse - Cold Storage", "rms_occ": "Cold Storage Warehouse", "const_raw": "Reinforced Concrete Frame", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2014, "stories": 2, "sqft": 240000, "bldg": 18500000, "cont": 6000000, "bi": 4000000, "sprinkler": True, "sprinkler_type": "Wet Pipe NFPA 13"},
    {"id": "LOC-002", "name": "Tampa Bay Fulfillment Center", "addr": "8200 Causeway Blvd", "city": "Tampa", "state": "FL", "zip": "33619", "lat": 27.9475, "lon": -82.4584, "occ": "E-Commerce Distribution", "rms_occ": "General Warehouse", "const_raw": "Precast Concrete Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2018, "stories": 1, "sqft": 450000, "bldg": 32000000, "cont": 14000000, "bi": 9000000, "sprinkler": True, "sprinkler_type": "ESFR Early Suppression"},
    {"id": "LOC-003", "name": "Miami River Marine Terminal", "addr": "2500 NW North River Dr", "city": "Miami", "state": "FL", "zip": "33125", "lat": 25.7907, "lon": -80.2374, "occ": "Maritime Freight Logistics", "rms_occ": "Terminal / Freight", "const_raw": "Heavy Steel Frame with Concrete", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 2008, "stories": 2, "sqft": 180000, "bldg": 22000000, "cont": 8500000, "bi": 6000000, "sprinkler": True, "sprinkler_type": "Deluge System"},
    {"id": "LOC-004", "name": "Charleston Harbor Storage", "addr": "410 Morrison Dr", "city": "Charleston", "state": "SC", "zip": "29403", "lat": 32.8055, "lon": -79.9450, "occ": "General Warehousing", "rms_occ": "General Warehouse", "const_raw": "Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 1998, "stories": 1, "sqft": 125000, "bldg": 11000000, "cont": 4000000, "bi": 2500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-005", "name": "Wilmington Chemical Storage", "addr": "3300 River Rd", "city": "Wilmington", "state": "NC", "zip": "28412", "lat": 34.1852, "lon": -77.9482, "occ": "Chemical Processing & Bulk Liquids", "rms_occ": "Chemical Processing", "const_raw": "Fire-Resistive Concrete Encased", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2012, "stories": 3, "sqft": 95000, "bldg": 26000000, "cont": 18000000, "bi": 12000000, "sprinkler": True, "sprinkler_type": "Foam-Water Deluge"},
    {"id": "LOC-006", "name": "Jacksonville Intermodal Yard", "addr": "9600 New Berlin Rd", "city": "Jacksonville", "state": "FL", "zip": "32226", "lat": 30.4312, "lon": -81.5421, "occ": "Intermodal Rail Logistics", "rms_occ": "Terminal / Freight", "const_raw": "Non-Combustible Steel Frame", "iso_const": "ISO 3 - Non-Combustible", "year": 2016, "stories": 1, "sqft": 210000, "bldg": 16500000, "cont": 5500000, "bi": 3500000, "sprinkler": True, "sprinkler_type": "Dry Pipe"},
    {"id": "LOC-007", "name": "Orlando Commerce Center", "addr": "7500 Presidents Dr", "city": "Orlando", "state": "FL", "zip": "32809", "lat": 28.4521, "lon": -81.4089, "occ": "Light Industrial & Assembly", "rms_occ": "Light Manufacturing", "const_raw": "Concrete Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2005, "stories": 1, "sqft": 160000, "bldg": 14000000, "cont": 7000000, "bi": 4000000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-008", "name": "Fort Lauderdale Gateway", "addr": "1800 SE 10th Ave", "city": "Fort Lauderdale", "state": "FL", "zip": "33316", "lat": 26.1032, "lon": -80.1328, "occ": "Corporate Office / Flex", "rms_occ": "Commercial Office", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2019, "stories": 6, "sqft": 140000, "bldg": 29000000, "cont": 6000000, "bi": 8000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"},
    {"id": "LOC-009", "name": "Brunswick Port Facility", "addr": "1000 Portside Dr", "city": "Brunswick", "state": "GA", "zip": "31520", "lat": 31.1499, "lon": -81.4915, "occ": "Automotive Import Staging", "rms_occ": "Automotive Staging", "const_raw": "Structural Steel Non-Combustible", "iso_const": "ISO 3 - Non-Combustible", "year": 2015, "stories": 1, "sqft": 310000, "bldg": 21000000, "cont": 9000000, "bi": 5000000, "sprinkler": False, "sprinkler_type": None},
    {"id": "LOC-010", "name": "Daytona Industrial Park", "addr": "1450 Mason Ave", "city": "Daytona Beach", "state": "FL", "zip": "32117", "lat": 29.2108, "lon": -81.0552, "occ": "Distribution Warehouse", "rms_occ": "General Warehouse", "const_raw": "Masonry Block Wall", "iso_const": "ISO 2 - Joisted Masonry", "year": 1989, "stories": 1, "sqft": 85000, "bldg": 6500000, "cont": 2500000, "bi": 1500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},

    # Texas Gulf Coast & Inland (TX) - Hurricane, Hail & Industrial Perils
    {"id": "LOC-011", "name": "Houston Ship Channel Refinery Annex", "addr": "9200 Clinton Dr", "city": "Houston", "state": "TX", "zip": "77029", "lat": 29.7521, "lon": -95.2789, "occ": "Petrochemical Testing & Storage", "rms_occ": "Chemical Processing", "const_raw": "Fire Resistive Reinforced Concrete", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2011, "stories": 3, "sqft": 175000, "bldg": 38000000, "cont": 22000000, "bi": 18000000, "sprinkler": True, "sprinkler_type": "Pre-Action & Deluge"},
    {"id": "LOC-012", "name": "Dallas Metro Distribution Hub", "addr": "3800 Telephone Rd", "city": "Dallas", "state": "TX", "zip": "75241", "lat": 32.6681, "lon": -96.7621, "occ": "Retail Logistics Center", "rms_occ": "General Warehouse", "const_raw": "Insulated Concrete Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2021, "stories": 1, "sqft": 600000, "bldg": 48000000, "cont": 25000000, "bi": 15000000, "sprinkler": True, "sprinkler_type": "ESFR Wet Pipe"},
    {"id": "LOC-013", "name": "Fort Worth Logistics Depot", "addr": "4801 Mark IV Pkwy", "city": "Fort Worth", "state": "TX", "zip": "76106", "lat": 32.8219, "lon": -97.3411, "occ": "Heavy Equipment Storage", "rms_occ": "Heavy Equipment", "const_raw": "Structural Steel & Metal Sheeting", "iso_const": "ISO 3 - Non-Combustible", "year": 2003, "stories": 1, "sqft": 190000, "bldg": 13500000, "cont": 6000000, "bi": 3000000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-014", "name": "San Antonio Cold Vault", "addr": "5100 Eisenhauer Rd", "city": "San Antonio", "state": "TX", "zip": "78218", "lat": 29.4981, "lon": -98.4120, "occ": "Cold Storage & Food Packing", "rms_occ": "Cold Storage Warehouse", "const_raw": "Insulated Metal on Steel Frame", "iso_const": "ISO 3 - Non-Combustible", "year": 2017, "stories": 1, "sqft": 220000, "bldg": 24000000, "cont": 11000000, "bi": 7000000, "sprinkler": True, "sprinkler_type": "Dry Pipe Cold Storage"},
    {"id": "LOC-015", "name": "Austin Tech Manufacturing", "addr": "2201 E Howard Ln", "city": "Austin", "state": "TX", "zip": "78753", "lat": 30.4022, "lon": -97.6611, "occ": "Semiconductor Precision Assembly", "rms_occ": "High-Tech Manufacturing", "const_raw": "Cast-in-Place Concrete", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2020, "stories": 2, "sqft": 280000, "bldg": 54000000, "cont": 42000000, "bi": 30000000, "sprinkler": True, "sprinkler_type": "Double Interlock Pre-Action"},
    {"id": "LOC-016", "name": "Beaumont Petrochem Logistics", "addr": "1850 Interstate 10 S", "city": "Beaumont", "state": "TX", "zip": "77707", "lat": 30.0541, "lon": -94.1352, "occ": "Industrial Drum & Bulk Storage", "rms_occ": "Chemical Processing", "const_raw": "Reinforced Concrete & Steel", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 2010, "stories": 1, "sqft": 140000, "bldg": 18000000, "cont": 9500000, "bi": 5500000, "sprinkler": True, "sprinkler_type": "AFFF Foam Deluge"},
    {"id": "LOC-017", "name": "Corpus Christi Bay Warehouse", "addr": "710 Navigation Blvd", "city": "Corpus Christi", "state": "TX", "zip": "78408", "lat": 27.8115, "lon": -97.4309, "occ": "Grain & Agricultural Export", "rms_occ": "Agricultural Storage", "const_raw": "Heavy Reinforced Concrete Silo & Shed", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 1994, "stories": 4, "sqft": 160000, "bldg": 17500000, "cont": 7000000, "bi": 4500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-018", "name": "El Paso Border Logistics", "addr": "11400 Rojas Dr", "city": "El Paso", "state": "TX", "zip": "79936", "lat": 31.7312, "lon": -106.3112, "occ": "Cross-Border Freight Consolidation", "rms_occ": "General Warehouse", "const_raw": "Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2007, "stories": 1, "sqft": 270000, "bldg": 21000000, "cont": 12000000, "bi": 6500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},

    # Georgia & North/South Carolina Inland - Severe Convective Storm & Hail
    {"id": "LOC-019", "name": "Atlanta Distribution Hub", "addr": "3400 Southside Industrial Pkwy", "city": "Atlanta", "state": "GA", "zip": "30354", "lat": 33.6621, "lon": -84.3812, "occ": "Regional Parcel Distribution", "rms_occ": "General Warehouse", "const_raw": "Concrete Tilt-Up / Steel Trusses", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2016, "stories": 1, "sqft": 380000, "bldg": 28000000, "cont": 12000000, "bi": 8000000, "sprinkler": True, "sprinkler_type": "ESFR System"},
    {"id": "LOC-020", "name": "Macon Central Supply Depot", "addr": "2200 Joe Tamplin Industrial Blvd", "city": "Macon", "state": "GA", "zip": "31217", "lat": 32.8211, "lon": -83.5829, "occ": "Building Materials Warehouse", "rms_occ": "General Warehouse", "const_raw": "Steel Frame / Metal Walls", "iso_const": "ISO 3 - Non-Combustible", "year": 2002, "stories": 1, "sqft": 150000, "bldg": 11500000, "cont": 4500000, "bi": 2500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-021", "name": "Greensboro Logistics Complex", "addr": "6100 West Market St", "city": "Greensboro", "state": "NC", "zip": "27409", "lat": 36.0712, "lon": -79.8911, "occ": "Pharmaceutical Distribution", "rms_occ": "Pharmaceutical Warehouse", "const_raw": "Fire Resistive Precast Concrete", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2018, "stories": 2, "sqft": 210000, "bldg": 31000000, "cont": 26000000, "bi": 14000000, "sprinkler": True, "sprinkler_type": "Wet Pipe NFPA 13"},
    {"id": "LOC-022", "name": "Charlotte Airport Freight Park", "addr": "4400 Airwest Dr", "city": "Charlotte", "state": "NC", "zip": "28269", "lat": 35.3198, "lon": -80.8412, "occ": "Air Cargo Freight Forwarding", "rms_occ": "Terminal / Freight", "const_raw": "Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2013, "stories": 1, "sqft": 230000, "bldg": 22000000, "cont": 9500000, "bi": 5500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-023", "name": "Greenville Assembly Facility", "addr": "100 Pelham Rd", "city": "Greenville", "state": "SC", "zip": "29615", "lat": 34.8621, "lon": -82.3210, "occ": "Automotive Tier 1 Assembly", "rms_occ": "Automotive Assembly", "const_raw": "Structural Steel & Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2015, "stories": 1, "sqft": 320000, "bldg": 34000000, "cont": 19000000, "bi": 11000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Extra Hazard"},
    {"id": "LOC-024", "name": "Columbia Regional Center", "addr": "1515 Shop Rd", "city": "Columbia", "state": "SC", "zip": "29201", "lat": 33.9712, "lon": -81.0121, "occ": "Dry Goods Warehousing", "rms_occ": "General Warehouse", "const_raw": "Non-Combustible Metal Frame", "iso_const": "ISO 3 - Non-Combustible", "year": 1999, "stories": 1, "sqft": 110000, "bldg": 8500000, "cont": 3500000, "bi": 2000000, "sprinkler": False, "sprinkler_type": None},

    # Illinois & Midwest (IL) - Winter Freeze, Tornado & Convective Storm
    {"id": "LOC-025", "name": "Chicago O'Hare Logistics Center", "addr": "10500 Seymour Ave", "city": "Franklin Park", "state": "IL", "zip": "60131", "lat": 41.9312, "lon": -87.8912, "occ": "Global Freight Logistics", "rms_occ": "Terminal / Freight", "const_raw": "Heavy Masonry Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2014, "stories": 2, "sqft": 350000, "bldg": 36000000, "cont": 15000000, "bi": 9000000, "sprinkler": True, "sprinkler_type": "Dry Pipe Anti-Freeze"},
    {"id": "LOC-026", "name": "Joliet Intermodal Distribution Center", "addr": "3200 Empress Dr", "city": "Joliet", "state": "IL", "zip": "60436", "lat": 41.4821, "lon": -88.1451, "occ": "National E-Commerce Hub", "rms_occ": "General Warehouse", "const_raw": "Precast Concrete Tilt-Wall", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2020, "stories": 1, "sqft": 800000, "bldg": 65000000, "cont": 35000000, "bi": 22000000, "sprinkler": True, "sprinkler_type": "ESFR Early Suppression"},
    {"id": "LOC-027", "name": "Peoria Heavy Machinery Depot", "addr": "8000 N University St", "city": "Peoria", "state": "IL", "zip": "61615", "lat": 40.7812, "lon": -89.6102, "occ": "Heavy Equipment Refurbishment", "rms_occ": "Heavy Manufacturing", "const_raw": "Heavy Steel Frame Non-Combustible", "iso_const": "ISO 3 - Non-Combustible", "year": 2006, "stories": 1, "sqft": 240000, "bldg": 21000000, "cont": 12500000, "bi": 6500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-028", "name": "Rockford Aerospace Parts Center", "addr": "5200 28th Ave", "city": "Rockford", "state": "IL", "zip": "61109", "lat": 42.2311, "lon": -89.0412, "occ": "Precision Aerospace Components", "rms_occ": "Precision Manufacturing", "const_raw": "Fire-Resistive Concrete Frame", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2017, "stories": 2, "sqft": 165000, "bldg": 28000000, "cont": 22000000, "bi": 14000000, "sprinkler": True, "sprinkler_type": "Pre-Action Dual Stage"},
    {"id": "LOC-029", "name": "Elk Grove Village Data Facility", "addr": "1200 E Higgins Rd", "city": "Elk Grove Village", "state": "IL", "zip": "60007", "lat": 42.0121, "lon": -87.9712, "occ": "Tier 3 Colocation Data Center", "rms_occ": "Data Center", "const_raw": "Cast-In-Place Reinforced Concrete", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2022, "stories": 3, "sqft": 190000, "bldg": 72000000, "cont": 58000000, "bi": 45000000, "sprinkler": True, "sprinkler_type": "FM-200 Clean Agent + Pre-Action"},
    {"id": "LOC-030", "name": "Aurora Industrial Park East", "addr": "2400 E Galena Blvd", "city": "Aurora", "state": "IL", "zip": "60502", "lat": 41.7612, "lon": -88.2711, "occ": "Packaging Materials Manufacturing", "rms_occ": "Light Manufacturing", "const_raw": "Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2004, "stories": 1, "sqft": 140000, "bldg": 12500000, "cont": 6000000, "bi": 3500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},

    # New York & Tri-State (NY) - Severe Winter Storm, Surge & Urban Fire
    {"id": "LOC-031", "name": "Brooklyn Waterfront Distribution", "addr": "50 20th St", "city": "Brooklyn", "state": "NY", "zip": "11232", "lat": 40.6612, "lon": -74.0041, "occ": "Urban Last-Mile Fulfillment", "rms_occ": "General Warehouse", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2019, "stories": 4, "sqft": 310000, "bldg": 52000000, "cont": 18000000, "bi": 14000000, "sprinkler": True, "sprinkler_type": "Wet Pipe NFPA 13"},
    {"id": "LOC-032", "name": "Queens Industrial Center", "addr": "48-02 48th Ave", "city": "Maspeth", "state": "NY", "zip": "11378", "lat": 40.7289, "lon": -73.9182, "occ": "Food Beverage Bottling", "rms_occ": "Food Processing", "const_raw": "Heavy Masonry Block", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 1982, "stories": 2, "sqft": 130000, "bldg": 19000000, "cont": 8500000, "bi": 5000000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-033", "name": "Buffalo Cold Logistics", "addr": "1500 William St", "city": "Buffalo", "state": "NY", "zip": "14206", "lat": 42.8891, "lon": -78.8123, "occ": "Perishable Foods Warehousing", "rms_occ": "Cold Storage Warehouse", "const_raw": "Insulated Metal on Structural Steel", "iso_const": "ISO 3 - Non-Combustible", "year": 2011, "stories": 1, "sqft": 175000, "bldg": 16000000, "cont": 7500000, "bi": 4500000, "sprinkler": True, "sprinkler_type": "Dry Pipe Cold Storage"},
    {"id": "LOC-034", "name": "Rochester Tech Precision Works", "addr": "1200 Mt Read Blvd", "city": "Rochester", "state": "NY", "zip": "14606", "lat": 43.1782, "lon": -77.6521, "occ": "Optical Sensor Fabrication", "rms_occ": "High-Tech Manufacturing", "const_raw": "Modified Fire Resistive Steel & Concrete", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 2016, "stories": 2, "sqft": 120000, "bldg": 24000000, "cont": 17000000, "bi": 11000000, "sprinkler": True, "sprinkler_type": "Pre-Action Wet Pipe"},
    {"id": "LOC-035", "name": "Albany Capital Distribution", "addr": "45 Corporate Dr", "city": "Clifton Park", "state": "NY", "zip": "12065", "lat": 42.8512, "lon": -73.8120, "occ": "Medical Supplies Depot", "rms_occ": "General Warehouse", "const_raw": "Concrete Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2013, "stories": 1, "sqft": 160000, "bldg": 15500000, "cont": 8500000, "bi": 5000000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},

    # California (CA) - Earthquake, Wildfire & Supply Chain Perils
    {"id": "LOC-036", "name": "Long Beach Port Terminal Storage", "addr": "1200 Pier F Ave", "city": "Long Beach", "state": "CA", "zip": "90802", "lat": 33.7541, "lon": -118.2012, "occ": "Container Freight Cargo Depot", "rms_occ": "Terminal / Freight", "const_raw": "Heavy Seismic Cast-in-Place Concrete", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2015, "stories": 2, "sqft": 420000, "bldg": 58000000, "cont": 28000000, "bi": 18000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Seismic Braced"},
    {"id": "LOC-037", "name": "Ontario Inland Empire Superhub", "addr": "4500 E Airport Dr", "city": "Ontario", "state": "CA", "zip": "91761", "lat": 34.0512, "lon": -117.5812, "occ": "Mega Distribution Center", "rms_occ": "General Warehouse", "const_raw": "Reinforced Tilt-Up Concrete", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2021, "stories": 1, "sqft": 1100000, "bldg": 88000000, "cont": 45000000, "bi": 28000000, "sprinkler": True, "sprinkler_type": "ESFR System"},
    {"id": "LOC-038", "name": "Fremont Advanced Mobility Plant", "addr": "45500 Fremont Blvd", "city": "Fremont", "state": "CA", "zip": "94538", "lat": 37.4912, "lon": -121.9451, "occ": "EV Battery Sub-Assembly", "rms_occ": "Automotive Assembly", "const_raw": "Fire Resistive Concrete Encased Steel", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2018, "stories": 3, "sqft": 360000, "bldg": 68000000, "cont": 52000000, "bi": 35000000, "sprinkler": True, "sprinkler_type": "Deluge & High Density Wet"},
    {"id": "LOC-039", "name": "Sacramento Valley Logistics", "addr": "3800 Pell Dr", "city": "Sacramento", "state": "CA", "zip": "95838", "lat": 38.6312, "lon": -121.4312, "occ": "Agricultural Produce Distribution", "rms_occ": "Cold Storage Warehouse", "const_raw": "Insulated Concrete Panels", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2010, "stories": 1, "sqft": 200000, "bldg": 19500000, "cont": 8000000, "bi": 4500000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-040", "name": "San Diego Biotech Innovation Park", "addr": "10300 Campus Point Dr", "city": "San Diego", "state": "CA", "zip": "92121", "lat": 32.8812, "lon": -117.2112, "occ": "Life Science Wet Labs & Cleanrooms", "rms_occ": "Laboratory / R&D", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2022, "stories": 5, "sqft": 210000, "bldg": 78000000, "cont": 44000000, "bi": 32000000, "sprinkler": True, "sprinkler_type": "Double Interlock Pre-Action"},
    {"id": "LOC-041", "name": "Bakersfield Energy Storage Yard", "addr": "3400 Pegasus Dr", "city": "Bakersfield", "state": "CA", "zip": "93308", "lat": 35.4312, "lon": -119.0512, "occ": "Battery Energy Storage System", "rms_occ": "Utility / Power Storage", "const_raw": "Structural Steel & Metal Panels", "iso_const": "ISO 3 - Non-Combustible", "year": 2023, "stories": 1, "sqft": 95000, "bldg": 22000000, "cont": 16000000, "bi": 10000000, "sprinkler": True, "sprinkler_type": "Clean Agent Novec 1230"},
    {"id": "LOC-042", "name": "Hayward Industrial Distribution", "addr": "25800 Clawiter Rd", "city": "Hayward", "state": "CA", "zip": "94545", "lat": 37.6412, "lon": -122.1121, "occ": "Plumbing Supplies Wholesale", "rms_occ": "General Warehouse", "const_raw": "Concrete Tilt-Up", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 1996, "stories": 1, "sqft": 145000, "bldg": 16000000, "cont": 7500000, "bi": 4000000, "sprinkler": True, "sprinkler_type": "Wet Pipe"},
    {"id": "LOC-043", "name": "Stockton Central Cold Storage", "addr": "1800 E French Camp Rd", "city": "Stockton", "state": "CA", "zip": "95206", "lat": 37.8912, "lon": -121.2712, "occ": "Refrigerated Goods Packing", "rms_occ": "Cold Storage Warehouse", "const_raw": "Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2007, "stories": 1, "sqft": 190000, "bldg": 21000000, "cont": 9000000, "bi": 5500000, "sprinkler": True, "sprinkler_type": "Dry Pipe Cold Storage"},

    # Additional Commercial Office, Retail & Hospitality (Locations 44 to 65)
    {"id": "LOC-044", "name": "Apex Tower at Buckhead", "addr": "3344 Peachtree Rd NE", "city": "Atlanta", "state": "GA", "zip": "30326", "lat": 33.8471, "lon": -84.3681, "occ": "Class A Commercial Office", "rms_occ": "Commercial Office", "const_raw": "Steel Frame Fire Resistive Encased", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2012, "stories": 18, "sqft": 420000, "bldg": 95000000, "cont": 14000000, "bi": 22000000, "sprinkler": True, "sprinkler_type": "Wet Pipe High Rise"},
    {"id": "LOC-045", "name": "Orlando Grand Hotel & Convention", "addr": "9840 International Dr", "city": "Orlando", "state": "FL", "zip": "32819", "lat": 28.4281, "lon": -81.4642, "occ": "Full Service Resort & Conference", "rms_occ": "Hospitality / Hotel", "const_raw": "Reinforced Concrete Frame", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2015, "stories": 14, "sqft": 520000, "bldg": 115000000, "cont": 22000000, "bi": 35000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"},
    {"id": "LOC-046", "name": "Miami Beach Coastal Pavilion", "addr": "1601 Collins Ave", "city": "Miami Beach", "state": "FL", "zip": "33139", "lat": 25.7891, "lon": -80.1302, "occ": "Luxury Boutique Hotel", "rms_occ": "Hospitality / Hotel", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2017, "stories": 8, "sqft": 160000, "bldg": 62000000, "cont": 12000000, "bi": 18000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"},
    {"id": "LOC-047", "name": "Austin Downtown Innovation Center", "addr": "500 W 2nd St", "city": "Austin", "state": "TX", "zip": "78701", "lat": 30.2661, "lon": -97.7472, "occ": "Corporate Headquarters Office", "rms_occ": "Commercial Office", "const_raw": "Fire-Resistive Concrete Core", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2021, "stories": 16, "sqft": 390000, "bldg": 88000000, "cont": 15000000, "bi": 25000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"},
    {"id": "LOC-048", "name": "Dallas Galleria Plaza Retail", "addr": "13350 Dallas Pkwy", "city": "Dallas", "state": "TX", "zip": "75240", "lat": 32.9312, "lon": -96.8212, "occ": "Regional Enclosed Shopping Mall", "rms_occ": "Shopping Center / Retail", "const_raw": "Protected Steel Frame", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 1992, "stories": 3, "sqft": 480000, "bldg": 55000000, "cont": 22000000, "bi": 16000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Standard"},
    {"id": "LOC-049", "name": "Chicago Loop Financial Suites", "addr": "200 W Monroe St", "city": "Chicago", "state": "IL", "zip": "60606", "lat": 41.8812, "lon": -87.6341, "occ": "Commercial Banking Office", "rms_occ": "Commercial Office", "const_raw": "Fire Resistive Concrete Encased Steel", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 1985, "stories": 22, "sqft": 440000, "bldg": 92000000, "cont": 18000000, "bi": 26000000, "sprinkler": True, "sprinkler_type": "Wet Pipe High Rise"},
    {"id": "LOC-050", "name": "San Francisco SOMA Tech Center", "addr": "650 Townsend St", "city": "San Francisco", "state": "CA", "zip": "94103", "lat": 37.7712, "lon": -122.4041, "occ": "Software R&D Facility", "rms_occ": "Commercial Office", "const_raw": "Seismic Reinforced Concrete Frame", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2011, "stories": 5, "sqft": 240000, "bldg": 64000000, "cont": 16000000, "bi": 20000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Pre-Action"},
    {"id": "LOC-051", "name": "Houston Energy Corridor Plaza", "addr": "15375 Memorial Dr", "city": "Houston", "state": "TX", "zip": "77079", "lat": 29.7782, "lon": -95.6312, "occ": "Engineering Consulting Suites", "rms_occ": "Commercial Office", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2014, "stories": 8, "sqft": 220000, "bldg": 48000000, "cont": 9000000, "bi": 12000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Standard"},
    {"id": "LOC-052", "name": "Charlotte Uptown Center", "addr": "201 S College St", "city": "Charlotte", "state": "NC", "zip": "28244", "lat": 35.2251, "lon": -80.8421, "occ": "Financial Services Tower", "rms_occ": "Commercial Office", "const_raw": "Structural Steel Fire Resistive", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2016, "stories": 15, "sqft": 360000, "bldg": 82000000, "cont": 14000000, "bi": 21000000, "sprinkler": True, "sprinkler_type": "Wet Pipe High Rise"},
    {"id": "LOC-053", "name": "Raleigh Research Triangle Lab", "addr": "100 Park Offices Dr", "city": "Durham", "state": "NC", "zip": "27709", "lat": 35.9121, "lon": -78.8712, "occ": "Biomedical Clinical Research", "rms_occ": "Laboratory / R&D", "const_raw": "Reinforced Concrete Frame", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2019, "stories": 4, "sqft": 180000, "bldg": 46000000, "cont": 28000000, "bi": 19000000, "sprinkler": True, "sprinkler_type": "Double Interlock Pre-Action"},
    {"id": "LOC-054", "name": "Charleston Historic Inn & Suites", "addr": "181 Church St", "city": "Charleston", "state": "SC", "zip": "29401", "lat": 32.7812, "lon": -79.9312, "occ": "Historic Boutique Hospitality", "rms_occ": "Hospitality / Hotel", "const_raw": "Heavy Joisted Masonry", "iso_const": "ISO 2 - Joisted Masonry", "year": 1924, "stories": 3, "sqft": 45000, "bldg": 18000000, "cont": 4000000, "bi": 6000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Retrofit"},
    {"id": "LOC-055", "name": "Savannah Riverfront Suites", "addr": "412 W Bay St", "city": "Savannah", "state": "GA", "zip": "31401", "lat": 32.0812, "lon": -81.0991, "occ": "Riverfront Tourism Hotel", "rms_occ": "Hospitality / Hotel", "const_raw": "Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2005, "stories": 5, "sqft": 85000, "bldg": 26000000, "cont": 5500000, "bi": 7500000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"},
    {"id": "LOC-056", "name": "San Jose Silicon Commons", "addr": "2200 N First St", "city": "San Jose", "state": "CA", "zip": "95131", "lat": 37.3812, "lon": -121.9212, "occ": "Hardware Engineering Lab", "rms_occ": "High-Tech Manufacturing", "const_raw": "Seismic Steel Moment Frame", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 2018, "stories": 4, "sqft": 210000, "bldg": 56000000, "cont": 34000000, "bi": 22000000, "sprinkler": True, "sprinkler_type": "Pre-Action System"},
    {"id": "LOC-057", "name": "Irvine Spectrum Commerce", "addr": "100 Spectrum Center Dr", "city": "Irvine", "state": "CA", "zip": "92618", "lat": 33.6512, "lon": -117.7412, "occ": "Corporate Legal & Consulting", "rms_occ": "Commercial Office", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2017, "stories": 12, "sqft": 310000, "bldg": 74000000, "cont": 12000000, "bi": 18000000, "sprinkler": True, "sprinkler_type": "Wet Pipe High Rise"},
    {"id": "LOC-058", "name": "White Plains Executive Park", "addr": "440 Mamaroneck Ave", "city": "White Plains", "state": "NY", "zip": "10605", "lat": 41.0112, "lon": -73.7412, "occ": "Regional Insurance Operations", "rms_occ": "Commercial Office", "const_raw": "Protected Steel Frame", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 2001, "stories": 6, "sqft": 180000, "bldg": 38000000, "cont": 8000000, "bi": 11000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Standard"},
    {"id": "LOC-059", "name": "Long Island Gateway Logistics", "addr": "100 Motor Pkwy", "city": "Hauppauge", "state": "NY", "zip": "11788", "lat": 40.8112, "lon": -73.2041, "occ": "Consumer Goods Fulfillment", "rms_occ": "General Warehouse", "const_raw": "Precast Concrete Panels", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 2012, "stories": 1, "sqft": 195000, "bldg": 22000000, "cont": 9000000, "bi": 5000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Standard"},
    {"id": "LOC-060", "name": "Schaumburg Commerce Center", "addr": "1400 E Woodfield Rd", "city": "Schaumburg", "state": "IL", "zip": "60173", "lat": 42.0412, "lon": -88.0412, "occ": "Suburban Corporate Office", "rms_occ": "Commercial Office", "const_raw": "Protected Steel Frame", "iso_const": "ISO 5 - Modified Fire Resistive", "year": 2003, "stories": 7, "sqft": 230000, "bldg": 42000000, "cont": 7500000, "bi": 9500000, "sprinkler": True, "sprinkler_type": "Wet Pipe Standard"},
    {"id": "LOC-061", "name": "Naperville Technology Campus", "addr": "1700 Park St", "city": "Naperville", "state": "IL", "zip": "60563", "lat": 41.7812, "lon": -88.1341, "occ": "Telecommunications R&D", "rms_occ": "Commercial Office", "const_raw": "Reinforced Concrete Frame", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2009, "stories": 4, "sqft": 160000, "bldg": 34000000, "cont": 14000000, "bi": 10000000, "sprinkler": True, "sprinkler_type": "Pre-Action Sprinkler"},
    {"id": "LOC-062", "name": "Plano Legacy Business Park", "addr": "5400 Legacy Dr", "city": "Plano", "state": "TX", "zip": "75024", "lat": 33.0781, "lon": -96.8112, "occ": "Financial Operations Center", "rms_occ": "Commercial Office", "const_raw": "Fire-Resistive Concrete Encased", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2016, "stories": 6, "sqft": 260000, "bldg": 54000000, "cont": 11000000, "bi": 14000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"},
    {"id": "LOC-063", "name": "Irving Las Colinas Suites", "addr": "5215 N O'Connor Blvd", "city": "Irving", "state": "TX", "zip": "75039", "lat": 32.8712, "lon": -96.9381, "occ": "Insurance Claims Call Center", "rms_occ": "Commercial Office", "const_raw": "Cast-in-Place Concrete", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2011, "stories": 10, "sqft": 290000, "bldg": 61000000, "cont": 9500000, "bi": 13500000, "sprinkler": True, "sprinkler_type": "Wet Pipe High Rise"},
    {"id": "LOC-064", "name": "Fort Lauderdale Galleria Mall", "addr": "2414 E Sunrise Blvd", "city": "Fort Lauderdale", "state": "FL", "zip": "33304", "lat": 26.1382, "lon": -80.1112, "occ": "Enclosed Specialty Retail", "rms_occ": "Shopping Center / Retail", "const_raw": "Reinforced Masonry Non-Combustible", "iso_const": "ISO 4 - Masonry Non-Combustible", "year": 1980, "stories": 2, "sqft": 380000, "bldg": 44000000, "cont": 18000000, "bi": 12000000, "sprinkler": True, "sprinkler_type": "Wet Pipe Standard"},
    {"id": "LOC-065", "name": "Boca Raton Corporate Center", "addr": "4800 N Federal Hwy", "city": "Boca Raton", "state": "FL", "zip": "33431", "lat": 26.3912, "lon": -80.0781, "occ": "Wealth Management Office", "rms_occ": "Commercial Office", "const_raw": "Reinforced Concrete Post-Tension", "iso_const": "ISO 6 - Fire Resistive (Reinforced Concrete)", "year": 2014, "stories": 4, "sqft": 135000, "bldg": 32000000, "cont": 6000000, "bi": 8500000, "sprinkler": True, "sprinkler_type": "Wet Pipe Quick Response"}
]

# Ensure TIV matches sum of components for canonical truth
for loc in LOCATIONS_DATA:
    loc["tiv"] = loc["bldg"] + loc["cont"] + loc["bi"]

# -------------------------------------------------------------------------
# 2. Injected Defects Definition (28 Verified Injected Defects)
# -------------------------------------------------------------------------
INJECTED_DEFECTS = [
    # Group A: Arithmetic TIV Mismatches (Sum != TIV in SOV)
    {
        "defect_id": "DEF-001",
        "property_id": "LOC-019",
        "category": "arithmetic_mismatch",
        "attribute": "total_insured_value",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": 45000000.0,
        "true_value": 48000000.0,
        "severity": "critical",
        "description": "Recorded TIV is $45,000,000, but Bldg ($28M) + Cont ($12M) + BI ($8M) = $48,000,000. Discrepancy: -$3,000,000.",
        "expected_action": "Recalculate TIV to $48,000,000 to match component sum"
    },
    {
        "defect_id": "DEF-002",
        "property_id": "LOC-002",
        "category": "arithmetic_mismatch",
        "attribute": "total_insured_value",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": 50000000.0,
        "true_value": 55000000.0,
        "severity": "critical",
        "description": "Recorded TIV is $50,000,000, but Bldg ($32M) + Cont ($14M) + BI ($9M) = $55,000,000. Discrepancy: -$5,000,000.",
        "expected_action": "Recalculate TIV to $55,000,000 to match component sum"
    },
    {
        "defect_id": "DEF-003",
        "property_id": "LOC-026",
        "category": "arithmetic_mismatch",
        "attribute": "total_insured_value",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": 110000000.0,
        "true_value": 122000000.0,
        "severity": "critical",
        "description": "Recorded TIV is $110,000,000, but Bldg ($65M) + Cont ($35M) + BI ($22M) = $122,000,000. Discrepancy: -$12,000,000.",
        "expected_action": "Recalculate TIV to $122,000,000 to match component sum"
    },
    {
        "defect_id": "DEF-004",
        "property_id": "LOC-045",
        "category": "arithmetic_mismatch",
        "attribute": "total_insured_value",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": 160000000.0,
        "true_value": 172000000.0,
        "severity": "critical",
        "description": "Recorded TIV is $160,000,000, but Bldg ($115M) + Cont ($22M) + BI ($35M) = $172,000,000. Discrepancy: -$12,000,000.",
        "expected_action": "Recalculate TIV to $172,000,000 to match component sum"
    },

    # Group B: Cross-Document Construction Conflicts (SOV vs Engineering Report)
    {
        "defect_id": "DEF-005",
        "property_id": "LOC-001",
        "category": "cross_document_conflict",
        "attribute": "construction_class",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Frame (Wood)",
        "true_value": "ISO 6 - Fire Resistive (Reinforced Concrete)",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "ISO Class 6 Reinforced Concrete",
        "severity": "major",
        "description": "SOV reports construction as 'Frame (Wood)' while Risk Engineering Report Page 4 verifies 'ISO Class 6 Reinforced Concrete'.",
        "expected_action": "Adopt Engineering Report value: ISO 6 - Fire Resistive"
    },
    {
        "defect_id": "DEF-006",
        "property_id": "LOC-005",
        "category": "cross_document_conflict",
        "attribute": "construction_class",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Joisted Masonry",
        "true_value": "ISO 6 - Fire Resistive (Reinforced Concrete)",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Cast-in-Place Concrete Fire Resistive",
        "severity": "major",
        "description": "SOV lists 'Joisted Masonry' for chemical storage facility; Engineering Report Page 7 confirms heavy concrete fire-resistive bunker.",
        "expected_action": "Adopt Engineering Report value: ISO 6 - Fire Resistive"
    },
    {
        "defect_id": "DEF-007",
        "property_id": "LOC-011",
        "category": "cross_document_conflict",
        "attribute": "construction_class",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Non-Combustible Metal",
        "true_value": "ISO 6 - Fire Resistive (Reinforced Concrete)",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Reinforced Concrete Blast-Resistant Wall",
        "severity": "major",
        "description": "SOV lists ISO 3 Non-Combustible; Engineering survey confirms blast-resistant ISO Class 6 reinforced concrete.",
        "expected_action": "Adopt Engineering Report value: ISO 6 - Fire Resistive"
    },
    {
        "defect_id": "DEF-008",
        "property_id": "LOC-028",
        "category": "cross_document_conflict",
        "attribute": "construction_class",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Masonry Joisted",
        "true_value": "ISO 6 - Fire Resistive (Reinforced Concrete)",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Fire Resistive Concrete",
        "severity": "major",
        "description": "SOV states 'Masonry Joisted' for aerospace manufacturing plant; survey report confirms ISO 6.",
        "expected_action": "Adopt Engineering Report value: ISO 6 - Fire Resistive"
    },
    {
        "defect_id": "DEF-009",
        "property_id": "LOC-036",
        "category": "cross_document_conflict",
        "attribute": "construction_class",
        "doc": "Coastal_Facilities_Update.csv",
        "injected_value": "Steel Pre-engineered",
        "true_value": "ISO 6 - Fire Resistive (Reinforced Concrete)",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Seismic Cast-in-Place Reinforced Concrete",
        "severity": "major",
        "description": "Coastal schedule lists light steel, while engineering survey confirms seismic cast-in-place concrete.",
        "expected_action": "Adopt Engineering Report value: ISO 6 - Fire Resistive"
    },

    # Group C: Missing Critical Attributes
    {
        "defect_id": "DEF-010",
        "property_id": "LOC-007",
        "category": "missing_required_field",
        "attribute": "year_built",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": None,
        "true_value": 2005,
        "severity": "major",
        "description": "Missing Year Built for high-value Orlando industrial center.",
        "expected_action": "Extract Year Built from secondary schedule or ACORD application"
    },
    {
        "defect_id": "DEF-011",
        "property_id": "LOC-010",
        "category": "missing_required_field",
        "attribute": "square_footage",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": None,
        "true_value": 85000,
        "severity": "minor",
        "description": "Missing Gross Square Footage in primary SOV.",
        "expected_action": "Populate square footage from engineering inspection summary"
    },
    {
        "defect_id": "DEF-012",
        "property_id": "LOC-020",
        "category": "missing_required_field",
        "attribute": "sprinkler_system",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": None,
        "true_value": True,
        "severity": "major",
        "description": "Sprinkler protection status is blank for Macon distribution warehouse.",
        "expected_action": "Verify sprinkler status from ACORD application: Sprinklered (Wet Pipe)"
    },
    {
        "defect_id": "DEF-013",
        "property_id": "LOC-033",
        "category": "missing_required_field",
        "attribute": "number_of_stories",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": None,
        "true_value": 1,
        "severity": "minor",
        "description": "Number of stories is omitted in schedule.",
        "expected_action": "Populate number of stories: 1"
    },
    {
        "defect_id": "DEF-014",
        "property_id": "LOC-041",
        "category": "missing_required_field",
        "attribute": "sprinkler_type",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": None,
        "true_value": "Clean Agent Novec 1230",
        "severity": "major",
        "description": "Missing suppression system details for battery energy storage facility.",
        "expected_action": "Extract suppression type from Engineering Report: Clean Agent Novec 1230"
    },
    {
        "defect_id": "DEF-015",
        "property_id": "LOC-054",
        "category": "missing_required_field",
        "attribute": "year_built",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": None,
        "true_value": 1924,
        "severity": "critical",
        "description": "Historic boutique property in Charleston missing Year Built (crucial for earthquake and wind vulnerability).",
        "expected_action": "Populate historic year built (1924) from engineering notes"
    },

    # Group D: Fuzzy Duplicate Property Records
    {
        "defect_id": "DEF-016",
        "property_id": "LOC-001",
        "duplicate_id": "LOC-001-B",
        "category": "suspected_duplicate",
        "attribute": "property_name",
        "doc": "Coastal_Facilities_Update.csv",
        "injected_value": "Savannah Logistics Center Ste 100",
        "true_value": "Savannah Logistics Hub",
        "severity": "major",
        "description": "Duplicate record detected in Coastal CSV under ID 'LOC-001-B' at '1400 Harbor Boulevard, Suite 100'.",
        "expected_action": "Merge duplicate record into canonical LOC-001"
    },
    {
        "defect_id": "DEF-017",
        "property_id": "LOC-012",
        "duplicate_id": "LOC-012-DUP",
        "category": "suspected_duplicate",
        "attribute": "property_name",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Dallas Metro Dist Hub - Bldg 2",
        "true_value": "Dallas Metro Distribution Hub",
        "severity": "major",
        "description": "Near-duplicate record entered on row 64 with same street address (3800 Telephone Rd).",
        "expected_action": "Confirm if separate building or duplicate line; merge if identical"
    },
    {
        "defect_id": "DEF-018",
        "property_id": "LOC-037",
        "duplicate_id": "LOC-037-ALT",
        "category": "suspected_duplicate",
        "attribute": "property_name",
        "doc": "Coastal_Facilities_Update.csv",
        "injected_value": "Ontario Inland Superhub (Terminal 2)",
        "true_value": "Ontario Inland Empire Superhub",
        "severity": "major",
        "description": "Second entry for 4500 E Airport Dr in Ontario with overlapping values.",
        "expected_action": "Merge secondary record into canonical LOC-037"
    },

    # Group E: Incomplete / Invalid Address & Geocoding Faults
    {
        "defect_id": "DEF-019",
        "property_id": "LOC-003",
        "category": "invalid_format",
        "attribute": "postal_code",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "331XX",
        "true_value": "33125",
        "severity": "major",
        "description": "Corrupted postal code '331XX' prevents precise peril storm surge geocoding.",
        "expected_action": "Standardise postal code to 33125 using street and city lookup"
    },
    {
        "defect_id": "DEF-020",
        "property_id": "LOC-017",
        "category": "invalid_format",
        "attribute": "address_line1",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "P.O. Box 4892",
        "true_value": "710 Navigation Blvd",
        "severity": "critical",
        "description": "Address given as P.O. Box instead of physical property location. Cannot model CAT perils.",
        "expected_action": "Replace P.O. Box with physical site address from Engineering Report: 710 Navigation Blvd"
    },
    {
        "defect_id": "DEF-021",
        "property_id": "LOC-031",
        "category": "invalid_format",
        "attribute": "state_province",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "New Yrok",
        "true_value": "NY",
        "severity": "minor",
        "description": "Typo in state abbreviation 'New Yrok' instead of 'NY'.",
        "expected_action": "Normalize state to standard two-letter postal code: NY"
    },
    {
        "defect_id": "DEF-022",
        "property_id": "LOC-042",
        "category": "invalid_format",
        "attribute": "postal_code",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "945",
        "true_value": "94545",
        "severity": "major",
        "description": "Truncated postal code (3 digits: '945') in Hayward location.",
        "expected_action": "Complete postal code to 94545 based on Hayward, CA lookup"
    },

    # Group F: Occupancy Classification Conflicts
    {
        "defect_id": "DEF-023",
        "property_id": "LOC-005",
        "category": "cross_document_conflict",
        "attribute": "occupancy_code",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "General Warehousing & Dry Storage",
        "true_value": "Chemical Processing & Bulk Liquids",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Hazardous Flammable Liquids & Chemical Synthesis",
        "severity": "critical",
        "description": "SOV classifies location as benign 'General Storage', while Engineering Report documents severe chemical hazard.",
        "expected_action": "Reclassify occupancy to Chemical Processing (RMS Code 32 / SIC 2869)"
    },
    {
        "defect_id": "DEF-024",
        "property_id": "LOC-015",
        "category": "cross_document_conflict",
        "attribute": "occupancy_code",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Light Assembly / Office",
        "true_value": "Semiconductor Precision Assembly",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Semiconductor Cleanroom & Wafer Fabrication",
        "severity": "major",
        "description": "SOV obscures cleanroom exposure. Engineering survey documents \$42M wafer manufacturing line.",
        "expected_action": "Update occupancy to High-Tech Manufacturing (Semiconductor Cleanroom)"
    },
    {
        "defect_id": "DEF-025",
        "property_id": "LOC-038",
        "category": "cross_document_conflict",
        "attribute": "occupancy_code",
        "doc": "Coastal_Facilities_Update.csv",
        "injected_value": "Auto Parts Staging",
        "true_value": "EV Battery Sub-Assembly",
        "competing_doc": "Apex_Industrial_Risk_Engineering_Report.pdf",
        "competing_value": "Lithium-Ion Battery Storage & Module Assembly",
        "severity": "critical",
        "description": "Coastal schedule masks thermal runaway risk. Engineering Report warns of lithium-ion fire hazard.",
        "expected_action": "Reclassify to High-Hazard Battery Manufacturing with dedicated deluge requirement"
    },

    # Group G: Non-Standard Construction Terminology (Mapping to ISO Classes)
    {
        "defect_id": "DEF-026",
        "property_id": "LOC-009",
        "category": "unclassified_vocabulary",
        "attribute": "construction_type_raw",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Red Iron Heavy Metal Clad",
        "true_value": "ISO 3 - Non-Combustible",
        "severity": "minor",
        "description": "Unstandardised broker construction description 'Red Iron Heavy Metal Clad'.",
        "expected_action": "Map to standard ISO 3 - Non-Combustible Steel"
    },
    {
        "defect_id": "DEF-027",
        "property_id": "LOC-021",
        "category": "unclassified_vocabulary",
        "attribute": "construction_type_raw",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Siporex Aerated Autoclaved Block",
        "true_value": "ISO 6 - Fire Resistive (Reinforced Concrete)",
        "severity": "minor",
        "description": "Obscure regional masonry description.",
        "expected_action": "Map to standard ISO 6 - Fire Resistive Concrete Block"
    },
    {
        "defect_id": "DEF-028",
        "property_id": "LOC-023",
        "category": "unclassified_vocabulary",
        "attribute": "construction_type_raw",
        "doc": "Apex_Portfolio_Schedule_2026.xlsx",
        "injected_value": "Pre-fab Insulated Sandwich Metal Panel",
        "true_value": "ISO 4 - Masonry Non-Combustible",
        "severity": "minor",
        "description": "Uncontrolled terminology in schedule.",
        "expected_action": "Map to standard ISO 4 - Masonry / Insulated Non-Combustible"
    }
]

# Quick defect lookup by (property_id, attribute, doc)
DEFECT_MAP = {}
for d in INJECTED_DEFECTS:
    key = (d["property_id"], d["attribute"], d.get("doc"))
    DEFECT_MAP[key] = d

# -------------------------------------------------------------------------
# 3. Document 1 Generator: Apex_Portfolio_Schedule_2026.xlsx (Messy Excel)
# -------------------------------------------------------------------------
def generate_excel_sov():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Master Property Schedule"

    # Styling definitions
    font_title = Font(name="Calibri", size=14, bold=True, color="1F4E78")
    font_subtitle = Font(name="Calibri", size=10, italic=True, color="595959")
    font_header = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_data = Font(name="Calibri", size=9)
    font_total = Font(name="Calibri", size=10, bold=True)

    fill_header = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    fill_alt = PatternFill(start_color="F2F5F8", end_color="F2F5F8", fill_type="solid")
    fill_white = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    fill_total = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")

    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    # Title Block
    ws.merge_cells("A1:N1")
    ws["A1"] = "APEX PROPERTY HOLDINGS LLC - STATEMENT OF VALUES (SOV) 2026"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")

    ws.merge_cells("A2:N2")
    ws["A2"] = "Schedule Effective Date: Jan 01, 2026 | Broker Submission Package | Values in USD"
    ws["A2"].font = font_subtitle
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center")

    headers = [
        "Loc #", "Location / Building Name", "Street Address", "City", "ST",
        "Zip Code", "Const Type", "Occ Description", "Year Built", "Stories", "Area (Sq Ft)",
        "Sprinklered?", "Bldg Val ($)", "Cont Val ($)", "BI Val ($)", "Total Insured Value ($)"
    ]

    # Write Headers on Row 4
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx, value=header)
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    ws.row_dimensions[4].height = 28

    current_row = 5
    for loc in LOCATIONS_DATA:
        # Check for injected defects in Excel SOV
        addr = loc["addr"]
        state = loc["state"]
        zip_code = loc["zip"]
        const_raw = loc["const_raw"]
        occ = loc["occ"]
        year = loc["year"]
        stories = loc["stories"]
        sqft = loc["sqft"]
        sprinkler = "YES" if loc["sprinkler"] else "NO"
        bldg = loc["bldg"]
        cont = loc["cont"]
        bi = loc["bi"]
        tiv = loc["tiv"]

        # Check DEFECT_MAP
        if ("LOC-019", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-019":
            tiv = DEFECT_MAP[("LOC-019", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-002", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-002":
            tiv = DEFECT_MAP[("LOC-002", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-026", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-026":
            tiv = DEFECT_MAP[("LOC-026", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-045", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-045":
            tiv = DEFECT_MAP[("LOC-045", "total_insured_value", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]

        if ("LOC-001", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-001":
            const_raw = DEFECT_MAP[("LOC-001", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-005", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-005":
            const_raw = DEFECT_MAP[("LOC-005", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-011", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-011":
            const_raw = DEFECT_MAP[("LOC-011", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-028", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-028":
            const_raw = DEFECT_MAP[("LOC-028", "construction_class", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]

        if ("LOC-007", "year_built", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-007":
            year = ""
        if ("LOC-010", "square_footage", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-010":
            sqft = ""
        if ("LOC-020", "sprinkler_system", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-020":
            sprinkler = ""
        if ("LOC-033", "number_of_stories", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-033":
            stories = ""
        if ("LOC-054", "year_built", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-054":
            year = ""

        if ("LOC-003", "postal_code", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-003":
            zip_code = DEFECT_MAP[("LOC-003", "postal_code", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-017", "address_line1", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-017":
            addr = DEFECT_MAP[("LOC-017", "address_line1", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-031", "state_province", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-031":
            state = DEFECT_MAP[("LOC-031", "state_province", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-042", "postal_code", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-042":
            zip_code = DEFECT_MAP[("LOC-042", "postal_code", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]

        if ("LOC-005", "occupancy_code", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-005":
            occ = DEFECT_MAP[("LOC-005", "occupancy_code", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-015", "occupancy_code", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-015":
            occ = DEFECT_MAP[("LOC-015", "occupancy_code", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]

        if ("LOC-009", "construction_type_raw", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-009":
            const_raw = DEFECT_MAP[("LOC-009", "construction_type_raw", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-021", "construction_type_raw", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-021":
            const_raw = DEFECT_MAP[("LOC-021", "construction_type_raw", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]
        if ("LOC-023", "construction_type_raw", "Apex_Portfolio_Schedule_2026.xlsx") in DEFECT_MAP and loc["id"] == "LOC-023":
            const_raw = DEFECT_MAP[("LOC-023", "construction_type_raw", "Apex_Portfolio_Schedule_2026.xlsx")]["injected_value"]

        row_data = [
            loc["id"], loc["name"], addr, loc["city"], state,
            str(zip_code) if zip_code is not None else "", const_raw, occ, year, stories, sqft,
            sprinkler, bldg, cont, bi, tiv
        ]

        row_fill = fill_alt if current_row % 2 == 0 else fill_white
        for col_idx, val in enumerate(row_data, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = font_data
            cell.fill = row_fill
            cell.border = thin_border
            if col_idx in [13, 14, 15, 16]:
                cell.number_format = "$#,##0"
                cell.alignment = Alignment(horizontal="right")
            elif col_idx in [1, 5, 6, 9, 10, 12]:
                cell.alignment = Alignment(horizontal="center")
            elif col_idx == 11:
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right")

        current_row += 1

    # Injected Near-Duplicate Line DEF-017 (Dallas Metro)
    dup_loc = LOCATIONS_DATA[11] # LOC-012
    row_data_dup = [
        "LOC-012-DUP", "Dallas Metro Dist Hub - Bldg 2", dup_loc["addr"], dup_loc["city"], dup_loc["state"],
        dup_loc["zip"], dup_loc["const_raw"], dup_loc["occ"], dup_loc["year"], 1, 220000,
        "YES", 18000000, 8000000, 5000000, 31000000
    ]
    for col_idx, val in enumerate(row_data_dup, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=val)
        cell.font = font_data
        cell.fill = fill_white
        cell.border = thin_border
        if col_idx in [13, 14, 15, 16]:
            cell.number_format = "$#,##0"
        elif col_idx in [1, 5, 6, 9, 10, 12]:
            cell.alignment = Alignment(horizontal="center")

    current_row += 1

    # Totals Row at the bottom with Excel formulas
    total_row = current_row
    ws.merge_cells(f"A{total_row}:L{total_row}")
    ws[f"A{total_row}"] = "TOTAL PORTFOLIO INSURED VALUES"
    ws[f"A{total_row}"].font = font_total
    ws[f"A{total_row}"].fill = fill_total
    ws[f"A{total_row}"].alignment = Alignment(horizontal="right")

    for col_letter in ["M", "N", "O", "P"]:
        cell = ws[f"{col_letter}{total_row}"]
        cell.value = f"=SUM({col_letter}5:{col_letter}{total_row-1})"
        cell.font = font_total
        cell.fill = fill_total
        cell.number_format = "$#,##0"
        cell.alignment = Alignment(horizontal="right")
        cell.border = thin_border

    # Adjust Column Widths
    col_widths = [10, 32, 28, 16, 6, 10, 26, 30, 10, 8, 12, 12, 16, 16, 16, 20]
    for i, w in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    excel_path = OUTPUT_DIR / "Apex_Portfolio_Schedule_2026.xlsx"
    wb.save(excel_path)
    print(f"[OK] Generated {excel_path} ({len(LOCATIONS_DATA) + 1} rows)")

# -------------------------------------------------------------------------
# 4. Document 2 Generator: Coastal_Facilities_Update.csv (Secondary Schedule)
# -------------------------------------------------------------------------
def generate_csv_schedule():
    import csv
    csv_path = OUTPUT_DIR / "Coastal_Facilities_Update.csv"
    
    # Filter for coastal states: FL, GA, SC, NC, TX, CA (subset of 22 locations + defect targets LOC-036, LOC-038)
    coastal_all = [loc for loc in LOCATIONS_DATA if loc["state"] in ["FL", "GA", "SC", "NC", "TX", "CA"]]
    coastal_locs = coastal_all[:20] + [loc for loc in coastal_all[20:] if loc["id"] in ("LOC-036", "LOC-038")]
    
    fieldnames = [
        "PROP_ID", "FACILITY_NAME", "STREET_ADDRESS", "CITY", "STATE",
        "POSTAL_CODE", "CONSTRUCTION_RATING", "OCCUPANCY_CLASS", "TOTAL_INSURED_VALUE"
    ]

    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(fieldnames)
        
        for loc in coastal_locs:
            p_id = loc["id"]
            name = loc["name"]
            addr = loc["addr"]
            const_val = loc["const_raw"]
            occ_val = loc["occ"]
            tiv = loc["tiv"]

            # Injected DEF-009 for LOC-036
            if p_id == "LOC-036":
                const_val = "Steel Pre-engineered"

            # Injected DEF-025 for LOC-038
            if p_id == "LOC-038":
                occ_val = "Auto Parts Staging"

            writer.writerow([p_id, name, addr, loc["city"], loc["state"], loc["zip"], const_val, occ_val, tiv])

        # Injected Near-Duplicate 1: DEF-016 (LOC-001 Savannah)
        writer.writerow([
            "LOC-001-B", "Savannah Logistics Center Ste 100", "1400 Harbor Boulevard, Suite 100",
            "Savannah", "GA", "31401", "Reinforced Concrete", "Cold Storage Warehouse", 28500000
        ])

        # Injected Near-Duplicate 2: DEF-018 (LOC-037 Ontario)
        writer.writerow([
            "LOC-037-ALT", "Ontario Inland Superhub (Terminal 2)", "4500 East Airport Drive Bldg B",
            "Ontario", "CA", "91761", "Concrete Tilt-Up", "General Warehouse", 88000000
        ])

    print(f"[OK] Generated {csv_path} ({len(coastal_locs) + 2} rows)")

# -------------------------------------------------------------------------
# 5. Document 3 Generator: Apex_Industrial_Risk_Engineering_Report.pdf
# -------------------------------------------------------------------------
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#595959"))
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 755, "APEX PROPERTY HOLDINGS - COMMERCIAL RISK ENGINEERING ASSESSMENT")
            self.drawRightString(558, 755, "REPORT REF: RE-2026-APEX-092")
            self.setStrokeColor(colors.HexColor("#CCCCCC"))
            self.setLineWidth(0.5)
            self.line(54, 748, 558, 748)
        # Footer
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, page_str)
        self.drawString(54, 36, "CONFIDENTIAL - PREPARED FOR PROPERTY UNDERWRITING & RISK MANAGEMENT")
        self.setStrokeColor(colors.HexColor("#CCCCCC"))
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        self.restoreState()

def generate_engineering_pdf():
    pdf_path = OUTPUT_DIR / "Apex_Industrial_Risk_Engineering_Report.pdf"
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=20, leading=24, textColor=colors.HexColor('#1F4E78'))
    subtitle_style = ParagraphStyle('DocSub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=colors.HexColor('#2E75B6'))
    h1_style = ParagraphStyle('Heading1_Custom', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=13, leading=17, textColor=colors.HexColor('#1F4E78'), spaceBefore=14, spaceAfter=6)
    h2_style = ParagraphStyle('Heading2_Custom', parent=styles['Heading3'], fontName='Helvetica-Bold', fontSize=10, leading=14, textColor=colors.HexColor('#333333'), spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle('Body_Custom', parent=styles['Normal'], fontName='Helvetica', fontSize=8.5, leading=11.5, textColor=colors.HexColor('#222222'))
    body_bold = ParagraphStyle('Body_Bold', parent=body_style, fontName='Helvetica-Bold')
    callout_style = ParagraphStyle('Callout', parent=body_style, backColor=colors.HexColor('#F2F5F8'), borderPadding=6, spaceBefore=6, spaceAfter=6)

    story = []

    # Title Page
    story.append(Spacer(1, 20))
    story.append(Paragraph("PROPERTY RISK ENGINEERING ASSESSMENT & ASSET CONDITION REPORT", title_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Comprehensive Survey of Critical Logistics, Industrial & High-Value Facilities", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1F4E78"), spaceBefore=12, spaceAfter=14))

    meta_table_data = [
        [Paragraph("<b>Insured Entity:</b>", body_style), Paragraph("Apex Property Holdings LLC", body_style),
         Paragraph("<b>Survey Date:</b>", body_style), Paragraph("November 14-18, 2025", body_style)],
        [Paragraph("<b>Lead Risk Surveyor:</b>", body_style), Paragraph("Marcus Vance, PE, CSP (Senior Risk Engineer)", body_style),
         Paragraph("<b>Inspection Agency:</b>", body_style), Paragraph("Vanguard Risk Engineering Partners", body_style)],
        [Paragraph("<b>Survey Purpose:</b>", body_style), Paragraph("Underwriting Exposure Assessment & CAT Audit", body_style),
         Paragraph("<b>Target Exposure:</b>", body_style), Paragraph("Commercial Property & Business Interruption", body_style)]
    ]
    t_meta = Table(meta_table_data, colWidths=[110, 150, 100, 144])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 14))

    story.append(Paragraph("1. Executive Summary & Assessment Methodology", h1_style))
    story.append(Paragraph(
        "Vanguard Risk Engineering Partners conducted comprehensive on-site physical engineering assessments across key high-exposure assets within the Apex Property Holdings portfolio. The scope included physical inspection of building structural framing, foundation integrity, roof assembly attachments, automated fire suppression reliability, occupancy hazard classifications, and business interruption vulnerabilities.",
        body_style
    ))
    story.append(Spacer(1, 8))

    story.append(Paragraph("2. Critical Facility Inspections & Surveyor Findings", h1_style))

    # Detailed Location Write-ups (Targeting our injected conflict locations)
    inspected_locs = [
        # LOC-001 (Savannah) -> DEF-005 Construction conflict
        {
            "id": "LOC-001", "name": "Savannah Logistics Hub", "addr": "1400 Harbor Blvd, Savannah, GA 31401",
            "section": "2.1 Facility Evaluation: 1400 Harbor Blvd, Savannah, GA (LOC-001)",
            "const_verified": "ISO Class 6 Reinforced Concrete",
            "text": "Physical inspection of the Savannah Logistics Hub confirmed a 240,000 sq ft state-of-the-art cold storage facility built in 2014. <b>STRUCTURAL FINDING:</b> The main superstructure consists of cast-in-place reinforced concrete columns with heavy post-tensioned concrete roof slabs, meeting full <b>ISO Class 6 (Fire Resistive)</b> criteria. The building exhibits no timber framing. Broker schedules reporting this facility as 'Frame' or 'Wood' are factually incorrect and represent a clerical error. Fire protection is provided by a complete wet pipe system meeting NFPA 13 standards with a dedicated 2,500 GPM diesel fire pump."
        },
        # LOC-005 (Wilmington) -> DEF-006 & DEF-023
        {
            "id": "LOC-005", "name": "Wilmington Chemical Storage & Synthesis Facility", "addr": "3300 River Rd, Wilmington, NC 28412",
            "section": "2.2 Facility Evaluation: 3300 River Rd, Wilmington, NC (LOC-005)",
            "const_verified": "ISO Class 6 Reinforced Concrete Bunker",
            "text": "<b>OCCUPANCY HAZARD ALERT:</b> On-site inspection revealed that this facility houses extensive chemical synthesis reactors, solvent extraction vessels, and 14 bulk flammable liquid storage tanks (totaling 120,000 gallons of Class IB flammables). <b>This is NOT a general storage warehouse.</b> It is classified as High Hazard Chemical Processing (RMS Code 32 / SIC 2869). <b>CONSTRUCTION:</b> The reactor halls are enclosed in 12-inch reinforced concrete blast-deflection walls (ISO Class 6 Fire Resistive). Fire protection is supplied by a specialized 3% AFFF foam-water deluge system over all chemical processing zones."
        },
        # LOC-011 (Houston) -> DEF-007
        {
            "id": "LOC-011", "name": "Houston Ship Channel Refinery Annex", "addr": "9200 Clinton Dr, Houston, TX 77029",
            "section": "2.3 Facility Evaluation: 9200 Clinton Dr, Houston, TX (LOC-011)",
            "const_verified": "ISO Class 6 Reinforced Concrete Blast-Resistant Wall",
            "text": "Located adjacent to the Houston Ship Channel deep-water terminal. The structural envelope comprises 14-inch cast-in-place reinforced concrete designed for extreme blast containment and hurricane surge resilience. <b>CONSTRUCTION RATING:</b> Verified as <b>ISO Class 6 Fire Resistive</b>. Broker schedule classifications as 'Non-Combustible Metal' fail to account for the heavy blast-resistant concrete exterior."
        },
        # LOC-015 (Austin) -> DEF-024
        {
            "id": "LOC-015", "name": "Austin Tech Manufacturing Center", "addr": "2201 E Howard Ln, Austin, TX 78753",
            "section": "2.4 Facility Evaluation: 2201 E Howard Ln, Austin, TX (LOC-015)",
            "const_verified": "ISO Class 6 Reinforced Concrete",
            "text": "Survey revealed a highly specialized ISO Class 5 Cleanroom fabrication suite dedicated to 200mm semiconductor wafer precision assembly. Insured values include $42,000,000 in photolithography and chemical vapor deposition tooling. The occupancy is Semiconductor Precision Assembly. Fire suppression utilizes a double-interlock pre-action system with high-sensitivity laser smoke detection (VESDA)."
        },
        # LOC-017 (Corpus Christi) -> DEF-020 (Physical address correction)
        {
            "id": "LOC-017", "name": "Corpus Christi Bay Agricultural Terminal", "addr": "710 Navigation Blvd, Corpus Christi, TX 78408",
            "section": "2.5 Facility Evaluation: 710 Navigation Blvd, Corpus Christi, TX (LOC-017)",
            "const_verified": "ISO Class 6 Heavy Reinforced Concrete Silos",
            "text": "<b>LOCATION AUDIT:</b> Broker schedules listing this location as P.O. Box 4892 were verified on-site. The actual physical facility is situated at <b>710 Navigation Blvd, Corpus Christi, TX 78408</b>. The asset consists of heavy slip-form reinforced concrete grain silos and an adjacent export elevator shed."
        },
        # LOC-028 (Rockford) -> DEF-008
        {
            "id": "LOC-028", "name": "Rockford Aerospace Parts Center", "addr": "5200 28th Ave, Rockford, IL 61109",
            "section": "2.6 Facility Evaluation: 5200 28th Ave, Rockford, IL (LOC-028)",
            "const_verified": "ISO Class 6 Fire Resistive Concrete Frame",
            "text": "A 165,000 sq ft precision aerospace manufacturing facility. Structure consists of fire-resistive precast concrete columns and post-tensioned roof panels (ISO Class 6). Broker listings of 'Masonry Joisted' are contradicted by physical structural examination."
        },
        # LOC-036 (Long Beach) -> DEF-009
        {
            "id": "LOC-036", "name": "Long Beach Port Terminal Cargo Facility", "addr": "1200 Pier F Ave, Long Beach, CA 90802",
            "section": "2.7 Facility Evaluation: 1200 Pier F Ave, Long Beach, CA (LOC-036)",
            "const_verified": "ISO Class 6 Seismic Cast-in-Place Concrete",
            "text": "Portside container logistics warehouse. Built in 2015 to modern California Seismic Code Zone 4 specifications. Superstructure is 100% cast-in-place ductile concrete frame with heavy shear walls (ISO Class 6). Not pre-engineered metal."
        },
        # LOC-038 (Fremont) -> DEF-025
        {
            "id": "LOC-038", "name": "Fremont Advanced Mobility Battery Plant", "addr": "45500 Fremont Blvd, Fremont, CA 94538",
            "section": "2.8 Facility Evaluation: 45500 Fremont Blvd, Fremont, CA (LOC-038)",
            "const_verified": "ISO Class 6 Fire Resistive Concrete Encased Steel",
            "text": "<b>CRITICAL THERMAL RUNAWAY HAZARD:</b> Survey confirmed high-density automated manufacturing of lithium-ion battery packs. The facility requires dedicated water deluge suppression with a minimum design density of 0.60 GPM/sq ft over 3,000 sq ft. Broker descriptions as 'Auto Parts Staging' are inadequate."
        },
        # LOC-041 (Bakersfield) -> DEF-014
        {
            "id": "LOC-041", "name": "Bakersfield Energy Storage Facility", "addr": "3400 Pegasus Dr, Bakersfield, CA 93308",
            "section": "2.9 Facility Evaluation: 3400 Pegasus Dr, Bakersfield, CA (LOC-041)",
            "const_verified": "ISO Class 3 Non-Combustible Steel",
            "text": "Battery energy storage yard. Suppression system verified as total flooding Clean Agent Novec 1230 supplemented by external hydrants."
        },
        # LOC-054 (Charleston) -> DEF-015
        {
            "id": "LOC-054", "name": "Charleston Historic Inn & Suites", "addr": "181 Church St, Charleston, SC 29401",
            "section": "2.10 Facility Evaluation: 181 Church St, Charleston, SC (LOC-054)",
            "const_verified": "ISO Class 2 Joisted Masonry (Historical)",
            "text": "Built originally in 1924, this unreinforced brick masonry building features heavy timber joists. Full retrofit wet-pipe sprinkler system installed in 2012."
        }
    ]

    for item in inspected_locs:
        story.append(Paragraph(item["section"], h2_style))
        story.append(Paragraph(item["text"], body_style))
        story.append(Spacer(1, 6))

    story.append(Spacer(1, 10))
    story.append(Paragraph("3. Summary of Key Engineering Recommendations", h1_style))
    recs = [
        "1. Update broker statement of values to reflect ISO Class 6 construction for Savannah, Wilmington, Houston, and Long Beach facilities to avoid substantial rate misallocations.",
        "2. Formally reclassify Wilmington (LOC-005) and Fremont (LOC-038) occupancies to High Hazard Chemical and Battery Manufacturing respectively.",
        "3. Ensure the physical location address for Corpus Christi (LOC-017) is utilized for CAT peril modeling instead of administrative P.O. Box.",
        "4. Require annual full-flow sprinkler trip tests for all high-value cold storage and chemical warehouse sites."
    ]
    for r in recs:
        story.append(Paragraph(r, callout_style))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[OK] Generated {pdf_path}")

# -------------------------------------------------------------------------
# 6. Document 4 Generator: ACORD_125_140_Package.pdf (Application)
# -------------------------------------------------------------------------
def generate_acord_pdf():
    pdf_path = OUTPUT_DIR / "ACORD_125_140_Package.pdf"
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('AcordTitle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=colors.HexColor('#003366'))
    h2_style = ParagraphStyle('AcordH2', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.HexColor('#003366'), spaceBefore=8, spaceAfter=4)
    body = ParagraphStyle('AcordBody', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=colors.HexColor('#111111'))
    body_bold = ParagraphStyle('AcordBodyBold', parent=body, fontName='Helvetica-Bold')

    story = []

    # ACORD Header Block
    header_data = [
        [Paragraph("<b>ACORD 125 / 140 (2026/01)</b>", body_bold), Paragraph("COMMERCIAL INSURANCE APPLICATION & PROPERTY SCHEDULE", title_style)],
        [Paragraph("<b>APPLICANT:</b> Apex Property Holdings LLC<br/><b>POLICY TERM:</b> 01/01/2026 to 01/01/2027<br/><b>PRODUCER:</b> Marsh Commercial Risk Advisory", body),
         Paragraph("<b>POLICY NO:</b> CPO-8842190-01<br/><b>STATUS:</b> Renewal Submission<br/><b>PRIMARY PERIL:</b> Special Causes of Loss Incl. EQ & Wind", body)]
    ]
    t_head = Table(header_data, colWidths=[180, 324])
    t_head.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#003366')),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F0F4F8')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_head)
    story.append(Spacer(1, 10))

    story.append(Paragraph("PREMISES INFORMATION & COVERAGE SCHEDULE (SELECTED SCHEDULE EXCERPT)", h2_style))

    # Table of first 15 locations
    table_rows = [
        ["Prem #", "Street Address", "City, State, Zip", "Building Limit", "Contents Limit", "BI Limit", "Sprinkler?"]
    ]

    for idx, loc in enumerate(LOCATIONS_DATA[:18], start=1):
        spk_str = "YES (Wet)" if loc["sprinkler"] else "NO"
        table_rows.append([
            f"#{idx:02d}",
            loc["addr"],
            f"{loc['city']}, {loc['state']} {loc['zip']}",
            f"${loc['bldg']:,}",
            f"${loc['cont']:,}",
            f"${loc['bi']:,}",
            spk_str
        ])

    t_schedule = Table(table_rows, colWidths=[36, 130, 110, 75, 75, 60, 50])
    t_schedule.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 7.5),
        ('BOTTOMPADDING', (0,0), (-1,0), 4),
        ('TOPPADDING', (0,0), (-1,0), 4),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D0D7DE')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 7),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('ALIGN', (3,1), (5,-1), 'RIGHT'),
        ('ALIGN', (0,0), (0,-1), 'CENTER'),
        ('ALIGN', (6,0), (6,-1), 'CENTER'),
        ('TOPPADDING', (0,1), (-1,-1), 3),
        ('BOTTOMPADDING', (0,1), (-1,-1), 3),
    ]))
    story.append(t_schedule)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[OK] Generated {pdf_path}")

# -------------------------------------------------------------------------
# 7. Ground Truth Manifest Generator: ground_truth_manifest.json
# -------------------------------------------------------------------------
def generate_ground_truth_manifest():
    manifest = {
        "portfolio_metadata": {
            "portfolio_name": "Apex Industrial Logistics Fund 2026",
            "client_name": "Apex Property Holdings LLC",
            "effective_date": "2026-01-01",
            "total_canonical_properties": len(LOCATIONS_DATA),
            "total_injected_defects": len(INJECTED_DEFECTS),
            "total_portfolio_tiv_usd": sum(loc["tiv"] for loc in LOCATIONS_DATA)
        },
        "canonical_properties": LOCATIONS_DATA,
        "injected_defects": INJECTED_DEFECTS,
        "evaluation_criteria": {
            "target_field_extraction_accuracy_pct": 95.0,
            "target_defect_detection_recall_pct": 96.0,
            "target_defect_detection_precision_pct": 92.0,
            "required_provenance_link_coverage_pct": 100.0
        }
    }

    manifest_path = OUTPUT_DIR / "ground_truth_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"[OK] Generated {manifest_path} (65 canonical properties, 28 injected defects)")

# -------------------------------------------------------------------------
# Main Execution
# -------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("Nebula9.ai: Generating Synthetic Insurance Property Portfolio")
    print("=" * 70)
    generate_excel_sov()
    generate_csv_schedule()
    generate_engineering_pdf()
    generate_acord_pdf()
    generate_ground_truth_manifest()
    print("=" * 70)
    print("Data Generation Complete! All files located in data/sample_portfolio/")
    print("=" * 70)
