import os
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "ui/staff-ui/scripts/build-with-font-retry.sh"


@pytest.mark.parametrize(
    ("attempts", "expected_status", "expected_attempts"),
    [
        ([(0, "build ok")], 0, 1),
        ([(1, "An error occurred in next/font."), (1, "next/font download failed"), (0, "build ok")], 0, 3),
        ([(1, "next/font first"), (1, "next/font second"), (1, "next/font third")], 1, 3),
        ([(23, "TypeScript failed")], 23, 1),
        ([(42, "next/font first"), (42, "next/font second"), (42, "next/font third")], 42, 3),
    ],
)
def test_staff_build_retry_script(tmp_path, attempts, expected_status, expected_attempts):
    script_bytes = SCRIPT.read_bytes()
    assert script_bytes.endswith(b"\n")
    assert not script_bytes.endswith(b"\\n\n")
    bash = shutil.which("bash")
    if os.name == "nt":
        git_bash = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe"
        if git_bash.is_file():
            bash = str(git_bash)
    if bash is None:
        pytest.skip("bash is required (Git Bash on Windows)")

    fake_build = tmp_path / "fake-build.sh"
    attempt_cases = "\n".join(
        f"    {index}) status={status}; output='{output}' ;;"
        for index, (status, output) in enumerate(attempts, start=1)
    )
    fake_build.write_text(
        f"""#!/usr/bin/env bash
count=0
if [[ -f "$FAKE_COUNT" ]]; then count=$(cat "$FAKE_COUNT"); fi
count=$((count + 1))
printf '%s' "$count" > "$FAKE_COUNT"
case "$count" in
{attempt_cases}
    *) status=90; output='unexpected attempt count' ;;
esac
printf '%s\\n' "$output"
exit "$status"
""",
        encoding="utf-8",
        newline="\n",
    )
    count_file = tmp_path / "count.txt"
    app_dir = tmp_path / "fake-ui"
    (app_dir / ".next").mkdir(parents=True)
    env = os.environ.copy()
    env.update(
        FAKE_COUNT=str(count_file),
        STAFF_UI_APP_DIR=str(app_dir),
        STAFF_UI_BUILD_RETRY_DELAY_SECONDS="0",
    )

    result = subprocess.run(
        [bash, str(SCRIPT), bash, str(fake_build)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == expected_status
    assert int(count_file.read_text(encoding="utf-8")) == expected_attempts
    assert all(output in result.stdout for _, output in attempts)
    if expected_attempts > 1:
        assert not (app_dir / ".next").exists()


def test_place_list_retry_loops_run_under_sh():
    celery = (ROOT / "docker/celery/Dockerfile").read_text(encoding="utf-8")
    datashare = (ROOT / "docker/ifarm-datashare/Dockerfile").read_text(encoding="utf-8")
    shell = shutil.which("sh")
    if os.name == "nt":
        git_sh = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/sh.exe"
        if git_sh.is_file():
            shell = str(git_sh)
    assert shell is not None, "POSIX sh is required for the Dockerfile loop tests"

    for dockerfile, command in (
        (celery, "python /tmp/build_ifarm_kebele_codes.py --ref"),
        (datashare, "python -m ifarm_datashare.locations --ref"),
    ):
        assert dockerfile.count(command) == 1
        loop_start = dockerfile.index("&& { for pause in 10 30 stop; do")
        loop_end = dockerfile.index("    done; } " + chr(92), loop_start) + len("    done; } ") + 1
        assert dockerfile.index("pip install") < loop_start
        loop = dockerfile[loop_start:loop_end][3:].rstrip()
        assert loop.endswith(chr(92))
        loop = loop[:-1].rstrip().replace(command, "fake_command")
        assert command not in loop

        for scenario, expected_status, expected_attempts, expected_sleeps in (
            ("once", 0, 1, []),
            ("twice", 0, 3, ["10", "30"]),
            ("three", 42, 3, ["10", "30"]),
        ):
            shell_text = f"""fake_attempt=0
FAKE_SCENARIO={scenario}
fake_command() {{
    fake_attempt=$((fake_attempt + 1))
    echo command:$fake_attempt
    case "$FAKE_SCENARIO:$fake_attempt" in
        once:1|twice:3) return 0 ;;
        twice:1|twice:2) return 19 ;;
        three:1) return 21 ;;
        three:2) return 22 ;;
        three:3) return 42 ;;
        *) return 90 ;;
    esac
}}
sleep() {{ echo sleep:$1; }}
echo pip:once
{loop}
echo after-loop
"""
            result = subprocess.run([shell, "-c", shell_text], text=True, capture_output=True, check=False)

            assert result.returncode == expected_status
            lines = result.stdout.splitlines()
            assert sum(line.startswith("command:") for line in lines) == expected_attempts
            assert lines.count("pip:once") == 1
            assert [line for line in lines if line.startswith("sleep:")] == [f"sleep:{pause}" for pause in expected_sleeps]
            assert ("after-loop" in lines) is (expected_status == 0)
