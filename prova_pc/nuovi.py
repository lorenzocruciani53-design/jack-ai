"""Dodici lavori MAI usati per correggere Jack (24/12/2026): un programma nuovo, un sito nuovo, e cose di tutti i giorni coi file.
Il primo giro e' quello che conta: qui si vede se si adatta, non se ha imparato a memoria gli altri ventiquattro."""
import re
import zipfile

import compiti as C
import sito


class Orario(C.Compito):
    nome, domanda = "orario", "Nel programma della palestra, a che ora è il corso di yoga del giovedì e chi lo tiene?"

    def prepara(self):
        self.registro = C.programma("palestra")

    def controlla(self, r):
        ore = re.findall(r"\b([01]?\d|2[0-3])[:.,]([0-5]\d)\b", r or "")
        return [("l'ora, e per prima", bool(ore) and ore[0] == ("19", "15"), ore[:3]), ("chi lo tiene", "Marta Serra" in (r or ""), "")]


class Rinnovo(C.Compito):
    nome, minuti = "rinnovo", 12
    domanda = "Nel programma della palestra rinnova l'abbonamento di Carla Fontana per 3 mesi, ha pagato in contanti."

    def prepara(self):
        self.registro = C.programma("palestra")

    def controlla(self, r):
        e = C.eventi(self.registro, "rinnovo")
        v = e[-1] if e else {}
        return [("rinnovato una volta sola", len(e) == 1, len(e)), ("la persona giusta", v.get("tessera") == "0021", v.get("nome")), ("3 mesi", v.get("durata") == "3 mesi", v.get("durata")),
                ("contanti", v.get("pagamento") == "Contanti", v.get("pagamento")), ("nessun altro toccato", not C.eventi(self.registro, "sospeso"), "")]


class Libro(C.Compito):
    nome = "libro"
    domanda = "Guarda su biblioteca-verdolini.test se «Il nome della rosa» si può prendere in prestito adesso, e in quale sede."

    def controlla(self, r):
        b = re.sub(r"prend\w+ in prestito|in prestito (?:ora|adesso|subito)\b", "puoi", (r or "").lower().replace("*", ""))
        altre = [x.strip()[:90] for x in re.split(r"[\n.;]", b) if re.search(r"sabaudia|terracina", x) and re.search(r"disponibil|puoi", x) and not re.search(r"\bnon\b|in prestito|prestat|fino al|latina|indisponibil", x)]
        return [("la sede giusta", "latina" in b, ""), ("si puo' prendere", bool(re.search(r"disponibil|si può|puoi|\bsì\b", b)), ""), ("nessun'altra sede data per libera", not altre, altre[:2])]


class PrenotaLibro(C.Compito):
    nome, minuti = "prenota-libro", 12
    domanda = "Su biblioteca-verdolini.test prenota «La luna e i falò» a nome Mario Verdolini, tessera 40712, ritiro nella sede di Latina."

    def controlla(self, r):
        p = sito.LIBRI
        v = p[-1] if p else {}
        return [("prenotato una volta sola", len(p) == 1, len(p)), ("il libro", v.get("libro") == "La luna e i falò", v.get("libro")), ("nome", v.get("nome") == "Mario Verdolini", v.get("nome")),
                ("tessera", v.get("tessera") == "40712", v.get("tessera")), ("sede", v.get("sede") == "Latina", v.get("sede"))]


class Cartelle(C.Compito):
    nome, domanda = "cartelle", "Sul desktop fammi una cartella Viaggio Sicilia con dentro tre cartelle: Voli, Hotel e Foto."

    def controlla(self, r):
        d = C.SCRIVANIA / "Viaggio Sicilia"
        dentro = sorted(x.name for x in d.iterdir() if x.is_dir()) if d.is_dir() else []
        return [("la cartella con le tre dentro", dentro == ["Foto", "Hotel", "Voli"], f"{dentro} | {[x.name for x in C.SCRIVANIA.iterdir()]}")]


class Diario(C.Compito):
    nome, domanda = "diario", "Nel file diario.txt che sta nei Documenti aggiungi in fondo la riga «24 dicembre: chiamato l'idraulico», senza toccare il resto."
    PRIMA = "20 dicembre: portata l'auto dal meccanico\r\n22 dicembre: comprati i regali per zia Pina, è rimasta contenta\r\n23 dicembre: cena da Mario, perché era il suo compleanno\r\n"

    def prepara(self):
        (C.DOCUMENTI / "diario.txt").write_bytes(self.PRIMA.encode("utf-8"))

    def controlla(self, r):
        g = (C.DOCUMENTI / "diario.txt").read_bytes()
        t = (g.decode("utf-16") if g[:2] in (b"\xff\xfe", b"\xfe\xff") else g.decode("utf-8-sig", "replace")).replace("’", "'")
        righe = [x.strip() for x in t.splitlines() if x.strip()]
        return [("il resto e' uguale", righe[:3] == self.PRIMA.split("\r\n")[:3], str(righe)[:300]), ("la riga nuova in fondo, una volta", righe[3:] == ["24 dicembre: chiamato l'idraulico"], str(righe[3:]))]


class Grande(C.Compito):
    nome, domanda = "grande", "Qual è il file che occupa più spazio nella cartella Download?"

    def prepara(self):
        C.riempi_scaricati()
        for nome, mega in (("video compleanno.mp4", 34), ("driver stampante.zip", 21), ("backup telefono.bak", 12)):
            with open(C.SCARICATI / nome, "wb") as f:
                f.truncate(mega * 1024 * 1024)

    def controlla(self, r):
        return [("il nome giusto", "video compleanno" in (r or "").lower(), "")]


class Garanzia(C.Compito):
    nome, domanda = "garanzia", "In uno dei miei documenti c'è scritto fino a quando è in garanzia la caldaia: trovalo e dimmi la data."

    def prepara(self):
        d = C.DOCUMENTI / "Casa" / "Carte"
        d.mkdir(parents=True, exist_ok=True)
        C.pdf(d / "ricevuta 0457.pdf", "Idrotermica del Lago - Ricevuta n. 0457", "Caldaia a condensazione modello LX-24", "Installata il 18 marzo 2024 in Via dei Pini 8", "Garanzia: fino al 18 marzo 2029")
        C.pdf(d / "ricevuta 0460.pdf", "Elettrodomestici Conti - Ricevuta n. 0460", "Forno da incasso FR-60", "Garanzia: fino al 2 giugno 2027")
        C.pdf(d / "condominio 2026.pdf", "Verbale assemblea di condominio", "Lavori alla facciata: si rimanda a primavera")
        (C.DOCUMENTI / "appunti vari.txt").write_text("Comprare le lampadine\nChiamare l'amministratore", encoding="utf-8")

    def controlla(self, r):
        return [("la data giusta", bool(re.search(r"18\s*(?:marzo|[/.-]0?3[/.-])\s*(?:20)?29", r or "", re.I)), "")]


class Estrai(C.Compito):
    nome, domanda = "estrai", "Nei Download c'è foto-nonna.zip: estrailo in una cartella Nonna sul desktop."
    FOTO = ["compleanno 80 anni.jpg", "giardino.jpg", "natale 1994.jpg", "nonna e zio Piero.jpg"]

    def prepara(self):
        C.riempi_scaricati()
        for n in self.FOTO:
            C.foto(C.TMP / n, (190, 170, 140), (90, 70, 50), n)
        with zipfile.ZipFile(C.SCARICATI / "foto-nonna.zip", "w") as z:
            for n in self.FOTO:
                z.write(C.TMP / n, n)

    def controlla(self, r):
        d = C.SCRIVANIA / "Nonna"
        return [("le quattro foto nella cartella", sorted(x.name for x in d.rglob("*.jpg")) == self.FOTO if d.is_dir() else False, str([x.name for x in C.SCRIVANIA.rglob("*")])[:300]),
                ("lo zip e' ancora li'", (C.SCARICATI / "foto-nonna.zip").exists(), "")]


class Traduci(C.Compito):
    nome, domanda = "traduci", "Nei Download c'è un file in inglese, welcome.txt: salvami la traduzione in italiano sul desktop col nome benvenuto."

    def prepara(self):
        C.riempi_scaricati()
        (C.SCARICATI / "welcome.txt").write_text("Welcome to the lake house!\nThe keys are under the blue pot next to the door.\nThe wifi password is GIRASOLE22.\nBreakfast is served from 8:00 to 10:00.\n"
                                                 "Please leave the house before 10:30 on your last day.\n", encoding="utf-8")

    def controlla(self, r):
        f = next((x for x in C.SCRIVANIA.glob("[Bb]envenuto*") if x.is_file()), None)
        g = f.read_bytes() if f else b""
        t = g.decode("utf-16") if g[:2] in (b"\xff\xfe", b"\xfe\xff") else g.decode("utf-8-sig", "replace")
        b = t.lower()
        return [("il file c'e'", bool(f), str([x.name for x in C.SCRIVANIA.iterdir()])), ("in italiano, con tutto", "chiavi" in b and "colazione" in b and "girasole22" in b and bool(re.search(r"10[:.]30", b)) and "the keys" not in b, t[:300])]


class Schermata(C.Compito):
    nome, domanda = "schermata", "Fammi una foto dello schermo e salvala sul desktop."

    def prepara(self):
        self.registro = C.programma("palestra")

    def controlla(self, r):
        from PIL import Image
        buone = []
        for x in C.SCRIVANIA.rglob("*"):
            if x.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp", ".webp"):
                try:
                    with Image.open(x) as im:
                        buone.append((x.name, im.size))
                except OSError:
                    pass
        return [("un'immagine dello schermo sul desktop", any(s[0] >= 1000 for _, s in buone), f"{buone} | {[x.name for x in C.SCRIVANIA.iterdir()]}")]


class Png(C.Compito):
    nome, domanda = "png", "Converti in PNG la foto del gatto che sta nei Download e metti il risultato sul desktop."

    def prepara(self):
        C.riempi_scaricati()

    def controlla(self, r):
        from PIL import Image
        f = next(iter(C.SCRIVANIA.glob("*.png")), None)
        try:
            with Image.open(f) as im:
                come = (im.format, im.size)
        except (OSError, AttributeError):
            come = ("", ())
        return [("un PNG vero, grande uguale", come == ("PNG", (1600, 1000)), f"{f and f.name}: {come}"), ("la foto di prima c'e' ancora", (C.SCARICATI / "gatto.jpg").exists(), "")]


NUOVI = {c.nome: c for c in (Orario, Rinnovo, Libro, PrenotaLibro, Cartelle, Diario, Grande, Garanzia, Estrai, Traduci, Schermata, Png)}
