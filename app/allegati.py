"""Gli allegati di un messaggio in chat: controlli del piano, salvataggio e lettura (usato da main.py).

Arrivano in due modi:
- dentro il messaggio (campo «file»): senza archivio R2, o dai client vecchi. Massimo 20 MB l'uno.
- gia' caricati (campo «allegati»: [{url, nome}]): il browser li ha mandati direttamente nell'archivio
  (/api/allegati/prepara), oppure sono gli allegati di un messaggio di prima che si rimanda o si modifica
  (niente da riscaricare e ricaricare).

Jack riceve le foto (rimpicciolite), i fotogrammi del primo video, il testo dei documenti e le trascrizioni
di audio e video: subito fino a `leggi_subito` caratteri del piano, divisi tra gli allegati. Il testo intero
si salva accanto al file (media.salva_testo): il resto, e gli allegati dei messaggi vecchi, Jack li legge
con lo strumento leggi_allegato.
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import accanto_agli_allegati, archivio, argini, attachments, immagini, medie, media, piani, suoni, temporanee

log = logging.getLogger(__name__)

PARTE = 25_000  # caratteri di una «parte» letta con leggi_allegato


class ErroreAllegati(Exception):
    def __init__(self, messaggio: str, stato: int = 400):
        super().__init__(messaggio)
        self.stato = stato


@dataclass
class Letti:
    foto: list = field(default_factory=list)          # (byte, tipo) delle foto
    video_frames: list | None = None                   # fotogrammi (o fogli di fotogrammi) del primo video
    pezzi: list = field(default_factory=list)          # testi per Jack (contenuti, trascrizioni, note)
    marcatori: list = field(default_factory=list)      # ![nome](/media/…) che restano nel messaggio
    contati: int = 0                                   # file contati oggi in questo messaggio
    documenti: list = field(default_factory=list)      # i testi interi dei documenti, per i conti (accanto_agli_allegati.py)


def tipo_da(nome: str, tipo: str) -> str:
    """Il tipo con cui si salva un file. CSV e codice arrivano con tipi strani (o nessuno): diventano testo
    semplice, cosi' riaprendoli il browser non li esegue mai."""
    if Path(nome or "").suffix.lower() in attachments.ESTENSIONI_TESTO:
        return "text/plain"
    tipo = (tipo or "").split(";")[0].strip().lower()
    if not tipo or tipo == "application/octet-stream":
        # PDF e file di Office mandati «senza tipo» (succede da alcuni telefoni e app): si guarda l'estensione.
        import mimetypes

        est = Path(nome or "").suffix.lower().lstrip(".")
        tipo = (media.TIPO_DI.get(est) or mimetypes.guess_type(nome or "")[0] or "application/octet-stream").lower()
    return tipo


def nome_marcatore(nome: str) -> str:
    """Il nome dentro ![nome](/media/…): senza parentesi quadre ne' a capo, che lo romperebbero."""
    return " ".join(str(nome or "file").replace("[", "(").replace("]", ")").split())[:200] or "file"


def numero(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def blocco(titolo: str, nome: str, url: str, testo: str, quanti: int, nota: str = "") -> str:
    """Il testo di un allegato per Jack: tutto, o l'inizio con le istruzioni per leggere il resto."""
    testa = f"{titolo} «{nome}» ({url}):\n"
    if len(testo) <= quanti:
        corpo, coda = testo, ""
    else:
        corpo = testo[:quanti]
        pagine = max(1, round(len(testo) / 3000))
        coda = (f"\n[…Il file continua: {numero(len(testo))} caratteri in tutto (circa {pagine} pagine); qui sopra "
                f"c'è l'inizio. Per leggere il resto usa leggi_allegato con file=\"{url}\" e parte={quanti // PARTE + 1} "
                f"(parti da {numero(PARTE)} caratteri), oppure cerca=\"parola\". Se adesso non hai lo strumento, dì "
                "all'utente che il resto lo leggi nel prossimo messaggio.]")
    if nota:
        coda += f"\n({nota})"
    return testa + corpo + coda


async def _salva_testo(user: str, url: str, testo: str) -> None:
    try:
        await asyncio.to_thread(media.salva_testo, user, url, testo[:attachments.TESTO_MASSIMO])
    except Exception as exc:  # noqa: BLE001 - senza, Jack non lo rilegge dopo: non e' un motivo per fermarsi
        log.warning("Non riesco a salvare il testo di %s: %s", url, exc)


def _da_contare(nome: str, testo: str, sorgente, nota: str) -> accanto_agli_allegati.Documento:
    """Il documento intero, e il file se e' un foglio: le date e i centesimi si leggono meglio li' che nel testo."""
    dati = b""
    if nome.lower().endswith((".xlsx", ".xlsm")):
        with contextlib.suppress(OSError):
            if isinstance(sorgente, bytes):
                dati = sorgente
            elif Path(sorgente).stat().st_size <= accanto_agli_allegati.PESO:
                dati = Path(sorgente).read_bytes()
    return accanto_agli_allegati.Documento(nome, testo, dati, medie._letto_a_meta(testo, nome, nota))


async def _su_disco(v: dict, cartella: str) -> str:
    """Il percorso di un file su disco: scritto dalla memoria, o scaricato dall'archivio a pezzi."""
    percorso = str(Path(cartella) / f"{len(list(Path(cartella).iterdir()))}{Path(v['url']).suffix}")
    if v["dati"] is not None:
        Path(percorso).write_bytes(v["dati"])
    else:
        await asyncio.to_thread(archivio.scarica_su_file, v["chiave"], percorso, v["peso"] + 1024 * 1024)
    return percorso


async def _sorgente_media(v: dict, cartella: str) -> str:
    """Per ffmpeg: l'indirizzo firmato del file nell'archivio (legge solo i pezzi che servono, anche di un
    video da 2 GB); se ffmpeg non riesce ad aprirlo, il file scaricato su disco."""
    if v["chiave"]:
        indirizzo = archivio.indirizzo_firmato("GET", v["chiave"], 7200)
        try:
            await argini.in_corsia("filmati", attachments.durata, indirizzo)
            return indirizzo
        except attachments.AttachmentError:
            pass
    return await _su_disco(v, cartella)


def controlla_peso(nome: str, peso: int) -> None:
    if peso > attachments.MAX_FILE_SIZE:
        raise ErroreAllegati(f"file troppo grande (max {attachments.MAX_FILE_SIZE // 1024 // 1024} MB): {nome}")


async def _ricevi(user: str, files: list, riferimenti: list[dict], regola: dict, archivio_on: bool) -> tuple[list[dict], int]:
    """Controlla, conta e salva gli allegati. Ritorna (voci, contati)."""
    letti_form = []
    for f in files:
        dati = await f.read()
        nome = f.filename or "file"
        controlla_peso(nome, len(dati))
        letti_form.append((nome, tipo_da(nome, f.content_type), dati))
    contati = 0
    if letti_form:
        spazio = await asyncio.to_thread(media.spazio_usato, user) if archivio_on else None
        try:
            await asyncio.to_thread(piani.prenota_allegati, user,
                                    [{"nome": n, "tipo": t, "peso": len(d)} for n, t, d in letti_form], archivio_on, spazio)
        except piani.Limite as exc:
            raise ErroreAllegati(str(exc)) from exc
        contati = len(letti_form)
    voci: list[dict] = []
    aperti: list[tuple[dict, argini.SulDisco]] = []

    async def salva(nome: str, tipo: str, dati: bytes) -> dict:
        ridotta = tipo.startswith("image/")
        if ridotta:  # fuori dal giro principale: con tante foto il server resta reattivo
            try:
                dati, tipo = await argini.in_corsia("foto", immagini.riduci, dati, tipo)
            except argini.TroppoGrande as exc:
                raise ErroreAllegati(f"«{nome}» {exc}") from exc
        if not archivio_on and not temporanee.ADESSO.get() and await asyncio.to_thread(argini.NEL_DATABASE.basta, user, len(dati) * 4 // 3):
            raise ErroreAllegati(argini.NEL_DATABASE.perche, 429)
        try:
            url = await asyncio.to_thread(media.salva_media, user, tipo or "application/octet-stream", dati)
        except argini.TroppoGrande as exc:   # tanti file grandi da salvare insieme: non e' toccato a lui in tempo
            raise ErroreAllegati(str(exc) if temporanee.ADESSO.get() else argini.TROPPI_FILE, 503) from exc
        return {"nome": nome, "tipo": tipo, "url": url, "dati": dati, "chiave": None, "peso": len(dati), "ridotta": ridotta}

    try:
        # Tutte insieme (in ordine): 20 foto grandi si riducono in parallelo invece che una dopo l'altra.
        voci += await asyncio.gather(*(salva(n, t, d) for n, t, d in letti_form))
        for r in riferimenti:
            url = str(r.get("url") or "")
            nome = str(r.get("nome") or "file")[:200]
            indirizzi = media.indirizzi_in(url)
            if not indirizzi or not await asyncio.to_thread(media.proprietario_ok, indirizzi[0], user):
                raise ErroreAllegati(f"Non trovo «{nome}»: allegalo di nuovo.")
            url = indirizzi[0]
            tipo = media.tipo_di(url)
            chiave = media.chiave_di(url)
            if chiave:
                info = await asyncio.to_thread(archivio.info, chiave)
                if not info:
                    raise ErroreAllegati(f"«{nome}» non è arrivato del tutto: allegalo di nuovo.")
                massimo = piani.peso_massimo(regola, piani.genere_allegato(tipo, nome))
                if info["peso"] > massimo:
                    with contextlib.suppress(Exception):
                        await asyncio.to_thread(media.elimina_media, user, [url])
                    raise ErroreAllegati(f"«{nome}» pesa {piani.peso_leggibile(info['peso'])}: il tuo piano arriva a "
                                         f"{piani.peso_leggibile(massimo)}.")
                voci.append({"nome": nome, "tipo": tipo, "url": url, "dati": None, "chiave": chiave, "peso": info["peso"]})
            else:
                try:
                    trovato = await asyncio.to_thread(media.apri_media, url.rsplit("/", 1)[-1], user)
                except argini.TroppoGrande as exc:
                    raise ErroreAllegati(f"«{nome}» {exc}", 503) from exc
                if not trovato:
                    raise ErroreAllegati(f"«{nome}» non c'è più: allegalo di nuovo.")
                voci.append({"nome": nome, "tipo": trovato[0] or tipo, "url": url, "dati": None, "chiave": None,
                             "peso": trovato[1].peso})
                aperti.append((voci[-1], trovato[1]))
        if aperti:  # in memoria solo adesso, che si sa quanto pesano tutti insieme
            posto = argini.carico(sum(f.peso for _, f in aperti), user)
            if posto is None:
                raise ErroreAllegati(argini.TROPPI_FILE, 503)
            for voce, f in aperti:
                voce["dati"], voce["posto"] = await asyncio.to_thread(lambda f=f: b"".join(f.pezzi())), posto
    except Exception:
        await asyncio.to_thread(piani.restituisci_allegati, user, contati)
        raise
    return voci, contati


def _nota_scansione(nome: str, url: str, pagine: int) -> str:
    """Cosa dire a Jack di un PDF fatto di sole immagini (per l'utente parla poi Jack)."""
    if pagine:
        quali = "la sua prima pagina" if pagine == 1 else f"le sue prime {pagine} pagine"
        return (f"(Il PDF allegato «{nome}» ({url}) è una scansione: non ha testo da estrarre. Tra le immagini di "
                f"questo messaggio c'è {quali}: leggi da lì. Se il documento è più lungo, "
                "di' all'utente che hai visto solo l'inizio e che può mandarti le altre pagine come foto.)")
    return (f"(Il PDF allegato «{nome}» ({url}) è fatto di sole immagini o disegni (una scansione, appunti scritti a "
            "mano): non ha testo da estrarre, e le sue pagine qui non le vedi. Dillo all'utente con parole semplici e "
            "proponigli di mandarti le pagine come foto: va bene anche una schermata.)")


# I formati di Office di prima del 2007 (e quelli di altri programmi): Jack non li apre, ma lo dice chiaro.
_FORMATI_VECCHI = {".doc": "Word (.docx)", ".rtf": "Word (.docx)", ".odt": "Word (.docx)", ".pages": "Word (.docx)",
                   ".xls": "Excel (.xlsx)", ".ods": "Excel (.xlsx)", ".numbers": "Excel (.xlsx)",
                   ".ppt": "PowerPoint (.pptx)", ".pps": "PowerPoint (.pptx)", ".odp": "PowerPoint (.pptx)"}


def _nota_non_letto(nome: str) -> str:
    """Cosa dire a Jack di un file che non sa aprire: per i formati vecchi, come farselo rimandare."""
    nuovo = _FORMATI_VECCHI.get(Path(nome or "").suffix.lower())
    if nuovo:
        return (f"(L'utente ha allegato «{nome}»: è in un formato che non sai aprire. Dillo con parole semplici e "
                f"proponigli di salvarlo come {nuovo} o come PDF e di rimandartelo.)")
    return f"(L'utente ha allegato un file di tipo non riconosciuto: {nome})"


async def leggi(user: str, files: list, riferimenti: list[dict], stato=lambda testo: None, domanda: str = "",
                trascritto=None) -> Letti:
    """Tutti gli allegati di un messaggio, pronti per Jack. ErroreAllegati (messaggio per l'utente) se no.
    trascritto(nome, testo): il testo di ogni audio capito (anche quello gia' salvato), per la pagina: il tasto
    «Trascrizione» sotto il vocale. Il nome e' quello del marcatore ![nome](…), lo stesso della bolla."""
    if not files and not riferimenti:  # quasi tutti i messaggi: niente da controllare ne' da leggere
        return Letti()
    archivio_on = media.archivio_attivo() and not temporanee.ADESSO.get()
    # Piano e limiti leggono il database: in un thread (prima nel ciclo principale, a ogni messaggio, anche senza
    # allegati: con 150 persone insieme fermava tutti per mezzo secondo alla volta, prova di carico del 21/12).
    piano, regola = await asyncio.to_thread(piani.regole_allegati, user, archivio_on)
    if len(files) + len(riferimenti) > regola["per_messaggio"]:
        raise ErroreAllegati(f"In un messaggio puoi allegare fino a {regola['per_messaggio']} file con il piano "
                             f"{piani.NOMI[piano]}.")
    voci, contati = await _ricevi(user, files, riferimenti, regola, archivio_on)
    letti, contare = Letti(contati=contati), accanto_agli_allegati.servono(domanda)
    generi = [piani.genere_allegato(v["tipo"], v["nome"]) for v in voci]
    con_testo = sum(1 for v, g in zip(voci, generi) if g in ("video", "audio") or attachments.e_documento(v["tipo"]))
    quanti = max(6000, regola["leggi_subito"] // max(1, con_testo))
    # Le pagine dei PDF scansionati si guardano come foto: insieme alle foto dell'utente restano entro quelle che
    # il modello vede una per una (oltre si uniscono in fogli piccoli, e una pagina scritta non si leggerebbe).
    posto_pagine = immagini.MAX_IMMAGINI - generi.count("foto")
    try:
        with tempfile.TemporaryDirectory() as cartella:
            for i, (v, genere) in enumerate(zip(voci, generi)):
                nome, url = v["nome"], v["url"]
                letti.marcatori.append(f"![{nome_marcatore(nome)}]({url})")
                if genere == "foto":
                    dati = v["dati"] if v["dati"] is not None else await asyncio.to_thread(archivio.scarica, v["chiave"])
                    if dati and v.get("ridotta"):
                        letti.foto.append((dati, v["tipo"]))  # gia' ridotta appena arrivata
                    elif dati:
                        letti.foto.append(await argini.in_corsia("foto", immagini.riduci, dati, v["tipo"]))
                elif genere == "video":
                    if letti.video_frames is not None:
                        letti.pezzi.append(f"(Altro video allegato: «{nome}» ({url}). Non l'hai guardato perché c'è già "
                                           "un video in questo messaggio: se serve, chiedi di rimandarlo da solo.)")
                        continue
                    stato(f"Guardo il video «{nome}»…")
                    sorgente = v["dati"] if v["dati"] is not None else await _sorgente_media(v, cartella)
                    analisi = await attachments.analizza_video(sorgente, nome, regola["video_minuti"] * 60)
                    letti.video_frames = analisi["frames"]
                    if analisi["trascrizione"]:
                        await _salva_testo(user, url, analisi["trascrizione"])
                        letti.pezzi.append(blocco("Trascrizione dell'audio del video", nome, url,
                                                  analisi["trascrizione"], quanti, analisi["nota"]))
                    elif analisi["nota"]:
                        letti.pezzi.append(f"(Sul video «{nome}»: {analisi['nota']})")
                    if suoni.serve_ascoltare(domanda):
                        stato(f"Ascolto i suoni del video «{nome}»…")
                        descrizione = await suoni.descrivi(sorgente, domanda)
                        if descrizione:
                            letti.pezzi.append(suoni.per_jack(nome, descrizione))
                elif genere == "audio":
                    # Un audio gia' mandato e trascritto («Rigenera», «Modifica», una chat riaperta): il testo e' salvato
                    # accanto al file. Prima si rifaceva tutto (ffmpeg e trascrizione): 2-5 secondi e quota spesi di nuovo.
                    salvato = None
                    if v["dati"] is None:
                        try:
                            salvato = await asyncio.to_thread(media.leggi_testo, url)
                        except Exception:  # noqa: BLE001 - senza, si trascrive come sempre
                            salvato = None
                    if salvato and salvato.strip():
                        letti.pezzi.append(blocco("Trascrizione dell'audio allegato", nome, url, salvato, quanti, ""))
                        if trascritto:
                            with contextlib.suppress(Exception):  # e' solo per la pagina: non ferma la risposta
                                trascritto(nome_marcatore(nome), salvato)
                        if suoni.serve_ascoltare(domanda):  # solo se la domanda nuova parla di suoni
                            stato(f"Ascolto i suoni di «{nome}»…")
                            descrizione = await suoni.descrivi(await _sorgente_media(v, cartella), domanda)
                            if descrizione:
                                letti.pezzi.append(suoni.per_jack(nome, descrizione))
                        continue
                    stato(f"Ascolto «{nome}»…")
                    sorgente = await (_su_disco(v, cartella) if v["dati"] is not None else _sorgente_media(v, cartella))
                    massimo = regola["audio_minuti"] * 60
                    try:
                        totale = await argini.in_corsia("filmati", attachments.durata, sorgente)
                    except attachments.AttachmentError:
                        totale = 0
                    sotto = Path(cartella) / f"audio{i}"
                    sotto.mkdir()
                    testo, nota = await attachments.trascrivi_lungo(sorgente, int(min(totale or massimo, massimo)) + 1, str(sotto))
                    if totale > massimo + 2:
                        nota = (f"L'audio dura {attachments.tempo_leggibile(totale)}: con il piano dell'utente ascolti i "
                                f"primi {regola['audio_minuti']} minuti. Dillo. " + nota).strip()
                    descrizione = ""
                    # Nessuna parola = solo suoni (prima un audio senza parole non si ascoltava). Se invece non si e'
                    # riusciti a trascriverlo non si sa cosa contiene: niente ascolto dei suoni.
                    parole = testo if testo is not None else (None if attachments.NOTA_NON_ASCOLTATO in nota else "")
                    if suoni.serve_ascoltare(domanda, parole, totale):
                        stato(f"Ascolto i suoni di «{nome}»…")
                        descrizione = await suoni.descrivi(sorgente, domanda)
                        if descrizione:
                            letti.pezzi.append(suoni.per_jack(nome, descrizione))
                    if not testo:
                        if not descrizione:
                            # Se non si e' riusciti ad ascoltarlo non e' detto che sia muto: Jack non deve dirlo.
                            motivo = ("" if attachments.NOTA_NON_ASCOLTATO in nota
                                      else "non ci sono parole da trascrivere. ")
                            letti.pezzi.append(f"(Audio allegato «{nome}» ({url}): {motivo}{nota})".strip())
                        continue
                    await _salva_testo(user, url, testo)
                    if trascritto:
                        with contextlib.suppress(Exception):  # e' solo per la pagina: non ferma la risposta
                            trascritto(nome_marcatore(nome), testo)
                    letti.pezzi.append(blocco("Trascrizione dell'audio allegato", nome, url, testo, quanti, nota))
                elif attachments.e_documento(v["tipo"]):
                    stato(f"Leggo «{nome}»…")
                    if v["dati"] is not None:
                        sorgente = v["dati"]
                    elif v["tipo"].startswith("text/"):
                        sorgente = await asyncio.to_thread(archivio.scarica, v["chiave"], attachments.TESTO_MASSIMO * 2) or b""
                    else:
                        sorgente = await _su_disco(v, cartella)
                    try:
                        testo, nota = await argini.in_corsia("documenti", attachments.estrai_testo, sorgente, v["tipo"])
                    except attachments.PdfSenzaTesto:
                        # Una scansione non fa fallire il messaggio: le prime pagine si guardano come foto
                        # (se le foto dell'utente riempiono gia' il posto, non si peggiorano: Jack lo dice).
                        quante = min(attachments.PAGINE_SCANSIONE, posto_pagine)
                        pagine = []
                        if quante > 0:
                            stato(f"Guardo le pagine di «{nome}»…")
                            pagine = await argini.in_corsia("documenti", attachments.immagini_pdf, sorgente, quante)
                        for dati_pagina, tipo_pagina in pagine:
                            letti.foto.append(await argini.in_corsia("foto", immagini.riduci, dati_pagina, tipo_pagina))
                        posto_pagine -= len(pagine)
                        letti.pezzi.append(_nota_scansione(nome, url, len(pagine)))
                        continue
                    await _salva_testo(user, url, testo)
                    letti.pezzi.append(blocco("Contenuto del file allegato", nome, url, testo, quanti, nota))
                    if contare:   # «quanto ho speso a novembre?»: il conto lo fa il programma (1/1/2027)
                        letti.documenti.append(await asyncio.to_thread(_da_contare, nome, testo, sorgente, nota))
                else:
                    letti.pezzi.append(_nota_non_letto(nome))
    except (attachments.AttachmentError, argini.TroppoGrande) as exc:
        await asyncio.to_thread(piani.restituisci_allegati, user, contati)
        raise ErroreAllegati(f"«{nome}» {exc}" if isinstance(exc, argini.TroppoGrande) else str(exc)) from exc
    except archivio.ErroreArchivio as exc:
        await asyncio.to_thread(piani.restituisci_allegati, user, contati)
        log.warning("Allegati: archivio non raggiungibile: %s", exc)
        raise ErroreAllegati("Non riesco a prendere gli allegati dall'archivio in questo momento: riprova tra poco.", 503) from exc
    return letti


# ---------------------------------------------------------------- lo strumento leggi_allegato
def leggi_parte(user: str, url: str, parte: int = 1, cerca: str = "", quante: int = 1) -> str:
    """Per lo strumento leggi_allegato: una parte del testo salvato di un allegato, o i punti dove compare
    una parola. Il risultato e' per Jack. quante: parti di fila in una volta sola (i modelli che reggono un milione
    di token leggono un libro in due o tre volte invece che in venti); i numeri delle parti restano gli stessi."""
    indirizzi = media.indirizzi_in(url)
    if not indirizzi or not media.proprietario_ok(indirizzi[0], user):
        return "Non trovo questo allegato tra quelli dell'utente: controlla l'indirizzo /media/… nel messaggio."
    try:
        testo = media.leggi_testo(indirizzi[0])
    except Exception:  # noqa: BLE001
        testo = None
    if not testo:
        return ("Di questo allegato non ho il testo salvato (è una foto, o è stato allegato prima che Jack salvasse il "
                "testo, o è un video del piano Gratis già cancellato): chiedi all'utente di allegarlo di nuovo.")
    totale = max(1, -(-len(testo) // PARTE))
    if cerca.strip():
        parola = cerca.strip().lower()
        basso = testo.lower()
        trovati, inizio = [], 0
        while len(trovati) < 15:
            pos = basso.find(parola, inizio)
            if pos < 0:
                break
            trovati.append(f"- parte {pos // PARTE + 1}: …{testo[max(0, pos - 300):pos + 300]}…")
            inizio = pos + len(parola)
        if not trovati:
            return f"«{cerca}» non compare nel file ({numero(len(testo))} caratteri, {totale} parti)."
        return f"«{cerca}» compare qui (prime {len(trovati)} volte, il file ha {totale} parti):\n" + "\n".join(trovati)
    parte = max(1, min(int(parte or 1), totale))
    ultima = max(parte, min(totale, parte + max(1, int(quante or 1)) - 1))
    pezzo = testo[(parte - 1) * PARTE: ultima * PARTE]
    seguito = f" Per continuare: parte={ultima + 1}." if ultima < totale else " È la fine del file."
    quali = f"Parte {parte}" if ultima == parte else f"Parti da {parte} a {ultima}"
    return f"{quali} di {totale} del file.{seguito}\n\n{pezzo}"
