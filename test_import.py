from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import supervisor as ps

class ImportTest(unittest.TestCase):
    def test_selected_only(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(ps,'RUN',Path(tmp)/'runs'),patch.object(ps,'act') as act:
            p=Path(tmp)
            for f in ['x.MOV','a.mp4','other.mov','script.txt','delivery.pdf','network spec.PDF','foo.srt']:
                (p/f).write_text(f)
            with self.assertRaises(ValueError):ps.selected_case({'master':p/'foo.srt'})
            with self.assertRaises(ValueError):ps.selected_case({'master':p/'x.MOV','reference':p/'x.MOV'})
            a=ps.read(ps.selected_case({'master':p/'x.MOV'}))
            self.assertEqual(list(a['assets']),['V01'])
            self.assertEqual(a['docs'],{})
            self.assertFalse(a['demo'])
            b=ps.read(ps.selected_case(dict(master=p/'x.MOV',reference=p/'a.mp4',delivery=p/'network spec.PDF',script=p/'script.txt')))
            self.assertEqual(b['assets']['V01']['name'],'x.MOV')
            self.assertEqual(b['assets']['V02']['name'],'a.mp4')
            self.assertEqual(b['docs']['delivery']['name'],'network spec.PDF')
            self.assertEqual(act.call_args.args[1],['speech','V01'])
            c=ps.read(ps.repeat_case(b))
            self.assertEqual(c['docs'],b['docs'])
            self.assertEqual(c['assets'],b['assets'])
            self.assertNotEqual(c['id'],b['id'])
