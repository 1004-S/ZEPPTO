"""Build reports/cfo_memo.pdf and reports/final_analysis_report.pdf from computed results."""
import io, re, sqlite3
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Spacer, Table, Image, Preformatted, PageBreak
from pipeline import ROOT, OUT

R = ROOT/'reports'
db = sqlite3.connect(OUT/'zippto.db')
d = pd.read_csv(ROOT/'data/dashboard.csv.gz')
ex = pd.read_csv(R/'experiment_results.csv').set_index('metric')
wk = pd.read_csv(R/'experiment_weekly.csv')
post = d[d.since_launch==1]; night = post[post.is_night==1]; day = post[post.is_night==0]
nn = night.date if 'date' in night else night.created_ist.str[:10]
store_nights = 16*nn.nunique(); loss = night.cm.sum(); loss_ref = loss-night.refund.sum()
free = night[night.grp=='free_delivery']; ctl = night[night.grp=='control']
be_fee = 2300/ctl.variable_cm.mean()
users = pd.read_sql('select count(*) n, sum(experiment_group="control") c from experiment', db).iloc[0]
scale = (len(ctl)/users.c*users.n)/len(night)      # demand if everyone behaved like control
city = night.groupby('city').size()/(store_nights/4)
sc = pd.DataFrame({'now':city, 'fee_case':city*scale})
sc['margin_per_store_night'] = sc.fee_case*ctl.variable_cm.mean()-2300
sc['after_refunds'] = sc.fee_case*(ctl.variable_cm.mean()-ctl.refund.mean())-2300

ss = getSampleStyleSheet()
for s in ss.byName.values():
    if s.name=='Normal': s.fontSize, s.leading = 9.5, 12.5
def table(rows, widths=None):
    cell = ss['Normal']
    return Table([[P(str(c), cell) for c in r] for r in rows], colWidths=widths, repeatRows=1,
        style=[('GRID',(0,0),(-1,-1),.4,colors.grey), ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#FBE7B5')), ('VALIGN',(0,0),(-1,-1),'TOP')])
def h(t): return P(t, ss['Heading2'])
def p(t): return P(t, ss['Normal'])
def bl(items): return [P(i, ss['Normal'], bulletText='•') for i in items]
def lakh(x): return f'Rs {abs(x)/1e5:.2f} lakh'

lift, lo, hi = (ex.loc['night_orders', c] for c in ['lift_pct','ci_low','ci_high'])
base = ex.loc['night_orders','control']
lift_txt = f'{lift:.2f}% (95% CI about {100*lo/base:.1f}% to {100*hi/base:.1f}%)'

memo = [P('CFO memo: Zippto Night Owl', ss['Title']),
 p(f'Data: {len(night):,} delivered night orders (00:00-04:00 IST), 28 Sep to 22 Nov 2026.'),
 h('Decision'), p('<b>Modify.</b> End free delivery. Stop night delivery in Gurugram and Hyderabad. Run Bengaluru and Mumbai as a time-limited trial with the Rs 25 fee.'),
 h('Three pieces of evidence')] + bl([
 f'<b>Night delivery loses money.</b> Contribution margin is Rs {night.cm.mean():.2f} per order (day: Rs {day.cm.mean():.2f}), a total loss of {lakh(loss)} before refunds and {lakh(loss_ref)} after them.',
 f'<b>Stores are short of orders.</b> They average {len(night)/store_nights:.1f} orders a night; break-even is {2300/night.variable_cm.mean():.1f}. Gurugram ({sc.now.Gurugram:.1f}) and Hyderabad ({sc.now.Hyderabad:.1f}) are far below.',
 f'<b>Free delivery does not pay.</b> It raised night orders per user by {lift:.2f}%, but cut night margin per assigned user by {-ex.loc["night_variable_cm","lift_pct"]:.0f}% before store cost. Weekly lift fell from {wk.lift_pct.iloc[0]:.1f}% to about {abs(wk.lift_pct.iloc[-1]):.0f}% by week 8.']) + [
 h('Is late-night delivery profitable?'), p('No. No city was profitable over the eight weeks.'),
 h('Trial cities: estimate if all users pay the fee'),
 table([['City','Orders per store-night (estimate)','Margin per store-night, before / after refunds']]+
   [[c, f'{sc.fee_case[c]:.1f} (break-even {be_fee:.1f})', f'Rs {sc.margin_per_store_night[c]:,.0f} / Rs {sc.after_refunds[c]:,.0f}'] for c in ['Bengaluru','Mumbai']], [90,190,230]),
 h('Risks and limitations')] + bl([
 '<b>After refunds, the estimate shows both trial cities still losing money.</b> The trial is a chance to close that gap, not proof of profit. The estimate is a scenario, not a test result.',
 'Eight weeks is short. The data does not show long-term retention or what closing a city would do to daytime orders.',
 'Margin uses the cost sheet: 22% goods margin, Rs 7 packaging, Rs 2,300 per store-night.']) + [
 h('Next steps')] + bl([
 'Remove the free-delivery offer and close night service in Gurugram and Hyderabad.',
 'Review Bengaluru and Mumbai after four weeks. Continue a city only if margin after store cost and refunds is zero or better.',
 'If it fails, test fewer night stores or shorter hours before closing the city.'])
SimpleDocTemplate(str(R/'cfo_memo.pdf'), pagesize=A4, leftMargin=42, rightMargin=42, topMargin=32, bottomMargin=32).build(memo)

def fig(series, title, kind='bar'):
    f, a = plt.subplots(figsize=(7,2.6)); series.plot(kind=kind, ax=a, rot=0); a.set_title(title); a.set_xlabel(series.index.name or '')
    b = io.BytesIO(); f.tight_layout(); f.savefig(b, dpi=150); plt.close(f); b.seek(0)
    return Image(b, width=500, height=186)
week = ((pd.to_datetime(d.created_ist).dt.normalize()-pd.Timestamp('2026-08-03')).dt.days//7+1).rename('week')
log = pd.read_csv(R/'cleaning_log.csv')
nights_ids = set(night.customer_id); dd = d[d.is_night==0]
g = dd.customer_id.isin(nights_ids).map({True:'Night users', False:'Other users'})
beh = dd.groupby([g, dd.since_launch.map({0:'before',1:'after'})]).size().unstack().div(dd.groupby(g).customer_id.nunique(), axis=0)/8

rep = [P('Zippto Night Owl: analysis report', ss['Title']), p('Recommendation: end free delivery, close night service in Gurugram and Hyderabad, and trial Bengaluru and Mumbai with the fee. The CFO memo gives the summary.'),
 h('1. Data cleaning'), table([['Step','Rows']]+[[r.step, f'{r.rows:,}'] for r in log.itertuples()], [330,100]),
 p('legacy_pos times are UTC and were moved +5:30 to IST. Duplicates share order_id and status. City spellings were mapped to four names. Test orders were removed. Refunds were kept and linked to their orders. Raw files are unchanged.'),
 PageBreak(), h('2. Exploratory analysis'),
 fig(d.groupby(week).size(), 'Delivered orders by week'), fig(d.groupby('hour').size(), 'Orders by hour (IST), 16 weeks'),
 fig(post.groupby('city').gmv.sum()/1e7, 'GMV since launch by city (Rs crore)'), fig(d.groupby('customer_id').size().clip(upper=20).value_counts().sort_index(), 'Customers by number of orders (20 = 20 or more)'),
 h('3. Unit economics'), p('Net revenue = 22% of (GMV - discount) + delivery fee. Contribution margin = net revenue - rider cost - packaging - night store cost. Store cost covers every night-enabled store on every night since launch, including nights without orders. Refunds are not deducted in the headline figure.'),
 fig(post.groupby(['hour']).cm.mean(), 'Contribution margin per order by hour (Rs)'),
 fig(night.groupby('city').cm.mean(), 'Night contribution margin per order by city (Rs)'),
 PageBreak(), h('4. Experiment'), p(f'Night orders per assigned user rose {lift_txt}. Pre-launch order counts and city mix were balanced. Account age differed slightly (p = 0.009), which is a caveat.'),
 table([['Metric','Free','Control','Lift %','p-value']]+[[m, f'{r.free:.4f}', f'{r.control:.4f}', f'{r.lift_pct:.2f}', '<0.0001' if r.p_value<.0001 else f'{r.p_value:.4f}'] for m,r in ex.iterrows()], [140,80,80,70,70]),
 p('Method: Welch t-test per user with 95% intervals. AOV covers only users who placed night orders, so it is not a pure randomised comparison.'),
 fig(wk.set_index('week').lift_pct, 'Night-order lift by week (%): early effect fades', 'line'),
 h('5. Do night customers order more in the daytime?'), table([['Group','Day orders per user per week, before','after']]+[[i, f'{r.before:.3f}', f'{r.after:.3f}'] for i,r in beh.iterrows()]),
 p('The groups chose themselves, so differences do not show that night delivery caused them.'),
 PageBreak(), h('6. The 12 business questions, with SQL')]
text = (R/'answers.md').read_text(encoding='utf-8')
found = 0
for title, result, sql in re.findall(r'## (.*?)\n+```\n(.*?)\n```\n+```sql\n(.*?)\n```', text, re.S):
    found += 1
    wrap = dict(maxLineLength=95, newLineChars='    ')
    rep += [P(title, ss['Heading3']), Preformatted(result, ss['Code'], **wrap), Preformatted(sql, ss['Code'], **wrap)]
assert found==12, f'expected 12 answers, found {found}'
SimpleDocTemplate(str(R/'final_analysis_report.pdf'), pagesize=A4, leftMargin=45, rightMargin=45).build(rep)
print(sc.round(1)); print(beh.round(3)); print('scale', round(scale,4), 'breakeven', round(be_fee,1))
