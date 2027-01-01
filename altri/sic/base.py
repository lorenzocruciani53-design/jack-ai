import os, pathlib, sys
RADICE = pathlib.Path(os.environ["JACK_COPIA"])
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", DATI_LOCALI="")
