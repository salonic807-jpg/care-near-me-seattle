"""Command-line version of the Seattle-area birth control & abortion care finder.

Usage:
    python finder.py 98105
    python finder.py "Kent" --need ab --weeks 12
    python finder.py 98003 --need ec --limit 5

--need: all | bc (birth control) | ec (emergency contraception) | ab (abortion)
"""
import argparse
import json
import math
from pathlib import Path

DATA = Path(__file__).parent / "data"


def miles(a, b):
    r = math.radians
    dla, dlo = r(b[0] - a[0]), r(b[1] - a[1])
    h = math.sin(dla / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(dlo / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def locate(query, places):
    q = query.strip().lower().removesuffix(", wa").removesuffix(" wa").strip()
    if q in places["zips"]:
        return places["zips"][q]
    if q in places["names"]:
        return places["names"][q]
    for name, pt in places["names"].items():
        if name.startswith(q):
            return pt
    return None


def fmt_weeks(v):
    if isinstance(v, (int, float)):
        w, d = int(v), round((v % 1) * 7)
        return f"up to {w}w{f' {d}d' if d else ''}"
    return "up to viability" if v == "viability" else "call for limit"


def fits(p, need, weeks):
    """Return (matches, explanation)."""
    if need in ("bc", "ec"):
        return bool(p[need]), ""
    if need == "all":
        return True, ""
    if p["pill"] is None and p["inclinic"] is None:
        return False, ""
    if weeks is None:
        return True, ""
    options = []
    if isinstance(p["pill"], (int, float)) and weeks <= p["pill"]:
        options.append("abortion pill")
    if isinstance(p["inclinic"], (int, float)) and weeks <= p["inclinic"]:
        options.append("in-clinic abortion")
    if p["inclinic"] == "viability" and weeks <= 24:
        options.append("in-clinic abortion")
    if options:
        return True, f"at {weeks} weeks: {' or '.join(options)}"
    if "call" in (p["pill"], p["inclinic"]) or p["inclinic"] == "viability":
        return True, f"at {weeks} weeks: call to check"
    return False, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("where", help="ZIP code or place name, e.g. 98122 or Renton")
    ap.add_argument("--need", choices=["all", "bc", "ec", "ab"], default="all")
    ap.add_argument("--weeks", type=int, help="weeks since the first day of last period")
    ap.add_argument("--limit", type=int, default=8)
    args = ap.parse_args()

    providers = json.loads((DATA / "providers.json").read_text(encoding="utf-8"))
    places = json.loads((DATA / "places.json").read_text(encoding="utf-8"))
    me = locate(args.where, places)
    if not me:
        raise SystemExit(f"Couldn't find '{args.where}'. Try a ZIP like 98122 or a city like Kent.")

    rows = []
    for p in providers:
        ok, why = fits(p, args.need, args.weeks)
        if ok:
            rows.append((miles(me, (p["lat"], p["lon"])), p, why))
    rows.sort(key=lambda r: r[0])

    if not rows:
        print("No matches. Call the National Abortion Hotline: 1-800-772-9100")
    for i, (d, p, why) in enumerate(rows[: args.limit], 1):
        services = [s for s, on in (("birth control", p["bc"]), ("morning-after pill", p["ec"])) if on]
        if p["pill"] is not None:
            services.append(f"abortion pill {fmt_weeks(p['pill'])}")
        if p["inclinic"] is not None:
            services.append(f"in-clinic abortion {fmt_weeks(p['inclinic'])}")
        print(f"{i}. {p['name']}  —  {d:.1f} mi")
        print(f"   {p['address']}  |  {p['phone']}")
        print(f"   {', '.join(services)}" + (f"  [{why}]" if why else ""))
    print("\nAlways call ahead: hours and week limits change. Morning-after pill is sold OTC at WA pharmacies, any age.")


if __name__ == "__main__":
    main()
