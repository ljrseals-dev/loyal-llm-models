# T1 — Dataset foundation (initial implementation)

Status: **IMPLEMENTED — NOT VERIFIED**

This increment introduces a dependency-free dataset manifest contract and
fail-closed validation primitives. It is not a complete acquisition, extraction,
OCR, deduplication, PII/secret scanning, copyright review, or contamination
pipeline.

## Corpus classes

- `TRAINING_CORPUS`
- `RETRIEVAL_KNOWLEDGE`
- `EVALUATION_DATASET`
- `REFERENCE_MATERIAL`

A manifest defaults to pending review. Unknown or unresolved licensing cannot
be marked approved. Only a training corpus can receive training approval, and
approval additionally requires a verified license identifier plus explicit
clear results for quality, contamination, PII, and secret screening.

## Integrity boundary

SHA-256 verifies byte identity against an expected digest. It does not prove
source authenticity, licensing, provenance truth, safety, quality, or model
fitness. Acquisition and transformations must retain independent provenance
records. The manifest stores the original source, UTC acquisition time,
license state, version, digest, and transformation chain.

## Local checks

Run from the repository root:

```bash
python -m unittest tests.test_dataset_manifest -v
```

This command is documented but has **not** been run in this engineering session.
The module intentionally uses only the Python standard library. No dataset is
downloaded and no model training is started by this increment.

## Next T1 work

1. Add immutable acquisition records and quarantine storage.
2. Implement safe text extraction and archive limits.
3. Add duplicate detection and deterministic normalization.
4. Integrate opt-in OCR, language identification, PII and secret scanners.
5. Add license evidence review and contamination checks.
6. Emit signed, versioned dataset manifests and CI security fixtures.
