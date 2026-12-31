"""«Che film danno stasera?», «In quale città?», «Lecce» (30/12/2026).

Detta tutta insieme, «che film danno stasera a Lecce?» la cerca l'app prima ancora dell'AI. In due messaggi no: «Lecce» da sola non dice che cosa vuole, la ricerca restava all'AI,
e una pigra rispondeva a memoria («a Lecce ci sono diversi film: guarda sul sito del cinema»).
- a_cui_risponde(): la richiesta di prima, se Jack gli ha appena chiesto dove, quando, quanto o quale modello.
- mancava():        «sono di Lecce, grazie» -> («dove», «a Lecce»). Un'altra cosa (un nome, un ripensamento) -> niente, e decide l'AI come prima.
- tutta():          la richiesta intera, come se l'avesse scritta in una volta, e quello che c'era prima: cosi' valgono gli stessi divieti di quando la scrive in una volta.
Solo regole, sul server."""
from __future__ import annotations

import re

_I = re.IGNORECASE
_MESI = "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
_CHIEDE = re.compile(r"\b(?:(?:da |di |in |per |a )?(?:dove|quando|quant[oaie]|qual[ei]?|cosa)|(?:in |di |a |da |per |su )?che (?!(?:ti|vi|lo|la|li|le|ne|ci|mi|si|io|tu|guard|cerch|control|apr|prov|pren|facc)\w{0,8}\b)\w{3,}|"
                     r"where|when|which|what|how (?:many|much)|donde|cuando|cual(?:es)?|que|cuant[oa]s?|wo|wann|welche[rsnm]?|wieviel|wie viele?|ou|quand|quel(?:le)?s?|combien|onde|quando|quais?|quant[oa]s?)\b[^.!?\n]{0,200}\?")
_LA_CITTA = r"(?:citta|paese|comune|provincia|zona|quartiere|localita|aeroporto|stazione|city|town|area|location|airport|ciudad|barrio|ville|quartier|stadt|cidade|bairro)"
_CHIEDE_DOVE = re.compile(rf"\b(?:dove|where|donde|wo|ou|onde)\b[^.!?\n]{{0,160}}\?|\b{_LA_CITTA}\b[^.!?\n]{{0,160}}\?|"
                          rf"\b(?:dimmi|scrivimi|fammi sapere|indicami|mi (?:dici|scrivi|serve(?: sapere)?|manca)|devo sapere|basta che mi dici|tell me|let me know|dime|dis-moi|sag mir)\b[^.!?\n]{{0,40}}\b(?:{_LA_CITTA}|dove (?:sei|ti trovi|abiti|vivi|siete|vi trovate)|where)\b")
_DOVE_DI_ALTRO = re.compile(r"\bdove (?:(?:ti|le|gli|vi|ci) )?(?:fa male|fanno male|senti|avverti|hai (?:male|dolore|messo|salvato|visto|letto|trovato|sentito)|l['’ ]|lo |la |li |le )")   # «dove ti fa male?», «dove l'hai salvato?»: non e' una citta'
_DA_DOVE = re.compile(r"\b(?:da dove|da (?:quale|che) (?:citta|aeroporto|stazione|porto)|dove part\w+|parti da|punto di partenza|citta di partenza|where (?:are you|do you) (?:leav|depart|flying|travel)\w*|leaving from)\b")
_CHIEDE_QUALE_GIORNO = re.compile(r"\b(?:quand[oe]|giorn[oi]|dat[ae]|nott[ei]|periodo|when|days?|dates?)\b")
_CHIEDE_QUALE = re.compile(r"\b(?:che|qual[ei]?|qual ?e (?:il|la)|what|which)\s(?:modello|marca|taglia|misura|numero|anno|versione|genere|livello|colore|cilindrata|dimension\w+|model|brand|size|cinema|sala|multisala|teatro|ristorante|negozio|farmacia|palestra|supermercato|piscina|museo)\b[^.!?\n]{0,120}\?|"
                           r"\b(?:nuov\w o usat\w|usat\w o nuov\w|(?:da )?uomo o (?:da )?donna|(?:da )?donna o (?:da )?uomo|andata e ritorno o|solo andata o)\b[^.!?\n]{0,60}\?")
_CORTESIE = re.compile(r"(?i)(?<!\w)(?:grazie(?: mille)?|per favore|perfavore|per piacere|allora|direi|facciamo|va bene|ok(?:ay)?|ciao|jack|scusa(?:mi)?|please|thanks|thank you|por favor|gracias|bitte|danke|merci|s[iì](?=[\s,]+(?:a|ad|in|di)\s)|certo|esatto|esattamente|perfetto)(?!\w)[\s,]*|^\W*no[\s,]+(?=(?:a|ad|in)\s)")
_GIORNO = r"(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)"
_NUMERI = r"\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?"
_QUANDO = (rf"(?:(?:dal|da)\s+\d{{1,2}}(?:\s+(?:{_MESI}))?\s+(?:al|a)\s+\d{{1,2}}(?:\s+(?:{_MESI}))?(?:\s+20\d\d)?|\d{{1,2}}\s?[-–]\s?\d{{1,2}}\s+(?:{_MESI})(?:\s+20\d\d)?|(?:(?:il|dal|per il|al)\s+)?{_NUMERI}|(?:il|per il|dal)\s+\d{{1,2}}(?!\s+(?:{_MESI})|\d)|"
           rf"(?:(?:per|di|da|il|dal|al|fino al|nel|la|quest[oa]|verso)\s+|dall['’]|all['’])*(?:oggi|stasera|stanotte|stamattina|dopodomani|domani|{_GIORNO}|week\s?-?end|fine settimana|\d{{1,2}}°?\s+(?:{_MESI})|(?:{_MESI})|capodanno|pasqua|ferragosto|today|tonight|tomorrow)"
           rf"(?:\s+al\s+\d{{1,2}}(?:\s+(?:{_MESI}))?)?"
           rf"(?:\s+(?:sera|mattina|pomeriggio|notte|prossim[oa]|\d{{1,2}}(?:\s+(?:{_MESI}))?|20\d\d))*|(?:dopo|verso|prima delle|dalle|alle|entro le)\s+(?:le\s+)?\d{{1,2}}(?:[:.]\d\d)?(?:\s+in\s+poi)?|(?:a|per)\s+(?:pranzo|cena)|(?:di|la|in)\s+(?:sera|mattina|mattinata|serata)|"
           rf"nel pomeriggio|(?:a|ad)\s+(?:{_MESI})(?:\s+20\d\d)?)")
_SOLDI = (r"(?:(?:al\s+)?(?:massimo|max)|sotto(?:\s+(?:i|gli))?|fino\s+a|entro(?:\s+i)?|meno\s+di|circa|sui|intorno\s+ai|budget(?:\s+di)?|under|up\s+to)?\s*\d{1,3}(?:[.\s]?\d{3})?\s?(?:euro|eur|€)"
          r"(?:\s+(?:(?:al\s+)?massimo|max|circa|in\s+tutto|(?:a|per)\s+(?:notte|persona|testa|settimana)|al\s+(?:mese|giorno)|all['’]?\s?ora))*")
_IN_TESTA = re.compile(rf"^(?P<x>{_QUANDO}|{_SOLDI})(?!\w)[\s,]*", _I)
_IN_CODA = re.compile(rf"(?:^|(?<=[\s,]))(?P<x>{_QUANDO}|{_SOLDI})$", _I)
_SOLO_UN_NUMERO = re.compile(r"(?i)^(?:il|per il|dal)\s+\d{1,2}$")   # «quale modello?», «il 13»: non e' una data
_STA_LI = re.compile(r"^(?:(?:e|io|noi)\s+)?(?:(?:sono|siamo|sto|stiamo|abito|abitiamo|vivo|viviamo|mi trovo|ci troviamo|cerca|cerco|cercalo|cercala|guarda|i am|i['’]m|we are|i live|we live|estoy|ich bin|je suis)\s+)?"
                     r"(?:quell[oa]\s+(?=(?:a|ad|in|di|al|alla)\s))?(?P<prep>(?:a|ad|in|di|da|nel|nella|al|alla|vicino a|zona|provincia di|centro di|near|at|en|dans|à)\s+|all['’]\s?)?(?P<dove>[^\W\d_][\w'’ -]{1,40})$", _I)
_NON_E_UN_POSTO = re.compile(r"\b(?:non|no|si|so|boh|qualsiasi|qualunque|ovunque|dovunque|dove|vuoi|fai|fare|tu|qui|qua|vicin\w|casa|mi[oae]|miei|nostr\w|tu[oae]|suo|sua|stess\w|sol\w|prim\w|second\w|terz\w|ultim\w|tutt\w|nessun\w|niente|entramb\w|cosa|che|chi|come|quando|quanto|perche|"
                             r"lascia|basta|importa|indifferente|dipende|uguale|grande|piccol\w|nuov\w|usat\w|economic\w|matrimoniale|singol\w|doppi\w|schiena|testa|petto|pancia|gamb\w|bracci\w|ginocchi\w|spall\w|collo|stomaco|dent\w|occhi\w?|desktop|download|notte|persona|testa|mese|settimana|giorno|ora|"
                             r"ho|hai|ha|abbiamo|sono|siamo|voglio|vorrei|dimmi|cerca\w*|trova\w*|cambi\w+|idea|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|any\w*|here|my|your|don't|dont|not|yes|sure|i|we|the)\b")
_COME_UN_PAESE = re.compile(r"(?i)^(?:san|santa|sant['’]|santo|porto|torre|monte|monte\w+|villa|castel\w*|borgo|marina|campo|civit\w+|rocca|la|il|le|l['’]|via|viale|piazza|corso|rione|quartiere|new|los|las|el|saint|st)\b")
_CI_RIPENSA = re.compile(r"\b(?:non|no|anzi|invece|lascia|basta|dimentica|niente|pero|ma|oppure|cambiato idea|dimmi|spiega\w*|not|never|instead|but)\b")
_INDECISO = re.compile(r"\b(?:non|boh|qualsiasi|qualunque|uguale|indifferente|dipende|fai tu|scegli|decidi|importa|prim\w|second\w|terz\w|ultim\w|entramb\w|tutt\w|quell\w|quest\w|any\w*)\b")
_E_ANCORA = re.compile(r"(?i)^\W*(?:e|ed|ma|and|y|et|und)\s+(?!(?:sono|siamo|sto|stiamo|abito|vivo)\b)")   # «e per Londra?», «e a marzo?»: chiede un'altra cosa, non risponde
_INGLESE = re.compile(r"\b(?:the|what|where|which|find|how|is|are|do|does|me|my|near|for|tonight|tomorrow|today)\b")
_STA_IN = re.compile(r"(?i)^(?:puglia|sicilia|sardegna|calabria|basilicata|campania|molise|abruzzo|lazio|toscana|umbria|marche|liguria|piemonte|lombardia|veneto|trentino|friuli|emilia|romagna|valle d.aosta|salento|italia|francia|spagna|germania|svizzera|austria|grecia|portogallo|"
                     r"inghilterra|croazia|albania|olanda|belgio|turchia|egitto|giappone|america|europa|via|viale|piazza|corso)\b")
_LUNGA, _GIRI = 160, 4


def _liscio(testo) -> str:
    from . import lo_fa_jack   # qui: sta piu' in alto di questo
    return lo_fa_jack._liscio(testo)


def _coda(testo) -> str:
    """Le ultime righe della risposta di Jack, coi pulsanti letti come domanda."""
    from . import dopo_la_domanda   # qui: sta piu' in alto di questo
    righe = [r for r in dopo_la_domanda.coi_pulsanti(testo).splitlines() if r.strip()]
    return _liscio(" \n".join(righe[-2:])[-500:])


def _a_o_in(dove: str, prep: str, conosciuto: bool) -> str:
    """«a Lecce», «in Puglia», «nelle Marche»; quello che ha detto lui («vicino a Bari», «zona stadio») resta, se non e' una citta' che si conosce."""
    if _STA_IN.match(dove):
        return f"nelle {dove}" if dove.lower() == "marche" else f"in {dove}"
    resta = prep in ("vicino a", "zona", "provincia di", "centro di") or prep in ("in", "nel", "nella", "al", "alla") and (not conosciuto or re.search(r"(?i)\s(?:a|ad|di)\s", dove))   # «in centro a Lecce»
    return f"{prep if resta else 'a'} {dove}"


def _chiede_dove(coda: str) -> bool:
    from . import in_che_citta   # qui: sta piu' in alto di questo
    return bool((_CHIEDE_DOVE.search(coda) or in_che_citta._CHIEDE.search(coda)) and not _DOVE_DI_ALTRO.search(coda))


def _e_una_richiesta(testo: str) -> bool:
    """«Che film danno stasera?», «meteo domani», «mi serve un dentista»: corte, ma sono loro. «Lecce» e «domani sera» sono risposte."""
    from . import lo_fa_jack, mai_cercato   # qui: stanno piu' in alto di questo
    if mai_cercato._intera(testo):
        return True
    if (pezzi := mancava(testo, "Quando?")) and not any(che == "altro" for che, _ in pezzi):
        return False
    f = _liscio(testo)
    return bool("?" in testo and len(f.split()) > 1 or lo_fa_jack._LO_VUOLE_TROVATO.search(f) or lo_fa_jack._COSE_DEL_WEB.search(f) or mai_cercato._IL_TEMPO.search(f) or mai_cercato._VUOLE_UNA_COSA.search(f) or mai_cercato._la_cerca_l_app(testo))


def a_cui_risponde(adesso, detti, giri: int = _GIRI) -> tuple[str, int]:
    """(la richiesta che aspettava quella risposta, a che posto sta in detti). detti: [(chi, testo)] fino alla domanda di Jack. ("", -1) = non sta rispondendo, o non si capisce."""
    from . import cerca_bene, in_che_citta, mai_cercato   # qui: stanno piu' in alto di questo
    niente, adesso, detti = ("", -1), str(adesso or "").strip(), [(chi, str(t)) for chi, t in detti]
    if (giri < 1 or len(detti) < 2 or detti[-1][0] != "assistant" or detti[-2][0] != "user" or not adesso or len(adesso) > _LUNGA or "?" in adesso and len(adesso.split()) > 4 or "\n" in adesso
            or cerca_bene._SI_E_BASTA.fullmatch(adesso) or _E_ANCORA.match(adesso)):
        return niente
    coda = _coda(detti[-1][1])
    if not (_CHIEDE.search(coda) or _chiede_dove(coda) or coda.rstrip(" *_`").endswith("?") and (_CHIEDE_QUALE.search(coda) or in_che_citta._posti(adesso) and in_che_citta._posti(coda, qualunque=True))):   # «cerco a Lecce o a Brindisi?», «Brindisi», «no, a Bari»
        return niente
    prima = mai_cercato._corto(detti[-2][1].split("\n\n[Nota automatica")[0])
    if not prima or len(prima) > 600:
        return niente
    if _e_una_richiesta(prima):
        return prima, len(detti) - 2
    vera, posto = a_cui_risponde(prima, detti[:-2], giri - 1)   # «che film danno?», «dove?», «Lecce», «quando?», «domani sera»
    return (_insieme(vera, mancava(prima, detti[-3][1])), posto) if vera else niente


def mancava(adesso, domanda_di_jack) -> list[tuple[str, str]]:
    """I pezzi della richiesta che ha detto adesso: «Lecce, domani sera» -> [("dove", "a Lecce"), ("quando", "domani sera")]. In fondo quello che ha aggiunto («siamo in due»). [] = non e' la risposta a quella domanda, e non si tocca."""
    from . import cerca_bene, conoscenti, da_cercare, in_che_citta   # qui: stanno piu' in alto di questo
    coda = _coda(domanda_di_jack)
    dove_chiede, quale, giorno, pezzi, altro = _chiede_dove(coda), bool(_CHIEDE_QUALE.search(coda)), bool(_CHIEDE_QUALE_GIORNO.search(coda)), [], []
    prima_di = "da" if _DA_DOVE.search(coda) else "a"
    for pezzo in re.split(r"\s*[,;.!?\n]+\s+|\s*[.!?,;]+$", _CORTESIE.sub(" ", str(adesso or "")[:_LUNGA]).strip(" ,.!?;")):
        resto, quando = " ".join(pezzo.split()).strip(" ,.!?;"), []
        for _volta in range(3):
            if not (m := _IN_TESTA.match(resto) or _IN_CODA.search(resto)) or _SOLO_UN_NUMERO.match(m["x"].strip()) and not giorno:
                break
            quando.append(("quando", m["x"].strip()))
            resto = f"{resto[:m.start()]} {resto[m.end():]}".strip(" ,")
        if resto:
            m, liscio = _STA_LI.match(resto), _liscio(resto)
            dove, prep = (m["dove"].strip(), (m["prep"] or "").strip().lower()) if m else ("", "")
            conosciuto = bool(dove and in_che_citta._posti(dove, qualunque=dove_chiede))
            sembra = bool(dove) and (conosciuto or dove_chiede and da_cercare._piatto(dove) not in conoscenti.NOMI and (len(dove.split()) == 1 or dove[:1].isupper() or bool(prep) and len(dove.split()) <= 3 or bool(_COME_UN_PAESE.match(dove))))
            if sembra and not _NON_E_UN_POSTO.search(_liscio(dove)) and len(dove.split()) <= 5:
                if conosciuto or not quale or prep in ("a", "ad", "in", "di", "zona", "vicino a"):   # «quale negozio?», «quello di Surbo»
                    pezzi.append(("dove", f"da {dove}" if prima_di == "da" else _a_o_in(dove, prep, conosciuto)))
                else:   # «quale cinema?», «l'Odeon»
                    pezzi.append(("quale", resto))
            elif _CI_RIPENSA.search(liscio):
                return []
            elif (dove := cerca_bene.capisci(resto).dove) and in_che_citta._posti(dove):   # «vado da mia madre a Lecce»: resta «a Lecce»
                pezzi.append(("dove", f"{prima_di} {dove}"))
            elif quale and not pezzi and len(resto.split()) <= 5 and not _INDECISO.search(liscio) and liscio not in conoscenti.NOMI:   # «che modello?», «iPhone 13»
                pezzi.append(("quale", resto))
            else:
                altro.append(("altro", resto))
        pezzi += quando
    return [*pezzi, *altro] if pezzi else []


def _insieme(prima: str, pezzi: list[tuple[str, str]]) -> str:
    """La richiesta coi pezzi che mancavano. Se un posto c'era gia' lo cambia; se no si aggiunge, e i nomi che c'erano restano («il numero di Idraulica Verdolini»)."""
    from . import cerca_bene, in_che_citta, mai_cercato   # qui: stanno piu' in alto di questo
    inglese, chiede, altro = bool(_INGLESE.search(_liscio(prima))), bool(re.search(r"\?\W*$", prima)), [p for che, p in pezzi if che == "altro"]
    prima = re.sub(r"[\s?!.…]+$", "", prima)
    for che, p in pezzi:
        if che == "altro":
            continue
        if che == "dove" and p.startswith("da ") and not re.search(r"\bda [A-ZÀ-Þ]", prima):   # «un volo per Parigi», «da dove parti?», «Brindisi»
            prima += f" {p}"
        elif che == "quando" or che == "dove" and (cerca_bene.capisci(prima).dove or in_che_citta._posti(prima)):
            prima = mai_cercato._unisci(prima, p)[0]
        else:
            qui = m.start() if (m := mai_cercato._E_ANCHE.search(prima)) else len(prima)   # «trovami un concerto rock, e dimmi quanto costa»
            prima = f"{prima[:qui]} {f'in {p[2:]}' if inglese and p.startswith('a ') else p}{prima[qui:]}"
    return prima + ("?" if chiede else "") + ((" " if chiede else ", ") + ", ".join(altro) if altro else "")   # «che film danno stasera a Lecce? siamo in due»


def tutta(domanda, history) -> tuple[str, list]:
    """«Lecce» -> («che film danno stasera a Lecce», quello che si erano detti prima della richiesta). ("", []) = non e' la risposta a una domanda di Jack."""
    if not isinstance(domanda, str) or not 1 < len(domanda.strip()) <= _LUNGA:
        return "", []
    storia = list(history or ())
    quali = [i for i, m in enumerate(storia) if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)][-12:]
    detti = [(storia[i]["role"], storia[i]["content"]) for i in quali]
    prima, posto = a_cui_risponde(domanda, detti)
    pezzi = mancava(domanda, detti[-1][1]) if prima else []
    return (_insieme(prima, pezzi), storia[:quali[posto]]) if pezzi else ("", [])
