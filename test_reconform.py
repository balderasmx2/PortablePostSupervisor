import tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import supervisor as ps,reconform as rc

class Changes(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as d,patch.object(ps,'RUN',Path(d)/'runs'):
            k=ps.new(rc.fixture())
            def call(*p):return ps.act(k,['lineup',*p])
            z=call('compare','T01','T02','8')
            print(z)
            key=z['run']
            rows=call('rows',key,'0')['rows']
            self.assertEqual([r['status'] for r in rows],['unchanged','moved','extend','added','trim','removed'])
            self.assertEqual(rows[2]['beyond_tail'],2)
            self.assertEqual((rows[2]['old_pull_in'],rows[2]['old_pull_out']),(2,37))
            self.assertEqual((rows[2]['new_pull_in'],rows[2]['new_pull_out']),(1,47))
            self.assertEqual((z['extensions'],z['shortages']),(1,1))
            self.assertEqual(len(z['measured_exceptions']),2)
            self.assertIn('0f head / 2f tail',z['measured_exceptions'][0])
            self.assertIn('0f head / 7f tail',z['measured_exceptions'][1])
            self.assertEqual(rows[3]['short_tail'],7)
            with zipfile.ZipFile(ps.case(k)/key/'lineup.zip') as f:self.assertIsNone(f.testzip())
            for text in ['English report: include shot IDs, risks and next steps','Verify T02_0030 before delivery']:
                with self.assertRaises(ValueError):call('advise',key,text)
            self.assertFalse(call('advise',key,'Verify T02_0030 and T02_0040 before delivery')['clearance'])
            with self.assertRaises(ValueError):call('advise',key,'Inspect the new shots before delivery')
            old=ps.read(k)['lineup']['rows']
            self.assertEqual(len(old),6)
    def test_ambiguous(self):
        a=dict(rate='24',source='V01',source_sha='x',tc_origin='assigned',shot='A',src_in=2,src_out=12,frames=10,rec_in=0,record_tc='01:00:00:00',pull_in=0,pull_out_exclusive=20,short_head=6,short_tail=0)
        self.assertEqual(rc.compare([a,a],[a])[0]['status'],'ambiguous')
        self.assertEqual(rc.compare([a],[dict(a,src_out=16)])[0]['status'],'use handles')
