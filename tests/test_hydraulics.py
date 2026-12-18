import math
import unittest
from dataclasses import replace
from petroflow.models import Case,Segment,Fluid,BAR,ATM
from petroflow.hydraulics import (simulate,friction_factor,velocity,flow_regime,with_inlet_booster)
from petroflow.analysis import max_unboosted_flow,minimum_uniform_diameter,booster_locations,sensitivity
from petroflow.fluid import temperature_at_distance,viscosity_at_temperature,density_from_api,oil_pvt_estimate
from petroflow.units import to_si,from_si


class HydraulicsTests(unittest.TestCase):
    def setUp(self): self.base=Case()
    def test_baseline(self):
        r=simulate(self.base)
        self.assertAlmostEqual(r.outlet_pa/BAR,6.823546501597,places=8)
        self.assertAlmostEqual(r.minimum_inlet_pa/BAR,28.1764534984,places=8)
        self.assertAlmostEqual(r.required_hydraulic_kw,6.3529069968,places=8)
        self.assertAlmostEqual(r.required_shaft_kw,8.4705426624,places=7)
        self.assertAlmostEqual(r.required_electric_kw,r.required_shaft_kw/.95,places=10)
        self.assertAlmostEqual(r.profile[0].reynolds,14430.04817,places=4)
    def test_zero_flow(self):
        r=simulate(replace(self.base,flow=0))
        self.assertIsNone(r.profile[0].friction_factor)
        self.assertEqual(r.friction_pa,0)
        self.assertEqual(r.minor_pa,0)
        self.assertAlmostEqual(r.outlet_pa,25*BAR-850*9.81*30)
    def test_invalid_inputs(self):
        for kwargs in ({"flow":-1},{"flow":math.nan},{"pump_efficiency":0},{"motor_efficiency":1.1},{"segments":()},{"inlet_pa":-ATM},{"steps_per_segment":0}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError): replace(self.base,**kwargs)
        for kwargs in ({"diameter":0},{"minor_k":-1},{"length":-1},{"roughness":.2}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError): replace(self.base.segments[0],**kwargs)
        with self.assertRaises(ValueError): Fluid(viscosity=0)
    def test_methods(self):
        fs=[friction_factor(14430,.000045,.15,m) for m in ("swamee-jain","haaland","colebrook")]
        for f in fs: self.assertTrue(.025<f<.032)
        f=fs[-1]
        self.assertAlmostEqual(1/math.sqrt(f)+2*math.log10(.000045/(3.7*.15)+2.51/(14430*math.sqrt(f))),0,places=10)
    def test_transition(self):
        self.assertAlmostEqual(friction_factor(1000,.000045,.15),.064)
        for boundary in (2300,4000):
            self.assertAlmostEqual(friction_factor(boundary-.001,.000045,.15),friction_factor(boundary+.001,.000045,.15),places=6)
        q=3000*math.pi*.15*.01/(4*850)
        self.assertTrue(any("Transitional" in w for w in simulate(replace(self.base,flow=q)).warnings))
    def test_segmentation_equivalent(self):
        s=self.base.segments[0]
        c=replace(self.base,segments=(replace(s,length=s.length/2,elevation_change=15,minor_k=5),replace(s,length=s.length/2,elevation_change=15,minor_k=5)))
        self.assertAlmostEqual(simulate(c).outlet_pa,simulate(self.base).outlet_pa,places=6)
    def test_kinetic_change_and_balance(self):
        c=replace(self.base,segments=(Segment(length=100,diameter=.15,minor_k=0),Segment(length=100,diameter=.2,minor_k=0)))
        r=simulate(c)
        expected=850*(velocity(.02,.2)**2-velocity(.02,.15)**2)/2
        self.assertAlmostEqual(r.kinetic_pa,expected)
        self.assertAlmostEqual(r.outlet_pa,c.inlet_pa-r.friction_pa-r.minor_pa-r.elevation_pa-r.kinetic_pa+r.installed_boost_pa,places=6)
    def test_local_high_point(self):
        c=replace(self.base,flow=0,segments=(Segment(length=1000,elevation_change=200),Segment(length=1000,elevation_change=-200)))
        r=simulate(c)
        self.assertAlmostEqual(r.outlet_pa,c.inlet_pa,places=6)
        self.assertLess(r.min_pa,r.outlet_pa)
        self.assertAlmostEqual(r.min_distance_m,1000)
    def test_fixed_pump_jump(self):
        c=replace(self.base,segments=(replace(self.base.segments[0],pump_head_m=40),))
        r=simulate(c)
        self.assertAlmostEqual(r.outlet_pa,simulate(self.base).outlet_pa+850*9.81*40,places=6)
        self.assertAlmostEqual(r.profile[1].pressure_pa-r.profile[0].pressure_pa,850*9.81*40)
    def test_boosted_screen(self):
        r=simulate(self.base)
        b=simulate(with_inlet_booster(self.base,r.required_boost_pa))
        self.assertTrue(b.screening_pass)
        self.assertAlmostEqual(b.outlet_pa,self.base.required_pa,places=6)
    def test_pressure_ceiling(self):
        c=replace(self.base,max_pressure_pa=26*BAR)
        self.assertFalse(simulate(c).inlet_boost_feasible)
        self.assertFalse(booster_locations(c)[0]["feasible"])
    def test_flow_limit(self):
        q=max_unboosted_flow(self.base)
        self.assertAlmostEqual(q,.0175752875964,places=9)
        self.assertAlmostEqual(simulate(replace(self.base,flow=q)).outlet_pa/BAR,10,places=6)
    def test_static_insufficiency(self):
        self.assertIsNone(max_unboosted_flow(replace(self.base,inlet_pa=10*BAR)))
    def test_uniform_minimum_diameter(self):
        d=minimum_uniform_diameter(self.base)
        self.assertAlmostEqual(d,.157291877944,places=8)
    def test_theoretical_negative_pressure(self):
        r=simulate(replace(self.base,flow=.04))
        self.assertTrue(any("Nonpositive absolute" in w for w in r.warnings))
        self.assertFalse(r.screening_pass)
    def test_sensitivity(self):
        rows=sensitivity(self.base,"flow",[.01,.02,.03])
        self.assertGreater(rows[0]["outlet_pa"],rows[-1]["outlet_pa"])
    def test_booster_location_infeasible_suction(self):
        c=replace(self.base,flow=0,inlet_pa=5*BAR,required_pa=4*BAR,segments=(Segment(length=1000,elevation_change=100),Segment(length=1000,elevation_change=-100)))
        loc=booster_locations(c)
        self.assertTrue(loc[0]["feasible"])
        self.assertFalse(loc[1]["feasible"])
    def test_thermal_constant_u(self):
        c=replace(self.base,thermal=True,segments=(replace(self.base.segments[0],heat_transfer_u=4),))
        r=simulate(c)
        expected=20+20*math.exp(-4*math.pi*.15*15000/(850*.02*2000))
        self.assertAlmostEqual(r.profile[-1].temperature_c,expected,places=9)
        self.assertGreater(r.friction_pa,simulate(self.base).friction_pa)
    def test_thermal_grid(self):
        c=replace(self.base,thermal=True,segments=(replace(self.base.segments[0],heat_transfer_u=4),))
        a=simulate(replace(c,steps_per_segment=40))
        b=simulate(replace(c,steps_per_segment=80))
        self.assertLess(abs(a.friction_pa-b.friction_pa)/b.friction_pa,.001)
    def test_no_flow_thermal_warning(self):
        r=simulate(replace(self.base,thermal=True,flow=0))
        self.assertTrue(any("advective" in w for w in r.warnings))
    def test_fluid_helpers(self):
        self.assertAlmostEqual(viscosity_at_temperature(.01,.035,40,40),.01)
        self.assertGreater(viscosity_at_temperature(.01,.035,20,40),.01)
        self.assertAlmostEqual(density_from_api(10),999.016)
        self.assertAlmostEqual(oil_pvt_estimate(850,1e5,1e5,8e-10,15,15,.0005),850)
        self.assertEqual(temperature_at_distance(40,20,0,.15,17,2000,15000),40)
    def test_units_roundtrip(self):
        for k,u in (("flow","bbl/d"),("length","ft"),("pressure","psi"),("density","lb/ft3")):
            self.assertAlmostEqual(from_si(to_si(123.4,k,u),k,u),123.4)


if __name__=="__main__": unittest.main()
