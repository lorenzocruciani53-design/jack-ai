"""Pagine legali: privacy, termini, condizioni di vendita."""
from __future__ import annotations

import html
import re
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from . import config, credito, crediti, pagamenti, piani, sito_chiuso
from .web_comune import STATIC

router = APIRouter()


# --- Informativa privacy e termini di servizio --------------------------------------

VERSIONE_LEGALE = "2026-12-30"
_DATA_LEGALE = "2 gennaio 2027"  # chi gestisce Jack nella privacy, la pagina per eliminare l'account; prima: «Avvisami quando apre» sul sito; prima: niente piu' prove gratuite nuove, di Plus e del Team; prima: l'avviso quando apre Plus; la lista d'attesa; i messaggi all'assistenza, anche dal sito; prima: l'anno costa 11 mesi, il passaggio tra mese e anno; prima: allegati e chat col PIN solo a chi non addestra, e i 30 giorni di Anthropic; prima: il posto potenziato del Team vale per una persona alla settimana; prima: il credito e i lavori a prezzo fisso, i siti che si mettono online; prima: la richiesta scritta sul sito e il saluto a chi torna (memoria del browser), il cookie della lingua, il Team su servizi che non conservano; prima: privacy: indirizzo IP, voce, motori di ricerca; Team: la scorta paga tutto, limite a persona, foto standard, posto potenziato; divieto di addestrare altre IA, «Jack può sbagliare» rafforzato, i risultati sono tuoi; app collegate e Team solo a chi non addestra, registro e diario (salute), voce; prima: utenti fuori dall'UE (Regno Unito, Stati Uniti), condizioni di vendita, recesso entro 14 giorni, Stripe, codici di conferma via email, archivio degli allegati e limiti per piano
_PAGINE_LEGALI = {"privacy": "Informativa privacy", "termini": "Termini di servizio", "vendita": "Condizioni di vendita",
                  "team": "Condizioni di Jack Team", "note": "Note legali", "elimina": "Elimina il tuo account"}
_INDIRIZZI = {"privacy": "/privacy", "termini": "/termini", "vendita": "/vendita", "team": "/condizioni-team", "note": "/note-legali",
              "elimina": "/elimina-account"}
# Quello che si legge nei motori di ricerca e quando si manda il link a qualcuno.
_DESCRIZIONI = {
    "privacy": "Quali dati usa Jack, a cosa servono, chi li tratta, per quanto restano e come cancellarli.",
    "termini": "Le regole per usare Jack: account, limiti dei piani, contenuti e responsabilità.",
    "vendita": "Prezzi, rinnovo, disdetta con un clic, rimborsi e recesso entro 14 giorni.",
    "team": "Le condizioni di Jack Team: prezzi, crediti in comune e dati del Team.",
    "note": "Chi gestisce Jack, come contattarlo e di chi sono marchio e contenuti.",
    "elimina": "Come eliminare il tuo account di Jack e i tuoi dati, anche se non riesci più a entrare.",
}


def _dati_titolare(nome: str = "") -> str:
    """«Mario Rossi, Via Roma 1, Roma, partita IVA 012...»: chi gestisce (e vende), con quello che c'e'. nome: se sul
    server non e' scritto chi vende (per la privacy, config.TITOLARE_PRIVACY)."""
    v = pagamenti.venditore()
    parti = [f"<strong>{html.escape(v['nome'] or nome or 'il gestore di Jack')}</strong>"]
    if v["indirizzo"]:
        parti.append(html.escape(v["indirizzo"]))
    if v["piva"]:  # senza partita IVA non si scrive niente: dire «persona fisica» lo deve decidere chi vende
        parti.append(f"partita IVA {html.escape(v['piva'])}")
    if v["pec"]:
        parti.append(f"PEC {html.escape(v['pec'])}")
    if v["rea"]:
        parti.append(f"REA {html.escape(v['rea'])}")
    return ", ".join(parti)


def _scheda_titolare() -> str:
    """Note legali: chi gestisce Jack, voce per voce. Quello che manca si dice apertamente (in registrazione)."""
    v = pagamenti.venditore()
    righe = [("Gestore del servizio", v["nome"] or config.TITOLARE_PRIVACY), ("Sede", v["indirizzo"]), ("Partita IVA", v["piva"]),
             ("PEC", v["pec"]), ("Numero REA", v["rea"])]
    voci = "".join(f"<li><strong>{n}:</strong> {html.escape(x)}</li>" for n, x in righe if x)
    if v["email"]:
        e = html.escape(v["email"])
        voci += f'<li><strong>Email:</strong> <a href="mailto:{e}">{e}</a></li>'
    if not (v["piva"] and v["indirizzo"]):
        voci += ("<li>Jack è in fase di avvio: sede e partita IVA sono in registrazione e compariranno qui appena "
                 "attive. Fino ad allora su Jack non si può comprare niente: i pagamenti restano spenti.</li>")
    return f"<ul>{voci}</ul>"


def riga_titolare() -> str:
    """Per il piè di pagina del sito: «© 2026 Jack · Mario Rossi · Sede … · P.IVA …» (solo quello che c'è)."""
    import datetime
    v = pagamenti.venditore()
    parti = [f"© {datetime.date.today().year} Jack"]
    if v["nome"]:
        parti.append(html.escape(v["nome"]))
    if v["indirizzo"]:
        parti.append("Sede: " + html.escape(v["indirizzo"]))
    if v["piva"]:
        parti.append("P.IVA " + html.escape(v["piva"]))
    return " · ".join(parti)


def _blocco_venditore() -> str:
    v = pagamenti.venditore()
    if not pagamenti.venditore_pronto():
        return ("<p>Qui compaiono nome, indirizzo e partita IVA di chi vende. Finché non ci sono, su Jack non si può "
                "comprare niente: i pagamenti restano spenti.</p>")
    righe = [("Venditore", v["nome"]), ("Indirizzo", v["indirizzo"]), ("Partita IVA", v["piva"]), ("PEC", v["pec"]),
             ("Numero REA", v["rea"])]
    voci = "".join(f"<li><strong>{n}:</strong> {html.escape(x)}</li>" for n, x in righe if x)
    email = html.escape(v["email"])
    return (f"<ul>{voci}<li><strong>Email:</strong> <a href=\"mailto:{email}\">{email}</a> (anche per reclami e "
            "recesso)</li></ul>")


def _sostituzioni_vendita() -> dict[str, str]:
    prezzi = "".join(f"<li>Jack {piani.NOMI[p]}: <strong>{pagamenti._euro(piani.PREZZI[p])} al mese</strong></li>"
                     for p in piani.ORDINE[1:])
    e, l = credito.euro, credito.LISTINO
    pacchi = [e(p["paga"]) + (f" (ricevi {e(p['da'])})" if p["da"] > p["paga"] else "") for p in credito.pacchetti()]
    testo = f"ricariche da {', '.join(pacchi[:-1])} o {pacchi[-1]}, IVA inclusa."
    listino = (f"una domanda difficile, a cui Jack risponde di nuovo ragionandoci a fondo, {e(l['domanda'])}, una ricerca approfondita su molte fonti {e(l['ricerca'])}, una pagina web (volantino, invito, menu) {e(l['pagina'])}, un sito completo {e(l['sito'])}, un'app o un gioco {e(l['app'])}, "
               f"ogni modifica dopo la prima {e(l['modifica'])}")
    sola = crediti.ricarica({})
    continua = ", ".join(f"{e(c)} per {pagamenti._numero(q)} crediti con {piani.NOMI[p]}" for p, (c, q) in credito.CONTINUA.items())
    finisci = f"{e(credito.FINISCI_PARTE)} per ogni parte che manca, più {e(credito.FINISCI_UNIONE)} per unirle se il lavoro è diviso in parti"
    v = pagamenti.venditore()
    from . import team_pagamenti
    team = "".join(f"<li>Jack Team fino a {p} persone: <strong>{pagamenti._euro(c)} al mese</strong> oppure "
                   f"{pagamenti._euro(c * team_pagamenti.MESI_ANNO)} all'anno</li>" for p, c in sorted(team_pagamenti.TEAM_FASCE.items()))
    # Finche' non si vende la prova ha i messaggi del giorno, non i crediti di Plus: si scrive solo mentre e' vero.
    adesso = "" if pagamenti.vendita_aperta() else (f" Finché gli abbonamenti non sono aperti, durante la prova hai "
                                                    f"{pagamenti._numero(crediti.CREDITI['plus_prova']['giorno'])} messaggi al giorno.")
    return {"{{PROVA_ADESSO}}": adesso, "{{VENDITORE}}": _blocco_venditore(), "{{PREZZI}}": prezzi, "{{CREDITI}}": testo, "{{FASCE_TEAM}}": team,
            "{{LISTINO}}": listino, "{{CONTINUA}}": continua, "{{FINISCI}}": finisci, "{{SITO_VIVO}}": e(l["vivo"]), "{{NO_AL_MESE}}": str(credito.NO_AL_MESE),
            "{{SOGLIA}}": e(int(sola["soglia"]) // credito.UNITA), "{{RICARICA}}": e(int(sola["euro"]) * 100),
            "{{INDIRIZZO}}": html.escape(v["indirizzo"] or "________")}


def _sostituzioni_crediti() -> dict[str, str]:
    """Nei Termini: come si misura l'uso in crediti, piano per piano (nell'app si vede solo in percentuale)."""
    from . import team_pagamenti
    n = pagamenti._numero
    def riga(p: str) -> str:
        c = crediti.regola_del_gratis() if p == "gratis" else crediti.CREDITI[p]
        if p == "gratis" and not c.get("extra"):
            # Il Gratis non ha piu' il limite di poche ore (21/12/2026) ne' quello della settimana (23/12): solo il giorno.
            settimana = f" e <strong>{n(c['settimana'])}</strong> a settimana" if crediti.conta_settimana(c) else ""
            return (f"<li>Jack {piani.NOMI[p]}: al massimo <strong>{n(c.get('giorno') or c['batteria'])}</strong> messaggi "
                    f"al giorno{settimana} (solo modelli gratuiti: 1 credito per "
                    f"messaggio; dopo i primi {n(crediti.SOGLIA_RISERVE_GRATIS)} messaggi del giorno rispondono i modelli "
                    "gratuiti di riserva, con risposte che possono essere più semplici)</li>")
        if not crediti.conta_ore(c):
            return f"<li>Jack {piani.NOMI[p]}: <strong>{n(c['settimana'])} crediti</strong> a settimana, senza limite a ore</li>"
        return (f"<li>Jack {piani.NOMI[p]}: <strong>{n(c['batteria'])} crediti</strong> ogni {c['ore']} ore "
                f"e <strong>{n(c['settimana'])}</strong> a settimana"
                + (f", al massimo <strong>{n(c['giorno'])}</strong> al giorno" if c.get("giorno") else "") + "</li>")

    piani_html = "".join(riga(p) for p in piani.ORDINE if p in crediti.CREDITI)
    team = (", ".join(f"{n(m)} crediti a settimana fino a {p} persone" for p, m in sorted(team_pagamenti.MONTE.items()))
            + f" ({n(team_pagamenti.MONTE_PROVA)} durante la prova)")
    video = piani.video_attivi()  # i video si promettono solo quando ci sono davvero
    # Le foto top usano crediti (21/12/2026: prima i Termini dicevano che nessuna foto ne usa).
    foto_top = (f" Fanno eccezione le foto di qualità top (da Plus in su): usano {piani.quanto_usano_le_foto_top()}. Ogni foto "
                "usa i crediti che è costata davvero; finiti i crediti, le foto escono in qualità standard." if piani.foto_qualita_attive() else "")
    return {"{{CREDITI_PIANI}}": piani_html,
            "{{CREDITI_TEAM}}": team,
            "{{E_VIDEO}}": " e video" if video else "", "{{E_VIDEO_CREATI}}": " e video creati" if video else " create",
            "{{I_VIDEO}}": ", i video" if video else "", "{{FOTO_TOP}}": foto_top}


# Finche' chi gestisce Jack non ha un indirizzo pubblico (SUPPORTO_EMAIL), si scrive da dentro Jack. Ogni frase dei testi
# legali che dice «scrivi a <indirizzo>» diventa una frase intera e vera, non un link vuoto o un «scrivi a i contatti».
# A sinistra la frase com'e' nei file (LINK e' l'indirizzo), a destra come si legge senza. In ordine: l'ultima vale per tutto.
_DENTRO_JACK = "da dentro Jack (Impostazioni › Assistenza)"
# Chi non ha un account, o non riesce a entrare, scrive dalla pagina Aiuto del sito (static/sito-assistenza.js).
_DAL_SITO = '<a href="/scopri/aiuto?assistenza=1">dalla pagina Aiuto</a> (anche senza un account)'
_DOVE = f"{_DENTRO_JACK} o {_DAL_SITO}"
_SENZA_EMAIL = [(re.compile(frase.replace("LINK", r'<a href="mailto:\{\{EMAIL\}\}">\{\{EMAIL\}\}</a>')), nuova) for frase, nuova in (
    (r"scrivi a LINK\. Se hai già un account puoi anche usare Impostazioni › Assistenza dentro Jack\.",
     f"scrivici {_DOVE}."),
    (r"scrivi a LINK o usa Impostazioni › Assistenza", f"scrivici {_DOVE}"),
    (r"(scriv(?:i|ici|eteci)(?: prima)?) a LINK", rf"\1 {_DOVE}"),
    (r"(?:via email )?all'indirizzo(?: email)?(?: dedicato)?:? LINK", _DOVE),
    (r"Per qualsiasi domanda: LINK", f"Per qualsiasi domanda scriveteci {_DOVE}"),
    (r"<strong>Per email</strong>, a LINK", f"<strong>Con un messaggio</strong> {_DOVE}"),
    (r"Lo stesso indirizzo è", "La stessa sezione è"),
    (r"all'indirizzo qui sopra", "nello stesso modo"),
    (r"LINK", "assistenza dentro Jack (Impostazioni › Assistenza)"),
)]


def _pagina_legale(nome: str) -> HTMLResponse:
    corpo = (STATIC / "legale" / f"{nome}.html").read_text(encoding="utf-8")
    if "<!--SE:" in corpo:  # le frasi che valgono solo col Gratis a gradini, o con un modello delle foto top, accesi
        from . import foto_top, gratis, rotte_scarica
        corpo = rotte_scarica._solo_cose_vere(corpo, {"gradini": gratis.acceso(), "foto_flux": foto_top.acceso(foto_top.FLUX),
                                                      "foto_openai": foto_top.acceso(foto_top.GPT)})
    titolare = html.escape(config.TITOLARE_NOME or "il gestore di Jack")
    email = html.escape(config.SUPPORTO_EMAIL or "")
    if email:
        corpo = corpo.replace("{{EMAIL}}", email)
    else:
        for frase, nuova in _SENZA_EMAIL:
            corpo = frase.sub(nuova, corpo)
    # Il nome di chi gestisce Jack sta solo dove la legge lo chiede (Lorenzo, 2/1/2027): nella privacy, nelle note legali (_scheda_titolare) e, quando
    # Jack apre e qualcuno puo' accettarli, nei termini. Dove si vende arriva con indirizzo e partita IVA.
    con_nome = nome == "privacy" or (nome == "termini" and sito_chiuso.aperto())
    corpo = (corpo.replace("{{TITOLARE_DATI}}", _dati_titolare(config.TITOLARE_PRIVACY if con_nome else "")).replace("{{TITOLARE}}", titolare)
             .replace("{{DATA}}", _DATA_LEGALE).replace("{{SITO}}", html.escape(config.SITE_URL)))
    con_mistral = bool(config.MISTRAL_API_KEY)  # si nomina solo se c'e' davvero
    corpo = (corpo.replace("{{MISTRAL}}", " Mistral AI (Francia)," if con_mistral else "")
             .replace("{{MISTRAL_VOCE}}", " o Mistral AI" if con_mistral else ""))
    if nome == "vendita":
        for segno, valore in _sostituzioni_vendita().items():
            corpo = corpo.replace(segno, valore)
    if nome == "termini":
        for segno, valore in _sostituzioni_crediti().items():
            corpo = corpo.replace(segno, valore)
    if nome == "note":
        corpo = corpo.replace("{{SCHEDA_TITOLARE}}", _scheda_titolare())
    if nome == "team":
        from . import team, team_pagamenti
        fasce = "".join(f"<li>Fino a {p} persone: <strong>{pagamenti._euro(c)} al mese</strong> oppure "
                        f"{pagamenti._euro(c * team_pagamenti.MESI_ANNO)} all'anno</li>" for p, c in sorted(team_pagamenti.TEAM_FASCE.items()))
        monte = ", ".join(f"{pagamenti._numero(m)} crediti a settimana fino a {p} persone" for p, m in sorted(team_pagamenti.MONTE.items()))
        corpo = (corpo.replace("{{FASCE}}", fasce).replace("{{MONTE}}", monte)
                 .replace("{{POTENZIATO}}", f"{pagamenti._euro(team_pagamenti.prezzo_potenziato('mese'))} al mese oppure "
                          f"{pagamenti._euro(team_pagamenti.prezzo_potenziato('anno'))} all'anno")
                 .replace("{{PLUS_TEAM}}", pagamenti._numero(crediti.CREDITI["plus_team"]["settimana"]))
                 .replace("{{LIMITE_PREDEFINITO}}", "un quarto"))
    pagina = sito_chiuso.senza_apri((STATIC / "legale" / "pagina.html").read_text(encoding="utf-8"))
    base = html.escape(config.SITE_URL.rstrip("/"))
    pagina = (pagina.replace("{{DESCRIZIONE}}", _DESCRIZIONI[nome]).replace("{{CANONICO}}", base + _INDIRIZZI[nome]).replace("{{BASE}}", base)
              .replace("{{TITOLO}}", _PAGINE_LEGALI[nome]).replace("{{CORPO}}", corpo)
              .replace("{{ATTUALE_PRIVACY}}", 'aria-current="page"' if nome == "privacy" else "")
              .replace("{{ATTUALE_TERMINI}}", 'aria-current="page"' if nome == "termini" else "")
              .replace("{{ATTUALE_VENDITA}}", 'aria-current="page"' if nome == "vendita" else "")
              .replace("{{ATTUALE_TEAM}}", 'aria-current="page"' if nome == "team" else "")
              .replace("{{ATTUALE_NOTE}}", 'aria-current="page"' if nome == "note" else ""))
    return HTMLResponse(pagina, headers={"Cache-Control": "public, max-age=600"})


@router.get("/privacy", response_class=HTMLResponse)
def pagina_privacy():
    return _pagina_legale("privacy")


@router.get("/termini", response_class=HTMLResponse)
def pagina_termini():
    return _pagina_legale("termini")


@router.get("/vendita", response_class=HTMLResponse)
def pagina_vendita():
    return _pagina_legale("vendita")


@router.get("/note-legali", response_class=HTMLResponse)
def pagina_note_legali():
    return _pagina_legale("note")


@router.get("/elimina-account", response_class=HTMLResponse)
def pagina_elimina_account():
    """L'indirizzo che il Play Store chiede a ogni app con un account: come si elimina, anche senza riaprire l'app."""
    return _pagina_legale("elimina")


@router.get("/cookie")
def pagina_cookie():
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/note-legali#cookie", status_code=302)


@router.get("/condizioni-team", response_class=HTMLResponse)
def pagina_team():
    return _pagina_legale("team")
