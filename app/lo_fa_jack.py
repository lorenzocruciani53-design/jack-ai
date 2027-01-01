"""Quello che puo' fare Jack lo fa Jack, fino al risultato (28/12/2026).

Lorenzo, dopo la prova sul suo PC: «Le cose che può fare lui le fa lui. Punto. E basta», e vale per tutto, non solo per i film. Provando con un'AI vera: «per vedere domani devi solo premere
«Domani»», «ecco cosa fare: vai su wikipedia.org e clicca sulla lingua», «ti consiglio di cercare su trenitalia.com», «puoi provare tu ad aprire il sito», «vuoi che provi ad aprirne uno?».
- manca():     la risposta lascia all'utente un gesto che Jack sa fare, o si offre di fare quello che gli e' gia' stato chiesto: torna indietro, e lo fa. Se il pulsante che ha nominato e' nella
               pagina lo preme l'app, e se ha nominato un sito lo apre (al_posto_suo.chiamata);
- sul_web():   «guidami a trovare un treno», «aiutami a prenotare il passaporto»: con un PC acceso si fa nel browser di Jack;
- muro():      un sito che non lascia entrare Jack: la stessa cosa si cerca altrove, invece di dire all'utente di aprirlo lui.
Restano dell'utente le password, i codici, i pagamenti, «non sono un robot» e le scelte sue; e chi chiede come si fa, o dove cliccare, vuole la spiegazione."""
from __future__ import annotations

import itertools
import json
import re
from urllib.parse import unquote_plus

from . import al_posto_suo, azioni_pc, chiamate_scritte, estranei, guida, guida_strade, lavoro_pc, pc_pagina, voci_che_mostrano

VOLTE = 2          # quante volte, in una richiesta, si rimanda indietro la risposta
_I = re.IGNORECASE
_FRASI = re.compile(r"(?<=[.!?…:;])\s+|\n+")
_INTERE = re.compile(r"(?<=[.!?…])\s+|\n+")


def _liscio(testo) -> str:
    return " ".join(pc_pagina.senza_accenti(str(testo or "")).replace("’", "'").replace("`", "").replace("*", "").lower().split())


# ------------------------------------------------------------------ che cosa dice la risposta

# Dove porta il gesto: un sito, una pagina, un pulsante. «Ti conviene andare presto», «puoi visitarli dal martedì», «entrare dopo le 17» si fa di persona, e la risposta era gia' intera (29/12/2026).
_IN_RETE = (r"(?:\bsu (?!(?:un[ao']?|due|tre|tutt\w|quest\w|quell\w|quant\w|richiesta|appuntamento|prenotazione|strada|misura|carta|base)\b)\S{2,}|\b(?:sul|sui|nel|nei|al|ai|dal|col) (?:\w+ ){0,2}?(?:sit[oi]|portal[ei]|link|menu|profil[oi]|motor[ei]|browser|calendario|catalogo|programma|risultat[oi]|canal[ei]|social|blog)\b|"
            r"\b(?:sulla |nella |alla |dalla |sulle |nelle |alle |sull'|nell'|all'|dall')(?:\w+ ){0,2}?(?:pagin[ae]|sezion[ei]|sched[ae]|voc[ei]|home\w*|finestra|area|app|barra|casella|elenco|lista|link|icona|mappa|impostazioni)\b|\b(?:il|la|lo|un|una|quest[oa]|quel(?:la)?|the|its|their) (?:\w+ ){0,3}?(?:sit[oi]|pagin[ae]|"
            r"sezion[ei]|sched[ae]|portal[ei]|link|web ?site|site|page|section|tab)\b|\bin (?:alto|basso|rete|internet|impostazioni)\b|\bonline\b|\bon (?:the )?\S{3,}|\bavanti\b|\ba fondo\b|\bgoogle\b|https?:|\bwww\.|\b[\w-]{2,}\.(?:it|com|org|net|eu|info|gov|es|fr|de|pt)\b|[«\"“])")
# «Devi aprire», «cercandolo», «aprirtelo»: un verbo. «Quando apre», «la prenotazione», «il controllo» no.
_FORME = r"\w*(?:re|r(?:l[oaie]|ci|ne|t[ie]|mi|si|vi|gli|le)(?:l[oaie]|ne)?|ndo(?:l[oaie]|ci|ne|ti)?)\b"
_SULLA_PAGINA = r"(?:clicc|prem|tocc|schiacc|spunt|apr|cerc|ricerc|consult|guard|controll|verific|digit|scriv|inser|compil|selezion|scegl|impost|scorr|filtr|navig|prenot|prov|ripet|rifa|aspett|ricaric|scaric|colleg)"
_GESTO = rf"(?:{_SULLA_PAGINA}{_FORME}|(?:and|visit|entr|us|rec){_FORME}[^.!?\n]{{0,30}}?{_IN_RETE}|clic\b|click\b|far\w{{0,4}} una (?:\w+ )?ricerca\b|da(?:re|rci|ndo) un'occhiata\b)"
# «Devi solo premere Domani», «puoi provare tu ad aprire il sito», «ti consiglio di cercare su trenitalia.com», «ti basta andare su…».
_TOCCA_A_LUI = re.compile("|".join((
    rf"\b(?:devi|dovrai|dovresti|dovete|ti basta|vi basta|basta|puoi|potresti|potrai|potete|ti conviene|conviene|ti consiglio(?: di)?|ti suggerisco(?: di)?|ti invito a|ti raccomando di|consiglio di|suggerisco di|prova(?:re)? a|riprova a|ti resta(?: solo)?(?: da)?|non ti resta che|occorre|bisogna)\b[^.!?\n]{{0,40}}?\b{_GESTO}",
    rf"\b(?:basta|occorre|bisogna|conviene|consiglio|suggerisco) che (?:tu |voi )?{_SULLA_PAGINA}\w+",
    rf"^[\W\d_]{{0,8}}(?:(?:poi|quindi|dopo|infine|ora|adesso|prima|e|oppure|su \S{{2,20}}|nella pagina|in alto|in basso|a destra|a sinistra)[ ,:]+)?(?:(?:vai|entra|visita)\b[^.!?\n]{{0,30}}?{_IN_RETE}|(?:clicca|premi|apri|cerca|digita|inserisci|seleziona|scegli|scorri|imposta|controlla|guarda|consulta|scrivi|compila|filtra)\b)",
    # «Per sapere in quali sale di Milano danno questi film e a che orari, apri uno di questi link e poi scegli il cinema di Milano» (ucicinemas.it, 30/12/2026): il comando sta dopo la virgola. «Per vedere il film, vai al cinema» no.
    rf"^[\W\d_]{{0,8}}(?:(?:poi|quindi|invece|ma|e)[ ,:]+)?per (?:saper|veder|trovar|conoscer|controllar|verificar|scoprir|aver|legger|consultar|confrontar)\w*\b[^.!?\n]{{0,140}}?(?:[,:] {{0,2}}| (?=(?:clicca|premi|seleziona|digita) (?:su|sul|sulla|sull|il|la|lo|l|un|una|uno|qui|[«\"“])|tocca (?:su|sul|sulla|sull|qui)\b))(?:(?:ti basta|poi|allora|puoi|prima|adesso|ora) )?"
    rf"(?:(?:clicca|premi|tocca|apri|seleziona|scegli|digita|filtra)\b|(?:vai|entra|visita|cerca|guarda|controlla|consulta|scorri|inserisci|imposta)\b[^.!?\n]{{0,30}}?{_IN_RETE})",
    # la stessa cosa nelle altre lingue: «To see the showtimes, open one of these films»
    rf"^[\W\d_]{{0,8}}(?:(?:then|and|but|so)[ ,:]+)?(?:in order )?to (?:see|find|check|view|get|know|read|compare)\b[^.!?\n]{{0,140}}?(?:[,:] {{0,2}}| (?=(?:click|press|tap|select) (?:on|the|a|an|here|[«\"“])))(?:(?:just|simply|then|first|please|you) ){{0,2}}(?:(?:click|press|tap|select|choose|pick|open)\b|(?:go|visit|check|search|look)\b[^.!?\n]{{0,30}}?{_IN_RETE})",
    r"^[\W\d_]{0,8}(?:para (?:ver|saber|encontrar|consultar|conocer)|pour (?:voir|savoir|trouver|consulter|connaitre)|um\b(?=[^.!?\n]{1,120}\bzu (?:sehen|finden|erfahren|wissen|lesen)))\b[^.!?\n]{0,140}?(?:[,:] {0,2}| (?=(?:haz clic|haga clic|pulsa|clique[rz]?|klicken?) (?:en|sur|sobre|em|no|na|auf|aqui|ici|hier|[«\"“])))(?:(?:entonces|primero|alors|puis|dann|entao|primeiro) )?"
    r"(?:abre|abra|haz clic|haga clic|pulsa|pulse|selecciona|seleccione|elige|elija|ouvre[rz]?|clique[rz]?|appuie|appuyez|choisis|choisissez|selectionne[rz]?|offnen?|klicken?|wahlen?|tippen?|drucken?|clique|escolha|selecione|toque)\b",
    r"\becco (?:come|cosa|che cosa|i passaggi|i passi)\b[^.!?\n]{0,24}\b(?:fare|puoi|devi|continuare|procedere|seguire)\b|\b(?:segui|seguendo) (?:questi|i seguenti|i) pass\w+",
    r"\b(?:you (?:can|could|should|need to|just need to|have to|just have to|may want to)|i (?:recommend|suggest))\b[^.!?\n]{0,40}?\b(?:click|press|tap|open|search|go(?:ing)? to|visit|check|look|select|choos|type|enter|scroll|brows|try)\w*",
    r"^[\W\d_]{0,8}(?:(?:then|next|now|first|and)[ ,:]+)?(?:go to|click|press|tap|search for|search on|scroll|(?:open|select|choose|type|visit)(?=\s+(?:the|on|your|an?|it|this|that|up|in|https?|www|[a-z0-9-]+\.[a-z]{2,})\b|\s+[«\"“]))\b",
    r"\b(?:puedes|debes|tienes que|solo tienes que|basta con|te recomiendo|te sugiero|podrias)\b[^.!?\n]{0,40}?\b(?:hacer clic|clic|pulsa|abri|busca|ir a|visita|entra|mira|consulta|selecciona|elegi|escribi|revisa)\w*|^[\W\d_]{0,8}(?:luego |despues |ahora )?(?:ve a|haz clic|pulsa|abre|busca|selecciona|elige|entra en|visita)\b",
    r"\b(?:tu peux|vous pouvez|tu dois|vous devez|il (?:te |vous )?suffit de|je (?:te|vous) conseille de|tu pourrais)\b[^.!?\n]{0,40}?\b(?:cliqu|appuy|ouvr|cherch|aller|visit|consult|regard|selectionn|chois|tap|saisi)\w*|^[\W\d_]{0,8}(?:puis |ensuite )?(?:va sur|allez sur|clique[rz]?|appuie|appuyez|ouvre[rz]?|cherche[rz]?|selectionne[rz]?|choisis)\b",
    r"\b(?:du kannst|sie konnen|du musst|sie mussen|du solltest|du brauchst nur|ich empfehle)\b[^.!?\n]{0,60}?\b(?:klick|druck|offn|such|geh|besuch|schau|pruf|wahl|auswahl|eingeb|tipp)\w*|^[\W\d_]{0,8}(?:dann |jetzt )?(?:gehe? (?:auf|zu)|klicke?|drucke?|offne|suche?|wahle?|besuche?)\b",
    r"\b(?:voce pode|podes|deve|basta|precisa|recomendo|sugiro)\b[^.!?\n]{0,40}?\b(?:clicar|abrir|procurar|buscar|ir a|acessar|visitar|consultar|selecionar|escolher|digitar)\w*|^[\W\d_]{0,8}(?:depois |agora )?(?:va (?:a|para|em)|clique|abra|procure|busque|selecione|escolha|acesse|digite)\b")), _I)
# «Devi solo…», «basta…»: resta un gesto, e lo dice lui.
_SOLO_QUELLO = re.compile(r"\b(?:devi solo|dovrai solo|ti basta|vi basta|basta (?:clicc|prem|tocc|scegl|selezion|cerc|scorr)\w*|non ti resta che|ti resta solo|just (?:need|have) to|solo tienes que|il (?:te |vous )?suffit|du musst nur|du brauchst nur|so precisa)\b", _I)
# …e dice dove: «basta premere il pulsante Domani». «Basta scegliere quella giusta», in fondo a una risposta intera, e' un consiglio.
_NELLA_PAGINA = re.compile(r"[«\"“]|\b(?:pulsant[ei]|tast[oi]|bottone|link|voc[ei]|sched[ae]|sezion[ei]|menu|pagin[ae]|sit[oi]|elenco|lista|filtr[oi]|casell[ae]|camp[oi]|frecci[ae]|calendario|dat[ae]|giorn[oi]|icona|online|mappa|in alto|in basso|a destra|a sinistra|domani|button|tab|page|site|date|field|arrow|calendar|boton|"
                           r"bouton|knopf|botao)\b|\bsu \S+\.\w{2,}", _I)
# «Puoi scrivere a info@verdolini.it per saperlo», «scrivimi «annulla»»: e' una persona, e non la pagina. «Scrivere «Roma» nella casella» si'.
_A_QUALCUNO = re.compile(r"\S@\S+\.\w{2,}|\bscriv\w* (?:(?:una |un |un'|due |qualche )(?:mail|e-mail|email|pec|messaggi\w*|righe|letter[ae]) )?(?:(?:a|ad|al|allo|alla|ai|agli|alle) |all')(?!(?:mano|macchina|destra|sinistra|fianco|voce|casella|riga|barra|prima|seconda)\b)\w|\bscriv(?:er|i)(?:gli|le|loro|mi)\b|"
                         r"\b(?:mandar|inviar|spedir)\w* (?:una |un |un'|la )(?:mail|e-mail|email|pec|messaggi\w*)\b|\bcontattar\w*|\b(?:write|email) (?:to )?(?:them|him|her|us)\b|\bto contact\b", _I)
_FARLO = r"(?:continu|prosegu|proced|provi|provo|prova|riprov|ritent|cerc|ricerc|apr|guard|controll|verific|entri|entro|vada|vado|impost|filtr|faccia|faccio|legg|clicc|prem|compil|tent|esplor|complet|finisc|prenot|confront|naviga|porti|accompagn|guid)\w*"
# «Vuoi che provi ad aprirne uno?», «se vuoi posso cercare su Italo», «procedo?»: quello che ha chiesto e' gia' il permesso.
_SI_OFFRE = re.compile("|".join((
    rf"\bvuoi (?:davvero )?che\b[^?\n]{{0,40}}?\b{_FARLO}[^?\n]{{0,240}}\?", rf"\bse (?:vuoi|preferisci|ti va)\b[^.!?\n]{{0,40}}?\b(?:posso|potrei|provo|riprovo|cerco|apro|continuo|vado|ti (?:guido|accompagno|porto|apro|cerco))\b",
    rf"(?<!non )\b(?:posso|potrei) (?:anche |subito )?(?:{_FARLO}|aiutarti a|guidarti|accompagnarti)", rf"\b(?:dimmi|fammi sapere|dammi il via)\b[^.!?\n]{{0,30}}\b(?:se|quando|e)\b[^.!?\n]{{0,60}}\b(?:vuoi|devo|preferisci|posso|apro|cerco|procedo|inizio|comincio|parto)\b",
    r"\b(?:procedo|continuo|riprovo|provo|apro|cerco|vado avanti|lo faccio|inizio|comincio)\b[^?\n]{0,40}\?",
    r"\b(?:do you want me to|would you like me to|shall i|should i|i can|let me know if)\b[^.!\n]{0,80}\b(?:open|search|look|check|continue|try|go|book|find|guide)\w*",
    r"\b(?:quieres que|puedo|avisame si)\b[^.!\n]{0,60}\b(?:abr|busq|busc|mir|revis|contin|intent|prob)\w*|\b(?:veux-tu que|voulez-vous que|je peux)\b[^.!\n]{0,60}\b(?:ouvr|cherch|regard|continu|essa[iy])\w*",
    r"\b(?:soll ich|mochtest du,? dass ich|ich kann)\b[^.!\n]{0,80}\b(?:offn|such|schau|pruf|weiter|versuch)\w*|\b(?:quer que eu|posso)\b[^.!\n]{0,60}\b(?:abr|procur|busc|olh|verifi|contin|tent)\w*")), _I)
_NON_CI_E_ARRIVATO = re.compile(
    r"\bnon (?:(?:l[ieoa]|ne|ci|me l[ieoa]) )?(?:sono (?:ancora |mai )?(?:riuscit|arrivat)|riporta|mostra|indica|elenca|specifica|pubblica|riesc|ho (?:ancora )?(?:trovat|vist|potut|completat|inserit|impostat|avuto|ottenut|finit|lett)|posso|possiamo|compa\w+|risult\w+|ci sono (?:risultat|prezz|orari)|si (?:riesce|puo|apre|carica|legge|vede)|funziona|risponde|e (?:stato )?possibile|vedo)\w*"
    r"|\bbloccat[oa]\b|\bimpossibile\b|\bprotett[oa] da\b|\b(?:could|can|did|does|was|were)(?: ?n[o']t|not)\b|\bunable to\b|\bno (?:pude|puedo|he podido|encontre|encuentro|aparece)\w*|\bne (?:peux|parviens|trouve|vois) pas\b|\bn'ai pas (?:pu|trouve|reussi)\b"
    r"|\b(?:konnte|kann|finde|sehe) (?:\w+ ){0,3}nicht\b|\bnao (?:consegui|consigo|posso|encontrei|aparece)\w*", _I)
# Quello che puo' fare solo una persona, o che Jack non fa mai.
_SOLO_SUO = re.compile(
    r"\bpassword\b|\bpasskey\b|\bpin\b|\botp\b|\bcodic[ei]\b|\bsms\b|\bspid\b|\bcie\b|\baccedi\b|\baccedere\b|\baccesso\b|\blog ?in\b|\bcredenzial|\bautentic|\bverifica\b|\brobot\b|\bcaptcha\b|\bpaga(?:re|mento|menti)?\b|\bpaghi\b|\bacquist\w+|\bcompra(?:re)?\b|\bcarta (?:di|bancomat)|"
    r"\biban\b|\bbonific|\bfirm(?:a|are|i)\b|\bidentita\b|\bimpronta\b|\bqr\b|\btelecamera\b|\bfotocamera\b|\bmicrofono\b|\bconferma(?:re)? (?:tu|l'|il|la)|\bsul (?:tuo )?telefono\b|\bdal telefono\b|\btelefona|\bchiama(?:re|li|lo|la)?\b|\bdi persona\b|\bsportello\b|"
    r"\bsign in\b|\bpay\b|\bcard\b|\bpurchase\b|\bcontrasena\b|\biniciar sesion\b|\bpagar\b|\btarjeta\b|\bmot de passe\b|\bpayer\b|\bconnexion\b|\bpasswort\b|\banmeld|\bbezahl|\bsenha\b|\bentrar na (?:sua )?conta\b", _I)
# «Come si fa a mettere Wikipedia in inglese?», «voglio imparare a fare un grafico»: vuole saperlo, e la spiegazione e' la risposta giusta.
_VUOLE_SAPERLO = re.compile(r"^\W*(?:(?:in|su|con|nel|sul) \w{2,14} )?come (?!allegat|test[oa]|modell|titol|prim|ultim|quest|quell|esempi|promess|dett|richiest|nuov|sol|tutt|piu)[a-zà-ù]{3,14}o (?:il|lo|la|l['’]|i|gli|le|un|una|due|in|su|da|tutt)\b[^?\n]{0,100}\?|^\W*(?:(?:ciao|senti|scusa|jack|ehi|ok|e|ma)\W+){0,3}(?:(?:mi )?(?:sai|puoi) (?:dire|spiegare)(?:mi)? )?(?:(?:voglio|vorrei|mi piacerebbe|devo) (?:imparare|capire|sapere) (?:a|ad|come) |i (?:want|would like|need) to (?:learn|know|understand) how |come (?:si (?!dice|chiama|trova|sta)\w+|faccio|posso|fare|funziona|devo|cambio|metto|tolgo|attivo|disattivo|elimino|prenoto|disdico|scarico|installo|entro|trovo|compro)|in che modo|spiegami|dimmi come|che cosa devo fare per|cosa devo fare per|"
                            r"how (?:do|can|to|does)|what do i|explain|como (?:se|puedo|hago)|explicame|comment (?:on|je|faire|puis)|explique|wie (?:kann|macht|mache|geht|funktioniert)|erklar|como (?:faco|posso)|explique)\b", _I)


# Una riga di un elenco che ha scritto Jack, e quando e' proprio l'elenco che conta: «la prima», «tutti e due».
_UNA_RIGA_SUA = re.compile(r"(?m)^[ \t]{0,8}(?:[-*•·–|]|\d{1,3}[.)])[ \t].*$")
_NE_SCEGLIE_UNA = re.compile(r"\W{0,6}(?:(?:s[iì]|ok|va bene|certo|perfetto)\W{1,6})?(?:l[aeo]\b|l['’]|il\b|i\b|gli\b|quell|quest|entramb|tutt|solo|anche|numero|n\.|\d|the\b|both|all\b)", _I)


def _scelto_da_lui(stato: dict) -> str:
    """Che lavoro vuole: le parole sue e, dopo un «sì», quelle di Jack a cui risponde. «Milano», detto a «in quale città?», risponde a una domanda, e di quello che aveva scritto Jack conta solo quella: fra i film di
    stasera c'era «Cambiare l'acqua ai fiori», passava per una cosa da cambiare, e i cinema di Milano non li apriva nessuno (30/12/2026, con un'AI vera)."""
    detto, prima = estranei._richiesta(stato), stato.get("detti_prima") or []
    if stato.get("richiesta_intera") or not estranei._continua(stato, detto) or not prima:
        return _liscio(estranei.chiesto(stato))[:1500]
    ultima = next((str(t) for chi, t in reversed(prima) if chi != "user"), "")
    if not estranei._SEGUITO.match(detto):
        return _liscio("\n".join([estranei.detto_da_lui(stato), azioni_pc.chiede_un_dato(ultima)]))[:1500]
    chiesto = estranei.chiesto(stato)
    if not _NE_SCEGLIE_UNA.match(detto) and (sua := ultima[-1500:]) and sua in chiesto:
        chiesto = chiesto.replace(sua, _UNA_RIGA_SUA.sub("", sua if len(ultima) <= 1500 else sua.partition("\n")[2]), 1)
    return _liscio(chiesto)[:1500]


_VIA_LIBERA = re.compile(r"\W{0,4}(?:(?:ok(?:ay)?|s[iì]|va bene|certo|perfetto|dai|vai|fai tu|fallo tu|fai pure|falle tu|cercal[oaie] tu|scegli tu|procedi|continua|prosegui|yes|sure|go ahead|you do it)\b\W{0,4}){1,4}", _I)


def le_sue_parole(stato: dict) -> str:
    """Quello che vuole, con le parole sue: da ridire all'AI, o da cercare. In un «fai tu» conta la richiesta di prima (28/12/2026: su Amazon ha cercato «fai tu trovami tre frigoriferi»)."""
    righe = [r for r in estranei.chiesto_da_lui(stato).split("\n") if r.strip()]
    from . import dove_eravamo   # qui: anche lui guarda le richieste
    if len(righe) > 1 and _VIA_LIBERA.fullmatch(righe[0][:90]):
        del righe[0]
    elif len(righe) > 1 and dove_eravamo.domanda_dopo(stato):   # «c'è un parcheggio?», dopo «quanto costa il biglietto su …»: il prezzo l'ha gia' avuto, e veniva ridato al posto della risposta (30/12/2026). Di che cosa parlava resta
        righe[1:] = [_senza_il_dato(r) for r in righe[1:]]
    return "\n".join(righe)


def _senza_il_dato(riga: str) -> str:
    """«Quanto costa il biglietto su museodelfaro.test?» → «il biglietto su museodelfaro.test?». Il resto com'era: dalle maiuscole si riconoscono i nomi."""
    from . import cerco_ancora   # qui: si appoggia a questo
    riga = riga[:2000]
    piana = "".join((_liscio(c) or " ")[:1] for c in riga)
    for d in cerco_ancora._DATI:
        while m := d.chiede.search(piana):
            riga, piana = riga[:m.start()] + riga[m.end():], piana[:m.start()] + piana[m.end():]
    return riga.strip()


def _detto(stato: dict) -> str:
    return " ".join(re.sub(r"[«»]", "", le_sue_parole(stato)).split())[:300]


# «Come si risolve l'errore E04 della caldaia? Guarda su forumfaro.test»: vuole sapere come si fa, e ha detto dove sta scritto: li' ci guarda Jack. «Come si cerca un volo su volifaro.test?» no (30/12/2026).
_GUARDA_LI = re.compile(r"(?<!si )(?<!se )(?<!on )(?<!to )(?<! i )(?<!you )(?<!we )\b(?:guarda(?:mi|ci|l[oaie])?|cerca(?:mi|l[oaie])?|controlla(?:mi|lo)?|verifica|consulta|leggi(?:mi|lo)?|vedi|(?:puoi|potresti|riesci a|vai a|prova a) (?:guardare|cercare|vedere|controllare|leggere)|da(?:i|gli)? un'occhiata|"
                        r"look|check|search|read|mira|busca|regarde|cherche|schau|guck|such|olha|procura)\b[^.!?\n]{0,60}?(?:" + lavoro_pc._INDIRIZZO.pattern.replace("(?i)", "") + ")", _I)


def _vale(stato: dict) -> bool:
    if not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or "pc_browser_apri" not in str(stato.get("nomi_attivi") or ""):
        return False
    chiesto = estranei.chiesto_da_lui(stato)   # «Aprilo tu nel Browser», nella risposta di prima, l'aveva scritto Jack (28/12/2026)
    return isinstance(chiesto, str) and not guida.fa_da_se(chiesto) and (not _VUOLE_SAPERLO.search(_scelto_da_lui(stato)) or bool(_GUARDA_LI.search(_liscio(chiesto)[:1500])))


def _nel_browser(stato: dict) -> bool:
    return bool(stato.get("browser_dove") or stato.get("guidata"))


def _aspetta_lui(stato: dict) -> bool:
    """Nella pagina adesso tocca davvero all'utente: l'accesso, un pagamento, «non sono un robot», o una conferma che non ha dato."""
    if stato.get("tocca_a_lui") or stato.get("paga_lui"):
        return True
    ultimi = [str(e) for n, _a, e in (stato.get("fatti_pc") or ())[-2:] if str(n).startswith("pc_browser")]
    return any("TOCCA ALL'UTENTE" in e or "quel clic lo fa lui" in e or "L'utente NON" in e or "il clic per pagare lo fa lui" in e for e in ultimi) and not _muri(stato)


def _davanti(stato: dict) -> tuple[int, list[tuple[str, str]]]:
    """(la mano, [(che cos'e', come si chiama)]) della pagina che ha davanti."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    if chi[0] != "browser":
        return 0, []
    voci = ((stato.get("elenchi_pc") or {}).get(chi) or {}).values()
    return int(chi[2]) if str(chi[2]).isdigit() else 1, [(str(v[0]), str(v[1])) for v in voci if v[1]]


_I_SEGNI = re.compile(r"^(?:il |lo |la |l |i |gli |le |pulsante |tasto |link |voce |scheda |sezione )+|(?: in alto| in basso| nel menu)+$")


_AVANTI_ANCORA = re.compile(r"\b(?:altr[ieo]|ancora|avanti|successiv\w+|prossim\w+|piu|indietro|precedent\w+|more|next|load|previous|back|mas|siguiente|suivant\w*|plus|weiter|mehr|mais|seguinte|\d{1,3})\b|[>›»]", _I)   # «Mostra altri», «Avanti»: premuti di nuovo fanno vedere dell'altro


_PREMENDO = r"\b(?:[Cc]licc|[Pp]rem|[Tt]occ|[Ss]elezion|[Cc]lick|[Pp]ress|[Tt]app?|[Pp]uls|[Hh]az clic|[Cc]liqu)\w{0,6}\s+(?:(?:su|sul|sulla|sull'|il|la|lo|in|on|the|en|sur|auf|em)\s+){0,2}"


def _nominato(stato: dict, frase: str) -> tuple[int, str]:
    """(la mano, il pulsante che ha nominato), se nella pagina c'e' ed e' uno solo: premerlo fa solo vedere un'altra cosa. "" = nessuno."""
    mano, voci = _davanti(stato)
    dentro, nominati = f" {re.sub(r'[^a-z0-9]+', ' ', _liscio(frase))} ", [re.sub(r"[^a-z0-9]+", " ", _liscio(x)).strip() for x in re.findall(r"[«“\"*`]{1,2}([^«»“”\"*`\n]{2,60})[»”\"*`]{1,2}", str(frase or ""))]
    buoni: dict[str, str] = {}
    for tipo, nome in voci:
        chiaro = re.sub(r"[^a-z0-9]+", " ", _liscio(nome)).strip()
        if tipo not in ("link", "pulsante", "scheda", "voce di menu", "voce di elenco") or len(chiaro) < 3 or not voci_che_mostrano.biglietteria(nome, tipo, al_posto_suo.pagina_davanti(stato)) and (
                al_posto_suo._FA_QUALCOSA.match(nome.strip()) or voci_che_mostrano.a_suo_nome(nome) or _SOLO_SUO.search(_SENZA.sub(" ", _liscio(nome)))):
            continue
        if any(chiaro == n or len(chiaro) > 5 and _I_SEGNI.sub("", n).strip() == chiaro for n in nominati) or re.search(rf"{_PREMENDO}{re.escape(nome.strip()[:60])}(?!\w)", str(frase or "")[:600]) or len(chiaro) > 5 and f" {chiaro} " in dentro and re.search(rf"\b(?:pulsante|tasto|link|voce|scheda|sezione|menu|button|tab)\W{{1,4}}(?:\w+\W{{1,3}}){{0,2}}{re.escape(chiaro)}\b", dentro.strip()):
            buoni.setdefault(chiaro, nome)
    return mano, next(iter(buoni.values())) if len(buoni) == 1 else ""


def _gia_aperta(stato: dict, nome: str) -> bool:
    """«Vuoi che apra la pagina Orari?», e «Orari» l'ha gia' aperta: ripremerla la apre due volte (29/12/2026)."""
    return bool(nome) and pc_pagina.corto(nome) in (stato.get("premuti") or ()) and not _AVANTI_ANCORA.search(_liscio(nome))


def _pulsante(stato: dict, frase: str) -> tuple[str, dict] | None:
    """Il passo per premere quello che ha nominato, se non l'ha gia' fatto."""
    mano, nome = _nominato(stato, frase)
    return ("pc_browser_clicca", {"mano": mano, "nome": nome}) if nome and not _gia_aperta(stato, nome) else None


def _sito(stato: dict, frase: str) -> tuple[str, dict] | None:
    """Il sito che ha nominato e che non ha ancora aperto."""
    visti = {str(s).lower() for s in (stato.get("browser_dove") or {}).values()} | _muri(stato)
    for m in lavoro_pc._INDIRIZZO.finditer(re.sub(r"[`*]", " ", str(frase or ""))):
        casa = re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", m[0]).split("/")[0].rstrip(".,;:)").lower()
        if casa and not any(casa == v or v.endswith("." + casa) or casa.endswith("." + v) for v in visti):
            return "pc_browser_apri", {"url": m[0].rstrip(".,;:)»”\"'")}
    return None


def _a_memoria(stato: dict, fai: tuple[str, dict]) -> bool:
    """Un indirizzo che l'AI ricorda, o si inventa («bo.comune.it»): l'utente non l'ha detto, e non sta scritto in niente di quello che ha letto."""
    casa = _casa(fai[1].get("url")) if fai[0] == "pc_browser_apri" else ""
    return bool(casa) and not guida_strade.di_chi(f"https://{casa}/") and casa not in " ".join((estranei.intera(stato), *(str(t) for t in stato.get("letti_pc") or ()))).lower()


def _frasi(risposta: str) -> list[str]:
    senza = re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S)
    return [f.strip() for f in _FRASI.split(senza) if len(f.strip()) > 5]


# «Accesso senza SPID», «continua senza registrarti»: niente di suo da scrivere, e lo preme Jack. «Prezzo da verificare»: non l'ha ancora guardato.
_SENZA = re.compile(r"\b(?:accesso |accedi |accedere |entra |entrare )?senza (?:lo |la |le |l'|una? |alcun\w* |nessun\w* )?(?:spid|cie|cns|credenzial\w*|password|account|login|accesso|accedere|registra\w*|iscriver\w*|identita digitale|without)(?:\s*(?:/|,| o | e )\s*(?:spid|cie|cns|tessera sanitaria))*"
                    # «Visita medica: prezzo non indicato sul sito del Ministero» non dice «visita quel sito»: una risposta gia' intera sulla patente e' stata rifatta (AI vera, 30/12/2026)
                    r"|\bvisit[ae]\b(?=\s?(?::|\(|medic|oculist|specialist|guidat|fiscal|di (?:controllo|idoneita|leva|lavoro|gruppo|studio)\b|d'idoneita|virtual|gratuit|cardiolog|ginecolog|dermatolog|ortoped|pediatr|sportiv|agonistic|domicil|privat|scolastic|nottur|diurn|liber[ae]\b|organizzat|successiv|preceden|in farmacia|dal medico|annual|periodic))", _I)
_DA_VERIFICARE = re.compile(r"\bda (?:verificare|confermare|controllare|completare)\b", _I)


# «Per gli orari devi scegliere un cinema (Aosta, Como, Milano…): dimmi quale», sotto all'elenco dei film: e' la domanda giusta, e rimandato indietro ne ha scelto uno a caso (Cinelandia, 28/12/2026).
_LO_SA_LUI = re.compile(r"\b(?:cinema|citta|zona|sede|paese|comune|provincia|regione|filiale|negozio|data|giorn[oi]|persone|eta|taglia|misura|city|town|date|branch|store|ciudad|fecha|ville|stadt|datum|cidade)\b", _I)
_CHIEDE_QUALE = re.compile(r"\b(?:dimmi|fammi sapere|scrivimi|qual[ei]?|in che|(?:mi )?serve sapere|scegli(?:ere)?|which|what|tell me|let me know|cual|dime|quel(?:le)?s?|dis-moi|welche\w*|sag mir|qual)\b", _I)


# «Vai sul sito del Comune e cerca «carta d'identità»»: e' la cosa che ha chiesto, non un documento da tirare fuori (28/12/2026).
_COSA_CERCARE = re.compile(r"\b((?:cerc|ricerc|digit)\w{0,8})\s{1,3}[«\"“][^«»\"”\n]{1,80}[»\"”]", _I)
_LA_CARTA = re.compile(r"(?<!numero della )(?<!foto della )(?<!con la )(?<!la tua )(?<!sulla )\b(?:carta|documento) d'identita(?: elettronica)?\b", _I)


# La risposta c'e' gia', coi suoi orari o i suoi prezzi, e propone una cosa in piu': «gli orari di un altro cinema, o i dettagli di uno di questi film?». Va bene cosi': rifarla da capo era tempo perso (28/12/2026).
_QUALCOSA_IN_PIU = re.compile(r"\b(?:dettagl\w+|scheda|trama|trailer|recension\w+|foto|mappa) (?:di|del|dello|della|su|per) (?:uno|una|un|qualcun\w|quest[ioae]|quel\w*)\b|\bun ?'? ?altr[oa] (?:cinema|giorno|giornata|data|orario|citta|serata|sera|settimana|zona|treno|volo|hotel|film|ricetta)\b|"
                              r"\b(?:details|trailer) (?:of|for|about) (?:one|any|a)\b|\banother (?:cinema|day|date|time|city|movie|film)\b|"
                              # «Se vuoi apro l'annuncio di uno in particolare per vedere le foto», sotto a quattordici auto coi prezzi: rimandata indietro, e' tornata con una sola (30/12/2026, con un'AI vera)
                              r"\b(?:uno|una|qualcun\w|(?:un|quell|quest|l')\w{0,4} ?\w{3,20}) (?:in particolare|specific[oa]|precis[oa]|a (?:tua )?scelta)\b|\b(?:annunci\w|sched\w|pagin\w|sit\w|foto|dettagli|numero|contatt\w|recapit\w) di (?:uno|una|qualcun\w)\b(?! (?:di|dei|degli|delle) (?!quest|quell|ess|lor))|"
                              r"\bche (?:ti|vi) (?:interess|piac|attir|convinc|incuriosi)\w*|\bone (?:in particular|you like)\b|\b(?:a specific|any) one\b|\ben (?:particular|concreto|particulier)\b|\bbestimmte\w?\b", _I)
# Sei lavatrici col prezzo, e in fondo «vuoi che ne apra una scheda per vederla meglio, o cerco su un altro sito per confrontare i prezzi?»: ha gia' quello che voleva, se di confrontare non aveva parlato (30/12/2026, con un'AI vera).
_ANCHE_ALTROVE = re.compile(r"\b(?:su|in|con|da|presso) (?:un |uno |qualche |gli |i |anche )?altr[oaie] (?:sit[oi]|negozi\w*|portal\w+|catalog\w+|marc\w+|piattaform\w+|catene?|store|shop)\b|\bconfront\w+ (?:i |le |gli |dei |con |anche |tra |fra |meglio )?(?:prezz|offert|modell|altr|quest|le due|i due|tariff|sit)\w*|"
                            r"\b(?:ne )?apr\w* (?:una|la|qualche|qualcun\w) ?(?:scheda|pagina)?\b[^.?!\n]{0,40}\bveder\w+ meglio\b|\b(?:other|another) (?:sites?|shops?|stores?)\b|\bcompare (?:prices|models|offers)\b", _I)
_VUOLE_CONFRONTARE = re.compile(r"\b(?:confront|compar|paragon)\w*|\b(?:altr[oaie]|piu|vari|divers[ie]|due|tre|tutti i) (?:sit[oi]|negozi\w*|portal\w+|catalog\w+)\b|\bcompare\b", _I)
_UN_DATO = re.compile(r"\b\d{1,2}[:.]\d{2}\b|€|\beuro\b", _I)


# Voleva sapere una cosa, ne riceve un pezzo, e il resto e' ancora da guardare: «Clicca su «Prenota» per vedere l'elenco completo dei film», «gli orari li trovi sulla pagina del sito», «posso provare ad andare più a fondo.
# Vuoi che continui?» (Cinelandia, 28/12/2026, con un'AI vera).
_PER_VEDERE = re.compile(r"\b(?:per|cosi) (?:veder|vedi\b|legger|leggi\b|saper|trovar|conoscer|consultar|controllar|scoprir|visualizzar|avere (?:gli|i|le|la|il|l'|tutt)|vederl|leggerl)\w*|\b(?:to|so you can) (?:see|read|find|check|view|get)\b|\bpara (?:ver|leer|saber|encontrar|consultar)\b|"
                         r"\bpour (?:voir|lire|savoir|trouver|consulter)\b|\bum\b[^.!?\n]{0,40}\bzu (?:sehen|finden|lesen|erfahren)\b", _I)
_LI_TROVI = re.compile(r"\b(?:orari|orario|prezz[oi]|tariff[ae]|cost[oi]|elenco|lista|programm\w+|date|disponibilita|indirizz[oi]|film|spettacoli|treni|voli|risultati|tutt[ie]|restant[ei]|altr[ie]|complet[oaie])\b[^.!?\n]{0,80}?\b(?:l[oaie]|li) "
                       r"(?:trovi|trovate|vedi|leggi|puoi (?:trovare|vedere|leggere|consultare|controllare|verificare))\b[^.!?\n]{0,40}?\b(?:su|sul|nel|nella|sulla|nelle|sulle|nei|sui)\b[^.!?\n]{0,30}", _I)
_NON_HA_FINITO = re.compile(r"\bvuoi (?:davvero )?che (?:io )?(?:continui|prosegua|vada (?:avanti|piu a fondo|oltre)|approfondisca|(?:ci )?riprovi|insista)\b(?: (?:io|ancora|adesso|ora|a \w+|con la ricerca|la ricerca)){0,3}\s*\?|(?<!non )\b(?:posso|potrei) (?:anche |ancora |provare ad? ){0,2}"
                            r"(?:andare (?:piu )?(?:a fondo|avanti|oltre)|continuare|proseguire|approfondire)\b|\b(?:continuo|proseguo|riprovo|vado avanti|vado piu a fondo)(?: io)?\s*\?|\b(?:shall i|do you want me to|should i) (?:continue|keep going|go on|dig deeper|try again)\b", _I)


# «Vuoi che apro uno di questi annunci per vedere le foto?»: quale, lo sceglie lui. E' un'offerta in piu', dopo una risposta intera.
_QUALE_LO_SCEGLIE = re.compile(r"\b(?:uno|una|qualcun[oa]|qual(?:e|cuno)|il primo|la prima) (?:di|dei|degli|delle|fra|tra) (?:quest|quell|ess|lor)\w*\b|\b(?:uno|una|qualcun[oa]) (?:in particolare|specific[oa]|precis[oa]|a (?:tua )?scelta)\b|\bone in particular\b|\ba specific one\b|\ben (?:particular|concreto|particulier)\b|\b(?:che|se) (?:ti|vi) (?:interess|piac|serv|va)\w*\b|\bche (?:preferisci|vuoi|scegli)\b|\b(?:one|any|either) of (?:these|them|those)\b|\byou(?:'d)? (?:like|prefer|want)\b", _I)


def _il_posto_l_ha_detto(stato: dict, frase: str, f: str) -> bool:
    """«Devi aprire il film che ti interessa e scegliere il cinema di Milano», «vuoi che apra uno di questi film per vedere i cinema a Milano?», a chi ha chiesto «dimmi quali danno a Milano»: il posto l'ha gia' detto, e non c'e' niente
    da scegliere (ucicinemas.it, 30/12/2026). «Quale cinema di Milano ti interessa?», «dimmi in quale citta'», restano domande."""
    if not _PER_VEDERE.search(f) or not (_TOCCA_A_LUI.search(f) or _SI_OFFRE.search(f)) or _PRENOTA.search(f) or not _nel_browser(stato) or not _cerca_e_basta(stato):
        return False
    from . import in_che_citta   # qui: si appoggia a questo
    return bool(in_che_citta._posti(frase) & in_che_citta._posti(le_sue_parole(stato)))


def _da_guardare_ancora(stato: dict, f: str) -> bool:
    return not _QUALE_LO_SCEGLIE.search(f) and bool(_PER_VEDERE.search(f) and (_TOCCA_A_LUI.search(f) or _SI_OFFRE.search(f)) or _LI_TROVI.search(f) or _NON_HA_FINITO.search(f)) and _nel_browser(stato) and _cerca_e_basta(stato)


# «Attiva la prova gratuita», «Accetto i termini»: lo decide lui, e non si preme al posto suo ne' si spinge l'AI a farlo (rilettura del 29/12/2026: bastava che l'AI scrivesse «puoi premere «X»»).
_DECIDI_TU = re.compile(r"\b(?:decidi tu|(?:e|sarebbe|resta) (?:una )?(?:tua scelta|scelta tua)|la scelta e tua|(?:sta|spetta|tocca) a te (?:decid|scegl)\w+|(?:solo )?se (?:sei d'accordo|ti va bene|accetti)|your (?:choice|call)|up to you|tu decides|a ti te toca decidir|c'est a toi de (?:decider|choisir)|deine entscheidung)\b", _I)
_FRA_VIRGOLETTE = re.compile(r"[«“\"*`]{1,2}([^«»“”\"*`\n]{2,60})[»”\"*`]{1,2}")


# «Clicca su «Prenota biglietto cinema» per vedere gli orari»: li' dietro c'e' il programma, e guardarlo non prenota niente
_PER_GUARDARE = re.compile(r"\b(?:per|a) (?:veder\w*|guardar\w*|saper\w*|scoprir\w*|legger\w*|trovar\w*|consultar\w*|controllar\w*)\b|\bto (?:see|check|view|find|browse|read)\b", _I)
_PRENOTA = re.compile(r"(?:prenot|book|reserv)", _I)


def _lo_decide_lui(stato: dict, frase: str) -> bool:
    """La frase nomina un pulsante che lascia qualcosa a suo nome, e lui non l'ha chiesto; o dice che la scelta e' sua."""
    if _DECIDI_TU.search(_liscio(frase)):
        return True
    sue = _liscio(le_sue_parole(stato))
    guarda = bool(_PER_GUARDARE.search(_liscio(frase)))
    nomi = [_liscio(n).strip() for n in _FRA_VIRGOLETTE.findall(str(frase or "")) if voci_che_mostrano.a_suo_nome(n) and not (guarda and _PRENOTA.match(_liscio(n).strip()))]
    return any(re.sub(r"\W+", "", n)[:5] not in re.sub(r"[^\w ]+", "", sue) for n in nomi)


def lasciate(stato: dict, risposta: str) -> list[str]:
    """Le frasi in cui lascia all'utente quello che puo' fare lui. [] = la risposta va bene: anche quando gliene propone un'altra, ma quello che voleva l'ha gia' avuto (basta_cosi.py)."""
    from . import basta_cosi   # qui: si appoggia a questo
    fuori = _le_lascia(stato, risposta) or [f for f in [vuota(stato, risposta)] if f and (_cerca_e_basta(stato) or lo_vuole_trovato(stato, _scelto_da_lui(stato)))]
    if not fuori or basta_cosi.vuole_un_testo(stato) or basta_cosi.gia_fatto(stato):
        return []
    return [f for f in fuori if basta_cosi.ne_resta(stato, f, risposta)] if basta_cosi.ha_risposto(stato, risposta) else fuori


def _senza_la_biglietteria(stato: dict, frase: str) -> str:
    """«I prezzi li trovi cliccando su «Compra i biglietti»»: quel «compra» e' il nome di un collegamento, e aprirlo non compra niente. Lo apre Jack (30/12/2026)."""
    for tipo, nome in _davanti(stato)[1]:
        if voci_che_mostrano.biglietteria(nome, tipo, al_posto_suo.pagina_davanti(stato)):
            frase = re.sub(re.escape(nome.strip()), "Biglietti", frase, flags=re.I)
    return frase


def _le_lascia(stato: dict, risposta: str) -> list[str]:
    piatta = _liscio(risposta[:12_000])
    a_meta = not _nel_browser(stato) or bool(_NON_CI_E_ARRIVATO.search(piatta) or _DA_VERIFICARE.search(piatta) or azioni_pc.dice_di_non_poter(risposta))
    fuori, c_e_gia, la_carta = [], len(voci := _voci(risposta)) >= 3, "d'identita" in _scelto_da_lui(stato)
    coi_dati, coi_prezzi = sum(bool(_UN_DATO.search(v)) for v in voci) >= 3, sum("€" in v or "euro" in v.lower() for v in voci) >= 3   # «vuoi che cerchi su un altro sito?» sotto i film di un cinema solo e' lavoro suo, sotto sei lavatrici col prezzo no
    for frase in _frasi(risposta):
        pulita = _senza_la_biglietteria(stato, frase)
        f = _SENZA.sub(" ", _liscio(_COSA_CERCARE.sub(r"\1 ", pulita)))
        f = _LA_CARTA.sub(" ", f) if la_carta else f
        if _SOLO_SUO.search(f) or _A_QUALCUNO.search(f) or _lo_decide_lui(stato, pulita):
            continue
        if _il_posto_l_ha_detto(stato, frase, f):
            fuori.append(frase)
            continue
        if c_e_gia and _LO_SA_LUI.search(f) and _CHIEDE_QUALE.search(f) or coi_dati and _SI_OFFRE.search(f) and not _TOCCA_A_LUI.search(f) and (_QUALCOSA_IN_PIU.search(f) or coi_prezzi and _ANCHE_ALTROVE.search(f) and not _VUOLE_CONFRONTARE.search(_liscio(_scelto_da_lui(stato)))):
            continue
        if _TOCCA_A_LUI.search(f) and (a_meta or _SOLO_QUELLO.search(f) and _NELLA_PAGINA.search(f) or _nominato(stato, frase)[1]) or a_meta and _SI_OFFRE.search(f) or _da_guardare_ancora(stato, f):
            fuori.append(frase)
    return fuori


_NOTA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Quello che puoi fare tu non si lascia all'utente e non si propone: si fa. {come} Vai avanti da solo fino in fondo: l'utente ha chiesto «{chiesto}». "
         "Quello che non ti ha detto (quante persone, a che ora) lascialo come lo mette il sito, e dillo nella risposta. A lui chiedi solo quello che puo' fare solo lui: una password, un codice, un pagamento, la sua citta' se non l'ha detta, una scelta "
         "che cambia il risultato. Poi rispondi col risultato, per intero: l'utente vede solo l'ultima risposta, e ci va rimesso anche quello che avevi gia' trovato. Se invece qui c'era gia' tutto, ridagli la risposta senza quella frase.")


# Racconta una pagina che non ha letto tutta: «…e altri 25 film», «orari da confermare», «i prezzi di Duo e Family non sono visibili» (28/12/2026).
_A_META = re.compile(r"\b(?:e (?:molti |tanti |vari )?altr[ie]\b|altr[ie] \d+|tra cui|fra cui|da (?:confermare|completare|verificare)|non (?:(?:lo|la|li|le|ne|ci) )?(?:e|sono|ho|ha|hanno) (?:ancora )?(?:visibil|indicat|riportat|specificat|mostrat|elencat|scritt|apert)\w*|(?:posso|vuoi che) (?:legg|apr|guard|control)\w+|"
                     r"(?:pagina|sito|elenco) non (?:riporta|mostra|indica|specifica|dice|elenca)|non (?:ho trovato|trovo|vedo|ho visto|compa\w+|ci sono)|and \d+ more|among others|not (?:shown|listed|visible))\b", _I)
_LEGGILA = ("(Controllo automatico di Jack, non dell'utente) Hai risposto senza aver letto tutta la pagina: di quella hai visto solo un pezzo. Leggila tutta adesso: {fai}. Poi ridai la risposta da capo, completa e coi dati "
            "precisi che ci sono scritti: l'utente ha chiesto «{chiesto}». Se la pagina intera non aggiunge niente, ridai la risposta di prima, senza parlare di questo controllo.")


# «Scaricami il modulo»: il PDF era aperto davanti, e Jack ha chiesto «vuoi che lo salvi?» (Vodafone, 28/12/2026).
_DA_SCARICARE = re.compile(r"\b(?:scaric(?:a|ami|armi|are|alo|amelo|armelo|ala|amela|armela|arlo|arla|ali|ameli)|salva(?:mi|melo|mela|rmi|rmelo)|download|descarga\w*|telecharg\w+|herunterlad\w*|baix(?:a|ar|e)\b)", _I)
_UN_PDF = re.compile(r"\(E' un PDF:|\(https?://[^\s)]+\.pdf(?:[?#][^\s)]*)?\)", _I)
_ARRIVATO = re.compile(r"\bscaricat[oa] «|\bscaricando «|«[^»\n]{1,120}» NON e' ancora salvato", _I)
_SCARICALO = ("(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto di scaricarlo: «{chiesto}». Il PDF e' aperto e basta. Scaricalo adesso: {fai}. Non chiedere dove metterlo ne' con che nome: va nella "
              "cartella Download, a meno che l'utente ne abbia detta un'altra. Poi ridai la risposta intera, con dentro anche quello che avevi gia' trovato, e di' come si chiama il file.")


# «Trova il modulo e scaricamelo»: l'ha trovato con le ricerche sul web, e all'utente ha dato il link (28/12/2026).
_UN_DOCUMENTO = re.compile(r"https?://[^\s<>()\[\]\"'«»*`]+\.(?:pdf|docx?|xlsx?|od[ts]|rtf|pptx?|epub|csv)(?:\?[^\s<>()\[\]\"'«»*`]*)?(?![\w/])", _I)
_SCARICATELO = ("(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto di scaricarlo: «{chiesto}». Tu gli hai dato solo il link. Scaricalo adesso: {fai}. Poi ridai la risposta, corta: come si chiama il file, che e' nella cartella "
                "Download, e quello che serve per usarlo. Non dirgli di scaricarlo lui.")


def _col_pc(stato: dict) -> bool:
    """C'e' un PC acceso dove lavorare, anche se la richiesta l'ha fatta solo con le ricerche sul web."""
    nomi = str(stato.get("nomi_attivi") or "")
    return bool(stato.get("luogo_pc") or stato.get("sul_pc")) and "pc_browser_apri" in nomi and "pc_browser_clicca" in nomi and stato.get("modo") != "piano" and not stato.get("schermo_fermato") and not stato.get("detto_no")


def _documento_trovato(stato: dict, risposta: str) -> str:
    """L'indirizzo del documento che gli ha dato, se l'ha visto davvero in un risultato. "" = non c'e', o l'ha gia' scaricato."""
    if not _DA_SCARICARE.search(_scelto_da_lui(stato)) or _VUOLE_SAPERLO.search(_scelto_da_lui(stato)) or stato.get("scaricati") or not _col_pc(stato) or any(_ARRIVATO.search(str(e)) for _n, _a, e in stato.get("fatti_pc") or ()):
        return ""
    letti = "\n".join(str(t) for t in stato.get("letti_pc") or ())
    return next((u for m in _UN_DOCUMENTO.finditer(risposta[:12_000]) if (u := m[0]) in letti), "")


async def scarica(stato: dict, a: dict, usa) -> str:
    """Il documento che ha appena trovato: si apre nel browser di Jack e si scarica subito. "" = non era quello, si apre e basta. «usa(nome, argomenti)»: il browser di Jack."""
    if not stato.get("scarica_subito") or str(a.get("url") or "") != stato["scarica_subito"]:
        return ""
    stato.pop("scarica_subito")
    aperto = str(await usa("pc_browser_apri", a) or "")
    if _ARRIVATO.search(aperto) or aperto.startswith(("Errore", "NON ", "FERMATO", "L'utente")) or not _UN_PDF.search(aperto):   # un foglio o un testo il browser lo scarica da solo
        return aperto
    preso = str(await usa("pc_browser_clicca", {**{k: x for k, x in a.items() if k in ("pc", "mano")}, "nome": "Download", "spiegazione": "Lo scarico"}) or "")
    return preso if _ARRIVATO.search(preso) or preso.startswith("FERMATO") else aperto


def _pdf_da_scaricare(stato: dict) -> int:
    """La mano col PDF che l'utente voleva sul computer, e che e' solo aperto. 0 = niente da scaricare, o l'ha gia' fatto."""
    if not _DA_SCARICARE.search(_scelto_da_lui(stato)) or stato.get("scaricati"):
        return 0
    trovato = 0
    for nome, a, esito in stato.get("fatti_pc") or ():
        if _ARRIVATO.search(str(esito)):
            return 0
        if str(nome) in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_elementi") and not str(esito).startswith(("Errore", "NON ", "FERMATO", "L'utente")):
            trovato = _mano_di(a, esito) if _UN_PDF.search(str(esito)) or str(nome) == "pc_browser_apri" and re.search(r"(?i)\.pdf(?:[?#][^\"]*)?\"", str(a)) else 0
    return trovato


def _mano_di(a, esito) -> int:
    """La mano di un passo gia' fatto: il quaderno dei passi non la tiene (controllo_finale.segna), la risposta del browser la dice («Leggila tutta: mano 1», e la pagina era nella 4: 28/12/2026)."""
    m = re.search(r"\bmano (\d{1,2})\b", str(esito)[:300], _I) or re.search(r'"mano": ?"?(\d{1,2})', str(a))
    return int(m[1]) if m else 1


def _da_fare(stato: dict, nome: str, a: dict) -> str:
    """Il passo che manca, scritto per intero: cosi' lo fa l'app al posto suo (al_posto_suo.chiamata), e se non puo' lo legge l'AI."""
    stato["da_guardare"] = (nome, a)
    return f"{nome} {json.dumps(a, ensure_ascii=False)}"


def _non_letta(stato: dict) -> int:
    """La mano con l'ultima pagina, se l'ha aperta e non l'ha mai letta per intero. 0 = l'ha letta, o non ce n'e' (una pagina che non esiste non si legge)."""
    from . import elenco_di_prima
    for nome, a, esito in reversed(stato.get("fatti_pc") or ()):
        nome, a, esito = str(nome), str(a), str(esito)
        if nome == "pc_ognuno" or nome == "pc_browser_leggi" and '"cerca"' not in a or "CHE COSA C'E' SCRITTO" in esito or "IL PROGRAMMA DI QUESTA PAGINA" in esito:   # il programma del cinema l'app lo mette insieme dalla pagina intera
            return 0
        if nome in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi") and not esito.startswith(("Errore", "NON ", "FERMATO", "L'utente")):
            return 0 if non_entra(esito) or elenco_di_prima._NON_C_E.search(esito[:3000]) or "risultati della ricerca" in esito[:400] else _mano_di(a, esito)
    return 0


def leggila(stato: dict, che: str) -> str:
    """Nella risposta c'e' una cosa mai letta («gli orari «21:00»»), e la pagina davanti non l'ha letta tutta: puo' stare li'. Il passo per leggerla, che fa l'app; "" = l'ha gia' letta, o non ce n'e' una."""
    if not _vale(stato) or _aspetta_lui(stato) or not (mano := _non_letta(stato)):
        return ""
    stato["resta_ancora"] = f"{che[:1].upper()}{che[1:]} che avevi scritto non li avevi letti da nessuna parte: usa solo quello che c'e' scritto qui sopra, e quello che non c'e' lascialo fuori e dillo."
    return _da_fare(stato, "pc_browser_leggi", {"mano": mano})


def da_leggere(stato: dict, risposta) -> str:
    """Il PDF aperto e mai scaricato, la pagina vista solo a pezzi: la nota per farlo adesso, "" se non serve. Viene prima degli altri controlli: chi non ha letto la pagina davanti non va mandato su un'altra."""
    if isinstance(risposta, str) and not stato.get("scaricato_da_me") and (url := _documento_trovato(stato, risposta)):
        stato["scaricato_da_me"], stato["sul_pc"], stato["scarica_subito"] = True, True, url   # da qui e' un lavoro sul PC
        return _SCARICATELO.format(fai=_da_fare(stato, "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Lo scarico"}), chiesto=_detto(stato))
    if isinstance(risposta, str) and not stato.get("scaricato_da_me") and _vale(stato) and (mano := _pdf_da_scaricare(stato)):
        stato["scaricato_da_me"] = True
        return _SCARICALO.format(fai=_da_fare(stato, "pc_browser_clicca", {"mano": mano, "nome": "Download"}), chiesto=_detto(stato))
    if isinstance(risposta, str) and not stato.get("riletta") and _vale(stato) and _cerca_e_basta(stato) and not _aspetta_lui(stato) and _A_META.search(_liscio(re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S))) and (mano := _non_letta(stato)):
        from . import basta_cosi   # qui: si appoggia a questo
        if basta_cosi.li_ha_dati_tutti(stato, risposta) and basta_cosi.basta(stato, risposta, [f for f in _frasi(risposta) if _A_META.search(_liscio(f))]):   # «l'intero costa 12 €. Il sito non specifica se si paga con la carta»: quello che voleva c'e'
            return ""
        stato["riletta"] = True
        tieni(stato, risposta)
        return _LEGGILA.format(fai=_da_fare(stato, "pc_browser_leggi", {"mano": mano}), chiesto=_detto(stato))
    return ""


# Il cambio di residenza al Comune di Bologna: Jack ha trovato il modulo che non chiede lo SPID, e ha detto «puoi compilarlo direttamente da qui» (28/12/2026). Coi dati lo compila lui.
_LO_COMPILA_LUI = re.compile(r"\b(?:puoi|devi|dovrai|potrai|potresti|ti basta|basta|quando (?:sei pronto|vuoi),?|ora|adesso|poi)\s+(?:\w+\s+){0,3}?compil(?:a|i|ar)\w*|^\W*compila(?:lo|la|li)?\b|\bcompila(?:lo|la)?\s+(?:il|i|la|le|tu|direttamente|ogni|tutt[ie])\b|"
                             r"\b(?:you can|you need to|just)\s+fill (?:it |this |the form )?(?:in|out)\b|\bpuedes rellenar\w*|\btu peux (?:le )?remplir\b|\bdu kannst (?:es |das formular )?ausfullen\b", _I)
_SU_CARTA = re.compile(r"\b(?:pdf|stamp\w+|raccomandat\w+|pec|a mano|cartace\w+|word|excel|scaricat\w+|print\w*)\b", _I)
_COMPILALO = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Il modulo che hai davanti lo compili tu, non l'utente. Guarda che dati chiede: quelli che sai gia' scrivili adesso, gli altri chiediglieli tutti in un "
              "messaggio solo, uno per riga, e digli che lo compili tu e glielo fai rileggere prima dell'invio. A lui resta solo quello che puo' fare lui: password e codici, i documenti da allegare, accettare le condizioni, la firma, l'invio. "
              "L'utente ha chiesto «{chiesto}» e vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.")


def _era_su(stato: dict) -> str:
    """La pagina dov'era nella richiesta di prima, se questa la continua: «non ho lo SPID», e il modulo senza SPID era li'."""
    from . import dove_eravamo   # qui: anche lui guarda le richieste
    r = dove_eravamo._prima(stato) if dove_eravamo.nel_browser(stato) else None
    return str((r["pagina"] or ("", ""))[1]) if r else ""


def _da_compilare(stato: dict, risposta) -> str:
    """Dice all'utente di compilare un modulo aperto nel browser di Jack."""
    dove = [str(x) for x in (stato.get("browser_dove") or {}).values()]
    if not isinstance(risposta, str) or stato.get("compilalo") or not dove or dove[-1].lower().endswith(".pdf") or not _vale(stato) or _aspetta_lui(stato):
        return ""
    frase = next((f for f in _frasi(risposta) if _LO_COMPILA_LUI.search(x := _liscio(f)) and not _SOLO_SUO.search(x) and not _SU_CARTA.search(x)), "")
    if not frase:
        return ""
    stato["compilalo"] = True
    return _COMPILALO.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], chiesto=_detto(stato))


# «A che ora gioca il Bologna, e dove la fanno vedere?», con le ricerche sul web e basta: «il canale non lo trovo, ti consiglio di controllare su DAZN. Vuoi che lo cerchi?» (28/12/2026). Vale in ogni chat, anche senza un PC.
_SUL_WEB = re.compile(r"(?:ricerca_web|ricerca_approfondita|leggi_pagina_web)\(")
_CERCA_TU = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Quello che si puo' cercare lo cerchi tu, e adesso: {fai} Poi rispondi da capo con la risposta intera, con dentro anche quello che avevi gia' trovato. "
             "L'utente ha chiesto «{chiesto}», e vede solo l'ultima risposta. Se non si trova nemmeno cosi' dillo in una riga: niente cose a memoria date per sicure, e non proporre di cercarlo dopo.")


# «Trovami un regalo per un bambino di 5 anni, massimo 30 euro»: un'idea scritta a memoria e «cerca su Amazon», senza aver cercato niente (28/12/2026).
_LO_VUOLE_TROVATO = re.compile(r"^\W*(?:(?:ciao|senti|scusa|jack|ehi|ok|e|per favore|puoi|potresti|mi|vorrei che|please|can you|could you)\W+){0,4}(?:trov(?:a|ami|aci|are|armi)|cerc(?:a|ami|aci|are|armi)|find|search|look for|busca(?:me)?|encuentra(?:me)?|trouve|cherche|such|finde|procura|encontra)\b", _I)


def lo_vuole_trovato(stato: dict, testo) -> bool:
    """Vuole una cosa che si trova cercando: «trovami…», anche dopo quello che racconta («ho rotto il frullatore, trovamene uno sotto i 50 euro»), o «mi serve un idraulico a Lecce». Non «mi serve un consiglio», «mi serve una frase»."""
    from . import mai_cercato   # qui: usa gia' questo file
    domanda = mai_cercato._la_domanda(testo := str(testo or "")[:1500])
    if _LO_VUOLE_TROVATO.search(_liscio(testo)) or _LO_VUOLE_TROVATO.search(_liscio(domanda)):
        return True
    return mai_cercato.gli_serve(domanda, dove_si_compra=True) and mai_cercato._dal_web(stato, (domanda,))


# «Trovami un concerto a Milano a febbraio» → «quale febbraio intendi? hai un genere in mente?», senza aver cercato niente (28/12/2026, con un'AI vera). Quello che sa basta per cominciare: i gusti si chiedono sotto i risultati.
# Vale solo se ha gia' detto dove, quando o quanto vuole spendere: «trovami un film», «un regalo», «un ricambio per la mia auto» non bastano, e chiedere e' giusto. La citta', il giorno, quanti sono, la taglia: senza quelli non si comincia.
_HA_DETTO = re.compile(r"\b(?:[Aa]d?|[Ii]n|[Vv]icino (?:a|alla|al)|[Nn]ear|[Aa]t|[Ee]n|à) [A-ZÀ-ÖØ-Þ][\w'’]{2,}|\d[\d.,]* ?(?:€|euro\b|\$|dollari\b)|[€$] ?\d|(?i:\b(?:stasera|stanotte|oggi|domani|dopodomani|week-?end|fine settimana|questa settimana|tonight|today|tomorrow|esta noche|hoy|"
                       r"(?:lune|marte|mercole|giove|vener)d[iì]|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|june|july|august|september|october|november|december)\b)|\b(?:il|dal|al) \d{1,2}\b")
_ROBA_SUA = re.compile(r"\b(?:file\b|cartell[ae]\b|document(?!ari)|foto\b|immagin|mail|email|messagg|chat\b|contatt|appunt[io]\b|fattur|bollett|ricevut|pdf|excel|word\b|client[ei]\b|not[ae]\b|promemoria|calendario|rubrica|password|diario\b|folder|picture|invoice|receipt)\w*", _I)
_SERVE_DAVVERO = re.compile(r"\b(?:dove|(?<!da )citta|zona|quartiere|comune|paese|provincia|regione|indirizzo|posizione|partenza|partire|parti|arrivo|destinazione|giorn[oi]|dat[ae]|quando|che ora|quant[ei]|taglia|misur\w+|eta|anni|modello|targa|nome|"
                            r"where|city|area|address|day|dates?|when|how many|size|age|donde|ciudad|fecha|cuando|cuant\w+|ou|ville|quand|combien|wo|stadt|wann|wie viele|onde|cidade|quando)\b", _I)
_PRIMA_CERCA = ("(Controllo automatico di Jack, non dell'utente) Non hai ancora cercato niente, e gli hai fatto solo una domanda. Quello che ti ha detto basta per cominciare: «{chiesto}». Cerca adesso, ricerca_web {cosa}, e leggi con leggi_pagina_web le "
                "pagine buone. Un mese o un giorno senza l'anno è il primo che viene dopo oggi, {oggi}. Se non ti ha detto i suoi gusti prendi un po' di tutto. Nella risposta metti quello che hai trovato davvero, coi nomi, i prezzi e i "
                "link; una domanda, se serve, solo in fondo.")
HA_CERCATO_L_APP = ("La ricerca l'ha fatta l'app, qui sopra: all'utente avevi fatto solo una domanda, e quello che ti ha detto basta per cominciare: «{chiesto}». Rispondigli adesso con quello che c'e', coi nomi, i prezzi e i link. Se non ti ha detto i suoi gusti prendi un po' di tutto; "
                    "se non basta leggi le pagine buone con leggi_pagina_web. Oggi e' {oggi}. Una domanda, se serve, solo in fondo.")
_GIA_CERCATO = ("(Controllo automatico di Jack, non dell'utente) La ricerca e' gia' fatta, qui sopra, e all'utente hai fatto solo una domanda: cosi' non sa niente di quello che hai trovato. Ha chiesto «{chiesto}»: rispondigli adesso con quello che "
                "c'e', coi nomi, i prezzi e i link. Se non ti ha detto i suoi gusti prendi un po' di tutto; se non basta leggi le pagine buone con leggi_pagina_web o cerca ancora, ricerca_web {cosa}. Oggi e' {oggi}. Una domanda, se serve, solo in fondo.")


# «Guardo la partita del Napoli, su che canale la danno e a che ora?» → «non so quale partita intendi, dimmi la data»: si intende la prossima, e il web la sa (30/12/2026, con un'AI vera). «La partita di mio figlio» no.
_CHE_SUCCEDE = r"(?:partit[ae]|match|derby|gar[ae]|final[ei]|semifinal[ei]|concert[oi]|puntat[ae]|episodi[oi]?|tour|sciopero|game|gig|partido|concierto)"
_SUCCEDE = r"(?:gioc(?:a|ano|her\w+)|suon(?:a|ano|er\w+)|cant(?:a|ano|er\w+)|esc(?:e|ono)|corr(?:e|ono|er\w+)|(?:is |are )?play(?:s|ing)?|juega)"
_IN_CHE_GIORNO = r"oggi|domani(?:\s(?:sera|mattina|pomeriggio))?|stasera|stanotte|dopodomani|sabato|domenica|(?:lune|marte|mercole|giove|vener)d[iì]|questa\s(?:sera|settimana)|questo\s(?:weekend|sabato)"
_NOMINATO = r"(?!(?:Dove|Quando|Che|Chi|Come|Quant|Qual|Perch|Cosa|Oggi|Domani|Stasera|Where|When|What|Who|How|Which|Il|La|Lo|Gli|Le|Un|Una)\b)(?:[A-ZÀ-Þ]|i[A-Z])[\w'’-]{2,24}"
_DI_CHI_SI_SA = re.compile(rf"\b(?i:{_CHE_SUCCEDE})\s{{1,3}}(?i:(?:d(?:i|el|ella|ello|ei|egli|elle)|of|the|de|du)\s{{1,3}}|dell['’]\s?|tra\s{{1,3}}|fra\s{{1,3}})?{_NOMINATO}|\b(?i:{_SUCCEDE})\s{{1,3}}(?i:(?:{_IN_CHE_GIORNO})\s{{1,3}}){{0,2}}(?i:(?:il|la|lo|i|le|gli|the|el)\s{{1,3}}|l['’]\s?)?(?:{_NOMINATO}|(?i:nazionale)\b)|\b(?i:esc(?:e|ono|ir[aà]|iranno)|uscit[ae])\b[^?.!,;\n]{{0,60}}?\s{_NOMINATO}|\b{_NOMINATO}\s{{1,3}}(?i:{_SUCCEDE})\b")
_DI_CHI_MINUSCOLO = re.compile(rf"\b{_CHE_SUCCEDE} (?:d(?:i|el|ella|ello|ei|egli|elle) |dell'|tra |fra |of |the )?(\w{{4,20}})\b|\b{_SUCCEDE} (?:(?:il|la|lo|i|le|gli|the) |l')?(\w{{4,20}})\b", _I)


def _e_la_prossima(testo: str) -> bool:
    """«La partita del Napoli», «stasera gioca il Bologna», «il concerto di Ultimo»: chi, l'ha detto. Quale e quando lo dice il web."""
    testo = str(testo or "")[:600]
    if re.search(r"(?i)\b(?:mi[oae]|miei|nostr[oaie]|suoi?|su[ae])\s+\w", testo) and not _DI_CHI_SI_SA.search(re.sub(r"(?i)\b(?:di|con|a|per)?\s*(?:mi[oae]|miei|nostr[oaie])\s+\w+(?:\s+[A-ZÀ-Þ]\w+)?", " ", testo)):
        return False
    from . import conoscenti, in_che_citta, smista   # qui: passano da mezzo programma
    if any(not {_liscio(x) for x in re.findall(r"[^\W\d_]{3,}", m[0])} & conoscenti.NOMI for m in _DI_CHI_SI_SA.finditer(testo)):   # «a che ora esce Ines da scuola?»
        return True
    return any((n := _liscio(m[1] or m[2])) in smista._MARCHE or n in in_che_citta._TUTTI for m in _DI_CHI_MINUSCOLO.finditer(_liscio(testo)))


LA_PROSSIMA = " Quale di preciso non te lo deve dire lui: e' la prossima che viene dopo oggi, o quella di oggi se c'e'. Digli il giorno, l'ora e quello che ha chiesto."


def _prima_cerca(stato: dict, risposta) -> str:
    """Una domanda sui gusti, o su una cosa che si capisce da sola, al posto della ricerca."""
    if not isinstance(risposta, str) or stato.get("prima_cerca") or "ricerca_web" not in str(stato.get("nomi_attivi") or ""):
        return ""
    prossima = len(risposta) < 700 and not _UN_DATO.search(risposta) and bool(_CHIEDE_QUALE.search(_liscio(risposta))) and _e_la_prossima(le_sue_parole(stato))
    if "?" not in risposta and not prossima:
        return ""
    passi = [str(p[0]) for p in getattr(stato.get("quaderno"), "passi", None) or ()]
    if stato.get("fatti_pc") or not all(p.startswith("ricerca_web(") for p in passi):   # la prima ricerca puo' averla fatta l'app, prima che l'AI parlasse (29/12/2026)
        return ""
    chiesto, detta = _liscio(le_sue_parole(stato))[:600], risposta.split("```scelta")[0]
    domande = [f for f in _INTERE.split(re.sub(r"```.*?```", " ", risposta[:3000], flags=re.S)) if "?" in f]   # «Che tipo di regalo preferisci: un gioco o un libro?» e' una domanda sola (30/12/2026)
    from . import basta_cosi, cerca_bene, giorno_giusto   # qui: usano gia' questo file
    tutte = _liscio(" ".join(domande))
    if _ROBA_SUA.search(chiesto) or len(_voci(detta)) > 2:
        return ""
    if prossima and mai_cercato_dal_web(stato):
        pass
    elif not lo_vuole_trovato(stato, le_sue_parole(stato)) or not _HA_DETTO.search(le_sue_parole(stato)[:600]) or _VUOLE_SAPERLO.search(chiesto) or len(detta) > 600 or 2 * sum(map(len, domande)) < len(detta.strip()) or _SERVE_DAVVERO.search(tutte):
        return ""
    if basta_cosi.serve_saperlo(chiesto, tutte) or basta_cosi.della_ditta(stato) or not (cosa := _per_cercare(stato)):
        return ""
    from . import mai_cercato   # qui: usa gia' questo file
    fai = None if passi else mai_cercato.ricerca(stato, comunque=True)
    if prossima:   # «la partita di Fulvio»: il nome di una persona a un motore non si manda, e senza quello non c'e' niente da cercare
        chi = {_liscio(x) for m in _DI_CHI_SI_SA.finditer(le_sue_parole(stato)[:600]) for x in re.findall(r"[^\W\d_]{4,}", m[0])} | {_liscio(m[1] or m[2]) for m in _DI_CHI_MINUSCOLO.finditer(chiesto)}
        dove = _liscio(fai[1]["query"] if fai else cosa)
        if not any(re.search(rf"\b{re.escape(x)}\b", dove) for x in chi if not re.fullmatch(rf"(?:{_CHE_SUCCEDE}|{_SUCCEDE}|del\w*|{_IN_CHE_GIORNO}|uscit[ae])", x)):
            return ""
    stato["prima_cerca"] = True
    if fai:   # la fa l'app, subito: chiedendolo all'AI si perdeva un giro, e a volte rispondeva senza cercare (al_posto_suo.da_cercare_adesso, 30/12/2026)
        stato["cerca_adesso"], cosa = fai, fai[1]["query"]
    stato["e_la_prossima"] = prossima
    return (_GIA_CERCATO if passi else _PRIMA_CERCA).format(chiesto=_detto(stato), cosa=json.dumps({"query": cosa}, ensure_ascii=False), oggi=giorno_giusto.dice(cerca_bene.oggi_da_lui())) + (LA_PROSSIMA if prossima else "")


def mai_cercato_dal_web(stato: dict) -> bool:
    from . import mai_cercato   # qui: usa gia' questo file
    return bool(mai_cercato.dal_web(stato))


# «La prima ricerca trova solo pagine generiche. Vuoi che provi una ricerca più mirata?»: la fa e basta (28/12/2026, con un'AI vera).
_CERCA_MEGLIO = re.compile(r"\b(?:ricerc|cerc|guard|controll|verific|approfond)\w*\s(?:(?:un po'? |ancora )?(?:piu (?:mirat|precis|approfondit|specific|dettagliat|a fondo|ampi)\w*|meglio|altrove|di nuovo|direttamente su)\b)|"
                           r"\b(?:prov|fac)\w{1,6} (?:con |ancora )?(?:una|un'altra|un'ulteriore) (?:\w+ )?ricerca\b|\b(?:more specific|another|better|deeper) search\b|\bsearch (?:again|further|more)\b", _I)
_A_MANI_VUOTE = re.compile(r"\bnon ho (?:ancora )?(?:date|dati|informazioni|notizie|risultati|un elenco|un prezzo|prezzi|orari|nomi)\b|\b(?:trov[ao]|trovat[oaie]|escono|esce|appaiono|compaiono) (?:solo|soltanto|solamente) (?:\w+ )?(?:pagin|risultat|sit[oi]|articol|link|calendar|elench)\w*", _I)


# «Ti consiglio di controllare su DAZN», «cerca su Amazon», «guarda il sito della squadra»: un'occhiata che Jack puo' dare. «Prova a uscire cinque minuti», «puoi usare «incantevole»», «puoi andare alla farmacia centrale» no (29/12/2026).
_GUARDA_TU = re.compile(rf"\b(?:(?:cerc|ricerc|controll|verific|consult|guard|confront|visit|apr|prov|trov){_FORME}|and(?:are|ar\w\w|ando)\b|(?:cerca|controlla|verifica|consulta|guarda|confronta|visita|apri|vai|prova|vedi|dai un'occhiata|dare un'occhiata|search|look|check|visit|browse|go|try|see|open)\b)[^.!?\n]{{0,60}}?{_IN_RETE}", _I)
_DI_CERCARE = re.compile(r"\b(?:cerc|ricerc|controll|verific|guard|apr(?!il)|legg|consult|trov|confront|approfond|riprov|search|look|check|find|open|busc|cherch|such)\w*", _I)
# La ricerca non gliel'ha detto. «Con Ryanair non si può», «tra cui il Duomo», «la domenica non ci sono orari perché è chiusa» sono la risposta.
_NON_TROVATO = re.compile(r"\bnon (?:(?:l[ieoa]|ne|ci|me l[ieoa]|mi) |l')?(?:(?:ho|sono|abbiamo) (?:ancora |mai |proprio )?(?:trovat|riuscit|vist|potut|avuto|ottenut|lett)|trov[oi]\b|vedo\b|riesco\b|riporta|mostra|indica|specifica|elenca|pubblica|contien|compa\w|risult[ai]|risponde\b|funziona\b|si (?:apre|carica|legge)\b|"
                          r"(?:e|sono|viene|vengono) (?:ancora )?(?:indicat|specificat|riportat|pubblicat|disponibil|visibil|scritt|elencat|mostrat)|verificat[oaie]\b)\w*|\bda (?:verificare|confermare)\b|\bbloccat[oa]\b|\b(?:could|can|did|does|was|were)(?: ?n[o']t|not)\b (?:find|see|open|access|read|verify|confirm|list|show)\w*|\bunable to (?:find|open|read|access)\b|"
                          r"\b(?:isn't|is not|aren't|are not) (?:listed|shown|available|published)\b|\bno (?:pude|puedo|he podido|encontre|encuentro|aparece)\w*|\bne (?:peux|parviens|trouve|vois) pas\b|\bn'ai pas (?:pu|trouve|reussi)\b|\b(?:konnte|kann|finde|sehe) (?:\w+ ){0,3}nicht\b|\bnao (?:consegui|consigo|encontrei|aparece)\w*", _I)


def _per_cercare(stato: dict, casa: str = "") -> str:
    """Le parole da dire all'AI di cercare: quelle dell'utente, senza le persone e i fatti suoi (29/12/2026: la nota le ripeteva com'erano). "" = non resta niente da cercare."""
    from . import smista, solo_la_cosa   # qui: si appoggiano a tante altre
    chiesto = le_sue_parole(stato)
    if _SOLO_UN_SI.match(_liscio(chiesto)):   # un «sì» da solo non si cerca
        return casa
    d = solo_la_cosa.divisa(solo_la_cosa.col_suo_nome(chiesto))
    parole = parole_da_cercare(d.intera, casa)
    if not casa:   # «ho la caldaia in blocco: guidami a vedere come si riparte»: serve anche quello, senza le persone. Con un sito nominato basta la domanda
        parole = d.con_l_argomento(parole)
    return solo_la_cosa.per_il_motore(smista.al_motore(parole, chiesto, stato.get("messages") or ()), chiesto) or casa


# ------------------------------------------------------------------ una risposta senza niente dentro

# «Puoi trovarlo su Amazon», «ne trovi molti nei negozi di elettronica», «non posso cercare per te», «ti conviene controllare il sito ufficiale»: di quello che ha chiesto non c'e' niente, e in chat passava com'era, anche
# coi risultati della ricerca gia' davanti all'AI (30/12/2026).
_DOVE_STA = re.compile(r"\b(?:puoi|potresti|potrai|potete|si (?:puo|possono)) (?:trovar|comprar|acquistar|reperir|ordinar|confrontar)\w*|\b(?:ne|l[ieoa]|ce ne) (?:trovi|troverai|trovate|trova|trovano|puoi trovare|potresti trovare)\b|"
                       r"\b(?:trovi|troverai|trovate|c'e|ci sono|ce n'e|ce ne sono|offrono|vendono) (?:tant|molt|divers|vari|tutt|parecch|ampi|un'ampia|una vasta|un sacco)\w*|\b(?:e|sono) (?:facilmente |spesso )?(?:disponibil|reperibil|in vendita|acquistabil)\w*|\becco (?:alcun|divers|vari|qualche|i|dei|un po')\w* (?:\w+ )?(?:sit|negoz|portal|piattaform|post|app\b)\w*|"
                       r"\b(?:you can|you'll|you will|you could) (?:find|buy|get)\b|\bavailable (?:at|on)\b", _I)
_NON_SA_CERCARE = re.compile(r"\bnon (?:posso|riesco a|sono in grado di|ho (?:la possibilita|modo|la capacita) di|ho (?:un |l'|alcun )?accesso)\b[^.!?\n]{0,80}\b(?:cerc|navig|ricerc|internet|web\b|rete\b|online|tempo reale|sit[oi]\b|apr(?!il)|consult|verific|controll|guard|fornir)\w*|"
                             r"\b(?:can't|cannot|can not|unable to|don't have access)\b[^.!?\n]{0,80}\b(?:search|brows|internet|web|real.?time|check|look|access|provide)\w*", _I)
_CAMBIANO = re.compile(r"\b(?:orari|prezzi|disponibilita|informazioni|dati|tariffe|costi|offerte|modelli|prices|hours|availability)\b[^.!?\n]{0,50}\b(?:cambi|vari|aggiorn|subi|dipend|chang|vary)\w*", _I)
_NEGOZI = re.compile(rf"\b(?:{lavoro_pc._SITI}|euronics|trony|expert|comet|carrefour|esselunga|conad|coop|lidl|eurospin|leroy(?: merlin)?|brico\w*|obi|feltrinelli|ibs|mondadori|ticketone|ticketmaster|vivaticket|dice|google (?:flights|voli|shopping)|kayak|momondo|expedia|edreams|omio|flixbus|kiwi|pagine ?gialle|pronto ?pro|trovaprezzi|idealo|etsy|ali ?express|"
                     r"temu|shein|asos|h&m|zara|marketplace|mercatino|play store|app store|bing|duckduckgo)\b", _I)
_NOMI_COMUNI = re.compile(r"(?:prime|premium|store|chrome|jack|italia|comune|internet|web|euro|flights|shopping|maps)", _I)
# Le parole che non dicono niente: «ecco dove puoi cercare», «certo, volentieri», «un modello adatto a te».
_NON_DICE = re.compile(r"\b(?:cert[oai]\w*|ecco\w*|come|dove|puoi|potresti|potrai|trov\w+|cerc\w+|ricerc\w+|guard\w+|controll\w+|verific\w+|consult\w+|confront\w+|visit\w+|mi|dispiace|purtroppo|scus\w+|spero|volentieri|ovviamente|naturalmente|sicuramente|tant[oaie]|molt[oaie]|divers[oaie]|"
                       r"vari[oe]?|alcun\w+|qualche|modell[oi]|prodott[oi]|articol[oi]|opzion[ei]|soluzion[ei]|offert[ea]|prezz[oi]|informazion[ei]|aggiornat\w+|dettagli\w*|disponibil\w+|adatt\w+|miglior\w*|giust[oaie]|quest\w+|quell\w+|quel|cosa|cose|anche|oppure|ancora|adesso|subito|facil\w+|semplic\w+|"
                       r"online|sit[oi]|web|internet|negoz\w+|ufficial\w+|esempio|tipo|zona|vicin\w+|fascia|budget|rete|altr[oaie]|avere|aver|essere|sono|sulla|sulle|sugli|della|delle|degli|dalla|nella|nelle|negli|presso|direttamente|preferisci|vuoi|serve|aiut\w+|consigli\w+|sugger\w+|"
                       r"conviene|spess[oa]|buon[aeio]?|bell[aeio]?|interessant\w+|alcuni|occhiata|dai|ampi\w+|scelta|vasta|gamma|assortimento|sconti?|recension[ei]|filtr\w+|barra|parole|chiave|digit\w+|scriv\w+|usa\w*|prova\w*|vai|visita|apri|entra|here|some|places|sure|sorry|find|look|check|search|online|shops?|stores?)\b", _I)
# «Dove lo compro?», «che siti mi consigli?»: il posto e' la risposta.
_CHIEDE_DOVE = re.compile(r"\bdove\b|\b(?:che|qual[ei]|quali|un|il miglior|i migliori|dei) (?:\w+ )?(?:sit[oi]|negoz[io]\w*|app|portal[ei]|piattaform[ae]|canal[ei])\b|\b(?:where|which (?:site|shop|store|app))\b", _I)


def vuota(stato: dict, risposta) -> str:
    """La frase con cui lascia la ricerca all'utente, quando in tutta la risposta non c'e' altro. "" = qualcosa dice."""
    if not isinstance(risposta, str) or not risposta.strip() or len(risposta) > 1500 or "```" in (testo := risposta.split("```scelta")[0]) or re.search(r"https?://|\bwww\.", testo):
        return ""
    from . import da_cercare   # qui: si appoggia a tante altre
    chiesto = _liscio(le_sue_parole(stato))
    testo, pigra = da_cercare.senza_la_resa(testo, chiesto, bool(stato.get("letto_web")))   # «Al momento non ho accesso ai dati aggiornati.», «ti suggerisco di contattare un idraulico della tua zona» (30/12/2026)
    righe = [re.sub(r"^\s*(?:[-*•]+|\d{1,2}[.)])\s+", "", r).replace("*", "").strip() for r in testo.split("\n")]
    if any(n not in chiesto for r in righe for n in re.findall(r"\d+", r)):
        return ""
    lascia, dove = pigra, bool(_CHIEDE_DOVE.search(chiesto))
    pezzi = [x for r in righe for x in ([r] if _NEGOZI.match(r) and len(r) < 120 else _FRASI.split(r))]   # «Amazon: ampia scelta»
    for f in (f for f in pezzi if len(re.findall(r"[^\W\d_]{2,}", f)) > 1 or _NEGOZI.fullmatch(f.strip(" .:")) or re.match(r"(?i)\W*(?:s[iì]|no|yes)\b", f)):
        p = _SENZA.sub(" ", _liscio(f))
        nomi = [n for n in re.findall(r"(?<!^)(?<![:.] )\b[A-ZÀ-Ý][\w'’]{2,}|^[A-ZÀ-Ý][\w'’]{3,}(?=\s[A-Z0-9])", f.strip()) if _liscio(n) not in chiesto and not _NEGOZI.search(_liscio(n)) and not _NON_DICE.fullmatch(_liscio(n)) and not _NOMI_COMUNI.fullmatch(_liscio(n))]
        domanda, non_puo = f.rstrip().endswith("?"), bool(_NON_SA_CERCARE.search(p))
        if nomi or not non_puo and (_SOLO_SUO.search(p) or _A_QUALCUNO.search(p)) or domanda and (_SERVE_DAVVERO.search(p) or re.search(r"\b(?:cosa|what|que|quoi|was)\b", p)):
            return ""
        offre, manda = bool(_SI_OFFRE.search(p) and _DI_CERCARE.search(p)), bool(_GUARDA_TU.search(p) and _TOCCA_A_LUI.search(p))
        if not (non_puo or offre or manda or da_cercare._NON_LO_SO.search(p)) and re.match(r"\W*(?:si|no|yes)\b|.*\bnon\b", p):   # «No.», «non ci sono treni diretti»: e' la risposta
            return ""
        if manda or non_puo or not dove and (_DOVE_STA.search(p) or _NEGOZI.match(p)) or offre:
            lascia = lascia or f.strip()
        elif not (_CAMBIANO.search(p) or domanda):
            if [w for w in re.findall(r"[^\W\d_]{4,}", _NEGOZI.sub(" ", _NON_DICE.sub(" ", p))) if w[:5] not in chiesto]:
                return ""
            lascia = lascia or (f.strip() if not dove and _NEGOZI.search(p) else "")
    return lascia


def _cerca_lui(stato: dict, risposta) -> str:
    """Ha cercato sul web, un pezzo di quello che gli e' stato chiesto non l'ha trovato, e lo lascia all'utente o si offre di cercarlo."""
    if not isinstance(risposta, str) or stato.get("cercato_ancora") and stato.get("vuota_rimandata") or _vale(stato) or "ricerca_web" not in str(stato.get("nomi_attivi") or "") or _VUOLE_SAPERLO.search(_scelto_da_lui(stato)):
        return ""
    from . import basta_cosi, cerco_ancora   # qui: si appoggiano a questo
    if cerco_ancora.li_sa_gia(stato):
        return ""
    passi = [str(p[0]) for p in getattr(stato.get("quaderno"), "passi", None) or ()]
    piatta = _liscio(risposta[:12_000])
    mai_cercato = not any(_SUL_WEB.match(p) for p in passi)
    niente = "" if mai_cercato or stato.get("vuota_rimandata") else vuota(stato, risposta)   # vale anche se l'app ha gia' ricercato da capo: i risultati ci sono, e la risposta non ne dice niente
    if not niente and (stato.get("cercato_ancora") or not (lo_vuole_trovato(stato, _scelto_da_lui(stato)) if mai_cercato else _NON_TROVATO.search(piatta) or _A_MANI_VUOTE.search(piatta) or _CERCA_MEGLIO.search(piatta) and len(_voci(risposta)) < 2)):
        return ""
    frase = niente or next((f for f in _frasi(risposta) if not _SOLO_SUO.search(x := _SENZA.sub(" ", _liscio(f))) and not _A_QUALCUNO.search(x) and (_GUARDA_TU.search(x) and _TOCCA_A_LUI.search(x) or _SI_OFFRE.search(x) and _DI_CERCARE.search(x))), "")
    # Una parola, una rima, un errore si trovano pensando; quello che sta nei file, nei registri o nel Team dell'utente non e' in rete, e le sue parole non escono.
    if not frase or basta_cosi.vuole_un_testo(stato) or basta_cosi._altri_passi(stato) or mai_cercato and (basta_cosi.della_ditta(stato) or basta_cosi.di_testa(le_sue_parole(stato)) or basta_cosi.roba_sua(stato)) or not (cosa := _per_cercare(stato)):
        return ""
    stato["cercato_ancora"] = True
    stato["vuota_rimandata"] = bool(niente) or stato.get("vuota_rimandata", False)
    tieni(stato, risposta)
    letti = " ".join(passi)
    nuovo = next((u for u in (m[0].rstrip(".,;:") for m in re.finditer(r"https?://[^\s<>()\[\]\"'«»*`]+", risposta[:12_000])) if u[:30] not in letti), "")
    fai = f"cerca adesso, ricerca_web {json.dumps({'query': cosa}, ensure_ascii=False)}, e leggi con leggi_pagina_web le pagine buone. Nella risposta metti quello che hai trovato davvero, con il nome, il prezzo se serve e il link." if mai_cercato else \
        f"leggi quella pagina, leggi_pagina_web {json.dumps({'url': nuovo}, ensure_ascii=False)}." if nuovo else "i risultati della ricerca sono gia' qui sopra, e all'utente non ne hai detto niente: rispondi con quello che c'e' scritto li', nomi, prezzi e orari, e se non basta leggi la pagina buona con leggi_pagina_web o cerca con altre parole." if niente else "fai un'altra ricerca_web, precisa, solo su quello che manca, e leggi con leggi_pagina_web la pagina che lo dice."
    if _col_pc(stato):
        fai += " Se le ricerche non rispondono apri il sito giusto nel tuo browser, con pc_browser_apri."
    return _CERCA_TU.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], fai=fai, chiesto=_detto(stato))


# L'elenco dei film l'aveva scritto mentre lavorava («Ecco i film: …», e intanto apriva un'altra pagina), e quello che si scrive li' nella risposta non resta: all'utente e' arrivata solo la domanda, «di che città sei?» (Cinelandia,
# 28/12/2026). Lo stesso quando la risposta torna indietro perche' le mancava un pezzo, e l'AI riscrive solo quello.
_VOCE = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+\S|^\s*\|.*\|\s*$")
_CHIEDE_LUI = re.compile(r"\?|\b(?:ho bisogno di (?:sapere|conoscere)|mi serve|dimmi|fammi sapere|scrivimi|tell me|let me know|i need|dime|dis-moi|sag mir)\b", _I)


def _voci(testo: str) -> list[str]:
    return [r for r in str(testo or "").split("\n") if _VOCE.match(r) and not re.fullmatch(r"[\s|:\-]+", r)]


# «```pc_browser_apri / - url: … / - mano: 1 / - spiegazione: …», un comando in una forma mai vista: non e' un elenco di cose trovate, e all'utente era tornato davanti alla risposta (28/12/2026, con un'AI vera).
# Dopo «^» niente \s: passava da una riga all'altra, e con 12.000 righe vuote il server restava fermo cinque secondi (30/12/2026).
_DATI_DI_UN_COMANDO = re.compile(r"(?im)^[^\S\n]*(?:[-*•]|\d{1,2}[.)])\s+[*_`\"']{0,3}(?:url|mano|browser|spiegazione|etichetta|parametri|parameters|arguments|argomenti|query|azione|funzione|strumento|tool|function|invio|pc)[*_`\"']{0,3}\s*[:=]")


def _e_un_comando(testo: str) -> bool:
    from . import chiamate_scritte   # qui: lui usa gia' questo file
    return bool(_DATI_DI_UN_COMANDO.search(testo) or chiamate_scritte.trova(testo) or any(n in testo for n in chiamate_scritte.NOMI if "_" in n))


def tieni(stato: dict, risposta, intanto: bool = False) -> None:
    """Quello che aveva gia' trovato, prima di rimandarlo indietro, o scritto «intanto» che lavora. Un elenco di cose da fare per l'utente no, e nemmeno un comando."""
    if not isinstance(risposta, str) or intanto and not (_nel_browser(stato) and _vale(stato) and _cerca_e_basta(stato)) or len(_voci(risposta)) < 3 or _e_un_comando(risposta[:20_000]):
        return
    voci = _voci(risposta)
    if len(voci) >= 3 and len(voci) >= len(_voci(stato.get("bozza"))) and not _solo_il_menu(voci) and not any(_TOCCA_A_LUI.search(_liscio(v)) or _SI_OFFRE.search(_liscio(v)) for v in voci):
        stato["bozza"] = risposta


def _solo_il_menu(voci: list[str]) -> bool:
    """«- Orari - Biglietti - Contatti»: le sezioni del sito non sono quello che ha trovato."""
    from . import pagina_del_dato   # qui: lui usa questo file
    nomi = [re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+|^\s*\||\|\s*$", "", v) for v in voci]
    return sum(pagina_del_dato.e_una_sezione(n) for n in nomi) * 2 > len(nomi)


# Un prezzo o un'ora, «mi sono sbagliato», «sono esaurite», «l'ho messo nel carrello»: quella risposta dice gia' il suo, e l'elenco di prima, davanti, la confonde (29/12/2026).
_UN_ESITO = re.compile(r"\bsbagliat\w+|\bmi correggo\b|\besaurit\w+|\bsold out\b|\b(?:e|sono|risulta\w*) (?:chius\w|apert\w)\b|\b(?:nel|al) (?:tuo )?carrello\b|\bho (?:prenotat|comprat|acquistat|ordinat|mess|aggiunt|inviat)\w+|\bpassword\b|\bnessun\w?\b[^.!?\n]{0,40}\b(?:sotto|disponibil\w+|libe?r\w+)", _I)


def _dice_il_suo(stato: dict, risposta: str) -> bool:
    sue = _liscio(_detto(stato))
    for f in _frasi(risposta.split("```scelta")[0]):
        liscia = _liscio(f)
        if not liscia.rstrip("*_ »\")").endswith("?") and (_UN_ESITO.search(liscia) or any(n not in sue for n in re.findall(r"\d{1,2}[:.]\d\d\b|\d+(?:,\d\d)?\s?(?:€|euro\b)|€\s?\d+", liscia))):
            return True
    return False


_IL_MIGLIORE = re.compile(r"\b(?:piu|meno) (?:economic|car[oa]\b|vicin|veloc|bell|convenient|nuov|recent|grand|piccol|alt[oa]\b|bass|corta|corto|lung)\w*|\b(?:il|la|l'|i|le|lo) (?:(?:piu|meno) \w+|miglior\w*|prim[oa]|unic[oa]|sol[oa]|cheapest|best)\b|\b(?:solo|soltanto) un[oa]?\b|\bun[oa] (?:solo|sola|soltanto)\b|\bthe (?:cheapest|best|first)\b", _I)
_DATI_DI = re.compile(r"\d[\d.]*(?:,\d\d?)?\s?(?:€|euro\b)|€\s?\d[\d.]*(?:,\d\d?)?|\b\d{1,2}[:.]\d\d\b(?!\s?(?:€|euro))", _I)
GLI_ALTRI = "Gli altri che ho trovato:"


def con_gli_altri(stato: dict, risposta):
    """L'elenco di quattordici auto e' tornato indietro per un controllo, e alla fine Jack ne racconta una sola: le altre non le vedeva piu' nessuno (30/12/2026, con un'AI vera). Se quella e' una dell'elenco, sotto ci vanno anche le altre."""
    if not isinstance(risposta, str) or not stato.get("bozza") or stato.get("bozza") == risposta or _IL_MIGLIORE.search(_liscio(le_sue_parole(stato))) or _UN_ESITO.search(_liscio(risposta)):
        return risposta
    dati = lambda r: {re.sub(r"[^\d,:]", "", x).removesuffix(",00") for x in _DATI_DI.findall(r)}  # noqa: E731
    senza = lambda t: re.sub(r"```.*?(?:```|$)", " ", str(t), flags=re.S)  # noqa: E731   # i pulsanti non sono cose trovate
    righe = [r for r in _voci(senza(stato["bozza"])) if dati(r)]
    solo = lambda t: re.sub(r"[^a-z0-9]+", " ", _liscio(t)).strip()  # noqa: E731
    nome = lambda r: solo(re.split(r"\s[–—-]\s|:\s|\||\(", re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+|^\s*\|", "", r), maxsplit=1)[0])  # noqa: E731
    qui, dentro = dati(risposta), f" {solo(risposta)} "
    dette = [r for r in righe if dati(r) & qui and len(nome(r)) > 3 and f" {nome(r)} " in dentro]
    if len(righe) < 3 or not dette or len({nome(r) + str(sorted(dati(r))) for r in dette}) != 1 or sum(bool(dati(r)) for r in _voci(senza(risposta))) > 2:
        return risposta
    altre = [r for r in righe if r not in dette]
    da_tabella = lambda r: "- " + " – ".join(c for x in r.strip().strip("|").split("|") if (c := x.strip()))  # noqa: E731
    from . import come_lo_voleva   # qui: usa gia' questo file
    return come_lo_voleva.sopra_la_domanda(risposta, GLI_ALTRI + "\n\n" + "\n".join(da_tabella(r) if r.lstrip().startswith("|") else re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+", "- ", r) for r in altre[:40]))


def ridai(stato: dict, risposta):
    """La risposta che arriva all'utente, con davanti l'elenco gia' trovato se dopo il controllo e' rimasta solo una domanda."""
    if li := _lo_dice_il_sito(stato, risposta):
        return li
    voci = _voci(stato.get("bozza"))
    if not voci or not isinstance(risposta, str) or len(risposta) > 900 or len(_voci(risposta.split("```scelta")[0])) > 1 or not (_CHIEDE_LUI.search(risposta) or _NON_CI_E_ARRIVATO.search(_liscio(risposta))) or _dice_il_suo(stato, risposta):
        return con_gli_altri(stato, risposta)
    solo = lambda t: re.sub(r"[^a-z0-9]+", " ", _liscio(t)).strip()  # noqa: E731
    dentro, nomi = f" {solo(risposta)} ", [n for v in voci if len(n := solo(re.split(r"\s[–—-]\s|:|\||\(", re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+|^\s*\|", "", v), maxsplit=1)[0])) > 3]
    letti = solo(" ".join(str(x) for x in (stato.get("letti_pc") or ())[-20:]))
    if not nomi or any(f" {n} " in dentro for n in nomi) or letti and sum(n in letti for n in nomi) * 2 < len(nomi):   # solo quello che c'era davvero scritto da qualche parte
        return risposta
    righe = str(stato["bozza"]).split("\n")
    prima, ultima = next(i for i, r in enumerate(righe) if r in voci), max(i for i, r in enumerate(righe) if r in voci)
    testa = next((r for r in reversed(righe[:prima]) if r.strip()), "")
    if "```" in testa:
        testa = ""
    if _TOCCA_A_LUI.search(_liscio(testa)) or _NON_CI_E_ARRIVATO.search(_liscio(testa)):
        testa = ""
    return "\n".join([*([testa, ""] if testa else []), *righe[prima:ultima + 1]]).strip() + "\n\n" + risposta.lstrip()


# «Scrivimi 10 volte…», un ritornello, un mantra, quattro clienti di prova tutti uguali: li' la riga che si ripete l'ha voluta lui (29/12/2026).
_UGUALI_APPOSTA = re.compile(r"\b(?:\d{1,3} volte|(?:due|tre|quattro|cinque|dieci|venti|cento|piu|tante) volte|ripet\w+|ritornell\w+|strof\w+|mantra|canzon\w+|filastrocc\w+|ninna ?nann\w+|poesi\w+|preghier\w+|rosario|litani\w+|righe (?:uguali|vuote|identiche|di esempio)|identic\w+|"
                             r"(?:di|per) (?:prova|provare|esempio)|finti|finte|csv|sched[ae] (?:didattic\w+|operativ\w+|per (?:la scuola|bambin\w+|i bambini)|di (?:italiano|matematica|storia|geografia|scienze|inglese|grammatica|lettura|comprensione|esercizi))|(?:una|la|le|due|tre|della|delle) verific(?:a|he)|"
                             r"spazio per (?:rispondere|scrivere|la risposta|le risposte)|\d{1,3} times|repeat\w*|chorus|refrain|worksheet|songs?|poems?|sample (?:rows|data))\b", _I)


def _quante_uguali(stato: dict | None) -> int:
    """Quante righe uguali di fila ci possono stare: tutte, se le ha volute lui; un ritornello, in un testo che ha chiesto; altrimenti nessuna."""
    from . import basta_cosi   # qui: lui usa questo file
    return 0 if stato is None else 10_000 if _UGUALI_APPOSTA.search(_liscio(le_sue_parole(stato))[:1500]) else 6 if basta_cosi.c_e_un_testo(stato) else 0


def senza_ripetizioni(testo, stato: dict | None = None):
    """La stessa riga scritta due volte di seguito, o venti: ne resta una. Nel codice, nelle tabelle, nelle poesie corte, nelle righe vuote da riempire e dove le voleva uguali l'utente no; di una voce di elenco ne restano due
    («- Una compressa dopo colazione» puo' starci due volte)."""
    if not isinstance(testo, str) or len(testo) < 60:
        return testo
    righe, serie, dentro, via, fuori = testo.split("\n"), [], False, set(), []
    for i, riga in enumerate(righe):
        dentro ^= riga.lstrip().startswith("```")
        if not (nuda := " ".join(riga.split())):
            continue
        if not dentro and serie and serie[-1][0] == nuda:
            serie[-1][1].append(i)
        else:
            serie.append(("" if dentro else nuda, [i]))
    serie = [(1 + bool(_VOCE.match(righe[dove[0]])), dove) for nuda, dove in serie if len(dove) > 1 and len(nuda) >= 30 and not nuda.startswith(("|", "```")) and re.search(r"[^\W\d_]{3}", nuda)]
    if serie and (libere := _quante_uguali(stato)) < 10_000:
        via = {i for quante, dove in serie if len(dove) > max(quante, libere) for i in dove[quante:]}
    for i, riga in enumerate(righe):
        if i not in via:
            fuori.append(riga)
            continue
        while fuori and not fuori[-1].strip():
            fuori.pop()
    return "\n".join(fuori)


# «Provo a cercare su un altro sito. ``` Non sono riuscito a trovare… Le opzioni sono: - **…** ```»: la risposta vera era chiusa in un riquadro da copiare, sotto un passo mai fatto (28/12/2026).
_UN_RIQUADRO = re.compile(r"(?s)\A(?P<prima>[^`]{0,900}?)\n?[ \t]*```(?:testo|text|markdown|md)?[ \t]*\n(?P<dentro>[^`]{80,12000}?)\n[ \t]*```(?P<dopo>\s*(?:\n[ \t]*```(?:scelta|suggerimenti)\b.{0,2000})?)\Z")
_PASSO_ANNUNCIATO = re.compile(r"(?im)(?:^|(?<=[.!?:…]\s))(?:(?:ora|adesso|intanto|nel frattempo|ok|bene)[ ,]{1,2})?(?![^.!?…\n]{0,200}\b(?:se|quando|appena|solo|soltanto|dopo|finch[eé]|una volta|dimmi|dici|dai|ogni)\b)(?:provo|riprovo|cerco(?!\s(?:(?:un[ao]?|in)\s)?(?:stanza|casa|appartamento|monolocale|bilocale|trilocale|lavoro|coinquilin\w|inquilin\w|camera|badante|baby-?sitter|colf|tata|soci[oa]?|personale|camerier\w|commess\w|cuoc\w|operai\w?|affitto|urgentemente)\b"
                               r"(?![^.!?…\n]{0,200}\b(?:sit[oi]|web|online|anche|ancora|altr\w+|su)\b))|cerchiamo|apro|apriamo|controllo(?!\s(?:(?:di(?!\snuovo)|del|dell[oa]|dei|degli|delle|passaporti|accessi|bagagli|qualità|documenti)\b|dell['’]))|verifico|guardo|leggo|passo a|vado a|procedo|torno (?:su|a|al|alla)|"
                               r"(?:sto|stiamo) (?:gia |già |ancora )?(?:cercando|controllando|verificando|guardando|aprendo|leggendo|provando))\b[^.!?…\n]{0,200}[.!…]+[ \t]*")


def scritto_li(stato: dict, frase: str, testi=()) -> bool:
    """Le parole di un annuncio letto li', o un orario e un prezzo della pagina che l'utente non aveva detto: e' la risposta, non un passo annunciato (29/12/2026)."""
    solo = lambda t: re.sub(r"[^a-z0-9]+", " ", _liscio(t)).strip()  # noqa: E731
    nuda, letti = solo(frase), [str(t)[:60_000] for t in (*(stato.get("letti_pc") or ())[-8:], *list(testi)[-8:])]
    if len(nuda.split()) >= 4 and any(nuda in solo(t) for t in letti):
        return True
    sue = _detto(stato)
    return any(n not in sue and any(n in t for t in letti) for n in re.findall(r"\d{1,2}[:.]\d\d\b|\d+,\d\d\b|\d{3,}", frase))


def in_chiaro(stato: dict, risposta):
    """La risposta finale di un lavoro nel browser: fuori dal riquadro se ci si e' chiusa dentro da sola, e senza «sto cercando su altri siti» quando non sta piu' cercando niente."""
    if not isinstance(risposta, str) or not _nel_browser(stato) or not _vale(stato) or _SI_SCRIVE.search(_liscio(_detto(stato))):
        return risposta
    if (m := _UN_RIQUADRO.match(risposta)) and len(_voci(m["dentro"])) >= 2 and (not m["prima"].strip() or _PASSO_ANNUNCIATO.search(m["prima"])):
        risposta = m["dentro"].strip() + ("\n\n" + m["dopo"].strip() if m["dopo"].strip() else "")
    if "```" in risposta.replace("```scelta", "").replace("```suggerimenti", "") and risposta.count("```") % 2:
        return risposta
    corta = risposta if _aspetta_lui(stato) else _PASSO_ANNUNCIATO.sub(lambda m: m[0] if scritto_li(stato, m[0]) else "", risposta)   # «Accedi tu, intanto apro gli ordini»: li' va avanti davvero
    return re.sub(r"\n{3,}", "\n\n", corta).strip() if corta != risposta and len(re.sub(r"(?s)```.*", "", corta).strip()) >= 60 else risposta


# «Il sito ha bloccato l'operazione», e invece aveva detto di no l'utente, nella scheda di conferma (27/12/2026).
_COLPA_DI_ALTRI = re.compile(r"(?i)\b(?:bloccat[oa]|impedit[oa]|rifiutat[oa]|negat[oa]|respint[oa]|non\s(?:(?:ha|è stat[oa]|mi ha|me l'ha|mi è stat[oa])\s)?(?:consentit|permess|autorizzat)[oa]|non\s(?:me\slo\s|mi\s)?(?:consente|permette|autorizza))\b")
_L_HA_DETTO_LUI = re.compile(r"(?i)\b(?:hai|avevi|avete|tuo no|tuo rifiuto|su tua|da te)\b")
_HAI_DETTO_DI_NO = "Mi sono fermato perché hai detto di no."


# Il modulo l'ha gia' mandato l'app, col suo permesso, e la risposta dice ancora «controlla e clicca su «Invia» quando vuoi»: chi ci crede lo manda due volte (30/12/2026).
_PREMILO = re.compile(r"\b(?:clicc\w+|prem(?:i|ere|ete|a|endo)|schiacc\w+|tocc(?:a|are|ate)|pigi\w*|click\w*|press|tap|hit|haz clic|puls(?:a|ar|e)|presion\w+|appuy\w+|cliqu\w+|klick\w*|druck\w*|carreg\w+|toque)\b", _I)
_MANDALO = re.compile(r"\b(?:invia(?:re|rl[oa]|l[oa])?|manda(?:re|rl[oa]|l[oa])?|spedi(?:sci|re|rl[oa])|conferma(?:re|rl[oa]|l[oa])?|send|submit|envia\w*|envoy\w+|(?:ab)?senden|abschicken)\b.{0,14}\b(?:modulo|messaggio|richiesta|prenotazione|ordine|iscrizione|quando vuoi|form|message|request|"
                      r"booking|order|formulario|mensaje|solicitud|reserva|formulaire|demande|formular|nachricht|anfrage|mensagem|pedido)\b", _I)
_NON_ANCORA = re.compile(r"\bnon (?:(?:l'|lo |la )?ho|e|sono) (?:ancora )?(?:stat[oa] )?(?:inviat|mandat|spedit|premut|cliccat|confermat|prenotat)\w*|\b(?:not|haven't) (?:yet )?(?:been )?(?:sent|submitted|pressed)\b", _I)
_L_HO_PREMUTO = re.compile(r"\b(?<!non )(?<!non l')(?:ho|abbiamo|i|i have|i've|he|j'ai|ich habe)\s+(?:gia |appena |poi |already |just |ya |deja )?(?:cliccat|premut|schiacciat|toccat|pigiat|inviat|mandat|spedit|confermat|clicked|pressed|sent|submitted|pulsado|enviado|clique|appuye|envoye|geklickt|gedruckt|gesendet)\w*", _I)
_UN_ALTRO = re.compile(r"\b(?:un altro|un'altra|di nuovo|another|again|otr[oa]|un autre|une autre|noch ein\w*|outr[oa])\b", _I)


def _premuto_da_me(stato: dict) -> tuple[str, dict | None] | None:
    """(il pulsante che in questa risposta ha mandato via il lavoro, quello che ha detto il sito: None se non ha detto niente); None se non ce n'e', se il sito non l'ha preso o se dopo ha scritto dell'altro."""
    if stato.get("rifiutato") or stato.get("detto_no") or not stato.get("fatti_pc"):
        return None
    from . import gia_concluso, ha_risposto   # qui: si appoggiano a tante altre
    r = next((x for x in reversed(gia_concluso._di(gia_concluso._chat(stato))) if x["dice"] and x["turno"] == stato.get("turno_suo")), None)
    for nome, a, esito in reversed(stato["fatti_pc"]):
        if nome in ("pc_browser_scrivi", "pc_scrivi", "pc_scrivi_elemento"):   # un altro modulo: quel «clicca su «Invia»» puo' essere suo
            return None
        if nome not in ("pc_browser_clicca", "pc_clicca_elemento"):
            continue
        try:
            voce = pc_pagina.nome_pulito(json.loads(m[1])) if (m := re.search(r'"nome": ("(?:[^"\\]|\\.){1,200}")', str(a))) else ""
        except ValueError:
            voce = ""
        if r and (voce == pc_pagina.nome_pulito(r["bottone"]) or r["dice"][0][:60] in str(esito)):
            return pc_pagina.nome_pulito(r["bottone"]), r
        if voce and ha_risposto.finale(voce):   # la pagina dopo ha un altro pulsante con lo stesso nome: puo' essere il secondo passo, e resta com'e'
            return None if re.match(r"\s*(?:NON |Errore|FERM|PAUSA|BLOCCAT|L'utente NON)", str(esito)) or "SENZA EFFETTO" in str(esito)[:300] or stato.get("senza_conferma") != voce and re.search(rf"pulsante: {re.escape(voce)}(?!\w)", str(esito)) else (voce, None)
    return None


def gia_premuto(stato: dict, risposta):
    """Al posto della frase che gli dice di premere «Invia», quello che e' successo."""
    if not isinstance(risposta, str) or len(risposta) > 6000 or not (_PREMILO.search(piatta := _liscio(risposta)) or _MANDALO.search(piatta) or _NON_ANCORA.search(piatta)) or not (fatto := _premuto_da_me(stato)):
        return risposta
    from . import gia_concluso, note_tradotte
    quale, r = fatto
    if r:
        vero = re.sub(r"^\w+, (\w)", lambda m: m[1].upper(), gia_concluso._racconta([r], note_tradotte._che_lingua(f"{risposta}\n{_detto(stato)}") or "it", False))
    else:
        vero = f"Attenzione: ho premuto «{quale}», ma una conferma non l'ho vista. Controlla che sia andato a buon fine."
    suo, corto = re.compile(rf"(?<!\w){re.escape(quale)}(?!\w)"), pc_pagina.corto(quale)
    righe, detto, dentro = [], False, False
    for riga in risposta.split("\n"):
        dentro ^= riga.lstrip().startswith("```")
        frasi = []
        for f in [riga] if dentro else re.split(r"(?<=[.!?])\s+", riga):
            piatta, nominato = _liscio(f), any(pc_pagina.corto(n) == corto for n in _FRA_VIRGOLETTE.findall(f)) or bool(suo.search(f))
            if dentro or _L_HO_PREMUTO.search(piatta) or _UN_ALTRO.search(piatta) or not (nominato and _PREMILO.search(piatta) or _MANDALO.search(piatta) or _NON_ANCORA.search(piatta)):
                frasi.append(f)
            elif not detto:
                frasi.append(vero)
                detto = True
        righe.append(" ".join(frasi))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip() if detto else risposta


def ha_detto_no(stato: dict, risposta):
    """Dopo un «No» sulla scheda del permesso: la colpa non e' del sito."""
    risposta = gia_premuto(stato, risposta)
    if not stato.get("detto_no") or not isinstance(risposta, str) or len(risposta) > 6000 or not _COLPA_DI_ALTRI.search(risposta):
        return risposta
    righe, detto, dentro = [], bool(re.search(r"(?i)\bhai detto (?:di )?no\b|\bnon hai dato il permesso\b", risposta)), False
    for riga in risposta.split("\n"):
        dentro ^= riga.lstrip().startswith("```")
        if dentro or not _COLPA_DI_ALTRI.search(riga):
            righe.append(riga)
            continue
        frasi = []
        for f in re.split(r"(?<=[.!?])\s+", riga):
            if _COLPA_DI_ALTRI.search(f) and not _L_HA_DETTO_LUI.search(f):
                if detto:
                    continue
                f, detto = _HAI_DETTO_DI_NO, True
            frasi.append(f)
        righe.append(" ".join(frasi))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip() or _HAI_DETTO_DI_NO


def _incantata(stato: dict, risposta) -> str:
    """Un'AI piccola s'e' incantata sulla stessa riga («…quindi ho guardato su idealo.it», venti volte: 28/12/2026), e la risposta non c'e'."""
    if not isinstance(risposta, str) or stato.get("incantata") or len(risposta) - len(corta := senza_ripetizioni(risposta, stato)) < 200 or len(_voci(corta)) > 2 or len(corta) > 600:
        return ""
    stato["incantata"] = True
    return ("(Controllo automatico di Jack, non dell'utente) Hai ripetuto tante volte la stessa riga, e la risposta non c'e'. L'utente ha chiesto "
            f"«{_detto(stato)}»: rispondi adesso con quello che hai letto qui sopra, una volta sola. Se ti manca un pezzo, leggi prima la pagina che lo dice.")


# «Che film danno stasera?», e come risposta un pezzo di programma che apre il sito: per chi legge non e' successo niente (28/12/2026).
_RIQUADRO = re.compile(r"```(?!\s*(?:scelta|suggerimenti|mermaid)\b).*?(?:```|\Z)", re.S)
_CODICE = ("(Controllo automatico di Jack, non dell'utente) Hai scritto del codice, e l'utente voleva il risultato: «{chiesto}». Nel browser ci lavori tu, con gli strumenti: pc_browser_apri, pc_browser_clicca, pc_browser_scrivi, "
           "pc_browser_leggi. Vai avanti adesso da dove sei, e poi rispondi col risultato, senza codice.")


def _solo_codice(stato: dict, risposta) -> str:
    """In un lavoro nel browser la risposta e' un riquadro di codice e poco altro."""
    if not isinstance(risposta, str) or "```" not in risposta or stato.get("solo_codice") or not _vale(stato) or _aspetta_lui(stato):
        return ""
    chiesto, fuori = estranei.chiesto(stato), _RIQUADRO.sub(" ", risposta)
    if fuori == risposta or len(" ".join(fuori.split())) > 220 or _UN_DATO.search(fuori) or "?" in fuori or chiamate_scritte.VUOLE_CODICE.search(_scelto_da_lui(stato)) or lavoro_pc._CODICE.search(chiesto) or not (_nel_browser(stato) or sul_web(chiesto)):
        return ""
    stato["solo_codice"] = True
    return _CODICE.format(chiesto=_detto(stato))


# ucicinemas.it non l'ha fatto entrare, ha cercato una volta altrove, e all'utente e' arrivato solo «a che città ti riferisci?»: ne' una parola sul sito, ne' un film (28/12/2026, con un'AI vera).
_DEL_MURO = re.compile(r"\bnon (?:mi |ci )?(?:(?:fa|lascia|ha fatto|ha lasciato|permette|consente) (?:di )?(?:entrare|leggere|aprire|vedere)|si apre|risponde|funziona|(?:e|era) (?:raggiungibil|accessibil|disponibil)\w+)|\b(?:blocc|rifiut|imped|negat)\w*|\b(?:blocked|denied|refus\w+|unreachable|not (?:letting|reachable|accessible|available))\b", _I)
_SOLO_LA_DOMANDA = ("(Controllo automatico di Jack, non dell'utente) L'utente vede solo questa risposta, e qui c'e' soltanto una domanda: non sa che {sito} non ti ha fatto entrare, e di quello che voleva («{chiesto}») non ha visto niente. "
                    "Prima di chiedergli qualcosa cerca ancora, adesso, quello che si puo' sapere senza di lui: ricerca_web {cosa} (con parole diverse da quelle gia' usate, anche senza il nome del sito), e leggi con leggi_pagina_web la pagina buona. Poi rispondi con tre cose: in una riga che {sito} non ti ha "
                    "fatto entrare, quello che hai trovato, coi nomi e da dove viene, e per ultima la domanda.")


def _domanda_e_basta(stato: dict, risposta) -> str:
    """Il sito che voleva l'utente non fa entrare Jack, e la risposta e' solo una domanda: una volta, si cerca quello che si puo' sapere senza chiederlo a lui."""
    if not isinstance(risposta, str) or stato.get("domanda_e_basta") or not _muri(stato) or not _vale(stato) or not _cerca_e_basta(stato) or _voci(stato.get("bozza")) or "ricerca_web" not in str(stato.get("nomi_attivi") or ""):
        return ""
    detta = risposta.split("```scelta")[0]
    if len(detta) > 450 or len(_voci(detta)) > 1 or not _CHIEDE_LUI.search(risposta) or _DEL_MURO.search(_liscio(detta)):
        return ""
    stato["domanda_e_basta"], sito = True, sorted(_muri(stato))[0]
    return _SOLO_LA_DOMANDA.format(sito=sito, chiesto=_detto(stato), cosa=json.dumps({"query": _per_cercare(stato, sito)}, ensure_ascii=False))


# ------------------------------------------------------------------ «guarda su forumfaro.test»: la risposta sta scritta li', e l'AI l'ha detta a memoria

QUANTE_LI = 3   # quante pagine del sito apre l'app, una dopo l'altra: «Caldaie», poi «Errore E04 come si risolve?»
_NOTA_LI = ("(Controllo automatico di Jack, non dell'utente) L'utente ha detto in che sito guardare, e di quello che stai per rispondere in quelle pagine non c'e' scritto niente. Apri quella che parla di quello che ha chiesto: {fai}. "
            "Poi rispondi con quello che c'e' scritto li': l'utente ha chiesto «{chiesto}».")


def _voci_del_sito(testo) -> list[str]:
    """«2. link: Caldaie» → «Caldaie»."""
    return re.findall(r"(?m)^\d{1,3}\. [^:\n]{2,30}: ([^\n]{1,300})", str(testo)[:60_000])


def _righe_del_sito(testo) -> list[str]:
    """Le parole del sito, senza i numeri e le istruzioni che ci mette l'app."""
    _testa, segno, dentro = str(testo)[:60_000].partition("CHE COSA C'E' SCRITTO:")
    return [r for r in ((r.strip() for r in dentro.split("\n")) if segno else (r[1:].strip() for r in str(testo)[:60_000].split("\n") if r.startswith("·"))) if r]


def _letti_li(stato: dict) -> list[str]:
    """Quello che ha letto nel sito che ha nominato lui."""
    sito = lavoro_pc._INDIRIZZO.search(le_sue_parole(stato))
    casa = _casa(sito[0].rstrip(".,;:!?)")) if sito else ""
    return [str(t) for t in (stato.get("letti_pc") or ())[-12:] if casa and casa in str(t)[:600].lower()]


def _parole_di(testo) -> set[str]:
    return {p[:5] for p in re.findall(r"[a-z]{4,}", _liscio(str(testo)[:60_000])) if p not in lavoro_pc._PAROLE_COMUNI}


def _chiesto_li(stato: dict) -> str:
    """Quello che voleva sapere, senza «guarda su forumfaro.test»."""
    return lavoro_pc._INDIRIZZO.sub(" ", re.sub(r"\b(?:guard|cerc|controll|vedi|legg)\w*", " ", _liscio(le_sue_parole(stato))[:1500]))


# «I prezzi sono nella pagina dei biglietti.»: dice dove, e la pagina non l'ha aperta. A chi ha chiesto dove, e' gia' la risposta.
_SOLO_DOVE = re.compile(r"\b(?:e|sono|sta|stanno|c'e|ci sono|trov\w+|ved\w+|legg\w+|\w{4,12}at[aeio]|scritt\w|is|are|find|see|listed|ist|sind|steh\w*|findest|est|sont|trouv\w+|esta\w*|encuentr\w+|encontr\w+|fica\w*)\b[^.!?:\n]{0,60}?\b(?:nell[ae]|all[ae]|sull[ae]|dall[ae]|nel|al|in the|on the|auf der|in der|sur la|dans la|en la|na) (?:pagin\w|sezion\w|sched\w|voce|menu|page|section|seite|rubrique|seccion|secao)\b", _I)
_CHIEDE_IN_CHE_PAGINA = re.compile(r"\b(?:dove|(?:che|qual[ei]|quante) (?:pagin\w|sezion\w|parte|menu|voci)|where|wo|ou|donde|onde)\b", _I)


def _dice_dove(stato: dict, risposta: str) -> bool:
    return bool(_SOLO_DOVE.search(_liscio(risposta))) and len(_frasi(risposta)) < 3 and not re.search(r"\d", risposta) and not _CHIEDE_IN_CHE_PAGINA.search(_liscio(_chiesto_li(stato)))


def _non_sta_li(stato: dict, risposta) -> int:
    """2 = di quello che dice, in quelle pagine non c'e' quasi una parola, o dice solo dove guardare; 1 = uguale, ma e' corta («Costa 12 €.»), o non l'ha trovato. 0 = viene da li', o non si capisce: una domanda, un sito in un'altra lingua."""
    from . import note_tradotte, prezzi_letti, tappe   # qui: si appoggiano a tante altre
    if not isinstance(risposta, str) or "```" in risposta or not (letti := _letti_li(stato)) or not _vale(stato) or not _cerca_e_basta(stato) or _aspetta_lui(stato) or tappe.attive(stato):
        return 0
    piatta, scritte = _liscio(risposta[:12_000]), "\n".join(x for t in letti for x in (*_voci_del_sito(t), *_righe_del_sito(t)))
    if piatta.rstrip("*_ »\")").endswith("?") or note_tradotte._che_lingua(scritte) != note_tradotte._che_lingua(risposta):
        return 0
    if _NON_TROVATO.search(re.sub(r"\bnon (?:funziona|risponde|si apre)\b", " ", piatta)):
        return 1
    if (frasi := _frasi(risposta)) and (_dice_dove(stato, risposta) or len(lasciate(stato, risposta)) >= len(frasi)):   # «La soluzione la trovi nella sezione «Caldaie»»: non e' ancora una risposta
        return 2
    numeri = lambda t: set(re.findall(r"\d+[.,:]\d+|\d{2,}", str(t)))  # noqa: E731
    sue = le_sue_parole(stato)
    nuove = _parole_di(risposta) - _parole_di(sue)
    # un prezzo che non sta scritto da nessuna parte non viene da li'; se tornano (letti, o la somma di quelli letti) la risposta va bene
    if not prezzi_letti.inventati(stato, risposta) and (len(nuove) < 2 or re.search(r"\d\s?(?:€|euro\b)|[€$£]\s?\d", piatta) or (numeri(risposta) - numeri(sue)) & numeri("\n".join(letti))
                                                        or len(nuove & _parole_di(scritte)) * 4 >= len(nuove)):
        return 0
    return 2 if len(nuove) > 3 else 1


def _guarda_li(stato: dict, risposta) -> str:
    """La pagina del sito che parla di quello che ha chiesto, da aprire prima di rispondere. "" = la risposta viene da li', o dice gia' lei quale (la preme il resto di manca), o non si capisce."""
    if stato.get("guardato_li", 0) >= QUANTE_LI or not _non_sta_li(stato, risposta) or any(_pulsante(stato, f) for f in lasciate(stato, risposta)) or not (fai := al_posto_suo.dove_guardare(stato, _chiesto_li(stato)) or _dice_dove(stato, risposta) and al_posto_suo.dove_guardare(stato, risposta)) or fai[0] != "pc_browser_clicca" or _gia_aperta(stato, fai[1]["nome"]):
        return ""
    stato["guardato_li"] = stato.get("guardato_li", 0) + 1
    return _NOTA_LI.format(fai=_da_fare(stato, *fai), chiesto=_detto(stato))


def _lo_dice_il_sito(stato: dict, risposta) -> str:
    """La pagina giusta e' aperta, e l'AI racconta ancora un'altra cosa: le righe del sito, com'erano. "" = non e' quel caso, o la pagina e' lunga."""
    if not stato.get("guardato_li") or not (quanto := _non_sta_li(stato, risposta)):
        return ""
    from . import note_tradotte, pagina_del_dato   # qui: usano questo file
    testo = _letti_li(stato)[-1]
    titolo, righe = pagina_del_dato._TITOLO.search(testo[:600]), _righe_del_sito(testo)
    nome = _parole_di(re.split(r"\s[-–—|·]\s", titolo[1])[0]) if titolo else set()
    comuni = nome & _parole_di(_chiesto_li(stato))
    prezzi = bool(lavoro_pc._PREZZO.search(le_sue_parole(stato))) and any(re.search(r"\d\s?(?:€|euro\b)|[€$£]\s?\d", r) for r in righe)   # «quanto costa?», e la pagina si chiama «Prezzi»
    if not titolo or len(comuni) < 2 and (not comuni or comuni != nome) and not prezzi or len(righe) > 12 or len(" ".join(righe).split()) < 6:
        return ""
    testa = f"Nella pagina «{re.sub('[«»]', '', titolo[1])}» c'è scritto:"
    lingua = note_tradotte._che_lingua(le_sue_parole(stato))
    # «Non ho trovato un prezzo per i cani»: nella pagina i cani non ci sono davvero, e questo l'utente lo deve sapere
    vero = bool(_NON_TROVATO.search(_liscio(risposta[:600]))) and any(not (prezzi and lavoro_pc._PREZZO.search(p)) for p in (_parole_di(risposta) & _parole_di(_chiesto_li(stato))) - _parole_di(testo))
    corta = vero or quanto == 1 and len(comuni) < 2 and not prezzi and not re.search(r"\b(?:trov(?:i|a|ano|erai|ate)|sezion\w|pagin\w|sit[oi])\b", _liscio(risposta[:600]))   # «non ho trovato niente», «la trovi nella sezione «Caldaie»», sopra alla pagina che ne parla proprio
    return (f"{risposta.rstrip()}\n\n" if corta else "") + (note_tradotte.tradotta(testa, lingua) or testa if lingua else testa) + "\n\n" + "\n".join(f"- {r[:300]}" for r in righe)


_SOLO_UN_SI = re.compile(r"^\W*(?:(?:si|no|ok(?:ay)?|va bene|benissimo|bene|certo|perfetto|vai|procedi|d'accordo|volentieri|esatto|giusto|grazie|mille|tante|yes|sure|please|pure|allora|dai|jack|per favore|per piacere|fallo|falla|fai|fammelo|aprilo|aprila)\b\W{0,4}){1,6}$")


_NOTA_SI = ("(Controllo automatico di Jack, non dell'utente) Gli avevi chiesto «{offerta}», e l'utente ha risposto «{chiesto}»: glielo stai chiedendo un'altra volta («{frase}»). Fallo adesso coi tuoi strumenti, senza rifare il lavoro di prima, che e' finito. "
            "Poi rispondi con quello che hai fatto, in una frase; se non si puo' fare, di' perche'.")


def _ha_detto_di_si(stato: dict) -> str:
    """Quello che Jack aveva offerto a lavoro finito, se l'utente ha detto di sì. "" = no."""
    from . import dopo_la_domanda   # qui: anche lui guarda le richieste
    if not dopo_la_domanda.gia_finito(stato):
        return ""
    righe = [r for r in str((stato.get("detti_prima") or [("", "")])[-1][1]).splitlines() if "?" in r]
    return " ".join(re.sub(r"[«»]", "", righe[-1]).split())[-240:] if righe else ""


def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per farlo adesso, "" se va bene cosi'."""
    if nota := _incantata(stato, risposta) or _solo_codice(stato, risposta) or da_leggere(stato, risposta) or _da_compilare(stato, risposta) or _cerca_lui(stato, risposta) or _domanda_e_basta(stato, risposta) or _prima_cerca(stato, risposta) or _guarda_li(stato, risposta):
        return nota
    if not isinstance(risposta, str) or stato.get("lo_fa_jack", 0) >= VOLTE or not _vale(stato) or _aspetta_lui(stato) or not (frasi := lasciate(stato, risposta)):
        return ""
    stato["lo_fa_jack"] = stato.get("lo_fa_jack", 0) + 1
    tieni(stato, risposta)
    frase, fai = next(((f, x) for f in frasi if (x := _pulsante(stato, f) or _sito(stato, f))), (frasi[0], None))   # quella che dice gia' dove andare
    from . import basta_cosi   # qui: si appoggia a questo
    sua = not _nel_browser(stato) and basta_cosi.roba_sua(stato)
    if not fai and (offerta := _ha_detto_di_si(stato)):   # «il file è pronto: vuoi che lo apra?», «sì»: ripeteva la domanda, e l'app cercava «sì» sul web (30/12/2026)
        return _NOTA_SI.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], offerta=offerta, chiesto=_detto(stato))
    if (not fai or _a_memoria(stato, fai)) and _cerca_e_basta(stato) and not _nel_browser(stato) and not stato.get("cercato_sul_web") and not sua and (cosa := _per_cercare(stato)):   # vuole sapere una cosa, e nessuno ha detto dove sta
        stato["cercato_sul_web"], fai = True, ("pc_browser_apri", {"url": cosa, "mano": 1, "spiegazione": "Cerco sul web…"})
    aperta = next((n for f in frasi if _gia_aperta(stato, n := _nominato(stato, f)[1])), "") if not fai else ""
    if not fai and aperta and (mano := _non_letta(stato)):   # l'ha aperta, e ne ha visto solo un pezzo
        fai = ("pc_browser_leggi", {"mano": mano})
    if fai:
        come = f"Fallo adesso: {_da_fare(stato, *fai)}."
    elif aperta:
        come = f"La pagina «{re.sub('[«»]', '', aperta)}» l'hai gia' aperta e letta: quello che c'e' scritto e' qui sopra. Rispondi adesso con quello, senza riaprirla."
    elif _muri(stato):
        come = f"{' e '.join(sorted(_muri(stato)))} non ti fa entrare: cerca la stessa cosa altrove adesso, con ricerca_web o aprendo un altro sito con pc_browser_apri."
    elif mano := _davanti(stato)[0]:
        come = f"Fallo adesso nella pagina aperta, mano {mano}: pc_browser_clicca, pc_browser_scrivi, pc_browser_leggi."
    elif url := _era_su(stato):
        come = f"Fallo adesso: {_da_fare(stato, 'pc_browser_apri', {'url': url, 'mano': 1, 'spiegazione': 'Riapro la pagina'})}."
    elif sua:   # un file, un programma, un messaggio: in un sito non c'e'
        come = "Fallo adesso coi tuoi strumenti."
    else:
        come = "Comincia adesso: apri il sito con pc_browser_apri e lavora li' dentro con pc_browser_clicca, pc_browser_scrivi e pc_browser_leggi."
    return _NOTA.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], come=come, chiesto=_detto(stato))


# ------------------------------------------------------------------ «guidami a…»: con un PC si fa nel browser di Jack

_GUIDAMI = re.compile(r"\b(?:guid(?:ami|aci|armi)|accompagn(?:ami|aci|armi)|aiut(?:ami|aci|armi) a|fammi vedere come|mostrami come|dammi una mano a|portami (?:a|alla|al|sul)|guide me|walk me through|help me|show me how to|guiame|ayudame a|guide-moi|aide-moi a|hilf mir|fuhre? mich|"
                      r"me guie|me ajud[ae] a)\b", _I)
_COSE_DEL_WEB = re.compile(
    r"\btren[oi]\b|\bvol[oi]\b|\baere[oi]\b|\btraghett[oi]\b|\bpullman\b|\bautobus\b|\bhotel\b|\balbergh?[oi]\b|\bb ?& ?b\b|\b(?:in affitto|affittare|noleggi\w+)\b|\bbigliett[oi]\b|\bconcert[oi]\b|\bcinema\b|\bfilm\b|\bmuseo?\b|\bpassaporto\b|\bpatente\b|\bcarta d'identita\b|\bspid\b|"
    r"\bisee\b|\bbollo\b|\bmult[ae]\b|\bbollett[ae]\b|\babbonament\w+|\baccount\b|\biscri(?:ver|zion)\w+|\bregistrar\w+|\bdisdi\w+|\bdisdett\w+|\bdisiscri\w+|\brimbors\w+|\breso\b|\bspedizion\w+|\bpacco\b|\bprenota\w*|\bcomprar\w*|\bacquistar\w*|\bordinar\w* (?:un|una|il|la|le|i|da|su|dei|delle)\b|\boffert[ae]\b|"
    r"\bprezz[oi]\b|\bquanto costa\w*|\borari[o]?\b|\bmeteo\b|\bprevisioni\b|\bannunci[o]?\b|\busat[oaie]\b|\bconcors[oi]\b|\bbando\b|\bnumero di telefono\b|\brecension\w+|\bsul sito\b|\bnel sito\b|\bonline\b|\bflight\w*|\btrain\w*|\bticket\w*|\bbook a\b|\bsubscription\b|\bvuelo\w*|\bbillet\w*|\bentradas\b|\bflug\w*|\bzug\b|\bpassagem\b", _I)


_SI_SCRIVE = re.compile(r"\b(?:scriver\w*|scrivi|preparar\w*|buttar\w* giu|write|draft|redact\w*|redig\w*)\s+(?:\w+\s+){0,2}(?:disdett\w+|letter\w+|mail|email|e-mail|reclam\w+|ricors\w+|raccomandat\w+|pec|curriculum|cv|tesin\w+|tem[ai]|discors\w+|messaggi\w*|testo|relazion\w+)\b", _I)
_FAMMI_VEDERE = re.compile(r"\b(?:fammi vedere|mostrami|voglio vedere|vorrei vedere|show me|let me see)\b", _I)


def sul_web(testo) -> bool:
    """«Guidami a trovare un treno per domani», «fammi vedere quanto costa Spotify», «prendi una chiave API da OpenRouter e mettila su Render»: un lavoro da fare nel browser. «Guidami a fare il pane» no, e
    nemmeno chi vuole sapere dove cliccare."""
    if not isinstance(testo, str) or not testo.strip() or len(testo) > 1500 or guida.fa_da_se(testo):
        return False
    from . import cerca_bene   # qui, perche' anche lui usa questo
    if guida_strade.chiave_da_un_sito(testo) and not cerca_bene._SI_COSTRUISCE.search(testo):   # «API» da sola vuol dire codice, e a chi dava due siti e una chiave si chiedeva «Posso usare mouse e tastiera?» (31/12/2026)
        return True
    if lavoro_pc._CODICE.search(testo):
        return False
    if cerca_bene._SI_COSTRUISCE.search(testo) or _SI_SCRIVE.search(t := _liscio(testo)):   # «guidami a scrivere una funzione che trova un treno», «…a scrivere la disdetta»: si scrive, non si naviga
        return False
    if _FAMMI_VEDERE.search(t) and da_guardare(testo):
        return True
    return bool(_GUIDAMI.search(t)) and bool(_COSE_DEL_WEB.search(t) or lavoro_pc._INDIRIZZO.search(testo) or re.search(lavoro_pc._SITI, t, _I) or guida_strade.sito(testo))


def da_guardare(testo) -> str:
    """«Fammi vedere quanto costa un abbonamento a Spotify»: una cosa che vedono tutti, nel sito di chi la vende. L'indirizzo da aprire; "" = non si sa, o e' una cosa sua («il mio abbonamento»)."""
    if not isinstance(testo, str) or not 5 < len(testo) <= 400 or lavoro_pc._BROWSER_SUO.search(testo) or lavoro_pc._CODICE.search(testo) or not (s := guida_strade.sito(testo)):
        return ""
    resto = f"{testo[:s[2][0]]} {testo[s[2][1]:]}"
    if not lavoro_pc._LO_VEDE_CHIUNQUE.search(resto) or lavoro_pc._E_ROBA_SUA.search(resto) or lavoro_pc._ANCHE_SUL_PC.search(resto) or s[0] in guida_strade._ANCHE_COSE and not re.match(r"(?i)\s*(?:su|sul|da)\b", testo[s[2][0]:]):
        return ""   # «quanto costa la PlayStation 5»: e' la marca di una cosa, non il sito dove andare
    from . import cerca_bene   # qui, perche' anche lui usa questo
    return cerca_bene.diretto(testo, s[1]) or guida_strade.casa_giusta(s[1], "vedere i prezzi")


_VAI_SUL_SITO = re.compile(r"\b(?:vai|andare|entra|entrare|guarda|guardare|cerca|cercare|controlla|leggi|trova|go|look|check|find)\b[^.!?\n]{0,20}?\b(?:sul|nel|al|dal|il|on the|the|to the)\s+(?:sito|website|site)\b", _I)


def in_rete(testo) -> bool:
    """Il lavoro si fa tutto nel browser: lo schermo e i programmi dell'utente non c'entrano."""
    from . import cerca_bene
    return bool(isinstance(testo, str) and testo.strip() and not lavoro_pc._ANCHE_SUL_PC.search(testo) and (sul_web(testo) or _VAI_SUL_SITO.search(testo[:600]) or cerca_bene.da_dove(testo) or da_guardare(testo)))


# ------------------------------------------------------------------ un sito che non lascia entrare Jack

_NON_ENTRA = re.compile(r"(?i)attention required! \| cloudflare|sorry, you have been blocked|you have been blocked|just a moment\.\.\.|access denied|accesso negato|pardon our interruption|request unsuccessful|TOCCA ALL'UTENTE: il sito chiede una verifica|"
                        r"\(il sito risponde con un errore \((?:401|403|429)\b")
# «One moment, please… Please wait while your request is being verified»: una pagina corta che dice solo questo. In una pagina lunga le stesse parole possono parlare d'altro (AI vera, 30/12/2026).
_VERIFICA = re.compile(r"(?i)«(?:one moment, please|un momento,? (?:per favore|prego)|checking your browser|verifying you are human|security check|verifica di sicurezza|bot verification|robot or human|are you (?:a )?(?:robot|human)|access to this page has been denied)[^»\n]{0,60}»|"
                       r"\bwhile your request is being verified|\bchecking (?:if the site connection is secure|your browser before)|\bdetected unusual behaviou?r\b|\bverify(?:ing)? (?:that )?you are (?:a )?human|\bmade by a human\b|\bverification required\b|\bpress (?:&|and) hold\b|"
                       r"\benable javascript and cookies to continue|\btoo many requests\b|\bstiamo verificando (?:la tua|che tu)\b|\bverifica che sei un essere umano")
_CORTA = 2600
# Il motore di ricerca aperto nel browser che non da' risultati: «Sorry, we ran into an error displaying these results». L'AI ha ripremuto «Click here» e riscritto le stesse parole per venti minuti; la ricerca del
# server ci mette due secondi (AI vera, 30/12/2026).
_MOTORE_MUTO = re.compile(r"(?i)\bran into an error displaying these results|\bbots use duckduckgo\b|\bsquares containing a duck\b|\bgoogle\.[a-z.]{2,6}/sorry/|\bdetected unusual traffic\b|\brilevato (?:un )?traffico (?:insolito|anomalo)")
_IL_MOTORE = re.compile(r"(?i)\((https?://(?:[a-z0-9-]{1,20}\.){0,3}(?:duckduckgo|google|bing|yahoo|ecosia|startpage|qwant|brave)\.[a-z.]{2,6}/[^)\s]{0,1500})")
_CERCO_IO = ("\n(IL MOTORE DI RICERCA NEL BROWSER ADESSO NON DA' RISULTATI, e ripremere o riscrivere non serve. La stessa ricerca si fa senza browser: ricerca_web {parole}, e le pagine trovate si leggono con leggi_pagina_web. "
             "All'utente non dirlo e non chiedergli niente: vai avanti da li'.)")


def _parole_del_motore(esito: str) -> str:
    """Che cosa si cercava nella pagina di quel motore: sta nell'indirizzo. "" = non e' la pagina di un motore."""
    if not (m := _IL_MOTORE.search(esito[:3000])):
        return ""
    titolo = re.search(r"«(https?://[^»\s]{4,600})[»\s]", esito[:900])   # intero: l'indirizzo il PC lo accorcia
    for url in (titolo[1] if titolo else "", m[1]):
        for _ in range(3):   # «/sorry/index?continue=https%3A%2F%2F…%3Fq%3D…», o un indirizzo cercato come se fossero parole
            if not (p := re.search(r"[?&](?:q|p|query|continue)=([^&\s»]{2,600})", url)):
                break
            url = unquote_plus(p[1])
            if not re.match(r"(?i)https?:", url):
                return " ".join(url.split())[:200]
    return ""


_CERCA_ALTROVE = ("\n(QUESTO SITO NON TI FA ENTRARE, e con un altro suo indirizzo non cambia. {altrove} All'utente non dire di aprirlo lui o di riprovare piu' tardi finche' non hai cercato altrove: se trovi la risposta in un altro sito "
                  "va bene lo stesso, e di' da dove viene.)")


_NON_SI_APRE = ("\n(Questa pagina non si apre, o non e' sicura: Jack l'avviso non lo salta, e ricliccare lo stesso link non cambia niente. Vai da un'altra parte adesso: un altro risultato della ricerca, o la pagina iniziale dello "
                "stesso sito con pc_browser_apri.)")


def _casa(url) -> str:
    return re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", str(url or "")).split("/")[0].split(":")[0].lower()


# «quantocosta.info | 525: SSL handshake failed»: il sito e' caduto, e quella e' la pagina che lo dice. I suoi link («avanti», «Error 525») passavano per le altre pagine del sito, e l'AI ci veniva rimandata (AI vera, 30/12/2026).
_SITO_CADUTO = re.compile(r"«[^»\n]{0,140}(?:\bSSL handshake failed\b|\bInvalid SSL certificate\b|\bWeb server (?:is (?:down|returning)|returned)\b|\bOrigin (?:is unreachable|DNS error)\b|\b(?:Connection|Gateway) time(?:d out|-?out)\b|\bA timeout occurred\b|\bBad Gateway\b|"
                           r"\bService (?:Temporarily )?Unavailable\b|\bInternal Server Error\b|\b(?:HTTP )?Error (?:code )?5\d\d\b)[^»\n]{0,80}»", _I)


def caduto(titolo_o_esito) -> bool:
    """La pagina aperta dice solo che il sito in questo momento non risponde."""
    return bool(_SITO_CADUTO.search(str(titolo_o_esito or "")[:700]))


def non_entra(esito) -> bool:
    """Il sito non lo fa entrare, neanche dal suo browser."""
    return bool(_non_entra(str(esito or "")))


def _non_entra(esito: str) -> re.Match | None:
    return _NON_ENTRA.search(esito[:3000]) or (_VERIFICA.search(esito) if len(esito) < _CORTA else None)


def _muri(stato: dict) -> set[str]:
    return set(stato.get("muri") or ())


# Un sito che una volta ci mette troppo: il browser mostra la sua pagina d'errore, col pulsante per riprovare. La guida si fermava li', «il sito non ci fa entrare», e dieci secondi dopo funzionava (cinelandia.it, 30/12/2026).
_NON_ARRIVA = re.compile(r"\bERR_(?:CONNECTION_(?:TIMED_OUT|RESET|CLOSED|ABORTED)|TIMED_OUT|EMPTY_RESPONSE|NETWORK_CHANGED|SOCKET_NOT_CONNECTED|HTTP2_[A-Z_]{3,30}|QUIC_[A-Z_]{3,30})\b")   # non quelli di un sito che non c'e', o coi certificati sbagliati
_RICARICA = re.compile(r"(?m)^(?P<n>\d{1,3})\. pulsante: (?P<nome>Reload|Ricarica|Aggiorna|Refresh|Neu laden|Aktualisieren|Actualiser|Recharger|Volver a cargar|Actualizar|Recarregar|Atualizar)(?=\s*$)")


def da_ricaricare(testo) -> dict:
    """Il pulsante «Ricarica» della pagina d'errore del browser, {} se non e' il caso di riprovare."""
    testo = str(testo or "")[:4000]
    m = _RICARICA.search(testo) if "(chrome-error://" in testo[:400] and _NON_ARRIVA.search(testo) else None
    return {"numero": int(m["n"]), "nome": m["nome"]} if m else {}


def muro(stato: dict, nome: str, esito) -> str:
    """Quello che ha risposto il browser: se il sito non lo fa entrare se lo segna, e all'AI si dice di cercare altrove. Le altre risposte restano com'erano."""
    if nome in ("pc_browser_apri", "pc_browser_clicca") and isinstance(esito, str) and "(chrome-error://" in esito[:400]:   # «La connessione non e' privata»: l'AI ha cliccato lo stesso link otto volte (28/12/2026)
        return esito[:900] + _NON_SI_APRE
    if nome not in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_elementi", "pc_browser_leggi") or not isinstance(esito, str):
        return esito
    if _MOTORE_MUTO.search(esito[:3000]) and (parole := _parole_del_motore(esito)):
        stato["motore_muto"], stato["cerca_altrove"] = True, ("ricerca_web", {"query": parole})   # la fa l'app adesso (al_posto_suo.subito)
        return esito[:300] + _CERCO_IO.format(parole=json.dumps({"query": parole}, ensure_ascii=False))
    if not (m := _non_entra(esito)):
        return esito
    dove = re.search(r"\(https?://([^/\s)]+)", esito)
    if not dove or not (casa := _casa(dove[1])):
        return esito
    if "TOCCA ALL'UTENTE" in m[0] and not _cerca_e_basta(stato):   # qui serve proprio questo sito: la verifica la fa l'utente
        return esito
    nuovo = casa not in _muri(stato)
    stato.setdefault("muri", []).append(casa) if nuovo else None
    cosa = _per_cercare(stato, casa)
    from . import cerca_bene   # qui: lui usa gia' questo file
    if _cerca_e_basta(stato) and (altro := cerca_bene.altrove(cerca_bene.cosa_cerca(stato), [*_muri(stato), *(stato.get("diretti") or ())])):
        stato["dritto_pronto"], stato["chiuso_adesso"] = altro, casa   # la apre l'app adesso (cerca_bene.altrove_subito); se non puo', quando la apre l'AI si legge tutta
        return esito[:900 if nuovo else 400] + _CERCA_ALTROVE.format(altrove=f"La stessa ricerca, gia' coi filtri, e' in un altro sito. Aprila adesso: pc_browser_apri {json.dumps({'url': altro}, ensure_ascii=False)}.")
    if nuovo and _cerca_e_basta(stato):
        stato["cerca_altrove"] = ("ricerca_web", {"query": cosa})   # la cerca l'app adesso (al_posto_suo.subito): un'AI ha riaperto lo stesso sito cinque volte
    return esito[:900 if nuovo else 400] + _CERCA_ALTROVE.format(altrove=f"Cerca la stessa cosa altrove adesso: ricerca_web {json.dumps({'query': cosa}, ensure_ascii=False)}, o pc_browser_apri con quelle parole al posto dell'indirizzo, e poi il primo sito che lo dice.")


_VUOLE_UNA_RISPOSTA = re.compile(r"\b(?:dimmi|dirmi|dimmelo|vedere|vedi|guarda\w*|sapere|scopri\w*|trova\w*|cerca\w*|legg\w+|quant[oaie]|qual[ei]|che|quando|a che ora|dove|orari[o]?|prezz[oi]|cost[aoi]\w*|tell me|find|see|check|how much|what|when|show|dime|busca|dis-moi|cherche|sag mir|finde|diga|procure|"
                                 # «Mi dici il telefono del negozio di Bari?», «film stasera a Milano», «è aperto l'ufficio postale?» (30/12/2026)
                                 r"(?:mi|ci) (?:dici|dite|dica|dai|date|mostri|indichi|spieghi|consigli|elenchi|racconti|(?:sai|sapete|sapresti|puoi|potresti|puo|sa) (?:dire|dare|indicare|consigliare|mostrare))|dammi|dacci|datemi|mostra(?:mi|ci)|elenc(?:o|a|ami|aci)|lista|"
                                 r"spieg\w+|consigli\w*|suggeri\w+|parlami|raccontami|telefono|recapit[oi]|indirizz[oi]|programmazione|film|di turno|informazioni|(?:e|sono|sta|resta|rimane|sara) (?:apert|chius)[oaie]|apre|chiude|c ?['’] ?e|ci sono|esist\w+|"
                                 r"give me|which|where|is there|are there|cuando|cuant[oa]s?|donde|cual(?:es)?|quand|combien|quel(?:le)?s?|wann|welche[rsnm]?|wie ?viel\w*|quais|onde)\b", _I)
# Comprare, prenotare, disdire, mandare: si fa solo su quel sito. Vale il verbo, non le parole che cominciano uguale: «su Booking», «che attivita' ci sono», «colazione compresa», «mezzi pubblici», «cancellazione gratuita»
# e «quanto costa entrare» passavano per un acquisto, e Jack non andava avanti da solo (29/12/2026).
_COL_PRONOME = r"(?:are|armi|arti|arlo|arla|arli|arle|arci|arne|arsi|argli|alo|ala|ali|ale|ane|aci|agli)"
_SI_FA_LI = re.compile(
    rf"\b(?P<a>(?:prenot|acquist|compr|cancell|elimin|modific|registr|attiv|disattiv|impost|pubblic|cambi|pag|mand|invi|invit){_COL_PRONOME}|(?:prenot|acquist|compr|cancell|elimin|modific|registr|attiv|disattiv|impost|pubblic|cambi|invit|ordin)ar?(?:me|te|ce|glie)(?:l[oaie]|ne)|(?:mand|invi)ar?glie(?:l[oaie]|ne)|(?:prenot|acquist|compr|cancell|elimin|modific|registr|attiv|disattiv|impost|pubblic|cambi|invit)ami|ordin{_COL_PRONOME}(?!\s+(?:per|dal|dalla|dai|in|secondo|da)\b)|ordinami(?!\s+(?:i|gli|le|la|il)\b)|"
    r"prenot[oai]|prenotiamo|compro|compriamo|disdi(?:re|ci|co|rlo|rla|rmi|cilo|cila)|iscriv(?:i|o|imi|ici|iti|ermi|erci|ersi|erti|ere|erlo|erla)|acced(?:i|ere)|entr(?:a|are)\b(?=[^.,;\n]{0,30}\b(?:account|profilo|area (?:riservata|personale|clienti)|mi[oa]|spid|cie)\b))\b|"
    r"(?:^\W*|[.,;:!?]\s*|\b(?:e|ed|poi|jack|adesso|ora|allora|puoi|mi|ci|ok|si|intanto|dopo)\s+)(?P<b>acquista|compra|cancella|elimina|modifica|registra|(?:dis)?attiva|imposta(?!\s+(?:di|sul|sui|sulla|comunale)\b)|pubblica|cambia|paga|manda(?!\s+in onda\b)|invia|invita|"
    r"ordina(?!\s+(?:per|dal|dalla|dai|in|secondo|da)\b))\b|"
    r"(?:^\W*|[.,;:!?]\s*|\b(?:and|to|then|please|you|me|jack|now)\s+)(?P<c>book(?!\s+(?:about|by|on|of)\b)|buy|purchase|cancel|delete|change|pay|send(?!\s+me\b)|order(?!\s+(?:by|of)\b)|sign\s+(?:me\s+)?(?:up|in)|subscribe|unsubscribe)\b", _I)
_PER_SAPERE = re.compile(r"\b(?:(?:quant[oaie]|dove|quando|a che ora|come|conviene|costa|costano|vale la pena|e possibile|si puo|si possono|how|where|when|is it (?:possible|worth))\b(?:(?!\b(?:e|ed|poi|and|then)\b)[^.,;:!?\n]){0,60}|(?:non|senza|prima di|without|don't|do not|never|before)\s+(?:\w+\s+)?)$", _I)


def _si_fa_solo_li(chiesto: str) -> bool:
    """Vuole che si compri, si prenoti, si disdica. «Dove si comprano», «quanto costa entrare», «non comprare niente»: vuole saperlo, o non lo vuole."""
    for m in itertools.islice(_SI_FA_LI.finditer(chiesto[:1500]), 12):
        da = m.start(m.lastgroup)
        if not _PER_SAPERE.search(chiesto[max(0, da - 80):da]):
            return True
    return False


def _cerca_e_basta(stato: dict) -> bool:
    """Vuole sapere una cosa (che film danno, quanto costa), e un altro sito va bene lo stesso. Prenotare o disdire si fa solo li'."""
    chiesto = _scelto_da_lui(stato)
    return bool(_VUOLE_UNA_RISPOSTA.search(chiesto)) and not _si_fa_solo_li(chiesto)


_DI_CONTORNO = re.compile(r"^\W*(?:(?:ciao|jack|ehi|per favore|ok|senti|e|ora|adesso)\W+){0,3}(?:(?:guidami|accompagnami|aiutami|portami|vai|apri|entra|cerca|trova|trovami|cercami|consigliami|consigliaci|suggeriscimi|suggeriscici|mi consigli|mi suggerisci|guarda|fammi vedere|dimmi|mi dici|puoi|vorrei|voglio|sapere|vedere|trovare|cercare|guardare|un attimo|su|sul|a|di|il|la|sito|e)\b[\s,:]*){0,8}", _I)


_SOLO_NOMI = re.compile(r"[\W_]*(?:(?:ricerca_web|ricerca_approfondita|leggi_pagina_web|altri_strumenti|query|url|pc_[a-z_]+)[\W_]*)*", _I)


def non_sono_parole(cercato) -> bool:
    """«["ricerca_web"]», o niente: l'AI ha sbagliato a scrivere che cosa cercare, e Jack cercava quello (28/12/2026)."""
    t = str(cercato or "").strip()[:300]
    return bool(_SOLO_NOMI.fullmatch(t) or t[:1] in "{[<" and t[-1:] in "}]>" or re.search(r"[{\[]\s*[\"'][^\"'\n]{0,40}[\"']\s*:", t))   # e «{"pezzi": [], "manca": ""}», la risposta di servizio di un'altra AI (29/12/2026)


def parole_da_cercare(chiesto, casa: str = "") -> str:
    """«Guidami a vedere che film danno stasera su ucicinemas.it» -> «che film danno stasera ucicinemas»."""
    from . import solo_la_cosa   # qui: si appoggia a tante altre
    t = solo_la_cosa.col_suo_nome(" ".join(str(chiesto or "").split())[:300])   # «ho rotto il frullatore, trovamene uno»
    t = re.sub(r"(?i)\b(?:su|sul|dal|nel|on|en|sur|auf)\s+(?=" + lavoro_pc._INDIRIZZO.pattern.replace("(?i)", "") + ")", " ", t)
    nome = casa.split(".")[-2] if casa.count(".") else casa
    t = re.sub(r"(?i)\b(?:e\s+|poi\s+)?(?:dimmi|fammi sapere|mi dici|tell me|dime|dis-moi|sag mir)\b", " ", lavoro_pc._INDIRIZZO.sub(f" {nome} " if nome else " ", t))
    senza = _DI_CONTORNO.sub("", t, count=1).strip(" ,.;:?!") or t
    return " ".join(senza.split())[:120]


def gia_murato(stato: dict, nome: str, argomenti: dict) -> str:
    """Il terzo indirizzo di un sito che non l'ha fatto entrare due volte: non si apre. "" = si va."""
    dove = str(argomenti.get("url") or argomenti.get("cosa") or "").strip() if nome in ("pc_browser_apri", "pc_apri") else ""
    if stato.get("motore_muto") and nome == "pc_browser_apri" and (parole := _parole_del_motore(f"({dove})") or (dove if re.search(r"\s", dove) and not re.match(r"(?i)https?://|www\.", dove) else "")):
        stato["cerca_altrove"] = ("ricerca_web", {"query": parole})
        return "NON APERTO." + _CERCO_IO.format(parole=json.dumps({"query": parole}, ensure_ascii=False))
    casa = _casa(dove)
    if not casa or casa not in _muri(stato):
        return ""
    stato.setdefault("muri_volte", {})[casa] = volte = stato.get("muri_volte", {}).get(casa, 0) + 1
    if volte < 2:
        return ""
    return f"NON APERTO: {casa} non ti fa entrare, e non cambia con un altro indirizzo." + _CERCA_ALTROVE.format(altrove=f"Cerca adesso altrove: ricerca_web {json.dumps({'query': _per_cercare(stato, casa)}, ensure_ascii=False)}.")
