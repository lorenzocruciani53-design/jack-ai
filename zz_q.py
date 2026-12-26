import sys, datetime
sys.path.insert(0, "tests")
import casa_finta
import carte_finte as CF
from app import di_quale_documento as D, entro_quando as E
for frase in (CF.PORTONCINO, CF.ATTESTATI_CHIESTO,
              "Butta le offerte scadute e scrivi al tecnico che la caldaia la voglio entro marzo.",
              "Quelli scaduti mettili in Scaduti e quelli validi in Buoni.",
              "Sposta in Archivio le polizze scadute, e anche quella della moto."):
    print("==", frase[:150])
    for g, t in D.pezzi(frase):
        print("   ", repr(g), "|", t[:110].replace("\n", " "), "|", E.limite(t, CF.OGGI))
