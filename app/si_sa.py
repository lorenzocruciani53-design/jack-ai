"""Le cose che si sanno e non cambiano: «quanti zeri ha un miliardo?», «chi ha scritto i Promessi sposi?», «quando è nato Garibaldi?», «che verso fa il cavallo?» (1/1/2027).

I fatti stanno in si_sa.txt, le opere in opere.txt, le date delle persone in persone.json (Wikidata, CC0). Di una domanda si guardano le parole che contano, senza finali: devono essere TUTTE e SOLE
quelle di una domanda dell'elenco, cosi' «l'Everest e' piu' alto del K2?» non riceve l'altezza dell'Everest. Record, cariche, prezzi e numeri di oggi non ci stanno: li cerca l'AI."""
from __future__ import annotations

import json
import pathlib
import re
from datetime import datetime
from functools import lru_cache

_QUI = pathlib.Path(__file__).parent
# Parole che non cambiano la domanda. «Non», «senza», «piu'», «prima» ci restano: la cambiano.
_VUOTE = frozenset("""deve dovrebbe devono il lo la i gli le l un uno una di del dello della dell dei degli delle d a al allo alla all ai agli alle da dal dallo dalla dall dai dagli dalle in nel nello nella nell nei negli nelle su sul sullo sulla sull per con tra fra
e' e si ci c ne che mi sai dire dimmi sapere vorrei jack ciao scusa senti ma allora ha hanno ho abbiamo avuto sono era erano fu furono qual quale essere fatto fa ecco ehi hey me lo te puoi dirmi sapresti esattamente circa piu_o_meno un' po""".split()) - {"fa"}
_UGUALI = (
    (r"\b(è|sono|era|erano|fu) stat[oaie]\b", r"\1"),   # «lo stato piu' grande» e' un'altra cosa
    # lo stesso modo di chiedere, detto in un altro modo
    (r"\b(?:in )?(?:che|quale) anno\b|\bin che (?:data|giorno|mese)\b|\bche (?:giorno|data)\b|\b(?:qual è )?la data (?:di|del|della|dell')|\bin quale data\b", "quando "),
    (r"\bquanto (?:è|sono) alt[oaie]\b|\bquant[oi] metri (?:è|sono) alt[oa]\b|\bquanto misura in altezza\b|\baltezza\b|\ba quanto arriva\b", "altezza "),
    (r"\bquanto pesa(?:no)?\b|\bquanti grammi pesa\b|\bche peso ha\b|\bpeso\b", "peso "),
    (r"\bquanti anni vive\b|\bquanto (?:vive|campa|può vivere)\b|\bvita media\b|\bquanto tempo vive\b|\bquanti anni (?:campa|può vivere)\b", "vive "),
    (r"\bquant[oi] (?:tempo |anni |mesi |ore |minuti |giorni )?(?:dura|durano|durò|è durata)\b|\bdurata\b", "dura "),
    (r"\bquanto (?:è|sono) (?:lung[oa]|lunghe)\b|\blunghezza\b", "lunghezza "),
    (r"\ba (?:che|quale|quanti gradi|quanta) temperatura\b|\ba quanti gradi\b|\bpunto di (?=fusione|ebollizione)", "temperatura "),
    (r"\bquanto dista(?:no)?\b|\bdistanza\b|\bquanto è (?:lontan|distant)[oae]\b", "distanza "),
    (r"\bnumero (?:delle |dei |degli |di )\b", "quanti "),
)


def _radici(t: str) -> frozenset:
    t = re.sub(r"(?i)\be mezz([oa])\b", r"emezz\1", t)   # «un chilo e mezzo» non è «mezzo chilo»
    t = t.lower().replace("’", "'")
    for cerca, metti in _UGUALI:
        t = re.sub(cerca, metti, t)
    t = t.translate(str.maketrans("àèéìòùëöü", "aeeioueou"))
    fuori = set()
    for p in re.findall(r"[a-z0-9]+(?:[.,]\d+)?", t):
        if p in _VUOTE:
            continue
        fuori.add(re.sub(r"(?:h?[aeio])$", "", p) if len(p) > 3 and not p[0].isdigit() else p)
    return frozenset(fuori)


_VERSI = {"cavallo": "nitrisce", "asino": "raglia", "mucca": "muggisce", "toro": "muggisce", "pecora": "bela", "capra": "bela", "maiale": "grugnisce", "cinghiale": "grugnisce", "cane": "abbaia", "gatto": "miagola", "gallina": "chioccia, o fa coccodè", "gallo": "canta: chicchirichì", "lupo": "ulula", "leone": "ruggisce", "tigre": "ruggisce",
          "elefante": "barrisce", "rana": "gracida", "oca": "starnazza", "anatra": "starnazza: qua qua", "tacchino": "gloglotta", "corvo": "gracchia", "cornacchia": "gracchia", "colomba": "tuba", "piccione": "tuba", "tortora": "tuba", "serpente": "sibila", "topo": "squittisce", "cicala": "frinisce", "grillo": "frinisce, o canta: cri cri", "ape": "ronza", "mosca": "ronza",
          "pulcino": "pigola", "passero": "cinguetta", "canarino": "cinguetta", "volpe": "guaisce", "orso": "bramisce", "cervo": "bramisce", "merlo": "fischia", "usignolo": "gorgheggia"}
_CUCCIOLI = {"mucca": "il **vitello**", "cavallo": "il **puledro**", "cavalla": "il **puledro**", "pecora": "l'**agnello**", "capra": "il **capretto**", "maiale": "il **maialino**, o porcellino", "gallina": "il **pulcino**", "coniglio": "il **coniglietto**", "cervo": "il **cerbiatto**", "leone": "il **leoncino**", "lupo": "il **lupacchiotto**, o lupetto",
             "orso": "l'**orsacchiotto**", "rana": "il **girino**", "rospo": "il **girino**", "cinghiale": "il **cinghialetto**", "lepre": "il **leprotto**", "aquila": "l'**aquilotto**", "oca": "il **papero**", "anatra": "l'**anatroccolo**", "asino": "l'**asinello**, o puledro d'asino", "volpe": "il **volpacchiotto**", "balena": "il **balenottero**", "cane": "il **cucciolo**, o cagnolino", "gatto": "il **gattino**", "elefante": "l'**elefantino**"}
_FEMMINE = {"cinghiale": "La **scrofa**, o la femmina del cinghiale", "maiale": "La **scrofa**", "cavallo": "La **cavalla**, o giumenta", "toro": "La **mucca**, o vacca", "montone": "La **pecora**", "ariete": "La **pecora**", "gallo": "La **gallina**", "leone": "La **leonessa**", "cane": "La **cagna**", "elefante": "L'**elefantessa**", "caprone": "La **capra**", "cervo": "La **cerva**",
            "fagiano": "La **fagiana**", "pavone": "La **pavonessa**", "lupo": "La **lupa**", "orso": "L'**orsa**", "gatto": "La **gatta**", "asino": "L'**asina**", "tacchino": "La **tacchina**", "piccione": "La **femmina del piccione**: una parola apposta non c'è"}
_BANDIERE = {"francia": "**blu, bianco e rosso**, a strisce verticali", "italia": "**verde, bianco e rosso**, a strisce verticali", "germania": "**nero, rosso e oro**, a strisce orizzontali", "spagna": "**rosso, giallo e rosso**, a strisce orizzontali, con lo stemma", "irlanda": "**verde, bianco e arancione**, a strisce verticali", "belgio": "**nero, giallo e rosso**, a strisce verticali",
             "olanda": "**rosso, bianco e blu**, a strisce orizzontali", "paesi bassi": "**rosso, bianco e blu**, a strisce orizzontali", "giappone": "**un cerchio rosso su fondo bianco**", "svizzera": "**una croce bianca su fondo rosso**", "polonia": "**bianco sopra e rosso sotto**", "ucraina": "**azzurro sopra e giallo sotto**", "romania": "**blu, giallo e rosso**, a strisce verticali", "austria": "**rosso, bianco e rosso**, a strisce orizzontali",
             "svezia": "**una croce gialla su fondo azzurro**", "norvegia": "**una croce blu bordata di bianco su fondo rosso**", "danimarca": "**una croce bianca su fondo rosso**", "finlandia": "**una croce blu su fondo bianco**", "portogallo": "**verde e rosso**, con lo stemma fra i due colori", "russia": "**bianco, blu e rosso**, a strisce orizzontali", "ungheria": "**rosso, bianco e verde**, a strisce orizzontali", "bulgaria": "**bianco, verde e rosso**, a strisce orizzontali",
             "cina": "**rosso con cinque stelle gialle**", "turchia": "**rosso con una mezzaluna e una stella bianche**", "albania": "**rosso con un'aquila nera a due teste**", "canada": "**rosso e bianco, con una foglia d'acero rossa**", "nigeria": "**verde, bianco e verde**, a strisce verticali", "argentina": "**celeste, bianco e celeste**, a strisce orizzontali, con un sole al centro"}


@lru_cache(maxsize=1)
def _sapute() -> dict[frozenset, str]:
    fuori: dict[frozenset, str] = {}
    for riga in (_QUI / "si_sa.txt").read_text(encoding="utf-8").splitlines():
        if riga.startswith("#") or " => " not in riga:
            continue
        domande, detto = riga.split(" => ", 1)
        for d in domande.split(" | "):
            fuori.setdefault(_radici(d), detto)
    return fuori


@lru_cache(maxsize=1)
def _opere() -> dict[tuple[str, frozenset], str]:
    fuori, modo = {}, ""
    for riga in (_QUI / "opere.txt").read_text(encoding="utf-8").splitlines():
        if riga.startswith("> "):
            modo = riga[2:]
        elif " = " in riga and not riga.startswith("#"):
            titoli, chi = riga.split(" = ", 1)
            for x in titoli.split(" | "):
                fuori[modo, _radici(x)] = chi
    return fuori


def _nome(x: str) -> frozenset:
    return _radici(re.sub(r"(?i) i$", " primo", x.strip()))   # «Umberto I» non e' «Umberto», che puo' essere lo zio


@lru_cache(maxsize=1)
def _persone() -> dict[frozenset, dict]:
    fuori = {}
    for p in json.loads((_QUI / "persone.json").read_text(encoding="utf-8"))["persone"]:
        for nome in (p["nome"], *p["anche"]) if p["nome"] != "Augusto" else p["anche"]:
            fuori[_nome(nome)] = p
    return fuori


_SCRITTO = re.compile(r"chi (?:ha scritto|scrisse|è l'autore di|è l'autore del(?:la|lo|l')?|è l'autore dei|è l'autore de)|(?:autore|scrittore|autrice) (?:di|del(?:la|lo|l')?|dei|degli|delle|de)|di chi (?:è|sono)|chi ha fatto|chi ha dipinto|chi dipinse|chi ha scolpito|chi ha composto|chi compose|chi ha costruito|chi ha progettato")
_INVENTATO = re.compile(r"chi (?:ha inventato|inventò|ha scoperto|scoprì|ha creato|è l'inventore (?:di|del(?:la|lo|l')?|dei|delle))|(?:l')?inventore (?:di|del(?:la|lo|l')?|dei|delle)|chi fu l'inventore del(?:la|lo|l')?")
_GENERE = r"(?:il libro |il romanzo |la poesia |la canzone |l'opera |il quadro |la statua |il dipinto |l'affresco |la commedia |la favola |l'aria )?"


def _autore(t: str) -> str:
    if (m := _INVENTATO.match(t)) and (chi := _opere().get(("L'ha inventato", _radici(t[m.end():])))):
        return chi + "."
    if m := _SCRITTO.match(t):
        resto = _radici(re.sub(rf"^ ?(?:il |lo |la |i |gli |le |l')?{_GENERE}", " ", t[m.end():], count=1))
        prima = ("L'ha fatto", "L'ha scritto", "L'ha composta") if re.search(r"dipin|scolp|costru|progett", m[0]) else ("L'ha composta", "L'ha scritto", "L'ha fatto") if "compo" in m[0] else ("L'ha scritto", "L'ha fatto", "L'ha composta")
        for modo in prima:
            if chi := _opere().get((modo, resto)):
                nome, _, nota = chi.partition("; ")
                chi, _, poi = nome.partition(", ")
                return f"**{chi}**{', ' + poi if poi else ''}." + (f" {nota[0].upper()}{nota[1:]}." if nota else "")
    return ""


_VITA = re.compile(r"(?:(?:quando|in che anno|in quale anno|che giorno|in che data|dove e quando) (?:è |e' |era )?(nat[oa]|nacque|mort[oa]|morì|scompars[oa])|(?:data|anno) di (nascita|morte) (?:di|del|della|dell')|(a quanti anni) (?:è mort[oa]|morì)|(quando (?:è )?vissut[oa]|quando visse|in che (?:secolo|anni|periodo) (?:è vissut[oa]|visse|viveva))) ?(.{3,40})")


def _vita(t: str) -> str:
    if not (m := _VITA.fullmatch(t)) or not (p := _persone().get(_nome(m[5]))):
        return ""
    nome, nato, morto = p["nome"], p["nato"], p["morto"]
    def il(d: str) -> str:
        if re.fullmatch(r"\d+(?: [ad]\.C\.)?", d):
            return f"nel **{d}**"
        return f"{'' if not d[0].isdigit() else "l'" if re.match(r'(?:8|11) ', d) else 'il '}**{d}**"
    o = "a" if p["lei"] else "o"
    if m[3]:
        return f"{nome} è mort{o} a **{p['anni']} anni**: era nat{o} {il(nato).replace('**', '')} ed è mort{o} {il(morto).replace('**', '')}." if p.get("anni") and nato and morto else ""
    if m[4]:
        return f"{nome} è nat{o} {il(nato)} ed è mort{o} {il(morto)}." if nato and morto else ""
    if (m[1] or m[2]).startswith(("nat", "nac", "nas")):
        return f"{nome} è nat{o} {il(nato)}" + (f", a {p['dove']}" if p.get("dove") and "dove" in t else "") + "." if nato and "dove" not in t else ""
    return f"{nome} è mort{o} {il(morto)}." if morto and "dove" not in t else ""


def _animali(t: str) -> str:
    a = r"(?:il |lo |la |l'|una? |un'|i |gli |le )?([a-zà-ù]{3,10})"
    if m := re.fullmatch(rf"(?:qual è |come si chiama |che |come fa )?(?:il )?verso (?:del(?:la|lo|l')? ?|di |fa |che fa ){a}|come (?:fa|si chiama il verso del(?:la|lo|l')?) ?{a}|che (?:verso|rumore) fa {a}", t):
        chi = m[1] or m[2] or m[3]
        return f"{'L' + chr(39) if chi[0] in 'aeiou' else 'La ' if chi[-1] == 'a' or chi in ('volpe', 'tigre') else 'Il '}{chi} **{_VERSI[chi].split(':')[0].split(',')[0]}**{_VERSI[chi][len(_VERSI[chi].split(':')[0].split(',')[0]):]}." if chi in _VERSI else ""
    if m := re.fullmatch(rf"(?:come si chiama(?:no)? |qual è |chi è )?(?:il |i |un )?(?:cucciol[oi]|piccol[oi]) (?:del(?:la|lo|l')?|dei|degli|delle|di) ?{a}(?: come si chiama)?", t):
        return f"{_CUCCIOLI[m[1]][0].upper()}{_CUCCIOLI[m[1]][1:]}." if m[1] in _CUCCIOLI else ""
    if m := re.fullmatch(rf"(?:come si chiama |qual è |chi è )?(?:la |il )?(?:femmina|femminile) (?:del(?:la|lo|l')?|di) ?{a}(?: come si chiama)?", t):
        return _FEMMINE.get(m[1], "") and _FEMMINE[m[1]] + "."
    if m := re.fullmatch(r"(?:com'è (?:fatta )?|di che colore è |di che colori è |che colori ha |quali sono i colori del(?:la)? |colori del(?:la)? |descrivi )?(?:la )?bandiera (?:del(?:la|l')? ?|dei |di )?([a-z ]{4,12}?)(?: (?:com'è(?: fatta)?|colori|di che colore è|che colori ha))?", t):
        tolta = re.sub(r"(?:frances|italian|tedesc|spagnol|irlandes|belg|olandes|giappones|svizzer|polacc|ucrain|romen|rumen|austriac|svedes|portoghes)[aeh]+$", lambda x: {"fra": "francia", "ita": "italia", "ted": "germania", "spa": "spagna", "irl": "irlanda", "bel": "belgio", "ola": "olanda", "gia": "giappone", "svi": "svizzera", "pol": "polonia", "ucr": "ucraina", "rom": "romania", "rum": "romania", "aus": "austria", "sve": "svezia", "por": "portogallo"}[x[0][:3]], m[1].strip())
        return f"{_BANDIERE[tolta][:2]}{_BANDIERE[tolta][2].upper()}{_BANDIERE[tolta][3:]}." if tolta in _BANDIERE and t != "bandiera" else ""
    return ""


def risposta(testo, adesso: datetime | None = None) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 100 or "\n" in testo.strip():
        return ""
    if re.search(r"(?i)\b(?:ho|abbiamo|mi restano|mi rimangono)\b.{0,20}\bpatent", testo):   # i punti di chi scrive li sa il Portale dell'Automobilista
        return ""
    t = re.sub(r"[«»\"“”]", "", " ".join(testo.replace("’", "'").split())).strip(" ?!.,").lower()
    t = re.sub(r"^(?:jack,? |senti,? |scusa,? |ma |allora,? |ehi,? |(?:mi )?(?:sai|sapresti|puoi|potresti) (?:dire|dirmi) |dimmi )+", "", t)
    if re.search(r"[?!.;:] \w", t):   # due domande insieme
        return ""
    if detto := _autore(t) or _vita(t) or _animali(t):
        return re.sub(r"(C\.\*\*)\.$", r"\1", detto)
    parole = _radici(t)
    return _sapute().get(parole, "") if len(parole) > 1 else ""
