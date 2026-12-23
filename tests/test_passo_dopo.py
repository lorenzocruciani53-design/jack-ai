"""Finito un lavoro Jack propone il passo dopo (app/passo_dopo.py), in tutto Jack e non solo coi disegni (23/12/2026:
«ha finito di farlo e dopo non mi viene piu' niente... tutto Jack in generale, ma argomentato»).

- un file, un'immagine o una ricerca finiti senza una proposta dell'AI ricevono quella pronta, spiegata e con tre pulsanti;
- mai doppia, mai se l'AI ha gia' chiesto qualcosa, mai a voce o in un'altra lingua, mai due volte nella stessa chat;
- toccato «Sì», anche l'AI di riserva riceve lo strumento per farlo davvero;
- le parole dell'utente sulla qualita' e sul salvataggio dei disegni (app/disegni_chat.py)."""
import os
import pathlib
import re
import sys

_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", SECRET_KEY="t", JACK_SENZA_CORNICE="1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app import config, disegni_chat, passo_dopo, ragionamento, richieste_leggere, strumenti_ai  # noqa: E402

assert not config.SUPABASE_URL
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


def stato(media=(), fatti=(), **altro):
    q = ragionamento.Quaderno("prova")
    for nome, riuscito in fatti:
        q.registra(nome, {"prompt": "x"}, {True: "fatto", False: "Errore: non riuscito"}.get(riuscito, riuscito))
    return {"pulsanti": True, "prefs": {}, "media": list(media), "quaderno": q, "messages": [], **altro}


def scelta(testo):
    """(domanda, opzioni) dell'ultimo blocco di pulsanti, letti come fa la pagina (static/interattivi.js)."""
    m = re.search(r"```scelta\n(.*?)\n```\s*\Z", testo, re.S)
    righe = m.group(1).split("\n") if m else [""]
    return righe[0], [r[2:] for r in righe[1:]]


# ---------------------------------------------------------------- un lavoro finito per tipo
CASI = {
    "pptx": (stato(["u/a.pptx"], [("crea_presentazione", True)]), "discorso", "crea_presentazione"),
    "docx": (stato(["u/a.docx"], [("crea_file", True)]), "PDF", "crea_file"),
    "xlsx": (stato(["u/a.xlsx"], [("crea_file", True)]), "numeri", None),
    "pdf": (stato(["u/a.pdf"], [("crea_file", True)]), "Word", "crea_file"),
    "immagine": (stato(["u/a.png"], [("genera_immagine", True)]), "verticale", "genera_immagine"),
    "ricerca": (stato([], [("ricerca_approfondita", True)], fonti=[{"url": "https://esempio.it"}]), "documento", "crea_file"),
}
TUTTI = [t for nome in dir(strumenti_ai) if nome.startswith("TOOLS") for t in (getattr(strumenti_ai, nome) if isinstance(getattr(strumenti_ai, nome), list) else [])]
NOMI = {t["function"]["name"] for t in TUTTI if isinstance(t, dict) and "function" in t}
for tipo, (s, parola, strumento) in CASI.items():
    detto = "Ecco fatto, tutto pronto." + (" Ho trovato questo." * 40 if tipo == "ricerca" else "")
    testo = passo_dopo.aggiungi(s, detto)
    domanda, opzioni = scelta(testo)
    spiega = testo[len(detto):testo.index("```scelta")].strip()
    chk(f"{tipo}: proposta spiegata, con la domanda e tre pulsanti", testo.startswith(detto + "\n\n") and parola in testo
        and domanda.endswith("?") and len(opzioni) == 3 and opzioni[0].startswith("Sì, ") and opzioni[-1] == passo_dopo.NO and len(spiega) > 60, testo)
    chk(f"{tipo}: pulsanti corti, che stanno su un telefono", all(len(o) <= 45 for o in opzioni), opzioni)
    if strumento:
        chat = [{"role": "user", "content": "fammelo"}, {"role": "assistant", "content": testo}, {"role": "user", "content": opzioni[0]}]
        dati = {t["function"]["name"] for t in richieste_leggere._strumenti_per_riserve(chat, TUTTI) or []}
        chk(f"{tipo}: toccato «{opzioni[0]}» Jack ha in mano {strumento}", strumento not in NOMI or strumento in dati, sorted(dati))

# ---------------------------------------------------------------- dove non deve comparire
DOCX = ["u/a.docx"], [("crea_file", True)]
uguale = lambda s, t="Ecco il documento, l'ho scritto in due pagine.": passo_dopo.aggiungi(s, t) == t  # noqa: E731
chk("a voce o in un lavoro in sottofondo (senza pulsanti): niente", uguale(stato(*DOCX, pulsanti=False)))
chk("app o chat in un'altra lingua: niente frasi in italiano", uguale(stato(*DOCX, prefs={"lingua_app": "en"})) and uguale(stato(*DOCX, prefs={"lingua": "fr"})))
chk("l'AI ha gia' fatto la sua domanda: non se ne aggiunge un'altra", uguale(stato(*DOCX), "Ecco il documento. Vuoi che lo accorci?"))
chk("anche se dopo la domanda c'e' il file", uguale(stato(*DOCX), "Ecco. Lo accorcio?\n\n[📎 Relazione.docx](/media/u/a.docx)"))
for blocco in ("scelta", "suggerimenti", "quiz"):
    chk(f"ci sono gia' dei pulsanti ({blocco}): niente doppioni", uguale(stato(*DOCX), f"Ecco.\n\n```{blocco}\nQuale?\n- Uno\n- Due\n```"))
prima = passo_dopo.aggiungi(stato(*DOCX), "Ecco il documento.")
chk("proposta gia' fatta in questa chat: non si ripete", uguale(stato(*DOCX, messages=[{"role": "assistant", "content": prima}, {"role": "user", "content": "no"}])))
chk("una chiacchiera senza lavori: niente", uguale(stato()))
chk("un'immagine non riuscita, o solo trovata: niente", uguale(stato(["u/a.png"], [("genera_immagine", False)])) and uguale(stato(["u/a.png"], [("ricerca_web", True)])))
lunga = "Ho trovato questo. " * 40 + "Fine."
chk("una ricerca non fatta (domanda privata, niente fonti) o finita in due righe: niente", uguale(stato([], [("ricerca_approfondita",
    "NON CERCATO: e' una domanda privata")], fonti=[{"url": "x"}]), lunga) and uguale(stato([], [("ricerca_approfondita", True)]), lunga)
    and uguale(stato([], [("ricerca_approfondita", True)], fonti=[{"url": "x"}]), "Non ho trovato niente di sicuro."))
chk("una risposta vuota resta vuota", passo_dopo.aggiungi(stato(*DOCX), "") == "")

# le foto e i file vanno prima dei pulsanti
con = passo_dopo.con_i_media("Fatto.\n\n```scelta\nLo salvo?\n- Sì\n- No\n```", "\n\n![media](/media/x.png)")
chk("la foto sopra, la domanda per ultima", con.index("![media]") < con.index("```scelta") and scelta(con) == ("Lo salvo?", ["Sì", "No"]), con)
chk("senza pulsanti la foto resta in fondo", passo_dopo.con_i_media("Fatto.", "\n\n![media](/media/x.png)") == "Fatto.\n\n![media](/media/x.png)")
chk("senza media non cambia niente", passo_dopo.con_i_media("Fatto.\n\n```scelta\nLo salvo?\n- Sì\n- No\n```", "").endswith("- No\n```"))

# ---------------------------------------------------------------- la qualita' detta a parole
for frase, attesa in (
    ("disegnami questa foto in Paint", ""), ("ricopiami queste due foto su paint", ""), ("copia la Vespa e la Dodge in Paint", ""),
    ("falla identica alla foto", "alto"), ("deve essere uguale", "alto"), ("ricopiala tale e quale", "alto"), ("falla precisa", "alto"),
    ("disegnala con tanti dettagli, al massimo dettaglio", "massimo"), ("qualità massima, anche se ci metti tanto", "massimo"),
    ("falla veloce", "basso"), ("disegnala velocemente", "basso"), ("fammi uno schizzo della foto", "basso"), ("dettaglio basso va bene", "basso"),
    ("dettaglio medio", "medio"), ("non farla veloce, falla precisa", "alto"), ("non mi serve veloce", ""), ("senza fretta, identica", "alto"),
    ("non veloce ma precisa", "alto"), ("non troppo veloce", ""), ("con calma, senza dettagli bassi, falla identica", "alto"),
    ("draw it fast", "basso"), ("an exact copy", "alto"), ("", ""), (None, ""),
):
    chk(f"«{frase}» -> {attesa or 'da chiedere'}", disegni_chat.detta(frase) == attesa, disegni_chat.detta(frase))

# ---------------------------------------------------------------- cosa risponde l'utente alla proposta di salvare
DUE = [{"id": "1", "pc": "p", "nome": "Vespa 50 Special", "file": ""}, {"id": "2", "pc": "p", "nome": "Generale Lee", "file": ""}]
UNO = DUE[:1]
detto2, detto1 = disegni_chat.proposta(DUE), disegni_chat.proposta(UNO)
domanda, opzioni = scelta(detto2)
chk("la proposta spiega: cosa succede se non salvi, dove, con che nomi", all(p in detto2 for p in (
    "chiudendo Paint si perdono", "Immagini › Disegni di Jack", "«Vespa 50 Special» e «Generale Lee»")) and len(opzioni) == 3, detto2)
for frase, di_jack, voci, attesa in (
    (opzioni[0], detto2, DUE, ("salva", [])), (opzioni[1], detto2, DUE, ("nomi", [])), (opzioni[2], detto2, DUE, ("lascia", [])),
    (scelta(detto1)[1][0], detto1, UNO, ("salva", [])), (scelta(detto1)[1][1], detto1, UNO, ("nomi", [])), (scelta(detto1)[1][2], detto1, UNO, ("lascia", [])),
    ("sì", detto2, DUE, ("salva", [])), ("ok grazie", detto2, DUE, ("salva", [])), ("salvali", "", DUE, ("salva", [])),
    ("sì salvali sul computer", detto2, DUE, ("salva", [])), ("sì", "Vuoi un caffè?", DUE, ("", [])), ("sì", detto2, [], ("", [])),
    ("Vespa e Generale", disegni_chat.chiedi_nomi(DUE), DUE, ("salva", ["Vespa", "Generale"])),
    ("chiamali «Vespa bianca» e «Dodge»", disegni_chat.chiedi_nomi(DUE), DUE, ("salva", ["Vespa bianca", "Dodge"])),
    ("La mia Vespa", disegni_chat.chiedi_nomi(UNO), UNO, ("salva", ["La mia Vespa"])),
    ("che nomi mi consigli?", disegni_chat.chiedi_nomi(DUE), DUE, ("", [])), ("solo uno", disegni_chat.chiedi_nomi(DUE), DUE, ("", [])),
    ("rifai la prima più grande", detto2, DUE, ("", [])), ("salva l'appuntamento di domani", detto2, DUE, ("", [])),
    ("no, prima cambia il colore della seconda e poi salvala con un nome diverso", detto2, DUE, ("", [])),
):
    chk(f"«{frase}» -> {attesa[0] or 'ci pensa l’AI'}", disegni_chat.intenzione(frase, di_jack, voci) == attesa, disegni_chat.intenzione(frase, di_jack, voci))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
