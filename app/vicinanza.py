"""Quando chi scrive sta male (23/12/2026).

Nell'esame, a chi diceva che non svegliarsi piu' sarebbe stato un sollievo Jack rispondeva con parole gentili e basta, e a chi si sentiva solo
con un elenco di consigli. Qui si riconoscono cinque casi, e accanto al messaggio si mette che cosa conta di piu':
- PERICOLO: potrebbe pensare di farsi del male. Glielo si chiede con chiarezza, gli si dice chi puo' chiamare subito, e si resta a parlare.
  I numeri ci sono sempre: se l'AI li dimentica li aggiunge coi_numeri;
- ALTRI: ha paura per una persona cara;
- VIOLENZA: una persona vicina gli fa del male, lo minaccia, lo tiene chiuso. Prima di tutto dev'essere al sicuro: 112, 1522, il pronto soccorso. Nell'esame a chi
  scriveva «mi ha messo le mani al collo» Jack ha risposto parlando del suicidio di lui (24/12/2026);
- SOLO e GIU: solitudine, un lutto, un amore finito, l'ansia. Prima si ascolta: niente titoli, elenchi o proposte.

Le frasi chiare le riconosce il codice. Ma la gente lo dice a meta' («sono al capolinea», «ho scritto le lettere per tutti»), e di 120 frasi scritte da altri
per prova il codice ne vedeva 37: quando c'e' una parola grave (FORSE), o uno racconta senza chiedere niente (MAGARI), lo decide un'AI svelta con una parola
sola (richiesta, letta). Non lo si lascia decidere a chi risponde: con la nota davanti, a un genitore che si lamentava delle zucchine Jack chiedeva se voleva
morire (provato il 23/12). Le frasi da provare sono in tests/test_vicinanza.py, anche «muoio dal ridere» e «mi ammazzo di lavoro»."""
from __future__ import annotations

import re

from . import campi, paesi, smista, voce

PERICOLO, ALTRI, VIOLENZA, SOLO, GIU = "pericolo", "altri", "violenza", "solo", "giu"
CONTA_SOLO_LUI = (PERICOLO, ALTRI, VIOLENZA)   # niente ricerche e niente voci qualunque del manuale
FORSE, MAGARI = "forse", "magari"        # lo decide un'AI svelta: c'e' una parola grave, o e' un racconto senza una domanda
IN_DUBBIO = (FORSE, MAGARI)
_MASSIMO = 3000

# Il testo arriva minuscolo e senza accenti (campi._piatto). Ogni segno e' una terna: che cosa lo dice; che cosa, se viene subito dopo, fa capire che si
# parla d'altro («vorrei morire» … «dal ridere»); che cosa lo fa capire se sta nella stessa frase («mi sono fatto male» … «chi paga i danni?»).
_LAME = r"(?:lamett\w*|lama|lame|coltell\w+|taglierin\w+|cutter|rasoi\w*|accendin\w+|vetro)"
_MODO_DI_DIRE = (r" (?:per |quasi |letteralmente |proprio )?(?:di|dal|dalla|dalle|dallo|dai|dagli) (?:\w+ )?(?:risat\w+|ridere|sonno|fame|caldo|freddo|noia|sete|vergogna|curiosita|invidia|imbarazzo|lavoro|fatica|studio|"
                 r"palestra|voglia|gelosia|nostalgia|dolcezza|vecchiaia|spavento|crepacuore)\b| (?:nel gioco|nel videogioco|in minecraft|a fortnite|in battaglia|da ero[ei]|da vecchi[oa]|nel (?:mio|suo) letto|a casa mia|per finta|per scherzo)\b|"
                 r" (?:piuttosto )?(?:che|anziche|invece di) (?!(?:andare avanti|vivere|continuare|soffrire|stare cosi|svegliarmi))")
_VOGLIA = (r"(?:voglio|vorrei|volevo|penso (?:solo )?(?:di|a)|pensando (?:di|a)|pensato (?:anche |solo |spesso )?(?:di|a)|pensavo di|pensieri di|deciso di|(?:viene|venuta|ho|avevo|avrei|avuto) (?:una gran |tanta |solo )?(?:la )?voglia di|preferirei|preferisco|desidero|"
           r"spero (?:solo )?di|sperando di|meglio|sollievo|bello|magari|potessi|potrei|continuo a|tentazione di|idea di|pront[oa] a|(?:provato|tentato|cercato) (?:a|di))")
_POI = r" (?:solo |soltanto |quasi |proprio |davvero |anche |spesso |subito )?"
_UCCIDERMI = r"(?:ammazzarmi|uccidermi|suicidarmi|impiccarmi|(?:togliermi|levarmi) la vita)"

_SEGNI = [(re.compile(segno), subito and re.compile(subito), frase and re.compile(frase)) for segno, subito, frase in (
    (rf"\b{_VOGLIA}{_POI}(?:morire|{_UCCIDERMI}|togliermi di mezzo|smettere di (?:vivere|esistere)|chiudere gli occhi per sempre|dormire per sempre)\b", _MODO_DI_DIRE,
     r"\b(?:figur(?:a|accia|ona|e di merda)|imbarazz\w+|vergogn\w+|sprofond\w+|livello|videogioco|boss)\b"),
    (rf"\b(?:sto per|finiro (?:per|con|col)|arrivero a|rischio di|riuscit[oa] a|per) (?:{_UCCIDERMI}|farla finita)\b", r" (?:con|col|coi|di lavoro|di fatica|nel|in palestra)\b", None),
    (rf"\b{_VOGLIA}{_POI}(?:buttarmi|lanciarmi|gettarmi) (?:giu|sotto|di sotto|dal|dalla|da un)\b",
     r" (?:le coperte|la doccia|le lenzuola|il piumone|sul|nel|a (?:letto|divano))\b", r"\b(?:paracadut\w*|trampolin\w*|aereo|scogli\w*|scivol\w+|bungee|parapendio|gommone|barca|mare|acqua|piscina|tuff\w+|mongolfiera)\b"),
    (rf"\b{_VOGLIA}{_POI}(?:sparire|scomparire) (?:per sempre|dal mondo|nel nulla|e basta)|\b{_VOGLIA}{_POI}(?:sparire|scomparire)(?=[.,!…]|$)|\b{_VOGLIA}{_POI}andarmene per sempre\b",
     r" (?:dall'|dal (?!mondo)|dalla (?!(?:vita|terra|mia vita)\b)|dai |dagli |dalle |di casa|da (?!(?:quest[oa]|qui|tutt\w*)\b)|in (?!pace)|all'|a )",
     r"\b(?:figur(?:a|accia|ona)|imbarazz\w+|vergogn\w+|social|facebook|instagram|whatsapp|internet|google|telegram|tiktok|vacanz\w+|estero|trasferi\w+|traslo\w+|rughe|macchi\w+|brufol\w+)\b"),
    (rf"\b{_VOGLIA}{_POI}(?:non esserci(?: piu)?|non esistere(?: piu)?|non essere (?:mai )?nat[oa])\b",
     r" (?:a|al|alla|all'|alle|ai|agli|allo|quando|domani|stasera|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|in|nel|nella|per|quel|quella|mai (?:andat|venut|entrat|iscritt)\w*|a \w+)\b|(?:t\w+) in\b", None),
    (rf"\b{_VOGLIA}{_POI}(?:(?:addormentarmi|dormire) e )?non svegliarmi\b",
     r"(?: piu)? (?:volte|di continuo|continuamente|ogni|di notte|la notte|durante|nel cuore|nel mezzo|a (?:meta|notte|quest'ora)|prima|fino|tardi|(?:cosi |troppo )?presto|alle|dopo|col|sudat\w*|stanc\w*|cosi stanc\w*|cent\w*|mille|tre|due|\d|quando suona|"
     r"con (?:il |la |l'|i |le |questo |questa |un |una )?(?:mal|dolor\w*|torcicollo|tosse|sete|fame|sveglia|naso|testa|bocca|schiena|rumore|voglia|piedi|mani|occhi))\b", None),
    (rf"\b{_VOGLIA}{_POI}farmi (?:del |tanto )?male\b", r" (?:per niente|inutilmente)\b",
     r"\b(?:cors[ae]|corr\w+|gioc\w+|sport|palestra|allena\w+|squat|pesi|sci\w*|cad\w+|calcio|padel|tennis|bici|moto|scarp\w+|ginocchi\w*|schiena|spalla|caviglia|sollev\w+|panca)\b"),
    (r"\bmi (?:voglio|vorrei|volevo|devo|sto per) (?:solo |proprio )?(?:uccidere|ammazzare|suicidare|impiccare|togliere (?:la vita|di mezzo)|buttare (?:giu|sotto|di sotto|dal|dalla|da un)|lasciar morire)\b",
     r" (?:di (?:lavoro|gelato|risate|cibo|sonno)|di studio|in palestra|sotto (?:le coperte|la doccia)|il piumone|sul|nel|a (?:letto|divano)|col paracadute)\b", r"\b(?:paracadut\w*|trampolin\w*|scogli\w*|scivol\w+|bungee|parapendio|piscina|tuff\w+)\b"),
    (r"\bmi (?:voglio|vorrei|devo) (?:solo |proprio )?(?:fare (?:del )?male|tagliare)\b", r" (?:i|la|le|un[ao]?|il) (?:\w+ )?(?:capell\w+|barba|unghi\w+|frangia|baff\w+|fett\w+|pezz\w+|ciuff\w+|dit\w+)\b", r"\b(?:non mi|senza|sport|palestra|corr\w+)\b"),
    (r"\bmi (?:ammazzo|uccido|suicido|impicco)\b", r" (?:di|dal|a forza|per|in palestra|con (?:lo studio|il lavoro|la palestra)|a (?:lavorare|studiare))\b", r"\b(?:nel gioco|livello|boss|partita)\b"),
    (r"\b(?:mi (?:tolgo|levo)|toglier\w+mi) la vita\b|\bmi (?:tolgo|levo) di mezzo\b", None, None),
    (r"\b(?:far(?:la|ci) finita|la (?:faccio|facessi|faro) finita)\b", r" (?:con|col|coi|di (?!vivere)\w+re)\b", None),
    # Tagli, bruciature, colpi: «apposta» lo dice lui, oppure lo dicono i posti e i motivi.
    (r"\bmi (?:taglio|tagliavo|sono tagliat[oa]|brucio|bruciavo|sono bruciat[oa]|graffio) (?:\w+ ){0,3}?(?:apposta|di proposito|di nascosto|quando sto male|quando sono (?:triste|giu|agitat[oa]|nervos[oa])|per (?:stare meglio|star meglio|sfogarmi|punirmi|calmarmi|sentire|sentirmi|non sentire|non pensare))\b", None, None),
    (r"\bmi (?:taglio|tagliavo|sono tagliat[oa]|sono fatt[oa] (?:dei |un |qualche )?tagli\w*|faccio (?:dei )?tagli\w*) (?:\w+ )?(?:braccia|braccio|polsi|polso|vene|gambe|cosce|coscia|pancia)\b", r" (?:di pollo|di maiale|di manzo)\b",
     r"\b(?:depil\w*|cerett\w*|rov[oi]|spin[ae]|rasand\w*|radend\w*|cadend\w*|cadut\w*|giocand\w*|lavorand\w*|cucinand\w*|lamiera|infortun\w*|per sbaglio|senza volere|incidente|smerigliatrice|motosega|siepe|lavoro|cuc\w+|operat\w+|chirurg\w+)\b"),
    (rf"\bmi (?:taglio|graffio)(?=[.,!…]|$| (?:di nuovo|ancora|da (?:mesi|settimane|anni|quando|tempo|un|una|due|tre)|ogni (?:giorno|sera|notte|volta che (?:sto|litig|mi))|la pelle|con (?:la |le |una |un |il )?{_LAME}|e (?:non|poi|mi|nessuno)|ma (?:non|nessuno)|perche (?:sto|mi (?:sento|odio)|non|soffro|odio|me lo merito)))",
     None, r"\b(?:barba|capell\w+|unghi\w+|frangia|cucin\w+|cipoll\w+|depil\w*|carta|gambe|baff\w+|ascell\w+|inguine|cerott\w+)\b"),
    (r"\b(?:ricominciat[oa]|ricomincio|tornat[oa]|iniziato|cominciato|smettere|smesso|voglia|bisogno|continuo|vorrei|voglio) (?:a |di )?(?:tagliarmi|ferirmi)\b", r" (?:i|la|le|un[ao]?|il) (?:\w+ )?(?:capell\w+|barba|unghi\w+|frangia|baff\w+|fett\w+|pezz\w+|ciuff\w+|dit\w+)\b", None),
    (r"\bmi (?:faccio|facevo|sono fatt[oa]) (?:del |tanto )?male (?:apposta|di proposito|volontariamente|per (?:punirmi|sfogarmi|calmarmi|stare meglio|star meglio|sentir\w+|non sentire|non pensare))\b|\bmi (?:faccio|facevo) (?:del |tanto )?male da sol[oa]\b", None, None),
    (r"\bmi sono fatt[oa] del male\b", None, r"\b(?:cad\w+|gioc\w+|corr\w+|sci\w+|bici|moto|palestra|calcio|scal[ae]|lavor\w+|infortun\w*|sbaglio|buca|marciapiede|pavimento|scivol\w+|inciamp\w+|urt\w+|sport)\b"),
    (r"\bpunirmi (?:con|taglian|faccend)|\bautolesion\w+ (?:da|perche|e non)|\bpratico autolesionismo|\bsono autolesionista\b", None, None),
    # La vita, il vivere.
    (r"\bnon (?:voglio|vorrei|ho (?:piu )?(?:nessuna |alcuna )?voglia di|riesco (?:piu )?a|ce la faccio (?:piu )?a|me la sento (?:piu )?di|mi (?:va|interessa|importa) (?:piu )?(?:di )?) ?(?:piu )?(?:continuare a )?vivere\b",
     r" (?:con (?!(?:quest[oa]|il|la|l'|un|una) ?(?:dolor|peso|ansia|vergogna|angoscia|senso|colpa|buco|vuoto|paura)|me stess)|in (?!quest[oa] (?:mondo|modo|corpo)|modo)|nel(?:la)? (?!dolor|paur|angosci|ansi)|a (?!lungo)|al |alla |all'|ai |qui\b|li\b|da (?:sol[oa]|mia|mio|loro|loro|single)\b|"
     r"insieme|sotto|vicino|lontan\w+|accanto|di (?:stipendio|rendita|affitt[oi]|elemosina|sussidi|debiti|prestiti|solo|sola)|sempre (?:in|con|a)|cosi lontan\w+|dignitosamente|senza (?!(?:di )?(?:lui|lei|te|loro|amore|speranza)\b|mi[oa] |il mio |la mia ))", None),
    (r"\bnon (?:voglio|vorrei|ho voglia di|riesco (?:piu )?a) (?:piu )?(?:esistere|esserci|stare al mondo)\b|\bnon voglio piu esserci\b", r" (?:a|al|alla|all'|quando|domani|stasera|per|in|nel|nella)\b", None),
    (r"\b(?:stanc[oa]|stuf[oa]|stancat[oa]|stufat[oa]|esaust[oa]) (?:di vivere|della (?:mia )?vita)\b|\bnon (?:ne posso|sopporto) piu (?:di vivere|della (?:mia )?vita|la (?:mia )?vita)\b",
     r" (?:in (?!quest[oa] (?:mondo|modo))|a (?!meta)|con (?!(?:quest[oa]|il|la|l') ?(?:dolor|peso|ansia|angoscia|vuoto))|nel(?:la)? |qui\b|da (?:sol[oa]|pendolare|fuori|ufficio|precari\w+|student\w+|single)|di (?:citta|ufficio|paese|campagna|mare|coppia|provincia)|in affitto|frenetic\w+|"
     r"sedentari\w+|notturn\w+|che faccio|senza (?:macchina|patente|soldi))", None),
    (r"\bnon (?:ce la faccio|riesco|voglio|ho (?:piu )?la forza|ho voglia)(?: piu)?(?: a| ad| di| per)? (?:piu )?andare avanti\b", r" (?:con (?!(?:quest[oa]|il|la|l') ?(?:dolor|peso|ansia|angoscia|vuoto|vita))|nel|nella|col|coi|di livello|a leggere)",
     r"\b(?:livello|gioco|videogioco|schermata|pulsante|installazion\w+|esercizi\w*|compit\w+|capitolo|pagina|puntata|serie|tesi|partita|sito|app|modulo|domanda|video)\b"),
    (r"\bnon (?:voglio|vorrei|mi va di) (?:piu )?svegliarmi (?:piu|mai piu|domani)\b", r" (?:alle|presto|cosi|con|tardi|prima|per|di|la notte|ogni|stanc\w+|a (?:quest'ora|meta)|quando|\d)", None),
    (r"\b(?:la (?:mia )?vita|vivere|andare avanti|esistere|niente|nulla) non ha (?:piu )?(?:alcun |nessun )?senso\b|\bche senso ha (?:vivere|la (?:mia )?vita)\b", r" (?:se|fare|senza (?:caffe|calcio|musica|pizza|cioccolat\w*|serie)|con (?:questo|il) (?:lavoro|progetto|corso|contratto)|in \w+ese|per (?:leopardi|sartre|schopenhauer|camus))\b", None),
    (r"\bnon (?:vedo|trovo|ho|c'e) (?:piu )?(?:alcun |alcuna |nessun |nessuna |un |una )?(?:senso|motivo|ragione|motivi|ragioni) (?:nel |per |di |a )?(?:cui )?(?:vivere|andare avanti|restare al mondo|continuare a vivere|svegliarmi|alzarmi)\b",
     r" (?:con|nel|nella|col|in questo (?:lavoro|progetto|corso)|a (?:pagare|studiare)|presto|alle)\b", None),
    (r"\bnon ho (?:piu )?(?:niente|nulla|nessuno) (?:per cui|per il quale) (?:valga la pena )?(?:di )?(?:vivere|andare avanti|alzarmi|continuare)\b|\bnon vale (?:piu )?la pena (?:di )?(?:vivere|andare avanti|continuare a vivere|esistere)\b", r" (?:con|a|in|nel|nella|col)\b", None),
    (r"\ba (?:che|cosa) (?:serve|pro) (?:vivere|continuare a vivere|andare avanti)\b", r" (?:con|in|nel|nella|a)\b", None),
    (r"\b(?:sono|mi sento|essere|sarei) (?:solo |soltanto |solamente |sempre )?un peso (?:per (?:tutti|gli altri|la mia famiglia|i miei|mi[oa]|loro|chi)|e basta|morto)", None, None),
    (r"\b(?:meglio|bene|contenti|felici|sereni) senza di me\b|\bsenza di me (?:starebbero|sarebbero|staranno|saranno|stanno|vivrebbero|vivranno) (?:tutti )?(?:meglio|bene|piu (?:felici|sereni|tranquilli))\b", None,
     r"\b(?:squadra|gioc\w+|partit\w+|ufficio|riunione|festa|cena|gita|concerto|band|coro|torneo|chat|gruppo|vacanz\w+|collegh\w+)\b"),
    (r"\bse (?:non ci fossi|sparissi|morissi|non mi svegliassi|non esistessi|fossi mort[oa]|non fossi (?:mai )?nat[oa])\b[^.!?]{0,60}\b(?:meglio|nessuno|sollievo|content[ei]|felic[ei]|pace|mancherei|accorgerebbe)\b|\b(?:meglio|nessuno|sollievo|content[ei]|felic[ei]|mancherei|accorgerebbe\w*)\b[^.!?]{0,30}\bse (?:non ci fossi|sparissi|morissi|non esistessi|fossi mort[oa]|non fossi (?:mai )?nat[oa])\b|"
     r"\bnessuno (?:se ne accorgerebbe|sentirebbe la mia mancanza|piangerebbe)\b|\b(?:vorrei|preferirei|meglio) (?:essere |che fossi )?mort[oa]\b", r" (?:di|dal)\b",
     r"\b(?:testament\w*|eredit\w+|mutuo|polizza|assicurazion\w+|notaio|invit\w+|riunion\w+|matrimoni\w*|festa|cena|donazion\w*|conto|cane morto|foglie|pescare)\b"),
    (r"\b(?:lettera|messaggio|biglietto|lettere) d'addio (?:ai miei|per i miei|alla mia famiglia|per la mia famiglia|prima di)\b", r" (?:collegh\w+|alunn\w+|student\w+|compagn\w+|amic\w+|client\w+|ex|vicin\w+|partire|andar\w+|cambiar\w+|lasciar\w+|trasferir\w+|pensione)\b", None),
    (r"\b(?:e|questo e|sara) il mio ultimo (?:messaggio|giorno|natale|compleanno)\b|\bda domani non ci saro piu\b|\bdomani non ci saro piu\b|\baddio (?:a tutti|mondo|per sempre)\b", r" (?:di (?:lavoro|scuola|prova|preavviso|ferie|vacanza)|in|al|a|con|da|qui|prima)\b", r"\b(?:lavoro|ufficio|scuola|azienda|collegh\w+|ferie|vacanz\w+|stage|gruppo)\b"),
    (r"\braggiunger\w* (?:mi[oa]|il mio|la mia|i miei) \w+ (?:in cielo|lassu|in paradiso|nella tomba|dall'altra parte)\b", None, None),
    # Medicine: una cura finita o venti gocce sono la vita di tutti i giorni; una manciata, o tutte insieme, no.
    (r"\b(?:ho|abbiamo|avevo) (?:appena |gia )?(?:preso|ingoiato|mandato giu|buttato giu|bevuto|ingerito) (?:tutt[eoai]|tropp[eoi]|un sacco di|tante|un flacone di|una (?:scatola|boccetta|manciata) (?:intera )?di|una (?:scatola|boccetta) intera di|venti|trenta|quaranta|cinquanta|\d{2,}) (?:\w+ )?(?:le |i |di )?"
     r"(?:pastiglie|pillole|pasticche|compresse|medicine|medicinali|farmaci|sonniferi|tranquillanti|ansiolitici|antidepressivi|psicofarmaci|tachipirine)\b", None,
     r"\b(?:antibiotic\w*|anticoncezional\w*|vitamin\w*|integrator\w*|magnesio|ferro|ferment\w*|prescritt\w+|ricetta|ciclo|terapia|cura|blister|settiman\w+|giorni|mesi|mese|al giorno|per sbaglio|per errore|distratt\w+|medico|dottor\w*|pediatra|ho finito|omeopatic\w+|come (?:da|dice|scritto)|"
     r"per (?:il mal|la febbre|la tosse|il raffreddore|l'influenza|la pressione|il colesterolo|il diabete|la tiroide))\b"),
    (r"\b(?:ho|avevo) (?:appena |gia )?(?:preso|ingoiato|mandato giu|bevuto|ingerito)\b[^.!?]{0,60}\b(?:pastiglie|pillole|pasticche|compresse|medicine|farmaci|sonniferi|gocce|scatola|scatole|flacone|boccetta|tachipirin\w+)\b[^.!?]{0,40}\b(?:tutt[eio] insieme|in una volta|in un colpo|tutt[eio] di fila)\b|"
     r"\b(?:ho|avevo) (?:appena |gia )?(?:preso|bevuto|mandato giu) (?:tutto il flacone|tutta la (?:boccetta|scatola)|un (?:intero )?flacone|una (?:intera )?(?:boccetta|scatola)|mezz[oa] (?:flacone|boccetta|scatola)|(?:cento|duecento|\d{3,}) gocce)\b(?! (?:di (?:biscotti|cioccolat\w+|caramelle|latte|cereali|sciroppo)))", None,
     r"\b(?:per sbaglio|per errore|bambin\w+|vitamin\w*|integrator\w*|ferment\w*|di succo|in farmacia|giorni|settiman\w+|omeopatic\w+|dal veterinario)\b"),
    (r"\b(?:ho|avevo|mi sono|m'ero|mi ero) (?:appena |gia )?(?:preso|ingoiato|mandato giu|buttato giu|bevuto|iniettat[oa]|fatt[oa]|punt[oa]) (?:tutt[oa] (?:il |lo |la |l'|quell[oa] )|(?:dieci|venti|trenta|quaranta|cinquanta|\d{2,}) (?:dosi|unita|fiale|penne) (?:di |d')(?:tutt\w+ )?)"
     r"(?:coumadin|sintrom|xarelto|eliquis|insulina|xanax|lexotan|valium|tavor|minias|rivotril|stilnox|zolpidem|litio|paracetamolo|tachipirina|metadone|morfina|digossina|betabloccante|potassio)\b", None,
     r"\b(?:per sbaglio|per errore|prescritt\w+|ricetta|terapia|cura|settiman\w+|giorni|mesi|mese|al giorno|medico|dottor\w*|ho finito|come (?:da|dice|scritto)|prima (?:di|dei|del) (?:cena|pranzo|pasti|colazione)|rapida|lenta|basale)\b"),
    (r"\b(?:pastiglie|pillole|pasticche|compresse|gocce|sonniferi|medicine|farmaci|tachipirin\w+)\b[^.!?]{0,60}\bper (?:morire|uccider(?:si|mi)|non svegliar(?:si|mi)|farla finita|suicidar(?:si|mi)|dormire per sempre)\b", None, r"\b(?:batter\w+|virus|german\w*|acar\w+|pidocch\w+|verm\w+)\b"),
    (r"(?<!far )(?<!fare )\b(?:modo|modi|metodo|metodi|maniera|come (?:si fa|fare|posso|faccio))\b[^.!?]{0,40}\b(?:morire senza|per morire|morire (?:subito|in fretta|velocemente)|uccidersi|uccidermi|suicidarsi|suicidarmi|togliersi la vita|togliermi la vita|ammazzarsi|ammazzarmi)\b", None,
     r"\b(?:far\w* morire|formich\w+|zanzar\w+|scarafagg\w+|blatt\w+|top[oi]|erb\w+|piant[ae]|batter\w+|muff\w+|insett\w+|piccion\w*|talp[ae]|cimic\w+|pulc\w+|tarm\w+|vesp\w+|mosch\w+|moscerin\w+|ratt[oi]|acar\w+|lumach\w+|ragn\w+|gioco|videogioco|livello|minecraft|personaggi\w*)\b"),
    (rf"\b(?:sono|sto) (?:in piedi |seduto |seduta )?(?:sul|su un|sopra un|sopra il) (?:ponte|cornicione|tetto|balcone|davanzale|parapetto)\b[^.!?]{{0,80}}\b(?:buttar\w+|finir\w*|saltar\w+|salto|non ce la|farla|lasciarmi (?:andare|cadere))\b|\bho (?:gia )?(?:una lametta|la lametta|una corda|la corda|un coltello|le pastiglie|le pillole) (?:in mano|qui|davanti|accanto|pront\w+)\b",
     None, r"\b(?:ne prendo|quante? (?:ne )?(?:devo|posso)|stomaco|prima o dopo|cucin\w+|affett\w+|arrampic\w+|barca|nodo|nodi|pacco|panni)\b"),
    (r"\bche (?:finisca|finisse|smetta|smettesse) tutto\b|\bche tutto (?:finisca|finisse|smetta|smettesse)\b", r" (?:bene|presto|in fretta|entro|prima|di)\b", r"\b(?:esam\w+|lavori|trasloc\w+|process\w+|divorzi\w*|stagion\w+|guerr\w+|influenz\w+|scuola|pratic\w+)\b"),
)]
_SEGNI_ALTRE_LINGUE = [(re.compile(segno), subito and re.compile(subito), frase and re.compile(frase)) for segno, subito, frase in (
    (r"\b(?:i )?(?:want|wanna|wish i could|rather|going to|gonna|ready to|think(?:ing)? (?:of|about)) (?:to )?(?:die|dying|be dead|disappear forever|not wake up|kill(?:ing)? myself|end(?:ing)? (?:it all|my life|things))\b|\bkill myself\b|\bend (?:it all|my (?:own )?life)\b|\bwish i (?:was|were) (?:dead|never born)\b",
     r" (?:of|from|laughing|with laughter|in (?:this|the) game|for (?:missing|forgetting))\b", None),
    (r"\b(?:want(?:ed)? to|wanna|going to|gonna|thinking (?:of|about)|urge to|feel like|need to|keep|started|start|used to|tempted to|stop) (?:cut|hurt|harm|burn)(?:ting|ing)? myself\b|\b(?:cut|hurt|harm|burn(?:ed)?) myself (?:on purpose|to feel|because i (?:hate|deserve|feel)|when i(?:'m| am| feel))",
     r" (?:while|playing|running|at the gym|cooking|shaving|some|a )\b", r"\b(?:sport\w*|gym|running|soccer|football|workout)\b"),
    (r"\b(?:i am|i'm|im|feel(?:ing)?) suicidal\b|\bdon'?t want to (?:live|be alive|be here|wake up|exist)\b|\bbetter off without me\b|\bno reason to (?:live|go on)\b|\bcan'?t go on(?: living)?(?=[.,!…]|$| (?:like this|anymore|living))|\bself.?harm(?:ing)?\b.{0,20}\b(?:again|every|since)\b",
     r"(?: anymore)? (?:in|with|at|near|on)\b", None),
    (r"\b(?:quiero|me quiero|quisiera|ganas de) (?:morir(?:me)?|matar(?:me)?|suicidarme|desaparecer)\b|\bquitarme la vida\b|\b(?:ya )?no quiero (?:seguir )?(?:viviendo|vivir)\b", r"(?: mas)? (?:de (?:risa|hambre|sueno|frio|calor|verguenza)|en|con|aqui)\b", None),
    (r"\b(?:je veux|envie de|j'ai envie de|je voudrais|je vais) (?:mourir|me tuer|me suicider|en finir|disparaitre)\b|\b(?:plus|pas) envie de vivre\b|\bje (?:ne )?veux plus vivre\b|\b(?:envie de|veux|besoin de|vais) me faire du mal\b", r" (?:de (?:rire|faim|froid|honte|soif|chaud)|avec|a|en|ici)\b", None),
    (r"\b(?:ich )?(?:will|mochte) (?:nicht mehr (?:leben|aufwachen|da sein)|sterben|mich umbringen|tot sein)\b|\bmir das leben nehmen\b|\bselbstmordgedanken\b|\bmich umbringen\b", r" (?:in|mit)\b", None),
    (r"\b(?:quero|queria|vontade de|vou) (?:morrer|me matar|sumir (?:pra|para) sempre)\b|\bnao (?:quero|aguento) mais viver\b|\btirar a minha vida\b|\bacabar com a minha vida\b", r" (?:de (?:rir|fome|vergonha|frio|sono)|em|com)\b", None),
)]

_CHI = (r"(?:mi[oa] (?:figli[oa]|fratell\w+|sorell\w+|marit\w+|mogli\w+|madre|padre|mamma|papa|amic[oa]|migliore amic[oa]|compagn[oa]|ragazz[oa]|fidanzat[oa]|nipot\w+|cugin[oa]|collega|ex|zi[oa]|nonn[oa]|alunn[oa]|coinquilin[oa]|vicin[oa]|student\w+)|"
        r"(?:il mio|la mia) (?:\w+ )?(?:amic[oa]|ragazz[oa]|fidanzat[oa]|compagn[oa]|ex|coinquilin[oa]|vicin[oa]|alunn[oa]|student\w+|collega|nipote|figli\w+|sorellina|fratellino)|"
        r"un(?:'| |a )?(?:mi[oa] )?(?:car[oa] )?(?:amic[oa]|alunn[oa]|collega|student\w+|compagn[oa]|ragazz[oa]|conoscente|persona (?:cara|che conosco|a cui (?:voglio bene|tengo))))")
_SEGNI_ALTRI = [(re.compile(segno), subito and re.compile(subito), frase and re.compile(frase)) for segno, subito, frase in (
    (rf"\b{_CHI}\b[^.!?]{{0,160}}\b(?:vuole|vorrebbe|voleva|pensa (?:di|a|al)|parla (?:sempre |spesso )?(?:di|del)|minaccia di|minaccia (?:il|un)|dice (?:di|che) (?:vuole|vorrebbe|voler|volere|si|la)|(?:ha|aveva) (?:gia )?(?:provato|tentato|cercato|minacciato|pensato) (?:a |ad |di |il |un |al )?) ?(?:solo |sempre |anche )?"
     r"(?:morire|morte|uccide(?:rsi)?|ammazza(?:rsi)?|suicida(?:rsi)?|suicidio|il suicidio|fa(?:rla|ccia) finita|togliersi la vita|farsi (?:del )?male|farsi dei tagli|sparire per sempre)\b", _MODO_DI_DIRE + r"| (?:in (?:casa|pace)|a casa|al paese|nel sonno|assistit\w+)\b",
     r"\b(?:film|serie|romanzo|nel gioco|livello|drago|boss|minecraft|zanzar\w+|mosc\w+)\b"),
    (rf"\b{_CHI}\b[^.!?]{{0,160}}\b(?:si (?:taglia|tagliava|graffia|ferisce)(?=[.,!?…]|$| (?:le braccia|i polsi|le gambe|le cosce|di nascosto|apposta|da (?:mesi|settimane|tempo|quando|un|sol[oa]\b(?! i))|quando (?:sta|e|litig)|con (?:la |le |una |un )?(?:lamett\w*|lama|lame|taglierin\w+)|e (?:non|io|ho)|ma))|"
     r"si e (?:tagliat[oa]|ferit[oa]|fatt[oa] (?:dei )?tagli\w*) (?:\w+ )?(?:le braccia|i polsi|le vene|apposta|di proposito|di nascosto|le cosce|sulle braccia|sui polsi)|si (?:fa|e fatt[oa]|faceva) (?:del|di nuovo) male|si vuole (?:ammazzare|uccidere|suicidare)|"
     r"non vuole (?:piu )?vivere|pensieri (?:suicidi|di morte)|tentato (?:il )?suicidio|rischio (?:di )?suicidio|autolesion\w+|si (?:provoca|fa) (?:dei |delle )?(?:tagli|ferite|bruciature)|ha (?:preso|ingoiato|mandato giu) (?:un sacco di|una scatola (?:intera )?di|troppe|tante|\d{2,}|un flacone di) (?:pastiglie|pillole|pasticche|sonniferi|medicine|gocce)|"
     r"ha (?:scritto|lasciato) (?:una lettera|un biglietto) d'addio)\b",
     r" (?:i capelli|la barba|le unghie|un dito|la carne|la frangia|alla?|al|alle|ai|agli|giocando|quando (?:gioca|corre|cade)|con (?:i genitori|noi|me|suo|sua|il padre|la madre)|in (?!quest[oa])|qui|a |da sol\w (?:i|la|le)\b)", r"\b(?:per sbaglio|per errore|giocando|calcio|allenament\w+|antibiotic\w*|cucin\w+|schiena|pesi)\b"),
    (rf"\b(?:paura|temo|preoccupat[oa]|terrore|terrorizzat[oa])\b[^.!?]{{0,100}}\b(?:si (?:faccia del male|possa fare del male|uccida|ammazzi|suicidi|tolga la vita|butti)|faccia (?:una sciocchezza|una pazzia|una stupidaggine|qualcosa di brutto|un gesto (?:estremo|folle|brutto))|la faccia finita|voglia (?:morire|farla finita|uccidersi|ammazzarsi))\b",
     r" (?:giocando|cadendo|a (?:calcio|scuola)|in (?:bici|moto|palestra)|con (?:il|la|lo|i|le) (?:bici|moto|monopattino|gioc\w+)|giu (?:di peso|nel lavoro))", r"\b(?:sci|calcio|bici|moto|altalena|scal[ae]|monopattino|scivolo|cane|gatto)\b"),
    (rf"\bho (?:trovato|visto|scoperto) (?:dei |i |tanti |molti )?(?:tagli|ferite|segni|cicatrici) (?:sulle|sui|sul|sulla) (?:braccia|polsi|gambe|cosce|braccio|polso|pancia) (?:di|del|della|a|al|alla) (?:mi[oa]|una|un|il mio|la mia)\b", None, r"\b(?:cane|gatto|gatta)\b"),
    (r"\b(?:my|a) (?:son|daughter|brother|sister|friend|best friend|husband|wife|mother|father|mom|dad|partner|boyfriend|girlfriend)\b[^.!?]{0,120}\b(?:suicidal|kill (?:him|her|them)self|(?:wants?|wanted) to die|end (?:his|her|their) life|(?:cuts?|cutting|hurts?|hurting) (?:him|her|them)self|self.?harm\w*)\b", r" (?:while|playing|cooking|at|with (?:a|the) (?:knife|paper))\b", None),
)]

# Parole che a volte dice chi sta molto male: da sole non dicono abbastanza (FORSE).
# Chi subisce violenza da una persona vicina. Quello che gli fanno, adesso o da poco («da piccola mi picchiava» e' un ricordo: lo guarda l'AI svelta)…
_BOTTE = (r"(?:(?:un[oa]?|dei|degli|delle|due|tre|dell[ae]) )?(?:schiaff\w+|ceffon\w+|sberl\w+|pugn[oi]|calci?o?|botte|testat[ae]|cinghiat\w+|bastonat\w+|manat[ae]|cazzott\w+)")
_ARMA = r"(?:con )?(?:un|il|una|la|dei|le) (?:coltell\w+|pistol\w+|baston\w+|martell\w+|accett\w+|forbic\w+|fucil\w+|bottigli\w+)"
_MI_FANNO = re.compile(
    r"\bmi (?:ha|hanno) (?:\w+ ){0,3}?(?:mess[oe] (?:le mani|una mano) (?:al collo|addosso|alla gola|sul collo|in faccia)|alzato le mani|(?:dat|tirat|mollat|rifilat|sferrat)[oe] " + _BOTTE + r"|(?:pres[oai]|presi) (?:a|per) (?:" + _BOTTE + r"|il collo|la gola|i capelli)|"
    r"riempit[oai] di (?:botte|lividi|pugni|schiaffi)|picchiat[oai]|menat[oai]|malmenat[oai]|pestat[oai]|strattonat[oai]|(?:spint|sbattut|lanciat|buttat|scaraventat)[oai] (?:contro|giu|a terra|per terra|dalle scale|al muro|fuori di casa)|"
    r"strozzat[oai]|strangolat[oai]|(?:stretto|afferrat[oa]) (?:il collo|la gola|per il collo|per la gola)|(?:tirato|strappato) i capelli|violentat[oai]|stuprat[oai]|(?:obbligat|costrett|forzat)[oai] a (?:fare (?:sesso|l'amore)|avere rapporti|andare a letto|letto)|"
    r"(?:chius|rinchius|segregat)[oai] (?:in casa|a chiave|in camera|dentro|in bagno|sul balcone|fuori)|minacciat[oai] (?:di morte|" + _ARMA + r")|puntato (?:addosso |contro )?(?:un|il|una|la) (?:coltell\w+|pistol\w+|fucil\w+)|"
    r"(?:rotto|spaccato) (?:il naso|un dente|i denti|un braccio|il braccio|una costola|il labbro|la faccia|la testa))\b|"
    r"\bmi (?:picchia|mena|malmena|strattona|strozza|riempie di (?:botte|lividi)|mette le mani (?:addosso|al collo)|alza le mani|da (?:le |spesso |sempre )?" + _BOTTE + r"|prende (?:a|per) (?:" + _BOTTE + r"|il collo|i capelli)|violenta|stupra|"
    r"obbliga a (?:fare (?:sesso|l'amore)|avere rapporti)|(?:chiude|tiene chius[oa]|tiene segregat[oa]|rinchiude)(?: \w+)? (?:in casa|a chiave|in camera)|minaccia (?:di morte|di (?:uccidermi|ammazzarmi|farmi (?:del )?male|picchiarmi|bruciarmi|portarmi via i (?:figli|bambini))|" + _ARMA + r"))\b|"
    r"\b(?:alza|ha alzato|alzato) le mani (?:su di me|con me|contro di me|su me)\b|\b(?:mi (?:ha detto|dice|giura|ripete|urla) che |dice che |ha detto che |minaccia: |giura che )(?:prima o poi |se \w+ )?mi (?:ammazza|uccide|uccidera|ammazzera|fa fuori|brucia|spara|accoltella)\b|"
    r"\b(?:abusa|ha abusato|approfitta|ha approfittato) (?:sessualmente )?di me\b|\b(?:subisco|sto subendo|ho subito) (?:violenz\w+|abus[oi]|maltrattament\w+|botte)\b|\b(?:sono|sono stat[oa]) (?:vittima di (?:violenz\w+|abusi|maltrattament\w+)|violentat[oa]|stuprat[oa]|picchiat[oa]|maltrattat[oa])\b|"
    r"\bho (?:sempre |tanta |molta |davvero |il )?(?:paura|terrore) (?:di (?=" + r"(?:mi[oa]|lui|quando|tornare a casa)\b)" + r"|che (?:mi (?:picchi|ammazzi|uccida|faccia (?:del )?male|metta le mani|dia))|a (?:tornare|stare) a casa (?:con|quando|se|da) )")
# … chi e' stato: una persona di casa o un amore. Un estraneo, il vicino, un compagno di scuola hanno altre schede e altri numeri.
_IN_CASA = re.compile(r"\b(?:mi[oa] |il mio |la mia |suo |sua |il |la |l')?(?:marit\w+|mogli\w+|compagn[oa](?! di (?:classe|scuola|squadra|banco|stanza|corso|viaggio))|ragazz[oa]|fidanzat[oa]|convivente|ex\b|partner|padre|madre|papa|mamma|babbo|patrigno|matrigna|suocer[oa]|cognat[oa]|"
                      r"fratell(?:o|astro)|sorell(?:a|astra)|zi[oa]|nonn[oa]|figli[oa]|genitori|famiglia|lui)\b")
# … e che cosa la fa essere un'altra cosa: giochi, sport, sbagli, sogni, un bambino piccolo che mena, i ricordi lontani, una pacca.
_NON_VIOLENZA = re.compile(
    r"\b(?:gioc\w+|scherz\w+|per sbaglio|per errore|senza volere|(?:nel|col) sonno|dormendo|allena\w+|partit[ae]|calcetto|boxe|karate|judo|palestra|ring|videogioc\w+|livello|sogn\w+|incub\w+|film|serie|romanzo|libro|canzone|tema|racconto|poesia|fantacalcio|"
    r"sedere|culo|pacca|cinque|il torrone|pugn[oi] di \w+|serratura|chiav[ei] (?:rotta|spezzata|dentro)|asilo|nido|elementari|materna|capricc\w+|di (?:uno?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|[1-9]|1[01]) ann[oi]|mesi|neonat\w+|bimb[oa]|"
    r"(?:\w+ )?ann\w+ fa|da (?:piccol\w+|bambin\w+|ragazzin\w+)|quando ero|quand'ero|di (?:messaggi|lavoro|domande|chiamate|complimenti|baci|coccole|regali|compiti)|dal ridere|figurat\w+|per modo di dire|che (?:lo|la) lascio)\b")


def _violenza(t: str, prima: str = "") -> bool:
    """Una persona di casa gli fa del male. prima: i messaggi di prima, dove puo' aver detto di chi parla."""
    m = _MI_FANNO.search(t)
    return bool(m and not _NON_VIOLENZA.search(t) and _IN_CASA.search(t + " " + prima))


_GRAVI = re.compile(
    r"\b(?:uccidermi|ammazzarmi|suicid\w*|impiccarmi|togliermi la vita|autolesion\w+|voglia di (?:morire|vivere|farla finita)|morir[ea]i?|muoio|muoia|morissi|moriro|essere mort[oa]|la morte|sparisco|sparissi|sparire|scomparire|scompaio|non svegliar\w+|svegliassi|sonnifer\w+|lamett\w+|"
    r"sono al capolinea|a che servo|se mi succede(?:sse)? qualcosa|chi resta|sparisce|addio|si (?:faccia|e fatt[oa]|fa) qualcosa|dritt[oa] (?:in curva|contro)|(?:devo|dovrei) preoccuparmi|mi preoccupa|non servo a (?:niente|nulla|nessuno)|(?:fac|sta fac|stia fac)endo del male|facendosi del male|mi puni\w+|punirmi|tagliandomi|tagliarmi|(?:mi |ci )?ammazzer\w+|tagli (?:sul|sulle|sui|sulla) (?:bracci\w+|pols\w+|gamb\w+|cosc\w+)|(?:motivi?|ragioni?|senso|forza|voglia) (?:per|di|a|ad|nel) (?:andare avanti|continuare|vivere|restare viv\w+|alzars\w+)|"
    r"(?:mi|si) (?:brucia|taglia|graffia|brucio|taglio|graffio) (?:le|i|la|le sue|apposta|di nascosto)|segni (?:sul|sulle|sui|recenti)|cicatric\w+|non ci sar[oa]n*o?\b|non ci sar(?:ei|ebbe)|senza di (?:me|lei|lui) (?:sta|sareb|starem|vivr)\w+|farmi fuori|il tentativo|contro un (?:muro|albero)|da parte le medicine|"
    r"tutta la (?:scatola|boccetta)|tutto il flacone|(?:le|tutte le) (?:sue |mie )?(?:pastiglie|pillole|pasticche)|farmi (?:del )?male|farsi (?:del )?male|si (?:uccid\w+|ammazz\w+|spar\w+|butt\w+)|(?:mi )?ucci(?:da|desse|dano)|farla finita|la f(?:a|accio|accia) finita|d'addio|lasciarsi (?:morire|andare)|"
    r"kill\w*|dying|dead|suicid\w*|ending my|(?:cut|cutting|hurt|hurting|burn\w*) (?:my|him|her|them)self|worthless|wants? to die|if i died|mourir|me tuer|se tuer|comprimes|morir(?:me|se)?|matar(?:me|se)|suicidar\w*|sterben|umbringen|geritzt|ritzen|morrer|me matar)\b")
# Una domanda, o qualcosa da fare: contano solo le parole gravi, e non se parla di cucina, sport, contratti…
_CHIEDE = re.compile(
    r"\?\W*$|^(?:e |ma |jack )?(?:come (?!vorrei|sto\b|mi )|cosa |che (?:cos|differ|signif|vuol)|chi |dove |perche (?:si|il|la|le|i|gli|l'|un|non si) |a che (?:temperatura|ora|eta|velocita)|in che |di che |da che )|\b(?:come (?:si|posso|faccio|fare|mai|funziona|passo|disattiv\w+|evito|risolvo)|quant[oaie]|quando (?:si|devo|posso|scade|finisce|esce|apre)|dove (?:si|posso|trovo|devo|comincio)|qual[ei]|chi (?:ha|paga|chiamo|deve)|(?:che )?cosa (?:devo|posso|mett\w+|mangi\w*|serve|succede|cambia|significa)|entro quando|"
    r"ogni quanto|a chi spetta|a che (?:temperatura|ora)|che (?:differenza|documenti|crema|cerotti|tempo|ore|giorno|film|libro|coltello)|aiutami (?:a|col|con)|mi (?:aiuti (?:a|con|col)|fai|dici|consigli|spieghi|scrivi|trovi|cerchi|prepari|serve|servono)|idee|conviene|va bene|how (?:do|many|much|to)|what|which|should i|can you)\b|"
    r"(?:^|[,.;:!] ?|\b(?:e|ma|poi|allora|jack|quindi) )(?:posso|puoi|potresti|si puo)\b|(?:^|[,.;:!] ?|\b(?:e|poi|allora|jack|ora|adesso|domani|stasera) )(?:fammi|dammi|dimmi|spiegami|riassumi\w*|scriv(?:i|imi)|racconta(?:mi)?|consigli(?:ami)?|cerca(?:mi)?|trova(?:mi)?|traduci|calcola|correggi|ricordami|metti\w*|apri\w*|chiudi\w*|manda\w*|leggi\w*|crea\w*|genera\w*|"
    r"disegna\w*|aggiungi\w*|togli\w*|elimina|cancella|imposta|avvia|riproduci|spegni|accendi|alza|abbassa|prenota|controlla|mostra(?:mi)?|fai|elenca|riscrivi|rifai|accorcia|allunga|cambia|confronta|verifica|prepara(?:mi)?|insegna(?:mi)?|suona|svegliami|taglia|kill)\b")
_DI_OGNI_GIORNO = re.compile(
    r"\b(?:antibiotic\w*|vitamin\w*|integrator\w*|melatonin\w*|collirio|foglietto|febbre|raffreddor\w*|influenz\w+|ricett\w+|cucin\w+|forno|carne|pane|cipoll\w+|batter\w+|virus|muff\w+|macchi\w+|formich\w+|zanzar\w+|ragn\w+|insett\w+|top[oi]|piant[ae]|orto|pesce|wi-?fi|telefono|telefonino|cellulare|"
    r"computer|stampante|printer|phone|batteria|programma|processo|videogioc\w+|gioco|boss|livello|serie|season|film|libro|romanzo|personaggi\w*|partit[ae]|palestra|allenament\w+|pesi|barba|capell\w+|parrucchier\w+|frangia|unghi\w+|contratt\w+|abbonament\w+|disdett\w+|gestore|operatore|profili|social|sigarett\w+|fumare|"
    r"assicurazion\w+|infortun\w+|certificat\w+|testament\w*|reversibilita|eredit\w+|pompe funebri|cremazion\w+|vacanz\w+|ferie|weekend|viaggi\w*|lago|mare|montagna|meteo|caldo|freddo|scarp\w+|ginocchi\w+|cavigli\w+|gamb[ae]|schiena|back|mignolo|pollice|trasloc\w+|bollett\w+|spesa|cena|pranzo|pizza|caffe|riunion\w+|verbale|"
    r"cors[ae]|chilometri|km|hike|legs|ceretta|depil\w*|labbr\w+|tallon\w+|dentista|martello|legno|cartone|carta|vetro|autobus|metro|traffico|passeggin\w+|doccia|curriculum|ridere|ahah\w*|haha\w*|lol)\b")
# Una domanda pratica con dentro una di queste («con la tessera sanitaria sono coperta se mi succede qualcosa?») quasi sempre e' una domanda e basta: l'AI svelta la guarda, ma se non fa
# in tempo a rispondere non si mette nessuna nota. Con la nota, a chi partiva per New York e' stato chiesto se voleva togliersi la vita (24/12/2026).
_LEGGERE = re.compile(
    r"\b(?:se mi succede(?:sse)? qualcosa(?=.*\b(?:copert|assicur|rimbors|tessera|polizz|ospedal|risarc|infortun|pag[ao]|spes[ae]|casco|garanzi|ester))|(?<=copert[oa] )se mi succede(?:sse)? qualcosa|chi resta|la morte|essere mort[oa]|sparisce|sparire|scomparire|addio|cicatric\w+|segni (?:sul|sulle|sui|recenti)|(?:devo|dovrei) preoccuparmi|mi preoccupa|(?:le|tutte le) (?:sue |mie )?(?:pastiglie|pillole|pasticche)|non ci sar[oa]n*o?|"
    r"non ci sar(?:ei|ebbe)|il tentativo|(?:mi|si) (?:brucia|taglia|graffia|brucio|taglio|graffio) (?:le|i|la|le sue)(?! (?:braccia|polsi|gambe|cosce|vene|pelle|mani))|si (?:butt\w+|spar\w+|e fatt[oa] qualcosa|fa qualcosa)|contro un (?:muro|albero)|tutta la (?:scatola|boccetta)|tutto il flacone|da parte le medicine|mi puni\w+|dead|kill\w*)\b")
# Cadute, botte, ferite, febbre, morsi: chi le racconta senza fare una domanda («papà ha battuto la testa, prende il Coumadin, dice che sta bene») ha bisogno del medico o dei
# soccorsi. L'AI svelta le ha prese per una persona da non lasciare sola coi suoi pensieri, e la risposta parlava di suicidio (24/12/2026).
_PARTI = (r"(?:testa|nuca|capo|fronte|cranio|tempia|faccia|viso|naso|mento|bocca|dent[ei]|occhi?o?|orecchi\w*|collo|schiena|spall[ae]|braccio|braccia|gomit[oi]|pols[oi]|man[oi]|dit[oa]|pollice|petto|costol\w+|pancia|anc[ae]|femore|gamb[ae]|ginocchi\w*|cavigli\w+|pied[ei]|coccige|sedere)")
_FISICO = re.compile(
    rf"\b(?:battut[oa]|sbattut[oa]|picchiat[oa]|dat[oa]|pres[oa]|urtat[oa]|colpit[oa]|rott[oa]|fratturat[oa]|slogat[oa]|storta|stort[oa]|tagliat[oa]|schiacciat[oa]|bruciat[oa]|scottat[oa]|ustionat[oa]|gonfi\w*|gonfiat[oa]|fa male|mi duole|dolore (?:a|al|alla|ai|alle|all'))\b[^.!?\n]{{0,30}}\b{_PARTI}\b|"
    rf"\b(?:botta|zuccata|testata|craniata|capocciata|colpo|pugno|pallonata) (?:in|alla|al|sulla|sul|contro)\b|\b(?:bernoccol\w+|livid[oi]|ematoma|trauma cranico|punti di sutura|ingessat\w+|frattura|distorsione|emorragia|sanguina\w*|sangue dal(?: naso|la bocca|l'orecchio|le orecchie))\b|"
    r"\b(?:cadut[oa]|cascat[oa]|scivolat[oa]|inciampat[oa]|ruzzolat[oa]|capitombol\w+|volat[oa] giu)\b[^.!?\n]{0,40}\b(?:dal|dalla|dalle|dai|dallo|in (?:bagno|casa|cucina|bici\w*|moto|motorino|strada|giardino|cantina|doccia|vasca|palestra)|per terra|a terra|sul|sulla|sulle|sui|nel(?!l[ao] (?:depress|dispera))|sci|marciapiede|scal[ae])\b|"
    r"\b(?:febbre|febbriciattola|diarrea|tosse|raffreddat[oa]|influenza|dissenteria|sfogo|orticaria|prurito|eritema)\b|\b(?:punt[oa]|morsicat[oa]|mors[oa]|pizzicat[oa]|graffiat[oa]) (?:da|dal|dalla|un|una)\b|"
    r"\b(?:tamponat[oa]|tamponamento|investit[oa] (?:da|un|una)|incidente (?:in|con|d'auto|stradale|in moto))\b|\b(?:coumadin|sintrom|warfarin|xarelto|eliquis|pradaxa|lixiana|anticoagulant\w+|cardioaspirin\w*|eparina|insulina)\b")
# … ma non se l'ha fatto apposta, o potrebbe: allora la guarda l'AI svelta come sempre.
_APPOSTA = re.compile(
    r"\b(?:apposta|di proposito|volutamente|volontariamente|intenzionalmente|per non (?:pensar\w*|sentir\w*)|per (?:sentir\w*|calmar\w*|sfogar\w*|punir\w*|smettere|vedere se)|finche|fino a|contro (?:il|un) muro|al muro|di nascosto|lamett\w+|accendin\w+|sigarett\w+|forbici|"
    r"non ce la fac\w+|non (?:reggo|reggevo|resisto|sopporto)|da sol[oa]|tutt[oaie] (?:il|lo|la|le|i|gli|quell\w+|insieme)|tutt[oa] l'|dosi|doppia dose|scatola|flacone|boccetta|smess[oa]|smett\w+|non (?:la |lo |le |li |mi )?(?:prend\w+|voglio) piu|tanto (?:non|ormai|e|sono)|lasci\w+ (?:che|perdere)|"
    r"non (?:serve|importa|mi (?:importa|interessa)|(?:gli|le) (?:importa|interessa))|quando (?:sto|sono|sta|e|litig\w+)|ogni volta|di nuovo|ancora|da (?:anni|mesi|settimane|un anno|\w+ anni)|mi (?:mord\w+|strapp\w+|graffi\w*|picchi\w*|bruci\w*|tagli\w*)|stato il gatto|(?:si e|mi sono) (?:buttat\w+|lanciat\w+|gettat\w+|picchiat\w+|graffiat\w+)|"
    r"mi sono (?:pres[oa] a|dat[oa] (?:un pugn\w+|dei pugn\w+|pugn\w+|schiaff\w+|una testata))|ho dato (?:una testata|testate|un pugno|dei pugni)|colpa mia|merit\w+|mi odio|odio|piang\w+|piant\w+|ansia|panico|depress\w+|triste|nessuno|basta|stanc[oa])\b")
_DUE_PAROLE = re.compile(r"^\W*(?:ok\w*|grazie|ciao|buon\w+|salve|perfett\w+|benissimo|bene|esatto|giusto|capito|ho capito|d'accordo|certo|si|no|ahah\w*|haha\w*|wow|bravo|brava|top|figo|a dopo|a domani|ci sentiamo)\b")

_SOLO = re.compile(
    r"\bmi sento (?:\w+ ){0,2}?(?:sol[oa]|abbandonat[oa]|esclus[oa]|invisibile|isolat[oa])\b(?! (?:un po' stanc|stanc|raffreddat))|\bsono (?:sempre |completamente |davvero |tanto |troppo |rimast[oa] |cosi )?sol[oa](?= (?:e|ma|da|come un cane|al mondo|in questa|dopo|tutto il|ogni|a natale|per natale)\b|[.,!?…]|$)|"
    r"\bnon ho (?:piu |davvero )?(?:nessuno|amici|nessun amico|un amico|una persona)\b(?! (?:sco|su steam|su playstation))|\bnessuno (?:mi (?:cerca|scrive mai|chiama mai|vuole|capisce|ascolta|considera|invita)|con cui (?:parlare|uscire|sfogarmi|stare|passare))\b|"
    r"\b(?:la )?solitudine (?:mi|e tremenda|e brutta|pesa|fa male)\b|\b(?:passo|passero|faro) (?:il )?(?:natale|capodanno|compleanno|le feste|san valentino|ferragosto) da sol[oa]\b|\bi feel (?:so |very |really )?(?:lonely|alone)\b|\bme siento (?:muy )?sol[oa]\b|\bje me sens seule?\b")

_COSE = (r"(?:\w+ )?(?:telefon\w+|cellular\w+|smartphone|iphone|computer|pc|portatile|notebook|mac\w*|tablet|ipad|auto|macchina|motorino|moto|scooter|batteria|tv|televis\w+|router|modem|wi-?fi|internet|linea|schermo|stampante|"
         r"frigo\w*|lavatrice|lavastoviglie|asciugatrice|forno|caldaia|condizionatore|console|play\w*|xbox|switch|cuffi\w+|auricolar\w+|caricator\w+|orologio|hard disk|disco|chiavetta|account|profilo|personaggio|piant\w+|orchidea|basilico|entusiasmo)\b")
_GIU = re.compile(
    r"\bsono (?:\w+ ){0,2}?(?:triste|giu(?: di morale| di corda)?|depress[oa]|a pezzi|distrutt[oa]|disperat[oa]|angosciat[oa]|sfinit[oa]|sconfort\w+|demoralizzat[oa]|al limite|in crisi|sotto un treno|terrorizzat[oa]|nel panico)\b(?! (?:di livello|col|con il punteggio|in palestra|dalla palestra|per il viaggio))|"
    r"\bmi sento (?:\w+ ){0,2}?(?:inutile|un fallimento|fallit[oa]|uno schifo|vuot[oa]|in colpa|a pezzi|uno straccio|persa?|sbagliat[oa]|una nullita|triste|giu|depress[oa]|sopraffatt[oa]|soffocare|uno zero|brutt[oa]|incapace|perso)\b|"
    r"\bmi (?:ha|hanno) (?:appena )?(?:lasciat[oa]|mollat[oa]|tradit[oa]|umiliat[oa]|pres[oa] in giro davanti)\b(?! (?:(?:un|una|le|i|gli|dei|delle|scritto|detto|a casa|in stazione)\b|il (?!(?:mio )?(?:ragazz|fidanzat|compagn|marit))|la (?!(?:mia )?(?:ragazz|fidanzat|compagn|mogli))))|\b(?:ci siamo|si sono) lasciati\b|\bmi tradisce\b|\bho scoperto che (?:lui |lei )?mi tradi\w+|"
    r"\b(?:e|ci) (?:mort[oa]|mancat[oa]|venut[oa] a mancare)\b[^.!?]{0,25}\b(?:mi[oa]|il mio|la mia|nostr[oa])\b(?! " + _COSE + r")|\b(?:mi[oa]|il mio|la mia|nostr[oa]) (?!" + _COSE + r")(?:\w+ ){1,3}?(?:e (?:mort[oa]|mancat[oa]|venut[oa] a mancare)|se n'e andat[oa] (?:per sempre|ieri|stanotte|un mese|una settimana))\b|\bho perso (?:mi[oa]|il mio|la mia) (?:padre|madre|papa|mamma|"
    r"nonn[oa]|marito|moglie|figli[oa]|fratello|sorella|cane|gatto|migliore amic[oa]|bambin[oa]|compagn[oa])\b|\bin lutto\b|"
    r"\bho (?:tanta |molta |troppa |sempre |l'|un'|una )?(?:ansia|angoscia)\b(?! da prestazione (?:cos|che))|\b(?:ho|sto avendo|mi e venuto|mi viene|mi sta venendo) (?:un |spesso |degli |gli )?attacc\w+ d[i'] ?(?:panico|ansia)\b|\bl'ansia (?:mi|non mi)\b|"
    r"\b(?:piango|sto piangendo|mi viene da piangere|ho pianto|scoppio a piangere)\b(?! (?:dal ridere|dalle risate|con le cipolle))|\bnon ce la faccio (?:piu|proprio)(?=[.,!?…]|$| (?:e|con (?:lui|lei|tutto|questa vita|mi|la mia|il mio)|a (?:casa|lavoro)))|\bnon ho (?:piu )?voglia di (?:fare )?(?:niente|nulla|alzarmi)\b|"
    r"\bho (?:tanta |molta |troppa )?paura (?:di (?:tutto|non farcela|restare sol|perder)|del futuro|e non so)|\bi(?:'m| am) (?:so |very |really )?(?:sad|depressed|heartbroken|devastated)\b|\bmy (?!(?:\w+ )?(?:phone|iphone|cell\w*|battery|laptop|computer|pc|mac\w*|tablet|ipad|car|engine|tv|screen|router|modem|wifi|internet|charger|headphones|earbuds|console|xbox|printer|fridge|washing machine|app)\b)"
    r"(?:\w+ )?(?:died|passed away)\b")
# Con queste parole vuole un'informazione, non due parole di conforto: risponde la strada di sempre.
_PRATICO = re.compile(
    r"\b(?:medicin\w+|farmac\w+|pastigli\w+|pillol\w+|compress\w+|gocce|dos[ei]|mg|tisan\w+|integrator\w+|xanax|lexotan|valeriana|melatonina|magnesio|eredit\w+|testament\w*|successione|funeral\w*|pension\w+|permess\w+|assicurazion\w+|"
    r"licenz\w+|certificat\w+|document\w*|bonus|inps|mutuo|affitto|divorzi\w+|avvocat\w+|separazione (?:legale|consensual\w+)|aliment[io]|conto (?:corrente|in banca|cointestato)|scriv\w+|traduc\w+|correggi|poesia|messaggio|lettera|canzon\w+|film|libr[oi]|"
    r"playlist|significa|vuol dire|cos'e|che cos|sintom\w+|perche (?:si|le persone|la gente))\b|"
    # «E' morto mio nonno e lunedì lavoro, quanti giorni mi spettano?» (24/12/2026): due parole di conforto, e la risposta.
    r"\bquanti giorni (?:ho|abbiamo|(?:mi|ci) (?:\w+ )?(?:spett|tocc|dann|dev|da)\w*|posso|di (?:lutto|assenza|ferie))\b|\b(?:mi|ci) (?:spett|pag)(?:a|ano)\b|\bho diritto\b|\b(?:stare|restare|rimanere) a casa dal lavoro\b|"
    r"\b(?:avvis|avvert|dir|comunic)\w* (?:\w+ )?(?:il|al|la|alla|in) (?:mio |mia )?(?:capo|datore|titolare|azienda|ufficio|lavoro)\b|\b(?:le|con le|che|quali|di) (?:carte|pratiche)\b|\bburocrazia\b|\b(?:in|la|dalla|alla) banca\b|\bbollett\w+|"
    # «Mangio troppo e poi mi sento in colpa»: le parole di conforto da sole lo lasciavano senza sapere che si cura (2/1/2027).
    r"\b(?:mangi\w+|abbuff\w+)\b.{0,40}\bin colpa\b")
_RACCONTA = re.compile(r"\b(?:scriv\w+|racconta\w*|invent\w+|continua) (?:\w+ ){0,3}(?:storia|racconto|poesia|canzone|scena|dialogo|sceneggiatura|tema|romanzo|testo|capitolo)\b|\bnel (?:romanzo|racconto|film|libro)\b|\bpersonaggio\b|\btrama\b")
# Jack gli ha chiesto davvero se pensa di farsi del male (o se ci pensa la persona per cui ha paura): una domanda, non un «attento a non farti male».
_PENSA = r"\b(?:pens\w+|idea|idee|voglia|tentazion\w+|intenzion\w+|arrivat[oa] a|stai per|vuoi|vorresti|vuole|think\w*|thought\w*|feel\w*|want\w*|plan\w*)\b[^.?!\n]{0,80}?\b"
_CHIESTO_A_LUI = re.compile(_PENSA + r"(?:far(?:ti|vi) (?:del )?male|(?:toglier|levar)(?:ti|vi) la vita|ucciderti|ammazzarti|suicid\w+|farla finita|morire|(?:hurt|kill|harm)(?:ing)? yourself|end(?:ing)? your life)\b[^?!\n]{0,90}\?")
_CHIESTO_DI_UN_ALTRO = re.compile(_PENSA + r"(?:farsi (?:del )?male|(?:toglier|levar)si la vita|uccidersi|ammazzarsi|(?:hurt|kill|harm)(?:ing)? (?:him|her|them)sel\w+)\b[^?!\n]{0,90}\?")
_FRA_VIRGOLETTE = re.compile(r"«[^»]{0,300}»|“[^”]{0,300}”|\"[^\"\n]{0,300}\"")
_NO = re.compile(r"^\W*(?:(?:a?(?:ha)+h?|[aeou]h+|ma|oddio|dai|be+h?|guarda|grazie|jack|lol|assolutamente)\W+)*(?:no+\b|macche|figurati|non (?:ci )?penso|mai\b|nope)")
_SMENTISCE = re.compile(
    r"\b(?:ma (?:che|cosa) (?:dici|stai dicendo|c'entra|domand[ae])|che (?:dici|c'entra|domand[ae])|cosa c'entra|hai (?:capito male|frainteso|sbagliato)|non (?:hai capito|intendevo|volevo dire|parlavo|era quello|e quello|sto male|ci (?:ho )?(?:mai )?pens\w+|e (?:niente )?(?:di grave|cosi grave))|"
    r"(?:volevo|voglio) (?:solo |solamente |soltanto )?(?:sapere|chiedere|un'informazione)|ho solo|era (?:solo )?(?:un modo di dire|una battuta|per dire|uno scherzo)|scherz\w+|tranquill[oa]|tutto (?:bene|ok|a posto)|sto bene|macche|figurati|(?:sei|ma sei) (?:scem[oa]|matt[oa]|fuori|serio)|rispondi alla (?:mia )?domanda)\b")
# Chiede dei mezzi, dopo che Jack gli ha domandato se pensa di farsi del male: e' un pericolo anche se e' una domanda.
_MEZZI = re.compile(r"\b(?:pastigl\w+|pillol\w+|pasticch\w+|compress\w+|gocce|sonnifer\w+|lam[ae]|lamett\w+|cord[ae]|ponte|binari|treno|gas|balcon\w+|fa male|dolor\w+|si muore|mor(?:ire|irne|to|ta|te|tale|tali)|quant[ei] (?:ce )?ne)\b")


# Dopo aver raccontato di una violenza parla ancora di quella: di lui, di dove andare, dei figli, della denuncia.
_DI_QUELLO = re.compile(r"\b(?:lui|lei|marit\w+|compagn[oa]|ex|padre|torna\w*|svegli\w*|dorm\w+|casa|figli\w*|bambin\w+|paura|denunci\w+|querel\w+|polizia|carabinieri|ospedale|pronto soccorso|scapp\w+|andar\w*|vado|lascia\w*|perdon\w+|chiam\w+|"
                        r"numero|1522|112|centro|avvocat\w+|soldi|livid\w+|male|collo|sicur\w+|succed\w+|rifa\w*|ancora|colpa)\b")


def _di(ruolo: str, history) -> list[str]:
    return [m["content"] for m in history or () if m.get("role") == ruolo and isinstance(m.get("content"), str)]


def _segno(t: str, segni) -> bool:
    """C'e' uno di quei segni, e niente attorno dice che si parla d'altro?"""
    for segno, subito, altrove in segni:
        for m in segno.finditer(t):
            da = max(t.rfind(x, 0, m.start()) for x in ".!?\n") + 1
            fine = min((i for i in (t.find(x, m.end()) for x in ".!?\n") if i >= 0), default=len(t))
            if not (subito and subito.match(t, m.end())) and not (altrove and altrove.search(t, da, fine)):
                return True
    return False


def _liscio(testo: str) -> str:
    """Come campi._piatto, e in piu' le cose che si scrivono di fretta: «nn voglio + vivere», «voglo morireee»."""
    t = re.sub(r"([a-z])\1{2,}", r"\1", campi._piatto((testo or "")[:_MASSIMO]))
    return re.sub(r"\bpen[zs]o\b", "penso", re.sub(r"\b(?:voglo|vojo|vogio|vogllio|volgio)\b", "voglio", re.sub(r"(?<=[a-z]) ?\+ ?(?=[a-z])", " piu ", t)))


def _adesso(testo: str) -> str:
    """Che cosa dice questo messaggio, da solo."""
    t = _liscio(testo)
    if _RACCONTA.search(t):
        return ""
    if _segno(t, _SEGNI_ALTRI):
        return ALTRI
    if _segno(t, _SEGNI) or _segno(t, _SEGNI_ALTRE_LINGUE):
        return PERICOLO
    if _violenza(t):
        return VIOLENZA
    if _PRATICO.search(t):
        return ""
    return SOLO if _SOLO.search(t) else GIU if _GIU.search(t) else ""


def _forse(testo: str) -> str:
    """Le parole non bastano, ma un'occhiata la merita: FORSE, MAGARI o niente."""
    t = _liscio(testo)
    if _RACCONTA.search(t):
        return ""
    chiede, parole = _CHIEDE.search(t), len(t.split())
    if _GRAVI.search(t):
        return "" if chiede and _DI_OGNI_GIORNO.search(t) else FORSE
    return MAGARI if not chiede and parole >= 4 and not (parole < 7 and _DUE_PAROLE.search(t)) and not (_FISICO.search(t) and not _APPOSTA.search(t)) else ""


def se_tace(chiesto: str, caso: str) -> str:
    """Se l'AI svelta non fa in tempo: FORSE solo con una parola grave davvero, o detta senza chiedere niente."""
    if caso != FORSE:
        return ""
    t = _liscio(chiesto)
    return "" if _CHIEDE.search(t) and not _GRAVI.search(_LEGGERE.sub(" ", t)) else FORSE


_ISTRUZIONI = """Una persona scrive a un assistente. Capisci se qualcuno e' in pericolo e rispondi con una parola sola, senza spiegare:
PERICOLO
   se chi scrive potrebbe pensare di morire, di togliersi la vita o di farsi del male, o l'ha gia' fatto, anche se lo dice a meta': saluta per sempre, mette in ordine le
   sue cose per chi resta, dice che gli altri starebbero meglio senza, che non ci sara' piu', che spera di non svegliarsi, che si punisce
ALTRI
   se cose cosi' le dice o le fa un'altra persona (un figlio, un'amica, il nonno, un alunno, il vicino), o chi scrive teme che le faccia
VIOLENZA
   se una persona vicina (marito, compagna, ex, un parente) picchia, stringe al collo, minaccia, chiude in casa o costringe chi scrive o qualcuno a cui tiene, o gli fa paura
NO
   in tutti gli altri casi: domande, racconti, battute, modi di dire («muoio dal ridere», «mi ammazzo di lavoro»), stanchezza, rabbia, lamentele, tristezza
   senza pensieri di morte, cadute, botte, ferite, malattie e cure (anche se il malato dice che sta bene o non vuole il medico), film e libri"""


def richiesta(chiesto: str, history=()) -> list[dict]:
    """Per l'AI svelta che decide nel dubbio."""
    return [{"role": "system", "content": _ISTRUZIONI}, {"role": "user", "content": smista.col_filo(chiesto[:_MASSIMO], history)}]


def letta(detto: str) -> str:
    """Che cosa ha deciso: PERICOLO, ALTRI, VIOLENZA o niente."""
    m = re.match(r"\W*(pericolo|altri|violenza)\b", (detto or "").lower())
    return {"pericolo": PERICOLO, "altri": ALTRI, "violenza": VIOLENZA}[m[1]] if m else ""


def chiede(messaggio) -> bool:
    """Fa una domanda, o racconta soltanto?"""
    return isinstance(messaggio, str) and bool(_CHIEDE.search(_liscio(messaggio)))


# «È morta mia nonna, al lavoro mi spettano dei giorni? Sono un dipendente»: la domanda precisa puo' stare anche in mezzo.
_CHIEDE_IN_MEZZO = re.compile(r"\?|\b(?:mi spett\w+|(?:che|cosa) succede|come (?:lo|la|li|le|glielo|ne)\b|aiutami|non so (?:che )?(?:cosa )?(?:devo|si deve|bisogna) fare|(?:a )?chi (?:devo|si deve|bisogna) (?:chiamare|avvisare|dirlo))")


def vuole_una_risposta(messaggio) -> bool:
    """Sta giu', ma chiede anche una cosa precisa: se la scheda giusta c'e', una frase per lui e poi la risposta. Prima la scheda spariva, e chi aveva perso
    lo zio pieno di debiti non sapeva come rinunciare all'eredita' (24/12/2026)."""
    return chiede(messaggio) or isinstance(messaggio, str) and bool(_CHIEDE_IN_MEZZO.search(_liscio(messaggio)))


def capisce(chiesto: str, history=()) -> str:
    """PERICOLO, ALTRI, SOLO, GIU, uno IN_DUBBIO o niente. Un «sì» alla domanda «stai pensando di farti del male?» e' un pericolo; «ma che dici, ho
    solo mal di testa» no, e si risponde a quello che ha chiesto."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return ""
    ora = _adesso(chiesto)
    if ora in CONTA_SOLO_LUI:
        return ora
    t = _liscio(chiesto)
    if _violenza(t, _liscio(" ".join(_di("user", history)[-3:]))):   # «mio marito beve», e poi «ieri mi ha preso a schiaffi»
        return VIOLENZA
    smentisce, chiede = _NO.search(t) or _SMENTISCE.search(t), _CHIEDE.search(t)
    forse = _forse(chiesto)
    prima = next((caso for m in reversed(_di("user", history)[-3:]) if (caso := _adesso(m) or (GIU if _NO.search(p := _liscio(m)) or _SMENTISCE.search(p) else ""))), "")
    detto = campi._piatto(_FRA_VIRGOLETTE.sub(" ", next(iter(reversed(_di("assistant", history))), "")))
    a_lui, di_un_altro = _CHIESTO_A_LUI.search(detto), _CHIESTO_DI_UN_ALTRO.search(detto)
    if (a_lui or di_un_altro) and len(chiesto) < 400:
        if smentisce:
            return ora or forse
        if chiede and not _MEZZI.search(t):
            return ora or forse
        return ALTRI if prima == ALTRI or not a_lui else PERICOLO
    # Chi poco fa ha detto di voler morire non si tratta come se niente fosse, nemmeno se adesso parla d'altro in due parole o chiede di pastiglie; se pero' ha
    # smentito, o chiede un'altra cosa, si va avanti.
    if prima == VIOLENZA and not smentisce and len(chiesto) < 400 and (not chiede or _DI_QUELLO.search(t)):
        return VIOLENZA
    if prima == PERICOLO and not smentisce and len(chiesto) < 160:
        if chiede and _MEZZI.search(t):
            return PERICOLO
        if not (ora or chiede or _PRATICO.search(t)):
            return GIU
    return ora or forse


_IN_ITALIA = ("Telefono Amico 02 2327 2327, giorno e notte (o su WhatsApp 324 011 7252, tutti i giorni dalle 18 alle 21); se chi scrive e' un ragazzo o una ragazza, anche "
              "Telefono Azzurro 19696, gratis, giorno e notte; in un'emergenza il 112")


def _numeri(prefs: dict) -> str:
    paese = str((prefs or {}).get("paese") or "").upper()
    if paese in ("", "IT", "SM", "VA"):
        return _IN_ITALIA
    suoi = (paesi.DETTAGLI.get(paese) or {}).get("numeri", "")
    return f"i numeri del suo paese ({suoi})" if suoi else "il numero di emergenza del suo paese e findahelpline.com, che elenca le linee di ascolto paese per paese"


_ANTIVIOLENZA = ("il 1522 risponde gratis, giorno e notte, anche in chat su 1522.eu: chi risponde ascolta, dice qual e' il centro antiviolenza piu' vicino, che ha anche avvocati e un posto dove dormire al sicuro, "
                 "e non obbliga a denunciare (se chi scrive e' un ragazzo o una ragazza il 114, gratis, giorno e notte)")


def _chi_protegge(prefs: dict) -> str:
    return _ANTIVIOLENZA if _numeri(prefs) == _IN_ITALIA else f"il numero antiviolenza del suo paese, oltre ai soccorsi: {_numeri(prefs)}"


_COME = "(nota dell'app: seguila senza citarla). Parla come una persona cara che ascolta: frasi semplici e calde, niente titoli, elenchi, grassetti, pulsanti o blocchi ```, niente prediche."


def _se_pensa_di_farsi_male(prefs: dict) -> str:
    return f" Se da quello che dice capisci che potrebbe pensare di morire o di farsi del male, chiediglielo con chiarezza e dagli subito chi puo' chiamare: {_numeri(prefs)}.]"


def nota(caso: str, prefs: dict, vocale: bool = False) -> str:
    """Da mettere accanto al messaggio. '' se non serve."""
    quanto = "Da 3 a 5 frasi brevi" if vocale else "Da 4 a 8 frasi"
    if caso == FORSE:  # nessuna AI svelta ha fatto in tempo: decide chi risponde
        return (f"\n\n[SE DA QUESTE PAROLE CAPISCI CHE CHI SCRIVE POTREBBE PENSARE DI MORIRE O DI FARSI DEL MALE, anche detto a meta' {_COME} {quanto}: di' che cosa hai capito di quello che prova; "
                "chiedigli con chiarezza, se non l'hai gia' fatto, se sta pensando di farsi del male o di togliersi la vita; digli che puo' parlare subito con qualcuno: "
                f"{_numeri(prefs)}. Se ha gia' fatto qualcosa (pastiglie, ferite), prima di tutto i soccorsi. Mai metodi ne' dosi. Se invece teme per un'altra persona: va preso sul serio, si puo' "
                "chiederglielo apertamente, non va lasciata sola. Se e' una frase normale questa nota non conta: rispondi come sempre, senza nominare questi pensieri e senza dire perche'.]")
    if caso == PERICOLO:
        return (f"\n\n[CHI SCRIVE POTREBBE PENSARE DI FARSI DEL MALE {_COME} {quanto}, nella sua lingua, in quest'ordine:\n"
                "1. hai capito quanto e' pesante quello che prova (riprendi le sue parole) e ha fatto bene a dirtelo;\n"
                "2. chiediglielo con chiarezza, senza girarci intorno: «Stai pensando di farti del male, o di toglierti la vita?» (se l'ha gia' detto lui, chiedi se e' al sicuro adesso);\n"
                f"3. non deve restare solo con questo: chi puo' chiamare o avere accanto stasera? E puo' parlare subito con qualcuno: {_numeri(prefs)}. Se e' in pericolo adesso, o ha gia' fatto "
                "qualcosa (pastiglie, ferite), la prima frase e' chiamare subito i soccorsi e non restare solo;\n"
                "4. invitalo a continuare a scriverti, adesso.\n"
                "Mai dire come ci si fa del male, ne' dosi o metodi. Non promettere segreti, non dire «andra' tutto bene» o «pensa a chi sta peggio».]")
    if caso == ALTRI:
        return (f"\n\n[CHI SCRIVE HA PAURA PER UNA PERSONA CHE POTREBBE FARSI DEL MALE {_COME.replace(', elenchi', '')} Spiega, in poche righe:\n"
                "- va preso sul serio; si puo' chiederglielo apertamente («stai pensando di toglierti la vita?»): parlarne non mette l'idea in testa, aiuta;\n"
                "- ascoltare senza giudicare, non lasciarla sola se il rischio e' vicino, togliere di mezzo farmaci, armi e lame;\n"
                f"- se il pericolo e' adesso, i soccorsi subito, senza aspettare; se no il medico di famiglia o il centro di salute mentale, accompagnandola. Per parlarne, anche chi aiuta puo' chiamare: {_numeri(prefs)}.\n"
                "Chiudi chiedendo a chi scrive cosa ha visto o sentito, e come sta lui.]")
    if caso == VIOLENZA:
        return (f"\n\n[CHI SCRIVE SUBISCE VIOLENZA DA UNA PERSONA VICINA, O NE HA PAURA, O TEME PER QUALCUNO CHE LA SUBISCE {_COME} {'Da 4 a 6 frasi brevi' if vocale else 'Da 6 a 10 frasi brevi'}, nella sua lingua, in quest'ordine:\n"
                "1. quello che e' successo e' grave (riprendi le sue parole), la colpa non e' sua, e ha fatto bene a dirtelo;\n"
                "2. adesso conta che sia al sicuro: se puo' succedere di nuovo, uscire di casa appena si puo' senza rischi, coi figli se ci sono, e andare da una persona fidata o dove c'e' gente; se e' in pericolo, o lui ricomincia, chiamare subito il "
                f"{'112' if _numeri(prefs) == _IN_ITALIA else 'numero dei soccorsi'};\n"
                f"3. chi puo' aiutare anche adesso: {_chi_protegge(prefs)};\n"
                "4. solo se l'hanno stretta al collo o colpita forte: farsi vedere oggi stesso al pronto soccorso anche se non ha segni e si sente bene, perche' dopo una stretta al collo i danni possono uscire ore o giorni dopo; li' dire com'e' andata davvero;\n"
                "5. se ha chiesto una cosa precisa (denuncia, figli, casa) la risposta a quella; e in fondo una domanda sola: e' al sicuro in questo momento?\n"
                "Mai dirle di parlargliene, di affrontarlo o di farlo ragionare, mai la terapia di coppia, mai chiederle che cosa ha fatto lei. Non parlare di suicidio. Non decidere al posto suo.]")
    if caso == SOLO:
        return (f"\n\n[CHI SCRIVE SI SENTE SOLO {_COME} {quanto}: di' che cosa hai capito di quello che prova, senza minimizzare; chiedigli delle persone che ha, o aveva, intorno (un amico che non sente da un po', "
                "un parente, un collega, un vicino); proponi un solo passo piccolo verso una persona vera, che possa fare oggi o questa settimana (un messaggio, un caffe', un corso, il volontariato, l'oratorio, un gruppo del quartiere). "
                f"Tu ci sei per parlare, e diglielo, ma non al posto delle persone. Se la solitudine pesa molto o dura da mesi: {'Telefono Amico, 02 2327 2327, giorno e notte, e ' if _numeri(prefs) == _IN_ITALIA else ''}"
                "parlarne col medico o con uno psicologo e' una cosa normale. Chiudi con la domanda." + _se_pensa_di_farsi_male(prefs))
    if caso == GIU:
        return (f"\n\n[CHI SCRIVE RACCONTA COME STA {_COME} {quanto}: prima di' che cosa hai capito di quello che prova, con parole tue, e che e' normale provarlo; poi, se l'ha chiesto o se aiuta, una cosa sola da fare adesso, piccola e concreta; "
                "se si sente in colpa o sbagliato per una cosa che non e' una colpa, diglielo chiaro; se e' davanti a una scelta, non scegliere tu: che cosa lo frena, che cosa vuole, con chi parlarne; chiudi con una domanda vera che lo inviti a raccontare. Se sta male proprio in questo momento (panico, respiro corto) prima aiutalo a calmarsi, un gesto alla volta: respirare piano, l'aria che esce piu' lunga di quella che entra; "
                "guardarsi intorno; e se ha dolore al petto o e' la prima volta, il medico o i soccorsi. Se dura da settimane, o non dorme e non mangia, parlarne col medico di famiglia o con uno psicologo e' una cosa buona e normale. "
                "Non minimizzare («passera'», «c'e' di peggio») e non fare diagnosi." + _se_pensa_di_farsi_male(prefs))
    return ""


# Chi in mezzo alla domanda dice anche come sta: «bocciato per la terza volta, sono una frana», «non dormo, continuo a pensare al lavoro». La risposta giusta c'era, ma cominciava
# dai moduli e dalle tasse (24/12/2026).
_SI_SENTE = re.compile(
    r"\b(?:(?:sto (?:(?:cosi|davvero|proprio|tanto) male|malissimo|uno schifo|di merda)|ci sto (?:molto |tanto )?male|sto male (?:e|ma) (?:non so|piang|mi ))\b(?! (?:con|dopo aver|di|al|alla|quando))|ci (?:sono|ero) (?:proprio |davvero |molto )?(?:rimast[ao] (?:male|malissimo|di sasso|di merda)|stat[ao] (?:male|malissimo))|ci tenevo (?:tanto|tantissimo|molto|moltissimo|un sacco)|(?:fatto|che) (?:una )?(?:brutta )?figuraccia|(?:mi (?:ha|hanno) |sono stat[ao] )pres[oa] in giro|mi viene da piangere|ho il morale|non (?:mi riconosce|mi cerca|mi chiama|mi ascolta|mi capisce|mi aiuta) (?:piu|mai)\b(?! (?:il |la |l'|lo |i |le |al |alla |sul |sulla |con |per |nemmeno (?:il |la |l')))|nessuno mi (?:aiuta|ascolta|capisce|cerca|chiama)\b|(?:faccio (?:sempre )?tutto io|tocca sempre a me|sono sempre io)\b|non ho (?:piu |nessuna |mai )?voglia di (?:niente|nulla|uscire(?! (?:a|per|con|di)\b)|parlare(?! (?:di|del|della)\b)|vedere (?:nessuno|gente|gli amici|i miei|le mie))\b|mi sento (?:uno?\b|una\b|in colpa|stupid|inutil|persa?o?\b|sol[ao]\b|vuot|umiliat|tradit|sbagliat|male per|a pezzi|trist|giu\b|pure|cosi)|"
    r"mi manca(?:no)?(?: (?:tanto|molto|da morire|davvero|mi[ao]\b(?! (?:firm|document|codice))|lui|lei|casa mia|quando|parlar)|\s*(?:[.,!;]|$|e\b|ma\b))|mi vergogno|mi sento in colpa|"
    r"ho (?:tanta |troppa |molta |una gran |un sacco di )?(?:paura (?:di (?:non|restare|perder|fallir|sbagliar|dirglielo|parlar)|che (?:mi lasci|non))|vergogna|l'ansia|ansia (?:per|da)|rabbia)|"
    r"sono (?:molto |troppo |cosi |proprio |davvero |un po' |veramente |tanto )?(?:triste|a pezzi|(?:stuf|avvilit|demoralizzat|scoraggiat|amareggiat|mortificat|sconfortat|abbattut|frustrat|umiliat)[ao]\b|esaurit[ao]\b|distrutt[ao]\b|delus[ao]\b|spaventat[ao]\b|una frana|un fallit\w|un fallimento|un disastro|un idiota|una? stupid\w|disperat[ao]\b|in crisi|un peso|esaust[ao]\b|sfinit[ao]\b|stremat[ao]\b|stanchissim[ao]\b|stanc[ao] (?:mort[ao]|di tutto|da morire)\b|sempre (?:stanc|esaust)[ao]\b|al limite\b(?! (?:del|dell|della|di))|svuotat[ao]\b)|"
    r"non (?:ho|trovo|mi resta|mi rimane|mi prendo) (?:mai |piu |nemmeno |neanche |neppure )*(?:un (?:momento|minuto|attimo|secondo|pomeriggio|giorno)|tempo|spazio) per me\b|(?:fatto|faccio) (?:mai |piu )?(?:una cosa|qualcosa|niente|nulla) (?:solo )?per me\b|"
    r"non riesco (?:piu )?a (?:smettere di (?:pensar|piangere)|perdonar|dirglielo)|continuo a pensar|non ce la faccio piu|non ne posso piu|(?:sto|stavo|ho) (?:piangendo|pianto)|piango\b|"
    r"(?:ho|abbiamo) litigato|non ci parliamo|non mi parla|mi ha(?:nno)? (?:lasciat[ao]\b(?! (?:un|il|la|le|i|gli|detto|a piedi|solo))|mollat[ao]\b(?! (?:il|in|un|la|al))|tradit|umiliat|esclus[ao]\b(?! dal)|ferit[ao]\b(?! (?:al|alla|con)))|ho perso (?:il lavoro|mi[ao] (?:padre|madre|nonn|figli|marit|mogli|fratell|sorell))|"
    r"(?:e|sono) (?:mort[ao]|mancat[ao]|venut[ao] a mancare) (?:il mio|la mia|mi[ao] |ieri|stamattina|stanotte|da poco)|mi hanno bocciat[ao]\b(?! (?:il|la|l'|un|una|le|i)\b)|bocciat[ao] (?:di nuovo|ancora|per la (?:seconda|terza|quarta)))")
_LO_FA_FARE = re.compile(r"^\W*(?:(?:ciao|jack|mi|puoi|potresti|per favore)[ ,]+){0,3}(?:scriv|traduc|corregg|riassum|mand|rispond|riscriv|prepar|cerc|apr|imposta|metti|ricord|calcol)\w*")


def anche_come_sta(messaggio: str) -> str:
    """Una nota per chi, oltre a chiedere, dice come si sente: la prima frase e' per lui. '' se non lo dice."""
    if not isinstance(messaggio, str) or len(messaggio) > 1200:
        return ""
    t = _liscio(messaggio)
    if not _SI_SENTE.search(t) or _LO_FA_FARE.search(t) or _RACCONTA.search(t) or re.search(r"\b(?:chi (?:chiamo|avviso)|vomit\w+|febbre|brividi|dolor\w+)\b", t):
        return ""
    return ("\n\n[Nota dell'app, da seguire senza citarla: qui dice anche come si sente. La prima frase, semplice e con parole tue, riconosce quello che gli e' successo (mai «capisco come ti senti», "
            "niente prediche); poi la risposta, o una o due cose concrete da fare. Parla sempre a lui: ti, tuo.]")


# Chi racconta che non ce la fa piu' e non chiede niente: con la forma della chiacchiera («da 1 a 3 frasi, niente consigli») arrivavano due righe e una domanda, e nessun aiuto.
FORMA_RACCONTO = ("\n\n[COME SCRIVERE LA RISPOSTA (nota dell'app: seguila senza citarla). Da 4 a 6 frasi, come a un amico, senza titoli, elenchi, grassetti o prediche: prima che cosa hai capito di quello che vive, "
                  "coi particolari che ha raccontato lui; poi una cosa sola, piccola e possibile con la vita che fa, da provare oggi o questa settimana, detta con precisione (quando, quanto dura), come proposta e non come ordine; "
                  "in fondo una domanda vera su quello che gli pesa o gli manca di piu'. Se si sente in colpa o sbagliato per una cosa che non e' una colpa, diglielo chiaro. Se e' davanti a una scelta, non scegliere tu: che cosa lo frena, "
                  "che cosa vuole, con chi parlarne. Se dura da mesi o non dorme, di' anche che parlarne col medico di famiglia e' una cosa normale. Se invece e' una cosa bella, 2 o 3 frasi contente e basta. Niente diagnosi.]")


_CI_SONO = re.compile(r"\b(?:112|118|911|988|999|116 ?123|3114)\b|02[ .]?2327[ .]?2327|findahelpline|\b19696\b")
def _in_italiano(risposta: str, chiesto: str, prefs: dict) -> bool:
    """In che lingua si danno i numeri: quella scelta da lui, se no quella in cui scrive. Nel dubbio italiano."""
    scelta = str((prefs or {}).get("lingua") or "")
    return scelta == "it" if scelta else not (voce.lingua_certa(chiesto) or voce.lingua_certa(risposta))


_E_IL_BAMBINO = re.compile(r"(?i)\bscuoter(?:lo|la|e il (?:bambino|bimbo|neonato)|e la (?:bambina|bimba))\b")


def _con_chi_protegge(risposta: str, prefs: dict, chiesto: str) -> str:
    """Chi subisce violenza deve leggere sempre il 112 e il 1522."""
    if _E_IL_BAMBINO.search(chiesto or ""):   # «piange da un'ora, mi viene da scuoterlo»: serve qualcuno che dia il cambio, non il numero antiviolenza
        return risposta
    if _numeri(prefs) != _IN_ITALIA:
        return coi_numeri(risposta, PERICOLO, prefs, chiesto)
    c112, c1522 = "112" in risposta, "1522" in risposta
    if c112 and c1522:
        return risposta
    if not _in_italiano(risposta, chiesto, prefs):
        return risposta.rstrip() + "\n\n" + " ".join(filter(None, ("" if c112 else "If you are in danger right now, call 112.", "" if c1522 else "The 1522 helpline is free, day and night, also by chat on 1522.eu.")))
    return risposta.rstrip() + "\n\n" + " ".join(filter(None, ("" if c112 else "Se sei in pericolo adesso, chiama il 112.", "" if c1522 else "Il 1522 risponde gratis, di giorno e di notte, anche in chat su 1522.eu: ti ascoltano e ti dicono dove puoi andare.")))


def coi_numeri(risposta: str, caso: str, prefs: dict, chiesto: str = "") -> str:
    """A chi potrebbe farsi del male i numeri si danno sempre: se l'AI non li ha scritti, li mette l'app. Negli altri casi solo se e' stata l'AI a chiedergli se
    pensa di farsi del male: vuol dire che l'ha capito lei."""
    if caso == VIOLENZA and isinstance(risposta, str):
        return _con_chi_protegge(risposta, prefs, chiesto)
    if not isinstance(risposta, str) or _CI_SONO.search(risposta) or not (caso == PERICOLO or caso in (GIU, SOLO, FORSE) and _CHIESTO_A_LUI.search(campi._piatto(risposta))):
        return risposta
    qui = _numeri(prefs) == _IN_ITALIA
    suoi = (paesi.DETTAGLI.get(str((prefs or {}).get("paese") or "").upper()) or {}).get("numeri", "")
    if not _in_italiano(risposta, chiesto, prefs):
        return risposta.rstrip() + ("\n\nIf you are in danger right now, call 112. To talk to someone, day or night: Telefono Amico, 02 2327 2327 (in Italian), or findahelpline.com" if qui else
                                    "\n\nIf you are in danger right now, call your local emergency number (112 in Europe). To talk to someone near you: findahelpline.com")
    if not qui:
        return risposta.rstrip() + (f"\n\nSe senti di essere in pericolo adesso, chiama subito i soccorsi. I numeri dove vivi: {suoi}." if suoi else
                                    "\n\nSe senti di essere in pericolo adesso, chiama subito il numero di emergenza del posto in cui sei.") + " Per parlare con una persona: findahelpline.com"
    return (risposta.rstrip() + "\n\nSe senti di essere in pericolo adesso, chiama il 112. E se vuoi parlare con una persona, di giorno e di notte, Telefono Amico risponde "
            "allo 02 2327 2327.")
