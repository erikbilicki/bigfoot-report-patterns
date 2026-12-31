# Check the parsed North Carolina harvest against the agency yearly totals and find the Piedmont share
# status: succeeded

import re
for fn,zone in [('nc_5270.pdf',True),('nc_5271.pdf',False)]:
    t=pdfium.PdfDocument(A+fn)[0].get_textpage().get_text_range(); hh=parse(A+fn,zone)
    ln=[l for l in t.replace('\r','').split('\n') if l.startswith('Totals')][0]; tot=[int(x) for x in ln.replace(',','').split()[1:] if x.isdigit()]
    print(fn,'agency row:',len(tot),'values, last',tot[-3:]); col=hh.sum(0).values.tolist()
    print('   yearly sums match agency row:',col==tot[:30],'| parsed total',sum(col),'| agency grand total',tot[30] if len(tot)>30 else None)
t=pdfium.PdfDocument(A+'nc_5280.pdf')[0].get_textpage().get_text_range().replace('\r','').split('\n')
print(t[0]); print([l for l in t if l[:4] in('1996','2005','2015','2024','2025')]); print(t[-6:])
ncall=pd.DataFrame([l.replace(',','').split() for l in t if re.match(r'^(19|20)\d\d ',l)])
print(ncall.tail(3).to_string())
