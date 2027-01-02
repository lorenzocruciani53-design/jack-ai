"""«Quanto ho speso a novembre?», con il foglio delle spese allegato in chat: il conto lo fa il programma, l'AI lo racconta (1/1/2027).

Per i file del PC i conti e i confronti si facevano gia' (medie.py, che_e_cambiato.py, codici_in_comune.py, allergia.py); per un file allegato in chat l'AI sommava a mente quaranta righe.
- note(): quello che si puo' contare o confrontare nei documenti appena allegati, da mettere sotto al loro testo;
- di_prima(): la stessa cosa quando i documenti stanno qualche messaggio piu' su («e a dicembre?»).
Un documento letto solo in parte non si conta: una somma di meta' foglio e' una bugia. Solo regole, niente da chiamare."""
from __future__ import annotations

import contextlib
from datetime import date

from . import allergia, che_e_cambiato, codici_giusti, codici_in_comune, compleanni, entro_giorni, medie, per_gruppo

PESO = 6_000_000         # un foglio piu' pesante non si apre una seconda volta
LUNGO = 400_000          # lettere di un documento
QUANTI = 8
LUNGA = 12_000           # lettere di tutti i conti insieme
DIETRO = 12              # messaggi piu' su dove cercare gli allegati di prima


class Documento:
    __slots__ = ("nome", "testo", "dati", "a_meta")

    def __init__(self, nome: str, testo: str, dati: bytes = b"", a_meta: bool = False):
        self.nome, self.testo, self.a_meta = str(nome or "file"), str(testo or ""), bool(a_meta) or len(str(testo or "")) > LUNGO
        self.dati = dati if isinstance(dati, bytes) and len(dati) <= PESO else b""


def servono(chiesto) -> bool:
    """Chiede un conto o un confronto: se no i documenti non si guardano neanche."""
    t = str(chiesto or "")[:6000]
    return bool(t.strip()) and bool(medie.servono_i_conti(t) or codici_giusti.lo_vuole(t) or che_e_cambiato.vuole(t) or codici_in_comune._RESTANO.search(t) or codici_in_comune._A_CONFRONTO.search(t) or allergia.serve(t)
                                    or entro_giorni.chiede(t) or compleanni._COMPIE.search(t) or compleanni._ETA.search(t) or per_gruppo._CONTA.search(t))


def note(chiesto, documenti: list[Documento], oggi: date | None = None) -> str:
    """I conti e i confronti gia' fatti sui documenti. "" = non ha chiesto niente da contare, o non si e' sicuri."""
    chiesto = str(chiesto or "")[:6000]
    interi, visti = [], {}
    for d in (documenti or [])[:QUANTI]:
        if d.a_meta or not d.testo.strip():
            continue
        visti[d.nome] = visti.get(d.nome, 0) + 1
        interi.append((d.nome if visti[d.nome] == 1 else f"{d.nome} ({visti[d.nome]})", d))
    if not interi or not servono(chiesto):
        return ""
    testi, stato, fuori = {n: d.testo for n, d in interi}, {}, []
    guardano = [lambda: che_e_cambiato.nota(stato, chiesto, testi) if len(testi) == len(documenti) else "", lambda: codici_in_comune.nota(stato, chiesto, testi), lambda: codici_giusti.nota_dei_testi(chiesto, testi), lambda: allergia.nota(stato, chiesto, testi),
                lambda: per_gruppo.nota(stato, chiesto, testi), lambda: entro_giorni.nota(stato, chiesto, testi, oggi), lambda: compleanni.nota(stato, chiesto, testi, oggi)]
    for guarda in guardano:
        with contextlib.suppress(Exception):   # un aiuto in piu' non deve mai far cadere la lettura
            if n := str(guarda() or "").strip():
                fuori.append(n)
    if not any("CONTI GIA' FATTI" in x for x in fuori) and medie.servono_i_conti(chiesto):
        for nome, d in interi:
            with contextlib.suppress(Exception):
                if n := str(medie.tutti(d.testo, d.dati, nome, chiesto)[0] or "").strip():
                    fuori.append(f"(Su «{nome}»)\n{n}" if len(interi) > 1 else n)
    return "\n\n".join(fuori)[:LUNGA]


def di_prima(chiesto, messaggi, leggi) -> str:
    """«E a dicembre quanto ho speso?»: il foglio e' stato allegato prima. leggi(indirizzo) -> il testo salvato, o None."""
    from . import file_allegati
    if not servono(chiesto):
        return ""
    gruppi = file_allegati.nella_chat([m for m in (messaggi or [])[-DIETRO:] if isinstance(m, dict) and m.get("role") == "user"])
    if not gruppi:
        return ""
    quali = gruppi[-1] if len(gruppi[-1]) > 1 or len(gruppi) == 1 or not che_e_cambiato.vuole(chiesto) else gruppi[-2] + gruppi[-1]   # il primo ieri, il secondo adesso: «che cosa cambia?»
    documenti = []
    for nome, url in quali[:QUANTI]:
        with contextlib.suppress(Exception):
            if testo := leggi(url):
                documenti.append(Documento(nome, testo))
    return note(chiesto, documenti)
