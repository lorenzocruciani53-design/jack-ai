"""La dieta (22/12/2026): a ogni messaggio il modello riceve solo gli strumenti e le istruzioni che servono (app/dieta.py).

Prima anche «ciao» portava 38 strumenti e 21.000 caratteri di istruzioni. Qui si controlla che la richiesta sia leggera, ma
soprattutto che niente di importante sparisca: le regole (non mentire, sicurezza, chi e' Jack), la memoria dell'utente, il
Team, gli strumenti giusti per la domanda, e la strada per chiedere quelli che non ci sono.
Niente AI ne' servizi veri: tutte le chiavi vuote prima di importare app."""
import asyncio
import json
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update({k: "" for k in (
    "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "DATI_LOCALI",
    "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "VAPID_PRIVATE_KEY_PEM", "VAPID_PUBLIC_KEY", "VAPID_CONTACT_EMAIL",
    "EMAIL_MITTENTE", "ADMIN1_USERNAME", "ADMIN1_PASSWORD_HASH", "ADMIN2_USERNAME", "ADMIN2_PASSWORD_HASH", "ANTHROPIC_API_KEY",
    "MISTRAL_API_KEY", "JACK_PERSONALE", "FIREBASE_SERVICE_ACCOUNT", "RESEND_API_KEY", "STRIPE_SECRET_KEY", "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY", "BRAVE_API_KEY", "SMTP_HOST")})
os.environ.update(SECRET_KEY="t", OPENROUTER_API_KEY="finta", JACK_SENZA_CORNICE="1", JACK_DIETA="1")
sys.path.insert(0, str(RADICE))

from app import ai_router, connettori_strumenti, dieta, istruzioni, quotidiano, squadra, storage, team_jack  # noqa: E402

ok = True


def chk(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


TUTTI = [*ai_router.TOOLS, squadra.STRUMENTO, *quotidiano.STRUMENTI]
CON_APP = [*TUTTI, *(x for g in connettori_strumenti.STRUMENTI.values() for x in g), *team_jack.STRUMENTI]
NOVITA = ai_router.novita_per("ciao", [])
SISTEMA = (ai_router.SYSTEM_PROMPT + NOVITA + "\n\nCOSA SAI DI TE UTENTE:\n- è allergico alle noci"
           "\n\nJACK TEAM: l'utente è titolare del Team «Idraulica Rossi».")


def dieta_di(testo, tools=TUTTI, prima=(), su_jack=False, sistema=SISTEMA):
    m = [{"role": "system", "content": sistema}, *prima, {"role": "user", "content": testo}]
    copia = json.dumps([m, tools], ensure_ascii=False)
    mm, tt = dieta.richiesta(m, tools, su_jack)
    assert json.dumps([m, tools], ensure_ascii=False) == copia, "la richiesta vera non si tocca"
    return mm[0]["content"], [t["function"]["name"] for t in tt or []], tt or []


def peso(testo, tools):
    return len(testo) + len(json.dumps(tools, ensure_ascii=False))


# ---------------------------------------------------------------- gli strumenti
intera = peso(SISTEMA, TUTTI)
istr, nomi, tt = dieta_di("ciao")
chk("un saluto: nessuno strumento, un quinto del peso", not nomi and peso(istr, tt) < intera / 4, (nomi, peso(istr, tt), intera))
chk("«grazie mille», «ok perfetto»: anche", not dieta_di("grazie mille!")[1] and not dieta_di("ok perfetto")[1])
# Per «correggi: Ciao Paola…» un'AI ha creato quattro file uguali (24/12/2026).
_da_sistemare = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": "correggi: Ciao Paola, non o ancora ricevuto il pacco che mi ai spedito"}]
chk("un testo solo da sistemare: nessuno strumento", dieta.richiesta(_da_sistemare, TUTTI, False, True)[1] is None and dieta.richiesta(_da_sistemare, TUTTI, False, False)[1], dieta.richiesta(_da_sistemare, TUTTI, False, True)[1])
chk("un file di solo testo si crea a chi chiede un file", dieta.VUOLE_UN_FILE.search("salvalo in un file txt") and dieta.VUOLE_UN_FILE.search("voglio scaricarlo") and not dieta.VUOLE_UN_FILE.search("correggi: Ciao Paola, come stai?"))
domanda_di_jack = [{"role": "user", "content": "devo chiamare il dentista"},
                   {"role": "assistant", "content": "Vuoi che ti crei un promemoria per domani alle 9?"}]
chk("«ok» a una domanda di Jack non è un saluto: gli strumenti ci sono", "crea_promemoria" in dieta_di("ok", prima=domanda_di_jack)[1])
offerta = [{"role": "user", "content": "devo chiamare il dentista"},
           {"role": "assistant", "content": "Capito. Se vuoi ti creo un promemoria per domani alle 9."}]
chk("«ok» a un'offerta senza punto di domanda: anche", "crea_promemoria" in dieta_di("ok", prima=offerta)[1], dieta_di("ok", prima=offerta)[1])
rimandato = [{"role": "user", "content": "segnalo tra le mie cose"}, {"role": "assistant", "content": "Fatto!"}]
chk("rimandato a farlo davvero: gli strumenti ci sono tutti", len(dieta_di(
    "(Controllo automatico di Jack, non dell'utente) Hai scritto «Fatto!», ma nessuno strumento ha fatto questa cosa.", prima=rimandato)[1]) == len(TUTTI))

istr, nomi, tt = dieta_di("spiegami la fotosintesi in modo semplice")
chk("una domanda qualsiasi: meno di metà del peso", peso(istr, tt) < intera / 2, (peso(istr, tt), intera))
chk("cercare, leggere un link, i conti e la memoria ci sono sempre", dieta.SEMPRE - {"leggi_allegato"} <= set(nomi), nomi)
chk("promemoria, immagini e registro anche, in breve", {"crea_promemoria", "genera_immagine", "registra_nel_registro"} <= set(nomi), nomi)
breve = next(t for t in tt if t["function"]["name"] == "crea_promemoria")
vera = next(t for t in TUTTI if t["function"]["name"] == "crea_promemoria")
chk("in breve: gli stessi dati, la spiegazione corta", breve["function"]["parameters"]["properties"].keys() ==
    vera["function"]["parameters"]["properties"].keys() and len(json.dumps(breve)) < len(json.dumps(vera)) * 0.7)
chk("se la domanda lo richiama, la spiegazione è intera", vera in dieta_di("ricordami domani alle 9 di chiamare Luca")[2])

GIUSTI = [("che tempo fa a Roma?", "meteo"), ("fammi una presentazione su Roma antica", "crea_presentazione"), ("portami a casa", "naviga"),
          ("dove ho messo le chiavi della cantina?", "cerca_cosa"), ("interrogami sui verbi inglesi", "ripasso"),
          ("caro diario, oggi ho litigato con Anna", "scrivi_diario"), ("quanto vale Apple in borsa?", "prezzo_finanziario"),
          ("elimina le chat vecchie", "elimina_chat"), ("creami un giochino per gli amici", "pubblica_app"),
          ("chiamami tra 10 minuti", "chiamami"), ("preparami un pdf con la ricetta", "crea_file"), ("che ore sono a Tokyo?", "data_ora"),
          ("ho mail nuove?", "posta_cerca"), ("sono libero venerdì pomeriggio?", "calendario_eventi"), ("che preventivi sono in attesa?", "team_documenti"),
          ("cerca il contratto su Drive", "file_cerca"), ("metti un po' di musica", "musica")]
for q, serve in GIUSTI:
    n = dieta_di(q, CON_APP)[1]
    chk(f"lo strumento giusto c'è: «{q}» → {serve}", serve in n, n)
    chk("  e sono meno della metà di tutti", len(n) <= len(CON_APP) / 2, len(n))

# Una domanda e basta: poche regole e quattro strumenti. Sulle stesse 80 domande 58 risposte giuste contro 55, con quasi la meta' da leggere (24/12/2026).
def corta(testo, tools=TUTTI, prima=(), su_jack=False):
    mm, tt = dieta.richiesta([{"role": "system", "content": SISTEMA}, *prima, {"role": "user", "content": testo}], tools, su_jack, False, True)
    return mm[0]["content"], [t["function"]["name"] for t in tt], tt


istr2, nomi2, tt2 = corta("ogni quanto si cambia il filtro della cappa?")
chk("una domanda e basta: cercare, leggere una pagina, i conti, la memoria e l'elenco degli altri", set(nomi2) == {"ricerca_web", "leggi_pagina_web", "calcola", "ricorda_informazione", dieta.ALTRI}, nomi2)
_dove = (pathlib.Path(__file__).resolve().parents[1] / "app" / "ai_router.py").read_text(encoding="utf-8")
chk("con un file in chat gli strumenti restano: niente richiesta corta", "_ha_allegati(history, user_message)" in _dove.split("_UNA_DOMANDA.set(", 1)[1].split("_BASTA_SCRIVERE.set(", 1)[0])
chk("  pesa molto meno", peso(istr2, tt2) < 0.65 * peso(*dieta_di("ogni quanto si cambia il filtro della cappa?")[::2]), (peso(istr2, tt2), peso(*dieta_di("ogni quanto si cambia il filtro della cappa?")[::2])))
chk("  ma non mentire resta", "NON MENTIRE MAI" in istr2 and istr2.count("COME RAGIONI") == 1, istr2[:400])
_guida = [p.strip() for p in istruzioni.guida_jack("non riesco a entrare in Jack").split("\n\n") if p.strip()]
_resta = [p[:40] for p in _guida if not p.startswith(dieta._NON_PER_UNA_DOMANDA)]
chk("  la guida di Jack, rimasta da una domanda di prima, va via tutta (un paragrafo nuovo si aggiunge in dieta._NON_PER_UNA_DOMANDA)", len(_guida) > 4 and not _resta, _resta)
for q, serve in GIUSTI:
    n = corta(q, CON_APP)[1]
    chk(f"  lo strumento giusto c'è anche così: «{q}» → {serve}", serve in n, n)
for q in ("che piano ho?", "mi puoi chiamare domani mattina?", "quanti messaggi mi restano oggi?", "come collego gmail?", "ricordi come mi chiamo?", "puoi usare il mio pc?", "le mie chat sono private?"):
    chk(f"  se forse parla di Jack resta tutto: «{q}»", "crea_promemoria" in corta(q)[1], corta(q)[1])
for q in ("mi sai dire quanto cuoce il farro?", "secondo te conviene il mutuo a tasso fisso?", "ciao, mi spieghi la fotosintesi? grazie"):
    chk(f"  le formule di cortesia non contano: «{q}»", "crea_promemoria" not in corta(q)[1], corta(q)[1])
chk("  un «sì» a una proposta di Jack ha i suoi strumenti", "crea_promemoria" in corta("ok", prima=domanda_di_jack)[1], corta("ok", prima=domanda_di_jack)[1])

altri = next(t for t in dieta_di("spiegami la fotosintesi")[2] if t["function"]["name"] == dieta.ALTRI)
fuori = {t["function"]["name"] for t in TUTTI} - set(dieta_di("spiegami la fotosintesi")[1])
chk("«altri_strumenti» nomina tutti quelli rimasti fuori", all(n in altri["function"]["description"] for n in fuori), fuori)
chk("con pochi strumenti non si taglia niente", dieta_di("spiegami", TUTTI[:10])[1] == [t["function"]["name"] for t in TUTTI[:10]])

usati = [{"role": "user", "content": "scrivilo"}, {"role": "assistant", "content": None, "tool_calls": [
    {"id": "1", "function": {"name": "esito_scheda", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "1", "content": "ok"}]
chk("uno strumento già usato in questa richiesta resta", "esito_scheda" in dieta_di("vai avanti", prima=usati)[1])
chk("chiesti con «altri_strumenti»: al passo dopo ci sono", {"scrivi_diario", "naviga"} <= set(dieta_di("continua", prima=[
    {"role": "user", "content": "x"}, {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "function": {
        "name": dieta.ALTRI, "arguments": json.dumps({"nomi": ["scrivi_diario", "naviga"]})}}]},
    {"role": "tool", "tool_call_id": "1", "content": "ok"}])[1]))
chk("«altri_strumenti» con un nome giusto spiega cosa fa e che non è ancora fatto",
    "naviga (" in dieta.dai_altri({"nomi": ["naviga"]}, TUTTI) and "Non hai ancora fatto niente" in dieta.dai_altri({"nomi": ["naviga"]}, TUTTI))
chk("«altri_strumenti» con le parole al posto dei nomi", "scrivi_diario" in dieta.dai_altri({"nomi": ["segnare nel diario"]}, TUTTI))
chk("«altri_strumenti» con un nome inventato: lo dice", "Nessuno strumento" in dieta.dai_altri({"nomi": ["xyzzy"]}, TUTTI))

# ---------------------------------------------------------------- le istruzioni
REGOLE = ("NON MENTIRE MAI", "per l'utente tu sei solo Jack", "Rispondi in italiano", "è allergico alle noci", "JACK TEAM: l'utente è titolare")
for q in ("ciao", "spiegami la fotosintesi", "che tempo fa a Roma?", "conviene un ETF?", "disegna un drago"):
    istr = dieta_di(q)[0]
    chk(f"le regole, la memoria e il Team restano: «{q}»", all(r in istr for r in REGOLE), [r for r in REGOLE if r not in istr])
chk("la sicurezza resta in ogni domanda vera", all("candeggina + ammoniaca" in dieta_di(q)[0] for q in ("spiegami la fotosintesi", "come pulisco il forno?")))
chk("la finanza solo se si parla di soldi", "FINANZA." in dieta_di("conviene un ETF o un fondo?")[0] and "FINANZA." not in dieta_di("che film guardo?")[0])
chk("le immagini solo se servono", "IMMAGINI E VIDEO." in dieta_di("disegna un drago")[0] and "IMMAGINI E VIDEO." not in dieta_di("che film guardo?")[0])
tutte = ai_router.SYSTEM_PROMPT + ai_router.novita_per("cosa sai fare?", [])
istr = dieta_di("cosa sai fare?", sistema=tutte, su_jack=True)[0]
chk("«cosa sai fare?»: la guida c'è, non tutte le novità", "COSA SAI FARE" in istr and len(istr) <= 24_500 < len(tutte), (len(istr), len(tutte)))
S = dieta.solo_sue
NOTA = "\n\n[Dal manuale di Jack: fatti controllati.\n- Sito gratis: si carica il file, poi b = a[:] e [h]:mm.]"
chk("le note dell'app non sono parole sue", S("posso portare il cane al mare?" + NOTA + "\n\n[COME SCRIVERE LA RISPOSTA: ...]") == "posso portare il cane al mare?"
    and S("guarda" + NOTA + "\n\n[FOTO ALLEGATE dall'utente: una]") == "guarda\n\n[FOTO ALLEGATE dall'utente: una]" and S("spiega\n\n[sezione]\nx = 1") == "spiega\n\n[sezione]\nx = 1")
chk("e una scheda che parla di siti e file non porta quegli strumenti", dieta.domanda([{"role": "user", "content": "posso portare il cane al mare?" + NOTA}]).strip() == "posso portare il cane al mare?")
chk("i titoli degli argomenti ci sono ancora nelle istruzioni", all(t in ai_router.SYSTEM_PROMPT for t in (
    "\n\nRICERCA SUL WEB.", "\n\nCONTI, ORA, METEO E PREZZI.", "\n\nFINANZA.", "\n\nLINK, MEMORIA E CHAT PASSATE.", "\n\nIMMAGINI E VIDEO.")))

# ---------------------------------------------------------------- una chat intera, con un modello finto
giri = []


def chiama(nome, **argomenti):
    return {"content": None, "tool_calls": [{"id": f"c{len(giri)}", "type": "function",
                                             "function": {"name": nome, "arguments": json.dumps(argomenti, ensure_ascii=False)}}]}


copione = []


async def openrouter_finto(messages, model, tools, *a, **k):
    if tools is None and "titolo" in str(messages[0].get("content"))[:300].lower():
        return {"choices": [{"message": {"content": "Titolo"}}]}
    giri.append({"nomi": [t["function"]["name"] for t in tools or []], "sistema": messages[0]["content"], "messaggi": list(messages)})
    passo = copione[min(len(giri), len(copione)) - 1]
    return {"choices": [{"message": passo() if callable(passo) else {"content": passo}}]}


async def nessun_parere(stato, content):
    return content


def chat(testo, *passi, **altro):
    giri.clear()
    copione[:] = passi
    return asyncio.run(ai_router.chat_completion([], testo, username="dieta", conv_id_corrente=cid, **altro))


cid = storage.crea_conversazione("dieta", None)["id"]
vero_or, vero_parere = ai_router._chiama_openrouter, ai_router._secondo_parere
ai_router._chiama_openrouter, ai_router._secondo_parere = openrouter_finto, nessun_parere
try:
    chat("ciao", "Ciao! Come posso aiutarti?")
    chk("chat vera, «ciao»: nessuno strumento", giri[0]["nomi"] == [], giri[0]["nomi"])
    esito = chat("oggi mi sento bene, è stato un bel lunedì con gli amici al mare",
                 lambda: chiama(dieta.ALTRI, nomi=["scrivi_diario"]),
                 lambda: chiama("scrivi_diario", testo="Bel lunedì al mare con gli amici", umore=8),
                 "Che bello!")
    chk("chiede il diario, al passo dopo ce l'ha e lo usa", len(giri) == 3 and "scrivi_diario" in giri[1]["nomi"], [g["nomi"] for g in giri])
    chk("la richiesta di strumenti non è un'azione nel registro", dieta.ALTRI not in str(esito.get("azioni")), esito.get("azioni"))
    chk("e non si vede tra i passaggi", dieta.ALTRI not in str(esito.get("passi")), esito.get("passi"))
    chat("raccontami qualcosa", lambda: chiama("elenca_promemoria"), "Non hai promemoria.")
    ultimo = giri[-1]["messaggi"][-1]
    chk("uno strumento chiamato senza averlo davanti funziona lo stesso", ultimo.get("role") == "tool" and "promemoria" in str(ultimo.get("content")).lower(),
        ultimo)
    esito = chat("ciao", "Usa altri_strumenti per questo. Ciao!")
    chk("il nome interno non arriva all'utente", dieta.ALTRI not in esito["reply"], esito["reply"])
    dieta.ACCESA = False
    chat("ciao", "Ciao!")
    chk("JACK_DIETA=0: come prima, tutti gli strumenti", len(giri[0]["nomi"]) > 30 and dieta.ALTRI not in giri[0]["nomi"], len(giri[0]["nomi"]))
finally:
    dieta.ACCESA = True
    ai_router._chiama_openrouter, ai_router._secondo_parere = vero_or, vero_parere

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
