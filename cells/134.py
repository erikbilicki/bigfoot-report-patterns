# Retry the 48 BFRO pages whose connection was reset (one request per second, two tries each), then run the date analysis on every page read
# status: succeeded | started: 2026-12-31T15:47:24.735Z

# Analysis code: .cache/filing_dates.py (kept with the archive as scripts/filing_dates.py)
import os, time, gzip, urllib.request, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; D = C + 'bfro_pages/'
b0 = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b0 = b0[(b0.year >= 1970) & (b0.year <= 2021)]; todo = [int(i) for i in sorted(b0.report.astype(int).unique()) if not os.path.exists(D + '%d.html.gz' % i)]; print('pages still to read', len(todo))
UA = {'User-Agent': 'research script (independent researcher in Minnesota; one request per second)'}; got = 0
for i in todo:
    for attempt in range(2):
        try:
            raw = urllib.request.urlopen(urllib.request.Request('https://www.bfro.net/GDB/show_report.asp?id=%d' % i, headers=UA), timeout=40).read(); gzip.open(D + '%d.html.gz' % i, 'wb').write(raw); got += 1; time.sleep(1.0); break
        except Exception as e: time.sleep(3)
print('read on retry', got, 'of', len(todo))
exec(open(C + 'filing_dates.py').read())
