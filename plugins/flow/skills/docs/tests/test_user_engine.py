"""CLI-level tests for the docsmith "user-level engine" feature.

Covers `docsmith scaffold --user-status`, `--sync-user-engine`, `--engine-mode
user`, `--sync-engine` on user-mode projects, the `engine_mode` config key and
the Makefile/pre-commit template pair drift guard.

Every CLI invocation is a real subprocess and is HERMETIC: DOCSMITH_HOME,
DOCSMITH_BIN_DIR and HOME all point under tmp_path (see the `user_env` fixture,
which also asserts on teardown that nothing leaked into the fake home or the
real default install locations). Throwaway git repos are built with a real
`git init`.
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import pytest
import yaml

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
CLI = SCRIPTS_DIR / "docsmith.py"
TEMPLATES_DIR = SCRIPTS_DIR / "project_templates"

SHIM_MARKER = "# MANAGED by docsmith scaffold"
VENDORED_MARKER = "# VENDORED by docsmith scaffold"

MAKEFILE_USER_LINE = (
    "DOCSMITH := bash -c 'command -v docsmith >/dev/null 2>&1 || "
    '{ echo "docsmith not installed - skipping (see /flow:init)"; exit 0; }; '
    "exec docsmith \"$$@\"' docsmith"
)
# YAML `entry:` values (no colon after "installed": it would break an unquoted scalar).
PRECOMMIT_USER_VALIDATE_VALUE = (
    "bash -c 'command -v docsmith >/dev/null 2>&1 || "
    '{ echo "docsmith not installed - skipping"; exit 0; }; '
    "exec docsmith validate'"
)
PRECOMMIT_USER_COLLECT_VALUE = (
    "bash -c 'command -v docsmith >/dev/null 2>&1 || "
    '{ echo "docsmith not installed - skipping"; exit 0; }; '
    "docsmith collect render && git diff --quiet .docsmith/site/mkdocs.yml "
    "|| git add .docsmith/site/mkdocs.yml'"
)
PRECOMMIT_USER_VALIDATE_ENTRY = f"entry: {PRECOMMIT_USER_VALIDATE_VALUE}"
PRECOMMIT_USER_COLLECT_ENTRY = f"entry: {PRECOMMIT_USER_COLLECT_VALUE}"
PROJECT_VALIDATE_VALUE = "uv run .docsmith/engine/docsmith.py validate"
GUARD_SKIP_MESSAGE = "docsmith not installed - skipping"

_MINIMAL_PRECOMMIT = (
    "repos:\n"
    "  - repo: local\n"
    "    hooks:\n"
    "      - id: existing-hook\n"
    "        name: existing\n"
    "        entry: echo hi\n"
    "        language: system\n"
)
_NO_LOCAL_PRECOMMIT = (
    "repos:\n"
    "  - repo: https://github.com/psf/black\n"
    "    rev: 24.1.0\n"
    "    hooks:\n"
    "      - id: black\n"
)

_STATUS_KEYS = {
    "state",
    "engine_dir",
    "installed_engine_version",
    "shipped_engine_version",
    "missing",
    "extra",
    "differs",
    "shim",
}

_LIB_SKIP_DIRS = {"__pycache__", "tests", ".pytest_cache"}


# --- helpers -----------------------------------------------------------------


def _git_env() -> dict:
    env = os.environ.copy()
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_SYSTEM"] = os.devnull
    return env


def _make_repo(tmp_path: Path, name: str = "proj") -> Path:
    root = tmp_path / name
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "-C", str(root), "init", "-q"],
        check=True,
        capture_output=True,
        env=_git_env(),
    )
    return root


def _real_footprint() -> dict:
    """Stat snapshot of the REAL (non-test) default install locations, so the
    suite can prove it never touched them."""
    real_home = Path(os.path.expanduser("~"))
    docsmith_home = Path(os.environ.get("DOCSMITH_HOME") or real_home / ".docsmith")
    bin_dir = Path(os.environ.get("DOCSMITH_BIN_DIR") or real_home / ".local" / "bin")
    snapshot: dict = {}
    for base in (docsmith_home / "engine", bin_dir / "docsmith"):
        if not (base.exists() or base.is_symlink()):
            snapshot[str(base)] = None
            continue
        if base.is_file() or base.is_symlink():
            stat = os.lstat(base)
            snapshot[str(base)] = (stat.st_mtime_ns, stat.st_size)
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            for filename in filenames:
                path = Path(dirpath) / filename
                stat = os.lstat(path)
                snapshot[str(path)] = (stat.st_mtime_ns, stat.st_size)
    return snapshot


@pytest.fixture
def user_env(tmp_path):
    """Hermetic env: DOCSMITH_HOME/DOCSMITH_BIN_DIR/HOME all under tmp_path."""
    base = tmp_path.resolve()
    home = base / "home"
    home.mkdir()
    env = _git_env()
    env["DOCSMITH_HOME"] = str(base / "dh")
    env["DOCSMITH_BIN_DIR"] = str(base / "bin")
    env["HOME"] = str(home)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    real_before = _real_footprint()
    yield env
    assert _real_footprint() == real_before, "test touched the real user install"
    assert list(home.iterdir()) == [], "something was written into the fake HOME"


def _engine_dir(env: dict) -> Path:
    return Path(env["DOCSMITH_HOME"]) / "engine"


def _shim_path(env: dict) -> Path:
    return Path(env["DOCSMITH_BIN_DIR"]) / "docsmith"


def _run(args: list, env: dict, cwd: Path, script: Path = CLI) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(cwd),
    )


def _user_status(env: dict, cwd: Path, *extra: str) -> subprocess.CompletedProcess:
    """`docsmith scaffold --user-status [extra...]`, no --project-root."""
    return _run(["scaffold", "--user-status", *extra], env, cwd)


def _status_json(env: dict, cwd: Path) -> dict:
    proc = _user_status(env, cwd, "--json")
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _sync_user_engine(env: dict, cwd: Path) -> subprocess.CompletedProcess:
    """`docsmith scaffold --sync-user-engine`, no --project-root."""
    return _run(["scaffold", "--sync-user-engine"], env, cwd)


def _install_engine(env: dict, cwd: Path) -> None:
    proc = _sync_user_engine(env, cwd)
    assert proc.returncode == 0, proc.stderr


def _scaffold(root: Path, env: dict, *args: str) -> subprocess.CompletedProcess:
    return _run(
        ["scaffold", "--project-root", str(root), "--non-interactive", *args],
        env,
        root.parent,
    )


def _output(proc: subprocess.CompletedProcess) -> str:
    return proc.stdout + proc.stderr


def _lib_files(lib_dir: Path) -> dict:
    """{posix rel path: bytes} of every compared file under a docsmith_lib dir."""
    files: dict = {}
    if not lib_dir.is_dir():
        return files
    for path in sorted(lib_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(lib_dir)
        if _LIB_SKIP_DIRS.intersection(rel.parts[:-1]):
            continue
        if path.suffix == ".pyc":
            continue
        files[rel.as_posix()] = path.read_bytes()
    return files


def _tree(root: Path, exclude: tuple = ()) -> dict:
    """Full content snapshot of a tree: {rel: ('dir',) | ('link', t) | ('file', mode, bytes)}."""
    snapshot: dict = {}
    if not root.exists():
        return snapshot
    for path in sorted(root.rglob("*")):
        if any(path == ex or ex in path.parents for ex in exclude):
            continue
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            snapshot[rel] = ("link", os.readlink(path))
        elif path.is_dir():
            snapshot[rel] = ("dir",)
        else:
            snapshot[rel] = ("file", path.stat().st_mode & 0o777, path.read_bytes())
    return snapshot


def _shim_content(engine_dir: Path) -> str:
    return (
        "#!/usr/bin/env bash\n"
        f"{SHIM_MARKER} — do not edit; refresh with /flow:init or /flow:update\n"
        f'exec uv run "{engine_dir}/docsmith.py" "$@"\n'
    )


def _write_shim(shim: Path, text: str) -> None:
    shim.parent.mkdir(parents=True, exist_ok=True)
    shim.write_text(text, encoding="utf-8")
    shim.chmod(0o755)


def _hook_entry(text: str, hook_id: str) -> str:
    """Stripped `entry:` line belonging to the pre-commit hook `hook_id`."""
    lines = text.split("\n")
    start = next(i for i, line in enumerate(lines) if f"id: {hook_id}" in line)
    for line in lines[start + 1 :]:
        if "- id:" in line:
            break
        if line.strip().startswith("entry:"):
            return line.strip()
    raise AssertionError(f"no entry: line for hook {hook_id}")


def _precommit_hooks(path: Path) -> dict:
    """{hook id: hook dict} parsed with a real YAML parser (fails if invalid YAML)."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    hooks: dict = {}
    for repo in data["repos"]:
        for hook in repo.get("hooks", []):
            hooks[hook["id"]] = hook
    return hooks


def _guard_script(entry_value: str) -> str:
    """The single-quoted script body of a `bash -c '<script>'` guard entry."""
    tokens = shlex.split(entry_value)
    assert tokens[:2] == ["bash", "-c"], entry_value
    assert len(tokens) == 3, tokens
    return tokens[2]


def _guard_env(user_env: dict, bin_dir: Path, with_docsmith: bool) -> dict:
    """Env whose PATH holds only `bin_dir`: empty, or with a fake `docsmith`
    that prints `ran:<args>` and exits 3."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    if with_docsmith:
        fake = bin_dir / "docsmith"
        fake.write_text('#!/bin/sh\necho "ran:$*"\nexit 3\n', encoding="utf-8")
        fake.chmod(0o755)
    env = dict(user_env)
    env["PATH"] = str(bin_dir)
    return env


def _run_guard(script: str, env: dict, *argv: str) -> subprocess.CompletedProcess:
    bash = shutil.which("bash")
    assert bash, "bash is required for the guard tests"
    return subprocess.run(
        [bash, "-c", script, *argv],
        capture_output=True,
        text=True,
        env=env,
    )


# --- engine mutations (each takes the installed engine dir) -------------------

Mutation = Callable[[Path], None]


def _noop() -> Mutation:
    return lambda engine: None


def _remove_tree() -> Mutation:
    return lambda engine: shutil.rmtree(engine)


def _append(rel: str) -> Mutation:
    def mutate(engine: Path) -> None:
        path = engine / rel
        path.write_text(path.read_text(encoding="utf-8") + "\n# LOCAL DRIFT\n", encoding="utf-8")

    return mutate


def _delete(rel: str) -> Mutation:
    return lambda engine: (engine / rel).unlink()


def _write(rel: str, text: str) -> Mutation:
    def mutate(engine: Path) -> None:
        path = engine / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    return mutate


def _strip_header() -> Mutation:
    def mutate(engine: Path) -> None:
        path = engine / "docsmith.py"
        lines = path.read_text(encoding="utf-8").split("\n")
        assert lines[0].startswith(VENDORED_MARKER)
        path.write_text("\n".join(lines[1:]), encoding="utf-8")

    return mutate


def _rewrite_header() -> Mutation:
    def mutate(engine: Path) -> None:
        path = engine / "docsmith.py"
        lines = path.read_text(encoding="utf-8").split("\n")
        assert lines[0].startswith(VENDORED_MARKER)
        lines[0] = f"{VENDORED_MARKER} (a different trailing comment)"
        path.write_text("\n".join(lines), encoding="utf-8")

    return mutate


def _multi(*mutations: Mutation) -> Mutation:
    def mutate(engine: Path) -> None:
        for mutation in mutations:
            mutation(engine)

    return mutate


def _prepare_engine(env: dict, cwd: Path, mutate: Optional[Mutation]) -> None:
    """None => never installed; otherwise install, then apply the mutation."""
    if mutate is None:
        return
    _install_engine(env, cwd)
    mutate(_engine_dir(env))


# (id, mutate, state, missing, extra, differs); None lists = contract is silent.
STATUS_CASES = [
    pytest.param(_noop(), "current", [], [], [], id="current"),
    pytest.param(None, "absent", [], [], [], id="absent-never-installed"),
    pytest.param(_remove_tree(), "absent", [], [], [], id="absent-engine-dir-removed"),
    pytest.param(
        _append("docsmith_lib/config.py"),
        "outdated",
        [],
        [],
        ["docsmith_lib/config.py"],
        id="outdated-differs-lib-file",
    ),
    pytest.param(
        _append("docsmith.py"),
        "outdated",
        [],
        [],
        ["docsmith.py"],
        id="outdated-differs-docsmith-py",
    ),
    pytest.param(
        _delete("docsmith_lib/config.py"),
        "outdated",
        ["docsmith_lib/config.py"],
        [],
        [],
        id="outdated-missing-lib-file",
    ),
    pytest.param(
        _write("docsmith_lib/stray.py", "x = 1\n"),
        "outdated",
        [],
        ["docsmith_lib/stray.py"],
        [],
        id="outdated-extra-lib-file",
    ),
    pytest.param(
        _write("docsmith_lib/sub/deep.py", "x = 1\n"),
        "outdated",
        [],
        ["docsmith_lib/sub/deep.py"],
        [],
        id="outdated-extra-nested-lib-file",
    ),
    pytest.param(
        _multi(
            _append("docsmith_lib/config.py"),
            _delete("docsmith_lib/scaffold.py"),
            _write("docsmith_lib/stray.py", "x = 1\n"),
        ),
        "outdated",
        ["docsmith_lib/scaffold.py"],
        ["docsmith_lib/stray.py"],
        ["docsmith_lib/config.py"],
        id="outdated-all-three-lists",
    ),
    pytest.param(
        _delete("docsmith.py"), "broken", None, None, None, id="broken-no-docsmith-py"
    ),
    pytest.param(
        _delete("docsmith_lib/__init__.py"),
        "broken",
        None,
        None,
        None,
        id="broken-no-lib-init",
    ),
    pytest.param(
        _multi(_delete("docsmith.py"), _delete("docsmith_lib/__init__.py")),
        "broken",
        None,
        None,
        None,
        id="broken-both-missing",
    ),
    pytest.param(
        _multi(_remove_tree(), _write("README.txt", "stub\n")),
        "broken",
        None,
        None,
        None,
        id="broken-engine-dir-without-engine-files",
    ),
    pytest.param(
        _strip_header(), "current", [], [], [], id="current-vendored-header-absent"
    ),
    pytest.param(
        _rewrite_header(),
        "current",
        [],
        [],
        [],
        id="current-vendored-header-other-trailing-text",
    ),
    pytest.param(
        _write("docsmith_lib/__pycache__/config.cpython-311.pyc", "junk"),
        "current",
        [],
        [],
        [],
        id="current-ignores-pycache-dir",
    ),
    pytest.param(
        _write("docsmith_lib/tests/test_x.py", "def test_x(): pass\n"),
        "current",
        [],
        [],
        [],
        id="current-ignores-tests-dir",
    ),
    pytest.param(
        _write("docsmith_lib/.pytest_cache/README.md", "cache\n"),
        "current",
        [],
        [],
        [],
        id="current-ignores-pytest-cache-dir",
    ),
    pytest.param(
        _write("docsmith_lib/stray.pyc", "junk"),
        "current",
        [],
        [],
        [],
        id="current-ignores-pyc-file",
    ),
    pytest.param(
        _write("README.txt", "unrelated top-level file\n"),
        "current",
        [],
        [],
        [],
        id="current-ignores-unrelated-top-level-file",
    ),
]


# --- --user-status: state table ------------------------------------------------


@pytest.mark.parametrize("mutate, state, missing, extra, differs", STATUS_CASES)
def test_user_status_json_state_table(
    tmp_path, user_env, mutate, state, missing, extra, differs
):
    _prepare_engine(user_env, tmp_path, mutate)

    payload = _status_json(user_env, tmp_path)

    assert payload["state"] == state
    assert Path(payload["engine_dir"]) == _engine_dir(user_env)
    if missing is not None:
        assert payload["missing"] == missing
        assert payload["extra"] == extra
        assert payload["differs"] == differs


def test_user_status_json_payload_shape_for_installed_engine(tmp_path, user_env):
    _install_engine(user_env, tmp_path)

    proc = _user_status(user_env, tmp_path, "--json")

    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)  # whole stdout is exactly one JSON value
    assert isinstance(payload, dict)
    assert set(payload) == _STATUS_KEYS
    assert set(payload["shim"]) == {"path", "state"}
    assert payload["shim"]["path"] == str(_shim_path(user_env))
    assert payload["state"] == "current"
    assert payload["shipped_engine_version"]
    assert payload["installed_engine_version"] == payload["shipped_engine_version"]
    for key in ("missing", "extra", "differs"):
        assert isinstance(payload[key], list)


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param(["--json", "scaffold", "--user-status"], id="json-before-subcommand"),
        pytest.param(["scaffold", "--user-status", "--json"], id="json-after-subcommand"),
        pytest.param(["scaffold", "--json", "--user-status"], id="json-between-flags"),
    ],
)
def test_user_status_json_flag_position(tmp_path, user_env, argv):
    _install_engine(user_env, tmp_path)
    proc = _run(argv, user_env, tmp_path)
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert set(payload) == _STATUS_KEYS
    assert payload["state"] == "current"


@pytest.mark.parametrize(
    "mutate, state",
    [
        pytest.param(_noop(), "current", id="current"),
        pytest.param(None, "absent", id="absent"),
        pytest.param(_append("docsmith_lib/config.py"), "outdated", id="outdated"),
        pytest.param(_delete("docsmith.py"), "broken", id="broken"),
    ],
)
def test_user_status_human_output_names_state(tmp_path, user_env, mutate, state):
    # A foreign shim keeps the shim's own state word disjoint from engine states.
    _write_shim(_shim_path(user_env), "#!/bin/sh\necho mine\n")
    _prepare_engine(user_env, tmp_path, mutate)

    proc = _user_status(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    with pytest.raises(json.JSONDecodeError):
        json.loads(proc.stdout)
    state_lines = [line for line in proc.stdout.splitlines() if "state" in line.lower()]
    assert any(state in line for line in state_lines), proc.stdout


@pytest.mark.parametrize(
    "mutate",
    [
        pytest.param(None, id="absent"),
        pytest.param(_noop(), id="current"),
        pytest.param(_append("docsmith_lib/config.py"), id="outdated"),
        pytest.param(_delete("docsmith.py"), id="broken"),
    ],
)
@pytest.mark.parametrize(
    "extra", [pytest.param([], id="human"), pytest.param(["--json"], id="json")]
)
def test_user_status_writes_nothing(tmp_path, user_env, mutate, extra):
    _prepare_engine(user_env, tmp_path, mutate)
    before = _tree(tmp_path)

    proc = _user_status(user_env, tmp_path, *extra)

    assert proc.returncode == 0, proc.stderr
    assert _tree(tmp_path) == before


def test_user_status_on_fresh_machine_reports_absent_everything(tmp_path, user_env):
    payload = _status_json(user_env, tmp_path)
    assert payload["state"] == "absent"
    assert payload["missing"] == payload["extra"] == payload["differs"] == []
    assert payload["shim"] == {"path": str(_shim_path(user_env)), "state": "absent"}
    assert not Path(user_env["DOCSMITH_HOME"]).exists()
    assert not Path(user_env["DOCSMITH_BIN_DIR"]).exists()


# --- no git repo / flag guards ----------------------------------------------------


@pytest.mark.parametrize(
    "flag",
    [
        pytest.param("--user-status", id="user-status"),
        pytest.param("--sync-user-engine", id="sync-user-engine"),
    ],
)
def test_user_flags_do_not_require_a_git_repo(tmp_path, user_env, flag):
    empty = tmp_path / "empty"
    empty.mkdir()

    proc = _run(["scaffold", flag], user_env, empty)

    assert proc.returncode == 0, proc.stderr
    assert list(empty.iterdir()) == []  # nothing written into cwd
    assert not (empty / ".git").exists()


def test_user_status_and_sync_user_engine_together_exit_2(tmp_path, user_env):
    proc = _run(["scaffold", "--user-status", "--sync-user-engine"], user_env, tmp_path)

    assert proc.returncode == 2
    assert proc.stderr.strip() != ""
    assert not Path(user_env["DOCSMITH_HOME"]).exists()
    assert not Path(user_env["DOCSMITH_BIN_DIR"]).exists()


def test_running_user_status_from_installed_engine_is_refused(tmp_path, user_env):
    _install_engine(user_env, tmp_path)
    before = _tree(tmp_path)

    proc = _run(
        ["scaffold", "--user-status"],
        user_env,
        tmp_path,
        script=_engine_dir(user_env) / "docsmith.py",
    )

    assert proc.returncode == 2
    assert "plugin copy" in proc.stderr
    assert _tree(tmp_path) == before


def test_invalid_engine_mode_flag_value_exits_2(tmp_path, user_env):
    root = _make_repo(tmp_path)
    proc = _scaffold(root, user_env, "--engine-mode", "bogus")
    assert proc.returncode == 2
    assert "engine-mode" in proc.stderr
    assert not (root / ".docsmith" / "config.json").exists()


# --- shim state table ----------------------------------------------------------------

# (id, initial shim text builder or None, state before sync, state after sync,
#  whether sync must (re)write the managed content)
SHIM_CASES = [
    pytest.param(None, "absent", "managed", True, id="absent"),
    pytest.param(_shim_content, "managed", "managed", True, id="managed"),
    pytest.param(
        lambda engine: _shim_content(Path("/somewhere/else/engine")),
        "stale",
        "managed",
        True,
        id="stale-exec-points-elsewhere",
    ),
    pytest.param(
        lambda engine: "#!/bin/sh\necho mine\n",
        "foreign",
        "foreign",
        False,
        id="foreign-user-script",
    ),
    pytest.param(lambda engine: "", "foreign", "foreign", False, id="foreign-empty-file"),
    pytest.param(
        lambda engine: f'#!/usr/bin/env bash\nexec uv run "{engine}/docsmith.py" "$@"\n',
        "foreign",
        "foreign",
        False,
        id="foreign-exec-line-without-marker",
    ),
]


@pytest.mark.parametrize("initial, before, after, rewritten", SHIM_CASES)
def test_shim_state_transitions_through_sync(
    tmp_path, user_env, initial, before, after, rewritten
):
    shim = _shim_path(user_env)
    engine = _engine_dir(user_env)
    initial_text = initial(engine) if initial else None
    if initial_text is not None:
        _write_shim(shim, initial_text)

    assert _status_json(user_env, tmp_path)["shim"] == {
        "path": str(shim),
        "state": before,
    }

    proc = _sync_user_engine(user_env, tmp_path)
    assert proc.returncode == 0, proc.stderr

    status = _status_json(user_env, tmp_path)
    assert status["state"] == "current"
    assert status["shim"] == {"path": str(shim), "state": after}
    expected_text = _shim_content(engine) if rewritten else initial_text
    assert shim.read_text(encoding="utf-8") == expected_text
    if rewritten:
        assert os.access(shim, os.X_OK)


@pytest.mark.parametrize(
    "initial",
    [
        pytest.param(lambda engine: "#!/bin/sh\necho mine\n", id="foreign-user-script"),
        pytest.param(lambda engine: "", id="foreign-empty-file"),
    ],
)
def test_sync_leaves_foreign_shim_untouched_and_says_so(tmp_path, user_env, initial):
    shim = _shim_path(user_env)
    text = initial(_engine_dir(user_env))
    _write_shim(shim, text)
    mode_before = shim.stat().st_mode

    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    assert shim.read_text(encoding="utf-8") == text
    assert shim.stat().st_mode == mode_before
    out = _output(proc)
    assert "foreign" in out.lower() or str(shim) in out


def test_sync_writes_exact_executable_shim(tmp_path, user_env):
    _install_engine(user_env, tmp_path)
    shim = _shim_path(user_env)

    assert shim.read_text(encoding="utf-8") == _shim_content(_engine_dir(user_env))
    assert shim.read_bytes().endswith(b"\n")
    assert os.access(shim, os.X_OK)


# --- --sync-user-engine ----------------------------------------------------------------


def test_sync_installs_engine_matching_shipped_sources(tmp_path, user_env):
    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    engine = _engine_dir(user_env)
    first_line = (engine / "docsmith.py").read_text(encoding="utf-8").split("\n")[0]
    assert first_line.startswith(VENDORED_MARKER)
    assert _lib_files(engine / "docsmith_lib") == _lib_files(SCRIPTS_DIR / "docsmith_lib")
    assert (engine / "docsmith_lib" / "__init__.py").is_file()
    status = _status_json(user_env, tmp_path)
    assert status["state"] == "current"
    assert status["missing"] == status["extra"] == status["differs"] == []
    assert status["shim"]["state"] == "managed"


def test_sync_output_has_no_next_steps_section(tmp_path, user_env):
    for _ in range(2):
        proc = _sync_user_engine(user_env, tmp_path)
        assert proc.returncode == 0, proc.stderr
        assert "Next steps" not in _output(proc)


@pytest.mark.parametrize("mutate, state, missing, extra, differs", STATUS_CASES)
def test_sync_repairs_every_engine_state(
    tmp_path, user_env, mutate, state, missing, extra, differs
):
    _prepare_engine(user_env, tmp_path, mutate)

    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    status = _status_json(user_env, tmp_path)
    assert status["state"] == "current"
    assert status["missing"] == status["extra"] == status["differs"] == []
    engine = _engine_dir(user_env)
    assert _lib_files(engine / "docsmith_lib") == _lib_files(SCRIPTS_DIR / "docsmith_lib")
    assert (engine / "docsmith.py").read_text(encoding="utf-8").startswith(VENDORED_MARKER)


def test_sync_is_idempotent_byte_for_byte(tmp_path, user_env):
    assert _sync_user_engine(user_env, tmp_path).returncode == 0
    dh, bin_dir = Path(user_env["DOCSMITH_HOME"]), Path(user_env["DOCSMITH_BIN_DIR"])
    first = (_tree(dh), _tree(bin_dir))

    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    assert (_tree(dh), _tree(bin_dir)) == first


def test_sync_writes_only_under_docsmith_home_and_bin_dir(tmp_path, user_env):
    before = _tree(tmp_path)
    excluded = (Path(user_env["DOCSMITH_HOME"]), Path(user_env["DOCSMITH_BIN_DIR"]))

    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    after = _tree(tmp_path)
    created = {
        rel
        for rel in after
        if rel not in before
        and not any(
            (tmp_path / rel) == ex or ex in (tmp_path / rel).parents for ex in excluded
        )
    }
    assert created == set()
    assert {k: v for k, v in after.items() if k in before} == before


def test_sync_warns_when_bin_dir_is_not_on_path(tmp_path, user_env):
    bin_dir = os.path.realpath(user_env["DOCSMITH_BIN_DIR"])
    user_env["PATH"] = os.pathsep.join(
        entry
        for entry in os.environ.get("PATH", "").split(os.pathsep)
        if os.path.realpath(entry) != bin_dir
    )

    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    assert "PATH" in _output(proc)


# --- engine_mode config validation ------------------------------------------------------


def _write_config_engine_mode(root: Path, mode: object, remove: bool = False) -> None:
    path = root / ".docsmith" / "config.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    if remove:
        config.pop("engine_mode", None)
    else:
        config["engine_mode"] = mode
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")


@pytest.mark.parametrize(
    "bad_value",
    [
        pytest.param("bogus", id="unknown-string"),
        pytest.param("", id="empty-string"),
        pytest.param("User", id="wrong-case"),
        pytest.param(" project", id="leading-space"),
        pytest.param(1, id="integer"),
        pytest.param(["user"], id="list"),
    ],
)
def test_invalid_engine_mode_in_config_exits_2(tmp_path, user_env, bad_value):
    root = _make_repo(tmp_path)
    assert _scaffold(root, user_env).returncode == 0
    _write_config_engine_mode(root, bad_value)

    proc = _run(["--project-root", str(root), "validate"], user_env, tmp_path)

    assert proc.returncode == 2
    assert "docsmith: invalid config:" in proc.stderr
    assert "engine_mode" in proc.stderr


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("project", id="project"),
        pytest.param("user", id="user"),
        pytest.param(None, id="key-absent-defaults-to-project"),
    ],
)
def test_valid_or_absent_engine_mode_in_config_is_accepted(tmp_path, user_env, value):
    root = _make_repo(tmp_path)
    assert _scaffold(root, user_env).returncode == 0
    _write_config_engine_mode(root, value, remove=value is None)

    proc = _run(["--project-root", str(root), "validate"], user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    assert "invalid config" not in proc.stderr


# --- project mode is unchanged -----------------------------------------------------------


@pytest.mark.parametrize(
    "mode_args",
    [
        pytest.param([], id="default"),
        pytest.param(["--engine-mode", "project"], id="explicit-project"),
    ],
)
def test_project_mode_scaffold_is_unchanged(tmp_path, user_env, mode_args):
    root = _make_repo(tmp_path)

    proc = _scaffold(root, user_env, *mode_args)

    assert proc.returncode == 0, proc.stderr
    config = json.loads((root / ".docsmith" / "config.json").read_text(encoding="utf-8"))
    assert config["engine_mode"] == "project"
    assert config["engine_version"]
    engine_cli = root / ".docsmith" / "engine" / "docsmith.py"
    assert engine_cli.read_text(encoding="utf-8").startswith(VENDORED_MARKER)
    assert (root / ".docsmith" / "engine" / "docsmith_lib" / "config.py").is_file()
    assert (root / ".claude" / "hooks" / "docsmith_hook.py").is_file()
    assert (root / ".claude" / "settings.json").is_file()
    makefile = (root / "Makefile").read_text(encoding="utf-8")
    assert "uv run .docsmith/engine" in makefile
    assert MAKEFILE_USER_LINE not in makefile
    precommit = (root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert "uv run .docsmith/engine/docsmith.py validate" in _hook_entry(
        precommit, "docsmith-validate"
    )
    # Project mode never needs (or touches) the user-level install.
    assert not Path(user_env["DOCSMITH_HOME"]).exists()
    assert not Path(user_env["DOCSMITH_BIN_DIR"]).exists()


# --- scaffold --engine-mode user: precondition ---------------------------------------------


@pytest.mark.parametrize(
    "mutate, state",
    [
        pytest.param(None, "absent", id="absent-never-installed"),
        pytest.param(_remove_tree(), "absent", id="absent-engine-dir-removed"),
        pytest.param(_delete("docsmith.py"), "broken", id="broken-no-docsmith-py"),
        pytest.param(
            _delete("docsmith_lib/__init__.py"), "broken", id="broken-no-lib-init"
        ),
    ],
)
def test_user_mode_scaffold_requires_usable_user_engine(
    tmp_path, user_env, mutate, state
):
    _prepare_engine(user_env, tmp_path, mutate)
    root = _make_repo(tmp_path)

    proc = _scaffold(root, user_env, "--engine-mode", "user")

    assert proc.returncode == 2
    assert "--sync-user-engine" in proc.stderr
    assert state in proc.stderr
    assert not (root / ".docsmith" / "config.json").exists()


@pytest.mark.parametrize(
    "mutate, expect_outdated_notice",
    [
        pytest.param(_noop(), False, id="current"),
        pytest.param(_append("docsmith_lib/config.py"), True, id="outdated-differs"),
        pytest.param(_delete("docsmith_lib/config.py"), True, id="outdated-missing"),
        pytest.param(
            _write("docsmith_lib/stray.py", "x = 1\n"), True, id="outdated-extra"
        ),
    ],
)
def test_user_mode_scaffold_accepts_current_or_outdated_engine(
    tmp_path, user_env, mutate, expect_outdated_notice
):
    _prepare_engine(user_env, tmp_path, mutate)
    root = _make_repo(tmp_path)
    dh, bin_dir = Path(user_env["DOCSMITH_HOME"]), Path(user_env["DOCSMITH_BIN_DIR"])
    install_before = (_tree(dh), _tree(bin_dir))

    proc = _scaffold(root, user_env, "--engine-mode", "user")

    assert proc.returncode == 0, proc.stderr
    assert ("outdated" in proc.stdout) is expect_outdated_notice
    # scaffold must not sync the user-level engine behind the user's back.
    assert (_tree(dh), _tree(bin_dir)) == install_before


# --- scaffold --engine-mode user: output ---------------------------------------------------


@dataclass
class UserRepo:
    root: Path
    proc: subprocess.CompletedProcess


@pytest.fixture
def user_repo(tmp_path, user_env) -> UserRepo:
    _install_engine(user_env, tmp_path)
    root = _make_repo(tmp_path)
    proc = _scaffold(root, user_env, "--engine-mode", "user")
    assert proc.returncode == 0, proc.stderr
    return UserRepo(root=root, proc=proc)


def test_user_mode_config_and_state_files(user_repo):
    ai = user_repo.root / ".docsmith"
    config = json.loads((ai / "config.json").read_text(encoding="utf-8"))
    assert config["engine_mode"] == "user"
    assert config["docsmith_version"] == 1
    assert config["project"]["name"] == "proj"
    assert config["project"]["docs_dir"] == "docs"
    assert config["profile"] == "standard"

    docmap = json.loads((ai / "docmap.json").read_text(encoding="utf-8"))
    assert docmap["version"] == 1
    assert docmap["map"] == {}
    state = json.loads((ai / "state.json").read_text(encoding="utf-8"))
    assert state == {"version": 1, "last_scan": None, "scores": {}, "validate": None}


@pytest.mark.parametrize(
    "rel",
    [
        pytest.param(".docsmith/engine", id="no-project-engine-dir"),
        pytest.param(".claude/hooks/docsmith_hook.py", id="no-project-hook"),
        pytest.param(".claude/settings.json", id="no-project-settings"),
    ],
)
def test_user_mode_installs_nothing_project_local(user_repo, rel):
    assert not (user_repo.root / rel).exists()


def test_user_mode_announces_no_project_hook(user_repo):
    assert "no project hook installed" in user_repo.proc.stdout


@pytest.mark.parametrize(
    "rel, is_executable",
    [
        pytest.param(".docsmith/setup.sh", True, id="setup-sh"),
        pytest.param(".docsmith/site-requirements.txt", False, id="site-requirements"),
    ],
)
def test_user_mode_creates_same_support_files_as_project_mode(
    user_repo, rel, is_executable
):
    path = user_repo.root / rel
    assert path.is_file()
    assert bool(path.stat().st_mode & 0o111) is is_executable
    if rel.endswith("site-requirements.txt"):
        assert "mkdocs-material" in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "line",
    [
        ".docsmith/state.json",
        ".docsmith/site/autogen/",
        ".docsmith/site/.venv/",
        ".docsmith/site/site/",
        "__pycache__/",
    ],
)
def test_user_mode_gitignore_lines_present_exactly_once(user_repo, line):
    lines = (user_repo.root / ".gitignore").read_text(encoding="utf-8").split("\n")
    assert lines.count(line) == 1


def test_user_mode_docs_dirs_are_exactly_the_category_dirs(user_repo):
    created = sorted(
        path.relative_to(user_repo.root).as_posix()
        for path in (user_repo.root / "docs").rglob("*")
        if path.is_dir()
    )
    assert created == [
        "docs/decisions",
        "docs/explanation",
        "docs/how-to",
        "docs/prd",
        "docs/reference",
        "docs/runbooks",
        "docs/specs",
        "docs/specs/archive",
        "docs/tutorials",
    ]
    for rel in (
        "docs/tutorials",
        "docs/how-to",
        "docs/reference",
        "docs/explanation",
        "docs/runbooks",
        "docs/decisions",
        "docs/specs",
        "docs/specs/archive",
    ):
        assert (user_repo.root / rel / ".gitkeep").is_file(), rel


def test_user_mode_makefile_uses_guarded_global_docsmith(user_repo):
    text = (user_repo.root / "Makefile").read_text(encoding="utf-8")
    assert text.split("\n").count(MAKEFILE_USER_LINE) == 1
    assert "uv run .docsmith/engine" not in text


def test_user_mode_preexisting_makefile_without_guard_is_untouched(tmp_path, user_env):
    _install_engine(user_env, tmp_path)
    root = _make_repo(tmp_path)
    makefile = root / "Makefile"
    original = b"custom:\n\techo hi\n"
    makefile.write_bytes(original)

    proc = _scaffold(root, user_env, "--engine-mode", "user")

    assert proc.returncode == 0, proc.stderr
    assert makefile.read_bytes() == original


@pytest.mark.parametrize(
    "preexisting, preserved_id",
    [
        pytest.param(None, None, id="no-precommit-file"),
        pytest.param(_MINIMAL_PRECOMMIT, "id: existing-hook", id="existing-repo-local"),
        pytest.param(_NO_LOCAL_PRECOMMIT, "id: black", id="existing-without-repo-local"),
    ],
)
def test_user_mode_precommit_hooks_are_guarded_and_idempotent(
    tmp_path, user_env, preexisting, preserved_id
):
    _install_engine(user_env, tmp_path)
    root = _make_repo(tmp_path)
    precommit = root / ".pre-commit-config.yaml"
    if preexisting is not None:
        precommit.write_text(preexisting, encoding="utf-8")

    assert _scaffold(root, user_env, "--engine-mode", "user").returncode == 0
    first = precommit.read_text(encoding="utf-8")
    rerun = _scaffold(root, user_env, "--engine-mode", "user", "--force")
    assert rerun.returncode == 0, rerun.stderr
    second = precommit.read_text(encoding="utf-8")

    for text in (first, second):
        assert text.count("id: docsmith-validate") == 1
        assert text.count("id: docsmith-collect-render") == 1
        assert "uv run .docsmith/engine" not in text
        assert _hook_entry(text, "docsmith-validate") == PRECOMMIT_USER_VALIDATE_ENTRY
        assert (
            _hook_entry(text, "docsmith-collect-render") == PRECOMMIT_USER_COLLECT_ENTRY
        )
        if preserved_id:
            assert text.count(preserved_id) == 1
        # The file must be VALID YAML and the parsed entries must be the exact strings.
        hooks = _precommit_hooks(precommit)
        assert hooks["docsmith-validate"]["entry"] == PRECOMMIT_USER_VALIDATE_VALUE
        assert hooks["docsmith-collect-render"]["entry"] == PRECOMMIT_USER_COLLECT_VALUE


@pytest.mark.parametrize(
    "preexisting, preserved_hook",
    [
        pytest.param(None, None, id="no-precommit-file"),
        pytest.param(_MINIMAL_PRECOMMIT, "existing-hook", id="existing-repo-local"),
        pytest.param(_NO_LOCAL_PRECOMMIT, "black", id="existing-without-repo-local"),
    ],
)
def test_project_mode_precommit_is_valid_yaml_with_unchanged_entries(
    tmp_path, user_env, preexisting, preserved_hook
):
    root = _make_repo(tmp_path)
    precommit = root / ".pre-commit-config.yaml"
    if preexisting is not None:
        precommit.write_text(preexisting, encoding="utf-8")

    assert _scaffold(root, user_env).returncode == 0
    assert _scaffold(root, user_env, "--force").returncode == 0

    hooks = _precommit_hooks(precommit)
    assert hooks["docsmith-validate"]["entry"] == PROJECT_VALIDATE_VALUE
    collect_entry = hooks["docsmith-collect-render"]["entry"]
    assert "uv run .docsmith/engine/docsmith.py" in collect_entry
    assert "collect render" in collect_entry
    assert GUARD_SKIP_MESSAGE not in precommit.read_text(encoding="utf-8")
    if preserved_hook:
        assert preserved_hook in hooks


@pytest.mark.parametrize(
    "hook_id, entry_value",
    [
        pytest.param(
            "docsmith-validate", PRECOMMIT_USER_VALIDATE_VALUE, id="validate-hook"
        ),
        pytest.param(
            "docsmith-collect-render",
            PRECOMMIT_USER_COLLECT_VALUE,
            id="collect-render-hook",
        ),
    ],
)
def test_user_mode_precommit_guard_skips_when_docsmith_missing(
    tmp_path, user_env, user_repo, hook_id, entry_value
):
    hooks = _precommit_hooks(user_repo.root / ".pre-commit-config.yaml")
    script = _guard_script(hooks[hook_id]["entry"])
    assert script == _guard_script(entry_value)
    env = _guard_env(user_env, tmp_path / "emptybin", with_docsmith=False)

    proc = _run_guard(script, env)

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == GUARD_SKIP_MESSAGE


def test_user_mode_precommit_validate_guard_execs_docsmith_when_present(
    tmp_path, user_env, user_repo
):
    hooks = _precommit_hooks(user_repo.root / ".pre-commit-config.yaml")
    script = _guard_script(hooks["docsmith-validate"]["entry"])
    env = _guard_env(user_env, tmp_path / "fakebin", with_docsmith=True)

    proc = _run_guard(script, env)

    assert proc.returncode == 3, proc.stderr  # exec: docsmith's own exit code wins
    assert proc.stdout.strip() == "ran:validate"


@pytest.mark.parametrize(
    "with_docsmith, returncode, stdout",
    [
        pytest.param(
            False,
            0,
            "docsmith not installed - skipping (see /flow:init)",
            id="docsmith-missing-skips",
        ),
        pytest.param(True, 3, "ran:validate", id="docsmith-present-execs-with-args"),
    ],
)
def test_user_mode_makefile_guard_behaviour(
    tmp_path, user_env, user_repo, with_docsmith, returncode, stdout
):
    line = next(
        line
        for line in (user_repo.root / "Makefile").read_text(encoding="utf-8").split("\n")
        if line.startswith("DOCSMITH :=")
    )
    # `DOCSMITH := bash -c '<script>' docsmith`: $0 is "docsmith"; make turns "$$" into "$".
    tokens = shlex.split(line[len("DOCSMITH :=") :])
    assert tokens[:2] == ["bash", "-c"]
    assert len(tokens) == 4 and tokens[3] == "docsmith"
    script = tokens[2].replace("$$", "$")
    env = _guard_env(user_env, tmp_path / "guardbin", with_docsmith=with_docsmith)

    proc = _run_guard(script, env, tokens[3], "validate")

    assert proc.returncode == returncode, proc.stderr
    assert proc.stdout.strip() == stdout


# --- scaffold from the installed engine is refused ---------------------------------------------


@pytest.mark.parametrize(
    "mode_args",
    [
        pytest.param(["--engine-mode", "user"], id="user-mode"),
        pytest.param([], id="project-mode"),
    ],
)
def test_fresh_scaffold_from_installed_engine_is_refused_and_writes_nothing(
    tmp_path, user_env, mode_args
):
    _install_engine(user_env, tmp_path)
    root = _make_repo(tmp_path)

    proc = _run(
        ["scaffold", "--project-root", str(root), "--non-interactive", *mode_args],
        user_env,
        tmp_path,
        script=_engine_dir(user_env) / "docsmith.py",
    )

    assert proc.returncode == 2
    assert "plugin copy" in proc.stderr
    assert sorted(path.name for path in root.iterdir()) == [".git"]


@pytest.mark.parametrize(
    "install_hook",
    [
        pytest.param(False, id="answers-install-hook-false"),
        pytest.param(True, id="answers-install-hook-true"),
    ],
)
def test_user_mode_announces_no_project_hook_regardless_of_install_hook_answer(
    tmp_path, user_env, install_hook
):
    _install_engine(user_env, tmp_path)
    root = _make_repo(tmp_path)
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps({"install_hook": install_hook}), encoding="utf-8")

    proc = _scaffold(
        root, user_env, "--engine-mode", "user", "--answers", str(answers)
    )

    assert proc.returncode == 0, proc.stderr
    assert "no project hook installed" in proc.stdout
    assert not (root / ".claude" / "hooks" / "docsmith_hook.py").exists()
    assert not (root / ".claude" / "settings.json").exists()


# --- shim path is a directory --------------------------------------------------------------------


def test_shim_path_that_is_a_directory_is_foreign_and_left_untouched(tmp_path, user_env):
    shim = _shim_path(user_env)
    (shim / "inner").mkdir(parents=True)
    (shim / "inner" / "keep.txt").write_text("keep\n", encoding="utf-8")
    before = _tree(shim)

    status = _status_json(user_env, tmp_path)
    assert status["shim"] == {"path": str(shim), "state": "foreign"}

    proc = _sync_user_engine(user_env, tmp_path)

    assert proc.returncode == 0, proc.stderr
    assert shim.is_dir() and not shim.is_symlink()
    assert _tree(shim) == before
    after = _status_json(user_env, tmp_path)
    assert after["state"] == "current"
    assert after["shim"] == {"path": str(shim), "state": "foreign"}
    out = _output(proc)
    assert "foreign" in out.lower() or str(shim) in out


def test_user_mode_rerun_without_force_exits_2(user_repo, user_env):
    proc = _scaffold(user_repo.root, user_env, "--engine-mode", "user")
    assert proc.returncode == 2
    assert "--force" in proc.stderr


def test_user_mode_mentions_preexisting_project_engine_as_leftover(tmp_path, user_env):
    _install_engine(user_env, tmp_path)
    root = _make_repo(tmp_path)
    leftover = root / ".docsmith" / "engine"
    leftover.mkdir(parents=True)
    (leftover / "docsmith.py").write_text("# old vendored copy\n", encoding="utf-8")

    proc = _scaffold(root, user_env, "--engine-mode", "user")

    assert proc.returncode == 0, proc.stderr
    assert "leftover" in proc.stdout.lower()
    assert ".docsmith/engine" in proc.stdout


# --- installed user engine is usable ---------------------------------------------------------


def test_installed_user_engine_validates_user_mode_project(user_repo, user_env, tmp_path):
    proc = _run(
        ["--project-root", str(user_repo.root), "validate", "--json"],
        user_env,
        tmp_path,
        script=_engine_dir(user_env) / "docsmith.py",
    )

    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["command"] == "validate"
    assert payload["summary"]["errors"] == 0


# --- --sync-engine on a user-mode project ------------------------------------------------------


@pytest.mark.parametrize(
    "drift",
    [
        pytest.param(_append("docsmith.py"), id="docsmith-py-drifted"),
        pytest.param(_append("docsmith_lib/config.py"), id="lib-file-drifted"),
        pytest.param(_delete("docsmith_lib/config.py"), id="lib-file-deleted"),
        pytest.param(_write("docsmith_lib/stray.py", "x = 1\n"), id="lib-extra-file"),
    ],
)
def test_sync_engine_on_user_mode_project_refreshes_user_engine(
    tmp_path, user_env, user_repo, drift
):
    root = user_repo.root
    config_path = root / ".docsmith" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["engine_version"] = "stale-0.0.0"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    drift(_engine_dir(user_env))
    assert _status_json(user_env, tmp_path)["state"] == "outdated"

    proc = _scaffold(root, user_env, "--sync-engine")

    assert proc.returncode == 0, proc.stderr
    assert _status_json(user_env, tmp_path)["state"] == "current"
    assert _lib_files(_engine_dir(user_env) / "docsmith_lib") == _lib_files(
        SCRIPTS_DIR / "docsmith_lib"
    )
    stamped = json.loads(config_path.read_text(encoding="utf-8"))
    assert stamped["engine_version"]
    assert stamped["engine_version"] != "stale-0.0.0"
    assert stamped["engine_mode"] == "user"
    assert not (root / ".docsmith" / "engine").exists()


# --- template pair drift guard -----------------------------------------------------------------


def _significant(text: str) -> list:
    return [line for line in text.split("\n") if not line.lstrip().startswith("#")]


def _locate_docsmith_assignment(lines: list) -> list:
    return [i for i, line in enumerate(lines) if line.startswith("DOCSMITH :=")]


def _locate_validate_entry(lines: list) -> list:
    hook = [i for i, line in enumerate(lines) if "id: docsmith-validate" in line]
    if len(hook) != 1:
        return []
    for index in range(hook[0] + 1, len(lines)):
        if "- id:" in lines[index]:
            break
        if lines[index].lstrip().startswith("entry:"):
            return [index]
    return []


@pytest.mark.parametrize(
    "base_name, user_name, locate",
    [
        pytest.param(
            "Makefile",
            "Makefile.user",
            _locate_docsmith_assignment,
            id="makefile-vs-makefile-user",
        ),
        pytest.param(
            "pre-commit-config.yaml",
            "pre-commit-config.user.yaml",
            _locate_validate_entry,
            id="precommit-vs-precommit-user",
        ),
    ],
)
def test_user_template_differs_from_base_only_in_the_one_engine_line(
    base_name, user_name, locate
):
    base_path, user_path = TEMPLATES_DIR / base_name, TEMPLATES_DIR / user_name
    assert user_path.is_file(), f"missing template {user_path}"
    base = _significant(base_path.read_text(encoding="utf-8"))
    user = _significant(user_path.read_text(encoding="utf-8"))

    base_at, user_at = locate(base), locate(user)
    assert len(base_at) == 1, "exactly one engine line expected in the base template"
    assert len(user_at) == 1, "exactly one engine line expected in the user template"
    assert base_at == user_at, "the differing line must sit at the same position"
    assert base[base_at[0]] != user[user_at[0]]
    assert "uv run .docsmith/engine" in base[base_at[0]]
    assert "uv run .docsmith/engine" not in user[user_at[0]]
    assert "command -v docsmith" in user[user_at[0]]

    assert base[: base_at[0]] + base[base_at[0] + 1 :] == (
        user[: user_at[0]] + user[user_at[0] + 1 :]
    )
