#!/bin/bash

# Navigate to the directory where this script is located
cd "$(dirname "$0")"
echo "=== CDIS: Clinical Documentation Intelligence System ==="

# Check if Docker is running
if command -v docker &> /dev/null && docker info &> /dev/null; then
    echo "[+] Docker detected and running. Launching containerized stack..."
    docker compose up --build
    exit 0
fi

echo "[-] Docker is not running or not installed. Attempting local python setup..."

# Check python
if ! command -v python3 &> /dev/null; then
    echo "[!] Error: python3 is required but not installed."
    exit 1
fi

# Setup backend venv
echo "[+] Setting up Python virtual environment..."
cd backend
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

source venv/bin/activate

echo "[+] Installing backend requirements (pg8000 fallback enabled)..."
pip install -r requirements.txt

# Run dataset download, training, and database seeding
echo "[+] Preprocessing datasets and training ML models..."
python scripts/download_datasets.py
python scripts/train_models.py

echo "[+] Seeding database tables..."
python scripts/seed_db.py

echo "[+] Starting FastAPI Backend in background on port 8000..."
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!

# Setup frontend
echo "[+] Starting Frontend React Server..."
cd ../frontend
if [ ! -d "node_modules" ]; then
    if command -v npm &> /dev/null; then
        npm install
    else
        echo "[!] Error: npm (Node.js) is required for local frontend setup."
        kill $BACKEND_PID
        exit 1
      fi
fi

npm run dev &
FRONTEND_PID=$!

echo "======================================================"
echo "[+] CDIS is launching!"
echo "    - FastAPI Backend PID: $BACKEND_PID (Logs: backend/backend.log)"
echo "    - React Frontend PID: $FRONTEND_PID"
echo "    - Access UI: http://localhost:5173"
echo "======================================================"
echo "Press Ctrl+C to stop all local servers."

# Keep script running and capture exit signal to stop background servers
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait
