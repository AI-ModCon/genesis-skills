#!/usr/bin/env python3
"""Nuclear structure and decay (ENSDF adopted levels and gammas, ENDF decay data, ICRP 107 decay chains) from NSRgpt's
public data API.

Standard library only. Every call is a GET to the API address in references/openapi.json, one at a time, with this
skill's own User-Agent and the API key in the environment variable NSR_API_KEY (sent as Authorization: Bearer, never
printed). With no key set, the script stops before any request and says where to create one. A 5xx is retried after
1, 2 and 4 seconds, and a 429 after its retry-after when that is 5 seconds or less; otherwise a 401 or 429 is passed on
as the API's own message.

  python3 scripts/structure_decay.py summary --nuclide Co-60
  python3 scripts/structure_decay.py summary --nuclide Co-60 --endf-release B-VIII.1 --icrp
  python3 scripts/structure_decay.py levels --nuclide Co-60
  python3 scripts/structure_decay.py gammas --nuclide Co-60
  python3 scripts/structure_decay.py chain --nuclide U-238
  python3 scripts/structure_decay.py datasets --nuclide Co-60

Output is JSON on stdout. ENSDF energies are in keV and half-lives in seconds and as ENSDF writes them; ENDF decay
energies are in eV; ICRP 107 half-lives carry their own unit. An error prints {"error", "status", "api_call"} and
exits with status 2.
"""
import argparse
import json
import os
import re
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


def seg(s):
    return urllib.parse.quote(str(s), safe="")


def nucid(name):
    """Co-60, 60Co, co60 -> 60CO, the form ENSDF's dataset ids use (None when it is not a nuclide name)."""
    t = re.sub(r"[\s_]", "", name or "")
    m = re.fullmatch(r"(\d{1,3})-?([A-Za-z]{1,3})", t) or re.fullmatch(r"([A-Za-z]{1,3})-?(\d{1,3})", t)
    if not m:
        return None
    a, sym = (m.group(1), m.group(2)) if m.group(1).isdigit() else (m.group(2), m.group(1))
    return f"{int(a)}{sym.upper()}"


def ensdf_page(name):
    n = nucid(name)
    return f"{SITE}/datasets/ensdf?nucid={seg(n)}" if n else None


def cap(rows, n):
    return rows if n <= 0 else rows[:n]


def summary(a):
    body, url = get(f"/nuclide/{seg(a.nuclide)}", {"levels": 0})
    n = body.get("nuclide", {})
    out = {"nuclide": n.get("name"), "source": body.get("source"), "api_calls": [url], "page": ensdf_page(n.get("name") or a.nuclide),
           "z": n.get("z"), "n": n.get("n"), "a": n.get("a"),
           "half_life_s": n.get("half_life_s"), "half_life_as_written": n.get("half_life_text"),
           "decay_modes": n.get("decay_modes"), "ground_state_jpi": n.get("jpi_ground"),
           "q_values_kev": {k: n.get(k) for k in ("q_minus_kev", "sn_kev", "sp_kev", "qa_kev")},
           "counts": body.get("counts"),
           "decays_as_parent": [{k: d.get(k) for k in ("daughter", "mode", "parent_level_kev", "parent_jpi", "half_life_text",
                                                        "q_kev", "q_unc_kev", "branching_pct", "branching_unc_pct", "dsid")}
                                for d in body.get("decays", {}).get("as_parent", [])],
           "decays_as_daughter": [{k: d.get(k) for k in ("parent", "mode", "dsid")} for d in body.get("decays", {}).get("as_daughter", [])],
           "endf_decay_releases": body.get("decay_releases"), "endf_fission_yield_releases": body.get("fy_releases"),
           "in_icrp_107": body.get("icrp")}
    if a.endf_release:
        time.sleep(0.2)
        d, url2 = get("/endf/decay", {"name": a.nuclide, "release": a.endf_release})
        out["api_calls"].append(url2)
        lines = d.get("lines", [])
        ranked = sorted(lines, key=lambda x: -(x.get("intensity_per_decay") or 0))
        out["endf_decay"] = {
            "release": d.get("release"), "sublibrary": d.get("sublibrary"), "mat": d.get("mat"), "units": d.get("units"),
            "page": f"{SITE}/datasets/endf/{seg(d.get('release'))}/{seg(d.get('mat'))}?sub={seg(d.get('sublibrary') or 'decay')}",
            "half_life_s": (d.get("decay") or {}).get("half_life_s"), "half_life_unc_s": (d.get("decay") or {}).get("half_life_unc"),
            "stable": (d.get("decay") or {}).get("stable"),
            "modes": [{"mode": m.get("mode"), "rtyp": m.get("rtyp"),
                       "q_ev": m.get("q_ev"), "q_unc_ev": m.get("q_unc"), "branching": m.get("br"), "branching_unc": m.get("br_unc")}
                      for m in d.get("modes", [])],
            "lines": len(lines), "lines_truncated": d.get("lines_truncated"),
            "strongest_lines": [{"radiation": x.get("radiation"), "energy_ev": x.get("er_ev"), "energy_unc_ev": x.get("er_unc"),
                                 "ri": x.get("ri"), "fd": x.get("fd"), "intensity_per_decay": x.get("intensity_per_decay")}
                                for x in ranked[:a.lines]],
            "intensity_per_decay_is": "ri times fd (the spectrum's normalization), the absolute intensity as ENDF-6 defines it"}
    if a.icrp:
        time.sleep(0.2)
        i, url3 = get(f"/icrp/nuclide/{seg(a.nuclide)}")
        out["api_calls"].append(url3)
        r = i.get("nuclide", {})
        out["icrp_107"] = {"source": i.get("source"), "half_life": r.get("half_life"), "half_life_unit": r.get("half_life_unit"),
                           "half_life_s": r.get("half_life_s"), "decay_modes": r.get("decay_modes"), "daughters": i.get("daughters")}
    return out


def levels(a):
    body, url = get(f"/nuclide/{seg(a.nuclide)}/levels", {"page": a.page})
    rows = body.get("levels", [])
    return {"nuclide": body.get("nuclide"), "source": body.get("source"), "api_calls": [url], "page": ensdf_page(body.get("nuclide") or a.nuclide),
            "total": body.get("total"), "api_page": body.get("page"), "pages": body.get("pages"),
            "shown": f"{len(cap(rows, a.max))} of {len(rows)} on this page",
            "levels": [{k: r.get(k) for k in ("level_seq", "energy_kev", "energy_unc", "energy_text", "jpi", "half_life_s",
                                               "half_life_text", "decay_modes_text", "flag")} for r in cap(rows, a.max)]}


def gammas(a):
    body, url = get(f"/nuclide/{seg(a.nuclide)}/gammas", {"page": a.page})
    rows = body.get("gammas", [])
    return {"nuclide": body.get("nuclide"), "source": body.get("source"), "api_calls": [url], "page": ensdf_page(body.get("nuclide") or a.nuclide),
            "total": body.get("total"), "api_page": body.get("page"), "pages": body.get("pages"),
            "shown": f"{len(cap(rows, a.max))} of {len(rows)} on this page",
            "gammas": [{k: r.get(k) for k in ("e_gamma_kev", "e_gamma_unc", "ri", "ri_unc", "mult", "mr", "cc", "ti",
                                               "level_energy_kev", "final_level_energy_kev")} for r in cap(rows, a.max)]}


def chain(a):
    body, url = get(f"/icrp/chain/{seg(a.nuclide)}")
    members = [{**m, "is": "spontaneous fission (an end of the chain, not a nuclide)"} if m.get("nuclide") == "SF" else m
               for m in body.get("members", [])]
    return {"head": body.get("head"), "source": "ICRP Publication 107 (2008), 2022 corrigenda", "api_calls": [url],
            "note": body.get("note"), "members": members, "links": body.get("links")}


def datasets(a):
    n = nucid(a.nuclide)
    if not n:
        raise ApiError(400, f"{a.nuclide} is not a nuclide name; try Co-60 or 60Co", "")
    body, url = get(f"/dataset/{seg(a.source)}", {"nucid": n})
    return {"nucid": n, "source": f"{a.source.upper()} as of {body.get('release')}", "api_calls": [url], "total": body.get("total"),
            "page": f"{SITE}/datasets/{seg(a.source)}?nucid={seg(n)}",
            "datasets": [{"id": r.get("id"), "type": r.get("type"), "date_yyyymm": r.get("date"), "publication": r.get("publication"),
                          "levels": r.get("levels"), "gammas": r.get("gammas"),
                          "page": f"{SITE}/datasets/{seg(a.source)}/{seg(r.get('id'))}"} for r in body.get("rows", [])]}


def main(argv=None):
    p = argparse.ArgumentParser(description="ENSDF structure, ENDF decay data and ICRP 107 chains from NSRgpt's data API.")
    sub = p.add_subparsers(dest="op", required=True)

    s = sub.add_parser("summary", help="half-life, decay modes, ground-state J-pi, Q-values and decays (ENSDF)")
    s.add_argument("--nuclide", required=True, help="Co-60, 60Co, co60; Tc-99m for an isomer with --icrp")
    s.add_argument("--endf-release", help="add the evaluated decay data of this release (B-VIII.1)")
    s.add_argument("--icrp", action="store_true", help="add ICRP 107's half-life, modes and daughters")
    s.add_argument("--lines", type=int, default=10, help="strongest ENDF decay lines printed")
    s.set_defaults(fn=summary)

    for name, fn, what in (("levels", levels, "adopted levels (ENSDF), 500 a page"), ("gammas", gammas, "adopted gammas (ENSDF), 500 a page")):
        s = sub.add_parser(name, help=what)
        s.add_argument("--nuclide", required=True)
        s.add_argument("--page", type=int, default=1)
        s.add_argument("--max", type=int, default=100, help="rows printed from the page (0 = all)")
        s.set_defaults(fn=fn)

    s = sub.add_parser("chain", help="the decay chain from a parent to its stable ends (ICRP 107)")
    s.add_argument("--nuclide", required=True)
    s.set_defaults(fn=chain)

    s = sub.add_parser("datasets", help="the ENSDF (or XUNDL) datasets of a nuclide, to cite")
    s.add_argument("--nuclide", required=True)
    s.add_argument("--source", default="ensdf", choices=["ensdf", "xundl"])
    s.set_defaults(fn=datasets)

    a = p.parse_args(argv)
    if not os.environ.get(KEY_VAR, "").strip():
        print(NO_KEY, file=sys.stderr)
        return 2
    try:
        out = a.fn(a)
    except ApiError as e:
        print(json.dumps({"error": e.message, "status": e.status, "api_call": e.url}, indent=1))
        return 2
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
