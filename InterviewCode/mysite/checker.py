from dataclasses import dataclass

from .code_runner import execute_code
from .models import Room


@dataclass
class CheckResult:
    passed: int = 0
    total: int = 0
    error: None | str = None
    failed_test: int | None = None


def check_solution(code, uuid):
    check_result = CheckResult()

    try:
        room = Room.objects.get(uuid=uuid)
    except Room.DoesNotExist:
        check_result.error = "room_not_found"

        return check_result

    task = room.task
    test_cases = list(task.test_cases.all()) if task else []

    check_result.total = len(test_cases)

    if not test_cases:
        check_result.error = "no_tests"

        return check_result

    for count, test_case in enumerate(test_cases, start=1):
        key = f"{str(uuid)}-{test_case.id}"

        result = execute_code(code, key, test_case.enter_values)

        if result.exit_code != 0:
            if result.timed_out:
                check_result.error = "timeout"

            elif result.output_limited:
                check_result.error = "output_limit"

            else:
                check_result.error = "runtime_error"

            check_result.failed_test = count
            check_result.passed = count - 1

            return check_result

        is_correct = result.stdout.strip() == test_case.expected_values.strip()

        if not is_correct:
            check_result.failed_test = count
            check_result.error = (
                f"Ожидаемый результат: {test_case.expected_values.strip()}, "
                f"Полученный результат: {result.stdout.strip()}"
            )
            check_result.passed = count - 1

            return check_result

    check_result.passed = check_result.total

    return check_result
