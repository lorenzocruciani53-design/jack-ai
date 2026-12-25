"""I comandi semplici sul PC, fatti subito e raccontati col risultato vero (22/12/2026).

«Chiudi WhatsApp», «apri Paint», «volume al 30», «scrivi a Mamma: arrivo tardi». Prima ognuno era un giro di 3-10 passaggi
del modello: lento, con piu' permessi da dare, e con la risposta scritta a parole dal modello, che diceva «chiuso» o
«inviato» anche quando non era successo niente. Qui li capisce azioni_pc.veloce() (solo se non c'e' nessun dubbio), li fanno
gli stessi strumenti di sempre, con gli stessi permessi, e la risposta la scrive il codice guardando com'e' andata davvero.
Se qualcosa non torna si restituisce None e ci pensa il modello, come prima.

- chiudi(): la chiusura vera e controllata (pc_chiudi.py sul PC); con un Jack per Windows non ancora aggiornato la si fa coi
  comandi che ha (finestra davanti, ctrl+w o alt+f4) e si riguarda l'elenco delle finestre;
- messaggio(): un messaggio WhatsApp dall'inizio alla fine: apre, cerca la chat, controlla che sia proprio quella, chiede
  conferma una volta sola, manda e controlla che sia comparso.

Niente AI. ai_router passa le sue funzioni (_esegui_schermo, _esegui_sistema): permessi, ricevute e controlli restano li'."""
from __future__ import annotations

import asyncio
import re
import unicodedata

from . import parole_pc, prima_di_scrivere, ragionamento, whatsapp_vista

# ------------------------------------------------------------------ nomi e parole

_NOMI = {"whatsapp": "WhatsApp", "whatsapp web": "WhatsApp", "youtube": "YouTube", "gmail": "Gmail", "chatgpt": "ChatGPT",
         "linkedin": "LinkedIn", "tiktok": "TikTok", "powerpoint": "PowerPoint", "vlc": "VLC", "vs code": "VS Code",
         "google chrome": "Chrome", "microsoft edge": "Edge", "google drive": "Google Drive", "drive": "Google Drive",
         "microsoft teams": "Teams", "x": "X", "obs": "OBS"}


def nome_bello(cosa: str) -> str:
    """«la finestra di paint» -> «Paint», «whatsapp» -> «WhatsApp»: come si scrive nella risposta."""
    from . import pc_chiudi
    detto = " ".join(str(cosa or "").split()).strip(" .!?")
    if pc_chiudi.pulisci(detto) in pc_chiudi._DAVANTI:
        return "la finestra che avevi davanti"
    pulito = pc_chiudi.pulisci(detto)
    if pulito in _NOMI:
        return _NOMI[pulito]
    originale = re.search(re.escape(pulito), detto, re.I)
    nome = originale.group(0) if originale else pulito
    return nome[:1].upper() + nome[1:]


def _accenti(testo: str) -> str:
    """Le frasi del PC sono scritte con l'apostrofo («e' gia' cosi'»): per l'utente, con gli accenti veri."""
    testo = re.sub(r"\be'(?=\s|$)", "è", testo)
    testo = re.sub(r"\bE'(?=\s|$)", "È", testo)
    for a, b in (("Luminosita'", "Luminosità"), ("luminosita'", "luminosità"), ("piu'", "più"), ("gia'", "già"), ("cosi'", "così"),
                 ("puo'", "può"), ("perche'", "perché"), ("si'", "sì"), ("c'e'", "c'è")):
        testo = testo.replace(a, b)
    return testo


def _elenco(nomi: list[str]) -> str:
    return nomi[0] if len(nomi) == 1 else ", ".join(nomi[:-1]) + " e " + nomi[-1]


# ------------------------------------------------------------------ chiudere davvero

_TITOLI = re.compile(r"(?m)^(?:»|-)\s+(.+?)\s*$")


async def chiudi(chiedi, argomenti: dict) -> dict:
    """Chiude «cosa» sul PC e ritorna l'esito vero: {"ok", "esito", "testo", ...} (vedi pc_chiudi.chiudi).
    chiedi(azione, argomenti, attesa): parla col PC."""
    a = {k: argomenti[k] for k in ("cosa", "tranne", "senza_salvare", "spiegazione", "pensiero") if argomenti.get(k)}
    esito = await chiedi("schermo_chiudi", a, 90)
    if esito.get("ok") or "sconosciut" not in str(esito.get("errore") or "").lower():
        return esito
    return await _chiudi_vecchio(chiedi, a)


_SCHEDA_E_X = re.compile(r"(?m)^\s*\d+\.\s+scheda: (.+)\n\s*(\d+)\.\s+pulsante: ((?:Chiudi|Close)\b[^\n\[]*?)\s*(?:\[.*)?$")


def _x_scheda(elenco: str, titolo: str) -> tuple[int, str] | None:
    """(numero, nome) del pulsante «Chiudi» della scheda con quel titolo: nell'elenco sta subito dopo la sua scheda. None se la
    finestra letta non e' quella o la X non si vede."""
    from . import pc_chiudi as c
    letta = _DAVANTI.search(elenco)
    if not letta or not c._stesso(titolo, letta.group(1)):
        return None
    return next(((int(n), x.strip()) for scheda, n, x in _SCHEDA_E_X.findall(elenco) if c._stesso(scheda, titolo)), None)


async def _chiudi_vecchio(chiedi, a: dict) -> dict:
    """Jack su quel PC non e' ancora aggiornato e non sa chiudere: si porta davanti la finestra giusta, si controlla che sia
    lei, si clicca la X di quella scheda (o si preme ctrl+w; alt+f4 per un programma) e si riguarda l'elenco."""
    from . import dove_app, pc_chiudi as c
    cosa, nome = str(a.get("cosa") or ""), c.pulisci(a.get("cosa"))
    if not nome:
        return {"ok": False, "errore": "Dimmi cosa chiudere: il nome dell'app, del sito o della finestra."}
    if nome in ("jack", "jack code"):
        return {"ok": True, "esito": "jack", "testo": "NON CHIUSO: e' la chat di Jack, da qui non si chiude. Diglielo in una riga."}
    s = dove_app.servizio(cosa if dove_app.ps.SITO.search(cosa) else nome)

    def e_lui(titolo: str) -> int:
        """2 = e' proprio lui, 1 = ha quel nome nel titolo, 0 = no (mai la finestra di Jack)."""
        if c.e_jack(titolo):
            return 0
        coda = c._CODA_BROWSER.search(titolo)
        if nome in c.BROWSER or nome in ("browser", "internet"):
            return 2 if coda and (nome not in c.BROWSER or nome in c.dove_app._piatto(coda.group(1)).split()) else 0
        if s:
            return 2 if dove_app._titolo_del(s, titolo) else 0
        return c._somiglia(nome, c._CODA_BROWSER.sub("", titolo))

    async def titoli() -> list[str] | None:
        r = await chiedi("schermo_finestre", {}, 25)
        return _TITOLI.findall(str(r.get("testo") or "")) if r.get("ok") else None

    chiuse, provati, aperto_da_me, cercato = [], set(), False, False
    for _ in range(8):
        adesso = await titoli()
        if adesso is None:
            return {"ok": False, "errore": "il PC non mi ha dato l'elenco delle finestre"}
        davanti = nome in c._DAVANTI and not chiuse
        if davanti:
            r = await chiedi("schermo_finestra", {}, 15)
            trovate = [str(r.get("titolo") or "")] if r.get("titolo") and not c.e_jack(str(r["titolo"])) else []
        else:
            voti = {t: e_lui(t) for t in adesso}
            trovate = [t for t, v in voti.items() if v == 2] or [t for t, v in voti.items() if v == 1]
            if len(trovate) > 1 and voti[trovate[0]] == 1:
                return {"ok": True, "esito": "quale", "quali": trovate[:8], "testo": "NON CHIUSO: ce n'e' piu' d'una: "
                        + "; ".join(f"«{t}»" for t in trovate[:8]) + ". Chiedi all'utente quale, coi loro nomi."}
        if not trovate:
            if chiuse or davanti or cercato or not (s and s["web"]) or not any(c._CODA_BROWSER.search(t) for t in adesso):
                break
            # Puo' essere una scheda dietro le altre: pc_apri la trova e la porta davanti (o dice che l'ha aperta adesso).
            cercato = True
            r = await chiedi("schermo_apri", {"cosa": cosa, "spiegazione": f"Cerco {nome} tra le schede"}, 90)
            if not r.get("ok"):
                return r
            aperto_da_me = "era gia' aperto" not in str(r.get("testo") or "")
            continue
        titolo = trovate[0]
        if titolo in provati:
            return {"ok": True, "esito": "aperto", "restano": [{"nome": titolo[:60], "perche": "non si e' chiusa", "scelte": []}],
                    "testo": f"NON CHIUSO: «{titolo[:90]}» e' ANCORA APERTO. Di solito chiede se salvare: leggi i pulsanti con "
                             "pc_elementi e chiedi all'utente cosa vuole fare, senza scegliere tu. NON dire che l'hai chiuso."}
        provati.add(titolo)
        if not davanti:
            await chiedi("schermo_finestre", {"porta_davanti": titolo[:70], "spiegazione": a.get("spiegazione") or f"Chiudo {nome}"}, 30)
        vero = str((await chiedi("schermo_finestra", {}, 15)).get("titolo") or "")
        if not c._stesso(titolo, vero):  # davanti c'e' un'altra finestra: i tasti chiuderebbero quella
            return {"ok": True, "esito": "aperto", "restano": [{"nome": titolo[:60], "perche": "non sono riuscito a portarla davanti",
                    "scelte": []}], "testo": f"NON CHIUSO: non sono riuscito a portare davanti «{titolo[:90]}». NON dire che l'hai chiuso."}
        nel_browser = bool(c._CODA_BROWSER.search(vero)) and nome not in c.BROWSER and nome not in ("browser", "internet")
        # La X della scheda, dall'elenco dei pulsanti: ctrl+w sull'ultima scheda rimasta a volte non fa niente (prova vera del
        # 22/12/2026), e la X chiude di sicuro quella e non un'altra.
        x = _x_scheda(str((await chiedi("schermo_elementi", {}, 30)).get("testo") or ""), vero) if nel_browser else None
        r = await chiedi("schermo_clicca_elemento", {"numero": x[0], "nome": x[1], "spiegazione": f"Chiudo {nome}"}, 60) if x else {}
        if not r.get("ok") and not r.get("fermato") and "sta usando il PC" not in str(r.get("errore") or ""):
            r = await chiedi("schermo_premi_tasti", {"tasti": "ctrl+w" if nel_browser else "alt+f4", "spiegazione": f"Chiudo {nome}"}, 30)
        if not r.get("ok"):
            return r
        coda = c._CODA_BROWSER.search(vero)
        programma = c.BROWSER.get(next((k for k in c.BROWSER if coda and k in coda.group(1).lower()), ""), "")
        chiuse.append({"nome": c._breve(titolo), "dove": f"una scheda di {programma}" if nel_browser and programma else programma or ""})
        for _attesa in range(6):  # sparisce subito, o in un paio di secondi (l'ultima scheda chiude tutta la finestra)
            await asyncio.sleep(PAUSA)
            if titolo not in (await titoli() or [titolo]):
                break
    if not chiuse:
        testo = ("NON ERA APERTO: tra le finestre «" + nome + "» non c'e', quindi non c'era niente da chiudere. Di' che non era aperto.")
        return {"ok": True, "esito": "non_aperto", "testo": testo}
    if aperto_da_me:
        return {"ok": True, "esito": "non_aperto", "testo": f"NON ERA APERTO: «{nome}» non era aperto (l'ho cercato tra le schede e "
                                                            "richiuso). Di' che non era aperto."}
    dove = c._racconta(chiuse)
    return {"ok": True, "esito": "chiuso", "chiuse": chiuse, "restano": [], "dove": dove,
            "testo": f"CHIUSO e controllato: {dove}; adesso non c'e' piu'."}


# ------------------------------------------------------------------ un messaggio WhatsApp, dall'inizio alla fine

# WhatsApp puo' essere in qualunque lingua: le sue caselle le riconosce whatsapp_vista (ricerca, casella), con le parole di parole_pc.
_PULSANTE_CHAT = re.compile(rf"(?m)^[^\S\n]*(\d+)\.\s+pulsante: ({'|'.join(sorted(map(re.escape, parole_pc.WA_LE_CHAT), key=len, reverse=True))})(?= [\[(]|[^\S\n]*$)")   # «Conversas arquivadas» no
_SENZA_ACCESSO = re.compile(r"(?i)chiede l'accesso|senza accesso|\bqr[- ]?(?:code|kod|код|コード|코드)|(?:codice|c[oó]digo|code|codi|codul|kod|kode|код\w?|κωδικ\w{1,3}|mã|رمز|קוד) qr\b|二维码|二維碼|行動條碼")
RIPROVE = 5          # quante volte rilegge mentre WhatsApp carica o cerca
PAUSA = 0.7


def _storto(testo: str) -> bool:
    """Il passo non e' riuscito (PC spento, permesso negato, fermato, errore)?"""
    return bool(ragionamento.fallito("pc_messaggio", testo)) or str(testo).startswith(("L'utente NON", "L'utente ha piu' PC"))


def _liscio(nome: str) -> str:
    """Senza accenti: chi scrive «mama» o «Nicolo» vuole «Mamá» e «Nicolò». I segni che cambiano la lettera (in giapponese か e が, nelle scritture indiane) restano."""
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", nome) if unicodedata.combining(c) in (0, 7, 8, 9)))


def scegli_chat(testo: str, a: str) -> tuple[dict | None, list[str]]:
    """La riga della chat col nome chiesto, nell'elenco letto dal PC: (scelta, []), (None, [nomi tra cui scegliere]) o
    (None, []). Il nome uguale vince; se no va bene chi ha tutte quelle parole nel nome, solo se e' uno."""
    piano = whatsapp_vista._piano
    voluto, lingue = piano(a), whatsapp_vista.lingue(testo)
    viste: dict[str, dict] = {}
    for numero, riga, _scelta in whatsapp_vista.righe(testo):
        pezzi = whatsapp_vista.spezza(riga, lingue, (a,))
        nome = pezzi[2] if pezzi else " ".join(riga.split())  # senza ora: un contatto con cui non c'e' ancora una chat
        if piano(nome) and piano(nome) not in viste:
            viste[piano(nome)] = {"numero": numero, "riga": riga, "nome": nome}
    if voluto in viste:
        return viste[voluto], []
    simili = [v for k, v in viste.items() if voluto and _liscio(k) == _liscio(voluto)] or [
        v for k, v in viste.items() if voluto and set(_liscio(voluto).split()) <= set(_liscio(k).split()) and len(k.split()) <= 6]
    if len(simili) == 1:
        return simili[0], []
    return None, [v["nome"] for v in simili]


async def messaggio(stato: dict, argomenti: dict, esegui) -> str:
    """Manda un messaggio WhatsApp: ritorna cosa e' successo, a parole per Jack («MESSAGGIO MANDATO», «NON MANDATO: ...»).
    esegui(stato, strumento, argomenti): ai_router._esegui_schermo, con permessi, conferma, ricevuta e controllo di sempre.
    In stato["messaggio_esito"] resta com'e' andata, per la risposta scritta dal codice."""
    a = " ".join(str(argomenti.get("a") or "").split())[:80]
    testo = str(argomenti.get("testo") or "").strip()
    if not a or not testo:
        return "Errore: servono «a» (il nome della chat o del gruppo) e «testo» (il messaggio)."
    pc = {"pc": argomenti["pc"]} if argomenti.get("pc") else {}
    guardata = prima_di_scrivere.gia_guardata(stato, a)
    stato["wa_da_solo"] = True   # da qui in poi le finestre le legge il codice, non l'AI
    try:
        return await _messaggio(stato, argomenti, esegui, a, testo, pc, guardata)
    finally:
        stato.pop("wa_da_solo", None)


async def _messaggio(stato: dict, argomenti: dict, esegui, a: str, testo: str, pc: dict, guardata: bool) -> str:
    fine = lambda come, frase, **k: stato.__setitem__("messaggio_esito", {"esito": come, "a": a, "testo": testo, **k}) or frase  # noqa: E731

    t = await esegui(stato, "pc_apri", {"cosa": "whatsapp", "spiegazione": f"Apro WhatsApp per scrivere a {a}", **pc})
    if _storto(t):
        return fine("errore", t)
    for _ in range(RIPROVE):  # la pagina puo' essere ancora in caricamento
        if whatsapp_vista.vista(t) or whatsapp_vista.ricerca(t) or _SENZA_ACCESSO.search(t):
            break
        await asyncio.sleep(PAUSA)
        t = await esegui(stato, "pc_elementi", {**pc})
    if _SENZA_ACCESSO.search(t) and not whatsapp_vista.ricerca(t) and not whatsapp_vista.vista(t):   # se le chat si vedono e' dentro: «QR code» sta in un messaggio
        return fine("accesso", "NON MANDATO: WhatsApp su quel PC chiede l'accesso (codice QR). Di' all'utente di inquadrarlo col "
                               "telefono, da WhatsApp › Dispositivi collegati, e poi di riscriverti.")
    v = whatsapp_vista.vista(t)
    nome = v.aperta if v and v.aperta and not v.dedotta and whatsapp_vista._piano(v.aperta) == whatsapp_vista._piano(a) else ""
    verificata = bool(nome)
    if not nome:
        campo = whatsapp_vista.ricerca(t)
        if not campo and (m := _PULSANTE_CHAT.search(t)):  # e' in un'altra sezione (Stato, Canali, il profilo): si torna alle chat
            t = await esegui(stato, "pc_clicca_elemento", {"numero": int(m.group(1)), "nome": m.group(2), "spiegazione": "Torno alle chat", **pc})
            campo = whatsapp_vista.ricerca(t)
        if not campo:
            return fine("errore", "NON MANDATO: non trovo la casella «Cerca» di WhatsApp" + (f": {t[:200]}" if _storto(t) else
                        ". Guarda con pc_elementi cosa c'e' davanti e continua tu."))
        t = await esegui(stato, "pc_scrivi_testo", {"numero": campo[0], "nome": campo[1], "testo": a,
                                                    "sostituisci": True, "spiegazione": f"Cerco {a}", **pc})
        scelta, altre = None, []
        for giro in range(RIPROVE):
            if _storto(t):
                return fine("errore", t)
            scelta, altre = scegli_chat(t, a)
            if scelta or (altre and giro):  # piu' d'una: un'altra occhiata, i risultati possono essere ancora a meta'
                break
            await asyncio.sleep(PAUSA)
            t = await esegui(stato, "pc_elementi", {**pc})
        if altre and not scelta:
            return fine("quale", f"NON MANDATO: ci sono piu' chat con «{a}»: {', '.join(altre[:8])}. Chiedi all'utente quale, coi "
                                 "loro nomi: non scegliere tu.", quali=altre[:8])
        if not scelta:
            return fine("non_trovata", f"NON MANDATO: su WhatsApp non c'e' nessuna chat o contatto che si chiama «{a}». Chiedi "
                                       "all'utente come si chiama li' (non provare a indovinare).")
        t = await esegui(stato, "pc_clicca_elemento", {"numero": scelta["numero"], "nome": scelta["riga"],
                                                       "spiegazione": f"Apro la chat con {scelta['nome']}", **pc})
        for _ in range(RIPROVE):
            if _storto(t):
                return fine("errore", t)
            v = whatsapp_vista.vista(t)
            if (v.casella if v else whatsapp_vista.casella(t)) and (not v or not v.aperta or whatsapp_vista._piano(v.aperta) == whatsapp_vista._piano(scelta["nome"])):
                break
            await asyncio.sleep(PAUSA)
            t = await esegui(stato, "pc_elementi", {**pc})
        v = whatsapp_vista.vista(t)
        if v and v.aperta and whatsapp_vista._piano(v.aperta) != whatsapp_vista._piano(scelta["nome"]):
            return fine("errore", f"NON MANDATO: volevo aprire la chat con «{scelta['nome']}» ma davanti c'e' quella con «{v.aperta}»: non "
                                  "scrivo a un'altra persona. Riprova, o guarda con pc_elementi.")
        nome, verificata = scelta["nome"], bool(v and v.aperta and not v.dedotta)  # letto in cima alla chat, non solo cliccato
    campo = v.casella if v else whatsapp_vista.casella(t)
    if not campo:
        return fine("errore", f"NON MANDATO: nella chat con «{nome}» non trovo la casella per scrivere. Guarda con pc_elementi e "
                              "continua tu.")
    if no := prima_di_scrivere.fermo(stato, nome, t, guardata, testo):   # «se mi ha chiesto…», «a chi ha messaggi non letti»
        return fine("da_decidere", no, a=nome)
    gia_mandato = stato.pop("mandato_davvero", None)  # un altro messaggio della stessa richiesta: qui conta solo questo
    # Il nome controllato vale per questo invio e basta: un «Sempre a Ennio» non deve coprire quello che Jack scrivesse dopo a
    # mano a un'altra persona.
    stato["chat_verificata"] = nome if verificata else ""
    try:
        esito = await esegui(stato, "pc_scrivi_testo", {
            "numero": campo[0], "nome": campo[1], "testo": testo, "invio": True, "sostituisci": True,
            "manda_a": f"{nome} su WhatsApp", "spiegazione": str(argomenti.get("spiegazione") or f"Scrivo a {nome}")[:200], **pc})
    finally:
        stato.pop("chat_verificata", None)
        partito = bool(stato.get("mandato_davvero"))
        if gia_mandato:
            stato["mandato_davvero"] = True
    if not partito:
        no = esito.startswith("L'utente NON vuole")
        return fine("rifiutato" if no else "errore", esito, a=nome)
    adesso = ""
    for _ in range(3):  # compare nella chat? (la ricevuta diventa ✓ appena si vede)
        if not stato.get("invio_da_vedere"):
            break
        await asyncio.sleep(PAUSA)
        adesso = await esegui(stato, "pc_elementi", {**pc})
    fine("mandato", "", a=nome, visto=not stato.get("invio_da_vedere"))
    if stato.get("invio_da_vedere"):
        return esito
    return prima_di_scrivere.visto(esito, nome, "" if whatsapp_vista.vuole_la_risposta(stato.get("user_message")) else adesso)


# ------------------------------------------------------------------ la risposta, scritta dal codice

_DAVANTI = re.compile(r"[Ff]inestra «([^»]*)»")


def _racconta_chiusura(cosa: str, d: dict, pc_nome: str) -> str:
    nome, esito = nome_bello(cosa), d.get("esito")
    if esito == "chiuso":
        dove = d.get("dove") or ""
        dettaglio = f": era in {dove}" if dove.startswith("una scheda") else f": erano {dove}" if re.match(r"\d+ schede", dove) else ""
        coda = " Ho lasciato aperta solo la finestra dove c'è Jack." if d.get("resta_jack") else ""
        return f"Ho chiuso {nome} su {pc_nome}{dettaglio}.{coda}"
    if esito == "non_aperto":
        return f"Tra le cose aperte su {pc_nome} non ho trovato {nome}: non c'era niente da chiudere."
    if esito == "jack":
        return "Lì dentro c'è la nostra chat: da qui non la chiudo, se no ci saluteremmo a metà."
    if esito == "quale" and d.get("quali"):
        return f"Ce n'è più di una: {_elenco([f'«{q}»' for q in d['quali']])}. Quale chiudo?"
    if esito == "aperto" and d.get("restano"):
        r = d["restano"][0]
        if r.get("scelte"):
            domanda = re.search(r"«(.+)»", str(r.get("perche") or ""))
            return (f"Non ho ancora chiuso {nome}: " + (f"chiede «{domanda.group(1)}» " if domanda else "aspetta una risposta ")
                    + f"({_elenco(r['scelte'])}). Cosa scelgo?")
        return f"Non sono riuscito a chiudere {nome}: {_accenti(str(r.get('perche') or 'è ancora aperto'))}."
    return ""


def _racconta_tutte(d: dict, pc_nome: str) -> str:
    """«Chiudi tutte le finestre tranne il gestionale»: quali ha chiuso, quali ha lasciato, chi chiede di salvare."""
    if not d.get("tutte"):
        return ""  # un Jack di prima, o quella da tenere non si trova: ci pensa il modello
    nomi, restano, ferme = [f"«{c['nome']}»" for c in d.get("chiuse") or []], d.get("restano") or [], d.get("ferme") or []
    frasi = [f"Ho chiuso {len(nomi)} finestre su {pc_nome}: {_elenco(nomi[:12])}{' e altre' if len(nomi) > 12 else ''}." if len(nomi) > 1 else
             f"Ho chiuso {nomi[0]} su {pc_nome}." if nomi else f"Su {pc_nome} non c'era altro da chiudere." if not restano and not ferme and not d.get("dubbie") else f"Su {pc_nome} non ho chiuso niente."]
    if d.get("lasciate"):
        frasi.append(f"{'È rimasta aperta' if len(d['lasciate']) == 1 else 'Sono rimaste aperte'} {_elenco([f'«{x}»' for x in d['lasciate']])}, come volevi.")
    if ferme:
        frasi.append(f"Non ho toccato {_elenco([f'«{x}»' for x in ferme[:5]])}: lì dentro può esserci un lavoro che gira. Se vuoi chiudo anche {'quella' if len(ferme) == 1 else 'quelle'}.")
    if dubbie := d.get("dubbie"):
        frasi.append(f"Ho lasciato aperta anche {_elenco([f'«{x}»' for x in dubbie[:3]])}: non vedo tutte le sue schede, e in una può esserci questa chat. Se vuoi la chiudo lo stesso.")
    for r in restano[:3]:
        domanda = re.search(r"«(.+)»", str(r.get("perche") or ""))
        frasi.append(f"«{r['nome']}» " + ((f"chiede «{domanda.group(1)}» " if domanda else "aspetta una risposta ") + f"({_elenco(r['scelte'])}): cosa scelgo?" if r.get("scelte")
                                         else f"è ancora aperta: {_accenti(str(r.get('perche') or 'non si è chiusa'))}."))
    return " ".join(frasi)


def _racconta_aperte(testo: str, pc_nome: str) -> str:
    """L'elenco delle finestre come lo legge una persona, prima quella che ha davanti. "" = il PC non l'ha saputo dire."""
    if not testo.startswith("Finestre aperte"):
        return ""
    righe = [(r[0] == "»", r[2:].strip()) for r in testo.splitlines()[1:] if r[:2] in ("» ", "- ") and r[2:].strip()]
    if not righe:
        return f"Su {pc_nome} adesso non c'è nessuna finestra aperta."
    righe.sort(key=lambda r: not r[0])
    if len(righe) == 1:
        return f"Su {pc_nome} hai una finestra sola: «{righe[0][1]}»."
    return f"Su {pc_nome} hai {len(righe)} finestre aperte:\n" + "\n".join(f"- {n}" + (" (quella davanti)" if davanti else "") for davanti, n in righe)


async def fai(stato: dict, comando: dict, pc_nome: str, schermo, sistema, registra) -> str | None:
    """Esegue un comando semplice (azioni_pc.veloce) e ritorna la risposta per l'utente; None = ci pensa il modello.
    schermo / sistema: ai_router._esegui_schermo e _esegui_sistema; registra(nome, argomenti, esito): il quaderno dei passi."""
    pc = {"pc": comando["pc"]} if comando.get("pc") else {}

    async def usa(strumento, nome: str, argomenti: dict) -> str:
        argomenti = {**argomenti, **pc}
        testo = await strumento(stato, nome, argomenti)
        registra(nome, argomenti, testo)
        return testo

    def in_uso(testo: str) -> str:
        """Mouse e tastiera li ha in mano l'utente, o un'altra chat: glielo si dice, senza un altro giro del modello."""
        altra = re.search(r"occupati da un altro lavoro di Jack \((.+?)\): aspetta", testo)
        if altra:
            return (f"Su {pc_nome} il mouse adesso serve a un altro mio lavoro ({altra.group(1)}): non ho fatto niente. Riscrivimi "
                    "appena finisce.")
        return (f"In questo momento {pc_nome} lo stai usando tu e non ti tolgo il mouse di mano: non ho fatto niente. Lascialo fermo "
                "qualche secondo e riscrivimi.") if "sta usando il PC" in testo else ""

    fa = comando["fa"]
    if fa == "chiudi":
        frasi = []
        for cosa in comando["cose"]:
            stato.pop("chiusura", None)
            t = await usa(schermo, "pc_chiudi", {"cosa": cosa, "spiegazione": f"Chiudo {nome_bello(cosa)}",
                                                 **({"senza_salvare": True} if comando.get("senza_salvare") else {})})
            if t.startswith("L'utente NON ha dato"):
                return "Va bene, non tocco niente."
            if t.startswith("FERMATO"):
                return "Mi hai fermato dal PC: " + ("il resto l'ho lasciato com'era." if frasi else "non ho chiuso niente.")
            frase = _racconta_chiusura(cosa, stato.get("chiusura") or {}, pc_nome)
            if not frase:
                return in_uso(t) or None
            frasi.append((cosa, frase, (stato.get("chiusura") or {}).get("esito")))
        if len(frasi) > 1 and all(e == "chiuso" for _c, _f, e in frasi):
            return f"Ho chiuso {_elenco([nome_bello(c) for c, _f, _e in frasi])} su {pc_nome}."
        return " ".join(f for _c, f, _e in frasi)

    if fa == "aperte":
        t = await usa(schermo, "pc_finestre", {"spiegazione": "Guardo che cosa c'è aperto"})
        return "Va bene, non guardo." if t.startswith("L'utente NON ha dato") else _racconta_aperte(t, pc_nome) or None

    if fa == "chiudi_tutte":
        stato.pop("chiusura", None)
        t = await usa(schermo, "pc_chiudi", {"cosa": "tutte le finestre", "spiegazione": "Chiudo le finestre", **({"tranne": comando["tranne"]} if comando["tranne"] else {})})
        if t.startswith("L'utente NON ha dato"):
            return "Va bene, non tocco niente."
        if t.startswith("FERMATO"):
            return "Mi hai fermato dal PC: il resto l'ho lasciato com'era."
        return _racconta_tutte(stato.get("chiusura") or {}, pc_nome) or in_uso(t) or None

    if fa == "apri":
        from . import pc_chiudi
        nome = nome_bello(comando["cosa"])
        t = await usa(schermo, "pc_apri", {"cosa": comando["cosa"], "spiegazione": f"Apro {nome}"})
        if t.startswith("L'utente NON ha dato"):
            return "Va bene, non tocco niente."
        if t.startswith("NON APERTO"):  # il browser e' partito ma non si vede: aprirlo di nuovo farebbe due pagine
            return f"Ho avviato {nome} su {pc_nome}, ma non vedo ancora la sua finestra davanti: magari ci sta mettendo un po'."
        if _storto(t) or t.startswith("FERMATO"):
            return in_uso(t) or None
        if _SENZA_ACCESSO.search(t.split("\n\n", 1)[0]):
            return None  # l'accesso manca: il modello sa quale strada provare e cosa dire
        davanti = _DAVANTI.search(t)
        titolo = davanti.group(1) if davanti else ""
        si_vede = bool(titolo) and (nome.lower() in titolo.lower() or pc_chiudi._somiglia(pc_chiudi.pulisci(comando["cosa"]), titolo) > 0)
        if "era gia' aperto" in t:
            return f"{nome} era già aperto su {pc_nome}: te l'ho messo davanti."
        return f"Ho aperto {nome} su {pc_nome}." if si_vede else (
            f"Ho avviato {nome} su {pc_nome}, ma non vedo ancora la sua finestra davanti: magari ci sta mettendo un po'.")

    if fa in ("regola", "sistema"):
        t = await usa(sistema, "pc_impostazioni", {"cosa": comando["cosa"], **({"valore": comando["valore"]} if comando.get("valore") else {})})
        if t.startswith("L'utente NON ha dato"):
            return "Va bene, non cambio niente."
        if _storto(t) or ": " not in t:
            return None
        if comando.get("basta"):   # «ce li ha 16 GB di RAM?»: il confronto l'ha gia' fatto il codice
            return (stato.get("bastano") or (None, None))[1]
        dove, detto = t.split(": ", 1)
        detto = _accenti(detto.strip())
        if comando["cosa"] == "tema":
            if "già" in detto:
                return f"Il tema di {dove} era già {comando['valore']}."
            return f"Ho messo il tema {comando['valore']} su {dove}. Le finestre aperte cambiano da sole; qualche programma vecchio quando lo riapri." if "riletto" in detto else None
        # Un Jack per Windows di prima cambia il volume coi tasti e non lo rilegge: non si dice un numero come se si fosse visto.
        if "o riattivato, se era" in detto:
            return f"Ho premuto il tasto muto su {dove}: se l'audio era acceso ora è muto, se era già muto ora è acceso."
        vecchio = re.fullmatch(r"Volume al (\d+)%\.", detto) if comando["cosa"] == "volume" and comando.get("valore") else None
        if vecchio:
            return f"Ho portato il volume a circa {vecchio.group(1)}% su {dove}."
        return f"{detto.rstrip('.')} su {dove}." if comando["cosa"] in ("volume", "luminosita") and "," not in detto else detto

    if fa == "messaggio":
        t = await usa(schermo, "pc_messaggio", {"a": comando["a"], "testo": comando["testo"]})
        e = stato.get("messaggio_esito") or {}
        come = e.get("esito")
        if come == "mandato":
            return f"Mandato a {e['a']} su WhatsApp." if e.get("visto") else (
                f"L'ho mandato a {e['a']}, ma non l'ho visto comparire nella chat: dai un'occhiata tu.")
        if come == "rifiutato":
            return "Va bene, non l'ho mandato."
        if come == "quale":
            return f"Ci sono più chat con «{comando['a']}»: {_elenco(e['quali'])}. A quale lo mando?"
        if come == "non_trovata":
            return f"Non trovo «{comando['a']}» su WhatsApp, quindi non ho mandato niente. Come si chiama lì?"
        if come == "accesso":
            return ("Non l'ho mandato: WhatsApp sul PC chiede l'accesso. Inquadra il codice QR col telefono (WhatsApp › Dispositivi "
                    "collegati), poi riscrivimi.")
        return "Va bene, non tocco niente." if t.startswith("L'utente NON ha dato") else in_uso(t) or None
    return None
