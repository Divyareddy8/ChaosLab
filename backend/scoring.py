def resilience_score(
    request_success_rate: float,
    availability_rate: float,
    recovery_seconds: float,
    experiment_recovery_rate: float,
) -> int:
    request_success_rate = max(0.0, min(1.0, request_success_rate))
    availability_rate = max(0.0, min(1.0, availability_rate))
    experiment_recovery_rate = max(0.0, min(1.0, experiment_recovery_rate))

    request_score = request_success_rate * 40
    availability_score = availability_rate * 25
    recovery_score = max(0.0, 1.0 - max(0.0, recovery_seconds) / 60.0) * 20
    experiment_score = experiment_recovery_rate * 15

    return round(
        request_score
        + availability_score
        + recovery_score
        + experiment_score
    )
