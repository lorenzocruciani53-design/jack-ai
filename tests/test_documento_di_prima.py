"""Il documento appena fatto resta davanti all'AI nella risposta dopo (25/12/2026): «Ti riassumo i numeri?», «sì», e i numeri sono quelli del foglio. Prima li inventava.

    python tests/test_documento_di_prima.py
"""
import os
import pathlib
import re
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update({k: "" for k in (
    "SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "CEREBRAS_API_KEY", "NVIDIA_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN",
    "CLOUDFLARE_ACCOUNT_ID", "TAVILY_API_KEY", "BRAVE_API_KEY", "GITHUB_TOKEN", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "RESEND_API_KEY", "BREVO_API_KEY",
    "VAPID_PRIVATE_KEY", "VAPID_PUBLIC_KEY", "EMAIL_MITTENTE", "JACK_PERSONALE", "AMMINISTRATORI", "DATI_LOCALI", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_ACCOUNT_ID")})
os.environ.update(SECRET_KEY="t", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_documento_"))
os.chdir(tempfile.mkdtemp())

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router as R, attachments, documento_di_prima as P, media, passo_dopo, piani, presentazioni, strumento_giusto, strumenti_ai  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:1500]}"))


piani.ammette = lambda _u, _c: True
piani._senza_limiti = lambda _u: True


def parla(testo, risposte, storia=(), vocale=False):
    """-> (la risposta di Jack, le istruzioni che ha letto l'AI a ogni giro)"""
    coda, lette = list(risposte), []

    async def modello(messages, model, tools=None, **k):
        lette.append(str(messages[0].get("content")))
        r = coda.pop(0) if coda else "Fatto."
        if isinstance(r, str):
            return {"choices": [{"message": {"role": "assistant", "content": r}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
            {"id": f"t{len(lette)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a, ensure_ascii=False)}} for i, (n, a) in enumerate(r)]}}]}
    vero, R._chiama_con_riserve = R._chiama_con_riserve, modello
    try:
        esito = asyncio.run(R.chat_completion(list(storia), testo, username="mario", conv_id_corrente="c1", vocale=vocale))
    finally:
        R._chiama_con_riserve = vero
    return esito["reply"], lette


RIGHE = [["Data", "Negozio", "Importo"], ["14/12/2026", "Vivaio Pontino", "132,75"], ["21/11/2026", "Libreria Anita", "57,00"], ["06/12/2026", "Pasticceria Serra", "18,40"]]
PRIMA = "Fammi un foglio Excel con queste tre spese: 14/12/2026 Vivaio Pontino 132,75; 21/11/2026 Libreria Anita 57,00; 06/12/2026 Pasticceria Serra 18,40"
r, _ = parla(PRIMA, [[("crea_file", {"formato": "excel", "titolo": "Spese", "fogli": [{"nome": "Spese", "righe": RIGHE}]})], "Ecco il foglio con le tre spese."])
ver(re.search(r"/media/\S+\.xlsx", r), "il foglio c'e', col pulsante", r)
STORIA = [{"role": "user", "content": PRIMA}, {"role": "assistant", "content": r}]
proposte = [p[k] for che, p in passo_dopo._PROPOSTE.items() if che in ("pptx", "docx", "xlsx", "pdf") for k in (2, 3)]
r2, lette = parla("Sì, riassumi i numeri", ["Tre spese per 208,15 euro."], STORIA)
ver("Vivaio Pontino | 132.75" in lette[0] and "Libreria Anita | 57" in lette[0] and "QUELLO CHE C'E' SCRITTO NEL DOCUMENTO" in lette[0], "«Sì, riassumi i numeri»: l'AI ha davanti quelli veri", lette[0][-1500:])
r2, lette = parla("Sì, procedi.", ["Tre spese."], STORIA)
ver("Vivaio Pontino" in lette[0].split("QUELLO CHE C'E' SCRITTO")[-1] and "QUELLO CHE C'E' SCRITTO NEL DOCUMENTO" in lette[0], "anche con un «sì» e basta")
r2, lette = parla("che tempo fa domani a Latina?", ["Domani sereno."], STORIA)
ver(all("QUELLO CHE C'E' SCRITTO NEL DOCUMENTO" not in x for x in lette), "se parla d'altro non c'entra")
_, lette = parla("sì, riassumi i numeri", ["Tre spese."], STORIA, vocale=True)
ver(lette and "Vivaio Pontino | 132.75" in lette[0], "anche a voce", lette[:1] and lette[0][-900:])
for detto in proposte:
    ver(P.riguarda(detto), f"la proposta «{detto}» riguarda il documento")
for detto, si in (("togli la seconda riga", True), ("fammelo in pdf", True), ("traducilo in inglese", True), ("rendila più formale", True), ("mandala a Marta", True), ("quanto fa il totale?", True), ("ok", True), ("make it shorter", True),
                  ("Resúmelo", True), ("grazie mille!", False), ("che ore sono?", False), ("chi ha vinto ieri sera?", False), ("domani piove?", False), ("raccontami una barzelletta", False)):
    ver(P.riguarda(detto) is si, f"riguarda il documento: {detto} -> {si}")

# ---- la lettera: il PDF parte dalle stesse parole
LETTERA = "Spett.le Fit Verdolini\nvia Roma 12, Sabaudia\n\nOggetto: disdetta della tessera n. 4471\n\nIo sottoscritto Piero Serra comunico la disdetta dal 31 gennaio.\n\nCordiali saluti\nPiero Serra"
r, _ = parla("Scrivimi in Word la lettera di disdetta per la palestra", [[("crea_file", {"formato": "word", "titolo": "Disdetta", "sezioni": json.dumps([{"titolo": "", "testo": LETTERA}])})], "Ecco la lettera."])
u = re.search(r"/media/\S+?\.docx", r)
testo = attachments.estrai_testo(media.ottieni_media(u[0].rsplit("/", 1)[-1], "mario")[1], media.ottieni_media(u[0].rsplit("/", 1)[-1], "mario")[0])[0] if u else ""
ver("tessera n. 4471" in testo and "Piero Serra" in testo, "le parti del documento scritte come testo valgono lo stesso", (r, testo))
storia = [{"role": "user", "content": "Scrivimi la lettera"}, {"role": "assistant", "content": r}]
_, lette = parla("Sì, fammi anche il PDF", ["Ecco."], storia)
sotto = lette[0].split("QUELLO CHE C'E' SCRITTO NEL DOCUMENTO")[-1]
ver("tessera n. 4471" in sotto and "Piero Serra comunico la disdetta dal 31 gennaio" in sotto and "\n\n" not in sotto.split("=== fine del documento")[0], "la lettera e' davanti all'AI, in un paragrafo solo", sotto[:900])
dopo = [*storia, {"role": "user", "content": "grazie"}, {"role": "assistant", "content": "Prego!"}]
_, lette = parla("adesso fammela in PDF", ["Ecco."], dopo)
ver("tessera n. 4471" in lette[0], "anche due messaggi dopo, se ne parla")
_, lette = parla("sì", ["Dimmi."], dopo)
ver("QUELLO CHE C'E' SCRITTO NEL DOCUMENTO" not in lette[0], "ma un «sì» che risponde ad altro no")
lontano = [*dopo, *[{"role": k, "content": "parliamo d'altro"} for k in ("user", "assistant") * 3]]
ver(P.ultimi(lontano) == [], "dopo un po' non e' piu' quello di cui si parla")

# ---- quello che non si legge non si inventa, e quello degli altri non si apre
n = asyncio.run(P.nota([{"role": "assistant", "content": "Ecco: [📎 Scarica](/media/0123456789abcdef0123456789abcdef.xlsx)"}], "sì, riassumi i numeri", "mario"))
ver("NON lo sai" in n and "non inventarlo" in n, "se non si rilegge, l'AI lo sa", n)
n = asyncio.run(P.nota(STORIA, "sì, riassumi i numeri", "luisa"))
ver("Vivaio" not in n, "il documento di un altro non si apre", n)
lungo = [{"titolo": "", "testo": "\n".join(f"riga numero {i} del contratto" for i in range(2000))}]
r, _ = parla("Fammi il contratto in Word", [[("crea_file", {"formato": "word", "titolo": "Contratto", "sezioni": lungo})], "Ecco."])
n = asyncio.run(P.nota([{"role": "assistant", "content": r}], "accorcialo", "mario"))
ver(len(n) < P.TESTO + 1500 and "continua: sono" in n, "un documento lungo: l'inizio, e si dice che continua", (len(n), n[-300:]))
pres = presentazioni.crea("Il lago", [{"titolo": "Dove siamo", "punti": ["Sabaudia"]}], "")
u = media.salva_media("mario", presentazioni.TIPO, pres)
n = asyncio.run(P.nota([{"role": "assistant", "content": f"Ecco [📎 Scarica la presentazione]({u})"}], "Sì, scrivi cosa dire per ogni diapositiva", "mario"))
ver("Dove siamo" in n and "la presentazione" in n, "anche una presentazione", n)
ver(asyncio.run(P.nota([], "sì", "mario")) == "" and asyncio.run(P.nota(None, None, "")) == "" and asyncio.run(P.nota([{"role": "assistant", "content": "Ciao"}], "sì", "mario")) == "", "senza documenti non si aggiunge niente")

# ---- un elenco scritto come testo
crea = next(t for t in strumenti_ai.__dict__.values() if isinstance(t, list) and any(isinstance(x, dict) and (x.get("function") or {}).get("name") == "crea_file" for x in t))
crea = next(x for x in crea if x["function"]["name"] == "crea_file")
A = lambda **a: strumento_giusto.con_i_nomi_giusti("crea_file", a, [crea])  # noqa: E731
ver(A(formato="word", sezioni='[{"titolo": "", "testo": "ciao"}]')["sezioni"] == [{"titolo": "", "testo": "ciao"}], "«[{…}]» tra virgolette e' un elenco")
ver(A(formato="word", sezioni='{"titolo": "", "testo": "ciao"}')["sezioni"] == [{"titolo": "", "testo": "ciao"}], "una parte sola e' un elenco di una")
ver(A(formato="word", sezioni="Gentile signora,\nciao")["sezioni"] == [{"testo": "Gentile signora,\nciao"}], "un testo e' una parte del documento")
ver(A(formato="excel", fogli='[{"nome": "a", "righe": [["x"], [1]]}]')["fogli"][0]["righe"] == [["x"], [1]], "anche i fogli")
ver(A(formato="word", sezioni="[rotto")["sezioni"] == "[rotto" and A(formato="word", titolo="[x]")["titolo"] == "[x]", "quello che non si capisce resta com'e'")

print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
