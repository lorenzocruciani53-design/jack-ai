"""Il passo che manca l'app lo sa gia', e l'AI non lo fa: lo fa l'app (25/12/2026).

Provando Jack con un'AI piccola: «chi ce l'ha la bici 7, e per che ora la riporta?». Davanti c'era l'elenco delle bici, e l'orario stava in «Noleggi di oggi...». Il controllo gliel'ha detto, «apri
«Noleggi» e guarda li'», e lei ha riscritto la stessa risposta, tre volte. Un'altra volta ha letto il foglio del portiere, e ha risposto «ho inserito tutte le letture» senza aver aperto la scheda.
- primo_sguardo(): la richiesta parla di una finestra aperta, di un sito o di un file che si chiama per nome: il primo sguardo lo da' l'app, e l'AI comincia con quello gia' davanti. Una domanda in meno in ogni lavoro;
- subito():        «guarda i prezzi di tutti», e i quattro parcheggi sono li' davanti: le pagine le apre l'app, una dopo l'altra. L'AI le apriva una alla volta, e ogni pagina era una domanda. Lo stesso coi
                   documenti: «le bolle sono nella cartella Consegne», l'AI ha guardato che nomi avevano e ha scritto nel foglio otto righe inventate, senza aprirne una;
- dove_guardare(): la scheda, la voce di menu o la pagina mai aperta che somiglia di piu' a quello che ha chiesto;
- chiamata():      sta per chiudere, e un controllo dice che manca un passo. Se quel passo guarda soltanto, si fa; se cambia qualcosa, solo quando gliel'avevano gia' dato scritto e non l'ha fatto.
Permessi, conferme e controlli sono quelli di sempre: la chiamata dell'app passa dalla stessa strada di quelle dell'AI. Le chiamate da fare le scrive solo il codice (segna): quello che sta scritto in
una pagina o in un file non diventa mai una chiamata."""
from __future__ import annotations

import json
import random
import re
import string

from . import avvisi, azioni_pc, da_riga_a_campi, da_un_file, divisa_dall_app, elenco_visto, estranei, lavoro_pc, menu, nomi_da_esempio, non_trovato, parole_vicine, pc_pagina, pronti_fogli, quello_giusto, questo_computer, stesse_cartelle, truffe, un_file_per_riga, voci_che_mostrano
from .quale_riga import liscio

MASSIMO = 6   # passi fatti dall'app in una richiesta (o in una tappa)
LETTE_SUBITO = 16   # pagine di un elenco lette senza che l'AI lo chieda: una quarantina di secondi al massimo
_I = re.IGNORECASE
_PUNTINI = re.compile(r"^(?:…|\.\.\.)$|^<.*>$|^gg/mm/aaaa$|^sì o no$")   # «Noleggi di oggi...» e' il nome vero di una voce di menu

# Una voce che fa qualcosa invece di far vedere: «Nuovo noleggio...», «Registra un rientro...», «Stampa». «Noleggi di oggi...», «Prenotazioni», «Registro» no.
_FA_QUALCOSA = re.compile(
    r"^(?:nuov[oaie]|aggiung(?:i|ere)|inseris(?:ci|cono)|inserire|registra(?:re)?|crea(?:re)?|elimina(?:re)?|cancella(?:re)?|togli(?:ere)?|rimuov(?:i|ere)|modifica(?:re)?|cambia(?:re)?|rinomina(?:re)?|salva\b.*|stampa(?:re)?|"
    r"esporta(?:re)?|importa(?:re)?|invia(?:re)?|manda(?:re)?|spedis(?:ci|cono)|chiudi|chiudere|esci|uscire|annulla(?:re)?|conferma(?:re)?|rimett(?:i|ere)|metti|mettere|sospend(?:i|ere)|blocca(?:re)?|sblocca(?:re)?|disconnetti|"
    r"aggiorna(?:re)?|ripristina(?:re)?|svuota(?:re)?|paga(?:re)?|acquista(?:re)?|compra(?:re)?|ordina(?:re)?|prenota(?:re)?|segna(?:re)?|assegna(?:re)?|emett(?:i|ere)|genera(?:re)?|calcola(?:re)?|unisci|dividi|copia(?:re)?|incolla|"
    r"backup|logout|reset|guida|aiuto|informazioni su|"
    r"new|add|insert|create|delete|remove|edit|change|rename|save|print|export|import|send|close|exit|quit|cancel|confirm|pay|buy|order|book|restore|clear|empty|log ?out|sign out|mark|assign|issue|generate|copy|paste|help|about|"
    r"neue?[rsn]?|hinzuf[uü]\w*|einf[uü]g\w*|erstell\w*|l[oö]sch\w*|entfern\w*|bearbeit\w*|[aä]nder\w*|umbenenn\w*|speicher\w*|druck\w*|exportier\w*|importier\w*|senden?|schlie[sß]\w*|beend\w*|abbrech\w*|best[aä]tig\w*|bezahl\w*|"
    r"kauf\w*|bestell\w*|buchen|abmeld\w*|hilfe|"
    r"nouveau|nouvelle|ajout\w*|ins[eé]r\w*|cr[eé]er?|supprim\w*|effac\w*|modifi\w*|renomm\w*|enregistr\w*|imprim\w*|exporter?|importer?|envoy\w*|ferm\w*|quitt\w*|annul\w*|confirm\w*|payer?|achet\w*|command(?:er|ez)|r[eé]serv(?:er|ez)|aide|"
    r"nuev[oa]s?|a[nñ]adir?|agrega\w*|insertar?|crear?|elimina\w*|borra\w*|modifica\w*|cambia\w*|renombra\w*|guarda\w*|imprimir?|exportar?|importar?|enviar?|cerrar?|salir|cancelar?|confirmar?|pagar?|comprar?|reservar?|ayuda|"
    r"nov[oa]s?|adiciona\w*|inserir?|criar?|exclu\w*|apaga\w*|edita\w*|altera\w*|renomea\w*|salvar?|fecha\w*|sair|encomendar?|ajuda)(?![\w])", _I)
_AGGIUNGE = re.compile(r"^(?:nuov[oaie]|aggiungi|inserisci|registra|new|add|insert|neue?[rsn]?|hinzuf[uü]\w*|nouveau|nouvelle|ajout\w*|nuev[oa]|a[nñ]adir?|nov[oa]|adicionar?)(?!\w)", _I)
_METTERCI = re.compile(r"\b(?:mett\w*|metti\w*|inseri\w*|registr(?!o\b|i\b)\w*|segna(?!l\b)\w*|riporta(?:mel[aeio]|l[aeio]|ci)|riporta(?=\s+(?:tutt[aeio]|i|le|gli|ogni|nel|nella|sul|sulla)\b)|aggiung\w*|compil\w*|scriv\w*|carica\w*|put|enter|add|insert|fill|record|eintrag\w*|trag\b|ajout\w*|saisi\w*|a[nñ]ad\w*|registra\w*|adicion\w*)\b", _I)

# Le chiamate che guardano e basta.
_GUARDANO = ("pc_elementi", "pc_finestre", "pc_file_leggi", "pc_browser_leggi", "pc_browser_elementi")
_CAMBIANO = ("pc_browser_scrivi", "pc_scrivi_testo", "pc_foglio", "pc_ognuno", "pc_file_cambia")


def pronte(testo) -> list[tuple[str, dict]]:
    """Le chiamate scritte per intero in un testo del codice: «pc_finestre con {"porta_davanti": "…"}». Quello che sta fra virgolette basse l'ha scritto qualcun altro, e non conta."""
    fuori, t = [], re.sub(r"«[^»\n]{0,400}»", "«»", str(testo or "")[:20_000])
    for m in re.finditer(r"\b(pc_[a-z_]{3,24}) (?:con )?(?=\{)", t):
        try:
            a, _fine = json.JSONDecoder().raw_decode(t, m.end())
        except (ValueError, RecursionError):
            continue
        if isinstance(a, dict) and a and intera(a):
            fuori.append((m[1], a))
    return fuori


def intera(a) -> bool:
    """Niente puntini da riempire."""
    if isinstance(a, dict):
        return all(intera(v) for v in a.values())
    if isinstance(a, list):
        return bool(a) and all(intera(v) for v in a)
    return not (isinstance(a, str) and (_PUNTINI.search(a.strip()) or "«»" in a))


def segna(stato: dict, chiamate) -> None:
    """Le chiamate che il codice ha appena dato pronte all'AI: un testo suo, o gia' (strumento, argomenti)."""
    nuove = pronte(chiamate) if isinstance(chiamate, str) else [c for c in chiamate if intera(c[1])]
    tutte = stato.setdefault("date_pronte", [])
    for c in nuove:
        if c not in tutte:
            tutte.append(c)
    del tutte[:-20]


# ---- dove puo' stare quello che serve

def _radici(t) -> set[str]:
    return {p[:5] for p in re.findall(r"[^\W\d_]{4,}", liscio(str(t or "")[:4000])) if p not in lavoro_pc._PAROLE_COMUNI}


_CHIUSO = re.compile(r"\(chiuso\)\s*\Z")


def _menu_chiusi(stato: dict) -> list[str]:
    """«3. pulsante: Film (chiuso)»: i menu del sito che ha davanti, e che non ha aperto."""
    chi = stato.get("elenco_davanti")
    crude, gia = (stato.get("righe_pc") or {}).get(chi) or {}, stato.get("premuti") or ()
    return [v[1] for n, v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).items() if v[0] == "pulsante" and 2 < len(v[1]) <= 40 and _CHIUSO.search(crude.get(n) or "") and pc_pagina.corto(v[1]) not in gia]


def _posti(stato: dict, coi_menu: bool = False) -> list[tuple[str, dict, str, str]]:
    """[(strumento, argomenti, nome, di che menu)] di quello che non ha ancora aperto: schede, voci di menu, pulsanti che fanno vedere, le altre pagine del sito. coi_menu: anche i menu chiusi di un sito."""
    from . import fine_lavoro   # solo qui: si appoggia a questo
    dove, _pc, mano = stato.get("elenco_davanti") or ("", "", "")
    if dove == "browser":
        n = int(mano) if str(mano).isdigit() else 1
        return [] if (stato.get("moduli_a_meta") or {}).get(str(n)) else [("pc_browser_clicca", {"mano": n, "nome": v}, v, "") for v in [*fine_lavoro._non_guardate(stato), *(_menu_chiusi(stato) if coi_menu else ())]]
    if dove != "schermo":
        return []
    fuori = [("pc_clicca_elemento", {"nome": s}, s, "") for s in elenco_visto.schede_chiuse(stato)]
    gia = stato.get("premuti") or set()
    for suo, voci in non_trovato.dentro_ai_menu(stato).items():
        if not menu._DI_TUTTI.match(suo) and not menu._DI_OGNUNO.match(suo):
            fuori += [("pc_clicca_elemento", {"nome": f"{suo} > {v}"}, v, suo) for v in voci if pc_pagina.corto(v) not in gia]
    return fuori


def pagina_davanti(stato: dict) -> str:
    """Titolo e indirizzo dell'ultima pagina letta nel browser: «Biglietti - Museo del Faro» (https://…)."""
    m = next((m for t in reversed(stato.get("letti_pc") or ()) if (m := re.search(r"(?i)\bmano \d{1,2}: («[^»\n]{0,200}» \([^)\n]{0,400}\))", str(t)[:700]))), None)
    return m[1] if m else ""


_COL_NOME_SUO = re.compile(r"(?:(?:il|lo|la|the|das|der|die|le|el|o|a)\s{1,3}|l['’]\s?)[^\W\d_]{4,30}", _I)


def _e_la_prima(stato: dict, nome: str) -> bool:
    """«Il museo», nel sito «Museo del Faro»: e' la pagina iniziale, non un altro posto dove guardare (30/12/2026)."""
    return bool(_COL_NOME_SUO.fullmatch(nome.strip())) and _radici(nome) <= _radici(pagina_davanti(stato).split("» (")[0])


def dove_guardare(stato: dict, chiesto=None, coi_menu: bool = False) -> tuple[str, dict] | None:
    """La scheda, la voce di menu o la pagina che somiglia di piu' a quello che ha chiesto. None = non si capisce quale."""
    from . import dove_eravamo   # solo qui: si appoggia ad altre
    chiesto = str(chiesto if chiesto is not None else dove_eravamo._di_adesso(stato) if dove_eravamo.domanda_dopo(stato) else estranei.chiesto(stato))   # «e che orari fa?»: di quello di prima ha gia' avuto la risposta
    radici, da_mettere = _radici(_UN_SITO.sub(" ", chiesto[:4000])), bool(_METTERCI.search(chiesto))   # il nome del sito no: «museodelfaro.test» faceva aprire «Il museo», che e' la pagina iniziale (30/12/2026)
    posti = _posti(stato, coi_menu)
    # Una scheda fa vedere e basta; una voce di menu solo se lo dice il nome («Azzera tutti i contatori» no); un link di un sito se non dice di fare qualcosa.
    vedono = [p for p in posti if p[0] == "pc_browser_clicca" and voci_che_mostrano.biglietteria(p[2], dove=pagina_davanti(stato))
              or not _FA_QUALCOSA.match(p[2].strip()) and (voci_che_mostrano.mostra(p[2], p[3], chiesto) if p[3] else p[0] == "pc_clicca_elemento" or voci_che_mostrano.innocuo(p[2]) and not _e_la_prima(stato, p[2]))]
    una_persona = bool(_UNA_PERSONA.search(chiesto))
    punti = lambda p: len(_radici(p[2]) & radici) + len(_radici(p[3]) & radici) / 10 + (1 if una_persona and _DI_PERSONE.fullmatch(p[2].strip()) else 0) - min(len(_radici(p[2]) - radici), 9) / 1000  # noqa: E731 - a pari parole, la voce che non dice altro: «Cinema», e non «Cinema all'aperto»
    if vedono and punti(migliore := max(vedono, key=punti)) > .9:
        return migliore[:2]
    if da_mettere and not _c_e_gia(stato, chiesto) and (nuovi := [p for p in posti if _AGGIUNGE.match(p[2].strip())]) and punti(migliore := max(nuovi, key=punti)) > .9:   # «Nuova lettura...»: apre il modulo vuoto
        return migliore[:2]
    if len(vedono) == 1 and vedono[0][0] == "pc_clicca_elemento" and not (da_mettere and _modulo_davanti(stato)):
        return vedono[0][:2]
    return None


def _c_e_gia(stato: dict, chiesto: str) -> bool:
    """«Segna restituito l'ombrello verde»: e' gia' una riga dell'elenco, e «Nuovo oggetto trovato...» non c'entra (26/12/2026)."""
    from . import la_sua_riga   # solo qui: si appoggia a tante altre
    chi = stato.get("elenco_davanti")
    righe = {n: quello_giusto._celle(v[1]) for n, v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).items() if v[0] in ("riga", "voce di elenco", "voce") and "|" in v[1]}
    return len(righe) > 1 and not la_sua_riga._UNA_NUOVA.search(chiesto) and bool(la_sua_riga.una(righe, chiesto))


# «La scheda di Matteo Riva»: sta in «Bambini», non in «Menu della settimana» (26/12/2026: cercato quindici volte nella scheda delle presenze).
_UNA_PERSONA = re.compile(r"\b(?:signor[ae]?|sig\.(?:ra)?|dott\.?(?:ssa)?|di|per|a|con|la|il|mr\.?|mrs\.?|ms\.?|herr|frau|madame|monsieur|se[nñ]or[a]?|senhor[a]?)\s{1,3}[A-ZÀ-Þ][a-zà-ÿ'’]{2,20}\s[A-ZÀ-Þ][a-zà-ÿ'’]{2,20}\b|"
                          r"\b(?i:signora?|sig\.(?:ra)?|mrs?\.?|ms\.?|herr|frau|madame|monsieur|se[nñ]ora?|senhora?)\s{1,3}[A-ZÀ-Þ][a-zà-ÿ'’]{2,20}\b")
_DI_PERSONE = re.compile(r"(?i)(?:(?:elenco|lista|anagrafica|archivio|gestione|tutti)\s)?(?:(?:di|dei|degli|delle|gli|i|le)\s)?(?:bambin[ie]|clienti?|iscritt[ie]|soc[ie]|pazienti|alunn[ie]|alliev[ie]|student[ie]|studentesse|contatti|persone|dipendenti|ospiti|anagrafic\w*|rubrica|utenti|"
                         r"nominativi|inquilini|condomini|proprietari|tesserati|volontari|assistiti|fornitori|children|customers?|clients?|members?|patients?|students?|contacts?|people|employees|guests|kinder|kunden|mitglieder|patienten|sch[uü]ler|kontakte|g[aä]ste|"
                         r"enfants|membres|[eé]l[eè]ves|adh[eé]rents|ni[nñ]os|clientes|socios|pacientes|alumnos|contactos|crian[cç]as|alunos|contatos)")


def scheda_da_aprire(stato: dict) -> tuple[str, dict] | None:
    """Quella mai aperta della finestra dove puo' stare quello che cerca. Una scheda fa vedere e basta: la puo' aprire l'app. None = non si sa quale."""
    chi, chiuse = dove_guardare(stato), elenco_visto.schede_chiuse(stato)
    if chi and chi[0] == "pc_clicca_elemento" and chi[1].get("nome") in chiuse:
        return chi
    return ("pc_clicca_elemento", {"nome": chiuse[0]}) if len(chiuse) == 1 else None


def dove_sta_lui(stato: dict) -> tuple[str, dict] | None:
    """«La mamma di Matteo Riva…», davanti ci sono le presenze per classe, e la scheda «Bambini» e' chiusa: si apre quella. Un'AI ha portato davanti la finestra, poi Matteo l'ha cercato fra i file (27/12/2026)."""
    chi = dove_guardare(stato)
    if not chi or chi[0] != "pc_clicca_elemento" or chi[1].get("nome") not in elenco_visto.schede_chiuse(stato) or not _DI_PERSONE.fullmatch(str(chi[1]["nome"]).strip()) or not (m := _UNA_PERSONA.search(str(estranei.intera(stato) or "")[:6000])):
        return None
    return None if e_qui(stato, " ".join(re.findall(r"[A-ZÀ-Þ][a-zà-ÿ'’]{2,20}", m[0])[-2:])) else chi


def e_qui(stato: dict, chi) -> list[str]:
    """Le righe dell'elenco davanti dove c'e' scritto lui, anche al contrario: «Matteo Riva» e «3. Riva Matteo | 2A». Con «Bambini» gia' aperta e lui dentro, l'app apriva un'altra scheda per cercarlo (27/12/2026)."""
    parole = set(re.findall(r"[^\W\d_]{2,}", liscio(str(chi or "")[:120])))
    if len(parole) < 2:
        return []
    return [f"{n}. {v[0]}: {v[1]}" for n, v in ((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}).items() if v[0] in ("riga", "voce di elenco", "voce") and parole <= set(re.findall(r"[^\W\d_]{2,}", liscio(str(v[1])[:400])))]


def _modulo_davanti(stato: dict) -> bool:
    """Quello che ha davanti e' gia' un modulo da riempire: non serve cercarne un altro."""
    tipi = [v[0] for v in ((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}).values()]
    return sum(t in ("campo di testo", "area di testo", "menu a tendina") for t in tipi) >= 2 and "pulsante" in tipi


def detta(chi: tuple[str, dict] | None) -> str:
    return f"{chi[0]} {json.dumps(chi[1], ensure_ascii=False)}" if chi else ""


# ---- il primo sguardo

_APERTO = re.compile(r"\b(?:program\w*|gestionale|applicazion[ei]|app|software|finestr[ae]|schermat[ae]|window|application|fenster|programme?|logiciel|fen[eê]tre|ventana|aplicaci[oó]n|janela|aplicativo)\b|"
                     r"\b(?:gi[aà]['’]?|qui|che ho|l['’]ho|ce l['’]ho|quell[oa]|è|e['’]|sta) (?:\w+ )?apert[oa]\b|\b(?:already|is|it['’]s) open\b|\b(?:ist|schon) offen\b|\bd[eé]j[aà] ouvert\w*|\b(?:ya |est[aá] )abiert[oa]\b|\bj[aá] abert[oa]\b", _I)
_NON_LI = re.compile(r"\b(?:come si chiama|che|qual[ei]|quanti|what|which|welche[rs]?|quels?|quelles?|qu[eé]|qua[li]s?) (?:(?:il|la|lo|the|das|die|le|el|o|a) )?(?:programm|app\b|applica|finestr|windows?\b|fenster|logiciel|fen[eê]tre|ventana|janela)|\b(?:chiud|riavvi|spegn|whatsapp|telegram|installa|disinstalla|close|quit|restart|install|uninstall|schlie[sß]|ferme[rz]?|cierra|fecha)\w*", _I)


# «Guarda su altaquota.it», «prenota dal sito www.terme.it», «go to example.com»: non «scrivi a info@example.com», e nemmeno «che cos'e' example.com?».
_SU_UN_SITO = re.compile(r"(?:\b(?:su(?:l(?:l['’]|la)?)?|dal|nel|al|apri(?:mi)?|vai|entra|(?:sito|pagina)(?: web)?(?: di| del| è| e['’])?|on|to|at|from|open|visit|website|site|auf|bei|von|[oö]ffne|sur|ouvre|en|abre|em|no|na|(?:scaric|prend|copi)\w{1,6}\s[^.!?\n]{0,60}?\bda)\s+(?:(?:il|lo|la|the|die|der|das|le|el|o|mio|"
                         r"nostro|sito|site|website|web|pagina)\s+){0,3}[«\"“(]?|\A\W{0,3}|(?<=[.!?:;]\s))(?P<sito>" + lavoro_pc._INDIRIZZO.pattern.replace("(?i)", "") + ")", _I)
# «Quanto costa la frittura di trattoriafaro.test?»: solo in una domanda, e solo se non parla di carte sue («quant'era la fattura di lucefaro.test?»).
_DI_UN_SITO = re.compile(r"\bd[ia]\s+[«\"“(]?(?P<sito>" + lavoro_pc._INDIRIZZO.pattern.replace("(?i)", "") + ")", _I)
_CARTE_SUE = re.compile(r"\b(?:mi[oa]|miei|mie|nostr[oaie]|ho|abbiamo|e-?mail|mail|posta|messagg\w+|fattur\w+|bollett\w+|ricevut\w+|scontrin\w+|ordin[ei]|contratt\w+|estratto|movimenti|domini?o)\b", _I)


# «Mi e' arrivato un SMS che dice di andare su poste-….com, e' vero?», «mi hanno truffato su…», «e' sicuro comprare su…?»: si apriva da solo (rilettura del 29/12/2026). Un sito cosi' non si apre senza averci pensato.
# «Sono sicuro che…», «il seggiolino piu' sicuro», «mi hanno rubato la bici»: li' il sito non c'entra (30/12/2026).
_NON_CI_SI_FIDA = re.compile(r"\b(?:sms|phishing|smishing|spam|truff\w+|fregat\w+|raggir\w+|scam\w*|fraud\w*|frod\w+|sospett\w+|(?<!più )(?<!piu )(?<!meno )(?:affidabil\w+|attendibil\w+)|legittim\w+|serio\?|(?:mi|ci|si) fid(?!\w{1,6} di te\b)\w+|fidar\w+|"
                            r"(?:e|è|sara|sarà|sia|fosse)['’]? (?:(?:davvero|proprio|veramente|abbastanza|del tutto|una?|sito|negozio|posto|pagina) ){0,3}(?:sicur[oa](?! che\b)|fals[oa]|fint[oa]|bufala|legale)|(?:sono|siano) (?:siti )?sicur[ie]|(?:sito|negozio|pagina) (?:sicur|ver|fals|fint|seri)[oa]|"
                            r"non sono sicur[oa](?=\s{0,3}(?:[.,;:!?]|$))|rubat\w (?:\w+ ){0,3}(?:dati|soldi|euro|carta|conto|password|account|profilo|credenziali|identit\w+|codic\w+)|(?:dati|soldi|carta|conto|password|account|profilo) (?:\w+ ){0,3}rubat\w|clonat\w|virus|"
                            r"(?:mess|inserit|lasciat|dat|scritt|usat)\w (?:\w+ ){0,3}(?:carta|password|iban|pin|credenziali)|si (?:è|e['’]?) (?:bloccat|impallat|spent|riempit)\w|(?:conto|carta|account|profilo) (?:\w+ ){0,3}(?:bloccat|sospes|scadut)\w|"
                            r"(?:bloccat|sospes|scadut)\w (?:\w+ ){0,3}(?:conto|carta|account|profilo)|(?:vuole|vogliono) (?:\w+ ){0,3}(?:euro|soldi|dati|carta)|(?:ho|hai|ha|abbiamo) vinto|regalan\w+|invest(?:o|ire|iamo|iment[oi])|guadagnare|a (?:un|1|due|2|pochi) euro|safe|legit\w*|trust\w*|hacked|estafa\w*|fiable|arnaque\w*|betrug\w*|seri[oö]s|golpe|confi[aá]vel)\b", _I)
# Gliel'ha scritto o chiesto qualcuno, e c'e' qualcosa da perdere: «mi chiedono di entrare su…», «ho ricevuto un messaggio…». «Mi dici quanto costa», «ho ricevuto il pacco rotto» no (30/12/2026).
_GLIEL_HANNO_DETTO = re.compile(r"\b(?:(?:mi|ci|gli|le) (?:chied(?:e|ono|eva|evano)|dic(?:e (?:che|di)|ono|eva|evano)|scriv(?:e|ono)|(?:ha|hanno|è stat[oa]|e['’] stat[oa]) (?:appena )?(?:scritt|mandat|chiest|dett|inviat)\w|(?:e|è|sono)['’]? (?:appena )?arrivat\w|arriva(?:no)?)|(?:ho|abbiamo|ha) (?:appena )?ricevut\w|c['’]\s?(?:è|e['’]?) scritto|"
                                r"(?:got|received|telling me|told me|asks? me|asking me)|bekommen|erhalten|re[cç]u|recibido|recebi|m['’]a (?:dit|demand[eé])|me ha llegado)\b", _I)
_DA_PERDERE = re.compile(r"\b(?:di (?:andare|entrare|cliccare|pagare|accedere|registrar\w+|collegar\w+|scaricare|inserire|confermare|verificare|mettere|dare|mandare|installare|aggiornare|compilare|chiamare)|messaggi\w*|e-?mail|mail|link|notific\w+|avvis\w+|telefonat\w|chiamat\w|quest[oa]\s?[:«\"“]|"
                         r"paga(?:re|menti|mento)?|password|codic[ei]|carta|iban|pin|credenziali|(?:miei|suoi|i) dati|premi[oi]?|vint\w|vinc\w+|regal\w+|(?:s?blocca|sospes|scadut)\w*|messages?|text|call|go to|click|pay|nachricht\w*|courriel|mensaje|correo|mensagem|colis|paket)\b", _I)
_LO_CHIEDE = re.compile(r"\b(?:apr(?:i|imi|irmi|ire)|vai|vada|entra(?:re)?|guarda(?:mi|re|rmi|ci)?|cerca(?:mi|re|rmi|ci)?|trova(?:mi|re|rmi|ci)?|dimmi|dirmi|controlla(?:mi|re)?|leggi(?:mi)?|leggere|mostra(?:mi|re|rmi)?|confronta(?:mi|re)?|scarica(?:mi|re|rmi)?|compra(?:mi|re|rmi)?|ordina(?:mi|re|rmi)?|prenota(?:mi|re|rmi|ci)?|"
                        r"verifica(?:re)?|compila(?:mi|re)?|iscriv\w+|guidami|guidarmi|aiutami|aiutarmi|fammi|farmi|fai|fare|voglio|vorrei|vogliamo|vorremmo|devo|dobbiamo|dovrei|puoi|potresti|riesci|mi serv\w+|ci serv\w+|mi occorr\w+|accompagnami|portami|visita(?:re)?|consulta(?:re)?|usa(?:re)?|accedi|clicca|"
                        r"open|go|look|find|check|book|tell|show|read|search|get|compare|download|help|visit|use|need|want|order|buy|[oö]ffne|geh\w*|schau\w*|such\w*|lies|zeig\w*|pr[uü]f\w*|buch\w*|hilf|m[oö]chte|ouvre\w*|va|vas|allez|regarde\w*|cherche\w*|trouve\w*|lis|montre\w*|dis-moi|r[eé]serve\w*|aide\w*|"
                        r"abre\w*|ve|mira\w*|busca\w*|encuentra\w*|lee|muestra\w*|dime|reserva\w*|ayuda\w*|quiero|necesito|abra|veja|olhe|procure|procura|encontre|leia|mostre|diga|ajude|quero|preciso|"
                        r"(?:mi|ci) (?:dici|dica|diresti|sai dire|sapresti dire|fa(?:i|cci|resti|rebbe)? (?:vedere|sapere)|trovi|cerchi|guardi|controlli|leggi|apri|mostri|prenoti|scarichi|confronti|verifichi)|dammi|dacci|elenca(?:mi)?|riassumi(?:mi)?|volevo (?:sapere|vedere|capire))\b", _I)
# Una domanda lo chiede anche lei: «quanto costa la frittura su trattoriafaro.test?» finiva in «Non l'ho fatto» (30/12/2026). «Che cos'e' example.com?» e «chi ha fatto example.com?» no; e nemmeno una cosa da scrivere a qualcuno.
_LO_DOMANDA = re.compile(r"\b(?:quant[oaie]|quant['’]\s?[eè]|a che or[ae]|quando|qual[ei]?|qual['’]\s?[eè]|dove|dov['’]\s?[eè]|c['’]\s?(?:[eè]|era)|ci sono|(?:di )?che [^\W\d_]{2,20} (?:c['’]|ci|fa|fanno|ha|hanno|[eè]['’]?|sono|si|cost\w+|danno|serv\w+|vend\w+)|"
                         r"cosa (?:c['’]|ci|dic\w+|vend\w+|offr\w+|costa\w*|danno|serv\w+|fanno|hanno)|come (?:si|faccio|facciamo|posso|funzion\w+)|si p(?:uò|uo['’]?|ossono)|(?:è|e['’]?) vero che|"
                         r"how (?:much|many|long|late|do|can)|what time|what (?:are|does|size|price|is the)|when|where|which|(?:is|are) there|do they|can (?:i|you|we)|"
                         r"wie ?viele?|wie (?:teuer|lange|spät|kann)|was kostet|was kosten|wann|wo|welche[rsnm]?|gibt es|gibt['’]?s|combien|quel(?:le)?s?|quand|où|est-ce qu|y a[- ]t[- ]il|"
                         r"cu[aá]nt[oa]s?|cu[aá]l(?:es)?|cu[aá]ndo|d[oó]nde|a qu[eé] hora|qu[eé] (?:horarios?|precios?|d[ií]as)|hay|quais|qual|onde|a que horas|h[aá] (?:vagas?|lugar\w*|estacionamento))\b|"
                         r"\b(?:è|e['’]|sono) (?:apert|chius)[oaie]\b|\b(?:hanno|fanno|vendono|accettano|spediscono|consegnano|affittano)\b[^?\n]{0,160}\?", _I)
_PER_QUALCUNO = re.compile(r"\b(?:scriv(?:i|imi|igli|ile|ere|iamo)|mand(?:a|ami|agli|ale|are)|invi(?:a|ami|agli|ale|are)|rispond(?:i|igli|ile|ere)|inoltr\w+|d[iì]['’]? al?|digli|dille|chied(?:i|ere) (?:al?|alla|allo|ai|agli|alle)|chiedi(?:gli|le)|traduc\w+|correg\w+|riscriv\w+|"
                           r"write|send|translate|ask (?!me\b)\w+|schreib\w*|sende?|[uü]bersetz\w*|[eé]cris|envoie|traduis|escrib\w+|env[ií]a\w*|traduce|escreva|envie|traduza)\b", _I)
# «Scrivi all'albergo su booking.com: arriviamo alle 22»: si scrive li', e quel sito si apre (30/12/2026). Fra il verbo e «su» ci sta solo a chi: «scrivi a Fulvio che su booking.com…», «chiedi a Ines quanto costa su…» no.
_A_CHI = (r"(?:(?:ad?|al|allo|alla|ai|agli|alle|to|the|dem|der|den|das|au|aux|[àa]|ao|para)\s{1,3}(?:(?:the|la|le|los|las|el|o|os|as)\s{1,3})?|(?:all|[àa] l)['’]\s?)[^\s:.,;!?«»\"“”]{1,30}"
          r"(?:\s{1,3}(?!(?:che|se|e|o|ma|il|lo|la|i|gli|le|un[ao]?|due|tre|qualc\w+|qualche|quest\w+|quell\w+|quant\w*|quando|dove|come|cosa|qual\w*|perch\S*|su|that|if|and|or|but|an?|the|about|how|what|when|where|which|why|dass|ob|und|oder|wie|was|wann|wo|ein\w*|das|die|der|den|"
          r"que|qu['’]\S*|si|et|ou|mais|combien|quand|comment|une|des|y|pero|cu[aá]\w+|d[oó]nde|c[oó]mo|uma?|onde|on|auf|sur|en|no)\b|di\s{1,3}\S{2,20}(?:re|rlo|rla|rmi|rci)\b)[^\s:.,;!?«»\"“”]{1,30}){0,4}")
_LI = r"(?:su(?:l sito)?|dal sito|nel sito|tramite|attraverso|on|via|through|auf|[uü]ber|sur|en|no|pelo)(?: di| del)?\s{1,3}(?:" + lavoro_pc._INDIRIZZO.pattern.replace("(?i)", "") + ")"
_SCRIVERE = r"(?:scriv(?:i|iamo|ere)|mand(?:a|iamo|are)|invi(?:a|iamo|are)|rispond(?:i|iamo|ere)|chied(?:i|iamo|ere)|write|send|reply|schreib\w{0,4}|schick\w{0,2}|[eé]cri(?:s|vez|re)|envoie[rz]?|demande[rz]?|escrib(?:e|a|ir)|env[ií][ae]|pregunta|escrev[ea]|pergunt[ea])"
_SCRIVI_LI = re.compile(rf"\b{_SCRIVERE}\s{{1,3}}(?:(?:un[ao]?|an?|eine|une|uma?)\s{{1,3}}(?:messaggi\w|richiesta|domanda|message|question|nachricht|frage|mensaje|mensagem|pregunta|pergunta)\s{{1,3}})?(?:{_A_CHI}\s{{1,3}}{_LI}|{_LI}\s{{1,3}}(?:{_A_CHI}))"
                        rf"|\b(?:write|message|text|ask|schreib\w{{0,4}}|frag\w{{0,2}})\s{{1,3}}(?!(?:about|it|this|that|a|an|the|das|ein\w*|es)\b)[^\s:.,;!?«»\"“”]{{1,30}}\s{{1,3}}{_LI}|\b(?:message|text|ask|frag\w{{0,2}})\s{{1,3}}{_A_CHI}\s{{1,3}}{_LI}"
                        rf"|^\W{{0,3}}(?:jack\W{{1,3}})?{_LI}\W{{1,3}}{_SCRIVERE}\s{{1,3}}(?:{_A_CHI})", _I)
# «A che ora chiude il museo?»: non e' una finestra da chiudere (30/12/2026).
_A_CHE_ORA_CHIUDE = re.compile(r"\bchiud(?:e|ono|er[aà]|eranno|eva|evano)\b|\b(?:what time|when|wann|quelle heure|quand|qu[eé] hora|cu[aá]ndo|que horas|quando)\b[^.!?\n]{0,60}?\b(?:close[sd]?|schlie[sß]\w*|ferm(?:e|ent)|cierran?|fecham?)\b", _I)


def _si_fida(chiesto: str) -> bool:
    """Niente odore di truffa in quello che ha scritto: il sito che nomina si puo' aprire."""
    t = chiesto[:3000]
    return not (_NON_CI_SI_FIDA.search(t) or _GLIEL_HANNO_DETTO.search(t) and _DA_PERDERE.search(t) or truffe.truffa(chiesto))


def _vuole_quel_sito(chiesto: str) -> bool:
    t = chiesto[:3000]
    return bool(_LO_CHIEDE.search(t) or _SCRIVI_LI.search(t) or _LO_DOMANDA.search(t) and not _PER_QUALCUNO.search(t)) and _si_fida(chiesto)


def primo_sguardo(stato: dict) -> tuple[str, dict] | None:
    """La richiesta parla di un programma che ha gia' aperto, o di un sito, e si capisce quale: guardarlo e' il primo passo di qualunque risposta."""
    from . import dove_eravamo   # solo qui: si appoggia ad altre
    chiesto, dopo = estranei.chiesto(stato), dove_eravamo.domanda_dopo(stato)
    attivi = str(stato.get("nomi_attivi") or "")
    if stato.get("modo") == "piano" or not isinstance(chiesto, str) or _NON_LI.search(_A_CHE_ORA_CHIUDE.sub(" ", chiesto) if dopo or lavoro_pc._INDIRIZZO.search(chiesto) else chiesto):
        return None
    if "pc_file_leggi" in attivi and da_un_file.sul_computer(stato) and estranei.chiesto_da_lui(stato) == chiesto and (due := stesse_cartelle.chiamata(chiesto)):
        return "pc_file_leggi", due
    if not stato.get("sul_pc"):   # per cercare in un file non serve nessun programma: «mi serve il codice, l'avevo scritto in un file, non mi ricordo dove» (26/12/2026)
        parole = parole_vicine.da_cercare(chiesto) if "pc_file_leggi" in attivi and da_un_file.sul_computer(stato) else ""
        return ("pc_file_leggi", {"azione": "cerca", "cerca": parole}) if parole else None
    if "pc_finestre" not in attivi:
        return None
    if "pc_impostazioni" in attivi and (del_pc := questo_computer.chiamata(chiesto)):   # «come si chiama questo computer?»: si legge
        return del_pc
    if "pc_file_leggi" in attivi and (parole := parole_vicine.da_cercare(chiesto)):   # «non mi ricordo ne' come si chiama ne' dove l'ho messo»: si cerca con le parole sue, anche dentro ai documenti
        return "pc_file_leggi", {"azione": "cerca", "cerca": parole}
    if dopo and "pc_browser_apri" in attivi and not lavoro_pc._INDIRIZZO.search(str(estranei._richiesta(stato))):   # «e che orari fa?»: la pagina di quel posto e' gia' aperta (30/12/2026)
        return dove_eravamo.ancora_li(stato, dopo["pagina"][1], ("pc_browser_apri", {"url": dopo["pagina"][1]}))
    sue = chiesto if stato.get("richiesta_intera") else str(estranei.chiesto_da_lui(stato) or "")   # «Controllali prima di fidarti», sotto alla risposta di prima, l'aveva scritto l'app: non e' un dubbio suo
    siti = list(dict.fromkeys(m["sito"].rstrip(".,;:!?)") for m in _SU_UN_SITO.finditer(chiesto[:3000]))) or [m["sito"].rstrip(".,;:!?)") for m in _DI_UN_SITO.finditer(chiesto[:3000]) if _LO_DOMANDA.search(chiesto[:3000]) and not _CARTE_SUE.search(chiesto[:3000])][:1]
    if len(siti) == 1 and len({x.rstrip(".,;:!?)").lower() for x in lavoro_pc._INDIRIZZO.findall(chiesto[:3000])}) == 1 and "pc_browser_apri" in attivi and (stato.get("chieste_pc") or lavoro_pc.e_uso(chiesto)) and _vuole_quel_sito(sue if lavoro_pc._INDIRIZZO.search(sue) else chiesto):
        if not stato.get("richiesta_intera") and not lavoro_pc._INDIRIZZO.search(str(estranei._richiesta(stato))):   # il sito l'aveva detto nella richiesta di prima: «sì, invialo», «grazie»
            if dove_eravamo.ha_finito(stato):
                return None
            if li := dove_eravamo.ancora_li(stato, siti[0], ("pc_browser_apri", {"cosa": siti[0]})):
                return li
        return "pc_browser_apri", {"cosa": siti[0]}
    aperte = [str(f).lstrip("» ").strip() for f in stato.get("aperte_adesso") or stato.get("aperte_prima") or () if str(f).strip()]
    if not aperte or not (stato.get("chieste_pc") or lavoro_pc.e_uso(chiesto)):
        return None
    fai = pronte(lavoro_pc.primo_passo(chiesto, aperte, stato.get("programma_nominato") or "", stato.get("fogli_visti")))
    if len(fai) != 1 or fai[0][0] != "pc_finestre" or not (quale := fai[0][1].get("porta_davanti")) or not _APERTO.search(chiesto):
        return None
    radici = _radici(chiesto) | {p[:4] for p in re.findall(r"[^\W\d_]{4}", liscio(chiesto))}
    punti = {f: len({p for p in re.findall(r"[^\W\d_]{4,}", liscio(f)) if p[:5] in radici}) for f in aperte}
    return fai[0] if punti.get(quale, 0) >= 1 and all(p < punti[quale] for f, p in punti.items() if f != quale) else None


VICOLI = 2   # quante volte, in una richiesta
_UN_SITO = re.compile(r"(?<![\w.@])(?:https?://)?(?:[\w-]{1,63}\.){1,4}[a-z]{2,12}\b(?:/\S{0,300})?", _I)


def fuori_dal_vicolo(stato: dict) -> tuple[str, dict] | None:
    """In questa pagina l'AI rifa' gesti che non servono (giri_a_vuoto.rifiutata): il passo dopo lo fa l'app. Prima la voce che somiglia a quello che ha chiesto l'utente, anche di un menu chiuso; se no la pagina iniziale di quel sito, che toglie di
    mezzo il riquadro della ricerca (30/12/2026: «milano» scritto venti volte, e «Cinema» era li' sotto). None = non sta girando a vuoto, o non si sa dove andare: resta a lei."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    if stato.get("rifiutate", 0) < 2 or stato.get("usciti_dal_vicolo", 0) >= VICOLI or chi[0] != "browser" or (stato.get("moduli_a_meta") or {}).get(str(chi[2])):   # con un modulo riempito a meta' davanti non si va da nessuna parte
        return None
    from . import fino_ai_risultati   # solo qui: si appoggia ad altre
    attivi, gia, mano = str(stato.get("nomi_attivi") or ""), stato.get("premuti") or (), int(chi[2]) if str(chi[2]).isdigit() else 1
    qui = str((stato.get("dove_pc") or {}).get(chi) or "")
    casa = re.match(r"https?://(?:www\.)?([^/?#\s]+)", qui, _I)
    fai = dove_guardare(stato, _UN_SITO.sub(" ", str(estranei.chiesto(stato) or "")[:4000]), coi_menu=True)   # «su ucicinemas.it» non vuol dire la voce «UCI Cinemas»
    if fai and (fai[0] not in attivi or fai in (stato.get("fatte_dall_app") or ()) or pc_pagina.corto(str(fai[1].get("nome") or "")) in gia):
        fai = None
    coperta = any("(Davanti c'e' «" in str(e)[:2000] for _n, _a, e in (stato.get("fatti_pc") or ())[-4:])   # il riquadro della ricerca, senza che l'indirizzo cambi
    if not fai and casa and (coperta or qui.rstrip("/") != casa[0]) and "pc_browser_apri" in attivi:
        fai = "pc_browser_apri", {"url": casa[0] + "/", "mano": mano, "spiegazione": "Torno alla pagina iniziale"}
    if not fai:
        return None
    stato["usciti_dal_vicolo"], stato["rifiutate"] = stato.get("usciti_dal_vicolo", 0) + 1, 0
    muta = fino_ai_risultati.segna_muta(stato, casa[1].lower()) if casa else ""
    stato["nota_dopo"] = (f"(Controllo automatico di Jack, non dell'utente) Stavi rifacendo un gesto che non serve{f': la ricerca di questo sito per «{muta}» non risponde' if muta else ''}. Il passo dopo l'ha fatto l'app, e qui sopra c'e' la pagina com'e' adesso. "
                          f"L'utente vuole: «{' '.join(str(estranei.intera(stato) or '').split())[:300]}». Vai avanti da qui, dalle voci di questa pagina: apri quella giusta con pc_browser_clicca, e leggila. Se la risposta e' gia' qui sopra, dalla.")
    return fai


def no_ai_cookie(stato: dict) -> tuple[str, dict] | None:
    """Risposto di no, certi siti ne aprono un altro sopra: «ACCETTA COOKIE STRETTAMENTE NECESSARI», «ACCETTA TUTTI I COOKIE». Finche' e' li' il resto della pagina non si tocca, e un'AI vera s'e' fermata ai titoli dei film
    (comingsoon.it, computer vero, 31/12/2026). Si risponde di no anche a quello, una volta per pagina. None = non c'e', o dei cookie ha parlato lui."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    if chi[0] != "browser" or "pc_browser_clicca" not in str(stato.get("nomi_attivi") or "") or "cookie" in str(estranei.intera(stato) or "").lower():
        return None
    primi = [(n, str(v[1]).strip()) for n, v in sorted(((stato.get("elenchi_pc") or {}).get(chi) or {}).items(), key=lambda x: int(x[0]))[:8] if v[0] in ("pulsante", "link")]
    no = next(((n, nome) for n, nome in primi if avvisi._COOKIE_NO.match(nome) and avvisi._SOLO_NECESSARI.search(nome)), None)
    segno = re.sub(r"[?#].*", "", str((stato.get("dove_pc") or {}).get(chi) or ""))
    if not no or segno in stato.setdefault("no_ai_cookie", set()) or not any(nome != no[1] and avvisi._ACCETTA.search(nome) for _n, nome in primi):
        return None
    stato["no_ai_cookie"].add(segno)
    return "pc_browser_clicca", {"mano": int(chi[2]) if str(chi[2]).isdigit() else 1, "numero": no[0], "nome": no[1], "spiegazione": "Dico di no ai cookie"}


def subito(stato: dict) -> tuple[str, dict] | None:
    """Quello che va guardato adesso, e non c'e' da pensarci: le pagine di un elenco, i documenti di una cartella, il foglio dove vanno i conti."""
    if not _si_puo(stato):
        return None
    if (altrove := stato.pop("cerca_altrove", None)) and altrove[0] in str(stato.get("nomi_attivi") or "") and altrove not in stato.setdefault("fatte_dall_app", []):   # il sito non fa entrare Jack (lo_fa_jack.muro): la stessa cosa si cerca subito, prima di ridare la parola all'AI
        return altrove
    if fai := no_ai_cookie(stato):
        return fai
    from . import dove_eravamo, nella_sua_citta   # solo qui: si appoggiano a questo
    if fai := dove_eravamo.non_c_e_piu(stato) or _comincia_la_tappa(stato) or fuori_dal_vicolo(stato):
        return fai
    if (fai := nella_sua_citta.adesso(stato)) and fai not in stato.setdefault("fatte_dall_app", []):   # «quali danno a Milano?», e l'elenco dei cinema e' li' davanti (30/12/2026)
        return fai
    if _tocca_adesso(stato, ("pc_file_cambia", {"azione": "sposta"})) and (divisi := divisa_dall_app.adesso(stato)):   # la cartella e' gia' divisa, e quelli sicuri si spostano adesso: messaggio() li prende tutti da qui (26/12/2026)
        stato["da_fare_lei"], stato["divisi_adesso"] = [*(c for c in stato.get("da_fare_lei") or [] if not _sposta(c)), *divisi], divisi
        return divisi[0]
    from . import gia_in_elenco, nomi_da_dentro, pezzi_per_prezzo   # solo qui: si appoggiano a questo
    if "pc_passi" in str(stato.get("nomi_attivi") or "") and (ritocca := gia_in_elenco.adesso(stato)):
        return ritocca
    if "pc_passi" in str(stato.get("nomi_attivi") or "") and (stato.get("elenco_davanti") or ("",))[0] == "browser":
        from . import modulo_vuoto   # solo qui: si appoggia a questo
        if scelti := modulo_vuoto.in_tre_e_avanti(stato):
            return scelti
    if stato.get("fila_di_ognuno"):   # il modulo di piu' persone, vuoto, e l'utente ha detto tutto di tutti (27/12/2026)
        from . import piu_persone
        return piu_persone.adesso(stato)
    if _tocca_adesso(stato, ("pc_file_cambia", {"azione": "rinomina"})) and (nomi := nomi_da_dentro.adesso(stato)):   # letti i documenti, i nomi li ha gia' composti l'app: li mette adesso (27/12/2026)
        return nomi
    fai = _pagine_dell_elenco(stato) or _i_documenti(stato) or _il_foglio(stato) or pezzi_per_prezzo.da_leggere(stato, estranei.chiesto(stato))
    return None if not fai or fai in stato.setdefault("fatte_dall_app", []) else fai


def _comincia_la_tappa(stato: dict) -> tuple[str, dict] | None:
    """Una tappa nuova si fa in un altro programma, o su un altro sito: averlo davanti e' il suo primo passo, come all'inizio di una richiesta."""
    t = stato.get("tappe") or {}
    if not t.get("ora") or stato.get("tappa_guardata") == t["ora"] or stato.get("quaderno") and stato["quaderno"].passi:
        return None
    stato["tappa_guardata"] = t["ora"]
    fai = primo_sguardo(stato)
    davanti = liscio(str((t.get("vista") or ("", ""))[1]).partition("\n")[0])   # l'ultima finestra vista: se e' gia' lei, il suo elenco l'AI ce l'ha
    return None if not fai or liscio(str(fai[1].get("porta_davanti") or fai[1].get("cosa") or "")) in davanti else fai


_DENTRO = re.compile(r"\b(?:compil\w+|riemp\w+|somm\w+|total[ei]|quant[ioae]|riassu\w+|leg+[aeig]\w*|dimmi|tabella|confront\w+|controll\w+|torna(?:no)?|verific\w+|tradu\w+|trascriv\w+|calcol\w+|ricav\w+|scad\w+|qual[ei]?|chi|mett\w+|inseri\w+|"
                     r"registr\w+|fill|sum|total|how (?:much|many)|summar\w+|read|tell me|compare|check|translate|enter|ausf[uü]ll\w*|summ\w*|zusammen\w*|lies|sag mir|vergleich\w*|rempli\w*|somme|r[eé]sum\w*|lis|dis-moi|compar\w*|"
                     r"rellen\w*|suma\w*|resum\w*|lee|dime|preench\w*|som[ae]\w*|leia|diga)\b", _I)
_AI_FILE = re.compile(r"\b(?:rinomin|spost|comprim|zip|copia(?:mi|li|le)?\b|cancell|elimin|cestin|raggrupp|smist|separ|svuot|renam|move\b|compress|delete|umbenenn|verschieb|l[oö]sch|renomm|d[eé]plac|supprim|renombr|muev|mover|borra|"
                      r"renome|apag)\w*|\b(?:quant[ie]|che|quali|how many|which) (?:file|document|cartell|pdf|foto|folder)", _I)
_SI_LEGGE = re.compile(r"(?i)^(?!~\$).*\.(?:pdf|docx?|odt|rtf|txt|md|csv|xlsx?|ods|eml)$")
_CASA = ("Desktop", "Documenti", "Download", "Immagini", "Musica", "Video")
LETTI_SUBITO = 12


def _i_documenti(stato: dict) -> tuple[str, dict] | None:
    """Ha appena visto che cosa c'e' nella cartella di cui parla l'utente, e la risposta sta scritta dentro a quei documenti: si leggono tutti, in una chiamata."""
    fatti, chiesto = stato.get("fatti_pc") or (), estranei.chiesto(stato)
    if not fatti or fatti[-1][0] != "pc_file_leggi" or not isinstance(chiesto, str) or _AI_FILE.search(chiesto) or not _DENTRO.search(chiesto):
        return None
    cartella, file = nomi_da_esempio.nell_elenco((stato.get("letti_pc") or [""])[-1])
    gia = {re.split(r"[\\/]", str(d))[-1].lower() for d in stato.get("documenti_letti") or ()}
    buoni = [f for f in file if _SI_LEGGE.match(f)]
    ultima = re.split(r"[\\/]", cartella.rstrip("/"))[-1]
    if ultima in _CASA:   # li' c'e' di tutto: solo quelli che hanno nel nome una parola sua («giro contatori.pdf»)
        sue = _radici(chiesto)
        buoni = [f for f in buoni if _radici(f.rpartition(".")[0]) & sue]
        if len(buoni) > 3:
            return None
    elif not ultima or liscio(ultima) not in liscio(chiesto):
        return None
    da_leggere = [f for f in buoni if f.lower() not in gia]
    return ("pc_file_leggi", {"azione": "leggi", "cartella": cartella, "file": da_leggere}) if 1 <= len(da_leggere) <= LETTI_SUBITO else None


def _il_foglio(stato: dict) -> tuple[str, dict] | None:
    """I documenti sono letti e i conti sono fatti: manca il foglio dell'utente, per dire che cosa non torna e che numeri ci vanno (per_codice.py)."""
    from . import per_codice, somme   # solo qui: si appoggiano a questo
    visti, chiesto = list(stato.get("fogli_visti") or {}), estranei.chiesto(stato)
    gia = {re.split(r"[\\/]", str(d))[-1].lower() for d in stato.get("documenti_letti") or ()}
    if len(gia) < 2 or not 1 <= len(visti) <= 2 or not isinstance(chiesto, str) or not somme.vuole(chiesto):
        return None
    da_leggere = [f for f in visti if re.split(r"[\\/]", str(f))[-1].lower() not in gia]
    if not da_leggere:
        return None
    uniche, _copie, mancano = per_codice._gruppo(stato)
    return ("pc_file_leggi", {"azione": "leggi", "file": da_leggere}) if len(uniche) >= 2 and not mancano else None


def _pagine_dell_elenco(stato: dict) -> tuple[str, dict] | None:
    """Ha appena davanti l'elenco di quello che l'utente vuole vedere tutto («i prezzi di tutti i parcheggi»): lo si legge in una volta, senza richiederlo all'AI a ogni pagina."""
    from . import per_ognuno   # solo qui: si appoggia a questo
    visto, (dove, _pc, mano) = stato.get("elenco_di_voci") or {}, stato.get("elenco_davanti") or ("", "", "")
    if not visto or dove != "browser" or stato.get("ognuno_letti") or per_ognuno.NOME not in str(stato.get("nomi_attivi") or "") or str(visto["mano"]) != str(mano or 1):
        return None
    nomi, chiesto = visto["nomi"], f"{estranei.chiesto(stato)}"
    if not 3 <= len(nomi) <= LETTE_SUBITO or _FA_QUALCOSA.match(visto.get("uguali") or nomi[0]) or not per_ognuno._TUTTI.search(chiesto[:3000]) or (stato.get("dove_pc") or {}).get(stato.get("elenco_davanti")) != visto["pagina"]:
        return None
    suo, solo = _di_quello_che_vuole(stato, visto, chiesto)
    if not suo:
        return None
    fai = (per_ognuno.NOME, {"dove": "browser", "mano": visto["mano"], "fai": "leggi", "al_massimo": LETTE_SUBITO, **({"solo": solo} if solo else {})})
    return None if sum(pc_pagina.corto(n) in (stato.get("premuti") or ()) or n in (stato.get("pagine_voci") or {}) for n in nomi) * 2 > len(nomi) else fai


_CONTANDO_TUTTO = re.compile(r"\b(?:contand\w+|calcoland\w+|mettend\w+ (?:dentro|insieme)|compres[oaie]|inclus[oaie]|spedizion\w+|proprio tutt[oi]|in tutto|total[ei]|alla fine|includ\w+|altogether|in total|shipping|insgesamt|versand|inklusive|en tout|livraison|en total|envio|ao todo)\b", _I)
_NON_E_LA_COSA = frozenset("tutti tutte tutto ogni ognuno ognuna ciascuno guarda dimmi quale quali quello quella costa costare meno sito pagina scheda schede elenco lista tabella excel desktop sabato domenica anno prossimo prossima mese "
                           "settimana giorno prezzo prezzi soldi euro facciamo vorremmo voglio serve sono siamo fare all each every which cheapest".split())


def _di_quello_che_vuole(stato: dict, visto: dict, chiesto: str) -> tuple[bool, str]:
    """(l'elenco e' di quello che ha chiesto l'utente, la parola che divide le sue dalle altre). «Tutti i licei», e nell'elenco ci sono anche gli istituti tecnici: solo «Liceo …». «Un furgone», e i link si
    chiamano «Vedi Mulo», «Vedi Bue» nella pagina «I nostri furgoni» (25/12/2026: ne ha aperto uno, e gli altri indirizzi se li e' inventati)."""
    from . import per_ognuno   # solo qui: si appoggia a questo
    nomi, parole = visto["nomi"], {p for p in re.findall(r"[^\W\d_]{4,}", liscio(chiesto[:3000])) if p not in _NON_E_LA_COSA}
    chiavi = {per_ognuno._chiave(n) for n in nomi}
    if len(chiavi) == 1 and (chiave := next(iter(chiavi))) and chiave not in per_ognuno._MOSTRA:
        return any(quello_giusto.stessa_cosa(chiave, p) for p in parole), ""
    prime = [per_ognuno._prima_parola(n) for n in nomi]
    suoi = next((k for k in dict.fromkeys(prime) if prime.count(k) >= 2 and any(quello_giusto.stessa_cosa(k, p) for p in parole)), "")
    if suoi:
        return True, suoi if len(set(prime)) > 1 else ""
    if not visto.get("uguali") and not visto.get("mostrano") or visto.get("col_prezzo") and not _CONTANDO_TUTTO.search(chiesto[:3000]):   # il prezzo e' gia' nell'elenco, e non chiede altro
        return False, ""
    pagina = liscio(f"{(stato.get('titoli_pc') or [''])[-1]} {visto['pagina'].split('//')[-1]} {visto.get('si_legge') or ''}")
    della_pagina = {p for p in re.findall(r"[^\W\d_]{5,}", pagina[:900])}
    return any(len(p) >= 5 and any(quello_giusto.stessa_cosa(p, q) for q in della_pagina) for p in parole), ""


# ---- il passo che non fa

def _a_meta(stato: dict, a: dict) -> bool:
    """«Aumenta tutto del 5 per cento», e ne ha scritto uno su quattro: quelli scritti sono uguali a questi, e gli altri mancano (ricontrollo dell'1/1/2027)."""
    if a.get("che") != "compila" or not isinstance(a.get("righe"), list) or not (scritti := stato.get("numeri_scritti")):
        return False
    si = no = 0
    for r in a["righe"][:2000]:
        if not isinstance(r, dict):
            return False
        suo = next((scritti[n] for v in r.values() if isinstance(v, str) and (n := liscio(v).strip()) in scritti), {})
        for k, v in r.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                if (c := suo.get(liscio(str(k)).strip())) is None:
                    no += 1
                elif abs(c - v) > 0.006:   # lei ne ha scritto un altro: il suo conto puo' essere quello giusto
                    return False
                else:
                    si += 1
    return bool(si and no)


def _gia_fatta(stato: dict, nome: str, a: dict) -> bool:
    """L'ha gia' fatta lei, magari con parole un po' diverse: lo stesso campo, lo stesso file. Rifarla aggiungerebbe le righe due volte."""
    if stato.get("quaderno") and stato["quaderno"].gia_fallito(nome, a):
        return True
    if nome == "pc_passi" and (messa := da_riga_a_campi.gia_messa(stato, a)) is not None:   # una riga degli appunti: conta se e' nel programma, comunque ce l'abbia messa
        return messa
    if (fatto := un_file_per_riga.fatta(stato, nome, a)) is not None:   # il file di una riga dell'elenco: «Vento» non e' «Il vento»
        return fatto
    detti = {k: v for k, v in a.items() if k not in ("pc", "spiegazione", "mi_aspetto", "mano", "numero", "sostituisci") and v not in ("", None, [], False)}
    file = [re.split(r"[\\/]", str(f))[-1].lower() for f in (a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]) if f]
    for n, x, e in (*(stato.get("fatti_prima") or ()), *(stato.get("fatti_pc") or ())):   # fatti_prima: le tappe gia' chiuse
        if n != nome or re.match(r"\s*(?:Errore|NON )", str(e)):
            continue
        fatto = str(x).lower()
        if nome in ("pc_browser_scrivi", "pc_scrivi_testo"):
            if json.dumps(a.get("nome"), ensure_ascii=False).lower() in fatto:
                return True
        elif nome in ("pc_foglio", "pc_file_cambia") and not (nome == "pc_foglio" and '"guarda"' in fatto):
            if not file or any(f in fatto for f in file):
                return not (nome == "pc_foglio" and _a_meta(stato, a))
        elif json.dumps(detti, ensure_ascii=False, default=str).lower()[:300].rstrip("}") in fatto:
            return True
    return False


def _si_puo(stato: dict) -> bool:
    return bool(stato.get("sul_pc")) and not (stato.get("schermo_fermato") or stato.get("detto_no")) and stato.get("modo") != "piano" and stato.get("dall_app", 0) < MASSIMO


def _innocua(c: tuple[str, dict]) -> bool:
    """Cambia solo quello che ha chiesto l'utente, e si puo' rimettere com'era: niente cestino, niente che sostituisce un file, niente che parte verso qualcuno."""
    nome, a = c
    return nome in _CAMBIANO and not (nome == "pc_file_cambia" and (a.get("azione") in ("cestina", "annulla", "stampa") or a.get("sostituisci")) or a.get("manda_a") or a.get("invio") or a.get("che") == "togli")


def promessa(stato: dict, chiamate, vista: bool = False, righe: bool = False) -> None:
    """Le chiamate che cambiano qualcosa, scritte dal codice con le parole dell'utente, e date all'AI: se risponde senza averle fatte, le fa l'app.
    vista: il foglio e' stato riletto adesso, e quel valore non c'e' (anche se in quel foglio l'AI ha gia' scritto dell'altro).
    righe: righe degli appunti dell'utente, coi campi del modulo gia' riempiti (da_riga_a_campi.py)."""
    prima = len(stato.get("date_pronte") or [])
    segna(stato, chiamate)
    da_fare = stato.setdefault("da_fare_lei", [])
    da_fare += [c for c in (stato.get("date_pronte") or [])[min(prima, 20):] or (pronte(chiamate) if isinstance(chiamate, str) else chiamate) if (_innocua(c) or righe and c[0] == "pc_passi") and intera(c[1]) and c not in da_fare]
    if vista:
        stato["manca_di_sicuro"] = pronte(chiamate) if isinstance(chiamate, str) else list(chiamate)


# «Dimmelo solo, l'Excel non toccarlo», «la classifica non aggiornarla, la scrivo io dopo» (2/1/2027: l'app scriveva lo stesso). «Non toccare le ricette» parla d'altro.
_NON_SCRIVERE = re.compile(r"\b(?:non|senza|don'?t|do not|without)\s(?:(?:me|te|ci|mi|lo|la|li|le|devi|voglio che|serve che|c'e' bisogno (?:di|che)|importa|ancora|adesso|ora|per ora)\s){0,3}"
                           r"(?:tocc|scriv|aggiorn|compil|modific|cambi|riemp|complet|sistem|salv|touch|writ|updat|chang)(?:\w{0,4}(?:l[oaie]|ci)\b|\w{0,4}\s(?:(?:niente|nulla|anything|it)\b|"
                           r"(?:il\s|lo\s|la\s|l'|nel\s|nella\s|nell'|sul\s|sulla\s|sull'|the\s|my\s)(?:mi[oa]\s|tu[oa]\s)?(?:fogli|excel|tabell|classific|list|elenc|file|document|sheet|table)))"
                           r"|\bnon\s(?:(?:me|ce|mi)\s)?l[oaie]\s(?:tocc|scriv|aggiorn|compil|modific|cambi|riemp)(?:are|ere|ire)\b"
                           r"|\b(?:ce |me )?l[oaie]\s(?:scriv|faccio|faro|compil|aggiorn|mett|riemp|segn|sistem)\w{0,4}\s(?:poi\s|dopo\s)?(?:io|noi)\b|\b(?:dimmelo|dimmela|dimmi)\s(?:e basta|soltanto|solo|solamente)\b|\bsolo (?:dimm|guard)\w{1,4}\b", re.IGNORECASE)


def non_vuole_che_scriva(chiesto) -> bool:
    """Ha detto di non scrivere nel suo foglio: le caselle gia' pronte non si scrivono da sole."""
    return bool(_NON_SCRIVERE.search(" ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split())))


def rifatta(stato: dict, chi: str, chiamate: list) -> None:
    """Un conto rifatto con un documento in piu' (le schede lette dopo le ricette, 2/1/2027): le chiamate pronte di prima, fatte a meta', vanno via e restano queste."""
    prima = stato.setdefault("pronte_di", {}).get(chi) or []
    for dove in ("date_pronte", "da_fare_lei"):
        if isinstance(stato.get(dove), list):
            stato[dove] = [c for c in stato[dove] if not any(tuple(c) == tuple(p) for p in prima)]
    stato["pronte_di"][chi] = list(chiamate)
    if chiamate:
        promessa(stato, chiamate)


def a_posto(stato: dict, nome: str, file) -> None:
    """Quel foglio e' stato riletto adesso: le chiamate promesse prima, su di lui, non valgono piu'. Quelle che servono ancora si promettono di nuovo."""
    corto = lambda f: re.split(r"[\\/]", str(f if isinstance(f, str) else next(iter(f or []), "") if isinstance(f, (list, tuple)) else ""))[-1].lower()  # noqa: E731
    for dove in ("da_fare_lei", "manca_di_sicuro"):
        if stato.get(dove):
            stato[dove] = [c for c in stato[dove] if c[0] != nome or c[1].get("che") != "scrivi" or corto(c[1].get("file")) != corto(file)]


def da_cercare_adesso(stato: dict) -> tuple[str, dict] | None:
    """«Quale marca preferisci?», e non aveva cercato niente (lo_fa_jack._prima_cerca): la ricerca la fa l'app, anche in chat."""
    fai = stato.pop("cerca_adesso", None)
    if not fai or stato.get("detto_no") or stato.get("modo") == "piano" or fai[0] not in str(stato.get("nomi_attivi") or "") or stato.get("dall_app", 0) >= MASSIMO:
        return None
    from . import cerca_bene, giorno_giusto, lo_fa_jack   # qui: usano gia' questo file
    stato["resta_ancora"] = lo_fa_jack.HA_CERCATO_L_APP.format(chiesto=lo_fa_jack._detto(stato), oggi=giorno_giusto.dice(cerca_bene.oggi_da_lui())) + (lo_fa_jack.LA_PROSSIMA if stato.get("e_la_prossima") else "")
    return fai


def nota_dopo(stato: dict) -> str:
    """Quello che l'AI legge sotto al passo fatto dall'app."""
    return FATTO_DALL_APP + (f" Resta ancora questo. {altro}" if (altro := stato.pop("resta_ancora", "")) else "")


def _nominato_adesso(stato: dict, c: tuple[str, dict]) -> bool:
    """«Comincia da qui: pc_browser_apri con {"cosa": "trattoriafaro.test"}»: il sito l'ha detto lui, e aprirlo e' guardare. Dopo due risposte a vuoto, con quella chiamata gia' scritta, restava «Non l'ho fatto» (30/12/2026)."""
    quale, adesso = str(c[1].get("cosa") or c[1].get("url") or "") if c[0] == "pc_browser_apri" else "", str(estranei._richiesta(stato) or "")
    return (bool(quale) and quale in {x.rstrip(".,;:!?)") for x in lavoro_pc._INDIRIZZO.findall(adesso[:3000])} and _si_fida(adesso) and not _PER_QUALCUNO.search(adesso[:3000])
            and not any(str(f[0]).startswith("pc_browser_") for f in stato.get("fatti_pc") or ()))


# «I prezzi nuovi sono questi. Li scrivo nel file?»: l'ha gia' chiesto, e i numeri li ha contati il programma (1/1/2027)
_CHIEDE_SE_FARLO = re.compile(r"\b(?:scriv|aggiorn|mett|salv|applic|proced|inser|modific|cambi|riport|facci|write|update|apply|save|proceed)\w{0,8}\b[^?\n]{0,100}\?", _I)


def chiamata(stato: dict, nota, risposta=None) -> tuple[str, dict] | None:
    """Sta per chiudere: il passo che l'app puo' fare adesso al posto suo. nota: che cosa manca, detto dai controlli ("" = niente). None = si dice a lei, o la risposta va bene."""
    if nota and stato.get("cerca_adesso") and (fai := da_cercare_adesso(stato)):
        return fai
    if not _si_puo(stato):
        return None
    from . import domanda_aperta   # solo qui: si appoggia a tante altre
    if fai := domanda_aperta.premi(stato):
        return fai
    attivi, gia = str(stato.get("nomi_attivi") or ""), stato.setdefault("fatte_dall_app", [])
    va = lambda c: c[0] in attivi and c not in gia and (c in (stato.get("manca_di_sicuro") or ()) or not _gia_fatta(stato, *c))  # noqa: E731
    for c in pronte(nota):
        if (c[0] in _GUARDANO or c == stato.get("da_guardare") or c[0] == "pc_ognuno" and c[1].get("fai") == "leggi" or _nominato_adesso(stato, c)) and va(c):
            return c
    if isinstance(risposta, str) and _CHIEDE_SE_FARLO.search(risposta[-1500:]) and risposta.count("?") <= 2 and (c := next((c for c in stato.get("gia_chieste") or () if va(c) and _tocca_adesso(stato, c)), None)):
        return c
    if isinstance(risposta, str) and (c := next((c for c in stato.get("da_fare_comunque") or () if va(c) and _tocca_adesso(stato, c)), None)):   # i documenti dal modello: la domanda su uno non ferma gli altri (da_modello.py, 1/1/2027)
        return c
    if isinstance(risposta, str) and azioni_pc.domanda_vera(risposta):   # chiede una cosa vera all'utente: aspetta lui
        return None
    from . import mai_salvato   # solo qui: si appoggia a tante altre
    if stato.get("salvati_dall_app", 0) < 4 and (c := mai_salvato.premilo(stato, risposta, estranei.intera(stato), not nota and "mai salvato" in (stato.get("rimandato") or ()))) and c[0] in attivi:
        stato["salvati_dall_app"] = stato.get("salvati_dall_app", 0) + 1
        return c
    from . import ultimo_clic
    if stato.get("salvati_dall_app", 0) < 4 and (c := ultimo_clic.premilo(stato, risposta, estranei.intera(stato), not nota and "ultimo clic" in (stato.get("rimandato") or ()))) and c[0] in attivi and c not in gia:
        stato["salvati_dall_app"] = stato.get("salvati_dall_app", 0) + 1
        return c
    return next((c for c in stato.get("da_fare_lei") or [] if va(c) and _tocca_adesso(stato, c)), None)


def _tocca_adesso(stato: dict, c: tuple[str, dict]) -> bool:
    """In un lavoro a tappe il cambiamento e' della tappa che lo chiede: «leggi le bolle, fai una copia del foglio, poi riempilo» non lo riempie prima della copia."""
    t, (nome, a) = stato.get("tappe"), c
    if not t or t["ora"] >= len(t["tutte"]):
        return True
    chiesto = estranei.chiesto(stato)
    return pronti_fogli.l_ha_chiesto(a.get("che"), chiesto) if nome == "pc_foglio" else lavoro_pc.l_ha_chiesto(a.get("azione"), chiesto) if nome == "pc_file_cambia" else True


FATTO_DALL_APP = ("(Controllo automatico di Jack, non dell'utente) Quello che stavi per rispondere non bastava. Il passo che mancava l'ha appena fatto l'app: qui sopra c'e' che cosa e' comparso. Se la risposta e' li' dalla, con "
                  "tutto quello che ha chiesto l'utente; se manca ancora qualcosa vai avanti adesso coi tuoi strumenti. L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.")


def _sposta(c: tuple[str, dict]) -> bool:
    return c[0] == "pc_file_cambia" and c[1].get("azione") == "sposta"


def messaggio(stato: dict, fai: tuple[str, dict], detto: str = "", altre=()) -> dict:
    """La chiamata dell'app, scritta come quelle dell'AI. altre: quelle da fare subito dopo, nello stesso giro."""
    stato["dall_app"] = stato.get("dall_app", 0) + 1
    tutte = [*([(fai[0], a) for a in da_riga_a_campi.insieme(stato, fai[1])] if fai[0] == "pc_passi" else [fai]), *altre]
    colonna = lambda c: c[0] == "pc_foglio" and c[1] in (stato.get("colonne_pronte") or ())  # noqa: E731 - due colonne chieste: l'app ne metteva una sola (1/1/2027)
    insieme = _sposta if _sposta(fai) else (lambda c: un_file_per_riga.suo(stato, c)) if un_file_per_riga.suo(stato, fai) else colonna if colonna(fai) else None
    if insieme:   # la cartella divisa dall'app: tutti gli spostamenti insieme, e non una cartella per giro. E cosi' i file da scrivere, uno per ogni riga dell'elenco
        divisi, mancano = (stato.pop("divisi_adesso", ()), stato.get("manca_di_sicuro") or ()) if insieme is _sposta else ((), ())   # di questi si sa gia' che sono ancora li'
        tutte += [c for c in stato.get("da_fare_lei") or [] if insieme(c) and c not in tutte and c not in (stato.get("fatte_dall_app") or ()) and (c in divisi or c in mancano or not _gia_fatta(stato, *c))][:None if insieme is _sposta else un_file_per_riga.INSIEME]
    stato.setdefault("fatte_dall_app", []).extend([fai, *(c for c in tutte if c != fai)])
    return {"role": "assistant", "content": detto or "", "tool_calls": [{"id": "".join(random.choices(string.ascii_letters + string.digits, k=9)), "type": "function", "function": {"name": n, "arguments": json.dumps(a, ensure_ascii=False)}} for n, a in tutte]}


# ---- «le ho inserite tutte», e quei numeri non li ha scritti da nessuna parte

_DICE_MESSI = re.compile(r"\b(?:inserit|registrat|aggiunt|riportat|compilat|segnat|caricat|mess|scritt|entered|recorded|added|filled|eingetragen|erfasst|hinzugef|saisi|enregistr|ajout|introducid|registrad|a[nñ]adid|inserid|adicionad)\w*", _I)
_IN_UNA_CARTELLA = re.compile(r"[^.!?\n]{0,70}?\b(?:cartell\w|sul desktop|sulla scrivania|folder|ordner|dossier|carpeta|pasta)\b", _I)
_SCRIVONO = re.compile(r"scrivi|passi|ognuno|foglio|cambia|comando|crea_|modifica_|messaggio|impostazioni|testo|tasti")


# «Nel foglio c'e' 127, ma la scheda dell'albero 9 dice 131», «la 12 e' vuota»: racconta com'e', non dice di averli messi. Rimandata indietro, un'AI ha preso quel 127 e l'ha scritto nella riga 12, che era da misurare (27/12/2026).
_COM_E = re.compile(r"\b(?:c['’\s]\s?(?:è|e'|e’|era)|c['’]erano|ci sono|ce n['’]è|differen\w+|divers[oaie]|invece|vuot[oaie]|manca\w*|dice|there (?:is|was|are)|differ\w*|instead|empty|missing|says)\b|\bè (?:già )?\d", _I)


def mai_scritti(stato: dict, risposta) -> list[str]:
    """I numeri che dice di aver inserito, letti in un foglio o in una pagina, e che nessuno strumento ha scritto. [] = va bene."""
    chiesto = estranei.intera(stato)
    if not isinstance(risposta, str) or not isinstance(chiesto, str) or not _METTERCI.search(chiesto) or not (m := _DICE_MESSI.search(risposta)) or re.search(r"\bnon\b[^.!?\n]{0,40}$", risposta[:m.start()]):
        return []
    if not any(not _IN_UNA_CARTELLA.match(risposta[x.end():x.end() + 120]) for x in _DICE_MESSI.finditer(risposta[:8000])) and any(n == "pc_file_cambia" and not re.match(r"\s*(?:Errore|NON )", str(e)) for n, _a, e in stato.get("fatti_pc") or ()):
        return []   # «gli allegati sono stati messi nella cartella Allegati», e sotto quanto c'e' da pagare: ha messo dei file, non dei numeri (AI vera, 1/1/2027)
    fatti = stato.get("fatti_pc") or ()
    detta = "\n".join(f for f in re.split(r"\n|(?<=[.!?;])\s", risposta[:8000]) if not _COM_E.search(f) or _DICE_MESSI.search(f))
    numeri = list(dict.fromkeys(re.findall(r"(?<![\w.,/:-])\d{3,7}(?:[.,]\d{1,2})?(?![\w/:-])", detta)))
    letti = " ".join(str(t) for t in stato.get("letti_pc") or ())
    numeri = [n for n in numeri if n in letti and n not in chiesto and not re.fullmatch(r"(?:19|20)\d\d", n)]
    if len(numeri) < 2 or stato.get("media"):
        return []
    scritti = " ".join(str(a) + str(e)[:1300] for n, a, e in fatti if _SCRIVONO.search(n) and not re.match(r"\s*(?:Errore|NON )", str(e)))
    davanti = " ".join(f"{v[1]} {v[2]}" for v in ((stato.get("elenchi_pc") or {}).get(stato.get("elenco_davanti")) or {}).values())
    return [] if any(n in scritti or n in davanti for n in numeri) else numeri[:12]
