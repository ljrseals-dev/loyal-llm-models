"""Unit tests for fail-closed dataset manifest primitives."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from training.datasets.manifest import (
    CorpusClass, DatasetManifest, LicenseStatus, ReviewStatus,
    load_manifest, verify_dataset_bytes, write_manifest,
)


def sample(**overrides):
    values = dict(
        dataset_id="sample-corpus",
        dataset_version="1.0.0",
        corpus_class=CorpusClass.REFERENCE_MATERIAL,
        source="https://example.invalid/source",
        acquired_at="2026-12-24T00:00:00Z",
        license_id=None,
        license_status=LicenseStatus.UNKNOWN,
        sha256="a" * 64,
    )
    values.update(overrides)
    return DatasetManifest(**values)


class DatasetManifestTests(unittest.TestCase):
    def test_unknown_license_is_pending_by_default(self):
        manifest = sample()
        manifest.validate()
        self.assertEqual(manifest.review_status, ReviewStatus.PENDING)

    def test_unknown_license_cannot_be_approved(self):
        with self.assertRaisesRegex(ValueError, "verified license"):
            sample(
                corpus_class=CorpusClass.TRAINING_CORPUS,
                review_status=ReviewStatus.APPROVED,
                quality_status="clear",
                contamination_status="clear",
                pii_status="clear",
                secrets_status="clear",
            ).validate()

    def test_only_training_corpus_can_be_training_approved(self):
        with self.assertRaisesRegex(ValueError, "only TRAINING_CORPUS"):
            sample(review_status=ReviewStatus.APPROVED,
                   license_status=LicenseStatus.VERIFIED_APPROVED,
                   license_id="MIT").validate()

    def test_training_approval_requires_clear_screening(self):
        with self.assertRaisesRegex(ValueError, "clear quality/security"):
            sample(
                corpus_class=CorpusClass.TRAINING_CORPUS,
                review_status=ReviewStatus.APPROVED,
                license_status=LicenseStatus.VERIFIED_APPROVED,
                license_id="MIT",
            ).validate()

    def test_digest_format_is_enforced(self):
        with self.assertRaisesRegex(ValueError, "64 lowercase"):
            sample(sha256="not-a-digest").validate()

    def test_manifest_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            expected = sample()
            write_manifest(expected, path)
            actual = load_manifest(path)
            self.assertEqual(actual, expected)

    def test_dataset_byte_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.txt"
            path.write_bytes(b"approved only after review")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertTrue(verify_dataset_bytes(path, digest))
            self.assertFalse(verify_dataset_bytes(path, "0" * 64))


if __name__ == "__main__":
    unittest.main()
