# ============================================================================
# PROJECT: GroundZero Log (Field Comms & Incident Logbook)
# FILE:    app.py
# PURPOSE: Initializes SQLite, renders dashboard with search/filters/charts,
#          handles full CRUD (Create, Read, Update, Delete), audit history,
#          and filtered CSV exports.
# ============================================================================

import csv
import io
import os
import sqlite3
from flask import Flask, Response, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.config["SECRET_KEY"] = "groundzero-dev-secret-key"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "groundzero.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database.sql")

ALLOWED_CATEGORIES = ["Comms", "Equipment", "Logistics", "Weather", "Security"]
ALLOWED_SEVERITIES = ["Critical", "High", "Medium", "Low"]
ALLOWED_STATUSES = ["Open", "In Progress", "Resolved"]


def get_db_connection():
    """Open a connection to SQLite with dictionary-like row access and FK enforcement."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Create tables from database.sql and seed sample data only when empty."""
    conn = get_db_connection()
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()

        for statement in schema_sql.split(";"):
            cleaned = statement.strip()
            if cleaned.upper().startswith("CREATE TABLE"):
                conn.execute(cleaned + ";")

        count = conn.execute("SELECT COUNT(*) AS cnt FROM incidents").fetchone()["cnt"]
        if count == 0:
            conn.executescript(
                """
                INSERT INTO incidents (title, unit_callsign, sector, category, severity, status, description, resolution_note)
                VALUES
                    ('Relay Tower #4 Signal Drop', 'Alpha-2', 'Sector North-B', 'Comms', 'Critical', 'Open',
                     'Intermittent VHF signal loss reported along northern ridge patrol route.', NULL),
                    ('Supply Truck Fuel Pump Fault', 'Bravo-1', 'Base Camp East', 'Equipment', 'High', 'In Progress',
                     'Secondary ration truck experiencing fuel pressure drop during loading.', 'Spare pump requested from workshop'),
                    ('Landslide Clearing on Supply Track', 'Charlie-4', 'Valley Route 7', 'Weather', 'Medium', 'Open',
                     'Loose rocks and mud partially blocking single-lane supply track after rain.', NULL),
                    ('Perimeter Sensor #9 False Ping', 'Delta-3', 'South Outpost', 'Security', 'Low', 'Resolved',
                     'Motion sensor triggered by wild mountain goats near outer fence.', 'Sensor sensitivity recalibrated and verified');

                INSERT INTO incident_updates (incident_id, old_status, new_status, note)
                VALUES
                    (2, 'Open', 'In Progress', 'Mechanic assigned; spare pump requested from workshop'),
                    (4, 'Open', 'Resolved', 'Sensor sensitivity recalibrated and verified');
                """
            )
        conn.commit()
    finally:
        conn.close()


def fetch_filtered_incidents(search_q, severity_filter, status_filter, category_filter):
    """Shared SQL query builder for both dashboard view and CSV export."""
    query = "SELECT * FROM incidents WHERE 1=1"
    params = []

    if search_q:
        query += """
            AND (
                title LIKE ?
                OR description LIKE ?
                OR unit_callsign LIKE ?
                OR sector LIKE ?
            )
        """
        like_val = f"%{search_q}%"
        params.extend([like_val, like_val, like_val, like_val])

    if severity_filter in ALLOWED_SEVERITIES:
        query += " AND severity = ?"
        params.append(severity_filter)

    if status_filter in ALLOWED_STATUSES:
        query += " AND status = ?"
        params.append(status_filter)

    if category_filter in ALLOWED_CATEGORIES:
        query += " AND category = ?"
        params.append(category_filter)

    query += " ORDER BY created_at DESC, id DESC"

    conn = get_db_connection()
    try:
        return conn.execute(query, params).fetchall()
    finally:
        conn.close()


@app.route("/")
def index():
    """Fetch incidents (with optional search and filters) and render dashboard."""
    search_q = request.args.get("q", "").strip()
    severity_filter = request.args.get("severity", "").strip()
    status_filter = request.args.get("status", "").strip()
    category_filter = request.args.get("category", "").strip()

    incidents = fetch_filtered_incidents(
        search_q, severity_filter, status_filter, category_filter
    )

    category_counts = {
        cat: sum(1 for row in incidents if row["category"] == cat)
        for cat in ALLOWED_CATEGORIES
    }
    severity_counts = {
        sev: sum(1 for row in incidents if row["severity"] == sev)
        for sev in ALLOWED_SEVERITIES
    }

    return render_template(
        "dashboard.html",
        incidents=incidents,
        category_counts=category_counts,
        severity_counts=severity_counts,
        search_q=search_q,
        severity_filter=severity_filter,
        status_filter=status_filter,
        category_filter=category_filter,
        categories=ALLOWED_CATEGORIES,
        severities=ALLOWED_SEVERITIES,
        statuses=ALLOWED_STATUSES,
    )


@app.route("/export")
def export_csv():
    """Export currently filtered SITREPs as a downloadable CSV file."""
    search_q = request.args.get("q", "").strip()
    severity_filter = request.args.get("severity", "").strip()
    status_filter = request.args.get("status", "").strip()
    category_filter = request.args.get("category", "").strip()

    incidents = fetch_filtered_incidents(
        search_q, severity_filter, status_filter, category_filter
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Title", "Unit Callsign", "Sector", "Category",
        "Severity", "Status", "Description", "Resolution Note",
        "Created At", "Updated At"
    ])

    for row in incidents:
        writer.writerow([
            row["id"],
            row["title"],
            row["unit_callsign"],
            row["sector"],
            row["category"],
            row["severity"],
            row["status"],
            row["description"],
            row["resolution_note"] or "",
            row["created_at"],
            row["updated_at"],
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=groundzero_sitreps.csv"},
    )


@app.route("/new", methods=["GET", "POST"])
def new_report():
    """Display the New SITREP form (GET) and insert a new incident (POST)."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        unit_callsign = request.form.get("unit_callsign", "").strip()
        sector = request.form.get("sector", "").strip()
        category = request.form.get("category", "").strip()
        severity = request.form.get("severity", "").strip()
        status = request.form.get("status", "Open").strip()
        description = request.form.get("description", "").strip()

        if not title or not unit_callsign or not sector or not description:
            flash("Please fill in Title, Unit Callsign, Sector, and Description.", "error")
            return render_template(
                "new_report.html",
                categories=ALLOWED_CATEGORIES,
                severities=ALLOWED_SEVERITIES,
                statuses=ALLOWED_STATUSES,
            )

        if category not in ALLOWED_CATEGORIES:
            category = "Comms"
        if severity not in ALLOWED_SEVERITIES:
            severity = "Medium"
        if status not in ALLOWED_STATUSES:
            status = "Open"

        conn = get_db_connection()
        try:
            cursor = conn.execute(
                """
                INSERT INTO incidents (title, unit_callsign, sector, category, severity, status, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (title, unit_callsign, sector, category, severity, status, description),
            )
            incident_id = cursor.lastrowid

            conn.execute(
                """
                INSERT INTO incident_updates (incident_id, old_status, new_status, note)
                VALUES (?, NULL, ?, ?)
                """,
                (incident_id, status, "Initial SITREP logged"),
            )
            conn.commit()
        finally:
            conn.close()

        flash(f"SITREP #{incident_id} logged successfully.", "success")
        return redirect(url_for("index"))

    return render_template(
        "new_report.html",
        categories=ALLOWED_CATEGORIES,
        severities=ALLOWED_SEVERITIES,
        statuses=ALLOWED_STATUSES,
    )


@app.route("/incident/<int:incident_id>", methods=["GET", "POST"])
def incident_detail(incident_id):
    """View a single SITREP, update its status/resolution note, and view audit history."""
    conn = get_db_connection()
    try:
        incident = conn.execute(
            "SELECT * FROM incidents WHERE id = ?", (incident_id,)
        ).fetchone()

        if incident is None:
            flash(f"SITREP #{incident_id} not found.", "error")
            return redirect(url_for("index"))

        if request.method == "POST":
            new_status = request.form.get("status", incident["status"]).strip()
            resolution_note = request.form.get("resolution_note", "").strip()
            update_note = request.form.get("update_note", "").strip()

            if new_status not in ALLOWED_STATUSES:
                new_status = incident["status"]

            old_status = incident["status"]
            note_to_store = (
                update_note
                or resolution_note
                or f"Status set to {new_status}"
            )

            conn.execute(
                """
                UPDATE incidents
                SET status = ?,
                    resolution_note = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_status, resolution_note or None, incident_id),
            )

            conn.execute(
                """
                INSERT INTO incident_updates (incident_id, old_status, new_status, note)
                VALUES (?, ?, ?, ?)
                """,
                (incident_id, old_status, new_status, note_to_store),
            )
            conn.commit()

            flash(f"SITREP #{incident_id} updated to '{new_status}'.", "success")
            return redirect(url_for("incident_detail", incident_id=incident_id))

        updates = conn.execute(
            """
            SELECT * FROM incident_updates
            WHERE incident_id = ?
            ORDER BY changed_at DESC, id DESC
            """,
            (incident_id,),
        ).fetchall()
    finally:
        conn.close()

    return render_template(
        "incident_detail.html",
        incident=incident,
        updates=updates,
        statuses=ALLOWED_STATUSES,
    )


@app.route("/incident/<int:incident_id>/delete", methods=["POST"])
def delete_incident(incident_id):
    """Delete a SITREP and its audit trail records (cascading delete)."""
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM incident_updates WHERE incident_id = ?", (incident_id,))
        conn.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
        conn.commit()
    finally:
        conn.close()

    flash(f"SITREP #{incident_id} and its audit log were permanently deleted.", "success")
    return redirect(url_for("index"))


init_db()

if __name__ == "__main__":
    app.run(debug=True)