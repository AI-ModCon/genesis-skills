#!/usr/bin/env python3
"""Evaluated nuclear reaction cross sections, with measured EXFOR points, from NSRgpt's public data API.

Standard library only. Every call is a GET to the API address in references/openapi.json, one at a time, with this
skill's own User-Agent and the API key in the environment variable NSR_API_KEY (sent as Authorization: Bearer, never
printed). With no key set, the script stops before any request and says where to create one. A 5xx is retried after
1, 2 and 4 seconds, and a 429 after its retry-after when that is 5 seconds or less; otherwise a 401 or 429 is passed on
as the API's own message.

  python3 scripts/cross_sections.py available --nuclide U-235
  python3 scripts/cross_sections.py available --nuclide U-235 --release B-VIII.1
  python3 scripts/cross_sections.py curve --nuclide U-235 --mt 18 --emin 9e3 --emax 1.8e4
  python3 scripts/cross_sections.py measured --nuclide U-235 --reaction N,F --emin 9e3 --emax 1.8e4
  python3 scripts/cross_sections.py compare --nuclide Fe-56 --mt 102 --energy 1e5 --releases B-VIII.1,JEFF-3.3,JENDL-5

Output is JSON on stdout. Energies are in eV and cross sections in barns, as the API gives them. An error prints
{"error", "status", "api_call"} and exits with status 2.
"""
import argparse
import json
import os
import math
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
LAWS = {1: "histogram", 2: "lin-lin", 3: "linear in ln(E)", 4: "ln(xs) linear in E", 5: "log-log"}


class ApiError(Exception):
    def __init__(self, status, message, url, detail=None):
        super().__init__(message)
        self.status, self.message, self.url, self.detail = status, message, url, detail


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
            except ValueError:
                doc = None
            if isinstance(doc, dict) and (doc.get("error") or doc.get("message")):
                raise ApiError(e.code, doc.get("error") or doc.get("message"), url)
            if isinstance(doc, dict):  # /endf/xs answers a 404 in its own shape, the reason in each series' note
                notes = [x.get("note") for x in doc.get("series", []) if x.get("note")]
                raise ApiError(e.code, "; ".join(notes) or f"the API answered {e.code}", url, doc)
            raise ApiError(e.code, body[:300] or (f"refused at the edge ({e.code}); check the User-Agent" if e.code == 403 else str(e.reason)), url)
        except urllib.error.URLError as e:
            if attempt < tries - 1:
                time.sleep(2 ** attempt)
                continue
            raise ApiError(0, f"no answer from the API: {e.reason}", url)
    raise ApiError(0, "no answer from the API", url)


def seg(s):
    return urllib.parse.quote(str(s), safe="")


def material_page(release, mat, sub=None):
    sub = (sub or "neutrons").split("-")[0]
    return f"{SITE}/datasets/endf/{seg(release)}/{seg(mat)}" + ("" if sub == "neutrons" else f"?sub={seg(sub)}")


def decimate(xs, n):
    """At most n items, evenly spaced, keeping the first and the last (n <= 0 keeps all)."""
    if n <= 0 or len(xs) <= n:
        return xs
    if n == 1:
        return [xs[0]]
    step = (len(xs) - 1) / (n - 1)
    return [xs[round(i * step)] for i in range(n)]


def available(a):
    rows, url = get("/endf/materials", {"name": a.nuclide, "release": "all"})
    rows = [r for r in rows.get("rows", []) if not a.sub or r.get("sublibrary") == a.sub]
    evaluated, reconstructed = [], {}
    for r in rows:
        rel = r.get("release") or ""
        if r.get("kind") == "reconstructed":  # NNDC's POINT sets of ENDF/B-VIII.x, one release per temperature
            reconstructed.setdefault(rel.split("-point-")[0], []).append(r.get("temperature"))
            continue
        evaluated.append({"release": rel, "sublibrary": r.get("sublibrary"), "mat": r.get("mat"), "name": r.get("name"),
                          "lab": r.get("lab"), "evaluation_date": r.get("edate"), "authors": r.get("authors"),
                          "mf3_sections": r.get("n_mf3_sections"), "mf3_points": r.get("n_points"), "files": len(r.get("file_name") or []),
                          "page": material_page(rel, r.get("mat"), r.get("sublibrary"))})
    order = {"0K": 0, "293.6K": 1, "600K": 2, "900K": 3, "1200K": 4, "1500K": 5, "1800K": 6}
    out = {"nuclide": a.nuclide, "sublibrary": a.sub, "api_calls": [url], "releases": len(evaluated),
           "materials": evaluated,
           "reconstructed_series": {k: sorted(v, key=lambda t: order.get(t, 99)) for k, v in reconstructed.items()},
           "reconstructed_series_are": "NNDC's reconstructed pointwise (POINT) data, resonances included, at these temperatures; curve "
                                       "serves them by default for that release, and JANIS's 293.6 K curves for most other releases"}
    if a.release:
        row = next((r for r in rows if r.get("release") == a.release), None)
        if not row:
            out["reactions"] = []
            out["note"] = f"{a.release} holds no {a.nuclide} in the {a.sub} sublibrary"
            return out
        time.sleep(0.2)
        mat, url2 = get(f"/endf/material/{seg(a.release)}/{seg(row['mat'])}", {"sub": a.sub})
        time.sleep(0.2)
        names, url3 = get("/endf/mt")
        name_of = {r.get("mt"): r.get("name") for r in names.get("rows", [])}
        out["api_calls"] += [url2, url3]
        out["material"] = {k: mat.get("material", {}).get(k) for k in ("za", "zsymam", "awr", "alab", "edate", "auth", "ref")}
        out["reactions"] = [{"mt": s["mt"], "reaction": s.get("reaction"), "name": name_of.get(s["mt"])}
                            for s in mat.get("sections", []) if s.get("mf") == 3]
        out["page"] = material_page(a.release, row["mat"], a.sub)
    return out


def series_summary(s, max_points):
    if not s.get("held"):
        return {"release": s.get("release"), "held": False, "note": s.get("note")}
    if s.get("energy_ev") is None:
        return {"release": s.get("release"), "held": True, "found": False, "note": s.get("note")}
    pts = list(zip(s["energy_ev"], s["xs_barn"]))
    shown = decimate(pts, max_points)
    keep = ("release", "release_served", "reconstruction", "temp_served", "mat", "n_points", "n_served", "thinned", "n_window",
            "window", "omitted", "resonance_ranges", "e_min", "e_max", "interp_nbt", "interp_law", "note")
    out = {k: s[k] for k in keep if k in s}
    out["points"] = [[e, x] for e, x in shown]
    out["points_shown"] = f"{len(shown)} of {len(pts)} served" + (" (evenly spaced; --max-points 0 prints all)" if len(shown) < len(pts) else "")
    if s.get("mat") is not None:
        out["page"] = material_page(s["release"], s["mat"], s.get("sublibrary"))
    return out


def curve(a):
    body, url = get("/endf/xs", {"name": a.nuclide, "mt": a.mt, "release": a.release, "compare": a.compare, "temp": a.temp,
                                 "sub": a.sub, "emin": a.emin, "emax": a.emax, "point": "0" if a.mf3 else None})
    return {"name": body.get("name"), "mt": body.get("mt"), "reaction": body.get("reaction"), "mt_name": body.get("mt_name"),
            "temp": body.get("temp"), "units": body.get("units"), "api_calls": [url],
            "series": [series_summary(s, a.max_points) for s in body.get("series", [])]}


def measured(a):
    body, url = get("/exfor/points", {"target": a.nuclide, "reaction": a.reaction, "quantity": a.quantity,
                                      "emin": a.emin, "emax": a.emax, "limit": a.limit})
    pts = body.get("points", [])
    shown = decimate(pts, a.max_points)
    return {"target": a.nuclide, "reaction": a.reaction, "quantity": a.quantity, "api_calls": [url],
            "source": body.get("source"), "total_points": body.get("total"), "truncated": body.get("truncated"),
            "datasets": [{**d, "page": f"{SITE}/datasets/exfor/{seg(d.get('entry'))}"} for d in body.get("datasets", [])],
            "points_shown": f"{len(shown)} of {len(pts)}" + (" (evenly spaced; --max-points 0 prints all)" if len(shown) < len(pts) else ""),
            "points": [[p.get("dataset_id"), p.get("e_ev"), p.get("de_ev"), p.get("xs_b"), p.get("dxs_b")] for p in shown],
            "points_columns": ["dataset_id", "e_ev", "de_ev", "value, in the unit that dataset's `units` names (B is barns)",
                               "uncertainty, in the same unit"]}


def law_at(nbt, law, i):
    """The interpolation law (ENDF INT) for the interval from point i to i+1 (0-based), from the series' NBT and INT."""
    for n, l in zip(nbt or [], law or []):
        if i + 2 <= n:
            return l
    return (law or [2])[-1]


def interpolate(e, e1, x1, e2, x2, law):
    if e2 == e1 or law == 1:
        return x1, law
    if law in (3, 5) and (e1 <= 0 or e2 <= 0 or e <= 0):
        law = 2
    if law in (4, 5) and (x1 <= 0 or x2 <= 0):
        law = 2
    if law == 2:
        return x1 + (x2 - x1) * (e - e1) / (e2 - e1), law
    if law == 3:
        return x1 + (x2 - x1) * math.log(e / e1) / math.log(e2 / e1), law
    if law == 4:
        return math.exp(math.log(x1) + (math.log(x2) - math.log(x1)) * (e - e1) / (e2 - e1)), law
    return math.exp(math.log(x1) + (math.log(x2) - math.log(x1)) * math.log(e / e1) / math.log(e2 / e1)), law


def compare(a):
    rels = [r.strip() for r in a.releases.split(",") if r.strip()]
    body, url = get("/endf/xs", {"name": a.nuclide, "mt": a.mt, "release": rels[0], "compare": ",".join(rels[1:]) or None,
                                 "temp": a.temp, "sub": a.sub, "emin": a.energy, "emax": a.energy})
    out = {"name": body.get("name"), "mt": body.get("mt"), "reaction": body.get("reaction"), "energy_ev": a.energy,
           "temp": body.get("temp"), "units": body.get("units"), "api_calls": [url], "values": []}
    for s in body.get("series", []):
        row = {"release": s.get("release"), "release_served": s.get("release_served")}
        es, xs = s.get("energy_ev"), s.get("xs_barn")
        if not s.get("held") or es is None:
            row["note"] = s.get("note")
            out["values"].append(row)
            continue
        row.update({k: s[k] for k in ("reconstruction", "temp_served", "thinned", "omitted", "resonance_ranges", "note") if k in s})
        if s.get("mat") is not None:
            row["page"] = material_page(s["release"], s["mat"], s.get("sublibrary"))
        exact = [x for e, x in zip(es, xs) if e == a.energy]
        bracket = next((i for i in range(len(es) - 1) if es[i] <= a.energy <= es[i + 1]), None)
        top = (s.get("omitted") or {}).get("emax_ev")
        if exact:
            row.update(value_barn=exact[0], method="a point of the served series at this energy")
        elif top is not None and a.energy <= top:
            row.update(value_barn=None, method="none: the energy lies inside the resonance ranges and this release holds no "
                                                "reconstructed curve there, only the File 3 background (see note)")
        elif not es:
            row.update(value_barn=None, method="none: the API served no point of this series at this energy (see note)")
        elif bracket is None:
            row.update(value_barn=None, method=f"outside the served series ({es[0]:g} to {es[-1]:g} eV)")
        else:
            e1, x1, e2, x2 = es[bracket], xs[bracket], es[bracket + 1], xs[bracket + 1]
            v, used = interpolate(a.energy, e1, x1, e2, x2, law_at(s.get("interp_nbt"), s.get("interp_law"), bracket))
            row.update(value_barn=v, method=f"interpolated ({LAWS.get(used, used)}, ENDF law {used}) between the two served points",
                       bracket=[[e1, x1], [e2, x2]])
        out["values"].append(row)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Evaluated cross sections and EXFOR points from NSRgpt's data API.")
    sub = p.add_subparsers(dest="op", required=True)

    s = sub.add_parser("available", help="the releases that hold a nuclide; with --release, its File 3 reactions there")
    s.add_argument("--nuclide", required=True, help="U-235, 235U or u235")
    s.add_argument("--release", help="e.g. B-VIII.1; lists that material's reactions (MF3 MT numbers)")
    s.add_argument("--sub", default="neutrons", help="sublibrary (default neutrons; protons, photo, ...)")
    s.set_defaults(fn=available)

    s = sub.add_parser("curve", help="an evaluated cross section, optionally in an energy window and at a temperature")
    s.add_argument("--nuclide", required=True)
    s.add_argument("--mt", required=True, type=int, help="ENDF reaction number: 1 total, 2 elastic, 18 fission, 102 capture")
    s.add_argument("--release", default="B-VIII.1")
    s.add_argument("--compare", help="more releases, comma-separated (JEFF-3.3,JENDL-5)")
    s.add_argument("--temp", help="0K (default), 293.6K, 600K, 900K, 1200K, 1500K or 1800K (reconstructed ENDF/B-VIII series)")
    s.add_argument("--sub", default="neutrons")
    s.add_argument("--emin", type=float, help="lower energy, eV")
    s.add_argument("--emax", type=float, help="upper energy, eV")
    s.add_argument("--mf3", action="store_true", help="File 3 as evaluated instead of the reconstructed series")
    s.add_argument("--max-points", type=int, default=200, help="points printed per series (0 = all)")
    s.set_defaults(fn=curve)

    s = sub.add_parser("measured", help="measured EXFOR data points for a target and reaction")
    s.add_argument("--nuclide", required=True, help="the target, U-235")
    s.add_argument("--reaction", required=True, help="EXFOR reaction code: N,F (fission), N,G (capture), N,EL, N,TOT")
    s.add_argument("--quantity", default="SIG", help="EXFOR quantity (default SIG, the cross section)")
    s.add_argument("--emin", type=float, help="lower incident energy, eV")
    s.add_argument("--emax", type=float, help="upper incident energy, eV")
    s.add_argument("--limit", type=int, default=2000, help="points the API returns (at most 50,000)")
    s.add_argument("--max-points", type=int, default=200, help="points printed (0 = all)")
    s.set_defaults(fn=measured)

    s = sub.add_parser("compare", help="each release's cross section at one energy")
    s.add_argument("--nuclide", required=True)
    s.add_argument("--mt", required=True, type=int)
    s.add_argument("--energy", required=True, type=float, help="incident energy, eV")
    s.add_argument("--releases", default="B-VIII.1,JEFF-3.3,JENDL-5", help="comma-separated, the first is the reference")
    s.add_argument("--temp")
    s.add_argument("--sub", default="neutrons")
    s.set_defaults(fn=compare)

    a = p.parse_args(argv)
    if not os.environ.get(KEY_VAR, "").strip():
        print(NO_KEY, file=sys.stderr)
        return 2
    try:
        out = a.fn(a)
    except ApiError as e:
        err = {"error": e.message, "status": e.status, "api_call": e.url}
        if e.detail is not None:
            err["detail"] = e.detail
        print(json.dumps(err, indent=1, ensure_ascii=False))
        return 2
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
