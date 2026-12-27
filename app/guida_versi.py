"""Accendere o spegnere, bloccare o sbloccare, mostrare o nascondere: da che parte vuole andare lui, e da che parte va quel pulsante (o quella casella). Lo usa la guida (guida.py).

27/12/2026: a chi voleva attivare la verifica in due passaggi, gia' attiva, la guida indicava «Disattiva la verifica in due passaggi»; a chi voleva spegnere le notifiche diceva di mettere la spunta."""
import re

from . import pc_pagina


def piano(testo) -> str:
    return pc_pagina.piano(testo).replace("’", "'").replace("‘", "'")


def _forme(are: str = "", ere: str = "", altre: str = "") -> str:
    """Come si scrive un gesto su un pulsante, o in quello che si vuole fare: attiva, attivare, attivarlo, attivazione. «Attivo», «attivati» e «blocco» no: dicono com'e' adesso, o dove si va."""
    pezzi = []
    if are:
        pezzi.append(rf"(?:{are.replace(' ', '|')})(?:ar(?:e|l[oaie]|mi|ci|si|ne|gli)|a(?:l[oaie]|mi|ci|mel[oaie])?|iamo|azione)")
    if ere:
        pezzi.append(rf"(?:{ere.replace(' ', '|')})(?:[ei]r(?:e|l[oaie]|mi|ci|si|ne)|i(?:l[oaie]|mi|ci|ti)?|iamo)")
    return rf"\b(?:{'|'.join([*pezzi, *([altre] if altre else [])])})\b"


_CONTI = r"(?= (?:(?:il|la|un|una|the|your|my|mio|tuo) ?)*(?:conto|account|posizione|partita|carta)\b)"
# Prima chi accende, mostra, aggiunge; poi chi disfa. True = se davanti c'e' solo l'altro, vuol dire che adesso e' gia' come vuole lui.
_COPPIE = tuple((re.compile(si), re.compile(no), gia) for si, no, gia in (
    (_forme("attiv riattiv abilit riabilit autorizz", "accend riaccend consent ricev permett", r"far(?:e|mi) (?:arrivare|mandare)|turn on|switch on|enable|activate|reactivate|allow|receive|activar|activa|habilitar|habilita|encender|enciende|recibir|activer|activez|allumer|recevoir|aktivieren|einschalten|erhalten|ativar|ative|ligar|receber"),
     _forme("disattiv disabilit", "spegn sospend", r"turn off|switch off|suspend|disable|deactivate|desactivar|desactiva|deshabilitar|apagar|apaga|desactiver|desactivez|eteindre|deaktivieren|ausschalten|desativar|desative|desligar"), True),
    (_forme("sblocc", "", r"unblock|unlock|desbloquear|desbloquea|debloquer|entsperren|desbloqueie"),
     _forme("blocc", "", r"block|lock|bloquear|bloquea|bloquer|sperren|blockieren|bloqueie"), True),
    (_forme("mostr visualizz", "scopr", r"far(?:e|mi)? (?:vedere|trovare|sapere)|rend(?:i|ere) visibil\w+|show|unhide|display|mostrar|muestra|afficher|affichez|anzeigen|einblenden"),
     _forme("occult", "nascond", r"rend(?:i|ere) invisibil\w+|hide|ocultar|oculta|esconder|masquer|masquez|ausblenden|verbergen"), True),
    (r"\b(?:(?:ri)?attiv\w+ (?:l'?)?audio|togli(?:ere)? (?:il )?silenzi\w+|unmute|desilenciar|reactivar sonido)\b",
     _forme("silenzi", "", r"disattiv\w+ (?:l'?)?audio|mute|silenciar|silencia|stummschalten|mettere in silenzioso"), True),
    (_forme("abbon", "iscriv segu", r"subscribe|follow|join|suscribirse|suscribete|s'abonner|abonnieren|assinar|seguir"),
     _forme("", "disiscriv", r"(?:annull|cancell|togl)\w+ (?:l'?|la )?iscrizione|smett\w+ di seguire|non seguire(?: piu)?|unsubscribe|unfollow|darse de baja|se desabonner|abbestellen|cancelar suscripcion|deixar de seguir"), True),
    (r"\brend(?:i|er[el])\w*\b.{0,24}\bpubblic\w\b|\bmake\b.{0,16}\bpublic\b", r"\b(?:rend(?:i|er[el])|mett(?:i|er[el]))\w*\b.{0,24}\bprivat\w\b|\bmake\b.{0,16}\bprivate\b", True),
    (_forme("accett approv", "", r"accept|approve|aceptar|acepta|accepter|akzeptieren|aceitar|aprovar"),
     _forme("rifiut neg declin", "resping", r"reject|decline|deny|refuse|rechazar|rechaza|refuser|ablehnen|recusar"), False),
    (_forme("colleg connett associ abbin", "connett", r"connect|link|pair|conectar|conecta|connecter|verbinden|koppeln|ligar conta"),
     _forme("scolleg dissoci", "disconnett", r"disconnect|unlink|unpair|desconectar|desconecta|deconnecter|trennen"), False),
    (_forme("", "aggiung inser", r"add|agregar|anadir|ajouter|hinzufugen|adicionar"),
     _forme("elimin cancell", "rimuov togli", r"togli\w*|remove|delete|eliminar|quitar|supprimer|entfernen|loschen|remover|excluir"), False),
    (rf"\b(?:apr(?:i|ire)|open){_CONTI}", rf"\b(?:chiud(?:i|ere)|close){_CONTI}", False),
    (r"\b(?:caric(?:a|are|al[oa])(?! (?:altr|piu|tutt|ancora|la pagina))|import(?:a|are)|upload|import)\b", r"\b(?:scaric(?:a|are|al[oaie])|esport(?:a|are)|download|export)\b", False),
    (_forme("compr acquist", "", r"buy|purchase|comprar|acheter|kaufen"), _forme("", "vend", r"sell|vender|vendre|verkaufen"), False),
    (_forme("aument ingrand", "ingrand", r"alza(?:re)?|increase|zoom in"), _forme("rimpicciol abbass", "diminu rimpicciol", r"ridu(?:ci|rre)|decrease|reduce|zoom out"), False),
    (_forme("", "", r"disarchivi(?:a|are)|(?:togli\w*|rimuov\w+) dall'archivio|unarchive"), _forme("archivi", "", r"archive|archivar|archiver"), True),
))
_DI_UNA_CASELLA = 7      # le prime coppie: quelle che si fanno anche con una casella o un interruttore

_NEGATO = re.compile(r"\b(?:non(?! (?:riesc|riusc|so\b|poss|puo|trov|capisc|ved|funzion|mi (?:fa|lascia)|ho (?:ancora |mai )?(?:trovat|capit)))|senza|smett\w+ di|evit\w+ di|impedi\w+ (?:di|che)|stop|don'?t|do not|no longer|never)\b(?:\W+\w+){0,3}\W*$")
# «Togliere le notifiche», «bloccare la pubblicita'»: qui vuol dire spegnerle.
_SI_SPEGNE = re.compile(r"\b(?:togli(?:ere|er\w{2,3})?|lev(?:a|are|ar\w{2})|blocc(?:a|are)|ferm(?:a|are)|interromp\w+|sospend\w+|elimin(?:a|are)|cancell(?:a|are|ar(?:mi|si))|rimuov\w+|annull(?:a|are)|smettere|stop|remove|cancel)\b.{0,26}?"
                        r"\b(?:notific\w+|avvis[oi]|newsletter|pubblicit\w+|promemoria|rinnovo|verifica|sottotitol\w+|suon[oi]|vibrazion\w+|filtr\w+|limit[ei]|audio|localizzazion\w+|posizione|sincronizzazion\w+|backup|anteprim\w+|cronologia|riproduzione automatica|autoplay|rispost\w+ automatic\w+|modalita|tema|"
                        r"(?:e-?)?mail (?:pubblicit|promoz|commerc)\w+|offerte via|comunicazion\w+|spunta|notifications?|ads|reminders?|subtitles|autoplay|auto.?renewal)\b")
_SOLO_SPENTO = re.compile(r"\b(?:cancell|disiscriv)(?:ar|er)(?:mi|si|ci)\b.{0,20}\b(?:newsletter|mailing|lista|email|mail)\b")
# «Blocco schermo», «Non disturbare»: accenderli vuol dire togliere qualcosa. Conta uguale in quello che vuole e nel nome, e cosi' si pareggia.
_AL_NEGATIVO = re.compile(r"\b(?:blocco|silenzios\w+|incognito|limit[ei]|filtr[oi])\b")
_DI_CHI_SI_VEDE = re.compile(r"\b(?:profil\w+|account|canale|playlist|album|lista|storia)\b")
_DI_NASCOSTO = re.compile(r"\b(?:privat\w*|private|pubblic\w*|public|nascon\w+|nascost\w+|occult\w+|visibil\w+|ved(?:e|ere|ano|ono)|mostrar\w*|sconosciut\w+|estrane\w+|hide|visible)\b")
# La casella dice com'e' la cosa quando e' accesa: «Carta bloccata», «Notifiche in pausa», «Muto».
_DICE_SPENTO = re.compile(r"^(?:(?!\b(?:quando|se|anche|per|con|mentre|durante|when|if|while|for|with)\b).){0,80}\b(?:in pausa|spent[oaie]|disattiv(?:at)?[oaie]|disabilitat[oaie]|bloccat[oaie]|sospes[oaie]|nascost[oaie]|invisibil[ei]|silenziat[oaie]|mut[oaie]|"
                          r"paused|muted?|disabled|off|hidden|blocked|suspended|desactivad[oa]s?|bloquead[oa]s?|apagad[oa]s?|silenciad[oa]s?|ocult[oa]s?|desactivee?s?|bloquee?s?|deaktiviert|gesperrt|stumm|desativad[oa]s?)\W?$")
# «Solo Wi-Fi», «Messaggi solo dagli amici»: accenderla toglie qualcosa, ma che cosa non si sa. «Disattivare solo le notifiche» invece e' un modo di dire.
_SOLTANTO = re.compile(r"\b(?:sol[oaie]|soltanto|esclusivamente|only|just)\b(?! (?:il|lo|la|i|gli|le|un|una|l'|the|my|\w+(?:are|ere|ire))\b)")
_NEGA = re.compile(r"(?:(?:si,? |no,? )?non|senza|niente|nessun\w*|stop|no|esclud\w+|evit\w+|ignor\w+|sospend\w+|interromp\w+|smett\w+|limita\w*|do not|don'?t|never|opt.?out|exclude|pause|limit|nunca|ne pas|nicht|nao)\b")
_DAVANTI = r"\W*+(?:(?:vai alla pagina|icona|pulsante|si|no|ok|voglio|vorrei|desidero|clicca per|click to|tap to|i want to|yes|quiero)\b\W*+)*+"


def _disturba(testo) -> str:
    return re.sub(r"\bnon disturbare\b|\bdo not disturb\b", "silenzioso", piano(testo))


def _vuole(o: str, si: re.Pattern, no: re.Pattern) -> int:
    """1 = vuole la prima cosa della coppia, -1 = la seconda, 0 = non se ne parla. «Non ricevere piu'» e' spegnere."""
    trovati = sorted([(m.start(), -m.end(), 1) for m in si.finditer(o)] + [(m.start(), -m.end(), -1) for m in no.finditer(o)])
    if not trovati:
        return 0
    dove, _fine, segno = trovati[0]
    return -segno if _NEGATO.search(o[:dove]) else segno


def _fa(nome: str, si: re.Pattern, no: re.Pattern) -> int:
    """Che cosa fa un pulsante: conta il gesto con cui comincia. «Attiva/disattiva», «Turn on or off», «Aggiungi o gestisci», «Mostra altro» = 0."""
    dopo = re.match(_DAVANTI, nome).end()
    a, b = si.match(nome, dopo), no.match(nome, dopo)
    if not a and not b or a and no.search(nome, a.end()) or b and si.search(nome, b.end()) or _ACCESO_O_SPENTO.search(nome) or _APRE_UN_ELENCO.match(nome, dopo) or _ANCHE_GESTIRE.match(nome, (a or b).end()):
        return 0
    return 1 if a and (not b or a.end() > b.end()) else -1


_ACCESO_O_SPENTO = re.compile(r"\bon ?(?:/|or|and) ?off\b|\boff ?(?:/|or|and) ?on\b")
_ANCHE_GESTIRE = re.compile(r" ?(?:o|e|od|ed|or|and|/|,) ?(?:gesti\w+|modific\w+|manage|edit)\b")
_APRE_UN_ELENCO = re.compile(r"(?:mostr|visualizz|scopr|show|view|display|see|voir|ver)\w* (?:altr\w+|di piu|piu|tutt\w+|more|all|other|menu|(?:le )?opzioni|options|(?:i )?dettagli|details)\b")
_UN_NOME = re.compile(rf"{_DAVANTI}\w+azione\b")   # «Attivazione verifica in due passaggi»: e' una pagina, com'e' adesso non lo dice
_TUTTI_E_DUE = re.compile(r"(?P<a>\w+)(?: ?[/|] ?| (?:o|od|e|ed|or|and) )(?P<b>\w+)\b")
_ON_E_OFF = re.compile(r"(?P<v>turn|switch) (?:on ?(?:/|or|and) ?off|off ?(?:/|or|and) ?on)\b")


def col_suo_verso(nome, obiettivo) -> str:
    """«Attiva o disattiva la verifica» e' un pulsante solo per tutt'e due: per lui si chiama col gesto che vuole."""
    n = piano(nome)
    on, m = _ON_E_OFF.match(n), _TUTTI_E_DUE.match(n)
    if not on and not m:
        return nome
    o = piano(obiettivo)
    for quale, (si, no, _gia) in enumerate(_COPPIE):
        if vuole := _vuole(o, si, no) or (0 if quale else verso(obiettivo)):
            if on and not quale:
                return f"{on['v']} {'on' if vuole > 0 else 'off'}{n[on.end():]}"
            if m and (si.fullmatch(m["a"]) and no.fullmatch(m["b"]) or no.fullmatch(m["a"]) and si.fullmatch(m["b"])):
                return m["a" if bool(si.fullmatch(m["a"])) == (vuole > 0) else "b"] + n[m.end():]
    return nome


# «Non rinnovare», «smettere di pagare», «evitare di condividere»: il gesto che non vuole (27/12/2026: a chi non voleva rinnovare l'abbonamento si indicava «Rinnova abbonamento»).
_NON_VUOLE = re.compile(r"\b(?:non(?! (?:riesc|riusc|so\b|poss|puo|trov|capisc|ved|funzion|mi (?:fa|lascia)|ho\b))|evit(?:are|o|a)(?: di)?|smett(?:ere|o|i)(?: di)?|senza|not|stop|don'?t|avoid|without) (?:(?:voglio|vorrei|devo|mi|ci|si|piu|far|fare|to|want|more|be) )*"
                        r"(?P<v>\w{2,}?)(?:ar(?:e|mi|ci|si|l[oaei])|er(?:e|mi|ci|si|l[oaei])|ir(?:e|mi|ci|si|l[oaei])|ing|e)?\b")
_SE_C_E_NON_E_FATTO = re.compile(r"(?:condivid|pubblic|invi|mand|sped|shar|publish|send|post)")   # se c'e' ancora «Pubblica il post», il post non e' pubblicato


def non_lo_vuole(obiettivo, nomi: list[str]) -> str:
    """Il gesto di quel pulsante, se e' proprio quello che ha detto di non volere."""
    return next((m["v"] for m in _NON_VUOLE.finditer(piano(obiettivo)) for n in nomi if re.match(rf"{re.escape(m['v'])}(?:a|i|e|are|ere|ire|at[oaie]|it[oaie]|ut[oaie])?\b", piano(n))), "")


def non_vuole(testo) -> str:
    """I gesti che ha detto di non fare, cosi' come li ha detti: «guidami a compilarla senza inviarla» → «senza inviarla»."""
    return ", ".join(m[0] for m in _NON_VUOLE.finditer(piano(testo)))[:200]


def solo_quello_che_vuole(testo) -> str:
    return _NON_VUOLE.sub(" ", piano(testo))


def opposto(obiettivo, nomi: list[str]) -> bool | None:
    """Quel pulsante disfa quello che vuole? None = no. True = si', e vuol dire che adesso e' gia' come vuole lui («Disattiva…», per chi vuole attivare). False = si', ma com'e' adesso non lo dice («Elimina indirizzo», per chi ne vuole aggiungere uno)."""
    o = piano(obiettivo)
    for quale, (si, no, gia) in enumerate(_COPPIE):
        vuole = _vuole(o, si, no) or (-1 if not quale and _SI_SPEGNE.search(o) else 0)
        contrari = [n for n in map(piano, nomi) if vuole and n and _fa(n, si, no) == -vuole]
        if any(not _UN_NOME.match(n) for n in contrari):
            return gia
        if contrari and vuole > 0:
            return False
    if gesto := non_lo_vuole(obiettivo, nomi):
        return bool(_SE_C_E_NON_E_FATTO.match(gesto))
    return None


def proprio(obiettivo, nomi: list[str]) -> bool:
    """Quel pulsante fa proprio quel gesto: «Attiva…», per chi vuole attivare."""
    o = piano(obiettivo)
    return any((vuole := _vuole(o, si, no)) and any(_fa(piano(n), si, no) == vuole for n in nomi if n) for si, no, _gia in _COPPIE)


def la_cosa(testo) -> str:
    """Di che cosa parla, senza il gesto davanti: «Mostra quando sei online» e «nascondere quando sono online» parlano della stessa cosa."""
    t = re.sub(r"\b(?:quando|se) (?=sono\b|sei\b)|\b(?:sono|sei) ", "", piano(testo))
    t = t[re.match(_DAVANTI, t).end():]
    t = _NEGA.sub("", t, count=1) if _NEGA.match(t) else t
    for si, no, _gia in _COPPIE[:_DI_UNA_CASELLA]:
        if m := si.match(t.strip()) or no.match(t.strip()):
            return t.strip()[m.end():].strip() or t.strip()
    return t.strip()


def verso(obiettivo) -> int:
    """Vuole accendere qualcosa (1), spegnerla (-1), o non si capisce (0)?"""
    o = _disturba(obiettivo)
    quale, segno = next(((q, s) for q, (si, no, _gia) in enumerate(_COPPIE[:_DI_UNA_CASELLA]) if (s := _vuole(o, si, no))), (-1, 0))
    if _SI_SPEGNE.search(o) or _SOLO_SPENTO.search(o):
        segno = -1
    if re.search(r"\bprivat[oa]\b", o) and _DI_CHI_SI_VEDE.search(o):   # «attivare il profilo privato» nasconde, «disattivarlo» fa vedere; «rendere privato» l'ha gia' detto
        segno = -segno if quale == 0 else segno or -1
    return -segno if _AL_NEGATIVO.search(o) else segno


def da_accendere(obiettivo, nome, accesa: bool | None = None) -> bool | None:
    """Come deve stare la casella «nome», per avere quello che vuole. «Rinnovo automatico», per chi lo vuole disattivare: spenta. «Blocca le chiamate», per chi non le vuole ricevere: accesa. accesa: com'e' adesso. None = non lo dice."""
    if not (vuole := verso(obiettivo)):
        return None
    o, n = _disturba(obiettivo), _disturba(nome)
    privata = bool(re.search(r"\bprivat[oa]\b", n))
    if bool(_SOLTANTO.search(n)) != bool(_SOLTANTO.search(o)) or privata and not _DI_NASCOSTO.search(o):   # «Account privato» non c'entra con chi vuole disattivare l'account
        return None
    fa = next((s for si, no, _gia in _COPPIE[:_DI_UNA_CASELLA] if (s := _fa(n, si, no))), 0)
    spento = not fa and bool(_DICE_SPENTO.match(n))
    if spento and not accesa:   # «Notifiche disattivate», spenta: o e' il nome dell'interruttore, o dice com'e' adesso. Non si sa
        return None
    fa = -1 if _NEGA.match(n) or not fa and (privata or spento) else fa or 1
    return vuole == (-fa if _AL_NEGATIVO.search(n) else fa)
