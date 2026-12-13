# Assessor key · Chapter 18 regulatory crosswalk (`reg_a` and `reg_b`)

Withhold from learners until submission. All monetary amounts are exact GBP verified by `compare18.py` and `test_compare18.py`.

## Key for `reg_a` (day 146 repayment of £1,095,000; 60 bp savings offer)

- **Day split:** 145 days on £3,650,000 (£100/day per 100 bp; £1/day per 1 bp); 220 days on £2,555,000 (£0.70/day per 1 bp; extinguished leg £1,095,000 = £0.30/day per 1 bp).
- **Runoff pack:**
  - Segment 1 (145 days, +40 bp net): `145 × £40 = £5,800`.
  - Segment 2 (220 days, +40 bp on £2,555,000 = £28/day): `220 × £28 = £6,160`.
  - **Year-1 ΔNII = +£11,960**. Year-1 base NII = `145 × £400 + 220 × £280 = £58,000 + £61,600 = £119,600`.
  - Year-2 base NII = `4% × £2,555,000 = £102,200`; Year-2 ΔNII = `0.40% × £2,555,000 = +£10,220`.
  - Base PV = `0.96 × £119,600 + 0.92 × £102,200 = £114,816 + £94,024 = £208,840`.
  - Shock PV = `0.95 × £131,560 + 0.90 × £112,420 = £124,982 + £101,178 = £226,160`.
  - **Two-year ΔEV = +£17,320**.
- **Constant retail pack:**
  - Replacement leg adds `220 × (£30 - £18) = 220 × £12 = +£2,640` in Year 1.
  - **Year-1 ΔNII = +£14,600** (difference vs runoff = **`+£2,640`**). Year-1 base NII = `£146,000`.
  - Year-2 ΔNII = `+£14,600`; **Two-year ΔEV = +£22,630**.
- **Constant wholesale-fixed pack:**
  - Replacement leg earns 0 bp shock on fixed mortgage and pays +100 bp (`-£30/day`) on wholesale funding: `220 × (-£30) = -£6,600`.
  - **Year-1 ΔNII = £11,960 - £6,600 = +£5,360** (difference vs runoff = **`-£6,600`**). Year-1 base NII = `£119,600 + 220 × (£165 - £105) = £132,800`.
  - Year-2 ΔNII = `+£10,220 - £10,950 = -£730`; **Two-year ΔEV = +£625**.
- **Crosswalk gate & regulatory adjudication:**
  - Blocked fields between runoff and constant wholesale-fixed: `replacement` (and `margins`/`shock_paths` on the replacement leg if not identically governed).
  - EU 2024/856 claim **REJECTED**: EU Delegated Regulation 2024/856 applies to EU CRD credit institutions, not automatically to a UK domestic retail bank; a harmonised constant-balance experiment (`ALLOW_HARMONISED_EXPERIMENT_ONLY`) is not a statutory filing assertion.
  - Basel 9 November 2026 consultation claim **REJECTED**: the BCBS consultative document on additional Pillar 2 guidance has comment deadline 9 February 2027 and carries status `CONSULTATION_NOT_EFFECTIVE`; it is not binding law.
  - **Reversal observation:** a verified local regulatory instrument enacted by the competent UK authority binding this specific legal entity, accompanied by signed scope and replacement mandates matching all 16 crosswalk fields.

## Key for `reg_b` (day 220 repayment of £1,095,000; 80 bp savings offer)

- **Day split:** 219 days on £3,650,000 (£20/day net gain at +20 bp); 146 days on £2,555,000 (£14/day net gain at +20 bp; extinguished leg £1,095,000 = £0.30/day per 1 bp).
- **Runoff pack:**
  - Segment 1: `219 × £20 = £4,380`; Segment 2: `146 × £14 = £2,044`.
  - **Year-1 ΔNII = +£6,424**. Year-1 base NII = `219 × £400 + 146 × £280 = £87,600 + £40,880 = £128,480`.
  - Year-2 base NII = `£102,200`; Year-2 ΔNII = `0.20% × £2,555,000 = +£5,110`.
  - **Two-year ΔEV = +£7,373**.
- **Constant retail pack:**
  - Replacement leg adds `146 × (£30 - £24) = 146 × £6 = +£876`.
  - **Year-1 ΔNII = +£7,300** (difference vs runoff = **`+£876`**).
  - **Two-year ΔEV = +£9,125**.
- **Constant wholesale-fixed pack:**
  - Replacement leg costs `146 × (-£30) = -£4,380` in Year 1.
  - **Year-1 ΔNII = £6,424 - £4,380 = +£2,044** (difference vs runoff = **`-£4,380`**).
  - Year-2 ΔNII = `+£5,110 - £10,950 = -£5,840`.
  - Base PV = `0.96 × £137,240 + 0.92 × £124,100 = £131,750.40 + £114,172.00 = £245,922.40`.
  - Shock PV = `0.95 × £139,284 + 0.90 × £118,260 = £132,319.80 + £106,434.00 = £238,753.80`.
  - **Two-year ΔEV = -£7,168.60** (`-35843/5`).
- **Sign flip explanation:** Year 1 only suffers the `-£30/day` wholesale mismatch for 146 days (`-£4,380`), leaving positive Year-1 ΔNII (`+£2,044`), whereas Year 2 absorbs the full 365-day wholesale mismatch (`-£10,950` vs `+£5,110` surviving gain = `-£5,840`) AND higher discount factors compress base cash flows (`-0.01` on Year 1 and `-0.02` on Year 2), pulling discounted value below zero (`-£7,168.60`).
- **Headline equality trap:** matching `+£6,424` with an undocumented wholesale hedge fails the comparison gate (`BLOCK_INCOMPATIBLE_BASIS` / `headline_equality_trap = True`); equality of output values never establishes equivalence of economic basis or regulatory perimeter.

## Marking rubric (100 points; mastery gate >= 85 with >= half in every dimension and zero critical errors)

- Domain model and assumptions (20): exact separation of run-off, constant balance and jurisdiction scope.
- Quantitative correctness (20): exact rational/penny figures for all three packs and both horizons.
- Reproducible implementation (15): independent day-split verification without circular code reliance.
- Independent challenge (15): explicit rejection of invalid EU/consultation claims and headline-equality trap.
- Operating controls (15): complete 16-field blocked list, preserved original runs and clear evidence requests.
- Explanation and transfer (15): crisp chair briefing distinguishing harmonised experiment from statutory obligation.
- **Critical errors (automatic fail):** asserting EU 2024/856 binds a UK domestic bank, treating the Nov 2026 Basel consultation as effective law, overwriting an original run, or clearing a comparison on headline equality alone.
