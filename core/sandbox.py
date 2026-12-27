"""Exécute le Python écrit par un modèle dans une boîte fermée (bubblewrap), ou pas du tout.

Dans la boîte : pas de réseau, pas de fichiers personnels, pas de variables d'environnement,
et des limites de mémoire, de temps et de taille de fichier. Sans bubblewrap utilisable, rien n'est lancé.
"""

from __future__ import annotations

import functools
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

MAX_OUTPUT = 1_000_000
UNAVAILABLE = (
    "Generated code was not run: it needs a sandbox (bubblewrap, Linux only). "
    "On Debian or Ubuntu: sudo apt install bubblewrap."
)
# Posées depuis l'intérieur, juste avant le code du modèle, qui ne peut plus les relever.
LIMITS = f"""import resource as _r
for _k, _v in ((_r.RLIMIT_AS, 1 << 30), (_r.RLIMIT_CPU, 10), (_r.RLIMIT_FSIZE, {MAX_OUTPUT}), (_r.RLIMIT_NPROC, 64), (_r.RLIMIT_CORE, 0)):
    _r.setrlimit(_k, (_v, _v))
del _r, _k, _v
"""


def _command(work: Path) -> list[str] | None:
    bwrap = shutil.which("bwrap")
    if not bwrap or not sys.platform.startswith("linux"):
        return None
    python = os.path.realpath(getattr(sys, "_base_executable", None) or sys.executable)
    prefix = os.path.realpath(sys.base_prefix)
    cmd = [bwrap, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--cap-drop", "ALL",
           "--ro-bind", "/usr", "/usr"]
    for name in ("bin", "lib", "lib64"):
        p = Path("/", name)
        if p.is_symlink():
            cmd += ["--symlink", os.readlink(p), str(p)]
        elif p.is_dir():
            cmd += ["--ro-bind", str(p), str(p)]
    if Path("/etc/ld.so.cache").is_file():
        cmd += ["--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache"]
    own: list[str] = []
    if not Path(prefix).is_relative_to("/usr"):
        # Python installé ailleurs (pyenv, mise, conda) : seul son dossier est montré, en lecture.
        if prefix == "/" or Path.home().resolve().is_relative_to(prefix):
            return None
        own = ["--ro-bind", prefix, prefix, "--setenv", "LD_LIBRARY_PATH", f"{prefix}/lib"]
    return cmd + ["--proc", "/proc", "--dev", "/dev", "--size", str(64 << 20), "--tmpfs", "/tmp", *own,
                  "--ro-bind", str(work), "/work", "--remount-ro", "/", "--chdir", "/tmp", python, "-I", "-B", "/work/solution.py"]


def run_python(script: str, timeout_s: float = 4.0) -> dict[str, Any] | None:
    """Résultat de l'exécution, ou None si aucune isolation n'est possible sur ce PC."""
    return _run(script, timeout_s) if available() else None


@functools.lru_cache(maxsize=1)
def available() -> bool:
    """bwrap peut être installé mais bloqué par le système : on l'essaie pour de vrai."""
    res = _run("print('ready')", 5.0)
    return bool(res) and res["returncode"] == 0 and res["stdout"].strip() == "ready"


def _run(script: str, timeout_s: float) -> dict[str, Any] | None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        (work / "solution.py").write_text(LIMITS + script, encoding="utf-8")
        cmd = _command(work)
        if cmd is None:
            return None
        # Sorties dans des fichiers : la limite de taille empêche de remplir la mémoire du labo.
        with open(Path(tmp) / "out", "w+b") as out, open(Path(tmp) / "err", "w+b") as err:
            try:
                rc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=err, timeout=timeout_s, cwd="/", env={}).returncode
            except subprocess.TimeoutExpired:
                return {"returncode": -1, "stdout": "", "stderr": f"Timed out after {timeout_s}s"}
            except OSError as exc:
                return {"returncode": -1, "stdout": "", "stderr": str(exc)}
            out.seek(0)
            err.seek(0)
            return {
                "returncode": rc,
                "stdout": out.read(MAX_OUTPUT).decode("utf-8", "replace"),
                "stderr": err.read(MAX_OUTPUT).decode("utf-8", "replace"),
            }
