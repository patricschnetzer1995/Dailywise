# Dailywise: Regeln für den täglichen Artikel

Der Lauf findet am Abend statt und schreibt den Artikel für den nächsten Tag. Die App hält ihn bis zur eingestellten Uhrzeit zurück.

## Ablauf
1. Datum bestimmen (Europe/Zurich), `articles.json` lesen. Gibt es für morgen schon einen Artikel, nur Schritt 6 ausführen, falls eine Aufnahme fehlt. Fehlt auch der Artikel für heute, diesen zusätzlich schreiben.
2. Thema auslosen: `python3 tools/thema.py`. Das Ergebnis gilt, nicht nochmals losen.
3. Recherchieren und Artikel schreiben.
4. Drei Bilder zeichnen: Quellen in `art/quelle/`, dann `node tools/bilder.mjs id-1 id-2 id-3`. Meldet Node, dass playwright fehlt: `NODE_PATH=$(npm root -g)` voranstellen.
5. Jedes fertige Bild `art/id-1.webp` usw. ansehen (am einfachsten nach PNG umwandeln: `ffmpeg -i art/id-1.webp /tmp/1.png`) und mit bestehenden Bildern vergleichen. Verbessern, bis es daneben bestehen kann.
6. Aufnahme machen: `python3 -m venv /tmp/stimme && /tmp/stimme/bin/pip -q install supertonic==1.3.1 num2words`, dann `/tmp/stimme/bin/python tools/stimme.py`. Dauert ein paar Minuten und vertont alle Artikel ohne Aufnahme. Klappt es nicht, den Artikel ohne Aufnahme veröffentlichen und das am Schluss melden; der nächste Lauf holt sie nach.
7. `python3 tools/pruefen.py` muss ohne Fehler durchlaufen. Dann direkt auf `main` pushen: `articles.json`, die neuen Dateien in `art/`, `art/quelle/` und `audio/`.

Bestehende Artikel nie löschen.

## Thema
Das Thema ist zufällig, damit man nie weiss, was kommt. Kein Wochenplan.

- `geschichte`, `schweiz`, `natur` (Tiere und Pflanzen), `koerper` (Körper und Medizin), `psychologie`, `technik` (Technik und Erfindungen), `weltall`, `kunst` (Kunst und Architektur), `essen` (Essen und Trinken), `sprache` (Sprache und Bräuche)
- `geografie`: Welt und Länder, auch wie es anderswo zu- und hergeht
- `persoenlichkeiten`: ein Mensch und das eine, was man über ihn wissen sollte
- `wirtschaft`: Wirtschaft und Finanzen, zum Beispiel wie Zinsen, Marken oder Preise funktionieren
- `alltag`: Dinge, die man jeden Tag sieht oder braucht und nie hinterfragt hat

Massstab: Wissen, das im Gespräch interessant macht. Eine überraschende, konkrete Frage. Keine Standardbeispiele, kein Sport, keine Tagespolitik, nichts, was schon in `articles.json` steht. Nicht jeder Titel muss mit "Warum" beginnen.

## Text
- Deutsch in Schweizer Schreibweise (ss statt ß), gerade Anführungszeichen, nicht gendern, keine Namen des Lesers.
- 300 bis 450 Wörter, höchstens 3 Minuten. Kurze Absätze, 3 bis 4 Zwischentitel, ganze Sätze (der Text wird auch gesprochen). Keine Emojis, keine Aufzählungen.
- Nur Aussagen, die in einer geöffneten Quelle stehen. Widersprechen sich Quellen, die Unsicherheit nennen oder die Aussage weglassen.
- Jede Tatsache bekommt eine Quellennummer, z. B. `[1]`. Mindestens 3 Quellen, darunter möglichst eine Fachquelle (Studie, Museum, Behörde).
- `more`: genau ein Link zum Vertiefen, möglichst auf Deutsch.

## Bilder
Keine Fotos und keine Bilder aus dem Internet. Jeder Artikel bekommt drei eigene Zeichnungen im gleichen sanften Stil wie die Themenbilder. Vor dem Zeichnen zwei, drei Quellen in `art/quelle/` lesen und die fertigen Bilder dazu ansehen, zum Beispiel `ananas-1`, `bienen-trauer-1` und `thema-natur`.

- Bild 1 zeigt den Gegenstand des Artikels gross und auf einen Blick. Bild 2 und 3 zeigen je einen anderen Moment aus dem Text, nicht nochmals dasselbe.
- Grundgerüst: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 800" data-thema="natur">…</svg>`. Hintergrund, Licht und Schatten setzt `tools/bilder.mjs`, also keinen Hintergrund zeichnen.
- Flache, runde, einfache Formen ohne Umrisslinien. Ein Hauptmotiv, wenig Beiwerk, viel Luft. Das Motiv liegt zwischen x 150 und 850 sowie y 80 und 720, weil Listen und Kacheln quadratisch zuschneiden.
- Zusammengehörige Teile in eine Gruppe mit `filter="url(#gross)"`, Kleinteile mit `filter="url(#klein)"`. Das gibt ihnen Volumen und Schatten. Verschieben und Drehen immer in einer inneren Gruppe, nicht auf der Gruppe mit dem Filter. Steht etwas am Boden: eine Ellipse in `#5f4837` mit `opacity=".22"` und `filter="url(#weich)"` darunter.
- Nur Farben aus `FARBEN` in `tools/bilder.mjs`. Kein Text im Bild. Menschen ohne Gesichtszüge, echte Personen nur über Kleidung, Haltung und Gegenstände andeuten.
- `cap` erklärt, was man sieht, in einem Satz. Nichts zeigen, was dem Text widerspricht.

## Aufnahme
`aussprache` ist freiwillig und hilft der Sprecherin bei Namen, Fremdwörtern und römischen Zahlen: links genau wie im Text, rechts so, wie man es deutsch schreiben würde, z. B. `{"Karl II.":"Karl der Zweite"}`. Zahlen, Jahre und übliche Abkürzungen gehen von selbst. Ändert sich der Text eines Artikels: `tools/stimme.py --neu id`.

## Format
Ein Eintrag vorne in `articles.json`:

    {"id":"kurzname","date":"JJJJ-MM-TT","topic":"geografie","title":"Frage?","short":"Antwort in einem Satz.",
     "images":[{"src":"art/kurzname-1.webp","alt":"Beschreibung","cap":"Bildlegende."}],
     "body":[{"p":"Text.[1]"},{"h":"Zwischentitel"},{"fig":1}],
     "tell":"Satz zum Weitererzählen.",
     "more":{"t":"","s":"","u":""},
     "sources":[{"t":"Titel","s":"Herausgeber","u":""}],
     "aussprache":{}}

`fig` zeigt auf die Position in `images`; 0 ist das Titelbild und kommt im Text nicht vor. `audio` trägt `tools/stimme.py` selbst ein. `id` nur Kleinbuchstaben, Ziffern und Bindestriche, nicht `heute`, `archiv`, `themen`, `mehr` und nicht mit `t-` am Anfang.
