"""Optional Streamlit front end. Run: streamlit run streamlit_app.py."""
import json
import streamlit as st
import pandas as pd
from petroflow.study import default_study,run_study
from petroflow.validation import benchmarks,compare_external

st.set_page_config(page_title="PetroFlow Studio",page_icon="💧",layout="wide")
st.title("PetroFlow Studio")
st.caption("v4.1 · Educational pipeline simulation and design screening")
st.warning("Assumed costs, pump curves and phase properties are illustrative. No HYSYS or field validation is bundled.")
if "config" not in st.session_state:
    st.session_state.config=json.dumps(default_study(),indent=2)
if "study" not in st.session_state:
    st.session_state.study=run_study(default_study())
    st.session_state.solved=default_study()
with st.sidebar:
    st.header("Scenario")
    uploaded=st.file_uploader("Load complete study JSON",type="json")
    if uploaded is not None and st.button("Load uploaded study"):
        try:
            st.session_state.config=json.dumps(json.loads(uploaded.getvalue()),indent=2)
        except (ValueError,TypeError) as exc:
            st.error(str(exc))
    st.download_button("Download solved scenario",json.dumps(st.session_state.solved,indent=2),"scenario.json","application/json")
    st.caption("SI units internally: m³/s, m, Pa gauge, kg/m³, Pa·s.")
with st.expander("Edit complete study inputs (JSON)",expanded=False):
    st.text_area("Case, pipe segments, pump curve, costs, phases and sensitivity",key="config",height=440)
if st.button("Run study",type="primary"):
    try:
        config=json.loads(st.session_state.config)
        st.session_state.study=run_study(config)
        st.session_state.solved=config
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        st.error(str(exc))
s=st.session_state.study;r=s["hydraulics"]
a,b,c,d=st.columns(4)
a.metric("Outlet pressure",f"{r['outlet_pa']/1e5:.3f} barg")
b.metric("Additional boost",f"{r['required_boost_pa']/1e5:.3f} bar")
c.metric("Pump shaft power",f"{r['required_shaft_kw']:.3f} kW")
d.metric("Additional electrical power",f"{r['required_electric_kw']:.3f} kW")
for w in r["warnings"]:st.warning(w)
overview,route,pump,econ,multi,val=st.tabs(["Hydraulics","Route & thermal","Pumps","Economics","Multiphase & PVT","Validation & exports"])
profile=pd.DataFrame(r["profile"])
profile["distance_km"]=profile["distance_m"]/1000
profile["pressure_barg"]=profile["pressure_pa"]/1e5
with overview:
    st.line_chart(profile[["distance_km","pressure_barg"]],x="distance_km",y="pressure_barg")
    sens=pd.DataFrame(s["sensitivity"]);sens["outlet_barg"]=sens["outlet_pa"]/1e5
    st.line_chart(sens,x="value",y="outlet_barg")
    st.write("Unboosted outlet-only flow limit (m³/s):",s["unboosted_outlet_flow_limit"])
with route:
    st.line_chart(profile,x="distance_km",y="elevation_m")
    st.line_chart(profile,x="distance_km",y="temperature_c")
    st.dataframe(pd.DataFrame(r["segments"]),use_container_width=True)
with pump:
    st.caption(s["pump"].get("note",""))
    if s["pump"]["curves"]:
        st.line_chart(pd.DataFrame(s["pump"]["curves"]),x="flow",y=["pump_head","system_head"])
    st.dataframe(pd.DataFrame(s["pump"]["points"]),use_container_width=True)
    st.dataframe(pd.DataFrame(s["boosters"]),use_container_width=True)
with econ:
    frame=pd.DataFrame(s["economics"]["rows"])
    st.line_chart(frame,x="diameter",y=["capex","discounted_opex","life_cycle_cost"])
    st.dataframe(frame,use_container_width=True)
    st.write("Lowest-cost feasible option:",s["economics"]["best"])
with multi:
    st.write({k:v for k,v in s["multiphase"].items() if k not in ("profile","warnings")})
    for w in s["multiphase"]["warnings"]:st.warning(w)
    st.write("Separate API/PVT estimate:",s["pvt"])
with val:
    st.dataframe(pd.DataFrame(benchmarks()),use_container_width=True)
    ref=st.number_input("Reference separator pressure (barg)",value=None)
    if ref is not None:
        from petroflow.io import case_from_dict
        st.json(compare_external(case_from_dict(s["case"]),ref))
    st.download_button("Profile CSV",profile.to_csv(index=False),"profile.csv","text/csv")
    st.download_button("Study JSON",json.dumps(s,indent=2),"study.json","application/json")
    st.download_button("Diameter options CSV",pd.DataFrame(s["economics"]["rows"]).to_csv(index=False),"diameter_options.csv","text/csv")
