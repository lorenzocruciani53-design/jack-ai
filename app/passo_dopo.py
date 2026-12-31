"""Il passo dopo un lavoro finito: Jack non chiude nel vuoto, propone la cosa che servirebbe adesso e basta un tocco.

23/12/2026: «ha finito di farlo e dopo non mi viene più niente. Magari Jack gli potrebbe proporre una cosa... in modo
preciso, lo spiega... poi ci sta il pulsante... tutto Jack in generale».
La proposta migliore la scrive l'AI che ha fatto il lavoro, coi dati di quel lavoro (formato.INTERATTIVI). Qui ci sono:
- i disegni in Paint (disegni_chat.py): la proposta la scrive sempre il codice, che sa nomi e cartella veri;
- la rete: se l'AI ha creato un file o un'immagine e ha chiuso senza proporre niente, una proposta gia' pronta per quel tipo di
  lavoro. Mai due volte la stessa nella chat, mai se l'AI ha gia' fatto una domanda o messo dei pulsanti, mai a voce."""
from __future__ import annotations

import re

from . import disegni_chat

NO = "No, va bene così"
# Tipo di lavoro -> (perche' conviene, la domanda, il «sì», l'alternativa). Solo cose che Jack fa davvero in chat.
_PROPOSTE = {
    "pptx": ("Se devi presentarla a voce, posso scriverti cosa dire per ogni diapositiva, con i minuti da dedicare a ognuna.",
             "Ti preparo anche il discorso?", "Sì, scrivi cosa dire per ogni diapositiva", "Prima cambia qualcosa nelle diapositive"),
    "docx": ("Posso farne anche una copia in PDF: si apre uguale su ogni telefono e computer, e chi la riceve non la modifica per sbaglio.",
             "Faccio anche il PDF?", "Sì, fammi anche il PDF", "Prima rendilo più breve"),
    "xlsx": ("Posso scriverti in cinque righe cosa dicono i numeri, da leggere al volo o da mandare a chi non apre il foglio.",
             "Ti riassumo i numeri?", "Sì, riassumi i numeri", "Prima cambia qualcosa nel foglio"),
    "pdf": ("Se pensi di doverlo ritoccare, posso farne anche una versione Word: il testo resta lo stesso, ma lo puoi cambiare tu.",
            "Faccio anche il Word?", "Sì, fammi anche il Word", "Prima rendilo più breve"),
    "immagine": ("Posso farne una versione verticale, della misura giusta per lo sfondo del telefono o per le storie.",
                 "La faccio anche verticale?", "Sì, fai anche l'immagine verticale", "Fai un'immagine diversa"),
    "ricerca": ("Posso metterla in un documento Word ordinato, con i titoli e le fonti in fondo, da tenere o da mandare a qualcuno.",
                "La metto in un documento?", "Sì, mettila in Word", "Riassumila in cinque punti"),
}
_IMMAGINI = ("png", "jpg", "jpeg", "webp")
# «Non ho trovato il contratto»: dopo un lavoro andato a vuoto «La metto in un documento?» suona come una presa in giro (24/12/2026).
_A_VUOTO = re.compile(r"(?i)\bnon\s+(?:sono\s+(?:\w+\s+){0,2}?(?:riuscit|stat[oa]\s+in\s+grado)|ho\s+(?:\w+\s+){0,2}?(?:trovat|potut)|riesco|posso|è\s+(?:stato\s+)?possibile|risult|c['’]è|ci\s+sono)|"
                      r"\bnessun\w*\s+(?:risultat|informazion|dat[oi]\b|cors|font|traccia)")
_PULSANTI = re.compile(r"```(?:scelta|scelte|opzioni|suggeriment\w*|seguito|quiz|opera)")
_MEDIA = re.compile(r"!\[media\]\([^)]*\)|\[📎[^\]]*\]\([^)]*\)")
_CODA = re.compile(r"\n*(```(?:scelta|scelte|opzioni)[^\n]*\n(?:(?!```).)*```)\s*\Z", re.S)


def ha_pulsanti(testo: str) -> bool:
    return bool(_PULSANTI.search(testo))


def italiano(prefs: dict | None) -> bool:
    prefs = prefs or {}
    return prefs.get("lingua") in (None, "", "it") and prefs.get("lingua_app") in (None, "", "it")


def _lavoro(stato: dict) -> str:
    """Che lavoro ha finito Jack in questa risposta, tra quelli con una proposta pronta."""
    for percorso in reversed(stato.get("media") or []):
        estensione = str(percorso).split("?")[0].rsplit(".", 1)[-1].lower()
        if estensione in _PROPOSTE:
            return estensione
    # «NON CERCATO», «NON CLICCATO»: lo strumento ha risposto, ma il lavoro non c'e' stato.
    riusciti = " ".join(d for d, ok, esito in getattr(stato.get("quaderno"), "passi", None) or [] if ok and not str(esito).startswith("NON "))
    if re.search(r"\bgenera_immagine\(", riusciti) and any(
            str(p).split("?")[0].rsplit(".", 1)[-1].lower() in _IMMAGINI for p in stato.get("media") or []):
        return "immagine"
    # In un lavoro fatto col computer la ricerca era solo un passaggio: la risposta non e' lei.
    return "ricerca" if stato.get("fonti") and not stato.get("sul_pc") and re.search(r"\bricerca_approfondita\(", riusciti) else ""


def con_i_media(testo: str, pezzi: str) -> str:
    """Le foto e i file vanno prima dei pulsanti: la domanda resta l'ultima cosa che si legge."""
    if not pezzi:
        return testo
    coda = _CODA.search(testo)
    return testo[:coda.start()] + pezzi + "\n\n" + coda.group(1) if coda else testo + pezzi


def aggiungi(stato: dict, testo: str) -> str:
    """La risposta finita, con la proposta in fondo quando serve."""
    if not stato.get("pulsanti") or not italiano(stato.get("prefs")):
        return testo
    if stato.get("disegni_fatti"):
        return disegni_chat.con_proposta(stato, testo)
    if stato.get("file_suoi"):   # i suoi PDF uniti o le sue foto: «Faccio anche il Word?» e «Rendilo più breve» non c'entrano (31/12/2026)
        return testo
    lavoro = _lavoro(stato)
    scritto = _MEDIA.sub("", testo).strip()
    if not lavoro or _PULSANTI.search(testo) or scritto.endswith("?") or len(scritto) < (500 if lavoro == "ricerca" else 8) or (
            lavoro == "ricerca" and _A_VUOTO.search(scritto[:300])):
        return testo
    perche, domanda, si, altra = _PROPOSTE[lavoro]
    if any(domanda in m["content"] for m in stato.get("messages") or [] if m.get("role") == "assistant" and isinstance(m.get("content"), str)):
        return testo   # gia' proposto in questa chat
    return f"{testo.rstrip()}\n\n{perche}\n\n```scelta\n{domanda}\n- {si}\n- {altra}\n- {NO}\n```"
