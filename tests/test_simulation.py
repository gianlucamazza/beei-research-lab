import unittest

from beei.simulation import run_scenarios, simulate, Shock


class SimulationTests(unittest.TestCase):
    def test_baseline_is_stationary(self):
        rows = simulate(days=56)
        self.assertEqual(len(rows), 56)
        for r in rows:
            self.assertAlmostEqual(r["hashrate_ratio"], 1)
            self.assertAlmostEqual(r["difficulty_ratio"], 1)
            self.assertAlmostEqual(r["blocks"], 144)
        self.assertEqual(sum(r["retargets"] for r in rows), 4)

    def test_hash_drop_delays_retarget_and_initially_blocks_not_price(self):
        rows = simulate(Shock("drop", physical_fraction=0.5), days=70, shock_day=0)
        self.assertEqual(rows[0]["price_usd"], 100000)
        self.assertAlmostEqual(rows[0]["hashrate_ratio"], 0.5)
        self.assertAlmostEqual(rows[0]["blocks"], 72)
        self.assertTrue(all(r["difficulty_ratio"] == 1 for r in rows[:27]))
        self.assertEqual(rows[27]["retargets"], 1)
        self.assertAlmostEqual(rows[27]["difficulty_ratio"], 0.5)
        self.assertNotEqual(rows[30]["blocks"], rows[0]["blocks"])

    def test_retarget_clamp_and_no_blocks_no_retarget(self):
        slow = simulate(Shock("slow", physical_fraction=0.125), days=114, shock_day=0)
        self.assertAlmostEqual(slow[110]["difficulty_ratio"], 1)
        self.assertAlmostEqual(slow[111]["difficulty_ratio"], 0.25)
        halted = simulate(Shock("halted", physical_fraction=0.0), days=60, shock_day=0)
        self.assertTrue(all(r["blocks"] == r["retargets"] == 0 for r in halted))
        self.assertTrue(all(r["operating_beei"] is None for r in halted))

    def test_global_supply_is_denominator_only(self):
        a = simulate(days=50)
        b = simulate(Shock("grid", world_demand_factor=1.2), days=50, shock_day=2)
        for r, s in zip(a, b):
            self.assertEqual(r["hashrate_ratio"], s["hashrate_ratio"])
            self.assertEqual(r["electricity_gwh_day"], s["electricity_gwh_day"])
        self.assertAlmostEqual(b[-1]["energy_share_pct"], a[-1]["energy_share_pct"] / 1.2)

    def test_scenarios_cover_mechanisms_and_are_deterministic(self):
        a = run_scenarios(days=45)
        self.assertEqual(a, run_scenarios(days=45))
        names = {r["scenario"] for r in a}
        self.assertTrue({"baseline", "price_crash", "price_rally", "power_cost_double",
                         "cheap_power", "hash_shock", "asic_efficiency", "two_halvings",
                         "world_supply", "saturation"} <= names)


if __name__ == "__main__":
    unittest.main()
