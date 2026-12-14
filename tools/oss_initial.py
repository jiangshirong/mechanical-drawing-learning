"""Create only the initial, signed, public manifest. Never overwrite a release."""

import argparse
import base64
import getpass
import json
import os
from pathlib import Path

from oss_release import (
    BUCKET,
    ENDPOINT,
    PREFIX,
    digest,
    encode,
    hashes,
    padding,
    serialization,
)


def initial(store):
    key = serialization.load_pem_private_key((store / "private.pem").read_bytes(), None)
    baseline = json.loads((store / "baseline.json").read_bytes())
    cfg = baseline["config"]
    public = serialization.load_pem_public_key(cfg["public"].encode())
    if cfg["base"] != digest(encode([cfg["public"], baseline["files"]])):
        raise ValueError("Invalid local baseline")
    message = f"{cfg['base']}:0:0:{digest(b'')}"
    signature = key.sign(message.encode(), padding.PKCS1v15(), hashes.SHA256())
    public.verify(signature, message.encode(), padding.PKCS1v15(), hashes.SHA256())
    body = encode(dict(message=message, signature=base64.b64encode(signature).decode()))
    return PREFIX + cfg["base"] + "/latest.json", body


def publish(store):
    import requests, oss2

    path, body = initial(store)
    url = f"https://{BUCKET}.oss-cn-guangzhou.aliyuncs.com/{path}"
    old = requests.get(url, timeout=15, allow_redirects=False)
    if old.status_code == 200 and old.content == body:
        print("Already verified", url)
        return
    if old.status_code not in (403, 404):
        raise RuntimeError("Unexpected existing manifest or HTTP status")
    creds = [
        os.environ.get(name) or getpass.getpass(name + " : ")
        for name in ("OSS_ACCESS_KEY_ID", "OSS_ACCESS_KEY_SECRET")
    ]
    bucket = oss2.Bucket(oss2.AuthV4(*creds), ENDPOINT, BUCKET, region="cn-guangzhou")
    bucket.put_object(
        path,
        body,
        headers={
            "x-oss-forbid-overwrite": "true",
            "Cache-Control": "no-store",
            "Content-Type": "application/json",
            "x-oss-object-acl": "public-read",
        },
    )
    check = requests.get(url, timeout=20, allow_redirects=False)
    if check.status_code != 200 or check.content != body:
        raise ValueError("Public manifest readback failed")
    print("Verified", url, check.status_code, len(body))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", required=True, type=Path)
    args = parser.parse_args()
    publish(args.store)
