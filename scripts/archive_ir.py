import os,base64,json,gzip
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
def box():return AESGCM(base64.b64decode(os.environ['IR_ARCHIVE_KEY']))
def pack(path,obj):
 iv=os.urandom(12)
 raw=gzip.compress(json.dumps(obj,ensure_ascii=False).encode())
 Path(path).write_bytes(iv+box().encrypt(iv,raw,b'IR-Weekly'))
def unpack(path):
 raw=Path(path).read_bytes()
 return json.loads(gzip.decompress(box().decrypt(raw[:12],raw[12:],b'IR-Weekly')))
