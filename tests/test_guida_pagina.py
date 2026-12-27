"""Che cosa legge la guida in una pagina vera (app/pc_pagina.py: chiusi, schiacciata; app/pc_guida.py: dettagli): i menu chiusi, col pulsante che li apre, e le voci che ci sono ma non si vedono.
Ogni menu e' fatto come quello di un sito vero, che l'ha insegnato (27/12/2026). Browser vero senza finestra, niente rete.   python tests/test_guida_pagina.py"""
import asyncio
import http.server
import pathlib
import sys
import threading

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import os  # noqa: E402

for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")
import pilota  # noqa: E402

from app import pc_guida, pc_pagina  # noqa: E402

esiti: list[bool] = []


def ver(ok, che, visto=""):
    esiti.append(bool(ok))
    print(("OK  " if ok else "FAIL"), che, "" if ok else f"-> {str(visto)[:900]}")


voci = lambda *nomi: "".join(f'<li><a href="#{i}">{n}</a></li>' for i, n in enumerate(nomi))  # noqa: E731
PAGINA = f"""<!doctype html><html lang="it"><meta charset="utf-8"><title>Menu</title>
<style>body {{ margin: 0; font: 15px sans-serif }} .via {{ display: none }} ul {{ list-style: none }} .testa {{ display: flex; gap: 20px; padding: 10px }}
.cassetto {{ position: fixed; left: -320px; top: 0; width: 300px }} .dropdown-content {{ position: absolute; visibility: hidden; opacity: 0 }} .nascosta {{ position: absolute; opacity: 0; width: 1px; height: 1px }}
.chiuso {{ max-height: 0; overflow: hidden }} .fermo {{ position: fixed; right: 10px; bottom: 10px }}</style>
<header class="testa">
  <button id="panino" aria-label="Menu"><svg width="20" height="20"></svg></button>
  <div><button aria-controls="m1" aria-expanded="false">Prodotti</button><div id="m1" hidden><a href="#a">Conti</a> <a href="#b">Carte</a> <a href="/">La pagina di adesso</a> <a href="/mutui/">Mutui</a> <a href="/#/polizze">Polizze</a> <a href="#">Leasing</a></div></div>
  <details><summary>Edizioni</summary><a href="#c">Bologna</a></details>
  <div class="vector-dropdown"><input type="checkbox" id="c1" role="button" aria-haspopup="true" class="nascosta" aria-label="Strumenti"><label for="c1">Strumenti</label><div class="dropdown-content"><a href="#d">Ultime modifiche</a></div></div>
  <ul style="display: flex; gap: 20px"><li><a href="#e">Chi siamo</a><ul class="via">{voci("Sostenibilità", "Lavora con noi")}</ul></li></ul>
  <button popovertarget="fuori">Lingua</button><div id="fuori" popover><a href="#f">Deutsch</a></div>
  <ul style="display: flex"><li><button aria-haspopup="true" aria-expanded="false">ITA</button><ul class="via">{voci("English")}</ul></li></ul>
</header>
<nav class="cassetto">{voci("Novità", "Negozi", "Lavori in corso", "Buoni regalo")}</nav>
<main>
  <div class="accordion"><button aria-expanded="false">Come si restituisce?</button><div class="accordion-panel chiuso"><a href="#g">Chiedi il reso</a></div></div>
  <button>Aiuto</button><div class="via"><a href="#h">Voce fantasma</a></div>
  <div class="mega via">{voci("Domanda di pensione", "Ricongiunzioni")}</div>
  <template><a href="#i">Nel modello</a></template>
  <a href="#l">Notizie</a> <a href="#m" class="fermo">Contattaci</a>
  <div class="chiuso"><p><a href="#n">Schiacciata</a></p><a href="#o" class="fermo" style="right: 200px">Staccata</a></div>
</main></html>"""


class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGINA.encode())

    def log_message(self, *a):
        pass


async def prove():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.apri(f"http://127.0.0.1:{srv.server_address[1]}/")
        trovati = await s.valuta(pc_pagina.chiama("chiusi"))
        chi, porta = {}, {nome: dove.split("/", 3)[-1] for nome, _i, dove in trovati or []}
        for nome, i, _dove in trovati or []:
            chi[nome] = await s.valuta(f"(() => {{ const e = ({pc_pagina.IN_PAGINA}).vivo({i}); return e && (e.getAttribute('aria-label') || e.textContent.trim()); }})()")
        giusti = {"Conti": "Prodotti", "Carte": "Prodotti", "Mutui": "Prodotti", "Polizze": "Prodotti", "Leasing": "Prodotti", "Bologna": "Edizioni", "Ultime modifiche": "Strumenti", "Sostenibilità": "Chi siamo", "Lavora con noi": "Chi siamo", "Deutsch": "Lingua", "English": "ITA",
                  "Novità": "Menu", "Negozi": "Menu", "Lavori in corso": "Menu", "Buoni regalo": "Menu", "Chiedi il reso": "Come si restituisce?"}
        ver(all(chi.get(n) == da for n, da in giusti.items()), "di ogni voce nascosta si sa quale pulsante la fa comparire", {n: chi.get(n) for n, da in giusti.items() if chi.get(n) != da})
        ver(not set(chi) - set(giusti), "e quando non è sicuro non lo dice: né la voce accanto ad «Aiuto», né le pensioni sotto al menu delle lingue", {n: chi[n] for n in set(chi) - set(giusti)})
        ver("La pagina di adesso" not in chi and porta["Mutui"] == "mutui/" and porta["Polizze"] == "#/polizze" and not porta["Conti"] and not porta["Leasing"], "una voce che porta dove si è già non si propone; delle altre si sa dove portano", porta)
        letta = await s.valuta(pc_pagina.chiama("elementi", {}))
        numeri = {e["n"]: e["i"] for e in letta["elementi"]}
        com_e = await s.valuta(pc_guida.chiama("dettagli", list(numeri.values())))
        chiuse = {n for n, i in numeri.items() if (com_e.get(str(i)) or {}).get("chiusa")}
        ver(not chiuse & {"Notizie", "Contattaci", "Staccata", "Prodotti", "Aiuto"} and not {"Chiedi il reso", "Schiacciata"} & (set(numeri) - chiuse), "una voce in una tendina schiacciata a zero non si vede; una staccata dal suo posto sì", (chiuse, sorted(numeri)))
        await s.valuta("document.querySelector('.accordion button').setAttribute('aria-expanded', 'true'); document.querySelector('.accordion-panel').classList.remove('chiuso')")
        com_e = await s.valuta(f"(() => {{ const J = {pc_pagina.IN_PAGINA}; return J.chiusi().map((x) => x[0]); }})()")
        ver("Chiedi il reso" not in com_e and "Conti" in com_e, "aperto il menu, la sua voce non è più nascosta", com_e)
        # La X dell'avviso dei cookie, quando e' il sito a dire che chiudendo restano solo quelli tecnici.
        for frase, preme in (("Il portale usa cookie tecnici e, col tuo consenso, di profilazione. Chiudendo il banner, verranno utilizzati solo i cookie tecnici necessari alla navigazione.", True),
                             ("Usiamo i cookie. Clicca sulla X in alto per continuare senza accettare.", True), ("By closing this banner only essential cookies are used.", True),
                             ("Questo sito usa cookie. Chiudendo questo banner, scorrendo la pagina o cliccando su un elemento acconsenti all'uso di tutti i cookie, anche non necessari.", False), ("Questo sito usa i cookie per darti il meglio.", False),
                             ("Iscriviti alla newsletter: chiudendo perdi lo sconto.", False)):
            await s.valuta(f"document.body.innerHTML = `<div class='banner' style='position: fixed; bottom: 0'><p>${{{frase!r}}}</p><button>Accetta tutti</button><button>Impostazioni</button><button aria-label='Chiudi' onclick='window.premuto = 1; this.closest(\"div\").remove()'>×</button></div>`; window.premuto = 0")
            detto = await s.valuta(pc_pagina.chiama("cookie"))
            ver(bool(await s.valuta("window.premuto")) == preme and bool(detto) == preme, ("la X vuol dire no: " if preme else "la X non vuol dire no: ") + frase[:60], detto)
        await s.valuta("""document.body.innerHTML = `<button role="switch" aria-checked="true">Rinnovo automatico</button><label><input type="checkbox" role="switch"> Tema scuro</label><label class="switch"><input type="checkbox" aria-label="Backup" checked><span class="slider"></span></label>
            <label class="riga"><input type="checkbox" class="toggle-input"> Avvisi</label><label class="riga"><input type="checkbox"> Accetto le condizioni</label><div class="slider"><label><input type="checkbox"> Taglia 42</label></div>`""")
        letta = await s.valuta(pc_pagina.chiama("elementi", {}))
        com_e = await s.valuta(pc_guida.chiama("dettagli", [e["i"] for e in letta["elementi"]]))
        leve = {e["n"]: bool((com_e.get(str(e["i"])) or {}).get("leva")) for e in letta["elementi"]}
        ver(leve == {"Rinnovo automatico": True, "Tema scuro": True, "Backup": True, "Avvisi": True, "Accetto le condizioni": False, "Taglia 42": False}, "un interruttore si riconosce, e una casella con la spunta resta una casella", leve)
        await s.valuta("""document.body.innerHTML = Array.from({length: 1500}, (_, i) => `<div class="blocco"><button aria-expanded="false">Apri ${i}</button><ul class="via menu"><li><a href="#${i}">Voce ${i}</a></li></ul></div>`).join('')""")
        quanto = await s.valuta(f"(() => {{ const J = {pc_pagina.IN_PAGINA}, t = performance.now(), n = J.chiusi().length; return [n, performance.now() - t]; }})()")
        ver(quanto[0] == 200 and quanto[1] < 1500, "una pagina con 1.500 menu: se ne leggono 200, in un attimo", quanto)
    srv.shutdown()


if not pilota.si_puo():
    print("OK   qui non c'e' un browser da guidare: prova saltata")
    sys.exit(0)
asyncio.run(prove())
print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
