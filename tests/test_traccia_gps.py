"""Le camminate registrate col telefono: chilometri, tempo e altezza contati dal programma (app/traccia_gps.py, 2/1/2027)."""
import datetime
import math
import time

from casa_finta import DOC, fine, jack, pulita, ver

from app import attachments, file_pc, traccia_gps as T

UTC = datetime.timezone.utc


def gpx(quando=datetime.datetime(2026, 10, 11, 7, 15, 3, tzinfo=UTC), km=5.0, sosta=0, alte=True, pezzi=1, nome="Attività mattutina", salto=False):
    """Una strada dritta verso nord, un punto ogni 50 metri e ogni 40 secondi; a meta' la sosta."""
    n, lat, fuori, ora = round(km * 20), 44.0, [], quando
    for k in range(pezzi):
        fuori.append("<trkseg>")
        for i in range(n // pezzi + 1):
            if i:
                lat += 50 / (math.pi * 6_371_000 / 180)
                ora += datetime.timedelta(seconds=40)
            if i == n // pezzi // 2 and not k:
                ora += datetime.timedelta(minutes=sosta)
            fuori.append(f'<trkpt lat="{lat:.7f}" lon="10.3">' + (f"<ele>{500 + 300 * math.sin(math.pi * i / (n // pezzi)):.1f}</ele>" if alte else "") + f"<time>{ora:%Y-%m-%dT%H:%M:%S}Z</time></trkpt>")
            if salto and i == 10:
                fuori.append(f'<trkpt lat="45.5" lon="12.3"><ele>500</ele><time>{ora + datetime.timedelta(seconds=5):%Y-%m-%dT%H:%M:%S}Z</time></trkpt>')
        fuori.append("</trkseg>")
        lat += 0.05   # fra un pezzo e l'altro e' andato in macchina
    return f'<?xml version="1.0"?>\n<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><metadata><time>{quando:%Y-%m-%dT%H:%M:%SZ}</time></metadata><trk><name>{nome}</name>' + "".join(fuori) + "</trk></gpx>"


t = T.letta(gpx(sosta=35))
ver("strada: 5,00 km" in t and "giorno: 11/10/2026; dalle 09:15 alle 10:56" in t and "soste comprese: 1 ore e 42 minuti" in t and "in movimento: 1 ore e 6 minuti" in t and "punto piu' alto: 800 metri" in t and "Attività mattutina" in t, "chilometri, ora italiana, soste, altezza", t)
ver("salita in tutto: circa 29" in t or "salita in tutto: circa 30" in t, "la salita", t)
t = T.letta(gpx(pezzi=2, km=6))
ver("strada: 6,00 km (in 2 pezzi" in t, "la strada fra due pezzi non si conta", t)
t = T.letta(gpx(alte=False))
ver("le altezze in questa registrazione non ci sono" in t and "punto piu' alto" not in t, "senza altezze lo dice", t)
t = T.letta(gpx(salto=True))
ver("strada: 5,00 km" in t and "1 punto sbagliato del GPS" in t, "un punto impazzito si salta", t)
ver("dalle 08:15" in T.letta(gpx(quando=datetime.datetime(2026, 12, 11, 7, 15, 3, tzinfo=UTC))), "d'inverno un'ora sola di differenza")
ver(T.letta(gpx().replace("<trkpt", "<ns:trkpt").replace("</trkpt", "</ns:trkpt")).count("5,00 km") == 1, "coi nomi davanti ai segni")
tcx = ('<TrainingCenterDatabase><Activities><Activity Sport="Running"><Id>x</Id><Lap><Track>' + "".join(f"<Trackpoint><Time>2026-10-11T07:{i:02d}:00Z</Time><Position><LatitudeDegrees>{44 + i * 0.001}</LatitudeDegrees><LongitudeDegrees>10.3</LongitudeDegrees>"
       f"</Position><AltitudeMeters>{100 + i}</AltitudeMeters></Trackpoint>" for i in range(31)) + "</Track></Lap></Activity></Activities></TrainingCenterDatabase>")
ver("strada: 3,34 km" in T.letta(tcx) and "30 minuti" in T.letta(tcx), "TCX", T.letta(tcx))
kml = '<kml xmlns="x"><Document><Placemark><name>Giro</name><LineString><coordinates>10.3,44.0,0 10.3,44.01,0 10.3,44.02,0</coordinates></LineString></Placemark><Placemark><name>Casa</name><Point><coordinates>10.3,44</coordinates></Point></Placemark></Document></kml>'
ver("«Giro»" in T.letta(kml) and "strada: 2,22 km" in T.letta(kml) and "Casa" not in T.letta(kml), "KML", T.letta(kml))
for x in ("", None, "<gpx></gpx>", "<html><body>gpx</body></html>", "ciao", '<gpx><wpt lat="44" lon="10"><name>Rifugio</name></wpt></gpx>', '<gpx><trk><trkseg><trkpt lat="999" lon="1"/></trkseg></trk></gpx>'):
    ver(T.letta(x) == "", f"non è una strada: {str(x)[:40]}")
# ---- mandata in chat, e letta dal computer
lunga = gpx(km=900)
ver("900,00 km" in attachments.estrai_testo(lunga.encode(), "text/plain")[0] and "900,00 km" in attachments.parole_del_file(lunga.encode(), "giro.gpx")[0] and "<trkpt" not in attachments.estrai_testo(lunga.encode(), "text/xml")[0], "una lunga: contata tutta")
ver("gpx" in attachments.estrai_testo(b"<gpx></gpx>", "text/plain")[0], "se non c'è una strada si legge com'è")
pulita()
li = DOC / "camminate"
li.mkdir(parents=True, exist_ok=True)
(li / "Mattina.gpx").write_text(gpx(sosta=10), encoding="utf-8")
(li / "Sera.gpx").write_text(gpx(km=3, quando=datetime.datetime(2026, 10, 12, 16, 0, 0, tzinfo=UTC)), encoding="utf-8")
e = file_pc.esegui({"azione": "leggi", "file": ["*.gpx"], "cartella": "Documenti/camminate"})
ver(e.get("ok") and len(e.get("documenti") or ()) == 2, "tutte insieme", str(e)[:400])
r, volte = jack("Nei Documenti, nella cartella camminate, ci sono le mie camminate in gpx: quanti chilometri ho fatto?", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/camminate"})], "Hai fatto 8 chilometri: 5 l'11 ottobre e 3 il 12.")
ver("strada: 5,00 km" in str(volte) and "strada: 3,00 km" in str(volte) and "<trkpt" not in str(volte), "l'AI riceve i conti, non i punti", str(volte)[-900:])
# ---- quindici mail corte si leggono in una volta, anche dette con «*.eml»; i nomi nuovi scritti tutti in una parola sola
(DOC / "mail").mkdir(exist_ok=True)
for i in range(15):
    (DOC / "mail" / f"m{i:02}.eml").write_bytes(f"From: Ada <ada@posta.test>\r\nTo: io@posta.test\r\nSubject: corso {i}\r\nDate: Mon, 28 Dec 2026 08:{i:02}:00 +0100\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nVengo anch'io, numero {i}.\r\n".encode())
e = file_pc.esegui({"azione": "leggi", "file": ["mail/*.eml"], "cartella": "Documenti"})
ver(e.get("ok") and len(e.get("documenti") or ()) == 15, "quindici mail in un colpo", str(e)[:300])
_, volte = jack("Nei Documenti, nella cartella mail, ci sono quindici mail: chi viene al corso?", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/mail", "file": ["*.eml"]})], "Viene Ada, quindici volte.")
ver(all(f"numero {i}." in str(volte) for i in range(15)), "l'AI le riceve tutte", str(volte)[-500:])
for come in ("1 m00.eml; 2 m01.eml; 3 m02.eml", "1 m00.eml, 2 m01.eml, 3 m02.eml", '["1 m00.eml", "2 m01.eml", "3 m02.eml"]'):
    e = file_pc.esegui({"azione": "rinomina", "cartella": "Documenti/mail", "file": ["m00.eml", "m01.eml", "m02.eml"], "nomi": come})
    ver(e.get("ok") and all((DOC / "mail" / f"{i + 1} m0{i}.eml").exists() for i in range(3)), f"ognuno il suo nome: {come[:30]}", str(e)[:400])
    file_pc.esegui({"azione": "annulla"})
e = file_pc.esegui({"azione": "rinomina", "cartella": "Documenti/mail", "file": ["m00.eml", "m01.eml", "m02.eml"], "nomi": "Corso"})
ver(e.get("ok") and (DOC / "mail" / "Corso 1.eml").exists(), "un nome per tutti: coi numeri, come prima", str(e)[:300])
t0 = time.thread_time()
for x in ("<trk ", "<trk>", "<trkseg>", '<trkpt lat="1" lon="1">', '<trkpt lat="1', "<coordinates>", "<name>", "<a:", "<ele>" + "1" * 50, "<time>2026-", "<Placemark>"):
    T.letta("<gpx>" + x * 60000), T.letta("<kml>" + x * 60000)
T.letta("<gpx><trk><trkseg>" + '<trkpt lat="1.0" lon="1.0"><ele>1</ele></trkpt>' * 60000 + "</trkseg></trk></gpx>")
ver(time.thread_time() - t0 < 12, "file rovinati ed enormi", time.thread_time() - t0)
print("tempo", round(time.thread_time() - t0, 1))
fine()
