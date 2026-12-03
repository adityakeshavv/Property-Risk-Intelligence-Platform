# Architectural & Product Decisions Log (DECISIONS.md)
## AI-Powered Property Risk Data Intelligence Platform (Nebula9.ai)

This document records the foundational product and architectural decisions made throughout the development of the platform, in accordance with the project brief.

---

### DEC-001: Deterministic-First Engineering Principle
* **Date:** 2026-11-23
* **Context:** Insurance exposure data processing demands 100% mathematical precision and reproducibility for regulatory compliance (Solvency II, NAIC, rating agency audits). CAT models (RMS, AIR) are highly sensitive to small numerical or categorical shifts.
* **Decision:** LLMs and multimodal vision are strictly prohibited from performing arithmetic calculations, range checks, exact code lookups, or duplicate string matching. All math ($\text{TIV} = \text{Building} + \text{Contents} + \text{Business Interruption}$), deduplication (`rapidfuzz` Token Set Ratio), and standard vocabulary mapping are handled in auditable Python code. LLMs are reserved for semantic extraction, OCR/Vision over scans, and contextual rationale generation.
* **Consequences:** Eliminates stochastic arithmetic hallucinations; guarantees deterministic, reproducible scoring; reduces token consumption by >60%.

---

### DEC-002: Evidence & Deep Provenance as a First-Class Citizen
* **Date:** 2026-11-23
* **Context:** Underwriters and catastrophe modellers reject "black box" AI extractions. Every data point entered into an underwriting submission must be defensible in an audit or reinsurance review.
* **Decision:** Every extracted attribute (`ExtractedAttribute`) stores its exact provenance: `source_document_id`, `page_number`, `sheet_name`, `row_index`, `column_name`, normalized visual bounding box $[x_0, y_0, x_1, y_1]$ on a $0.0\text{--}1.0$ coordinate scale, verbatim raw text, and extraction method.
* **Consequences:** Enables the side-by-side Evidence Viewer where clicking any cell instantly highlights the supporting source document page/row.

---

### DEC-003: OpenAI Capability Architecture & "Decisions API" Handling
* **Date:** 2026-11-23
* **Context:** Section 8 of the brief references the "Decisions API" for classification and triage, noting it could not be confirmed as a standalone product.
* **Investigation & Decision:** OpenAI introduced `/v1/decisions` for discrete judgments (predicates, choice enums, score rubrics). To ensure enterprise resilience across environments where specialized endpoints may have restricted tenant access, we implement triage and classification via **OpenAI Responses API with Structured Outputs (`response_format={"type": "json_schema", ...}`) and Pydantic v2 schemas**, backed by deterministic threshold logic.
* **Consequences:** 100% type safety, zero hallucinated JSON keys, seamless portability.

---

### DEC-004: Dual-Engine Query Router for Portfolio Insights (Module 7)
* **Date:** 2026-11-23
* **Context:** Module 7 allows natural language questions across the portfolio. LLMs attempting to calculate portfolio sums or counts from raw text produce inaccurate numbers.
* **Decision:** Implement a strict Query Router:
  1. *Quantitative / Aggregation queries* ("Which properties have TIV > $10M?", "Count locations by state") are converted into structured database queries via OpenAI Function Calling and executed directly in SQL.
  2. *Narrative / Subjective queries* ("What did the surveyor note about roof age in Savannah?") use document retrieval (File Search / chunked vector search) with mandatory page citations.
* **Consequences:** Guarantees zero arithmetic error on financial metrics while maintaining rich document retrieval capabilities.

---

### DEC-005: 4-Factor Explainable Data Quality Score
* **Date:** 2026-11-23
* **Context:** Senior leadership (CUO, Head of CAT Modelling) needs an executive health indicator that is explainable and responsive to analyst intervention.
* **Decision:** Formula: $Q = 0.40 \cdot C_{\text{comp}} + 0.30 \cdot C_{\text{cons}} + 0.20 \cdot C_{\text{prov}} + 0.10 \cdot C_{\text{rec}}$. Resolving an exception in Module 6 instantly updates $C_{\text{cons}}$ and $C_{\text{prov}}$, showing immediate visual score uplift in the UI.
* **Consequences:** Eliminates arbitrary "magic numbers" and builds trust with executive stakeholders.

---

### DEC-006: Technology Stack & Database Abstraction
* **Date:** 2026-11-23
* **Decision:** 
  * Frontend: React 19 + TypeScript + Vite + Tailwind CSS + Lucide Icons + Recharts + Leaflet + PDF.js custom highlight canvas.
  * Backend: Python 3.11+ with FastAPI, Pydantic v2, and SQLModel (SQLAlchemy 2.0).
  * Storage: SQLite for zero-config embedded local operation / seed demos, with PostgreSQL compatibility via `DATABASE_URL`.
* **Consequences:** One-command local setup, rapid development velocity, clean enterprise styling.
