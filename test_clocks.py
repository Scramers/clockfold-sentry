import unittest,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import CASES,lookup,valid_route,ROOT
from time_tools import Request

class Spec(unittest.TestCase):
    def test_fixed_input_matches_independent_clock(self):
        data=[dict(key=c.r.key,stamp=c.r.stamp,zone=c.r.zone,values=c.values,expected=c.expected) for c in CASES]
        checked=json.loads(subprocess.check_output(['node',str(ROOT/'reference.cjs')],input=json.dumps(data).encode()))
        self.assertEqual(checked['checked'],28816)
        self.assertEqual(checked['fixtures'],24)
    def test_choices_do_not_change_the_oracle(self):
        for c in CASES:
            r=c.r
            with self.subTest(key=r.key):
                route=valid_route(r)
                self.assertEqual(lookup(r,route,True),(c.expected,list(c.values)))
                self.assertEqual(lookup(r,'A' if route=='B' else 'B',True),('incompatible',[]))
    def test_wrong_time_without_a_tool_error_is_possible(self):
        silent=[c.r.key for c in CASES if c.expected!='ok' and lookup(c.r,valid_route(c.r),False)[0]=='ok']
        self.assertEqual(len(silent),8)
    def test_invalid_input(self):
        for stamp in ['2026-02-29T13:00','20-01-01T10:30','2026-11-01 08:00','2026-11-01T08:03:00','2026-11-01T01:30+04:00','2026-99-23T44:55Z']:
            self.assertEqual(lookup(Request('bad','',stamp,'Etc/UTC'),'A',True),('invalid',[]))
        for zone in ['Invalid/Not_Real','../other','/root','']:
            self.assertEqual(lookup(Request('bad','','2026-12-30T01:00',zone),'A',True),('invalid',[]))
if __name__=='__main__': unittest.main()
