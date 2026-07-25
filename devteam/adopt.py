"""Adopt an EXISTING project into the devteam system (brownfield onboarding).

Unlike intake (greenfield: brief -> empty repo), adopt takes a repo that
already has code/roadmap and wires the system around it WITHOUT touching
existing work:
- .project-memory/ created with STATE.md seeded from the repo's own docs
  (README/ROADMAP) so agents orient from what already exists
- AGENTS.md / docs/STANDARDS.md written ONLY if absent
- registered in the engine registry; initial state defaults to "qa"
  (director's rule for adopted projects: AUDIT FIRST, then bounce work
  back to backend/frontend as QA finds gaps)
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import config
from .intake import AGENTS_MD
from .standards import write_standards
from .state import Project, registry_add

ROADMAP_NAMES = ("ROADMAP.md", "roadmap.md", "docs/ROADMAP.md", "docs/roadmap.md",
                 "README.md", "readme.md")


def _seed_summary(path: Path, max_chars: int = 1500) -> str:
    """First meaningful chunk of the project's own docs, for STATE.md."""
    for name in ROADMAP_NAMES:
        f = path / name
        if f.exists():
            text = f.read_text(encoding="utf-8", errors="ignore").strip()
            return f"(de {name})\n" + text[:max_chars]
    return "(the repo has no readable README/ROADMAP - the director must ask for context)"


def adopt_project(
    path: Path,
    name: str | None = None,
    cap: float | None = None,
    discord_channel: str = "",
    initial_state: str = "qa",
) -> Project:
    path = Path(path)
    if not (path / ".git").exists():
        raise ValueError(f"{path} is not a git repository (clone it first)")
    name = name or path.name.lower()

    mem = path / config.PROJECT_MEMORY_DIR
    if (mem / "project.json").exists():
        raise FileExistsError(f"project already adopted: {mem}")

    mem.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    (mem / "STATE.md").write_text(
        f"# STATE — {name} (ADOPTED project)\n\n"
        f"Adopted by the system: {ts}\n\n"
        f"## Project summary (from its own documentation)\n{_seed_summary(path)}\n\n"
        f"## Current state\nExisting project just adopted. FIRST MISSION: full QA\n"
        f"audit (what really works, what's half-done, what's missing vs roadmap).\n\n"
        f"## Done\n(inherited from the repo - see git log)\n\n"
        f"## Pending\nInitial audit → real backlog → complete the roadmap.\n",
        encoding="utf-8",
    )
    (mem / "NOTES.md").write_text(
        f"# NOTES — {name}\n\n"
        "Notices and decisions from one agent to the next. The most recent writes ON TOP.\n\n"
        f"## {ts} — system\nEXISTING project adopted. Respect the repo's code and prior\n"
        "decisions; if the repo roadmap and STANDARDS.md contradict each other,\n"
        "note it here and let the director decide.\n",
        encoding="utf-8",
    )

    # runtime state must not travel in shared repos (local paths, cursors)
    gi = path / ".gitignore"
    marker = ".project-memory/project.json"
    if not gi.exists() or marker not in gi.read_text(encoding="utf-8", errors="ignore"):
        with gi.open("a", encoding="utf-8") as f:
            f.write(f"\n# devteam runtime state (local)\n{marker}\n")

    if not (path / "AGENTS.md").exists():
        (path / "AGENTS.md").write_text(AGENTS_MD, encoding="utf-8")
    if not (path / "docs" / "STANDARDS.md").exists():
        write_standards(path)

    from .intake import detect_project_type
    project = Project(
        name=name, path=path,
        budget_cap_usd=cap if cap is not None else config.DEFAULT_BUDGET_CAP_USD,
        discord_channel=discord_channel,
        project_type=detect_project_type(_seed_summary(path)),
    )
    project.state = initial_state if initial_state in config.STATES else "qa"
    project.history.append({"event": "adopted", "note": f"estado inicial {project.state}"})
    project.save()
    registry_add(project)

    # Commit the onboarding files. A git worktree only materializes COMMITTED
    # files: while these stayed untracked, every task landed in a worktree with
    # no memory, no AGENTS.md and no STANDARDS.md - the agent had nothing to
    # orient itself with (Caralyze QA, 2026-07-24). Only these paths are
    # committed: the humans' work in progress is left exactly as it was.
    from . import worktree
    try:
        worktree.commit_paths(
            path,
            [f"{config.PROJECT_MEMORY_DIR}/STATE.md",
             f"{config.PROJECT_MEMORY_DIR}/NOTES.md",
             ".gitignore", "AGENTS.md", "docs/STANDARDS.md"],
            "chore(devteam): onboard project (memory, agent rules, standards)",
        )
    except worktree.GitError:
        pass   # adoption still succeeded; executor re-tries before each task

    return project
