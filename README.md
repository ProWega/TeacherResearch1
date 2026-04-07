# EduFieldSim VSCode Starter

Стартовый монорепозиторий для переноса проекта в VSCode.

## Структура

- `backend/` — FastAPI API + simulation core
- `frontend/` — Vite React интерфейс Scenario Builder
- `docs/` — заметки по модели

## Быстрый старт

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

В новом терминале:

```bash
cd frontend
npm install
npm run dev
```

Открой:
- Frontend: `http://localhost:5173`
- Backend docs: `http://localhost:8000/docs`

## Что уже есть

- минимальный simulation core EduFieldSim;
- схема `ScenarioConfig`;
- endpoint `POST /runs`;
- базовый Scenario Builder;
- JSON preview и отправка сценария на backend.

## Что логично делать дальше

1. агрегирование multiple runs;
2. Results Dashboard с графиками;
3. сохранение сценариев;
4. экспорт CSV/JSON;
5. более богатая ролевая и сетевая логика.
