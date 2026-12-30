"""Le regole di tutti (documenti, lavoro, casa, tasse, strada, viaggi, acquisti) che le persone chiedono parlando di se': «il capo mi puo' negare le ferie?»,
«ho perso la patente, che devo fare?» (23/12/2026).

A memoria le AI gratuite le sbagliano una volta su due (l'esame grande, scripts/qualita/grande.py: 15 giuste su 35), con una pagina seria davanti quasi mai
(5 su 6). da_cercare.py quelle frasi non le cerca, perche' parlano dell'utente. Qui si riconoscono, e al motore di ricerca NON va la frase: solo le parole di
questi due elenchi, piu' le eta' e le durate («52 anni», «3 mesi»). Nomi, ditte, citta', importi, malattie non ci sono, e quindi non escono mai.

- cosa_cercare(domanda, adesso): le parole da cercare, o "" se non e' una regola.
- basta(domanda): in quelle parole c'e' tutto? Se no, dove si puo', le sceglie un'AI svelta (smista.py) e queste restano di scorta.

Per un caso nuovo: prima la frase in tests/test_regole.py, poi la parola qui."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from . import manuale

LUNGA = 700      # caratteri: oltre e' un testo incollato
PAROLE = 13      # quante al massimo escono
POCHE = 0.3      # se dicono meno di cosi' della domanda non si cerca: di «russo cosi' forte che mia moglie dorme sul divano» usciva «moglie giorno semaforo»
QUASI_TUTTO = 0.45   # se dicono almeno cosi' bastano da sole

# Di che regola si parla: ne serve almeno una.
_TEMI = r"""
patent[ei], patentino, foglio rosa, passaport[oi], carta d'identita, carte d'identita, carta identita, identita elettronica, cie, spid, pec, firma digitale, codice fiscale, tessera sanitaria,
tessera elettorale, fascicolo sanitario, isee, residenza, domicilio, anagrafe, stato di famiglia, autocertificazion[ei], atto notorio, copia conforme, delega, procura, marca da bollo, marche da bollo,
certificat[oi], permesso di soggiorno, cittadinanza, visto, aire, porto d'armi, visura, catasto, rogito, compromesso, proposta d'acquisto, agibilita, attestato energetico, classe energetica, cila, scia,
permesso di costruire, medico di base, medico curante, guardia medica, esenzion[ei], ticket, invalidita, accompagnamento, legge 104, 104, contrassegno, amministratore di sostegno, tutore,
testamento biologico, successione, eredita, eredi, testamento, legittima, donazion[ei], donare, reversibilita, assegno di inclusione, bonus, asilo nido, obbligo scolastico, vaccini obbligatori,
microchip, voltura, subentro,
contratt[oi], preavviso, dimission[ei], dimetter(?:e|mi|si|ti), mi dimetto, licenziament[oi], licenziar(?:e|mi|lo|la|ti), licenziat[oaie], ferie, permess[oi], rol, congedo, congedi, maternita,
paternita, gravidanza, allattamento, malattia, comporto, visita fiscale, visite fiscali, infortunio, straordinari[oe]?, part time, part-time, periodo di prova, patto di prova, in prova, busta paga,
buste paga, tredicesima, quattordicesima, tfr, liquidazione, naspi, disoccupazione, tirocini[oa]?, stage, stagista, apprendistato, apprendista, lavoro a chiamata, contratto a chiamata, smart working,
partita iva, forfettario, gestione separata, colf, badante, mobbing, sindacat[oi], vertenza, cassa integrazione, datore di lavoro, tempo determinato, tempo indeterminato, prestazione occasionale,
ritenuta d'acconto, contributi, pension[ei], riscatto laurea, demansionamento, mansion[ei], lettera di richiamo, contestazione disciplinare, reperibilita, trasfert[ae], buoni pasto, visita medica,
lavoro nero, in nero, patto di non concorrenza,
mult[ae], verbal[ei], ricors[oi], querela, querelare, denuncia, denunciare, risarciment[oi], giudice di pace, affitto, affitti, locazione, inquilin[oiae], padrone di casa, sfratto, sfrattare,
disdetta, caparra, cauzione, deposito cauzionale, condominio, condominial[ei], condomin[oi], assemblea, millesimi, garanzia, recesso, reso, rimbors[oi], difetto di conformita, vizi occulti, divorzio,
divorziare, separazione, separar(?:e|mi|si|ci), mantenimento, affidamento, affido, unione civile, convivenza, adozione, usucapione, servitu, passo carrabile, confine, siepe, rami, rumori molesti,
schiamazzi, diffamazione, stalking, prescrizione, prescritt[oaie], cartella esattoriale, cartelle esattoriali, rottamazione, rateizzare, pignoramento, pignorare, fermo amministrativo,
decreto ingiuntivo, videosorveglianza, penale, garante, fideiussione, ipoteca, conguaglio,
imu, tari, irpef, iva, 730, detrazion[ei], detrarre, deduzion[ei], dedurre, mutuo, mutui, surroga, tasso fisso, tasso variabile, cessione del quinto, cedolare secca, assegno unico, canone rai,
ravvedimento, f24, plusvalenz[ae], btp, buoni fruttiferi, buono fruttifero, libretto postale, conto deposito, conto cointestato, tasse, tassazione, tassat[oaie], imposta, imposte,
dichiarazione dei redditi, dichiarare, fondo pensione, agevolazion[ei], affitti brevi, contanti, bonifico istantaneo, bonifico sbagliato, carta clonata, assegno scoperto, scontrin[oi], fattura,
polizza vita, borsa di studio,
bollo, bollo auto, revisione, assicurazion[ei], polizz[ae], targa, libretto di circolazione, carta di circolazione, passaggio di proprieta, autovelox, ztl, neopatentat[oiae], limit[ei] di velocita,
tasso alcolemico, alcol test, etilometro, punti della patente, seggiolino, casco, classe di merito, attestato di rischio, franchigia, gomme invernali, pneumatici invernali, catene a bordo,
catene da neve, monopattin[oi], bici elettrica, strisce blu, strisce pedonali, pista ciclabile, divieto di sosta, precedenza, rotonda, rotatoria, semaforo, sorpasso, contromano, corsia di emergenza,
pedaggio, telepass, rimozione, carro attrezzi, demolizione, constatazione amichevole, omissione di soccorso, triangolo, noleggio,
volo cancellato, volo in ritardo, bagagli[oa]?, valigi[ae], overbooking, coincidenza, imbarco, esta, dogana, tassa di soggiorno, patente internazionale, roaming, tessera europea
"""
PAESI = """grecia spagna francia germania portogallo croazia albania tunisia marocco thailandia giappone cina india messico cuba brasile argentina canada
australia irlanda scozia olanda austria belgio svezia norvegia danimarca finlandia islanda polonia romania ungheria cipro malta dubai emirati maldive
israele russia ucraina serbia slovenia montenegro bosnia vietnam indonesia bali corea sudafrica kenya tanzania zanzibar senegal"""
# Le altre parole che possono uscire, solo insieme a una di quelle: come si chiede, quanto, chi, in che caso.
_ANCHE = r"""
ogni quanto, ogni quanti, quant[oaie], quando, come, entro, cosa rischio, posso, puo, devo, deve, dobbiamo, spetta, spettano, diritto, obbligatori[oaie], obbligo, 
obbligat[oaie], legale, vietat[oaie], valid[oaie], validita, rinnov[oaie], rinnovar(?:e|la|lo|li|le), rinnovat[oaie], scad(?:e|ono|uta|uto|uti|ute|enza|enze|ere), 
pers[oaie], smarrit[oaie], smarrimento, rubat[oaie], furto, duplicato, rotto, rotta, durata, dura, giorn[oi], settiman[ae], mes[ei], ann[oi], or[ae], minim[oaie], 
massim[oaie], limit[ei], minorenn[ei], maggiorenn[ei], figli[oaie]?, neonat[oiae], bambin[oiae], genitor[ei], padre, madre, papa, mamma, coniuge, moglie, marito, 
convivent[ei], vedov[oa], fratell[oi], sorell[ae], nipot[ei], nonn[oiae], parent[ei], determinato, indeterminato, notturn[oiae], domenica, festiv[oiae], natale, 
agosto, estate, pagat[oaie], pagar(?:e|la|lo|li|le), pagamento, paga, pago, retribuit[oaie], retribuzione, stipendi[oi]?, online, estero, europa, unione europea, 
extra ue, stati uniti, america, inghilterra, regno unito, londra, svizzera, turchia, egitto, document[oi], serve, servono, cost[oaie], costano, senza, 
negar(?:e|mi|le|gli|lo|la), rifiutar(?:e|mi|si), rifiuta, obbligar(?:e|mi), chieder(?:e|la|lo|li|le), richieder(?:e|la|lo), domanda, richiesta, modulo, 
annullar(?:e|lo|la), annullat[oaie], revocar(?:e|la), disdire, recedere, restituir(?:e|la|lo|mi), restituzione, restituisce, sostituzione, riparazione, spedizione, 
negozio, venditore, commerciante, difettos[oaie], difetto, guast[oaie], usat[oaie], nuov[oaie], comprat[oaie], acquisto, vendut[oaie], vendere, vendita, privat[oi], 
casa, prima casa, seconda casa, auto, macchina, moto, motorino, scooter, bici, cane, gatto, animal[ei], lavoro, lavorare, lavorator[ei], lavoratrice, aziend[ae], 
datore, capo, dipendent[ei], autonom[oiae], student[ei], universita, scuola, assenz[ae], assente, pensionat[oiae], disabil[ei], medico, ospedale, ricovero, visita, 
proprietari[oiae], proprieta, usufrutto, quot[ae], notaio, avvocato, giudice, tribunale, prefetto, carabinieri, polizia, vigili, comune, inps, inail, 
agenzia delle entrate, motorizzazione, questura, poste, caf, patronato, banca, bonific[oi], prelievo, prelevare, versare, anticipat[oaie], anticipo, anticipare, rata, 
rate, interessi, tardi, ritardo, ritardi, sospensione, sospes[oaie], punti, velocita, guida, guidare, cellulare, telefono, telefonata, registrare, incidente, danni, 
danno, parcheggio, rumor[ei], rumoros[oi], confine, alber[oi], rami, siepe, distanza, telecamer[ae], balcone, lavori, ristrutturazione, spese, bollett[ae], caldaia, 
riscaldamento, disdett[oi], cancellat[oaie], cancellazione, treno, aereo, volo, compagnia, passegger[oi], hotel, albergo, prenotazione, perso, arrivat[oaie], 
consegna, consegnat[oaie], recuperare, residu[oaie], arretrat[oaie], goder(?:e|ne), consecutiv[oiae], frazionat[oi], turn[oi], riposo, pausa, trasferimento, 
trasfert[ae], trasferir(?:e|mi), cambio, cambiare, cambiar(?:e|la|lo), iscrizione, iscriver(?:e|si|mi), requisiti, reddito, redditi, contribut[oi], precompilat[oa], 
integrativ[oa], spese mediche, affittare, affittat[oa], subaffitto, registrat[oa], registrazione, firma, firmat[oa], firmare, verbale, scritt[oa], raccomandata, 
lettera, telematic[oaie], errore, sbagliat[oaie], ricevut[oaie], notificat[oa], notifica
"""
def _una_di(*elenchi: str) -> re.Pattern:
    """Le voci di un elenco, le piu' lunghe per prime: «contratto a chiamata» prima di «contratto»."""
    voci = sorted({v.strip() for e in elenchi for v in e.split(",") if v.strip()}, key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:" + "|".join(voci) + r")(?!\w)")


_TEMA, _ESCE = _una_di(_TEMI), _una_di(_TEMI, _ANCHE, ",".join(PAESI.split()))
# Chi c'e' di mezzo e come si chiede: da sole non dicono di che cosa si parla. «Chi deve pulire le grondaie, io o l'inquilino?» cercava «deve inquilino 2026» (24/12/2026).
_CHI = _una_di("inquilin[oiae], padrone di casa, datore di lavoro, condomin[oi], condominio, assemblea, colf, badante, stagista, apprendista, medico di base, medico curante, guardia medica, garante, tutore, eredi, sindacat[oi]")
_COME = _una_di("ogni quanto, ogni quanti, quant[oaie], quando, come, entro, cosa rischio, posso, puo, devo, deve, dobbiamo, spetta, spettano, diritto, legale, vietat[oaie], obbligo, obbligatori[oaie], obbligat[oaie], "
                "giorn[oi], settiman[ae], mes[ei], ann[oi], or[ae], pagat[oaie], pagar(?:e|la|lo|li|le), pagamento, paga, pago, cost[oaie], costano, serve, servono, senza, domanda, richiesta, lavori, tardi")
_DICE_POCO = frozenset("funziona funzionano vale valgono succede dura dare lascio prendere prendo avuto fatta chiama riguarda significa intende".split())
_DURATA = re.compile(r"\b\d{1,3} (?:ann[oi]|mes[ei]|settiman[ae]|giorn[oi]|or[ae]|km/h|cc|minuti)\b")
_CHIEDE = re.compile(
    r"\?|\b(?:quant[oaie]|quando|quale|quali|dove|chi|cosa|che (?:devo|posso|faccio|fare|si fa|succede|rischio|documenti)|come (?:si|faccio|posso|devo|fare|funziona\w*|mai)|entro|ogni quant\w|perche|"
    r"posso|puo|possono|possiamo|devo|dobbiamo|deve|bisogna|occorre|"
    r"mi spett\w+|ho diritto|c'e (?:un|una|il|la)|esiste|serve|servono|conviene|e (?:obbligatori\w|legale|vietat\w|valid\w|vero|normale|giusto)|sono obbligat\w|si (?:puo|possono|deve|paga|pagano)|"
    r"vale|valgono|basta|bastano|vorrei sapere|mi serve sapere|sai (?:se|come|quanto|dirmi)|cambia)\b")
# Un testo da scrivere o da sistemare, un'azione, un conto coi suoi numeri: lo decide l'AI come prima.
_ALTRO = re.compile(
    r"^\W*(?:(?:jack|ciao|ehi|senti|scusa|per favore|mi|ci|puoi|potresti|riesci a|vorrei che|devi|aiutami a) )*(?:(?:ri)?scriv(?:i|imi|ere|ermi|imela|erla)|tradu\w+|riassum\w+|corregg\w+|sistema\w*|prepar\w+|cre(?:a|ami|are|i)|"
    r"compil\w+|complet\w+|fammi (?:un|una|il|la|uno)|calcola\w*|ricorda\w*|segna\w*|manda\w*|invia\w*|apri\w*|cerca\w*|metti\w*)\b|```|https?:|www\.")


_SOLDI = re.compile(r"\d+(?:[.,]\d+)*\s*(?:€|euro\b|%|kwh\b)|€\s*\d")


def _piatto(testo: str) -> str:
    t = unicodedata.normalize("NFD", testo.replace("’", "'").replace("`", "'").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"(?<=\b[eo])'(?=\s)|(?<=\bpu[o])'(?=\s)", "", t).split())


# Nomi, ditte, importi: non escono mai, e quindi non contano quando si guarda se le parole che escono dicono abbastanza.
_SUOI = re.compile(r"(?<=[\w,;:'’] )[A-ZÀ-Þ][\w'’]+|(?<=['’])[A-ZÀ-Þ]\w+|\d[\d.,]*")


def _quanto_dicono(parole, domanda: str) -> float:
    tutte = " ".join(parole)
    return manuale.quanto_dicono(tutte, _SUOI.sub(lambda m: m[0] if m[0] in tutte else " ", domanda) if domanda != domanda.upper() else domanda)


def cosa_cercare(domanda, adesso: datetime | None = None) -> str:
    """Le parole della regola da cercare («patente rinnovare ogni quanto 52 anni 2026»), o ""."""
    if not isinstance(domanda, str) or not 8 <= len(domanda) <= LUNGA:
        return ""
    if len(domanda.strip().partition("\n")[2].strip()) > 120:   # la richiesta, e sotto un testo incollato: le risposte sono li' dentro
        return ""
    piatto = _piatto(domanda)
    if not _TEMA.search(piatto) or not _CHIEDE.search(piatto) or _ALTRO.search(piatto) or len(_SOLDI.findall(piatto)) >= 2:
        return ""   # con due o piu' importi e' un conto, e i numeri ci sono gia'
    from . import cerca_bene   # qui: si appoggia a mezzo programma
    if cerca_bene.e_un_conto(domanda):   # «ho 15 giorni di ferie dal 10 agosto, quando rientro?»: si conta, e la regola non serve (30/12/2026)
        return ""
    durate = {m.start(): m[0] for m in _DURATA.finditer(piatto)}
    fuori, viste = [], set()
    for m in sorted([*_ESCE.finditer(piatto), *_DURATA.finditer(piatto)], key=lambda m: (m.start(), -m.end())):
        parola = durate.get(m.start(), m[0])
        if parola not in viste and not any(m.start() > i and m.start() < i + len(d) for i, d in durate.items()):
            viste.add(parola)
            fuori.append(parola)
    if len(fuori) < 2 or all(_CHI.fullmatch(p) or _COME.fullmatch(p) or _DURATA.fullmatch(p) for p in fuori):
        return ""   # nessuna dice di che cosa si parla
    if len(fuori) > PAROLE:   # i temi restano, si tolgono le parole di contorno
        temi = [p for p in fuori if _TEMA.fullmatch(p) or _DURATA.fullmatch(p)]
        altre = [p for p in fuori if p not in temi][:max(0, PAROLE - len(temi))]
        fuori = [p for p in fuori if p in temi or p in altre][:PAROLE]
    if _quanto_dicono(fuori, domanda) < POCHE:
        return ""
    return f"{' '.join(fuori)} {(adesso or datetime.now()).year}"


def basta(domanda) -> bool:
    """Le parole di cosa_cercare dicono tutto? Falso se ne esce una sola di sostanza e della domanda ne restano fuori altre («devo fare lo scontrino se vendo i
    miei quadri?» cercava solo lo scontrino), o se in un racconto ne escono poche."""
    piatto = _piatto(domanda)
    escono = {m[0] for m in _ESCE.finditer(piatto)} | {m[0] for m in _DURATA.finditer(piatto)}
    if manuale.quanto_dicono(" ".join(escono), domanda) < QUASI_TUTTO:
        return False
    if sum(not _CHI.fullmatch(p) and not _COME.fullmatch(p) for p in escono) >= 2:
        return True
    resto = " ".join(p for p in _ESCE.sub(" ", _DURATA.sub(" ", piatto)).split() if p.strip("?!.,;:'\"") not in _DICE_POCO)
    return not manuale.parole_piene(resto)
