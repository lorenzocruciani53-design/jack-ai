"""Quello che un'AI scrive per se' e finisce nella risposta (22/12/2026).

Nel primo esame di Jack, al posto della risposta, si leggeva <|tool_call>call:{query: "prezzo biglietto…"}<tool_call|>: ogni tanto
le AI gratuite chiamano uno strumento scrivendolo nel testo, ognuna nel suo formato, e il servizio che le ospita non se ne
accorge. Qui:
- quel testo non si mostra mai, nemmeno mentre arriva a pezzi;
- se si riesce a leggere, la chiamata parte davvero, come se l'AI l'avesse fatta bene; se no «rotta» e' vero, e chi chiama fa
  riprovare. Se manca il nome dello strumento si indovina solo tra quelli che guardano e basta: mai un'azione;
- si toglie anche il ragionamento a voce alta in cima alla risposta («L'utente è vegetariano, proporrei…»);
- e le scuse a un controllo di Jack, che l'utente non ha mai visto («Hai ragione, mi scuso. Ho solo scritto…», 24/12/2026);
- a chi legge si da' del tu: «Il contratto è aperto. L'utente può leggerlo sul PC» diventa «Puoi leggerlo sul PC»;
- le chiamate scritte in un modo tutto loro («funzione: … parametri: …») le legge chiamate_scritte.py: partono, o si rifanno, ma in chat
  non arrivano mai;
- via anche le istruzioni che l'app da' a Jack insieme a un risultato, se le ricopia all'utente («Non scrivere link.»);
- e gli appunti in inglese che la riserva piu' piccola ogni tanto lascia davanti alla risposta, in una chat in italiano
  («The son is 22, so… Let's produce final answer. Sì, è ancora…», terzo giro d'esame, 24/12/2026);
- e chi ragiona sulla forma da dare alla risposta con le parole delle istruzioni (formato.comincia_dal_modulo).

Dentro un blocco di codice, o quando chi scrive parla proprio di queste cose, non si tocca niente."""
from __future__ import annotations

import ast
import json
import re
import secrets
import unicodedata

from . import chiamate_scritte, formato, strumento_giusto

# Come comincia una chiamata scritta nel testo, in tutti i formati delle AI che usa Jack (e dei loro parenti).
INIZI = ("<function_calls>", "<tool_call>", "<|tool_call>", "<|tool_call|>", "<|tool_calls", "<tool_calls>", "<|tool_call_start|>", "<function=", "<function_call>",
         "<|function_call", "<start_function_call>", "<invoke name=", "[TOOL_CALLS]", "<|python_tag|>", "<|channel|>commentary", "to=functions.",
         "<｜tool", "```tool_code", "```tool_call")
_INIZIO = re.compile("|".join(re.escape(i) for i in sorted(INIZI, key=len, reverse=True)))
_PIU_LUNGO = max(map(len, INIZI))
# Con la chiamata senza nome («call:{query: …}»): il primo di questi a cui vanno bene gli argomenti. Guardano soltanto.
_SE_MANCA_IL_NOME = ("ricerca_web", "leggi_pagina_web", "meteo", "calcola", "prezzo_finanziario", "leggi_allegato")
_ALTRI_NOMI = {n: "ricerca_web" for n in ("web_search", "search", "google_search", "search_web", "browser.search", "cerca_web", "cerca_sul_web", "google")}
_MASSIMO = 8   # chiamate in una volta

_INVENTA_IL_RISULTATO = re.compile(r"<\|?tool_response|<｜tool▁output")   # si risponde da sola, invece di aspettare lo strumento

_APRE_CON_L_UTENTE = re.compile(r"\s*(?:L['’]utente|The user)\s")
# Chi ragiona a voce alta parla di se': «dovrei», «propongo». «L'utente chiede un rimborso» da solo e' un riassunto, e resta.
_FA_UN_PIANO = re.compile(r"(?i)\b(?:devo|dovrei|posso|potrei|(?:prop[oe]n|prepar|spieg|rispond|offr|us|cerc|cucin|scriv|chied|proced)(?:o|go|ho)|"
                          r"\w{2,}(?:erò|irò|arò|erei|irei|arei|rrei|rrò)|I (?:should|need|will|can|must)|I['’]ll|let me|we (?:need|should))\b")

# «L'utente vuole le dosi per quattro pizze.», e poi la risposta: e' la domanda ricopiata per se'. Se pero' gli hanno chiesto un riassunto, resta.
_L_UTENTE_VUOLE = re.compile(r"[\s*_>#]{0,9}(?:L['’]utente (?:mi |ci |ora |adesso )?(?:vuole|vorrebbe|chiede|domanda|cerca|desidera|ha chiesto|ha bisogno|sta (?:chiedendo|cercando))|The user (?:wants|asks|asked|needs|is (?:asking|looking)))\b")
_CHIEDE_UN_RIASSUNTO = re.compile(r"(?i)\b(?:riassu\w+|sintes\w+|sintetizz\w+|di (?:che|cosa) parla|(?:che )?cosa (?:dice|chiede|vuole)|summar\w+)\b")

_INGLESE = re.compile(r"(?i)\b(?:the|is|are|and|need|user|should|of|for|that|this|we|they|he|she|answer|question|not|with|must|but|will|can|let|from|which|have|has|also|manual|says|then|explanation|maybe|provide|include)\b")
_ITALIANO = re.compile(r"(?i)\b(?:il|lo|la|gli|le|di|che|per|con|una|un|non|si|sono|del|della|dei|nel|al|alla|come|se|più|è|e|o|ma|sì|da|ti|tuo|tua|puoi|ho|hai|ha|ecco|certo|ciao|quando|quanto)\b")
# Parla di come rispondere: e' un appunto, non la mail in inglese che qualcuno ha chiesto.
_COME_RISPONDERE = re.compile(r"(?i)\bthe user\b|\b(?:we|I) (?:need|have|should|must|can|will)(?: to)? (?:respond|answer|format|say|state|mention|correct|follow|produce|craft|not mention|provide|give)\b|"
                              r"\b(?:direct|final) answer\b|\bso (?:the )?answer\b|\blet(?:'s|’s| me) (?:produce|write|answer|craft|format|think)\b|\bthe (?:manual|format|instructions?) (?:says?|also|is|are|requires?)\b|\bguidelines\b")
_VUOLE_L_INGLESE = re.compile(r"(?i)\b(?:ingles\w*|english|tradu\w+|translat\w+|american\w*|londra|london)\b")


def _senza_note(testo: str) -> str:
    """Le parole di chi scrive, senza le note dell'app che seguono tra parentesi quadre."""
    return re.split(r"\n\n\[(?=[A-ZÀ-Ý])", testo, maxsplit=1)[0]


def _dopo_gli_appunti(testo: str) -> str:
    """La risposta che viene dopo gli appunti in inglese: quello che c'e' dopo l'ultima frase in inglese. "" se non c'e'."""
    frasi = re.split(r"(?<=[.!?:;])(?=\s|[A-ZÀ-Ý«*#])|(?<=\n)", testo)
    ultima = -1
    for n, f in enumerate(frasi):
        e, i = len(_INGLESE.findall(f)), len(_ITALIANO.findall(f))
        if e >= 2 and e > i or e and not i:
            ultima = n
    coda = "".join(frasi[ultima + 1:]).strip()
    return coda if len(coda) >= 15 and _ITALIANO.search(coda) else ""


# ---- le scuse a chi non ha detto niente
CONTROLLO = "(Controllo automatico di Jack"
_SCUSE = re.compile(r"(?i)^[\W_]*(?:(?:il\s+controllo\s+|la\s+nota\s+)?(?:hai|ha)\s+(?:\w+mente\s+)?ragione(?:\s+su\s+(?:un|questo|quel|\w+)\s+punt[oi]\s*:[^.!?\n]*)?|ho\s+(?:scritto|messo|dato|riportato)\s+(?:una|un|delle|dei|due|alcun\w+)\s+(?:cifr\w|numer\w|prezz\w|dat[oaie]|orari\w?)\s+che\s+non\b[^.!?\n]*|ho\s+(?:ri)?(?:verificato|controllato|corretto)\s+(?:e\s+(?:corretto|verificato|sistemato)\s+)?(?:tutto|i\s+fatti|la\s+risposta)(?=\s*[.!:]\s*(?:\S|\Z))|(?:ti\s+|vi\s+)?chiedo\s+scusa|mi\s+scuso|scusa(?:mi|te|temi)?(?=\s*[,.!:;]|\s+(?:per|se)\b)|"
                    r"ho\s+(?:ri)?controllato\s+(?:di\s+nuovo|ancora(?:\s+una\s+volta)?|meglio|un['’]altra\s+volta)(?=\s*[.!:])|"
                    r"mi\s+dispiace(?=\s+(?:per|di\s+(?:aver|non\s+aver))\b)|errore\s+mio|(?:è\s+(?:stato\s+)?un\s+)?mio\s+errore|grazie\s+per\s+(?:la\s+(?:correzione|segnalazione|precisazione)|avermel[oa]\s+\w+)|"
                    r"you(?:['’]re|\s+are)\s+(?:\w+ly\s+)?right|(?:my\s+)?apologies|i\s+apologi[sz]e|i['’]m\s+sorry(?=\s+for\b)|sorry(?=\s*[,.!]|\s+for\b))"
                    r"(?:\s+(?:per|di|se|for|about)\b[^.!?,:;\n]*)?\s*[,.!:;–—-]*\s*(?:e\s+(?=(?:mi|ti|chiedo)\b))?")
_SI_CORREGGE = re.compile(r"(?i)\b(?:ho\s+(?:solo|soltanto)\s+(?:scritto|detto|risposto)|non\s+(?:ho\s+(?:usato|chiamato)\s+(?:gli\s+|nessuno\s+|alcuno?\s+)?strument\w*|invento\b)|come\s+avrei\s+dovuto|avrei\s+dovuto|"
                          r"(?:risposta|messaggio|frase)\s+(?:precedente|di\s+prima)|ho\s+sbagliato|nessuno\s+strumento)|^\W*ecco\s+(?:la\s+verit\w*|la\s+situazione(?:\s+(?:reale|vera))?|come\s+stanno\s+le\s+cose)\W*$")
_SI_LAMENTA = re.compile(r"(?i)\b(?:non\s+(?:hai|l['’]hai|li\s+hai|le\s+hai|mi\s+hai|è|e'|va|funziona|era|erano|c['’]\w+|ho\s+chiesto|vedo|sembra)|sbagliat\w*|errat\w*|errore|ti\s+(?:avevo|ho)\s+(?:detto|chiesto)|"
                         r"avevo\s+(?:detto|chiesto)|bugi\w*|falso|ment\w*|ma\s+(?:cosa|che)|perch[eé]|didn['’]?t|wrong|not\s+(?:true|what|right))\b")


def senza_scuse(testo: str) -> str:
    """Via «Hai ragione, mi scuso. Non ho usato strumenti, ho solo scritto. Ecco la verità:»: resta quello che serve a chi legge. Solo in testa, e mai tutto."""
    if not isinstance(testo, str) or not _SCUSE.match(testo):
        return testo
    prima, a_capo, dopo = testo.strip().partition("\n\n")
    while (m := _SCUSE.match(prima)) and m.end():
        prima = prima[m.end():]
    frasi = [f for f in re.split(r"(?<=[.!?:…])\s+", prima) if f.strip()]
    while frasi and _SI_CORREGGE.search(frasi[0]):
        frasi.pop(0)
    prima = " ".join(frasi).strip()
    resto = "\n\n".join(x for x in (prima[:1].upper() + prima[1:], dopo.strip() if a_capo else "") if x)
    return resto if len(re.sub(r"\W", "", resto)) > 5 else testo


def _dopo_un_controllo(messages) -> bool:
    """L'ultima parola prima di questa risposta l'ha detta un controllo di Jack, e l'utente non si era lamentato di niente («non l'hai chiuso!»: li' «hai ragione» ci sta)."""
    sue = [m["content"] for m in messages or () if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str)]
    return bool(sue) and sue[-1].startswith(CONTROLLO) and not _SI_LAMENTA.search(next((t for t in reversed(sue) if not t.startswith(CONTROLLO)), "")[:1000])


_QUADERNO = re.compile(r"(?im)^[ \t]*[#*_>\-]*[ \t]*(?:riassunto|riepilogo|stato|situazione|summary)\b[^\n]{0,60}\b(?:quaderno|notebook)\b[^\n]{0,30}\n+|[ \t]*\((?:[^()\n]{0,80}\b)?quaderno(?: di lavoro)?\b[^()\n]{0,80}\)")
_OBIETTIVO = re.compile(r"(?i)^[\W_]*(?:l['’])?obiettivo\s+(?:è\s+)?(?:gi[àa]\s+)?(?:stato\s+)?(?:completat[oa]|raggiunt[oa])\s*[*_]*\s*[:.!,–—-]+\s*")
# «✓ hai già letto il prezzo: costa 6,50 €»: risponde al suo quaderno, che le cose fatte le segna cosi', e non a chi ha chiesto.
_GIA_FATTO = re.compile(r"(?i)[✓✔☑✅][*_ \t]*(?:l['’])?(?:hai|ho|abbiamo)\s+gi[àa]\s+\w+(?:\s+[^\s:.,;!?]+){0,6}\s*:\s*")
_SPUNTA = re.compile(r"(?m)(?:^|(?<=[.!?»\"”)]\s))[✓✔☑✅]\s*(?P<lettera>\w?)")
_FATTO = re.compile(r"^\W*(?:Done|Finished|Completed|All done)\s*[.!:]\s+")
_PAROLE_ITALIANE = re.compile(r"(?i)\b(?:il|lo|la|gli|le|è|sono|non|del|della|che|di|una?|adesso|ora)\b")


def senza_quaderno(testo: str, chiesto: str = "") -> str:
    """Il quaderno di lavoro e' un foglio di Jack: «Riassunto (dal quaderno di lavoro):», «L'obiettivo è completato:» a chi legge non dicono niente (24/12/2026)."""
    if "```" in testo or re.search(r"(?i)quaderno|obiettiv|notebook", chiesto):
        return testo
    fuori = _QUADERNO.sub("", testo)
    fuori = _OBIETTIVO.sub("", fuori, count=1)
    if _GIA_FATTO.search(fuori):
        fuori = _SPUNTA.sub(lambda m: m["lettera"].upper(), _GIA_FATTO.sub("✓ ", fuori))
    if (m := _FATTO.match(fuori)) and len(_PAROLE_ITALIANE.findall(fuori[m.end():][:200])) >= 2:
        fuori = "Fatto. " + fuori[m.end():]
    if fuori == testo:
        return testo
    fuori = fuori.strip()
    i = next((i for i, c in enumerate(fuori) if c.isalpha()), 0)
    return fuori[:i] + fuori[i:i + 1].upper() + fuori[i + 1:] if len(re.sub(r"\W", "", fuori)) > 5 else testo


# «**Azione eseguita:** `pc_clicca_elemento "2026/118"`», «L'ho verificato davvero con lo strumento, non ho inventato nulla», «Da pagare [cursore qui]»: come lavora Jack a chi legge non serve.
_ARNESE = re.compile(r"\bpc_[a-z]{3,20}(?:_[a-z]{2,20}){0,3}\b")
_COL_SUO_ARNESE = re.compile(r"(?i)\s{0,3}(?:,\s?)?\b(?:usando|utilizzando|con|tramite|attraverso|mediante|using|with|via)\s(?:(?:lo|il|the)\s)?(?:(?:strumento|comando|funzione|tool)\s)?[*`«]{0,3}pc_[a-z_]{3,40}[*`»]{0,3}|"
                             r"\s{0,3}\([*`]{0,3}pc_[a-z_]{3,40}[*`]{0,3}\)")
_SI_DIFENDE = re.compile(r"(?i)(?:non\s+(?:ho|mi\s+sono)\s+inventat|(?:verificat|controllat)\w{0,3}\s+(?:davvero\s+|veramente\s+)?(?:con|tramite|usando)\s+(?:lo|gli|uno|il\s+mio|i\s+miei)\s+strument)")
# «Noi strumenti hanno sovrascritto il file (con `azione=scrivi` e `sostituisci=true`)»: i dati della chiamata, e chi l'ha fatta (24/12/2026)
_COI_SUOI_DATI = re.compile(r"(?i)\s{0,3}\((?:con|usando|with|using)?\s{0,2}[`*«]{0,2}(?:azione|sostituisci|in_fondo|salva_in|mi_aspetto|porta_davanti|spiegazione)\s?[=:]\s?[^()\n]{1,120}\)")
_GLI_STRUMENTI = re.compile(r"(?i)\b(?:gli|noi|i\s+(?:miei|nostri))\s+strumenti\s+(?:hanno|ho|abbiamo)\s")
_DEFINITIVA = re.compile(r"(?i)\brisposta\s+(?:definitiva|finale|conclusiva|diretta|(?:per\s+l|all)['’]utente)\b[*_ \t]{0,6}:[*_ \t]{0,6}\n{0,3}|\bfinal\s+answer\b[*_ \t]{0,6}:[*_ \t]{0,6}\n{0,3}")


def senza_eco(testo: str, chiesto: str) -> str:
    """La domanda ripetuta parola per parola in testa alla risposta: chi l'ha scritta la sa gia' (24/12/2026)."""
    prima, _, resto = testo.strip().partition("\n")
    mia, sua = (re.sub(r"\W+", " ", t).strip().lower() for t in (prima[:2000], chiesto.strip().partition("\n")[0][:2000]))
    return resto.strip() if len(mia) >= 25 and mia == sua and len(resto.strip()) > 1 else testo


_TAPPA = "\n\n[Nota dell'app: tappe."   # da qui in poi non sono parole dell'utente: e' la nota che apre una tappa (tappe.py), e parla di strumenti


def _di_adesso(messages, chiesto: str) -> list[dict]:
    """Quello che e' successo dopo l'ultima richiesta."""
    messages = messages or []
    return next((messages[i + 1:] for i in range(len(messages) - 1, -1, -1) if messages[i].get("role") == "user" and isinstance(messages[i].get("content"), str)
                 and messages[i]["content"].split(_TAPPA, 1)[0] == chiesto), [])


def _usati(adesso: list[dict]) -> set[str]:
    return {(c.get("function") or {}).get("name") or "" for m in adesso for c in m.get("tool_calls") or () if isinstance(c, dict)}


def senza_arnesi(testo: str, chiesto: str = "", usati=()) -> str:
    """Via i nomi degli strumenti e i giuramenti. Se l'AI ha segnato lei la «Risposta definitiva» e prima raccontava i suoi gesti, resta quella."""
    if {"pc_file_cambia", "pc_foglio"} & set(usati) and len(testo) < 200 and "/" in (file := testo.strip(" \n\t*_`«»\".✓✔☑✅")) and re.search(r"\.\w{2,5}$", file) and not re.search(r"[\n:;,?!]|\s[a-zàèéìòù]{1,3}\s", file):
        return f"Fatto: **{file}**"   # ha risposto col nome del file e basta
    fuori = re.sub(r"[ \t]*\[cursore qui\]", "", testo)
    if "```" in fuori or re.search(r"(?i)\bpc_|strument", chiesto):
        return fuori
    if (m := _DEFINITIVA.search(fuori)) and _ARNESE.search(fuori[:m.start()]) and len(re.sub(r"\W", "", fuori[m.end():])) > 20:
        fuori = fuori[m.end():]
    # la riga che lo nomina va via; se nella stessa riga ci sono altre frasi, restano quelle
    restano = lambda r: " ".join(f for f in re.split(r"(?<=[.!?])\s", r) if not _ARNESE.search(f) and len(re.sub(r"\W", "", f)) > 8)  # noqa: E731
    righe = [x for r in _COL_SUO_ARNESE.sub("", fuori).split("\n") if (x := r if not _ARNESE.search(r) else restano(r)) or not r.strip()]
    sul_pc = any(str(u).startswith("pc_") for u in usati)
    via = lambda f: _SI_DIFENDE.search(f) or sul_pc and _GLI_STRUMENTI.search(f)  # noqa: E731
    righe = ["".join(f for f in re.split(r"(?<=[.!?])(?=\s)", r) if not via(f)).lstrip(" ") if via(r) else r for r in (_COI_SUOI_DATI.sub("", r) if sul_pc else r for r in righe)]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return fuori if len(re.sub(r"\W", "", fuori)) > 5 else testo


# «L'utente può leggerlo», detto a chi legge. Solo verbi che si voltano senza sbagliare: nella frase non ci devono essere «suo» o «si», che resterebbero in terza persona.
_DEL_TU = {"può": "puoi", "puo'": "puoi", "potrà": "potrai", "potrebbe": "potresti", "vuole": "vuoi", "voleva": "volevi", "vorrebbe": "vorresti", "deve": "devi", "dovrà": "dovrai",
           "dovrebbe": "dovresti", "ha": "hai", "aveva": "avevi", "avrà": "avrai", "trova": "trovi", "troverà": "troverai", "vede": "vedi", "vedrà": "vedrai",
           # viste nelle risposte vere delle prove (26/12/2026): «se l'utente insiste», «quando l'utente lo aprirà», «una volta che l'utente mi invia la foto»
           "chiede": "chiedi", "chiederà": "chiederai", "chiedeva": "chiedevi", "insiste": "insisti", "conferma": "confermi", "confermerà": "confermerai", "confermi": "confermi", "dà": "dai", "darà": "darai",
           "dice": "dici", "dirà": "dirai", "invia": "invii", "invierà": "invierai", "invii": "invii", "manda": "mandi", "manderà": "manderai", "apre": "apri", "aprirà": "aprirai", "preme": "premi", "usa": "usi",
           "userà": "userai", "conosce": "conosci", "sa": "sai", "sarà": "sarai", "sta": "stai", "stava": "stavi", "è": "sei", "era": "eri", "clicca": "clicchi", "sceglie": "scegli", "sceglierà": "sceglierai",
           "scrive": "scrivi", "scriverà": "scriverai", "riceve": "ricevi", "riceverà": "riceverai", "decide": "decidi", "deciderà": "deciderai", "risponde": "rispondi", "risponderà": "risponderai", "paga": "paghi",
           "rimuove": "rimuovi", "toglie": "togli", "chiude": "chiudi", "chiuderà": "chiuderai", "scarica": "scarichi", "controlla": "controlli", "preferisce": "preferisci", "indica": "indichi", "desidera": "desideri",
           "tornerà": "tornerai", "torna": "torni", "cerca": "cerchi", "legge": "leggi", "leggerà": "leggerai"}
_L_UTENTE = re.compile(r"\b(?P<l>[Ll])['’]utente\s+(?P<in_mezzo>(?:(?:mi|me|lo|la|li|le|ne|ci|non|ora|adesso|poi|già|gia'|ancora|anche|stesso)\s+){0,3})(?P<verbo>" + "|".join(sorted(map(re.escape, _DEL_TU), key=len, reverse=True)) + r")(?!\w)")
_DELL_UTENTE = re.compile(r"\b(?P<art>il|lo|la|i|gli|le|(?:su|ne|da|a|de)(?:l|llo|lla|i|gli|lle)|del|dal|al|sul|nel)\s+(?P<cosa>[^\W\d_]{2,20})\s+dell['’]utente\b", re.I)
_TERZA = re.compile(r"(?i)\b(?:su[oaei]|suoi|loro|sé|si|gli)\b")
_ANCHE_D_ALTRI = {"è", "era", "ha", "aveva", "avrà", "sa", "sta", "stava", "sarà", "trova", "torna", "tornerà"}   # «… e sarà pronto domani»: il soggetto puo' essere un altro
_VERBI_SUOI = "|".join(sorted(map(re.escape, set(_DEL_TU) - _ANCHE_D_ALTRI), key=len, reverse=True))
_E_POI = re.compile(r"(?P<prima>\b(?:e|ed|o|oppure)\s+(?:(?:mi|me|lo|la|li|le|ne|ci|non|poi)\s+){0,2})(?P<verbo>" + _VERBI_SUOI + r")(?!\w)|(?P<virgola>,\s+)(?P<deve>deve|può|dovrà|potrà)(?=\s+\w{2,20}(?:mi|mel[oaie])\b)")
_A_LUI = {"dall": "da te", "all": "a te", "per l": "per te", "con l": "con te"}
_PER_L_UTENTE = re.compile(r"(?i)(?<!risposta )(?<!messaggio )(?<!chiedi )(?<!citarla )(?<!citarlo )\b(?P<come>dall|all|per l|con l)['’]utente\b(?P<poi>[:*_ ]{1,6}(?:come|cosa|che cosa|se|quale|quali|quando|dove|quanto|quant[ie])\s+(?P<verbo>" + _VERBI_SUOI + r")(?!\w))?")
_IO_A_LUI = re.compile(r"(?i)\b(?P<verbo>propongo|chiedo|chiederò|consiglio|suggerisco|segnalo|segnalerò|dico|dirò|ricordo|lascio|serve|servono|servirà)\s+all['’]utente\b(?=[:*_ ]{0,6}(?P<poi>))")


_LO_FA_CHI_LEGGE = re.compile(r"(?i)\b(?:puoi|potresti|dovresti|devi|rispond\w{0,8}|scriv\w{0,8}|digli|mand\w{0,8}|invi\w{0,8}|spieg\w{0,8}|chiedi|avvisa\w{0,4})\b[^.!?\n]{0,80}\b(?:all|dall|per l|con l)['’]utente")


def _a_te(frase: str) -> str:
    """«Chiedo all'utente: cosa vuole?»: ti chiedo cosa vuoi."""
    grande = lambda t, come: t[0].upper() + t[1:] if come[0].isupper() else t  # noqa: E731
    verbo = lambda t: re.sub(r"\A([:*_ ]{1,6}(?:come|cosa|che cosa|se|quale|quali|quando|dove|quanto|quant[ie])\s+)(" + _VERBI_SUOI + r")(?!\w)", lambda v: v[1] + _DEL_TU[v[2]], t)  # noqa: E731
    m = _IO_A_LUI.search(frase)
    if m:
        detto = m["verbo"].lower()
        frase = frase[:m.start()] + grande("ti " + detto, m["verbo"]) + verbo(frase[m.end():])
    if _LO_FA_CHI_LEGGE.search(frase):   # «Puoi rispondere all'utente che il pacco è partito»: e' un suo cliente
        return frase
    return _PER_L_UTENTE.sub(lambda v: grande(_A_LUI[v["come"].lower()], v["come"]) + (verbo(v["poi"]) if v["poi"] else ""), frase)


def _tuo(m: re.Match) -> str:
    art = m["art"].lower()
    tuo = "tuoi" if re.search(r"(?:i|gli)$", art) else "tue" if art.endswith("le") else "tua" if art.endswith("la") else "tuo"
    return f"{'il' if art == 'lo' and m['art'].islower() else 'Il' if art == 'lo' else 'i' if m['art'] == 'gli' else m['art']} {tuo} {m['cosa']}"


def del_tu(messages, testo: str, chiesto: str = "") -> str:
    """Finito un lavoro sul PC certe AI raccontano com'e' andata a qualcun altro: «L'utente mi ha chiesto di aprirlo». Se di utenti parla lui, o quella frase sta in quello che ha letto, resta."""
    if "utente" not in testo or "```" in testo or re.search(r"(?i)\butent", chiesto):
        return testo
    adesso = _di_adesso(messages, chiesto)
    if not any(n.startswith("pc_") for n in _usati(adesso)):
        return testo
    letto = " ".join(" ".join(m["content"] for m in adesso if m.get("role") == "tool" and isinstance(m.get("content"), str)).lower().split())
    pezzi = re.split(r"(?<=[.!?])(?=\s)|(?=\n)", testo)
    for i, frase in enumerate(pezzi):
        if not _TERZA.search(frase) and not any(" ".join(frase[x.start():x.end() + 14].lower().split()) in letto for x in _PER_L_UTENTE.finditer(frase)):
            frase = _a_te(frase)
        m = _L_UTENTE.search(frase)
        if m and " ".join(frase[m.start():m.end() + 14].lower().split()) in letto:
            continue
        if m and not _TERZA.search(frase[m.end():]):
            detto = m["in_mezzo"] + _DEL_TU[m["verbo"]]
            # «se l'utente chiede altri dettagli o vuole annullare»: tutti e due i verbi. Dopo un altro soggetto («e il programma ha chiuso») no: li' davanti c'e' il nome.
            frase = frase[:m.start()] + (detto[0].upper() if m["l"] == "L" else detto[0]) + detto[1:] + _E_POI.sub(lambda v: (v["prima"] or v["virgola"]) + _DEL_TU[v["verbo"] or v["deve"]], frase[m.end():], count=1)
        pezzi[i] = _DELL_UTENTE.sub(_tuo, frase).replace("tocca all'utente", "tocca a te").replace("tocca all’utente", "tocca a te")
    return "".join(pezzi)


# Quello che l'app aggiunge da sola parla col ruolo dell'utente: QUADERNO DI LAVORO (nota automatica…), PROBLEMA (nota automatica…). La richiesta e' prima.
_NOTA = re.compile(r"(?i)^\W*(?:controllo automatico|[\w' ]{0,30}\(nota automatica)")


def e_una_nota(testo) -> bool:
    """L'ha scritto l'app, non l'utente: il quaderno, un problema da risolvere."""
    return bool(_NOTA.match(testo)) if isinstance(testo, str) else False


# «(Era scritto 19:15 invece che 18:30 come dicevi prima, ma il risultato è questo.)»: quella risposta l'ha fermata un controllo, e l'utente non l'ha mai vista (24/12/2026).
_COME_PRIMA = (r"(?:come|che|di quanto|da quanto|quanto|rispetto a quanto) (?:(?:ti|vi|mi|le|gli) )?(?:dicevi|dicevo|diceva|avevi detto|(?:avevo|ho) (?:gi[aà] )?(?:detto|scritto|indicato|risposto|riportato)|"
               r"scritto|detto|indicato|riportato) (?:prima|in precedenza|precedentemente|poco fa)|(?:nella |la )?(?:mia )?risposta (?:precedente|di prima)|"
               r"(?:as|than) i (?:said|wrote|told you) (?:before|earlier|previously)|(?:my |the )?previous (?:answer|reply|response)")
_TRA_PARENTESI = re.compile(rf"(?i)[ \t]*\((?=[^()\n]{{0,300}}\b(?:{_COME_PRIMA})\b)[^()\n]{{1,400}}\)")
_IN_CODA = re.compile(rf"(?i),?\s+(?:non|e non|invece (?:che|di)|anzich[eé]|not|instead of)\s(?:[^.!?;:()\n]|(?<=\d)[.:](?=\d)){{1,80}}?\s(?:{_COME_PRIMA})\b(?=\s*(?:[.!?]|$))")


def _fermata_prima(messages) -> bool:
    """In questa richiesta un controllo di Jack ha gia' fermato una risposta (dopo puo' aver usato gli strumenti), e l'utente non si era lamentato di niente."""
    fermata = False
    for m in reversed(messages or ()):
        detto = m.get("content") if isinstance(m, dict) and m.get("role") == "user" else None
        if not isinstance(detto, str):
            continue
        if detto.startswith(CONTROLLO):
            fermata = True
        elif not _NOTA.match(detto):
            return fermata and not _SI_LAMENTA.search(detto[:1000])
    return fermata


def senza_quella_di_prima(testo: str) -> str:
    """Via il confronto con una risposta che l'utente non ha visto. Il resto della frase, dove sta quello che gli serve, resta."""
    fuori = _IN_CODA.sub("", _TRA_PARENTESI.sub("", testo))
    return re.sub(r"\n{3,}", "\n\n", fuori).strip() if fuori.strip() and fuori != testo else testo


# «Non scrivere link.», «Digli dov'e'; non rifarlo e non spostarlo.»: quello che l'app dice a Jack insieme al risultato. Il 25/12/2026 una risposta intera era quella nota, parola per parola.
# Un elenco chiuso: «Rispondi entro il 10 gennaio», in una lettera da correggere, e' dell'utente, e quando si guardava solo se era un ordine spariva (trovato rileggendo il codice lo stesso giorno).
_ORDINE = re.compile(r"^\W{0,3}(?:non scrivere link|digli dov'e'; non rifarlo e non spostarlo|digli in una riga dov'e' il file e cosa mostra, e basta|diglielo, e digli che lo scarica dal pulsante|"
                     r"di' all'utente che e' partito, in una frase|rispondi all'utente in una frase|non ricontrollare, e non dire che non hai potuto verificarlo|non rifarla)\W{0,3}$")
_TRA_FRASI = r"(?:(?<=[.!?])|(?<=[.!?][*_»\")])|(?<=[.!?]\*\*))\s+"
_FRASI = re.compile(_TRA_FRASI + r"|\n+")


# «L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.», in testa ai prezzi (28/12/2026): una frase che parla dell'utente o degli strumenti, uguale a una nota dell'app, non e' per lui.
_LA_VEDE_SOLA = re.compile(r"(?i)(?:^|(?<=[.!?\n]))[ \t]*[^.!?\n]{0,80}\bved(?:i|e|rai|ra'|rà|ete)\s+solo\s+(?:l['’]ultima|questa)\s+risposta\b[^.!?\n]{0,240}[.!?]?")   # «Alla fine vedi solo l'ultima risposta, quindi concludo con…»: lo diceva la nota dell'app
_PER_JACK = re.compile(r"(?i)\b(?:l|all|dell|dall)['’]utente\b|\bpc_[a-z]|\bstrument[oi]\b|\brimettici\b|\bquesto controllo\b")


def senza_note_copiate(messages, testo: str) -> str:
    prima, recinto, resto = testo.partition("```")
    if len(prima) < 20_000 and _LA_VEDE_SOLA.search(prima) and _dopo_un_controllo(messages or ()) and (_lettere(senza := _LA_VEDE_SOLA.sub("", prima).strip()) > 25):
        prima = senza + ("\n\n" if recinto else "")
        testo = prima + recinto + resto
    if not any(_PER_JACK.search(f) for f in _FRASI.split(prima)[:80]):
        return testo
    liscio = lambda t: " ".join(re.sub(r"[*_`'’\u0300\u0301]", "", unicodedata.normalize("NFD", t)).split()).lower()  # noqa: E731   «gia'» e «già» sono la stessa parola
    note = {liscio(f) for m in (messages or ())[-60:] if isinstance(m, dict) and m.get("role") == "user" and e_una_nota(m.get("content")) for f in _FRASI.split(m["content"][:20_000]) if len(f) >= 25 and _PER_JACK.search(f)}
    copiata = lambda f: liscio(f) in note or re.sub(r"^\(controllo automatico[^)]{0,80}\)\s*", "", liscio(f)) in note  # noqa: E731
    righe = [" ".join(f for f in pezzi if not copiata(f)) if any(map(copiata, pezzi := re.split(_TRA_FRASI, r))) else r for r in prima.split("\n")]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return testo if _lettere(fuori) <= 5 and not recinto else fuori + (f"\n\n{recinto}{resto}" if recinto else "")


def senza_ordini(messages, testo: str, chiesto: str = "") -> str:
    """Via le istruzioni per Jack ricopiate dal risultato di uno strumento. Solo se sono proprio quelle: «digli che arrivi tardi», consigliato a chi lo chiede, resta."""
    liscio = lambda t: " ".join(re.sub(r"[*_`]", "", t).split()).lower().replace("’", "'").replace("è", "e'")  # noqa: E731
    if "```" in testo or not any(_ORDINE.match(liscio(f)) for f in _FRASI.split(testo)[:60]):
        return testo
    detti = {t for m in _di_adesso(messages, chiesto) if m.get("role") == "tool" and isinstance(m.get("content"), str) for f in _FRASI.split(m["content"][:60_000]) if len(f) < 200 and _ORDINE.match(t := liscio(f))}
    righe = [" ".join(f for f in re.split(_TRA_FRASI, r) if liscio(f) not in detti) if any(liscio(f) in detti for f in re.split(_TRA_FRASI, r)) else r for r in testo.split("\n")]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return fuori if len(re.sub(r"\W", "", fuori)) > 5 else testo


# Quello che dice a chi controlla, invece che all'utente: «Non manca nulla. Il file è già corretto.», e di quello che aveva fatto non resta niente (25/12/2026).
_AL_CONTROLLO = re.compile(r"(?i)(?:(?:no,? )?non manca (?:pi[uù] )?(?:nulla|niente|altro)|(?:è|e'|era) (?:già |gia' )?tutto (?:a posto|corretto|giusto|in ordine|completo)|tutto (?:a posto|corretto|in ordine|completo)|confermo|"
                           r"(?:il|la|lo) \w{3,20} (?:è|e') già (?:corrett|giust|a posto|complet)\w{0,3}|nothing (?:is |else is )?(?:missing|left)|everything is (?:already )?(?:done|correct|fine|complete)|es fehlt nichts|no falta nada|"
                           r"il ne manque rien|n[aã]o falta nada)(?=\W|$)")
# E quello che dice a se' stessa: «Non ho bisogno di altri strumenti. Rispondo con i numeri.», «Adesso rispondo all'utente con una frase sola, come da istruzione».
_A_SE = re.compile(r"(?i)\b(?:rispondo|risponder[oò]|dico|scrivo|comunico|riferisco)\b[^.!?\n]{0,40}\ball['’]utente\b|\b(?:senza|non) parlare di (?:controll|tapp|strument)\w+|"
                   r"\bnon (?:c['’](?:è|e')|ho|serv\w+|occorr\w+|mi serv\w+)\b[^.!?\n]{0,20}\baltr[aieo] (?:tapp|strument|chiamat|controll)\w+|\b(?:come|secondo) (?:da|le) istruzion\w\b|\bl['’]utente (?:mi )?(?:chiedeva|aveva chiesto)\b|"
                   r"^\W*rispondo (?:adesso |ora |subito |quindi )?(?:con|solo|direttamente)\b|\bposso (?:dirtelo|dirglielo|rispondere) (?:adesso|ora|subito)\b|"
                   r"\bl['’]obiettivo [\"«“][^\"»”\n]{3,90}[\"»”] (?:è|e') (?:stato )?(?:completat|raggiunt)|\(strumento richiesto\)")


def _lettere(testo: str) -> int:
    return len(re.sub(r"\W", "", testo))


def senza_se(testo: str, chiesto: str = "") -> str:
    """Via le frasi che l'AI dice a se' stessa. Se dividono due volte la stessa risposta, resta la seconda."""
    if "```" in testo or not _A_SE.search(testo) or _A_SE.search(chiesto or ""):
        return testo
    righe = testo.split("\n")
    sporche = [i for i, r in enumerate(righe) if _A_SE.search(r)]
    pulite = ["".join(f for f in re.split(r"(?<=[.!?])(?=\s)", r) if not _A_SE.search(f)).strip() if i in set(sporche) else r for i, r in enumerate(righe)]
    prima, dopo = "\n".join(righe[:sporche[0]]), "\n".join(pulite[sporche[-1] + 1:]).strip()
    numeri = lambda t: set(re.findall(r"\d[\d.,]*\d|\d{2,}", t))  # noqa: E731
    if _lettere(prima) > 40 and _lettere(dopo) > 40 and len(suoi := numeri(prima)) > 1 and len(suoi & numeri(dopo)) >= 0.6 * len(suoi):
        return dopo
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(pulite)).strip()
    return fuori if _lettere(fuori) > 5 else testo


def _non_a_chi_controlla(messages, testo: str) -> str:
    """Un controllo di Jack ha chiesto «manca qualcosa?», e l'ultima parola e' «Non manca nulla»: l'utente, che non ha visto la domanda, deve leggere la risposta di prima. Se intanto ha lavorato ancora,
    resta quella nuova, senza quelle parole."""
    if not _dopo_un_controllo(messages) or not (m := _AL_CONTROLLO.search(testo[:4000])):
        return testo
    ultimo = max(i for i, x in enumerate(messages) if isinstance(x, dict) and x.get("role") == "user" and str(x.get("content") or "").startswith(CONTROLLO))
    lavorato = any(isinstance(x, dict) and (x.get("role") == "tool" or x.get("tool_calls")) for x in messages[ultimo + 1:])
    if not lavorato and ultimo and isinstance(x := messages[ultimo - 1], dict) and x.get("role") == "assistant" and not x.get("tool_calls") and isinstance(x.get("content"), str):
        prima = x["content"].strip()
        if _lettere(prima) > max(40, 0.9 * _lettere(testo)) and not _AL_CONTROLLO.match(prima.lstrip("*_ \n✓✅")):
            return prima
    if not testo[:m.start()].strip("*_ \n✓✅"):   # «Non manca nulla: la bici 12 è in riparazione»
        resto = testo[m.end():].lstrip(" *_:,;.!–—-\n")
        return resto[:1].upper() + resto[1:] if _lettere(resto) > 15 else testo
    righe = ["".join(f for f in re.split(r"(?<=[.!?])(?=\s)", r) if not _AL_CONTROLLO.match(f.strip(" *_"))).strip() if _AL_CONTROLLO.search(r) else r for r in testo.split("\n")]
    fuori = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    return fuori if _lettere(fuori) > 15 else testo


# «Risposta all'utente:», «Risposta finale:» in testa: l'ha scritto per se'. A chi legge non dice niente (26/12/2026).
_ETICHETTA = re.compile(r"(?i)\A(?:[\s*_#>]{0,8}(?:thoughts?|pensiero)[*_ ]{0,3}:[^\n]{0,900}\n(?=[\s*_#>]{0,8}(?:thoughts?|pensiero|final|risposta))){0,3}[\s*_#>]{0,8}(?:ecco\s{1,3}(?:la\s{1,3}|il\s{1,3})?)?(?:(?:risposta|messaggio)\s{1,3}(?:finale\s{1,3})?(?:all['’]\s?|per\s{1,3}l['’]\s?)utente|risposta\s{1,3}finale|"
                        r"(?:final\s{1,3})?(?:answer|response|reply)\s{1,3}(?:to|for)\s{1,3}the\s{1,3}user|final\s{1,3}(?:answer|response))[*_ ]{0,3}:[*_ ]{0,3}")
_LO_VUOLE_COSI = re.compile(r"(?i)\b(?:utent[ei]|users?|risposta|messaggio|answer|response)\b")


def senza_etichetta(testo: str, chiesto: str = "") -> str:
    m = _ETICHETTA.match(testo)
    resto = testo[m.end():].lstrip() if m else ""
    return resto if _lettere(resto) > 15 and not _LO_VUOLE_COSI.search(chiesto) else testo


def senza_la_domanda(testo: str, chiesto: str = "") -> str:
    """«L'utente mi chiede di riepilogare i numeri. Ecco i dati…»: la prima frase e' la domanda ricopiata per se', anche quando la risposta sta nello stesso capoverso (26/12/2026)."""
    m = _L_UTENTE_VUOLE.match(testo)
    if m and (eco := re.compile(r"[\s*_]{0,4}:[\s*_]{0,4}").match(testo, m.end())):   # «L'utente ha chiesto: trovami un concerto a Milano.»: dopo i due punti c'e' la domanda, non la risposta (28/12/2026)
        fine = re.compile(r"[.!?][»”\"')*_]{0,3}(?=\s)|\n").search(testo, eco.end(), eco.end() + 700)
    else:
        fine = re.compile(r"[.!:](?=\s)|\n").search(testo, m.end(), m.end() + 400) if m else None
    resto = testo[fine.end():].lstrip() if fine else ""
    return resto if _lettere(resto) > 15 and not re.search(r"(?i)\b(?:utent|users?\b)", chiesto) and not _CHIEDE_UN_RIASSUNTO.search(_senza_note(chiesto)) else testo


# «Cliccato «Yes». (CONTROLLO: ...)», «Prenotazione salvata. (CONTROLLO: ...) Adesso, finestra «Locanda» (usa questi numeri): 1. voce di elenco...»: il testo di uno strumento, mandato all'utente (26/12/2026).
_NOTA_DEL_PC = re.compile(r"\s?\((?:CONTROLLO|SENZA EFFETTO): [^\n]{0,1500}?\.\)(?=\s|$)|\s?\((?:CONTROLLO|SENZA EFFETTO): [^\n)]{0,1500}(?=\n|\Z)")
_ELENCO_DEL_PC = re.compile(r"\n?\s?\bAdesso, finestra «[^»\n]{1,200}»(?: \(usa questi numeri[^)\n]{0,80}\))?:?(?:\s{1,4}\(Tabella, colonne: [^\n]{0,400}\))?(?:\s{1,4}\d{1,4}\. [^\n]{0,600}){0,300}")
_GESTO_NUDO = re.compile(r"\A\W{0,4}(?:Cliccato|Premuto|Scritto|Selezionato) «[^»\n]{1,200}»\.?\s{0,3}(?=\n|\(|\Z)")


# «MANDATO (l'utente l'aveva confermato). Controlla nella pagina qui sotto… Browser di Jack, mano 1: … Nella pagina si legge: · Lettura ricevuta»: tutto quanto, mandato all'utente (27/12/2026).
_DAL_BROWSER = re.compile(r"\bBrowser di Jack, mano \d|\bUsa questi numeri (?:con pc_|\(mano)|\bPer cliccare usa pc_|\A\W{0,4}(?:FATTI \d{1,3} GESTI SU|FERMO AL GESTO \d|MANDATO \(l'utente|NON ACCETTATO: hai premuto|PREMUTO «)")
_SI_LEGGE = re.compile(r"Nella pagina si legge[^\n:]{0,80}:\s{0,3}\n(?P<righe>(?:[ \t]*[·•-] [^\n]{0,600}\n?){1,60})")


def _dalla_pagina(testo: str) -> str:
    """Quello che dice la pagina, e basta: l'ultima difesa, se l'AI ricopia lo strumento anche la seconda volta. "" = non si sa."""
    if not _DAL_BROWSER.search(testo[:20_000]) or not (m := _SI_LEGGE.search(testo[:20_000])):
        return ""
    righe = [r.strip(" \t·•-") for r in m["righe"].splitlines()][1:]   # la prima e' il menu del sito
    righe = [r for r in righe if len(r) > 3][:5]
    return "«" + " ".join(r if r[-1] in ".!?:" else r + "." for r in righe)[:500].rstrip() + "»" if righe else ""


def del_computer(testo: str) -> bool:
    """La risposta e' quello che ha scritto uno strumento del PC, e non Jack."""
    return bool(_DAL_BROWSER.search(testo[:20_000]) or _NOTA_DEL_PC.search(testo[:20_000]) or _ELENCO_DEL_PC.search(testo[:20_000]) or _GESTO_NUDO.match(testo))


def senza_note_del_pc(testo: str) -> str:
    """Le note del computer via dalla risposta. Se resterebbe vuota, resta com'era."""
    if solo := _dalla_pagina(testo):
        return solo
    if not any(s in testo for s in ("(CONTROLLO: ", "(SENZA EFFETTO: ", "Adesso, finestra «")):
        return testo
    fuori = re.sub(r"\n{3,}", "\n\n", _ELENCO_DEL_PC.sub("\n", _NOTA_DEL_PC.sub("", testo))).strip()
    return fuori if _lettere(fuori) > 5 else testo


_LE_NOTE_SUE = re.compile(r"\[Nota dell['’]app:[^\]\n]{0,1500}\][ \t]*\n?")
_NON_L_HA_FATTO = re.compile(r"(?m)\A[*_ ]{0,4}NON (?:FATTO|ESEGUITO|CAMBIATO|CREATO|SCRITTO|CLICCATO|PREMUTO|MANDATO)(?: ANCORA)?[*_]{0,3}:[*_]{0,3}[ \t]*")
_SUL_SERVER = re.compile(r"(?:\b(?:in|su|at|to|under|nel percorso|al percorso)\s+)?(?:[*]{0,2}[`«\"]/(?:home|opt)/render/(?:[^\n/`»\"]{1,80}/){0,12}(?P<fra>[^\n/`»\"]{1,120}\.\w{2,5})[`»\"][*]{0,2}|/(?:home|opt)/render/(?:[\w.@-]{1,80}/){0,12}(?P<file>[^\s/`»\"*]{1,120}\.\w{2,5}))")
# «Ho usato crea_file per preparare la lettera»: «Ho preparato la lettera»
_HA_USATO = re.compile(r"\b(?P<ho>[Hh]o|[Aa]bbiamo) (?:usato|utilizzato|chiamato) (?:lo strumento |la funzione |il comando )?[`«*]{0,3}[a-z]{2,20}(?:_[a-z]{2,20}){1,4}[`»*]{0,3} (?:per|e poi per) (?P<verbo>[a-z]{3,16}(?:are|ere|ire))(?= )")
_COM_E_ANDATA = {"scrivere": "scritto", "leggere": "letto", "mettere": "messo", "aprire": "aperto", "chiudere": "chiuso", "aggiungere": "aggiunto", "fare": "fatto", "chiedere": "chiesto", "prendere": "preso", "correggere": "corretto", "rendere": "reso",
                 "dividere": "diviso", "raccogliere": "raccolto", "togliere": "tolto", "vedere": "visto", "riempire": "riempito", "rimuovere": "rimosso"}


def _senza_parole_sue(testo: str) -> str:
    """«[Nota dell'app: …]», «NON FATTO:», «/home/render/…», «Ho usato crea_file per preparare…»: parole che servono all'app, e all'utente non dicono niente."""
    if "```" in testo:
        return testo
    fatto = lambda m: f"{m['ho']} {_COM_E_ANDATA.get(m['verbo']) or (m['verbo'][:-3] + {'are': 'ato', 'ire': 'ito', 'ere': 'uto'}[m['verbo'][-3:]])}"  # noqa: E731
    fuori = _HA_USATO.sub(fatto, _SUL_SERVER.sub(lambda m: ("come " if m[0][0] not in "/`«\"*" else "") + f"«{m['fra'] or m['file']}»", _LE_NOTE_SUE.sub("", testo)))
    if m := _NON_L_HA_FATTO.match(fuori):
        resto = fuori[m.end():]
        fuori = "Non l'ho fatto: " + resto if resto.strip() else fuori
    return fuori if len(re.sub(r"\W", "", fuori)) > 5 else testo


# «MYmovies.it (mano 2)», «è pronto nella finestra della mano 1»: le schede del browser si chiamano così solo tra l'app e l'AI (28/12/2026, con un'AI vera)
_MANO_IN_PARENTESI = re.compile(r"[ \t]?\((?:(?:browser di jack, |nella |alla |con la |la )?mano \d{1,2}|mani \d{1,2}(?:(?:, | e )\d{1,2}){1,6})\)", re.I)
_DELLA_MANO = re.compile(r"\b(finestra|scheda|pagina) (?:della|nella|sulla) mano \d{1,2}\b", re.I)
_NELLA_MANO = re.compile(r"\b([NnSs])(?:ell|ull)a mano \d{1,2}\b")


def senza_mani(messages, testo: str) -> str:
    """Solo in una chat dove il browser l'ha usato davvero: chi parla di una partita a carte non se ne accorge."""
    if not re.search(r"(?i)\bman[oi] \d", testo) or not any(m.get("role") == "tool" and "mano " in str(m.get("content"))[:600] for m in messages or () if isinstance(m, dict)):
        return testo
    return _NELLA_MANO.sub(lambda m: ("N" if m[1] in "NS" else "n") + "el browser", _DELLA_MANO.sub(r"\1", _MANO_IN_PARENTESI.sub("", testo)))


def da_mostrare(messages, testo):
    """La risposta finita, senza le scuse a un controllo di Jack, senza i suoi appunti, e detta a chi legge."""
    if not isinstance(testo, str):
        return testo
    chiesto = next((m["content"] for m in reversed(messages or ()) if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str)
                    and not _NOTA.match(m["content"])), "").split(_TAPPA, 1)[0]
    testo = senza_mani(messages, senza_note_copiate(messages, senza_note_del_pc(_senza_parole_sue(senza_chiamate(messages, testo)))))
    testo = senza_la_domanda(senza_se(_non_a_chi_controlla(messages, senza_scuse(testo) if _dopo_un_controllo(messages) else testo), chiesto), chiesto)
    testo = senza_ordini(messages, senza_quaderno(senza_eco(senza_quella_di_prima(testo) if _fermata_prima(messages) else testo, chiesto), chiesto), chiesto).replace("compare sotto la tua risposta", "è qui sotto")
    return del_tu(messages, senza_etichetta(senza_arnesi(testo, chiesto, _usati(_di_adesso(messages, chiesto))), chiesto), chiesto)


def senza_chiamate(messages, testo):
    """Quello che resta per l'utente, tolte le chiamate scritte come testo. "" = c'erano solo quelle: la risposta va rifatta."""
    return testo if not isinstance(testo, str) or chiamate_scritte.ne_parla(messages) else chiamate_scritte.togli(testo)


def per_una_persona(messages, testo):
    """L'ultimo controllo su tutta la risposta: "" = era solo una chiamata, vera o inventata, e va rifatta."""
    resta = senza_chiamate(messages, testo)
    return "" if isinstance(resta, str) and chiamate_scritte.di_macchina(resta, messages) else resta


_NON_FINITO = "Non ho finito quello che mi avevi chiesto."


def storia_pulita(history: list[dict]) -> list[dict]:
    """Le risposte di prima senza le chiamate rimaste scritte in chat: rileggendole, l'AI le riscrive uguali invece di lavorare."""
    if not any(m.get("role") == "assistant" and isinstance(m.get("content"), str) and chiamate_scritte.trova(m["content"]) for m in history) or chiamate_scritte.ne_parla(history):
        return history
    return [{**m, "content": chiamate_scritte.togli(m["content"]) or _NON_FINITO} if m.get("role") == "assistant" and isinstance(m.get("content"), str) else m for m in history]


def _in_sospeso(testo: str) -> int:
    """Quante lettere in fondo potrebbero essere l'inizio di una chiamata: si mostrano un attimo dopo."""
    for n in range(min(len(testo), _PIU_LUNGO - 1), 0, -1):
        if any(i.startswith(testo[-n:]) for i in INIZI):
            return n
    return 0


class Filtro:
    """Come provider_ai.FiltroPensieri: metti(pezzo) da' quello che si puo' mostrare subito, fine() il resto. Poi chiamate()
    da' gli strumenti chiamati nel testo, e «rotta» dice che c'era una chiamata ma non si legge."""

    def __init__(self, messages=(), tools=None, risposta: bool = True) -> None:
        """risposta: e' per l'utente. Le chiamate di servizio (il revisore, un riassunto) possono cominciare con «L'utente…»."""
        self.messages, self.tools = messages or (), tools or []
        self.dentro = False          # e' cominciata una chiamata: da qui in poi non si mostra piu' niente
        self.finita = False          # si sta gia' inventando il risultato: il resto non serve
        self.scritta: list[str] = []
        self.attesa = ""
        self.in_testa = risposta     # ancora all'inizio: potrebbe essere il ragionamento a voce alta
        self.scuse = risposta and _dopo_un_controllo(self.messages)   # o le scuse a un controllo, che l'utente non ha visto
        self.in_inglese = self.appunti = False   # comincia in inglese in una chat in italiano; e parla di come rispondere
        self.italiana: bool | None = None
        self.dal_modulo: bool | None = None      # comincia ragionando sulla forma della risposta
        self.mostrato: list[str] = []
        self.coda, self.recinti = "", 0   # per sapere se si e' dentro un blocco di codice
        self.noti = chiamate_scritte.NOMI | set(_schemi(self.tools))
        self.guarda = bool(risposta or self.tools) and not chiamate_scritte.ne_parla(self.messages) and not self._se_ne_parla()   # anche le chiamate scritte a modo suo («funzione: …»)
        self.tenuto: list[str] = []   # da qui in poi sembra una di quelle: si decide alla fine
        self.guasta = ""              # "rotta", "manca:…", "assente:…": ce n'era una, e non si puo' fare. "fatta": c'e' solo un passo gia' fatto
        self.inventata = False        # …e tutta la risposta e' quella
        self.partita = False
        self.a_meta = False           # si interrompe mentre ne scriveva una dopo l'altra: l'ultima non e' intera
        self.guardato = 0

    def metti(self, pezzo: str) -> str:
        if not pezzo:
            return ""
        if self.dentro:
            self.scritta.append(pezzo)
            self.finita = self.finita or bool(_INVENTA_IL_RISULTATO.search("".join(self.scritta[-8:])))
            return ""
        if self.tenuto:
            self.tenuto.append(pezzo)
            self.guardato += len(pezzo)
            if self.guardato > 250 and "\n" in pezzo:
                self.guardato = 0
                self.a_meta = self.finita = chiamate_scritte.si_immagina("".join(self.tenuto), self.noti)
            return ""
        self.attesa += pezzo
        if self.in_testa and self._ragiona():
            return ""
        fuori = ""
        while m := _INIZIO.search(self.attesa):
            prima = self.attesa[:m.start()]
            if self._nel_codice(prima) or self._se_ne_parla():
                fuori += self._dice(self.attesa[:m.end()])
                self.attesa = self.attesa[m.end():]
                continue
            self.dentro, self.scritta, self.attesa = True, [self.attesa[m.start():]], ""
            return fuori + self._dice(prima.rstrip())
        n = len(self.attesa) - _in_sospeso(self.attesa)
        if self.guarda and self.recinti % 2 == 0:
            davanti = "" if not self.coda or self.coda.endswith("\n") else "."   # a meta' di una riga non ne comincia nessuna
            if not self.mostrato and chiamate_scritte.PENSA_IN_TESTA.match(self.attesa):   # «Thought: … / Action: …»
                self.tenuto, self.attesa = [self.attesa], ""
                return fuori
            if (i := chiamate_scritte.comincia(davanti + self.attesa, self.noti)) >= 0:
                i = max(i - len(davanti), 0)
                self.tenuto, prima, self.attesa = [self.attesa[i:]], self.attesa[:i], ""
                return fuori + self._dice(prima)
            n = min(n, max(len(self.attesa) - chiamate_scritte.in_forse(davanti + self.attesa, self.noti), 0))
        pronto, self.attesa = self.attesa[:n], self.attesa[n:]
        return fuori + self._dice(pronto)

    def fine(self) -> str:
        resto, self.attesa = "".join(self.tenuto) + self.attesa, ""
        if self.tenuto or self.guarda and self.in_testa and chiamate_scritte.trova(resto, self.noti):
            self.tenuto = []
            self.mostrato.append(resto)
            self.partita = bool(self.chiamate())
            return "" if self.partita else chiamate_scritte.togli_dopo("".join(self.mostrato[:-1]), resto, self.noti)
        if self.scuse and self.in_testa:
            resto = senza_scuse(resto)
        if self.dentro or self.in_testa and _APRE_CON_L_UTENTE.match(resto) and _FA_UN_PIANO.search(resto) and not self._parla_di_utenti():
            return ""   # solo ragionamento, senza la risposta: vale come una risposta vuota, tocca a un'altra AI
        if self.in_testa and self.dal_modulo:
            return self._dice(formato.dopo_il_modulo(resto))
        return self._dice(_dopo_gli_appunti(resto) if self.in_testa and self.in_inglese and _COME_RISPONDERE.search(resto) else resto)

    def chiamate(self) -> list[dict]:
        """Le chiamate scritte nel testo, nel formato di sempre. [] se non ce n'e' o non si leggono."""
        return self._chiamate() or self._a_modo_suo()

    def _a_modo_suo(self) -> list[dict]:
        """«funzione: pc_browser_apri / parametri: / cosa: ucicinemas.it» (28/12/2026), e tutte le altre forme."""
        if self.dentro or not self.guarda:
            return []
        schemi = {**chiamate_scritte.accesi(), **_schemi(self.tools)} if self.tools else {}   # anche quelli che non gli sono stati elencati
        testo = "".join(self.mostrato)
        fare, self.guasta = chiamate_scritte.da_fare(testo, schemi, self.messages, [(n, _json(a) or {}) for n, a in _gia_fatte(self.messages)], self.a_meta)
        if not fare and not self.guasta and self.tools and (detta := chiamate_scritte.sconosciuta(testo, self.messages)):   # «open_url» non esiste, ma si capisce che e' pc_browser_apri
            fare = [giusta] if (giusta := strumento_giusto.correggi(*detta, chiamate_scritte.tutti(self.tools))) else []
            self.inventata, self.guasta = not fare, "" if fare else "rotta"
        elif not fare and not self.guasta and self.tools and chiamate_scritte.di_macchina(testo, self.messages):   # «open_browser("ucicinemas.it")»: per chi legge non vuol dire niente
            self.inventata, self.guasta = True, "rotta"
        return [c for n, a in fare if (c := _chiamata(n, a, schemi))]

    def _chiamate(self) -> list[dict]:
        if not self.tools:
            return []
        if self.dentro:
            return leggi("".join(self.scritta), self.tools)
        if scritte := _in_mezzo_al_testo("".join(self.mostrato), _schemi(self.tools), self.messages):
            return scritte
        # Tutta la risposta e' un JSON {"name": "ricerca_web", "arguments": {…}}, con il nome di un nostro strumento.
        testo = re.sub(r"^```(?:json|python)?\s*|\s*```$", "", "".join(self.mostrato).strip())
        if (m := _TUTTA_UNA_CHIAMATA.fullmatch(testo)) and m[1] in _schemi(self.tools) and not self._se_ne_parla() and ("_" in m[1] or not chiamate_scritte.codice_chiesto()):
            return leggi(testo, self.tools)   # …o ricerca_web(query="…"), call:ricerca_web{query: "…"}
        if not (testo.startswith("{") and testo.endswith("}")) or self._se_ne_parla():
            return []
        dati = _json(testo)
        return _da_json(dati, _schemi(self.tools)) if isinstance(dati, dict) and _nome_di(dati) in _schemi(self.tools) else []

    def _dice(self, testo: str) -> str:
        if testo:
            self.recinti += (self.coda + testo).count("```")
            self.coda = (self.coda + testo)[-2:]
            self.mostrato.append(testo)
        return testo

    def _nel_codice(self, prima: str) -> bool:
        vicino = self.coda + prima
        return (self.recinti + vicino.count("```")) % 2 == 1 or vicino.endswith("`")

    def _testi(self, ruoli: tuple[str, ...]):
        return (m["content"] for m in self.messages if m.get("role") in ruoli and isinstance(m.get("content"), str))

    def _se_ne_parla(self) -> bool:
        """L'utente, o una pagina letta, scrive di queste cose: allora fanno parte della risposta."""
        return any(_INIZIO.search(t) for t in self._testi(("user", "tool")))

    def _parla_di_utenti(self) -> bool:
        return any(re.search(r"(?i)\b(?:utent[ei]|users?)\b", t.split("(Controllo automatico", 1)[0]) for t in self._testi(("user",)))

    def _chat_italiana(self) -> bool:
        """L'ultimo che ha scritto lo ha fatto in italiano, e non vuole un testo in inglese."""
        ultimo = _senza_note(next((t for t in reversed([*self._testi(("user",))])), ""))
        return bool(ultimo) and len(_ITALIANO.findall(ultimo)) > len(_INGLESE.findall(ultimo)) and not _VUOLE_L_INGLESE.search(ultimo)

    def _comincia_in_inglese(self, testa: str) -> bool:
        """Vero finche' potrebbe essere un appunto in inglese: bastano poche lettere per dire di no, e non si aspetta niente."""
        if self.italiana is None:
            self.italiana = self._chat_italiana()
        if not self.italiana:
            return False
        if self.in_inglese:
            self.appunti = self.appunti or bool(_COME_RISPONDERE.search(testa))
            self.in_inglese = self.appunti or len(testa) < 900
            return self.in_inglese
        intere = re.sub(r"\w+\Z", "", testa[:200])   # l'ultima parola puo' essere ancora a meta': «o» e' l'inizio di «of»
        e, i = len(_INGLESE.findall(intere)), len(_ITALIANO.findall(intere))
        if i and not e or not e and len(testa) >= 25:
            return False
        self.in_inglese = e >= 3 and e > 2 * i and len(testa) >= 60
        return self.in_inglese or len(testa) < 60 or e > i and len(testa) < 160

    def _ragiona(self) -> bool:
        """Vero finche' non si sa se la prima frase e' un ragionamento a voce alta. Se lo e', si butta e si continua dopo."""
        testa = self.attesa.lstrip()
        if self.scuse:   # «Hai ragione, mi scuso…»: si aspetta che cominci il capoverso dopo, e si mostra solo il resto
            if len(testa) < 900 and (len(testa) < 40 or _SCUSE.match(testa)) and len(re.sub(r"\W", "", testa.partition("\n\n")[2])) < 8:
                return True
            self.scuse, self.attesa = False, senza_scuse(self.attesa)
            testa = self.attesa.lstrip()
        if len(testa) < 10 and any(x.startswith(testa) for x in ("L'utente ", "L’utente ", "The user ")):
            return True
        if self._comincia_in_inglese(testa):
            return True
        if self.dal_modulo is None:
            self.dal_modulo = formato.comincia_dal_modulo(testa)
        if self.dal_modulo is not False:
            return True   # ragiona sul modulo, o ancora non si sa: la risposta vera arriva dopo
        if not _APRE_CON_L_UTENTE.match(testa) or self._parla_di_utenti():
            self.in_testa = False
            return False
        prima, a_capo, dopo = testa.partition("\n\n")
        if not a_capo and len(testa) < 1500:
            return True
        self.in_testa = False
        if a_capo and (_FA_UN_PIANO.search(prima) or _L_UTENTE_VUOLE.match(prima) and not any(_CHIEDE_UN_RIASSUNTO.search(_senza_note(x)) for x in self._testi(("user",)))):
            self.attesa = dopo.lstrip()
        return False


# «nello studio citato dal manuale», «secondo il manuale di Jack»: il manuale lo vede solo Jack.
_COME_DICE_IL_MANUALE = re.compile(r"(?i)(?P<prima>, )?\b(?:secondo|stando al?|come (?:dice|riporta|indica|spiega)) (?:il |al )?manuale(?: di jack)?\b(?! d[ei'])(?P<dopo>[,:]?) ?(?P<poi>\w?)")
_DAL_MANUALE = re.compile(r"(?i)[ ,]{1,2}(?:citat|riportat|indicat|scritt|contenut|spiegat)[oaie] (?:dal|nel|sul) manuale(?: di jack)?\b(?! d[ei'])")


# «Jack analizza: bagno che perde, idraulico chiede saldo. Prima di pagare…»: parla di se' a voce alta (24/12/2026).
_JACK_RAGIONA = re.compile(r"\A\s{0,20}Jack (?:analizza|ragiona|riflette|valuta|pensa|controlla|risponde|legge)\b[^\n.!?]{0,200}[.!?\n]\s{0,20}(?=[A-ZÀ-Ý*#«\d])")


# «Qui sono elencate solo le regole per il campeggio, quindi non si applicano al tuo viaggio. Le ignoro e preparo la lista»: parla di una scheda che chi legge non vede.
_LE_IGNORO = re.compile(r"(?i)\b(?:le|li|la|lo) ignoro\b|\bqui (?:sono|ci sono) (?:elencat\w+ |riportat\w+ )?solo\b")


# «…, usando le informazioni che trovi nel manuale (ma senza citarlo).»: un'istruzione per lui finita nella risposta (24/12/2026).
_USANDO_IL_MANUALE = re.compile(r"(?i)[ ,]{1,2}(?:usando|utilizzando|seguendo|in base a|basandomi su|sulla base di|partendo da)(?: \w+){1,4}? (?:che (?:trovi|trovo|ho|hai|ci sono|sono) )?(?:nel|dal|del|sul) manuale(?: di jack)?\b(?! d[ei'])(?: ?\([^()\n]{0,60}\))?")
_IL_MANUALE_DICE = re.compile(r"(?im)(?P<prima>^[-*•> \t]*|[.!?] )il manuale(?: di jack)? (?:dice|spiega|riporta|indica|ricorda) che (?P<segni>[*_«\"]{0,3})(?P<poi>\w)")
_HO_VERIFICATO_SUL_MANUALE = re.compile(r"(?im)(?:^|(?<=[.!?]) )(?:ho|abbiamo) (?:verificat|controllat|ricavat|pres)[oaie] [^.!?\n]{0,60}(?:nel|dal|del|sul|col|con il) manuale(?: di jack)?\b(?! d[ei'])[^.!?\n]{0,160}[.!?]?")


def _senza_manuale(testo: str, chiesto: str) -> str:
    inizio, _, resto = testo.partition("\n\n")
    if len(inizio) <= 500 and re.search(r"(?i)\bignoro\b", inizio) and len(resto) >= 80 and _LE_IGNORO.search(inizio):
        tenute = [f for f in re.split(r"(?<=[.!?…])\s+", inizio) if not _LE_IGNORO.search(f)]
        testo = "\n\n".join(x for x in (" ".join(tenute), resto) if x)
    if testo.lstrip().startswith("Jack ") and "jack" not in chiesto.lower():
        resto = _JACK_RAGIONA.sub("", testo)
        testo = resto if len(resto) >= 40 else testo
    if "manuale" not in testo.lower() or re.search(r"(?i)manual|istruzion|libretto", chiesto):
        return testo
    testo = re.sub(r"(?i)\b(segui) i passi del manuale\b(?! d[ei'])", r"\1 questi passi", _DAL_MANUALE.sub("", _USANDO_IL_MANUALE.sub("", testo)))
    testo = _IL_MANUALE_DICE.sub(lambda m: m["prima"] + m["segni"] + m["poi"].upper(), testo)
    testo = _HO_VERIFICATO_SUL_MANUALE.sub("", testo).strip() or testo
    return _COME_DICE_IL_MANUALE.sub(lambda m: (" " if m["dopo"] else ", ") + m["poi"] if m["prima"] else m["poi"].upper() if m[0][:1].isupper() else m["poi"], testo)


def pulita(testo: str, chiesto: str) -> str:
    """Una risposta arrivata intera, senza il ragionamento in cima. Se resterebbe vuota, com'era."""
    f = Filtro(({"role": "user", "content": chiesto or ""},))
    if not isinstance(testo, str) or _INIZIO.search(testo):
        return testo
    return _senza_manuale((f.metti(testo) + f.fine()).strip() or testo, chiesto or "")


def sistema(messaggio: dict, messages=(), tools=None, tagliata: bool = False) -> bool:
    """La stessa cosa su un messaggio arrivato intero (formato OpenAI): toglie dal testo le chiamate e le mette al loro posto;
    «chiamata_rotta» se ce n'era una che non si legge. Vero = era tagliata, ma si va avanti lo stesso (vedi aggiungi)."""
    testo = messaggio.get("content")
    if not isinstance(testo, str) or not testo:
        return False
    f = Filtro(messages, tools, risposta=False)
    messaggio["content"] = f.metti(testo) + f.fine()
    return aggiungi(messaggio, f, tagliata)


def aggiungi(messaggio: dict, f: Filtro, tagliata: bool = False) -> bool:
    """Le chiamate trovate dal filtro dentro il messaggio, se il servizio non le ha gia' lette lui. tagliata: la risposta e' finita
    per lunghezza, quindi forse a meta' della chiamata: non parte. Se pero' ne aveva scritte altre prima, a modo suo, quelle sono intere: parte la prima, e della lunghezza non importa piu' (vero)."""
    if messaggio.get("tool_calls"):
        if f.guarda and isinstance(messaggio.get("content"), str):
            messaggio["content"] = chiamate_scritte.togli(messaggio["content"], f.noti).strip()   # quello che dice intanto si vede fra i passaggi
        return False
    f.a_meta = f.a_meta or tagliata
    if chiamate := f._a_modo_suo() if tagliata else f.chiamate():
        messaggio["tool_calls"] = chiamate
        if not f.dentro:
            messaggio["content"] = None
        return tagliata
    if f.dentro or f.guasta or tagliata and f.partita:
        messaggio["chiamata_rotta"] = f.guasta if f.guasta not in ("", "rotta") and not tagliata else True
    if f.inventata:
        messaggio["content"] = ""
    if f.guarda and isinstance(messaggio.get("content"), str):
        messaggio["content"] = chiamate_scritte.togli(messaggio["content"], f.noti)   # quella che non e' partita, in chat non ci resta
    return False


# ------------------------------------------------------------------------------------------------ leggere una chiamata
def _schemi(tools) -> dict[str, dict]:
    return {t["function"]["name"]: t["function"].get("parameters") or {} for t in tools or [] if t.get("function", {}).get("name")}


def _json(testo: str):
    """Il primo oggetto o elenco JSON del testo, anche scritto alla maniera di Gemma ({query: <|"|>…<|"|>}). None se non c'e'."""
    inizio = min((i for i in (testo.find("{"), testo.find("[")) if i >= 0), default=-1)
    if inizio < 0:
        return None
    testo = testo[inizio:]
    for prova in (testo, _alla_gemma(testo)):
        try:
            return json.JSONDecoder(strict=False).raw_decode(prova)[0]
        except ValueError:
            continue
    return None


def _alla_gemma(testo: str) -> str:
    testo = re.sub(r'<\|"\|>(.*?)<\|"\|>', lambda m: json.dumps(m[1], ensure_ascii=False), testo, flags=re.S)
    return re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', testo)


def _valore(testo: str, tipo: str):
    """Nei formati a etichette tutto e' testo: numeri, si'/no ed elenchi tornano quello che lo strumento si aspetta."""
    testo = testo.strip()
    if tipo in ("integer", "number", "boolean", "array", "object"):
        try:
            return json.loads(testo.lower() if tipo == "boolean" else testo)
        except ValueError:
            return testo
    return testo


def _nome_di(dati: dict) -> str:
    funzione = dati.get("function")
    return str(dati.get("name") or dati.get("tool") or (funzione.get("name") if isinstance(funzione, dict) else funzione) or "")


def _chiamata(nome: str, argomenti, schemi: dict[str, dict]) -> dict | None:
    if isinstance(argomenti, str):
        argomenti = _json(argomenti)
    if not isinstance(argomenti, dict):
        return None
    if nome not in schemi and _ALTRI_NOMI.get(nome) in schemi:
        nome = _ALTRI_NOMI[nome]
        if "query" not in argomenti:
            argomenti = {"query": next((v for v in argomenti.values() if isinstance(v, str)), "")}
    if not nome and argomenti:
        chiavi = set(argomenti)
        nome = next((n for n in _SE_MANCA_IL_NOME if n in schemi and set(schemi[n].get("required") or ["?"]) <= chiavi <= set(schemi[n].get("properties") or ())), "")
    if nome not in schemi:
        return None
    return {"id": f"call_{secrets.token_hex(4)}", "type": "function", "function": {"name": nome, "arguments": json.dumps(argomenti, ensure_ascii=False)}}


def _da_json(dati, schemi: dict[str, dict]) -> list[dict]:
    fuori = []
    for d in dati if isinstance(dati, list) else [dati]:
        if not isinstance(d, dict):
            continue
        funzione = d["function"] if isinstance(d.get("function"), dict) else d
        argomenti = next((funzione[k] for k in ("arguments", "parameters", "args", "input") if k in funzione), None)
        nome = _nome_di(d)
        fuori.append(_chiamata(nome, argomenti if argomenti is not None else {} if nome else d, schemi))
    return [c for c in fuori if c]


def _come_python(testo: str, schemi: dict[str, dict]) -> dict | None:
    """ricerca_web(query="orari museo"), anche dentro print(…) o con .call(…)."""
    if not (m := re.search(r"\b([A-Za-z_]\w*)(?:\.call)?\(", re.sub(r"\bprint\(", " ", testo))) or m[1] not in schemi and m[1] not in _ALTRI_NOMI:
        return None
    resto = testo[testo.index(m[1]):]
    for fine in sorted((i + 1 for i, c in enumerate(resto) if c == ")")):
        try:
            nodo = ast.parse(resto[:fine].replace(".call(", "(", 1), mode="eval").body
            nomi = list(schemi.get(_ALTRI_NOMI.get(m[1], m[1]), {}).get("properties") or ())
            argomenti = {**dict(zip(nomi, (ast.literal_eval(a) for a in nodo.args))), **{k.arg: ast.literal_eval(k.value) for k in nodo.keywords if k.arg}}
        except (SyntaxError, ValueError, AttributeError):
            continue
        return _chiamata(m[1], argomenti, schemi)
    return None


# «_pc_file_cambia{"azione": "copia", …}_», e sotto «il file ora contiene tutti i capitoli»: la chiamata giusta, scritta invece che fatta. Non era partito niente (26/12/2026).
_SU_UNA_RIGA = re.compile(r"(?m)^[ \t>*_`«•-]{0,8}(?P<nome>[a-z]{2,20}(?:_[a-z0-9]{1,20}){1,4})(?=[ \t]{0,3}\{)")
_NON_CONTANO = ("spiegazione", "mi_aspetto", "serie")


def _in_mezzo_al_testo(testo: str, schemi: dict[str, dict], messages) -> list[dict]:
    """Le chiamate vere, coi loro dati, scritte su una riga loro. Non quelle che ha gia' fatto (le racconta), ne' se sotto c'e' una domanda (le propone)."""
    fuori: list[dict] = []
    for m in _SU_UNA_RIGA.finditer(testo[:20_000]):
        dati = _json(testo[m.end():]) if m["nome"] in schemi else None
        if not isinstance(dati, dict) or not dati or not set(dati) <= {*(schemi[m["nome"]].get("properties") or ()), *_NON_CONTANO}:
            continue
        if (m["nome"], _senza_spiegazioni(dati)) not in _gia_fatte(messages):
            fuori.append(_chiamata(m["nome"], dati, schemi))
    if fuori and re.search(r"\?[\s*_»\")]{0,6}\Z", testo):
        return []
    return [c for c in fuori if c][:_MASSIMO]


def _senza_spiegazioni(dati: dict) -> str:
    return json.dumps({k: v for k, v in dati.items() if k not in _NON_CONTANO}, ensure_ascii=False, sort_keys=True)


def _gia_fatte(messages) -> list[tuple[str, str]]:
    """Le chiamate partite da quando l'utente ha scritto l'ultima volta."""
    fatte: list[tuple[str, str]] = []
    for m in reversed(messages or ()):
        if m.get("role") == "user" and not e_una_nota(m.get("content")):
            break
        for c in m.get("tool_calls") or ():
            f = c.get("function") or {}
            dati = _json(str(f.get("arguments") or ""))
            if isinstance(dati, dict):
                fatte.append((str(f.get("name") or ""), _senza_spiegazioni(dati)))
    return fatte


_TUTTA_UNA_CHIAMATA = re.compile(r"(?s)(?:call:\s*|functions\.)?([A-Za-z_]\w*)\s*(?:\(.*\)|\{.*\})")
_CHIAMA = re.compile(r"<\|?tool_calls?\|?>|<\|tool_call_start\|>|<function_call>|<\|function_call\|?>|<start_function_call>|\[TOOL_CALLS\]|<\|python_tag\|>|"
                     r"<\|channel\|>commentary|```tool_\w+|(?=<function=)|(?=<invoke name=)|(?=\bto=functions\.)|<｜tool▁calls?▁begin｜>")
_NOME = re.compile(r"<function=\s*\"?([\w.-]+)|<invoke name=\"([\w.-]+)\"|\bfunctions\.([\w-]+)|<｜tool▁sep｜>([\w.-]+)|\bcall:\s*([\w.-]+)\s*\{|^\s*([A-Za-z_][\w.-]*)\s*(?:\[ARGS\]|\n?\s*<arg_key>|\n?\s*<parameter|\s*\{)")
_PARAMETRO = re.compile(r"<parameter(?:=\s*\"?([\w.-]+)\"?|\s+name=\"([\w.-]+)\")\s*>(.*?)(?=</parameter>|<parameter[ =]|</function>|</invoke>|</tool_call>|\Z)|"
                        r"<arg_key>(.*?)</arg_key>\s*<arg_value>(.*?)(?=</arg_value>|\Z)", re.S)


def leggi(scritta: str, tools) -> list[dict]:
    """Le chiamate scritte nel testo → [{"id", "type", "function": {"name", "arguments"}}]. Quelle che non si leggono non ci sono."""
    schemi = _schemi(tools)
    fuori: list[dict] = []
    for pezzo in _CHIAMA.split(_INVENTA_IL_RISULTATO.split(scritta, maxsplit=1)[0]):
        if not pezzo or not pezzo.strip(" \n>|"):
            continue
        m = _NOME.search(pezzo)
        nome = next((g for g in m.groups() if g), "") if m else ""
        parametri = _PARAMETRO.findall(pezzo)
        if parametri:
            tipi = {k: str(v.get("type") or "") for k, v in (schemi.get(nome, {}).get("properties") or {}).items() if isinstance(v, dict)}
            coppie = {(a or b or c).strip(): (d if (a or b) else e) for a, b, d, c, e in parametri}
            trovate = [_chiamata(nome, {k: _valore(v, tipi.get(k, "")) for k, v in coppie.items()}, schemi)]
        else:
            dati = _json(pezzo[m.end() - (pezzo[m.end() - 1] == "{"):] if m else pezzo)
            if nome and isinstance(dati, dict) and not (_nome_di(dati) in schemi and ("arguments" in dati or "parameters" in dati)):
                trovate = [_chiamata(nome, dati, schemi)]
            elif dati is not None:
                trovate = _da_json(dati, schemi)
            else:
                trovate = [_come_python(pezzo, schemi)]
        fuori += [c for c in trovate if c]
    return fuori[:_MASSIMO]
