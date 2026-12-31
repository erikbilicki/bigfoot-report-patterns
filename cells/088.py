# Download the North Carolina bear harvest tables and check that their text can be read
# status: succeeded

import requests, os, importlib
G=os.environ['CS_WORKDIR']+'/.cache/agency/'
for mod in ['pypdfium2','pdfplumber','pypdf','fitz']:
    try: importlib.import_module(mod); print('have',mod)
    except Exception as e: print('no',mod)
for n in [5269,5270,5271,5272,5280]:
    fn=G+'nc_%d.pdf'%n
    if not os.path.exists(fn):
        r=requests.get('https://www.ncwildlife.gov/media/%d/download'%n,timeout=90,headers={'User-Agent':'Mozilla/5.0 (research; county bear harvest tables)'})
        print(n,r.status_code,r.headers.get('content-type'),len(r.content),r.headers.get('content-disposition'))
        if r.status_code==200 and r.content[:4]==b'%PDF': open(fn,'wb').write(r.content)
try:
    import pypdfium2 as pdfium
    for n in [5269,5270,5271,5272,5280]:
        fn=G+'nc_%d.pdf'%n
        if not os.path.exists(fn): continue
        pdf=pdfium.PdfDocument(fn); t=pdf[0].get_textpage().get_text_range(); print('\n=====',n,'pages',len(pdf),'chars',len(t)); print(t[:700])
except Exception as e: print('pdf read failed',type(e).__name__,e)
