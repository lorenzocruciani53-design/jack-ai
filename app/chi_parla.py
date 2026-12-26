"""«Quante battute ha Viola in questo copione?», «quanti messaggi ha scritto Marta in questa chat salvata?»: le conta il programma, non un'AI (25/12/2026).

Provando Jack con un'AI vera: aveva letto il copione giusto e di tredici battute ne ha contate otto, elencandole pure.
- nota(): quante volte parla ognuno; se le vuole avere, anche le sue battute una per una;
- a_mente() e verita() sono quelle di medie.py: il numero giusto ce l'ha gia'.
Contano le righe che cominciano col nome di chi parla («VIOLA: …», «VIOLA (piano): …», «VIOLA, piano: …», o il nome da solo sulla riga sopra), non quelle dove qualcuno la nomina. Solo regole, niente AI. Sta sul server.

Un numero sbagliato dato per certo e' peggio di nessun numero (26/12/2026): «quante battute ha Viola nella scena seconda?» dava quelle di tutto il copione, «quanti messaggi il 24 dicembre?» quelli di tutta la chat. Si parla
solo se la domanda e' capita tutta (la scena, i giorni, chi) e se il copione e' letto tutto: una riga che comincia con «VIOLA» e che non si sa che cosa sia basta per stare zitti, e le conta l'AI col documento davanti."""
from __future__ import annotations

import collections
import datetime
import difflib
import re

from . import quale_media
from .quale_riga import liscio

_LETTERE, _RIGHE = 2_000_000, 120_000   # oltre, il documento e' arrivato tagliato: contarne un pezzo sarebbe un numero sbagliato

# ---- che cosa vuole sapere

_BATTUTE = re.compile(r"\bbattut[ae]\b|\bparte di\b|\bchi parla\b|\bparla(?:no|re|to)?\b|\bintervien\w+|\bintervengono\b|\bintervenut[oaie]\b|\bintervent[oi]\b|\breplic(?:a|he)\b|\bmessagg[io]\b|\blines?\b|\bsp(?:eaks?|oken?)\b|\bspeech(?:es)?\b|\bmessages?\b|\brepliken?\b|\bsprech\w+|\bspricht\b|\bnachrichten\b|\brepliques?\b"
                      r"|\bparle(?:nt)?\b|\bintervenci\w+|\bhabla(?:n)?\b|\bmensajes?\b|\bfalas?\b|\bmensage\w+")
_QUANTE = re.compile(r"\bquant[ei]\b|\bcont(?:a|ami|are|ale|ali|arle|arli|armi|iamo|ate)\b|\bhow (?:many|often)\b|\bcount\b|\bwie (?:viele\w?|oft)\b|\bcombien\b|\bcuant[ao]s\b|\bquant[ao]s\b|\bnumero (?:di|delle|dei|de)\b|\bnumber of\b|\bnombre de\b|\banzahl\b")
_LE_VUOLE = re.compile(r"\b(?:tutte le|solo le|le sue|elenc\w+|list\w*|copia\w*|estra\w+|dammi|mett\w+|scriv(?:i|imi|ere)|stamp\w+|all (?:of )?(?:the|his|her)|extract|copy|print|alle|toutes les|todas las|todas as)\b")
_IL_PIU = r"(?:di piu|di meno|piu|meno|(?:the )?most|(?:the )?least|more|(?:am |die )?meisten|(?:am |die )?wenigsten|le plus|le moins|plus|moins|mas|menos|mais)"
_CHI_DI_PIU = re.compile(rf"\b(?:chi|who|wer|qui|quien|quem|(?:qual[ei]?|which|welche[rs]?|quel|cual|que) (?:personaggio|persona|character|person|figur|personnage|personaje|personagem))\b[^.?!;:]{{0,60}}\b{_IL_PIU}\b")
_PARLA_DI = re.compile(r"\b(?:parl\w+|discut\w+|talk\w*|speak\w*|sprech\w*|spricht|habl\w*|fal(?:a|am|ar|ou)) (?:di|del|dello|della|dell'|dei|delle|about|of|von|uber|de|du|sobre|do|da)\b(?! (?:piu|meno)\b)")
# «i messaggi a Marta», «le battute su Viola»: non sono i suoi.
_NON_SUE = re.compile(r"\b(?:a|ad|al|allo|alla|all'|ai|agli|alle|con|col|su|sul|sulla|per|tra|fra|verso|to|for|about|with|between|an|mit|uber|fur|zu|zwischen|pour|avec|sur|entre|sobre|para|com|ao) (?:il |lo |la |l' |the |der |die |das |le |el |o |a )?$")
_MIE = {
    "it": "battuta battute replica repliche intervento interventi messaggio messaggi dice dicono recita recitano pronuncia pronunciano parla parlano parlato interviene intervengono intervenuto intervenuta intervenuti scrive scrivono mandato mandata mandati mandate manda mandano inviato inviata inviati inviate spedito spediti personaggio personaggi"
          " attore attori persona persone partecipante partecipanti copione commedia dramma scenetta sceneggiatura spettacolo dialogo dialoghi testo opera teatro chat conversazione gruppo whatsapp telegram intervista verbale riunione ognuno ognuna ciascuno ciascuna ogni testa singolo nostra salvata esportata",
    "en": "line lines speech speeches message messages say says said speak speaks spoke spoken character characters actor person people participant script play dialogue scene chat conversation group whatsapp telegram interview minutes sent send sends wrote write writes written everyone each every",
    "de": "replik repliken satz satze nachricht nachrichten sagt sagen spricht sprechen geschrieben geschickt gesendet schreibt schickt figur figuren person personen stuck drehbuch dialog chat gesprach gruppe whatsapp telegram jeder jede jedes",
    "fr": "replique repliques message messages dit disent parle parlent ecrit envoye envoyes ecrits personnage personnages personne personnes piece scenario dialogue texte chat conversation discussion groupe whatsapp telegram chacun chacune chaque",
    "es": "intervencion intervenciones linea lineas mensaje mensajes dice dicen habla hablan escrito escribio enviado envio mandado personaje personajes persona personas obra guion dialogo texto chat conversacion grupo whatsapp telegram cada uno",
    "pt": "fala falas intervencao intervencoes mensagem mensagens diz dizem escreveu escrito enviou enviado mandou personagem personagens pessoa pessoas peca guiao roteiro dialogo texto chat conversa grupo whatsapp telegram cada um",
}
_MIE = {k: frozenset(v.split()) for k, v in _MIE.items()}
_PER_AVERLE = re.compile(r"elenc\w+|list\w*|copi\w+|estra\w+|mett\w+|scriv(?:i|imi|ere)|stamp\w+|prepar\w+|cre(?:a|ami|are)|salv\w+|nuov[oa]|chiam\w+|dividi\w*|separ\w+|ordine|extract|copy|print|put|save|create|new|make|order|kopier\w*|schreib\w*|speicher\w*|neue[sn]?|erstell\w*|copie\w*|ecri\w+|cree\w*|nouveau|enregistr\w*"
                         r"|copi[ae]\w*|escrib\w+|guard\w+|nuevo|cria\w*|novo|guarda\w*|escrev\w+")
# Quello che in una frase di contorno cambierebbe i conti: «la scena al telefono non contarla», «conta anche le didascalie».
_CAMBIA = re.compile(r"\b(?:sol[oaie]|soltanto|unicamente|esclu\w+|tranne|eccetto|salvo|senza|ignor\w+|togli\w*|leva|a parte|invece|se(?! (?:puoi|riesci|possibile|vuoi|hai|ce|c'|e possibile|non ti|ti))|quando(?! (?:puoi|vuoi|hai|riesci))|durante|mentre|prima|dopo|cont(?:a|ano|ando|arla|arle|are|ala|ale)|inclu\w+|compres\w+|consider\w+"
                     r"|intendo|cioe|ossia|doppi\w+|insieme|didascali\w+|scen[ae]|att[oi]|only|just|exclud\w+|except\w*|without|ignore\w*|skip\w*|if(?! (?:you can|possible))|when|while|before|after|count\w*|includ\w+|together|stage|scenes?|acts?|nur|ohne|ausser|wenn(?! moglich)|wahrend|vor|nach|zahl\w*|zusammen|szenen?|akt"
                     r"|seulement|sauf|sans|quand|pendant|avant|apres|compt\w*|ensemble|actes?|solo|sin|excepto|cuando|antes|despues|cuent\w*|juntos|escenas?|acto|apenas|sem|exceto|enquanto|depois|conte\w*|juntos|cenas?|ato)\b")
_OGGI = re.compile(r"(?i)(?<![\w'’])(?<!ad )(?<!fino a )(?<!of )(?<!to )(?<!bis )(?:oggi|today|heute|aujourd['’]hui|hoy|hoje)(?![\w'’])")

# ---- le scene: «SCENA SECONDA», «Atto I, scena 2», «nella prima scena»

_ORDINE = {n: i for i, nomi in enumerate((
    "primo prima first erste ersten erster erstes premier premiere primero primera primer primeiro primeira one uno i", "secondo seconda second zweite zweiten zweiter zweites deuxieme segundo segunda two due ii", "terzo terza third dritte dritten dritter drittes troisieme tercero tercera tercer terceiro terceira three tre iii",
    "quarto quarta fourth vierte vierten vierter viertes quatrieme cuarto cuarta four quattro iv", "quinto quinta fifth funfte funften funfter cinquieme five cinque v", "sesto sesta sixth sechste sechsten sixieme sexto sexta six sei vi", "settimo settima seventh siebte siebten septieme septimo septima setimo setima seven sette vii",
    "ottavo ottava eighth achte achten huitieme octavo octava oitavo oitava eight otto viii", "nono nona ninth neunte neunten neuvieme noveno novena nine nove ix", "decimo decima tenth zehnte zehnten dixieme ten dieci x", "undicesimo undicesima eleventh elfte eleven undici xi", "dodicesimo dodicesima twelfth zwolfte twelve dodici xii"), 1) for n in nomi.split()}
_NUMERO = rf"(?:\d{{1,2}}|{'|'.join(sorted(_ORDINE, key=len, reverse=True))})"
_COSA = r"(?P<{0}>atto|act|akt|aufzug|acte|acto|ato|scena|scene|szene|auftritt|escena|cena(?= \d))"
_LUOGO = re.compile(rf"\b(?:{_COSA.format('a')}(?: (?:numero|n\.|number|nummer))? (?P<n>{_NUMERO})(?:°|º|a|\.)?(?!\w)|(?P<m>{_NUMERO})(?:°|º|a|ª|\.|st|nd|rd|th|e|eme|ere|er|re)? {_COSA.format('b')}(?!\w))")
_L_ULTIMA = re.compile(r"\b(?:ultim[oa]|last|letzte[nrs]?|derniere?|ultim[oa]) (?P<b>atto|act|akt|acte|acto|ato|scena|scene|szene|escena|cena)\b")
_DOVE_DAVANTI = re.compile(r"\b(?:in|nel|nello|nella|nell'|di|del|della|dell'|dello|of|the|im|in der|der|des|dans|la|l'|le|de|du|en|el|na|no|da|do)(?: (?:the|der|la|l'|le|el))? $")


def _di_atto(p: str) -> bool:
    return p.startswith(("att", "act", "akt", "ato", "aufz"))


def _che_numero(n: str) -> int:
    return int(n) if n.isdigit() else _ORDINE[n]


def _titolo_di_scena(riga: str) -> tuple[int | None, int | None] | None:
    """(atto, scena) di «ATTO PRIMO - SCENA II», «Scena 3: la cucina». Una riga che comincia con altro non e' un titolo."""
    if len(riga) > 200 or not riga[:1].strip("«\"'([#*").strip() and len(riga) < 5:
        return None
    t = " ".join(liscio(riga).split()).strip(" #*_=.-–—[](")
    m = _LUOGO.match(t)
    if not m:
        return None
    atto = scena = None
    while m:
        n = _che_numero(m["n"] or m["m"])
        if _di_atto(m["a"] or m["b"]):
            atto = n
        else:
            scena = n
        m = re.compile(r"[ ,.;:–—-]{1,4}").match(t, m.end())
        m = _LUOGO.match(t, m.end()) if m and scena is None else None
    return atto, scena


# ---- chi parla

# «25/12/26, 10:31 - Marta: ciao», «[25/12/26, 10:31:05] Marta: ciao»: una chat salvata
_DATA_DAVANTI = re.compile(r"[\u200e\u200f\u202a-\u202e\s]{0,3}\[?(\d{1,4})[/.-](\d{1,2})[/.-](\d{2,4}),?\s{1,2}\d{1,2}[:.]\d{2}(?:[:.]\d{2})?(?:\s?[ap]\.?\s?m\.?)?\]?\s{0,2}[-–]?\s{0,2}[\u200e\u200f]?", re.I)
_TELEGRAM = re.compile(r"(.{1,60}), \[(\d{1,2})[./](\d{1,2})[./](\d{2,4}) \d{1,2}:\d{2}(?::\d{2})?(?:\s?[ap]\.?m\.?)?\]:?", re.I)
_DI_SISTEMA = re.compile(r".{0,80}\b(?:(?:ha|hai|hanno) (?:aggiunto|rimosso|creato|cambiato|modificato|abbandonato|eliminato|attivato|disattivato|iniziato)|e uscit[oa]|e entrat[oa]|crittografat\w+|codice di sicurezza|(?:changed|added|removed|created|left|joined|turned) .{0,60}|encrypted|security code|hat .{1,60}(?:hinzugefugt|geandert|entfernt|erstellt)|verschlusselt"
                         r"|a (?:ajoute|cree|change|modifie|supprime|quitte)|chiffres|(?:anadio|creo|cambio|elimino) .{0,60}|cifrados|(?:adicionou|criou|mudou|removeu) .{0,60}|criptografadas)\b.{0,80}")
_CIFRATI = re.compile(r"\bcrittografat\w+ end-to-end\b|\bcrittografia end-to-end\b|\bend-to-end encrypted\b|\bende-zu-ende\b|\bchiffres de bout en bout\b|\bcifrados de extremo\b|\bcriptografia de ponta\b|\bcriptografadas de ponta\b")
_NON_SCRITTO = re.compile(r"<[^<>]{1,40}(?:omess|omitted|ausgelassen|weggelassen|omis|omitid|ocult|esclus|exclu)[^<>]{0,12}>|(?:immagine|foto|video|audio|sticker|gif|documento|contatto|scheda contatto|image|photo|document|contact card|bild|sprachnachricht|dokument|imagen|imagem|figurinha|messaggio vocale)[^:]{0,30} (?:omess[oai]|omitted|weggelassen|ausgelassen|omise?s?|omitid[oa]s?|ocult[oa]s?)"
                          r"|.{1,160}\((?:file allegato|file attached|datei angehangt|fichier joint|archivo adjunto|arquivo anexado)\).{0,200}|(?:chiamata|videochiamata|missed (?:voice|video|group)|verpasste|appel|llamada|chamada)\b.{0,60}|null|(?:questo messaggio e stato|hai) eliminato.{0,20}|(?:this message was|you) deleted.{0,20}|.{0,20}nachricht (?:wurde )?geloscht.{0,4}"
                          r"|.{0,16}message (?:a ete )?supprime.{0,4}|(?:se elimino|eliminaste) este mensaje.{0,4}|.{0,14}mensagem (?:foi )?apagada.{0,4}|voce apagou.{0,20}")
_NON_UN_NOME = re.compile(r"(?:personagg\w*|scena|scene|atto|act|luogo|tempo|epoca|nota|note|n\.?b|regia|autore|autrice|titolo|durata|musica|luci|sipario|buio|fine|characters?|cast|setting|time|place|personnages|figuren|personajes|ps|p\.s|esempio|totale|data|ora|ore|dove|quando|oggetto|da|a|tel|telefono|email|e-mail|mail|indirizzo|prezzo|costo|quantita|ingredienti|preparazione|dosi"
                          r"|prima|poi|dopo|infine|inoltre|prim[oaie]|second[oa]|terz[oa]|quart[oa]|uno|due|tre|lista|attenzione|importante|ricorda|avviso|premessa|riassunto|presenti|assenti|assente|presidente assente|ordine del giorno|odg|oggi|ieri|domani|nome|cognome|cliente|articolo|codice|iban|iva|scadenza|stato|importo|via|citta|cap|sito|https?|link|fax|cell|cellulare|orario|giorno|mese"
                          r"|anno|peso|altezza|eta|messaggio|risultato|conclusione|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|first|then|second|note|list|warning|title|author|date|name|address|phone|price|total)")
_COMINCIA_NON_NOME = re.compile(r"(?:personagg\w*|scena|scene|atto|act|akt|szene|acte|acto|escena|int|est|ext|sipario|musica di|luci di|ordine del|regia di|testo di|traduzione|copyright)\b.*")
_DI_REGIA = re.compile(r"(?:scena|scene|atto|act|akt|acte|acto|int\b|est\b|ext\b|sipario|buio|fine|prologo|epilogo|intervallo|the end|personaggi|interni|esterno|interno|dissolvenza|stacco|cut to|fade)\b")
_ESCLAMA = frozenset("no si ok oh ah eh uh ehi hey ciao basta stop ecco via aiuto silenzio bene perche mai niente nulla vai fermo ferma zitto zitta yes nein ja non oui quoi".split())
_TUTTI = re.compile(r"(?:tutt[ie](?: (?:insieme|gli altri|e due|e tre))?|in coro|coro generale|all|everyone|everybody|alle|tous|todos|insieme)")
_COLLEGA = {"e", "ed", "di", "del", "della", "de", "la", "il", "lo", "von", "and", "und", "et", "y", "van", "da", "du"}
_TRA_PARENTESI = re.compile(r"\([^()]{0,300}\)|\[[^\[\]]{0,300}\]")
_TESTA = re.compile(r"((?:[^:()\[\]]|\([^()]{0,200}\)|\[[^\[\]]{0,200}\]){1,160}?) ?:")
_ELENCO_DI_CHI = re.compile(r"(?:personaggi|i personaggi|characters|cast|dramatis personae|personnages|figuren|personen|personajes|personagens)\b(.{0,40})")
_FORMATI = (("punto", re.compile(r"([^\W\d_][^:.!?()\[\]]{0,38}?)(?: ?\([^()]{0,160}\))?\.(?: ?[-–—])? {1,2}(?=\S)")), ("trattino", re.compile(r"([^\W\d_][^:.!?()\[\]–—]{0,38}?)(?: ?\([^()]{0,160}\))? (?:-|–|—) (?=\S)")))
_IN_MEZZO = re.compile(r"(?<=[.!?…»”\")\]]) {1,3}([^\W\d_][\w '’]{1,38}?)(?: ?\([^()]{0,80}\))? ?:(?= )")
_PAGINA = re.compile(r"\[Pagina \d{1,5}\]|(?:pag(?:ina|\.)? ?|- ?)?\d{1,4}(?: ?-)?")


def vuole(chiesto) -> bool:
    if not isinstance(chiesto, str):
        return False
    t = " ".join(liscio(chiesto[:4000]).split())
    return bool(_BATTUTE.search(t) and (_QUANTE.search(t) or _LE_VUOLE.search(t)) or _CHI_DI_PIU.search(t) and re.search(r"\bbattut|\bparl|\binterv|\bmessagg|\bscritt|\bmandat|\blines?\b|\bspeak|\bmessag|\bwrote\b|\bwritten\b|\bsent\b|\bsprich|\bnachricht|\bgeschrieb|\brepli|\becrit|\benvoy|\bhabl|\bmensaj|\bescrit|\bescri|\bfala|\bmensag", t))


def _nome_buono(nome: str) -> bool:
    """«Viola», «IL SIGNOR BIANCHI», «Uomo 1», «+39 333 …»: non «Attenzione», ne' «Personaggi», ne' mezza frase."""
    parole = nome.split()
    if not nome or len(nome) > 40 or len(parole) > 5 or re.search(r"[!?;…]", nome):
        return False
    piano = liscio(nome).strip(" .")
    if _NON_UN_NOME.fullmatch(piano) or _COMINCIA_NON_NOME.fullmatch(piano):
        return False
    if re.fullmatch(r"\+?\d[\d \-]{6,18}", nome):
        return True
    return all(p[0].isupper() or p.isdigit() or liscio(p) in _COLLEGA or not p[0].isalpha() for p in parole) and any(c.isalpha() for c in nome)


def _insieme(nome: str) -> list[str]:
    """«VIOLA e BRUNO», «Viola/Bruno»: parlano tutti e due."""
    pezzi = [p.strip() for p in re.split(r"\s(?:e|ed|and|und|et|y|&)\s|\s?/\s?|,\s", nome, flags=re.I) if p.strip()]
    return pezzi if len(pezzi) > 1 else [nome]


def _chiave(nome: str) -> str:
    return " ".join(liscio(nome).split()).strip(" .")


def _pulita(riga: str) -> str:
    r = " ".join(riga[:4000].replace("**", "").replace("__", "").split()).lstrip("*_>•·- –—\u200e")
    return re.sub(r"^\d{1,4}[.)] (?=\S)", "", r)


class _Detto:
    """Una battuta, o un messaggio: chi la dice (anche in due), che cosa dice, quando o in che scena."""
    __slots__ = ("chi", "parole", "dove", "coda")

    def __init__(self, chi: list[str], parole: str, dove=None):
        self.chi, self.parole, self.dove, self.coda = chi, parole, dove, []


class _Copione:
    """Il documento letto. dubbi: quello che non si e' capito di tutto il documento (allora non si conta niente); incerti: {chi: perche'}."""

    def __init__(self, testo: str, di_sicuro: frozenset = frozenset()):
        self.di_sicuro = di_sicuro   # chi ha nominato l'utente: «Ugo» parla una volta sola, ma e' un personaggio
        self.detti: list[_Detto] = []
        self.nomi: dict[str, str] = {}
        self.dubbi: list[str] = []
        self.incerti: dict[str, str] = {}
        self.forse: collections.Counter = collections.Counter()   # «Lista: pane», una volta sola: e' un personaggio?
        self.scene: list[tuple[int | None, int | None]] = []
        self.chat = False
        self.date_grezze: list[tuple[int, int, int]] = []
        self.code = False   # righe senza nome dopo una battuta
        if len(testo) >= _LETTERE:
            self.dubbi.append("il documento e' tagliato")
            return
        righe = testo.replace("\u202f", " ").replace("\xa0", " ").splitlines()
        if len(righe) > _RIGHE:
            self.dubbi.append("troppe righe")
            return
        davanti = [_DATA_DAVANTI.match(r) for r in righe]
        piene = sum(bool(r.strip()) for r in righe)
        telegram = [_TELEGRAM.fullmatch(r.strip()[:120]) if "[" in r else None for r in righe]
        if sum(m is not None for m in davanti) >= max(3, 0.3 * piene):
            self._una_chat(righe, davanti)
        elif sum(m is not None for m in telegram) >= max(2, 0.2 * piene):
            self._telegram(righe, telegram)
        else:
            self._un_copione(righe)

    # -- le chat
    def _aggiungi(self, nome: str, parole: str, dove) -> _Detto:
        k = _chiave(nome)
        self.nomi.setdefault(k, nome)
        self.detti.append(d := _Detto([k], parole, dove))
        return d

    def _una_chat(self, righe: list[str], davanti: list) -> None:
        self.chat, ultimo = True, None
        for r, m in zip(righe, davanti):
            if not m:   # un messaggio su piu' righe
                if ultimo and r.strip():
                    ultimo.coda.append(r.strip())
                continue
            ultimo, resto = None, r[m.end():].strip("\u200e\u200f ")
            due = re.search(r":(?:\s|$)", resto[:120])
            nome = resto[:due.start()].strip("\u200e\u200f~ ") if due else ""
            if not nome or len(nome) > 60 or re.search(r"[\"“”«»]", nome) or _DI_SISTEMA.fullmatch(liscio(nome)):
                continue
            grezze, parole = resto[due.end():], resto[due.end():].strip("\u200e\u200f ")
            if (grezze.startswith("\u200e") or len(parole) > 40) and (_DI_SISTEMA.fullmatch(p := liscio(parole[:240])) and grezze.startswith("\u200e") or _CIFRATI.search(p)):   # su iPhone gli avvisi hanno davanti il nome del gruppo
                continue
            self.date_grezze.append(tuple(int(x) for x in m.groups()))
            ultimo = self._aggiungi(nome, parole, len(self.date_grezze) - 1)

    def _telegram(self, righe: list[str], teste: list) -> None:
        self.chat, ultimo = True, None
        for r, m in zip(righe, teste):
            if m:
                self.date_grezze.append(tuple(int(x) for x in m.groups()[1:]))
                ultimo = self._aggiungi(m[1].strip(), "", len(self.date_grezze) - 1)
            elif ultimo and r.strip():
                ultimo.coda.append(r.strip())

    def date(self) -> list[tuple[int, int, int]] | None:
        """(anno, mese, giorno) di ogni messaggio. None = «03/04/26» si puo' leggere in due modi."""
        g = self.date_grezze
        if any(a > 31 for a, _b, _c in g):   # 2026-12-25
            return [(a, b, c) for a, b, c in g] if all(a > 31 and b <= 12 and c <= 31 for a, b, c in g) else None
        anno = lambda c: c + 2000 if c < 100 else c  # noqa: E731
        noi, loro = ([(anno(c), b, a) for a, b, c in g] if all(b <= 12 for _a, b, _c in g) else None), ([(anno(c), a, b) for a, b, c in g] if all(a <= 12 for a, _b, _c in g) else None)
        if noi and loro and noi != loro:   # i messaggi sono in ordine: quella che non lo e' e' letta male
            noi, loro = noi if noi == sorted(noi) else None, loro if loro == sorted(loro) else None
            return None if noi and loro else noi or loro
        return noi or loro

    # -- i copioni
    def _un_copione(self, righe: list[str]) -> None:
        pulite = [_pulita(r) if r.strip() else "" for r in righe]
        scene = [_titolo_di_scena(r) if r else None for r in pulite]
        lista, elencati = self._i_personaggi(pulite, scene)
        elencati |= self.di_sicuro
        teste = [None if i in lista or scene[i] or not r else self._testa(r) for i, r in enumerate(pulite)]
        if not self._con_le_teste(pulite, teste, scene, lista, elencati, True):
            for _nome, cerca in _FORMATI:
                altre = [None if i in lista or scene[i] or not r or not (m := cerca.match(r)) or m[1].upper() != m[1] or _chiave(m[1]) in _ESCLAMA else (m[1].strip(), r[m.end():]) for i, r in enumerate(pulite)]
                if self._con_le_teste(pulite, altre, scene, lista, elencati, False):
                    return
            self._coi_nomi_sopra(pulite, scene, lista, elencati)
        if self.detti and sum(not re.search(r"[^\W\d_]{2}|…|\.\.", " ".join([d.parole, *d.coda[:2]])) for d in self.detti) > 0.5 * len(self.detti):   # «Milano: 12, Roma: 14»
            self.dubbi.append("non sono parole dette da qualcuno")

    @staticmethod
    def _testa(r: str) -> tuple[str, str] | None:
        """(quello che sta prima dei due punti, senza le parentesi, e quello che dice)."""
        m = _TESTA.match(r)
        if not m:
            return None
        nome = " ".join(_TRA_PARENTESI.sub(" ", m[1]).split()).strip(" *_.,")
        return (nome, r[m.end():].strip(" *_")) if nome and len(nome) <= 120 else None

    def _i_personaggi(self, righe: list[str], scene: list) -> tuple[set[int], set[str]]:
        """(le righe dell'elenco dei personaggi, i nomi che ci sono): «VIOLA: la cuoca» non e' una battuta."""
        for i, r in enumerate(righe[:400]):
            m = _ELENCO_DI_CHI.match(liscio(r)) if 0 < len(r) <= 2000 else None
            if not m:
                continue
            if len(r) > len("dramatis personae") + 26 and ":" in r[:60]:   # «Personaggi: Viola, la cuoca; Bruno, suo marito»
                return {i}, {_chiave(p) for p in re.split(r"[,;.()]| e | - ", r[r.index(":") + 1:]) if 1 < len(p.strip()) <= 40}
            viste, elencati, fine, vuota = set(), set(), None, None
            for j in range(i + 1, min(len(righe), i + 120)):
                if scene[j]:
                    fine = j
                    break
                if not righe[j]:
                    vuota = j if vuota is None and viste else vuota
                    continue
                nome = re.split(r"[:,;(.–—]| - ", righe[j], maxsplit=1)[0].strip()
                k = _chiave(nome)
                if k in elencati or re.match(r"(?:la scena|scena|sipario|atto|the stage)\b", k):
                    fine = j if fine is None else fine
                    break
                if _nome_buono(nome):
                    elencati.add(k)
                viste.add(j)
            if fine is None or not scene[fine]:
                staccate = sum(1 for a, b in zip(righe[i + 1:i + 200], righe[i + 2:i + 201]) if a and not b)
                if vuota is not None and (fine is None or vuota < fine) and staccate < 0.6 * sum(bool(x) for x in righe[i + 1:i + 200]):   # la riga vuota chiude l'elenco, se non ce n'e' una dopo ogni riga
                    fine = vuota
            if fine is None:
                return {i}, set()
            quali = {j for j in range(i, fine)}
            return quali, {_chiave(re.split(r"[:,;(.–—]| - ", righe[j], maxsplit=1)[0]) for j in quali if j != i and righe[j]}
        return set(), set()

    def _con_le_teste(self, righe: list[str], teste: list, scene: list, lista: set[int], elencati: set[str], due_punti: bool) -> bool:
        volte, scritti = collections.Counter(), {}
        for t in teste:
            if t and _nome_buono(t[0]):
                k = _chiave(t[0])
                volte[k] += 1
                if k not in scritti or t[0].upper() == t[0]:
                    scritti[k] = t[0]
        if sum(n > 1 for k, n in volte.items() if not _TUTTI.fullmatch(k)) < 2:
            return False
        grandi = {k for k, n in scritti.items() if n.upper() == n and not n.isdigit()}
        maiuscolo = sum(volte[k] > 1 for k in grandi) >= 2 and sum(volte[k] for k in grandi) >= 0.6 * sum(volte.values())
        noti = {k for k in volte if (k in grandi or k in elencati if maiuscolo else volte[k] > 1 or k in elencati or k in {p for n in volte if volte[n] > 1 for p in map(_chiave, _insieme(scritti[n]))})}
        doppi = {k for k in noti if len(p := [_chiave(x) for x in _insieme(scritti[k])]) > 1 and all(x in noti or x in elencati or volte[k] == 1 for x in p)}   # «VIOLA e BRUNO» non e' un personaggio
        noti -= doppi
        in_scena: tuple | None = None
        ultimo, vuota, vuote = None, True, not all(righe)
        for i, r in enumerate(righe):
            if scene[i]:
                atto, scena = scene[i]
                self.scene.append((atto if atto is not None else in_scena[0] if in_scena else None, scena))
                in_scena, ultimo = self.scene[-1], None
                continue
            if not r or i in lista:
                vuota, ultimo = True, ultimo if not vuote else None
                continue
            chi = self._chi_e(teste[i][0], noti, elencati, maiuscolo) if teste[i] else None
            if chi:
                for k, nome in chi:
                    self.nomi.setdefault(k, scritti.get(k, nome))
                self.detti.append(ultimo := _Detto([k for k, _n in chi], teste[i][1], len(self.scene) - 1 if self.scene else None))
                if any(k in noti for m in _IN_MEZZO.finditer(teste[i][1][:4000]) for k in [_chiave(m[1])]) and due_punti:
                    self.dubbi.append(f"due battute nella stessa riga: {r[:60]}")
            else:
                if teste[i] and _nome_buono(teste[i][0]) and _chiave(teste[i][0]) not in noti and not maiuscolo:
                    self.forse[teste[i][0]] += 1
                if perche := self._sospetta(r, noti, scritti, maiuscolo):
                    self.dubbi.append(f"{perche}: {r[:60]}")
                if ultimo is not None and not (r[0] in "([" and r[-1] in ")]") and not _PAGINA.fullmatch(r):
                    ultimo.coda.append(r)
                    self.code = True
            vuota = False
        self._quasi_uguali(volte, noti, elencati)
        return len(self.nomi) >= 2

    def _chi_e(self, testa: str, noti: set[str], elencati: set[str], maiuscolo: bool) -> list[tuple[str, str]] | None:
        """Chi parla in «VIOLA», «VIOLA e BRUNO», «VIOLA, piano», «VIOLA - forte». None = non e' una battuta."""
        k = _chiave(testa)
        if k in noti:
            return [(k, testa)]
        if _TUTTI.fullmatch(k):
            return [(k, testa)]
        pezzi = _insieme(testa)
        if len(pezzi) > 1 and all(_chiave(p) in noti or _chiave(p) in elencati for p in pezzi):
            return [(_chiave(p), p) for p in pezzi]
        m = re.match(r"([^,;–—]{1,40}?)(?:, ?| ?; ?| - | ?– ?| ?— ?)(?=\S)", testa)
        if m and _chiave(m[1]) in noti and (m[1].upper() == m[1] or not maiuscolo) and testa[m.end():m.end() + 1].islower():
            return [(_chiave(m[1]), m[1])]
        return None

    def _sospetta(self, r: str, noti: set[str], scritti: dict[str, str], maiuscolo: bool) -> str:
        """Una riga che comincia col nome di un personaggio e non e' una battuta contata: puo' essere una battuta scritta in un altro modo."""
        parole = r[:200].split()
        for n in range(min(5, len(parole)), 0, -1):
            davanti = " ".join(parole[:n])
            nome = davanti.rstrip(".,;:-–—")
            k = _chiave(nome)
            if k not in noti or (nome.upper() != nome if maiuscolo else nome != scritti[k]):
                continue
            resto = r[len(nome):].lstrip()
            if not resto or re.match(r"[.\-–—(\[]\s{0,2}\S", resto) or resto[0].isupper() or ":" in resto[:160]:
                return "una riga che comincia col suo nome"
            return ""
        return ""

    def _quasi_uguali(self, volte: collections.Counter, noti: set[str], elencati: set[str]) -> None:
        """«VIOAL» una volta sola, o «MARTA» e «MARTA VERDOLINI»: sono la stessa persona?"""
        rari = [k for k in volte if volte[k] == 1 and k not in elencati and len(_insieme(k)) == 1][:200]
        for raro in rari:
            for k in noti if len(noti) <= 200 else ():
                if k != raro and volte[k] > 1 and (set(raro.split()) > set(k.split()) or len(k) > 3 and abs(len(k) - len(raro)) <= 1 and k[:1] == raro[:1] and difflib.SequenceMatcher(None, k, raro).ratio() >= 0.75):
                    self.incerti[k] = f"c'e' anche «{raro.upper() if self.nomi.get(k, '').isupper() else raro}», una volta: se e' la stessa persona contala anche tu"

    def _coi_nomi_sopra(self, righe: list[str], scene: list, lista: set[int], elencati: set[str]) -> None:
        """«VIOLA» su una riga e quello che dice sotto, come nei copioni stampati."""
        def nome_di(i: int) -> str:
            r = " ".join(_TRA_PARENTESI.sub(" ", righe[i][:200]).split()).strip(" .*_") if righe[i] and not scene[i] and i not in lista else ""
            return r if 2 <= len(r) <= 40 and r.upper() == r and any(c.isalpha() for c in r) and len(r.split()) <= 4 and not _DI_REGIA.match(liscio(r)) and not re.search(r"[!?,;:…]", r) and liscio(r) not in _ESCLAMA and _nome_buono(r) else ""
        nomi = [nome_di(i) for i in range(len(righe))]
        volte = collections.Counter(_chiave(n) for n in nomi if n)
        noti = {k for k, n in volte.items() if n > 1 or k in elencati}
        if sum(volte[k] > 1 for k in noti if not _TUTTI.fullmatch(k)) < 2:
            return
        attesa: tuple[str, str] | None = None
        ultimo, in_scena = None, None
        for i, r in enumerate(righe):
            if scene[i]:
                atto, scena = scene[i]
                self.scene.append((atto if atto is not None else in_scena[0] if in_scena else None, scena))
                in_scena, ultimo = self.scene[-1], None
                if attesa:
                    self.dubbi.append(f"«{attesa[1]}» senza battuta")
                attesa = None
                continue
            if not r or i in lista or _PAGINA.fullmatch(r) and not attesa or re.fullmatch(r"\[Pagina \d+\]", r):
                ultimo = None if not r else ultimo
                continue
            k = _chiave(nomi[i]) if nomi[i] else ""
            if k in noti:
                if attesa:   # due nomi uno sotto l'altro: parlano insieme, o a uno manca la battuta
                    self.dubbi.append(f"«{attesa[1]}» e subito dopo «{nomi[i]}»")
                attesa, ultimo = (k, nomi[i]), None
                if re.search(r"\((?:cont|segue|continua|cont'd)", liscio(r)):
                    self.incerti[k] = "qualche battuta continua dopo una didascalia («segue»)"
                continue
            if attesa and r[0] in "([" and r[-1] in ")]" and any(x for x in righe[i + 1:i + 3]) and not (righe[i + 1:i + 2] == [""] and k == ""):
                continue
            if attesa:
                self.nomi.setdefault(*attesa)
                self.detti.append(ultimo := _Detto([attesa[0]], r, len(self.scene) - 1 if self.scene else None))
                attesa = None
                continue
            if nomi[i] and volte[k] == 1 and (i == 0 or not righe[i - 1]) and i + 1 < len(righe) and righe[i + 1] and self.detti:
                self.forse[nomi[i]] += 1
            if perche := self._sospetta(r, noti, {k: k for k in noti}, True):
                self.dubbi.append(f"{perche}: {r[:60]}")
            if ultimo is not None:
                ultimo.coda.append(r)
        if attesa:
            self.dubbi.append(f"«{attesa[1]}» senza battuta")
        self._quasi_uguali(volte, noti, elencati)


def battute(testo) -> tuple[dict[str, tuple[str, list[str]]], bool]:
    """({chi: (il nome com'e' scritto, le sue battute)}, e' una chat salvata). Vuoto = non e' un copione, o non si legge tutto."""
    c = _Copione(testo if isinstance(testo, str) else "")
    if c.dubbi or len(c.nomi) < 2:
        return {}, False
    fuori = {k: (nome, []) for k, nome in c.nomi.items()}
    for d in c.detti:
        for k in d.chi:
            fuori[k][1].append(d.parole)
    return fuori, c.chat


# ---- la domanda

_NON_BASTA = frozenset(("signor", "signora", "signorina", "dottor", "dottore", "dottoressa", "uomo", "donna", "voce", "mister", "miss", "don", "the", "man", "woman"))


class _Voluto:
    """Che cosa vuole: chi (le chiavi), se vuole il numero, chi ne ha di piu', le battute scritte; e di che scena o di che giorni."""

    def __init__(self):
        self.chi: list[str] = []
        self.quante = self.chi_di_piu = self.elenco = self.due_marta = False
        self.dove = self.etichetta = ""
        self.quali: list[int] = []
        self.sicuro = True


def _nominati(detto: list[tuple[str, int]], nomi: dict[str, str]) -> tuple[dict[str, list[int]], set[int], bool]:
    """({chi ha nominato: dove}, le parole usate, due persone con lo stesso nome?): prima il nome intero, poi una sua parola se non ce l'ha anche un altro."""
    parole = {p for p, _d in detto}
    sue = {k: [p for p in re.findall(r"[a-z0-9]+", k) if p not in quale_media._IN_MEZZO] or [k] for k in nomi}
    interi = {k: set(s) for k, s in sue.items() if set(s) <= parole}
    interi = {k: s for k, s in interi.items() if not any(s < x for x in interi.values())}
    fuori: dict[str, list[int]] = {}
    usate: set[int] = set()
    for k, s in interi.items():
        fuori[k] = [d for p, d in detto if p in s]
        usate |= {d for p, d in detto if p in set(sue[k]) | set(re.findall(r"[a-z0-9]+", k))}
    doppio = False
    for p, dove in detto:
        if dove in usate or len(p) < 3 or p in _NON_BASTA:
            continue
        quali = [k for k, s in sue.items() if p in s]
        if len(quali) == 1:
            fuori.setdefault(quali[0], []).append(dove)
            usate.add(dove)
        elif quali:
            doppio = True
            usate.add(dove)
    return fuori, usate, doppio


def _leggi(c: _Copione, chiesto: str, nome: str, oggi: datetime.date, titolo: str) -> _Voluto | None:
    """La domanda, tutta. None = c'e' qualcosa che non si e' capito."""
    d = quale_media.Domanda(_OGGI.sub(f"il {oggi.day}/{oggi.month}/{oggi.year}", chiesto), nome, oggi)
    if not d.capita or d.media or d.aggettivi or d.soglie or d.al_giorno or d.al_mese or d.altri_giri or d.mese_per_mese or _PARLA_DI.search(d.t):
        return None
    v, t = _Voluto(), d.t
    v.quante, v.chi_di_piu = bool(_QUANTE.search(t)), bool(_CHI_DI_PIU.search(t))
    v.elenco = bool(_LE_VUOLE.search(t)) and not v.quante and not v.chi_di_piu
    v.quali = list(range(len(c.detti)))
    # la scena
    luoghi, coperte = [], []
    for m in [*_LUOGO.finditer(t), *_L_ULTIMA.finditer(t)]:
        gruppi = m.groupdict()
        cosa, n = gruppi.get("a") or gruppi["b"], gruppi.get("n") or gruppi.get("m")
        if any(a <= m.start() < b for a, b in coperte):
            continue
        davanti = _DOVE_DAVANTI.search(t[max(0, m.start() - 40):m.start()])
        if not davanti and not re.search(r"(?:^|[·,;:(]|\b(?:atto|act|akt|acte|acto|ato) \w+) ?$", t[max(0, m.start() - 40):m.start()]) or re.match(r" (?:in poi|in avanti|onwards?|on|forward|an|en adelante|em diante)\b", t[m.end():]):   # «dalla scena 2 in poi»
            return None
        luoghi.append((_di_atto(cosa), _che_numero(n) if n else None))
        coperte.append((max(0, m.start() - 40) + davanti.start() if davanti else m.start(), m.end()))
    if luoghi and not _la_scena(c, v, luoghi):
        return None
    # i giorni
    if d.periodi and (not c.chat or not _i_giorni(c, v, d, oggi)):
        return None
    mie = frozenset().union(*(_MIE[k] for k in d.lingue))
    titoli = {p for x in (titolo, re.split(r"[\\/]", nome)[-1].rsplit(".", 1)[0]) for p in re.findall(r"[^\W\d_]{2,}", liscio(x))}
    coperte += [(m.start(), m.end()) for m in _QUANTE.finditer(t)]
    detto = [(p, dove) for z in d.pezzi for p, dove in z.parole if not any(a <= dove < b for a, b in coperte)]
    dette, usate, v.due_marta = _nominati(detto, {k: n for k, n in c.nomi.items() if not _TUTTI.fullmatch(k)})
    for z in d.pezzi:
        chiede = bool(_QUANTE.search(z.testo) or _CHI_DI_PIU.search(z.testo)) or v.elenco and (bool(_BATTUTE.search(z.testo)) or any(z.inizio <= x < z.fine for x in usate))   # «Devo imparare la parte di Ada: quante battute sono?»
        resta = [p for p, dove in z.parole if dove not in usate and not any(a <= dove < b for a, b in coperte) and p not in d.innocue and p not in mie and p not in titoli
                 and not (v.chi_di_piu and re.fullmatch(_IL_PIU + "|di|the|am", p)) and not (v.elenco and _PER_AVERLE.fullmatch(p)) and not (p in ("solo", "only", "nur") and v.elenco)]
        if not resta:
            continue
        if chiede and not (v.elenco and not _CAMBIA.search(z.testo) and not any(p.isdigit() for p in resta)) or not chiede and (_CAMBIA.search(z.testo) or not quale_media._VERBI.search(z.testo[:80])):
            return None
    ha = bool(d.lingue & {"fr", "pt"}) and "à" not in chiesto.lower()   # «combien de répliques a Gino», «quantas mensagens a Marta enviou»
    for k, dove in dette.items():
        if any((m := _NON_SUE.search(t[max(0, x - 24):x])) and not (ha and m[0] == "a ") for x in dove):   # «i messaggi a Marta»
            return None
    v.chi = list(dette)
    return v


def _la_scena(c: _Copione, v: _Voluto, luoghi: list[tuple[bool, int | None]]) -> bool:
    atti, scene = {n for a, n in luoghi if a}, {n for a, n in luoghi if not a}
    if len(atti) > 1 or len(scene) > 1 or not c.scene or c.chat:
        return False
    atto, scena = next(iter(atti), None), next(iter(scene), None)
    if atti and atto is None:
        if len({a for a, _s in c.scene if a}) < 1:
            return False
        atto = [a for a, _s in c.scene if a][-1]
    quali = [i for i, (a, _s) in enumerate(c.scene) if not atti or a == atto]
    if scene:
        con = [i for i in quali if c.scene[i][1] is not None]
        quali = con[-1:] if scena is None else [i for i in con if c.scene[i][1] == scena]
        if len(quali) != 1:   # in tutti e due gli atti c'e' una scena seconda
            return False
        atto, scena = c.scene[quali[0]]
    elif sum(a == atto and s is None for a, s in c.scene) > 1 or not quali or quali != list(range(quali[0], quali[-1] + 1)):
        return False
    v.quali = [i for i in v.quali if c.detti[i].dove in set(quali)]
    v.dove = " ".join(x for x in (f"atto {atto}" if atto and (atti or len({a for a, _s in c.scene}) > 1) else "", f"scena {scena}" if scene else "") if x)
    v.etichetta = f" ({v.dove})"
    return True


def _i_giorni(c: _Copione, v: _Voluto, d: quale_media.Domanda, oggi: datetime.date) -> bool:
    if len(d.periodi) > 1 or not (date := c.date()):
        return False
    cal = quale_media.Calendario(date, oggi)
    q = d.periodi[0]
    if q.come in ("righe", "escluso") or not cal.prima or not cal.sicuro or cal.mancano:
        return False
    scelte = cal.scegli(q)
    if scelte is None and q.come == "in" and len(q.dati) == 1:   # quel giorno nella chat non c'e'
        return False
    if scelte is None:
        return False
    giorni = set(scelte[0])
    v.quali, v.sicuro = [i for i in v.quali if c.detti[i].dove in giorni], scelte[2]
    v.dove = scelte[1]
    v.etichetta = f" ({v.dove})"
    return True


def nota(testo, chiesto, nome: str = "", oggi: datetime.date | None = None) -> tuple[str, list]:
    """(la nota per Jack, quello che la risposta deve dire). ("", []) = non e' un copione, non l'ha chiesto, o non si e' capito tutto."""
    if not isinstance(testo, str) or not vuole(chiesto):
        return "", []
    try:
        return _conta(testo, chiesto, nome if isinstance(nome, str) else "", oggi)
    except Exception:  # noqa: BLE001 - i conti in piu' sono un aiuto: il documento si legge lo stesso
        return "", []


def _conta(testo: str, chiesto: str, nome: str, oggi: datetime.date | None) -> tuple[str, list]:
    if oggi is None:
        from zoneinfo import ZoneInfo
        oggi = datetime.datetime.now(ZoneInfo("Europe/Rome")).date()
    c = _Copione(testo)
    if c.forse and not c.dubbi:
        detto = set(re.findall(r"[a-z0-9]+", liscio(chiesto)))
        if suoi := frozenset(k for k in map(_chiave, c.forse) if set(re.findall(r"[a-z0-9]+", k)) <= detto):
            c = _Copione(testo, suoi)
    if c.dubbi or len(c.nomi) < 2:
        return "", []
    titolo = "" if c.chat else " ".join(r.strip()[:120] for r in [x for x in testo[:3000].splitlines() if x.strip()][:3] if ":" not in r)
    v = _leggi(c, chiesto, nome, oggi, titolo)
    if v is None:
        return "", []
    cosa = ("messaggi", "messaggio") if c.chat else ("battute", "battuta")
    quante = lambda n: f"{n} {cosa[1] if n == 1 else cosa[0]}"  # noqa: E731
    sue: dict[str, list[_Detto]] = {k: [] for k in c.nomi}
    for i in v.quali:
        for k in c.detti[i].chi:
            sue[k].append(c.detti[i])
    tutti = [k for k in c.nomi if _TUTTI.fullmatch(k)]
    conto = sorted(((k, x) for k, x in sue.items() if k not in tutti and (x or k in v.chi or not v.dove)), key=lambda x: -len(x[1]))
    senza_parole = {k: n for k, x in sue.items() if (n := sum(bool(_NON_SCRITTO.fullmatch(liscio(y.parole))) and not y.coda if c.chat else not re.search(r"[^\W_]|…|\.\.", _TRA_PARENTESI.sub("", " ".join([y.parole, *y.coda]))) and "(" in y.parole for y in x))}
    dubbio = any(k in c.incerti for k in v.chi) or bool(c.forse) and not v.chi   # chi c'e' una volta sola non cambia il conto di Viola
    fuori = "\n\nCONTI GIA' FATTI da Jack, riga per riga" + ("" if dubbio else ", esatti") + " (usa questi, senza ricontarli): " + (f"solo {v.dove}: " if v.dove else "") + "; ".join(f"{c.nomi[k]} {quante(len(x))}" for k, x in conto[:30])
    if len(conto) > 30:
        fuori += f"; e altri {len(conto) - 30}, con al massimo {quante(len(conto[30][1]))} l'uno"
    fuori += (f". In tutto {quante(len(v.quali))}" if not c.forse else f". Insieme fanno {quante(len(v.quali))}") + (", contando una volta quelle dette in due" if any(len(c.detti[i].chi) > 1 for i in v.quali) else "") + "."
    if not c.chat:
        fuori += " Contate le righe che cominciano col nome di chi parla; non quelle dove un altro lo nomina, ne' le didascalie."
    if tutti and any(sue[k] for k in tutti):
        fuori += " A parte, non contate a nessuno: " + "; ".join(f"«{c.nomi[k]}» {quante(len(sue[k]))}" for k in tutti if sue[k]) + "."
    if senza_parole:
        fuori += (" Fra quelli ci sono foto, audio, file o messaggi eliminati: " if c.chat else " Fra quelle, solo una didascalia: ") + "; ".join(f"{c.nomi[k]} {n}" for k, n in list(senza_parole.items())[:12]) + "."
    if c.forse:
        fuori += " Non contati li' dentro, perche' ci sono una volta sola: " + ", ".join(f"«{n}»" for n in list(c.forse)[:8]) + ". Se sono persone, aggiungi una battuta ognuna."
    for k in v.chi:
        if k in c.incerti:
            fuori += f" {c.nomi[k]}: {c.incerti[k]}."
    if v.due_marta:
        fuori += " Con quel nome ce n'e' piu' d'uno: di' di chi parli."
    if v.chi_di_piu:
        fuori += _il_primo(c, conto, chiesto, cosa)
    servono = []
    if v.quante and len(v.chi) == 1 and not dubbio and v.sicuro and not v.due_marta and v.chi[0] not in senza_parole and not v.chi_di_piu:
        k = v.chi[0]
        n, con_tutti = len(sue[k]), sum(len(sue[t]) for t in tutti)
        servono = [(f"{cosa[0]} di {c.nomi[k]}{v.etichetta}", quale_media.Numero(n, [n + con_tutti] if con_tutti else []), str(n))]
    if v.elenco and len(v.chi) == 1:
        fuori += _una_per_una(c.nomi[v.chi[0]], sue[v.chi[0]], cosa, c)
    return fuori, servono


def _il_primo(c: _Copione, conto: list, chiesto: str, cosa: tuple[str, str]) -> str:
    """«Chi parla di piu'?»: chi ha piu' battute, e chi dice piu' parole, se non e' lo stesso."""
    t = liscio(chiesto)
    meno = bool(re.search(r"\b(?:meno|least|fewest|wenigsten|moins|menos)\b", t))
    def primi(misura) -> str:
        v = (min if meno else max)(misura(x) for _k, x in conto)
        return " e ".join(c.nomi[k] for k, x in conto if misura(x) == v)
    per_numero = primi(len)
    parole = lambda x: sum(len(re.findall(r"[^\W_]+", _TRA_PARENTESI.sub(" ", " ".join([y.parole, *y.coda])))) for y in x)  # noqa: E731
    fuori = f" Chi ne ha di {'meno' if meno else "piu'"}: {per_numero}."
    if not re.search(r"\bbattut|\bmessagg|\binterven|\blines?\b|\bmessage|\brepli|\bnachricht|\bmensaj|\bfalas\b|\bmensag", t):
        fuori += f" Contando invece le parole: {primi(parole)}. Di' quale delle due cose stai contando." if primi(parole) != per_numero else " Anche contando le parole."
    return fuori


def _una_per_una(nome: str, sue: list[_Detto], cosa: tuple[str, str], c: _Copione) -> str:
    elenco, lungo, con_la_coda = [], 0, False
    for i, b in enumerate(sue, 1):
        detta = " / ".join(x for x in (b.parole, *b.coda) if x)
        con_la_coda = con_la_coda or bool(b.coda) and bool(b.parole)
        lungo += len(detta)
        if lungo > 9000:
            elenco.append(f"… e altre {len(sue) - i + 1}: per averle tutte leggi il documento a pezzi.")
            break
        elenco.append(f"{i}) {detta}")
    return (f"\nLe {cosa[0]} di {nome}, nell'ordine:\n" if cosa[0] == "battute" else f"\nI {cosa[0]} di {nome}, nell'ordine:\n") + "\n".join(elenco) + (
        "\n«/» = la riga sotto, senza nome: se e' una didascalia e non la battuta che continua, lasciala fuori." if con_la_coda and not c.chat else "")
