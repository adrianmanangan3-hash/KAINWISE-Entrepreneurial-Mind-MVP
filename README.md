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

Open `http://localhost:5001`.

## Run from VS Code and test on Android

This project is a responsive Flask website, not a native Android APK. You can use
the same running app in a desktop browser and in Chrome inside the Android emulator.

1. Open this project folder in VS Code and make sure its `.venv` has the
   dependencies installed.
2. Make sure the Android CLI and a `medium_phone` virtual device are installed.
   Choose **Terminal > Run Task > KAINWISE: Run web + emulator**. This starts
   Flask on port `5001` and launches that emulator. You can also start either
   task separately from **Terminal > Run Task**.
3. Open the desktop version at `http://127.0.0.1:5001`.
4. In Chrome inside the emulator, open `http://10.0.2.2:5001`. The `10.0.2.2`
   address lets the Android emulator reach the development server on your PC.
5. To sign in to the seeded demo account, use `demo@kainwise.ph` and
   `demo123`.

If Android reports the emulator as `unauthorized`, unlock the emulator and
approve its **Allow USB debugging?** prompt before trying again.

The workspace recommends the **Android iOS Emulator** VS Code extension. After
installing it, configure its Android emulator path in your VS Code **User
Settings > Extensions > Emulator Configuration**, then use the Emulator icon or
Command Palette to start `medium_phone` from VS Code. Keep this SDK path in your
personal settings rather than the shared workspace because it varies by
computer. The Android emulator itself opens in its own native window; the
extension lets you launch and manage it from VS Code, but does not embed the
device screen inside the editor. To preview the web page in VS Code, use the
built-in **Simple Browser** and enter `http://127.0.0.1:5001`.

Stop the Flask task with `Ctrl+C` in its VS Code terminal when finished.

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

- `PORT`: HTTP port, defaults to `5001`
- `KAINWISE_DATABASE`: optional custom SQLite path
- `KAINWISE_SECRET_KEY`: Flask session secret; set a random value in deployment

## Production note

Before publishing publicly:

1. Set a strong `KAINWISE_SECRET_KEY`.
2. Disable Flask debug mode.
3. Configure backups for the SQLite file.
4. Use HTTPS.
