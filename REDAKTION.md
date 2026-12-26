# Dailywise: Regeln für den täglichen Artikel

Der Lauf findet am Abend statt und schreibt den Artikel für den nächsten Tag. Die App hält ihn bis zur eingestellten Uhrzeit zurück.

Ablauf: Datum bestimmen (Europe/Zurich), `articles.json` lesen, Artikel mit dem Datum von morgen schreiben (`date` und Thema richten sich nach morgen), prüfen, vorne in die Liste einfügen, direkt auf `main` pushen. Fehlt auch der Artikel für heute, diesen zusätzlich schreiben. Gibt es für morgen schon einen, nichts tun.

## Thema
Zwei Wochen im Wechsel (gerade / ungerade Kalenderwoche):
- Montag: `geschichte` / `schweiz`
- Dienstag: `natur` / `koerper`
- Mittwoch: `wirtschaft` / `psychologie`
- Donnerstag: `technik` / `weltall`
- Freitag: `kunst` / `essen`
- Samstag: `geografie`
- Sonntag: `sprache`

Überraschende, konkrete Frage. Keine Standardbeispiele, kein Sport, keine Tagespolitik, nichts, was schon in `articles.json` steht.

## Text
- Deutsch in Schweizer Schreibweise (ss statt ß), gerade Anführungszeichen, nicht gendern, keine Namen des Lesers.
- 300 bis 450 Wörter, höchstens 3 Minuten. Kurze Absätze, 3 bis 4 Zwischentitel, ganze Sätze (der Text wird auch vorgelesen). Keine Emojis, keine Aufzählungen.
- Nur Aussagen, die in einer geöffneten Quelle stehen. Widersprechen sich Quellen, die Unsicherheit nennen oder die Aussage weglassen.
- Jede Tatsache bekommt eine Quellennummer, z. B. `[1]`. Mindestens 3 Quellen, darunter möglichst eine Fachquelle (Studie, Museum, Behörde).
- `more`: genau ein Link zum Vertiefen, möglichst auf Deutsch.

## Bilder
- 2 bis 4 Bilder, die das Thema wirklich zeigen (Ort, Gegenstand, Karte). Das beste zuerst, mindestens 1000 Pixel breit.
- Nur freie Lizenzen (gemeinfrei, CC0, CC BY, CC BY-SA) von Wikimedia Commons oder aus offenen Studien. Lizenz und Urheber auf der Dateiseite nachlesen, nie raten.
- `src` ist die direkte Bildadresse in 1280 Pixel Breite von der Dateiseite, `url` die Dateiseite. Jedes Bild vor dem Veröffentlichen ansehen.
- Keine KI-Bilder als Fotos. Eigene Karten oder Grafiken als SVG in `img/`, als eigene Darstellung bezeichnet.

## Format
Ein Eintrag in `articles.json`:

    {"id":"kurzname","date":"JJJJ-MM-TT","topic":"geografie","title":"Frage?","short":"Antwort in einem Satz.",
     "images":[{"src":"","w":1280,"h":853,"alt":"","cap":"","by":"","lic":"CC BY 4.0","url":""}],
     "body":[{"p":"Text.[1]"},{"h":"Zwischentitel"},{"fig":1}],
     "tell":"Satz zum Weitererzählen.",
     "more":{"t":"","s":"","u":""},
     "sources":[{"t":"Titel","s":"Herausgeber","u":""}]}

`fig` zeigt auf die Position in `images` (0 ist das Titelbild). `id` nur Kleinbuchstaben, Ziffern und Bindestriche, nicht `heute`, `archiv`, `themen`, `mehr`. Optional `pos` pro Bild für den Ausschnitt, z. B. "50% 24%".

Vor dem Push: JSON prüfen, alle Quellennummern vorhanden, alle Links aus der Recherche. Bestehende Artikel nie löschen.
