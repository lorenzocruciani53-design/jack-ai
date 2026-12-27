"""All'avvio, nei log di Render: le impostazioni che mancano o sono messe male sul server pubblico.

Non ferma niente (quello che non e' pronto resta spento o «In arrivo» da solo): serve a chi gestisce Jack per
accorgersene subito, invece di scoprirlo da un utente. Nessuna chiamata in rete, solo le variabili d'ambiente.
"""
from __future__ import annotations

import os
import sys

from . import config, push


def _c(nome: str) -> str:
    return os.environ.get(nome, "").strip()


def avvisi() -> list[str]:
    """Le cose da sistemare, in parole semplici. Vuota se va tutto bene (o se e' il Jack di casa)."""
    if not config.SERVER_PUBBLICO:
        return []
    fuori: list[str] = []
    if "jack-ai.local" in config.SITE_URL:
        fuori.append("SITE_URL non impostato: i link nelle email e i ritorni dai pagamenti non funzionano.")
    if not config.OPENROUTER_API_KEY:
        fuori.append("OPENROUTER_API_KEY mancante: Jack risponde solo con i servizi di riserva.")
    if not _c("BREVO_API_KEY") and not _c("RESEND_API_KEY"):
        fuori.append("Nessun servizio email (BREVO_API_KEY o RESEND_API_KEY): niente codici di conferma ne' reset password.")
    elif _c("RESEND_API_KEY") and "onboarding@resend.dev" in config.RESEND_FROM_EMAIL:
        fuori.append("RESEND_FROM_EMAIL e' ancora onboarding@resend.dev: le email arrivano solo al proprietario di Resend.")
    stripe = _c("STRIPE_SECRET_KEY")
    if stripe:
        if not _c("STRIPE_WEBHOOK_SECRET"):
            fuori.append("STRIPE_WEBHOOK_SECRET mancante: Jack non saprebbe di rinnovi, rimborsi e contestazioni.")
        if stripe.startswith(("sk_test_", "rk_test_")):
            fuori.append("Stripe con le chiavi di prova: nessun pagamento vero.")
    if config.ANTHROPIC_API_KEY and not _c("CLAUDE_TETTO_MESE"):
        fuori.append("CLAUDE_TETTO_MESE non impostato: la spesa del ragionamento a pagamento si ferma a 15 $ al mese, più quello che possono usare gli abbonati.")
    if not (config.R2_ACCESS_KEY_ID and config.R2_SECRET_ACCESS_KEY):
        fuori.append("Archivio R2 non configurato: gli allegati finiscono nel database (spazio poco) e i limiti per piano restano bassi.")
    if not config.VAPID_PRIVATE_KEY_PEM.strip():
        fuori.append("Chiavi VAPID mancanti: niente notifiche (promemoria compresi).")
    elif not push.disponibile():
        fuori.append("VAPID_PRIVATE_KEY_PEM non e' una chiave leggibile: niente notifiche (promemoria compresi).")
    if config.GOOGLE_API_KEY and not config.GOOGLE_A_PAGAMENTO:
        fuori.append("GOOGLE_API_KEY senza GOOGLE_A_PAGAMENTO: le condizioni di Google non ammettono il livello gratuito "
                     "per utenti europei. Gemini non fa piu' da riserva; voci e suoni lo usano ancora: accendi la "
                     "fatturazione della chiave e metti GOOGLE_A_PAGAMENTO=1, oppure togli la chiave (voci di riserva).")
    if not config.GOOGLE_CLIENT_ID:
        fuori.append("GOOGLE_CLIENT_ID mancante: niente «Accedi con Google» e niente app Google collegate.")
    if not (config.TITOLARE_NOME and config.TITOLARE_INDIRIZZO and config.TITOLARE_PIVA and config.SUPPORTO_EMAIL):
        fuori.append("Dati di chi vende incompleti (TITOLARE_NOME, TITOLARE_INDIRIZZO, TITOLARE_PIVA, SUPPORTO_EMAIL): "
                     "con le chiavi vere di Stripe i pagamenti restano spenti.")
    return fuori


def stampa() -> None:
    for riga in avvisi():
        print(f"[configurazione] {riga}", file=sys.stderr, flush=True)
