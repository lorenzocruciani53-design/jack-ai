"""Segreti nel database: due passaggi cifrati, link per la password solo come impronta, password lunghe intere,
account bloccati a mano fuori da ogni dispositivo."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
from app import auth, due_passaggi, preferenze, users

ok = True


def ver(c, m):
    global ok
    print(("OK   " if c else "FAIL ") + m)
    ok &= bool(c)


users.registra("carla", "carla@esempio.it", "a" * 80 + "FINE", confermata=True)
ver(users.verifica_password("carla", "a" * 80 + "FINE"), "password lunga: giusta")
ver(not users.verifica_password("carla", "a" * 80 + "ALTRO"), "password lunga: conta anche dopo il 72° carattere")
# hash di prima (bcrypt diretto) ancora validi
import bcrypt
users._ottieni_backend()._utenti["carla"]["password_hash"] = bcrypt.hashpw(b"vecchia-123", bcrypt.gensalt()).decode()
ver(users.verifica_password("carla", "vecchia-123"), "le password salvate prima funzionano ancora")

segreto, _ = due_passaggi.inizia("carla")
salvato = preferenze.interni("carla").get("_2fa") or {}
ver("segreto" not in salvato and segreto not in str(salvato), "il segreto dei due passaggi è cifrato nel database")
codice = due_passaggi._codice(segreto, int(__import__("time").time() // 30))
ver(due_passaggi.conferma("carla", codice) is not None, "si accende col codice dell'app")
ver(due_passaggi.attivo("carla"), "acceso")
# chi l'aveva acceso prima: segreto in chiaro, poi cifrato al primo uso
preferenze.aggiorna_interni("carla", lambda d: d["_2fa"].update(segreto=segreto, ultimo=0) or d["_2fa"].pop("cifrato"))
ver(due_passaggi.verifica("carla", due_passaggi._codice(segreto, int(__import__("time").time() // 30) + 1)), "vecchio segreto in chiaro: vale")
ver("segreto" not in (preferenze.interni("carla").get("_2fa") or {}), "...e da lì resta solo cifrato")

token = users.genera_reset("carla")
ver(users._ottieni_backend()._utenti["carla"]["reset_token"] != token, "nel database solo l'impronta del link")
ver(users.consuma_reset(token) == "carla", "il link funziona")
ver(users.consuma_reset(token) is None, "una volta sola")

users.registra("dino", "dino@esempio.it", "password-123", confermata=True)
tok = auth.create_session_token("dino")
ver(auth.read_session(tok) is not None, "sessione valida")
users._ottieni_backend()._utenti["dino"]["stato"] = "bloccato"   # bloccato a mano, senza passare da Jack
users._BLOCCATI.clear()
ver(auth.read_session(tok) is None, "bloccato nel database: la sessione non vale più")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
