#!/usr/bin/env python3
"""Sample 50 redacted session segments for Phase 0 hand labelling (D34).

Standard library only. Sends nothing over the network.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_SEED = 20261230
DEFAULT_SAMPLE_SIZE = 50
MIN_SESSIONS = 5
MIN_PROJECTS = 2

TOOL_OUTPUT_MAX_LINES = 40
TOOL_OUTPUT_HEAD_LINES = 20
TOOL_OUTPUT_TAIL_LINES = 20

LABELS_COLUMNS = [
    "segment_id",
    "label",
    "type",
    "claim",
    "reason",
    "evidence_file",
    "testable",
]

# Confirmed by owner on 2026-12-30.
EXCLUDED_ANTIGRAVITY_PREFIXES: tuple[str, ...] = (
    "36cc2ef8",
    "46b8b43b",
    "ff930597",
)
EXCLUDED_PROJECTS: tuple[str, ...] = ()

# Antigravity values (confirmed by owner).
ANTIGRAVITY_USER_SOURCE = "USER_EXPLICIT"
ANTIGRAVITY_USER_TYPE = "USER_INPUT"
ANTIGRAVITY_REPLY_TYPE = "PLANNER_RESPONSE"
ANTIGRAVITY_TOOL_OUTPUT_TYPE = "GENERIC"

# Claude Code values (unverified defaults: confirm with distinct-values command).
CLAUDE_USER_TYPES = {"user"}
CLAUDE_ASSISTANT_TYPES = {"assistant"}
CLAUDE_TOOL_RESULT_BLOCK_TYPE = "tool_result"

# Codex values (unverified defaults: confirm with distinct-values command).
CODEX_RESPONSE_ITEM_TYPE = "response_item"
CODEX_MESSAGE_PAYLOAD_TYPE = "message"
CODEX_TOOL_CALL_PAYLOAD_TYPES = {"function_call", "custom_tool_call"}
CODEX_TOOL_OUTPUT_PAYLOAD_TYPES = {"function_call_output", "custom_tool_call_output"}

CALL_EXPR_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*\(.*\)$")

GENERIC_SECRET_RE = re.compile(
    r"(?i)\b("
    r"[A-Za-z0-9_]*(?:api[_-]?key|access[_-]?key|access[_-]?token|auth[_-]?token|"
    r"refresh[_-]?token|secret[_-]?key|client[_-]?secret|private[_-]?key|"
    r"password|passwd|secret|token)"
    r"(?:\\?[\"'])?\s*[:=]\s*"
    r")"
    r"(?P<quote>\\?[\"']?)"
    r"(?P<value>(?!\[REDACTED_)[^\s\"',;}\\]{8,})"
    r"(?P=quote)"
)

REDACTION_RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
            re.DOTALL,
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        re.compile(
            r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb|redis|rediss|"
            r"amqp|amqps|mssql|sqlite)(?:\+[a-z0-9_.\-]+)?://[^\s\"'<>`]+",
            re.IGNORECASE,
        ),
        "[REDACTED_CONNECTION_STRING]",
    ),
    (
        re.compile(
            r"\bjdbc:[a-z0-9]+://[^\s\"'<>`]+",
            re.IGNORECASE,
        ),
        "[REDACTED_CONNECTION_STRING]",
    ),
    (
        re.compile(
            r"\bhttps?://[^/\s:@\"'<>`]+:[^/\s@\"'<>`]+@[^\s\"'<>`]+",
            re.IGNORECASE,
        ),
        "[REDACTED_CONNECTION_STRING]",
    ),
    (
        re.compile(
            r"(?i)\b((?:set-)?cookie(?:\\?[\"'])?\s*[:=]\s*(?:\\?[\"'])?)"
            r"(?!\[REDACTED_)[^\r\n\"'\\`]+"
        ),
        r"\1[REDACTED_SECRET]",
    ),
    (
        re.compile(
            r"(?i)(authorization\s*[:=]\s*(?:bearer|basic|token)\s+)[^\s\"'`]+",
        ),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        re.compile(r"\b(Bearer\s+)[A-Za-z0-9._\-]{16,}"),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        re.compile(
            r"\beyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b"
        ),
        "[REDACTED_TOKEN]",
    ),
    (
        re.compile(
            r"\b(?:"
            r"sk-[A-Za-z0-9_\-]{12,}|"
            r"gsk_[A-Za-z0-9_\-]{12,}|"
            r"gh[pousr]_[A-Za-z0-9]{12,}|"
            r"github_pat_[A-Za-z0-9_]{12,}|"
            r"glpat-[A-Za-z0-9_\-]{12,}|"
            r"xox[baprs]-[A-Za-z0-9\-]{10,}|"
            r"AKIA[0-9A-Z]{16}|"
            r"ASIA[0-9A-Z]{16}|"
            r"AIza[0-9A-Za-z_\-]{20,}|"
            r"hf_[A-Za-z0-9]{16,}|"
            r"npm_[A-Za-z0-9]{16,}|"
            r"pypi-[A-Za-z0-9_\-]{16,}|"
            r"(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{12,}"
            r")\b"
        ),
        "[REDACTED_KEY]",
    ),
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")


@dataclass
class Segment:
    source: str
    project: str
    session_id: str
    segment_index: int
    started_at: str
    blocks: list[tuple[str, str]] = field(default_factory=list)


def _redact_secret_match(match: re.Match[str]) -> str:
    prefix = match.group(1)
    quote = match.group("quote")
    value = match.group("value")
    if not quote and CALL_EXPR_RE.match(value):
        return match.group(0)
    return f"{prefix}{quote}[REDACTED_SECRET]{quote}"


def redact(text: str) -> str:
    result = text
    for pattern, replacement in REDACTION_RULES:
        result = pattern.sub(replacement, result)
    result = GENERIC_SECRET_RE.sub(_redact_secret_match, result)
    result = EMAIL_RE.sub("[REDACTED_EMAIL]", result)
    return result


def truncate_tool_output(
    text: str,
    max_lines: int = TOOL_OUTPUT_MAX_LINES,
    head: int = TOOL_OUTPUT_HEAD_LINES,
    tail: int = TOOL_OUTPUT_TAIL_LINES,
) -> str:
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text
    cut = len(lines) - head - tail
    word = "line" if cut == 1 else "lines"
    return "\n".join(lines[:head] + [f"[... {cut} {word} cut ...]"] + lines[-tail:])


def truncate_strings_in_value(value: object) -> object:
    if isinstance(value, str):
        return truncate_tool_output(value)
    if isinstance(value, list):
        return [truncate_strings_in_value(item) for item in value]
    if isinstance(value, dict):
        return {k: truncate_strings_in_value(v) for k, v in value.items()}
    return value


def format_tool_call_value(value: object) -> str:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return truncate_tool_output(value)
        if isinstance(parsed, (dict, list)):
            return to_text(truncate_strings_in_value(parsed))
        return truncate_tool_output(value)
    if isinstance(value, (dict, list)):
        return to_text(truncate_strings_in_value(value))
    return to_text(value)


def to_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=2)


def read_jsonl(path: Path, skipped: Counter[str]) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    skipped["empty_line"] += 1
                    continue
                try:
                    obj = json.loads(s)
                except json.JSONDecodeError:
                    skipped["invalid_json"] += 1
                    continue
                if not isinstance(obj, dict):
                    skipped["non_object_json"] += 1
                    continue
                records.append(obj)
    except OSError:
        skipped["read_error"] += 1
    return records


def list_project_names(projects_dir: Path) -> list[str]:
    if not projects_dir.exists():
        return []
    try:
        return sorted(
            p.name
            for p in projects_dir.iterdir()
            if p.is_dir() and not p.name.startswith(".")
        )
    except OSError:
        return []


def detect_antigravity_project(
    records: list[dict[str, object]],
    project_patterns: list[tuple[str, re.Pattern[str]]],
) -> str:
    if not project_patterns:
        return "unknown"
    counts: Counter[str] = Counter()
    for obj in records:
        haystack = json.dumps(obj, ensure_ascii=False)
        for name, pattern in project_patterns:
            matches = pattern.findall(haystack)
            if matches:
                counts[name] += len(matches)
    if not counts:
        return "unknown"
    best = sorted(counts.items(), key=lambda item: (-item[1], item[0].lower(), item[0]))
    return best[0][0]


def parse_antigravity_dir(
    source: str,
    base: Path,
    project_patterns: list[tuple[str, re.Pattern[str]]],
    excluded_prefixes: tuple[str, ...],
    excluded_projects: set[str],
    skipped: Counter[str],
) -> list[Segment]:
    if not base.exists():
        return []
    segments: list[Segment] = []
    try:
        dirs = sorted((d for d in base.iterdir() if d.is_dir()), key=lambda p: p.name)
    except OSError:
        skipped["read_error"] += 1
        return []

    for d in dirs:
        session_id = d.name
        if any(session_id.startswith(prefix) for prefix in excluded_prefixes):
            skipped["excluded_session"] += 1
            continue
        transcript = d / ".system_generated" / "logs" / "transcript.jsonl"
        if not transcript.is_file():
            continue
        records = read_jsonl(transcript, skipped)
        if not records:
            continue
        project = detect_antigravity_project(records, project_patterns)
        if project in excluded_projects:
            skipped["excluded_project"] += 1
            continue

        current: Segment | None = None
        seg_idx = 0
        for obj in records:
            src = obj.get("source")
            typ = obj.get("type")
            content = obj.get("content")
            thinking = obj.get("thinking")
            tool_calls = obj.get("tool_calls")
            created_at = str(obj.get("created_at", ""))

            if src == ANTIGRAVITY_USER_SOURCE and typ == ANTIGRAVITY_USER_TYPE:
                seg_idx += 1
                current = Segment(
                    source=source,
                    project=project,
                    session_id=session_id,
                    segment_index=seg_idx,
                    started_at=created_at,
                )
                current.blocks.append(("User request", to_text(content)))
                segments.append(current)
                continue

            if current is None:
                skipped["before_first_user_request"] += 1
                continue

            if isinstance(thinking, str) and thinking.strip():
                current.blocks.append(("Agent thinking", thinking))

            if typ == ANTIGRAVITY_REPLY_TYPE:
                text = to_text(content)
                if text.strip():
                    current.blocks.append(("Agent reply", text))
                if tool_calls:
                    current.blocks.append(("Tool call", format_tool_call_value(tool_calls)))
            elif typ == ANTIGRAVITY_TOOL_OUTPUT_TYPE:
                text = to_text(content)
                if text.strip():
                    current.blocks.append(("Tool output (GENERIC)", truncate_tool_output(text)))
                if tool_calls:
                    current.blocks.append(("Tool call", format_tool_call_value(tool_calls)))
            else:
                text = to_text(content)
                if text.strip():
                    label = f"Tool output ({typ or src or 'unknown'})"
                    current.blocks.append((label, truncate_tool_output(text)))
                if tool_calls:
                    current.blocks.append(("Tool call", format_tool_call_value(tool_calls)))
    return segments


def cwd_basename(cwd_value: object) -> str | None:
    if not isinstance(cwd_value, str):
        return None
    cleaned = cwd_value.strip().rstrip("/")
    if not cleaned:
        return None
    return os.path.basename(cleaned) or cleaned


def extract_claude_blocks(content: object) -> tuple[list[str], list[str], list[str], list[str]]:
    """Return (texts, thinking_blocks, tool_uses, tool_results)."""
    texts: list[str] = []
    thinking_blocks: list[str] = []
    tool_uses: list[str] = []
    tool_results: list[str] = []

    if isinstance(content, str):
        if content.strip():
            texts.append(content)
        return texts, thinking_blocks, tool_uses, tool_results

    if isinstance(content, list):
        for block in content:
            if isinstance(block, str):
                if block.strip():
                    texts.append(block)
                continue
            if not isinstance(block, dict):
                continue
            btype = block.get("type")
            if btype == CLAUDE_TOOL_RESULT_BLOCK_TYPE:
                tool_results.append(to_text(block.get("content")))
            elif btype == "text":
                t = block.get("text")
                if isinstance(t, str) and t.strip():
                    texts.append(t)
            elif btype == "thinking":
                t = block.get("thinking")
                if isinstance(t, str) and t.strip():
                    thinking_blocks.append(t)
            elif btype == "tool_use":
                name = block.get("name", "unknown")
                inp = format_tool_call_value(block.get("input"))
                tool_uses.append(f"{name}\n{inp}".strip())
    return texts, thinking_blocks, tool_uses, tool_results


def parse_claude_dir(
    base: Path,
    excluded_projects: set[str],
    skipped: Counter[str],
) -> list[Segment]:
    if not base.exists():
        return []
    segments: list[Segment] = []
    try:
        proj_dirs = sorted((p for p in base.iterdir() if p.is_dir()), key=lambda p: p.name)
    except OSError:
        skipped["read_error"] += 1
        return []

    for proj_dir in proj_dirs:
        try:
            files = sorted(proj_dir.glob("*.jsonl"), key=lambda p: p.name)
        except OSError:
            skipped["read_error"] += 1
            continue
        for f in files:
            session_id = f.stem
            records = read_jsonl(f, skipped)
            if not records:
                continue
            project = next(
                (bn for obj in records if (bn := cwd_basename(obj.get("cwd"))) is not None),
                proj_dir.name,
            )
            if project in excluded_projects:
                skipped["excluded_project"] += 1
                continue

            current: Segment | None = None
            seg_idx = 0
            for obj in records:
                if obj.get("isSidechain") is True:
                    skipped["sidechain_line"] += 1
                    continue
                typ = obj.get("type")
                msg = obj.get("message")
                if not isinstance(msg, dict):
                    skipped["non_message_line"] += 1
                    continue
                role = msg.get("role")
                texts, thinking_blocks, tool_uses, tool_results = extract_claude_blocks(
                    msg.get("content")
                )
                ts = str(obj.get("timestamp", ""))

                is_user_request = (
                    typ in CLAUDE_USER_TYPES
                    and role == "user"
                    and not tool_results
                    and bool(texts)
                )
                if is_user_request:
                    seg_idx += 1
                    current = Segment(
                        source="claude_code",
                        project=project,
                        session_id=session_id,
                        segment_index=seg_idx,
                        started_at=ts,
                    )
                    current.blocks.append(("User request", "\n\n".join(texts)))
                    segments.append(current)
                    continue

                if current is None:
                    skipped["before_first_user_request"] += 1
                    continue

                if tool_results:
                    for tr in tool_results:
                        current.blocks.append(("Tool output", truncate_tool_output(tr)))
                    continue

                if typ in CLAUDE_ASSISTANT_TYPES or role == "assistant":
                    for th in thinking_blocks:
                        current.blocks.append(("Agent thinking", th))
                    if texts:
                        current.blocks.append(("Agent reply", "\n\n".join(texts)))
                    for tu in tool_uses:
                        current.blocks.append(("Tool call", tu))
                else:
                    skipped["unrecognized_entry"] += 1
    return segments


def extract_codex_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "\n\n".join(parts)
    return ""


def parse_codex_dir(
    base: Path,
    excluded_projects: set[str],
    skipped: Counter[str],
) -> list[Segment]:
    if not base.exists():
        return []
    segments: list[Segment] = []
    try:
        files = sorted(base.rglob("*.jsonl"), key=lambda p: str(p))
    except OSError:
        skipped["read_error"] += 1
        return []

    for f in files:
        session_id = f.stem
        records = read_jsonl(f, skipped)
        if not records:
            continue
        project = "unknown"
        for obj in records:
            payload = obj.get("payload")
            bn = cwd_basename(payload.get("cwd")) if isinstance(payload, dict) else None
            if bn is None:
                bn = cwd_basename(obj.get("cwd"))
            if bn is not None:
                project = bn
                break
        if project in excluded_projects:
            skipped["excluded_project"] += 1
            continue

        current: Segment | None = None
        seg_idx = 0
        for obj in records:
            typ = obj.get("type")
            payload = obj.get("payload")
            ts = str(obj.get("timestamp", ""))
            if typ != CODEX_RESPONSE_ITEM_TYPE or not isinstance(payload, dict):
                skipped["non_response_item"] += 1
                continue

            ptype = payload.get("type")
            role = payload.get("role")

            if ptype == CODEX_MESSAGE_PAYLOAD_TYPE and role == "user":
                text = extract_codex_text(payload.get("content"))
                if not text.strip():
                    skipped["empty_user_message"] += 1
                    continue
                if text.lstrip().startswith("<environment_context>"):
                    skipped["injected_environment_context"] += 1
                    continue
                seg_idx += 1
                current = Segment(
                    source="codex",
                    project=project,
                    session_id=session_id,
                    segment_index=seg_idx,
                    started_at=ts,
                )
                current.blocks.append(("User request", text))
                segments.append(current)
                continue

            if current is None:
                skipped["before_first_user_request"] += 1
                continue

            if ptype == CODEX_MESSAGE_PAYLOAD_TYPE and role == "assistant":
                text = extract_codex_text(payload.get("content"))
                if text.strip():
                    current.blocks.append(("Agent reply", text))
            elif ptype in CODEX_TOOL_CALL_PAYLOAD_TYPES:
                name = payload.get("name", "unknown")
                args = payload.get("arguments", payload.get("input", ""))
                current.blocks.append(("Tool call", f"{name}\n{format_tool_call_value(args)}".strip()))
            elif ptype in CODEX_TOOL_OUTPUT_PAYLOAD_TYPES:
                out = to_text(payload.get("output"))
                current.blocks.append(("Tool output", truncate_tool_output(out)))
            else:
                skipped["unrecognized_entry"] += 1
    return segments


def collect_segments(
    antigravity_dir: Path,
    antigravity_ide_dir: Path,
    claude_dir: Path,
    codex_dir: Path,
    projects_dir: Path,
    excluded_antigravity_prefixes: tuple[str, ...] = EXCLUDED_ANTIGRAVITY_PREFIXES,
    excluded_projects: tuple[str, ...] = EXCLUDED_PROJECTS,
) -> tuple[list[Segment], Counter[str]]:
    skipped: Counter[str] = Counter()
    excluded_proj_set = set(excluded_projects)
    project_names = list_project_names(projects_dir)
    project_patterns = [
        (
            name,
            re.compile(r"(?<![A-Za-z0-9_\-])" + re.escape(name) + r"(?![A-Za-z0-9_\-])"),
        )
        for name in project_names
    ]

    all_segments: list[Segment] = []
    all_segments.extend(
        parse_antigravity_dir(
            "antigravity",
            antigravity_dir,
            project_patterns,
            excluded_antigravity_prefixes,
            excluded_proj_set,
            skipped,
        )
    )
    all_segments.extend(
        parse_antigravity_dir(
            "antigravity_ide",
            antigravity_ide_dir,
            project_patterns,
            excluded_antigravity_prefixes,
            excluded_proj_set,
            skipped,
        )
    )
    all_segments.extend(parse_claude_dir(claude_dir, excluded_proj_set, skipped))
    all_segments.extend(parse_codex_dir(codex_dir, excluded_proj_set, skipped))
    all_segments.sort(key=lambda s: (s.source, s.project, s.session_id, s.segment_index))
    return all_segments, skipped


def print_counts(segments: list[Segment], skipped: Counter[str]) -> None:
    grouped: Counter[tuple[str, str, str]] = Counter(
        (s.source, s.session_id, s.project) for s in segments
    )
    print("source\tsession_id\tproject\teligible_segments")
    for (source, session_id, project), count in sorted(grouped.items()):
        print(f"{source}\t{session_id}\t{project}\t{count}")

    sessions = {(s.source, s.session_id) for s in segments}
    projects = {s.project for s in segments}
    print(f"\nTotal eligible segments: {len(segments)}")
    print(f"Distinct sessions: {len(sessions)}")
    print(f"Distinct projects: {len(projects)}")
    if skipped:
        print("Skipped counts:")
        for reason, count in sorted(skipped.items()):
            print(f"  {reason}: {count}")


def labels_csv_has_data_rows(labels_path: Path) -> bool:
    if not labels_path.exists():
        return False
    with labels_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    return any(bool(row) for row in rows[1:])


def write_outputs(
    out_dir: Path,
    sampled: list[Segment],
    seed: int,
    skipped: Counter[str],
) -> None:
    labels_path = out_dir / "labels.csv"
    if labels_csv_has_data_rows(labels_path):
        raise ValueError(f"{labels_path} already contains rows below the header; refusing to overwrite.")

    out_dir.mkdir(parents=True, exist_ok=True)
    sessions = {(s.source, s.session_id) for s in sampled}
    projects = {s.project for s in sampled}

    md_lines = [
        "# Phase 0 Sampled Segments",
        "",
        f"- Seed: `{seed}`",
        f"- Sample size: `{len(sampled)}`",
        f"- Distinct sessions: `{len(sessions)}`",
        f"- Distinct projects: `{len(projects)}`",
        "- Readability rule: user request and agent replies in full; tool output and each string value inside a tool call > 40 lines cut to first 20 and last 20 lines.",
        "",
        "## Skipped counts",
        "",
    ]
    if skipped:
        for reason, count in sorted(skipped.items()):
            md_lines.append(f"- `{reason}`: {count}")
    else:
        md_lines.append("- none")
    md_lines.append("")

    for idx, seg in enumerate(sampled, start=1):
        segment_id = f"S{idx:02d}"
        md_lines.append(f"## {segment_id}")
        md_lines.append("")
        md_lines.append(
            f"- Source: `{seg.source}` | Project: `{redact(seg.project)}` | "
            f"Session: `{seg.session_id}` | Segment index: `{seg.segment_index}`"
            + (f" | Started: `{redact(seg.started_at)}`" if seg.started_at else "")
        )
        md_lines.append("")
        for heading, text in seg.blocks:
            md_lines.append(f"### {heading}")
            md_lines.append("")
            md_lines.append(redact(text))
            md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    (out_dir / "segments.md").write_text("\n".join(md_lines), encoding="utf-8")

    with (out_dir / "labels.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(LABELS_COLUMNS)


def build_parser() -> argparse.ArgumentParser:
    home = Path.home()
    parser = argparse.ArgumentParser(description="Sample segments for Phase 0 hand labelling.")
    parser.add_argument(
        "--count",
        action="store_true",
        help="Print eligible segment counts per source, session ID, and project, without writing files.",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    parser.add_argument("--out-dir", type=Path, default=Path("data/phase0"))
    parser.add_argument(
        "--antigravity-dir",
        type=Path,
        default=home / ".gemini" / "antigravity" / "brain",
    )
    parser.add_argument(
        "--antigravity-ide-dir",
        type=Path,
        default=home / ".gemini" / "antigravity-ide" / "brain",
    )
    parser.add_argument(
        "--claude-dir",
        type=Path,
        default=home / ".claude" / "projects",
    )
    parser.add_argument(
        "--codex-dir",
        type=Path,
        default=home / ".codex" / "sessions",
    )
    parser.add_argument(
        "--projects-dir",
        type=Path,
        default=home / "Documents" / "Projects",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    segments, skipped = collect_segments(
        antigravity_dir=args.antigravity_dir,
        antigravity_ide_dir=args.antigravity_ide_dir,
        claude_dir=args.claude_dir,
        codex_dir=args.codex_dir,
        projects_dir=args.projects_dir,
    )

    if args.count:
        print_counts(segments, skipped)
        if len(segments) < args.sample_size:
            print(
                f"ERROR: found {len(segments)} eligible segments; need at least {args.sample_size}.",
                file=sys.stderr,
            )
            return 1
        sessions = {(s.source, s.session_id) for s in segments}
        projects = {s.project for s in segments}
        if len(sessions) < MIN_SESSIONS:
            print(
                f"ERROR: found {len(sessions)} distinct sessions; need at least {MIN_SESSIONS}.",
                file=sys.stderr,
            )
            return 1
        if len(projects) < MIN_PROJECTS:
            print(
                f"ERROR: found {len(projects)} distinct projects; need at least {MIN_PROJECTS}.",
                file=sys.stderr,
            )
            return 1
        return 0

    if len(segments) < args.sample_size:
        print(
            f"ERROR: found {len(segments)} eligible segments; need at least {args.sample_size}.",
            file=sys.stderr,
        )
        return 1

    pool_sessions = {(s.source, s.session_id) for s in segments}
    pool_projects = {s.project for s in segments}
    if len(pool_sessions) < MIN_SESSIONS:
        print(
            f"ERROR: found {len(pool_sessions)} distinct sessions; need at least {MIN_SESSIONS}.",
            file=sys.stderr,
        )
        return 1
    if len(pool_projects) < MIN_PROJECTS:
        print(
            f"ERROR: found {len(pool_projects)} distinct projects; need at least {MIN_PROJECTS}.",
            file=sys.stderr,
        )
        return 1

    rng = random.Random(args.seed)
    sampled = rng.sample(segments, args.sample_size)
    sampled_sessions = {(s.source, s.session_id) for s in sampled}
    sampled_projects = {s.project for s in sampled}
    if len(sampled_sessions) < MIN_SESSIONS or len(sampled_projects) < MIN_PROJECTS:
        print(
            f"ERROR: sample with seed {args.seed} covered {len(sampled_sessions)} sessions "
            f"and {len(sampled_projects)} projects; need at least {MIN_SESSIONS} sessions "
            f"and {MIN_PROJECTS} projects.",
            file=sys.stderr,
        )
        return 1

    labels_path = args.out_dir / "labels.csv"
    if labels_csv_has_data_rows(labels_path):
        print(
            f"ERROR: {labels_path} already contains rows below the header; nothing was written.",
            file=sys.stderr,
        )
        return 1

    write_outputs(args.out_dir, sampled, args.seed, skipped)
    print(f"Wrote {args.out_dir / 'segments.md'} and {args.out_dir / 'labels.csv'}")
    print(f"Sampled {len(sampled)} segments from {len(sampled_sessions)} sessions and {len(sampled_projects)} projects.")
    if skipped:
        print("Skipped counts:")
        for reason, count in sorted(skipped.items()):
            print(f"  {reason}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
