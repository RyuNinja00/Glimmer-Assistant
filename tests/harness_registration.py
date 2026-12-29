"""Test real registration without touching the primary helper, user profile or model."""
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work/deferral"))
from disposable import isolated, port
from registered import refresh, registration

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    with isolated() as (client, root):
        from bench import fixtures
        import bridge
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"work"))
        from install import current_project_tools
        number = port()
        assert number not in (8888, 18871)
        with fixtures(), patch.object(bridge, "PORT", number), \
             patch.object(bridge, "URL", f"http://127.0.0.1:{number}"), \
             registration(client, root) as (sid, card):
            refresh(client, sid)
            refresh(client, sid)
            with bridge.requests.Session() as http:
                http.trust_env = False
                for fields in ({}, dict(bridge.headers(), Origin="https://example.org")):
                    reply = http.get(bridge.URL+"/activity", headers=fields, allow_redirects=False, timeout=3)
                    assert reply.status_code == 401
                reply = http.get(bridge.URL+"/activity", headers=bridge.headers(), allow_redirects=False, timeout=3)
                assert reply.headers["Cache-Control"] == "no-store" and reply.json() == bridge.activity()
                assert set(reply.json()) == {"active", "last"} and not reply.json()["active"]
                print("PASS authenticated local activity, no origin access, no caching")
            assert current_project_tools(client.call("/api/mcp/servers/"+sid+"/tools"))
            assert all(card["assistant"][k] for k in ("webSearch", "webFetch", "codeTools", "mcpTools"))
            assert "Use deep_research for ordinary web searches" in card["description"]
            assert "Use native web_search only when explicitly requested" in card["description"]
            print("PASS temporary favorite, authenticated helper and repeat tool discovery",len(client.call("/api/mcp/servers/"+sid+"/tools")))
    assert not root.exists()
    print("PASS temporary profile removed")
