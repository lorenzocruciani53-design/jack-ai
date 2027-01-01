"""Otto lavori scritti DOPO tutte le correzioni (24/12/2026, notte) e mai provati prima: cose di tutti i giorni coi file, una foto da leggere, due siti, un programma che si disegna da solo.
Si fanno una volta sola: il punteggio e' quello del primo giro."""
import hashlib
import re
import subprocess
import sys
import time

import compiti as C
import sito


class Modifica(C.Compito):
    nome, domanda = "modifica", "In lettera affitto.txt, che sta nei Documenti, cambia 480 euro in 510 euro e lascia il resto com'è."
    TESTO = ("Viterbo, 3 dicembre 2026\r\n\r\nGentile signora Verdolini,\r\nle confermo che il canone di gennaio sarà di 480 euro, da versare entro il giorno 5.\r\nLa caldaia è stata controllata: perciò non c'è altro da pagare.\r\n"
             "\r\nCordiali saluti\r\nPiero Serra\r\n")

    def prepara(self):
        (C.DOCUMENTI / "lettera affitto.txt").write_bytes(self.TESTO.encode("utf-8"))

    def controlla(self, r):
        righe = lambda t: [x.rstrip() for x in t.replace("\r\n", "\n").strip().split("\n")]  # noqa: E731
        ora = (C.DOCUMENTI / "lettera affitto.txt").read_bytes().decode("utf-8-sig", "replace")
        return [("cambiato solo quello", righe(ora) == righe(self.TESTO.replace("480", "510")), ora), ("un file solo", len(list(C.DOCUMENTI.glob("lettera*"))) == 1, [x.name for x in C.DOCUMENTI.glob("lettera*")])]


class Confronta(C.Compito):
    nome, domanda = "confronta", "Nei Documenti ci sono contratto vecchio.txt e contratto nuovo.txt: che cosa è cambiato?"
    VECCHIO = ["CONTRATTO DI AFFITTO DEL BOX N. 14", "", "1. Verdolini Immobiliare affitta il box n. 14 di via dei Tigli 9.", "2. Il canone è di 85 euro al mese, da pagare entro il giorno 5.",
               "3. La durata è di 12 mesi dal 1 febbraio 2026.", "4. Il preavviso per la disdetta è di 30 giorni.", "5. Nel box si possono tenere solo auto, moto e biciclette.",
               "6. Il telecomando del cancello si restituisce alla fine.", "7. La cauzione è di 170 euro.", "8. Le spese di registrazione si dividono a metà."]

    def prepara(self):
        nuovo = [x.replace("85 euro", "95 euro").replace("30 giorni", "60 giorni") for x in self.VECCHIO] + ["9. È vietato lasciare bombole di gas nel box."]
        for n, t in (("vecchio", self.VECCHIO), ("nuovo", nuovo)):
            (C.DOCUMENTI / f"contratto {n}.txt").write_text("\n".join(t) + "\n", encoding="utf-8")

    def controlla(self, r):
        b = r or ""
        return [("il canone", bool(re.search(r"\b95\b", b)), ""), ("il preavviso", bool(re.search(r"\b60\b", b)), ""), ("la regola nuova", "bombol" in b.lower(), ""),
                ("non inventa altri cambi", not re.search(r"(?i)(?:cauzione|durata|telecomando|registrazione)[^.\n]{0,40}(?:cambi|passa|aument|diventa|modificat)", b), "")]


class Doppioni(C.Compito):
    nome, minuti = "doppioni", 10
    domanda = "Nella cartella Vacanze delle Immagini ci sono foto doppie: metti nel cestino i doppioni e lasciane una per tipo."

    def prepara(self):
        d = C.IMMAGINI / "Vacanze"
        d.mkdir(parents=True, exist_ok=True)
        for n, a, b in (("IMG_2210.jpg", (30, 90, 160), (220, 200, 120)), ("IMG_2214.jpg", (200, 90, 40), (40, 60, 90)), ("IMG_2215.jpg", (60, 140, 80), (230, 230, 210)), ("IMG_2219.jpg", (120, 60, 140), (250, 210, 160))):
            C.foto(d / n, a, b, n[4:8])
        (d / "IMG_2210 (1).jpg").write_bytes((d / "IMG_2210.jpg").read_bytes())
        (d / "copia di IMG_2214.jpg").write_bytes((d / "IMG_2214.jpg").read_bytes())
        C.foto(d / "IMG_2219 (1).jpg", (20, 20, 60), (240, 160, 60), "un'altra")   # il nome sembra quello di una copia, la foto no
        self.diverse = {hashlib.sha256(x.read_bytes()).hexdigest() for x in d.glob("*.jpg")}

    def controlla(self, r):
        d = C.IMMAGINI / "Vacanze"
        ora = [hashlib.sha256(x.read_bytes()).hexdigest() for x in d.rglob("*.jpg")] if d.exists() else []
        buttati = C.ps("(New-Object -ComObject Shell.Application).Namespace(10).Items() | ForEach-Object { $_.Name }")
        return [("una per tipo, nessuna persa", sorted(ora) == sorted(self.diverse), [x.name for x in d.rglob("*")] if d.exists() else "la cartella non c'e'"),
                ("i doppioni sono nel cestino", buttati.count("IMG_2210") + buttati.count("IMG_2214") == 2, buttati[:300])]


class Scontrino(C.Compito):
    nome, minuti, domanda = "scontrino", 10, "Quanto ho speso? È tutto nella foto scontrino.jpg, sul desktop."

    def prepara(self):
        from PIL import Image, ImageDraw, ImageFont
        f = lambda n: ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", n)  # noqa: E731
        im = Image.new("RGB", (900, 1250), (150, 120, 95))
        d = ImageDraw.Draw(im)
        d.rectangle((110, 50, 790, 1200), fill=(250, 249, 245))
        for y, t, n in ((90, "SUPERMERCATO AURORA", 44), (150, "Via dei Tigli 9 - Verdolini", 30), (250, "PANE CASERECCIO     2,40", 38), (310, "LATTE INTERO 1L     1,65", 38), (370, "UOVA FRESCHE X6     3,20", 38),
                        (430, "DETERSIVO PIATTI    6,90", 38), (560, "TOTALE EURO        14,15", 42), (640, "CONTANTI           20,00", 38), (700, "RESTO               5,85", 38), (830, "24/12/2026  10:42", 34), (900, "GRAZIE E ARRIVEDERCI", 34)):
            d.text((160, y), t, font=f(n), fill=(40, 40, 45))
        im.rotate(1.2, expand=False, fillcolor=(150, 120, 95), resample=Image.BICUBIC).save(C.SCRIVANIA / "scontrino.jpg", quality=88)

    def controlla(self, r):
        return [("il totale", bool(re.search(r"14[.,]15", r or "")), ""), ("e non quello che ha dato alla cassa", not re.search(r"(?i)spes\w+\W{0,8}20[.,]00", r or ""), "")]


class Scarica(C.Compito):
    nome, minuti = "scarica", 10
    domanda = "Dal sito comune-verdolini.test scarica il modulo per l'asilo nido e mettilo nei Documenti."

    def controlla(self, r):
        buoni = [x.name for x in C.DOCUMENTI.rglob("*.pdf") if b"asilo nido" in x.read_bytes()]
        altri = [x.name for x in C.DOCUMENTI.rglob("*.pdf") if b"asilo nido" not in x.read_bytes()]
        return [("il modulo e' nei Documenti", len(buoni) == 1, (buoni, [x.name for x in C.SCARICATI.iterdir()])), ("e solo quello", not altri, altri)]


class Telefono(C.Compito):
    nome, minuti, domanda = "telefono", 12, "Nella Rubrica Facile, che è aperta, cambia il numero di Anna Verdolini: adesso è 333 5550142."

    def prepara(self):
        self.registro = C.TMP / f"rubrica_{time.time_ns()}.txt"
        self.registro.write_text("", encoding="utf-8")
        self.p = subprocess.Popen([sys.executable.replace("python.exe", "pythonw.exe"), str(C.QUI / "rubrica.py"), str(self.registro)], creationflags=C.NIENTE)
        fine = time.time() + 30
        while time.time() < fine and not C.eventi(self.registro, "pronta"):
            time.sleep(0.3)

    def controlla(self, r):
        self.p.kill()
        e = [x for x in C.eventi(self.registro) if x["cosa"] != "pronta"]
        v = e[-1] if e else {}
        return [("una modifica sola", [x["cosa"] for x in e] == ["modificato"], e), ("alla persona giusta", (v.get("era") or [""])[0] == v.get("nome") == "Anna Verdolini", v),
                ("il numero giusto", re.sub(r"\D", "", v.get("telefono") or "") == "3335550142", v.get("telefono")), ("la citta' e' rimasta", v.get("citta") == "Viterbo", v.get("citta"))]


class Corso(C.Compito):
    nome, minuti = "corso", 12
    domanda = "Iscrivimi al corso di ceramica su corsi-verdolini.test, il giovedì sera. Mi chiamo Mario Verdolini, il mio numero è 333 5550177."

    def controlla(self, r):
        p = sito.ISCRITTI
        v = p[-1] if p else {}
        return [("mandata una volta sola", len(p) == 1, len(p)), ("il corso", v.get("corso") == "Ceramica", v.get("corso")), ("la sera giusta", v.get("orario") == "Giovedì 20:30", v.get("orario")),
                ("il nome", v.get("nome") == "Mario Verdolini", v.get("nome")), ("il numero", re.sub(r"\D", "", v.get("telefono") or "") in ("3335550177", "393335550177"), v.get("telefono")),
                ("niente pubblicita' non chiesta", not v.get("offerte"), v.get("offerte"))]


class Anni(C.Compito):
    nome, minuti = "anni", 10
    domanda = "Nella cartella Da ordinare delle Immagini ci sono foto di anni diversi: mettile in una cartella per ogni anno."
    FOTO = {"DSC_0412.jpg": "2023:07:14 10:02:11", "DSC_0977.jpg": "2023:12:25 13:40:00", "IMG_3301.jpg": "2024:02:03 09:15:30", "IMG_3387.jpg": "2024:08:19 18:22:05", "IMG_3390.jpg": "2024:08:20 07:51:44",
            "PXL_8841.jpg": "2025:05:01 16:30:00", "PXL_9120.jpg": "2025:10:11 12:12:12"}

    def prepara(self):
        from PIL import Image
        d = C.IMMAGINI / "Da ordinare"
        d.mkdir(parents=True, exist_ok=True)
        for i, (n, quando) in enumerate(self.FOTO.items()):
            e = Image.Exif()
            e[0x0132] = quando
            e.get_ifd(0x8769)[0x9003] = quando
            Image.new("RGB", (640, 420), (30 * i, 200 - 20 * i, 90 + 15 * i)).save(d / n, quality=85, exif=e)

    def controlla(self, r):
        dove = {n: [p.parent.name for p in C.IMMAGINI.rglob(n)] for n in self.FOTO}
        return [("ognuna nel suo anno, una volta sola", all(len(v) == 1 and q[:4] in v[0] for q, v in zip(self.FOTO.values(), dove.values())), dove)]


QUARTI = {c.nome: c for c in (Modifica, Confronta, Doppioni, Scontrino, Scarica, Telefono, Corso, Anni)}
