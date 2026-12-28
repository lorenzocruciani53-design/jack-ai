"""«Il codice della vernice del salotto», e nel foglio c'era scritto «Pareti del soggiorno: due mani di avorio caldo, codice VC-2285» (26/12/2026).

Chi cerca una cosa scritta due anni fa la dice con le parole di oggi, e nel documento c'e' quella di allora: soggiorno per salotto, polizza per assicurazione, cedolino per busta paga. Il PC cercava
solo le parole dette, e rispondeva che non c'era niente. Qui ci sono le parole di tutti i giorni che dicono la stessa cosa, o quasi, a gruppi e in sei lingue: insieme alla ricerca partono anche le vicine
(file_pc.cerca, parole_dentro.cerca), che valgono un po' meno di quelle dette. Sta sul server: per aggiungerne una non serve un programma nuovo sul computer."""
from __future__ import annotations

import re
import unicodedata

# Una riga per ogni cosa. Le parole di una riga si cercano l'una per l'altra; una parola puo' stare in piu' righe.
_GRUPPI = """
salotto soggiorno sala living
bagno toilette
camera cameretta stanza
cucina cucinino
cantina garage box rimessa magazzino ripostiglio soffitta
giardino orto terrazzo balcone cortile
casa appartamento abitazione alloggio immobile
ufficio studio
vernice pittura tinta smalto colore tinteggiatura imbiancatura pitture tinte
imbianchino pittore decoratore
divano poltrona sofà
armadio mobile credenza guardaroba
finestra infisso serramento finestre infissi serramenti
tende tendaggi
pavimento piastrelle mattonelle parquet
muro parete muri pareti
porta portone cancello
serratura lucchetto chiave
caldaia scaldabagno boiler
condizionatore climatizzatore clima
riscaldamento termosifoni radiatori
frigorifero frigo congelatore freezer
lavatrice asciugatrice
lavastoviglie lavapiatti
lampadina lampada luce lampadine lampade faretti
idraulico tubature tubi
elettricista impianto
muratore ditta impresa
bolletta utenza fattura bollette utenze
luce elettricità corrente energia
gas metano
acqua acquedotto
rifiuti tari spazzatura immondizia
telefono cellulare telefonino smartphone
numero telefono recapito
indirizzo via recapito
internet wifi wi-fi router modem fibra
computer pc portatile notebook
stampante toner cartucce
televisore tv televisione
macchina auto automobile vettura veicolo
moto motorino scooter
bici bicicletta
targa libretto
gomme pneumatici
meccanico officina carrozziere carrozzeria
benzina carburante gasolio diesel
revisione tagliando
patente guida
multa contravvenzione verbale sanzione
assicurazione polizza rca
incidente sinistro
affitto locazione canone pigione
inquilino affittuario conduttore locatario
proprietario locatore padrone
condominio amministratore
mutuo finanziamento prestito rate rata
banca conto iban
bonifico pagamento versamento
stipendio salario paga retribuzione cedolino busta
pensione inps
tasse imposte tributi f24 imu
dichiarazione 730 redditi
commercialista ragioniere contabile
avvocato legale notaio
contratto accordo scrittura
preventivo offerta stima
ricevuta scontrino quietanza
fattura parcella
garanzia assistenza
prezzo costo importo tariffa
sconto promozione
spesa acquisti
ordine acquisto
cliente committente
fornitore ditta
magazzino scorte giacenza inventario
listino prezzi tariffario
dipendente operaio collaboratore dipendenti operai collaboratori
turni orario
ferie permessi vacanze
riunione incontro assemblea
verbale resoconto
progetto disegno
relazione rapporto report
presentazione slide diapositive
curriculum cv
lettera comunicazione
domanda richiesta modulo istanza
ricorso reclamo contestazione
disdetta recesso cancellazione
abbonamento tessera
iscrizione adesione quota
scadenza termine
password credenziali accesso
medico dottore dottoressa
pediatra dottore dottoressa
dentista odontoiatra
ospedale clinica
visita controllo appuntamento
analisi esami referto
ricetta prescrizione
medicina farmaco medicinale medicine farmaci medicinali pastiglie pillole
vaccino vaccinazione vaccini
allergia intolleranza allergie intolleranze
occhiali lenti
dieta alimentazione menù menu
ricetta dolce torta
scuola istituto
professore insegnante docente maestra maestro prof
alunno studente allievo alunni studenti allievi
compito verifica esercizi
interrogazione orale
tesi elaborato
tema saggio
appunti note
pagella voti
gita uscita escursione
corso lezione lezioni corsi
bambino figlio bimbo figlia bambina
bambini figli bimbi
moglie marito coniuge
nonno nonna nonni
compleanno festa
matrimonio nozze sposi
invitati ospiti
regalo dono
viaggio vacanza ferie
volo aereo
albergo hotel pensione
valigia bagaglio
ristorante trattoria pizzeria
cane cucciolo
gatto micio
veterinario ambulatorio
crocchette mangime
palestra allenamento scheda
partita gara torneo
squadra giocatori
allenatore mister
orto semina piantine
piante fiori vaso
concime fertilizzante
legna pellet
attrezzi utensili
trapano avvitatore
viti bulloni tasselli
misure dimensioni taglia
taglia misura numero
altezza alto
larghezza largo
scarpe calzature
vestito abito
giacca cappotto giubbotto
canzone brano canzoni brani scaletta
spartito accordi
libro romanzo
film pellicola
ricordi diario
foto fotografia immagine
testamento eredità successione
funerale cimitero
chiesa parrocchia parroco
offerta donazione
volontari soci associazione
bilancio conti
lampada luce
buca cassetta
combinazione codice pin
allarme antifurto
seriale matricola
bill invoice bills
lease rent tenancy
car vehicle
insurance policy
salary wage payslip paycheck
doctor physician gp
prescription medicine
living_room lounge sitting_room
paint colour color
contract agreement
quote estimate
receipt proof
holiday trip vacation
flight booking
phone mobile
teacher tutor
homework assignment
tire tyre tires tyres
fridge refrigerator freezer
boiler heater
flat apartment
garbage trash waste
wohnzimmer stube
farbe lack anstrich
auto wagen fahrzeug
versicherung police
miete mietvertrag
gehalt lohn lohnabrechnung
rechnung beleg quittung
arzt doktor praxis
urlaub reise ferien
handy telefon
salon séjour
peinture couleur teinte
voiture véhicule
assurance police
loyer bail
salaire paie
facture reçu
médecin docteur
vacances voyage
portable téléphone
salón sala comedor
pintura color
coche auto carro vehículo
seguro póliza
alquiler arriendo
sueldo salario nómina
factura recibo
médico doctor
vacaciones viaje
móvil teléfono celular
pintura tinta cor
carro veículo
seguro apólice
aluguel arrendamento renda
salário ordenado
fatura recibo conta
férias viagem
telemóvel celular telefone
"""
MASSIMO, _QUANTE = 7, 40


def _piatto(x) -> str:
    t = unicodedata.normalize("NFKD", str(x).lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _radice(w: str) -> str:
    return w[:-1] if len(w) > 4 else w   # «vernici» per «vernice», «pareti» per «parete»: come fa chi cerca sul PC


def _prepara() -> dict[str, list[str]]:
    vicine: dict[str, list[str]] = {}
    for riga in _GRUPPI.strip().splitlines():
        gruppo = [_piatto(w).replace("_", " ") for w in riga.split()]
        for w in gruppo:
            sue = vicine.setdefault(_radice(w), [])
            sue += [x for x in gruppo if _radice(x) != _radice(w) and x not in sue]
    return vicine


_VICINE = _prepara()


def di(parole) -> dict[str, list[str]]:
    """{la parola detta: [quelle che dicono la stessa cosa]}, solo per quelle che ce l'hanno."""
    fuori: dict[str, list[str]] = {}
    for w in parole or ():
        if not isinstance(w, str) or len(fuori) >= _QUANTE:
            continue
        w = _piatto(w.strip())
        if len(w) >= 3 and w not in fuori and (sue := _VICINE.get(_radice(w))):
            fuori[w] = sue[:MASSIMO]
    return fuori


# ---- «non mi ricordo come si chiama ne' dove l'ho messo»: la prima ricerca la puo' fare l'app, con le parole sue
_I = re.IGNORECASE
_NON_LO_SA = re.compile(r"\bnon (?:mi |me lo |me la |me li |me le |lo |la |li |le )?(?:ricord\w{1,5}|so\b|sappiamo\b|trov(?:o|iamo)|riesco a trovare|viene in mente)|\bchiss[àa] dove|\bdove (?:l['’]|li |le |lo |la )?(?:ho|abbiamo|avevo|avevamo)? ?(?:mess[oaie]|salvat[oaie]|scritt[oaie]|"
                        r"finit[oaie]|cacciat[oaie])|\b(?:don['’]?t|can['’]?t|cannot) (?:remember|recall|find)\b|\b(?:wei(?:ß|ss) nicht|finde\b[^.\n]{0,40}\bnicht)|\bje (?:ne )?(?:me souviens|sais|trouve|retrouve) (?:plus|pas)|\bno (?:lo |la |los |las )?(?:me acuerdo|recuerdo|encuentro|s[ée])\b|"
                        r"\bn[ãa]o (?:me lembro|lembro|encontro|acho|sei)\b", _I)
_DEI_FILE = re.compile(r"\b(?:file|curriculum|fogli[oa]?|document[oi]|appunt[oi]|not[ae]|test[oi]|excel|word|pdf|cartell[ae]|tabell[ae]|elenc(?:o|hi)|list[ae]|letter[ae]|contratt[oi]|scritt[oaie]|segnat[oaie]|salvat[oaie]|files?|documents?|sheet|notes?|spreadsheet|folder|"
                       r"written|wrote|saved|datei(?:en)?|dokument\w{0,2}|notiz\w{0,3}|geschrieben|gespeichert|fichiers?|feuille|écrit\w?|noté\w?|enregistré\w?|archivos?|documentos?|hoja|notas?|escrit\w|guardad\w|ficheiros?|arquivos?|folha|anotad\w)\b", _I)
_CERCALO = re.compile(r"\b(?:trov|cerc|recuper|rintracc|ripesc|mi serve|mi servirebbe|dimmi|find|look for|search|locate|i need|tell me|such|finde|brauche|sag mir|trouve|cherch|retrouv|dis-moi|besoin|busca|encuentr|necesito|dime|procur|encontr|preciso|diga)", _I)
_NIENTE = frozenset(_piatto(x) for x in (
    "aveva avevo avevamo abbiamo hanno sono stato stata scritto scritta scirtto scrissi segnato segnata salvato salvata messo messa dimmi puoi potresti vorrei voglio deve devo fare fatto farmi aspetta grazie favore computer desktop scrivania download "
    "scaricati documenti documento cartella foglio file quello quella quelli quelle questo questa anche pero nemmeno nome ancora proprio qualche sempre adesso ecco jack come dove quando quale quali quanto quanta quanti quante della dello delle degli dalla dalle alla alle "
    "nella nelle sulla sulle trova trovo trovare trovami trovalo trovala cerca cerco cercami cercalo cercala cercamelo serve servono servirebbe ricordo ricorda ricordi chiama chiamava chiamato paio anni anno mesi mese fa tempo giorni ieri settimana scorsa scorso prima dopo "
    "copia copiami mettimi metti mettilo mettila mandami apri aprilo aprimi leggi leggimi dentro sotto sopra qui una uno del dei per con che non chi cosa mio mia miei mie suo sua nostro nostra perche poi piu circa forse credo penso sicuramente magari "
    "where what which when find search look remember called wrote written saved please could would have that this with from folder document sheet years months ago need tell about know "
    "scusi scusa scusate scusami disturbo senti senta sentite ascolta ascolti allora problema domanda aiuto aiutami aiuti aiutare devi fretta importante trovi trovate cerchi cercare trovarlo trovarla cercarlo cercarla tutte tutti perso persa finito finita benedetto parte sicuro scrivo dell buongiorno buonasera salve ciao gentile gentilmente cortesemente cortesia qualcuno trovamelo trovamela annotato annotata annotati annotate appuntato appuntata appuntati appuntate").split())   # i saluti non si cercano: «scusi disturbo prestato trapano» (27/12/2026)
# Un segno che la cosa era stata scritta da qualche parte, o che un file non si trova. Senza, «non so cosa scrivere nella lettera per la nonna, dimmi tu qualche idea» faceva partire una ricerca in tutto il
# computer, e all'AI arrivava un documento che nessuno aveva chiesto di leggere (27/12/2026)
_L_AVEVA = re.compile(r"(?<!\bnon )(?<!\bnon l['’])(?<!\bnon l[oaie] )\b(?:avev[oa]|avevamo|ho|abbiamo|(?:m[ie]|c[ie]) (?:l[oaie] |l['’])?(?:ero|sono|eravamo|siamo))\b[^.;!?\n]{0,40}?\b(?:scritt|scirtt|segnat|salvat|annotat|appuntat)"
                      r"|\b(?:dove|come) (?:l['’]|li |le |lo |la )?(?:ho|abbiamo|avevo|avevamo) (?:mess|salvat|chiamat)"
                      r"|\bnon (?:trovo|troviamo|riesco a trovare)\s{1,3}(?:pi[uù]\s{1,3})?(?:(?:il|lo|la|i|gli|le|un|una|quel|quello|quella|quei|quelle|questo|questa|mio|mia|miei|mie|nostro|nostra)\s{1,3}|l['’]){0,2}"
                      r"(?:file|fogli[oa]?|document[oi]|appunt[oi]|cartell[ae]|elenc(?:o|hi)|list[ae]|letter[ae]|contratt[oi]|pdf|excel|word)\b"
                      r"|\b(?:can['’]?t|cannot) find\b|\b(?:i|we)(?:['’]ve| have| had)? (?:wrote|written|saved|noted)\b|\bfinde\b[^.\n]{0,40}\bnicht\b|\b(?:habe|hatte)\b[^.;!?\n]{0,40}\b(?:geschrieben|gespeichert|notiert)"
                      r"|\bj['’]a(?:i|vais)\b[^.;!?\n]{0,30}\b(?:[ée]crit|not[ée]|enregistr)|\b(?:hab[ií]a|tinha)\b[^.;!?\n]{0,30}\b(?:escrit|guardad|anotad)|\bhe (?:escrito|guardado|anotado)\b", _I)
# «Non so cosa regalarle», «non so se va bene», «non mi ricordo come si fa», «non so come si chiama questo fiore»: non sapere una cosa non e' aver perso un file. «Non so dove», «non so come si chiama» si'
_IL_FILE = r"(?:file|fogli[oa]?|document[oi]|appunt[oi]|cartell[ae]|elenc(?:o|hi)|list[ae]|letter[ae]|contratt[oi]|preventiv[oi]|ricevut[ae]|fattur[ae]|curriculum|pdf|excel|word)"
_SO_ALTRO = re.compile(r"\bnon so\b(?!\s{1,3}(?:pi[uù]\s{1,3})?(?:dov|come (?:si chiam|l['’]|lo |la |li |le )|in (?:che|qual)|che nome|il nome|n[eéè]\s))|\bnon so dove (?:andar|compr|comincia|mangia|dormi|sia (?:lo|la|il) )"
                       r"|\bnon (?:mi |me lo |me la )?ricord\w{1,5}(?=\s{1,3}(?:pi[uù]\s{1,3})?come si (?!chiam))"
                       rf"|\bnon (?:so|mi ricord\w{{1,3}}|ricord\w{{1,3}})\s{{1,3}}(?:pi[uù]\s{{1,3}})?come si chiam\w{{1,4}}\s{{1,3}}(?:il |lo |la |l['’]|i |gli |le |quel\w{{0,3}} |quest\w |un\w? )(?!(?:\w{{1,10}} )?{_IL_FILE})", _I)
# Chiede proprio di cercarlo («trovamelo», «me lo cerchi?», «mi aiuti a cercarlo»). «Dimmi dove potrebbero essere le chiavi», «trovami il nome» no
_TROVALO = re.compile(r"\b(?:trov(?:a|ami|alo|ala|ali|ale|amel[oaie]|arl[oaie]|armel[oaie]|i)|cerc(?:a|ami|alo|ala|ali|ale|amel[oaie]|arl[oaie]|armel[oaie]|hi)|recupera\w{0,5}|rintraccia\w{0,5}|ripesca\w{0,5}|look for|search|locate|find (?:it|them|me)|such\w{0,3}|trouve\w{0,3}|cherche\w{0,3}|"
                      r"retrouve\w{0,3}|b[uú]sca\w{0,4}|encu[eé]ntra\w{0,4}|procur[ea]\w{0,3}|encontr[ea]\w{0,3})\b(?!\s{1,3}(?:(?:il|un|the|a)\s)?(?:nome|name|trucco|modo|idea))(?<!\bnon trovi)", _I)
# Oppure racconta che stava in un file: «mi serve il codice della vernice, l'avevo scritto in un file»
_IN_UN_FILE = re.compile(rf"\b(?:in|dentro|nel|nei|sul|al|un|tra|fra)\s{{1,3}}(?:(?:un|uno|una|il|i|qualche|quel|dei|a|the|my)\s{{1,3}}|un['’])?(?:{_IL_FILE}|computer|pc|note|files?|documents?|sheet)\b|\bdove (?:l['’]|li |le |lo |la )?(?:ho|abbiamo|avevo|avevamo) ", _I)


def non_lo_sa(chiesto) -> bool:
    """Non ricorda come si chiama, o dove sta: si guarda anche dentro ai documenti, pure se un nome che somiglia c'e'."""
    c = str(chiesto or "")[:3000]
    return bool(_NON_LO_SA.search(c) and _DEI_FILE.search(c))


def da_cercare(chiesto) -> str:
    """Le parole con cui partire: «mi serve il codice della vernice del salotto, l'avevo scritto in un file ma non mi ricordo ne' come si chiama ne' dove l'ho messo» -> «codice vernice salotto». "" = il nome lo sa, o non cerca un file."""
    c = str(chiesto or "")[:3000]
    persi = _SO_ALTRO.sub(" ", c)
    if not _NON_LO_SA.search(persi) or not _DEI_FILE.search(c) or not _CERCALO.search(c):
        return ""
    if not (_TROVALO.search(_NON_LO_SA.sub(" ", persi)) if "dimmi" not in c.lower() else None) and not (_L_AVEVA.search(c) and _IN_UN_FILE.search(c) and not re.search(r"\bquadern|\bscritt\w (?:anche )?(?:a|al|allo|alla|ai) (?!computer|pc)|\bsegnat[oa] in palestra", c, _I)):
        return ""
    # la frase che dice che cosa serve, prima di quella che racconta dov'era finito
    fuori: list[str] = []
    for pezzo in re.split(r"[,;:.!?\n]", c):
        ultimo = bool(fuori) and bool(_L_AVEVA.search(pezzo))   # da qui racconta dov'era: questo pezzo si legge ancora («Senta, mi ero segnato il numero del tecnico in un foglio»), quelli dopo no
        if _NON_LO_SA.search(pezzo):
            pezzo = _NON_LO_SA.sub(" ", pezzo)
        for w in re.findall(r"[^\W_]{3,}", pezzo):
            if _piatto(w) not in _NIENTE and not w.isdigit() and (len(w) > 3 or w.isupper()) and w.lower() not in fuori:
                fuori.append(w.lower())
        if len(fuori) >= 3 or ultimo:
            break
    return " ".join(fuori[:4]) if fuori else ""
