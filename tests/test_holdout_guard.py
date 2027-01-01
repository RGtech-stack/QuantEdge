from quantedge.holdout.guard import holdout_refusals


def frozen() -> dict:
    return {
        "config_sha256": "config",
        "preregistration_sha256": "prereg",
        "code_commit": "a" * 40,
    }


def valid_kwargs() -> dict:
    return {
        "frozen": frozen(),
        "experiment_config_sha256": "config",
        "preregistration_sha256": "prereg",
        "head_commit": "a" * 40,
        "head_detached": True,
        "tag_commit": "a" * 40,
        "worktree_clean": True,
        "already_recorded": False,
    }


def test_valid_freeze_has_no_refusals():
    assert holdout_refusals(**valid_kwargs()) == []


def test_each_holdout_refusal_reason():
    cases = [
        ("experiment_config_sha256", "wrong", "experiment config differs"),
        ("preregistration_sha256", "wrong", "pre-registration differs"),
        ("head_detached", False, "HEAD is not"),
        ("tag_commit", "b" * 40, "freeze tag"),
        ("worktree_clean", False, "working tree"),
        ("already_recorded", True, "holdout has already"),
    ]
    for key, value, reason in cases:
        kwargs = valid_kwargs()
        kwargs[key] = value
        refusals = holdout_refusals(**kwargs)
        assert any(reason in refusal for refusal in refusals)
