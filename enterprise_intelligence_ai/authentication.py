"""SQLite-backed authentication for the portfolio application."""

import hashlib
import hmac
import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from enterprise_intelligence_ai.authorization import Role

PASSWORD_ITERATIONS = 600_000
SESSION_TTL_SECONDS = 3600


@dataclass(frozen=True)
class Identity:
    username: str
    role: Role


def hash_password(password: str) -> str:

    if not isinstance(password, str):
        raise ValueError("Invalid password.")

    if not 12 <= len(password) <= 256:
        raise ValueError("Password must contain 12 to 256 characters.")

    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )

    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(
    password: str,
    stored_hash: str,
) -> bool:

    if not isinstance(password, str):
        return False

    if not 12 <= len(password) <= 256:
        return False

    try:
        algorithm, iterations, salt, expected = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        if int(iterations) != PASSWORD_ITERATIONS:
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations),
        )

        return hmac.compare_digest(
            actual,
            bytes.fromhex(expected),
        )

    except (ValueError, TypeError):
        return False


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthStore:
    def __init__(self, database_path: str | Path):

        self.database_path = Path(database_path)

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._dummy_hash = hash_password(secrets.token_urlsafe(32))

        with self._connection() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL
                        CHECK (
                            role IN (
                                'admin',
                                'analyst',
                                'viewer'
                            )
                        )
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    FOREIGN KEY (username)
                        REFERENCES users(username)
                        ON DELETE CASCADE
                );
            """)

    @contextmanager
    def _connection(self):

        connection = sqlite3.connect(
            self.database_path,
            timeout=10,
        )

        connection.row_factory = sqlite3.Row

        connection.execute("PRAGMA foreign_keys = ON")

        try:
            with connection:
                yield connection

        finally:
            connection.close()

    def create_user(
        self,
        username: str,
        password: str,
        role: str,
    ) -> None:
        """Trusted provisioning only, not public registration."""

        username = username.strip().lower()

        if not 3 <= len(username) <= 64:
            raise ValueError("Invalid username.")

        resolved_role = Role(role)

        password_hash = hash_password(password)

        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO users (
                    username,
                    password_hash,
                    role
                )
                VALUES (?, ?, ?)
                """,
                (
                    username,
                    password_hash,
                    resolved_role.value,
                ),
            )

    def authenticate(
        self,
        username: str,
        password: str,
    ) -> str:

        username = username.strip().lower()

        with self._connection() as connection:
            user = connection.execute(
                """
                SELECT username, password_hash
                FROM users
                WHERE username = ?
                """,
                (username,),
            ).fetchone()

            stored_hash = user["password_hash"] if user is not None else self._dummy_hash

            valid = verify_password(
                password,
                stored_hash,
            )

            if user is None or not valid:
                raise PermissionError("Invalid credentials.")

            token = secrets.token_urlsafe(32)

            now = int(time.time())

            connection.execute(
                """
                DELETE FROM sessions
                WHERE expires_at <= ?
                """,
                (now,),
            )

            connection.execute(
                """
                INSERT INTO sessions (
                    token_hash,
                    username,
                    expires_at
                )
                VALUES (?, ?, ?)
                """,
                (
                    token_digest(token),
                    user["username"],
                    now + SESSION_TTL_SECONDS,
                ),
            )

        return token

    def resolve_identity(
        self,
        token: str,
    ) -> Identity:

        if not isinstance(token, str):
            raise PermissionError("Invalid session.")

        if not token or len(token) > 256:
            raise PermissionError("Invalid session.")

        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT users.username, users.role
                FROM sessions
                JOIN users
                    ON users.username = sessions.username
                WHERE sessions.token_hash = ?
                    AND sessions.expires_at > ?
                """,
                (
                    token_digest(token),
                    int(time.time()),
                ),
            ).fetchone()

        if row is None:
            raise PermissionError("Invalid or expired session.")

        return Identity(
            username=row["username"],
            role=Role(row["role"]),
        )

    def revoke_session(self, token: str) -> None:

        with self._connection() as connection:
            connection.execute(
                """
                DELETE FROM sessions
                WHERE token_hash = ?
                """,
                (token_digest(token),),
            )
