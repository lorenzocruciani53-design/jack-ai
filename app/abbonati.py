"""Quanto possono costare al massimo, questo mese, tutti quelli che pagano: il tetto di spesa del cervello a pagamento
(provider_claude.tetto_mese) cresce di altrettanto. Cosi' chi ha pagato ha sempre il suo uso, e oltre non si spende."""
from calendar import monthrange
from datetime import datetime, timezone

from . import credito, crediti, piani, preferenze


def settimane_del_mese(adesso: datetime | None = None) -> int:
    """Quante settimane (da lunedi') toccano questo mese: in ognuna un abbonato puo' finire tutto il suo uso."""
    adesso = adesso or crediti._adesso()
    primo = adesso.replace(day=1).weekday()
    return (primo + monthrange(adesso.year, adesso.month)[1] + 6) // 7


def _del_mese(ab: dict, adesso: datetime) -> str | None:
    """Il piano di un abbonamento che vale adesso, o che e' finito questo mese: la sua parte puo' averla gia' usata. Chi si e' abbonato
    durante la prova no: paga quando finisce, e fino ad allora non alza il tetto (come il Team in prova)."""
    if ab.get("stato") == "trialing":
        return None
    if piano := piani.piano_abbonamento(ab, adesso):
        return piano
    fine = piani._data(ab.get("fine"))
    inizio = adesso.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return ab["piano"] if ab.get("piano") in piani.ORDINE[1:] and fine and inizio <= fine <= adesso else None


def _dei_team() -> tuple[int, int]:
    """I crediti dei Team che pagano: ogni settimana (la scorta e i posti potenziati), e quelli comprati in piu' che restano."""
    from . import team, team_pagamenti
    a_settimana = una_volta = 0
    for tid in team.tutti_gli_id():
        t = team.leggi(tid)
        ab = (t or {}).get("abbonamento") or {}
        if ab.get("stato") in ("active", "past_due"):
            a_settimana += team_pagamenti.monte_settimana(t) + len(team_pagamenti._coi_posti(t)) * crediti.CREDITI["plus_potenziato"]["settimana"]
            with team.serratura("monte" + tid):
                una_volta += max(0, int(team_pagamenti._leggi_monte(tid).get("extra") or 0))
    return a_settimana, una_volta


def costo_massimo_del_mese() -> float:
    adesso = datetime.now(timezone.utc)
    a_settimana, una_volta = _dei_team()
    a_settimana += sum(crediti.CREDITI[p]["settimana"] for ab in preferenze.abbonamenti() if (p := _del_mese(ab, adesso)))
    una_volta += credito.uso_venduto()  # «Continua subito»
    return round((a_settimana * settimane_del_mese() + una_volta) / crediti.CREDITI_PER_DOLLARO, 2)
