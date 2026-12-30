"""«Avvisami quando apre Plus»: finche' gli abbonamenti non sono aperti (pagamenti.vendita_aperta), chi vuole Plus lo chiede in
Impostazioni › Piano o l'ultimo giorno di prova. Quel giorno riceve un'email sola, e il segno si toglie.

Il numero di chi lo chiede si vede in Gestione: dice quante persone lo prenderebbero davvero (Lorenzo, 30/12/2026)."""
from __future__ import annotations

import sys

from . import config, email_limiti, email_sender, pagamenti, piani, posti, preferenze, users

SEGNO = "_avvisami_plus"
A_GIRO = 20


def chiesto(interni: dict) -> bool:
    return interni.get(SEGNO) is True


def chiedi(username: str, si: bool = True) -> None:
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__(SEGNO, True) if si else d.pop(SEGNO, None))


def quanti() -> int:
    return len(preferenze.utenti_con(SEGNO))


async def manda() -> int:
    """Dal giro di ogni ora (backup.py): se Plus e' aperto, l'email a chi l'aveva chiesta. Quante ne sono partite."""
    import asyncio

    if not pagamenti.vendita_aperta() or not email_sender.servizio_configurato():
        return 0
    partite, rifiutati = 0, []
    for username in (await asyncio.to_thread(preferenze.utenti_con, SEGNO))[:A_GIRO]:
        email = str((await asyncio.to_thread(users.ottieni_utente, username) or {}).get("email") or "")
        gia_pagato = piani.piano_abbonamento((await asyncio.to_thread(preferenze.interni, username)).get("_abbonamento"))
        if email and not gia_pagato:
            try:
                with email_limiti.posto("posto", email):
                    await email_sender.invia_avviso(
                        email, "Plus è aperto", "Plus è aperto",
                        "Ci avevi chiesto di avvisarti: adesso puoi prendere Plus e usare di nuovo Jack Code. Costa 20 € al mese e lo disdici quando vuoi.",
                        link=f"{config.SITE_URL.rstrip('/')}/chat", testo_link="Apri Jack",
                        nota="Lo trovi in Impostazioni › Piano. È l'unica email che ti mandiamo su questo.")
                partite += 1
            except email_limiti.EmailError as exc:
                print(f"[avvisami] email non partita: {exc!r}", file=sys.stderr, flush=True)
                if exc.stato == 400:   # l'indirizzo non va bene: si passa al prossimo
                    rifiutati.append(username)
                    if len(rifiutati) >= posti.RIFIUTI_SOSPETTI and not partite:
                        return 0   # li rifiuta tutti: non sono gli indirizzi, e nessuno perde il suo avviso
                    continue
                if isinstance(exc, email_limiti.TroppeEmail) and not exc.di_tutti:
                    continue   # solo per questa persona: si riprova piu' tardi
                break   # finite per oggi, o il servizio non risponde: si riprova al prossimo giro
        await asyncio.to_thread(chiedi, username, False)
    for username in rifiutati:
        await asyncio.to_thread(chiedi, username, False)
    return partite
