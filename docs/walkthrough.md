# Walkthrough notes

## Why each tool
- Python and Pandas: load and clean 340,249 rows with repeatable code. NumPy: maths, including the forecast.
- SQLite and SQL: each business answer is a query anyone can check; no database server needed.
- Matplotlib and Seaborn: charts in the report and notebook. Plotly: interactive dashboard charts.
- Streamlit: a web dashboard written only in Python. SciPy: significance tests.
- Scikit-learn is not used: no question needed a machine-learning model.

## Key explanations
- **Duplicates:** same order_id and status. 3,702 rows removed; copies differed at most in city spelling and timestamp format.
- **UTC to IST:** legacy_pos timestamps end in Z (UTC), so add 5 hours 30 minutes. app timestamps were already IST.
- **Night order:** IST hour is 0, 1, 2 or 3.
- **Contribution margin:** 22% of (GMV - discount) + delivery fee - rider cost - Rs 7 packaging - night store cost.
- **Empty store-nights:** cost is counted from the store list: 16 stores x 56 nights x Rs 2,300 = Rs 20,60,800, not from orders.
- **Experiment:** customers were randomly split, so the groups are comparable. Users with zero orders stay in the average.
- **p-value:** how surprising the gap would be if free delivery had no effect. Below 0.05 is called significant.
- **95% confidence interval:** a range of plausible values for the true difference. If it excludes 0, the result is significant.
- **Welch t-test:** compares two averages without assuming equal spread.
- **Novelty effect:** lift was 36.6% in week 1 and about 0% in week 8.
- **Dashboard data:** pipeline.py writes data/dashboard.csv.gz; app.py reads and filters it.
- **Recommendation:** end free delivery; stop nights in Gurugram and Hyderabad; trial Bengaluru and Mumbai with the fee. After refunds, even these two are estimated to lose money, so it is a trial, not a profit claim.

## Important functions
- `clean()` in pipeline.py: fixes cities and times, removes duplicates and test orders, separates refunds.
- `build()`: saves the clean data into SQLite and creates the SQL views.
- `export_dashboard()`: shares each city-night's store cost over its orders and writes the dashboard file.
- `per_user()` in experiment_analysis.py: gives every assigned user a value, including 0.
- `daily_night()` in forecasting.py: counts night orders per day. `fit()`: finds weekday averages (with or without a trend). `forecast()`: picks the version that did better on the last 14 days and predicts 28 days.
- `answer()` in ask.py: matches keywords to fixed calculations. It is rule-based, not Gen AI, and runs no SQL.
- `load()` in app.py: reads the data once and caches it. `summary()`: totals by city, hour or period. `chart()`, `bar()`: draw charts.

## Limits to admit
Eight weeks of night data; margins depend on the cost sheet; the city estimate is a scenario; account age differed slightly between groups (p = 0.009).
