"""«Me lo cambi nel sito?», con la cartella del sito aperta in Jack Code (app/il_sito_e_questo.py, 31/12/2026, dal lavoro del minigolf). Una casa vera sul disco e un'AI finta; niente rete."""
from casa_finta import BASE, DOC, fine, jack, ver

from app import il_sito_e_questo as S

LUOGO = {"pc": "pc1", "cartella": "C:\\x"}
APRE = ("pc_browser_apri", {"url": "minigolf", "spiegazione": "Cerco il sito"})


def forse(testo, nome=APRE[0], argomenti=APRE[1], **altro):
    return S.forse({"chiesto": testo, "luogo_pc": LUOGO, **altro}, nome, argomenti)


CHI = "dal primo gennaio il biglietto ridotto del minigolf passa da 6 a 7 euro, me lo cambi nel sito? dappertutto dove sta, il resto non si tocca"
for t in (CHI, "Cambia il numero di telefono nel sito della pizzeria", "Sul mio sito correggi gli orari: il lunedì siamo chiusi", "Mi aggiorni il listino del sito? la messa in piega adesso costa 18 euro",
          "Il ridotto passa a 7 euro: nel sito me lo cambi tu?", "Mi cambi gli orari sul sito, che il lunedì siamo chiusi", "Aggiungi una pagina al sito dell'agriturismo", "Change the phone number on my website"):
    ver(forse(t), f"il sito e' suo: {t[:80]}")
for t in ("Cambia la password nel sito di Trenitalia", "Cerca nel sito del comune gli orari dell'anagrafe", "Nel sito del cinema Odeon che film danno?", "Sul sito della palestra aggiorna il mio profilo", "Cambia i prezzi nel foglio", "Vai su verdolini.it e correggi il telefono nel sito", "", None):
    ver(not forse(t), f"qui il browser serve: {t}")
ver(not forse(CHI, argomenti={"url": "http://localhost:8000"}) and not forse(CHI, argomenti={"url": "https://minigolf.example"}), "un indirizzo preciso si apre")
for nome_, arg in (("pc_browser_apri", {"url": "https://www.google.com"}), ("pc_browser_apri", {"url": "https://www.google.it/search?q=minigolf+prezzi"}), ("pc_apri", {"cosa": "https://www.bing.com/"}), ("pc_browser_apri", {"url": "duckduckgo.com"}), ("ricerca_web", {"query": "minigolf prezzi"})):
    ver(forse(CHI, nome_, arg), f"anche passando da un motore di ricerca: {nome_} {arg}")
ver(not forse(CHI, argomenti={"url": "https://maps.google.com/maps"}) and not forse(CHI, argomenti={"url": "https://www.google.com/maps/place/x"}) and not forse("Quanto costa il minigolf a Ostia?", "ricerca_web", {"query": "x"}), "una mappa, o una ricerca chiesta davvero, va avanti")
ver(forse(CHI, "pc_apri", {"cosa": "browser"}) and not forse(CHI, "pc_apri", {"cosa": "index.html"}) and not forse(CHI, "pc_comando", {"comando": "x"}), "«browser» no, una pagina sua si'")
ver(not S.forse({"chiesto": CHI}, *APRE) and not forse(CHI, sito_qui=True) and not forse(CHI, argomenti={}) and not forse(CHI, argomenti={"url": 7, "x": None}, sito_qui=True), "senza cartella, o la seconda volta, si va avanti")

# ---- la richiesta intera, con la cartella aperta
d = BASE / "sito minigolf"
d.mkdir(parents=True, exist_ok=True)
(d / "index.html").write_text("<p>ridotto 6 euro</p>\n", encoding="utf-8")
(d / "prezzi.html").write_text("<td>Ridotto</td><td>6 euro</td>\n", encoding="utf-8")
r, volte = jack(CHI, [APRE], [("modifica_file", {"percorso": "index.html", "vecchio": "ridotto 6 euro", "nuovo": "ridotto 7 euro"})], "Fatto: il ridotto adesso è 7 euro.", cartella=str(d))
detto = "\n".join(str(m.get("content")) for m in volte[1] if m.get("role") == "tool")
ver("NON APERTO" in detto and "«index.html»" in detto and "«prezzi.html»" in detto and "cerca_nel_codice" in detto, "si dice che il sito e' quella cartella", detto[-900:])
ver("7 euro" in (d / "index.html").read_text("utf-8"), "e il lavoro va avanti", r["reply"][:400])

r, volte = jack(CHI, [("ricerca_web", {"query": "minigolf biglietto ridotto prezzo"})], [("cerca_nel_codice", {"testo": "6 euro"})], "Il ridotto da 6 euro è nella pagina dei prezzi.", cartella=str(d))
detto = "\n".join(str(m.get("content")) for m in volte[1] if m.get("role") == "tool")
ver("NON APERTO" in detto and "«prezzi.html»" in detto, "anche se comincia da una ricerca sul web", detto[-600:])

# ---- aperta c'e' un'altra cartella, e il sito sta nei Documenti
v = BASE / "vuota"
v.mkdir(parents=True, exist_ok=True)
s = DOC / "sito minigolf"
s.mkdir(parents=True, exist_ok=True)
(s / "index.html").write_text("<p>ridotto 6 euro</p>\n", encoding="utf-8")
r, volte = jack(CHI, [APRE], "Non ho ancora cambiato niente.", cartella=str(v))
detto = "\n".join(str(m.get("content")) for m in volte[1] if m.get("role") == "tool")
ver("NON APERTO" in detto and "sito minigolf/index.html" in detto.replace("\\", "/") and "pc_file_leggi" in detto, "si guarda fra le sue cose, prima che su internet", detto[-900:])
fine()
