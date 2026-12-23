"""Offline replay of three edits. No model, user files or network required."""
from jarvis_hold_origin import changes_rule, confirmation, fold_own_view


def preview_rule(item, **edit):
    """Simulate the trace-enabled fold for edits to a confirmed rule."""
    allowed = {"text", "about", "when", "weight"}
    if not edit.keys() <= allowed:
        raise ValueError("Unsupported edit in this example")
    result = {**item, **edit}
    if changes_rule(item, edit):
        result["sir_confirmation"] = "pending"
    return result


def replay():
    rule = dict(kind="rule", text="Show a counter", about=["training"],
                when="practice", weight=1, sir_confirmation="confirmed",
                events=[dict(ev="add", sir_confirmation="confirmed",
                             refs=["turn:1", "sir_quote:Show a counter in training."])])
    promoted = preview_rule(rule, weight=2)
    expanded = preview_rule(promoted, about=["training", "review"])

    # This proposal has its own history, independent of the user rule.
    view = dict(kind="stance", state="held", own_view=True,
                text="Keep the review page quiet.")
    edit = {"text": "Use the counter on both pages."}
    fold_own_view(view, {"ev": "revise"}, edit)
    view.update(edit)
    return {
        "Priority changed": promoted["sir_confirmation"],
        "Scope expanded": expanded["sir_confirmation"],
        "Current confirmation references": len(confirmation(expanded)[1]),
        "Rewritten stance retains old ownership": view.get("own_view") is True,
    }


if __name__ == "__main__":
    for label, value in replay().items():
        print(f"{label}: {value}")
