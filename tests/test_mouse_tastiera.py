"""«Il doppio clic non mi riesce», «la freccia non la vedo», «sono mancino» (app/mouse_tastiera.py) e «Impostazioni mouse» che apre la pagina giusta (app/pagine_impostazioni.py), 25/12/2026.
Senza cambiare niente su questo computer: quello che scrive nel sistema e' finto, il resto e' la strada vera."""
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402

from app import ai_router as R, collegamento_pc, controllo_finale, impostazioni_pc, lavoro_pc, mouse_tastiera as M, non_chiesto, pagine_impostazioni as I, pc_strumenti, ragionamento, strumenti_ai  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


# ---------------------------------------------------------------- un computer finto
ORA = {"doppio": 500, "velocita": 50, "mancino": False, "freccia": 100, "estensioni_file": False, "file_nascosti": False}
BLOCCATO = set()


def scrivi(che):
    return lambda v: None if che in BLOCCATO else ORA.__setitem__(che, v)


M._doppio_adesso, M._metti_doppio = lambda: ORA["doppio"], scrivi("doppio")
M._velocita_adesso, M._metti_velocita = lambda: ORA["velocita"], scrivi("velocita")
M._mancino_adesso, M._metti_mancino = lambda: ORA["mancino"], scrivi("mancino")
M._freccia_adesso, M._metti_freccia = lambda: ORA["freccia"], scrivi("freccia")
M._si_vedono, M._mostra = lambda che: ORA[che], lambda che, si: None if che in BLOCCATO else ORA.__setitem__(che, si)
M.SU_MAC, M.WINDOWS = False, True


def sul_pc(cosa, valore=""):
    r = pc_strumenti.esegui("sistema", {"cosa": cosa, "valore": valore or None})
    return r.get("testo") or "ERRORE: " + str(r.get("errore"))


r = sul_pc("doppio_clic", "piu' lento")
ver(ORA["doppio"] == 800 and "800 millesimi" in r and "prima 500" in r and "piu' piano" in r, "«piu' lento»: il doppio clic aspetta di piu', e dice com'era prima", r)
r = sul_pc("doppio_clic", "ancora piu' lento")
ver(ORA["doppio"] == 900, "si ferma al piu' lento che si puo'", r)
r = sul_pc("doppio_clic", "più lento")
ver("era gia' cosi'" in r and "il piu' lento" in r, "quando e' gia' al massimo lo dice", r)
r = sul_pc("doppio_clic", "normale")
ver(ORA["doppio"] == 500 and "piu' in fretta" in r, "«normale» torna a 500", r)
r = sul_pc("doppio_clic", "0,7 secondi")
ver(ORA["doppio"] == 700, "«0,7 secondi» sono 700 millesimi", r)
r = sul_pc("doppio_clic")
ver("700 millesimi" in r and ORA["doppio"] == 700, "senza valore legge soltanto", r)
BLOCCATO.add("doppio")
r = sul_pc("doppio_clic", "piu' lento")
ver(r.startswith("ERRORE") and "rimasto a 700" in r and "Impostazioni mouse" in r, "se non cambia davvero lo dice, e dice quale pagina aprire", r)
BLOCCATO.clear()
r = sul_pc("doppio_clic", "boh")
ver(r.startswith("ERRORE") and "Che valore" in r and ORA["doppio"] == 700, "un valore che non si capisce non cambia niente", r)
r = sul_pc("velocita_mouse", "molto più lento")
ver(ORA["velocita"] == 18 and "piu' lenta" in r, "«molto piu' lento»: la freccia rallenta il doppio", r)
r = sul_pc("mouse", "più veloce")
ver(ORA["velocita"] == 34 and "piu' veloce" in r, "«mouse, piu' veloce» e' la velocita' della freccia", r)
r = sul_pc("mouse", "doppio clic più lento")
ver(ORA["doppio"] == 900, "«mouse, doppio clic piu' lento» e' il doppio clic", r)
r = sul_pc("mano_mouse", "mancino")
ver(ORA["mancino"] is True and "il destro" in r, "mancino: i pulsanti si scambiano", r)
r = sul_pc("mano_mouse", "destro")
ver(ORA["mancino"] is False and "il sinistro" in r, "e tornano come prima", r)
r = sul_pc("grandezza_freccia", "piu' grande")
ver(ORA["freccia"] == 175 and "175%" in r, "la freccia piu' grande", r)
r = sul_pc("grandezza_freccia", "molto più grande")
ver(ORA["freccia"] == 325, "e «molto piu' grande»", (r, ORA))
r = sul_pc("grandezza_freccia", "normale")
ver(ORA["freccia"] == 100 and "grandezza solita" in r, "e di nuovo la solita", r)
r = sul_pc("estensioni_file", "mostra")
ver(ORA["estensioni_file"] is True and "adesso si vedono" in r, "le estensioni dei file si vedono", r)
r = sul_pc("estensioni_file", "nascondi")
ver(ORA["estensioni_file"] is False and "non si vedono" in r, "e si nascondono", r)
r = sul_pc("file_nascosti", "sì")
ver(ORA["file_nascosti"] is True, "i file nascosti si mostrano", r)
r = sul_pc("pippo", "1")
ver(r.startswith("ERRORE") and "doppio_clic" in r, "un'impostazione che non esiste: dice quali ci sono", r)

# ---------------------------------------------------------------- la chiamata gia' scritta
FRASI = {
    "Con il mouse il doppio clic non mi riesce quasi mai, ho le mani lente e il computer capisce due clic separati. Non si può fare che mi aspetta un po' di più?": "doppio_clic",
    "The double click is too fast for me, my hands are slow": "doppio_clic", "Der Doppelklick ist zu schnell für mich": "doppio_clic", "el doble clic es demasiado rápido": "doppio_clic",
    "la freccia del mouse va troppo veloce": "velocita_mouse", "puoi rallentare il mouse?": "velocita_mouse", "il mouse è lentissimo, va troppo lento": "velocita_mouse",
    "non vedo la freccia del mouse, è troppo piccola": "grandezza_freccia", "My mouse pointer is too small": "grandezza_freccia", "ingrandisci il puntatore": "grandezza_freccia",
    "sono mancina, mi sistemi il mouse?": "mano_mouse", "fammi vedere le estensioni dei file": "estensioni_file", "mostrami i file nascosti": "file_nascosti", "show hidden files": "file_nascosti"}
for f, cosa in FRASI.items():
    ver(f'"cosa": "{cosa}"' in M.pronta(f), f"«{f[:60]}» → {cosa}", M.pronta(f))
for f in ("Il computer va troppo lento", "scrivi un gioco col mouse veloce", "fai doppio clic su contratto.pdf", "Compra un mouse per mancini", "Quanto costa un mouse?", "clicca sulla freccia in alto", "la freccia del gioco va troppo veloce", "manda un messaggio a Verdolini",
          "nel sito il mouse non funziona, è lento", "", None, 7):
    ver(M.pronta(f) == "", f"«{str(f)[:50]}»: non c'entra", M.pronta(f))
t = lavoro_pc._con_le_finestre([{"role": "user", "content": "la freccia del mouse va troppo veloce"}], ["Prima nota - Excel"])[0]["content"]
ver('"cosa": "velocita_mouse"' in t, "l'AI la legge insieme alla richiesta", t)
ver('"cosa": "doppio_clic"' in lavoro_pc.primo_passo("il doppio clic non mi riesce, ho le mani lente"), "ed e' anche il primo passo")

# ---------------------------------------------------------------- dal server al PC, coi permessi di sempre
MANDATI = []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    MANDATI.append((azione, dict(a or {})))
    if azione == "sistema":
        return pc_strumenti.esegui("sistema", a)
    return {"ok": True, "testo": "Aperto."}


async def si(*a, **k):
    return ""


async def niente(*a, **k):
    return None


collegamento_pc.chiedi, R._autorizza, R._conferma_messaggio, R._al_via, collegamento_pc.consenti = chiedi, si, si, niente, niente


def stato(chiesto, versione="21", sistema="Windows 11"):
    MANDATI.clear()
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True,
            "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione, "sistema": sistema}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"},
            "chieste": frozenset(), "chieste_pc": frozenset({"apri"}), "nomi_attivi": "pc_apri pc_impostazioni", "schermo_ok": {"pc1"}}


ORA.update(doppio=500, velocita=50)
s = stato("il doppio clic non mi riesce, ho le mani lente")
r = asyncio.run(R._esegui_sistema(s, "pc_impostazioni", {"cosa": "doppio_clic", "valore": "piu' lento"}))
ver(ORA["doppio"] == 800 and r.startswith("PC1: Fatto"), "dal server: il doppio clic cambia", r)
ver(controllo_finale._ha_cambiato("pc_impostazioni", "{}", r), "e conta come una cosa cambiata")
s = stato("mettimi in ordine il desktop")
r = asyncio.run(R._esegui_sistema(s, "pc_impostazioni", {"cosa": "velocita_mouse", "valore": "piu' lento"}))
ver(r.startswith("NON FATTO") and ORA["velocita"] == 50 and not MANDATI, "se l'utente non ne ha parlato non si tocca", r)
s = stato("la freccia del mouse va troppo veloce", versione="18")
r = asyncio.run(R._esegui_sistema(s, "pc_impostazioni", {"cosa": "velocita_mouse", "valore": "piu' lento"}))
ver(r.startswith("Errore") and "Impostazioni mouse" in r and not MANDATI, "un Jack di prima: si passa dalla pagina delle Impostazioni", r)
s = stato("apri le impostazioni del mouse")
asyncio.run(R._esegui_schermo(s, "pc_apri", {"cosa": "Impostazioni mouse"}))
ver(any(a.get("cosa") == "ms-settings:mousetouchpad" for _, a in MANDATI), "«Impostazioni mouse» su Windows: arriva l'indirizzo della pagina", MANDATI)
s = stato("apri le impostazioni del mouse", sistema="macOS 15")
asyncio.run(R._esegui_schermo(s, "pc_apri", {"cosa": "Impostazioni mouse"}))
ver(any(a.get("cosa") == "Impostazioni mouse" for _, a in MANDATI), "sul Mac ci pensa il programma di la'", MANDATI)
nomi = next(t for t in strumenti_ai.TOOLS_SISTEMA if t["function"]["name"] == "pc_impostazioni")["function"]["parameters"]["properties"]["cosa"]["enum"]
ver(set(M.COSE) <= set(nomi) and set(M.COSE) <= set(non_chiesto._DI_CHE) and set(M.COSE) <= set(non_chiesto._COME_SI_DICE) and set(M.COSE) <= set(strumenti_ai._COSE_SISTEMA), "ogni impostazione e' nello strumento, nei permessi e nelle scritte")
for cosa, detto in (("doppio_clic", "le mani mi tremano col mouse"), ("grandezza_freccia", "non vedo il puntatore"), ("estensioni_file", "non capisco che tipo di file è"), ("file_nascosti", "sono spariti dei file")):
    ver(non_chiesto.impostazione(cosa, detto) == "", f"«{detto}»: {cosa} si puo' cambiare", non_chiesto.impostazione(cosa, detto))

# ---------------------------------------------------------------- le pagine delle Impostazioni
for detta, pagina in {"Impostazioni mouse": "mousetouchpad", "impostazioni del bluetooth": "bluetooth", "Impostazioni > Bluetooth e dispositivi > Mouse": "mousetouchpad", "Mouse settings": "mousetouchpad", "Einstellungen Drucker": "printers",
                      "impostazioni della stampante": "printers", "Impostazioni schermo": "display", "Impostazioni di Windows Update": "windowsupdate", "le impostazioni dell'audio": "sound", "impostazioni app predefinite": "defaultapps",
                      "Paramètres Wi-Fi": "network-wifi", "Ajustes de pantalla": "display", "Impostazioni data e ora": "dateandtime", "impostazioni privacy microfono": "privacy-microphone",
                      "dimensione del puntatore del mouse impostazioni": "easeofaccess-mousepointer", "impostazioni touchpad": "devices-touchpad"}.items():
    ver(I.windows(detta) == f"ms-settings:{pagina}", f"«{detta}» → {pagina}", I.windows(detta))
for detta in ("Impostazioni", "mouse", "Impostazioni di Chrome", "impostazioni di WhatsApp", "Paint", "", None):
    ver(I.windows(detta) == "" and I.mac(detta) == "" and I.linux(detta) == [], f"«{detta}»: si apre come sempre", I.windows(detta))
ver(I.mac("Impostazioni stampante", 14).endswith("Print-Scan-Settings.extension") and I.mac("Impostazioni stampante", 12).endswith("preference.printfax"), "sul Mac l'indirizzo e' quello della sua versione")
ver(I.linux("Impostazioni audio", "gnome") == ["gnome-control-center", "sound"] and I.linux("Impostazioni audio", "kde") == ["systemsettings", "kcm_pulseaudio"] and I.linux("Impostazioni audio", "xfce") == [], "e su Linux il comando del suo ambiente")
ver(all(p[1] and p[2] and p[3] and p[4] and p[5] for p in I._PAGINE), "ogni pagina ha il suo indirizzo su ogni sistema")
ver(pc_strumenti.esegui("sistema", {"cosa": "tema"}).get("ok") in (True, False) and impostazioni_pc.nuova("volume") is None, "le altre impostazioni passano come prima")

inizio = time.time()
for x in ("doppio clic " * 9000, "mouse va " * 9000, "a" * 90000, "estensioni " * 9000, "impostazioni " + "a " * 40000, "impostazioni" * 9000, "dimensione " * 5000, "non " * 20000, "troppo " * 20000 + "mouse"):
    M.pronta(x), I.windows(x), M.quale(x, x)
ver(time.time() - inizio < 1.0, "testi enormi: in un attimo", round(time.time() - inizio, 2))

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
