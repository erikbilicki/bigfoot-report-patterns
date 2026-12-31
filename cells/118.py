# Read BFRO's public report pages for the filing date ("Submitted by ... on ...") and time-of-day field
# status: succeeded | started: 2026-12-31T14:27:44.981Z

# One request per second, resumable; the site has no robots file (404). Raw pages are kept in .cache only and not redistributed.
import os, re, html, time, gzip, urllib.request, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; D = C + 'bfro_pages/'; os.makedirs(D, exist_ok=True)
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)]; ids = sorted(b.report.astype(int).unique()); print('reports to read', len(ids), flush=True)
UA = {'User-Agent': 'research script (independent researcher in Minnesota; one request per second)'}
def field(x, k, stop):
    m = re.search(k + r'\s*(.*?)\s*(?=' + stop + r')', x); return m.group(1)[:200] if m else None
rows, bad, t0 = [], 0, time.time()
for n, i in enumerate(ids):
    f = D + '%d.html.gz' % i
    if os.path.exists(f): raw = gzip.open(f, 'rb').read()
    else:
        t = time.time()
        try: raw = urllib.request.urlopen(urllib.request.Request('https://www.bfro.net/GDB/show_report.asp?id=%d' % i, headers=UA), timeout=40).read(); gzip.open(f, 'wb').write(raw); bad = 0
        except Exception as e:
            bad += 1; rows.append(dict(report=i, error=str(e)[:80])); print('failed', i, str(e)[:80], flush=True)
            if bad >= 5: print('five failures in a row: stopping', flush=True); break
            time.sleep(5); continue
        time.sleep(max(0, 1.0 - (time.time() - t)))
    x = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', raw.decode('latin-1'))))
    m = re.search(r'Submitted by (.{0,60}?) on (\w+day, \w+ \d{1,2}, \d{4})', x)
    rows.append(dict(report=i, by=m.group(1) if m else None, submitted=m.group(2) if m else None, year=field(x, 'YEAR:', 'SEASON:'), season=field(x, 'SEASON:', 'MONTH:|STATE:'), month=field(x, 'MONTH:', 'DATE:|STATE:'), date=field(x, r'(?<!TO )DATE:', 'STATE:'),
                     time_cond=field(x, 'TIME AND CONDITIONS:', 'ENVIRONMENT:|Follow-up|About BFRO'), followup='Follow-up investigation' in x, chars=len(x)))
    if n % 300 == 0: pd.DataFrame(rows).to_csv(C + 'bfro_filing_dates.csv', index=False); print(n, 'done, %.0f s' % (time.time() - t0), flush=True)
r = pd.DataFrame(rows); r.to_csv(C + 'bfro_filing_dates.csv', index=False)
print('pages read', len(r), '| with a filing date', r.submitted.notna().sum(), '| with a time field', r.time_cond.notna().sum(), '| errors', r.get('error', pd.Series(dtype=str)).notna().sum(), '| %.0f s' % (time.time() - t0))
print(r.head(5).to_string())
