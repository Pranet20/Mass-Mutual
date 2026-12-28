# Airline Data Pipeline Build and Analytics Platform

[![CI Pipeline](https://github.com/Pranet20/Mass-Mutual/actions/workflows/ci.yml/badge.svg)](https://github.com/Pranet20/Mass-Mutual/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.x-61dafb.svg)](https://reactjs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg)](https://www.postgresql.org)
[![Power BI](https://img.shields.io/badge/Power_BI-Dual_Asset_vw__travel-F2C811.svg)](POWERBI_STATUS.md)

An enterprise-grade multi-tier ETL, data warehousing, and business intelligence platform engineered to ingest multi-vendor corporate travel records, execute automated data cleansing, apply temporal Slowly Changing Dimension (SCD Type 2) enrichments, enforce business rules, support audited manual overrides, and expose an authoritative 37-column analytical view (`vw_travel`) to Power BI, executive React dashboards, and AI services.

---

## 📋 Comprehensive Engineering Audit Deliverables

- 📄 **Executive Audit Report**: [`COMPLETE_AUDIT_REPORT.md`](./COMPLETE_AUDIT_REPORT.md)
- 🐛 **Defect Register & Remediation**: [`DEFECT_REGISTER.md`](./DEFECT_REGISTER.md)
- 🎯 **Requirements Traceability Matrix (54 Specs)**: [`REQUIREMENTS_TRACEABILITY.md`](./REQUIREMENTS_TRACEABILITY.md)
- 💰 **KPI & Financial Reconciliation (₹0.00 Variance)**: [`KPI_RECONCILIATION.md`](./KPI_RECONCILIATION.md)
- 📖 **Governed Data Dictionary (37 Columns)**: [`DATA_DICTIONARY.md`](./DATA_DICTIONARY.md)
- 🧪 **Historical test execution report**: [`TESTING_REPORT.md`](./TESTING_REPORT.md)
- 🛡️ **Application Security Review**: [`SECURITY_REVIEW.md`](./SECURITY_REVIEW.md)
- 📊 **Power BI Dual-Asset Architecture**: [`POWERBI_STATUS.md`](./POWERBI_STATUS.md)
- 🚀 **Historical readiness scorecard**: [`PRODUCTION_READINESS.md`](./PRODUCTION_READINESS.md)
- 📝 **Changelog & Audit Fixes**: [`CHANGELOG_AUDIT_FIXES.md`](./CHANGELOG_AUDIT_FIXES.md)

---

## 🏛️ System Architecture & Data Flow

```
Vendor Travel CSVs (Q3/Q4 2026)
    ↓
1. Ingestion & Staging (SHA-256 Idempotency & Batch Auditing)
    ↓
2. Cleansing & Validation (ISO-8601 Date Parsing, FX Lineage, Deduplication)
    ↓ [Quarantines bad records to quarantined_records]
3. Master Data Enrichment (SCD Type 2 Employee Join & ISO-3166 Country Mapping)
    ↓
4. Business Rules Engine (Travelled Flag, Domestic/Cross-Border Classification, Routing)
    ↓
5. Governed Overrides Layer (Analyst Overrides with Immutable Audit Trail)
    ↓
6. Fact Storage (fact_travel_tickets)
    ↓
7. Governed Single Source of Truth View (vw_travel - 37 Columns)
    ├── PostgreSQL (localhost:5433)
    ├── Microsoft Power BI Desktop (DirectQuery & Import)
    ├── FastAPI REST & Analytics Services (localhost:8000)
    └── React Executive UI (localhost:3000)
```

For complete technical documentation:
- Architecture & ER Diagrams: [`ARCHITECTURE.md`](./ARCHITECTURE.md)
- Schema & Data Dictionary: [`DATA_DICTIONARY.md`](./DATA_DICTIONARY.md)
- Derivation Logic & Thresholds: [`BUSINESS_RULES.md`](./BUSINESS_RULES.md)
- Lineage & Traceability: [`DATA_LINEAGE.md`](./DATA_LINEAGE.md)
- Security & RBAC Protocols: [`SECURITY.md`](./SECURITY.md)
- Power BI 5-Page PBIR Specification: [`POWERBI_SETUP.md`](./POWERBI_SETUP.md)
- Requirement Traceability Matrix: [`REQUIREMENT_TRACEABILITY.md`](./REQUIREMENT_TRACEABILITY.md)
- Automated Test Inventory: [`TEST_CASES.md`](./TEST_CASES.md)

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.10+ (Tested up to Python 3.14)
- Node.js 18+ and npm
- PostgreSQL 16 (or SQLite fallback)
- Microsoft Power BI Desktop (for `.pbix` reports)

### 1. Clone the Repository
```bash
git clone https://github.com/Pranet20/Corporate-Travel-Analytics.git
cd Corporate-Travel-Analytics
```

### 2. Configure Environment Variables
```bash
cp .env.example .env
```
Export settings into the backend process. Compose reads its own `.env` file.
Use a disposable local database for the demo commands below. The seed script
replaces demo data. Never point it at a shared database.

#### Production startup

- Set `ENV=production` and configure `DATABASE_URL`, `ALLOWED_ORIGINS` and a
  private `JWT_SECRET_KEY` shared by all replicas. Generate it once with
  `python -c "import secrets; print(secrets.token_hex(32))"`. Rotate the old
  published key and refresh existing sessions and signed feed URLs.
- Compose also requires `POSTGRES_PASSWORD`. Match existing database credentials
  and URL-encode special characters in connection URLs. The Bash GCP script
  requires `DB_PASS` and `JWT_SECRET`. PowerShell requires `DbPass` and `JwtSecret`.
- Startup initializes schema and missing views but preserves an existing
  `vw_travel`. Apply reviewed migrations separately. Check `/ready` for table
  and view access. Empty tables are valid. Provision real accounts and import
  authorized data separately. Production never creates demo users or invoices.
- Local development without a configured signing key uses a temporary key.
  Restarting invalidates sessions. Only an empty local demo database is
  automatically populated. Both `ENV` and `ENVIRONMENT` must be local if set.

### 3. Backend Setup & Single-Command Verification
```bash
# Install Python dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Seed sample data & run initial pipeline
python backend/seed_data.py
python backend/pipeline/validation.py

# Run master 20-point production readiness verification
python scripts/verify_production_readiness.py

# Start FastAPI server
python backend/main.py
```
*Backend API runs at: `http://localhost:8000` (Swagger docs at `http://localhost:8000/docs`)*

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run build   # Or 'npm run dev' for development server
```
*Frontend application runs at: `http://localhost:3000`*

### 5. Running with Docker Compose
```bash
docker-compose up --build -d
```

---

## 🧪 Automated Verification Suite

Run all automated unit, integration, and security tests:

```bash
pytest
```
```bash
(cd frontend && npm ci && node --test tests/*.test.js && npm run build)
```

Run the master 20-point production verification checklist:
```bash
python scripts/verify_production_readiness.py
```
See the CI workflow for the current revision. Historical test reports describe their original snapshots.

---

## 📊 Power BI & Governed BI Reporting

The Power BI Desktop report runs separately. Browser embedding still needs acceptance in a configured Microsoft tenant. The React dashboard is a fallback that can combine warehouse metrics with sample values. It does not demonstrate a live Power BI connection.

The client requests a fresh embed token before expiry. The report must emit a rendered event before the dashboard reports success. If the SDK fails or the token expires, use **Retry Power BI**. See [operational checks](docs/REPORT_OPERATIONS.md) for validation steps.

The governed view **`vw_travel`** exposes 37 standardized attributes:

- **Star Schema Data Model**: Detailed in [`powerbi/DataModel.md`](./powerbi/DataModel.md)
- **Production DAX Measures**: Ready in [`powerbi/Measures.dax`](./powerbi/Measures.dax)
- **Power Query M Transformation Script**: Located in [`powerbi/PowerQuery.m`](./powerbi/PowerQuery.m)
- **Setup & DirectQuery Guide**: Located in [`powerbi/PowerBI_Setup_Guide.md`](./powerbi/PowerBI_Setup_Guide.md)
- **Power BI Template / Report**: [`powerbi/Corporate_Travel_Analytics.pbix`](./powerbi/Corporate_Travel_Analytics.pbix)

### Core Required Power BI Visuals (Embedded in `.pbix`):
1. **Trips by Month** (`chartTripsByMonth` on Page 1): Distinct trips grouped chronologically by departure month.
2. **Trips by Business Group** (`chartTripsByBusinessGroup` on Page 3): Distinct trips by corporate division (`business_group`).
3. **Trips by Travel Summary** (`chartTripsByTravelSummary` on Page 2): Route volume distribution by travel summary.
4. **Interactive Slicers**: Business Group, Business Unit, Trip Classification, Travel Summary, and Cabin Class.
5. **Top KPI Cards**: Total Distinct Trips, Total Gross Spend (INR), Total Ticket Legs, Average Ticket Cost.

---

## 🔒 Security & Governance

- **Password Hashing**: PBKDF2-HMAC-SHA256 with 100,000 iterations and per-user 16-byte random salts.
- **Stateless Authentication**: HS256 JWT tokens with strict signature validation and no silent fallbacks.
- **Granular RBAC**: Role-based access control for `admin`, `manager`, and `employee` personas.
- **Audit Lineage**: Complete SHA-256 batch tracing, error quarantine isolation, and immutable manual override logs.
- **C-Suite Briefing**: Live 5-page printable PDF report generation formatted in Indian Standard Time (IST).

---

## 📁 Repository Structure

```
├── .github/
│   └── workflows/
│       ├── ci.yml                    # Automated linting & pytest workflow
│       └── cd.yml                    # Container build & deployment workflow
├── backend/
│   ├── database/
│   │   └── models.py                 # SQLAlchemy models & vw_travel view definition
│   ├── pipeline/
│   │   ├── ingestion.py              # SHA-256 ingestion & batch auditing
│   │   ├── cleansing.py              # ISO dates, deduplication & FX lineage
│   │   ├── enrichment.py             # SCD Type 2 employee & geo enrichment
│   │   ├── business_rules.py         # Business rule derivations & overrides
│   │   └── validation.py             # End-to-end pipeline orchestrator
│   ├── services/
│   │   ├── auth.py                   # PBKDF2 hashing, JWT & RBAC dependencies
│   │   ├── export.py                 # 5-page C-Suite report generator (IST)
│   │   ├── ai_assistant.py           # Role-aware AI assistant & grievances
│   │   ├── forecasting.py            # Predictive spend analytics
│   │   └── data_dictionary.py        # 36-column metadata registry
│   ├── tests/
│   │   ├── test_pipeline.py          # 27 end-to-end pipeline test cases
│   │   └── test_system.py            # 7 system & model verification tests
│   └── main.py                       # FastAPI application & router endpoints
├── frontend/
│   ├── src/
│   │   ├── pages/                    # Dashboard, PowerBI, Reports, Overrides, etc.
│   │   └── context/                  # AuthContext with token persistence
│   └── package.json                  # React + Vite dependencies
├── powerbi/
│   ├── Corporate_Travel_Analytics.pbix # Power BI report file
│   ├── DataModel.md                  # 36-column data dictionary & Star Schema
│   ├── Measures.dax                  # 14 production DAX measures
│   ├── PowerQuery.m                  # Power Query M transformation scripts
│   ├── Report_Design.md              # 5-page Power BI visual specifications
│   └── PowerBI_Setup_Guide.md        # DirectQuery & Import connection guide
├── Dockerfile                        # Multi-stage production container
├── docker-compose.yml                # Backend + PostgreSQL 16 stack
├── ARCHITECTURE.md                   # System architecture & Mermaid diagrams
├── REQUIREMENT_TRACEABILITY.md       # 46-point RTM mapping
├── TEST_CASES.md                     # 41-point test suite documentation
├── requirements.txt                  # Python dependencies
└── README.md                         # Project documentation
```

---

## 📜 License
Licensed under the Apache 2.0 License.

### Scaling and recovery

The default single-server setup still works without Redis. The optional
[operations guide](ops/README.md) covers two replicas with PostgreSQL, Redis,
HAProxy, Prometheus and Grafana. It includes the read workload, manual rollout,
readiness checks and rollback procedure. Pull requests do not deploy services.
