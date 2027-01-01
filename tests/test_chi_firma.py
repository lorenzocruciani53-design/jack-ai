"""La lettera dell'utente finiva con «Cordiali saluti» e i nomi di chi ha creato Jack, letti dall'AI nelle sue istruzioni (26/12/2026). Si prova la richiesta intera, dal messaggio al file che resta."""
import casa_finta as c
from app import chi_firma as f

ver = c.ver
NOI, SUO = ("Lorenzo Cruciani", "Gianluca Neroni"), f.IL_TUO_NOME


def st(chiesto="scrivi una lettera al condominio", **altro):
    return {"username": "marta", "chiesto": chiesto, "richiesta_intera": chiesto, "user_message": chiesto, "messages": [{"role": "system", "content": f"ti hanno creato {NOI[0]} e {NOI[1]}"}, {"role": "user", "content": chiesto}], "prefs": {}, **altro}


LETTERA = f"Gentile amministratore,\nil portone non chiude.\n\nCordiali saluti\n{NOI[0]}\n{NOI[1]}\n[Nome azienda]"
for nome, dati, giusto in (
        ("crea_file", {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": LETTERA}]}, {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": f"Gentile amministratore,\nil portone non chiude.\n\nCordiali saluti\n{SUO}\n[Nome azienda]"}]}),
        ("pc_file_cambia", {"azione": "scrivi", "file": ["a.txt"], "testo": f"Saluti, {NOI[0]} e {NOI[1]}."}, {"azione": "scrivi", "file": ["a.txt"], "testo": f"Saluti, {SUO}."}),
        ("pc_browser_scrivi", {"nome": "Nome e cognome", "testo": NOI[0]}, {"nome": "Nome e cognome", "testo": SUO}), ("invia_mail", {"testo": f"Grazie\n{NOI[1].upper()}"}, {"testo": f"Grazie\n{SUO}"}),
        ("pc_passi", {"passi": [{"fai": "scrivi", "nome": "Firma", "testo": NOI[0]}]}, {"passi": [{"fai": "scrivi", "nome": "Firma", "testo": SUO}]}),
        ("ricerca_web", {"query": NOI[0]}, {"query": NOI[0]}), ("pc_file_leggi", {"azione": "cerca", "cerca": NOI[0]}, {"azione": "cerca", "cerca": NOI[0]})):   # cercare non e' firmare
    usciti = f.sua(st(), nome, dati)
    ver(usciti == giusto, f"{nome}: non firma chi ha fatto Jack", usciti)
con_nome = f.sua(st(prefs={"nome_preferito": "Marta"}), "crea_file", {"testo": LETTERA})
ver("Cordiali saluti\nMarta\n" in con_nome["testo"], "se Jack sa come si chiama, firma con quello", con_nome)
for perche, stato in (("li ha nominati lui", st(f"scrivi a {NOI[0]} che arrivo tardi")), ("si parla di Jack", st("scrivi una pagina su chi ha creato Jack")), ("e' uno di loro", st(username="lorenzo.cruciani")),
                      ("si chiama cosi'", st(prefs={"nome_preferito": NOI[0]})), ("sta in un suo documento", {**st(), "messages": [{"role": "tool", "content": f"contratto tra {NOI[0]} e il condominio"}]})):
    ver(f.sua(stato, "crea_file", {"testo": LETTERA}) == {"testo": LETTERA}, f"resta com'e': {perche}")
ver(f.sua(st(), "crea_file", {"testo": "Cordiali saluti\nMarta Verdolini", "n": 3}) == {"testo": "Cordiali saluti\nMarta Verdolini", "n": 3}, "un'altra firma non si tocca")
# la lettera scritta nella risposta, senza file
for detto, giusto in ((LETTERA, f"Gentile amministratore,\nil portone non chiude.\n\nCordiali saluti\n{SUO}\n[Nome azienda]"), (f"Ecco:\n\nCordiali saluti,\n\n**{NOI[0]}**", f"Ecco:\n\nCordiali saluti,\n\n**{SUO}**"), (f"Best regards,\n{NOI[1]}", f"Best regards,\n{SUO}"),
                      (f"Sono Jack, creato da {NOI[0]} e {NOI[1]}.", None), (f"Mi hanno creato:\n- {NOI[0]}\n- {NOI[1]}", None), ("Cordiali saluti\nMarta", None)):
    usciti = f.nella_risposta(st(), detto)
    ver(usciti == (giusto or detto), f"nella risposta: {detto[:60]!r}", usciti)

# la firma della lettera sistemata, in fondo a quello che Jack racconta (1/1/2027)
FATTA = {**st(), "fatto_ai_file": {"scrivi"}}
for detto, giusto in (("Fatto: l'ho salvata sopra alla vecchia e ho cambiato solo i pronomi. Saluti, Marisa Baldi.\n\nVuoi che te la stampi?", "Fatto: l'ho salvata sopra alla vecchia e ho cambiato solo i pronomi.\n\nVuoi che te la stampi?"),
                      ("Fatto.\n\nCordiali saluti, Ines Verdolini", "Fatto."), ("Ecco la lettera:\n\nGentile dottor Salani,\nle scrivo.\n\nCordiali saluti, Ines Verdolini", None), ("Ho messo in fondo «Cordiali saluti, Ines Verdolini».", None),
                      ("Ho tolto i saluti di Marisa dal testo.", None)):
    usciti = f.nella_risposta(dict(FATTA), detto)
    ver(usciti == (giusto or detto), f"chi racconta non firma con quel nome: {detto[:50]!r}", usciti)
ver(f.nella_risposta(st(), "Va bene. Saluti, Marisa Baldi.") == "Va bene. Saluti, Marisa Baldi.", "senza file toccati resta com'è")

# la richiesta intera: il file che resta sul computer
c.pulita()
(c.SC / "Condominio").mkdir()
(c.SC / "Condominio" / "appunti.txt").write_text("il portone non chiude da lunedì", encoding="utf-8")
r, _volte = c.jack("Scrivi in Condominio, sul desktop, una lettera all'amministratore: il portone non chiude da lunedì. Chiamala lettera.txt",
           [("pc_file_cambia", {"azione": "scrivi", "file": ["lettera.txt"], "cartella": '["Condominio"]', "testo": LETTERA})], "Fatto: la lettera è in Condominio.")
scritta = (c.SC / "Condominio" / "lettera.txt")
# il posto della firma resta vuoto: i segnaposto fra parentesi quadre l'app li toglie gia' dai file
ver(scritta.exists() and "Cordiali saluti" in scritta.read_text("utf-8") and not any(n in scritta.read_text("utf-8") for n in NOI), "la lettera e' nella cartella giusta (scritta fra parentesi quadre) e senza i nomi di altri", scritta.read_text("utf-8") if scritta.exists() else (r, list(c.SC.rglob("*"))))
c.fine()
