"""Adversarial wall-clock fixtures and a genuine, local one-token LLM router."""
import sys,os,subprocess,json,time,math,statistics,random,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'.deps'),str(ROOT)]
from audit_spans import NAME,MODEL,sdk,begin,trace,messages,KEEP
from time_tools import valid_route,lookup
from cases import CASES
from smallmodel import Decoder

SYSTEM='You choose a time conversion tool. A: Convert local time to UTC. B: Convert UTC to local time. Answer A or B.'
TOOLS={'A':'wall_to_utc','B':'utc_to_wall'}
VERSIONS=('baseline','guard','checked')
def response(r): return r.question+' '+r.stamp+' '+r.zone
def run(m,r,version):
    calls=[]
    question=response(r)
    # A single process handles independent agent requests. Reset propagation
    # at each boundary so Sentry can display each request as its own trace.
    sdk.new_trace()
    start=time.perf_counter()
    with trace('invoke_agent',NAME,r,version,{'gen_ai.input.messages':messages('user',question)}) as whole:
        for attempt in (1,2):
            with trace('chat',MODEL,r,version,{'gen_ai.provider.name':'local','gen_ai.request.model':MODEL,
                       'clockfold.attempt':attempt,'gen_ai.input.messages':messages('user',question)}) as chat:
                result=m.decide(SYSTEM,question)
                planned=result['output']
                chat.set_attributes({'gen_ai.response.model':MODEL,'gen_ai.output.messages':messages('assistant',planned),
                      'gen_ai.usage.input_tokens':result['n'],'gen_ai.usage.output_tokens':1,'gen_ai.usage.total_tokens':result['n']+1})
                chat.status='ok'
            route=planned if version=='baseline' else valid_route(r)
            action=TOOLS[route]
            with trace('execute_tool',action,r,version,{'gen_ai.tool.name':action,'clockfold.attempt':attempt,
                       'clockfold.route':planned,'clockfold.guard':route!=planned}) as tool:
                status,values=lookup(r,route,version=='checked')
                tool.set_attributes({'clockfold.result':status,'clockfold.candidates':len(values)})
                tool.status='error' if status in ('incompatible','invalid') else 'ok'
                if tool.status=='error':tool.set_attribute('error.type',status)
            calls.append({'attempt':attempt,'plan':planned,'tool':route,'input':result['n'],'output':1,'status':status,'scores':result['scores']})
            if status!='incompatible':break
            question+=' The previous tool rejected the input type. Choose the other tool.'
        whole.set_attributes({'clockfold.result':status,'clockfold.candidates':len(values),'gen_ai.output.messages':messages('assistant',json.dumps([status,values]))})
        whole.status='error' if status in ('incompatible','invalid') else 'ok'
        if whole.status=='error':whole.set_attribute('error.type',status)
    return {'version':version,'key':r.key,'status':status,'answer':values,'calls':calls,'ms':round(1000*(time.perf_counter()-start),3)}

def score(result,expected):
    matched=(result['status'],result['answer'])==(expected.expected,list(expected.values))
    result['correct']=matched
    result['false_singleton']=expected.expected!='ok' and result['status']=='ok'
    return result

def summary(rows):
    times=sorted(x['ms'] for x in rows)
    calls=[c for t in rows for c in t['calls']]
    return {'correct':sum(x['correct'] for x in rows),'count':len(rows),
        'wrong_first_routes':sum(x['calls'][0]['plan']!=valid_route(next(c.r for c in CASES if c.r.key==x['key'])) for x in rows),
        'false_singletons':sum(x['false_singleton'] for x in rows),'calls':len(calls),
        'rejected_tools':sum(x['status']=='incompatible' for x in calls),'tokens':sum(c['input']+c['output'] for c in calls),
        'median_ms':round(statistics.median(times),2),'p95_ms':times[math.ceil(len(rows)*.95)-1]}

def validate(rows,spans):
    assert not any(set(s['attributes'])-KEEP for s in spans)
    assert len(spans)==len(rows)+2*sum(len(x['calls']) for x in rows)
    assert len({s['trace_id'] for s in spans})==len(rows), 'Agent runs share a trace'
    assert len({s['span_id'] for s in spans})==len(spans)
    assert all((s['status']=='error')==('error.type' in s['attributes']) for s in spans)
    for x in rows:
        def attr(s,k): return s['attributes'].get(k,{}).get('value')
        own=[s for s in spans if attr(s,'clockfold.case')==x['key'] and attr(s,'clockfold.version')==x['version']]
        a,=[s for s in own if attr(s,'sentry.op')=='gen_ai.invoke_agent']
        assert not a.get('parent_span_id')
        assert len([s for s in spans if s['trace_id']==a['trace_id']])==len(own)
        assert all(s['trace_id']==a['trace_id'] and s.get('parent_span_id')==a['span_id'] for s in own if s!=a)
        assert len(own)==1+len(x['calls'])*2
        assert len([s for s in own if attr(s,'sentry.op')=='gen_ai.chat'])==len(x['calls'])
        assert sum(attr(s,'gen_ai.usage.total_tokens') or 0 for s in own)==sum(q['input']+1 for q in x['calls'])
        assert len([s for s in own if attr(s,'sentry.op')=='gen_ai.execute_tool'])==len(x['calls'])
    assert not re.search(r'(?i)([A-Z]:[\\/]|@|https?://|bearer|api[_-]?key|passwd|server.address|thread.name)',json.dumps(spans))

def main():
    assert len(sys.argv)==1
    fixtures=[dict(key=c.r.key,stamp=c.r.stamp,zone=c.r.zone,values=c.values,expected=c.expected) for c in CASES]
    ref=json.loads(subprocess.check_output(['node',str(ROOT/'reference.cjs')],input=json.dumps(fixtures).encode()))
    assert len(CASES)==len({c.r.key for c in CASES})==ref['fixtures']==24
    rows=[]; capture=begin()
    with Decoder() as m:
        m.decide(SYSTEM,'Warm up the local decoder.')
        for i,case in enumerate(CASES):
            # Rotate order over examples to reduce first-run effects on latency.
            for j in range(3):
                version=VERSIONS[(j+i)%3]
                rows.append(score(run(m,case.r,version),case))
    sdk.flush()
    sdk.get_client().close()
    assert not capture.other
    validate(rows,capture.items)
    # Don't flatten different traces into one envelope for transport.
    # Sentry requires the dynamic sampling context of each trace.
    contexts=set()
    for batch in capture.batches:
        tid=batch.headers['trace']['trace_id']
        contexts.add(tid)
        assert all(s['trace_id']==tid for item in batch.items for s in item.payload.json['items'])
    assert len(contexts)==len(rows)
    tables={v:summary([q for q in rows if q['version']==v]) for v in VERSIONS}
    output={'schema':1,'reference':ref,'session':'offline','model':MODEL,'sdk':sdk.VERSION,'rate':'no billed API calls','counts':tables,'n_spans':len(capture.items),'rows':rows}
    tag=str(time.time_ns()//1000000)
    target=ROOT/'.run';target.mkdir(exist_ok=True)
    for prefix,data in [('report',output),('spans',capture.items)]:
        with open(target/(prefix+'-'+tag+'.json'),'x',encoding='utf8') as f:json.dump(data,f,indent=2)
    print(json.dumps([tag,tables,len(capture.items),ref]))
if __name__=='__main__':main()
