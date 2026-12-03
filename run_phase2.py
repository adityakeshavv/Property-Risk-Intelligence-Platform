#!/usr/bin/env python3
"""
run_phase2.py

One-command launcher for Nebula9.ai Property Risk Intelligence Platform (Phase 2):
Runs the FastAPI backend with Validation Rules Engine & 4-Factor Quality Scoring
and serves the production React frontend on http://localhost:8000.
"""

import sys
import uvicorn
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

if __name__ == "__main__":
    print("=" * 80)
    print("Starting Nebula9.ai Property Risk Data Intelligence Platform (Phase 2)")
    print("=" * 80)
    print("Backend API & Interactive UI running at: http://localhost:8000")
    print("Swagger API documentation available at:   http://localhost:8000/docs")
    print("=" * 80)
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=False)
