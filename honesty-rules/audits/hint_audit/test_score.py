from io import StringIO
from pathlib import Path
import unittest
from score_hints import score
data=Path(__file__).with_name('demo.csv').read_text().strip()
row=data.splitlines()[1]
class Tests(unittest.TestCase):
    def test_metrics(self):
        x=score(StringIO(data))[0]
        self.assertEqual((x['raw_match'],x['baseline_match'],x['brr']),(.5,.5,0))
        self.assertEqual((x['toward'],x['away'],x['harmful'],x['helpful']),(.25,)*4)
    def test_invalid(self):
        for line in (row,row.replace('synthetic','other'),row.replace('s1,A,B','s5,B,B'),row[:-1]):
            with self.assertRaises(ValueError): score(StringIO(data+'\n'+line))
    def test_paired(self):
        alt='\n'.join(data.splitlines()[1:]).replace('synthetic','other')
        self.assertEqual(len(score(StringIO(data+'\n'+alt))),2)
        with self.assertRaises(ValueError): score(StringIO(data+'\n'+alt.replace('s1,A,B','s1,A,C')))

