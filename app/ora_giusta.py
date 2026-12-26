"""«Due posti per domenica 10 gennaio alle 16»: alle 16 c'era scritto «Esaurita», e Jack ha preso le 10:30 e ha detto «Prenotazione completata» (25/12/2026, misura sui lavori mai visti).

Un'ora o un giorno diversi da quelli detti non si scelgono: si dice com'e' e si chiede. Si guarda che cosa ha detto l'utente («alle 16», «alle quattro del pomeriggio», «domenica 10») e che
cosa si sta per premere: una fascia con la sua ora, una riga, la voce di un menu, o il «Prenota» in fondo a una pagina che dice «ore 10:30». Se quella giusta c'e' si dice qual e'; se c'e' ma
non si puo' scegliere, la domanda per l'utente e' gia' scritta, con le ore libere. «Dopo le 18», «verso le 10», «o un'altra ora» lasciano scegliere, e qui non si ferma niente.

Solo regole, niente AI. Sta sul server: vale per ogni computer, per i siti e per i programmi."""
from __future__ import annotations

import datetime
import re

from . import conti_detti, date_campo, elenco_visto, estranei, ha_risposto, pc_pagina, quando_detto

_I = re.IGNORECASE
_CLICCA = ("pc_clicca_elemento", "pc_browser_clicca")
_SCRIVE = ("pc_scrivi_testo", "pc_browser_scrivi")
_RIGHE = ("riga", "voce di elenco", "voce")
_A_PAROLE = {"una": "1", "due": "2", "tre": "3", "quattro": "4", "cinque": "5", "sei": "6", "sette": "7", "otto": "8", "nove": "9", "dieci": "10", "undici": "11", "dodici": "12"}
_DAVANTI = r"(?:alle|all['’]|per\s{1,3}le|per\s{1,3}l['’]|delle|dell['’]|dalle|dall['’]|le|ore|h|at|um|à|a\s{1,3}las|las|às|as)"
_ALL_ORA = re.compile(rf"\b({_DAVANTI})\s{{0,3}}(una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici)\b", _I)
# «alle 16», «le 4 e mezza», «delle 17,30»: dopo «le» e «delle» puo' venire anche «16 foto», e quello non e' un orario
_ORA = re.compile(rf"\b(?P<che>{_DAVANTI})\s{{0,3}}(?P<o>[01]?\d|2[0-4])(?:\s?[:.,h]\s?(?P<m>[0-5]\d)(?!\d)|\s{{1,3}}e\s{{1,3}}(?P<e>mezz[ao]|un quarto|tre quarti|[0-5]\d)\b(?!\s{{1,3}}(?:de[li]|dell\w|gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic))|\s{{1,3}}meno\s{{1,3}}(?P<x>un quarto|venti|dieci|cinque|20|15|10|5)\b)?"
                  r"(?![\d%]|[.,:/]\d|\s?(?:€|euro\b|eur\b|\$|£|kg\b|gb\b|km\b|cm\b|mm\b|person[ae]\b|people\b|post[oi]\b|anni\b|giorni\b|mesi\b|volte\b|ore\b|minuti\b))", _I)
_POI_PARLA = re.compile(r"\s{0,3}(?:$|[.,;:!?)»\"”]|(?:e|ed|o|di|del|della|dell|in|a|per|con|che|se|sul|sulla|nel|nella|al|alla|il|la|i|mi|ci|va|vanno|anche|please|grazie|perch[eé]|ma|quando|si|no|non|su|da|dal|pm|am|p|for|on|for|with|to|the)\b)", _I)
_MEZZO = {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45}
# un orario che lascia scegliere, o che non e' quello da prendere: allora non si ferma niente
_LASCIA_SCEGLIERE = re.compile(
    r"\bin poi\b|\bin avanti\b|\bonwards?\b|\b(?:entro|dopo|verso|intorno|attorno|circa|non oltre|a partire|fino|fra|tra|prima)\s{1,3}(?:a\s{1,3})?(?:del|de|d)?(?:l?le|gli|l['’]|lla|una)\b|\bcirca\b|\bpi[uù] o meno\b|\bo gi[uù] di l[iì]\b|"
    r"\bdev\w{0,5}\s{1,3}(?:essere|arrivare|star(?:e|ci)|partire)\b|\bqualsiasi (?:ora|orario|giorno)\b|\bqualunque (?:ora|orario|giorno)\b|\bprim[oa] (?:posto |orario |giorno |ora |data )?(?:liber|disponibil|util)\w*|\bquando (?:c['’]?[eè]|trovi|ti pare|vuoi)\b|"
    r"\b(?:un|qualche) altr[oa]? ?(?:ora|orario|giorno|data)\b|\bun['’]altra (?:ora|data)\b|\baltri orari\b|\bse (?:non|no|e['’]? pien|è pien|e['’]? esaurit|è esaurit)\b|\baltrimenti\b|\bin alternativa\b|\boppure\b|\bcomunque\b|\bva bene anche\b|"
    r"\b(?:by|before|after|around|about|until|till|between|any(?: other)? (?:time|day|slot)|another (?:time|day|slot)|if not|otherwise|or else|whenever|first available)\b|\b(?:gegen|vor|nach|zwischen|sonst|vers|avant|apr[eè]s|entre|sinon|antes|despu[eé]s|depois|si no)\b", _I)
_GIORNO_LARGO = re.compile(r"\b(?:entro|prima|dopo|fino|dal|dall['’]|tra|fra|in|settimana|weekend|fine settimana|mese|by|before|after|from|until|between|week|month)\b", _I)
_PRENOTA = re.compile(r"\bprenot|\bappuntament|\briserv|\bpost[oi]\b|\bbigliett|\bfiss(?:a|ami|are|arlo|arla)\b|\biscriv|\bvisit[ae]\b|\btavol[oi]\b|\bturn[oi]\b|\blezion|\bspettacol|\bbook|\breserv|\bappointment|\bticket|\bslot\b|\bbuch|\btermin\b|"
                      r"\br[ée]serv|\brendez-?vous|\bcita\b|\bconsult", _I)
_SCEGLIE = re.compile(r"(?i)^\W*(?:prenot|scegli|selezion|acquist|compr|riserv|disponibil|liber|fiss|iscriv|conferm|book|select|choose|reserv|buy|available|sign up|buch|w[äa]hl|ausw|r[ée]serv|chois|achet|dispon|elegir|elige|escolh|compr)")
_COMINCIA_CON_L_ORA = re.compile(r"^\W*(?:ore |alle |h ?|dalle )?(?:[01]?\d|2[0-4])[:.h][0-5]\d\b", _I)
_NON_SI_PUO = re.compile(r"(?i)esaurit|\bcomplet[oai]\b|\bpien[oai]\b|non (?:è |e' )?(?:disponibil|prenotabil|acquistabil)|\bindisponibil|\boccupat|\bnessun posto|\b0 posti|\bposti (?:esauriti|finiti)|\bchius[oai]\b|\bsold ?out|\bfull\b|\bunavailable|\bnot available|"
                         r"\bfully booked|\bno (?:seats|places|tickets|availability)|\bausverkauft|\bausgebucht|\bbelegt|\bcomplet\b|\b[ée]puis[ée]|\bagotad|\besgotad|\blotad")
# le ore che in una pagina non sono quelle della prenotazione
_DI_SERVIZIO = re.compile(r"(?i)\borari\b|\bapert|\bapertura|\bchiu[ds]|\btelefon|\bassistenza|\bservizio clienti|\baggiornat|\bpubblicat|\bopening|\bopen\b|\bhours\b|\bphone|\bupdated|\bposted|\bcopyright|\bbiglietteria\b.{0,20}\bdalle\b")
_RIGA_DI_PAGINA = re.compile(r"(?m)^[ \t]*·[ \t]?(\S[^\n]{0,300})$")
_DI = re.compile(r" \(di: ([^()\n]{1,300})")
_QUANDO = re.compile(r"\b(?:(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?:\s{1,3}(?:il\s{1,3}|the\s{1,3})?\d{1,2}(?![\d:.,/]|\s?h\b))?\b(?:\s{1,3}(?:di\s{1,3}|of\s{1,3})?[^\W\d_]{3,12}\b)?|\bdopodomani\b|\bdomani\b|\btomorrow\b|\boggi\b|\btoday\b", _I)


def ore_dette(testo) -> dict[tuple[int, int], str]:
    """Le ore precise dette da una persona: {(ora su dodici, minuti): com'e' scritta}. «Alle quattro e mezza», «le 16», «16:30». Le quattro del pomeriggio e le 16 sono la stessa cosa."""
    t = _ALL_ORA.sub(lambda m: f"{m[1]} {_A_PAROLE[m[2].lower()]}", str(testo or "")[:4000])
    t = re.sub(r"(?i)\b(?:a|per|di)\s{1,3}mezzogiorno\b|\bat noon\b", "alle 12", conti_detti.cifre(t))
    fuori, resto = {}, list(t)
    for m in _ORA.finditer(t):
        if m["che"].lower() in ("le", "delle", "dell'", "per le", "las", "as", "h") and not m["m"] and not m["e"] and not m["x"] and not _POI_PARLA.match(t, m.end()):
            continue   # «le 16 foto», «delle 3 bolle»
        if int(m["o"]) == 24 and m["m"]:
            continue
        if m["x"]:   # «alle 5 meno un quarto»: 16:45
            meno = {"un quarto": 15, "venti": 20, "dieci": 10, "cinque": 5}.get(m["x"].lower()) or int(m["x"])
            fuori.setdefault(((int(m["o"]) - 1) % 12, 60 - meno), " ".join(t[m.start("o"):m.end()].split()))
            resto[m.start():m.end()] = " " * (m.end() - m.start())
            continue
        minuti = int(m["m"]) if m["m"] else _MEZZO.get(m["e"].lower(), int(m["e"]) if m["e"].isdigit() else 0) if m["e"] else 0
        fuori.setdefault((int(m["o"]) % 12, minuti), " ".join(t[m.start("o"):m.end()].split()))
        resto[m.start():m.end()] = " " * (m.end() - m.start())   # «alle 4 e mezza» non sono anche le 4
    for k, v in quando_detto.ore("".join(resto)).items():
        fuori.setdefault(k, v)
    return fuori


def giorni_detti(testo, oggi: datetime.date | None = None) -> dict[tuple[int, int], str]:
    """I giorni precisi detti: {(mese, giorno): com'e' scritto}. «Domenica 10 gennaio», «sabato 9», «domani»."""
    t, oggi, fuori = str(testo or "")[:4000], oggi or datetime.date.today(), {}
    for m in [*quando_detto.DATA_DETTA.finditer(t), *_QUANDO.finditer(t)]:
        for _anno, mese, giorno in date_campo._giorni(m[0], oggi)[:1]:
            if 1 <= mese <= 12 and 1 <= giorno <= 31:
                fuori.setdefault((mese, giorno), " ".join(m[0].split()))
    return fuori


def _dette(stato: dict, chiesto: str, tutto: str, come, larghe) -> dict:
    """Quelle dell'ultimo messaggio, se ne dice; se no quelle di tutta la richiesta. {} anche quando lascia scegliere."""
    for t in dict.fromkeys((str(estranei._richiesta(stato) or ""), chiesto, tutto)):
        if trovate := come(t):
            return {} if larghe(t) else trovate
    return {}


def _largo_di_giorno(t: str) -> bool:
    """«Entro il 10», «dal 9 al 12», «la settimana del 10»: il giorno non e' uno solo."""
    return any(_GIORNO_LARGO.search(t[max(0, m.start() - 14):m.start()]) for m in [*quando_detto.DATA_DETTA.finditer(t[:4000]), *_QUANDO.finditer(t[:4000])]) or bool(_LASCIA_SCEGLIERE.search(t[:4000]))


def _pagina(stato: dict, elenco: dict, numero: int) -> str:
    """Il testo da cui viene l'elenco che ha davanti: con «(di: …)», e con le righe che si leggono e non si cliccano."""
    for testo in reversed((stato.get("letti_pc") or [])[-6:]):
        testo = str(testo)[-60_000:]
        if any(int(m[1]) == numero and elenco_visto._nome(m[3]) == elenco[numero][1] for m in elenco_visto._RIGA.finditer(testo)):
            return testo
    return ""


def _di_chi(nome: str, tipo: str, resto: str) -> str:
    """Le parole che dicono di che ora o di che giorno e' quello che si preme: il suo nome, o il gruppo in cui sta."""
    gruppo = (_DI.search(resto) or ("", ""))[1]
    if tipo in _RIGHE or "|" in nome:
        return nome
    if _COMINCIA_CON_L_ORA.match(nome) or tipo in ("scelta", "casella"):
        return nome
    return f"{nome} {gruppo}" if gruppo and _SCEGLIE.match(nome) else nome if len(nome) <= 60 and _SCEGLIE.match(nome) else ""


def _ore_di(testo: str, tipo: str) -> dict:
    if tipo in _RIGHE or "|" in testo:   # in una riga conta la cella che e' un orario, non «ti chiamo alle 15:30» di un messaggio
        return {k: v for c in testo.split("|") if re.fullmatch(r"\W*(?:ore )?(?:[01]?\d|2[0-4])[:.h][0-5]\d(?:\s?[-–—]\s?(?:[01]?\d|2[0-4])[:.h][0-5]\d)?\W*", c.strip(), _I) for k, v in quando_detto.ore(c).items()}
    return quando_detto.ore(testo)


def _voci(testo: str) -> dict[int, tuple[str, str, str]]:
    """{numero: (tipo, nome, le parole che dicono quando)} di quello che si puo' premere."""
    return {int(m[1]): (m[2], n := pc_pagina.nome_pulito(m[3]), _di_chi(n, m[2], m[3])) for m in elenco_visto._RIGA.finditer(testo) if m[2] in (*_RIGHE, "pulsante", "link", "scelta", "casella", "scheda")}


def _bella(k: tuple[int, int], com_e: str) -> str:
    return com_e if re.search(r"[:.h]\d\d", com_e) else f"{com_e}:00" if com_e.isdigit() else com_e


def _righe(testo: str) -> list[str]:
    return [" ".join(m[1].split()) for m in _RIGA_DI_PAGINA.finditer(testo)] or [" ".join(m[3].split()) for m in elenco_visto._RIGA.finditer(testo) if m[2] == "testo"]


def _chiedi(stato: dict, detta: str, riga: str, libere: list[str], quando: str) -> str:
    """La domanda per l'utente, gia' scritta: a quell'ora non si puo', e quali sono libere."""
    com_e = next((c.strip() for c in riga.split("|") if _NON_SI_PUO.search(c)), "") or (_NON_SI_PUO.search(riga) or [""])[0]
    libere = list(dict.fromkeys(libere))[:5]
    if not stato.get("domanda_scritta"):
        stato["domanda_scritta"] = (f"{'Alle' if not detta.startswith(('1:', '01:')) else 'All’'}{' ' if not detta.startswith(('1:', '01:')) else ''}{detta} non si può: c’è scritto «{com_e[:60]}». Non ho preso un altro orario al posto tuo"
                                    + (f": {quando + ' ' if quando else ''}{'sono liberi questi' if len(libere) > 1 else 'è libero solo questo'}." if libere else "."),
                                    "Che cosa preferisci?", [*(f"Alle {x}" for x in libere), "Lascia stare"])
    return f"NON CLICCATO: l'utente ha detto alle {detta}, e li' c'e' scritto «{com_e[:60]}» («{riga[:120]}»). Un'altra ora non si sceglie al posto suo: digli com'e'" + (f", che sono libere {', '.join(libere)}," if libere else "") + " e chiedigli che cosa preferisce. Non prenotare niente."


def _un_altra_ora(stato: dict, nome: str, a: dict, dette: dict, giorni: dict, prenota: bool) -> str:
    """Sta scegliendo una fascia, una riga o una voce con un'ora sua, diversa da quella detta. "" = va bene, o non si sa."""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, bool(a.get("testo"))) if elenco else (0, "", "", "")
    if tipo == "menu a tendina" and a.get("testo"):
        voci = [v for v in elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if v]
        sua, con_ora = quando_detto.ore(str(a["testo"])), [v for v in voci if quando_detto.ore(v)]
        if not sua or set(sua) & set(dette) or len(con_ora) < 2:
            return ""
        giusta = next((v for v in con_ora if set(quando_detto.ore(v)) & set(dette)), "")
        detta = _bella(*next(iter(dette.items())))
        return (f"NON SCELTO: «{str(a['testo'])[:40]}» non e' l'ora che ha detto l'utente, che e' {detta}. " + (f"Scegli «{giusta[:60]}»." if giusta else f"In «{suo[:40]}» le {detta} non ci sono ({', '.join(v[:20] for v in con_ora[:8])}): "
                "non sceglierne un'altra al posto suo, digli quali ci sono e chiedi."))
    if a.get("testo") or numero not in elenco or not (testo := _pagina(stato, elenco, numero)):
        return ""
    voci = _voci(testo)
    if numero not in voci or not (sua := _ore_di(voci[numero][2], voci[numero][0])) or set(sua) & set(dette):
        return ""
    altre = {n: o for n, v in voci.items() if n != numero and (o := _ore_di(v[2], v[0]))}
    sceglie = bool(_SCEGLIE.match(voci[numero][1])) or bool(_COMINCIA_CON_L_ORA.match(voci[numero][1]))
    if not altre and not (prenota and sceglie):
        return ""
    chi, (ora, com_e) = f"«{voci[numero][2][:90]}»", next(iter(dette.items()))
    detta = _bella(ora, com_e)
    if giuste := [n for n, o in altre.items() if set(o) & set(dette)]:
        n = next((n for n in giuste if set(quando_detto.giorni(voci[n][2])) & set(giorni)), giuste[0])
        return f"NON CLICCATO: {chi} e' un'altra ora, e l'utente ha detto alle {detta}: e' il numero {n}, «{voci[n][2][:90]}»."
    riga = next((r for r in _righe(testo) if set(quando_detto.ore(r)) & set(dette) and not _DI_SERVIZIO.search(r)), "")
    if riga and _NON_SI_PUO.search(riga):
        libere = [_bella(*next(iter(o.items()))) for _n, o in sorted({numero: sua, **altre}.items())]
        return _chiedi(stato, detta, riga, libere, next(iter(giorni.values()), ""))
    if not riga and (not (prenota and sceglie) or ora[1] == 0 and any(k[0] == ora[0] for k in sua)):   # «il treno delle 16», e c'e' quello delle 16:05
        return ""
    return (f"NON CLICCATO: {chi} e' un'altra ora, e l'utente ha detto alle {detta}. " + (f"Qui c'e' scritto «{riga[:120]}», e non si clicca: " if riga else f"Qui le {detta} non ci sono: guarda se la pagina ne ha altre (un altro giorno, «altri orari»); se no ")
            + "non scegliere un'altra ora al posto suo, digli quali ci sono e chiedi.")


def _un_altro_giorno(stato: dict, nome: str, a: dict, giorni: dict) -> str:
    """Sta scegliendo un giorno diverso, e quello giusto e' li' accanto. "" = va bene, o non si sa."""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, _tipo, _suo, _dentro = elenco_visto._di_chi(elenco, a, bool(a.get("testo"))) if elenco else (0, "", "", "")
    if a.get("testo") or numero not in elenco or not (testo := _pagina(stato, elenco, numero)):
        return ""
    voci, oggi = _voci(testo), datetime.date.today()
    di = {n: g for n, v in voci.items() if len(v[1]) <= 160 and (g := {k for m in quando_detto.DATA_DETTA.finditer(v[2] or v[1]) for _anno, *k_ in date_campo._giorni(m[0], oggi)[:1] for k in [tuple(k_)]})}
    if len(di.get(numero) or ()) != 1 or di[numero] & set(giorni):
        return ""
    if not (giuste := [n for n, g in di.items() if g & set(giorni)]):
        return ""
    n, detto = giuste[0], next(iter(giorni.values()))
    return f"NON CLICCATO: «{(voci[numero][2] or voci[numero][1])[:90]}» e' un altro giorno, e l'utente ha detto {detto}: e' il numero {n}, «{(voci[n][2] or voci[n][1])[:90]}»."


def _pagina_di_un_altra(stato: dict, nome: str, a: dict, dette: dict, giorni: dict) -> str:
    """«Prenota», in una pagina che dice «Domenica 10 gennaio, ore 10:30». "" = l'ora detta c'e', o la pagina non ne dice."""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, False) if elenco else (0, "", "", "")
    if tipo not in ("pulsante", "link") or not ha_risposto.finale(suo) or not (testo := _pagina(stato, elenco, numero)):
        return ""
    voci = _voci(testo)
    if sum(bool(_ore_di(v[2], v[0])) for v in voci.values()) > 1:   # e' ancora l'elenco delle fasce
        return ""
    campi = [v[2] for v in elenco.values() if v[2]]
    righe = [r for r in _righe(testo) if len(r) <= 200 and not _DI_SERVIZIO.search(r)]
    qui = " \n ".join([*righe, *campi, *(m[1] for m in elenco_visto._TITOLO.finditer(testo) if m[1])])
    for volute, trova, cosa in ((dette, quando_detto.ore, "alle "), (giorni, quando_detto.giorni, "")):
        trovate = trova(qui)
        if not volute or not trovate or len(trovate) > 2 or set(trovate) & set(volute):
            continue
        if cosa and next(iter(volute))[1] == 0 and any(k[0] == next(iter(volute))[0] for k in trovate):
            continue
        riga = next((r for r in [*righe, *campi] if trova(r)), "")
        detta = next(iter(volute.values()))
        return (f"NON PREMUTO: qui c'e' scritto «{riga[:140]}», e l'utente ha detto {cosa}{_bella((0, 0), detta) if cosa else detta}. Torna indietro e prendi quella giusta; se non c'e' posto non sceglierne un'altra "
                "al posto suo: digli com'e' e chiedi. Non mandare questa.")
    return ""


def fermo(stato: dict, nome: str, a: dict, chiesto, tutto=None) -> str:
    """Il motivo per non premere, o "". Dove si prenota resta fermo anche se l'AI insiste: chi risponde e' l'utente, e quello che dice poi vale."""
    if nome not in (*_CLICCA, *_SCRIVE) or not isinstance(a, dict) or not isinstance(chiesto, str) or not chiesto.strip():
        return ""
    tutto = tutto if isinstance(tutto, str) and tutto.strip() else chiesto
    dette = _dette(stato, chiesto, tutto, ore_dette, lambda t: bool(_LASCIA_SCEGLIERE.search(t[:4000])))
    giorni = _dette(stato, chiesto, tutto, giorni_detti, _largo_di_giorno)
    if not dette and not giorni:
        return ""
    prenota = bool(_PRENOTA.search(tutto[:4000]))
    no = dette and _un_altra_ora(stato, nome, a, dette, giorni, prenota) or giorni and nome in _CLICCA and _un_altro_giorno(stato, nome, a, giorni) or prenota and nome in _CLICCA and _pagina_di_un_altra(stato, nome, a, dette, giorni) or ""
    if not no or prenota:
        return no
    gia = stato.setdefault("ora_giusta", set())
    if no in gia:
        return ""
    gia.add(no)
    return no


def domanda(stato: dict, a_tappe: bool = False) -> str:
    """La domanda gia' scritta per l'utente. "" = non c'e'."""
    pronta = stato.pop("domanda_scritta", None)
    if not pronta:
        return ""
    detto, chiede, scelte = pronta
    if a_tappe:
        return f"{detto} {'Posso fare: ' + ', '.join(s.lower() for s in scelte) + '. ' if scelte else ''}{chiede}"
    return f"{detto}\n\n```scelta\n{chiede}\n" + "\n".join(f"- {s}" for s in scelte) + "\n```"
