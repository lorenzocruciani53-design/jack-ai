"""«perchÃ©», «cittÃ », «lâ€™acqua»: il file passato con la codifica sbagliata si legge giusto, lettera per lettera (app/codifica_sbagliata.py, 2/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, ver

from app import codifica_sbagliata, attachments


def rompi(t, volte=1):
    for _ in range(volte):
        t = "".join(bytes([b]).decode("cp1252", "ignore") or chr(b) for b in t.encode("utf-8"))
    return t


GIUSTI = ["Stamattina la nebbia è così fitta\nche il campanile non c'è più.\nl'è la nebiòsa,\nAnche il cane, laggiù,\nabbaia a metà.", "La cà növa\nEmm fà sö la cà növa\ncun la lüna in söl tècc.\nel fiö el dorma giamò.",
          "L’acqua è di tutti – “così” disse, perché città e università costano 30 €… È vero? À la carte. 25°C", "Ça va? Où est l'élève, à l'hôtel", "Señor, mañana a las 10 ¿vale?", "Größe und Straße für Mädchen", "Łódź, Šibenik, çok güzel, ğ ı",
          "🎉 Festa! Però è gratis ❤️", "IRMÃ É SÃO. Não, à noite não há ninguém.", "1 kg ≥ 2 → ✓ perché sì"]
for t in GIUSTI:
    for volte in (1, 2):
        ver(codifica_sbagliata.a_posto(rompi(t, volte)) == t, f"rotto {volte}: {t[:30]!r}", codifica_sbagliata.a_posto(rompi(t, volte)))
    ver(codifica_sbagliata.a_posto(t) == t, f"già giusto resta: {t[:30]!r}", codifica_sbagliata.a_posto(t))
for era, resta in ((rompi("la città è bella e la metà è mia").replace("\xa0", " "), "la città è bella e la metà è mia"), (rompi("la città, la metà.\nche è già qui").replace("\xa0", ""), "la città, la metà.\nche è già qui")):
    ver(codifica_sbagliata.a_posto(era) == resta, f"lo spazio della «à» cambiato o perso: {era[:24]!r}", codifica_sbagliata.a_posto(era))
for t in ("«Ã¨» sta per «è», «Ã©» sta per «é», «Ã²» sta per «ò»: è un errore di codifica", "NÃO É POSSÍVEL", "São João, irmã e maçã", "É\xa0vero", "Âge, Âme", "", "IRMÃ. MAÇÃ.", "IRMÃ «Lúcia»", rompi(GIUSTI[0], 3)):
    ver(codifica_sbagliata.a_posto(t) == t, f"non si tocca: {t[:40]!r}", codifica_sbagliata.a_posto(t))
ver(codifica_sbagliata.a_posto(None) is None, "niente testo, niente errori")
t0 = time.thread_time()
for p in ("Ã¨ ", "Ã", "Ã ", "â€", "Ãƒ", "è Ã¨", "Â\xa0", "aÃ "):
    codifica_sbagliata.a_posto(p * 100_000)
ver(time.thread_time() - t0 < 4, "un testo enorme non ferma niente", time.thread_time() - t0)

# ---- un file del PC: l'AI legge le parole giuste, e il file resta com'era
pulita()
(DOC / "poesie").mkdir(parents=True, exist_ok=True)
rotto = rompi(GIUSTI[1].replace("\n", "\r\n")).encode("utf-8")
(DOC / "poesie" / "casa.txt").write_bytes(rotto)
(DOC / "poesie" / "pozzo.txt").write_bytes("Il pozzo\r\n\r\nlaggiù, È mio".encode("cp1252"))
r, volte = jack("leggimi le poesie della cartella poesie nei Documenti", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/poesie/casa.txt", "Documenti/poesie/pozzo.txt"], "spiegazione": "leggo"})], "Ecco le due poesie.")
visto = "\n".join(str(m.get("content")) for m in volte[-1])
ver("el fiö el dorma giamò." in visto and "Ã" not in visto.replace("«Ã¨»", "") and "laggiù, È mio" in visto, "l'AI legge le lettere giuste", visto[-900:])
ver("casa.txt» [gli accenti di questo file erano rotti" in visto and "pozzo.txt» [" not in visto, "e sa quale file era rotto", visto[-900:])
ver((DOC / "poesie" / "casa.txt").read_bytes() == rotto, "il file resta com'era")
ver(attachments.parole_del_file(GIUSTI[0].encode(), "a.txt") == (GIUSTI[0], ""), "un file sano non ha note")
fine()
