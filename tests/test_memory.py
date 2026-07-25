"""Memory handoff verification - a REAL content change is required, not a touch."""
import os
import time

from devteam import memory


def _init(tmp_path):
    memory.init_memory(tmp_path, "proj", "a brief")
    return tmp_path


def test_real_change_passes_handoff(tmp_path):
    _init(tmp_path)
    before = memory.snapshot_memory(tmp_path)
    state = memory.memory_dir(tmp_path) / memory.STATE_MD
    state.write_text(state.read_text(encoding="utf-8") + "\n## Done\nbuilt X\n",
                     encoding="utf-8")
    assert memory.verify_handoff(tmp_path, before) is True


def test_noop_touch_does_not_pass_handoff(tmp_path):
    _init(tmp_path)
    before = memory.snapshot_memory(tmp_path)
    # re-save IDENTICAL content and bump mtime into the future: the old
    # mtime-only check would PASS; the content check must REJECT it.
    future = time.time() + 60
    for name in (memory.STATE_MD, memory.NOTES_MD):
        f = memory.memory_dir(tmp_path) / name
        f.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        os.utime(f, (future, future))
    assert memory.verify_handoff(tmp_path, before) is False


def test_unchanged_does_not_pass_handoff(tmp_path):
    _init(tmp_path)
    before = memory.snapshot_memory(tmp_path)
    assert memory.verify_handoff(tmp_path, before) is False


# --- STATE.md section parsing (feeds the agent's ORIENTATION block) ----------

ADOPTED_STATE = """# STATE — caralyze (ADOPTED project)

## Project summary (from its own documentation)
(de ROADMAP.md)
# Caralyze — Roadmap de Desarrollo

## Estado actual
Scraper en produccion, dashboard a medias.

## Current state
Existing project just adopted. FIRST MISSION: full QA audit.

## Done
(inherited from the repo)
"""


def test_sections_survive_the_repo_docs_embedded_in_the_summary():
    """The repo's own ROADMAP travels inside '## Project summary' and brings its
    own headers - including a Spanish '## Estado actual'. The real sections must
    still be found, or the agent starts with an EMPTY orientation."""
    summary, current = memory.state_sections(ADOPTED_STATE)
    assert current == "Existing project just adopted. FIRST MISSION: full QA audit."
    assert "Caralyze — Roadmap" in summary          # the project's identity survives
    assert "FIRST MISSION" not in summary           # ...without swallowing the next section


def test_sections_of_a_freshly_created_project():
    state = ("# STATE — proj\n\n## Project summary\na note app\n\n"
             "## Current state\nProject just created. Nothing built yet.\n\n## Done\n(nothing)\n")
    summary, current = memory.state_sections(state)
    assert summary == "a note app"
    assert current == "Project just created. Nothing built yet."


def test_sections_of_an_empty_state_file():
    assert memory.state_sections("") == ("", "")
