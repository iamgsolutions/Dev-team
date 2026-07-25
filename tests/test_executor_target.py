"""The agent must be aimed at the PROJECT, never at the engine that dispatched it.

Regression cover for the 2026-07-24 post-mortem: a QA agent sent to an adopted
project audited the devteam ENGINE instead. Three independent causes, one test
file: the prompt named no repo, the worktree carried no memory (so the handoff
could never be verified), and opencode was never told which directory to run in.
"""
import subprocess

from devteam import config, executor, memory, roles
from devteam.adopt import adopt_project
from devteam.brains import BrainResult, opencode
from devteam.router import Route


def make_adopted_repo(tmp_path, name="legacyapp"):
    """An EXISTING repo (no PRD, no api-contract) adopted by the team."""
    repo = tmp_path / name
    repo.mkdir()
    (repo / "README.md").write_text(
        "# legacyapp\nAn existing analytics tool with its own history.\n", encoding="utf-8")
    (repo / "app.py").write_text("print('legacy')\n", encoding="utf-8")
    for args in (["init"], ["config", "user.email", "devteam@test"],
                 ["config", "user.name", "devteam"], ["add", "-A"], ["commit", "-m", "legacy"]):
        subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return adopt_project(repo)


def run_task(monkeypatch, project, role="qa", task="audit the project", agent=None):
    """Execute a task with the brain faked out (no tokens spent)."""
    calls = []

    def fake_invoke(rt, prompt, cwd, timeout_s):
        calls.append((prompt, cwd))
        if agent:
            agent(cwd)
        return BrainResult("ok", "done", 0.0, "opencode/test-free", 1.0)

    monkeypatch.setattr(executor, "route",
                        lambda **kw: Route(config.BRAIN_OPENCODE, "opencode/test-free", "test"))
    monkeypatch.setattr(executor, "_invoke", fake_invoke)
    result = executor.execute_task(project=project, role=role, task=task,
                                   acceptance_criteria=["the report exists"])
    return result, calls


# --- cause 1: the prompt named no repo --------------------------------------

def test_prompt_pins_the_target_repo_by_absolute_path(isolated_dirs, tmp_path, monkeypatch):
    project = make_adopted_repo(tmp_path)
    result, calls = run_task(monkeypatch, project)
    prompt, cwd = calls[0]

    assert result.worktree and str(cwd) == result.worktree
    assert f"TARGET REPO: {project.name}" in prompt
    assert result.worktree in prompt                    # where the work happens
    # the ORIENTATION files are absolute paths INSIDE the worktree, not "./..."
    for path in memory.memory_paths_for_instruction(cwd, absolute=True):
        assert path in prompt
    # the engine appears ONLY as off-limits, never as the subject
    assert str(config.ENGINE_ROOT) in prompt
    assert "NOT your subject" in prompt


def test_adopted_project_is_not_told_to_read_a_brief_that_does_not_exist(
        isolated_dirs, tmp_path, monkeypatch):
    project = make_adopted_repo(tmp_path)
    _, calls = run_task(monkeypatch, project)
    assert "BRIEF.md" not in calls[0][0]


def test_prompt_carries_what_the_project_actually_is(isolated_dirs, tmp_path, monkeypatch):
    """The old executor kept only '## Current state' and dropped the summary,
    leaving the agent with no idea which product it was working on."""
    project = make_adopted_repo(tmp_path)
    _, calls = run_task(monkeypatch, project)
    assert "An existing analytics tool" in calls[0][0]   # seeded from its README


# --- cause 2: the worktree had no memory (-> handoff_violated) ---------------

def test_worktree_carries_the_project_memory(isolated_dirs, tmp_path, monkeypatch):
    project = make_adopted_repo(tmp_path)
    seen = {}

    def agent(cwd):
        mem = cwd / config.PROJECT_MEMORY_DIR
        seen["state"] = (mem / "STATE.md").read_text(encoding="utf-8")
        seen["notes"] = (mem / "NOTES.md").read_text(encoding="utf-8")
        (mem / "NOTES.md").write_text(seen["notes"] + "\n## audited\n", encoding="utf-8")

    result, _ = run_task(monkeypatch, project, agent=agent)

    assert "ADOPTED" in seen["state"]          # the real memory, not an empty file
    assert result.status == "ok"               # handoff verifiable -> no handoff_violated


def test_memory_is_committed_so_worktrees_inherit_it(isolated_dirs, tmp_path):
    project = make_adopted_repo(tmp_path)
    tracked = subprocess.run(
        ["git", "-C", str(project.path), "ls-files", config.PROJECT_MEMORY_DIR],
        capture_output=True, text=True).stdout
    assert "STATE.md" in tracked and "NOTES.md" in tracked
    # ...and the humans' own files are untouched by the onboarding commit
    assert (project.path / "app.py").read_text(encoding="utf-8") == "print('legacy')\n"


def test_memory_sync_is_a_safety_net_and_never_overwrites(isolated_dirs, tmp_path):
    src, dst = tmp_path / "src", tmp_path / "wt"
    memory.init_memory(src, "proj", "a brief")
    memory.memory_dir(dst).mkdir(parents=True)
    (memory.memory_dir(dst) / "NOTES.md").write_text("worktree wins", encoding="utf-8")

    copied = memory.sync_memory_to_worktree(src, dst)

    assert copied == ["STATE.md"]
    assert (memory.memory_dir(dst) / "NOTES.md").read_text(encoding="utf-8") == "worktree wins"
    assert memory.sync_memory_to_worktree(src, dst) == []   # idempotent


# --- cause 3: opencode resolved its own directory ---------------------------

def test_opencode_is_told_which_directory_to_run_in(monkeypatch, tmp_path):
    captured = {}

    def fake_run_cli(args, cwd, timeout_s, input_text=None):
        captured["args"] = args
        return 0, "done", "", 0.1

    monkeypatch.setattr(opencode, "run_cli", fake_run_cli)
    opencode.invoke("do it", tmp_path)

    args = captured["args"]
    assert "--dir" in args
    assert args[args.index("--dir") + 1] == str(tmp_path)


# --- the QA phase must be runnable on a repo that was not built by the team --

def test_qa_task_on_adopted_repo_drops_contract_and_prd(isolated_dirs, tmp_path):
    project = make_adopted_repo(tmp_path)
    spec = roles.qa_task(project)

    # it never sends the agent to files an adopted repo does not have: the only
    # mention of them is the explicit "they do not exist, do not ask for them"
    assert "./docs/api-contract.md" not in spec.task
    assert "NO PRD and NO docs/api-contract.md" in spec.task
    assert not any("api-contract" in c for c in spec.acceptance_criteria)
    assert "README" in spec.task and "ROADMAP" in spec.task
    assert spec.expected_files == ["docs/qa-report.md"]
    assert any("temp dir" in f for f in spec.forbidden)


def test_qa_task_on_team_built_project_keeps_the_contract_protocol(isolated_dirs, tmp_path):
    project = make_adopted_repo(tmp_path, name="greenfieldish")
    (project.path / "docs").mkdir(exist_ok=True)
    (project.path / "docs" / "api-contract.md").write_text("# contract\n", encoding="utf-8")

    spec = roles.qa_task(project)

    assert "./docs/api-contract.md" in spec.task
