"""I gesti sul PC che valgono come un comando: il server chiede all'utente prima di farli fare (23/12/2026).

Due tempi:
- prima(): quello che si capisce gia' dalla richiesta di Jack (apre un terminale, preme Win+R, ci scrive, avvia un programma da un
  percorso);
- dopo(): quello che ha visto solo il PC guardando la finestra vera (pc_guardia.py). Si ferma e lo dice con «permesso».
Col si' dell'utente il gesto parte con «comando_ok», che Jack non puo' mettere da solo. Lo stesso gesto non si chiede due volte: se il
PC non aveva toccato niente (davanti c'era altro) il si' vale ancora. comando(): lo stesso per i programmi che un progetto fa partire
da git (pc_git.py). autorizza: ai_router._autorizza, che conosce la modalita' scelta.
"""
from __future__ import annotations

import re

from . import collegamento_pc, estranei, gesti_delicati, pc_pagina, permessi_code

GUARDA_CHE_APRE = 17   # da questa controlla da se' che un percorso senza estensione sia davvero una cartella, prima di aprirlo
GUARDIA = 16      # da questa versione il programma sul PC guarda da se' la finestra vera (pc_strumenti.VERSIONE)
MASSIMO = 2000    # un comando piu' lungo non si legge tutto prima di dire di si'
TROPPO_LUNGO = ("Errore: scritto in un terminale quel testo e' un comando, ed e' troppo lungo perche' l'utente lo legga prima di dire di si'. "
                "Salvalo in un file e avvia il file.")
_DA_LI = " (da lì si comanda il PC)"
_FUORI = "Questo progetto fa partire altri programmi quando si usa git, o cambia dove vanno i dati. Se non riconosci queste righe, di' di no."
_GIT_NOTI: dict = {}  # (utente, chat, PC, cartella) -> i programmi che l'utente ha gia' accettato


def con_guardia(pc: dict | None, da: int = GUARDIA) -> bool:
    v = str((pc or {}).get("versione") or "")
    return v.isdigit() and int(v) >= da


async def _chiede(stato: dict, autorizza, dove: dict, rischio: str, comando: str, perche) -> str:
    """"" = si fa; altrimenti cosa rispondere a Jack."""
    if len(comando) > MASSIMO:
        return TROPPO_LUNGO
    if stato.get("permesso_dato") == comando:
        return ""
    no = await autorizza(stato, "comando", rischio, {**dove, "comando": comando, "perche": " ".join(str(perche or "").split())[:300]})
    if not no:
        stato["permesso_dato"] = comando
    return no


def _di_una_riga(riga: str) -> str:
    """Il rischio di quello che si scrive in un terminale: li' si chiede sempre, perche' non si sa che terminale e'."""
    rischio = permessi_code.rischio_comando(riga)
    return "normale" if rischio in ("lettura", "sicuro") else rischio


def _dimentica(stato: dict) -> None:
    for k in ("terminale_aperto", "riga_comando", "riga_prima", "cerca_start"):
        stato.pop(k, None)


def _scritta(stato: dict, riga: str) -> None:
    stato["riga_prima"], stato["riga_comando"] = stato.get("riga_comando") or "", riga


def com_e_andata(stato: dict, esito: dict) -> None:
    """Dopo un gesto col permesso: se il PC non ha toccato niente (davanti c'era altro, o il mouse serviva a un'altra chat) il si' vale
    ancora e la riga e' quella di prima; se l'ha fatto, il prossimo si chiede di nuovo."""
    if esito.get("ok"):
        stato.pop("permesso_dato", None)
    elif esito.get("cambiato") or esito.get("occupato"):
        stato["riga_comando"] = stato.get("riga_prima") or ""


async def prima(stato: dict, pc: dict, nome: str, argomenti: dict, autorizza, dove: dict, sito: bool = False, campo: str = "", chiesto: bool = False) -> tuple[str, bool]:
    """(cosa rispondere a Jack se non si fa, "" = si va avanti; il permesso c'e' gia', il PC non lo richieda).
    campo: il nome del campo in cui Jack sta per scrivere. chiesto: questo lavoro sul PC l'ha chiesto l'utente (in Auto): i suoi documenti e le sue
    cartelle si aprono senza domande, i programmi no."""
    perche = argomenti.get("spiegazione")
    if nome == "pc_apri":
        _dimentica(stato)  # aperto un altro programma: si scrive li', non nel terminale
        cosa = " ".join(str(argomenti.get("cosa") or "").split())
        rischio = gesti_delicati.apertura(cosa, sito)
        if not rischio or rischio == "normale" and chiesto and con_guardia(pc, GUARDA_CHE_APRE) and gesti_delicati.da_guardare(cosa):
            return "", False
        terminale = gesti_delicati.apre_terminale(cosa)
        no = await _chiede(stato, autorizza, dove, rischio, f"Apri {cosa}" + (_DA_LI if terminale else ""), perche)
        if terminale and not no:
            stato["terminale_aperto"] = True
        return no, not no
    if nome in ("pc_clicca", "pc_clicca_elemento", "pc_finestre", "pc_finestra_usa"):
        stato.pop("cerca_start", None)
        if con_guardia(pc):  # se davanti c'e' ancora il terminale lo dice il PC
            _dimentica(stato)
        return "", False
    tasti = " ".join(str(argomenti.get("tasti") or "").lower().split())
    if nome == "pc_premi_tasti" and not gesti_delicati.un_tasto(gesti_delicati.tasti_di(tasti)):
        return gesti_delicati.UN_TASTO.format(tasti=tasti), False
    if nome == "pc_premi_tasti" and len(tasti) != 1:
        return await _tasti(stato, autorizza, dove, tasti, perche, str(pc.get("sistema") or ""))
    if nome not in ("pc_scrivi_testo", "pc_premi_tasti"):
        return "", False
    testo = tasti if nome == "pc_premi_tasti" else str(argomenti.get("testo") or "")
    altro_campo = argomenti.get("sostituisci") or argomenti.get("numero") or argomenti.get("serie") and argomenti.get("nome")
    riga = ("" if altro_campo else str(stato.get("riga_comando") or "")) + testo
    if stato.get("terminale_aperto") or gesti_delicati.campo_di_terminale(campo):
        no = await _chiede(stato, autorizza, dove, _di_una_riga(riga), riga, perche)
    elif stato.get("cerca_start") and gesti_delicati.parte_da_solo(riga):
        no = await _chiede(stato, autorizza, dove, "pericoloso", f"Apri {riga}{_DA_LI}", perche)
        if not no:
            stato["terminale_aperto"] = True
    else:
        if stato.get("cerca_start"):
            stato["riga_comando"] = riga  # «c», poi «md»: nel menu Start conta quello che c'e' scritto alla fine
        return "", False
    if no:
        return no, False
    _scritta(stato, "" if argomenti.get("invio") else riga)
    return "", True


async def _tasti(stato: dict, autorizza, dove: dict, tasti: str, perche, sistema: str = "") -> tuple[str, bool]:
    che = gesti_delicati.tasti_da_comando(tasti, sistema)
    if che == "comando":  # Win+R (Esegui), Win+X (menu con il terminale): poi si scrive un comando
        no = await _chiede(stato, autorizza, dove, "pericoloso", f"Premi {tasti} (apre Esegui o il terminale)", perche)
        if not no:
            _dimentica(stato)
            stato["terminale_aperto"] = True
        return no, not no
    if che == "cerca":
        _dimentica(stato)
        stato["cerca_start"] = True
        return "", False
    if not gesti_delicati.esegue_nel_terminale(tasti):
        if set(gesti_delicati.tasti_di(tasti)) - {"sinistra", "destra", "left", "right", "inizio", "fine", "home", "end", "maiusc", "shift"}:
            stato.pop("riga_comando", None)  # con le frecce torna un comando di prima: quella riga l'utente non l'ha vista
        return "", False
    if not stato.get("terminale_aperto"):
        stato.pop("cerca_start", None)
        stato.pop("riga_comando", None)
        return "", False
    if set(gesti_delicati.tasti_di(tasti)) & {"v", "ins", "insert"}:
        no = await _chiede(stato, autorizza, dove, "pericoloso", "Incolla gli appunti nel terminale", perche)
    else:  # Invio: la riga l'utente l'ha gia' vista mentre si scriveva
        vista = stato.get("riga_comando")
        _scritta(stato, "")
        no = "" if vista else await _chiede(stato, autorizza, dove, "normale", f"Premi {tasti} nel terminale", perche)
    return no, not no


async def dopo(stato: dict, autorizza, dove: dict, esito: dict, a: dict) -> str:
    """Il PC si e' fermato prima del gesto. "" = l'utente dice di si': si ripete con «comando_ok»."""
    che, finestra = str(esito.get("permesso") or ""), " ".join(str(esito.get("dove") or "").split())[:200]
    riga = str(esito.get("riga") or a.get("testo") or "")
    if che == "elimina":
        return await _per_sempre(stato, autorizza, dove, esito, finestra, riga)
    if che == "terminale" and a.get("testo"):
        rischio, comando = _di_una_riga(riga), riga
    elif che == "terminale":
        rischio, comando = _di_una_riga(riga) if riga else "normale", f"Premi {a.get('tasti') or 'Invio'} in «{finestra}»" + (f"\n\n{riga}" if riga else "")
    elif che == "incolla":
        rischio, comando = "pericoloso", f"Incolla gli appunti in «{finestra}»"
    elif che == "programma":
        rischio, comando = gesti_delicati.apertura(finestra) or "normale", f"Avvia «{finestra}»"
    elif che == "rete":
        rischio, comando = "pericoloso", f"Apri {finestra} (è su un computer fuori dalla rete di casa)"
    else:
        rischio, comando = "pericoloso", f"Apri {finestra}{_DA_LI}"
    no = await _chiede(stato, autorizza, dove, rischio, comando, a.get("spiegazione"))
    if not no and che in ("terminale", "apri"):
        stato["terminale_aperto"] = True
        _scritta(stato, riga if a.get("testo") and not a.get("invio") else "")
    return no


# L'ha chiesto lui: «disdici Netflix», «annullami la prenotazione», «cancel my order». Allora per disdire e annullare non si richiede.
_VUOLE_TOGLIERE = re.compile(r"\b(?:elimin|cancell|rimuov|togli|svuot|chiud|disattiv|annull|disdi|disdett|disiscriv|reced|recess|revoc|sospend|blocc|interromp|termin|abbandon|lasci|esci|uscir|ritir|rinunc|ripristin|azzer|reset|"
                             r"delet|remov|clos|cancel|unsubscrib|leave|quit|withdraw|block|freez|lock|suspend|terminat|stop|kundig|stornier|losch|schliess|beend|supprim|annul|resili|ferm|borr|cerr|anul|encerr|exclu|apag|opzeg|verwijder)\w*")
_QUANTO = {"altro": 1, "sempre": 2, "account": 3}


async def _per_sempre(stato: dict, autorizza, dove: dict, esito: dict, sito: str, nome: str) -> str:
    """Nel browser di Jack: eliminare per sempre, chiudere l'account (27/12/2026). Una domanda sola per sito in ogni lavoro: il si' dato per l'account copre anche il «Sei sicuro?» che viene dopo, quello per una
    mail non copre l'account. Quello che dopo si puo' rifare (disdire, annullare un ordine) si chiede solo se l'utente non ne ha parlato."""
    che = str(esito.get("che") or "") if esito.get("che") in _QUANTO else "sempre"
    detti = stato.setdefault("si_elimina", {})
    if _QUANTO[detti.get(sito) or "altro"] >= _QUANTO[che] and sito in detti:
        return ""
    if stato.get("pagina_prova") and re.match(r"(?:localhost|127\.\d+\.\d+\.\d+|\[::1\])(?::\d+)?$", sito):   # il programma che Jack sta scrivendo e provando: sono dati finti
        return ""
    if che == "altro" and _VUOLE_TOGLIERE.search(pc_pagina.piano(estranei.intera(stato))):
        return ""
    no = await autorizza(stato, "sito", "pericoloso", {**dove, "cartella": "", "dove": sito, "che": che, "comando": nome, "domanda": str(esito.get("domanda") or "")[:300],
                                                       "perche": str(stato.get("spiegato") or "")})
    if not no:
        detti[sito] = che
    return no


async def comando(stato: dict, autorizza, dove: dict, pc: str, azione: str, a: dict) -> dict:
    """Un comando sul PC. Se il progetto fa partire programmi suoi da git (li ha letti il PC) decide l'utente, una volta per cartella."""
    esito = await collegamento_pc.chiedi(stato["username"], pc, azione, a)
    trovati = [str(x)[:300] for x in esito.get("git_avvia") or [] if x]
    if esito.get("ok") or not trovati:
        return esito
    segno = (stato["username"], stato.get("conv_id") or "", pc, str(a.get("cartella") or ""))
    if not set(trovati) <= _GIT_NOTI.get(segno, set()):
        no = await autorizza(stato, "comando", "pericoloso", {**dove, "comando": f"{a.get('comando')}\n\n" + "\n".join(trovati), "perche": _FUORI})
        if no:
            return {"ok": False, "errore": no}
        if len(_GIT_NOTI) > 500:
            _GIT_NOTI.clear()
        _GIT_NOTI[segno] = _GIT_NOTI.get(segno, set()) | set(trovati)
    return await collegamento_pc.chiedi(stato["username"], pc, azione, {**a, "git_ok": True})


_ETICHETTA = re.compile(r"(?is)^\W*(?:\d+\.\s*)?(?:(pulsante|bottone|tasto|button|link|campo di testo|area di testo|voce di elenco|voce di menu|voce|"
                        r"scheda|casella|scelta|menu a tendina|riga|testo)\b\s*:?\s*)?(.*)$")


def non_paga(etichetta, finestra: str = "", chi: str | None = None) -> str:
    """Cosa rispondere a Jack se quel pulsante paga, compra o sposta soldi; "" = si puo' premere. etichetta: come la scrive lui
    («3. pulsante: Paga ora») o chi ha guardato la foto («Pulsante "Paga ora"»). chi: il programma, se si sa."""
    m = _ETICHETTA.match(" ".join(str(etichetta or "").split())[:300])
    tipo, nome = (m[1] or "").lower(), m[2].strip("\"'«»“” ")
    tipo = "pulsante" if tipo in ("bottone", "tasto", "button") else tipo
    if not tipo and len(nome.split()) > 6:  # e' la riga di una chat o di un elenco, non un pulsante
        return ""
    return gesti_delicati.NON_PAGO.format(nome=nome[:60]) if gesti_delicati.paga(nome, finestra, tipo, chi) else ""
