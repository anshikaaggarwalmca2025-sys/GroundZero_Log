-- ============================================================================
-- PROJECT: GroundZero Log (Field Comms & Incident Logbook)
-- FILE:    database.sql
-- PURPOSE: Defines the SQLite database tables and loads initial sample reports
--          so the dashboard has live data right from the first run.
-- ============================================================================


-- ----------------------------------------------------------------------------
-- TABLE 1: incidents
-- Stores every field report / situation report (SITREP) logged by a unit.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS incidents (
    -- Unique ID for each incident; SQLite auto-increments this number (1, 2, 3...)
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Short headline of what happened (e.g., "Relay Tower #4 Signal Drop")
    title VARCHAR(150) NOT NULL,

    -- Name or radio callsign of the reporting team/unit (e.g., "Alpha-2")
    unit_callsign VARCHAR(60) NOT NULL,

    -- Location, zone, or route where the incident occurred (e.g., "Sector North-B")
    sector VARCHAR(80) NOT NULL,

    -- Type of incident; CHECK restricts values only to these 5 allowed options
    category VARCHAR(40) NOT NULL CHECK (
        category IN ('Comms', 'Equipment', 'Logistics', 'Weather', 'Security')
    ),

    -- Urgency level; CHECK ensures only valid severity labels are stored
    severity VARCHAR(20) NOT NULL CHECK (
        severity IN ('Critical', 'High', 'Medium', 'Low')
    ),

    -- Current progress state; defaults to 'Open' when a new report is created
    status VARCHAR(20) NOT NULL DEFAULT 'Open' CHECK (
        status IN ('Open', 'In Progress', 'Resolved')
    ),

    -- Detailed explanation of the field issue
    description TEXT NOT NULL,

    -- Action taken or fix summary (optional until an incident is worked on/resolved)
    resolution_note TEXT,

    -- Timestamp when the incident was first logged
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Timestamp when the incident was last modified
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ----------------------------------------------------------------------------
-- TABLE 2: incident_updates
-- Keeps a history (audit trail) every time an incident's status changes.
-- Useful for shift handovers and checking who/when an issue moved forward.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS incident_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Links this update back to a specific row in the `incidents` table
    incident_id INTEGER NOT NULL,

    -- Status before the change (e.g., 'Open')
    old_status VARCHAR(20),

    -- Status after the change (e.g., 'In Progress' or 'Resolved')
    new_status VARCHAR(20) NOT NULL,

    -- Short note explaining why the status changed or what action was taken
    note TEXT,

    -- Exact date and time when this status change happened
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Foreign key rule: if an incident is deleted, its related update logs
    -- are automatically deleted too (ON DELETE CASCADE)
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
);


-- ----------------------------------------------------------------------------
-- SAMPLE DATA: incidents
-- Pre-populates 4 realistic field incidents across different severities and
-- statuses so your dashboard immediately looks active during testing/demos.
-- ----------------------------------------------------------------------------
INSERT INTO incidents (
    title, unit_callsign, sector, category, severity, status, description, resolution_note
)
VALUES
    (
        'Relay Tower #4 Signal Drop',
        'Alpha-2',
        'Sector North-B',
        'Comms',
        'Critical',
        'Open',
        'Intermittent VHF signal loss reported along northern ridge patrol route.',
        NULL
    ),
    (
        'Supply Truck Fuel Pump Fault',
        'Bravo-1',
        'Base Camp East',
        'Equipment',
        'High',
        'In Progress',
        'Secondary ration truck experiencing fuel pressure drop during loading.',
        'Spare pump requested from workshop'
    ),
    (
        'Landslide Clearing on Supply Track',
        'Charlie-4',
        'Valley Route 7',
        'Weather',
        'Medium',
        'Open',
        'Loose rocks and mud partially blocking single-lane supply track after rain.',
        NULL
    ),
    (
        'Perimeter Sensor #9 False Ping',
        'Delta-3',
        'South Outpost',
        'Security',
        'Low',
        'Resolved',
        'Motion sensor triggered by wild mountain goats near outer fence.',
        'Sensor sensitivity recalibrated and verified'
    );


-- ----------------------------------------------------------------------------
-- SAMPLE DATA: incident_updates
-- Adds initial status-change history for incidents #2 and #4 so the timeline
-- / audit trail already has entries to display.
-- ----------------------------------------------------------------------------
INSERT INTO incident_updates (incident_id, old_status, new_status, note)
VALUES
    (2, 'Open', 'In Progress', 'Mechanic assigned; spare pump requested from workshop'),
    (4, 'Open', 'Resolved', 'Sensor sensitivity recalibrated and verified');