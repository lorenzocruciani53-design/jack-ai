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
_UN_TESTO = re.compile(r"\b(?:scriv\w+|prepar\w+|redig\w+|butta(?:mi)? giu|stendi|compil\w+|letter(?:a|ina)|e-?mail|mail|pec|raccomandat[ao]|modulo|bozza|modello|fac ?simile)\b|\b(?:fammi|fai|mi fai|mi serve|fare)\b.{0,20}\b(?:disdett\w+|deleg\w+|diffid\w+|reclam\w+|ricors\w+|sollecit\w+|contestazion\w+|"
                      r"richiest\w+|domanda|autocertificaz\w+|autodichiaraz\w+|testo|messaggio)\b")
_HA_DELLE_REGOLE = re.compile(r"\b(?:disdett\w+|disdir\w*|disdic\w+|recess\w+|recede\w+|recedo|dimission\w+|dimett\w+|licenzi\w+|diffid\w+|reclam\w+|ricors\w+|contest\w+|rimbors\w+|risarcim\w+|indennizz\w+|raccomandat\w+|pec|messa in mora|sollecit\w+|deleg\w+|"
                             r"autocertificaz\w+|autodichiaraz\w+|preavvis\w+|istanza|caparra|deposito cauzionale|cauzione|affitt\w+|inquilin\w+|padron\w+ di casa|proprietari\w+|condomini\w+|amministrator\w+|bollett\w+|assicurazion\w+|banca|inps|"
                             r"agenzia delle entrate|comune|questura|ferie|congedo|maternita|aspettativa|part ?-?time|stipendi\w+|busta paga|tfr|garanzia|multa|verbale|cartella (?:esattoriale|di pagamento)|rateizz\w+|rate|residenza|mantenimento|eredita|testament\w+|"
                             r"abbonament\w+|contratto|operatore|gestore|fornitore|volo|bagagli\w*|valigi\w+|trolley|pacco|reso|voltur\w+|cartella clinica|acconto|infiltrazion\w+|dati personali|(?:miei|suoi|nostri) dati|privacy|gdpr|restituir\w+|restituzion\w+|incinta|gravidanza|difettos\w+|nulla ?osta|querel\w+|canone rai|scrittura privata|prestito)\b")
_SENZA_REGOLE = re.compile(r"\b(?:d'amore|babbo natale|befana|augur\w+|di presentazione|motivazional\w+|candidatur\w+|curriculum|cv|annunci\w*|recension\w+|poesi\w+|discors\w+|tema|(?<!la )(?<!vi )(?<!lo )invit\w+|(?:di|per|a) ringrazi\w+|condoglianz\w+|post(?! ?-?vendita)|"
                          r"didascali\w+|slogan|storia|racconto|avviso (?:ai|per i) client\w+|(?:un|scriv\w+|prepar\w+|fare) cartello)\b|^ringrazi")
_DA_MANDARE = re.compile(r"\b(?<!mi )(?<!ci )(?<!non )(?:manda(?:gli|le|lo|la|li|ci|mela|melo|glielo|gliela)?|mandate|invia(?:gli|le|lo|la|li|mela|melo)?|spedisci\w*|inoltra\w*|rispondi(?:gli|le)?)\b")   # e' un'azione: li' comanda l'azione
_NON_LO_CHIEDE = re.compile(r"^(?:ciao |scusa |jack )*(?:come|che|cosa|cos'e|quando|quanto|dove|perche|chi|quale?|si puo|posso|devo|e obbligatori\w+)\b|\b(?:ho ricevuto|mi (?:ha|hanno) (?:mandato|scritto|inviato)|mi e arrivat\w+|e arrivat\w+)\b(?!.*\b(?:scriv|prepar|rispond))")
# «Devo mandare la disdetta a Sky, mi prepari il testo?», «come scrivo la disdetta della palestra?»: comincia come una domanda, ma vuole il testo.
_LO_CHIEDE = re.compile(r"\b(?:mi (?:prepar|scriv|fai|faresti|aiut|butt|serv|impost)|scriv(?:imi|ermi|ila|ilo)\b|(?:scrivi|prepara) (?:la |una |il |un )?(?:letter\w+|mail|e-?mail|pec|disdett\w+|raccomandata|reclamo|testo)\b|prepar(?:ami|armi|ala|alo)\b|fammi\b|aiut(?:ami|armi) a|come (?:la |lo )?(?:scrivo|imposto|formulo)\b)")
_COMINCIA_CHIEDENDO = re.compile(r"^(?:ciao |scusa |senti |jack |per favore |mi )*(?:(?:scrivi|prepara|redigi|stendi|compila|fammi)\b|(?:una? )?(?:mail|e-?mail|pec|lettera|raccomandata|messaggio) (?:a|ad|al|allo|alla|all'|ai|agli|alle|per|di)\b)")
_COMINCIA_COSI = re.compile(r"^(?:una? |un )?(?:deleg|disdett|autocertificaz|autodichiaraz|diffid|reclam|ricors|sollecit|contestazion\w (?:del(?:la|l')? ?)?(?:bollett|fattur|mult|verbal|addebit|disciplin|conto)|lettera di (?:dimission|disdett|diffid|reclam|recess|contestaz|licenziam|messa in mora)|"
                            r"richiesta (?:formale |scritta )?di (?:rimbors|risarciment|indennizz|restituzion|chiusur|annullament|rateizz|voltur|aspettativ|conged|anticip))\w*\b")
# «Mi hanno trattenuto 400 euro per un graffio che c'era gia', contesta»: la richiesta sta in fondo. Vale se e' una delle piu' chieste (quale).
_IL_NOME = r"(?:reclamo|sollecito|diffida|ricorso|contestazione|lettera|e-?mail|mail|pec)"
_FINISCE_CHIEDENDO = re.compile(rf"[,;:.] ?(?:e )?(?:(?:scrivi(?:gli|le)?|contesta|sollecita|reclama|protesta)(?: tu)?(?: (?:un|una|il|la) {_IL_NOME})?|(?:fai|fammi) (?:un|una|il|la) {_IL_NOME}|(?:un )?(?:reclamo|sollecito|diffida|ricorso))[ .!]*$")
# «Disdetta palestra quanto tempo prima»: e' una domanda, anche senza il punto di domanda. «Reclamo alla compagnia, hanno attivato un servizio che non ho mai
# chiesto» no: il «che» del racconto non chiede niente. Si guarda prima dell'inizio del racconto, e poi solo come comincia ogni pezzo (25/12/2026).
_CHE_COSA = r"che (?:cosa|document\w+|modul\w+|succede|devo|posso|prove|tempi)"
_DOMANDE = re.compile(rf"\b(?:quant[oaie]|quando|come|cosa|{_CHE_COSA}|serve|si puo|posso|devo|vale|costa|entro|obbligatori\w+|dove|chi)\b")
_IL_FATTO = re.compile(r"[,;:.]|\b(?:perche|visto che|dato che|siccome|poiche|in quanto|dopo che)\b")
_DOMANDA_DOPO = re.compile(rf"(?:e |ma )?(?:quant[oaie]|quando (?:va|si|devo|posso|scade)|come (?:si|la|lo|devo|posso|faccio)|cosa|{_CHE_COSA}|serve|si puo|posso|devo (?:mandar|far|spedir|pagar|allegar|metter|scriver)\w*|vale|costa|entro quant\w|entro quando|e obbligatori\w+|"
                           r"dove (?:si|la|lo|devo|va)|chi (?:paga|la|lo|deve|puo|firma))\b")
_INCOLLATA = re.compile(r"\b(?:gentile (?:client|signor|utent)|spett|egregi|distinti saluti|cordiali saluti|la informiamo|numero di pratica)")   # una lettera ricevuta, non una da scrivere
_A_CHI = (r"\b(?:scriv\w+|chiedi|contesta|sollecita|segnala|comunica|e-?mail|mail|pec|lettera|messaggio|raccomandata) (?:(?:una?|un'|due|qualche) ?(?:e-?mail|mail|pec|lettera|messaggio|righe|riga|reclamo|sollecito) )?(?:a|ad|al|alla|allo|all'|ai|agli|alle|per il|per la|per l') ?"
          r"(?:una? |uno |quell[oa] |quest[oa] |mi[oa] |miei |nostr[oa] |vecchi[oa] )*(?:negozi|venditor|ditta|impresa|meccanic|officin|carrozzier|amministrat|padron|proprietari|locator|inquilin|banca|compagnia|assicurazion|comune|scuola|preside|palestra|piscina|gestore|fornitor|condomini|idraulic|elettricist|murator|serrament|agenzia|"
          r"albergo|hotel|b&b|corriere|post[ea]\b|inps|asl|client|amazon|mobilific|ikea|sito\b|servizio clienti|teatro|organizzator|noleggi|autonoleggi|lavanderi|tintori|parrucchier|estetist|centro estetico|catering|fotograf)")
_E_UN_PROBLEMA = re.compile(r"\b(?:rott|guast|non (?:si |mi |ci |ha |hanno |ancora )*(?:funzion|accend|va\b|part|scald|raffredd|caric|paga|sald|risponde|arriv)|difett|ripar|sostitu|sbagliat|soldi|rimbors|perd(?:e|ita)\b|infiltr|muffa|rumor|puzz|gocciol|di nuovo|ritard|manca|disdi|disdett|annull|rinunc|reclam|"
                            r"pagat|addebit|mai (?:stat\w )?(?:arrivat|consegnat|ricevut)|non (?:[\w']+ ){0,4}?(?:arrivat|consegnat|ricevut)|smarrit|spaccat|dannegg|graffi|scheggiat|macchiat|rovinat|bruciat|scolorit|strappat|sfondat|divers[oaie] (?:da|colore|misura|taglia|modello)|"
                            r"(?:colore|misura|taglia|modello) divers|risarc|restitu|ridar|ridia|riaver|rivoglio|cauzion|caparra|acconto|piu (?:alt[oa]|car[oa]) del preventivo)")
_A_CHI = re.compile(_A_CHI)


def _piana(testo: str) -> str:
    return " ".join(smista._senza_accenti(testo).split())


def con_regole(chiesto) -> bool:
    """Chiede di scrivere una disdetta, un reclamo, una richiesta: un testo che per la legge o per un ufficio va fatto in un certo modo."""
    if not isinstance(chiesto, str) or not 12 <= len(chiesto) <= LUNGA:
        return False
    piana = _piana(chiesto)
    if _DA_MANDARE.search(piana):
        return False
    if len(piana) <= 300 and "?" not in piana and _COMINCIA_COSI.match(piana) and not _INCOLLATA.search(piana):
        prima, *poi = _IL_FATTO.split(piana)
        if not _DOMANDE.search(prima) and not any(_DOMANDA_DOPO.match(p.strip()) for p in poi):
            return True
    if _SENZA_REGOLE.search(piana) or _NON_LO_CHIEDE.search(piana) and not (_LO_CHIEDE.search(piana) or _COMINCIA_CHIEDENDO.match(piana)):
        return False
    return bool(_UN_TESTO.search(piana) and (_HA_DELLE_REGOLE.search(piana) or _RE_SE_NE_VA.search(piana)) or _LO_CHIEDE.search(piana) and _HA_DELLE_REGOLE.search(piana) and re.search(r"\b(?:disdett|deleg|diffid|reclam|ricors)", piana)
                or _A_CHI.search(piana) and _E_UN_PROBLEMA.search(piana) or _FINISCE_CHIEDENDO.search(piana) and quale(chiesto) is not None)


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
    a: tuple[str, ...] = ()        # a chi puo' andare (i nomi di _CHI). Vuoto = a chiunque meno _NON_E_LUI; «+persona» = anche a loro; «*» = proprio a chiunque


# La frase in cima parla a chi scrive al negozio, al padrone di casa, all'ufficio. «Scrivi all'avvocato: il capo non mi paga», «scrivi a mia
# sorella che il concerto e' annullato»: «mandala per raccomandata» li' non c'entra (25/12/2026).
_NON_E_LUI = ("studio", "persona", "cliente")


def _va_bene_per(x: Lettera, a_chi: str) -> bool:
    if not a_chi or not x.schede or "*" in x.a:
        return True
    if not x.a or x.a[0].startswith("+"):
        return a_chi not in _NON_E_LUI or f"+{a_chi}" in x.a
    return a_chi in x.a


def _l(schede: str, *quando: str, mai: str = "", dillo: str = "", avviso: tuple = (), prima: tuple = (), a: str = "") -> Lettera:
    return Lettera(tuple(s.strip() for s in schede.split(" + ") if s.strip()), tuple(re.compile(rf"\b(?:{q})") for q in quando), re.compile(rf"\b(?:{mai})") if mai else None, dillo, avviso, prima, tuple(a.split()))


# A chi va. «Consegnato» e «sbagliato» stanno nel reclamo al negozio e in quello all'ospedale, e la frase in cima era la stessa: «Paga il
# venditore». Su 62 lettere di tutti i giorni 28 avevano la regola di un'altra (25/12/2026). Quando chi la riceve si sa, vale solo la sua.
_CHI = {
    "scuola": r"scuol[ae](?! (?:guida|di ))|preside|dirigente scolastic[oa]|prof(?:essor\w*)?|maestr[aeio]|insegnant[ei]|docent[ei]|segreteria|universit\w+|rettor\w+|asilo|nido|educatric[ei]|relator[ei]",
    "comune": r"comune|anagrafe|sindac[oa]|vigili|polizia|carabinieri|municipio|questura|prefett\w+|regione|provincia|tribunale|ministero|biblioteca|ufficio (?:tecnico|tributi|scuola|casa)",
    "casa": r"padron[ea] di casa|proprietari\w*(?! (?:del|della|dell'|dei|di) ?(?!casa|appartament|immobil|alloggi|monolocal|bilocal|stanza))|locator[ei]|inquilin[oaie]|affittuari\w*|conduttore|agenzia immobiliare",
    "condominio": r"amministrat\w+|condomin\w+|portier\w+|portinai\w*",
    "lavoro": r"capo\w*|titolar[ei]|dator[ei]|principale|responsabile|direttor[ei]|direttrice|collegh\w+|collega|risorse umane|ufficio (?:del )?personale|sindacat\w+|superior[ei]",
    "cliente": r"client[ei]",
    "vicino": r"vicin[oaie]|dirimpettai\w+",
    "persona": r"amic\w+|ex|cognat\w+|fratell\w+|sorell\w+|cugin\w+|zi[oa]|suocer\w+|nipot\w+|mamm[ae]|madre|padre|papa|figli\w*|marito|moglie|fidanzat\w+|genitor[ei]|nonn[oaie]|gener[oi]|nuor[ae]|compagn[oaie]|ragazz[oaie]|"
               r"proprietari\w+ (?:del|della|dell'|dei) ?\w+|allenator[ei]|parroco|squadra|gruppo",
    "salute": r"medic[oi]|dottor\w*|dentista|ospedale|asl|asst|farmacia|veterinari\w+|clinica|pronto soccorso|pediatra|laboratorio|fisioterapista|psicolog\w+|oculista|cup|studio (?:medico|dentistico)",
    "officina": r"officin[ae]|meccanic[oi]|carrozz\w+|gommist[ai]|concessionari[oa]|autosalone|autofficina|elettrauto",
    "mangiare": r"ristorant[ei]|pizzeri[ae]|bar|trattori[ae]|osteri[ae]|pasticceri[ae]|gelateri[ae]|panetteri[ae]|macelleri[ae]|pub|catering|deliveroo|glovo|just ?eat|uber eats",
    "hotel": r"hotel|alberg\w+|b&b|bed and breakfast|agriturism\w+|campegg\w+|villaggio|airbnb|booking|residence|ostello|resort|casa vacanz\w+",
    "viaggio": r"compagni[ae] (?:aere[ae]|di navigazione|marittima|dei traghetti)|ryanair|easy ?jet|wizz\w*|ita airways|vueling|volotea|lufthansa|agenzi[ae] (?:di )?viagg\w+|tour operator|trenitalia|italo|trenord|ferrovie|flixbus|itabus|"
               r"traghett\w+|moby|tirrenia|grimaldi|costa crociere|azienda (?:dei |di )?trasport\w+",
    "noleggio": r"(?:auto)?nolegg\w+|hertz|avis|europcar|sixt|parchegg\w+|garage|taxi|tassist\w+",
    "cura": r"parrucchier\w+|estetist\w+|centro (?:estetico|benessere|massaggi)|barbier\w+|lavanderi[ae]|tintori[ae]|sart[aeo]\w*|calzola\w+|tatuator\w+",
    "svago": r"teatro|cinema|ticketone|ticketmaster|vivaticket|museo|piscin[ae]|palestr[ae]|circolo|club|associazione|accademia|scuola (?:guida|di \w+)|autoscuola|corso|organizzator[ei]|festival|stadio|parco",
    "lavori": r"idraulic\w+|elettricist\w+|murator[ei]|imbianchin\w+|falegnam\w+|giardinier\w+|fabbro|piastrellist\w+|costruttor[ei]|geometra|architett\w+|fotograf\w+|fiorist\w+|traslocator\w+|antennist\w+|wedding planner|impresa edile",
    "studio": r"avvocat\w+|notai\w*|commercialist\w+|consulent\w+|caf|patronato",
    "soldi": r"banc(?:a|he)|finanziari[ae]|assicurazion[ei]|assicurator[ei]",
    "enti": r"inps|agenzia delle entrate|inail",
    "poste": r"post[ea](?: italiane)?",
    "giornale": r"giornal[ei]|rivista|redazione|editore|quotidiano",
    "gestori": r"enel|eni|plenitude|a2a|hera|iren|sorgenia|edison|acea|tim|vodafone|wind\w*|iliad|fastweb|eolo|tiscali|sky|dazn|gestor[ei]|operatore|acquedotto|(?:compagnia|fornitore|societa) (?:del|della|dell'|di) ?(?:luce|gas|telefon\w+|acqua|energia)",
    "negozio": r"negozi\w*|venditor[ei]|venditrice|amazon|zalando|shein|temu|ebay|vinted|wallapop|sito|corrier[ei]|mobilifici\w*|ikea|mediaworld|unieuro|euronics|decathlon|supermercat\w+|rivenditor[ei]|fornitor[ei]|produttor[ei]|servizio clienti|assistenza",
}
_A_CHI_VA = re.compile(r"\b(?:scriv\w+|prepar\w+|e-?mail|mail|pec|lettera|messaggi\w*|raccomandata|reclam\w*|rispost\w*|rispond\w*|sollecit\w*|richiesta|diffida|disdetta|righe|testo)\b(?: [\w'-]+){0,5}? "
                       # «la pay tv intestata a mio marito», «insieme a mia sorella»: non e' chi la riceve
                       r"(?<!intestat[oaie] )(?<!nome )(?<!insieme )(?<!vicino )(?<!accanto )(?<!davanti )(?<!fino )(?<!grazie )(?<!prestat[oaie] )(?<!regalat[oaie] )(?<!vendut[oaie] )(?<!affittat[oaie] )"
                       r"(?:a|al|allo|alla|all'|ai|agli|alle|per il|per lo|per la|per l'|per i|per gli|per le) ?(?:(?:una?|uno|quell[oa]|quest[oa]|mi[oae]|miei|nostr[oaie]|vostr[oaie]|vecchi[oa]|su[oa]|nuov[oa]|signora?) |(?:un|quell|quest)')*"
                       r"(?:" + "|".join(f"(?P<{chi}>{parole})" for chi, parole in _CHI.items()) + r")\b")


_DISDIRE = r"disdett|disdi[rc]|recess|reced|annull|chiuder|chiusura|cancella[rz]|interromp|rescind|rescission|uscire dal contratto"
_RIVUOLE = r"rimbors|risarc|indennizz|compensazion|reclam|sollecit|contest|protest|soldi|riaver|restitu|ridar"
_ROTTO = r"rott|guast|difett|si (?:spegn|blocc|stacc|ferm)\w* (?:da sol|sempre|di continuo|ogni|continuamente)|non (?:si |mi |ci )?(?:funzion|accend|va\b|part|scald|raffredd|caric)|smesso di|ripar|perd(?:e|ita)\b|infiltr|muffa|umidita|allag"
_IN_NEGOZIO = r"(?:in|dal|al|nel) (?:un |quel |questo |vostro |suo )?negozio\b(?! online)"
_PIU_DEL_PREVENTIVO = (r"(?:conto|fattura|importo|prezzo finale|chiest\w|chiedono|chiede|chiedendo|vuole|vogliono|pagat\w|pagare|costat\w)\b.{0,80}\b(?:(?:piu (?:alt[oa]|car[oa]|del|di)|superior\w|oltre|il doppio|in piu)\b.{0,30}preventiv|(?:invece|rispetto)\b.{0,30}preventiv)|"
                       r"preventiv\w+ (?:[\w']+ ){0,6}?(?:e (?:poi|ora|adesso|invece)|ma|poi) .{0,40}(?:chied|chiest|vuole|vogliono|conto|fattura|pagar|pagat)")
_HANNO_ANNULLATO = (r"(?:hanno|avete|e stat\w|sono stat\w|viene|vengono) (?:gia )?(?:annullat|cancellat|soppress)|(?:crociera|viaggio|vacanza|tour|pacchetto|prenotazione|soggiorno) (?:[\w'-]+ ){0,3}?e (?:annullat|cancellat|soppress)|annullat\w da (?:loro|voi)|overbooking|"
                    r"(?:hotel|albergo|b&b|struttura|booking|airbnb|agenzia|organizzator\w*|compagnia|tour operator|villaggio) (?:mi |ci )?ha (?:annullat|cancellat)")
_NON_CI_PUO_ANDARE = (r"non (?:posso|possiamo|riesco|riusciamo|potro|potremo|(?:sono|siamo|ho|abbiamo) (?:potut|riuscit))|pers[oa] (?:il |l'|la |lo )?(?:vol|aere|tren|nave|traghett|coincidenz)|malat|ricover|lutto|"
                      r"mort[oaie]\b|influenza|febbre|operazion|prenotazion|cancellazion")
_SI_LAMENTA = r"sporc|rumor|puzz|guast|muffa|colazione|scortes|fredd|divers\w (?:da|dalle|dalla)|foto\b"
_DOVE_SI_DORME = r"albergo|hotel|b&b|bed and breakfast|agriturism|residence|villaggio|airbnb|booking|casa vacanz|(?:appartament\w+|casa|villetta) (?:al mare|in montagna|per le vacanze)"
_LAVORO_FATTO = (r"(?:ha|hanno|avete|aveva|avevano|avevate|abbiate) (?:[\w']+ ){0,2}?(?:cambiat|montat|mess|fatt|riparat|aggiustat|installat|posat|sistemat|rifatt|lasciat|vernic|imbianc|sostitui|costrui|consegnat|ridat|finit|rovinat|rott|pagat|cost)|"
                 r"(?:fatt|montat|mess|posat|installat|cambiat|riparat|sistemat|rifatt|imbiancat|verniciat|pagat|consegnat|ritirat)[oaie]\b|di nuovo|mal[ei]\b|(?:le|la|il|i|lo|gli) (?:[\w']+ )?nuov[oaie]\b|appena|(?:il|i|suo|suoi|vostr[oi]|dei|sul|nel) lavor[oi]\b|ancora|stort|sbagliat|tagliando|"
                 r"dopo (?:il (?:suo |vostro )?(?:lavoro|montaggio)|la (?:sua |vostra )?(?:riparazione|posa|revisione)|(?:nemmeno |neanche |solo |appena )?(?:un|una|due|tre|pochi|poche|\d+) (?:giorn|settiman|mes|or[ae]|ann))")
_COMPRATA = r"ordinat|comprat|acquist|negozi|venditor|amazon|online|sito\b|noleggi"
_CANONE_DI_ALTRO = r"affitt|locazion|mensil|concordat|proprietari|padron|inquilin|leasing|nolegg"
_SI_OPPONE = r"oppos|oppong|oppor(?:si|mi|ci|re)?\b"   # «opportuno» no
_SI_PRENOTA = r"prenotazion|appuntament|visita|cena\b|tavolo|bigliett|concert|spettacol|teatro|cinema|noleggi|albergo|hotel|b&b|viaggio|vacanz|crocier|treno|traghett|corso\b|lezion|iscrizion"   # con un giorno fissato i 14 giorni non ci sono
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
_ALTRI_AFFITTI = r"box\b|garage|negozio|ufficio|capannon|commercial|turistic|b&b|vacanz|posto auto|hotel|albergo"
_E_SUA_LA_CASA = r"(?:mi[oa]|miei|nostr[oi]|al|all'|agli?|ai|gli|l') ?(?:mi[oe]i? )?inquilin|al conduttore|sono (?:il|la) (?:proprietari|padron|locator)|riprender\w* (?:la )?casa|riaver\w* (?:la )?casa|la casa (?:mi )?serve a"
_VOLA = r"vol[oi]\b|aere[oai]|ryanair|easyjet|wizz|ita airways|vueling|volotea|lufthansa|aeroport"

LETTERE = (
    # --- lavoro
    _l("", _LASCIA, _NON_E_UN_LAVORO),
    _l("Dimissioni: come si danno e come si ritirano", _LASCIA, r"colf\b|badant|domestic|baby ?sitter|dipendente pubblic|statal",
       a="*", dillo="Per colf, badanti e dipendenti pubblici basta la lettera: il modulo online non serve."),
    _l("Dimissioni: come si danno e come si ritirano + Dimettersi con un figlio piccolo o in gravidanza", _LASCIA, r"figli|bambin|bimb|neonat|incint|gravidanz|maternit|partorit|parto\b",
       a="*", dillo="La lettera da sola non basta: le dimissioni valgono solo se le dai online su servizi.lavoro.gov.it, con SPID o CIE, oppure gratis con un patronato o un sindacato. "
             "In gravidanza, e fino ai 3 anni del figlio, vanno anche confermate all'Ispettorato del lavoro."),
    _l("Dimissioni: come si danno e come si ritirano", _LASCIA, mai=r"padron\w+ di casa|affitt|appartament|cena\b|corso\b|riunion|scuola|comune\b|ospedal|asl\b|minister|carabinier|polizi|militar|esercito|insegnant|docent|maestr|collaborazion|partita iva|stage\b|tirocin",
       a="*", dillo="La lettera da sola non basta: le dimissioni valgono solo se le dai online su servizi.lavoro.gov.it, con SPID o CIE, oppure gratis con un patronato o un sindacato."),
    _l("Licenziare la badante o la colf: preavviso", r"licenzi|mandar\w* via|preavvis", r"colf\b|badant|domestic|baby ?sitter|donna delle pulizie|signora delle pulizie",
       a="*", dillo="Va dato anche il preavviso: sotto le 25 ore a settimana 8 giorni fino a 2 anni di lavoro e 15 oltre, da 25 ore in su 15 giorni fino a 5 anni e 30 oltre."),
    _l("Contestare un licenziamento: 60 giorni di tempo", r"contest|impugn|" + _SI_OPPONE, r"licenziament|licenziat", mai=r"contestazione disciplinare",
       dillo="Va mandata entro 60 giorni da quando hai ricevuto la lettera di licenziamento, firmata, per raccomandata o PEC: dopo non si può più fare niente."),
    # La scrive il titolare a un suo dipendente: la frase di sotto, «rispondi entro…», era per chi la riceve (25/12/2026).
    _l("Lettera di contestazione: come rispondere", r"contestazion|richiamo\b|provvediment\w* disciplinar", r"dipendent|autist|operai|camerier|commess[oa]|impiegat|lavorator|magazzinier|barist|cuoc[oh]|apprendist|corrier|addett",
       mai=r"rispond|rispost|giustific|(?:mi|ci) (?:ha|hanno|e|sono)\b|ho ricevut|ricevut[oa] (?:una|la)|bollett|fattur|mult[ae]\b|verbale", a="*",
       dillo="Scrivi i fatti precisi, col giorno e l'ora, e dai almeno 5 giorni per rispondere: prima non si può dare nessuna sanzione, a parte il richiamo a voce. Falla vedere al consulente del lavoro prima di consegnarla."),
    _l("Lettera di contestazione: come rispondere", r"contestazion\w* disciplinar|lettera di (?:contestazion|richiam)|richiamo (?:scritt|disciplinar)|provvediment\w* disciplinar|giustificazion\w* .{0,25}(?:lavoro|azienda|datore|capo)",
       mai=r"scuola|preside|alunn|student",
       dillo="Rispondi entro i giorni scritti nella lettera, che sono almeno 5: conviene farlo sempre, con fatti, date e prove."),
    _l("Stipendio in ritardo o non pagato", r"stipend|busta paga|mensilita|(?:la|mia) paga\b|paga (?:di|del|mensile|settimanale)\b|straordinari[oi]?\b", r"non (?:mi |ci |l'|lo |ho |ha |hanno |abbiamo |e |sono |stat\w |ancora |mai )*(?:pag|arriv|ricev|vers)|arretrat|ritard|sollecit|manca(?:no|t\w)?\b|reclam|diffid|messa in mora|chieder\w* .{0,20}(?:pagament|pagarmi)",
       mai=r"aument|part ?-?time|ferie\b|affitt|inquilin|assemblea|(?:al|all') ?(?:sindacat|ispettorat|avvocat)", a="lavoro", dillo="Mandala per raccomandata o PEC, così resta la prova, e scrivi i mesi, gli importi e un termine per pagare, per esempio 10 giorni."),
    _l("Anticipo del TFR per casa o spese mediche", r"tfr\b|liquidazione", r"anticip", mai=r"dann[oi]\b|sinistr|assicurazion",
       dillo="Serve lavorare da almeno 8 anni nella stessa azienda: si può chiedere una volta sola, fino al 70%, e vanno allegati i documenti della casa o delle cure."),
    _l("TFR: quando arriva dopo la fine del lavoro", r"tfr\b", mai=r"anticip|fondo pension|busta",
       dillo="Il contratto collettivo di solito dà all'azienda 30-60 giorni dalla fine del lavoro: passati quelli, mandala per raccomandata o PEC e chiedi anche gli interessi."),
    _l("Congedo parentale: mesi, soldi ed età del figlio", r"congedo parental|maternita facoltativ|congedo facoltativ|astensione facoltativ",
       dillo="L'avviso al datore di lavoro va dato almeno 5 giorni prima, e prima di iniziare va fatta anche la domanda all'INPS.",
       avviso=(5, "giorni", "Se cominci {quando}, avvisalo entro {entro}.", "")),
    _l("Incinta: quando dirlo al datore e cosa cambia", r"incinta|gravidanza|aspetto un (?:bambin|figli)", r"dator|capo\b|titolar|azienda|lavoro|ufficio|responsabil", mai=r"licenzi|dimission|dimett|badante|colf|visit|collega\b|moglie|compagna\b|fidanzata|sorella|rientr|part ?-?time|dalla (?:gravidanza|maternita)", a="lavoro",
       dillo="Conviene dirlo presto e per iscritto: le protezioni sul lavoro partono da quando il datore lo sa. Il certificato con la data del parto va dato prima dell'inizio della maternità."),
    _l("Aspettativa senza stipendio per motivi di famiglia", r"aspettativa",
       dillo="Per gravi motivi di famiglia l'azienda deve rispondere entro 10 giorni e spiegare un eventuale no; per un viaggio o un progetto personale dipende dal contratto collettivo o da un accordo."),
    _l("Passare da tempo pieno a part time e tornare indietro", r"part ?-?time|tempo parziale|tempo pieno|full ?-?time",
       mai=r"contratt\w* di lavoro nuovo|cerco|candid", dillo="Serve un accordo scritto con l'azienda, che di regola può dire di no: per questo conviene spiegare bene il motivo."),
    _l("Chi decide quando si va in ferie", r"ferie\b", r"chied|richiest|domanda|autorizz|permess", mai=r"non godut|pagament|pagat|residu", a="lavoro"),
    # --- casa
    _l("TARI, la tassa sui rifiuti: chi la paga", r"tari\b|tassa (?:sui |dei |per i |della )?(?:rifiuti|spazzatura|immondizia)", r"esen[zt]|riduzion|scont|vuot|disabitat|non (?:ci )?(?:abit|viv)|chiuder|cessazion|disdett|disdir|cancell",
       dillo="Una casa vuota di solito non paga solo se è senza mobili e senza luce, gas e acqua attivi. La richiesta va al Comune: guarda sul suo sito se c'è il modulo per la TARI."),
    _l("Il proprietario vuole indietro la casa: disdetta e tempi", _DISDIRE + r"|non (?:lo |la |gli |glielo |vi )?rinnov|lasci|liber|sfratt|preavvis", _E_SUA_LA_CASA, mai=_ALTRI_AFFITTI + r"|cauzion|deposito",
       dillo="Deve arrivare almeno 6 mesi prima della scadenza. Alla fine dei primi 4 anni (3 nel concordato) deve anche dire uno dei motivi previsti dalla legge; alla seconda scadenza il motivo non serve.",
       avviso=(6, "mesi", "Se il contratto scade {quando}, deve arrivare entro {entro}.", "Se il contratto scade {quando}, il termine era {entro}: è passato, e il contratto si rinnova.")),
    _l("Affitto non pagato: lo sfratto e come fermarlo", r"inquilin|affittuari|conduttor", r"non (?:mi |ci |ha |hanno |ancora |piu )*(?:pag|vers|sald)|arretrat|mensilit|in ritardo|moros|sollecit", mai=r"proprietari|padron|locator|disdett|sono (?:l'|un )?inquilin",
       dillo="Mandala per raccomandata o PEC, con i mesi, gli importi e un termine per pagare. Con più di 20 giorni di ritardo puoi anche chiedere lo sfratto, ma decide sempre il giudice."),
    _l("Affitto non pagato: lo sfratto e come fermarlo", r"affitt|mensilit", r"in ritardo|non (?:riesco|posso|ce la faccio|riusciamo|possiamo)|arretrat|dilazion|a rate\b|qualche (?:giorno|settimana) in piu|piu tempo", r"proprietari|padron|locator", mai=r"disdett|cauzion|aument|caldaia|" + _ROTTO,
       dillo="Proponi per iscritto date e cifre precise: con più di 20 giorni di ritardo il proprietario può già chiedere lo sfratto."),
    _l("Deposito cauzionale dell'affitto", r"cauzion|deposito", _RIVUOLE + r"|affitt|casa\b|proprietari|padron", mai=r"bagagl|hotel|albergo|b&b|campegg|vacanz|nolegg|titoli\b|conto\b|chiavi|(?:al|all'|alla|agli) ?(?:(?:mi[oa]|miei|nostr[oi]|vecchi[oa]?) )*(?:inquilin|affittuari|conduttor)", a="casa condominio",
       dillo="Mandala per raccomandata, con un termine per pagare: il proprietario può trattenere solo i danni veri, oltre il normale uso, o affitti e spese non pagati, e deve dimostrarlo."),
    _l("Disdetta dell'affitto da parte dell'inquilino", _DISDIRE + r"|preavvis|lascio|lasciare",
       r"affitt|locazion|locator|padron\w+ di casa|inquilin|conduttor|monolocal|bilocal|(?:disdett\w+|disdi\w+|recess\w+|preavvis\w+|lasci\w+) (?:[\w']+ ){0,3}?(?:l')?(?:casa|appartament\w+|stanza|camera)\b",
       mai=_ALTRI_AFFITTI + r"|assicurazion|polizza|mutuo|internet|fibra|luce|gas\b|abbonament|prenotazion|pulizi|assistenza|consegn|pacco|testament|ered(?:e|i|it\w+)\b", a="casa condominio",
       dillo="Va mandata per raccomandata o PEC con 6 mesi di preavviso (3 se è un contratto per studenti). Se il contratto non ti lascia uscire quando vuoi, ci va scritto anche un motivo grave, "
             "come un trasferimento di lavoro o una malattia.",
       avviso=(6, "mesi", "Per andare via {quando} deve arrivare entro {entro}.", "Se arriva oggi, i 6 mesi finiscono {fine}: fino a quel giorno l'affitto si paga, a meno che il proprietario accetti di finire prima."),
       prima=("Le comunico che lascio la casa con 6 mesi di preavviso.", "Vorrei però andare via {quando}: le chiedo se accetta di chiudere il contratto prima.")),
    _l("Casa in affitto: chi paga le riparazioni + Casa in affitto con muffa o guasti: pagare meno?", _ROTTO, r"padron\w+ di casa|proprietari|locator|affitt", mai=r"vacanz|turistic|airbnb|b&b|ospit[ei]\b|(?:casa|appartamento|villetta) (?:al mare|in montagna)", a="casa condominio",
       dillo="Mandala per raccomandata o PEC, con le foto e un termine per riparare, e intanto continua a pagare l'affitto: smettere da soli è rischioso."),
    _l("Infiltrazioni dal piano di sopra: chi paga i danni", r"infiltr|perdita\b(?! di (?:tempo|soldi))|perde (?:acqua|il |la |dal)|macchi[ae] (?:di |d')?(?:umid|acqua|sul|in)|bagnat|piove (?:in|dal|dentro)|acqua (?:[\w']+ ){0,3}?(?:scend|col[ai]|gocciol|entra|viene giu|cade)|(?:scend|col[ai]|gocciol|entra|cade|viene giu)\w* (?:[\w']+ ){0,2}?acqua",
       r"vicin|piano di sopra|condomin|amministrat|soffitto", a="condominio vicino casa soldi persona",
       dillo="Mandala subito al vicino e all'amministratore, con foto e video con la data, e chiedi di aprire la polizza del palazzo o del vicino."),
    _l("Contestare una decisione dell'assemblea", r"contest|impugn|" + _SI_OPPONE, r"assemblea|deliber",
       dillo="Ci sono solo 30 giorni, e una lettera non li ferma: prima del giudice serve la mediazione, con un avvocato."),
    _l("Assemblea di condominio: avviso, delega, riunione in video", r"deleg", r"assemblea|condomin",
       a="*", dillo="La delega va scritta e firmata, e si può dare a chiunque, ma mai all'amministratore."),
    _l("Assemblea di condominio: avviso, delega, riunione in video", r"convoc", r"assemblea|condomin"),
    _l("Rumori, fumo e odori dei vicini", r"rumor|chiass|schiamazz|musica|abbai|odor|puzz|fumo\b", r"vicin|condomin|amministrat|inquilin"),
    # --- contratti, bollette, acquisti
    _l("Auto venduta, demolita o rubata: che fine fa la polizza", r"assicurazion|polizza|rc\b|rca\b", r"vendut|demolit|rottamat|(?:rubat|furto).*(?:disdi[rc]|disdett|premio)|(?:disdi[rc]|disdett|premio).*(?:rubat|furto)", r"auto\b|macchina|moto\b|motorino|scooter|furgone", mai=r"mult[ae]\b|verbale|non (?:mi |ci |ha |hanno |ancora |vuole )*(?:paga|liquid|rispo)", a="soldi",
       dillo="Puoi chiudere il contratto e farti ridare la parte di premio non usata, oppure spostare la polizza su un'altra tua auto. Allega la prova della vendita, della demolizione o della denuncia."),
    _l("Auto o moto rubata: denuncia, bollo e assicurazione", r"assicurazion|polizza", r"rubat|furto", r"auto\b|macchina|moto\b|motorino|scooter|furgone", mai=r"non (?:mi |ci |ha |hanno |ancora |vuole )*(?:paga|liquid|rispo)|reclam|sollecit", a="soldi",
       dillo="Allega la denuncia fatta a Polizia o Carabinieri. Se la polizza copre il furto la compagnia di solito vuole tutte le chiavi: tienile da parte."),
    _l("Incidente d'auto: cosa fare e quando pagano", r"assicurazion|polizza|compagnia", r"incident|sinistr|tampon", r"auto\b|macchina|moto\b|motorino|scooter|furgone|tampon|targa|modulo blu|constatazion|stradal", r"risarc|rimbors|dann(?:i|o|egg\w+)\b|denunc|aprire|comunic|avvis",
       mai=r"non (?:mi |ci |ha |hanno |ancora |vuole |si )*(?:paga|liquid|rispo|sent)|reclam|sollecit|offert|troppo poco|disdi[rc]|disdett", a="soldi",
       dillo="Con due veicoli e senza feriti gravi si scrive alla propria compagnia, se no a quella di chi ha torto. L'offerta deve arrivare entro 30 giorni se il modulo blu ha tutte e due le firme, entro 60 se ne manca una."),
    _l("Assicurazione auto scaduta: i 15 giorni", _DISDIRE + r"|non rinnov", r"assicurazion|polizza|rc\b|rca\b", r"auto\b|macchina|moto\b|motorino|scooter|furgone|rc ?auto|rca\b",
       dillo="Per la RC auto la disdetta non serve: dura un anno, non si rinnova da sola e alla scadenza puoi cambiare compagnia."),
    _l("Disdire l'abbonamento a una TV a pagamento", _DISDIRE, r"sky\b|dazn|now ?tv|tv a pagamento|pay ?-?tv|mediaset|timvision|infinity|decoder",
       dillo="Mandala nel modo scritto nel contratto (area clienti, PEC o raccomandata) e tieni la prova: bloccare solo la carta non chiude il contratto."),
    _l("Merce, abbonamento o fattura mai chiesti", r"mai (?:chiest|firmat|richiest|sottoscritt|ordinat|volut|attivat)|non (?:richiest|chiest|ho (?:chiest|firmat|ordinat|richiest|attivat))|a mia insaputa", r"contratt|abbonament|servizi|merce|fattur|pacco|attivazion",
       mai=_LUCE_E_GAS, dillo="Non devi pagare quello che non hai chiesto: fatti mandare la prova del contratto, e se hanno già preso i soldi contesta l'addebito alla banca."),
    _l("Contratto di luce o gas mai richiesto", r"mai (?:chiest|firmat|richiest|sottoscritt|volut|attivat)|non (?:richiest|chiest|ho (?:chiest|firmat|richiest))|a mia insaputa|senza (?:che .{0,20})?(?:firm|chied|autorizz|(?:il )?mio consens)", _LUCE_E_GAS,
       dillo="Mandala al nuovo fornitore entro 40 giorni dalla prima bolletta: deve provare lui che il contratto l'hai voluto."),
    _l("Addebito automatico sul conto sbagliato o da fermare", r"addebit|domiciliaz|sdd\b|rid\b", r"abbonament|palestr|bollett|rat[ae]\b|disdett|automatic|dirett|mensil", r"banca\b|conto\b", mai=r"carta\b|paypal|commission", a="soldi",
       dillo="Puoi farti rimborsare un addebito diretto dalla banca entro 8 settimane, senza spiegare perché. L'abbonamento però va disdetto anche con la ditta."),
    _l("Disdire telefono, internet o cellulare", _DISDIRE, _TELEFONIA, mai=r"palestr|affitt|assicurazion|ordine\b|ordinat|conto\b|" + _SI_PRENOTA, a="gestori negozio",
       dillo="Se passi a un altro operatore tenendo il numero non mandarla: ci pensa quello nuovo, e disdicendo prima puoi perdere il numero. Dopo 24 mesi si chiude senza penali, con al massimo un mese di preavviso."),
    _l("Palestra e abbonamenti: disdetta e rinnovo automatico", _DISDIRE + r"|non rinnov", r"palestr|piscin|abbonament|crossfit|centro (?:sportiv|estetic|benessere)|yoga|pilates|danza|rivista|giornale", a="svago giornale gestori negozio cura noleggio",
       mai=r"tren|autobus|bus\b|metro\b|app\b|iphone|google play|(?:hanno|ha|avete|stat\w|viene|vengono) (?:annullat|cancellat|sospes|chius|saltat)|mort[oa]\b|defunt|decedut|" + _TELEFONIA,
       dillo="Mandala per iscritto e tieni la ricevuta. Se il contratto ha una scadenza, di regola vale fino a quel giorno, a meno che non preveda l'uscita anticipata."),
    _l("Bolletta pagata due volte: riavere i soldi", r"bollett|fattura .{0,30}(?:luce|gas\b|acqua|energia|telefon|internet)", r"due volte|doppi", a="gestori comune",
       dillo="Mandalo a chi ti manda la bolletta, con il codice cliente e le ricevute dei due pagamenti: per luce e gas devono rispondere entro 30 giorni."),
    _l("Reclamo su una bolletta e Sportello per il consumatore", r"bollett|contator|conguagli", _RIVUOLE + r"|errat|sbagliat|alt[ae]\b|esagerat|rettific|ricalcol", mai=r"rate\b|rateizz|" + _TELEFONIA, a="gestori comune",
       dillo="Mandalo a chi ti manda la bolletta, all'indirizzo per i reclami scritto lì sopra, con il codice cliente e la foto del contatore. Se non risponde entro 40 giorni per luce e gas (50 per l'acqua) "
             "c'è la conciliazione gratuita di ARERA."),
    # La valigia prima del pacco: «valigia consegnata rotta» e' della compagnia aerea, se non e' una valigia comprata.
    _l("Valigia rotta in aereo", r"bagagli\w*|valigi|trolley", r"rott|dannegg|spaccat|distrutt|sfondat|ammaccat|squarciat", mai=_COMPRATA, a="viaggio",
       dillo="Va mandata entro 7 giorni, con il modulo PIR fatto in aeroporto, la ricevuta del bagaglio e le foto."),
    _l("Valigia non arrivata o persa dalla compagnia aerea", r"bagagli\w*|valigi|trolley", r"pers[oaie]\b|perdut|smarrit|sparit|ritard|mai (?:stat\w )?(?:arrivat|consegnat|uscit)|non (?:[\w']+ ){0,4}?(?:arrivat|consegnat|uscit|ritrovat|torn)", mai=_COMPRATA, a="viaggio",
       dillo="Allega il modulo PIR fatto in aeroporto e gli scontrini. Se la valigia è arrivata in ritardo scrivi entro 21 giorni dalla consegna; se dopo 21 giorni non è arrivata si considera persa."),
    _l("Pacco segnato «consegnato» ma mai ricevuto", r"pacco|ordine|spedizion|merce", r"mai (?:arrivat|ricevut|consegnat)|non (?:[\w']+ ){0,3}?(?:arrivat|ricevut|consegnat)", a="negozio",
       dillo="Scrivi al venditore, non al corriere: finché il pacco non è nelle tue mani il rischio è suo, e ti spettano un nuovo invio o i soldi."),
    _l("Pacco arrivato rotto o prodotto sbagliato", r"pacco|ordine|ordinat|articolo|consegn|(?:negozio|venditor|sito\b|amazon|zalando|ikea|mobilific).{0,60}arrivat|arrivat.{0,60}(?:negozio|venditor|sito\b|amazon|zalando|ikea|mobilific)", r"rott|dannegg|scheggiat|graffiat|ammaccat|incrinat|crepat|macchiat|strappat", a="negozio",
       mai=r"bollett|padron|affitt|bagagl|carta d'identita|passaport|patente|document[oi]|cedolin|tesi|tesin|compit[oi]|esam[ei]|analisi|refert|cantier|lavori\b|casa consegnat|appartament|auto\b|macchina\b(?! (?:del|da) )|moto\b|foto\b|abbiamo|ho consegnat",
       dillo="Paga il venditore, anche se il danno è successo nel viaggio: allega le foto dell'oggetto e dell'etichetta."),
    # Comprato in negozio: i 14 giorni non ci sono, e la lettera puo' solo chiedere una cortesia (nell'esame scriveva il recesso lo stesso, 24/12/2026).
    _l("Pacco arrivato rotto o prodotto sbagliato", r"pacco|ordine|ordinat|articolo|consegn|(?:negozio|venditor|sito\b|amazon|zalando|ikea|mobilific).{0,60}arrivat|arrivat.{0,60}(?:negozio|venditor|sito\b|amazon|zalando|ikea|mobilific)", r"sbagliat|divers|incomplet|manca|invece d(?:i|el|ell)", a="negozio",
       mai=r"indirizzo|(?:ho|abbiamo) sbagliat|bollett|padron|affitt|bagagl|carta d'identita|passaport|patente|document[oi]|cedolin|tesi|tesin|compit[oi]|esam[ei]|analisi|refert|cantier|lavori\b|casa consegnat|appartament|auto\b|macchina\b(?! (?:del|da) )|moto\b|foto\b|abbiamo|ho consegnat",
       dillo="Risponde il venditore: chiedi quello giusto o il pezzo che manca, con il ritiro a spese sue, e allega le foto. Se non provvede ti spettano i soldi."),
    _l("Garanzia, ripensamento e cambio merce: tre cose diverse", _DISDIRE + r"|reso\b|render|restitu|riport|ripens|cambi(?:o|ar\w*)\b|non mi (?:piac|va\b|sta\b)", _IN_NEGOZIO + r"|scontrino|alla cassa|di persona",
       mai=r"online|internet|sito\b|amazon|zalando|shein|temu\b|vinted|caparra|acconto|ordinat|su misura|contratto|preventivo|finanziament|a rate|" + _ROTTO,
       dillo="In negozio non ci sono 14 giorni per ripensarci: per legge valgono solo per gli acquisti online, al telefono o a domicilio. Il negozio può però accettare un cambio o un buono per cortesia, e questo testo glielo chiede."),
    _l("Ripensarci dopo un acquisto online: 14 giorni", _DISDIRE + r"|reso\b|rendere|restitu|ripens|diritto di recesso", r"online|internet|amazon|zalando|shein|temu\b|sito|acquist|comprat|ordine", mai=_IN_NEGOZIO + r"|vinted|subito\b|wallapop|difett|rott|guast|dati\b|privacy|gdpr|account|acconto|caparra|fornitor|su misura|" + _VOLA + "|" + _SI_PRENOTA, a="negozio",
       dillo="Per un acquisto online hai 14 giorni dalla consegna per dirlo, senza dare motivi, e poi altri 14 per rispedire."),
    _l("Mobili, cucina o auto nuova che non arrivano", r"mobil[ei]\b|cucina|divano|armadio|letto\b|materass|poltron|lavatrice|frigo|(?:auto|macchina) nuova|ordine|ordinat|consegn", r"non (?:[\w']+ ){0,4}?(?:arriv|consegn)|in ritardo|ritardo (?:di|nella|della)|doveva\w* (?:arriv|consegn|essere consegn)|ferm[oa] (?:in|da)|slitta",
       mai=r"stipend|" + _VOLA + r"|tren[oi]\b|traghett|bagagl|valigi|pizz|cena\b|pranzo|a domicilio|carta d'identita|passaport|document|tesi|foto\b|certificat|lavori\b|fornitor|per il (?:ristorante|negozio|bar|mio locale)", a="negozio",
       dillo="Dai un ultimo termine per iscritto, per esempio 15 giorni: se non consegnano nemmeno entro quel giorno puoi annullare l'ordine e riavere tutti i soldi."),
    _l("Capo rovinato o perso in lavanderia", r"lavanderi|tintori", r"rovinat|pers[oaie]\b|perdut|smarrit|macchi|scolorit|ristrett|infeltrit|strappat|buc(?:o|hi|at)|bruciat|rimbors|risarc|dann|reclam", mai=r"assum|dipendent", a="cura",
       dillo="Mandala subito, al massimo entro 8 giorni, con le foto e la ricevuta. Di solito rimborsano il valore di oggi del capo, non il prezzo da nuovo."),
    _l("Danni da parrucchiere o estetista", r"parrucchier|estetist|barbier|centro estetic|tint[ae]\b|meches|ceretta|tatuator", r"rovinat|bruciat|sbagliat|macchiat|rimbors|risarc|dann(?:i|o|egg\w+)\b|ustion|scottat|reclam|troppo (?:scur|chiar|cort)|cadono|caduti", mai=r"pacchetto|abbonament|disdi[rc]|appuntament", a="cura",
       dillo="Scrivi entro 8 giorni da quando te ne accorgi, con le foto e la ricevuta: puoi chiedere di rifare il lavoro gratis, uno sconto o i soldi indietro."),
    _l("Garanzia di legge: due anni, e risponde il negozio", r"garanzi|" + _ROTTO, r"negozi|venditor|mediaworld|unieuro|euronics|expert\b|amazon|comprat|acquistat|garanzi", mai=r"assicura|polizz|sinistr|perit[oi]\b|grandin|meccanic|officin|padron|affitt|condomin", a="negozio",
       dillo="Risponde il negozio, non la marca, per due anni dalla consegna: allega lo scontrino o un'altra prova dell'acquisto."),
    _l("Canone Rai gratis dai 75 anni", r"canone", r"75|anzian|pension|reddito", mai=_CANONE_DI_ALTRO,
       dillo="Non basta una lettera: va mandata una dichiarazione all'Agenzia delle Entrate, e servono 75 anni compiuti e un reddito, insieme al coniuge, fino a 8.000 euro."),
    _l("Canone Rai: non ho la televisione", r"canone", r"rai\b|tv\b|tivu|televis|bollett|canone$|canone[,.;:!?]", mai=_CANONE_DI_ALTRO,
       dillo="Non basta una lettera: serve la dichiarazione di non detenzione, da mandare ogni anno all'Agenzia delle Entrate, online con SPID o CIE, tramite CAF o per raccomandata."),
    _l("Dati personali: sapere cosa hanno e farli cancellare", r"dati personali|(?:mie[i]|suo[i]|nostri) dati|dati (?:che|di (?:me|mio|mia))\b|gdpr|privacy|oblio|(?:cancell|elimin|rimuov)\w+ (?:[\w']+ ){0,3}?(?:dati|account|profilo)", r"cancell|elimin|rimuov|rimozion|copia|access|sapere|oblio|consenso",
       dillo="È gratis: mandala all'indirizzo scritto nella pagina «privacy» del loro sito. Devono rispondere entro un mese."),
    # --- multe, cartelle, banca, assicurazioni
    _l("Multa arrivata tardi, o di un'auto già venduta", r"mult[ae]\b|verbale", r"vendut", r"auto\b|macchina|moto\b|motorino|scooter|furgone", mai=r"guidav|conducent|dati della patente",
       dillo="Scrivi subito all'ufficio che ha fatto la multa, con gli estremi della vendita: così la mandano al nuovo proprietario."),
    _l("Multa sul bus o in metro senza biglietto, e corsa saltata", r"mult[ae]\b|verbale|sanzion", r"bus\b|autobus|metro\b|tram\b|bigliett|controllor|atac\b|atm\b", mai=r"autovelox|ztl\b|semafor|parchegg|divieto|auto\b|macchina",
       dillo="Va mandata entro 30 giorni all'ufficio indicato sul verbale. Se avevi già un abbonamento a tuo nome e l'avevi solo dimenticato, mostralo all'azienda e la multa si annulla."),
    _l("Multa con punti: dire chi guidava", r"mult[ae]\b|verbale|punti", r"chi guidava|conducent|dati della patente",
       dillo="Va mandata entro 60 giorni dalla notifica, con il modulo allegato al verbale, anche se guidavi tu e anche se hai già pagato."),
    _l("Ricorso contro una multa: Prefetto o giudice di pace", r"mult[ae]\b|verbale|contravvenzion|autovelox|ztl\b", r"ricors|contest|" + _SI_OPPONE + r"|impugn|annull|autotutela|non (?:e )?giust|prefett|giudice", mai=r"assemblea|condomin|invalidita|scolast|bocciat",
       dillo="Puoi mandarlo al Prefetto entro 60 giorni dalla notifica, gratis, oppure andare dal giudice di pace entro 30 giorni. Se paghi, anche con lo sconto, non puoi più fare ricorso."),
    _l("Pagare una cartella a rate", r"rate\b|rateizz|dilazion|rateal", r"cartell|esattorial|riscossione|equitalia",
       dillo="Per la cartella non serve una lettera: fino a 120.000 euro si chiede online all'Agenzia delle Entrate-Riscossione, con «Rateizza adesso»."),
    _l("Pagamento o prelievo mai fatto, carta rubata o clonata", r"addebit|pagament|preliev|moviment|transazion|operazion|carta\b|bonific",
       r"non (?:autorizzat|riconosc|ho fatto|l'ho fatt|li ho fatt|fatt[oaie] da me)|mai (?:fatt|autorizzat)|sconosciut|fraudolent|disconosc|clonat|rubat", mai=r"bollett|contratto|carta (?:d'identita|di circolazione|verde|fedelta|dei servizi)",
       dillo="Prima di tutto blocca la carta, dall'app o dal numero della banca. Poi contesta l'addebito per iscritto, appena puoi e comunque entro 13 mesi."),
    _l("Chiudere il conto o cambiare banca", r"(?:chiu[ds]\w*|estin\w+|estinzione|disdett\w+|disdi\w+|recess\w+|reced\w+|trasfer\w+) (?:[\w']+ ){0,4}?conto\b|conto (?:[\w']+ ){0,3}?(?:chiu[ds]|estin)\w*|cambi\w+ banca", mai=r"abbonament|palestr|affitt|bonific|appuntament", a="soldi poste",
       dillo="Chiudere il conto è sempre gratis. Se passi a un'altra banca puoi far fare tutto a quella nuova, in 12 giorni lavorativi."),
    _l("Offerta dell'assicurazione troppo bassa dopo un incidente", r"offert", r"assicurazion|compagnia|sinistro|perito", r"bass[ao]|poc[oa]|insufficient|non (?:basta|copre|accett|mi va)|rifiut|ridicol|alza|aument", mai=r"polizza vita|mutuo|" + _DISDIRE, a="soldi",
       dillo="Puoi incassare la somma come acconto: non chiude la pratica, se non firmi «a saldo». Per avere di più allega preventivi e foto, e se puoi una perizia tua."),
    _l("Assicurazione che non paga: reclamo e Arbitro", r"assicurazion|polizza|(?:il|del|un|mio|di|numero) sinistro\b|perito\b", r"reclam|sollecit|contest|protest|non (?:mi |ci |ha |hanno |ancora |vuole |si )*(?:paga|liquid|rispo|sent)|rifiut|negat|respint|troppo (?:poco|bass)|offert", mai=_DISDIRE,
       dillo="La compagnia ha 45 giorni per rispondere al reclamo; poi puoi rivolgerti online all'Arbitro Assicurativo."),
    _l("Reclamo alla banca e Arbitro Bancario Finanziario", r"banca\b|finanziaria\b|mutuo\b|prestito\b|bancomat|carta di credito|conto corrente", r"reclam|contest|protest",
       dillo="La banca deve rispondere entro 60 giorni, 15 lavorativi se si parla di carte e pagamenti; poi puoi rivolgerti online all'Arbitro Bancario Finanziario."),
    _l("Un cliente o un conoscente non paga: come farsi dare i soldi", r"client|committent|fattura\b|fatture\b", r"non (?:mi |ci |ha |hanno |ancora |mai |e |stat\w )*(?:pag|sald)|insolut|scadut|sollecit|mai pagat|mancat\w+ pagament", r"pag|sald|soldi|euro\b|compens", mai=r"bollett|stipend|affitt|" + _LUCE_E_GAS + r"|telefon|internet",
       a="+cliente +persona", dillo="Se il primo sollecito non basta mandala per PEC o raccomandata, con quanto, perché ed entro quando pagare, per esempio 15 giorni: così interrompi la prescrizione e partono gli interessi."),
    _l("Prestito fra parenti o amici", r"prestit|prestat|prestar|prestan|presto (?:i |dei |dieci|cento|mille|duemila|\d)", r"parent|amic|familiar|fratell|sorell|genitor|figli|cugin|cognat|zi[oa]\b|padre|madre|scrittura privata|accordo|ricevuta", mai=r"banca|mutuo|finanziari|rida[itr]|restitui(?:sc|te|mi|rmi)|(?:ha|hai|hanno) (?:ancora )?(?:ridat|restituit)|indietro|rivogl|riaver|mi dev[ie]\b",
       a="*", dillo="Firmatelo in due copie, scrivete se è senza interessi e fate il bonifico con la causale «prestito»: così resta la prova anche per il Fisco."),
    # --- viaggi
    _l("Reclamo per treno, pullman o traghetto: entro quando e poi a chi", _RIVUOLE, r"tren[oi]\b|trenital|italo\b|frecci|intercity|pullman|flixbus|traghett|nave\b|autobus", mai=r"trasferta|abbonament|prenotazion", a="viaggio comune",
       dillo="Mandalo dal modulo online della compagnia, con il biglietto: entro 3 mesi per treni e pullman, entro 2 per le navi."),
    _l("Come chiedere il risarcimento di un volo", _RIVUOLE, _VOLA, mai=r"parchegg|bar\b|ristorant|hotel|albergo|b&b|navett|taxi|nolegg|negozi|giocattol|bagagl|valigi|trasferta", a="viaggio",
       dillo="Mandalo dal modulo online della compagnia che ha fatto il volo, con numero del volo, data, nomi e carte d'imbarco. Se entro 30 giorni non risponde c'è la conciliazione gratuita su ConciliaWeb dell'Autorità dei trasporti."),
    _l("Non posso più fare il viaggio organizzato: disdetta o cessione", _HANNO_ANNULLATO, r"viaggio|crocier|tour\b|pacchetto|vacanza", mai=r"lavoro|trasferta|" + _VOLA + r"|tren[oi]\b|albergo|hotel|b&b|airbnb", a="viaggio",
       dillo="Se annulla l'organizzatore ti spettano tutti i soldi e, se ha colpa, anche un indennizzo."),
    _l("Vacanza rovinata: viaggio organizzato diverso dalle promesse", r"agenzia (?:di )?viagg|tour operator|pacchetto|viaggio organizzat|crocier", r"divers\w (?:da|dalle|dalla)|sporc|rumoros|pessim|rovinat|disserviz|senza (?:la |il |l')?(?:piscina|animazione|aria|acqua)|non (?:c'era|c'erano|funzion)",
       mai=_DISDIRE + r"|rinunc|bagagl|valigi", a="viaggio",
       dillo="Va detto subito all'organizzatore, già durante il viaggio e per iscritto, con le foto: deve rimediare. Al ritorno puoi chiedere lo sconto e i danni, entro 2 anni."),
    _l("Non posso più fare il viaggio organizzato: disdetta o cessione", _DISDIRE + r"|rinunc", r"viaggio|crocier|tour\b|pacchetto (?:vacanz|viagg|turistic|tutto compreso)|agenzia (?:di )?viagg", mai=r"lavoro|trasferta|" + _HANNO_ANNULLATO, a="viaggio",
       dillo="L'organizzatore può trattenere la penale scritta nel contratto: spesso conviene cedere il viaggio a un'altra persona, avvisando per iscritto almeno 7 giorni prima.",
       avviso=(7, "giorni", "Se parti {quando}, avvisa entro {entro}.", "")),
    _l("Disdire l'albergo: quanto si paga", _DISDIRE, r"albergo|hotel|b&b|airbnb|booking|agriturism|campegg|residence|casa vacanz|pensione completa|prenotazion\w* (?:[\w']+ ){0,3}?(?:camera|stanza|soggiorn|nott[ei]\b)", mai=r"visita|medic|esam|cauzion|deposito|" + _HANNO_ANNULLATO, a="hotel viaggio",
       dillo="È gratis solo se la tariffa dice «cancellazione gratuita» ed entro la data indicata; se no si paga la penale. Conviene proporre anche altre date o un altro ospite."),
    _l("Disdire l'albergo: quanto si paga", r"rimbors", _NON_CI_PUO_ANDARE, r"albergo|hotel|b&b|airbnb|booking|agriturism|campegg|residence|casa vacanz|pensione completa|prenotazion\w* (?:[\w']+ ){0,3}?(?:camera|stanza|soggiorn|nott[ei]\b)", mai=r"visita|cauzion|deposito|" + _SI_LAMENTA + "|" + _HANNO_ANNULLATO, a="hotel viaggio",
       dillo="È gratis solo se la tariffa dice «cancellazione gratuita» ed entro la data indicata; se no si paga la penale. Conviene proporre anche altre date o un altro ospite."),
    _l("L'albergo non ha la stanza prenotata", _DOVE_SI_DORME, r"overbooking|non (?:avevano|aveva|c'era|c'e) (?:piu )?(?:la |una |nessuna )?(?:camera|stanza|posto|prenotazion)|(?:stanza|camera) (?:non c'era|gia (?:data|occupata))|" + _HANNO_ANNULLATO, a="hotel viaggio casa",
       dillo="Devono trovarti loro una sistemazione di pari categoria, senza spese in più. Se non la accetti ti spetta indietro quanto hai pagato, o il doppio se era una caparra."),
    _l("Camera diversa dalle foto, sporca o rumorosa", _DOVE_SI_DORME, r"sporc|divers\w (?:da|dalle|dalla)|rumoros|vista (?:mare|lago|monti)|foto\b|rott|non (?:funzion|part|andav)|puzz|insett|scarafagg|muffa|senza (?:l')?(?:aria|acqua|riscaldament)|guast", mai=r"addebit|pers[oaie]\b|dimenticat|fattura|disdi[rc]|annull|cauzion|conferm\w+ (?:la |una )?prenotazion|ospit[ei]\b|(?:la|nella) mia casa|affittato", a="hotel viaggio casa",
       dillo="Allega le foto della stanza e dell'annuncio e chiedi uno sconto o il rimborso di una parte. Se sei ancora lì dillo subito alla reception: chi si lamenta solo a casa ottiene poco."),
    _l("Auto rubata o graffiata in un parcheggio a pagamento", r"parchegg|garage|autorimess", r"graffi|ammacc|rubat|dann(?:i|o|egg\w+)\b", r"auto\b|macchina|moto\b|scooter", mai=r"nolegg|affitt|condomin|vicin|mult[ae]\b", a="noleggio",
       dillo="Mandala per PEC o raccomandata al gestore, con le foto, il biglietto e la ricevuta, e chiedi di salvare i video. Se il parcheggio ha la sbarra o il personale di solito risponde lui, anche se un cartello dice «non custodito»."),
    _l("Caparra o acconto per l'albergo o la casa: che cosa si perde", r"caparra|acconto", r"albergo|hotel|b&b|agriturism|campegg|residence|villaggio|casa vacanz|(?:appartament\w+|casa|villetta) (?:al mare|in montagna|per le vacanze)", mai=r"cauzion",
       a="+persona", dillo="Se rinunci tu, la caparra di solito la tengono loro, mentre per l'acconto contano le condizioni di annullamento. Se sono loro a non darti la stanza puoi pretendere il doppio della caparra."),
    _l("Addebito per danni dopo aver riconsegnato l'auto a noleggio", r"noleggi|hertz|avis\b|europcar|sixt", r"graffi|dann(?:i|o|egg\w+)\b|ammaccatur|righ[ae]\b|addebit|riconsegn", mai=r"annull|prenotazion|multa|verbale", a="noleggio soldi",
       dillo="Contesta subito per iscritto, con le foto dell'auto, e chiedi le prove e il conto della riparazione."),
    _l("Concerto, corso o evento annullato: i soldi", r"concert|spettacol|teatro|partita|festival|event[oi]\b|corso\b|lezion|bigliett", r"(?<!ho )(?<!abbiamo )(?:annullat|cancellat|rinviat|spostat|rimandat|saltat)", r"rimbors|soldi|reclam|bigliett|riaver|restitu|recuper", mai=r"tren[oi]\b|traghett|pullman|bus\b|" + _VOLA,
       dillo="Se l'evento è annullato i soldi vanno restituiti, e un voucher lo puoi rifiutare. Se è spostato a un'altra data controlla subito entro quando chiedere il rimborso. Scrivi a chi ti ha venduto il biglietto, e allegalo."),
    _l("Concerto, corso o evento annullato: i soldi", r"bigliett\w* .{0,40}(?:concert|spettacol|teatro|partita|festival|cinema|mostra)|(?:concert|spettacol|teatro|partita|festival|cinema|mostra).{0,60}bigliett", _DISDIRE + r"|rimbors|non (?:posso|possiamo|riesco|riusciamo) (?:piu )?(?:andar|venir|esser)",
       mai=r"tren[oi]\b|" + _VOLA,
       dillo="Per un biglietto con una data precisa i 14 giorni di ripensamento non ci sono: se non vai per motivi tuoi di regola il rimborso non spetta, quindi puoi solo chiederlo come un favore."),
    _l("Guidare all'estero l'auto di un'altra persona: la delega", r"deleg", r"guidar|estero|croazia|albania|frontiera|confine", r"auto\b|macchina|veicolo|camper|moto\b",
       a="*", dillo="In molti Paesi la firma del proprietario va autenticata da un notaio, e serve anche il libretto originale. In Croazia basta una delega semplice, con la copia del documento del proprietario."),
    # --- uffici, scuola, salute, famiglia
    _l("Cartella clinica: come averne una copia", r"cartella clinica", r"mort[oa]\b|defunt|decedut|scompars|venut[oa] a mancare", mai=r"deleg|error|sbagliat|denunc|veterinar|cane\b|gatt[oa]\b", a="*",
       dillo="Per una persona che non c'è più possono chiederla gli eredi e i familiari stretti. Per legge i documenti devono arrivare entro 7 giorni, e le parti che mancano entro 30."),
    _l("Cartella clinica: come averne una copia", r"cartella clinica (?:[\w']+ ){0,2}?(?:mi[oa]|mi[oa] \w+) (?:madre|mamma|padre|papa|nonn[oa]|zi[oa]|moglie|marito|sorella|fratello|suocer[oa]|compagn[oa])\b", mai=r"deleg|error|sbagliat|denunc|risarc", a="*",
       dillo="La chiede la persona interessata, oppure un altro con la sua delega. Per legge i documenti devono arrivare entro 7 giorni, e le parti che mancano entro 30."),
    _l("Cartella clinica: come averne una copia", r"cartella clinica", mai=r"deleg|error|sbagliat|denunc|risarc|veterinar|cane\b|gatt[oa]\b", a="*",
       dillo="Per legge i documenti devono arrivare entro 7 giorni, e le parti che mancano entro 30. Se la chiedi come accesso ai tuoi dati personali, la prima copia è gratis."),
    _l("Voltura, subentro o allaccio: intestare luce e gas", r"voltur|subentr", _LUCE_E_GAS, mai=r"tari\b|rifiuti",
       dillo="Si chiede al fornitore: servono documento, codice fiscale, codice POD per la luce o PDR per il gas, un documento sulla casa e la lettura del contatore."),
    _l("Delega per ritirare la pensione di un altro", r"deleg", r"pension",
       a="*", dillo="Per ritirare la pensione in contanti un foglio firmato non basta: serve la delega INPS (modulo AP14), con la firma autenticata."),
    _l("Delega INPS per un genitore anziano", r"deleg", r"inps\b",
       a="*", dillo="Per l'INPS non basta una lettera: la delega si fa online su MyINPS, o allo sportello con il modulo AA08 e la copia del documento."),
    _l("", r"deleg", r"vot(?:o|are|azion)|elezion|scuola|asilo|nido\b|bambin|uscita"),
    _l("Delega per ritirare un documento o andare allo sportello", r"deleg", mai=r"banca|conto\b|post[ea]pay|avvocat|avv\b|notai|procura|legge delega",
       a="*", dillo="Allega la copia del documento di chi delega: senza, la rifiutano quasi sempre. Chi va allo sportello porta il suo documento originale."),
    _l("Autocertificazione: quando basta e quando no", r"autocertificaz|autodichiaraz|dichiarazione sostitutiva",
       a="*", dillo="Basta la firma, senza bollo e senza autentica. Non vale al posto di un certificato medico."),
    _l("Cambiare o scegliere il medico di base", r"(?:cambi\w*|revoc\w+|sceg?li\w+|scelta|lasci\w+) (?:[\w']+ ){0,2}?(?:medico|pediatra)\b", mai=r"ricett|visita|esam",
       dillo="Per cambiare medico la lettera non serve: si fa online sul portale sanitario della regione con SPID o CIE, oppure allo sportello dell'ASL."),
    _l("Cambiare scuola durante l'anno: il nulla osta", r"nulla ?osta", mai=r"matrimon|spos|stranier|questura|lavoro|paesagg|sismic|cremazion|sepoltur",
       dillo="Prima fatti dire di sì per iscritto dalla scuola nuova, poi chiedi il nulla osta a quella di adesso: la domanda la firmano i genitori."),
    _l("Sospensione a scuola e come fare ricorso", r"sospension|sospes|nota disciplinar|provvediment\w* disciplinar|sanzion", r"scuola|preside|figli|consiglio di classe|student|alunn", mai=r"patente|mensa|serviz|scuolabus|rett[ae]\b|lezion|attivit|pagament|mutuo", a="scuola",
       dillo="Va mandato entro 15 giorni all'organo di garanzia della scuola, che deve rispondere entro 10."),
    _l("Bocciato a scuola: vedere i verbali e fare ricorso", r"bocciat|bocciatur|non ammess", r"ricors|contest|verbal|access|compit|scuola|preside",
       dillo="Una lettera alla scuola serve per avere i verbali e i compiti, ma non ferma i tempi: il ricorso al TAR, con un avvocato, va fatto entro 60 giorni dagli esiti."),
    _l("Verbale di invalidità sbagliato: ricorso o aggravamento", r"invalidit|(?:legge|la|della) 104\b", r"ricors|contest|" + _SI_OPPONE,
       dillo="Una lettera non basta: il ricorso si fa in tribunale, con un avvocato, entro 6 mesi da quando hai ricevuto il verbale."),
    _l("Testamento scritto a mano", r"testament", mai=r"contest|impugn|biologic|pubblicaz|ered[ei]\b",
       a="*", dillo="Vale solo se è scritto tutto a mano da chi lo fa, con la data e la firma in fondo: questo testo va copiato a penna, stampato non vale niente."),
    _l("Denunciare una truffa: querela entro 3 mesi", r"querel|denunc|espost", r"truff|raggir|imbrogli",
       a="*", dillo="Va fatta entro 3 mesi da quando ti sei accorto della truffa, ed è gratis: si presenta a polizia o carabinieri, con le chat, le ricevute e l'IBAN o la carta su cui hai pagato."),
    _l("Denuncia e querela: differenza, tempi, come si ritira", r"querel", mai=r"ritir|rimett|remission",
       a="*", dillo="Di solito va fatta entro 3 mesi da quando sai del fatto, ed è gratis: si presenta a polizia o carabinieri, senza avvocato, con le prove."),
    _l("Conto più alto del preventivo, o senza preventivo + Meccanico: conto troppo alto, riparazione sbagliata, auto trattenuta", r"meccanic|officin|carrozz|gommist", _PIU_DEL_PREVENTIVO,
       dillo="Un preventivo accettato è un contratto: un aumento che non hai mai approvato puoi rifiutarlo. Se ti serve subito l'auto, paga scrivendo che contesti la somma e fatti dare la fattura con pezzi e ore."),
    _l("Conto più alto del preventivo, o senza preventivo", _PIU_DEL_PREVENTIVO,
       dillo="Un preventivo accettato è un contratto: un aumento che non hai mai approvato puoi rifiutarlo. Contestalo per iscritto e chiedi una fattura con ore, pezzi e chiamata."),
    _l("Meccanico: conto troppo alto, riparazione sbagliata, auto trattenuta", r"meccanic|officin|carrozzier|gommist", _RIVUOLE + r"|sbagliat|non (?:mi )?ridann|trattien|(?:" + _ROTTO + r").*(?:" + _LAVORO_FATTO + r")|(?:" + _LAVORO_FATTO + r").*(?:" + _ROTTO + r")", mai=r"fattura (?:corrett|giust)|targa sbagliat|codice fiscale|partita iva|appuntament",
       dillo="Se la riparazione è sbagliata scrivilo entro 8 giorni da quando te ne accorgi, con le foto."),
    _l("Reclamo alle Poste per pacchi e lettere", r"poste\b|raccomandata (?:pers|smarrit|mai)", _RIVUOLE + r"|pers[oaie]\b|perdut|smarrit|in ritardo|mai (?:stat\w )?(?:arrivat|consegnat)|non (?:[\w']+ ){0,3}?(?:arrivat|consegnat)",
       mai=r"librett|conto\b|bancoposta|poste ?pay|carta\b|buon[oi] (?:fruttifer|postal)|pension|spid\b|polizza|assicuraz|bonific|bollettin", a="poste",
       dillo="Si può fare anche online, sul sito delle Poste, con il codice della spedizione e la ricevuta: di norma rispondono entro 45 giorni lavorativi."),
    _l("Lettera di diffida: come si scrive e che effetto ha + Ditta che prende l'acconto e non finisce i lavori", r"diffid|messa in mora|non (?:ha |hanno |mi ha |mi hanno )?(?:ancora )?(?:finit|finisc|complet|torna|iniziat|cominciat)|dovev\w* (?:essere )?(?:finir|finit|terminar|consegn)\w*|in ritardo|ferm[oi] da|sparit|non (?:si )?(?:presenta|risponde)|soldi|acconto",
       r"ditta|impresa|lavori\b|idraulic|elettricist|murator|artigian|falegnam|ristruttur|cantier", mai=r"tasse|condomin", a="lavori",
       dillo="Mandala per PEC o raccomandata e dai almeno 15 giorni per finire: così, passato il termine, puoi chiedere indietro i soldi non coperti dai lavori."),
    _l("Lavori in casa fatti male", r"ditta|impresa|lavori\b|idraulic|elettricist|murator|imbianchin|artigian|falegnam|piastrell|parquet|fabbro|infissi|serrament|finestr",
       r"fatt[oaie] male|montat\w (?:male|stort)|mal ?fatt|perde\b|di nuovo|stort[oaie]\b|sbagliat|rovinat|difett|crep[ae]\b|si (?:stacca|scrosta|solleva)|spiffer|gocciol|" + _ROTTO, _LAVORO_FATTO + "|" + _RIVUOLE, mai=r"preventiv|fattura|codice fiscale|appuntament", a="lavori",
       dillo="Mandala subito, con le foto: i difetti vanno segnalati per iscritto entro 60 giorni dalla scoperta a una ditta, entro 8 a un artigiano che lavora da solo. Puoi chiedere che rimedi a sue spese, o uno sconto."),
    _l("Segnalare al Comune buche, lampioni spenti e marciapiedi rotti", r"lampion|buc(?:a|he)\b|marciapied|tombin|segnaletic|asfalt|voragin", r"comune|sindac|vigili|segnal|strada|via\b", mai=r"risarc|danni\b|cadut|gomma|cerchion|giornale", a="comune",
       dillo="Di solito non serve una lettera: si segnala dal sito o dall'app del Comune, con la foto, la via, il civico e la data."),
    _l("Caparra o acconto: cosa si perde se si rinuncia", r"caparra|acconto", _RIVUOLE + r"|rivogl|indietro|rinunc|annull|disdi|recess|ripens", mai=r"affitt|inquilin",
       a="+persona +cliente", dillo="Conta la parola scritta sulla ricevuta. La caparra la perde chi si tira indietro, e se rinunciano loro devono ridarti il doppio. L'acconto va restituito se l'affare salta, ma chi rinuncia senza motivo può dover pagare i danni."),
    _l("Lettera di diffida: come si scrive e che effetto ha", r"diffid|messa in mora",
       a="*", dillo="Mandala con raccomandata con ricevuta di ritorno, o da PEC a PEC, con le copie dei documenti e un termine per rispondere: di solito 15 giorni."),
)


def quale(chiesto) -> Lettera | None:
    """La lettera delle piu' chieste, se e' una di quelle. Di un messaggio lungo contano l'inizio e la fine: in mezzo c'e' il racconto."""
    piana = _piana(chiesto) if isinstance(chiesto, str) else ""
    if len(piana) > 420:
        piana = piana[:300] + " … " + piana[-120:]
    a_chi = m.lastgroup if (m := _A_CHI_VA.search(piana)) else ""
    return next((x for x in LETTERE if all(q.search(piana) for q in x.quando) and not (x.mai and x.mai.search(piana)) and _va_bene_per(x, a_chi)), None) if piana else None


_RE_LA_MANDO = re.compile(r"(?i)\b(?:mand\w+|sped\w+|invi\w+|consegn\w+|scriv\w+)\b[^.,;:?!]{0,40}$")


def _il(g: date) -> str:
    return f"l'{g.day} {tempo.MESI[g.month - 1]} {g.year}" if g.day in (8, 11) else f"il {'1°' if g.day == 1 else g.day} {tempo.MESI[g.month - 1]} {g.year}"


def col_giorno(lettera: Lettera, chiesto: str, oggi: date) -> str:
    """La frase da dire prima del testo, col giorno gia' contato: 6 mesi di preavviso e «a fine giugno» fanno «deve arrivare entro il 30 dicembre». Il 24 dicembre
    Jack scriveva la disdetta e diceva solo «6 mesi»: restavano sei giorni, e chi leggeva non lo sapeva."""
    if "hai 14 giorni dalla consegna" in lettera.dillo and (passati := _RE_GIORNI_FA.search(_piana(chiesto))):
        if (n := _giorni(passati[1], passati[2])) > 14:   # la regola da sola non bastava: scriveva il recesso lo stesso (30/12/2026)
            return (f"Per un acquisto online ci si può ripensare entro 14 giorni dalla consegna: qui ne sono passati {n}, quindi il rimborso non ti spetta più, "
                    "a meno che il sito dia più tempo nelle sue condizioni. Puoi chiederlo come una cortesia, e questo testo fa così.")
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
_RE_GIORNI_FA = re.compile(rf"\b{_N} fa\b")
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
