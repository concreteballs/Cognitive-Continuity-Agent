"""Consent-gated, local-only Telegram message collector.

Optional standalone adapter; not a worker tool. No global search, discovery,
proxy rotation, rate-limit bypass, or cloud upload.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sqlite3
from datetime import timezone
from pathlib import Path
from typing import Any

MAX_MESSAGES_PER_SOURCE = 250
MAX_SOURCES_PER_RUN = 5
MAX_MESSAGE_CHARS = 10_000
APP_DIR = Path.home() / ".local" / "share" / "cognitive-continuity-agent"


class ConsentError(ValueError):
    """Required access/consent declaration is missing."""


def validate_manifest(data: Any) -> list[dict[str, Any]]:
    """Validate an explicit source allowlist and consent declarations.

    This is an operational gate, not independent proof that consent is valid.
    """
    if not isinstance(data, dict) or set(data) != {"schema_version", "purpose", "sources"}:
        raise ConsentError("Manifest must contain exactly schema_version, purpose, and sources.")
    if data["schema_version"] != 1:
        raise ConsentError("Unsupported Telegram manifest schema_version.")
    purpose = data["purpose"]
    if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 500:
        raise ConsentError("Manifest purpose must be a clear non-empty description.")
    sources = data["sources"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= MAX_SOURCES_PER_RUN:
        raise ConsentError(f"Manifest must contain 1 to {MAX_SOURCES_PER_RUN} explicit sources.")

    validated = []
    for index, source in enumerate(sources):
        required = {
            "source", "access_authorized", "all_relevant_users_consented",
            "consent_for_ai_processing", "consent_record_ref",
            "consented_sender_ids", "max_messages",
        }
        if not isinstance(source, dict) or set(source) != required:
            raise ConsentError(f"Source {index} has missing or unexpected fields.")
        name = source["source"]
        if not isinstance(name, str) or not name.strip() or len(name) > 256:
            raise ConsentError(f"Source {index} must name one specific chat/channel.")
        for flag in ("access_authorized", "all_relevant_users_consented", "consent_for_ai_processing"):
            if source[flag] is not True:
                raise ConsentError(f"Source {name}: {flag} must be explicitly true.")
        record_ref = source["consent_record_ref"]
        if not isinstance(record_ref, str) or not record_ref.strip() or len(record_ref) > 500:
            raise ConsentError(f"Source {name}: provide a local reference to actual consent records.")
        sender_ids = source["consented_sender_ids"]
        if (not isinstance(sender_ids, list) or not sender_ids
                or any(not isinstance(item, int) or isinstance(item, bool) for item in sender_ids)
                or len(sender_ids) != len(set(sender_ids))):
            raise ConsentError(f"Source {name}: consented_sender_ids must be a non-empty unique integer list.")
        limit = source["max_messages"]
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_MESSAGES_PER_SOURCE:
            raise ConsentError(f"Source {name}: max_messages must be 1..{MAX_MESSAGES_PER_SOURCE}.")
        validated.append(source)
    return validated


def ensure_private_path(path: str | Path) -> Path:
    """Reject paths inside this Git repository and create the parent directory."""
    target = Path(path).expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    if target == repo_root or repo_root in target.parents:
        raise ValueError("Telegram session/database must be outside the Git repository.")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _open_database(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS telegram_messages (
            source TEXT NOT NULL,
            message_id INTEGER NOT NULL,
            message_date TEXT,
            message_text TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            PRIMARY KEY (source, message_id)
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS collection_runs (
            source TEXT NOT NULL,
            collected_at TEXT NOT NULL,
            fetched_count INTEGER NOT NULL,
            stored_count INTEGER NOT NULL,
            consent_record_ref TEXT NOT NULL
        )
    """)
    connection.commit()
    return connection


async def collect_sources(client: Any, manifest: dict[str, Any], database: str | Path) -> dict[str, Any]:
    """Collect a bounded history window from explicitly approved sources only."""
    sources = validate_manifest(manifest)
    db_path = ensure_private_path(database)
    connection = _open_database(db_path)
    summary = []
    try:
        for source in sources:
            fetched = 0
            stored = 0
            allowed_senders = set(source["consented_sender_ids"])
            async for message in client.iter_messages(source["source"], limit=source["max_messages"]):
                fetched += 1
                if getattr(message, "sender_id", None) not in allowed_senders:
                    continue
                text = getattr(message, "message", None)
                if not isinstance(text, str) or not text.strip():
                    continue
                text = text[:MAX_MESSAGE_CHARS]
                message_date = getattr(message, "date", None)
                if message_date is not None and message_date.tzinfo is None:
                    message_date = message_date.replace(tzinfo=timezone.utc)
                date_text = message_date.isoformat() if message_date is not None else None
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                connection.execute(
                    """INSERT OR IGNORE INTO telegram_messages
                       (source, message_id, message_date, message_text, content_sha256)
                       VALUES (?, ?, ?, ?, ?)""",
                    (source["source"], int(message.id), date_text, text, digest),
                )
                stored += connection.execute("SELECT changes()").fetchone()[0]
            from datetime import datetime, timezone as tz
            connection.execute(
                """INSERT INTO collection_runs
                   (source, collected_at, fetched_count, stored_count, consent_record_ref)
                   VALUES (?, ?, ?, ?, ?)""",
                (source["source"], datetime.now(tz.utc).isoformat(), fetched, stored, source["consent_record_ref"]),
            )
            connection.commit()
            summary.append({"source": source["source"], "fetched": fetched, "stored_new": stored})
    finally:
        connection.close()
    return {"status": "completed", "database": str(db_path), "sources": summary}


def load_manifest(path: str | Path) -> dict[str, Any]:
    manifest_path = ensure_private_path(path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    validate_manifest(data)
    return data


async def _run(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(args.manifest)
        api_id = os.environ.get("TELEGRAM_API_ID")
        api_hash = os.environ.get("TELEGRAM_API_HASH")
        if not api_id or not api_hash:
            raise ValueError("Set TELEGRAM_API_ID and TELEGRAM_API_HASH locally.")
        try:
            from telethon import TelegramClient
        except ImportError as exc:
            raise RuntimeError("Optional dependency missing. Install: python -m pip install telethon") from exc

        session_path = ensure_private_path(args.session or (APP_DIR / "telegram-session"))
        database = ensure_private_path(args.database or (APP_DIR / "telegram-research.sqlite3"))
        async with TelegramClient(str(session_path), int(api_id), api_hash) as client:
            await client.start()
            result = await collect_sources(client, manifest, database)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"Telegram collector stopped: {exc}")
        return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect consented Telegram research messages to local SQLite.")
    parser.add_argument("--manifest", required=True, help="Local consent manifest JSON; do not commit it.")
    parser.add_argument("--database", help="Local SQLite path outside the repository.")
    parser.add_argument("--session", help="Local Telethon session path outside the repository.")
    return asyncio.run(_run(parser.parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
