from unittest.mock import patch
import subprocess

from own_model.isolated_code_execution import run_python


def test_rejects_empty_and_oversized_source():
    assert run_python("").status == "REJECTED"
    assert run_python("x" * 20_000).status == "REJECTED"


def test_rejects_unbounded_timeout():
    assert run_python("print(1)", timeout_seconds=11).status == "REJECTED"


@patch("own_model.isolated_code_execution.shutil.which", return_value="/usr/bin/docker")
@patch("own_model.isolated_code_execution.subprocess.run")
def test_runs_in_hardened_docker_profile(mock_run, _which):
    mock_run.return_value = subprocess.CompletedProcess([], 0, "ok\n", "")
    result = run_python("print('ok')")
    assert result.status == "PASS"
    args = mock_run.call_args
    command = args.args[0]
    assert "--network" in command and "none" in command
    assert "--read-only" in command
    assert "--cap-drop" in command and "ALL" in command
    assert "--pids-limit" in command
    assert args.kwargs["timeout"] == 10


@patch("own_model.isolated_code_execution.shutil.which", return_value="/usr/bin/docker")
@patch("own_model.isolated_code_execution.subprocess.run", side_effect=subprocess.TimeoutExpired("docker", 5))
def test_times_out_untrusted_code(_run, _which):
    assert run_python("while True: pass").status == "TIMEOUT"
