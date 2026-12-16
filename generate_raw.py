"""Simulate a dirty raw stage-level construction log for BI Group-type residential projects.
REAL ANCHORS (see data_note.pdf), none of them tuned after seeing test results:
  * developers.kz register: BI Group has 241 objects  -> 241 simulated projects.
  * Reported handover slips: UIA.DARYN-K 92 days (15 Jul -> 15 Oct 2026), NEXPO AURA ~150 days (5 months),
    Sapa 4Life 267 days (6 Mar -> 28 Nov 2026). One lognormal (median 92, sigma 0.83) puts them at ~p50, ~p72, ~p90.
  * Law: up to 5 months (150 days) of postponement is allowed without penalty.
ASSUMPTIONS (written before running the tests): 70% of projects are delayed; the slip is split over stages with
base weights that load masonry/frame (concrete + aerated block supply, cited by the developer) and networks
(utility connection); western cities (Atyrau, Aktobe, Aktau) get slip x1.3 (distance from suppliers).
Seed fixed -> same data_raw.csv for everyone."""
import numpy as np, pandas as pd

SEED = 20261215
N_PROJECTS = 241
P_DELAYED = 0.70
MEDIAN_SLIP, SIGMA = 92.0, 0.83
WEST_FACTOR = 1.30
STAGES = ["Foundation", "Frame", "Walls & masonry", "Networks & utilities", "Facade & finishing", "Acceptance"]
STAGE_W = np.array([0.08, 0.17, 0.30, 0.22, 0.15, 0.08])
CONC = 20.0
CITIES = ["Astana", "Almaty", "Shymkent", "Atyrau", "Aktobe", "Karaganda", "Aktau"]
CITY_P = [0.30, 0.24, 0.14, 0.09, 0.08, 0.10, 0.05]
WEST = {"Atyrau", "Aktobe", "Aktau"}

def planned_days(floors):
    return [int(60 + 2 * floors), int(12 * floors), int(8 * floors + 20), int(70 + floors), int(100 + 3 * floors), 30]

def simulate(seed=SEED):
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(N_PROJECTS):
        city = rng.choice(CITIES, p=CITY_P)
        seg = rng.choice(["Economy", "Comfort", "Business"], p=[0.25, 0.55, 0.20])
        floors = int(np.clip(rng.normal(16, 4), 9, 25))
        apts = int(floors * rng.integers(6, 11))
        start = pd.Timestamp("2022-07-01") + pd.Timedelta(days=int(rng.integers(0, 580)))
        delayed = rng.random() < P_DELAYED
        slip = rng.lognormal(np.log(MEDIAN_SLIP), SIGMA) if delayed else 0.0
        if city in WEST: slip *= WEST_FACTOR
        w = rng.dirichlet(STAGE_W * CONC)
        pl = planned_days(floors)
        s_start = start
        for k, name in enumerate(STAGES):
            if delayed:
                over = slip * w[k] + rng.normal(0, 3)
            else:
                over = rng.normal(0, 6)
            over = int(round(max(over, -10)))
            mat = int(round(over * rng.uniform(0.4, 0.8))) if (k in (1, 2) and over > 0) else int(rng.integers(0, 4))
            perm = int(round(over * rng.uniform(0.3, 0.7))) if (k in (3, 5) and over > 0) else int(rng.integers(0, 3))
            rows.append(dict(project_id=f"BIP-{p+1:03d}", city=city, segment=seg, floors=floors, apartments=apts,
                             planned_start=s_start, stage_no=k + 1, stage_name=name, planned_days=pl[k],
                             actual_days=pl[k] + over, material_delay_days=mat, permit_wait_days=perm))
            s_start = s_start + pd.Timedelta(days=pl[k])
    return pd.DataFrame(rows)

CITY_NOISE = {"Astana": ["Astana", "астана", "Нур-Султан", "Nur-Sultan", "ASTANA "], "Almaty": ["Almaty", "Алматы", "алматы ", "ALMATY"],
              "Shymkent": ["Shymkent", "Шымкент"], "Atyrau": ["Atyrau", "Атырау"], "Aktobe": ["Aktobe", "Актобе"],
              "Karaganda": ["Karaganda", "Караганда"], "Aktau": ["Aktau", "Актау"]}
STAGE_NOISE = {"Foundation": ["Foundation", "Фундамент"], "Frame": ["Frame", "Каркас", "Монолит"],
               "Walls & masonry": ["Walls & masonry", "Кладка стен", "walls"], "Networks & utilities": ["Networks & utilities", "Инженерные сети", "networks"],
               "Facade & finishing": ["Facade & finishing", "Фасад и отделка", "finishing"], "Acceptance": ["Acceptance", "Приёмка", "acceptance"]}
SEG_NOISE = {"Economy": ["Economy", "эконом"], "Comfort": ["Comfort", "комфорт"], "Business": ["Business", "бизнес"]}

def make_dirty(df, seed=SEED + 1):
    rng = np.random.default_rng(seed)
    d = df.copy().reset_index(drop=True)
    n = len(d)
    d.insert(0, "record_id", [f"R{i:05d}" for i in range(n)])
    d["city"] = [rng.choice(CITY_NOISE[c]) if rng.random() < 0.35 else c for c in d.city]
    d["stage_name"] = [rng.choice(STAGE_NOISE[c]) if rng.random() < 0.40 else c for c in d.stage_name]
    d["segment"] = [rng.choice(SEG_NOISE[c]) if rng.random() < 0.30 else c for c in d.segment]
    f = rng.choice(["iso", "dot", "slash"], size=n, p=[0.55, 0.30, 0.15])
    d["planned_start"] = [t.strftime("%Y-%m-%d") if k == "iso" else t.strftime("%d.%m.%Y") if k == "dot" else t.strftime("%d/%m/%Y")
                          for t, k in zip(d.planned_start, f)]
    # actual_days as text: some with unit suffix, some in months
    ad = d.actual_days.astype(object)
    idx = rng.choice(n, int(0.04 * n), replace=False)
    for j, i in enumerate(idx):
        v = int(ad.iloc[i])
        ad.iloc[i] = f"{v} дн" if j % 2 == 0 else f"{round(v / 30, 2)} мес"
    d["actual_days"] = ad
    # missing codes
    for col, share in (("material_delay_days", 0.04), ("permit_wait_days", 0.03), ("apartments", 0.01)):
        d[col] = d[col].astype(object)
        m = rng.choice(n, int(share * n), replace=False)
        d.loc[m, col] = rng.choice(["", "N/A", "-999"], size=len(m))
    # impossible values
    bad = rng.choice(n, 14, replace=False)
    d.loc[bad[:4], "actual_days"] = -45
    d.loc[bad[4:8], "actual_days"] = 99999
    d.loc[bad[8:10], "floors"] = 0
    d.loc[bad[10:12], "floors"] = 200
    d.loc[bad[12:], "planned_days"] = -1
    dups = d.sample(int(0.015 * n), random_state=5)
    d = pd.concat([d, dups]).sample(frac=1, random_state=9).reset_index(drop=True)
    return d

if __name__ == "__main__":
    clean = simulate()
    clean["over"] = clean.actual_days - clean.planned_days
    proj = clean.groupby("project_id").over.sum()
    print("projects:", len(proj), "| share slip>0:", round((proj > 5).mean(), 2), "| delayed median:", proj[proj > 5].median(),
          "| p72:", round(proj[proj > 5].quantile(.72)), "| p90:", round(proj[proj > 5].quantile(.90)))
    raw = make_dirty(clean.drop(columns="over"))
    raw.to_csv("data_raw.csv", index=False, encoding="utf-8")
    print("raw rows:", len(raw), "cols:", raw.shape[1])
