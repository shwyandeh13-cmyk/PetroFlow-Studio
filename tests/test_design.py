import unittest
from dataclasses import replace
from petroflow.models import Case,BAR
from petroflow.pump import PumpCurve,PumpPoint,npsha,operating_points
from petroflow.economics import EconomicInputs,DiameterOption,annuity_factor,compare_diameters
from petroflow.multiphase import Phase,mixture_properties,homogeneous_screen
from petroflow.hydraulics import simulate
from petroflow.study import default_study,run_study
from petroflow.io import case_from_dict,case_to_dict
from petroflow.validation import benchmarks,compare_external


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.case=Case()
        self.cfg=default_study()
        self.pump=PumpCurve(tuple(PumpPoint(**p) for p in self.cfg["pump"]["points"]))
    def test_pump_interpolation(self):
        p=self.pump.at(.0175)
        self.assertAlmostEqual(p.head,52.5)
        self.assertAlmostEqual(p.efficiency,.765)
    def test_pump_series_parallel(self):
        one=self.pump.at(.02)
        combined=self.pump.at(.04,series=2,parallel=2)
        self.assertAlmostEqual(combined.head,2*one.head)
        self.assertAlmostEqual(combined.efficiency,one.efficiency)
    def test_no_extrapolation(self):
        for q in (0,.05):
            with self.assertRaises(ValueError): self.pump.at(q)
    def test_operating_point(self):
        points=operating_points(self.case,self.pump)["points"]
        self.assertEqual(len(points),1)
        p=points[0]
        self.assertAlmostEqual(p["outlet_pa"]/BAR,10,places=6)
        self.assertTrue(p["stable_intersection"])
    def test_no_crossing(self):
        c=replace(self.case,required_pa=100*BAR)
        self.assertFalse(operating_points(c,self.pump)["points"])
    def test_npsha(self):
        self.assertAlmostEqual(npsha(0,101325,1000,9.81,0),0)
        self.assertAlmostEqual(npsha(9810,101325,1000,9.81,0),1)
    def test_economics_zero_discount(self):
        self.assertEqual(annuity_factor(0,20),20)
        self.assertAlmostEqual(annuity_factor(.08,20),9.818147407,places=8)
    def test_economics_constraint_filter(self):
        rows=compare_diameters(self.case,[DiameterOption(.08,1,1),DiameterOption(.16,50,30)],EconomicInputs())
        self.assertFalse(rows["rows"][0]["feasible"])
        self.assertAlmostEqual(rows["best"]["diameter"],.16)
    def test_economics_balance(self):
        e=compare_diameters(self.case,[DiameterOption(.15,43,34)],EconomicInputs())["rows"][0]
        self.assertAlmostEqual(e["life_cycle_cost"],e["capex"]+e["discounted_opex"])
        self.assertAlmostEqual(e["annual_energy"],e["energy_kwh_year"]*.15)
    def test_mixture(self):
        p=[Phase(.5,850,.01,"oil"),Phase(.5,1000,.001,"water")]
        r,m=mixture_properties(p)
        self.assertAlmostEqual(r,925)
        self.assertAlmostEqual(m,.0055)
        with self.assertRaises(ValueError): mixture_properties([p[0]])
    def test_pure_phase_limit(self):
        m=homogeneous_screen(self.case,[Phase(1,850,.01,"oil")])
        self.assertAlmostEqual(m["outlet_pa"],simulate(self.case).outlet_pa,places=7)
    def test_case_round_trip(self):
        self.assertEqual(case_from_dict(case_to_dict(self.case)),self.case)
    def test_full_study(self):
        s=run_study(self.cfg)
        self.assertEqual(len(s["economics"]["rows"]),7)
        self.assertEqual(len(s["sensitivity"]),41)
        self.assertEqual(len(s["pump"]["points"]),1)
        self.assertTrue(s["boosters"][0]["feasible"])
    def test_benchmarks(self):
        self.assertTrue(all(r["pass"] for r in benchmarks()))
    def test_external_reference(self):
        r=compare_external(self.case,10)
        self.assertAlmostEqual(r["absolute_error_bar"],3.1764534984,places=8)
        self.assertIsNone(compare_external(self.case,0)["relative_error_percent"])


if __name__=="__main__": unittest.main()
