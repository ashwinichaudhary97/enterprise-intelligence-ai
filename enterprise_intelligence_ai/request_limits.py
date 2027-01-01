"""Persistent request quotas for the single-instance public demo."""

import sqlite3
import time
from contextlib import closing


class RequestLimits:
    def __init__(self, database_path):

        self.database_path = database_path

        with closing(sqlite3.connect(database_path, timeout=10)) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS request_limits (
                        scope TEXT NOT NULL,
                        subject TEXT NOT NULL,
                        window_start INTEGER NOT NULL,
                        expires_at INTEGER NOT NULL,
                        count INTEGER NOT NULL,
                        PRIMARY KEY (scope, subject, window_start)
                    )
                """)

    def consume(self, limits):
        """Atomically reserve quota across all supplied limits."""

        now = int(time.time())

        with closing(sqlite3.connect(self.database_path, timeout=10)) as connection:
            with connection:
                connection.execute("BEGIN IMMEDIATE")

                connection.execute(
                    "DELETE FROM request_limits WHERE expires_at <= ?",
                    (now,),
                )

                reservations = []
                retry_after = 0

                for scope, subject, seconds, maximum in limits:
                    if seconds <= 0 or maximum <= 0:
                        raise ValueError("Invalid request limit.")

                    start = now - now % seconds
                    expires = start + seconds

                    row = connection.execute(
                        """
                        SELECT count FROM request_limits
                        WHERE scope = ?
                          AND subject = ?
                          AND window_start = ?
                        """,
                        (scope, subject, start),
                    ).fetchone()

                    count = row[0] if row else 0

                    if count >= maximum:
                        retry_after = max(
                            retry_after,
                            expires - now,
                        )

                    reservations.append((scope, subject, start, expires))

                if retry_after:
                    return retry_after

                connection.executemany(
                    """
                    INSERT INTO request_limits (
                        scope, subject, window_start,
                        expires_at, count
                    )
                    VALUES (?, ?, ?, ?, 1)
                    ON CONFLICT (
                        scope, subject, window_start
                    )
                    DO UPDATE SET count = count + 1
                    """,
                    reservations,
                )

                return 0
