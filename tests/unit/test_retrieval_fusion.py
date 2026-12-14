"""Reciprocal rank fusion (task 162): pure Python, no database."""
import pytest

from app.modules.retrieval.service import RRF_K, fuse, keyword_query


def test_one_list_scores_by_rank():
    scores = fuse([["a", "b", "c"]])
    assert scores["a"] == pytest.approx(1 / (RRF_K + 1))
    assert scores["a"] > scores["b"] > scores["c"]


def test_a_chunk_found_by_both_lists_beats_one_found_by_a_single_list():
    keyword, vector = ["a", "b"], ["c", "a"]
    scores = fuse([keyword, vector])
    assert scores["a"] == pytest.approx(1 / (RRF_K + 1) + 1 / (RRF_K + 2))
    assert max(scores, key=scores.get) == "a"  # it is in both lists


def test_empty_lists_give_nothing():
    assert fuse([]) == {}
    assert fuse([[], []]) == {}


def test_same_input_same_output():
    lists = [["x", "y", "z"], ["z", "y", "x"]]
    assert fuse(lists) == fuse(lists)


def test_keyword_query_keeps_content_words_joined_with_or():
    assert keyword_query("How do I clean the condenser coil?") == "clean | condenser | coil"
    assert keyword_query("coil coil COIL") == "coil"


def test_keyword_query_cannot_be_read_as_query_syntax():
    assert keyword_query("x' | !(drop) & table:*") == "drop | table"
    assert keyword_query("the of a") == ""
    assert keyword_query("") == ""
