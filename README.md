# WasteSnap

A community waste-reporting app built with Flask and MongoDB Atlas.

- **Citizens** report waste problems with a photo and follow their progress.
- **Admins** verify reports, assign them to workers, and resolve finished jobs.
- **Workers** start their assigned tasks and upload a photo of the fixed issue.
- **Companies** are contractors: the admin creates a payment for a company after a complaint is resolved, and the company sees its payments.

```
Submitted -> Verified -> Assigned -> In Progress -> Resolved
(citizen)    (admin)     (admin)      (worker)       (admin, after the worker's photo)
```

Payments are records only (pending -> paid). No real money moves.

## Project layout

```
backend/
  app.py            Flask app, home page, role redirect
  config.py         Reads settings from .env
  models.py         MongoDB connection + User class
  db_helpers.py     All database reads and writes
  routes/           auth, complaints, admin, workers, company
  templates/        HTML pages (base.html is the shared layout)
  static/css|js     Styles and scripts
  static/uploads/   Uploaded photos (not committed)
  init_db.py        Creates database indexes (run once)
  create_admin.py / create_worker.py / create_company.py   Make accounts
  seed_demo.py      Demo accounts + sample complaints
```

## Setup (same steps on Windows and Mac)

You need **Python 3.10 or newer** and **git**.

### 1. Get the code

```
git clone <repo-url>
cd Waste-Snap
```

### 2. Create a virtual environment and install packages

**Mac / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

If PowerShell blocks the activate script, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

### 3. Add your settings

Copy `.env.example` to `.env` (in the project root, next to this README):

```
cp .env.example .env          # Mac / Linux
copy .env.example .env        # Windows
```

Then edit `.env`:

- `SECRET_KEY` - any long random text. Generate one with
  `python -c "import secrets; print(secrets.token_hex(32))"`
- `MONGODB_URI` - the Atlas connection string. Ask your teammate for it
  (never commit it or paste it in chat). Each laptop's IP must be allowed
  under **Network Access** in MongoDB Atlas.
- `MONGODB_DATABASE` - the database name. Everyone on the team must use
  the same one to share data.

### 4. Prepare the database (once per database)

```
cd backend
python init_db.py
python seed_demo.py
```

`seed_demo.py` creates one account for every role and three sample
complaints. Log in with these (password for all: `Demo@1234`):

| Role | Email |
|---|---|
| Admin | admin@wastesnap.test |
| Worker | worker@wastesnap.test |
| Company | company@wastesnap.test |
| Citizen | citizen@wastesnap.test |

Use `python create_admin.py`, `create_worker.py` or `create_company.py`
to make real accounts instead. Citizens sign up on the website.

### 5. Run

```
python app.py
```

Open <http://127.0.0.1:5000/>.

## Demo script

1. Log in as the **citizen** and report an issue with a photo.
2. Log in as the **admin**: Verify it, assign it to the worker.
3. Log in as the **worker**: Start work, then upload a photo and mark it done.
4. As the **admin**: Resolve it. Then open **Payments**, pick the company,
   enter an amount, and create the payment.
5. Log in as the **company** to see the pending payment, then as the admin
   mark it as paid.

(Use a private/incognito window per role, or log out between steps.)

## Working together

- Never commit `.env` or uploaded photos - both are in `.gitignore`.
- Photos live in `backend/static/uploads/` on each computer, so a photo
  uploaded on one laptop is not visible on another. The database records
  are shared, the image files are not. For a demo, run the whole flow on
  one machine.
- Pull before you start and push when you finish, to avoid merge conflicts.

## Known limitations (it is a demo)

- No password reset or email verification.
- No CSRF protection on the forms.
- Uploaded photos are served from the static folder.
- Payments are simulated.
