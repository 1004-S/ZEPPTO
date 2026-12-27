"""Four-week night demand forecast: weekday pattern, with or without a linear trend."""
import numpy as np, pandas as pd

def daily_night(d, city=None):
    n = d[(d.is_night==1)&(d.since_launch==1)]
    if city: n = n[n.city==city]
    s = n.groupby(pd.to_datetime(n.created_ist).dt.normalize()).size()
    return s.reindex(pd.date_range('2026-09-28', s.index.max()), fill_value=0)

def fit(s, days, trend):
    """Least squares: one level per weekday, plus an optional daily slope."""
    def X(idx, t):
        m = np.eye(7)[idx.dayofweek]
        return np.column_stack([m, t]) if trend else m
    t = np.arange(len(s))
    beta = np.linalg.lstsq(X(s.index, t), s.values, rcond=None)[0]
    future = pd.date_range(s.index[-1]+pd.Timedelta('1D'), periods=days)
    resid = s.values - X(s.index, t) @ beta
    return pd.Series(X(future, np.arange(len(s), len(s)+days)) @ beta, future), resid.std(ddof=1)

def forecast(s, days=28):
    # Hold out the last 14 days and keep whichever model predicts them better
    err = {tr: (fit(s[:-14], 14, tr)[0]-s[-14:]).abs().mean() for tr in (False, True)}
    best = min(err, key=err.get)
    f, sd = fit(s, days, best)
    out = pd.DataFrame({'forecast':f, 'low':(f-1.96*sd).clip(lower=0), 'high':f+1.96*sd})
    return out, ('weekday pattern + trend' if best else 'weekday pattern'), 100*err[best]/s[-14:].mean()
