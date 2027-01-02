"""Il gestionale di Jack (Impostazioni › Gestione), solo per chi gestisce Jack (`piani.amministratore`).

- `servizi()`: quali chiavi e servizi sono accesi sul server e cosa non funziona senza.
- `numeri()`: quanti account, nuovi negli ultimi 7 giorni, segnalazioni, e il contatore del Gratis (uso_gratis.py).
- `cerca()` / `scheda()`: trovare un utente e vederne lo stato (mai password, codici o chat).
- `agisci()`: aiutare chi non riesce piu' a entrare (link per la password, esci dappertutto, togli i due
  passaggi, sospendi/riattiva) e togliere una pagina segnalata. Ogni azione finisce nel registro dell'utente: chi, cosa, quando.
  Di un account sospeso si chiudono anche le pagine online e le chat condivise (users.bloccato_da_poco, dove si aprono).
- segnalazioni lette: ricordate sull'account di chi gestisce.
"""
from __future__ import annotations

import asyncio
import os
import re
from datetime import datetime, timedelta, timezone

from . import (accesso_esterno, alexa, archivio, assistenza, collegamento_pc, conferme, config, diretta, dispositivi, due_passaggi, email_limiti,
               email_sender, pagamenti, piani, preferenze, pubblicate, push, segnalazioni, siti_vivi, users)

AZIONI = {
    "link-password": "Mandato il link per una nuova password",
    "esci-ovunque": "Scollegato da tutti i dispositivi",
    "togli-due-passaggi": "Tolta la verifica in due passaggi",
    "sospendi": "Account sospeso",
    "riattiva": "Account riattivato",
    "regala": "Regalato un piano per 30 giorni",
    "togli-regalo": "Tolto il piano regalato",
    "togli-pagina": "Tolta una pagina online",
}
_LINK = re.compile(r"/(app|s)/([\w-]{2,80})")  # il link di una pagina online: arriva con le segnalazioni
GIORNI_REGALO = 30
MAX_REGISTRO = 50


def _c(nome: str) -> bool:
    return bool(os.environ.get(nome, "").strip())


def servizi() -> list[dict]:
    """Ogni servizio: acceso o no, a cosa serve e quali chiavi mettere su Render se manca."""
    from . import foto_top
    voci = [
        ("Database (Supabase)", bool(config.SUPABASE_URL and config.SUPABASE_KEY),
         "Account, chat e impostazioni restano salvati.", "SUPABASE_URL, SUPABASE_KEY", True),
        ("Invio email", bool(email_sender.servizio_configurato()),
         "Codici di sicurezza, password dimenticata, avvisi, copia settimanale, segnalazioni.", "BREVO_API_KEY, EMAIL_MITTENTE", True),
        ("Email di Jack", bool(config.SUPPORTO_EMAIL),
         "Mostrata in Assistenza; ci arrivano idee e problemi.", "SUPPORTO_EMAIL", True),
        ("OpenRouter", bool(config.OPENROUTER_API_KEY), "Il cervello principale gratuito.", "OPENROUTER_API_KEY", True),
        ("Mistral", bool(config.MISTRAL_API_KEY), "Riserva principale gratuita (console.mistral.ai, piano Experiment).",
         "MISTRAL_API_KEY", False),
        ("Groq", bool(config.GROQ_API_KEY), "Trascrizione di audio e video, secondo parere, riserva.", "GROQ_API_KEY", True),
        ("NVIDIA", bool(config.NVIDIA_NIM_API_KEY), "Ragionamento sulle domande difficili, riserva.", "NVIDIA_NIM_API_KEY", True),
        ("Cloudflare AI", bool(config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN),
         "Modifica delle foto, riserva.", "CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN", True),
        ("Google Gemini", bool(config.GOOGLE_API_KEY), "Voci e suoni; riserva solo con GOOGLE_A_PAGAMENTO=1 (fatturazione accesa)."
         if not config.GOOGLE_A_PAGAMENTO else "Voci, suoni e riserva (a pagamento).", "GOOGLE_API_KEY", False),
        ("Claude (a pagamento)", bool(config.ANTHROPIC_API_KEY), "Il cervello forte per i piani a pagamento.", "ANTHROPIC_API_KEY", False),
        ("Archivio dei file (R2)", archivio.attivo(),
         "Allegati grandi per piano (video di un'ora, 500 MB). Senza: 20 MB al massimo.", "R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY", True),
        ("Pagamenti (Stripe)", pagamenti.attivi(),
         "Abbonamenti e credito." + (" Ci sono le chiavi ma mancano i dati di chi vende." if pagamenti.manca_venditore() else ""),
         "STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, TITOLARE_INDIRIZZO, TITOLARE_PIVA", False),
        ("Notifiche push", push.disponibile(), "Promemoria e avvisi sul telefono.", "VAPID_PRIVATE_KEY_PEM", True),
        ("Notifiche dell'app Android", bool(config.FIREBASE_SERVICE_ACCOUNT),
         "Promemoria e «Jack ti chiama» come una chiamata vera, anche ad app chiusa.", "FIREBASE_SERVICE_ACCOUNT", False),
        ("Accesso con Google", accesso_esterno.attivo("google"), "Il pulsante «Continua con Google».", "GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET", True),
        ("Accesso con Apple", accesso_esterno.attivo("apple"), "Il pulsante «Continua con Apple».", "APPLE_CLIENT_ID, APPLE_TEAM_ID, APPLE_KEY_ID, APPLE_PRIVATE_KEY", False),
        ("FLUX 3.1 (foto, a pagamento)", foto_top.acceso(foto_top.FLUX) and not foto_top.problema(foto_top.FLUX),
         foto_top.problema(foto_top.FLUX) or "Le foto di tutti i giorni da Plus in su, 1,5 centesimi l'una.", "BFL_API_KEY", False),
        ("ChatGPT Immagini (foto, a pagamento)", foto_top.acceso(foto_top.GPT) and not foto_top.problema(foto_top.GPT),
         foto_top.problema(foto_top.GPT) or "Scritte, loghi, il massimo della qualità e le modifiche alle foto da Plus in su.", "OPENAI_API_KEY", False),
        ("Immagini senza logo", bool(config.POLLINATIONS_API_KEY), "Immagini più grandi e senza il logo di Pollinations.", "POLLINATIONS_API_KEY", False),
        ("Alexa", alexa.attivo(), "«Alexa, apri Jack».", "ALEXA_SKILL_ID, ALEXA_CLIENT_SECRET", False),
    ]
    return [{"nome": n, "acceso": bool(a), "serve": s, "chiavi": k, "importante": i} for n, a, s, k, i in voci]


def _posti() -> dict:
    """Quante persone nuove possono entrare adesso (None: nessun limite) e quante aspettano."""
    from . import posti
    try:
        return {"liberi": posti.liberi(), "in_lista": posti.quanti_aspettano()}
    except Exception:  # noqa: BLE001 - database irraggiungibile: il resto si mostra lo stesso
        return {"liberi": None, "in_lista": None}


def numeri() -> dict:
    settimana = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    try:
        totale, nuovi = users.conta(), users.conta(settimana)
    except Exception:  # noqa: BLE001
        totale = nuovi = None
    try:
        recenti = segnalazioni.elenco(200)
    except Exception:  # noqa: BLE001
        recenti = []
    from . import avvisami, gratis, provider_claude, uso_gratis
    try:
        aspettano_plus = avvisami.quanti()
    except Exception:  # noqa: BLE001
        aspettano_plus = None
    try:
        aspettano_apertura = segnalazioni.quanti_aspettano()
    except Exception:  # noqa: BLE001
        aspettano_apertura = None
    s = provider_claude.spesa()
    return {"utenti": totale, "nuovi_7_giorni": nuovi,
            "posti": _posti(), "aspettano_plus": aspettano_plus, "aspettano_apertura": aspettano_apertura,
            "segnalazioni_7_giorni": sum(1 for s in recenti if str(s.get("creata_at") or "") >= settimana),
            "spesa_mese": round(s["paganti"], 2), "tetto_mese": s["tetto"],
            "spesa_prove": round(s["prove"], 2), "tetto_prove": s["tetto_prove"], "gratis": uso_gratis.stato(), "gradini": gratis.stato()}


def _riga(u: dict) -> dict:
    return {"username": u.get("username"), "email": u.get("email") or "", "creato": u.get("created_at") or "",
            "sospeso": users.e_bloccato(u)}


def cerca(testo: str) -> list[dict]:
    """Per nome, per email o incollando il link di una pagina online (di chi e'?)."""
    if pagina := _LINK.search(testo or ""):
        di_chi = (pubblicate if pagina[1] == "app" else siti_vivi).di_chi(pagina[2])
        utente = users.ottieni_utente(di_chi) if di_chi else None
        return [_riga(utente)] if utente else []
    return [_riga(u) for u in users.cerca(testo, 25)]


def _pagine(username: str) -> list[dict]:
    """Quello che ha online: app, pagine e siti accesi."""
    return ([{"id": f"app/{a['id']}", "titolo": a["titolo"], "url": config.INDIRIZZO_APP + a["url"]} for a in pubblicate.elenca(username)]
            + [{"id": s["percorso"].strip("/"), "titolo": s["nome"], "url": config.INDIRIZZO_APP + s["percorso"]}
               for s in siti_vivi.elenco(username) if s["acceso"]])


def _togli_pagina(username: str, pagina: str) -> str:
    """Il link smette subito di funzionare. Ritorna cos'era."""
    trovata = next((p for p in _pagine(username) if p["id"] == pagina), None)
    tipo, _, nome = pagina.partition("/")
    if not trovata or not (pubblicate.ritira if tipo == "app" else siti_vivi.togli)(username, nome):
        raise ValueError("Questa pagina non è più online.")
    return f"«{trovata['titolo']}» ({trovata['url']})"


def scheda(username: str) -> dict | None:
    profilo = users.ottieni_utente(username)
    if not profilo:
        return None
    q = assistenza._quadro(username)
    problemi = assistenza.controllo(username, q)
    interni = preferenze.interni(username)
    return {
        **_riga(profilo),
        "email_confermata": users.email_confermata(profilo),
        "email_in_attesa": profilo.get("email_in_attesa") or "",
        "accesso": [x for x, ok in (("password", users.ha_password(profilo)), ("Google", bool(profilo.get("google_sub"))),
                                    ("Apple", bool(profilo.get("apple_sub")))) if ok],
        "piano": piani.NOMI.get(q["piano"], q["piano"]),
        # Le righe sullo stato (i problemi sono gia' nelle schede sopra).
        "stato": [r for r in assistenza._stato_testo(username, q, problemi).splitlines() if r.startswith("- ") and "controllo" not in r],
        "problemi": problemi,
        "due_passaggi": q["due_passaggi"],
        "dispositivi": [{"nome": d.get("nome") or "Dispositivo", "ultimo": d.get("ultimo") or ""}
                        for d in dispositivi.elenco(username, None)],
        "registro": list(reversed(interni.get("_registro_gestione") or []))[:20],
        "regalo": piani.piano_regalato(interni) or "",
        "pagine": _pagine(username),
        "segnalazioni": [{"tipo": s.get("tipo"), "testo": s.get("testo"), "quando": s.get("creata_at")}
                         for s in segnalazioni.elenco(10, username=username)],
    }


def _annota(username: str, chi: str, azione: str, nota: str = "") -> None:
    voce = {"quando": datetime.now(timezone.utc).isoformat(), "chi": chi, "azione": AZIONI.get(azione, azione), "nota": nota}

    def metti(d: dict) -> None:
        d["_registro_gestione"] = ((d.get("_registro_gestione") or []) + [voce])[-MAX_REGISTRO:]

    preferenze.aggiorna_interni(username, metti)
    print(f"[gestione] {chi} -> {username}: {voce['azione']} {nota}".strip())


async def _esci_ovunque(username: str) -> int:
    """Fuori tutto quello che entra nell'account: i dispositivi (anche mai segnati), i PC collegati e Alexa."""
    n = await asyncio.to_thread(dispositivi.chiudi_tutte, username)
    n += await asyncio.to_thread(alexa.scollega, username)
    diretta.stacca(username)
    return n + await collegamento_pc.revoca_tutti(username)


async def agisci(chi: str, username: str, azione: str, base: str = "", piano: str = "", pagina: str = "") -> str:
    """Esegue l'azione e ritorna cosa e' successo (per chi gestisce). ValueError se non si puo'."""
    profilo = users.ottieni_utente(username)
    if not profilo:
        raise ValueError("Utente non trovato.")
    if azione not in AZIONI:
        raise ValueError("Azione sconosciuta.")
    if username == chi and azione in ("sospendi", "esci-ovunque", "togli-due-passaggi"):  # la sua: dalle impostazioni, con password e codice
        raise ValueError("Non su te stesso: usa le tue impostazioni.")
    nota = ""
    if azione == "link-password":
        if not profilo.get("email"):
            raise ValueError("L'account non ha un'email: non c'è dove mandare il link.")
        if not email_sender.servizio_configurato():
            raise ValueError("L'invio delle email non è attivo sul server (BREVO_API_KEY ed EMAIL_MITTENTE).")
        with email_limiti.posto("gestione", profilo["email"]):  # lo chiede chi gestisce Jack: parte anche a email del giorno finite
            prima, token = users.link_di(username, *users.LINK_PASSWORD), users.genera_reset(username)
            try:
                await email_sender.invia_email_reset(profilo["email"], f"{(base or config.SITE_URL).rstrip('/')}/reset-password/{token}")
            except email_sender.EmailError as exc:
                if not exc.forse:  # non e' partita: vale ancora il link di prima
                    users.rimetti_link(username, prima, token)
                raise
        nota = f"a {profilo['email']}"
        esito = f"Link mandato a {profilo['email']}: vale un'ora."
    elif azione == "esci-ovunque":
        n = await _esci_ovunque(username)
        esito = f"Scollegato da {n} {'dispositivo' if n == 1 else 'dispositivi'}."
    elif azione == "togli-due-passaggi":
        if not due_passaggi.attivo(username):
            raise ValueError("La verifica in due passaggi è già spenta.")
        due_passaggi.spegni(username)
        conferme.avvisa(username, "due-passaggi-assistenza", base)  # chi non l'ha chiesto deve saperlo subito
        esito = "Verifica in due passaggi tolta: ora entra solo con la password."
    elif azione == "sospendi":
        users.imposta_stato(username, "bloccato")
        n = await _esci_ovunque(username)
        esito = f"Account sospeso e scollegato da {n} {'dispositivo' if n == 1 else 'dispositivi'}."
    elif azione == "regala":
        if piano not in piani.ORDINE[1:]:
            raise ValueError("Scegli Plus, Pro o Max.")
        fino = datetime.now(timezone.utc) + timedelta(days=GIORNI_REGALO)
        preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_piano_regalato", {
            "piano": piano, "fino": fino.isoformat(), "da": chi}))
        nota = f"{piani.NOMI[piano]} fino al {fino.strftime('%d/%m/%Y')}"
        esito = f"{piani.NOMI[piano]} regalato fino al {fino.strftime('%d/%m/%Y')}: vale da subito, senza riavviare niente."
    elif azione == "togli-regalo":
        if not piani.piano_regalato(preferenze.interni(username)):
            raise ValueError("Non ha un piano regalato.")
        preferenze.aggiorna_interni(username, lambda d: d.pop("_piano_regalato", None))
        esito = "Piano regalato tolto."
    elif azione == "togli-pagina":
        nota = await asyncio.to_thread(_togli_pagina, username, pagina)
        esito = "Pagina tolta: il link non funziona più."
    else:  # riattiva
        users.imposta_stato(username, "attivo")
        esito = "Account riattivato: può entrare di nuovo."
    _annota(username, chi, azione, nota)
    return esito


def segnalazioni_con_lette(chi: str, tipo: str = "") -> list[dict]:
    lette = set(preferenze.interni(chi).get("_segnalazioni_lette") or [])
    return [{**s, "letta": s.get("id") in lette} for s in segnalazioni.elenco(150, tipo)]


def segna_letta(chi: str, sid: str, letta: bool) -> None:
    def metti(d: dict) -> None:
        lette = [x for x in d.get("_segnalazioni_lette") or [] if x != sid]
        d["_segnalazioni_lette"] = (lette + [sid])[-1000:] if letta else lette

    preferenze.aggiorna_interni(chi, metti)
