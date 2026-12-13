"""Ultimo passo del file «Collega-questo-PC»: python -m app.collega_pc <server> <codice> <utente>."""
import sys

from . import collegamento_pc


def main() -> int:
    if len(sys.argv) != 4:
        return 1
    collegamento_pc.salva_config_agente(*sys.argv[1:4])
    collegamento_pc.imposta_avvio_automatico(True)
    collegamento_pc.avvia_agente()
    return 0


if __name__ == "__main__":
    sys.exit(main())
