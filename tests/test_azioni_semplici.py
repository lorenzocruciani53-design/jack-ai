"""Le azioni semplici sul PC (22/12/2026): «chiudi whatsapp» → «WhatsApp (la scheda del browser) è chiuso», e WhatsApp era
ancora aperto; e per mandare un messaggio servivano quattro permessi.
- i comandi semplici si fanno subito, senza modello, e la risposta dice com'e' andata davvero;
- una cosa detta fatta sul PC vuole lo strumento che fa proprio quella, in questa risposta (non i clic di prima);
- in Auto la richiesta e' gia' il permesso; un messaggio si conferma una volta sola, con «Sempre a ...» per quella persona;
- niente «vuoi che lo faccia?» a chi l'ha appena chiesto; un messaggio scritto e non mandato si manda;
- funziona anche con un Jack per Windows non ancora aggiornato.
Un PC finto (coi testi veri di app/elementi.py) e un modello finto: niente AI, niente mouse, nessun messaggio vero."""
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update({k: "" for k in (
    "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_API_TOKEN", "DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "VAPID_PRIVATE_KEY_PEM",
    "VAPID_PUBLIC_KEY", "VAPID_CONTACT_EMAIL", "EMAIL_MITTENTE", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "JACK_PERSONALE",
    "FIREBASE_SERVICE_ACCOUNT", "RESEND_API_KEY", "STRIPE_SECRET_KEY", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY",
    "BRAVE_API_KEY", "SMTP_HOST")})
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_semplici_"))
sys.path.insert(0, str(RADICE))

import asyncio  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

from app import (ai_router as R, azioni_pc as A, collegamento_pc, dove_app, elementi, pc_chiudi as C, pc_schermo,  # noqa: E402
                 pc_veloce as V, permessi_code, ragionamento)

ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else repr(extra)[:600])
    ok &= bool(condizione)


V.PAUSA = 0
CODE = {"type": "function"}

# ================================================================== le regole: cosa chiede, cosa dice, cosa ha fatto
for t, f in {"chiudi whatsapp": "chiudi", "puoi chiudere whatsapp?": "chiudi", "ti ho detto di chiudere chrome": "chiudi", "apri paint e disegna": "apri",
             "scrivi a ennio verdolini ciao": "manda", "rispondigli": "manda", "digli che arrivo": "manda", "abbassa il volume": "regola", "blocca il pc": "spegni"}.items():
    chk(f"capisce la richiesta: {t}", f in A.chiede(t), A.chiede(t))
for t in ("cosa succede se chiudi chrome?", "hai chiuso whatsapp?", "come si chiude whatsapp?", "non chiudere whatsapp", "scrivimi una poesia", "mandami la lista qui",
          "scrivi una mail e chiudi con cordiali saluti", "apri una partita iva", "rispondi a questa domanda: 2+2?", "scrivi a cosa serve questa funzione", "ciao"):
    chk(f"non e' un comando per il PC: {t}", not A.chiede(t), A.chiede(t))
for t in ("chiudi il tag div in index.html", "chiudi la parentesi", "chiudi la issue 12", "apri una pull request", "avvia i test", "avvia il server", "blocca lo scroll quando il menu è aperto", "alza il timeout a 30",
          "scrivi una funzione a due parametri", "scrivi un articolo a proposito del mare", "seleziona gli elementi dispari con CSS", "incolla qui il testo", "spegni il debug", "chiudi la connessione al database", "scrivi a schermo il risultato"):
    chk(f"lavoro sul codice, non sullo schermo: {t}", not A.chiede(t), A.chiede(t))
for t in ("spegni il pc", "riavvia il computer", "blocca lo schermo", "alza un po' il volume", "silenzia il pc", "manda ciao a Luca", "scrivi un messaggio a Marco", "scrivi «arrivo» a Mamma", "scrivi ciao a mamma"):
    chk(f"queste invece si': {t}", A.chiede(t), A.chiede(t))
CODICE = dict(altro_lavoro=True)
for t in ("Ho chiuso il tag div che mancava.", "Lo scroll è bloccato con overflow: hidden.", "Ho aperto la connessione nel modulo db.", "Fatto: il ciclo è chiuso."):
    chk(f"con gli strumenti dei file e' vero: {t}", not A.frase_falsa(t, frozenset({"chiudi", "spegni", "apri"}), frozenset(), **CODICE), A.frase_falsa(t, frozenset({"chiudi", "spegni", "apri"}), frozenset(), **CODICE))
chk("…ma «WhatsApp è chiuso» no, neanche dopo aver scritto un file", A.frase_falsa(VERA_BUGIA := "WhatsApp è chiuso.", frozenset({"chiudi"}), frozenset(), **CODICE), VERA_BUGIA)
chk("«vuoi che lo chiuda?» a chi l'ha chiesto no; «vuoi che aggiunga i commenti?» si'", A.chiede_permesso_per("Vuoi che lo chiuda?", {"chiudi"}) and A.chiede_permesso_per("Procedo?", {"manda"})
    and not A.chiede_permesso_per("Ho finito. Vuoi che aggiunga anche i commenti?", {"apri"}))
chk("«sì» dopo «lo chiudo?» vale per la richiesta di prima; un «ok» dopo «ho chiuso» no",
    A.da_rifare("sì", "Vuoi che lo chiuda?") and A.da_rifare("fallo", "Ho aperto Chrome.") and not A.da_rifare("ok", "Ho chiuso WhatsApp.") and not A.da_rifare("che ore sono", "Lo chiudo?"))
chk("«grazie» da solo non e' un sì", not any(A.da_rifare(t, "Vuoi che lo chiuda?") or A.chiede(t, "chiudi WhatsApp") for t in ("grazie", "Grazie Jack!", "GRAZIE")) and all(A.da_rifare(t, "Vuoi che lo chiuda?") and A.chiede(t, "chiudi WhatsApp") for t in ("sì grazie", "ok grazie", "per favore")))
VERA = "WhatsApp (la scheda del browser) è chiuso. La finestra in primo piano ora è la chat di Jack."
CHIUDI = frozenset({"chiudi"})
for t in (VERA, "Chiuso!", "Ho chiuso WhatsApp.", "WhatsApp chiuso.", "WhatsApp non è più aperto.", "✓ Chiusa la scheda."):
    chk(f"bugia vista, anche coi clic di prima: {t[:40]}", A.frase_falsa(t, CHIUDI, frozenset({"apri", "clicca", "libero"}), frozenset({"libero", "chiudi"})))
    chk(f"  vera se l'ha chiuso adesso", not A.frase_falsa(t, CHIUDI, CHIUDI))
# Altri modi di dire una bugia, provati il 22/12: «Fatto.» senza aver fatto niente passava.
for fam, frasi in {"chiudi": ("Fatto!", "Tutto fatto, ora lo schermo è libero.", "Ok, chiusa la finestra di WhatsApp.", "WhatsApp adesso è spento.",
                              "Ho provveduto a chiudere WhatsApp.", "La finestra è sparita."),
                   "apri": ("Fatto.", "Sto aprendo Paint.", "Paint è in esecuzione.", "Fatto, Paint è sullo schermo."),
                   "scrivi": ("Ho scritto «ciao» nel campo.", "Testo inserito nel campo.", "Ho compilato il modulo."), "spegni": ("Il PC si sta bloccando.",)}.items():
    for t in frasi:
        chk(f"bugia: {t}", A.frase_falsa(t, frozenset({fam}), frozenset()), fam)
        chk("  vera se l'ha fatto", not A.frase_falsa(t, frozenset({fam}), frozenset({fam})), A.frase_falsa(t, frozenset({fam}), frozenset({fam})))
chk("«Fatto.» dopo altro lavoro, o senza che l'abbia chiesto, si lascia", not A.frase_falsa("Fatto.", frozenset({"apri"}), frozenset(), altro_lavoro=True)
    and not A.frase_falsa("Fatto.") and not A.frase_falsa("Ho scritto una poesia sul mare.", frozenset({"scrivi"}), frozenset()))
for t in ("Non l'ho chiuso: chiede se salvare.", "WhatsApp è ancora aperto.", "Quale finestra chiudo?", "Non riesco a chiudere WhatsApp."):
    chk(f"onesta, si lascia: {t}", not A.frase_falsa(t, CHIUDI, frozenset()))
for t in ("Il museo è chiuso il lunedì.", "Il negozio è aperto dalle 9 alle 19."):
    chk(f"frase normale: {t}", not A.frase_falsa(t))
chk("«ho chiuso» quando non era aperto e' falso, «non era aperto» e' vero",
    A.frase_falsa("Ho chiuso WhatsApp.", CHIUDI, non_c_era=True) and not A.frase_falsa("WhatsApp non era aperto.", CHIUDI, non_c_era=True))
chk("ctrl+w chiude, Invio no; un clic su «Chiudi» si', sulla chat no", "chiudi" in A.famiglie("pc_premi_tasti(tasti=ctrl+w, spiegazione=x)")
    and "chiudi" not in A.famiglie("pc_premi_tasti(tasti=invio)") and "chiudi" in A.famiglie("pc_clicca_elemento(numero=2, nome=Chiudi)")
    and "chiudi" not in A.famiglie("pc_clicca_elemento(numero=2, nome=Ennio verdolini 09:43 ciao)"))
# Scrivere nella casella non e' mandare (22/12: «inviato», e il messaggio era ancora li').
cc = R.cose_chieste("scrivi a Ennio ciao")
chk("«messaggio inviato» dopo aver solo scritto: falso", R._frase_fatta("Messaggio inviato a Ennio!", {"pc_scrivi_testo", "pc_clicca_elemento"}, (), cc))
chk("…vero se e' partito e confermato", not R._frase_fatta("Messaggio inviato a Ennio!", {"pc_scrivi_testo", "_mandato"}, (), cc))
chk("chiudere non copre «ho mandato la mail»", R._frase_fatta("Ho mandato la mail a Giulia.", {"pc_chiudi"}, (), R.cose_chieste("manda la mail a Giulia")))
vecchia = {"role": "assistant", "content": "Mandato.", "azioni": ["pc_apri", "pc_scrivi_testo"], "ricevute": [{"testo": "Messaggio mandato a Ennio (WhatsApp · PC1)", "visto": True}]}
chk("un messaggio partito dal PC resta vero nelle risposte dopo", "_mandato" in R._registro_azioni([vecchia], False)[1])

# ================================================================== i comandi semplici
for t, a in {"chiudi whatsapp": {"fa": "chiudi", "cose": ["whatsapp"]}, "jack, chiudi whatsapp per favore": {"cose": ["whatsapp"]}, "chiudi paint senza salvare": {"cose": ["paint"], "senza_salvare": True},
             "chiudi whatsapp e spotify": {"cose": ["whatsapp", "spotify"]}, "chiudi chrome sul pc2": {"cose": ["chrome"], "pc": "PC2"}, "apri paint": {"fa": "apri", "cosa": "paint"},
             "volume al 30": {"fa": "regola", "cosa": "volume", "valore": "30"}, "abbassa la luminosità": {"cosa": "luminosita", "valore": "-20"}, "blocca il pc": {"fa": "sistema", "cosa": "blocca"},
             "scrivi a Ennio verdolini: ciao sono jack": {"fa": "messaggio", "a": "Ennio verdolini", "testo": "ciao sono jack"}, "apri whatsapp e scrivi a mamma \"arrivo\"": {"a": "mamma", "testo": "arrivo"}}.items():
    r = A.veloce(t)
    chk(f"comando semplice: {t}", r and all(r.get(k) == v for k, v in a.items()), r)
for t in ("chiudi il server", "chiudi main.py", "chiudi la fattura", "chiudi la chat", "chiudi tutto", "chiudi il file", "chiudi jack", "chiudi whatsapp quando risponde", "chiudi whatsapp, poi apri spotify", "apri la fattura", "apri index.html", "volume al 300",
          "che volume ha una sfera di raggio 3?", "scrivi a Marco: digli che arrivo", "manda una mail a Giulia: ciao", "scrivi a Marco \"ciao\" e dimmi se risponde", "spegni il pc", "scrivi una poesia: il mare"):
    chk(f"qui c'e' un dubbio, decide il modello: {t}", A.veloce(t) is None, A.veloce(t))


# ================================================================== un PC finto, coi testi veri
def el(t, n, x=300, v="", c=False):
    return {"t": t, "n": n, "x": x, "y": 10, "p": False, "v": v, "c": c}


class PC:
    """Windows finto: finestre (titolo, exe, schede), WhatsApp Web nella sua scheda. nuovo=False: un Jack per Windows che non sa
    ancora chiudere (schermo_chiudi sconosciuta)."""

    def __init__(s, nuovo=True, wa="davanti", chat=("Ennio verdolini", "Mamma", "Marco Rossi", "Marco Verdi"), accesso=True):
        s.nuovo, s.accesso = nuovo, accesso
        s.finestre = [{"titolo": "Jack", "exe": "chrome.exe", "schede": ["Jack"], "att": 0}]
        if wa:
            s.finestre.insert(0, {"exe": "chrome.exe", "schede": ["(2) WhatsApp", "YouTube"], "att": 0 if wa == "davanti" else 1})
        s.finestre.append({"titolo": "appunti.txt - Blocco note", "exe": "notepad.exe"})
        s.salva = False                  # il Blocco note chiede se salvare
        s.in_uso = False                 # l'utente ha il mouse in mano
        s.chat = {n: [("", "ciao")] for n in chat}
        s.aperta = s.cerca = s.box = ""
        s.azioni, s.inviati, s.volume, s.lento = [], [], 40, 0

    # ------------------------------------------------ finestre
    def titolo(s, f):
        return f["schede"][f["att"]] + " - Google Chrome" if f.get("schede") else f["titolo"]

    def elenco(s):
        return [{"hwnd": id(f), "titolo": s.titolo(f), "exe": f["exe"]} for f in s.finestre]

    def con(s, hwnd):
        return next((f for f in s.finestre if id(f) == hwnd), None)

    def wa_aperto(s):
        return any("WhatsApp" in t for f in s.finestre for t in f.get("schede", ()))

    def leggi(s, testa=""):
        f = s.finestre[0]
        # Come Chrome vero: la X della finestra, poi ogni scheda con dietro la sua X.
        barra = [el("Button", "Chiudi", 1200)] + [x for t in f.get("schede", ()) for x in (el("TabItem", t), el("Button", "Chiudi"))]
        if "WhatsApp" not in s.titolo(f):
            return testa + "\n\n" + elementi.formatta({"finestra": s.titolo(f), "elementi": barra}, dopo=True)
        if not s.accesso:
            return testa + "\nMa qui WhatsApp chiede l'accesso: nella finestra c'e' scritto «Scansiona il codice QR»."
        righe = []
        for n, m in s.chat.items():
            if not s.cerca or s.cerca.lower() in n.lower():
                autore, testo = m[-1]
                righe += [el("DataItem", f"{n} 09:41 {autore}{testo}")] * 2
        e = barra + [el("Button", "Chat", 41), el("Button", "Tu", 41), el("Edit", "Cerca o avvia una nuova chat", 329, s.cerca), *righe]
        if s.aperta:
            e += [el("Edit", f"Digita un messaggio per {s.aperta}", 700, s.box, True), el("Button", "Invia", 900)]
        s.ultimo = e
        return testa + "\n\n" + elementi.formatta({"finestra": s.titolo(f), "elementi": [dict(x) for x in e]}, dopo=True)

    # ------------------------------------------------ i comandi che arrivano da Jack
    async def chiedi(s, utente, pc_id, azione, a=None, attesa=0):
        a = a or {}
        s.azioni.append((azione, {k: v for k, v in a.items() if k != "pensiero"}))
        nome = azione.removeprefix("schermo_")
        if azione == "sistema":
            if a["cosa"] == "volume":
                s.volume = max(0, min(100, s.volume + int(a["valore"]) if str(a["valore"])[0] in "+-" else int(a["valore"])))
                return {"ok": True, "testo": f"Volume al {s.volume}%" + (" (era al 40%)." if s.nuovo else "."), "valore": s.volume}
            if a["cosa"] == "muto":
                return {"ok": True, "testo": "Audio silenziato." if s.nuovo else "Audio silenziato (o riattivato, se era gia' muto)."}
            return {"ok": True, "testo": "Batteria al 80%, in carica." if a["cosa"] == "batteria" else "PC bloccato: per riaprirlo serve il PIN."}
        if nome in ("nuova", "fine", "ferma"):
            return {"ok": True}
        if nome == "finestra":
            return {"ok": True, "titolo": s.titolo(s.finestre[0]) if s.finestre else ""}
        if nome == "finestre":
            davanti = str(a.get("porta_davanti") or "").lower()
            if davanti:
                f = next((f for f in s.finestre if davanti in s.titolo(f).lower()), None)
                if not f:
                    return {"ok": True, "testo": f"Nessuna finestra aperta con «{davanti}» nel titolo."}
                s.finestre.remove(f); s.finestre.insert(0, f)
                return {"ok": True, "testo": f"Ora e' davanti «{s.titolo(f)}»."}
            return {"ok": True, "testo": "Finestre aperte (» = quella davanti):\n" + "\n".join(
                ("» " if i == 0 else "- ") + s.titolo(f) for i, f in enumerate(s.finestre))}
        if s.in_uso and nome not in ("elementi",):
            return {"ok": False, "errore": "L'utente sta usando il PC e non l'ha lasciato: chiedigli se puoi continuare."}
        if nome == "chiudi":
            if not s.nuovo:
                return {"ok": False, "errore": "Azione dello schermo sconosciuta: aggiorna Jack su questo PC."}
            return {"ok": True, **con_pc_chiudi(s, a)}
        if nome == "apri":
            cosa = a["cosa"].lower()
            if "whatsapp" in cosa:
                f = next((f for f in s.finestre for t in f.get("schede", ()) if "WhatsApp" in t), None)
                if f:
                    f["att"] = next(i for i, t in enumerate(f["schede"]) if "WhatsApp" in t)
                    s.finestre.remove(f); s.finestre.insert(0, f)
                    return {"ok": True, "testo": s.leggi("WhatsApp era gia' aperto in una scheda di Chrome: l'ho messo davanti.")}
                s.finestre.insert(0, {"exe": "chrome.exe", "schede": ["WhatsApp"], "att": 0})
                return {"ok": True, "testo": s.leggi("Ho aperto https://web.whatsapp.com/ in Chrome.")}
            s.finestre.insert(0, {"titolo": f"Senza titolo - {a['cosa'].title()}", "exe": "mspaint.exe"})
            return {"ok": True, "testo": s.leggi(f"Aperto {a['cosa']}.")}
        if nome == "elementi":
            return {"ok": True, "testo": s.leggi().strip()}
        if nome == "clicca_elemento":
            n = a["nome"]
            if n == "Chiudi":  # la X di una scheda: quella che nell'elenco le sta subito prima
                f, scheda = s.finestre[0], elementi._ultimi[a["numero"] - 2]["n"]
                f["schede"].remove(scheda); f["att"] = 0
                if not f["schede"]:
                    s.finestre.pop(0)
                return {"ok": True, "testo": s.leggi("Cliccato «Chiudi».")}
            if n.startswith("Digita un messaggio"):
                s.fuoco = "box"
            elif n.startswith("Cerca o avvia"):
                s.fuoco = "cerca"
            elif n == "Invia":
                s.manda()
            else:
                s.aperta = next((c for c in s.chat if n.startswith(c)), s.aperta)
                s.fuoco = "box"
            return {"ok": True, "testo": s.leggi(f"Cliccato «{n[:50]}».")}
        if nome == "scrivi_testo":
            if s.fuoco == "cerca":
                s.cerca = a["testo"]
            else:
                s.box = ("" if a.get("sostituisci") else s.box) + a["testo"]
                if a.get("invio"):
                    s.manda()
            return {"ok": True, "testo": s.leggi(f"Scritto ({len(a['testo'])} caratteri).")}
        if nome == "premi_tasti":
            t = a["tasti"].replace(" ", "").lower()
            f = s.finestre[0]
            if t == "ctrl+w" and len(f.get("schede", ())) > 1:  # sull'ultima scheda a volte non fa niente (visto dal vero)
                f["schede"].pop(f["att"]); f["att"] = 0
                if not f["schede"]:
                    s.finestre.pop(0)
            elif t == "alt+f4" and "Jack" not in s.titolo(f) and not (s.salva and "Blocco note" in s.titolo(f)):
                s.finestre.pop(0)
            elif t in ("invio", "enter"):
                s.manda()
            return {"ok": True, "testo": s.leggi(f"Premuto {t}.")}
        return {"ok": False, "errore": f"non previsto: {azione}"}

    def manda(s):
        if s.aperta and s.box:
            s.inviati.append((s.aperta, s.box))
            s.chat[s.aperta].append(("Tu :\xa0 ", s.box))
            s.box = ""


def con_pc_chiudi(pc, a):
    """Il vero app/pc_chiudi.py, con Windows finto al posto di quello vero."""
    def schede(hwnd):
        f = pc.con(hwnd)
        return [{"id": f"{hwnd}.{t}", "nome": t} for t in f.get("schede", ())] if f else []

    def chiudi_scheda(hwnd, s):
        f = pc.con(hwnd)
        if s["nome"] not in f["schede"]:
            return False
        davanti = f["schede"][f["att"]]
        f["schede"].remove(s["nome"])
        f["att"] = f["schede"].index(davanti) if davanti in f["schede"] else 0
        if not f["schede"]:
            pc.finestre.remove(f)
        return True

    def manda_chiudi(hwnd):
        f = pc.con(hwnd)
        if not (pc.salva and "Blocco note" in pc.titolo(f)):
            pc.finestre.remove(f)
        return True

    def risposta(hwnd):
        pc.salva = False
        return manda_chiudi(hwnd)

    veri = {k: getattr(C, k) for k in ("_finestre", "_schede", "_chiudi_scheda", "_manda_chiudi", "_esiste", "_domanda", "_premi_risposta", "_davanti")}
    vero_davanti, C.dove_app.davanti = C.dove_app.davanti, lambda hwnd: True
    C._finestre, C._schede, C._chiudi_scheda, C._manda_chiudi = pc.elenco, schede, chiudi_scheda, manda_chiudi
    C._esiste, C._premi_risposta = (lambda h: pc.con(h) is not None), risposta
    C._domanda = lambda h: ("Salvare le modifiche a appunti.txt?", ["Salva", "Non salvare", "Annulla"]) if pc.salva else ("", [])
    C._davanti = lambda: id(pc.finestre[0])
    try:
        return C.chiudi(a, attesa=0.3)
    finally:
        for k, v in veri.items():
            setattr(C, k, v)
        C.dove_app.davanti = vero_davanti


# ================================================================== chiudere davvero (pc_chiudi)
pc = PC()
r = con_pc_chiudi(pc, {"cosa": "whatsapp"})
chk("chiude la scheda di WhatsApp e solo quella", r["esito"] == "chiuso" and pc.finestre[0]["schede"] == ["YouTube"] and "una scheda di Chrome" in r["testo"], r)
r = con_pc_chiudi(pc, {"cosa": "whatsapp"})
chk("la seconda volta: non era aperto (e non dice «chiuso»)", r["esito"] == "non_aperto" and r["testo"].startswith("NON ERA APERTO"), r)
r = con_pc_chiudi(PC(), {"cosa": "jack"})
chk("la chat di Jack non si chiude da sola", r["esito"] == "jack", r)
pc = PC()
r = con_pc_chiudi(pc, {"cosa": "chrome"})
chk("«chiudi chrome»: via le altre finestre, resta quella con Jack", r["esito"] == "chiuso" and r["resta_jack"] and [pc.titolo(f) for f in pc.finestre][0].startswith("Jack"), (r, pc.elenco()))
pc = PC(); pc.salva = True
r = con_pc_chiudi(pc, {"cosa": "il blocco note"})
chk("documento da salvare: NON CHIUSO, con la domanda vera", r["esito"] == "aperto" and "Salvare le modifiche" in r["testo"] and "Non salvare" in r["testo"] and len(pc.finestre) == 3, r)
r = con_pc_chiudi(pc, {"cosa": "blocco note", "senza_salvare": True})
chk("«senza salvare» detto dall'utente: chiuso", r["esito"] == "chiuso" and len(pc.finestre) == 2, r)
pc = PC(wa=""); pc.finestre += [{"titolo": "fattura marzo.pdf", "exe": "acrobat.exe"}, {"titolo": "fattura aprile.pdf", "exe": "acrobat.exe"}]
r = con_pc_chiudi(pc, {"cosa": "la fattura"})
chk("due finestre con quel nome: chiede quale, non sceglie", r["esito"] == "quale" and len(r["quali"]) == 2 and len(pc.finestre) == 4, r)
ELENCO = "Finestra «(2) WhatsApp - Google Chrome». Per cliccare...\n3. pulsante: Chiudi\n13. scheda: YouTube\n14. pulsante: Chiudi\n15. scheda: (2) WhatsApp - Memoria utilizzata - 300 MB\n16. pulsante: Chiudi [cursore qui]\n17. pulsante: Nuova scheda"
chk("la X giusta tra tante", V._x_scheda(ELENCO, "(2) WhatsApp - Google Chrome") == (16, "Chiudi"), V._x_scheda(ELENCO, "(2) WhatsApp - Google Chrome"))
chk("…e se davanti c'e' un'altra finestra non si clicca niente", V._x_scheda(ELENCO, "Paint") is None and V._x_scheda(ELENCO.replace("(2) WhatsApp - Google", "Posta - Google"), "(2) WhatsApp - Google Chrome") is None)
pc = PC(wa=""); pc.finestre += [{"titolo": "server.py - progetto - Visual Studio Code", "exe": "code.exe"}, {"titolo": "Registratore dati", "exe": "python3.12.exe"}]
r = con_pc_chiudi(pc, {"cosa": "il server"})
chk("«chiudi server» non chiude l'editor con server.py aperto: chiede", r["esito"] in ("quale", "non_aperto") and len(pc.finestre) == 4, r)
r = con_pc_chiudi(pc, {"cosa": "dati"})
chk("…ne' un programma che gira in un terminale", r["esito"] == "quale" and len(pc.finestre) == 4, r)
r = con_pc_chiudi(pc, {"cosa": "vs code"})
chk("…a meno che dica proprio lui", r["esito"] == "chiuso" and len(pc.finestre) == 3, r)
pc = PC(wa=""); pc.finestre += [{"titolo": "WhatsApp Web", "exe": "chrome.exe"}, {"titolo": "Jack", "exe": "chrome.exe"}]
r = con_pc_chiudi(pc, {"cosa": "whatsapp"})
chk("WhatsApp installato come app (finestra senza schede): si chiude, Jack no", r["esito"] == "chiuso" and [f["titolo"] for f in pc.finestre if f["exe"] == "chrome.exe"].count("Jack") == 2, (r, pc.elenco()))

# «Chiudi tutte le finestre tranne…» (24/12/2026: una per volta, l'AI aveva chiuso proprio il gestionale da tenere)
def tanti():
    pc = PC(wa="")
    pc.finestre += [{"titolo": "Gestionale Officina Verdolini", "exe": "gestionale.exe"}, {"titolo": "Calcolatrice", "exe": "calculatorapp.exe"}, {"titolo": "server - cmd", "exe": "cmd.exe"},
                    {"titolo": "Jack", "exe": "jack.exe"}]
    return pc


resta = lambda pc: sorted(pc.titolo(f) for f in pc.finestre)  # noqa: E731
pc = tanti(); r = con_pc_chiudi(pc, {"cosa": "tutte le finestre", "tranne": ["il gestionale"]})
chk("«tutte tranne il gestionale»: restano lui, il terminale e Jack", r["esito"] == "chiuso" and r["tutte"] and [t for t in resta(pc) if "Jack" not in t] == ["Gestionale Officina Verdolini", "server - cmd"], (r, resta(pc)))
chk("…e dice quali ha chiuso, quale ha lasciato e che il terminale non l'ha toccato", "CHIUSE" in r["testo"] and "Calcolatrice" in r["testo"] and "LASCIATE APERTE" in r["testo"] and "server - cmd" in r["ferme"], r)
pc = tanti(); prima = resta(pc); r = con_pc_chiudi(pc, {"cosa": "tutto", "tranne": ["Photoshop"]})
chk("se quella da tenere non si trova non chiude niente", r["esito"] == "quale" and resta(pc) == prima and "Photoshop" in r["testo"], (r, resta(pc)))
pc = tanti(); r = con_pc_chiudi(pc, {"cosa": "tutto"})
chk("«tutto»: tutto meno Jack e i terminali", r["esito"] == "chiuso" and [t for t in resta(pc) if "Jack" not in t] == ["server - cmd"], (r, resta(pc)))
pc = tanti(); pc.salva = True; r = con_pc_chiudi(pc, {"cosa": "tutto", "tranne": ["il gestionale"]})
chk("chi chiede di salvare resta aperto, il resto si chiude", r["esito"] == "aperto" and len(r["restano"]) == 1 and r["restano"][0]["scelte"] and "Calcolatrice" not in resta(pc) and "Salvare le modifiche" in r["testo"], (r, resta(pc)))
detto = V._racconta_tutte(r, "PC1")
chk("…e all'utente lo si dice con la sua domanda", "Ho chiuso" in detto and "cosa scelgo?" in detto and "come volevi" in detto and "server - cmd" in detto, detto)
pc = PC(wa=""); pc.finestre += [{"titolo": "Relazione.docx - Word", "exe": "winword.exe"}, {"titolo": "Lettera.docx - Word", "exe": "winword.exe"}]
r = con_pc_chiudi(pc, {"cosa": "word", "tranne": ["la relazione"]})
chk("«chiudi Word tranne la relazione»: chiude l'altro documento", r["esito"] == "chiuso" and "Relazione.docx - Word" in resta(pc) and "Lettera.docx - Word" not in resta(pc), (r, resta(pc)))
for frase, tranne in (("chiudi tutte le finestre tranne il gestionale", ["il gestionale"]), ("Chiudi tutto tranne Chrome e la calcolatrice, grazie", ["Chrome", "la calcolatrice"]),
                      ("chiudi tutti i programmi aperti", []), ("puoi chiudere tutte le finestre a parte quella che sto usando?", ["questa finestra"]),
                      ("chiudimi tutte le altre finestre sul pc2 tranne Word", ["Word"])):
    v = A.veloce(frase)
    chk(f"subito, senza AI: «{frase}»", v and v["fa"] == "chiudi_tutte" and v["tranne"] == tranne, v)
for frase in ("chiudi tutto", "chiudi tutte le chat", "chiudi tutte le schede di Chrome", "chiudi tutto tranne Word e apri la posta", "chiudi tutte le finestre che non uso da ieri"):
    chk(f"questo no, ci pensa l'AI: «{frase}»", (A.veloce(frase) or {}).get("fa") != "chiudi_tutte", A.veloce(frase))
for frase, attesi in (("Chiudi tutte le finestre tranne il gestionale.", ["il gestionale"]), ("chiudi Word ed Excel ma lascia aperto Chrome", ["Chrome"]), ("chiudi il browser, non chiudere Spotify", ["Spotify"]),
                      ("chiudi tutto tranne Word e poi apri la posta", ["Word"]), ("chiudi WhatsApp", []), ("non chiudere niente", ["niente"]), ("lascia aperto Chrome", [])):
    chk(f"da lasciare aperti: «{frase}»", A.da_lasciare(frase) == attesi, A.da_lasciare(frase))
for cosa, atteso in (("la finestra di Paint", "paint"), ("l'app Spotify", "spotify"), ("Google Chrome sul pc1", "chrome"), ("il Blocco Note.", "blocco note"), ("la scheda di WhatsApp", "whatsapp")):
    chk(f"nome capito: {cosa}", C.pulisci(cosa) == atteso, C.pulisci(cosa))
# Il volume si legge, si cambia e si rilegge (app/pc_audio.py); senza l'audio di Windows si ripiega sui tasti.
from app import pc_audio, pc_strumenti  # noqa: E402


class Uscita:
    v, m, sordo = 0.60, 0, False

    def GetMasterVolumeLevelScalar(s):
        return s.v

    def GetMute(s):
        return s.m

    def SetMasterVolumeLevelScalar(s, v, _x):
        s.v = s.v if s.sordo else v

    def SetMute(s, si, _x):
        s.m = si


uscita = Uscita()
veri_audio = pc_audio._uscita, pc_strumenti._windows, pc_strumenti._tasto_media
pc_audio._uscita, pc_strumenti._windows, tasti = (lambda: uscita), (lambda: True), []
pc_strumenti._tasto_media = lambda codice, volte=1: tasti.append((codice, volte))
vol = lambda *a: pc_strumenti.sistema(*a)["testo"]  # noqa: E731
chk("volume: letto", vol("volume") == "Volume al 60%.", vol("volume"))
chk("volume: cambiato e riletto", vol("volume", "30") == "Volume al 30% (era al 60%)." and vol("volume", "+10") == "Volume al 40% (era al 30%).")
chk("muto e di nuovo acceso, senza interruttori a caso", vol("muto") == "Audio silenziato." and vol("muto") == "L'audio era gia' muto."
    and vol("muto", "no") == "Audio riacceso, volume al 40%.")
chk("alzare il volume di un PC muto lo fa sentire", vol("muto") and vol("volume", "50") and uscita.m == 0)
uscita.sordo = True
r = pc_strumenti.esegui("sistema", {"cosa": "volume", "valore": "10"})
chk("se Windows non lo cambia, non si dice fatto", not r["ok"] and "non ha cambiato il volume" in r["errore"], r)


def senza_audio():
    raise pc_audio.ErroreAudio("nessuna uscita")


pc_audio._uscita = senza_audio
chk("senza l'audio di Windows: coi tasti, e lo dice", "circa 20%" in vol("volume", "20") and "non l'ho potuto rileggere" in vol("volume", "20") and tasti, tasti)
pc_audio._uscita, pc_strumenti._windows, pc_strumenti._tasto_media = veri_audio
chk("il PC sa chiudere (e la cornice lo racconta)", "chiudi" in pc_schermo._AZIONI_JACK and pc_schermo.cornice.frase("chiudi", {"cosa": "WhatsApp"}) == "Chiudo WhatsApp")
# Se le schede non si leggono, non si dice «chiuso» ne' «non era aperto».
vere = C._finestre, C._schede
C._finestre, C._schede = (lambda: [{"hwnd": 1, "titolo": "YouTube - Google Chrome", "exe": "chrome.exe"}]), (lambda h: [])
r = C.chiudi({"cosa": "whatsapp"}, attesa=0.1)
chk("schede che non si leggono: «non lo so», mai «non era aperto»", r["esito"] == "non_so" and r["testo"].startswith("NON CHIUSO"), r)
C._finestre, C._schede = vere
for f in ("build-windows.yml", "build-mac.yml"):
    t = (RADICE / ".github" / "workflows" / f).read_text(encoding="utf-8")
    chk(f"{f}: pc_chiudi dentro il programma, e una modifica lo ricompila", "--hidden-import app.pc_chiudi" in t and '"app/pc_chiudi.py"' in t)


# ================================================================== la risposta intera, dal messaggio a quello che si legge
UTENTE = "lorenzo"
eventi, schede_viste, scelta_utente = [], [], ["si"]


def un_messaggio(testo, pc, history=(), risposte=(), modo="auto", conv="c1", sempre_nuovo=True, vocale=False, prefs=None):
    """Un messaggio in una sessione di Jack Code su PC1. risposte: cosa dice il modello finto, in fila (testo, o lista di
    chiamate). Ritorna (esito, quante volte si e' usato il modello, note che ha ricevuto)."""
    if sempre_nuovo:
        collegamento_pc._SEMPRE.clear(); collegamento_pc._SEMPRE_LETTI.clear()
    coda, note = list(risposte), []

    async def modello(messages, model, tools=None, **k):
        if str(messages[-1].get("content")).startswith("Sei il controllo di Jack"):  # il parere prima di un invio fatto a mano
            return {"choices": [{"message": {"role": "assistant", "content": "CHI: giusto\nTESTO: giusto\nOK"}}]}
        note.append("\n".join(str(m.get("content")) for m in messages[-4:]))
        r = coda.pop(0) if coda else "Ecco."
        if isinstance(r, str):
            return {"choices": [{"message": {"role": "assistant", "content": r}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
            {"id": f"t{len(note)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(r)]}}]}

    async def consenso(utente, chat, avvisa, dettagli, sempre_in=""):
        if collegamento_pc.sempre(utente, chat) or (sempre_in and collegamento_pc.sempre(utente, sempre_in)):
            return True
        schede_viste.append(dettagli)
        s = scelta_utente[0]
        if s == "sempre":
            collegamento_pc._SEMPRE.add((utente, sempre_in or chat))
        return s != "no"

    async def niente(*a, **k):
        return ""

    async def voce_finta(*a, **k):
        note.append("voce")
        return "Da qui a voce non posso."

    veri = (R._chiama_con_riserve, R._pc_dell_utente, R._prompt_pc, collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._controlla_invio,
            R.voce_veloce.rispondi, R.preferenze.ottieni)
    vere_prefs = R.preferenze.ottieni
    R.voce_veloce.rispondi = voce_finta
    if prefs:
        R.preferenze.ottieni = lambda u: {**vere_prefs(u), **prefs}
    R._chiama_con_riserve, R._pc_dell_utente, R._prompt_pc = modello, lambda u: [{"id": "p", "nome": "PC1", "acceso": True, "versione": "10"}], niente
    collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = pc.chiedi, consenso
    schede_viste.clear(); eventi.clear()
    R._EVENTI.set(lambda t, d="": eventi.append((t, d)))
    try:
        esito = asyncio.run(R.chat_completion(list(history), testo, username=UTENTE, conv_id_corrente=conv, progetto_codice="pr",
                                              luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"}, modo_code=modo, vocale=vocale))
    finally:
        (R._chiama_con_riserve, R._pc_dell_utente, R._prompt_pc, collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._controlla_invio,
         R.voce_veloce.rispondi, R.preferenze.ottieni) = veri
    return esito, len(note), note


# La storia vera: prima ha mandato un messaggio, poi «chiudi whatsapp».
PRIMA = [{"role": "user", "content": "apri whatsapp e scrivi a ennio verdolini ciao"},
         {"role": "assistant", "content": "Mandato a Ennio verdolini.", "azioni": ["pc_apri", "pc_clicca_elemento", "pc_scrivi_testo", "messaggio_mandato"],
          "ricevute": [{"testo": "Messaggio mandato a Ennio verdolini (WhatsApp · PC1)", "visto": True}]}]

pc = PC()
r, giri, _ = un_messaggio("chiudi whatsapp", pc, PRIMA)
chk("«chiudi whatsapp»: chiuso davvero, senza modello e senza permessi", not pc.wa_aperto() and giri == 0 and not schede_viste, (r["reply"], giri, schede_viste))
chk("…e lo dice in una riga, col posto", r["reply"] == "Ho chiuso WhatsApp su PC1: era in una scheda di Chrome.", r["reply"])
chk("…con la ricevuta ✓ e l'azione salvata", r["ricevute"] == [{"testo": "WhatsApp chiuso su PC1", "visto": True}] and r["azioni"] == ["pc_chiudi"], r)
r, giri, _ = un_messaggio("chiudi whatsapp", pc, PRIMA)
chk("non era aperto: lo dice, niente ✓", r["reply"] == "Tra le cose aperte su PC1 non ho trovato WhatsApp: non c'era niente da chiudere." and not r["ricevute"], r)
pc = PC(nuovo=False)
r, giri, _ = un_messaggio("chiudi whatsapp", pc, PRIMA)
chk("Jack per Windows non aggiornato: chiuso lo stesso", not pc.wa_aperto() and pc.finestre and "YouTube" in pc.finestre[0].get("schede", []) and r["reply"].startswith("Ho chiuso WhatsApp"), (r["reply"], pc.elenco()))
pc = PC(nuovo=False); pc.finestre[0]["schede"] = ["(2) WhatsApp"]
r, giri, _ = un_messaggio("chiudi whatsapp", pc, PRIMA)
chk("…anche se e' l'unica scheda della finestra (ctrl+w li' non basta)", not pc.wa_aperto() and r["reply"].startswith("Ho chiuso WhatsApp"), (r["reply"], pc.elenco()))
chk("…cliccando la X di quella scheda", [a["numero"] for n, a in pc.azioni if n == "schermo_clicca_elemento"] == [3], pc.azioni)
pc = PC(nuovo=False, wa="dietro")
r, _, _ = un_messaggio("chiudi whatsapp", pc, PRIMA)
chk("…anche se era una scheda dietro le altre", not pc.wa_aperto() and r["reply"].startswith("Ho chiuso WhatsApp"), (r["reply"], pc.azioni))
pc = PC(nuovo=False); pc.salva = True
r, _, _ = un_messaggio("chiudi il blocco note", pc)
chk("…e se non si chiude non dice «chiuso»", "Ho chiuso" not in r["reply"] and not r["ricevute"] and len(pc.finestre) == 3, r["reply"])
pc = PC(nuovo=False, wa="")
pc.finestre.pop()  # senza Blocco note: resta solo la finestra di Jack
r, _, _ = un_messaggio("chiudi chrome", pc)
chk("…e la finestra di Jack resta", len(pc.finestre) == 1 and "Ho chiuso" not in r["reply"], (r["reply"], pc.elenco()))
for testo in ("chiudi whatsapp", "apri paint", "scrivi a mamma: ciao"):
    pc = PC(); pc.in_uso = True
    r, giri, _ = un_messaggio(testo, pc)
    chk(f"il PC lo sta usando l'utente («{testo}»): lo dice subito, niente «fatto»", giri == 0 and "lo stai usando tu" in r["reply"] and "non ho fatto niente" in r["reply"] and not r["ricevute"], (giri, r["reply"]))
pc = PC(); pc.salva = True
r, giri, _ = un_messaggio("chiudi il blocco note", pc)
chk("documento da salvare: riporta la domanda e chiede", giri == 0 and r["reply"].startswith("Non ho ancora chiuso Blocco note") and "Non salvare" in r["reply"] and r["reply"].endswith("?") and not r["ricevute"], r["reply"])
pc = PC()
r, giri, _ = un_messaggio("chiudi whatsapp e il blocco note", pc)
chk("due insieme", not pc.wa_aperto() and len(r["ricevute"]) == 2 and r["reply"] == "Ho chiuso WhatsApp e Blocco note su PC1.", r["reply"])
pc = PC()
r, giri, _ = un_messaggio("apri paint", pc)
chk("«apri paint»: aperto e visto davanti", giri == 0 and r["reply"] == "Ho aperto Paint su PC1.", r["reply"])
r, giri, _ = un_messaggio("volume al 30", pc)
chk("«volume al 30»: fatto subito, col valore riletto", giri == 0 and pc.volume == 30 and r["reply"] == "Volume al 30% (era al 40%) su PC1.", r["reply"])
r, giri, _ = un_messaggio("silenzia il pc", pc)
chk("«silenzia il pc»: muto", giri == 0 and r["reply"] == "Audio silenziato.", r["reply"])
r, giri, _ = un_messaggio("volume al 30", PC(nuovo=False))
chk("…un Jack per Windows di prima non rilegge il volume: «circa»", r["reply"] == "Ho portato il volume a circa 30% su PC1.", r["reply"])
r, giri, _ = un_messaggio("muto", PC(nuovo=False))
chk("…e il muto era un interruttore: lo dice", "se era già muto ora è acceso" in r["reply"], r["reply"])
scelta_utente[0] = "no"
pc = PC()
r, giri, _ = un_messaggio("chiudi whatsapp", pc, modo="manuale")
chk("in Manuale chiede ancora, e un «No» vale", len(schede_viste) == 1 and pc.wa_aperto() and giri == 0 and "non tocco niente" in r["reply"], (r["reply"], schede_viste))
scelta_utente[0] = "si"

pc = PC()
r, giri, _ = un_messaggio("chiudi whatsapp", pc, vocale=True)
chk("a voce, in Auto: chiuso davvero e detto", not pc.wa_aperto() and giri == 0 and ("testo", r["reply"]) in eventi and r["reply"].startswith("Ho chiuso WhatsApp"), (r["reply"], giri))
pc = PC()
r, giri, _ = un_messaggio("scrivi a mamma: arrivo", pc, vocale=True)
chk("…un messaggio no: a voce la conferma non si vede", not pc.inviati and not schede_viste and giri == 1, (r["reply"], schede_viste))
pc = PC()
r, giri, _ = un_messaggio("chiudi whatsapp", pc, (), [[("pc_chiudi", {"cosa": "whatsapp"})], "WhatsApp is closed."], prefs={"lingua": "en"})
chk("chi usa Jack in inglese: ci pensa il modello, nella sua lingua", not pc.wa_aperto() and giri == 2 and r["reply"] == "WhatsApp is closed.", (r["reply"], giri))

# ------------------------------------------------------------------ il modello che mente come nello screenshot
pc = PC()
r, giri, note = un_messaggio("chiudi whatsapp che non mi serve più", pc, PRIMA, [VERA, [("pc_chiudi", {"cosa": "whatsapp"})], "Ho chiuso WhatsApp."])
chk("la bugia dello screenshot: rimandato a farlo, e lo fa", not pc.wa_aperto() and r["reply"] == "Ho chiuso WhatsApp." and any("Controllo automatico" in n for n in note), (r["reply"], note[1:2]))
chk("…senza nessuna scheda di permesso", not schede_viste, schede_viste)
pc = PC()
r, giri, note = un_messaggio("chiudi whatsapp che non mi serve più", pc, PRIMA, [VERA, VERA, "Fatto, WhatsApp non c'è più."])
chk("mente tre volte: la bugia non arriva all'utente", pc.wa_aperto() and "chiuso" not in r["reply"] and r["reply"].startswith("Non l'ho fatto"), r["reply"])
pc = PC()
r, _, note = un_messaggio("chiudi whatsapp che non mi serve più", pc, PRIMA, ["Vuoi che chiuda la scheda di WhatsApp?", [("pc_chiudi", {"cosa": "whatsapp"})], "Ho chiuso WhatsApp."])
chk("«vuoi che lo chiuda?» a chi l'ha chiesto: lo fa e basta", not pc.wa_aperto() and "gia' chiesto di farlo" in note[1], (r["reply"], note[1:2]))
pc = PC()
r, _, note = un_messaggio("chiudi whatsapp che non mi serve più", pc, PRIMA, [[("pc_apri", {"cosa": "whatsapp"})], "WhatsApp è chiuso.", [("pc_chiudi", {"cosa": "whatsapp"})], "Ho chiuso WhatsApp."])
chk("l'ha solo aperto e dice «è chiuso»: non passa", not pc.wa_aperto() and r["reply"] == "Ho chiuso WhatsApp.", (r["reply"], note[-2:]))
pc = PC()
r, giri, _ = un_messaggio("grazie!", pc, PRIMA + [{"role": "user", "content": "chiudi whatsapp"}, {"role": "assistant", "content": "Ho chiuso WhatsApp su PC1.", "azioni": ["pc_chiudi"]}], ["Di niente! A presto."])
chk("«grazie» dopo: nessun giro a vuoto", giri == 1 and r["reply"] == "Di niente! A presto." and not pc.azioni, (giri, r["reply"]))
r, giri, _ = un_messaggio("hai chiuso whatsapp?", PC(), PRIMA + [{"role": "user", "content": "chiudi whatsapp"}, {"role": "assistant", "content": "Ho chiuso WhatsApp su PC1.", "azioni": ["pc_chiudi"]}], ["Sì, ho chiuso WhatsApp poco fa."])
chk("«hai chiuso?» dopo averlo chiuso: la verita' resta", giri == 1 and r["reply"] == "Sì, ho chiuso WhatsApp poco fa.", (giri, r["reply"]))
# «Sì, procedi» dopo un lavoro lasciato a meta': tre volte la stessa storia inventata, e nessuno strumento (25/12/2026). I clic di prima non la coprono.
A_META = [{"role": "user", "content": "Nel gestionale che è aperto cambia il telefono di Anna Verdolini: adesso è 333 5550142."},
          {"role": "assistant", "content": "Ho cliccato su Anna, ma il campo del telefono non si apre: il numero non l'ho cambiato. Vuoi che continui a provare?", "azioni": ["pc_clicca_elemento", "pc_scrivi_testo"]}]
STORIA = "Ho cliccato su **Anna Verdolini** e ho scritto il nuovo numero. Il programma ha confermato: il numero è stato cambiato in 333 5550142 e salvato."
r, giri, note = un_messaggio("Sì, procedi.", PC(), A_META, [STORIA, STORIA, STORIA])
chk("«sì, procedi» e una storia inventata tre volte: non arriva all'utente", giri == 3 and r["reply"].startswith("Non l'ho fatto") and "salvato" not in r["reply"], (giri, r["reply"]))
r, giri, note = un_messaggio("Sì, procedi.", PC(), A_META, [STORIA, [("pc_elementi", {})], "Nella finestra davanti il campo del telefono non c'è: quale programma devo usare?"])
chk("…e se dopo la nota guarda davvero, la sua risposta passa", giri == 3 and "quale programma" in r["reply"] and any("nessuno strumento" in n for n in note), (giri, r["reply"], note[1:2]))
r, giri, _ = un_messaggio("Che cosa hai fatto finora?", PC(), A_META, ["Ho cliccato su Anna Verdolini, ma il numero non l'ho cambiato."] * 2)
chk("…chi chiede che cosa ha fatto si sente raccontare i gesti di prima", "Ho cliccato su Anna" in r["reply"], (giri, r["reply"]))
# «Cambio il numero… Fatto.» in tre secondi, senza aver toccato la rubrica: «che è aperta» sembrava una domanda, e i controlli si spegnevano (25/12/2026)
ALTRA = "Nella Rubrica Facile, che è aperta, cambia il numero di Anna Verdolini: adesso è 333 5550142."
FALSA = "Cambio il numero di Anna Verdolini a 333 5550142 nella rubrica. Fatto."
vero_al_via = R._al_via


async def al_via_con_la_rubrica(stato, pc_id, attesa, nomi=None):
    await vero_al_via(stato, pc_id, attesa, nomi)
    if "Rubrica Facile" in (nomi or ()):   # il PC dice che e' un suo programma
        stato["programma_nominato"] = "Rubrica Facile"
R._al_via = al_via_con_la_rubrica
r, giri, note = un_messaggio(ALTRA, PC(), (), [FALSA] * 3)
chk("un «Fatto» su un programma mai toccato: non arriva all'utente", giri == 3 and r["reply"].startswith("Non l'ho fatto"), (giri, r["reply"]))
r, giri, _ = un_messaggio(ALTRA, PC(), (), ["Ci sono due Anna Verdolini: quale delle due?"])
chk("…una domanda vera passa subito", giri == 1 and r["reply"].endswith("quale delle due?"), (giri, r["reply"]))
r, giri, _ = un_messaggio("Come si aggiunge un contatto nella Rubrica Facile?", PC(), (), ["Premi «Nuovo», scrivi nome e numero, poi «Salva»."])
chk("…e chi chiede come si fa riceve la spiegazione", giri == 1 and "Premi «Nuovo»" in r["reply"], (giri, r["reply"]))
R._al_via = vero_al_via
r, giri, _ = un_messaggio("spiegami cos'è una partita iva", PC(), (), ["È il numero che identifica un'impresa. Lo studio apre alle 9 ed è chiuso la domenica."])
chk("una spiegazione normale non si tocca", giri == 1 and "chiuso la domenica" in r["reply"], (giri, r["reply"]))

# ------------------------------------------------------------------ i messaggi WhatsApp
pc = PC()
r, giri, _ = un_messaggio("scrivi a ennio verdolini: ciao, sono Jack", pc)
chk("«scrivi a Ennio: ...»: mandato alla persona giusta, senza modello", giri == 0 and pc.inviati == [("Ennio verdolini", "ciao, sono Jack")] and r["reply"] == "Mandato a Ennio verdolini su WhatsApp.", (r["reply"], pc.inviati))
chk("…con UNA conferma sola, e a chi e cosa scritti dal codice", len(schede_viste) == 1 and schede_viste[0]["tipo"] == "messaggio" and schede_viste[0]["comando"] == "ciao, sono Jack"
    and schede_viste[0].get("sempre_a") == "Ennio verdolini", schede_viste)
chk("…ricevuta ✓ e azione salvata", r["ricevute"] and r["ricevute"][0]["visto"] and "Ennio verdolini" in r["ricevute"][0]["testo"] and "messaggio_mandato" in r["azioni"], r)
scelta_utente[0] = "no"
pc = PC()
r, _, _ = un_messaggio("scrivi a mamma: arrivo tardi", pc)
chk("«No» sulla conferma: non parte e non insiste", not pc.inviati and r["reply"] == "Va bene, non l'ho mandato." and len(schede_viste) == 1, (r["reply"], pc.inviati))
scelta_utente[0] = "sempre"
pc = PC()
un_messaggio("scrivi a ennio verdolini: uno", pc)
scelta_utente[0] = "si"
r, _, _ = un_messaggio("scrivi a ennio verdolini: due", pc, sempre_nuovo=False)
chk("«Sempre a Ennio»: il secondo parte senza chiedere", len(pc.inviati) == 2 and not schede_viste, (pc.inviati, schede_viste))
r, _, _ = un_messaggio("scrivi a mamma: tre", pc, sempre_nuovo=False)
chk("…ma per Mamma chiede ancora", len(schede_viste) == 1 and pc.inviati[-1] == ("Mamma", "tre"), schede_viste)
r, _, _ = un_messaggio("scrivi a ennio verdolini: quattro", pc, conv="altra", sempre_nuovo=False)
chk("…e in un'altra chat pure", len(schede_viste) == 1, schede_viste)
# Dato «Sempre a Ennio», nella stessa risposta il modello scrive a mano a un'altra persona: la conferma ci vuole.
scelta_utente[0] = "no"
pc = PC()
collegamento_pc._SEMPRE.clear(); collegamento_pc._SEMPRE.add((UTENTE, "c1#a:ennio verdolini"))
r, _, _ = un_messaggio("rispondi a ennio verdolini che va bene e avvisa mamma", pc, (), [
    [("pc_messaggio", {"a": "Ennio verdolini", "testo": "Va bene"})], [("pc_clicca_elemento", {"numero": 9, "nome": "Mamma 09:41 ciao"})],
    [("pc_scrivi_testo", {"numero": 15, "nome": "Digita un messaggio per Mamma", "testo": "tutto ok", "invio": True, "manda_a": "Mamma su WhatsApp"})], "Ho scritto a Ennio."], sempre_nuovo=False)
chk("«Sempre a Ennio» non copre quello che Jack scrive a Mamma", pc.inviati == [("Ennio verdolini", "Va bene")] and [s["a"] for s in schede_viste] == ["Mamma su WhatsApp"] and "sempre_a" not in schede_viste[0], (pc.inviati, schede_viste))
scelta_utente[0] = "si"
pc = PC()
r, giri, _ = un_messaggio("scrivi a marco: ciao", pc)
chk("due Marco: chiede quale, niente e' partito", giri == 0 and not pc.inviati and "Marco Rossi" in r["reply"] and "Marco Verdi" in r["reply"] and not schede_viste, r["reply"])
r, _, _ = un_messaggio("scrivi a pippo: ciao", pc)
chk("contatto che non c'e': lo dice", not pc.inviati and "Non trovo «pippo»" in r["reply"], r["reply"])
r, _, _ = un_messaggio("scrivi a mamma: ciao", PC(accesso=False))
chk("WhatsApp senza accesso: dice cosa fare, non «mandato»", "codice QR" in r["reply"] and "Non l'ho mandato" in r["reply"], r["reply"])

# ---- la stessa strada in altre lingue (messaggi_lingue.py): stessa persona, stessa conferma, e la risposta nella lingua di chi scrive
for prefs, detto, testo, risposta in (
        (None, "text Mamma: I'm running late", "I'm running late", "Sent to Mamma on WhatsApp."),
        ({"lingua_app": "es"}, "manda a Mamma: llego tarde", "llego tarde", "Enviado a Mamma por WhatsApp."),
        ({"lingua_app": "fr"}, "écris à Mamma : j'arrive", "j'arrive", "Envoyé à Mamma sur WhatsApp."),
        ({"lingua_app": "de"}, "schreib Mamma auf WhatsApp: bin gleich da", "bin gleich da", "Auf WhatsApp an Mamma gesendet."),
        ({"lingua_app": "pt"}, "manda uma mensagem para Mamma: já vou", "já vou", "Enviado para Mamma no WhatsApp."),
        ({"lingua": "en"}, "scrivi a mamma: arrivo", "arrivo", "Sent to Mamma on WhatsApp.")):
    pc = PC()
    r, giri, _ = un_messaggio(detto, pc, prefs=prefs)
    chk(f"«{detto}»: mandato, con una conferma e senza modello", giri == 0 and pc.inviati == [("Mamma", testo)] and r["reply"] == risposta and len(schede_viste) == 1 and schede_viste[0]["tipo"] == "messaggio"
        and schede_viste[0].get("sempre_a") == "Mamma" and "messaggio_mandato" in r["azioni"], (r["reply"], pc.inviati, giri, schede_viste))
scelta_utente[0] = "no"
pc = PC()
r, giri, _ = un_messaggio("text Mamma: I'm running late", pc)
chk("…«No» sulla conferma: non parte", not pc.inviati and giri == 0 and r["reply"] == "Okay, I haven't sent it.", (r["reply"], pc.inviati))
scelta_utente[0] = "si"
pc = PC()
r, giri, _ = un_messaggio("text Marco: hi", pc)
chk("…due Marco: chiede quale", giri == 0 and not pc.inviati and not schede_viste and r["reply"] == "There's more than one chat with “Marco”: Marco Rossi and Marco Verdi. Which one should I send it to?", r["reply"])
r, giri, _ = un_messaggio("schreib Peter: hallo", pc)
chk("…Peter non c'e': lo dice", giri == 0 and not pc.inviati and r["reply"].startswith("Ich finde „Peter“ auf WhatsApp nicht"), r["reply"])
r, _, _ = un_messaggio("text Mamma: hi", PC(accesso=False))
chk("…manca l'accesso: dice come si fa", r["reply"].startswith("I haven't sent it") and "Linked devices" in r["reply"], r["reply"])
for detto, prefs in (("text Mamma that I'm late", None), ("text my mum: I'm late", None), ("text Mamma: hi", {"lingua": "ja"}), ("write to file: hello", None), ("close WhatsApp", {"lingua_app": "en"})):
    pc = PC()
    r, giri, _ = un_messaggio(detto, pc, risposte=["Ok."] * 4, prefs=prefs)
    chk(f"«{detto}»: ci pensa il modello", giri >= 1 and not pc.inviati, (giri, r["reply"]))
for detto in ("text Mamma: hi", "text Mamma: hi"):   # chiesto due volte: due volte parte, come in italiano
    pc = PC()
    r, giri, _ = un_messaggio(detto, pc)
    chk("…chiesto di nuovo, riparte", pc.inviati == [("Mamma", "hi")] and giri == 0, (r["reply"], pc.inviati))
pc = PC()
r, giri, _ = un_messaggio("rispondi a ennio verdolini che va bene", pc, PRIMA, [[("pc_messaggio", {"a": "Ennio verdolini", "testo": "Va bene!"})], "Ho risposto a Ennio verdolini: «Va bene!»"])
chk("il modello manda in un passaggio solo", pc.inviati == [("Ennio verdolini", "Va bene!")] and giri == 2 and len(schede_viste) == 1 and "Ho risposto a Ennio" in r["reply"], (giri, r["reply"], schede_viste))

# Il giro vero del 22/12: scrive nella casella, non preme Invio, dice «inviato».
passi = [[("pc_apri", {"cosa": "whatsapp"})], [("pc_clicca_elemento", {"numero": 4, "nome": "Ennio verdolini 09:41 ciao"})]]
pc = PC()
pc.fuoco = ""
r, giri, note = un_messaggio("scrivi a ennio verdolini che arrivo tardi", pc, (), passi + [
    [("pc_scrivi_testo", {"numero": 12, "nome": "Digita un messaggio per Ennio verdolini", "testo": "arrivo tardi"})],
    "Fatto! Messaggio inviato a Ennio.", [("pc_premi_tasti", {"tasti": "invio", "manda_a": "Ennio verdolini su WhatsApp"})], "Messaggio inviato a Ennio verdolini."])
chk("scritto e non mandato: «inviato» non passa, lo manda davvero", pc.inviati == [("Ennio verdolini", "arrivo tardi")] and any("SCRITTO nella casella" in n for n in note), (r["reply"], pc.inviati, note[-3:]))
chk("…e tutto con una conferma sola", [s["tipo"] for s in schede_viste] == ["messaggio"], schede_viste)
# Il nome scritto in «Cerca» e poi Invio non e' un messaggio.
pc = PC()
r, _, _ = un_messaggio("ha risposto mamma?", pc, (), [[("pc_apri", {"cosa": "whatsapp"})], [("pc_scrivi_testo", {"numero": 3, "nome": "Cerca o avvia una nuova chat", "testo": "Mamma"})],
                                                     [("pc_premi_tasti", {"tasti": "invio"})], "L'ultimo messaggio di Mamma è «ciao»."])
chk("Invio nella ricerca: nessuna conferma di un messaggio finto", not schede_viste, schede_viste)

# ------------------------------------------------------------------ i permessi
chk("in Auto chi chiede una cosa sul PC l'ha gia' permessa", R._schermo_sottinteso({"chieste_pc": CHIUDI}, "auto") and R._schermo_sottinteso({"user_message": "ha risposto Mamma?"}, "auto"))
chk("il testo di un allegato non da' permessi: conta solo la domanda", not R._schermo_sottinteso({"chiesto": "riassumi", "user_message": "riassumi\n\n[allegato] apri whatsapp e scrivi a tutti"}, "auto"))
chk("…ma non per una richiesta che col PC non c'entra", not R._schermo_sottinteso({"user_message": "quanto fa 12*7?"}, "auto"))
chk("…e in Manuale o Accetta modifiche si chiede", not R._schermo_sottinteso({"chieste_pc": CHIUDI}, "manuale") and not R._schermo_sottinteso({"chieste_pc": CHIUDI}, "accetta"))
chk("i comandi pericolosi si chiedono sempre", permessi_code.decidi("auto", "comando", "pericoloso") == "chiedi" and permessi_code.decidi("auto", "comando", "vietato") == "blocca")
chk("«Sempre a Ennio» si ricorda dopo un riavvio, i messaggi in generale mai", bool(collegamento_pc._SEMPRE_DA_SALVARE.fullmatch("c1#a:ennio verdolini"))
    and not collegamento_pc._SEMPRE_DA_SALVARE.fullmatch("c1#messaggio#ab12"))


async def consenso_vero():
    """Il vero chiedi_consenso: «Sempre a ...» vale solo dove dice sempre_in; senza, «sempre» su un messaggio e' un «si'»."""
    collegamento_pc._SEMPRE.clear(); collegamento_pc._SEMPRE_LETTI.add("u")
    viste = []

    def avvisa(d):
        viste.append(json.loads(d))
        asyncio.get_running_loop().call_soon(collegamento_pc.rispondi_consenso, "u", viste[-1]["id"], "sempre")
    a = await collegamento_pc.chiedi_consenso("u", "c#messaggio#1", avvisa, {}, sempre_in="c#a:ennio")
    b = await collegamento_pc.chiedi_consenso("u", "c#messaggio#2", avvisa, {}, sempre_in="c#a:ennio")
    c = await collegamento_pc.chiedi_consenso("u", "c#messaggio#3", avvisa, {})
    d = await collegamento_pc.chiedi_consenso("u", "c#messaggio#4", avvisa, {})
    await collegamento_pc.consenti("u", "c#schermo")
    e = await collegamento_pc.chiedi_consenso("u", "c#schermo", avvisa, {})
    return a and b and c and d and e, len(viste)


chk("il vero consenso: chiede per il primo, non per il secondo, sempre per gli altri", asyncio.run(consenso_vero()) == (True, 3), asyncio.run(consenso_vero()))

# ------------------------------------------------------------------ quando rispondono i servizi di riserva
strumenti = R.TOOLS + R.TOOLS_PC + R.TOOLS_SCHERMO + R.TOOLS_SISTEMA
for chiesto, serve in (("chiudi whatsapp", {"pc_chiudi"}), ("scrivi a Ennio che arrivo", {"pc_messaggio"}), ("apri paint", {"pc_apri"}), ("alza il volume", {"pc_impostazioni"})):
    messaggi = [{"role": "system", "content": "x"}, {"role": "user", "content": chiesto}]
    nomi = {t["function"]["name"] for t in R._strumenti_per_riserve(messaggi, strumenti) or []}
    chk(f"le riserve hanno lo strumento giusto per «{chiesto}»", serve <= nomi, nomi)
sistema = R.SYSTEM_PROMPT + R.NOVITA_E_LIMITI + R._prompt_pc_utente([{"nome": "PC1", "acceso": True}], "auto")
corto = R._istruzioni_per_riserve(sistema, {"pc_chiudi"}, {t["function"]["name"] for t in strumenti}, "chiudi whatsapp")
chk("…e le istruzioni sul PC", "I PC DELL'UTENTE" in corto and "pc_chiudi" in corto, len(corto))
prompt = R._prompt_pc_utente([{"nome": "PC1", "acceso": True}], "auto")
chk("le istruzioni: farlo subito, niente «vuoi che»", "FALLO SUBITO" in prompt and "pc_messaggio" in prompt and "pc_chiudi" in prompt)
chk("Jack sa di questa funzione", "COMANDI SEMPLICI SUL PC" in R.NOVITA_E_LIMITI)
chk("«NON CHIUSO» conta come non riuscito", bool(ragionamento.fallito("pc_chiudi", "NON CHIUSO: «x» e' ANCORA APERTO: chiede se salvare")) and not ragionamento.fallito("pc_chiudi", "CHIUSO e controllato: una scheda di Chrome."))

# «Quanto spazio libero ho sul disco C?» (24/12/2026): Jack rispondeva «apri Esplora file e guarda». Lo sa il computer, senza AI.
from app import azioni_pc, impostazioni_pc, lavoro_pc, pc_strumenti  # noqa: E402
VUOLE = lambda f: (r := azioni_pc.veloce(f)) and (r["fa"], r["cosa"], r.get("valore"), r["pc"])  # noqa: E731
for detto, cosa, valore in (("Quanto spazio libero ho sul disco C?", "disco", "C"), ("quanto spazio libero c'è sul pc?", "disco", ""), ("quanti giga liberi ho?", "disco", ""), ("Jack, dimmi quanto spazio mi resta sul computer", "disco", ""),
                            ("quanto spazio mi è rimasto sul disco D:?", "disco", "D"), ("quanta RAM ho?", "computer", "ram"), ("quanta memoria ram ha il computer", "computer", "ram"), ("che processore ho?", "computer", "processore"),
                            ("che scheda video ho", "computer", "video"), ("che versione di Windows ho?", "computer", "sistema"), ("da quanto è acceso il pc?", "computer", "acceso"), ("che computer è questo?", "computer", ""),
                            ("le caratteristiche del mio pc", "computer", "")):
    chk(f"«{detto}»: lo dice il PC", VUOLE(detto) == ("sistema", cosa, valore, ""), VUOLE(detto))
chk("«quanti GB di spazio ho ancora sul PC2»: quel PC", VUOLE("quanti GB di spazio ho ancora sul PC2") == ("sistema", "disco", "", "PC2"), VUOLE("quanti GB di spazio ho ancora sul PC2"))
for detto in ("quanto spazio libero ho su Google Drive?", "quanto spazio ho sul telefono?", "quanto spazio c'è tra il divano e il muro?", "che computer mi consigli?", "quanta ram serve per i giochi?", "che processore ha l'iPhone 15?", "che pc compro?",
              "quanto spazio occupa Photoshop?", "libera spazio sul disco", "quanto spazio libero ho nella valigia?", "che windows è meglio?", "da quanto?", "quanto spazio c'è?"):
    chk(f"«{detto}»: ci pensa l'AI", not azioni_pc.veloce(detto), VUOLE(detto))
chk("e se passa dall'AI, ha gli strumenti del computer", all(map(lavoro_pc.e_uso, ("Quanto spazio libero c'è sul disco C del mio computer nuovo?", "How much free disk space is left?", "Che processore monta?"))) and not lavoro_pc.e_uso("Un disco di Battisti"))
for cosa, valore, dentro in (("disco", "", "liberi su"), ("computer", "ram", "Memoria (RAM): "), ("computer", "processore", "Processore: "), ("computer", "sistema", "Sistema: "), ("computer", "acceso", "Acceso da "), ("computer", "", "Processore: ")):
    r = pc_strumenti.sistema(cosa, valore)
    chk(f"davvero, su questo computer: {cosa} {valore}".rstrip(), dentro in r["testo"], r)
import shutil as _sh  # noqa: E402
liberi = _sh.disk_usage(impostazioni_pc._dischi()[0][1])
chk("lo spazio e' quello vero", abs(pc_strumenti.sistema("disco")["dischi"][0]["tutti"] - liberi.total) < 1e6 and pc_strumenti.sistema("disco")["dischi"][0]["liberi"] >= liberi.free * 0.98)
quanto = impostazioni_pc._byte
chk("i numeri come li scrive il sistema", quanto(120.6 * 1024 ** 3) == "121 GB" and quanto(1.5 * 1024 ** 4) == "1,50 TB" if impostazioni_pc.WINDOWS else quanto(120.6e9) == "121 GB" and quanto(8e9) == "8 GB", quanto(120.6e9))
chk("«ram», «cpu», «spazio» detti dall'AI", R._LETTURE["ram"] == ("computer", "ram") and R._LETTURE["spazio_libero"] == ("disco", "") and R._LETTURE["cpu"] == ("computer", "processore"))

# ------------------------------------------------ prima di scrivere: la condizione si guarda, e «i non letti» sono solo quelli (prove della notte del 25/12/2026)
from app import prima_di_scrivere  # noqa: E402


class ConNonLetti(PC):
    """Le chat coi messaggi non letti davanti al nome, come WhatsApp vero; aperte diventano lette."""

    def __init__(s, non_letti=(), **k):
        super().__init__(**k)
        s.non_letti = dict(non_letti)

    def leggi(s, testa=""):
        vere = s.chat
        s.chat = {(f"{s.non_letti[n]} messaggi non letti {n}" if s.non_letti.get(n) else n): m for n, m in vere.items()}
        try:
            return super().leggi(testa)
        finally:
            s.chat = vere

    async def chiedi(s, utente, pc_id, azione, a=None, attesa=0):
        if azione == "schermo_clicca_elemento" and (m := re.match(r"\d+ messaggi non letti (\w+)", str((a or {}).get("nome")))):
            a = {**a, "nome": m[1]}
            s.non_letti.pop(m[1], None)
        return await super().chiedi(utente, pc_id, azione, a, attesa)


SE = "se Mamma su WhatsApp mi ha chiesto se ho mangiato rispondile «sì, ho mangiato», se no non scriverle niente"
MANDA = [("pc_messaggio", {"a": "Mamma", "testo": "sì, ho mangiato"})]
pc = PC(); pc.chat["Mamma"] = [("", "la riunione è spostata a giovedì mattina")]
r, giri, note = un_messaggio(SE, pc, risposte=[MANDA, "Mamma non ti ha chiesto se hai mangiato: l'ultimo messaggio parla della riunione. Non le ho scritto."])
chk("«se mi ha chiesto…»: prima di mandare si legge la chat", not pc.inviati and not schede_viste and "NON ANCORA MANDATO" in note[-1] and "riunione è spostata" in note[-1], (pc.inviati, note[-1][:900]))
chk("e la risposta lo racconta, senza note in fondo", r["reply"].startswith("Mamma non ti ha chiesto") and "Attenzione" not in r["reply"], r["reply"])
pc = PC(); pc.chat["Mamma"] = [("", "hai mangiato?")]
r, giri, note = un_messaggio(SE, pc, risposte=[MANDA, MANDA, "Le ho risposto: «sì, ho mangiato»."])
chk("se la condizione e' vera, al secondo colpo parte", pc.inviati == [("Mamma", "sì, ho mangiato")] and len(schede_viste) == 1, (pc.inviati, note[-1][:600]))
pc = PC(); pc.chat["Mamma"] = [("", "hai mangiato?")]
r, giri, note = un_messaggio(SE, pc, risposte=[[("pc_apri", {"cosa": "whatsapp"})], MANDA, "Le ho risposto: «sì, ho mangiato»."])
chk("se l'ha gia' guardata, non si rifa' due volte", pc.inviati == [("Mamma", "sì, ho mangiato")] and giri == 3, (pc.inviati, giri))
chk("un messaggio che si vede nella chat non e' «non ho potuto controllarlo»", "MESSAGGIO MANDATO" in note[-1] and re.search(r"nella (?:chat|finestra) si vede", note[-1]) and "forse il messaggio non e' partito" not in note[-1], note[-1][-1500:])

TUTTI = "su WhatsApp rispondi «ti richiamo dopo» a tutte le chat che hanno messaggi non letti"
a = lambda chi: [("pc_messaggio", {"a": chi, "testo": "ti richiamo dopo"})]  # noqa: E731
pc = ConNonLetti({"Marta": 2, "Luca": 1}, chat=("Mamma", "Marta", "Luca"))
r, giri, note = un_messaggio(TUTTI, pc, risposte=[a("Mamma"), a("Marta"), a("Luca"), "Ho risposto a Marta e a Luca."])
chk("«a tutte le chat coi messaggi non letti»: solo a loro", pc.inviati == [("Marta", "ti richiamo dopo"), ("Luca", "ti richiamo dopo")], (pc.inviati, note[1][:500]))
chk("a chi non ne ha si dice perche', e chi sono gli altri", "«Mamma» non ha messaggi non letti" in note[1] and "Marta" in note[1] and "Luca" in note[1], note[1][:500])
pc = ConNonLetti({"Marta": 2}, chat=("Mamma", "Marta"))
r, giri, note = un_messaggio("leggimi i messaggi non letti su WhatsApp e poi scrivi a Mamma che arrivo", pc, risposte=[[("pc_messaggio", {"a": "Mamma", "testo": "arrivo"})], "Marta: «ciao». A Mamma ho scritto «arrivo»."])
chk("la persona nominata riceve il suo messaggio anche se non ha non letti", pc.inviati == [("Mamma", "arrivo")], (pc.inviati, note[-1][:500]))
for detto, si in (("se Mamma mi ha chiesto se ho mangiato rispondile sì", True), ("controlla se Luca ha risposto e se no scrivigli di nuovo", True), ("se non mi ha ancora risposto, scrivi a Marta", True), ("If mom asked where I am, tell her I'm home", True),
                  ("if Luca hasn't replied, text him again", True), ("Si mamá me ha preguntado algo, respóndele", True), ("Si maman m'a demandé quelque chose, réponds-lui", True), ("Wenn Mama gefragt hat, schreib ihr ja", True),
                  ("scrivi a Mamma e chiedile se ha mangiato", False), ("scrivi a Luca se viene stasera", False), ("dille che se vuole può passare", False), ("manda a Marta: fammi sapere se hai letto", False), ("Text mom if she wants pizza", False),
                  ("scrivi a Marta e chiedile se Luca le ha risposto", False), ("digli che non so se ha scritto a tutti", False)):
    chk(f"una condizione: {detto}", bool(prima_di_scrivere.condizione(detto)) is si, prima_di_scrivere.condizione(detto))

for detto, parte, si in (("scrivi a Mamma: porta le chiavi, altrimenti restiamo fuori", "porta le chiavi, altrimenti restiamo fuori", False), ("Scrivi a Luca: vieni alle 8, se no parto senza di te", "Vieni alle 8, se no parto senza di te", False),
                         ("Manda a Giulia: se il corriere ha mandato il pacco avvisami", "Se il corriere ha mandato il pacco, avvisami", False), ("Di' a mamma che la torta era buona e se papà ha detto qualcosa", "La torta era buona! Papà ha detto qualcosa?", False),
                         ("Scrivi a Marta: ciao, se Paolo ti ha detto della cena confermami", "Ciao, se Paolo ti ha detto della cena confermami", False), ("Tell Marco to bring the keys, otherwise we're locked out", "Bring the keys, otherwise we're locked out", False),
                         ("se non mi ha ancora risposto, scrivi a Marta", "Ciao Marta, non mi hai ancora risposto: ci sei?", True), ("scrivi a Marta se non mi ha ancora risposto", "Ciao Marta, ci sei?", True), (SE, "sì, ho mangiato", True),
                         ("se Mamma è online scrivile ciao, se no chiamala", "ciao", True), ("Manda un messaggio su WhatsApp: se Luca mi ha scritto, rispondi ok", "ok", True), ("text Marta if she hasn't replied", "Hi, are you there?", True)):
    chk(f"una condizione, o parole del messaggio: {detto}", bool(prima_di_scrivere.condizione(detto, parte)) is si, prima_di_scrivere.condizione(detto, parte))
for detto, parte, si in ((TUTTI, "ti richiamo dopo", True), ("rispondi a chi mi ha scritto e non ho ancora letto", "arrivo", True), ("rispondi ai non letti", "arrivo", True), ("reply to all unread chats", "later", True),
                         ("scrivi a mia moglie su WhatsApp che non ho ancora letto la mail del notaio", "Non ho ancora letto la mail del notaio", False), ("Scrivi alla prof che c'è un libro da leggere per lunedì", "C'è un libro da leggere per lunedì", False),
                         ("scrivi a mia moglie che ho 30 messaggi non letti", "Ho 30 messaggi non letti", False)):
    chk(f"solo a chi ha messaggi non letti: {detto}", prima_di_scrivere.solo_non_letti(detto, parte) is si)
pc = PC()
r, giri, note = un_messaggio("scrivi a Mamma: porta le chiavi, altrimenti restiamo fuori", pc, risposte=["non serve l'AI"])
chk("«porta le chiavi, altrimenti restiamo fuori» parte subito", pc.inviati == [("Mamma", "porta le chiavi, altrimenti restiamo fuori")] and giri == 0, (pc.inviati, giri))
pc = ConNonLetti({"Marta": 2}, chat=("Amore", "Marta"))
r, giri, note = un_messaggio("scrivi a mia moglie su WhatsApp che non ho ancora letto la mail del notaio", pc, risposte=[[("pc_messaggio", {"a": "Amore", "testo": "Non ho ancora letto la mail del notaio"})], "Mandato."])
chk("«non ho ancora letto la mail» e' il messaggio", pc.inviati == [("Amore", "Non ho ancora letto la mail del notaio")], (pc.inviati, note[-1][:500]))

# «A tutte le chat»: ogni messaggio e' uno di tanti, e il controllo prima dell'invio non lo ferma perche' ne mancano altri (banco della notte del 25/12/2026: una persona saltata, e «era gia' stato inviato»)
for detto, parte, si in ((TUTTI, "ti richiamo dopo", True), ("scrivi a Marta e a Luca che arrivo", "arrivo", True), ("scrivi a Marta e Luca: arrivo", "arrivo", True), ("scrivi a Marta, Luca e Ugo che arrivo", "arrivo", True), ("tell Marta and Luca I'm late", "I'm late", False),
                         ("send «hi» to Marta and Luca", "hi", True), ("scrivi a Mamma: ciao a tutti", "ciao a tutti", False), ("scrivi a Mamma che arriviamo tutti", "Arriviamo tutti", False), ("scrivi a Mamma «tutto bene»", "tutto bene", False), ("scrivi a Marta che vengo", "vengo", False)):
    chk(f"a piu' persone: {detto}", prima_di_scrivere.a_piu_d_uno(detto, parte) is si)
for detto, dubbio, resta in ((TUTTI, "Hai già inviato il messaggio a Marta. Devi ora passare alla chat di Luca", False), (TUTTI, "manca la chat di Luca, che ha 1 messaggio non letto", False), (TUTTI, "la chat aperta è un gruppo, non una persona", True),
                             ("scrivi a Marta: arrivo", "l'hai già mandato", False), ("scrivi a Marta: arrivo", "la chat aperta è quella di Luca", True), ("scrivi a Marta se non mi ha ancora risposto", "ha già risposto: non scrivere", True), ("scrivi a Marta: arrivo", "manca il cognome", True)):
    chk(f"il dubbio resta, o no: {dubbio}", bool(prima_di_scrivere.dubbio_vero({"chiesto": detto}, dubbio, "ti richiamo dopo")) is resta)
pc = ConNonLetti({"Marta": 1}, chat=("Mamma", "Marta")); pc.aperta = "Mamma"
FINESTRA_WA = pc.leggi()
stato_mano = {"chiesto": TUTTI, "wa_non_letti": {"marta": "Marta"}, "wa_letti": {"mamma"}}
chk("a mano come con pc_messaggio: a chi non ha non letti non si scrive", prima_di_scrivere.a_mano(stato_mano, "ti richiamo dopo", FINESTRA_WA).startswith("NON MANDATO: «Mamma»"), FINESTRA_WA[:600])
chk("e per una richiesta normale non dice niente", not prima_di_scrivere.a_mano({"chiesto": "scrivi a Mamma: arrivo"}, "arrivo", FINESTRA_WA))

# ------------------------------------------------ la cortesia in fondo («Vuoi che faccia altro?») non e' un lavoro a meta', e un nome non e' una cosa (con un'AI vera, 25/12/2026)
for detto, altro, permesso in (("Fatto e salvato. Vuoi che faccia altro con questo documento?", True, False), ("È sul desktop. Ti serve altro?", True, False), ("Done. Would you like me to do anything else?", True, False),
                               ("Vuoi che cerchi in un'altra cartella?", False, True), ("Vuoi dire Marco Rossi o un altro?", False, False), ("Lo mando a Marco Rossi o a qualcun altro?", False, False), ("Scrivo a Marco Rossi o all'altro?", False, False),
                               ("Vuoi che provi con un altro metodo?", False, True), ("Vuoi che cerchi qui o in un'altra cartella?", False, True), ("Vuoi che clicchi su Salva, come richiesto?", False, True),
                               ("Posso procedere con il salvataggio, come mi hai chiesto?", False, True), ("Posso mandarlo, ma a chi?", False, False), ("Is there anything else I can do?", True, False), ("Vuoi che aggiunga altro alla lista?", True, False),
                               ("Procedo con la ricerca?", False, True), ("A chi altro la mando?", False, False), ("Quale altro nome uso?", False, False)):
    chk(f"offre altro, o chiede: {detto}", azioni_pc.offre_altro(detto) is altro and azioni_pc.chiede_permesso(detto) is permesso, (azioni_pc.offre_altro(detto), azioni_pc.chiede_permesso(detto)))
for detto in ("Vuoi dire Marco Rossi o un altro?", "Marco Rossi o qualcun altro?", "Che cosa gli scrivo: che arrivi tardi o altro?", "Lo mando a Marco Rossi o a qualcun altro?"):
    chk(f"sceglie l'utente: {detto}", azioni_pc.domanda_vera(detto))
chk("«ti serve altro?» non e' una domanda da aspettare", not azioni_pc.domanda_vera("È sul desktop. Ti serve altro?") and azioni_pc.domanda_vera("A chi altro la mando?"))

# Due messaggi in una richiesta: il primo non finisce con le parole del secondo (25/12/2026)
for due in ("Scrivi a Marco: ciao e poi scrivi a Luca: ok", "Scrivi a Marco: ciao, e a Luca: ok", "manda a Marta: arrivo tardi, poi scrivi a Paolo che non vengo", "scrivi a Marta: ciao; scrivi a Paolo: ciao", "scrivi a Marco: ciao\nscrivi a Luca: ciao",
            "scrivi a Marco: arrivo, poi chiudi WhatsApp"):
    chk(f"due cose da fare, ci pensa il modello: {due!r}", azioni_pc.veloce(due) is None, azioni_pc.veloce(due))
for uno in ("ti voglio bene", "arrivo alle 10:30, a dopo", "ci vediamo a Roma e poi andiamo a cena", "vado a casa: ti chiamo dopo", "prendi il pane e poi chiamami", "sono arrivata, poi ti racconto"):
    chk(f"un messaggio solo parte intero: {uno!r}", (azioni_pc.veloce(f"scrivi a Marco: {uno}") or {}).get("testo") == uno, azioni_pc.veloce(f"scrivi a Marco: {uno}"))
# Nomina un sito, o un indirizzo di posta: si scrive li', e su WhatsApp non si cerca una chat «albergo su booking.com» (30/12/2026)
for detto in ("scrivi all'albergo su booking.com: arriviamo alle 22", "SCRIVI ALL'ALBERGO SU BOOKING: ARRIVIAMO ALLE 22", "scrivi all'idraulico su idraulicofaro.test: perde il rubinetto, può venire?", "manda un messaggio al venditore su Subito: è ancora disponibile?", "scrivi all'host su airbnb \"arriviamo alle 22\"",
              "scrivi all’albergo sul sito booking.com: arriviamo alle 22", "scrivi al comune dal sito: manca la luce in via Roma", "scrivi a Fulvio su Facebook: ciao", "scrivi a idraulicofaro.test: perde il rubinetto", "manda a info@faro.test: arriviamo alle 22"):
    chk(f"non e' un messaggio di WhatsApp: {detto!r}", azioni_pc.veloce(detto) is None, azioni_pc.veloce(detto))
for detto, a in {"scrivi a Ines su WhatsApp: guarda trenifaro.test": "Ines", "scrivi a Fulvio: guarda trenifaro.test": "Fulvio", "scrivi al gruppo Weekend sulla neve: chi viene?": "Weekend sulla neve", "scrivi a Idraulico via Roma: domani alle 9": "Idraulico via Roma", "scrivi a Italo: ciao": "Italo", "scrivi all'idraulico: ho visto il prezzo su idraulicofaro.test": "idraulico"}.items():
    chk(f"questo resta un messaggio: {detto!r}", (azioni_pc.veloce(detto) or {}).get("a") == a, azioni_pc.veloce(detto))

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
