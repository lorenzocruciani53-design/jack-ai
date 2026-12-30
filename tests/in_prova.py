"""Chi aveva una prova gratis in corso il 30/12/2026, quando le prove nuove sono state tolte: la tiene fino alla sua data.

Le prove automatiche che guardano altro (il PC, i documenti del Team, gli allegati...) partono da uno di loro, perche' hanno
bisogno delle funzioni di Plus o di un Team che funziona. Si chiama dopo aver importato l'app. Che un account e un Team nuovi
nascano SENZA prova lo controlla test_niente_prove.py."""
from datetime import datetime, timedelta, timezone


def _tra(giorni: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=giorni)).isoformat()


def account(*nomi: str, giorni: float = 7) -> None:
    """Questi account hanno la prova di Plus in corso."""
    from app import preferenze
    for nome in nomi:
        preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", {"piano": "plus", "iniziata": _tra(giorni - 7), "fino": _tra(giorni)}))


def account_registrati(giorni: float = 7) -> None:
    """Da qui in poi chi si registra ha la prova di Plus in corso."""
    from app import users
    vera = users._registra  # ci passano tutti, anche chi si iscrive dalla pagina

    def registra(username, *a, **k):
        esito = vera(username, *a, **k)
        account(esito["username"], giorni=giorni)
        return esito
    users._registra = registra


def team_creati(giorni: float = 14) -> None:
    """Da qui in poi i Team creati hanno la prova in corso, e la pagina li lascia creare come quando si vende."""
    from app import team
    vera = team.crea

    def crea(*a, **k):
        t = vera(*a, **k)
        return team.cambia(t["id"], lambda x: x.__setitem__("prova_fino", _tra(giorni))) or team.leggi(t["id"])
    team.crea, team.si_crea = crea, lambda _nome: True
