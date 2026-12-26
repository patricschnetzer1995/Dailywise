# Dailywise: Regeln für den täglichen Artikel

Der Lauf findet am Abend statt und schreibt den Artikel für den nächsten Tag. Die App hält ihn bis zur eingestellten Uhrzeit zurück.

## Ablauf
1. Datum bestimmen (Europe/Zurich), `articles.json` lesen. Gibt es für morgen schon einen Artikel, nur Schritt 6 ausführen, falls eine Aufnahme fehlt. Fehlt auch der Artikel für heute, diesen zusätzlich schreiben.
2. Thema auslosen: `python3 tools/thema.py`. Das Ergebnis gilt, nicht nochmals losen.
3. Recherchieren und Artikel schreiben.
4. Drei Bilder zeichnen: Quellen in `art/quelle/`, dann `node tools/bilder.mjs id-1 id-2 id-3`. Meldet Node, dass playwright fehlt: `NODE_PATH=$(npm root -g)` voranstellen.
5. Jedes fertige Bild `art/id-1.webp` usw. ansehen (am einfachsten nach PNG umwandeln: `ffmpeg -i art/id-1.webp /tmp/1.png`) und mit bestehenden Bildern vergleichen. Verbessern, bis es daneben bestehen kann.
6. Aufnahme machen: `python3 -m venv /tmp/stimme && /tmp/stimme/bin/pip -q install supertonic==1.3.1 num2words espeakng-loader phonemizer-fork`, dann `/tmp/stimme/bin/python tools/stimme.py`. Dauert rund fünf Minuten pro Artikel (im Hintergrund laufen lassen) und vertont alle Artikel ohne Aufnahme. Klappt es nicht, den Artikel ohne Aufnahme veröffentlichen und das am Schluss melden; der nächste Lauf holt sie nach.
7. `python3 tools/pruefen.py` muss ohne Fehler durchlaufen. Dann direkt auf `main` pushen: `articles.json`, die neuen Dateien in `art/`, `art/quelle/` und `audio/`.

Bestehende Artikel nie löschen, ausser es wird ausdrücklich verlangt.

## Thema
Das Thema ist zufällig, damit man nie weiss, was kommt. Kein Wochenplan.

- `geschichte`, `schweiz`, `natur` (Tiere und Pflanzen), `koerper` (Körper und Medizin), `psychologie`, `technik` (Technik und Erfindungen), `weltall`, `kunst` (Kunst und Architektur), `essen` (Essen und Trinken), `sprache` (Sprache und Bräuche)
- `geografie`: Welt und Länder, auch wie es anderswo zu- und hergeht
- `persoenlichkeiten`: ein Mensch und das eine, was man über ihn wissen sollte
- `wirtschaft`: Wirtschaft und Finanzen, zum Beispiel wie Zinsen, Marken oder Preise funktionieren
- `alltag`: Dinge, die man jeden Tag sieht oder braucht und nie hinterfragt hat

`thema.py` lost nur das Themengebiet aus. Die Frage dazu wählt der Lauf selbst, und zwar sorgfältig. Zuerst fünf Fragen notieren, dann die beste nehmen.

Es gibt zwei Sorten, die sich abwechseln sollen:
1. **Sollte man eigentlich wissen:** Alle kennen den Begriff oder die Sache, aber kaum jemand kann sie erklären. Beispiele: Warum hat der Februar 28 Tage? Warum ist die Schweiz neutral? Was passiert, wenn es keine Bienen mehr gibt? Nicht zu simpel: Die Antwort muss mehr enthalten, als die meisten aus der Schule kennen.
2. **Fun Fact:** eine wahre Geschichte, die man sofort weitererzählen will. Beispiel: Warum macht eine Staatsgrenze einen Haken um einen Leuchtturm? Nicht zu beliebig: Sie muss sich mit etwas Bekanntem verbinden (Länder, Grenzen, Geld, Essen, berühmte Menschen, Alltag) und etwas über die Welt erklären.

Eine Frage taugt, wenn alle vier Punkte stimmen:
- Man versteht sie sofort, ohne Vorwissen und ohne Erklärung.
- Man will die Antwort wissen und denkt danach "das wusste ich nicht" oder "das hätte ich wissen müssen".
- Man kann beim Znacht darüber reden oder diskutieren.
- Sie hat mit dem eigenen Leben oder mit etwas zu tun, das alle kennen.

Nicht geeignet sind Kuriositäten ohne Bezug und Fragen, die sich niemand stellt. Beispiele, die nicht gut ankamen: Warum malen Forscher Kühen Zebrastreifen auf? Warum meldete man den Bienen den Tod des Imkers? Warum mietete man im 18. Jahrhundert eine Ananas?

Kein Sport, nichts, was schon in `articles.json` steht. Tagespolitik nur als kurzer Bezug, sachlich und ohne Partei zu ergreifen. Nicht jeder Titel muss mit "Warum" beginnen.

## Text
- Deutsch in Schweizer Schreibweise (ss statt ß), gerade Anführungszeichen, nicht gendern, keine Namen des Lesers.
- 300 bis 450 Wörter, höchstens 3 Minuten. Kurze Absätze, 3 bis 4 Zwischentitel, ganze Sätze (der Text wird auch gesprochen). Keine Emojis, keine Aufzählungen.
- Nur Aussagen, die in einer geöffneten Quelle stehen. Widersprechen sich Quellen, die Unsicherheit nennen oder die Aussage weglassen.
- Jede Tatsache bekommt eine Quellennummer, z. B. `[1]`. Mindestens 3 Quellen, darunter möglichst eine Fachquelle (Studie, Museum, Behörde).
- Zahlen, die sich ändern (Teuerung, Einwohner, Rekorde, Abstimmungen), auf den neusten Stand prüfen und das Datum nennen.
- `more`: genau ein Link zum Vertiefen, möglichst auf Deutsch.

## Quiz und Gespräch
- `quiz`: genau drei Fragen mit je drei Antworten. `r` ist die Position der richtigen Antwort (0, 1 oder 2) und wechselt ab. `e` erklärt in einem Satz, warum.
- Alles muss im Artikel stehen. Nach dem fragen, was man behalten soll (Grund, Zusammenhang, eine wichtige Zahl), nicht nach Nebensachen. Keine Fangfragen. Die falschen Antworten sind plausibel, aber eindeutig falsch, und etwa gleich lang wie die richtige.
- Jede Frage muss ohne den Artikel verständlich sein, weil sie Tage später einzeln wieder auftaucht.
- `talk`: eine offene Frage, über die man beim Znacht diskutieren kann. Kein Ja oder Nein ohne Begründung, keine Wissensfrage.

## Bilder
Keine Fotos und keine Bilder aus dem Internet. Jeder Artikel bekommt drei eigene Zeichnungen im gleichen sanften Stil wie die Themenbilder. Vor dem Zeichnen zwei, drei Quellen in `art/quelle/` lesen und die fertigen Bilder dazu ansehen, zum Beispiel `bienen-1`, `bienen-2`, `neutralitaet-1`, `maerket-4` und `thema-kunst`.

- Bild 1 zeigt den Gegenstand des Artikels gross und auf einen Blick. Bild 2 und 3 zeigen je einen anderen Moment aus dem Text, nicht nochmals dasselbe.
- Grundgerüst: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 800" data-thema="natur">…</svg>`. Hintergrund, Licht und Schatten setzt `tools/bilder.mjs`, also keinen Hintergrund zeichnen.
- **So, wie es wirklich aussieht.** Der Stil ist sanft, der Inhalt stimmt: richtige Proportionen, richtige Anzahl Beine, Blätter oder Säulen, typische Farben und die Einzelheiten, an denen man die Sache erkennt. Vor dem Zeichnen nachlesen, wie sie aussieht. Bekannte Bauten und Orte müssen erkennbar sein. Lieber ein einfacheres Motiv genau als ein schwieriges falsch. Grössenvergleiche massstäblich zeichnen, sonst in der Bildlegende sagen, dass sie es nicht sind.
- **Karten und Globen nie von Hand zeichnen,** immer mit `tools/karte.mjs` aus echten Geodaten (Aufruf im Kopf der Datei). Namen auf Deutsch mit `--name` oder `--punkt`. Gibt es für einen sehr kleinen Ort keine Daten, eine gemeinfreie Karte als Vorlage nehmen oder keine Karte zeigen.
- Flache, runde Formen ohne Umrisslinien. Ein Hauptmotiv, wenig Beiwerk, viel Luft. Das Motiv liegt zwischen x 150 und 850 sowie y 80 und 720, weil Listen und Kacheln quadratisch zuschneiden.
- Zusammengehörige Teile in eine Gruppe mit `filter="url(#gross)"`, Kleinteile mit `filter="url(#klein)"`. Das gibt ihnen Volumen und Schatten. Verschieben und Drehen immer in einer inneren Gruppe, nicht auf der Gruppe mit dem Filter. Steht etwas am Boden: eine Ellipse in `#5f4837` mit `opacity=".22"` und `filter="url(#weich)"` darunter.
- Nur Farben aus `FARBEN` in `tools/bilder.mjs`. Text im Bild nur für Namen auf Karten, Zahlen und kurze Beschriftungen, mindestens 28 gross (`class="serif"` für die Buchschrift), innerhalb von x 150 bis 850. Menschen ohne Gesichtszüge, echte Personen nur über Kleidung, Haltung und Gegenstände andeuten.
- Man kann jedes Bild antippen und vergrössern. Einzelheiten dürfen also fein sein, müssen aber stimmen.
- `cap` erklärt, was man sieht, in einem Satz. Nichts zeigen, was dem Text widerspricht.

## Aufnahme
`aussprache` ist freiwillig und hilft der Sprecherin bei Namen, Fremdwörtern und römischen Zahlen: links genau wie im Text, rechts so, wie man es deutsch schreiben würde, z. B. `{"Karl II.":"Karl der Zweite"}`. Zahlen, Jahre und übliche Abkürzungen gehen von selbst. Die Aufnahme wird Satz für Satz automatisch abgehört und bei Fehlern wiederholt. Am Schluss stehen die Wörter, die auffällig blieben. Kurze Wörter und "Februar" darf man übergehen. Bei Namen, Fremdwörtern und langen zusammengesetzten Wörtern eine andere Schreibweise in `aussprache` versuchen und den Artikel nochmals aufnehmen. Spricht die Stimme ein gewöhnliches Wort immer falsch aus, gehört es in `LAUTSCHRIFT` in `tools/stimme.py`. Ändert sich der Text eines Artikels: `tools/stimme.py --neu id`.

## Format
Ein Eintrag vorne in `articles.json`:

    {"id":"kurzname","date":"JJJJ-MM-TT","topic":"geografie","title":"Frage?","short":"Antwort in einem Satz.",
     "images":[{"src":"art/kurzname-1.webp","alt":"Beschreibung","cap":"Bildlegende."}],
     "body":[{"p":"Text.[1]"},{"h":"Zwischentitel"},{"fig":1}],
     "tell":"Satz zum Weitererzählen.",
     "more":{"t":"","s":"","u":""},
     "sources":[{"t":"Titel","s":"Herausgeber","u":""}],
     "aussprache":{},
     "talk":"Frage fürs Gespräch?",
     "quiz":[{"q":"Frage?","a":["Antwort A","Antwort B","Antwort C"],"r":0,"e":"Erklärung in einem Satz."}]}

`fig` zeigt auf die Position in `images`; 0 ist das Titelbild und kommt im Text nicht vor. `audio` trägt `tools/stimme.py` selbst ein. `id` nur Kleinbuchstaben, Ziffern und Bindestriche, nicht `heute`, `archiv`, `themen`, `mehr`, `woche` und nicht mit `t-` am Anfang.
