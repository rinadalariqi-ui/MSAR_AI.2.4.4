# MASAR AI | Scholarship Intelligence Platform

MASAR AI is a bilingual Streamlit prototype for exploring a scholarship catalog, reviewing eligibility evidence, comparing opportunities and organizing a student's preparation journey.

> **Trust notice:** The bundled catalog contains 20 synthetic demo records. They are not verified scholarship opportunities. The app does not submit applications, verify admission outcomes, or connect to a live scholarship provider.

## Capabilities

- Arabic and English interface with RTL/LTR-oriented styling.
- Distinctive responsive visual system: deep aubergine, violet and emerald/mint accents, refined surfaces and contemporary typography.
- Six-step academic profile wizard with profile validation; completing the final save redirects directly to the personalized scholarship matches page.
- Reliable dashboard shortcuts and scholarship-detail navigation in Arabic and English.
- Scholarship search with literal text matching and filters for country, study level, major, funding and deadline state.
- Eligibility-first rule engine with transparent passed, failed and missing checks.
- TF-IDF/cosine similarity as a secondary ranking signal only; it is not an admission probability.
- Arabic/English major aliases and safer phrase-boundary matching.
- GPA-scale checks without automatic conversion between grading systems.
- Test-specific score input limits for IELTS, TOEFL and Duolingo without cross-test conversion.
- Scholarship detail pages with source, update and verification metadata.
- Verified HTTPS-only official-link display gate; demo, unverified, HTTP and example.org links are blocked.
- Saved scholarships, comparison of up to four records, and CSV export for results and comparisons.
- Six-station student journey with working action buttons linked to the profile, discovery, comparison, scholarship details, document checklist and application-tracking controls. Profile completion and selected activities update progress automatically; unverifiable preparation tasks remain user-confirmed checkboxes.
- MASAR-branded generative assistant with natural Arabic/English multi-turn conversation, recent-message context, question-relevant catalog retrieval and Gemini-first cloud inference with optional Groq fallback or local Ollama; provider brands are not exposed in the chat UI.
- User-controlled JSON workspace backup and validated restore with payload size limits and allow-listed fields.
- Catalog validation/audit utility and a blank catalog schema template.

## Honest product boundaries

- For cloud chat, the platform owner configures `GEMINI_API_KEY` once in `.streamlit/secrets.toml` or the hosting Secrets settings; students do not need a key or local installation. Gemini is the primary cloud provider; Groq is an optional fallback. For local generative chat without a cloud API key, install Ollama and download a model as described in `docs/OLLAMA_SETUP.md`. If no model provider is available, the chat clearly reports that it is not configured instead of disguising keyword replies as AI.
- All bundled scholarship records are synthetic demo content.
- There is no login, authentication, persistent database, per-user cloud storage, or account deletion feature.
- Profile, favorites, comparison choices, assistant chat and journey progress remain in Streamlit session state and may be lost when the session resets. Export a workspace backup if you need to keep it.
- Do not enter passport numbers, government IDs, financial information, passwords or sensitive documents.
- Application tracking statuses are user-entered. MASAR does not submit applications or verify decisions.
- The SVG road is a visual overview; each station has a working Streamlit action button. Document/application detail stations include a return-to-journey action. Journey progress remains in the active Streamlit session unless exported as a workspace backup.

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`

## Run a local generative model without a cloud API key (Ollama)

Follow [`docs/OLLAMA_SETUP.md`](docs/OLLAMA_SETUP.md) to install Ollama and download `qwen2.5:3b`. The model runs locally; first-time model download requires internet and several GB of disk space.

## Configure the Gemini assistant

Follow [`docs/GEMINI_SETUP.md`](docs/GEMINI_SETUP.md). No API key is included. Gemini is the primary provider. The assistant page includes a **Test Gemini connection** button and displays safe diagnostic details if a request fails.

## Run locally on Windows

Option A — automatic launcher:

```bat
run_masar.bat
```

Option B — manual setup:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run MASAR.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).

## Run tests

```powershell
python -m pytest -q
```

Expected current result: run `python -m pytest -q` to verify all tests, including Ollama provider tests.

## Audit the scholarship catalog

```powershell
python scripts/validate_catalog.py
```

Audit another CSV:

```powershell
python scripts/validate_catalog.py path/to/catalog.csv
```

Strict mode returns a non-zero exit code when any record lacks an explicitly verified HTTPS application link:

```powershell
python scripts/validate_catalog.py path/to/catalog.csv --strict
```

Use `data/scholarship_catalog_template.csv` as the column template. Follow `docs/DATA_GOVERNANCE.md`; never set `verification_status=Verified` unless a human has checked the named official source and recorded the review date.

## Streamlit Community Cloud demo deployment

1. Push the project contents to a GitHub repository.
2. Create an app in Streamlit Community Cloud from that repository.
3. Set the main file to `MASAR.py`.
4. Confirm `requirements.txt` is in the repository root.
5. Deploy and verify the app manually after deployment.

This is a **demo deployment path only**. Streamlit Community Cloud should not be used with this release to collect sensitive student records or claim durable private per-user storage.

## Project structure

```text
MASAR_AI_Premium/
├── MASAR.py
├── ai_engine.py
├── ai_provider.py
├── data_manager.py
├── matching_engine.py
├── workspace.py
├── validation.py
├── trust.py
├── requirements.txt
├── run_masar.bat
├── README.md
├── QA_REPORT.md
├── SECURITY.md
├── docs/
│   ├── DATA_GOVERNANCE.md
│   └── GEMINI_SETUP.md
├── data/
│   ├── masar_scholarships_demo.csv
│   └── scholarship_catalog_template.csv
├── scripts/
│   └── validate_catalog.py
└── tests/
```

## Before real production use

Read `SECURITY.md` and `docs/DATA_GOVERNANCE.md`. A live multi-user service needs a real authentication provider, managed per-user database and access policies, consent/retention/deletion workflows, verified scholarship sources, operational monitoring, backups and security review. Those capabilities are not implemented in this release and must not be claimed as complete.


## Cloud AI deployment (v2.4.4)

Gemini is now the primary cloud provider. The app owner configures `GEMINI_API_KEY` once in `.streamlit/secrets.toml` or hosting Secrets. Groq remains an optional fallback. End users do not need Ollama or API keys. See [docs/GEMINI_SETUP.md](docs/GEMINI_SETUP.md) for key setup and connection testing, and [docs/CLOUD_DEPLOYMENT.md](docs/CLOUD_DEPLOYMENT.md) for GitHub + Streamlit Community Cloud deployment. Provider and hosting quotas apply; this release has not been live-tested with a real user credential.
