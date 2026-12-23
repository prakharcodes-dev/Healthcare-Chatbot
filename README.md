# Healthcare Chatbot — MedVitals AI

## 1. Important Note: Repository vs Deployed Website

> [!IMPORTANT]
> **Repository code, deployed code, and local behavior are separate.** A change in a local checkout is not on GitHub until it is committed and pushed. A commit on GitHub is not necessarily live on Render until Render deploys it. Render serves the version from the branch connected to its service. MedGemma working on a developer's computer does **not** prove the deployed website can reach that computer's AI service. Check each environment independently.

Check Render deploy history for the connected branch and deployed revision. Local changes and Hugging Face Space changes do not update Render automatically.

## 2. Project Overview

Healthcare Chatbot is a Flask web application for health information, symptom-overlap search, safety alerts, a browsable disease catalog, and personal health-trend and reminder features. It can also request a conversational response from MedGemma 4B through a configurable Hugging Face ZeroGPU Space or a separate FastAPI and Ollama service.

The application has two different response paths:

- **Symptom matching and triage:** Flask parses reported symptoms, tracks negated symptoms, checks urgent safety triggers, and ranks records in the local disease catalog. The overlap score is a heuristic similarity score. It is not a probability, diagnosis, or assessment of a person's health.
- **AI conversation:** When the route calls the AI client, Flask sends the text to the configured AI provider. The Hugging Face Space checks for emergency phrases before generating a response. The FastAPI provider checks for emergencies before calling Ollama. The generated text is general information and is not a diagnosis or a substitute for professional care.

The AI path is optional. If it is unavailable or not configured, the Flask response can still include symptom-matching results and an AI error. The app must not be treated as a diagnostic system. Catalog content has not been independently medically verified, and this repository has no user authentication or authorization system.

### Main capabilities

- Symptom parsing, typo-tolerant matching, negation handling, and ranked catalog overlap results.
- Emergency red-flag checks and urgent-care guidance.
- Structured chat responses with possible overlaps, explanations, care-seeking guidance, and disclaimers.
- Disease knowledge search and detail views using fields available in the source data.
- Health measurement logging and trend views, chat sessions/history, and medication reminders.
- Optional MedGemma conversational responses through Hugging Face ZeroGPU or Ollama.
- English, Hindi, Bengali, and Spanish localization for selected interface and safety-guide text. Disease records and symptom results remain in English.

### MedVitals AI frontend

The Flask-served workspace uses the existing frontend files.

- `frontend/templates/index.html` contains the page template and section structure.
- `frontend/static/css/style.css` contains the shared dark and light themes, dashboard styling, responsive navigation and form styles.
- `frontend/static/js/main.js` contains navigation, API integration, dashboard interactions and the existing clinical workflows.

The dashboard prioritizes recorded vital trends and upcoming reminders. It supports 7, 30 and 90-day views for blood pressure, temperature, weight and blood glucose. Blood pressure charts show systolic and diastolic readings when available. Empty views invite users to add a reading. Theme selection persists in the browser.

The Medical Knowledge workspace supports alphabetical browsing, pagination, category filters and condition details. The Flask search endpoint accepts optional `offset`, `initial` and `sort=name` query parameters.

The interface continues to use the existing symptom, profile, health-log, reminder and history endpoints. No frontend build step is required. AI availability depends on the configured provider. The workspace has no sign-in or patient ownership controls, so use only non-sensitive test data.

Missing catalog details remain missing; the application does not generate causes or treatments to fill gaps. Consult a qualified healthcare professional for personal medical advice. In an emergency, contact the local emergency service.

### Technology

| Component | Technology | Role |
|---|---|---|
| Web application | Flask 3, Flask-SQLAlchemy | HTML delivery, HTTP routes, symptom workflows, sessions, and database operations |
| Hosted AI option | Hugging Face Spaces, Gradio, ZeroGPU | Runs the MedGemma Space and exposes the `/predict` Gradio API |
| Local AI API | FastAPI, Uvicorn, HTTPX | `/chat` requests (API-key check) and communication with Ollama |
| Local model runtime | Ollama | Loads and serves the configured model over its local HTTP API |
| Language model | `medgemma:4b` | Generates conversational text; it is not a web server or framework |
| Database | SQLite | Local application storage, including history and health records |
| Browser UI | HTML, CSS, JavaScript | Chat interface, catalog, health views, and interaction with Flask |
| Flask production server | Gunicorn | Runs the Flask WSGI application on Render |

## 3. Complete System Architecture

### Components and responsibilities

1. The browser opens the Render Flask website. Recruiters use the same chatbot URL.
2. Flask handles application routes, symptom matching and SQLite storage.
3. With `MEDGEMMA_PROVIDER=hf_zerogpu`, Flask calls the Hugging Face Space through `gradio_client`. The Space checks for emergency phrases and uses ZeroGPU for eligible model requests.
4. With `MEDGEMMA_PROVIDER=fastapi` (the default), Flask calls a separate FastAPI service, which can use Ollama. A tunnel can expose that service for local testing.
5. SQLite stores application records on the configured disk. GitHub can supply source code to Render through the connected branch.

### Hosted request path

```mermaid
flowchart LR
    B[User browser] --> R[Render Flask application]
    R -->|Gradio client and shared key| H[Hugging Face Space]
    H --> M[MedGemma on ZeroGPU]
    M --> H --> R --> B
    R <--> D[(SQLite database)]
```

The hosted path does not require the developer laptop to remain on. ZeroGPU has per-user quotas, queues and possible startup delays. Availability is not guaranteed. Symptom matching can still return results when AI generation fails.

For local development, Flask can call FastAPI at `http://127.0.0.1:8000`, which calls Ollama at `http://127.0.0.1:11434`. See section 5 for the tunnel option.

## 4. Render Deployment: What the Repository Configures

Render is the configured hosting target for the Flask web service. The existing project lists [this demo URL](https://healthcare-chatbot-1-ynxb.onrender.com), but its current response and deployed code revision have not been verified as part of this documentation update.

### What `render.yaml` says

The checked-in Render Blueprint declares one Python web service named `medvitals-ai`:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 run:app`
- Plan value in the Blueprint: `starter`
- Persistent disk: 1 GB mounted at `/opt/render/project/src/instance`
- Environment values: `APP_ENV=production`, generated `SECRET_KEY`, `DATABASE_PATH=/opt/render/project/src/instance/healthcare_chatbot.db`, and `ENABLE_SCHEDULER=true`

The root requirements install the Flask application dependencies. They do not install the separate AI service requirements, Ollama, or MedGemma. The start command runs `run:app`, which imports the Flask application object from `run.py`. The browser frontend is served from Flask; its JavaScript calls the Flask API on the same site.

### GitHub connection and deployment behavior

The repository alone does not show which GitHub branch is connected to the Render service or whether automatic deploys are enabled. Check the service's Render dashboard for the linked repository, deploy branch, auto-deploy setting, and deploy history. If automatic deploy is enabled, a push to that configured branch can trigger a build and deployment. A successful push only confirms that GitHub received a commit; check Render's deploy history and service health to confirm deployment completion.

The project has historically listed [https://healthcare-chatbot-1-ynxb.onrender.com](https://healthcare-chatbot-1-ynxb.onrender.com) as its demo URL. Its current availability and deployed revision have not been checked for this README update.

Render deploys the source code in the configured branch. It does not automatically reach a local Ollama installation, download `medgemma:4b`, or start this repository's FastAPI service. A Python package install cannot install an operating-system model runner or fetch model weights by itself.

### Connect Render to Hugging Face ZeroGPU

The [MedGemma-Healthcare Space](https://huggingface.co/spaces/prakhar-models-004/MedGemma-Healthcare) hosts the Gradio app. A successful Space test confirms model inference there. Render also needs the updated Flask client deployed and its environment configured.

1. Open the chatbot service in the [Render dashboard](https://dashboard.render.com/) and select **Environment**.
2. Add `MEDGEMMA_PROVIDER` with value `hf_zerogpu`.
3. Add `HF_MEDGEMMA_SPACE` with value `prakhar-models-004/MedGemma-Healthcare`.
4. Add `HF_TOKEN` as a secret using a Hugging Face read token with access to the Space and gated MedGemma model.
5. Set `MEDGEMMA_API_KEY` to the same private value stored in the Space's Secrets.
6. Deploy the updated Flask code, including `backend/services/hf_medgemma_client.py`, `backend/services/ai_service_client.py` and the root `requirements.txt`. Check the connected branch and Render deploy logs.
7. Open the [Render chatbot](https://healthcare-chatbot-1-ynxb.onrender.com) and submit a general question such as “What are the benefits of regular exercise?” Confirm that the AI response appears. Recruiters do not enter the service key.

Keep tokens and keys out of source control and logs. The Space's `HF_TOKEN` and `MEDGEMMA_API_KEY` belong in its **Settings → Variables and secrets → Secrets**. If the AI request fails, check the Render logs, Space runtime logs, matching key, token access and ZeroGPU quota. Do not send real patient data to this demo.

For the FastAPI option, set `MEDGEMMA_PROVIDER=fastapi`, `MEDGEMMA_API_URL` to the public HTTPS base URL of the FastAPI service and `MEDGEMMA_API_KEY` to its matching key. See section 5 for the laptop and tunnel requirements.

### Hugging Face Space files

Upload the contents of `huggingface_space/` to the root of the Gradio Space: `app.py`, `README.md`, `requirements.txt` and `triage.py`. Select ZeroGPU in Space settings. The README contains the Space SDK configuration. Accept the gated model terms on Hugging Face before loading it. The Space's App tab can be used for a manual test with the shared API key.

## 5. Cloudflare Tunnel: Intended Remote AI Connection

Render cannot use `localhost` to reach a developer's PC. In a Render process, `127.0.0.1` refers to the Render service's own container. The Flask AI client defaults to `http://127.0.0.1:8000`, which is appropriate for local development but cannot reach the developer's computer from Render.

A Cloudflare Tunnel connector (`cloudflared`) on the PC can establish an outbound connection to Cloudflare. A published application route maps a public hostname in a Cloudflare-managed domain to the local FastAPI origin `http://127.0.0.1:8000`. Render calls the public HTTPS hostname; Cloudflare forwards that request through the tunnel to FastAPI over local HTTP. The tunnel does not require exposing an inbound port on the home network. The local origin can use HTTP because it is on the same host/network boundary behind the tunnel; public requests use the configured HTTPS hostname. See Cloudflare's [published application route guide](https://developers.cloudflare.com/tunnel/get-started/) and [tunnel routing documentation](https://developers.cloudflare.com/tunnel/concepts/routing/).

A **Named Tunnel** is intended for a stable hostname and requires a domain/zone configured in Cloudflare and a hostname route. No such hostname or tunnel is specified in this repository. A **Quick Tunnel** provides a temporary random `trycloudflare.com` address for testing; its hostname changes and it stops when the connector process stops. Cloudflare documents Quick Tunnels as a testing/development option, not a stable production route ([Quick Tunnel docs](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)).

The connector forwards only the route configured for FastAPI on port 8000. Do **not** publish Ollama's port `11434`; FastAPI should be the only externally routed service. Flask sends `x-api-key`. The key must be set in both Flask and FastAPI. FastAPI requires a configured matching key; Flask refuses to send AI requests when its key is empty. This shared key is a basic service credential, not a substitute for rate limiting, access controls, monitoring, or securing real patient data.

If the computer shuts down, loses connectivity, the tunnel connector stops, or FastAPI is unavailable, the Render-to-AI request fails. Flask can still return its non-AI symptom matching response, with an AI error rather than a generated response. Ollama must remain reachable by FastAPI on the local origin.

## 6. GitHub-to-Render Workflow

The GitHub repository stores tracked project source, templates, static files, dependency manifests, data files, and deployment configuration. A local working tree contains files; a **commit** records a snapshot; a **branch** names a line of commits; and a **push** sends local commits to a remote branch such as `origin/new-features`.

This project uses the GitHub remote `https://github.com/prakharcodes-dev/Healthcare-Chatbot.git`. Review local changes before committing. Keep credentials, databases and backup files out of commits. The `render.yaml` file does not name the Render-connected GitHub branch. Confirm the branch in the Render dashboard before expecting a particular push to deploy.

Typical workflow after reviewing changes:

```powershell
git status
git diff
git add README.md
git commit -m "Update project documentation"
git push origin new-features
```

Committing changes locally does not update GitHub. Pushing updates the remote branch but does not prove a Render deploy completed. Confirm the commit appears on GitHub, then check the Render service's deploy history/logs and verify the running site. Do not push credentials, model files, local databases, or local-only backups.

## 7. Clone and Run the Project Locally

These instructions target Windows PowerShell, matching the project environment. The app has two Python dependency manifests. Install **both** into the same virtual environment: the root `requirements.txt` for Flask and `ai_service/requirements.txt` for FastAPI/model inference. Ollama and the model are separate software and are not installed by pip.

### A. Prerequisites

- **Git for Windows** to clone the source repository.
- **Python 3.11**. `.python-version` specifies `3.11`; install a 64-bit Python 3.11 distribution and ensure the Python launcher (`py`) is available.
- **Ollama for Windows**, available from the [official download page](https://ollama.com/download/windows). Ollama runs separately from Flask and FastAPI.
- **Internet access** to install Python packages and download the model.
- **Disk space:** the Ollama library currently lists `medgemma:4b` at about 3.3 GB. Keep additional free disk space for Python packages, model runtime/cache, and the local SQLite database. Actual memory and speed depend on the computer's available RAM/GPU and workload; no minimum hardware configuration is established by this repository.

The MedGemma model weights are not stored in this repository and are not installed by either Python requirements file. Ollama manages/downloads the model separately. The app currently requests the exact tag `medgemma:4b`.

### B. Clone the repository

Open PowerShell and run these commands. They clone the GitHub repository's default branch into a new `Healthcare-Chatbot` directory under the current directory:

```powershell
git clone https://github.com/prakharcodes-dev/Healthcare-Chatbot.git
cd Healthcare-Chatbot
```

If you need a non-default branch such as `new-features`, first confirm its current contents on GitHub. Branches can differ; check the branch history to confirm the AI-service fix is present before running it.

### C. Create the virtual environment and install Python dependencies

Run these commands from the cloned repository root:

```powershell
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r ai_service\requirements.txt
```

The execution-policy command only changes policy for the current PowerShell process and may be unnecessary on systems that already allow activation scripts. Both services use this same `.venv`; activate it in each terminal before launching a service. The AI requirements include `fastapi`, `uvicorn[standard]`, `httpx`, `joblib`, `scikit-learn`, and NumPy. The root requirements include Flask, SQLAlchemy, scheduling, matching, and HTTP-client packages.

### D. Install Ollama and download MedGemma 4B

1. Install Ollama from the [official Windows download page](https://ollama.com/download/windows), then open a new PowerShell window so the `ollama` command is available.
2. Verify installation:

   ```powershell
   ollama --version
   ```

3. Download the model requested by this project:

   ```powershell
   ollama pull medgemma:4b
   ```

4. Confirm it is present:

   ```powershell
   ollama list
   ```

Ollama stores and manages the downloaded model outside this Git repository. The FastAPI service calls Ollama's local HTTP API; Flask and FastAPI do not themselves load the model weights. The Ollama model listing identifies `medgemma:4b` as approximately 3.3 GB ([model page](https://ollama.com/library/medgemma:4b)).

On Windows, Ollama may already be running as a background application. If a second `ollama serve` command reports that port `11434` is already in use, that usually means another Ollama process owns the port; do not start another one. Verify with `ollama list`. If Ollama is not running, start the Ollama application or run `ollama serve` once in a separate process/window.

### E. Environment variables

The code reads these variables when each service process starts. Set them before launching the process, and restart a service after changing them.

| Variable | Used by | Default / precedence | Purpose |
|---|---|---|---|
| `MEDGEMMA_PROVIDER` | Flask client | `fastapi` | Select `hf_zerogpu` for the Hugging Face Space. |
| `HF_MEDGEMMA_SPACE` | Flask HF client | No default | Space repository ID. |
| `HF_TOKEN` | Flask HF client and Space | No default | Read token with appropriate gated model access. Store as a secret. |
| `MEDGEMMA_API_URL` | Flask client | Preferred over `AI_SERVICE_URL`; otherwise `http://127.0.0.1:8000` | Base URL for FastAPI. Flask appends `/chat`. Locally use the default or `http://127.0.0.1:8000`; for Render, configure the actual public HTTPS tunnel hostname. |
| `AI_SERVICE_URL` | Flask client | Fallback when `MEDGEMMA_API_URL` is not set | Alternate name for the FastAPI base URL. |
| `MEDGEMMA_API_KEY` | Flask client and FastAPI | Preferred over `AI_SERVICE_API_KEY`; no default secret | Shared key sent in the `x-api-key` header. Flask refuses requests if its key is blank. FastAPI rejects requests when its key is missing or does not match. |
| `AI_SERVICE_API_KEY` | Flask client and FastAPI | Fallback when `MEDGEMMA_API_KEY` is not set | Alternate key variable name. Prefer setting `MEDGEMMA_API_KEY` consistently in both services. |
| `OLLAMA_BASE_URL` | FastAPI | `http://127.0.0.1:11434` | Ollama API origin. Keep this local; do not expose port 11434 through the tunnel. |
| `OLLAMA_MODEL` | FastAPI | `medgemma:4b` | Ollama model tag to check/use. |

For local development, a simple example is `MEDGEMMA_API_KEY=local-dev-key-change-me` in **both** terminal environments. It is only a placeholder for local use; choose a private random value before exposing FastAPI through a tunnel. Never commit a real key or tunnel token. The Flask and FastAPI processes must receive compatible values. `MEDGEMMA_API_URL` and `MEDGEMMA_API_KEY` take priority if both names are set; an explicitly set but empty preferred variable will not automatically fall back.

The repo's `.env.example` documents Flask settings such as `SECRET_KEY` and `PORT`, but `run.py` does not load that file itself. For the PowerShell procedure below, set environment variables in the terminal before starting the service. The Render Blueprint generates its own `SECRET_KEY` and declares the FastAPI URL/key without values. Configure the Hugging Face variables in the Render dashboard for the hosted option.

### F. Run the complete application using two terminals

Keep both terminals open. Start Terminal 1 first. The same key value must be used in Terminal 2.

#### TERMINAL 1 — Ollama + FastAPI AI service

This block checks whether Ollama is accepting connections, starts it in a hidden process only when the local port is not reachable, verifies/downloads the requested model, and launches FastAPI on port 8000. If your Ollama installation is managed differently, start Ollama using its app/service and then continue at the `ollama list` command.

```powershell
cd "D:\Healthcare chatbot"
.\.venv\Scripts\Activate.ps1
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434"
$env:OLLAMA_MODEL = "medgemma:4b"
$env:MEDGEMMA_API_KEY = "local-dev-key-change-me"

if (-not (Test-NetConnection 127.0.0.1 -Port 11434 -InformationLevel Quiet)) {
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 5
}

ollama list
ollama pull medgemma:4b
python -m uvicorn ai_service.main:app --host 0.0.0.0 --port 8000
```

`ollama pull` is safe to repeat; when the model is already present, Ollama verifies/reuses its local copy. FastAPI listens on port 8000 and makes requests to Ollama. Its health endpoint is `http://127.0.0.1:8000/health`. The health check confirms service response and Ollama/model visibility; it does not prove a generated answer has completed successfully.

If FastAPI reports that port 8000 is already in use, check whether another FastAPI/Uvicorn process is running before starting another. Do not change Ollama's port to 8000; the two services use separate ports.

#### TERMINAL 2 — Flask Healthcare Chatbot

Open a second PowerShell window and run the following complete sequence:

```powershell
cd "D:\Healthcare chatbot"
.\.venv\Scripts\Activate.ps1
$env:MEDGEMMA_API_URL = "http://127.0.0.1:8000"
$env:MEDGEMMA_API_KEY = "local-dev-key-change-me"
python run.py
```

The actual development entry point is `run.py`. It creates the Flask app and runs it on `0.0.0.0:$PORT`, defaulting to port 5000. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser. The Flask server serves the frontend and receives its API calls. Both services share the same Python environment but run as separate processes.

### G. Test each layer locally

1. **Ollama installed:** `ollama --version` prints a version.
2. **Model downloaded:** `ollama list` includes `medgemma:4b`.
3. **FastAPI started:** Terminal 1 shows Uvicorn running on port 8000.
4. **FastAPI health:** open `http://127.0.0.1:8000/health`. Expect `service` to be `running`, `ollama_connected` to be `true`, `model` to be `medgemma:4b`, and `model_available` to be `true`. If Ollama is unavailable, the endpoint reports that condition; this is different from FastAPI failing to start.
5. **Flask started:** Terminal 2 shows the Flask server on port 5000; `/health` on port 5000 should return Flask status and catalog counts.
6. **Browser works:** open `http://127.0.0.1:5000` and confirm the page loads.
7. **Real inference:** enter a general question in the chatbot and submit it. A response labeled with model information/AI response indicates the Flask route reached FastAPI and FastAPI received a model response. A green `/health` check alone does not verify full inference; the model request may still time out or fail. Try a direct Ollama prompt with `ollama run medgemma:4b` to isolate Ollama/model behavior from Flask and FastAPI.

## 8. Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| `ModuleNotFoundError: No module named 'safety'` or `'ml'` | Old import path or launching code from a different checkout | Run from the repo root with `python -m uvicorn ai_service.main:app ...`. Confirm the checkout includes package-relative imports and `ai_service/__init__.py`. Do not add `ai_service` to `sys.path` manually. |
| `No module named fastapi`, `uvicorn`, `joblib`, or `sklearn` | One or both requirements files were not installed in the active environment | Activate `.venv`; install both `requirements.txt` and `ai_service/requirements.txt` as shown above. |
| FastAPI exits during startup | Wrong working directory, dependency issue, or configuration/import problem | Run the exact module command from the repository root. Read the first traceback error and ensure the AI requirements installed in the same environment used to run Uvicorn. |
| Port 8000 bind/address in use | Another FastAPI process already owns the port | Check for an existing Uvicorn window and stop the duplicate with Ctrl+C, or use another port and update Flask's `MEDGEMMA_API_URL` to match. |
| `ollama serve` says port 11434 is in use | Ollama is already running in the background | Do not start a second server. Run `ollama list` and continue if the CLI can reach the existing Ollama process. |
| `/health` says `ollama_connected: false` | Ollama is stopped, listening elsewhere, or `OLLAMA_BASE_URL` is wrong | Start Ollama once; check the URL and port (default `127.0.0.1:11434`); request `/health` again. |
| `/health` says `model_available: false` | The exact model tag is missing or `OLLAMA_MODEL` differs | Run `ollama pull medgemma:4b`, then `ollama list`. Ensure `OLLAMA_MODEL` is exactly `medgemma:4b`; restart FastAPI after environment changes. |
| `AI service authentication is not configured` in Flask | Flask started without a non-empty API key | Set `MEDGEMMA_API_KEY` in the Flask terminal before starting `python run.py`, then restart Flask. A key in the FastAPI terminal does not transfer to Flask. |
| FastAPI returns HTTP 401 | Flask and FastAPI keys differ, or FastAPI expects a different alias | Set the same `MEDGEMMA_API_KEY` in both terminals and restart both processes. |
| Flask reports AI service unavailable / connection error | FastAPI is stopped or Flask's base URL/port is wrong | Verify FastAPI at `http://127.0.0.1:8000/health`. For local use set `MEDGEMMA_API_URL=http://127.0.0.1:8000`. |
| Health is good but no AI answer | Health confirms connectivity/model listing, not completed inference; model call may fail, return empty, or time out | Try `ollama run medgemma:4b`; inspect FastAPI logs; wait for initial model load; check memory and request timeout. The Flask symptom matching response may still be shown without AI text. |
| Cloudflare hostname stops working | Connector/PC/network is down, route is missing, or a Quick Tunnel URL changed | Start the configured Named Tunnel connector; verify its published hostname points to `http://127.0.0.1:8000`; update Render's `MEDGEMMA_API_URL` if the URL changed. The repository contains no tunnel configuration to inspect. |
| Render cannot reach the AI API | Render is using its own `localhost`, wrong public URL/key, or tunnel/FastAPI is unavailable | Configure the actual HTTPS tunnel hostname in Render's `MEDGEMMA_API_URL`; use the same `MEDGEMMA_API_KEY`; verify FastAPI and connector are running. Do not enter a guessed hostname. |
| Model loads slowly or fails on this computer | Available memory/GPU/storage or concurrent workload is insufficient | Close competing workloads, allow more time for model loading, confirm disk space and Ollama logs, or use hardware suited to the model. Hardware requirements vary; no fixed minimum is declared by this repository. |
| Git commit exists locally but GitHub/Render hasn't changed | Commit wasn't pushed, Render uses another branch, or deployment has not completed | Check `git status -sb`; push the intended branch; confirm the Render-connected branch and inspect Render deploy history/logs. |

## 9. Technical Accuracy and Project Reference

The deployment details in this document are based on the checked-in `render.yaml`, `Dockerfile`, `.python-version`, dependency manifests, Flask entry point, AI client, and FastAPI settings. This repository does not include a Cloudflare Tunnel configuration, a public AI hostname, or the Render dashboard's selected branch/auto-deploy setting. Those values are intentionally not guessed. Verify them in the corresponding account dashboards before relying on a deployed AI path.

### Existing API endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves the main frontend |
| `GET` | `/health` | Flask application status and loaded disease-catalog counts |
| `POST` | `/predict` | Symptom assessment and structured response; may include AI response/status |
| `GET`, `PUT`, `PATCH` | `/api/patient-profile` | Reads or updates the local profile record |
| `POST` | `/api/session/start` | Starts a chat session |
| `POST` | `/api/session/<session_id>/end` | Ends a chat session |
| `GET` | `/api/history/<session_id>` | Retrieves history for a session |
| `GET` | `/api/history/user/<user_id>` | Retrieves history for a user ID |
| `GET` | `/api/analytics` | Returns application analytics |
| `POST` | `/api/knowledge/search` | Searches the condition catalog |
| `GET` | `/api/knowledge/<disease_name>` | Returns a condition profile |
| `POST` | `/api/health-trends/log` | Saves a health measurement |
| `GET` | `/api/health-trends/user/<user_id>` | Retrieves health logs |
| `DELETE` | `/api/health-trends/<log_id>` | Deletes a health-log entry |
| `GET` | `/api/health-trends/summary/<user_id>` | Retrieves health-trend summary |
| `GET` | `/api/notifications/user/<user_id>` | Retrieves notifications |
| `POST` | `/api/notifications/<notification_id>/read` | Marks a notification read |
| `POST` | `/api/reminders/create` | Creates a medication reminder |
| `GET` | `/api/reminders/due` | Lists due reminders |
| `GET` | `/api/reminders/active` | Lists active reminders |
| `POST` | `/api/reminders/test` | Tests reminder behavior |
| `POST` | `/api/notifications/medication-reminder` | Creates a medication reminder notification |
| `POST` | `/api/suggest` | Suggests matching symptoms and conditions |
| `GET` | `/api/insights/personalized/<user_id>` | Returns personalized insights |
| `GET` | `/health` | FastAPI's separate health check when sent to port 8000 |
| `POST` | `/chat` | FastAPI's separate AI endpoint when sent to port 8000; requires configured Flask key for client calls |

### Symptom matcher evaluation

The matcher evaluation uses 60 test cases and the cleaned catalog. It is a software evaluation, not clinical validation.

| Metric | Result |
|---|---:|
| Top-1 | 63.3% (38/60) |
| Top-3 | 78.3% (47/60) |
| Top-5 | 78.3% (47/60) |

| Case type | n | Top-1 | Top-3 | Top-5 |
|---|---:|---:|---:|---:|
| Exact symptoms | 40 | 75.0% | 87.5% | 87.5% |
| Partial symptoms | 10 | 30.0% | 50.0% | 50.0% |
| Typo symptoms | 10 | 50.0% | 70.0% | 70.0% |

Thirteen cases were outside the top five. The repository contains the [evaluation runner](evaluation/evaluate.py) and [test cases](evaluation/test_cases.json); a separate `evaluation/results.md` file is not present in this checkout. Scores do not establish medical accuracy.

### Main project layout

```text
backend/                 Flask app, routes, matcher, services, repositories
huggingface_space/       Gradio ZeroGPU application and Space configuration
ai_service/              FastAPI app, safety checks, ML inference, Ollama client
data/                    Source and cleaned disease catalog files
frontend/                HTML template, JavaScript, and CSS served by Flask
tests/unit/               Flask/backend unit tests
ai_service/tests/         AI-service triage tests
evaluation/               Matcher test cases, runner, and results
instance/                 Local SQLite database directory (created at runtime)
migrations/               Explicit SQL migrations; not auto-applied
requirements.txt          Flask application Python dependencies
ai_service/requirements.txt  FastAPI and model-inference Python dependencies
render.yaml               Render Flask web-service configuration
Dockerfile                Flask production container configuration
run.py                    Local Flask entry point; exports app for Gunicorn
```

### Deployment and privacy constraints

- `render.yaml` enables the in-process scheduler and configures one Gunicorn worker. Multiple app instances could run duplicate schedulers; production scaling requires a separate scheduler/job-claiming design.
- SQLite is the default local database. On Render, the Blueprint mounts persistent storage at `instance` and points `DATABASE_PATH` there. The optional SQL index migration is not automatically applied.
- The application has no user authentication/authorization. Routes that accept a `user_id` cannot prove ownership. Do not use this project with real private patient data without implementing identity/access controls, request protections, and operational backup/retention safeguards.
- The AI API key protects service-to-service requests; it does not provide user authentication for the Flask application. Do not expose Ollama's port 11434 publicly.
- Chatbot responses are informational, can be incomplete or wrong, and are not diagnosis, treatment, or emergency care. Disease catalog content is not independently verified.

### Medical and privacy disclaimer

This project is for informational and educational purposes. It is not a substitute for care from a qualified medical professional and must not be used to diagnose or treat a condition. Seek urgent help for a medical emergency using the emergency number in your location.

The local app stores records in SQLite under `instance/` and may use browser local storage. When hosted, data handling also depends on the hosting platform, deployment, and configured storage; do not assume deployment data stays only on the local computer.

General safety information references include [WHO healthy diet](https://www.who.int/news-room/fact-sheets/detail/healthy-diet), [WHO physical activity](https://www.who.int/news-room/fact-sheets/detail/physical-activity), [WHO stroke](https://www.who.int/news-room/fact-sheets/detail/stroke), [WHO heart attack](https://www.who.int/news-room/fact-sheets/detail/heart-attack), [WHO vaccines and immunization](https://www.who.int/health-topics/vaccines-and-immunization), and [WHO noncommunicable diseases](https://www.who.int/health-topics/noncommunicable-diseases).
