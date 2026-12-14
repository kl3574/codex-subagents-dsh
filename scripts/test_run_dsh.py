#!/usr/bin/env python3
"""Reproducible boundary tests. Fake Harness tests never call a model API.

Use --official-config PATH to additionally exercise the installed official
Harness config composer and JSON projector with synthetic events, never a model.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest


WRAPPER = Path(__file__).with_name("run_dsh.py")
sys.path.insert(0, str(WRAPPER.parent))
import run_dsh  # noqa: E402  (same directory; direct protocol tests)
OFFICIAL_CONFIG = os.environ.get("CODEX_DSH_OFFICIAL_CONFIG")
# Optional public composition identity for the official --dump-config lane.
OFFICIAL_PROVIDER = os.environ.get("CODEX_DSH_TEST_PROVIDER", "deepseek-official")
OFFICIAL_MODEL = os.environ.get("CODEX_DSH_TEST_MODEL", "deepseek-flash")
FAKE_DSH = r'''
import json, os, pathlib, subprocess, sys, time
argv = sys.argv[1:]
task = json.loads(sys.stdin.read())
mode = task.get("mode", "normal")
sid = argv[argv.index("--session-id") + 1] if "--session-id" in argv else task.get("new_session_id", "test-session")
if mode == "surrogate-session":
    sid = "\ud800"
def emit(value):
    print(json.dumps(value), flush=True)
def session():
    emit({"type":"session", "sessionId":sid, "cwd":os.getcwd()})
def start(turn=0):
    emit({"type":"status", "phase":"turn_start", "turn":turn})
def end(reason=None, turn=0):
    emit({"type":"status", "phase":"turn_end", "turn":turn,
          "reason": reason or {"kind":"completed"}})
def final(text="done", **fields):
    emit({"type":"final", "text":text, **fields})
if mode == "error-only":
    emit({"type":"error", "message":"driver setup failed"})
    sys.exit(1)
if mode == "invalid-json":
    print("{invalid", flush=True)
    sys.exit(0)
if mode == "invalid-utf8":
    sys.stdout.buffer.write(b'\xff\n'); sys.stdout.buffer.flush()
    sys.exit(0)
if mode == "oversized-line":
    print("x" * 100000, flush=True)
    sys.exit(0)
if mode == "flood-stderr":
    sys.stderr.write("x" * 100000); sys.stderr.flush()
    time.sleep(3)
    sys.exit(0)
if mode == "flood-stdout":
    session(); start()
    for i in range(3000):
        emit({"type":"text", "text":"x" * 100})
    sys.exit(0)
if mode == "sleep-child":
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    pathlib.Path(task["pid_file"]).write_text(str(child.pid))
    session(); start()
    time.sleep(120)
    sys.exit(0)
if mode == "pipe-child":
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    pathlib.Path(task["pid_file"]).write_text(str(child.pid))
session()
if mode in ("list-phase", "object-phase"):
    emit({"type":"status", "phase":[] if mode == "list-phase" else {}, "turn":0})
if mode == "duplicate-session":
    session()
if mode == "final-before-end":
    final(); start(); end()
    sys.exit(0)
start()
if mode == "surrogate-call":
    emit({"type":"tool_call", "callId":"\ud800", "tool":"read_file", "input":{}})
if mode in ("list-tool-status", "object-tool-status"):
    emit({"type":"tool_call", "callId":"bad-status", "tool":"read_file", "input":{}})
    emit({"type":"tool_result", "callId":"bad-status", "status":[] if mode == "list-tool-status" else {}, "result":""})
if mode == "surrogate-text":
    emit({"type":"text", "text":"\ud800"})
if mode == "tool-error":
    emit({"type":"tool_call", "callId":"call-1", "tool":"bash", "input":{"command":"false"}})
    emit({"type":"tool_result", "callId":"call-1", "status":"error", "result":"command failed"})
if mode == "tool-success":
    emit({"type":"tool_call", "callId":"call-1", "tool":"read_file", "input":{"path":"input.txt"}})
    emit({"type":"tool_result", "callId":"call-1", "status":"completed", "result":"contents"})
if mode == "incomplete":
    sys.exit(0)
if mode == "auth-error":
    end({"kind":"error", "error":{"code":"AUTH", "message":"authentication failed"}})
    final("")
    sys.exit(1)
if mode == "auth-code-only":
    end({"kind":"error", "error":{"code":"AUTH", "message":"Invalid token"}})
    final("")
    sys.exit(1)
if mode in ("max-tokens", "blocked"):
    end({"kind":mode})
    final("")
    sys.exit(1)
if mode == "failed-turn":
    end({"kind":"error", "error":{"code":"SERVER", "message":"request failed"}})
    final("")
    sys.exit(1)
if mode == "failed-final-error":
    reason = {"kind":"error", "error":{"code":"SERVER", "message":"request failed"}}
    end(reason)
    final("", sessionId=sid, reason=reason)
    sys.exit(1)
if mode == "failed-final-completed":
    end({"kind":"error", "error":{"code":"SERVER", "message":"request failed"}})
    final("", sessionId=sid, reason={"kind":"completed"})
    sys.exit(1)
if mode == "multi-turn":
    emit({"type":"text", "text":"done"})
    end(); start(1)
    emit({"type":"text", "text":"done"})
    end(turn=1); final()
    sys.exit(0)
answer = "done"
if mode == "answer-limit":
    answer = "x" * 5000
elif mode == "truncated-text":
    answer = "λ" * 6000
elif mode == "capture":
    answer = json.dumps({"argv":argv, "cwd":os.getcwd(), "dsh_home":os.environ.get("DSH_HOME"), "task":task})
if mode == "truncated-text":
    emit({"type":"text", "text":answer[:4000], "truncated":True})
else:
    emit({"type":"text", "text":answer})
end()
if mode == "no-final":
    sys.exit(0)
final_fields = {}
if mode == "new-final":
    final_fields = {"sessionId": sid, "reason": {"kind": "completed"}}
elif mode == "final-session-mismatch":
    final_fields = {"sessionId": "different-session", "reason": {"kind": "completed"}}
elif mode == "final-session-invalid":
    final_fields = {"sessionId": "", "reason": {"kind": "completed"}}
elif mode == "final-reason-kind-mismatch":
    final_fields = {"sessionId": sid, "reason": {"kind": "aborted", "reason": {"kind": "user"}}}
elif mode == "final-reason-malformed":
    final_fields = {"sessionId": sid, "reason": {"kind": "aborted"}}
final("\ud800" if mode == "surrogate-final" else "different" if mode == "mismatched-final" else answer,
      **final_fields)
if mode == "duplicate-final":
    final()
if mode == "event-after-final":
    emit({"type":"text", "text":"late"})
if mode == "nonzero-completed":
    sys.exit(1)
'''


def snapshot(root):
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


def live_process(pid):
    stat = Path("/proc") / str(pid) / "stat"
    if stat.exists():
        try:
            return stat.read_text().split(") ", 1)[1][0] != "Z"
        except (OSError, IndexError):
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


class SimulatedWrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="codex-dsh-tests-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cwd = self.root / "workspace with spaces"
        self.cwd.mkdir()
        self.home = self.root / "harness-home"
        for name in ("default", "review"):
            profile = self.home / "profiles" / name
            profile.mkdir(parents=True)
            (profile / "cordis.patch.yml").write_text("[]\n", encoding="utf-8")
        self.fake = self.root / "fake_dsh.py"
        self.fake.write_text(FAKE_DSH, encoding="utf-8")
        self.config = self.root / "bridge.json"
        self.settings = {
            "schema_version": 1,
            "dsh_command": [sys.executable, str(self.fake)],
            "dsh_home": str(self.home), "default_profile": "default",
            "default_patches": [], "timeout_seconds": 5,
            "log_dir": str(self.root / "logs"),
        }
        self.write_config()

    def write_config(self):
        self.config.write_text(json.dumps(self.settings), encoding="utf-8")

    def test_incompatible_bridge_node_rejected_before_submitting_task(self):
        package = self.root / "dsh"
        (package / "lib").mkdir(parents=True)
        (package / "package.json").write_text(json.dumps({
            "name": "@deepseek-ai/dsh", "engines": {"node": "^24.22.3 || >=26.13.1"}}))
        entry = package / "lib/bin.js"
        entry.write_text("")
        node = self.root / "node-22"
        node.write_text('#!/bin/sh\nif [ "$1" = "--version" ]; then echo v22.22.1; '
                        'else touch submitted; exit 3; fi\n')
        node.chmod(0o700)
        self.settings["dsh_command"] = [str(node), str(entry)]
        self.write_config()
        result = self.invoke(expected=2)
        self.assertEqual(result["error"]["code"], "NODE_ENGINE_MISMATCH")
        self.assertFalse((self.cwd / "submitted").exists())

    def invoke(self, mode="normal", extra=(), task=None, stdin=False, expected=0):
        text = json.dumps(task or {"mode": mode}, ensure_ascii=False)
        task_file = self.root / "task.txt"
        task_file.write_text(text, encoding="utf-8")
        command = [sys.executable, str(WRAPPER), "--config", str(self.config),
                   "--cwd", str(self.cwd), "--task-file", "-" if stdin else str(task_file), *extra]
        result = subprocess.run(command, input=text if stdin else None,
                                text=True, capture_output=True, timeout=12)
        try:
            value = json.loads(result.stdout)
        except ValueError:
            self.fail(f"Expected one JSON result: code={result.returncode}, stdout={result.stdout[:500]!r}, stderr={result.stderr[:500]!r}")
        if expected is not None:
            self.assertEqual(result.returncode, expected, value)
            self.assertEqual(value["wrapper_exit_code"], expected, value)
        for key in ("harness_completed", "process_exit_code", "wrapper_exit_code", "session_id",
                    "profile", "patches", "answer", "turn_end", "tool_errors", "elapsed_seconds",
                    "log_dir", "error", "schema_version", "hard_timeout_seconds",
                    "protocol_completed", "result_available", "natural_exit", "finalization",
                    "cleanup", "supervision", "status_requested", "status_complete",
                    "run_id", "cancellation", "diagnostics", "log_complete", "log_degraded"):
            self.assertIn(key, value)
        return value

    def patch(self, name):
        path = self.root / name
        path.write_text("[]\n", encoding="utf-8")
        return str(path)

    def test_default_stdin_and_exact_task_transport(self):
        task = {"mode":"capture", "text":"中文 UTF-8; $(touch SHOULD_NOT_EXIST) `id`\nsecond line"}
        value = self.invoke(task=task, stdin=True)
        answer = json.loads(value["answer"])
        self.assertTrue(value["harness_completed"])
        self.assertEqual(answer["task"], task)
        self.assertEqual(answer["cwd"], str(self.cwd))
        self.assertEqual(answer["dsh_home"], str(self.home))
        self.assertEqual(answer["argv"], ["--profile", "default", "--json", "-"])
        self.assertFalse((self.cwd / "SHOULD_NOT_EXIST").exists())

    def test_profile_default_patches_and_ordered_call_overrides(self):
        a, b, c = self.patch("default.yml"), self.patch("first.yml"), self.patch("second.yml")
        self.settings["default_patches"] = [a]
        self.write_config()
        before = snapshot(self.home / "profiles")
        value = self.invoke("capture", extra=("--profile", "review", "--patch", b, "--patch", c))
        self.assertEqual(value["profile"], "review")
        self.assertEqual(value["patches"], [a, b, c])
        self.assertEqual(json.loads(value["answer"])["argv"],
                         ["--profile", "review", "--patch", a, "--patch", b, "--patch", c, "--json", "-"])
        self.assertEqual(snapshot(self.home / "profiles"), before)
        plain = self.invoke("capture")
        self.assertEqual(plain["profile"], "default")
        self.assertEqual(plain["patches"], [a])

    def test_profile_and_single_patch_are_one_invocation_only(self):
        patch = self.patch("once.yml")
        before = snapshot(self.home / "profiles")
        selected = self.invoke("capture", extra=("--profile", "review"))
        self.assertEqual(selected["profile"], "review")
        self.assertEqual(selected["patches"], [])
        patched = self.invoke("capture", extra=("--patch", patch))
        self.assertEqual(patched["profile"], "default")
        self.assertEqual(patched["patches"], [patch])
        plain = self.invoke("capture")
        self.assertEqual(plain["profile"], "default")
        self.assertEqual(plain["patches"], [])
        self.assertEqual(snapshot(self.home / "profiles"), before)

    def test_normal_tools_and_failed_tools_remain_separate_from_completion(self):
        good = self.invoke("tool-success")
        self.assertEqual(good["tool_errors"], [])
        bad = self.invoke("tool-error")
        self.assertTrue(bad["harness_completed"])
        self.assertEqual(len(bad["tool_errors"]), 1)

    def test_sequential_turns(self):
        self.assertTrue(self.invoke("multi-turn")["harness_completed"])

    def test_failed_turn_authentication_and_direct_failure(self):
        for mode, code in (("failed-turn", 8), ("auth-error", 4), ("auth-code-only", 4),
                           ("error-only", 8), ("max-tokens", 8), ("blocked", 8)):
            with self.subTest(mode=mode):
                value = self.invoke(mode, expected=code)
                self.assertFalse(value["harness_completed"])
                self.assertIsNotNone(value["error"])

    def test_current_final_fields_and_old_stream_compatibility(self):
        current = self.invoke("new-final")
        self.assertTrue(current["harness_completed"])
        self.assertIsNone(current["error"])
        old = self.invoke("normal")
        self.assertTrue(old["harness_completed"])
        self.assertIsNone(old["error"])

    def test_final_field_mismatch_and_malformed_reason_fail_protocol(self):
        for mode, code in (
                ("final-session-mismatch", "SESSION_ID_MISMATCH"),
                ("final-session-invalid", "SESSION_ID_INVALID"),
                ("final-reason-kind-mismatch", "TURN_REASON_MISMATCH"),
                ("final-reason-malformed", "TURN_REASON_INVALID")):
            with self.subTest(mode=mode):
                value = self.invoke(mode, expected=5)
                self.assertFalse(value["harness_completed"])
                self.assertEqual(value["error"]["category"], "protocol")
                self.assertEqual(value["error"]["code"], code)

    def test_failed_turn_cannot_be_rewritten_by_final_fields(self):
        matching = self.invoke("failed-final-error", expected=8)
        self.assertFalse(matching["harness_completed"])
        self.assertEqual(matching["turn_end"]["reason"]["kind"], "error")
        mismatched = self.invoke("failed-final-completed", expected=5)
        self.assertFalse(mismatched["harness_completed"])
        self.assertEqual(mismatched["turn_end"]["reason"]["kind"], "error")
        self.assertEqual(mismatched["error"]["code"], "TURN_REASON_MISMATCH")

    def test_malformed_incomplete_and_out_of_order_streams(self):
        for mode in ("invalid-json", "invalid-utf8", "duplicate-session", "final-before-end",
                     "incomplete", "no-final", "duplicate-final", "event-after-final", "nonzero-completed", "mismatched-final"):
            with self.subTest(mode=mode):
                value = self.invoke(mode, expected=5)
                self.assertFalse(value["harness_completed"])

    def test_upstream_truncated_text_keeps_the_lossless_final(self):
        value = self.invoke("truncated-text")
        self.assertTrue(value["harness_completed"])
        self.assertEqual(value["answer"], "λ" * 6000)
        self.assertTrue(value["upstream_truncated"])

    def test_adversarial_event_shapes_return_structured_protocol_errors(self):
        for mode in ("list-phase", "object-phase", "list-tool-status", "object-tool-status",
                     "surrogate-session", "surrogate-call", "surrogate-text", "surrogate-final"):
            with self.subTest(mode=mode):
                value = self.invoke(mode, expected=5)
                self.assertFalse(value["harness_completed"])
                self.assertEqual(value["error"]["category"], "protocol")

    def test_limits_are_visible_and_fail(self):
        for mode, limits in (("oversized-line", {"max_line_bytes":1024}),
                             ("answer-limit", {"max_answer_bytes":50}),
                             ("flood-stderr", {"max_stderr_bytes":1024}),
                             ("flood-stdout", {"max_stdout_bytes":2048}),
                             ("normal", {"max_events":2})):
            with self.subTest(mode=mode, limits=limits):
                self.settings.update(limits)
                self.write_config()
                value = self.invoke(mode, expected=9)
                self.assertFalse(value["harness_completed"])
                for key in limits:
                    self.settings.pop(key)

    def test_task_limit_and_invalid_utf8(self):
        self.settings["max_task_bytes"] = 10
        self.write_config()
        self.assertFalse(self.invoke("normal", expected=9)["harness_completed"])
        self.settings.pop("max_task_bytes")
        self.write_config()
        bad = self.root / "bad.txt"
        bad.write_bytes(b"\xff")
        self.invoke(extra=("--task-file", str(bad)), expected=2)

    def test_invalid_configuration_paths_and_timeouts(self):
        for extra in (("--profile", "missing"), ("--patch", "relative.yml"),
                      ("--patch", str(self.root / "absent.yml")),
                      ("--cwd", str(self.root / "absent-directory")),
                      ("--timeout", "0"), ("--timeout", "nan"),
                      ("--timeout", "inf"), ("--timeout", "-1")):
            with self.subTest(extra=extra):
                self.invoke(extra=extra, expected=2)
        for key, invalid in (("schema_version", 3), ("default_patches", "bad"),
                             ("timeout_seconds", False), ("timeout_seconds", math.inf)):
            with self.subTest(key=key):
                old = self.settings[key]
                self.settings[key] = invalid
                self.write_config()
                self.invoke(expected=2)
                self.settings[key] = old
        self.write_config()

    def test_schema2_null_deadline_and_invalid_hard_budget(self):
        self.settings["schema_version"] = 2
        self.settings.pop("timeout_seconds")
        self.write_config()
        value = self.invoke("normal", expected=0)
        self.assertIsNone(value["hard_timeout_seconds"])
        self.assertTrue(value["harness_completed"])
        self.settings["hard_timeout_seconds"] = 0
        self.write_config()
        value = self.invoke("normal", expected=2)
        self.assertEqual(value["error"]["code"], "HARD_TIMEOUT_INVALID")
        self.settings["hard_timeout_seconds"] = 0.2
        self.write_config()
        value = self.invoke("sleep-child",
                            task={"mode":"sleep-child", "pid_file":str(self.root / "schema2.pid")},
                            expected=6)
        self.assertEqual(value["hard_timeout_seconds"], 0.2)

    def test_schema2_documented_supervision_defaults(self):
        self.settings["schema_version"] = 2
        for key in ("heartbeat_seconds", "stall_warning_seconds",
                    "shutdown_grace_seconds", "finalization_grace_seconds",
                    "timeout_seconds"):
            self.settings.pop(key, None)
        self.write_config()
        value = self.invoke("normal", expected=0)
        self.assertTrue(value["harness_completed"])
        self.assertEqual(value["supervision"]["heartbeat_seconds"], 5)
        self.assertEqual(value["supervision"]["stall_warning_seconds"], 300)
        self.assertEqual(value["supervision"]["shutdown_grace_seconds"], 10)
        self.assertEqual(value["supervision"]["finalization_grace_seconds"], 10)
        self.assertIsNone(value["hard_timeout_seconds"])

    def test_full_log_rotates_without_failing_healthy_task(self):
        self.settings["max_log_bytes"] = 50
        self.write_config()
        value = self.invoke("normal", expected=0)
        self.assertTrue(value["harness_completed"])
        self.assertIsNone(value["error"])
        self.assertFalse(value["log_complete"])
        self.assertTrue(value["log_degraded"])
        self.assertTrue(value["log_truncated"] or value["log_dropped_events"])

    def test_launch_failure(self):
        self.settings["dsh_command"] = [str(self.root / "missing-executable")]
        self.write_config()
        self.invoke(expected=2)
        invalid_executable = self.root / "invalid-executable"
        invalid_executable.write_bytes(b"This file has no executable image or interpreter.\n")
        invalid_executable.chmod(0o700)
        self.settings["dsh_command"] = [str(invalid_executable)]
        self.write_config()
        self.invoke(expected=3)

    def test_session_resume_and_mismatched_selection(self):
        first = self.invoke()
        resumed = self.invoke(extra=("--session-id", first["session_id"]))
        self.assertEqual(resumed["session_id"], first["session_id"])
        self.invoke(extra=("--session-id", first["session_id"], "--profile", "review"), expected=10)

    def test_official_compatible_unicode_session_identity(self):
        session_id = "审查会话 1"
        first = self.invoke(task={"mode":"normal", "new_session_id":session_id})
        self.assertEqual(first["session_id"], session_id)
        resumed = self.invoke(extra=("--session-id", session_id))
        self.assertEqual(resumed["session_id"], session_id)

    @unittest.skipUnless(os.name == "posix", "POSIX process-group acceptance")
    def check_timeout_child(self, mode):
        pid_file = self.root / "child.pid"
        value = self.invoke(task={"mode":mode, "pid_file":str(pid_file)},
                            extra=("--timeout", "0.35"), expected=None if mode == "pipe-child" else 6)
        self.assertIn(value["wrapper_exit_code"], (0, 6))
        self.assertEqual(value["harness_completed"], value["wrapper_exit_code"] == 0)
        self.assertTrue(pid_file.exists(), value)
        pid = int(pid_file.read_text())
        self.addCleanup(lambda: os.kill(pid, signal.SIGKILL) if live_process(pid) else None)
        deadline = time.monotonic() + 2
        while live_process(pid) and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertFalse(live_process(pid), f"Owned ordinary child {pid} survived timeout")

    @unittest.skipUnless(os.name == "posix", "POSIX process-group acceptance")
    def test_timeout_terminates_owned_process_group(self):
        self.check_timeout_child("sleep-child")

    @unittest.skipUnless(os.name == "posix", "POSIX pipe lifetime acceptance")
    def test_exited_parent_cannot_leave_child_holding_pipes(self):
        self.check_timeout_child("pipe-child")

    @unittest.skipUnless(os.name == "posix", "POSIX signal acceptance")
    def test_interruption_terminates_owned_process_group(self):
        pid_file = self.root / "interrupt-child.pid"
        task_file = self.root / "interrupt-task.txt"
        task_file.write_text(json.dumps({"mode":"sleep-child", "pid_file":str(pid_file)}), encoding="utf-8")
        process = subprocess.Popen([sys.executable, str(WRAPPER), "--config", str(self.config),
                                    "--cwd", str(self.cwd), "--task-file", str(task_file)],
                                   text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 4
            while not pid_file.exists() and process.poll() is None and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(pid_file.exists(), "Fixture did not reach the child-running state")
            child_pid = int(pid_file.read_text())
            self.addCleanup(lambda: os.kill(child_pid, signal.SIGKILL) if live_process(child_pid) else None)
            process.send_signal(signal.SIGINT)
            stdout, stderr = process.communicate(timeout=8)
            self.assertEqual(process.returncode, 7, (stdout, stderr))
            value = json.loads(stdout)
            self.assertEqual(value["wrapper_exit_code"], 7)
            self.assertFalse(value["harness_completed"])
            self.assertFalse(live_process(child_pid), "Owned ordinary child survived interruption")
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()

    def test_log_permissions(self):
        value = self.invoke()
        directory = Path(value["log_dir"])
        self.assertTrue(directory.is_dir())
        if os.name == "posix":
            self.assertEqual(directory.stat().st_mode & 0o077, 0)
            for path in directory.rglob("*"):
                self.assertEqual(path.stat().st_mode & 0o077, 0, str(path))


_OMIT = object()


class ProtocolParserTests(unittest.TestCase):
    """Direct final-field checks; no Harness process and no model API."""

    def stream(self, durable_reason, *, final_reason=_OMIT,
               final_session_id=_OMIT, final_text="done"):
        parser = run_dsh.ProtocolParser(None, None)
        for event in (
                {"type":"session", "sessionId":"session-1", "cwd":os.getcwd()},
                {"type":"status", "phase":"turn_start", "turn":0},
                {"type":"text", "text":final_text},
                {"type":"status", "phase":"turn_end", "turn":0, "reason":durable_reason}):
            parser.feed(json.dumps(event))
        final_event = {"type":"final", "text":final_text}
        if final_reason is not _OMIT:
            final_event["reason"] = final_reason
        if final_session_id is not _OMIT:
            final_event["sessionId"] = final_session_id
        parser.feed(json.dumps(final_event))
        return parser

    def test_every_installed_reason_variant_is_accepted(self):
        reasons = (
            {"kind": "completed"},
            {"kind": "blocked"},
            {"kind": "max-tokens"},
            {"kind": "interrupted"},
            {"kind": "forked"},
            {"kind": "aborted", "reason": {"kind": "user"}},
            {"kind": "aborted", "reason": {"kind": "parent"}},
            {"kind": "aborted", "reason": {"kind": "hook", "reason": "private detail"}},
            {"kind": "aborted", "reason": {"kind": "disposed"}},
            {"kind": "aborted", "reason": {"kind": "legacy"}},
            {"kind": "error", "error": {"message": "private detail", "code": "SERVER"}},
            {"kind": "error", "error": {"message": "private detail", "code": "UNKNOWN",
                                        "status": 500, "providerRetryAfterMs": 1250,
                                        "requestId": "req-1", "offloadImages": 2}},
        )
        for reason in reasons:
            with self.subTest(kind=reason["kind"],
                              detail=reason.get("reason", reason.get("error"))):
                parser = self.stream(reason, final_reason=reason,
                                     final_session_id="session-1")
                self.assertIsNone(parser.error, parser.error)
                if reason["kind"] == "completed":
                    self.assertIsNone(parser.finish(0))
                else:
                    self.assertIsNotNone(parser.finish(1))

    def test_malformed_final_reason_structures_are_rejected(self):
        aborted = {"kind": "aborted", "reason": {"kind": "user"}}
        failed = {"kind": "error", "error": {"message": "durable", "code": "SERVER"}}
        cases = (
            ({"kind": "completed"}, None),
            ({"kind": "completed"}, "completed"),
            ({"kind": "completed"}, []),
            ({"kind": "completed"}, {"kind": []}),
            ({"kind": "completed"}, {"kind": "bogus"}),
            ({"kind": "completed"}, {"kind": "cancelled"}),
            ({"kind": "completed"}, {"kind": "stopped"}),
            (aborted, {"kind": "aborted"}),
            (aborted, {"kind": "aborted", "reason": "user"}),
            (aborted, {"kind": "aborted", "reason": {"kind": "unknown"}}),
            (aborted, {"kind": "aborted", "reason": {"kind": "hook"}}),
            (aborted, {"kind": "aborted", "reason": {"kind": "hook", "reason": 5}}),
            (failed, {"kind": "error"}),
            (failed, {"kind": "error", "error": None}),
            (failed, {"kind": "error", "error": {}}),
            (failed, {"kind": "error", "error": {"message": "private"}}),
            (failed, {"kind": "error", "error": {"code": "SERVER"}}),
            (failed, {"kind": "error", "error": {"message": 1, "code": "SERVER"}}),
            (failed, {"kind": "error", "error": {"message": "private", "code": 1}}),
            (failed, {"kind": "error", "error": {"message": "private", "code": "SERVER",
                                                 "status": "500"}}),
            (failed, {"kind": "error", "error": {"message": "private", "code": "SERVER",
                                                 "providerRetryAfterMs": True}}),
            (failed, {"kind": "error", "error": {"message": "private", "code": "SERVER",
                                                 "requestId": 5}}),
            (failed, {"kind": "error", "error": {"message": "private", "code": "SERVER",
                                                 "offloadImages": "2"}}),
        )
        for durable, final_reason in cases:
            with self.subTest(final_reason=final_reason):
                parser = self.stream(durable, final_reason=final_reason,
                                     final_session_id="session-1")
                self.assertIsNotNone(parser.error)
                self.assertEqual(parser.error["category"], "protocol")
                self.assertEqual(parser.error["code"], "TURN_REASON_INVALID")

    def test_final_reason_kind_must_match_durable_turn_end(self):
        cases = (
            ({"kind": "completed"},
             {"kind": "aborted", "reason": {"kind": "user"}}),
            ({"kind": "aborted", "reason": {"kind": "user"}},
             {"kind": "completed"}),
            ({"kind": "error", "error": {"message": "private", "code": "SERVER"}},
             {"kind": "max-tokens"}),
        )
        for durable, final_reason in cases:
            with self.subTest(durable=durable, final=final_reason):
                parser = self.stream(durable, final_reason=final_reason,
                                     final_session_id="session-1")
                self.assertIsNotNone(parser.error)
                self.assertEqual(parser.error["category"], "protocol")
                self.assertEqual(parser.error["code"], "TURN_REASON_MISMATCH")
                self.assertEqual(parser.turn_end["reason"]["kind"], durable["kind"])
                self.assertIsNotNone(parser.finish(1))

    def test_failed_turn_remains_failed_with_matching_final_reason(self):
        failures = (
            {"kind": "error", "error": {"message": "private", "code": "SERVER"}},
            {"kind": "aborted", "reason": {"kind": "user"}},
        )
        for reason in failures:
            with self.subTest(kind=reason["kind"]):
                parser = self.stream(reason, final_reason=reason,
                                     final_session_id="session-1")
                self.assertIsNone(parser.error, parser.error)
                self.assertEqual(parser.turn_end["reason"]["kind"], reason["kind"])
                self.assertIsNotNone(parser.turn_error)
                # A matching final must not make the failed turn successful,
                # even if the process were to exit zero.
                self.assertIsNotNone(parser.finish(0))

    def test_final_does_not_compare_raw_error_text(self):
        durable = {"kind": "error", "error": {"message": "truncated prefix ...",
                                               "code": "SERVER", "status": 500}}
        final_reason = {"kind": "error", "error": {
            "message": "full private provider text that is not compared",
            "code": "SERVER", "status": 500}}
        parser = self.stream(durable, final_reason=final_reason,
                             final_session_id="session-1")
        self.assertIsNone(parser.error, parser.error)
        self.assertEqual(parser.turn_end["reason"]["kind"], "error")
        self.assertIsNotNone(parser.finish(1))

    def test_final_session_identity_and_optional_field_presence(self):
        parser = self.stream({"kind": "completed"}, final_session_id="session-1")
        self.assertIsNone(parser.error, parser.error)

        for invalid in ("", "   ", 42, None, "\ud800", "bad\x00id"):
            with self.subTest(invalid=invalid):
                parser = self.stream({"kind": "completed"},
                                     final_session_id=invalid)
                self.assertIsNotNone(parser.error)
                self.assertEqual(parser.error["code"], "SESSION_ID_INVALID")

        parser = self.stream({"kind": "completed"},
                             final_session_id="other-session")
        self.assertEqual(parser.error["code"], "SESSION_ID_MISMATCH")

        # Old finals omitted both fields. Each new field is independently
        # optional so a field-absent or partially field-populated stream still
        # parses without weakening any present-field validation.
        absent = self.stream({"kind": "completed"})
        self.assertIsNone(absent.error, absent.error)
        self.assertIsNone(absent.finish(0))
        session_only = self.stream({"kind": "completed"},
                                   final_session_id="session-1")
        self.assertIsNone(session_only.error, session_only.error)
        self.assertIsNone(session_only.finish(0))
        reason_only = self.stream({"kind": "completed"},
                                  final_reason={"kind": "completed"})
        self.assertIsNone(reason_only.error, reason_only.error)
        self.assertIsNone(reason_only.finish(0))


@unittest.skipUnless(OFFICIAL_CONFIG, "set CODEX_DSH_OFFICIAL_CONFIG for installed Harness checks")
class OfficialCompositionTests(unittest.TestCase):
    """Run installed components with synthetic inputs, without a provider request."""

    def test_installed_json_projector_feeds_wrapper(self):
        settings = json.loads(Path(OFFICIAL_CONFIG).read_text(encoding="utf-8"))
        node, entry = settings["dsh_command"]
        # Resolve relative to the chosen CLI, including a hoisted npm install.
        script = r"""
import { createRequire } from 'node:module'
import { readdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { pathToFileURL } from 'node:url'
const manifest = createRequire(process.argv[1]).resolve('@deepseek-ai/dsh-headless/package.json')
const lib = join(dirname(manifest), 'lib')
const chunks = readdirSync(lib).filter(file => /^json-stream-.*\.js$/.test(file))
if (chunks.length !== 1) throw new Error('Check the installed headless JSON projector layout')
const bundle = await import(pathToFileURL(join(lib, chunks[0])))
const project = Object.values(bundle).find(fn => fn.name === 'projectJsonRun')
const agent = {id: 'projector-test', session: {}}
let listener
const ctx = {on(name, fn) { listener = fn; return () => {} }}
const projection = project(ctx, agent, process.stdout)
const emit = (type, data) => listener(agent.session, {type, data, surfaceOp: 'append'})
const reason = {kind: 'completed'}
emit('turn/start', {turn: 0})
emit('step/start', {turn: 0, step: 0})
emit('assistant/message', {usage: {inputTokens: 5, outputTokens: 2},
  message: {content: [{type: 'text', text: 'done'}]}})
emit('tool/call', {callId: 'sample', name: 'read_file', arguments: '{}'})
emit('tool/result', {error: {code: 'FIXTURE', message: 'omit-private-data'},
  message: {toolCallId: 'sample', isError: true, content: [{type: 'text', text: 'omit-tool-output'}]}})
emit('step/end', {turn: 0, step: 0})
emit('turn/end', {turn: 0, reason})
projection.finish('done', reason)
projection.dispose()
"""
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run(
                [node, "--input-type=module", "-e", script, entry], cwd=cwd,
                env={"HOME": cwd, "PATH": os.defpath}, text=True, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr[:500])
            parser = run_dsh.ProtocolParser("projector-test", cwd)
            summaries = [parser.feed(line) for line in result.stdout.splitlines()]
        self.assertIn('"usage"', result.stdout)
        self.assertIn('omit-private-data', result.stdout)
        self.assertIsNone(parser.finish(0))
        self.assertEqual(parser.answer, "done")
        self.assertEqual([err["tool"] for err in parser.tool_errors], ["read_file"])
        self.assertNotIn("omit-", json.dumps([summaries, parser.tool_errors]))

    def test_real_official_patch_order_and_no_persistence(self):
        settings = json.loads(Path(OFFICIAL_CONFIG).read_text(encoding="utf-8"))
        command = settings["dsh_command"]
        with tempfile.TemporaryDirectory(prefix="codex-dsh-official-compose-") as temporary:
            root = Path(temporary)
            env = dict(os.environ, DSH_HOME=str(root / "home"))
            # Initialization is restricted to this new temporary Harness home.
            initialized = subprocess.run([*command, "--profile", "compose-test", "--from-default-profile", "headless", "--dump-config"],
                                         env=env, cwd=root, text=True, capture_output=True, timeout=30)
            self.assertEqual(initialized.returncode, 0, initialized.stderr[:500])
            profile = root / "home" / "profiles" / "compose-test"
            patch_paths = []
            for index, effort in enumerate(("low", "high", "max")):
                patch = root / f"{index}.yml"
                patch.write_text("- id: agent-default-model\n  config:\n    provider: " + OFFICIAL_PROVIDER + "\n    model: " + OFFICIAL_MODEL + "\n    reasoningEffort: " + effort + "\n", encoding="utf-8")
                patch_paths.append(patch)
            before = snapshot(profile)
            # Each complete config replaces the preceding config for that row.
            for chosen in (patch_paths[:1], patch_paths[:2], patch_paths, list(reversed(patch_paths))):
                args = [*command, "--profile", "compose-test"]
                for path in chosen:
                    args.extend(("--patch", str(path)))
                result = subprocess.run([*args, "--dump-config"], env=env, cwd=root,
                                        text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr[:500])
                expected_effort = chosen[-1].read_text().split("reasoningEffort: ", 1)[1].strip()
                # Narrow evidence: model selection from official dump, not runtime API evidence.
                import re
                match = re.search(r"(?m)^([ ]*)- id: agent-default-model\s*$([\s\S]*?)(?=^\1- id:|\Z)", result.stdout)
                self.assertIsNotNone(match, result.stdout[:500])
                row = match.group(2)
                self.assertIn("provider: " + OFFICIAL_PROVIDER, row)
                self.assertIn("model: " + OFFICIAL_MODEL, row)
                self.assertIn("reasoningEffort: " + expected_effort, row)
                self.assertEqual(snapshot(profile), before)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--official-config")
    options, remaining = parser.parse_known_args()
    OFFICIAL_CONFIG = options.official_config
    # The decorator above runs at import time; activate its lane explicitly here.
    OfficialCompositionTests.__unittest_skip__ = not bool(OFFICIAL_CONFIG)
    unittest.main(argv=[sys.argv[0], *remaining])
