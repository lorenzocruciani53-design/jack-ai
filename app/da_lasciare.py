"""«I file della tesi lasciali lì, che ci sto lavorando»: quali sono, e non li sposta nessuno (26/12/2026).

Provando con un'AI vera: «i file della tesi lasciali lì fuori», e lei ha fatto una cartella «Thesis» coi due file della tesi. L'app sapeva di dover lasciare solo i file di un tipo («gli zip non toccarli»), quelli col nome fra
virgolette e quelli nominati per intero; «le cose di Marta», «le bollette», «tranne i contratti di Orsini» no. Adesso gli spostamenti sicuri li fa subito l'app: quali non toccare deve saperlo prima.
- cose():    «i file della tesi», «tutto quello che riguarda il mutuo», «le foto di Anna»: una voce per cosa, con le parole che devono esserci nel nome (e il tipo, se l'ha detto);
- e_una():   quel file e' una di quelle? Solo se nel nome ci sono tutte le sue parole, intere: «sintesi.pdf» non e' della «tesi»;
- incerti(): quelli che da sola l'app non sposta: nel nome ce n'e' solo una parte («casa Nocera.pdf», e lui ha detto «la casa al mare»), o la cosa dai nomi non si vede proprio («quelli importanti lasciali lì»);
- solo_qui():  «Tesi» l'utente l'ha nominata solo per dire di lasciare quei file dove sono: non e' una cartella da fare.
Quando non si capisce di che cosa parla non dice niente, e decide l'AI come prima. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import functools
import re

from . import in_ordine
from .quale_riga import liscio

_NON = r"(?:non|mai|senza|don['’]?t|do not|never|not|without|nicht|ohne|ne|sans|no|nunca|sin|n[ãa]o|sem)"
_IN_MEZZO = (r"(?:(?:me|te|ce|mi|ti|ci|si|li|le|lo|la|gli|devi|dovresti|devono|vanno|va|voglio|vorrei|stare|stai|a|bisogna|essere|ancora|assolutamente|proprio|per niente|please|must|should|be|bitte|les|los|las|os|as|deben?|devem?|se)\s{1,3}|l['’])")
_MUOVERE = r"(?:tocc|spost|muov|touch|move|moving|anfass|berühr|verschieb|d[ée]plac|muev|mover|toqu|mex)[a-zà-ÿ]{0,8}"
_NON_TOCCARE = rf"(?<!\w)(?P<non>{_NON}\s{{1,3}}{_IN_MEZZO}{{0,4}}(?P<v>{_MUOVERE}))(?!\w)"
_LASCIA = r"(?<!\w)(?P<lascia>lasci(?:a(?:l[aeio]|te|tel[aeio]|re|rl[aeio]|mel[aeio]|mi)?|o)|leave|lasst?|laisse[rzs]?|laisse[rz]?-(?:les|le|la)|deja[rd]?|deje|d[ée]jal[aeo]s?|deix[ae]r?|deixa-[oa]s?|ignora(?:l[aeio]|re|rl[aeio])?|ignore)(?!\w)"
_LI = r"(?:dov['’]|dove|lì|li(?!\w)|là|qui|qua|fuori|così|cosi|come sono|com['’]|in pace|where|here|there|alone|as (?:is|they|it)|wo(?!\w)|da(?!\w)|où|donde|ah[íi]|aí|onde|ali|como)"
_RESTANO = rf"(?<!\w)(?P<resta>(?:devono|deve|dovrebbero|must|should|sollen|doivent|deben|devem)?\s{{0,3}}(?:restare|rimanere|stare|restano|resta|restino|rimangono|rimane|rimangano|stanno bene|vanno bene|stay|remain|bleiben|bleibt|rester|restent|quedarse|se quedan|ficar|ficam))\s{{1,3}}(?:pure |sempre |tutt[ie] |tranquill[iae] )?{_LI}"
_TRANNE = r"(?:(?<!\w)(?P<tranne>tranne|eccetto|fuorch[ée]|esclus[oiae]|ad eccezione d(?:i|el|ella|elle|ei|egli|ell['’])|(?:(?:ma|per[òo])\s{1,3})?non(?=\s{1,3}quell[ei]\s{1,3}\w)|except(?: for)?|apart from|but not|außer|ausgenommen|sauf|hormis|excepto|exceto|(?<!mettile )(?<!mettili )(?<!mettilo )(?<!mettila )(?<!tienile )(?<!tienili )(?<!lasciale )(?<!lasciali )a parte)|(?:(?<=, )|(?<=tutto )|(?<=tutti )|(?<=tutte ))(?P<salvo>salvo|meno))(?!\w)"
_NO = re.compile(rf"(?i){_NON_TOCCARE}|{_LASCIA}|{_RESTANO}|{_TRANNE}")
_COL_PRONOME = re.compile(r"(?i)(?:l[aeio]|les|los|las)\Z")
_PRONOME_IN_MEZZO = re.compile(r"(?i)\s(?:li|le|lo|la|les|los|las|os|as)\s|\sl['’]")
_SUBITO_DOPO = re.compile(rf"(?i)\s{{0,3}}(?:(?:stare|pure|per (?:ora|adesso|favore|piacere)|assolutamente|please|bitte|solo|invece|però|anche|mai|pas|plus|{_LI}(?:\s(?:è|sono|sta|stanno|era|erano|they are|it is))?(?:\s(?:fuori|dentro|così))?)(?!\w)[\s,]{{0,3}}){{0,3}}")
_FRASI = re.compile(r"[.;!?\n]+(?=\s|$)|:(?=\s)")
_E = re.compile(r"(?i)\s{0,3},?\s{1,3}(?:e|ed|o|né|and|or|nor|und|oder|et|ou|y|ni|nem|ma|però|mentre|but|aber|mais|pero|mas)\s{1,3}|\s{0,3},\s{0,3}")
_UNISCE = re.compile(r"(?i)\s(?:e|ed|o|né|and|or|nor|und|oder|et|ou|y|ni|nem)\s")

_APRONO = frozenset("il lo la i gli le l quello quella quelli quelle tutto tutta tutti tutte ogni cio the my our all any those these every everything anything die der das den dem meine mein alle les mes nos tous toutes ceux los las el mis todo todos todas os as o a meus minhas niente nulla nessun nessuno nothing none ai agli alle alla allo al all aux au dei degli delle della dello del".split())
_GENERICI = frozenset("""file files documento documenti cosa cose roba quello quella quelli quelle tutto tutta tutti tutte ogni cio materiale niente nulla nessun nessuno documents things stuff everything anything nothing dateien dokumente sachen zeug alles fichiers
documents choses affaires tout archivos documentos cosas todo arquivos ficheiros coisas tudo mio mia miei mie nostro nostra nostri nostre suo sua suoi sue loro my our mes nos mis meus minhas meine all any every those these""".split())
_LEGANO = frozenset("""all dall sull nell coll aux au di del dello della dell dei degli delle d da dal dallo dalla dai dagli dalle per al allo alla ai agli alle a ad con col su sul sullo sulla sui sugli sulle in nel nello nella nei negli nelle fra tra of from for about on with to regarding concerning von vom fur uber mit zum
zur de du des pour sur avec concernant para sobre do dos das com riguarda riguardano riguardanti relativo relativi relative relativa parla parlano intestati intestate""".split())
_ARTICOLI = frozenset("il lo la i gli le l un uno una the a an die der das den dem les los las el os as o".split())
_FINISCE = frozenset("""che chi non e' sono ho hai ha abbiamo hanno serve servono mi ti si ci vi ne sta stanno va vanno li la' qui qua fuori dove quando perche finche se cosi come anche pero ma invece mentre sempre ancora adesso ora domani oggi poi gia grazie favore dentro
insieme finora is are where which who that when because if so please yet still now later here there alone sind ist wo dass weil bitte sont est ou qui que parce son estan esta donde porque sao estao onde and and puoi devi devo voglio vorrei sto faccio cioe ossia prima dopo e era erano ce""".split())
# «The thesis files», «die Thesis-Dateien»: la parola qualunque viene dopo
_DIETRO = frozenset("file files documents things stuff papers dateien dokumente sachen".split())
# «I contratti controllali tu»: il verbo non e' del nome. «Natale», «Pasquale» e «Daniela» si'
_CON_LE = re.compile(r"(?:mett|lasc|spost|tien|ten|mand|pag|guard|controll|salv|copi|stamp|rinomin|elimin|cancell|tocc|muov|port|raccogl|divid|separ|sistem|ordin|raggrupp|butt|archivi|chiud|apr|legg|us|prend|ved|invi|sped|confront|compil|firm|corregg|fin|consider|escl?ud|salt|ignor)\w{0,4}(?:l[aeio]|mel[aeio]|tel[aeio])")
# Non sono dei file: «non toccare il nome», «la cartella Erasmus lasciala stare»
_NON_COSE = re.compile(r"(?:nom[ei]|titol[oi]|contenut[oi]|test[oi]|format[oi]|dat[ae]|ordine|rest[oa]|altr[oiae]|cartell[ae]|sottocartell[ae]|folders?|subfolders?|director(?:y|ies)|ordner|unterordner|dossiers?|carpetas?|pastas?|copi[ae]|spazi[oi]?|post[oi]|computer|pc|desktop|scrivania|"
                       r"download|scaricati|gruppo|messaggi\w*|mail|email|numer[oi]|rig[ah]e?|colonn[ae]|celle?|fogli[oa]?|names?|dates?|others?|rest|content|perdere|stare|tempo|soldi)\Z")
# «Quelli senza data»: dal nome non si vede. «verbale 3.docx», o un nome fra virgolette: quelli li sa gia' in_ordine._non_toccare
_NON_SI_VEDE = re.compile(r"(?i)\b(?:senza|without|ohne|sans|sin|sem)\s|[«\"“]|\.[a-z]\w{1,4}(?!\w)")
_PER_ULTIMI = re.compile(r"(?i)\b(?:per ultim[oiae]|alla fine|in fondo|for last|zuletzt|pour la fin|para el final|para o fim)\b")
_CHIEDE = re.compile(r"(?i)\b(?:se|quali|quale|quanti|quante|dimmi|controlla|if|which|how many|whether|tell)\b")
_POI_VANNO = re.compile(r"(?i)\A[\s,:]{0,3}(?:che|quell[ei]|which|those|die|ces|que)?\s{0,3}(?:l[aeio] )?(?:van+o|metti\w*|sposta\w*|voglio|vorrei|devono andare|invece|go|should go|put|gehen|vont|van|v[ãa]o)(?!\w)")


def _voce(pezzo: str, da_capo: bool = False) -> dict | None:
    """«i file della tesi che ho scritto» -> {"parole": ["tesi"], "tipo": set(), "testa": "", "tutta": False}. None = non e' una cosa. da_capo: deve cominciare subito con la cosa."""
    if _NON_SI_VEDE.search(pezzo):
        return None
    pezzetti = [liscio(x).rstrip("'’") for x in re.findall(r"\d+[^\W\d_]{1,2}(?![^\W_])|[^\W\d_]+['’]?|\d+|[^\w\s]", pezzo[:400])]   # «3A» e' una cosa sola
    if da_capo and (not pezzetti or pezzetti[0] not in _APRONO and pezzetti[0] not in _GENERICI and not re.match(r"\s{0,3}(?:[«\"“]|[A-ZÀ-Ý])", pezzo)):
        return None
    inizio = 0 if da_capo else next((i for i, p in enumerate(pezzetti) if p in _APRONO or p in _GENERICI), -1)
    if inizio < 0:
        return None
    parole, specifica, tutta, prima, interi = [], False, True, "", {}
    con_la_maiuscola = {liscio(x) for x in re.findall(r"\b(?:di|da|per|con|of|for|about|from|with|von|für|mit|de|pour|avec|para|com)\s{1,3}([A-ZÀ-Ý][^\W\d_]+)", pezzo[:400])}   # «i documenti di Daniela»: quelli di Daniele no
    for i, p in enumerate(pezzetti[inizio:], inizio):
        if p == "che" and re.match(r"(?:riguard|parl|c entr|concern|centr)", " ".join(pezzetti[i + 1:i + 3])) or p in ("c", "entra", "entrano", "centrano") and not parole:
            prima = "che"
            continue
        if not p.isalnum():
            if p in "«»\"“”'’":
                continue
            tutta = False
            break
        if p in _LEGANO or p in _DIETRO or p in _GENERICI and (not parole or prima in _LEGANO):
            prima = p
            continue
        if p in _ARTICOLI:
            if parole and prima not in _LEGANO:   # «le bollette le pago io»
                tutta = False
                break
            continue
        if p in _FINISCE or in_ordine._ORDINE.fullmatch(p) or _CON_LE.fullmatch(p) and parole:
            tutta = False
            break
        specifica = specifica or not parole and not any(x in _GENERICI for x in pezzetti[inizio:i])
        parole.append(p)
        interi.update({in_ordine._radice(p): p} if p in con_la_maiuscola else {})
        prima = p
        if len(parole) > 5:
            return None
    if not parole or _NON_COSE.match(parole[0]):
        return None
    piene = [p for p in parole if not in_ordine._di_un_tipo(p) and (len(p) > 2 or p[0].isdigit())]
    if not piene and not in_ordine._tipo(parole) or len(piene) == 1 and piene[0].isdigit() and len(piene[0]) != 4:   # «lascia il 2»: il due di che cosa?
        return None
    return {"parole": [p if p[0].isdigit() else in_ordine._radice(p) for p in piene], "tipo": in_ordine._tipo(parole), "testa": parole[0] if specifica else "", "tutta": tutta, "interi": interi, "comincia": pezzetti[inizio] if inizio < len(pezzetti) else ""}


def _eredita(v: dict, da: dict | None) -> dict:
    """«I contratti di Orsini e di Bassetti», «i PDF in Carte tranne quelli di Orsini»: anche il secondo parla di contratti, o di PDF."""
    if not da or v["tipo"]:
        return v
    if da["tipo"]:
        return {**v, "tipo": da["tipo"]}
    return {**v, "testa": da["testa"], "parole": list(dict.fromkeys([in_ordine._radice(da["testa"]), *v["parole"]]))} if da["testa"] else v


_DI_ALTRI = re.compile(r"(?i)\s{0,3}(?:di|del\w{0,2}|dei|degli|dell['’]|of|from|de|du|des|von|vom)(?:\s|(?<=['’]))")


def _prima(testo: str, frase_prima: str, col_pronome: bool) -> list[dict]:
    """Quello di cui parla sta prima: «i contratti e i preventivi lasciali lì», «le bollette le pago io, lasciale lì»."""
    pezzi, unite = _E.split(testo), [bool(_UNISCE.search(m[0])) for m in _E.finditer(testo)]
    i = len(pezzi) - 1
    while i > 0 and not re.search(r"\w", pezzi[i]):
        i -= 1
    if not re.search(r"\w", pezzi[i]):
        if not col_pronome or not frase_prima.strip():
            return []
        pezzi, unite = _E.split(frase_prima), [bool(_UNISCE.search(m[0])) for m in _E.finditer(frase_prima)]
        i = len(pezzi) - 1
    unita = i > 0 and unite[i - 1]
    if in_ordine._DOVE.search(pezzi[i]) or _NO.search(pezzi[i]) or _CHIEDE.search(pezzi[i]) or not (v := unita and _DI_ALTRI.match(pezzi[i]) and _voce("cose " + pezzi[i]) or _voce(pezzi[i])):
        return []
    trovate = [v]
    while i > 0 and unita and not in_ordine._DOVE.search(pezzi[i - 1]) and not _NO.search(pezzi[i - 1]) and (altra := _DI_ALTRI.match(pezzi[i - 1]) and _voce("cose " + pezzi[i - 1]) or _voce(pezzi[i - 1])) and altra["tutta"]:
        trovate.insert(0, altra)
        i -= 1
        unita = i > 0
    return [trovate[0], *(_eredita(x, trovate[0]) if x["comincia"] == "cose" else x for x in trovate[1:])]


def _dopo(testo: str, quelli_di: dict | None) -> list[dict]:
    """Quello di cui parla sta dopo: «non toccare i contratti e i preventivi», «tranne quelli di Orsini»."""
    pezzi, trovate = _E.split(testo[:400]), []
    for n, pezzo in enumerate(pezzi):
        come_prima = n and trovate and (_DI_ALTRI.match(pezzo) or re.match(r"\s{0,3}[A-ZÀ-Ý]", pezzo))   # «quelli di Orsini e Bassetti», «di Orsini e di Bassetti»
        if in_ordine._DOVE.search(pezzo) or not (v := _voce("cose " + pezzo) if come_prima else _voce(pezzo, da_capo=True)) or n and not v["tutta"]:
            break
        trovate.append(_eredita(v, trovate[0]) if trovate and v["comincia"] == "cose" else _eredita(v, quelli_di) if re.match(r"quell|those|ceux|celles|die|los|las|os|as", v["comincia"]) and not v["testa"] else v)
        if not v["tutta"]:
            break
    return trovate


@functools.lru_cache(maxsize=32)
def _cose(testo: str) -> tuple[dict, ...]:
    fuori, prima = [], ""
    for frase in _FRASI.split(testo)[:120]:
        segni, da = [*_NO.finditer(frase)][:12], 0
        for n, m in enumerate(segni):
            fino = segni[n + 1].start() if n + 1 < len(segni) else len(frase)
            davanti, dietro = frase[da:m.start()], frase[m.end():fino]
            gesto = m["v"] or m["lascia"] or ""
            col_pronome = bool(_COL_PRONOME.search(gesto)) and not re.fullmatch(r"(?i)muovile?|toccale?", gesto) or bool(m["non"] and _PRONOME_IN_MEZZO.search(m["non"]))
            if m["lascia"] and re.search(rf"(?i)(?<!\w){_NON}\s{{1,3}}(?:\w{{2,4}}\s)?\Z", davanti) or _PER_ULTIMI.search(dietro[:60]):   # «non lasciarle sul desktop», «lascia per ultimi»
                da = m.end()
                continue
            subito = _SUBITO_DOPO.match(dietro)
            seguito = dietro[subito.end():] if subito else dietro
            if m["lascia"] and liscio(gesto) == "lasciami" and not (subito and subito.end() > 1):   # «lasciami un foglio con…»
                da = m.end()
                continue
            if m["tranne"] or m["salvo"]:
                pezzi = [p for p in _E.split(davanti) if re.search(r"\w", p)]
                voci = _dopo(seguito, _voce(pezzi[-1]) if pezzi and len(in_ordine._DOVE.findall(davanti)) < 2 else None)   # «le foto in Foto e i video in Video, salvo quelli di Anna»: ne' foto ne' video
                if voci and (x := re.search(r"[,:]|\sche\s", seguito)) and _POI_VANNO.match(seguito[x.start():]) and in_ordine._DOVE.search(seguito[x.start():]):   # «tranne le fatture, che vanno in Fatture»
                    voci = []
            elif m["resta"]:
                voci = [] if _CHIEDE.search(davanti) else _prima(davanti, "", False) or _dopo(seguito, None)
            elif col_pronome:
                voci = _prima(davanti, prima, True) or _dopo(seguito, None)
            else:   # «non toccare la cartella Vecchi», «senza toccare i nomi»: dice gia' che cosa, e quello che viene prima non c'entra
                voci = _dopo(seguito, None) or ([] if re.match(r"\s{0,3}[^\W_]", seguito) and liscio(re.match(r"\s{0,3}([^\W\d_]*)", seguito)[1]) in _APRONO else _prima(davanti, "", False))
            fuori += voci
            da = m.end()
        prima = frase
    return tuple(fuori[:40])


def cose(chiesto) -> list[dict]:
    """Quello che non vuole toccato. Una cosa che nomina anche per metterla da qualche parte non e' da lasciare: «tranne le fatture: quelle in Fatture»."""
    testo = str(chiesto or "")[:6000]
    if not _NO.search(testo):
        return []
    da_mettere = [(set(r["parole"]), r["tipo"]) for r in in_ordine.regole(testo) if not r["resto"]]
    return [v for v in _cose(testo) if (v["parole"] or v["tipo"]) and not any(v["parole"] and set(v["parole"]) == p and not v["tipo"] ^ t for p, t in da_mettere)]


def _pezzi(nome: str) -> tuple[str, str, list[str]]:
    senza, _punto, est = nome.rpartition(".")
    intero = liscio(senza or nome)
    return intero, est.lower(), re.findall(r"[^\W\d_]+", intero)


def _quante(v: dict, intero: str, pezzi: list[str]) -> int:
    from . import passa_davanti   # solo qui: si appoggia a in_ordine, come questo
    return sum(bool(re.search(rf"(?<![^\W_]){p}(?![^\W_])", intero)) if p[0].isdigit() else v["interi"][p] in pezzi if p in v["interi"] else passa_davanti._c_e(pezzi, intero, p) for p in v["parole"])


def e_una(voci: list[dict], nome: str) -> bool:
    if not voci:
        return False
    intero, est, pezzi = _pezzi(nome)
    return any((not v["tipo"] or est in v["tipo"]) and _quante(v, intero, pezzi) == len(v["parole"]) for v in voci)


def forse(voci: list[dict], nome: str) -> bool:
    """Ce n'e' una parte: «casa Nocera.pdf», e ha detto «i documenti della casa al mare»."""
    if not voci or e_una(voci, nome):
        return False
    intero, est, pezzi = _pezzi(nome)
    return any(v["parole"] and (not v["tipo"] or est in v["tipo"]) and (_quante(v, intero, pezzi) or any(not p[0].isdigit() and in_ordine._ha(pezzi, intero, p) for p in v["parole"])) for v in voci)


def incerti(voci: list[dict], file) -> set[str]:
    fuori = {f for f in file if forse(voci, f)}
    for v in voci:
        if v["parole"] and not any(e_una([v], f) or forse([v], f) for f in file):   # «i file della tesi», e si chiamano «capitolo 1.docx»: qualunque di questi puo' essere della tesi
            fuori |= {f for f in file if not v["tipo"] or f.rpartition(".")[2].lower() in v["tipo"]}
    return fuori


_LO_SCEGLIE_LUI = re.compile(r"(?i)\b(?:come vuoi|come preferisci|scegli tu|decidi tu|fai tu|vedi tu|a tua scelta|di testa tua|you (?:choose|decide)|as you like|wie du willst|comme tu veux|como quieras|como quiseres)\b")


def in_piu(chiesto, nome: str) -> str:
    """Una cartella che non serve: «Tesi», e quei file li voleva lasciare lì; o «Varie», e le cartelle che voleva le ha dette tutte lui. "" = va bene, o non si sa."""
    testo = str(chiesto or "")[:6000]
    from . import cose_insieme, in_quale_cartella   # solo qui: si appoggiano a questo
    li = {liscio(p) for p in in_ordine.posti(testo)}
    volute = [n for n in in_quale_cartella._dette(testo, "") if liscio(n) not in li]
    if solo_qui(testo, nome):
        return (f"NON FATTO: una cartella «{nome}» l'utente non l'ha chiesta, quei file li vuole lasciare dove sono. " + (f"Le cartelle che ha chiesto sono {', '.join(volute)}: si creano da sole con «sposta» e «in»." if volute else ""))
    sue = [in_ordine._radice(p) for p in in_ordine._parole(nome)]
    if len(volute) < 2 or not sue or not in_quale_cartella.vuole(testo) or _LO_SCEGLIE_LUI.search(testo) or in_quale_cartella._CARTELLE_PER.search(in_quale_cartella.vuole_fare._piatta(testo)) and not cose_insieme.solo_queste(testo):
        return ""
    detto = liscio(testo)
    return "" if any(p[:max(4, len(p) - 1)] in detto for p in sue) else (f"NON FATTO: una cartella «{nome}» l'utente non l'ha chiesta. Quelle che ha chiesto sono {', '.join(volute)}, e si creano da sole con «sposta» e «in». "
                                                                            "Quello che non va in nessuna di queste resta dov'e', e alla fine dillo.")


def solo_qui(chiesto, nome: str) -> bool:
    """La cartella «Tesi», e di tesi l'utente ha parlato solo per dire di lasciarla dov'e'."""
    sue = {in_ordine._radice(p) for p in in_ordine._parole(nome)}
    voci = [v for v in cose(chiesto) if v["parole"] and sue and sue <= set(v["parole"])]
    if not voci:
        return False
    detto = [in_ordine._radice(p) for p in re.findall(r"[^\W\d_]{3,}", liscio(str(chiesto or "")[:6000]))]
    return all(detto.count(p) <= sum(v["parole"].count(p) for v in voci) for p in sue)
