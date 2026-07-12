## Setup Instructions (Run from Zip)

The zip file will be downloaded as `23f1001973.zip` into the Windows
Downloads folder, as per the submission format. Unzipping it produces
the project folder directly: `tms_v2_23f1001973/`.

Follow these steps to move it into WSL, rename it, and run the app.

### 1. Create a projects folder in WSL (if it doesn't already exist)

```bash
mkdir -p ~/projects
cd ~/projects
```

### 2. Copy the zip file from Windows Downloads into WSL

```bash
cp /mnt/c/Users/<your-windows-username>/Downloads/23f1001973.zip ~/projects/
```

### 3. Unzip it inside the projects folder

```bash
cd ~/projects
unzip 23f1001973.zip
```

This will create a folder named `tms_v2_23f1001973/` containing the
project files.

### 4. Rename the extracted folder to `tmsv2/`

This avoids confusion between this demo/test copy and your actual
working project folder on the same machine.

```bash
mv tms_v2_23f1001973 tmsv2
cd tmsv2
```

### 5. Open the project in VS Code

```bash
code .
```

Confirm the bottom-left corner of VS Code shows **"WSL: Ubuntu"** —
this means the editor is correctly connected to the WSL filesystem.

### 6. Create and activate a virtual environment

Open a new terminal inside VS Code (`Ctrl + \``) — this will already
be a WSL bash shell.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 7. Install dependencies

```bash
pip install -r requirements.txt
```

### 8. Install and start Redis server (if not already installed)

```bash
sudo apt update && sudo apt install redis-server -y
```

```bash
redis-server --daemonize yes
```

### 9. Install and start MailHog (fake local SMTP server, for reminder/report emails)

MailHog captures emails locally instead of sending them anywhere real —
view them at http://127.0.0.1:8025 (or http://localhost:8025) while
MailHog is running. No real email account or password is needed.

Install (one-time):

```bash
wget https://github.com/mailhog/MailHog/releases/download/v1.0.1/MailHog_linux_amd64
```

```bash
chmod +x MailHog_linux_amd64
sudo mv MailHog_linux_amd64 /usr/local/bin/MailHog
```

Verify:

```bash
which MailHog
```

### 10. Running the app — 5 processes, each in its own terminal

Every terminal below needs the virtual environment activated first:

```bash
source .venv/bin/activate
```

**Terminal 1 — Redis** (background, one-time per session, no need to
keep a terminal open for this one):

```bash
redis-server --daemonize yes
redis-cli ping
```
Should print `PONG`.

**Terminal 2 — MailHog** (leave running):

```bash
MailHog
```
**Note:** if `http://localhost:8025` doesn't load in the browser (a
WSL2 networking quirk on some machines), run `hostname -I` inside WSL
and use the first IP shown instead, e.g. `http://172.19.181.46:8025`.


**Terminal 3 — Flask app** (leave running):

```bash
python3 app.py
```

**Terminal 4 — Celery worker** (leave running):

```bash
celery -A app.celery worker --loglevel=info
```
Confirm it prints a `[tasks]` section listing `daily_trek_reminders`,
`export_user_csv`, and `monthly_admin_report`.

**Terminal 5 — Celery beat** (leave running):

```bash
celery -A app.celery beat --loglevel=info
```
Handles the *scheduled* runs (daily reminders at 8 AM, monthly report
on the 1st). No visible output most of the time — that's normal.

### 11. Open the app

Browser: **http://127.0.0.1:5000**

### 12. Manually triggering background jobs (for demo purposes)

Waiting for 8 AM or the 1st of the month isn't practical for a live
demo, so Admin can trigger these on demand from a new 6th terminal
(also with `.venv` activated):

Get an admin token:
```bash
curl -X POST http://127.0.0.1:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@tms.local","password":"admin123"}'
```

Trigger daily reminders:
```bash
curl -X POST http://127.0.0.1:5000/api/admin/jobs/trigger-daily-reminders \
  -H "Authorization: Bearer <TOKEN>"
```

Trigger monthly report for a specific month (e.g. July 2026):
```bash
curl -X POST "http://127.0.0.1:5000/api/admin/jobs/trigger-monthly-report?year=2026&month=7" \
  -H "Authorization: Bearer <TOKEN>"
```

Check the Celery worker terminal for task execution logs, and MailHog's
inbox for the actual email.

### 13. Demonstrating Redis caching from the terminal (Milestone 8)

Caching lives in `cache.py`, wired into `app.py`, and used on exactly
one endpoint: `GET /api/admin/dashboard` (see `admin_routes.py`),
cached for 30 seconds. `POST /api/user/bookings` (see `user_routes.py`)
clears the cache immediately after a booking, so the dashboard never
shows stale numbers for long.

All commands below use `redis-cli -n 2`, since the cache lives on
Redis DB 2 (DB 0 and 1 are used by Celery's broker/backend instead —
see `celery_config.py`).

**Step 1 — confirm the cache is empty to start:**
```bash
redis-cli -n 2 keys "*"
```
Should print `(empty array)`.

**Step 2 — populate the cache** by loading the dashboard once, either
in the browser (Admin → Overview tab) or directly via curl:
```bash
curl -X POST http://127.0.0.1:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@tms.local","password":"admin123"}'
```
Copy the `token`, then:
```bash
curl http://127.0.0.1:5000/api/admin/dashboard \
  -H "Authorization: Bearer <TOKEN>"
```

**Step 3 — confirm a key now exists:**
```bash
redis-cli -n 2 keys "*"
```
Should show one key, e.g. `flask_cache_view//api/admin/dashboard`.

**Step 4 — check its remaining lifetime** (copy the exact key name
from step 3's output):
```bash
redis-cli -n 2 ttl "flask_cache_view//api/admin/dashboard"
```
Shows a countdown in seconds (up to 30) — run it again a few seconds
later and the number should be lower, proving it's a live, expiring
cache entry.

**Step 5 — prove invalidation works, not just expiry.** Do this
quickly (within the 30s window) so it's clearly not just natural
expiry:

Register/login a trekker and book a trek:
```bash
curl -X POST http://127.0.0.1:5000/api/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@test.com","password":"pw","full_name":"Demo"}'

curl -X POST http://127.0.0.1:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@test.com","password":"pw"}'
```
Copy the trekker's `token`, then book any existing open trek (replace
`<TREK_ID>`):
```bash
curl -X POST http://127.0.0.1:5000/api/user/bookings \
  -H "Authorization: Bearer <TREKKER_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"trek_id": <TREK_ID>}'
```

**Step 6 — immediately check Redis again:**
```bash
redis-cli -n 2 keys "*"
```
Should now be `(empty array)` again — even though the 30s TTL from
step 2 hadn't run out yet. This is the proof: the key disappeared
*because* of the booking (`cache.clear()` firing in `user_routes.py`),
not because time ran out.

**Step 7 — confirm freshness.** Load the dashboard once more (repeat
step 2's curl) — `total_bookings` reflects the new booking immediately,
and a brand new cache key reappears in Redis.