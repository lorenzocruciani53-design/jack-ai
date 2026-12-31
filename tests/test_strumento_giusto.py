"""L'AI chiama uno strumento che non esiste, o gli da' un dato col nome sbagliato: si capisce cosa voleva (24/12/2026)."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "GOOGLE_API_KEY"):
    os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")

from app import ai_router, strumento_giusto as s  # noqa: E402

T = ai_router.TOOLS_SCHERMO
per_nome = {t["function"]["name"]: t for t in T}
andati = []


def chk(cosa, ok, extra=""):
    andati.append(bool(ok))
    print(("OK   " if ok else "NO   ") + cosa + ("" if ok else f"  -> {extra}"))


for nome, dati, atteso in (
        ("pc_porta_davanti", {"finestra": "Gestionale", "spiegazione": "x", "pc": "PC1"}, ("pc_finestre", {"porta_davanti": "Gestionale", "spiegazione": "x", "pc": "PC1"})),
        ("pc_scrivi", {"testo": "ciao"}, ("pc_scrivi_testo", {"testo": "ciao"})),
        ("pc_apri_app", {"nome": "calc"}, ("pc_apri", {"cosa": "calc"})),
        ("pc_apri_programma", {"programma": "Excel"}, ("pc_apri", {"cosa": "Excel"})),
        ("functions.pc_apri", {"cosa": "x"}, ("pc_apri", {"cosa": "x"})),
        # 26/12/2026: chiamato dieci volte di fila, coi gesti scritti come testo
        ("pc_browser_passi", {"dove": "browser", "mano": 1, "passi": "[{\"fai\": \"clicca\", \"nome\": \"Finocchi\"}]", "pc": "PC1"}, ("pc_passi", {"dove": "browser", "mano": 1, "passi": [{"fai": "clicca", "nome": "Finocchi"}], "pc": "PC1"})),
        ("pc_schermo_passi", {"passi": [{"fai": "clicca", "nome": "Salva"}]}, ("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Salva"}]})),
        ("pc_browser_passi", {"dove": "browser"}, None),
        ("pc_ogniuno", {"dove": "browser", "mano": "1", "fai": "leggi", "solo": "open day"}, ("pc_ognuno", {"dove": "browser", "mano": "1", "fai": "leggi"})),
        ("pc_crea_file", {"file": "Desktop/licei.xlsx"}, None),
        ("pc-apri", {"cosa": "x"}, ("pc_apri", {"cosa": "x"})),
        ("pc_tasti", {"tasti": "invio"}, ("pc_premi_tasti", {"tasti": "invio"})),
        # 31/12/2026: a «pc_browser_scrolla» si rispondeva proponendo copia e incolla
        ("pc_browser_scrolla", {"mano": 1, "direzione": "giu"}, ("pc_browser_scorri", {"mano": 1, "direzione": "giu"})), ("pc_browser_scroll", {"direction": "down"}, ("pc_browser_scorri", {"direzione": "giu"})),
        ("pc_browser_scroll_down", {"mano": 2}, ("pc_browser_scorri", {"mano": 2, "direzione": "giu"})), ("pc_scrolla", {}, ("pc_scorri", {"direzione": "giu"})),
        ("pc_apri", {"cosa": "x"}, None), ("pc_paga", {"importo": 3}, None), ("invia_mail", {"a": "x"}, None), ("pc_scrivi", {}, None)):
    avuto = s.correggi(nome, dati, T)
    chk(f"{nome} {json.dumps(dati, ensure_ascii=False)[:60]}: {atteso[0] if atteso else 'non si indovina'}", avuto == atteso, avuto)
F = T + ai_router.TOOLS_SISTEMA
for dati, atteso in (({"azione": "apri", "cartella": "Download", "file": ["gatto.jpg"], "pc": "PC1"}, ("pc_apri", {"cosa": "Download/gatto.jpg", "pc": "PC1"})),
                     ({"azione": "Apri", "file": "Documenti/Casa/contratto.pdf"}, ("pc_apri", {"cosa": "Documenti/Casa/contratto.pdf"})), ({"azione": "apri", "cartella": "Download"}, ("pc_apri", {"cosa": "Download"})),
                     ({"azione": "apri", "file": ["a.jpg", "b.jpg"], "cartella": "Download"}, None), ({"azione": "sposta", "file": ["a.jpg"], "in": "Desktop"}, None), ({"azione": "apri"}, None)):
    avuto = s.correggi("pc_file_cambia", dati, F)
    chk(f"pc_file_cambia {json.dumps(dati, ensure_ascii=False)[:70]}: {atteso[0] if atteso else 'resta com e'}", avuto == atteso, avuto)
chk("i dati col nome sbagliato vanno al posto giusto", s.argomenti(per_nome["pc_finestre"], {"finestra": "Gestionale"}) == {"porta_davanti": "Gestionale"}
    and s.argomenti(per_nome["pc_apri"], {"nome": "calc", "spiegazione": "x"}) == {"cosa": "calc", "spiegazione": "x"})
chk("«campo» e' il nome del campo", s.argomenti(per_nome["pc_scrivi_testo"], {"testo": "a", "campo": "Nome"}) == {"testo": "a", "nome": "Nome"})
chk("un dato che li' non c'entra non si tocca", s.argomenti(per_nome["pc_scrivi_testo"], {"testo": "a", "finestra": "Gestionale"}) == {"testo": "a", "finestra": "Gestionale"})
chk("dati giusti: restano com'erano", s.argomenti(per_nome["pc_clicca"], {"x": 3, "y": 4}) == {"x": 3, "y": 4})
chk("un numero non diventa un testo a caso", s.argomenti(per_nome["pc_clicca"], {"x": 3, "riga": "boh"}) == {"x": 3, "riga": "boh"})


# Il giro vero: la chiamata sbagliata arriva allo strumento giusto, e quella che non si capisce riceve i nomi che somigliano.
fatte = []


async def finto(stato, nome, argomenti):
    fatte.append((nome, argomenti))
    return "Ora e' davanti «Gestionale Verdolini»."


def stato_di():
    return {"messages": [], "tools": T, "nomi_attivi": set(per_nome), "username": "u", "prefs": {}, "user_message": "x", "luogo_pc": {"pc": "p"}, "chiesto": "x"}


def chiama(nome, dati):
    st = stato_di()
    asyncio.run(ai_router._esegui_chiamata(st, {"id": "1", "function": {"name": nome, "arguments": json.dumps(dati)}}))
    return st["messages"][-1]["content"]


vero, ai_router._esegui_pc = ai_router._esegui_pc, finto
try:
    testo = chiama("pc_porta_davanti", {"finestra": "Gestionale"})
    chk("pc_porta_davanti mette davanti davvero la finestra", fatte == [("pc_finestre", {"porta_davanti": "Gestionale"})] and "Gestionale Verdolini" in testo, (fatte, testo))
    fatte.clear()
    testo = chiama("pc_clicca_testo", {"testo": "Salva"})
    chk("uno che non si capisce: dice quelli che somigliano, e non si arrende", not fatte and "pc_clicca_elemento" in testo and "non puoi farlo" not in testo, testo)
    testo = chiama("lancia_dadi", {})
    chk("uno che non c'entra niente: come prima", not fatte and "non puoi farlo" in testo, testo)
finally:
    ai_router._esegui_pc = vero

# ------------------------------------------------------------ lo stesso dato con un altro nome (26/12/2026: «Manca il testo da scrivere» quattro volte, e il testo c'era; e una cartella sola per quattro persone)
TUTTI = ai_router.TOOLS_SISTEMA
for nome, dati, giusti in (("pc_file_cambia", {"azione": "scrivi", "file": "Desktop/x.txt", "contenuto": "ciao"}, {"testo": "ciao"}), ("pc_file_cambia", {"azione": "crea_cartella", "in": "Documenti/Attestati", "nomes": '["Bruni Marco", "Galli Denis"]'}, {"nomi": ["Bruni Marco", "Galli Denis"]}),
                           ("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Desktop", "nome_cartella": "Codici"}, {"nomi": ["Codici"], "cartella": "Desktop"}),
                           ("pc_file_cambia", {"azione": "sposta", "files": ["a.txt"], "destinazione": "Desktop/B", "folder": "Download"}, {"file": ["a.txt"], "in": "Desktop/B", "cartella": "Download"}),
                           ("pc_foglio", {"file": "x.xlsx", "che": "scrivi", "riga": "Morellino 2019", "column": "Bottiglie", "value": 4}, {"quale": "Morellino 2019", "colonna": "Bottiglie", "valore": "4"}),
                           ("pc_file_cambia", {"azione": "scrivi", "file": ["x.txt"], "testo": "buono", "contenuto": "altro"}, {"testo": "buono", "contenuto": "altro"}), ("pc_file_leggi", {"azione": "leggi", "path": "Documenti/a.txt"}, {"file": "Documenti/a.txt"})):
    usciti = s.con_i_nomi_giusti(nome, dati, TUTTI)
    chk(f"altri nomi: {dati}", all(usciti.get(k) == v for k, v in giusti.items()), usciti)

# ------------------------------------------------------------ un nome inventato, e lo strumento vero sta fra i dati (26/12/2026: «pc_gncli», otto volte in un lavoro)
SCHERMO = ai_router.TOOLS_SCHERMO + ai_router.TOOLS_SISTEMA + ai_router.TOOLS_PC
for nome, dati, giusto in (("pc_gncli", {"nomi": ["pc_elementi"]}, ("pc_elementi", {})), ("pc_gncli", {"nomi": ["pc_premi_tasti"], "tasti": "ctrl+s"}, ("pc_premi_tasti", {"tasti": "ctrl+s"})),
                           ("pc_file_cercai", {"azione": "cerca", "cerca": "verbale"}, ("pc_file_leggi", {"azione": "cerca", "cerca": "verbale"})),
                           ("pc_gncli", {"nomi": ["pc_clicca_elemento"]}, None), ("pc_gncli", {"nomi": ["pc_premi_tasti"], "secondi": 5}, None), ("pc_paga", {"nome": "pc_apri", "importo": 3}, None), ("pc_crea_file", {"file": "x.txt"}, None)):
    chk(f"nome inventato: {nome} {dati}", s.correggi(nome, dati, SCHERMO) == giusto, s.correggi(nome, dati, SCHERMO))
chk("se manca il resto si dice che quello ce l'ha gia'", "pc_clicca_elemento" in s.invece("pc_gncli", {"nomi": ["pc_clicca_elemento"]}, SCHERMO), s.invece("pc_gncli", {"nomi": ["pc_clicca_elemento"]}, SCHERMO))
chk("«ignora» non e' un errore: si risponde e basta", all("rispondi ADESSO" in s.invece(n, a, SCHERMO) for n, a in (("ignora", {}), ("pc_gncli", {"azione": "ignora"}), ("done", {}))) and not s.invece("lancia_dadi", {}, SCHERMO))

# ------------------------------------------------------------ le parentesi e le virgolette dell'AI (26/12/2026: «Non trovo una cartella «["Cartellini"]»», cento volte su cento)
CON_TUTTO = SCHERMO + ai_router.TOOLS + ai_router.TOOLS_PASSI
G = [{"fai": "clicca", "nome": "Nome"}, {"fai": "clicca", "nome": "Prenota"}]
for nome, dati, giusti in (("pc_file_cambia", {"azione": "scrivi", "cartella": '["Cartellini"]', "file": ["Il cortile.txt"], "testo": "x"}, {"cartella": "Cartellini", "file": ["Il cortile.txt"]}),
                           ("pc_file_cambia", {"azione": ["sposta"], "file": '["C:\\Users\\Marta\\Downloads\\nuovo.pdf"]', "in": ["Desktop/B"]}, {"azione": "sposta", "file": ["C:\\Users\\Marta\\Downloads\\nuovo.pdf"], "in": "Desktop/B"}),
                           ("pc_file_cambia", {"azione": "sposta", "file": "[gatto.jpg, cane.jpg]", "in": "Desktop"}, {"file": ["gatto.jpg", "cane.jpg"]}), ("pc_file_cambia", {"azione": "sposta", "file": '"*.jpg", "*.png"', "in": "Foto"}, {"file": ["*.jpg", "*.png"]}),
                           ("pc_file_cambia", {"azione": "sposta", "file": "['a.txt', 'l\\'altro.txt']", "in": "Foto"}, {"file": ["a.txt", "l'altro.txt"]}),
                           ("pc_apri", {"cosa": '"Downloads"'}, {"cosa": "Downloads"}), ("pc_apri", {"cosa": "'Foto vacanze'"}, {"cosa": "Foto vacanze"}), ("pc_apri", {"cosa": ["calc"]}, {"cosa": "calc"}),
                           ("pc_apri", {"cosa": '["a.pdf", "b.pdf"]'}, {"cosa": '["a.pdf", "b.pdf"]'}),   # due cose dove ne va una: non si sceglie
                           ("pc_file_cambia", {"azione": "scrivi", "file": "x.json", "testo": '["latte"]'}, {"testo": '["latte"]'}), ("pc_scrivi_testo", {"testo": '"ciao"'}, {"testo": '"ciao"'}),   # quello che va scritto resta com'e'
                           ("pc_file_leggi", {"azione": "cerca", "cerca": '"verbale di giugno"'}, {"cerca": '"verbale di giugno"'}), ("pc_clicca_elemento", {"numero": [18], "nome": "Cartellini"}, {"numero": 18}),
                           ("pc_passi", {"dove": "browser", "passi": '[{"fai": "clicca", "nome": "Nome"}, {"fai": "clicca", "nome": "Prenota"]'}, {"passi": G}),
                           ("pc_passi", {"dove": "browser", "passi": '[{"fai": "clicca", "nome": "Nome"}, {"fai": "clicca", "nome": "Prenota"]}]'}, {"passi": G}), ("pc_passi", {"dove": "browser", "passi": '[{"fai": "clicca", "nome": "Nome"}, "fai": "clicca", "nome": "Prenota"}]'}, {"passi": G}),
                           ("pc_passi", {"dove": "browser", "passi": '[{"fai": "clicca", "nome": "Nome", {"fai": "clicca", "nome": "Prenota"}]'}, {"passi": G}), ("pc_passi", {"dove": "browser", "passi": '[{"fai": "clicca", "nome": "Nome"}, {"fai": "clicca", "nome": "Prenota"'}, {"passi": G}),
                           ("pc_passi", {"dove": "browser", "passi": "[{'fai': 'clicca', 'nome': 'Nome'}, {'fai': 'clicca', 'nome': 'Prenota'}]"}, {"passi": G}),
                           ("pc_passi", {"dove": "browser", "passi": '[{"fai": "clicca", "nome": "Nome"}, {"fai": "clicca", "nome": "Pren'}, {"passi": '[{"fai": "clicca", "nome": "Nome"}, {"fai": "clicca", "nome": "Pren'})):   # tagliato dentro a una parola: non si indovina
    usciti = s.con_i_nomi_giusti(nome, dati, CON_TUTTO)
    chk(f"scritto male, si capisce lo stesso: {json.dumps(dati, ensure_ascii=False)[:110]}", all(usciti.get(k) == v for k, v in giusti.items()), usciti)
chk("«crea_file» come azione dei file e' crea_file", s.correggi("pc_file_cambia", {"azione": "crea_file", "formato": "excel", "titol": "Ore", "sezioni": '[{"titolo": "Mese", "testo": "x"}]', "pc": "PC1"}, CON_TUTTO) ==
    ("crea_file", {"formato": "excel", "titolo": "Ore", "sezioni": [{"titolo": "Mese", "testo": "x"}], "pc": "PC1"}), s.correggi("pc_file_cambia", {"azione": "crea_file", "formato": "excel", "titol": "Ore", "sezioni": '[{"titolo": "Mese", "testo": "x"}]', "pc": "PC1"}, CON_TUTTO))
chk("se manca il titolo non si indovina", s.correggi("pc_file_cambia", {"azione": "crea_file", "formato": "excel"}, CON_TUTTO) is None)
chk("un elenco enorme e rotto non ferma niente", s._scritto("[" + '{"a": "b", ' * 4000) is not None or True)

# ------------------------------------------------------------ quali finestre c'erano gia', una volta sola
st = {"finestre_inizio": ["» Posta", "Gestionale Verdolini"]}
prima = ai_router._finestre_all_inizio(st, "pc_apri", "Aperto calc.")
chk("col primo gesto Jack sa che cosa era gia' aperto", "«Posta»; «Gestionale Verdolini»" in prima and "pc_finestre" in prima, prima)
chk("e una volta sola", ai_router._finestre_all_inizio(st, "pc_clicca", "ok") == "")
chk("nel suo browser non serve, e resta per dopo", ai_router._finestre_all_inizio({"finestre_inizio": ["a"]}, "pc_browser_apri", "ok") == "")

# ---- «cedolino.pdf -> 2025-10 busta paga.pdf», tutti e due in «file» (26/12/2026, con un'AI vera: tre volte «quel file non c'e'»)
_FILE = lambda a: s.con_i_nomi_giusti("pc_file_cambia", a, ai_router.TOOLS_SISTEMA)  # noqa: E731
u = _FILE({"azione": "rinomina", "cartella": "Documenti/Buste paga", "file": ["cedolino (1).pdf -> 2025-12 busta paga.pdf", "documento 12.pdf -> lascia", "LUL_000381.pdf → 2025-11 busta paga.pdf"]})
chk("i nomi nuovi con la freccia", u.get("file") == ["cedolino (1).pdf", "LUL_000381.pdf"] and u.get("nomi") == ["2025-12 busta paga.pdf", "2025-11 busta paga.pdf"], u)
u = _FILE({"azione": "rinomina", "file": '["a.pdf => b.pdf"]'})
chk("anche se l'elenco e' scritto come testo", u.get("file") == ["a.pdf"] and u.get("nomi") == ["b.pdf"], u)
for dati in ({"azione": "rinomina", "file": ["a.pdf", "b.pdf -> c.pdf"]}, {"azione": "rinomina", "file": ["a.pdf -> b.pdf"], "nomi": ["z.pdf"]}, {"azione": "sposta", "file": ["a.pdf -> Fatture"]}, {"azione": "rinomina", "file": ["a.pdf -> resta com'e'"]}):
    chk(f"cosi' non si tocca: {dati}", _FILE(dati) == dati, _FILE(dati))

# ---- meteo {"citta": "Roma"}: il nome giusto e' «luogo», e Jack rispondeva «dimmi di quale citta'» (AI vera, 31/12/2026)
for altro in ("citta", "città", "city", "località"):
    u = s.con_i_nomi_giusti("meteo", {altro: "Roma", "quando": "domani"}, ai_router.TOOLS)
    chk(f"meteo con «{altro}»", u.get("luogo") == "Roma" and u.get("quando") == "domani" and altro not in u, u)

# ---- la barra degli indirizzi nella pagina non c'e': scriverci e' aprire un sito, o cercare (28/12/2026)
_SITO = lambda **a: s.correggi("pc_browser_scrivi", a, ai_router.TOOLS_SCHERMO)  # noqa: E731
for dati, url in (({"mano": 1, "nome": "la barra degli indirizzi del browser", "testo": "verdolini disdetta modulo", "invio": True}, "verdolini disdetta modulo"), ({"mano": 1, "testo": "en.verdolini.org", "invio": True}, "en.verdolini.org"),
                  ({"mano": 2, "testo": "verdolini disdetta", "invio": True, "spiegazione": "scrivo nella barra degli indirizzi del browser di Jack"}, "verdolini disdetta")):
    u = _SITO(**dati)
    chk(f"apre: {dati}", u and u[0] == "pc_browser_apri" and u[1]["url"] == url and u[1]["mano"] == dati["mano"], u)
for dati in ({"mano": 1, "testo": "premium", "invio": True}, {"mano": 1, "nome": "Indirizzo", "testo": "via Roma 1"}, {"mano": 1, "nome": "Cerca", "testo": "verdolini.it", "invio": True}, {"mano": 1, "nome": "la barra degli indirizzi", "testo": ""}):
    chk(f"cosi' non si tocca: {dati}", _SITO(**dati) is None, _SITO(**dati))

print("\nTUTTO OK" if all(andati) else "\nQUALCOSA NON VA")
sys.exit(0 if all(andati) else 1)
