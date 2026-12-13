"""Programma del collegamento PC per Jack Code: python -m app.agente_pc (dalla cartella di Jack).

Tiene il PC collegato al server di Jack anche a finestra chiusa; parte con Windows
(Esecuzione automatica) e dalla finestra di Jack. Ne gira uno solo: il secondo si chiude.
"""
import asyncio
import socket
import sys

PORTA_UNICO = 8799  # solo per capire se un altro agente e' gia' acceso, non riceve niente


def main() -> int:
    segnaposto = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        segnaposto.bind(("127.0.0.1", PORTA_UNICO))
    except OSError:
        return 0  # ce n'e' gia' uno acceso
    from . import collegamento_pc

    try:
        asyncio.run(collegamento_pc.agente())
    except KeyboardInterrupt:
        return 0
    segnaposto.close()  # libera il posto, poi riparte col codice aggiornato
    collegamento_pc.avvia_agente()
    return 0


if __name__ == "__main__":
    sys.exit(main())
