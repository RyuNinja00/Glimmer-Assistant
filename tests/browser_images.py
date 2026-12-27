"""Actual Chromium and MCP with synthetic public transport. Never contacts a site."""
import asyncio
import base64
import io
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image
from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"outputs/Glimmer-Studio"))
import workshop as w
import research_tools as r

URL = "https://example.com/page"
CDN = "https://media.example.org"
PAGE = f"""<main><p>Workshop fixture with a collection of public images.</p>
<img alt="Birch" width="100" height="50" src="{CDN}/birch.png">
<img alt="Duplicate" width="100" height="50" src="{CDN}/copy.png">
<img alt="Maple" width="100" height="50" data-src="{CDN}/maple.png">
<img alt="Hidden" hidden src="{CDN}/private.png">
<img src="https://localhost/test.png">
<img src="{CDN}/unsafe.png?token=synthetic">
<a href="{CDN}/oak.png">Oak</a><a href="/article">Read more</a>
</main>"""

def png(color):
    output=io.BytesIO()
    Image.new("RGB",(90,60),color).save(output,"PNG")
    return output.getvalue()

async def exercise(client):
    await client.initialize()
    tools={item.name:item for item in (await client.list_tools()).tools}
    assert len(tools)==27 and tools["browser_read"].annotations.read_only_hint
    assert tools["inspect_image"].annotations.read_only_hint
    assert tools["search_project"].annotations.read_only_hint
    assert tools["browser_read"].input_schema["properties"]["image_count"]["type"]=="integer"
    assert tools["browser_read"].input_schema["properties"]["vision_question"]["type"]=="string"
    files={"/birch.png":png("red"),"/maple.png":png("blue"),"/oak.png":png("green")}
    files["/copy.png"]=files["/birch.png"]
    history=[]
    def transport(url,deadline,limit=r.LIMIT,asset_types=()):
        history.append(url)
        path=urlsplit(url).path
        if path=="/robots.txt":return 200,"text/plain",b"User-agent: *\nDisallow: /restricted", ""
        if url=="https://example.com/birch.png":return 200,"image/png",files[path],""
        if path=="/delayed":
            time.sleep(1.6)
            return 200,"text/plain",b"Completed delayed results",""
        if url==URL:return 200,"text/html",PAGE.encode(),""
        assert url.startswith(CDN+"/") and "image/png" in asset_types and limit<=1_800_000
        if path=="/timeout.png":raise TimeoutError
        if path=="/redirect.png":return 302,"text/plain",b"","https://localhost/"
        if path=="/invalid.png":return 200,"image/png",b"<html>not an image</html>",""
        if path=="/forbidden.png":return 403,"text/html",b"",""
        if path=="/mismatch.png":return 200,"image/jpeg",files["/oak.png"],""
        return 200,"image/png",files[path],""

    async def call(url,**args):
        reply=await client.call_tool("browser_read",dict(url=url,**args))
        assert not reply.is_error,reply.content[0].text[:150]
        meta=json.loads(reply.content[0].text)
        images=reply.content[1:]
        assert len(images)==meta.get("attached_count",0)
        for block,row in zip(images,meta["attachments"] if images else []):
            assert block.type=="image" and block.mime_type=="image/png"
            assert block.data not in reply.content[0].text
            assert base64.b64decode(block.data,validate=True)==files[urlsplit(row["url"]).path]
        return meta

    with patch.object(r,"raw",side_effect=transport), patch.object(r,"pace"), \
         patch.object(r,"ROBOTS",{}), patch.object(r.socket,"getaddrinfo",side_effect=AssertionError):
        for html, action, status in [
            ("""<a href="/more" onclick="event.preventDefault();document.querySelector('main').textContent='Expanded results'">More</a>""",
             dict(follow_text="More"), "follow_status"),
            ("""<form onsubmit="event.preventDefault();setTimeout(()=>document.querySelector('main').textContent='Expanded results',450)"><input type=search name=q></form>""",
             dict(search_text="Maple"), "search_status"),
        ]:
            body=("<main>Initial text</main>"+html).encode()
            with patch.object(r,"get",return_value=(URL,"text/html",body)):
                result=await asyncio.wait_for(call(URL,**action),timeout=12)
                assert result[status]=="Page text changed without navigation" and "Expanded results" in str(result),result
        slow=b"""<main>Initial</main><a href="/next" onclick="event.preventDefault();
        const m=document.querySelector('main');m.textContent='Temporary message';
        fetch('/delayed').then(r=>r.text()).then(t=>m.textContent=t)">More</a>"""
        with patch.object(r,"get",return_value=(URL,"text/html",slow)):
            result=await call(URL,follow_text="More")
            assert "Completed delayed results" in str(result["passages"]),result
        blocked=b"""<main>Initial</main><a href="/next" onclick="event.preventDefault();
        document.querySelector('main').textContent='Verify you are human'">More</a>"""
        with patch.object(r,"get",return_value=(URL,"text/html",blocked)):
            result=await call(URL,follow_text="More")
            assert result["status"]=="manual_review" and "passages" not in result
        page=await call(URL)
        assert page["images_found"]==4 and page["links"][0]["url"].endswith("/article")
        assert page["image_labels_in_page_order"]==["Birch","Duplicate","Maple"] and page["next_image"]==3
        assert all(not u.startswith(CDN) for u in history)
        same = "https://example.com/birch.png"
        with patch.object(r,"get",return_value=(URL,"text/html",b'<main><img alt="Birch" src="/birch.png"></main>')):
            assert (await call(URL))["images_found"]==1 and same not in history
            await call(URL, load_page_images=True)
            assert same in history
            history.clear()
            assert (await call(URL, image_count=1, load_page_images=True))["attached_count"]==1
            assert history.count(same)==2  # page load event and bounded attachment fetch
        first=await call(URL,image_count=1,focus="Birch")
        assert first["next_image"]==1 and first["attachments"][0]["label"]=="Birch"
        second=await call(URL,image_count=1,focus="Birch",start_image=first["next_image"])
        assert second["attachments"][0]["label"]=="Oak"
        page=await call(URL,image_count=4,focus="Maple")
        assert page["attached_count"]==3 and page["attachments"][0]["label"]=="Maple"
        assert not any("private" in u or "unsafe" in u or "localhost" in u for u in history)
        for name,status in [("invalid","invalid_image"),("mismatch","invalid_image"),
                            ("restricted","robots_denied"),("timeout","network_error"),
                            ("forbidden","image_http"),("redirect","image_http")]:
            page=await call(CDN+"/"+name+".png",image_count=1)
            assert page["attached_count"]==0 and page["failures"][0]["status"]==status,page
        assert not any("restricted" in u or "localhost" in u for u in history)
        assert (await call(CDN+"/oak.png",image_count=1))["attached_count"]==1
        for args in (dict(saved_file="Inbox/Thread.html",image_count=1),dict(url=URL,image_count=5)):
            assert (await client.call_tool("browser_read",args)).is_error
        with patch.object(r,"get",return_value=(URL,"text/html",b"<dialog open>Verify your age</dialog>")):
            result=await call(URL,image_count=1)
            assert result["status"]=="age_check" and not result["attached_count"]
        with patch.object(r,"get",return_value=(URL,"text/html",b"<p>No pictures in this public article.</p>")):
            result=await call(URL,image_count=1)
            assert result["attached_count"]==0 and "No image attached" in result["delivery"]

        # Desktop retest reproductions: lazy placeholder pairing, valid small icon, explicit pixel,
        # all-placeholder page, and 26-candidate page with transparent pixel and four SVGs.
        blank=io.BytesIO()
        Image.new("RGBA",(1,1),(0,0,0,0)).save(blank,"PNG")
        blank_bytes=blank.getvalue()
        icon=io.BytesIO()
        Image.new("RGB",(16,16),"purple").save(icon,"PNG")
        icon_bytes=icon.getvalue()
        files.update({"/blank.png":blank_bytes,"/icon16.png":icon_bytes})
        for idx in range(21):
            c_buf=io.BytesIO()
            Image.new("RGB",(80,60),(idx*10%255,(idx*37)%255,(idx*73)%255)).save(c_buf,"PNG")
            files[f"/cat{idx}.png"]=c_buf.getvalue()

        lazy_html=(
            f'<main><img alt="LazyReal" width="100" height="80" data-src="{CDN}/birch.png" src="{CDN}/blank.png">'
            f'<img alt="Ghost" width="100" height="80" src="{CDN}/blank.png">'
            f'<img alt="TinyIcon" width="16" height="16" src="{CDN}/icon16.png">'
            f'<img alt="MaplePhoto" width="100" height="80" src="{CDN}/maple.png"></main>'
        )
        history.clear()
        with patch.object(r,"get",return_value=(URL,"text/html",lazy_html.encode())):
            res=await call(URL,image_count=3)
            assert res["attached_count"]==3 and res["placeholder_skipped_count"]==1 and res["shortfall"]==0
            assert res["status"]=="images_attached" and res["text_status"]=="no_readable_content"
            assert {row["label"] for row in res["attachments"]}=={"LazyReal","TinyIcon","MaplePhoto"}
            assert res["visually_verified_count"]==0

        # Explicit pixel request and direct blank image URL remain accessible (no blanket exclusion).
        with patch.object(r,"get",return_value=(URL,"text/html",f'<main><img alt="Pixel" width="1" height="1" src="{CDN}/blank.png"></main>'.encode())):
            px=await call(URL,image_count=1,focus="transparent pixel")
            assert px["attached_count"]==1 and px["placeholder_skipped_count"]==0
            all_blank=await call(URL,image_count=3,focus="photos")
            assert all_blank["attached_count"]==0 and all_blank["placeholder_skipped_count"]==1 and all_blank["shortfall"]==3
        direct_px=await call(CDN+"/blank.png",image_count=1)
        assert direct_px["attached_count"]==1

        # 26-candidate fixture (21 usable, 1 transparent placeholder, 4 SVGs)
        gallery="".join(
            [f'<img alt="Item {i}" width="100" height="80" src="{CDN}/cat{i}.png">' for i in range(21)]
            + [f'<img alt="BlankSlot" width="100" height="80" src="{CDN}/blank.png">']
            + [f'<img alt="Vector {i}" width="100" height="80" src="{CDN}/vec{i}.svg">' for i in range(4)]
        )
        with patch.object(r,"get",return_value=(URL,"text/html",f"<main>{gallery}</main>".encode())):
            total_att=0;total_svg=0;total_ph=0;offset=0
            for _ in range(10):
                batch=await call(URL,image_count=4,start_image=offset)
                assert batch["candidates_total"]==26 and batch["visually_verified_count"]==0
                total_att+=batch["attached_count"]
                total_svg+=batch["unsupported_format_count"]
                total_ph+=batch["placeholder_skipped_count"]
                if batch["exhausted"]:
                    assert "next_image" not in batch
                    break
                offset=batch["next_image"]
            assert (total_att,total_ph,total_svg)==(21,1,4)
        print("PASS native image blocks, ranking, lazy placeholders, small icon, explicit pixel, 26-candidate paging, deduplication, challenges, offline boundaries and recovery")

async def main():
    server=w.server._lowlevel_server
    async with create_client_server_memory_streams() as (cin,cout):
        task=asyncio.create_task(server.run(*cout,server.create_initialization_options()))
        try:
            async with ClientSession(*cin,read_timeout_seconds=75) as client:
                await exercise(client)
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)

if __name__=="__main__":
    assert __debug__
    asyncio.run(main())
