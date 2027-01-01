"""Gestione dei file allegati nella chat: immagini, documenti, audio, video.

Le immagini vengono passate direttamente a un modello AI con visione.
I documenti (PDF/testo) vengono letti ed estratti come testo.
L'audio viene trascritto con Groq Whisper (gratuito, serve una GROQ_API_KEY
separata da openrouter.ai: https://console.groq.com).
I video vengono "visti" davvero: estraiamo alcuni fotogrammi (come immagini,
tramite ffmpeg) più la traccia audio (trascritta con Groq come sopra), così il
modello con visione riceve sia le immagini che il testo parlato.
"""
from __future__ import annotations

import asyncio
import base64
import contextlib
import contextvars
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

from . import argini, config, fattura_elettronica, ufficio

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB: i file che passano dal server (senza archivio R2)
TESTO_MASSIMO = 2_000_000  # caratteri salvati di un allegato (circa 700 pagine fitte)
PAGINE_MASSIME = 1000      # di un PDF, come Claude
SECONDI_LETTURA = 90       # oltre, si tiene quello che si e' letto
SEGMENTO_AUDIO = 600       # secondi: pezzi da 10 minuti (circa 2,4 MB a 32 kbit/s, sotto i 25 MB di Groq)

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


class AttachmentError(Exception):
    pass


class PdfSenzaTesto(AttachmentError):
    """Un PDF fatto di sole immagini (una scansione, la foto di un documento): non c'e' testo da estrarre."""


PAGINE_SCANSIONE = 4  # di un PDF scansionato si guardano le prime pagine, come foto


ESTENSIONI_TESTO = {
    ".csv", ".tsv", ".ics", ".vcf", ".gpx", ".tcx", ".kml", ".srt", ".vtt", ".txt", ".md", ".json", ".xml", ".yml", ".yaml", ".ini", ".toml", ".log", ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".java", ".c", ".h", ".cpp", ".cs", ".go", ".rs", ".php", ".rb", ".sh", ".bat", ".ps1", ".sql",
}


def image_to_data_url(data: bytes, content_type: str) -> str:
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{content_type};base64,{b64}"


def _apri(sorgente):
    """I lettori accettano sia i byte (file piccoli, in memoria) sia il percorso di un file su disco
    (file grandi presi dall'archivio: non stanno in memoria)."""
    from io import BytesIO

    return BytesIO(sorgente) if isinstance(sorgente, (bytes, bytearray)) else sorgente


MEMORIA_PDF = 70_000_000        # quella che puo' servire a leggere il testo di un PDF (argini.posto)...
MEMORIA_SCANSIONE = 150_000_000  # ... e ad aprire le figure di una scansione
APERTO_PDF = 45_000_000  # byte di un pezzo di PDF una volta aperto: un foglio A4 a 600 punti in grigio ne ha 35 milioni


def _limiti_pdf():
    """In un PDF di 90 KB ci possono stare pagine che aperte ne pesano 240.000: mentre lo si legge valgono questi limiti, molto
    sopra un PDF vero. La libreria di alcuni PC e' piu' vecchia e non li ha."""
    import pypdf

    if not hasattr(pypdf, "apply_configuration"):
        return contextlib.nullcontext()
    aperti = ("array_based_stream", "ascii85", "brotli", "jbig2", "lzw", "run_length", "zlib")
    return pypdf.apply_configuration(stream_parsing_work_maximum_count=500_000, image_maximum_buffer_size=APERTO_PDF,
                                     disable_legacy_handling=True, **{f"{n}_maximum_output_length": APERTO_PDF for n in aperti})


def testo_pdf(sorgente, max_chars: int = TESTO_MASSIMO) -> tuple[str, str]:
    """(testo, nota). Al massimo PAGINE_MASSIME pagine e SECONDI_LETTURA secondi."""
    from pypdf import PdfReader

    try:
        with argini.posto(MEMORIA_PDF), _limiti_pdf():
            reader = PdfReader(_apri(sorgente))
            totale = len(reader.pages)
            pezzi, lunghezza, lette, saltate, mute, motivo = [], 0, 0, [], [], None
            scadenza = time.monotonic() + SECONDI_LETTURA
            for pagina in reader.pages[:PAGINE_MASSIME]:
                lette += 1
                try:
                    testo_pagina = pagina.extract_text() or ""
                except Exception as exc:  # noqa: BLE001 - una pagina che non si legge non fa perdere le altre
                    testo_pagina, motivo = "", exc
                    saltate.append(str(lette))
                if not testo_pagina.strip() and motivo is None and (_punti_pagina(pagina) or 0) >= PIXEL_PAGINA:   # in mezzo a quelle scritte, una passata nello scanner (26/12/2026)
                    mute.append(lette)
                pezzi.append(f"[Pagina {lette}]\n{testo_pagina}" if totale > 1 else testo_pagina)
                lunghezza += len(testo_pagina)
                if lunghezza >= max_chars or time.monotonic() > scadenza:
                    break
    except argini.TroppoGrande as exc:
        raise AttachmentError(f"il PDF {exc}") from exc
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere il PDF: {exc}") from exc
    testo = "\n".join(pezzi).strip()
    if not "".join(p.split("]", 1)[-1] for p in pezzi).strip():
        if motivo:
            raise AttachmentError(f"non sono riuscito a leggere il PDF: {motivo}") from motivo
        raise PdfSenzaTesto("il PDF non contiene testo estraibile (forse è una scansione/immagine)")
    note = [f"Lette le prime {lette} pagine su {totale}."] if lette < totale else []
    if saltate:
        note.append(f"Non si sono potute leggere {len(saltate)} pagine: {', '.join(saltate[:20])}{'…' if len(saltate) > 20 else ''}.")
    if mute:
        note.append(pagine_mute(mute))
    return testo[:max_chars], " ".join(note)


def pagine_mute(quali: list[int]) -> str:
    """La nota sulle pagine che sono solo un'immagine: le loro parole nel testo non ci sono."""
    dette = ", ".join(str(n) for n in quali[:20]) + ("…" if len(quali) > 20 else "")
    return (f"La pagina {dette} e' un'immagine (una scansione, o una foto)" if len(quali) == 1 else f"Le pagine {dette} sono immagini (scansioni, o foto)") + ": quello che c'e' scritto li' NON e' in questo testo."


PIXEL_SCANSIONE = 40_000_000  # un foglio A4 scansionato a 600 punti ne ha 35 milioni: oltre non si apre
PIXEL_PAGINA = 150_000  # sotto (un logo, una firma, un codice QR) non e' una pagina scansionata
FIGURE_PAGINA = 40  # una pagina scansionata e' una figura sola, o pochi pezzi: con cosi' tante non lo e'
DISEGNO_PAGINA = 20_000  # byte di istruzioni di disegno: una scansione ne ha poche decine («metti qui la figura»)
LATO_PAGINA = 2400  # le pagine da convertire si lavorano a questa misura (poi la chat le porta alla sua)
_CON_TRASPARENZA = ("RGBA", "LA", "PA")


def _dato(scheda, nome: str, senza=0):
    """Un dato della scheda di una figura del PDF, anche quando nel file e' scritto da un'altra parte."""
    valore = scheda.get(nome, senza)
    return valore.get_object() if hasattr(valore, "get_object") else valore


def _disegnata(pagina) -> bool:
    """True se la pagina e' fatta soprattutto di tratti (appunti scritti a mano sul tablet, testo trasformato in
    curve, un progetto): la figura piu' grande ne sarebbe solo un pezzo, non la pagina. True anche se ha una
    figura scritta dentro le istruzioni, o se le istruzioni non si leggono: in quei casi non si apre niente."""
    try:
        contenuto = pagina["/Contents"]
    except KeyError:  # pagina senza istruzioni
        return False
    try:
        tutto = b""
        for pezzo in (contenuto if isinstance(contenuto, list) else [contenuto]):
            tutto += (pezzo.get_object() if hasattr(pezzo, "get_object") else pezzo).get_data() + b"\n"
            if len(tutto) > DISEGNO_PAGINA:
                return True
        # Una figura scritta dentro le istruzioni (operatore BI) non ha misure da controllare prima di aprirla, e
        # in pochi KB puo' nasconderne una enorme: uno scanner la pagina non la mette cosi', quindi non si prova.
        return bool(re.search(rb"(?:^|[\s)>\]}])BI(?:$|[\s()<>\[\]{}/%])", tutto))
    except Exception:  # noqa: BLE001 - istruzioni che non si leggono: non si prova (un PDF arriva da chiunque)
        return True


def _punti_pagina(pagina) -> int | None:
    """Quanti punti hanno in tutto le figure della pagina, dalle misure scritte nel file (senza aprire niente).
    None se aprirle riempirebbe la memoria del server o lo terrebbe occupato a lungo: un PDF arriva da chiunque."""
    try:
        # Si contano anche le figure dentro i «moduli» (gruppi di disegno che ne contengono altre): il lettore
        # le apre tutte. Le voci che non sono figure le salta anche lui.
        da_vedere, figure, moduli = [pagina["/Resources"]["/XObject"]], [], 0
        while da_vedere:
            oggetti = da_vedere.pop()
            for chiave in oggetti:
                voce = oggetti[chiave]
                if not hasattr(voce, "get_data"):
                    continue
                if _dato(voce, "/Subtype", "") == "/Image":
                    figure.append(voce)
                elif "/Resources" in voce and "/XObject" in voce["/Resources"]:
                    moduli += 1
                    da_vedere.append(voce["/Resources"]["/XObject"])
                if len(figure) > FIGURE_PAGINA or moduli > FIGURE_PAGINA:
                    return None
        insieme = 0
        for figura in figure:
            # Anche le maschere si aprono insieme alla figura: una enorme dietro una figura piccola non passa.
            maschere, viste = [figura], 0
            while maschere:
                parte = maschere.pop()
                for nome in ("/SMask", "/Mask"):
                    maschera = _dato(parte, nome, None)
                    if hasattr(maschera, "get_data"):
                        viste += 1
                        pesa = 1 if int(_dato(maschera, "/BitsPerComponent", 8)) == 1 else 3
                        if viste > 4 or int(_dato(maschera, "/Width")) * int(_dato(maschera, "/Height")) > PIXEL_SCANSIONE // pesa:
                            return None
                        maschere.append(maschera)
            punti = int(_dato(figura, "/Width")) * int(_dato(figura, "/Height"))
            # Una foto JPEG si apre gia' rimpicciolita e un foglio in bianco e nero pesa un byte a punto; le
            # altre (a colori senza la compressione delle foto, o con una maschera) pesano almeno il triplo.
            stampino = _dato(figura, "/ImageMask", False)
            leggera = "/SMask" not in figura and "/Mask" not in figura and (
                int(_dato(figura, "/BitsPerComponent", 8)) == 1 or bool(getattr(stampino, "value", stampino))
                or any(tipo in str(_dato(figura, "/Filter", "")) for tipo in ("DCT", "CCITT", "JBIG2")))
            if punti > (PIXEL_SCANSIONE if leggera else PIXEL_SCANSIONE // 3):
                return None
            insieme += punti
        return insieme if insieme <= PIXEL_SCANSIONE else None
    except Exception:  # noqa: BLE001 - senza figure, o fatta in modo insolito: senza misure sicure non si apre niente
        return None


def _punti(figura) -> int:
    """Quanti punti ha una figura del PDF (0 se non si riesce ad aprirla)."""
    try:
        return figura.image.size[0] * figura.image.size[1]
    except Exception:  # noqa: BLE001
        return 0


def _maschera_persa(figura) -> bool:
    """True se la figura ha una maschera che non si e' potuta applicare (PDF «a strati»: il testo in uno strato,
    lo sfondo in un altro). Da sola non mostra la pagina vera: meglio dire che non la si vede."""
    try:
        scheda = figura.indirect_reference.get_object()
        con_maschera = "/SMask" in scheda or hasattr(_dato(scheda, "/Mask", None), "get_data")
        return con_maschera and figura.image.mode not in _CON_TRASPARENZA
    except Exception:  # noqa: BLE001 - figura scritta dentro la pagina, senza scheda: niente maschera
        return False


def immagini_pdf(sorgente, massimo: int = PAGINE_SCANSIONE) -> list[tuple[bytes, str]]:
    """Le pagine di un PDF scansionato, come immagini: [(byte, tipo)] dalle prime pagine (di ognuna la figura
    piu' grande, cioe' la scansione), girate come le mostra il lettore di PDF. Una pagina che cosi' non si puo'
    mostrare per intero (fatta a strisce, a strati, di piu' foto, o disegnata a tratti) si salta. Lista vuota
    se non si riesce: chi chiama avvisa e basta."""
    with contextlib.suppress(argini.TroppoGrande), argini.posto(MEMORIA_SCANSIONE), _limiti_pdf():
        return _immagini_pdf(sorgente, massimo)
    return []


def _immagini_pdf(sorgente, massimo: int) -> list[tuple[bytes, str]]:
    trovate: list[tuple[bytes, str]] = []
    try:
        from pypdf import PdfReader
        reader = PdfReader(_apri(sorgente))
        scadenza = time.monotonic() + 20
        for pagina in reader.pages[:max(1, int(massimo))]:
            try:
                migliore, punti, insieme = None, 0, 0
                scritti = None if _disegnata(pagina) else _punti_pagina(pagina)
                if scritti is not None:
                    figure = pagina.images
                    for indice in range(len(figure)):  # una alla volta: in memoria restano questa e la piu' grande
                        try:
                            candidata = figure[indice]
                        except Exception:  # noqa: BLE001 - una figura che non si apre non ferma le altre
                            continue
                        misura = _punti(candidata)
                        insieme += misura
                        if misura > punti:
                            migliore, punti = candidata, misura
                    insieme = max(insieme, scritti)  # contano anche le figure che non si sono aperte
                # La scansione e' la figura con piu' punti (non quella che pesa di piu': un foglio in bianco e nero
                # pesa meno del logo a colori che ha sopra). Via i bollini e le firme; e se la pagina e' fatta di
                # piu' pezzi grandi (strisce, due foto, uno strato che non si apre) non se ne mostra uno solo
                # come se fosse la pagina.
                if (migliore is not None and PIXEL_PAGINA <= punti <= PIXEL_SCANSIONE and punti * 3 >= insieme * 2
                        and not _maschera_persa(migliore)):
                    from PIL import Image

                    gira = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180,
                            270: Image.Transpose.ROTATE_90}  # /Rotate gira in senso orario, Pillow all'inverso
                    try:
                        giri = int(pagina.rotation or 0) % 360  # il foglio messo di traverso nello scanner
                    except Exception:  # noqa: BLE001
                        giri = 0
                    figura = migliore.image
                    if migliore.data[:2] == b"\xff\xd8" and giri not in gira and figura.mode in ("RGB", "L"):
                        trovate.append((migliore.data, "image/jpeg"))
                    else:  # altri formati (TIFF, JPEG 2000...), colori da stampa o pagina da girare: in JPEG, che i modelli leggono tutti
                        from io import BytesIO
                        uscita = BytesIO()
                        try:
                            figura.draft("RGB", (LATO_PAGINA, LATO_PAGINA))  # un JPEG grande si apre gia' ridotto
                        except Exception:  # noqa: BLE001 - gia' aperto, o formato senza questa scorciatoia
                            pass
                        if figura.mode in _CON_TRASPARENZA:  # le parti trasparenti su un foglio bianco, come nel lettore di PDF
                            if figura.mode != "RGBA":
                                figura = figura.convert("RGBA")
                            figura.thumbnail((LATO_PAGINA, LATO_PAGINA))
                            foglio = Image.new("RGB", figura.size, "white")
                            foglio.paste(figura, mask=figura.getchannel("A"))
                            figura = foglio
                        else:
                            if figura.mode not in ("RGB", "L"):  # il bianco e nero in grigi: un terzo della memoria
                                figura = figura.convert("L" if figura.mode == "1" else "RGB")
                            figura.thumbnail((LATO_PAGINA, LATO_PAGINA))
                        if giri in gira:
                            figura = figura.transpose(gira[giri])
                        figura.save(uscita, "JPEG", quality=85)
                        trovate.append((uscita.getvalue(), "image/jpeg"))
            except Exception:  # noqa: BLE001 - una pagina con un formato strano non ferma le altre
                pass
            if time.monotonic() > scadenza:
                break
    except Exception:  # noqa: BLE001 - PDF rovinato o protetto
        return trovate
    return trovate


def extract_pdf_text(data: bytes, max_chars: int = 12000) -> str:
    return testo_pdf(data, max_chars)[0]


# {tipo: (lettore, come si chiama, che cosa dire se e' vuoto)}: leggono un pezzo alla volta (ufficio.py).
_UFFICIO = {
    "docx": (ufficio.testo_word, "il documento Word", "il documento Word non contiene testo estraibile"),
    "xlsx": (ufficio.testo_excel, "il foglio Excel", "il file Excel non contiene dati leggibili"),
    "pptx": (ufficio.testo_powerpoint, "la presentazione PowerPoint", "la presentazione PowerPoint non contiene testo estraibile"),
}


def testo_ufficio(sorgente, tipo: str, max_chars: int = TESTO_MASSIMO) -> tuple[str, str]:
    """(testo, nota) di un Word, un Excel o un PowerPoint."""
    leggi, nome, vuoto = _UFFICIO[tipo]
    try:
        with argini.posto(ufficio.MEMORIA):
            testo, tutto = leggi(sorgente, max_chars, SECONDI_LETTURA)
    except argini.TroppoGrande as exc:
        raise AttachmentError(f"{nome} {exc}") from exc
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere {nome}: {exc}") from exc
    if not testo:
        raise AttachmentError(vuoto)
    return testo, "" if tutto else "Letto solo l'inizio: il documento è molto lungo."


def extract_docx_text(data, max_chars: int = 12000) -> str:
    return testo_ufficio(data, "docx", max_chars)[0]


def extract_xlsx_text(data, max_chars: int = 12000) -> str:
    return testo_ufficio(data, "xlsx", max_chars)[0]


def extract_pptx_text(data, max_chars: int = 12000) -> str:
    return testo_ufficio(data, "pptx", max_chars)[0]


TIPI_DOCUMENTO = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
}


def e_documento(tipo: str) -> bool:
    return tipo in TIPI_DOCUMENTO or tipo.startswith("text/")


def decodifica_testo(dati: bytes) -> str:
    """Il testo di un file, qualunque codifica abbia: UTF-16 col BOM (Excel «Testo Unicode»), UTF-8 (anche
    tagliato a meta' di un carattere, se e' solo l'inizio del file) e Windows-1252 (Blocco note e CSV di
    Excel vecchi: accenti ed euro)."""
    if dati.startswith((b"\xff\xfe", b"\xfe\xff")):
        return dati.decode("utf-16", errors="replace")
    if dati.startswith(b"\xef\xbb\xbf"):
        dati = dati[3:]
    try:
        return dati.decode("utf-8")
    except UnicodeDecodeError as exc:
        if exc.start >= len(dati) - 3 and exc.reason == "unexpected end of data":
            return dati[:exc.start].decode("utf-8", errors="replace")
        return dati.decode("cp1252", errors="replace")


def _tutto(sorgente, massimo: int) -> bytes:
    if isinstance(sorgente, (bytes, bytearray)):
        return bytes(sorgente[:massimo])
    with open(sorgente, "rb") as f:
        return f.read(massimo)


def estrai_testo(sorgente, tipo: str) -> tuple[str, str]:
    """(testo, nota) di un documento: i byte, o il percorso del file su disco. Fino a TESTO_MASSIMO
    caratteri. AttachmentError se non si riesce a leggere."""
    if tipo == "application/pdf":
        return testo_pdf(sorgente)
    if TIPI_DOCUMENTO.get(tipo) in _UFFICIO:
        return testo_ufficio(sorgente, TIPI_DOCUMENTO[tipo])
    if tipo.startswith("text/"):
        serve = 4 * TESTO_MASSIMO + 8   # un carattere sono al massimo quattro byte: il resto del file non si apre
        if isinstance(sorgente, (bytes, bytearray)):
            dati = bytes(sorgente[:serve])
        else:
            with open(sorgente, "rb") as f:
                dati = f.read(serve)
        if tipo == "text/xml" and (fattura := fattura_elettronica.letta(dati)):
            return fattura[:TESTO_MASSIMO], ""
        if re.search(rb"<(?:\w{1,10}:)?(?:gpx|TrainingCenterDatabase|kml)\b", dati[:5000]):   # una camminata mandata in chat: intera, non i primi punti
            from . import traccia_gps
            if conto := traccia_gps.letta(decodifica_testo(dati if isinstance(sorgente, (bytes, bytearray)) and len(sorgente) <= serve else _tutto(sorgente, 40 * 1024 ** 2))):
                return conto[:TESTO_MASSIMO], ""
        from . import codifica_sbagliata   # solo qui
        era, testo = (x := decodifica_testo(dati)), codifica_sbagliata.a_posto(x)
        if testo != era and len(testo) <= TESTO_MASSIMO:
            return testo, codifica_sbagliata.NOTA
        nota = f"Letti i primi {TESTO_MASSIMO:,} caratteri.".replace(",", ".") if len(testo) > TESTO_MASSIMO else ""
        return testo[:TESTO_MASSIMO], nota
    raise AttachmentError("tipo di file non riconosciuto")


_PER_NOME = {"docm": "docx", "dotx": "docx", "xlsm": "xlsx", "xltx": "xlsx", "pptm": "pptx", "ppsx": "pptx"}


def parole_del_file(dati: bytes, nome: str) -> tuple[str, str]:
    """(testo, nota) di un file dell'utente, dal nome: per i file del suo PC, che non hanno un tipo dichiarato."""
    fine = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    fine = _PER_NOME.get(fine, fine)
    if fine == "pdf":
        return testo_pdf(dati, 400_000)
    if fine in _UFFICIO:
        return testo_ufficio(dati, fine)
    if fine in ("odt", "ott"):   # i documenti di LibreOffice: Jack li sapeva cambiare e non leggere (1/1/2027)
        from . import cambia_parole, nel_documento   # solo qui: servono di rado
        try:
            righe = nel_documento.righe_e_vuote(dati, "documento.odt")
        except cambia_parole.Errore as exc:
            raise AttachmentError(str(exc)[:300]) from None
        return re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()[:400_000], ""
    if fine in ("jpg", "jpeg", "png", "gif", "webp", "bmp", "heic", "heif", "tif", "tiff", "avif"):
        raise AttachmentError("e' una foto, non un testo")
    if fine in ("xml", "p7m") and (fattura := fattura_elettronica.letta(dati)):   # non il codice: chi l'ha fatta, quando, quanto
        return fattura, ""
    if fine in ("gpx", "tcx", "kml"):   # una camminata: i chilometri e il tempo, non mille punti (2/1/2027)
        from . import traccia_gps
        if conto := traccia_gps.letta(decodifica_testo(dati)):
            return conto, ""
    if fine in ("eml", "emlx", "msg"):   # la mail in chiaro, e quello che c'e' scritto negli allegati (1/1/2027)
        from . import allegati_delle_mail
        return allegati_delle_mail.parole(dati, nome)
    if b"\0" in dati[:4096] and not dati[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raise AttachmentError(f"i file .{fine or '?'} da qui non si leggono")
    return estrai_testo(dati, "text/plain")


# Il primo e' il piu' preciso; il secondo prende il suo posto se e' al limite delle richieste.
_MODELLI_VOCE = ("whisper-large-v3", "whisper-large-v3-turbo")
# Parole che aiutano a scriverle giuste ("Apri WhatsApp" diventava "Apri un sacco").
_SUGGERIMENTO_VOCE = (
    "Ciao Jack! Conversazione in italiano con l'assistente Jack: WhatsApp, Chrome, Canva, PowerPoint, computer, "
    "promemoria."
)
# Frasi che il modello si inventa quando nell'audio non parla nessuno (il silenzio, una tosse, la TV). Si scartano solo
# se sono TUTTO il testo: «Grazie a tutti, ci vediamo domani alle 8» e' una frase vera e resta. «Grazie» e «Ciao Jack»
# da soli invece si dicono davvero: li toglie solo il controllo sui pezzi senza voce (_testo_parlato).
_FRASI_INVENTATE = {
    "grazie a tutti", "grazie per la visione", "grazie per aver guardato", "grazie per l'ascolto",
    "grazie per la visione e alla prossima", "thanks for watching", "thank you for watching",
    "thank you for watching and see you next time", "iscriviti al canale", "buona visione",
}
_SOTTOTITOLI_INVENTATI = re.compile(r"^(sottotitoli|sottotitolato|subtitles?)\b.*\b(cura|amara|qtss|creati|by)\b")
# Il suggerimento che si manda al modello, quando lo ripete invece di trascrivere.
_ECO_SUGGERIMENTO = "conversazione in italiano con l'assistente jack"


@dataclass(frozen=True)
class Aiuto:
    """Quello che aiuta a trascrivere una frase detta: i nomi che questa persona usa (parole_sue), le ultime parole della
    conversazione, e la lingua che ci si aspetta da lei."""
    nomi: tuple[str, ...] = ()
    contesto: str = ""
    attesa: str = "it"


SENZA_AIUTO = Aiuto()
# Per i vocali e gli audio allegati a un messaggio: lo mette rotte_chat, che sa chi scrive.
PER_GLI_ALLEGATI: contextvars.ContextVar[Aiuto] = contextvars.ContextVar("jack_aiuto_voce", default=SENZA_AIUTO)


def suggerimento(lingua: str, aiuto: Aiuto = SENZA_AIUTO) -> str:
    """Il testo da suggerire a chi trascrive. Le parole italiane solo a chi parla italiano; il contesto in fondo, dove conta di piu'."""
    pezzi = [_SUGGERIMENTO_VOCE] if (aiuto.attesa if lingua == "auto" else lingua) == "it" else []
    if aiuto.nomi:
        pezzi.append(", ".join(aiuto.nomi) + ".")
    if aiuto.contesto:
        pezzi.append(aiuto.contesto[-200:])
    return " ".join(pezzi)


def _eco(testo: str, aiuto: Aiuto) -> bool:
    """Nel rumore il modello a volte ripete il suggerimento invece di trascrivere: un elenco di tre o piu' nomi di fila, o un pezzo lungo
    delle ultime parole di Jack, non l'ha detto l'utente."""
    parole = lambda t: re.findall(r"\w+", t.lower())   # noqa: E731
    dette = parole(testo)
    if len(aiuto.nomi) >= 3 and len(dette) >= 3 and f" {' '.join(dette)} " in f" {' '.join(parole(' '.join(aiuto.nomi)))} ":
        return not any(" ".join(dette) == " ".join(parole(n)) for n in aiuto.nomi)
    return len(dette) >= 7 and f" {' '.join(dette)} " in f" {' '.join(parole(aiuto.contesto[-200:]))} "


def _solo_inventata(testo: str) -> bool:
    pulito = re.sub(r"\s+", " ", testo.lower()).strip(" .,!?…¡¿\"'«»-")
    if not re.search(r"\w", pulito):
        return True  # solo puntini o punteggiatura: nessuna parola
    if _ECO_SUGGERIMENTO in pulito:
        return True
    return len(pulito) < 80 and (pulito in _FRASI_INVENTATE or bool(_SOTTOTITOLI_INVENTATI.match(pulito)))


def _testo_parlato(risposta: dict) -> str:
    """Il testo di una trascrizione senza i pezzi in cui il modello stesso dice che non parlava nessuno: per lui e'
    silenzio se e' quasi sicuro che non ci sia voce E il testo che ha scritto e' poco probabile (le stesse soglie che il
    modello usa da se': 0,6 e -1). Cosi' un «Grazie.» inventato sul rumore sparisce, uno detto davvero resta."""
    testo = str(risposta.get("text") or "").strip()
    pezzi = risposta.get("segments")
    if not isinstance(pezzi, list) or not pezzi:
        return testo
    def muto(p) -> bool:
        try:
            return float(p.get("no_speech_prob") or 0) > 0.6 and float(p.get("avg_logprob") or 0) < -1
        except (TypeError, ValueError, AttributeError):
            return False
    if not any(muto(p) for p in pezzi):
        return testo
    return "".join(str(p.get("text") or "") for p in pezzi if not muto(p)).strip()


def pulisci_trascrizione(testo: str, aiuto: Aiuto = SENZA_AIUTO) -> str:
    """Il controllo finale su ogni trascrizione, da qualunque servizio arrivi."""
    testo = (testo or "").strip()
    return "" if not testo or _solo_inventata(testo) or _eco(testo, aiuto) else testo


# Lingue che Whisper confonde con l'italiano quando la frase e' corta.
_CUGINE_ITALIANO = {"spanish", "portuguese", "catalan", "galician", "latin", "es", "pt", "ca", "gl", "la"}


def attesa_trascrizione(peso: int) -> httpx.Timeout:
    """Quanto aspettare una trascrizione: poco per una frase detta (se il servizio si blocca si passa subito alla
    riserva, invece di lasciare la sfera su «…» per due minuti), di piu' per un audio lungo."""
    return httpx.Timeout(min(120.0, 12.0 + peso / 50_000), connect=4)


def da_rifare_in_italiano(lingua: str, riconosciuta: str, testo: str, attesa: str = "it") -> bool:
    """Sulle frasi corte il modello capiva spagnolo o portoghese al posto dell'italiano. Non a chi usa Jack in un'altra lingua."""
    return lingua == "auto" and attesa == "it" and (riconosciuta or "").lower() in _CUGINE_ITALIANO and len(testo.split()) <= 6


async def _trascrivi_groq(client: httpx.AsyncClient, data: bytes, filename: str, lingua: str, aiuto: Aiuto = SENZA_AIUTO) -> tuple[str, str]:
    """(testo, lingua riconosciuta). lingua "auto" = la sceglie il modello. Ogni problema, di rete compresi, esce come
    AttachmentError: chi chiama passa alle riserve invece di fermarsi con un errore."""
    files = {"file": (filename or "audio.ogg", data)}
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}"}
    attesa = attesa_trascrizione(len(data))
    try:
        for modello in _MODELLI_VOCE:
            payload = {"model": modello, "response_format": "verbose_json", "temperature": "0"}
            if testo_suggerito := suggerimento(lingua, aiuto):
                payload["prompt"] = testo_suggerito
            if lingua != "auto":
                payload["language"] = lingua
            r = await client.post(GROQ_TRANSCRIPTION_URL, data=payload, files=files, headers=headers, timeout=attesa)
            if r.status_code != 429:
                break
    except httpx.HTTPError as exc:
        raise AttachmentError(f"trascrizione audio non raggiungibile ({type(exc).__name__})") from exc
    if r.status_code >= 400:
        raise AttachmentError(f"trascrizione audio non riuscita ({r.status_code}): {r.text[:300]}")
    try:
        d = r.json()
    except ValueError:
        return r.text.strip(), lingua
    if not isinstance(d, dict):
        return "", lingua
    return _testo_parlato(d), str(d.get("language") or lingua).lower()


async def transcribe_audio(data: bytes, filename: str, lingua: str = "auto", aiuto: Aiuto = SENZA_AIUTO) -> str:
    """lingua "auto": il modello capisce da solo la lingua in cui parli. Sulle frasi corte
    capiva spagnolo al posto dell'italiano: in quel caso si riprova dicendogli «italiano»."""
    if not config.GROQ_API_KEY:
        raise AttachmentError(
            "GROQ_API_KEY non impostata: registrati gratis su console.groq.com per "
            "trascrivere i messaggi vocali, poi metti la chiave nelle variabili d'ambiente."
        )
    client = _client_trascrizione()
    testo, riconosciuta = await _trascrivi_groq(client, data, filename, lingua, aiuto)
    if da_rifare_in_italiano(lingua, riconosciuta, testo, aiuto.attesa):
        try:
            testo, _ = await _trascrivi_groq(client, data, filename, "it", aiuto)
        except AttachmentError:
            pass  # resta la prima trascrizione: meglio quella che niente
    return pulisci_trascrizione(testo, aiuto)


# Una sola connessione per le trascrizioni, riusata frase dopo frase: aprirne una nuova ogni
# volta costava la stretta di mano col server a ogni frase detta. Legata al ciclo che la usa.
# Resta aperta un minuto e mezzo: con i 5 secondi di prima si chiudeva mentre Jack rispondeva, e la
# frase dopo la riapriva da capo.
_CLIENT_TRASCRIZIONE: tuple[asyncio.AbstractEventLoop, httpx.AsyncClient] | None = None


def _client_trascrizione() -> httpx.AsyncClient:
    global _CLIENT_TRASCRIZIONE
    ciclo = asyncio.get_running_loop()
    attuale = _CLIENT_TRASCRIZIONE
    if attuale is None or attuale[0] is not ciclo or attuale[1].is_closed:
        attuale = (ciclo, httpx.AsyncClient(timeout=120, limits=httpx.Limits(max_keepalive_connections=8,
                                                                             keepalive_expiry=90)))
        _CLIENT_TRASCRIZIONE = attuale
    return attuale[1]


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


MEMORIA_VIDEO = 90_000_000  # ffmpeg mentre apre un fotogramma (un 4K arriva a 110 MB: succede di rado)...
MEMORIA_AUDIO = 30_000_000  # ... e mentre lavora solo sull'audio
# I filmati e gli audio che si aprono, guardando com'e' fatto il file e non come si chiama. ffmpeg ne conosce molti altri, e alcuni (HLS,
# DASH, concat, SDP) sono elenchi di indirizzi da andare a prendere: li sceglierebbe chi ha mandato il file, e partirebbero da qui.
_FORMATI_MEDIA = "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpeg,mpegts,mpegvideo,flv,asf,ogg,mp3,wav,w64,flac,aac,amr,aiff,caf,ac3,eac3,gif"


def ffmpeg(*argomenti: str, attesa: float, memoria: int = MEMORIA_AUDIO) -> subprocess.CompletedProcess:
    """ffmpeg su un file che ha mandato qualcuno. Oltre il 4K non apre: un filmato 8K da solo occupa un giga, e con un lavoro solo
    alla volta anche un 4K del telefono scende da 285 MB a 110. Pochi insieme (argini.posto). Legge solo quel file: un indirizzo
    dell'archivio o un file su disco, mai altro."""
    i = argomenti.index("-i")
    da_dove = "https,tls,tcp" if argomenti[i + 1].startswith("https://") else "file"
    with argini.posto(memoria, attesa=120):
        return subprocess.run([_ffmpeg_exe(), "-hide_banner", "-threads", "1", "-max_pixels", "9000000", "-format_whitelist", _FORMATI_MEDIA,
                               "-protocol_whitelist", da_dove, *argomenti], capture_output=True, timeout=attesa)


def _durata_video(percorso: str) -> float:
    """Durata in secondi di un video o di un audio (file su disco o indirizzo)."""
    try:
        r = ffmpeg("-i", percorso, attesa=60)
    except subprocess.TimeoutExpired as exc:
        raise AttachmentError("il video ha impiegato troppo tempo da analizzare.") from exc
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", (r.stderr or b"").decode("utf-8", "ignore"))
    if not m:
        raise AttachmentError("non riesco a leggere questo video (formato non riconosciuto).")
    ore, minuti, secondi = m.groups()
    return int(ore) * 3600 + int(minuti) * 60 + float(secondi)


def durata(sorgente: str) -> float:
    return _durata_video(sorgente)


def tempo_leggibile(secondi: float) -> str:
    secondi = int(secondi)
    if secondi >= 3600:
        return f"{secondi // 3600}:{secondi % 3600 // 60:02d}:{secondi % 60:02d}"
    return f"{secondi // 60}:{secondi % 60:02d}"


def _quanti_fotogrammi(secondi: float) -> int:
    """Uno ogni 20 secondi circa: da 4 (video brevi) a 16 (video lunghi)."""
    return max(4, min(16, round(secondi / 20)))


def _fotogramma(sorgente: str, istante: float, uscita: str) -> bytes | None:
    try:
        ffmpeg("-ss", f"{istante:.2f}", "-i", sorgente, "-frames:v", "1", "-vf", "scale=512:-2", "-q:v", "5", "-y", uscita,
               attesa=45, memoria=MEMORIA_VIDEO).check_returncode()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    percorso = Path(uscita)
    return percorso.read_bytes() if percorso.exists() and percorso.stat().st_size else None


def _fogli_fotogrammi(fotogrammi: list[tuple[bytes, float]]) -> list[str]:
    """Fino a 4 fotogrammi passano uno per uno; di piu' si uniscono in fogli da 6 (3 per 2), ognuno col
    minuto in alto a sinistra: i modelli gratuiti accettano poche immagini per volta."""
    if len(fotogrammi) <= 4:
        return [image_to_data_url(b, "image/jpeg") for b, _ in fotogrammi]
    import io

    from PIL import Image, ImageDraw, ImageFont

    colonne, righe_max, cella = 3, 2, 512
    fogli = []
    carattere = ImageFont.load_default(size=30)
    for inizio in range(0, len(fotogrammi), colonne * righe_max):
        gruppo = fotogrammi[inizio:inizio + colonne * righe_max]
        immagini = []
        for dati, _ in gruppo:
            try:
                img = Image.open(io.BytesIO(dati)).convert("RGB")
                img.thumbnail((cella, cella))
                immagini.append(img)
            except Exception:  # noqa: BLE001
                immagini.append(Image.new("RGB", (cella, cella * 9 // 16), (30, 30, 30)))
        alto = max(i.height for i in immagini)
        righe = (len(gruppo) + colonne - 1) // colonne
        foglio = Image.new("RGB", (colonne * cella, righe * alto), (20, 20, 20))
        penna = ImageDraw.Draw(foglio)
        for i, (img, (_, istante)) in enumerate(zip(immagini, gruppo)):
            x, y = (i % colonne) * cella, (i // colonne) * alto
            foglio.paste(img, (x + (cella - img.width) // 2, y + (alto - img.height) // 2))
            etichetta = tempo_leggibile(istante)
            penna.rectangle([x + 6, y + 6, x + 18 + 18 * len(etichetta), y + 46], fill=(0, 0, 0))
            penna.text((x + 12, y + 8), etichetta, fill="white", font=carattere)
        uscita = io.BytesIO()
        foglio.save(uscita, "JPEG", quality=80)
        fogli.append(image_to_data_url(uscita.getvalue(), "image/jpeg"))
    return fogli


# La nota per Jack quando non si e' riusciti a trascrivere nemmeno il primo pezzo (non vuol dire che l'audio sia muto).
NOTA_NON_ASCOLTATO = ("Non sei riuscito ad ascoltarlo: il servizio di trascrizione adesso è al limite. Dillo "
                      "all'utente con parole semplici: tra un po' può rimandarlo.")


async def trascrivi_lungo(sorgente: str, secondi_massimi: int, cartella: str) -> tuple[str | None, str]:
    """Trascrive un audio, o l'audio di un video, anche di un'ora: ffmpeg lo riduce a pezzi da 10 minuti
    (voce, mono, leggeri) e li trascrive uno dopo l'altro, con le stesse riserve e correzioni della voce.
    Ritorna (testo o None, nota per Jack). Se i servizi sono al limite o ci vuole troppo, tiene quello che ha
    gia' trascritto e lo dice."""
    from . import voce  # qui e non in cima: voce usa gia' questo modulo

    if not voce.trascrizione_attiva():
        return None, ""
    uscite = str(Path(cartella) / "pezzo%03d.mp3")
    tagliato = False
    try:
        await argini.in_corsia("filmati", lambda: ffmpeg(
            "-i", sorgente, "-t", str(int(secondi_massimi)), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", "-f", "segment",
            "-segment_time", str(SEGMENTO_AUDIO), "-reset_timestamps", "1", "-y", uscite, attesa=60 + secondi_massimi / 6))
    except subprocess.TimeoutExpired:
        tagliato = True  # il server e' lento: si usano i pezzi gia' pronti
    pezzi = [p for p in sorted(Path(cartella).glob("pezzo*.mp3")) if p.stat().st_size > 2000]
    if tagliato and pezzi:
        pezzi = pezzi[:-1]  # l'ultimo e' a meta'
    if not pezzi:
        return None, ""
    testi: list[str] = []
    nota = ""
    for i, pezzo in enumerate(pezzi):
        try:
            testo = await voce.trascrivi(pezzo.read_bytes(), pezzo.name, "auto", **({"aiuto": aiuto} if (aiuto := PER_GLI_ALLEGATI.get()) != SENZA_AIUTO else {}))
        except (voce.VoceError, AttachmentError):
            nota = NOTA_NON_ASCOLTATO if i == 0 else (
                f"Dell'audio ho trascritto solo i primi {i * SEGMENTO_AUDIO // 60} minuti: il servizio di "
                "trascrizione adesso è al limite. Dillo all'utente: tra un po' può rimandarlo.")
            break
        if testo:
            testi.append(f"[{tempo_leggibile(i * SEGMENTO_AUDIO)}] {testo}" if len(pezzi) > 1 else testo)
    if tagliato and not nota:
        nota = (f"Dell'audio ho trascritto i primi {len(pezzi) * SEGMENTO_AUDIO // 60} minuti: il resto richiedeva "
                "troppo tempo al server.")
    return ("\n\n".join(testi) or None), nota


async def analizza_video(data, filename: str, secondi_massimi: int | None = None) -> dict:
    """Estrae fotogrammi (immagini, piu' numerosi se il video e' lungo) e trascrive l'audio (con Groq) di
    un video allegato, cosi' Jack ne vede davvero il contenuto. `data`: i byte del video oppure il
    percorso di un file o un indirizzo (i video grandi dell'archivio). Con `secondi_massimi` guarda solo
    l'inizio (il limite del piano). Ritorna {"frames", "trascrizione", "durata", "nota"}.
    Il lavoro pesante gira fuori dal giro principale: intanto il server risponde agli altri."""
    with tempfile.TemporaryDirectory() as tmp:
        if isinstance(data, (bytes, bytearray)):
            suffisso = Path(filename or "").suffix
            if not suffisso or len(suffisso) > 6:
                suffisso = ".mp4"
            sorgente = str(Path(tmp) / f"input{suffisso}")
            Path(sorgente).write_bytes(data)
        else:
            sorgente = str(data)

        totale = await argini.in_corsia("filmati", _durata_video, sorgente)
        guardati = min(totale, secondi_massimi) if secondi_massimi else totale
        n = _quanti_fotogrammi(guardati)
        fotogrammi: list[tuple[bytes, float]] = []
        for i in range(n):
            istante = max(0.0, min(guardati * (i + 0.5) / n, max(totale - 0.1, 0.0)))
            dati = await argini.in_corsia("filmati", _fotogramma, sorgente, istante, str(Path(tmp) / f"frame_{i}.jpg"))
            if dati:
                fotogrammi.append((dati, istante))
        if not fotogrammi:
            raise AttachmentError("non riesco a guardare questo video: se è in 8K, mandalo in 4K o meno.")
        frames = await asyncio.to_thread(_fogli_fotogrammi, fotogrammi)

        try:
            trascrizione, nota = await trascrivi_lungo(sorgente, int(guardati) + 1, tmp)
        except Exception:  # noqa: BLE001 - senza audio va bene lo stesso: si guardano i fotogrammi
            trascrizione, nota = None, ""
        if secondi_massimi and totale > secondi_massimi + 2:
            nota = (f"Il video dura {tempo_leggibile(totale)}: con il piano dell'utente guardi solo i primi "
                    f"{secondi_massimi // 60} minuti. Dillo. " + nota).strip()
        if len(fotogrammi) > 4:
            nota = (f"I fotogrammi ({len(fotogrammi)}) sono uniti in fogli, ognuno col minuto in alto a sinistra. "
                    + nota).strip()
        return {"frames": frames, "trascrizione": trascrizione, "durata": totale, "nota": nota}
