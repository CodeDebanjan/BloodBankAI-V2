PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS banks (
    bank_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_name TEXT NOT NULL,
    location TEXT NOT NULL,
    address TEXT,
    contact TEXT
);

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('super_admin','bank_admin')),
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);

CREATE TABLE IF NOT EXISTS blood_stock (
    stock_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    available_units INTEGER NOT NULL DEFAULT 0 CHECK(available_units >= 0),
    last_updated TEXT NOT NULL,
    UNIQUE(bank_id, blood_group, component),
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);

CREATE TABLE IF NOT EXISTS stock_batches (
    batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    units_remaining INTEGER NOT NULL CHECK(units_remaining >= 0),
    collection_date TEXT NOT NULL,
    expiry_date TEXT NOT NULL,
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);

CREATE TABLE IF NOT EXISTS donations (
    donation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    units INTEGER NOT NULL CHECK(units > 0),
    donation_date TEXT NOT NULL,
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);

CREATE TABLE IF NOT EXISTS blood_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    units_requested INTEGER NOT NULL CHECK(units_requested > 0),
    units_issued INTEGER NOT NULL DEFAULT 0 CHECK(units_issued >= 0),
    request_date TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);

CREATE TABLE IF NOT EXISTS forecasts (
    forecast_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    forecast_date TEXT NOT NULL,
    predicted_demand REAL NOT NULL,
    model_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shortage_alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    predicted_shortage INTEGER NOT NULL,
    risk_level TEXT NOT NULL,
    alert_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open'
);

CREATE TABLE IF NOT EXISTS coordination_requests (
    coordination_id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_bank_id INTEGER NOT NULL,
    to_bank_id INTEGER NOT NULL,
    blood_group TEXT NOT NULL,
    component TEXT NOT NULL,
    units_requested INTEGER NOT NULL,
    request_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending',
    FOREIGN KEY(from_bank_id) REFERENCES banks(bank_id),
    FOREIGN KEY(to_bank_id) REFERENCES banks(bank_id)
);
