"""La domanda del programma a cui non ha risposto nessuno, e il risultato di un clic mai fatto.

Provando con un'AI vera (26/12/2026): «segna pagata la quota di Paolo Conti». Ha premuto «Segna come pagata», si e' aperta «Segnare come pagata la quota di dicembre di Conti Paolo, interno 11?» con «Yes» e «No»,
e all'utente ha scritto «Cliccato «Yes». (CONTROLLO: ... e' segnata come pagata.)»: il testo di uno strumento, inventato. La quota e' rimasta da pagare.
- aperta():     la domanda «si' o no» che ha davanti, quando l'ha fatta aprire un gesto di Jack;
- manca():      prima di rispondere. Se chiede proprio quello che voleva l'utente, «Si'» lo preme l'app, che passa dai controlli di sempre. Se avvisa di qualcosa («esiste gia', registrare lo stesso?»), toglie, paga,
                manda o chiude, decide l'AI: qui glielo si dice;
- verita():     e' rimasta li', e la risposta non lo dice;
- ricopiato():  la risposta all'utente e' il testo di uno strumento (testo_interno.senza_note_del_pc toglie quello che resta)."""
from __future__ import annotations

import json
import re

from . import alle_italiano, azioni_pc, elenco_visto, lo_ammette, pc_pagina, testo_interno, vietato
from .quale_riga import liscio

_GESTI = ("pc_clicca_elemento", "pc_clicca", "pc_premi_tasti", "pc_passi", "pc_scrivi_testo")
_NON_ANDATA = re.compile(r"\s*(?:Errore|NON |FERMATO|PAUSA|L'utente NON)")
_NEI_PASSI = re.compile(r"clicca «([^«»\n]{1,120})»")
_NON_UNA_DOMANDA = ("campo di testo", "area di testo", "menu a tendina", "riga", "voce di elenco", "scheda")
MASSIMO = 8   # risposte date dall'app in una richiesta

# La finestra avvisa di qualcosa: non e' piu' solo «sei sicuro?», e l'app non decide.
_AVVISA = re.compile(r"\b(?:gia|esist\w*|lo stesso|comunque|ugualmente|attenzione|avvis\w*|error\w*|perd\w+|pers[oaie]|senza|manc\w+|vuot\w+|super\w+|scadut\w+|occupat\w+|sovrappo\w+|doppi\w*|duplicat\w+|definitiv\w+|irreversibil\w+|"
                     r"impossibil\w+|non (?:si )?(?:puo|pot\w+|e|sono|c'e|risult\w+|trov\w+)|already|exist\w*|anyway|warning|caution|lose|lost|without|missing|empty|overlap\w*|duplicate\w*|permanent\w*|cannot|can't|undone|not|"
                     r"bereits|schon|trotzdem|achtung|warnung|verlor\w+|verlier\w+|ohne|fehl\w+|nicht|deja|quand meme|attention|perdu\w*|sans|manqu\w+|pas|ya|de todos modos|atencion|sin|falta\w*|no se|ja|mesmo assim|atencao|sem|nao)\b")
# Quello che l'app non accetta mai da sola: toglie, sostituisce, paga, manda, stampa, chiude, installa, spegne.
_NON_DA_SOLA = re.compile(r"\b(?:elimin|cancell|rimuov|rimoss|togli|tolg|svuot|azzer|ripristin|annull|cestin|scart|sovrascri|sostitu|rimpiazz|unisc|unire|pagare|paga\b|paghi|addebit|bonific|acquist|comprar|ordinare|ordina\b|invi|mand|sped|inoltr|"
                          r"trasfer|versa(?:re|\b)|prelev|rinnov|attiv|accett|firm|emett|trasmett|disdi|disdett|revoc|archivi|sald(?:a|are)\b|scalat|charg|transfer|renew|subscrib|sign\b|uberweis|zahl|abbuch|kundig|absag|uberschreib|ecras|regl|debit|vir(?:er|ement)|transfer|cobr|sobrescrib|"
                          r"pubblic|condivid|e?-?mail|sms|messagg|whatsapp|stamp|chiud|uscir|esci|abbandon|spegn|riavvi|install|disinstall|password|licenz|format|blocc|"
                          r"delet|remov|clear|reset|discard|overwrit|replac|merg|pay\b|purchas|buy|order|send|submit|publish|share|print|clos|quit|exit|leav|shut|restart|"
                          r"losch|loesch|entfern|ersetz|bezahl|kauf|bestell|send|schick|druck|schliess|beend|supprim|effac|remplac|payer|achet|envoy|imprim|ferm|quitt|borr|reemplaz|pagar|comprar|envi|imprim|cerr|salir|apag|exclu|substitu|fech|sair)")
# «Sei sicuro?», «Confermi?», «Vuoi continuare?»: parla del pulsante appena premuto, qualunque sia.
_GENERICA = frozenset("sei siete sicuro sicura sicuri vuoi volete vuole davvero proprio di voler volere confermi confermare conferma confermate continuare continui procedere procedi proseguire prosegui accetti accettare e l la operazione azione modifica modifiche "
                      "are you sure do want to really confirm proceed continue the changes change this operation action sind sie sicher mochten fortfahren bestatigen wirklich etes vous sur voulez vraiment continuer confirmer esta seguro desea quiere continuar "
                      "confirmar realmente tem certeza deseja".split())
_COMUNI = frozenset("come questa questo questi queste della delle dello degli dalla dalle nella nelle sulla sulle alla alle agli vuoi volete davvero sicuro sicura adesso anche tutto tutti tutte with this that these the from into want really sure".split())
_SOLDI = re.compile(r"(\d[\d.,]{0,12})\s?(?:euro\b|eur\b|€|\$)|(?:€|\$)\s?(\d[\d.,]{0,12})", re.I)


def _radici(testo) -> set[str]:
    return {p[:5] for p in re.findall(r"[a-z]{4,}", liscio(str(testo or "")[:6000])) if p not in _COMUNI}


def _davanti(stato: dict) -> dict:
    chi = stato.get("elenco_davanti") or ()
    return (stato.get("elenchi_pc") or {}).get(chi) or {} if len(chi) == 3 and chi[0] == "schermo" else {}


def _l_ultimo_gesto(stato: dict) -> tuple[str, str]:
    """(che cosa ha premuto per ultimo, com'e' andata). ("", "") = non ha fatto gesti, o non e' andato."""
    for f in reversed(list(stato.get("fatti_pc") or ())):
        if not isinstance(f, (list, tuple)) or len(f) != 3 or f[0] not in _GESTI:
            continue
        nome, a, esito = f[0], str(f[1]), str(f[2])
        if re.match(r"\s*NON (?:PREMUTO|CLICCATO|FATTO)\b", esito):
            continue
        if _NON_ANDATA.match(esito):
            return "", ""
        if nome == "pc_passi":
            passi = _NEI_PASSI.findall(esito)
            return (passi[-1] if passi else ""), esito
        m = re.search(r'"nome": "((?:[^"\\]|\\.){1,160})"', a)
        try:
            return (json.loads(f'"{m[1]}"') if m else ""), esito
        except ValueError:
            return "", esito
    return "", ""


def aperta(stato: dict) -> tuple[str, str, str, str]:
    """(la domanda che ha davanti, il pulsante del si', quello del no, che cosa aveva premuto). Tutto vuoto = non c'e', o non l'ha fatta aprire lui."""
    vuota, elenco = ("", "", "", ""), _davanti(stato)
    if not 2 <= len(elenco) <= 12 or any(v[0] in _NON_UNA_DOMANDA for v in elenco.values()):
        return vuota
    pulsanti = [v[1] for v in elenco.values() if v[0] == "pulsante" and v[1]]
    si, no = next((n for n in pulsanti if vietato.SI.match(n)), ""), next((n for n in pulsanti if vietato.NO.match(n)), "")
    domanda = next((d.strip() for v in elenco.values() if v[0] == "testo" for d in vietato._DOMANDA.findall(str(v[1])[:600])), "")
    if not (si and no and domanda) or pulsanti.count(si) != 1:
        return vuota
    premuto, esito = _l_ultimo_gesto(stato)
    visto = " ".join(f"{esito} {(stato.get('letti_pc') or [''])[-1]}".split())
    return (domanda, si, no, pc_pagina.nome_pulito(elenco_visto._senza_tipo(premuto))) if esito and " ".join(domanda.split())[:40] in visto else vuota


def _scritte(stato: dict) -> str:
    return " ".join(str(v[1]) for v in _davanti(stato).values() if v[0] == "testo")[:1500]


def e_la_sua(stato: dict, domanda: str, premuto: str, tutto) -> bool:
    """Chiede proprio la cosa che ha voluto l'utente, e nient'altro: «Si'» lo puo' premere l'app."""
    if not isinstance(tutto, str) or not tutto.strip():
        return False
    scritte, detto = liscio(_scritte(stato)).replace("’", "'"), liscio(tutto[:8000]).replace("’", "'")
    if _AVVISA.search(scritte) or _NON_DA_SOLA.search(scritte) or _NON_DA_SOLA.search(liscio(premuto)) or vietato.divieti(tutto):
        return False
    piano = liscio(domanda).replace("’", "'")
    generica = all(p in _GENERICA for p in re.findall(r"[a-z]+", piano))
    if not (generica and premuto or _radici(premuto) & _radici(domanda) or len(_radici(detto) & _radici(domanda)) >= 2):
        return False
    if not _di_lui(stato, domanda, premuto, detto):   # un'altra persona: la guarda l'AI
        return False
    soldi, detti = ({_cifra(a or b) for a, b in _SOLDI.findall(t)} for t in (_scritte(stato), tutto[:8000]))
    numeri, suoi = (set(re.findall(r"(?<![\d.,:/])\d{1,6}(?![\d:/])", _SOLDI.sub(" ", t))) for t in (domanda, tutto[:8000]))   # «Mandare in riparazione la bici 1?», e lui aveva detto la 12 (visto il 25/12/2026)
    if re.search(r"\b(?:tutt[iae]|all|alle|tous|toutes|todos|todas)\b", alle_italiano.senza(piano)) and not re.search(r"\b(?:tutt[iae]|all|alle|tous|toutes|todos|todas)\b", alle_italiano.senza(detto)) or len(piano.split()) + 3 < len(scritte.split()):   # vale per tutti, o prima della domanda dice un'altra cosa
        return False
    lunghi, di_lui = (set(re.findall(r"\d{7,16}", re.sub(r"(?<=\d)[ .-](?=\d)", "", t))) for t in (domanda, tutto[:8000]))   # «333 5550120» non e' «333 5550102»
    return not (soldi and detti and not soldi & detti) and not (numeri and suoi and not numeri & suoi) and not (lunghi and di_lui and not lunghi & di_lui)


def _di_lui(stato: dict, domanda: str, premuto: str, detto: str) -> bool:
    """I nomi scritti nella domanda sono di chi ha detto l'utente. «La signora Grassi», e chiede di «Grassi Elena»: va bene se nell'elenco di prima di Grassi ce n'e' una sola."""
    nomi = [liscio(n) for n in re.findall(r"(?<=[^\W\d_] )[A-ZÀ-Þ][a-zà-ÿ]{2,30}", domanda) if n[:5].lower() not in _radici(premuto)]
    ci_sono = [n for n in nomi if re.search(rf"\b{re.escape(n)}\b", detto)]
    if len(ci_sono) == len(nomi):
        return True
    righe = [liscio(str(v[1])) for v in ((stato.get("elenco_prima") or ("", {}))[1] or {}).values() if v[0] in ("riga", "voce di elenco", "voce")]
    return bool(ci_sono) and sum(all(re.search(rf"\b{re.escape(n)}\b", r) for n in ci_sono) for r in righe) < 2


def _cifra(n: str) -> str:
    n = n.rstrip(".,")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", n):
        n = n.replace(".", "")
    return re.sub(r"\.0{1,2}$", "", n.replace(",", "."))


# «Quale mese devo segnare per Paolo Conti, novembre o dicembre?»: aspetta una risposta vera.
_QUALE = re.compile(r"(?i)\b(?:qual[ei]?|quant[oiae]|chi|dove|quando|which|what|who|where|when|how|welche\w?|wer|wo|wann|wie|quel(?:le)?s?|qui|o[uù]|cu[aá]l(?:es)?|cu[aá]nt[oa]s?|qui[eé]n|d[oó]nde|quem|onde)\b")


def _la_ripete(risposta: str, domanda: str) -> bool:
    """«Vuoi che segni come pagata la quota di Paolo Conti?»: gira all'utente la domanda del programma, e l'utente l'aveva gia' chiesto."""
    ultima = re.split(r"(?<=[.!:])\s|\n", risposta.strip())[-1]
    sue = _radici(domanda)
    return not _QUALE.search(ultima) and (azioni_pc.chiede_permesso(risposta) or bool(sue) and len(sue & _radici(ultima)) * 2 >= len(sue))


def manca(stato: dict, risposta, tutto) -> str:
    """Prima di rispondere, detto a Jack. "" = va bene. tutto: le parole dell'utente, anche di prima."""
    domanda, si, no, premuto = aperta(stato)
    if not domanda or not isinstance(risposta, str):
        return ""
    sua = e_la_sua(stato, domanda, premuto, tutto)
    if risposta.rstrip(" \n»”\")*_`").endswith("?"):   # «Vuoi che confermi?», «Vuoi che segni come pagata la quota di Paolo?»: l'ha gia' chiesto. «Quale Paolo?» no
        if not sua or not _la_ripete(risposta, domanda):
            return ""
    elif lo_ammette.ammette(risposta, si) or premuto and not sua and lo_ammette.ammette(risposta, premuto):
        return ""
    fai = ("pc_clicca_elemento", {"nome": si, "spiegazione": f"Rispondo «{si[:20]}» al programma"})
    if sua and stato.get("risposte_dall_app", 0) < MASSIMO:
        stato["da_rispondere"] = fai
    chiama = json.dumps({"nome": si}, ensure_ascii=False)
    return (f"il programma aspetta ancora una risposta: «{domanda[:200]}», con «{si[:30]}» e «{no[:30]}». Non l'ha premuto nessuno, quindi quest'ultima cosa non e' ancora fatta. Se e' quello che ha chiesto l'utente premi «{si[:30]}» "
            f"(pc_clicca_elemento {chiama}), se no «{no[:30]}», e rispondi con quello che compare.")


def premi(stato: dict) -> tuple[str, dict] | None:
    """Il «Si'» che da' l'app, se e' ancora da dare. Lo stesso «Yes» puo' servire per tre righe: qui non conta se ne ha gia' premuto uno."""
    fai = stato.pop("da_rispondere", None)
    if not fai or fai[0] not in str(stato.get("nomi_attivi") or "") or aperta(stato)[1] != fai[1]["nome"]:
        return None
    stato["risposte_dall_app"] = stato.get("risposte_dall_app", 0) + 1
    return fai


def _solo_guardato_prima(stato: dict) -> bool:
    from . import quale_dei_due   # solo qui: si appoggia a tante altre
    return quale_dei_due._solo_girato({**stato, "fatti_pc": list(stato.get("fatti_pc") or ())[:-1], "gesti_di_fila": list(stato.get("gesti_di_fila") or ())[:-1]})


def verita(stato: dict, risposta) -> str:
    """E' ancora li', e la risposta non lo dice."""
    domanda, si, _no, _premuto = aperta(stato)
    if not domanda or not isinstance(risposta, str) or lo_ammette.ammette(risposta, si) or risposta.rstrip(" \n»”\")*_`").endswith("?"):
        return ""
    return f"Attenzione: il programma chiede ancora «{domanda[:160]}», e non ho risposto" + (". Per ora non è cambiato niente." if _solo_guardato_prima(stato) else ": quest'ultima cosa non è ancora fatta.")


# ---- «Cliccato «Yes». (CONTROLLO: ...)», scritto all'utente

def ricopiato(risposta) -> str:
    """La risposta e' il testo di uno strumento: prima di mandarla lo si dice a Jack. "" = va bene."""
    if not isinstance(risposta, str) or not testo_interno.del_computer(risposta):
        return ""
    return ("quello che stavi per rispondere e' il testo di uno strumento, e l'utente non lo deve leggere. Se quel gesto l'hai fatto davvero, digli con parole tue che cosa e' cambiato; se non l'hai ancora fatto, "
            "fallo adesso coi tuoi strumenti.")
