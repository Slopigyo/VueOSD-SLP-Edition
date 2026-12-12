# SPDX-License-Identifier: MIT
# Copyright (c) 2024-2025 VueOSD — https://github.com/wkumik/Digital-FPV-OSD-Tool
"""Shared subprocess helpers — suppress console windows on Windows."""

import subprocess
import sys
from collections.abc import Sequence


def _hidden_popen(cmd: Sequence[str], *, stdin: int | None = None,
                  stdout: int | None = None, stderr: int | None = None,
                  bufsize: int = -1) -> subprocess.Popen[bytes]:
    """Start a binary-mode subprocess without a console window on Windows."""
    si = None
    flags = 0
    if sys.platform == "win32":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        flags = subprocess.CREATE_NO_WINDOW
    return subprocess.Popen(cmd, stdin=stdin, stdout=stdout, stderr=stderr,
                            bufsize=bufsize, text=False, startupinfo=si,
                            creationflags=flags)


def _hidden_run(*args, check=False, **kwargs):
    """subprocess.run wrapper that never shows a console window on Windows."""
    if sys.platform == "win32":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        kwargs.setdefault("startupinfo", si)
        kwargs.setdefault("creationflags", 0x08000000)  # CREATE_NO_WINDOW
    return subprocess.run(*args, check=check, **kwargs)
