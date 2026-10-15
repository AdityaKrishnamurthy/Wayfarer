from contextlib import closing
import sqlite3
import json
import os
from datetime import datetime
from time import time
from typing import Optional, List
from ..schemas import TripPlan, TripListItem
from ..schemas.common import utc_now


class TripRepository:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # Check environment or default to sqlite in backend directory
            env_db = os.getenv("DATABASE_URL", "sqlite:///./wayfarer.db")
            if env_db.startswith("sqlite:///"):
                db_path = env_db.replace("sqlite:///", "")
            else:
                db_path = "wayfarer.db"
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with closing(self._get_connection()) as conn, conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trips (
                    id TEXT PRIMARY KEY,
                    destination TEXT NOT NULL,
                    origin TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    budget REAL NOT NULL,
                    currency TEXT NOT NULL,
                    brief_json TEXT NOT NULL,
                    plan_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS provider_cache (
                    provider TEXT NOT NULL,
                    request_hash TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    fetched_at REAL NOT NULL,
                    ttl_seconds INTEGER NOT NULL,
                    PRIMARY KEY (provider, request_hash)
                )
            """)

    def get_provider_response(self, provider: str, key: str, ttl_seconds: int) -> str | None:
        with closing(self._get_connection()) as conn, conn:
            row = conn.execute(
                """SELECT response_json FROM provider_cache
                   WHERE provider = ? AND request_hash = ?
                   AND fetched_at + min(ttl_seconds, ?) > ?""",
                (provider, key, ttl_seconds, time()),
            ).fetchone()
        return row["response_json"] if row is not None else None

    def save_provider_response(self, provider: str, key: str, response_json: str, ttl_seconds: int) -> None:
        now = time()
        with closing(self._get_connection()) as conn, conn:
            conn.execute("DELETE FROM provider_cache WHERE fetched_at + ttl_seconds <= ?", (now,))
            conn.execute(
                """INSERT INTO provider_cache (provider, request_hash, response_json, fetched_at, ttl_seconds)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(provider, request_hash) DO UPDATE SET
                       response_json = excluded.response_json,
                       fetched_at = excluded.fetched_at,
                       ttl_seconds = excluded.ttl_seconds
                   WHERE excluded.fetched_at >= provider_cache.fetched_at""",
                (provider, key, response_json, now, ttl_seconds),
            )

    def save_trip(self, plan: TripPlan) -> TripPlan:
        plan.updated_at = utc_now()
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO trips (
                    id, destination, origin, start_date, end_date,
                    budget, currency, brief_json, plan_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    destination = excluded.destination,
                    origin = excluded.origin,
                    start_date = excluded.start_date,
                    end_date = excluded.end_date,
                    budget = excluded.budget,
                    currency = excluded.currency,
                    brief_json = excluded.brief_json,
                    plan_json = excluded.plan_json,
                    updated_at = excluded.updated_at
            """, (
                plan.trip_id,
                plan.brief.destination,
                plan.brief.origin,
                plan.brief.start_date.isoformat(),
                plan.brief.end_date.isoformat(),
                plan.brief.budget,
                plan.brief.currency.value,
                plan.brief.model_dump_json(),
                plan.model_dump_json(),
                plan.created_at.isoformat(),
                plan.updated_at.isoformat()
            ))
            conn.commit()
        return plan

    def get_trip(self, trip_id: str) -> Optional[TripPlan]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT plan_json FROM trips WHERE id = ?", (trip_id,))
            row = cursor.fetchone()
            if not row:
                return None
            data = json.loads(row["plan_json"])
            return TripPlan.model_validate(data)

    def list_trips(self) -> List[TripListItem]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, destination, origin, start_date, end_date, budget, currency, created_at FROM trips ORDER BY created_at DESC"
            )
            rows = cursor.fetchall()
            return [
                TripListItem(
                    id=row["id"],
                    destination=row["destination"],
                    origin=row["origin"],
                    start_date=row["start_date"],
                    end_date=row["end_date"],
                    budget=row["budget"],
                    currency=row["currency"],
                    status="planned",
                    created_at=datetime.fromisoformat(row["created_at"])
                )
                for row in rows
            ]

    def delete_trip(self, trip_id: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
            conn.commit()
            return cursor.rowcount > 0


_default_repo: Optional[TripRepository] = None

def get_trip_repository() -> TripRepository:
    global _default_repo
    if _default_repo is None:
        _default_repo = TripRepository()
    return _default_repo
