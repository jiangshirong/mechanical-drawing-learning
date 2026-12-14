import json,sys,time,hashlib
from pathlib import Path
import run_map_qa as qa
suffix='minimum' if '--minimum' in sys.argv else 'normal'
report_suffix=('line-' if '--only-line' in sys.argv else '')+suffix
user=Path.home()/'AppData/Roaming/Godot/app_userdata/机械制图学习'
def saves():return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in user.glob('*.json') if not p.name.startswith('qa')}
before=saves();start=time.time()
try:
 qa.launch('--qa-beginner',300,('--problem-copy',)+(('--minimum',) if suffix=='minimum' else ())+tuple(x for x in ['--skip-line','--only-line'] if x in sys.argv))
 log=(qa.APP/'runtime/latest-run.log').read_text(encoding='utf-8')
 assert 'SCRIPT ERROR' not in log and 'ERROR:' not in log,log[-5000:]
 path=qa.APP/f'qa/problem-copy-{report_suffix}.json';assert path.stat().st_mtime>=start
 d=json.loads(path.read_text(encoding='utf-8'));bad=[c for c in d['checks'] if not c['passed']]
 print(json.dumps(dict(checks=len(d['checks']),pictures=len(d['pictures']),failures=bad),ensure_ascii=False));assert not bad
finally:
 (qa.APP/f'qa/problem-copy-process-{report_suffix}.json').write_text(json.dumps(dict(processes=qa.RECORDS,formal_saves_unchanged=before==saves()),indent=2),encoding='utf-8')
 # Concurrent interactive use may change formal saves. Record it, never restore
 # or overwrite a user's newer file. QA ownership is checked in the game.
