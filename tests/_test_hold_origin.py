"""Synthetic records only. Exercise the public helpers without a model."""
import pytest

from jarvis_hold_origin import confirmation, current_refs, fold_own_view
from replay_scope import preview_rule, replay


def test_replay():
    assert list(replay().values()) == ["confirmed", "pending", 0, False]


@pytest.mark.parametrize("edit, expected", [
    ({"text": "Count"}, "confirmed"),
    ({"weight": 2}, "confirmed"),
    ({"text": "Reset"}, "pending"),
    ({"about": ["review"]}, "pending"),
    ({"when": "evening"}, "pending"),
])
def test_confirmation_scope(edit, expected):
    rule = dict(kind="rule", text="Count", about=["training"],
                when="morning", sir_confirmation="confirmed")
    assert preview_rule(rule, **edit)["sir_confirmation"] == expected
    assert rule["sir_confirmation"] == "confirmed"


def test_demo_has_no_grant_operation():
    with pytest.raises(ValueError):
        preview_rule({}, sir_confirmation="confirmed")


def test_incomplete_new_confirmation_does_not_inherit_old_quote():
    item = dict(sir_confirmation="confirmed", events=[
        dict(sir_confirmation="confirmed", refs=["turn:1", "sir_quote:Do it"]),
    ])
    assert confirmation(item)[1] == ("turn:1", "sir_quote:Do it")
    item["events"].append(dict(ev="revise", set={"sir_confirmation": "confirmed"},
                               refs=["turn:2"]))
    assert confirmation(item)[1] == ()


def test_replaced_references_cut_off_earlier_notes():
    item = dict(refs=["turn:2"], events=[
        dict(ev="note", refs=["turn:1"]),
        dict(ev="revise", set={"refs": ["turn:2"]}),
        dict(ev="note", refs=["turn:3"]),
    ])
    assert list(current_refs(item)) == ["turn:2", "turn:3"]
    item["sir_confirmation"] = "rejected"
    assert list(current_refs(item)) == []


@pytest.mark.parametrize("clock, expected", [("7", True), ("8", False)])
def test_renewing_a_changed_stance_requires_consistent_clocks(clock, expected):
    view = dict(kind="stance", state="held", own_view=True, text="old")
    event = dict(ev="revise", writer="main_brain", step_mouth="main",
                 step_source="explicit", step_id="7", tick_id=clock, ts=10)
    fold_own_view(view, event, {"text": "new", "own_view": True, "refs": ["turn:2"]})
    assert (view.get("own_view") is True) == expected
