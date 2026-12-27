"""Run every query in sql/business_analysis.sql and save the results."""
import re, sqlite3
from pipeline import ROOT, OUT
import pandas as pd
db = sqlite3.connect(OUT/'zippto.db')
text = (ROOT/'sql/business_analysis.sql').read_text()
md = ['# Zippto Night Owl: 12 answers']
for block in re.split(r'(?m)^(?=-- Q)', text):
    if not block.strip(): continue
    title, sql = block.split('\n',1)
    res = pd.read_sql(sql, db).to_string(index=False)
    print(title); print(res)
    md.append(f'## {title[3:]}\n```\n{res}\n```\n```sql\n{sql.strip()}\n```')
(ROOT/'reports/answers.md').write_text('\n\n'.join(md))
