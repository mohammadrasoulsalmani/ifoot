"""Unit tests for scoring engine."""

import pytest

from app.services.scoring import (
    calculate_points,
    score_prediction,
    POINTS_EXACT,
    POINTS_WINNER,
    POINTS_GOAL_DIFF,
    POINTS_WRONG,
    POINTS_MISSED,
)


def test_exact_score():
    r = calculate_points(2, 1, 2, 1)
    assert r.points == POINTS_EXACT
    assert r.reason == "exact_score"


def test_correct_winner():
    r = calculate_points(3, 0, 1, 0)
    assert r.points == POINTS_WINNER


def test_correct_goal_difference():
    r = calculate_points(2, 1, 3, 2)
    assert r.points == POINTS_GOAL_DIFF


def test_incorrect():
    r = calculate_points(2, 0, 0, 2)
    assert r.points == POINTS_WRONG


def test_no_prediction():
    r = score_prediction(None, None, 1, 0)
    assert r.points == POINTS_MISSED


def test_draw_same_signed_diff():
    r = calculate_points(1, 1, 0, 0)
    assert r.points == POINTS_GOAL_DIFF
