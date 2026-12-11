# KAINWISE

KAINWISE is a mobile-friendly household food inventory MVP for recording groceries, package dates, leftovers, shopping needs, and estimated food waste.

## Features

- Account registration and login
- Personal household setup
- Add, consume, prioritize, and remove food items
- User-entered purchase and package/best-before dates
- Use-First view
- Leftover tracking
- Shopping checklist
- Waste cost summary
- SQLite database persistence

This prototype is an organization and reminder tool. It does not determine whether food is safe to eat.

## Technology

- Python 3.11+
- Flask
- SQLite
- HTML, CSS, and Jinja templates

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/adrianmanangan3-hash/KAINWISE-Entrepreneurial-Mind-MVP.git
cd KAINWISE-Entrepreneurial-Mind-MVP
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS/Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

### 3. Initialize or seed the database

The application creates `kainwise.db` automatically on first run.

To reset and load a demonstration household:

```bash
python seed.py
```

Demo credentials:

- Email: `demo@kainwise.ph`
- Password: `demo123`

### 4. Start the app

```bash
python app.py
```

Open `http://localhost:5000`.

## Database

The SQLite database file is `kainwise.db`. The schema is documented in `schema.sql`.

Tables include:

- `users`
- `households`
- `household_members`
- `food_items`
- `leftovers`
- `shopping_items`
- `waste_records`

For an explicit database initialization:

```bash
flask --app app init-db
```

The repository includes a ready-to-run demo SQLite database (`kainwise.db`) plus the source schema (`schema.sql`). You can reset it at any time with `python seed.py`.

## Environment variables

- `PORT`: HTTP port, defaults to `5000`
- `KAINWISE_DATABASE`: optional custom SQLite path
- `KAINWISE_SECRET_KEY`: Flask session secret; set a random value in deployment

## Production note

Before publishing publicly:

1. Set a strong `KAINWISE_SECRET_KEY`.
2. Disable Flask debug mode.
3. Configure backups for the SQLite file.
4. Use HTTPS.
