"""Le ricevute sotto la risposta: una riga per ogni azione vera, scritta dal codice e mai dall'AI.

Stava in ai_router.py, diviso il 22/12/2026: li' i nomi restano gli stessi (ai_router li importa da qui)."""
from __future__ import annotations

import re
from datetime import datetime

from . import codice, formato, voce_veloce
from . import testo_in_chat
from . import tempo
from . import voce
from .richieste_leggere import (
    _SOLO_GUARDA, _strumenti_del_quaderno,
)
from .verita import (
    _PROMETTE_DOPO, _azioni_fatte, _che_bugia, _fatte_in, _frase_a_vuoto, _frase_fatta, _ha_fatto_azioni, _la_verita, _senza_codice,
    _sull_invio, _tace, _taciuta, _voleva_solo_saperlo,
)


# --- Le ricevute (21/12) -------------------------------------------------------------------------------------------
# Sotto la risposta, una riga per ogni azione vera: «✓ Mail mandata da Gmail a giulia@...», «✓ Promemoria salvato:
# ...». Le scrive SOLO il codice, dopo che il servizio ha risposto di si' o dopo aver ricontrollato (il promemoria
# riletto dal database, il messaggio cercato sullo schermo del PC): mai il modello. Quando il controllo non riesce la
# ricevuta lo dice («⚠ ... non l'ho visto comparire nella chat»). Niente ricevuta = niente fatto: l'utente non deve
# piu' fidarsi delle parole di Jack, ha la prova. Foto, video e file non ne hanno: si vedono gia' sotto la risposta.
_MAX_RICEVUTE = 8
# Gli esiti che il codice delle app collegate, della vita di tutti i giorni e del Team scrive solo quando l'azione e'
# riuscita (dopo la risposta positiva del servizio): sono gia' la ricevuta.
_ESITO_RIUSCITO = re.compile(
    r"^(Mail mandata |Risposta mandata |Bozza (di risposta )?salvata |Mandate [1-9]\d* mail |Creato in |Evento aggiunto |"
    r"Aggiunta in |Fatto: «|Pagina «|Salvato: |Create \d+ schede |Musica ripartita|Sta suonando: |Volume al |"
    r"Eliminate davvero [1-9]|Archiviate [1-9]|Scritto a [1-9]|[A-Z][\w ]{2,30} [\d/-]+ creat[oa] per )")

_MAIL_NON_RICONTROLLATA = " (non ho potuto ricontrollarla)"

# Negli elementi dello schermo il testo scritto in una casella e' «(contiene «...»)»: un messaggio rimasto nella casella
# di scrittura (non partito) non deve sembrare un messaggio arrivato nella chat.
_DENTRO_CASELLA = re.compile(r"\(contiene «[^»]*»\)")


def _si_vede(inizio: str, testo_visto) -> bool:
    """L'inizio del messaggio compare sullo schermo, fuori dalle caselle di scrittura?"""
    if not inizio or not isinstance(testo_visto, str):
        return False
    return inizio in " ".join(_DENTRO_CASELLA.sub(" ", testo_visto).split()).lower()


def ricevute_della_risposta(stato: dict) -> list[dict]:
    ricevute = [{"testo": r["testo"] + (f" (×{r['volte']})" if r.get("volte", 1) > 1 else ""), "visto": r["visto"]}
                for r in stato.get("ricevute") or []]
    oltre = stato.get("ricevute_oltre") or []
    if oltre:
        tutte = all(oltre)
        ricevute.append({"testo": f"…e altr{'a 1 azione' if len(oltre) == 1 else f'e {len(oltre)} azioni'}"
                                  + (", controllat" + ("a" if len(oltre) == 1 else "e") if tutte else
                                     " (non tutte ricontrollate)"), "visto": tutte})
    return ricevute


_NEL_SITO = frozenset(("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_tasti"))
_NON_PARTITO = re.compile(r"\s*(?:PC\w{0,20}: )?(?:Errore|NON |FERM|PAUSA|SENZA EFFETTO|BLOCCAT|L'utente NON)")
_HA_RISPOSTO = re.compile(r"PREMUTO «|ha risposto|\b(?:MANDATO|SALVATO)\b|avvisa:")
_DOVE = re.compile(r"\((?:https?://)?(?:www\.)?([^/\s()]{3,120})([^\s()]{0,400})\)")
# Per leggere un prezzo si apre anche «Compra i biglietti»: se non ha scritto niente ed e' solo cambiata pagina, non ha comprato niente. E per arrivarci si toglie l'avviso dei cookie.
_APRE_UNA_PAGINA = re.compile(r"(?i)\W{0,6}(?:compra|acquist|prenot|ordin|richied|calcol|bigliett|buy|book|order|shop|kauf|buch|bestell|réserv|reserv|achet)")
_AVVISO = re.compile(r"(?i)\W{0,6}(?:rifiut\w{0,3}|accett\w{0,3}|solo|continua senza|chiudi|ho capito|ok|reject|decline|accept|got it|close)(?: (?:tutt[oi]|e chiudi|i|i cookie|cookies?|necessari|essenziali|tecnici|all|accettare)){0,3}\W{0,6}$")


def _ha_solo_guardato(stato: dict) -> bool:
    """Ha girato nelle pagine di un sito, e basta: non c'e' niente da controllare, e niente che possa partire due volte (30/12/2026). Nel dubbio no, e l'avviso resta."""
    fatte, fatti = _azioni_fatte(stato), stato.get("fatti_pc") or ()
    if fatte - _NEL_SITO or not fatti and fatte != {"pc_browser_apri"} or any(stato.get(k) for k in ("moduli_spediti", "gia_concluso", "senza_conferma", "rifiutato", "tappe")) or len(fatti) >= 60:   # i piu' vecchi non ci sono piu', e nelle tappe di prima puo' aver mandato qualcosa
        return False
    from . import chiamate_scritte, lo_fa_jack, voci_che_mostrano   # qui: si appoggiano a mezzo programma
    sapere, dove, scritto = lo_fa_jack._cerca_e_basta(stato), "", False
    for nome, a, esito in fatti:
        if nome not in _NEL_SITO or _NON_PARTITO.match(str(esito)):
            continue
        qui = m[0] if (m := _DOVE.search(str(esito)[:700])) else dove
        voce = m[1] if (m := re.search(r'"nome": "((?:[^"\\]|\\.){0,200})', str(a))) else ""
        if _HA_RISPOSTO.search(str(esito)):
            return False
        if nome == "pc_browser_clicca" and not (voci_che_mostrano.innocuo(voce) or chiamate_scritte._SI_RIPREME.fullmatch(voce) or sapere and (_AVVISO.match(voce) or qui != dove and (not voce or _APRE_UNA_PAGINA.match(voce)))):
            return False
        if nome in ("pc_browser_scrivi", "pc_browser_tasti"):   # le parole da cercare; in un modulo da mandare, invece, una parte e' fatta davvero
            scritto = True
        dove = qui
    return not scritto or sapere and not stato.get("concluso")


def _fin_qui(stato: dict) -> str:
    """Ha solo guardato: il dato, se era gia' nelle pagine lette; se no che cosa non gli e' riuscito. Prima erano «Ho già fatto una parte… Controlla a che punto è», e non c'era niente da controllare (30/12/2026)."""
    from . import lo_fa_jack, note_tradotte, pagina_del_dato   # qui: si appoggiano a mezzo programma
    ultima = next((str(e) for n, _a, e in reversed(stato.get("fatti_pc") or ()) if n.startswith("pc_browser_") and _DOVE.search(str(e)[:700])), "")
    sito, titolo = m[1].lower() if (m := _DOVE.search(ultima[:700])) else "", m[1] if (m := pagina_del_dato._TITOLO.search(ultima[:600])) else ""
    if (dato := pagina_del_dato.dillo(stato, "")) or (corta := pagina_del_dato.la_pagina(stato)):
        dato = dato or f"{corta}\n\n" + note_tradotte.nella_sua("Mi sono dovuto fermare prima di finire: se non basta, chiedimelo di nuovo tra poco.", stato.get("chiesto"))
        return re.sub(r"\s*\n\n", ". ", re.sub(r"\n- ", ", ", re.sub(r":\s*\n+- ", ": ", dato))) if stato.get("vocale") else dato
    if not sito:
        return ""
    if any(lo_fa_jack._NON_ENTRA.search(r) for r in (titolo, *pagina_del_dato.righe_di(ultima)[:4])):
        detto = f"Il sito {sito} non mi lascia entrare, e quello che cercavi non l'ho trovato."
    elif lo_fa_jack._cerca_e_basta(stato):
        detto = f"Ho aperto {sito}, ma mi sono dovuto fermare prima di trovare quello che cercavi. Chiedimelo di nuovo tra poco."
    else:
        detto = f"Ho aperto {sito}, ma mi sono dovuto fermare lì: non ho ancora mandato né cambiato niente. Chiedimelo di nuovo tra poco."
    return note_tradotte.nella_sua(detto, stato.get("chiesto"))


def _fatto_ma_interrotto(stato: dict) -> str:
    """Le AI non rispondono piu' (o qualcosa cade) DOPO un'azione riuscita: cosa dire al posto dell'errore; '' se non era
    ancora stato fatto niente. Prima arrivava «Non sono riuscito a rispondere» anche con la mail gia' partita: uno riprovava
    e la mandava due volte (22/12/2026). Le azioni vengono dalle ricevute, scritte dal codice: qui nessuna AI."""
    ricevute = ricevute_della_risposta(stato)
    if not ricevute and not _ha_fatto_azioni(stato):
        return ""
    fatte = [r["testo"] for r in ricevute if r["visto"]]
    dubbie = [r["testo"] for r in ricevute if not r["visto"]]
    if not ricevute:
        if stato.get("media"):
            return "Ecco qui. Non sono però riuscito a finire la risposta: se ti serviva altro, chiedimelo tra poco."
        if _ha_solo_guardato(stato) and (detto := _fin_qui(stato)):
            return detto
        return ("Ho già fatto una parte di quello che mi hai chiesto, ma non sono riuscito a finire. Controlla a che punto "
                "è, prima di chiedermelo di nuovo.")

    def elenco(testi: list[str]) -> str:
        if len(testi) == 1:
            return testi[0].rstrip(".") + "."
        return " ".join(t.rstrip(".") + "." for t in testi) if stato.get("vocale") else "\n".join(f"- {t}" for t in testi)

    pezzi = [elenco(fatte)] if fatte else []
    if dubbie:
        pezzi.append("Da controllare:" + (" " if len(dubbie) == 1 or stato.get("vocale") else "\n") + elenco(dubbie))
    if fatte and not dubbie and all(t.startswith(("Scritto in ", "Preventivo ", "Fattura in bozza ")) for t in fatte):   # una riga del Team: e' gia' tutto detto
        return (" " if stato.get("vocale") else "\n\n").join([*pezzi, "Se serviva altro, dimmelo."])
    pezzi.append("Poi non sono riuscito a finire la risposta. " + (
        "Prima di chiedermelo di nuovo controlla, così non parte due volte." if dubbie else
        "Se mancava altro, chiedimelo tra poco: quello che è già fatto non va rifatto."))
    return (" " if stato.get("vocale") else "\n\n").join(pezzi)


def azioni_per_registro(stato: dict) -> list[str]:
    """Gli strumenti usati in questa risposta, da salvare col messaggio: «posta_scrivi», «!pc_apri» (non riuscito)."""
    azioni = [("" if ok else "!") + nome for nome, ok in _strumenti_del_quaderno(stato)]
    azioni = (list(dict.fromkeys(azioni)) if stato.get("tappe") else azioni)[:20]   # un lavoro a tappe ha cento passi: conta quali strumenti, una volta sola
    if stato.get("media") and not any(not a.startswith("!") and not _SOLO_GUARDA.match(a) for a in azioni):
        azioni.append("immagine_o_file_creato")  # foto modificata subito, senza passare dal quaderno
    if stato.get("scaricati"):
        azioni.append("file_scaricato")
    if stato.get("mandato_davvero"):
        azioni.append("messaggio_mandato")
    return azioni


_REGISTRO_TESTA = ("\n\nREGISTRO DELLE TUE AZIONI (scritto dall'app, non da te: e' l'unica prova di cosa hai fatto "
                   "davvero nelle risposte di prima; non citarlo all'utente):\n")
_REGISTRO_CODA = ("Se in una risposta di prima hai detto di aver fatto qualcosa (mandato, creato, salvato, chiuso...) "
                  "che qui non risulta riuscito, NON l'hai fatto: se l'utente ne parla, ammettilo in una riga senza "
                  "difenderti e fallo adesso davvero, o di' onestamente che da qui non puoi.\n")

# «L'hai messo il promemoria?» (22/12/2026): non c'era, Jack lo metteva in quel momento e rispondeva «Fatto», come se ci
# fosse gia'. E l'ora, che nessuno aveva detto, la sceglieva senza dirlo.
_CHIEDE_SE_FATTO = re.compile(
    r"(?i)\b(?:hai|avevi)\s+(?:gi[aà]\s+|poi\s+|davvero\s+|anche\s+|per caso\s+|per[oò]\s+){0,2}(?:mess[oaie]|segnat[oaie]|creat[oaie]|impostat[oaie]|"
    r"salvat[oaie]|programmat[oaie]|aggiunt[oaie]|fatt[oaie]|attivat[oaie]|registrat[oaie]|mandat[oaie]|inviat[oaie]|spedit[oaie]|prenotat[oaie])\b"
    r"[^.!?]{0,80}\?|\b(?:c['’]\s?[eè]|risulta|[eè])\s+(?:gi[aà]\s+)?(?:(?:il|un|quel)\s+promemoria|(?:impostat|segnat|salvat|programmat|partit)[oa])\b[^.!?]{0,60}\?|"
    r"\b(?:did|have) you\s+(?:already\s+)?(?:set|create|add|save|sen[dt]|put|created|added|saved)\b[^.!?]{0,80}\?")
_L_HAI_FATTO_ADESSO = (" NOTA: l'utente ha chiesto se l'avevi gia' fatto. In questa chat non risulta: l'hai fatto adesso. Dillo per prima cosa, in "
                       "poche parole («No, {}»).")
# Vale solo se l'esito dice che la cosa e' stata fatta davvero, con questo strumento. Prima bastava usarne uno: a «hai mandato il
# messaggio a Marco?» Jack apriva WhatsApp per guardare e gli arrivava «l'hai fatto adesso», una bugia (22/12/2026). Lo stesso con una
# bozza o con un «no» alla conferma. I messaggi mandati dal PC non ne hanno bisogno: l'utente li ha appena confermati.
_CHIEDE_SE_MANDATO = re.compile(r"(?i)mandat|inviat|spedit|partit|\bsen[dt]\b")
_MANDATO_ADESSO = re.compile(r"Mail mandata |Risposta mandata |Mandate [1-9]\d* mail ")
_FATTO_ADESSO = re.compile(
    r"Promemoria creato |Chiamata programmata |Evento aggiunto |Aggiunta(?: in |\.)|Creato in |Pagina «[^»\n]*» scritta in |Playlist «|Bozza (?:di risposta )?salvata |"
    r"Registrato: |Salvato(?:: | nel diario)|Create [1-9]\d* schede |Ogni giorno alle |App online |Immagine generata |Video generato |"
    r"[A-Z][\w /-]{2,60} creat[oa](?: per |: il pulsante)")


def _fatto_solo_adesso(stato: dict, nome: str, esito: str) -> str:
    chiesto, gia = stato.get("chiesto"), stato.get("fatte_in_chat") or ()
    domanda = _CHIEDE_SE_FATTO.search(chiesto[:400]) if isinstance(chiesto, str) and not stato.get("detto_adesso") else None
    if not domanda or nome in gia:
        return ""
    if _MANDATO_ADESSO.match(esito):
        fatto, come = "_mandato" not in gia, "non era ancora partita: l'ho mandata adesso"
    else:  # a «l'hai mandato?» un promemoria o una bozza non rispondono
        fatto, come = _FATTO_ADESSO.match(esito) and not _CHIEDE_SE_MANDATO.search(domanda[0]), "non c'era ancora: l'ho messo adesso"
    if not fatto:
        return ""
    stato["detto_adesso"] = True  # una volta sola, anche se le azioni sono tante
    return _L_HAI_FATTO_ADESSO.format(come)


def _ora_scelta_da_jack(stato: dict, quando) -> str:
    """La nota per un promemoria a un'ora che nessuno ha detto: Jack la sceglie, ma lo dice."""
    try:
        scelta = datetime.fromisoformat(str(quando))
    except ValueError:
        return ""
    prima = [m["content"].split("\n\n[Nota dell'app", 1)[0] for m in stato["messages"]
             if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str) and not m["content"].startswith("(Controllo automatico")]
    da_lui = tempo.ora_scelta_da_jack(str(stato.get("chiesto") or ""), prima[-6:], scelta)
    if da_lui is False:
        return ""
    return (" NOTA: l'utente non ha detto a che ora, l'hai scelta tu. Nella risposta di' che ora hai messo, che l'hai scelta tu e che se ne vuole "
            "un'altra la cambi." if da_lui else " Se l'utente non ha detto un'ora precisa, di' che l'hai scelta tu e che la puoi cambiare.")


def _registro_azioni(history: list[dict], contestato: bool) -> tuple[str, set[str]]:
    """(il registro per le istruzioni, le azioni riuscite davvero nelle ultime 4 risposte di Jack). Il registro c'e'
    solo quando serve: l'utente contesta, o una delle ultime risposte dice di aver fatto qualcosa (di solito non
    costa niente: e' una regola sul testo). Le azioni servono ai controlli: «l'ho mandata alle 10» detto due risposte
    dopo la mail vera e' vero (prima contava solo l'ultima risposta, e la frase vera spariva)."""
    risposte = [(i, m) for i, m in enumerate(history) if m.get("role") == "assistant"][-4:]
    if not risposte:
        return "", set()
    fatto_prima = set().union(*(_fatte_in(m) for _i, m in risposte if isinstance(m.get("azioni"), list)))
    con_registro = [(i, m) for i, m in risposte if isinstance(m.get("azioni"), list)]
    if not con_registro or not (contestato or any(_frase_fatta(m.get("content")) for _i, m in con_registro)):
        return "", fatto_prima
    righe = []
    for i, m in con_registro:
        quanto = sum(1 for x in history[i + 1:] if x.get("role") == "assistant")
        quando = "la tua ultima risposta" if quanto == 0 else f"la tua risposta di {quanto + 1} risposte fa"
        inizio = " ".join(str(m.get("content") or "").split())[:90]
        fatti = [a for a in m["azioni"] if not a.startswith("!") and not _SOLO_GUARDA.match(a)]
        guardati = [a for a in m["azioni"] if not a.startswith("!") and _SOLO_GUARDA.match(a)]
        falliti = [a[1:] for a in m["azioni"] if a.startswith("!")]
        prove = [("✓ " if r.get("visto") else "⚠ ") + str(r.get("testo") or "")[:120]
                 for r in m.get("ricevute") or [] if isinstance(r, dict)]
        if not m["azioni"]:
            esito = "NESSUNO strumento usato: non hai fatto nessuna azione"
        else:
            esito = "; ".join(x for x in (
                "azioni riuscite: " + ", ".join(fatti) if fatti else "nessuna azione riuscita",
                "solo letture: " + ", ".join(guardati) if guardati else "",
                "NON riuscite: " + ", ".join(falliti) if falliti else "") if x)
        if prove:
            esito += "; ricevute dell'app: " + " | ".join(prove[:5])
        righe.append(f"- {quando} («{inizio}…»): {esito}\n")
    return _REGISTRO_TESTA + "".join(righe) + _REGISTRO_CODA, fatto_prima


_CREDIGLI_SEMPRE = ("\n\nATTENZIONE: l'utente dice che non hai fatto quello che avevi detto, o che hai detto il falso. "
                    "Ha ragione finche' non hai una prova: le tue risposte di prima NON sono una prova, solo il "
                    "registro delle azioni e quello che vedi adesso con gli strumenti. Se l'azione non risulta "
                    "riuscita, di' in una riga «Hai ragione, non l'avevo fatto», senza difese, e falla adesso davvero "
                    "con lo strumento giusto; se nessuno strumento puo' farla, dillo onestamente e spiega cosa puo' "
                    "fare lui. Non ripetere mai che l'hai fatto senza prova.")

# Jack diceva «Sono Jack, sviluppato da NVIDIA» (21/12): il modello sotto ripete quello che ha imparato su di se'.
_MODELLI = (r"Nemotron|ChatGPT|GPT[\w.-]*|Claude|Gemini|Gemma|Llama|Mistral|Mixtral|Qwen|DeepSeek|GLM[\w.-]*|Grok|"
            r"Kimi")
_MARCHI = (_MODELLI + r"|NVIDIA|OpenAI|Anthropic|Google|DeepMind|Meta|Alibaba|Zhipu|xAI|Groq|Microsoft|Cohere|"
           r"OpenRouter|Cloudflare|Moonshot")
_FATTO_DA = r"(?:creat|sviluppat|addestrat|realizzat|progettat|costruit|programmat|allenat)[oa]"
_FATTO_DA_ATTIVO = r"(?:creat|sviluppat|addestrat|realizzat|progettat|costruit|programmat|allenat|fatt)[oa]"
# Solo frasi in prima persona e al singolare: «i modelli Gemini sono stati sviluppati da Google», «sono andato su
# Google», «sono arrivato alla meta» restano.
_IDENTITA_SBAGLIATA = re.compile(
    r"(?i)\b(?:io sono|sono|mi chiamo|il mio nome (?:e'|è))\s+(?:(?:un|una|il|chiamato|anche|solo|davvero|"
    r"in realt[aà]|in realta')\s+)?"
    r"(?:modello\s+(?:linguistico\s+|di\s+\w+\s+(?:artificiale\s+)?)?)?(?:" + _MODELLI + r")\b|"
    r"\b(?:sono|mi hanno|mi ha)\s+(?:(?!(?:è|e')\s)[\w,'’-]+\s+){0,4}?" + _FATTO_DA + r"\s+(?:da|dal team di|dai ricercatori di|"
    r"presso)\s+(?:[\w'’-]+\s+){0,2}?(?:" + _MARCHI + r")\b|"
    # «Mi ha creato OpenAI», «mi hanno sviluppato quelli di Google» (senza «da»).
    r"\bmi\s+(?:ha|hanno)\s+" + _FATTO_DA_ATTIVO + r"\s+(?:[\w'’-]+\s+){0,3}?(?:" + _MARCHI + r")\b|"
    # «Sono un prodotto di OpenAI», «sono un modello di Google», «sono l'assistente di Meta».
    r"\bsono\s+(?:un|una|il|l['’])\s*(?:prodotto|modello|assistente|creazione|progetto|chatbot|ia|ai)\b"
    r"(?:\s+[\w'’-]+){0,3}?\s+(?:di|della|del|dello|da)\s+(?:[\w'’-]+\s+){0,1}?(?:" + _MARCHI + r")\b|"
    r"\bsono\s+(?:[\w,'’-]+\s+){0,3}?basat[oa]\s+(?:su|sul|sulla|sui)\s+(?:[\w'’-]+\s+){0,3}?(?:" + _MARCHI + r")\b|"
    r"\b(?:I am|I'm|my name is)\s+(?:[\w,'’-]+\s+){0,3}?(?:" + _MODELLI + r")\b|"
    r"\b(?:I was|I've been|I have been|I'm|I am)\s+(?:[\w,'’-]+\s+){0,4}?(?:created|developed|trained|built|made|"
    r"designed|powered|run|based)\s+(?:by|on)\s+(?:[\w-]+\s+){0,2}?(?:" + _MARCHI + r")\b|"
    # Le altre lingue (Jack risponde nella lingua dell'utente): «Soy Llama», «Je suis Gemini, créé par Google»,
    # «Ich bin ein Modell, entwickelt von Google», «Fui creado por OpenAI», «Sou um modelo criado pelo Google».
    r"\b(?:soy|me\s+llamo|je\s+suis|je\s+m['’]appelle|ich\s+bin|ich\s+hei(?:ß|ss)e|eu\s+sou|sou|me\s+chamo)\s+"
    r"(?:[\w,'’-]+\s+){0,3}?(?:" + _MODELLI + r")\b|"
    r"\b(?:fui|he\s+sido|soy|j['’]ai\s+été|je\s+suis|ich\s+wurde|ich\s+bin|eu\s+fui|sou)\s+(?:[\w,'’-]+\s+){0,4}?"
    r"(?:cread[oa]|desarrollad[oa]|entrenad[oa]|cré[ée]e?|développ[ée]e?|entraîn[ée]e?|conçue?|entwickelt|erstellt|"
    r"trainiert|criad[oa]|desenvolvid[oa]|treinad[oa])\s+(?:por|par|von|pel[oa]|by)\s+(?:[\w-]+\s+){0,2}?(?:"
    + _MARCHI + r")\b")
# «Uso Claude», «funziono con Gemini», «lavoro con diversi modelli, tra cui GPT e Llama», «Jack si basa su GPT»: i
# modelli che ci sono sotto non si nominano mai (si' come argomento: «GPT e' di OpenAI», «confrontiamo Gemini e Claude»).
_MODELLI_NOMINATI = re.compile(
    r"(?i)\b(?:uso|utilizzo|sfrutto|funziono\s+(?:con|grazie a|su|tramite)|giro\s+su|mi\s+baso\s+su|"
    r"sono\s+alimentat[oa]\s+da|dietro\s+di\s+me\s+c['’]?\s?[eè]|lavoro\s+con|"
    r"jack\s+(?:si\s+basa\s+su|funziona\s+con|usa|utilizza|lavora\s+con)|il\s+mio\s+modello(?:\s+di\s+base)?\s+(?:e'|è)|"
    r"sotto\s+il\s+cofano\s+c['’]?\s?[eè]|il\s+modello\s+che\s+(?:mi\s+fa\s+funzionare|uso|mi\s+muove|"
    r"c['’]?\s?[eè]\s+dietro|sta\s+dietro))\s+(?:[\w,'’-]+\s+){0,6}?(?:" + _MODELLI + r")\b|"
    r"\bI\s+(?:use|run on|am powered by|work with)\s+(?:[\w,'’-]+\s+){0,4}?(?:" + _MODELLI + r")\b")
_CHI_SONO = "Sono Jack, creato da Lorenzo Cruciani e Gianluca Neroni."
_CON_PIU_MODELLI = "Lavoro con diversi modelli di intelligenza artificiale, scelti di volta in volta."


def _identita_vera(frase: str) -> str:
    """La frase giusta al posto di una che dice chi e' Jack in modo falso, o che nomina i modelli che usa; "" se la
    frase va bene."""
    if _IDENTITA_SBAGLIATA.search(frase):
        return _CHI_SONO
    if _MODELLI_NOMINATI.search(frase):
        return _CON_PIU_MODELLI
    return ""


def correggi_identita(testo: str) -> str:
    """Le frasi in cui Jack dice di essere un altro modello o di un'altra azienda diventano «Sono Jack, creato da
    Lorenzo Cruciani e Gianluca Neroni.», quelle che nominano i modelli che usa «Lavoro con diversi modelli...» (una
    volta sola ciascuna). Il codice e le frasi su altri («GPT e' di OpenAI») restano."""
    if not isinstance(testo, str) or not _identita_vera(_senza_codice(testo)):
        return testo
    righe, codice, detti = [], False, set()
    for riga in testo.split("\n"):
        if riga.lstrip().startswith("```"):
            codice = not codice
        if codice or riga.lstrip().startswith("```") or not _identita_vera(riga):
            righe.append(riga)
            continue
        frasi = []
        for f in re.split(r"(?<=[.!?…])\s+", riga):
            vera = _identita_vera(f)
            if not vera:
                frasi.append(f)
            elif vera not in detti:
                frasi.append(vera)
                detti.add(vera)
        righe.append(" ".join(frasi))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip() or _CHI_SONO


# «Quanto dura il latte aperto?» «Sono Jack, creato da Lorenzo Cruciani e Gianluca Neroni.»: vero, ma nessuno l'aveva chiesto (24/12/2026).
_SI_PRESENTA = re.compile(r"(?i)\W*(?:ciao\W+)?(?:io\s+)?(?:sono|mi\s+chiamo)\s+jack\b[^.!?\n]{0,80}?\bcreat\w+\s+da\s+lorenzo\s+cruciani\s+e\s+gianluca\s+neroni\W*")
_E_SI_OFFRE = re.compile(r"(?i)\W*(?:ciao|piacere|dimmi(?:\s+pure)?|(?:in\s+(?:che\s+)?cosa|come)\s+(?:ti\s+)?posso\s+(?:aiutar(?:ti|e)|esserti\s+utile)(?:\s+oggi)?|"
                         r"(?:che\s+)?cosa\s+posso\s+fare\s+per\s+te(?:\s+oggi)?)\W*")
# Larga apposta: nel dubbio la frase resta.
_CHIEDE_DI_LUI = re.compile(r"(?i)\b(?:chi|ti|te|tu|tuo|tua|tuoi|tue|sei|siete|voi|vi|nome|jack|lorenzo|cruciani|gianluca|neroni|modell\w+|robot|uman[oaie]|intelligenz\w+|bot|ai|ia|"
                            r"chatbot|assistente|presenta\w*|ciao|salve|ehi|hey|buon\s?giorno|buona\s?sera)\b|\b(?:creat|programmat|svilupp|inventat|costruit)")


def _senza_chiederlo(chiesto) -> bool:
    return isinstance(chiesto, str) and len(chiesto.split()) >= 3 and not voce.lingua_certa(chiesto) and not _CHIEDE_DI_LUI.search(chiesto)


def si_presenta_a_vuoto(testo, chiesto) -> bool:
    """Tutta la risposta e' chi e' Jack (con o senza «come posso aiutarti?») e l'utente aveva chiesto altro: vale come nessuna risposta."""
    if not isinstance(testo, str) or not _senza_chiederlo(chiesto):
        return False
    frasi = [f for f in re.split(r"(?<=[.!?…])\s+", testo.strip()) if f.strip()]
    return any(_SI_PRESENTA.fullmatch(f) for f in frasi) and all(_SI_PRESENTA.fullmatch(f) or _E_SI_OFFRE.fullmatch(f) for f in frasi)


# A voce veloce Jack non ha strumenti (le richieste che ne hanno bisogno vanno per la strada normale): ogni «ho mandato»,
# «ho impostato» e' falso per forza. Una frase cosi' diventa questa, una volta sola, prima che la voce la dica.
_FATTO_A_VOCE = "Questo però non l'ho fatto davvero: se vuoi, chiedimelo e lo faccio."
# «Ti chiamo domani per sapere com'e' andata»: a voce veloce non c'e' nessun promemoria, nessuno chiamera'.
_PROMESSA_A_VOCE = "Però da solo più tardi non mi faccio vivo: se vuoi, chiedimi di metterti un promemoria."


def _filtro_voce(fatte_prima=frozenset(), chieste=frozenset(), usate_prima=frozenset(), stato=None, un_testo=False, detto=None):
    """Il controllo delle frasi della voce veloce (vedi voce_veloce._Uscita), una frase intera per volta: chi e' Jack
    (correggi_identita) e le azioni che a voce non ha fatto (qui non ci sono strumenti: passano solo le frasi sulle
    azioni vere delle risposte di prima, se l'utente non ne chiede una nuova). Le frasi ripetute spariscono: la
    correzione si dice una volta sola. stato: a voce con gli strumenti, la richiesta in corso (contano anche le azioni
    fatte adesso), o una funzione che la da' (la richiesta nasce dopo il filtro). un_testo: l'utente ha chiesto un racconto,
    una traduzione, un messaggio: le frasi del testo («ho chiuso la porta») non sono di Jack (testo_in_chat). detto: una funzione
    che da' quello che ha gia' detto in questa risposta («Non c'era ancora. L'ho mandato.» e' falso solo tutto insieme)."""
    gia: set = set()
    detta_la_verita = False

    def e_del_testo(st, intera: str) -> bool:
        vuole = un_testo or (isinstance(st, dict) and testo_in_chat.vuole_un_testo(
            st.get("chiesto"), [m for m in st.get("messages") or () if m.get("role") != "system"]))
        return bool(vuole and testo_in_chat.dentro_il_testo(intera))

    def filtro(frase: str, gia_detto: str = "") -> str:
        """frase: la parte trattenuta; gia_detto: l'inizio della stessa frase, gia' uscito (per le negazioni)."""
        nonlocal detta_la_verita
        if detta_la_verita:
            return ""  # «Riceverai una mail di conferma»: quello che segue viene dalla bugia
        intera = gia_detto + frase
        identita = _identita_vera(intera)
        if not gia_detto.strip() and (identita == _CHI_SONO or _SI_PRESENTA.fullmatch(intera)):
            di_adesso = stato() if callable(stato) else stato
            if isinstance(di_adesso, dict) and _senza_chiederlo(di_adesso.get("chiesto")):
                return ""  # se la risposta era solo questa, parla un'altra AI
        if identita:
            # L'inizio della frase e' gia' uscito a meta' («Il mio …»): la correzione si attacca come un ripensamento
            # («Ciao, » invece regge la frase giusta: «Ciao, sono Jack»).
            vera = (("… anzi: " + identita[:1].lower() + identita[1:])
                    if gia_detto.strip() and not re.search(r"[,;:]\s*$", gia_detto) else identita)
        elif falsa := (_frase_a_vuoto(st, intera) or (detto and _sull_invio(st, detto() + frase)[0]) if (st := (stato() if callable(stato) else stato)) is not None else
                       _frase_fatta(intera, (), fatte_prima, chieste, usate=set(usate_prima))):
            if e_del_testo(st, intera):
                return frase
            bugia = _che_bugia(st, falsa) if isinstance(st, dict) and isinstance(falsa, str) else ""
            detta_la_verita = bool(bugia) and tutto()
            vera = _PROMESSA_A_VOCE if _PROMETTE_DOPO.search(falsa) else _la_verita(st, bugia) if bugia else _FATTO_A_VOCE
        else:
            return frase
        if vera in gia:
            return ""
        gia.add(vera)
        return vera

    def tutto() -> bool:
        """Chiede se una cosa e' fatta: un «sì» puo' essere una bugia, quindi ogni frase si controlla prima di dirla."""
        st = stato() if callable(stato) else stato
        return isinstance(st, dict) and bool(st.get("pagamento") or st.get("chieste_se") or st.get("chieste_com_e") or _voleva_solo_saperlo(st))

    def in_fondo(detto_finora: str) -> str:
        """La risposta e' finita: se chiedeva di pagare o prenotare e nessuna frase ha detto che non e' fatto, lo si dice adesso. Lo stesso per una cosa
        provata e non riuscita."""
        nonlocal detta_la_verita
        st = stato() if callable(stato) else stato
        if detta_la_verita or not isinstance(st, dict):
            return ""
        if not _tace(st, detto_finora):
            return "" if (vera := _taciuta(st, detto_finora)) in gia else vera
        detta_la_verita = True
        return _la_verita(st, "pagamento")

    def apertura(inizio: str) -> str:
        """Le prime parole, senza il «Sì» o il «No» che direbbe il contrario di quello che segue."""
        st = stato() if callable(stato) else stato
        return formato.prima_parola(str(st.get("chiesto") or ""), inizio) if isinstance(st, dict) else inizio
    filtro.tutto, filtro.in_fondo, filtro.apertura = tutto, in_fondo, apertura
    return filtro


class _VoceFiltrata:
    """A voce, sul percorso normale (con gli strumenti), il testo esce a pezzi e la voce lo legge subito: prima le
    frasi false («ho mandato la mail», «sono Llama») si sentivano, e il controllo finale le toglieva solo dal testo
    salvato. Ora passano dallo stesso filtro della voce veloce (voce_veloce._Uscita): le frasi a rischio escono solo
    intere e controllate, le altre subito come prima. Si mette al posto della funzione degli eventi (_EVENTI)."""

    def __init__(self, cb):
        self.cb, self.stato = cb, None
        self.nuova()

    def nuova(self) -> None:
        self.testo = ""
        self.uscita = voce_veloce._Uscita(lambda t: self.cb("testo", t), _filtro_voce(stato=lambda: self.stato, detto=lambda: self.uscita.detto))

    def __call__(self, tipo: str, dato: str = "") -> None:
        if tipo == "testo":
            self.testo += dato or ""
            self.uscita.avanza(self.testo)
            return
        if tipo == "reset":  # la risposta ricomincia: si riparte da capo anche qui
            self.nuova()
        self.cb(tipo, dato)

    def fine(self) -> None:
        """La risposta e' finita: esce anche l'ultimo pezzo trattenuto."""
        self.uscita.avanza(self.testo, fine=True)
