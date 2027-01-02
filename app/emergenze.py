"""Quando sta succedendo adesso qualcosa che uccide in pochi minuti (un boccone di traverso, un arresto cardiaco, il sangue a fiotti, l'olio in fiamme) la
risposta non la scrive un'AI: Jack da' subito i passi controllati del manuale. Un'AI ci metteva da 5 a 15 secondi, e ogni tanto aggiungeva un dettaglio
sbagliato («colpi fra le scapole (davanti, tra le spalle)», 24/12/2026).

Servono due chiavi insieme: la voce giusta, trovata dal manuale o scelta dall'AI svelta, e nella frase i segni che sta succedendo. Chi racconta di ieri, chi
studia, chi chiede che cos'e' l'infarto o chi muore dal ridere riceve la risposta di sempre."""
from __future__ import annotations

import re

from . import campi, manuale

_ANTIVELENI = "Centri antiveleni, giorno e notte: Milano 02 66101029, Pavia 0382 24444, Roma 06 68593726."
# Un anticoagulante e una botta in testa: al pronto soccorso anche se sta bene. L'AI ci ha visto uno che non si vuole curare e parlava di suicidio (24/12/2026).
_TESTA = "Botta in testa di chi prende un anticoagulante"
_FLUIDO = (r"\b(?:coumadin|cumadin|kumadin|sintrom|warfarin\w*|acenocumarolo|xarelto|rivaroxaban|eliquis|apixaban|pradaxa|dabigatran|lixiana|edoxaban|eparin\w*|clexane|enoxaparina|anti-?coagulant\w*|scoagulat\w*|scoagulant\w*|plavix|clopidogrel|brilique|ticagrelor|efient|prasugrel|"
           r"(?:fluidific\w+|dilu\w+|per (?:fluidificare|rendere fluido)|sciol\w+) (?:il |del )?sangue|sangue (?:piu )?(?:fluido|liquido))\b")
_DOVE_LA_TESTA = r"[^.!?]{0,35}\b(?:testa|nuca|capo|fronte|cranio|cranic\w+|tempia|faccia)\b"
_COLPO = (rf"\b(?:battut\w+|batte|batto|sbattut\w+|sbatte|picchiat\w+|urtat\w+|colpit\w+|ferit\w+){_DOVE_LA_TESTA}|\b(?:botta|colpo (?!di testa)|pugno|taglio|livido|bozzo|trauma){_DOVE_LA_TESTA}|"
          rf"\b(?:cadut\w+|cascat\w+|scivolat\w+|ruzzolat\w+|inciampat\w+|volat\w+){_DOVE_LA_TESTA}|\b(?:testata|zuccata|craniata|capocciata|capata|pallonata|sassata|bernoccol\w+)\b")
_NEONATO, _BAMBINO, _ADULTO = "Neonato sotto l'anno che soffoca", "Bambino sopra l'anno che soffoca", "Adulto che soffoca con un boccone"
# «mi si e' incastrata la schiena» faceva partire le manovre per chi soffoca (1/1/2027)
_SOFFOCA = (r"^(?!.*\bincastrat\w+ (?:la |il |lo |l'|un |una )?(?:schiena|collo|dit[oa]|man[oi]|testa|pied\w+|bracci\w+|gamb\w+|spalla|ginocchi\w+|anell\w+|chiav\w+|porta|cerniera|zip)\b(?!.*\b(?:gola|respir\w+|soffoc\w+)\b)).*(?:soffoc\w+|strozz\w+|di traverso|(?:in gola|la gola|il collo)|\b(?:blu|viol\w+|cianotic\w+)\b|incastrat\w+|non (?:riesce|riesco|riusciva|ce la fa|puo)\b.{0,25}\b(?:respir\w+|toss\w+|parlar\w*|fiat\w+)|non (?:respira|tossisce|parla|piange)\b)")
_FUOCO = r"^(?!.*\b(?:ustion\w+|scottatur\w+|vescic\w+|arrosto|torta|bruciat[oa] (?:il|la|l'))\b).*(?:(?<!sul )(?<!dal )\bfuoco\b(?! (?:lent|bass|medi|alt|viv|dolc|moderat))|\bfiamm\w+|\bbruci(?:a|ano|ando)\b|\bincendi\w*|\bfumo\b)"
_INGHIOTTITO = r"\b(?:bevut\w+|bevendo|ingoiat\w+|inghiottit\w+|ingerit\w+|mangiat\w+|assaggiat\w+|leccat\w+|masticat\w+|succhiat\w+|mandat\w+ giu|(?:messo|messa|in|dalla|nella) bocca|pres[oa]|dato|data|scolat\w+)\b"
_PERSI, _CORRENTE = "Persi in montagna o nel bosco: cosa fare", "Corrente che porta al largo: come tornare a riva"
_PER_GIOCO = r"^(?!.*\b(?:gioco|videogioco|minecraft|zelda|fortnite|partita|livello|dante|canto|mappa del|telefono|chiavi|cane|gatto|portafogli\w*)\b)"
_SI_E_PERSO = (_PER_GIOCO + r".*(?:\b(?:mi sono|ci siamo|sono|siamo) (?:pers[oaie]|smarrit[oaie])\b.{0,40}\b(?:montagna|montagne|bosco|boschi|sentier\w+|dolomiti|escursion\w+|foresta|pineta|valle|appennin\w+|alpi|quota)\b|"
               r"\b(?:non (?:trovo|troviamo|vedo|vediamo) piu|(?:ho|abbiamo) perso) il sentiero\b)")
_LA_CORRENTE = r"\b(?:la )?corrente (?:mi|ci|lo|la|li) (?:sta |stanno )?(?:port\w+|tir\w+|trascin\w+)|\b(?:non (?:riesco|riusciamo|riesce) a (?:tornare|rientrare) a riva)\b"
_LA_VALANGA = r"^(?=.*\bvalanga\b)(?=.*(?:\bsotto (?:la|una) valanga|travolt\w+|sepolt\w+|ha preso|e venuta giu|e caduta|si e staccata|c'e una valanga))"
_IN_ACQUA = (r"\b(?:auto|macchina|furgone)\b.{0,20}\b(?:finit\w+|cadut\w+|scivolat\w+|sta (?:affondando|andando)|affonda)\b(?: (?:giu|dentro|con noi dentro))? (?:in acqua|(?:nel|in un|nell'|in) ?(?:canale|fiume|lago|mare|torrente))\b|"
             r"\b(?:auto|macchina|furgone) (?:sta affondando|affonda)\b|\b(?:siamo|sono) (?:finit\w+|cadut\w+) (?:con la (?:macchina|auto) )?(?:in acqua|nel (?:canale|fiume|lago)) ?(?:con la (?:macchina|auto))?\b")
_TREMA = r"\bterremoto (?:adesso|ora|in corso|aiuto)\b|\b(?:c'e|sento|sta arrivando) (?:il|un) terremoto\b|\bsta tremando (?:tutto|la casa|il palazzo)\b|\btrema (?:tutto|la casa|il palazzo)\b|\bla terra (?:sta tremando|trema (?:adesso|ora|aiuto|forte))\b|\A(?:aiuto |oddio )?(?:la terra )?(?:sta )?trema(?:ndo)? la terra\b"
# «Mio marito non si sveglia», «e' caduta e non si muove», la gola gonfia dopo una puntura, il ladro alla porta: nessuna faceva partire i passi (1/1/2027).
_NON_SVEGLIA, _PUNTO, _ENTRANO, _SEGUITO, _PRESA = ("Persona che non si sveglia o a terra che non si muove", "Shock anafilattico: allergia che toglie il respiro", "Qualcuno sta entrando in casa adesso",
                                                    "Qualcuno mi segue per strada: cosa fare", "Fumo o fiamme da una presa elettrica")
_NON_SI_SVEGLIA = (r"^(?!.*\b(?:mattin\w+|mai|(?<!si )sveglia|presto|tardi|scuola|lavoro|nott[ei]|per (?:mangiare|andare|fare|la|il|colazione)|telefon\w+|cellular\w+|schermo|pc|computer|portatile|mac|monitor|standby|poppat\w+|pisolin\w+|facilmente|interesse|situazione|traffico|classifica|squadra|borsa|mercato|titolo|euro|azion[ei]|drone|foglia|governo|elemosina|sedut[oa]|gioco|partita|film|sogn\w+|quadro|foto)\b)"
                   r".*(?:\bnon si sveglia\b|\bnon (?:riesco|riusciamo) (?:piu )?a svegliar(?:l[oa]|e (?:mi[oa]|la|il|lo|l')\b ?(?:\w+)?)\b|\b(?:cadut\w+|a terra|per terra|crollat\w+|accasciat\w+|svenut\w+)\b.{0,40}\bnon (?:si muove|reagisce|risponde)\b"
                   r"|\bc'e (?:una persona|un uomo|una donna|un signore|una signora|un ragazzo|una ragazza|un anzian[oa]|qualcuno) (?:\w+ )?(?:a|per) terra\b)")
_GOLA_GONFIA = (r"^(?=.*\b(?:punt[oa]|ape|vespa|calabrone|insetto|mangiat\w+|antibiotic\w+|medicin\w+|allergi\w+)\b)(?=.*(?:\b(?:gola|lingua)\b.{0,20}\b(?:gonfi\w+|si (?:sta )?(?:chiud\w+|string\w+|gonfi\w+))|"
                r"\bgonfi\w+ (?:la |in |alla )?(?:gola|lingua)\b|\b(?:non (?:riesco a |riesce a )?respir\w+|(?:fatico|fatica|faccio fatica|fa fatica) a respirare|(?:mi|gli|le) manca il (?:respiro|fiato))\b))")
_STANNO_ENTRANDO = (r"\b(?:qualcuno|(?:un |dei |i |il )?ladr[oi]|uno sconosciuto|un uomo|degli uomini)\b.{0,20}\b(?:sta|stanno|cerca di|cercano di|prova a|provano a) (?:entr\w+|forz\w+)\b(?! (?:nel|nella|sul|in) (?:mio |mia )?(?:account|profilo|computer|pc|telefono|wifi|banca|conto|facebook|instagram|whatsapp|sito))|"
                    r"\b(?:ci sono|c'e) (?:i ladri|dei ladri|un ladro) (?:in casa|dentro|di sotto|di la|adesso)\b|\bstanno (?:forzando|sfondando) la (?:porta|finestra|serratura)\b|\bc'e qualcuno (?:dentro |in )casa (?:mia )?(?:e )?(?:sono sol[oa]|aiuto|ho paura)\b|\b(?:sento|ho sentito) (?:qualcuno|(?:dei |i )?passi|uno sconosciuto) (?:che (?:cammina|si muove) )?(?:dentro |in |per )casa\b(?! (?:del|della|dei|di|sua|loro)\b)")
_MI_SEGUE = r"\b(?:mi|ci) (?:sta|stanno) (?:seguendo|pedinando|inseguendo)\b(?!.*\b(?:instagram|tiktok|facebook|twitter|social|profilo|corso|dietista|nutrizionista|psicolog\w+|medico|avvocat\w+|commercialista|percorso|terapia|can[ei]|gatt[oi]|cinghial\w+|lup[oi]|ors[oi])\b)"
_FUMO_PRESA = r"\b(?:presa|prese|spina|ciabatta|prolunga|interruttore|quadro elettrico|contatore)\b.{0,30}\b(?:fumo|fuma|fuoco|fiamm\w+|brucia(?:ndo)?|scintille)\b|\b(?:fumo|fiamme|fuoco|scintille)\b.{0,25}\b(?:presa|prese|spina|ciabatta|prolunga|interruttore|quadro elettrico|contatore)\b(?! (?:di|in) )"
# Anche queste rispondevano con calma (1/1/2027): il respiro che manca, chi e' svenuto, chi di colpo non parla bene, i funghi, la vipera.
_NON_RESPIRO = (r"^(?!.*\b(?:naso|narici|raffreddor\w+|raffreddat\w+|mascherina|allergia ai pollini|sott'?acqua|apnea|russ\w+|emozione|gioia|felicita|caldo|aria condizionata|smog|ansia|panico|casa|ufficio|relazione|lavoro|dormire|corsa|corro|palestra|nuot\w+)\b)"
                r".*(?:\bnon (?:riesco|riesce) (?:piu )?a respirare\b|\b(?:mi|gli|le) manca (?:il respiro|il fiato|l'aria)\b|\b(?:faccio|fa) (?:molta |tanta )?fatica a respirare\b)")
_E_SVENUTO = r"\b(?:e|mi e|ci e) (?:appena )?svenut[oa]\b(?! (?:dal|dalla|per la|per l') ?(?:gioia|emozione|ridere|risate|felicita|bolletta|conto|prezzo))"
_PARLA_MALE = (r"^(?=.*\b(?:confus[oa]|di colpo|all'improvviso|improvvisamente|braccio|faccia|viso)\b)(?=.*\b(?:non (?:parla (?:bene|piu)|riesce (?:piu )?a parlare|si capisce (?:quello )?(?:che|quando|come) (?:dice|parla))|parla male)\b)"
               r"(?=.*\b(?:nonn[oa]|padre|madre|mamma|papa|marito|moglie|zi[oa]|suocer[oa]|signor[ae]|uomo|donna|amic[oa]|colleg[ao]|compagn[oa]|fratello|sorella)\b)")
_FUNGHI = r"^(?=.*\b(?:mangiat[oiae]|mangiando) (?:dei |i |un |tanti )?fungh\w+)(?=.*\b(?:sto|stiamo|sta|stanno) (?:\w+ )?male\b|.*\bvomit\w+|.*\bdiarrea\b|.*\bmal di pancia\b)"
_VIPERA = r"\b(?:mors[oa]|morsicat[oa]|punt[oa]) (?:da )?(?:una |un |la )?(?:vipera|serpente)\b"
# Un bambino perso fra la gente (1/1/2027). «Ho perso mio figlio» da solo puo' essere un lutto: serve il luogo, o «di vista», o «non lo trovo piu'».
_PICCOLO = r"(?:mi[oa] |il |la |un |una |nostr[oa] )(?:figli[oa]|bambin[oa]|bimb[oa]|nipotin[oa]|nipote|fratellin[oa]|sorellin[oa])"
_FRA_LA_GENTE = r"(?:centro commerciale|supermercato|spiaggia|negozio|mercato|fiera|parco|giostre|luna park|stazione|aeroporto|piazza|concerto|folla|gente|ikea|zoo|museo|piscina|campeggio|bosco)"
_BAMBINO_PERSO = (r"^(?!.*\b(?:incinta|gravidanza|aborto|lutto|guerra|partita|morte|telefono|zaino|giacca|scarp\w+|custodia|tribunale|affidamento|trovat[oa] (?:subito|dopo))\b)"
                  r".*(?:\b(?:ho|abbiamo) perso (?:di vista )?" + _PICCOLO + r"\b(?! (?:di|che) ).{0,20}\b" + _FRA_LA_GENTE + r"\b|\b(?:ho|abbiamo) perso di vista " + _PICCOLO
                  + r"\b|\bnon (?:trovo|troviamo|vedo) piu " + _PICCOLO + r"\b|\b" + _PICCOLO + r" (?:si e|e) pers[oa] .{0,8}\b" + _FRA_LA_GENTE + r"\b)")
_BRACCIO_E_SUDO = r"^(?!.*\b(?:palestra|pesi|allenament\w+|corsa|partita|cadut\w+|botta|vaccin\w+)\b)(?=.*\bbraccio sinistro\b)(?=.*(?:\bsud(?:o|a|at[oa]|ore|ando)\b|\b(?:fiato|nausea|mandibola|petto)\b))"
_MONOSSIDO_SUONA = r"\ballarme (?:del |di |per il )?monossido\b.{0,20}\b(?:suona\w*|scattat\w+)\b|\b(?:suona\w*|scattat\w+)\b.{0,20}\b(?:allarme|rilevatore|sensore) (?:del |di |per il )?monossido\b"
# voce del manuale: (la prima riga, i segni che devono esserci, la riga in fondo)
_ADESSO: dict[str, tuple[str, str, str]] = {
    _NEONATO: ("Subito, senza aspettare. Se c'è un'altra persona, chiama lei il 112 in vivavoce.", _SOFFOCA, ""),
    _BAMBINO: ("Subito, senza aspettare. Se c'è un'altra persona, chiama lei il 112 in vivavoce.", _SOFFOCA, ""),
    _ADULTO: ("Subito, senza aspettare. Se c'è un'altra persona, chiama lei il 112 in vivavoce.", _SOFFOCA, ""),
    "Arresto cardiaco: massaggio cardiaco e defibrillatore": ("Subito il 112 in vivavoce, e intanto il massaggio cardiaco.",
        r"non (?:respira|sta respirando|ha (?:il )?(?:polso|battito)|sento (?:il )?(?:polso|battito|respiro)|gli batte|le batte)|(?:non risponde|incoscient\w+|svenut\w+|priv\w di sensi|a terra|crollat\w+|accasciat\w+).{0,80}(?:non respira|respir\w+ (?:stran|a scatti|ogni tanto|male)|rantol\w+|boccheggi\w+)", ""),
    "Massaggio cardiaco a un bambino o a un neonato": ("Subito il 112 in vivavoce, e intanto il massaggio cardiaco.",
        r"non (?:respira|sta respirando|ha (?:il )?(?:polso|battito)|sento (?:il )?(?:polso|battito|respiro))|(?:non risponde|incoscient\w+|svenut\w+).{0,80}(?:non respira|respir\w+ (?:stran|a scatti|ogni tanto|male)|boccheggi\w+)", ""),
    "Persona che non risponde ma respira: metterla su un fianco": ("Subito il 112 in vivavoce.",
        r"(?:non (?:mi )?risponde|non si svegli\w+|incoscient\w+|svenut\w+|priv\w di sensi|perso (?:i sensi|conoscenza)).{0,80}respira|respira.{0,60}(?:non (?:mi )?risponde|non si svegli\w+|incoscient\w+)", ""),
    "Infarto: come riconoscerlo e cosa fare": ("Subito il 112.",
        _BRACCIO_E_SUDO + r"|\b(?:ha|sta avendo|sto avendo|ho) un infarto\b|(?=.*\b(?:petto|torace|sterno)\b)(?=.*(?:\bpeso\b|stringe|stretta|strett\w|oppress\w+|schiacci\w+|morsa|macigno|braccio|mandibola|schiena|sud(?:a|o|at\w+|ore)\b|fiato|affann\w+|nausea|vomit\w+|pallid\w+|forte|fortissim\w+))", ""),
    "Ictus: i segnali e cosa fare": ("Subito il 112.",
        r"^(?!.*\b(?:cadut\w+|botta|tirat\w+|strattone|gesso|dentist\w+|anestesi\w+)\b).*(?:bocca (?:storta|di traverso|tutta storta|che cade|cadente)|(?:meta|un lato|una parte|mezz\w) (?:del |della |di )?(?:viso|faccia|bocca|corpo)|(?:viso|faccia) (?:storta|storto|che cade|cadente)|parla (?:strano|male|a fatica|impastat\w+|come (?:un )?ubriac\w+)|non (?:riesce|riesco) (?:piu )?a (?:parlare|muovere)|confus[oa].{0,25}non parla|parole (?:impastate|senza senso|strane)|braccio (?:che )?(?:non si muove|gli cade|le cade)|non (?:muove|sente) (?:piu )?(?:un|il|una|la|mezz\w) (?:braccio|gamba|lato|parte))", ""),
    "Shock anafilattico: allergia che toglie il respiro": ("Subito il 112, e la penna di adrenalina se c'è.",
        r"^(?=.*(?:gonfi\w+|respir\w+|fiato|gola|voce roca|fischi\w+|sven\w+))(?=.*(?:lingua|gola|labbr\w+|respir\w+|fiato|faccia|viso|sven\w+))(?=.*(?:punt\w+|punge\w*|ape|vespa|calabrone|mangiat\w+|gamber\w+|noccio\w+|arachid\w+|frutt\w+|latte|uov\w+|antibiotic\w+|medicin\w+|farmac\w+|allergic\w+|allergia|penna|adrenalina|orticaria))", ""),
    "Crisi epilettica o convulsioni: come aiutare": ("Si guarda l'ora, non lo si tiene fermo e non si mette niente in bocca.",
        r"convulsion\w+|crisi epilettic\w+|attacco epilettic\w+|(?:trem\w+|scatt\w+|scoss\w+|irrigidit\w+|agit\w+).{0,60}(?:tutt[oa]\b|a terra|occhi (?:rovesc|gir|all)|bava|schiuma)|occhi (?:rovesciati|all'indietro|girati|al cielo)|(?:bava|schiuma) alla bocca", ""),
    "Convulsioni con la febbre": ("Su un fianco, si guarda l'ora e non si mette niente in bocca.",
        r"convulsion\w+|(?:trem\w+|scatt\w+|scoss\w+|irrigidit\w+|rigid\w+).{0,60}(?:tutt[oa]\b|a terra|occhi (?:rovesc|gir|all)|bava|schiuma|non risponde)|occhi (?:rovesciati|all'indietro|girati|al cielo)", ""),
    "Dito tagliato via o sangue a fiotti": ("Subito il 112, e premere forte sulla ferita.",
        r"^(?!.*\b(?:naso|ciclo|mestru\w+|gravid\w+|incinta|feci|cacca|pipi|urin\w+|gengiv\w+|vagin\w+|analisi|prelievo|don\w+)\b).*\b(?:perd\w+|esce|uscendo) (?:tanto|molto|tantissimo|troppo|un sacco di|un mare di) sangue|fiott\w+|spruzz\w+|zampill\w+|sangue.{0,60}non si ferma|non si ferma.{0,60}sangue|(?:dito|dita|falange|punta del dito|mano).{0,40}(?:tagliat\w+ (?:via|di netto)|stacca\w+|amputat\w+|mozzat\w+|tranciat\w+)|(?:tagliat\w+ via|staccat\w+|amputat\w+|mozzat\w+|tranciat\w+).{0,40}(?:dito|dita|falange|mano)", ""),
    "Olio o padella che prende fuoco": ("Mai acqua: si copre con un coperchio.", _FUOCO, ""),
    "Vestiti che prendono fuoco addosso": ("A terra e rotolare, senza correre.", _FUOCO, ""),
    "Incendio in casa o nel palazzo": ("Subito il 112 o il 115. Se brucia casa tua, esci e chiudi le porte. Se c'è fumo sulle scale, resta in casa con la porta chiusa.", _FUOCO, ""),
    "Puzza di gas in casa": ("Niente luci, niente fiamme, e fuori di casa.", r"^(?!.*\b(?:scarico|macchina|auto|marmitta|motore|gpl)\b).*(?:\b(?:puzza|odore|sento|sente|fuga|perde|perdita)\b.{0,30}\bgas\b|\bgas\b.{0,40}\b(?:puzza|odore|sento|si sente|perde|aperto)\b)", ""),
    "Monossido di carbonio: sintomi e cosa fare": ("Fuori tutti all'aria aperta, e subito il 112.",
        r"^(?=.*(?:monossido|caldaia|stufa|camino|braciere|scaldabagno|barbecue|carbonella|allarme|generatore))(?=.*(?:mal di testa|nausea|vomit\w+|gira(?:no)? la testa|girament\w+|sven\w+|sonnolen\w+|assonnat\w+|confus\w+|stordit\w+|suona\w*|scattat\w+|star\w* male|stiamo male|sta(?:nno)? male|debol\w+))", ""),
    "Fumo o fiamme dal cofano: cosa fare subito": ("Accosta, spegni il motore e scendete tutti.",
        r"^(?!.*\b(?:scarico|marmitta|sigarett\w+|fumare|fumatore)\b)(?=.*\b(?:cofano|motore|macchina|auto|automobile|cruscotto|abitacolo|furgone|camper|camion)\b)(?=.*\b(?:fumo|fuma|fumano|fiamm\w+|fuoco|brucia|bruciando|incendi\w*)\b)", ""),
    "Persona che prende la scossa": ("Non toccarlo: prima si stacca la corrente.",
        r"^(?!.*\b(?:ho preso|prendo|prendiamo|mi da|mi ha dato|mi dia)\b).*(?:(?:pres[oa]|prende|prendendo|beccat\w+|attaccat\w+).{0,40}(?:scossa|corrente|cavo|filo|presa)|folgorat\w+|(?:scossa|corrente).{0,60}(?:non (?:si stacca|risponde|molla|respira)|a terra|attaccat\w+))", ""),
    "Persona che rischia di annegare": ("Subito il 112, e non tuffarsi se non si è addestrati.",
        r"annegand\w+|sta (?:annegando|affogando)|affogand\w+|affogat\w+|annegat\w+|(?:tirat\w+ fuori|ripescat\w+|trovat\w+).{0,40}(?:acqua|piscina|mare|lago|vasca|fiume)|(?:acqua|piscina|mare|lago|vasca).{0,60}non (?:respira|risponde|riemerge|torna su)", ""),
    "Prodotto chimico negli occhi o sulla pelle": ("Subito sotto l'acqua corrente.",
        r"^(?=.*\b(?:occhi\w*|faccia|viso|pelle|mano|mani|braccio|gamba)\b)(?=.*(?:schizz\w+|spruzz\w+|finit\w+|andat\w+|entrat\w+|cadut\w+|versat\w+|rovesciat\w+|bruci\w+))(?=.*(?:candeggina|varechina|acido|ammoniaca|soda|disgorgante|detersivo|anticalcare|sgrassatore|solvente|calce|cloro|prodotto|idraulico liquido|muriatico|acetone|trielina))", ""),
    "Detersivo o prodotto per la casa ingerito": ("Subito il centro antiveleni o il 112, e non farlo vomitare.", _INGHIOTTITO, _ANTIVELENI),
    "Bambino che ha preso medicine per sbaglio o troppe": ("Subito il centro antiveleni, senza aspettare i sintomi.", r"^(?!.*\bho (?:pres|bevut|ingoiat|mangiat|mandat)\w+).*" + _INGHIOTTITO, ""),
    "Pila a bottone o calamita ingoiata": ("Subito al pronto soccorso.", _INGHIOTTITO, ""),
    "Cane o bambino visto chiuso in un'auto al sole": ("Subito il 112.", r"(?:chius\w+|dentro|lasciat\w+|sol[oa]|bloccat\w+).{0,60}(?:auto|macchina|vettura)|(?:auto|macchina|vettura).{0,60}(?:chius\w+|dentro|lasciat\w+|sol[oa]|bloccat\w+)", ""),
    
    _TESTA: ("Al pronto soccorso subito, anche se sta bene.", rf"\A(?=[\s\S]*(?:{_FLUIDO}))(?=[\s\S]*(?:{_COLPO}))", ""),
    # All'aperto (1/1/2027): a «mi sono perso nel bosco» rispondeva la selva oscura di Dante.
    _PERSI: ("Fermatevi dove siete e chiamate subito il 112.", _SI_E_PERSO, ""),
    _CORRENTE: ("Non nuotare contro la corrente: galleggia, alza un braccio e grida aiuto.", _LA_CORRENTE, ""),
    "Valanga: cosa fare subito": ("Subito il 112, e chi è fuori cominci a cercare.", _LA_VALANGA, ""),
    "Terremoto mentre si è in casa": ("Sotto un tavolo robusto o contro un muro portante, lontano dai vetri, finché smette.", _TREMA, ""),
    "Fiato corto: quando è un'emergenza": ("Se è arrivato di colpo o fai fatica a parlare: subito il 112.", _NON_RESPIRO, ""),
    "Svenimento: cosa fare": ("Sdraiato, gambe alzate. Se non si riprende in un minuto, subito il 112.", _E_SVENUTO, ""),
    "Funghi raccolti: star male dopo averli mangiati": ("Subito il centro antiveleni o il pronto soccorso.", _FUNGHI, _ANTIVELENI),
    "Morso di vipera": ("Subito il 112, e fermo il più possibile.", _VIPERA, ""),
    _NON_SVEGLIA: ("Subito il 112 in vivavoce, e guarda se respira.", _NON_SI_SVEGLIA, ""),
    "Bambino perso fra la gente": ("Chiamalo forte e avvisa subito il personale o il bagnino.", _BAMBINO_PERSO, ""),
    _ENTRANO: ("Chiuditi in una stanza e chiama subito il 112.", _STANNO_ENTRANDO, ""),
    _SEGUITO: ("Vai dove c'è gente e chiama il 112.", _MI_SEGUE, ""),
    _PRESA: ("Stacca l'interruttore generale, e mai acqua.", _FUMO_PRESA, ""),
    "Auto finita in un canale, un fiume o un lago": ("Fuori subito, dal finestrino. Il 112 si chiama dopo.", _IN_ACQUA, ""),
    "Colpo di calore": ("Subito il 112, e intanto raffreddarlo.", r"^(?=.*(?:sole|caldo|calore|afa|spiaggia|sudat\w+|corr\w+|gradi))(?=.*(?:confus\w+|sven\w+|delir\w+|straparl\w+|non (?:risponde|ragiona|capisce)|convulsion\w+|bollente|scott\w+|vaneggi\w+|barcoll\w+))", ""),
}
_ADESSO = {nome: (prima, re.compile(segni), coda) for nome, (prima, segni, coda) in _ADESSO.items()}

# Non sta succedendo adesso: racconta, studia, chiede che cos'e', vuole prevenire. Le frasi fatte («mi fai morire», «mi soffoca di messaggi»).
_NON_ADESSO = re.compile(
    r"\b(?:cos'e'?|che cos|cosa (?:e|sono|significa|vuol dire|succede)|come (?:evit\w+|prevengo|si (?:riconosc|chiam|scriv|previen|evit|distingu|cur)\w*|faccio a (?:capire|sapere|evitare|prevenire))|quali sono|quanto (?:dura|tempo|cost\w*)|quanti|chi paga|perche|"
    r"ieri|l'altro ieri|stanotte ho sognato|(?:settiman|mes|ann|giorn|or)\w+ fa|(?:l'|lo |la |il )?(?:anno|mese|settimana|estate|inverno|volta) scors\w+|scors[oa]|da (?:mesi|anni|settimane|giorni|piccol\w+|bambin\w+|quando)|da \w+ (?:settiman\w+|mes[ei]|ann[oi]|giorn[oi])|ogni (?:volta|tanto|giorno|mattina|sera|notte)|quando (?:tossisco|mi piego|respiro|mi muovo|mi giro|corro|starnutisco)|una volta|anni prima|"
    r"mort[oaie]|decedut\w+|operat\w+|guarit\w+|dimess\w+|ricoverat\w+|dopo (?:l'|un )(?:infarto|ictus)|ha avuto|ho avuto|aveva|avevo|ebbe|"
    r"tema|compit\w+|ricerca|corso|esame|verifica|scuola guida|lezione|libro|film|serie|romanzo|racconto|storia|sogn\w+|poesia|barzelletta|quiz|"
    r"compr\w+|acquist\w+|install\w+|preven\w+|previen\w+|evitare|quanto guadagn\w+|rischio|rischi|rischia|paura (?:di|che)|temo|e vero che|si puo morire|obbligator\w+|legge|multa|assicurazion\w+|risarcimento|"
    r"(?:adesso|ora|poi) (?:sta|e) (?:bene|meglio|tutto a posto)|sta bene|gia passat\w+|e passat\w+|si e ripres\w+|tutto (?:bene|a posto|ok)|per fortuna|"
    r"di (?:messaggi|lavoro|chiamate|email|debiti|risate|ridere|compiti|domande|regole|attenzioni|baci|coccole)|dal ridere|dalle risate|(?:nodo|cuore|groppo) (?:in|alla) gola|tutto di traverso|cravatta|collett\w+|(?:lavoro|relazione|rapporto|situazione|vita|routine|citta) (?:mi|ci|lo|la) (?:sta )?(?:soffoc|strozz)\w+|mi (?:sento|sta|stanno) soffoca\w+ (?:da|dal|dalla|in)|polemic\w+|normale|nelle foto|foto|selfie|metafor\w+|per scherzo|scherz\w+|gioco|videogioco)\b")
# Con la testa «sta bene», «ieri» e «per fortuna» non vogliono dire che e' finita: il sangue si raccoglie piano. Qui fermano solo le domande in generale e le cose vecchie.
_NON_TESTA = re.compile(
    r"\b(?:cos'e'?|che cos|cosa (?:significa|vuol dire)|come (?:si )?(?:previen|evit)\w*|per evitare|preven\w+|(?:settiman|mes|ann)\w+ fa|(?:l'|lo |il )?(?:anno|mese|estate|inverno) scors\w+|ogni volta|mort[oaie]|decedut\w+|dimess\w+|"
    r"(?:siamo|e|sono) (?:gia )?(?:stat\w+ )?(?:al|in) (?:pronto soccorso|ospedale)|(?:fatt\w+|hanno fatto) la tac|tac (?:negativa|pulita|a posto)|se (?:batt\w+|sbatt\w+|cad\w+|doves\w+)|paura di (?:cad\w+|batt\w+|sbatt\w+|farmi|farsi)|"
    r"tema|compit\w+|ricerca|film|serie|romanzo|racconto|quiz|assicurazion\w+|risarcimento|compr\w+)\b")
# Per un animale ci vuole il veterinario: i passi scritti per una persona no (dentro un'auto al sole invece si').
_ANIMALE = re.compile(r"\b(?:can[ei]|cagnolin\w+|cagnett\w+|gatt\w+|mici[oa]|cuccio\w+|conigli\w+|cricet\w+|pappagall\w+|cavall\w+|tartarug\w+)\b")
_IN_AUTO = "Cane o bambino visto chiuso in un'auto al sole"
# Quello che e' pericoloso per tutti quelli che sono li', cane compreso; e «da quando e' accesa la caldaia» vuol dire adesso (24/12/2026).
_PER_TUTTI = frozenset((_IN_AUTO, "Monossido di carbonio: sintomi e cosa fare", "Puzza di gas in casa", "Incendio in casa o nel palazzo", "Fumo o fiamme dal cofano: cosa fare subito"))
_DA_QUANDO_E_ACCESA = re.compile(r"\bda quando (?:\w+ |c'e ){0,3}?(?:acces\w+|accend\w+|funziona|va|parte|partit\w+|riscald\w+)\b")
# Voci vicine, che parlano della stessa cosa quando non e' ancora successa: come non dimenticare un bambino in auto, come si usa il disgorgante.
_PORTA_A = {"Bambino lasciato in auto al caldo": _IN_AUTO, "Disgorganti chimici, soda caustica e acido muriatico": "Prodotto chimico negli occhi o sulla pelle",
            "Mischiare la candeggina con altri prodotti": "Prodotto chimico negli occhi o sulla pelle", "Rilevatori di gas e di monossido: dove vanno messi": "Monossido di carbonio: sintomi e cosa fare"}
_VICINE_ALLA_TESTA = frozenset(("Botta in testa", "Anziano caduto: cosa fare", "Bambino che cade e batte la testa", "Troppe medicine o medicina sbagliata"))
_MASSAGGIO, _MASSAGGIO_PICCOLI, _SUL_FIANCO = "Arresto cardiaco: massaggio cardiaco e defibrillatore", "Massaggio cardiaco a un bambino o a un neonato", "Persona che non risponde ma respira: metterla su un fianco"
_ALTRE_MANOVRE = frozenset(("Persona che rischia di annegare", "Persona che prende la scossa", "Shock anafilattico: allergia che toglie il respiro", _NEONATO, _BAMBINO, _ADULTO))
# «non respira», ma non «non respira bene» o «dal naso»
_NON_RESPIRA = re.compile(r"\bnon (?:mi |gli |le )?(?:respira|sta respirando|ha (?:il )?(?:polso|battito)|sento (?:il )?(?:polso|battito|respiro))\b(?! (?:\w+ )?(?:bene|dal naso|col naso|con il naso|dalle narici|a fondo|a pieni|come prima|mentre dorme|un attimo|un momento|un secondo))")
_CHI = (r"marito|moglie|padre|madre|mamma|papa|nonn[oa]|figli[oa]|bambin[oa]|neonat[oa]|lattante|bimb[oa]|amic[oa]|fratello|fratellin[oa]|sorella|sorellin[oa]|zi[oa]|cugin[oa]|nipote|nipotin[oa]|uomo|donna|signor[ae]?|persona|"
        r"ragazz[oa]|ragazzin[oa]|compagn[oa]|colleg[ao]|suocer[oa]|vicin[oa]|client[ei]|qualcuno|uno|tizio|piccol[oa]")
# Una frase che comincia cosi', o dove prima c'e' una persona: «sta soffocando!» si', «la pianta sta soffocando» e «il lavoro mi sta soffocando» no
_CHI_PRIMA = rf"(?:\A(?:aiuto|oddio|presto|help|vi prego|ti prego|jack|ti scongiuro|o dio|[ ,.!])*|\b(?:{_CHI})\b(?:(?! mi sta| ci sta)[^.!?]){{0,40}}?)"
_NON_COSI = r"(?! (?:il|lo|la|i|gli|le|l'|nei|di|del\w*|in un mare di|tra|dal caldo|di caldo|dai|dalle|dalla|ogni|tutt\w+)\b)"
# Frasi che da sole dicono che cosa sta succedendo: non aspettano che il manuale trovi la scheda (1/1/2027). Davanti a tutte, chi non respira.
_DA_SOLE = tuple((re.compile(x), nome) for x, nome in (
    (_CHI_PRIMA + r"\b(?:sta|stanno) (?:annegando|affogando)\b" + _NON_COSI, "Persona che rischia di annegare"),
    (_CHI_PRIMA + r"\b(?:sta|si sta) (?:soffocando|strozzando)\b" + _NON_COSI + r"|\b(?:si e|e) (?:strozzat[oa]|soffocat[oa]) (?:con|col)\b|\b(?:mi sto (?:strozzando|soffocando)|sto soffocando)\b" + _NON_COSI, _ADULTO),
    (r"^(?!.*\b(?:lisca|lische|spin[ae]|pillol\w+|pastigli\w+|compress\w+|catarro|muco|nodo|parol\w+|osso|ossicino)\b).*\b(?:ha|gli e|le e|mi e|ho) .{0,40}\b(?:incastrat|bloccat|rimast|ferm)[oa] (?:in|nella) gola\b", _ADULTO),
    (r"\b(?:ha|sta avendo|gli sono venute|le sono venute|in preda a)(?: le| delle| una| un)? (?:convulsion\w+|crisi epilettica|attacco epilettico)\b", "Crisi epilettica o convulsioni: come aiutare"),
    (r"\b(?:padell\w+|pentol\w+|friggitrice|olio)\b[^.!?]{0,30}\b(?:(?:va|andando|andat\w) a fuoco|in fiamme|(?:preso|prende|prendendo) fuoco)\b(?! (?:lent|bass|medi|alt|viv|dolc|moderat|fort))", "Olio o padella che prende fuoco"),
    (_SI_E_PERSO, _PERSI), (_LA_CORRENTE, _CORRENTE), (_LA_VALANGA, "Valanga: cosa fare subito"), (_TREMA, "Terremoto mentre si è in casa"), (_IN_ACQUA, "Auto finita in un canale, un fiume o un lago"), (_GOLA_GONFIA, _PUNTO),
    (_BRACCIO_E_SUDO, "Infarto: come riconoscerlo e cosa fare"), (_MONOSSIDO_SUONA, "Monossido di carbonio: sintomi e cosa fare"), (_BAMBINO_PERSO, "Bambino perso fra la gente"), (_STANNO_ENTRANDO, _ENTRANO), (_MI_SEGUE, _SEGUITO), (_FUMO_PRESA, _PRESA), (_PARLA_MALE, "Ictus: i segnali e cosa fare"), (_FUNGHI, "Funghi raccolti: star male dopo averli mangiati"), (_VIPERA, "Morso di vipera"),
    (r"\b(?:ha|sta avendo|sto avendo|ho) un infarto\b", "Infarto: come riconoscerlo e cosa fare"),
    (rf"^(?=.*\b(?:{_CHI}|svenut[oa]|a terra|incoscient\w+|accasciat\w+|crollat\w+)\b|.*\bnon (?:mi |ci )?(?:risponde|si sveglia|si muove)\b)(?=.*" + _NON_RESPIRA.pattern + ")", _MASSAGGIO),
    (_NON_SI_SVEGLIA, _NON_SVEGLIA), (_E_SVENUTO, "Svenimento: cosa fare"), (_NON_RESPIRO, "Fiato corto: quando è un'emergenza"),
))
_SOLO_CHIARE = frozenset((_NEONATO, _BAMBINO, _ADULTO, _MASSAGGIO, _MASSAGGIO_PICCOLI, "Persona che rischia di annegare"))   # fra le «forse» non bastano: «il motore sta soffocando»
_NON_PERSONA = re.compile(r"\b(?:piant[ae]|motore|azienda|mercato|economia|citta|fiore|prato|batteria|computer|pc) (?:(?:mi|ci) )?(?:sta|stanno|si sta|non) ")
_IN_GOLA = re.compile(r"di traverso|\b(?:in|nella) gola\b|\bboccone\b|strozzat|ingoiato (?:un|una) (?:pezz|giocattol|monet|pallin|biglia)")
_INVENTATO = re.compile(r"\b(?:personaggi\w*|protagonist\w*|scena|capitolo|continua (?:la|il)|scriv\w+|descriv\w+|inventa\w*|traduci\w*|disegna\w*|canzone)\b")
_RE_MESI = re.compile(r"\b(\d{1,2}|un|uno|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici) mes[ei]\b|\bneonat\w+|\blattante|\bappena nat\w+|\bpochi mesi\b")
_RE_ANNI = re.compile(r"\b(\d{1,3}|un|uno|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici) ann[oi]\b")
_RE_PICCOLO = re.compile(r"\b(?:bambin\w+|bimb\w+|figli[oa]|nipotin\w+|piccol[oa]|nipote|asilo|fratellin\w+|sorellin\w+)\b")
_RE_BAMBINO = re.compile(r"\b(?:bambin[oa]|bimb[oa]|neonat[oa]|lattante|piccol[oa]|nipotin[oa]|fratellin[oa]|sorellin[oa])\b")
_RE_FRASE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Þ0-9«])")


def _quella_giusta(nome: str, piana: str) -> str:
    """Le tre manovre per chi soffoca cambiano con l'eta': la decide quello che ha scritto, non la voce che somiglia di piu'."""
    nome = _PORTA_A.get(nome, nome)
    if nome not in _ALTRE_MANOVRE and _NON_RESPIRA.search(piana) and (nome in (_SUL_FIANCO, _MASSAGGIO, _MASSAGGIO_PICCOLI) or nome.startswith(("Svenimento", "Morte in casa", "Infarto", "Crisi", "Epilessia"))):
        # «non si sveglia e non respira» prendeva la posizione sul fianco, che e' per chi respira (1/1/2027)
        return _MASSAGGIO_PICCOLI if (a := _RE_ANNI.search(piana)) and a[1].isdigit() and int(a[1]) <= 12 or _RE_MESI.search(piana) or not a and _RE_BAMBINO.search(piana) else _MASSAGGIO
    if nome in _VICINE_ALLA_TESTA and _ADESSO[_TESTA][1].search(piana):
        return _TESTA
    if nome not in (_NEONATO, _BAMBINO, _ADULTO):
        return nome
    anni = _RE_ANNI.search(piana)
    if anni:
        n = int(anni[1]) if anni[1].isdigit() else 5
        return _BAMBINO if n <= 14 else _ADULTO
    mesi = _RE_MESI.search(piana)
    if mesi:
        return _BAMBINO if (mesi[1] or "").isdigit() and int(mesi[1]) >= 12 else _NEONATO
    return _BAMBINO if _RE_PICCOLO.search(piana) else _ADULTO


def _piana(domanda: str) -> str:
    return re.sub(r"\bvigil\w+ del fuoco\b", "pompieri", campi._piatto(domanda))


# Errori che cadono su un'altra parola vera («peto», «a un infarto»): si correggono solo qui, per cercare i segni di un'emergenza.
_DI_CORSA = tuple((re.compile(rf"(?i)\b(?:{a})" + ("" if b == "strozz" else r"\b")), b) for a, b in (
    (r"(?<=al )peto", "petto"), (r"brac+io", "braccio"), (r"sang(?:e|ue+|uie)", "sangue"), (r"(?<=\w )a (?=(?:un infarto|le convulsioni|una crisi|bevuto|ingoiato|mangiato|preso|perso|sbattuto|battuto)\b)", "ha "),
    (r"stroz(?=\w)(?!z)", "strozz"), (r"padela", "padella"), (r"resp(?:ria|ra|irra)", "respira")))


def _dritta(domanda: str) -> str:
    """Com'e' scritta, e raddrizzata se c'era un errore: chi ha paura scrive «nn respira» e «sta sofocando»."""
    dritta = manuale.dritta(domanda) or domanda
    for sbagliata, giusta in _DI_CORSA:
        dritta = sbagliata.sub(giusta, dritta)
    return dritta


def _da_sola(domanda: str) -> dict | None:
    """La scheda di una frase che non ha bisogno di altro: «sta soffocando!», «mio marito non respira»."""
    piana = _piana(_dritta(domanda))
    if len(piana) > 300 or _INVENTATO.search(piana) or _NON_ADESSO.search(piana) or _ANIMALE.search(piana):
        return None
    for cerca, nome in _DA_SOLE:
        if cerca.search(piana):
            if nome == _MASSAGGIO and _IN_GOLA.search(piana):
                nome = _ADULTO   # c'e' qualcosa in gola: prima le manovre per toglierlo
            return manuale.voce(_quella_giusta(nome, piana))
    return None


def con_la_sua(domanda: str, voci: list[dict], in_mezzo: bool = False, forse=()) -> list[dict]:
    """Un anticoagulante e una botta in testa nella stessa frase: la voce giusta e' quella, prima di tutte, qualunque cosa dicano i punti.
    in_mezzo a un altro discorso davanti c'e' la voce di quello: se succede qualcosa adesso passa davanti la sua («si sta strozzando!» dopo il mutuo)."""
    if not isinstance(domanda, str) or len(domanda) > 600:
        return voci
    if not voci or not cosa_fare(domanda, manuale.testo(voci)):
        # le frasi chiare da sole, e quelle dove la scheda giusta era fra le sicure o le «forse» e i segni ci sono
        sola = _da_sola(domanda) or next((v for v in [*voci, *(x[1] for x in list(forse)[:3])] if v["nome"] not in _SOLO_CHIARE and cosa_fare(domanda, manuale.testo([v]))), None)
        if sola and cosa_fare(domanda, manuale.testo([sola])):
            return [sola, *(v for v in voci if v is not sola)][:manuale.A_VOCE]
    piana = _piana(domanda)
    if not _ADESSO[_TESTA][1].search(piana) or _ANIMALE.search(piana) or not (sua := manuale.voce(_TESTA)):
        urgente = next((v for v in voci if cosa_fare(domanda, manuale.testo([v]))), None) if in_mezzo and len(voci) > 1 else None
        return [urgente, *(v for v in voci if v is not urgente)] if urgente else voci
    return [sua, *(v for v in voci if v is not sua)][:manuale.A_VOCE]


def cosa_fare(domanda: str, nota: str, vocale: bool = False) -> str:
    """I passi da fare adesso, pronti da mostrare (o da dire a voce), se la frase racconta un'emergenza in corso e nella nota del manuale c'e' la sua voce.
    "" se no: risponde l'AI, come sempre."""
    if not nota or not isinstance(domanda, str) or len(domanda) > 600:
        return ""
    piana = _piana(_dritta(domanda))
    voci = manuale.messe(nota)
    if not voci:
        return ""
    nome = _quella_giusta(voci[0]["nome"], piana)   # solo la prima: la seconda e' quella che ci somiglia
    if (_NON_TESTA if nome == _TESTA else _NON_ADESSO).search(_DA_QUANDO_E_ACCESA.sub(" ", piana) if nome in _PER_TUTTI else piana):
        return ""
    prima, segni, coda = _ADESSO.get(nome) or ("", None, "")
    if nome in _SOLO_CHIARE and _NON_PERSONA.search(piana):
        return ""
    if not segni or not segni.search(piana) or nome not in _PER_TUTTI and _ANIMALE.search(piana) or not (v := manuale.voce(nome)):
        return ""
    passi = v["sapere"].rpartition("Cosa fare: ")[2]   # prima di quello la voce spiega che cos'e': adesso non serve
    passi = passi[0].upper() + passi[1:]
    if vocale:
        return " ".join(filter(None, (prima, passi, v.get("mai"), coda)))
    return "\n\n".join(filter(None, (f"**{prima}**", "\n".join(f"- {p}" for p in _RE_FRASE.split(passi)), v.get("mai"), coda)))
