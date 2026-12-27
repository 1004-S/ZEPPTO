"""Checks the key numbers. Run after pipeline.py:  python -m unittest discover tests -v"""
import re, sqlite3, sys, unittest
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT/'src'))
from ask import answer
from forecasting import daily_night, forecast

class ZipptoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(ROOT/'data/processed/zippto.db')
        cls.d = pd.read_csv(ROOT/'data/dashboard.csv.gz')
        text = (ROOT/'sql/business_analysis.sql').read_text()
        cls.q = {b.split()[1]: pd.read_sql(b.split('\n',1)[1], cls.db) for b in re.split(r'(?m)^(?=-- Q)', text) if b.strip()}
    @classmethod
    def tearDownClass(cls): cls.db.close()

    def test_cleaning(self):
        self.assertEqual(int(self.q['Q1'].iloc[0,0]), 316981)
        self.assertEqual(int(self.q['Q10'].iloc[0,0]), 3702)
        self.assertEqual(int(self.q['Q11'].iloc[0,0]), 102224)
        self.assertTrue(self.d.order_id.is_unique)
        self.assertEqual(self.d.city.nunique(), 4)
    def test_night_is_ist_midnight_to_4(self):
        self.assertTrue(((self.d.hour<4) == (self.d.is_night==1)).all())
    def test_business_answers(self):
        self.assertAlmostEqual(self.q['Q3'].iloc[0,0], 16.89)
        cm = self.q['Q6'].set_index('is_night').cm_per_order
        self.assertAlmostEqual(cm[0], 97.17); self.assertAlmostEqual(cm[1], -21.52)
        self.assertEqual(self.q['Q7'].city.iloc[0], 'Hyderabad')
        self.assertAlmostEqual(self.q['Q8'].iloc[0,0], 85.72)
        self.assertAlmostEqual(self.q['Q12'].set_index('g').lift_pct['free_delivery'], 14.85)
    def test_store_cost_includes_every_night(self):
        self.assertAlmostEqual(self.d.store_cost.sum(), 16*56*2300, delta=5)
    def test_ask_and_forecast(self):
        self.assertIsNone(answer('delete all orders tomorrow why', self.d)[0])
        self.assertEqual(answer('orders in all data', self.d)[0].iloc[0,0], 316981)
        self.assertEqual(len(forecast(daily_night(self.d))[0]), 28)

if __name__ == '__main__': unittest.main()
