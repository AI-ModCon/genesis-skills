#!/usr/bin/env python3
"""Nuclear science papers from the Nuclear Science References (NSR) database, through NSRgpt's public data API.

Standard library only. Every call is a GET to the API address in references/openapi.json, one at a time, with this
skill's own User-Agent and the API key in the environment variable NSR_API_KEY (sent as Authorization: Bearer, never
printed). With no key set, the script stops before any request and says where to create one. A 5xx is retried after
1, 2 and 4 seconds, and a 429 after its retry-after when that is 5 seconds or less; otherwise a 401 or 429 is passed on
as the API's own message.

  python3 scripts/nsr_literature.py find --nuclide U-235 --reaction n,f --year-from 2020
  python3 scripts/nsr_literature.py find --author Sonzogni
  python3 scripts/nsr_literature.py search --query "delayed neutron spectra U-235"
  python3 scripts/nsr_literature.py record --key 2011JA06

find matches exactly (a nuclide the paper reports, a reaction, an author, years), newest first; search ranks papers by
the words of a topic. Output is JSON on stdout; each paper carries its NSR key number and a link to its NSRgpt page. An
error prints {"error", "status", "api_call"} and exits with status 2.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://nsr.nysgpt.com/api/v1"  # servers[0] of references/openapi.json
KEY_VAR = "NSR_API_KEY"  # the API key, from the environment only
NO_KEY = (f"{KEY_VAR} is not set: NSRgpt's API needs a key. Create one at https://nsr.nysgpt.com/account "
          f"(free, with an account), then set {KEY_VAR} to it.")
SITE = "https://nsr.nysgpt.com"  # NSRgpt's pages, for the links an answer gives
USER_AGENT = "nuclear-data-skills/0.1 (+https://nsr.nysgpt.com)"
RETRY = (429, 500, 502, 503, 504)
SOURCE = "Nuclear Science References (NSR), National Nuclear Data Center, database of 2026-10-15"


class ApiError(Exception):
    def __init__(self, status, message, url):
        super().__init__(message)
        self.status, self.message, self.url = status, message, url


def get(path, params=None, tries=4):
    """One GET to the API, with the key; returns (body, url). Retries a 5xx with 1, 2, 4 s waits, and a 429 after its
    retry-after when that is 5 s or less (the per-second limit); a longer wait (the daily limit) is passed on."""
    query = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v not in (None, "")})
    url = API + path + ("?" + query if query else "")
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                                   "Authorization": "Bearer " + os.environ.get(KEY_VAR, "").strip()})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8")), url
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code in RETRY and attempt < tries - 1:
                wait = 2 ** attempt
                if e.code == 429 and (e.headers.get("Retry-After") or "").strip().isdigit():
                    wait = int(e.headers["Retry-After"].strip())
                if wait <= 5:
                    time.sleep(wait)
                    continue
            try:
                doc = json.loads(body)
                message = doc.get("error") or doc.get("message") or body[:300]
            except ValueError:
                message = body[:300] or (f"refused at the edge ({e.code}); check the User-Agent" if e.code == 403 else str(e.reason))
            raise ApiError(e.code, message, url)
        except urllib.error.URLError as e:
            if attempt < tries - 1:
                time.sleep(2 ** attempt)
                continue
            raise ApiError(0, f"no answer from the API: {e.reason}", url)
    raise ApiError(0, "no answer from the API", url)


def page_of(key):
    return f"{SITE}/datasets/nsr/{urllib.parse.quote(str(key), safe='')}"


def find(a):
    body, url = get("/nsr", {"nuclide": a.nuclide, "reaction": a.reaction, "author": a.author, "year": a.year,
                             "year_from": a.year_from, "year_to": a.year_to, "page": a.page, "limit": a.limit})
    return {"source": SOURCE, "api_calls": [url], "match": "exact, newest first", "total": body.get("total"),
            "page": body.get("page"), "limit": body.get("limit"),
            "papers": [{**r, "page": page_of(r.get("key_number"))} for r in body.get("results", [])]}


def search(a):
    body, url = get("/search", {"q": a.query, "type": "nsr", "limit": a.limit})
    return {"source": SOURCE, "api_calls": [url], "match": "ranked by words (BM25), best first", "query": body.get("q"),
            "total": body.get("total"),
            "papers": [{"key_number": h.get("id"), "title": h.get("title"), "score": h.get("score"), "page": page_of(h.get("id"))}
                       for h in body.get("hits", []) if h.get("type") == "nsr"]}


def record(a):
    body, url = get(f"/nsr/{urllib.parse.quote(a.key.strip(), safe='')}")
    keep = ("key_number", "year", "reference", "authors", "title", "doi", "keywords", "nuclides", "reactions", "exfor_keys",
            "reference_type", "entry_date")
    return {"source": SOURCE, "api_calls": [url], "page": page_of(body.get("key_number")), **{k: body.get(k) for k in keep}}


def main(argv=None):
    p = argparse.ArgumentParser(description="NSR papers from NSRgpt's data API.")
    sub = p.add_subparsers(dest="op", required=True)

    s = sub.add_parser("find", help="papers by exact nuclide, reaction or author, optionally by year (at least one of the three)")
    s.add_argument("--nuclide", help="a nuclide (U-235, 235U, u235) or an element symbol for a natural target (Zn)")
    s.add_argument("--reaction", help="as NSR writes it: (N,F) fission, (N,G) capture, (P,X); case and spaces do not matter")
    s.add_argument("--author", help="a surname (Sonzogni), or the whole author as NSR writes it (A.A.Sonzogni)")
    s.add_argument("--year", type=int)
    s.add_argument("--year-from", type=int)
    s.add_argument("--year-to", type=int)
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--limit", type=int, default=25, help="papers a page, at most 100")
    s.set_defaults(fn=find)

    s = sub.add_parser("search", help="papers ranked by the words of a topic")
    s.add_argument("--query", required=True)
    s.add_argument("--limit", type=int, default=10, help="at most 200")
    s.set_defaults(fn=search)

    s = sub.add_parser("record", help="one paper by its NSR key number")
    s.add_argument("--key", required=True, help="the key number, as 2011JA06")
    s.set_defaults(fn=record)

    a = p.parse_args(argv)
    if not os.environ.get(KEY_VAR, "").strip():
        print(NO_KEY, file=sys.stderr)
        return 2
    if a.op == "find" and not (a.nuclide or a.reaction or a.author):
        p.error("find needs --nuclide, --reaction or --author")
    try:
        out = a.fn(a)
    except ApiError as e:
        print(json.dumps({"error": e.message, "status": e.status, "api_call": e.url}, indent=1))
        return 2
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
