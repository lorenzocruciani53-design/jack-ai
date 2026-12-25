"""«Sposta Rosa dai Verdi ai Gialli e Bruno nei Blu»: chi va dove lo capisce il codice, con davanti il file appena letto (25/12/2026).

L'AI vera ha letto il file delle squadre, e poi ha cambiato «Rosa» in «Rosa», ha aggiunto «Rosa» in fondo e ha detto che non si poteva. Chi sono i gruppi e chi ci sta dentro lo dice il file, chi va dove
lo dice la richiesta: messi insieme danno la chiamata intera, «sposta_righe» (righe_intere.py). Si scrive solo quando ogni nome detto sta in un gruppo solo e ha una destinazione, e quando e' davvero una
richiesta: «non spostare Rosa», «se piove sposta Rosa», «Mario dice di spostare Rosa: che ne pensi?» non lo sono. Nel dubbio si tace e decide l'AI: una chiamata pronta sbagliata l'app la farebbe da sola.
- nota():  sotto al file appena letto, la chiamata pronta;
- prima(): sta per scrivere o cambiare parole in quel file, e le righe da spostare sono ancora al loro posto.

Gira sul server."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, righe_intere
from .quale_riga import liscio

_I = re.IGNORECASE
_SPOSTA = re.compile(r"\b(?:spost\w*|trasfer\w*|passa(?:no|re|lo|la|li|le)?|passi|passino|mett(?:i|ere|iamo|ila|ilo|ili|ile)|va(?:nno|da|dano)?|mand(?:a|ala|alo|are)|cambia(?:no|re)?\s+(?:di\s+)?(?:squadra|gruppo|tavol\w*|posto|turno|class\w|camera|stanza|"
                     r"sezione|lista|colonna)|gioca(?:no)?|move[sd]?|transfer\w*|put|shift\w*|goes|go|verschieb\w*|setz\w*|wechsel\w*|kommt|d[eé]plac\w*|met[st]|mettre|passe\w*|muev\w*|mover?|pasa\w*|pon(?:er)?|coloca\w*|mova\w*|passar?)\b", _I)
_SICURO = re.compile(r"\b(?:spost\w*|trasfer\w*|passa\w*|passi\w*|cambia\w*|move[sd]?|transfer\w*|shift\w*|verschieb\w*|wechsel\w*|d[eé]plac\w*|muev\w*|mover?|pasa\w*|mova\w*)\b", _I)
_NON_SPOSTA = re.compile(r"\b(?:copi(?:a|are|ali|ale|alo|ala|ami)|duplic\w+|anche (?:a|ai|al|alla|alle|nei|nel|nella|nelle|negli|fra|tra|sotto|coi)|aggiung\w+|also (?:to|in|under)|copy|add|kopier\w*|hinzu\w*|copie[rz]?|ajout\w*|cop[ií]a\w*|agreg\w*|a[nñ]ad\w*|adicion\w*)\b", _I)
_GENERICHE = {"squadra", "squadre", "gruppo", "gruppi", "tavolo", "tavola", "lista", "elenco", "sezione", "team", "turno", "classe", "camera", "stanza", "group", "table", "list", "section", "gruppe", "tisch", "liste", "groupe", "equipe", "equipo", "mesa", "grupo"}
# «Rosa va nella squadra gialla», e fra i giocatori c'e' una Nella.
_PAROLINE = set("a ai al alla alle allo agli da dal dai dalla dalle dallo dagli di del dei della delle dello degli in nel nei nella nelle nello negli su sul sui sulla sulle con per tra fra e ed o ma poi il lo la i gli le un una uno "
                "the and of to from in into with an der die das den dem des und zu les des du de et aux en el los las y com os as um uma para mit von".split())
_ART = r"(?:\s+(?:il|lo|la|i|gli|le|the|der|die|das|den|dem|les?|los|las|el|os?|as?|quell[aeio]|squadr[ae]|grupp[oi]|team|tavolo|lista|elenco|sezione|group|table|list|section|gruppe|groupe|equipo|grupo|mesa|dei|degli|delle|del|della|di|of)){0,3}"
_DA = re.compile(rf"\b(?:da|dal|dallo|dalla|dai|dagli|dalle|dall|from|von|vom|aus|de|du|des|del|desde|do|dos|das|dentre|levandol[aoie]|togliendol[aoie])['’]?{_ART}\s*[«\"“']?$", _I)
_A = re.compile(rf"(?:\b(?:a|al|allo|alla|ai|agli|alle|all|in|nel|nello|nella|nei|negli|nelle|nell|con|col|coi|sotto|tra|fra|verso|to|into|under|with|in|zu|zum|zur|nach|unter|ins?|au|aux|dans|sous|en|para|pra|no|na|nos|nas|ao|aos)['’]?|[:=>→])"
                rf"{_ART}\s*[«\"“']?$", _I)
# ---- quando non e' una richiesta di spostare, o non si capisce quale (sul testo senza accenti e in minuscolo)
_NEGA = re.compile(r"\b(?:non|no|not|(?:do|does|did|must|should|ca|wo)n'?t|cannot|never|mai|nemmeno|neanche|neppure|senza|without|nicht|kein\w*|niemals|ohne|pas|jamais|sans|nunca|jamas|sin|nao|sem|evit\w+|avoid|"
                   r"lasci\w*|rest(?:a|ano|i|ino|are)|riman\w+|leave|keep|stays?|remains?|lass\w*|bleib\w*|laiss\w+|deja\w*|qued\w+|deix\w+|fica\w*)\b")
# «e dimmi se sono pari», «se puoi»: non sono condizioni
_E_DIMMI = re.compile(r"(?:(?<=[,;:])|\b(?:e|ed|and|und|et|y)\b|^)\s*(?:(?:poi|alla fine|then|dopo)\s+)?(?:dimmi|fammi (?:sapere|vedere)|controlla|verifica|vedi|guarda|tell me|let me know|check|show me|"
                      r"sag mir|dis[- ]moi|d[ií]me|diga-me|me diga)\b"
                      r".*?(?=\b(?:e|ed|and|und|et|y)\s+(?:poi\s+|then\s+|dann\s+)?(?:sposta|trasferisci|passa|metti|move|put|transfer|verschieb|setz|d[eé]place|mets|mueve|pasa|pon|mova|coloca)|$)", _I)
_CORTESIA = re.compile(r"\b(?:(?:se|quando|appena) (?:puoi|riesci)|se (?:possibile|ti va|non ti dispiace)|(?:if|when) you can|if possible|wenn (?:möglich|du kannst)|si (?:possible|tu peux|puedes|es "
                       r"posible)|s['’]il (?:te|vous) "
                       r"pla[iî]t|se (?:puder|poss[ií]vel))\b", _I)
_SI = re.compile(r"\bs(?:i\b|'il\b|'ils\b)")   # in francese e in spagnolo e' «se»; in italiano no («Rosa si sposta»)
_FR_ES = re.compile(r"\b(?:deplac\w*|mets|mettez|mettre|passez|muev\w*|mover|pon(?:er|lo|la)?|pasa[rl]\w*|dans|chez|los|las)\b")
_NIENTE_ALTRO = re.compile(r"\b(?:altr\w+|rest[oi]|nient\w*|nulla|else|anything|nothing|others?|rest|ander\w*|sonst|autres?|reste|rien|otr[oa]s?|demas|nada|outr[oa]s?)\b")
_CLAUSOLE = re.compile(r"[,;:()]|\b(?:e|ed|ma|pero|and|but|und|aber|et|mais|y|mas|senza|lasciando|without|leaving|ohne|sans|en laissant|sin|dejando|sem|deixando)\b")
_FERMA = re.compile(r"\b(?:anzi|ripensandoci|lascia (?:stare|perdere)|non far(?:lo|la|e)|aspetta\w*|chiedi(?:mi|melo|mela)|conferma\w* prima|scherz\w+|never ?mind|on second thought|don'?t do it|wait|ask "
                    r"me|actually|warte|frag mich|vergiss|attends|demandes?[- ]moi|"
                    r"espera|preguntame|pergunte?(?:-me)?)\b")
_DUBBIO = re.compile(
    r"\b(?:tranne|eccett[oa]|a parte|fuorche|salvo|esclus[oaie]|meno che|except|excluding|apart from|other than|ausser|bis auf|sauf|hormis|excepte?|excepto|menos|exceto|"   # qualcuno resta fuori
    r"tutt[iae](?! e (?:due|tre|quattro|cinque|sei))|everyone|everybody|all(?!')|tous|toutes|todos|todas|"
    r"gia|already|schon|bereits|ya|ja|ieri|yesterday|gestern|hier|ayer|ontem|"   # e' una cosa fatta
    r"spostat\w+|trasferit[oaie]|passat[oaie]|mess[oaie]|moved|transferred|shifted|went|verschoben|gewechselt|versetzt|gesetzt|movid[oa]s?|movio|pasad[oa]s?|paso|passad[oa]s?|moveu|passou|"
    r"se|if|unless|whether|wenn|falls|ob|sinon|caso|a meno|qualora|quando|appena|finche|when|once|until|sobald|bevor|bis|quand|des que|cuando|cuanto|antes de|prima d[ie']\w*|before|avant "
    r"de|"   # vale solo a una condizione, o piu' tardi
    r"(?<!di )(?<!per )(?:domani|stasera|stanotte|dopodomani)|piu tardi|poi ti|tomorrow|tonight|later|morgen|spater|demain|plus tard|manana|luego|amanha|depois|ricorda\w*|remind|erinner\w*|rappell\w+|"
    r"recuerda\w*|lembr\w+|"
    r"forse|magari|maybe|perhaps|vielleicht|peut-etre|quizas?|talvez|convien\w*|converrebbe|dovrei|dovremmo|devo|should|soll(?:te)?|sollen|devrai\w*|deberia\w*|deveria\w*|vorrei (?:capire|sapere|vedere)|"
    r"voglio (?:capire|sapere|vedere)|secondo (?:te|me)|"
    r"pens[iao]|pensavo|think|thinking|denk\w+|meinst|penses?|piensas?|acha[sr]?|che ne dici|cosa succede|come verrebbe|what if|what happens|proponi\w*|simula\w*|immagina\w*|suppon\w+|imagine|suppose|"
    r"dice|dicono|diceva|detto|chiede|chiedono|chiest[oaie]|vuole|vogliono|vorrebbe\w*|says?|said|tells?|told|wants?|asks?|asked|sagt|sagte|meint|will|mochte|dit|veut|demande|dijo|quiere|pide|diz|disse|"
    r"quer|(?:scriv\w+|avvis\w+|di'?|dir[ei]\w*|dica|comunic\w+|spieg\w+|annunci\w+|riferi\w+|telefon\w+|manda\w* un \w+|write|explain|schreib\w*|sag|ecri\w+|dis|escrib\w+|escrev\w+|diga|dizer|decir) "
    r"(?:a|al|alla|ai|agli|to|an|au|aux)\b|"   # lo dice un altro, o va detto a un altro
    r"lei|lui|loro|(?:quest|quell)[oaie](?= (?:ai|al|alla|alle|nei|nel|nella|nelle|coi|va|vanno)\b)|she|he|they|her|him|them|this one|that one|sie|ihn|ihr|ihm|elle|eux|ella|ellos?|ellas|ela|ele|eles|elas|"
    r"l'un[oa]?|l'altr[oa]|(?:il|la) (?:prim[oa]|second[oa]|terz[oa])|former|latter|"   # chi, non si sa
    r"rispettivamente|respectively|jeweils|beziehungsweise|respectivement|respectivamente|a turno|"
    r"scambi\w*|swap\w*|tausch\w*|echang\w+|intercambi\w*|troque|troca)\b")
_DOMANDA = re.compile(r"\b(?:perche|come mai|chi|quale|quali|quant[oaie]|dove|cosa|che cosa|giusto|vero|possibile|why|who|which|where|how|what|right|is it|are|warum|wieso|wer|welche\w*|wo|wie|pourquoi|qui|"
                      r"quel\w*|ou|comment|est-ce|por que|quien|cual|donde|como|quem|qual|onde)\b")
_MI_FAI = re.compile(r"\b(?:(?:mi|ci|me l[oaei]|ce l[oaei]) \w+|puoi|potresti|riesci|riusciresti|sposti|spostami|sposteresti|metti|metteresti|passi|passeresti|trasferisci|can you|could you|would you|will "
                     r"you|can we|please|kannst du|konntest du|konnen sie|bitte|peux[- ]tu|pourrais[- ]tu|"
                     r"pouvez[- ]vous|pourriez[- ]vous|tu peux|puedes|podrias|puede|mueves|pasas|podes|pode|poderia|voce pode|consegues)\b")
_IN_CIMA = re.compile(r"\b(?:in cima|(?:all'|a l')?inizio|al primo posto|per prim[oaie]|come prim[oaie]|(?:at|to) the (?:top|beginning|start)|as (?:the )?first|ganz oben|an(?:s| den) (?:anfang|erste "
                      r"stelle)|en haut|au debut|en (?:tete|premier)|al (?:principio|inicio)|arriba|en primer lugar|"
                      r"no topo|no inicio|em primeiro)\b")
_CIMA_DI = re.compile(r"\b(?:top|beginning|start|inizio|anfang|debut|tete|principio|inicio|topo)\s+(?:of|di|del|dei|degli|della|delle|von|der|des?|du|do|dos|das?|de (?:la|los|"
                      r"las))(?:\s+the)?\s*[«\"“']?$")   # «to the top of Gialli»
_ACCANTO = re.compile(r"\b(?:prima|dopo|sopra|davanti|dietro|accanto|vicino|al posto|invece|before|after|above|below|behind|between|next|instead|in place|vor|hinter|neben|zwischen|statt|anstelle|avant|"
                      r"apres|devant|derriere|a cote|a la place|entre|antes|despues|encima|debajo|junto|"
                      r"en lugar|depois|acima|abaixo|ao lado|no lugar|fra|tra)(?:\s+(?:a|al|alla|di|del|della|d[ieao]|to|of|von|de|du))?(?:\s+(?:il|la|lo|the))?\s*$")
_COMANDA = re.compile(r"\W*(?:sposta|metti|passa|trasferisci|manda|move|put|transfer|shift|verschieb\w*|setz\w*|deplace|mets|mueve|pasa|pon|mova|coloca)\b")   # «Sposta Rosa nei Gialli, va bene?»
_CORREGGE = re.compile(r"\W*(?:no|non|nein|not|nao|scusa\w*|sorry|pardon|ops|oops|meglio|invece|rather|instead|lieber|plutot|mejor|melhor|cioe|volevo dire|i mean)\b")   # «No, nei Blu!»
_OPPURE = re.compile(r"(?<!\be )(?<!\by )\b(?:o|od|oppure|ovvero|or|oder|ou|u)\b")
_TRA_NOMI = re.compile(r"^[\s,;]*(?:(?:e|ed|and|und|et|y|&|con|insieme a|anche)\s+)?(?:(?:il|lo|la|i|gli|le|the)\s+)?[\s«»\"“”']*$", _I)

# Che cosa puo' stare accanto a un nome senza farne parte: «Maria Rosa» e «Rosa Rossi» non sono per forza la «Rosa» del file.
_ACCANTO_A_UN_NOME = _PAROLINE | righe_intere._TITOLI_DI_CORTESIA | set(
    "che sia anche pure solo soltanto invece subito adesso ora oggi quindi allora inoltre infine direttamente verso sotto dentro fuori sta stava era gioca giocava cambia cambiano chi si mi ci coi col nell all dall "
    "nome cognome riga voce persona giocatore giocatrice alunno alunna allievo allieva ospite invitato invitata amico amica collega bambino bambina ragazzo ragazza attivita compito punto prodotto articolo "
    "who which also just only now then please too over out is into under changes line row name player item task entry guest both "
    "die auch nur jetzt dann bitte zeile namen spieler spielerin aufgabe steht ist geht nach unter ins aus vom zum zur "
    "aussi seulement maintenant puis qui ligne nom joueur joueuse tache element est chez vers dans sous au "
    "tambien ahora luego que linea fila nombre jugador jugadora tarea elemento esta desde hacia por "
    "tambem so agora linha jogador jogadora tarefa do da dos das ao aos no na nos nas pro pra esta vai".split())
_PRENDE = re.compile(r"(?:togli\w*|lev\w+|prend\w+|port\w+|toglier\w*|inser\w+|take|remove|bring|get|have|let|nimm|hol\w*|bring\w*|enlev\w*|retir\w*|fai\w*|fate|fais|faites|quit\w*|sac[ao]\w*|tir[ae]\w*|"
                     r"haz|faca|bewege?)", _I)


def _nome_a_meta(liscia: str, viste: list[tuple[int, int, str, str]]) -> bool:
    """Accanto al nome trovato c'e' una parola che potrebbe farne parte: chi sia non si sa, e un'altra persona non si sposta."""
    for da, a, che, _v in viste:
        accanto = (re.search(r"([^\W\d_]+)['’]?\s+$", liscia[:da]), re.match(r"\s+([^\W\d_]+)", liscia[a:])) if che == "nome" else ()
        for m, inizio in zip(accanto, (0, a)):
            if m and m[1] not in _ACCANTO_A_UN_NOME and not _SPOSTA.fullmatch(m[1]) and not _PRENDE.fullmatch(m[1]) and not any(x <= inizio + m.start(1) < y for x, y, _c, _w in viste):
                return True
    return False


def _corpo(testo) -> str:
    """Il testo del file, senza la riga che dice come si chiama e senza la nota in fondo."""
    righe = str(testo or "").replace("\r\n", "\n").split("\n")
    if righe and re.match(r"\s*«[^»]{1,300}»", righe[0]):
        righe = righe[1:]
    t = "\n".join(righe)
    fine = min((k for k in (t.find("(Testo scritto da altri"), t.find("(Uguale a prima")) if k > 0 and not t[max(0, k - 200):k].rpartition("\n")[2].strip()), default=len(t))
    return t[:fine].strip("\n")


def _radice(t: str) -> str:
    return " ".join(p[:-1] if len(p) > 3 and p[-1] in "aeiou" else p for p in liscio(t).split())


def _nudo(t: str) -> str:
    return righe_intere._nudo(re.sub(r"^#{1,6}\s+", "", t))


def _gruppi(testo: str) -> dict[str, list[str]]:
    """{titolo: [quello che c'e' sotto]}, come sta scritto nel file."""
    carta, fuori = righe_intere._Carta(testo, "testo"), {}
    if len(carta.b) > 4000:
        return {}
    for i, g in enumerate(carta.generi):
        if g and (voci := carta.sotto(i)) and len(carta.b[i].testo.strip()) <= 80:
            fuori.setdefault(carta.b[i].testo.strip(), []).extend(righe_intere._spoglia(carta.b[k].testo) for k in voci)
    for b in carta.b:
        if f := righe_intere._fila(b.testo):
            fuori.setdefault(f[0].strip(" :*-–•·"), []).extend(f[1])
    return {t: v for t, v in fuori.items() if _nudo(t)}


def _menzioni(chiesto: str, gruppi: dict[str, list[str]]) -> list[tuple[int, int, str, str]]:
    """[(da, a, "nome" | "gruppo", com'e' scritto nel file)], nell'ordine in cui li dice. Vince il piu' lungo."""
    t, trovate = liscio(chiesto), []
    if len(t) != len(chiesto):   # una lettera che senza accento diventa due: i posti non tornano piu'
        chiesto = t
    primi: dict[str, set[str]] = {}
    for voci in gruppi.values():
        for v in voci:
            if (corto := _nudo(re.split(r"[(,;:–—]|\s-\s|\s\d", v)[0])) and corto != _nudo(v):
                primi.setdefault(corto, set()).add(v)
    cerca = [(_nudo(v), "nome", v) for voci in gruppi.values() for v in voci] + [(c, "nome", next(iter(vv))) for c, vv in primi.items() if len(vv) == 1]
    for g in gruppi:
        n = _nudo(g)
        cerca += [(n, "gruppo", g)] + ([(" ".join(p), "gruppo", g)] if (p := [x for x in n.split() if x not in _GENERICHE]) and " ".join(p) != n else [])
    for parole, che, vero in dict.fromkeys(cerca):
        if len(parole) < 2 or len(parole) > 80:
            continue
        for m in re.finditer(rf"(?<!\w){re.escape(parole)}(?!\w)", t):
            if parole not in _PAROLINE or chiesto[m.start()].isupper() and m.start():
                trovate.append((m.start(), m.end(), che, vero))
    radici = {}
    for g in gruppi:
        radici.setdefault(_radice(" ".join(x for x in _nudo(g).split() if x not in _GENERICHE)), []).append(g)
    for m in re.finditer(r"(?<!\w)[^\W\d_]{4,}(?!\w)", t):   # «nei gialli», e nel file «Squadra gialla»
        if len(gg := radici.get(_radice(m[0])) or []) == 1 and not any(a <= m.start() < b for a, b, _c, _v in trovate):
            trovate.append((m.start(), m.end(), "gruppo", gg[0]))
    fuori: list = []
    for x in sorted(trovate, key=lambda x: (x[0], -x[1])):
        if not fuori or x[0] >= fuori[-1][1]:
            fuori.append(x)
        elif x[:2] == fuori[-1][:2] and x[2:] != fuori[-1][2:]:   # le stesse parole sono due cose diverse: non si sa
            return []
    return fuori


def _in_dubbio(frase: str, viste: list[tuple[int, int, str, str]]) -> bool:
    """Quella frase vieta, racconta, chiede un parere, mette una condizione, o non dice chi va dove."""
    t = liscio(frase)
    if _DUBBIO.search(t) or _SI.search(t) and _FR_ES.search(t) or re.search(r"d[eé]placée?s?\b", frase.lower()):
        return True
    if viste and t.rstrip(" \"'»)").endswith("?") and not _COMANDA.match(t) and (_DOMANDA.search(t) or not _MI_FAI.search(t)):   # «Mi sposti Rosa?» lo chiede; «Rosa va nei Gialli?» se lo chiede
        return True
    da = 0
    for fine in [*(m.start() for m in _CLAUSOLE.finditer(t)), len(t)]:
        for n in _NEGA.finditer(t, da, fine):
            nomina = any(da <= v[0] < fine for v in viste)
            if n[0] == "no" and any(v[2] == "gruppo" and 0 <= v[0] - n.end() <= 2 for v in viste):   # «no Gialli», in portoghese: nei
                continue
            if nomina or not _NIENTE_ALTRO.search(t, da, fine):   # «e il resto non toccarlo», «gli altri lasciali li'» vanno bene
                return True
        da = fine
    for (_a, b, che, _v), (c, _d, altro, _w) in zip(viste, viste[1:]):
        if che == altro and _OPPURE.search(t[b:c]):
            return True
    return any(v[2] == "nome" and _ACCANTO.search(t[:v[0]]) for v in viste)


def mosse(chiesto, testo) -> tuple[list[dict], bool, list[str]]:
    """([{"riga", "sotto"}], l'ha detto con «sposta», i nomi detti che nel file non ci sono). ([], False, []) = non e' questo, o non si capisce."""
    niente: tuple = ([], False, [])
    chiesto = " ".join(str(chiesto or "").split())
    if not chiesto or len(chiesto) > 3000 or not _SPOSTA.search(chiesto):
        return niente
    fuori: list[dict] = []
    sicure, mancano, ripensati = True, [], set()
    gruppi = _gruppi(_corpo(testo))
    if len(gruppi) < 2 or _FERMA.search(liscio(chiesto)):
        return niente
    for frase in re.split(r"(?<=[.!?;])\s+", chiesto):
        frase = _CORTESIA.sub(" ", _E_DIMMI.sub(" ", frase))
        viste = _menzioni(frase, gruppi)
        if not _SPOSTA.search(frase):   # «Bruno però no», «No, nei Blu!»; ma «Quanti restano nei Verdi?» non cambia niente
            if viste and _CORREGGE.match(liscio(frase)):
                return niente
            ripensati |= {v[3] for v in viste if v[2] == "nome"} if _in_dubbio(frase, viste) else set()
            continue
        if _in_dubbio(frase, viste):
            return niente
        if _NON_SPOSTA.search(frase):
            continue
        if not any(v[2] == "nome" for v in viste) or not any(v[2] == "gruppo" for v in viste):
            continue
        liscia, squadre = liscio(frase), []   # [[nomi], da, a]
        if _nome_a_meta(liscia, viste):
            return niente
        eventi, prima = [], 0
        for da, a, che, vero in viste:
            verso = "" if che == "nome" else "a" if _CIMA_DI.search(liscia[:da]) else "da" if _DA.search(liscia[:da]) else "a" if _A.search(liscia[:da]) else "?"
            if verso == "?":
                return niente
            eventi.append((da, a, che, vero, verso))
        dopo = eventi[0][2] == "gruppo" and eventi[-1][2] == "nome"   # «nei Gialli metti Rosa, nei Blu Bruno»
        da_dove = a_dove = ultimo = ""
        for da, a, che, vero, verso in eventi:
            if che == "gruppo":
                if verso == "da":
                    da_dove = vero
                else:
                    a_dove = vero
                if not dopo and squadre:
                    ultima = squadre[-1]
                    if verso == "a" and ultima[2] and ultima[2] != vero:   # «Rosa, che sta nei Verdi, va nei Gialli»; ma «Rosa nei Gialli e nei Blu» non si sa
                        if not all(n in gruppi[ultima[2]] for n in ultima[0]):
                            return niente
                        ultima[1] = ultima[2]
                    ultima[1 if verso == "da" else 2] = vero
            elif squadre and ultimo == "nome" and _TRA_NOMI.match(liscia[prima:da]):
                squadre[-1][0].append(vero)
            else:
                squadre.append([[vero], da_dove if dopo else "", a_dove if dopo else ""])
            prima, ultimo = a, che
        for nomi, da, a in squadre:
            if not a:
                return niente
            for n in nomi:
                dove = [g for g, voci in gruppi.items() if n in voci]
                if a in dove and len(dove) == 1:
                    continue   # ci sta gia'
                if da and da not in dove or not da and len([g for g in dove if g != a]) != 1:
                    return niente
                fuori.append({"riga": n, "sotto": a, **({"da": da} if da and len(dove) > 1 else {})})
        sicure = sicure and bool(_SICURO.search(frase))
        tra = frase[min(e[0] for e in eventi):max(e[1] for e in eventi)] if len(liscia) == len(frase) else ""
        coperti = [(e[0] - min(x[0] for x in eventi), e[1] - min(x[0] for x in eventi)) for e in eventi]
        if _IN_CIMA.search(liscia):
            if len({a for _n, _d, a in squadre}) > 1:
                return niente
            fuori = [{**x, "in_cima": True} if x["sotto"] == squadre[0][2] else x for x in fuori]
        mancano += [m[0] for m in re.finditer(r"(?<![\w.])[A-ZÀ-Ý][a-zà-ÿ]{2,}(?!\w)", tra) if not any(x <= m.start() < y for x, y in coperti)]
    if ripensati & {x["riga"] for x in fuori} or len({x["riga"] for x in fuori}) != len({(x["riga"], x["sotto"]) for x in fuori}):   # la stessa riga in due posti
        return niente
    return (fuori, sicure, list(dict.fromkeys(mancano))[:5]) if fuori else niente


def _json(a: dict) -> str:
    return json.dumps(a, ensure_ascii=False)


def nota(stato: dict, dove, testo, chiesto) -> str:
    """Sotto a un file appena letto: le righe da spostare, con la chiamata intera."""
    dove = str(dove or "")
    if not dove.lower().endswith(righe_intere.TIPI) or "sposta_righe" in (stato.get("fatto_ai_file") or ()) or not isinstance(chiesto, str):
        return ""
    try:
        fa, sicure, mancano = mosse(chiesto, testo)
    except (righe_intere.Errore, RecursionError):
        return ""
    if not fa:
        return ""
    a = {"azione": "sposta_righe", "file": [dove], "righe": fa}
    stato["righe_da_spostare"] = {"dove": re.split(r"[\\/]", dove)[-1].lower(), "chiamata": a, "detta": 0}
    if sicure and not mancano:
        al_posto_suo.promessa(stato, [("pc_file_cambia", a)])
    return (f"\n\n(Dall'app, la chiamata pronta per spostare le righe che ha chiesto, tutte insieme: pc_file_cambia {_json(a)}. Ogni riga si toglie da dov'e' e va in fondo al suo gruppo; il resto non si tocca."
            + (f" Nel file {'non c’e’' if len(mancano) == 1 else 'non ci sono'}: {', '.join(f'«{m}»' for m in mancano)}. Diglielo." if mancano else "") + ")").replace("’", "'")


def prima(stato: dict, azione: str, a: dict) -> str:
    """Sta per scrivere in quel file un'altra cosa, e le righe sono ancora da spostare. "" = va bene."""
    c = stato.get("righe_da_spostare")
    file = a.get("file")
    file = [file] if isinstance(file, str) else list(file or [])
    if not c or azione not in ("cambia_testo", "scrivi", "sposta", "copia") or c["detta"] >= 2 or "sposta_righe" in (stato.get("fatto_ai_file") or ()) \
            or len(file) != 1 or re.split(r"[\\/]", str(file[0]))[-1].strip().lower() != c["dove"]:
        return ""
    c["detta"] += 1
    return f"NON FATTO: cosi' le righe non cambiano posto. Una riga si sposta intera, e tutte in una volta: pc_file_cambia {_json(c['chiamata'])}"
