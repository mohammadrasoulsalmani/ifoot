"""Match prediction scoring engine."""

from dataclasses import dataclass


POINTS_EXACT = 120
POINTS_WINNER = 60
POINTS_GOAL_DIFF = 80
POINTS_WRONG = -20
POINTS_MISSED = 0


@dataclass
class ScoreResult:
    points: int
    reason: str


def _winner(a: int, b: int) -> str:
    if a > b:
        return "a"
    if b > a:
        return "b"
    return "draw"


def calculate_points(
    predicted_a: int,
    predicted_b: int,
    result_a: int,
    result_b: int,
) -> ScoreResult:
    if predicted_a == result_a and predicted_b == result_b:
        return ScoreResult(POINTS_EXACT, "exact_score")

    pred_winner = _winner(predicted_a, predicted_b)
    res_winner = _winner(result_a, result_b)
    pred_diff_signed = predicted_a - predicted_b
    res_diff_signed = result_a - result_b

    if pred_diff_signed == res_diff_signed:
        return ScoreResult(POINTS_GOAL_DIFF, "correct_goal_difference")

    if pred_winner == res_winner:
        return ScoreResult(POINTS_WINNER, "correct_winner")

    return ScoreResult(POINTS_WRONG, "incorrect")


def score_prediction(
    predicted_a: int | None,
    predicted_b: int | None,
    result_a: int,
    result_b: int,
) -> ScoreResult:
    if predicted_a is None or predicted_b is None:
        return ScoreResult(POINTS_MISSED, "no_prediction")
    return calculate_points(predicted_a, predicted_b, result_a, result_b)
