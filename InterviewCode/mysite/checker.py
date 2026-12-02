from .code_runner import run_code
from .models import Room


def check_solution(code, uuid):
    try:
        room = Room.objects.get(uuid=uuid)
    except Room.DoesNotExist:
        return False

    task = room.task
    test_cases = task.test_cases.all() if task else []

    for test_case in test_cases:
        result = run_code(code, uuid, test_case.enter_values)
        is_correct = result == test_case.expected_values

        if not is_correct:
            return False

    return True
