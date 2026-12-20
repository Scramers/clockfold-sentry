"""Capture the official SDK's locally serialized span envelopes into memory.

The default transport has no network code. Captures are limited to fixed synthetic
examples. The list of attribute names is intentionally small.
"""
import os,json,contextlib
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'.deps'))
for k in list(os.environ):
    if k.startswith('SENTRY_'): del os.environ[k]
import sentry_sdk as sdk

NAME='Clockfold'
MODEL='SmolLM2-135M-Instruct-int8'
KEEP={'sentry.op','sentry.origin','sentry.segment.id','sentry.segment.name','sentry.sdk.name','sentry.sdk.version',
      'sentry.environment','sentry.release','sentry.trace_lifecycle','sentry.sample_rate',
      'gen_ai.operation.name','gen_ai.agent.name','gen_ai.request.model','gen_ai.provider.name','gen_ai.response.model',
      'gen_ai.input.messages','gen_ai.output.messages','gen_ai.usage.input_tokens','gen_ai.usage.output_tokens',
      'gen_ai.usage.total_tokens','gen_ai.tool.name','gen_ai.conversation.id',
      'error.type','clockfold.case','clockfold.route','clockfold.attempt','clockfold.version','clockfold.guard','clockfold.result','clockfold.candidates'}
def prune(span,hint):
    span['attributes']={k:v for k,v in span['attributes'].items() if k in KEEP}
    return span

class Memory(sdk.transport.Transport):
    def __init__(self):
        super().__init__()
        self.items=[]
        self.other=[]
        self.batches=[]
    def capture_envelope(self,envelope):
        self.batches.append(envelope)
        for item in envelope.items:
            if item.headers.get('type')!='span':
                self.other.append(item.headers.get('type'))
                continue
            self.items.extend(item.payload.json['items'])

def begin():
    memory=Memory()
    sdk.init(dsn='https://offline@clockfold.invalid/1', transport=memory,
             default_integrations=False,auto_enabling_integrations=False,
             auto_session_tracking=False,send_client_reports=False,enable_backpressure_handling=False,
             environment='offline',server_name='example',release='clockfold-lab-1',
             before_send_span=prune,traces_sample_rate=1.0)
    return memory

def messages(role,text):
    return json.dumps([{'role':role,'parts':[{'type':'text','content':text}]}],separators=(',',':'))

def trace(op,name,r,version,extra=None):
    attrs={'sentry.op':'gen_ai.'+op,'gen_ai.operation.name':op,'gen_ai.agent.name':NAME,
           'gen_ai.conversation.id':'fixture-'+r.key+'-'+version,
           'clockfold.case':r.key,'clockfold.version':version}
    if extra:attrs.update(extra)
    return sdk.start_span(name=op+' '+name,attributes=attrs)
