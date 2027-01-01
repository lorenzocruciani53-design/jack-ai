"""Chi ha un piano: i messaggi normali e le foto li fa il modello veloce di Claude (non i gratuiti del piano Gratis).
Gratis e banco di prova mai. Il messaggio resta 1 credito se il modello veloce costa poco."""
import asyncio, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", OPENROUTER_API_KEY="", GROQ_API_KEY="",
                  GEMINI_API_KEY="", NVIDIA_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="finta", JACK_PERSONALE="")
from app import ai_router, config, crediti, piani, preferenze, provider_claude, users
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702

config.ANTHROPIC_API_KEY = "finta"
ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


chiamate = []


async def finta_chiama(messages, tools=None, effort="high", su_testo=None, veloce=False, **altro):
    if not provider_claude.disponibile():  # come la vera: per Gratis non parte
        raise provider_claude.ClaudeNonDisponibile("non per questo utente")
    chiamate.append({"veloce": veloce, "immagine": any(isinstance(m.get("content"), list) for m in messages)})
    await crediti.addebita_dollari(0.0008 if veloce else 0.05, veloce)
    return {"choices": [{"message": {"role": "assistant", "content": "Ciao!"}}]}

provider_claude.chiama = finta_chiama
from datetime import datetime, timedelta, timezone
for nome in ("pina", "gino"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)  # parte con la prova di Plus
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
preferenze.aggiorna_interni("gino", lambda d: d.__setitem__("_prova", dict(finita)))


async def scrivi(chi, testo="Perché gli uccelli cantano al mattino?", allegati=None):
    chiamate.clear()
    await crediti.inizia(chi)
    return await ai_router.chat_completion([], testo, image_data_url=allegati, username=chi)


async def main():
    print("piano di pina:", piani.piano_di("pina"))
    await scrivi("pina")
    ver(chiamate and chiamate[0]["veloce"], "Plus: risponde il modello veloce")
    s = preferenze.interni("pina").get("_crediti") or {}
    ver(not (s.get("per_tipo") or {}).get("claude"), "un messaggio economico non scala crediti in piu' (li copre il messaggio)")
    try:
        await scrivi("gino")
    except Exception as exc:  # noqa: BLE001 - senza servizi gratuiti configurati Gratis non ha chi risponde
        print("     (gratis senza servizi gratuiti:", type(exc).__name__, ")")
    ver(not chiamate, "Gratis: Claude mai")
    foto = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    r = await scrivi("pina", "Cosa c'e' in questa foto?", foto)
    ver(chiamate and chiamate[0]["veloce"] and chiamate[0]["immagine"], "Plus con una foto: la guarda il modello veloce")
    ver(r.get("reply") == "Ciao!", "la risposta arriva")
    crediti._UTENTE.set(None)
    await crediti.inizia("banco_jack")
    ver(not crediti.paga_il_modello_veloce(), "banco di prova: mai il modello che costa")

asyncio.run(main())
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
