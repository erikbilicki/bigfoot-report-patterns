# Find the harvest table rows the parser missed
# status: succeeded

for fn,zone in [('nc_5270.pdf',True),('nc_5271.pdf',False)]:
    t=pdfium.PdfDocument(A+fn)[0].get_textpage().get_text_range(); hh=parse(A+fn,zone); print(fn,'sum parsed',int(hh.values.sum()),'rows',len(hh))
    names=set(hh.index)
    for ln in t.replace('\r','').split('\n'):
        tok=ln.replace(',','').split()
        nm=' '.join(x for x in tok[:3] if not x.replace('%','').replace('-','').isdigit())
        if not any(ln.startswith(n+' ') for n in names): print('   UNPARSED:',ln[:160])
