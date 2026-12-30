"""I dati del Team accanto alla domanda (25/12/2026).

«Cosa sta finendo in magazzino?», «chi non ha pagato la quota?», «sposta Verdi alle 11»: prima toccava all'AI capire quale strumento
chiamare, con quale modulo e quali parole. Quelle gratuite spesso cercavano sul web, chiedevano «quale cliente?» o rispondevano a
memoria. Adesso le schede le legge il programma: le righe che c'entrano arrivano gia' accanto alla domanda, coi conti fatti (somme,
posti liberi, scorte, giorni che mancano). Per scrivere restano gli strumenti (team_jack.py).

La nota contiene dati dei clienti: chi la usa deve segnare la richiesta come riservata (_RISERVATO in ai_router.py), cosi' va solo
alle AI che non addestrano coi testi. Prova: tests/test_team_accanto.py.

Solo quello che la persona puo' vedere: si passa da team_schede.elenca e team_fatture.elenco, coi loro permessi."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import posta_pronta, team, team_catalogo, team_consigli, team_conti, team_fatture, team_mestieri, team_schede, team_stampe

INIZIO = "[Nota dell'app, dal Team"
_MASSIMO = 6500       # caratteri in tutto
_RIGHE = 30           # per scheda
_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")


def piatto(testo) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(testo or "").lower().replace("’", "'")) if not unicodedata.combining(c))


# Le parole che portano a un modulo. Non bastano da sole: vedi _SUE.
_MODULI = {m: re.compile(r) for m, r in {
    "fatture": r"fattur|preventiv|\bpagat[oaie]\b|\bpaga\b|\bpagare\b|\bchi (?:mi|ci) dev|\b(?:mi|ci) dev(?:e|ono)\b|incass|sollecit|insolut|nota di credito|\bsoldi\b",
    "clienti": r"\bclient|\bche numero\b|\bnumero (?:di|ha|del)|telefon|\bindirizzo\b|\bchiamar|\be-?mail\b|\brubrica",
    "conti": r"\bspes[aeo]\b|\bspendiamo\b|\bentrat[ae]\b|\buscit[ae]\b|\bcassa\b|\bmoviment|\bsoldi\b",
    "impianti": r"\bimpiant|matricol|\bcaldai|\bgaranzi|\binstallat|\bascensor|\bcondizionator|\bpannell",
    "manutenzioni": r"manutenzion|controllo annuale|cambio filtri|\bin scadenza\b",
    "rapportini": r"\bintervent|\brapportin|\bore\b|\babbiamo fatto\b|\bultima volta\b",
    "sopralluoghi": r"sopralluog|\bmisur[ae]\b",
    "certificati": r"certificat|dichiarazion|\blibrett|\bcollaud",
    "cantieri": r"\bcantier|\blavori aperti\b|\bponteggi",
    "sal": r"\bsal\b|avanzament",
    "computo": r"\bcomputo\b",
    "magazzino": r"magazzin|\bce l'ho\b|\bce l'abbiamo\b|\bscort[ae]\b|sta(?:nno)? finendo|\bgiacenz|\bscaffal|\barticol|\bpezz[oi]\b|\bfinit[oaie]\b|\besaurit|ricompra|riordina|\bda (?:ri)?(?:comprare|ordinare)\b",
    "listino": r"\blistin|\bprezz[oi]\b|\bcosta\b|\bcostano\b|\bguadagn|\bricaric|\bmargin",
    "ordini_fornitori": r"\bfornitor|\bordin[ei]\b|\barrivat|\barrivar",
    "garanzie": r"\bgaranzi|\bres[oi]\b",
    "vendite": r"trattativ|\brichiam|\bvendit[ae]\b|\bvint[ae]\b|\bpers[ae]\b",
    "ordini_clienti": r"\bordin[ei]\b|\bconsegn",
    "consegne": r"\bconsegn|\bgir[oi]\b",
    "veicoli": r"\bveicol|\btarg|\brevision|\btagliand|\bauto\b|\bmacchin[ae]\b|\bkm\b|chilometr|\bfurgon",
    "lavori_officina": r"\blavor[oi]\b|\bin officina\b|\bpront[aeio]\b|\bauto\b|\bmacchin[ae]\b|\briparazion|\bconsegn",
    "agenda": r"appuntament|\bagenda\b|\bimpegn|\bincontr",
    "prenotazioni": r"prenota|\bquanti siamo\b|\bcopert|\btavol|\bcamer[ae]\b|disdett|\bospit",
    "menu": r"\bmenu\b|\bpiatt[oi]\b|allerg|celiac|\bglutine\b|\blattosio\b|intolleran|\bantipast|\bdolci\b|\bvegan|\bvegetarian",
    "food_cost": r"\bcosta\b|\bcosto\b|\bguadagn|\bmargin|\bricett|food cost",
    "haccp": r"haccp|\bfrigo|congelator|temperatur|\bgradi\b|\bdisinfesta|\bsanifica",
    "turni": r"\bturn[oi]\b|\blavora(?:no)?\b|\bferie\b|\bmalattia\b|\bpermess|\bpresen[zt]",
    "abbonamenti": r"abbonament|\btesser[ae]\b|\babbonat|\bpagato\b",
    "pratiche": r"\bpratic|\btermin[ei]\b|\budienz|\bricors",
    "parcelle": r"\bparcell|\bonorari|fatturar|\bconsulenz|\bore\b",
    "immobili": r"\bimmobil|\bappartament|\baffitt|\bin vendita\b|locali?\b|\bvisit[ae]\b|metr[oi] quadr|\bcas[ae]\b",
    "polizze": r"\bpolizz|\bpremi[o]?\b",
    "corsi": r"\bcors[oi]\b|\biscri|\bposti\b|\blezion",
    "soci_quote": r"\bsoci\b|\bsocio\b|\bquot[ae]\b|certificat[oi] medic",
    "campi": r"\bvign|\bolivet|\bcampo\b|trattament|raccolt|\bpotat|\bappezzament|\bsemin",
    "produzione": r"\bprodu|ordin[ei] di lavoro|\blotto\b|\bconsegn",
    "progetti": r"\bprogett|\bbudget\b",
    "assistenza": r"assistenza|\brichiest[ae]\b|\bticket|\bsegnalazion",
    "recensioni": r"recension|\bpost\b|\bsocial\b",
    "documenti_modelli": r"\bcontratt|\bmodell[oi]\b|\blettera tipo",
    "pazienti_agenda": r"\brichiam|\bpazient",
    "documenti_azienda": r"\bdurc\b|\bdocument[oi]\b|\battestat|\bvisit[ae] medic|\bassicurazion|\bestintor|\bdvr\b|\bpatentin|\brinnovar",
    "personale": r"\bcandidat|\bcolloqui|\bcurricul|\bposizion[ei] apert|\bassun(?:t|zion)",
    "incassi": r"\bincass|\bchiusura (?:di )?cassa\b|\bcassa\b|\bcontanti\b|\bscontrin",
    "canoni": r"\bcanon[ei]\b|\bcontratt[oi]\b|\bdisdett",
    "mezzi": r"\bfurgon|\bcamion|\bmezz[oi]\b|\brevision|\btachigraf|\bbollo\b|\btarg|\bassicurazion",
    "noleggi": r"\bnolegg|\brientr|\bcauzion|\bfuori\b",
    "servizi_ncc": r"\b(?:a che ora|quando) (?:part|torn|devo (?:part|esser))|\bserviz[io]\b|\bviagg|\baeroport|\btransfer|\bcors[ae]\b",
    "gomme": r"\bgomm[ae]\b|\bpneumatic|\binvernal|\bestiv[ei]\b|\bcambio gomme\b",
    "rifiuti": r"\brifiut|\bolio esaust|\bformular|\britir",
    "ospiti": r"\bospit[ei]\b|\bquestura\b|\balloggiati\b|\bimposta di soggiorno\b|\barriv(?:a|ano|i)\b|\bcamer[ae]\b|\bchi parte\b|\btassa di soggiorno (?:devo|dobbiamo)\b",
    "antiriciclaggio": r"antiriciclagg|\bidentificat|\bverific(?:a|he)\b",
    "verbali": r"\bverbal|\bassemblea|\bdirettivo\b|\babbiamo deciso\b|\bdecis[oiae]\b.{0,30}\bconsiglio\b|\bultimo consiglio\b",
}.items()}
# Chiede dei suoi dati, o di scriverli: «abbiamo», «devo», «i nostri», «segnalo», «domani», «Quali… scadono».
_SUE = re.compile(r"\bin che camera\b|\bche targa ha\b|\bfuori adesso\b|\bdecis[oiae]\b|\b(?:ho|abbiamo|devo|dobbiamo|mi|ci|mio|mia|miei|mie|nostr[oaie]|nostro|avevo|avevamo|faccio|facciamo|resta(?:no)?|rimane|rimangono|manca(?:no)?)\b|\bchi\b|\bqual[ei]\b|"
                  r"\bquant[oaie]\b|\ba che punto\b|\bancora\b|\bquando\b|\bsiamo messi\b|\bpo(?:sso|ssiamo) dare\b|sta(?:nno)? finendo|magazzino|\brecension|\bche (?:ordin|lavor|appuntament|consegn|auto|misur|impiant|numero ha|manutenzion|certificat)|\boggi\b|\bdomani\b|\bdopodomani\b|\bieri\b|\bquest[aoei]\b|\bprossim[aoei]\b|\b(?:luned|marted|mercoled|gioved|venerd)i\b|\bsabato\b|\bdomenica\b")
_ORDINE = re.compile(r"\b(?:disdici|(?:mi|ci) (?:segni|aggiungi|registri|metti|prepari|crei|sposti|aggiorni)|aggiungi|segna|registra|metti|crea|apri|chiudi|annulla|sposta|cambia|modifica|aggiorna|iscrivi|prenota|prepara|aumenta|abbassa|alza|diminuisci|togli|cancella|elimina|scrivi|emetti|inserisci|carica|"
                     r"scarica|rinnova|conferma|manda|fai|fa'|fammi)(?:mi|lo|la|li|le|ne|gli|melo|mela|meli|mele|gliel[oa])?\b|\b(?:puoi|potresti|riesci a|vorrei|devi) (?:\w+ )?(?:aggiunger|segnar|registrar|metter|crear|aprir|chiuder|"
                     r"annullar|spostar|cambiar|modificar|aggiornar|iscriver|prenotar|aumentar|abbassar|toglier|cancellar|eliminar|inserir|preparar|far)\w*")
# Una cosa successa, da segnare: «e' arrivato l'ordine», «ho venduto 5 pezzi», «oggi al cantiere: posato il manto». Con «?» e' una domanda.
_SUCCESSO = re.compile(r"\bpassa(?:no)? a \d|\bho comunicato\b|\bho (?:fatto|passato) la revisione\b|\b(?:ho|abbiamo) (?:\w+ )?(?:vendut|comprat|usat|spes|incassat|pagat|ricevut|consegnat|finit)\w*|\bha (?:pagat|disdett|confermat|chius)\w*|^(?:fatt[oa]|nuov[oa])\b|\b(?:oggi|ieri|stamattina)\b[^?]*:|"
                       r"\b(?:e|sono) (?:\w+ ){0,3}?(?:arrivat|pront|chius|risolt|vint|pers|fatt|apert|consegnat|finit|terminat|annullat)[oaie]\b|\badesso ha\b|\boggi\b.*\b(?:eravamo|fatto|posat|montat|finit)\w*")
# «Preventivo per Olmi: 4 pneumatici a 95 euro», senza «fammi»: e' un ordine lo stesso
_COI_PREZZI = re.compile(r"^(?:un |una |nuov[oa] )?(?:preventivo|fattura)\b.*\d")
_DOMANDA = re.compile(r"^(?:e |ma |jack,? )?(?:chi|ki|che|cosa|quant[oaie]|qual[ei]?|quando|come|dove|a che|perche)\b")
# Cose di fuori che usano le stesse parole: il volo non si prenota nelle schede.
_DI_FUORI = re.compile(r"\bquant[oaie] \w+ (?:va|vanno|ci va|ci vuole|serve|servono) (?:in|per|su) un[oa]?\b|\bvol[oi]\b|\btren[oi]\b|\baere[oi]\b|\btraghett|\bconsigliami un\b|\bquanto (?:costa|viene) (?:un|una|il|la|lo)?\b.*\bnuov[oa]\b")
# «Come va l'azienda?», «cosa devo fare oggi?»: uno sguardo a tutto quello che ha una data, ai soldi e alle scorte.
_INSIEME = re.compile(r"\bcome (?:va|vanno|sta andando) (?:l'azienda|la ditta|il negozio|il lavoro|il locale|gli affari|le cose (?:in|al|nel))|\bil punto\b.*\b(?:settimana|giornata|situazione|mese|azienda|oggi)|\bcosa (?:devo|dobbiamo|c'e da) fare (?:oggi|domani|questa settimana)|"
                      r"\bche scadenze\b|\bcosa scade\b|\b(?:le|nostre|mie|prossime) scadenze\b|\briassunto (?:della settimana|della giornata|dell'azienda)|\bcome siamo messi\s*(?:\?|$)")
_TESTO_DA_FARE = re.compile(r"\b(?:prepara|scrivi|fai|fammi|rispondi)\w*\b.{0,30}\b(?:contratt|lettera|recension|messaggi|post|testo|mail|modell|guida|manuale|regolament|verbal|diffid|informativ|procedur)")
# «Che differenza c'e'», «ogni quanto si cambiano in genere»: vuole sapere una cosa del mestiere, non che cosa c'e' nelle schede.
_SAPERE = re.compile(r"che differenza|differenza (?:c'e|tra|fra)|\bcos'e\b|\bche cos'e\b|\bcosa (?:vuol dire|significa)|\bche vuol dire|\bin genere\b|\bdi solito\b|\bper legge\b|\bobbligator|\bse (?:installo|compro|rifaccio|voglio|un|una|il|la|lo)\b|"
                     r"\bche (?:documento|patentino|pratica|permesso|dati|tassello)\b|\bposso applicare\b|\bcome si (?!chiama)|\bquanti giorni (?:ha|spettano)|\bentro (?:quando|quanti|quanto)\b|\bogni quant[io] (?:ann|mes|si|va)|"
                     r"\bquanto dura(?:no)?\b|\bmi serv(?:e|ono)\b|\ba che valore\b|\bin che periodo\b|\bpagano l'iva\b|\bquanto e l'iva\b")
_DI_TUTTI = re.compile(r"\bcosta(?:no)?\b|\bprezz\w+|\bcosto\b|\bauto\b|\bmacchin\w+|\bkm\b|chilometr\w+|\bcas[ae]\b|\bore\b|\bposti\b|\bcors[oi]\b|\bpezz\w+|\bincontr\w+|\bpiatt[oi]\b|\bdolci\b|\bindirizzo\b|telefon\w+|\bsocial\b|\bpost\b|"
                       r"\blavora(?:no)?\b|temperatur\w+|\bgradi\b|\bpront[oaie]\b|\bcamer[ae]\b|\btavol\w+|\bspes[aeo]\b|\bcassa\b|\bsoldi\b|\blavor[oi]\b|\bguadagn\w+|\bmargin\w+|\bricett\w+|\bvisit[ae]\b|\bvint[ae]\b|\bpers[ae]\b|\bgir[oi]\b|"
                       r"\bpermess\w+|\bcaldai\w+|\bappartament\w+|\baffitt\w+|\bprodu\w+|\bpremi[o]?\b|\bcampo\b|\bmodell[oi]\b|\bcontratt\w+|\bres[oi]\b|\be-?mail\b|\bchiamar\w+|\bpaga(?:re)?\b|\bordin[ei]\b(?=.{0,20}\balfabetic)")
_NOSTRO = re.compile(r"\bin che camera (?:sta|e|va|dorme|abbiamo)\b|\bchi (?:arriva|parte)\b|\btassa di soggiorno (?:devo|dobbiamo)\b|\bfuori adesso\b|\b(?:che|quali|i) (?:contratt|canon)[ei] (?:\w+ ){0,3}(?:scad|rinnov|disd|fattur)\w*|\bchi lavora\b|\bche (?:\w+ ){1,2}ho\b|\bsu qual[ei]\b|\babbiamo\b|\bnostr|\bdobbiamo\b|\b(?:in|nel) (?:officina|negozio|laboratorio|magazzino|ditta|azienda)\b|\bpagato\b|\bdomani\b.*\?|\boggi\b.*\?|\bsoldi\b")
_COMUNI = frozenset((
    "condominio studio officina ristorante pizzeria trattoria albergo hotel negozio farmacia scuola comune impresa ditta societa azienda impianti servizi casa della delle degli dello dalla dalle nella nelle sulla sulle srls "
    "coop piazza viale largo corso strada cantiere progetto pratica contratto standard impianto controllo articolo cliente clienti fornitore forniture ordine lavoro lavori primo prima prossimo prossima nuovo nuova quanto quanti quanta quante quale quali "
    "come dove quando cosa sono abbiamo hanno devo deve ancora oggi domani questa questo settimana mese anno euro pezzi pezzo metri quadri fatto fatta aggiungi segna aggiorna metti ogni entro sulla dopo tutti tutte tutto solo mail cambia "
    "numero telefono prezzo costa vendita affitto pagato scade data nome tipo ogni cambio ordini consegna incontro annuale mensile vario varie grande piccolo principale").split())


def _parole(testo) -> set[str]:
    return {p for p in re.findall(r"[a-z0-9]{3,}", piatto(testo)) if len(p) > 3 or p.isdigit()} - _COMUNI


def radice(p: str) -> str:
    """«filtri» e «filtro», «caldaia» e «caldaie» sono la stessa parola."""
    return p if p.isdigit() or re.search(r"\d", p) or len(p) < 5 else re.sub(r"(?:h?[aeiou]|i[aeo])$", "", p)


def radici(testo) -> set[str]:
    return {radice(p) for p in _parole(testo)}


@dataclass
class Guardato:
    """suo: la risposta sta nei dati del Team (niente web). testo: la nota da mettere accanto. scrive: chiede di scrivere."""
    suo: bool = False
    testo: str = ""
    scrive: bool = False
    nomi: set[str] = field(default_factory=set)
    cerca: list[str] = field(default_factory=list)   # ricerche sul web gia' scritte, senza niente di privato (team_consigli.py)
    consiglio: bool = False


# --------------------------------------------------------------------------------------------- come si scrive una riga
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")


def _giorno(valore: str, oggi: date, scade: bool = False, iso: bool = False) -> str:
    try:
        g = date.fromisoformat(valore[:10])
    except ValueError:
        return valore
    n = (g - oggi).days
    quando = {0: "OGGI", 1: "domani", 2: "dopodomani", -1: "ieri"}.get(n) or (f"tra {n} giorni" if n > 0 else f"{-n} giorni fa")
    if scade and n < 0:
        quando = f"SCADUTO da {-n} giorni"
    detto = valore[:10] if iso else f"{g.day} {_MESI[g.month - 1]} {g.year}"   # il codice della data solo quando serve per scriverla
    return detto + (f" ore {valore[11:16]}" if len(valore) > 10 else "") + f" ({_GIORNI[g.weekday()]}, {quando})"


_SCADE = {"revisione", "assicurazione", "bollo", "tachigrafo", "disdetta", "incarico_fino", "documento_scade", "fino", "scade", "termine", "garanzia_fino", "revisione", "tagliando", "fine_prevista", "certificato", "scadenza", "prossima"}


def _num(n) -> str:
    n = round(float(n), 2)
    return f"{n:.2f}".rstrip("0").rstrip(".").replace(".", ",") if n % 1 else str(int(n))


def riga(modulo: str, scheda: str, r: dict, nomi: dict, oggi: date, con_id: bool = True, liv: str = "gestisce") -> str:
    """Una riga in parole: nomi al posto dei codici, date col giorno e quanto manca, niente campi vuoti."""
    v, pezzi = r["valori"], []
    for c in team_schede.campi_visibili(modulo, scheda, liv):
        x = v.get(c["id"])
        if x in (None, "", []) or c["tipo"] in ("foto", "firma"):
            continue
        if c["tipo"] in ("rif", "persona"):
            x = nomi.get(x) or ("(non più in elenco)" if c["tipo"] == "rif" else x)
        elif c["tipo"] in ("data", "data_ora"):
            x = _giorno(str(x), oggi, c["id"] in _SCADE, con_id)
        elif c["tipo"] == "spunta":
            x = "sì" if x else "no"
        elif c["tipo"] == "euro":
            x = _num(x) + " €"
        elif c["tipo"] == "numero":
            x = _num(x)
        pezzi.append(f"{c['id'] if con_id else c['nome']}: {' '.join(str(x).split())[:1500 if c['id'] == 'testo' else 300]}")
    # le spunte non messe contano come «no»: «pagato» vuoto vuol dire non pagato
    pezzi += [f"{c['id'] if con_id else c['nome']}: no" for c in team_schede.campi_visibili(modulo, scheda, liv) if c["tipo"] == "spunta" and v.get(c["id"]) is None]
    if modulo == "magazzino" and isinstance(v.get("minimo"), (int, float)) and (v.get("quantita") or 0) < v["minimo"]:
        pezzi.append("SOTTO LA SCORTA MINIMA")
    if modulo in ("listino", "food_cost"):
        costo, vende = v.get("acquisto" if modulo == "listino" else "costo"), v.get("vendita" if modulo == "listino" else "prezzo")
        if costo is not None and vende:
            pezzi.append(f"guadagno: {_num(vende - costo)} €")
            if modulo == "food_cost":
                pezzi.append(f"il costo è il {_num(round(100 * costo / vende, 1))}% del prezzo")
    if modulo == "immobili" and v.get("mq") and v.get("prezzo"):
        pezzi.append(f"al metro quadro: {_num(v['prezzo'] / v['mq'])} €")
    if modulo == "computo" and v.get("quantita") is not None and v.get("prezzo") is not None:
        pezzi.append(f"totale voce: {_num(v['quantita'] * v['prezzo'])} €")
    return "- " + (f"[id {r['id']}] " if con_id else "") + "; ".join(pezzi)


# --------------------------------------------------------------------------------------------- i conti gia' fatti
_CHIUSE = {"vinta", "persa", "chiuso", "chiusa", "consegnato", "arrivato", "risolta", "fatto", "annullata", "non presentati"}
_SOMMABILI = {"importo", "totale", "valore", "premio", "provvigione", "budget", "ore"}


def conti(username: str, modulo: str, scheda: str, righe: list[dict], liv: str, nomi: dict, oggi: date) -> list[str]:
    """Le somme che chiede chi lavora, fatte dal programma sulle righe date."""
    campi = {c["id"]: c for c in team_schede.campi_visibili(modulo, scheda, liv)}
    vv, uscita = [r["valori"] for r in righe], []
    if not vv:
        return uscita
    if modulo == "magazzino":
        sotto = [v for v in vv if isinstance(v.get("minimo"), (int, float)) and (v.get("quantita") or 0) < v["minimo"]]
        return [f"sotto la scorta minima: {len(sotto)}" + (" (" + ", ".join(f"{v.get('descrizione')}: {_num(v.get('quantita') or 0)} su un minimo di {_num(v['minimo'])}" for v in sotto[:15]) + ")" if sotto else "")]
    if modulo in ("listino", "impianti", "clienti"):
        return uscita
    if modulo == "prenotazioni":
        per: dict[str, list] = {}
        for v in vv:
            if v.get("stato") not in ("Annullata", "Non presentati"):
                per.setdefault(str(v.get("quando") or "")[:10], []).append(v.get("persone") or 0)
        return [f"coperti confermati per {_giorno(g, oggi)}: {_num(sum(p))} in {len(p)} prenotazioni" for g, p in sorted(per.items()) if g][:8]
    if (modulo, scheda) == ("corsi", "corsi"):
        iscritti = [str(x["valori"].get("corso")) for x in team_schede.elenca(username, "corsi", "iscritti", limite=500)["righe"]]
        return [f"{r['valori'].get('nome')}: {iscritti.count(r['id'])} iscritti" + (f", {_num(r['valori']['posti'] - iscritti.count(r['id']))} posti liberi su {_num(r['valori']['posti'])}" if r["valori"].get("posti") is not None else "") for r in righe[:12]]
    if modulo == "computo":
        per_c: dict[str, float] = {}
        for v in vv:
            per_c[nomi.get(v.get("cantiere"), "")] = per_c.get(nomi.get(v.get("cantiere"), ""), 0) + (v.get("quantita") or 0) * (v.get("prezzo") or 0)
        return [f"totale del computo {c}: {_num(t)} €" for c, t in per_c.items()]
    if modulo == "conti" and scheda != "movimenti":   # le persone e le spese fisse hanno il loro totale in team_conti.lista
        return uscita
    if modulo == "conti":
        dentro, fuori = (sum(v.get("importo") or 0 for v in vv if v.get("verso") == x) for x in ("Entrata", "Uscita"))
        return [f"entrate {_num(dentro)} €, uscite {_num(fuori)} €, differenza {_num(dentro - fuori)} €"]
    somme = [c for c in campi if c in _SOMMABILI and campi[c]["tipo"] in ("euro", "numero")]

    def somma(gruppo) -> str:
        return "".join(f", {campi[c]['nome'].lower()} {_num(sum(v.get(c) or 0 for v in gruppo))}" + (" €" if campi[c]["tipo"] == "euro" else "") for c in somme if any(v.get(c) for v in gruppo))
    stato = next((c for c in ("stato", "fase", "reso") if c in campi), "")
    if stato and stato != "reso":
        aperte = [v for v in vv if str(v.get(stato) or "").lower() not in _CHIUSE]
        uscita.append(f"ancora aperte: {len(aperte)} su {len(vv)}{somma(aperte)}")
    spunta = next((c for c in ("da_fatturare", "fatturata", "fatturato", "pagato", "fatta", "confermato", "da_preventivare", "conforme") if c in campi), "")
    if spunta:
        for vale, detto in ((True, "sì"), (False, "no")):
            gruppo = [v for v in vv if bool(v.get(spunta)) is vale]
            if gruppo:
                uscita.append(f"{campi[spunta]['nome'].lower()} {detto}: {len(gruppo)}{somma(gruppo)}")
    if not uscita and somme and len(vv) > 1:
        uscita.append(f"in tutto {len(vv)}{somma(vv)}")
    return uscita


# Un piatto saltato o di troppo qui fa male a qualcuno: chi e' senza e chi no lo dice il programma, non l'AI (25/12/2026). Per ogni
# allergene: come lo si chiama nella domanda, e le parole che lo tradiscono fra gli ingredienti.
_ALLERGENI = {
    "glutine": (r"glutine|celiac", r"glutin|frument|\bgrano\b(?! saraceno)|farin\w*+(?! di (?:riso|mais|ceci|castagn))|semol|spaghett|\bpasta\b|tagliatell|lasagn|gnocch|ravioli|tortell|pane\b|pangrattat|\borzo\b|\bfarro\b|segale|cous ?cous|seitan|\bbirra\b|cereali"),
    "latte": (r"\blatte\b|lattosio|latticin", r"\blatte\b|lattosio|latticin|\bpanna\b|burro|formagg|mozzarell|parmigian|\bgrana\b|pecorino|ricott|mascarpon|yogurt|besciamell|gorgonzol|stracciatell|burrat|provol|scamorz"),
    "uova": (r"\buov[ao]\b", r"\buov[ao]\b|maiones|tuorl|album[ei]"),
    "pesce": (r"\bpesce\b", r"\bpesc[ei]\b(?! noc)|tonno|salmon|acciug|alici|baccal|merluzz|branzin|\borata\b|sgombr"),
    "crostacei": (r"crostace", r"crostace|gamber|scamp[io]|aragost|granch|astic[ei]"),
    "molluschi": (r"mollusch", r"mollusc|cozz[ae]|vongol|calamar|\bpolpo\b|seppi|totan|capesant"),
    "frutta a guscio": (r"frutta (?:a guscio|secca)|\bnoc[ie]\b|nocciol|mandorl|pistacch", r"frutta (?:a guscio|secca)|\bnoc[ie]\b(?! moscata)|nocciol|mandorl|pistacch|anacard|pecan|macadamia"),
    "arachidi": (r"arachid", r"arachid"), "soia": (r"\bsoia\b", r"\bsoia\b|tofu|edamame|\bmiso\b"), "sesamo": (r"sesamo", r"sesamo|tahin"),
    "sedano": (r"sedano", r"sedano"), "senape": (r"senape", r"senape"), "lupini": (r"lupin[io]", r"lupin[io]"), "solfiti": (r"solfit", r"solfit|\bvino\b"),
}


def allergeni(piatta: str, righe: list[dict]) -> list[str]:
    """Per ogni allergene nominato nella domanda: i piatti senza, quelli con, e quelli di cui non si puo' dire."""
    fuori = []
    for nome, (chiesto, spie) in _ALLERGENI.items():
        if not re.search(chiesto, piatta):
            continue
        senza, con, dubbi = [], [], []
        for r in righe:
            v = r["valori"]
            piatto_, scritti = str(v.get("nome") or "?"), re.sub(r"\b(?:senza|no|privo di|non contiene)\s+\w+", " ", piatto(v.get("allergeni") or ""))
            spia = re.search(rf"(?:{spie})\w*", piatto(v.get("ingredienti") or ""))
            if re.search(spie, scritti):
                con.append(piatto_)
            elif spia:
                dubbi.append(f"{piatto_} (fra gli ingredienti c'è «{spia[0]}», ma fra gli allergeni {nome} non è scritto)")
            elif not piatto(v.get("allergeni") or "").strip():
                dubbi.append(f"{piatto_} (allergeni non scritti)")
            else:
                senza.append(piatto_)
        fuori.append(f"{nome.upper()}, dilli tutti: senza: {', '.join(senza) or 'nessuno'}; con: {', '.join(con) or 'nessuno'}"
                     + (f"; da controllare in cucina, non dire che sono senza: {', '.join(dubbi)}" if dubbi else ""))
    return fuori


def _fatture(username: str, parole: set[str], piatta: str, oggi: date) -> str:
    try:
        r = team_fatture.elenco(username)
    except ValueError:
        return ""
    documenti, s = r["documenti"], r["riassunto"]
    testa = "PREVENTIVI E FATTURE"
    if s:
        testa += f" (ancora da incassare {_num(s.get('da_incassare', 0))} €, di cui scaduti {_num(s.get('scadute', 0))} € in {s.get('n_scadute', 0)} fatture)"
    if r["livello"] != "gestisce":  # se no «nessuna fattura» sembrava «nessuno vi deve soldi»
        testa += " (questa persona vede solo i preventivi: fatture e incassi li vede chi gestisce il Team; non dire che non ce ne sono)"
    if not documenti:
        return testa + ": nessun documento."
    suoi = [d for d in documenti if parole & radici(d["cliente"])]
    aperte = [d for d in documenti if d["tipo"] == "fattura" and d["resta"] > 0 and d["stato"] in ("emessa", "in parte", "scaduta")]
    scelti = suoi or (sorted(aperte, key=lambda d: d["scadenza"] or "9999") if not re.search(r"preventiv|fatturat[oa] (?:a|in|nel|ques)", piatta) or re.search(r"pag|incass|scadut|dev", piatta) else documenti)
    righe = [] if suoi or not parole else ["(per questo cliente non c'è ancora nessun documento; gli altri sono:)"]
    for d in scelti[:_RIGHE]:
        righe.append(f"- {d['tipo']} {d['numero_leggibile']} a {d['cliente']}, del {_giorno(d['data'], oggi).split(' (')[0]}, {d['oggetto'] + ', ' if d['oggetto'] else ''}totale {_num(d['totale'])} €, "
                     + (f"da pagare ancora {_num(d['resta'])} €, " if d["tipo"] == "fattura" and d["resta"] else "") + d["nome_stato"].lower()
                     + (f", scadenza {_giorno(d['scadenza'], oggi, d['stato'] == 'scaduta')}" if d["tipo"] == "fattura" and d["scadenza"] else ""))
    return testa + ":\n" + "\n".join(righe or ["- nessuno"]) + (f"\n(altri {len(scelti) - _RIGHE})" if len(scelti) > _RIGHE else "")


def _sguardo(username: str, usabili: list[str], oggi: date) -> list[str]:
    """Quello che ha una data vicina, in tutte le schede, e quello che sta finendo."""
    t = team.con_jack(username)
    righe = [f"- {x['nome_modulo']}: {x['titolo']}, {x['testo']}: {_giorno(x['data'], oggi, True)}" for x in team_schede.scadenze(t, oggi, 14, username)[:40]]
    for m in usabili:   # appuntamenti, prenotazioni e consegne della settimana: hanno un giorno, ma non una scadenza
        for s in team_catalogo.MODULI[m].get("schede", {}) if m in ("agenda", "prenotazioni", "consegne", "turni") else ():
            r = leggi(username, m, s)
            vicine = sorted((x for x in r["righe"] if _piu_vicina(m, s, x, oggi) <= 7), key=lambda x: _piu_vicina(m, s, x, oggi))
            righe += [f"- {team_catalogo.MODULI[m]['nome']}: " + riga(m, s, x, r["etichette"], oggi, False, r["livello"])[2:] for x in vicine[:12]]
    pezzi = ["DA FARE E IN SCADENZA, nei prossimi 14 giorni o già passato:\n" + "\n".join(righe or ["- niente"])]
    if "magazzino" in usabili:
        r = leggi(username, "magazzino", "articoli")
        pezzi += ["MAGAZZINO, " + x for x in conti(username, "magazzino", "articoli", r["righe"], r["livello"], r["etichette"], oggi)]
    return pezzi


# --------------------------------------------------------------------------------------------- cosa c'entra con la domanda
def _piu_vicina(modulo: str, scheda: str, r: dict, oggi: date) -> int:
    """Prima quello che sta per succedere, poi il passato piu' recente."""
    for c in team_schede.definizione(modulo, scheda)["campi"]:
        if c["tipo"] in ("data", "data_ora") and c["id"] not in ("installato", "rilasciato", "venduto", "ultima", "inizio"):
            try:
                n = (date.fromisoformat(str(r["valori"].get(c["id"]) or "")[:10]) - oggi).days
                return n if n >= 0 else 1000 - n
            except ValueError:
                continue
    return 5000


def leggi(username: str, modulo: str, scheda: str) -> dict:
    """Tutte le righe che la persona puo' vedere. Un'auto si chiama col modello («la Golf»), non solo con la targa."""
    r = team_schede.elenca(username, modulo, scheda, limite=team_schede.MAX_RIGHE, tetto=team_schede.MAX_RIGHE)
    if modulo == "lavori_officina" and r["righe"]:
        try:
            auto = team_schede.elenca(username, "veicoli", "veicoli", limite=team_schede.MAX_RIGHE, tetto=team_schede.MAX_RIGHE)
        except ValueError:
            return r
        for x in auto["righe"]:
            v = x["valori"]
            if x["id"] in r["etichette"]:
                r["etichette"][x["id"]] = " ".join(filter(None, (v.get("targa"), v.get("modello"), "di " + auto["etichette"][v["cliente"]] if auto["etichette"].get(v.get("cliente")) else "")))
    return r


def titolo(modulo: str, scheda: str, r: dict) -> str:
    return " ".join([team_schede.titolo_riga(modulo, scheda, r["valori"]), *(str(r["valori"].get(k) or "") for k in ("modello", "matricola", "codice"))])


def testo_riga(modulo: str, scheda: str, r: dict, nomi: dict) -> str:
    return " ".join(nomi.get(x, x) if isinstance(x, str) else "" for x in r["valori"].values() if not isinstance(x, (list, bool)))


def somiglianti(modulo: str, scheda: str, righe: list[dict], nomi: dict, cercate: set[str]) -> list[dict]:
    """Le righe che nominano piu' parole della domanda (le migliori e basta)."""
    punti = [(len(cercate & radici(testo_riga(modulo, scheda, r, nomi))), r) for r in righe]
    alto = max((p for p, _ in punti), default=0)
    return [r for p, r in punti if p == alto] if alto else []


def guarda(domanda, username: str, oggi: date | None = None, prima: str = "") -> Guardato:
    """Quello che nel Team c'entra con la domanda. prima: il messaggio di prima dell'utente, per «e la Bianchi?»."""
    if not username or not isinstance(domanda, str) or not 3 <= len(domanda) <= 1500:
        return Guardato()
    t = team.con_jack(username)
    if not t or not team.attivo(t):
        return Guardato()
    oggi = oggi or team_schede.oggi_in_italia()
    piatta = piatto(domanda)
    if prima and (len(piatta.split()) <= 6):
        piatta += " " + piatto(prima)[:400]
    cercate = radici(piatta)
    usabili = [m for m in t["moduli"] if m in team_catalogo.MODULI and team.livello(t, username, m) != "niente"]
    chiamati = [m for m in _MODULI if _MODULI[m].search(piatta)]
    testo_da_fare = bool(_TESTO_DA_FARE.search(piatta)) and not ("verbali" in usabili and re.search(r"\bscrivi (?:il|un) verbale ?:.{15}", piatta))   # detto che cosa si e' deciso, e' una riga da scrivere
    scrive = not testo_da_fare and bool(_ORDINE.search(piatta) or "?" not in domanda and _COI_PREZZI.search(piatta) or "?" not in domanda and not _DOMANDA.search(piatta) and _SUCCESSO.search(piatta))
    sapere = bool(_SAPERE.search(piatta))
    try:
        clienti = {p for c in team_schede.scelte_rif(username, "clienti.clienti") for p in radici(c["nome"])}
    except ValueError:
        clienti = set()
    nomi_detti = cercate & clienti
    # «Quanti kWp fanno 14 pannelli da 430 watt?»: il conto e' tutto nella domanda, le schede non c'entrano
    if not scrive and not nomi_detti and (len(re.findall(r"\d+", piatta)) >= 2 or re.match(r"(?:un|una|uno|con|se|compro|fattura di)\b[^?]*\d", piatta)) and not re.search(r"\babbiamo\b|\bnostr|\bce l'ho\b|\bho\b", piatta):
        sapere = True
    # le parole che dicono di che modulo si parla non sono il nome di una riga: «trattative» trovava solo quelle in fase «Trattativa»
    cercate = {c for c in cercate if c in clienti or not any(_MODULI[m].search(p) for m in chiamati for p in _parole(piatta) if radice(p) == c)}
    if chiamati:   # «quante richieste sono ancora aperte?»: anche quelle «In corso», non solo quelle con scritto «Aperta»
        cercate -= {radice(p) for p in ("aperta", "aperte", "aperti", "aperto")} - clienti
    blocchi, trovato = [], False
    for m in usabili:
        if m == "fatture":
            continue
        liv = team.livello(t, username, m)
        for s in team_catalogo.MODULI[m].get("schede", {}):
            if m not in chiamati and not (nomi_detti and (m == "clienti" or scrive)) and not cercate:
                continue
            r = leggi(username, m, s)
            nomi = r["etichette"]
            simili = somiglianti(m, s, r["righe"], nomi, cercate) if cercate else []
            # una parola sola in comune, in un modulo che non c'entra con le altre parole, e' un caso («pressione», «cambio»)
            if m not in chiamati and not (simili and (nomi_detti & radici(" ".join(testo_riga(m, s, x, nomi) for x in simili[:3])) or max(len(cercate & radici(testo_riga(m, s, x, nomi))) for x in simili[:1]) >= 2
                                                      or any(cercate & radici(titolo(m, s, x)) for x in simili[:5]))):
                continue
            blocchi.append((m, s, liv, r["righe"], nomi, simili))
            trovato = trovato or bool(simili)
    fatture = "fatture" in usabili and ("fatture" in chiamati or bool(nomi_detti) and not blocchi)
    chiesti = [m for m in chiamati if m in usabili]
    assume = _assumere(t, username, piatta, usabili, oggi) if not (scrive and team_mestieri.ordine_di_scrivere(piatta)) else ""
    if assume:
        return Guardato(True, f"\n\n{INIZIO}. Oggi è {_GIORNI[oggi.weekday()]} {oggi.isoformat()}.\n{assume}\n{_ASSUME}]", False, nomi_detti)
    if subito := _da_segnare(t, username, domanda, piatta, usabili) or _incassato(username, piatta, usabili, oggi) or _carte(t, username, piatta, usabili, oggi):
        return Guardato(True, f"\n\n{INIZIO}. Oggi è {_GIORNI[oggi.weekday()]} {oggi.isoformat()}.\n{subito[0]}]", subito[1], nomi_detti)
    # «Quanto costa un volo per Parigi?»: una parola di tutti i giorni non basta, ci vuole una riga che c'entra o «i nostri»
    chiari = _DI_TUTTI.sub(" ", piatta)
    del_team = any(_MODULI[m].search(chiari) for m in chiesti) or _NOSTRO.search(piatta)
    suo = bool(not sapere and (chiesti and del_team and (scrive or _SUE.search(piatta)) or nomi_detti or testo_da_fare and chiesti or trovato and (scrive or _SUE.search(piatta))
                               or chiamati and re.search(r"\babbiamo\b|\bnostr|\bdobbiamo\b", piatta)) or sapere and nomi_detti)
    cons = team_consigli.Consiglio() if sapere and not nomi_detti and not re.search(r"\d.*(?:euro|€|mila)", piatta) else team_consigli.consiglia(t, username, piatta, oggi)
    if _DI_FUORI.search(piatta) and not nomi_detti and not cons.testo:
        return Guardato()
    if insieme := not sapere and bool(_INSIEME.search(piatta)):   # «fammi il punto» non e' un ordine di scrivere
        scrive = False
    padrone = team_consigli.puo(t, username)
    if not padrone and not nomi_detti and (_DA_PAGARE_LORO.search(piatta) or not suo and _CONTI_DELL_AZIENDA.search(piatta)):
        return Guardato(True, f"\n\n{INIZIO}: i conti dell'azienda (fatturato, entrate, uscite, cose da pagare) chi scrive non li può vedere col suo ruolo. Dillo in una frase gentile: li vede chi gestisce il Team. Niente numeri.]", False, nomi_detti)
    scheda_conti = team_conti.dove_scrivere(piatta) if padrone and "?" not in domanda else ""
    da_leggere = team_conti.cosa_legge(piatta) if padrone and not scheda_conti and not scrive and "acquisto" not in cons.che else ""
    if scheda_conti or da_leggere:   # i dati vanno scritti o letti nella loro scheda, senza il parere sull'attivita' intorno
        if scheda_conti == "personale" and re.search(r"\bnett[oi]\b", piatta):   # un'AI scriveva il netto come costo: il conto dell'azienda veniva falsato
            return Guardato(True, f"\n\n{INIZIO}: ha detto lo stipendio NETTO, che non è quanto la persona costa all'azienda: con contributi e tasse costa molto di più. Non scrivere niente adesso e non stimare tu la cifra. "
                                  "Spiegalo in una frase e chiedi quanto costa al mese tutto compreso: lo sa il consulente del lavoro, o sta nel prospetto del costo del personale. Quando lo dice, lo scrivi tu.]", False, nomi_detti)
        testo = team_conti.da_scrivere(t, scheda_conti, oggi) if scheda_conti else team_conti.lista(t, da_leggere, oggi)
        return Guardato(True, f"\n\n{INIZIO} dell'utente: dati veri, letti adesso dalle sue schede. Oggi è {_GIORNI[oggi.weekday()]} {oggi.isoformat()}.\n{testo}\n{_SCRIVE if scheda_conti else _LEGGE}]", bool(scheda_conti), nomi_detti)
    segna_conti = padrone and not cons.testo and "?" not in domanda and bool(_MOVIMENTO.search(piatta))
    if not suo and not insieme and not cons.testo and not segna_conti:
        return Guardato(nomi=nomi_detti)
    if cons.testo:
        nuova = "pagare" in cons.che and "?" not in domanda and not _DOMANDA.search(piatta)
        scrive = nuova or scrive and not cons.che & {"idee", "concorrenti", "acquisto"}
        blocchi = [b for b in blocchi if (b[0] in chiamati and b[0] not in ("conti", "da_pagare") or b[5] and b[0] == "conti") and not cons.che & {"idee", "concorrenti", "acquisto"}][:2]
        fatture = fatture and not cons.che & {"idee", "concorrenti", "acquisto", "pagare"}
    if segna_conti:
        scrive = True
    if scrive and re.search(r"\bpreventiv|\bfattur", piatta):   # per un preventivo servono il cliente, i prezzi e il lavoro fatto: appuntamenti e consegne distraggono
        blocchi = [b for b in blocchi if b[0] in ("clienti", "listino", "rapportini", "sopralluoghi", "computo")]
    # spese fisse, persone e bilanci arrivano con le loro domande (team_conti): accanto a un movimento distraggono
    blocchi = [b for b in blocchi if b[0] != "conti" or b[1] == "movimenti" or b[5]]
    pezzi = [_fatture(username, nomi_detti, piatta, oggi)] if fatture or insieme and "fatture" in usabili else []
    if cons.testo:
        pezzi = [cons.testo, *pezzi]
    if segna_conti:
        pezzi = ["ENTRATE E USCITE: segna questo movimento SUBITO nella scheda conti.movimenti (c'è, si può scrivere): strumento team_schede con azione aggiungi, modulo conti, scheda movimenti, valori (descrizione, importo, verso Entrata o Uscita, categoria in una parola, data se non è oggi).", *pezzi]
    if insieme:
        pezzi = [*_sguardo(username, usabili, oggi), *pezzi]
        blocchi = [b for b in blocchi if b[5]]
    # prima i moduli chiamati per nome con una riga che c'entra, poi gli altri chiamati, poi le somiglianze
    blocchi.sort(key=lambda b: (b[0] not in chiamati, not b[5], b[0] == "clienti"))
    for m, s, liv, righe, nomi, simili in blocchi[:7]:
        d = team_catalogo.MODULI[m]
        testa = f"{d['nome'].upper()}" + (f" / {d['schede'][s]['nome']}" if len(d["schede"]) > 1 else "") + f" (scheda {m}.{s}, {len(righe)} righe finora)"
        if scrive:
            serve = [c["id"] for c in d["schede"][s]["campi"] if c.get("obbligatorio")]
            tutti = [c["id"] for c in team_schede.campi_visibili(m, s, liv) if c["id"] not in serve and c["tipo"] not in ("foto", "firma")]
            testa += f" [per una riga nuova basta: {', '.join(serve) or 'un campo qualsiasi'}; facoltativi, da non chiedere: {', '.join(tutti)}]"
        if not righe:
            pezzi.append(testa + ": vuota.")
            continue
        if m == "clienti" and not simili and re.search(r"(?<=[a-zà-ù,'] )[A-Z][a-zà-ù]{2,}|'[A-Z][a-zà-ù]{2,}", domanda):   # un nome che non c'e': i telefoni degli altri non c'entrano
            pezzi.append(testa + ": nessun cliente con quel nome. Ci sono: " + ", ".join(titolo(m, s, x).strip() for x in righe[:20]) + ".")
            continue
        mostrate = simili if simili and len(simili) < len(righe) and not (m == "menu" and _MODULI[m].search(piatta)) else righe   # «allergico al latte»: servono i piatti senza
        if m in ("magazzino", "listino", "clienti") and not simili:
            mostrate = [x for x in righe if m == "magazzino" and isinstance(x["valori"].get("minimo"), (int, float)) and (x["valori"].get("quantita") or 0) < x["valori"]["minimo"]] or righe[:12]
        mostrate = sorted(mostrate, key=lambda x: _piu_vicina(m, s, x, oggi))
        fatti = conti(username, m, s, mostrate if simili and m != "magazzino" else righe, liv, nomi, oggi)
        if m == "menu":
            fatti = [*fatti, *allergeni(piatta, righe)]
        if len(mostrate) < len(righe) and re.search(r"\bquant[ie]\b|\bin tutto\b|\btotale\b", piatta):   # «quanti articoli abbiamo?»: contava solo quelle mostrate
            fatti = [f"{len(righe)} righe in tutto in questa scheda; qui sotto solo {len(mostrate)}", *fatti]
        tante = _RIGHE if m in chiamati else 6
        pezzi.append(testa + (", solo quelle che c'entrano" if len(mostrate) < len(righe) else "") + ":\n"
                     + "\n".join([*(f"  Conto già fatto: {x}." for x in fatti), *(riga(m, s, x, nomi, oggi, scrive, liv) for x in mostrate[:tante])])
                     + (f"\n(ce ne sono altre {len(mostrate) - tante})" if len(mostrate) > tante else ""))
    spenti = [team_catalogo.MODULI[m]["nome"] for m in chiamati if m not in usabili and m not in ("conti", "lavori_officina", "food_cost", "garanzie", "produzione", "listino")] if not chiesti else []
    if "conti" in chiamati and "conti" not in usabili and not segna_conti and re.search(r"\bspes|\bspendiamo|\buscit", piatta):
        spenti = ["Conti"]
        pezzi = [cons.testo] if cons.testo else []
    if spenti and not cons.testo:
        pezzi.append("Non ci sono dati su questo: il modulo «" + "», «".join(spenti[:2]) + "» non è acceso, o non è tra i suoi. Dillo, e di' che si accende in Team › Impostazioni › Moduli.")
    if not pezzi:
        return Guardato(suo=bool(nomi_detti), nomi=nomi_detti, scrive=scrive)
    corpo = ""
    for p in pezzi:   # i primi contano di piu': gli ultimi si accorciano a righe intere
        spazio = _MASSIMO - len(corpo)
        if spazio < 200:
            break
        corpo += "\n" + (p if len(p) <= spazio else p[:spazio].rsplit("\n", 1)[0] + "\n(altre righe non mostrate: usa team_schede)")
    conosciuti = [c["nome"] for c in team_schede.scelte_rif(username, "clienti.clienti") if nomi_detti & radici(c["nome"])][:5] if nomi_detti else []
    noto = f"\nNella scheda Clienti ci sono già: {', '.join(conosciuti)}." if conosciuti else ""
    if scrive and posta_pronta.solo_mail(domanda):   # «scrivi al Bar Olmi per email che passo giovedì»: non e' una riga da scrivere nelle schede
        scrive, posta = False, True
    else:
        posta = False
    fine = (_POSTA if posta else _SCRIVE if scrive else _CONSIGLIA if cons.testo else _TESTO if testo_da_fare else _LEGGE) + "]"
    return Guardato(True, f"\n\n{INIZIO} dell'utente: dati veri, letti adesso dalle sue schede. Oggi è {_GIORNI[oggi.weekday()]} {oggi.isoformat()}.{noto}{corpo}\n{fine}", scrive, nomi_detti, cons.cerca, bool(cons.testo) and not scrive)


_SCADE_IL = re.compile(r"\b(?:scad(?:e|ono|enza|ra)|vale fino|valid[oa] fino|da rinnovare|rinnovat[oa]|da rifare)\b")
_QUANDO = re.compile(r"\d|\b(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b")
_CARTA = re.compile(r"\b(?:durc|dvr|pos|patent(?:e|ino)|attestat[oi]|assicurazion[ei]|polizza|visit[ae] medic\w+|estintor[ei]|certificat[oi]|licenz[ae]|autorizzazion[ei]|haccp|cqc|scia|iscrizione all.albo|taratur[ae]|verifica del)\b")
_UN_MEZZO = re.compile(r"\b(?:furgon[ei]|camion|autocarr\w+|auto|macchina|daily|ducato|motrice|rimorchi\w*|trattor[ei]|targa)\b|\b[a-z]{2} ?\d{3} ?[a-z]{2}\b")
_CASSA = re.compile(r"\b(?:incassat\w+|incassi|incasso|chiusura (?:di |della )?cassa|in cassa)\b")
_CHE_CARTE = re.compile(r"\b(?:qual[ei]|che|cosa|elenc\w+)\b.{0,40}\b(?:document[oi]|carte|attestat[oi]|autorizzazioni|permessi)\b.{0,60}\b(?:occhio|serv\w+|aver\w*|abbiamo|dobbiamo|deve|rinnovar\w*|scad\w+|obbligator\w+|tener\w*|necessari)\b|\bcosa (?:c'e|abbiamo|devo|dobbiamo) (?:da )?rinnovare\b")


def leggi_clienti_detti(username: str, usabili: list[str], piatta: str) -> bool:
    """Nella frase c'e' il nome intero di un suo cliente: allora «ordine a…» parla di lui."""
    return "clienti" in usabili and any(n and re.search(rf"\b{re.escape(n)}\b", piatta) for r in leggi(username, "clienti", "clienti")["righe"] if (n := piatto(r["valori"].get("nome") or "")))


def _da_segnare(t: dict, username: str, domanda: str, piatta: str, usabili: list[str]) -> tuple[str, bool] | None:
    """L'incasso di oggi e la scadenza di un documento: vanno nella loro scheda. Le AI li mettevano nei Conti o in un promemoria (25/12/2026)."""
    if "?" in domanda or _DOMANDA.search(piatta) or team_mestieri.parla_di_assumere(piatta):
        return None
    if "incassi" in usabili and _CASSA.search(piatta) and re.search(r"\d", piatta) and not re.search(r"\bfattur|\bpreventiv|\bda pagare\b", piatta):
        return ("È la chiusura di cassa di un giorno: scrivila SUBITO, una volta sola, con team_schede azione aggiungi, modulo incassi, scheda giorni, valori: data (oggi se non dice altro), contanti, carte, altro (buoni, app, consegne), scontrini. "
                "Se dice una cifra sola senza dire come, mettila in contanti e dillo. Non scrivere niente in conti.movimenti: entra nei Conti da sola. Poi conferma in una riga col totale del giorno.", True)
    if "cantieri" in usabili and re.search(r"\bcantiere\b.{0,60}:.{4}", piatta) and not re.search(r"\bnuovo cantiere\b|\b(?:apri|crea|aggiungi|chiudi)\w* (?:il |un )?cantiere\b", piatta):
        righe = "; ".join(f"{r['valori'].get('nome')} (id {r['id']})" for r in leggi(username, "cantieri", "cantieri")["righe"][:30])
        return (f"È il lavoro di un giorno in un cantiere: scrivilo SUBITO con team_schede azione aggiungi, modulo cantieri, scheda giornale, valori: data (oggi se non dice altro), cantiere, fatto, persone. Cantieri che ci sono: {righe or 'nessuno'}. "
                "Usa quello che c'entra. Se non c'è, servono DUE scritture: prima il cantiere in cantieri.cantieri, poi la riga in cantieri.giornale. Finché la seconda non c'è, il giornale non è aggiornato.", True)
    if "ordini_fornitori" in usabili and re.search(r"\b(?:prepara|fai|fammi|crea|scrivi|segna|aggiungi)\w* (?:un |l')ordine (?:a|al|allo|alla|alle|ai|agli|all')\b(?! (?:nome|cura)\b)", piatta) and not leggi_clienti_detti(username, usabili, piatta):
        return ("È un ordine da fare a un FORNITORE (non a un cliente: non cercarlo tra i clienti): scrivilo SUBITO con team_schede azione aggiungi, modulo ordini_fornitori, scheda ordini, col nome del fornitore e le cose come le ha dette lui, stato = Da mandare. "
                "Prezzo, contatto e consegna sono facoltativi: non chiederli. L'ordine è solo preparato: non dire che è stato mandato.", True)
    if "rifiuti" in usabili and re.search(r"\d", piatta) and re.search(r"\b(?:ritirat[oiae]|portat[oiae] via|smaltit[oiae])\b.*\b(?:oli[oi]|filtr[oi]|batteri[ae]|rifiut[oi]|gomme|pneumatic[oi]|esaust[oiae]|chil[oi]|kg)\b", piatta):
        return ("Sono rifiuti portati via: scrivilo SUBITO con team_schede azione aggiungi, modulo rifiuti, scheda ritiri, valori: data (oggi se non dice altro), rifiuto, kg, verso = Scarico; ritirato_da e formulario solo se li dice. "
                "Conferma in una riga e ricorda che il registro ufficiale resta quello del RENTRI.", True)
    if _SCADE_IL.search(piatta) and _QUANDO.search(piatta):
        if "mezzi" in usabili and _UN_MEZZO.search(piatta) and re.search(r"\b(?:revision|assicurazion|bollo|tagliand|tachigraf)", piatta):
            righe = "; ".join(f"{r['valori'].get('targa')} {r['valori'].get('modello') or ''}".strip() + f" (id {r['id']})" for r in leggi(username, "mezzi", "mezzi")["righe"][:30])
            return (f"È la scadenza di un mezzo dell'azienda: scrivila SUBITO nella scheda mezzi.mezzi con team_schede (campi: targa, modello, revisione, assicurazione, bollo, tagliando, tachigrafo). Mezzi che ci sono: {righe or 'nessuno'}. "
                    "Se c'è usa modifica col suo id; se non c'è usa aggiungi, e se non sai la targa chiedila. Il Team avvisa da solo prima della scadenza: niente promemoria.", True)
        if "documenti_azienda" in usabili and _CARTA.search(piatta):
            return ("È un documento che scade: scrivilo SUBITO con team_schede azione aggiungi, modulo documenti_azienda, scheda documenti, valori: cosa, scade (AAAA-MM-GG), di_chi solo se l'ha detto: non chiederlo, senza è dell'azienda. "
                    "Il Team avvisa da solo un mese prima: non creare promemoria, e dillo in una riga.", True)
    return None


def _incassato(username: str, piatta: str, usabili: list[str], oggi: date) -> tuple[str, bool] | None:
    """«Quanto abbiamo incassato ieri?»: il totale lo fa il programma, dalle chiusure di cassa. Il mese intero resta al consigliere."""
    if "incassi" not in usabili or not re.search(r"\bquant[oi]\b.{0,40}\b(?:incassat\w*|incasso|cassa|soldi .{0,12}entrati|entrato)\b", piatta) or not re.search(r"\bcassa\b|\boggi\b|\bieri\b|\bsettimana\b", piatta):
        return None
    giorni: dict[str, list[float]] = {}
    for r in leggi(username, "incassi", "giorni")["righe"]:
        v = r["valori"]
        g = giorni.setdefault(str(v.get("data") or "")[:10], [0, 0, 0])
        for i, k in enumerate(("contanti", "carte", "altro")):
            g[i] += v.get(k) or 0
    def somma(dal: date, al: date) -> str:
        dentro = [g for d, g in giorni.items() if dal.isoformat() <= d <= al.isoformat()]
        if not dentro:
            return "nessuna chiusura scritta (non è zero: manca)"
        c, k, a = (round(sum(g[i] for g in dentro), 2) for i in range(3))
        return f"{team_consigli._n(c + k + a)} € in tutto: contanti {team_consigli._n(c)} €, carte {team_consigli._n(k)} €" + (f", buoni, app e consegne {team_consigli._n(a)} €" if a else "") + (f" ({len(dentro)} giorni scritti)" if al != dal else "")
    lunedi = oggi - timedelta(days=oggi.weekday())
    return ("CHIUSURE DI CASSA, conti già fatti:\n" + "\n".join(f"- {nome}: {somma(dal, al)}" for nome, dal, al in (
        ("oggi", oggi, oggi), ("ieri", oggi - timedelta(days=1), oggi - timedelta(days=1)), ("questa settimana, da lunedì", lunedi, oggi),
        ("settimana scorsa", lunedi - timedelta(days=7), lunedi - timedelta(days=1)), ("questo mese", oggi.replace(day=1), oggi)))
        + "\nDi' solo il periodo chiesto, col totale e come è diviso. Se quel giorno manca, dillo e offri di scriverlo.", False)


def _carte(t: dict, username: str, piatta: str, usabili: list[str], oggi: date) -> tuple[str, bool] | None:
    """«Che documenti dobbiamo tenere d'occhio?»: quelli segnati, e quelli che il mestiere di solito ha."""
    if "documenti_azienda" not in usabili or not _CHE_CARTE.search(piatta) or re.search(r"\bclient[ei]\b|\bpratic|\bcantier|\bassum|\bper (?:aprire|avviare|diventare)\b", piatta):
        return None
    r = leggi(username, "documenti_azienda", "documenti")
    liv = team.livello(t, username, "documenti_azienda")
    segnati = "\n".join(riga("documenti_azienda", "documenti", x, r["etichette"], oggi, False, liv) for x in sorted(r["righe"], key=lambda x: str(x["valori"].get("scade") or "9"))[:40])
    return (f"DOCUMENTI E SCADENZE già segnati: {segnati or 'nessuno ancora'}.\nQuelli che un'attività come questa di solito deve tenere d'occhio: {team_mestieri.carte(t['settore'])}.\n"
            "Rispondi con quelli segnati (prima chi scade) e poi con l'elenco di quelli che di solito servono e non sono ancora segnati, uno per riga, senza aggiungerne altri. "
            "Chiudi dicendo che l'elenco preciso lo conferma il consulente, e che basta dirti le date perché tu le segni e il Team avvisi un mese prima.", False)


def scrivi_il_bilancio(username: str, chiesto: str, history: list[dict]) -> Guardato | None:
    """Il bilancio letto un attimo prima, da scrivere nella sua scheda. None se non e' quello che chiede."""
    if not (username and team_conti.bilancio_di_prima(piatto(chiesto), history)):
        return None
    t = team.con_jack(username)
    if not t or not team_consigli.puo(t, username):
        return None
    oggi = team_schede.oggi_in_italia()
    return Guardato(True, f"\n\n{INIZIO}. Oggi è {_GIORNI[oggi.weekday()]} {oggi.isoformat()}.\n«Lo» è il bilancio letto poco fa in questa chat: i numeri sono quelli del tuo messaggio di prima, uguali, comprese "
                          "imposte (campo tasse), merci (acquisti), affitti e utile. "
                          + (f"L'anno è il {anno}: scrivilo adesso, senza richiederlo.\n" if (anno := team_conti.anno_del_bilancio(piatto(chiesto), history)) else "L'anno non si sa: non scrivere, chiedi solo di che anno è.\n") +
                          f"{team_conti.da_scrivere(t, 'bilanci', oggi)}\n{_SCRIVE}]", True, set())


def sugli_altri(domanda: str) -> bool:
    """«Cerca online cosa offrono gli altri della zona»: anche se chiede di cercare, il mestiere e il comune li sa il Team (25/12/2026)."""
    return "concorrenti" in team_consigli.che_chiede(piatto(domanda))


def _assumere(t: dict, username: str, piatta: str, usabili: list[str], oggi: date) -> str:
    """«Scrivi l'annuncio per un cameriere», «che domande faccio al colloquio?»: solo a chi gestisce, coi suoi candidati e le regole."""
    if not team_mestieri.parla_di_assumere(piatta) or not (team.gestisce_team(t, username) or "personale" in usabili):
        return ""
    righe = {"posizioni": [], "candidati": []}
    if "personale" in usabili:
        liv = team.livello(t, username, "personale")
        for s in righe:
            r = leggi(username, "personale", s)
            righe[s] = [riga("personale", s, x, r["etichette"], oggi, False, liv) for x in r["righe"] if x["valori"].get("stato") not in ("Coperta", "Non adatto")]
    resta = None
    if team_consigli.puo(t, username) and re.search(r"\bcost|\bpermett|\bconvien|\bquanto\b", piatta):
        resta = team_consigli.numeri(t, username, oggi)["margine"]
    return team_mestieri.nota_assumere(t["settore"], team_stampe.chi_siamo(t), righe["posizioni"], righe["candidati"], resta, piatta)


_ASSUME = ("Rispondi solo a quello che ha chiesto. Se vuole un annuncio, una mail o una lettera scrivi il testo intero, pronto da usare, chiaro e formale: l'azienda, il ruolo, che cosa farà, che cosa deve avere, orario, contratto e retribuzione, come candidarsi. L'annuncio ha un titolo e una riga per ogni voce, non un blocco unico. "
           "I dati che non sai restano tra [parentesi quadre], senza inventarli, e li elenchi in fondo in una riga. Se chiede le domande per il colloquio danne 8-10, pratiche, adatte a quel mestiere, e nient'altro. Le regole usale in silenzio: non ricopiarle e non elencare quello che non si può chiedere, a meno che lo chieda lui.")
_LEGGE = ("Rispondi con questi dati: i conti e i giorni sono già fatti, non rifarli. Se quello che chiede qui non c'è, dillo chiaro in una frase: non cercarlo sul web, non inventare nomi, "
          "numeri o date. Di' solo quello che ha chiesto: le schede qui sopra che non c'entrano lasciale fuori. Non chiedere quale cliente o quale scheda: è qui sopra.")
_CONTI_DELL_AZIENDA = re.compile(r"\b(?:fatturat\w*|incassat\w*|guadagn\w+|entrate|uscite|bilancio|utile)\b.{0,40}\b(?:abbiamo|azienda|ditta|negozio|capo|attivita|societa|titolare)\b|\b(?:abbiamo|azienda|ditta|negozio|attivita|societa|titolare)\b.{0,40}\b(?:fatturat\w*|incassat\w*|guadagn\w+|entrate|uscite|bilancio|utile)\b")
_DA_PAGARE_LORO = re.compile(r"\b(?:cosa|cose|quanto|quali|bollette|tasse|multe)\b.{0,30}\bda pagare\b.{0,30}\b(?:azienda|ditta|negozio|attivita|societa)\b|\bcosa abbiamo da pagare\b")
_MOVIMENTO = re.compile(r"\b(?:ho|abbiamo) (?:speso|pagato|incassato)\b.*\d|\bsegna\w*\b.*\b(?:spesa|uscita|entrata|incasso)\b|\b(?:spesa|uscita|entrata|incasso) (?:di|da)\b.*\d")
_CONSIGLIA = ("Chi scrive è il padrone dell'attività e vuole un consiglio. I conti qui sopra sono già fatti: usali così come sono, non rifarli e non inventarne altri. Se manca un dato che cambia il parere dillo e chiedilo. "
              "Su tasse, contratti e debiti l'ultima parola è del commercialista: dillo una volta sola, in poche parole.")
_POSTA = ("Vuole mandare una mail: l'indirizzo e i fatti veri sono qui sopra. Nelle schede non c'è niente da scrivere. Se l'indirizzo non c'è, dillo.")
_TESTO = ("Vuole un testo: scrivilo qui, intero e pronto da usare, coi dati veri qui sopra al posto degli spazi vuoti. Quello che manca lascialo tra parentesi quadre e dillo in fondo in una riga.")
_SCRIVE = ("L'utente lavora in questa azienda: prenotazioni, appuntamenti, ordini e iscritti sono i suoi, da scrivere nelle sue schede («Prenota per Rossi» = una prenotazione nuova a nome Rossi). Chiede di scrivere o cambiare qualcosa: fallo SUBITO con lo strumento (team_schede aggiungi o modifica, team_documenti crea per un preventivo). Per cambiare una riga usa il suo id; per i clienti e le "
           "persone basta il nome. Non chiedere conferma né dettagli facoltativi: chiedi solo un dato tra quelli che «bastano», se manca davvero. Una fattura o un preventivo che c'è già non si rifà: «emetti» e «manda» parlano di quello, non crearne un altro. Il prezzo serve solo nei preventivi: per un ordine, un impianto o una pratica scrivi senza. «Aggiunta» o «Modificata» nell'esito vuol dire che è già fatto: non chiedere se farlo. Dopo, di' in una frase che cosa hai scritto. "
           "Se lo strumento non è stato usato, non dire mai di averlo fatto. I codici «id» non si mostrano. Emettere una fattura, mandarla al cliente e cancellare una riga non puoi: lo fa l'utente dalla pagina del Team, dillo.")
FORMA = ("\n\n[COME SCRIVERE LA RISPOSTA (nota dell'app: seguila senza citarla). Prima la risposta, in una frase, coi numeri e i nomi veri. Se sono più cose, un elenco breve, una riga ciascuna. Se chiede un "
         "consiglio: cosa conviene fare e perché, coi suoi numeri. Niente titoli, niente premesse, niente codici interni.]")

FORMA_CONSIGLIO = ("\n\n[COME SCRIVERE LA RISPOSTA (nota dell'app: seguila senza citarla). Prima il parere o l'idea che conta di più, in una frase chiara; se ha chiesto una cosa precisa (quanto resta, se i conti sono giusti), la prima frase è quella risposta, col suo numero. Poi i numeri veri che lo spiegano, pochi. Poi i passi, in ordine, uno per riga. "
                   "Parole semplici, da persona del mestiere, niente frasi fatte e niente codici interni. Lunghezza giusta: si legge in un minuto.]")

# «Ho aggiunto il cliente», «pratica segnata come chiusa» senza che niente sia stato scritto.
_DICE_SCRITTO = re.compile(r"(?i)\b(?:ho|abbiamo)\s+(?:già\s+|appena\s+|anche\s+)?(?:aggiunt|segnat|registrat|aggiornat|creat|modificat|spostat|cambiat|iscritt|prenotat|annullat|chius|mess|inserit|salvat|emess|cancellat|eliminat|rimoss|"
                           r"aumentat|impostat|programmat|fissat|apert|preparat|scritt)[oaie]\b|\b(?:è|sono|e')\s+(?:stat[oaie]\s+|ora\s+|adesso\s+)?(?:aggiunt|segnat|registrat|aggiornat|creat|modificat|spostat|cambiat|iscritt|annullat|inserit|salvat|cancellat|eliminat)[oaie]\b|"
                           r"^\W*(?:fatto|aggiunt[oa]|segnat[oa]|registrat[oa]|aggiornat[oa]|creat[oa]|spostat[oa]|iscritt[oa]|annullat[oa])\b|\b(?:aggiornat|registrat|spostat|segnat|aggiunt|modificat|creat)[oaie]\s+(?:a|con|come|al|alle|correttamente|per)\b", re.M)
ANCHE_ALTRO = re.compile(r"\b(?:mand|invi|spedi|avvis|scrivi(?:gli|le| a)|chiama|telefon|paga(?:re|la|lo|gli)?\b|compra|ricordami|mail\b|whatsapp|messaggi|calendario|promemoria|stamp)")
_NEGA = re.compile(r"(?i)\b(?:non|né|se|quando|dopo che|appena|vuoi che|posso)\b[^.!?\n]{0,40}$")
SCRIVILO = ("(Controllo automatico di Jack, non dell'utente) Hai detto che è scritto nel Team, ma nessuno strumento ha scritto niente: adesso non c'è. Fallo davvero ora con team_schede (aggiungi, o modifica con l'id della riga) "
            "o team_documenti, poi conferma in una frase. Se manca un dato obbligatorio chiedi quello. Se è una cosa che non puoi fare, dillo.")
NON_SCRITTO = "Non l'ho ancora scritto nel Team: riprova, oppure aggiungilo tu dalla pagina del Team."


_CODICE = r"(?<![/\w#=-])(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{12}(?![\w/])"


RISPONDI = "(Controllo automatico di Jack, non dell'utente) Hai ricopiato la nota coi dati invece di rispondere. L'utente non deve vederla: scrivi solo la risposta alla sua domanda, in parole semplici."
NIENTE_RISPOSTA = "Non sono riuscito a preparare la risposta: me lo chiedi di nuovo?"


def senza_nota(testo: str) -> str:
    """Via la nota coi dati, se un'AI l'ha ricopiata nella risposta (25/12/2026): finisce con «]» in fondo a una riga; troncata, va via tutta."""
    i = testo.find(INIZIO)
    if i < 0:
        return testo
    fine = max((m.end() for m in re.finditer(r"\][ \t]*(?=\n|$)", testo[i:])), default=len(testo))
    return (testo[:i].rstrip() + "\n\n" + testo[i + fine:].lstrip()).strip()


def senza_codici(testo: str) -> str:
    """I codici interni delle righe non si fanno vedere: «i rapportini (19f479221b3e e 5dd786b56be7)» -> «i rapportini»."""
    testo = re.sub(r"[`*]*\bteam_(?:schede|documenti|scadenze|chat|tavoli|persone)\b[`*]*", "il Team", testo)   # nemmeno i nomi degli strumenti
    testo = re.sub(r"\bcon il Team\b", "dal Team", testo)
    testo = re.sub(r"(?<=\d)[ \u00a0\u2009\u202f](?=\d{3}(?:,\d{1,2})?[ \u00a0\u2009\u202f]?(?:€|euro\b))", ".", testo)   # «1 852,63 €» -> «1.852,63 €»
    if not re.search(_CODICE, testo):
        return testo
    uno = rf"[`*]*{_CODICE}[`*]*"
    testo = re.sub(rf" ?\((?:id|codic[ei]|ID)?:? ?{uno}(?:(?:, | e |; ){uno})*\)", "", testo)
    return re.sub(rf"(?:,? ?\b(?:id|ID|[Cc]odice)(?: interno)?:? ?)?[ ]?{uno}", "", testo)


def lascia_li(testo: str) -> bool:
    """Gli hanno chiesto di scrivere, non ha scritto e non dice perche': ne' una domanda, ne' un «non», ne' quello che manca."""
    t = re.sub(r"```.*?(?:```|$)", "", testo, flags=re.S)
    if re.search(r"\b(?:la |lo |li |le )?(?:scrivero|segnero|aggiungero|registrero|inseriro)\b(?! (?:appena|quando|solo))", piatto(t)):   # «scriverò subito la multa: a chi è intestata?»
        return True
    if re.search(r"\{\s*[\"']?\w+[\"']?\s*:", t):   # ha scritto i valori dello strumento nella risposta invece di usarlo
        return True
    return bool(t.strip()) and "?" not in t and not re.search(r"\bnon\b|\bmanca\w*|\bserv(?:e|ono)\b|\bdimmi\b|\bnessun", piatto(t))


def dice_scritto(testo) -> str:
    """La frase in cui dice di aver scritto nelle schede, "" se non c'e'."""
    for m in _DICE_SCRITTO.finditer(testo if isinstance(testo, str) else ""):
        if not _NEGA.search(testo[max(0, m.start() - 60):m.start()]):
            fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
            if testo[fine:fine + 1] != "?":
                return m.group(0)
    m = re.search(r"(?i)\bhai (?:scritto|segnato|aggiunto|registrato|inserito) (?:la|il|lo|l'|una|un|i|le)\b", testo if isinstance(testo, str) else "")   # «Hai scritto la multa»: non l'ha scritta nessuno
    return m.group(0) if m else ""
