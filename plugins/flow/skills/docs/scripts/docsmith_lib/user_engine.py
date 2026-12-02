"""User-level engine install for docsmith.

In "user" engine mode the engine (docsmith.py + docsmith_lib/) lives once at
$DOCSMITH_HOME/engine and is reached through a `docsmith` shim in
$DOCSMITH_BIN_DIR, so scaffolded repos hold only data + shell files.

This module owns:

    - the vendoring primitives shared with the per-project engine copy
      (`vendor_engine`, the vendor header, the copy-ignore patterns);
    - locating the user-level paths (env vars resolved at call time);
    - comparing the SHIPPED engine (the running copy) with the installed one
      (`engine_status`);
    - installing / refreshing the engine and the shim (`sync_user_engine`).
"""

import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import ENGINE_VERSION

VENDOR_HEADER_PREFIX = "# VENDORED by docsmith scaffold"
VENDOR_HEADER = (
    f"{VENDOR_HEADER_PREFIX} — source: ~/.claude/plugins/flow/skills/docs — "
    f"engine {ENGINE_VERSION} — resync: docsmith scaffold --sync-engine\n"
)

ENGINE_COPY_IGNORE = shutil.ignore_patterns("__pycache__", "tests", ".pytest_cache")

SHIM_MARKER = "# MANAGED by docsmith scaffold"
_SHIM_MARKER_LINE = (
    f"{SHIM_MARKER} — do not edit; refresh with /flow:init or /flow:update"
)

STATE_ABSENT = "absent"
STATE_BROKEN = "broken"
STATE_OUTDATED = "outdated"
STATE_CURRENT = "current"

SHIM_ABSENT = "absent"
SHIM_MANAGED = "managed"
SHIM_STALE = "stale"
SHIM_FOREIGN = "foreign"

# Engine states from which a user-mode scaffold may proceed.
USABLE_STATES = (STATE_CURRENT, STATE_OUTDATED)

_IGNORED_DIR_NAMES = frozenset({"__pycache__", "tests", ".pytest_cache"})
_VERSION_RE = re.compile(r"""^ENGINE_VERSION\s*=\s*["']([^"']+)["']""", re.MULTILINE)


@dataclass(frozen=True)
class ShimStatus:
    """Location and classification of the `docsmith` shim."""

    path: Path
    state: str


@dataclass(frozen=True)
class EngineStatus:
    """Shipped-vs-installed comparison of the user-level engine."""

    state: str
    engine_dir: Path
    installed_engine_version: Optional[str]
    shipped_engine_version: str
    missing: list[str]
    extra: list[str]
    differs: list[str]
    shim: ShimStatus

    def to_dict(self) -> dict:
        """JSON-serializable form (the `--user-status --json` payload)."""
        return {
            "state": self.state,
            "engine_dir": str(self.engine_dir),
            "installed_engine_version": self.installed_engine_version,
            "shipped_engine_version": self.shipped_engine_version,
            "missing": self.missing,
            "extra": self.extra,
            "differs": self.differs,
            "shim": {"path": str(self.shim.path), "state": self.shim.state},
        }

    def render(self) -> str:
        """Human-readable report."""
        lines = [
            "docsmith user engine:",
            f"  state: {self.state}",
            f"  engine_dir: {self.engine_dir}",
            f"  installed_engine_version: {self.installed_engine_version}",
            f"  shipped_engine_version: {self.shipped_engine_version}",
        ]
        for title, items in (
            ("missing", self.missing),
            ("extra", self.extra),
            ("differs", self.differs),
        ):
            lines.append(f"  {title}: {', '.join(items) if items else '-'}")
        lines.append(f"  shim: {self.shim.path} ({self.shim.state})")
        return "\n".join(lines)


@dataclass
class SyncResult:
    """What `sync_user_engine` wrote and what the user should know."""

    written: list[str] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)


# --- vendoring primitives ----------------------------------------------------


def vendor_engine(scripts_dir: Path, engine_dir: Path) -> None:
    """Copy docsmith.py + docsmith_lib/ from `scripts_dir` into `engine_dir`
    (side by side, so the CLI's sibling-package import keeps working)."""
    lib_source = scripts_dir / "docsmith_lib"
    lib_dest = engine_dir / "docsmith_lib"
    if lib_source.resolve() == lib_dest.resolve():
        return  # running FROM the destination engine: nothing to copy
    if lib_dest.exists():
        shutil.rmtree(lib_dest)
    engine_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(lib_source, lib_dest, ignore=ENGINE_COPY_IGNORE)

    source_text = (scripts_dir / "docsmith.py").read_text(encoding="utf-8")
    if not source_text.startswith(VENDOR_HEADER_PREFIX):
        source_text = VENDOR_HEADER + source_text
    (engine_dir / "docsmith.py").write_text(source_text, encoding="utf-8")


# --- locations ---------------------------------------------------------------


def _env_dir(name: str, default: str) -> Path:
    """Resolved absolute directory from env var `name` (read at call time),
    falling back to `default`; `~` is expanded."""
    return Path(os.environ.get(name) or default).expanduser().resolve()


def engine_dir() -> Path:
    """$DOCSMITH_HOME/engine (DOCSMITH_HOME defaults to ~/.docsmith)."""
    return _env_dir("DOCSMITH_HOME", "~/.docsmith") / "engine"


def bin_dir() -> Path:
    """$DOCSMITH_BIN_DIR (defaults to ~/.local/bin)."""
    return _env_dir("DOCSMITH_BIN_DIR", "~/.local/bin")


def shim_path() -> Path:
    """The `docsmith` shim inside the bin dir."""
    return bin_dir() / "docsmith"


def shipped_scripts_dir() -> Path:
    """The scripts/ directory of THIS running engine copy."""
    return Path(__file__).resolve().parent.parent


def running_from_user_engine() -> bool:
    """True when this process runs from the installed user engine (which has
    no project_templates, so it cannot refresh itself)."""
    return shipped_scripts_dir() == engine_dir()


def bin_dir_on_path() -> bool:
    """True when the bin dir is an entry of PATH."""
    target = bin_dir()
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry:
            continue
        if Path(entry).expanduser().resolve() == target:
            return True
    return False


# --- shim --------------------------------------------------------------------


def _exec_line(engine: Path) -> str:
    return f'exec uv run "{engine / "docsmith.py"}" "$@"'


def shim_content(engine: Path) -> str:
    """Exact text of the managed shim for `engine`."""
    return f"#!/usr/bin/env bash\n{_SHIM_MARKER_LINE}\n{_exec_line(engine)}\n"


def shim_state(shim: Path, engine: Path) -> str:
    """Classify the shim file: absent, managed (current), stale (managed but
    pointing elsewhere) or foreign (not ours)."""
    if not shim.exists():
        return SHIM_ABSENT
    try:
        text = shim.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return SHIM_FOREIGN  # a directory or an unreadable file: not ours
    if SHIM_MARKER not in text:
        return SHIM_FOREIGN
    if _exec_line(engine) in text.splitlines():
        return SHIM_MANAGED
    return SHIM_STALE


# --- status ------------------------------------------------------------------


def _strip_vendor_header(data: bytes) -> bytes:
    """Drop a leading vendor-header line so shipped and vendored docsmith.py
    compare equal."""
    if not data.startswith(VENDOR_HEADER_PREFIX.encode("utf-8")):
        return data
    _, newline, rest = data.partition(b"\n")
    return rest if newline else b""


def _engine_files(scripts_dir: Path) -> dict[str, bytes]:
    """Compared file set of an engine dir: relative POSIX path -> bytes, for
    docsmith.py (header stripped) and every docsmith_lib/ file except caches,
    tests and *.pyc."""
    files: dict[str, bytes] = {}
    main = scripts_dir / "docsmith.py"
    if main.is_file():
        files["docsmith.py"] = _strip_vendor_header(main.read_bytes())
    lib = scripts_dir / "docsmith_lib"
    if not lib.is_dir():
        return files
    for path in sorted(lib.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix == ".pyc":
            continue
        if _IGNORED_DIR_NAMES.intersection(path.relative_to(lib).parts[:-1]):
            continue
        files[path.relative_to(scripts_dir).as_posix()] = path.read_bytes()
    return files


def _installed_version(engine: Path) -> Optional[str]:
    """ENGINE_VERSION parsed from the installed docsmith_lib/__init__.py."""
    init = engine / "docsmith_lib" / "__init__.py"
    if not init.is_file():
        return None
    match = _VERSION_RE.search(init.read_text(encoding="utf-8", errors="replace"))
    return match.group(1) if match else None


def _engine_state(engine: Path, outdated: bool) -> str:
    if not engine.exists():
        return STATE_ABSENT
    if not (engine / "docsmith.py").is_file():
        return STATE_BROKEN
    if not (engine / "docsmith_lib" / "__init__.py").is_file():
        return STATE_BROKEN
    return STATE_OUTDATED if outdated else STATE_CURRENT


def engine_status() -> EngineStatus:
    """Compare the shipped engine (the running copy) with the installed user
    engine."""
    engine = engine_dir()
    shim = shim_path()
    shim_status = ShimStatus(path=shim, state=shim_state(shim, engine))
    missing: list[str] = []
    extra: list[str] = []
    differs: list[str] = []
    if engine.exists():
        shipped = _engine_files(shipped_scripts_dir())
        installed = _engine_files(engine)
        missing = sorted(set(shipped) - set(installed))
        extra = sorted(set(installed) - set(shipped))
        differs = sorted(
            rel for rel in set(shipped) & set(installed) if shipped[rel] != installed[rel]
        )
    outdated = bool(missing or extra or differs)
    return EngineStatus(
        state=_engine_state(engine, outdated),
        engine_dir=engine,
        installed_engine_version=_installed_version(engine),
        shipped_engine_version=ENGINE_VERSION,
        missing=missing,
        extra=extra,
        differs=differs,
        shim=shim_status,
    )


# --- install / refresh -------------------------------------------------------


def _write_shim(shim: Path, engine: Path) -> None:
    shim.parent.mkdir(parents=True, exist_ok=True)
    shim.write_text(shim_content(engine), encoding="utf-8")
    shim.chmod(0o755)


def sync_user_engine() -> SyncResult:
    """Install or refresh the user engine and the `docsmith` shim.

    Writes ONLY under $DOCSMITH_HOME and $DOCSMITH_BIN_DIR. A foreign shim is
    left untouched (notice); a bin dir outside PATH yields a notice.
    """
    result = SyncResult()
    engine = engine_dir()
    vendor_engine(shipped_scripts_dir(), engine)
    result.written.append(f"{engine}/ (engine {ENGINE_VERSION})")

    shim = shim_path()
    if shim_state(shim, engine) == SHIM_FOREIGN:
        result.notices.append(
            f"{shim} exists and is not managed by docsmith — left untouched; "
            "remove it, then re-run to install the shim"
        )
    else:
        _write_shim(shim, engine)
        result.written.append(f"{shim} (shim)")

    if not bin_dir_on_path():
        result.notices.append(
            f"{bin_dir()} is not on PATH — add it to PATH so the 'docsmith' "
            "command is found"
        )
    return result
