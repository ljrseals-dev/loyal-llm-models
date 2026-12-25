"""Fail-closed dataset manifest validation (stdlib only).

A valid SHA-256 proves byte identity, not licensing, provenance truth, quality,
or fitness for training. All approval decisions remain explicit.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
import re
from pathlib import Path
from typing import Any


class CorpusClass(str, Enum):
    TRAINING_CORPUS = "TRAINING_CORPUS"
    RETRIEVAL_KNOWLEDGE = "RETRIEVAL_KNOWLEDGE"
    EVALUATION_DATASET = "EVALUATION_DATASET"
    REFERENCE_MATERIAL = "REFERENCE_MATERIAL"


class LicenseStatus(str, Enum):
    UNKNOWN = "unknown"
    REVIEW_REQUIRED = "review_required"
    VERIFIED_APPROVED = "verified_approved"
    RESTRICTED = "restricted"
    PROHIBITED = "prohibited"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    QUARANTINED = "quarantined"


@dataclass(frozen=True)
class Transformation:
    name: str
    version: str
    timestamp: str
    input_sha256: str
    output_sha256: str


@dataclass(frozen=True)
class DatasetManifest:
    dataset_id: str
    dataset_version: str
    corpus_class: CorpusClass
    source: str
    acquired_at: str
    license_id: str | None
    license_status: LicenseStatus
    sha256: str
    review_status: ReviewStatus = ReviewStatus.PENDING
    provenance: dict[str, str] = field(default_factory=dict)
    transformations: tuple[Transformation, ...] = ()
    quality_status: str = "unassessed"
    contamination_status: str = "unassessed"
    pii_status: str = "unassessed"
    secrets_status: str = "unassessed"

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "DatasetManifest":
        data = dict(raw)
        data["corpus_class"] = CorpusClass(data["corpus_class"])
        data["license_status"] = LicenseStatus(data["license_status"])
        data["review_status"] = ReviewStatus(data.get("review_status", "pending"))
        data["transformations"] = tuple(
            Transformation(**item) for item in data.get("transformations", ())
        )
        return cls(**data)

    def validate(self) -> None:
        required = {
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "source": self.source,
            "acquired_at": self.acquired_at,
        }
        missing = [key for key, value in required.items() if not value.strip()]
        if missing:
            raise ValueError("missing required fields: " + ", ".join(missing))
        if not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise ValueError("sha256 must be 64 lowercase hexadecimal characters")
        if not re.fullmatch(r"\d+\.\d+\.\d+", self.dataset_version):
            raise ValueError("dataset_version must use MAJOR.MINOR.PATCH")
        _require_utc(self.acquired_at, "acquired_at")
        for index, item in enumerate(self.transformations):
            _require_utc(item.timestamp, f"transformations[{index}].timestamp")
            for digest in (item.input_sha256, item.output_sha256):
                if not re.fullmatch(r"[0-9a-f]{64}", digest):
                    raise ValueError("transformation digests must be SHA-256")
        if self.review_status is ReviewStatus.APPROVED:
            if self.corpus_class is not CorpusClass.TRAINING_CORPUS:
                raise ValueError("only TRAINING_CORPUS may be approved for training")
            if self.license_status is not LicenseStatus.VERIFIED_APPROVED:
                raise ValueError("training approval requires verified license clearance")
            if not self.license_id:
                raise ValueError("training approval requires a license identifier")
            if any(value != "clear" for value in (
                self.quality_status, self.contamination_status,
                self.pii_status, self.secrets_status
            )):
                raise ValueError("training approval requires clear quality/security reviews")
        if self.license_status in (LicenseStatus.UNKNOWN, LicenseStatus.REVIEW_REQUIRED):
            if self.review_status is ReviewStatus.APPROVED:
                raise ValueError("unknown or unresolved licensing cannot be approved")
        if self.license_status is LicenseStatus.PROHIBITED:
            if self.review_status is ReviewStatus.APPROVED:
                raise ValueError("prohibited material cannot be approved")


def _require_utc(value: str, field_name: str) -> None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field_name} must include a UTC timezone")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_dataset_bytes(path: str | Path, expected_sha256: str) -> bool:
    """Return byte-integrity match; this does not establish trust or rights."""
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("expected_sha256 must be a lowercase SHA-256 digest")
    return sha256_file(path) == expected_sha256


def write_manifest(manifest: DatasetManifest, path: str | Path) -> None:
    manifest.validate()
    payload = asdict(manifest)
    for key in ("corpus_class", "license_status", "review_status"):
        payload[key] = payload[key].value
    payload["transformations"] = [asdict(item) for item in manifest.transformations]
    Path(path).write_text(
        json.dumps(payload, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def load_manifest(path: str | Path) -> DatasetManifest:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    manifest = DatasetManifest.from_dict(raw)
    manifest.validate()
    return manifest
