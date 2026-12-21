"""Optional app-only Reddit thread reader. No browser cookies, redirects or account actions."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlsplit

import certifi
import urllib3

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reddit_auth

TOKEN = "https://www.reddit.com/api/v1/access_token"
API = "https://oauth.reddit.com/comments/"
HOSTS = {"www.reddit.com", "reddit.com", "old.reddit.com", "new.reddit.com"}
ID = r"[a-z0-9]{1,16}"


class Failure(Exception):
    """Only fixed diagnostic codes can leave the worker."""


def request(pool, url, headers, limit, body=None):
    response = pool.request("GET" if body is None else "POST", url, headers=headers, body=body,
                            redirect=False, retries=False, preload_content=False,
                            timeout=urllib3.Timeout(connect=3, read=5, total=7))
    try:
        if response.status != 200:
            codes = {400: "invalid_request", 401: "unauthorized", 403: "forbidden",
                     404: "not_found", 429: "rate_limited"}
            raise Failure("redirect_refused" if 300 <= response.status < 400
                          else codes.get(response.status, "http_error"))
        if response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise Failure("unsupported_encoding")
        data = response.read(limit+1, decode_content=False)
        if len(data) > limit:
            raise Failure("response_too_large")
        return json.loads(data)
    finally:
        response.close()


def listing(item):
    children = item["data"]["children"]
    if item["kind"] != "Listing" or not isinstance(children, list):
        raise ValueError()
    return children


def clean(value, limit):
    if not isinstance(value, str):
        raise ValueError()
    return " ".join(value.split())[:limit]


def parse(doc, article, offset):
    posts, replies = doc
    post, = listing(posts)
    data = post["data"]
    if post["kind"] != "t3" or data["id"] != article:
        raise ValueError()
    title = clean(data["title"], 160)
    body = clean(data.get("selftext", ""), 900)
    comments = []
    more = False
    stack = [(node, "t3_"+article) for node in reversed(listing(replies))]
    while stack and len(comments) < 120:
        node, parent = stack.pop()
        if node["kind"] == "more":
            more = True
            continue
        item = node["data"]
        if node["kind"] != "t1" or not re.fullmatch(ID, item["id"]):
            raise ValueError()
        cid = "t1_"+item["id"]
        nested = item.get("replies")
        if nested not in (None, ""):
            stack.extend((child, cid) for child in reversed(listing(nested)))
        text = clean(item["body"], 850)
        if text and text not in ("[removed]", "[deleted]"):
            comments.append(dict(id=cid, parent=parent, text=text,
                permalink=f"https://www.reddit.com/comments/{article}/_/{item['id']}/"))
    if body in ("[removed]", "[deleted]"):
        body = ""
    if not title or (not body and not comments and title in ("[removed]", "[deleted]")):
        raise Failure("no_readable_content")
    result = dict(status="authorized_api", network="Reddit app OAuth", title=title,
                  passages=[body] if body else [], comments_read=len(comments),
                  comments=comments[offset:offset+8], more_unloaded=more or bool(stack), links=[])
    if offset+8 < len(comments):
        result["next_comment"] = offset+8
    return result


def worker(article, offset):
    if not re.fullmatch(ID, article) or not 0 <= offset <= 350:
        return {"status": "invalid_thread"}
    try:
        creds = reddit_auth.load()
        headers = {"User-Agent": creds["user_agent"], "Accept-Encoding": "identity"}
        basic = urllib3.make_headers(basic_auth=creds["client_id"]+":"+creds["client_secret"])
    except Exception:
        return {"status": "credentials_unavailable"}
    try:
        with urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where()) as pool:
            token = request(pool, TOKEN, {**headers, **basic, "Content-Type": "application/x-www-form-urlencoded"},
                            32768, b"grant_type=client_credentials&scope=read")
            if token.get("error"):
                raise Failure("authorization_failed")
            value = token["access_token"]
            if token["token_type"].lower() != "bearer" or not re.fullmatch(r"[!-~]{1,4096}", value):
                raise ValueError()
            doc = request(pool, API+article+"?limit=120&raw_json=1",
                          {**headers, "Authorization": "Bearer "+value}, 2_000_000)
            return parse(doc, article, offset)
    except Failure as error:
        return {"status": str(error)}
    except (urllib3.exceptions.TimeoutError, TimeoutError):
        return {"status": "timeout"}
    except (urllib3.exceptions.HTTPError, OSError):
        return {"status": "connection_error"}
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return {"status": "malformed_response"}


def fallback(url, offset, deadline):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc.lower() not in HOSTS:
        return None
    match = re.fullmatch(r"/(?:r/[A-Za-z0-9_]+/)?comments/("+ID+r")(?:/[A-Za-z0-9_%.-]+)?/?", parts.path)
    if not match or ".." in parts.path:
        return {"status": "full_thread_url_needed", "action": "Use the full Reddit thread URL containing /comments/ and the post ID."}
    if not reddit_auth.STORE.is_file():
        return None
    remaining = min(15, deadline-time.monotonic())
    if remaining <= 0:
        return {"status": "timeout"}
    try:
        proc = subprocess.run([sys.executable, "-I", "-B", str(HERE/"reddit_api.py"), match[1], str(offset)],
                              timeout=remaining, check=True, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"status": "api_worker_failed"}


if __name__ == "__main__":
    print(json.dumps(worker(sys.argv[1], int(sys.argv[2]))))
