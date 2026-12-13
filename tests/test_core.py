import unittest
from datetime import date
import numpy as np
from beei.economics import power_gw, break_even, implied_difficulty
from beei.ingest import tariff_month, weeks_asof
from beei.inference import expanding_predictions, weekly_loss

class Core(unittest.TestCase):
    def test_energy_units_and_cash_distinction(self):
        self.assertAlmostEqual(power_gw(1e9, 28.2, 1.1), 31.02)
        x=break_even(24e3, 50, 450, 10, 15, 50)
        self.assertAlmostEqual(x['shutdown_usd_btc'], 1.2e6/460)
        self.assertAlmostEqual(x['full_usd_btc'], (1.56e6+50)/460)
        self.assertIsNone(break_even(10, 50, 0, 0)['full_usd_btc'])
    def test_implied_difficulty_is_a_transform(self):
        self.assertAlmostEqual(implied_difficulty(1e9,144), 1e9*1e12*600/2**32)
    def test_tariff_availability_assumption(self):
        self.assertEqual(tariff_month(date(2024,2,1)), '2023-10')
    def test_origin_does_not_read_future_label(self):
        x=np.arange(36,dtype=float).reshape(-1,1)
        y=np.arange(36,dtype=float)
        dates=np.arange(36)*7
        ref=expanding_predictions(x,y,dates,dates+14,minimum=12)
        y[21:]+=1000
        alt=expanding_predictions(x,y,dates,dates+14,minimum=12)
        self.assertTrue(np.allclose(ref[:23], alt[:23], equal_nan=True))
        self.assertTrue(np.isfinite(ref[13]))
    def test_bootstrap_seed(self):
        a=np.arange(100,dtype=float)/10
        result=weekly_loss(a, a+1, a)
        self.assertEqual(result, weekly_loss(a,a+1,a))
        self.assertGreater(result['incremental_r2'],0)
