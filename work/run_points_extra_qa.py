"""Verify a supplemental exercise through internal app input."""
import hashlib
import json
import subprocess
import sys
import time

from run_map_qa import APP, request_close


def run(supplement="points-extra"):
    suffix = 'minimum' if '--minimum' in sys.argv else 'normal'
    tracked = [*APP.glob('assets/examples/**/*.glb'), *APP.glob('assets/examples/**/data.json'),
               *APP.glob('模型/*.json'), *APP.glob('模型/course/*.json'), *APP.glob('assets/course_scenes/*.json'),
               *APP.glob('assets/course_sources/*-clean.png')]
    def hashes():
        return {str(p.relative_to(APP)): hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
    before = hashes()
    log = APP / 'qa' / f'{supplement}-{suffix}.log'
    started = time.time()
    record = {}
    try:
        with (APP / 'qa' / f'{supplement}-{suffix}-stdout.log').open('w', encoding='utf8') as output:
            process = subprocess.Popen(
                [str(APP / 'runtime/godot.exe'), '--path', str(APP), '--audio-driver', 'Dummy',
                 '--position', '-6000,-6000', '--log-file', str(log), '--', '--qa', '--qa-beginner',
                 '--' + supplement, *(['--minimum'] if suffix == 'minimum' else [])],
                cwd=APP, stdout=output, stderr=output, creationflags=0x08000000)
            record['pid'] = process.pid
            try:
                code = process.wait(timeout=140)
                record.update(exit_code=code, normal_exit=code == 0)
            except subprocess.TimeoutExpired:
                request_close(process.pid)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                    record['forced_cleanup'] = True
                raise
        content = log.read_text(encoding='utf8')
        assert code == 0 and 'SCRIPT ERROR' not in content and 'ERROR:' not in content, content[-4500:]
        path = APP / 'qa' / f'{supplement}-{suffix}.json'
        assert path.stat().st_mtime >= started
        data = json.loads(path.read_text(encoding='utf8'))
        failed = [c for c in data['checks'] if not c['passed']]
        print(json.dumps({'size': suffix, 'checks': len(data['checks']), 'pictures': len(data['pictures']),
                          'failures': failed}, ensure_ascii=False), flush=True)
        assert not failed, failed
        assert before == hashes()
    finally:
        record['source_assets_unchanged'] = before == hashes()
        (APP / 'qa' / f'{supplement}-{suffix}-process.json').write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    run()
