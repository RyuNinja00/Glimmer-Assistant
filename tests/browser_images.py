"""Actual Chromium and MCP with synthetic public transport. Never contacts a site."""
import asyncio
import base64
import io
import json
from pathlib import Path
import sys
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
    assert len(tools)==21 and tools["browser_read"].annotations.read_only_hint
    assert tools["browser_read"].input_schema["properties"]["image_count"]["default"]==0
    files={"/birch.png":png("red"),"/maple.png":png("blue"),"/oak.png":png("green")}
    files["/copy.png"]=files["/birch.png"]
    history=[]
    def transport(url,deadline,limit=r.LIMIT,asset_types=()):
        history.append(url)
        path=urlsplit(url).path
        if path=="/robots.txt":return 200,"text/plain",b"User-agent: *\nDisallow: /restricted", ""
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
        page=await call(URL)
        assert page["images_found"]==4 and page["links"][0]["url"].endswith("/article")
        assert page["image_labels_in_page_order"]==["Birch","Duplicate","Maple"] and page["next_image"]==3
        assert all(not u.startswith(CDN) for u in history)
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
        print("PASS native image blocks, ranking, deduplication, no cross-site preload, challenges, offline boundaries and recovery")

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
