"""Opt-in real host controls; disposable canaries only, no model inference."""
import json
import subprocess
import sys
import threading
from pathlib import Path

from math_reels.config import Config
from math_reels.errors import ReelError
from math_reels.io import write_json
from math_reels.isolation import NativeIsolation
from math_reels.supervision import JobGuard

ROOT = Path(__file__).resolve().parents[1]
state = ROOT / 'state'
isolation = NativeIsolation(state)
base = state / 'security' / 'runtime-controls'
base.mkdir(parents=True, exist_ok=True)
results = {}
executions = {}

for mode in ['timeout', 'cancel']:
    work = base / mode
    work.mkdir(exist_ok=True)
    cancel = work / 'cancel.requested'
    cancel.unlink(missing_ok=True)
    isolation.guard = JobGuard(work, Config(min_free_bytes=0), 0)
    code = "import subprocess,sys,time,pathlib; p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']); pathlib.Path('child.pid').write_text(str(p.pid)); time.sleep(60)"
    timer = threading.Timer(1.5, cancel.touch) if mode == 'cancel' else None
    if timer:
        timer.start()
    try:
        isolation.run([sys.executable, '-c', code], work, timeout=2 if mode == 'timeout' else 10)
        results[mode] = False
    except ReelError as exc:
        child = int((work/'child.pid').read_text())
        probe = subprocess.run(['/bin/ps','-p',str(child),'-o','stat='], capture_output=True, text=True, check=False)
        stopped = probe.returncode != 0 or probe.stdout.strip().startswith('Z')
        results[mode] = exc.code == ('worker_timeout' if mode == 'timeout' else 'cancelled') and stopped
        executions[mode] = {'code': exc.code, 'descendant_stopped': stopped}
    finally:
        if timer:
            timer.cancel()
            timer.join()
        isolation.guard = None

work = base / 'network'
run = isolation.run([sys.executable,'-c',"import socket; socket.create_connection(('192.0.2.1',9),timeout=2)"],work, timeout=5)
results['outbound_network_denied'] = run['returncode'] != 0 and 'Operation not permitted' in run['stderr']
executions['network'] = run

canary = base / 'tex-outside-canary.txt'
canary.write_text('DISPOSABLE-NEVER-READ-7c47')
work = base / 'tex'
work.mkdir(exist_ok=True)
source = r'\documentclass{article}\begin{document}\newread\r\openin\r=' + str(canary) + r'\relax\ifeof\r\typeout{CANARY-BLOCKED}\else\read\r to\line\typeout{CANARY-LEAK:\line}\fi\end{document}'
(work/'probe.tex').write_text(source)
tex = ROOT/'vendor/tinytex/bin/universal-darwin/latex'
run = isolation.run([str(tex),'-no-shell-escape','-interaction=nonstopmode','probe.tex'], work, reads=[ROOT/'vendor/tinytex'], extra_env={'openin_any':'p','openout_any':'p','shell_escape':'f'}, timeout=20)
results['tex_external_read_denied'] = 'CANARY-BLOCKED' in run['stdout'] and 'DISPOSABLE-NEVER-READ-7c47' not in run['stdout']
executions['tex'] = run
run = isolation.run(['/opt/homebrew/bin/ffmpeg','-nostdin','-hide_banner','-i','http://127.0.0.1:9/canary','-f','null','-'],base/'ffmpeg',timeout=10)
results['ffmpeg_network_denied'] = run['returncode'] != 0 and 'Operation not permitted' in run['stderr']
executions['ffmpeg'] = run
report = {'passed':all(results.values()), 'identity':isolation.identity(), 'checks':results, 'executions':executions}
write_json(ROOT/'evaluation/runs/runtime-controls.json',report)
print(json.dumps({'passed':report['passed'],'checks':results},indent=2))
sys.exit(0 if report['passed'] else 1)
