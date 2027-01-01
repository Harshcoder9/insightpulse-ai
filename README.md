# InsightPulse

InsightPulse turns customer interview recordings into evidence-backed product insights. It transcribes interviews, groups feedback into themes, links findings to moments in the recording, and can generate an on-demand AI suggestion grounded in that interview.

## Live demo

[Try InsightPulse](https://insightpulse-ai-six.vercel.app/) — the landing page includes a 30-second animated product demo.

## What it does

- Accepts audio and video interview recordings.
- Transcribes English with local Whisper, or Hinglish with Sarvam's speech-to-text translation API.
- Extracts pain points, feature requests, bugs, and positive feedback, with evidence from the transcript.
- Shows timestamped evidence so teams can listen near the source moment. Hinglish timestamps are approximate because transcription is processed in 25-second audio windows.
- Generates a practical suggestion on demand using transcript context from the same interview.
- Organizes interviews by workspace and supports filtering findings by category.
- Includes an animated 30-second landing-page demo using sample content; it does not upload a recording or call the analysis API.

## Stack

| Area                 | Technology                                 |
| -------------------- | ------------------------------------------ |
| Frontend             | React 19, Vite 8                           |
| API                  | FastAPI, Uvicorn                           |
| Database             | PostgreSQL                                 |
| Transcription        | Whisper or Sarvam                          |
| LLM and embeddings   | Ollama (`llama3.2:3b`, `nomic-embed-text`) |
| Transcript retrieval | ChromaDB                                   |

## Prerequisites

- Python 3.10 or newer
- Node.js 20.19+ or 22.12+
- PostgreSQL
- Ollama
- FFmpeg and FFprobe available on `PATH`
- A Sarvam API key for Hinglish transcription

Whisper downloads its model the first time it is used. Ollama must be running locally and have the required models:

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

## Setup

### 1. Configure PostgreSQL and environment variables

Create a PostgreSQL database, then create a `.env` file in the project root:

```dotenv
DATABASE_URL=postgresql://postgres:your-password@localhost:5432/insightpulse
SARVAM_API_KEY=your-sarvam-api-key
# Optional; defaults shown:
WHISPER_MODEL=base
SARVAM_STT_MODEL=saaras:v2.5
```

`SARVAM_API_KEY` is only needed when analyzing Hinglish recordings. The FastAPI application creates or updates its tables when it starts.
Keep `.env` private; it is excluded by the root `.gitignore`.

### 2. Set up the Python backend

Run these commands from the project root in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install fastapi uvicorn python-multipart python-dotenv "psycopg[binary]" openai-whisper torch pydub yt-dlp requests langchain-core langchain-ollama langchain-text-splitters langchain-community chromadb pytest
```

If PowerShell blocks virtual-environment activation, allow it for the current terminal only, then activate:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Set up the frontend

```powershell
Set-Location .\Frontend
npm ci
```

## Run locally

Start PostgreSQL and Ollama first. Then run the backend and frontend in separate terminals.

**Backend** — from the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```

The API runs at `http://127.0.0.1:8000`.

**Frontend** — from `Frontend`:

```powershell
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). Vite proxies `/api` requests to the backend on port 8000.

### Connect a deployed frontend and backend

For a Vercel frontend and a separately hosted FastAPI backend, configure:

- `VITE_API_BASE_URL` in Vercel as the backend origin, for example `https://your-api.onrender.com`.
- `FRONTEND_ORIGIN` on the backend host as the Vercel origin, for example `https://your-app.vercel.app` (no path).

Redeploy both services after setting these values. In local development, leave `VITE_API_BASE_URL` unset to use Vite's `/api` proxy.

## Using the app

1. Open the dashboard and enter a workspace/company ID and interview ID.
2. Choose an audio or video recording and select English or Hinglish.
3. Start analysis. The app saves the interview and extracted insights to PostgreSQL.
4. Filter findings by category, play audio near timestamped evidence, or request an AI suggestion for a finding.

The CLI can also analyze a local audio/video file or a YouTube URL:

```powershell
.\.venv\Scripts\python.exe main.py
```

Follow the prompts for the source, language, workspace ID, and interview ID.

## API routes

| Method   | Route                                        | Purpose                                            |
| -------- | -------------------------------------------- | -------------------------------------------------- |
| `GET`    | `/api/companies`                             | List workspaces                                    |
| `GET`    | `/api/insights/{company_id}`                 | List insights for a workspace                      |
| `POST`   | `/api/process`                               | Upload and analyze a recording                     |
| `POST`   | `/api/insights/{insight_id}/recommendation`  | Generate or retrieve a cached suggestion           |
| `GET`    | `/api/recording?company_id=…&interview_id=…` | Stream a saved recording                           |
| `DELETE` | `/api/companies/{company_id}`                | Delete a workspace's interview and insight records |

Deleting a workspace removes its database records but intentionally keeps uploaded recordings in `downloads/`.

## Tests and production build

From the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest tests
```

Build the frontend from `Frontend`:

```powershell
npm run build
```

## Data and privacy

Uploaded files are stored locally in `downloads/`; ChromaDB data is stored locally in `vector_db/`. English transcription runs through Whisper locally. For Hinglish, audio is sent to Sarvam for transcription and translation. The LLM and embedding models run through the local Ollama service. Do not use recordings unless you have permission to process them.
