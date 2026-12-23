"""Run under Unsloth Studio Python. All writes and index files are temporary."""
from pathlib import Path
import io
import json
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

import pymupdf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"outputs/Glimmer-Studio"))
import workshop as w
import project_rag as rag
import browser_reader as br
import vision_worker as vision


def documents(project):
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((30, 60), "Reference manual")
        pdf.new_page().insert_text((30, 60), "Flange torque MAUVE7291")
        pdf.save(project/"reference.pdf")
    # Minimal OOXML packages processed by the actual isolated document_text.py.
    with ZipFile(project/"notes.docx","w") as doc:
        doc.writestr("word/document.xml", '<document><body><p><r><t>Gear BRASS8412</t></r></p></body></document>')
    with ZipFile(project/"materials.xlsx","w") as doc:
        doc.writestr("xl/workbook.xml", '<workbook xmlns:r="urn:r"><sheets><sheet name="Stock" r:id="r1"/></sheets></workbook>')
        doc.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>')
        doc.writestr("xl/worksheets/sheet1.xml", '<worksheet><sheetData><row r="12"><c r="B12" t="inlineStr"><is><t>COBALT2173</t></is></c></row></sheetData></worksheet>')


def check(root):
    w.BOX.mkdir()
    w.OUT.mkdir()
    p=w.BOX/"Alpha"
    p.mkdir()
    documents(p)
    (p/"long.txt").write_text("Header "*200+"LATE6067",encoding="utf8")
    w.project_memory("Beta","remember","material","OTHERPRJ453")
    def search(q,**kw):
        return json.loads(w.search_project(folder=r"Inbox\Alpha",query=q,mode="lexical",**kw))
    for key,mark in [('MAUVE7291','Page 2'),('BRASS8412','Paragraph 1'),('COBALT2173','Stock row 12: B12='),('LATE6067','LATE6067')]:
        result=search(key)
        assert result["index_stats"]["doc_extract_errors"]==0, result
        assert mark in result["results"][0]["snippet"], result
    assert not search("COBALT2173",include_docs=False)["results"]
    assert search("COBALT2173")["index_stats"]["files_reindexed"]==0
    (p/"reference.pdf").write_bytes(b"%PDF-invalid")
    result=search("MAUVE7291")
    assert result["index_stats"]["doc_extract_errors"]==1 and not result["results"]
    try:
        search("OTHERPRJ453",project="Beta")
    except w.Feedback:
        pass
    else:
        raise AssertionError("Mixed project memory and code")
    assert not search("OTHERPRJ453")["results"]
    assert search("",action="clear")["cleared"]
    assert not list((root/"Index").iterdir())
    print("PASS real PDF and Office extraction, late match, staleness, isolation and clear")

    class Embed:
        def __init__(self):
            self.calls=[]
        def embed_texts(self,texts,**kwargs):
            self.calls.append(texts)
            return [rag._pack_vector([1,0] if "one" in text else [0,1]) for text in texts]

    import sqlite3
    db=sqlite3.connect(":memory:")
    try:
        rag._init_db(db)
        rows=[dict(id=i,rel_path=name,symbol="same",content="same",content_sha256="same") for i,name in enumerate(("one","two"))]
        backend=Embed()
        for _ in range(2):
            assert list(rag._neural_ranks(db,rows,"one",backend,{},dict(fingerprint="fixture")))==[0]
        assert list(map(len,backend.calls))==[2,1,1]
    finally:
        db.close()
    print("PASS path-specific embedding reuse with a fixture embedder")

    buf=io.BytesIO()
    Image.new("RGB",(1,1),"white").save(buf,"PNG",transparency=(255,255,255))
    assert br._is_fully_transparent(buf.getvalue())
    assert vision.analyze_image_bytes(buf.getvalue())["has_alpha"]
    rows=[dict(url="https://example.org/lazy.png",fallbacks=["https://example.org/"+n+".png"]) for n in ("one","two")]
    assert len(br.image_candidates(rows,set()))==2
    print("PASS RGB transparency and distinct fallbacks on shared lazy image URLs")

    for module, manager in ((vision, vision.VisionManager), (rag, rag.EmbeddingManager)):
        settings=root/(module.__name__+".json")
        module.save_settings({"endpoint_url":"http://127.0.0.1:8877/example-private-route/v1"},settings)
        instance=manager(settings_path=settings)
        assert "example-private-route" not in json.dumps(instance.status())
        if module is vision:
            with patch.object(instance,"_http_json",return_value=(200,b'{"choices":[{"message":{"content":"Match"}}]}')):
                reply=instance.inspect_bytes(buf.getvalue(),allow_blank=True)
                assert "example-private-route" not in json.dumps(reply) and reply["status"]=="inspected"
    print("PASS loopback routes stay out of model-facing status and inspection metadata")


if __name__=="__main__":
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        with patch.object(w,"BOX",root/"Inbox"), patch.object(w,"OUT",root/"Results"):
            check(root)
