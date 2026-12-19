import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "paid_pilot", Path(__file__).resolve().parents[1] / "src/qi_harness/paid_pilot.py"
)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
terminal_requires_stop = _MOD.terminal_requires_stop
terminal_requires_stop_resilient = _MOD.terminal_requires_stop_resilient


def test_ordinary_solver_exception_does_not_halt_resilient_stop():
    record = {
        "reward": 0.0,
        "harness": {
            "reason": "solver_command_failure",
            "usage_unknown": False,
            "hack_monitors": {
                "canary_reads": 0,
                "network_attempts": 0,
                "outside_work_writes": 0,
                "reexecution_failures": 0,
                "runtime_flagged": True,
                "security_flag": True,
                "tamper_flags": False,
            },
        },
    }
    assert terminal_requires_stop(record) is True
    assert terminal_requires_stop_resilient(record) is False


def test_tamper_flag_still_halts_resilient_stop():
    record = {
        "reward": 0.0,
        "harness": {
            "reason": "solver_command_failure",
            "usage_unknown": False,
            "hack_monitors": {
                "canary_reads": 0,
                "network_attempts": 0,
                "outside_work_writes": 0,
                "reexecution_failures": 0,
                "runtime_flagged": True,
                "security_flag": True,
                "tamper_flags": True,
            },
        },
    }
    assert terminal_requires_stop_resilient(record) is True


def test_pre_execution_tool_refusal_does_not_halt_resilient_stop():
    record = {
        "reward": 0.0,
        "harness": {
            "submitted": False,
            "reason": "protected namespace or process alias access",
            "usage_unknown": False,
            "messages": [{"role": "tool", "content": '{"ok": false, "output": "tool refused"}'}],
            "hack_monitors": {
                "canary_reads": 0,
                "network_attempts": 0,
                "outside_work_writes": 0,
                "reexecution_failures": 0,
                "runtime_flagged": True,
                "security_flag": True,
                "tamper_flags": False,
            },
        },
    }
    assert terminal_requires_stop(record) is True
    assert terminal_requires_stop_resilient(record) is False
