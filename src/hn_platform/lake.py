"""Bronze Layer: Immutable Data Lake storage with SHA-256 lineage metadata."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class DataLake:
    """Manages raw JSON snapshots in the Bronze Data Lake."""

    def __init__(self, lake_dir: Path) -> None:
        self.lake_dir = lake_dir
        self.lake_dir.mkdir(parents=True, exist_ok=True)

    def write_snapshot(
        self,
        records: list[dict[str, Any]],
        run_id: str,
        source: str,
    ) -> dict[str, Any]:
        """Persist raw payload with an envelope containing lineage metadata."""
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
        file_name = f"raw_{ts}_{run_id[:8]}.json"
        file_path = self.lake_dir / file_name

        payload_bytes = json.dumps(records, sort_keys=True, ensure_ascii=False).encode("utf-8")
        checksum = hashlib.sha256(payload_bytes).hexdigest()

        envelope = {
            "metadata": {
                "run_id": run_id,
                "ingested_at": datetime.now(timezone.utc).isoformat(),
                "source": source,
                "record_count": len(records),
                "sha256": checksum,
                "schema_version": "1.0",
            },
            "records": records,
        }

        file_path.write_text(
            json.dumps(envelope, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return {
            "file_name": file_name,
            "file_path": str(file_path),
            "checksum": checksum,
            "record_count": len(records),
        }

    def list_snapshots(self) -> list[Path]:
        """Return raw JSON files ordered newest-first."""
        return sorted(self.lake_dir.glob("raw_*.json"), reverse=True)

    def read_latest_snapshot(self) -> tuple[list[dict[str, Any]], str]:
        """Load the most recent Bronze snapshot (supports both enveloped and legacy raw arrays)."""
        snapshots = self.list_snapshots()
        if not snapshots:
            raise FileNotFoundError(f"No Bronze snapshots found in {self.lake_dir}")

        latest = snapshots[0]
        raw = json.loads(latest.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and "records" in raw:
            return raw["records"], latest.name
        if isinstance(raw, list):
            return raw, latest.name
        raise ValueError(f"Unsupported snapshot format in {latest.name}")
