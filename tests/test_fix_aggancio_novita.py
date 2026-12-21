"""Novità di oggi: pochi passi nuovi nel giro (static/novita.js), id mai ripetuti, niente nomi di AI,
e «Chiamami alle 7» spiegato com'è davvero (una notifica-chiamata che tocchi, poi Jack te lo dice a voce)."""
import pathlib, re, sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
js = (RADICE / "static" / "novita.js").read_text(encoding="utf-8")
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

ids = re.findall(r'\{ id: "([^"]+)"', js)
doppi = sorted({i for i in ids if ids.count(i) > 1})
chk("nessun id ripetuto", not doppi, doppi)
NUOVI = ["chat-solida-senza-rete", "risposte-piu-ordinate", "mail-e-documenti", "voce-e-promemoria-ora-giusta",
         "team-ruoli-e-tavoli", "jack-code-piu-sicuro", "pc-collegati-con-conferma"]
inizio = ids.index(NUOVI[0]) if NUOVI[0] in ids else -1
chk("i passi nuovi ci sono, insieme e vicino alla cima (sopra solo novita' piu' recenti)",
    0 <= inizio <= 15 and ids[inizio:inizio + len(NUOVI)] == NUOVI, ids[:len(NUOVI) + 5])
chk("«Chiamami alle 7» non promette piu' lo squillo", "il telefono suona come una chiamata" not in js)
chk("«Chiamami alle 7» spiega la notifica-chiamata", "notifica come una chiamata, la tocchi e Jack te lo dice a voce" in js)
testi = " ".join(re.findall(r'(?:titolo|testo): "([^"]*)"', js))
for nome in ("Claude", "Gemini", "GPT", "Grok", "OpenAI", "Anthropic", "Llama", "Mistral", "DeepSeek"):
    chk(f"niente «{nome}» nei testi", nome not in testi)
# parentesi e apici bilanciati (fuori dalle stringhe e dai commenti)
def bilanciato(s):
    pila, i, coppie = [], 0, {")": "(", "]": "[", "}": "{"}
    while i < len(s):
        ch = s[i]
        if s.startswith("/*", i): i = s.index("*/", i) + 2; continue
        if s.startswith("//", i): i = s.find("\n", i); i = len(s) if i < 0 else i; continue
        if ch in "\"'`":
            j = i + 1
            while s[j] != ch:
                j += 2 if s[j] == "\\" else 1
            i = j + 1; continue
        if ch in "([{": pila.append(ch)
        elif ch in ")]}":
            if not pila or pila.pop() != coppie[ch]: return False
        i += 1
    return not pila
chk("parentesi e apici bilanciati", bilanciato(js))
chk("fine riga come prima (solo LF)", "\r\n" not in js)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
