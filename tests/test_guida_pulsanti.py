"""«Dove cambio la voce?», «come apro il terminale?»: il riquadro sui pulsanti di Jack (app/guida_pulsanti.py, static/guida.js).
- quali frasi lo chiedono, e quelle che ci somigliano e invece parlano d'altro (WhatsApp, un sito, il proprio codice);
- ogni posto percorso nella pagina vera, coi clic veri del mouse, al computer e sul telefono: ogni passo indica un pulsante che si vede e si puo' premere;
- «Portami lì», il menu che si richiude, un messaggio nuovo, la guida chiusa con la x;
- quello che si scrive o si dice in chat mentre il riquadro e' in un sito: «fatto», «non lo trovo», una domanda.
Uso: python tests/test_guida_pulsanti.py [frasi] [computer] [code] [telefono] [strade] [parole]     (senza niente: tutto)"""
import asyncio
import json
import os
import pathlib
import re
import socket
import sys
import threading
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1", SECRET_KEY="prova-guida-jack")
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from app import config, guida, guida_pulsanti, preferenze  # noqa: E402

assert not config.SUPABASE_URL and not config.DATI_LOCALI, "mai i dati veri"
ko = fatti = 0
PARTI = [a for a in sys.argv[1:] if not a.startswith("-")] or ["frasi", "computer", "code", "telefono", "strade", "parole"]
FOTO = os.environ.get("FOTO_GUIDA")


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    ko += not cond
    print("OK  " if cond else "FAIL", cosa, "" if cond else str(extra)[:600], flush=True)


# ------------------------------------------------------------------ le frasi
CODE = """dove apro il terminale?|terminale
dove trovo il terminale|terminale
come si apre il terminale?|terminale
non trovo il terminale|terminale
guidami ad aprire il terminale|terminale
where is the terminal?|terminale
dov'è il browser?|browser
dove vedo le modifiche?|modifiche
dove sono i miei file?|file
dove trovo i file della sessione?|file
dove vedo i programmi accesi in background?|attivita
come apro il pannello laterale?|pannello
dove cambio i permessi?|permessi
come faccio a farti fare tutto da solo?|permessi
come cambio cartella?|cartella
dove scelgo la cartella?|cartella
come collego un altro pc?|computer
dove vedo i miei pc?|computer
dove cambio la voce di Jack?|voce
guidami a cambiare la voce di Jack|voce
come si archivia questa sessione?|archivia chat
dove elimino questa chat?|elimina chat
dove trovo le impostazioni di Jack?|impostazioni"""
CHAT = """dove cambio la voce?|voce
come cambio la voce di Jack?|voce
come si cambia la tua voce?|voce
Jack, dove cambio la tua voce?|voce
where do i change the voice?|voce
dove trovo le impostazioni?|impostazioni
dove sono le impostazioni di Jack?|impostazioni
come metto il tema scuro su Jack?|tema
come si mette la modalità scura in quest'app?|tema
how do i change the theme in this app?|tema
come cambio il colore dell'app?|colore
come ingrandisco il testo su Jack?|dimensione del testo
dove cambio la lingua di quest'app?|lingua
come cambio la lingua di Jack?|lingua
dove cambio la password di Jack?|password
come cambio la password qui?|password
come cambio l'email del mio account Jack?|email
dove cambio la foto del profilo in quest'app?|foto del profilo
come elimino il mio account Jack?|elimina account
come attivo la verifica in due passaggi su Jack?|verifica in due passaggi
dove vedo quanto ho usato Jack?|uso
come disdico l'abbonamento a Jack?|disdici
come disdico Jack?|disdici
dove trovo le fatture di Jack?|fatture
come faccio a uscire da Jack?|uscire
come elimino questa chat?|elimina chat
dove rinomino questa chat?|rinomina chat
come faccio a condividere questa conversazione?|condividi chat
come scarico questa chat?|scarica chat
come blocco questa chat?|blocca chat
come apro una nuova chat?|nuova chat
dove inizio una nuova chat?|nuova chat
dove trovo le vecchie chat?|cerca chat
come apro una chat temporanea?|chat temporanea
come si fa una chat in incognito?|chat temporanea
come ti mando una foto?|allegati
come allego un file?|allegati
come parlo con te a voce?|a voce
dove collego Gmail?|connettori
come collego Google Calendar?|connettori
dove trovo i connettori?|connettori
dove spengo le notifiche di Jack?|notifiche
come vedo cosa ricordi di me su Jack?|memoria
dove cancello la memoria di Jack?|memoria
come attivo Ehi Jack?|ehi jack
dov'è Jack Code?|jack code
come si scarica Jack?|scarica l'app
come faccio ad avere risposte più brevi da Jack?|risposte
dove segnalo un problema di Jack?|assistenza
dove vedo le novità di Jack?|novita"""
# Le stesse parole, ma si parla d'altro (o lo fa Jack da se', o e' una spiegazione): nella chat
NO_CHAT = """come archivio una chat?
come archivio una chat su WhatsApp?
come elimino una chat di telegram?
dove trovo le chat archiviate?
come cancello tutte le chat?
come blocco una chat?
come fisso una chat in alto?
come metto il tema scuro?
come metto il tema scuro su Windows?
come cambio lingua al telefono?
come cambio la password?
come cambio la password di Gmail?
come cambio la voce di Alexa?
come cambio la voce in un video?
come cambio voce al navigatore?
dove trovo il pin della carta?
dove carico i documenti per il bonus?
dove carico il file della tesi?
come allego un file a una mail?
come allego una foto su Outlook?
dove metto il microfono per registrare la batteria?
dove posso parlare con qualcuno?
dove trovo le impostazioni del telefono?
come collego Gmail al telefono?
come collego Spotify alla macchina?
come collego Spotify ad Alexa?
come si crea un progetto?
come si fa un progetto?
dove trovo i miei progetti di scuola?
come disdico l'abbonamento della palestra?
come disdico Netflix?
come elimino l'account Instagram?
come esco da WhatsApp web?
come esco da questa situazione?
come uscire dalla depressione
come faccio a uscire con lei?
come cambio il colore dei capelli?
come cambio colore alle pareti?
dove sono i limiti della funzione?
quanti messaggi posso mandare con te?
perché Jack non mi manda le notifiche?
come mai Jack non risponde?
come funziona la memoria di Jack?
come si usa il terminale?
cos'è Jack Code?
quanto costa Jack Plus?
Jack, come si toglie la ruggine?
Jack, come cambio la password di Facebook?
elimina questa chat
rinomina questa chat Vacanze
archivia questa chat
voglio eliminare questa chat
vorrei archiviare questa chat
metti il tema scuro
cambia la voce
apri il terminale
mostrami il terminale
mostrami le notifiche
come si dice colore in inglese?
come si scrive una mail formale?
come faccio a cambiare lavoro?
come cambio piano telefonico?
come passo a Iliad?
dove trovo la ricevuta del bonifico?
come contatto l'INPS?
come faccio ad allegare un pdf alla domanda di disoccupazione?
dove vedo il saldo della Postepay?
come ricarico la Postepay?
dove trovo una nuova casa?
come parlo con mia figlia?
come parlare con te di un problema serio?
come si apre una partita iva?
dove si scarica il modello 730?
come si installa Jack stecca nella cassa?
dove trovo un cavo jack?
come collego il jack delle cuffie?
la voce di Jack Nicholson come si imita?
come si regola la voce quando si canta?
come cambio la voce verbale in passiva?
come faccio a cambiare la voce di Jack? non funziona
come vedo le notifiche di WhatsApp su Jack?"""
# In Jack Code davanti c'e' spesso un sito, o il proprio codice
NO_CODE = """dove cambio la password?
dove trovo le impostazioni?
dove clicco?
dove cambio la lingua qui?
dove creo un progetto?
come cambio il tema del sito?
dove metto il colore nel css?
apri il terminale
mostrami le modifiche
mostrami il terminale
fammi vedere i file
come si usa il browser?
dove sbaglia il codice?
come cambio la password di Netflix?
dove trovo le notifiche?
come aggiungo una voce al menu?
come cambio la voce del menu?
dove metto il file di configurazione?
in quale file sta la funzione login?
come leggo un file in python?
come chiedo il permesso della fotocamera in javascript?
dove gestisco i permessi degli utenti nel codice?
come faccio a creare una cartella con node?"""


def frasi() -> None:
    for righe, code in ((CODE, True), (CHAT, False)):
        storte = [(s, nome, p.nome if p else None) for s, nome in (r.split("|") for r in righe.splitlines()) if (p := guida_pulsanti.chiede(s, code)) is None or p.nome != nome]
        ver(not storte, f"{len(righe.splitlines())} domande su dove sta una cosa di Jack, {'in Jack Code' if code else 'nella chat'}", storte)
    for righe, code in ((NO_CHAT, False), (NO_CODE, True)):
        storte = [(s, p.nome) for s in righe.splitlines() if (p := guida_pulsanti.chiede(s, code))]
        ver(not storte, f"{len(righe.splitlines())} che ci somigliano e parlano d'altro, {'in Jack Code' if code else 'nella chat'}", storte)
    prima = [{"role": "user", "content": "come silenzio un gruppo su whatsapp?"}, {"role": "assistant", "content": "Apri il gruppo e tocca il nome."}]
    ver(not any(guida_pulsanti.chiede(s, False, history=prima) for s in ("come apro una nuova chat?", "dove trovo le impostazioni?", "dove cambio la voce?", "come allego un file?")), "dopo aver parlato di WhatsApp, le impostazioni sono quelle di WhatsApp")
    # «Nell'app» e «qui», quando si parlava dell'app di un altro: usciva «Disdici» di Jack a chi chiedeva della palestra (27/12/2026).
    detta = lambda x: [{"role": "user", "content": x}, {"role": "assistant", "content": "Dimmi che cosa ti serve."}]  # noqa: E731
    loro = [(x, s) for x, domande in (("mi sono iscritta in palestra e mi hanno fatto scaricare la loro app", ("dove vedo il mio abbonamento nell'app", "come disdico l'abbonamento nell'app", "come faccio a uscire dall'account nell'app", "come elimino l'account nell'app")),
                                      ("ho aperto l'app della mia banca e non capisco niente", ("dove cambio il pin qui", "ok e dove trovo le ricevute nell'app")), ("come silenzio un gruppo su whatsapp?", ("e dove trovo le notifiche nell'app", "dove cambio la lingua qui")))
            for s in domande if guida_pulsanti.chiede(s, False, history=detta(x))]
    ver(not loro, "«nell'app» e «qui» dopo aver parlato dell'app di un altro: risponde l'AI", loro)
    sue = [s for s in ("come disdico l'abbonamento a Jack?", "come elimino il mio account di Jack?", "Jack, dove cambio la tua voce?") if not guida_pulsanti.chiede(s, False, history=detta("ho aperto l'app della mia banca e non capisco niente"))]
    ver(not sue and guida_pulsanti.chiede("dove cambio il tema nell'app", False), "ma chi dice Jack, o non ha parlato d'altro, riceve la risposta giusta", sue)
    ver(guida_pulsanti.chiede("dove apro il terminale?", True, dal_telefono=True) is None, "dal telefono il pannello del PC non c'e': risponde l'AI")
    # il pulsante sotto una risposta su Jack
    strada = "Vai in **Impostazioni › Voce** e scegli quella che ti piace."
    ver(guida_pulsanti.detto(strada).passi == guida_pulsanti._imp("voce") and guida_pulsanti.detto("Impostazioni › Voce oppure Impostazioni › Aspetto") is None and guida_pulsanti.detto("Apri le impostazioni.") is None,
        "una risposta che nomina una sezione sola si puo' far vedere")
    storia = [{"role": "user", "content": "Jack, che voci hai?"}, {"role": "assistant", "content": strada}]
    ver(guida_pulsanti.capita(guida.MOSTRAMI, storia, False).nome == "detto: voce", "toccando «Mostrami dove cliccare»")
    altra = [{"role": "user", "content": "come cambio la voce su TikTok?"}, {"role": "assistant", "content": strada}]
    ver(guida_pulsanti.capita(guida.MOSTRAMI, altra, False) is None, "ma non le impostazioni di un'altra app")
    nomi = [p.nome for p in guida_pulsanti.POSTI]
    ver(len(set(nomi)) == len(nomi) and all(p.passi and p.dice and p.certo in ("", "sempre", "solo", "qui") and p.dove in ("", "code", "chat") for p in guida_pulsanti.POSTI), "i posti sono scritti bene")
    inizio = time.perf_counter()
    for _ in range(3):
        for s in (NO_CHAT + "\n" + NO_CODE).splitlines():
            guida_pulsanti.chiede(s, False)
    ver(time.perf_counter() - inizio < 3, "e riconoscerle non si sente", time.perf_counter() - inizio)
    lunga = "dove " + "come posso cambiare " * 6 + "la voce"
    inizio = time.perf_counter()
    guida_pulsanti.chiede(lunga, False)
    ver(time.perf_counter() - inizio < .3, "nemmeno con una frase fatta apposta")


# ------------------------------------------------------------------ la pagina
FINTI = r"""(() => {
  const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
  const su = { "/api/code/pc": { pc: [{ id: "p1", nome: "PC", acceso: true, versione: "24" }] }, "/api/code/file": { file: [], cartelle: [] }, "/api/code/modifiche": { file: [] },
               "/api/code/editor": { ok: true, attivita: [], voci: [], file: [], testo: "" }, "/api/code/schermo": { img: "", h: "x" } };
  const vera = window.fetch;
  const abbonamento = { piano: "plus", piano_ora: "plus", prezzo: 20, rinnovo: "27 gennaio", annuale: false };
  window.fetch = async (u, o) => {
    const via = String(u?.url || u).replace(location.origin, "").split("?")[0];
    if (window.__pc && su[via]) return J(su[via]);
    const r = await vera(u, o);
    if (via !== "/api/whoami" || !r.ok) return r;
    const d = await r.json();
    return J({ ...d, pagamenti: { ...d.pagamenti, abbonamento } }); // uno abbonato: «Disdici» e «Carta e fatture» compaiono solo cosi'
  };
  window.__detti = [];
})()"""
# Il disegno e' quello vero; in piu' si tiene quello che dice, e dove.
PRONTA = """(async () => {
  document.documentElement.dataset.animazioni = "off";
  for (const x of document.querySelectorAll("#novita, dialog.novita, .overlay-conferma")) x.remove();
  if (!window.JackSegno) await new Promise((ok) => { const s = document.createElement("script"); s.src = %s; s.onload = ok; document.head.append(s); });
  const vero = window.JackSegno.disegno;
  window.JackSegno.disegno = (J) => { const g = vero(J), m = g.mostra; g.mostra = (o) => { const r = m(o); window.__detti.push({ testo: o.testo, perche: o.perche, passo: o.passo, fallo: o.fallo, tinta: o.tinta, ok: r.ok }); return r; }; return g; };
  return document.querySelector("#novita") ? "il giro delle novita' e' ancora li'" : "ok";
})()"""
DOVE = """(() => { const el = window.GuidaJack.qui; if (!el) return null; const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, su = document.elementFromPoint(x, y);
  return { x, y, w: r.width, h: r.height, n: window.__detti.length, detto: window.__detti.at(-1), scritta: (el.textContent || el.getAttribute("aria-label") || el.title || "").replace(/\\s+/g, " ").trim().slice(0, 60),
    suo: !!su && (el === su || el.contains(su) || su.contains(el)), dentro: x > 0 && y > 0 && x < innerWidth && y < innerHeight, chi: el.id || el.className }; })()"""
CHIUDI = """(async () => { window.GuidaJack.basta(); const fine = performance.now() + 2500, pausa = () => new Promise((f) => setTimeout(f, 30));
  document.body.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
  const imp = document.getElementById("imp");
  if (imp && !imp.hidden) { imp.querySelector("[data-imp-chiudi]").click(); while (!imp.hidden && performance.now() < fine) await pausa(); }
  document.querySelector("#pannello-pc:not([hidden]) .pp-chiudi")?.click();
  if (!JACK_COMPUTER) chiudiSidebar();
  if (window.__conv && conversazioneAttivaId !== window.__conv) { await apriConversazione(window.__conv); if (!JACK_COMPUTER) chiudiSidebar(); }
  await pausa(); window.__detti.length = 0; return [imp?.hidden, document.querySelector(".sidebar")?.className]; })()"""


class Pagina:
    def __init__(self, s, dito: bool):
        self.s, self.dito = s, dito

    async def clic(self, x, y):
        if self.dito:
            await self.s.manda("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
            await self.s.manda("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
            return
        for tipo in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.s.manda("Input.dispatchMouseEvent", type=tipo, x=x, y=y, button="none" if tipo == "mouseMoved" else "left", clickCount=0 if tipo == "mouseMoved" else 1)

    async def foto(self, nome):
        if FOTO:
            import base64
            r = await self.s.manda("Page.captureScreenshot", format="png")
            (pathlib.Path(FOTO) / f"{nome}.png").write_bytes(base64.b64decode(r["data"]))

    async def chiedi(self, p, lingua="it"):
        await self.s.valuta(f"window.dispatchEvent(new CustomEvent('jack-guida', {{ detail: {json.dumps(guida_pulsanti.da_mostrare(p, lingua))} }}))")

    async def indicato(self, dopo=0, secondi=6.0):
        """Il pulsante col riquadro, quando e' uno nuovo."""
        fine = time.monotonic() + secondi
        while time.monotonic() < fine:
            d = await self.s.valuta(DOVE)
            if d and d.get("n", 0) > dopo:
                return d
            await asyncio.sleep(.03)
        return None

    async def percorri(self, p, foto="") -> tuple[list, str]:
        """Segue la guida cliccando dove dice, fino all'ultimo passo (che non si clicca se ha una conseguenza)."""
        await self.chiedi(p)
        visti, n = [], 0
        for giro in range(len(p.passi) + 2):
            d = await self.indicato(n)
            if not d:
                return visti, f"dopo {len(visti)} passi non indica niente"
            n, fine = d["n"], time.monotonic() + 2.5
            while time.monotonic() < fine:   # il menu sta ancora entrando, o la pagina sta scorrendo fin li': si clicca quando e' fermo, come farebbe chiunque
                await asyncio.sleep(.08)
                prima, d = d, await self.s.valuta(DOVE) or d
                if d["dentro"] and d["suo"] and (d["x"], d["y"]) == (prima["x"], prima["y"]):
                    break
            visti.append((d["detto"]["testo"], d["scritta"], d["detto"]["passo"]))
            if foto:
                await asyncio.sleep(.35)
                await self.foto(f"{foto}-{giro + 1}")
            if not d["detto"]["ok"] or not d["dentro"] or not d["suo"] or d["w"] < 4 or d["h"] < 4:
                return visti, f"il pulsante non si puo' premere: {d}"
            conta = re.fullmatch(r"(\d+)/(\d+)", d["detto"]["passo"] or "1/1")
            if conta[1] == conta[2]:
                return visti, ""
            await self.clic(d["x"], d["y"])
        return visti, "non finisce mai"


async def percorsi(b, server, dito: bool, code: bool, solo=None, s=None) -> None:
    from app import auth
    s = s or await b.scheda()
    if dito:
        await s.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=2, mobile=True)
        await s.manda("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
    await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI + (";window.__pc = true;" if code else ""))
    await s.apri(server["indirizzo"] + ("/code" if code else f"/chat?c={server['conv']}"), {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, 1.2,
                 "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack")
    pronta = await s.valuta(PRONTA % json.dumps(f"{guida_pulsanti.SEGNO}?v={guida_pulsanti.impronta()}"))
    ver(pronta == "ok", f"la pagina e' pronta ({'telefono' if dito else 'computer'}{', Jack Code' if code else ''})", (pronta, s.errori))
    pag, di_fila = Pagina(s, dito), 0
    await s.valuta(f"window.__conv = {json.dumps('' if code else server['conv'])}")
    for p in guida_pulsanti.POSTI:
        if p.dove == ("chat" if code else "code") or code and p.dove != "code" or solo and p.nome not in solo:
            continue
        await s.valuta(CHIUDI)
        if di_fila >= 5:
            ver(False, "cinque di fila non vanno: mi fermo qui")
            break
        if p.nel_browser:   # «Scarica l'app» non c'e' sul Jack di prova (127.0.0.1), come dentro l'app
            await s.valuta("window.dentroApp = () => true")
            await pag.chiedi(p)
            ver(await pag.indicato(secondi=1) is None, f"nell'app non si indica «{p.nome}», che li' non c'e'")
            await s.valuta("window.dentroApp = () => false")
            continue
        visti, guasto = await pag.percorri(p, foto=f"{'t' if dito else 'c'}-{p.nome.replace(' ', '-').replace(chr(39), '')}" if FOTO else "")
        di_fila = di_fila + 1 if guasto else 0
        ver(not guasto, f"{'telefono' if dito else 'computer'}: {p.nome} · " + " → ".join(t for t, _, _ in visti), f"{guasto} | {visti} | {s.errori[-2:]}")
    ver(not s.errori, "nessun errore nella pagina", s.errori[:4])


async def strade(b, server, s=None) -> None:
    """Quello che succede davvero: «Portami lì», il menu che si richiude, la x, un messaggio nuovo, chi va per la sua strada."""
    from app import auth
    s = s or await b.scheda()
    await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
    await s.apri(server["indirizzo"] + f"/chat?c={server['conv']}", {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, 1.2,
                 "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack")
    await s.valuta(PRONTA % json.dumps(f"{guida_pulsanti.SEGNO}?v={guida_pulsanti.impronta()}"))
    pag = Pagina(s, False)
    await s.valuta(f"window.__conv = {json.dumps(server['conv'])}")
    di = {p.nome: p for p in guida_pulsanti.POSTI}

    def scritto(n) -> str:
        return n.get("nodeValue", "") + "".join(map(scritto, n.get("children", [])))

    async def pezzo(quale):
        """Il centro di un pulsante della nuvoletta: sta in un pezzo chiuso della pagina, che la pagina non vede."""
        radice = (await s.manda("DOM.getDocument", depth=-1, pierce=True))["root"]
        coda = [radice]
        while coda:
            n = coda.pop()
            attr = dict(zip(n.get("attributes", [])[::2], n.get("attributes", [])[1::2]))
            if n["nodeName"] == "BUTTON" and quale in (attr.get("class"), scritto(n)):
                try:
                    q = (await s.manda("DOM.getBoxModel", nodeId=n["nodeId"]))["model"]["border"]
                    return sum(q[::2]) / 4, sum(q[1::2]) / 4
                except RuntimeError:
                    pass
            coda += [*n.get("children", []), *n.get("shadowRoots", []), *([n["contentDocument"]] if "contentDocument" in n else [])]
        return None

    async def premi(quale) -> bool:
        fine = time.monotonic() + 3
        while time.monotonic() < fine:
            if dove := await pezzo(quale):
                await asyncio.sleep(.35)   # la nuvoletta arriva dolcemente
                await pag.clic(*(await pezzo(quale) or dove))
                return True
            await asyncio.sleep(.08)
        return False

    stato = "({ attiva: window.GuidaJack.attiva, imp: !document.getElementById('imp').hidden, menu: !!document.getElementById('menu-contestuale'), segno: !!document.querySelector('[popover=manual]:popover-open') })"

    # «Portami lì»: fa lui i clic fino alla voce, e li' si ferma
    await s.valuta(CHIUDI)
    await pag.chiedi(di["voce"])
    d = await pag.indicato()
    ver(d["detto"]["fallo"] == "Portami lì" and await premi("Portami lì"), "nella nuvoletta c'e' «Portami lì»", d)
    arrivato = await s.finche("window.__detti.at(-1)?.testo === 'Scegli qui la voce'", 6)
    d = await s.valuta(DOVE)
    ver(arrivato and d["suo"] and d["dentro"] and (await s.valuta(stato))["imp"], "e porta fino alla voce, che si sceglie da se'", (d, await s.valuta(stato)))
    ver(d["detto"]["fallo"] == "" and not await s.valuta("!!document.querySelector('.imp-foglio')"), "l'ultimo clic resta suo", d)

    # «Portami lì» non fa mai un clic che ha una conseguenza
    await s.valuta(CHIUDI)
    await pag.chiedi(di["elimina chat"])
    await pag.indicato()
    await premi("Portami lì")
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Elimina»'", 5) and (await s.valuta(stato))["menu"], "«Elimina» lo indica e basta", await s.valuta("window.__detti"))
    await asyncio.sleep(.5)
    ver(not await s.valuta("!!document.querySelector('.overlay-conferma:not([hidden])')") and await s.valuta("!!conversazioni.find((c) => c.id === window.__conv)"), "e la chat e' ancora li'")

    # il menu si richiude da solo, o con Esc: torna a quello che lo riapre
    await s.valuta(CHIUDI)
    await pag.chiedi(di["tema"])
    d = await pag.indicato()
    await asyncio.sleep(.3)
    d = await s.valuta(DOVE)
    await pag.clic(d["x"], d["y"])
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Impostazioni»'", 5), "aperto il menu si passa al suo pulsante")
    await s.valuta("chiudiMenu()")
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Clicca «Lia»'", 6), "richiuso, si torna a quello che lo riapre", await s.valuta("window.__detti.map((x) => x.testo)"))

    # chi va per la sua strada (Impostazioni aperte da un'altra parte) si ritrova il passo giusto
    await s.valuta("window.JackImpostazioni?.apri ? window.JackImpostazioni.apri('aspetto') : apriImpostazioni('aspetto')")
    ver(await s.finche("window.__detti.at(-1)?.testo === 'Scegli qui il tema'", 6), "chi ci arriva da un'altra strada trova il riquadro gia' sul tema", await s.valuta("window.__detti.map((x) => x.testo)"))

    # la x
    await s.valuta(CHIUDI)
    await pag.chiedi(di["voce"])
    await pag.indicato()
    ver(await premi("x") and await s.finche("!window.GuidaJack.attiva", 3) and await s.finche(f"!{stato}.segno", 2), "la x la chiude, e non resta niente nella pagina", await s.valuta(stato))

    # scritta nella casella, dall'inizio alla fine: la risposta, il riquadro; un messaggio nuovo la chiude
    await s.valuta(CHIUDI)
    await s.valuta("(() => { const c = document.getElementById('input-messaggio'); c.value = 'dove cambio la voce?'; c.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('form-invio').requestSubmit(); })()")
    ver(await s.finche("[...document.querySelectorAll('#messaggi .riga.jack')].at(-1)?.textContent.includes('Impostazioni › Voce')", 12), "la risposta e' la strada, a parole")
    ver(await s.finche("window.GuidaJack.attiva && window.__detti.at(-1)?.testo === 'Clicca «Lia»'", 6), "e il riquadro parte da se'", await s.valuta("window.__detti"))
    if FOTO:
        await asyncio.sleep(.6)
        await pag.foto("scritta")
    await s.finche("!inviandoOra", 8)
    await s.valuta("(() => { const c = document.getElementById('input-messaggio'); c.value = 'grazie'; c.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('form-invio').requestSubmit(); })()")
    ver(await s.finche("!window.GuidaJack.attiva", 3), "un messaggio nuovo la chiude")
    ver(not s.errori, "nessun errore nella pagina", s.errori[:4])


class Finta:
    """Una guida in corso in un sito, senza sito: capisce le parole come quella vera (guida.py)."""
    def __init__(self):
        from contextvars import copy_context
        self.contesto, self.domande, self.detti, self.finita = copy_context(), [], [], asyncio.Event()

    async def detto(self, testo):
        self.detti.append(testo)
        che = guida.parola(testo)
        if che == "basta":
            self.finita.set()
        if che:
            return "È in alto, a destra." if che == "trova" else ""
        if not guida.e_una_domanda(testo):
            return None
        await asyncio.sleep(.5)
        self.domande.append(f"**{testo}**\nNo, è gratis.")
        return "No, è gratis."


async def parole(b, server, s=None) -> None:
    """Mentre segui il riquadro in un sito: quello che scrivi o dici arriva subito alla guida, il resto si mette in fila."""
    from app import ai_router, auth, storage, voce
    vere, tr = ai_router.chat_completion, voce.trascrivi
    finte = []

    async def finta(history, chiesto, *a, conv_id_corrente="", username="", **k):
        if "guidami" not in chiesto:
            ai_router._evento("testo", "Va bene.")
            return {"reply": "Va bene.", "passi": [], "fonti": [], "azioni": []}
        g = Finta()
        finte.append(g)
        chi = (username or "lia", conv_id_corrente or conv)
        guida._IN_CORSO[chi] = g
        ai_router._evento("stato", "Segui il riquadro nella pagina")
        ai_router._evento("guida", "1")
        try:
            await asyncio.wait_for(g.finita.wait(), 60)
        finally:
            guida._IN_CORSO.pop(chi, None)
            ai_router._evento("guida", "")
        testo = "\n\n".join([*g.domande, "Fatto: sei arrivato."])
        ai_router._evento("testo", testo)
        return {"reply": testo, "passi": ["Segui il riquadro nella pagina"], "fonti": [], "azioni": []}

    async def capito(dati, nome="", lingua="auto", **k):
        return "non lo trovo"

    conv = storage.crea_conversazione("lia")["id"]
    storage.salva_messaggio(conv, "user", "ciao")
    storage.salva_messaggio(conv, "assistant", "Ciao!")
    storage.aggiorna_titolo_automatico(conv, "Prova")
    ai_router.chat_completion, voce.trascrivi = finta, capito
    s = s or await b.scheda()
    try:
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=FINTI)
        apri = lambda: s.apri(server["indirizzo"] + f"/chat?c={conv}", {auth.COOKIE_NAME: auth.create_session_token("lia", "questo")}, 1, "typeof statoAccount !== 'undefined' && statoAccount.username && window.GuidaJack")
        await apri()
        scrivi = lambda t: s.valuta("((t) => { const c = document.getElementById('input-messaggio'); c.value = t; c.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('form-invio').requestSubmit(); return [c.value, codaMessaggi.length, document.querySelector('.guida-tu')?.textContent || '']; })(" + json.dumps(t) + ")")
        vista = "({ tu: document.querySelector('.guida-tu')?.textContent, lui: document.querySelector('.guida-lui')?.textContent, fila: codaMessaggi.map((m) => m.testo), casella: document.getElementById('input-messaggio').value })"
        await scrivi("guidami su Netflix")
        ver(await s.finche("document.querySelector('.ragiona-frase')?.textContent.startsWith('Segui il riquadro')", 10), "la guida e' partita")
        r = await scrivi("devo pagare?")
        ver(r == ["", 0, "devo pagare?"], "la domanda si vede subito, e non va in fila", r)
        ver(await s.finche("document.querySelector('.guida-lui')?.textContent === 'No, è gratis.'", 5), "e la risposta le arriva sotto, con la guida ancora li'", await s.valuta(vista))
        if FOTO:
            await asyncio.sleep(.4)
            await Pagina(s, False).foto("parole")
        await scrivi("fatto")
        ver(await s.finche("!document.querySelector('.guida-detti')", 4) and finte[0].detti == ["devo pagare?", "fatto"], "«fatto» si vede nella pagina: in chat non resta niente", (await s.valuta(vista), finte[0].detti))
        await scrivi("Aggiungi un pulsante alla pagina")
        ver(await s.finche("codaMessaggi.length === 1", 4) and not await s.valuta("!!document.querySelector('.guida-detti')"), "un altro lavoro aspetta il suo turno in fila", await s.valuta(vista))
        await s.valuta("mandaVocale(new File([new Uint8Array(4000)], 'Vocale 3s.weba', { type: 'audio/webm' }))")
        ver(await s.finche("document.querySelector('.guida-lui')?.textContent === 'È in alto, a destra.'", 6) and (await s.valuta(vista))["tu"] == "non lo trovo", "detto a voce e' uguale", await s.valuta(vista))
        # la pagina si ricarica: chi riapre la chat puo' ancora parlarle
        await s.valuta("codaMessaggi.length = 0; aggiornaCodaMessaggio()")
        await apri()
        ver(await s.finche("inviandoOra && document.querySelector('.ragiona.vivo')", 8), "riaperta la chat, la guida e' ancora li'")
        await asyncio.sleep(.3)
        await scrivi("e' sicuro?")
        ver(await s.finche("document.querySelector('.guida-lui')?.textContent === 'No, è gratis.'", 5), "e risponde anche dopo", await s.valuta(vista))
        await scrivi("Poi fammi un riassunto")
        await s.finche("codaMessaggi.length === 1", 4)
        await scrivi("basta")
        ver(await s.finche("[...document.querySelectorAll('#messaggi .riga.jack')].some((r) => /devo pagare\\?[\\s\\S]*gratis[\\s\\S]*sei arrivato/.test(r.textContent))", 12), "alla fine le domande restano nella risposta", await s.valuta("document.getElementById('messaggi').innerText.slice(-500)"))
        ver(await s.finche("!codaMessaggi.length && [...document.querySelectorAll('#messaggi .riga.jack')].at(-1)?.textContent.includes('Va bene.')", 10) and not await s.valuta("!!document.querySelector('.guida-detti')"),
            "e quello che era in fila parte", await s.valuta(vista))
        await s.finche("!inviandoOra", 5)
        ver(not s.errori, "nessun errore nella pagina", s.errori[:4])
    finally:
        ai_router.chat_completion, voce.trascrivi = vere, tr


def accendi() -> dict:
    import uvicorn
    from app import main, rotte_conversazioni, storage, users
    users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
    conv = storage.crea_conversazione("lia")["id"]
    for i in range(3):
        storage.salva_messaggio(conv, "user", f"Consigliami il libro numero {i + 1}")
        storage.salva_messaggio(conv, "assistant", "Prova **Il barone rampante**: si legge in tre sere.")
    storage.aggiorna_titolo_automatico(conv, "Libri per l'inverno")
    rotte_conversazioni._condividi("lia", conv)
    with socket.socket() as presa:
        presa.bind(("127.0.0.1", 0))
        porta = presa.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=porta, log_level="error", lifespan="off"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(.05)
    return {"indirizzo": f"http://127.0.0.1:{porta}", "conv": conv}


async def nel_browser(solo) -> None:
    import pilota
    if not pilota.si_puo():
        print("OK   qui non c'e' un browser da guidare: la parte nella pagina e' saltata")
        return
    server = accendi()
    async with pilota.Browser() as b:
        if "computer" in PARTI:
            await percorsi(b, server, False, False, solo)
        if "code" in PARTI:
            await percorsi(b, server, False, True, solo)
        if "telefono" in PARTI:
            await percorsi(b, server, True, False, solo)
        if "strade" in PARTI:
            await strade(b, server)
        if "parole" in PARTI:
            await parole(b, server)


if "frasi" in PARTI:
    frasi()
if set(PARTI) - {"frasi"}:
    asyncio.run(nel_browser([a[1:].replace("_", " ") for a in sys.argv[1:] if a.startswith("-")]))
print(f"\n{fatti - ko} su {fatti}")
os._exit(1 if ko else 0)
