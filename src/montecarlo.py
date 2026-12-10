"""Monte Carlo: ¿cuántas personas Piscis de la cohorte 2001 viven 'cerca de Estocolmo' en dic-2026?

Fuentes de incertidumbre modeladas:
  1. Migración sep→dic 2026: ratio dic/sep empírico de la edad 25 en el condado (2012-2024, SCB).
  2. Cuota de nacidos en el extranjero por sexo (SCB 2025, edad 24 = cohorte 2001) ± deriva.
  3. Fracción Piscis de los nacidos en Suecia: reparto dentro del mes (uniforme vs. interpolado día a día)
     + ruido por estacionalidad regional.
  4. Fracción Piscis de los nacidos fuera: prior U(6,5%, 8,7%) (fechas de nacimiento amontonadas el 1-ene).
  5. Ruido binomial (quién cae en Piscis es aleatorio aunque conozcas p).
  6. Geografía: escenarios municipio / condado / condado + Uppsala.
"""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
d = json.load(open(ROOT / "data" / "scb_snapshot.json"))
RES = ROOT / "results"
rng = np.random.default_rng(2001)
S = 200_000

# ---------- datos ----------
def pop(region, age, sex, t):
    return sum(float(r["value"]) for r in d["monthly"]
               if r["Region"] == region and r["Alder"] == age and r["Kon"] == sex and r["Tid"] == t)

N_sep = {reg: {s: pop(reg, "25", s, "2026M09") for s in ("1", "2")} for reg in ("0180", "01", "03")}

ratios = []
for y in range(2012, 2025):
    v = {r["Tid"]: float(r["value"]) for r in d["hist_sep_dec"] if r["Alder"] == "25" and r["Tid"].startswith(str(y))}
    ratios.append(v[f"{y}M12"] / v[f"{y}M09"])
ratios = np.array(ratios)

fb = {r["Kon"] + r["Fodelseregion"]: float(r["value"]) for r in d["foreign_2025"] if r["Alder"] == "24"}
share_fb = {s: fb[s + "11"] / (fb[s + "09"] + fb[s + "11"]) for s in ("1", "2")}

births = np.array([float(r["value"]) for r in sorted((r for r in d["births"] if r["Tid"] == "2001"), key=lambda r: r["Manad"])])
days = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])

# ---------- fracción Piscis (nacidos en Suecia) ----------
def pisces_share(daily):
    # Piscis = 19-feb (día 50) a 20-mar (día 79), 1-indexado en 2001
    return daily[49:79].sum() / daily.sum()

uniform_daily = np.repeat(births / days, days)
# interpolación lineal entre puntos medios de cada mes (tasa diaria), reescalada para conservar cada total mensual
mid = np.cumsum(days) - days / 2
rate = births / days
x = np.arange(365) + 0.5
interp = np.interp(x, np.r_[mid[-1] - 365, mid, mid[0] + 365], np.r_[rate[-1], rate, rate[0]])
edges = np.r_[0, np.cumsum(days)]
for m in range(12):
    seg = slice(edges[m], edges[m + 1])
    interp[seg] *= births[m] / interp[seg].sum()
p_uni, p_int = pisces_share(uniform_daily), pisces_share(interp)
lo_se, hi_se = sorted((p_uni, p_int))
print(f"p Piscis nacidos en Suecia: uniforme-en-mes {p_uni:.4%} | interpolado {p_int:.4%}")
print(f"cuota nacidos fuera (cohorte 2001, 2025): H {share_fb['1']:.1%}  M {share_fb['2']:.1%}")
print(f"ratio sep→dic edad 25 (2012-24): {ratios.min():.4f}–{ratios.max():.4f}, mediana {np.median(ratios):.4f}")

# ---------- simulación ----------
def simulate(N_by_sex):
    r = rng.choice(ratios, S) + rng.normal(0, 0.002, S)          # 1. migración sep→dic
    p_se = rng.uniform(lo_se, hi_se, S) + rng.normal(0, 0.0015, S)  # 3. reparto dentro del mes + regional
    p_fb = rng.uniform(0.065, 0.087, S)                           # 4. prior nacidos fuera
    out = {}
    for s, n in N_by_sex.items():
        N = np.round(n * r).astype(int)
        f = np.clip(share_fb[s] + 0.005 + rng.normal(0, 0.01, S), 0, 1)  # 2. cuota extranjeros (+ deriva 2026)
        p = (1 - f) * p_se + f * p_fb
        out[s] = rng.binomial(N, p)                               # 5. ruido binomial
    out["T"] = out["1"] + out["2"]
    return out

def q(a):
    return np.percentile(a, [5, 50, 95]).round().astype(int)

res = simulate(N_sep["01"])
print("\n== Condado de Estocolmo (escenario principal), dic-2026 ==")
for k, name in (("T", "Total"), ("1", "Hombres"), ("2", "Mujeres")):
    lo, med, hi = q(res[k]); print(f"{name:8s} mediana {med:>5,}   90%: {lo:,}–{hi:,}")

print("\n== Escenarios de 'cerca de Estocolmo' ==")
scen = {
    "Municipio de Estocolmo": N_sep["0180"],
    "Condado de Estocolmo": N_sep["01"],
    "Condado + Uppsala": {s: N_sep["01"][s] + N_sep["03"][s] for s in ("1", "2")},
}
scen_res = {}
for name, n in scen.items():
    o = simulate(n); scen_res[name] = q(o["T"])
    lo, med, hi = scen_res[name]
    print(f"{name:24s} cohorte sep {sum(n.values()):>7,.0f}   Piscis mediana {med:>5,}  90%: {lo:,}–{hi:,}")

# Mezcla: no sabemos qué radio usa Spotify → 25% municipio, 50% condado, 25% condado+Uppsala
pick = rng.choice(3, S, p=[0.25, 0.5, 0.25])
mix_parts = [simulate(n)["T"] for n in scen.values()]
mix = np.choose(pick, mix_parts)
lo, med, hi = q(mix)
print(f"\nMezcla geográfica (25/50/25)   mediana {med:,}   90%: {lo:,}–{hi:,}")

# Varianza: qué fuente pesa más (one-at-a-time, condado)
print("\n== Contribución a la anchura (sd) en el condado ==")
base_sd = res["T"].std()
print(f"sd total {base_sd:.0f}")

json.dump({"county": {k: q(v).tolist() for k, v in res.items()},
           "scenarios": {k: v.tolist() for k, v in scen_res.items()},
           "mix": q(mix).tolist(), "p_se": [p_uni, p_int], "share_fb": share_fb,
           "N_sep": N_sep}, open(RES / "mc_results.json", "w"), indent=1)

# ---------- gráfico ----------
BG, FG, MUTED, LIME, PINK = "#121212", "#FFFFFF", "#B3B3B3", "#CDF564", "#FF4FA3"
lo, med, hi = q(res["T"])
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
bins = np.arange(res["T"].min(), res["T"].max() + 10, 10)
cnt, edges_h, patches = ax.hist(res["T"], bins=bins, color="#4A4A4A", edgecolor=BG, linewidth=0.8)
for pch, left in zip(patches, edges_h[:-1]):
    if lo <= left <= hi:
        pch.set_facecolor(LIME)
ax.axvline(med, color=FG, lw=2)
ax.axvline(2205, color=PINK, lw=2, ls=(0, (4, 3)))
ytop = cnt.max()
ax.text(med, ytop * 1.04, f"mediana {med:,}".replace(",", "."), color=FG, ha="center", fontsize=12, fontweight="bold")
ax.text(2205 + 8, ytop * 0.85, "estimación anterior\n≈2.205 (datos 2024)", color=PINK, ha="left", fontsize=10)
ax.set_xlim(2150, max(res["T"].max(), 2700))
ax.text((lo + hi) / 2, -ytop * 0.16, f"90% de las simulaciones: {lo:,} – {hi:,}".replace(",", "."),
        color=LIME, ha="center", fontsize=11, fontweight="bold", transform=ax.transData, clip_on=False)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#555555")
ax.tick_params(colors=MUTED, labelsize=10)
ax.set_yticks([])
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".")))
fig.text(0.04, 0.95, "¿Cuántos Piscis de 25 años viven cerca de Estocolmo?", color=FG, fontsize=16, fontweight="bold")
fig.text(0.04, 0.905, f"{S:,}".replace(",", ".") + " simulaciones Monte Carlo · condado de Estocolmo, diciembre 2026",
         color=MUTED, fontsize=11)
fig.text(0.04, 0.02, "Fuente: SCB (población mensual 2026M09, nacimientos por mes 2001, país de nacimiento 2025). "
         "Incertidumbre: migración, extranjeros, reparto dentro del mes, ruido binomial.", color="#808080", fontsize=7.5)
plt.tight_layout(rect=(0.02, 0.07, 0.98, 0.88))
plt.savefig(RES / "montecarlo_piscis.png", facecolor=BG)
print("\nguardado", RES / "montecarlo_piscis.png")
