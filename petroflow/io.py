"""Portable scenario JSON, route CSV and result export."""
from dataclasses import asdict
import csv
import json
from pathlib import Path
from .models import Case, Fluid, Segment
from .pump import PumpCurve, PumpPoint
from .economics import DiameterOption, EconomicInputs
from .multiphase import Phase


def case_from_dict(data):
    data=dict(data)
    if "fluid" in data: data["fluid"]=Fluid(**data["fluid"])
    if "segments" in data: data["segments"]=tuple(Segment(**s) for s in data["segments"])
    return Case(**data)


def case_to_dict(case):
    return asdict(case)


def read_case(path):
    return case_from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def read_route_csv(path):
    with open(path,newline="",encoding="utf-8-sig") as file:
        fields={"length","diameter","roughness","elevation_change","minor_k","ambient_c","heat_transfer_u","pump_head_m","pump_efficiency"}
        return tuple(Segment(**{k:float(v) if k in fields else v for k,v in row.items() if v not in (None,"")})
                     for row in csv.DictReader(file))


def curve_from_rows(rows,name="Illustrative curve"):
    return PumpCurve(tuple(PumpPoint(**p) for p in rows),name)


def write_json(path,data):
    Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")


def write_csv(path,rows):
    rows=list(rows)
    if not rows: raise ValueError("No rows to export.")
    with open(path,"w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
