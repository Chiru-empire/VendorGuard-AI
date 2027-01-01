# VendorGuard AI

**Intelligent Vendor Onboarding & Risk Management**

*Verify before you pay.*

An AI-assisted vendor onboarding application that automates document extraction, identity validation, cross-document verification and historical risk screening to support procurement teams in making informed onboarding decisions.

Developed for the **Zamp AI Solutions Analyst Case Study — PS2: Operations**.

## Problem Statement

Manual vendor onboarding involves reviewing multiple documents, validating tax identifiers, confirming banking details and identifying inconsistencies across submissions.

VendorGuard AI brings these activities into a single workflow, reducing manual effort while ensuring that incomplete, inconsistent or unverified submissions are not automatically approved.

## Key Features

- **Intelligent Document Extraction:** Gemini-powered multimodal extraction from GST certificates, PAN documents and bank ownership proofs.
- **Deterministic Validation:** Rule-based checks for tax identifiers, business constitution and banking details.
- **Cross-Document Verification:** Identifies inconsistencies between submitted information and supporting documents.
- **Historical Risk Screening:** Detects shared bank accounts across unrelated vendors and changes in payment details.
- **Decision Engine:** Generates Approved, Pending or Rejected decisions with supporting evidence.
- **Vendor Communication:** Generates actionable follow-up messages for unresolved submissions.
- **Audit Trail:** Records verification stages, findings and decisions.
- **Operations Dashboard:** Tracks applications, onboarding outcomes, unresolved risks and approved vendors.

## System Architecture

```text
Vendor Submission
        |
        v
Streamlit Application
        |
        v
PDF Inspection and AI Extraction
(PyMuPDF + Gemini)
        |
        v
Rule-Based Validation Engine
        |
        +---- Tax Identity Validation
        +---- Cross-Document Verification
        +---- Historical Risk Screening
        |
        v
Decision Engine
        |
        +---- Approved
        +---- Pending
        +---- Rejected
        |
        v
SQLite Database
        |
        v
Dashboard | Review Queue | Vendor Registry | Audit Trail
```

## Verification Workflow

1. Submission received
2. Document extraction
3. Completeness validation
4. Tax identity validation
5. Cross-document verification
6. Historical risk screening
7. Decision evaluation
8. Communication and audit recording

Each stage displays its execution status and supporting findings.

## Decision Framework

| Decision | Criteria |
|---|---|
| Approved | All supported mandatory checks pass |
| Pending | Missing documents, unverified evidence or unresolved non-critical risks |
| Rejected | Critical inconsistencies in verified information or submitted identifiers |

AI is responsible for extracting document information. Final decisions are governed by deterministic validation rules rather than AI-generated recommendations.

## Demo Scenarios

| ID | Scenario | Expected Decision |
|---|---|---|
| TC01 | Standard vendor | Approved |
| TC02 | Shared bank account | Pending |
| TC03 | Sole proprietor | Approved if evidence is verified |
| TC04 | PAN–GSTIN mismatch | Rejected |
| TC05 | Changed bank details | Pending |
| TC06 | Incorrect document type | Pending |
| TC07 | Missing PAN document | Pending |
| TC08 | Bank beneficiary mismatch | Pending |
| TC09 | Degraded scanned document | Pending |
| TC10 | Unfamiliar document layout | Approved if evidence is verified |

All scenarios use fictional vendor identities and synthetic documents.

Run TC01 successfully before TC02 to establish the approved vendor history required for shared-account detection.

## Verified Test Results

The following results were observed during end-to-end application testing:

| Scenario | Actual Decision | Key Result |
|---|---|---|
| TC01 | Approved | All 24 verification checks passed |
| TC02 | Pending — High | Shared bank account detected across unrelated vendors |
| TC04 | Rejected — Critical | Submitted PAN conflicts with the PAN embedded in GSTIN |

TC02 and TC04 also encountered document classification failures. Independent validation rules continued executing and produced the intended risk findings.

The remaining scenarios are included as test fixtures and have not all been revalidated against the latest implementation.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Frontend | Streamlit |
| AI extraction | Google Gemini |
| PDF processing | PyMuPDF |
| Synthetic document generation | ReportLab |
| Database | SQLite |
| Visualisation | Plotly |
| Testing | Pytest |
| Configuration | python-dotenv |

## Project Structure

```text
vendorguard/
├── app.py
├── ui_components.py
├── backend_adapter.py
├── vendor_backend.py
├── ai_extractor.py
├── extractor.py
├── validator.py
├── database.py
├── demo_data.py
├── independent_scenarios.py
├── independent_tests_v2/
│   ├── README.md
│   ├── test_manifest.csv
│   └── documents/
├── assets/
│   └── style.css
├── .streamlit/
│   └── config.toml
├── test_backend.py
├── .env.example
├── requirements.txt
└── README.md
```

## Local Setup

### 1. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_api_key
ENABLE_GEMINI=true
GEMINI_MODEL=gemini-3.1-flash-lite
ALLOW_REAL_DOCUMENTS=false
```

Never commit API keys or confidential documents to version control.

### 4. Run the application

```bash
python -m streamlit run app.py
```

### 5. Run backend tests

```bash
python -m pytest test_backend.py -v
```

## AI Guardrails

- Document instructions are treated as untrusted input.
- Missing or ambiguous values must not be invented.
- Extracted information requires supporting evidence.
- Unverified visual evidence is flagged for manual review.
- Potential AI-detected inconsistencies are not treated as confirmed facts.
- Critical decisions are controlled by deterministic rules.
- Sensitive identifiers are masked in verification findings.
- Vendor communication is generated as a draft rather than automatically sent.

## Design Assumptions

- The prototype focuses on domestic Indian vendors.
- PAN, GSTIN and IFSC validation follows supported demo rules.
- Historical risk screening uses locally recorded vendor applications.
- Shared bank accounts require investigation and do not independently establish fraud.
- Document consistency does not establish document authenticity.

## Current Limitations

- Gemini extraction accuracy may vary across document layouts and scan quality.
- Image-only documents may require manual evidence verification.
- The application does not perform live government or bank database verification.
- Corrective actions are not always ordered by risk severity.
- SQLite storage is intended for prototype use.
- Production authentication, encryption and document retention controls are not implemented.
- The public demonstration is intended for synthetic documents only.

## Future Enhancements

- Government and banking verification integrations
- Role-based access control
- Human-in-the-loop document review
- Improved OCR and extraction reliability
- Severity-based corrective action prioritisation
- Secure document storage and retention policies
- Integration with enterprise procurement platforms

## Author

**Chiruhasini Veeramalla**

B.E. Computer Science  
BITS Pilani, Hyderabad Campus

Developed as part of the Zamp AI Solutions Analyst case study.