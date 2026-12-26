# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6,<7"]
# ///
"""Check the semantic metadata and shared prompt of each Flow agent pair."""

import difflib
import re
import sys
import tomllib
from pathlib import Path

import yaml


AGENTS = Path(__file__).resolve().parents[1] / "agents"
CLAUDE_FIELDS = {"name", "description", "model", "effort", "color", "tools"}
CODEX_FIELDS = {"name", "description", "model", "model_reasoning_effort", "developer_instructions"}
FILE_AND_QUESTION_TOOLS = {"Read", "Write", "Edit", "Grep", "Glob", "Bash", "AskUserQuestion"}
EFFORTS = {"low", "medium", "high", "xhigh"}
MARKER = re.compile(r"<!-- (BEGIN|END) FLOW HOST ADAPTER: ([a-z0-9-]+) -->")


def read_claude(path):
    source = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    opening, separator, rest = source.partition("\n")
    header, closing, body = rest.partition("\n---\n")
    if opening != "---" or not separator or not closing:
        raise ValueError("expected YAML frontmatter bounded by ---")
    node = yaml.compose(header, Loader=yaml.SafeLoader)
    if not isinstance(node, yaml.MappingNode):
        raise ValueError("frontmatter must be a mapping")
    keys = [key.value for key, _ in node.value if isinstance(key, yaml.ScalarNode)]
    if len(keys) != len(node.value) or len(keys) != len(set(keys)):
        raise ValueError("frontmatter contains invalid or duplicate keys")
    return yaml.safe_load(header), body.removeprefix("\n")


def shared_prompt(body, allowed):
    body = body.replace("\r\n", "\n").removesuffix("\n")
    shared = []
    seen = set()
    active = None
    for line in body.split("\n"):
        if line.lstrip().startswith("<!--") and "FLOW HOST ADAPTER" in line:
            match = MARKER.fullmatch(line)
            if not match:
                raise ValueError(f"malformed adapter marker: {line}")
            action, name = match.groups()
            if action == "BEGIN" and active is None and name in allowed and name not in seen:
                active = name
                seen.add(name)
                shared.append(line)  # Keep the anchor so blocks cannot move silently.
            elif action == "END" and active == name:
                active = None
            else:
                raise ValueError(f"unexpected adapter marker: {line}")
        elif active is None:
            shared.append(line)
    if active or seen != set(allowed):
        raise ValueError(f"expected closed adapter blocks for {sorted(allowed)}")
    return shared


def verify_pair(claude_path, codex_path, models, adapters):
    claude, body = read_claude(claude_path)
    codex = tomllib.loads(codex_path.read_bytes().decode("utf-8"))
    for host, metadata, fields in (("Claude", claude, CLAUDE_FIELDS), ("Codex", codex, CODEX_FIELDS)):
        unknown = metadata.keys() - fields
        if unknown:
            raise ValueError(f"{host} has unreviewed fields: {sorted(unknown)}")
    for field in ("name", "description"):
        if not isinstance(claude.get(field), str) or not claude[field].strip():
            raise ValueError(f"Claude {field} must be a nonempty string")
    if claude["name"] != claude_path.stem:
        raise ValueError("Claude name must match the filename")
    tools = claude.get("tools")
    required_tools = FILE_AND_QUESTION_TOOLS
    if claude["name"] != "docsmith-doc-author":
        required_tools = required_tools | {"Skill"}
    if (not isinstance(tools, list) or any(not isinstance(tool, str) for tool in tools)
            or len(tools) != len(required_tools) or set(tools) != required_tools):
        raise ValueError(f"Claude tools: expected {sorted(required_tools)}, got {tools!r}")
    model = claude.get("model")
    if not isinstance(model, str) or (model != "inherit" and model not in models):
        raise ValueError(f"unmapped Claude model: {model!r}")
    effort = claude.get("effort")
    if "effort" in claude and (not isinstance(effort, str) or effort not in EFFORTS):
        raise ValueError(f"unmapped Claude effort: {effort!r}")
    expected = {"name": claude["name"], "description": claude["description"],
                "model": models.get(model), "model_reasoning_effort": effort}
    differences = [f"{key}: expected {value!r}, got {codex.get(key)!r}"
                   for key, value in expected.items() if codex.get(key) != value]
    instructions = codex.get("developer_instructions")
    if not isinstance(instructions, str) or not instructions.strip() or not body.strip():
        raise ValueError("both prompts must be nonempty")
    differences.extend(difflib.unified_diff(
        shared_prompt(body, adapters), shared_prompt(instructions, adapters),
        fromfile=str(claude_path), tofile=str(codex_path), lineterm="",
    ))
    return differences


def verify(directory):
    config = tomllib.loads((directory / "portability.toml").read_text(encoding="utf-8"))
    models, adapters = config["models"], config["host_adapters"]
    if set(config) != {"models", "host_adapters"} or set(models) != {"fable", "opus", "sonnet", "haiku"}:
        raise ValueError("invalid portability mapping sections or model categories")
    if any(not isinstance(value, str) or not value.strip() for value in models.values()):
        raise ValueError("model IDs must be nonempty strings")
    claude = {path.stem: path for path in directory.glob("*.md")}
    codex = {path.stem: path for path in (directory / "codex").glob("*.toml")}
    if not claude or claude.keys() != codex.keys():
        raise ValueError(f"unpaired agents: Claude-only {sorted(claude.keys() - codex.keys())}, "
                         f"Codex-only {sorted(codex.keys() - claude.keys())}")
    for name, blocks in adapters.items():
        if name not in claude or not isinstance(blocks, list) or any(
            not isinstance(block, str) or not re.fullmatch(r"[a-z0-9-]+", block) for block in blocks
        ) or len(blocks) != len(set(blocks)):
            raise ValueError(f"invalid adapter allowlist for {name}")
    success = True
    for name in sorted(claude):
        blocks = adapters.get(name, [])
        try:
            differences = verify_pair(claude[name], codex[name], models, blocks)
        except (ValueError, OSError, yaml.YAMLError) as error:
            differences = [str(error)]
        if differences:
            print(f"FAIL {name}\n" + "\n".join(differences), file=sys.stderr)
            success = False
        else:
            print(f"OK {name} (Claude-only color; required Claude tools checked; "
                  f"skipped adapters: {', '.join(blocks) or 'none'})")
    return success


if __name__ == "__main__":
    try:
        sys.exit(0 if verify(AGENTS) else 1)
    except (KeyError, ValueError, OSError) as error:
        sys.exit(f"Agent verification failed: {error}")
