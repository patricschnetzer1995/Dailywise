"""Hört eine Aufnahme ab und vergleicht sie Wort für Wort mit der richtigen Aussprache.

So erkennt tools/stimme.py verschluckte oder fremd ausgesprochene Wörter. Zwei Ohren hören zu: eines schreibt Laute auf (feine
Fehler), eines schreibt den Text auf wie ein Mensch, der zuhört (was hier falsch ankommt, ist wirklich falsch). Braucht espeakng-loader,
phonemizer-fork und faster-whisper und lädt beim ersten Mal rund 800 MB Modelle.
"""
import json, re
from difflib import SequenceMatcher
import numpy as np

MODELL = "onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX"
# Grobe Lautklassen, damit feine Unterschiede nicht als Fehler gelten. Grossbuchstabe = langer Vokal.
KLASSEN = [("tʃ", "C"), ("dʒ", "J"), ("ts", "Z"), ("pf", "F"), ("iː", "I"), ("ɪ", "i"), ("uː", "U"), ("ʊ", "u"), ("yː", "Y"), ("ʏ", "y"), ("oː", "O"), ("ɔ", "o"), ("øː", "ö"), ("œ", "ö"), ("ɛː", "e"), ("eː", "E"), ("ɛ", "e"), ("ə", "e"), ("ɐ", "a"), ("ɜ", "a"), ("ɑː", "A"), ("aː", "A"), ("ɑ", "a"), ("ʌ", "a"), ("ʁ", "r"), ("ɾ", "r"), ("ɹ", "r"), ("ʀ", "r"), ("ɡ", "g"), ("ç", "X"), ("x", "X"), ("ʃ", "S"), ("ŋ", "N"), ("ʒ", "J"), ("w", "v"), ("β", "v"), ("ː", ""), ("ʔ", ""), ("ʲ", ""), (" ", "")]
VOKALE = "aAeEiIoOuUyYö"
NAH = [{"d", "t"}, {"b", "p"}, {"g", "k"}, {"z", "s"}, {"v", "f"}, {"s", "S"}, {"m", "n"}, {"n", "N"}, {"g", "X"}, {"r", "a"}, {"k", "X"}]


def _klassen(s):
    s = re.sub("[\u0300-\u036fˈˌ-]", "", s)
    for a, b in KLASSEN: s = s.replace(a, b)
    return s


def _tausch(a, b):
    if a == b: return 0
    if a.lower() == b.lower(): return .35
    if a in VOKALE and b in VOKALE: return .6
    return .3 if {a, b} in NAH else 1


_fehlt = lambda c: .4 if c in "rahe" else .9


class Gehoer:
    def __init__(self):
        import espeakng_loader, onnxruntime
        from huggingface_hub import hf_hub_download
        from phonemizer.backend import EspeakBackend
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path()); EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        self.soll = EspeakBackend("de", with_stress=False, language_switch="remove-flags")
        self.netz = onnxruntime.InferenceSession(hf_hub_download(MODELL, "onnx/model_quantized.onnx"), providers=["CPUExecutionProvider"])
        from faster_whisper import WhisperModel
        self.schreiber = WhisperModel("Systran/faster-whisper-small", device="cpu", compute_type="int8")
        self.laute = {v: k for k, v in json.load(open(hf_hub_download(MODELL, "vocab.json"))).items()}

    def hoere(self, w, sr):
        """Tonspur zu Lautschrift."""
        c, n = np.concatenate([[0], np.cumsum(w, dtype=np.float64)]), int(len(w) * 16000 / sr)
        x = np.diff(np.interp(np.linspace(0, len(w), n + 1), np.arange(len(c)), c))
        x = ((x - x.mean()) / (x.std() + 1e-7)).astype(np.float32)
        aus, vor = [], -1
        for i in self.netz.run(None, {self.netz.get_inputs()[0].name: x[None]})[0][0].argmax(-1):
            if i != vor and (l := self.laute[int(i)]) not in ("<pad>", "<s>", "</s>", "<unk>", "|"): aus.append(l)
            vor = i
        return "".join(aus)

    def pruefe(self, text, w, sr, laute={}):
        """Je Wort: (Wort, Fehlermass). Ab etwa 1 ist etwas deutlich falsch. laute: Lautschrift für Namen und Fremdwörter."""
        worte = re.findall(r"[^\W\d_]+", text)
        R = [(c, i) for i, x in enumerate(laute.get(w0, p) for w0, p in zip(worte, self.soll.phonemize([x.replace("Cä", "Zä") for x in worte], strip=True))) for c in _klassen(x)]
        H = _klassen(self.hoere(w, sr)); a, b = len(R), len(H)
        if not a: return []
        D = np.zeros((a + 1, b + 1))
        for i in range(a): D[i + 1, 0] = D[i, 0] + _fehlt(R[i][0])
        for j in range(b): D[0, j + 1] = D[0, j] + _fehlt(H[j])
        for i in range(a):
            for j in range(b):
                D[i + 1, j + 1] = min(D[i, j] + _tausch(R[i][0], H[j]), D[i, j + 1] + _fehlt(R[i][0]), D[i + 1, j] + _fehlt(H[j]))
        mass, i, j = [0.] * len(worte), a, b
        while i or j:
            k = R[max(i - 1, 0)][1]
            if i and j and abs(D[i, j] - D[i - 1, j - 1] - _tausch(R[i - 1][0], H[j - 1])) < 1e-9: mass[k] += _tausch(R[i - 1][0], H[j - 1]); i -= 1; j -= 1
            elif i and abs(D[i, j] - D[i - 1, j] - _fehlt(R[i - 1][0])) < 1e-9: mass[k] += _fehlt(R[i - 1][0]); i -= 1
            else: mass[k] += _fehlt(H[j - 1]); j -= 1
        return list(zip(worte, mass))

    def lautschrift(self, worte, laute={}):
        return [_klassen(laute.get(w, p)) for w, p in zip(worte, self.soll.phonemize([w.replace("Cä", "Zä") for w in worte], strip=True))]

    def mitschrift(self, text, w, sr, ausschreiben=lambda t: t, laute={}):
        """Schreibt mit, was ankommt. Gibt die falsch verstandenen Wörter zurück und zu jedem Satz (Satzzeichen, Beginn, Ende in Sekunden)."""
        n = int(len(w) * 16000 / sr)
        x = np.interp(np.linspace(0, len(w) - 1, n), np.arange(len(w)), w).astype(np.float32)
        gehoert, zeit = [], []
        for s in self.schreiber.transcribe(x, language="de", beam_size=3, word_timestamps=True, condition_on_previous_text=False)[0]:
            W = []  # "90" und "%" oder "42" und ",195" kommen getrennt, gehören aber zusammen
            for u in s.words:
                if W and not u.word.startswith(" "): W[-1][0] += u.word; W[-1][2] = u.end
                else: W.append([u.word.strip(), u.start, u.end])
            for wort, von, bis in W:
                for y in re.findall(r"[^\W\d_]+", ausschreiben(wort)): gehoert.append(y); zeit.append((von, bis))
        soll = re.findall(r"[^\W\d_]+", text)
        if not gehoert: return soll, []
        A, B = self.lautschrift(soll, laute), self.lautschrift(gehoert)
        # Laute beider Fassungen aneinanderlegen, unabhängig davon, wo das Mitgeschriebene Wörter trennt
        a, b = [(c, i) for i, l in enumerate(A) for c in l.lower()], [(c, i) for i, l in enumerate(B) for c in l.lower()]
        treffer, partner = [0] * len(A), {}
        for m in SequenceMatcher(None, [c for c, _ in a], [c for c, _ in b], autojunk=False).get_matching_blocks():
            for k in range(m.size): treffer[a[m.a + k][1]] += 1; partner[a[m.a + k][1]] = b[m.b + k][1]
        falsch = [w for w, l, t in zip(soll, A, treffer) if l and t < .6 * len(l)]
        saetze, i, start = [], 0, 0
        for s in re.split(r"(?<=[.!?:])\s+(?=[A-ZÄÖÜ])", text):
            i += len(re.findall(r"[^\W\d_]+", s))
            if i - 1 in partner: ende = zeit[partner[i - 1]][1]; saetze.append((s[-1], start, ende)); start = ende
        return falsch, saetze
