"""Local SQLite store mirroring setup.sql. Used only when real Supabase keys are absent."""
import json
import sqlite3
import threading
from uuid import uuid4
from datetime import datetime, timezone
from pathlib import Path

_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "netsage.db"
_lock = threading.Lock()
_cn = None

DDL = """
create table if not exists users (
  id text primary key, email text unique not null, name text,
  password_hash text not null, created_at text default (datetime('now'))
);
create table if not exists profiles (
  id text primary key, display_name text, role text default 'student',
  created_at text default (datetime('now'))
);
create table if not exists cases (
  id text primary key, user_id text not null, title text not null,
  symptom text not null, topology_note text, show_outputs text,
  severity text default 'medium', status text default 'draft',
  created_at text default (datetime('now')), updated_at text default (datetime('now'))
);
create table if not exists messages (
  id text primary key, case_id text not null, user_id text,
  role text not null, content text not null,
  created_at text default (datetime('now'))
);
create table if not exists diagnoses (
  id text primary key, case_id text not null, model_name text not null,
  root_cause text, confidence text, confidence_reason text, osi_layer text,
  concept text, evidence text, missing_evidence text, next_command text,
  next_command_reason text, fix_steps text, verification_steps text,
  alternative_causes text, safety_note text, raw_response text,
  created_at text default (datetime('now'))
);
create table if not exists rule_results (
  id text primary key, case_id text not null, rule_name text not null,
  status text not null, severity text, evidence text, details text,
  created_at text default (datetime('now'))
);
create table if not exists reviews (
  id text primary key, diagnosis_id text not null, reviewer_id text not null,
  decision text not null, edited_root_cause text, edited_fix_steps text,
  reviewer_comment text, created_at text default (datetime('now'))
);
create table if not exists verification_results (
  id text primary key, case_id text not null, reviewer_id text,
  verification_command text, result text, success boolean, notes text,
  created_at text default (datetime('now'))
);
create table if not exists dataset_cases (
  id text primary key, case_id text unique not null, title text not null,
  symptom text not null, topology_note text, show_outputs text,
  expected_fault text not null, osi_layer text, concept text, severity text,
  expected_next_command text, expected_fix text, verification text, tags text,
  created_at text default (datetime('now'))
);
"""

COLUMNS = {
    "users": ["id", "email", "name", "password_hash"],
    "profiles": ["id", "display_name", "role"],
    "cases": ["id", "user_id", "title", "symptom", "topology_note", "show_outputs", "severity", "status"],
    "messages": ["id", "case_id", "user_id", "role", "content"],
    "diagnoses": ["id", "case_id", "model_name", "root_cause", "confidence", "confidence_reason",
                  "osi_layer", "concept", "evidence", "missing_evidence", "next_command",
                  "next_command_reason", "fix_steps", "verification_steps", "alternative_causes",
                  "safety_note", "raw_response"],
    "rule_results": ["id", "case_id", "rule_name", "status", "severity", "evidence", "details"],
    "reviews": ["id", "diagnosis_id", "reviewer_id", "decision", "edited_root_cause", "edited_fix_steps", "reviewer_comment"],
    "verification_results": ["id", "case_id", "reviewer_id", "verification_command", "result", "success", "notes"],
    "dataset_cases": ["id", "case_id", "title", "symptom", "topology_note", "show_outputs",
                      "expected_fault", "osi_layer", "concept", "severity", "expected_next_command",
                      "expected_fix", "verification", "tags"],
}

JSON_COLS = {
    "diagnoses": {"evidence", "missing_evidence", "fix_steps", "verification_steps",
                  "alternative_causes", "raw_response"},
    "rule_results": {"details"},
    "reviews": {"edited_fix_steps"},
}


def _get_conn():
    global _cn
    if _cn is None:
        _cn = sqlite3.connect(_DB_PATH, check_same_thread=False)
        _cn.execute("PRAGMA busy_timeout = 3000")
        _cn.executescript(DDL)
    return _cn


def gen_id() -> str:
    return str(uuid4())


def _serialize(row: dict, table: str) -> dict:
    json_cols = JSON_COLS.get(table, set())
    for k, v in row.items():
        if k in json_cols and v is not None:
            row[k] = json.loads(v)
    return row


def insert(table: str, row: dict) -> dict:
    cols = COLUMNS[table]
    keys = [c for c in cols if c in row]
    vals = []
    json_cols = JSON_COLS.get(table, set())
    for c in keys:
        v = row.get(c)
        if c in json_cols and isinstance(v, (list, dict)):
            v = json.dumps(v)
        vals.append(v)
    with _lock:
        r = _get_conn().execute(
            f"insert into {table} ({','.join(keys)}) values ({','.join('?'*len(keys))})",
            vals,
        )
        _get_conn().commit()
    return row


def insert_many(table: str, rows: list[dict]) -> int:
    for row in rows:
        insert(table, row)
    return len(rows)


def fetch_all(table: str, where: dict | None = None, order: str | None = None) -> list[dict]:
    sql = f"select * from {table}"
    params: list = []
    if where:
        sql += " where " + " and ".join(f"{k} = ?" for k in where)
        params = list(where.values())
    if order:
        sql += f" order by {order}"
    with _lock:
        rows = _get_conn().execute(sql, params).fetchall()
    cols = [d[0] for d in _get_conn().execute(f"select * from {table} limit 0").description]
    return [_serialize(dict(zip(cols, r)), table) for r in rows]


def fetch_one(table: str, where: dict) -> dict | None:
    rows = fetch_all(table, where)
    return rows[0] if rows else None


def count(table: str, where: dict | None = None) -> int:
    sql = f"select count(*) from {table}"
    params: list = []
    if where:
        sql += " where " + " and ".join(f"{k} = ?" for k in where)
        params = list(where.values())
    with _lock:
        return _get_conn().execute(sql, params).fetchone()[0]


def execute(sql: str, params: list = []) -> None:
    with _lock:
        _get_conn().execute(sql, params)
        _get_conn().commit()


def update(table: str, id_: str, changes: dict) -> None:
    with _lock:
        sets = ", ".join(f"{k} = ?" for k in changes)
        _get_conn().execute(f"update {table} set {sets} where id = ?", [*changes.values(), id_])
        _get_conn().commit()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()