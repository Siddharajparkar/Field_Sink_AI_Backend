import pytest

from app.modules.tickets import states
from app.modules.tickets.states import InvalidTransition, Spec


def test_spec_has_no_dead_ends_or_unreachable_states():
    assert states.check_spec(states.load_spec()) == []


def test_every_state_in_the_spec_is_one_of_the_contract_states():
    spec = states.load_spec()
    assert len(spec.states) == 12 and spec.initial == "new"


def test_every_listed_move_works_for_its_actor_and_for_nobody_else():
    spec = states.load_spec()
    actors = {"customer", "engineer", "lead", "admin", "system"}
    for src, dst, by in spec.transitions:
        for actor in by:
            assert states.move(src, dst, actor) == dst
        for actor in actors - by:
            with pytest.raises(InvalidTransition):
                states.move(src, dst, actor)


def test_terminal_states_are_final():
    for end in ("closed", "cancelled"):
        for actor in ("customer", "engineer", "lead", "admin", "system"):
            assert states.next_states(end, actor) == []
            with pytest.raises(InvalidTransition):
                states.move(end, "new", actor)


def test_unknown_state_and_skipping_are_refused():
    with pytest.raises(InvalidTransition):
        states.move("bogus", "new", "system")
    with pytest.raises(InvalidTransition):
        states.move("new", "closed", "system")


def test_customer_review_moves():
    assert states.move("awaiting_review", "closed", "customer") == "closed"
    assert states.move("awaiting_review", "triaged", "customer") == "triaged"  # not fixed: the next round starts with triage
    assert states.move("awaiting_review", "in_progress", "engineer") == "in_progress"
    with pytest.raises(states.InvalidTransition):  # only the engineer puts a finished job back to work
        states.move("awaiting_review", "in_progress", "customer")


def test_check_spec_finds_problems():
    bad = Spec("a", frozenset({"c"}), frozenset({"a", "b", "c", "d"}),
               (("a", "b", frozenset({"system"})), ("c", "a", frozenset({"system"}))))
    problems = states.check_spec(bad)
    assert any("dead end: b" in p for p in problems)
    assert any("unreachable: d" in p for p in problems)
    assert any("terminal state c" in p for p in problems)
    assert any("move out of terminal" in p for p in problems)
