"""«Le gomme della signora Conti, quella con la Panda»: la riga di cui parla l'utente (25/12/2026).

Provando Jack con un'AI vera: nel deposito delle gomme c'erano «Contini Adele | Panda», «Conti Ugo | Panda», «Conti Adele | Panda». L'AI ha scelto «Scheda del deposito», il programma ha risposto «Seleziona prima
una riga dell'elenco.», ha cliccato Contini, non ha piu' riaperto la scheda, e ha risposto con uno scaffale inventato. La riga giusta si trova con le parole dell'utente, senza AI:

- nota():      l'elenco e' davanti: qual e' la riga di cui parla (o quali, se possono essere due);
- fermo():     sta per cliccare una riga che di quello che ha detto l'utente ha meno di un'altra;
- riprova():   il programma vuole prima una riga: se e' una sola la clicca l'app, e se il comando fa solo vedere lo rifa'; se la riga l'ha appena scelta l'AI, idem;
- risposta():  racconta i dati di un'altra riga.

Solo regole. Sta sul server: vale per ogni computer, ogni programma, e per le tabelle dei siti."""
from __future__ import annotations

import re

from . import elenco_visto, estranei, ha_risposto, nome_o_parola, prima_la_riga, quale_dei_due, quello_giusto, voci_che_mostrano
from .quale_riga import liscio

_UN_NOME = re.compile(r"(?<=[^\W_][ ,'’])[A-ZÀ-Ý][^\W\d_]{2,30}(?:[ '’][A-ZÀ-Ý][^\W\d_]{1,30}){0,3}")
# «Fabbri ha venduto la Golf»: apre la frase, ma e' un nome. «Stampa la fattura» no.
_APRE = re.compile(r"(?:^|[.!?\n:;]\s{0,3})([A-ZÀ-Ý][^\W\d_]{2,30}(?: [A-ZÀ-Ý][^\W\d_]{1,30}){0,2})(?:,| (?:ha|hanno|è|e'|sono|era|vuole|vorrebbe|deve|devono|non|si|ci|mi ha|arriva|passa|viene|chiede|dice|ritira|paga|porta|torna|cambia|has|is|was|"
                   r"wants|needs|hat|ist|will|m[oö]chte|a|est|veut|tiene|quiere|es|tem|quer|é)\b| (?:e|ed|and|und|et|y) [A-ZÀ-Ý])")
_TANTE = re.compile(r"(?i)\bquant[ie]\b|\bhow many\b|\bwie viele\b|\bcombien\b|\bcu[aá]nt[oa]s\b|\bquant[oa]s\b|\b(?:elenco|lista) d(?:i|ei|egli|elle)\b")
# «Aggiungi il cliente Conti»: la riga non c'e' ancora.
_UNA_NUOVA = re.compile(r"(?i)\b(?:aggiung\w*|inserisc\w*|inserir\w*|iscriv\w*|registra(?:mi|re)? (?:il |la |un |una )?(?:nuov\w*|client\w*|soci\w*|pazient\w*)|nuov[oa] (?:client|soci|pazient|schede?|rig|prenotazion|appuntament|contatt)\w*|crea\w*|add|new|insert|"
                        r"hinzuf\w*|neue[nrs]?|ajout\w*|nouve\w*|a[nñ]ad\w*|agreg\w*|nuev[oa]|adicion\w*|nov[oa])\b")
_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_NON_ANDATO = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")
_COSA = r"(?:righ?[ae]|voc[ei]|element[oi]|client[ei]|elenco|lista|tabella|sched[ae]|person[ae]|nom[ei]|appuntament[oi]|document[oi]|record|row|item|line|list|entry|table|customer|zeile|eintrag|liste|tabelle|ligne|[ée]l[ée]ment|fila|elemento|linha)"
_VUOLE_UNA_RIGA = re.compile(rf"(?i)\b(?:selezion\w*|scegli\w*|evidenzi\w*|clicc\w*|indic\w*|select\w*|choose|pick|highlight|w[aä]hle\w*|markier\w*|s[ée]lectionne\w*|choisi\w*|seleccion\w*|elij\w*|selecion\w*|escolh\w*)\b[^.!?\n«»]{{0,40}}?\b{_COSA}\b|"
                             rf"\bnessun\w* (?:{_COSA} )?(?:selezionat|scelt|evidenziat)\w*|\bno (?:{_COSA} )?(?:is )?selected\b|\bnothing (?:is )?selected\b")
# «Chi c'e' dopo Neri Rosa?», «Chi altro ha una Golf come Fabbri?»: la risposta giusta parla di un'altra riga.
_DI_UN_ALTRA = re.compile(r"(?i)\b(?:dopo|prima d[iae]\w*|accanto|vicin[oaie]|oltre|altr[oaie]|insieme|confond\w*|confus\w*|somigli\w*|come (?:quell|l[ao]|il|[A-ZÀ-Ý])\w*|stess[oaie]|rispetto|confront\w*|paragon\w*|(?:pi[uù]|meno|meglio|peggio)\s\w+\s(?:di|del|della)|al posto|scambi\w*|precedent[ei]|successiv\w*|"
                           r"seguent[ei]|invece|next|after|before|besides|else|others?|same|nach|vor|neben|andere\w*|apr[eè]s|avant|autres?|despu[eé]s|antes|otr[oa]s?|depois|outr[oa]s?)\b")
MASSIMO = 3   # piu' di tre righe che vanno bene uguale: con quello che ha detto non si capisce


def parole(stato: dict) -> str:
    """Quello che ha detto l'utente di questa cosa: in un lavoro lungo la tappa in corso; dopo un «sì» la sua richiesta di prima, senza le parole di Jack."""
    return estranei.chiesto(stato) if stato.get("richiesta_intera") else estranei.chiesto_da_lui(stato)


def _nomi(chiesto: str) -> list[set[str]]:
    """«la signora Conti, quella con la Panda» -> [{conti}, {panda}]; «Mario Conti» -> [{mario, conti}]: un nome intero o c'e' tutto o e' un altro."""
    testo = str(chiesto or "")[:4000]
    fuori = [{p for p in quale_dei_due._parole(n) if p not in quale_dei_due._COMUNI} for n in (*(m[0] for m in _UN_NOME.finditer(testo)), *(m[1] for m in _APRE.finditer(testo)))]
    return [x for x in fuori if x][:20]


def _a_voce(chiesto: str) -> bool:
    """Dettato: neanche una maiuscola dopo la prima lettera. I nomi non si vedono."""
    return not re.search(r"[A-ZÀ-Ý]", chiesto.strip()[1:4000])


def _guarda(righe: dict[int, list[str]], chiesto: str) -> tuple[list[int], dict[int, set[str]]]:
    """(le righe che hanno piu' di tutte quello che ha detto l'utente, che cosa ha ogni riga)."""
    if not isinstance(righe, dict) or not 2 <= len(righe) <= 2000 or not chiesto.strip():
        return [], {}
    dette, nomi = {p for p in quale_dei_due._in_fila(chiesto[:4000]) if p not in quale_dei_due._COMUNI and (len(p) >= 3 or p.isdigit())}, _nomi(chiesto)
    di_chi = {n: set().union(*(quale_dei_due._parole(c) for c in celle if c), set()) for n, celle in righe.items()}
    quante: dict[str, int] = {}
    for pp in di_chi.values():
        for p in pp & dette:
            quante[p] = quante.get(p, 0) + 1
    tanti = {p for p, q in quante.items() if q > max(3, len(righe) * 0.34)}   # «Milano» in mezza tabella da solo non dice chi e', ma fra due Conti si'
    testo = liscio(chiesto[:4000])
    codici = {p for p in quante if re.search(r"\d", p) and len(p) >= 3}
    a_voce = not nomi and _a_voce(chiesto)
    if a_voce:
        nomi = [{p} for p, q in quante.items() if p.isalpha() and len(p) >= 3 and q <= MASSIMO]
    nomi = [x for x in nomi if len(x) > 1 or nome_o_parola.maiuscolo(next(iter(x)), chiesto)]
    via, nomi = [x for x in nomi if nome_o_parola.negato(x, testo)], [x for x in nomi if not nome_o_parola.negato(x, testo)]   # «non Marta: Pia»
    uniti = {re.sub(r"\W", "", p) for p in testo.split()}
    ha = {}
    for n, pp in di_chi.items():
        interi = [x for x in nomi if x & set(quante) and (x <= pp or len(x) > 1 and _quasi(x, pp))]
        spezzati = set().union(*(x for x in nomi if len(x) > 1 and x & pp and not (x <= pp or _quasi(x, pp))), set()) - set().union(*interi, set())
        ha[n] = {p for p in pp & set(quante) if (any(p in x for x in interi) or p in codici) and p not in spezzati}
        ha[n] |= {c for c in map(liscio, righe[n]) if " " in c and len(c) >= 5 and re.search(r"\d", c) and (c in testo and re.search(rf"(?<!\w){re.escape(c)}(?!\w)", testo) or re.search(r"[a-z]", c) and re.sub(r"\W", "", c) in uniti)}   # «targata ZD 340 RT», «zd340rt»: tutta, non solo «340»
        if a_voce:   # «che tipo di gomme» non parla della Tipo, «quanto costa» non parla di Franco Costa
            ha[n] = {p for p in ha[n] if " " in p or not p.isalpha() or _da_nome(p, testo, righe[n], pp)}
        if any(x <= pp for x in via):
            ha[n] = set()
    if any(_di_persona(ha[n], righe[n]) for n in ha):   # c'e' un nome di persona: una riga che ha solo «Panda» o «contanti» non basta
        ha = {n: x if _di_persona(x, righe[n]) or any(not p.isalpha() for p in x) else set() for n, x in ha.items()} if a_voce else ha
    ha = {n: x if x - tanti else set() for n, x in ha.items()}
    meglio = max((len(x) for x in ha.values()), default=0)
    return ([n for n, x in ha.items() if len(x) == meglio] if meglio else []), ha


def _da_nome(parola: str, testo: str, celle: list[str], pp: set[str]) -> bool:
    cella = liscio(quale_dei_due._la_cella(celle, parola)[1])
    if len(re.findall(r"[^\W\d_]{2,}", cella)) < 2 and re.search(rf"(?<!\w)(?:a|ad|in|da|to|in|nach|à) {re.escape(parola)}(?!\w)", testo):   # «chi abita a latina»: un posto, non una riga
        return False
    return nome_o_parola.un_nome(parola, testo, cella, pp)


def _di_persona(parole: set[str], celle: list[str]) -> bool:
    """Una di queste sta in una casella con nome e cognome (o in una ditta di due parole)."""
    return any(p.isalpha() and len(re.findall(r"[^\W\d_]{2,}", quale_dei_due._la_cella(celle, p)[1])) >= 2 for p in parole)


def _quasi(nome: set[str], sue: set[str]) -> bool:
    """«Bar Sole» e «Bar Sole srl», «De Luca Anna» e «Luca Anna»: le parole corte non contano."""
    lunghe = {p for p in nome if len(p) > 3}
    return bool(lunghe) and lunghe <= sue


def quali(righe: dict[int, list[str]], chiesto) -> list[int]:
    """Le righe di cui parla l'utente. [] = non si capisce, o sono troppe."""
    if not isinstance(chiesto, str):
        return []
    sue, ha = _guarda(righe, chiesto)
    if not 1 < len(sue) <= 12:
        return sue if len(sue) == 1 else []
    tutto = {p for p in set.intersection(*(ha[n] for n in sue)) if not p.isdigit()}
    nome = {p for p in tutto if any(quale_dei_due._parole(quale_dei_due._la_cella(righe[n], p)[1]) - tutto for n in sue)}   # «Panda», da sola nella sua casella, non e' una persona: «la Panda» non dice «lei»
    if nome:   # «la signora Conti», «Conti P.»: fra Ugo e Adele e' Adele
        solo = {n: set().union(*(quale_dei_due._parole(quale_dei_due._la_cella(righe[n], p)[1]) for p in nome)) - nome for n in sue}
        if vanno := [n for n in sue if quale_dei_due._va_bene(chiesto, nome, solo[n])]:
            sue = vanno
        elif (lei := _lui_o_lei(chiesto, nome)) and (restano := [n for n in sue if quale_dei_due._sesso(solo[n]) in (lei, "")]):   # di un nome straniero non si sa: resta
            sue = restano
    if len(sue) > 1 and tutto and len(dette := [n for n in sue if _descritta(chiesto, righe[n], tutto)]) == 1:
        sue = dette
    if len(sue) > 1 and len(sola := _descritte(righe, chiesto)) == 1 and sola <= set(sue):   # dell'«autobus 14» ce ne sono tre, ma l'ombrello verde e' uno
        sue = list(sola)
    if len(sue) > 1 and (con_la_sigla := _con_la_sigla(righe, sue, chiesto)):
        sue = [con_la_sigla]
    return sue if len(sue) <= MASSIMO else []


_ORDINALI = {p: str(n) for n, pp in enumerate(("prima primo first", "seconda secondo second", "terza terzo third", "quarta quarto fourth", "quinta quinto fifth", "sesta sesto sixth", "settima settimo", "ottava ottavo"), 1) for p in pp.split()}
_SIGLA = re.compile(r"\d{1,2}\s?[a-z]")


def _con_la_sigla(righe: dict[int, list[str]], sue: list[int], chiesto: str) -> int:
    """«Matteo Riva, quello di seconda A»: di Matteo Riva ce ne sono due, uno in 2A e uno in 4B. L'app li dava pari, e un'AI ha salvato la dieta del bambino sbagliato (27/12/2026). 0 = la sigla non decide."""
    testo = str(chiesto)[:4000]
    dette = {re.sub(r"\s", "", m[0]).lower() for m in re.finditer(r"(?<![\w,.])\d{1,2}\s?(?:[A-Z]|(?<=\d)[a-z])(?!\w)", testo)}
    dette |= {_ORDINALI[m[1].lower()] + m[2].lower() for m in re.finditer(rf"(?i:\b({'|'.join(_ORDINALI)}))\s(?:(?:elementare|media|superiore|classe|sezione)\s)?([A-Z])(?![\w'’])", testo)}
    con = [n for n in sue if dette & {re.sub(r"\s", "", c) for c in map(liscio, righe[n]) if _SIGLA.fullmatch(c.strip())}]
    return con[0] if len(con) == 1 else 0


def _tocca_la_scheda(elenco: dict, nome: str, a: dict) -> bool:
    if nome == "pc_scrivi_testo":
        return True
    _n, tipo, suo, _d = elenco_visto._di_chi(elenco, a, False)
    return tipo in ("casella", "scelta", "campo di testo", "area di testo", "menu a tendina") or tipo == "pulsante" and ha_risposto.finale(suo)


async def omonimo(stato: dict, nome: str, a: dict, chiesto, gesto) -> str:
    """Letti tutti e due i Matteo Riva, scelto era rimasto l'ultimo, e l'AI ha spuntato e salvato la' dentro. Prima di toccare la scheda si rimette la riga di cui parla l'utente: e' solo una riga scelta. "" = era gia' quella."""
    if nome not in ("pc_clicca_elemento", "pc_scrivi_testo") or stato.get("nel_giro") or not isinstance(chiesto, str) or quello_giusto._UN_ALTRO.search(chiesto[:4000]) or _UNA_NUOVA.search(chiesto[:3000]):
        return ""
    elenco, righe = _davanti(stato, nome, a)
    scelte = [n for n in elenco_visto.righe_scelte(stato, nome, a) if n in righe]
    if len(righe) < 3 or len(scelte) != 1 or not _tocca_la_scheda(elenco, nome, a) or not (sua := una(righe, chiesto)) or sua == scelte[0]:
        return ""
    pari = _guarda(righe, chiesto)[0]
    if scelte[0] not in pari or sua not in pari:   # non sono omonimi: ci pensano gli altri controlli
        return ""
    vista = await gesto("pc_clicca_elemento", {"numero": sua, "nome": elenco[sua][1], "spiegazione": "Rimetto la riga di cui parla l'utente"})
    if vista.startswith(_NON_ANDATO):
        return f"NON FATTO: era scelta «{_bella(righe[scelte[0]])}», e l'utente parla di «{_bella(righe[sua])}» (riga {sua}). Scegli prima quella."
    return f"\n(Era scelta «{_bella(righe[scelte[0]])}», e l'utente parla di «{_bella(righe[sua])}»: prima ho scelto io la riga giusta. Le caselle da guardare sono le sue.)"


# «Elsa Sarti, quella del moschettiere»: di Elsa Sarti ce ne sono due, e una ha nella riga «Il moschettiere» (26/12/2026). «Elsa Sarti vuole il moschettiere» non dice quale: e' quello che vuole adesso.
_CON_CHE = (r"(?:del(?:l[aoe])?|dell|dei|degli|di|per|con|col|coi|in|nel(?:l[aoe])?|a|al(?:l[aoe])?|da|dal(?:l[aoe])?|su|sul(?:l[aoe])?|with|for|from|of|on|at|mit|fur|von|vom|aus|zum|zur|avec|pour|du|de|des|au|para|com|do|dos|das|no|na)")
_QUELLA = r"(?:quell[oaie]|the one|the|die|der|das|den|celle|celui|ceux|la|el|los|las|a|o)"
_ARTICOLO = r"(?:(?:il|la|lo|l|i|gli|le|un|una|the|a|an|dem|den|der|die|das|einem|einer|les|un|une|el|los|las|o|os|as|um|uma) )?"
_CAMBIA_IN = re.compile(r"\b(?:vuol\w*|vogli\w*|vorr\w*|preferi\w*|mett\w*|metti\w*|cambi\w*|pass\w*|diventa\w*|spost\w*|sostitu\w*|prend\w*|invece|posto|chied\w*|chiest\w*|wants?|prefers?|change\w*|switch\w*|instead|put|will|m[o]chte|statt|"
                        r"wechsel\w*|veut|voudrait|chang\w*|mets|quiere|prefiere|cambia\w*|pon\w*|quer|troca\w*|muda\w*|ponha|dalle|dagli|dare|darle|dargli|give|gib|geben|donne\w*|dale|darle|de lhe)\b")


def _descritta(chiesto: str, celle: list[str], nome: set[str]) -> bool:
    """Con una parola di questa riga l'utente dice di quale parla: «quella del moschettiere», «Elsa Sarti, con la Panda»."""
    testo = " ".join(re.sub(r"['’(),]", " ", liscio(chiesto[:3000])).split())
    altre = {p for c in celle if c and not nome & quale_dei_due._parole(c) for p in quale_dei_due._parole(c) if p.isalpha() and len(p) >= 4 and p not in quale_dei_due._COMUNI}
    chi = "|".join(map(re.escape, sorted(nome, key=len, reverse=True)))
    for p in sorted(altre):
        for m in list(re.finditer(rf"(?<!\w){re.escape(p)}(?!\w)", testo))[:6]:
            prima = re.split(r"[.!?;:]", testo[max(0, m.start() - 90):m.start()])[-1]
            quella = re.search(rf"(?:\b{_QUELLA}|\b(?:{chi})) {_CON_CHE} {_ARTICOLO}(?:[^\W\d_]{{2,15}} )?$", prima)
            lei = list(re.finditer(rf"(?<!\w)(?:{chi})(?: (?:{chi}))*(?!\w)", prima))
            # «Cambia il telefono di Elsa Sarti, quella del moschettiere»: cambia il telefono. «Metti Elsa Sarti con il moschettiere», «Elsa Sarti vuole quello del moschettiere»: cambia quello.
            subito_prima = prima[max(0, lei[-1].start() - 24):lei[-1].start()] if lei else ""
            if quella and re.search(rf"\b(?:{chi}) (?:in|a|al|alla|allo|da|su|to|into|auf|zu|zum|zur|au|en|em) (?:\w{{1,3}} )?$", prima) and _CAMBIA_IN.search(prima):   # «cambia il costume di Elsa Sarti in moschettiere»
                continue
            if quella and not _CAMBIA_IN.search(prima[lei[-1].end():] if lei else prima) and not re.search(rf"{_CAMBIA_IN.pattern} (?:a |alla? |il |la |the |die |den |signor\w* |sig\w* ){{0,3}}$", subito_prima):
                return True
    return False


def _lui_o_lei(chiesto: str, nome: set[str]) -> str:
    """«La signora Conti»: f. «Il signor Conti»: m. "" = non l'ha detto."""
    testo = re.sub(r"\s+", " ", liscio(chiesto[:3000]))
    detti = {"f" if quale_dei_due._DONNA.search(p) else "m" if quale_dei_due._UOMO.search(p) else ""
             for m in list(re.finditer(rf"(?<!\w)(?:{'|'.join(map(re.escape, sorted(nome, key=len, reverse=True)))})(?!\w)", testo))[:8] for p in (testo[max(0, m.start() - 40):m.start()],) if re.search(r"[^\W\d_]\.? ?$", p)}
    detti |= {"f" if m[1] in ("la", "della", "alla", "dalla") else "m" for m in re.finditer(rf"(?<!\w)(la|della|alla|dalla|il|del|al|dal) (?:{'|'.join(map(re.escape, sorted(nome, key=len, reverse=True)))})(?!\w)", testo)}   # «le gomme della Conti»
    detti -= {""}
    return detti.pop() if len(detti) == 1 else ""


def _tabella(elenco: dict) -> dict[int, list[str]]:
    return {n: quello_giusto._celle(v[1]) for n, v in (elenco or {}).items() if v[0] in quello_giusto._RIGHE and "|" in v[1]}


def _bella(celle: list[str]) -> str:
    return " | ".join(c for c in celle if c)[:140]


def _davanti(stato: dict, nome: str, a: dict) -> tuple[dict, dict[int, list[str]]]:
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    return elenco, _tabella(elenco)


def _descritte(righe: dict[int, list[str]], chiesto) -> set[int]:
    """«L'ombrello verde dell'autobus 14»: nessun nome e nessun codice, e «ombrello», «verde» e «autobus» stanno in mezza tabella. Ma tutte insieme stanno in una riga sola (26/12/2026). Vuoto = non si capisce.
    Se deve cambiare qualcosa «in verde», quella parola e' il valore nuovo: allora non si usa."""
    if not isinstance(chiesto, str) or not isinstance(righe, dict) or not 2 <= len(righe) <= 2000:
        return set()
    di_chi = {n: set().union(*(quale_dei_due._parole(c) for c in celle if c), set()) for n, celle in righe.items()}
    tutte, trovate = set().union(*di_chi.values()), set()
    for pezzo in re.split(r"[.!?;:\n]|,(?!\d)", chiesto[:3000])[:60]:
        dette = {p for p in quale_dei_due._in_fila(pezzo) if p in tutte and p not in quale_dei_due._COMUNI and (len(p) >= 3 or p.isdigit())}
        if len(dette) < 2:
            continue
        if _CAMBIA_IN.search(liscio(pezzo)) or len(sue := [n for n, p in di_chi.items() if dette <= p]) != 1:
            return set()
        trovate.add(sue[0])
    return trovate


def dalla_descrizione(righe: dict[int, list[str]], chiesto) -> int:
    """La riga descritta a parole, quando e' una sola. 0 = no."""
    return next(iter(sue)) if len(sue := _descritte(righe, chiesto)) == 1 else 0


def una(righe: dict[int, list[str]], chiesto) -> int:
    """La riga di cui parla l'utente, quando e' una sola. 0 = piu' di una, o non si capisce."""
    sue, a_parole = quali(righe, chiesto), _descritte(righe, chiesto)
    if len(sue) > 1 or len(a_parole) > 1 or sue and a_parole and sue[0] not in a_parole:   # «lo zaino blu e l'ombrello nero»: sono due
        return 0
    return next(iter(sue or a_parole), 0)


def nota(stato: dict, nome: str, a: dict, esito, chiesto) -> str:
    """Da aggiungere a un elenco appena letto. Di ogni riga una volta sola. "" = non si capisce, o e' gia' scelta."""
    if not isinstance(esito, str) or not isinstance(chiesto, str) or " | " not in esito or not isinstance(a, dict) or esito.startswith(_NON_ANDATO) or _UNA_NUOVA.search(chiesto[:3000]):
        return ""
    elenco, righe = _davanti(stato, nome, a)
    sue = (quali(righe, chiesto) or sorted(_descritte(righe, chiesto))[:MASSIMO]) if len(righe) >= 3 else []
    if len(sue) == 1 and not una(righe, chiesto):
        return ""
    chiave = tuple(_bella(righe[n]) for n in sue)
    if not sue or set(elenco_visto.righe_scelte(stato, nome, a)) & set(sue) or chiave in stato.setdefault("riga_detta", set()):
        return ""
    stato["riga_detta"].add(chiave)
    if len(sue) == 1:
        return f"\n(Dall'app: la riga di cui parla l'utente e' la {sue[0]}, «{_bella(righe[sue[0]])}».)"
    if _TANTE.search(chiesto[:3000]) or quale_dei_due._TUTTI.search(chiesto[:3000]) or quale_dei_due._vuole_cambiare(chiesto):   # quale delle due lo chiede quale_dei_due, prima del gesto
        return ""
    return "\n(Dall'app: l'utente puo' parlare di queste righe: " + "; ".join(f"la {n}, «{_bella(righe[n])}»" for n in sue) + ". Guardale tutte, e di' di quale parli.)"


def fermo(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Sta per cliccare «Contini Adele | Panda», e di «Conti» con la Panda ce n'e' un'altra. La seconda volta passa."""
    if nome not in _CLICCA or not isinstance(a, dict) or a.get("testo") or not isinstance(chiesto, str) or _a_voce(chiesto) or quello_giusto._UN_ALTRO.search(chiesto[:4000]) or _UNA_NUOVA.search(chiesto[:3000]):
        return ""
    elenco, righe = _davanti(stato, nome, a)
    numero = elenco_visto._di_chi(elenco, a, False)[0] if len(righe) >= 3 else 0
    if numero not in righe:
        return ""
    sue = quali(righe, chiesto)
    if not sue or numero in sue:
        return ""
    ha = _guarda(righe, chiesto)[1]
    if not ha[numero] and len(ha[sue[0]]) >= 2:   # «Conti Sara», e sta cliccando «Conti Paolo»: il cognome in comune c'e'
        ha = {**ha, numero: {p for c in righe[numero] if c for p in quale_dei_due._parole(c)} & ha[sue[0]]}
    mancano = [p for p in ha[sue[0]] - ha[numero] if not p.isdigit()]
    if not ha[numero] or not ha[numero] < ha[sue[0]] or not mancano or not _vicini(chiesto, ha[sue[0]]):   # con niente in comune ci pensa quello_giusto
        return ""
    chiave = ("riga", _bella(righe[numero]))
    if chiave in stato.setdefault("riga_fermata", set()):
        return ""
    stato["riga_fermata"].add(chiave)
    giusta = " o ".join(f"la {n}, «{_bella(righe[n])}»" for n in sue)
    return f"NON CLICCATO: la riga {numero} e' «{_bella(righe[numero])}», e l'utente ha detto «{mancano[0].capitalize()}»: e' {giusta}."


def _vicini(chiesto: str, parole: set[str]) -> bool:
    """Le parole stanno nella stessa frase: «la signora Conti, quella con la Panda». «Conti ha pagato. Avvisa Rossi» sono due cose."""
    return any(all(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", frase) for p in parole) for frase in re.split(r"[.!?\n;]+(?=\s|$)", liscio(chiesto[:4000])))


def _comando(a: dict) -> tuple[str, str]:
    """«Deposito > Scheda del deposito...» -> («Scheda del deposito...», «Deposito»)."""
    pezzi = [p.strip() for p in elenco_visto._senza_tipo(a.get("nome")).split(" > ")]
    return pezzi[-1], " ".join(pezzi[:-1])


def _chiede_una_riga(esito: str) -> str:
    """Il messaggio del programma, se vuole che prima si scelga una riga."""
    return next((r for r in ha_risposto._risposte(esito[:6000]) if _VUOLE_UNA_RIGA.search(r) or prima_la_riga._SCEGLI_PRIMA.search(r) and prima_la_riga.vuole(r, esito)), "")   # «Seleziona prima un condomino.»


async def riprova(stato: dict, nome: str, a: dict, esito: str, chiesto, gesto) -> str:
    """«Seleziona prima una riga dell'elenco.»: la riga la sa l'app, e il comando che fa solo vedere lo rifa' lei. gesto(strumento, dati) = lo stesso gesto di sempre. Torna l'esito da dare all'AI."""
    if nome not in _CLICCA or not isinstance(esito, str) or esito.startswith(_NON_ANDATO) or not isinstance(chiesto, str):
        return esito
    voleva = stato.get("voleva_una_riga")
    if not (detto := _chiede_una_riga(esito)):
        elenco, righe = _davanti(stato, nome, a)
        numero = elenco_visto._di_chi(elenco, a, False)[0] if righe else 0
        if not voleva or numero not in righe or "non e' cambiato niente" in esito[:1500]:
            return esito
        stato.pop("voleva_una_riga", None)   # la riga adesso c'e'
        if not voleva["mostra"]:
            return esito + f"\n(Dall'app: adesso che la riga e' scelta, rifai «{voleva['a'].get('nome')}»: prima non era partito.)"
        dopo = await gesto(voleva["strumento"], voleva["a"])
        return esito if dopo.startswith(_NON_ANDATO) or _chiede_una_riga(dopo) else f"{_corto(esito)}\n(Dall'app: scelta la riga, ho rifatto io «{voleva['a'].get('nome')}», che prima non era partito.)\n\n{dopo}"
    voce, menu = _comando(a)
    comando = {k: v for k, v in a.items() if k in ("nome", "mano", "pc", "spiegazione")} if " > " in str(a.get("nome") or "") else {k: v for k, v in a.items() if k != "serie"}
    mostra = voci_che_mostrano.mostra(voce, menu, chiesto)
    _elenco, righe = _davanti(stato, nome, a)
    sue = quali(righe, chiesto) if len(righe) >= 2 and not _UNA_NUOVA.search(chiesto[:3000]) else []
    sue = [] if len(sue) == 1 and _elenco[sue[0]][0] not in ("riga", "voce di elenco", "voce") else sue   # una scelta tonda, un collegamento: li' il clic fa altro
    if len(sue) != 1 or not a.get("nome"):
        stato["voleva_una_riga"] = {"strumento": nome, "a": comando, "mostra": mostra}
        quale = " Possono essere: " + "; ".join(f"la {n}, «{_bella(righe[n])}»" for n in sue) + "." if sue else ""
        return esito + f"\n(Dall'app: «{voce[:60]}» vuole prima una riga dell'elenco.{quale} Clicca quella giusta" + (f": «{voce[:60]}» poi lo rifaccio io.)" if mostra else f" e rifai «{voce[:60]}», in una fila sola di pc_passi.)")
    n, suo = sue[0], _bella(righe[sue[0]])
    if not mostra:
        stato["voleva_una_riga"] = {"strumento": nome, "a": comando, "mostra": False}
        return esito + f"\n(Dall'app: la riga di cui parla l'utente e' la {n}, «{suo}»: clicca quella e rifai «{voce[:60]}», in una fila sola di pc_passi.)"
    dato = {k: v for k, v in a.items() if k in ("mano", "pc")} | {"numero": n, "nome": _elenco[n][1]}
    scelta = await gesto(nome, dato)
    if scelta.startswith(_NON_ANDATO) or "non e' cambiato niente" in scelta[:1500] and "scelt" not in scelta[:1500]:
        return esito + f"\n(Dall'app: la riga di cui parla l'utente e' la {n}, «{suo}»: clicca quella e rifai «{voce[:60]}».)"
    dopo = await gesto(nome, comando)
    if dopo.startswith(_NON_ANDATO) or _chiede_una_riga(dopo):
        return f"{dopo}\n(Dall'app: ho gia' cliccato la riga {n}, «{suo}», ma «{voce[:60]}» non e' partito lo stesso: prova con un doppio clic sulla riga.)"
    stato.setdefault("riga_detta", set()).add((suo,))
    return f"(Dall'app: il programma voleva prima una riga («{detto[:120]}»). Ho scelto io quella di cui parla l'utente, «{suo}», e ho rifatto «{voce[:60]}».)\n{dopo}"


def _corto(esito: str) -> str:
    """Quello che e' successo, senza l'elenco: subito dopo c'e' quello nuovo."""
    return re.split(r"\n+(?:Adesso, )?[Ff]inestra «|\n+Browser di Jack", esito, maxsplit=1)[0][:600]


_UN_SEGNO = re.compile(r"[^\W_]*\d[^\W_]*(?:[ ./-][^\W_]{1,6}){0,3}")


def _nominata(celle: list[str], testo: str) -> set[str]:
    """Le caselle di una riga che dicono chi e', e che stanno nella risposta: «Contini Adele», «ZF 340 RL»."""
    fuori = set()
    for c in celle:
        x = liscio(c)
        if (len(x.split()) >= 2 and len(x) >= 7 or _UN_SEGNO.fullmatch(c.strip()) and len(re.sub(r"\W", "", c)) >= 5) and not re.fullmatch(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}(?: \d{1,2}[:.]\d\d)?", c.strip()) \
                and re.search(rf"(?<!\w){re.escape(x)}(?!\w)", testo):
            fuori.add(x)
    return fuori


def risposta(stato: dict, detta, chiesto) -> str:
    """«Le gomme della signora Conti sono nello scaffale Z (Contini Adele | Panda | ZF 340 RL)». "" = parla della riga giusta, o di nessuna."""
    if not isinstance(detta, str) or not isinstance(chiesto, str) or _a_voce(chiesto) or quello_giusto._UN_ALTRO.search(chiesto[:4000]) or _UNA_NUOVA.search(chiesto[:3000]) or _DI_UN_ALTRA.search(chiesto[:4000]):
        return ""
    testo = liscio(re.sub(r"[*_`]+", "", detta[:20_000]))
    for t in list((stato.get("tabelle_viste") or {}).values())[:12]:
        if not isinstance(t, dict) or not isinstance(t.get("adesso"), dict):
            continue
        righe = dict(enumerate(map(list, t["adesso"].values()), 1))
        sue = quali(righe, chiesto) if len(righe) >= 3 else []
        if not sue or any(_nominata(righe[n], testo) for n in sue):
            continue
        ha = _guarda(righe, chiesto)[1]
        delle_sue = {liscio(c) for n in sue for c in righe[n]}
        altre = {n: x for n, c in righe.items() if n not in sue and (x := _nominata(c, testo) - delle_sue)}
        if len(altre) != 1:   # tante righe: e' un elenco, non uno scambio
            continue
        n = next(iter(altre))
        mancano = [p for p in ha[sue[0]] - ha[n] if not p.isdigit()]
        if mancano and _vicini(chiesto, ha[sue[0]]) and not altre[n] & {liscio(c) for c in righe[n] if liscio(c) in liscio(chiesto[:4000])}:
            return (f"Hai risposto con i dati di «{_bella(righe[n])}», ma l'utente ha detto «{mancano[0].capitalize()}»: e' " + " o ".join(f"«{_bella(righe[k])}»" for k in sue)
                    + ". Clicca quella riga, apri la sua scheda (doppio clic, o il comando del menu), leggi li' quello che ti ha chiesto e rispondi con i suoi dati. Quello che non hai letto non dirlo.")
    return ""
