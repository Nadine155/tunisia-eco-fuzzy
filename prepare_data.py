import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/tunisia_eco_sites.csv")

print(df.head())
print(df.info())
print(df.describe())
print(df.isnull().sum())

df = df.drop_duplicates(subset=["site_id", "region", "season"])

num_cols = [
    "air_pollution_aqi", "water_salinity", "soil_moisture", "soil_erosion",
    "vegetation_cover", "biodiversity_index", "heat_stress", "coastal_runoff",
    "groundwater_depletion", "fire_hazard"
]
for col in num_cols:
    df[col] = df[col].fillna(df[col].mean())

df["season"] = df["season"].replace({"Summer": "Ete", "Spring": "Printemps", "Autumn": "Automne"})

bins = [0, 40, 70, 100]
labels = ["Low", "Medium", "High"]
df["heat_level"] = pd.cut(df["heat_stress"], bins=bins, labels=labels, include_lowest=True)

print(df.groupby("heat_level", observed=False)[["heat_stress", "water_salinity"]].mean())
df.to_csv("outputs/clean_tunisia_sites.csv", index=False)

heat_counts = df["heat_level"].value_counts().reindex(labels, fill_value=0)
fig, ax = plt.subplots(figsize=(8, 5.5))
heat_counts.plot(
    kind="bar",
    ax=ax,
    color=["#0072B2", "#E69F00", "#D55E00"],
    edgecolor="white",
    linewidth=0.8,
)
fig.suptitle("Sites by Heat-Stress Category", fontsize=17, fontweight="bold")
fig.text(
    0.5,
    0.91,
    "Cleaned unique sites (n={}); Low 0-40, Medium >40-70, High >70 index points".format(
        len(df)
    ),
    ha="center",
    fontsize=11,
)
ax.set_xlabel("Heat-stress band (index points)")
ax.set_ylabel("Number of sites")
ax.tick_params(axis="both", labelsize=11)
ax.bar_label(ax.containers[0], padding=3)
ax.set_ylim(0, max(heat_counts.max() + 1, 2))
fig.tight_layout(rect=(0, 0, 1, 0.88))
fig.savefig("outputs/heat_levels_bar.png", dpi=300, bbox_inches="tight")
plt.close(fig)

season_counts = df["season"].value_counts()
season_order = ["Ete", "Printemps", "Automne"]
season_counts = season_counts.reindex(
    [season for season in season_order if season in season_counts.index]
)
fig, ax = plt.subplots(figsize=(8, 6.5))
ax.pie(
    season_counts.values,
    autopct="%.1f%%",
    startangle=90,
    counterclock=False,
    labels=[f"{season} (n={count})" for season, count in season_counts.items()],
    colors=["#0072B2", "#E69F00", "#CC79A7"],
    wedgeprops={"edgecolor": "white", "linewidth": 1.2},
    labeldistance=1.08,
    pctdistance=0.68,
    textprops={"fontsize": 12},
)
ax.set_ylabel("")
fig.suptitle("Site Records by Season", fontsize=17, fontweight="bold")
fig.text(
    0.5,
    0.92,
    "Cleaned unique sites (n={}); labels show count and share".format(len(df)),
    ha="center",
    fontsize=11,
)
ax.axis("equal")
fig.tight_layout(rect=(0, 0, 1, 0.88))
fig.savefig("outputs/seasons_pie.png", dpi=300, bbox_inches="tight")
plt.close(fig)
