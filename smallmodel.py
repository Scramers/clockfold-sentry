"""Fixed, offline SmolLM2-135M-Instruct decoder, using one constrained label token."""
from pathlib import Path
import os,hashlib,subprocess,shutil,json,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.deps'))
from tokenizers import Tokenizer

class Decoder:
    def __init__(self):
        p=ROOT/'.model/tokenizer.json'
        assert hashlib.sha256(p.read_bytes()).hexdigest()=='7d27c493c729a66ecefc837280b05d948b1ed50d130eebdbf911b1b36cf38ed7'
        tok=Tokenizer.from_file(str(p))
        self.tok=tok.compile() if hasattr(tok,'compile') else tok
        self.proc=subprocess.Popen([shutil.which('node'),str(ROOT/'infer.cjs')],cwd=ROOT,
            env={k:os.environ[k] for k in ['SystemRoot','WINDIR','TEMP','TMP','PATH'] if k in os.environ},
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
        if self.proc.stdout.readline().strip()!='READY': raise RuntimeError('Model failed to load')
    def text_ids(self,x): return self.tok.encode(x,add_special_tokens=False).ids
    def decide(self,system,user,labels=('A','B'),prefix=''):
        ids=self.text_ids(f'<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n{prefix}')
        choices=[self.text_ids(l) for l in labels]
        assert all(len(i)==1 for i in choices) and len(set(labels))==len(labels)
        self.proc.stdin.write(json.dumps(dict(ids=ids,choices=[x[0] for x in choices]))+'\n')
        self.proc.stdin.flush()
        out=json.loads(self.proc.stdout.readline())
        return dict(output=labels[choices.index([out['token']])],scores=[round(v,4) for v in out['scores']],n=len(ids))
    def __enter__(self):return self
    def __exit__(self,*args):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)
        self.proc.stdout.close()
        assert self.proc.returncode==0
