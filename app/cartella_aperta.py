"""Una cartella aperta in una finestra, e quello che si cercava sullo schermo mentre stava fra i file (26/12/2026).

Provando Jack con un'AI vera: «mi servono i cartellini, quelli gia' fatti sono in Cartellini». L'AI ha cercato «Cartellini» fra le icone del desktop, e non c'era: e' una cartella dei Documenti. Poi l'ha
aperta in una finestra, e con trenta voci di Esplora file davanti ha provato a scriverci i file cliccando «New»: trenta chiamate, e nemmeno un cartellino. Qui:
- coi_file(): aperta una cartella, davanti non ci sono piu' i pulsanti della finestra ma i file che ci stanno dentro, con lo strumento per lavorarci;
- fra_i_file(): quello che sul desktop non c'e' si cerca subito fra i file dell'utente, se ne ha parlato lui.
Solo letture. Gira sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_APERTO = re.compile(r"Aperto ([^\n()«»]{2,200}) \(((?:[A-Za-z]:\\|/)[^\n]{0,400}?)\)\.(?=\s|\Z)")
_UN_FILE = re.compile(r"(?i)\.(?=[a-z0-9]{1,5}$)[a-z0-9]*[a-z][a-z0-9]*$")
_LA_FINESTRA = re.compile(r"\n\nAdesso, finestra «[^\n]*(?:\n[^\n]+)*+")
_CON_LA_FINESTRA = re.compile(r"(?i)\besplora (?:file|risorse)\b|\bexplorer\b|\bfinder\b|\btrascin|\bdrag\b|\btasto destro\b|\bright[- ]click|\bfinestr[ae]\b|\bwindows?\b")
_DI_CARTELLE = r"File Explorer|Esplora file|Explorateur de fichiers|Explorador de archivos|Datei-Explorer|Explorador de (?:Arquivos|Ficheiros)"
_DESKTOP = re.compile(rf"Errore: In «(?:|Program Manager|Desktop|Scrivania|Finder|Bureau|Escritorio|[^»\n]{{0,160}} [-–—] (?:{_DI_CARTELLE}))» non c'e' niente con «")
_NIENTE = ("Errore", "NON ", "Jack su", "FERMATO", "PAUSA", "L'utente NON")


async def coi_file(esito: str, chiesto, guarda) -> str:
    """L'esito di pc_apri. guarda(argomenti): pc_file_leggi."""
    m = _APERTO.match(esito)
    if not m or _UN_FILE.search(m[1].strip()) or _CON_LA_FINESTRA.search(str(chiesto or "")):
        return esito
    dentro = await guarda({"azione": "elenca", "cartella": m[1].strip()})
    if dentro.startswith(_NIENTE):
        return esito
    return (f"{_LA_FINESTRA.sub('', esito, count=1).rstrip()}\n\n{dentro.rstrip()}\nPer leggere, scrivere, spostare o rinominare quello che sta qui dentro non serve la finestra: pc_file_leggi e pc_file_cambia, con "
            f"«cartella»: «{m[1].strip()}». Se l'utente voleva solo vederla aperta, e' gia' fatto.")


async def fra_i_file(esito: str, cercato, intera, guarda) -> str:
    """Da aggiungere all'esito di pc_elementi con «cerca», quando davanti c'e' il desktop. "" = niente."""
    parola = " ".join(re.findall(r"\w+", liscio(str(cercato or ""))))
    detto = " ".join(re.findall(r"\w+", liscio(str(intera or ""))))
    if not _DESKTOP.match(esito) or len(parola) < 3 or f" {parola} " not in f" {detto} ":
        return ""
    trovati = await guarda({"azione": "cerca", "cerca": str(cercato).strip()})
    if trovati.startswith(_NIENTE) or "Nessun file con «" in trovati[:200]:
        return ""
    return f"\n\nMa non e' una cosa dello schermo: sta fra i file dell'utente. L'ho cercata io:\n{trovati.strip()[:1500]}"
