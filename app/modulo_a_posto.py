"""In un modulo, quello che si sa gia' lo scrive l'app (26/12/2026).

La domanda per il permesso di sosta, con un'AI vera: «via dei Glicini 31» tutta in «Via», e «Numero civico» vuoto li' accanto. La pagina ha risposto «Manca il numero civico», «la targa va scritta tutta attaccata», «il telefono
senza spazi», «scegli la durata». I valori giusti l'app li aveva gia' calcolati e glieli ha dati pronti: l'AI ha ripremuto «Invia» altre cinque volte, senza cambiarne uno, e la domanda non e' mai partita.
Dividere la via dal civico, togliere gli spazi, scegliere «6 mesi» per chi ha detto «sei mesi» non e' un ragionamento, e scrivere in un campo non manda niente a nessuno: quello che parte l'utente lo vede e lo conferma, come sempre.

prima():      sta per premere il pulsante in fondo: quello che manca e si sa gia';
dopo_il_no(): la pagina ha detto che cosa non va: si corregge, e se non resta altro si ripreme, una volta."""
from __future__ import annotations

import datetime
import re

from . import come_la_vuole, come_nel_foglio, conti_detti, dato_rimasto, date_campo, elenco_visto, estranei, fine_lavoro, ha_risposto, pc_pagina, quanti_nel_modulo, quello_che_ha_gia, spunte

_CAMPI = ("campo di testo", "area di testo")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON", "SENZA EFFETTO")
_CIVICO = re.compile(r"\W{0,3}(?:(?:n(?:umero|r|\.|°|º)?\s{0,2})?civico|house\s(?:number|no\.?)|street\snumber|haus\s?-?(?:nummer|nr\.?)|num[eé]ro\sde\s(?:la\s)?(?:rue|voie|maison)|n[uú]mero\sde\s(?:la\s)?(?:calle|casa|puerta|porta))\W{0,3}", re.I)
_SOLO_NUMERO = re.compile(r"\W{0,3}(?:n(?:umero|umber|r|o)?|num[eé]ro|n[uú]mero|nummer)?[.°º]?\W{0,3}", re.I)
_VIA = re.compile(r"\W{0,3}(?:via|indirizzo|strada|piazza|street|address|strasse|straße|anschrift|rue|adresse|calle|direcci[oó]n|rua|endere[cç]o|morada)\b", re.I)
_IN_FONDO = re.compile(r"(?P<via>.{2,79}[^\W\d_][.)]?),?\s{1,3}(?:n(?:umero|r|\.|°|º)?\s{0,2})?(?P<n>\d{1,4}(?:\s?[/-]\s?[a-z0-9]{1,3}|\s?(?:bis|ter)|\s?[a-z])?)", re.I)
_DAVANTI = re.compile(r"(?P<n>\d{1,4}(?:\s?(?:bis|ter)|[a-z])?),?\s{1,3}(?P<via>(?:rue|avenue|av\.|boulevard|bd|place|chemin|impasse|all[eé]e|quai|[A-Z][a-z]{2,20}\s(?:street|road|lane|avenue|st\.?|rd\.?))\b.{0,70})", re.I)
_SEGNAPOSTO = re.compile(r"\W*(?:(?:scegli|selezion|seleziona|select|choose|pick|w[aä]hl|bitte|choisi|s[eé]lect|elig|elij|escolh|nessun[oa]?\b|none\b)[^\n]*)?", re.I)


def civico(elenco: dict) -> list[dict]:
    """«Via»: «via dei Glicini 31», e «Numero civico» vuoto: [«via dei Glicini» in «Via», «31» in «Numero civico»]. [] = non serve, o non si sa."""
    in_fila = [(n, v) for n, v in sorted(elenco.items()) if v[0] in _CAMPI and v[1]]
    for k, (n, (_t, nome, dentro)) in enumerate(in_fila):
        if not dentro or len(dentro) > 90 or not _VIA.match(nome) or _CIVICO.search(nome) or re.search(r"(?i)\bnumero\b|\bnumber\b|\bnr\b|\bposta\b|mail|\bpec\b|\bweb\b|\bip\b", nome):
            continue
        m = _IN_FONDO.fullmatch(" ".join(dentro.split())) or _DAVANTI.fullmatch(" ".join(dentro.split()))
        dove = next((x for x in in_fila if x[0] != n and _CIVICO.fullmatch(x[1][1])), None) or (in_fila[k + 1] if k + 1 < len(in_fila) and _SOLO_NUMERO.fullmatch(in_fila[k + 1][1][1]) and re.search(r"\w", in_fila[k + 1][1][1]) else None)
        if m and dove and not dove[1][2]:
            return [{"numero": n, "nome": nome, "testo": m["via"].strip(" ,")}, {"numero": dove[0], "nome": dove[1][1], "testo": " ".join(m["n"].split())}]
        if m and dove and pc_pagina.corto(dove[1][2]) == pc_pagina.corto(m["n"]):   # il 31 c'e' gia' nel suo campo: la domanda partiva con «via dei Glicini 31 31» (26/12/2026)
            return [{"numero": n, "nome": nome, "testo": m["via"].strip(" ,")}]
    return []


def voci_dette(stato: dict, nome: str, a: dict, elenco: dict, chiesto) -> list[dict]:
    """I menu ancora su «Scegli», e fra le voci ce n'e' una sola che l'utente ha detto: «lo voglio per sei mesi» → «6 mesi»."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return []
    fuori, voci = [], elenco_visto.scelte(stato, nome, a)
    senza_date = dato_rimasto._DATA_DETTA.sub(lambda m: "," if dato_rimasto._giorni(m[0]) else m[0], chiesto[:4000])
    detto = dato_rimasto._ora_uguale(dato_rimasto._piano(senza_date) + " , " + dato_rimasto._piano(conti_detti.cifre(senza_date)))
    for n, (tipo, suo, dentro) in elenco.items():
        if tipo != "menu a tendina" or not suo or not _SEGNAPOSTO.fullmatch(dentro or "") or dato_rimasto._DI_SERVIZIO.search(suo) or dato_rimasto._DELLA_PAGINA.search(suo):
            continue
        tutte = [v for v in voci.get(pc_pagina.piano(suo)) or [] if v and not _SEGNAPOSTO.fullmatch(v)]
        dette = [v for v in tutte if dato_rimasto._ha_detto(v, detto)]
        # «a me XL, a Nina quella da 9-10 anni e a Elio quella da 5-6»: in intero ne ha detta una sola, ma sono tre, e di chi e' questa scheda qui non si sa (AI vera, 27/12/2026)
        if len(dette) == 1 and sum(bool(re.search(rf"(?<![\w-]){re.escape(nudo)}(?![\w-])", detto)) for v in tutte if (nudo := re.sub(r"\s+(?:anni|years?|yrs)$", "", dato_rimasto._piano(v))) and re.search(r"\d", nudo)) > 1 \
                and dato_rimasto._piano(dette[0]) != re.sub(r"\s+(?:anni|years?|yrs)$", "", dato_rimasto._piano(dette[0])):
            continue
        if len(dette) != 1 or re.fullmatch(r"\d+|\w{1,3}", dette[0]) and not dato_rimasto._ne_ha_parlato(suo, detto):
            continue
        if re.search(rf"{dato_rimasto._NEGATO}{re.escape(dato_rimasto._piano(dette[0]))}(?!\w)", detto):
            continue
        fuori.append({"numero": n, "nome": suo, "testo": dette[0]})
    return fuori


_IN_QUANTI = re.compile(r"(?i)^\W{0,3}(?:in\s)?quant[ie]\s(?:siete|persone|partecipanti|iscritti|sarete|venite)\b.{0,30}$|^\W{0,3}how many (?:of you|people|participants)\b.{0,30}$")


_UN_DATO_SOLO = re.compile(r"\b(?:nome|cognome|nominativo|telefono|cellulare|e-?mail|indirizzo|via|civico|cap|citta|comune|provincia|eta|anni|codice|targa|importo|prezzo|quantita|copie|name|surname|phone|mobile|address|zip|city|age|code|plate|"
                           r"vorname|nachname|telefon|adresse|plz|alter|nom|prenom|telephone|ville|code postal|nombre|apellidos?|telefono|direccion|ciudad|edad|sobrenome|endereco|cidade|idade)\b")


def al_posto(stato: dict, nome: str, a: dict) -> bool:
    """«Elio» scritto in «Nome e cognome», dove c'era gia' «Renzo»: ne usciva «Renzo Elio», e al giro dopo «Renzo Elio Elio» (AI vera, 27/12/2026). Un campo che tiene un dato solo si riscrive, non si allunga."""
    if nome != "pc_browser_scrivi" or not isinstance(a, dict) or not str(a.get("testo") or "").strip() or any(a.get(k) for k in ("sostituisci", "in_cima", "tasti", "x")):
        return False
    _n, tipo, suo, dentro = elenco_visto._di_chi(elenco_visto._elenco(stato, nome, a), a, False)
    return tipo == "campo di testo" and bool(str(dentro or "").strip()) and len(suo) < 90 and bool(_UN_DATO_SOLO.search(pc_pagina.piano(suo)))


def sceglie_quanti(stato: dict, nome: str, a: dict, chiesto) -> tuple[str, dict]:
    """Un clic sul menu «In quanti siete?» non lo apre, e per scegliere ci voleva un'altra domanda all'AI: se il numero l'ha detto l'utente lo sceglie subito (AI vera, 27/12/2026)."""
    if nome != "pc_browser_clicca" or not isinstance(a, dict) or any(a.get(k) for k in ("testo", "voce", "x", "serie", "doppio", "tasto")):
        return nome, a
    elenco = elenco_visto._elenco(stato, nome, a)
    numero, tipo, _suo, _dentro = elenco_visto._di_chi(elenco, a, True)
    cose = in_quanti(stato, nome, a, elenco, chiesto) if tipo == "menu a tendina" else []
    return ("pc_browser_scrivi", {**a, **cose[0]}) if cose and cose[0]["numero"] == numero else (nome, a)


def in_quanti(stato: dict, nome: str, a: dict, elenco: dict, chiesto) -> list[dict]:
    """«Siamo in tre», e «In quanti siete?» e' ancora 1: con «Avanti» usciva il modulo per una persona sola (AI vera, 27/12/2026)."""
    from . import quanto_in_tutto   # solo qui: serve soltanto adesso
    fuori = []
    for n, (tipo, suo, dentro) in elenco.items():
        if tipo not in ("menu a tendina", "campo di testo") or not _IN_QUANTI.match(suo or "") or not re.fullmatch(r"\d{1,2}|", (dentro or "").strip()) or not isinstance(chiesto, str):
            continue
        quanti = quanto_in_tutto.quantita(dato_rimasto._piano(chiesto[:4000])).get("persona")
        if quanti is None:   # coi bambini nella stessa frase il conto preciso non lo da': «siamo in tre» resta tre
            detti = {quanto_in_tutto._quanto(m[1]) for m in re.finditer(rf"\b(?:siamo|saremo|veniamo|andiamo) (?:solo )?in ({quanto_in_tutto._N})\b", dato_rimasto._piano(chiesto[:4000]))}
            quanti = detti.pop() if len(detti) == 1 else None
        voci = elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or []
        if isinstance(quanti, int) and 1 < quanti < 60 and str(quanti) != (dentro or "").strip() and (tipo == "campo di testo" or str(quanti) in voci):
            fuori.append({"numero": n, "nome": suo, "testo": str(quanti)})
    return fuori[:1]


_SETTIMANA = tuple(re.compile(rf"\b(?:{g})", re.I) for g in (
    "luned|monday|montag|lundi|lunes|segunda", "marted|tuesday|dienstag|mardi|martes|ter[cç]a", "mercoled|wednesday|mittwoch|mercredi|mi[eé]rcoles|quarta", "gioved|thursday|donnerstag|jeudi|jueves|quinta",
    "venerd|friday|freitag|vendredi|viernes|sexta", "sabato|saturday|samstag|samedi|s[aá]bado", "domenica|sunday|sonntag|dimanche|domingo"))
_LIBERO = r"(?:liber[oaie]|disponibil[ei]|utile|free|available|open|frei\w{0,2}|libres?|disponibles?|livres?|dispon[ií]ve(?:l|is))"
_IL_PRIMO = re.compile(rf"\b(?:prim[oa]|first|next|erste[rnms]?|n[aä]chste[rnms]?|premi[eè]re?|primera?|primeir[oa])\s(?P<x>(?:[^\W\d_]{{2,14}}\s){{0,5}}){_LIBERO}\b(?P<y>[^.,;:!?\n]{{0,24}})", re.I)
_FRA_POCO = re.compile(r"\b(?:oggi|domani|dopodomani|stasera|today|tonight|tomorrow|heute|morgen|[uü]bermorgen|aujourd['’]hui|demain|hoy|hoje|amanh[aã]|mañana)\b", re.I)
_PRESO = re.compile(r"\b(?:complet[oaie]|esaurit[oaie]|pien[oaie]|occupat[oaie]|non disponibil\w*|chius[oaie]|full(?:y booked)?|sold out|booked|unavailable|closed|ausgebucht|voll|belegt|complete?|ferm[eé]e?|llen[oa]|agotad[oa]|cerrad[oa]|esgotad[oa]|lotad[oa]|fechad[oa])\b", re.I)
_PARTI_DEL_GIORNO = tuple(re.compile(p, re.I) for p in (r"\b(?:mattin|morning|vormittag|matin|ma[nñ]ana por|manh[aã])", r"\b(?:pomerigg|afternoon|nachmittag|apr[eè]s-midi|tarde)", r"\b(?:sera\b|serale|evening|abend|soir|noche|noite)"))


def primo_libero(voci: list[str], chiesto) -> str:
    """«Al primo sabato che ha libero», e nel menu ci sono i giorni coi pieni segnati: quale? E' un conto, non un ragionamento. "" = non l'ha chiesto, o non si sa."""
    m = _IL_PRIMO.search(chiesto[:4000]) if isinstance(chiesto, str) else None
    if not m:
        return ""
    detto, oggi, trovati = f"{m['x']} {m['y']}", datetime.date.today(), []
    quali = [k for k, g in enumerate(_SETTIMANA) if g.search(detto)]
    resto = quello_che_ha_gia.senza_quelle_di_prima(chiesto[:4000]).replace(m[0], " ")   # «domenica 10 gennaio, il primo orario libero»: il giorno l'ha gia' detto
    if date_campo._giorni(resto, oggi) or not quali and (_FRA_POCO.search(resto) or any(g.search(resto) for g in _SETTIMANA)):
        return ""
    parte = [p for p in _PARTI_DEL_GIORNO if p.search(detto)]
    for v in voci:
        giorni = date_campo._giorni(str(v)[:200], oggi)[:1]
        if not giorni:
            continue
        anno, mese, giorno = giorni[0]
        try:
            g = datetime.date(anno or oggi.year, mese, giorno)
        except (TypeError, ValueError):
            return ""
        g = g.replace(year=g.year + 1) if not anno and g < oggi else g
        if g < oggi or _PRESO.search(v) or quali and g.weekday() not in quali or parte and any(p.search(v) for p in _PARTI_DEL_GIORNO) and not all(p.search(v) for p in parte):
            continue
        trovati.append((g, v))
    return min(trovati, key=lambda x: x[0])[1] if trovati else ""


def _il_primo_giorno(stato: dict, nome: str, a: dict, elenco: dict, chiesto) -> list[dict]:
    """Il menu dei giorni che non e' ancora sul primo libero: quello giusto."""
    for n, (tipo, suo, dentro) in elenco.items():
        if tipo == "menu a tendina" and suo and (voce := primo_libero(elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [], chiesto)) and pc_pagina.piano(voce) != pc_pagina.piano(dentro):
            return [{"numero": n, "nome": suo, "testo": voce}]
    return []


def _chiamata(nome: str, a: dict, d: dict) -> tuple[str, dict]:
    pagina = nome.startswith("pc_browser_")
    return ("pc_browser_scrivi" if pagina else "pc_scrivi_testo"), {**d, "sostituisci": True, **{k: a[k] for k in ("mano", "pc", "serie") if a.get(k)}}


def _detti(cose: list[dict]) -> str:
    return ", ".join(f"tolta la spunta da «{d['nome'][:60]}»" if "via" in d or d.get("metti") is False else f"messa la spunta a «{d['nome'][:60]}»" if d.get("metti") else f"«{d['testo'][:60]}» in «{d['nome'][:50]}»" for d in cose)


def non_volute(stato: dict, nome: str, elenco: dict, chiesto) -> list[dict]:
    """«Il pranzo invece no», e il sito il pranzo l'aveva gia' spuntato lui. L'app lo diceva all'AI, che ha premuto lo stesso: iscritti in tre col pranzo, e nella risposta «pranzo: escluso» (AI vera, 27/12/2026).
    Toglierla e' quello che ha chiesto l'utente. Non per «Senza latte», che dice gia' di no lei, e non se l'ha toccata qualcuno."""
    if nome != "pc_browser_clicca" or not isinstance(chiesto, str):
        return []
    toccati = stato.get("toccati_pc") or set()
    return [{"numero": n, "nome": v[1], "testo": "", "via": True} for n, v in elenco.items() if v[0] == "casella" and v[2].startswith("spuntat") and not spunte.di_che(v[1]) and dato_rimasto._piano(v[1]) not in toccati
            and not spunte.di_pubblicita(v[1], chiesto) and spunte.non_la_vuole(v[1], chiesto)][:3]


def pubblicita(elenco: dict, chiesto) -> list[dict]:
    """«Niente pubblicità», e «Voglio ricevere le offerte…» il sito l'ha gia' spuntata lui."""
    return [{"numero": n, "nome": v[1], "testo": "", "via": True} for n, v in elenco.items() if v[0] == "casella" and v[2].startswith("spuntat") and spunte.di_pubblicita(v[1], chiesto)][:3]


# Un modulo in due pagine: «Vai avanti» non lo manda ancora, ma e' da qui che si esce col giorno vecchio, e l'AI poi ha premuto «Conferma» (26/12/2026).
_AVANTI = re.compile(r"(?i)^(?:(?:vai |andiamo )?avanti\b|(?:continua|prosegui|procedi|successiv[oa]|pagina successiva|passo successivo|controlla|rivedi|riepilogo|next|continue|proceed|review|go on|weiter|fortfahren|suivant|continuer|poursuivre|siguiente|"
                     r"continuar|seguir|avan[çc]ar|pr[óo]ximo|seguinte)\b)")


# «Aggiungi anche la stufa a pellet», e «Vai avanti» con la casella ancora vuota: nella pagina dopo la casella non c'e' piu', e l'appuntamento e' stato confermato senza (26/12/2026).
_LA_AGGIUNGE = re.compile(r"\b(?:aggiung\w*|mett(?:i|ici|ilo|ila|imi|ete|iamo|o)|inclu\w+|compres[oaie]|anche|pure|vogli\w+|vorre\w+|(?:mi|ci|gli|le) serv\w+|prend(?:i|o|iamo|imi)|spunt\w+|attiv\w+|scegli\w*|segn(?:a|ala|alo)|con|add|include|also|too|want|need|tick|check|with|"
                          r"hinzufugen|fuge|auch|mochte|brauche\w*|mit|ajout\w+|aussi|veux|voudrais|avec|anad\w+|agreg\w+|tambien|quier\w+|necesit\w+|adicion\w+|tambem|quer\w*|com)\b")


# Una casella che costa, si rinnova, assicura o da' un consenso: «con la piscina, occhio al rinnovo» non basta, ci vuole un verbo che la chiede.
_IMPEGNA = re.compile(r"[€$£%]|\b(?:euro|assicur|insur|versicher|assur|segur|rinnov|renew|abbonament|consens|autorizz|accett|donazion|offerta|premium|garanzia|extra)|\d[.,]\d\d\b")
_LA_VUOLE = re.compile(r"\b(?:aggiung\w*|mett(?:i|ici|ilo|ila|imi|ete|iamo|o)|voglio|vorrei|vogliamo|prend(?:i|iamo|o)|includi|inserisci|spunta|add|include|want|hinzufugen|mochte|ajout\w+|veux|voudrais|anad\w+|agreg\w+|quier\w+|adicion\w+|quer\w*)\b")
_CI_PENSA_DOPO = re.compile(r"\b(?:dimmi|quanto|se c|evit\w*|occhio|attent\w*|dopo|esclus\w*|toglil\w*|tolt\w*|al bar|fuori|la facci\w+|lo facci\w+|la prend\w+|lo prend\w+|lo trovi\w+|ci pens\w+|valut\w+|l altra volta)\b")


def caselle_dette(stato: dict, elenco: dict, bottone: str, chiesto) -> list[dict]:
    """Prima di «Avanti»: le caselle che l'utente ha chiesto di aggiungere, dette con tutte le loro parole. Col pulsante che chiude le dice gia' all'AI dato_rimasto.fermo."""
    if not isinstance(chiesto, str) or not _AVANTI.search(bottone) or fine_lavoro._CHIUDE.search(bottone):
        return []
    detto, fuori = dato_rimasto._piano(chiesto[:4000]), []
    for nome in dato_rimasto._da_spuntare(elenco, stato.get("toccati_pc") or set(), detto):
        radici = [p if len(p) < 6 else p[:-1] for p in re.findall(r"[a-z]{4,}", dato_rimasto._piano(nome))]
        for frase in re.split(r"[.;:!?\n]", detto):
            posti = [m.start() if (m := re.search(rf"(?<!\w){re.escape(r)}", frase)) else -1 for r in radici]
            accanto = re.split(r",| e | ma | and | but | und | et | y ", frase[:max(0, min(posti, default=0))])[-1]
            if posti and min(posti) >= 0 and (_LA_VUOLE if _IMPEGNA.search(dato_rimasto._piano(nome)) else _LA_AGGIUNGE).search(accanto) and not _CI_PENSA_DOPO.search(frase[max(0, min(posti) - 40):]):
                fuori += [{"numero": n, "nome": nome, "testo": "", "metti": True} for n, v in elenco.items() if v[0] == "casella" and v[1] == nome][:1]
                break
    return fuori[:3]


def _bottone(a: dict) -> str:
    """Il pulsante che sta per premere. "" = una casella: «Mandatemi le novità» comincia come un pulsante che manda, e prima di quel clic l'app ne toglieva la spunta, che il clic subito dopo rimetteva (26/12/2026)."""
    return "" if elenco_visto.si_spunta(a.get("nome")) else pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))


async def _scrivi(stato: dict, nome: str, a: dict, cose: list[dict], fai) -> tuple[list[dict], str]:
    """(quelle scritte davvero, l'ultima pagina)."""
    fatte, vista, gia = [], "", stato.setdefault("messi_dall_app", set())
    for d in cose:
        chiave = (str(a.get("mano") or ""), pc_pagina.corto(d["nome"]), d["testo"])
        if chiave in gia:   # l'ha gia' scritto una volta, e non e' bastato: adesso tocca all'AI
            continue
        gia.add(chiave)
        elenco = elenco_visto._elenco(stato, nome, a)
        if elenco.get(d["numero"], ("", ""))[1] != d["nome"]:   # intanto la pagina e' cambiata: si va per nome
            d = {k: v for k, v in d.items() if k != "numero"}
        spunta = "via" in d or "metti" in d
        strumento, dati = (nome, {"nome": f"casella: {d['nome']}", "acceso": bool(d.get("metti")), **{k: a[k] for k in ("mano", "pc", "serie") if a.get(k)}}) if spunta else _chiamata(nome, a, d)
        dopo = await fai(strumento, dati)
        if dopo.startswith(_NON_ANDATA):
            break
        fatte.append(d)
        vista = dopo
        dato_rimasto.segna(stato, strumento, dati, dopo)
        ha_risposto.segna_modulo(stato, strumento, dati, dopo)
    return fatte, vista


def _di_nuovo(stato: dict, a: dict, cose: list[dict]) -> None:
    """Questi si riscrivono anche se li aveva gia' messi l'app: un'altra riga nello stesso campo, o l'AI ci ha rimesso il suo numero."""
    stato.setdefault("messi_dall_app", set()).difference_update((str(a.get("mano") or ""), pc_pagina.corto(d["nome"]), d["testo"]) for d in cose)


async def prima(stato: dict, nome: str, a: dict, chiesto, fai) -> str:
    """Sta per premere «Invia la domanda»: prima il civico al suo posto, e i menu che l'utente ha detto. Che cosa ha messo, o ""."""
    if nome not in ("pc_browser_clicca", "pc_clicca_elemento") or stato.get("modo") == "piano" or not (bottone := _bottone(a)) or dato_rimasto._NON_UN_MODULO.search(bottone):
        return ""
    elenco, manda = elenco_visto._elenco(stato, nome, a), fine_lavoro._CHIUDE.search(bottone) or _AVANTI.search(bottone)
    contate = ""
    if dato_rimasto._porta_altrove(elenco, a):   # «Iscriviti» del menu in alto: apre una pagina, non manda il modulo
        return ""
    if (manda or quanti_nel_modulo.CERCA.match(bottone)) and (persone := quanti_nel_modulo.da_mettere(stato, nome, a, elenco, bottone)):   # «io, mia moglie e i due ragazzi di 9 e 13 anni»: il conto lo fa l'app
        _di_nuovo(stato, a, persone)
        if fatte := (await _scrivi(stato, nome, a, persone[:8], fai))[0]:
            contate = f"\n(Prima di premere ho messo io, contando chi viene: {_detti(fatte)}.)"
    if not manda:
        return contate
    foglio = come_nel_foglio.a_mano(stato, elenco, elenco_visto.scelte(stato, nome, a), estranei.intera(stato))   # «automatico» nella riga del documento, e «Cambio automatico» senza la spunta
    cose = [*civico(elenco), *in_quanti(stato, nome, a, elenco, chiesto), *voci_dette(stato, nome, a, elenco, chiesto), *_il_primo_giorno(stato, nome, a, elenco, chiesto), *pubblicita(elenco, chiesto), *non_volute(stato, nome, elenco, chiesto), *caselle_dette(stato, elenco, bottone, chiesto)]
    detto = contate
    if foglio:
        _di_nuovo(stato, a, foglio)
        if fatte := (await _scrivi(stato, nome, a, foglio[:6], fai))[0]:
            detto += f"\n(Prima di premere ho messo io, come dice il documento: {_detti(fatte)}.)"
    if not cose:
        return detto
    fatte, _vista = await _scrivi(stato, nome, a, cose[:8], fai)
    return detto + (f"\n(Prima di premere ho messo io, da quello che ha detto l'utente: {_detti(fatte)}.)" if fatte else "")


async def rimetti(stato: dict, nome: str, a: dict, esito: str, fai) -> str:
    """E' tornato al modulo che aveva lasciato a meta' per guardare un'altra pagina, e i campi sono di nuovo vuoti: li riempie l'app com'erano (26/12/2026: scelta la zona giusta, e mandato senza nome, via e targa)."""
    if not nome.startswith("pc_browser_") or stato.get("modo") == "piano" or not stato.get("lasciati") or esito.startswith(_NON_ANDATA):
        return esito
    m, mano = re.search(r"Browser di Jack, mano \d+: «[^»\n]{0,300}» \((https?://[^\s)]{1,400})\)", esito[:3000]), str(a.get("mano") or 1)
    scritti = stato["lasciati"].pop((mano, m[1]), None) if m else None
    if not scritti:
        return esito
    base, elenco = {k: a[k] for k in ("mano", "pc") if a.get(k)}, elenco_visto._elenco(stato, "pc_browser_scrivi", a)
    vuoti = [(v[1], scritti[v[1]]) for v in elenco.values() if v[1] in scritti and (v[0] in _CAMPI and not v[2] or v[0] == "menu a tendina" and _SEGNAPOSTO.fullmatch(v[2] or ""))]
    fatti = []
    for campo, testo in vuoti[:14]:
        dati = {**base, "nome": campo, "testo": testo}
        dopo = await fai("pc_browser_scrivi", dati)
        if dopo.startswith(_NON_ANDATA):
            break
        dato_rimasto.segna(stato, "pc_browser_scrivi", dati, dopo)
        ha_risposto.segna_modulo(stato, "pc_browser_scrivi", dati, dopo)
        fatti.append(campo)
        esito = dopo
    return esito + f"\n(Qui avevi gia' scritto, e andando via si era perso: li ho rimessi io com'erano, {', '.join(f'«{c[:40]}»' for c in fatti)}. Cambia solo quello che deve cambiare.)" if fatti else esito


_DELLA_PAGINA = re.compile(r"NON ACCETTATO: hai premuto «(?P<b>[^»\n]*)», ma la pagina non l'ha preso\. Dice:\n(?P<d>(?:· [^\n]*\n)+)")
_DEL_PROGRAMMA = re.compile(r"NON ACCETTATO: hai premuto «(?P<b>[^»\n]*)», ma il programma ha risposto «(?P<d>[^»\n]*)»")


async def dopo_il_no(stato: dict, nome: str, a: dict, esito: str, chiesto, fai) -> str:
    """La pagina non l'ha preso e dice perche': i dati scritti come li vuole li rimette l'app, e se non manca altro ripreme. L'esito, che l'AI vede al posto di quello di prima."""
    if nome not in ("pc_browser_clicca", "pc_clicca_elemento") or not esito.startswith("NON ACCETTATO") or stato.get("modo") == "piano":
        return esito
    m = _DELLA_PAGINA.match(esito) or _DEL_PROGRAMMA.match(esito)
    elenco = elenco_visto._elenco(stato, nome, a)
    if not m or not elenco:
        return esito
    dette, bottone = [r[2:] if r.startswith("· ") else r for r in m["d"].splitlines() if r.strip()], m["b"]
    persone, contati = quanti_nel_modulo.dopo_il_no(stato, nome, a, elenco, dette)   # «chi ha 13 anni o più viaggia come adulto»: si rifa' il conto (26/12/2026)
    _di_nuovo(stato, a, persone)
    da_fare = [*persone, *(d for d in come_la_vuole.correzioni(dette, elenco)[0] if d["nome"] not in contati)]
    gia = {d["nome"] for d in da_fare} | set(contati)
    parlati = lambda nome_campo: any(come_la_vuole._parla_di(pc_pagina.piano(r), nome_campo) for r in dette)  # noqa: E731
    cose = [*da_fare, *(d for d in civico(elenco) if d["nome"] not in gia), *(d for d in voci_dette(stato, nome, a, elenco, chiesto) if d["nome"] not in gia)]
    # «Ci sono dei minorenni: scrivi un genitore», e l'utente ha detto «i bambini di mio figlio Marco», tutti di quel cognome: costava altre tre domande all'AI (27/12/2026)
    from . import piu_persone   # solo qui: si appoggia a questo
    genitori = [{"numero": n, "nome": v[1], "testo": chi} for n, v in elenco.items() if v[0] == "campo di testo" and not v[2] and v[1] not in gia and (chi := piu_persone.genitore_giusto(v[1], "", estranei.intera(stato)))]
    cose += genitori[:1] if len(genitori) == 1 else []
    if not cose:
        return esito
    fatte, vista = await _scrivi(stato, nome, a, cose[:10], fai)
    if not fatte:
        return esito
    messi = {pc_pagina.corto(d["nome"]) for d in fatte} | {pc_pagina.corto(n) for n in contati if n not in {d["nome"] for d in persone if d not in fatte}}
    adesso = elenco_visto._elenco(stato, nome, a) or elenco
    messo_lui = len(genitori) == 1 and pc_pagina.corto(genitori[0]["nome"]) in messi
    if messo_lui:   # «sotto al telefono scrivi il nome di un genitore»: del telefono e del nome degli altri quella frase non si lamenta
        parlati = lambda nome_campo: any(come_la_vuole._parla_di(pc_pagina.piano(r), nome_campo) for r in dette if not piu_persone._GENITORE.search(r))  # noqa: E731
    restano = [v[1] for v in adesso.values() if v[0] in (*_CAMPI, "menu a tendina") and v[1] and pc_pagina.corto(v[1]) not in messi and (parlati(v[1]) or v[1] in elenco_visto.obbligatori(stato, nome, a) and _SEGNAPOSTO.fullmatch(v[2] or ""))]
    sicuro = lambda r: messo_lui and bool(piu_persone._GENITORE.search(r)) or any(come_la_vuole._parla_di(pc_pagina.piano(r), d["nome"]) for d in fatte) or bool(contati) and quanti_nel_modulo.del_conto(r)  # noqa: E731
    altro = [r for r in dette if ha_risposto.si_lamenta(r) and not sicuro(r) and not come_la_vuole.solo_il_no(r) and not re.search(r"(?i)\bcorregg|\brosso\b|\bdi nuovo\b|\bnon (?:è|e'|e|sono) (?:ancora )?(?:stat|partit|inviat|andat|prenotat|registrat|confermat)|\bnot (?:been )?(?:sent|submitted)\b|\bagain\b|\bnicht (?:gesendet|gespeichert)|\berneut\b|\bpas (?:été )?envoy|\bno se ha\b|\bnão foi\b", r)]
    if not restano and not altro and (chiave := ("ripremuto", str(a.get("mano") or ""), pc_pagina.corto(bottone))) not in stato.setdefault("messi_dall_app", set()):
        stato["messi_dall_app"].add(chiave)
        dopo = await fai(nome, {"nome": bottone, **{k: a[k] for k in ("mano", "pc", "serie") if a.get(k)}})
        if contati:
            quanti_nel_modulo.rifiutati(stato, a, dopo)
        if ha_risposto.finale(bottone) and nome == "pc_clicca_elemento":
            dopo = ha_risposto.del_programma(stato, nome, {**a, "nome": bottone}, dopo)
        return f"{dopo}\n(La prima volta non l'ha preso; ho corretto io, come voleva: {_detti(fatte)}, e ho premuto di nuovo.)"
    manca = [*(f"«{n[:60]}»" for n in restano[:6]), *(f"«{r[:160]}»" for r in altro[:4])]
    return (esito[:m.end()].rstrip("\n") + ("" if m.re is _DELLA_PAGINA else ".") + f"\nHo gia' corretto io, come vuole: {_detti(fatte)}. "
            + (f"Resta da sistemare: {'; '.join(manca)}. " if manca else "") + f"Metti solo quello, con le parole dell'utente, poi premi di nuovo «{bottone[:60]}». Finche' non c'e' una conferma non e' fatto: non dirlo.\n{vista}")
