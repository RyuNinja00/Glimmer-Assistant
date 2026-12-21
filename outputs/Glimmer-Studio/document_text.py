"""Text extraction for selected local copies. No macros, recalculation, remote URLs, or attachments."""
import io,json,posixpath,re,sys,zipfile
from lxml import etree
def need(ok,msg):
    if not ok:raise ValueError(msg)
def xml(z,path):
    info=z.getinfo(path)
    need(info.file_size<=12_000_000,'XML part over 12 MB')
    parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False)
    root=etree.fromstring(z.read(info),parser)
    need(not root.getroottree().docinfo.doctype,'Unsupported XML declaration')
    return root
def flat(text):return ' '.join(str(text).split())
def strings(node):return ''.join(t.text or '' for t in node.findall('.//{*}t'))
def rows(data,suffix):
    if suffix=='.pdf':
        import pymupdf
        need(data.startswith(b'%PDF-'),'Unsupported PDF')
        with pymupdf.open(stream=data,filetype='pdf') as pdf:
            need(not pdf.needs_pass and len(pdf)<=250,'Encrypted PDF or more than 250 pages')
            for i,p in enumerate(pdf,1):
                text=p.get_text('text',sort=True)
                for line in text.splitlines():
                    if flat(line):yield f'Page {i}',flat(line)
        return
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries=z.infolist()
        need(len(entries)<=1500 and sum(i.file_size for i in entries)<=65_000_000,'Office archive too large')
        need(not any('vbaproject' in x.filename.lower() for x in entries),'Macro-enabled files unsupported')
        if suffix=='.docx':
            body=xml(z,'word/document.xml').find('{*}body')
            need(body is not None,'No readable document body')
            for i,p in enumerate(body.iterfind('.//{*}p'),1):
                text=flat(strings(p))
                if text:yield f'Paragraph {i}',text
            return
        need(suffix=='.xlsx','Unsupported document type')
        book=xml(z,'xl/workbook.xml')
        rels=xml(z,'xl/_rels/workbook.xml.rels')
        targets={r.get('Id'):r.get('Target') for r in rels if r.get('TargetMode')!='External'}
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            shared=[strings(i) for i in xml(z,'xl/sharedStrings.xml').findall('{*}si')]
        visible_sheets=[sh for sh in book.findall('./{*}sheets/{*}sheet') if sh.get('state','visible')=='visible']
        if len(visible_sheets)>1:
            yield 'Workbook','Sheets: '+', '.join(sh.get('name','?') for sh in visible_sheets)
        for sh in visible_sheets:
            key=next((v for k,v in sh.attrib.items() if k.endswith('}id')),None)
            dest=posixpath.normpath(posixpath.join('xl',targets.get(key,''))).lstrip('/')
            need(dest.startswith('xl/worksheets/'),'Unsupported worksheet')
            sheet=xml(z,dest)
            for row in sheet.iterfind('./{*}sheetData/{*}row'):
                if row.get('hidden') in ('true','1'):continue
                cells=[]
                for c in row.findall('{*}c'):
                    addr=c.get('r','?');t=c.get('t');v=c.findtext('{*}v','')
                    if t=='s':
                        need(v.isdigit() and int(v)<len(shared),'Invalid string cell')
                        v=shared[int(v)]
                    elif t=='inlineStr':v=strings(c)
                    elif t=='b':v={'1':'TRUE','0':'FALSE'}.get(v,v)
                    if c.find('{*}f') is not None:v=(v+' [cached formula]' if v else '[formula, no cached value]')
                    if v:cells.append(addr+'='+flat(v))
                if cells:yield f"{sh.get('name')} row {row.get('r','?')}",' | '.join(cells)
def main():
    suffix=sys.argv[1]
    limit=16_000_000
    data=sys.stdin.buffer.read(limit+1)
    need(len(data)<=limit,'Limit is 16 MB')
    lines=[];size=0
    for label,text in rows(data,suffix):
        for k in range(0,len(text),1400):
            part=label+': '+text[k:k+1400]
            size+=len(part)
            need(size<=2_000_000 and len(lines)<50000,'Extract exceeds limits. Supply a smaller section.')
            lines.append(part)
    need(lines,'No readable text. A scanned document may need OCR.')
    sys.stdout.buffer.write('\n'.join(lines).encode('utf8'))
if __name__=='__main__':
    try:main()
    except Exception as e:
        print(str(e)[:170] if type(e) is ValueError else 'Cannot extract a valid document. Use an unlocked text-based copy.',file=sys.stderr)
        raise SystemExit(1)
