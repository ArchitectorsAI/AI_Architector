# -*- coding: utf-8 -*-
from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from security.python_sandbox import python_sandbox


class CodeExecutor:
    """Execute generated code in a temporary, isolated subprocess."""

    MAX_OUTPUT_BYTES = 200_000

    def execute_code(
        self,
        code: str,
        user_input: str = "",
        timeout: float = 10,
        validate: bool = True,
    ) -> str:
        if validate:
            violations = python_sandbox.find_violations(code)
            if violations:
                details = "; ".join(violations[:5])
                return f"[SECURITY ERROR]: Code was not executed: {details}"

        try:
            compile(code, "<generated>", "exec")
        except SyntaxError as exc:
            return f"[SYNTAX ERROR]: line {exc.lineno}: {exc.msg}"

        with tempfile.TemporaryDirectory(prefix="ai_architector_exec_") as temp_dir:
            work_dir = Path(temp_dir)
            code_path = work_dir / "main.py"
            input_path = work_dir / "stdin.txt"
            stdout_path = work_dir / "stdout.txt"
            stderr_path = work_dir / "stderr.txt"
            code_path.write_text(code, encoding="utf-8")
            input_path.write_text(user_input or "", encoding="utf-8")

            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONDONTWRITEBYTECODE"] = "1"

            creationflags = 0
            start_new_session = False
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            else:
                start_new_session = True

            with input_path.open("rb") as stdin_handle, stdout_path.open("wb") as stdout_handle, stderr_path.open("wb") as stderr_handle:
                process = subprocess.Popen(
                    [sys.executable, "-I", "-X", "utf8", str(code_path)],
                    stdin=stdin_handle,
                    stdout=stdout_handle,
                    stderr=stderr_handle,
                    cwd=str(work_dir),
                    env=env,
                    creationflags=creationflags,
                    start_new_session=start_new_session,
                )
                try:
                    process.wait(timeout=max(0.1, float(timeout)))
                except subprocess.TimeoutExpired:
                    self._kill_process_tree(process)
                    stdout = self._read_limited(stdout_path)
                    stderr = self._read_limited(stderr_path)
                    timeout_message = f"[TIMEOUT]: Execution exceeded {timeout:g} seconds."
                    if stderr:
                        return f"{stdout}\n{timeout_message}\n[STDERR]:\n{stderr}".strip()
                    return f"{stdout}\n{timeout_message}".strip()

            stdout = self._read_limited(stdout_path)
            stderr = self._read_limited(stderr_path)
            if stderr:
                return f"{stdout}\n[STDERR]:\n{stderr}".rstrip()
            # Keep the public result stable and friendly for the UI and callers:
            # a final line ending from ``print`` is not part of the value.
            return stdout.rstrip("\r\n")

    def _read_limited(self, path: Path) -> str:
        try:
            data = path.read_bytes()
        except OSError:
            return ""
        truncated = len(data) > self.MAX_OUTPUT_BYTES
        if truncated:
            data = data[: self.MAX_OUTPUT_BYTES]
        text = data.decode("utf-8", errors="replace")
        if truncated:
            text += "\n[OUTPUT TRUNCATED]"
        return text

    @staticmethod
    def _kill_process_tree(process: subprocess.Popen) -> None:
        if process.poll() is not None:
            return
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    capture_output=True,
                    timeout=5,
                    check=False,
                )
            else:
                os.killpg(process.pid, signal.SIGKILL)
        except (OSError, subprocess.SubprocessError):
            try:
                process.kill()
            except OSError:
                pass
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass


code_executor = CodeExecutor()
