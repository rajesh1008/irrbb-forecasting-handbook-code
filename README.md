# The Banking Book Interest Rate Risk Forecasting Handbook — Companion Code

Official chapter-wise companion code, synthetic fixtures, SQL schemas, executable laboratories, assessments, and independent unit tests for **The Banking Book Interest Rate Risk Forecasting Handbook** (AI Practitioner Playbooks, Book 04) by **Rajesh Ranjan Mahapatra**.

## Quick Start (Python 3.12+ Standard Library Only)

All core financial, SQLite, crosswalk, governance, Tableau semantic, agentic narration, observability, and capstone modules run completely offline using only the Python standard library — zero external API keys, zero cloud accounts, and zero licensed Tableau credentials required.

```sh
git clone https://github.com/rajesh1008/irrbb-forecasting-handbook-code.git
cd irrbb-forecasting-handbook-code
python3 starter.py
python3 quarter_oracle.py
python3 -m unittest -v
python3 run_cells.py
```

## Chapter-Wise Directory Index (`chapters/ch01` – `chapters/ch30`)

| Ch | Part | Chapter | Key Modules & Tests |
|:--:|:--:|:--|:--|
| 01 | Part 1 | [The bank earns a spread](chapters/ch01/) | `starter.py`, `desk.py`, `intake.py`, `close_lab.py` |
| 02 | Part 1 | [Cash-flow dates](chapters/ch02/) | `calendar_lab.py`, `boundary_lab.py`, `repayment.py`, `collection.py` |
| 03 | Part 1 | [Scenario versus forecast](chapters/ch03/) | `windows.py`, `pairing.py`, `span.py`, `audit_axes.py` |
| 04 | Part 1 | [Time value and economic value](chapters/ch04/) | `price.py`, `roll.py`, `ladder.py`, `reset_value.py` |
| 05 | Part 1 | [Mandate of the forecast pack](chapters/ch05/) | `mandate.py`, `timing_review.py`, `continuity.py`, `test_mandate.py` |
| 06 | Part 2 | [Build a position tape](chapters/ch06/) | `close6.py`, `birch.py`, `week.py`, `runoff6.py` |
| 07 | Part 2 | [Curves and forward rates](chapters/ch07/) | `curve7.py`, `test_curve7.py` |
| 08 | Part 2 | [Product behaviour](chapters/ch08/) | `behaviour8.py`, `test_behaviour8.py` |
| 09 | Part 2 | [Static and dynamic balance sheets](chapters/ch09/) | `quarter_oracle.py`, `policy9.py`, `workbook9.py`, `check_policy9.cjs` |
| 10 | Part 2 | [Scenario governance](chapters/ch10/) | `scenario10.py`, `test_scenario10.py` |
| 11 | Part 3 | [Forecasting the balance sheet](chapters/ch11/) | `volume11.py`, `pipeline11.py`, `test_volume11.py`, `test_pipeline11.py` |
| 12 | Part 3 | [Projecting earnings](chapters/ch12/) | `earnings12.py`, `calendar12.py`, `transfers12.py`, `test_earnings12.py` |
| 13 | Part 3 | [Projecting IRE](chapters/ch13/) | `exposure13.py`, `response13.py`, `desks13.py`, `test_response13.py` |
| 14 | Part 3 | [Projecting EVS](chapters/ch14/) | `handover14.py`, `values14.py`, `cases14.py`, `test_values14.py` |
| 15 | Part 3 | [Uncertainty](chapters/ch15/) | `edges15.py`, `bands15.py`, `view15.py`, `test_bands15.py` |
| 16 | Part 4 | [Champion and challenger](chapters/ch16/) | `carry16.py`, `trial16.py`, `test_carry16.py`, `test_trial16.py` |
| 17 | Part 4 | [Sensitivity to assumptions](chapters/ch17/) | `corners17.py`, `surface17.py`, `test_corners17.py`, `test_surface17.py` |
| 18 | Part 4 | [Regulatory comparison](chapters/ch18/) | `compare18.py`, `test_compare18.py` |
| 19 | Part 4 | [Model refresh](chapters/ch19/) | `refresh19.py`, `test_refresh19.py` |
| 20 | Part 4 | [Result cube](chapters/ch20/) | `cube20.py`, `cube20.sql`, `schema.sql`, `query.sql` |
| 21 | Part 5 | [Tableau semantic design](chapters/ch21/) | `semantic21.py`, `test_semantic21.py` |
| 22 | Part 5 | [Extract and publish](chapters/ch22/) | `publish22.py`, `test_publish22.py` |
| 23 | Part 5 | [Controls and access](chapters/ch23/) | `access23.py`, `test_access23.py` |
| 24 | Part 5 | [Grounded narration](chapters/ch24/) | `narrate24.py`, `test_narrate24.py` |
| 25 | Part 5 | [Observability](chapters/ch25/) | `observe25.py`, `test_observe25.py` |
| 26 | Part 6 | [Conflicting models](chapters/ch26/) | `leakage26.py`, `test_leakage26.py` |
| 27 | Part 6 | [Disrupted reporting day](chapters/ch27/) | `rollback27.py`, `test_rollback27.py` |
| 28 | Part 6 | [Small treasury transfer](chapters/ch28/) | `offline28.py`, `test_offline28.py` |
| 29 | Part 6 | [Committee challenge](chapters/ch29/) | `challenge29.py`, `test_challenge29.py` |
| 30 | Part 6 | [Capstone forecast release](chapters/ch30/) | `capstone30.py`, `test_capstone30.py` |

## Synthetic Data & Scope Disclaimer

All bank names (Mereford Bank, Field End Building Society, Ashford Retail, Mereford Europe SA, Mereford India Commercial Bank), balance sheets, rate curves, and internal risk thresholds are synthetic teaching fixtures designed for exact rational reproducibility (`fractions.Fraction`). They do not constitute statutory regulatory reporting advice or live vendor integration evidence.

## Author & Links

- **Author:** Rajesh Ranjan Mahapatra (B.Tech in Computer Science; MBA from XLRI Jamshedpur)
- **Website:** https://rajeshrmahapatra.com
- **LinkedIn:** https://linkedin.com/in/rajeshranjanmahapatra
- **Amazon Author Page:** https://amazon.com/stores/author/B0HQPJXTBD
- **Repository:** https://github.com/rajesh1008/irrbb-forecasting-handbook-code
