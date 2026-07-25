"""Project memory files + handoff verification (S4c, enforces ADR-015).

STATE.md / NOTES.md live in <project>/.project-memory/ and are the relay baton
between stateless agents. verify_handoff() checks that an invocation actually
updated them - if not, the task is NOT complete (hard rule).
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from . import config

STATE_MD = "STATE.md"
NOTES_MD = "NOTES.md"


def memory_dir(project_path: Path) -> Path:
    return project_path / config.PROJECT_MEMORY_DIR


def init_memory(project_path: Path, project_name: str, brief_summary: str) -> None:
    d = memory_dir(project_path)
    d.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (d / STATE_MD).write_text(
        f"# STATE — {project_name}\n\n"
        f"Created: {ts}\n\n"
        f"## Project summary\n{brief_summary}\n\n"
        f"## Current state\nProject just created. Nothing built yet.\n\n"
        f"## Done\n(nothing)\n\n## Pending\nThe whole pipeline.\n",
        encoding="utf-8",
    )
    (d / NOTES_MD).write_text(
        f"# NOTES — {project_name}\n\n"
        "Warnings and decisions from one agent to the next. The most recent agent writes AT THE TOP.\n\n"
        f"## {ts} — system\nProject initialized.\n",
        encoding="utf-8",
    )


def _sig(f: Path) -> tuple[float, int, str]:
    """(mtime, size, sha1) signature of a memory file; (0, -1, '') if missing."""
    if not f.exists():
        return (0.0, -1, "")
    data = f.read_bytes()
    return (f.stat().st_mtime, len(data), hashlib.sha1(data).hexdigest())


def snapshot_memory(project_path: Path) -> dict[str, tuple[float, int, str]]:
    """Signature of memory files BEFORE an invocation (mtime + size + content hash)."""
    d = memory_dir(project_path)
    return {name: _sig(d / name) for name in (STATE_MD, NOTES_MD)}


def verify_handoff(project_path: Path, before: dict[str, tuple[float, int, str]]) -> bool:
    """True if an agent made a REAL change to memory: a content hash or size
    differs. A bare mtime touch (re-saving identical content) does NOT count -
    the handoff must record actual work, not just touch the file."""
    after = snapshot_memory(project_path)
    for name, sig in after.items():
        b = before.get(name, (0.0, -1, ""))
        if sig[1] != b[1] or sig[2] != b[2]:   # size or content hash changed
            return True
    return False


def read_state(project_path: Path) -> str:
    f = memory_dir(project_path) / STATE_MD
    return f.read_text(encoding="utf-8") if f.exists() else ""


def state_sections(state_md: str) -> tuple[str, str]:
    """(project summary, current state) parsed out of STATE.md.

    Header matching is line-anchored and takes the LAST match on purpose: an
    ADOPTED project's STATE.md embeds the repo's own README/ROADMAP under
    '## Project summary', and those docs carry their own '##' headers. Matching
    the first one anywhere in the text made the orientation come out EMPTY -
    the agent started the QA phase not knowing what it was working on nor that
    its mission was an audit (verified on Caralyze's Spanish ROADMAP, whose
    '## Estado actual' hijacked the match, 2026-07-24).
    """
    def last(*names: str):
        pat = re.compile(r"^##[ \t]*(?:" + "|".join(names) + r")\b[^\n]*$",
                         re.MULTILINE | re.IGNORECASE)
        found = list(pat.finditer(state_md))
        return found[-1] if found else None

    m_state = last("Current state", "Estado actual")
    m_summary = last("Project summary", "Resumen del proyecto")

    current = ""
    if m_state:
        rest = state_md[m_state.end():]
        nxt = re.search(r"^##[ \t]", rest, re.MULTILINE)
        current = (rest[:nxt.start()] if nxt else rest).strip()

    summary = ""
    if m_summary:
        end = (m_state.start() if m_state and m_state.start() > m_summary.end()
               else len(state_md))
        summary = state_md[m_summary.end():end].strip()
    return summary, current


def read_notes(project_path: Path) -> str:
    f = memory_dir(project_path) / NOTES_MD
    return f.read_text(encoding="utf-8") if f.exists() else ""


def memory_paths_for_instruction(project_path: Path, absolute: bool = False) -> list[str]:
    """Paths an agent must read first (ORIENTATION block).

    absolute=True anchors them to the given directory (the task worktree). A
    relative "./..." is only as good as the cwd the CLI decided to use, and at
    least one CLI (opencode) picks its own - the agent then "read" the memory of
    whatever repo it landed in. Absolute paths make the target unambiguous.
    """
    if absolute:
        d = memory_dir(Path(project_path))
        return [str(d / STATE_MD), str(d / NOTES_MD)]
    base = f"./{config.PROJECT_MEMORY_DIR}"
    return [f"{base}/{STATE_MD}", f"{base}/{NOTES_MD}"]


def ensure_memory_committed(project_path: Path) -> bool:
    """Commit STATE.md/NOTES.md in the project repo if git does not have them.

    A git worktree only materializes COMMITTED files. adopt.py writes the memory
    but never committed it, so every task on an ADOPTED project landed in a
    worktree with NO .project-memory/ at all: no orientation for the agent, and
    verify_handoff() could never pass (-> handoff_violated on every attempt,
    Caralyze 2026-07-24). Committing them once makes every future worktree carry
    the memory, and the phase merge carries the agent's updates back to main.

    Touches ONLY those two files - never the humans' work in progress.
    """
    from . import worktree

    p = Path(project_path)
    if not (p / ".git").exists() or not (memory_dir(p) / STATE_MD).exists():
        return False
    rel = [f"{config.PROJECT_MEMORY_DIR}/{name}" for name in (STATE_MD, NOTES_MD)]
    try:
        return worktree.commit_paths(
            p, rel, "chore(devteam): track project memory so task worktrees inherit it")
    except worktree.GitError:
        return False   # best effort: sync_memory_to_worktree() is the safety net


def sync_memory_to_worktree(project_path: Path, worktree_path: Path) -> list[str]:
    """Copy missing memory files into a task worktree. Returns what was copied.

    Safety net for repos where ensure_memory_committed() could not run (no
    commit possible, memory ignored by the project's own .gitignore...). Never
    overwrites: if the worktree already has the file, git's copy wins.
    """
    src, dst = memory_dir(Path(project_path)), memory_dir(Path(worktree_path))
    copied: list[str] = []
    for name in (STATE_MD, NOTES_MD):
        s, d = src / name, dst / name
        if d.exists() or not s.exists():
            continue
        dst.mkdir(parents=True, exist_ok=True)
        d.write_bytes(s.read_bytes())
        copied.append(name)
    return copied


def memory_update_spec(worktree_path: Path | None = None) -> list[str]:
    """Standard CLOSE-OUT block contents for any task.

    With worktree_path the files are named in absolute form, so the agent cannot
    write the handoff into some other repo's memory (which is exactly what
    verify_handoff() would then fail to see).
    """
    base = (str(memory_dir(Path(worktree_path))) if worktree_path
            else f"./{config.PROJECT_MEMORY_DIR}")
    return [
        f"{base}/{STATE_MD}: update 'Done'/'Pending' with your work",
        f"{base}/{NOTES_MD}: add decisions, doubts and warnings for the next agent at the top",
    ]
