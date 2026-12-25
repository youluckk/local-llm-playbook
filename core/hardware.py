"""Cross-platform hardware detection, live telemetry, and safe llama.cpp auto-tuning (Linux & macOS)."""

from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
from typing import Any


def _run(cmd: list[str], timeout: float = 3.0) -> str | None:
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True, timeout=timeout).strip()
    except Exception:
        return None


def _detect_cpu(os_name: str) -> dict[str, Any]:
    logical = os.cpu_count() or 4
    physical = max(1, logical // 2)
    model = platform.processor() or platform.machine() or "Unknown CPU"

    if os_name == "linux":
        try:
            with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
                txt = f.read()
            m = re.search(r"model name\s*:\s*(.+)", txt)
            if m:
                model = m.group(1).strip()
            core_ids = set(re.findall(r"(?:physical id|core id)\s*:\s*(\d+)", txt))
            m_cores = re.search(r"cpu cores\s*:\s*(\d+)", txt)
            if m_cores:
                sockets = len(set(re.findall(r"physical id\s*:\s*(\d+)", txt)) or {"0"})
                physical = max(1, int(m_cores.group(1)) * sockets)
            elif core_ids:
                physical = max(1, logical // 2)
        except OSError:
            pass
    elif os_name == "darwin":
        brand = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if brand:
            model = brand
        p_str = _run(["sysctl", "-n", "hw.physicalcpu"])
        if p_str and p_str.isdigit():
            physical = int(p_str)
        l_str = _run(["sysctl", "-n", "hw.logicalcpu"])
        if l_str and l_str.isdigit():
            logical = int(l_str)

    return {
        "model": model,
        "physical_cores": physical,
        "logical_cores": logical,
    }


def _detect_ram(os_name: str) -> dict[str, int]:
    total_mib = 8192
    avail_mib = 4096

    if os_name == "linux":
        try:
            info: dict[str, int] = {}
            with open("/proc/meminfo", encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        info[parts[0].rstrip(":")] = int(parts[1])
            if "MemTotal" in info:
                total_mib = info["MemTotal"] // 1024
            if "MemAvailable" in info:
                avail_mib = info["MemAvailable"] // 1024
            elif "MemFree" in info:
                avail_mib = info["MemFree"] // 1024
        except OSError:
            pass
    elif os_name == "darwin":
        mem = _run(["sysctl", "-n", "hw.memsize"])
        if mem and mem.isdigit():
            total_mib = int(mem) // (1024 * 1024)
        vm = _run(["vm_stat"])
        if vm:
            page_size = 16384
            m_ps = re.search(r"page size of (\d+) bytes", vm)
            if m_ps:
                page_size = int(m_ps.group(1))
            pages = {}
            for line in vm.splitlines():
                m = re.match(r"(.+?):\s+(\d+)\.", line)
                if m:
                    pages[m.group(1).strip()] = int(m.group(2))
            free_pages = (
                pages.get("Pages free", 0)
                + pages.get("Pages inactive", 0)
                + pages.get("Pages speculative", 0)
                + pages.get("Pages purgeable", 0)
            )
            avail_mib = (free_pages * page_size) // (1024 * 1024)
        else:
            avail_mib = int(total_mib * 0.65)

    return {
        "total_mib": total_mib,
        "available_mib": max(0, avail_mib),
        "used_mib": max(0, total_mib - avail_mib),
    }


def _detect_nvidia_gpus() -> dict[str, Any] | None:
    if not shutil.which("nvidia-smi"):
        return None
    out = _run(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,memory.free,temperature.gpu,power.draw,utilization.gpu,driver_version",
            "--format=csv,noheader,nounits",
        ],
        timeout=4.0,
    )
    if not out:
        return None

    cuda_ver = None
    smi_hdr = _run(["nvidia-smi"], timeout=3.0)
    if smi_hdr:
        m = re.search(r"CUDA Version:\s*([0-9]+\.[0-9]+)", smi_hdr)
        if m:
            cuda_ver = m.group(1)

    gpus = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 8:
            continue
        def _int(v: str) -> int:
            try:
                return int(float(v))
            except Exception:
                return 0
        def _float(v: str) -> float | None:
            try:
                return round(float(v), 1)
            except Exception:
                return None
        gpus.append(
            {
                "name": parts[0],
                "vram_total_mib": _int(parts[1]),
                "vram_used_mib": _int(parts[2]),
                "vram_free_mib": _int(parts[3]),
                "temp_c": _int(parts[4]),
                "power_w": _float(parts[5]),
                "util_pct": _int(parts[6]),
                "driver_version": parts[7],
            }
        )
    if not gpus:
        return None

    primary = gpus[0]
    total_vram = sum(g["vram_total_mib"] for g in gpus)
    used_vram = sum(g["vram_used_mib"] for g in gpus)
    return {
        "detected": True,
        "vendor": "nvidia",
        "backend": "cuda",
        "name": primary["name"] if len(gpus) == 1 else f"{len(gpus)}x {primary['name']}",
        "count": len(gpus),
        "gpus": gpus,
        "unified_memory": False,
        "vram_total_mib": total_vram,
        "vram_used_mib": used_vram,
        "vram_free_mib": max(0, total_vram - used_vram),
        "temp_c": primary["temp_c"],
        "power_w": primary["power_w"],
        "util_pct": primary["util_pct"],
        "driver_version": primary["driver_version"],
        "cuda_version": cuda_ver,
    }


def _detect_apple_silicon(ram: dict[str, int], cpu: dict[str, Any]) -> dict[str, Any] | None:
    if platform.system().lower() != "darwin" or platform.machine().lower() != "arm64":
        return None
    # Apple Silicon shares unified RAM with Metal GPU (typically ~75% usable by Metal)
    working_set = int(ram["total_mib"] * 0.75)
    used_est = max(0, ram["used_mib"])
    free_est = max(0, working_set - int(used_est * 0.5))
    gpu_cores = None
    sp = _run(["system_profiler", "SPDisplaysDataType"], timeout=5.0)
    if sp:
        m = re.search(r"Total Number of Cores:\s*(\d+)", sp)
        if m:
            gpu_cores = int(m.group(1))
    name = cpu["model"]
    if gpu_cores:
        name = f"{name} ({gpu_cores}-core Metal GPU)"
    return {
        "detected": True,
        "vendor": "apple",
        "backend": "metal",
        "name": name,
        "count": 1,
        "unified_memory": True,
        "vram_total_mib": working_set,
        "vram_used_mib": used_est,
        "vram_free_mib": free_est,
        "temp_c": None,
        "power_w": None,
        "util_pct": None,
        "driver_version": platform.mac_ver()[0] or "macOS",
        "cuda_version": None,
        "gpu_cores": gpu_cores,
    }


def _detect_linux_vulkan_or_rocm() -> dict[str, Any] | None:
    if shutil.which("rocm-smi"):
        out = _run(["rocm-smi", "--showmeminfo", "vram"], timeout=3.0)
        if out and "VRAM Total Memory" in out:
            m_tot = re.search(r"VRAM Total Memory \(B\):\s*(\d+)", out)
            m_use = re.search(r"VRAM Total Used Memory \(B\):\s*(\d+)", out)
            if m_tot:
                tot_mib = int(m_tot.group(1)) // (1024 * 1024)
                use_mib = int(m_use.group(1)) // (1024 * 1024) if m_use else 0
                return {
                    "detected": True,
                    "vendor": "amd",
                    "backend": "vulkan",
                    "name": "AMD Radeon GPU (Vulkan/ROCm)",
                    "count": 1,
                    "unified_memory": False,
                    "vram_total_mib": tot_mib,
                    "vram_used_mib": use_mib,
                    "vram_free_mib": max(0, tot_mib - use_mib),
                    "temp_c": None,
                    "power_w": None,
                    "util_pct": None,
                    "driver_version": None,
                    "cuda_version": None,
                }
    return None


def _check_port_busy(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.25)
        return s.connect_ex(("127.0.0.1", port)) == 0


def classify_tier(gpu: dict[str, Any], ram: dict[str, int]) -> dict[str, Any]:
    """Classify machine into a clear capability tier for catalog filtering and recommendations."""
    backend = gpu.get("backend", "cpu")
    vram_gb = gpu.get("vram_total_mib", 0) / 1024.0
    ram_gb = ram.get("total_mib", 8192) / 1024.0

    if backend == "metal":
        if ram_gb >= 30:
            return {
                "id": "high_24g",
                "rank": 3,
                "label_en": "High-End Unified Memory (32 GB+ Apple Silicon)",
                "label_fr": "Mémoire Unifiée Haute Capacité (32 Go+ Apple Silicon)",
                "budget_gib": round(vram_gb, 1),
            }
        if ram_gb >= 15:
            return {
                "id": "mid_12g",
                "rank": 2,
                "label_en": "Mid-Range Unified Memory (16–24 GB Apple Silicon)",
                "label_fr": "Mémoire Unifiée Intermédiaire (16–24 Go Apple Silicon)",
                "budget_gib": round(vram_gb, 1),
            }
        return {
            "id": "entry_8g",
            "rank": 1,
            "label_en": "Compact Unified Memory (8–12 GB Apple Silicon)",
            "label_fr": "Mémoire Unifiée Compacte (8–12 Go Apple Silicon)",
            "budget_gib": round(vram_gb, 1),
        }

    if backend in ("cuda", "vulkan"):
        if vram_gb >= 18.0:
            return {
                "id": "high_24g",
                "rank": 3,
                "label_en": f"High-End GPU ({vram_gb:.0f} GB VRAM)",
                "label_fr": f"GPU Haut de Gamme ({vram_gb:.0f} Go VRAM)",
                "budget_gib": round(vram_gb, 1),
            }
        if vram_gb >= 10.0:
            return {
                "id": "mid_12g",
                "rank": 2,
                "label_en": f"Mid-Range GPU ({vram_gb:.0f} GB VRAM)",
                "label_fr": f"GPU Intermédiaire ({vram_gb:.0f} Go VRAM)",
                "budget_gib": round(vram_gb, 1),
            }
        if vram_gb >= 5.5:
            return {
                "id": "entry_8g",
                "rank": 1,
                "label_en": f"Entry GPU ({vram_gb:.0f} GB VRAM)",
                "label_fr": f"GPU Entrée de Gamme ({vram_gb:.0f} Go VRAM)",
                "budget_gib": round(vram_gb, 1),
            }

    return {
        "id": "cpu_entry",
        "rank": 0,
        "label_en": f"CPU-Only ({ram_gb:.0f} GB RAM)",
        "label_fr": f"CPU Uniquement ({ram_gb:.0f} Go RAM)",
        "budget_gib": round(ram_gb * 0.65, 1),
    }


def detect_hardware() -> dict[str, Any]:
    """Full machine hardware probe for Linux & macOS."""
    os_name = platform.system().lower()
    arch = platform.machine().lower()
    if arch in ("amd64", "x86_64"):
        arch = "x86_64"
    elif arch in ("aarch64", "arm64"):
        arch = "arm64"

    cpu = _detect_cpu(os_name)
    ram = _detect_ram(os_name)
    gpu = _detect_nvidia_gpus()
    if gpu is None and os_name == "darwin":
        gpu = _detect_apple_silicon(ram, cpu)
    if gpu is None and os_name == "linux":
        gpu = _detect_linux_vulkan_or_rocm()
    if gpu is None:
        gpu = {
            "detected": False,
            "vendor": "none",
            "backend": "cpu",
            "name": "CPU Only (no supported GPU detected)",
            "count": 0,
            "unified_memory": False,
            "vram_total_mib": 0,
            "vram_used_mib": 0,
            "vram_free_mib": 0,
            "temp_c": None,
            "power_w": None,
            "util_pct": None,
            "driver_version": None,
            "cuda_version": None,
        }

    tier = classify_tier(gpu, ram)

    advisories: list[dict[str, str]] = []
    if gpu["backend"] == "cuda" and gpu["vram_used_mib"] > 2500:
        advisories.append(
            {
                "level": "warning",
                "code": "vram_occupied",
                "en": f"GPU VRAM currently has {gpu['vram_used_mib']} MiB in use. Close other GPU workloads before benchmarking for accurate results.",
                "fr": f"La VRAM GPU utilise actuellement {gpu['vram_used_mib']} MiB. Fermez les autres tâches GPU avant de benchmarker pour des mesures fiables.",
            }
        )
    for port, svc in [(11434, "Ollama"), (8000, "Local AI Orchestrator"), (8080, "llama-server")]:
        if _check_port_busy(port):
            advisories.append(
                {
                    "level": "info",
                    "code": f"port_{port}_active",
                    "en": f"Detected an active local server on port {port} ({svc}). Playbook uses isolated ports (8090/8091) to avoid conflicts.",
                    "fr": f"Serveur local détecté sur le port {port} ({svc}). Le Playbook utilise des ports isolés (8090/8091) pour éviter tout conflit.",
                }
            )

    return {
        "os": os_name,
        "os_label": platform.platform(),
        "arch": arch,
        "cpu": cpu,
        "ram": ram,
        "gpu": gpu,
        "tier": tier,
        "advisories": advisories,
    }


def query_live_telemetry(hw_cached: dict[str, Any] | None = None) -> dict[str, Any]:
    """Fast live snapshot of VRAM/RAM, temperature, and power for real-time gauges & benchmark sampling."""
    os_name = platform.system().lower()
    ram = _detect_ram(os_name)
    gpu = _detect_nvidia_gpus()
    if gpu is not None:
        return {
            "backend": "cuda",
            "gpu_name": gpu["name"],
            "vram_used_mib": gpu["vram_used_mib"],
            "vram_total_mib": gpu["vram_total_mib"],
            "vram_free_mib": gpu["vram_free_mib"],
            "temp_c": gpu["temp_c"],
            "power_w": gpu["power_w"],
            "util_pct": gpu["util_pct"],
            "ram_used_mib": ram["used_mib"],
            "ram_total_mib": ram["total_mib"],
            "ram_avail_mib": ram["available_mib"],
        }
    if os_name == "darwin" and platform.machine().lower() in ("arm64", "aarch64"):
        working = int(ram["total_mib"] * 0.75)
        return {
            "backend": "metal",
            "gpu_name": (hw_cached or {}).get("gpu", {}).get("name", "Apple Silicon Metal"),
            "vram_used_mib": ram["used_mib"],
            "vram_total_mib": working,
            "vram_free_mib": max(0, working - int(ram["used_mib"] * 0.5)),
            "temp_c": None,
            "power_w": None,
            "util_pct": None,
            "ram_used_mib": ram["used_mib"],
            "ram_total_mib": ram["total_mib"],
            "ram_avail_mib": ram["available_mib"],
        }
    return {
        "backend": "cpu",
        "gpu_name": "CPU",
        "vram_used_mib": 0,
        "vram_total_mib": 0,
        "vram_free_mib": 0,
        "temp_c": None,
        "power_w": None,
        "util_pct": None,
        "ram_used_mib": ram["used_mib"],
        "ram_total_mib": ram["total_mib"],
        "ram_avail_mib": ram["available_mib"],
    }


def compute_safe_launch_plan(
    hw: dict[str, Any],
    size_bytes: int,
    native_ctx: int = 32768,
    is_moe: bool = False,
    architecture: str = "",
    requested_ctx: int | None = None,
    lora_path: str | None = None,
    lora_scale: float = 1.0,
    spec_mode: str = "none",
    draft_path: str | None = None,
    extra_engine_args: list[str] | None = None,
) -> dict[str, Any]:
    """
    Compute safe, OOM-protected llama-server flags for a given model + machine.

    Returns:
      - fit: "fits_gpu" | "fits_hybrid_moe" | "partial_offload" | "cpu_only" | "too_large"
      - recommended_ctx: safe default context window
      - max_safe_ctx: upper safe bound for long-context benchmark
      - context_steps: progressive ladder for needle-in-a-haystack testing
      - args: list of llama-server CLI arguments (excluding binary, -m, --host, --port)
      - estimated_mem_mib: approximate memory footprint
      - kv_quant: "f16" | "q8_0" | "q4_0"
    """
    gpu = hw["gpu"]
    ram = hw["ram"]
    cpu = hw["cpu"]
    backend = gpu.get("backend", "cpu")
    weight_mib = max(256, int(size_bytes / (1024 * 1024)))
    vram_total_mib = gpu.get("vram_total_mib", 0)
    ram_total_mib = ram.get("total_mib", 8192)
    threads = max(2, min(16, cpu.get("physical_cores", 4)))

    # Conservative KV cost estimate per 1K tokens at Q8_0 (hybrid Mamba/MoE & sliding-window use much less!)
    is_hybrid_ssm = "nemotron" in architecture.lower()
    is_sliding_window = "glimmer" in architecture.lower() or "gemma" in architecture.lower()
    kv_mib_per_1k_q8 = (
        12 if is_hybrid_ssm else (18 if is_sliding_window else (48 if weight_mib < 5500 else (85 if weight_mib < 11000 else 120)))
    )

    args: list[str] = ["-np", "1", "-fa", "on", "--jinja"]
    kv_quant = "q8_0"

    if backend == "cpu" or vram_total_mib < 3072:
        # Pure CPU execution
        usable_ram = int(ram_total_mib * 0.78)
        if weight_mib + 1024 > usable_ram:
            fit = "too_large"
            rec_ctx = 4096
            max_ctx = 4096
        else:
            fit = "cpu_only"
            headroom = max(512, usable_ram - weight_mib - 1024)
            max_tokens_est = int((headroom / max(1, kv_mib_per_1k_q8)) * 1024)
            max_ctx = min(native_ctx, 32768, _snap_ctx(max_tokens_est))
            rec_ctx = min(max_ctx, 8192)
        ctx = min(native_ctx, requested_ctx) if requested_ctx else rec_ctx
        args += ["-ngl", "0", "-t", str(threads), "-c", str(ctx), "-ctk", "q8_0", "-ctv", "q8_0", "-b", "512", "-ub", "256"]
        est_mem = weight_mib + int((ctx / 1024) * kv_mib_per_1k_q8) + 600
    else:
        # GPU (CUDA, Metal, Vulkan)
        safety_margin = 700 if (backend == "cuda" and (is_sliding_window or is_hybrid_ssm)) else (900 if backend == "cuda" else 1536)
        usable_vram = max(1024, vram_total_mib - safety_margin)
        fit_overhead = 512 if (is_sliding_window or is_hybrid_ssm) else 1024

        if weight_mib + fit_overhead <= usable_vram:
            # 100% fits in GPU VRAM / Apple Silicon working set
            fit = "fits_gpu"
            headroom = usable_vram - weight_mib - (400 if is_sliding_window else 700)
            # Choose KV quantization based on headroom
            if headroom >= 3500:
                kv_quant = "q8_0"
                kv_rate = kv_mib_per_1k_q8
            else:
                kv_quant = "q4_0"
                kv_rate = max(6, int(kv_mib_per_1k_q8 * 0.58))
            max_tokens_est = int((max(400, headroom) / max(1, kv_rate)) * 1024)
            cap = 131072 if is_hybrid_ssm else 65536
            max_ctx = min(native_ctx, cap, _snap_ctx(max_tokens_est))
            rec_ctx = min(max_ctx, 16384 if vram_total_mib >= 10000 else 8192)
            ctx = min(native_ctx, requested_ctx) if requested_ctx else rec_ctx
            args += [
                "-ngl", "99",
                "-c", str(ctx),
                "-ctk", kv_quant, "-ctv", kv_quant,
                "-b", "1024", "-ub", "512",
            ]
            est_mem = weight_mib + int((ctx / 1024) * kv_rate) + 700

        elif is_moe and (weight_mib + 2048 <= ram_total_mib + vram_total_mib * 0.5) and vram_total_mib >= 7500:
            # MoE model larger than VRAM -> smart GPU+RAM MoE caching via llama.cpp --fit!
            fit = "fits_hybrid_moe"
            kv_quant = "q8_0" if is_hybrid_ssm else "q4_0"
            max_ctx = min(native_ctx, 65536 if is_hybrid_ssm else 32768)
            rec_ctx = min(max_ctx, 16384)
            ctx = min(native_ctx, requested_ctx) if requested_ctx else rec_ctx
            fitt_mib = 512 if vram_total_mib >= 11000 else 768
            args += [
                "-ngl", "99",
                "--fit", "on", "--moe-cache-fit", "-fitt", str(fitt_mib),
                "-c", str(ctx),
                "-ctk", kv_quant, "-ctv", kv_quant,
                "-t", str(threads),
                "-b", "1024", "-ub", "512",
            ]
            est_mem = min(vram_total_mib - fitt_mib, weight_mib)

        elif weight_mib + 1536 <= ram_total_mib * 0.80 and vram_total_mib >= 5500:
            # Dense model slightly larger than VRAM -> automatic partial offload via --fit
            fit = "partial_offload"
            kv_quant = "q4_0"
            max_ctx = min(native_ctx, 16384)
            rec_ctx = min(max_ctx, 8192)
            ctx = min(native_ctx, requested_ctx) if requested_ctx else rec_ctx
            args += [
                "-ngl", "99",
                "--fit", "on", "-fitt", "768",
                "-c", str(ctx),
                "-ctk", "q4_0", "-ctv", "q4_0",
                "-t", str(threads),
                "-b", "512", "-ub", "256",
            ]
            est_mem = min(vram_total_mib - 768, weight_mib)
        else:
            fit = "too_large"
            rec_ctx = 4096
            max_ctx = 4096
            ctx = min(native_ctx, requested_ctx) if requested_ctx else 4096
            args += ["-ngl", "0", "-t", str(threads), "-c", str(ctx), "-ctk", "q4_0", "-ctv", "q4_0"]
            est_mem = weight_mib + 1024

    # Optional special features: LoRA adapter, speculative decoding (ngram-mod or MTP drafter), and model-specific flags
    active_features: list[str] = []
    if lora_path:
        args += ["--lora-scaled", f"{lora_path}:{lora_scale}"]
        active_features.append(f"lora:{lora_scale}")
    if spec_mode == "ngram":
        args += ["--spec-type", "ngram-mod"]
        active_features.append("spec:ngram-mod")
    elif spec_mode == "draft" and draft_path:
        args += ["-md", draft_path, "-ngld", "99" if backend != "cpu" else "0"]
        active_features.append("spec:mtp-draft")
    if extra_engine_args:
        args += list(extra_engine_args)

    # Build progressive context test ladder for Long-Context Needle-in-a-Haystack
    ladder_candidates = [4096, 8192, 16384, 32768, 65536, 98304]
    steps = [s for s in ladder_candidates if s <= max_ctx]
    if not steps:
        steps = [min(4096, max_ctx)]
    elif max_ctx > steps[-1] and max_ctx <= 131072 and max_ctx >= steps[-1] * 1.35:
        steps.append(max_ctx)

    return {
        "fit": fit,
        "recommended_ctx": rec_ctx,
        "max_safe_ctx": max_ctx,
        "active_ctx": int(requested_ctx or rec_ctx),
        "context_steps": steps,
        "kv_quant": kv_quant,
        "estimated_mem_mib": est_mem,
        "active_features": active_features,
        "args": args,
    }


def _snap_ctx(tokens: int) -> int:
    for c in (131072, 98304, 65536, 49152, 32768, 24576, 16384, 12288, 8192, 4096):
        if tokens >= c:
            return c
    return 4096
