"""
COVID-19 Data Visualizations
Recreates the analyses from Covid_Data_Analysis_06.05.2022.sql as charts.
Data source: Our World in Data (https://ourworldindata.org)
"""
import os
import urllib.request
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 120

DATA_FILE = "owid-covid-data.csv"
DATA_URL = ("https://raw.githubusercontent.com/owid/covid-19-data/"
            "master/public/data/owid-covid-data.csv")

# Dataset is large (~90 MB) and gitignored; download it on first run.
if not os.path.exists(DATA_FILE):
    print(f"Downloading dataset from {DATA_URL} ...")
    urllib.request.urlretrieve(DATA_URL, DATA_FILE)

df = pd.read_csv(DATA_FILE, parse_dates=["date"])

# In OWID data, rows where `continent` is null are aggregates (continents,
# income groups, World). Country-level rows have a non-null continent.
countries = df[df["continent"].notna()].copy()

charts = []

# ------------------------------------------------------------------
# 1. Turkey: likelihood of dying if you contract COVID (death %)
#    SQL: (total_deaths/total_cases)*100  WHERE location like '%Turkey'
# ------------------------------------------------------------------
tur = countries[countries["location"] == "Turkey"].copy()
tur["death_percentage"] = tur["total_deaths"] / tur["total_cases"] * 100

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(tur["date"], tur["death_percentage"], color="#c0392b", lw=2)
ax.set_title("Turkey — COVID Death Percentage Over Time\n(Likelihood of dying if infected)")
ax.set_xlabel("Date"); ax.set_ylabel("Total Deaths / Total Cases (%)")
fig.tight_layout(); fig.savefig("chart_1_turkey_death_pct.png"); charts.append("chart_1_turkey_death_pct.png")
plt.close(fig)

# ------------------------------------------------------------------
# 2. Turkey: percent of population infected over time
#    SQL: (total_cases/Population)*100  WHERE location like '%Turkey'
# ------------------------------------------------------------------
tur["pct_infected"] = tur["total_cases"] / tur["population"] * 100
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(tur["date"], tur["pct_infected"], color="#2980b9", lw=2)
ax.fill_between(tur["date"], tur["pct_infected"], color="#2980b9", alpha=0.15)
ax.set_title("Turkey — Percent of Population Infected Over Time")
ax.set_xlabel("Date"); ax.set_ylabel("Percent of Population Infected (%)")
fig.tight_layout(); fig.savefig("chart_2_turkey_pct_infected.png"); charts.append("chart_2_turkey_pct_infected.png")
plt.close(fig)

# ------------------------------------------------------------------
# 3. Countries with highest infection rate compared to population (Top 15)
#    SQL: Max(total_cases/Population)*100 GROUP BY Location ORDER BY desc
# ------------------------------------------------------------------
infect = (countries.groupby("location")
          .apply(lambda g: pd.Series({
              "population": g["population"].max(),
              "highest_infection_count": g["total_cases"].max(),
          }), include_groups=False)
          .reset_index())
infect["pct_pop_infected"] = infect["highest_infection_count"] / infect["population"] * 100
top_inf = infect.sort_values("pct_pop_infected", ascending=False).head(15)

fig, ax = plt.subplots(figsize=(10, 7))
sns.barplot(data=top_inf, y="location", x="pct_pop_infected", palette="viridis", ax=ax)
ax.set_title("Top 15 Countries by Percent of Population Infected")
ax.set_xlabel("Percent of Population Infected (%)"); ax.set_ylabel("")
fig.tight_layout(); fig.savefig("chart_3_top_infection_rate.png"); charts.append("chart_3_top_infection_rate.png")
plt.close(fig)

# ------------------------------------------------------------------
# 4. Countries with the highest total death count (Top 15)
#    SQL: Max(CAST(total_deaths as int)) GROUP BY Location ORDER BY desc
# ------------------------------------------------------------------
deaths = (countries.groupby("location")["total_deaths"].max()
          .sort_values(ascending=False).head(15).reset_index())
fig, ax = plt.subplots(figsize=(10, 7))
sns.barplot(data=deaths, y="location", x="total_deaths", palette="rocket", ax=ax)
ax.set_title("Top 15 Countries by Total Death Count")
ax.set_xlabel("Total Deaths"); ax.set_ylabel("")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
fig.tight_layout(); fig.savefig("chart_4_top_death_count.png"); charts.append("chart_4_top_death_count.png")
plt.close(fig)

# ------------------------------------------------------------------
# 5. Continents with the highest death count
#    SQL: WHERE continent is null AND location not like '%income%'
# ------------------------------------------------------------------
cont_rows = df[df["continent"].isna() & ~df["location"].str.contains("income", case=False, na=False)]
cont = (cont_rows.groupby("location")["total_deaths"].max()
        .sort_values(ascending=False))
# keep the 6 continents + World
cont = cont[cont.index.isin(["World", "Europe", "Asia", "North America",
                             "South America", "Africa", "Oceania"])]
fig, ax = plt.subplots(figsize=(10, 6))
sns.barplot(x=cont.index, y=cont.values, palette="mako", ax=ax)
ax.set_title("Total Death Count by Continent")
ax.set_xlabel(""); ax.set_ylabel("Total Deaths")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
fig.tight_layout(); fig.savefig("chart_5_deaths_by_continent.png"); charts.append("chart_5_deaths_by_continent.png")
plt.close(fig)

# ------------------------------------------------------------------
# 6. Global numbers: daily new cases & new deaths + global death %
#    SQL: SUM(new_cases), SUM(new_deaths), death% GROUP BY date
# ------------------------------------------------------------------
import numpy as np
# Later OWID data is reported in weekly batches (many daily values are 0),
# so resample to weekly sums for a clean, artifact-free global trend.
glob = (countries.groupby("date")
        .agg(new_cases=("new_cases", "sum"), new_deaths=("new_deaths", "sum"))
        .resample("W").sum().reset_index())
glob["death_pct"] = glob["new_deaths"] / glob["new_cases"].replace(0, np.nan) * 100
glob["death_pct"] = pd.to_numeric(glob["death_pct"], errors="coerce")

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
ax1.plot(glob["date"], glob["new_cases"], color="#2980b9", lw=1.5, label="New cases")
ax1b = ax1.twinx()
ax1b.plot(glob["date"], glob["new_deaths"], color="#c0392b", lw=1.5, label="New deaths")
ax1.set_ylabel("Weekly New Cases", color="#2980b9"); ax1b.set_ylabel("Weekly New Deaths", color="#c0392b")
ax1.set_title("Global Weekly New Cases vs New Deaths")
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
ax2.plot(glob["date"], glob["death_pct"], color="#8e44ad", lw=1.5)
ax2.set_ylim(0, 8)
ax2.set_title("Global Death Percentage Over Time (weekly new_deaths / new_cases)")
ax2.set_xlabel("Date"); ax2.set_ylabel("Death %")
fig.tight_layout(); fig.savefig("chart_6_global_numbers.png"); charts.append("chart_6_global_numbers.png")
plt.close(fig)

# ------------------------------------------------------------------
# 7. Turkey: rolling people vaccinated vs population
#    SQL CTE: SUM(new_vaccinations) OVER (Partition by location Order by date)
# ------------------------------------------------------------------
tur = tur.sort_values("date")
tur["rolling_vaccinated"] = tur["new_vaccinations"].fillna(0).cumsum()
tur["pct_vaccinated_doses"] = tur["rolling_vaccinated"] / tur["population"] * 100
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(tur["date"], tur["pct_vaccinated_doses"], color="#27ae60", lw=2)
ax.axhline(100, ls="--", color="gray", lw=1)
ax.set_title("Turkey — Rolling Vaccine Doses as % of Population\n(>100% means people received 2nd/3rd doses)")
ax.set_xlabel("Date"); ax.set_ylabel("Cumulative Doses / Population (%)")
fig.tight_layout(); fig.savefig("chart_7_turkey_vaccinated.png"); charts.append("chart_7_turkey_vaccinated.png")
plt.close(fig)

print("Generated charts:")
for c in charts:
    print(" -", c)
