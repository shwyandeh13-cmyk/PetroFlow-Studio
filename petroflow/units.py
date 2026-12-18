"""Unit conversions for UI and CLI; internal quantities always SI."""
FACTORS = {
    "flow":{"m3/s":1,"m3/h":1/3600,"bbl/d":0.158987294928/86400,"gpm (US)":0.003785411784/60},
    "length":{"m":1,"km":1000,"ft":0.3048,"mi":1609.344},
    "diameter":{"m":1,"mm":.001,"in":.0254},
    "pressure":{"Pa":1,"bar":1e5,"psi":6894.757293168},
    "viscosity":{"Pa.s":1,"cP":.001},
    "density":{"kg/m3":1,"lb/ft3":16.01846337396},
    "power":{"kW":1,"hp":.745699871582},
}
def to_si(value,kind,unit):
    return value*FACTORS[kind][unit]
def from_si(value,kind,unit):
    return value/FACTORS[kind][unit]
