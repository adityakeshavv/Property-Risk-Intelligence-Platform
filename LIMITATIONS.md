# Known Limitations & Scope Boundaries (LIMITATIONS.md)
## AI-Powered Property Risk Data Intelligence Platform (Nebula9.ai)

This document transparently details the current operational boundaries, intentional architectural constraints, and roadmap considerations for the platform.

---

### 1. Document Format & Parsing Boundaries
* **Supported Formats:** Microsoft Excel (`.xlsx`), Comma-Separated Values (`.csv`), and Portable Document Format (`.pdf`). Legacy binary Excel (`.xls`) and legacy Word documents (`.doc`) are not supported in the MVP; files must be saved in modern standard formats.
* **Scanned PDF Layouts:** High-resolution scans (>= 200 DPI) are accurately processed via multimodal vision. Heavily distorted, handwritten, or severely degraded documents may exhibit lower extraction confidence and are flagged automatically for Human-in-the-Loop review.
* **Complex Multi-Tier Formulas:** In Excel SOV spreadsheets, formulas referencing external closed workbooks cannot be evaluated dynamically; the platform reads pre-calculated cached cell values.

---

### 2. Entity Resolution & Geographic Scope
* **Geographic Jurisdiction:** The MVP’s address standardisation, postal code validation, and state classification libraries are optimized for U.S. commercial properties (50 states and territories). International locations are ingested, but coordinate and postal validation fallback to generic formats.
* **Entity Deduplication Threshold:** Fuzzy matching on property addresses uses a composite Levenshtein and Token Set Ratio with a default confidence threshold of 88%. Records with borderline match scores (75%–87%) are routed to the Exception Management queue for human confirmation rather than auto-merged.

---

### 3. CAT Model Export Profiles
* **Downstream Target Formats:** Export profiles are tuned to Moody's RMS CEDE exposure import schema and standard multi-tab Excel audit workbooks. Proprietary custom XML schemas for bespoke carrier legacy policy administration systems (PAS) require additional mapping configurations.

---

### 4. Authentication & Multi-Tenancy Scope
* **Role-Based Views:** In the MVP build, user roles (Operations Analyst, Underwriter, Executive) are switchable via an interactive profile selector in the application header to facilitate seamless demonstration of role-tailored views. Enterprise SAML/OAuth2 and SSO integrations are designed for production deployment phases.

---

### 5. Deterministic Arithmetic Primacy
* **Strict Balance Checks:** The platform strictly enforces $\text{TIV} = \text{Building Value} + \text{Contents Value} + \text{Business Interruption Value}$. If a submission provides only TIV without component breakdown, the platform flags a non-blocking informational exception to alert the catastrophe modeller.
