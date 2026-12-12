# 🏥 MedVitals AI - Smart Healthcare Chatbot & Assistant

[![Python Version](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-Flask_3.0%2B-green.svg)](https://flask.palletsprojects.com/)
[![Database](https://img.shields.io/badge/Database-SQLite_3-orange.svg)](https://www.sqlite.org/)
[![Deployment](https://img.shields.io/badge/Deployment-Render-purple.svg)](https://render.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> 🌐 **Live Demo URL:** [https://healthcare-chatbot-1-ynxb.onrender.com](https://healthcare-chatbot-1-ynxb.onrender.com)

MedVitals AI is a responsive healthcare chatbot with symptom-overlap search, structured chat responses, disease-detail views, health trend tracking, and medication reminders. The application loads **709 normalized catalog records (702 distinct names)** derived from 727 source records. Catalog content has not been independently medically verified; symptom-overlap scores are not diagnostic probabilities.

---

## ✨ Key Features

### 🧠 1. Better Medical Knowledge Search & Interactive Disease Modals
- **Disease detail catalog**: Where source data exists, profiles can include these information areas. Missing fields remain empty instead of being generated:
  1. 🩺 **Symptoms:** Complete list of associated medical symptoms
  2. 🧬 **Causes:** Underlying biological, pathogen, genetic, or environmental etiologies
  3. ⚠️ **Risk Factors:** Predisposing factors (age, family history, lifestyle, immune status)
  4. 🛡️ **Prevention & Precautions:** Precautionary guidelines & preventive measures
  5. 💊 **General Treatment Information:** Medications & recommended care protocols
  6. 👨‍⚕️ **When to Seek Medical Care:** Clinical thresholds for consulting a physician or specialist
- **Dedicated Medical Knowledge Base Tab**: Interactive search box and category filtering (Respiratory, Cardiovascular, Bacterial, Viral, Endocrine, Neurological, Gastrointestinal, Dermatological, Autoimmune, Nephrology, Rheumatology, Hematology, Ophthalmological, Oncological, Orthopedic).
- **1-Click Interactive Disease Details Modal**: Clicking a condition opens its available source fields and an unverified-content notice. Supports closing via `×` button, "Close" button, backdrop click, or the `ESC` key.

### 📊 2. Health Trend Tracking & Reassuring Clinical Assessment
- **Vital Metric Logging**: Record key health metrics over time:
  - 🌡️ **Body Temperature** (°F / °C with automatic unit conversion)
  - ⚖️ **Body Weight** (kg / lbs)
  - 🩸 **Blood Pressure** (Systolic & Diastolic in mmHg)
  - 🍬 **Blood Glucose** (mg/dL)
- **Reassuring Overall Condition Assessment Banner**: Automatically evaluates all recorded vitals and displays an overall health verdict banner:
  > 🟢 **Your Vitals Look Great! Condition is Normal & Good 👍**
  > *All your recorded health vitals are in healthy, safe, and optimal target ranges. There is no cause for concern!*
- **Instant Vital Reading Feedback Toast**: Right after saving a reading, provides immediate clinical feedback (e.g., *"Body Temperature (98.6 °F) is in the ideal normal range (97.0–99.5°F). Your condition is good — nothing to worry about!"*).
- **Interactive Canvas Trend Visualization**: Smooth HTML5 Canvas line graphs for metric trends, color-coded status badges (`Normal`, `Elevated`, `High`, `Low`), and complete log history table with entry deletion.

### 🌡️ 3. Conditional Health Measurements & Safety Layer
- **Symptom-Driven Measurement Detection**: Automatically determines whether health measurements are relevant based on reported symptoms:
  - *Fever / Chills / Feeling hot* $\rightarrow$ Requests **Body Temperature** (°C / °F)
  - *Fainting / Dizziness / Lightheadedness / Vertigo* $\rightarrow$ Requests **Blood Pressure** (Systolic / Diastolic mmHg)
  - *Weight concerns / Obesity / Weight loss* $\rightarrow$ Requests **Body Weight** (kg / lbs)
  - *Unrelated symptoms (e.g. stuffy nose, rash)* $\rightarrow$ Does NOT ask for unnecessary measurements.
- **Dynamic Temperature Unit Switcher (°C / °F)**: Allows users to seamlessly toggle between Fahrenheit (°F) and Celsius (°C) when entering body temperature. Automatically handles unit conversion and displays both units clearly in vital logs.
- **Interactive Inline Measurement Card**: Allows users to enter relevant vitals or click "Skip for Now".
- **Automatic Health Trends Integration**: Submitted measurements are automatically validated, stored in the database (`HealthLog`), and displayed in the **Health Trends** view and Canvas graphs.
- **Combined Health Analysis**: Diagnostic matching combines symptoms, entered measurements, and health history into clear **Possible Health Concerns** without claiming confirmed diagnoses.
- **Urgent Safety Red-Flag Alert**: Immediate safety warning banner for high-risk symptoms (fainting, chest pain, severe breathing difficulty, loss of consciousness) recommending urgent emergency care.

### ↔️ 4. Dual Collapsible Sidebars & Dynamic Workspace
- **Header Toggle Controls (`☰` & `⚙️`)**: Header buttons allow users to toggle both the left navigation sidebar and the right Quick Actions / MedVitals AI panel.
- **Customizable Workspace Layout**: Users can close one or both sidebars to expand the central chat workspace to full screen according to their preference.
- **Smooth Animations & State Persistence**: Uses fluid CSS transitions with layout stability and retains user sidebar open/closed state across sessions using local storage.

### 📝 5. Structured Chat Responses
Instead of plain text outputs, every symptom check response is formatted into 5 distinct, readable sections:
1. 🔍 **Possible Causes:** Candidate conditions with match percentages and severity badges
2. 💡 **Why:** Explanation of why symptoms overlap with the diagnostic criteria, including recorded vitals
3. 🛠️ **What You Can Do:** Actionable general treatment, medication options, and self-care steps
4. 👨‍⚕️ **Seek Medical Care If:** Clear guidance on when to consult a specialist or primary physician
5. 🚨 **Emergency Warning:** High-priority alert banner detailing red-flag emergency symptoms and emergency hotline guidance (911 / 112)

### 🔍 6. Typo-Tolerant Symptom Search & Autocomplete
- Supports natural language symptom inputs (*"I have a severe headache, nausea, and high fever"*) or comma-separated lists.
- Automatically corrects typos (e.g. `pian` $\rightarrow$ `pain`, `blede` $\rightarrow$ `bleed`, `nausia` $\rightarrow$ `nausea`) using token-level Levenshtein distance and weighted vector cosine similarity.
- Autocomplete suggestion box offering real-time symptom and disease suggestions as you type.

### ⏰ 7. Medication Reminders & Themes
- Schedule medication reminders with custom times and dosages, with browser notifications and in-chat alerts.
- **Dark & Light Themes**: Theme support for light and dark mode.

### 🌐 8. Language Support & Health and Safety Guide
- Choose **English, Hindi, Bengali, or Spanish** from the language menu. The safety guide and selected navigation and welcome text are localized.
- The **Health & Safety** page offers general guidance on food and hydration, physical activity, sleep and mental wellbeing, infection and injury prevention, medicine safety, and when to seek care.
- The guide includes emergency warning signs and directs users to call their **local emergency number** for urgent help.
- The disease library and symptom-check results remain in English. The language selector does not translate medical records or diagnostic outputs.
- Guidance is general information, not personal medical advice. Recommendations can vary by person and location; consult a qualified health professional for individual care.
- Reference sources: [WHO healthy diet](https://www.who.int/news-room/fact-sheets/detail/healthy-diet), [WHO physical activity](https://www.who.int/news-room/fact-sheets/detail/physical-activity), [WHO stroke](https://www.who.int/news-room/fact-sheets/detail/stroke), [WHO heart attack](https://www.who.int/news-room/fact-sheets/detail/heart-attack), [WHO vaccines and immunization](https://www.who.int/health-topics/vaccines-and-immunization), and [WHO noncommunicable diseases](https://www.who.int/health-topics/noncommunicable-diseases).

---

## 🔌 API Endpoints Summary

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the main frontend (`index.html`) |
| `GET` | `/health` | Application status and loaded condition-record count |
| `POST` | `/predict` | Symptom analysis and structured response |
| `POST` | `/api/knowledge/search` | Search conditions by name, symptom, or category |
| `GET` | `/api/knowledge/<disease_name>` | Fetch a condition profile |
| `POST` | `/api/health-trends/log` | Save a health measurement |
| `GET` | `/api/health-trends/user/<user_id>` | Retrieve a user's health log |
| `GET` | `/api/health-trends/summary/<user_id>` | Retrieve health trend summary |
| `POST` | `/api/reminders/create` | Create a medication reminder |
| `POST` | `/api/notifications/medication-reminder` | Create a medication reminder notification |
| `POST` | `/api/suggest` | Suggest matching symptoms and conditions |

---

## 📊 Symptom Matcher — Evaluation Results

The matcher was evaluated against **60 test cases** using the cleaned catalog and the same symptom-assessment pipeline as the Flask route. The prior README benchmark used the original catalog and a different scoring path, so the results are not directly comparable.

| Metric | Score | Hits / 60 |
|--------|-------|-----------|
| **Top-1 Accuracy** | **63.3%** | 38 / 60 |
| **Top-3 Accuracy** | **78.3%** | 47 / 60 |
| **Top-5 Accuracy** | **78.3%** | 47 / 60 |

### Breakdown by Test Type

| Type | n | Top-1 | Top-3 | Top-5 |
|------|---|-------|-------|-------|
| Exact symptoms (3–5 of disease's own symptoms) | 40 | 75.0% | 87.5% | 87.5% |
| Partial symptoms (only first 2 of N symptoms) | 10 | 30.0% | 50.0% | 50.0% |
| Typo symptoms (1 symptom with a character-level typo) | 10 | 50.0% | 70.0% | 70.0% |

The current 60-case evaluation still has 13 cases outside the top five. This dataset check does not establish clinical accuracy.

> Full per-case results, worst failures, and methodology: [`evaluation/results.md`](evaluation/results.md)

---

## 📁 Project Architecture

The backend is a Flask modular monolith. HTTP routes live in `backend/routes.py`; pure symptom parsing and health-metric rules live under `backend/core/`; use-case orchestration is in `backend/services/`; SQLAlchemy persistence adapters are in `backend/repositories/`. `backend/__init__.py` is the application factory and wires one service registry into `app.extensions`. The browser UI is served by Flask from `frontend/`.

```
HEALTHCARE CHATBOT/
├── backend/                  # Flask backend package
│   ├── __init__.py           # App factory, cleaned dataset loader & service wiring
│   ├── config.py             # App configurations & database bindings
│   ├── extensions.py         # SQLAlchemy & Background Scheduler shares
│   ├── history.py            # Chat session loggers & analytics managers
│   ├── matcher.py            # Phrase matcher with query and disease coverage scoring
│   ├── models.py             # Database schemas (User, Sessions, HealthLog, Notifications)
│   ├── notifications.py      # Job scheduling and notification delivery
│   ├── routes.py             # HTTP routes (API behavior)
│   ├── utils.py              # Symptom sanitizers and helper functions
│   ├── core/                 # Framework-independent symptom and metric rules
│   ├── services/             # Assessment, response shaping, and app service registry
│   └── repositories/         # Chat and health-log persistence adapters
├── migrations/               # Explicit SQL migrations (never auto-applied)
├── tests/unit/               # Unit tests for pure assessment logic
├── data/                     # Data storage
│   ├── diseases.cleaned.json # Versioned, normalized 709-record application catalog
│   ├── diseases.json         # Preserved 727-record source catalog
│   └── diseases.original.backup.json # Byte-for-byte source backup
├── tools/                    # Reproducible catalog cleaning utility
├── DATASET_CLEANING_REPORT.md # Cleaning, integration and test report
├── evaluation/               # Matcher evaluation framework (new-features branch)
│   ├── evaluate.py           # Evaluation runner — top-1/3/5 accuracy & failure analysis
│   ├── test_cases.json       # 60 test cases (exact / partial / typo)
│   └── results.md            # Latest evaluation results with full per-case breakdown
├── frontend/                 # Client-side interface
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css     # Design system, 6-pillar cards & health trends CSS
│   │   └── js/
│   │       └── main.js       # Chat response renderer, Knowledge base search, Health Trends Canvas chart
│   └── templates/
│       └── index.html        # HTML structure with chat, knowledge, trends & modal views
├── instance/                 # Generated local data directory (git-ignored)
│   └── healthcare_chatbot.db # Created at runtime when the app starts
├── run.py                    # Server entrypoint
├── Dockerfile                # Container startup; single web worker for scheduler safety
├── requirements.txt          # Python dependencies
└── README.md                 # Project guide and deployment constraints
```

---

## 🚀 Installation & Running

### 1. Prerequisites
Make sure you have **Python 3.9+** installed.

### 2. Install Dependencies
Install all required Python libraries:
```bash
pip install -r requirements.txt
```

### 3. Run the Server
Start the Flask development server:
```bash
python run.py
```
Upon startup:
- The backend loads **709 normalized records (702 names)** from `data/diseases.cleaned.json`. Original source records and transformation provenance are retained in the cleaned catalog and a byte-for-byte backup.
- The SQLite database tables (including `HealthLog`) are created automatically if they do not exist.
- A background scheduler and reminder engine are initialized.

### Architecture and deployment notes

- SQLite remains the default database at `instance/healthcare_chatbot.db`. `db.create_all()` only creates missing tables; it does not apply the optional query-index migration. Review and back up the database before manually applying `migrations/0001_add_query_indexes.sql`.
- Production startup requires a strong `SECRET_KEY` environment variable. Set `APP_ENV=production`; the Docker image sets this by default. `CORS_ORIGINS` is an optional comma-separated allow-list for separately hosted frontends; same-origin hosting needs no CORS configuration.
- The in-process APScheduler is enabled by default (`ENABLE_SCHEDULER=false` disables it). Docker uses one Gunicorn worker because multiple web workers or replicas would each run a scheduler and could send duplicate reminders. A production multi-instance deployment needs a dedicated scheduler/worker and distributed job claiming before scaling horizontally.
- This project currently has no authentication or authorization flow. API endpoints that accept or default a `user_id` cannot prove ownership, and history, notification, and health-log records must be treated as accessible to anyone who can reach the API. Do not use it for private or real patient data until authenticated identity, per-user authorization, request protections, and an operational database backup/retention plan are implemented.
- Symptom overlap scores are heuristic values, not probabilities or diagnoses. Medical catalog content is marked unverified; condition-specific treatments are not generated from symptom matches. Independent clinical review is required before patient-facing clinical use.
- The optional MedGemma service runs separately from Flask. From the project root, install its dependencies into the project virtual environment with `.venv\\Scripts\\python.exe -m pip install -r ai_service\\requirements.txt`, then start it with `.venv\\Scripts\\python.exe -m uvicorn ai_service.main:app --host 0.0.0.0 --port 8000`. Set `OLLAMA_BASE_URL` (default `http://127.0.0.1:11434`), `OLLAMA_MODEL` (default `medgemma:4b`), and the same random `MEDGEMMA_API_KEY` in the AI service and Flask environment. `MEDGEMMA_API_URL` takes precedence over `AI_SERVICE_URL` for Flask. Configure a Cloudflare Tunnel to forward HTTP traffic to `http://127.0.0.1:8000`; keep Ollama port 11434 private. Check service/model state at `http://127.0.0.1:8000/health`.
- Your default web browser automatically opens to `http://127.0.0.1:5000`.

---

## ⚠️ Important Disclaimers

### 🩺 Medical Disclaimer
This chatbot is for **informational and educational purposes only**. It does not constitute medical advice, professional diagnosis, or treatment recommendations. Always consult a qualified medical professional before starting any drug regimen or if you are feeling unwell.

### 🚨 Emergency Protocol
In case of a medical emergency, call the emergency number used where you are. Do not wait for an online response.

### 🔒 Privacy Note
All conversation logs, medication reminders, and health vital log files are kept entirely local in your SQLite database (`instance/healthcare_chatbot.db`) and browser local storage. No health profile data is transmitted externally.

