"""Le foto di Jack Code: la prima schermata, una sessione coi passaggi, il pannello col browser e le schede, le domande, sul computer e sul telefono, chiaro e scuro.
   python code_foto.py <cartella delle foto> [nomi delle scene]"""
import asyncio
import base64
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(os.environ.get("JACK_COPIA") or pathlib.Path(__file__).resolve().parents[2])
for _n in ("SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN",
           "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "BREVO_API_KEY", "RENDER_EXTERNAL_URL"):
    os.environ[_n] = ""
CASA = pathlib.Path(tempfile.mkdtemp(prefix="jack-foto-")).resolve()
os.environ.update(DATI_LOCALI="", JACK_SENZA_CORNICE="1", SECRET_KEY="t", JACK_PERSONALE="", JACK_PC_DATI=str(CASA / "dati"))
sys.path.insert(0, str(RADICE))
sys.path.insert(0, str(RADICE / "tests"))
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import httpx  # noqa: E402
import pilota  # noqa: E402
import uvicorn  # noqa: E402

from app import auth, collegamento_pc, condivisioni, config, pc_strumenti, piani, rotte_conversazioni, storage, team, users  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL
FOTO = pathlib.Path(sys.argv[1]); FOTO.mkdir(parents=True, exist_ok=True)
SOLO = sys.argv[2:]
pc_strumenti._casa = lambda: CASA
pc_strumenti._documenti = lambda: CASA / "Documenti"
pc_strumenti._di_sistema = lambda p: False


async def chiedi(utente, pc, azione, argomenti=None, attesa=0, **_):
    return await asyncio.to_thread(pc_strumenti.esegui, azione, argomenti or {})

collegamento_pc.chiedi = chiedi
collegamento_pc.collegato = lambda *a: True
collegamento_pc.elenco = lambda *a, **k: [{"id": "p1", "nome": "PC di Luca", "acceso": True, "in_linea": True, "versione": pc_strumenti.VERSIONE, "copia": True}]
piani.ammette = lambda *a, **k: True
U = "luca"
users.registra(U, "luca@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
users.registra("ines", "ines@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
import in_prova; in_prova.team_creati()  # noqa: E402,E702
team.crea("ines", "Verdolini Impianti", "azienda", "caldaie")

PASSI = ["Cerco sul web «Verdolini Forniture»…", "Apro verdolini-forniture.example…", "Guardo la pagina «Chi siamo»…", "Leggo il catalogo…", "Metto insieme quello che ho visto…"]
RISPOSTA = """Il sito di **Verdolini Forniture** è chiaro e si gira bene. Ti dico com'è fatto:

- **Prima pagina**: una foto grande del magazzino e tre pulsanti (Catalogo, Preventivo, Contatti).
- **Catalogo**: 6 famiglie di prodotti, ognuna con le schede e le misure.
- **Preventivo**: un modulo corto, chiede solo nome, email e cosa ti serve.

Una cosa che non va: sul telefono il menu copre metà della prima foto.

Vuoi che ti prepari una lista di miglioramenti da mandare a chi lo cura?"""


def sessione(nome, messaggi, **file):
    dove = CASA / nome
    dove.mkdir()
    for n, t in file.items():
        (dove / n.replace("_", ".")).write_text(t, encoding="utf-8")
    p = storage.crea_progetto(U, nome, "", "codice")["id"]
    rotte_conversazioni._segna_codice(U, p)
    collegamento_pc.imposta_luogo(U, p, "p1", str(dove), "progetto")
    c = storage.crea_conversazione(U, p)["id"]
    for ruolo, testo, extra in messaggi:
        storage.salva_messaggio(c, ruolo, testo, extra=extra)
    storage.aggiorna_titolo_automatico(c, messaggi[0][3] if len(messaggi[0]) > 3 else nome)
    return c

SITO = """<!doctype html><title>Listino</title><h1>Listino</h1><p>Ciao</p>
<ul><li>Vite 4x30</li><li>Tassello 8</li></ul>
"""
sessione("Preventivi", [("user", "Aggiungi la data ai preventivi", None), ("assistant", "Fatto: la data adesso sta in alto a destra.", None)])
sessione("Magazzino", [("user", "Conta i pezzi", None), ("assistant", "Sono 214.", None)])
UNO = sessione("Sito Verdolini", [("user", "Entra nel sito di Verdolini Forniture e dimmi com'è", None),
                                  ("assistant", RISPOSTA, {"passi": PASSI, "tempi": [2.1, 3.4, 1.2, 4.8, 1.0], "pensato": 12.6, "fonti": []})],
               index_html=SITO, stile_css="body { font-family: Inter; }\nh1 { color: #2563eb; }\n", conti_py="def totale(righe):\n    return sum(r['prezzo'] * r['pezzi'] for r in righe)\n")
storage.aggiorna_titolo_automatico(UNO, "Com'è il sito Verdolini")
TRE = sessione("Bottega online", [("user", "Il sito della bottega deve usare le AI di Modelli Verdolini. Cosa serve?", None),
                                  ("assistant", "Una **chiave**: si crea su Modelli Verdolini e si mette su Nuvola, dove gira il sito.\n\nPosso farlo io, o ti faccio vedere dove cliccare.", None)])
storage.aggiorna_titolo_automatico(TRE, "La chiave per la bottega")


def chat(titolo, *messaggi):
    c = storage.crea_conversazione(U)["id"]
    for ruolo, testo, extra in messaggi:
        storage.salva_messaggio(c, ruolo, testo, extra=extra)
    storage.aggiorna_titolo_automatico(c, titolo)
    return c

for _t in ("Cena di sabato", "Bolletta della luce", "Regalo per Ines", "Viaggio a Lecce"):
    chat(_t, ("user", _t, None), ("assistant", "Va bene.", None))
DUE = chat("Treni per Bologna", ("user", "Che treni ci sono domani mattina per Bologna?", None),
           ("assistant", "Da Firenze ne parte uno ogni mezz'ora. I primi tre:\n\n| Parte | Arriva | Treno |\n|---|---|---|\n| 7:05 | 7:42 | Alta velocità |\n| 7:30 | 9:04 | Regionale |\n| 7:35 | 8:12 | Alta velocità |\n\nIl regionale costa molto meno.",
            {"passi": ["Penso…", "Cerco sul web «treni Firenze Bologna»…", "Metto insieme gli orari…"], "tempi": [0.6, 3.2, 1.4], "pensato": 5.3, "fonti": []}),
           ("user", "E per tornare la sera?", None), ("assistant", "L'ultimo utile parte alle **22:25** e arriva alle 23:02.", {"passi": ["Ragiono sulla domanda…"], "tempi": [3.1], "pensato": 3.4, "fonti": []}))

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
threading.Thread(target=uvicorn.Server(uvicorn.Config(sito, host="127.0.0.1", port=PORTA, log_level="error", access_log=False)).run, daemon=True).start()
B = f"http://127.0.0.1:{PORTA}"
for _ in range(400):
    try:
        if httpx.get(B + "/salute", timeout=1).status_code < 500:
            break
    except httpx.HTTPError:
        time.sleep(0.05)
PRONTA = "typeof statoAccount !== 'undefined' && statoAccount.username && window.JackCode"
PULISCI = "document.querySelectorAll('.novita,#novita,.overlay-conferma:not([hidden]),#avviso').forEach((x) => { if (x.id !== 'avviso') x.remove(); }); 1"
# Il giro delle novita' starebbe davanti a tutto.
SENZA_GIRO = "(() => { const c = new CSSStyleSheet(); c.replaceSync('.novita, #novita { display: none !important; }'); document.adoptedStyleSheets = [...document.adoptedStyleSheets, c]; return 1; })()"
# Il programma per Windows finto: tre schede, e nel riquadro un sito finto.
PONTE = r"""
(() => {
  const W = window.W = { schede: {}, n: 0 };
  let chatW = "";
  const manda = (n, x = {}) => { Object.assign(W.schede[n], x); window.jackBrowser({ che: "scheda", ...W.schede[n] }); };
  const api = { collega_pc: 1, versione_app: async () => ({ versione: 'prova' }), stato_pc: async () => ({ pc_id: "p1", configurato: true, stato: "collegato", utente: "" }), browser: async (c) => {
    if (c.fai === "sessione") { chatW = c.chat; const s = Object.values(W.schede).filter((x) => x.chat === c.chat); return { ok: true, davanti: s.at(-1)?.n || 0 }; }
    if (c.fai === "nuova") { const n = ++W.n; for (const x of Object.values(W.schede)) x.davanti = false;
      W.schede[n] = { n, chat: chatW, titolo: "", url: "", icona: "", carica: false, errore: "", indietro: false, avanti: false, davanti: true, jack: true };
      manda(n, { url: c.url || "" }); return { ok: true, n }; }
    if (c.fai === "scegli") { for (const x of Object.values(W.schede)) x.davanti = x.n === c.n; manda(c.n); }
    return { ok: true };
  } };
  window.pywebview = { api };
  W.apri = async (url, titolo, x = {}) => { const { n } = await api.browser({ fai: "nuova", url }); manda(n, { titolo, indietro: true, ...x }); return n; };
  W.sito = () => { const a = document.querySelector('.pb-area'); a.querySelector('.sito-finto')?.remove(); const d = document.createElement('div'); d.className = 'sito-finto';
    d.style.cssText = 'position:absolute;inset:0;background:#fff;color:#1d2a26;font:15px/1.5 Inter,sans-serif;overflow:hidden';
    d.innerHTML = `<div style="display:flex;align-items:center;gap:22px;padding:14px 26px;border-bottom:1px solid #e6ece9"><b style="font-size:18px;color:#0f6b4f">Verdolini Forniture</b><span style="margin-left:auto">Catalogo</span><span>Preventivo</span><span>Contatti</span><span style="padding:7px 14px;border-radius:8px;background:#0f6b4f;color:#fff">Accedi</span></div>
      <div style="padding:54px 26px;background:linear-gradient(120deg,#dff0e9,#f6faf8)"><div style="font-size:33px;font-weight:700;max-width:420px;line-height:1.15">Tutto per il tuo cantiere, domani mattina</div><div style="margin-top:12px;color:#53635d">Oltre 12.000 articoli pronti in magazzino.</div><div style="display:inline-block;margin-top:22px;padding:11px 20px;border-radius:9px;background:#0f6b4f;color:#fff;font-weight:600">Guarda il catalogo</div></div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:24px 26px">${["Viteria", "Utensili", "Vernici", "Idraulica", "Elettrico", "Sicurezza"].map((x) => `<div style="padding:18px;border:1px solid #e6ece9;border-radius:12px"><b>${x}</b><div style="color:#6b7a74;font-size:13px">Vedi i prodotti</div></div>`).join("")}</div>`;
    a.append(d); };
  dispatchEvent(new Event("pywebviewready")); return 1;
})()
"""


# Una pagina di accesso, e la scheda «Tocca a te» che compare in chat mentre Jack lavora.
SITO_ACCESSO = r"""(() => { const a = document.querySelector('.pb-area'); a.querySelector('.sito-finto')?.remove(); const d = document.createElement('div'); d.className = 'sito-finto';
    d.style.cssText = 'position:absolute;inset:0;background:#f4f7f6;color:#1d2a26;font:15px/1.5 Inter,sans-serif;overflow:hidden;display:grid;place-items:center';
    d.innerHTML = `<div style="width:320px;background:#fff;border:1px solid #e2eae7;border-radius:14px;padding:26px 26px 28px"><b style="font-size:19px;color:#0f6b4f">Verdolini Forniture</b><div style="margin:14px 0 6px;font-size:21px;font-weight:650">Accedi</div>
      ${["Email", "Password"].map((x) => `<div style="margin-top:12px;font-size:13px;color:#5b6b66">${x}</div><div style="height:38px;border:1px solid #cfdad6;border-radius:9px;margin-top:4px"></div>`).join("")}
      <div style="margin-top:20px;height:40px;border-radius:9px;background:#0f6b4f;color:#fff;display:grid;place-items:center;font-weight:600">Entra</div></div>`;
    a.append(d); return 1; })()"""
VIVA = """(() => { const r = window.__viva = creaPensiero(); messaggiEl.append(r); accendiAtomo(r.querySelector('.atomo'));
    for (const t of ['Apro verdoliniforniture.example…', 'Cerco le fatture…', 'Serve il tuo accesso']) aggiungiPassoPensiero(r, t); Fondo.salta(); return 1; })()"""


def tocca(nome, titolo, nota, sito="verdoliniforniture.example"):
    d = json.dumps({"id": nome, "titolo": titolo, "nota": nota, "sito": sito, "pc": "p1", "pc_nome": "PC di Luca"})
    return f"dispatchEvent(new CustomEvent('jack-tocca', {{ detail: {json.dumps(d)} }})); Fondo.salta(); 1"

ENTRA = ("Entra col tuo account", "La password scrivila nella pagina: io non la vedo.")


# I passaggi durano un quarto di secondo: per vederli si fermano a meta'.
FERMA_A_META = r"""(() => {
  const ferma = (a, ms) => { try { a.pause(); a.currentTime = ms; } catch {} };
  const vera = document.startViewTransition?.bind(document);
  if (vera) document.startViewTransition = (f) => { const v = vera(f); v.ready.then(() => { if (window.QUANDO) for (const a of document.getAnimations()) if (a.effect?.pseudoElement?.startsWith('::view-transition')) ferma(a, window.QUANDO); }, () => {}); return v; };
  addEventListener('pagereveal', (e) => { const q = +sessionStorage.getItem('quando'); if (!q || !e.viewTransition) return; e.viewTransition.ready.then(() => { window.FERMATE = 0; for (const a of document.getAnimations()) if (a.effect?.pseudoElement?.startsWith('::view-transition')) { ferma(a, q); window.FERMATE++; } }, () => {}); });
})()"""


async def main():
    async with pilota.Browser("--force-device-scale-factor=1") as b:
        async def pagina(largo, alto, tema, telefono=False, dove="/code", chi=U, pronta=PRONTA):
            s = await b.scheda()
            if telefono:
                await s.manda("Emulation.setDeviceMetricsOverride", width=largo, height=alto, deviceScaleFactor=2, mobile=True)
                await s.manda("Emulation.setTouchEmulationEnabled", enabled=True)
                await s.manda("Emulation.setUserAgentOverride", userAgent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36")
            else:
                await s.manda("Emulation.setDeviceMetricsOverride", width=largo, height=alto, deviceScaleFactor=1, mobile=False)
            await s.manda("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if tema == "scuro" else "light"}])
            await s.apri(B + dove, {auth.COOKIE_NAME: auth.create_session_token(chi)}, 1.6, pronta)
            await s.valuta(SENZA_GIRO)
            await s.valuta(PULISCI)
            await asyncio.sleep(0.5)
            await s.valuta(PULISCI)
            return s

        async def foto(s, nome):
            await asyncio.sleep(0.6)
            (FOTO / f"{nome}.png").write_bytes(base64.b64decode((await s.manda("Page.captureScreenshot", format="png"))["data"]))
            print("foto", nome, s.errori[:3], flush=True)

        def serve(nome):
            return not SOLO or any(x in nome for x in SOLO)

        for tema in ("chiaro", "scuro"):
            if serve("casa"):
                s = await pagina(1440, 900, tema)
                await foto(s, f"pc-{tema}-casa")
                await s.valuta("document.getElementById('btn-menu').click(); 1")
                await foto(s, f"pc-{tema}-casa-senza-menu")
                await s.valuta("document.getElementById('btn-menu').click(); 1")
            if serve("chat"):
                s = await pagina(1440, 900, tema, dove="/chat")
                await s.valuta("document.getElementById('btn-nuova-chat').click(); 1")
                await foto(s, f"pc-{tema}-chat-nuova")
                s = await pagina(1440, 900, tema, dove=f"/chat?c={DUE}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 3", 8)
                await foto(s, f"pc-{tema}-chat")
            if serve("team"):
                s = await pagina(1440, 900, tema, dove="/team", chi="ines", pronta="document.querySelectorAll('.tm-voce').length > 3")
                await foto(s, f"pc-{tema}-team")
            if serve("sessione") or serve("pannello") or serve("vivo") or serve("domande"):
                s = await pagina(1440, 900, tema, dove=f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await foto(s, f"pc-{tema}-sessione")
                await s.valuta("document.querySelector('.ragiona-testa')?.click(); 1")
                await foto(s, f"pc-{tema}-sessione-passi")
                await s.valuta(PONTE)
                await s.valuta("document.getElementById('btn-pannello-pc').click(); 1")
                await asyncio.sleep(0.4)
                await foto(s, f"pc-{tema}-menu-pannello")
                await s.valuta("[...document.querySelectorAll('#menu-contestuale .voce-menu')].find((x) => x.textContent.trim() === 'Browser')?.click(); 1")
                await asyncio.sleep(0.8)
                await s.valuta("(async () => { await W.apri('https://www.ucicinemas.example/film', 'Film al cinema'); await W.apri('https://verdolini.example/', 'verdolini.example'); await W.apri('https://verdoliniforniture.example/', 'Un momento…'); await W.apri('https://www.verdolini-forniture.example/', 'Verdolini Forniture'); W.sito(); return 1; })()")
                await asyncio.sleep(0.5)
                await foto(s, f"pc-{tema}-pannello-browser")
                await s.valuta("""(() => { const r = window.__viva = creaPensiero(); messaggiEl.append(r); accendiAtomo(r.querySelector('.atomo'));
                    for (const t of ['Cerco sul web «Verdolini Forniture»…', 'Apro verdolini-forniture.example…', 'Leggo il catalogo…']) aggiungiPassoPensiero(r, t); Fondo.salta(); return 1; })()""")
                await s.valuta("document.getElementById('form-invio').classList.add('occupata'); 1")
                await asyncio.sleep(2.2)
                await foto(s, f"pc-{tema}-vivo")
                await s.valuta("document.getElementById('form-invio').classList.remove('occupata'); 1")
                await s.valuta("""(() => { const vera = window.fetch; window.fetch = (u, x) => String(u).includes('/api/code/modifiche') ? Promise.resolve(new Response(JSON.stringify({ ok: true, file: [
                    { percorso: 'index.html', stato: 'modificato', piu: 12, meno: 3 }, { percorso: 'stile.css', stato: 'modificato', piu: 28, meno: 6 }, { percorso: 'img/logo.svg', stato: 'nuovo', piu: 9, meno: 0 }] }), { headers: { 'Content-Type': 'application/json' } })) : vera(u, x); return 1; })()""")
                for vista, nome in (("codice", "file"), ("terminale", "terminale"), ("attivita", "attivita"), ("modifiche", "modifiche")):
                    await s.valuta(f"document.querySelector('#pannello-pc [data-vista=\"{vista}\"]')?.click(); 1")
                    await asyncio.sleep(0.7)
                    if vista == "codice":
                        await s.valuta("[...document.querySelectorAll('#pannello-pc .ec-voce')].find((x) => /conti/.test(x.title || x.textContent))?.click(); 1")
                        await asyncio.sleep(0.6)
                    if vista == "terminale":
                        for c in ("ls", "python3 -m http.server 4571"):
                            await s.valuta(f"(() => {{ const r = document.querySelector('#pannello-pc .pt-riga'); r.querySelector('input').value = {c!r}; r.requestSubmit(); return 1; }})()")
                            await asyncio.sleep(1.6)
                    await foto(s, f"pc-{tema}-pannello-{nome}")
                await s.manda("Emulation.setDeviceMetricsOverride", width=1080, height=760, deviceScaleFactor=1, mobile=False)
                await s.valuta("document.querySelector('#pannello-pc [data-vista=\"anteprima\"]')?.click(); 1")
                await asyncio.sleep(0.5)
                await foto(s, f"pc-{tema}-stretto")
                await s.manda("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
                await s.valuta("document.querySelector('.pp-chiudi').click(); window.__viva?.remove(); 1")
                await s.valuta("""(() => { dispatchEvent(new CustomEvent('jack-consenso', { detail: JSON.stringify({ id: 'x1', tipo: 'comando', comando: 'npm install', parole: { titolo: 'Installo le librerie del progetto?', testo: 'npm install', mono: true, luogo: 'PC di Luca · Sito Verdolini', si: 'Sì, installa' } }) }));
                    Attese.mostra('scelta', { id: 'x2', titolo: 'Che colore uso per i pulsanti?', nota: 'Intanto vado avanti col verde.', consigliata: 'v', opzioni: [{ v: 'v', t: 'Verde del logo', n: 'Si riconosce subito' }, { v: 'n', t: 'Nero', n: 'Più serio' }] }); Fondo.salta(); return 1; })()""")
                await foto(s, f"pc-{tema}-domande")
            if serve("tocca"):
                s = await pagina(1440, 900, tema, dove=f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await s.valuta(PONTE)
                await s.valuta("document.getElementById('btn-pannello-pc').click(); 1")
                await asyncio.sleep(0.4)
                await s.valuta("[...document.querySelectorAll('#menu-contestuale .voce-menu')].find((x) => x.textContent.trim() === 'Browser')?.click(); 1")
                await asyncio.sleep(0.8)
                await s.valuta("(async () => { await W.apri('https://verdoliniforniture.example/accedi', 'Accedi · Verdolini Forniture'); return 1; })()")
                await s.valuta(SITO_ACCESSO)
                await s.valuta(VIVA)
                await s.valuta(tocca("a1", *ENTRA))
                await asyncio.sleep(1.2)
                await foto(s, f"pc-{tema}-tocca-accesso")
                await s.valuta("Attese.chiusa({ id: 'a1', esito: 'fatto' }); 1")
                await foto(s, f"pc-{tema}-tocca-fatto")
                await s.valuta(tocca("a2", "Conferma che non sei un robot", "È un controllo del sito, e lo può fare solo una persona."))
                await foto(s, f"pc-{tema}-tocca-robot")
            if serve("passi"):
                s = await pagina(1440, 900, tema, dove=f"/code?c={TRE}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await s.valuta(PONTE)
                await s.valuta("document.getElementById('btn-pannello-pc').click(); 1")
                await asyncio.sleep(0.4)
                await s.valuta("[...document.querySelectorAll('#menu-contestuale .voce-menu')].find((x) => x.textContent.trim() === 'Browser')?.click(); 1")
                await asyncio.sleep(0.8)
                await s.valuta("aggiungiMessaggio('user', 'Fammi vedere dove clicco'); 1")
                await s.valuta(VIVA.replace("Apro verdoliniforniture.example…", "Apro Modelli Verdolini…").replace("Cerco le fatture…", "1 · Copia · Clicca «Create API Key»").replace("Serve il tuo accesso", "1 · Copia la chiave"))
                await s.valuta("document.getElementById('form-invio').classList.add('occupata'); 1")
                await s.valuta("(async () => { await W.apri('https://modelli.example/keys', 'API Keys | Modelli Verdolini'); return 1; })()")
                for fatti, quale in ((0, "80-3"), (1, "80-5"), (2, "80-6"), (3, "")):
                    for riga in {1: ("Copiata", "Apro Nuvola Verdolini…", "2 · Incolla qui"), 2: ("3 · Salva",)}.get(fatti, ()):
                        await s.valuta("aggiungiPassoPensiero(window.__viva, %s); Fondo.salta(); 1" % json.dumps(riga))
                    if fatti == 3:
                        await s.valuta("window.__viva.remove(); aggiungiMessaggio('assistant', %s, undefined, %s, undefined, undefined, undefined, undefined, { tempi: [1.2, 6, 3, 2, 8, 2], secondi: 22 }); Fondo.salta(); 1" % (json.dumps("Fatto: la chiave di **Modelli Verdolini** adesso è su **Nuvola Verdolini**. Lì si chiama «MODELLI_API_KEY»: è il nome che deve usare il tuo programma."), json.dumps(["Apro Modelli Verdolini…", "1 · Copia · Clicca «Create API Key»", "1 · Copia la chiave", "Apro Nuvola Verdolini…", "2 · Incolla qui", "3 · Salva"])))
                    if fatti == 1:
                        await s.valuta("(async () => { await W.apri('https://nuvola.example/web/1/env', 'Environment'); return 1; })()")
                    await s.valuta("dispatchEvent(new CustomEvent('jack-passi', { detail: JSON.stringify({ da: 'modelli.example', a: 'nuvola.example', fatti: %d }) })); 1" % fatti)
                    if vista := next(iter(sorted(FOTO.glob(f"pc-{quale}-*.jpg"))), None) if quale else None:
                        dati = "data:image/jpeg;base64," + base64.b64encode(vista.read_bytes()).decode()
                        await s.valuta("(() => { const a = document.querySelector('.pb-area'); a.querySelector('.sito-finto')?.remove(); const i = new Image(); i.className = 'sito-finto'; i.style.cssText = 'position:absolute;inset:0;width:100%%;background:#fff'; i.src = %s; a.append(i); return 1; })()" % json.dumps(dati))
                    await asyncio.sleep(0.8)
                    await foto(s, f"pc-{tema}-passi-{fatti}")
                await s.valuta("document.querySelector('.pp-chiudi').click(); 1")
                await asyncio.sleep(0.5)
            if serve("tenue"):
                s = await pagina(1440, 900, tema, dove=f"/chat?c={DUE}")
                await s.valuta("document.getElementById('btn-progetti').click(); 1")
                await asyncio.sleep(1)
                await foto(s, f"pc-{tema}-tenue-progetti")
                await s.valuta("apriImpostazioni('aspetto'); 1")
                await asyncio.sleep(1)
                await foto(s, f"pc-{tema}-tenue-aspetto")
            if serve("altre"):
                s = await pagina(1280, 640, tema)
                await foto(s, f"pc-{tema}-altre-casa-bassa")
                await s.manda("Emulation.setDeviceMetricsOverride", width=1000, height=720, deviceScaleFactor=1, mobile=False)
                await foto(s, f"pc-{tema}-altre-casa-stretta")
                await s.manda("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
                await s.valuta(PONTE)
                await s.valuta("document.getElementById('btn-pannello-pc').click(); 1")
                await asyncio.sleep(0.4)
                await s.valuta("[...document.querySelectorAll('#menu-contestuale .voce-menu')].find((x) => x.textContent.trim() === 'Browser')?.click(); 1")
                await asyncio.sleep(0.8)
                await foto(s, f"pc-{tema}-altre-browser-vuoto")
                s = await pagina(1440, 900, tema, dove=f"/chat?c={DUE}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 3", 8)
                await s.valuta("[...document.querySelectorAll('.voce-conversazione')].find((x) => /Lecce/.test(x.textContent))?.dispatchEvent(new MouseEvent('click', { bubbles: true, ctrlKey: true })); 1")
                await asyncio.sleep(3.5)
                await foto(s, f"pc-{tema}-altre-affiancate")
                s = await pagina(1440, 900, tema, dove=f"/chat?c={DUE}")
                await s.valuta("apriImpostazioni(); 1")
                await asyncio.sleep(1)
                await foto(s, f"pc-{tema}-altre-impostazioni")
                await s.valuta("localStorage.setItem('jack_aspetto_v2', JSON.stringify({ app: 'viola' })); 1")
                s = await pagina(1440, 900, tema, dove=f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await foto(s, f"pc-{tema}-altre-viola")
                await s.valuta("localStorage.setItem('jack_aspetto_v2', JSON.stringify({ app: 'arancione' })); 1")
                s = await pagina(1440, 900, tema)
                await foto(s, f"pc-{tema}-altre-arancione")
                await s.valuta("localStorage.removeItem('jack_aspetto_v2'); 1")
                s = await b.scheda()
                await s.manda("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
                await s.manda("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if tema == "scuro" else "light"}])
                await s.manda("Network.clearBrowserCookies")
                await s.manda("Page.navigate", url=B + "/login")
                await asyncio.sleep(2)
                await foto(s, f"pc-{tema}-altre-accesso")
            if serve("bordi"):
                s = await pagina(1440, 560, tema, dove=f"/chat?c={DUE}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 3", 8)
                await s.valuta("(() => { const m = document.querySelector('.area-principale > main'); m.scrollTop = Math.round(m.scrollHeight / 3); return m.scrollTop; })()")
                await foto(s, f"pc-{tema}-bordi-chat")
                await s.valuta("(() => { apriLavagna({ testo: '# Preventivo per il cantiere\\n\\nViti, tasselli e **vernici**: consegna domani mattina.\\n\\n- Viteria: 120 €\\n- Vernici: 85 €' }); return 1; })()")
                await asyncio.sleep(0.8)
                await foto(s, f"pc-{tema}-bordi-lavagna")
                await s.valuta("chiudiLavagna(); document.getElementById('btn-progetti').click(); 1")
                await asyncio.sleep(1)
                await foto(s, f"pc-{tema}-bordi-progetti")
                s = await pagina(1440, 560, tema, dove=f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await s.valuta("(() => { const m = document.querySelector('.area-principale > main'); m.scrollTop = 118; return m.scrollTop; })()")
                await foto(s, f"pc-{tema}-bordi-sessione")
                await s.manda("Page.navigate", url=B + "/condivisi/" + condivisioni.crea(U, DUE))
                await asyncio.sleep(1.5)
                await foto(s, f"pc-{tema}-bordi-condivisa")
            if serve("tocca"):
                s = await pagina(390, 844, tema, True, f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await s.valuta(VIVA)
                await s.valuta(tocca("a1", *ENTRA))
                await asyncio.sleep(1.2)
                await foto(s, f"tel-{tema}-tocca-accesso")
            if serve("menuaperti"):
                s = await pagina(1440, 900, tema, dove=f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                for nome, js in (("account", "document.getElementById('btn-utente').click()"), ("piu", "document.getElementById('btn-allega').click()"), ("titolo", "document.getElementById('titolo-chat').click()"),
                                 ("modo", "[...document.querySelectorAll('.barra-inferiore button')].find((x) => /modalit|permess|auto/i.test((x.title || '') + (x.getAttribute('aria-label') || '')))?.click()"),
                                 ("uso", "document.getElementById('btn-uso').click()"), ("sessione", "[...document.querySelectorAll('.voce-conversazione')][0]?.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, clientX: 150, clientY: 300 }))")):
                    await s.valuta(js + "; 1")
                    await asyncio.sleep(0.5)
                    await foto(s, f"pc-{tema}-menuaperti-{nome}")
                    await s.valuta("document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); document.body.click(); 1")
                    await asyncio.sleep(0.4)
            if serve("tablet"):
                for largo, alto, come in ((820, 1180, "dritto"), (1180, 820, "sdraiato")):
                    for nome, dove, quanti in (("casa", "/code", 0), ("sessione", f"/code?c={UNO}", 1), ("chat", f"/chat?c={DUE}", 3)):
                        s = await pagina(largo, alto, tema, True, dove)
                        if quanti:
                            await s.finche(f"document.querySelectorAll('#messaggi .riga').length > {quanti}", 8)
                        await foto(s, f"tablet-{tema}-{come}-{nome}")
                    await s.valuta("document.getElementById('btn-menu').click(); 1")
                    await foto(s, f"tablet-{tema}-{come}-menu")
            if serve("chiuso"):
                for largo, alto, telefono in ((1440, 900, False), (1180, 820, True)):
                    s = await pagina(largo, alto, tema, telefono, "/code")
                    await s.valuta("document.querySelector('#btn-fissa-sidebar').click(); 1")
                    await asyncio.sleep(0.6)
                    s = await pagina(largo, alto, tema, telefono, f"/code?c={UNO}")
                    await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                    for n in (1, 2):
                        await foto(s, f"pc-{tema}-chiuso-{largo}-{n}")
                        print("   pastiglia:", await s.valuta("JSON.stringify([document.querySelector('.code-pill')?.hidden, document.querySelector('.code-pill')?.textContent, getComputedStyle(document.querySelector('.code-pill')).display, document.querySelector('.sidebar').className])"), flush=True)
                        await asyncio.sleep(5)
                    await s.valuta("document.getElementById('btn-allega').click(); 1")
                    await foto(s, f"pc-{tema}-chiuso-{largo}-piu")
                    await s.valuta("document.getElementById('btn-menu').click(); 1")
                    await asyncio.sleep(0.6)
            if serve("movimento"):   # i passaggi al rallentatore: un quarto di secondo diventa due e mezzo
                s = await b.scheda()
                await s.manda("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
                await s.manda("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if tema == "scuro" else "light"}, {"name": "prefers-reduced-motion", "value": "no-preference"}])
                await s.apri(B + f"/chat?c={DUE}", {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.6, PRONTA)
                await s.valuta(SENZA_GIRO)
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 3", 8)
                await s.manda("Animation.enable")

                async def subito(nome):
                    (FOTO / f"{nome}.png").write_bytes(base64.b64decode((await s.manda("Page.captureScreenshot", format="png"))["data"]))
                    print("foto", nome, flush=True)
                for verso, js in (("chat", "[...document.querySelectorAll('.voce-conversazione:not(.attiva)')][0]?.click(); 1"), ("avanti", "document.querySelector('a[href=\"/code\"]').click(); 1"), ("indietro", "document.querySelector('a[href=\"/chat\"]').click(); 1")):
                    await s.manda("Animation.setPlaybackRate", playbackRate=0.08)
                    await s.valuta(js)
                    for n in range(1, 5):
                        await asyncio.sleep(0.45)
                        await subito(f"pc-{tema}-movimento-{verso}-{n}")
                    await s.manda("Animation.setPlaybackRate", playbackRate=1)
                    await asyncio.sleep(2)
            if serve("tel"):
                s = await pagina(390, 844, tema, True)
                await foto(s, f"tel-{tema}-casa")
                s = await pagina(390, 844, tema, True, f"/code?c={UNO}")
                await s.finche("document.querySelectorAll('#messaggi .riga').length > 1", 8)
                await foto(s, f"tel-{tema}-sessione")
                await s.valuta("document.getElementById('btn-menu').click(); 1")
                await foto(s, f"tel-{tema}-menu")
                await s.valuta("(document.getElementById('overlay-sidebar') || document.getElementById('btn-menu')).click(); 1")
                await s.valuta("""(() => { const r = window.__viva = creaPensiero(); messaggiEl.append(r); accendiAtomo(r.querySelector('.atomo'));
                    for (const t of ['Cerco sul web «Verdolini Forniture»…', 'Apro verdolini-forniture.example…', 'Leggo il catalogo…']) aggiungiPassoPensiero(r, t); Fondo.salta(); return 1; })()""")
                await asyncio.sleep(2.2)
                await foto(s, f"tel-{tema}-vivo")
    print("FATTE", len(list(FOTO.glob("*.png"))))

asyncio.run(main())
