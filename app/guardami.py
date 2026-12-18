"""«Guardami e rifallo» — la parte di Jack online.

1. «Guardami»: il PC dell'utente fa una foto a ogni clic e a ogni Invio (app/pc_guardami.py).
2. «Fatto»: le foto vanno a un modello che vede le immagini e scrive la procedura a passi, con le parti che
   cambiano ogni volta (un nome, una data) indicate come tali. La procedura si salva con un nome.
3. «Rifallo»: Jack riceve i passi e li esegue con i suoi strumenti dello schermo, guardando prima di ogni
   clic: non ripete le coordinate a memoria, quindi funziona anche se una finestra si è spostata.

Le procedure stanno accanto alle preferenze dell'utente (niente tabelle nuove). Le foto non si salvano."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from . import preferenze

MASSIME_PROCEDURE = 30
FOTO_AL_MODELLO = 14
MASSIMO_PASSI = 6000


def _nome(nome: str) -> str:
    return " ".join(str(nome or "").split())[:60]


def procedure(username: str) -> dict:
    return preferenze.interni(username).get("_procedure") or {}


def salva(username: str, nome: str, passi: str, pc: str) -> str:
    nome = _nome(nome) or "Procedura"
    if nome.lower() not in {k.lower() for k in procedure(username)} and len(procedure(username)) >= MASSIME_PROCEDURE:
        raise ValueError(f"Hai già {MASSIME_PROCEDURE} procedure: eliminane una prima.")

    def cambia(dati: dict) -> None:
        tutte = {k: v for k, v in (dati.get("_procedure") or {}).items() if k.lower() != nome.lower()}
        tutte[nome] = {"passi": passi[:MASSIMO_PASSI], "pc": pc, "creata": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        dati["_procedure"] = tutte
    preferenze.aggiorna_interni(username, cambia)
    return nome


def trova(username: str, nome: str) -> tuple[str, dict] | None:
    cercato = _nome(nome).lower()
    tutte = procedure(username)
    for k, v in tutte.items():
        if k.lower() == cercato:
            return k, v
    simili = [(k, v) for k, v in tutte.items() if cercato and cercato in k.lower()]
    return simili[0] if len(simili) == 1 else None


def elimina(username: str, nome: str) -> bool:
    trovata = trova(username, nome)
    if not trovata:
        return False
    preferenze.aggiorna_interni(username, lambda d: (d.get("_procedure") or {}).pop(trovata[0], None))
    return True


def elenco_per_jack(username: str) -> str:
    tutte = procedure(username)
    if not tutte:
        return "Non ci sono procedure salvate. Per crearne una: pc_guardami con azione «inizia», l'utente la fa a mano, poi «fine»."
    return "Procedure salvate:\n" + "\n".join(f"- «{k}» (sul PC {v.get('pc') or '?'})" for k, v in tutte.items())


def scegli_foto(foto: list[dict]) -> list[dict]:
    """Al modello vanno al massimo FOTO_AL_MODELLO foto: prima, ultima, e quelle dei clic e degli Invio."""
    if len(foto) <= FOTO_AL_MODELLO:
        return foto
    importanti = [i for i, f in enumerate(foto) if f.get("tipo") in ("clic", "invio")]
    tenute = {0, len(foto) - 1}
    passo = max(1, len(importanti) / (FOTO_AL_MODELLO - 2))
    tenute.update(importanti[round(i * passo)] for i in range(FOTO_AL_MODELLO - 2) if round(i * passo) < len(importanti))
    return [foto[i] for i in sorted(tenute)][:FOTO_AL_MODELLO]


def richiesta_al_modello(foto: list[dict], nome: str, nota: str) -> list[dict]:
    contenuto: list[dict] = [{"type": "text", "text": (
        "Queste sono foto dello schermo di un PC Windows mentre una persona fa a mano un'operazione, in ordine di "
        f"tempo. Il nome che le ha dato: «{nome}». {('Ha detto: ' + nota) if nota else ''}\n"
        "Ogni foto dice cosa è successo: «clic» (il cerchio rosso è dove ha cliccato), «invio» (ha premuto Invio), "
        "«cambio» (lo schermo è cambiato). Scrivi in italiano la PROCEDURA per rifarla, come istruzioni per un "
        "assistente che usa lo stesso PC con mouse e tastiera:\n"
        "- passi numerati, uno per azione: quale programma o sito aprire, su quale pulsante/voce cliccare (con il suo "
        "testo esatto, non le coordinate), cosa scrivere e dove, quali tasti premere;\n"
        "- le parti che cambiano ogni volta (un nome, una data, un importo, un file) scrivile come {NOME DEL DATO} e "
        "alla fine elencale sotto «Da chiedere ogni volta:»;\n"
        "- in fondo una riga «Risultato:» con cosa si vede quando è finita.\n"
        "Niente commenti sulle foto, niente dati personali che non servono. Se le foto non bastano a capire un "
        "passo, scrivi «(non chiaro: chiedere)».")}]
    for i, f in enumerate(foto, 1):
        contenuto.append({"type": "text", "text": f"Foto {i} — {f.get('tipo')} dopo {f.get('t')} s, finestra «{f.get('finestra') or '?'}»"})
        contenuto.append({"type": "image_url", "image_url": {"url": f["img"]}})
    return [{"role": "user", "content": contenuto}]


def pulisci_passi(testo: str) -> str:
    testo = re.sub(r"<think>.*?</think>", "", testo or "", flags=re.S).strip()
    return testo[:MASSIMO_PASSI]


def istruzioni_per_rifare(nome: str, procedura: dict, dati: str) -> str:
    return (f"PROCEDURA «{nome}» (imparata guardando l'utente). Eseguila ADESSO sul PC {procedura.get('pc') or ''} con gli "
            "strumenti dello schermo: prima di ogni clic guarda lo schermo o leggi gli elementi (le finestre possono "
            "essere in un altro punto), clicca per nome con pc_clicca_elemento quando puoi. Se un passo non torna, "
            "fermati e chiedi all'utente. Per le parti tra {graffe} usa questi dati dell'utente: "
            f"{dati or '(nessuno: se ne servono, chiedili prima di cominciare)'}\n\n{procedura.get('passi', '')}")
