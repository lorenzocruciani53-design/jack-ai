"""Una riga nuova nella tabella giusta, con le caselle in ordine (app/riga_al_posto.py)."""
from casa_finta import fine, ver
from app import riga_al_posto as R

LETTO = """Festa di San Rocco
Sabato 16 gennaio
Ora | Che cosa | Dove
15:00 | Apertura degli stand | Piazza
19:00 | Cena | Tendone
Polenta: 12 euro.
Domenica 17 gennaio
Ora | Che cosa | Dove
9:00 | Messa | Chiesa
18:00 | Saluti | Tendone
Vi aspettiamo."""
A = {"azione": "cambia_testo", "in_fondo": True}


def esito(prima, nuova):
    return {"testo": f"Aggiunta 1 riga della tabella dopo «x» in Documenti/programma.docx, controllato: ha l'aspetto di quelle accanto, e il resto e' rimasto com'era. Adesso li' dice:\n{prima}\n{nuova}"}


n = R.nota(A, esito("18:00 | Saluti | Tendone", "Tombola | Piazza | sabato alle 21:30"), LETTO)
ver("ordine sbagliato" in n and "l'ora" in n and "«Domenica 17 gennaio»" in n and "parla di sabato" in n, "caselle storte e tabella sbagliata", n)
n = R.nota(A, esito("18:00 | Saluti | Tendone", "21:30 | Tombola | Piazza"), LETTO)
ver("ordine" not in n and "sotto «Domenica 17 gennaio»" in n, "in ordine: dice solo in quale tabella sta", n)
n = R.nota(A, esito("19:00 | Cena | Tendone", "21:30 | Tombola | Piazza"), LETTO)
ver("sotto «Sabato 16 gennaio»" in n, "e l'altra", n)
ver(not R.nota(A, esito("19:00 | Cena | Tendone", "21:30 | Tombola | Piazza"), LETTO.split("Domenica")[0]), "una tabella sola: niente da dire")
ver(not R.nota(A, esito("Ada | 12 € | sì", "Ugo | | no"), "Nome | Quota | Pagato\nAda | 12 € | sì"), "una casella vuota va bene")
ver(not R.nota(A, esito("Ada | 12 € | sì", "Ugo | da decidere | no"), "Nome | Quota | Pagato\nAda | 12 € | sì"), "e una parola al posto di una cifra pure")
ver("un numero" in R.nota(A, esito("Ada | 12 € | sì", "15 € | Ugo | no"), "Nome | Quota | Pagato\nAda | 12 € | sì"), "nome e quota scambiati", R.nota(A, esito("Ada | 12 € | sì", "15 € | Ugo | no"), "Nome | Quota | Pagato\nAda | 12 € | sì"))
ver(not R.nota({"azione": "cambia_testo"}, esito("19:00 | Cena | Tendone", "Tombola | 21:30 | x"), LETTO) and not R.nota(A, {"testo": "Aggiunta 1 riga in fondo a x. Adesso li' dice:\nCiao"}, LETTO) and not R.nota(A, None, None), "un testo, o niente: zitto")
fine()
