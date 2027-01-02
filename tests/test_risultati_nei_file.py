"""I risultati trovati scritti in una pagina web e in un .csv, e quando si puo' scrivere sopra ai dati dell'utente (2/1/2027).  python tests/test_risultati_nei_file.py"""

from casa_finta import fine, ver

from app import con_un_programma as G
from app import risultati_nei_file as N

V = [{"Nome": "Bea & C.", "Punti": 60}, {"Nome": "Ivo", "Punti": 55}]
C = lambda **r: {"programma": {"risultati": r, "pezzi": {}}}  # noqa: E731


def scritto(testo: str, file: str, **r) -> str:
    return G.metti(C(**r), "pc_file_cambia", {"azione": "scrivi", "file": file, "testo": testo})["testo"]


# ---- il .csv: la testata una volta sola
ver(scritto("Nome;Punti\n{{c}}", "D/a.csv", c=V) == "Nome;Punti\nBea & C.;60\nIvo;55", "la testata scritta dall'AI non si ripete", scritto("Nome;Punti\n{{c}}", "D/a.csv", c=V))
ver(scritto("Chi;Quanto\n{{c}}", "D/a.csv", c=V) == "Chi;Quanto\nBea & C.;60\nIvo;55", "anche se l'ha chiamata in un altro modo")
ver(scritto("Nome,Punti\n{{c}}", "D/a.csv", c=[{"Nome": "Bea, Ivo", "Punti": 1.5}]) == 'Nome,Punti\n"Bea, Ivo","1,5"', "con le virgole si continua con le virgole", scritto("Nome,Punti\n{{c}}", "D/a.csv", c=[{"Nome": "Bea, Ivo", "Punti": 1.5}]))
ver(scritto("{{c}}", "D/a.csv", c=V).startswith("Nome;Punti\nBea") and scritto("Gara di domenica\n{{c}}", "D/a.csv", c=V).startswith("Gara di domenica\nNome;Punti"), "sotto a un titolo la testata ci va")
ver(scritto("| Nome | Punti |\n|---|---|\n{{c}}", "D/a.txt", c=V).count("Nome") == 1 and scritto("| Nome | Punti |\n|---|---|\n{{c}}", "D/a.md", c=V).count("---") == 2, "e cosi' la tabella con le barrette", scritto("| Nome | Punti |\n|---|---|\n{{c}}", "D/a.txt", c=V))

# ---- la pagina web
t = scritto("<h1>Gara</h1>\n<table>\n{{c}}\n</table>", "D/a.html", c=V)
ver("<tr><th>Nome</th><th>Punti</th></tr>\n<tr><td>Bea &amp; C.</td><td>60</td></tr>" in t and "|" not in t, "dentro a <table> sono righe", t)
t = scritto("<table><thead><tr><th>Chi</th><th>Quanto</th></tr></thead><tbody>\n{{c}}\n</tbody></table>", "D/a.html", c=V)
ver(t.count("<th>") == 2 and t.count("<tr>") == 3, "la testata scritta dall'AI resta una", t)
t = scritto("<h1>Gara</h1>\n{{c}}\n<p>Ciao</p>", "D/a.html", c=V)
ver(t.count("<table>") == 1 and t.count("</table>") == 1 and "<p>Ciao</p>" in t, "fuori da una tabella ne fa una intera", t)
ver(scritto("<ul>{{n}}</ul>", "D/a.html", n=["Ada", "Ugo"]) == "<ul><li>Ada</li>\n<li>Ugo</li></ul>", "un elenco")
ver(scritto("<p>Vengono {{n}}.</p>", "D/a.html", n=["Ada", "Ugo"]) == "<p>Vengono Ada, Ugo.</p>" and scritto("<tr><td>{{n}}</td></tr>", "D/a.html", n=["Ada", "Ugo"]) == "<tr><td>Ada, Ugo</td></tr>", "in mezzo a una frase o in una casella resta su una riga")
ver(scritto("<script>const d = {{c}};</script>", "D/a.html", c=V) == '<script>const d = [{"Nome": "Bea & C.", "Punti": 60}, {"Nome": "Ivo", "Punti": 55}];</script>', "dentro a uno script sono dati")
ver(scritto("<p>Totale {{t}} euro, {{chi}}</p>", "D/a.html", t=12.5, chi="<b>") == "<p>Totale 12,50 euro, &lt;b&gt;</p>", "un prezzo, e un nome coi segni", scritto("<p>Totale {{t}} euro, {{chi}}</p>", "D/a.html", t=12.5, chi="<b>"))
ver("nessuno" in scritto("<table>{{c}}</table>", "D/a.html", c=[]) and scritto("<ul>{{n}}</ul>", "D/a.html", n=[]) == "<ul><li>nessuno</li></ul>", "nessuno, e la pagina resta intera")
ver(scritto("<div v-for='x in y'>{{c}}</div>", "D/a.html", c=V) == "<div v-for='x in y'>{{c}}</div>", "in un suo modello le graffe sono sue")

# ---- sopra a quello che c'e' gia' scritto
COL = ("Nome", "Quota", "Versato")
for q in ("aggiorna il foglio con quello che resta", "aggiorna la quota di ciascuno in soci.xlsx", "guarda soci.xlsx: quanto resta? Poi correggi la colonna Quota", "mi aggiorni soci.xlsx con quello che resta?", "puoi aggiornare la quota col resto?", "ricalcola le quote nel foglio", "apri soci.xlsx e aggiornalo",
          "correggimela, la tabella", "sistemami la colonna versato", "la colonna Quota va aggiornata", "metti a posto il foglio soci", "riscrivi tutto"):
    ver(N.sopra(q, COL, "Documenti/soci.xlsx"), f"ci si scrive: {q}")
for q in ("quanto deve ancora ciascuno dopo la modifica di ieri?", "ho cambiato lavoro e ho poco tempo: quanto deve ancora ciascuno?", "il sistema dice che non torna, quanto deve ancora ciascuno?", "fammi vedere quanto deve ancora ciascuno", "non modificare il foglio, dimmi solo quanto resta", "il foglio si aggiorna da solo?",
          "cambia qualcosa se paga a marzo?", "quanto deve ancora ciascuno? senza cambiare i dati", "se aggiorno la quota quanto viene?", "chi ha sistemato la quota?", "sostituisci mio fratello alla riunione, e dimmi quanto deve ciascuno", "ho compilato il foglio: quanto manca?", "la tabella si ricalcola da sola?",
          "la quota non va aggiornata", "", None, 5):
    ver(not N.sopra(q, COL, "Documenti/soci.xlsx"), f"non ci si scrive: {q}")
import time  # noqa: E402

t0 = time.thread_time()
for x in ("aggiorna ", "<table><tr><td>", "<", "</tr>", "; ", "il sistema va aggiornato ", "a" * 200 + " "):
    N.sopra(x * (60_000 // len(x)), COL, "a.xlsx")
    N.pagina(V, x * (200_000 // len(x)), [["Nome"], ["a"]], True, "a")
    N.gia_la_testata(x * (200_000 // len(x)) + "\n", ["Nome", "Punti"])
ver(time.thread_time() - t0 < 3, "testi enormi", time.thread_time() - t0)
fine()
