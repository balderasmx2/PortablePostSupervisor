import unittest
from desk import report,report_html

class ReportTest(unittest.TestCase):
    def test_inventory(self):
        s=dict(name='<img>',id='fixture',goal='inventory',assets={},production={'P001':dict(name='test',role='video',status='measured')})
        self.assertIn('Intake recommendation pending',report(s))
        s['production_advice']=dict(run='test-run',decision='needs_review',reason='Review P001')
        self.assertIn('NEEDS REVIEW',report(s))
        self.assertNotIn('No final recommendation',report(s))
        self.assertNotIn('<img>',report_html(s))
        self.assertIn('Review P001',report_html(s))
