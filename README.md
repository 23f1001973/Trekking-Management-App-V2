# Trekking-Management-App-V2
web application that allows Admin, Trek Staff, and Users (Trekkers) to interact with the system based on their roles.

# project statemet link: 
https://docs.google.com/document/d/e/2PACX-1vSabfvSRC1BvxC5eNhzzj6PqBg1ATKq9nH_s_fVwOrG84-JNETkFkwienTgnmoAMSZZT9zsHdNwis4Y/pub

# milestones document link:
https://docs.google.com/document/d/e/2PACX-1vTMf0j9016-ZTK_CKxMDRVVqqYWdcNgx9XzsIQ4ZY0YFFeQyKYBTaIePVc-LDhhfpLw9F0_QaUA6B_A/pub

# viva prep documents:
https://docs.google.com/document/d/e/2PACX-1vTaa0fYHrRdsuQnHfWwXMFm-OBPZo53Yj1ppBFHyj2HTPVSPLTJyidgWCx8pq2HFLSBlWZBePTRcP9u/pub

## Tech Stack
- Backend: Flask, Flask-SQLAlchemy, Flask-Security/JWT (for auth)
- Frontend: VueJS, Bootstrap
- Task Queue: Celery
- Message Broker / Cache: Redis
- Database: SQLite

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

### 9. Start the Celery worker

Open a new terminal in VS Code, then activate the virtual environment
again:

```bash
source .venv/bin/activate
```

```bash
celery -A app.celery worker --loglevel=info
```

### 10. Start Celery beat (if periodic/scheduled tasks are used)

Open another new terminal in VS Code, then activate the virtual
environment again:

```bash
source .venv/bin/activate
```

```bash
celery -A app.celery beat --loglevel=info
```

### 11. Run the Flask app

Open another new terminal in VS Code, then activate the virtual
environment again:

```bash
source .venv/bin/activate
```

```bash
flask run
```

### 12. Open the app in a browser

On Windows, navigate to:

```
http://127.0.0.1:5000
```