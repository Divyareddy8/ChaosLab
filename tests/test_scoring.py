from backend.scoring import resilience_score


def test_perfect_score():
    assert resilience_score(1, 1, 0, 1) == 100


def test_zero_score():
    assert resilience_score(0, 0, 60, 0) == 0


def test_score_is_bounded():
    score = resilience_score(0.8, 0.7, 12, 0.5)
    assert 0 <= score <= 100


def test_failed_requests_reduce_score():
    perfect = resilience_score(1, 1, 0, 1)
    degraded = resilience_score(0.5, 1, 0, 1)
    assert degraded < perfect


def test_slow_recovery_reduces_score():
    fast = resilience_score(1, 1, 5, 1)
    slow = resilience_score(1, 1, 45, 1)
    assert slow < fast
