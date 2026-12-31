"""«1 Copia → 2 Incolla → 3 Salva» (31/12/2026): una chiave da un sito a un altro.

Le frasi (guida_strade.da_e_a, guida.chiede), i passi nel pannello quando la porta Jack (passi_chiave.py), e la guida fra due siti quando i clic li vuole fare l'utente (guida_chiave.py). Siti, PC e AI finti:
niente browser, niente rete. Il disegno nella pagina lo prova test_guida_pc.py, la striscia nel pannello test_pannello_pagina.py.

    python tests/test_guida_chiave.py
"""
import chat_guida
from chat_guida import C, G, PC, Prova, R, esci, ver  # noqa: F401 - vuota le chiavi: va per primo

import json

from app import guida_chiave as K, guida_strade as T, passi_chiave as P
from sito_guida import campo, cosa, link, puls

OR, RE = "https://openrouter.ai/", "https://dashboard.render.com/"
CHIEDE = "fammi vedere dove clicco per mettere la chiave di OpenRouter su Render"

# ------------------------------------------------------------------ le frasi: da dove si prende, e dove va
for frase, da, a in (("metti la chiave di OpenRouter su Render", "OpenRouter", "Render"), ("metti su Render la chiave API di OpenRouter", "OpenRouter", "Render"), ("prendi il token da GitHub e mettilo su Netlify", "GitHub", "Netlify"),
                     ("copia la chiave da Groq e incollala su Vercel", "Groq", "Vercel"), ("put my OpenAI API key on Vercel", "OpenAI", "Vercel"), ("mi serve la chiave di openrouter dentro render, la metti?", "OpenRouter", "Render")):
    ver((due := T.da_e_a(frase)) and (due[0][0], due[1][0]) == (da, a), f"«{frase}»: da {da} a {a}", due)
# Da dove si prende e dove va lo dice il verbo piu' vicino al nome (31/12/2026: «crea una chiave su OpenRouter e mettila nelle variabili di Render» cominciava da Render).
for frase, da, a in (("crea una chiave su openrouter e mettila nelle variabili di render", "OpenRouter", "Render"), ("prendi una chiave API nuova su OpenRouter e mettila nelle variabili del mio server su Render", "OpenRouter", "Render"),
                     ("vai su openrouter, crea una chiave api e poi vai su render e mettila nelle variabili", "OpenRouter", "Render"), ("vai su render e metti la chiave che crei su openrouter", "OpenRouter", "Render"),
                     ("prendi una chiave API nuova su modelliverdolini.it e mettila nelle variabili del mio server su nuvolaverdolini.it, chiamala MODELLI_API_KEY", "modelliverdolini.it", "nuvolaverdolini.it"),
                     ("copia la chiave da openrouter.ai a render.com", "OpenRouter", "Render"), ("aggiungi a Render la chiave di OpenRouter", "OpenRouter", "Render"), ("get an API key from Groq and paste it into Vercel", "Groq", "Vercel"),
                     ("su render mi serve la chiave di openrouter, dove la metto?", "OpenRouter", "Render"), ("incolla su Vercel il token che trovi su GitHub", "GitHub", "Vercel"), ("la chiave di Groq va messa su Render", "Groq", "Render"),
                     ("voglio usare la chiave di OpenRouter su Render, dove la metto?", "OpenRouter", "Render"), ("https://openrouter.ai/settings/keys: prendi la chiave e mettila su https://dashboard.render.com/web/srv-1/env", "OpenRouter", "Render")):
    ver((due := T.da_e_a(frase)) and (due[0][0], due[1][0]) == (da, a), f"«{frase}»: da {da} a {a}", due)
for frase, url_da, url_a in (("prendi la chiave su https://openrouter.ai/settings/keys e mettila su https://dashboard.render.com/web/srv-1/env", "https://openrouter.ai/settings/keys", "https://dashboard.render.com/web/srv-1/env"),
                             ("copia la chiave da console.cloud.google.com e mettila su nuvolaverdolini.it", "https://console.cloud.google.com/", "https://nuvolaverdolini.it/"),
                             ("lancia deploy.sh e poi metti la chiave di OpenRouter su Render", "https://openrouter.ai/", "https://dashboard.render.com/")):
    ver((due := T.da_e_a(frase)) and (due[0][1], due[1][1]) == (url_da, url_a), f"gli indirizzi li ha detti lui: «{frase[:60]}»", due)
r = G.chiede("fammi vedere dove clicco per mettere la chiave API di modelliverdolini.it su nuvolaverdolini.it")
ver(r and not r.fa_jack and r.url == "https://modelliverdolini.it/" and r.porta_a == ("nuvolaverdolini.it", "https://nuvolaverdolini.it/"), "due siti che Jack non conosce, detti con l'indirizzo", r)
for frase, si in (("crea una chiave API su openrouter.ai", True), ("prendi il token da GitHub e mettilo su Netlify", True), ("metti la chiave nel progetto", False), ("nel progetto usa le API di Stripe per i pagamenti", False), ("correggi il login con Google nel mio sito", False)):
    ver(T.chiave_da_un_sito(frase) == si, f"«{frase}»: {'si fa nel sito' if si else 'è lavoro di codice'}")
for frase, si in (("aggiungi su render la variabile PORTA con valore 8080", True), ("vai su trello.com e crea una scheda", True), ("correggi il login con Google nel mio sito", False), ("scrivimi una poesia", False), ("scrivi a mario@verdolini.it che arrivo tardi", False)):
    ver(T.ci_manda(frase) == si, f"«{frase}»: {'dice in quale sito' if si else 'non è un sito dove andare'}")
for frase in ("metti la chiave API nel file config.py e salva su GitHub", "manda la chiave a mario@verdolini.it e mettila su Render", "crea una chiave API su OpenRouter", "metti la chiave nel progetto", "ho messo le chiavi di casa su un tavolo di Ikea", "cambia la password di Netflix", "metti su Render, Vercel e Netlify la chiave di OpenRouter", "quanto costa Render?", ""):
    ver(T.da_e_a(frase) is None, f"«{frase}»: non è una chiave da portare da un sito a un altro", T.da_e_a(frase))
r = G.chiede(CHIEDE)
ver(r.modo == "guida" and not r.fa_jack and (r.sito, r.url) == ("OpenRouter", OR) and r.porta_a == ("Render", RE) and not r.poi, "«dove clicco»: i clic li fa lui, e si comincia da dove sta la chiave", r)
r = G.chiede("guidami a mettere la chiave di OpenRouter su Render")
ver(r.fa_jack and r.url == OR and r.poi == "mettere la chiave su Render", "«guidami a…»: lo fa Jack, e si comincia sempre da OpenRouter (prima apriva Render, dove la chiave non c'è)", r)
r = G.chiede("come si fa a mettere la chiave di OpenRouter su Render?")
ver(r.modo == "offri" and r.url == OR, "«come si fa a…»: si risponde a parole, e si offre di farlo", r)
ver(G.chiede("metti la chiave di OpenRouter su Render") is None, "un ordine non è una guida: lo fa l'AI coi suoi strumenti")
ver((r := G.chiede("dove clicco per creare una chiave API su openrouter.ai?")) and not r.porta_a and r.obiettivo == "creare una chiave API", "un sito solo: la guida di sempre", r)

# ------------------------------------------------------------------ due siti finti
CHIAVI = [link("Docs"), link("Keys", "sei qui"), puls("Open user menu", icona=True)]
VECCHIE = [puls("Copy", icona=True, g="lavoro sk-or-v1-9a1...f3e"), puls("Copy", icona=True, g="prova sk-or-v1-77b...01c")]
RENDER = [link("Dashboard"), link("Env Groups"), puls("Open account menu", icona=True)]
SITI = {
    "or": {"titolo": "OpenRouter", "url": OR, "capo": "The Unified Interface For LLMs", "voci": [link("Docs"), puls("Sign in")], "va": {"Sign in": "or_accesso"}},
    "or_accesso": {"titolo": "Sign in", "url": OR + "sign-in", "capo": "Sign in to OpenRouter", "voci": [campo("Email address", a="email"), campo("Password", p=True, a="current-password"), puls("Continue")], "va": {"Continue": "or_dentro"}},
    "or_dentro": {"titolo": "OpenRouter", "url": OR + "?in", "voci": [link("Docs"), link("Keys"), puls("Open user menu", icona=True), link("Sign out")], "va": {"Keys": "or_chiavi"}},
    "or_chiavi": {"titolo": "API Keys | OpenRouter", "url": OR + "settings/keys", "capo": "API Keys", "voci": [*CHIAVI, puls("Create API Key"), *VECCHIE, link("Sign out")], "va": {"Create API Key": "or_nuova"}},
    "or_nuova": {"titolo": "API Keys | OpenRouter", "url": OR + "settings/keys", "stessa": True, "capo": "API Keys", "davanti": "Create a Key", "davanti_dice": "Name Credit limit (optional) Create",
                 "voci": [campo("Name", "obbligatorio", d=True), campo("Credit limit (optional)", d=True), puls("Create", d=True), puls("Close", d=True, icona=True)], "va": {"Create": "or_fatta"}},
    "or_fatta": {"titolo": "API Keys | OpenRouter", "url": OR + "settings/keys", "stessa": True, "capo": "API Keys", "davanti": "Your new key", "davanti_dice": "(un codice lungo) Please copy it now: you will not be able to see it again.",
                 "voci": [puls("Copy", d=True, icona=True), puls("Close", d=True, icona=True)]},
    "re": {"titolo": "Render Dashboard", "url": RE, "capo": "Sign in to Render", "voci": [campo("Email", a="email"), campo("Password", p=True, a="current-password"), puls("Sign in")], "va": {"Sign in": "re_dentro"}},
    "re_dentro": {"titolo": "verdolini-server", "url": RE + "web/1", "capo": "verdolini-server", "voci": [*RENDER, link("Logs"), link("Environment"), link("Settings"), link("Sign out")], "va": {"Environment": "re_env"}},
    "re_env": {"titolo": "Environment", "url": RE + "web/1/env", "capo": "Environment", "voci": [*RENDER, link("Environment", "sei qui"), puls("Add environment variable"), link("Sign out")], "va": {"Add environment variable": "re_campi"}},
    "re_campi": {"titolo": "Environment", "url": RE + "web/1/env", "stessa": True, "capo": "Environment", "va": {"Save, rebuild, and deploy": ("re_salvata", ["la pagina avvisa: «Environment updated»"])},
                 "voci": [*RENDER, link("Environment", "sei qui"), campo("NAME_OF_VARIABLE"), cosa("area di testo", "value"), puls("Add another"), puls("Save, rebuild, and deploy", "spento"), puls("Cancel"), link("Sign out")]},
    "re_salvata": {"titolo": "Environment", "url": RE + "web/1/env", "stessa": True, "capo": "Environment", "avvisi": ["Environment updated"], "voci": [*RENDER, link("Environment", "sei qui"), puls("Edit"), link("Sign out")]},
}


def passi(p):
    return [json.loads(d) if d else {} for t, d in p.eventi if t == "passi"]


# ------------------------------------------------------------------ i clic li fa lui: tutti e due i siti, dal primo clic alla fine
p = Prova(CHIEDE, chat="k1", pagine=SITI, apri="")
visti = [(a.get("passo"), a["testo"]) for a in p.sito.visti]
ver([x for x in visti if x[1] in ("Copia la chiave", "Incolla qui", "Salva")] == [("1 · Copia", "Copia la chiave"), ("2 · Incolla", "Incolla qui"), ("3 · Salva", "Salva")], "i tre gesti che contano, in ordine", visti)
ver(visti[0] == ("1 · Copia", "Clicca «Sign in»") and ("1 · Copia", "Clicca «Create API Key»") in visti and ("2 · Incolla", "Clicca «Environment»") in visti, "quelli in mezzo dicono di che passo fanno parte", visti)
grandi = {a["testo"]: a for a in p.sito.visti if a.get("grande")}
ver(set(grandi) == {"Copia la chiave", "Incolla qui", "Salva"} and [grandi[x]["tappa"] for x in ("Copia la chiave", "Incolla qui", "Salva")] == [1, 2, 3] and not any(a.get("tappa") for a in p.sito.visti if not a.get("grande")),
    "grandi solo quei tre, e il numero nel pianeta solo a loro", grandi)
ver(grandi["Copia la chiave"]["perche"] == "È questa icona" and grandi["Copia la chiave"].get("copia") and grandi["Incolla qui"]["perche"] == "Premi Ctrl + V" and grandi["Incolla qui"].get("incolla")
    and grandi["Salva"]["perche"] == "Clicca «Save, rebuild, and deploy»", "e sotto c'è che cosa fare con le mani", grandi)
ver(not any(a.get("fallo") for a in grandi.values()), "la chiave è sua: «Fallo tu» lì non c'è", grandi)
ver(all("copia" not in (a.get("parole") or {}) for a in p.sito.visti), "nella nuvoletta nessun tasto «Copia»: negli appunti deve restare la chiave", [a.get("parole") for a in p.sito.visti][:1])
ver(p.sito.scritti == {"Name": "Render", "NAME_OF_VARIABLE": "OPENROUTER_API_KEY"}, "i nomi, che non sono segreti, li scrive Jack: quello per ritrovarla e quello della variabile", p.sito.scritti)
ver("https://openrouter.ai/" in p.sito.aperti[0] and p.sito.aperti[1:] == [RE], "prima il sito della chiave, poi quello dove va", p.sito.aperti)
ver([(x["fatti"], x["da"], x["a"]) for x in passi(p)] == [(n, "openrouter.ai", "render.com") for n in (0, 1, 2, 3)], "e il pannello sa a che passo si è", passi(p))
ver(p.testo.startswith("Fatto: la chiave di OpenRouter adesso è su Render. Lì si chiama «OPENROUTER_API_KEY»") and "Copia la chiave da OpenRouter" in p.testo and "Incolla la chiave su Render" in p.testo and "Incolla qui" not in p.testo,
    "alla fine dice dov'è e come si chiama; in chat i passi dicono dove, non «qui»", p.testo)
ver(not p.volte and not p.sito.chieste, "e nessuna AI ci è servita", (len(p.volte), p.sito.chieste[:1]))
fine = [a for che, a in p.sito.usati if che == "fine"]
ver(any(a.get("testo") == "Copiata" for a in fine), "nella prima pagina, appena copiata, il segno verde", fine)
stati = [d for t, d in p.eventi if t == "stato"]
ver("1 · Copia la chiave" in stati and any(x.startswith("Apro Render") for x in stati) and "2 · Incolla qui" in stati and any(x.startswith("1 · Copia · Clicca «") for x in stati), "e in chat la riga segue", stati)
ver("(un codice lungo)" not in p.testo and not any("codice lungo" in json.dumps(a, ensure_ascii=False) for a in p.sito.visti), "della chiave non si ripete niente")

# ------------------------------------------------------------------ gli altri casi
p = Prova(CHIEDE, chat="k2", pagine=SITI, apri="", modo="manuale")
nome = next(a for a in p.sito.visti if a.get("nome") == "NAME_OF_VARIABLE")
ver(nome["valore"] == "OPENROUTER_API_KEY" and nome["passo"] == "2 · Incolla" and nome["perche"] == "Di solito si chiama così", "se Jack non può scrivere, il nome glielo dice e lo scrive lui", nome)
p = Prova("guidami a mettere la chiave di OpenRouter su Render", chat="k31", pagine=SITI, apri="", modo="manuale", permesso=False)
ver([a["testo"] for a in p.sito.visti if a.get("grande")] == ["Copia la chiave", "Incolla qui", "Salva"] and p.testo.startswith("Fatto: la chiave di OpenRouter adesso è su Render.") and not p.volte,
    "«guidami a…», ma alla scheda dice che Jack non deve toccare il PC: gli fa vedere lui dove cliccare, in tutti e due i siti", ([a["testo"] for a in p.sito.visti], p.testo[:200], p.chiesti))
p = Prova(CHIEDE + ", chiamala CHIAVE_DEL_BLOG", chat="k3", pagine=SITI, apri="")
ver(p.sito.scritti.get("NAME_OF_VARIABLE") == "CHIAVE_DEL_BLOG" and "«CHIAVE_DEL_BLOG»" in p.testo, "il nome l'ha detto lui: vale quello", p.sito.scritti)
SENZA = {**SITI, "or_fatta": {**SITI["or_fatta"], "voci": [puls("Close", d=True, icona=True)], "va": {"*": "or_fatta"}}}
p = Prova(CHIEDE, chat="k4", pagine=SENZA, apri="", detto=("",))
a_mano = [a for a in p.sito.visti if a["fai"] == "tu" and a["testo"] == "Copia la chiave"]
ver(a_mano and a_mano[0]["perche"] == "Selezionala, poi premi Ctrl + C" and a_mano[0].get("copia") and a_mano[0].get("avanti"), "un pulsante per copiarla non c'è: la seleziona lui", [(a["testo"], a.get("perche")) for a in p.sito.visti][-4:])

# Premuto «Save» il pulsante si spegne finché il sito non ha finito: «Fatto» detto lì era mezzo secondo troppo presto, e certe volte poi non salva (31/12/2026).
class Salva(chat_guida.Sito):
    """Il sito ci mette qualche occhiata a rispondere."""
    porta_a, occhiate = "re_salvata", 4

    async def usa(self, che, **a):
        if che == "vedi" and self.adesso == "re_salva" and self.lette.get("re_salva", 0) >= self.occhiate:
            self.adesso = self.porta_a
        return await super().usa(che, **a)


class NonSalva(Salva):
    porta_a = "re_no"


class Fermo(Salva):
    occhiate = 999


SPENTO = [{**v, "s": "spento"} if v["n"].startswith("Save") else v for v in SITI["re_campi"]["voci"]]
LENTI = {**SITI, "re_campi": {**SITI["re_campi"], "va": {"Save, rebuild, and deploy": "re_salva"}}, "re_salva": {**SITI["re_campi"], "voci": SPENTO, "va": {}},
         "re_no": {**SITI["re_campi"], "avvisi": ["Something went wrong: could not save"], "voci": [{**v, "s": ""} for v in SITI["re_campi"]["voci"]]}}
vero, detti = chat_guida.Sito, {}
for chi, sito in (("salva", Salva), ("non salva", NonSalva), ("resta lì", Fermo)):
    chat_guida.Sito = sito
    p = detti[chi] = Prova(CHIEDE, chat=f"k6{chi[:2]}", pagine=LENTI, apri="", detto=("",) * 3)
    ver(p.sito.lette.get("re_salva", 0) >= 4, f"il sito sta ancora salvando ({chi}): si aspetta che risponda", p.sito.lette)
chat_guida.Sito = vero
ver(detti["salva"].testo.startswith("Fatto: la chiave di OpenRouter adesso è su Render.") and detti["salva"].sito.adesso == "re_salvata", "e «Fatto» si dice quando il sito ha salvato davvero", (detti["salva"].testo[:200], detti["salva"].sito.adesso))
ver(not any(detti[x].testo.startswith("Fatto: la chiave di OpenRouter adesso è su Render") for x in ("non salva", "resta lì")), "se il sito dice di no, o non risponde, «Fatto» non si dice", [detti[x].testo[:200] for x in ("non salva", "resta lì")])
ver("could not save" in detti["non salva"].testo and passi(detti["non salva"])[-1]["fatti"] == 2 and passi(detti["salva"])[-1]["fatti"] == 3, "se ha detto di no, nel pannello «3 · Salva» non è verde", [passi(p)[-1] for p in detti.values()])

# ------------------------------------------------------------------ smette a metà, e riprende dal sito dov'era
G._SOSPESE.clear()
p = Prova(CHIEDE, chat="k5", pagine=SITI, apri="", utente={12: {"ok": True, "esito": "chiudi"}})
ver(passi(p)[-1].get("resta") is True and passi(p)[-1]["fatti"] == 1 and "Riprendi" in p.testo, "si ferma nel secondo sito: i passi restano da vedere", (passi(p)[-2:], p.testo[-200:]))
storia = [{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": p.testo}]
q = Prova("Riprendi la guida", chat="k5", pagine=SITI, inizio="re_dentro", apri="", prima=storia)
ver([a["testo"] for a in q.sito.visti if a.get("grande")] == ["Incolla qui", "Salva"] and OR not in q.sito.aperti and q.testo.startswith("Fatto: la chiave di OpenRouter adesso è su Render."), "e riprende da lì, senza ricopiare la chiave", ([a["testo"] for a in q.sito.visti], q.testo[:120]))

# ------------------------------------------------------------------ le pagine una per una
def guida(pagina, di_la=False, fatta=0, **altro):
    g = K.Chiave(G.Mani(None, None, None, None), G.replace(G.chiede(CHIEDE), **altro), segna=lambda n: None, scrive=True)
    if di_la:
        g._passa_di_la()
        g.di_la, g.fatta = True, max(fatta, 1)
    voci = {str(i): {"s": "", **v} for i, v in enumerate(pagina.pop("voci"), 1)}
    g.vista = G.Vista({"url": RE if di_la else OR, "titolo": "", **pagina, "voci": voci})
    return g, g.vista


def mette(*voci, **pagina):
    g, vista = guida({"voci": list(voci), "capo": "Settings", **pagina}, di_la=True)
    return [(p.cosa, p.nome) for p in g._da_mettere(vista)] if isinstance(g._da_mettere(vista), list) else g._da_mettere(vista)


for che, voci, vuole in (
        ("Vercel", [campo("Key"), cosa("area di testo", "Value"), puls("Add Another"), puls("Import .env"), puls("Save")], [("campo", "Key"), ("incolla", "Value"), ("salva", "Save")]),
        ("GitHub Actions", [link("Create pull request"), campo("Name *"), cosa("area di testo", "Secret *"), puls("Add secret")], [("campo", "Name *"), ("incolla", "Secret *"), ("salva", "Add secret")]),
        ("Heroku", [campo("KEY"), campo("VALUE"), puls("Add")], [("campo", "KEY"), ("incolla", "VALUE"), ("salva", "Add")]),
        ("Railway", [campo("VARIABLE_NAME"), campo("VALUE or ${{REF}}"), puls("Add")], [("campo", "VARIABLE_NAME"), ("incolla", "VALUE or ${{REF}}"), ("salva", "Add")]),
        ("Cloudflare", [campo("Variable name"), campo("Value", p=True), puls("Encrypt"), puls("Deploy")], [("campo", "Variable name"), ("incolla", "Value"), ("salva", "Deploy")]),
        ("un campo solo", [puls("New project"), campo("API Key", p=True), puls("Connect")], [("incolla", "API Key"), ("salva", "Connect")]),
        ("in alto «Salva»", [puls("Salva"), campo("Nome"), campo("Valore")], [("campo", "Nome"), ("incolla", "Valore"), ("salva", "Salva")]),
        ("una riga già piena e una vuota", [campo("Key", "gia' riempito"), campo("Value", "gia' riempito"), campo("Key"), campo("Value"), puls("Save changes")], [("campo", "Key"), ("incolla", "Value"), ("salva", "Save changes")]),
        ("solo la ricerca", [campo("Search variables", ty="search"), puls("Add variable")], []),
        ("la password dell'account", [campo("Password", p=True, a="current-password"), puls("Sign in")], [])):
    ver(mette(*voci) == vuole, f"dove si mette: {che}", mette(*voci))
ver(mette(cosa("area di testo", "value"), campo("NAME_OF_VARIABLE"), puls("Save")) == [("campo", "NAME_OF_VARIABLE"), ("incolla", "value"), ("salva", "Save")], "anche se il campo del nome viene dopo quello della chiave", mette(cosa("area di testo", "value"), campo("NAME_OF_VARIABLE"), puls("Save")))
g, vista = guida({"voci": [campo("Key"), campo("Value", "gia' riempito"), puls("Save", "spento")], "capo": "Settings"}, di_la=True, fatta=2)
g.fatti = [G.Passo(fai="scrivi", numero=2, nome="Value", cosa="incolla", url=vista.url)]
ver([(p.cosa, p.nome, p.valore) for p in g._da_mettere(vista)][:1] == [("campo", "Key", "OPENROUTER_API_KEY")], "incollata, e «Salva» è ancora spento: manca il nome, non «Clicca Salva»", [(p.cosa, p.nome) for p in g._da_mettere(vista)])
g, vista = guida({"voci": [campo("Key", "gia' riempito"), campo("Value", "gia' riempito"), campo("Key"), campo("Value"), puls("Save changes")]}, di_la=True)
ver([p.numero for p in g._da_mettere(vista)] == [3, 4, 5], "proprio la riga vuota", [p.numero for p in g._da_mettere(vista)])
ver(isinstance(f := mette(campo("Key"), campo("Value"), puls("Save"), url="http://www.verdolini.it/env"), G.Fine) and "non è protetto" in f.testo, "in una pagina http la chiave non si incolla", f)
g, vista = guida({"voci": [campo("API key", p=True, casa="chiavi-verdolini.xyz"), puls("Save")]}, di_la=True)
ver(isinstance(f := g._a_chi(g._da_mettere(vista), vista), G.Fine) and "chiavi-verdolini.xyz" in f.testo, "nel riquadro di un altro sito si chiede prima", f)
g, vista = guida({"voci": [campo("Key"), campo("Value"), puls("Save")], "url": "https://render-accesso.web.app/env", "titolo": "PayPal - Environment", "capo": "PayPal"}, di_la=True)
ver(isinstance(f := g._a_chi(g._da_mettere(vista), vista), G.Fine), "e in uno che si spaccia per un altro ci si ferma", f)


def copia(*voci, fatti=(), **pagina):
    g, vista = guida({"voci": list(voci), **pagina})
    g.fatti = [G.Passo(fai="clicca", nome=n) for n in fatti]
    return [(p.numero, p.numeri, p.perche) for p in g._da_copiare(vista)]


ver(copia(puls("Create API Key"), *VECCHIE, capo="API Keys") == [], "nell'elenco di quelle vecchie non si copia: prima se ne crea una", copia(puls("Create API Key"), *VECCHIE, capo="API Keys"))
ver(copia(puls("Create API Key"), *VECCHIE, puls("Copy", g="nuova (un codice lungo)"), capo="API Keys", fatti=["Create API Key"]) == [(4, (), "Clicca «Copy»")], "appena creata, quella che si vede intera", copia(puls("Create API Key"), *VECCHIE, puls("Copy", g="nuova (un codice lungo)"), capo="API Keys", fatti=["Create API Key"]))
ver(copia(puls("Copy", g="anon public (un codice lungo)"), puls("Copy", g="service_role secret (un codice lungo)"), capo="API Keys") == [(1, (1, 2), "Se ce n'è più d'una, scegli tu quale")] or
    copia(puls("Copy", g="anon public (un codice lungo)"), puls("Copy", g="service_role secret (un codice lungo)"), capo="API Keys")[0][0] == 2, "due chiavi: sceglie lui, o quella segreta", copia(puls("Copy", g="anon public (un codice lungo)"), puls("Copy", g="service_role secret (un codice lungo)"), capo="API Keys"))
for che, voci, pagina in (("la documentazione", [puls("Copy code"), puls("Copy")], {"capo": "Quickstart"}), ("l'indirizzo della pagina", [puls("Copy link"), puls("Copy ID")], {"capo": "API Keys"}),
                          ("un riquadro che parla d'altro", [puls("Copy", d=True)], {"capo": "API Keys", "davanti": "Invite a friend", "davanti_dice": "Send this link"} | {"capo": "Team"})):
    ver(copia(*voci, **pagina) == [], f"non è la chiave: {che}", copia(*voci, **pagina))
ver([K.Chiave(G.Mani(None, None, None, None), G.replace(G.chiede(CHIEDE), sito=s, sue=""), segna=lambda n: None).come_si_chiama for s in ("OpenRouter", "Google AI Studio", "openai.com", "Verdolini.it")] ==
    ["OPENROUTER_API_KEY", "GOOGLE_AI_STUDIO_API_KEY", "OPENAI_API_KEY", "VERDOLINI_API_KEY"], "come si chiama di solito")

# ------------------------------------------------------------------ un PC non ancora aggiornato manda la chiave scritta nella pagina: la toglie il server (31/12/2026)
SEGRETA = "vrd_" + "8fK2mQ9xT4b" * 3
VISTA = {"or_chiavi": {"titolo": "Chiavi API", "url": OR + "settings/keys", "testo": f"La tua nuova chiave API\n{SEGRETA}\nCopiala adesso: dopo non si vede piu'.", "voci": [puls("Copia"), campo("Chiave API"), link("Impostazioni")]}}
p = Prova("vai su openrouter.ai e dimmi quante chiavi API ho", detto=[("pc_browser_apri", {"url": "https://openrouter.ai/settings/keys"}), ("pc_browser_leggi", {"mano": 1}), "Ne hai una."], pagine={**SITI, **VISTA}, apri="or_chiavi", come_il_pc=True, chat="k7")
ver(any(a == "browser_leggi" for a, _x in p.al_pc) and "Copiala adesso" in p.all_ai() and SEGRETA not in json.dumps(p.volte, ensure_ascii=False) and "(una chiave: si copia con pc_browser_copia)" in p.all_ai(), "la pagina arriva all'AI, la chiave no", p.all_ai()[-400:])

# ------------------------------------------------------------------ l'AI la chiave non la vede: nel campo «value» prima non ha scritto niente, poi ne ha inventata una e l'ha salvata (31/12/2026)
PORTA = "prendi una chiave API nuova su openrouter.ai e mettila nelle variabili di render.com, chiamala MODELLI_API_KEY"
VA = [("pc_browser_apri", {"url": "https://openrouter.ai/settings/keys"}), ("pc_browser_clicca", {"nome": "Create API Key"}), ("pc_browser_scrivi", {"nome": "Name", "testo": "Render"}), ("pc_browser_clicca", {"nome": "Create"}),
      ("pc_browser_copia", {"nome": "Copy"}), ("pc_browser_apri", {"url": "https://dashboard.render.com/web/1/env"}), ("pc_browser_clicca", {"nome": "Add environment variable"}), ("pc_browser_scrivi", {"nome": "NAME_OF_VARIABLE", "testo": "MODELLI_API_KEY"})]
SALVA = ("pc_browser_clicca", {"nome": "Save, rebuild, and deploy"})
FATTA = "Fatto: ho creato la chiave e l'ho inserita su render.com come MODELLI_API_KEY."


class DueSiti(chat_guida.Sito):
    async def apri(self, dove):
        self.aperti.append(dove)
        self.adesso = "re_env" if "render" in dove else "or_chiavi"
        return ""


chat_guida.Sito, _uno = DueSiti, chat_guida.Sito
for n, (che, mosse) in enumerate((("con le sue parole", [("pc_browser_scrivi", {"nome": "value", "testo": "chiave-api-openrouter", "sostituisci": True, "invio": True, "spiegazione": "Incollo la chiave API copiata"})]),
                                  ("senza dire che cosa", [("pc_browser_scrivi", {"nome": "value", "invio": True, "spiegazione": "Incollo la chiave API copiata nel campo valore"})]), ("con lo strumento giusto", [("pc_browser_incolla", {"nome": "value"})]),
                                  ("col nome della variabile (con un'AI vera, 31/12/2026)", [("pc_browser_scrivi", {"nome": "value", "testo": "MODELLI_API_KEY", "in_fondo": "True", "spiegazione": "incolla il valore della chiave API copiata nel campo value della variabile"})]))):
    p = Prova(PORTA, detto=[*VA, *mosse, SALVA, FATTA], pagine=SITI, apri="or_chiavi", chat=f"k9{n}", come_il_pc=True)
    ver(p.sito.scritti == {"Name": "Render", "NAME_OF_VARIABLE": "MODELLI_API_KEY", "value": "(la chiave copiata)"}, f"{che}: nel campo finisce la chiave vera", p.sito.scritti)
    ver(passi(p) and passi(p)[-1].get("fatti") == 3 and p.testo.startswith("Fatto"), f"{che}: copiata, incollata, salvata", (passi(p), p.testo[:300]))
p = Prova(PORTA, detto=[*VA[:6], FATTA, *VA[6:], ("pc_browser_incolla", {"nome": "value"}), SALVA, FATTA], pagine=SITI, apri="or_chiavi", chat="k95", come_il_pc=True)
ver("su render.com non l'hai mai incollata" in json.dumps(p.volte[-1], ensure_ascii=False) and p.sito.scritti.get("value") == "(la chiave copiata)" and p.testo.startswith("Fatto"), "dice «inserita» e l'ha soltanto copiata: torna indietro e la mette davvero", (p.sito.scritti, p.testo[:300]))
chat_guida.Sito = _uno

# ------------------------------------------------------------------ quando la porta Jack: i passi del pannello seguono i suoi gesti
detti = []
vero, R._evento = R._evento, lambda tipo, dato="": detti.append((tipo, json.loads(dato) if dato else {}))
try:
    s = {"user_message": "prendi la chiave da OpenRouter e mettila su Render", "chiesto": "prendi la chiave da OpenRouter e mettila su Render", "messages": []}
    P.comincia(s)
    P.comincia(s)
    ver(detti == [("passi", {"da": "openrouter.ai", "a": "render.com", "fatti": 0})], "la frase basta: prima ancora di aprire il primo sito si vede «1 Copia»", detti)
    P.al_gesto(s, "pc_browser_clicca", OR, "Create API Key")
    s["chiave_copiata"] = {"da": "openrouter.ai", "lungo": 73}
    P.al_gesto(s, "pc_browser_copia", OR, "Copy")
    P.si_incolla(s, RE)
    P.al_gesto(s, "pc_browser_incolla", RE, "value")
    P.al_gesto(s, "pc_browser_clicca", RE, "Environment")
    ver([d["fatti"] for _t, d in detti] == [0, 1, 2], "copiata, incollata; un clic qualunque non è «Salva»", detti)
    P.al_gesto(s, "pc_browser_clicca", RE, "Save, rebuild, and deploy")
    ver(detti[-1][1]["fatti"] == 3, "«Save, rebuild, and deploy» sì", detti[-1])
    detti.clear()
    s = {"user_message": "metti la chiave di Verdolini nel progetto", "messages": []}
    P.comincia(s)
    ver(not detti, "un sito solo: nel pannello non cambia niente", detti)
    s["chiave_copiata"] = {"da": "openrouter.ai", "lungo": 73}
    P.al_gesto(s, "pc_browser_copia", OR, "Copy")
    P.si_incolla(s, "https://openrouter.ai/altro")
    ver(detti[-1][1] == {}, "dallo stesso sito allo stesso sito: niente passi", detti)
    salvati = P.da_salvare({"chiave_copiata": {"da": "openrouter.ai", "lungo": 73}, "passi_chiave": {"da": "openrouter.ai", "a": "render.com", "fatti": 1}, "altro": 1})
    nuovo = {}
    P.riprendi(nuovo, json.loads(json.dumps(salvati)))
    ver(nuovo["chiave_copiata"]["lungo"] == 73 and nuovo["passi_chiave"]["fatti"] == 1 and set(salvati) == {"chiave_copiata", "passi_chiave"}, "con «fatto» si riparte sapendo che la chiave c'è già", nuovo)
    # la chiave non l'ha mai vista: se la «scrive» la inventa, e si incolla quella vera (31/12/2026)
    chiesto = "prendi una chiave API nuova su openrouter.ai e mettila su render.com, chiamala MODELLI_API_KEY"
    ha = lambda **k: {"user_message": chiesto, "chiesto": chiesto, "messages": [], "chiave_copiata": {"da": "openrouter.ai", "lungo": 73}, "passi_chiave": {"da": "openrouter.ai", "a": "render.com", "fatti": 1}, **k}  # noqa: E731
    dove = "dashboard.render.com"
    for che, a in (("vuoto", {"nome": "value", "invio": True, "spiegazione": "Incollo la chiave API copiata nel campo valore"}), ("inventata", {"nome": "area di testo: value", "testo": "chiave-api-modelliverdolini", "invio": True}),
                   ("i puntini", {"nome": "Value", "testo": "••••••••••"}), ("un segnaposto", {"nome": "API key", "testo": "<la chiave copiata>"}), ("un campo senza nome giusto, ma lo dice lui", {"nome": "Inserisci qui", "testo": "", "spiegazione": "Incollo la chiave"})):
        b = P.da_incollare(ha(), {"mano": 1, **a}, dove)
        ver(b and b["nome"] == a["nome"] and b["mano"] == 1 and "testo" not in b and "invio" not in b, f"{che}: si incolla quella vera", b)
    for che, a, s in (("il nome della variabile nel campo del valore, detto «incolla»", {"nome": "value", "testo": "MODELLI_API_KEY", "spiegazione": "incolla il valore della chiave API copiata nel campo value"}, ha()),
                      ("lo stesso testo appena scritto nel campo accanto", {"nome": "value", "testo": "MODELLI_API_KEY"}, ha(browser_scritto={"1": "MODELLI_API_KEY"}))):
        ver(P.da_incollare(s, {"mano": 1, **a}, dove), f"{che}: si incolla quella vera", P.da_incollare(s, {"mano": 1, **a}, dove))
    for che, a, s in (("il nome della variabile", {"nome": "NAME_OF_VARIABLE", "testo": "MODELLI_API_KEY", "spiegazione": "Inserisco il nome della chiave"}, ha()), ("il nome, in un campo «Key»", {"nome": "Key", "testo": "MODELLI_API_KEY"}, ha()),
                      ("un valore che ha detto lui", {"nome": "value", "testo": "MODELLI_API_KEY"}, ha()), ("un numero qualunque", {"nome": "value", "testo": "3000"}, ha()), ("la descrizione", {"nome": "Description", "testo": "chiave di prova"}, ha()),
                      ("la ricerca", {"nome": "Cerca", "testo": "chiave api"}, ha()), ("niente di copiato", {"nome": "value", "testo": "chiave"}, ha(chiave_copiata=None)),
                      ("gia' incollata", {"nome": "value", "testo": "chiave"}, ha(passi_chiave={"da": "openrouter.ai", "a": "render.com", "fatti": 2})), ("un file", {"nome": "value", "file": "C:/chiave.txt"}, ha())):
        ver(P.da_incollare(s, {"mano": 1, **a}, dove) is None, f"{che}: si scrive come sempre", P.da_incollare(s, {"mano": 1, **a}, dove))
    ver(P.da_incollare(ha(), {"mano": 1, "nome": "Key", "testo": "chiave"}, OR) is None, "sul sito da dove viene non si incolla")
    ver("pc_browser_incolla" in P.manca(ha(), "Fatto. Ho creato la chiave e l'ho inserita nelle variabili del server.") and "render.com" in P.manca(ha(), "Fatto."), "dice «inserita» e l'ha solo copiata: torna indietro")
    for s, detto in ((ha(), "La chiave è copiata, ma manca ancora da incollare."), (ha(passi_chiave={"da": "openrouter.ai", "a": "render.com", "fatti": 3}), "Fatto."), (ha(), "Quale server uso?"), ({}, "Fatto.")):
        ver(P.manca(s, detto) == "", f"«{detto[:40]}»: va bene", P.manca(s, detto))
    for storto in (None, "x", {"chiave_copiata": 3}, {"passi_chiave": {"da": 1}}, {"passi_chiave": {"da": "a", "a": "b", "fatti": 9}}):
        n = {}
        P.riprendi(n, storto)
        ver(n == {}, f"salvataggio storto: {storto}", n)
finally:
    R._evento = vero
esci()
