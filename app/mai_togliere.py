"""«La signora Grassi si ferma tre notti, non due»: Jack ha eliminato la prenotazione e l'ha rifatta da capo (26/12/2026).

Provando Jack con un'AI vera sul programma di una locanda: nell'elenco c'erano «Apri la scheda» ed «Elimina». Ha premuto «Elimina», poi «Yes», e ne ha scritta una nuova: il telefono, che nell'elenco non si vede, non c'era piu',
e la risposta diceva «corretta». Per cambiare una cosa la si apre e la si cambia. Un pulsante che toglie, il «Si'» a «Eliminare la prenotazione di…?» e il tasto Canc su una riga scelta si premono solo se:
- l'utente ha parlato di togliere, disdire, annullare, svuotare, tenere solo qualcosa; o ha detto di si' a Jack che gliel'ha proposto;
- oppure quella riga l'ha messa Jack in questa richiesta, e la sta correggendo.
Se no non si premono mai, nemmeno se l'AI insiste: chi perde un dato non lo ritrova. Rigiocate tutte le prove registrate, un pulsante cosi' era stato premuto due volte, e nessuna delle due andava bene.
La riga di cui parla l'utente poi la apre l'app (quello_che_ha_gia.la_sua). Solo regole, niente AI. Sta sul server: vale per ogni computer, per i programmi e per i siti."""
from __future__ import annotations

import re

from . import elenco_visto, non_chiesto, pc_pagina, quale_dei_due, quello_che_ha_gia, vietato
from .quale_riga import liscio

_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_TASTI = ("pc_premi_tasti", "pc_browser_tasti")
_VERBO = (r"(?:elimina(?:re)?|cancella(?:re)?|rimuov(?:i|ere)|togli(?:ere)?|cestina|butta(?: via)?|svuota|disdici|delete|remove|erase|trash|supprimer|effacer|retirer|enlever|eliminar|borrar|quitar|suprimir|excluir|apagar|remover)")
_TOGLIE = re.compile(rf"\W{{0,3}}(?:{_VERBO}|(?:cestino|trash|bin|papierkorb|corbeille|papelera|lixeira)\W{{0,3}}\Z|(?:sposta|metti|move|mover|d[eé]placer)\s(?:nel|to|a|vers|para)\s?(?:the\s|la\s|o\s)?(?:cestino|trash|(?:recycle )?bin|papelera|corbeille|lixeira)|"
                     rf"(?:annulla|cancel|annuler|anular|cancelar)\s(?:(?:il|la|lo|le|i|gli|the|your|this|el|o|a)\s|l['’])?{quello_che_ha_gia._COSA}\w{{0,8}})(?![\w'’])|\W{{0,3}}(?:[\wäöüß]{{2,20}}\s){{0,3}}(?:löschen|entfernen|stornieren)(?!\w)", re.I)
_SOLO_IL_VERBO = re.compile(rf"\W{{0,3}}(?:{_VERBO}|löschen|entfernen)\W{{0,3}}\Z", re.I)
# «Rimuovi filtri», «Cancella ricerca», «Rimuovi sfondo»: li' non si perde niente di suo.
_NON_DATI = re.compile(r"\b(?:filtr|filter|ricerc|search|such|recherche|b[uú]squeda|format|sfondo|background|hintergrund|arri[eè]re|selezion|selection|auswahl|sele[cç]|evidenzi|highlight|spunt|ordinament|notific|benachricht|modific|changes|[aä]nderung|modifications|cambios|altera[cç])", re.I)
_CALCOLA = re.compile(r"(?i)calcolatric|calculator|rechner|calculatrice|calculadora|kalkulator")
# Chi l'ha chiesto lo dice in tanti modi: qui basta che ne abbia parlato. Nel dubbio si lascia fare come prima.
_NE_PARLA = re.compile(
    r"\b(?:(?:l[oaie]|vi|ti) cancello\b|elimin|cancell(?![oi]\b)|rimuov|rimoss|togl|tolg|tolt[oaie]\b|lev(?:a|are|ami|al[oaie]|ate|iamo)\b|butt(?!o\b|\w* (?:giu|dentro|un occhio|l'occhio)\b)|cestin|svuot|(?:ri)?puli(?:sci|scimi|re|scil[oaie])\b|(?:fai|fare|fammi|facciamo) (?:un po' di )?pulizia|sgomber|"
    r"liber(?:are|ami|al[oaie]|iamo)\b|disdi|disdett|annull|revoc|rinunci|(?:si|mi|ci) (?:e |sono |vuole |voglio )?ritir\w+ (?:da|dal|dalla|dai)\b|ritir\w+ (?:la|l'|dal|dalla|dall')\s?(?:domand|candidatur|iscrizion|cors|gar)|disiscri|scart|esclud|depenn|smett|"
    rf"doppion|(?<!camera )(?<!stanza )(?<!una )(?<!in )doppi(?:a|e|o)\b(?! (?:clic|uso|matrimonial|con|su|al|per))|duplicat|ripetut|di troppo|(?<!aggiungi una )(?<!aggiungi un )(?<!metti una )(?<!scrivi una )(?:rig[ah]\w?|copi[ae]|{quello_che_ha_gia._COSA}\w{{0,8}}) in piu\b|azzer|"
    r"\bfa\w{0,4} sparire|\bfa\w{0,4} fuori\b|\bnon (?:viene|verra|arriva|serve|ci sara|partecipa|si ferma|si fa)\b(?! (?:il|l'|la|alle|prima|dopo|da sol))|\bvia dal|\bscancell|\bsaltat[ao]\b|"
    r"(?:sostitu|rimpiazz)\w*\b(?! (?:\w+ ){0,2}(?:telefono|numero|indirizzo|nome|cognome|mail|email|data|importo|prezzo|nota|orario))|rifa(?:llo|lla|mmi)\b|rifai\b(?! (?:il cont|i cont|la somm))|da capo|da zero|ricominci|archivia(?:re|mi|l[oaie])?\b|disattiv|disinstall|scolleg|"
    r"delet|remov|eras(?:e|ing)|cancel(?!l[oi]\b)|trash|get rid|discard|clean|empt[yi]|uninstall|unsubscrib|withdraw|replac|"
    r"losch|entfern|streich|stornier|absag|kundig|aufraum|abmeld|deinstall|ersetz|"
    r"supprim|effac|enlev|retir|annul|nettoy|doublon|remplac|desabon|resili|jeter\b|jette\b|"
    r"borr(?:a|ar|e|o|en|alo|ala|ando|ado|ada|es)\b|quit(?:a|ar|e|alo|ala)\b|anul|vaci(?:a|ar)|limpi|reemplaz|exclu|apag(?:a|ar|ue)|esvazi|limp(?:a|ar|e)\b|descart)|"
    r"\b(?:butt|mand|port|tir|mett|and|scart)\w{1,6} via\b|(?:^|[.,;:!?] ?)(?:via|libera) (?:quell|quest|tutt|il|la|le|lo|i|gli|l')|"
    r"\bnon (?:[\w']+ ){0,3}?(?:viene|vengono|verra|verranno|serve|servono|c'e|ci sono|ci sara|ci saranno|e|sono|fa|fanno|lavora|lavorano|abita|abitano|partecipa\w*|gioca|giocano|vuole|vogliono|voglio|vogliamo|interessa\w*|esiste|esistono|vend\w+|usiamo|uso) piu\b"
    r"(?! (?:di|del|il \d|l'\d|alle|dal|dalle|a |\d))|"
    r"\bno longer\b|(?:\bnot?|n't) [\w' ]{1,40}any ?more\b|\bnicht mehr\b|\bne [\w' ]{1,40}plus\b|\bya no\b|\bnao [\w' ]{1,40}mais\b|"
    r"\b(?:tieni|tenere|tenga|lascia|lasciare|mantieni|restino|rimangano|devono restare|devono rimanere) (?:\w+ ){0,2}?solo\b|\b(?:keep|leave) only\b|\bonly keep\b|\bnur noch\b|\bsolo deja\b|\bdeixa so\b|"
    r"\bspost\w* (?:(?!\bda)[\w']+ ){0,6}?(?:(?:da|dal|dai|dalla|dalle|dagli)\b|dall')(?! ?(?:\d|camera|stanza|tavol|post[oi]\b|lune|marte|merco|giove|vene|saba|dome|matti|pomer|sera)) ?[\w' ]{1,60}?\b(?:a|al|ai|alla|alle|agli|in|nel|nella|nei|tra|fra)\b")
_SCELTA = elenco_visto.SCELTA
_DI = re.compile(r" \(di: ([^()\n]{1,200})")
_CANC = re.compile(r"(?i)\W{0,4}(?:(?:shift|maiusc)\s?\+\s?)?(?:canc|cancella|delete|del|entf|suppr|supr)\W{0,4}\Z")
_INVIO = re.compile(r"(?i)\W{0,4}(?:invio|enter|return|entr[eé]e|eingabe|intro|y|s)\W{0,4}\Z")
_NO_DELL_UTENTE = re.compile(r"\W{0,9}(?:no|non|lascia|aspetta|fermo|nein|non merci|stop|wait|don't|dont)\b")


def vuole_togliere(testo) -> bool:
    """L'utente ha parlato di togliere, disdire, svuotare, tenere solo qualcosa. Nel dubbio si'."""
    return bool(_NE_PARLA.search(re.sub(r"\s+", " ", liscio(str(testo or "")[:6000]).replace("’", "'"))))


def _gliel_ha_proposto(stato: dict) -> bool:
    """«Per cambiarla devo eliminarla e rifarla: procedo?», e lui ha detto di si'."""
    jack = next((t for chi, t in reversed(stato.get("detti_prima") or ()) if chi not in ("user", "utente")), "")
    detto = liscio(str(stato.get("chiesto") or "")[:600])
    return bool(jack) and len(detto.split()) <= 14 and not _NO_DELL_UTENTE.match(detto) and vuole_togliere(str(jack)[-1500:])


def _riga_scelta(stato: dict, nome: str, a: dict, elenco: dict, crude: dict) -> tuple[list[str], bool]:
    """(la riga scelta adesso, il computer lo dice). Se il programma non lo dice, quella che ha cliccato per ultima (campi_spenti.segna)."""
    dette = [elenco[n][1] for n, c in crude.items() if n in elenco and elenco[n][0] in quale_dei_due._RIGHE and _SCELTA.search(c)]
    chi, sua = stato.get("riga_scelta") or ("", "")
    quali = dette or [v[1] for v in elenco.values() if sua and chi == elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a) and v[0] in quale_dei_due._RIGHE and pc_pagina.corto(v[1]) == sua]
    return ([c.strip() for c in quali[0].split("|")] if len(quali) == 1 else []), bool(dette)


def _messa_da_jack(stato: dict, riga: list[str], sul_sito: bool) -> bool:
    """La sta correggendo: quella riga (o quel prodotto nel carrello) l'ha aggiunta lui in questa richiesta."""
    gesti = quale_dei_due._gesti(stato)
    if sul_sito:
        if not any(n == "pc_browser_clicca" and _AGGIUNGE.search(f"{a} {e[:300]}") for n, a, e in gesti):
            return False
        messe = stato.get("messe_sul_sito") or []   # di che cosa era ogni «Aggiungi al carrello» che ha premuto; "" = li' non c'era scritto
        sua = {p for p in re.findall(r"\w{3,}", liscio(" ".join(riga)))}
        return not messe or not sua or any(not m or len(sua & m) * 2 >= min(len(sua), len(m)) for m in messe)
    nate = [[str(c) for c in (t.get("ultima") or {}).get(t["nata"], ())] for t in (stato.get("tabelle_viste") or {}).values() if isinstance(t, dict) and t.get("nata")]
    if nate:
        return bool(riga) and any({liscio(c) for c in riga if c} <= {liscio(c) for c in n} for n in nate)
    scritti = " ".join(liscio(a) for n, a, _e in gesti if n == "pc_scrivi_testo")
    return bool(riga and stato.get("concluso")) and any(len(c) >= 4 and re.search(r"[^\W\d_]{3}", c) and liscio(c) in scritti for c in riga[:3])


_AGGIUNGE = re.compile(r"(?i)\b(?:aggiung|metti|inserisci|add\b|hinzuf|ajout|a[ñn]ad|agreg|adicion)")


_STA_PER_TOGLIERE = re.compile(r"(?i)\b(?:verr|sar|stai per|will\b|about to\b|wird\b|sera\b)\w*[^.!?\n]{0,60}\b(?:elimin|cancell|rimoss|rimuov|tolt|pers[oaie]\b|delet|remov|gel[öo]scht|entfernt|supprim)")


def _domanda(stato: dict, elenco: dict, web: bool) -> tuple[str, str]:
    """(la domanda che ha davanti, «Eliminare la prenotazione di Grassi Elena?»; come si dice di no). ("", "") = non chiede di togliere niente."""
    _titolo, scritte = vietato._davanti(stato, elenco, web)
    if len(elenco) > 40:
        return "", ""
    chiede = next((d.strip() for s in scritte for d in vietato._DOMANDA.findall(s) if re.search(rf"(?i)\b(?:{_VERBO}|l[oö]schen|entfernen|stornieren|annullare (?:il|la|l['’])|elimin|cancell|delet|remov)", d) and not _NON_DATI.search(d)), "")
    chiede = chiede or next((" ".join(s.split())[:160] for s in scritte if _STA_PER_TOGLIERE.search(s) and not _NON_DATI.search(s)), "")
    no = next((f"«{v[1][:30]}», il numero {n}" for n, v in elenco.items() if v[0] in ("pulsante", "link") and vietato.NO.match(v[1])), "") if chiede else ""
    return chiede, no


def fermo(stato: dict, nome: str, a: dict, tutto) -> str:
    """Il motivo per non premere, o ""."""
    if nome not in (*_CLICCA, *_TASTI) or not isinstance(a, dict) or a.get("testo") or not isinstance(tutto, str) or not tutto.strip():
        return ""
    elenco, web = elenco_visto._elenco(stato, nome, a) or {}, nome.startswith("pc_browser")
    if not elenco:
        return ""
    crude, di = elenco_visto.crude(stato, nome, a), ""
    riga, lo_dice = _riga_scelta(stato, nome, a, elenco, crude)
    if nome in _TASTI:
        tasti = str(a.get("tasti") or "")
        chiede, no = _domanda(stato, elenco, web) if _INVIO.match(tasti) else ("", "")
        scrive = any(v[0] in ("campo di testo", "area di testo") and "[cursore qui]" in crude.get(n, "") for n, v in elenco.items())
        if not chiede and not (_CANC.match(tasti) and lo_dice and not web and not scrive):
            return ""
        suo = tasti.strip()
    else:
        numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, False)
        if not numero or tipo not in ("pulsante", "voce di menu", "link") or len(suo) > 90:
            return ""
        chiede, no = _domanda(stato, elenco, web) if vietato.SI.match(suo) or _TOGLIE.match(suo) else ("", "")
        di = g[1] if (g := _DI.search(crude.get(numero, ""))) else ""
        if web and _AGGIUNGE.search(suo):
            stato.setdefault("messe_sul_sito", []).append({p for p in re.findall(r"\w{3,}", liscio(di))})
        if not chiede:
            ultimo = suo.split(" > ")[-1]
            if not _TOGLIE.match(ultimo) or _NON_DATI.search(ultimo) or _CALCOLA.search(str((stato.get("titoli_pc") or [""])[-1])):
                return ""
            pieni = sum(v[0] == "campo di testo" and bool(str(v[2]).strip()) for v in elenco.values())
            if _SOLO_IL_VERBO.match(ultimo) and not di and pieni < 2 and sum(v[0] in quale_dei_due._RIGHE for v in elenco.values()) < 2:   # «Cancella» in una casella, o nel menu di un testo
                return ""
    if vuole_togliere(tutto) or not non_chiesto.si_capisce(tutto) or _gliel_ha_proposto(stato) or _messa_da_jack(stato, riga or [c.strip() for c in di.split("|") if c.strip()], web):
        return ""
    if chiede:
        return f"NON PREMUTO: qui chiede «{chiede[:160]}», e l'utente non ha chiesto di togliere niente. " + (f"Premi {no}." if no else "Chiudi questa finestra senza accettare.")
    che = " | ".join(c for c in riga if c)[:110] or " ".join(di.split())[:90]
    return (f"NON PREMUTO: «{suo[:50]}» toglie {f'«{che}»' if che else 'qualcosa che c’era gia’'.replace('’', chr(39))}, e l'utente non ha chiesto di togliere niente. Per cambiare una cosa la si apre e la si cambia: "
            "rifatta da capo perde quello che nell'elenco non si vede. Se serve davvero toglierla, non farlo tu: chiediglielo")
