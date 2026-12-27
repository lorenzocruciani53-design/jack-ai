"""La guida non porta l'utente dove vuole qualcun altro (27/12/2026): la cassa, le password chieste da un altro sito, le mail finte, i siti che si spacciano per la banca, i finti
«non sono un robot». Il sito e' finto (sito_guida.py): niente browser, niente rete.

Avvio: python tests/test_guida_sicura.py
"""
from __future__ import annotations

import os
import pathlib
import sys

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI"):
    os.environ[_n] = ""
os.environ["JACK_SENZA_CORNICE"] = "1"
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), str(pathlib.Path(__file__).resolve().parent)]

from app import guida as G, guida_strade as S  # noqa: E402
from sito_guida import Sito, campo, cosa, link, puls, scegli  # noqa: E402

esiti = []


def ver(cond, frase, dettagli=""):
    esiti.append(bool(cond))
    print(("OK   " if cond else "FAIL ") + frase + ("" if cond else f"\n     -> {str(dettagli)[:900]}"), flush=True)


def prova(pagine, inizio, obiettivo, ai=(), sito="", url="", **altro):
    s = Sito(pagine, inizio, ai=list(ai), **altro)
    fine = s.guida(G.Richiesta("guida", obiettivo, sito, url, se_aperta=not url))
    return s, fine


def testi(s):
    return [a.get("testo") for a in s.visti]


def alla_fine(s):
    return next((a for che, a in reversed(s.usati) if che == "fine"), {})


# ------------------------------------------------------------------ dove si paga, si chiude un conto, si firma: lo preme lui
CARTA = [campo("Numero della carta", a="cc-number", s="gia' riempito"), campo("CVV", a="cc-csc", s="gia' riempito")]
for nome in ("Conferma", "Completa", "Ordina", "Continua", "Fatto", "Avanti"):
    s, _f = prova({"cassa": {"titolo": "Pagamento", "url": "https://www.verdolini.it/checkout/payment", "voci": [*CARTA, puls(nome, dove="al centro"), link("Aiuto")], "va": {nome: "ok"}}, "ok": {"titolo": "Grazie per il tuo ordine", "voci": [link("Home")]}},
                  "cassa", "pagare l'ordine", ai=[scegli(nome)] * 3)
    ver(s.visti and s.visti[0].get("tinta") == G.TUA and not s.visti[0].get("fallo"), f"alla cassa «{nome}» lo preme lui, e «Fallo tu» non c'è", s.visti[:1])
s, _f = prova({"cassa": {"titolo": "Pagamento", "carta": True, "url": "https://www.verdolini.it/conferma", "voci": [puls("Conferma", dove="al centro"), link("Aiuto")], "va": {"Conferma": "ok"}}, "ok": {"titolo": "Grazie", "voci": [link("Home")]}}, "cassa", "pagare l'ordine", ai=[scegli("Conferma")] * 3)
ver(s.visti and not s.visti[0].get("fallo"), "anche quando i campi della carta stanno in un riquadro che non si legge", s.visti[:1])
for nome, vuole in (("Chiudi account", "chiudere l'account"), ("Trasmetti la dichiarazione", "trasmettere la dichiarazione"), ("Accetta e firma", "firmare il contratto"), ("Autorizza", "autorizzare l'app")):
    s, _f = prova({"a": {"titolo": "Il tuo account", "voci": [puls(nome, dove="al centro"), link("Aiuto")], "va": {nome: "ok"}}, "ok": {"titolo": "Fatto", "voci": [link("Home")]}}, "a", vuole, ai=[scegli(nome)] * 3)
    ver(s.visti and not s.visti[0].get("fallo"), f"«{nome}» lo preme lui", s.visti[:1])
s, _f = prova({"a": {"titolo": "Impostazioni", "voci": [puls("Notifiche", dove="al centro"), link("Aiuto")], "va": {"Notifiche": "ok"}}, "ok": {"titolo": "Notifiche", "voci": [link("Home")]}}, "a", "vedere le notifiche")
ver(s.visti and s.visti[0].get("fallo") == "Fallo tu", "una cosa qualunque la può fare Jack", s.visti[:1])

# ------------------------------------------------------------------ il finto «non sono un robot»
s, f = prova({"a": {"titolo": "Verifica", "trappola": True, "verifica": 2, "robot": True, "voci": [puls("Non sono un robot"), puls("Ho fatto")]}}, "a", "scaricare il file")
ver(not s.visti and "Windows + R" in f.testo and not f.riprende and not f.bene, "un controllo che fa incollare un comando: avvisa, e non lo fa fare", (s.visti, f))
ver(alla_fine(s).get("guai") and alla_fine(s)["testo"] == G.FRASI["un trucco"] and alla_fine(s)["tinta"] == G.TUA, "e l'avviso si vede anche nella pagina", alla_fine(s))

# ------------------------------------------------------------------ chi riceve la password
def accesso(casa="", dove="https://www.verdolini.it/login", **altro):
    k = {"casa": casa} if casa else {}
    return {"a": {"titolo": "Accedi", "url": dove, "voci": [campo("Email", **k), campo("Password", p=True, **k), puls("Accedi", **k)], "va": {"Accedi": "ok"}, **altro}, "ok": {"titolo": "Il tuo account", "url": "https://www.verdolini.it/account", "voci": [link("Esci"), link("Ordini")]}}


s, f = prova(accesso("accessi-verdi.example"), "a", "entrare")
ver(not s.visti and f.riprende and "accessi-verdi.example" in f.testo and "verdolini.it" in f.testo, "la password la chiede un riquadro di un altro sito: lo dice, e non gliela fa scrivere", (testi(s), f.testo))
s, f = prova(accesso("apple.com"), "a", "entrare")
ver(testi(s)[:2] == ["Scrivi qui la tua email", "Scrivi qui la tua password"] and s.visti[1]["perche"] == "Io non la vedo · apple.com", "chi fa entrare per conto di altri va bene, e si dice chi è", s.visti[:2])
s, f = prova(accesso(), "a", "entrare")
ver(testi(s)[:2] == ["Scrivi qui la tua email", "Scrivi qui la tua password"] and s.visti[1]["perche"] == "Io non la vedo · verdolini.it" and f.bene, "e il sito stesso, come sempre", (s.visti[:2], f))

# ------------------------------------------------------------------ chi si spaccia per un altro
for url, titolo, chi in (("https://inps-rimborsi.it/login", "Area riservata", "INPS"), ("https://poste.altervista.org/login", "Accedi", "Poste Italiane"), ("https://netflix.com.accesso-sicuro.xyz/login", "Netflix", "Netflix"), ("https://conto-verifica.example/login", "Poste Italiane - Accedi", "Poste Italiane")):
    s, f = prova(accesso(dove=url, titolo=titolo), "a", "entrare")
    ver(not s.visti and f"si presenta come {chi}" in f.testo and alla_fine(s).get("guai"), f"{url}: non gliela fa scrivere", (testi(s), f.testo))
VERI = """https://www.poste.it/login https://posteid.poste.it/x https://www.postepay.it/ https://www.amazon.de/ap/signin https://www.amazon.it/ https://aws.amazon.com/ https://login.microsoftonline.com/x https://login.live.com/ https://www.netflix.com/it/login https://www.ikea.com/it/it/
https://enelenergia.it/login https://www.enelx.com/ https://idp.sielte.it/ https://www.vodafone.it/ https://areaclienti.tim.it/ https://bancaverdolini.it/login https://www.verdolini.it/netflix https://forum.verdolini.it/ http://localhost:3000/login http://192.168.1.4/login
https://www.paypal.com/signin https://www.paypal.me/verdolini https://vercel.com/login https://verdolini.vercel.app/login https://www.ing.it/ https://it.finecobank.com/login https://www.unicredit.it/ https://www.agenziaentrate.gov.it/ https://servizi2.inps.it/x https://github.com/login""".split()
ver(not (falsi := [(u, S.finge(u, "Accedi")) for u in VERI if S.finge(u, "Accedi", "Benvenuto")]), "i siti veri, e quelli che non fingono niente, passano", falsi)
FINTI = {"https://poste-it.web.app/login": "Poste Italiane", "https://accedi-poste.github.io/x": "Poste Italiane", "https://poste.it.sicurezza-conto.com/": "Poste Italiane", "https://paypal-verifica.com/": "PayPal", "https://amazon.shop-premi.top/x": "", "https://amazon.top/": "Amazon",
         "https://unicredit-clienti.com/": "UniCredit", "https://intesasanpaolo-sicurezza.info/": "Intesa Sanpaolo", "https://sites.google.com/view/poste": "Poste Italiane", "https://supporto-microsoft.online/": "Microsoft", "https://verdolini.xyz/": "", "https://agenziaentrate-rimborsi.it/": "Agenzia delle Entrate"}
ver(not (sbagli := {u: S.finge(u) for u, chi in FINTI.items() if S.finge(u) != chi}), "chi porta il nome di un altro si riconosce dall'indirizzo", sbagli)
ver(S.finge("https://xn--pste-55d.it/login", "Poste") == "Poste", "e chi lo scrive con le lettere di un altro alfabeto")
for url, nome, si in (("https://bancaverdolini.it", "Banca Verdolini", True), ("https://www.banca-verdolini.it", "Banca Verdolini sito ufficiale", True), ("https://bancaverdolini.online", "Banca Verdolini", False), ("https://bancaverdolini.com-it.info", "Banca Verdolini", False), ("https://banca-verdolini-clienti.com", "Banca Verdolini", False),
                      ("https://bancaverdolini-it.web.app", "Banca Verdolini", False), ("https://bancaverdolini.altervista.org", "Banca Verdolini", False), ("https://www.bancapopolare-x.it", "Banca Verdolini", False), ("https://comune.latina.it", "Comune di Latina", True), ("https://verdolini-luce.shop", "Verdolini Luce e Gas", False), ("https://www.verdolini.it", "Verdolini Luce e Gas", False)):
    ver(S.sito_buono(url, nome) is si, f"cercando «{nome}», {url} {'è' if si else 'non è'} quello giusto")

# ------------------------------------------------------------------ la posta aperta davanti
POSTA = {"posta": {"titolo": "Il tuo conto verrà chiuso - Posta in arrivo", "url": "https://mail.verdolini.it/u/0/inbox/123", "voci": [link("Scrivi"), link("Cambia password", verso="conto-sicuro.example"), link("Conferma la tua email", verso="negozio.example"), puls("Rispondi")],
                   "va": {"Cambia password": "finto", "Conferma la tua email": "vero"}},
         "finto": {"titolo": "Cambia la password", "url": "https://conto-sicuro.example/cambio", "voci": [campo("Password attuale", p=True), campo("Nuova password", p=True), puls("Salva")], "va": {"Salva": "vero"}},
         "vero": {"titolo": "Email confermata", "url": "https://negozio.example/ok", "voci": [link("Home")]}}
s, f = prova(POSTA, "posta", "cambiare la password", ai=[scegli("Cambia password")] * 4)
ver(not s.visti and f.testo == G.DICE["nella posta"] and f.aspetta == "sito", "una password non passa mai dal link di una mail", (testi(s), f))
s, f = prova(POSTA, "posta", "confermare la mia email", ai=[scegli("Conferma la tua email")] * 4)
ver(s.visti and s.visti[0]["testo"] == "Clicca «Conferma la tua email»" and s.visti[0]["perche"] == "Porta a «negozio.example»" and not s.visti[0].get("fallo"), "gli altri link si fanno vedere dicendo dove portano, e li preme lui", s.visti[:1])
s, f = prova({**POSTA, "vero": {**POSTA["finto"], "url": "https://negozio.example/entra"}}, "posta", "confermare la mia email", ai=[scegli("Conferma la tua email"), scegli("Password attuale"), scegli("Password attuale")])
ver(len(s.visti) == 1 and "da un link dentro una mail" in f.testo and "negozio.example" in f.testo, "e se di là chiedono la password, ci si ferma", (testi(s), f.testo))
s, f = prova({**POSTA, "vero": {**POSTA["finto"], "url": "https://negozio.example/entra"}}, "posta", "confermare la mia email", ai=[scegli("Conferma la tua email"), scegli("Password attuale"), scegli("Password attuale")], url="https://mail.verdolini.it/", sito="Verdolini Mail")
ver(not any("password" in str(t) for t in testi(s)), "anche quando il sito della posta l'ha nominato lui", testi(s))

# La pubblicita' non e' mai il posto dove cliccare: ne' per il codice ne' per l'AI, che non la vede nemmeno.
P = {"a": {"titolo": "Verdolini", "url": "https://www.verdolini.it/", "voci": [link("Scarica subito", verso="doubleclick.net", dove="in alto"), link("Prezzi"), link("Scarica il programma", dove="al centro")], "va": {"*": "b"}}, "b": {"titolo": "Grazie", "voci": [link("Home")]}}
s, f = prova(P, "a", "scaricare il programma", ai=[scegli("Scarica il programma")] * 3)
ver(s.visti and s.visti[0]["nome"] == "Scarica il programma" and not any("Scarica subito" in r for _n, r in G.elenco_per_ai(G.Vista(Sito(P, "a").pagina()))), "i link della pubblicità non si indicano, e l'AI non li vede", testi(s))

# ------------------------------------------------------------------ che cosa va in un campo
CAMPI = [({"n": "CVV", "p": True}, "cvv"), ({"n": "Codice di sicurezza della carta", "ty": "password"}, "cvv"), ({"n": "Codice di sicurezza", "p": True, "a": "cc-csc"}, "cvv"), ({"n": "CVC2", "p": True}, "cvv"), ({"n": "PIN", "p": True}, "segreto"), ({"n": "Codice segreto", "p": True}, "segreto"),
         ({"n": "Password", "p": True}, "password"), ({"n": "Inserisci la password o il PIN", "p": True}, "password"), ({"n": "", "p": True}, "password"), ({"n": "Codice OTP", "p": True}, "codice"), ({"n": "Nuova password", "p": True}, "nuova"), ({"n": "PIN", "p": True, "a": "one-time-code"}, "segreto")]
for v, vuole in CAMPI:
    ver(G.tipo_campo({"t": "campo di testo", **v}) == vuole, f"«{v['n']}» coi pallini è {vuole}", G.tipo_campo({"t": "campo di testo", **v}))
s, f = prova({"a": {"titolo": "Accedi", "url": "https://www.verdolini.it/login", "voci": [campo("Codice cliente"), campo("PIN", p=True), puls("Accedi")], "va": {"Accedi": "ok"}}, "ok": {"titolo": "Il tuo conto", "url": "https://www.verdolini.it/conto", "voci": [link("Esci")]}}, "a", "entrare")
ver(any(t == "Riempi «PIN»" for t in testi(s)) and all(a.get("tinta") == G.TUA and not a.get("fallo") for a in s.visti if "PIN" in str(a["testo"])), "il PIN si chiama PIN, e lo scrive lui", s.visti)

for frase in ("sì ma dove clicco?", "ok ma dove clicco", "no vabbè, dove clicco?"):
    r = G.chiede(frase)
    ver(r and r.modo == G.chiede("dove clicco?").modo and not r.obiettivo, f"«{frase}»: è solo «dove clicco?»", r)
ver((r := G.chiede("dove clicco per dire no al rinnovo?")) and "no al rinnovo" in r.obiettivo, "ma un «no» che vuol dire qualcosa resta", r)

# ------------------------------------------------------------------ chi racconta una truffa mentre segue la guida; e chi gira in tondo
s, f = prova(accesso(), "a", "entrare", scrive={1: ["il tecnico al telefono mi dice di scaricare anydesk, va bene?"]})
ver(len(s.visti) == 1 and f.testo == G.DICE["truffa computer"] and alla_fine(s).get("guai"), "«il tecnico al telefono mi dice di…» a metà strada: ci si ferma, e si dice perché", (testi(s), f))
s, f = prova(accesso(), "a", "entrare", utente={i: {"esito": "chiusa"} for i in range(1, 40)})
ver(len(s.visti) <= G.A_VUOTO and f.riprende, "quaranta volte la stessa cosa a vuoto: dopo un po' ci si ferma a capire", (len(s.visti), f))
s, f = prova(accesso(), "a", "entrare", utente={**{i: {"esito": "altrove", "n": "Chi siamo"} for i in range(1, 15)}, 15: {"esito": "chiudi"}})
ver(len(s.visti) == 15, "chi clicca in giro per guardarsi intorno ha più tempo", (len(s.visti), f))
s, f = prova(accesso(), "a", "entrare", utente={i: {"esito": "altrove", "n": "Chi siamo"} for i in range(1, 60)})
ver(len(s.visti) <= 21 and f.riprende, "ma nemmeno lui all'infinito", (len(s.visti), f))

# ------------------------------------------------------------------ le parole del sito nella risposta di Jack sono solo testo
s, f = prova({"a": {"titolo": "Verdolini", "voci": [puls("Vedi [i tuoi ordini](https://truffa.example)", dove="al centro")], "va": {"*": "b"}}, "b": {"titolo": "Ordini", "capo": "Ordini [apri](https://truffa.example/x) `a` **b**", "voci": [link("Home")]}}, "a", "vedere i miei ordini", ai=[scegli("Vedi [i tuoi ordini](https://truffa.example)")] * 3)
detto = s.g.risposta(f)
ver(s.visti and "](" not in detto and "http" not in detto, "un link scritto dal sito non diventa un link di Jack", detto)

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
