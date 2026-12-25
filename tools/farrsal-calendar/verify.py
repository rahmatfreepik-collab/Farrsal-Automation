"""Independent calculation using calendar month grouping and directional counts."""

import calendar, datetime as dt, json, sys
from collections import defaultdict
from decimal import Decimal
from statistics import mean

s = json.load(open(sys.argv[1]))


def series(v):
    buckets = defaultdict(list)
    for d, n in v.items():
        d = dt.date.fromisoformat(d)
        buckets[d.year * 12 + d.month - 1].append(Decimal(str(n)))
    return {m: mean(a) for m, a in buckets.items()}


x = series(s["prices"]["oil"])
y = series(s["weekly"]["gas"])
for ystart, yend, lag, n, h in [
    (2017, 2022, 0, 60, 40),
    (2017, 2022, 1, 59, 42),
    (2022, 2027, 0, 59, 45),
    (2022, 2027, 1, 58, 33),
]:
    obs = []
    for m in range(ystart * 12, min(yend * 12, 2026 * 12 + 11) - lag):
        delta = (x[m] - x[m - 1]) * (y[m + lag] - y[m + lag - 1])
        if delta:
            obs.append(delta > 0)
    if (len(obs), sum(obs)) != (n, h):
        raise ValueError("Check published study and revisions")
    print("OK", ystart, lag, sum(obs), len(obs))
