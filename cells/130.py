# Sample table: how many BFRO reports each analysis uses, and why
# status: succeeded | started: 2026-12-31T15:15:30.693Z

A = ball.copy(); n0 = len(A); inbox = A.lat.between(24, 50) & A.lon.between(-125, -66); fips_all = pd.Series([county_of(x, y) if ok_ else None for x, y, ok_ in zip(A.lon, A.lat, inbox)], index=A.index)
print('all reports 1970 to 2021 with coordinates:', n0, '| classes', A.cls.value_counts().to_dict())
print('outside the lower-48 box (Alaska and others):', (~inbox).sum(), A.state[~inbox].value_counts().to_dict()); print('inside the box but in no county outline:', (inbox & fips_all.isna()).sum(), A.state[inbox & fips_all.isna()].value_counts().to_dict())
inland = fips_all.notna(); print('placed in a county:', inland.sum(), '| in the 3,100 land cover counties:', fips_all.isin(d.index).sum(), '| in the 2,950 forest counties:', fips_all.isin(dF.index).sum(), '| in the 115 restored counties:', fips_all.isin(plains).sum())
print('Class A or B among lower-48 reports:', (inbox & A.cls.isin(['A', 'B'])).sum(), '| Class A or B among all:', A.cls.isin(['A', 'B']).sum(), '| Class C:', (A.cls == 'C').sum())
dt = pd.to_datetime(A.date, errors='coerce'); print('with a date:', dt.notna().sum(), '| not on the 1st or 15th:', (dt.notna() & ~dt.dt.day.isin([1, 15])).sum(), '| season field:', A.season.value_counts(dropna=False).to_dict())
print('summer or winter season, lower 48:', (inbox & A.season.isin(['Summer', 'Winter'])).sum(), '| dated 2010 to 2021:', A.year.between(2010, 2021).sum(), '| of those in the land cover counties:', (A.year.between(2010, 2021) & fips_all.isin(d.index)).sum())
miss_lc = A[inland & ~fips_all.isin(d.index)]; print('placed in a county but not in the land cover model:', len(miss_lc), miss_lc.state.value_counts().to_dict())
