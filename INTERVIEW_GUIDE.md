# QueueLess – Interview Guide

Read this guide 2–3 times **while running the project**. Click every button, then open the file that handles it. That's how this project becomes *yours*.

---

## Part 1 – The 60-second pitch (say this out loud until it feels natural)

> "I built **QueueLess**, a queue management system for clinics. In Indian clinics, patients often wait for hours in crowded rooms without knowing when their turn will come.
>
> With QueueLess, the patient scans a QR code at reception, enters their name and phone number, and gets a digital token. Their phone then shows a live page: who is being served now, how many people are ahead, and an estimated waiting time. So they can wait outside or grab a tea.
>
> The clinic staff have a dashboard where they press **Call Next** to move the queue. There's also a TV display for the waiting room and an analytics page with charts like patients per day and busiest hours.
>
> Technically, the frontend is **React**. The main backend is **FastAPI**, which handles login, the queue and analytics, and stores data in a **SQL** database using SQLAlchemy. I also built a small **Flask microservice** that generates QR codes and calculates wait times. FastAPI calls it over HTTP, and if Flask is down, FastAPI uses a fallback, so the app never breaks. Logins are secured with **JWT** and **bcrypt**, and I wrote automated tests with **pytest**."

---

## Part 2 – The big picture (draw this on a whiteboard)

```
┌──────────────────┐   HTTP + JSON    ┌───────────────────────┐   HTTP + JSON   ┌────────────────────┐
│  React frontend  │ ───────────────► │   FastAPI backend     │ ──────────────► │  Flask microservice│
│  (port 5173)     │ ◄─────────────── │   (port 8000)         │ ◄────────────── │  (port 5001)       │
│                  │                  │                       │                 │                    │
│ • Admin pages    │                  │ • Login (JWT)         │                 │ • /qr  → QR image  │
│ • Patient pages  │                  │ • Doctors CRUD        │                 │ • /estimate → wait │
│ • TV display     │                  │ • Queue logic         │                 │   time             │
└──────────────────┘                  │ • Analytics           │                 └────────────────────┘
                                      └──────────┬────────────┘
                                                 │ SQLAlchemy (ORM)
                                                 ▼
                                      ┌───────────────────────┐
                                      │  SQL database (SQLite)│
                                      │  clinics, doctors,    │
                                      │  tokens               │
                                      └───────────────────────┘
```

**Key rule:** React only talks to FastAPI. FastAPI is the only one that talks to the database and to Flask.

---

## Part 3 – Database design

```
clinics                    doctors                       tokens
─────────────              ─────────────────             ──────────────────────
id (PK)                    id (PK)                       id (PK)
name                       clinic_id (FK → clinics.id)   public_code (unique, random)
email (unique)             name                          doctor_id (FK → doctors.id)
password_hash              specialization                token_number
created_at                 avg_minutes                   patient_name, patient_phone
                           is_active                     status  (waiting/serving/done/skipped)
                                                         created_at, called_at, completed_at
```

- **One clinic → many doctors** (one-to-many, via `clinic_id` foreign key)
- **One doctor → many tokens** (one-to-many, via `doctor_id` foreign key)
- A **clinic** is the admin account (the receptionist logs in as the clinic).
- **`token_number`** is what the patient sees (#1, #2…). It restarts every day for each doctor.
- **`public_code`** is a random code used in the patient's link (`/token/c0e256dd9de9`). I used this instead of the database id so nobody can change the URL to `/token/1`, `/token/2` and see other patients' details.
- **Three timestamps** (`created_at`, `called_at`, `completed_at`) let me calculate:
  - **wait time** = called_at − created_at
  - **consultation time** = completed_at − called_at

**Indexes** are on columns we search often: `email`, `clinic_id`, `doctor_id`, `status`, `created_at`, `public_code`.

---

## Part 4 – How each feature works (step by step)

### 4.1 Login
1. React sends email + password to `POST /api/auth/login`.
2. FastAPI finds the clinic by email and checks the password with **bcrypt** (`security.py → verify_password`).
3. If correct, FastAPI creates a **JWT** containing the clinic id and an expiry time, signed with a secret key.
4. React saves the token in `localStorage`.
5. For every admin request, the **Axios interceptor** in `api.js` adds the header `Authorization: Bearer <token>`.
6. Protected routes use `Depends(get_current_clinic)`, which decodes the token. If it's missing, invalid or expired → **401**. React then logs the user out.

### 4.2 Patient joins the queue
1. The patient scans the QR code, which opens `/join/1` (1 = clinic id).
2. React loads the clinic's doctors from `GET /api/public/clinics/1`.
3. The patient picks a doctor, enters name and phone → `POST /api/public/clinics/1/tokens`.
4. **Pydantic** validates the data (name min 2 chars, phone exactly 10 digits). Bad data → **422** error automatically.
5. FastAPI calculates the next token number: `MAX(token_number)` for that doctor today, plus 1.
6. The token is saved with status `waiting`, and React redirects to `/token/<public_code>`.

### 4.3 Live status page ("real-time")
1. `TokenStatus.jsx` uses my custom hook **`usePolling`**, which calls `GET /api/public/tokens/<code>` **every 5 seconds**.
2. FastAPI calculates:
   - **now serving** = the token with status `serving` for that doctor
   - **people ahead** = waiting tokens with a smaller number + 1 if someone is being served
   - **estimated wait** = asks the Flask service (see 4.5)
3. React re-renders with the new numbers.

### 4.4 Call Next
`POST /api/queue/{doctor_id}/next` → `queue_service.call_next()`:
1. The token currently `serving` → becomes `done`, and `completed_at = now`.
2. The waiting token with the smallest number → becomes `serving`, and `called_at = now`.
3. Save (commit).

Within 5 seconds, every patient's phone and the TV display show the change.

### 4.5 Wait-time estimate (the Flask microservice)
FastAPI sends Flask: `people_ahead`, the doctor's `default_minutes`, and the doctor's last 10 real consultation durations.

Flask (`calculate_wait`):
- If there are **3 or more** recent durations → minutes per patient = **their average** (the doctor's real speed today)
- Otherwise → use the **default minutes** set by the admin
- **wait = people_ahead × minutes per patient**

**Fallback:** if Flask is down or slow (2-second timeout), FastAPI calculates `people_ahead × default_minutes` itself. The response includes `estimate_source` ("flask-service" or "fallback"), so you can show this in Swagger.

### 4.6 QR code
The dashboard calls `GET /api/queue/qr`. FastAPI builds the join link (`FRONTEND_URL/join/<clinic_id>`) and asks Flask `POST /qr` for an image. Flask uses the `qrcode` library, turns the PNG into **base64** text, and returns it. React shows it with `<img src="data:image/png;base64,...">`.

### 4.7 Analytics
`GET /api/stats` runs SQL aggregate queries:
- Today by status → `SELECT status, COUNT(*) ... GROUP BY status`
- Patients per day for the last 7 days → `GROUP BY date(created_at)`
- Busiest hours → `GROUP BY hour of created_at`
- Average wait today → average of (called_at − created_at)

React draws the charts with **Recharts**.

### 4.8 Data isolation between clinics
Every admin query filters by the logged-in clinic's id, e.g. `WHERE doctors.clinic_id = <my clinic>`. If clinic B tries to open clinic A's doctor, it gets **404**. There's an automated test for this (`test_clinic_cannot_see_other_clinics_doctors`).

---

## Part 5 – What each file does

### Backend (`backend/app/`)
| File | One-line explanation |
|---|---|
| `main.py` | Creates the FastAPI app, enables CORS, connects all routers |
| `config.py` | Reads settings (DB URL, JWT secret, URLs) from `.env` |
| `database.py` | Creates the database connection and `get_db()` (one session per request, always closed) |
| `models.py` | The 3 tables as Python classes (SQLAlchemy ORM) |
| `schemas.py` | Pydantic models: what data the API accepts and returns |
| `security.py` | bcrypt password hashing, JWT creation, `get_current_clinic` guard |
| `routers/auth.py` | register, login, me |
| `routers/doctors.py` | doctors CRUD (create, read, update, delete) |
| `routers/queue.py` | admin queue: list, call next, skip, QR |
| `routers/public.py` | patient + TV routes (no login) |
| `routers/stats.py` | analytics queries |
| `services/queue_service.py` | queue logic (next number, people ahead, call next) |
| `services/flask_client.py` | calls Flask, with timeout + fallback |
| `seed.py` | fills the DB with demo data |
| `tests/test_api.py` | 7 automated tests |

### Flask (`flask_service/`)
| File | Explanation |
|---|---|
| `app.py` | `/qr`, `/estimate`, `/health` endpoints |
| `test_app.py` | 4 tests for the estimate logic and QR endpoint |

### Frontend (`frontend/src/`)
| File | Explanation |
|---|---|
| `main.jsx` | Starts React and wraps the app in the router |
| `index.css` | Dark theme: all colours defined once as CSS variables |
| `App.jsx` | All routes (which URL shows which page) |
| `api.js` | Axios instance, adds the JWT automatically, handles 401, readable error messages |
| `usePolling.js` | Custom hook: runs a function every N seconds and cleans up when you leave |
| `components/ProtectedRoute.jsx` | Sends you to login if there's no token |
| `components/Navbar.jsx` | Top menu + logout |
| `pages/Login.jsx` | Login and register in one form |
| `pages/Dashboard.jsx` | Live queue, Call Next, Skip, QR code |
| `pages/Doctors.jsx` | Add / activate / delete doctors |
| `pages/Analytics.jsx` | Stat cards + charts |
| `pages/JoinQueue.jsx` | Patient form after scanning the QR |
| `pages/TokenStatus.jsx` | Patient's live token page |
| `pages/Display.jsx` | TV screen for the waiting room |

---

## Part 6 – Likely interview questions (with simple answers)

### About the project
**1. Why did you build this?**
Long, uncertain waits at clinics are a real everyday problem in India. I wanted to build something a real business could use, not just a to-do app.

**2. What was the hardest part?**
Getting the queue logic right: calculating "people ahead" correctly, restarting token numbers daily, and making sure "Call Next" finishes the current patient and calls the next one in one step. I wrote tests for that flow.

**3. What would you improve with more time?**
- **WebSockets** instead of polling, for instant updates
- **SMS/WhatsApp alerts** when your turn is near
- **Docker** to start all 3 services with one command
- **Alembic** for database migrations
- Deploy it online (e.g. Render / Railway + Vercel)

### FastAPI & Flask
**4. Why FastAPI for the main backend?**
It's fast, gives automatic validation through Pydantic, and generates Swagger docs automatically at `/docs`. Its `Depends` system made adding login protection to routes very clean.

**5. Why did you also use Flask? Why two backends?**
I separated the QR and wait-estimate logic into its own small service, like a **microservice**. It can be changed, restarted or scaled without touching the main app, and if it fails the main app keeps working thanks to the fallback. Flask is lightweight and well suited to a small service like this.

**6. Flask vs FastAPI – what's the difference?**
Flask is older, minimal and synchronous by default; you add validation and docs yourself. FastAPI is newer, supports async, and has built-in validation (Pydantic) and automatic docs.

**7. What happens if the Flask service is down?**
FastAPI calls it with a 2-second timeout. If it fails, FastAPI calculates the estimate itself (people ahead × default minutes), and the QR card shows the link instead of the image. The app never crashes.

**8. What is `Depends` in FastAPI?**
Dependency injection: FastAPI runs a function before the route and passes its result in. I use it for `get_db` (gives a DB session) and `get_current_clinic` (checks the JWT).

**9. What is CORS and why did you need it?**
Browsers block a page from calling an API on a different origin (port 5173 → 8000) unless the API allows it. I added `CORSMiddleware` to allow my React app's URL.

### SQL & database
**10. Why SQL instead of MongoDB?**
My data is relational: clinics have doctors, doctors have tokens. SQL handles relationships, foreign keys and aggregate queries like `COUNT` and `GROUP BY` well.

**11. What is an ORM? Why SQLAlchemy?**
An ORM lets me work with tables as Python classes instead of writing raw SQL everywhere. It also protects against SQL injection and lets me switch from SQLite to PostgreSQL by changing one line in `.env`.

**12. Why SQLite?**
It needs no installation, so anyone can run the project immediately. For production I'd switch to PostgreSQL by just changing `DATABASE_URL`.

**13. What is a foreign key?**
A column that points to another table's primary key, e.g. `tokens.doctor_id → doctors.id`. It links a token to its doctor.

**14. How do you prevent SQL injection?**
SQLAlchemy uses parameterised queries, so user input is never pasted directly into SQL text.

**15. Write a query for "patients per doctor today".**
```sql
SELECT d.name, COUNT(t.id)
FROM tokens t JOIN doctors d ON t.doctor_id = d.id
WHERE DATE(t.created_at) = DATE('now')
GROUP BY d.name;
```

**16. Why did you add indexes?**
To make frequent searches faster, e.g. finding a token by `public_code` or filtering by `status` and `created_at`.

### Security
**17. How are passwords stored?**
As **bcrypt hashes**, never plain text. bcrypt adds a random salt and is deliberately slow, which makes brute-force attacks hard.

**18. What is JWT? How does it work here?**
A signed token containing the clinic id and an expiry time. The server signs it with a secret key. The frontend sends it with each request, and the server verifies the signature, so no session needs to be stored on the server.

**19. Hashing vs encryption?**
Hashing is one-way (you can't get the password back), and it's used for passwords. Encryption is two-way with a key, used when you need the original data back.

**20. Why the same error for wrong email and wrong password?**
So attackers can't find out which emails are registered.

**21. Can a patient see other patients' tokens?**
No. Patient links use a random `public_code`, not the sequential id, so they can't be guessed.

### React
**22. How do the live updates work?**
My custom hook `usePolling` calls the API every 5 seconds with `setInterval` and clears it in the `useEffect` cleanup when the page closes, so there are no memory leaks.

**23. Polling vs WebSockets?**
Polling is simple and reliable and fine for a clinic, where a 5-second delay is OK. WebSockets keep a connection open for instant updates. That's my planned improvement for scale.

**24. How do you protect admin pages in React?**
`ProtectedRoute` checks for a token and redirects to login. Real security is on the backend, though: every admin API checks the JWT, so hiding pages in React is only for user experience.

**25. Why Axios interceptors?**
So I don't repeat the "add token" code in every call. The interceptor also handles 401 globally by logging the user out.

**26. Which hooks did you use?**
`useState` (form data, lists), `useEffect` (load data when a page opens), `useParams` (read the clinic id or code from the URL), `useNavigate` (redirect), plus my custom `usePolling` hook.

### Testing
**26b. How did you build the dark theme?**
All colours are **CSS variables** at the top of `index.css` (background, surfaces, text, teal primary, indigo accent, status colours). Every component uses those variables, so the whole theme can be changed from one place. Status colours stay consistent everywhere: amber = waiting, teal = serving, green = done, grey = skipped.

**27. How did you test it?**
11 automated tests with pytest. Backend tests use a fresh in-memory database for each test and cover login, wrong password, protected routes, phone validation, the full queue flow, data isolation and stats. Flask tests cover the estimate logic and the QR endpoint.

**28. How do the backend tests avoid touching real data?**
I override FastAPI's `get_db` dependency with an in-memory SQLite database.

### Scaling
**29. What if 1,000 clinics use it?**
Switch to PostgreSQL, run multiple FastAPI instances behind a load balancer, move to WebSockets or add caching (e.g. Redis) for the status endpoint, and put everything in Docker.

**30. Two receptionists press "Call Next" at the same time?**
Good question. In this version, the operation runs as one transaction per request. For high concurrency I'd add row locking (`SELECT ... FOR UPDATE` in PostgreSQL) so the same patient can't be called twice.

---

## Part 7 – Live demo script (3 minutes)

1. Open **Swagger** (`/docs`): "These are all my APIs, auto-documented by FastAPI."
2. Log in to the dashboard with the demo account.
3. Show the **Live Queue** and the **QR code**.
4. On your phone (or a second browser window), open the join page, take a token, and show the live status page.
5. Press **Call Next** on the dashboard → within 5 seconds, the phone and the TV display update.
6. Open **Analytics** → "These charts come from SQL GROUP BY queries."
7. *(Bonus)* Stop the Flask window, refresh the patient page → "The estimate still works. FastAPI fell back automatically."

---

## Part 8 – Resume bullet points

**QueueLess – Smart Clinic Queue Management System** | *Python, FastAPI, Flask, SQL, React*
- Built a full-stack queue management system where patients join via **QR code** and track their token, people ahead and estimated wait time **live** on their phone.
- Designed a **REST API in FastAPI** with JWT authentication, bcrypt password hashing, Pydantic validation and a relational **SQL schema** (SQLAlchemy ORM) with per-clinic data isolation.
- Built a separate **Flask microservice** for QR generation and wait-time estimation from recent consultation data, with timeout and fallback handling so the main app keeps working if it's down.
- Developed a **React** admin dashboard (live queue control, analytics charts using SQL aggregations) and a waiting-room display; wrote **11 automated tests** with pytest.

---

## Part 9 – Be honest about these (interviewers respect it)

- "Real-time" is **polling every 5 seconds**, not WebSockets.
- It runs **locally**; it isn't deployed yet.
- The login token is stored in `localStorage`. In production I'd consider httpOnly cookies.
- SQLite is for development; PostgreSQL would be used in production.

If they ask "did you use AI?", answer honestly. Many teams use AI tools today. What matters is that you understand every line, can change it, and can debug it. **Before interviews, try changing something yourself**, for example adding an "age" field for patients or making the polling 3 seconds instead of 5. That proves the project is yours.
