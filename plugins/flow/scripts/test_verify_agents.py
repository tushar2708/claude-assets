import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from verify_agents import verify_pair


class VerifyPairTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.claude = Path(fixture.name) / "sample.md"
        self.codex = Path(fixture.name) / "sample.toml"

    def compare(self, left="Shared\n", right="Shared\n", extra="", adapters=()):
        self.claude.write_text(
            "---\nname: sample\ndescription: >-\n  Sample\n  description\n"
            "model: sonnet\neffort: medium\ncolor: red\n"
            "tools: [Read, Write, Edit, Grep, Glob, Bash, AskUserQuestion, Skill]\n---\n\n" + left,
            encoding="utf-8",
        )
        self.codex.write_text(
            'name = "sample"\ndescription = "Sample description"\nmodel = "terra-test"\n'
            'model_reasoning_effort = "medium"\ndeveloper_instructions = ' + json.dumps(right)
            + "\n" + extra,
            encoding="utf-8",
        )
        return verify_pair(self.claude, self.codex, {"sonnet": "terra-test"}, adapters)

    def test_equivalent_metadata_and_newlines(self):
        self.assertEqual(self.compare(right="Shared\r\n"), [])

    def test_reports_prompt_drift(self):
        self.assertIn("+Changed", self.compare(right="Changed\n"))

    def test_reports_model_drift(self):
        self.compare()
        content = self.codex.read_text(encoding="utf-8").replace("terra-test", "other")
        self.codex.write_text(content, encoding="utf-8")
        self.assertIn("model: expected 'terra-test', got 'other'", verify_pair(
            self.claude, self.codex, {"sonnet": "terra-test"}, (),
        ))

    def test_rejects_unreviewed_metadata(self):
        with self.assertRaisesRegex(ValueError, "unreviewed fields"):
            self.compare(extra='sandbox_mode = "read-only"\n')

    def test_rejects_malformed_metadata(self):
        with self.assertRaises(tomllib.TOMLDecodeError):
            self.compare(extra="name = [\n")
        self.compare()
        content = self.claude.read_text(encoding="utf-8").replace("name: sample\n", "name: sample\nname: sample\n")
        self.claude.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate keys"):
            verify_pair(self.claude, self.codex, {"sonnet": "terra-test"}, ())

    def test_ignores_only_approved_adapter_contents(self):
        block = "<!-- BEGIN FLOW HOST ADAPTER: question -->\n{}\n<!-- END FLOW HOST ADAPTER: question -->\n"
        left = block.format("Claude")
        right = block.format("Codex")
        self.assertEqual(self.compare(left, right, adapters=("question",)), [])
        self.assertIn("+outside", self.compare(left, right + "outside\n", adapters=("question",)))
        with self.assertRaisesRegex(ValueError, "unexpected adapter"):
            self.compare(left, right)
        with self.assertRaisesRegex(ValueError, "expected closed adapter"):
            self.compare(left, "<!-- BEGIN FLOW HOST ADAPTER: question -->\nUnclosed", adapters=("question",))


if __name__ == "__main__":
    unittest.main()
