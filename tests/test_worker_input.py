"""Controller I/O regression with a real child; no isolation/Metal pass implied."""

import hashlib
import json
import subprocess
import sys

from math_reels.isolation import NativeIsolation


def test_large_input_reaches_a_slow_starting_child_after_supervisor_poll(tmp_path, monkeypatch):
    import math_reels.isolation as module

    real_popen = subprocess.Popen

    def controller_fixture(argv, **kwargs):
        assert argv[:2] == ["/usr/bin/sandbox-exec", "-f"]
        # This unit fixture deliberately replaces only the OS wrapper. Actual
        # deny/allow qualification remains a separate native suite.
        return real_popen(argv[3:], **kwargs)

    monkeypatch.setattr(module.subprocess, "Popen", controller_fixture)
    monkeypatch.setattr(module.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(module.shutil, "which", lambda name: "/usr/bin/sandbox-exec")
    monkeypatch.setattr(NativeIsolation, "available", lambda self: True)
    payload = b'{"large_lesson":"' + b"0123456789abcdef" * 32768 + b'"}'
    code = "import hashlib,json,sys,time; time.sleep(.7); data=sys.stdin.buffer.read(); print(json.dumps({'bytes':len(data),'hash':hashlib.sha256(data).hexdigest()}))"
    result = NativeIsolation(tmp_path / "state").run(
        [sys.executable, "-c", code], tmp_path / "attempt", stdin=payload, timeout=3
    )
    assert result["returncode"] == 0
    assert json.loads(result["stdout"]) == {
        "bytes": len(payload),
        "hash": hashlib.sha256(payload).hexdigest(),
    }



def test_worker_leaves_no_compiled_python_in_the_attempt(tmp_path, monkeypatch):
    import math_reels.isolation as module

    real_popen = subprocess.Popen
    monkeypatch.setattr(module.subprocess, "Popen", lambda argv, **kw: real_popen(argv[3:], **kw))
    monkeypatch.setattr(module.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(module.shutil, "which", lambda name: "/usr/bin/sandbox-exec")
    monkeypatch.setattr(NativeIsolation, "available", lambda self: True)
    attempt = tmp_path / "attempt"
    attempt.mkdir()
    (attempt / "attempt_module.py").write_text("VALUE = 4\n")
    code = "import sys; sys.path.insert(0, '.'); import attempt_module, sympy; print(attempt_module.VALUE)"
    result = NativeIsolation(tmp_path / "state").run([sys.executable, "-c", code], attempt)
    assert result["returncode"] == 0, result["stderr"]
    assert result["stdout"].strip() == "4"
    assert list(attempt.rglob("*.pyc")) == []
