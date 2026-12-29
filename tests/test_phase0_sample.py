"""Unit tests for scripts/phase0_sample.py using fake transcripts only."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import phase0_sample as ps  # noqa: E402


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


class Phase0SampleTest(unittest.TestCase):
    def _build_fake_env(self, tmp: Path) -> dict[str, Path]:
        projects_dir = tmp / "Projects"
        (projects_dir / "AlphaApp").mkdir(parents=True)
        (projects_dir / "BetaTool").mkdir(parents=True)
        (projects_dir / "SecretClient").mkdir(parents=True)

        ag_dir = tmp / "antigravity" / "brain"
        ag_ide_dir = tmp / "antigravity-ide" / "brain"
        claude_dir = tmp / "claude" / "projects"
        codex_dir = tmp / "codex" / "sessions"

        long_reply = "\n".join(f"reply line {i}" for i in range(1, 51))
        long_tool = "\n".join(f"tool line {i}" for i in range(1, 56))
        exact_40_tool = "\n".join(f"exact line {i}" for i in range(1, 41))
        fake_key = "sk-fake1234567890abcdef"
        fake_priv = "-----BEGIN RSA PRIVATE KEY-----\nMIIBfake\n-----END RSA PRIVATE KEY-----"
        fake_conn = "postgres://fakeuser:fakepass@localhost:5432/fakedb"
        fake_email = "alice@example.com"

        # Excluded Antigravity session (must never appear).
        excluded_rows = [
            {
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "content": "EXCLUDED_AG_MARKER AlphaApp AlphaApp",
                "created_at": "2026-12-30T00:00:00Z",
            }
        ]
        write_jsonl(
            ag_dir / "36cc2ef8-0000-0000-0000-000000000001" / ".system_generated" / "logs" / "transcript.jsonl",
            excluded_rows,
        )

        # Two included Antigravity sessions (15 segments each = 30).
        for s_num, proj in [(1, "AlphaApp"), (2, "BetaTool")]:
            rows: list[dict[str, object]] = []
            for i in range(15):
                rows.append(
                    {
                        "source": "USER_EXPLICIT",
                        "type": "USER_INPUT",
                        "content": (
                            f"AG s{s_num} req {i} working on {proj} "
                            f"key={fake_key} {fake_priv} {fake_conn} {fake_email}"
                        ),
                        "created_at": f"2026-12-20T00:{i:02d}:00Z",
                    }
                )
                rows.append(
                    {
                        "source": "MODEL",
                        "type": "PLANNER_RESPONSE",
                        "content": long_reply if i == 0 else f"AG reply {i}",
                        "created_at": f"2026-12-20T00:{i:02d}:05Z",
                    }
                )
                rows.append(
                    {
                        "source": "SYSTEM",
                        "type": "TOOL_OUTPUT",
                        "content": long_tool if i == 0 else exact_40_tool,
                        "created_at": f"2026-12-20T00:{i:02d}:10Z",
                    }
                )
            write_jsonl(
                ag_dir / f"1111111{s_num}-aaaa-bbbb-cccc-000000000000" / ".system_generated" / "logs" / "transcript.jsonl",
                rows,
            )

        # Two Claude Code sessions (10 segments each = 20), plus sidechain and tool_result lines.
        for s_num, cwd in [(1, "/fake/AlphaApp"), (2, "/fake/BetaTool")]:
            rows = []
            for i in range(10):
                rows.append(
                    {
                        "cwd": cwd,
                        "type": "user",
                        "isSidechain": False,
                        "message": {"role": "user", "content": f"Claude s{s_num} req {i}"},
                    }
                )
                rows.append(
                    {
                        "cwd": cwd,
                        "type": "user",
                        "isSidechain": True,
                        "message": {"role": "user", "content": "SIDECHAIN_SHOULD_NOT_SPLIT"},
                    }
                )
                rows.append(
                    {
                        "cwd": cwd,
                        "type": "user",
                        "isSidechain": False,
                        "message": {
                            "role": "user",
                            "content": [
                                {"type": "tool_result", "content": "TOOL_RESULT_SHOULD_NOT_SPLIT"}
                            ],
                        },
                    }
                )
                rows.append(
                    {
                        "cwd": cwd,
                        "type": "assistant",
                        "isSidechain": False,
                        "message": {"role": "assistant", "content": f"Claude reply {i}"},
                    }
                )
            write_jsonl(claude_dir / f"-fake-proj-{s_num}" / f"claude-s{s_num}.jsonl", rows)

        # Two Codex sessions (5 segments each = 10), plus one session in SecretClient (excluded in test).
        for s_num, cwd in [(1, "/fake/AlphaApp"), (2, "/fake/BetaTool"), (3, "/fake/SecretClient")]:
            rows = []
            for i in range(5):
                rows.append(
                    {
                        "timestamp": f"2026-12-21T00:{i:02d}:00Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "cwd": cwd,
                            "content": [{"type": "input_text", "text": f"Codex {cwd} req {i}"}],
                        },
                    }
                )
                rows.append(
                    {
                        "timestamp": f"2026-12-21T00:{i:02d}:10Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": f"Codex reply {i}"}],
                        },
                    }
                )
            write_jsonl(codex_dir / "2026" / "12" / "21" / f"rollout-s{s_num}.jsonl", rows)

        # One Antigravity session with no project mention -> "unknown".
        write_jsonl(
            ag_dir / "99999999-aaaa-bbbb-cccc-000000000000" / ".system_generated" / "logs" / "transcript.jsonl",
            [
                {
                    "source": "USER_EXPLICIT",
                    "type": "USER_INPUT",
                    "content": "general chat with no folder name",
                    "created_at": "2026-12-22T00:00:00Z",
                }
            ],
        )

        return {
            "antigravity_dir": ag_dir,
            "antigravity_ide_dir": ag_ide_dir,
            "claude_dir": claude_dir,
            "codex_dir": codex_dir,
            "projects_dir": projects_dir,
        }

    def test_redaction_determinism_exclusions_and_readability(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            dirs = self._build_fake_env(tmp)
            out1 = tmp / "out1"
            out2 = tmp / "out2"

            # Exclude SecretClient explicitly via collect_segments to test excluded projects.
            segments, skipped = ps.collect_segments(
                **dirs,
                excluded_projects=("SecretClient",),
            )
            self.assertEqual(len(segments), 61)
            self.assertTrue(all(s.project != "SecretClient" for s in segments))
            self.assertTrue(all(not s.session_id.startswith("36cc2ef8") for s in segments))
            self.assertTrue(any(s.project == "unknown" for s in segments))
            self.assertEqual(skipped["excluded_session"], 1)
            self.assertEqual(skipped["excluded_project"], 1)
            self.assertEqual(skipped["sidechain_line"], 20)

            # Same seed gives identical output.
            rng1 = ps.random.Random(ps.DEFAULT_SEED)
            rng2 = ps.random.Random(ps.DEFAULT_SEED)
            sample1 = rng1.sample(segments, ps.DEFAULT_SAMPLE_SIZE)
            sample2 = rng2.sample(segments, ps.DEFAULT_SAMPLE_SIZE)
            self.assertEqual(
                [(s.source, s.session_id, s.segment_index) for s in sample1],
                [(s.source, s.session_id, s.segment_index) for s in sample2],
            )

            ps.write_outputs(out1, sample1, ps.DEFAULT_SEED, skipped)
            ps.write_outputs(out2, sample2, ps.DEFAULT_SEED, skipped)
            md1 = (out1 / "segments.md").read_text(encoding="utf-8")
            md2 = (out2 / "segments.md").read_text(encoding="utf-8")
            self.assertEqual(md1, md2)

            # Planted secrets never appear; redaction placeholders do.
            self.assertNotIn("sk-fake1234567890abcdef", md1)
            self.assertNotIn("MIIBfake", md1)
            self.assertNotIn("postgres://fakeuser:fakepass@localhost:5432/fakedb", md1)
            self.assertNotIn("alice@example.com", md1)
            self.assertNotIn("EXCLUDED_AG_MARKER", md1)
            self.assertNotIn("SecretClient", md1)
            self.assertIn("[REDACTED_KEY]", md1)
            self.assertIn("[REDACTED_PRIVATE_KEY]", md1)
            self.assertIn("[REDACTED_CONNECTION_STRING]", md1)
            self.assertIn("[REDACTED_EMAIL]", md1)

            # Sidechain & tool_result lines never created extra segments.
            self.assertNotIn("SIDECHAIN_SHOULD_NOT_SPLIT", md1)
            self.assertIn("TOOL_RESULT_SHOULD_NOT_SPLIT", md1)

            # labels.csv has exact header and zero data rows.
            with (out1 / "labels.csv").open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(
                rows,
                [["segment_id", "label", "type", "claim", "reason", "evidence_file", "testable"]],
            )

    def test_redaction_cases_and_ordinary_code(self) -> None:
        sk_live_sample = "sk_live_" + ("a" * 24)
        cases = [
            ("OPENAI_API_KEY=abcd1234efgh5678ijkl", "abcd1234efgh5678ijkl"),
            ("DB_PASSWORD=supersecretvalue", "supersecretvalue"),
            ("JWT_SECRET: hunter2hunter2", "hunter2hunter2"),
            (
                "GITHUB_TOKEN=0123456789abcdef0123456789abcdef01234567",
                "0123456789abcdef0123456789abcdef01234567",
            ),
            ('{"password": "supersecretvalue", "apiKey": "abcdefgh12345678"}', "supersecretvalue"),
            ('{"password": "supersecretvalue", "apiKey": "abcdefgh12345678"}', "abcdefgh12345678"),
            (r'{\"client_secret\": \"abcdefgh12345678\"}', "abcdefgh12345678"),
            (
                "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            ),
            ("postgresql+psycopg2://u:pw123456@host/db", "pw123456"),
            ("https://user:pw123456@github.com/a/b.git", "pw123456"),
            ("Cookie: session=abcdef1234567890abcdef", "abcdef1234567890abcdef"),
            (sk_live_sample, sk_live_sample),
        ]
        for raw, secret in cases:
            with self.subTest(raw=raw):
                redacted = ps.redact(raw)
                self.assertNotIn(secret, redacted)

        self.assertEqual(ps.redact("token = get_token()"), "token = get_token()")

    def test_refuses_to_overwrite_non_empty_labels_csv(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            dirs = self._build_fake_env(tmp)
            out_dir = tmp / "out"
            out_dir.mkdir(parents=True)
            labels_path = out_dir / "labels.csv"
            original_csv = (
                "segment_id,label,type,claim,reason,evidence_file,testable\n"
                "S01,Y,decision,kept,reason,file.py,yes\n"
            )
            labels_path.write_text(original_csv, encoding="utf-8")

            err_buf = io.StringIO()
            with contextlib.redirect_stderr(err_buf):
                rc = ps.main(
                    [
                        "--out-dir",
                        str(out_dir),
                        "--antigravity-dir",
                        str(dirs["antigravity_dir"]),
                        "--antigravity-ide-dir",
                        str(dirs["antigravity_ide_dir"]),
                        "--claude-dir",
                        str(dirs["claude_dir"]),
                        "--codex-dir",
                        str(dirs["codex_dir"]),
                        "--projects-dir",
                        str(dirs["projects_dir"]),
                    ]
                )
            self.assertEqual(rc, 1)
            self.assertIn("already contains rows below the header", err_buf.getvalue())
            self.assertEqual(labels_path.read_text(encoding="utf-8"), original_csv)
            self.assertFalse((out_dir / "segments.md").exists())

    def test_antigravity_generic_truncated_and_only_planner_response_is_reply(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            ag_dir = tmp / "antigravity" / "brain"
            projects_dir = tmp / "Projects"
            (projects_dir / "AlphaApp").mkdir(parents=True)

            long_reply = "\n".join(f"reply {i}" for i in range(1, 51))
            long_generic = "\n".join(f"generic {i}" for i in range(1, 56))
            write_jsonl(
                ag_dir / "22222222-aaaa-bbbb-cccc-000000000000" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {
                        "source": "USER_EXPLICIT",
                        "type": "USER_INPUT",
                        "content": "Check AlphaApp",
                        "created_at": "2026-12-20T00:00:00Z",
                    },
                    {
                        "source": "MODEL",
                        "type": "PLANNER_RESPONSE",
                        "content": long_reply,
                        "created_at": "2026-12-20T00:00:05Z",
                    },
                    {
                        "source": "MODEL",
                        "type": "GENERIC",
                        "content": long_generic,
                        "created_at": "2026-12-20T00:00:06Z",
                    },
                ],
            )
            segments, _ = ps.collect_segments(
                antigravity_dir=ag_dir,
                antigravity_ide_dir=tmp / "missing",
                claude_dir=tmp / "missing",
                codex_dir=tmp / "missing",
                projects_dir=projects_dir,
            )
            self.assertEqual(len(segments), 1)
            blocks = dict(segments[0].blocks)
            self.assertEqual(blocks["Agent reply"], long_reply)
            self.assertIn("Tool output (GENERIC)", blocks)
            self.assertIn("[... 15 lines cut ...]", blocks["Tool output (GENERIC)"])
            self.assertNotIn("generic 25", blocks["Tool output (GENERIC)"])

    def test_codex_environment_context_does_not_start_segment(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            codex_dir = tmp / "codex" / "sessions"
            write_jsonl(
                codex_dir / "2026" / "12" / "21" / "rollout-env.jsonl",
                [
                    {
                        "timestamp": "2026-12-21T00:00:00Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "cwd": "/fake/AlphaApp",
                            "content": [
                                {"type": "input_text", "text": "<environment_context>\nfoo\n</environment_context>"}
                            ],
                        },
                    },
                    {
                        "timestamp": "2026-12-21T00:00:05Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [{"type": "input_text", "text": "Real request"}],
                        },
                    },
                    {
                        "timestamp": "2026-12-21T00:00:10Z",
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [
                                {"type": "input_text", "text": "  <environment_context>\nmid\n</environment_context>"}
                            ],
                        },
                    },
                ],
            )
            segments, skipped = ps.collect_segments(
                antigravity_dir=tmp / "missing",
                antigravity_ide_dir=tmp / "missing",
                claude_dir=tmp / "missing",
                codex_dir=codex_dir,
                projects_dir=tmp / "missing",
            )
            self.assertEqual(len(segments), 1)
            self.assertEqual(segments[0].blocks[0], ("User request", "Real request"))
            self.assertEqual(skipped["injected_environment_context"], 2)

    def test_tool_call_string_values_truncated_before_json(self) -> None:
        long_file = "\n".join(f"file line {i}" for i in range(1, 56))
        formatted_dict = ps.format_tool_call_value({"path": "a.py", "content": long_file})
        parsed = json.loads(formatted_dict)
        self.assertEqual(parsed["path"], "a.py")
        self.assertIn("[... 15 lines cut ...]", parsed["content"])
        self.assertNotIn("file line 25", parsed["content"])

        formatted_json_str = ps.format_tool_call_value(json.dumps({"content": long_file}))
        parsed_str = json.loads(formatted_json_str)
        self.assertIn("[... 15 lines cut ...]", parsed_str["content"])
        self.assertNotIn("file line 25", parsed_str["content"])

    def test_tool_output_truncation_rule(self) -> None:
        exact_40 = "\n".join(f"line {i}" for i in range(1, 41))
        self.assertEqual(ps.truncate_tool_output(exact_40), exact_40)

        lines_55 = "\n".join(f"line {i}" for i in range(1, 56))
        cut = ps.truncate_tool_output(lines_55)
        cut_lines = cut.splitlines()
        self.assertEqual(len(cut_lines), 41)
        self.assertEqual(cut_lines[0], "line 1")
        self.assertEqual(cut_lines[19], "line 20")
        self.assertEqual(cut_lines[20], "[... 15 lines cut ...]")
        self.assertEqual(cut_lines[21], "line 36")
        self.assertEqual(cut_lines[40], "line 55")

    def test_count_flag_and_fewer_than_50_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            dirs = self._build_fake_env(tmp)
            out_dir = tmp / "out"

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = ps.main(
                    [
                        "--count",
                        "--out-dir",
                        str(out_dir),
                        "--antigravity-dir",
                        str(dirs["antigravity_dir"]),
                        "--antigravity-ide-dir",
                        str(dirs["antigravity_ide_dir"]),
                        "--claude-dir",
                        str(dirs["claude_dir"]),
                        "--codex-dir",
                        str(dirs["codex_dir"]),
                        "--projects-dir",
                        str(dirs["projects_dir"]),
                    ]
                )
            self.assertEqual(rc, 0)
            self.assertFalse(out_dir.exists())
            out = buf.getvalue()
            self.assertIn("Total eligible segments: 66", out)
            self.assertNotIn("sk-fake1234567890abcdef", out)
            self.assertNotIn("general chat", out)

            # Empty source dirs -> fewer than 50 -> non-zero exit.
            empty = tmp / "empty"
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err_buf):
                rc_fail = ps.main(
                    [
                        "--count",
                        "--antigravity-dir",
                        str(empty),
                        "--antigravity-ide-dir",
                        str(empty),
                        "--claude-dir",
                        str(empty),
                        "--codex-dir",
                        str(empty),
                        "--projects-dir",
                        str(empty),
                    ]
                )
            self.assertEqual(rc_fail, 1)
            self.assertIn("need at least 50", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
