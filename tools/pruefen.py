#!/usr/bin/env python3
"""Prüft articles.json samt Bildern und Aufnahmen. Muss vor jedem Push ohne Fehler durchlaufen."""
import json, re, sys
from datetime import date
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
THEMEN = set(re.findall(r'"(\w+)"', re.search(r"THEMEN = \[(.*?)\]", (R / "tools/thema.py").read_text()).group(1)))
F, H, A = [], [], json.loads((R / "articles.json").read_text())
for feld in ("id", "date"):
    w = [a[feld] for a in A]
    if len(set(w)) != len(w): F.append(f"{feld} doppelt")
for a in A:
    f = lambda t: F.append(f"{a.get('id')}: {t}")
    if fehlt := [k for k in ("id", "date", "topic", "title", "short", "images", "body", "tell", "more", "sources", "talk", "quiz") if not a.get(k)]:
        f(f"Felder fehlen: {fehlt}"); continue
    if not re.fullmatch(r"[a-z0-9-]+", a["id"]) or a["id"] in ("heute", "archiv", "themen", "mehr", "woche") or re.match(r"(t-|q\d+$)", a["id"]): f("id ungültig")
    date.fromisoformat(a["date"])
    if a["topic"] not in THEMEN: f("Thema unbekannt")
    text = " ".join([a["title"], a["short"], a["tell"]] + [b.get("p", b.get("h", "")) for b in a["body"]] + [i["alt"] + i["cap"] for i in a["images"]] + [a["talk"]] + [x for q in a["quiz"] for x in (q["q"], q["e"], *q["a"])])
    n = len(re.sub(r"\[\d+\]", "", " ".join(b.get("p", "") for b in a["body"])).split())
    unten = 200 if a["id"] in ("bienen", "februar", "maerket") else 265  # die ersten Artikel sind kürzer
    if not unten <= n <= 460: f(f"{n} Wörter im Haupttext, erlaubt sind {unten} bis 460")
    if re.search("[ß„“”«»]", text): f("ß oder falsche Anführungszeichen")
    q = {int(x) for x in re.findall(r"\[(\d+)\]", text)}
    if q != set(range(1, len(a["sources"]) + 1)): f(f"Quellennummern {sorted(q)} passen nicht zu {len(a['sources'])} Quellen")
    if len(a["sources"]) < 3: f("weniger als 3 Quellen")
    for s in a["sources"] + [a["more"]]:
        if not s["u"].startswith("https://"): f(f"Link ohne https: {s['u']}")
    if len(a["images"]) < 3: f("weniger als 3 Bilder")
    for i in a["images"]:
        if not re.fullmatch(r"art/[a-z0-9-]+\.webp", i["src"]) or not (R / i["src"]).is_file(): f(f"Bild fehlt: {i['src']}")
    fig = [b["fig"] for b in a["body"] if "fig" in b]
    if any(not 0 < x < len(a["images"]) for x in fig) or len(set(fig)) != len(fig): f("fig zeigt auf kein oder zweimal das gleiche Bild")
    if len(a["quiz"]) != 3: f("es braucht genau 3 Quizfragen")
    if any(len(set(q["a"])) != 3 or q["r"] not in (0, 1, 2) or not q["q"].endswith("?") for q in a["quiz"]): f("Quizfrage braucht ein Fragezeichen, 3 verschiedene Antworten und r von 0 bis 2")
    if len({q["r"] for q in a["quiz"]}) < 2: f("die richtige Quizantwort steht immer an der gleichen Stelle")
    if t := a.get("audio"):
        soll = 3 + sum("p" in b or "h" in b for b in a["body"])
        if not (R / t["src"]).is_file(): f("Aufnahme fehlt")
        if len(t["t"]) != soll: f(f"Aufnahme hat {len(t['t'])} Abschnitte statt {soll}, bitte mit --neu neu aufnehmen")
    else: H.append(f"{a['id']}: noch ohne Aufnahme")
print("\n".join(["Hinweis: " + x for x in H] + ["FEHLER: " + x for x in F]) or "Alles in Ordnung.")
sys.exit(bool(F))
