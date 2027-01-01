"""«Metti le foto in Foto»: vuole che si sposti adesso, o prima vuole vedere come verrebbe, o non l'ha proprio chiesto? (26/12/2026)

La divisione sicura la fa l'app da sola (divisa_dall_app.py), e per questo la richiesta va letta meglio di prima: quando a spostare era l'AI, un «fammi vedere prima» frainteso si fermava da se'.
- la_ordina():            chiede a Jack di spostarli: «me li dividi per cliente?», «le foto vanno in Foto». Non «le foto stanno in Foto», «ho messo», «come faccio a mettere», «i file poi li metto io»;
- vuole_vederla_prima():  «fammi vedere prima come li divideresti», «proponimi una divisione», «aspetta il mio ok»;
- aspetta():              la stessa cosa, guardando anche i messaggi di prima: dopo un suo «sì, procedi» si fa;
- lascia_stare():         ha detto di no: «…anzi no, lascia stare», e dopo una proposta «ok grazie, ci penso»;
- non_adesso():           le regole le ha dette, ma a Jack non ha chiesto di farlo adesso: «lo faccio domani, tu intanto dimmi quanti sono», «…anzi no, lascia stare», «ok grazie, ci penso». Niente chiamate pronte;
- subito():               si puo' spostare senza che decida l'AI: l'ha ordinato, non vuole vederla prima, e non c'e' un'altra cosa da fare prima su quei file (rinominarli, copiarli, buttare i doppioni);
- le_sue_parole():        da dove si prendono le regole dopo un «sì, procedi».
Solo regole, in sei lingue. Nel dubbio la risposta e' no: si fa come prima, e gli spostamenti li fa l'AI. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import estranei, fatto_lingue, in_ordine, in_quale_cartella, pronti_file, vuole_fare
from .quale_riga import liscio

# ---- «fammi vedere prima»

_FARLO = r"(?:spost|muov|far|proced|tocc|cominci|inizi|divid|suddivid|mett|agi|sistem|ordin|riordin|modific|cambi|separ|smist|organizz|archivi|crea)\w*"
_CHE_TU = r"(?:tu |li |le |lo |la |me li |me le |ci |mi |qualcosa )*(?:spost|muov|facc|tocc|cominc|iniz|divid|mett|sistem|ordin|cambi|proced)"
_UN_ORDINE = r"(?:met+i|spost[ai]|dividi|suddividi|separa|smista|sistem[ai]|ordina|riordina|organizz[ai]|raggruppa|archivia|crea|fai|falle|fallo)(?:mi|ci|l[aeio]|mel[aeio])?\b"
# «prima», quando vuol dire «prima di farlo»: non «prima di cena», «prima del 2020», «prima che arrivi Marco», «prima metti le foto»
_PRIMA = rf"prima(?! (?:d[ae]l\w{{0,2}}|dell'\w+|dei|degli|al\w{{0,2}}|di (?!(?:\w+ )?{_FARLO}\b)|che (?!{_CHE_TU})|(?:pero |di tutto )?{_UN_ORDINE}))\b"
_FAMMI_VEDERE = (r"(?:(?:fam+i|fam+el[aeio]|fac+i|fatemi|fateci|lascia(?:mi|ci)|voglio|vorrei|vogliamo|vorremmo|volevo|posso|preferisco|preferirei|preferiremmo|mi piacerebbe|(?:me l[aeio]|ce l[aeio]|mi|ci) (?:fai|faresti|fate|puoi fare?|potresti fare?)) (?:[\w']+ ){0,2}?(?:veder|guardar|saper|controllar|approvar|confermar|decider|dare un'occhiata|legger|capir|valutar)\w*|simula(?:mi|mel[aeio])?|"
                 r"dim+i|dim+el[aeio]|dic+i|ditemi|mostra(?:mi|ci|temi|mel[aeio])|elenca(?:mi|ci|mel[aeio])|scrivi(?:mi|ci|mel[aeio])|manda(?:mi|ci|mel[aeio])|av+isa(?:mi|ci)|av+erti(?:mi|ci)|chiedi(?:mi|ci|mel[aeio]|cel[aeio])?|chiedetemi|conferma(?:mi|ci)|illustra(?:mi|ci)|"
                 r"presenta(?:mi|ci)|descrivi(?:mi|ci)|spiega(?:mi|ci)|consulta(?:mi|ci)|(?:fam+i|fac+i|preparami) (?:un |una |l')?(?:elenco|lista|schema|anteprima|bozza))")
_LA_DIVISIONE = r"(?:come|dove|(?:che|quali|quante) (?:soto|sotto)?cartelle|che cosa|cosa|la (?:sud+)?divisione|la suddivisione|la struttura|lo schema|il piano|la proposta|la bozza|l'anteprima|i nomi delle cartelle|il risultato)"
_COL_CONDIZIONALE = r"(?:divid|suddivid|organizz|riorganizz|sistem|mett|spost|smist|raggrupp|separ|ordin|riordin|far|cre|us|chiam|archivi|ripart|catalog|classific)[a-z]{0,4}(?:resti|reste|remmo|esti|este)\b"
_DELLA_DIVISIONE = r"(?=\s*$|[,.;:!?]| (?:(?:di|della|delle|su|per|e|con) )?(?:come|dove|divi\w+|suddivi\w+|(?:le |delle )?cartelle|organizz\w+|riorganizz\w+|sistem\w+|riordin\w+|struttur\w+|separ\w+|poi|aspett\w+|decid\w+|se (?:mi |ci )?va))"
_FORTE, _DEBOLE = "forte", "debole"   # debole: «prima dimmi che cosa c'e' dentro, poi dividili» e' un lavoro in due tempi, e non un permesso da aspettare
_PRIMA_LA_VEDE = [(_c, re.compile(_r)) for _c, _r in (
    (_FORTE, rf"\b{_FAMMI_VEDERE} (?:solo |soltanto |pure |un po' )?{_LA_DIVISIONE}\b[^.,;:!?]{{0,60}}? {_PRIMA}"),
    (_FORTE, rf"\b{_FAMMI_VEDERE},? {_PRIMA}(?: di {_FARLO})?(?: qualunque cosa| tutto)?,? (?:di {_FARLO} )?(?:[\w']+ ){{0,3}}?{_LA_DIVISIONE}\b"),
    (_DEBOLE, rf"\b{_FAMMI_VEDERE}(?: [^.,;:!?]{{1,60}}?)? {_PRIMA}"),
    (_FORTE, rf"\bprima (?:di (?:[\w']+ )?{_FARLO}|che {_CHE_TU}\w*)(?: [\w']+){{0,4}}?,? (?:per favore |magari |pero |almeno )?{_FAMMI_VEDERE}\b"),
    (_DEBOLE, rf"\bprima(?: di tutto| di ogni cosa| pero)?,? (?:per favore |magari |pero |almeno )?{_FAMMI_VEDERE}\b"),
    (_FORTE, rf"\b(?:per (?:ora|adesso|il momento)|al momento),? (?:pero |mi basta |voglio |vorrei )?(?:solo |soltanto |solamente )?(?:{_FAMMI_VEDERE}|sapere|vedere|capire|un'idea|una proposta|un elenco|una lista)\b"),
    (_FORTE, rf"\b{_FAMMI_VEDERE} (?:solo|soltanto|solamente) (?:[\w']+ )?{_LA_DIVISIONE}\b|\b(?:mi basta|solo) (?:sapere|vedere|dirmi|mostrarmi) (?:[\w']+ )?{_LA_DIVISIONE}\b"),
    (_FORTE, rf"\b(?:come|dove|(?:in )?(?:che|quali|quante) (?:sotto)?cartelle) (?:[\w']+ ){{0,4}}?{_COL_CONDIZIONALE}"),
    (_FORTE, rf"\b{_FAMMI_VEDERE} (?:[\w']+ ){{0,3}}?(?:dove|come) (?:[\w']+ ){{0,3}}?(?:andrebber?o?|finirebber?o?|verrebber?o?|starebber?o?)\b"),
    (_FORTE, r"\bnon (?:[\w']+ ){0,2}?(?:spost|muov|tocc|far|cominci|inizi|mett)\w*(?: (?:niente|nulla|nessun\w?|file|i|gli|le|li|di|quest\w)){0,3}? (?:ancora|per (?:ora|adesso|il momento)|subito|finche|fino a che|fino a quando|se non te lo dico|prima (?:di aver\w*|che (?:io|te|ti)|del mio)|"
             r"senza (?:il mio|la mia|chieder\w*|dirmel\w|avvisar\w*|prima|aver\w*|il via))\b"),
    (_FORTE, r"\bsenza (?:spostare|muovere|toccare) (?:ancora |per ora |prima )?(?:niente|nulla|alcunche|nessun file)\b(?! (?:fuori|da|dal\w{0,2}|di quel\w*|che|del\w{0,2}|dei|in)\b)|\bsenza (?:spostarl|muoverl)[aeio]\b(?! (?:fuori|da|dal\w{0,2}|in)\b)"),
    (_FORTE, r"\b(?:aspett|attend)\w* (?:[\w']+ ){0,2}?(?:(?:il|la|un|una) (?:mio|mia)\b|che (?:te lo|ti|io)\b|la conferma|l'ok|prima di)|\b(?:solo |soltanto )?(?:dopo|con|col|senza|prima del|previ[oa]) (?:il |la )?(?:mio|mia) (?:ok|okay|via libera|conferma|approvazione|benestare|consenso|si'?)(?!\w)|"
             r"\b(?:finche|fino a quando|quando) (?:non )?(?:te lo|ti) (?:do|dico|confermo)\b(?! alt)|\bchied\w+ (?:sempre |prima )?(?:la |una )?(?:mia )?conferma\b|\bchiedi(?:mi|ci) (?:sempre )?se (?:va|sono d'accordo|siamo d'accordo|mi va|ci va|puoi)\b"),
    (_FORTE, rf"\b{_FAMMI_VEDERE}\b[^.;!?]{{0,120}}?\b(?:poi|e|cosi|dopo|che poi) (?:[\w']+ ){{0,2}}?(?:decido|decidiamo|scelgo|scegliamo|valuto|confermo|approvo|ti dico (?:io|se))\b"),
    (_FORTE, r"\bse (?:mi |ci )?(?:va bene|piace|convince),? (?:poi )?(?:li |le |lo |la |me l[ie] )?(?:proced|fa(?:i|l|re|rai)|spost|part|met+|divid|vai|vad)\w*"),
    (_FORTE, r"\b(?:proponi(?:mi|ci)?|proponetemi|propormi|proporresti|proporre|suggerisci(?:mi|ci)?|suggerirmi|suggeriresti|consiglia(?:mi|ci)|consigliarmi|consiglieresti) (?:[\w']+ ){0,4}?(?:come|divisione|suddivisione|struttura|ordine|modo|soluzione|schema|idea|idee|"
             r"organizzazione|sistemazione|cartelle|criterio|piano)\b"),
    (_FORTE, r"\b(?:(?:fam+i|fac+i|preparami|dam+i|mi (?:fai|dai|prepari|fa)) (?:solo |prima |soltanto )?(?:una |un'|un |delle |qualche )?(?:idea|idee|propost[ae]|anteprima|bozza|piano|ipotesi|simulazione)|(?:mi (?:serve|servirebbe|basta)|voglio|vorrei|solo|soltanto) (?:solo |prima )?(?:una |un'|un )?"
             r"(?:proposta|anteprima|simulazione))" + _DELLA_DIVISIONE),
    # «Ancora non toccare niente», «non voglio che sposti niente adesso», «per ora niente spostamenti»: l'app li spostava lo stesso (27/12/2026). Di una cosa sola («per ora non toccare la cartella Mercatino») no: quella resta ferma, e il resto si divide
    (_FORTE, r"\b(?:ancora|per (?:ora|adesso|il momento)|al momento|intanto|adesso|ora) non (?:(?:li|le|lo|la|mi|ci|devi|dovete|deve) ){0,2}(?:(?:spostar|muover|toccar|cominciar|iniziar|metter|far)(?:e|l[aeio]|ne)|spostate|muovete|toccate|cominciate|iniziate|mettete|fate|tocchi|sposti|faccia)"
             r"(?: (?:niente|nulla|nessun\w?|file|i|gli|le|li|di|quest\w)){0,3}?(?=\s{0,3}$|[,:])"),
    (_FORTE, rf"\bnon (?:voglio|vorrei|vogliamo|vorremmo) che {_CHE_TU}\w*(?: (?:niente|nulla|qualcosa|nessun\w?|file|i|gli|le|li|di|quest\w|ancora|adesso|ora|subito|per ora|per adesso)){{0,4}}?(?=\s{0,3}$|[,:])"),
    (_FORTE, r"\bniente spostament[oi]\b(?! (?:fuori|da|dal\w{0,2}|di quel\w*|che|del\w{0,2}|dei|in)\b)|\bsenza (?:spostar|muover|toccar|far)(?:e|l[aeio])(?: (?:niente|nulla))? (?:davvero|veramente|sul serio|per davvero)\b|\bper finta\b"),
    # «poi decido io se farlo», «guarda e dimmi, poi ci penso». Non «e poi decido io se buttare i video», «ai video poi ci penso»: quelli parlano di un'altra cosa, o di una parte sola
    (_FORTE, r"\bpoi (?:decido|decidiamo|valuto|valutiamo|scelgo)(?: io| noi)?(?: se (?:farl[aeio]|fare|proced\w+|spostarl[aeio]|dividerl[aeio]|andare avanti|va bene|mi va)\b|(?=\s{0,3}$|,))|"
             r"(?:^|[,:] ?)(?:e |ma )?(?:poi|dopo) (?:ci penso(?! io)|ci pensiamo|ne (?:ri)?parliamo|ti faccio sapere|(?:vediamo|ti dico|ti dico io)(?=\s{0,3}$))"),
    (_FORTE, r"\b(?:guarda\w{0,4}|controlla\w{0,4}|leggi\w{0,4}|dim+i\w{0,4}|da(?:i|cci|mmi) un'occhiata) (?:[\w']+ ){0,4}?e basta\b|"
             r"\b(?:guarda\w{0,4}|controlla\w{0,4}|dim+i\w{0,4}),? (?:ma |e |pero )?non (?:fare|farl[aeio]|spostare|toccare|muovere)(?: (?:niente|nulla))?(?=\s{0,3}$|[,:])"),
    (_DEBOLE, r"\b(?:fam+i|fac+i|preparami|dam+i|mostrami|scrivimi) prima (?:un |una |un'|l'|il |la |lo )?(?:elenco|lista|schema|anteprima|bozza|riepilogo|riassunto|prospetto|quadro|piano|proposta)\b"),
    # inglese
    (_FORTE, r"\b(?:show|tell|give|send) (?:me|us) (?:[\w']+ ){0,8}?(?:first|before (?:you|moving|doing|touching|changing|anything|sorting))\b|\bbefore (?:you )?(?:mov|do|touch|chang|start|sort|put|mak)\w*(?: [\w']+){0,4},? (?:please |just )?(?:show|tell|ask|let|give|check with) (?:me|us)\b|"
             r"\blet (?:me|us) (?:see|check|review|approve|confirm|look|have a look)\b(?: [\w']+){0,8}? (?:first|before)\b|\b(?:ask|check with|consult) (?:me|us) (?:first|before)\b|\b(?:do not|don't|dont) (?:actually |really )?(?:move|touch|do|change|start)(?: (?:anything|them|any|files?|it|of|nothing|the)){0,3} "
             r"(?:yet|until|till|without (?:asking|my|checking)|before (?:i|asking|checking|showing)|for now)\b|\bhow would you (?:[\w']+ ){0,2}?(?:sort|divide|organi[sz]e|split|group|arrange|file|tidy|structure|do|categori[sz]e)\b|\b(?:propose|suggest|recommend) (?:[\w']+ ){0,3}?(?:how|folders?|"
             r"structure|way|plan|division|split|layout|scheme)\b|\bw(?:hat|hich) folders would you\b|\b(?:just|only) (?:give me |show me |make |draft |want )?(?:a |the )?(?:plan|proposal|preview|suggestion|draft)\b|\bwait (?:for my|until i|till i)\b|\buntil i (?:say|confirm|approve|give|ok)\b|\bdry run\b|"
             r"\bwithout moving (?:anything|them)\b(?! (?:out|from|to|into)\b)"),
    (_DEBOLE, r"\bfirst,? (?:please |just )?(?:show|tell|ask|let) (?:me|us)\b"),
    # tedesco, francese, spagnolo, portoghese
    (_FORTE, r"\b(?:zeig|sag|nenn|schick|gib)e? (?:mir|uns) (?:[\w']+ ){0,8}?(?:zuerst|vorher|erstmal|erst einmal|erst|bevor)\b|\b(?:zuerst|erstmal|erst einmal|erst|vorher|bevor du (?:[\w']+ ){1,4}?),? ?(?:zeig|sag|frag|nenn)e? (?:mir|mich|uns)\b|\bfrage? (?:mich|uns) (?:vorher|zuerst|erst|bevor)\b|"
             r"\bwie wurdest du\b|\bschlage? (?:mir |uns )?(?:[\w']+ ){0,4}?vor\b|\bnoch nichts? (?:verschieben|bewegen|machen|andern)\b|\bverschiebe? (?:noch|erstmal) nichts?\b|\bwarte? (?:auf mein|bis ich)\w*|\bohne (?:etwas|was) zu (?:verschieben|bewegen)\b|\bnur (?:einen? )?(?:vorschlag|plan|vorschau)\b"),
    (_FORTE, r"\b(?:montre|dis|donne|envoie|presente)[sz]?[- ](?:moi|nous) (?:[\w'-]+ ){0,8}?(?:d'abord|avant de|avant que)\b|\bd'abord,? (?:tu )?(?:me |nous )?(?:montre|dis|demande)\w*|\bavant de (?:les |le |la |tout |rien )?(?:deplacer|bouger|faire|toucher|ranger|classer|commencer)(?: [\w']+){0,4},? (?:montre|dis|"
             r"demande|donne)\w*|\bdemande[sz]?[- ]moi (?:d'abord|avant|mon accord|si)\b|\bcomment (?:est-ce que )?(?:tu |vous )?(?:les |le |la )?(?:classer|ranger|organiser|diviser|trier|separer|repartir|fer)(?:ais|iez)\b|\bpropose[sz]?[- ](?:moi|nous)\b|\bne (?:deplace|bouge|touche|fais|change)\w* (?:encore )?(?:rien|pas) "
             r"(?:encore|pour l'instant|pour le moment|avant|sans|tant que)\b|\battend\w* (?:mon|ma|que je)\b|\bsans rien (?:deplacer|bouger|toucher)\b"),
    (_FORTE, r"\b(?:muestrame|ensename|dime|dejame ver|quiero ver) (?:[\w']+ ){0,8}?(?:primero|antes de (?:mover|hacer|tocar|empezar|ordenar|cambiar)\w*)\b|\bprimero,? (?:me )?(?:muestra|ensena|pregunta)\w*|\bantes de (?:mover|hacer|tocar|empezar|ordenar|cambiar)\w*(?: [\w']+){0,4},? (?:me )?(?:muestra|ensena|dime|"
             r"pregunta|avisa)\w*|\bpreguntame (?:primero|antes|si)\b|\bcomo (?:l[oa]s? )?(?:dividir|organizar|ordenar|separar|clasificar|agrupar|har)ias\b|\b(?:proponme|proponnos|sugiereme)\b|\bno (?:muevas|toques|hagas|cambies) nada (?:todavia|aun|hasta|sin|por ahora|de momento)\b|\bespera (?:a )?mi (?:ok|visto|confirm)\w*|"
             r"\bsin mover nada\b"),
    (_FORTE, r"\bmostr(?:a|e|ar)(?:-me)? (?:[\w']+ ){0,8}?(?:primeiro|antes de (?:mover|fazer|mexer|comecar)\w*)\b|\bprimeiro,? (?:me )?(?:mostr|pergunt)\w*|\bantes de (?:mover|fazer|mexer|comecar)\w*(?: [\w']+){0,4},? (?:me )?(?:mostr|diga|diz|pergunt|avis)\w*|\bme pergunt\w+ (?:primeiro|antes|se)\b|"
             r"\bcomo (?:voce )?(?:os |as |o |a )?(?:dividir|organizar|separar|classificar|agrupar|far)ia\b|\b(?:me )?(?:proponha|sugira|sugere)\b|\bnao (?:mov\w+|mex\w+|fac\w+) nada (?:ainda|ate|sem|por enquanto)\b|\besper\w* (?:o )?meu (?:ok|sinal)\b|\bsem mover nada\b"),
)]
# «Non c'e' bisogno che mi chiedi conferma», «non serve che aspetti il mio ok»: e' il contrario, e si parte subito (27/12/2026)
_NON_SERVE = re.compile(r"\b(?:non c'e (?:alcun |nessun |piu )?bisogno|non (?:serve|occorre|e necessario|devi|dovete|deve|voglio|vorrei)|inutile|no need to|you (?:don't|do not|needn't) (?:need|have) to)(?: che| di| a)?(?: tu)?(?: (?:mi|me|ci|me l[aeio]|ce l[aeio]|l[aeio]))? $")
# «Non chiedermi conferma», «fai pure senza aspettare il mio ok». Non «perche' non mi chiedi prima?», ne' «non farlo senza chiedermi conferma»
_NON_CHIEDERE = re.compile(r"(?<!perche )(?<!come mai )(?<!se )\b(?P<x>non|senza|don't|do not|without)(?: (?:mi|me|ci|stare a))? $")
_CHIEDERE = re.compile(r"chied|domand|conferm|av+is|av+ert|aspett|attend|ask|check|wait")
_GIA_NEGATO = re.compile(r"\b(?:non|mai|niente|nulla|nessun\w?|never|don't|do not|nothing)\b")
# «Se hai dubbi chiedimi prima»: vale per i dubbi, e quelli si dicono comunque
_NEL_DUBBIO = re.compile(r"\b(?:nel dubbio|in caso|(?:se|quando|dove|qualora|per (?:quell\w|cio)) (?:[\w']+ ){0,3}?(?:dub+\w+|non(?! ti (?:di)?spiace| e'? un problema| ti scoccia)|qualc\w+|qualche|incert\w+|chiar\w+|sai)|(?:if|when|where) (?:[\w']+ ){0,3}?(?:doubt|unsure|not|don't|sure|unclear|something)|in doubt|im zweifel|falls|wenn|"
                         r"en cas de doute|si tu (?:ne|n'|as)|en caso de duda|si (?:no|tienes|hay)|em caso de duvida|se (?:tiver|houver))\b[^.;!?]{0,60}$")
# «Prima dimmi quanti sono», «alla fine dimmi solo quanti ne hai spostati»: vuole un numero, non un'anteprima
_UN_NUMERO = re.compile(r"^(?: (?:solo|pure|anche|poi))? (?:quant\w+|quando|a che|che ore|se (?:c'|ci|ho|hai)|chi\b|how many|how much|when)")
_ALLA_FINE = re.compile(r"\b(?:alla fine|in fondo|quando (?:hai|avrai) (?:finito|fatto)|a (?:lavoro|cose) (?:finit|fatt)\w|dopo|poi|when (?:you're |you are )?(?:done|finished)|at the end|afterwards)[, ]*$")
_POI_FALLO = re.compile(rf"\b(?:poi|dopo|quindi|infine|e|then|and then) (?:[\w']+ ){{0,2}}?(?:{_UN_ORDINE}|(?:move|sort|put|divide|split|organi[sz]e)\b)")
_COME_FARESTI_TU = re.compile(rf"\b{_UN_ORDINE}(?: [\w']+){{0,4}} ?$")   # «dividile come faresti tu» e' un ordine
_FRA_VIRGOLETTE = re.compile(r"«[^»\n]{0,200}»|“[^”\n]{0,200}”|\"[^\"\n]{0,200}\"")


def _al_contrario(davanti: str, trovato: str) -> bool:
    """Davanti c'e' «non c'e' bisogno che», «non serve che», o un «non», un «senza» attaccati a «chiedere», «aspettare»."""
    if _NON_SERVE.search(davanti):
        return True
    no = _NON_CHIEDERE.search(davanti)
    return bool(no and _CHIEDERE.match(trovato) and not (no["x"] in ("senza", "without") and _GIA_NEGATO.search(davanti[:no.start()])))


def vuole_vederla_prima(chiesto) -> bool:
    """Vuole sapere come verrebbe, e decidere lui: «come li divideresti?», «fammi vedere prima», «non spostare ancora niente»."""
    testo = liscio(_FRA_VIRGOLETTE.sub(" ", str(chiesto or "")[:6000])).replace("’", "'")
    for frase in re.split(r"[.;!?\n]+", testo)[:80]:
        frase = " ".join(frase.split())[:900]
        for quanto, segno in _PRIMA_LA_VEDE if len(frase) > 5 else ():
            for m in segno.finditer(frase):
                davanti, dopo = frase[:m.start()], frase[m.end():]
                if _al_contrario(davanti, m[0]) or _NEL_DUBBIO.search(davanti) or _UN_NUMERO.match(dopo) or _ALLA_FINE.search(davanti) or _COME_FARESTI_TU.search(davanti) and re.match(r"come|dove|how", m[0]):
                    continue
                if quanto == _FORTE or not _POI_FALLO.search(dopo):
                    return True
    return False


_VIA_LIBERA = re.compile(r"^\W*(?:(?:jack|allora|dai|e|ma|anzi)\W+)*(?:ok\w*|si'?|certo|cert\w+|esatt\w+|giust\w+|va (?:bene|benissimo)|bene|benissimo|benone|perfett\w+|ottim\w+|d'accordo|conferm\w+|approv\w+|proced\w+|vai|fal(?:lo|le|li|la)|fai|facci|spost\w+|divid\w+|met+i\w*|mi (?:va|piace)|cosi|via libera|"
                         r"yes|yep|yeah|sure|go|do it|please do|looks? good|great|fine|perfect|ja|gut|mach\w*|passt|einverstanden|oui|vas-y|d'accord|parfait|fais\w*|vale|adelante|hazlo|claro|perfecto|sim|pode|faz\w*|beleza|perfeito)(?!\w)")
# «Ok grazie, ci penso», «va bene, ti faccio sapere», «perfetto, lo facciamo un'altra volta», «sì ma non adesso»: comincia come un si', e rimanda (27/12/2026). «Si', pensaci tu» e' il via
_RIMANDA = (r"\b(?:(?<!non )ci (?:penso|pensiamo|pensero|devo pensare|dobbiamo pensare|voglio pensare|rifletto|devo riflettere)|(?:devo|dobbiamo|voglio|preferisco|fam+i|lasciami) (?:pensarci|pensare|rifletterci|riflettere)|fam+ici (?:pensare|riflettere)|"
            r"ti (?:faccio|facciamo|faro) sapere|(?:ti|te l[aeo]) (?:dico|diro|confermo|scrivo) (?:io|poi|dopo|domani|piu tardi|quando)|poi (?:ti |te l[aeo] )?(?:dico|faccio sapere|confermo|vediamo|decido|decidiamo|ci penso)|un'?altra volta|un altro (?:giorno|momento)|"
            r"(?<!perche )(?<!come mai )non (?:ora|adesso|oggi|subito)|piu (?:tardi|avanti)|ne (?:ri)?parliamo|per (?:ora|adesso|il momento|oggi) (?:no|niente|basta|lascia\w*|va bene cosi|ferm\w+)|"
            r"(?:l[aeio] |li )?(?:faccio|facciamo|sistemo|sistemiamo|sposto|spostiamo) (?:io|noi|dopo|poi|con calma))\b|"
            r"(?<!di )(?<!del )(?<!per )(?<!entro )\b(?:domani|dopodomani|stasera)(?: (?:mattina|pomeriggio|sera))?\W{0,3}$")
_HA_RIMANDATO = re.compile(_RIMANDA)
# …o non e' sicuro: «ok, forse», «boh», «ok, un attimo», «vediamo». Qui l'app non fa niente da sola
_NON_E_UN_VIA = re.compile(_RIMANDA + r"|\b(?:non ancora|vedremo|forse|non (?:so|saprei)|boh|mah|un (?:attimo|momento|secondo|minuto)|aspett\w+|attend\w+|con calma)\b|\bvediamo(?: poi| dopo)?\W{0,3}$")
# «…anzi no, lascia stare», «come non detto.», «Fermo.»: ha detto di no. «Le note lasciale stare», «per i video lascia stare», «lascia stare i PDF» parlano di una cosa sola; «anzi no, in Immagini» e «anzi no, le note lasciale li'» correggono
_LASCIA_STARE = (r"(?:^|[,.;:!?…\n-]\s{0,3})(?:(?:ma|pero|anzi|e) ){0,2}(?:aspett[ai]|attend[ia]) (?:(?:solo |ancora )?(?:un (?:attimo|momento|minuto|secondo)|che (?:finisc|torn|arriv|chiud|salv|controll|guard)\w{1,4}))\b|\banzi,? (?:no|niente|nulla)(?:,? aspetta)?\s{0,3}(?:$|[.!?…\n])|\bcome non detto\s{0,3}(?:$|[.!?…\n])|\b(?:ho cambiato idea|ci ho ripensato)\s{0,3}(?:$|[.!?…\n])|"
                 r"(?:^|[,.;:!?…\n-]\s{0,3})(?:(?:anzi|no|ma|pero|dai|ok|scusa|allora|guarda|senti|aspetta|va bene|niente|jack),? ){0,4}(?:lascia(?:mo)? (?:stare|perdere)(?! (?:tutt[aeio] )?(?:l[aeio]|il|i|gli|un[ao]?|quel|quei|quegli|quell\w+|quest\w+|solo|soltanto)\b)|"
                 r"lascia tutto (?:com'e|cosi|dov'e)|ferm[oai](?! restando)\s{0,3}(?:$|[,.!?…\n])|(?:fermati|stop|non (?:farl[aeio]|(?:fare|toccare|spostare|muovere) (?:piu )?(?:niente|nulla)))\s{0,3}(?:$|[,.!?…\n]))")
_HA_DETTO_NO = re.compile(_LASCIA_STARE)
# …o si corregge: «in Foto, anzi in Immagini», «ripensandoci mettile in Immagini», «come non detto: mettile in Immagini». Qui l'app non fa niente da sola
_CI_RIPENSA = re.compile(_LASCIA_STARE + r"|\w[ ,;:.!?…-]{1,5}anzi\b|\b(?:come non detto|ripensandoci|pensandoci (?:bene|meglio)|a pensarci bene|ho cambiato idea|ci ho ripensato)\b")


# ---- l'ha chiesto davvero

_SPOSTA = (r"(?:ri)?(?:met+i|spost[ai]|muovi|dividi|suddividi|separ[ai]|smist[ai]|sistem[ai]|ordin[ai]|organizz[ai]|raggrupp[ai]|raccogli|archivia|infil[ai]|port[ai]|butt[ai]|distribuisci|ripartisci|catalog[ah]i?|classific[ah]i?|trasferisci|inserisci|riponi|colloc[ah]i?|fai ordine|fa' ordine|fam+i ordine)")
_COI_SUOI = r"(?:mi|ci|ti|l[aeio]|mel[aeio]|cel[aeio])?\b"
_SPOSTARE = r"(?:ri)?(?:met+er|spostar|muover|divider|suddivider|separar|smistar|sistemar|ordinar|organizzar|raggruppar|raccoglier|archiviar|infilar|portar|buttar|distribuir|ripartir|catalogar|classificar|trasferir|inserir|riporr|collocar|far ordin)(?:e|mi|ci|l[aeio]|mel[aeio]|cel[aeio])\b"
_IN_MEZZO = r"(?:(?:un po'?|solo|soltanto|anche|poi|subito|adesso|ora|gentilmente|cortesemente|per favore|per piacere|pure|proprio|quindi|prima|mi|me|ce|ci|lo|la|li|le|ne|a|di) ){0,4}"
_DESIDERA = r"vorrei|voglio|vogliamo|vorremmo|volevo|volevamo|desider\w{1,5}|gradirei|mi serv\w{1,6}|ci serv\w{1,6}|mi piacerebbe|ci piacerebbe|(?:ho|avrei|abbiamo|avremmo) bisogno(?: di)?"
_UNA_OGNUNO = r"(?:una (?:sola )?(?:sotto)?cartella|(?:delle |le )?(?:sotto)?cartelle)(?: (?:nuov[ae]|divers[ae]|separat[ae]|apposta|un[ao]))?,? per (?:ogni|ciascun\w?|ognun\w)\b"
_VAI = (
    # «gli attestati dividili per persona», «nella cartella Lana metti…»: a chi parla, dovunque stia
    re.compile(rf"\b(?!portal[ei]\b|ordinal[ei]\b){_SPOSTA}(?:mi|ci|l[aeio]|mel[aeio]|cel[aeio])\b|\b(?:ri)?(?:met+i|dividi|suddividi|muovi|raccogli|distribuisci|ripartisci|trasferisci|inserisci|riponi)\b|\bcartella (?:[\w'-]+ ){1,3}?(?:ri)?(?:sposta|separa|smista|sistema|ordina|organizza|raggruppa|archivia)\b"),
    re.compile(rf"(?:^|[,:(–—-] ?|\b(?:e|ed|poi|quindi|allora|adesso|ora|per favore|per piacere|jack|ciao|dopo|anche|intanto|invece|pero|ma|dai|senti|ecco|gentilmente|cortesemente|prima|infine|tu|dentro|li|la|dove|cosi) )(?:mi |me l[aeio] |l[aeio] |ci )?{_SPOSTA}{_COI_SUOI}"),
    re.compile(rf"\b(?:mi|ci|me l[aeio]|ce l[aeio]) (?:{_SPOSTA}|met+a|divida|suddivida|raccolga|(?:met+er|spost?er|divider|separer|smister|sistemer|ordiner|riordiner|organizzer|raggrupper|raccoglier|archivier|infiler)(?:esti|ebbe|este))\b"),
    re.compile(rf"\b(?:puoi|potresti|potete|puo|potrebbe|riesci a|riusciresti a|riesce a|devi|dovresti|deve|dovrebbe|bisogna|bisognerebbe|occorre|ocorre|vorrei|voglio|vogliamo|vorremmo|volevo|mi serve|mi servirebbe|mi piacerebbe|(?:ti|le|vi) (?:chiedo|chiederei|prego|pregherei) di|(?:ho|avrei|abbiamo) bisogno di|devo|dovrei|dobbiamo|c'e|ci sono|sarebbe|sono|provvedi a|aiutami a|mi aiuti a|si prega di|"
               rf"(?:il|un) (?:favore|piacere) di|ti dispiace|ti dispiacerebbe) (?:da )?{_IN_MEZZO}{_SPOSTARE}"),
    re.compile(r"\b(?:vorrei|voglio|vogliamo|vorremmo|volevo|mi serve|mi servirebbe|mi piacerebbe|ho bisogno|avrei bisogno|preferirei) che (?:tu |lei )?(?:mi |me l[aeio] |l[aeio] )?(?:met+es+i|met+a|spostas+i|sposti|divides+i|divida|separas+i|separi|smistas+i|smisti|sistemas+i|sistemi|ordinas+i|riordinas+i|organizzas+i|raggruppas+i|raccogliessi|archivias+i)\b"),
    # «una cartella per ogni cliente, coi suoi file dentro»: che non voglia solo le cartelle vuote lo guarda in_quale_cartella.vuole
    re.compile(r"(?:^|[,:(] ?|\b(?:e|poi|jack|per favore|mi|ci|me ne|tu|allora|ora|adesso|anche) )(?:fai|fam+i|fac+i|crea|creami|crei|prepara|preparami|prepari|apri|aprimi|fa'|faresti|creeresti) (?:pure |anche |solo |subito )?(?:(?:una|due|tre|quattro|cinque|sei|\d{1,2}|delle|le|un po' di|altrettante|tante|nuove|nuova) ){0,3}(?:sotto)?cartell\w"),
    re.compile(r"\b(?:vorrei|voglio|vogliamo|vorremmo|volevo|mi serv\w{1,6}|ci serv\w{1,6}|mi piacerebbe|ho bisogno di|avrei bisogno di|puoi (?:far|crear)(?:e|mi|ci)|potresti (?:far|crear)(?:e|mi|ci)|riesci a (?:far|crear)(?:e|mi|ci)) (?:(?:avere|creare|fare|solo|anche|una|due|tre|quattro|cinque|sei|\d{1,2}|delle|le|un po' di) ){0,4}(?:sotto)?cartell\w(?! di lavoro\b)"),
    # «le voglio per conto loro», «le voglio in una cartella Neonato»
    re.compile(r"\bl[aeio] (?:voglio|vorrei|volevo|vogliamo|vorremmo) (?:\w+ ){0,4}?(?:in|nella|nel|dentro|insieme|separat\w|per conto loro|divis\w)\b"),
    # con gentilezza: «vorrei lì dentro una cartella per ogni negozio, coi suoi resoconti», «mi farebbe…?». Con un'AI vera l'app sapeva gia' dove andavano i file, e non li ha spostati: non le sembrava un ordine (27/12/2026)
    re.compile(rf"\b(?:{_DESIDERA}|ci vorrebb\w{{1,3}}|ci vorrebbero),? (?:(?:se (?:possibile|riesc\w{{1,4}}|puo|puoi|non e un problema)|per (?:favore|cortesia|piacere)|gentilmente|avere|sempre|poi|anche|pure|proprio|solo|(?:li|la|qui) dentro|li|la|qui|dentro|nella (?:stessa )?cartella \w{{1,20}}|nel(?:la)? \w{{1,20}}),? ){{0,4}}{_UNA_OGNUNO}"),
    re.compile(rf"\b(?:(?:mi|ci) (?:farebbe|fareste|faccia|facciate|crei|creerebbe|prepari|preparerebbe)|(?:puo|potrebbe|potreste|potete|dovresti|dovrebbe|dovreste|(?:ti|le|vi) (?:chiedo|chiederei|prego|pregherei) di) (?:far|crear|preparar)(?:e|mi|ci)) {_UNA_OGNUNO}"),
    re.compile(rf"\b(?:ogni|ciascun\w?) \w{{3,20}} (?:deve|dovrebbe|dovra) avere (?:la|una) (?:sua|propria) (?:propria )?(?:sotto)?cartella\b|\b(?:{_DESIDERA}) che (?:ogni|ciascun\w?) \w{{3,20}} (?:ab+ia|aves+e) (?:la|una) (?:sua|propria) (?:propria )?(?:sotto)?cartella\b"),
    re.compile(rf"\b(?:{_DESIDERA}) (?:avere |vedere |trovare )?(?:ogni \w{{3,20}} nella (?:sua )?cartella\b|(?:tutto|tutti|tutte) (?:quanto |quanti |quante )?(?:ben )?(?:divis|suddivis|separat|smistat|ordinat)\w (?:per|in)\b)"),
)
# Detto proprio a Jack: «metti», «me li dividi», «puoi spostare». Non «devo mettere», «bisogna dividere», «la segretaria deve spostare»
_A_JACK = (*_VAI[:3], re.compile(rf"\b(?:puoi|potresti|potete|riesci a|riusciresti a|devi|dovresti|(?:ti|vi) (?:chiedo|chiederei|prego|pregherei) di|provvedi a|aiutami a|mi aiuti a|ti dispiace|ti dispiacerebbe) (?:da )?{_IN_MEZZO}{_SPOSTARE}"))
_ALTROVE = {
    "en": (r"(?:^|[,:(–-] ?|\b(?:please|and|then|now|also|just|jack|so|ok|okay|kindly) )(?:put|move|sort|split|divide|organi[sz]e|group|file|separate|arrange|tidy|place|transfer|drop|gather|collect|make (?:me )?(?:a|one|two|three|four|\d+) (?:sub)?folders?|create (?:a|one|two|three|four|\d+) (?:sub)?folders?)\b",
           r"\b(?:(?:can|could|would|will) you|i(?:'d| would) like you to|i (?:want|need) you to|help me(?: to)?|i(?:'d| would) like to|i want to|i need to|please) (?:please |just |also |kindly )?(?:put|move|sort|split|divide|organi[sz]e|group|file|separate|arrange|tidy|place|transfer|gather|collect|make|create)\b"),
    "de": (r"(?:^|[,:(–-] ?|\b(?:bitte|und|dann|jetzt|jack|auch) )(?:verschieb|leg|pack|sortier|ordne|teil|raum|trenn|gruppier|steck|erstell|mach)\w*\b",
           r"\b(?:kannst du|konntest du|konnen sie|konnten sie|wurdest du|ich mochte|ich will|ich hatte gern) (?:[\w'.]+,? ){1,25}?(?:verschieben|sortieren|ordnen|aufteilen|legen|packen|trennen|gruppieren|aufraumen|erstellen|machen)\b"),
    "fr": (r"(?:^|[,:(–-] ?|\b(?:et|puis|ensuite|alors|jack|merci de|maintenant|aussi) )(?:mets|mettez|mettre|range|rangez|ranger|deplace[rz]?|trie[rz]?|classe[rz]?|repartis(?:sez)?|repartir|separe[rz]?|divise[rz]?|organise[rz]?|regroupe[rz]?|cree[rz]?|fais)\b",
           r"\b(?:peux-tu|tu peux|pourrais-tu|tu pourrais|pouvez-vous|pourriez-vous|je veux|je voudrais|j'aimerais)(?: que tu)? (?:[\w']+ ){0,3}?(?:mett(?:re|es)|ranger?s?|deplacer|trier|classer|repartir|separer|diviser|organiser|regrouper|creer|faire)\b"),
    "es": (r"(?:^|[,:(–-] ?|\b(?:y|luego|despues|por favor|jack|ahora|tambien) )(?:pon|ponme|ponga|mueve|mueveme|mueva|ordena|ordename|separa|separame|divide|divideme|clasifica|organiza|organizame|reparte|agrupa|mete|pasa|crea|haz|hazme)(?:l[aeo]s?)?\b",
           r"\b(?:puedes|podrias|puede|podria|quiero|quisiera|me gustaria|necesito)(?: que)? (?:[\w']+ ){0,3}?(?:pon(?:er|gas)|mover|muevas|ordenar|ordenes|separar|separes|dividir|dividas|clasificar|organizar|organices|repartir|agrupar|meter|pasar|crear|hacer)\w{0,3}\b"),
    "pt": (r"(?:^|[,:(–-] ?|\b(?:e|depois|entao|por favor|jack|agora|tambem) )(?:poe|ponha|coloca|coloque|move|mova|separa|separe|divide|divida|organiza|organize|arruma|arrume|agrupa|agrupe|passa|passe|cria|crie|faz|faca)(?:-(?:me|os|as))?\b",
           r"\b(?:podes|pode|poderias|poderia|consegues|quero|queria|gostaria|preciso)(?: que| de| d')? (?:[\w']+ ){0,3}?(?:por|colocar|coloques|coloque|mover|movas|separar|separes|dividir|dividas|organizar|organizes|arrumar|arrumes|agrupar|passar|criar|fazer)\b"),
}
_ALTROVE = {k: tuple(map(re.compile, v)) for k, v in _ALTROVE.items()}
# «Le foto vanno in Foto», «vorrei che le bolle finissero in Bolle»
_DEVONO_STARE = re.compile(r"\b(?:va|vanno|vada|vadano|andrebber?o?|andass?ero|andass?e|finisca|finiscano|finiss?ero|finiss?e|stiano|stess?ero|(?:deve|devono|dovrebbero|dovrebbe) (?:andare|finire|stare)|goes?|should go|belong|gehoren|kommen|sollen|vont|doivent aller|van|vao|devem ir|deben ir)\b (?:[\w']+ ){0,4}?(?:in|nell?\w*|dentro|insieme|into?|to|under|dans|en|a|em|na|no|para)\b")
# «I file li sposto io», «poi li metto dentro io», «ci penso io»
_LO_FA_LUI = re.compile(r"\b(?:(?:l[aeio]|ce l[aeio]|me l[aeio]|ci) )?(?:met+o|sposto|divido|sistemo|separo|smisto|riordino|ordino|faccio|penso|archivio|metteremo|spostero|mettero|divido|dividero|faro|sistemero|pensero) (?:poi |dentro |tutto |da |tutt[ie] |dopo |con calma |anche )*(?:io|noi|da solo|da sola|da me|a mano)\b|"
                         r"\b(?:i|we)(?:'ll| will|'m going to| can| want to)? (?:move|sort|put|do) (?:them|it|that|the files|the rest) (?:in )?(?:myself|ourselves|by hand|later)\b|\b(?:ich|je|yo|eu) [\w' ]{1,30} (?:selbst|moi-meme|yo mismo|eu mesmo)\b")
# «Metti le foto in Foto, il resto lo sistemo io»: di suo c'e' solo il resto, e l'ordine resta
_SOLO_IL_RESTO = re.compile(r"\b(?:(?:tutto )?il resto|gli altri|le altre|tutti gli altri|tutte le altre|il rimanente|quell[oi] che (?:resta|restano|rimane|rimangono|avanza|avanzano))\b[^.,;:!?\n]{0,25}$")
# «Devo metterle in ordine, lo faccio domani con calma», «la segretaria lunedi' deve mettere…», «come faccio a…?», «tu intanto dimmi quanti sono»: lo fara' lui, o un altro, o piu' tardi (27/12/2026)
_PIU_TARDI = (r"(?:domani|dopodomani|stasera|stanotte|piu tardi|dopo|con calma|un altro giorno|un'?altra volta|la settimana prossima|il mese prossimo|nel fine settimana|nel weekend|appena posso|prima o poi|uno di questi giorni|"
              r"quando (?:ho|avro|abbiamo|avremo|trovo) (?:un po' di |un attimo di )?(?:tempo|un attimo|un momento|voglia)|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)")
_LO_FA_DOPO = re.compile(rf"\b(?:l[aeio] |ci |me ne )?(?:faccio|faro|facciamo|faremo|metto|mettero|sposto|spostero|sistemo|sistemero|divido|dividero|riordino|riordinero|penso|pensero|occupo|occupero) (?:io |noi )?{_PIU_TARDI}\b|"
                         rf"\b{_PIU_TARDI},? (?:[\w']+ ){{0,2}}?(?:devo|dovro|dobbiamo|dovremo|voglio|vorrei|deve|devono|dovra|dovranno|l[aeio] faccio|l[aeio] sistemo|ci penso|mettero|spostero|dividero|sistemero|faro)\b|"
                         r"\bcome (?:faccio|si fa|si fanno|posso fare|devo fare|potrei fare)\b|"
                         r"\b(?:segretari[ao]|colleg(?:a|hi|he)|figli[oae]?|moglie|marito|sorella|fratello|mamma|papa|madre|padre|commercialista|capo|titolare|soci[oa]?|dipendent[ei]|assistente|stagista|ragazz[oaie]|tecnico|impiegat[oaie]|nipote)(?: [\w']+){0,2} (?:deve|devono|dovrebbe|dovrebbero|dovra|dovranno|puo|potrebbe)\b|"
                         r"\b(?:intanto|nel frattempo|per (?:ora|adesso|il momento)) (?:tu )?(?:dim+i|dim+el[aeio]|fam+i sapere|conta(?:mi|l[ei])?|guarda|controlla|ricorda(?:mi|mel[aeio])|segna(?:ti|mi|mel[aeio])|scrivi(?:mi|mel[aeio])|elenca(?:mi)?|mostra(?:mi)?|leggi(?:mi)?)\b")
# «Secondo te ha senso…?», «che ne pensi?», «stavo pensando di…», «non so se…»: chiede un parere, o ci sta ancora pensando. «Dividile come ti sembra giusto», «mettile dove secondo te stanno meglio» sono ordini
_UN_PARERE = re.compile(r"(?<!come )(?<!dove )(?<!quello )\b(?:secondo (?:te|voi|lei)|che (?:ne )?(?:pensi|dici|dite|pensate)\b(?! tu\b)|tu che (?:dici|ne pensi|faresti)|(?:ha|avrebbe) senso|conviene|(?:e|sarebbe) una buona idea|ti sembra (?:giusto|sensato|corretto|il caso|una buona idea)|"
                        r"faccio bene|(?:cosa|che cosa|che) (?:mi |ci )?consigli|st(?:o|avo) pensando (?:di|che|se)|pensavo (?:di|che|se)|mi chiedevo se|mi domando se|non so se|sono indecis\w)\b")
# Quello che c'e' davanti a un verbo che non e' un ordine: «come metti», «se dividi», «chi sposta», «non spostarli», «mia sorella divide»
_NON_E_UN_ORDINE = re.compile(r"\b(?:non|not|nicht|ne|no|nao|senza|mai|come|how|se|if|chi|che cosa|cosa|quando|perche|when|why|who|ha|hanno|aveva|wie|wenn|warum|comment|quand|pourquoi|como|cuando|quando|porque) (?:[\w']+ )?$")
# «Preparami un promemoria: foto in Foto, PDF in Carte»: e' una cosa da scrivere
_UNO_SCRITTO = re.compile(r"\b(?:guida|promemoria|elenco|lista|spiegazione|regol\w+|istruzion\w+|cartello|messaggio|mail|note|guide|list|reminder|message|anleitung|notiz|consigne|nota|aviso)\b")


def la_ordina(chiesto) -> bool:
    """Ha chiesto a Jack di spostarli: «metti le foto in Foto», «me li dividi per cliente?», «le foto vanno in Foto, i PDF in Carte». Non «ho messo le foto in Foto», «come faccio a mettere…», «i file poi li metto io»."""
    scritto = _FRA_VIRGOLETTE.sub(" X ", str(chiesto or "")[:6000])
    tutto = liscio(scritto).replace("’", "'")
    lui = list(_LO_FA_LUI.finditer(tutto))
    if any(not _SOLO_IL_RESTO.search(tutto[max(0, m.start() - 60):m.start()]) for m in lui) or _UN_PARERE.search(tutto) or _CI_RIPENSA.search(tutto):
        return False
    a_jack = _A_JACK if lui or _LO_FA_DOPO.search(tutto) else _VAI   # «il resto lo sistemo io», «lo faccio domani»: resta un ordine solo se a Jack dice «metti…», «puoi mettere…»
    lingua = fatto_lingue.lingua(scritto)
    for frase in re.split(r"[.;!?\n]+", tutto)[:60]:
        frase = " ".join(frase.split())[:900]
        if any(not _NON_E_UN_ORDINE.search(frase[:m.start()] + " ") for r in (*_ALTROVE.get(lingua, ()), *a_jack) for m in r.finditer(frase)):   # «dividi i download per tipo» sembra inglese, e «dividi» lo dice solo lui
            return True
    if a_jack is not _VAI:
        return False
    pezzi = [f for f in re.split(r"(?<=[.;!?\n])\s++", scritto)[:60] if f.strip()]
    if any(vuole_fare.solo_sapere(f) for f in pezzi):   # «da noi le foto vanno in Foto. Trovami il preventivo»: racconta come fanno, e vuole un'altra cosa
        return False
    for f in pezzi:
        t = " ".join(liscio(f).replace("’", "'").split())[:900]
        if _DEVONO_STARE.search(t) or len(in_ordine.regole(f)) >= 2 and not vuole_fare._UN_VERBO.search(vuole_fare._piatta(f)) and not vuole_fare._un_ordine(vuole_fare._piatta(f), f) and not _UNO_SCRITTO.search(t):
            return True   # «foto in Foto, pdf in Carte, excel in Conti»
    return False


def le_sue_parole(stato: dict) -> str:
    """La richiesta da cui si divide. Dopo un «sì, procedi» le regole sono quelle che ha detto lui: lette anche nella proposta di Jack («in Carte i due PDF, in Conti i due fogli») non tornavano piu' (26/12/2026)."""
    sue = estranei.chiesto_da_lui(stato)
    return sue if in_ordine.vuole(sue) or in_quale_cartella.vuole(sue) else estranei.intera(stato)


def _da_il_via(detto) -> bool:
    """«Si', procedi», «ok grazie». Non «ok, forse», «ok anzi aspetta»."""
    piatto = liscio(detto)
    return bool(_VIA_LIBERA.match(piatto)) and not (_NON_E_UN_VIA.search(piatto) or _CI_RIPENSA.search(piatto))


def lascia_stare(stato: dict) -> bool:
    """Ha detto di no: «…anzi no, lascia stare», «come non detto», «fermo»; e dopo una proposta «ok grazie, ci penso», «va bene, ti faccio sapere». Qui non si sposta niente, nemmeno se ci prova l'AI (27/12/2026)."""
    detto = stato.get("richiesta_intera") or estranei._richiesta(stato)
    piatto = liscio(_FRA_VIRGOLETTE.sub(" ", str(detto or "")[:6000])).replace("’", "'")
    no = None
    for no in _HA_DETTO_NO.finditer(piatto):   # conta l'ultimo: «…anzi no, lascia stare. Sposta invece i PDF in Carte» dopo chiede un'altra cosa, e l'AI non va fermata
        pass
    if no and len(piatto) - no.end() <= 80 and not la_ordina(piatto[no.end():]):
        return True
    return not stato.get("richiesta_intera") and estranei._continua(stato, detto) and bool(_HA_RIMANDATO.search(piatto))


def aspetta(stato: dict) -> bool:
    """Adesso si sposta, o prima vuole vedere? Dopo «fammi vedere prima come li divideresti», un «sì, procedi» e' il via. «Ok grazie, ci penso» e «anzi no, lascia stare» no."""
    detto = stato.get("richiesta_intera") or estranei._richiesta(stato)
    if vuole_vederla_prima(detto) or lascia_stare(stato):
        return True
    if stato.get("richiesta_intera") or not estranei._continua(stato, detto):
        return False
    return vuole_vederla_prima(estranei._richiesta_vera(stato.get("detti_prima") or [])) and not _da_il_via(detto)


# «Rinominale con la data e poi dividile», «fanne una copia», «butta i doppioni e dividi gli altri»: prima c'e' da fare un'altra cosa su quei file, o vanno copiati e non spostati
_PRIMA_ALTRO = re.compile(r"\b(?:rinomin\w*|(?:cambia|sistem|corregg|puli|met)\w* (?:[\w']+ ){0,3}?(?:nom[ei]|titol[oi])\b|copia(?:mi|l[aeio]|re|rl[aeio]|mel[aeio])?|copi(?:ami|al[ei])|duplic\w*|fa\w* (?:[\w']+ ){0,2}?copi[ae]|backup|back-up|elimin\w*|cancell\w*|butta(?:mi|re|l[ei]|rl[ei])?|cestin\w*|doppi\w*|"
                          r"cop(?:y|ies)|duplicat\w*|renam\w*|delet\w*|remove|trash|umbenenn\w*|kopier\w*|losch\w*|renomm\w*|copie[rz]|copie-l\w+|supprim\w*|renombr\w*|copiar\w*|borr(?:a|ar)\w*|renome\w*|apag(?:a|ar)\w*)\b")
# «Sì, ma le bolle no», «ok, però aspetta»: ha detto di si' a meta'
_A_META = re.compile(r"\b(?:ma|pero|non|no|senza|tranne|solo|soltanto|prima|dopo|invece|aspetta|annull\w*|rimett\w*|torna\w*|but|not|only|except|wait|undo|aber|nicht|nur|mais|pas|sauf|pero|sin|solo|mas|nao|sem)\b")


def divide(chiesto) -> bool:
    """«Me la metti in ordine? Le foto in Foto…»: e' una cartella da dividere, e non «quante battute ha Viola in Spegni la luce»."""
    return in_quale_cartella.vuole(chiesto) or bool(pronti_file.gruppi(chiesto)) and not in_quale_cartella._solo_le_cartelle(str(chiesto)) or fatto_lingue.lingua(chiesto) not in ("", "it") and in_ordine.vuole(chiesto) and len(in_ordine.regole(chiesto)) >= 2


def non_adesso(stato: dict) -> bool:
    """Le regole le ha dette, ma a Jack non ha chiesto di farlo adesso: «devo metterle in ordine, lo faccio domani», «come faccio a…?», «secondo te ha senso?», «…anzi no, lascia stare»; e dopo una proposta «ok grazie, ci penso», «e le note?».
    L'app allora non sposta niente da sola, e sotto l'elenco non mette chiamate pronte: ogni chiamata pronta e' anche una promessa, e l'app la farebbe quando l'AI risponde senza averla fatta (27/12/2026)."""
    detto = estranei._richiesta(stato)
    if not stato.get("richiesta_intera") and estranei._continua(stato, detto):
        piatto = liscio(detto)
        dopo_altro = any(c[0] == "user" for c in stato.get("detti_prima") or [])   # un primo messaggio corto («sposta solo le foto in Foto») non risponde a niente
        if dopo_altro and _A_META.search(piatto) or _NON_E_UN_VIA.search(piatto) or _CI_RIPENSA.search(piatto):   # «annulla», «no, rimettili com'erano», «sì ma le foto no», «ok, ti faccio sapere»
            return True
        if la_ordina(detto) or _VIA_LIBERA.match(piatto):   # «sì, procedi»: adesso lo chiede
            return False
        if vuole_fare.solo_sapere(detto):   # «e le note dove vanno?», «quanti sono in tutto?». «Quella sul desktop», detto a Jack che l'aveva chiesto, lascia l'ordine di prima
            return True
    return not la_ordina(estranei.chiesto_da_lui(stato))


def subito(stato: dict, cartelle: list[str]) -> bool:
    """L'ha chiesto lui, con questo messaggio o dicendo di si', e non c'e' altro da fare prima. cartelle: come si chiamano quelle dove vanno («Da buttare» non chiede di buttare niente)."""
    sue, detto = estranei.chiesto_da_lui(stato), estranei._richiesta(stato)
    seguito = not stato.get("richiesta_intera") and estranei._continua(stato, detto)
    if non_adesso(stato) or seguito and (_A_META.search(liscio(detto)) or not la_ordina(detto) and not _VIA_LIBERA.match(liscio(detto))):   # «annulla», «e le note?», «no, rimettili com'erano», «ok grazie, ci penso»
        return False
    senza = liscio(sue[:6000])
    for c in cartelle:
        senza = senza.replace(liscio(c), " ")
    if _PRIMA_ALTRO.search(senza) and "rinomina" not in (stato.get("fatto_ai_file") or ()):
        return False
    return divide(sue) and (not seguito or la_ordina(sue)) and not aspetta(stato) and not estranei.solo_leggere(stato)   # dopo un «sì, procedi» conta anche la richiesta di prima: se non era un ordine decide l'AI
