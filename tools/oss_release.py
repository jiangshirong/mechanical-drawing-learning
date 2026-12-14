"""Build cumulative, signed Godot overlays for a prepared Windows release."""
import argparse, base64, hashlib, json, os, re, zipfile
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

BUCKET = 'jixiezhitu-rongyiguanghai-zoue'
PREFIX = 'updates/windows/'
ENDPOINT = 'https://oss-cn-guangzhou.aliyuncs.com'
CONFIG = 'release.json'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()

def inventory(root):
    result = {}
    compact = (root/'.compact').is_file()
    for file in sorted(root.rglob('*')):
        rel = file.relative_to(root)
        if compact and file.suffix in {'.import','.ctex','.scn','.tres'} and (
                rel.as_posix().startswith(('assets/','.godot/imported/')) or rel.as_posix()=='system_font.tres'):
            if file.is_symlink() or not file.is_file():
                raise ValueError(rel)
            result[rel.as_posix()] = digest(file.read_bytes())
            continue
        if rel.parts[0] in {'addons', 'runtime', 'qa', '.godot'} or rel.as_posix().startswith('assets/fonts/'):
            continue
        if file.name == CONFIG or file.suffix not in {'.gd','.tscn','.gdshader','.json','.png','.svg','.glb','.godot','.cmd'}:
            continue
        if file.is_symlink() or not file.is_file():
            raise ValueError(rel)
        data = file.read_bytes()
        result[rel.as_posix()] = digest(data)
        if file.suffix in {'.png','.svg','.glb'}:
            meta = Path(str(file)+'.import')
            paths = re.findall(r'^path="res://(\.godot/imported/[^/"]+)"$',meta.read_text('utf-8'),re.M)
            if len(paths)!=1:
                raise ValueError('Unsupported import: '+str(rel))
            imported = root/paths[0]
            checksum = imported.with_suffix('.md5').read_text('utf-8')
            binary = imported.read_bytes()
            for kind, content in [('source',data),('dest',binary)]:
                if f'{kind}_md5="{hashlib.md5(content).hexdigest()}"' not in checksum:
                    raise ValueError('Reimport before packaging: '+str(rel))
            result[rel.as_posix()+'.import'] = digest(meta.read_bytes())
            result[paths[0]] = digest(binary)
    if not {'project.godot','oss_update.gd','main.gd'} <= result.keys() or 'OssUpdate=' not in (root/'project.godot').read_text('utf-8'):
        raise ValueError('Expected a prepared Godot project')
    return result

def build(root, output, key, version):
    files = inventory(root)
    public = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    baseline = output/'baseline.json'
    if version == 0:
        config = dict(base=digest(encode([public,files])), public=public)
        if baseline.exists() or (root/CONFIG).exists():
            raise ValueError('Baseline already exists')
        baseline.write_bytes(encode(dict(config=config, files=files)))
        (root/CONFIG).write_bytes(encode(config))
        return
    original = json.loads(baseline.read_bytes())
    config, old = original['config'], original['files']
    if public != config['public'] or not 0 < version <= 2147483647:
        raise ValueError('Invalid signing key or version')
    changed = sorted(p for p in files if files[p] != old.get(p))
    if old.keys()-files.keys() or any(p in {'oss_update.gd','project.godot'} or p.endswith('.cmd') for p in changed):
        raise ValueError('Removed files or changed bootstrap require a new full release')
    folder = output/str(version)
    folder.mkdir()
    temp = folder/'patch.zip'
    with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in changed:
            data = (root/p).read_bytes()
            if digest(data) != files[p]:
                raise ValueError('Changed while building: '+p)
            z.writestr(p,data)
        if not changed:
            z.writestr('patch-empty.txt',b'')
    sha = digest(temp.read_bytes())
    size = temp.stat().st_size
    if size > 256*1024**2:
        raise ValueError('Patch too large')
    temp.rename(folder/(sha+'.zip'))
    message = f"{config['base']}:{version}:{size}:{sha}"
    signature = key.sign(message.encode(),padding.PKCS1v15(),hashes.SHA256())
    (folder/'latest.json').write_bytes(encode(dict(message=message, signature=base64.b64encode(signature).decode())))
    print(len(changed),'files,',size,'bytes',folder)

def publish(folder, key):
    import oss2
    import requests
    manifest = (folder/'latest.json').read_bytes()
    obj = json.loads(manifest)
    key.public_key().verify(base64.b64decode(obj['signature']),obj['message'].encode(),padding.PKCS1v15(),hashes.SHA256())
    base, version, size, sha = obj['message'].split(':')
    data = (folder/(sha+'.zip')).read_bytes()
    if digest(data)!=sha or len(data)!=int(size):
        raise ValueError('Invalid package')
    import getpass
    creds = [os.environ.get(name) or getpass.getpass(name+' : ') for name in ('OSS_ACCESS_KEY_ID','OSS_ACCESS_KEY_SECRET')]
    auth = oss2.AuthV4(*creds)
    bucket = oss2.Bucket(auth, ENDPOINT, BUCKET, region='cn-guangzhou')
    prefix = PREFIX+base+'/'
    url = 'https://'+BUCKET+'.oss-cn-guangzhou.aliyuncs.com/'+prefix
    previous = requests.get(url+'latest.json',timeout=20,allow_redirects=False)
    if previous.status_code == 200:
        prior = previous.json()
        key.public_key().verify(base64.b64decode(prior['signature']),prior['message'].encode(),padding.PKCS1v15(),hashes.SHA256())
        if prior['message'].split(':')[0] != base or int(prior['message'].split(':')[1]) >= int(version):
            raise ValueError('Version must increase')
    elif previous.status_code not in (403,404):
        previous.raise_for_status()
        raise ValueError('Unexpected response')
    for name, body, cache in [(sha+'.zip',data,'public, max-age=31536000, immutable'),('latest.json',manifest,'no-store')]:
        headers = {'Cache-Control':cache,'x-oss-object-acl':'public-read'}
        if name=='latest.json':
            if previous.status_code==200:
                # OSS PutObject rejects If-Match. Recheck immediately before
                # replacement. Publishers must serialize jobs per baseline.
                fresh = requests.get(url+name,timeout=20,allow_redirects=False)
                if fresh.status_code != 200 or fresh.content != previous.content:
                    raise ValueError('Manifest changed during upload')
            else:
                headers['x-oss-forbid-overwrite']='true'
        bucket.put_object(prefix+name,body,headers=headers)
        check = requests.get(url+name,timeout=60,allow_redirects=False)
        if check.status_code!=200 or check.content!=body:
            raise ValueError('Anonymous verification failed: '+name)
        print('Verified',url+name)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['keygen','baseline','build','publish'])
    parser.add_argument('path',type=Path,nargs='?')
    parser.add_argument('--version',type=int)
    parser.add_argument('--store',type=Path,default=Path.home()/'.mechanical-drawing-release')
    args=parser.parse_args()
    store=args.store.resolve()
    if store.is_relative_to(Path(__file__).resolve().parents[1]) or (args.path and store.is_relative_to(args.path.resolve())):
        parser.error('Keep private keys outside the project')
    store.mkdir(mode=0o700,parents=True,exist_ok=True)
    pem=store/'private.pem'
    if args.action=='keygen':
        with pem.open('xb') as f:
            f.write(rsa.generate_private_key(public_exponent=65537,key_size=3072).private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    else:
        key=serialization.load_pem_private_key(pem.read_bytes(),password=None)
        if args.action!='baseline' and not args.version:
            parser.error('--version required')
        if args.action=='publish':
            publish(store/str(args.version),key)
        elif args.path:
            build(args.path,store,key,0 if args.action=='baseline' else args.version)
        else:
            parser.error('project directory required')
