"""«"verbale 7 marzo 2024" deve diventare "2024-03-07 verbale"»: la regola la da' l'utente con un esempio, e i nomi nuovi di tutti i file li fa il codice (25/12/2026).

Provando Jack con un'AI vera: quattordici file rinominati «2024-03-07 verbale 7 marzo 2024», con la data scritta due volte, e detto fatto. L'esempio era li'.
Dall'esempio si ricava come si passa dal nome vecchio a quello nuovo (la data spostata e scritta in un altro modo, delle parole aggiunte, i trattini al posto degli spazi); la regola vale solo se
rifatta sull'esempio da' proprio quello che ha scritto lui. Un file senza data, se la regola ne vuole una, resta com'e'. Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

_MESI = {m: n for n, tutti in enumerate((
    "gennaio january januar jänner janvier enero janeiro gen jan ene janv", "febbraio february februar février febrero fevereiro feb fev févr", "marzo march märz mars março mar mär", "aprile april avril abril apr avr abr",
    "maggio may mai mayo maio mag", "giugno june juni juin junio junho giu jun", "luglio july juli juillet julio julho lug jul juil", "agosto august août ago aug", "settembre september septembre septiembre setembro set sett sep sept",
    "ottobre october oktober octobre octubre outubro ott oct okt out", "novembre november noviembre novembro nov", "dicembre december dezember décembre diciembre dezembro dic dec dez déc"), 1) for m in tutti.split()}
_NOME_MESE = "|".join(sorted(_MESI, key=len, reverse=True))
_FRA = r"[-_. /]"
_DATE = (
    ("iso", re.compile(rf"(?<!\d)(?P<a>(?:19|20)\d\d)(?P<s>{_FRA}?)(?P<m>0[1-9]|1[0-2])(?P<z>(?P=s))(?P<g>0[1-9]|[12]\d|3[01])(?!\d)")),
    ("parole", re.compile(rf"(?i)(?<![\d\w])(?P<g>0?[1-9]|[12]\d|3[01])(?P<o>°|º|\.)?(?P<s>[-_. ]?(?:(?:di|de|d')[ ])?)(?P<n>{_NOME_MESE})(?P<p>\.)?(?P<z>[-_., ]{{0,2}}(?:(?:del|de)[ ])?)(?P<a>(?:19|20)\d\d)(?!\d)")),
    ("inglese", re.compile(rf"(?i)(?<!\w)(?P<n>{_NOME_MESE})(?P<p>\.)?(?P<s>[-_ ])(?P<g>0?[1-9]|[12]\d|3[01])(?P<o>st|nd|rd|th)?(?P<z>,? |[-_])(?P<a>(?:19|20)\d\d)(?!\d)")),
    ("giorno", re.compile(rf"(?<!\d)(?P<g>0?[1-9]|[12]\d|3[01])(?P<s>{_FRA})(?P<m>0?[1-9]|1[0-2])(?P<z>(?P=s))(?P<a>(?:19|20)\d\d|\d\d)(?!\d)")),
    ("mese", re.compile(rf"(?i)(?<!\w)(?P<n>{_NOME_MESE})(?P<p>\.)?(?P<s>[-_ ])(?P<a>(?:19|20)\d\d)(?!\d)")),
    ("anno_mese", re.compile(rf"(?<!\d)(?P<a>(?:19|20)\d\d)(?P<s>[-_. ])(?P<m>0[1-9]|1[0-2])(?!\d)")),
)
_V = "\"«“”„‟`‘’'"
_TRA = rf"(?:[{_V}])(?P<{{}}>[^{_V}\n]{{{{2,120}}}})(?:[»{_V}])"
_DIVENTA = (r"(?:(?:deve|devono|dovrebbe|dovr[aà]|dev'essere|vorrei che)\s+(?:diventar?e?|chiamarsi|essere|diventasse)|diventa(?:no|sse|r[aà])?|diventi(?:no)?|diventer[àa]|(?:si\s+)?(?:deve\s+chiamare|chiami|chiama)|"
            r"becomes?|turns?\s+into|(?:should|must|has to)\s+(?:become|be(?:\s+(?:called|named|renamed(?:\s+to)?))?)|(?:soll|muss|wird)(?:\s+zu)?|(?:doit\s+)?(?:devenir|devient)|(?:debe|deber[ií]a|deve|tiene que)\s+(?:ser|quedar|ficar|virar|llamarse|chamar-se)|"
            r"→|->|=>|⇒|in|a|to|zu|en|em|par)")
_ESEMPIO = re.compile(rf"(?i){_TRA.format('a')}\s*+(?:,\s*+)?{_DIVENTA}\s*+(?::\s*+)?{_TRA.format('b')}(?:\s*+(?:zu\s++)?(?:werden|heißen|heissen))?")
_COL_PUNTO = re.compile(rf"(?i)(?<![\w/\\])(?P<a>[^\s,;:«»\"“”]{{1,80}}\.[a-z]\w{{1,4}})\s+{_DIVENTA}\s+(?P<b>[^\n,;:«»\"“”]{{1,80}}?\.[a-z]\w{{1,4}})(?!\w)")
_FINALE = re.compile(r"\.[A-Za-z]\w{1,4}$")
_COME_L_ESEMPIO = re.compile(r"(?i)^\W*(?:come (?:nel)?l[' ]?esempio|esempio|as in the example|example)\W*$")


def _mese(nome: str) -> int:
    return _MESI.get(nome.lower(), 0)


def _data(testo: str):
    """(dove comincia, dove finisce, (anno, mese, giorno), come e' scritta) dell'unica data in quel testo; None = nessuna, o piu' d'una."""
    trovate, resto = [], testo
    for come, forma in _DATE:
        for m in forma.finditer(resto):
            d = m.groupdict()
            anno = int(d["a"]) + (2000 if len(d["a"]) == 2 else 0)
            trovate.append((m.start(), m.end(), (anno, _mese(d["n"]) if d.get("n") else int(d["m"]), int(d["g"]) if d.get("g") else 0), (come, {**d, "testo": m[0]})))
        resto = forma.sub(lambda m: "\0" * len(m[0]), resto)
    return trovate[0] if len(trovate) == 1 else None


def _scrivi(data: tuple[int, int, int], modo: tuple) -> str:
    """Quella data scritta come nell'esempio. "" = le manca il giorno."""
    (anno, mese, giorno), (come, d) = data, modo
    if come in ("iso", "parole", "inglese", "giorno") and not giorno:
        return ""
    due = lambda n, com_era: f"{n:02d}" if len(str(com_era or "")) == 2 and (str(com_era).startswith("0") or come == "iso") else str(n)  # noqa: E731
    nome = ""
    if d.get("n"):
        n = _mese(d["n"])
        for tutti in _TUTTI_I_NOMI:   # la stessa lingua, lungo o corto come l'ha scritto lui
            if d["n"].lower() in tutti and n == tutti.index(d["n"].lower()) + 1:
                nome = tutti[mese - 1]
                break
        if not nome:
            return ""
        nome = nome.upper() if d["n"].isupper() else nome.capitalize() if d["n"][0].isupper() else nome
        nome += d.get("p") or ""
    a = str(anno) if len(d["a"]) == 4 else f"{anno % 100:02d}"
    if come == "iso":
        return f"{anno:04d}{d['s']}{mese:02d}{d['z']}{giorno:02d}"
    if come == "anno_mese":
        return f"{anno:04d}{d['s']}{mese:02d}"
    if come == "giorno":
        return f"{due(giorno, d['g'])}{d['s']}{due(mese, d['m'])}{d['z']}{a}"
    if come == "mese":
        return f"{nome}{d['s']}{a}"
    if come == "inglese":
        return f"{nome}{d['s']}{due(giorno, d['g'])}{d['z']}{a}"
    return f"{due(giorno, d['g'])}{d.get('o') or ''}{d['s']}{nome}{d['z']}{a}"


_TUTTI_I_NOMI = [x.split() for x in (
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "gen feb mar apr mag giu lug ago set ott nov dic", "january february march april may june july august september october november december",
    "jan feb mar apr may jun jul aug sep oct nov dec", "januar februar märz april mai juni juli august september oktober november dezember", "jan feb mär apr mai jun jul aug sep okt nov dez",
    "janvier février mars avril mai juin juillet août septembre octobre novembre décembre", "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "ene feb mar abr may jun jul ago sep oct nov dic",
    "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro")]
_PULISCI = re.compile(r"^[\s\-_.,;–—]+|[\s\-_.,;–—]+$")
_COME = (lambda t: t, str.lower, str.capitalize, str.upper, str.title, lambda t: t.replace("_", " "), lambda t: t.replace(" ", "_"), lambda t: t.replace(" ", "-"), lambda t: t.replace("-", " "),
         lambda t: t.lower().replace(" ", "_"), lambda t: t.lower().replace(" ", "-"), lambda t: t.replace("_", " ").capitalize(), lambda t: t.replace(" ", ""))


def _senza(nome: str, data) -> str:
    """Il nome senza la data: «verbale straordinario»."""
    prima, dopo = _PULISCI.sub("", nome[:data[0]]), _PULISCI.sub("", nome[data[1]:])
    prima = re.sub(r"(?i)\s+(?:del|dell'|di|al|the|of|vom|du|de|do)$", "", prima) if dopo or prima else prima
    legame = "_" if "_" in nome and " " not in nome else " "
    return legame.join(x for x in (prima, dopo) if x)


def _gambo(nome: str) -> str:
    return _FINALE.sub("", nome.strip())


def esempio(chiesto) -> tuple[str, str] | None:
    """(nome vecchio, nome nuovo), come li ha scritti l'utente."""
    testo = str(chiesto or "")[:6000]
    for forma in (_ESEMPIO, _COL_PUNTO):
        for m in forma.finditer(testo):
            a, b = " ".join(m["a"].split()), " ".join(m["b"].split())
            if a.lower() != b.lower() and not re.search(r"[\\/:*?\"<>|]", a + b):
                return a, b
    return None


def regola(prima: str, dopo: str):
    """Una funzione che dal nome di un file (senza .pdf) fa quello nuovo, o None: non e' un caso di questa regola. None al posto della funzione = l'esempio non basta per capirla."""
    a, b = _gambo(prima), _gambo(dopo)
    qui, li = _data(a), _data(b)
    if qui and li and qui[2][:2] == li[2][:2] and li[2][2] in (0, qui[2][2]):
        resto, senza = _senza(a, qui), b[:li[0]] + "\0" + b[li[1]:]
        for come in _COME if resto else ():
            pezzo = come(resto)
            if pezzo and pezzo in senza:
                modello = senza.replace(pezzo, "\1", 1)
                if any(p in _parole(modello) for p in _parole(resto)):
                    continue

                def fai(nome: str, come=come, modello=modello, modo=li[3]):
                    data = _data(nome)
                    detta = _scrivi(data[2], modo) if data else ""
                    suo = _senza(nome, data) if data else ""
                    return modello.replace("\1", come(suo)).replace("\0", detta) if detta and suo else None
                if fai(a) == b:
                    return fai
        return None
    if qui or li:
        return None
    for come in _COME:   # delle parole davanti o in fondo, o un altro modo di scrivere le stesse
        pezzo = come(a)
        if pezzo == b and come is not _COME[0]:
            return lambda nome, come=come: come(nome)
        if len(pezzo) >= 3 and pezzo in b and not any(p in _parole(b.replace(pezzo, "", 1)) for p in _parole(a)) and not re.search(r"\d", b.replace(pezzo, "", 1)):
            davanti, dietro = b.split(pezzo, 1)
            return lambda nome, come=come, d=davanti, f=dietro: d + come(nome) + f
    return None


def _parole(testo: str) -> list[str]:
    return [p for p in re.findall(r"[^\W\d_]{3,}", testo.lower())]


def nuovo(fai, nome: str) -> str:
    """Il nome nuovo di quel file, col suo .pdf. "" = la regola non lo riguarda, o si chiama gia' cosi'."""
    finale = (m[0] if (m := _FINALE.search(nome)) else "")
    fatto = fai(nome[:len(nome) - len(finale)] if finale else nome)
    return "" if not fatto or fatto == nome[:len(nome) - len(finale)] else fatto + finale


_POSTO_NOTO = re.compile(r"(?:Desktop|Documenti|Download|Immagini|Musica|Video)(?:/[^\n]*)?$")


_TROVATI = re.compile(r"(?:[^\n:]{1,40}: )?Trovati \d+ con «[^\n]{0,300}:\n")


# Il Desktop con dentro una cartella sola: il PC fa vedere subito anche quella («Dentro c'e': Desktop/Università (…)»), e i file stanno li', non sul Desktop. Le chiamate gia' pronte dicevano
# «cartella»: «Desktop», non ne riusciva nemmeno una, e i ventuno file li divideva l'AI da sola, sbagliando (26/12/2026, con un'AI vera).
_LI_DENTRO = re.compile(r"(?m)^Dentro c'e': (?=[^\n]{1,300} \([^\n]{1,600}\): )")
_UN_FILE = re.compile(r"(?m)^- [^\n]{1,300}? — ")


def quella_dentro(testo) -> str:
    """L'elenco della cartella che c'e' dentro, se fuori non c'era nessun file; se no lo stesso testo."""
    t = str(testo or "")
    m = _LI_DENTRO.search(t)
    return t[m.end():] if m and not _UN_FILE.search(t[:m.start()]) else t


def nell_elenco(testo: str) -> tuple[str, list[str]]:
    """(la cartella, i suoi file) dell'elenco che da' il PC. Anche di quello che ha cercato, se sta tutto in una cartella sola: con «cerca» l'AI leggeva i verbali uno per uno (25/12/2026)."""
    testo = quella_dentro(testo)
    if _TROVATI.match(str(testo or "")):
        file = re.findall(r"(?m)^- ([^\n]+?) — ", str(testo))
        posti = {f.replace("\\", "/").rpartition("/")[0] for f in file}
        return (posti.pop(), [re.split(r"[\\/]", f)[-1] for f in file]) if len(posti) == 1 and "\n… altri " not in testo else ("", [])
    dove = re.match(r"(?:[^\n:]{1,40}: )?([^\n]+?) \(([^\n()]*(?:\([^\n()]*\)[^\n()]*)*)\): ", str(testo or ""))
    if dove and not _POSTO_NOTO.match(dove[1]) and re.search(r"[\\/]", dove[2]):   # le barre rovesciate, ricopiate da un'AI in una chiamata, si perdono
        return dove[2].replace("\\", "/"), re.findall(r"(?m)^- ([^\n]+?) — ", str(testo or ""))
    return (dove[1] if dove else ""), re.findall(r"(?m)^- ([^\n]+?) — ", str(testo or ""))


def pronta(chiesto, testo_elenco: str) -> str:
    """Sotto l'elenco della cartella: la chiamata che rinomina tutti i file come nell'esempio dell'utente."""
    detto = esempio(chiesto)
    fai = detto and regola(*detto)
    cartella, file = nell_elenco(testo_elenco)
    if not fai or not cartella or not (quali := [n for n in file if nuovo(fai, n)]):
        return ""
    return (f"\nI NOMI NUOVI li fa l'app, come nell'esempio dell'utente («{detto[0]}» → «{detto[1]}»): {len(quali)} file, per esempio «{quali[-1]}» → «{nuovo(fai, quali[-1])}»; gli altri {len(file) - len(quali)} non c'entrano e restano "
            "come sono. Una chiamata sola: pc_file_cambia " + json.dumps({"azione": "rinomina", "cartella": cartella, "nomi": ["come nell'esempio"]}, ensure_ascii=False)) if len(quali) > 1 else ""


# «i file», «quelli senza data», «tutte»: l'esempio vale per tutti, non solo per il file che nomina
_TANTI = re.compile(r"(?i)\b(?:tutt[ie]|quell[ie]|altr[ie]|ognun[oa]|ogni|ciascun[oa]|così via|cosi via|eccetera|ecc|(?:i|gli|le|dei|delle|ai|alle)\s+(?:loro\s+)?(?:file|nomi|foto|immagini|documenti|pdf|scansioni|fatture|bollette|verbali|"
                    r"ricevute|video|canzoni)|all|every|each|others?|(?:the|these|those|my)\s+(?:files|names|photos|documents|pictures)|alle|jede[rsnm]?|(?:die|meine)\s+(?:dateien|namen|fotos)|tous|toutes|chaque|les\s+(?:fichiers|noms|photos)|"
                    r"todos|todas|cada|los\s+(?:archivos|nombres)|las\s+fotos|os\s+(?:arquivos|ficheiros|nomes))\b")


def per_tanti(chiesto) -> bool:
    """L'utente parla di piu' file, e l'esempio e' uno di loro."""
    testo = str(chiesto or "")[:6000]
    for x in esempio(testo) or ():
        testo = testo.replace(x, " ")
    return bool(_TANTI.search(testo))


def cartella(a: dict) -> str:
    """Dove stanno i file della chiamata: la cartella detta, o quella scritta davanti al nome."""
    if a.get("cartella"):
        return str(a["cartella"])
    file = a.get("file")
    dove = {re.split(r"[\\/](?=[^\\/]*$)", str(f))[0] for f in ([file] if isinstance(file, str) else file or []) if re.search(r"[\\/]", str(f))}
    return dove.pop() if len(dove) == 1 else ""


def li_vuole_tutti(a: dict, chiesto="") -> bool:
    """I file si prendono dall'elenco della cartella: «nomi» dice «come nell'esempio», non c'e' nessun nome, o non dice di quali file; o l'AI ne passa qualcuno e l'utente parlava di tutti
    (verbali-in-fila, 25/12/2026: sedici nomi fatti a mano e sbagliati, poi un file solo, e «continuo uno per uno»)."""
    nomi = a.get("nomi")
    nomi = [nomi] if isinstance(nomi, str) else [str(x) for x in nomi or []]
    return not nomi or len(nomi) == 1 and bool(_COME_L_ESEMPIO.match(nomi[0])) or not a.get("file") or bool(cartella(a)) and per_tanti(chiesto) and bool(regola(*esempio(chiesto)))


def sistema(chiesto, a: dict, elenco: str = "") -> tuple[dict, str]:
    """(la chiamata coi nomi giusti, la riga da aggiungere al risultato). Se l'esempio non basta per capire la regola, o i nomi sono gia' quelli, la chiamata resta com'era."""
    detto = esempio(chiesto)
    fai = detto and regola(*detto)
    file = a.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    detti, qui = file, nell_elenco(elenco)[1]
    if fai and qui and li_vuole_tutti(a, chiesto) and (not file or any(re.search(r"[*?]", f) for f in file) or per_tanti(chiesto)):
        file, a = qui, {**a, "cartella": cartella(a) or a.get("cartella")}
    if not fai or not file or any(re.search(r"[*?]", f) for f in file):
        return a, ""
    coppie = [(f, n) for f in file if (n := nuovo(fai, re.split(r"[\\/]", f)[-1]))]
    if not coppie:
        return a, ""
    fatta = {**{k: v for k, v in a.items() if k != "ordina"}, "file": [f for f, _ in coppie], "nomi": [n for _, n in coppie]}
    altri = f" Li ha cambiati tutti e {len(coppie)}, non solo quelli della tua chiamata: il lavoro dei nomi e' finito, non rifarlo." if detti and file is qui and len(coppie) > len(detti) else ""
    return fatta, f"\n(I nomi nuovi li ha fatti l'app, tutti come nell'esempio dell'utente: «{detto[0]}» → «{detto[1]}».{altri})"


def contro_l_esempio(chiesto, a: dict) -> str:
    """La regola non si capisce dall'esempio, ma proprio il file dell'esempio prenderebbe un altro nome: si dice."""
    detto = esempio(chiesto)
    file, nomi = a.get("file"), a.get("nomi")
    if not detto or not isinstance(file, list) or not isinstance(nomi, list) or len(file) != len(nomi):
        return ""
    for f, n in zip(file, nomi):
        if _gambo(re.split(r"[\\/]", str(f))[-1]).lower() == _gambo(detto[0]).lower() and _gambo(str(n)).lower() != _gambo(detto[1]).lower():
            return f"NON FATTO: l'utente ha dato un esempio, «{detto[0]}» deve diventare «{detto[1]}», e tu gli dai «{str(n)[:120]}». Rifai i nomi di tutti i file seguendo il suo esempio, e rimanda la chiamata."
    return ""
