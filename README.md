# Card Transaction Fraud Analytics

**English** | [Español](README.es.md)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?logo=microsoftsqlserver&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?logo=powerbi&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-13.3M%20transactions-150458?logo=pandas&logoColor=white)

**Live demo:** [Open the interactive fraud analytics dashboard](https://edwinmejiamarin.github.io/Fraud-dashboard-powerbi-python-sql/) — fraud over time, channel, ticket size, category, country and hour (static GitHub Pages demo, no install required).

![Fraud dashboard in Power BI](images/13_dashboard_powerbi.png)

End-to-end fraud analytics on **13,305,915 card transactions** (2010–2019, synthetic Kaggle dataset): cleaning and exploration in pandas, 23 business queries in SQL Server and a three-page **Power BI** dashboard design. The analysis answers three questions: *where is fraud concentrated, how does it evolve over time, and can simple rules prioritise manual review?*

> **Important:** this is a **synthetic dataset**. Extreme patterns (e.g. 65% fraud in Italy or months with zero fraud) are useful for practising analytics and communicating risk, **not** as evidence about real-world fraud rates.

---

## Business problem & KPIs

Fraud teams cannot review every transaction, so the business needs a risk-triage view:

| KPI | Why it matters |
|---|---|
| Fraud rate and fraud amount | Size of the loss and how it compares with transaction volume |
| Share of fraud captured by a rule | Recall — how much fraud a simple triage rule catches |
| Precision of a rule | Review workload created for investigators (low precision = alert fatigue) |
| Fraud rate by channel / geography / amount / category | Where to focus prevention and rules |
| Time pattern | Staffing and monitoring schedules |

---

## Results at a glance

| Metric | Result |
|---|---:|
| Transactions / total value | 13,305,915 / **$571.8M** |
| Labelled transactions | 8,914,963 (**67.0%**) |
| Fraud transactions | **13,332 (0.1495%, ~1 in 669)** |
| Fraud value | **$1.47M** |
| Average fraud vs legitimate ticket | **$110.23 vs $42.85** (2.6x) |
| Online fraud rate | **0.841%** — 8.5x chip (0.099%) and 28x swipe (0.029%); **65.8%** of all fraud with 11.7% of labelled transactions |
| International fraud rate | **5.58%** vs 0.016% in the US |
| Fraud rate for tickets ≥ $1,000 | **1.63%** vs 0.08% for $10–50 |
| Bad CVV fraud rate | **3.40%** (errors occur in only ~1.6% of transactions) |
| Simple triage rule: *Online OR International* | Flags **12.4%** of labelled transactions, catches **90.7%** of fraud, precision **1.10%** |
| Rule-based value | Useful to **prioritise** manual review, not to auto-decline |

---

## Key findings

- **Channel is the strongest signal.** Online transactions concentrate fraud (0.841% rate; 65.8% of fraud cases). Chip and swipe are much safer.
- **International transactions are rare but high-risk.** They are ~0.7% of labelled volume with a 5.58% fraud rate; Italy (65.0%) and Haiti (95.8%) show extreme rates in this synthetic data. The US rate is 0.02%.
- **Ticket size matters.** Fraud rate rises with amount: 1.63% for ≥$1,000 vs 0.08% for $10–50. Returns (`amount < 0`) are 5.0% of rows and account for -$67.5M.
- **Merchant categories differ.** With at least 10,000 labelled transactions, the highest rates are **Passenger Railways (2.00%)**, Gardening Supplies (1.28%), Industrial Equipment (1.22%), Digital Goods (1.07%) and Semiconductors (1.05%). In absolute volume, **Department Stores** contribute 2,251 frauds (16.9% of total).
- **Fraud moves in waves.** 39 of 118 months have zero fraud; the peak is **December 2015 (423 frauds)**. Fraud shifts from mostly online (2010–2016) to mostly international (2017–2019). By hour, the peak is 10:00–11:00 and the minimum 22:00.
- **Validation errors are a useful secondary signal:** Bad CVV 3.40%, Bad Expiration 1.32%, Bad Card Number 1.13%.
- **Customer/card differences are moderate:** age 65+ 0.171% vs 25–34 0.120%; Debit (Prepaid) 0.225% and Discover 0.213%.

![Fraud rate by channel and location](images/02_fraude_canal_ubicacion.png)

| | |
|---|---|
| ![Monthly fraud](images/01_fraude_mensual.png) | ![Fraud rate by category](images/03_fraude_categorias.png) |
| ![Fraud rate by amount and hour](images/04_fraude_monto_hora.png) | |

---

## Recommendations

1. **Use a layered triage queue:** first priority = online or international; then prioritise high-ticket, Department Stores, Passenger Railways and transactions with validation errors. At a 1.1% precision, the simple rule should route cases to reviewers rather than block customers.
2. **Add validation rules where they are cheap:** retry/step-up authentication on Bad CVV and Bad Expiration events; investigate why those errors carry a much higher fraud rate.
3. **Schedule risk operations around peaks:** December and the 10:00–11:00 window; reduce monitoring in low-fraud hours (22:00).
4. **Monitor the channel/geography mix:** the shift from online to international fraud is a signal to re-tune rules regularly, not a fixed rule set.
5. **Do not treat synthetic rates as real-world base rates.** Re-estimate thresholds and expected losses on production data before any financial decision.

---

## Limitations & next steps

- **Synthetic data**, with artificial patterns and zeros; results demonstrate method, not real fraud behaviour.
- **Class imbalance and partial labels:** only 67% of transactions have labels; fraud is 0.15% of labelled rows, so accuracy is a misleading metric and precision at low alert volumes is the key constraint. No supervised ML model was trained yet.
- **Time dependence:** fraud patterns shift between periods; random train/test splits would leak information — a future model needs time-based validation.
- **No real merchant/customer identity, device or chargeback outcomes**, so root-cause analysis is limited.
- **Next steps:** build a supervised model (e.g. gradient boosting) with time-based validation, tune thresholds against investigator capacity and fraud-loss cost, add SHAP explanation, drift monitoring and a Power BI refresh from the cleaned Parquet (excluded from Git for size).

---

## Data & cleaning

**Source:** [Transactions Fraud Datasets — Kaggle](https://www.kaggle.com/datasets/computingvictor/transactions-fraud-datasets) (`computingvictor`, synthetic).

| File | Content |
|---|---|
| `transactions_data.csv` | 13,305,915 transactions, 2010-01-01 to 2019-10-31 |
| `train_fraud_labels.json` | `Yes`/`No` labels for 8,914,963 transactions (67.0%) |
| `users_data.csv` | 2,000 customers |
| `cards_data.csv` | 6,146 cards |
| `mcc_codes.json` | 109 merchant categories |

Cleaning in `notebooks/01_limpieza_datos.ipynb`: amounts come as text with `$`; `zip` arrives as decimal (`58523.0`); `merchant_state` mixes US states and countries; `errors` can contain several comma-separated values; fraud labels live in a separate JSON. Sensitive columns (`card_number`, `cvv`) and the constant `card_on_dark_web` were dropped. No duplicates or referential-integrity issues were found.

**Files excluded by size (GitHub 100 MB limit):** raw data (`data/raw/`, ~1.4 GB) and the heavy cleaned tables (`data/clean/transactions_clean.csv` / `.parquet`) are regenerated by the cleaning notebook. Small dimension tables (`cards_clean.csv`, `channels.csv`, `dates.csv`, `mcc_codes.csv`, `users_clean.csv`) are included in `data/clean/`.

---

## SQL Server

- [`sql/01_crear_tablas.sql`](sql/01_crear_tablas.sql): creates `FraudAnalytics`, bulk-loads the six cleaned CSVs with `BULK INSERT`, adds primary/foreign keys, a `CHECK` on `is_fraud` and indexes.
- [`sql/02_consultas.sql`](sql/02_consultas.sql): 23 business queries in seven blocks. Full output in [`sql/resultados_consultas.txt`](sql/resultados_consultas.txt).

| Block | Answers | Techniques |
|---|---|---|
| 1. Headline KPIs | Volume, value, label coverage, fraud rate, average ticket | aggregates, `NULL` handling |
| 2. Time | Fraud by year, month, hour, weekday; ranking | `LAG`, moving average `AVG() OVER`, `RANK()`, `DATEFROMPARTS` |
| 3. Channel & location | Rates by channel, location type, country, state, city | `JOIN`, `CASE`, `SUM() OVER ()` |
| 4. Categories | Top 12 rates (≥10,000 labelled), top 10 by count, Pareto | `HAVING`, `ROW_NUMBER()`, running sum |
| 5. Amount & errors | Rate by amount bucket and validation error | `CASE`, `COALESCE`, `HAVING` |
| 6. Customer & card | Card type/brand, age, income quartile, top customers/merchants | `NTILE(4)`, `RANK()`, joins |
| 7. Simple rules | Transactions flagged, recall and precision per rule | CTEs + `UNION ALL` |

---

## Power BI dashboard

The [`dashboard/`](dashboard) folder contains the complete build guide, commented DAX measures and colour theme:

- [`dashboard/guia_dashboard_powerbi.md`](dashboard/guia_dashboard_powerbi.md) — model, relationships, required columns and visuals for the three pages.
- [`dashboard/medidas_dax.txt`](dashboard/medidas_dax.txt) — volume, fraud, time, share and ranking measures.
- [`dashboard/tema_fraude.json`](dashboard/tema_fraude.json) — palette for *View → Themes*.

> `dashboard/Fraud_Dashboard.pbix` (340 MB with embedded transactions) is **not included** because it exceeds GitHub's 100 MB file limit. Rebuild it with the guide after generating the cleaned data.

---

## Repository structure

```text
.
├── notebooks/
│   ├── 01_limpieza_datos.ipynb
│   └── 02_exploracion_datos.ipynb
├── dashboard/
│   ├── guia_dashboard_powerbi.md
│   ├── medidas_dax.txt
│   └── tema_fraude.json
├── data/
│   ├── raw/       (not versioned — Kaggle files)
│   └── clean/     (dimension tables only)
├── sql/
│   ├── 01_crear_tablas.sql
│   ├── 02_consultas.sql
│   └── resultados_consultas.txt
├── images/
│   ├── 01_fraude_mensual.png
│   ├── 02_fraude_canal_ubicacion.png
│   ├── 03_fraude_categorias.png
│   ├── 04_fraude_monto_hora.png
│   └── 13_dashboard_powerbi.png
├── requirements.txt
└── README.md
```

## How to run

1. Download the five files from Kaggle into `data/raw/` using their original names.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run `01_limpieza_datos.ipynb` first, then `02_exploracion_datos.ipynb`. Open them from the `notebooks/` folder (the notebooks use `../data` and `../images` relative paths). The heavy `transactions_clean.parquet` is written to `data/clean/`.
4. Optional SQL Server: execute `sql/01_crear_tablas.sql` (update the file paths to your local `data/clean/` folder), then `sql/02_consultas.sql`.
5. Optional Power BI: follow `dashboard/guia_dashboard_powerbi.md`.

## Stack

Python (pandas, NumPy, matplotlib) · Jupyter Notebook · SQL Server Express / SSMS · Power BI (DAX, Power Query)

## Author

**Edwin Mejía** — [@EdwinMejiaMarin](https://github.com/EdwinMejiaMarin) · [LinkedIn](https://www.linkedin.com/in/edwin-andres-mejia-marin-6a3646368/)
