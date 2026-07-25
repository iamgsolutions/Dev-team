"""Task executor - the spine that ties everything together (S3+S4+S5+ADR-015).

execute_task() is the ONLY path through which a brain touches a project:
  1. route the task to a brain/model (budget-aware)
  2. build the 5-block instruction (4 mandatory + optional ROLE KNOWLEDGE; raises if malformed)
  3. create an isolated worktree for the task branch
  4. snapshot memory mtimes, invoke the brain
  5. verify the memory handoff (retry with explicit warning if violated)
  6. charge the budget (BudgetExceeded pauses the project upstream)
  7. commit worktree work; merge is the pipeline's job after gates/audit
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import budget, config, worktree
from .brains import BrainResult, get_invoker
from .brains.opencode import invoke_with_fallback
from .instruction import Instruction
from .memory import (ensure_memory_committed, memory_paths_for_instruction,
                     memory_update_spec, read_state, snapshot_memory,
                     state_sections, sync_memory_to_worktree, verify_handoff)
from .router import Route, route
from .state import Project


@dataclass
class TaskResult:
    status: str            # ok | error | timeout | deferred | handoff_violated | budget_paused
    brain: str
    model: str
    cost_usd: float
    output: str
    branch: str | None
    justification: str
    worktree: str | None = None   # path of the task worktree (for gates/audit)


def execute_task(
    project: Project,
    role: str,
    task: str,
    acceptance_criteria: list[str],
    critical: bool = False,
    forbidden: list[str] | None = None,
    gates: list[str] | None = None,
    author_brain: str | None = None,
    timeout_s: int = 1800,
    expected_output: str = "",
) -> TaskResult:
    if project.paused:
        return TaskResult("budget_paused", "", "", 0.0, "project is paused", None, "paused")

    from . import subscription

    rt: Route = route(
        role=role,
        critical=critical,
        budget_remaining_usd=budget.remaining(project),
        author_brain=author_brain,
        claude_available=subscription.available(config.BRAIN_CLAUDE),
        codex_available=subscription.available(config.BRAIN_CODEX),
        gemini_available=subscription.available(config.BRAIN_GEMINI),
    )
    if rt.brain == "defer":
        # Premium ration spent / cooling down -> task waits for the next batch
        # window (human's policy: better batched than degraded or drained).
        return TaskResult("deferred", "", "", 0.0,
                          "premium brains resting; task will retry on a later batch",
                          None, rt.justification)

    # THE TARGET REPO IS PINNED FIRST. The worktree must exist before the
    # instruction is built so the agent can be told, in ABSOLUTE paths, which
    # repo it is working on. (Post-mortem 2026-07-24: the prompt named no repo
    # at all - only "the dev-team system" - and a QA agent spent two attempts
    # auditing the ENGINE instead of the project it was sent to.)
    ensure_memory_committed(project.path)   # so the worktree inherits the memory
    wt_path, branch = worktree.create(project.path, f"{role}-{task[:30]}")
    sync_memory_to_worktree(project.path, wt_path)   # safety net if git couldn't

    # STATE.md headers are English for new projects and may be Spanish for
    # legacy adopted ones; state_sections() accepts both and survives the repo's
    # own docs being embedded in the summary.
    project_summary, current_state = state_sections(read_state(project.path))
    current_state = current_state[:600] or f"phase {project.state}"
    # The summary is what tells the agent WHAT the project is. Dropping it (the
    # old executor kept only 'Current state') left "dev-team" as the only proper
    # noun in the whole prompt.
    project_summary = project_summary[:500]

    is_engine = Path(project.path).resolve() == config.ENGINE_ROOT.resolve()
    target_block = (
        f"TARGET REPO: {project.name} — {wt_path}\n"
        f"That directory is the ONLY repository you may read or modify. Every relative "
        f"path in this task ('./docs/...', './README.md') resolves INSIDE it, and your "
        f"deliverables must be written there. If you find yourself in another directory, "
        f"you are in the wrong repo: stop and go back to {wt_path}.\n"
    )
    if not is_engine:
        target_block += (
            f"The devteam engine ({config.ENGINE_ROOT}) is the orchestrator that sent you "
            f"this task, NOT your subject: never read it as if it were the project, never "
            f"modify it, never run its CLI.\n"
        )
    forbidden_list = list(forbidden or ["the system configuration", "other projects",
                                        "credentials and secrets"])
    if not is_engine:
        forbidden_list.append(f"anything outside {wt_path}, in particular the devteam "
                              f"engine at {config.ENGINE_ROOT}")

    read_first = memory_paths_for_instruction(wt_path, absolute=True)
    if (wt_path / "BRIEF.md").exists():
        read_first.append(str(wt_path / "BRIEF.md"))   # adopted repos have no BRIEF

    instr = Instruction(
        role=role,
        read_first=read_first,
        current_state=(f"You are working on the repo {wt_path} (project {project.name}).\n"
                       + (f"What this project is: {project_summary}\n" if project_summary else "")
                       + current_state),
        task=target_block + "\n" + task,
        acceptance_criteria=acceptance_criteria,
        expected_output=expected_output,
        model_info=f"{rt.brain} / {rt.model or 'default'} ({rt.justification})",
        budget_note=(f"${budget.remaining(project):.2f} remaining of "
                     f"${project.budget_cap_usd:.2f}; do not exceed it"),
        forbidden=forbidden_list,
        gates=gates or ["the code must run without errors"],
        memory_updates=memory_update_spec(wt_path),
    )
    # pre-installed role knowledge (skill pack) - senior craft for every agent,
    # tailored to the project type (web/api/mobile)
    from .skillpack import load_for_role
    instr.skills_pack = load_for_role(role, getattr(project, "project_type", None))
    prompt = instr.build()  # raises MalformedInstruction if blocks missing

    try:
        # snapshot the WORKTREE memory BEFORE invoking - the agent works in the
        # worktree, not the main checkout. (audit fix: was snapshotted after
        # _invoke, forcing a redundant retry on every successful task.)
        wt_before = snapshot_memory(wt_path)
        result = _invoke(rt, prompt, wt_path, timeout_s)
        if rt.brain in subscription.GUARDED_BRAINS:
            subscription.record_call(rt.brain)
            if result.status == "rate_limited":
                # Rest the brain and defer - the daemon retries in a later batch.
                subscription.report_rate_limit(rt.brain)
                return TaskResult("deferred", rt.brain, result.model, 0.0,
                                  "provider reported a usage limit; brain resting, task deferred",
                                  branch, rt.justification)
            if result.status in ("error", "timeout"):
                # Hard failure on a premium brain -> brief rest so the self-heal
                # cascade advances to the NEXT premium brain, not this same one.
                subscription.report_error(rt.brain)

        # memory handoff enforcement (one retry with explicit warning)
        handoff_ok = verify_handoff(wt_path, wt_before)
        if result.status == "ok" and not handoff_ok:
            warn = (prompt + "\n\nWARNING: in your previous run you did NOT update the memory "
                    "files (.project-memory/STATE.md and NOTES.md). Do it NOW: record what "
                    "you did, decisions and pending items. Without this the task is INCOMPLETE.")
            retry = _invoke(rt, warn, wt_path, timeout_s // 2)
            result.cost_usd += retry.cost_usd
            handoff_ok = verify_handoff(wt_path, wt_before)
            if not handoff_ok:
                result = BrainResult("handoff_violated", result.output, result.cost_usd,
                                     result.model, result.duration_s)

        try:
            chg = budget.charge(project, result.cost_usd,
                                note=f"{role}: {task[:60]} [{result.model}]")
            if chg.alert_80:
                from .discord_bridge import blocker
                blocker(project.discord_channel,
                        f"Project {project.name}: budget at "
                        f"{chg.ratio*100:.0f}% (${chg.spent_usd:.2f}/${chg.cap_usd:.2f}).")
        except budget.BudgetExceeded as e:
            project.pause(str(e))
            from .discord_bridge import blocker
            blocker(project.discord_channel,
                    f"Project {project.name} PAUSED due to budget: {e}")
            return TaskResult("budget_paused", rt.brain, result.model, 0.0,
                              result.output, branch, rt.justification)

        if result.status == "ok":
            worktree.commit_all(wt_path, f"feat({role}): {worktree.slugify(task)[:40]}",
                                model=result.model, role=role)

        # model accountability: every outcome feeds the scorecard (S14)
        from . import reflective
        reflective.record(result.model, rt.brain, result.status, note=f"{role}: {task[:50]}")

        from . import eventlog
        eventlog.record("task", project.name, role=role, brain=rt.brain,
                        model=result.model, status=result.status,
                        cost=round(result.cost_usd, 4))

        return TaskResult(result.status, rt.brain, result.model, result.cost_usd,
                          result.output, branch, rt.justification, str(wt_path))
    finally:
        # worktree stays for inspection/merge; pipeline removes it after merge
        pass


def _invoke(rt: Route, prompt: str, cwd, timeout_s: int) -> BrainResult:
    if rt.brain == config.BRAIN_OPENCODE:
        return invoke_with_fallback(prompt, cwd, timeout_s, rt.model)
    return get_invoker(rt.brain)(prompt, cwd, timeout_s, rt.model)
