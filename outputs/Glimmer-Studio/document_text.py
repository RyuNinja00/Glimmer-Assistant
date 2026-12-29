"""Text extraction for selected local copies. No macros, recalculation, remote URLs, or attachments."""
import io,json,posixpath,re,sys,zipfile
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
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
def formatted(value, style, formats, epoch1904):
    """Display common Excel dates, times and percentages without evaluating formulas."""
    if not value or not style.isdigit() or len(style)>6 or int(style)>=len(formats):
        return value
    kind, mask = formats[int(style)]
    mask = re.sub(r'"[^"]*"|\\.|\[[^]]*\]', '', mask.split(';')[0]).lower()
    try:
        num = Decimal(value)
        if not num.is_finite() or abs(num)>10**12:
            return value
        if kind in (9,10) or '%' in mask:
            places = re.search(r'\.([0#]+)',mask)
            n = min(len(places[1]),12) if places else (2 if kind==10 else 0)
            return f'{num*100:.{n}f}%'
        date = kind in (14,15,16,17,22) or bool(re.search('[yd]',mask))
        clock = kind in (18,19,20,21,22,45,46,47) or bool(re.search('[hs]',mask))
        if not (date or clock):
            return value
        base = datetime(1904,1,1) if epoch1904 else datetime(1899,12,31)
        if not epoch1904 and num>=61:
            base -= timedelta(days=1)
        stamp = base+timedelta(days=float(num))
        day = '1900-02-29' if not epoch1904 and int(num)==60 else stamp.date().isoformat()
        return ' '.join(x for x in (day if date else '',stamp.strftime('%H:%M:%S') if clock else '') if x)
    except (InvalidOperation,OverflowError,ValueError):
        return value


def word_rows(body):
    table = paragraph = 0
    for item in body:
        if item.tag.endswith('}tbl') or item.tag=='tbl':
            table += 1
            for row, tr in enumerate(item.findall('{*}tr'),1):
                cells = [flat(' '.join(strings(p) for p in tc.iterfind('.//{*}p'))) for tc in tr.findall('{*}tc')]
                if any(cells):
                    yield f'Table {table} row {row}', ' | '.join(cells)
        else:
            for p in item.iter('{*}p'):
                paragraph += 1
                text=flat(strings(p))
                if text:yield f'Paragraph {paragraph}',text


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
            for name in sorted(z.namelist()):
                if re.fullmatch(r'word/header\d+\.xml',name):
                    for label,text in word_rows(xml(z,name)):
                        yield 'Header '+label,text
            yield from word_rows(body)
            return
        need(suffix=='.xlsx','Unsupported document type')
        book=xml(z,'xl/workbook.xml')
        rels=xml(z,'xl/_rels/workbook.xml.rels')
        targets={r.get('Id'):r.get('Target') for r in rels if r.get('TargetMode')!='External'}
        formats=[]
        options=book.find('{*}workbookPr')
        epoch1904=options is not None and options.get('date1904') in ('1','true')
        if 'xl/styles.xml' in z.namelist():
            styles=xml(z,'xl/styles.xml')
            masks={int(n.get('numFmtId')):n.get('formatCode','') for n in styles.findall('./{*}numFmts/{*}numFmt')}
            for xf in styles.findall('./{*}cellXfs/{*}xf'):
                kind=int(xf.get('numFmtId','0'))
                formats.append((kind,masks.get(kind,'')))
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
                    elif t in (None,'n'):v=formatted(v,c.get('s','0'),formats,epoch1904)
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
