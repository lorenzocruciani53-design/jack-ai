"""«Text Mum: I'm running late», «escribe a Mamá por WhatsApp: llego tarde»: il messaggio da mandare, chiesto in un'altra lingua (25/12/2026).

In italiano lo capisce azioni_pc.veloce. Qui inglese, spagnolo, francese, tedesco e portoghese, con la stessa prudenza: il testo comincia dopo i due punti o sta tutto fra
virgolette, la persona ha un nome, e non c'e' nient'altro da fare. Con un dubbio si ritorna None e ci pensa l'AI: meglio non capire che cercare «File» fra le chat di uno
che voleva scrivere in un file. Dopo la strada e' la stessa: la chat giusta, la conferma, la ricevuta (pc_veloce).

In quelle lingue sono scritte qui anche le poche frasi che il codice dice da solo: senza AI non le tradurrebbe nessuno."""
from __future__ import annotations

import re
import unicodedata

from . import conoscenti

LINGUE = ("en", "es", "fr", "de", "pt")
MASSIMO = 1700
_TESTA = 110     # caratteri prima del testo: «hey Jack, can you please send a WhatsApp message to the group Calcetto» ne fa settanta

_NOME = r"[^,;?!/\\]{2,40}?"
_CON_WA = re.compile(r"(?i)\b(?:whats ?app|whats|wasap|guasap|wpp|zap)\b")

# Prima del testo, in ogni lingua: un saluto, «puoi», «apri WhatsApp e», il verbo, la persona, «su WhatsApp». Sempre su una riga sola, senza spazi doppi. «No» vuole la virgola:
# «no, escribe a Marta» corregge, «não manda pra Ana» vieta.
_EN_UN = r"(?:a|an|another|this|the following) (?:quick |short |whatsapp |text )?(?P<{}>message|text|msg|whatsapp)"
_VELOCE_EN = re.compile(
    r"(?i)^(?:(?:hey|hi|hello|ok|okay|so|now|and|then|please|pls|jack|yes|just|no[,!.])[ ,!.]+)*(?:(?:can|could|would|will) you (?:please |just )*)?"
    r"(?:(?:open|go (?:to|on|into)) (?:my )?whatsapp(?:,? and| and then|, then|,) )?(?:"
    rf"(?P<verbo>text|message|whatsapp) (?P<a>{_NOME})|"
    rf"send (?P<b>{_NOME}) {_EN_UN.format('un1')}|"
    rf"(?:send|write) (?:(?:{_EN_UN.format('un2')}|(?P<un3>message|text|msg)) )?(?:(?:on|via) whatsapp )?to (?P<c>{_NOME})|"
    rf"(?:send|write) (?P<d>{_NOME})(?= (?:on|via|over) whatsapp)"
    r")(?: (?:on|via|over|using|through) whatsapp)?(?: saying| that says)?$")
_WA_ES = r"(?:whats ?app|whats|wasap|guasap|wpp)"
_VELOCE_ES = re.compile(
    r"(?i)^(?:(?:hola|oye|ok|okay|vale|bueno|venga|ahora|luego|entonces|y|s[ií]|no[,!.]|jack|por favor|porfa)[ ,!.]+)*(?:(?:me )?(?:puedes|podr[ií]as|puede|podr[ií]a) )?"
    rf"(?:(?:abre|abrir|ve a|entra en|entra a) (?:el )?{_WA_ES}(?:,? y| y luego|,) )?"
    r"(?:escr[ií]b[eí]|escribir|m[aá]nd[aá]|mandar|env[ií][aá]|enviar)(?:le)?"
    rf"(?: (?:(?:un|este|el siguiente|otro) )?(?P<un1>mensaje|mensajito|msj|{_WA_ES})(?: de {_WA_ES})?)?(?: (?:por|en|v[ií]a) (?:el )?{_WA_ES})?"
    rf" (?P<art>al|a la|a el|a) (?P<a>{_NOME})(?: (?:por|en|v[ií]a|con|al) (?:el )?{_WA_ES})?(?: diciendo| que diga)?$")
_VELOCE_FR = re.compile(
    r"(?i)^(?:(?:salut|bonjour|coucou|h[ée]|hey|ok|okay|d'accord|alors|bon|maintenant|et|puis|ensuite|oui|non[,!.]|jack|s'il te pla[iî]t|s'il vous pla[iî]t|stp|svp)[ ,!.]+)*"
    r"(?:(?:est-ce que )?(?:tu |vous )?(?:peux|pourrais|pouvez|pourriez)(?:[- ](?:tu|vous))? )?(?:(?:ouvre|ouvrez|ouvrir|va sur|allez sur) whatsapp(?:,? et| et puis| puis|,) )?"
    r"(?:[ée]cri(?:s|vez|re)|envoi(?:e|es|er)?|envoyez|envoyer)(?: (?:(?:un|ce|le) )?(?:petit )?(?P<un1>message|msg|whatsapp)(?: whatsapp)?)?(?: (?:sur|par|via) whatsapp)?"
    rf" (?P<art>à la |à l'|au |à |a )(?P<a>{_NOME})(?: (?:sur|par|via|avec|dans) whatsapp)?(?: disant| qui dit)?$")
_DE_UN = r"(?:eine|diese|folgende|die folgende|noch eine) (?:kurze |neue )?(?:whatsapp[- ]?)?(?P<{}>nachricht|whatsapp|msg)"
_DE_WA = r"(?:auf|über|per|via|in|bei) whatsapp"
_VELOCE_DE = re.compile(
    r"(?i)^(?:(?:hallo|hi|hey|ok|okay|gut|also|jetzt|dann|nun|und|ja|nein[,!.]|jack|bitte)[ ,!.]+)*(?:(?:öffne|öffnen|gehe? (?:auf|in|zu)) (?:bitte )?whatsapp(?:,? und| und dann|,) )?(?:"
    r"(?:schreib(?:e|en sie)?|schick(?:e|en sie)?|send(?:e|en sie))(?: bitte| mal| doch| kurz| schnell)*(?:"
    rf"(?: {_DE_WA})? (?:{_DE_UN.format('un1')}|(?P<un5>nachricht|whatsapp))(?: {_DE_WA})? an (?P<a>{_NOME})(?: {_DE_WA})?|"
    rf"(?: {_DE_WA})? (?P<b>{_NOME})(?: {_DE_WA})? {_DE_UN.format('un2')}|"
    rf"(?: {_DE_WA})? (?:an )?(?P<c>{_NOME})(?: {_DE_WA})?)|"
    rf"(?:kannst|könntest|würdest) du(?: bitte| mal| kurz)*(?: {_DE_UN.format('un3')}(?: {_DE_WA})? an (?P<d>{_NOME})(?: {_DE_WA})?| (?P<e>{_NOME})(?: {_DE_WA})?(?: {_DE_UN.format('un4')})?)"
    r" (?:schreiben|schicken|senden))(?: mit (?:dem|folgendem) (?:text|inhalt)| folgendes)?$")
_WA_PT = r"(?:whats ?app|whats|zap|wpp)"
_VELOCE_PT = re.compile(
    r"(?i)^(?:(?:ol[áa]|oi|ei|ok|okay|bom|ent[ãa]o|agora|depois|e|sim|n[ãa]o[,!.]|jack|por favor|pfv)[ ,!.]+)*(?:(?:voc[êe] |tu )?(?:me )?(?:podes?|poderias?|podias|consegues?) )?"
    rf"(?:(?:abre|abra|abrir|vai ao|vai no|entra no|entre no) (?:o )?{_WA_PT}(?:,? e| e depois|,) )?(?:escrev[ea]|escrever|mand[ae]|mandar|envi[ae]|enviar)(?:-lhe)?"
    rf"(?: (?:(?:um|uma|esta|essa|este|a seguinte|outra) )?(?P<un1>mensagem|msg|{_WA_PT})(?: (?:de|do|no|pelo) {_WA_PT})?)?(?: (?:no|pelo|por|via) (?:o )?{_WA_PT})?"
    rf" (?P<art>para o |para a |para |pra o |pra a |pra |pro |à |ao |a |no (?=grupo ))(?P<a>{_NOME})(?: (?:no|pelo|por|via) (?:o )?{_WA_PT})?(?: dizendo| a dizer)?$")
_TESTE = {"en": _VELOCE_EN, "es": _VELOCE_ES, "fr": _VELOCE_FR, "de": _VELOCE_DE, "pt": _VELOCE_PT}

# «Al gruppo Calcetto», «the Family group»: dopo e' il nome della chat, comunque sia scritto.
_ARTICOLI = {"en": "the ", "es": "(?:el|la) ", "fr": "(?:le |la |l')", "de": "(?:der|dem|die|das) ", "pt": "[oa] "}
_ARTICOLO = {k: re.compile(rf"(?i)^{v}") for k, v in _ARTICOLI.items()}
_GRUPPO = {
    "en": re.compile(r"(?i)^(?:the )?(?:group(?: chat)?(?: (?:called|named))? (?P<dopo>\S.*)|(?P<prima>\S.*?) group(?: chat)?)$"),
    "es": re.compile(r"(?i)^(?:el )?grupo(?: (?:de la|de los|de las|del|de|llamado))? (?P<dopo>\S.*)$"),
    "fr": re.compile(r"(?i)^(?:le )?groupe(?: (?:de la|du|des|de|appelé))? (?P<dopo>\S.*)$"),
    "de": re.compile(r"(?i)^(?:(?:die|der|den|dem) )?(?:gruppe|gruppenchat)(?: (?:namens|der|vom))? (?P<dopo>\S.*)$"),
    "pt": re.compile(r"(?i)^(?:o )?grupo(?: (?:da|do|dos|das|de|chamado))? (?P<dopo>\S.*)$")}
# Chi non e' una persona sola con un nome, e quando: «text my boss», «schreib ihr», «text Mum tomorrow at 10:30». Ci pensa l'AI, che sa di chi si parla e puo' fare un promemoria.
_MAI = {
    "en": """my your his her our their its mine me him them us you it everyone everybody anyone anybody someone somebody all who whom whoever which this that these those what nobody each every tomorrow tonight today now later soon yesterday morning
        afternoon evening night noon monday tuesday wednesday thursday friday saturday sunday asap again back o'clock something anything nothing saying when before after until unless if please pls not never
        quickly immediately urgently first too also instead""",
    "es": """mi mis tu tus su sus te le les nos él ella ellos ellas mí ti usted ustedes todos todas todo alguien nadie quien quién quienes que qué cual cuál este esta ese esa esto eso mañana hoy ahora ayer noche tarde lunes martes miércoles jueves viernes
        sábado domingo cuando si antes después luego algo nada mano máquina no nunca ya también rápido enseguida""",
    "fr": """mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs moi toi lui elle eux elles nous vous se tous toutes tout toute quelqu'un personne qui que quoi quel quelle ce cet cette ces quand avant après demain aujourd'hui maintenant soir
        matin midi hier lundi mardi mercredi jeudi vendredi samedi dimanche sujet propos main pas jamais aussi vite plutôt rapidement""",
    "de": """mir dir ihm ihnen uns euch sich mich dich ich du er sie es wir alle allen jeder jedem jemand jemandem niemand niemandem wem wen wer was wenn falls vor nach bis morgen heute jetzt später abend abends früh mittag nacht gestern montag dienstag
        mittwoch donnerstag freitag samstag sonntag etwas nichts folgendes hinzu hand nicht nie auch bitte sofort schnell gleich kurz lieber mal doch""",
    "pt": """meu minha meus minhas teu tua teus tuas seu sua seus suas lhe lhes mim ele ela eles elas você voce vocês todos todas todo toda alguém alguem ninguém ninguem quem que qual isto isso esse essa amanhã amanha hoje agora ontem noite tarde manhã
        segunda terça quarta quinta sexta sábado domingo quando antes depois mão máquina não nunca já também logo rápido"""}
_MAI = {k: frozenset(v.split()) for k, v in _MAI.items()}
_MAI_TEDESCHI = re.compile(r"(?i)^(?:(?:mein|dein|sein|unser|ein|kein|dies)(?:e|em|en|er|es)?|ihr(?:e|em|en|er|es)?|eure?[mnrs]?)$")
# Queste invece possono stare nel nome di un gruppo, non in quello di una persona: «Mum and Dad» sono due, «Mum about dinner» non e' un nome.
_FUORI = {
    "en": "and or but not no yes a an the about at for from in into on re regarding to with because as by of via", "es": "y e o u un una unos unas los las sobre para por en con sin desde hasta a al",
    "fr": "et ou mais un une sur dans pour avec par chez sans des en à au aux", "de": "und oder aber den auf über per für mit ohne wegen bei zu zum zur dass ob um an im in", "pt": "e ou mas um uma os as sobre por para em no na com sem desde até ao à às"}
_FUORI = {k: frozenset(v.split()) for k, v in _FUORI.items()}
# In un nome queste stanno minuscole: «Marie de la Tour», «Oma von nebenan».
_PARTICELLE = frozenset("de del la las los da do dos das di du des le el van von vom der den al".split())
# Senza la parola WhatsApp queste non sono persone: «text file», «Message Queue», «write to Word».
_COSE = frozenset("""analysis align alignment area art background block blocks body book box bubble button chunk chunks class classification code color colour completion content contents context corpus count data date decoration description design detail
details document documents edit editing editor effect effects embedding embeddings encoding entry error event example examples extraction field fields file files font footer format formatting generation generator header headers height highlight history id
image images indent index info input inputs key label labels layer layers layout length limit line lines link links list log logs message messages mining mode model node number only option options orientation output overflow pack page pages paragraph
paragraphs parser passage passing plain position preview priority processing prompt prompts protocol queue question reader received recipient recognition response sample schema search section selection sender sent service shadow size source spacing speech
status string structure style styles subject summarization summary support sync system tag tags task template templates test thread time title tone tool topic transcript transform translation translator type url value version view viewer weight widget width
window wrap wrapping one two three four five six first second third part text texts app beta business channel channels chat chats community desktop plus web windows mac api call calls backup backups sticker stickers group word excel powerpoint outlook
notepad notes note paint docs doc drive sheets onenote chrome edge firefox google safari terminal console cmd powershell clipboard printer kindle trash disk folder database table server stdout screen computer pc phone tablet tv monitor browser website
site blog cell column row spreadsheet calendar jack everything team teams""".split())
# In famiglia si scrive anche minuscolo: «text mum: …». Coi nomi piu' comuni valgono anche per il tedesco, dove la maiuscola ce l'ha ogni cosa («schreib Code: …»).
_IN_FAMIGLIA = frozenset("""mum mom mummy mommy mam mama dad daddy papa pop grandma grandpa granny gran nana nan grandad granddad auntie aunt uncle sis bro hubby mami papi abuela abuelo abu yaya yayo tia tio maman mamie papy meme pepe mamy tata tonton
mutti vati oma opa omi opi schatz tante onkel mae mamae pai papai vo vovo avo titia mana mano""".split())
NOMI = conoscenti.NOMI | frozenset("""aaron abby adam adrian aisha alan albert alex alexander alexandra alexis alfie alice alicia alina alison alvaro amanda amber amelia amelie amy ana anais andre andreas andres andrew andy angel angela angelika ann anna
annabel anne annie annika anthony antoine anton antonia antonio archie ariana arnaud arthur ashley astrid aurelie austin ava axel barbara bastian bea beatriz ben benjamin bernard bernd beth bill birgit bob brandon brenda brian brigitte bruno caio camila
camille carla carlos carmen carol caroline catarina catherine cecile celine charles charlie charlotte chloe chris christa christian christina christine christophe christopher cindy claire clara claude claudia clement colin connor cristina dan daniel
daniela danielle dave david debbie deborah denis dennis diana diane diego dieter dirk dominik dominique donna doris duarte dylan ed eddie edith eduardo edward elena elias elisabeth elise elizabeth ella ellen ellie elodie elsa emilia emilie emily emma
eric erik erika esteban estelle ester ethan etienne eva evan evelyn fabian fabien fatima felipe felix fernanda fernando filipa finn fiona florence florian francisca francisco francois frank franziska fred frederic freya gabriel gabriela gareth gary
george georgia gerard gerhard gloria gonzalo grace graham greg guillaume gustavo guy hanna hannah hans harriet harry heather heidi heike heinz helen helena helene helga henry hugo ian ignacio ines inge ingrid irene isabel isabelle isla ivan jack jackie
jacob jacqueline jade jaime jake james jan jana jane janet jasmin jason javier jean jeff jennifer jenny jens jeremy jess jessica jessie jim jo joana joanna joao joaquin joe joel john jonas jonathan jordan jorge jose josef joseph josh joshua juan juana
judith julia julian julie juliette julio jurgen justin kai karen karin karl karsten kate katharina katherine kathrin kathy katie katja kay kelly ken kerstin kevin kim klaus kyle lars laura lauren laurence laurent lea leah lena leo leon leonie leonor
leticia lewis liam lily linda lisa logan lola louis louise luca lucas lucia lucie lucy luis luisa luiz lukas luke lynn madison mael magali manon manuel marc marcel marcos margaret margarida margaux maria mariana marianne marie marina marine mario marion
mark markus marlene marta martha martin martina mary mateo mateus mathieu mathilde matt matthew matthias matthieu max maximilian maya megan melanie melissa mercedes mia michael michel michelle miguel mike mila milan mohamed mohammed molly monica monika
monique morgan muriel nadine nancy natalia natalie nathalie nathan neil nele nick nicolas nicole nigel nina noah noe noelia nora nuno oliver olivia olivier oscar owen pablo pamela pascal patricia patrick paul paula pauline pedro penny peter petra phil
philip philipp philippe phoebe pierre pilar pilar poppy priya rachel rafael rainer ralf ramon raquel raul rebecca renate rene ricardo richard rita rob robert robin rodrigo roger romain rosa rosie ross ruby ruth ryan sabine sally sam samuel sandra santiago
sara sarah sascha scott sean sebastian sergio seth shaun sheila simon simone sofia sonia sophia sophie stacey stefan stefanie stella stephan stephane stephanie stephen steve steven stuart sue susan susana susanne suzanne sven sylvia sylvie tania tatiana
teresa tessa theo theresa thiago thierry thomas tiago tim timo tina tobias toby tom tomas toni tony tracy ulrike ursula uwe valerie vanessa vera veronica veronique victor victoria vincent vitoria viviane wendy werner will william wolfgang xavier yasmin
yolanda yves yvonne zoe""".split())

# Il testo da comporre, non da mandare com'e': «text Anna: that I'm late», «escribe a Marta: dile que…».
_NON_ALLA_LETTERA = re.compile(
    r"(?i)^(?:(?:that|if|whether)\s|to\s+\w|(?:tell|ask|remind|thank|wish|invite|congratulate)\s+(?:him|her|them)\b|let\s+(?:him|her|them)\b|say\b|(?:some|any)thing\b|an?\s+(?:\w+\s+){0,2}(?:message|text|note|joke|poem|greeting|reply|answer|apology|excuse|invitation|"
    r"invite|reminder|sentence|quote|compliment|wish|gif|sticker|photo|picture)\b|happy\s+birthday\s+wishes|"
    r"que\s|si\s|de\s+\w+[rs]e?\b|d'(?!accord|ailleurs|habitude)\w|(?:dile|d[ií]gale|preg[uú]ntale|p[ií]dele|av[ií]sale|cu[eé]ntale|recu[eé]rdale|agrad[eé]cele|fel[ií]c[ií]tal[aoe]|inv[ií]tal[aoe])\b|algo\b|un[ae]?\s+(?:\w+\s+){0,2}(?:mensaje|frase|poema|chiste|felicitaci[oó]n|"
    r"disculpa|excusa|respuesta|invitaci[oó]n|recordatorio|foto|message|phrase|po[eè]me|blague|excuse|r[ée]ponse|invitation|rappel|photo)\b|"
    r"(?:qu'|s'il?\b|si\s)|(?:dis|demande|rappelle|souhaite|explique|propose)[- ]lui\b|(?:remercie|pr[ée]viens|invite|f[ée]licite)[- ]l[ae]\b|quelque\s+chose\b|"
    r"(?:dass|ob|wenn|falls)\s|(?:sag|frag|erinner|gratulier|w[uü]nsch|dank|lad)e?\s+(?:ihm|ihr|ihn|sie|ihnen)\b|(?:et)?was\s+(?:nettes|liebes|lustiges)\b|etwas\b|eine?n?\s+(?:\w+\s+){0,2}(?:nachricht|satz|gedicht|witz|entschuldigung|spruch|gru(?:ß|ss)|antwort|"
    r"einladung|erinnerung|foto|bild|geburtstagsgru(?:ß|ss))\b|"
    r"se\s|(?:diz|diga|pergunta|pergunte|pede|pe[çc]a|lembra|lembre|agradece|agrade[çc]a|avisa|avise)(?:[- ]lhe|[- ][oa]|\s+(?:a\s+)?el[ea]|\s+que)\b|uma?\s+(?:\w+\s+){0,2}(?:mensagem|frase|poema|piada|desculpa|resposta|convite|lembrete|foto)\b)")
# Dopo il messaggio c'e' un'altra cosa da fare, o un altro messaggio: «hi, and text Bob: ok», «ciao e dimmi se risponde».
_ALTRO_ORDINE = re.compile(
    r"(?i)(?:^|[.;,!?\n]\s{0,3}|\b(?:and|then|y|luego|despu[eé]s|et|puis|und|dann|e|depois)\s)(?:then |luego |puis |dann |depois )?(?:text|message|send|write|escr[ií]b[eí](?:le)?|m[aá]nda(?:le)?|env[ií]a(?:le)?|[ée]cris|envoie|schreibe?|schicke?|sende|escrev[ea]|mande|"
    r"envie)\b[^:\n]{1,50}:|"
    r"\b(?:if|when|whether|once) (?:he|she|they)\b[^.!?\n]{0,12}\b(?:repl|answer|respond|writes?\b)|\b(?:si|cuando) (?:me |te )?(?:responde|contesta)\b|\b(?:s'ils?|si elles?|quand (?:il|elle)s?) (?:me |te )?r[ée]pond|\b(?:ob|wenn|sobald) (?:er|sie)\b[^.!?\n]{0,12}\bantwortet\b|"
    r"\b(?:se|quando) (?:el[ea] )?(?:me |te )?responder?\b")
_ALTRO_CANALE = re.compile(r"(?i)\b(?:e-?mail|mails?|telegram|sms|messenger|instagram|teams|outlook|gmail|slack|discord|linkedin|facebook|skype|signal|imessage|viber|wechat|snapchat|tiktok|twitter|correo|courriel|texto|post|brief|letter|carta|lettre)\b")
_APERTE, _CHIUSE = "«“„\"»", "»”“\"«"
_VIRGOLETTE = re.compile(r"[«»“”„\"]")


# «Mandale a Marta: le foto di ieri» e' italiano: in spagnolo si capisce solo se l'app e' in spagnolo, o se la frase ha altro di suo.
_ANCHE_ITALIANO = re.compile(r"(?i)^(?:(?:ok|okay|no|e|jack)[ ,!.]+)*manda(?:le)? (?:un whatsapp )?al? (?!la )")


def _piatta(parola: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", parola.lower()) if unicodedata.category(c) != "Mn")


def _conosciuta(nome: str) -> bool:
    """Un nome di persona dei piu' comuni, o uno di casa: vale anche minuscolo."""
    prima = _piatta(re.split(r"[\s'-]", nome, maxsplit=1)[0])
    return prima in NOMI or prima in _IN_FAMIGLIA


def _a_chi(detto: str, lingua: str, articolo: bool, con_wa: bool, sicura: bool) -> tuple[str, bool] | None:
    """(il nome della chat, e' un gruppo), o None se quello non e' il nome di qualcuno. sicura: si parla di un messaggio, e basta la maiuscola; se no ci vuole un nome conosciuto."""
    a = detto.strip(" .")
    g = _GRUPPO[lingua].match(a)
    if g:
        a = _ARTICOLO[lingua].sub("", g["dopo"]) if g["dopo"] else g["prima"]
    elif art := _ARTICOLO[lingua].match(a):
        a, articolo = a[art.end():], True
    parole = [p.strip(".") for p in a.lower().split()]
    if not parole or len(parole) > (5 if g else 4) or len(a) < 2 or any(c.isdigit() for c in a) and not g:
        return None
    if any(p in _MAI[lingua] or lingua == "de" and _MAI_TEDESCHI.match(p) for p in parole) or any(p in _FUORI[lingua] for p in (parole[:1] if g else parole)):
        return None
    if g:
        return a, True
    if not con_wa and any(p.islower() and p not in _PARTICELLE and not _conosciuta(p) for p in a.split()[1:]):   # «send Mum a photo», «schreib Anna nochmal»
        return None
    if con_wa and articolo or _conosciuta(a):
        return a, False
    if not con_wa and (not sicura or any(p in _COSE for p in parole)) or re.fullmatch(r"(?i)[ivx]+", a):
        return None
    return (a, False) if a[0].isalpha() and not a[0].islower() else None


def _fra_virgolette(testo: str) -> str | None:
    """Il testo senza le virgolette che lo chiudono tutto; None se sono a meta' («… and tell me if she replies»)."""
    testo = testo.strip()
    if len(testo) > 2 and testo[0] in _APERTE and testo[-1] in _CHIUSE and (testo[0], testo[-1]) in (("«", "»"), ("“", "”"), ("„", "“"), ("„", "”"), ("„", "\""), ("\"", "\""), ("»", "«"), ("“", "\""), ("\"", "”")):
        testo = testo[1:-1].strip()
        return testo if testo and not _VIRGOLETTE.search(testo) else None
    return None if testo[:1] in "'‘‚\"" or re.search(r"[«»“”„]|\"$", testo) else testo


def comando(messaggio, lingua_app: str = "") -> dict | None:
    """Come azioni_pc.veloce, per un messaggio da mandare detto in un'altra lingua: {"fa": "messaggio", "a", "testo", "gruppo", "pc", "lingua"}, o None."""
    if not isinstance(messaggio, str) or not 6 < len(messaggio) < MASSIMO:
        return None
    t = messaggio.strip()
    m = re.match(r"([^:«»“”„\"\n]{4,160})(:|(?=[«“„\"»]))", t)   # il testo comincia ai primi due punti, o alla prima virgoletta
    if not m or not m[2] and not m[1][-1:].isspace():
        return None
    testa, testo = " ".join(m[1].replace("’", "'").split()).lstrip("¿¡ "), t[m.end():]
    if len(testa) > _TESTA or not testo.strip() or testo.startswith("//") or testa[-1:].isdigit() and testo[:1].isdigit():   # un indirizzo, un'ora
        return None
    if _ALTRO_CANALE.search(testa):
        return None
    trovate = [(lingua, x) for lingua in sorted(LINGUE, key=lambda c: c != lingua_app) if (x := _TESTE[lingua].match(testa))]
    if not trovate or lingua_app not in ("es", "pt") and _ANCHE_ITALIANO.match(testa):
        return None
    lingua, x = trovate[0]
    d = x.groupdict()
    quale = next(k for k in "abcde" if d.get(k))
    messaggio_detto = any(d.get(k) for k in ("un1", "un2", "un3", "un4", "un5"))
    con_wa = len(_CON_WA.findall(testa)) > (1 if str(d.get("verbo") or "").lower() == "whatsapp" else 0)
    if quale == "d" and lingua == "en":   # «send this photo on WhatsApp», «write good morning on WhatsApp»
        con_wa = sicura = False
    else:   # in inglese «write to Redis», in tedesco «schreib Code»: senza la parola messaggio o WhatsApp ci vuole un nome conosciuto. E «Text Placeholder: …» puo' essere un titolo
        sicura = messaggio_detto or lingua in ("es", "fr", "pt") or lingua == "en" and quale == "a" and d["verbo"][0].islower()
    articolo = str(d.get("art") or "").strip().lower() not in ("", "a", "à", "para", "pra")
    trovata = _a_chi(d[quale], lingua, articolo, con_wa, sicura)
    testo = _fra_virgolette(testo) if trovata else None
    if not testo or not con_wa and re.match(r"[{\[]|<[A-Za-z/!]", testo) or _NON_ALLA_LETTERA.match(testo) or _ALTRO_ORDINE.search(testo):
        return None
    if not con_wa and not trovata[1] and d.get("verbo") and "\n" in testo and not _conosciuta(trovata[0]):   # «text Title: …» con sotto altre righe: qualcosa di incollato
        return None
    return {"fa": "messaggio", "a": trovata[0], "testo": testo, "gruppo": trovata[1], "pc": "", "lingua": _quale_lingua([k for k, _x in trovate], testo)}


# «Text my mum that I'm late», «escribe a mi madre por WhatsApp que llego tarde»: il testo lo compone l'AI, ma che c'e' un messaggio da mandare si capisce (azioni_pc.chiede). Ci vuole
# un messaggio per qualcuno, o WhatsApp: «send me a message», «write a message for the login page» no.
_FINO_A = r"\b[^.!?\n:]{0,60}?\b"
_A_LUI = r"[^.!?\n:,]{2,40}"   # «escribe a mi madre que…», «sag Anna, dass…»: detto a una persona, e poi che cosa dirle
_DA_MANDARE = re.compile(
    r"(?i)(?:^|[.!?;,\n]\s{0,3}|\b(?:and|then|y|luego|et|puis|und|dann|e|depois|please|por favor|bitte|jack)\s{1,3})[¿¡]?(?:"
    r"(?:(?:can|could|would|will) you (?:please )?)?(?:text (?:my\b|mum\b|mom\b|dad\b|(?-i:[A-Z][a-z]))|(?:send|shoot|drop) (?!me\b|us\b)(?:[^.!?\n:]{2,40}? )?(?:a|an|another|this|the) (?:\w+ )?(?:text )?(?:message|text|whatsapp|msg)\b(?! (?:box|file|field))|"
    rf"(?:send|write|message|reply|respond|text|tell) (?!me\b|us\b){_FINO_A}(?:on|via) whatsapp\b|"
    r"tell (?:my\b|mum\b|mom\b|dad\b|(?-i:[A-Z][a-z]))[^.!?\n:,]{0,40}? (?:that|i|i'm|i'll)\b)|"
    rf"(?:escr[ií]be(?:le)?|m[aá]ndale|dile|av[ií]sa(?:le)?) al? {_A_LUI} (?:de )?que\b|(?:[ée]cris|dis) (?:à|au) {_A_LUI} qu(?:e\b|')|(?:schreibe?|sage?) (?!mir\b|uns\b){_A_LUI},? dass\b|(?:escrev[ea]|diz|diga|avis[ae]) (?:à|ao|a|para) {_A_LUI} que\b|"
    rf"(?:(?:me )?(?:puedes|podr[ií]as) )?(?:escr[ií]b(?:e|ir)(?:le)?|m[aá]nda(?:r|le|rle)?|env[ií]a(?:r|le|rle)?|resp[oó]nde(?:r|le|rle)?|contesta(?:r|le|rle)?|dile){_FINO_A}(?:(?:por|en) (?:el )?whatsapp|(?:un|este|el|otro) (?:mensaje|whatsapp) (?:al?|para))\b|"
    rf"(?:(?:est-ce que )?(?:tu )?(?:peux|pourrais)(?:[- ]tu)? )?(?:[ée]cri(?:s|re)|envoie|envoyer|r[ée]pond(?:s|re)|dis)(?![- ](?:moi|nous)\b){_FINO_A}(?:(?:sur|par|via) whatsapp\b|(?:un|ce|le) (?:petit )?(?:message|whatsapp) (?:à|au|aux)\s)|"
    rf"(?:(?:schreib|schick|send|antwort)(?:e|en sie)?|sag)(?! (?:mir|uns)\b){_FINO_A}(?:(?:auf|über|per|via|in) whatsapp|(?:eine|diese|folgende) (?:\w+ )?(?:nachricht|whatsapp))\b|"
    rf"(?:kannst|könntest) du (?!mir\b|uns\b){_FINO_A}(?:(?:auf|über|per|via|in) whatsapp|eine (?:\w+ )?nachricht)\b[^.!?\n:]{{0,60}}?\b(?:schreiben|schicken|senden|antworten)\b|"
    rf"(?:(?:me )?podes? )?(?:escrev(?:e|a|er)|mand(?:a|e|ar)|envi(?:a|e|ar)|respond(?:e|a|er)|diz|diga)(?:-lhe)?{_FINO_A}(?:(?:no|pelo|por) whats(?:app)?\b|(?:uma|esta|a|outra) mensagem (?:à|às|ao|aos|a|para|pra)\s))")


def vuole_mandare(testo) -> bool:
    """Chiede di mandare un messaggio a qualcuno, comunque lo dica."""
    return isinstance(testo, str) and _DA_MANDARE.search(testo) is not None


def _quale_lingua(lingue: list[str], testo: str) -> str:
    """«Manda a Marta: …» e' uguale in spagnolo e in portoghese: decide la lingua dell'app (la prima dell'elenco), se il testo non dice altro."""
    if len(lingue) == 1:
        return lingue[0]
    from . import voce
    certa = voce.lingua_certa(testo)
    return certa if certa in lingue else lingue[0]


# ------------------------------------------------------------------ quello che dice il codice

FRASI = {
    "it": {
        "mandato": "Mandato a {a} su WhatsApp.",
        "non_visto": "L'ho mandato a {a}, ma non l'ho visto comparire nella chat: dai un'occhiata tu.",
        "rifiutato": "Va bene, non l'ho mandato.",
        "quale": "Ci sono più chat con «{a}»: {quali}. A quale lo mando?",
        "non_trovata": "Non trovo «{a}» su WhatsApp, quindi non ho mandato niente. Come si chiama lì?",
        "accesso": "Non l'ho mandato: WhatsApp sul PC chiede l'accesso. Inquadra il codice QR col telefono (WhatsApp › Dispositivi collegati), poi riscrivimi.",
        "niente": "Va bene, non tocco niente.",
        "e": "e", "apro": "Apro WhatsApp per scrivere a {a}", "torno": "Torno alle chat", "cerco": "Cerco {a}", "chat": "Apro la chat con {a}", "scrivo": "Scrivo a {a}"},
    "en": {
        "mandato": "Sent to {a} on WhatsApp.",
        "non_visto": "I sent it to {a}, but I didn't see it show up in the chat: have a quick look yourself.",
        "rifiutato": "Okay, I haven't sent it.",
        "quale": "There's more than one chat with “{a}”: {quali}. Which one should I send it to?",
        "non_trovata": "I can't find “{a}” on WhatsApp, so I haven't sent anything. What's the name there?",
        "accesso": "I haven't sent it: WhatsApp on the PC is asking you to log in. Scan the QR code with your phone (WhatsApp › Linked devices), then write to me again.",
        "niente": "Okay, I won't touch anything.",
        "e": "and", "apro": "Opening WhatsApp to write to {a}", "torno": "Going back to the chats", "cerco": "Looking for {a}", "chat": "Opening the chat with {a}", "scrivo": "Writing to {a}"},
    "es": {
        "mandato": "Enviado a {a} por WhatsApp.",
        "non_visto": "Se lo he enviado a {a}, pero no lo he visto aparecer en el chat: échale un vistazo.",
        "rifiutato": "De acuerdo, no lo he enviado.",
        "quale": "Hay más de un chat con «{a}»: {quali}. ¿A cuál lo envío?",
        "non_trovata": "No encuentro «{a}» en WhatsApp, así que no he enviado nada. ¿Cómo se llama ahí?",
        "accesso": "No lo he enviado: WhatsApp en el PC pide iniciar sesión. Escanea el código QR con el teléfono (WhatsApp › Dispositivos vinculados) y vuelve a escribirme.",
        "niente": "De acuerdo, no toco nada.",
        "e": "y", "apro": "Abro WhatsApp para escribir a {a}", "torno": "Vuelvo a los chats", "cerco": "Busco {a}", "chat": "Abro el chat con {a}", "scrivo": "Escribo a {a}"},
    "fr": {
        "mandato": "Envoyé à {a} sur WhatsApp.",
        "non_visto": "Je l'ai envoyé à {a}, mais je ne l'ai pas vu apparaître dans la discussion : jette un œil.",
        "rifiutato": "D'accord, je ne l'ai pas envoyé.",
        "quale": "Il y a plusieurs discussions avec « {a} » : {quali}. À laquelle je l'envoie ?",
        "non_trovata": "Je ne trouve pas « {a} » sur WhatsApp, donc je n'ai rien envoyé. Quel est son nom là-bas ?",
        "accesso": "Je ne l'ai pas envoyé : WhatsApp sur le PC demande une connexion. Scanne le code QR avec ton téléphone (WhatsApp › Appareils connectés), puis réécris-moi.",
        "niente": "D'accord, je ne touche à rien.",
        "e": "et", "apro": "J'ouvre WhatsApp pour écrire à {a}", "torno": "Je reviens aux discussions", "cerco": "Je cherche {a}", "chat": "J'ouvre la discussion avec {a}", "scrivo": "J'écris à {a}"},
    "de": {
        "mandato": "Auf WhatsApp an {a} gesendet.",
        "non_visto": "Ich habe es an {a} gesendet, aber im Chat nicht auftauchen sehen: Schau bitte kurz selbst nach.",
        "rifiutato": "Okay, ich habe es nicht gesendet.",
        "quale": "Es gibt mehrere Chats mit „{a}“: {quali}. An welchen soll ich es senden?",
        "non_trovata": "Ich finde „{a}“ auf WhatsApp nicht, also habe ich nichts gesendet. Wie heißt der Chat dort?",
        "accesso": "Ich habe es nicht gesendet: WhatsApp auf dem PC verlangt eine Anmeldung. Scanne den QR-Code mit dem Handy (WhatsApp › Verknüpfte Geräte) und schreib mir dann noch einmal.",
        "niente": "Okay, ich fasse nichts an.",
        "e": "und", "apro": "Ich öffne WhatsApp, um {a} zu schreiben", "torno": "Zurück zu den Chats", "cerco": "Ich suche {a}", "chat": "Ich öffne den Chat mit {a}", "scrivo": "Ich schreibe {a}"},
    "pt": {
        "mandato": "Enviado para {a} no WhatsApp.",
        "non_visto": "Enviei para {a}, mas não vi a mensagem aparecer na conversa: dá uma olhada.",
        "rifiutato": "Tudo bem, não enviei.",
        "quale": "Há mais de uma conversa com “{a}”: {quali}. Para qual eu envio?",
        "non_trovata": "Não encontro “{a}” no WhatsApp, por isso não enviei nada. Que nome tem lá?",
        "accesso": "Não enviei: o WhatsApp no PC está pedindo para entrar. Lê o código QR com o telefone (WhatsApp › Dispositivos conectados) e depois escreve de novo.",
        "niente": "Tudo bem, não mexo em nada.",
        "e": "e", "apro": "Abro o WhatsApp para escrever a {a}", "torno": "Volto às conversas", "cerco": "Procuro {a}", "chat": "Abro a conversa com {a}", "scrivo": "Escrevo a {a}"},
}


def dice(lingua, cosa: str, a: str = "", quali=()) -> str:
    """Una delle FRASI, in italiano se quella lingua qui non c'e'."""
    frasi = FRASI.get(lingua) or FRASI["it"]
    quali = list(quali)
    elenco = "".join(quali) if len(quali) < 2 else f"{', '.join(quali[:-1])} {frasi['e']} {quali[-1]}"
    return frasi[cosa].format(a=a, quali=elenco)


def dell_utente(stato: dict) -> str:
    """In che lingua legge quello che Jack sta facendo: quella delle risposte, o quella dell'app."""
    prefs = stato.get("prefs") or {}
    return next((x for x in (stato.get("lingua_detta"), prefs.get("lingua"), prefs.get("lingua_app")) if x), "it")
