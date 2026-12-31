"""Il credito di Jack, in euro (23/12/2026, approvato da Lorenzo: «metti dentro Jack, mi piace un sacco»).

- Ogni lavoro ha il suo prezzo fisso (LISTINO), che si vede prima di cominciare. Le domande normali e le bozze sono gratis.
- Quando Jack comincia, i soldi si mettono da parte; si pagano solo se l'utente tiene il risultato. Se non gli piace (fino a
  NO_AL_MESE volte al mese), se Jack non ci riesce o se lo ferma, tornano nel credito.
- Il borsellino e' «extra» di crediti.py (UNITA per centesimo, cioe' 400 = 1 €): ricariche, rimborsi e recesso restano in
  pagamenti.py e valgono anche per i crediti comprati prima.
- Chi ha un piano ha i lavori compresi finche' ha uso della settimana; dopo valgono i prezzi, come per tutti.
- Finche' non si puo' vendere (pagamenti spenti, o manca il cervello a pagamento) e' tutto gratis: nessun prezzo da pagare.
- PROVA: un amministratore puo' vedere Jack come un cliente, con soldi finti (campo «finto»), senza pagare niente.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

from . import crediti, piani, preferenze

UNITA = 4  # del borsellino per un centesimo
LISTINO = {"domanda": 20, "ricerca": 60, "pagina": 80, "sito": 300, "app": 600, "modifica": 60, "vivo": 500}  # centesimi
# «Continua subito»: finito il limite del piano, quanto costa (centesimi) altro uso e quanto se ne riceve (1 = 0,001 $). Non scade.
CONTINUA = {"plus": (100, 360), "pro": (300, 1700), "max": (600, 3400)}
# «Finiscilo adesso», per un lavoro lungo fermo a meta' (lavori.py): per ogni parte che manca, e per unirle in una risposta sola.
FINISCI_PARTE, FINISCI_UNIONE = 60, 30
SITI = "Siti e app"
GRUPPI = {"continua": "Uso in più", "finisci": "Lavori lunghi", "domanda": "Domande difficili", "ricerca": "Ricerche", "vivo": "Siti vivi"}
# Quanto uso del piano prende di solito un lavoro (1 = 0,001 $): serve a dire prima «circa il 9% della settimana».
STIMA = {"domanda": 60, "ricerca": 130, "pagina": 90, "sito": 220, "app": 900, "modifica": 60}
NO_AL_MESE = 3
# Quanto puo' costare a Jack in un mese, in dollari, quello che una persona fa fare e poi non paga (fermato, lasciato, non
# riuscito, finito e non ancora tenuto). Oltre, i lavori a pagamento aspettano: se no bastava premere «Ferma» all'infinito.
# Sta sopra a tre app rifiutate di costo normale (STIMA), cosi' i tre «no» al mese restano veri.
NON_PAGATI_AL_MESE = 3.0
MASSIMI = (0, 10, 20, 30, 50, 100)  # «Al massimo ogni mese», in euro: 0 = nessun massimo
MASSIMO_CON_RICARICA = 30           # accendendo la ricarica automatica senza un massimo
FINTI = 1450                        # centesimi finti con cui parte la prova
PER_ORA_GRATIS = ("ADESSO: le ricariche non sono ancora aperte e questi lavori sono gratis per tutti: i prezzi valgono da quando apriranno. "
                  "A chi chiede quanto costa, di' prima di tutto che per ora e' gratis.")  # per le istruzioni di Jack e per l'assistenza
NOTE = {"no": "Non ti è piaciuto: non pagato", "serve": "Non ti è servita: non pagata", "errore": "Non riuscito: non pagato",
        "fermo": "Fermato: non pagato", "tempo": "Non l'hai tenuto: non pagato", "piano": "Compreso nel tuo piano", "gratis": "Gratis"}


def tetto_di(centesimi: int) -> float:
    """Come tetto, per un prezzo fatto sul momento (un lavoro lungo da finire)."""
    return centesimi / 100 * 0.6


def tetto(tipo: str) -> float:
    """Quanto puo' costare al massimo un lavoro, in dollari: tolte IVA, commissioni e il di piu' delle ricariche grandi, sotto questo
    non ci si rimette mai. Oltre, lo finiscono i modelli gratuiti (crediti.addebita_dollari)."""
    return tetto_di(LISTINO[tipo])


def euro(centesimi: int) -> str:
    """300 -> «3 €», 60 -> «0,60 €»."""
    return (str(centesimi // 100) if centesimi % 100 == 0 else f"{centesimi / 100:.2f}".replace(".", ",")) + " €"


_DA_RICARICARE: set[str] = set()  # chi e' sceso sotto la soglia: la ricarica parte dal ciclo principale (vedi `con`)


# ------------------------------------------------------------------ i conti, dentro una scrittura sola

def _apri(dati: dict, piano: str) -> tuple[dict, dict]:
    s, c = crediti._stato(dati, piano), dict(dati.get("_credito") or {})
    c.update(da_parte=dict(c.get("da_parte") or {}), mosse=list(c.get("mosse") or []), spesi=dict(c.get("spesi") or {}))
    if (c.get("no") or [""])[0] != crediti._mese():
        c["no"] = [crediti._mese(), 0]
    if (c.get("perso") or [""])[0] != crediti._mese():
        c["perso"] = [crediti._mese(), 0.0]
    return s, c


def _unita(s: dict, c: dict) -> int:
    return int(c.get("finto") or 0) if c.get("prova") else int(s["extra"])


def _metti(s: dict, c: dict, unita: int) -> None:
    if c.get("prova"):
        c["finto"] = max(0, unita)
    else:
        s["extra"] = max(0, unita)


def _mossa(c: dict, id: str, tipo: str, nome: str, centesimi: int, nota: str = "") -> None:
    c["mosse"] = [{"id": id, "t": int(crediti._ora()), "tipo": tipo, "nome": nome[:60], "c": centesimi, "nota": nota}, *c["mosse"]][:60]
    if centesimi:
        gruppo = GRUPPI.get(tipo, SITI)
        c["spesi"][gruppo] = int(c["spesi"].get(gruppo) or 0) + centesimi


def _fai(username: str, funzione):
    piano = crediti._piano(username)
    esito: list = [None]

    def dentro(dati: dict) -> None:
        s, c = _apri(dati, piano)
        esito[0] = funzione(s, c)
        dati["_crediti"], dati["_credito"] = s, c
        if not c.get("prova") and crediti.serve_ricarica(dati, s):
            _DA_RICARICARE.add(username)

    preferenze.aggiorna_interni(username, dentro)
    return esito[0]


async def con(funzione, username: str, *altro):
    """Una delle funzioni qui sotto, fuori dal ciclo principale. Poi, se il credito e' sceso sotto la soglia, la ricarica automatica."""
    esito = await asyncio.to_thread(funzione, username, *altro)
    if username in _DA_RICARICARE:
        _DA_RICARICARE.discard(username)
        if crediti.ricarica_automatica:
            crediti.ricarica_automatica(username)
    return esito


def metti_da_parte(username: str, id: str, tipo: str, nome: str, quanto: int = 0) -> dict:
    """Jack comincia: il prezzo (del listino, o «quanto») esce dal credito e resta da parte. {"ok", "saldo", "manca"} in centesimi; "error" se non e' per i soldi."""
    def fai(s: dict, c: dict) -> dict:
        prezzo, ha = quanto or LISTINO[tipo], _unita(s, c)
        if id in c["da_parte"]:
            return {"ok": True, "saldo": ha // UNITA, "manca": 0}
        # Quelli in corso non si sa ancora quanto costano (consumato): si contano con la stima.
        rischio = c["perso"][1] + sum(STIMA.get(v[2], 0) / 1000 for v in c["da_parte"].values() if len(v) < 5)
        if rischio >= NON_PAGATI_AL_MESE and not c.get("prova"):
            return {"ok": False, "saldo": ha // UNITA, "manca": 0,
                    "error": "Questo mese hai già dei lavori fatti e non tenuti: tienine uno, oppure riprova il mese prossimo."}
        if ha < prezzo * UNITA:
            return {"ok": False, "saldo": ha // UNITA, "manca": prezzo - ha // UNITA}
        _metti(s, c, ha - prezzo * UNITA)
        c["da_parte"][id] = [prezzo, int(crediti._ora()), tipo, nome[:60]]
        return {"ok": True, "saldo": (ha - prezzo * UNITA) // UNITA, "manca": 0}
    return _fai(username, fai)


def consumato(username: str, id: str, dollari: float) -> None:
    """Quanto e' costato a Jack un lavoro che (ancora) non e' pagato. Se poi si paga, `paga` lo toglie."""
    def fai(s: dict, c: dict) -> None:
        c["perso"] = [c["perso"][0], round(c["perso"][1] + max(0.0, dollari), 5)]
        if id in c["da_parte"]:
            c["da_parte"][id] = [*c["da_parte"][id][:4], 1]
    _fai(username, fai)


def paga(username: str, id: str, costo: float = 0.0) -> int:
    """L'utente lo tiene: i soldi da parte sono pagati (una volta sola). Ritorna i centesimi. costo: quello segnato con `consumato`."""
    def fai(s: dict, c: dict) -> int:
        voce = c["da_parte"].pop(id, None)
        if voce:
            c["perso"] = [c["perso"][0], round(max(0.0, c["perso"][1] - costo), 5)]
            _mossa(c, id, voce[2], voce[3], voce[0])
        return voce[0] if voce else 0
    return _fai(username, fai)


def rendi(username: str, id: str, nota: str) -> int:
    """Non si paga: i soldi da parte tornano nel credito. nota: perche' (NOTE); «no» conta tra quelli del mese."""
    def fai(s: dict, c: dict) -> int:
        voce = c["da_parte"].pop(id, None)
        if not voce:
            return 0
        _metti(s, c, _unita(s, c) + voce[0] * UNITA)
        _mossa(c, id, voce[2], voce[3], 0, nota)
        if nota == "no":
            c["no"] = [c["no"][0], c["no"][1] + 1]
        return voce[0]
    return _fai(username, fai)


def spendi(username: str, id: str, tipo: str, nome: str) -> dict:
    """Si paga subito (una modifica in piu', un mese di sito vivo), una volta sola per id: {"ok", "saldo", "manca"}."""
    def fai(s: dict, c: dict) -> dict:
        prezzo, ha = LISTINO[tipo], _unita(s, c)
        if any(m["id"] == id and m["c"] for m in c["mosse"]):
            return {"ok": True, "saldo": ha // UNITA, "manca": 0}
        if ha < prezzo * UNITA:
            return {"ok": False, "saldo": ha // UNITA, "manca": prezzo - ha // UNITA}
        _metti(s, c, ha - prezzo * UNITA)
        _mossa(c, id, tipo, nome, prezzo)
        return {"ok": True, "saldo": (ha - prezzo * UNITA) // UNITA, "manca": 0}
    return _fai(username, fai)


def riprendi(username: str, id: str, nota: str = "serve") -> int:
    """Un lavoro gia' pagato che non e' servito, o una modifica non riuscita: i soldi tornano. 0 se non si puo' (gia' reso, o
    finiti i «no» del mese)."""
    def fai(s: dict, c: dict) -> int:
        voce = next((m for m in c["mosse"] if m["id"] == id and m["c"]), None)
        if not voce or (nota == "serve" and c["no"][1] >= NO_AL_MESE):
            return 0
        reso, gruppo = voce["c"], GRUPPI.get(voce["tipo"], SITI)
        _metti(s, c, _unita(s, c) + reso * UNITA)
        c["spesi"][gruppo] = max(0, int(c["spesi"].get(gruppo) or 0) - reso)
        c["mosse"] = [{**m, "c": 0, "nota": nota} if m is voce else m for m in c["mosse"]]
        if nota == "serve":
            c["no"] = [c["no"][0], c["no"][1] + 1]
        return reso
    return _fai(username, fai)


def segna(username: str, id: str, tipo: str, nome: str, nota: str) -> None:
    """Un lavoro che non e' costato niente (compreso nel piano, gratis, non piaciuto): si vede lo stesso tra gli ultimi."""
    _fai(username, lambda s, c: _mossa(c, id, tipo, nome, 0, nota))


def no_dal_piano(username: str, quante: int) -> bool:
    """Un lavoro compreso nel piano che non e' piaciuto: l'uso torna indietro (fino a NO_AL_MESE volte al mese)."""
    def fai(s: dict, c: dict) -> bool:
        if c["no"][1] >= NO_AL_MESE:
            return False
        c["no"] = [c["no"][0], c["no"][1] + 1]
        unita = min(quante, max(0, int((NON_PAGATI_AL_MESE - c["perso"][1]) * 1000)))  # torna fino a quello che Jack puo' perderci
        c["perso"] = [c["perso"][0], round(c["perso"][1] + unita / 1000, 5)]
        s["batteria_usata"] = max(0.0, s["batteria_usata"] - unita)
        s["settimana_usati"] = max(0, int(s["settimana_usati"]) - unita)
        s["giorno_usati"] = max(0, int(s.get("giorno_usati") or 0) - unita)
        return True
    return _fai(username, fai)


# ------------------------------------------------------------------ come si paga un lavoro

def si_vende() -> bool:
    """I lavori hanno un prezzo adesso? Solo coi pagamenti accesi e il cervello migliore disponibile. Con la chiave di prova di Stripe
    su Jack online no: vedrebbero tutti un prezzo che nessuno puo' pagare."""
    from . import pagamenti, provider_claude  # qui dentro: pagamenti usa crediti
    return pagamenti.attivi() and not pagamenti._solo_prove_per("") and provider_claude.acceso(chi_paga=True)


def in_prova(dati: dict) -> bool:
    return bool((dati.get("_credito") or {}).get("prova"))


def offerta(username: str, tipo: str) -> dict:
    """Come si paga questo lavoro adesso: {"come": "gratis" | "piano" | "paga", "prezzo", "saldo", "percento", "no": quanti restano}."""
    dati = preferenze.interni(username)
    senza = piani._senza_limiti(username)
    piano = "max" if senza else crediti._piano(username)
    s, c = _apri(dati, piano)
    fuori = {"come": "paga", "prezzo": LISTINO[tipo], "saldo": _unita(s, c) // UNITA, "percento": 0, "no": max(0, NO_AL_MESE - c["no"][1])}
    if senza and c.get("prova"):
        return fuori
    if senza:
        return {**fuori, "come": "piano"}
    if not si_vende():
        return {**fuori, "come": "gratis"}
    chi = crediti._chi(username) or {}
    if chi.get("claude") and int(chi.get("disponibili") or 0) >= STIMA[tipo]:
        return {**fuori, "come": "piano", "percento": max(1, round(100 * STIMA[tipo] / crediti.CREDITI[piano]["settimana"]))}
    return fuori


# ------------------------------------------------------------------ il sito della settimana di chi ha Gratis (gratis.py)

def _siti(c: dict) -> list:
    """[settimana, i siti presi, quanti dollari sono costati]: quella di adesso."""
    voce = list(c.get("siti") or [])
    return voce if len(voce) == 3 and voce[0] == crediti._settimana() else [crediti._settimana(), [], 0.0]


def _siti_della_settimana(c: dict) -> list[str]:
    return list(_siti(c)[1])


def costato_sito(username: str, dollari: float) -> None:
    """Il sito della settimana e' costato questo (crediti.addebita_dollari, a ogni passo: anche un riavvio a meta' non lo perde)."""
    def fai(s: dict, c: dict) -> None:
        voce = _siti(c)
        c["siti"] = [voce[0], voce[1], round(float(voce[2]) + dollari, 5)]
    _fai(username, fai)


def resta_al_sito(username: str, modifica: bool = False) -> float:
    """Dollari che questa settimana possono ancora andare nel suo sito, contando anche i tentativi non riusciti; la modifica ha i suoi."""
    from . import gratis
    costati = float(_siti(preferenze.interni(username).get("_credito") or {})[2])
    if modifica:
        return max(0.0, min(gratis.TETTO_MODIFICA, gratis.TETTO_SITO + gratis.TETTO_MODIFICA - costati))
    return max(0.0, gratis.TETTO_SITO - costati)


def sito_compreso(username: str, id: str) -> bool:
    """Questo sito (o pagina) lo fa il cervello migliore senza pagare? Uno a settimana col Gratis a gradini, finche' ci sono i soldi del
    mese. Quello gia' cominciato resta suo anche dopo."""
    from . import gratis
    if not username or not gratis.acceso() or piani._senza_limiti(username) or crediti._piano(username) != "gratis_gradini":
        return False
    fatti = _siti_della_settimana(preferenze.interni(username).get("_credito") or {})
    return id in fatti or len(fatti) < gratis.SITI_A_SETTIMANA and gratis.siti_aperti()


def prendi_sito(username: str, id: str) -> bool:
    """Lo comincia adesso. False se nel frattempo se n'e' preso un altro (due schede aperte)."""
    from . import gratis

    def fai(s: dict, c: dict) -> bool:
        fatti = _siti_della_settimana(c)
        if id not in fatti:
            if len(fatti) >= gratis.SITI_A_SETTIMANA:
                return False
            c["siti"] = [crediti._settimana(), [*fatti, id], _siti(c)[2]]
        return True
    return sito_compreso(username, id) and _fai(username, fai)


def lascia_sito(username: str, id: str) -> None:
    """Non e' riuscito: il sito della settimana torna libero."""
    def fai(s: dict, c: dict) -> None:
        c["siti"] = [crediti._settimana(), [x for x in _siti_della_settimana(c) if x != id], _siti(c)[2]]
    _fai(username, fai)


# ------------------------------------------------------------------ a limite finito: «Continua subito» e «Finiscilo adesso»

def _continua(username: str, dati: dict) -> tuple[int, int] | None:
    """Prezzo e uso in piu' per il suo piano; None se non lo puo' comprare: Gratis, prove, piani regalati, o se non si vende.
    Chi ha Jack da un Team pagato lo compra come con Plus, col credito suo: la scorta del Team non si tocca."""
    if piani._senza_limiti(username):
        return CONTINUA["plus"] if in_prova(dati) else None
    piano = crediti._piano(username)
    if not si_vende():
        return None
    if piani.piano_abbonamento(dati.get("_abbonamento")) == piano:
        return CONTINUA.get(piano)
    from . import team_pagamenti
    return CONTINUA["plus"] if dati.get("_team") and not crediti.del_gratis(piano) and team_pagamenti.col_team_pagato(username) else None


def per_continuare(username: str) -> dict | None:
    """Per la scheda del limite (static/limite.js): quanto costa continuare subito e i lavori fermi che si possono finire. None se
    il limite non e' finito o non c'e' niente da comprare."""
    dati = preferenze.interni(username)
    voce = _continua(username, dati)
    if not voce or not crediti.fermo(username):
        return None
    from . import lavori
    fuori = {"prezzo": voce[0], "lavori": lavori.da_finire(username)}
    if dati.get("_team") and not piani._senza_limiti(username) and piani.dal_team(username):
        fuori["dal_team"] = True   # la scheda dice che lo paga lui, non il Team
    return fuori


def continua(username: str) -> dict:
    """«Continua subito»: {"ok", "saldo", "manca"}. Se il limite non e' finito (due tocchi, o e' appena ripartito) non si paga niente."""
    voce = _continua(username, preferenze.interni(username))
    if not voce:
        return {"ok": False, "saldo": 0, "manca": 0, "error": "Per ora non si può."}
    (prezzo, quanto), piano, venduto = voce, crediti._piano(username), [0]

    def fai(s: dict, c: dict) -> dict:
        ha, finto = _unita(s, c), float(c.get("limite_finto") or 0) > crediti._ora()
        if not (finto if c.get("prova") else crediti._fermo(s, piano)):
            return {"ok": True, "saldo": ha // UNITA, "manca": 0}
        if ha < prezzo * UNITA:
            return {"ok": False, "saldo": ha // UNITA, "manca": prezzo - ha // UNITA}
        _metti(s, c, ha - prezzo * UNITA)
        if c.get("prova"):
            c["limite_finto"] = 0
        else:
            s["in_piu"] = s["in_piu_di"] = crediti.in_piu(s) + quanto
            venduto[0] = quanto
        _mossa(c, f"continua-{crediti._ora():.3f}", "continua", "Continua subito", prezzo)
        return {"ok": True, "saldo": (ha - prezzo * UNITA) // UNITA, "manca": 0}
    esito = _fai(username, fai)
    if venduto[0]:
        _segna_venduto(venduto[0])
    return esito


def _segna_venduto(quanto: int) -> None:
    """Chi compra altro uso alza il tetto di spesa del mese (abbonati.py): se no pagava, e rispondevano i modelli gratuiti."""
    def fai(d: dict) -> None:
        mesi = {**(d.get("_mesi") or {})}
        mesi[crediti._mese()] = int(mesi.get(crediti._mese()) or 0) + quanto
        d["_mesi"] = dict(sorted(mesi.items())[-2:])
    preferenze.aggiorna_interni("_uso_in_piu", fai)


def uso_venduto() -> int:
    """L'uso in piu' comprato da tutti questo mese e quello prima (non scade: puo' essere usato adesso)."""
    questo = crediti._adesso().replace(day=1)
    buoni = {questo.strftime("%Y-%m"), (questo - timedelta(days=1)).strftime("%Y-%m")}
    return sum(int(v) for k, v in (preferenze.interni("_uso_in_piu").get("_mesi") or {}).items() if k in buoni)


def imposta_limite_finto(username: str, acceso: bool) -> bool:
    """Solo mentre si prova Jack come un cliente: per mezz'ora il limite e' come finito, e i lavori lunghi in corso si fermano."""
    fino = crediti._ora() + 1800 if acceso else 0

    def fai(s: dict, c: dict) -> bool:
        if c.get("prova"):
            c["limite_finto"] = fino
        return bool(c.get("prova"))
    fatto = piani._senza_limiti(username) and _fai(username, fai)
    if fatto and acceso:
        from . import lavori
        lavori.ferma_per_prova(username, fino)
    return bool(fatto)


def pacchetti() -> list[dict]:
    """Le ricariche, in centesimi: quanto si paga e quanto credito si riceve."""
    return [{"paga": p["centesimi"], "da": p["crediti"] // UNITA} for p in crediti.PACCHETTI]


def breve(username: str) -> dict:
    """Per la pastiglia in alto nella chat, il riquadro dell'uso e «Aggiungi credito»: arriva con l'account e con /api/uso.
    Il saldo si vede se c'e' del credito o se si puo' ricaricare."""
    if not username:
        return {"saldo": 0, "mostra": False}
    senza = piani._senza_limiti(username)
    s, c = _apri(preferenze.interni(username), "max" if senza else crediti._piano(username))
    ha, prova = _unita(s, c) // UNITA, bool(c.get("prova"))
    return {"saldo": ha, "mostra": prova or (not senza and (ha > 0 or si_vende())), "prova": prova, "pacchetti": pacchetti()}


# ------------------------------------------------------------------ la pagina Credito e le sue scelte

def stato(username: str) -> dict:
    dati = preferenze.interni(username)
    senza = piani._senza_limiti(username)
    piano = "max" if senza else crediti._piano(username)
    s, c = _apri(dati, piano)
    ha, r = _unita(s, c) // UNITA, crediti.ricarica(dati)
    parte = max(ha, int(c.get("partenza_finta" if c.get("prova") else "partenza") or 0) // UNITA)
    from . import pagamenti
    prova = bool(c.get("prova"))
    comprati = c.get("finte") or [] if prova else [{"t": a.get("quando") or "", "c": int(a.get("centesimi") or 0)} for a in dati.get("_acquisti") or [] if isinstance(a, dict)]
    return {
        "saldo": ha, "da_parte": sum(v[0] for v in c["da_parte"].values()),
        "usato": round(100 * (1 - ha / parte)) if parte else 0,
        "vende": prova or si_vende(), "ricariche": prova or pagamenti.si_compra(username) or bool(pagamenti.attivi() and r.get("attiva")),
        "listino": LISTINO, "pacchetti": pacchetti(),
        "piano": piano if piano in piani.ORDINE else "plus", "senza_limiti": senza, "prova": prova,
        "continua": (_continua(username, dati) or (0,))[0], "limite_finto": bool(prova and crediti.limite_finto(username)),
        "no": max(0, NO_AL_MESE - c["no"][1]),
        "spesi": sorted(([k, v] for k, v in c["spesi"].items() if v), key=lambda x: -x[1]),
        "lavori": [{"t": m["t"], "nome": m["nome"], "c": m["c"], "nota": NOTE.get(m["nota"], "")} for m in c["mosse"][:20]],
        "massimo": int(r.get("massimo") or 0), "massimi": MASSIMI, "ricaricato": sum(a["c"] for a in comprati) if prova else int(r.get("speso") or 0),
        "auto": bool(r.get("attiva")) and not prova, "auto_euro": int(r["euro"]), "auto_soglia": int(r["soglia"]) // UNITA,
        "auto_errore": "" if prova else r.get("errore") or "",
        "acquisti": comprati[::-1],
        "ricevute": not prova and pagamenti.attivi() and bool((dati.get("_stripe") or {}).get("cliente")),  # le ricevute vere: pagamenti.pagati
    }


def imposta_massimo(username: str, euro: int) -> bool:
    """«Al massimo ogni mese»: vale per le ricariche a mano e per quelle automatiche. 0 = nessun massimo."""
    if isinstance(euro, bool) or euro not in MASSIMI:
        return False

    def metti(dati: dict) -> None:
        r = crediti.ricarica(dati)
        r["massimo"] = euro if euro or not r.get("attiva") else MASSIMO_CON_RICARICA  # la ricarica automatica ne vuole sempre uno
        r.update(tetto=r["massimo"] or MASSIMO_CON_RICARICA, avviso_tetto=False)
        dati[crediti._RICARICA] = r
    preferenze.aggiorna_interni(username, metti)
    return True


def imposta_prova(username: str, accesa: bool) -> bool:
    """Solo chi amministra Jack: lo vede come un cliente, coi prezzi e con soldi finti. Spegnendola tutto torna com'era."""
    if not piani._senza_limiti(username):
        return False

    def metti(dati: dict) -> None:
        c = {k: v for k, v in (dati.get("_credito") or {}).items() if k not in ("da_parte", "mosse", "spesi", "no", "finte", "limite_finto")}
        c.update(prova=bool(accesa), finto=FINTI * UNITA if accesa else 0, partenza_finta=FINTI * UNITA)
        dati["_credito"] = c
    preferenze.aggiorna_interni(username, metti)
    return True


def ricarica_finta(username: str, pacchetto: int) -> bool:
    """Una ricarica con soldi finti, solo in prova."""
    if isinstance(pacchetto, bool) or not isinstance(pacchetto, int) or not 0 <= pacchetto < len(crediti.PACCHETTI):
        return False

    def fai(s: dict, c: dict) -> bool:
        if not c.get("prova"):
            return False
        c["finto"] = int(c.get("finto") or 0) + crediti.PACCHETTI[pacchetto]["crediti"]
        c["partenza_finta"] = c["finto"]
        c["finte"] = [*(c.get("finte") or []), {"t": datetime.now(timezone.utc).isoformat(), "c": crediti.PACCHETTI[pacchetto]["centesimi"]}][-40:]
        return True
    return bool(_fai(username, fai))


def scaduti(username: str, giorni: int = 7) -> list[str]:
    """I lavori finiti da piu' di una settimana che nessuno ha tenuto: i soldi tornano nel credito. Ritorna quali."""
    prima = crediti._ora() - giorni * 86400
    voci = ((preferenze.interni(username).get("_credito") or {}).get("da_parte") or {}).items()
    return [id for id, v in voci if v[1] < prima and rendi(username, id, "tempo")]
