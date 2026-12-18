"""Optional Matplotlib output; dashboard uses browser-native Canvas charts."""
from .models import BAR,ATM

def save_chart(study,path,show=False):
    import matplotlib.pyplot as plt
    import math
    rows=study["sensitivity"]; x=[r["value"] for r in rows]; p=[r["outlet_pa"]/BAR for r in rows]
    valid=[y if y>-ATM/BAR else math.nan for y in p]
    invalid=[y if y<=-ATM/BAR else math.nan for y in p]
    fig,ax=plt.subplots(figsize=(10.5,5.8),layout="constrained")
    fig.patch.set_facecolor("#f6f8fb")
    ax.plot(x,valid,color="#0d7082",lw=2.7,label="Outlet pressure")
    if any(math.isfinite(v) for v in invalid): ax.plot(x,invalid,color="#8391a4",ls="--",label="Nonpositive absolute pressure: extrapolation")
    ax.axhline(study["case"]["required_pa"]/BAR,color="#cf6944",ls="--",label="Required outlet")
    ax.set(title="PetroFlow Studio | Hydraulic sensitivity",xlabel=study["sensitivity_parameter"]+" (SI)",ylabel="Outlet pressure (barg)")
    ax.grid(alpha=.18);ax.spines[["top","right"]].set_visible(False);ax.legend()
    fig.savefig(path,dpi=180)
    if show: plt.show()
    plt.close(fig)
