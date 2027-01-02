"""«Quelli scaduti spostali, con quelli ancora validi fammi un foglio»: contano tutti i documenti della cartella, e uno non l'aveva mai aperto (26/12/2026).

Provando Jack con un'AI vera: otto preventivi con nomi a caso, li ha letti uno per volta, sette volte, e ha saltato «scansione4.pdf», che era il meno caro. Poi: «ho letto tutti e 8 i file». Qui:
- contano_tutti(): dalla richiesta si capisce che servono tutti: «i preventivi», «per ogni modulo», «ai nomi dei file non farci caso»; non «leggimi quella dell'idraulico»;
- cartella():      l'AI ne ha appena letto uno: in che cartella sta. Se il file l'ha nominato l'utente, gli altri non c'entrano;
- elenco():        quali contano. Fino a QUANTI, tutti; in una cartella dove c'e' di tutto solo quelli che si chiamano come quelli che l'AI ha scelto («dentista», «Rossi», «fattura»);
- segna():         quelli aperti, e quelli da aprire adesso: gli altri li apre l'app nello stesso colpo, al massimo QUANTI in tutto, e i conti e i confronti si fanno su tutti insieme. Se sono di piu', nota() dice quali
                   restano, con la chiamata pronta;
- prima_del_foglio(), manca(): prima di scriverlo, e prima di chiudere, si controlla che non ne manchi nessuno;
- verita():        quelli rimasti fuori, o dove non si e' letto niente, detti all'utente.
Quando la risposta sta scritta dentro e i documenti sono pochi, l'app li apre gia' sotto all'elenco (dentro_i_documenti.py): qui si arriva quando la richiesta non era fra quelle, o i documenti sono di piu'.
Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import da_un_file, dentro_i_documenti, in_ordine, nomi_da_esempio, scritte_foto
from .quale_riga import liscio

QUANTI, GIRI = dentro_i_documenti.QUANTI, 3   # quanti per volta, e quante volte in tutto: piu' di trentasei documenti non ci stanno nella testa di nessuna AI
CHIAVE = "mai_aperti"
_I = re.IGNORECASE

# I documenti di cui parla, al plurale. Come nome della cartella («la cartella Contratti») non conta.
_CARTE = (r"(?:bollette|fatture|ricevute|scontrini|buste\s{1,3}paga|cedolini|preventivi|bolle|contratti|moduli|curricula|attestati|certificati|diplomi|referti|verbali|relazioni|temi|compiti|verifiche|lettere|domande|iscrizioni|adesioni|candidature|"
          r"prenotazioni|polizze|multe|estratti\s{1,3}conto|questionari|autorizzazioni|deleghe|rapportini|perizie|visure|reclami|recensioni|tesine|scansioni|racconti|poesie|"
          r"invoices|receipts|bills|payslips|quotes|estimates|contracts|forms|certificates|essays|letters|applications|bookings|reservations|statements|scans|"
          r"rechnungen|quittungen|angebote|vertr[äa]ge|formulare|lebensl[äa]ufe|zeugnisse|zertifikate|berichte|protokolle|briefe|anmeldungen|buchungen|lieferscheine|bewerbungen|"
          r"factures|re[çc]us|contrats|formulaires|certificats|attestations|lettres|inscriptions|r[ée]servations|bulletins|facturas|recibos|presupuestos|contratos|formularios|certificados|informes|cartas|inscripciones|"
          r"reservas|n[óo]minas|solicitudes|faturas|or[çc]amentos|formul[áa]rios|relat[óo]rios|inscri[çc][õo]es)")
# «File», «PDF», «curriculum» sono uguali al singolare, e «i Documenti» sono una cartella: conta quello che c'e' davanti
_CON_DAVANTI = (r"(?:(?<!\bdi\s)(?:i|gli|le|dei|degli|delle|quei|quegli|quelle|questi|queste|miei|mie|tutti\s{1,3}(?:i|gli)|tutte\s{1,3}le|\d{1,3}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)\s{1,3}(?:file|pdf|cv|curriculum|esami|analisi|fogli|schede|testi|appunti|offerte|ordini)|"
                r"(?:i|quei|questi|tutti\s{1,3}(?:i|quei|questi)|ogni|dai|\d{1,3}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)\s{1,3}(?:miei\s{1,3})?documenti(?=\s{1,3}(?:che|di|del|della|per|sono|mi|li|l'|in|dentro)\b|\s{0,3}[,.;:])|"
                r"(?<!in\s)(?<!from\s)(?:the|these|those|all|my|\d{1,3}|two|three|four|five|six|seven|eight|nine|ten)\s{1,3}(?:files|documents|pdfs|cvs|resumes|r[ée]sum[ée]s|reports|minutes|policies|orders)|(?<!in\s)(?:die|alle|diese|meine)\s{1,3}(?:dateien|dokumente|pdfs)|"
                r"(?<!dans\s)(?:les|ces|mes|tous\s{1,3}les)\s{1,3}(?:fichiers|documents|devis|rapports|pdf)|(?<!en\s)(?:los|estos|esos|mis|todos\s{1,3}los)\s{1,3}(?:archivos|documentos|pdf)|(?<!em\s)(?:os|estes|esses|meus|todos\s{1,3}os)\s{1,3}(?:arquivos|ficheiros|documentos|pdf))")
_PLURALE = re.compile(rf"(?<![\w'’.])(?:{_CARTE}|{_CON_DAVANTI})(?![\w.])", _I)
_LA_CARTELLA = re.compile(r"(?:(?:sotto)?cartell(?:a|ina)|(?:sub)?folder|directory|ordner|dossier|carpeta|pasta)\s{1,3}(?:(?:che\s{1,3}si\s{1,3}chiama|chiamata|di\s{1,3}nome|named|called|delle|dei|degli|della|del|dell'|di|con|coi)\s{0,3})?(?:«[^»\n]{1,80}»|\"[^\"\n]{1,80}\"|“[^”\n]{1,80}”|[^\W_][^\s,.;:!?()]{0,40}(?:\s(?-i:[A-ZÀ-Þ0-9])[^\s,.;:!?()]{0,30}){0,3})"
                          r"|\b(?:the|den|der|le)\s{1,3}(?-i:[A-Z])[^\s,.;:!?()]{0,40}\s{1,3}(?:folder|ordner)", _I)
# «Nella cartella Contratti quale scade prima?», «quanto ho speso, nella cartella Scontrini?»: le carte sono nel nome della cartella, e la domanda e' su tutte. Non «quanto ho pagato la bolletta del gas?»
_SU_TUTTI = re.compile(r"\b(?:qual[ei]?|quant[oaie]|somma\w{0,4}|totale|in\s{1,3}tutto|confront\w{1,5}|which|how\s{1,3}(?:much|many)|total|sum|compare|welche[rsn]?|wie\s{0,2}viele?|summe|combien|quel(?:le)?s?|cu[áa]l(?:es)?|cu[áa]nt[oa]s?|quais)\b", _I)
_UNA_CARTA = re.compile(r"(?:\b(?:la|il|lo|una|un|uno|della|dello|del|nella|nello|nel|dalla|dal|quella|quel|questa|questo|the|a|an|my|die|der|das|den|eine?|le|une|el|una|o|um|uma)\s{1,3}|\b(?:l|un|dell|nell|quell|quest)'\s{0,2})"
                        r"(?:bolletta|fattura|ricevuta|scontrino|busta\s{1,3}paga|cedolino|preventivo|bolla|contratto|modulo|curriculum|attestato|certificato|diploma|referto|verbale|relazione|tema|compito|verifica|lettera|domanda|iscrizione|prenotazione|polizza|multa|documento|file|pdf|"
                        r"invoice|receipt|bill|payslip|quote|estimate|contract|form|certificate|letter|booking|statement|document|rechnung|quittung|angebot|vertrag|zeugnis|brief|facture|re[çc]u|contrat|lettre|factura|recibo|presupuesto|contrato|carta|fatura|or[çc]amento)\b", _I)
_FRA_VIRGOLETTE = re.compile(r"«[^»\n]{1,80}»|\"[^\"\n]{1,80}\"|“[^”\n]{1,80}”")   # salvalo col nome «fatture dicembre»
_TRA = re.compile(r"\b(?:fra|tra|in\s{1,3}mezzo\s{1,3}a|among|amongst|unter|zwischen|parmi|entre)\s{1,3}(?:i|gli|le|tutt[ie]\s{1,3}(?:i|gli|le)|the|all\s{1,3}the|den|les|los|las|os|as|quei|quelle|quegli|miei|mie)?\s{0,3}\Z", _I)   # «fra le fatture c'è quella dell'idraulico»
# «Nel foglio delle fatture segna pagata la 123»: le fatture sono righe di un foglio che c'e' gia', non documenti da aprire. «Fammi il foglio delle fatture»: quello e' da fare, e contano tutte
_NEL_FOGLIO = re.compile(r"(?:\b(?:il|lo|la|nel|nello|nella|sul|sullo|sulla|dal|dallo|dalla|al|allo|alla|del|dello|della|quel|quello|quella|questo|questa|mio|mia|suo|sua|nostro|nostra|the|my|our|this|that|im|das|die|der|mein|meine|meiner|le|mon|el|mi|o|no|na|meu|minha)\s{1,3}|\b(?:l|nell|sull|dall|all|dell)'\s{0,2})"
                         r"(?:foglio|tabella|elenco|lista|registro|file|sheet|spreadsheet|table|list|register|tabelle|liste|tableau|hoja|tabla|planilha|tabela)\s{1,3}(?:excel\s{1,3})?"
                         r"(?:(?:dei|degli|delle|di|con\s{1,3}(?:i|gli|le)|coi|of|with|for|mit|der|des|von|avec|de|con|das|dos|com)\s{1,3}(?:(?:the|den|les|las|los|as|os)\s{1,3})?)?\Z", _I)
_DA_FARE = re.compile(r"\b(?:fa|fai|fammi|facci|fare|crea\w{0,3}|prepara\w{0,3}|compila\w{0,3}|costruisci\w{0,3}|make|create|build|prepare|write|give\s{1,3}me|erstell\w{0,3}|mach\w{0,3}|fais|cr[ée]e\w{0,2}|haz\w{0,2}|crea|faz|cria)\s{1,3}(?:mi\s{1,3}|me\s{1,3}|mir\s{1,3}|moi\s{1,3})?\Z", _I)
_IN_UN_FOGLIO = re.compile(r"\s{1,3}(?:spreadsheet|sheet|list|table|register|log|file)\b", _I)   # «in the invoices spreadsheet»
# Uno solo, detto da lui: «leggimi quella della torta», «apri solo il primo», «c'è quella dell'idraulico: quanto ho pagato?»
_UNO_SOLO = re.compile(r"\b(?:legg|apr|mostr|cerc|trov|riassum|stamp|mand|invi|dimmi\s{1,3}che\s{1,3}cosa\s{1,3}dice|prend|guard)\w{0,6}\s{1,3}(?:solo\s{1,3}|soltanto\s{1,3})?(?:quell[oa]\b|quel\b|il\s{1,3}primo\b|la\s{1,3}prima\b|l'ultim[oa]\b|uno\b|una\b)|\b(?:i|gli|le)\s{1,3}(?:prim[ie]|ultim[ie])\s{1,3}(?:\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)\b|\bc'[eè]\s{1,3}(?:anche\s{1,3})?quell[oa]\s{1,3}(?:di|del|dell|della|che)|"
                       r"\b(?:solo|soltanto|only|just|nur|seulement|solo|s[óo])\s{1,3}(?:il\s{1,3}primo|la\s{1,3}prima|il\s{1,3}pi[uù]\s|la\s{1,3}pi[uù]\s|l'ultim[oa]|quell[oa]|un[oa]?\b|the\s{1,3}(?:first|last|latest)|(?:das|die|den)\s{1,3}(?:erste|letzte)|le\s{1,3}premier|la\s{1,3}premi[èe]re|el\s{1,3}primero|la\s{1,3}primera|o\s{1,3}primeiro|a\s{1,3}primeira)|"
                       r"\b(?:the|die|den|les|los|las|os|as)\s{1,3}(?:(?:first|last|latest|ersten|letzten|premiers|premi[èe]res|derniers|derni[èe]res|primer[oa]s|[úu]ltim[oa]s|primeir[oa]s)\s{1,3}(?:\d{1,2}|[^\W\d_]{2,6})|(?:\d{1,2}|[^\W\d_]{2,6})\s{1,3}(?:premiers|premi[èe]res|derni[èe]res|derniers))\b|"
                       r"\b(?:read|open|show|find|print)\s{1,3}(?:me\s{1,3})?(?:the\s{1,3}one|one\s{1,3}of|the\s{1,3}(?:first|last|latest))\b", _I)
_A_CASO = re.compile(r"\bnom[ei]\b[^.;!?\n]{0,60}\b(?:non\s{1,3}(?:farci\s{1,3}caso|dic\w{1,5}\s{1,3}niente|vogliono\s{1,3}dire|c'entra\w{0,3}|si\s{1,3}capisc\w{1,3}|contano)|a\s{1,3}caso|sbagliat[ie]|a\s{1,3}modo\s{1,3}(?:suo|loro))|\bbisogna\s{1,3}aprirli\b|\b(?:come|dove)\s{1,3}(?:capitava|capita|gli\s{1,3}pareva)\b|"
                     r"\b(?:ignore|don't\s{1,3}trust|never\s{1,3}mind)\s{1,3}the\s{1,3}(?:file\s{1,3})?names\b|\bnames\s{1,3}(?:mean\s{1,3}nothing|are\s{1,3}(?:random|useless))\b", _I)


# «Le carte che ho stanno tutte nei Documenti, cartella Elettrodomestici. Guardaci tu: che numero devo chiamare?»: l'AI ne apriva quattro su sei, e il numero nuovo stava in una delle altre (2/1/2027)
_APRI_QUELLA = re.compile(r"\b(?:apri|aprimi|stampa|stampami|manda|mandami|mostra|mostrami|fammi\s{1,3}vedere|leggi|leggimi|trova|trovami|cerca|cercami)\s{1,3}(?:il|lo|la|l')\s?[^\W\d_]{3,}", _I)   # «le mie carte sono in Casa: apri la bolletta di marzo»
_LE_CARTE_LI = re.compile(r"\b(?:le\s{1,3}(?:mie\s{1,3})?carte|tutt[oe]\s{1,3}(?:le\s{1,3}carte|quello\s{1,3}che\s{1,3}ho)|i\s{1,3}(?:miei\s{1,3})?documenti|(?:the|all\s{1,3}the)\s{1,3}papers)\b(?:\s{1,3}(?:che|di|del|della|dell'|that|i)\s{1,3}[^.;:!?\n]{1,40}?)?\s{1,3}(?:stanno|sono|ci\s{1,3}sono|li\s{1,3}ho|le\s{1,3}ho|are)\s{1,3}(?:tutt[ei]\s{1,3}|all\s{1,3})?(?:nei|nel|nella|negli|in|sul|l[iì]|dentro|messe|messi)\b", _I)


def _senza_nomi(t: str) -> str:
    """La richiesta senza i nomi dei file e della cartella: «prenotazioni tennis.xlsx» e' un foglio, «la cartella Contratti» una cartella."""
    for nome, sicuro, inizio, fine in reversed(da_un_file.nomi(t)[:40]):
        prima = t[:max(0, min(inizio, fine - len(nome)))]
        t = (prima if sicuro else prima[:-60] + re.sub(r"[^\s,.;:!?()]{1,40}\s{0,3}\Z", "", prima[-60:])) + " · " + t[fine:]
    return _FRA_VIRGOLETTE.sub(" · ", _LA_CARTELLA.sub(" · ", t))


def contano_tutti(chiesto) -> bool:
    """Per rispondere servono tutti i documenti della cartella, e non uno. Si chiede solo quando l'AI ne sta gia' leggendo uno: che serva guardarci dentro l'ha gia' deciso lei."""
    if not isinstance(chiesto, str):
        return False
    t = chiesto[:6000].replace("’", "'")
    if _UNO_SOLO.search(t) or len(in_ordine.regole(t)) > 2 or nomi_da_esempio.esempio(t):   # «i certificati in Certificati, le ricevute in Ricevute…»: quali aprire lo sa in_ordine.py. «"verbale 7 marzo" deve diventare…»: basta il nome
        return False
    senza = _senza_nomi(t)
    if _A_CASO.search(t) or _LE_CARTE_LI.search(t) and not _APRI_QUELLA.search(t) or any(_sono_documenti(senza[max(0, m.start() - 90):m.start()], senza[m.end():m.end() + 20]) for m in _PLURALE.finditer(senza)):
        return True
    return bool(_SU_TUTTI.search(senza) and not _UNA_CARTA.search(senza) and any(_PLURALE.search(m[0]) for m in _LA_CARTELLA.finditer(t)))


def _sono_documenti(prima: str, dopo: str) -> bool:
    foglio = _NEL_FOGLIO.search(prima)
    return not _TRA.search(prima) and not _IN_UN_FOGLIO.match(dopo) and not (foglio and not _DA_FARE.search(prima[:foglio.start()]))


# ------------------------------------------------------------------ quali si sono aperti

def _nome(f) -> str:
    return re.split(r"[\\/]", str(f).rstrip("\\/"))[-1].strip()


def _nominati(chiesto) -> set[str]:
    return {liscio(_nome(n)) for n, *_ in da_un_file.nomi(str(chiesto or "")[:6000])}


def cartella(stato: dict, chiesto, letti) -> str:
    """La cartella dei documenti appena letti («Documenti/Portoncino/a.pdf»), se contano anche gli altri. "" = no."""
    if not contano_tutti(chiesto):
        return ""
    t, suoi = liscio(str(chiesto)[:6000]), _nominati(chiesto)
    detto = lambda n, corto: n in suoi or len(corto) > 5 and " " in corto and bool(re.search(rf"(?<!\w){re.escape(corto)}(?!\w)", t))  # noqa: E731 - «al foglio soci.xlsx», «in fatture dicembre»: quello e' l'elenco, non uno dei documenti
    dove = [str(d) for d in letti if re.search(r"[\\/]", str(d)) and not detto(liscio(_nome(d)), liscio(_nome(d).rpartition(".")[0]))]
    li = {_posto(d) for d in dove}
    return li.pop() if len(li) == 1 else ""


def _posto(d) -> str:
    return re.split(r"[\\/](?=[^\\/]*\Z)", str(d))[0]


def ne_apre_altri(stato: dict) -> bool:
    """Nello stesso colpo ha chiesto anche altri documenti: quelli che mancano si guardano dopo l'ultimo, se no si leggono due volte."""
    chiamate = [c.get("function") or {} for c in stato.get("coda") or () if isinstance(c, dict)]
    return any(f.get("name") == "pc_file_leggi" and '"file' in str(f.get("arguments")) for f in chiamate)


def da_elencare(stato: dict, li: str) -> bool:
    return li not in (stato.get(CHIAVE) or {})


def _parole(t) -> set[str]:
    return {p[:6] if len(p) > 6 else p[:-1] if len(p) > 4 and p.isalpha() else p for p in re.findall(r"[^\W\d_]{4,30}|\d{4}", liscio(str(t or "")[:6000]))}


def _come_questi(chiesto, letti: list[str], file: list[str]) -> list[str]:
    """Una cartella dove c'e' di tutto, e l'AI ha letto «dentista marzo.pdf» e «dentista giugno.pdf»: contano quelli che si chiamano cosi', per una parola della richiesta. Se non si capisce, tutti."""
    t = str(chiesto or "")[:6000].replace("’", "'")
    if not letti or _A_CASO.search(t):
        return file
    detto, suoi = _parole(_senza_nomi(t)), {f: _parole(f.rpartition(".")[0]) for f in {*file, *letti}}
    rare = {p for p in detto if sum(p in suoi[f] for f in file) * 2 < len(file)}   # «contratto» ce l'hanno tutti: non dice quale
    scelte = [suoi[d] & rare for d in letti]
    return [f for f in file if suoi[f] & set().union(*scelte)] if all(scelte) else file


def elenco(stato: dict, chiesto, li: str, testo, letti=(), foto: bool = False) -> None:
    """Che cosa c'e' in quella cartella, detto dal PC. Sul Desktop, nei Documenti e nei Download solo quelli che si chiamano come una parola della richiesta. letti: quelli che l'AI ha scelto per primi."""
    tutti, suoi = nomi_da_esempio.nell_elenco(str(testo or ""))[1], _nominati(chiesto)
    letti = list(dict.fromkeys(_nome(d) for d in (*letti, *(d for d in stato.get("documenti_letti") or () if liscio(_posto(d)) == liscio(li)))))
    di_jack = " ".join(str(a).lower() for n, a, _e in stato.get("fatti_pc") or () if n == "crea_file" or n == "pc_file_cambia" and '"azione": "scrivi"' in str(a))
    file = [f for f in tutti if dentro_i_documenti.leggibile(f, foto) and liscio(f) not in suoi and f.lower() not in di_jack]
    if da_un_file.di_tutti(li):
        file = dentro_i_documenti.quali(chiesto, li, file, True, foto)
    if len(file) > QUANTI or sum(map(scritte_foto.e_foto, file)) > scritte_foto.FOTO_INSIEME:
        file = [f for f in file if not scritte_foto.e_foto(f)]
    altri = file
    if len(set(file) - set(letti)) > QUANTI:
        file = [] if _cercato(stato, letti) else _come_questi(chiesto, letti, file)
    altri = [f for f in altri if f not in file and f not in letti] if file else []
    parole = {m[0].lower()[:6] for m in _PLURALE.finditer(str(chiesto or "")[:6000])}   # «i preventivi»: quelli che si chiamano cosi' per primi
    stato.setdefault(CHIAVE, {})[li] = {"file": sorted(file, key=lambda f: not any(p in f.lower() for p in parole)), "altri": altri, "aperti": set(), "vuoti": [], "da_soli": [], "giri": 0}


def _cercato(stato: dict, letti: list[str]) -> bool:
    """Quel documento l'ha trovato cercando una parola («quale contratto parla di recesso?»): gli altri li ha gia' guardati la ricerca."""
    return any(n == "pc_file_leggi" and '"azione": "cerca"' in str(a) and any(d.lower() in str(e).lower() for d in letti) for n, a, e in stato.get("fatti_pc") or ())


def _restano(stato: dict, li: str) -> list[str]:
    c, qui = stato[CHIAVE][li], liscio(li).replace("\\", "/")
    dove = lambda d: liscio(_posto(d)).replace("\\", "/")  # noqa: E731
    letti = {liscio(_nome(d)) for d in stato.get("documenti_letti") or () if (dove(d) + "/").startswith(qui + "/") or (qui + "/").startswith(dove(d) + "/")}   # letto in «Portoncino», e adesso sta in «Portoncino/Scaduti»: e' lo stesso
    return [f for f in c["file"] if liscio(f) not in c["aperti"] and liscio(f) not in letti and f.lower() not in _sullo_schermo(stato)]


def _sullo_schermo(stato: dict) -> str:
    """Quelli che ha aperto col loro programma: li ha guardati li'."""
    return " ".join(str(a).lower() for n, a, _e in stato.get("fatti_pc") or () if n in ("pc_apri", "leggi_file"))


def segna(stato: dict, li: str, letti: list, non_letti=(), provati=()) -> list[str]:
    """letti: i documenti che il PC ha dato; non_letti: quelli che non ha dato, e perche'; provati: quelli che gli ha chiesto l'app. Torna quelli da aprire adesso: solo la prima volta, poi ci pensa l'AI (nota())."""
    c, dati = stato[CHIAVE][li], {liscio(_nome(d)) for d in letti}
    for f in c["file"]:
        perche = next((str(x) for x in non_letti if f"«{f}»" in str(x) or re.search(rf"[\\/]{re.escape(f)}(?![\w.])", str(x))), "")
        if liscio(f) in dati or not perche and f not in provati:
            continue
        if re.search(r"\bda sol[oa]\b", perche) and f not in c["da_soli"]:   # «insieme agli altri pesa troppo»: si riprova, uno per volta
            c["da_soli"].append(f)
            continue
        c["aperti"].add(liscio(f))
        if "chiavi o password" not in perche:
            c["vuoti"].append(f)
    c["aperti"] |= dati
    if c["giri"]:
        return []
    c["giri"] = 1
    return _restano(stato, li)[:max(0, QUANTI - len(dati))]


def senza_niente(esito: dict) -> list[str]:
    """Quelli che il PC ha aperto, e pesano zero: vuoti, non «mai aperti» (31/12/2026: Jack ne chiedeva la lettura due volte, e poi diceva all'utente che non li aveva aperti)."""
    return [_nome(d["dove"]) for d in (esito.get("documenti") or [esito]) if isinstance(d, dict) and d.get("dove") and "dati" in d and not d["dati"]]


def vuoto(stato: dict, dove, parole) -> None:
    """Un documento appena letto, e dentro non c'e' scritto niente (una scansione): si dira' all'utente."""
    for li, c in (stato.get(CHIAVE) or {}).items():
        if liscio(_posto(dove)) == liscio(li) and not str(parole or "").strip():
            c["vuoti"].append(_nome(dove))


def _chiamata(stato: dict, li: str, quali: list[str]) -> str:
    insieme = [f for f in quali if f not in stato[CHIAVE][li]["da_soli"]][:QUANTI] or quali[:1]
    return "pc_file_leggi " + json.dumps({"azione": "leggi", "cartella": li, "file": insieme}, ensure_ascii=False)


def _detti(nomi: list[str], quanti: int = 12) -> str:
    return ", ".join(f"«{n}»" for n in nomi[:quanti]) + (f" e altri {len(nomi) - quanti}" if len(nomi) > quanti else "")


def nota(stato: dict, li: str) -> str:
    """Sotto quelli appena letti: quanti ne restano. Dodici per volta."""
    quali, altri = _restano(stato, li), stato[CHIAVE][li].pop("altri", None)
    in_piu = f"\n(In «{li}» ci sono anche altri {len(altri)} documenti, che dal nome non sembrano di questi: {_detti(altri, 8)}. Se possono servire, leggili.)" if altri else ""
    return in_piu + f"\n(In «{li}» ne restano {len(quali)} mai aperti: {_detti(quali)}. Contano anche quelli. Leggili prima di scrivere e di rispondere, {QUANTI} per volta: {_chiamata(stato, li, quali)})" if quali else in_piu


# ------------------------------------------------------------------ prima di scrivere il foglio, e prima di chiudere

def _da_finire(stato: dict) -> tuple[str, list[str]] | None:
    for li, c in (stato.get(CHIAVE) or {}).items():
        if c["giri"] < GIRI and (quali := _restano(stato, li)):
            return li, quali
    return None


def prima_del_foglio(stato: dict, nome: str, a: dict) -> tuple[str, list[str]] | None:
    """(la cartella, i documenti) da aprire prima di scrivere il foglio con tutti, un gruppo per volta. Le righe si possono anche aggiungere a gruppi: se ne restano piu' di QUANTI, li' non si ferma."""
    if not (da := _da_finire(stato)) or not dentro_i_documenti.E_UN_FOGLIO(nome, a) or len(da[1]) > QUANTI and nome == "pc_foglio":
        return None
    stato[CHIAVE][da[0]]["giri"] += 1
    return da[0], da[1][:QUANTI]


def manca(stato: dict) -> str:
    """Sta per chiudere, e di quella cartella c'e' un documento che nessuno ha aperto. La lettura la fa l'app. "" = letti tutti."""
    if not (da := _da_finire(stato)):
        return ""
    li, quali = da
    stato[CHIAVE][li]["giri"] += 1
    return (f"In «{li}» {'c' + chr(39) + 'e' + chr(39) if len(quali) == 1 else 'ci sono'} ancora {len(quali)} document{'o' if len(quali) == 1 else 'i'} mai apert{'o' if len(quali) == 1 else 'i'}: {_detti(quali)}. L'utente parla di tutti, e quello che c'e' scritto li' dentro puo' "
            f"cambiare la risposta. Leggi: {_chiamata(stato, li, quali)}. Poi correggi quello che hai gia' fatto, se serve.")


def verita(stato: dict, risposta) -> str:
    """Quelli rimasti fuori, detti all'utente. "" = nessuno, o l'ha gia' detto Jack."""
    if not isinstance(risposta, str):
        return ""
    detto = liscio(risposta)
    chiusi = [f for li in stato.get(CHIAVE) or {} for f in _restano(stato, li)]
    vuoti = [f for c in (stato.get(CHIAVE) or {}).values() for f in c["vuoti"] if f.lower() not in _sullo_schermo(stato)]
    zitti = lambda nomi: [f for f in dict.fromkeys(nomi) if liscio(f) not in detto and liscio(f.rpartition(".")[0]) not in detto]  # noqa: E731
    if chiusi := zitti(chiusi):
        return f"Attenzione: questi documenti non li ho aperti: {_detti(chiusi, 8)}."
    if vuoti := zitti(vuoti):
        return f"Attenzione: dentro a questi documenti non sono riuscito a leggere niente: {_detti(vuoti, 8)}."
    return ""
