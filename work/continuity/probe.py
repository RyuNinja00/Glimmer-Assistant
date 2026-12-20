import sys,tempfile,json,shutil,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import *
sys.path.insert(0,str(D))
import workshop as w
from bring_files import copy_one
def record(folder):
    folder.mkdir(exist_ok=True)
    import pymupdf,docx
    pdf=pymupdf.open()
    pdf.new_page().insert_text((55,90),'Mock design review for local regression testing.')
    pdf.new_page().insert_text((55,90),'The team chose a latch gap of 0.42 mm for the revised sample.')
    pdf.save(str(folder/'WorkshopGuideDemo.pdf'))
    pdf.close()
    doc=docx.Document()
    doc.add_heading('Mock review for Workshop',1)
    doc.add_paragraph('Previous tests have been archived.')
    doc.add_paragraph('The next test is to measure gasket compression at three corners.')
    doc.save(folder/'WorkshopNotesDemo.docx')
    with zipfile.ZipFile(folder/'WorkshopDataDemo.xlsx','w') as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Inventory" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Bin</t></is></c><c r="B1" t="inlineStr"><is><t>Washers</t></is></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>Elm</t></is></c><c r="B2"><v>17</v></c></row><row r="3"><c r="A3" t="inlineStr"><is><t>Red</t></is></c><c r="B3"><v>4</v></c></row><row r="4"><c r="B4"><f>SUM(B2:B3)</f></c></row></sheetData></worksheet>')
    project=folder/'WorkshopPractice';project.mkdir()
    (project/'WORKSHOP.md').write_text('Measurements in millimeters. Target gasket gap 0.3 mm. Project is a mock fixture.')
    (project/'part.json').write_text('{"measured_gap":0.28}')
    save(folder.parent/'demo-hashes.json',{f.relative_to(folder).as_posix():sha(f) for f in folder.rglob('*') if f.is_file()})
def scenarios(tmp):
    w.ROOT=D;w.CAD=D.parent.parent/'work/cad-env/Scripts/python.exe'
    w.OUT=tmp/'Results';w.BOX=tmp/'Inbox'
    w.OUT.mkdir();w.BOX.mkdir()
    demo=tmp/'demo'
    if not demo.exists():record(demo)
    for f,expected in [('WorkshopGuideDemo.pdf','Page 2: The team chose a latch gap of 0.42'),('WorkshopNotesDemo.docx','Paragraph 3: The next test'),('WorkshopDataDemo.xlsx','A2=Elm | B2=17')]:
        assert copy_one(demo/f)==f
        result=w.read_file(f)
        print(result[:350],flush=True)
        assert expected in result
    assert 'no cached value' in result
    assert copy_one(demo/'WorkshopGuideDemo.pdf')=='WorkshopGuideDemo-2.pdf'
    def refused(fn):
        try:fn()
        except (ValueError,OSError):return
        raise AssertionError('Should be refused')
    refused(lambda:copy_one(w.BOX/'WorkshopGuideDemo.pdf'))
    p=tmp/'private.txt';p.write_text('password = fake123456')
    refused(lambda:copy_one(p))
    p=tmp/'broken.pdf';p.write_text('not a document')
    copy_one(p)
    refused(lambda:w.read_file(p.name))
    refused(lambda:w.read_file('../broken.pdf'))
    import pymupdf
    doc=pymupdf.open();doc.new_page();doc.save(str(w.BOX/'scan.pdf'));doc.close()
    refused(lambda:w.read_file('scan.pdf'))
    shutil.copytree(demo/'WorkshopPractice',w.BOX/'WorkshopPractice')
    assert '0.3 mm' in w.project_map('Inbox/WorkshopPractice')
    r=json.loads(w.revise_project('Inbox/WorkshopPractice',[]))
    r2=json.loads(w.revise_project(r['relative_folder'],[dict(file='part.json',old='0.28',new='0.32')]))
    assert r['project']==r2['project']=='WorkshopPractice'
    w.save_handoff('WorkshopPractice','Keep settings',['prototype'])
    def latest():return json.loads(w.resume_project('WorkshopPractice'))
    state=latest()
    assert state['latest']['folder']==r2['relative_folder'] and state['handoffs'] and state['project_context'] and state['latest']['modified']==['part.json'] and state['previous_folders']==[r['relative_folder']]
    assert not json.loads(w.resume_project('Workshop'))['found']
    (Path(r2['folder'])/'part.json').write_text('changed')
    assert latest()['latest']['integrity'].startswith('changed')
    assert 'WorkshopPractice' in w.resume_project()
    print('documents, import, safety and continuity checks passed',flush=True)
    if 'full' in sys.argv:
        c=json.loads(w.build_cad('plate',dict(width=60,depth=32,height=3,radius=4,holes=[]),project='PlateTrial'))
        assert len(json.loads(w.resume_project('PlateTrial'))['latest']['files'])==2
        print('CAD link passed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=U) as t:scenarios(Path(t))
