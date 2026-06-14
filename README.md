# Clinical Documentation Intelligence System (CDIS)

CDIS is a production-ready, full-stack healthcare AI application designed to evaluate the quality of medical transcription records, identify clinical information gaps, and predict diagnostic documentation-related risks. The core intelligence layer is driven by machine learning (scikit-learn, XGBoost, and LightGBM), supported by clinical NLP for entity extraction and local LLMs (via Ollama) for generating context-rich recommendations.

---

## 🛠️ System Architecture & Workflow

```
                        Medical Transcript Dictation Text
                                       ↓
                           [Module 1: Clinical NLP]
                      (spaCy matcher & Named Entity extraction)
                                       ↓
                 [Module 3: Weak-Supervision Label Generation]
                    (Dynamic Template Expected Field Audits)
                   /                   |                   \
                  ↓                    ↓                    ↓
       [ML Model 1: Quality]   [ML Model 2: Gaps]   [ML Model 3: Risk]
       (XGBoost Regressor)  (Multi-label Classifier) (XGBoost Classifier)
                  \                    |                   /
                   \                   ↓                  /
                    →      [Module 4: SHAP Explanations]  ←
                                       ↓
                        [Module 5: Ollama Recommender]
                          (Llama3 context generation)
                                       ↓
                           [Module 6: React UI]
```

---

## 📁 Repository Structure

```
Clinical-doc-intel/
├── backend/
│   ├── app/
│   │   ├── core/               # DB connection, security, settings config
│   │   ├── models/             # SQLAlchemy tables, Pydantic schemas
│   │   ├── routers/            # Auth, Transcript analyze, Analytics endpoints
│   │   ├── services/           # NLP parsing, ML pipelines, SHAP, Ollama client
│   │   └── main.py             # FastAPI bootstrap
│   ├── scripts/
│   │   ├── download_datasets.py # Preprocesses MTSamples & synthesizes records
│   │   ├── train_models.py     # Multi-algorithm ML benchmark & training
│   │   └── seed_db.py          # Seeds default clinicians and sample audits
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/         # Workspace, History logs, Metrics panels
│   │   ├── context/            # React AuthContext JWT state manager
│   │   ├── services/           # Axios instance with auth interceptor
│   │   ├── App.tsx             # Navigation controller
│   │   ├── index.css           # Glassmorphism & clinical Tailwind stylesheets
│   │   └── main.tsx            # Vite mount
│   ├── index.html
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔬 Core AI & Intelligence Modules

### 1. Medical NLP Engine
Extracts clinical concepts using a fast, rule-based spaCy dictionary parser combined with regex patterns. It isolates:
- **Symptoms** (e.g. chest pain, fever, chills, cough)
- **Diseases** (e.g. hypertension, stroke, diabetes)
- **Medications** (e.g. aspirin, nitroglycerin)
- **Details**: Duration, severity, radiation path, body temp.

### 2. Clinical Documentation Knowledge Base
Applies expected template rules based on symptoms:
- *Chest Pain* requires: duration, severity, radiation, associated symptoms, trigger factors, medical history.
- *Fever* requires: duration, temperature, associated symptoms, travel history, medication history.

### 3. Machine Learning Pipelines
- **Model 1 (Quality Regressor)**: Fits an ensemble (comparing XGBoost, LightGBM, and Random Forest) on text TF-IDF + metadata features to predict a quality score (0-100).
- **Model 2 (Gap Multi-Label Classifier)**: Evaluates the transcript to predict which fields are missing, outputting a binary indicator and probability confidence score.
- **Model 3 (Diagnostic Risk Classifier)**: Learns documentation-related risk levels (Low, Moderate, High) using an XGBoost classifier, escalating risk when critical symptoms (e.g. Chest Pain, Stroke) are missing key diagnostic anchors.

### 4. Explainable AI (SHAP)
Uses SHAP (SHapley Additive exPlanations) to decompose risk predictions, returning the exact impact of each feature (e.g. `+22% due to Missing Symptom Duration`) to render interactive waterfall charts on the clinician's dashboard.

### 5. Ollama Recommendation Engine
Queries a local Ollama endpoint (running `llama3`) to compile structured documentation reports, showing critical gaps and next-step questioning strategies, without making diagnoses.

---

## 🚀 Deployment Guide

### Option A: Run via Docker Compose (Recommended)

1. Make sure **Docker** and **Ollama** are running on your macOS host system.
2. Pre-download the Ollama model:
   ```bash
   ollama pull llama3
   ```
3. Run the complete stack from the root directory:
   ```bash
   docker-compose up --build
   ```
4. Access the platforms:
   - **React Frontend**: [http://localhost](http://localhost)
   - **FastAPI Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

### Option B: Run Locally (Development Setup)

#### 1. Backend Setup
1. Create a virtual environment and activate it:
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run preprocessing and model training:
   ```bash
   python scripts/download_datasets.py
   python scripts/train_models.py
   ```
4. Seed the database (creates local SQLite `cdis.db` and default login credentials):
   ```bash
   python scripts/seed_db.py
   ```
5. Launch the FastAPI server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

#### 2. Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Launch the Vite development server:
   ```bash
   npm run dev
   ```
4. Access the application on [http://localhost:5173](http://localhost:5173).

---

## 🔑 Seeding Credentials

Sign in with the following default accounts created during database seeding:

- **Clinician Account**:
  - **Email**: `clinician@cdis.ai`
  - **Password**: `ClinicianPass123!`
- **Administrator Account**:
  - **Email**: `admin@cdis.ai`
  - **Password**: `AdminPass123!`
