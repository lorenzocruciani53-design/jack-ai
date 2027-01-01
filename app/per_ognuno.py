"""La stessa cosa per tante voci, in una chiamata: aprire ogni pagina di un elenco e leggerla, o registrare tante righe nello stesso modulo (25/12/2026).

Provando Jack con un'AI vera: di tredici rifugi su tre pagine ne ha aperti quattro; il parcheggio meno caro l'ha scelto dal «da 5,50 €» della prima pagina, senza aprirne uno; sei letture dei
contatori, una per una, e a meta' si e' perso. Farle tutte era scritto nelle istruzioni, ma a ogni giro l'AI rilegge tutto da capo e si stanca prima lei.
Qui l'AI dice una volta sola che cosa fare; il giro lo fa il codice, coi gesti di sempre (passi_pc.py): stessi permessi, stessi controlli, e quello che manda qualcosa a qualcuno non parte.
- leggi: apre ogni voce dell'elenco che c'e' davanti (link di una pagina, anche su piu' pagine; righe, schede o voci di un programma) e torna con quello che cambia da una all'altra;
- compila: per ogni riga scrive i campi, preme il pulsante e guarda che cosa risponde. Alla prima che non va si ferma, e dice quali ha fatto. Quelle gia' registrate non le rifa'.
Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import alle_italiano, campi_della_scheda, col_suo_nome, come_nel_foglio, del_gruppo, durate, elenco_visto, estranei, fine_lavoro, gia_in_elenco, ha_risposto, numeri_del_documento, passi_pc, pc_pagina, quanto_in_tutto, rimaste_fuori, schede_che_ci_sono
from .quale_riga import liscio

NOME = "pc_ognuno"
MASSIMO = 40        # voci in una chiamata
PAGINE = 12         # pagine di un elenco («Pagina successiva»)
LETTERE = 14_000    # di tutto quello che torna all'AI
_NON_ANDATO = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON", "Jack su")
_AVANTI = re.compile(r"(?i)^\W*(?:pagina successiva|successiv[ae]|avanti|prossim[ae](?: pagina)?|altri risultati|next(?: page)?|older|weiter|nächste(?: seite)?|suivant[es]?|page suivante|siguientes?|p[aá]gina siguiente|pr[oó]xim[ao](?: p[aá]gina)?|seguinte|›|»|>)\W*$")
_TAGLIATO = "pc_browser_elementi con «cerca» per trovarli"
_CHIUDE = re.compile(r"(?i)^(?:chiudi|annulla|esci|close|cancel|exit|schlie[sß]en|abbrechen|fermer|annuler|cerrar|cancelar|fechar|ok)$")
_RIGA = re.compile(r"(?m)^[ \t]*(\d{1,4})\. (link|pulsante|riga|voce di elenco|voce|scheda): (.*)$")
_DI = re.compile(r"\(di: (.{2,80}?)\)(?=\s|$)")
_ALTRE_VOCI = {"items": "voci", "nomi": "voci", "links": "voci", "link": "voci", "elementi": "voci", "rows": "righe", "record": "righe", "records": "righe", "dati": "righe", "bottone": "pulsante", "button": "pulsante", "salva": "pulsante",
               "azione": "fai", "action": "fai", "apri_con": "apri", "open": "apri", "contiene": "cerca", "parole": "cerca", "cosa": "cerca"}


# ---- quali voci

def _pulito(nome: str) -> str:
    return pc_pagina.nome_pulito(re.sub(r"\s*\[=[^\]]*\]", "", nome).replace("[cursore qui]", "").replace("[nuovo]", ""))


def dell_elenco(testo: str) -> list[dict]:
    """Le voci di un elenco arrivato dal PC: {i: numero, t: tipo, n: nome, g: di che cosa e'}."""
    return [{"i": int(m[1]), "t": m[2], "n": _pulito(m[3]), "g": d[1] if (d := _DI.search(m[3])) else ""} for m in _RIGA.finditer(str(testo or "")) if _pulito(m[3])]


def _chiave(nome: str) -> str:
    """Che cosa hanno in comune «Rifugio Corno Storto» e «Rifugio Dente Largo»."""
    parole = re.findall(r"[^\W\d_]{4,}", liscio(nome))
    return parole[0] if parole and liscio(nome).startswith(parole[0]) else ""


# Il link che apre una scheda, e non dice quale: «Vai alla scheda», «Dettagli», «Scopri di piu'».
_GENERICO = re.compile(r"(?:(?:vedi|guarda|apri|leggi|scopri|vai a|visualizza|mostra)(?:lla|l)?(?: (?:la|il|i|lo|gli|le|tutt[aoi]|di|la sua))? ?)?(?:scheda(?: completa)?|dettagl(?:i|io)|info(?:rmazioni)?|maggiori informazioni|piu informazioni|di piu|piu|tutto|descrizione|pagina|"
                       r"prezz[oi]|disponibilita|continua(?: a leggere)?|vedi|guarda|apri|leggi|scopri)|(?:(?:view|see|show|read|learn|get|open)(?: the| all| full)? ?)?(?:details?|more(?: info(?:rmation)?)?|info|page|view|open)|"
                       r"(?:(?:zum|zur|zu den) )?(?:angebot|details?|seite|mehr(?: erfahren| infos?| lesen)?|weitere informationen|ansehen|anzeigen)(?: ansehen| anzeigen)?|"
                       r"(?:(?:voir|lire|en savoir)(?: la| le| les)? ?)?(?:fiche|details?|plus|la suite|voir)|(?:(?:ver|leer|mas|saiba|ler)(?: la| el| a| o)? ?)?(?:ficha|detalles?|detalhes?|mas(?: informacion)?|mais(?: informacoes)?|informacion|ver)")
# Il link che fa vedere una cosa, e dice quale: «Vedi Mulo», «Scheda di Anna».
_MOSTRA = frozenset("vedi guarda scopri apri leggi scheda dettagli visualizza view details discover ansehen voir decouvrir fiche ficha detalles detalhes".split())


def etichetta(v: dict) -> str:
    """Di quale si parla: «Liceo artistico La Fornace» e non «Vai alla scheda», «Mulo» e non «Vedi Mulo»."""
    if v["g"] and _GENERICO.fullmatch(" ".join(liscio(v["n"]).split())):
        return v["g"]
    nudo = re.sub(r"^(?:[Vv]edi|[Gg]uarda|[Ss]copri|[Aa]pri|[Vv]isualizza|[Vv]iew|[Ss]ee|[Dd]iscover|[Vv]oir|[Dd]écouvrir|[Vv]er)\s{1,3}(?=[A-ZÀ-Þ0-9«\"])", "", v["n"])
    return nudo if len(nudo) >= 2 else v["n"]


def gruppo(voci: list[dict], tipi=("link",)) -> list[dict]:
    """Le voci che si somigliano, almeno tre: lo stesso nome tante volte («Dettagli»), o la stessa parola davanti («Rifugio …»). Il gruppo piu' grande."""
    buone = [v for v in voci if v["t"] in tipi and not fine_lavoro._CONTORNO.match(v["n"]) and not _AVANTI.match(v["n"]) and not re.fullmatch(r"\W*\d{1,4}\W*", v["n"])]
    gruppi: dict[tuple, list[dict]] = {}
    for v in buone:
        gruppi.setdefault(("uguale", v["n"]), []).append(v)
        if k := _chiave(v["n"]):
            gruppi.setdefault(("parola", k), []).append(v)
    migliori = [g for (come, _k), g in gruppi.items() if len(g) >= 3 and (come == "uguale" or len({v["n"] for v in g}) >= 3)]
    return max(migliori, key=len, default=[])


def _con_la_cella(voci: list[dict], voluto: str) -> list[dict]:
    """«2A» e' la riga «2A | 21 | 19»: la prima casella, se no quella che ce l'ha dentro uguale. Era li' davanti, e la risposta era «in questa finestra non c'e' «2A»» (26/12/2026)."""
    voluto = pc_pagina.piano(voluto)
    for quante in (1, None):
        if trovate := [v for v in voci if " | " in v["n"] and voluto in [pc_pagina.piano(c) for c in v["n"].split(" | ")[:quante]]]:
            return trovate
    return []


def _dette(voci: list[dict], dette: list[str], tipi) -> tuple[list[dict], list[str]]:
    """(le voci dell'elenco coi nomi che ha detto l'AI, i nomi che non ci sono)."""
    buone, scelte, mancano = [v for v in voci if v["t"] in tipi], [], []
    for d in dette:
        voluto = _pulito(re.sub(r"^\s*\d{1,4}\.\s+(?:[a-z ]{3,16}:\s+)?", "", d))
        trovate = _con_la_cella(buone, voluto) or pc_pagina.con_nome(buone, voluto) or [v for v in buone if v["g"] and pc_pagina.con_nome([{"n": v["g"]}], voluto)]
        if not trovate and len(sue := set(liscio(voluto).split())) >= 2:   # «Matteo Riva», e la riga e' «Riva Matteo | 2A»
            trovate = [v for v in buone if " | " in v["n"] and set(liscio(v["n"].split(" | ")[0]).split()) == sue]
        scelte += trovate if len(dette) == 1 else trovate[:1]
        if not trovate:
            mancano.append(d)
    return list({(v["i"], v["n"]): v for v in scelte}.values()), mancano


def _come_quelle(scelte: list[dict]):
    """Nelle altre pagine dell'elenco si prendono le voci dello stesso tipo: «Rifugio …», o «Dettagli»."""
    nomi = {v["n"] for v in scelte}
    if len(nomi) == 1 and len(scelte) > 1:
        return lambda v: v["n"] in nomi
    chiavi = {_chiave(v["n"]) for v in scelte}
    return (lambda v: _chiave(v["n"]) in chiavi) if len(chiavi) == 1 and "" not in chiavi else None


# ---- quello che torna

def _righe_utili(testo: str) -> list[str]:
    """Le righe di una pagina o di una finestra, senza i numeri dell'elenco e senza le note per Jack."""
    fuori = []
    for r in str(testo or "").splitlines():
        r = " ".join(re.sub(r"^\s*(?:\d{1,4}\. (?:testo|riga|campo di testo|area di testo|casella|scelta|menu a tendina|voce di elenco|voce): |· |- )", "", r).split())
        if r and not re.match(r"\d{1,4}\. |\((?!contiene)|Mano \d|Browser di Jack|Adesso, finestra|Finestra «|Nella pagina si legge|RICORDO|Cliccato «|Ora e' davanti", r):
            fuori.append(r[:400])
    return list(dict.fromkeys(fuori))


_UN_FILM = re.compile(r"\*\*[^\n]{1,120}\*\* – [^\n]{0,80}?\d[:.]\d\d")   # una riga di programma_film.py: lo stesso film, alla stessa ora, in tutti i cinema


def _insieme(lette: list[tuple[str, str, list[str]]], cerca: str) -> str:
    """Le pagine una sotto l'altra: quello che c'e' scritto in tutte una volta sola, e poi di ognuna solo quello che cambia."""
    quante = len(lette)
    lette = [(n, u, del_gruppo.con_le_colonne(righe)) for n, u, righe in lette]   # prima di togliere le intestazioni, che sono uguali in tutte
    volte: dict[str, int] = {}
    for _n, _u, righe in lette:
        for r in righe:
            volte[r] = volte.get(r, 0) + 1
    uguali = [r for r, n in volte.items() if quante >= 3 and n == quante and not _UN_FILM.match(r)]
    pezzi = [(n, u, [r for r in righe if r not in set(uguali)]) for n, u, righe in lette]
    parole = [liscio(p) for p in re.split(r"[,;|]", cerca) if len(p.strip()) >= 2]
    if parole and sum(len(r) for _n, _u, rr in pezzi for r in rr) > LETTERE:
        def vicine(righe: list[str]) -> list[str]:
            si = {j for i, r in enumerate(righe) if any(p.strip() in liscio(r) for p in parole) for j in (i - 1, i, i + 1)}
            return [r for i, r in enumerate(righe) if i in si or i == 0] or righe
        pezzi = [(n, u, vicine(righe)) for n, u, righe in pezzi]
    a_testa, fuori = max(250, LETTERE // max(1, quante)), []
    for n, u, righe in pezzi:
        quanto, tenute = 0, []
        for r in righe:
            if quanto + len(r) > a_testa:
                tenute.append("(… c'e' dell'altro: per leggerlo tutto apri questa da sola)")
                break
            tenute.append(r)
            quanto += len(r) + 1
        fuori.append(f"=== {n}" + (f" ({u})" if u else "") + "\n" + ("\n".join(tenute) or "(niente di diverso dalle altre)"))
    comune = " / ".join(uguali)[:600]
    return "\n".join(fuori) + (f"\n\n(Scritto uguale in tutte: {comune})" if comune else "")


def _lista(x) -> list:
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except (ValueError, RecursionError):
            x = [p.strip() for p in re.split(r"[;\n]|,\s", x) if p.strip()]
    return x if isinstance(x, list) else [x] if x not in (None, "") else []


def _titolo(testo: str) -> str:
    """La finestra o la pagina dove ci si trova dopo un gesto."""
    trovati = list(re.finditer(r"(?:Adesso, finestra|Finestra|mano \d{1,3}:|Mano \d{1,3}:) «([^»\n]{0,300})»", str(testo or "")))
    return trovati[-1][1] if trovati else ""


# ---- leggi

async def _leggi_sito(stato: dict, a: dict, uno, dico) -> str:
    stato["nel_giro"] = True   # le apre tutte: «quale delle due?» non si chiede (ai_router._esegui_schermo)
    try:
        return await _tutte(stato, a, uno, dico)
    finally:
        stato.pop("nel_giro", None)


_GUARDANO = ("pc_elementi", "pc_finestre", "pc_file_leggi", "pc_browser_leggi", "pc_browser_elementi", "pc_browser_apri", "ricerca_web", "ricerca_approfondita", "leggi_pagina_web")


def _solo_guardato(stato: dict) -> bool:
    """Da quando le ha lette non ha toccato niente: quello che c'era scritto vale ancora. Se ha cliccato, scritto o registrato si rileggono davvero."""
    fatti = list(stato.get("fatti_pc") or ())
    da = next((i for i in range(len(fatti) - 1, -1, -1) if fatti[i][0] == NOME and str(fatti[i][2]).startswith("LETTE")), None)
    return da is not None and all(n in _GUARDANO or str(e).startswith(("Errore", "NON ESEGUIT", "QUESTE PAGINE", "Nessuno strumento si chiama")) for n, _a, e in fatti[da + 1:])   # «pc_gnz» non esiste e non ha toccato niente (30/12/2026)


def _gia_lette(stato: dict, dette: list[str], cerca: str = "") -> str:
    """Le pagine che vuole le ha lette tutte poco fa: eccole di nuovo, una volta sola e senza riaprire niente. Con un'AI vera, letti i quattro cinema di Roma, li ha richiesti altre cinque volte, e l'app rispondeva «in questa pagina non c'e'…» (30/12/2026)."""
    gia = stato.get("ognuno_gia") or {}
    if not gia or not dette or gia.get("cerca", "") != cerca or not _solo_guardato(stato):
        return ""
    lette = [set(re.findall(r"\w{2,}", _pulito(n).lower())) for n in gia["nomi"]]
    volute = [set(re.findall(r"\w{2,}", _pulito(d).lower())) for d in dette]
    if not all(v and any(v <= n for n in lette) for v in volute):
        return ""
    if gia.get("ridette"):
        return "QUESTE PAGINE LE HAI GIA' LETTE, e te le ho gia' ridate tutte: sono qui sopra, e aprirle un'altra volta non cambia niente. Scrivi adesso la risposta per l'utente con quello che c'e' scritto."
    gia["ridette"] = True
    return ("QUESTE PAGINE LE HAI GIA' LETTE in questa risposta, e non le ho riaperte: qui sotto c'e' di nuovo tutto. Rispondi adesso all'utente con questo (se ti serve un altro giorno, apri una di quelle pagine e sceglilo li').\n" + gia["testo"])


async def _tutte(stato: dict, a: dict, uno, dico) -> str:
    if ridette := _gia_lette(stato, [str(v) for v in _lista(a.get("voci")) if str(v).strip()], str(a.get("cerca") or "")):
        return ridette
    mano = {"mano": a.get("mano") or 1, **({"pc": a["pc"]} if a.get("pc") else {})}

    async def fai(nome: str, argomenti: dict) -> str:
        dico(nome, argomenti)
        return await uno(stato, nome, {**mano, **argomenti})
    chi = ("browser", str(stato.get("pc_id") or ""), str(mano["mano"]))
    testo = await fai("pc_browser_elementi", {})
    if testo.startswith(_NON_ANDATO):
        return testo
    chi = stato.get("elenco_davanti") or chi
    voci, dette = dell_elenco(testo), [str(v) for v in _lista(a.get("voci")) if str(v).strip()]
    scelte, mancano = _dette(voci, dette, ("link", "pulsante")) if dette else (gruppo(voci), [])
    if mancano and (scelte or _TAGLIATO in testo):   # l'elenco che si vede finisce prima, e non sempre lo dice (certi siti lo allungano scorrendo): quelle che mancano si cercano per nome («UCI Cinemas Pioltello», «Roma Est»; 30/12/2026)
        for m in mancano[:8]:
            if not (altro := await fai("pc_browser_elementi", {"cerca": re.split(r"\s*\|\s*", _pulito(m))[0][:60]})).startswith(_NON_ANDATO):
                voci += [v for v in dell_elenco(altro) if v["i"] not in {x["i"] for x in voci}]
        scelte, mancano = _dette(voci, dette, ("link", "pulsante"))
    visto = stato.get("elenco_di_voci") or {}
    if (not scelte or len(mancano) * 2 > len(dette)) and visto.get("pagina") and str(visto["mano"]) == str(mano["mano"]) and (stato.get("dove_pc") or {}).get(chi) != visto["pagina"]:
        torna = await fai("pc_browser_apri", {"url": visto["pagina"]})   # l'elenco e' quello di una pagina fa: ne ha aperta una, e adesso le vuole tutte
        if not torna.startswith(_NON_ANDATO):
            voci = dell_elenco(testo if (testo := await fai("pc_browser_elementi", {})).startswith("Browser") else torna)
            scelte, mancano = _dette(voci, dette, ("link", "pulsante")) if dette else (gruppo(voci), [])
    if not scelte:
        link = [v["n"] for v in voci if v["t"] == "link"][:30]
        return ("Errore: " + (f"in questa pagina non c'e' {', '.join(f'«{m[:60]}»' for m in mancano[:4])}. " if mancano else "in questa pagina non c'e' un elenco di voci che si somigliano. ")
                + (f"I link sono: {', '.join(f'«{n[:60]}»' for n in link)}. Rifai la chiamata con in «voci» quelli da aprire." if link else "Apri prima la pagina con l'elenco."))
    come, viste, lette, no, pagina, altre = _come_quelle(scelte), set(), [], [], 1, bool(a.get("voci") is None or len(dette) == 1)
    solo, altri = (s if " " not in (s := str(a.get("solo") or "").strip()) else ""), []   # «tutti i licei»: gli istituti tecnici dello stesso elenco non si aprono
    limite = min(MASSIMO, a["al_massimo"]) if isinstance(a.get("al_massimo"), int) and a["al_massimo"] > 0 else MASSIMO   # quando lo fa l'app da sola ne legge meno (al_posto_suo.subito)
    casa = (stato.get("dove_pc") or {}).get(chi) or ""
    while True:
        stessi = len({v["n"] for v in scelte}) < len(scelte)
        for v in scelte:
            if len(lette) + len(no) >= limite or stato.get("schermo_fermato"):
                break
            suo = etichetta(v) if etichetta(v) != v["n"] else f"{v['n']} di {v['g']}" if stessi and v["g"] else v["n"]
            if (suo if not stessi or v["g"] else (pagina, v["i"])) in viste:
                continue
            viste.add(suo if not stessi or v["g"] else (pagina, v["i"]))
            if solo and _prima_parola(suo) != solo:
                altri.append(suo)
                continue
            if lette or no:   # si riparte ogni volta dall'elenco: da una pagina all'altra i numeri cambiano, e i nomi si ripetono
                if casa.startswith("http"):
                    await fai("pc_browser_apri", {"url": casa})
                else:
                    await fai("pc_browser_tasti", {"tasti": "alt+sinistra"})
            r = await fai("pc_browser_clicca", {"numero": v["i"], "nome": v["n"] + (f" (di: {v['g']})" if stessi and v["g"] else "")})
            if stato.get("schermo_fermato"):
                return r
            dove = (stato.get("dove_pc") or {}).get(chi) or ""
            if r.startswith(_NON_ANDATO):
                no.append(f"«{suo[:60]}»: {r[:160]}")
                continue
            from . import nella_sua_citta   # solo qui: si appoggia a questo
            if (giorno := nella_sua_citta.scegli_il_giorno(stato)) and not (altro := await fai(*giorno)).startswith(_NON_ANDATO):   # «domani a Milano»: ogni cinema si apre sul programma di oggi
                r = altro
            pieno = await fai("pc_browser_leggi", {})
            fine_lavoro.letto(stato, pieno)
            righe = _righe_utili(pieno if not pieno.startswith(_NON_ANDATO) else r)
            stato.setdefault("pagine_voci", {})[etichetta(v)] = righe[:120]
            lette.append((suo if not stessi or v["g"] else f"{v['n']} (il {len(lette) + 1}°)", dove if dove != casa else "", righe))
        if not (altre and come) or pagina >= PAGINE or len(lette) + len(no) >= limite or stato.get("schermo_fermato"):
            break
        testo = await fai("pc_browser_apri", {"url": casa}) if casa.startswith("http") else await fai("pc_browser_elementi", {})
        if not (dopo := next((v for v in dell_elenco(testo) if _AVANTI.match(v["n"])), None)):
            break
        testo = await fai("pc_browser_clicca", {"numero": dopo["i"], "nome": dopo["n"]})
        nuova = (stato.get("dove_pc") or {}).get(chi) or ""
        if testo.startswith(_NON_ANDATO) or nuova == casa or not nuova.startswith("http"):   # un elenco che si allunga nella stessa pagina: gli indirizzi non cambiano, e il giro ricomincerebbe da capo
            break
        testo, casa, pagina = await fai("pc_browser_elementi", {}), nuova, pagina + 1
        scelte = [v for v in dell_elenco(testo) if v["t"] in ("link", "pulsante") and come(v)]
        if not scelte:
            break
    if not lette:
        return "Errore: non sono riuscito ad aprirne nessuna. " + "; ".join(no[:4])
    stato["ognuno_letti"] = len(lette)
    col_suo_nome.segna(stato, lette)
    stato.setdefault("ognuno_pagine", {}).update({u: (n, "\n".join(righe)[:3000]) for n, u, righe in lette})
    restano = [etichetta(v) for v in scelte if not any(n.startswith(etichetta(v)) for n, _u, _r in lette) and etichetta(v) not in altri][:20] if len(lette) + len(no) >= limite else []
    continua = len(lette) + len(no) >= limite and not restano and altre and bool(come) and pagina < PAGINE and any(_AVANTI.match(v["n"]) for v in dell_elenco(testo))
    tutto = (f"LETTE {len(lette)} PAGINE, una per una" + (f" (l'elenco era su {pagina} pagine)" if pagina > 1 else "") + ". Di ognuna c'e' qui sotto quello che cambia dalle altre: usa questo, non riaprirle.\n"
            + _insieme(lette, str(a.get("cerca") or "")) + quanto_in_tutto.aggiungi(stato, estranei.intera(stato), {n: righe for n, _u, righe in lette})
            + del_gruppo.aggiungi(stato, estranei.intera(stato), {n: righe for n, _u, righe in lette}) + (f"\n\nNON APERTE: {'; '.join(no[:8])}" if no else "") + (f"\n\nNell'elenco non c'e': {', '.join(f'«{m[:60]}»' for m in mancano[:6])}." if mancano else "")
            + (f"\n\nNON APERTE perche' l'utente non le ha chieste: {', '.join(f'«{n[:60]}»' for n in altri[:20])}." if altri else "")
            + (f"\n\nMI SONO FERMATO A {limite}: restano {', '.join(f'«{n[:50]}»' for n in restano)}. Per quelle un'altra chiamata, con i nomi in «voci»." if restano else "")
            + (f"\n\nMI SONO FERMATO A {limite}, e l'elenco va avanti in un'altra pagina: se servono anche quelle, torna all'elenco, apri la pagina successiva e rifai {NOME}." if continua else ""))
    stato["ognuno_gia"] = {"nomi": [n for n, _u, _r in lette], "testo": tutto, "cerca": str(a.get("cerca") or "")}
    return tutto


async def _leggi_programma(stato: dict, a: dict, uno, dico) -> str:
    pc = {"pc": a["pc"]} if a.get("pc") else {}

    async def fai(nome: str, argomenti: dict) -> str:
        dico(nome, argomenti)
        return await uno(stato, nome, {**pc, **argomenti})
    testo = await fai("pc_elementi", {})
    if testo.startswith(_NON_ANDATO):
        return testo
    casa, voci, dette, apri = _titolo(testo), dell_elenco(testo), [str(v) for v in _lista(a.get("voci")) if str(v).strip()], str(a.get("apri") or "").strip()
    if dette:
        scelte, mancano = _dette(voci, dette, ("riga", "voce di elenco", "voce", "scheda", "link", "pulsante"))
    else:
        righe = [v for v in voci if v["t"] == "riga"]
        scelte, mancano = righe if len(righe) >= 2 else [v for v in voci if v["t"] in ("voce di elenco", "voce", "scheda")], []
    from . import al_posto_suo, fine_lavoro as _fine   # solo qui: si appoggiano a questo
    if not scelte and mancano and (altra := al_posto_suo.scheda_da_aprire(stato)):   # «Matteo Riva» non e' fra le presenze: c'e' la scheda «Bambini», mai aperta
        r = await fai(*altra)
        if not r.startswith(_NON_ANDATO):
            voci = dell_elenco(r)
            scelte, mancano = _dette(voci, dette, ("riga", "voce di elenco", "voce", "scheda", "link", "pulsante"))
            if not scelte:
                return f"Nella scheda che era aperta non c'e' {', '.join(f'«{m[:60]}»' for m in mancano[:4])}. Questa finestra ne ha altre: ho aperto io «{altra[1]['nome']}».\n{r}"
    if not scelte and (gia := gia_in_elenco.gia_cercati(stato, mancano)):
        return gia
    if not scelte:
        if (file := next((v for v in dette if re.search(r"\.[A-Za-z0-9]{2,5}$", str(v).strip()) and re.split(r"[\\/]", str(v).strip().lower())[-1] in {re.split(r"[\\/]", str(d).strip().lower())[-1] for d in stato.get("documenti_letti") or ()}), "")):   # sei giri a cercare sullo schermo un file che aveva gia' letto (1/1/2027)
            return f"Errore: «{file}» e' un file, e l'hai gia' letto: quello che c'e' dentro ce l'hai qui sopra. Non aprirlo e non cercarlo sullo schermo: fai adesso quello che ha chiesto l'utente (un documento o un foglio nuovo si fa con crea_file)."
        return "Errore: " + (f"in questa finestra non c'e' {', '.join(f'«{m[:60]}»' for m in mancano[:4])}." if mancano else "in questa finestra non c'e' un elenco.") + " Metti in «voci» le righe, le schede o le voci da aprire, coi nomi dell'elenco che hai davanti." + (f" {altrove}" if mancano and (altrove := _fine._dove_altro(stato)) else "")
    lette, no = [], []
    for v in scelte[:MASSIMO]:
        nome = v["n"].split(" | ")[0].strip() if v["t"] == "riga" and sum(x["n"].split(" | ")[0].strip() == v["n"].split(" | ")[0].strip() for x in voci if x["t"] == "riga") == 1 else v["n"]
        r = await fai("pc_clicca_elemento", {"nome": nome, **({"doppio": True} if v["t"] in ("riga", "voce di elenco") and not apri else {})})
        if apri and not r.startswith(_NON_ANDATO):
            r = await fai("pc_clicca_elemento", {"nome": apri})
        if stato.get("schermo_fermato"):
            return r
        if r.startswith(_NON_ANDATO):
            no.append(f"«{v['n'][:60]}»: {r[:160]}")
            if len(no) >= 3 and not lette:   # non e' cosi' che si aprono: meglio dirlo subito
                break
            continue
        fine_lavoro.letto(stato, r)
        lette.append((v["n"][:120], "", _righe_utili(r[max(0, r.rfind("Adesso, finestra «")):])))
        if (qui := _titolo(r)) and casa and qui != casa:   # ha aperto una finestra sua: si chiude, se no la prossima riga non c'e'
            chiudi = next((x["n"] for x in dell_elenco(r) if x["t"] == "pulsante" and _CHIUDE.match(x["n"])), "")
            r = await (fai("pc_clicca_elemento", {"nome": chiudi}) if chiudi else fai("pc_premi_tasti", {"tasti": "esc"}))
            if _titolo(r) not in ("", casa):
                await fai("pc_finestre", {"porta_davanti": casa})
    if not lette:
        return "Errore: non sono riuscito ad aprirne nessuna. " + "; ".join(no[:3]) + (" Se si aprono con un pulsante o da un menu, metti il suo nome in «apri»." if not apri else "")
    col_suo_nome.segna(stato, lette)
    return (f"LETTE {len(lette)} VOCI SU {len(scelte)}, una per una. Di ognuna c'e' qui sotto quello che cambia dalle altre: usa questo, non riaprirle.\n" + _insieme(lette, str(a.get("cerca") or ""))
            + quanto_in_tutto.aggiungi(stato, estranei.intera(stato), {n: righe for n, _u, righe in lette}) + del_gruppo.aggiungi(stato, estranei.intera(stato), {n: righe for n, _u, righe in lette})
            + (f"\n\nNON APERTE: {'; '.join(no[:8])}" if no else "") + (f"\n\nNell'elenco non c'e': {', '.join(f'«{m[:60]}»' for m in mancano[:6])}." if mancano else "")
            + (f"\n\nMI SONO FERMATO A {MASSIMO} di {len(scelte)}: per le altre un'altra chiamata, coi nomi in «voci»." if len(scelte) > MASSIMO else ""))


# ---- compila

def _record(a: dict) -> list[dict]:
    """Le righe da registrare: {"Campo": "valore"}, o una lista di valori coi nomi in «campi»."""
    campi, fuori = [str(c) for c in _lista(a.get("campi"))], []
    for r in _lista(a.get("righe")):
        if isinstance(r, list) and campi:
            r = dict(zip(campi, r))
        if isinstance(r, dict) and set(r) == {"campi"} and isinstance(r["campi"], dict):
            r = r["campi"]
        if isinstance(r, dict) and r:
            fuori.append({str(k).strip(): "" if v is None else v for k, v in r.items() if str(k).strip()})
    return fuori


_TANTE = re.compile(r"\b(?:tutt[ei]|ognun[oa]|ciascun[oa]?|ogni|un[oa] per un[oa]|all|each|every|alle|jede[rsnm]?|tou(?:te)?s|chaque|tod[oa]s|cada)\b")
_METTE = re.compile(r"\b(?:mett|inseri|registr|caric|aggiung|segn|riport|trascri|copi|ricopi|enter|add|insert|record|type|fill|put|eintrag|trag|eingeb|gib|saisi|ajout|introdu|anad|adicion)\w*")
_REGISTRA = re.compile(r"(?:registr|salva|aggiung|inseri|crea\b|memorizz|conferm|save|add\b|insert|create|record|speicher|hinzuf|eintrag|enregistr|ajout|guard|anad|agreg|adicion)")
_NON_DATI = re.compile(r"\b(?:cerca|ricerca|trova|filtr\w*|search|find|filter|such\w*|recherch\w*|busca\w*|password|captcha|coupon)\b")
PUNTINI = "…"


def pronta(stato: dict, chiesto, esito) -> str:
    """Sotto a un modulo, quando le cose da metterci sono tante: la chiamata che le registra tutte, coi nomi veri dei campi. Una per una un'AI ha registrato solo quella da saltare, e si e' fermata li'
    (25/12/2026). Una volta per modulo."""
    detto, elenco = liscio(str(chiesto or ""))[:3000], (stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}
    if not elenco or not _TANTE.search(alle_italiano.senza(detto)) or not _METTE.search(detto) or str(esito).startswith(_NON_ANDATO):
        return ""
    campi = {v[1]: v[0] for v in elenco.values() if v[0] in ("campo di testo", "area di testo", "menu a tendina", "casella") and 1 < len(v[1]) <= 60 and not _NON_DATI.search(liscio(v[1]))}
    pulsanti = [v[1] for v in elenco.values() if v[0] == "pulsante" and _REGISTRA.match(liscio(v[1]))]
    if len([1 for t in campi.values() if t != "casella"]) < 2 or len(campi) > 12 or len(pulsanti) != 1 or f"pulsante: {pulsanti[0]}" not in str(esito):
        return ""
    chi = (pulsanti[0], *campi)
    if chi in stato.setdefault("moduli_detti", set()):
        return ""
    stato["moduli_detti"].add(chi)
    riga = {n: "sì o no" if t == "casella" else "gg/mm/aaaa" if re.match(r"(?:data|date|datum|fecha)\b", liscio(n)) else PUNTINI for n, t in campi.items()}
    dove = "browser" if stato["elenco_davanti"][0] == "browser" else "schermo"
    return (f"\nTANTE VOLTE LO STESSO MODULO: non farle una per una. Una chiamata sola le registra tutte, coi nomi dei campi che vedi qui:\n{NOME} con "
            + json.dumps({"dove": dove, "fai": "compila", "righe": [riga, PUNTINI], "pulsante": pulsanti[0]}, ensure_ascii=False)
            + "\nUna riga per ognuna che ha il suo dato, com'e' scritto dove l'hai letto; chi quel dato non ce l'ha non si registra.")


def _di_nuovo(stato: dict, pulsante: str) -> str:
    """Ha mandato solo i nomi delle voci: la chiamata pronta coi campi del modulo che ha davanti, anche se gliel'avevamo gia' data (27/12/2026: due volte lo stesso errore, uguale)."""
    prima = stato.pop("moduli_detti", None)
    r = pronta(stato, estranei.intera(stato), f"pulsante: {pulsante}")
    stato["moduli_detti"] = (prima or set()) | (stato.get("moduli_detti") or set())
    return r


def _detta(r: dict) -> str:
    riga = next((" | ".join([c.strip() for c in str(v).split("|") if c.strip()][:2]) for k, v in r.items() if k.lower() == "riga" and v), "")   # di una riga che c'era gia' basta dire quale: coi dati di prima accanto a quelli nuovi non si capiva
    return ((f"{riga[:50]}: " if riga else "") + " · ".join(str(v)[:40] for k, v in r.items() if v not in ("", None, False) and k.lower() != "riga"))[:120]


_SI_CERCA = re.compile(r"(?i)\W{0,3}(?:cerca\w{0,3}|ricerca|trova|filtr[aoi]|search|find|filter|suche\w?|such|recherche\w?|rechercher|chercher|buscar?|busca|pesquisa\w?|procurar)\b")


def _campo(elenco: dict, nome: str) -> dict | None:
    """Il campo del modulo con quel nome (tipo e nome come sono scritti li')."""
    campi = [{"t": v[0], "n": v[1], "v": v[2]} for v in elenco.values() if v[0] in ("campo di testo", "area di testo", "menu a tendina", "casella", "scelta", "cursore") and v[1]]
    if not _SI_CERCA.match(str(nome)):   # «Cerca un titolo», sopra all'elenco, non e' il «Titolo» del modulo: registrato il primo gioco, il secondo non partiva piu' (27/12/2026)
        campi = [c for c in campi if not _SI_CERCA.match(c["n"])]
    trovati = pc_pagina.con_nome(campi, nome)
    return trovati[0] if trovati else None


def _solo_il_nome(righe: list[dict]) -> list[dict]:
    """Le righe dove c'e' soltanto di chi si parla, mentre nelle altre c'e' anche il dato: «interno 6: nessuno in casa» non si registra."""
    pieni = lambda r: [k for k, v in r.items() if str(v).strip() not in ("", "-", "/", "None") and not isinstance(v, bool) and not re.fullmatch(r"(?i)s[iì]['’]?|no|true|false|yes|x|vero|falso|(?:non )?spuntata", str(v).strip()) and not re.fullmatch(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}", str(v).strip())]  # noqa: E731
    quanti = [len(pieni(r)) for r in righe]
    return [r for r, n in zip(righe, quanti) if n <= 1] if sum(n >= 2 for n in quanti) > len(quanti) / 2 else []


def _gesti(elenco: dict, r: dict) -> list[dict]:
    fuori = []
    for k, v in r.items():
        campo = _campo(elenco, k) or {"t": "", "n": k, "v": ""}
        if campo["t"] == "casella":
            si = v if isinstance(v, bool) else pc_pagina.si_o_no(v)
            fuori.append({"fai": "togli" if not si else "spunta", "nome": campo["n"]})
        elif campo["t"] == "scelta":
            if (v if isinstance(v, bool) else pc_pagina.si_o_no(v)) is not False:
                fuori.append({"fai": "spunta", "nome": campo["n"] if isinstance(v, bool) or pc_pagina.si_o_no(v) else str(v)})
        elif v != "" or campo["v"]:
            fuori.append({"fai": "scrivi", "nome": campo["n"], "testo": str(v), "sostituisci": True})
    return fuori


def _com_e_andata(stato: dict, r: str, pulsante: str) -> tuple[bool, str]:
    """(si va avanti, che cosa ha risposto)."""
    if r.startswith(_NON_ANDATO) or r.startswith(passi_pc.FERMO) or passi_pc.DA_SOLO in r or "NON ACCETTATO" in r[:3000] or f"PREMUTO «{pulsante[:20]}" in r and "NON SI VEDE UNA CONFERMA" in r:
        return False, r
    if "(C'e' un avviso davanti che copre il resto" in r[-9000:]:   # e' rimasto li': «Conti Silvia ha gia' una guida alle 09:00», e si diceva «registrata» (26/12/2026)
        return False, r
    risposte = ha_risposto._risposte(r) or re.findall(r"la pagina avvisa: «([^»\n]{3,300})»", r)
    if risposte and not any(ha_risposto.accettato(x) for x in risposte) and any(ha_risposto.si_lamenta(x) for x in risposte):
        return False, r
    return True, " ".join(risposte)[:160]


_NUOVO = re.compile(r"(?i)^\W{0,3}(?:nuov[oaie]|new|neue?[rsn]?|nouve(?:au|lle)|nuev[oa]|nov[oa])\b(?!.{0,30}\b(?:finestra|scheda del browser|window|tab|cartella|folder|password|account|utente)\b)[^\n]{0,30}$|^\W{0,3}(?:aggiungi|inserisci|add|insert|hinzuf[üu]gen|ajouter|a[ñn]adir|adicionar)\b[^\n]{0,30}(?:…|\.\.\.)$")


def _apre_il_nuovo(elenco: dict, nomi: list[str], pulsante: str) -> str:
    """Il pulsante che apre la scheda vuota («Nuovo gioco...»), quando davanti c'e' l'elenco e non il modulo. "" = non ce n'e' uno solo, o qualche campo c'e' gia' (27/12/2026)."""
    if any(_campo(elenco, k) for k in nomi) or any(v[0] in ("pulsante", "link") and pc_pagina.corto(v[1] or "") == pc_pagina.corto(pulsante) for v in elenco.values()):   # il modulo e' gia' davanti, e un nome e' sbagliato
        return ""
    suoi = list(dict.fromkeys(v[1] for v in elenco.values() if v[0] in ("pulsante", "link", "voce di menu") and v[1] and _NUOVO.search(v[1].strip()) and pc_pagina.corto(v[1]) != pc_pagina.corto(pulsante)))
    return suoi[0] if len(suoi) == 1 else ""


async def _compila(stato: dict, a: dict, dove: str, uno, dico) -> str:
    righe, pulsante, apri = _record(a), pc_pagina.nome_pulito(str(a.get("pulsante") or "")), str(a.get("apri") or "").strip()
    si_vedra = False
    if righe and not pulsante:   # nel modulo davanti di pulsanti che registrano ce n'e' uno solo: chiederglielo costava una domanda all'AI (27/12/2026)
        from . import ha_risposto   # solo qui: serve soltanto adesso
        davanti = elenco_visto._elenco(stato, "pc_browser_clicca" if dove == "browser" else "pc_clicca_elemento", a)
        soli = list(dict.fromkeys(v[1] for v in davanti.values() if v[0] == "pulsante" and v[1] and ha_risposto.finale(v[1]))) if any(_campo(davanti, k) for r in righe for k in r) else []
        si_vedra = not soli and not apri and bool(_apre_il_nuovo(davanti, [k for r in righe for k in r if k.lower() != "riga"], ""))   # davanti c'e' l'elenco: il pulsante che salva sta nella scheda vuota, che fra poco apre l'app (27/12/2026)
        pulsante = pc_pagina.nome_pulito(soli[0]) if len(soli) == 1 else ""
    if not righe or not pulsante and not si_vedra:
        return ("Errore: per registrare servono «righe» (una per volta, coi nomi dei campi come si leggono: [{\"Nome\": \"Anna\", \"Metri\": \"12\"}, …]) e «pulsante» (quello che registra). Non ho fatto niente." + _di_nuovo(stato, pulsante))
    if any(str(v).strip() in (PUNTINI, "...", "gg/mm/aaaa", "sì o no") for r in righe for v in r.values()):
        return "Errore: al posto dei puntini ci vanno i dati veri, quelli che hai letto, una riga per ognuno. Non ho registrato niente."
    senza = _solo_il_nome(righe)
    righe = [r for r in righe if not any(r is x for x in senza)]
    if len(righe) > MASSIMO:
        return f"Errore: al massimo {MASSIMO} righe alla volta. Non ho fatto niente: dammi le prime {MASSIMO}."
    base = {**({"mano": a.get("mano") or 1} if dove == "browser" else {}), **({"pc": a["pc"]} if a.get("pc") else {})}
    clicca = "pc_browser_clicca" if dove == "browser" else "pc_clicca_elemento"

    async def fai(nome: str, argomenti: dict) -> str:
        dico(nome, argomenti)
        return await uno(stato, nome, {**base, **argomenti})
    gia = stato.setdefault("ognuno_fatti", set())
    firma = lambda r: json.dumps([pc_pagina.corto(pulsante), sorted((pc_pagina.corto(k), re.sub(r"^0(?=\d[:.]\d\d$)", "", str(pc_pagina.piano(v)))) for k, v in r.items() if v not in ("", False))], ensure_ascii=False)  # noqa: E731 - «9:00» e «09:00» sono la stessa riga
    firme = {id(r): firma(r) for r in righe}   # com'e' stata chiesta: piu' sotto «6» diventa «6 - Testa Bruno», e richiamata uguale non si riconoscerebbe
    da_fare = [r for r in righe if firme[id(r)] not in gia]
    if not da_fare:
        return f"REGISTRATE 0 RIGHE: tutte e {len(righe)} le avevi gia' registrate prima in questo lavoro, e non le ho rifatte: " + "; ".join(_detta(r) for r in righe)[:1500] + "."
    schede = primo = None   # tre arnie che ci sono gia', da aggiornare: prima si sceglie la riga, poi si apre la sua scheda (31/12/2026)
    if dove != "browser" and (not apri or not _NUOVO.search(apri)):
        davanti = elenco_visto._elenco(stato, clicca, base)
        if apri and not any(v[0] in ("riga", "voce di elenco") for v in davanti.values()) and not any(_campo(davanti, k) for r in da_fare for k in r) and not (await fai("pc_elementi", {})).startswith(_NON_ANDATO):
            davanti = elenco_visto._elenco(stato, clicca, base)
        if schede := schede_che_ci_sono.trova(stato, davanti, da_fare, apri, lambda k: _campo(davanti, k)):
            apri, primo = schede.apri, da_fare[0]
            if (scelta := await fai(clicca, {"nome": schede.righe[id(da_fare[0])][0]})).startswith(_NON_ANDATO):
                return scelta
    prima = await fai(clicca, {"nome": apri}) if apri else await fai("pc_browser_elementi" if dove == "browser" else "pc_elementi", {})
    if prima.startswith(_NON_ANDATO):
        return prima
    elenco = elenco_visto._elenco(stato, clicca, base)

    async def richiudi() -> None:
        """La scheda l'ha aperta l'app: se non si scrive si richiude, e la prossima chiamata riparte dall'elenco."""
        if schede and (chiude := schede_che_ci_sono.chiudi(elenco_visto._elenco(stato, clicca, base) or elenco)):
            await fai(clicca, {"nome": chiude})
    if dove != "browser" and not apri and not any(_campo(elenco, k) for r in righe for k in r) and (sua := campi_della_scheda.torna(stato)):   # davanti c'e' la cartella che ha aperto per leggere, e il programma sta dietro
        if not (su := await fai("pc_finestre", {"porta_davanti": sua})).startswith(_NON_ANDATO):
            prima = await fai("pc_elementi", {})
            elenco = elenco_visto._elenco(stato, clicca, base)
    if dove != "browser" and not apri and not any(_campo(elenco, k) for r in righe for k in r) and not any(v[0] in ("campo di testo", "area di testo", "menu a tendina") for v in elenco.values()) and not _apre_il_nuovo(elenco, [k for r in righe for k in r], pulsante):
        from . import al_posto_suo   # solo qui: si appoggia a tante altre
        if altra := al_posto_suo.scheda_da_aprire(stato):   # «Presenze di oggi» davanti, e i bambini stanno nella scheda «Bambini», chiusa (27/12/2026)
            vista = await fai(*altra)
            if not vista.startswith(_NON_ANDATO):
                prima, elenco = vista, elenco_visto._elenco(stato, clicca, base)
                if not all(_campo(elenco, k) for r in righe for k in r if k.lower() != "riga"):
                    return (f"NON REGISTRATO ANCORA NIENTE: quei campi non c'erano, e ho aperto io la scheda «{altra[1]['nome']}». Per cambiare chi c'e' gia' scegli la sua riga, poi cambia i suoi campi "
                            f"e premi il pulsante che salva; se e' uno nuovo, il pulsante che lo aggiunge.\n\n{vista[max(0, vista.rfind('Adesso')):][:7000]}")
    campi_della_scheda.adatta(elenco, da_fare, lambda k: _campo(elenco, k))
    if schede:
        schede_che_ci_sono.coi_campi(schede, elenco, da_fare, lambda k: _campo(elenco, k))
    di_troppo = schede_che_ci_sono.note(da_fare, stato.get("documenti_letti") or {}, estranei.intera(stato))
    gia_c_e = [] if schede else gia_in_elenco.c_e_gia(stato, elenco, da_fare)   # «uno ce l'avevamo già», e nell'elenco davanti c'e' la sua riga
    da_fare = [r for r in da_fare if not any(r is x for x, _p in gia_c_e)]
    if gia_c_e and not da_fare:
        return "NON REGISTRATO NIENTE." + gia_in_elenco.detto(gia_c_e, _detta, elenco, dove, stato=stato) + f"\n\n{prima[max(0, prima.rfind('Adesso')):][:6000]}"
    righe = [r for r in righe if not any(r is x for x, _p in gia_c_e)]
    scelte = elenco_visto.scelte(stato, clicca, base)
    nomi = list(dict.fromkeys(k for r in da_fare for k in r if k.lower() != "riga"))   # quelle gia' registrate no: la loro «Giocatori: 2 a 4» non e' divisa in due, e svuotava «Giocatori, minimo» alle altre (27/12/2026)
    mancano = [k for k in nomi if not _campo(elenco, k)]
    if mancano and not apri and (apre := _apre_il_nuovo(elenco, nomi, pulsante)):   # l'elenco dei giochi, e la scheda vuota si apre con «Nuovo gioco...»: girava a vuoto per venti giri
        prima = await fai(clicca, {"nome": apre})
        if prima.startswith(_NON_ANDATO):
            return prima
        elenco, apri = elenco_visto._elenco(stato, clicca, base), apre
        if not pulsante:
            from . import ha_risposto   # solo qui: serve soltanto adesso
            soli = list(dict.fromkeys(v[1] for v in elenco.values() if v[0] == "pulsante" and v[1] and ha_risposto.finale(v[1])))
            pulsante = pc_pagina.nome_pulito(soli[0]) if len(soli) == 1 else ""
            firme = {id(r): firma(r) for r in righe}
        campi_della_scheda.adatta(elenco, da_fare, lambda k: _campo(elenco, k))
        nomi = list(dict.fromkeys(k for r in da_fare for k in r if k.lower() != "riga"))
        scelte = elenco_visto.scelte(stato, clicca, base)
        mancano = [k for k in nomi if not _campo(elenco, k)]
    if not pulsante:
        await richiudi()
        return ("Errore: non ho registrato niente: manca «pulsante», quello che registra. Scegli fra quelli che vedi qui e rifai la stessa chiamata, con «pulsante»."
                f"\n\n{prima[max(0, prima.rfind('Adesso')):][:7000]}")
    if mancano or not pc_pagina.con_nome([{"n": v[1]} for v in elenco.values() if v[0] in ("pulsante", "link", "voce di menu")], pulsante):
        campi = [v[1] for v in elenco.values() if v[0] in ("campo di testo", "area di testo", "menu a tendina", "casella", "scelta") and v[1]]
        bottoni = [v[1] for v in elenco.values() if v[0] == "pulsante" and v[1]]
        gia_in_elenco.non_detto(stato, gia_c_e)
        await richiudi()
        if mancano and dove != "browser" and (pronta_ := gia_in_elenco.si_cambia_cosi(elenco, da_fare, pulsante)):
            return "NON REGISTRATO NIENTE: davanti non c'e' una scheda nuova." + pronta_
        return ("Errore: non ho registrato niente. " + (f"Nel modulo davanti non c'e' {', '.join(f'«{m[:40]}»' for m in mancano[:5])}. " if mancano else f"Non c'e' il pulsante «{pulsante[:40]}». ")
                + (f"I campi sono: {', '.join(f'«{c[:40]}»' for c in campi[:25])}. " if campi else "Qui non ci sono campi: apri prima il modulo, o metti in «apri» il pulsante che lo apre. ") + (f"I pulsanti: {', '.join(f'«{b[:40]}»' for b in bottoni[:15])}." if bottoni else ""))
    campi_della_scheda.solo_per(elenco, da_fare, stato.get("documenti_letti") or {}, estranei.intera(stato))
    messe = ([] if schede else numeri_del_documento.riempi(elenco, da_fare, stato.get("documenti_letti") or {}) + gia_in_elenco.con_la_casella(elenco, da_fare, stato.get("documenti_letti") or {})) + [x for r in da_fare for x in numeri_del_documento.correggi(r, stato.get("documenti_letti") or {}, estranei.intera(stato))]
    nomi = list(dict.fromkeys([*nomi, *(k for r in da_fare for k in r if k.lower() != "riga")]))
    messe += ([] if schede else gia_in_elenco.manca(da_fare) + gia_in_elenco.manca_nel_documento(da_fare, stato.get("documenti_letti") or {})) + [x for r in da_fare for x in durate.correggi(r, stato.get("documenti_letti") or {})]
    corrette = come_nel_foglio.correggi(stato, da_fare, lambda k: _campo(elenco, k), estranei.intera(stato))
    fuori: list[tuple[dict, str]] = []
    for r in da_fare:   # una voce che nella tendina non c'e' si scopre adesso, non alla quarta riga
        for k, v in list(r.items()):
            campo = _campo(elenco, k) if k.lower() != "riga" else None
            voci = [*(scelte.get(pc_pagina.piano(campo["n"])) or []), campo["v"]] if campo and campo["t"] == "menu a tendina" else []
            if len(voci) > 1 and v not in ("", None) and pc_pagina.piano(v) not in {pc_pagina.piano(x) for x in voci}:
                if not (vera := pc_pagina.voce_detta([x for x in voci if x], v, campo["n"])):
                    fuori.append((r, f"in «{campo['n'][:40]}» non c'e' «{str(v)[:60]}»: si sceglie tra {', '.join(f'«{x[:40]}»' for x in voci[:25] if x)}"))
                    break
                r[k] = vera
    if len(fuori) * 2 >= len(da_fare) or len(fuori) > 3:
        gia_in_elenco.non_detto(stato, gia_c_e)
        await richiudi()
        return f"Errore: non ho registrato niente. {fuori[0][1][0].upper()}{fuori[0][1][1:]}. Correggi quella riga e rifai la chiamata con tutte."
    if len(rifatte := [r for r in da_fare if firma(r) in gia]) == len(da_fare):   # «Silvia Conti» era gia' diventata «Conti Silvia»: e' la stessa riga
        await richiudi()
        return f"REGISTRATE 0 RIGHE: {'l’avevi' if len(righe) == 1 else f'tutte e {len(righe)} le avevi'} gia' registrat{'a' if len(righe) == 1 else 'e'} prima in questo lavoro, e non le ho rifatte: " + "; ".join(_detta(r) for r in righe)[:1500] + "."
    da_fare = [r for r in da_fare if not any(r is x for x in rifatte)]
    da_fare = [r for r in da_fare if not any(r is x for x, _p in fuori)]   # una riga sbagliata su sei: le altre cinque si registrano, e alla fine si dice quale manca (26/12/2026: era «venerdì il pomeriggio siamo chiusi»)
    if schede and da_fare[0] is not primo:   # aperta c'e' la scheda di Anna, che e' rimasta fuori: senza richiuderla i dati di Ugo finivano li' (31/12/2026, controllo del codice)
        await richiudi()
        primo = None
    stato.setdefault("ricontrollati", set()).add((str(base.get("mano") or ""), pc_pagina.piano(pulsante)))   # le altre righe dell'utente non sono «rimaste fuori»: arrivano dopo
    if dove == "browser" and len(da_fare) > 1:   # se quel pulsante manda qualcosa a qualcuno, l'utente vede tutte le righe e risponde una volta (ha_risposto.in_fila)
        stato["fila_da_mandare"] = {"mano": str(base["mano"]), "bottone": pc_pagina.corto(pulsante), "righe": [_nel_modulo(elenco, r) for r in da_fare], "si": None, "altro": {}}
    try:
        fatto = await _una_per_una(stato, a, dove, uno, dico, base, clicca, [r for r in righe if not any(r is x for x, _p in fuori)], da_fare, senza, nomi, pulsante, apri, elenco, prima, gia, firme, firma, bool(schede), primo, di_troppo)
        if corrette and fatto.startswith("REGISTRATE"):
            testa, _, coda = fatto.partition("\n\n")
            fatto = testa + come_nel_foglio.nota(corrette) + (f"\n\n{coda}" if coda else "")
        if messe or gia_c_e or di_troppo:
            testa, _, coda = fatto.partition("\n\n")
            fatto = testa + "".join(f"\n(Ho messo io {x}.)" for x in messe) + (f"\n({'; '.join(di_troppo[:6])}.)" if di_troppo else "") + gia_in_elenco.detto(gia_c_e, _detta, elenco_visto._elenco(stato, clicca, base), dove, stato=stato) + (f"\n\n{coda}" if coda else "")
        if not fuori or stato.get("schermo_fermato"):
            return fatto
        detta = "\n".join(f"- NON registrata: «{_detta(r)}», perche' {p[:900]}." for r, p in fuori)
        testa, _, coda = fatto.partition("\n\n")
        return (f"{testa}\n{detta}\n(Se nel documento e' una riga vera, correggila e richiama pc_ognuno solo con quella; se e' un avviso, come «siamo chiusi», non va registrata: lasciala fuori.)" + (f"\n\n{coda}" if coda else ""))
    finally:
        stato.pop("fila_da_mandare", None)


def _dice_che_c_e(r: str) -> str:
    """Il programma non l'ha presa perche' c'e' gia': le sue parole. "" = il motivo e' un altro, o l'avviso e' ancora davanti."""
    if "(C'e' un avviso davanti che copre il resto" in r[-9000:]:
        return ""
    m = re.search(r"(?:ha risposto|la pagina avvisa:) «([^»\n]{3,300})»", r)
    return m[1][:200] if m and ha_risposto.C_E_GIA.search(m[1]) else ""


def modulo_vuoto(stato: dict, nome: str, a: dict) -> str:
    """Dopo averle registrate tutte preme «Aggiungi» un'altra volta, col modulo tornato vuoto: nell'elenco finirebbe una riga senza niente. "" = si preme. Una volta sola."""
    fatto = stato.get("ognuno_dopo")
    if not fatto or nome not in ("pc_clicca_elemento", "pc_browser_clicca") or a.get("serie") or not isinstance(a, dict):
        return ""
    dove, pulsante, campi = fatto
    if dove != ("browser" if nome == "pc_browser_clicca" else "schermo") or pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))) != pulsante:
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    adesso = {k: (c["v"] if (c := _campo(elenco, k)) else None) for k in campi}
    if adesso != campi or not any(v == "" for v in campi.values()):
        return ""
    stato.pop("ognuno_dopo", None)
    return "NON PREMUTO: le righe sono gia' registrate, e adesso il modulo e' vuoto: premendo aggiungeresti una riga senza niente. Se il lavoro e' finito rispondi all'utente; se ne manca una, richiama pc_ognuno con quella."


def _nel_modulo(elenco: dict, r: dict) -> dict[str, str]:
    """La riga com'e' scritta nel modulo quando si preme: {nome vero del campo: valore}, «✓» per una spunta."""
    return {g["nome"]: g["testo"] if g["fai"] == "scrivi" else "✓" for g in _gesti(elenco, {k: v for k, v in r.items() if k.lower() != "riga"}) if g["fai"] != "togli" and g.get("testo") != ""}


async def _una_per_una(stato, a, dove, uno, dico, base, clicca, righe, da_fare, senza, nomi, pulsante, apri, elenco, prima, gia, firme, firma, ci_sono=False, davanti=None, dette=None) -> str:
    """ci_sono: sono righe che c'erano gia', e si cambia solo quello che c'e' nel record. davanti: il record di cui la scheda e' gia' aperta. dette: che cosa dire in fondo."""
    from . import gia_concluso   # solo qui: si appoggia a tanti altri
    fatte, dubbi, ultimo, gia_li, di_prima = [], [], prima, [], []
    modulo = elenco
    for n, r in enumerate(da_fare):
        if n and not any(_campo(elenco, k) for k in nomi):   # salvata una riga la scheda si chiude, e davanti torna l'elenco: si riapre con «Nuovo gioco...» (27/12/2026, con un'AI vera: uno su cinque, e poi fermo su «Titolo», che era una colonna)
            apri, elenco = apri or _apre_il_nuovo(elenco, nomi, pulsante), modulo
        tutte = {k: v for k, v in r.items() if k.lower() != "riga"} if ci_sono else {**{k: False if (c := _campo(elenco, k)) and c["t"] in ("casella", "scelta") else "" for k in nomi}, **{k: v for k, v in r.items() if k.lower() != "riga"}}
        riga = next((str(v) for k, v in r.items() if k.lower() == "riga"), "")
        aperta = ci_sono and r is davanti
        if ci_sono and schede_che_ci_sono.ha_note(r):   # la nota che c'e' gia' si legge nella sua scheda, prima di scriverci
            for nome in () if aperta else (riga, apri):
                ultimo = await uno(stato, clicca, {**base, "nome": nome})
                if ultimo.startswith(_NON_ANDATO):
                    rimaste_fuori.segna(stato, dove, pulsante, da_fare[n:])
                    return f"{f'REGISTRATE {len(fatte)} RIGHE SU {len(da_fare)}, POI FERMO' if fatte else 'NON REGISTRATO NIENTE: FERMO ALLA PRIMA RIGA'} («{_detta(r)}»: la sua scheda non si apre).\nCom'e' andata: {ultimo}"
            aperta, vista = True, elenco_visto._elenco(stato, clicca, base) or elenco
            messe = schede_che_ci_sono.tieni(r, lambda k, v=vista: _campo(v, k), estranei.intera(stato))
            if dette is not None:
                dette += messe
            tutte = {k: v for k, v in r.items() if k.lower() != "riga"}
        passi = [*([{"fai": "clicca", "nome": riga}] if riga and not aperta else []), *([{"fai": "clicca", "nome": apri}] if apri and (n or riga) and not aperta else []), *_gesti(elenco, tutte), {"fai": "clicca", "nome": pulsante}]
        ultimo = await passi_pc.esegui(stato, {"dove": dove, **base, "passi": passi}, uno, dico)
        if stato.get("schermo_fermato"):
            return ultimo
        if gia_concluso.FERMO in ultimo:   # «Rigenera», o la stessa richiesta un'altra volta: questa riga era gia' partita, le altre si registrano (26/12/2026)
            di_prima.append(_detta(r))
            elenco = elenco_visto._elenco(stato, clicca, base) or elenco
            continue
        bene, risposta = _com_e_andata(stato, ultimo, pulsante)
        if not bene and not apri and len(gia_li) < 5 and (detto := _dice_che_c_e(ultimo)):   # quella c'era gia': le altre si registrano lo stesso, e alla fine lo si dice
            gia_li.append((_detta(r), detto))
            stato.pop("rifiutato", None)
            elenco = elenco_visto._elenco(stato, clicca, base) or elenco
            continue
        if not bene:
            rimaste_fuori.segna(stato, dove, pulsante, da_fare[n:])
            vista = elenco_visto._elenco(stato, clicca, base) if ci_sono else {}
            if any(_campo(vista, k) for k in nomi) and (chiude := schede_che_ci_sono.chiudi(vista)) and not (await uno(stato, clicca, {**base, "nome": chiude})).startswith(_NON_ANDATO):   # se resta aperta, la chiamata corretta scriverebbe li' dentro
                risposta += "\n(Quella scheda l'ho richiusa senza salvare.)"
            return ((f"REGISTRATE {len(fatte)} RIGHE SU {len(da_fare)}, POI FERMO" if fatte else "NON REGISTRATO NIENTE: FERMO ALLA PRIMA RIGA") + f" («{_detta(r)}»)."
                    + (f" Gia' fatte, non rifarle: {'; '.join(fatte)}." if fatte else "") + f" Restano {len(da_fare) - len(fatte) - len(di_prima)}. Correggi e richiama pc_ognuno con le stesse righe: quelle gia' registrate le salta da solo.\nCom'e' andata: {risposta}")
        gia.update((firme[id(r)], firma(r)))
        fatte.append(_detta(r))
        rimaste_fuori.registrata(stato, r)
        gia_in_elenco.registrata(stato, r)
        if not risposta:
            dubbi.append(_detta(r))
        elenco = elenco_visto._elenco(stato, clicca, base) or elenco
    stato["ognuno_dopo"] = (dove, pc_pagina.corto(pulsante), {k: (c["v"] if (c := _campo(elenco, k)) else None) for k in nomi})   # com'e' il modulo adesso che le ha prese tutte
    if di_prima and not fatte and not gia_li:
        return f"REGISTRATE 0 RIGHE: tutte e {len(di_prima)} le avevi gia' registrate in una risposta di prima, e non le ho rifatte: " + "; ".join(di_prima)[:1500] + "."
    if di_prima:
        stato.pop("gia_concluso", None)   # ne ha registrate anche di nuove: in fondo alla risposta non si dice «era gia' fatto»
    saltate = len(righe) - len(da_fare) + len(di_prima)
    no = "".join(f"\n- NON registrata: «{d}», perche' il programma ha risposto «{detto}»." for d, detto in gia_li)
    if no:
        no += "\n(Se nell'elenco quella riga c'e' uguale, era gia' registrata e va bene cosi'; se li' c'e' un'altra cosa, dillo all'utente. Non ripremere.)"
        if not fatte:
            return f"NON REGISTRATO NIENTE.{no}\n\n{ultimo[max(0, ultimo.rfind('Adesso')):][:6000]}"
    return (f"REGISTRATE {len(fatte)} RIGHE SU {len(da_fare) - len(di_prima)}" + (f" (altre {saltate} le avevi gia' registrate prima, e non le ho rifatte)" if saltate else "") + (f" (non registrate, perche' senza il dato: {'; '.join(_detta(r) for r in senza)[:300]})" if senza else "") + ":\n" + "\n".join(f"{i}. ✓ {f}" for i, f in enumerate(fatte, 1))
            + no + ("\n(Il programma non ha detto niente dopo averle registrate: prima di dire «fatto» guarda qui sotto, o nell'elenco, che ci siano.)" if dubbi else "") + f"\n\n{ultimo[max(0, ultimo.rfind('Adesso')):][:6000]}")


# ---- lo strumento

async def esegui(stato: dict, argomenti: dict, uno, etichetta=None) -> str:
    """uno(stato, strumento, argomenti) = ai_router._esegui_schermo: ogni gesto passa di li', coi suoi permessi e i suoi controlli."""
    a = {_ALTRE_VOCI.get(k, k): v for k, v in argomenti.items() if v not in (None, "", [])}
    dico = etichetta or (lambda n, x: None)
    dove, fai = passi_pc._dove(a), str(a.get("fai") or "").lower()
    if a.get("righe") or fai.startswith(("comp", "regis", "inser", "scriv", "fill", "add", "agg")):
        return await _compila(stato, a, dove, uno, dico)
    return await (_leggi_sito if dove == "browser" else _leggi_programma)(stato, a, uno, dico)


# ---- quando serve, e non ci ha pensato

_TUTTI = re.compile(r"(?i)\btutt[ei]\b|\bciascun\w*|\bognun\w*|\bogni\b|\bconfront\w*|\bparagon\w*|\bqual[ei]? (?:\w+ ){0,6}?(?:cost\w+|conviene|è il|e' il|ha|hanno|è la|e' la)\b|\b(?:il|la|quello|quella) (?:più|piu'|meno|migliore)\b|\bcost\w+ (?:di )?meno\b|\bpi[uù] (?:econom|convenient|vicin|alt|bass|grand|piccol|car)\w*|"
                   r"\bmeno car\w*|\bcompare\b|\beach\b|\bevery\b|\ball (?:the|of)\b|\bcheapest\b|\bbest\b|\blowest\b|\bhighest\b|\bwhich (?:one|of)\b|\balle\b|\bjede[rsnm]?\b|\bvergleich\w*|\bg[uü]nstigste\w*|\btous\b|\btoutes\b|\bchaque\b|\bcompar\w+|\bmoins ch\w+|\btod[oa]s\b|\bcada\b|\bm[aá]s barat\w*|\bmais barat\w*")


def segna(stato: dict, chi: tuple, elenco: dict, testo: str = "") -> None:
    """L'elenco di voci che si somigliano visto in una pagina: serve anche quando nella mano c'e' gia' un'altra pagina."""
    voci = dell_elenco(testo) or [{"i": n, "t": v[0], "n": v[1], "g": ""} for n, v in elenco.items()]
    schede = gruppo(voci)
    nomi = list(dict.fromkeys(etichetta(v) for v in schede))
    if len(nomi) >= 3:
        stato.setdefault("voci_viste", {}).update(dict.fromkeys(nomi[:MASSIMO]))
        stato["elenco_di_voci"] = {
            "mano": int(chi[2]) if str(chi[2]).isdigit() else 1, "pagina": (stato.get("dove_pc") or {}).get(chi) or "", "nomi": nomi[:MASSIMO], "avanti": next((v["n"] for v in voci if _AVANTI.match(v["n"])), ""),
            "numeri": {v["i"]: etichetta(v) for v in schede}, "uguali": schede[0]["n"] if len({v["n"] for v in schede}) == 1 else "", "mostrano": {_chiave(v["n"]) for v in schede} <= _MOSTRA, "si_legge": testo[testo.find("Nella pagina si legge"):][:700] if "Nella pagina si legge" in testo else "",
            "col_prezzo": all(re.search(rf"(?m)^[ \t]*{v['i']}\. link: [^\n]*\(costa ", testo) for v in schede)}


def _prima_parola(nome: str) -> str:
    """Che tipo di cosa e': «liceo» per «Liceo artistico La Fornace»."""
    return next(iter(re.findall(r"[^\W\d_]{4,}", liscio(nome))), "")


def _nominata(nome: str, detto: str) -> bool:
    """Nella risposta c'e' questa voce? Nell'elenco il nome puo' avere in coda il paese («Liceo artistico La Fornace San Martino»): bastano le sue prime parole."""
    corto = _senza_chiave(nome)
    if corto in detto:
        return True
    parole = corto.split()
    return len(parole) >= 4 and " ".join(parole[:max(2, len(parole) - 2)]) in detto


def _senza_chiave(nome: str) -> str:
    """«Rifugio Corno Storto» -> «corno storto»: nella risposta «Rifugio» spesso non c'e'."""
    chiave, piatto = _chiave(nome), " ".join(liscio(nome).split())
    corto = piatto.removeprefix(chiave).strip(" -:·") if chiave else piatto
    return corto if len(corto) >= 3 else piatto


def scritto(stato: dict, solo=None) -> str:
    """L'ultima cosa scritta coi suoi strumenti (un file, una tabella, un campo lungo): quello che vedra' l'utente sta li', piu' che nella risposta."""
    for m in reversed((stato.get("messages") or [])[-80:]):
        for c in reversed((m.get("tool_calls") if isinstance(m, dict) else None) or []):
            f = c.get("function") or {}
            if f.get("name") not in ("pc_file_cambia", "pc_foglio", "crea_file", "pc_scrivi_testo", "crea_presentazione", "scrivi_file"):
                continue
            try:
                a = json.loads(str(f.get("arguments") or "{}"))
            except (ValueError, RecursionError):
                continue
            testo = "\n".join(_testi(a)) if isinstance(a, dict) else ""
            if len(testo) >= 40 and (solo is None or solo(f["name"], a)):
                return testo[:60_000] + ("\n" + stato["righe_dell_app"] if f["name"] == "crea_file" and stato.get("righe_dell_app") else "")   # le righe che mancavano le ha messe l'app (una_riga_ognuno.py)
    return ""


def _testi(x, dentro: int = 0) -> list[str]:
    if dentro > 6:
        return []
    if isinstance(x, dict):
        return [t for k, v in x.items() if k not in ("spiegazione", "azione", "pc", "cartella", "file") for t in _testi(v, dentro + 1)]
    if isinstance(x, list):
        return [" | ".join(str(c) for c in x)] if x and not any(isinstance(c, (list, dict)) for c in x) else [t for v in x[:2000] for t in _testi(v, dentro + 1)]
    return [str(x)] if isinstance(x, (str, int, float)) and str(x).strip() else []


def non_aperte(stato: dict, chiesto: str, risposta: str) -> str:
    """«Quale parcheggio costa meno?», e delle quattro pagine non ne ha aperta nessuna: la chiamata che le legge tutte. "" = le ha viste, o non serve."""
    visto = stato.get("elenco_di_voci") or {}
    if not visto or stato.get("concluso") or stato.get("ognuno_letti") or not _TUTTI.search(str(chiesto or "")[:3000]):
        return ""
    nomi, premuti = visto["nomi"], stato.get("premuti") or ()
    aperte, avanti = [n for n in nomi if pc_pagina.corto(n) in premuti or n in (stato.get("pagine_voci") or {})], visto["avanti"] if pc_pagina.corto(visto["avanti"]) not in premuti else ""
    detto = " ".join(liscio(f"{risposta}\n{scritto(stato)}").split())
    if not avanti and len(aperte) >= len(nomi) * 0.6 or not any(_nominata(n, detto) for n in nomi):
        return ""
    qui = (stato.get("dove_pc") or {}).get(("browser", str(stato.get("pc_id") or ""), str(visto["mano"]))) or ""
    torna = f"Torna prima all'elenco (pc_browser_apri con «url» = «{visto['pagina']}»), poi l" if visto["pagina"] and qui != visto["pagina"] else "L"
    chiave = next(iter({_chiave(n) for n in nomi}), "") if len({_chiave(n) for n in nomi}) == 1 else ""
    parola = next((p for p in re.findall(r"[^\W\d_]+", nomi[0]) if liscio(p) == chiave), "") if chiave else ""
    return (f"Per rispondere bisogna guardarle tutte, e di {', '.join(f'«{n[:50]}»' for n in nomi[:8])}{'…' if len(nomi) > 8 else ''} ne hai aperte {len(aperte)} su {len(nomi)}" + (f", e l'elenco va avanti («{avanti}»)" if avanti else "")
            + f": in un elenco ci sono i prezzi «da…» e le frasi che servono a vendere, i dati veri stanno nella pagina di ognuna. {torna}eggile con una chiamata sola: {NOME} "
            + json.dumps({"dove": "browser", "mano": visto["mano"], "fai": "leggi", "voci": [visto["uguali"]] if visto.get("uguali") else [parola] if parola else nomi}, ensure_ascii=False) + ". Poi rifai il conto con tutto quello che ha detto l'utente, e rispondi.")


# ---- «i rifugi della Val Serena», e ci ha messo quelli della Val Bruna (25/12/2026)

_DI_DOVE = re.compile(r"\b(?:di|della|dello|del|dell['’]|dei|delle|degli|d['’]|in|nel|nella|nello|nell['’]|nei|nelle|a|ad|al|alla|all['’]|of|at|near|im|aus|von|vom|de|du|des|en|à|au|do|da|em|no|na)\s?"
                      r"(?P<nome>[A-ZÀ-Ý][\w'’]{1,30}(?:\s(?:(?:di|de|del|della|dei|d['’]|du|da|do|la|le|san|von)\s)?[A-ZÀ-Ý][\w'’]{1,30}){0,3})")
_NON_POSTI = frozenset("natale capodanno pasqua pasquetta ferragosto epifania carnevale excel word pdf desktop documenti download immagini jack internet google chrome windows easter christmas ostern weihnachten".split())
_LASCIATI_FUORI = re.compile(r"\b(?:fuori|esclus\w*|escludo|tolt[oaie]|non (?:e|sono|sta|stanno|fa|fanno)|altr[ae] (?:valle|zona|citta|parte)|invece|tranne|except|not in|excluded|nicht|ausser)\b")


def pagina(stato: dict, nome: str, argomenti: dict, esito) -> None:
    """La pagina di una voce dell'elenco («Rifugio Corno Storto»), aperta da sola: che cosa c'era scritto."""
    voci = stato.get("voci_viste") or {}
    if nome != "pc_browser_clicca" or not isinstance(esito, str) or "Nella pagina si legge" not in esito or not isinstance(argomenti, dict):
        return
    pulito = pc_pagina.nome_pulito(str(argomenti.get("nome") or ""))
    voluto, visto, righe = pc_pagina.corto(pulito), stato.get("elenco_di_voci") or {}, _righe_utili(esito[esito.index("Nella pagina si legge"):])[:120]
    di = d[1] if (d := _DI.search(str(argomenti.get("nome") or ""))) else visto.get("numeri", {}).get(elenco_visto._intero(argomenti.get("numero")), "") if visto.get("uguali") and voluto in ("", pc_pagina.corto(visto["uguali"])) else ""
    if quale := next((v for v in voci if di and v == di or voluto and pc_pagina.corto(v) == voluto), ""):
        stato.setdefault("pagine_voci", {})[quale] = righe
    # Cinque schede aperte una alla volta, «un cane per riga», e nel foglio il nome del cane non c'era: la pagina che si chiama come il link premuto e' la scheda di quella voce (26/12/2026)
    if (quale or len(voluto) >= 3 and any(pc_pagina.corto(r) == voluto for r in righe[:6])) and len(righe) >= 3:
        col_suo_nome.segna(stato, [(quale or pulito.strip()[:120], "", righe)])


def di_un_altro_posto(stato: dict, chiesto, risposta: str) -> str:
    """«I rifugi della Val Serena», e in quello che ha scritto ce n'e' uno che nella sua pagina dice «Val Bruna». "" = vanno bene, o da qui non si sa."""
    pagine = stato.get("pagine_voci") or {}
    if len(pagine) < 2 or not isinstance(chiesto, str):
        return ""
    testi = {n: " ".join(liscio("\n".join(r)).split()) for n, r in pagine.items()}
    nomi = [n for n in dict.fromkeys(" ".join(liscio(m["nome"]).split()) for m in list(_DI_DOVE.finditer(chiesto[:3000]))[:20]) if len(n) >= 4 and n not in _NON_POSTI]
    come = {n: re.compile(rf"(?<!\w){re.escape(n)}(?!\w)") for n in nomi}
    nomi = [n for n in nomi if 1 <= sum(bool(come[n].search(t)) for t in testi.values()) < len(testi) and not any(come[n].search(liscio(v)) for v in pagine)]
    if not nomi:
        return ""
    fuori = [v for v, t in testi.items() if not any(come[n].search(t) for n in nomi)]
    righe = [r for r in (liscio(x) for x in (scritto(stato) or risposta).splitlines()) if not _LASCIATI_FUORI.search(r)]
    messi = [v for v in fuori if any(re.search(rf"(?<!\w){re.escape(_senza_chiave(v))}(?!\w)", r) for r in righe)]
    if not messi:
        return ""
    suo = next(m["nome"] for m in _DI_DOVE.finditer(chiesto) if " ".join(liscio(m["nome"]).split()) in nomi)
    prima = nomi[0].split()[0]
    perche = next((r for r in pagine[messi[0]] if re.search(rf"(?<!\w){re.escape(prima)}(?!\w)", liscio(r))), "") if " " in nomi[0] else ""
    return (f"L'utente vuole «{suo}», e {', '.join(f'«{v}»' for v in messi[:8])} non {'lo sono' if len(messi) > 1 else 'lo e' + chr(39)}: nella {'loro' if len(messi) > 1 else 'sua'} pagina «{suo}» non c'e' scritto"
            + (f" (c'e' «{perche[:80]}»)" if perche else "") + f". Togli{'li' if len(messi) > 1 else 'lo'} da quello che hai scritto, lascia solo quelli di «{suo}», e rispondi di nuovo. Se invece c'entra{'no' if len(messi) > 1 else ''} "
            "davvero, di' perche'.")
