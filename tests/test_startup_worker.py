# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Slopigyo
"""Exercise the startup check with a real Qt timer, no MainWindow or network."""

import os
import threading
import time
import unittest
from contextlib import ExitStack
from importlib.util import find_spec
from unittest.mock import Mock, patch

import updater


class StartupCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ))
        if find_spec("numpy") is None:
            raise unittest.SkipTest("Startup check requires NumPy")
        try:
            from PyQt6.QtCore import QObject
            from PyQt6.QtWidgets import QApplication
        except ImportError as exc:
            raise unittest.SkipTest(f"Startup check requires Qt: {exc}") from exc
        if os.name == "nt":
            stack.enter_context(patch("ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID"))
        stack.enter_context(patch("ui_style.set_ui_scale"))
        import main
        cls.gui = main
        app = QApplication.instance()
        if app is not None and not isinstance(app, QApplication):
            raise unittest.SkipTest("A non-widget Qt application is already active")
        cls.app = app or QApplication(["startup-test", "-platform", "offscreen"])
        cls.addClassCleanup(delattr, cls, "app")

        class Host(QObject):
            _start_update_check = main.MainWindow._start_update_check
            _poll = main.MainWindow._poll_update_check

            def __init__(self):
                super().__init__()
                self._update_thread: main._UpdateCheckWorker | None = None
                self._get_skipped_update_version = Mock(return_value="")
                self._show_update_dialog = Mock()
                self.polls = []

            def _poll_update_check(self):
                self.polls.append(threading.get_ident())
                self._poll()

        cls.Host = Host

    def setUp(self):
        self.host = self.Host()
        self.release = updater.ReleaseInfo("v2.0.0", "2.0.0", "SLP", "", "", "")
        check = patch.object(updater, "find_update", return_value=self.release)
        self.find_update = check.start()
        self.addCleanup(check.stop)

    @staticmethod
    def process_events(ms):
        from PyQt6.QtCore import QEventLoop, QTimer
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    def wait_until(self, done):
        deadline = time.monotonic() + 3
        while not done():
            self.assertLess(time.monotonic(), deadline, "Qt did not deliver the startup timer")
            self.process_events(10)

    def start_blocked(self):
        # Recreate the race: the result exists, but run() hasn't returned yet.
        ready, resume = threading.Event(), threading.Event()

        class SlowExit(self.gui._UpdateCheckWorker):
            def run(self):
                super().run()
                ready.set()
                resume.wait(5)

        with patch.object(self.gui, "_UpdateCheckWorker", SlowExit):
            self.host._start_update_check()
        worker = self.host._update_thread
        if worker is None:
            self.fail("Startup check did not start")
        self.addCleanup(worker.join, 3)
        self.addCleanup(resume.set)
        self.assertTrue(ready.wait(3))
        self.assertIs(worker.result, self.release)
        return worker, resume

    def test_result_is_consumed_once_on_gui_thread_only_after_exit(self):
        worker, resume = self.start_blocked()
        self.wait_until(lambda: self.host.polls)
        self.host._start_update_check()
        self.assertTrue(worker.is_alive())
        self.assertIs(self.host._update_thread, worker)
        self.host._show_update_dialog.assert_not_called()
        self.find_update.assert_called_once_with(self.gui.VERSION, timeout=5.0)
        resume.set()
        self.wait_until(lambda: self.host._update_thread is None)
        self.assertFalse(worker.is_alive())
        self.assertEqual(set(self.host.polls), {threading.get_ident()})
        self.host._show_update_dialog.assert_called_once_with(self.release)

    def test_window_can_be_destroyed_while_check_is_pending(self):
        from PyQt6.QtCore import QEvent
        worker, resume = self.start_blocked()
        destroyed = Mock()
        self.host.destroyed.connect(destroyed)
        self.host.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        destroyed.assert_called_once()
        self.assertTrue(worker.daemon)
        self.assertTrue(worker.is_alive())
        resume.set()
        worker.join(3)
        self.assertFalse(worker.is_alive())
        self.process_events(200)  # Let the outstanding poll timer expire.
        self.assertEqual(self.host.polls, [])
        self.host._show_update_dialog.assert_not_called()

    def test_no_update_or_skipped_release_is_silent(self):
        for result in (None, self.release):
            with self.subTest(result=result):
                self.host._get_skipped_update_version.return_value = self.release.tag
                self.find_update.return_value = result
                self.host._start_update_check()
                self.wait_until(lambda: self.host._update_thread is None)
                self.host._show_update_dialog.assert_not_called()
        self.host._get_skipped_update_version.assert_called_once_with()

    def test_unexpected_error_is_logged_and_does_not_reach_qt(self):
        self.find_update.side_effect = RuntimeError("simulated failure")
        with self.assertLogs("main", level="ERROR") as logs:
            self.host._start_update_check()
            self.wait_until(lambda: self.host._update_thread is None)
        self.assertIn("simulated failure", "\n".join(logs.output))
        self.host._show_update_dialog.assert_not_called()

    def test_thread_start_failure_does_not_leave_a_pending_check(self):
        with patch.object(self.gui._UpdateCheckWorker, "start", side_effect=RuntimeError), \
                self.assertLogs("main", level="ERROR"):
            self.host._start_update_check()
        self.assertIsNone(self.host._update_thread)
        self.find_update.assert_not_called()


if __name__ == "__main__":
    unittest.main()
