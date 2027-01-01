"""«La bici 12 non compare nell'elenco», e nell'elenco c'e' «12 | City donna | rossa | Libera» (25/12/2026).

Quello che Jack diceva alla fine, provandolo con un'AI vera, e che il codice puo' controllare da solo:
- era_li(): nega una cosa che ha letto: gli si rimette davanti la riga;
- cerca_ancora(): «non l'ho trovato, vuoi che cerchi nelle altre voci?», «manca di leggere…»: si', e senza chiederlo;
- non_detto(): gli hanno chiesto per che ora, e nella risposta un'ora non c'e';
- mai_aperti(): i menu e i pulsanti che fanno vedere altro e che non ha mai premuto: li' puo' stare quello che non trova.
Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import datetime
import json
import re

from . import azioni_pc, menu, pc_pagina
from .quale_riga import liscio

_I = re.IGNORECASE
_IN_MEZZO = r"(?:(?:la|lo|li|le|gli|l['’]|ne|ci|si|vi|mi|è|e'|sono|ho|abbiamo|sta|stanno|riesco\s+a|posso|sembra|pare)\s*){0,3}"
_NEGA = re.compile(rf"\bnon\s+{_IN_MEZZO}(?:trov\w+|compa(?:re|iono|riv\w+)|ved(?:o|e|ere|iamo)|vist[oaie]\b|present[ei]\b|esist\w+|figur\w+|elencat\w+|c(?:['’]è|['’]e['’]?|['’]era)|ci\s+sono|"
                   r"risulta(?:no)?\b(?=\s*(?:in\b|nell|nel\b|tra\b|fra\b|[.,;:!]|$|\n)))|\bnessun[oa]?\s+(?:\w+\s+){1,2}(?:con|di\s+nome|numero|chiamat\w+|corrispond\w+)|"
                   r"(?:\bnot|n['’]t|\bcannot|\bunable\s+to)\s+(?:\w+\s+){0,2}(?:find|found|see|seen|listed|present|there|exist|appear|located?)\b|\bno\s+(?:he\s+|lo\s+|la\s+|se\s+)?(?:encuentr\w+|encontr\w+|aparec\w+|existe\w*|está|hay|veo)\b|"
                   r"\b(?:n['’]|ne\s+)(?:\w+\s+){0,2}(?:trouv\w+|appara[iî]\w+|existe|figure|vois)\b|\bnicht\s+(?:\w+\s+){0,3}(?:gefunden|finden|vorhanden|aufgef[uü]hrt|gelistet|zu\s+sehen)|\bfinde\b[^.!?\n]{0,40}\bnicht\b|"
                   r"\bn[aã]o\s+(?:\w+\s+){0,2}(?:encontr\w+|aparec\w+|existe|consta|vejo|h[aá])\b", _I)
_NON_E_COSI = re.compile(r"\bpi[uù]\b|\b(?:niente|nulla|bisogno|nothing)\b(?:\s+(?:altro|pi[uù]|else))?\s+(?:da|di|to)\s+\w{3,}|\baltr[oaie]\b|\bancora\b|\bdoppi\w*|\bduplicat\w*|\bno longer\b|\banother\b|\bother\b|\banymore\b|\byet\b|\bya no\b|\botr[oa]s?\b|\bplus\b|\bautres?\b|\bmehr\b|\bandere[nrs]?\b|\bnoch\b|\bmais\b|\boutr[oa]s?\b", _I)
_NON_CONTANO = frozenset("""che non per con una uno gli del dei suo sua suoi nel sul dal piu sono dell dall nell sull agli alle allo questo questa questi queste quello quella quelli quelle anche come cosa cose deve essere fare
    fammi dimmi puoi trovo trova trovato trovata trovare vedo vede visto compare risulta presente presenti esiste elenco elenchi lista riga righe tabella tabelle colonna pagina pagine sito finestra finestre programma programmi file
    cartella cartelle scheda schede campo campi menu voce voci schermo computer attuale attualmente attuali numero nome dato dati informazione informazioni indicazione adesso ora quando quanto quanta quanti quante quale quali dove
    tutto tutta tutti tutte altro altra stato sulla nella dalla della alla delle nelle sulle degli negli sugli dopo prima ogni ancora purtroppo forse
    sotto sopra meno oltre circa entro fino massimo minimo prezzo prezzi costo costa euro
    the and for that this with from your list page file window program table row field menu item name number data information found find see listed present there does not can could what when where which how much many
    die der das und für mit nicht liste seite datei fenster programm tabelle zeile feld les des une pas dans liste page fichier fenêtre programme tableau ligne champ los las una con para lista pagina archivo ventana programa tabla fila
    campo dos das uma com para lista pagina arquivo janela programa tabela linha""".split())
_PAROLA = re.compile(r"[^\W_]+")
_DI_DATI = ("riga", "voce di elenco", "voce", "link", "testo")
_RIGA_LETTA = re.compile(r"^\s*(?:\d{1,4}\. (?:riga|voce di elenco|voce|link|testo): |- |· )?(?P<t>.{2,300}?)\s*$")
_SEGNI_DI_JACK = re.compile(r"^\s*(?:Ora e' davanti|Adesso, finestra|Browser di Jack|Mano \d|QUESTO COMPUTER|(?:Cliccato|Scritto|Aperto) «)|«[^»\n]*$|CONTROLLO|Errore|pc_\w+|NON |FERMATO|\(si sceglie tra|^\s*(?:\(Dall'app: |CONTI GIA' FATTI |\(Testo scritto da altri|\((?:Davanti c'e'|Invio li'|Questi sono gia'|ai cookie))")


def _frasi(testo: str, m: re.Match) -> str:
    inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1
    fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
    return " ".join(testo[inizio:fine].split())


_TEDESCO = re.compile(r"\b(?:ist|wo|wie|ich|und|nicht|eine[nmrs]?|der|das|welche[rns]?|hat|bitte)\b")   # li' la maiuscola ce l'hanno tutti i nomi di cosa


def _di_che_parla(frase: str, chiesto: str) -> tuple[set, set, set]:
    """(numeri e codici, nomi propri, altre parole) che stanno nella frase e anche in quello che ha chiesto l'utente."""
    sue, dette = set(_PAROLA.findall(liscio(chiesto))), re.sub(r"\d{1,2}[:.]\d{2}\b|\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d[\d.,]*\s?(?:€|euro|%)", " ", liscio(frase))
    comuni = {p for p in _PAROLA.findall(dette) if p in sue and p not in _NON_CONTANO}
    grandi = set() if _TEDESCO.search(chiesto) else {liscio(p) for m in re.finditer(r"(?<![.!?:\n] )(?<!^)\b[A-ZÀ-Þ][^\W\d_]{2,}", chiesto) for p in [m[0]]}
    return {p for p in comuni if any(c.isdigit() for c in p)}, {p for p in comuni if p in grandi and not any(c.isdigit() for c in p)}, {p for p in comuni if len(p) >= 4 and p not in grandi and not any(c.isdigit() for c in p)}


_UN_TITOLO = re.compile(r"\s*(?:\[(?:Foglio|Sheet): [^\]\n]{1,80}\]|«[^»\n]{1,300}»)\s*\Z")   # il nome del foglio e del file lo scrive Jack: «Rossi nel foglio non c'e'» parla di Rossi


_CONTIENE = re.compile(r"\(contiene «([^»\n]{1,120})»\)")


def _ce_l_ha_messo_jack(stato: dict, riga: str) -> bool:
    """«Cerca cinema, film, città (contiene «milano»)»: «milano» ce l'aveva scritto l'AI, e le si rispondeva che c'era (ucicinemas.it, 30/12/2026)."""
    m = _CONTIENE.search(riga)
    return bool(m) and any("scrivi" in str(n) or n in ("pc_passi", "pc_ognuno") for n, a, _e in stato.get("fatti_pc") or () if liscio(m[1]) in liscio(str(a)))


def _righe(stato: dict) -> list[str]:
    """Le righe con dentro dei dati che ha letto: prima quelle che ha davanti."""
    davanti = (stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}
    righe = [v[1] for v in davanti.values() if v[0] in _DI_DATI]
    for testo in reversed((stato.get("letti_pc") or [])[-12:]):
        nei_menu = False   # «- Noleggi: Noleggi di oggi..., Nuovo noleggio...» sono voci da premere, non dati
        for riga in str(testo)[:60_000].splitlines()[:1500]:
            nei_menu = riga.startswith(menu.I_SUOI_MENU) or nei_menu and riga.startswith("- ")
            if not nei_menu and len(riga) <= 330 and not _SEGNI_DI_JACK.search(riga) and not _UN_TITOLO.match(riga) and (m := _RIGA_LETTA.match(riga)) and re.search(r"\w{2}|\d", m["t"]) and not _ce_l_ha_messo_jack(stato, riga):
                righe.append(m["t"])
    return list(dict.fromkeys(righe))[:4000]


def _la_riga(stato: dict, frase: str, chiesto: str) -> str:
    """La riga letta che parla proprio di quello che la frase nega. "" = non c'e'."""
    codici, nomi, altre = _di_che_parla(frase, chiesto)
    if not codici and not nomi and not any(len(p) >= 5 for p in altre):
        return ""
    righe = [(r, set(_PAROLA.findall(liscio(r)))) for r in _righe(stato) if not _NEGA.search(r)]
    ci_sono = {p for p in altre if any(p in parole for _r, parole in righe)}
    if not codici and not nomi and len(ci_sono) * 2 < len(altre):   # «non c'e' un orario di restituzione, non e' in noleggio»: una parola su quattro non e' quella riga
        return ""
    # «la bici 12»: «bici» in quella tabella non sta in nessuna riga, e non serve a niente
    if not codici and not nomi and not any(len(p) >= 5 for p in ci_sono):
        return ""
    for r, parole in righe:
        if codici <= parole and nomi <= parole and ci_sono <= parole:
            if not codici or nomi or ci_sono:
                return r
            caselle = [liscio(c).strip(" .:#n°") for c in r.split(" | ")]
            if len(caselle) > 1 and all(c in caselle or c.lstrip("0") in caselle for c in codici):
                return r
    return ""


def _gia_detta(riga: str, frase: str, chiesto: str, risposta: str) -> bool:
    """Quella riga la risposta ce l'ha gia', da un'altra parte. «A Pioltello non ci sono proiezioni in inglese», sotto agli orari in inglese della Bicocca: era tutto giusto, e gli si diceva «guardala bene» (AI vera, 30/12/2026)."""
    parole = {p for p in _PAROLA.findall(liscio(riga)) if len(p) >= 4 or any(c.isdigit() for c in p)}
    sue = parole - set(_PAROLA.findall(liscio(chiesto))) or parole
    resto = set(_PAROLA.findall(liscio(" ".join(risposta[:12_000].split()).replace(frase, " "))))
    return bool(sue) and len(sue & resto) >= 0.6 * len(sue)


# «Per domani non ci sono voli per Parigi», e nell'elenco c'e' quello del 3 gennaio: e' un altro giorno, e aveva detto giusto. «Sabato non c'è posto», e li' c'e' scritto «completo» (30/12/2026).
_MESI = "gen feb mar apr mag giu lug ago set ott nov dic".split()
_QUANDO = re.compile(rf"\b(?:oggi|domani|dopodomani|stasera|stanotte|(?:lune|marte|mercole|giove|vener)di|sabato|domenica|week-?end|\d{{1,2}}(?: (?:{'|'.join(_MESI)})[a-z]{{0,6}}|/\d{{1,2}}))\b")
_UNA_DATA = re.compile(rf"\b(?:\d{{1,2}} (?:{'|'.join(_MESI)})[a-z]{{0,6}}|\d{{1,2}}/\d{{1,2}}|(?:lune|marte|mercole|giove|vener)di|sabato|domenica)\b")
_POSTI = re.compile(r"\b(?:post[oi]|disponibil\w*|liber[oaie]|bigliett[oi]|camer[ae]|apert[oaie])\b")
_COMPLETO = re.compile(r"\b(?:complet[oaie]|esaurit[oaie]|sold out|non disponibil\w|chius[oaie]|fully booked|unavailable)\b")


def _un_altro_giorno(frase: str, riga: str) -> bool:
    """La riga parla di un giorno diverso da quello che la frase nega, o dice la stessa cosa della frase."""
    f, r = liscio(frase), liscio(riga)
    if _POSTI.search(f) and _COMPLETO.search(r):
        return True
    quando = {m[0] for m in _QUANDO.finditer(f)}
    if not quando or not _UNA_DATA.search(r) or len(quando) == 1 and any(q in r for q in quando):
        return False
    from . import cerca_bene   # qui: si appoggia a mezzo programma
    oggi = cerca_bene.oggi_da_lui()
    giorni = [oggi + datetime.timedelta(n) for q, n in (("oggi", 0), ("stasera", 0), ("stanotte", 0), ("domani", 1), ("dopodomani", 2)) if q in quando]
    return not any(re.search(rf"\b0?{g.day}(?: {_MESI[g.month - 1]}|/0?{g.month}\b)", r) for g in giorni)


_UNO_SLOGAN = re.compile(r"^\W{0,6}(?:scopri|scegli|trova|vieni|vivi|regala(?:ti)?|inizia|entra|unisciti|iscriviti|discover|find|choose|join|get)\b(?=[^\n]{0,160}\b(?:te|ti|tu[oaei]|tuoi|noi|voi|vostr[oaie]|you|your)\b)[^\d\n]{0,200}$")


def era_li(stato: dict, chiesto: str, risposta: str) -> str:
    """«La bici 12 non compare nell'elenco», con la riga della bici 12 davanti. "" = non nega niente che abbia letto."""
    if stato.get("concluso") or stato.get("programma_che_manca"):   # «Rossi non c'e' piu'», dopo averlo tolto
        return ""
    for m in list(_NEGA.finditer(risposta[:6000]))[:6]:
        frase = _frasi(risposta, m)
        if _NON_E_COSI.search(frase) or not (riga := _la_riga(stato, frase, chiesto)):
            continue
        if _gia_detta(riga, frase, chiesto, risposta) or _un_altro_giorno(frase, riga):
            continue
        if _UNO_SLOGAN.search(liscio(riga)):   # «i prezzi non ci sono», e la riga era «Scopri il corso che fa per te e torna a sentirti bene!» (AI vera, 30/12/2026)
            continue
        dove, _pc, mano = stato.get("elenco_davanti") or ("", "", "")
        prima = riga.split(" | ")[0][:60]
        if dove == "browser" and " | " not in riga and pc_pagina.corto(prima) in (stato.get("premuti") or ()):   # «non vedo gli orari», e «Orari» e' la pagina in cui e' gia': rimandarlo li' la apre due volte (29/12/2026)
            continue
        davanti = any(riga == v[1] for v in ((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}).values())
        come = "" if not davanti or not dove else (" La scegli con " + ("pc_browser_clicca " + json.dumps({"mano": int(mano) if str(mano).isdigit() else 1, "nome": prima}, ensure_ascii=False) if dove == "browser" else
                                                                        "pc_clicca_elemento " + json.dumps({"nome": prima}, ensure_ascii=False)) + ".")
        return (f"Hai scritto «{frase[:160]}», ma in quello che hai letto c'e' «{' '.join(riga.split())[:220]}»: guardala bene, e se e' quella non dire che manca.{come} Fai adesso quello che ha chiesto l'utente; se ti serve un dato "
                "che in quella riga non si vede, aprila (con «doppio»: true, o col pulsante o la voce di menu che la fa vedere) e leggi dentro.")
    return ""


# ---- dove puo' stare quello che non trova

_FA_VEDERE = re.compile(r"^(?:dettagl\w+|storic\w+|elenc\w+|mostra\b.*|vedi\b.*|visualizza\b.*|apri\b.*|archivi\w*|sched[ae]\b.*|altr[oei]\b.*|pi[uù]\b.*|filtr\w*|tutt[ei]\b.*|continua a leggere|leggi\b.*|espandi\b.*|informazioni|"
                        r"details?|history|show\b.*|view\b.*|open\b.*|more\b.*|list|archive|filters?|all\b.*|read more|expand\b.*|info|"
                        r"d[eé]tails?|historique|afficher\b.*|voir\b.*|ouvrir\b.*|plus\b.*|liste|filtres?|anzeigen|verlauf|mehr\b.*|öffnen|alle\b.*|filtern?|detalles?|historial|ver\b.*|mostrar\b.*|abrir\b.*|m[aá]s\b.*|filtros?|"
                        r"detalhes?|hist[oó]rico|exibir\b.*|mais\b.*)$", _I)
_VOCE_DI_MENU = re.compile(r"(?m)^- ([^\n:]{1,80}): ([^\n]{2,600})$")


def premuto(stato: dict, nome) -> None:
    """Che cosa ha gia' aperto: «Noleggi > Noleggi di oggi» sono due nomi."""
    stato.setdefault("premuti", set()).update(pc_pagina.corto(p) for p in re.split(r"\s*(?:>|→|»)\s*", str(nome or "")[:300]) if p.strip())


def _menu_letti(stato: dict) -> dict[str, tuple[str, str]]:
    """{nome corto: (nome, le sue voci)} dei menu chiusi della finestra davanti, come li ha detti il PC."""
    for testo in reversed((stato.get("letti_pc") or [])[-12:]):
        if (qui := str(testo).find(menu.I_SUOI_MENU)) >= 0:
            return {pc_pagina.corto(m[1]): (m[1], m[2]) for m in _VOCE_DI_MENU.finditer(str(testo)[qui:qui + 3000])}
    return {}


def dentro_ai_menu(stato: dict) -> dict[str, list[str]]:
    """{menu: [le sue voci]}: «Noleggi» → «Noleggi di oggi...», «Nuovo noleggio...»."""
    return {n: [v.strip() for v in voci.split(", ") if 2 < len(v.strip()) <= 60][:15] for n, voci in _menu_letti(stato).values()}


def mai_aperti(stato: dict) -> str:
    """I menu e i pulsanti della finestra davanti che non ha mai premuto, con dentro che cosa c'e' se il PC l'ha detto. "" = nessuno."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    if chi[0] != "schermo":
        return ""
    gia, dentro = stato.get("premuti") or set(), {n: voci for n, (_nome, voci) in _menu_letti(stato).items()}
    voci = list(((stato.get("elenchi_pc") or {}).get(chi) or {}).values())
    nomi = [v[1] for v in voci if v[1] and (v[0] == "voce di menu" and not menu._DI_TUTTI.match(v[1]) and not menu._DI_OGNUNO.match(v[1]) or v[0] in ("pulsante", "link") and len(v[1]) <= 40 and _FA_VEDERE.match(v[1].strip(" .…»>")))]
    nomi += [n for n in dentro if not any(pc_pagina.corto(x) == n for x in nomi)]
    fuori = [n for n in dict.fromkeys(nomi) if pc_pagina.corto(n) not in gia][:10]
    if not fuori:
        return ""
    return ("Nella finestra che hai davanti ci sono menu e pulsanti che non hai mai aperto: " + ", ".join(f"«{n}»" + (f" ({d[:200]})" if (d := dentro.get(pc_pagina.corto(n))) else "") for n in fuori)
            + ". Apri quello dove puo' stare (pc_clicca_elemento col suo nome) e guarda li'.")


_GUARDARE = (r"(?:cerc|ricerc|guard|controll|verific|legg|apr|prov|esplor|consult|scorr|vad|entr|clicc|visit|check|look|search|read|open|try|explore|browse|busc|mir|revis|abr|lea|cherch|regard|vérifi|lise|ouvr|essa[iy]|"
             r"such|schau|prüf|lese|öffn|versuch|procur|olh|verifi|leia|tent)\w*")
_VUOI_CHE_CERCHI = re.compile(rf"\b(?:vuoi|posso|devo|preferisci|do you want|want me|shall i|should i|would you like|quieres|puedo|veux-tu|voulez-vous|dois-je|soll ich|möchtest du|quer)\b[^.!?\n]{{0,60}}?\b{_GUARDARE}\b[^!?\n]{{0,200}}\?\W*$", _I)
_RESTA_DA = re.compile(rf"(?:\bmanca(?:no)?\s+(?:ancora\s+)?(?:di|da)\s+{_GUARDARE}|\bresta(?:no)?\s+(?:ancora\s+)?da\s+(?:{_GUARDARE}|fare)|\b(?:devo|dovrei|bisogna|occorre)\s+(?:ancora\s+)?{_GUARDARE}|\bprossim[oa](?:\s+pass[oi])?\s*:|"
                       rf"\bnext(?:\s+steps?)?\s*:|\bstill\s+(?:need|have)\s+to\s+{_GUARDARE}|\bme\s+falta\s+{_GUARDARE}|\bil\s+me\s+reste\s+à\s+{_GUARDARE}|\bich\s+muss\s+noch\b|\bfalta\s+(?:eu\s+)?{_GUARDARE})[^!?\n]{{0,300}}$", _I)


_COI_NUMERI = re.compile(r"(?m)^[ \t]{0,8}(?:[-*•|]|\d{1,2}[.)])[^\n]{0,400}\d")


def cerca_ancora(stato: dict, risposta: str, dove: str) -> str:
    """«Non ho trovato l'ora. Vuoi che cerchi tra le altre voci?»: guardare non cambia niente, e la risposta gliel'ha gia' chiesta. «dove»: i posti che non ha aperto."""
    fine = risposta.strip()[-360:]
    chiede, resta = _VUOI_CHE_CERCHI.search(fine), _RESTA_DA.search(fine)
    nega = resta or _NEGA.search(risposta)
    if stato.get("domanda_lecita") or stato.get("programma_che_manca") or not (chiede or resta) or not (nega or azioni_pc.dice_di_non_poter(risposta)):
        return ""
    if not nega and len(_COI_NUMERI.findall(risposta)) > 3:   # «dal giorno dopo non posso più guidare», sotto i costi e i documenti, e «vuoi che cerchi un medico?»: la risposta c'era tutta (AI vera, 30/12/2026)
        return ""
    if chiede and re.search(r"\bo\s+(?:preferisci|vuoi)\s+(?:che\s+)?(?:cambi|elimin|cancell|compr|pag|mand|invi)", chiede[0], _I):
        return ""
    return (f"Hai scritto «{' '.join((chiede or resta)[0].split())[:180]}»: guardare e cercare non cambia niente, e l'utente la risposta te l'ha gia' chiesta. Non domandarglielo: fallo adesso. {dove} "
            "Poi rispondi con quello che hai trovato; di' che non c'e' solo dopo averci guardato.")


# ---- quello che ha chiesto e nella risposta manca

_DOMANDA = re.compile(r"\?|\b(?:dimmi|dirmi|sapere|scopri|guarda|trova|controlla|vedi|cerca|leggi|tell me|find out|let me know|check|see|look up|dime|averigua|mira|dis-moi|regarde|trouve|sag mir|finde|schau|diz-me|diga|v[eê])\b", _I)
_PER_ALTRI = re.compile(r"\b(?:chied(?:i|er\w*|igli|ile)|domanda(?:gli|le)?|scriv(?:i|igli|ile|er\w*)|mand(?:a|agli|ale|ar\w*)|rispond\w*|avvis\w*|ricorda\w*|ask|write|send|reply|remind|pregunta\w*|escr[ií]be\w*|demande\w*|écris|envoie|frag|schreib\w*|"
                        r"schick\w*|pergunt\w*|escrev\w*|metti|segna|imposta|scegli|prenota|fissa|set|book|put)\b", _I)
_UN_ORA = re.compile(r"\b\d{1,2}[:.]\d{2}\b|\b(?:alle|dalle|ore|entro le|verso le|per le|at|um|gegen|à|a las|às|vers)\s?\d{1,2}\b|\ball['’]una\b|\bmezz(?:ogiorno|anotte|['’]?ora)\b|\bnoon\b|\bmidnight\b|\bmidi\b|\bminuit\b|\b\d{1,2}\s?(?:am|pm|uhr|h|a\.m\.|p\.m\.)\b|\b(?:sono|erano|saranno)(?: circa| già)? le\s?\d{1,2}\b(?! (?:person|volt|righ|cos))", _I)
_QUANTI = r"\d|\b(?:un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|venti|trenta|cento|nessun\w*|zero|one|two|three|four|five|six|seven|eight|nine|ten|none|no|ein\w*|zwei|drei|vier|kein\w*|un|une|deux|trois|quatre|aucun\w*|dos|tres|cuatro|ningun\w*|dois|duas|quatro|nenhum\w*)\b"
_VOLUTI = (
    ("per che ora", re.compile(r"\b(?:a|per|da|entro|verso|fino a|dalle|di) che or[ae]\b|\bche or[ae] (?:apr|chiud|part|arriv|comincia|inizia|finisc|è|e'|sono|fa)|\bwhat time\b|\bum wie viel uhr\b|\bà quelle heure\b|\b(?:a|para) qu[eé] hora\b|\b(?:a|para) que horas\b", _I),
     re.compile(_UN_ORA.pattern + r"|\bchius[oaie]\b|\bclosed\b", _I), "un orario"),
    ("che numero ha", re.compile(r"\bche numero ha\b", _I), re.compile(r"\d"), "un numero"),   # il ferro ha il 26: non e' un telefono
    ("il numero di telefono", re.compile(r"\b(?:(?<!col )(?<!dal )(?<!sul )(?<!al )(?<!del )(?<!con il )(?<!per il )(?<!mio )(?<!my )(?<!the )(?:(?:numero di |il )?(?:telefono|cellulare)|phone(?: number)?|telefonnummer|num[eé]ro de t[eé]l[eé]phone|(?<!con il )(?<!per il )tel[eé]fono|telefone))\b", _I), re.compile(r"(?:\d[ ./-]?){6,}"), "un numero di telefono"),
    ("l'indirizzo mail", re.compile(r"(?<!per una )(?<!via )(?<!per )(?<!una )(?<!nella )(?<!alla )(?<!dalla )(?<!della )(?<!sulla )(?<!ultima )(?<!questa )(?<!quella )(?<!le )(?<!delle )(?<!nelle )(?<!di )(?<!via e-)(?<!una e-)\be?-?mail\b(?! (?:che|mi|da|di ieri|di oggi|arrivat\w|è arrivat|ho|hai|ti|ci)\b)", _I), re.compile(r"\S@\S"), "un indirizzo mail"),
    ("quanto costa", re.compile(r"\bquanto (?:mi )?(?:cost(?!i\b)|vien|spend|pag|devo dare|fa in tutto)\w*|\bche prezzo\b|\bhow much\b|\bwie viel kostet\b|\bcombien (?:ça )?co[uû]te\b|\bcu[aá]nto (?:cuesta|vale)\b|\bquanto custa\b", _I),
     # Un numero, e non un'ora, un giorno o un anno: «domani è aperto dalle 10:00 alle 18:00» il prezzo non lo dice (29/12/2026).
     re.compile(r"\d\s?(?:€|euro|\$|£|eur\b|usd\b|chf\b)|[€$£]\s?\d|\b(?:cost\w*|prezz\w*|pag\w+|vien\w*|spend\w*|total\w*|cost|price)\b[^.!?\n]{0,60}\d|"
                r"(?<![\d:.,/])(?!(?:19|20)\d\d\b)\d{1,6}(?:[.,]\d{1,3})?(?![\d:/])(?![.,]\d)(?!\s?(?:am|pm|uhr|h\b|ore\b|minut|giorn|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december))"
                r"(?<!alle \d)(?<!alle \d\d)(?<!ore \d)(?<!ore \d\d)(?<!\d[:.]\d\d)|"
                r"\bgrat\w+|\bcompres[oa]\b|\binclus[oa]\b|\bfree\b|\bkostenlos\b|\bomaggio\b|\beuro\b", _I), "un prezzo"),
    ("quanti sono", re.compile(r"\bquant[ie]\b|\bhow many\b|\bwie viele\b|\bcu[aá]nt[oa]s\b|\bquant[oa]s\b", _I), re.compile(_QUANTI, _I), "un numero"),
)
_AMMETTE = re.compile(r"\bnon\b[^.!?\n]{0,80}\b(?:trov|vist|vedo|compar|c['’][eè]|risult|present|scritt|indicat|riport|specific|mostr|dic[eo]|legg|riesc|riusc|poss|so\b)|\b(?:not|n['’]t|no|nicht|kein\w*|pas|aucun\w*|n[aã]o|nessun\w*)\b", _I)


def non_detto(stato: dict, chiesto: str, risposta: str, dove: str) -> str:
    """«Chi ha la bici 7, e per che ora?» → «Ce l'ha Zanon.». Se dice che non lo trova, basta."""
    if _AMMETTE.search(risposta) or stato.get("concluso") or stato.get("programma_che_manca") or len(risposta.strip()) < 8:
        return ""
    for frase in re.findall(r"[^.!?\n;]{4,400}[.!?;]?", str(chiesto or "")[:3000]):
        if not _DOMANDA.search(frase) or _PER_ALTRI.search(frase):
            continue
        for che, chiede, c_e, cosa in _VOLUTI:
            if chiede.search(frase) and not c_e.search(risposta):
                return (f"L'utente vuole sapere anche {che} («{' '.join(frase.split())[:160]}»), e nella risposta {cosa} non c'e'. Cercalo adesso: {dove or 'nella riga, nella scheda o nella pagina di quello che hai trovato.'} "
                        "Poi rispondi con tutto quello che ha chiesto; se non sta scritto da nessuna parte, dillo.")
    return ""
