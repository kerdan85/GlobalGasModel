# ==========================================================
# yeartab.py
# Year-indexed inputs are tabulated at anchor years (2025, 2030, ... and any
# extra columns such as 2027). The model may be solved for ANY year: values are
# linearly interpolated between anchors and linearly extrapolated beyond the
# last (or before the first) two anchors, never below `floor`.
# At an anchor year the tabulated value is returned exactly.
# ==========================================================


def interp(points, year, floor=0.0):
    """points: {year: value}. Returns the value at `year`."""
    pts = sorted((int(y), float(v)) for y, v in points.items())
    year = int(year)
    for y, v in pts:
        if y == year:
            return v
    if len(pts) == 1:
        return pts[0][1]
    if year < pts[0][0]:
        (y0, v0), (y1, v1) = pts[0], pts[1]
    elif year > pts[-1][0]:
        (y0, v0), (y1, v1) = pts[-2], pts[-1]
    else:
        for (y0, v0), (y1, v1) in zip(pts[:-1], pts[1:]):
            if y0 < year < y1:
                break
    val = v0 + (v1 - v0) * (year - y0) / float(y1 - y0)
    return max(floor, val) if floor is not None else val


def row_value(row, year, floor=0.0):
    """row: pandas Series / dict whose year columns are named '2025', '2030', ..."""
    pts = {}
    for k, v in dict(row).items():
        ks = str(k)
        if ks.isdigit() and len(ks) == 4:
            try:
                fv = float(v)
            except (TypeError, ValueError):
                continue
            if fv == fv:                      # skip NaN
                pts[int(ks)] = fv
    return interp(pts, year, floor)


def dict_value(by_year, year, floor=0.0):
    """by_year: {year: number} or {year: {key: number}} -> value(s) at `year`."""
    first = next(iter(by_year.values()))
    if isinstance(first, dict):
        keys = set().union(*[set(d) for d in by_year.values()])
        return {k: interp({y: d[k] for y, d in by_year.items() if k in d}, year, floor)
                for k in keys}
    return interp(by_year, year, floor)


def table_row(df, year, year_col="Year", floor=0.0):
    """df has one row per anchor year (e.g. scenarios.csv). Returns a dict of
    every numeric column interpolated to `year`."""
    out = {}
    for c in df.columns:
        if c == year_col:
            continue
        out[c] = interp(dict(zip(df[year_col], df[c])), year, floor)
    return out


def integrate(years, values):
    """Trapezoidal integral of an annual rate sampled at `years` (e.g. BCM/yr
    solved every second year -> cumulative BCM). One point -> the value itself."""
    y = [float(v) for v in years]; v = [float(x) for x in values]
    if len(y) < 2:
        return float(sum(v))
    o = sorted(range(len(y)), key=lambda i: y[i])
    return float(sum(0.5 * (v[o[i]] + v[o[i + 1]]) * (y[o[i + 1]] - y[o[i]])
                     for i in range(len(o) - 1)))


def cumulative_share(df, num="leak", den="Displaced"):
    """100 * integral(num) / integral(den) over the solved years of a ledger."""
    d = integrate(df["Year"], df[den])
    return 100.0 * integrate(df["Year"], df[num]) / d if d > 1e-6 else float("nan")
