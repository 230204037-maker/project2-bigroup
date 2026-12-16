# project2-bigroup
Bottleneck: which construction stage delays handover of BI Group residential projects. Data are SIMULATED, anchored to public reports (slips of 92, ~150 and 267 days; 241 objects in the register).

| File | What |
|---|---|
| data_raw.csv | dirty data as received (duplicates, mixed formats and languages, missing codes, impossible values) |
| data_clean.csv | clean data (17 columns, 1,446 stage records) |
| data_dictionary.csv | name, meaning, type, unit, range, missing code |
| analysis.ipynb | cleaning steps + 2 hypothesis tests |
| generate_raw.py | simulator (seed 20261215); `python generate_raw.py` recreates data_raw.csv |
| data_note.pdf | sources, real vs generated, what is missing, what not to use it for |
| memo.pdf | 1 page: problem, bottleneck, H1, H0, result, advice |

Run: `python generate_raw.py`, then run all cells of `analysis.ipynb`.
