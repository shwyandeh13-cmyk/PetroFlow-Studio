"""Generate reproducible examples and comparison data from the application."""
from dataclasses import asdict,replace
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from petroflow.models import Case,Segment
from petroflow.study import default_study,run_study
from petroflow.io import write_json,write_csv

root=Path(__file__).resolve().parents[1]
data=root/"data"
base=default_study()
write_json(data/"base_case.json",base["case"])
write_json(data/"base_study.json",base)
write_csv(data/"example_pump_curve.csv",base["pump"]["points"])
write_csv(data/"example_diameters.csv",base["diameters"])
write_csv(data/"example_phases.csv",base["phases"])
seg=Segment()
route=(
    replace(seg,name="Rising section",length=4000,elevation_change=85,minor_k=3,heat_transfer_u=3),
    replace(seg,name="Valley section",length=6000,elevation_change=-65,minor_k=4,diameter=.16,heat_transfer_u=4),
    replace(seg,name="Separator section",length=5000,elevation_change=10,minor_k=3,diameter=.15,heat_transfer_u=3))
demo=default_study()
demo["case"]=asdict(replace(Case(),segments=route,thermal=True))
write_json(data/"thermal_route_case.json",demo["case"])
write_json(data/"thermal_route_study.json",demo)
write_csv(data/"example_route.csv",[asdict(s) for s in route])
out=root/"outputs"/"thermal_route"
out.mkdir(exist_ok=True)
result=run_study(demo)
write_json(out/"study.json",result)
write_csv(out/"profile.csv",result["hydraulics"]["profile"])
write_csv(out/"diameter_options.csv",result["economics"]["rows"])
write_csv(out/"sensitivity.csv",result["sensitivity"])
print("Sample route outlet:",result["hydraulics"]["outlet_pa"]/1e5,"barg, outlet T:",result["hydraulics"]["profile"][-1]["temperature_c"],"°C")
