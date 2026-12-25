#!/usr/bin/env python3
"""
Static & Cryptographic GGUF Security Auditor (zero external dependencies).

Checks:
1. Optional SHA-256 verification against expected hash (e.g. pinned Hugging Face LFS oid).
2. GGUF header parsing (magic, version, metadata KV pairs, tensor directory).
3. Inspection of `tokenizer.chat_template` (and any template metadata) for
   SSTI / prompt-injection / shell-execution indicators.
4. Trailing-bytes verification: verifies that no hidden payload is appended
   after the last tensor's data (mitigates post-tensor trojans).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
from typing import Any, BinaryIO, Callable

GGUF_MAGIC = b"GGUF"

# GGUF metadata value types
GGUF_TYPE_UINT8 = 0
GGUF_TYPE_INT8 = 1
GGUF_TYPE_UINT16 = 2
GGUF_TYPE_INT16 = 3
GGUF_TYPE_UINT32 = 4
GGUF_TYPE_INT32 = 5
GGUF_TYPE_FLOAT32 = 6
GGUF_TYPE_BOOL = 7
GGUF_TYPE_STRING = 8
GGUF_TYPE_ARRAY = 9
GGUF_TYPE_UINT64 = 10
GGUF_TYPE_INT64 = 11
GGUF_TYPE_FLOAT64 = 12

SCALAR_FORMATS: dict[int, tuple[str, int]] = {
    GGUF_TYPE_UINT8: ("<B", 1),
    GGUF_TYPE_INT8: ("<b", 1),
    GGUF_TYPE_UINT16: ("<H", 2),
    GGUF_TYPE_INT16: ("<h", 2),
    GGUF_TYPE_UINT32: ("<I", 4),
    GGUF_TYPE_INT32: ("<i", 4),
    GGUF_TYPE_FLOAT32: ("<f", 4),
    GGUF_TYPE_BOOL: ("<?", 1),
    GGUF_TYPE_UINT64: ("<Q", 8),
    GGUF_TYPE_INT64: ("<q", 8),
    GGUF_TYPE_FLOAT64: ("<d", 8),
}

# GGML tensor type -> (block_size, type_size_in_bytes)
# Covers ggml types through modern 2026 llama.cpp formats.
GGML_TYPES: dict[int, tuple[int, int]] = {
    0: (1, 4),       # F32
    1: (1, 2),       # F16
    2: (32, 18),     # Q4_0
    3: (32, 20),     # Q4_1
    6: (32, 22),     # Q5_0
    7: (32, 24),     # Q5_1
    8: (32, 34),     # Q8_0
    9: (32, 36),     # Q8_1
    10: (256, 84),   # Q2_K
    11: (256, 110),  # Q3_K
    12: (256, 144),  # Q4_K
    13: (256, 176),  # Q5_K
    14: (256, 210),  # Q6_K
    15: (256, 292),  # Q8_K
    16: (256, 66),   # IQ2_XXS
    17: (256, 74),   # IQ2_XS
    18: (256, 98),   # IQ3_XXS
    19: (256, 56),   # IQ1_S
    20: (32, 18),    # IQ4_NL
    21: (256, 110),  # IQ3_S
    22: (256, 82),   # IQ2_S
    23: (256, 136),  # IQ4_XS
    24: (1, 1),      # I8
    25: (1, 2),      # I16
    26: (1, 4),      # I32
    27: (1, 8),      # I64
    28: (1, 8),      # F64
    29: (256, 56),   # IQ1_M
    30: (1, 2),      # BF16
    34: (256, 54),   # TQ1_0
    35: (256, 66),   # TQ2_0
    39: (32, 17),    # MXFP4
    40: (32, 18),    # NVFP4 (best-effort)
}

SUSPICIOUS_PATTERNS: list[tuple[str, str]] = [
    (r"__class__|__mro__|__subclasses__|__globals__|__builtins__|__import__", "Jinja2 SSTI primitive"),
    (r"\b(powershell|pwsh|cmd\.exe|bash\s+-c|sh\s+-c|/bin/sh|/bin/bash)\b", "Shell execution keyword"),
    (r"\b(curl|wget|Invoke-WebRequest|iwr|certutil|bitsadmin)\b", "Remote download command"),
    (r"\b(os\.system|subprocess|popen|eval\(|exec\()", "Code execution call"),
    (r"https?://[^\s'\"<>]+", "Embedded URL"),
    (r"[A-Za-z0-9+/]{80,}={0,2}", "Long base64-like blob"),
]


def read_exact(f: BinaryIO, n: int) -> bytes:
    data = f.read(n)
    if len(data) != n:
        raise EOFError(f"Unexpected EOF: needed {n} bytes, got {len(data)}")
    return data


def read_u32(f: BinaryIO) -> int:
    return struct.unpack("<I", read_exact(f, 4))[0]


def read_u64(f: BinaryIO) -> int:
    return struct.unpack("<Q", read_exact(f, 8))[0]


def read_string(f: BinaryIO) -> str:
    length = read_u64(f)
    if length > 64 * 1024 * 1024:
        raise ValueError(f"Suspiciously large string length in GGUF header: {length}")
    raw = read_exact(f, length)
    return raw.decode("utf-8", errors="replace")


def skip_or_read_value(f: BinaryIO, vtype: int, keep_large_array: bool = False) -> Any:
    if vtype in SCALAR_FORMATS:
        fmt, size = SCALAR_FORMATS[vtype]
        return struct.unpack(fmt, read_exact(f, size))[0]
    if vtype == GGUF_TYPE_STRING:
        return read_string(f)
    if vtype == GGUF_TYPE_ARRAY:
        elem_type = read_u32(f)
        count = read_u64(f)
        if elem_type in SCALAR_FORMATS and not keep_large_array:
            _, size = SCALAR_FORMATS[elem_type]
            f.seek(count * size, os.SEEK_CUR)
            return f"<array[{count}] of type {elem_type}>"
        if elem_type == GGUF_TYPE_STRING and not keep_large_array and count > 64:
            for _ in range(count):
                length = read_u64(f)
                f.seek(length, os.SEEK_CUR)
            return f"<string_array[{count}]>"
        return [skip_or_read_value(f, elem_type, keep_large_array) for _ in range(count)]
    raise ValueError(f"Unknown GGUF metadata type: {vtype}")


def align_up(offset: int, alignment: int) -> int:
    rem = offset % alignment
    return offset if rem == 0 else offset + (alignment - rem)


def compute_sha256(path: str, progress_cb: Callable[[int, int], None] | None = None) -> str:
    h = hashlib.sha256()
    total = os.path.getsize(path)
    done = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            done += len(chunk)
            if progress_cb:
                progress_cb(done, total)
    return h.hexdigest()


def audit_gguf_dict(
    path: str,
    expected_sha256: str | None = None,
    skip_sha256: bool = False,
    progress_cb: Callable[[int, int], None] | None = None,
) -> dict[str, Any]:
    """Run full static + cryptographic audit and return a structured report dict."""
    if not os.path.isfile(path):
        return {
            "passed": False,
            "path": path,
            "filename": os.path.basename(path),
            "issues": [f"File not found: {path}"],
            "warnings": [],
        }

    file_size = os.path.getsize(path)
    issues: list[str] = []
    warnings: list[str] = []
    report: dict[str, Any] = {
        "passed": False,
        "path": path,
        "filename": os.path.basename(path),
        "file_size": file_size,
        "sha256": None,
        "expected_sha256": expected_sha256,
        "sha256_match": None,
        "gguf_version": None,
        "tensor_count": 0,
        "kv_count": 0,
        "model_name": None,
        "architecture": None,
        "context_length": None,
        "expert_count": None,
        "file_type": None,
        "alignment": 32,
        "trailing_bytes": None,
        "templates": {},
        "template_hits": [],
        "issues": issues,
        "warnings": warnings,
    }

    # 1. SHA-256 verification
    if not skip_sha256:
        actual_sha = compute_sha256(path, progress_cb=progress_cb)
        report["sha256"] = actual_sha
        if expected_sha256:
            match = actual_sha.lower() == expected_sha256.lower()
            report["sha256_match"] = match
            if not match:
                issues.append(
                    f"SHA-256 MISMATCH! Expected {expected_sha256}, got {actual_sha}. "
                    "The upstream file may have changed or been tampered with."
                )
    elif expected_sha256:
        warnings.append("SHA-256 verification skipped despite expected hash provided.")

    # 2. Parse GGUF header + metadata + tensor table
    try:
        with open(path, "rb") as f:
            magic = read_exact(f, 4)
            if magic != GGUF_MAGIC:
                issues.append(f"Invalid GGUF magic bytes: {magic!r}")
                return report

            version = read_u32(f)
            if version not in (2, 3):
                warnings.append(f"Unusual GGUF version: {version}")
            tensor_count = read_u64(f)
            kv_count = read_u64(f)
            report["gguf_version"] = version
            report["tensor_count"] = tensor_count
            report["kv_count"] = kv_count

            metadata: dict[str, Any] = {}
            template_keys: dict[str, str] = {}
            for _ in range(kv_count):
                key = read_string(f)
                vtype = read_u32(f)
                val = skip_or_read_value(f, vtype)
                metadata[key] = val
                if isinstance(val, str) and (
                    "template" in key.lower() or "script" in key.lower() or "prompt" in key.lower()
                ):
                    template_keys[key] = val

            alignment = int(metadata.get("general.alignment", 32))
            arch = metadata.get("general.architecture", "unknown")
            name = metadata.get("general.name", os.path.basename(path))
            ftype = metadata.get("general.file_type", "unknown")
            ctx_len = next(
                (int(v) for k, v in metadata.items() if k.endswith(".context_length") and isinstance(v, int)),
                None,
            )
            exp_cnt = next(
                (int(v) for k, v in metadata.items() if k.endswith(".expert_count") and isinstance(v, int)),
                None,
            )

            report["alignment"] = alignment
            report["architecture"] = arch
            report["model_name"] = name
            report["file_type"] = ftype
            report["context_length"] = ctx_len
            report["expert_count"] = exp_cnt
            report["templates"] = template_keys

            # 3. Inspect chat templates / suspicious strings
            for k, tmpl in template_keys.items():
                for pattern, label in SUSPICIOUS_PATTERNS:
                    for m in re.finditer(pattern, tmpl, re.IGNORECASE):
                        snippet = m.group(0)[:120]
                        report["template_hits"].append({"key": k, "label": label, "match": snippet})
                        issues.append(f"Suspicious pattern in {k} ({label}): {snippet!r}")

            # 4. Parse tensor directory and verify trailing bytes
            max_end_rel = 0
            unknown_types: set[int] = set()
            for _ in range(tensor_count):
                _tname = read_string(f)
                n_dims = read_u32(f)
                n_elems = 1
                for _d in range(n_dims):
                    n_elems *= read_u64(f)
                ttype = read_u32(f)
                toffset = read_u64(f)

                if ttype in GGML_TYPES:
                    blk, tsize = GGML_TYPES[ttype]
                    tbytes = ((n_elems + blk - 1) // blk) * tsize
                    end_rel = toffset + tbytes
                    if end_rel > max_end_rel:
                        max_end_rel = end_rel
                else:
                    unknown_types.add(ttype)

            data_start = align_up(f.tell(), alignment)
            expected_min_end = align_up(data_start + max_end_rel, alignment)
            trailing = file_size - expected_min_end
            report["data_start"] = data_start
            report["expected_data_end"] = expected_min_end
            report["trailing_bytes"] = trailing

            if unknown_types:
                warnings.append(
                    f"Unknown GGML tensor type IDs ({sorted(unknown_types)}); trailing-byte check is approximate."
                )
            else:
                if trailing < 0:
                    issues.append(f"File truncated! Missing {-trailing:,} bytes.")
                elif trailing > 4096:
                    issues.append(
                        f"LARGE TRAILING PAYLOAD DETECTED ({trailing:,} bytes after last tensor)! "
                        "Possible post-tensor trojan. DO NOT RUN."
                    )
                elif trailing > 0:
                    warnings.append(f"Minor trailing padding: {trailing} bytes (<= 4096).")
    except Exception as exc:
        issues.append(f"GGUF binary parse error: {exc}")

    report["passed"] = len(issues) == 0
    return report


def audit_gguf(
    path: str,
    expected_sha256: str | None,
    skip_sha256: bool,
    show_template: bool,
    json_out: bool = False,
) -> int:
    report = audit_gguf_dict(path, expected_sha256=expected_sha256, skip_sha256=skip_sha256)
    if json_out:
        out = dict(report)
        if not show_template:
            out["templates"] = {k: f"<{len(v)} chars>" for k, v in report.get("templates", {}).items()}
        print(json.dumps(out, indent=2))
        return 0 if report["passed"] else 1

    if not os.path.isfile(path):
        print(f"[ERROR] File not found: {path}", file=sys.stderr)
        return 2

    print(f"=== GGUF Security Audit: {report['filename']} ===")
    print(f"Path      : {report['path']}")
    print(f"File size : {report['file_size']:,} bytes ({report['file_size'] / (1024**3):.2f} GiB)")
    if report["sha256"]:
        print(f"SHA-256   : {report['sha256']}")
        if report["sha256_match"] is True:
            print("[OK] SHA-256 matches expected hash.")
    if report["gguf_version"] is not None:
        print(
            f"Header    : GGUF v{report['gguf_version']}, tensors={report['tensor_count']}, "
            f"metadata_kv={report['kv_count']}"
        )
        print(
            f"Model     : name={report['model_name']!r}, arch={report['architecture']!r}, "
            f"ctx={report['context_length']}, alignment={report['alignment']}"
        )
    if report.get("templates"):
        for k, tmpl in report["templates"].items():
            hits = [h for h in report["template_hits"] if h["key"] == k]
            if not hits:
                print(f"[OK] Template {k} ({len(tmpl)} chars): clean.")
            if show_template or hits:
                print(f"\n--- {k} ---\n{tmpl}\n--- end ---")
    if report.get("trailing_bytes") is not None:
        print(f"Trailing  : {report['trailing_bytes']:,} bytes")

    print("\n=== Audit Result ===")
    for w in report["warnings"]:
        print(f"[WARN] {w}")
    for i in report["issues"]:
        print(f"[FAIL] {i}")
    if report["passed"]:
        print("[PASS] GGUF file passed all static security checks.")
        return 0
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Static & cryptographic security auditor for GGUF files.")
    parser.add_argument("file", help="Path to .gguf file")
    parser.add_argument("--sha256", default=None, help="Expected SHA-256 hex digest")
    parser.add_argument("--skip-sha256", action="store_true", help="Skip SHA-256 computation")
    parser.add_argument("--show-template", action="store_true", help="Print full chat template(s)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()
    return audit_gguf(args.file, args.sha256, args.skip_sha256, args.show_template, json_out=args.json)


if __name__ == "__main__":
    sys.exit(main())
