"""«Vita (cm)» sta in «Misure», e davanti adesso c'e' «Lavoro» (26/12/2026).

Provando Jack con un'AI vera sul programma di una sartoria: aveva visto «Vita (cm)» sotto la linguetta «Misure», poi si e' aperta «Lavoro», e per sei volte ha cliccato «Vita (cm)» ricevendo sempre «non c'e' in questa finestra».
Dove sta lo si sa: l'elenco di quella linguetta e' gia' passato.
- segna(): che cosa c'e' sotto ogni linguetta che si e' vista;
- dove(): la linguetta da riaprire. Aprirne una fa vedere e basta: lo fa l'app;
- finestra(): «Cliente» sta nella finestra «Capo nuovo», e davanti c'e' il Blocco note che ha appena aperto: si rimette davanti quella;
- da_riaprire(): solo quando il computer ha gia' risposto «non c'e' in questa finestra». Prima no: l'elenco che ha Jack puo' essere vecchio, e il gesto riuscire lo stesso (ripassate 2.268 mosse vere);
- da_un_file(), e_qui(): l'AI ha usato «cambia_testo» sul programma aperto, come se fosse un file: «Vita (cm) 78» e' scrivere 78 in «Vita (cm)», e quello che nomina sta gia' davanti.
Solo regole, niente AI. Sta sul server: vale per Windows, Mac e Linux."""
from __future__ import annotations

import re

from . import elenco_visto, pc_pagina

_GESTI = ("pc_clicca_elemento", "pc_scrivi_testo")
_CONTANO = ("campo di testo", "area di testo", "menu a tendina", "casella", "scelta", "cursore", "pulsante", "link", "voce di elenco", "riga")
_SI_SCRIVONO = ("campo di testo", "area di testo", "menu a tendina", "cursore")


def _linguette(elenco: dict) -> tuple[str, dict[str, int]]:
    """(quella aperta, tutte coi loro numeri); ("", {}) = non ce ne sono, o non si sa quale e' aperta."""
    tutte = {v[1]: n for n, v in elenco.items() if v[0] == "scheda" and v[1]}
    aperte = [v[1] for v in elenco.values() if v[0] == "scheda" and v[2]]
    return (aperte[0], tutte) if len(aperte) == 1 and 2 <= len(tutte) <= 15 else ("", {})


def _finestra(stato: dict) -> str:
    return (stato.get("titoli_pc") or [""])[-1]


def segna(stato: dict, elenco: dict) -> None:
    """Dopo ogni elenco intero di una finestra (elenco_visto.segna)."""
    aperta, _tutte = _linguette(elenco)
    if titolo := _finestra(stato):
        viste = stato.setdefault("finestre_viste", {})
        viste.pop(titolo, None)
        viste[titolo] = {pc_pagina.piano(v[1]): v[0] for v in elenco.values() if v[0] in _CONTANO and v[1]}
        for vecchia in list(viste)[:-4]:
            del viste[vecchia]
    if aperta and _finestra(stato):
        stato.setdefault("sotto_schede", {}).setdefault(_finestra(stato), {})[aperta] = {pc_pagina.piano(v[1]) for v in elenco.values() if v[0] in _CONTANO and v[1]}


def _trova(chi: str, nomi: set[str]) -> str:
    """«Vita» e' «Vita (cm)», se comincia cosi' una cosa sola."""
    if chi in nomi:
        return chi
    quasi = [n for n in nomi if len(chi) >= 3 and re.match(rf"{re.escape(chi)}(?!\w)", n)]
    return quasi[0] if len(quasi) == 1 else ""


def dove(stato: dict, nome: str, a: dict) -> tuple[str, int]:
    """(la linguetta da riaprire, il suo numero nell'elenco che ha davanti); ("", 0) = il gesto si fa dov'e'."""
    if nome not in _GESTI or not isinstance(a, dict) or a.get("x") or stato.get("nel_giro") or not (viste := (stato.get("sotto_schede") or {}).get(_finestra(stato))):
        return "", 0
    chi, elenco = pc_pagina.piano(elenco_visto._senza_tipo(str(a.get("nome") or ""))), elenco_visto._elenco(stato, nome, a)
    aperta, tutte = _linguette(elenco)
    if not chi or not aperta or _trova(chi, {pc_pagina.piano(v[1]) for v in elenco.values()}):
        return "", 0
    altrove = [s for s, nomi in viste.items() if s != aperta and s in tutte and _trova(chi, nomi)]
    return (altrove[0], tutte[altrove[0]]) if len(altrove) == 1 else ("", 0)


_SI_RIEMPIONO = (*_SI_SCRIVONO, "casella", "scelta")


def finestra(stato: dict, nome: str, a: dict) -> str:
    """Il titolo della finestra da rimettere davanti prima del gesto, "" = si fa dov'e'. Un pulsante solo se la finestra la nomina: un «Salva» in un altro programma puo' essere un'altra cosa."""
    if nome not in _GESTI or not isinstance(a, dict) or a.get("x") or stato.get("nel_giro") or not (viste := stato.get("finestre_viste") or {}):
        return ""
    chi, davanti, elenco = pc_pagina.piano(elenco_visto._senza_tipo(str(a.get("nome") or ""))), _finestra(stato), elenco_visto._elenco(stato, nome, a)
    if not chi or not elenco or davanti not in viste or _trova(chi, {pc_pagina.piano(v[1]) for v in elenco.values()}):
        return ""
    detta = pc_pagina.piano(f"{a.get('spiegazione') or ''} {a.get('finestra') or ''}")
    buone = [t for t, voci in viste.items() if t != davanti and chi in voci and (voci[chi] in _SI_RIEMPIONO or len(t) > 3 and pc_pagina.piano(t) in detta)]
    return buone[0] if len(buone) == 1 else ""


_DA_SOLA = re.compile(r"(?:Errore: )?Non ho toccato niente: davanti adesso c'e' «[^»\n]{0,90}», non piu' «(?P<era>[^»\n]{1,90})» \(si e' aperta da sola\)[^\n]{0,200}\n\nAdesso, finestra «(?P<ora>[^»\n]{1,160})»")


def tornata(esito) -> bool:
    """Una finestra si e' aperta e richiusa da sola proprio in quel momento: non e' stato toccato niente, e davanti c'e' di nuovo quella giusta. Il gesto si rifa' una volta."""
    m = _DA_SOLA.match(str(esito or ""))
    return bool(m) and m["ora"][:70] == m["era"][:70]


def da_riaprire(stato: dict, nome: str, a: dict, esito) -> tuple[str, dict, str] | None:
    """(lo strumento, i suoi dati, che cosa dire): il gesto e' andato a vuoto, e quello che cercava si sa dove sta."""
    if stato.get("riapre") or not str(esito).startswith("Errore: «") or "non c'e' in questa finestra" not in str(esito)[:300]:
        return None
    linguetta, numero = dove(stato, nome, a)
    if linguetta:
        return "pc_clicca_elemento", {"numero": numero, "nome": linguetta}, f"\n(Sta sotto la linguetta «{linguetta}»: l'ho riaperta io.)"
    if altra := finestra(stato, nome, a):
        return "pc_finestre", {"porta_davanti": altra}, f"\n(Sta nella finestra «{altra[:80]}»: l'ho rimessa davanti io.)"
    return None


def _campi(stato: dict) -> list[str]:
    """I campi che ha davanti, coi nomi piu' lunghi prima."""
    return sorted((v[1] for v in elenco_visto._elenco(stato, "pc_scrivi_testo", {}).values() if v[0] in _SI_SCRIVONO and len(v[1]) > 2), key=len, reverse=True)


def da_un_file(stato: dict, nome: str, a: dict) -> tuple[str, dict] | None:
    """{"azione": "cambia_testo", "file": ["Sartoria - Schede"], "testo": "Vita (cm) 78"} e' pc_scrivi_testo {"nome": "Vita (cm)", "testo": "78"}."""
    if nome != "pc_file_cambia" or not isinstance(a, dict) or a.get("azione") not in ("cambia_testo", "scrivi"):
        return None
    testo = " ".join(str(a.get("testo") or "").split())
    for campo in _campi(stato):
        m = re.match(rf"(?i)[«\"']?{re.escape(campo)}[»\"']?\s*(?:[:=]|->|→|\(?contiene\b|\bè\b|e'|is\b)?\s*[«\"']?(?P<v>[^«»\"\n]{{1,200}}?)[»\"')]*$", testo)
        if m and m["v"].strip() and not any(re.search(rf"(?i)(?<!\w){re.escape(c)}(?!\w)", m["v"]) for c in _campi(stato)):
            return "pc_scrivi_testo", {"nome": campo, "testo": m["v"].strip(), "sostituisci": True}
    return None


def e_qui(stato: dict, a: dict) -> bool:
    """Quello che nomina e' gia' davanti: non si apre un'altra linguetta."""
    detto = pc_pagina.piano(" ".join(str(a.get(k) or "") for k in ("cerca", "testo", "riga", "colonna")))
    return any(re.search(rf"(?<!\w){re.escape(pc_pagina.piano(c))}(?!\w)", detto) for c in _campi(stato))
