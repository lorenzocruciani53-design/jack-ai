import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
sorgente = pathlib.Path(ai_router.__file__).read_text(encoding="utf-8")
ok("pc_guarda_schermo" in ai_router.VERIFICA_SCHERMO and ai_router._AGISCE_SULLO_SCHERMO <= ai_router.pc.NOMI_STRUMENTI_PC, "la verifica nomina strumenti che esistono")
ok('stato["verificato"] = True' in sorgente, "si controlla una volta sola")
ok("in una riga sola il piano" in ai_router.pc.SYSTEM_PROMPT_PC, "Jack dice il piano prima di un lavoro lungo")
