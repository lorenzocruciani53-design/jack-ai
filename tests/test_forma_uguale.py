"""La stessa struttura con qualunque AI (22/12/2026, Lorenzo: «trovare un modo per fare si' che la struttura resta uguale»).

1. Ogni campo ha il suo modulo (formato.STAMPI), corto, che arriva accanto alla domanda solo quando il campo e' sicuro e
   l'utente non vuole un'altra forma.
2. uniforma() (server) mette in ordine quello che le AI scrivono comunque a modo loro.
3. L'app fa lo stesso mentre la risposta arriva (static/markdown.js): qui le due versioni si confrontano sugli stessi testi,
   nella pagina aperta con Chrome o Edge senza finestra. Senza browser questa parte si salta e lo dice.
Nessuna AI chiamata."""
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="")
from app import campi, formato

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else str(extra)[:700])
    ok &= bool(c)


# ------------------------------------------------------------------ 1. i moduli
ver(set(formato.STAMPI) == set(campi.CAMPI), "ogni campo ha il suo modulo")
lunghi = {c: len(formato.stampo(c, 2)) for c in campi.CAMPI}
ver(max(lunghi.values()) < 1260, "moduli corti: ne arriva uno solo a ogni messaggio", lunghi)
ver(all(formato.stampo(c, 1) == "" and formato.stampo(c, 0) == "" for c in campi.CAMPI), "campo non sicuro: nessun modulo (uno sbagliato e' peggio di niente)")
ver("```suggerimenti" in formato.stampo(campi.IDEE, 2) and "```suggerimenti" not in formato.stampo(campi.IDEE, 2, pulsanti=False)
    and "```suggerimenti" not in formato.stampo(campi.CHIACCHIERA, 2), "le proposte solo dove servono e dove l'app le disegna")
ver("dimezza" in formato.stampo(campi.IDEE, 2, "breve") and "spiega di piu'" in formato.stampo(campi.IDEE, 2, "dettagliato"),
    "chi vuole risposte brevi o dettagliate ha la stessa forma, piu' corta o piu' ricca")
corta, lunga = formato.stampo(campi.TRADUZIONE, 2), formato.stampo(campi.TRADUZIONE, 2, lungo=True)
ver("grassetto" in corta.split("\n", 3)[-1] and "```testo" in lunga and "```testo" not in corta, "una frase tradotta in grassetto, una mail in un blocco da copiare")
ver(formato.testo_lungo("e in inglese?", [{"role": "assistant", "content": "```testo\n" + "Gentile Mario, " * 20 + "\n```"}])
    and not formato.testo_lungo("come si dice buongiorno in inglese") and formato.testo_lungo("traduci: " + "una frase lunga " * 12), "si guarda cosa c'e' da tradurre")
NOMI_AI = ("claude", "gemini", "gpt", "grok", "llama", "mistral", "nemotron", "qwen", "openai", "anthropic", "gemma")
ver(not any(n in formato.stampo(c, 2).lower() for n in NOMI_AI for c in campi.CAMPI), "nessun nome di AI nei moduli")
for frase in ("rispondi solo sì o no: posso?", "fammi una tabella con i pro e i contro, in una tabella", "spiegamelo in una frase",
              "scrivilo in massimo 50 parole", "dimmelo brevemente", "fammi un quiz sulla storia", "voglio solo il numero"):
    ver(formato.vuole_altra_forma(frase), f"la forma la decide l'utente: {frase}")
for frase in ("riassumi in 4 punti", "dammi 5 idee regalo", "posso andare solo con la carta d'identità?", "come si fa il tiramisù",
              "mi conviene comprare o affittare?"):
    ver(not formato.vuole_altra_forma(frase), f"qui vale il modulo: {frase}")
ver(formato.vuole_un_quiz("fammi un quiz sui verbi") and formato.vuole_un_quiz("interrogami su Dante") and not formato.vuole_un_quiz("che tempo fa?"),
    "le istruzioni dei quiz solo a chi ne chiede uno")
ver(formato.vuole_un_quiz("fammene un altro", [{"role": "assistant", "content": "Ecco:\n```quiz\n? Uno\n```"}]), "anche a chi ne vuole un altro uguale")
ver("```quiz" not in formato.istruzioni(False, True, quiz=False) and "```quiz" in formato.istruzioni(False, True), "senza quiz le istruzioni sono piu' corte")

# Correggere un testo non e' scriverne uno: le AI piccole riscrivevano il messaggio, o rispondevano alla domanda che c'era dentro.
for frase in ("correggi gli errori: Qual'è il problema?", "Correggi questo messaggio: Ieri o incontrato Paolo", "mi correggi questa mail? Gentile dottoressa", "correggi",
              "ci sono errori di grammatica in questo testo? Spero che venghi", "correct my grammar: he don't like it"):
    ver(formato.da_correggere(frase), f"vuole il suo testo senza errori: {frase}")
for frase in ("correggi e rendila più formale: ciao prof", "riscrivi questo messaggio in modo più gentile: portami i soldi", "scrivi una mail al capo", "correggimi se sbaglio, Roma è del 753?",
              "ho fatto degli errori con lei, come recupero?", ""):
    ver(not formato.da_correggere(frase), f"vuole altro: {frase}")
correzione = formato.stampo(campi.TESTO, 2, correggere=True)
ver("testo corretto" in correzione and "Oggetto" not in correzione and "```testo" in correzione and "testo corretto" not in formato.stampo(campi.TESTO, 2)
    and formato.stampo(campi.IDEE, 2, correggere=True) == formato.stampo(campi.IDEE, 2), "le correzioni hanno la loro forma")
# Quello che l'AI scrive nell'elenco e ha lasciato nel testo lo corregge il programma; il resto non si tocca.
LUCA = "Correggi: Se vorresti venire ordiniamo la pizza, ce ne per tutti e non centra niente chi paga."
def corretto(domanda, testo, *elenco, blocco="testo"):
    fuori = formato.applica_correzioni(f"```{blocco}\n{testo}\n```\n\n" + "\n".join(elenco), domanda)
    ver(fuori.endswith("\n".join(elenco)) and fuori.count("```") == 2, "l'elenco e il riquadro restano com'erano", fuori)
    return fuori.split("\n")[1]
r = corretto(LUCA, "Se vorresti venire ordiniamo la pizza, ce n'è per tutti e non centra niente chi paga.", '- vorresti → volessi (dopo "se" ci vuole il congiuntivo)',
             "- ce ne per → ce n'è per: manca il verbo", "2. **centra** -> **c'entra** (con l'apostrofo)")
ver(r == "Se volessi venire ordiniamo la pizza, ce n'è per tutti e non c'entra niente chi paga.", "gli errori dell'elenco spariscono anche dal testo", r)
ANCHIO = "correggi: Domani vengo anchio, con te o con Ugo. A lui non gli serve la bici."
r = corretto(ANCHIO, "Domani vengo anch'io, con te o con Ugo. A lui non gli serve la bici.", "- io → anch'io", "- o → ho (verbo avere)", "- gli → (tolto)", "- bici → bicicletta / bicicletta da corsa",
             "- Ugo → Hugo o Ugo", "- moto → motorino", "- A lui non gli serve → A lui non serve (uno di troppo)", blocco="")
ver(r == "Domani vengo anch'io, con te o con Ugo. A lui non serve la bici.", "si cambia solo quello che e' sicuro", r)
r = corretto("correggi: vado a casa e poi a scuola a piedi", "vado a casa e poi a scuola a piedi", "- a → ha")
ver(r == "Vado a casa e poi a scuola a piedi", "una parola che c'e' piu' volte non si tocca", r)
ver(formato.applica_correzioni("Non ci sono errori.", LUCA) == "Non ci sono errori.", "senza riquadro non cambia niente")

# ------------------------------------------------------------------ 2. mettere in ordine
CASI = {
    "titoli diversi": "# Come funziona\nTesto.\n\n### Dettagli:\nAltro.\n\n#### 🌟 Extra\nFine.",
    "titoli che partono da ###": "### Uno\nTesto.\n\n#### Due\nTesto.",
    "titoli finti": "Prima frase.\n\n**Cosa serve:**\n- uova\n\n__Come si fa__\n1) Sbatti\n2) Cuoci",
    "titolo sottolineato": "Il risultato\n============\nTesto lungo qui.\n\n---\n\nAltro testo.",
    "elenchi": "Ecco cosa portare:\n\n• Acqua\n• Pane\n\n* Coperta\n+ Sedia\n\n1) Parti\n\n2) Arrivi",
    "emoji": "- 🌹 Rose rosse\n- ✅ Fatto\n- ⚠️ Attenzione\n- 👨‍👩‍👧 Famiglia",
    "certo ecco": "Certo! Ecco una mail per il tuo capo:\n\n```\nGentile Mario, ti scrivo per le ferie.\n**A presto**\n```",
    "certo e poi la risposta": "Certo! si conserva in frigo per due giorni.\n\nSe lo congeli dura un mese.",
    "certo che non e' di circostanza": "Certo che puoi farlo, ma con calma.\n\nPrima controlla.",
    "ecco con dentro qualcosa": "Ecco i tre regali che sceglierei, tutti sotto i 50 euro. Il primo è il migliore.\n\n1. Vaso",
    "ecco davanti a una foto": "Ecco qui:\n\n![media](/media/x.png)",
    "solo ecco": "Ecco qui:",
    "solo certo": "Certo.",
    "solo volentieri, e un separatore": "Volentieri!\n\n---\n",
    "solo certo che si'": "Certo che sì!\n\n",
    "frase di chiusura": "La risposta è 12.\n\nSono 28 alunni in tutto.\n\nFammi sapere se hai altre domande!",
    "chiusura in mezzo": "Uno.\n\nFammi sapere se hai dubbi su questo punto.\n\nDue.\n\nTre.",
    "chiusura in una risposta corta": "Mi dispiace.\n\nSe hai bisogno, sono qui.",
    "frase di chiusura dopo un elenco": "- uno\n- due\n\nSpero che ti sia utile!",
    # In fondo se ne va solo un convenevole, e in cima solo un'intestazione che non dice niente: queste righe sparivano, e l'utente non sapeva piu' che giorno, quante persone, chi chiamare (30/12/2026, trovate rileggendo)
    "in fondo il 118": "- Riposo\n- Acqua\n\nNon esitare a chiamare il 118 se compaiono vomito o vertigini.",
    "in fondo il pronto soccorso": "1. Misura la febbre\n2. Dagli da bere\n\nNon esitare ad andare al pronto soccorso se è molto assonnato, non beve o respira male.",
    "in fondo il numero verde": "- **Trasporto**: la rete\n- **Imposte**: IVA\n\nSe hai dubbi sulla bolletta, chiama il numero verde 800 123 456.",
    "in fondo una condizione": "- Prenota\n- Paga\n\nSe hai bisogno della carta entro pochi giorni, dillo allo sportello: danno un appuntamento urgente.",
    "in fondo il medico": "- uno\n- due\n\nSe hai dubbi, chiedi al medico.",
    "in fondo «chiedere aiuto»": "- uno\n- due\n\nNon esitare a chiedere aiuto.",
    "in fondo una domanda vera": "- Alba\n- Brina\n\nFammi sapere quale preferisci.",
    "in fondo, in inglese, il medico": "- one\n- two\n\nFeel free to call your doctor if it gets worse.",
    "frase di chiusura con la faccina": "- uno\n- due\n\nSe hai altre domande o vuoi approfondire un punto, chiedi pure! 😊",
    "frase di chiusura che offre chiarimenti": "- uno\n- due\n\nResto a disposizione per qualsiasi chiarimento.",
    "frase di chiusura in inglese": "- one\n- two\n\nLet me know if you have any other questions!",
    "in cima il giorno": "Ecco gli orari di domani, 31 dicembre:\n\n- **Mattina**: 8:30–13:00\n- **Pomeriggio**: chiusa",
    "in cima stasera": "Certo! Ecco che cosa c'è in programma stasera (cinema, data):\n\n- Il faro spento\n- Mare calmo",
    "in cima per quante persone": "Ecco gli ingredienti per 4 persone:\n\n- 400 g di pasta\n- 4 uova",
    "in cima per due adulti": "Ecco i prezzi per due adulti e un bambino:\n\n- 24 €\n- 7 €",
    "in cima il giorno, in inglese": "Here are tomorrow's opening times:\n\n- 8:30\n- 15:00",
    "in cima niente, in inglese": "Here are the times:\n\n- 8:30\n- 15:00",
    "in cima conta e basta": "Ecco 5 idee:\n\n- uno\n- due",
    "grassetti": "**Affitta**, perché **i costi** sono **alti**.\n- **Notaio**: circa **2.000 €** e `**kwargs`\n- Il **primo** e il **secondo**",
    "tabella": "| **Cosa** | **Costo** |\n|---|---|\n| **Casa** | 100 |\n\nFine.",
    "formule": r"Prima lo sconto: \(120 \times 0{,}30 = 36\).\n\n\[" "\n" r"x = \frac{120}{4} \cdot \sqrt{16}" "\n" r"\]" "\n\n" r"Quindi $$x^2 \approx 10^{3}$$ e \text{fine} al 20\%." .replace("\\n", "\n"),
    "non e' una formula": "Il file è in C:\\Users\\Marco\\times.txt e costa 5$ o 10$.",
    "codice intatto": "Ecco il codice:\n\n```python\n# commento\ndef f(**k):\n    return \"\\times\"  # **non** si tocca\n```\n\n## Come usarlo\nLancialo.",
    "comando senza linguaggio": "Lancia:\n\n```\nnpm install --save x\n```\nFatto.",
    "blocco testo": "```email\nOggetto: Ferie\n\nGentile [nome],\n**due giorni**, grazie.\n```",
    "suggerimenti": "Affitta.\n\n```suggerimenti\n- Quanto costa il notaio?\n- E se resto 8 anni?\n```",
    "il nome del blocco nella riga sotto": "Affitta.\n\n```\nsuggerimenti\n- Quanto costa il notaio?\n- E se resto 8 anni?\n```",
    "il nome del blocco storpiato": "Affitta.\n\n``` Suggestioni\n- Quanto costa il notaio?\n```\n",
    "una mail col nome nella riga sotto": "```\n**Testo:**\nOggetto: Ferie\n\nGentile Mario,\n**due giorni**, grazie.\n```\n\nVa bene così?",
    "una scelta col nome nella riga sotto": "Dimmi tu.\n\n```\nscelta\nMare o monti?\n- Mare\n- Monti\n```\n\nPoi prenoto.",
    "una scelta aperta in mezzo alla riga e chiusa sull'ultima": "Ti servono i biglietti? ```scelta: Vuoi prenotarne uno?\n- Sì, dimmi quale\n- No, va bene così```",
    "una scelta aperta in mezzo alla riga": "Ti servono i biglietti? ```scelta\nQuale vuoi?\n- Il primo\n- Il secondo\n```\n\nBuona visione.",
    "suggerimenti chiusi sull'ultima riga": "Affitta.\n\n```suggerimenti\n- Quanto costa il notaio?\n- E se resto 8 anni?```",
    "un codice dentro la frase non e' una scelta": "Scrivi ```scelta``` in cima, poi ```opzioni = 3``` e fine.\n- uno\n- due",
    "un elenco di cartelle non e' un quiz": "Le cartelle:\n\n```\nquiz\n├── a.js\n└── b.js\n```\n\nTutto qui.",
    "un comando che comincia come un nome": "Lancia:\n\n```\nsudo apt install x\n```\n\nE poi:\n\n```\nsc\n```\nFatto.",
    "citazione e spazi": "Testo.   \n\n\n\n> Una citazione\n\n\nFine.",
    "vuoto": "   \n\n",
}
atteso = {
    "titoli diversi": "## Come funziona\nTesto.\n\n### Dettagli\nAltro.\n\n### Extra\nFine.",
    "titoli finti": "Prima frase.\n\n## Cosa serve\n- uova\n\n## Come si fa\n1. Sbatti\n2. Cuoci",
    "elenchi": "- Acqua\n- Pane\n- Coperta\n- Sedia\n1. Parti\n2. Arrivi",
    "certo ecco": "```testo\nGentile Mario, ti scrivo per le ferie.\nA presto\n```",
    "certo e poi la risposta": "Si conserva in frigo per due giorni.\n\nSe lo congeli dura un mese.",
    "ecco davanti a una foto": "Ecco qui:\n\n![media](/media/x.png)",
    "solo ecco": "Ecco qui:",
    "solo certo": "Certo.",
    "solo volentieri, e un separatore": "Volentieri!",
    "solo certo che si'": "Certo che sì!",
    "frase di chiusura": "La risposta è 12.\n\nSono 28 alunni in tutto.",
    "chiusura in mezzo": "Uno.\n\nFammi sapere se hai dubbi su questo punto.\n\nDue.\n\nTre.",
    "chiusura in una risposta corta": "Mi dispiace.\n\nSe hai bisogno, sono qui.",
    "frase di chiusura dopo un elenco": "- uno\n- due",
    **{n: t for n, t in CASI.items() if n.startswith("in fondo") or n in ("in cima il giorno", "in cima per quante persone", "in cima per due adulti", "in cima il giorno, in inglese")},   # queste restano com'erano
    **dict.fromkeys(("frase di chiusura con la faccina", "frase di chiusura che offre chiarimenti", "in cima conta e basta"), "- uno\n- due"), "frase di chiusura in inglese": "- one\n- two", "in cima niente, in inglese": "- 8:30\n- 15:00",
    "in cima stasera": "Ecco che cosa c'è in programma stasera (cinema, data):\n\n- Il faro spento\n- Mare calmo",
    "grassetti": "**Affitta**, perché i costi sono alti.\n- **Notaio**: circa 2.000 € e `**kwargs`\n- Il **primo** e il secondo",
    "tabella": "| Cosa | Costo |\n|---|---|\n| Casa | 100 |\n\nFine.",
    "emoji": "- Rose rosse\n- ✅ Fatto\n- ⚠️ Attenzione\n- Famiglia",
    "non e' una formula": CASI["non e' una formula"],
    "blocco testo": "```testo\nOggetto: Ferie\n\nGentile [nome],\ndue giorni, grazie.\n```",
    "il nome del blocco nella riga sotto": "Affitta.\n\n```suggerimenti\n- Quanto costa il notaio?\n- E se resto 8 anni?\n```",
    "il nome del blocco storpiato": "Affitta.\n\n```suggerimenti\n- Quanto costa il notaio?\n```",
    "una mail col nome nella riga sotto": "```testo\nOggetto: Ferie\n\nGentile Mario,\ndue giorni, grazie.\n```\n\nVa bene così?",
    "una scelta col nome nella riga sotto": "Dimmi tu.\n\n```scelta\nMare o monti?\n- Mare\n- Monti\n```\n\nPoi prenoto.",
    "una scelta aperta in mezzo alla riga e chiusa sull'ultima": "Ti servono i biglietti?\n\n```scelta\nVuoi prenotarne uno?\n- Sì, dimmi quale\n- No, va bene così\n```",
    "una scelta aperta in mezzo alla riga": "Ti servono i biglietti?\n\n```scelta\nQuale vuoi?\n- Il primo\n- Il secondo\n```\n\nBuona visione.",
    "suggerimenti chiusi sull'ultima riga": "Affitta.\n\n```suggerimenti\n- Quanto costa il notaio?\n- E se resto 8 anni?\n```",
    "un codice dentro la frase non e' una scelta": CASI["un codice dentro la frase non e' una scelta"],
    "un elenco di cartelle non e' un quiz": CASI["un elenco di cartelle non e' un quiz"],
    "un comando che comincia come un nome": CASI["un comando che comincia come un nome"],
}
python = {n: formato.uniforma(t) for n, t in CASI.items()}
for n, giusto in atteso.items():
    ver(python[n] == giusto, f"in ordine: {n}", json.dumps(python[n], ensure_ascii=False))
js = (RADICE / "static" / "markdown.js").read_text(encoding="utf-8")
insieme = re.search(r'const DI_CIRCOSTANZA = new Set\("([^"]+)"', js)
ver(insieme and set(insieme[1].split()) == formato._DI_CIRCOSTANZA, "le parole di circostanza sono le stesse nell'app", insieme and set(insieme[1].split()) ^ formato._DI_CIRCOSTANZA)
for quale in ("_RE_ECCO", "_RE_CHIUSURA", "_RE_QUANTI", "_RE_DICE_QUALCOSA"):
    ver("/" + getattr(formato, quale).pattern.removeprefix("(?i)") + "/i;" in js, f"nell'app c'e' la stessa regola: {quale}")
ver("120 × 0,30 = 36" in python["formule"] and "120 / 4 · √16" in python["formule"] and "x² ≈ 10³" in python["formule"]
    and "al 20%" in python["formule"] and "\\" not in python["formule"], "le formule si leggono", python["formule"])
ver('return "\\times"  # **non** si tocca' in python["codice intatto"] and "def f(**k):" in python["codice intatto"], "il codice non si tocca", python["codice intatto"])
ver("```\nnpm install" in python["comando senza linguaggio"], "un comando resta codice", python["comando senza linguaggio"])
ver(all(formato.uniforma(t) == t for t in python.values()), "una seconda passata non cambia niente",
    [n for n, t in python.items() if formato.uniforma(t) != t])
from app import voce
letto = voce.testo_parlabile("Ecco:\n\n```testo\nOggetto: Ferie\nGentile Mario.\n```\n\n```python\nx = 1\n```\n\n```suggerimenti\n- Altro?\n```")
ver("Gentile Mario" in letto and "x = 1" not in letto and "Altro?" not in letto and letto.count("codice") == 1, "la voce legge la mail pronta, non il codice ne' le proposte", letto)
for nome, scritto, detto in (
        ("una mail rimasta aperta", "Ecco.\n\n```testo\nOggetto: Ferie\nGentile Mario,", "Ecco. Oggetto: Ferie Gentile Mario,"),
        ("la fine di una mail cominciata prima", "Saluti, Anna\n```\n\nLa mando?", "Saluti, Anna La mando?"),
        ("un codice rimasto aperto", "Prova:\n\n```python\nprint(1)", "Prova: (ti ho scritto del codice in chat)"),
        ("un comando senza linguaggio", "Scrivi:\n\n```\nnpm install\n```\n\nPoi riavvia.", "Scrivi: (ti ho scritto del codice in chat) Poi riavvia."),
        ("il codice in mezzo a una riga", "Scrivi ```npm install``` e riavvia.", "Scrivi (ti ho scritto del codice in chat) e riavvia."),
        ("una scelta", "Dimmi tu.\n\n```scelta\nMare o monti?\n- Mare\n- Monti\n```", "Dimmi tu. Mare o monti? Mare, Monti."),
        ("un quiz, che non e' codice", "Prova tu.\n\n```quiz\nCapitale?\n- [x] Parigi\n- [ ] Lione\n```\n\nForza!", "Prova tu. (il quiz è in chat) Forza!")):
    ver(voce.testo_parlabile(scritto) == detto, f"la voce legge bene: {nome}", voce.testo_parlabile(scritto))
enorme = "Una frase con **parole** e \\(x\\) e basta.\n\n- voce\n" * 4000
import time
inizio = time.perf_counter()
formato.uniforma(enorme)
ver(time.perf_counter() - inizio < 1.5, "una risposta enorme non tiene fermo il server", f"{time.perf_counter() - inizio:.2f} s")


# ------------------------------------------------------------------ 3. l'app fa lo stesso, anche mentre la risposta arriva
def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if pathlib.Path(scelto).exists() else None
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        for pezzo in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe")):
            if base and pathlib.Path(base, *pezzo).exists():
                return str(pathlib.Path(base, *pezzo))
    return next((t for t in map(shutil.which, ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")) if t), None)


PAGINA = """<!doctype html><meta charset="utf-8"><pre id="esito"></pre>
<script>window.onerror = (m) => { document.getElementById("esito").textContent = "ERRORE " + m; };</script>
<script src="markdown.js"></script><script>
const CASI = %s, fuori = {};
for (const [nome, t] of Object.entries(CASI)) {
  const intero = window.normalizzaFormato(t), memo = {}, salti = [];
  let fermo = "", ultimo = "";
  for (let n = 1; n <= t.length; n++) { // come arriva: una lettera per volta
    const ora = window.normalizzaFormato(t.slice(0, n), memo);
    if (!ora.startsWith(fermo) && fermo.trimEnd() !== ora.trimEnd()) salti.push([n, fermo.slice(-40), ora.slice(0, 80)]);
    const p = ora.lastIndexOf("\\n\\n");
    if (p > 0 && (ora.slice(0, p).match(/```/g) || []).length %% 2 === 0 && p + 2 > fermo.length) fermo = ora.slice(0, p + 2);
    ultimo = ora;
  }
  fuori[nome] = { intero, salti: salti.slice(0, 3), allaFine: window.normalizzaFormato(ultimo), aVoce: window.markdownInTesto(intero) };
}
document.getElementById("esito").textContent = JSON.stringify(fuori);
</script>"""
browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge): il confronto con l'app non e' stato fatto")
else:
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-forma-"))
    try:
        shutil.copy(RADICE / "static" / "markdown.js", cartella / "markdown.js")
        (cartella / "pagina.html").write_text(PAGINA % json.dumps(CASI, ensure_ascii=False).replace("</", "<\\/"), encoding="utf-8")
        comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync",
                   "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={cartella / 'profilo'}",
                   "--virtual-time-budget=20000", "--dump-dom", (cartella / "pagina.html").as_uri()]
        try:
            dom = subprocess.run(comando, capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
        except (subprocess.TimeoutExpired, OSError) as exc:
            dom = f"({exc!r})"[:200]
        m = re.search(r'<pre id="esito">(.*?)</pre>', dom, re.S)
        if "<html" not in dom:
            print(f"SALTATA  il browser non ha aperto la pagina ({dom[:120]})")
        elif not m or not m.group(1).startswith("{"):
            ver(False, "la pagina di prova finisce", m.group(1)[:300] if m else dom[:300])
        else:
            app = json.loads(html.unescape(m.group(1)))
            for n in CASI:
                giusto = "" if n == "vuoto" else python[n]
                ver(app[n]["intero"] == giusto, f"app e server uguali: {n}", json.dumps([app[n]["intero"], giusto], ensure_ascii=False))
                ver(not app[n]["salti"], f"mentre arriva non cambia quello gia' scritto: {n}", app[n]["salti"])
                if not n.startswith("frase di chiusura") and n != "chiusura in una risposta corta" and not n.startswith("solo "):
                    ver(app[n]["allaFine"] == giusto, f"arrivata in fondo e' la stessa: {n}", json.dumps([app[n]["allaFine"], giusto], ensure_ascii=False))
            ver("Gentile [nome]" in app["blocco testo"]["aVoce"] and "blocco di codice" not in app["blocco testo"]["aVoce"], "a voce una mail pronta si legge", app["blocco testo"]["aVoce"])
            ver("blocco di codice" in app["codice intatto"]["aVoce"], "a voce il codice no")
    finally:
        shutil.rmtree(cartella, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
