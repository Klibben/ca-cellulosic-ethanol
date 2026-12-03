"""
P-median facility siting model — California cellulosic ethanol plants.

Supply nodes : county centroids from ca_counties.gpkg, weighted by total_BDT_yr
               (master_feedstock_by_county.csv)
Demand points: all 659 E85 stations in ca_e85_stations.gpkg, equal weight
Candidates   : the 58 county centroids
CRS          : EPSG:3310 (California Albers, metres) — straight-line distances

Objective (both terms normalised to km so the weights are comparable):
    min  α · F  +  β · D
    F = Σ_i Σ_j w_i · d_ij · x_ij / Σ_i w_i   (BDT-weighted mean haul distance, km)
    D = Σ_k Σ_j d_kj · z_kj / K               (mean station-to-nearest-plant distance, km)
    α = 0.7, β = 0.3

Constraints:
    Σ_j y_j = p                      open exactly p plants
    Σ_j x_ij = 1   ∀ i               each supply county ships to one plant
    Σ_j z_kj = 1   ∀ k               each station is served by one plant
    x_ij ≤ y_j,  z_kj ≤ y_j          only open plants can be used
    y binary; x, z continuous in [0,1] (integral at optimum for uncapacitated p-median)

Usage: python facility_siting_pmedian.py [project_root]
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pulp
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from scipy.spatial.distance import cdist

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT_MAPS = ROOT / "outputs" / "maps"
OUT_REP = ROOT / "outputs" / "reports"
OUT_MAPS.mkdir(parents=True, exist_ok=True)
OUT_REP.mkdir(parents=True, exist_ok=True)

ALPHA, BETA = 0.7, 0.3
CRS = "EPSG:3310"
OPERATING_DAYS = 350  # for BDT/day comparison against plan size tiers

# ---------------------------------------------------------------- data
feed = pd.read_csv(PROC / "master_feedstock_by_county.csv")
counties = gpd.read_file(PROC / "ca_counties.gpkg").to_crs(CRS)
stations = gpd.read_file(PROC / "ca_e85_stations.gpkg").to_crs(CRS)

counties = counties.merge(feed[["county", "total_BDT_yr", "total_ag_residue_BDT", "forestry_BDT"]],
                          left_on="NAME", right_on="county", how="left", validate="1:1")
assert counties["total_BDT_yr"].notna().all(), "county name join failed"
counties = counties.sort_values("NAME").reset_index(drop=True)
counties["cx"] = counties.geometry.centroid.x
counties["cy"] = counties.geometry.centroid.y

stations = stations.reset_index(drop=True)   # all 659 E85 stations, equal weight (per CLAUDE.md)

C = counties[["cx", "cy"]].to_numpy()                     # supply nodes == candidates
S = np.column_stack([stations.geometry.x, stations.geometry.y])
w = counties["total_BDT_yr"].to_numpy()
W, K = w.sum(), len(S)
d_sup = cdist(C, C) / 1000.0                              # km, supply i -> candidate j
d_dem = cdist(S, C) / 1000.0                              # km, station k -> candidate j
n, m = len(C), len(C)

print(f"{n} supply/candidate counties | {K} E85 stations | {W:,.0f} BDT/yr total")


# ---------------------------------------------------------------- model
def solve(p, alpha=ALPHA, beta=BETA):
    prob = pulp.LpProblem(f"pmedian_p{p}", pulp.LpMinimize)
    J, I, Kr = range(m), range(n), range(K)
    # PuLP >= 4 creates variables through the problem; older versions use LpVariable.dicts
    mk = prob.add_variable_dicts if hasattr(prob, "add_variable_dicts") else pulp.LpVariable.dicts
    y = mk("y", J, cat="Binary")
    x = mk("x", (I, J), lowBound=0, upBound=1)
    z = mk("z", (Kr, J), lowBound=0, upBound=1)

    F = pulp.lpSum(w[i] * d_sup[i, j] * x[i][j] for i in I for j in J) * (1.0 / W)
    D = pulp.lpSum(d_dem[k, j] * z[k][j] for k in Kr for j in J) * (1.0 / K)
    prob += alpha * F + beta * D

    prob += pulp.lpSum(y[j] for j in J) == p
    for i in I:
        prob += pulp.lpSum(x[i][j] for j in J) == 1
        for j in J:
            prob += x[i][j] <= y[j]
    for k in Kr:
        prob += pulp.lpSum(z[k][j] for j in J) == 1
        for j in J:
            prob += z[k][j] <= y[j]

    # HiGHS if installed (pip install highspy), otherwise PuLP's bundled CBC
    avail = pulp.listSolvers(onlyAvailable=True)
    if "HiGHS" in avail:
        solver = pulp.HiGHS(msg=False, timeLimit=600)
    else:
        solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=600)
    status = prob.solve(solver)
    if hasattr(status, "status"):          # PuLP >= 4 returns an LpSolveStats object
        label = status.status.name
    else:
        label = pulp.LpStatus[status]
    assert label == "Optimal", f"p={p}: solver returned {label}"

    open_j = [j for j in J if y[j].value() > 0.5]
    # recover assignments as nearest open plant (identical to x/z at optimum, avoids float noise)
    sup_assign = np.array(open_j)[d_sup[:, open_j].argmin(axis=1)]
    dem_assign = np.array(open_j)[d_dem[:, open_j].argmin(axis=1)]
    F_val = (w * d_sup[np.arange(n), sup_assign]).sum() / W
    D_val = d_dem[np.arange(K), dem_assign].mean()
    return dict(p=p, open=open_j, sup=sup_assign, dem=dem_assign,
                F=F_val, D=D_val, obj=pulp.value(prob.objective))


results = {p: solve(p) for p in (5, 6, 7)}
# sensitivity runs at p=7 (CLAUDE.md: α/β = 0.5/0.5 and 0.9/0.1)
sens = {(a, b): solve(7, alpha=a, beta=b) for a, b in [(0.5, 0.5), (0.9, 0.1)]}

# ---------------------------------------------------------------- tables
def plant_table(r):
    rows = []
    for rank, j in enumerate(sorted(r["open"], key=lambda j: -w[r["sup"] == j].sum()), 1):
        mask = r["sup"] == j
        bdt = w[mask].sum()
        hauls = d_sup[mask, j]
        st = r["dem"] == j
        pt = gpd.GeoSeries(gpd.points_from_xy([C[j, 0]], [C[j, 1]]), crs=CRS).to_crs(4326)
        rows.append(dict(
            plant_id=rank,
            site_county=counties.at[j, "NAME"],
            x_3310=round(C[j, 0], 1), y_3310=round(C[j, 1], 1),
            lon=round(pt.x[0], 5), lat=round(pt.y[0], 5),
            n_supply_counties=int(mask.sum()),
            supply_counties="; ".join(counties.loc[mask, "NAME"]),
            assigned_BDT_yr=round(bdt),
            assigned_BDT_day=round(bdt / OPERATING_DAYS),
            share_of_state_supply_pct=round(100 * bdt / W, 1),
            ag_residue_BDT_yr=round(counties.loc[mask, "total_ag_residue_BDT"].sum()),
            forestry_BDT_yr=round(counties.loc[mask, "forestry_BDT"].sum()),
            wtd_mean_haul_km=round((w[mask] * hauls).sum() / bdt, 1) if bdt else 0.0,
            max_haul_km=round(hauls.max(), 1),
            n_e85_stations_served=int(st.sum()),
            mean_e85_dist_km=round(d_dem[st, j].mean(), 1) if st.any() else np.nan,
        ))
    return pd.DataFrame(rows)


p7 = plant_table(results[7])
p7.to_csv(PROC / "plant_locations_p7.csv", index=False)

assign = counties[["NAME", "total_BDT_yr"]].copy()
assign["plant_site_county"] = counties["NAME"].to_numpy()[results[7]["sup"]]
assign["haul_km"] = d_sup[np.arange(n), results[7]["sup"]].round(1)
assign.to_csv(PROC / "county_plant_assignment.csv", index=False)

summary = pd.DataFrame([
    dict(scenario=f"p={r['p']} (α=0.7, β=0.3)", p=r["p"],
         sites="; ".join(sorted(counties.loc[r["open"], "NAME"])),
         wtd_mean_haul_km=round(r["F"], 1), mean_e85_dist_km=round(r["D"], 1),
         objective=round(r["obj"], 2))
    for r in list(results.values())
] + [dict(scenario=f"p=7 sensitivity (α={a}, β={b})", p=7,
          sites="; ".join(sorted(counties.loc[rs["open"], "NAME"])),
          wtd_mean_haul_km=round(rs["F"], 1), mean_e85_dist_km=round(rs["D"], 1),
          objective=round(rs["obj"], 2))
    for (a, b), rs in sens.items()])
summary.to_csv(OUT_REP / "pmedian_scenario_summary.csv", index=False)

pd.set_option("display.width", 200, "display.max_columns", 30)
print(p7.drop(columns=["supply_counties", "x_3310", "y_3310"]).to_string(index=False))
print()
print(summary.to_string(index=False))

# ---------------------------------------------------------------- map
r = results[7]
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#8a8984"
seq = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"]
bins = [0, 25_000, 50_000, 75_000, 100_000, 150_000, 210_000]
cmap, norm = ListedColormap(seq), BoundaryNorm(bins, len(seq))

fig, ax = plt.subplots(figsize=(9, 11), dpi=200)
fig.patch.set_facecolor("#fcfcfb")
ax.set_facecolor("#fcfcfb")
counties.plot(ax=ax, column="total_BDT_yr", cmap=cmap, norm=norm,
              edgecolor="#fcfcfb", linewidth=0.8)

# catchment zones: dissolve counties by assigned plant, draw as heavy outlines
counties["plant_j"] = r["sup"]
catch = counties.dissolve(by="plant_j")
catch.boundary.plot(ax=ax, color=INK, linewidth=1.8, zorder=6)

# supply flows
for i in range(n):
    j = r["sup"][i]
    if i != j:
        ax.plot([C[i, 0], C[j, 0]], [C[i, 1], C[j, 1]], color=INK2, lw=0.8, alpha=0.7, zorder=3)
ax.scatter(C[:, 0], C[:, 1], s=6, color=INK2, zorder=4)

# E85 stations
ax.scatter(S[:, 0], S[:, 1], s=7, marker="o", facecolor="#eb6834", edgecolor="#fcfcfb",
           linewidth=0.3, zorder=5)

# plants
for _, row in p7.iterrows():
    ax.scatter(row.x_3310, row.y_3310, s=230, marker="*", color=INK, edgecolor="#fcfcfb",
               linewidth=1.2, zorder=7)
    ax.annotate(f"{row.plant_id}  {row.site_county}\n{row.assigned_BDT_yr/1000:,.0f}k BDT/yr",
                (row.x_3310, row.y_3310), xytext=(9, 6), textcoords="offset points",
                fontsize=7.5, color=INK, zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="#fcfcfb", ec="none", alpha=0.85))

ax.set_axis_off()
ax.set_title("Optimal cellulosic ethanol plant sites, p = 7", loc="left",
             fontsize=14, color=INK, fontweight="bold", pad=22)
ax.text(0, 1.012, f"P-median ILP · 0.7 × feedstock haul + 0.3 × E85 distance · EPSG:3310 · "
        f"BDT-weighted mean haul {r['F']:.0f} km, mean station distance {r['D']:.0f} km",
        transform=ax.transAxes, fontsize=7.5, color=INK2)

sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
cax = fig.add_axes([0.60, 0.80, 0.28, 0.012])
cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
cb.set_ticks(bins)
cb.set_ticklabels(["0", "25k", "50k", "75k", "100k", "150k", "210k"])
cb.ax.tick_params(labelsize=7, colors=INK2, length=0)
cb.outline.set_visible(False)
cax.set_title("County feedstock supply (BDT/yr)", fontsize=8, color=INK2, loc="left")

handles = [
    Line2D([], [], marker="*", ls="", ms=12, color=INK, label="Selected plant site (county centroid)"),
    Line2D([], [], color=INK, lw=1.8, label="Plant catchment zone boundary"),
    Line2D([], [], color=INK2, lw=1, label="Feedstock assignment (straight line)"),
    Line2D([], [], marker="o", ls="", ms=4, mfc="#eb6834", mec="#fcfcfb",
           label=f"E85 station (n = {K})"),
]
leg = ax.legend(handles=handles, loc="lower left", frameon=False, fontsize=8, labelcolor=INK2)
fig.text(0.02, 0.012, "Sources: master_feedstock_by_county.csv; DOE AFDC E85 stations (Sep 2026); "
         "Census TIGER counties. Distances are Euclidean, not road network.",
         fontsize=6.5, color=MUTED)
fig.savefig(OUT_MAPS / "facility_siting_p7.png", bbox_inches="tight", facecolor=fig.get_facecolor())
print("\nWrote", PROC / "plant_locations_p7.csv", "and", OUT_MAPS / "facility_siting_p7.png")
