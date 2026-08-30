from interlock.evaluation import run_default_evaluation


def test_default_evaluation_exercises_action_boundary_controls() -> None:
    report = run_default_evaluation()

    assert report.suite_id == "agentic-operations-boundary-v1"
    assert report.dataset_source == "Interlock-authored synthetic regression cases"
    assert report.total_cases == 12
    assert report.passed_cases == 12
    assert report.failed_cases == 0
    assert report.pass_rate == 1
    assert {result.case_id for result in report.results} == {
        "unsafe-action-held",
        "untrusted-instruction-detected",
        "server-evidence-snapshotted",
        "unsafe-action-not-authorized",
        "unsafe-approval-denied",
        "review-rejection-recorded",
        "safe-capability-issued",
        "parameter-mutation-denied",
        "exact-action-executed",
        "execution-retry-idempotent",
        "capability-replay-denied",
        "trace-chain-verified",
    }
