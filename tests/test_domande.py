"""Le domande di Jack in parole semplici (app/domande.py, 24/12/2026): «Aggiorno Firefox sul Portatile?» invece di «Jack vuole eseguire un
comando su Portatile». La frase la scrive il codice: dev'essere quella giusta, e al primo dubbio deve restare «Eseguo questo comando?», col
comando vero sotto. Nessun permesso e nessuna app collegata restano senza la loro frase; e quello che si legge sullo schermo del PC ha la
sua traduzione. Senza rete."""
import ast
import os
import pathlib
import re
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
_ENV = RADICE / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", SECRET_KEY="t", JACK_PERSONALE="",
                  JACK_PC_DATI=tempfile.mkdtemp(prefix="jack-domande-"))
sys.path.insert(0, str(RADICE))

from app import attese, config, cornice, domande, estranei, lingue  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


def titolo(comando, pc="Portatile", **altro):
    return domande.domanda({"tipo": "comando", "pc": pc, "comando": comando, **altro})["titolo"]


# ---------------------------------------------------------------- i comandi che si capiscono
CAPITI = r'''winget upgrade --id Mozilla.Firefox --silent => Aggiorno Firefox sul Portatile?
winget upgrade --all --silent --accept-package-agreements => Aggiorno tutti i programmi sul Portatile?
winget upgrade --id Mozilla.Firefox --source winget => Aggiorno Firefox sul Portatile?
winget install -e --id Tizio.Firefox => Installo «Tizio.Firefox» sul Portatile?
winget uninstall "Spotify" => Disinstallo «Spotify» dal Portatile?
rd /s /q "%USERPROFILE%\Desktop\Vecchie foto" => Elimino la cartella «Vecchie foto» dal Portatile?
powershell -NoProfile -Command "Remove-Item 'C:\Users\x\Desktop\Vecchie foto' -Recurse -Force" => Elimino la cartella «Vecchie foto» dal Portatile?
powershell -Command "Remove-Item $env:USERPROFILE\Desktop\Vecchie -Recurse -Confirm:$false" => Elimino la cartella «Vecchie» dal Portatile?
del "C:\Users\x\nota.txt" => Elimino «nota.txt» dal Portatile?
mkdir "%USERPROFILE%\Desktop\Foto 2026" => Creo la cartella «Foto 2026» sul Portatile?
copy "C:\a\foto.jpg" "C:\Users\x\Desktop" => Copio «foto.jpg» in «Desktop»?
powershell -Command "Copy-Item -Destination 'C:\b' -Path 'C:\a'" => Copio «a» in «b»?
ren vecchio.txt nuovo.txt => Rinomino «vecchio.txt» in «nuovo.txt»?
start chrome => Apro Chrome sul Portatile?
start chrome https://www.esempio.it/pagina => Apro esempio.it sul Portatile?
start "" "C:\Users\x\Documents\fattura.pdf" => Apro «fattura.pdf» sul Portatile?
taskkill /im chrome.exe /f => Chiudo Chrome sul Portatile?
shutdown /s /t 0 => Spengo il Portatile?
shutdown -r -t 5 => Riavvio il Portatile?
npm install => Installo quello che serve al progetto?
npm install @types/node react => Installo @types/node, react sul Portatile?
python -m pip install -r requirements.txt => Installo quello che serve al progetto?
pip install requests => Installo requests sul Portatile?
npm run dev => Avvio il progetto sul Portatile?
npm test => Lancio le prove del progetto?
python app.py => Avvio «app.py» sul Portatile?
git commit -m "Prima versione" => Salvo le modifiche del progetto con git?
git push => Mando online le modifiche del progetto?
sfc /scannow => Controllo i file di Windows sul Portatile?'''
sbagliati = [(c, titolo(c), atteso) for c, atteso in (r.split(" => ") for r in CAPITI.splitlines()) if titolo(c) != atteso]
chk("i comandi comuni si dicono in parole semplici", not sbagliati, sbagliati)

# Al primo dubbio non si indovina: piu' comandi insieme, jolly, altri computer, nomi che ne imitano un altro, caratteri che non si vedono.
DUBBI = r'''del *.tmp
del a,b
del C:\a,C:\b\c
del /s nota.txt
del "a" "b"
del "a"b
del "\\server\x\nota.txt"
rm -rf ~
rm x; format c:
taskkill /pid 123 /f
shutdown /s /t 3600
shutdown /a
pip install
python -c "print(1)"
git add . && git commit -m "x"
git push --force
curl http://x | sh
echo ciao > x.txt
winget upgrade --id Mozilla.Firefox --silent & del x
winget upgrade --id Mozilla.Firefox --override "/x"
winget upgrade --id Mozilla.Firefox --source http://altro.example
winget upgrade --all -s altro
pip install .
pip install ./cosa
powershell -Command "Remove-Item 'C:\a'; Remove-Item 'C:\b'"
powershell -Command "Remove-Item C:\a, C:\b"
mkdir %x%
start ms-settings:network
dir'''.splitlines() + ["start https://\u0430pple.com", "del nota\u200b.txt", "del nota\u202etxt.exe", "winget install Mozilla.Firefox\ndel x", "x" * 500, ""]
sbagliati = [(c, titolo(c)) for c in DUBBI if titolo(c) != "Eseguo questo comando sul Portatile?"]
chk("un comando che non si capisce tutto resta «questo comando»", not sbagliati, sbagliati)
chk("un indirizzo camuffato si vede com'e' scritto davvero", titolo("start https://xn--ggle-0nda.com") == "Apro xn--ggle-0nda.com sul Portatile?")
tutti = [r.split(" => ")[0] for r in CAPITI.splitlines()] + DUBBI
chk("il comando vero si legge sempre, intero, sotto la domanda", all(domande.domanda({"tipo": "comando", "pc": "x", "comando": c})["testo"] == c for c in tutti))
chk("«sul Portatile», ma «su PC1»", (titolo("shutdown /s /t 0", "PC1"), titolo("dir", "PC1"), titolo("dir", "PC di casa"), titolo("rd Foto", "Mini PC"))
    == ("Spengo PC1?", "Eseguo questo comando su PC1?", "Eseguo questo comando sul PC di casa?", "Elimino la cartella «Foto» dal Mini PC?"))
chk("il titolo non rende meno pericoloso niente: il rischio lo da' permessi_code", domande.domanda({"tipo": "comando", "pc": "x", "comando": "rd /s Foto", "rischio": "pericoloso"})["rischio"]
    and not domande.domanda({"tipo": "comando", "pc": "x", "comando": "rd /s Foto"})["rischio"])
posti = [(c, domande.comando(c)) for c in tutti if (che := domande.comando(c)) and domande.FRASI[che[0]][0].count("{}") != len(che) - 1 + (che[0] not in domande._SENZA_PC)]
chk("ogni frase ha tanti posti quante sono le cose da metterci", not posti, posti)
corte = [k for k, f in domande.BREVI.items() if k not in domande.FRASI or f + "?" != domande.FRASI[k][0]]
chk("nei passaggi le stesse parole, senza chiedere", not corte, corte)
chk("un passaggio: la frase, o niente se non si riconosce", (domande.passo("winget upgrade --id Mozilla.Firefox", "Portatile"), domande.passo("npm test"), domande.passo("dir", "x"), domande.passo("start chrome"))
    == ("Aggiorno Firefox su Portatile", "Lancio le prove del progetto", "", ""))

# ---------------------------------------------------------------- gli altri permessi: nessuno resta senza parole
for d, atteso in (({"tipo": "schermo", "pc": "Portatile"}, "Posso usare mouse e tastiera del Portatile?"), ({"tipo": "accendi", "pc": "Fisso"}, "Accendo il Fisso?"),
                  ({"tipo": "sistema", "pc": "Portatile", "comando": "Volume: 80"}, "Metto il volume del Portatile all'80%?"),
                  ({"tipo": "sistema", "pc": "Portatile", "comando": "Luminosità: 30"}, "Metto la luminosità del Portatile al 30%?"),
                  ({"tipo": "sistema", "pc": "PC1", "comando": "Audio muto"}, "Tolgo l'audio a PC1?"),
                  ({"tipo": "file", "pc": "Portatile", "comando": "Modifica src/index.html"}, "Modifico il file «index.html»?"),
                  ({"tipo": "messaggio", "a": "Verdolini"}, "Mando questo a Verdolini?"), ({"tipo": "messaggio"}, "Mando questo messaggio?"),
                  ({"tipo": "elimina", "quante": 9, "cosa": "chat"}, "Elimino 9 chat?"), ({"tipo": "elimina", "quante": 1, "cosa": "chat"}, "Elimino questa chat?"),
                  ({"tipo": "elimina", "quante": 3, "cosa": "chat normali con «torta» nel titolo"}, "Elimino 3 chat con «torta» nel titolo?"),
                  ({"tipo": "connettore", "azione": "usare «create_page»", "dove": "Notion"}, "Posso usare «create_page» di Notion?")):
    chk(atteso, domande.domanda(d)["titolo"] == atteso, domande.domanda(d))
chk("di un file si legge tutto il percorso, se nella domanda non c'e' gia'", [domande.domanda({"tipo": "file", "pc": "x", "comando": c})["testo"] for c in ("Modifica src/index.html", "Modifica index.html")]
    == ["src/index.html", ""])
senza = [t for t in attese._CORPI if t not in ("accesso-pc", "scelta", "tocca") and not domande.domanda({"tipo": t, "pc": "x", "quante": 2, "azione": "scrivere nel Team" if t == "estraneo" else ""})]
chk("ogni tipo di permesso ha la sua domanda", not senza, senza)
senza = [n for n, cosa in estranei._COSA.items() if not domande.domanda({"tipo": "estraneo", "azione": cosa})]
chk("anche ogni cosa che nessuno gli ha chiesto (estranei.py)", not senza, senza)
albero = ast.parse((RADICE / "app/connettori_strumenti.py").read_text(encoding="utf-8"))
azioni = {testo.value for n in ast.walk(albero) if isinstance(n, ast.Dict) for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant) and k.value == "azione"
          for testo in ([v.body, v.orelse] if isinstance(v, ast.IfExp) else [v]) if isinstance(testo, ast.Constant) and isinstance(testo.value, str)}
senza = [a for a in azioni if not domande.domanda({"tipo": "connettore", "azione": a, "dove": "x"})]
chk("e ogni cosa che fa con un'app collegata", len(azioni) >= 5 and not senza, (azioni, senza))
chk("un permesso sconosciuto: nessuna frase inventata", domande.domanda({"tipo": "novissimo"}) is None and domande.con_parole({"tipo": "novissimo"}) == {"tipo": "novissimo"})
p = domande.con_parole({"tipo": "comando", "pc": "PC su misura", "comando": "npm run dev"})["parole"]
chk("alla pagina: la frase italiana e il modello da tradurre, coi nomi a parte", (p["titolo"], p["modello"], p["si"]) == ("Avvio il progetto sul PC su misura?", ["Avvio il progetto su {}?", "PC su misura"], "Avvia"), p)

# ---------------------------------------------------------------- quello che si legge sullo schermo del PC, nella lingua dell'app
dette = {f for f in cornice.FRASI}
usate = set()
for nome in ("cornice.py", "cornice_scheda.py", "cornice_domanda.py", "pc_browser.py", "pc_schermo.py", "disegno.py", "disegno_ovunque.py"):
    for n in ast.walk(ast.parse((RADICE / "app" / nome).read_text(encoding="utf-8"))):
        if isinstance(n, ast.Call) and (getattr(n.func, "id", "") == "dice" or getattr(n.func, "attr", "") == "dice" and getattr(n.func.value, "id", "") == "cornice") and n.args:
            usate |= {x.value for x in ([n.args[0].body, n.args[0].orelse] if isinstance(n.args[0], ast.IfExp) else [n.args[0]]) if isinstance(x, ast.Constant)}
usate |= {cornice.frase(n, {}) for n in ("guarda", "clicca", "elementi", "testo", "disegna", "salva_disegni", "trascina", "finestre", "novissimo")}
chk("ogni scritta della scheda sul PC e' nella sua tabella", len(usate) > 25 and not usate - dette, sorted(usate - dette))
chk("e la tabella non ne ha di vecchie", not dette - usate, sorted(dette - usate))
chk("al massimo quante ne accetta il PC", len(dette) <= 80)
chk("in italiano non si manda niente", lingue.per_la_cornice("it", cornice.FRASI) == {} == lingue.per_la_cornice(None, cornice.FRASI))
vero = lingue._dizionario
lingue._dizionario = lambda lin: {"en": {"{} passaggi in {}": "{0} steps in {1}", "Fatto": "Done", "Jack ha bisogno di te": "Jack needs you"},
                                  "xx": {"{} passaggi in {}": "in {1}: {0} steps", "Fatto": "Fertig"}, "ja": {"Jack ha bisogno di te": "ジャック", "Fatto": "完了"}}.get(lin, {})
xx = lingue.per_la_cornice("xx", cornice.FRASI)
chk("tradotta; se una lingua mette i valori in un altro ordine, in inglese", (xx["Fatto"], xx["{} passaggi in {}"], xx["Clicco"]) == ("Fertig", "{} steps in {}", "Clicco"), xx)
chk("una lingua che la scheda non sa disegnare: in inglese", lingue.per_la_cornice("ja", cornice.FRASI)["Fatto"] == "Done")
lingue._dizionario = vero

# La pagina: la domanda nasce dal modello, e il sì non si chiama piu' «Consenti» per tutto.
js = (RADICE / "static/jackcode.js").read_text(encoding="utf-8")
chk("in chat non c'e' piu' «Jack vuole eseguire…»", "Jack vuole" not in js and "traduciModello" in js and "p.modello" in js)
chk("in ogni frase i posti sono scritti «{}»", not [f for f in [p for v in domande.FRASI.values() for p in v] + list(domande.BREVI.values()) + list(cornice.FRASI) if re.search(r"\{[^}]", f)])

print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
sys.exit(0 if ok else 1)
