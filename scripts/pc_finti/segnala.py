"""Su GitHub un controllo andato male si legge subito, senza aspettare che finiscano gli altri computer finti: diventa un avviso
del lavoro (api.github.com/repos/…/check-runs/<lavoro>/annotations). GitHub ne tiene dieci per lavoro."""
import os


def _netto(testo, titolo=False) -> str:
    t = str(testo).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return t.replace(":", "%3A").replace(",", "%2C") if titolo else t


def male(nome, extra="") -> None:
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::error title={_netto(nome, True)}::{_netto(str(extra)[:3000] or '-')}", flush=True)


def nota(nome, testo) -> None:
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::notice title={_netto(nome, True)}::{_netto(testo)}", flush=True)
