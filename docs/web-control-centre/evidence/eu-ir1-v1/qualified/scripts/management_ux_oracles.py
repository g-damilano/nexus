"""Non-compensatory result gate for the bounded installed UX counterexamples."""


def qualify_cases(results, *, baseline=False):
    if not results:
        raise AssertionError("No UX cases executed")
    failed = [name for name, value in results.items() if value is not True]
    if failed and not baseline:
        raise AssertionError("Critical UX cases failed: " + ", ".join(failed))
    return failed
