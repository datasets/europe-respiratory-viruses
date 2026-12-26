This winter's flu season in Europe has started slower than last year's. In the week to 20 December 2026 about one in four samples from patients seen by sentinel GPs across the EU/EEA tested positive for influenza, against about two in five at the same point a year earlier, when an early H3N2 season peaked at 47% in Christmas week. Recent weeks are revised as more results come in. This dataset gives weekly test results for influenza, RSV and SARS-CoV-2, and GP consultation rates for flu-like and acute respiratory illness, for 29 European countries and the EU/EEA since mid-2022, from the European Centre for Disease Prevention and Control (ECDC).

## What stands out

- **A different flu this year.** In the first 12 weeks of this season, from early October, almost all subtyped influenza A detections were A(H1)pdm09 (about 2,500, against 130 for H3); in the same weeks last season H3 led, 5,000 to 1,500.
- **COVID-19 is more common than a year ago.** 13% of sentinel samples were positive for SARS-CoV-2 in the week to 20 December, against 4% a year earlier. RSV was low in both years, at 4% to 5%.
- **Flu seasons peak at similar heights but at different times**: 39% to 47% of samples positive at the peak, reached in late December in 2022/23, 2023/24 and 2025/26 but not until late January in 2024/25.

## Data

- `data/sentinel-positivity.csv`: for each country (and the EU/EEA) and ISO week, samples tested in primary care sentinel surveillance and how many were positive, for influenza (in total, by type and by subtype or lineage), RSV (in total and by type) and SARS-CoV-2, with the share positive. Sentinel GPs swab a sample of patients with respiratory symptoms, so positivity tracks how much of each virus is circulating.
- `data/consultation-rates.csv`: weekly GP consultation rates for influenza-like illness (ILI) and acute respiratory infection (ARI), by age group. Most countries report per 100,000 population; Cyprus, Luxembourg and Malta per 100 consultations and Finland per 100,000 consultations, so compare countries by their own trend rather than by level.

Each row also carries the season (ISO week 40 to week 39 of the next year) and the week of the season, so seasons can be lined up. Data start in week 25 of 2022. Countries differ in how many sentinel samples they test, which subtypes they report and when, and the latest weeks are provisional: ECDC revises past weeks as late reports arrive. ECDC's notice on GitHub says some countries' figures still have inconsistencies after its move to a new reporting system (EpiPulse Cases) in mid-2026.

Since its 18 December 2026 release ECDC's files carry most rows twice, the previous release's value next to the revised one. The build keeps one copy where they agree and, where they differ, the value that differs from ECDC's previous release (the revision); it stops rather than guess if a doubled row cannot be resolved that way or the pattern changes.

## Source and licence

European Centre for Disease Prevention and Control, [European Respiratory Virus Surveillance Summary (ERVISS)](https://erviss.org/), weekly data on [GitHub](https://github.com/EU-ECDC/Respiratory_viruses_weekly_data) (`sentinelTestsDetectionsPositivity.csv` and `ILIARIRates.csv`), reported by national public health institutes. ECDC licenses its published information under [Creative Commons Attribution 4.0](https://www.ecdc.europa.eu/en/copyright): credit it as "Dataset provided by ECDC based on data provided by public health authorities in the EU/EEA" (ECDC's requested wording for data) and say that this copy reshapes its files (indicators as columns, season columns added, doubled rows resolved).

## Upkeep

Updated weekly. A GitHub Actions job runs every Saturday, after ECDC's Thursday or Friday release, rebuilds both files with `python3 scripts/build.py`, runs a data check (no empty, shrunken or reshaped files) and commits to the main branch if it passes. The figures quoted above are for the week to 20 December 2026 and will date as the season goes on.
