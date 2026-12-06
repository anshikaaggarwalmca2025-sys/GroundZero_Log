# GroundZero Log — Field Comms & Incident Logbook

A full-stack tactical field incident and SITREP tracking web application built with **Python (Flask)**, **SQLite**, **Jinja2**, **HTML5**, and **CSS3**.

## Key Features
- **Full CRUD Incident Lifecycle**: Create, inspect, update, and delete field incident reports with relational cascade cleanup.
- **Immutable Audit Trail**: Automatically logs every status change, severity escalation, and field note update with timestamps.
- **Command Dashboard & Analytics**: Real-time summary KPIs and interactive visualizations breaking down incidents by severity, status, and category.
- **Search & Multi-Filter Engine**: Instant keyword search combined with severity, status, and category filtering.
- **Filtered CSV Export**: One-click export of active or filtered incident logs for external reporting.

## Tech Stack
- **Backend**: Python 3, Flask, SQLite3
- **Frontend**: HTML5, CSS3, Jinja2, JavaScript

## Screenshots

### Command Dashboard & Filters
![Command Dashboard](screenshots/dashboard.png)

### Incident Detail & Audit Trail
![Incident Detail & Audit Trail](screenshots/incident-detail.png)

### New Incident Report
![New Incident Report](screenshots/new-report.png)

## Local Setup
```bash
git clone https://github.com/anshikaaggarwalmca2025-sys/GroundZero_Log.git
cd GroundZero_Log
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
