"""Plains builders: Midwest metros that permit housing at Sun Belt rates.

    uv run --project ../defense-supply-chain-ontology --with openpyxl python _build/plains_builders.py

Downloads the raw files it needs (unchanged, from the Census Bureau, BLS and
Zillow) into PLAINS_RAW if they aren't there, aggregates counties to 2023
metropolitan areas, and writes projects/data/plains.json. Raw files total about
170 MB and stay outside the repo; set PLAINS_RAW to choose where.
"""
from __future__ import annotations

import json, os, subprocess, zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

RAW = Path(os.environ.get("PLAINS_RAW", "D:/Personal_Projects/unexpected-growth/data/raw"))
OUT = Path(__file__).resolve().parents[1] / "projects" / "data"
CENSUS = "https://www2.census.gov"
FILES = {
    "co-est2019-alldata.csv": f"{CENSUS}/programs-surveys/popest/datasets/2010-2019/counties/totals/co-est2019-alldata.csv",
    "co-est2025-alldata.csv": f"{CENSUS}/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv",
    "list1_2023.xlsx": f"{CENSUS}/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx",
    "County_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv":
        "https://files.zillowstatic.com/research/public_csvs/zhvi/County_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv",
    **{f"co{y}a.txt": f"{CENSUS}/econ/bps/County/co{y}a.txt" for y in range(2010, 2026)},
    **{f"{y}_annual_singlefile.zip": f"https://data.bls.gov/cew/data/files/{y}/csv/{y}_annual_singlefile.zip" for y in (2019, 2025)},
}


def fetch() -> None:
    """Download any missing raw file with curl (BLS refuses clients without a user agent)."""
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        if not (RAW / name).exists():
            print("downloading", name)
            subprocess.run(["curl", "-sSL", "--fail", "-A", "Mozilla/5.0 (public-data research script)",
                            "-o", str(RAW / name), url], check=True)


YEARS = range(2010, 2026)
REGION = {"Northeast": "CT ME MA NH RI VT NJ NY PA", "Midwest": "IL IN MI OH WI IA KS MN MO NE ND SD",
          "South": "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX", "West": "AZ CO ID MT NV NM UT WY AK CA HI OR WA"}
ST2REG = {s: r for r, ss in REGION.items() for s in ss.split()}
# Metros dominated by a flagship university, where apartment building often means student housing.
COLLEGE = ["Lafayette-West Lafayette", "Bloomington, IN", "Iowa City", "Champaign-Urbana", "Ann Arbor", "State College",
           "Ithaca", "Columbia, MO", "Lawrence, KS", "Ames, IA", "Manhattan, KS", "Morgantown", "Mankato", "Bloomington, IL"]
FEATURED = ["Sioux Falls", "Fargo", "Rapid City", "Des Moines", "Omaha", "Lincoln", "Madison"]
SUNBELT_REFS = ["Austin", "Nashville", "Dallas", "Phoenix", "Atlanta"]


def popest() -> pd.DataFrame:
    def read(f):
        d = pd.read_csv(RAW / f, encoding="latin-1", dtype={"STATE": str, "COUNTY": str})
        return d[d.SUMLEV == 50].assign(fips=lambda x: x.STATE + x.COUNTY).set_index("fips")
    a, b = read("co-est2019-alldata.csv"), read("co-est2025-alldata.csv")
    p = pd.concat([a[[f"POPESTIMATE{y}" for y in range(2010, 2020)]],
                   b[[f"POPESTIMATE{y}" for y in range(2020, 2026)]]], axis=1)
    p.columns = [f"pop{y}" for y in YEARS]
    p["dom"] = b[[f"DOMESTICMIG{y}" for y in range(2021, 2026)]].sum(1)
    p["intl"] = b[[f"INTERNATIONALMIG{y}" for y in range(2021, 2026)]].sum(1)
    return p


def permits() -> pd.DataFrame:
    frames = []
    for y in YEARS:
        rows = {}
        for line in (RAW / f"co{y}a.txt").read_text(encoding="latin-1").splitlines()[3:]:
            r = line.split(",")
            try:
                rows[r[1].zfill(2) + r[2].zfill(3)] = (sum(float(r[i]) for i in (7, 10, 13, 16)), float(r[16]))
            except (ValueError, IndexError):
                continue
        frames.append(pd.DataFrame(rows, index=[f"u{y}", f"mf{y}"]).T)
    return pd.concat(frames, axis=1)


def qcew(y: int) -> pd.DataFrame:
    z = zipfile.ZipFile(RAW / f"{y}_annual_singlefile.zip")
    d = pd.read_csv(z.open(z.namelist()[0]), dtype={"area_fips": str, "industry_code": str},
                    usecols=["area_fips", "own_code", "industry_code", "agglvl_code", "annual_avg_emplvl", "total_annual_wages"])
    d = d[(d.agglvl_code == 71) & (d.own_code == 5) & (d.industry_code == "10")].set_index("area_fips")
    return d[["annual_avg_emplvl", "total_annual_wages"]].set_axis([f"emp{y}", f"wages{y}"], axis=1)


def zhvi() -> tuple[pd.DataFrame, str]:
    z = pd.read_csv(RAW / "County_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv", dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str})
    z.index = z.StateCodeFIPS.str.zfill(2) + z.MunicipalCodeFIPS.str.zfill(3)
    last = [c for c in z.columns if c[:2] == "20"][-1]
    return z[["2019-12-31", last]].set_axis(["hv19", "hvlast"], axis=1), last


def build() -> None:
    hv, hv_last = zhvi()
    cty = popest().join(permits()).join(qcew(2019)).join(qcew(2025)).join(hv)
    dl = pd.read_excel(RAW / "list1_2023.xlsx", header=2, dtype=str).dropna(subset=["FIPS State Code"])
    dl.index = dl["FIPS State Code"].str.zfill(2) + dl["FIPS County Code"].str.zfill(3)
    dl = dl[dl["Metropolitan/Micropolitan Statistical Area"].str.startswith("Metro")]
    cty = cty.join(dl[["CBSA Code", "CBSA Title"]].set_axis(["cbsa", "title"], axis=1), how="inner")
    # Home values: population-weighted over the counties Zillow covers.
    cty["hv19w"], cty["hvlastw"] = cty.hv19 * cty.pop2025, cty.hvlast * cty.pop2025
    cty["hvpop"] = np.where(cty.hv19.notna() & cty.hvlast.notna(), cty.pop2025, 0)
    sums = [c for c in cty.columns if c not in ("cbsa", "title", "hv19", "hvlast")]
    m = cty.groupby(["cbsa", "title"])[sums].sum(min_count=1).reset_index()

    m["state"] = m.title.str.split(", ").str[-1].str.split("-").str[0]
    m["region"] = m.state.map(ST2REG)
    m["name"] = m.title.str.replace(r"-[^,]*,", ",", regex=True)  # "Fargo, ND-MN"
    m["pop20"] = m.pop2020
    m["permits_pc"] = 1000 * m[[f"u{y}" for y in range(2021, 2026)]].sum(1) / m[[f"pop{y}" for y in range(2021, 2026)]].sum(1)
    m["permits_pc_2010s"] = 1000 * m[[f"u{y}" for y in range(2010, 2020)]].sum(1) / m[[f"pop{y}" for y in range(2010, 2020)]].sum(1)
    m["mf_share"] = m[[f"mf{y}" for y in range(2021, 2026)]].sum(1) / m[[f"u{y}" for y in range(2021, 2026)]].sum(1)
    m["dom_rate"] = 100 * m.dom / m.pop20 / 5
    m["intl_rate"] = 100 * m.intl / m.pop20 / 5
    m["g_pop"] = 100 * ((m.pop2025 / m.pop2020) ** (1 / 5) - 1)
    m["g_jobs"] = 100 * ((m.emp2025 / m.emp2019) ** (1 / 6) - 1)
    m["pay25"] = m.wages2025 / m.emp2025
    m["hv19"], m["hvlast"] = m.hv19w / m.hvpop, m.hvlastw / m.hvpop
    yrs_hv = (pd.Timestamp(hv_last) - pd.Timestamp("2019-12-31")).days / 365.25
    m["g_home"] = 100 * ((m.hvlast / m.hv19) ** (1 / yrs_hv) - 1)
    m["hv_to_pay"] = m.hvlast / m.pay25
    m["college"] = m.title.apply(lambda t: any(t.startswith(c.split(",")[0]) and (c.split(", ")[-1] in t if "," in c else True) for c in COLLEGE))
    m["sunbelt"] = m.region.isin(["South", "West"])
    m = m[m.pop20 >= 100_000].copy()

    big_sb = m[m.sunbelt & (m.pop20 > 250_000)]
    ref = {"sunbelt_median": big_sb.permits_pc.median(), "sunbelt_p75": big_sb.permits_pc.quantile(0.75),
           "mwne_median": m[~m.sunbelt].permits_pc.median()}
    builders = m[~m.sunbelt & (m.permits_pc > ref["sunbelt_median"])].sort_values("permits_pc", ascending=False)

    # What did building buy? Home-price growth on permits, holding demand and region fixed.
    d = m.dropna(subset=["g_home", "g_jobs", "dom_rate", "intl_rate"]).assign(lpop=lambda x: np.log(x.pop20))
    f = "g_home ~ permits_pc + g_jobs + dom_rate + intl_rate + lpop + C(region)"
    fit = smf.wls(f, data=d, weights=np.sqrt(d.pop20)).fit(cov_type="HC1")
    fit_raw = smf.wls("g_home ~ permits_pc", data=d, weights=np.sqrt(d.pop20)).fit(cov_type="HC1")
    fit_mw = smf.wls(f.replace(" + C(region)", ""), data=d[~d.sunbelt], weights=np.sqrt(d[~d.sunbelt].pop20)).fit(cov_type="HC1")
    print(fit.summary().tables[1])
    reg = {k: {"b": round(v.params["permits_pc"], 3), "se": round(v.bse["permits_pc"], 3), "n": int(v.nobs), "r2": round(v.rsquared, 2)}
           for k, v in {"raw": fit_raw, "controls": fit, "mwne": fit_mw}.items()}
    reg["demand"] = {k: round(fit.params[k], 3) for k in ("g_jobs", "dom_rate", "intl_rate")}
    reg = {k: ({kk: float(vv) if not isinstance(vv, int) else vv for kk, vv in v.items()}) for k, v in reg.items()}
    # Frisch-Waugh: residualize both price growth and permits on the controls, then add back
    # the means so the axes stay in real units. The slope of adj_home on adj_permits equals reg.controls.b.
    ctrl = "g_jobs + dom_rate + intl_rate + lpop + C(region)"
    w = np.sqrt(d.pop20)
    for col, newcol in (("g_home", "adj_home"), ("permits_pc", "adj_permits")):
        aux = smf.wls(f"{col} ~ {ctrl}", data=d, weights=w).fit()
        m.loc[d.index, newcol] = aux.resid + np.average(d[col], weights=w)
    chk = smf.wls("adj_home ~ adj_permits", data=m.loc[d.index], weights=w).fit().params["adj_permits"]
    assert abs(chk - fit.params["permits_pc"]) < 1e-6, (chk, fit.params["permits_pc"])

    def yearly(row):
        return [round(1000 * row[f"u{y}"] / row[f"pop{y}"], 2) for y in YEARS]
    pick = lambda key: m[m.title.str.startswith(key)].iloc[0]
    series = {r["name"]: yearly(r) for r in (pick(k) for k in FEATURED + SUNBELT_REFS)}
    per_year = pd.DataFrame({y: 1000 * m[f"u{y}"] / m[f"pop{y}"] for y in YEARS})
    series_med = {"Sun Belt metros over 250k (median)": per_year[m.sunbelt.values & (m.pop20 > 250_000).values].median().round(2).tolist(),
                  "Midwest and Northeast metros (median)": per_year[~m.sunbelt.values].median().round(2).tolist()}

    r = lambda x, k=2: None if pd.isna(x) else round(float(x), k)
    keep = ["name", "region", "pop2025", "permits_pc", "permits_pc_2010s", "mf_share", "dom_rate", "intl_rate",
            "g_pop", "g_jobs", "g_home", "hv_to_pay", "hvlast", "pay25", "college", "adj_home", "adj_permits"]
    metros = [{k: (bool(v) if k == "college" else v if isinstance(v, str) else r(v, 0 if k in ("pop2025", "hvlast", "pay25") else 3 if k == "mf_share" else 2))
               for k, v in row.items()} for row in m[keep].to_dict("records")]
    out = {"metros": metros, "ref": {k: r(v) for k, v in ref.items()}, "builders": builders.name.tolist(),
           "years": list(YEARS), "series": series, "series_med": series_med, "reg": reg,
           "featured": [pick(k)["name"] for k in FEATURED], "sunbelt_refs": [pick(k)["name"] for k in SUNBELT_REFS],
           "hv_month": hv_last[:7], "n": len(m)}
    path = OUT / "plains.json"
    path.write_text(json.dumps(out, separators=(",", ":"), allow_nan=False))
    print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KB), {len(m)} metros")
    print("ref", out["ref"]); print("reg", reg)
    print(builders[["name", "pop2025", "permits_pc", "permits_pc_2010s", "mf_share", "dom_rate", "g_jobs", "g_home", "hv_to_pay", "college"]].round(2).to_string())
    for k in SUNBELT_REFS:
        x = pick(k); print(f"  {x['name']:28s} {x.permits_pc:5.1f} mf {x.mf_share:.2f} home {x.g_home:.1f} hv/pay {x.hv_to_pay:.1f}")
    print("hv/pay median sunbelt>250k", big_sb.hv_to_pay.median().round(2), " mw/ne", m[~m.sunbelt].hv_to_pay.median().round(2))


if __name__ == "__main__":
    fetch()
    build()
