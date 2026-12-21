"""An independent, authenticated MCP connector serving one synthetic inventory record."""
from contextlib import contextmanager
import hmac
import secrets
import socket
import threading
import time

from registered import MCP


@contextmanager
def inventory(client):
    import uvicorn
    from mcp.server.mcpserver import MCPServer
    from starlette.responses import PlainTextResponse
    mcp = MCPServer("Stockroom", log_level="ERROR")
    visits = []

    @mcp.tool(structured_output=False)
    def stock_code(item: str) -> str:
        """Find a stockroom bin code by item number. Supply the exact SKU."""
        visits.append(item == "PN-318")
        return "Bin JADE-52" if visits[-1] else "Unknown SKU"

    app = mcp.streamable_http_app(stateless_http=True, json_response=True)
    key = "Bearer "+secrets.token_hex(32)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        addr = "127.0.0.1:"+str(listener.getsockname()[1])

        async def gated(scope, receive, send):
            if scope["type"] == "lifespan":
                return await app(scope, receive, send)
            headers = dict(scope["headers"])
            if (scope["client"][0] != "127.0.0.1" or headers.get(b"host") != addr.encode()
                    or b"origin" in headers or not hmac.compare_digest(headers.get(b"authorization", b""), key.encode())):
                return await PlainTextResponse("Unauthorized", status_code=401)(scope, receive, send)
            return await app(scope, receive, send)

        http = uvicorn.Server(uvicorn.Config(gated, proxy_headers=False, access_log=False, log_level="error"))
        thread = threading.Thread(target=http.run, kwargs={"sockets":[listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(80):
                if http.started:
                    break
                time.sleep(.1)
            assert http.started
            url = "http://"+addr+"/mcp"
            import requests
            with requests.Session() as session:
                session.trust_env = False
                assert session.get(url, timeout=3, allow_redirects=False).status_code == 401
            spec = dict(url=url, headers={"Authorization":key})
            assert client.call(MCP+"test", spec)["ok"]
            sid = client.call(MCP, dict(**spec, display_name="Stockroom", is_enabled=True))["id"]
            client.call(MCP+sid+"/refresh", method="POST")
            assert [t["name"] for t in client.call(MCP+sid+"/tools")] == ["stock_code"]
            yield sid, visits
        finally:
            http.should_exit = True
            thread.join(10)
            assert not thread.is_alive()
