# QueueLess – Smart Queue Management System for Clinics
## Screenshots

| Admin dashboard | Analytics |
|---|---|
| ![Dashboard](screenshots/dashboard.png) | ![Analytics](screenshots/analytics.png) |

| Patient's live token | Waiting-room TV display |
|---|---|
| ![Patient token](screenshots/patient-token.png) | ![TV display](screenshots/tv-display.png) |## Screenshots

| Admin dashboard | Analytics |
|---|---|
| ![Dashboard](screenshots/dashboard.png) | ![Analytics](screenshots/analytics.png) |

| Patient's live token | Waiting-room TV display |
|---|---|
| ![Patient token](screenshots/patient-token.png) | ![TV display](screenshots/tv-display.png) |

Patients scan a QR code at the clinic, get a **digital token**, and track their turn **live on their phone**, so they don't have to sit in a crowded waiting room. Clinic staff control the queue from a dashboard, a TV screen shows "Now Serving", and an analytics page shows how the clinic is doing.

**UI:** modern dark theme (teal + indigo accents), responsive for phones.

**Tech stack:** Python · FastAPI · Flask · SQL (SQLite / PostgreSQL via SQLAlchemy) · React (Vite) · Recharts · JWT · Pytest

```
 React (5173)  ──HTTP/JSON──►  FastAPI main backend (8000)  ──HTTP──►  Flask microservice (5001)
                                       │                                 • QR code generation
                                       ▼                                 • Wait-time estimation
                                 SQL database (SQLite)
```

---

## 1. Install these first (one time only)

| Software | Version | Download |
|---|---|---|
| Python | 3.11, 3.12 or 3.13 | https://www.python.org/downloads/ (tick **"Add python.exe to PATH"** while installing) |
| Node.js | 22 LTS (or 20.19+) | https://nodejs.org/ |

Check them in **CMD**:

```cmd
python --version
node --version
npm --version
```

---

## 2. Project setup (one time only)

Unzip the project, e.g. to `C:\Projects\queueless`. You will set up **3 parts**, each in its own folder.

### 2a. Backend (FastAPI)

```cmd
cd C:\Projects\queueless\backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python seed.py
```

`python seed.py` creates the database with demo data and prints the demo login.

### 2b. Flask microservice

Open a **new** CMD window:

```cmd
cd C:\Projects\queueless\flask_service
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2c. Frontend (React)

Open a **new** CMD window:

```cmd
cd C:\Projects\queueless\frontend
npm install
copy .env.example .env
```

---

## 3. Run the project (every time)

You need **3 CMD windows open at the same time**.

**CMD window 1 – FastAPI backend**
```cmd
cd C:\Projects\queueless\backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

**CMD window 2 – Flask microservice**
```cmd
cd C:\Projects\queueless\flask_service
venv\Scripts\activate
python app.py
```

**CMD window 3 – React frontend**
```cmd
cd C:\Projects\queueless\frontend
npm run dev
```

Now open:

| What | URL |
|---|---|
| **App (admin login)** | http://localhost:5173 |
| Demo login | `demo@queueless.com` / `demo1234` |
| Patient "join queue" page | http://localhost:5173/join/1 |
| Waiting-room TV display | http://localhost:5173/display/1 |
| **API docs (Swagger)** | http://127.0.0.1:8000/docs |
| Flask health check | http://127.0.0.1:5001/health |

To stop a server, press **Ctrl + C** in its window.

---

## 4. Run the tests

```cmd
cd C:\Projects\queueless\backend
venv\Scripts\activate
pytest -v
```
```cmd
cd C:\Projects\queueless\flask_service
venv\Scripts\activate
pytest -v
```

---

## 5. Demo on your phone (optional, great for interviews)

Your phone and laptop must be on the **same Wi-Fi**.

1. Find your laptop's IP: run `ipconfig` in CMD and look for **IPv4 Address** (e.g. `192.168.1.5`).
2. In `backend\.env` set: `FRONTEND_URL=http://192.168.1.5:5173`
3. In `frontend\.env` set: `VITE_API_URL=http://192.168.1.5:8000`
4. Start the backend with: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
5. Restart the frontend (`npm run dev`). Scan the QR code on the dashboard with your phone.

If Windows Firewall asks, click **Allow access**.

---

## 6. Common problems

| Problem | Fix |
|---|---|
| `'python' is not recognized` | Reinstall Python and tick "Add python.exe to PATH" |
| `venv\Scripts\activate` blocked | You're in PowerShell. Use CMD, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| "Cannot reach the server" in the app | The FastAPI window (CMD 1) is not running |
| QR code says "service offline" | The Flask window (CMD 2) is not running. The app still works (wait times use a fallback) |
| Port already in use | Close the old CMD window running that server, or restart the PC |
| Want fresh demo data | Run `python seed.py` again in the backend folder |

---

## 7. Switching to PostgreSQL (optional)

1. `pip install psycopg2-binary`
2. In `backend\.env`: `DATABASE_URL=postgresql://user:password@localhost:5432/queueless`
3. Run `python seed.py`

No code changes are needed, because SQLAlchemy handles the differences.

---

## 8. Project structure

```
queueless/
├── backend/                  FastAPI main backend
│   ├── app/
│   │   ├── main.py           creates the app, CORS, includes routers
│   │   ├── config.py         settings from .env
│   │   ├── database.py       SQLAlchemy engine + session
│   │   ├── models.py         database tables
│   │   ├── schemas.py        request/response validation (Pydantic)
│   │   ├── security.py       password hashing + JWT
│   │   ├── routers/          API endpoints (auth, doctors, queue, public, stats)
│   │   └── services/         business logic + Flask client
│   ├── tests/test_api.py     automated tests
│   └── seed.py               demo data
├── flask_service/            Flask microservice (QR + wait estimate)
│   ├── app.py
│   └── test_app.py
├── frontend/                 React app
│   └── src/
│       ├── api.js            Axios setup + JWT interceptor
│       ├── usePolling.js     custom hook for live updates
│       ├── components/       Navbar, ProtectedRoute
│       └── pages/            Login, Dashboard, Doctors, Analytics, JoinQueue, TokenStatus, Display
├── README.md
└── INTERVIEW_GUIDE.md        how to explain this project in interviews
```
