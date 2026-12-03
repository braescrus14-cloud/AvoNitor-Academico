from avonitor_api.login_throttle import LoginThrottle

EMAIL = "luis@finca.co"


def failed(throttle: LoginThrottle, times: int, now: float = 0.0) -> None:
    for _ in range(times):
        throttle.record_failure(EMAIL, now)


def test_blocks_only_after_the_limit_and_says_how_long():
    throttle = LoginThrottle(max_failures=3, window_s=60)
    failed(throttle, 2, now=10)
    assert throttle.retry_after_s(EMAIL, 10) == 0
    failed(throttle, 1, now=10)
    assert throttle.retry_after_s(EMAIL, 10) == 60
    assert throttle.retry_after_s("otra@finca.co", 10) == 0


def test_failures_expire_after_the_window():
    throttle = LoginThrottle(max_failures=3, window_s=60)
    failed(throttle, 3, now=0)
    assert throttle.retry_after_s(EMAIL, 59) == 1
    assert throttle.retry_after_s(EMAIL, 60) == 0


def test_reset_forgets_the_failures():
    throttle = LoginThrottle(max_failures=3, window_s=60)
    failed(throttle, 3)
    throttle.reset(EMAIL)
    assert throttle.retry_after_s(EMAIL, 0) == 0


def test_random_emails_do_not_grow_memory_without_limit():
    throttle = LoginThrottle(max_failures=1, window_s=60, max_tracked=2)
    failed(throttle, 1)
    for i in range(5):
        throttle.record_failure(f"azar-{i}@finca.co", 0)
    assert throttle.retry_after_s(EMAIL, 0) == 0
    assert throttle.retry_after_s("azar-4@finca.co", 0) == 60
