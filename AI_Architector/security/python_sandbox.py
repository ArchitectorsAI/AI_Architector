# -*- coding: utf-8 -*-
"""Lightweight static safety checks for generated Python code.

This is intentionally conservative rather than a claim of a perfect OS-level
sandbox.  It blocks imports and APIs commonly used to escape the workspace,
modify files or access the network.  The executor additionally runs code in a
temporary directory with an isolated Python process and a time limit.
"""
from __future__ import annotations

import ast
from typing import Iterable


DANGEROUS_MODULES = {
    "os",
    "subprocess",
    "shutil",
    "socket",
    "ctypes",
    "multiprocessing",
    "pathlib",
    "tempfile",
    "urllib",
    "urllib2",
    "urllib3",
    "http",
    "requests",
    "httpx",
    "aiohttp",
    "ftplib",
    "smtplib",
    "telnetlib",
    "webbrowser",
    "pty",
    "pickle",
    "shelve",
    "dbm",
    "sqlite3",
    "resource",
    "signal",
}
DANGEROUS_CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "breakpoint",
    "globals",
    "locals",
    "vars",
    "setattr",
    "delattr",
}
DANGEROUS_ATTRIBUTES = {
    "system",
    "popen",
    "spawn",
    "spawnl",
    "spawnle",
    "spawnlp",
    "spawnlpe",
    "spawnv",
    "spawnve",
    "spawnvp",
    "spawnvpe",
    "fork",
    "forkpty",
    "kill",
    "killpg",
    "rmtree",
    "unlink",
    "removedirs",
    "write_text",
    "write_bytes",
    "mkdir",
    "makedirs",
    "chmod",
    "chown",
}


class PythonSandbox:
    def find_violations(self, code_str: str) -> list[str]:
        """Return human-readable reasons why the code is considered unsafe."""
        try:
            tree = ast.parse(code_str or "", filename="<generated>")
        except SyntaxError as exc:
            return [f"SyntaxError on line {exc.lineno}: {exc.msg}"]

        violations: list[str] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".", 1)[0].lower()
                    if root in DANGEROUS_MODULES:
                        violations.append(f"import of '{alias.name}' is not allowed")
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".", 1)[0].lower()
                if root in DANGEROUS_MODULES:
                    violations.append(f"import from '{node.module}' is not allowed")
            elif isinstance(node, ast.Call):
                function = node.func
                if isinstance(function, ast.Name) and function.id in DANGEROUS_CALLS:
                    violations.append(f"call to '{function.id}' is not allowed")
                elif isinstance(function, ast.Attribute):
                    if function.attr in DANGEROUS_ATTRIBUTES:
                        violations.append(f"call to '{function.attr}' is not allowed")
                    if function.attr == "open":
                        mode = "r"
                        if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                            mode = str(node.args[1].value)
                        for keyword in node.keywords:
                            if keyword.arg == "mode" and isinstance(keyword.value, ast.Constant):
                                mode = str(keyword.value.value)
                        if any(flag in mode for flag in ("w", "a", "x", "+")):
                            violations.append("write-mode file access is not allowed")

        return list(dict.fromkeys(violations))

    def validate_safety(self, code_str: str) -> bool:
        return not self.find_violations(code_str)


python_sandbox = PythonSandbox()
