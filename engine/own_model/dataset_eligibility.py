"""Fail-closed Phase 6 dataset eligibility gate.

Consumes normalized JSONL records with text + meta.repo_name and a repository
licence index. It never trains a model. Clean splits are published only when
all provenance, privacy, deduplication, split-integrity, and scale gates pass.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sqlite3
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Iterable

ALLOWED_SPDX = {"CC0-1.0", "Unlicense"}
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
    re.compile(r"""(?i)(?:api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['"][^'"]{12,}['"]"""),
)
def _read_jsonl(path: Path) -> Iterable[dict]:
    """Stream plain JSONL or all pinned .jsonl.zst shards in a directory."""
    sources = sorted(path.glob("*.jsonl.zst")) if path.is_dir() else [path]
    if not sources:
        raise ValueError(f"No JSONL source files found at {path}")
    for source in sources:
        if source.name.endswith(".zst"):
            try:
                import zstandard
            except ImportError as exc:
                raise RuntimeError("Install zstandard to read compressed dataset shards") from exc
            with source.open("rb") as raw:
                reader = zstandard.ZstdDecompressor().stream_reader(raw)
                stream = io.TextIOWrapper(reader, encoding="utf-8", errors="strict")
                try:
                    yield from _decode_jsonl_lines(stream, source)
                finally:
                    stream.close()
        else:
            with source.open("r", encoding="utf-8") as stream:
                yield from _decode_jsonl_lines(stream, source)


def _decode_jsonl_lines(stream, source: Path) -> Iterable[dict]:
    for line_no, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{source}:{line_no}: malformed JSONL") from exc
        if not isinstance(item, dict):
            raise ValueError(f"{source}:{line_no}: each JSONL row must be an object")
        yield item


def _review_is_valid(item: dict) -> bool:
    if item.get("review_status") != "approved":
        return False
    if not all(isinstance(item.get(key), str) and item[key].strip()
               for key in ("reviewed_by", "reviewed_at", "review_notes")):
        return False
    try:
        stamp = datetime.fromisoformat(item["reviewed_at"].replace("Z", "+00:00"))
    except ValueError:
        return False
    return stamp.tzinfo is not None and stamp.utcoffset() is not None


EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
URL = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>]+")
SOCIAL_HANDLE = re.compile(r"(?<!\w)@[A-Za-z0-9_]{2,}")
PHONE = re.compile(r"(?<!\w)\+?(?:\d[\s()./-]?){9,14}\d(?!\w)")


def _flatten_strings(value: object) -> Iterable[str]:
    """Recursively inspect strings in nested JSON metadata without logging contents."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for nested in value.values():
            yield from _flatten_strings(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _flatten_strings(nested)


def _private_or_pii(value: object) -> str | None:
    text = "\n".join(_flatten_strings(value))
    if any(pattern.search(text) for pattern in SECRET_PATTERNS):
        return "secret_pattern"
    if EMAIL.search(text):
        return "email"
    if URL.search(text):
        return "url"
    if SOCIAL_HANDLE.search(text):
        return "social_handle"
    if "\ufffd" in text:
        return "unicode_replacement_character"
    for match in PHONE.finditer(text):
        digits = re.sub(r"\D", "", match.group(0))
        if 10 <= len(digits) <= 15:
            return "phone_candidate"
    return None

def _normalise(text: str) -> str:
    return " ".join(text.casefold().split())


def _simhash(text: str) -> int:
    words = re.findall(r"\w+", text.casefold())
    features = [" ".join(words[i:i + 3]) for i in range(max(1, len(words) - 2))]
    vector = [0] * 64
    for feature in features:
        value = int.from_bytes(hashlib.blake2b(feature.encode(), digest_size=8).digest(), "big")
        for bit in range(64):
            vector[bit] += 1 if (value >> bit) & 1 else -1
    result = 0
    for bit, weight in enumerate(vector):
        if weight >= 0:
            result |= 1 << bit
    return result


def _language(text: str, meta: dict) -> str:
    declared = meta.get("language")
    if isinstance(declared, str) and declared.strip():
        value = declared.strip().casefold()
        if value in {"urdu", "urdu-script", "ur"}:
            return "urdu-script"
        if value in {"roman-urdu", "roman urdu", "ur-latn"}:
            return "roman-urdu"
        if value in {"english", "english-or-other", "en", "other"}:
            return "english-or-other"
        if value in {"code", "programming-code", "programming"}:
            return "programming-code"
    if any("\u0600" <= char <= "\u077f" for char in text):
        return "urdu-script"
    words = set(re.findall(r"[a-z]+", text.casefold()))
    hints = {"mujhe", "hai", "hain", "ka", "ki", "ke", "mein", "aur",
             "kya", "nahi", "yeh", "agar", "kaise", "karo", "karna"}
    if len(words & hints) >= 2:
        return "roman-urdu"
    # Repository language describes the repository, not this individual file.
    filename = str(meta.get("file_name", "")).casefold()
    extension = Path(filename).suffix
    code_extensions = {
        ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".java", ".kt", ".kts",
        ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".go", ".rs", ".rb",
        ".php", ".swift", ".m", ".mm", ".dart", ".lua", ".scala", ".sh",
        ".bash", ".ps1", ".sql", ".html", ".css", ".scss", ".vue", ".svelte",
        ".gradle", ".xml", ".json", ".yaml", ".yml", ".toml", ".make",
    }
    mime = str(meta.get("mime_type", "")).casefold()
    if extension in code_extensions or mime.startswith(("text/x-", "application/x-")):
        return "programming-code"
    return "english-or-other"


def _split_for_repo(repo: str) -> str:
    """Keep every record from one repository in exactly one split."""
    bucket = int(hashlib.sha256(repo.encode("utf-8")).hexdigest()[:8], 16) % 100
    return "train" if bucket < 80 else "validation" if bucket < 90 else "test"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_shard_checksums(records_path: Path, manifest_path: Path | None,
                            audit: dict) -> bool:
    # Plain JSONL files are used only by unit fixtures. Production shard directories
    # must match the immutable checksum manifest produced by the full audit workflow.
    if not records_path.is_dir():
        # The plain-file path exists solely for small unit fixtures; production
        # corpus reports can never bypass the pinned shard checksum manifest.
        return (
            records_path.is_file()
            and not records_path.is_symlink()
            and records_path.suffix == ".jsonl"
            and audit.get("dataset") == "unit-test-fixture"
        )
    if (
        records_path.is_symlink()
        or manifest_path is None
        or manifest_path.is_symlink()
        or not manifest_path.is_file()
    ):
        return False
    expected_manifest_hash = audit.get("shards_manifest_sha256")
    if (
        not isinstance(expected_manifest_hash, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected_manifest_hash) is None
        or _sha256_file(manifest_path) != expected_manifest_hash
    ):
        return False
    expected = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(maxsplit=1)
        if len(parts) != 2 or re.fullmatch(r"[0-9a-f]{64}", parts[0]) is None:
            return False
        name = Path(parts[1].lstrip("*")).name
        if not name or name in expected:
            return False
        expected[name] = parts[0]
    actual_files = {path.name: path for path in records_path.glob("*.jsonl.zst")}
    expected_count = int(audit.get("shards_expected", 0))
    if expected_count <= 0 or len(expected) != expected_count or set(actual_files) != set(expected):
        return False
    return all(_sha256_file(actual_files[name]) == digest for name, digest in expected.items())


def _has_licence_evidence(item: dict, licence_dir: Path | None) -> bool:
    digest = item.get("license_file_sha256")
    url = item.get("html_url")
    repo = item.get("repo_name")
    if (
        item.get("license_file_saved") is not True
        or not isinstance(digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", digest) is None
        or not isinstance(url, str)
        or not url.startswith("https://")
        or not isinstance(repo, str)
        or licence_dir is None
        or licence_dir.is_symlink()
        or not licence_dir.is_dir()
    ):
        return False
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", repo)
    repo_suffix = hashlib.sha256(repo.encode("utf-8")).hexdigest()[:16]
    licence_path = licence_dir / (safe_name + "-" + repo_suffix + ".LICENSE")
    if licence_path.is_symlink() or not licence_path.is_file():
        return False
    digest_actual = hashlib.sha256(licence_path.read_bytes()).hexdigest()
    return digest_actual == digest


def run_gate(records_path: Path, licence_index_path: Path, audit_report_path: Path,
             output_dir: Path, min_records: int = 1_000_000,
             min_language_count: int = 100, licence_dir: Path | None = None,
             shard_checksums_path: Path | None = None) -> dict:
    audit = json.loads(audit_report_path.read_text(encoding="utf-8"))
    expected_shards = int(audit.get("shards_expected", 0))
    processed_shards = int(audit.get("shards_downloaded_and_processed", 0))
    repos_expected = int(audit.get("unique_repository_names", 0))

    shard_manifest_valid = _verify_shard_checksums(records_path, shard_checksums_path, audit)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Never leave stale split files from an earlier successful run when this run blocks.
    for name in ("train", "validation", "test"):
        (output_dir / f"{name}.jsonl").unlink(missing_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix=".eligibility-", dir=output_dir))
    db_path = temp_dir / "eligibility.sqlite3"
    split_files = {}
    counts = Counter()
    language_counts = Counter()
    split_counts = Counter()
    repo_missing = 0

    try:
        # Keep corpus-scale indexes on disk. A bounded SQLite cache prevents Python
        # sets/lists from growing with the number of records (1M-5M+).
        with sqlite3.connect(db_path) as db:
            db.execute("PRAGMA journal_mode=OFF")
            db.execute("PRAGMA synchronous=OFF")
            db.execute("PRAGMA temp_store=FILE")
            db.execute("PRAGMA cache_size=-8192")
            db.execute("CREATE TABLE licences (repo TEXT PRIMARY KEY, payload TEXT NOT NULL, eligible INTEGER NOT NULL)")
            db.execute("CREATE TABLE exact_hashes (digest TEXT PRIMARY KEY)")
            db.execute("CREATE TABLE signatures (id INTEGER PRIMARY KEY, signature TEXT NOT NULL)")
            db.execute("CREATE TABLE simhash_bands (band INTEGER NOT NULL, bucket INTEGER NOT NULL, signature_id INTEGER NOT NULL)")
            db.execute("CREATE INDEX simhash_lookup ON simhash_bands(band, bucket)")
            licence_failures = Counter()

            for row in _read_jsonl(licence_index_path):
                repo = row.get("repo_name")
                if not isinstance(repo, str) or not repo:
                    continue
                eligible = (
                    row.get("status") == "LICENSE_FOUND"
                    and row.get("spdx_id") in ALLOWED_SPDX
                    and _has_licence_evidence(row, licence_dir)
                    and _review_is_valid(row)
                )
                db.execute(
                    "INSERT OR REPLACE INTO licences(repo, payload, eligible) VALUES (?, ?, ?)",
                    (repo, json.dumps(row, ensure_ascii=False), int(eligible)),
                )
                if row.get("status") != "LICENSE_FOUND":
                    licence_failures[str(row.get("status", "missing_status"))] += 1
                elif row.get("spdx_id") not in ALLOWED_SPDX:
                    licence_failures["licence_not_allowlisted"] += 1
                elif not _has_licence_evidence(row, licence_dir):
                    licence_failures["licence_file_evidence_missing_or_invalid"] += 1
                elif not _review_is_valid(row):
                    licence_failures["human_review_missing_or_invalid"] += 1
            db.commit()

            licence_repo_count = db.execute("SELECT COUNT(*) FROM licences").fetchone()[0]
            gate1 = (
                expected_shards > 0
                and processed_shards == expected_shards
                and shard_manifest_valid
                and int(audit.get("malformed_records", -1)) == 0
                and bool(audit.get("licence_collection_complete", False))
                and licence_repo_count == repos_expected
            )
            split_files = {
                name: (temp_dir / f"{name}.jsonl").open("w", encoding="utf-8")
                for name in ("train", "validation", "test")
            }

            for row in _read_jsonl(records_path):
                counts["records_scanned"] += 1
                text = row.get("text")
                meta = row.get("meta")
                if not isinstance(text, str) or not text.strip() or not isinstance(meta, dict):
                    counts["invalid_shape"] += 1
                    continue
                flag = _private_or_pii({"text": text, "meta": meta})
                if flag:
                    counts[f"privacy_rejected_{flag}"] += 1
                    continue
                repo = meta.get("repo_name")
                if not isinstance(repo, str) or not repo:
                    repo_missing += 1
                    counts["missing_repo_licence"] += 1
                    continue
                licence_row = db.execute(
                    "SELECT payload, eligible FROM licences WHERE repo = ?", (repo,)
                ).fetchone()
                if licence_row is None:
                    repo_missing += 1
                    counts["missing_repo_licence"] += 1
                    continue
                if not licence_row[1]:
                    counts["licence_rejected"] += 1
                    continue
                lic = json.loads(licence_row[0])

                normalized = _normalise(text)
                digest = hashlib.sha256(normalized.encode()).hexdigest()
                inserted = db.execute(
                    "INSERT OR IGNORE INTO exact_hashes(digest) VALUES (?)", (digest,)
                ).rowcount
                if not inserted:
                    counts["exact_duplicates"] += 1
                    continue

                signature = _simhash(normalized)
                candidates = db.execute(
                    """SELECT DISTINCT s.signature
                       FROM simhash_bands AS b
                       JOIN signatures AS s ON s.id = b.signature_id
                       WHERE (b.band = 0 AND b.bucket = ?)
                          OR (b.band = 1 AND b.bucket = ?)
                          OR (b.band = 2 AND b.bucket = ?)
                          OR (b.band = 3 AND b.bucket = ?)
                          OR (b.band = 4 AND b.bucket = ?)
                          OR (b.band = 5 AND b.bucket = ?)
                          OR (b.band = 6 AND b.bucket = ?)
                          OR (b.band = 7 AND b.bucket = ?)""",
                    tuple((signature >> (band * 8)) & 0xff for band in range(8)),
                )
                if any(
                    (signature ^ int(candidate[0], 16)).bit_count() <= 7
                    for candidate in candidates
                ):
                    db.execute("DELETE FROM exact_hashes WHERE digest = ?", (digest,))
                    counts["near_duplicates"] += 1
                    continue

                signature_hex = f"{signature:016x}"
                cursor = db.execute(
                    "INSERT INTO signatures(signature) VALUES (?)", (signature_hex,)
                )
                signature_id = cursor.lastrowid
                db.executemany(
                    "INSERT INTO simhash_bands(band, bucket, signature_id) VALUES (?, ?, ?)",
                    ((band, (signature >> (band * 8)) & 0xff, signature_id)
                     for band in range(8)),
                )

                language = _language(text, meta)
                language_counts[language] += 1
                split = _split_for_repo(repo)
                clean = {
                    "text": text.strip(),
                    "source": f"GitHub repository {repo}",
                    "license": lic["spdx_id"],
                    "license_evidence_url": lic.get("html_url") or lic.get("license_url"),
                    "attribution": repo,
                    "language": language,
                    "content_sha256": digest,
                }
                split_files[split].write(json.dumps(clean, ensure_ascii=False) + "\n")
                counts["unique_eligible_records"] += 1
                split_counts[split] += 1
                if counts["records_scanned"] % 10000 == 0:
                    db.commit()
            db.commit()

            for key in (
                "records_scanned", "invalid_shape", "missing_repo_licence", "licence_rejected",
                "privacy_rejected_secret_pattern", "privacy_rejected_email", "privacy_rejected_url",
                "privacy_rejected_social_handle", "privacy_rejected_unicode_replacement_character",
                "privacy_rejected_phone_candidate",
                "exact_duplicates", "near_duplicates", "unique_eligible_records",
            ):
                counts.setdefault(key, 0)
            record_scan_complete = counts["records_scanned"] == int(audit.get("valid_json_records", -1))
            total = counts["unique_eligible_records"]
            split_integrity = all(split_counts[name] > 0 for name in ("train", "validation", "test"))
            scale_failures = []
            if total < min_records:
                scale_failures.append(f"Need {min_records} unique eligible records; found {total}.")
            for language in ("english-or-other", "urdu-script", "roman-urdu", "programming-code"):
                if language_counts[language] < min_language_count:
                    scale_failures.append(f"{language} needs {min_language_count}; found {language_counts[language]}.")

            gates = {
                "1_audit_completeness": {
                    "passed": gate1, "expected_shards": expected_shards,
                    "processed_shards": processed_shards, "shard_manifest_valid": shard_manifest_valid,
                    "expected_repositories": repos_expected, "licence_index_repositories": licence_repo_count,
                },
                "2_licence_and_human_review": {
                    "passed": not licence_failures and gate1 and counts["missing_repo_licence"] == 0,
                    "failures": dict(licence_failures),
                },
                "3_privacy_screening": {
                    "passed": record_scan_complete and counts["invalid_shape"] == 0,
                    "complete_record_scan": record_scan_complete, "scanned": counts["records_scanned"],
                    "rejected_flags": {k: v for k, v in counts.items() if k.startswith("privacy_rejected_")},
                },
                "4_exact_and_near_deduplication": {
                    "passed": record_scan_complete and counts["invalid_shape"] == 0,
                    "complete_record_scan": record_scan_complete,
                    "exact_duplicates": counts["exact_duplicates"], "near_duplicates": counts["near_duplicates"],
                },
                "5_deterministic_splits": {
                    "passed": split_integrity, "counts": dict(split_counts),
                    "method": "stable repository-grouped SHA-256 bucket 80/10/10",
                },
                "6_scale_and_language_coverage": {
                    "passed": not scale_failures, "unique_eligible_records": total,
                    "minimum_records": min_records, "language_counts": dict(language_counts),
                    "failures": scale_failures,
                },
            }
            all_passed = all(item["passed"] for item in gates.values())
            report = {
                "schema_version": 1,
                "decision": "ELIGIBLE_FOR_SEPARATE_HUMAN_TRAINING_APPROVAL" if all_passed else "BLOCKED",
                "training_started": False, "training_eligible": False,
                "gates": gates, "counts": dict(counts),
                "repo_licence_missing_records": repo_missing, "split_counts": dict(split_counts),
                "note": "Privacy-flagged and unlicensed records are excluded. Passing this automated gate is not legal advice or authorization to train; human approval remains required.",
            }
            (output_dir / "eligibility-report.json").write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8"
            )
            if all_passed:
                for name in ("train", "validation", "test"):
                    (temp_dir / f"{name}.jsonl").replace(output_dir / f"{name}.jsonl")
    finally:
        for stream in split_files.values():
            if not stream.closed:
                stream.close()
        for path in temp_dir.glob("*"):
            path.unlink(missing_ok=True)
        temp_dir.rmdir()

    return report

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", required=True, type=Path)
    parser.add_argument("--licence-index", required=True, type=Path)
    parser.add_argument("--licence-dir", required=True, type=Path,
                        help="Directory containing the exact saved licence files named by the licence index.")
    parser.add_argument("--shard-checksums", required=True, type=Path,
                        help="SHA-256 manifest generated by the pinned full-dataset audit; required for shard directories.")
    parser.add_argument("--audit-report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--min-records", type=int, default=1_000_000)
    parser.add_argument("--min-language-count", type=int, default=100)
    args = parser.parse_args()
    if args.min_records < 1 or args.min_language_count < 1:
        parser.error("minimum thresholds must be positive")
    report = run_gate(
        args.records, args.licence_index, args.audit_report, args.output,
        args.min_records, args.min_language_count, args.licence_dir,
        args.shard_checksums,
    )
    print(json.dumps(report, indent=2))
    return 0 if all(item["passed"] for item in report["gates"].values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
