**README — Backend (GED Aéroport)**

**Prerequisites**
- **Python**: 3.10+ installed.
- **PostgreSQL** (optional for production): running if you want to use Postgres.
- **Virtualenv**: recommended to isolate dependencies.

**Setup**
- **Create venv**: create and activate a virtual environment in the workspace root.

```powershell
# from project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

- **Install deps**:

```powershell
pip install -r backend/requirements.txt
```

**Environment**
- **File**: update `backend/.env` with the DB URL and secrets.
- **Example (Postgres)**:

```
DATABASE_URL=postgresql://user:password@localhost:5432/ged_aeroport
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

- **Example (quick test - SQLite)**:

```
DATABASE_URL=sqlite:///./backend_test.db
```

**Initialize Database**
- **Create DB (Postgres)**: run as a DB admin user

```powershell
psql -U postgres -c "CREATE DATABASE ged_aeroport;"
```

- **Create tables** (reads `DATABASE_URL` from environment or `.env`):

```powershell
# option A - run script directly
.\.venv\Scripts\python.exe backend\app\init_db.py

# option B - run as module from backend folder
cd backend
$env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m app.init_db
```

**Run Server**
- **Start** (from project root):

```powershell
# ensure PYTHONPATH so `app` package is importable
$env:PYTHONPATH="backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Open**: API docs available at http://127.0.0.1:8000/docs

**Stop Server**
- **If started in foreground**: press `Ctrl+C` in the terminal that runs Uvicorn.
- **If started as a PowerShell background job** (started with `Start-Job`):

```powershell
# list background jobs and stop the relevant one
Get-Job
Stop-Job -Id <JOB_ID>
```

- **If you started Uvicorn and need to kill the process manually**, find the PID and stop it safely:

```powershell
# find uvicorn/python processes (shows PID and command line)
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn' } | Select-Object ProcessId,CommandLine

# then kill by PID
Stop-Process -Id <PID> -Force
```

- **Quick (less safe) kill all Python processes** (use only if you understand side effects):

```powershell
Get-Process -Name python | Stop-Process -Force
```

Note: prefer `Ctrl+C` when possible; killing processes may terminate other Python services.

**Test Endpoints (examples)**
```powershell
curl http://127.0.0.1:8000/

curl -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email":"test@example.com","password":"secret","full_name":"Test User"}'

curl http://127.0.0.1:8000/documents/
```

**Switching to PostgreSQL**
- Update `backend/.env` to point to your Postgres instance.
- Ensure Postgres accepts connections and the user has privileges.
- Re-run the **Create tables** step and restart the server.

**Troubleshooting**
- **Cannot connect to Postgres**: verify `DATABASE_URL`, user/password, and that Postgres listens on the configured host/port.
- **Unicode errors in password**: URL-encode special characters in the password.
- **Missing Python packages**: re-run `pip install -r backend/requirements.txt` inside the activated venv.

**Where to look**
- App entry: `backend/app/main.py`
- DB config: `backend/app/database.py`
- Init script: `backend/app/init_db.py`

---

If you want, I can: 1) run the Postgres-backed init and start the server here, or 2) create a short PowerShell script to automate these steps.