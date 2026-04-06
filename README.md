# EvalAI - Codebase Context for LLMs

## Project Overview

**EvalAI** is an Automated Handwritten Answer Evaluation System that uses AI and LLMs to evaluate student exam papers. It combines FastAPI backend for evaluation logic with a React frontend for user interaction.

**Purpose**: Automatically grade handwritten student answers against rubrics and model answers using Ollama-based LLMs and vision models.

---

## Architecture Overview

- **Backend**: FastAPI (Python) - REST API on port 8000
- **Frontend**: React + Vite - SPA development on port 3000 (dev) / production build
- **ML Engine**: Ollama (local LLM provider) on port 11434
- **Data Flow**: Upload → HTR → Preprocessing → Evaluation → Feedback → PDF Report

---

## Project Structure

```
evalai/
├── backend/
│   ├── main.py                      # FastAPI app entry point
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py               # Environment config (Ollama URL, model names, paths)
│   │   ├── model_preloader.py      # Warm-up models on startup
│   │   ├── ollama_client.py        # LLM chat wrapper
│   │   ├── pdf_generator.py        # Generate PDF reports
│   │   ├── agents/                 # 12 specialized evaluation agents
│   │   │   ├── router.py           # Main orchestrator - routes answer through pipeline
│   │   │   ├── htr_agent.py        # Handwriting Text Recognition
│   │   │   ├── similarity_agent.py # Short answer eval (cosine similarity)
│   │   │   ├── reasoning_agent.py  # Long answer eval (LLM reasoning)
│   │   │   ├── factcheck_agent.py  # Verify factual claims
│   │   │   ├── feedback_agent.py   # Generate constructive feedback
│   │   │   ├── diagram_agent.py    # Diagram evaluation (vision model)
│   │   │   ├── batch_processor.py  # Batch CSV processing
│   │   │   ├── pdf_processor.py    # PDF utilities
│   │   │   ├── preprocessor.py     # Image preprocessing
│   │   │   ├── segmenter.py        # Answer segmentation
│   │   │   ├── kappa.py            # Cohen's Kappa inter-rater agreement
│   │   │   └── __init__.py
│   │   └── api/
│   │       ├── routes.py           # 6+ API endpoints
│   │       └── __init__.py
│   ├── uploads/                    # Uploaded PDFs/images (organized by UUID)
│   │   └── *_pages/               # Extracted pages per submission
│   └── outputs/                    # Generated PDF reports
│
├── frontend/
│   ├── package.json               # React + Vite dependencies
│   ├── vite.config.js            # Vite configuration
│   ├── index.html                # Entry HTML
│   ├── src/
│   │   ├── main.jsx              # React entry
│   │   ├── App.jsx               # Main router component (4 pages)
│   │   ├── api.js                # Axios API client
│   │   ├── index.css             # Global styles
│   │   ├── pages/
│   │   │   ├── LandingPage.jsx   # Home page
│   │   │   ├── TeacherPage.jsx   # Single answer evaluation
│   │   │   ├── BatchPage.jsx     # Batch CSV processing
│   │   │   └── StudentPage.jsx   # Student submission interface
│   │   └── components/
│   │       └── ResultsPanel.jsx  # Display evaluation results
│   └── public/
│
└── CODEBASE_CONTEXT.md           # This file
```

---

## Backend - FastAPI API

### Server Configuration
- **Host**: 0.0.0.0
- **Port**: 8000
- **Reload**: True (development mode)
- **Title**: EvalAI
- **CORS**: Enabled for all origins (`allow_origins=["*"]`)

### Startup Process
1. **Lifespan Context Manager** triggers on app start
2. **Model Preloading** (`model_preloader.py`):
   - Small models (embedding, factcheck) load in parallel threads
   - Large models (reasoning, feedback, vision) load sequentially to avoid VRAM collision
   - 10-minute keep-alive to prevent unload

### API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/kappa` | Calculate Cohen's Kappa inter-rater agreement |
| `POST` | `/api/parse-rubric` | Parse rubric PDF → extract questions/structure |
| `POST` | `/api/evaluate-pdf` | Evaluate full answer sheet PDF → generates report |
| `POST` | `/api/evaluate` | Evaluate individual questions (see routes.py for details) |
| `GET` | `/report/{job_id}` | Download generated PDF report |

### Request/Response Patterns

**Evaluate PDF Endpoint** (`/api/evaluate-pdf`):
```python
# Request (multipart/form-data)
├── answer_sheet: UploadFile (PDF/JPG/PNG)
├── question_paper: UploadFile (PDF)
└── total_marks: int (Form, default=100)

# Response
{
  "job_id": "abc12345",
  "total_score": 78,
  "total_marks": 100,
  "percentage": 78.0,
  "extracted_text": "...",
  "questions_found": [...],
  "results": [{...}],
  "pdf_report": "/report/abc12345"
}
```

---

## Evaluation Pipeline (Core Logic)

### Handler: `backend/app/agents/router.py`

Main orchestrator function: `evaluate_answer(question, student_answer, model_answer, max_marks, rubric, has_diagram, ...)`

**Pipeline Steps**:

1. **Answer Type Detection** (`detect_answer_type`)
   - Short answer: ≤30 words
   - Long answer: >30 words

2. **Text Answer Evaluation**
   - **Short answers**: `similarity_agent.evaluate_short_answer()`
     - Uses cosine similarity (embeddings)
     - Output: similarity score
   - **Long answers**: `reasoning_agent.evaluate_long_answer()`
     - Uses LLM chain-of-thought reasoning
     - Output: score, concepts_present, concepts_missing, justification

3. **Fact-Checking** (Long answers only)
   - `factcheck_agent.verify_facts()`
   - Returns: verdict (PASS/FAIL), issues list, confidence
   - Penalty: If FAIL and score > 50% of max, reduce by 15%

4. **Diagram Evaluation** (If has_diagram=True)
   - `diagram_agent.evaluate_diagram()`
   - Uses vision model on image_path
   - Separate scoring merged with text score

5. **Feedback Generation**
   - `feedback_agent.generate_feedback()`
   - 3-4 sentence constructive comments

6. **Result Assembly**
   - Returns: score, max_marks, percentage, concepts, feedback, metadata

### ML Models Used (Ollama)

All models accessed via `ollama_client.chat(model_name, prompt)`

| Model Name | Purpose | Size | Notes |
|------------|---------|------|-------|
| `richardyoung/olmocr2:7b-q8` | HTR (Handwriting) | 7B | Quantized |
| `minicpm-v:latest` | Vision (Diagrams) | Multi-modal | Image analysis |
| `deepseek-r1-local` | Reasoning (Long answers) | Large | Chain-of-thought |
| `llama3.1:8b` | Feedback generation | 8B | Constructive comments |
| `granite3-guardian:2b` | Factuality check | 2B | Small & fast |
| `nomic-embed-text` | Embeddings (Short answers) | Fast | Cosine similarity |

**Model Configuration**:
- Base URL: `http://127.0.0.1:11434` (default, via `OLLAMA_BASE_URL` env var)
- Keep-alive: 10 minutes (prevent unload)
- Stream: False (wait for full response)

---

## Frontend - React + Vite

### Pages & Navigation

**Route Structure** (in `App.jsx`):
```
/                → LandingPage (home)
/teacher         → TeacherPage (single evaluation)
/batch           → BatchPage (batch processing)
/student         → StudentPage (submission)
```

### Key Components

- **App.jsx**: Main router, sticky nav bar with brand and page links
- **LandingPage.jsx**: Landing/home view
- **TeacherPage.jsx**: Upload answer sheet + question paper → single eval
- **BatchPage.jsx**: Upload CSV batch → process multiple at once
- **StudentPage.jsx**: Student submission interface
- **ResultsPanel.jsx**: Display evaluation results (scores, feedback, PDF link)

### Dependencies
- `react@19.2.4` - UI framework
- `react-router-dom@7.13.1` - Client-side routing
- `axios@1.13.6` - HTTP client
- `react-dropzone@15.0.0` - File upload zones
- `react-hot-toast@2.6.0` - Toast notifications
- `lucide-react@0.577.0` - Icons

### API Client

**File**: `src/api.js`
- Axios instance pointing to `http://localhost:8000/api`
- Handles multipart/form-data for file uploads
- Used by all page components

### Styling
- Global: `index.css`
- Component styles: Inline `style` objects (dark theme, blue/purple gradients)
- Icons: Lucide React (FileText, Upload, Home, Users, etc.)

---

## Environment Configuration

**File**: `backend/app/config.py`

Reads from `.env` file (or uses defaults):

```python
OLLAMA_BASE_URL = "http://127.0.0.1:11434"  # Ollama server URL

# Models
HTR_MODEL = "richardyoung/olmocr2:7b-q8"
VISION_MODEL = "minicpm-v:latest"
REASONING_MODEL = "deepseek-r1-local"
EMBEDDING_MODEL = "nomic-embed-text"
FACTCHECK_MODEL = "granite3-guardian:2b"
FEEDBACK_MODEL = "llama3.1:8b"

# Paths
UPLOAD_DIR = "uploads"            # Store uploaded files
OUTPUT_DIR = "outputs"            # Store generated reports
```

**Setup**: Copy `.env.example` to `.env` and customize if needed.

---

## Important Patterns & Conventions

### Job IDs
- Generated as 8-character UUIDs: `str(uuid.uuid4())[:8]`
- Used to organize uploads and outputs
- Returned to frontend for tracking

### File Organization
- Uploads stored in: `uploads/{job_id}_*.pdf` or `uploads/{job_id}.jpg`
- PDF pages extracted to: `uploads/{job_id}_pages/`
- Reports saved to: `outputs/report_{job_id}.pdf`

### Response Format
- All API responses are JSON
- Error responses: `{"detail": "error message"}` (via HTTPException)
- Success responses: `{"status": "ok", ...}`

### Concurrency
- Large model preloading: Sequential (avoid VRAM collision)
- Small model preloading: Parallel threads
- API requests: Handled by FastAPI async (uvicorn workers)

### Error Handling
- File validation on upload (PDF/image only)
- HTTPException for client errors (400, 500)
- Graceful fallbacks for unavailable models

---

## How to Run

### Backend
```bash
cd backend
pip install -r requirements.txt
# Ensure Ollama is running on localhost:11434
python main.py
# Server on http://localhost:8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# Dev server on http://localhost:3000
```

### Ollama Setup
```bash
ollama serve  # Start Ollama on port 11434
ullamafetch pull richardyoung/olmocr2:7b-q8  # Pull required models
```

---

## Data Files & Workflows

### Handwritten Answer Evaluation Workflow
1. Teacher uploads answer sheet (PDF/image) + question paper PDF
2. Backend extracts handwritten text (HTR)
3. Normalizes answer text
4. Compares against model answer using appropriate method
5. Returns scores, feedback, and PDF report

### Batch Processing Workflow
1. Upload CSV with columns: `question`, `student_answer`, `model_answer`, `max_marks`
2. Backend processes each row
3. Generates CSV output with scores, feedback, metadata
4. Returns download link

### Rubric Parsing Workflow
1. Upload rubric PDF
2. Extract text from PDF
3. Parse structure with AI (identify questions, point values)
4. Return structured question list

---

## Common Issues & Solutions

- **Models not loading**: Check Ollama is running, models are pulled
- **VRAM issues**: Reduce batch size, use smaller models
- **File upload fails**: Ensure uploads/ directory is writable
- **PDF generation fails**: Check pdf_generator.py dependencies
- **CORS errors**: Already enabled in main.py, check frontend URL

---

## Key Files for Different Tasks

| Task | Primary File |
|------|-------------|
| Add new evaluation method | `backend/app/agents/router.py` (add agent module) |
| Add new API endpoint | `backend/app/api/routes.py` |
| Change ML model | `backend/app/config.py` (env vars) |
| Modify frontend page | `frontend/src/pages/*.jsx` |
| Adjust scoring logic | `backend/app/agents/reasoning_agent.py` |
| Change styling | `frontend/src/index.css` or component style objects |

---

## Notes for LLM Context

- This is a **full-stack application** with Python backend and JavaScript frontend
- **ML pipeline is key**: Most logic in `backend/app/agents/`
- **Ollama integration**: All AI inference via HTTP to Ollama
- **PDF handling**: Critical for input/output
- **Async/await**: Used in FastAPI routes, not in core agents (mostly sync)
- **Error propagation**: HTTPException for client errors, logs for debugging
