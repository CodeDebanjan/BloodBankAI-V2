import sqlite3
from pathlib import Path
from datetime import date, timedelta
import hashlib
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "database" / "bloodbank.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
COMPONENTS = ["PRBC"]

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        count = conn.execute("SELECT COUNT(*) FROM banks").fetchone()[0]
        if count == 0:
            seed_demo_data(conn)

def seed_demo_data(conn):
    banks = [
        ("City Central Blood Bank", "Kolkata", "Demo address, Kolkata", "0000000001"),
        ("Northside Blood Centre", "Kolkata", "Demo address, North Kolkata", "0000000002"),
        ("EastCare Blood Bank", "Howrah", "Demo address, Howrah", "0000000003"),
    ]
    conn.executemany("INSERT INTO banks(bank_name,location,address,contact) VALUES(?,?,?,?)", banks)
    bank_ids = [r[0] for r in conn.execute("SELECT bank_id FROM banks ORDER BY bank_id").fetchall()]
    users = [
        (None, "admin", hash_password("admin123"), "super_admin"),
        (bank_ids[0], "banka", hash_password("bank123"), "bank_admin"),
        (bank_ids[1], "bankb", hash_password("bank123"), "bank_admin"),
        (bank_ids[2], "bankc", hash_password("bank123"), "bank_admin"),
    ]
    conn.executemany("INSERT INTO users(bank_id,username,password_hash,role) VALUES(?,?,?,?)", users)

    rng = np.random.default_rng(17)
    today = date.today()
    for bi, bank_id in enumerate(bank_ids):
        for gi, group in enumerate(BLOOD_GROUPS):
            base = max(3, int(8 + (7-gi)*0.7 + bi*1.5))
            stock = int(rng.integers(15, 45))
            conn.execute(
                "INSERT INTO blood_stock(bank_id,blood_group,component,available_units,last_updated) VALUES(?,?,?,?,?)",
                (bank_id, group, "PRBC", stock, today.isoformat())
            )
            # Batch dates and quantities for demo inventory.
            expiry = today + timedelta(days=int(rng.integers(12, 31)))
            conn.execute(
                """INSERT INTO stock_batches(bank_id,blood_group,component,units_remaining,
                   collection_date,expiry_date) VALUES(?,?,?,?,?,?)""",
                (bank_id, group, "PRBC", stock, (today-timedelta(days=8)).isoformat(), expiry.isoformat())
            )
            for day_offset in range(365, 0, -1):
                d = today - timedelta(days=day_offset)
                weekday_factor = 1.12 if d.weekday() in (4,5) else 0.95
                seasonal_factor = 1.0 + 0.12*np.sin(2*np.pi*d.timetuple().tm_yday/365.25)
                demand = max(0, int(round(rng.poisson(base*weekday_factor*seasonal_factor))))
                donation = max(0, int(rng.poisson(max(1, base*0.72))))
                issued = min(demand, donation + int(rng.integers(0, 5)))
                conn.execute(
                    """INSERT INTO blood_requests(bank_id,blood_group,component,units_requested,
                       units_issued,request_date,status) VALUES(?,?,?,?,?,?,?)""",
                    (bank_id, group, "PRBC", demand, issued, d.isoformat(),
                     "Fulfilled" if issued >= demand else "Partially fulfilled")
                )
                if donation:
                    conn.execute(
                        "INSERT INTO donations(bank_id,blood_group,component,units,donation_date) VALUES(?,?,?,?,?)",
                        (bank_id, group, "PRBC", donation, d.isoformat())
                    )

def authenticate(username, password):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT user_id,bank_id,username,role FROM users WHERE username=? AND password_hash=?",
            (username, hash_password(password))
        ).fetchone()
    return dict(row) if row else None

def list_banks():
    with get_conn() as conn:
        return pd.read_sql_query("SELECT * FROM banks ORDER BY bank_name", conn)

def get_bank_name(bank_id):
    with get_conn() as conn:
        row = conn.execute("SELECT bank_name FROM banks WHERE bank_id=?", (bank_id,)).fetchone()
    return row[0] if row else "Unknown bank"

def get_stock(bank_id=None):
    query = """SELECT s.*, b.bank_name FROM blood_stock s
               JOIN banks b ON b.bank_id=s.bank_id"""
    params = ()
    if bank_id is not None:
        query += " WHERE s.bank_id=?"
        params = (bank_id,)
    query += " ORDER BY b.bank_name,s.blood_group"
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)

def add_donation(bank_id, group, component, units, donation_date, expiry_date):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO donations(bank_id,blood_group,component,units,donation_date) VALUES(?,?,?,?,?)",
            (bank_id, group, component, units, donation_date)
        )
        conn.execute(
            """INSERT INTO blood_stock(bank_id,blood_group,component,available_units,last_updated)
               VALUES(?,?,?,?,?) ON CONFLICT(bank_id,blood_group,component)
               DO UPDATE SET available_units=available_units+excluded.available_units,last_updated=excluded.last_updated""",
            (bank_id, group, component, units, donation_date)
        )
        conn.execute(
            """INSERT INTO stock_batches(bank_id,blood_group,component,units_remaining,collection_date,expiry_date)
               VALUES(?,?,?,?,?,?)""",
            (bank_id, group, component, units, donation_date, expiry_date)
        )

def add_request(bank_id, group, component, requested, issued, request_date):
    if issued > requested:
        raise ValueError("Issued units cannot exceed requested units.")
    with get_conn() as conn:
        row = conn.execute(
            "SELECT available_units FROM blood_stock WHERE bank_id=? AND blood_group=? AND component=?",
            (bank_id, group, component)
        ).fetchone()
        available = row[0] if row else 0
        if issued > available:
            raise ValueError(f"Only {available} units are currently recorded as available.")
        conn.execute(
            """INSERT INTO blood_requests(bank_id,blood_group,component,units_requested,
               units_issued,request_date,status) VALUES(?,?,?,?,?,?,?)""",
            (bank_id, group, component, requested, issued, request_date,
             "Fulfilled" if issued == requested else ("Partially fulfilled" if issued else "Unfulfilled"))
        )
        conn.execute(
            """UPDATE blood_stock SET available_units=available_units-?,last_updated=?
               WHERE bank_id=? AND blood_group=? AND component=?""",
            (issued, request_date, bank_id, group, component)
        )
        # Consume earliest-expiring batches first for this demo.
        remaining = issued
        batches = conn.execute(
            """SELECT batch_id,units_remaining FROM stock_batches
               WHERE bank_id=? AND blood_group=? AND component=? AND expiry_date>=?
               ORDER BY expiry_date ASC""",
            (bank_id, group, component, request_date)
        ).fetchall()
        for batch in batches:
            take = min(remaining, batch["units_remaining"])
            conn.execute("UPDATE stock_batches SET units_remaining=units_remaining-? WHERE batch_id=?",
                         (take, batch["batch_id"]))
            remaining -= take
            if remaining <= 0:
                break

def get_history(bank_id=None):
    query = """SELECT bank_id,blood_group,component,request_date,
               SUM(units_requested) AS units_requested,SUM(units_issued) AS units_issued
               FROM blood_requests"""
    params = ()
    if bank_id is not None:
        query += " WHERE bank_id=?"
        params = (bank_id,)
    query += " GROUP BY bank_id,blood_group,component,request_date ORDER BY request_date"
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)

def get_donations(bank_id=None):
    query = """SELECT d.*,b.bank_name FROM donations d JOIN banks b ON b.bank_id=d.bank_id"""
    params = ()
    if bank_id is not None:
        query += " WHERE d.bank_id=?"
        params = (bank_id,)
    query += " ORDER BY donation_date DESC"
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)

def get_expiring_batches(bank_id=None, days=30):
    cutoff = (date.today()+timedelta(days=days)).isoformat()
    query = """SELECT sb.*,b.bank_name FROM stock_batches sb
               JOIN banks b ON b.bank_id=sb.bank_id
               WHERE sb.units_remaining>0 AND sb.expiry_date<=?"""
    params = [cutoff]
    if bank_id is not None:
        query += " AND sb.bank_id=?"
        params.append(bank_id)
    query += " ORDER BY sb.expiry_date"
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)

def get_shortage_examples():
    # Labels derived from the simulated history for an educational classifier.
    hist = get_history()
    if hist.empty:
        return pd.DataFrame()
    hist["request_date"] = pd.to_datetime(hist["request_date"])
    hist["month"] = hist["request_date"].dt.month
    hist["weekday"] = hist["request_date"].dt.weekday
    hist["rolling_7"] = hist.groupby(["bank_id","blood_group"])["units_requested"].transform(
        lambda s: s.shift(1).rolling(7, min_periods=1).mean()
    )
    hist["rolling_30"] = hist.groupby(["bank_id","blood_group"])["units_requested"].transform(
        lambda s: s.shift(1).rolling(30, min_periods=1).mean()
    )
    # Synthetic stock-risk label: daily request exceeds a simulated stock coverage proxy.
    hist["stock_proxy"] = hist["rolling_7"].fillna(hist["units_requested"]) * 1.15
    hist["shortage"] = (hist["units_requested"] > hist["stock_proxy"]).astype(int)
    hist["current_stock"] = hist["stock_proxy"].clip(lower=0)
    hist["incoming"] = hist.groupby(["bank_id","blood_group"])["units_issued"].transform(
        lambda s: s.shift(1).rolling(3, min_periods=1).mean()
    ).fillna(0)
    return hist
