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

df["heat_level"].value_counts().plot(kind="bar")
plt.title("Tunisia Sites by Heat Stress Level")
plt.tight_layout()
plt.savefig("outputs/heat_levels_bar.png")
plt.close()

df["season"].value_counts().plot(kind="pie", autopct="%%1.1f%%%%")
plt.ylabel("")
plt.title("Records by Season")
plt.tight_layout()
plt.savefig("outputs/seasons_pie.png")
plt.close()
