"""Auto-installer for official llama.cpp binaries and 100%-verified Hugging Face GGUF downloads."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from core.catalog import CATALOG_BY_ID, verify_model_file

USER_AGENT = "local-llm-playbook/1.0"
LLAMA_RELEASES_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=15"


def detect_llama_server(root_dir: Path) -> dict[str, Any]:
    """Locate an existing llama-server binary (bundled bin/ first, then env var, then PATH)."""
    candidates: list[tuple[str, Path]] = [
        ("bundled", root_dir / "bin" / "llama-cpp" / "llama-server"),
    ]
    env_p = os.environ.get("LLAMA_SERVER_PATH")
    if env_p:
        candidates.append(("env", Path(env_p)))
    which_p = shutil.which("llama-server")
    if which_p:
        candidates.append(("system", Path(which_p)))

    for source, path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            ver = _probe_llama_version(path)
            return {
                "installed": True,
                "source": source,
                "path": str(path),
                "version": ver,
            }

    return {
        "installed": False,
        "source": None,
        "path": None,
        "version": None,
    }


def _probe_llama_version(binary: Path) -> str:
    try:
        env = dict(os.environ)
        lib_dir = str(binary.parent)
        env["LD_LIBRARY_PATH"] = f"{lib_dir}:{env.get('LD_LIBRARY_PATH', '')}".rstrip(":")
        env["DYLD_LIBRARY_PATH"] = f"{lib_dir}:{env.get('DYLD_LIBRARY_PATH', '')}".rstrip(":")
        proc = subprocess.run(
            [str(binary), "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            env=env,
        )
        out = (proc.stdout + "\n" + proc.stderr).strip()
        for line in out.splitlines():
            if "version:" in line.lower() or "llama" in line.lower():
                return line.strip()[:120]
        return out.splitlines()[0][:120] if out else "detected"
    except Exception:
        return "detected"


def _parse_cuda_tuple(ver_str: str | None) -> tuple[int, int]:
    if not ver_str:
        return (0, 0)
    parts = ver_str.split(".")
    try:
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    except Exception:
        return (0, 0)


def select_llama_release_assets(releases: list[dict[str, Any]], hw: dict[str, Any]) -> dict[str, Any]:
    """Choose the best matching official ggml-org/llama.cpp release tarball(s) for this OS/Arch/GPU."""
    os_name = hw["os"]
    arch = hw["arch"]
    backend = hw["gpu"]["backend"]
    cuda_tuple = _parse_cuda_tuple(hw["gpu"].get("cuda_version"))

    # Ordered list of (primary_pattern, optional_cudart_pattern, flavor_label)
    want_patterns: list[tuple[str, str | None, str]] = []
    if os_name == "darwin":
        if arch == "arm64":
            want_patterns.append(("bin-macos-arm64.tar.gz", None, "macOS Apple Silicon (Metal)"))
        else:
            want_patterns.append(("bin-macos-x64.tar.gz", None, "macOS Intel (CPU)"))
    else:
        if arch == "x86_64":
            if backend == "cuda":
                # Important: CUDA 13.2 drivers must use CUDA 12.8 binaries, only >= 13.5 uses 13.5!
                if cuda_tuple >= (13, 5):
                    want_patterns.append(
                        ("bin-ubuntu-cuda-13.5-x64.tar.gz", "cudart-llama-", "Linux x64 CUDA 13.5")
                    )
                want_patterns.append(
                    ("bin-ubuntu-cuda-12.8-x64.tar.gz", "cudart-llama-", "Linux x64 CUDA 12.8")
                )
                want_patterns.append(
                    ("bin-ubuntu-cuda-12.4-x64.tar.gz", "cudart-llama-", "Linux x64 CUDA 12.4")
                )
            elif backend == "vulkan":
                want_patterns.append(("bin-ubuntu-vulkan-x64.tar.gz", None, "Linux x64 Vulkan"))
            want_patterns.append(("bin-ubuntu-x64.tar.gz", None, "Linux x64 CPU"))
        elif arch == "arm64":
            if backend == "cuda" and cuda_tuple >= (13, 5):
                want_patterns.append(
                    ("bin-ubuntu-cuda-13.5-arm64.tar.gz", "cudart-llama-", "Linux arm64 CUDA 13.5")
                )
            want_patterns.append(("bin-ubuntu-arm64.tar.gz", None, "Linux arm64 CPU"))

    for rel in releases:
        assets = rel.get("assets") or []
        if not assets:
            continue
        tag = rel.get("tag_name", "")
        for suffix, cudart_prefix, flavor in want_patterns:
            primary = next(
                (a for a in assets if a["name"].endswith(suffix) and not a["name"].startswith("cudart-")),
                None,
            )
            if not primary:
                continue
            extra = None
            if cudart_prefix:
                extra = next(
                    (a for a in assets if a["name"].startswith(cudart_prefix) and a["name"].endswith(suffix)),
                    None,
                )
            return {
                "tag": tag,
                "flavor": flavor,
                "primary": primary,
                "cudart": extra,
            }

    raise RuntimeError(
        f"No compatible prebuilt llama.cpp release found for {os_name}/{arch}/{backend}. "
        "You can install llama.cpp manually (e.g. `brew install llama.cpp`) or set LLAMA_SERVER_PATH."
    )


def _download_file(
    url: str,
    dest_path: Path,
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
    cancel_event: threading.Event | None = None,
    label: str = "",
    expected_total: int | None = None,
) -> None:
    """Download a file with HTTP Range resume support and live progress reporting."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    existing = dest_path.stat().st_size if dest_path.is_file() else 0
    headers = {"User-Agent": USER_AGENT}
    mode = "wb"
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"
        mode = "ab"

    req = urllib.request.Request(url, headers=headers)
    try:
        resp = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as e:
        if e.code == 416 and existing > 0:
            # Already fully downloaded
            return
        raise

    with resp:
        status = getattr(resp, "status", 200)
        if status == 200 and existing > 0:
            # Server ignored Range header; restart from zero
            existing = 0
            mode = "wb"
        cl = resp.headers.get("Content-Length")
        total = (existing + int(cl)) if cl and cl.isdigit() else (expected_total or 0)
        done = existing
        t0 = time.monotonic()
        last_emit = 0.0

        with open(dest_path, mode) as out:
            while True:
                if cancel_event and cancel_event.is_set():
                    raise InterruptedError("Download cancelled by user.")
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                now = time.monotonic()
                if progress_cb and (now - last_emit >= 0.25 or (total and done >= total)):
                    elapsed = max(0.05, now - t0)
                    speed_mb = ((done - existing) / (1024 * 1024)) / elapsed
                    pct = round((done / total) * 100.0, 1) if total else 0.0
                    eta = round(((total - done) / max(1.0, (done - existing) / elapsed)), 1) if total and done > existing else None
                    progress_cb(
                        {
                            "phase": "downloading",
                            "label": label,
                            "bytes_done": done,
                            "bytes_total": total,
                            "percent": pct,
                            "speed_mb_s": round(speed_mb, 1),
                            "eta_s": eta,
                        }
                    )
                    last_emit = now


def _extract_tar_flat(tar_path: Path, target_dir: Path) -> None:
    """Safely extract tar.gz contents into target_dir, flattening any single top-level build/bin dir."""
    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        with tarfile.open(tar_path, "r:*") as tf:
            # Path traversal guard
            for m in tf.getmembers():
                dest = (tmp_path / m.name).resolve()
                if not str(dest).startswith(str(tmp_path.resolve())):
                    raise ValueError(f"Unsafe archive member path: {m.name}")
            tf.extractall(tmp_path)

        # Copy all files/symlinks containing llama-server and shared libraries into target_dir
        for root, _, files in os.walk(tmp_path):
            rpath = Path(root)
            for name in files:
                src = rpath / name
                dst = target_dir / name
                if dst.exists() or dst.is_symlink():
                    dst.unlink()
                if src.is_symlink():
                    os.symlink(os.readlink(src), dst)
                else:
                    shutil.copy2(src, dst)
        srv = target_dir / "llama-server"
        if srv.is_file():
            srv.chmod(srv.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def install_llama_cpp(
    root_dir: Path,
    hw: dict[str, Any],
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Download and install official ggml-org/llama.cpp binaries (with Homebrew fallback on macOS)."""
    emit = progress_cb or (lambda _: None)
    emit({"phase": "fetching_release", "message": "Querying official ggml-org/llama.cpp releases..."})

    try:
        req = urllib.request.Request(LLAMA_RELEASES_API, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            releases = json.loads(r.read().decode("utf-8"))
        plan = select_llama_release_assets(releases, hw)
    except Exception as exc:
        if hw["os"] == "darwin" and shutil.which("brew"):
            emit({"phase": "brew_fallback", "message": f"GitHub release unavailable ({exc}); running brew install llama.cpp..."})
            subprocess.run(["brew", "install", "llama.cpp"], check=True)
            return detect_llama_server(root_dir)
        raise

    target_dir = root_dir / "bin" / "llama-cpp"
    with tempfile.TemporaryDirectory() as dl_tmp:
        dl_dir = Path(dl_tmp)
        archives = [plan["primary"]] + ([plan["cudart"]] if plan["cudart"] else [])
        for asset in archives:
            tar_file = dl_dir / asset["name"]
            emit(
                {
                    "phase": "downloading",
                    "label": asset["name"],
                    "message": f"Downloading {asset['name']} ({plan['flavor']}, {plan['tag']})...",
                }
            )
            _download_file(
                asset["browser_download_url"],
                tar_file,
                progress_cb=emit,
                cancel_event=cancel_event,
                label=asset["name"],
                expected_total=asset.get("size"),
            )
            emit({"phase": "extracting", "label": asset["name"], "message": f"Extracting {asset['name']}..."})
            _extract_tar_flat(tar_file, target_dir)

    info = detect_llama_server(root_dir)
    if not info["installed"]:
        raise RuntimeError("Extraction finished, but llama-server binary was not found.")
    info["tag"] = plan["tag"]
    info["flavor"] = plan["flavor"]
    emit({"phase": "done", "message": f"Installed llama.cpp {plan['tag']} ({plan['flavor']}).", "engine": info})
    return info


def _download_and_verify_single(
    url: str,
    filename: str,
    expected_sha256: str | None,
    expected_size: int | None,
    models_dir: Path,
    emit: Callable[[dict[str, Any]], None],
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Download one GGUF file into models_dir and enforce strict verify_gguf.py checks before promoting."""
    import verify_gguf
    from core.catalog import save_audit_cache_entry

    models_dir.mkdir(parents=True, exist_ok=True)
    final_path = models_dir / os.path.basename(filename)
    part_path = models_dir / (os.path.basename(filename) + ".part")

    if final_path.is_file():
        emit({"phase": "verifying", "label": filename, "message": f"{filename} already exists; verifying SHA-256 & GGUF safety..."})
        audit = verify_model_file(models_dir, final_path, expected_sha256=expected_sha256, force=True)
        if not audit.get("passed"):
            raise PermissionError(f"Existing file '{filename}' failed security audit: " + "; ".join(audit.get("issues", [])))
        return {"path": str(final_path), "audit": audit}

    size_str = f" ({expected_size/(1024**3):.2f} GiB)" if expected_size and expected_size > 200 * 1024 * 1024 else (
        f" ({expected_size/(1024**2):.1f} MiB)" if expected_size else ""
    )
    emit({"phase": "downloading", "label": filename, "message": f"Downloading {filename}{size_str}..."})
    _download_file(
        url,
        part_path,
        progress_cb=emit,
        cancel_event=cancel_event,
        label=filename,
        expected_total=expected_size,
    )

    emit({"phase": "verifying", "label": filename, "message": f"Auditing {filename} with verify_gguf.py (SHA-256, Jinja2 SSTI, trailing bytes)..."})

    def _sha_prog(done: int, total: int) -> None:
        emit(
            {
                "phase": "verifying",
                "label": filename,
                "percent": round((done / max(1, total)) * 100.0, 1),
                "message": f"Verifying SHA-256 of {filename} ({done/(1024**2):.0f}/{total/(1024**2):.0f} MiB)...",
            }
        )

    report = verify_gguf.audit_gguf_dict(str(part_path), expected_sha256=expected_sha256, progress_cb=_sha_prog)
    if not report["passed"]:
        try:
            part_path.unlink()
        except OSError:
            pass
        issues = "; ".join(report.get("issues") or ["Verification failed"])
        raise PermissionError(
            f"SECURITY BLOCK: '{filename}' failed verify_gguf.py and was discarded. Details: {issues}"
        )

    part_path.replace(final_path)
    save_audit_cache_entry(models_dir, final_path.name, final_path, report)
    audit = verify_model_file(models_dir, final_path, expected_sha256=expected_sha256, force=False)
    return {"path": str(final_path), "audit": audit}


def download_verified_model(
    model_id: str,
    models_dir: Path,
    addon: str | None = None,
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Download a curated catalog model (including multi-shard files) or optional addon ('lora' | 'drafter')."""
    if model_id not in CATALOG_BY_ID:
        raise KeyError(f"Unknown verified catalog model: {model_id}")

    entry = CATALOG_BY_ID[model_id]
    emit = progress_cb or (lambda _: None)

    if addon in ("lora", "drafter"):
        sub = entry.get(addon)
        if not sub:
            raise ValueError(f"Model '{model_id}' does not define a '{addon}' addon.")
        res = _download_and_verify_single(
            sub["url"], sub["file"], sub["sha256"], sub.get("size_bytes"), models_dir, emit, cancel_event
        )
        emit({"phase": "done", "label": sub["file"], "audit": res["audit"], "message": f"{sub['name']} verified & ready!"})
        return res

    res = _download_and_verify_single(
        entry["url"], entry["file"], entry["sha256"], entry.get("size_bytes"), models_dir, emit, cancel_event
    )
    for ef in entry.get("extra_files") or []:
        _download_and_verify_single(
            ef["url"], ef["file"], ef["sha256"], ef.get("size_bytes"), models_dir, emit, cancel_event
        )
    emit({"phase": "done", "label": entry["file"], "audit": res["audit"], "message": f"{entry['name']} verified & ready!"})
    return res


def download_hf_radar_file(
    repo: str,
    file_path_in_repo: str,
    models_dir: Path,
    commit: str | None = None,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Download any GGUF discovered via Live Radar, auto-fetching official HF LFS SHA-256 + verify_gguf.py gate."""
    emit = progress_cb or (lambda _: None)
    clean_repo = repo.strip().strip("/")
    clean_file = file_path_in_repo.strip().lstrip("/")
    if not clean_file.endswith(".gguf"):
        raise ValueError("Only .gguf files can be imported.")

    # Always resolve exact commit & official LFS SHA-256 from Hugging Face API if not provided
    if not commit or not expected_sha256:
        emit({"phase": "fetching_release", "message": f"Fetching official LFS SHA-256 from {clean_repo}..."})
        req = urllib.request.Request(f"https://huggingface.co/api/models/{clean_repo}", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            info = json.loads(r.read().decode("utf-8"))
        commit = commit or info.get("sha") or "main"
        subdir = os.path.dirname(clean_file)
        tree_url = f"https://huggingface.co/api/models/{clean_repo}/tree/{commit}" + (f"/{subdir}" if subdir else "")
        req2 = urllib.request.Request(tree_url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req2, timeout=20) as r2:
            tree = json.loads(r2.read().decode("utf-8"))
        match = next((e for e in tree if e.get("path") == clean_file), None)
        if not match:
            raise FileNotFoundError(f"File '{clean_file}' not found in {clean_repo}@{commit[:10]}")
        lfs = match.get("lfs") or {}
        expected_sha256 = expected_sha256 or lfs.get("oid")
        expected_size = expected_size or lfs.get("size") or match.get("size")

    url = f"https://huggingface.co/{clean_repo}/resolve/{commit}/{clean_file}"
    local_name = os.path.basename(clean_file)
    res = _download_and_verify_single(
        url, local_name, expected_sha256, expected_size, models_dir, emit, cancel_event
    )
    emit({"phase": "done", "label": local_name, "audit": res["audit"], "message": f"Imported & verified {local_name}!"})
    return res
