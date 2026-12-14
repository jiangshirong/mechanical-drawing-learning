"""Run the construction review at both viewport sizes using internal input only."""
import hashlib
import json
import time
from pathlib import Path

from run_map_qa import APP, RECORDS, launch


def formal_saves():
    user = Path.home() / 'AppData/Roaming/Godot/app_userdata/机械制图学习'
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in user.glob('*.json') if not p.name.startswith('qa')}


def main():
    before = formal_saves()
    try:
        for label in ['normal', 'minimum']:
            start = time.time()
            launch('--qa-beginner', 115, ('--construction-audit',) + (('--minimum',) if label == 'minimum' else ()))
            log = (APP / 'runtime/latest-run.log').read_text(encoding='utf8')
            (APP / f'qa/construction-audit-{label}.log').write_text(log, encoding='utf8')
            assert 'SCRIPT ERROR' not in log and 'ERROR:' not in log, log
            report = APP / f'qa/construction-audit-{label}.json'
            assert report.stat().st_mtime >= start, f'Stale report: {report}'
            data = json.loads(report.read_text(encoding='utf8'))
            failures = [c for c in data['checks'] if not c['passed']]
            print(json.dumps({'window': label, 'checks': len(data['checks']),
                              'pictures': len(data['pictures']), 'failures': failures}, ensure_ascii=False), flush=True)
            assert not failures, failures
    finally:
        unchanged = before == formal_saves()
        (APP / 'qa/construction-audit-process.json').write_text(json.dumps({
            'runs': RECORDS, 'formal_saves_unchanged': unchanged}, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
