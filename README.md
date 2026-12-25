# Zippto Night Owl
Are late-night orders making or losing money? See `report.pdf` for answers and the CFO memo.

## Reproduce
Download the dataset and put `orders.csv` in `data/` (not committed, 37 MB).

    pip install -r requirements.txt
    python prep.py && python experiment.py && python extras.py && python scenario.py && python report.py
    streamlit run app.py

| File | Does |
|---|---|
| sql/clean.sql | timezone, city, duplicate, test-order and refund cleaning; margin columns |
| sql/questions.sql | the 12 answers |
| experiment.py | randomisation, effects with 95% CI, novelty |
| extras.py, scenario.py | unit economics, day-order check, forecast, fee-restored scenario |
| common.py | one margin formula shared by analysis and dashboard |
| app.py | Streamlit dashboard |

Built with AI assistance (Claude); see the AI judgment section of the report.
