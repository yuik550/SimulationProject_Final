"""Automated regression tests for the five course simulation models.
Run: python -m unittest -v test_simulation
"""
import unittest
import simulation as s

D = s.Distribution


class Tests(unittest.TestCase):
    def test_digit_table_and_lookup(self):
        d = D("x", [1, 2, 3], ["0.2", "0.3", "0.5"])
        self.assertEqual([r[3] for r in d.table()[2]], ["01 - 20", "21 - 50", "51 - 00"])
        self.assertEqual((d.lookup(20), d.lookup(21), d.lookup(100)), (1, 2, 3))

    def test_probability_validation(self):
        for probs in (["0.5", "0.4"], ["0.7", "0.4"], ["-0.1", "1.1"], ["a", "1"], ["1/0", "1"], ["1"]):
            with self.assertRaises(s.InputError):
                D("x", [1, 2], probs)
        D("valid", [1, 2, 3], ["1/3", "1/3", "1/3"])

    def test_single_server_manual_case(self):
        r = s.simulate_single_server(3, D("IAT", [2]), D("ST", [3]), 1)
        self.assertEqual([row[7] for row in r.rows], [0, 1, 2])
        self.assertEqual([row[8] for row in r.rows], [3, 6, 9])
        m = dict(r.measures)
        self.assertEqual(m["Average waiting time in queue"], 1)
        self.assertEqual(m["Average time in system"], 4)
        self.assertEqual(m["Server utilization"], 1)

    def test_multi_server_first_arrival_is_sampled(self):
        ia = D("IAT", [4])
        able = D("Able", [3])
        baker = D("Baker", [4])
        r = s.simulate_multi_server(15, ia, [able, baker], seed=10)
        self.assertEqual(r.rows[0][2], 4)  # first IAT is not forced to zero
        self.assertEqual(r.rows[0][3], 4)
        m = dict(r.measures)
        self.assertEqual(m["Server 1: customers served"] + m["Server 2: customers served"], 15)
        self.assertIn("Server 1: share of customers served", m)

    def test_inventory_lab_defaults_and_fixed_order(self):
        demand = D("Demand", [0, 1, 2, 3, 4], ["0.33", "0.25", "0.20", "0.12", "0.10"])
        lead = D("Lead", [1, 2, 3], ["0.30", "0.50", "0.20"])
        r = s.simulate_inventory(28, 6, 7, 12, 10, 0, demand, lead, seed=12345)
        self.assertEqual(len(r.rows), 28)
        # Review occurs at the end of days 7, 14, 21 and 28 only.
        for day in (7, 14, 21, 28):
            row = next(x for x in r.rows if x[2] == day)
            if row[6] <= 6:
                self.assertEqual(row[9], 10)
            else:
                self.assertEqual(row[9], "-")
        self.assertEqual(dict(r.measures)["Average ending inventory"],
                         dict(r.measures)["Total ending inventory"] / 28)

    def test_inventory_rejects_invalid_lead_time(self):
        demand = D("Demand", [0, 1], ["0.5", "0.5"])
        lead = D("Lead", [0, 1], ["0.5", "0.5"])
        with self.assertRaises(s.InputError):
            s.simulate_inventory(28, 6, 7, 12, 10, 0, demand, lead)

    def test_newspaper_manual_profit(self):
        types = D("Type", ["Good"])
        r = s.simulate_newspaper(1, 70, .33, .50, .05, .17, types,
                                 {"Good": D("Demand", [60])}, 1)
        self.assertAlmostEqual(r.rows[0][-1], 7.40)
        self.assertAlmostEqual(dict(r.measures)["Total profit"], 7.40)
        r2 = s.simulate_newspaper(1, 70, .33, .50, .05, .17, types,
                                  {"Good": D("Demand", [90])}, 1)
        self.assertAlmostEqual(r2.rows[0][-1], 8.50)

    def test_event_scheduling_S_N_F(self):
        r = s.simulate_event_scheduling(60, D("IAT", [1]), D("ST", [4]))
        m = dict(r.measures)
        self.assertEqual(m["Total arrivals"],
                         m["Total departures (N)"] + m["Customers still in system at end"])
        self.assertGreaterEqual(m["Total system time of departed customers (S)"], 0)
        self.assertEqual(r.rows[-1][7], m["Total system time of departed customers (S)"])
        self.assertEqual(r.rows[-1][8], m["Total departures (N)"])
        self.assertGreaterEqual(m["Departed customers with time in system >= 5 (F)"], 0)
        self.assertIn("S", r.columns)
        self.assertIn("N", r.columns)
        self.assertIn("F", r.columns)
        self.assertEqual(r.rows[-1][9], m["Departed customers with time in system >= 5 (F)"])


    def test_inventory_order_arrival_timing(self):
        demand = D("Demand", [1])
        lead = D("Lead", [1])
        r = s.simulate_inventory(10, 6, 7, 12, 10, 0, demand, lead, seed=1)
        day7 = next(row for row in r.rows if row[2] == 7)
        day8 = next(row for row in r.rows if row[2] == 8)
        day9 = next(row for row in r.rows if row[2] == 9)
        self.assertEqual(day7[9], 10)
        self.assertEqual(day8[13], 0)
        self.assertEqual(day9[13], 10)

    def test_event_s_f_exact_threshold(self):
        r = s.simulate_event_scheduling(6, D("IAT", [10]), D("ST", [5]))
        m = dict(r.measures)
        self.assertEqual(m["Total departures (N)"], 1)
        self.assertEqual(m["Total system time of departed customers (S)"], 5)
        self.assertEqual(m["Departed customers with time in system >= 5 (F)"], 1)

    def test_seed_reproducibility(self):
        ia = D("IAT", [1, 2, 3], ["0.2", "0.3", "0.5"])
        st = D("ST", [2, 3], ["0.4", "0.6"])
        a = s.simulate_event_scheduling(30, ia, st, seed=42)
        b = s.simulate_event_scheduling(30, ia, st, seed=42)
        self.assertEqual(a.rows, b.rows)
        self.assertEqual(a.measures, b.measures)


if __name__ == "__main__":
    unittest.main()
