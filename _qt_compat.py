# SPDX-License-Identifier: MIT
# Copyright (c) 2024-2025 VueOSD — https://github.com/wkumik/Digital-FPV-OSD-Tool
"""Correct two generated PyQt6 6.12 stub signatures without wrapping Qt at runtime."""

from typing import TYPE_CHECKING

from PyQt6.QtCore import pyqtSignal as _Signal
from PyQt6.QtWidgets import QWidget

if TYPE_CHECKING:
    from collections.abc import Sequence

    from PyQt6.QtCore import Qt

    # QWidget accepts any QWidget as its parent (or None), not just Self.
    class WidgetBase(QWidget):
        def __init__(self, parent: QWidget | None = None, flags: Qt.WindowType = ...) -> None: ...

    # Qt's optional argument names are marked mandatory in the generated stub.
    def pyqtSignal(*types: type | str | Sequence[type | str], name: str = ...,
                   revision: int = ..., arguments: Sequence[str] = ...) -> _Signal: ...
else:
    WidgetBase = QWidget
    pyqtSignal = _Signal
