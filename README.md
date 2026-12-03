# Nebula9.ai — AI-Powered Property Risk Data Intelligence Platform

## Phase 2 Implementation: Deterministic Validation Engine, Duplicate Detection & Quality Scoring

This platform delivers an enterprise data intelligence system for commercial property insurance underwriting and catastrophe risk modeling.

---

### Implemented Phases

- **Phase 1 (Complete):** Multi-format Ingestion (Excel, CSV, PDF), Controlled Vocabulary Normalizers, Entity Resolution, and 100% Source Provenance (`Module 1`, `Module 2`, `Module 4 Core`).
- **Phase 2 (Complete):** Deterministic Business Validation Engine, Fuzzy Duplicate Detection, and 4-Factor Transparent Data Quality Scoring (`Module 3`).

---

### Scope of Phase 2 (`Module 3`)

1. **Deterministic Validation & Conflict Detection (`backend/app/services/validator.py`)**
   - **Arithmetic TIV Reconciliation (`arithmetic_mismatch`):** Verifies `Building + Contents + BI == Recorded Total Insured Value` across schedule submissions.
   - **Cross-Document Conflicts (`cross_document_conflict`):** Flags competing ISO construction classifications and masked operational occupancy hazards across Broker SOVs, CSV updates, and Risk Engineering Reports.
   - **Missing Critical Fields (`missing_required_field`):** Detects missing `year_built`, `square_footage`, `number_of_stories`, `sprinkler_system`, and specialized `sprinkler_type` details, cross-referencing corroborating reports for remediation suggestions.
   - **Fuzzy Duplicate Screening (`suspected_duplicate`):** Tracks near-duplicate entries sharing normalized street addresses across rows or distinct reference IDs (`LOC-001-B`, `LOC-012-DUP`, `LOC-037-ALT`).
   - **Invalid Formats & Geocoding Blockers (`invalid_format`):** Flags malformed/truncated ZIP codes, non-physical P.O. Box addresses, and misspelled USPS state strings.
   - **Unclassified Vocabulary (`unclassified_vocabulary`):** Flags colloquial/regional broker construction terms outside controlled ISO 1–6 vocabularies and recommends standard mappings.

2. **Transparent 4-Factor Data Quality Scoring Engine (`backend/app/services/scoring.py`)**
   - Implements the deterministic scoring formula at both portfolio and property levels:
     $$Q = 0.40 \cdot C_{\text{comp}} + 0.30 \cdot C_{\text{cons}} + 0.20 \cdot C_{\text{prov}} + 0.10 \cdot C_{\text{rec}}$$
   - Computes both current portfolio score and **projected post-resolution uplift score** previewing the gain once open exceptions are resolved (Phase 3).

3. **Phase 2 REST APIs & Enterprise UI**
   - FastAPI endpoints: `/api/portfolios/{id}/issues`, `/api/portfolios/{id}/quality-score`, `/api/portfolios/{id}/validate`, `/api/portfolios/{id}/evaluate`.
   - React UI: 4-Factor Quality Score Panel, filterable Validation & Conflict Diagnostics tab, per-property Quality Score & Validation badges in the Exposure Grid, and Active Exception callouts in the Provenance Inspector.

---

### How to Run

#### 1. Run Phase 2 Verification Suite
```powershell
python scripts/verify_phase2.py
```

#### 2. Launch the Application
```powershell
python run_phase2.py
```
Then open your browser at:
- **Application UI:** [http://localhost:8000](http://localhost:8000)
- **Interactive API Docs (Swagger):** [http://localhost:8000/docs](http://localhost:8000/docs)
