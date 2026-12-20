"""Run the experiment on three synthetic schedules, printing actual model and tool calls."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import CASES,begin,Decoder,score,run,TOOLS,sdk,validate,valid_route,lookup

def example(m,c,version):
    row=score(run(m,c.r,version),c)
    label=' | '.join(TOOLS[a['plan']]+' -> '+TOOLS[a['tool']]+' ('+a['status']+')' for a in row['calls'])
    stamp=', '.join(row['answer']) if row['answer'] else 'no timestamp'
    print(f"  {version:8} {label}  =>  {stamp}   [{row['ms']:.1f} ms]",flush=True)
    return row

def main():
    mem=begin()
    rows=[]
    with Decoder() as m:
        m.decide('Choose A or B.','Warmup')
        for key in ['china','ny-fall','au-spring']:
            c=next(c for c in CASES if c.r.key==key)
            print(c.r.question,c.r.stamp,c.r.zone)
            for v in ['baseline','checked']: rows.append(example(m,c,v))
    sdk.flush()
    sdk.get_client().close()
    validate(rows,mem.items)
    print('SDK spans in memory:',len(mem.items))
    return rows

if __name__=='__main__': main()
