"""Cambiato, e mai salvato.

Provando con un'AI vera (25/12/2026): nella scheda di un bambino tre spunte cambiate, poi Invio («sullo schermo non e' cambiato niente») e all'utente «il cambio è stato salvato correttamente»: «Salva scheda» non
l'aveva premuto nessuno. Nel sito della cassetta lo stesso: via i finocchi, dentro le arance, e «Salva i prodotti» lasciato li'.
Qui si tiene a mente che cosa ha cambiato in una finestra o in una pagina che ha il suo pulsante per salvare, finche' non lo preme: lo si dice dopo un Invio che non ha fatto niente, prima di passare a un'altra riga,
e prima di rispondere."""
from __future__ import annotations

import re

from . import controllo_finale, elenco_visto, ha_risposto, lo_ammette, pc_pagina

_SCRIVONO, _CLICCANO, _TASTI = ("pc_scrivi_testo", "pc_browser_scrivi"), ("pc_clicca_elemento", "pc_browser_clicca", "pc_clicca"), ("pc_premi_tasti", "pc_browser_tasti")
_CAMPI, _SPUNTE = ("campo di testo", "area di testo"), ("casella", "scelta")
_RIGHE = ("voce di elenco", "riga")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")
_OK = re.compile(r"(?i)^(?:ok|va bene|fatto|done|fertig|accetta|aceptar|accepter)$")
_LASCIA = re.compile(r"(?i)^(?:annull|cancel|abbrech|chiudi|close|esci|elimin|rimuov|delete|ripristin|reset|svuot|scart|discard|indietro|back)")
_BUTTA = re.compile(r"(?i)^(?:annulla|cancel|abbrechen|annuler|cancelar|chiudi|close)$")
_DA_SOLO = re.compile(r"(?i)^(?:salva|salvare|save|speichern|guardar|enregistrer|salvar)$")   # il dischetto di un programma di scrittura, non il pulsante di una scheda
_SENZA_EFFETTO = re.compile(r"non e' cambiato niente|SENZA EFFETTO")
_SALVA_TASTI = re.compile(r"(?i)\b(?:ctrl|cmd|control|command|meta)\s?\+\s?(?:(?:shift|maiusc)\s?\+\s?)?s\b")
_INVIO = re.compile(r"(?i)\b(?:invio|enter|return)\b")
_FINESTRA = re.compile(r"[Ff]inestra «([^«»\n]{1,160})»|Browser di Jack, mano \d+: «([^«»\n]{1,160})»")
# I tasti che comandano (Alt+S, F10), e quelli che si muovono soltanto.
_COMANDA = re.compile(r"(?i)\b(?:alt|ctrl|cmd|control|command|meta|win)\s?\+|\bf\d{1,2}\b")
_SI_MUOVE = re.compile(r"(?i)\balt\s?\+\s?tab\b|\b(?:ctrl|cmd|control|command|meta)\s?\+\s?(?:[acvxzyf]|tab|home|end|inizio|fine|su|giu|up|down|left|right)\b")
# «Scheda salvata», «Preferenze aggiornate»: comparso dopo una spunta, vuol dire che si salva da solo. «Totale aggiornato» no.
_SALVATO_DA_SOLO = re.compile(r"(?i)\b(?:salvat[oaie]|memorizzat[oaie]|saved|gespeichert|guardad[oa]s?|enregistrée?s?|salv[oa]s?)\b|\b(?:preferenz|impostazion|modific|profil|settings|preferences|changes)\w{0,3}\s{1,3}(?:\w{1,12}\s{1,3}){0,2}(?:aggiornat|registrat|applicat|updated|applied)")
# «Calcola», «Cerca»: quello che ha scritto serviva a questo, e non c'e' niente da salvare.
_USA_E_BASTA = re.compile(r"(?i)^(?:calcol|simul|cerc|trov|filtr|mostr|vedi|visualizz|verific|controll|convert|traduc|anteprim|confront|comput|calculat|search|find|show|preview|compare|translat|berechn|such|chercher|buscar)")
_PARTE = re.compile(r"(?i)^(?:invi|mand|ordin|prenot|pubblic|iscriv|richied|send|submit|book|reserv|order|request|envi|envoy|absend|bestell|buch|" + ha_risposto.PARTONO_ANCHE + ")")   # non salva soltanto: fa partire qualcosa
_VA_AVANTI = re.compile(r"(?i)^(?:procedi|vai|paga|acquist|compra|checkout|proceed|buy|pay)")   # porta alla cassa: non salva niente
# «Non rimane che salvare», «ora puoi premere Salva»: e' vero, ma l'utente ha chiesto a lui di farlo.
_LO_LASCIA_A_LUI = re.compile(r"(?i)\b(?:non (?:rimane|resta|manca)(?: altro| più nulla)? che|(?:manca|mancano|rimane|resta) (?:solo|soltanto|solamente|ancora|da)|basta (?:solo )?(?:salvare|premere|cliccare|confermare)|"
                              r"devi (?:solo|soltanto|ancora|ora|adesso)|(?:ora |adesso )?(?:puoi|dovresti) (?:ora |adesso |solo )?(?:salvare|premere|cliccare|confermare)|just need to|only need to|all that['’]?s left|remains to|"
                              r"you can now|nur noch|il ne reste|reste à|solo (?:falta|queda|hay que)|só falta)\b")
_CURSORE = re.compile(r"(?m)^\s*\d{1,4}\. (campo di testo|area di testo): ([^\n]*?)\s*\[cursore qui\]")
_MASSIMO = 8


def _dove(esito: str) -> str:
    m = _FINESTRA.search(esito[:3000])
    return (m[1] or m[2]) if m else ""


def _chi(stato: dict, nome: str, a: dict, titolo: str) -> tuple:
    """Di quale pagina, o di quale finestra: nel computer ce n'e' piu' d'una, e ognuna ha le sue cose da salvare. L'asterisco di «modificato» non conta."""
    dove, pc, mano = elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)
    return (dove, pc, mano or re.sub(r"^[\s*•●]+|[\s*•●]+$", "", titolo)[:120])


def _togli(tutti: dict, chi: tuple, bottone: str = "") -> None:
    """Salvato: quello di questa finestra, e quello che aspettava proprio quel pulsante (il titolo puo' essere cambiato nel frattempo)."""
    for c in [c for c, m in tutti.items() if c == chi or bottone and c[:2] == chi[:2] and pc_pagina.corto(m["bottone"]) == pc_pagina.corto(bottone)]:
        tutti.pop(c)


def _bottone(elenco: dict, stato: dict | None = None) -> str:
    """Il pulsante che salva questa scheda. "" = qui si salva da solo, o non c'e' niente da salvare."""
    nomi = [v[1] for v in elenco.values() if v[0] == "pulsante" and v[1] and not v[1].rstrip().endswith("(spento)")]
    suoi = [n for n in nomi if ha_risposto.finale(n) and not _VA_AVANTI.match(n) and not ha_risposto.di_contorno(stato or {}, n) and not re.search(r"(?i)\b(?:con nome|come|copia|as)\b", n)]
    salva = [n for n in suoi if ha_risposto._SALVA.match(n)]
    if salva or suoi:
        return min(salva, key=lambda n: bool(_DA_SOLO.match(pc_pagina.piano(n)))) if salva else suoi[0]
    return next((n for n in nomi if _OK.match(n.strip())), "") if any(re.match(r"(?i)(?:annulla|cancel|abbrechen|annuler|cancelar)$", n.strip()) for n in nomi) else ""


def _un_modulo(elenco: dict, bottone: str, tipo: str, del_sito: bool) -> bool:
    """Una scheda da salvare, e non un foglio di testo col dischetto in alto."""
    if del_sito or not _DA_SOLO.match(pc_pagina.piano(bottone)) or tipo in _SPUNTE:
        return True
    return tipo != "area di testo" and sum(1 for v in elenco.values() if v[0] in (*_CAMPI, *_SPUNTE)) >= 2


def _valore(elenco: dict, nome: str) -> str:
    voluto = pc_pagina.piano(nome)
    return next((v[2] for v in elenco.values() if v[0] in (*_CAMPI, *_SPUNTE, "menu a tendina") and pc_pagina.piano(v[1]) == voluto), None)


def _toccato(prima: dict, dopo: dict, nome: str, a: dict, esito: str, stato: dict | None = None) -> tuple[str, str]:
    """(tipo, nome) del campo o della casella che ha cambiato con questo gesto."""
    scrive = nome in _SCRIVONO or bool(str(a.get("testo") or "").strip())
    if nome in _SCRIVONO and not a.get("nome") and not a.get("numero"):   # scritto dov'era il cursore
        m = _CURSORE.search(esito)
        return (m[1], elenco_visto._nome(m[2])) if m else ("", "")
    for elenco in (prima, dopo):
        _n, tipo, suo, _d = elenco_visto._di_chi(elenco, a, scrive) if elenco and (a.get("nome") or a.get("numero")) else (0, "", "", "")
        if elenco is prima and _n and not scrive and stato is not None and elenco_visto.sta_sopra(stato, nome, a, _n, prima=True):   # «Alla cassa», nella tendina aperta: e' «Biglietti» che cambia
            cambiate = [v[1] for v in dopo.values() if v[0] == "menu a tendina" and (era := _valore(prima, v[1])) is not None and era != v[2]]
            return ("menu a tendina", cambiate[0]) if len(cambiate) == 1 else ("", "")
        if tipo in (*_SPUNTE, "menu a tendina") or tipo in _CAMPI and scrive:
            return tipo, suo
    return "", ""


def segna(stato: dict, nome: str, a: dict, esito) -> str:
    """Dopo ogni gesto. Ritorna la nota da aggiungere: un Invio che non ha salvato niente."""
    testo = str(esito or "")
    if testo.startswith("Errore") and "non c'e' in questa finestra" in testo and (resta := _resta(stato)) and resta[0][0] != "browser" and resta[1]["dove"] and f"«{resta[1]['dove']}»" in testo:   # cerca gia' il prossimo, e la scheda di prima e' ancora aperta
        return f"\n(Hai davanti ancora «{resta[1]['dove'][:60]}»: hai cambiato {_in_parole(resta[1])} e non l'hai salvato. Premi «{resta[1]['bottone'][:60]}», e poi vai avanti.)"
    if nome not in (*_SCRIVONO, *_CLICCANO, *_TASTI, "pc_browser_apri", "pc_browser_chiudi", "pc_finestre", "pc_finestra_usa") or testo.startswith(_NON_ANDATA) or not isinstance(a, dict):
        return ""
    chi, dell_elenco = _chi(stato, nome, a, _dove(testo)), elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)
    tutti, del_sito = stato.setdefault("da_salvare", {}), chi[0] == "browser"
    dopo = (stato.get("elenchi_pc") or {}).get(dell_elenco) or {}
    if del_sito and (nome in ("pc_browser_apri", "pc_browser_chiudi") or "adesso sei su «" in testo[:1500]) or nome == "pc_finestra_usa":
        _togli(tutti, chi)
        return ""
    detto = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))).split(" > ")[-1].strip() if a.get("nome") else ""   # «File > Salva» e' «Salva»
    if nome in _CLICCANO and not a.get("testo") and not elenco_visto.si_spunta(a.get("nome")) and (ha_risposto.finale(detto) or _OK.match(detto) or _LASCIA.match(detto) or _USA_E_BASTA.match(detto) if detto else nome == "pc_clicca"):   # un clic su un punto puo' essere proprio il pulsante
        _togli(tutti, chi, detto)
        return ""
    tasti = str(a.get("tasti") or "") if nome in _TASTI else ""
    if _SALVA_TASTI.search(tasti) and "NON risulta salvato" in testo:   # l'ha guardato il PC: il segno di «da salvare» e' ancora accanto al nome (pc_schermo._salvato)
        return ""
    if _SALVA_TASTI.search(tasti) or _COMANDA.search(tasti) and not _SI_MUOVE.search(tasti) and not _SENZA_EFFETTO.search(testo):   # Alt+S, F10: in quel programma possono salvare
        _togli(tutti, chi)
        return ""
    if chi in tutti and nome in _CLICCANO and " > " in str(a.get("nome") or "") and ha_risposto.accettato(_comparso(testo)):   # «Scheda > Registra adesso»: lo dice il programma
        _togli(tutti, chi)
        return ""
    prima = stato["elenco_prima"][1] if (stato.get("elenco_prima") or ("",))[0] == dell_elenco else {}
    tipo, suo = _toccato(prima, dopo, nome, a, testo, stato) if nome in (*_SCRIVONO, *_CLICCANO) else ("", "")
    if suo and not ha_risposto._e_un_filtro(suo) and (bottone := _bottone(dopo, stato)) and _un_modulo(dopo, bottone, tipo, del_sito):
        era, ora = _valore(prima, suo), _valore(dopo, suo)
        if tipo in _SPUNTE:
            ora = ora or ("scelta" if tipo == "scelta" else "")
        else:
            ora = str(a.get("testo") or "") or ora or ""
        if _SALVATO_DA_SOLO.search(nuovo := _comparso(testo)) and ha_risposto.accettato(nuovo):   # l'interruttore che si salva da solo
            _togli(tutti, chi)
            return ""
        if ora is not None and (era is None or ora != era):
            mio = tutti.setdefault(chi, {"dove": "", "bottone": bottone, "cambi": {}})
            mio["dove"], mio["bottone"] = _dove(testo) or mio["dove"], bottone
            mio["elenco"] = dopo
            com_era = mio["cambi"][suo][0] if suo in mio["cambi"] else era
            mio["cambi"].pop(suo, None)
            if com_era is None or ora != com_era:   # tolta e rimessa: e' com'era
                mio["cambi"][suo] = (com_era, ora, tipo)
            if not mio["cambi"]:
                tutti.pop(chi, None)
    if not (a.get("invio") or nome in _TASTI and _INVIO.search(str(a.get("tasti") or ""))) or not (mio := tutti.get(chi)):
        return ""
    if _salvato_con_invio(mio, testo, dopo):
        _togli(tutti, chi)
        return ""
    if mio.get("detto") or not _SENZA_EFFETTO.search(testo):
        return ""
    mio["detto"] = True
    return f"\n(INVIO QUI NON HA SALVATO: {_in_parole(mio)} e' ancora da salvare. Per salvare premi «{mio['bottone'][:60]}».)"


def _comparso(esito: str) -> str:
    """Quello che hanno detto la pagina o il programma dopo il gesto: non i nomi e i valori dei campi."""
    nota = " ".join(re.findall(r"\(CONTROLLO: ([^\n]{0,900}?)\.\)", esito))
    return " ".join(x for m in re.finditer(r"(?:comparso|avvisa:|ha risposto|si legge|si e' aperta)\s{1,3}((?:(?:«[^«»\n]{0,300}»)(?:, |\s{1,3}e\s{1,3})?){1,6})", nota) for x in re.findall(r"«([^«»\n]{0,300})»", m[1]))


def _d_altro(mio: dict, elenco: dict) -> bool:
    """«Salva nome» accanto a «Il tuo nome», e quello che ha cambiato e' «Avvisami per email»: non e' il suo pulsante."""
    del_pulsante = {p for p in pc_pagina.piano(mio["bottone"]).split()[1:] if len(p) > 2}
    if not del_pulsante:
        return False
    def sue(nome: str) -> bool:
        return bool(del_pulsante & set(pc_pagina.piano(nome).split()))
    return not any(sue(n) for n in mio["cambi"]) and any(sue(v[1]) for v in elenco.values() if v[0] in (*_CAMPI, *_SPUNTE, "menu a tendina"))


def _salvato_con_invio(mio: dict, esito: str, dopo: dict) -> bool:
    """Nei moduli Invio vale come il pulsante, ma solo se si e' visto: una conferma, il pulsante sparito, i campi svuotati."""
    nota = " ".join(re.findall(r"\(CONTROLLO: ([^\n]{0,900}?)\.\)", esito))
    if ha_risposto.accettato(nota):
        return True
    if not dopo:
        return False
    if not any(v[0] == "pulsante" and pc_pagina.corto(v[1]) == pc_pagina.corto(mio["bottone"]) for v in dopo.values()):
        return True
    scritti = [n for n, (_e, _o, tipo) in mio["cambi"].items() if tipo not in _SPUNTE]
    return bool(scritti) and all(not _valore(dopo, n) for n in scritti)


def _in_parole(mio: dict) -> str:
    fuori = []
    for n, (_era, ora, tipo) in list(mio["cambi"].items())[-_MASSIMO:]:
        fuori.append(f"«{n[:50]}» " + (("messa" if ora in ("spuntata", "scelta") else "tolta") if tipo in _SPUNTE else f"= «{' '.join(str(ora).split())[:50]}»"))
    return ", ".join(fuori)


def lascia(stato: dict, nome: str, a: dict) -> str:
    """Sta per scegliere un'altra riga nel programma, con la scheda di prima cambiata e non salvata. "" = puo' andare. Una volta sola."""
    if nome != "pc_clicca_elemento" or not isinstance(a, dict) or a.get("testo"):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    pulsanti = {pc_pagina.corto(v[1]) for v in elenco.values() if v[0] == "pulsante"}
    chi, mio = next(((c, m) for c, m in reversed(list((stato.get("da_salvare") or {}).items())) if c[0] != "browser" and m["cambi"] and pc_pagina.corto(m["bottone"]) in pulsanti), (None, None))
    if not mio:
        return ""
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, False)
    if tipo == "pulsante" and _BUTTA.match(pc_pagina.piano(suo or str(a.get("nome") or ""))) and not re.search(r"(?i)\bnon (?:\w+ )?salv|\bannull|\blascia", str(stato.get("chiesto") or "")[:3000]):   # «giacenza gia' salvata prima», e non era vero (1/1/2027)
        stato["da_salvare"].pop(chi, None)
        return (f"NON CLICCATO: prima salva. In «{mio['dove'][:60]}» hai cambiato {_in_parole(mio)}, e «{mio['bottone'][:60]}» non l'hai premuto: con «{suo[:40]}» il cambio si perde. Premi prima «{mio['bottone'][:60]}»; "
                "se quello che hai scritto era sbagliato, rifai questa stessa chiamata: questa volta parte.")
    if tipo not in _RIGHE or not numero or elenco_visto.sta_sopra(stato, nome, a, numero):   # una voce della tendina aperta: e' la stessa scheda (26/12/2026)
        return ""
    scelta = next((r for r in elenco_visto._RIGA.finditer((stato.get("letti_pc") or [""])[-1]) if r[0].rstrip().endswith("(scelta)") and r[1] == str(numero)), None)
    if scelta:   # e' gia' quella: non cambia niente
        return ""
    stato["da_salvare"].pop(chi, None)   # la seconda volta va
    return (f"NON CLICCATO: prima salva. In «{mio['dove'][:60]}» hai cambiato {_in_parole(mio)}, e «{mio['bottone'][:60]}» non l'hai premuto: scegliendo «{suo[:40]}» il cambio si perde. Premi prima "
            f"«{mio['bottone'][:60]}»; se quello che hai cambiato non serve piu', rifai questa stessa chiamata: questa volta parte.")


def _resta(stato: dict) -> tuple | None:
    """(dove, che cosa) e' rimasto da salvare."""
    return next(((chi, m) for chi, m in reversed(list((stato.get("da_salvare") or {}).items())) if m.get("cambi")), None)


# «Chiedi il preventivo per la caldaia», «request a quote»: anche questo e' un modulo da mandare. «Chiedimi se va bene», «chiedimi il permesso prima» no (26/12/2026).
_CHIEDE_QUALCOSA = re.compile(r"(?i)\b(?!chied(?:imi|ici)\s{1,3}(?:il\s{1,3}|le\s{1,3}|un\s{1,3})?(?:permess|informazion))(?:(?:ri)?chied(?:i|imi|ici|ere|ete|iamo)|request|apply for|ask for|beantrag\w{0,3}|anforder\w{0,2}|demande[rz]?|solicit\w{0,3}|pide(?:me)?|pedir)\s{1,3}(?:(?:il|un|uno|una|la|lo|le|gli|i|dei|delle|an?|the|einen?|das|une|el)\s{1,3}|l['’]\s?|un['’]\s?){0,2}"
                              r"(?:nuov[oa]\s{1,3}|altr[oa]\s{1,3})?(?:preventiv|appuntament|sopralluog|consulenz|permess|certificat|rimbors|prenotazion|visit|intervent|assistenz|duplicat|tesser|iscrizion|informazion|ritir|quote|appointment|refund|permit|angebot|termin|devis|rendez|cita|presupuesto|or[çc]amento)|"
                              r"\bprend(?:i|imi|ici|ere|iamo)\s{1,3}(?:(?:il|un|uno|una|la|i|due|tre|quattro)\s{1,3}|l['’]\s?){0,2}(?:appuntament|prenotazion|post[oi]\b|turn[oi]\b|bigliett)")


def _da_salvare(chiesto: str) -> bool:
    """«Quanto viene la rata per 10.000 euro?» non chiede di salvare il preventivo."""
    from . import quale_dei_due   # solo qui: si appoggia a tante altre
    return controllo_finale.da_fare(chiesto) or quale_dei_due._vuole_cambiare(chiesto) or bool(_CHIEDE_QUALCOSA.search(chiesto[:8000]))


def manca(stato: dict, risposta, chiesto) -> str:
    """Sta per rispondere, e la scheda che ha cambiato non e' salvata. "" = va bene."""
    if stato.get("rifiutato") or stato.get("senza_conferma") or not (resta := _resta(stato)) or not isinstance(chiesto, str) or not _da_salvare(chiesto) or _d_altro(resta[1], resta[1].get("elenco") or {}):
        return ""
    if lo_ammette.non_adesso(chiesto, resta[1]["bottone"]) or lo_ammette.ammette(risposta, resta[1]["bottone"]) and not (isinstance(risposta, str) and _LO_LASCIA_A_LUI.search(risposta)):
        return ""
    if stato.get("da_premere") and pc_pagina.corto(stato["da_premere"]) == pc_pagina.corto(resta[1]["bottone"]):   # e' gia' un altro controllo (fine_lavoro._pulsante)
        return ""
    gia, pulito = stato.get("gia_concluso"), lambda n: pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(n)))
    if isinstance(gia, dict) and isinstance(gia.get("valori"), dict) and pulito(gia.get("bottone")) == pulito(resta[1]["bottone"]):
        from . import gia_concluso   # solo qui: quasi nessuna risposta ci arriva
        if gia_concluso._uguale(gia, gia_concluso._valori(resta[1].get("elenco") or {}), 1):   # quel pulsante l'ha fermato l'app: con questi dati era gia' partito, e «non l'ho premuto, non è salvato» era falso (27/12/2026)
            return ""
    chi, mio = resta
    come = f"pc_browser_clicca con mano = {chi[2]} e nome = «{mio['bottone'][:60]}»" if chi[0] == "browser" else f"pc_clicca_elemento con nome = «{mio['bottone'][:60]}»"
    fine = (f"Se l'utente voleva che partisse, premilo adesso ({come}; la conferma la chiede il programma); se no digli che e' tutto pronto e che manca solo «{mio['bottone'][:60]}»." if _PARTE.match(mio["bottone"]) else
            f"Guarda che siano cambiate solo le cose chieste (una cambiata per sbaglio rimettila com'era), poi premilo ({come}) e rispondi con quello che dice il programma.")
    return f"In «{mio['dove'][:80]}» hai cambiato {_in_parole(mio)}, ma «{mio['bottone'][:60]}» non l'hai premuto: finche' non lo premi non c'e' niente di salvato, e non si puo' dire fatto. {fine}"


def premilo(stato: dict, risposta, chiesto, gia_detto: bool = False) -> tuple[str, dict] | None:
    """Manca solo «Salva»: lo preme l'app. Subito, se quello che ha cambiato l'ha detto tutto l'utente; se no solo quando gliel'hanno gia' detto e ha riscritto la stessa risposta («non rimane che salvare le
    modifiche definitive… puoi considerare l'operazione conclusa», 26/12/2026). Un pulsante che manda o prenota non lo preme mai di nascosto: in un sito, dopo averlo detto, apre la conferma dell'utente con tutto il modulo."""
    from . import quello_giusto, ultimo_clic   # solo qui: si appoggiano a tante altre
    if stato.get("rifiutato") or stato.get("senza_conferma") or not (resta := _resta(stato)) or not isinstance(chiesto, str) or not _da_salvare(chiesto):
        return None
    (dove, pc, mano), mio = resta
    if _d_altro(mio, mio.get("elenco") or {}) or lo_ammette.non_adesso(chiesto, mio["bottone"]) or _fermato(stato, mio["bottone"]):
        return None
    chi, nome = (dove, pc, mano) if dove == "browser" else (dove, pc, ""), "pc_browser_clicca" if dove == "browser" else "pc_clicca_elemento"
    elenco, bottone = (stato.get("elenchi_pc") or {}).get(chi) or {}, pc_pagina.corto(mio["bottone"])
    suoi = [n for n, v in elenco.items() if v[0] == "pulsante" and pc_pagina.corto(v[1]) == bottone]
    parte = ultimo_clic.fa_partire(mio["bottone"])
    if stato.get("elenco_davanti") != chi or not parte and not ha_risposto._SALVA.match(mio["bottone"]) or len(suoi) != 1 or suoi[0] in ((stato.get("spenti_pc") or {}).get(chi) or ()):
        return None
    if not all(_come_adesso(elenco, n, ora, tipo) for n, (_era, ora, tipo) in mio["cambi"].items()):   # davanti c'e' un'altra scheda, o un altro valore
        return None
    if parte:
        col_si = ultimo_clic.col_si(stato, mano, mio["bottone"], risposta) if gia_detto and dove == "browser" and not stato.get("detto_no") else None
        return col_si if col_si not in (stato.get("fatte_dall_app") or ()) else None
    detto, cifre = set(quello_giusto._parole_e_numeri(chiesto[:8000])), re.sub(r"\D", "", chiesto[:8000])
    radici = {p[:5] for p in detto if len(p) >= 4}
    sue = all(quello_giusto._tutto_detto(n if tipo in _SPUNTE else str(ora), detto, cifre) or tipo in _SPUNTE and any(p[:5] in radici for p in quello_giusto._parole_e_numeri(n) if len(p) >= 4)
              for n, (_era, ora, tipo) in mio["cambi"].items())
    if not sue and not gia_detto:
        return None
    return nome, {**({"mano": int(mano) if str(mano).isdigit() else 1} if dove == "browser" else {}), "nome": mio["bottone"], "spiegazione": "Salvo quello che ho cambiato"}


def _fermato(stato: dict, bottone: str) -> bool:
    """L'ultima volta un controllo l'ha fermato («prima controlla: in «Ritiro» c'e' ancora «Per corriere»… se va bene cosi', premi di nuovo»), e da allora la scheda non e' cambiata: non e' l'app che insiste."""
    voluto = pc_pagina.piano(bottone)
    for nome, a, esito in reversed([f for f in stato.get("fatti_pc") or () if isinstance(f, (list, tuple)) and len(f) == 3]):
        a, esito = str(a), str(esito)
        if re.search(r"NON (?:PREMUTO|ACCETTATO|CLICCATO|SALVATO)", esito[:900]) and voluto in pc_pagina.piano(f"{a} {esito[:900]}"):
            return True
        if (nome in (*_SCRIVONO, *_CLICCANO) or nome == "pc_passi") and controllo_finale._ha_cambiato(nome, a, esito):
            return False
    return False


def _come_adesso(elenco: dict, nome: str, ora, tipo: str) -> bool:
    adesso = _valore(elenco, nome)
    if adesso is None:
        return False
    if tipo in _SPUNTE:
        return adesso == ora
    return pc_pagina.piano(adesso)[:50] == pc_pagina.piano(ora)[:50] or not str(ora) and not adesso


def verita(stato: dict, risposta, chiesto) -> str:
    """Gliel'ha detto il controllo, e risponde come se fosse salvato."""
    if not manca(stato, risposta, chiesto):
        return ""
    return f"Attenzione: «{elenco_visto._senza_tipo(_resta(stato)[1]['bottone'])[:60]}» non l'ho premuto, quindi quello che ho cambiato non è ancora salvato."
