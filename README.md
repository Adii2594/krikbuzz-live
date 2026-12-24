# Krikbuzz Live
Real-time cricket match centre. React + Vite + Tailwind, FastAPI, SQLAlchemy.

## Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # then set JWT_SECRET
uvicorn app.main:app --reload
```

## Frontend
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

App: http://localhost:5173. API docs: http://localhost:8000/docs