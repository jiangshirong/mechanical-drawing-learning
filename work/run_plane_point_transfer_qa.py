"""Scoped plane lecture acceptance: isolated saves, owned processes, real renders."""
import hashlib,json,time
from pathlib import Path
import run_map_qa as qa

user=Path.home()/'AppData/Roaming/Godot/app_userdata/机械制图学习'
def formal():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in user.glob('*.json') if not p.name.startswith('qa')}
before=formal();started=time.time();counts={}
try:
    for flag,extra,report in [('--qa-plane-lessons',(),'plane-normal.json'),('--qa-plane-lessons',('--qa-plane-minimum',),'plane-minimum.json'),('--qa-plane-reopen',(),'plane-reopen.json')]:
        qa.launch(flag,240,extra)
        log=(qa.APP/'runtime/latest-run.log').read_text(encoding='utf8')
        assert 'SCRIPT ERROR' not in log and 'ERROR:' not in log,log
        counts[report]=qa.report(report,started)
        print(report,counts[report],flush=True)
finally:
    after=formal()
    (qa.APP/'qa/plane-point-transfer-delivery.json').write_text(json.dumps(dict(checks=counts,processes=qa.RECORDS,formal_saves_unchanged=before==after,system_mouse_moved=False,native_fullscreen_verified=False),ensure_ascii=False,indent=2),encoding='utf8')
    assert before==after,'formal saves changed'
