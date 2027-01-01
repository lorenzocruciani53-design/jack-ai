"""Piu' chat sugli stessi file, la parte del server: chi e' la chat, cosa sa delle altre, git, l'editor nella pagina e i
progetti online (app/insieme.py, app/codice.py, app/ai_router.py, app/rotte_code.py)."""
import pathlib
import os
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
os.environ.update(OPENROUTER_API_KEY="finta", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="", PIANI_ASSEGNATI="marta:plus")
os.environ.setdefault("SECRET_KEY", "t")
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_insieme_srv_")).resolve()
os.environ["JACK_PC_DATI"] = str(PROVA / "dati")
QUI = PROVA / "progetto"
QUI.mkdir()

import asyncio  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app import ai_router, codice, collegamento_pc, config, insieme, main, permessi_code, pc_strumenti as ps, storage, users  # noqa: E402
from app.ragionamento import Quaderno, fallito  # noqa: E402

assert not config.SUPABASE_URL
ps._di_sistema = lambda p: False  # la cartella di prova sta tra quelle temporanee: qui non e' questo che si prova
ps.radice_valida = lambda cartella: pathlib.Path(cartella).resolve()

ok = True


def chk(nome, cond, extra=""):
    global ok
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)
    ok &= bool(cond)


LUOGO = {"pc": "pc1", "pc_nome": "PC1", "cartella": str(QUI), "tipo": "cartella"}
VECCHIO = False  # True = sul PC gira un Jack di prima: non conosce ne' la chat ne' le richieste nuove
chieste = []


async def pc(utente, pc_id, azione, a=None, attesa=0, **_):
    a = dict(a or {})
    chieste.append((azione, a))
    if VECCHIO:
        if azione == "altri":
            return {"ok": False, "errore": "Azione sconosciuta: altri"}
        r = ps.esegui(azione, {k: v for k, v in a.items() if k not in ("chat", "titolo", "vista", "base", "forza")})
        return {k: v for k, v in r.items() if k not in ("impronta", "altri")}
    return ps.esegui(azione, a)


async def si(*a, **k):
    chieste.append(("consenso", a[2] if len(a) > 2 else k))
    return "si"


collegamento_pc.chiedi = pc
collegamento_pc.chiedi_consenso = si


def testo(nome):
    return (QUI / nome).read_text(encoding="utf-8")


def stato(chat, titolo="", **altro):
    return {"username": "marta", "conv_id": chat, "chi": insieme.Chi(chat, titolo) if chat else None, "luogo_pc": LUOGO,
            "modo": "ignora", "progetto_codice": "", "messages": [], "passi": [], **altro}


def usa(s, nome, **a):
    return asyncio.run(ai_router._esegui_pc(s, nome, a))


try:
    A, B = stato("chat-a", "Sito del bar"), stato("chat-b", "Colori nuovi")

    # ------------------------------------------------------------ gli strumenti di Jack su un PC
    for nome, prima, sua, mia in (("orari.py", "A = 1\nB = 2\n", "B = 20", "A = 5\nB = 2\n"), ("orari.js", "let a = 1;\nlet b = 2;\n", "b = 20", "let a = 5;\nlet b = 2;\n")):   # il controllo che il programma parta rilegge il file: non conta come «l'ha visto questa chat» (1/1/2027)
        (QUI / nome).write_text(prima, encoding="utf-8")
        usa(A, "leggi_file", percorso=nome)
        usa(B, "leggi_file", percorso=nome)
        usa(B, "modifica_file", percorso=nome, vecchio=sua.replace("20", "2"), nuovo=sua)
        r = usa(A, "scrivi_file", percorso=nome, contenuto=mia)
        chk(f"{nome}: la modifica dell'altra chat non si cancella", sua in (QUI / nome).read_text(encoding="utf-8") and not r.startswith("Riscritto"), r)
        (QUI / nome).unlink()
    (QUI / "index.html").write_text("<h1>Bar</h1>\n<p>uno</p>\n<p>due</p>\n", encoding="utf-8")
    usa(A, "leggi_file", percorso="index.html")
    usa(B, "leggi_file", percorso="index.html")
    r = usa(B, "modifica_file", percorso="index.html", vecchio="<p>due</p>", nuovo="<p>due, in rosso</p>")
    chk("l'altra chat modifica", r.startswith("Modificato") and "Attento" not in r, r)
    r = usa(A, "scrivi_file", percorso="index.html", contenuto="<h1>Bar Roma</h1>\n<p>uno</p>\n<p>due</p>\n")
    chk("la riscrittura si ferma, dice chi e' stato e mostra il testo di adesso",
        r.startswith("Errore: Non l'ho riscritto") and "«Colori nuovi»" in r and "due, in rosso" in r and "Rileggilo" not in r, r)
    chk("e il file e' salvo", "in rosso" in testo("index.html"))
    r = usa(A, "modifica_file", percorso="index.html", vecchio="<h1>Bar</h1>", nuovo="<h1>Bar Roma</h1>")
    chk("con la modifica di un pezzo restano tutte e due", testo("index.html") == "<h1>Bar Roma</h1>\n<p>uno</p>\n<p>due, in rosso</p>\n", r)
    usa(B, "leggi_file", percorso="index.html")
    usa(A, "modifica_file", percorso="index.html", vecchio="uno", nuovo="1")
    r = usa(B, "modifica_file", percorso="index.html", vecchio="in rosso", nuovo="in verde")
    chk("chi modifica dopo un altro lo viene a sapere", "Attento: intanto l'aveva cambiato la chat «Sito del bar»" in r, r)
    (QUI / "lungo.js").write_text("".join(f"riga({i});\n" for i in range(200)), encoding="utf-8")
    usa(A, "leggi_file", percorso="lungo.js")
    r = usa(A, "scrivi_file", percorso="lungo.js", contenuto="riga(0);\n")
    chk("una riscrittura che si mangia mezzo file si dice", "prima erano 200 righe" in r, r)
    r = usa(A, "ripristina_file", percorso="lungo.js")
    chk("e si rimette", testo("lungo.js").count("\n") == 200, r)
    usa(B, "scrivi_file", percorso="b.txt", contenuto="di B\n")
    ps.ADESSO, vero = -1, ps.ADESSO
    r = usa(A, "ripristina_file", percorso="b.txt")
    ps.ADESSO = vero
    chk("annullare il lavoro di un'altra chat: Jack lo dice", "Era una modifica fatta da la chat «Colori nuovi»" in r, r)

    # ------------------------------------------------------------ cosa sa Jack delle altre
    p = asyncio.run(ai_router._prompt_pc("marta", LUOGO, A["chi"]))
    chk("nelle istruzioni c'e' chi altro lavora qui e su cosa", "ALTRE CHAT DI JACK" in p and "«Colori nuovi»" in p and "index.html" in p, p[-900:])
    p = asyncio.run(ai_router._prompt_pc("marta", LUOGO))
    chk("senza chat si chiama come prima", "JACK CODE" in p or "cartella" in p, p[:200])
    chk("la chat col PIN non dice il titolo", ai_router._questa_chat("c", "Regalo a Sara", "ciao", True) == insieme.Chi("c", "")
        and ai_router._questa_chat("c", "Regalo a Sara", "ciao", True).nome == "un'altra chat di Jack")
    chk("una chat nuova dice com'e' cominciata", ai_router._questa_chat("c", "Nuova chat", "fammi  un sito\nper il bar", False).titolo == "fammi un sito per il bar")
    chk("senza id non c'e' nessuna chat", ai_router._questa_chat("", "x", "y", False) is None)

    # ------------------------------------------------------------ git
    for comando, tipo in {
        "git stash": "cambia", "git stash pop": "cambia", "git stash list": "", "git reset --hard HEAD": "cambia", "git reset HEAD a.txt": "",
        "git checkout main": "cambia", "git checkout -- .": "cambia", "git checkout -b nuovo": "", "git switch main": "cambia", "git pull": "cambia",
        "git restore .": "cambia", "git restore --staged a.txt": "", "git clean -fd": "cambia", "git merge altro": "cambia", "git merge --abort": "",
        "git add .": "prende", "git add -A": "prende", "git add a.txt b.css": "", "git add ./a.txt": "", "git commit -am 'x'": "prende",
        "git commit -m 'uso git stash e add .'": "", "git status": "", "git diff && git add .": "prende", "cd sito && git -c user.name=\"A B\" stash": "cambia",
        "git push": "", "npm test": "", "echo git stash": "", "git log --oneline": "",
    }.items():
        chk(f"git: {comando}", permessi_code.git_di_tutti(comando) == tipo, permessi_code.git_di_tutti(comando))
    usa(B, "modifica_file", percorso="index.html", vecchio="in verde", nuovo="in blu")
    chieste.clear()
    r = usa(A, "esegui_comando", comando="git add .", perche="salvo")
    chk("«git add .» con un'altra chat al lavoro: prima si dice", r.startswith("NON ESEGUITO") and "«Colori nuovi»" in r and "index.html" in r
        and not any(x[0] == "comando" for x in chieste), r)
    chk("e per Jack e' un passo non fatto", bool(fallito("esegui_comando", r)), r)
    chieste.clear()
    usa(A, "esegui_comando", comando="git add .", perche="salvo")
    chk("lo stesso comando ripetuto parte", any(x[0] == "comando" for x in chieste), chieste)
    visto = []
    vero_autorizza = ai_router._autorizza

    async def autorizza(s, tipo, rischio, dati):
        visto.append((tipo, rischio, dati))
        return "L'utente ha detto no."

    ai_router._autorizza = autorizza
    usa(A, "esegui_comando", comando="git stash", perche="metto da parte")
    chk("un comando che nasconde il lavoro di tutti: si chiede, col motivo", visto[-1][1] == "pericoloso"
        and visto[-1][2]["perche"].startswith("Attento: in questa cartella lavora anche la chat «Colori nuovi»")
        and visto[-1][2]["perche"].endswith("metto da parte"), visto[-1])
    ps._AL_LAVORO.clear()
    vere_voci, ps._voci_registro = ps._voci_registro, lambda radice, da=0.0: []
    usa(A, "esegui_comando", comando="git stash", perche="metto da parte")
    chk("da solo nella cartella: come sempre", visto[-1][1] != "pericoloso" and visto[-1][2]["perche"] == "metto da parte", visto[-1])
    ps._voci_registro = vere_voci
    ai_router._autorizza = vero_autorizza

    # ------------------------------------------------------------ la regola «non ripetere la stessa chiamata»
    q = Quaderno("sistema il sito")
    a = {"percorso": "x.txt", "contenuto": "a"}
    no = "Errore: Non l'ho riscritto: x.txt e' cambiato dopo che l'hai letto"
    q.registra("scrivi_file", a, no)
    chk("dopo «guardalo e ripeti» la stessa chiamata si puo' fare", not q.gia_fallito("scrivi_file", a))
    q.registra("scrivi_file", a, no)
    chk("ma non all'infinito", bool(q.gia_fallito("scrivi_file", a)))
    q.registra("scrivi_file", {"percorso": "y"}, "Errore: disco pieno")
    chk("un errore vero resta un errore", bool(q.gia_fallito("scrivi_file", {"percorso": "y"})))

    # ------------------------------------------------------------ progetti online
    pid = storage.crea_progetto("marta", "Online", "", "codice")["id"]
    codice.scrivi("marta", pid, "app.js", "let a = 1;\nlet b = 2;\nlet c = 3;\nlet d = 4;\n")

    def online(s, nome, **a):
        return asyncio.run(ai_router._esegui_codice({**s, "progetto_codice": pid}, nome, a))

    r = online(A, "scrivi_file_progetto", percorso="app.js", contenuto="via\n")
    chk("online: un file mai letto non si riscrive", r.startswith("Errore: Non l'ho riscritto") and "let d = 4;" in r, r)
    online(B, "leggi_file_progetto", percorso="app.js")
    online(B, "modifica_file_progetto", percorso="app.js", vecchio="let d = 4;", nuovo="let d = 40;")
    r = online(A, "scrivi_file_progetto", percorso="app.js", contenuto="via\n")
    chk("online: cambiato da un'altra chat, resta com'e'", "«Colori nuovi»" in r and "= 40" in codice.leggi("marta", pid, "app.js"), r)
    r = online(A, "modifica_file_progetto", percorso="app.js", vecchio="let a = 1;", nuovo="let a = 10;")
    chk("online: le due modifiche restano", codice.leggi("marta", pid, "app.js") == "let a = 10;\nlet b = 2;\nlet c = 3;\nlet d = 40;\n", r)
    x = codice.altri(pid, A["chi"])
    chk("online: Jack sa chi altro ci lavora", len(x) == 1 and x[0]["nome"] == "la chat «Colori nuovi»" and x[0]["file"] == ["app.js"] and x[0]["adesso"], x)
    r = online(B, "elimina_file_progetto", percorso="app.js")
    chk("online: non si elimina quello che un altro ha appena cambiato", "Non l'ho eliminato" in r and "«Sito del bar»" in r, r)

    # ------------------------------------------------------------ l'editor nella pagina
    users.registra("marta", "m@example.com", "password-123", confermata=True)
    c = TestClient(main.app)
    assert c.post("/login", data={"username": "marta", "password": "password-123"}, follow_redirects=False).status_code == 303
    url = f"/api/codice/{pid}/file"
    d = c.get(f"/api/codice/{pid}/tutti").json()
    base, vista = d["file"]["app.js"], d["impronte"]["app.js"]
    chk("la pagina sa quale versione ha aperto", vista == c.get(url, params={"percorso": "app.js"}).json()["impronta"] == insieme.impronta(base), d)
    online(A, "leggi_file_progetto", percorso="app.js")
    online(A, "modifica_file_progetto", percorso="app.js", vecchio="let d = 40;", nuovo="let d = 44;")
    mio = base.replace("let a = 10;", "let a = 11;")
    r = c.put(url, json={"percorso": "app.js", "contenuto": mio, "vista": vista, "chat": "chat-a"})
    chk("editor online: non cancella cio' che Jack ha appena cambiato", r.status_code == 409 and r.json()["conflitto"] == "cambiato"
        and r.json()["chat"] == "chat-a" and "= 44" in r.json()["testo"], r.text)
    r = c.put(url, json={"percorso": "app.js", "contenuto": mio, "vista": vista, "base": base, "chat": "chat-a"})
    chk("editor online: righe diverse, si uniscono", r.status_code == 200 and r.json()["unito"] and r.json()["testo"] ==
        "let a = 11;\nlet b = 2;\nlet c = 3;\nlet d = 44;\n" == codice.leggi("marta", pid, "app.js"), r.text)
    r = online(A, "scrivi_file_progetto", percorso="app.js", contenuto="via\n")
    chk("e Jack sa che l'ha cambiato l'utente", "l'utente, dall'editor" in r, r)
    vista = c.get(url, params={"percorso": "app.js"}).json()["impronta"]
    r = c.put(url, json={"percorso": "app.js", "contenuto": "mia\n", "vista": "vecchia", "forza": True, "chat": "chat-a"})
    chk("«La mia» si salva lo stesso", r.status_code == 200 and codice.leggi("marta", pid, "app.js") == "mia\n", r.text)
    r = c.put(url, json={"percorso": "app.js", "contenuto": "", "vista": "", "chat": "chat-a"})
    chk("«Nuovo file» con un nome che c'e' gia' non lo svuota", r.status_code == 409 and r.json()["conflitto"] == "esiste"
        and codice.leggi("marta", pid, "app.js") == "mia\n", r.text)
    r = c.put(url, json={"percorso": "app.js", "contenuto": "senza sapere la versione\n"})
    chk("una pagina di prima (senza versione) salva come prima", r.status_code == 200, r.text)
    c.delete(url, params={"percorso": "app.js"})
    r = c.put(url, json={"percorso": "app.js", "contenuto": "x\n", "vista": vista, "chat": "chat-a"})
    chk("eliminato mentre era aperto: lo si dice", r.status_code == 409 and r.json()["conflitto"] == "eliminato", r.text)
    chk("eliminare un file che non c'e' piu'", c.delete(url, params={"percorso": "app.js"}).status_code == 409)

    # ------------------------------------------------------------ l'editor sui file di un PC
    sessione = storage.crea_progetto("marta", "Sul PC", "", "codice")["id"]
    from app import rotte_code
    rotte_code._luogo_di = lambda user, body: (sessione, LUOGO)

    def ed(**a):
        return c.post("/api/code/editor", json={"progetto": sessione, "chat": "chat-a", **a})

    (QUI / "app.py").write_text("a = 1\nb = 2\nc = 3\nd = 4\n", encoding="utf-8")
    d = ed(azione="apri", percorso="app.py").json()
    base, vista = testo("app.py"), d["impronta"]
    usa(A, "leggi_file", percorso="app.py")
    usa(A, "modifica_file", percorso="app.py", vecchio="d = 4", nuovo="d = 44")
    mio = base.replace("a = 1", "a = 11")
    r = ed(azione="salva", percorso="app.py", contenuto=mio, vista=vista)
    chk("editor sul PC: non cancella cio' che Jack ha appena cambiato", r.status_code == 409 and r.json()["conflitto"] == "cambiato"
        and "d = 44" in r.json()["testo"], r.text)
    r = ed(azione="salva", percorso="app.py", contenuto=mio, vista=vista, base=base)
    chk("editor sul PC: si uniscono", r.status_code == 200 and testo("app.py") == "a = 11\nb = 2\nc = 3\nd = 44\n" == r.json()["testo"], r.text)
    r = ed(azione="salva", percorso="app.py", contenuto=mio, vista="vecchia", forza=True)
    chk("editor sul PC: «La mia»", r.status_code == 200 and testo("app.py") == mio, r.text)
    r = ed(azione="salva", percorso="app.py", contenuto="", vista="")
    chk("editor sul PC: «Nuovo file» non svuota quello che c'e'", r.status_code == 409 and r.json()["conflitto"] == "esiste" and testo("app.py") == mio, r.text)
    r = ed(azione="salva", percorso="app.py", contenuto="z\n", vista=3, base=["x"], forza="si")
    chk("dati strani: come una pagina di prima", r.status_code == 200 and testo("app.py") == "z\n", r.text)

    def mod(**a):
        return c.post("/api/code/modifiche", json={"progetto": sessione, "chat": "chat-a", "da": 0, **a})

    usa(B, "scrivi_file", percorso="solo_b.txt", contenuto="di B\n")
    f = {x["percorso"]: x for x in mod().json()["file"]}
    chk("«Modifiche»: solo quelle di questa chat", "app.py" in f and "solo_b.txt" not in f and f["index.html"].get("anche") == ["la chat «Colori nuovi»"], f)
    r = mod(azione="riporta", percorso="index.html")
    chk("«Annulla» che cancellerebbe anche altro: si chiede", r.status_code == 409 and "in blu" in testo("index.html"), r.text)
    chk("e la pagina sa che cosa", r.json().get("anche") == ["la chat «Colori nuovi»"] and r.json().get("fuori") is False, r.text)
    com_era = testo("index.html")
    r = mod(azione="riporta", percorso="index.html", forza=True)
    chk("confermato: si torna indietro", r.status_code == 200 and "in blu" not in testo("index.html"), r.text)
    r = mod(azione="rimetti", percorso="index.html")
    chk("ripensandoci si rimette", r.status_code == 200 and testo("index.html") == com_era, r.text)
    r = mod(azione="rimetti", percorso="index.html")
    chk("una volta sola", r.status_code == 409 and testo("index.html") == com_era, r.text)
    mod(azione="riporta", percorso="index.html", forza=True)

    # ------------------------------------------------------------ sul PC c'e' ancora il Jack di prima
    VECCHIO = True
    (QUI / "v.txt").write_text("uno\n", encoding="utf-8")
    chk("PC di prima: scrive", usa(A, "scrivi_file", percorso="v.txt", contenuto="due\n").startswith("Riscritto") and testo("v.txt") == "due\n")
    chk("PC di prima: modifica", usa(A, "modifica_file", percorso="v.txt", vecchio="due", nuovo="tre").startswith("Modificato") and testo("v.txt") == "tre\n")
    chieste.clear()
    usa(A, "esegui_comando", comando="git add .", perche="")
    chk("PC di prima: i comandi git partono", any(x[0] == "comando" for x in chieste), chieste)
    chk("PC di prima: le istruzioni", "ALTRE CHAT" not in asyncio.run(ai_router._prompt_pc("marta", LUOGO, A["chi"])))
    d = ed(azione="apri", percorso="v.txt").json()
    chk("PC di prima: l'editor apre e salva", "impronta" not in d and ed(azione="salva", percorso="v.txt", contenuto="q\n").status_code == 200 and testo("v.txt") == "q\n", d)
    chk("PC di prima: «Modifiche»", any(x["percorso"] == "v.txt" for x in mod().json()["file"]))
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO A POSTO" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
