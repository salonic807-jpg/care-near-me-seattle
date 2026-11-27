"""Build index.html from template.html + data/*.json.

Edit data/providers.json to add or update clinics, then run:
    python build.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).parent
REQUIRED = {"id", "name", "address", "lat", "lon", "phone", "url", "bc", "ec", "pill", "inclinic"}


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def validate(providers):
    ids = set()
    for p in providers:
        missing = REQUIRED - p.keys()
        if missing:
            raise ValueError(f"{p.get('name', '?')} is missing {sorted(missing)}")
        if p["id"] in ids:
            raise ValueError(f"duplicate id {p['id']}")
        ids.add(p["id"])
        if not (46.8 < p["lat"] < 48.3 and -122.8 < p["lon"] < -121.8):
            raise ValueError(f"{p['name']} coordinates look outside greater Seattle")
        for k in ("pill", "inclinic"):
            v = p[k]
            if not (v is None or isinstance(v, (int, float)) or v in ("call", "viability")):
                raise ValueError(f"{p['name']}: {k} must be weeks, null, 'call' or 'viability'")


def main():
    providers, places = load("providers.json"), load("places.json")
    validate(providers)
    html = (ROOT / "template.html").read_text(encoding="utf-8")
    # json.dumps output is safe inside <script> once '</' is escaped
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*__PROVIDERS__*/[]", dump(providers)).replace("/*__PLACES__*/{}", dump(places))
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print(f"Built index.html with {len(providers)} providers")


if __name__ == "__main__":
    main()
