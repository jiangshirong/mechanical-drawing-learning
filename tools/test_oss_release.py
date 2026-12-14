from pathlib import Path
import json, shutil, subprocess, tempfile, sys, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from contextlib import contextmanager

live = sys.argv[1:] == ['--live']
credentials = {name:os.environ.pop(name,None) for name in ('OSS_ACCESS_KEY_ID','OSS_ACCESS_KEY_SECRET')}
@contextmanager
def transport(root, store):
    if not live:
        with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(store))) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            updater=root/'oss_update.gd'
            code=updater.read_text('utf-8')
            updater.write_text(code.replace(next(s for s in code.splitlines() if s.startswith('const URL')),f'const URL := "http://127.0.0.1:{server.server_port}/"'),encoding='utf-8')
            try:
                yield lambda v,base: shutil.copytree(store/v,store/base,dirs_exist_ok=True)
            finally:
                server.shutdown()
        return
    import oss2, getpass
    from oss_release import publish, serialization, ENDPOINT, BUCKET, PREFIX
    creds = {name:value or getpass.getpass(name+': ') for name,value in credentials.items()}
    bucket = oss2.Bucket(oss2.AuthV4(*creds.values()),ENDPOINT,BUCKET,region='cn-guangzhou')
    keys = set()
    def upload(v,base):
        assert base == json.loads((root/'release.json').read_bytes())['base']
        key=serialization.load_pem_private_key((store/'private.pem').read_bytes(),password=None)
        prefix=PREFIX+base+'/'
        print('Isolated test prefix:',prefix,flush=True)
        keys.update(prefix+p.name for p in (store/v).iterdir())
        os.environ.update(creds)
        try:
            publish(store/v,key)
        finally:
            for name in creds:
                os.environ.pop(name,None)
    try:
        yield upload
    finally:
        for name in sorted(keys,reverse=True):
            try:
                print('Cleanup',name,bucket.delete_object(name).status)
            except oss2.exceptions.OssError as error:
                print('Cleanup failed',name,error.status,error.code)

source=Path(__file__).resolve().parents[1]/'机械制图学习'
engine=source/'runtime/godot.exe'
tool=Path(__file__).with_name('oss_release.py')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'project'
    root.mkdir()
    shutil.copytree(source/'assets/icons',root/'assets/icons')
    shutil.copytree(source/'assets/fonts',root/'assets/fonts')
    (root/'.godot/imported').mkdir(parents=True)
    for pattern in ('*.svg*.ctex','*.svg*.md5','msyh*.fontdata'):
        for icon in (source/'.godot/imported').glob(pattern):
            shutil.copy(icon,root/'.godot/imported')
    store=Path(tmp)/'sign'
    def release(*args):
        subprocess.run([sys.executable,tool,*args,'--store',store],check=True)
    def run():
        proc=subprocess.run([engine,'--headless','--path',root,'--quit-after','5000','--log-file',root/'test.log'],env=dict(os.environ,APPDATA=tmp),timeout=35,stdout=subprocess.DEVNULL)
        log=(root/'test.log').read_text('utf-8')
        print(log[:1600])
        assert proc.returncode==0 and 'ERROR:' not in log
        return log
    for name in ['oss_update.gd','update_panel.gd','ui_style.gd']:
        shutil.copy(source/name,root)
    (root/'project.godot').write_text('''config_version=5
[application]
config/name="PatchQA"
run/main_scene="res://main.tscn"
[autoload]
OssUpdate="*res://oss_update.gd"
''')
    (root/'main.tscn').write_text('''[gd_scene load_steps=2 format=3]
[ext_resource type="Script" path="res://main.gd" id="1"]
[node name="Test" type="Control"]
script = ExtResource("1")
''')
    def change(version):
        (root/'课程.json').write_text(str(version))
        (root/'main.gd').write_text('''extends Control
func _ready():
	var panel = preload("res://update_panel.gd").new()
	add_child(panel)
	panel.present()
	print("PATH=",OS.get_user_data_dir())
	print("RESULT=",OssUpdate.current,"/",FileAccess.get_file_as_string("res://课程.json"),"/",VERSION)
	if FileAccess.file_exists("res://download.flag"):
		panel.find_child("Update",true,false).pressed.emit()
		while OssUpdate.busy:
			await get_tree().process_frame
		print("PENDING=",OssUpdate.pending," ",OssUpdate.status)
	get_tree().quit()
'''.replace('VERSION',str(version)),encoding='utf-8')
    change(0)
    release('keygen')
    with transport(root,store) as upload:
        release('baseline',root)
        log=run()
        path=Path(log.split('PATH=')[1].splitlines()[0])
        assert path.is_relative_to(tmp)
        folder=path/'updates'/json.loads((root/'release.json').read_bytes())['base']
        folder.mkdir(parents=True)
        for v in ['1','3']:
            change(v)
            release('build',root,'--version',v)
            change(0)
            upload(v,folder.name)
            flag=root/'download.flag'
            flag.touch()
            assert 'PENDING=true' in run()
            log=run()
            assert 'RESULT='+ '/'.join([v]*3) in log and '已是最新版本' in log
            flag.unlink()
    (folder/'3.zip').write_bytes(b'bad')
    assert 'RESULT=1/1/1' in run()
    p=folder/'1.json'
    p.write_bytes(p.read_bytes().replace(b':1:',b':2:'))
    p.rename(folder/'2.json')
    (folder/'1.zip').rename(folder/'2.zip')
    assert 'RESULT=0/0/0' in run()
