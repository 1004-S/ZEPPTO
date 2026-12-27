# Zippto Night Owl (stage 1: cleaning, 12 questions, experiment)
Put the challenge files (CSVs, cost_sheet.json) in `data/raw/`, then:

    pip install -r requirements.txt
    python src/pipeline.py             # clean data, build SQLite database
    python src/answers.py              # 12 answers, written to reports/answers.md
    python src/experiment_analysis.py  # balance, significance, novelty, break-even

Rules applied: legacy_pos timestamps are UTC (+5:30); duplicates = same order_id and status;
night = 00:00-03:59 IST; launch = 2026-09-28; net revenue = 22% of (GMV - discount) + delivery fee.

## Dashboard
    streamlit run app.py

The app reads data/dashboard.csv.gz, created by pipeline.py.

## Reports
    python src/make_reports.py   (after pipeline.py, answers.py and experiment_analysis.py)

## Tests and notebook
    python -m unittest discover tests -v
The notebook is notebooks/zippto_analysis.ipynb (open in VS Code). Walkthrough notes: docs/walkthrough.md.

## Deploy
Push to GitHub (data/dashboard.csv.gz must be included), then at share.streamlit.io choose Create app and set the main file to app.py.
