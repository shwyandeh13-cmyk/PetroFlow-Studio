"""Create an overview graphic from actual exported results."""
import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/"outputs"
study=json.loads((out/"study.json").read_text())
route=json.loads((out/"thermal_route"/"study.json").read_text())
teal="#07828a"; orange="#d17d44"; slate="#627fa4"; gray="#92a4b0"; green="#209a6e"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,
                     "axes.labelcolor":"#41596a","xtick.color":"#526c7c","ytick.color":"#526c7c","axes.titleweight":"bold"})
fig,axs=plt.subplots(2,2,figsize=(13,9),layout="constrained")
fig.patch.set_facecolor("#f4f8fa")
fig.suptitle("PetroFlow Studio  |  Engineering study results",fontsize=23,fontweight="bold",color="#172a3c",x=.025,ha="left")
for ax in axs.flat:
    ax.set_facecolor("white");ax.grid(color="#e0e8ec",lw=.8);ax.set_axisbelow(True)
    ax.spines[["top","right"]].set_visible(False)
    ax.spines[["bottom","left"]].set_color("#aabec8")
r=study["hydraulics"];ax=axs[0,0]
ax.plot([n["distance_m"]/1000 for n in r["profile"]],[n["pressure_pa"]/1e5 for n in r["profile"]],color=teal,lw=2.7,label="Original case")
rr=route["hydraulics"]["profile"]
ax.plot([n["distance_m"]/1000 for n in rr],[n["pressure_pa"]/1e5 for n in rr],color=slate,lw=2,label="3-segment thermal example")
ax.axhline(study["case"]["required_pa"]/1e5,color=orange,ls="--",label="Outlet target (reference)")
ax.scatter([15],[r["outlet_pa"]/1e5],c=teal,s=65,zorder=4)
ax.set(title="01  Pressure along the route",xlabel="Distance (km)",ylabel="Static gauge pressure (barg)")
ax.legend(fontsize=8,frameon=False)
ax=axs[0,1];rows=study["sensitivity"];q=np.array([i["value"]*3600 for i in rows]);p=np.array([i["outlet_pa"]/1e5 for i in rows])
ax.plot(q,np.where(p>-1.01325,p,np.nan),color=teal,lw=2.7,label="Unboosted pressure")
ax.plot(q,np.where(p<=-1.01325,p,np.nan),color=gray,lw=2,ls="--",label="Nonpositive absolute P")
ax.axhline(10,color=orange,ls="--",label="Required outlet")
qlim=study["unboosted_outlet_flow_limit"]*3600
ax.scatter([qlim,72],[10,r["outlet_pa"]/1e5],color=[green,teal],s=55,zorder=4)
ax.annotate(f"Limit {qlim:.2f} m³/h",(qlim,10),xytext=(-88,28),textcoords="offset points",color=green,fontsize=9,bbox=dict(boxstyle="round,pad=.25",fc="white",ec="none",alpha=.92),arrowprops=dict(arrowstyle="-",color=green,lw=.8))
ax.annotate(f"Design {r['outlet_pa']/1e5:.2f} barg",(72,r["outlet_pa"]/1e5),xytext=(16,-20),textcoords="offset points",color=teal,fontsize=9,bbox=dict(boxstyle="round,pad=.25",fc="white",ec="none",alpha=.92),arrowprops=dict(arrowstyle="-",color=teal,lw=.8))
ax.set(title="02  Flow-rate sensitivity",xlabel="Flow rate (m³/h)",ylabel="Outlet pressure (barg)");ax.legend(fontsize=8,frameon=False)
ax=axs[1,0];pump=study["pump"];q=[i["flow"]*3600 for i in pump["curves"]]
ax.plot(q,[i["pump_head"] for i in pump["curves"]],color=teal,lw=2.5,label="Illustrative pump")
ax.plot(q,[i["system_head"] for i in pump["curves"]],color=orange,lw=2.5,label="System requirement")
pt=pump["points"][0];ax.scatter([pt["flow"]*3600],[pt["head_m"]],c=green,s=65,zorder=4)
ax.annotate(f"{pt['flow']*3600:.2f} m³/h · {pt['head_m']:.1f} m",(pt["flow"]*3600,pt["head_m"]),xytext=(22,-34),textcoords="offset points",color=green,fontsize=9,bbox=dict(boxstyle="round,pad=.25",fc="white",ec="none",alpha=.92),arrowprops=dict(arrowstyle="-",color=green,lw=.8))
ax.set(title="03  Pump and system curves",xlabel="Flow rate (m³/h)",ylabel="Head (m)");ax.legend(fontsize=8,frameon=False)
ax=axs[1,1];econ=study["economics"];rows=econ["rows"]
diam=[i["diameter"]*1000 for i in rows];ax.plot(diam,[i["capex"]/1e6 for i in rows],marker="o",color=slate,label="CAPEX")
ax.plot(diam,[i["discounted_opex"]/1e6 for i in rows],marker="o",color=orange,label="PV OPEX")
ax.plot(diam,[i["life_cycle_cost"]/1e6 for i in rows],marker="o",color=teal,lw=2.6,label="Life-cycle cost")
best=econ["best"];ax.scatter([best["diameter"]*1000],[best["life_cycle_cost"]/1e6],c=green,s=85,zorder=5)
ax.annotate(f"{best['diameter']*1000:.0f} mm · lowest feasible",(best["diameter"]*1000,best["life_cycle_cost"]/1e6),xytext=(-16,28),textcoords="offset points",fontsize=9,color=green,bbox=dict(boxstyle="round,pad=.25",fc="white",ec="none",alpha=.92),arrowprops=dict(arrowstyle="-",color=green,lw=.8))
bad=[i for i in rows if not i["feasible"]]
if bad: ax.scatter([i["diameter"]*1000 for i in bad],[i["life_cycle_cost"]/1e6 for i in bad],marker="x",c="#b95042",s=65,zorder=5,label="Constraint violation")
ax.set(title="04  Diameter cost screening",xlabel="Internal diameter (mm)",ylabel="Illustrative cost (million USD)");ax.legend(fontsize=8,frameon=False)
fig.savefig(out/"study-overview.png",dpi=150)
plt.close(fig)
