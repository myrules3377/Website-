"""Prepare a licence/provenance-aware coding corpus into deterministic splits.

Input JSONL records require: text, source, and license.
This tool does not download data or certify that a claimed licence is true.
Only process data you created or are authorised to reuse.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
    re.compile(r"""(?i)(?:api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['"][^'"]{12,}['"]"""),
]
EMAIL_PATTERN = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE_CANDIDATE_PATTERN = re.compile(r"(?<!\w)\+?(?:\d[\s()./-]?){9,14}\d(?!\w)")
IPV4_PATTERN = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
DATE_PATTERN = re.compile(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$")
PROJECT_AUTHORED_SOURCES = {
    "MY OWN AI CODE STUDIO original multilingual programming foundations curriculum, authored for this project":
        "Project-original educational content; authorized for this repository",
    "MY OWN AI CODE STUDIO original programming curriculum":
        "Project-original educational content; authorized for this repository",
    "MY OWN AI CODE STUDIO original 200-lesson coding problem-solving curriculum, authored for this project":
        "Project-original educational content; authorized for this repository",
    "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project":
        "Project-original educational content; authorized for this repository",
    "Original project-authored educational curriculum for MY OWN VIP AI CODE STUDIO":
        "Project-original educational content; authorized for this repository",
    "MY OWN project-authored deterministic reasoning curriculum":
        "Project-original synthetic educational examples; authorized for this repository",
    "MY OWN VIP AI Code Studio original deterministic coding curriculum":
        "Project-original generated educational examples; authorized for this repository",
    "MY OWN VIP AI Code Studio original Phase 6 coding curriculum":
        "Project-original synthetic educational examples; authorized for this repository",
}


def _contains_pii(text: str) -> bool:
    """Detect email and plausible phone numbers while avoiding common IP/date false positives."""
    if EMAIL_PATTERN.search(text):
        return True
    for match in PHONE_CANDIDATE_PATTERN.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if not 10 <= len(digits) <= 15:
            continue
        if IPV4_PATTERN.fullmatch(candidate) or DATE_PATTERN.fullmatch(candidate):
            continue
        if "." in candidate and not any(char in candidate for char in "+-() /"):
            groups = candidate.split(".")
            if len(groups) == 4 and all(group.isdigit() and 0 <= int(group) <= 255 for group in groups):
                continue
        return True
    return False

LICENSE_REGISTRY_PATH = Path(__file__).with_name("license_registry.json")
LICENSE_REGISTRY = json.loads(LICENSE_REGISTRY_PATH.read_text(encoding="utf-8"))["sources"]


def _has_valid_review_metadata(entry: dict) -> bool:
    """Require reviewer identity, notes, and an ISO-8601 timestamp with timezone."""
    if not all(
        isinstance(entry.get(field), str) and entry[field].strip()
        for field in ("reviewed_by", "reviewed_at", "review_notes")
    ):
        return False
    try:
        reviewed_at = datetime.fromisoformat(entry["reviewed_at"].replace("Z", "+00:00"))
    except ValueError:
        return False
    return reviewed_at.tzinfo is not None and reviewed_at.utcoffset() is not None


def _has_complete_provenance(item: dict, source: str, license_name: str) -> bool:
    """Check external records against the repository-controlled human-review registry."""
    expected_internal_license = PROJECT_AUTHORED_SOURCES.get(source)
    if expected_internal_license is not None:
        return license_name == expected_internal_license
    if item.get("license_review_status") != "approved":
        return False
    source_names = {value.strip() for value in source.split("|") if value.strip()}
    source_urls = {value.strip() for value in str(item.get("source_url", "")).split("|") if value.strip()}
    evidence_urls = {value.strip() for value in str(item.get("license_evidence_url", "")).split("|") if value.strip()}
    attributions = {value.strip() for value in str(item.get("attribution", "")).split("|") if value.strip()}
    if not source_names:
        return False
    expected_urls, expected_evidence, expected_attributions = set(), set(), set()
    for source_name in source_names:
        entry = LICENSE_REGISTRY.get(source_name)
        if not isinstance(entry, dict) or entry.get("review_status") != "approved":
            return False
        if not _has_valid_review_metadata(entry):
            return False
        if entry.get("license") != license_name:
            return False
        expected_urls.add(entry.get("source_url"))
        expected_evidence.add(entry.get("license_evidence_url"))
        expected_attributions.add(entry.get("attribution"))
    return (
        source_urls == expected_urls
        and evidence_urls == expected_evidence
        and attributions == expected_attributions
        and all(isinstance(value, str) and value.startswith("https://")
                for value in source_urls | evidence_urls)
    )



def _normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def _category(text: str) -> str:
    match = re.search(r"(?m)^Category:\s*([^\r\n]+)", text)
    return match.group(1).strip().casefold() if match else "uncategorized"


def _language_family(text: str, category: str, declared: object = None) -> str:
    # Tolerate a JSON/text fixture that contains a literal escaped newline.
    category = category.split("\\n", 1)[0].strip()
    if isinstance(declared, str) and declared.strip():
        return declared.strip().casefold()
    if any(0x0600 <= ord(char) <= 0x077F for char in text):
        return "urdu-script"
    words = set(re.findall(r"[a-z]+", text.casefold()))
    roman_urdu_hints = {"mujhe", "hai", "hain", "ka", "ki", "ke", "mein", "aur",
                        "kya", "nahi", "yeh", "agar", "kaise", "karo", "karna",
                        "aap", "ap", "samjhao", "likho", "banao"}
    if len(words & roman_urdu_hints) >= 2:
        return "roman-urdu"
    code_categories = {"python", "javascript", "html", "css", "java", "kotlin",
                       "c", "cpp", "c++", "c#", "sql", "dart", "rust", "go",
                       "typescript", "php", "ruby", "swift", "bash", "json"}
    if category in code_categories or any(token in text for token in ("def ", "function ", "const ", "SELECT ", "import ")):
        return "programming-code"
    return "english-or-other"


def audit_scale_eligible_splits(split_records: dict[str, list[dict]]) -> dict:
    """Count unique eligible records and detect cross-split leakage.

    Supplementary records marked scale_eligible=False remain available for SFT,
    but never inflate corpus-size or language-coverage thresholds.
    """
    required_splits = ("train", "validation", "test")
    missing = [name for name in required_splits if name not in split_records]
    if missing:
        raise ValueError(f"Missing required dataset splits: {', '.join(missing)}")

    raw_unique_counts: dict[str, int] = {}
    eligible_unique_counts: dict[str, int] = {}
    cross_split_overlaps: dict[str, int] = {}
    language_counts: Counter[str] = Counter()
    seen_across_splits: set[str] = set()

    for split in required_splits:
        raw_by_digest: dict[str, dict] = {}
        eligible_by_digest: dict[str, dict] = {}
        for index, item in enumerate(split_records[split]):
            if not isinstance(item, dict) or not isinstance(item.get("text"), str) or not item["text"].strip():
                raise ValueError(f"{split}[{index}] must contain non-empty text")
            digest = hashlib.sha256(_normalize(item["text"]).encode("utf-8")).hexdigest()
            raw_by_digest.setdefault(digest, item)
            if item.get("scale_eligible") is not False:
                eligible_by_digest.setdefault(digest, item)

        raw_digests = set(raw_by_digest)
        cross_split_overlaps[split] = len(seen_across_splits.intersection(raw_digests))
        seen_across_splits.update(raw_digests)
        raw_unique_counts[split] = len(raw_digests)
        eligible_unique_counts[split] = len(eligible_by_digest)

        for item in eligible_by_digest.values():
            category = str(item.get("category") or _category(item["text"]))
            declared_language = item.get("language")
            if not isinstance(declared_language, str) or not declared_language.strip():
                locale_map = {
                    "roman-ur": "roman-urdu",
                    "ur": "urdu-script",
                    "code": "programming-code",
                }
                declared_language = locale_map.get(item.get("locale"))
            language = _language_family(item["text"], category, declared_language)
            language_counts[language] += 1

    return {
        "raw_unique_split_counts_including_templates": raw_unique_counts,
        "scale_eligible_unique_split_counts": eligible_unique_counts,
        "cross_split_overlap_counts": cross_split_overlaps,
        "language_counts": dict(sorted(language_counts.items())),
    }


def prepare_records(records: list[dict]) -> tuple[dict[str, list[dict]], dict]:
    splits = {"train": [], "validation": [], "test": []}
    seen: set[str] = set()
    report = {
        "accepted": 0, "duplicates": 0, "rejected": 0, "secret_flagged": 0, "pii_flagged": 0, "provenance_rejected": 0, "license_review_pending": 0,
        "split_counts": {}, "category_counts": {}, "category_split_counts": {},
        "license_counts": {}, "source_counts": {}, "language_counts": {},
        "language_split_counts": {}, "warnings": [],
    }
    categories: Counter[str] = Counter()
    category_splits: dict[str, Counter[str]] = defaultdict(Counter)
    licenses: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    languages: Counter[str] = Counter()
    language_splits: dict[str, Counter[str]] = defaultdict(Counter)

    for item in records:
        if not isinstance(item, dict):
            report["rejected"] += 1
            continue
        text, source, license_name = item.get("text"), item.get("source"), item.get("license")
        if not all(isinstance(value, str) and value.strip() for value in (text, source, license_name)):
            report["rejected"] += 1
            continue
        if len(text.encode("utf-8")) > 100_000:
            report["rejected"] += 1
            continue
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            report["secret_flagged"] += 1
            report["rejected"] += 1
            continue
        if _contains_pii(text):
            report["pii_flagged"] += 1
            report["rejected"] += 1
            continue
        if not _has_complete_provenance(item, source.strip(), license_name.strip()):
            report["provenance_rejected"] += 1
            if source.strip() not in PROJECT_AUTHORED_SOURCES:
                names = [value.strip() for value in source.split("|") if value.strip()]
                registry_pending = any(
                    LICENSE_REGISTRY.get(name, {}).get("review_status") != "approved"
                    for name in names
                )
                if item.get("license_review_status") != "approved" or registry_pending:
                    report["license_review_pending"] += 1
            report["rejected"] += 1
            continue

        digest = hashlib.sha256(_normalize(text).encode("utf-8")).hexdigest()
        if digest in seen:
            report["duplicates"] += 1
            continue
        seen.add(digest)
        bucket = int(digest[:8], 16) % 100
        split = "train" if bucket < 80 else "validation" if bucket < 90 else "test"
        category = _category(text)
        language = _language_family(text, category, item.get("language"))
        clean_source, clean_license = source.strip()[:300], license_name.strip()[:100]
        prepared_record = {
            "text": text.strip(), "source": clean_source, "license": clean_license,
            "content_sha256": digest, "category": category, "language": language,
        }
        # Preserve provenance and the explicit exclusion of generated templates from corpus-scale counts.
        if item.get("scale_eligible") is False:
            prepared_record["scale_eligible"] = False
        for metadata_field in ("source_url", "license_evidence_url", "license_review_status", "attribution", "original_record_sha256", "source_record_id", "source_revision", "prompt", "expected_answer", "locale"):
            metadata_value = item.get(metadata_field)
            if isinstance(metadata_value, str) and metadata_value.strip():
                prepared_record[metadata_field] = metadata_value.strip()[:5000]
        splits[split].append(prepared_record)
        report["accepted"] += 1
        categories[category] += 1
        category_splits[category][split] += 1
        languages[language] += 1
        language_splits[language][split] += 1
        licenses[clean_license] += 1
        sources[clean_source] += 1

    report["split_counts"] = {key: len(value) for key, value in splits.items()}
    report["category_counts"] = dict(sorted(categories.items()))
    report["category_split_counts"] = {
        category: {split: counts.get(split, 0) for split in splits}
        for category, counts in sorted(category_splits.items())
    }
    report["license_counts"] = dict(sorted(licenses.items()))
    report["source_counts"] = dict(sorted(sources.items()))
    report["language_counts"] = dict(sorted(languages.items()))
    report["language_split_counts"] = {
        language: {split: counts.get(split, 0) for split in splits}
        for language, counts in sorted(language_splits.items())
    }
    report["dataset_scale_assessment"] = (
        "small_prototype" if report["accepted"] < 10_000
        else "development_corpus" if report["accepted"] < 100_000
        else "large_candidate_requires_independent_review"
    )
    if report["accepted"] < 10_000:
        report["warnings"].append("Corpus is below 10,000 unique records; it is not sufficient evidence for a useful universal foundation model.")
    if report["language_counts"].get("urdu-script", 0) < 100:
        report["warnings"].append("Urdu-script coverage is below the 100-record development target.")
    if report["language_counts"].get("roman-urdu", 0) < 100:
        report["warnings"].append("Roman Urdu coverage is below the 100-record development target.")
    if report["accepted"] == 0:
        report["warnings"].append("No usable records were accepted.")
    if any(count == 0 for count in report["split_counts"].values()):
        report["warnings"].append("At least one split is empty; add more unique records before training/evaluation.")
    if report["rejected"]:
        report["warnings"].append("Rejected records require review before training.")
    if report["provenance_rejected"]:
        report["warnings"].append("External records without HTTPS source/evidence URLs, creator attribution, and explicit human licence approval were rejected.")
    if report["license_review_pending"]:
        report["warnings"].append("External licence review is pending; these records are blocked from training.")
    if report["pii_flagged"]:
        report["warnings"].append("Records containing email-like or phone-like personal data were rejected.")
    report["policy_note"] = "External records are checked against the repository-controlled licence registry; a human reviewer must approve each source there. Metadata alone never certifies legal permission."
    report["quality_note"] = "Review per-category split coverage and provenance; tiny corpora may not populate every split."
    return splits, report


def prepare_file(input_path: Path, output_dir: Path) -> dict:
    raw = input_path.read_bytes()
    records = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc
    splits, report = prepare_records(records)
    report["input_sha256"] = hashlib.sha256(raw).hexdigest()
    report["input_records"] = len(records)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, items in splits.items():
        (output_dir / f"{name}.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items),
            encoding="utf-8",
        )
    (output_dir / "dataset-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


def evaluate_quality_gate(report: dict, *, min_records: int = 0,
                          required_languages: list[str] | None = None,
                          min_language_count: int = 0) -> list[str]:
    """Return unmet dataset thresholds without pretending to verify legal ownership."""
    if min_records < 0 or min_language_count < 0:
        raise ValueError("Dataset quality thresholds must be non-negative")
    failures = []
    if report.get("accepted", 0) < min_records:
        failures.append(f"Need at least {min_records} unique records; found {report.get('accepted', 0)}.")
    counts = report.get("language_counts", {})
    for language in required_languages or []:
        actual = int(counts.get(language, 0))
        if actual < min_language_count:
            failures.append(f"Language family {language!r} needs {min_language_count} records; found {actual}.")
    for split in ("train", "validation", "test"):
        if int(report.get("split_counts", {}).get(split, 0)) == 0:
            failures.append(f"Required {split} split is empty.")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate provenance fields, deduplicate, scan secrets and audit/split a JSONL coding dataset.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--min-records", type=int, default=0,
                        help="Fail the quality gate unless at least this many unique records were accepted.")
    parser.add_argument("--required-language", action="append", default=[],
                        help="Require a language family; repeat for each family, e.g. urdu-script and roman-urdu.")
    parser.add_argument("--min-language-count", type=int, default=1,
                        help="Minimum number of records required for each --required-language.")
    args = parser.parse_args()
    if args.min_records < 0 or args.min_language_count < 0:
        parser.error("Quality-gate thresholds must be non-negative.")
    report = prepare_file(args.input, args.output)
    failures = evaluate_quality_gate(
        report, min_records=args.min_records,
        required_languages=args.required_language,
        min_language_count=args.min_language_count,
    )
    report["quality_gate"] = {
        "passed": not failures, "minimum_records": args.min_records,
        "required_languages": args.required_language,
        "minimum_per_required_language": args.min_language_count,
        "failures": failures,
    }
    (args.output / "dataset-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
