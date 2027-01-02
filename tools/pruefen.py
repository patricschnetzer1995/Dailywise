#!/usr/bin/env python3
"""Prüft articles.json samt Bildern und Aufnahmen. Muss vor jedem Push ohne Fehler durchlaufen."""
import json, re, sys
from datetime import date
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
THEMEN = set(re.findall(r'"(\w+)"', re.search(r"THEMEN = \[(.*?)\]", (R / "tools/thema.py").read_text()).group(1)))
REIHEN, FRAGEN = (json.loads((R / x).read_text()) for x in ("reihen.json", "fragen.json"))
F, H, A = [], [], json.loads((R / "articles.json").read_text())
for feld in ("id", "date"):
    w = [a[feld] for a in A if feld == "id" or "wunsch" not in a]  # Artikel zu eigenen Fragen kommen zum Tagesartikel dazu
    if len(set(w)) != len(w): F.append(f"{feld} doppelt")
for a in A:
    f = lambda t: F.append(f"{a.get('id')}: {t}")
    entwurf = "wunsch" in a and a.get("entwurf")  # erster Stand eines Sofort-Artikels: Bilder, Vertiefung und Begriffe folgen
    if entwurf: H.append(f"{a['id']}: noch ein Entwurf"); a = {"deep": {"body": [{"p": "x " * 200}], "sources": [{"u": "https://"}]}, "words": [], "rel": [], "kurz": {"p": "x " * 60, "audio": 1}, **a}
    if fehlt := [k for k in ("id", "date", "topic", "title", "short", "images", "body", "tell", "merk", "more", "sources", "talk", "quiz", "deep", "words", "rel", "kurz") if not a.get(k) and not (entwurf and k in ("words", "rel", "kurz"))]:
        f(f"Felder fehlen: {fehlt}"); continue
    if not re.fullmatch(r"[a-z0-9-]+", a["id"]) or a["id"] in ("heute", "archiv", "themen", "mehr", "woche", "merk", "karte", "zeit", "wissen", "duell", "wunsch", "warum", "quiz", "merkzettel") or re.match(r"(t-|d-|q\d+$)", a["id"]): f("id ungültig")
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
    if not a["title"].startswith("Warum ") or not a["title"].endswith("?"): f("der Titel muss mit Warum beginnen und mit einem Fragezeichen enden")
    if not a["short"].startswith("Weil "): f("short muss mit Weil beginnen")
    if len(a["merk"]) != 3 or any(not 5 <= len(x.split()) <= 22 or x[-1] != "." or re.search(r"[ß„“”«»]|\[\d+\]", x) for x in a["merk"]): f("merk braucht genau 3 Sätze mit 5 bis 22 Wörtern, ohne Quellennummern")
    haupt = " ".join(b.get("p", "") for b in a["body"])
    for w in a["words"]:
        if not w.get("e") or not re.search(r"(?<!\w)" + re.escape(w["w"]) + r"(?!\w)", haupt): f(f"Begriff steht nicht genau so im Haupttext: {w['w']}")
    if not set(a["rel"]) <= {x["id"] for x in A} - {a["id"]}: f("rel zeigt auf einen Artikel, den es nicht gibt")
    d = " ".join(b.get("p", "") for b in a["deep"]["body"])
    if not 200 <= len(d.split()) <= 340: f(f"{len(d.split())} Wörter in der Vertiefung, erlaubt sind 200 bis 340")
    if re.search(r"[ß„“”«»]|\[\d+\]", json.dumps(a["deep"], ensure_ascii=False) + json.dumps(a["words"], ensure_ascii=False)): f("Vertiefung oder Begriffe: ß, falsche Anführungszeichen oder Quellennummer")
    if not a["deep"].get("sources") or any(not s["u"].startswith("https://") for s in a["deep"]["sources"]): f("Vertiefung ohne Quelle mit https")
    if len(a["images"]) < 3 and not entwurf: f("weniger als 3 Bilder")
    for i in a["images"]:
        if not re.fullmatch(r"art/[a-z0-9-]+\.webp", i["src"]) or not (R / i["src"]).is_file(): f(f"Bild fehlt: {i['src']}")
    fig = [b["fig"] for b in a["body"] if "fig" in b]
    if any(not 0 < x < len(a["images"]) for x in fig) or len(set(fig)) != len(fig): f("fig zeigt auf kein oder zweimal das gleiche Bild")
    if len(a["quiz"]) != 3: f("es braucht genau 3 Quizfragen")
    if any(len(set(q["a"])) != 3 or q["r"] not in (0, 1, 2) or not q["q"].endswith("?") for q in a["quiz"]): f("Quizfrage braucht ein Fragezeichen, 3 verschiedene Antworten und r von 0 bis 2")
    if len({q["r"] for q in a["quiz"]}) < 2: f("die richtige Quizantwort steht immer an der gleichen Stelle")
    if not 50 <= (n := len(a["kurz"]["p"].split())) <= 80: f(f"{n} Wörter in der Kurzfassung, erlaubt sind 50 bis 80")
    if re.search(r"[ß„“”«»]|\[\d+\]", a["kurz"]["p"]): f("Kurzfassung: ß, falsche Anführungszeichen oder Quellennummer")
    if not (t := a["kurz"].get("audio")): H.append(f"{a['id']}: Kurzfassung noch ohne Aufnahme")
    elif t != 1 and not (R / t["src"]).is_file(): f("Aufnahme der Kurzfassung fehlt")
    if t := a.get("reihe"):
        if not any(r["id"] == t["id"] and 1 <= t["n"] <= len(r["plan"]) for r in REIHEN): f("reihe steht nicht in reihen.json")
        if any(x is not a and x.get("reihe") == t for x in A): f("dieser Teil der Reihe ist doppelt")
        if any(r["id"] == t["id"] and t["n"] <= len(r["plan"]) and r["plan"][t["n"] - 1] != a["title"] for r in REIHEN): f("Titel und plan in reihen.json sind verschieden")
        if a["date"] > "2027-01-02" and any(x is not a and "reihe" in x and abs((date.fromisoformat(x["date"]) - date.fromisoformat(a["date"])).days) < 4 for x in A): f("zu nah am letzten Teil einer Reihe, dazwischen gehören mindestens drei andere Artikel")
    if t := a.get("audio"):
        soll = 2 + sum("p" in b or "h" in b for b in a["body"])
        if not (R / t["src"]).is_file(): f("Aufnahme fehlt")
        if len(t["t"]) != soll: f(f"Aufnahme hat {len(t['t'])} Abschnitte statt {soll}, bitte mit --neu neu aufnehmen")
    else: H.append(f"{a['id']}: noch ohne Aufnahme")
    if not (t := a["deep"].get("audio")): H.append(f"{a['id']}: Vertiefung noch ohne Aufnahme")
    elif not (R / t["src"]).is_file() or len(t["t"]) != len(a["deep"]["body"]): f("Aufnahme der Vertiefung fehlt oder passt nicht, bitte mit --neu --nur-tiefer neu aufnehmen")
for k, x in json.loads((R / "tage.json").read_text()).items():
    date.fromisoformat("2028-" + k)  # Schaltjahr, damit der 29. Februar geht
    if not isinstance(x["y"], int) or not x["u"].startswith("https://") or not 5 <= len(x["t"].split()) <= 30 or re.search("[ß„“”«»]", x["t"]): F.append(f"tage.json {k}: Jahr, Link oder Text stimmt nicht")
if len(set(FRAGEN)) != len(FRAGEN) or any(not x.startswith("Warum ") or not x.endswith("?") for x in FRAGEN): F.append("fragen.json: doppelte Frage oder kein Warum …?")
if (n := len(set(FRAGEN) - {a["title"] for a in A})) < 30: H.append(f"fragen.json: nur noch {n} offene Fragen, bitte auf 50 auffüllen")
if any(not r.get("title") or not r.get("faden") or not 3 <= len(r["plan"]) <= 5 for r in REIHEN): F.append("reihen.json: eine Reihe braucht title, faden und 3 bis 5 Teile")
if (n := sum(not any(a.get("reihe", {}).get("id") == r["id"] for a in A) for r in REIHEN)) < 5: H.append(f"reihen.json: nur noch {n} neue Reihen geplant, bitte auf 8 auffüllen")
PLAN = json.loads((R / "plan.json").read_text())
if any(x["topic"] not in THEMEN or not x["title"].startswith("Warum ") or not x["title"].endswith("?") for x in PLAN) or len({x["title"] for x in PLAN}) != len(PLAN): F.append("plan.json: Thema unbekannt, Frage doppelt oder kein Warum …?")
if x := {x["title"] for x in PLAN} & {a["title"] for a in A}: H.append(f"plan.json: schon geschrieben, bitte entfernen: {x}")
if len(PLAN) < 20: H.append(f"plan.json: nur noch {len(PLAN)} Fragen, bitte auf 40 auffüllen")
if len(THEMEN) != 20: F.append("tools/thema.py: es müssen 20 Themen sein")
print("\n".join(["Hinweis: " + x for x in H] + ["FEHLER: " + x for x in F]) or "Alles in Ordnung.")
sys.exit(bool(F))
