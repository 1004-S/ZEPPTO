"""Ask the Data: maps a question to safe, predefined Pandas calculations. No SQL or code is executed."""
import re

METRICS = [  # (words to look for, label, calculation) - first match wins
    (r'refund', 'Refund rate %', lambda g: 100*g.refund.sum()/g.gmv.sum()),
    (r'on.?time|late deliver', 'On-time %', lambda g: 100*g.on_time.mean()),
    (r'margin|profit|loss|losing', 'Contribution margin per order (Rs)', lambda g: g.cm.mean()),
    (r'aov|average order', 'Average order value (Rs)', lambda g: g.gmv.mean()),
    (r'net gmv', 'Net GMV (Rs)', lambda g: g.gmv.sum()-g.refund.sum()),
    (r'gmv|revenue|sales', 'GMV (Rs)', lambda g: g.gmv.sum()),
    (r'customers|users', 'Customers', lambda g: g.customer_id.nunique()),
    (r'order', 'Orders', lambda g: len(g))]
GROUPS = [(r'(by|per|each|which) (city|cities)', 'city'), (r'(by|per|each) hour', 'hour'),
          (r'(by|per|each) week|weekly', 'week'), (r'experiment|free delivery|control', 'grp'),
          (r'night (vs|versus|and) day|day (vs|versus|and) night', 'period')]
CITIES = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','mumbai':'Mumbai','gurugram':'Gurugram',
          'gurgaon':'Gurugram','hyderabad':'Hyderabad'}

def answer(question, d):
    """Return (table, description), or (None, None) if the question is not understood."""
    q = question.lower()
    metric = next((m for m in METRICS if re.search(m[0], q)), None)
    if not metric: return None, None
    # Refuse conditions this parser cannot apply, rather than silently ignoring them
    if re.search(r'yesterday|today|month|january|august|september|october|november|weekend|store|rider|why|will|share|percent|repeat|conversion|lift|last|previous|next', q):
        return None, None
    group = next((col for pat, col in GROUPS if re.search(pat, q)), None)
    used = ['all 16 weeks' if re.search(r'all (16 )?weeks|all data', q) else 'since launch']
    if used[0]=='since launch': d = d[d.since_launch==1]
    cities = sorted({v for k, v in CITIES.items() if k in q})
    if cities:
        d = d[d.city.isin(cities)]; used += cities
        if len(cities)>1: group = 'city'
    if group!='period':
        for word, flag in (('night',1), ('day',0)):
            if re.search(rf'\b{word}(s|time)?\b', q): d = d[d.is_night==flag]; used.append(word+' orders'); break
    calc = metric[2]
    if group:
        t = d.groupby(group).apply(calc, include_groups=False).round(2).reset_index(name=metric[1])
    else:
        t = __import__('pandas').DataFrame({metric[1]:[round(calc(d), 2)]})
    return t, f"{metric[1]} | {', '.join(used)}" + (f' | by {group}' if group else '')
