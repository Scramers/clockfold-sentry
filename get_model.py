"""Fetch only two public, pinned data files. No third-party modeling code is loaded."""
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit
from hashlib import sha256
from tempfile import NamedTemporaryFile
from shutil import copyfileobj

ROOT=Path(__file__).resolve().parent
REV='b8a5c0f183b78c55955a5364f610c36668b5e681'
URL=f'https://huggingface.co/onnx-community/SmolLM2-135M-Instruct-ONNX/resolve/{REV}/'
FILES={
    'tokenizer.json':(3522656,'7d27c493c729a66ecefc837280b05d948b1ed50d130eebdbf911b1b36cf38ed7'),
    'onnx/model_int8.onnx':(135658354,'0fab87142e3eb1fcacb881f8282e7473e62ad66920c347b81f088da6fda2da37')
}
class HTTPSRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!='https' or u.username is not None or not (
              u.hostname in ('huggingface.co','hf.co') or
              u.hostname.endswith(('.huggingface.co','.hf.co','.xethub.hf.co'))):
            raise ValueError('Unknown model data host')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def install(path,expected,checksum):
    target=ROOT/'.model'/Path(path).name
    if target.exists():
        if target.stat().st_size!=expected or sha256(target.read_bytes()).hexdigest()!=checksum:
            raise ValueError('Existing file does not match the pinned model')
        return 'verified'
    source=build_opener(HTTPSRedirect()).open(URL+path,timeout=120)
    with source, NamedTemporaryFile(dir=target.parent,delete=False) as sink:
        tmp=Path(sink.name);n=0;h=sha256()
        try:
            while True:
                b=source.read(1024*256)
                if not b:break
                n+=len(b)
                if n>expected:raise ValueError('Unexpected length')
                sink.write(b);h.update(b)
            if n!=expected or h.hexdigest()!=checksum:raise ValueError('Unexpected content')
        except BaseException:
            sink.close();tmp.unlink(missing_ok=True)
            raise
    try:
        with tmp.open('rb') as f,target.open('xb') as dst:copyfileobj(f,dst)
    finally:tmp.unlink(missing_ok=True)
    return 'downloaded and verified'
if __name__=='__main__':
    (ROOT/'.model').mkdir(exist_ok=True)
    for k,c in FILES.items():print(k,install(k,*c))
