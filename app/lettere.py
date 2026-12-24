"""Le lettere che hanno delle regole: disdette, reclami, deleghe, diffide, richieste a un ufficio (24/12/2026).

«Scrivimi le dimissioni»: la lettera arrivava, e da sola non vale niente, perche' si danno online. Per le lettere piu' chieste qui c'e' scritto quale voce del
manuale serve e la frase da sapere prima di mandarla. La frase la mette il programma: un'AI piccola se la dimenticava una volta su due, o la cambiava.
Per le altre lettere la voce la sceglie un'AI svelta fra quelle che ne parlano (per_la_lettera)."""
import re
from dataclasses import dataclass
from datetime import date

from . import campi, caselle, smista, tempo

LUNGA = 900   # chi chiede una lettera racconta anche il fatto; piu' lunga di cosi' e' un testo da lavorare

# ------------------------------------------------------------------------------------------- vuole che gli si scriva una lettera di quelle?
_CHI_SCRIVE = re.compile(r"\b(?:mi )?(?:scriv(?:i|imi|ilo|ila|ere|ermi|iamo|eresti)?|prepar(?:a|ami|i|are|armi)|fammi|fai|fa(?:re|rmi)|serv(?:e|irebbe)|butta(?:mi)? giu|impost(?:a|ami|i|are)|stendi|redig(?:i|ere)|compil(?:a|ami|i|are)|aiut(?:a|ami|i)(?: a)?|"
                         r"vorrei|voglio|devo|puoi|potresti|mi)\b|\b(?:una?|la|il|un|due righe di|il testo (?:di|della|per)|testo (?:di|della|per))? ?(?:letter(?:a|ina)|e-?mail|mail|pec|raccomandat[ao]|messaggi(?:o|no)|testo|modulo|bozza|modello|fac ?simile)\b(?: formale| semplice| breve| tipo)?")
_UN_TESTO = re.compile(r"\b(?:scriv\w+|prepar\w+|redig\w+|butta(?:mi)? giu|stendi|compil\w+|letter(?:a|ina)|e-?mail|mail|pec|raccomandat[ao]|modulo|bozza|modello|fac ?simile)\b|\b(?:fammi|mi fai|mi serve|fare)\b.{0,20}\b(?:disdett\w+|deleg\w+|diffid\w+|reclam\w+|ricors\w+|"
                      r"richiest\w+|domanda|autocertificaz\w+|autodichiaraz\w+|testo|messaggio)\b")
_HA_DELLE_REGOLE = re.compile(r"\b(?:disdett\w+|disdir\w*|disdic\w+|recess\w+|recede\w+|recedo|dimission\w+|dimett\w+|licenzi\w+|diffid\w+|reclam\w+|ricors\w+|contest\w+|rimbors\w+|risarcim\w+|indennizz\w+|raccomandat\w+|pec|messa in mora|sollecit\w+|deleg\w+|"
                             r"autocertificaz\w+|autodichiaraz\w+|preavvis\w+|istanza|caparra|deposito cauzionale|cauzione|affitt\w+|inquilin\w+|padron\w+ di casa|proprietari\w+|condomini\w+|amministrator\w+|bollett\w+|assicurazion\w+|banca|inps|"
                             r"agenzia delle entrate|comune|questura|ferie|congedo|maternita|aspettativa|part ?-?time|stipendi\w+|busta paga|tfr|garanzia|multa|verbale|cartella (?:esattoriale|di pagamento)|rateizz\w+|rate|residenza|mantenimento|eredita|testament\w+|"
                             r"abbonament\w+|contratto|operatore|gestore|fornitore|volo|bagagli\w*|pacco|reso|difettos\w+|nulla ?osta|querel\w+|canone rai|scrittura privata|prestito)\b")
_SENZA_REGOLE = re.compile(r"\b(?:d'amore|babbo natale|befana|augur\w+|di presentazione|motivazional\w+|candidatur\w+|curriculum|cv|annunci\w*|recension\w+|poesi\w+|discors\w+|tema|invit\w+|ringrazi\w+|condoglianz\w+|post|didascali\w+|slogan|storia|racconto|"
                          r"avviso (?:ai|per i) client\w+|cartello)\b")
_DA_MANDARE = re.compile(r"\b(?:manda(?:gli|le|lo|la|li|ci|mela|melo|glielo|gliela)?|mandate|invia(?:gli|le|lo|la|li|mela|melo)?|spedisci\w*|inoltra\w*|rispondi(?:gli|le)?)\b")   # e' un'azione: li' comanda l'azione
_NON_LO_CHIEDE = re.compile(r"^(?:ciao |scusa |jack )*(?:come|che|cosa|cos'e|quando|quanto|dove|perche|chi|quale?|si puo|posso|devo|e obbligatori\w+)\b|\b(?:ho ricevuto|mi (?:ha|hanno) (?:mandato|scritto|inviato)|mi e arrivat\w+|e arrivat\w+)\b(?!.*\b(?:scriv|prepar|rispond))")
# «Devo mandare la disdetta a Sky, mi prepari il testo?», «come scrivo la disdetta della palestra?»: comincia come una domanda, ma vuole il testo.
_LO_CHIEDE = re.compile(r"\b(?:mi (?:prepar|scriv|fai|faresti|aiut|butt|serv|impost)|scriv(?:imi|ermi|ila|ilo)\b|prepar(?:ami|armi|ala|alo)\b|fammi\b|aiut(?:ami|armi) a|come (?:la |lo )?(?:scrivo|imposto|formulo)\b)")
_COMINCIA_COSI = re.compile(r"^(?:una? |un )?(?:deleg|disdett|autocertificaz|autodichiaraz|diffid|reclam|ricors|lettera di (?:dimission|disdett|diffid|reclam|recess|contestaz|licenziam|messa in mora))\w*\b")
_DOMANDE = re.compile(r"\b(?:quant[oaie]|quando|come|cosa|che|serve|si puo|posso|devo|vale|costa|entro|obbligatori\w+|dove|chi)\b")
_A_CHI = (r"\bscriv\w+ (?:(?:una?|un'|due|qualche) ?(?:e-?mail|mail|pec|lettera|messaggio|righe|riga) )?(?:a|al|alla|allo|all'|ai|agli|alle) ?(?:mi[oa] |nostr[oa] |vecchi[oa] )?"
          r"(?:negozi|venditor|ditta|impresa|meccanic|officin|carrozzier|amministrat|padron|proprietari|locator|banca|compagnia|assicurazion|comune|scuola|preside|palestra|gestore|fornitor|condomini|idraulic|elettricist|agenzia|albergo|hotel|corriere|post[ea]\b|inps|asl)")
_E_UN_PROBLEMA = re.compile(r"\b(?:rott|guast|non (?:si |mi |ci )?(?:funzion|accend|va\b|part|scald|raffredd|caric|paga|risponde|arriv)|difett|ripar|sostitu|sbagliat|soldi|rimbors|perd(?:e|ita)\b|infiltr|muffa|rumor|puzz|ritard|manca|disdi|disdett|annull|reclam|pagat|addebit)")
_A_CHI = re.compile(_A_CHI)


def _piana(testo: str) -> str:
    return " ".join(smista._senza_accenti(testo).split())


def con_regole(chiesto) -> bool:
    """Chiede di scrivere una disdetta, un reclamo, una richiesta: un testo che per la legge o per un ufficio va fatto in un certo modo."""
    if not isinstance(chiesto, str) or not 12 <= len(chiesto) <= LUNGA:
        return False
    piana = _piana(chiesto)
    if _SENZA_REGOLE.search(piana) or _DA_MANDARE.search(piana) or _NON_LO_CHIEDE.search(piana) and not _LO_CHIEDE.search(piana):
        return False
    return bool(_UN_TESTO.search(piana) and (_HA_DELLE_REGOLE.search(piana) or _RE_SE_NE_VA.search(piana)) or _LO_CHIEDE.search(piana) and _HA_DELLE_REGOLE.search(piana) and re.search(r"\b(?:disdett|deleg|diffid|reclam|ricors)", piana)
                or _A_CHI.search(piana) and _E_UN_PROBLEMA.search(piana) or len(piana) <= 160 and "?" not in piana and _COMINCIA_COSI.match(piana) and not _DOMANDE.search(piana))


def di_cosa_parla(chiesto: str) -> str:
    """La richiesta senza le parole che dicono solo di scriverla: «mi prepari la raccomandata per contestare la multa?» -> «per contestare la multa?»."""
    resto = " ".join(_CHI_SCRIVE.sub(" ", smista._senza_accenti(chiesto)).split())
    return resto if len(re.findall(r"[a-z]{4,}", resto)) >= 1 else chiesto


# ------------------------------------------------------------------------------------------- le lettere piu' chieste, con la loro voce e la loro frase
@dataclass(frozen=True)
class Lettera:
    schede: tuple[str, ...]        # i titoli delle voci del manuale; nessuna = non c'e' niente da sapere, e non si va a cercarlo
    quando: tuple[re.Pattern, ...]  # nella richiesta ci sono tutte
    mai: re.Pattern | None
    dillo: str                     # la frase che va prima del testo
    avviso: tuple = ()             # quanto prima va mandata: (6, "mesi", la frase col giorno gia' contato, la frase se e' tardi). Vedi col_giorno
    prima: tuple = ()              # le due frasi del testo, se lui vuole andarsene prima: il preavviso vero, e la richiesta. Vedi preavviso


def _l(schede: str, *quando: str, mai: str = "", dillo: str = "", avviso: tuple = (), prima: tuple = ()) -> Lettera:
    return Lettera(tuple(s.strip() for s in schede.split(" + ") if s.strip()), tuple(re.compile(rf"\b(?:{q})") for q in quando), re.compile(rf"\b(?:{mai})") if mai else None, dillo, avviso, prima)


_DISDIRE = r"disdett|disdi[rc]|recess|reced|annull|chiuder|chiusura|cancella[rz]|interromp|rescind|rescission|uscire dal contratto"
_RIVUOLE = r"rimbors|risarc|indennizz|compensazion|reclam|sollecit|contest|protest|soldi|riaver|restitu|ridar"
_ROTTO = r"rott|guast|difett|non (?:si |mi |ci )?(?:funzion|accend|va\b|part|scald|raffredd|caric)|smesso di|ripar|perd(?:e|ita)\b|infiltr|muffa|umidita|allag"
_IN_NEGOZIO = r"(?:in|dal|al|nel) (?:un |quel |questo |vostro |suo )?negozio\b(?! online)"
_LASCIA = r"dimission|dimett|mi licenzio|licenziarmi"
# «Da lunedi' non vengo piu'», «lascio il lavoro»: sono dimissioni anche senza dirlo, e una mail non basta nemmeno in prova (24/12/2026).
_DAL_GIORNO = r"da(?:l|ll'|lla)? ?(?:\d|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|domani|oggi|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|prossim|settimana|mese)\w*"
_NON_CI_VA_PIU = r"non (?:ci )?(?:vengo|verro|torno|tornero|vado|andro) piu"
_CHI_COMANDA = r"(?:capo|titolare|datore|principale|azienda|ditta|responsabile|direttor\w+)"
_SE_NE_VA = (rf"(?:lasci(?:o|are|ero)|mollo|mollare|mollero) (?:il |questo |quel )?(?:mio )?(?:lavoro|posto di lavoro)\b|{_NON_CI_VA_PIU} (?:a lavorare|al lavoro) {_DAL_GIORNO}|"
             rf"{_CHI_COMANDA}\b.{{0,60}}\b{_DAL_GIORNO}.{{0,20}}\b{_NON_CI_VA_PIU}(?= (?:a lavorare|al lavoro)\b|[,.;:!?)]|$| (?:sono|perche|e|ma)\b)")
_LASCIA += "|" + _SE_NE_VA
_RE_SE_NE_VA = re.compile(rf"\b(?:{_SE_NE_VA})")
_NON_E_UN_LAVORO = (r"associazion|president|consiglier|allenator|squadra|volontar|soci[oa]\b|rappresentant|coro\b|parrocchi|comitato|direttivo|carica\b|amministrator|sindac[oa]\b|assessor|club\b|pro ?loco|"
                    r"gia (?:dat|mandat|inviat|fatt|presentat)\w* .{0,12}online|online le ho gia|salutar|saluto|collegh")
_LUCE_E_GAS = r"luce|gas\b|energia|elettric|acqua|enel\b|eni\b|plenitude|a2a\b|hera\b|iren\b|sorgenia|edison"
_TELEFONIA = r"internet|fibra|adsl|telefon|cellular|sim\b|tim\b|vodafone|wind|iliad|fastweb|eolo\b|tiscali|operatore|linea|modem|wi-?fi"
_CASA_IN_AFFITTO = r"affitt|locazion|locator|padron\w+ di casa|inquilin|conduttor|monolocal|bilocal|appartament|stanza|casa\b"
_ALTRI_AFFITTI = r"box\b|garage|negozio|ufficio|capannon|commercial|turistic|b&b|vacanz|posto auto|hotel|albergo"
_E_SUA_LA_CASA = r"(?:mi[oa]|miei|nostr[oi]|al|all'|agli?|ai|gli|l') ?(?:mi[oe]i? )?inquilin|al conduttore|sono (?:il|la) (?:proprietari|padron|locator)|riprender\w* (?:la )?casa|riaver\w* (?:la )?casa|la casa (?:mi )?serve a"
_VOLA = r"vol[oi]\b|aere[oai]|ryanair|easyjet|wizz|ita airways|vueling|volotea|lufthansa|aeroport"

LETTERE = (
    # --- lavoro
    _l("", _LASCIA, _NON_E_UN_LAVORO),
    _l("Dimissioni: come si danno e come si ritirano", _LASCIA, r"colf\b|badant|domestic|baby ?sitter|dipendente pubblic|statal",
       dillo="Per colf, badanti e dipendenti pubblici basta la lettera: il modulo online non serve."),
    _l("Dimissioni: come si danno e come si ritirano + Dimettersi con un figlio piccolo o in gravidanza", _LASCIA, r"figli|bambin|bimb|neonat|incint|gravidanz|maternit|partorit|parto\b",
       dillo="La lettera da sola non basta: le dimissioni valgono solo se le dai online su servizi.lavoro.gov.it, con SPID o CIE, oppure gratis con un patronato o un sindacato. "
             "In gravidanza, e fino ai 3 anni del figlio, vanno anche confermate all'Ispettorato del lavoro."),
    _l("Dimissioni: come si danno e come si ritirano", _LASCIA, mai=r"padron\w+ di casa|affitt|appartament|cena\b|corso\b|riunion|scuola|comune\b|ospedal|asl\b|minister|carabinier|polizi|militar|esercito|insegnant|docent|maestr|collaborazion|partita iva|stage\b|tirocin",
       dillo="La lettera da sola non basta: le dimissioni valgono solo se le dai online su servizi.lavoro.gov.it, con SPID o CIE, oppure gratis con un patronato o un sindacato."),
    _l("Licenziare la badante o la colf: preavviso", r"licenzi|mandar\w* via|preavvis", r"colf\b|badant|domestic|baby ?sitter|donna delle pulizie|signora delle pulizie",
       dillo="Va dato anche il preavviso: sotto le 25 ore a settimana 8 giorni fino a 2 anni di lavoro e 15 oltre, da 25 ore in su 15 giorni fino a 5 anni e 30 oltre."),
    _l("Contestare un licenziamento: 60 giorni di tempo", r"contest|impugn|oppo", r"licenziament|licenziat", mai=r"contestazione disciplinare",
       dillo="Va mandata entro 60 giorni da quando hai ricevuto la lettera di licenziamento, firmata, per raccomandata o PEC: dopo non si può più fare niente."),
    _l("Lettera di contestazione: come rispondere", r"contestazion\w* disciplinar|lettera di (?:contestazion|richiam)|richiamo (?:scritt|disciplinar)|provvediment\w* disciplinar|giustificazion\w* .{0,25}(?:lavoro|azienda|datore|capo)",
       mai=r"scuola|preside|alunn|student",
       dillo="Rispondi entro i giorni scritti nella lettera, che sono almeno 5: conviene farlo sempre, con fatti, date e prove."),
    _l("Stipendio in ritardo o non pagato", r"stipend|busta paga|mensilita|paga\b|straordinar", r"non (?:mi |ci |l'|lo |ho |ha |hanno |abbiamo |ancora |mai )*(?:pag|arriv|ricev|vers)|arretrat|ritard|sollecit|mancat|reclam|diffid|messa in mora|chieder\w* .{0,20}(?:pagament|pagarmi)",
       mai=r"aument|part ?-?time|ferie\b", dillo="Mandala per raccomandata o PEC, così resta la prova, e scrivi i mesi, gli importi e un termine per pagare, per esempio 10 giorni."),
    _l("Anticipo del TFR per casa o spese mediche", r"tfr\b|liquidazione", r"anticip",
       dillo="Serve lavorare da almeno 8 anni nella stessa azienda: si può chiedere una volta sola, fino al 70%, e vanno allegati i documenti della casa o delle cure."),
    _l("TFR: quando arriva dopo la fine del lavoro", r"tfr\b", mai=r"anticip|fondo pension|busta",
       dillo="Il contratto collettivo di solito dà all'azienda 30-60 giorni dalla fine del lavoro: passati quelli, mandala per raccomandata o PEC e chiedi anche gli interessi."),
    _l("Congedo parentale: mesi, soldi ed età del figlio", r"congedo parental|maternita facoltativ|congedo facoltativ|astensione facoltativ",
       dillo="L'avviso al datore di lavoro va dato almeno 5 giorni prima, e prima di iniziare va fatta anche la domanda all'INPS.",
       avviso=(5, "giorni", "Se cominci {quando}, avvisalo entro {entro}.", "")),
    _l("Aspettativa senza stipendio per motivi di famiglia", r"aspettativa",
       dillo="Per gravi motivi di famiglia l'azienda deve rispondere entro 10 giorni e spiegare un eventuale no; per un viaggio o un progetto personale dipende dal contratto collettivo o da un accordo."),
    _l("Passare da tempo pieno a part time e tornare indietro", r"part ?-?time|tempo parziale|tempo pieno|full ?-?time",
       mai=r"contratt\w* di lavoro nuovo|cerco|candid", dillo="Serve un accordo scritto con l'azienda, che di regola può dire di no: per questo conviene spiegare bene il motivo."),
    _l("Chi decide quando si va in ferie", r"ferie\b", r"chied|richiest|domanda|autorizz|permess", mai=r"non godut|pagament|pagat|residu"),
    # --- casa
    _l("TARI, la tassa sui rifiuti: chi la paga", r"tari\b|tassa (?:sui |dei |per i |della )?(?:rifiuti|spazzatura|immondizia)", r"esen[zt]|riduzion|scont|vuot|disabitat|non (?:ci )?(?:abit|viv)|chiuder|cessazion|disdett|disdir|cancell",
       dillo="Una casa vuota di solito non paga solo se è senza mobili e senza luce, gas e acqua attivi. La richiesta va al Comune: guarda sul suo sito se c'è il modulo per la TARI."),
    _l("Il proprietario vuole indietro la casa: disdetta e tempi", _DISDIRE + r"|non rinnov|lasci|liber|sfratt|preavvis", _E_SUA_LA_CASA, mai=_ALTRI_AFFITTI + r"|cauzion|deposito",
       dillo="Deve arrivare almeno 6 mesi prima della scadenza. Alla fine dei primi 4 anni (3 nel concordato) deve anche dire uno dei motivi previsti dalla legge; alla seconda scadenza il motivo non serve.",
       avviso=(6, "mesi", "Se il contratto scade {quando}, deve arrivare entro {entro}.", "Se il contratto scade {quando}, il termine era {entro}: è passato, e il contratto si rinnova.")),
    _l("Deposito cauzionale dell'affitto", r"cauzion|deposito", _RIVUOLE + r"|affitt|casa\b|proprietari|padron",
       dillo="Mandala per raccomandata, con un termine per pagare: il proprietario può trattenere solo i danni veri, oltre il normale uso, o affitti e spese non pagati, e deve dimostrarlo."),
    _l("Disdetta dell'affitto da parte dell'inquilino", _DISDIRE + r"|preavvis|lascio|lasciare", _CASA_IN_AFFITTO, mai=_ALTRI_AFFITTI + r"|assicurazion|polizza|mutuo|internet|fibra|luce|gas\b|abbonament|prenotazion",
       dillo="Va mandata per raccomandata o PEC con 6 mesi di preavviso (3 se è un contratto per studenti). Se il contratto non ti lascia uscire quando vuoi, ci va scritto anche un motivo grave, "
             "come un trasferimento di lavoro o una malattia.",
       avviso=(6, "mesi", "Per andare via {quando} deve arrivare entro {entro}.", "Se arriva oggi, i 6 mesi finiscono {fine}: fino a quel giorno l'affitto si paga, a meno che il proprietario accetti di finire prima."),
       prima=("Le comunico che lascio la casa con 6 mesi di preavviso.", "Vorrei però andare via {quando}: le chiedo se accetta di chiudere il contratto prima.")),
    _l("Casa in affitto: chi paga le riparazioni + Casa in affitto con muffa o guasti: pagare meno?", _ROTTO, r"padron\w+ di casa|proprietari|locator|affitt",
       dillo="Mandala per raccomandata o PEC, con le foto e un termine per riparare, e intanto continua a pagare l'affitto: smettere da soli è rischioso."),
    _l("Infiltrazioni dal piano di sopra: chi paga i danni", r"infiltr|perdita|perde\b|macchia|bagnat|acqua", r"vicin|piano di sopra|condomin|amministrat|soffitto",
       dillo="Mandala subito al vicino e all'amministratore, con foto e video con la data, e chiedi di aprire la polizza del palazzo o del vicino."),
    _l("Contestare una decisione dell'assemblea", r"contest|impugn|oppo", r"assemblea|deliber",
       dillo="Ci sono solo 30 giorni, e una lettera non li ferma: prima del giudice serve la mediazione, con un avvocato."),
    _l("Assemblea di condominio: avviso, delega, riunione in video", r"deleg|convoc", r"assemblea|condomin",
       dillo="La delega va scritta e firmata, e si può dare a chiunque, ma mai all'amministratore."),
    _l("Rumori, fumo e odori dei vicini", r"rumor|chiass|schiamazz|musica|abbai|odor|puzz|fumo\b", r"vicin|condomin|amministrat|inquilin"),
    # --- contratti, bollette, acquisti
    _l("Assicurazione auto scaduta: i 15 giorni", _DISDIRE + r"|non rinnov", r"assicurazion|polizza|rc\b|rca\b", r"auto\b|macchina|moto\b|motorino|scooter|furgone|rc ?auto|rca\b",
       dillo="Per la RC auto la disdetta non serve: dura un anno, non si rinnova da sola e alla scadenza puoi cambiare compagnia."),
    _l("Disdire l'abbonamento a una TV a pagamento", _DISDIRE, r"sky\b|dazn|now ?tv|tv a pagamento|pay ?-?tv|mediaset|timvision|infinity|decoder",
       dillo="Mandala nel modo scritto nel contratto (area clienti, PEC o raccomandata) e tieni la prova: bloccare solo la carta non chiude il contratto."),
    _l("Merce, abbonamento o fattura mai chiesti", r"mai (?:chiest|firmat|richiest|sottoscritt|ordinat|volut)|non (?:richiest|chiest|ho (?:chiest|firmat|ordinat|richiest))|a mia insaputa", r"contratt|abbonament|servizi|merce|fattur|pacco|attivazion",
       mai=_LUCE_E_GAS, dillo="Non devi pagare quello che non hai chiesto: fatti mandare la prova del contratto, e se hanno già preso i soldi contesta l'addebito alla banca."),
    _l("Contratto di luce o gas mai richiesto", r"mai (?:chiest|firmat|richiest|sottoscritt|volut|attivat)|non (?:richiest|chiest|ho (?:chiest|firmat|richiest))|a mia insaputa", _LUCE_E_GAS,
       dillo="Mandala al nuovo fornitore entro 40 giorni dalla prima bolletta: deve provare lui che il contratto l'hai voluto."),
    _l("Disdire telefono, internet o cellulare", _DISDIRE, _TELEFONIA, mai=r"palestr|affitt|assicurazion|palestra",
       dillo="Se passi a un altro operatore tenendo il numero non mandarla: ci pensa quello nuovo, e disdicendo prima puoi perdere il numero. Dopo 24 mesi si chiude senza penali, con al massimo un mese di preavviso."),
    _l("Palestra e abbonamenti: disdetta e rinnovo automatico", _DISDIRE + r"|non rinnov", r"palestr|piscin|abbonament|crossfit|centro (?:sportiv|estetic|benessere)|yoga|pilates|danza|rivista|giornale",
       mai=r"tren|autobus|bus\b|metro\b|app\b|iphone|google play|" + _TELEFONIA,
       dillo="Mandala per iscritto e tieni la ricevuta. Se il contratto ha una scadenza, di regola vale fino a quel giorno, a meno che non preveda l'uscita anticipata."),
    _l("Bolletta pagata due volte: riavere i soldi", r"bollett|fattura", r"due volte|doppi",
       dillo="Mandalo a chi ti manda la bolletta, con il codice cliente e le ricevute dei due pagamenti: per luce e gas devono rispondere entro 30 giorni."),
    _l("Reclamo su una bolletta e Sportello per il consumatore", r"bollett|contator|conguagli", _RIVUOLE + r"|errat|sbagliat|alt[ae]\b|esagerat|rettific|ricalcol", mai=r"rate\b|rateizz|" + _TELEFONIA,
       dillo="Mandalo a chi ti manda la bolletta, all'indirizzo per i reclami scritto lì sopra, con il codice cliente e la foto del contatore. Se non risponde entro 40 giorni per luce e gas (50 per l'acqua) "
             "c'è la conciliazione gratuita di ARERA."),
    _l("Pacco segnato «consegnato» ma mai ricevuto", r"pacco|ordine|spedizion|merce", r"mai (?:arrivat|ricevut|consegnat)|non (?:e |mi e |l'ho )?(?:mai )?(?:arrivat|ricevut|consegnat)",
       dillo="Scrivi al venditore, non al corriere: finché il pacco non è nelle tue mani il rischio è suo, e ti spettano un nuovo invio o i soldi."),
    _l("Pacco arrivato rotto o prodotto sbagliato", r"pacco|ordine|ordinat|articolo|consegn", r"rott|dannegg|sbagliat|divers|incomplet|manca", mai=r"bollett|padron|affitt",
       dillo="Paga il venditore, anche se il danno è successo nel viaggio: allega le foto dell'oggetto e dell'etichetta."),
    # Comprato in negozio: i 14 giorni non ci sono, e la lettera puo' solo chiedere una cortesia (nell'esame scriveva il recesso lo stesso, 24/12/2026).
    _l("Garanzia, ripensamento e cambio merce: tre cose diverse", _DISDIRE + r"|reso\b|render|restitu|riport|ripens|cambi(?:o|ar\w*)\b|non mi (?:piac|va\b|sta\b)", _IN_NEGOZIO + r"|scontrino|alla cassa|di persona",
       mai=r"online|internet|sito\b|amazon|zalando|shein|temu\b|vinted|caparra|acconto|ordinat|su misura|contratto|preventivo|finanziament|a rate|" + _ROTTO,
       dillo="In negozio non ci sono 14 giorni per ripensarci: per legge valgono solo per gli acquisti online, al telefono o a domicilio. Il negozio può però accettare un cambio o un buono per cortesia, e questo testo glielo chiede."),
    _l("Ripensarci dopo un acquisto online: 14 giorni", _DISDIRE + r"|reso\b|rendere|restitu|ripens|diritto di recesso", r"online|internet|amazon|zalando|shein|temu\b|sito|acquist|comprat|ordine", mai=_IN_NEGOZIO + r"|vinted|subito\b|wallapop|difett|rott|guast|dati\b|privacy|gdpr|account|" + _VOLA,
       dillo="Per un acquisto online hai 14 giorni dalla consegna per dirlo, senza dare motivi, e poi altri 14 per rispedire."),
    _l("Garanzia di legge: due anni, e risponde il negozio", r"garanzi|" + _ROTTO, r"negozi|venditor|mediaworld|unieuro|euronics|expert\b|amazon|comprat|acquistat|garanzi", mai=r"meccanic|officin|padron|affitt|condomin",
       dillo="Risponde il negozio, non la marca, per due anni dalla consegna: allega lo scontrino o un'altra prova dell'acquisto."),
    _l("Canone Rai gratis dai 75 anni", r"canone", r"75|anzian|pension|reddito",
       dillo="Non basta una lettera: va mandata una dichiarazione all'Agenzia delle Entrate, e servono 75 anni compiuti e un reddito, insieme al coniuge, fino a 8.000 euro."),
    _l("Canone Rai: non ho la televisione", r"canone",
       dillo="Non basta una lettera: serve la dichiarazione di non detenzione, da mandare ogni anno all'Agenzia delle Entrate, online con SPID o CIE, tramite CAF o per raccomandata."),
    _l("Dati personali: sapere cosa hanno e farli cancellare", r"dati\b|gdpr|privacy|oblio", r"cancell|elimin|rimuov|rimozion|copia|access|sapere|oblio|consenso",
       dillo="È gratis: mandala all'indirizzo scritto nella pagina «privacy» del loro sito. Devono rispondere entro un mese."),
    # --- multe, cartelle, banca, assicurazioni
    _l("Multa sul bus o in metro senza biglietto, e corsa saltata", r"mult|verbale|sanzion", r"bus\b|autobus|metro\b|tram\b|bigliett|controllor|atac\b|atm\b", mai=r"autovelox|ztl\b|semafor|parchegg|divieto|auto\b|macchina",
       dillo="Va mandata entro 30 giorni all'ufficio indicato sul verbale. Se avevi già un abbonamento a tuo nome e l'avevi solo dimenticato, mostralo all'azienda e la multa si annulla."),
    _l("Multa con punti: dire chi guidava", r"mult|verbale|punti", r"chi guidava|conducent|dati della patente",
       dillo="Va mandata entro 60 giorni dalla notifica, con il modulo allegato al verbale, anche se guidavi tu e anche se hai già pagato."),
    _l("Ricorso contro una multa: Prefetto o giudice di pace", r"mult|verbale|contravvenzion|autovelox|ztl\b", r"ricors|contest|oppo|impugn|annull|autotutela|non (?:e )?giust|prefett|giudice", mai=r"assemblea|condomin|invalidita|scolast|bocciat",
       dillo="Puoi mandarlo al Prefetto entro 60 giorni dalla notifica, gratis, oppure andare dal giudice di pace entro 30 giorni. Se paghi, anche con lo sconto, non puoi più fare ricorso."),
    _l("Pagare una cartella a rate", r"rate\b|rateizz|dilazion|rateal", r"cartell|esattorial|riscossione|equitalia",
       dillo="Per la cartella non serve una lettera: fino a 120.000 euro si chiede online all'Agenzia delle Entrate-Riscossione, con «Rateizza adesso»."),
    _l("Pagamento o prelievo mai fatto, carta rubata o clonata", r"addebit|pagament|preliev|moviment|transazion|operazion|carta\b|bonific",
       r"non (?:autorizzat|riconosc|ho fatto|l'ho fatt|li ho fatt|fatt[oaie] da me)|mai (?:fatt|autorizzat)|sconosciut|fraudolent|disconosc|clonat|rubat", mai=r"bollett|contratto",
       dillo="Prima di tutto blocca la carta, dall'app o dal numero della banca. Poi contesta l'addebito per iscritto, appena puoi e comunque entro 13 mesi."),
    _l("Chiudere il conto o cambiare banca", _DISDIRE + r"|chiud|estin", r"conto\b", mai=r"abbonament|palestr|affitt",
       dillo="Chiudere il conto è sempre gratis. Se passi a un'altra banca puoi far fare tutto a quella nuova, in 12 giorni lavorativi."),
    _l("Assicurazione che non paga: reclamo e Arbitro", r"assicurazion|polizza|sinistro|perito\b", _RIVUOLE + r"|non (?:mi |ci |ha |hanno |ancora |vuole )*(?:paga|liquid|rispo)", mai=_DISDIRE,
       dillo="La compagnia ha 45 giorni per rispondere al reclamo; poi puoi rivolgerti online all'Arbitro Assicurativo."),
    _l("Reclamo alla banca e Arbitro Bancario Finanziario", r"banca\b|finanziaria\b|mutuo\b|prestito\b|bancomat|carta di credito|conto corrente", r"reclam|contest|protest",
       dillo="La banca deve rispondere entro 60 giorni, 15 lavorativi se si parla di carte e pagamenti; poi puoi rivolgerti online all'Arbitro Bancario Finanziario."),
    _l("Prestito fra parenti o amici", r"prest", r"parent|amic|familiar|fratell|sorell|genitor|figli|cugin|cognat|zi[oa]\b|padre|madre|scrittura privata|accordo|ricevuta", mai=r"banca|mutuo|finanziari",
       dillo="Firmatelo in due copie, scrivete se è senza interessi e fate il bonifico con la causale «prestito»: così resta la prova anche per il Fisco."),
    # --- viaggi
    _l("Valigia rotta in aereo", r"bagagli|valigi|trolley", r"rott|dannegg|spaccat|distrutt",
       dillo="Va mandata entro 7 giorni, con il modulo PIR fatto in aeroporto, la ricevuta del bagaglio e le foto."),
    _l("Valigia non arrivata o persa dalla compagnia aerea", r"bagagli|valigi|trolley", r"pers|smarrit|non (?:e |mi e )?(?:mai )?arrivat|ritard|mai arrivat",
       dillo="Allega il modulo PIR fatto in aeroporto e gli scontrini. Se la valigia è arrivata in ritardo scrivi entro 21 giorni dalla consegna; se dopo 21 giorni non è arrivata si considera persa."),
    _l("Reclamo per treno, pullman o traghetto: entro quando e poi a chi", _RIVUOLE, r"tren[oi]|trenital|italo\b|frecci|intercity|pullman|flixbus|traghett|nave\b|autobus",
       dillo="Mandalo dal modulo online della compagnia, con il biglietto: entro 3 mesi per treni e pullman, entro 2 per le navi."),
    _l("Come chiedere il risarcimento di un volo", _RIVUOLE, _VOLA,
       dillo="Mandalo dal modulo online della compagnia che ha fatto il volo, con numero del volo, data, nomi e carte d'imbarco. Se entro 30 giorni non risponde c'è la conciliazione gratuita su ConciliaWeb dell'Autorità dei trasporti."),
    _l("Non posso più fare il viaggio organizzato: disdetta o cessione", _DISDIRE + r"|rinunc", r"viaggio|crocier|tour\b|pacchetto|agenzia (?:di )?viagg",
       dillo="L'organizzatore può trattenere la penale scritta nel contratto: spesso conviene cedere il viaggio a un'altra persona, avvisando per iscritto almeno 7 giorni prima.",
       avviso=(7, "giorni", "Se parti {quando}, avvisa entro {entro}.", "")),
    _l("Disdire l'albergo: quanto si paga", _DISDIRE + r"|rimbors", r"albergo|hotel|b&b|prenotazion|airbnb|booking|agriturism|casa vacanz|pensione completa", mai=r"visita|ristorant|medic|esam",
       dillo="È gratis solo se la tariffa dice «cancellazione gratuita» ed entro la data indicata; se no si paga la penale. Conviene proporre anche altre date o un altro ospite."),
    _l("Guidare all'estero l'auto di un'altra persona: la delega", r"deleg", r"guidar|estero|croazia|albania|frontiera|confine", r"auto\b|macchina|veicolo|camper|moto\b",
       dillo="In molti Paesi la firma del proprietario va autenticata da un notaio, e serve anche il libretto originale. In Croazia basta una delega semplice, con la copia del documento del proprietario."),
    # --- uffici, scuola, salute, famiglia
    _l("Delega per ritirare la pensione di un altro", r"deleg", r"pension",
       dillo="Per ritirare la pensione in contanti un foglio firmato non basta: serve la delega INPS (modulo AP14), con la firma autenticata."),
    _l("Delega INPS per un genitore anziano", r"deleg", r"inps\b",
       dillo="Per l'INPS non basta una lettera: la delega si fa online su MyINPS, o allo sportello con il modulo AA08 e la copia del documento."),
    _l("", r"deleg", r"vot(?:o|are|azion)|elezion|scuola|asilo|nido\b|bambin|uscita"),
    _l("Delega per ritirare un documento o andare allo sportello", r"deleg", mai=r"banca|conto\b|post[ea]pay|avvocat|avv\b|notai|procura|legge delega",
       dillo="Allega la copia del documento di chi delega: senza, la rifiutano quasi sempre. Chi va allo sportello porta il suo documento originale."),
    _l("Autocertificazione: quando basta e quando no", r"autocertificaz|autodichiaraz|dichiarazione sostitutiva",
       dillo="Basta la firma, senza bollo e senza autentica. Non vale al posto di un certificato medico."),
    _l("Cambiare o scegliere il medico di base", r"cambi|revoc|scegli|scelta|lasciar", r"medico|pediatra", mai=r"ricett|visita|esam",
       dillo="Per cambiare medico la lettera non serve: si fa online sul portale sanitario della regione con SPID o CIE, oppure allo sportello dell'ASL."),
    _l("Cambiare scuola durante l'anno: il nulla osta", r"nulla ?osta", mai=r"matrimon|spos|stranier|questura|lavoro|paesagg|sismic|cremazion|sepoltur",
       dillo="Prima fatti dire di sì per iscritto dalla scuola nuova, poi chiedi il nulla osta a quella di adesso: la domanda la firmano i genitori."),
    _l("Sospensione a scuola e come fare ricorso", r"sospension|sospes|nota disciplinar|provvediment\w* disciplinar|sanzion", r"scuola|preside|figli|consiglio di classe|student|alunn", mai=r"patente",
       dillo="Va mandato entro 15 giorni all'organo di garanzia della scuola, che deve rispondere entro 10."),
    _l("Bocciato a scuola: vedere i verbali e fare ricorso", r"bocciat|bocciatur|non ammess", r"ricors|contest|verbal|access|compit|scuola|preside",
       dillo="Una lettera alla scuola serve per avere i verbali e i compiti, ma non ferma i tempi: il ricorso al TAR, con un avvocato, va fatto entro 60 giorni dagli esiti."),
    _l("Verbale di invalidità sbagliato: ricorso o aggravamento", r"invalidit|104\b", r"ricors|contest|oppo",
       dillo="Una lettera non basta: il ricorso si fa in tribunale, con un avvocato, entro 6 mesi da quando hai ricevuto il verbale."),
    _l("Testamento scritto a mano", r"testament", mai=r"contest|impugn|biologic|pubblicaz|ered[ei]\b",
       dillo="Vale solo se è scritto tutto a mano da chi lo fa, con la data e la firma in fondo: questo testo va copiato a penna, stampato non vale niente."),
    _l("Denunciare una truffa: querela entro 3 mesi", r"querel|denunc|espost", r"truff|raggir|imbrogli",
       dillo="Va fatta entro 3 mesi da quando ti sei accorto della truffa, ed è gratis: si presenta a polizia o carabinieri, con le chat, le ricevute e l'IBAN o la carta su cui hai pagato."),
    _l("Denuncia e querela: differenza, tempi, come si ritira", r"querel", mai=r"ritir|rimett|remission",
       dillo="Di solito va fatta entro 3 mesi da quando sai del fatto, ed è gratis: si presenta a polizia o carabinieri, senza avvocato, con le prove."),
    _l("Meccanico: conto troppo alto, riparazione sbagliata, auto trattenuta", r"meccanic|officin|carrozzier|gommist", _RIVUOLE + r"|" + _ROTTO + r"|sbagliat|non (?:mi )?ridann|trattien",
       dillo="Se la riparazione è sbagliata scrivilo entro 8 giorni da quando te ne accorgi, con le foto."),
    _l("Reclamo alle Poste per pacchi e lettere", r"poste\b|raccomandata (?:pers|smarrit|mai)", _RIVUOLE + r"|pers|smarrit",
       dillo="Si può fare anche online, sul sito delle Poste, con il codice della spedizione e la ricevuta: di norma rispondono entro 45 giorni lavorativi."),
    _l("Lettera di diffida: come si scrive e che effetto ha + Ditta che prende l'acconto e non finisce i lavori", r"diffid|messa in mora|non (?:ha |hanno |mi ha |mi hanno )?(?:ancora )?(?:finit|finisc|complet|torna|iniziat|cominciat)|sparit|non (?:si )?(?:presenta|risponde)|soldi|acconto",
       r"ditta|impresa|lavori\b|idraulic|elettricist|murator|artigian|falegnam|ristruttur|cantier|acconto", mai=r"tasse|condomin",
       dillo="Mandala per PEC o raccomandata e dai almeno 15 giorni per finire: così, passato il termine, puoi chiedere indietro i soldi non coperti dai lavori."),
    _l("Lettera di diffida: come si scrive e che effetto ha", r"diffid|messa in mora",
       dillo="Mandala con raccomandata con ricevuta di ritorno, o da PEC a PEC, con le copie dei documenti e un termine per rispondere: di solito 15 giorni."),
)


def quale(chiesto) -> Lettera | None:
    """La lettera delle piu' chieste, se e' una di quelle. Di un messaggio lungo contano l'inizio e la fine: in mezzo c'e' il racconto."""
    piana = _piana(chiesto) if isinstance(chiesto, str) else ""
    if len(piana) > 420:
        piana = piana[:300] + " … " + piana[-120:]
    return next((x for x in LETTERE if all(q.search(piana) for q in x.quando) and not (x.mai and x.mai.search(piana))), None) if piana else None


_RE_LA_MANDO = re.compile(r"(?i)\b(?:mand\w+|sped\w+|invi\w+|consegn\w+|scriv\w+)\b[^.,;:?!]{0,40}$")


def _il(g: date) -> str:
    return f"l'{g.day} {tempo.MESI[g.month - 1]} {g.year}" if g.day in (8, 11) else f"il {'1°' if g.day == 1 else g.day} {tempo.MESI[g.month - 1]} {g.year}"


def col_giorno(lettera: Lettera, chiesto: str, oggi: date) -> str:
    """La frase da dire prima del testo, col giorno gia' contato: 6 mesi di preavviso e «a fine giugno» fanno «deve arrivare entro il 30 dicembre». Il 24 dicembre
    Jack scriveva la disdetta e diceva solo «6 mesi»: restavano sei giorni, e chi leggeva non lo sapeva."""
    if not (lettera.avviso and lettera.dillo):
        return lettera.dillo
    quanto, unita, in_tempo, tardi = lettera.avviso
    sue = {d for da, _, d, tipo in tempo._date(chiesto, oggi) if d > oggi and tipo != "vicina" and not _RE_LA_MANDO.search(chiesto[:da])}
    if len(sue) != 1:
        return lettera.dillo
    quando = sue.pop()
    entro = tempo._sposta(quando, -quanto, unita)
    frase = (in_tempo if entro >= oggi else tardi).format(quando=_il(quando), entro=_il(entro) + (", cioè oggi" if entro == oggi else ""), fine=_il(tempo._sposta(oggi, quanto, unita)))
    if not frase:
        return lettera.dillo
    prima, punto, dopo = lettera.dillo.partition(". ")
    return f"{prima}. {frase} {dopo}" if punto else f"{lettera.dillo} {frase}"


_NUMERI = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5}
_N = r"(un[oa]?|due|tre|quattro|cinque|\d{1,3}) (giorn[oi]|settiman[ae]|mes[ei])"
_RE_PREAVVISO = re.compile(rf"(?i)\b{_N}( di preavviso)\b|\b(preavviso (?:di|pari a) ){_N}\b")
_RE_PRESTO = re.compile(r"\b(?:(?:il|dal) mese prossimo|(?:la|dalla) settimana prossima|(?:a|per) fine mese|(?:tra|fra) (?:un|due|tre|1|2|3) mes[ei]|(?:tra|fra) (?:una|due|tre|qualche|\d) settiman[ae]|subito|(?:il prima|al piu presto) possibile|al piu presto)\b")
_E_LO_SA = re.compile(r"\bcontratto\b.{0,40}\b(?:dice|prevede|c'e scritto|parla di|student|transitori)|\b(?:student\w+|transitori\w+|d'accordo|si e accordat\w+|gia parlat\w+)\b")


def _giorni(n: str, unita: str) -> int:
    return (_NUMERI.get(n.lower()) or int(n)) * {"g": 1, "s": 7, "m": 30}[unita[0].lower()]


def preavviso(lettera: Lettera | None, chiesto: str, oggi: date) -> tuple[str, str]:
    """(quanto preavviso ci vuole davvero, la nota per l'AI), se lui ne ha in mente uno piu' corto o vuole andarsene prima; se no ("", ""). «Lascio l'appartamento
    il mese prossimo, tanto basta un mese di preavviso»: la frase in cima diceva sei mesi, e la lettera sotto uno (24/12/2026)."""
    if not (lettera and lettera.prima):
        return "", ""
    piana, (quanto, unita) = _piana(chiesto), lettera.avviso[:2]
    if _E_LO_SA.search(piana):
        return "", ""
    basta = quanto * {"giorni": 1, "mesi": 30}[unita]
    corto = any(_giorni(m[1] or m[5], m[2] or m[6]) < basta for m in _RE_PREAVVISO.finditer(piana))
    presto = m[0] if (m := _RE_PRESTO.search(piana)) else next((_il(d) for da, _, d, tipo in tempo._date(chiesto, oggi)
                                                                if oggi < d < tempo._sposta(oggi, quanto, unita) and tipo != "vicina" and not _RE_LA_MANDO.search(chiesto[:da])), "")
    if not (corto or presto):
        return "", ""
    vero, chiede = lettera.prima
    # Le frasi gia' scritte, da copiare: con la spiegazione l'AI scriveva «le chiedo se accetta di chiudere il contratto con un preavviso di 6 mesi».
    return f"{quanto} {unita}", (f"\n\n[Nota dell'app: il preavviso che ha in mente lui non basta. Nel testo ci sono queste due frasi, uguali, una dopo l'altra: «{vero}» «{chiede.format(quando=f'già {presto}' if presto[:3] in ('il ', 'l\'8', 'l\'1', 'tra', 'fra', 'a f') else 'il prima possibile')}» "
                                 "Poi il motivo che ha detto lui. Di quando se ne va e dei mesi di preavviso il testo non dice altro.]")


def col_preavviso(risposta: str, giusto: str) -> str:
    """Nel testo da copiare il preavviso e' quello vero, se l'AI ne ha scritto uno piu' corto."""
    if not giusto or "```" not in (risposta or ""):
        return risposta
    basta = _giorni(*giusto.split())

    def metti(m: re.Match) -> str:
        if _giorni(m[1] or m[5], m[2] or m[6]) >= basta:
            return m[0]
        return giusto + m[3] if m[1] else m[4] + giusto
    return re.sub(r"```.*?```", lambda b: _RE_PREAVVISO.sub(metti, b[0]), risposta, flags=re.S)


# ------------------------------------------------------------------------------------------- quello che si dice all'AI
ACCANTO_A_UN_TESTO = ("\n\n[Nota dell'app: chiede un testo da scrivere, e lo riceve. Ma se le schede qui sopra dicono che quel testo non serve, che non basta, o che la cosa si fa in un "
                      "altro modo (per esempio online) o entro un certo giorno, diglielo prima del testo, in una o due frasi. Nel testo metti solo quello che serve a chi lo riceve.]")
_DILLO_COSI = ("\n\n[Nota dell'app: chiede un testo da scrivere, e lo riceve sempre, completo. Comincia la risposta con questa frase, uguale: «{dillo}» Poi subito il blocco col testo. "
               "Il testo e' una lettera intera ma semplice, da 3 a 6 frasi brevi, come la scriverebbe una persona: a chi, che cosa e' successo, che cosa chiede (il rimborso, "
               "la conferma scritta, la risposta), la firma. Parla chi la firma. Ci vanno i fatti che ha detto lui{dati}, e nient'altro: quando scade il contratto, che cosa dice la "
               "legge o che cosa e' gia' stato fatto non si scrive, se non l'ha detto lui. Dove manca un dato metti una casella come [nome].]")
_PER_LA_LETTERA = """Una persona in Italia chiede di scrivere una lettera, una mail o un modulo. Queste sono schede gia' pronte e controllate. Ce n'e' una che dice una regola da sapere
prima di mandarlo: se quel testo serve davvero, a chi e come si manda, entro quando, che cosa gli spetta? Rispondi con una riga sola, senza spiegare:
SCHEDA: <numero, o due numeri se servono tutte e due>
   se parla proprio di quello che lui vuole ottenere con quel testo
NO
   se nessuna ne parla, anche se ci sono le stesse parole
{schede}"""


def accanto(dillo: str = "", chiesto: str = "", oggi: date | None = None) -> str:
    """La nota che va insieme alle schede. Le cifre e le date dette da lui sono scritte anche qui: un'AI ha messo «[importo]» dove lui aveva detto 250 euro."""
    if not dillo:
        return ACCANTO_A_UN_TESTO
    date_sue = [tempo.giorno_scritto(d).split(" ", 1)[1] for _, _, d, _ in tempo._date(chiesto, oggi)] if oggi and chiesto else []
    detti = caselle.importi(chiesto) + list(dict.fromkeys(date_sue))
    return _DILLO_COSI.format(dillo=dillo, dati=f" (per esempio {', '.join(detti[:6])})" if detti else "")


def per_la_lettera(chiesto: str, history, schede: list[str]) -> list[dict]:
    return [{"role": "system", "content": _PER_LA_LETTERA.format(schede="\n".join(f"{n}. {s}" for n, s in enumerate(schede, 1)))}, {"role": "user", "content": smista.col_filo(chiesto, history)}]


# ------------------------------------------------------------------------------------------- la frase, alla fine, c'e' davvero
def _nuda(testo: str) -> str:
    return " ".join(re.findall(r"\w+", campi._piatto(testo)))


def _dice_lo_stesso(frase: str, dillo: str) -> bool:
    """Una frase dell'AI che ripete a modo suo quella da dire: piu' della meta' delle sue parole piene sono li' dentro."""
    sue = {p for p in _nuda(frase).split() if len(p) > 3}
    return len(sue) >= 3 and sum(p in _nuda(dillo).split() for p in sue) >= 0.6 * len(sue)


_RE_CON_LA_PRESENTE = re.compile(r"(?i)\b((?:con|tramite|mediante) (?:la|questa) (?:presente|lettera|mail|comunicazione),? (?:(?:io|vi|le|ti|formalmente) )?)(disdetto|recesso|dimissiono)(?= (?:il|la|lo|l['’]|i|le|dal|dall['’]|dalla|dallo)\b| (?:l|dall)['’])")
_COME_SI_DICE = {"disdetto": "disdico", "recesso": "recedo", "dimissiono": "mi dimetto"}


def con_la_frase(risposta: str, dillo: str) -> str:
    """La risposta con la frase in cima, se l'AI non l'ha scritta (o l'ha cambiata). Quello che c'e' prima del testo e dice la stessa cosa se ne va."""
    if "present" in (risposta or "") or "comunicazione" in (risposta or ""):
        risposta = _RE_CON_LA_PRESENTE.sub(lambda m: m[1] + _COME_SI_DICE[m[2].lower()], risposta)   # «con la presente disdetto il contratto»
    if dillo and "[" in (risposta or ""):   # una casella al posto del saluto: quello lo sa scrivere anche l'app
        risposta = re.sub(r"(?im)^\[(?:saluto|saluti|formula di saluto)(?: iniziale)?\],?[ \t]*$", "Buongiorno,", risposta, count=1)
    if not dillo or not (risposta or "").strip() or _nuda(dillo) in _nuda(risposta):
        return risposta
    prima, recinto, dopo = risposta.partition("```")
    if recinto and len(prima) <= 900:
        tenute = [" ".join(f for f in re.split(r"(?<=[.!?])\s+", riga) if not _dice_lo_stesso(f, dillo)) for riga in prima.split("\n")]
        prima = "\n".join(tenute).strip()
        return f"{dillo}\n\n" + (f"{prima}\n\n" if prima else "") + recinto + dopo
    return f"{dillo}\n\n{risposta.lstrip()}"
