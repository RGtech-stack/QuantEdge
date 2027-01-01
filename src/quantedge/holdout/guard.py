from __future__ import annotations


def holdout_refusals(
    *,
    frozen: dict,
    experiment_config_sha256: str,
    preregistration_sha256: str,
    head_commit: str,
    head_detached: bool,
    tag_commit: str | None,
    worktree_clean: bool,
    already_recorded: bool,
) -> list[str]:
    reasons: list[str] = []
    if frozen["config_sha256"] != experiment_config_sha256:
        reasons.append("experiment config differs from the frozen hash")
    if frozen["preregistration_sha256"] != preregistration_sha256:
        reasons.append("pre-registration differs from the frozen hash")
    if not head_detached or head_commit != frozen["code_commit"]:
        reasons.append("HEAD is not the frozen commit in detached state")
    if tag_commit != frozen["code_commit"]:
        reasons.append("freeze tag is missing or points to another commit")
    if not worktree_clean:
        reasons.append("working tree has uncommitted changes")
    if already_recorded:
        reasons.append("holdout has already been evaluated for this experiment")
    return reasons
