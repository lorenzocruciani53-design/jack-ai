"""Quello che la guida (guida.py) sa gia' senza chiedere a un'AI: l'indirizzo dei siti piu' usati, da dove si passa di solito per le cose
che si chiedono piu' spesso, e che cosa vuol dire un pulsante scritto in inglese.

Sono tabelle: qui non si decide niente. Una strada dice i nomi che quei pulsanti hanno di solito, dal piu' vicino alla cosa voluta al piu'
lontano; se nella pagina non c'e' nessuno di quei nomi sceglie l'AI, con la strada come suggerimento.
"""
from __future__ import annotations

import functools
import re

from . import guida_versi, pc_pagina, rischi

_I = re.IGNORECASE


def piano(testo) -> str:
    """Minuscole, senza accenti, spazi semplici: «Contraseña» e «contrasena» sono la stessa parola."""
    return " ".join(pc_pagina.senza_accenti(str(testo or "")).replace("’", "'").replace("‘", "'").lower().split())


# ------------------------------------------------------------------ i siti
# nome detto dall'utente -> (come si scrive, indirizzo). Solo siti ufficiali; «|» separa i modi di dirlo.
_SITI = {
    # Google e Microsoft
    "account google|account di google|google account|gmail account": ("Google", "https://myaccount.google.com/"),
    "gmail|posta di google|google mail": ("Gmail", "https://mail.google.com/"),
    "google drive|drive di google": ("Google Drive", "https://drive.google.com/"),
    "google calendar|calendario di google": ("Google Calendar", "https://calendar.google.com/"),
    "google foto|google photos": ("Google Foto", "https://photos.google.com/"),
    "google maps": ("Google Maps", "https://www.google.com/maps"),
    "google cloud|google cloud console": ("Google Cloud", "https://console.cloud.google.com/"),
    "google play console|play console": ("Google Play Console", "https://play.google.com/console"),
    "google analytics": ("Google Analytics", "https://analytics.google.com/"),
    "google ads": ("Google Ads", "https://ads.google.com/"),
    "search console|google search console": ("Search Console", "https://search.google.com/search-console"),
    "google ai studio|ai studio": ("AI Studio", "https://aistudio.google.com/"),
    "firebase": ("Firebase", "https://console.firebase.google.com/"),
    "youtube studio": ("YouTube Studio", "https://studio.youtube.com/"),
    "youtube": ("YouTube", "https://www.youtube.com/"),
    "google": ("Google", "https://myaccount.google.com/"),
    "account microsoft|account di microsoft|microsoft account": ("Microsoft", "https://account.microsoft.com/"),
    "outlook|hotmail": ("Outlook", "https://outlook.live.com/mail/"),
    "onedrive|one drive": ("OneDrive", "https://onedrive.live.com/"),
    "microsoft 365|office 365|office online": ("Microsoft 365", "https://www.office.com/"),
    "microsoft teams": ("Microsoft Teams", "https://teams.microsoft.com/"),
    "azure": ("Azure", "https://portal.azure.com/"),
    "microsoft": ("Microsoft", "https://account.microsoft.com/"),
    "icloud": ("iCloud", "https://www.icloud.com/"),
    "apple id|account apple|id apple": ("Apple", "https://account.apple.com/"),
    # social e chat
    "facebook": ("Facebook", "https://www.facebook.com/"), "instagram|insta": ("Instagram", "https://www.instagram.com/"),
    "messenger": ("Messenger", "https://www.messenger.com/"), "threads": ("Threads", "https://www.threads.com/"),
    "tiktok|tik tok": ("TikTok", "https://www.tiktok.com/"), "twitter|x.com": ("X", "https://x.com/"),
    "linkedin": ("LinkedIn", "https://www.linkedin.com/"), "pinterest": ("Pinterest", "https://www.pinterest.it/"),
    "reddit": ("Reddit", "https://www.reddit.com/"), "snapchat": ("Snapchat", "https://www.snapchat.com/"),
    "whatsapp web|whatsapp": ("WhatsApp Web", "https://web.whatsapp.com/"), "telegram web|telegram": ("Telegram", "https://web.telegram.org/"),
    "discord": ("Discord", "https://discord.com/app"), "twitch": ("Twitch", "https://www.twitch.tv/"),
    "slack": ("Slack", "https://slack.com/"), "zoom": ("Zoom", "https://zoom.us/"),
    # film, musica, giochi
    "wikipedia": ("Wikipedia", "https://it.wikipedia.org/"), "netflix": ("Netflix", "https://www.netflix.com/"), "disney ?plus|disney\\+": ("Disney+", "https://www.disneyplus.com/"),
    "prime video": ("Prime Video", "https://www.primevideo.com/"), "dazn": ("DAZN", "https://www.dazn.com/"),
    "rai ?play": ("RaiPlay", "https://www.raiplay.it/"), "now tv": ("NOW", "https://www.nowtv.it/"),
    "sky": ("Sky", "https://www.sky.it/"), "spotify": ("Spotify", "https://www.spotify.com/it/account/overview/"),
    "steam": ("Steam", "https://store.steampowered.com/"), "epic games": ("Epic Games", "https://store.epicgames.com/it/"),
    "playstation": ("PlayStation", "https://www.playstation.com/it-it/"), "xbox": ("Xbox", "https://www.xbox.com/it-IT/"),
    "nintendo": ("Nintendo", "https://accounts.nintendo.com/"), "roblox": ("Roblox", "https://www.roblox.com/"),
    # comprare e mangiare
    "amazon prime|amazon": ("Amazon", "https://www.amazon.it/"), "ebay": ("eBay", "https://www.ebay.it/"),
    "subito\\.it|subito it|su subito|di subito": ("Subito", "https://www.subito.it/"), "vinted": ("Vinted", "https://www.vinted.it/"),
    "zalando": ("Zalando", "https://www.zalando.it/"), "ikea": ("IKEA", "https://www.ikea.com/it/it/"),
    "media ?world": ("MediaWorld", "https://www.mediaworld.it/"), "unieuro": ("Unieuro", "https://www.unieuro.it/"),
    "aliexpress|ali express": ("AliExpress", "https://it.aliexpress.com/"), "temu": ("Temu", "https://www.temu.com/it"),
    "etsy": ("Etsy", "https://www.etsy.com/it/"), "decathlon": ("Decathlon", "https://www.decathlon.it/"),
    "just ?eat": ("Just Eat", "https://www.justeat.it/"), "deliveroo": ("Deliveroo", "https://deliveroo.it/"), "glovo": ("Glovo", "https://glovoapp.com/"),
    # soldi
    "paypal|pay pal": ("PayPal", "https://www.paypal.com/it/home"), "stripe": ("Stripe", "https://dashboard.stripe.com/"),
    "revolut": ("Revolut", "https://app.revolut.com/"), "satispay": ("Satispay", "https://www.satispay.com/it-it/"), "klarna": ("Klarna", "https://www.klarna.com/it/"),
    "poste italiane|poste ?pay|sito delle poste|poste": ("Poste Italiane", "https://www.poste.it/"), "poste ?mobile": ("PosteMobile", "https://www.postemobile.it/"),
    # banche, carte, investimenti (aperti e controllati uno per uno il 27/12/2026: cercandoli su internet, in cima c'e' anche chi si finge loro)
    "intesa san ?paolo|banca intesa": ("Intesa Sanpaolo", "https://www.intesasanpaolo.com/"), "uni ?credit": ("UniCredit", "https://www.unicredit.it/"), "banco bpm|bpm": ("Banco BPM", "https://www.bancobpm.it/"),
    "bper(?: banca)?": ("BPER Banca", "https://www.bper.it/"), "credem": ("Credem", "https://www.credem.it/"), "banca mediolanum|mediolanum": ("Banca Mediolanum", "https://www.bancamediolanum.it/"),
    "banca fineco|fineco(?: ?bank)?": ("Fineco", "https://it.finecobank.com/"), "banca sella|sella": ("Banca Sella", "https://www.sella.it/"), "bnl": ("BNL", "https://bnl.it/"),
    "ing direct|banca ing|conto arancio|ing(?!\\.)": ("ING", "https://www.ing.it/"), "banca mps|mps|monte dei paschi(?: di siena)?": ("Monte dei Paschi", "https://www.mps.it/"), "cr[eé]dit agricole": ("Crédit Agricole", "https://www.credit-agricole.it/"),
    "mediobanca premier|che ?banca": ("Mediobanca Premier", "https://www.mediobancapremier.com/"), "widiba": ("Widiba", "https://www.widiba.it/"), "banca etica": ("Banca Etica", "https://www.bancaetica.it/"), "deutsche bank": ("Deutsche Bank", "https://www.deutsche-bank.it/"),
    "hype": ("HYPE", "https://www.hype.it/"), "n26": ("N26", "https://n26.com/it-it"), "isy ?bank": ("isybank", "https://www.isybank.com/it/"), "wise": ("Wise", "https://wise.com/it"), "western union": ("Western Union", "https://www.westernunion.com/it/it/home.html"),
    "american express|amex": ("American Express", "https://www.americanexpress.com/it-it/"), "nexi": ("Nexi", "https://www.nexi.it/it"), "compass": ("Compass", "https://www.compass.it/"), "findomestic": ("Findomestic", "https://www.findomestic.it/"),
    "agos": ("Agos", "https://www.agos.it/"), "scala ?pay": ("Scalapay", "https://www.scalapay.com/"), "telepass": ("Telepass", "https://www.telepass.com/it/privati"),
    "coinbase": ("Coinbase", "https://www.coinbase.com/it"), "binance": ("Binance", "https://www.binance.com/"), "kraken": ("Kraken", "https://www.kraken.com/"), "bit ?panda": ("Bitpanda", "https://www.bitpanda.com/it"), "trade republic": ("Trade Republic", "https://traderepublic.com/it-it"),
    "e ?toro": ("eToro", "https://www.etoro.com/"), "de ?giro": ("DEGIRO", "https://www.degiro.it/"), "directa": ("Directa", "https://www.directa.it/"), "money ?farm": ("Moneyfarm", "https://www.moneyfarm.com/it/"), "scalable(?: capital)?": ("Scalable Capital", "https://it.scalable.capital/"),
    # assicurazioni
    "unipol(?: ?sai)?": ("Unipol", "https://www.unipol.it/"), "assicurazioni generali|generali assicurazioni|generali": ("Generali", "https://www.generali.it/"), "allianz": ("Allianz", "https://www.allianz.it/"), "genertel": ("Genertel", "https://www.genertel.it/"),
    "zurich connect": ("Zurich Connect", "https://www.zurich.it/zurich-connect"), "prima assicurazioni|prima\\.it": ("Prima Assicurazioni", "https://www.prima.it/"), "axa": ("AXA", "https://www.axa.it/"), "conte assicurazioni|conte\\.it": ("ConTe.it", "https://www.conte.it/"), "verti": ("Verti", "https://www.verti.it/"),
    # corrieri
    "brt|bartolini": ("BRT", "https://www.brt.it/"), "gls": ("GLS", "https://gls-group.com/IT/it/home/"), "dhl": ("DHL", "https://www.dhl.com/"), "ups": ("UPS", "https://www.ups.com/"), "fed ?ex": ("FedEx", "https://www.fedex.com/"),
    # luce, gas, telefono
    "enel(?: energia)?": ("Enel", "https://www.enel.it/"), "plenitude|eni plenitude": ("Plenitude", "https://eniplenitude.com/"),
    "edison": ("Edison", "https://edison.it/"), "windtre|wind ?tre|wind 3": ("WINDTRE", "https://www.windtre.it/"),
    "vodafone": ("Vodafone", "https://www.vodafone.it/"), "iliad": ("iliad", "https://www.iliad.it/"), "fastweb": ("Fastweb", "https://www.fastweb.it/"),
    "tim": ("TIM", "https://www.tim.it/"),
    # viaggi
    "trenitalia": ("Trenitalia", "https://www.trenitalia.com/"), "italo(?: treno)?": ("Italo", "https://www.italotreno.com/it"),
    "flixbus": ("FlixBus", "https://www.flixbus.it/"), "ryanair": ("Ryanair", "https://www.ryanair.com/it/it"), "easyjet": ("easyJet", "https://www.easyjet.com/it"),
    "ita airways": ("ITA Airways", "https://www.ita-airways.com/it_it"), "booking(?:\\.com)?": ("Booking.com", "https://www.booking.com/"),
    "airbnb": ("Airbnb", "https://www.airbnb.it/"), "tripadvisor": ("Tripadvisor", "https://www.tripadvisor.it/"),
    "blablacar|bla bla car": ("BlaBlaCar", "https://www.blablacar.it/"), "the ?fork": ("TheFork", "https://www.thefork.it/"),
    # Stato
    "inps": ("INPS", "https://www.inps.it/"), "agenzia (?:delle )?entrate": ("Agenzia delle Entrate", "https://www.agenziaentrate.gov.it/"),
    "agenzia (?:delle )?entrate[ -]*riscossione|riscossione|equitalia": ("Agenzia Entrate-Riscossione", "https://www.agenziaentrateriscossione.gov.it/"), "inail": ("INAIL", "https://www.inail.it/"), "noi ?pa": ("NoiPA", "https://noipa.mef.gov.it/"), "pago ?pa": ("pagoPA", "https://www.pagopa.gov.it/"),
    "anpr|anagrafe nazionale": ("Anagrafe nazionale", "https://www.anagrafenazionale.interno.it/"), "app io|io app": ("IO", "https://ioapp.it/"), "fascicolo sanitario(?: elettronico)?": ("Fascicolo Sanitario", "https://www.fascicolosanitario.gov.it/"),
    "portale dell['’] ?automobilista": ("Portale dell'Automobilista", "https://www.ilportaledellautomobilista.it/"), "agenda passaport[oi]": ("Agenda Passaporto", "https://passaportonline.poliziadistato.it/"), "agenda cie": ("Agenda CIE", "https://www.prenotazionicie.interno.gov.it/"),
    # lavoro, scuola, file
    "canva": ("Canva", "https://www.canva.com/"), "figma": ("Figma", "https://www.figma.com/"), "notion": ("Notion", "https://www.notion.so/"),
    "trello": ("Trello", "https://trello.com/"), "asana": ("Asana", "https://app.asana.com/"), "dropbox": ("Dropbox", "https://www.dropbox.com/"),
    "wetransfer|we transfer": ("WeTransfer", "https://wetransfer.com/"), "mailchimp": ("Mailchimp", "https://mailchimp.com/"),
    "duolingo": ("Duolingo", "https://www.duolingo.com/"), "udemy": ("Udemy", "https://www.udemy.com/"), "coursera": ("Coursera", "https://www.coursera.org/"),
    "wordpress": ("WordPress", "https://wordpress.com/"), "wix": ("Wix", "https://www.wix.com/"), "shopify": ("Shopify", "https://www.shopify.com/it"),
    "aruba": ("Aruba", "https://www.aruba.it/"), "godaddy|go daddy": ("GoDaddy", "https://www.godaddy.com/it-it"), "namecheap": ("Namecheap", "https://www.namecheap.com/"),
    # chi programma
    "github|git hub": ("GitHub", "https://github.com/"), "gitlab": ("GitLab", "https://gitlab.com/"), "vercel": ("Vercel", "https://vercel.com/"),
    "netlify": ("Netlify", "https://app.netlify.com/"), "render": ("Render", "https://dashboard.render.com/"), "supabase": ("Supabase", "https://supabase.com/dashboard"),
    "cloudflare|cloud flare": ("Cloudflare", "https://dash.cloudflare.com/"), "railway": ("Railway", "https://railway.com/"), "heroku": ("Heroku", "https://dashboard.heroku.com/"),
    "digital ?ocean": ("DigitalOcean", "https://cloud.digitalocean.com/"), "aws|amazon web services": ("AWS", "https://console.aws.amazon.com/"),
    "open ?router": ("OpenRouter", "https://openrouter.ai/"), "groq": ("Groq", "https://console.groq.com/"), "openai|open ai": ("OpenAI", "https://platform.openai.com/"),
    "chat ?gpt": ("ChatGPT", "https://chatgpt.com/"), "anthropic": ("Anthropic", "https://console.anthropic.com/"), "claude": ("Claude", "https://claude.ai/"),
    "gemini": ("Gemini", "https://gemini.google.com/"), "mistral": ("Mistral", "https://console.mistral.ai/"), "hugging ?face": ("Hugging Face", "https://huggingface.co/"),
    "nvidia": ("NVIDIA", "https://build.nvidia.com/"), "eleven ?labs": ("ElevenLabs", "https://elevenlabs.io/"), "resend": ("Resend", "https://resend.com/"),
    "twilio": ("Twilio", "https://console.twilio.com/"), "npm": ("npm", "https://www.npmjs.com/"),
}
# Da dove si scaricano i programmi: le pagine di chi li fa. Cercandoli su internet capitano le copie, con dentro altro (provate tutte il 27/12/2026).
_DA_SCARICARE = {
    "whatsapp(?: desktop)?": ("WhatsApp", "https://www.whatsapp.com/download"), "telegram(?: desktop)?": ("Telegram", "https://desktop.telegram.org/"), "signal": ("Signal", "https://signal.org/download/"),
    "discord": ("Discord", "https://discord.com/download"), "zoom": ("Zoom", "https://zoom.us/download"), "(?:microsoft )?teams": ("Microsoft Teams", "https://www.microsoft.com/it-it/microsoft-teams/download-app"),
    "(?:google )?chrome": ("Google Chrome", "https://www.google.com/chrome/"), "(?:mozilla )?firefox": ("Firefox", "https://www.firefox.com/"), "(?:microsoft )?edge": ("Microsoft Edge", "https://www.microsoft.com/it-it/edge/download"),
    "brave": ("Brave", "https://brave.com/download/"), "opera": ("Opera", "https://www.opera.com/it/download"), "(?:mozilla )?thunderbird": ("Thunderbird", "https://www.thunderbird.net/it/"),
    "vlc(?: media player)?": ("VLC", "https://www.videolan.org/vlc/"), "spotify": ("Spotify", "https://www.spotify.com/download/"), "itunes": ("iTunes", "https://www.apple.com/itunes/"), "audacity": ("Audacity", "https://www.audacityteam.org/download/"),
    "obs(?: studio)?": ("OBS Studio", "https://obsproject.com/download"), "handbrake": ("HandBrake", "https://handbrake.fr/downloads.php"), "gimp": ("GIMP", "https://www.gimp.org/downloads/"), "inkscape": ("Inkscape", "https://inkscape.org/release/"),
    "blender": ("Blender", "https://www.blender.org/download/"), "canva": ("Canva", "https://www.canva.com/download/"), "figma": ("Figma", "https://www.figma.com/downloads/"),
    "steam": ("Steam", "https://store.steampowered.com/about/"), "epic games(?: launcher| store)?": ("Epic Games", "https://store.epicgames.com/download"), "minecraft": ("Minecraft", "https://www.minecraft.net/it-it/download"), "roblox": ("Roblox", "https://www.roblox.com/download"),
    "libre ?office": ("LibreOffice", "https://it.libreoffice.org/"), "open ?office": ("OpenOffice", "https://www.openoffice.org/it/download/"), "(?:adobe )?(?:acrobat )?reader|(?:adobe )?acrobat": ("Adobe Acrobat Reader", "https://get.adobe.com/it/reader/"),
    "7[ -]?zip": ("7-Zip", "https://www.7-zip.org/"), "win ?rar": ("WinRAR", "https://www.win-rar.com/"), "dropbox": ("Dropbox", "https://www.dropbox.com/install"), "google drive": ("Google Drive", "https://www.google.com/drive/download/"),
    "team ?viewer": ("TeamViewer", "https://www.teamviewer.com/it/download/"), "any ?desk": ("AnyDesk", "https://anydesk.com/it/downloads"), "q?bittorrent": ("qBittorrent", "https://www.qbittorrent.org/download"), "rufus": ("Rufus", "https://rufus.ie/it/"),
    "malwarebytes": ("Malwarebytes", "https://www.malwarebytes.com/mwb-download"), "ccleaner": ("CCleaner", "https://www.ccleaner.com/it-it/ccleaner/download"), "java": ("Java", "https://www.java.com/it/download/"),
    "python": ("Python", "https://www.python.org/downloads/"), "node(?:[. ]?js)?": ("Node.js", "https://nodejs.org/en/download"), "git": ("Git", "https://git-scm.com/downloads"), "(?:vs ?code|visual studio code)": ("Visual Studio Code", "https://code.visualstudio.com/download"),
    "notepad(?: ?\\+\\+| plus plus)": ("Notepad++", "https://notepad-plus-plus.org/downloads/"), "postman": ("Postman", "https://www.postman.com/downloads/"), "arduino(?: ide)?": ("Arduino", "https://www.arduino.cc/en/software/"),
    "claude(?: desktop)?": ("Claude", "https://claude.ai/download"), "chat ?gpt": ("ChatGPT", "https://chatgpt.com/download"), "cursor": ("Cursor", "https://cursor.com/download"),
    "android studio": ("Android Studio", "https://developer.android.com/studio"), "docker(?: desktop)?": ("Docker", "https://www.docker.com/products/docker-desktop/"), "github desktop": ("GitHub Desktop", "https://desktop.github.com/download/"),
    "davinci(?: resolve)?": ("DaVinci Resolve", "https://www.blackmagicdesign.com/products/davinciresolve"), "(?:adobe )?photoshop": ("Photoshop", "https://www.adobe.com/it/products/photoshop.html"), "capcut": ("CapCut", "https://www.capcut.com/it-it/tools/desktop-video-editor"),
    "shotcut": ("Shotcut", "https://shotcut.org/download/"), "kdenlive": ("Kdenlive", "https://kdenlive.org/it/download/"), "krita": ("Krita", "https://krita.org/it/download/"), "paint\\.net": ("Paint.NET", "https://paint.net/download.html"),
    "pdf ?24(?: creator)?": ("PDF24", "https://tools.pdf24.org/it/creator"), "calibre": ("Calibre", "https://calibre-ebook.com/it/download"), "slack": ("Slack", "https://slack.com/downloads"), "notion": ("Notion", "https://www.notion.com/desktop"),
    "(?<!['’])(?:microsoft )?(?:office|word|excel|powerpoint|365)(?=\\W*$|\\s+(?:su|sul|per|nel|gratis)\\b)": ("Microsoft Office", "https://www.microsoft.com/it-it/microsoft-365/download-office"), "onedrive": ("OneDrive", "https://www.microsoft.com/it-it/microsoft-365/onedrive/download"),
    "bitwarden": ("Bitwarden", "https://bitwarden.com/download/"), "filezilla": ("FileZilla", "https://filezilla-project.org/download.php?type=client"), "winscp": ("WinSCP", "https://winscp.net/eng/download.php"), "virtual ?box": ("VirtualBox", "https://www.virtualbox.org/wiki/Downloads"),
    "battle\\.?net": ("Battle.net", "https://download.battle.net/it-it/desktop"), "ea app": ("EA app", "https://www.ea.com/it/ea-app"), "gog galaxy": ("GOG Galaxy", "https://www.gog.com/galaxy"), "ubisoft connect": ("Ubisoft Connect", "https://www.ubisoft.com/it-it/ubisoft-connect"),
    "(?:la )?nvidia app": ("NVIDIA", "https://www.nvidia.com/it-it/software/nvidia-app/"), "raspberry pi imager": ("Raspberry Pi", "https://www.raspberrypi.com/software/"), "(?:balena ?)?etcher": ("Etcher", "https://etcher.io/"), "irfanview": ("IrfanView", "https://www.irfanview.com/"),
    "sublime(?: text)?": ("Sublime Text", "https://www.sublimetext.com/download"), "pycharm": ("PyCharm", "https://www.jetbrains.com/pycharm/download/"), "proton ?vpn": ("Proton VPN", "https://protonvpn.com/it/download"),
}
_UN_PROGRAMMA = re.compile(r"(?i)\b(?:scaric\w*|install\w*|download(?:ing)?)\s+(?:(?:il|lo|la|un|una|the)\s+|l['’]\s*)?(?:(?:programma|browser|app|applicazione|software|gioco)\s+(?:(?:di|per|del|della|of)\s+|d['’])?)?(?=\S)")


def da_scaricare(testo) -> tuple[str, str] | None:
    """«Guidami a scaricare VLC»: come si scrive, e la pagina di chi lo fa. Il nome sta subito dopo: «scaricare la fattura di Spotify» e' un'altra cosa."""
    t = str(testo or "")
    for m in _UN_PROGRAMMA.finditer(t):
        for modi, (nome, url) in _DA_SCARICARE.items():
            if re.compile(rf"(?i)(?:{modi})(?![\w+-]|\.[a-z])").match(t, m.end()):   # «l'excel delle spese» e' un file suo, «Excel» un programma
                return nome, url
    return None


# Nomi che sono anche parole di tutti i giorni: valgono solo dopo «su», «di», «sul sito di»…
_ANCHE_PAROLE = re.compile(r"(?i)^(?:render|sky|tim|notion|threads|slack|zoom|azure|steam|edison|italo|groq|claude|gemini|mistral|resend|drive|railway|aruba|google|microsoft|insta|"
                           r"poste|bpm|sella|ing\(.*|mps|hype|wise|compass|kraken|e \?toro|directa|scalable.*|generali|axa|verti|ups|gls|riscossione|agos)$")
_PRIMA = r"(?:(?:su|di|da|in|con|per|a|on|in|at|for|from|of|en|sur|bei|auf|no|na|do|da|dentro(?:\s+a)?|into)\s+(?:il\s+|la\s+|un\s+)?|(?:sul|nel|del|dal|al)\s+(?:sito\s+(?:di\s+)?)?|(?:sulle|nelle|delle|dalle|alle)\s+|(?:sito|account|profilo|abbonamento)\s+(?:di\s+)?|d['’]|\bsull['’]|\b[dn]ell['’]|\b[ad]all['’]|(?<=\bdisdire\s)|(?<=\bdisdico\s)|(?<=\bdisdice\s))"


_SU = re.compile(r"(?i)\s*(?:su|sul|nel|on|at|en|sur|bei|auf|no|na)\b|\s*sull['’]")
_CON = re.compile(r"(?i)\b(?:con|tramite|usando|with|using|via|avec|mit|com)\s+(?:l['’]|il\s+|the\s+|my\s+|mon\s+|meinem\s+)?(?:mi[oa]\s+)?(?:account|profilo|accesso|login|compte|konto|cuenta|conta)?\s*(?:di\s+|d['’])?$")


@functools.lru_cache(maxsize=1)
def _elenco() -> list[tuple[re.Pattern, str, str]]:
    voci = []
    for modi, (nome, url) in _SITI.items():
        for modo in modi.split("|"):
            corpo = modo.replace(" ", r"\s+") if "?" not in modo else modo
            davanti = _PRIMA if _ANCHE_PAROLE.match(modo) else r"(?:\b(?:sul|nel|del|dal|al)\s+sito\s+(?:(?:web|internet|ufficiale)\s+)?(?:di\s+|del\s+|della\s+|dello\s+|dei\s+|delle\s+|dell['’]\s*)?|\b(?:all|dall|nell|dell|sull)['’]\s*|\b(?:su|di|da|in|con|per|a|on|in|at|for|of|en|sur|bei|auf)\s+|\bd['’]|\b)"
            voci.append((re.compile(rf"(?<![\w.@/-]){davanti}(?P<nome>{corpo})(?![\w@-]|\.\w)", _I), nome, url))
    return sorted(voci, key=lambda v: -len(v[0].pattern))   # «Google Drive» prima di «Google»


# Quello che viene dopo queste parole dice il perche', o con che cosa naviga: non dove andare.
_CONTORNO_DOPO = re.compile(r"(?i)\b(?:perch[eé]|cos[iì]|ma\s+non|che\s+(?:uso|ho|adesso|ora|l'ho)|me\s+l[oa']?\s*ha|come\s+abbiamo\s+fatto|collegat[oa]\s+a|le\s+ho\s+cercate)\b")
_CONTORNO_PRIMA = re.compile(r"(?i)\b(?:ho\s+(?:visto|letto|sentito|fatto|cambiato)|mi\s+ha\s+(?:scritto|mandato|detto)|che\s+ho\s+(?:comprato|messo|fatto))\b[^,.]{0,24}$")
_E_QUELLA = re.compile(r"(?i)(?:[,;.]|\b(?:e|ma|mentre|poi))\s*(?:anche\s+|poi\s+)?quell[aoei]\s+(?:di|d'|su|del|della|dell'|dello)?\s*$")   # «…di Facebook, quella di Gmail l'ho gia' cambiata», «…e quella di Gmail»: si comincia dalla prima


def _di_contorno(t: str, trovati: list) -> list:
    """Due siti nella frase: «disdire Netflix perche' ho fatto Prime Video» si fa su Netflix, «la password di Instagram su Google» e' quella di Instagram."""
    if len({x[3] for x in trovati}) < 2:
        return trovati
    dopo = m.start() if (m := _CONTORNO_DOPO.search(t)) else len(t) + 1
    c_e_prima = any(x[5][0] < dopo for x in trovati)
    primo = min(x[5][0] for x in trovati)
    return [x for x in trovati if not (x[5][0] >= dopo and c_e_prima) and not _CONTORNO_PRIMA.search(t[:x[5][0]]) and not (x[5][0] > primo and _E_QUELLA.search(t[:x[5][0]])) and not re.match(r"(?i)\s*su\s+google$", t[slice(*x[5])])] or trovati


# «Una PlayStation 5», «un divano IKEA usato»: la marca della cosa che vuole, non il sito dove andare.
_ANCHE_COSE = frozenset({"PlayStation", "Xbox", "Nintendo", "NVIDIA", "IKEA", "Decathlon"})
_UNA_COSI = re.compile(r"(?i)\b(?:un[oa]?|una\s+\w+|un\s+\w+|delle|dei|due|tre|qualche|vecchi[ao]|nuov[ao])\s+$")
_DI_SECONDA_MANO = re.compile(r"(?i)\b(?:usat[oaie]|di\s+seconda\s+mano|second[- ]?hand|used)\b")


def sito(testo) -> tuple[str, str, tuple[int, int]] | None:
    """Il sito nominato nella frase: (come si scrive, indirizzo, dove sta nella frase col «su» davanti). Vince quello dopo «su»: «la chiave di OpenRouter su Render» si fa su
    Render, «il dominio su Cloudflare, collegato a Render» su Cloudflare. A pari merito l'ultimo; mai quello con cui si entra («con l'account Google»)."""
    t = str(testo or "")
    trovati = [(2 if _SU.match(m[0]) else 0 if _CON.search(t[:m.end("nome") - len(m["nome"])]) else 1, m.end(), len(m["nome"]), nome, url, m.span()) for r, nome, url in _elenco() for m in r.finditer(t)
               if nome not in _ANCHE_COSE or _SU.match(m[0]) or not (_DI_SECONDA_MANO.search(t) or nome not in ("IKEA", "Decathlon") and _UNA_COSI.search(t[:m.start("nome")]))]
    if not trovati:
        return None
    *_, nome, url, dove = max(_di_contorno(t, trovati))
    return nome, url, dove


# Una chiave che passa da un sito a un altro: «la chiave API di OpenRouter su Render», «prendi il token da GitHub e mettilo su Netlify» (31/12/2026)
_UNA_CHIAVE = re.compile(r"(?i)\b(?:chiav[ei]|api[- ]?keys?|keys?|tokens?|secrets?|credenzial[ei]|webhook)\b")
_SI_METTE = re.compile(r"(?i)\b(?:mett\w*|mess[oaie]\b|incoll\w*|aggiung\w*|inser\w*|salv\w*|copi\w*|port(?:a|are|al[aoe]|arl[aoe])\b|colleg\w*|configur\w*|impost\w*|put|paste|add|set|copy|save)\b")
PRENDERE_LA_CHIAVE = "prendere la chiave API"
_LI_DENTRO = re.compile(r"(?i)(?<!\w)(?:su|sul|sulla|in|dentro(?:\s+a)?|nel|nella|a|al|alla|on|into|to|sull['’]|all['’]|nell['’])\s*(?:(?:il|la|the|my|mi[oa])\s+)?(?:(?:sito|account|progetto|server|servizio)\s+(?:(?:di|su|del)\s+)?)?$")
_DA_LI = re.compile(r"(?i)(?<!\w)(?:da|dal|dalla|di|del|della|from|of|d['’]|dall['’]|dell['’])\s*(?:(?:il|la|the|my|mi[oa])\s+)?(?:(?:sito|account)\s+(?:di\s+)?)?$")
# Il verbo piu' vicino, prima del nome, dice che cosa ci si fa li': «crea una chiave su OpenRouter e mettila nelle variabili di Render» (31/12/2026: cominciava da Render, dove la chiave non c'e').
_LI_SI_PRENDE = re.compile(r"(?i)\b(?:cre(?:a|are|ami|ala|i|o|ata)|gener\w+|prend\w+|prelev\w+|copi(?:a|are|ala|alo|ami|o|ata)|trov\w+|recuper\w+|ricav\w+|ottien\w+|ottener\w+|vedo|get|grab|create|generate|copy|find|fetch)\b")
_LI_SI_METTE = re.compile(r"(?i)\b(?:mett\w*|mess[oaie]|incoll\w*|aggiung\w*|inser\w*|salv\w*|port(?:a|are|al[aoe]|arl[aoe])|colleg\w*|configur\w*|impost\w*|us(?:a|are|al[ao]|arl[ao])|serve|variabil[ei]|put|paste|add|set|save|use)\b")
_DELLA_CHIAVE = re.compile(rf"(?i){_UNA_CHIAVE.pattern[4:]}(?:\s+(?:api|segret[ao]|nuov[ao]|mi[ao]|privat[ao]))?\s+(?:di|del|della|dell['’]|da|dal|dalla|dall['’]|from|of)\s*(?:(?:il|la|the|my|mi[oa])\s+)?(?:(?:sito|account)\s+(?:di\s+)?)?$")
_UN_INDIRIZZO = re.compile(r"(?i)(?<![\w@./-])(?:https?://)?(?P<nome>(?!\d)[a-z0-9][a-z0-9-]{0,62}(?:\.[a-z0-9-]{1,63}){0,5}\.(?:com|it|org|net|eu|io|app|dev|co|ai|me|tv|info|shop|store|online|site|gov|edu|uk|de|fr|es|pt|nl|ch|at|be|us|cloud|tech|xyz))(?![\w@-]|\.\w)(?P<poi>/[^\s,;:!?)»\"]*)?")
_CI_VA = re.compile(r"(?i)\b(?:va(?:i|do|dai|ndo)|andare|va['’]|apr(?:i|o|ire|imi)|entr(?:a|o|are)|visit\w*|naviga\w*|go|open)\b")
_LA_SUA_CHIAVE = re.compile(r"(?i)^(?:['’]s)?\s+(?:api[- ]?)?(?:keys?|tokens?|secrets?)\b")   # «my OpenAI API key»


def _nominati(t: str) -> list[tuple[int, int, str, str]]:
    """I siti detti nella frase, in ordine, una volta sola: quelli conosciuti per nome, e gli altri con l'indirizzo («nuvolaverdolini.it»). (dove sta il nome, dove finisce, come si scrive, indirizzo)."""
    trovati, presi, elenco = {}, [], _elenco()
    ospite = lambda url: re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", url).split("/")[0].lower()  # noqa: E731
    noti = {**{rischi.casa(url): (nome, url) for _r, nome, url in reversed(elenco)}, **{ospite(url): (nome, url) for _r, nome, url in reversed(elenco)}}
    for m in _UN_INDIRIZZO.finditer(t):   # prima gli indirizzi: in «openrouter.ai» il nome da solo c'e' anche lui, e «mail.verdolini.it» non e' «Mail»
        presi.append(m.span())
        suo = ospite(m["nome"])
        nome, url = noti.get(suo) or (rischi.casa(f"https://{suo}/"), f"https://{m['nome'].lower()}/")
        url = f"https://{m['nome'].lower()}{m['poi']}" if len(m["poi"] or "") > 1 else url   # proprio quella pagina
        trovati[nome] = (*trovati[nome][:3], url) if nome in trovati else (m.start("nome"), m.end(), nome, url)
    for r, nome, url in elenco:
        for m in r.finditer(t):
            da, a = m.start("nome"), m.end("nome")
            if any(da < y and x < a for x, y in presi):   # «Google Cloud» e' gia' stato letto: li' dentro «Google» non e' un altro sito
                continue
            presi.append((da, a))
            if nome not in trovati or da < trovati[nome][0]:
                trovati[nome] = (da, a, nome, trovati[nome][3] if nome in trovati else url)
    return sorted(trovati.values())


def _che_ci_si_fa(prima: str, poi: str) -> int:
    """1 = da quel sito la chiave si prende, -1 = li' si mette, 0 = non si capisce. prima e poi: la frase intorno al suo nome, fino agli altri siti."""
    if _DELLA_CHIAVE.search(prima) or _LA_SUA_CHIAVE.match(poi):   # «la chiave di OpenRouter», anche dopo «metti»
        return 1
    prende, mette, va = (max((m.start() for m in quale.finditer(prima)), default=-1) for quale in (_LI_SI_PRENDE, _LI_SI_METTE, _CI_VA))
    if max(prende, mette) > va:
        return 1 if prende > mette else -1
    prende, mette = (min((m.start() for m in quale.finditer(poi)), default=len(poi)) for quale in (_LI_SI_PRENDE, _LI_SI_METTE))   # «vai su Render e mettila nelle variabili»
    return 0 if prende == mette else 1 if prende < mette else -1


def da_e_a(testo) -> tuple[tuple[str, str], tuple[str, str]] | None:
    """Da dove si prende la chiave e dove si mette: (nome, indirizzo) di tutti e due. None = non e' una chiave da portare da un sito a un altro, o uno dei due non si sa quale sia."""
    t = str(testo or "")[:600]
    if not (_UNA_CHIAVE.search(t) and _SI_METTE.search(t)) or len(trovati := _nominati(t)) != 2:
        return None
    primo, secondo = trovati
    fa = _che_ci_si_fa(t[:primo[0]], t[primo[1]:secondo[0]]), _che_ci_si_fa(t[primo[1]:secondo[0]], t[secondo[1]:])
    come = [(bool(_DA_LI.search(t[:x[0]])), bool(_LI_DENTRO.search(t[:x[0]]))) for x in (primo, secondo)]
    if fa[0] < fa[1] if fa[0] != fa[1] else come[0][1] and not come[1][1] or come[1][0] and not come[0][0]:   # «metti su Render la chiave di OpenRouter»
        primo, secondo = secondo, primo
    return primo[2:], secondo[2:]


_DA_UN_SITO = re.compile(r"(?i)(?<!\w)(?:da|dal|dalla|from|dall['’])\s*$")
_FAMMI_UNA_CHIAVE = re.compile(rf"(?i)(?:^|[.,;:!?]\s*|\b(?:e|poi|jack|puoi|potresti|vorrei che|dovresti)\s+)(?:mi\s+)?(?:cre(?:a|are|ami|armi)|gener(?:a|are|ami|armi)|prend(?:i|ere|imi|ermi)|copi(?:a|are|ami|armi)|recuper(?:a|are|ami|armi)|otten(?:ere|ermi)|ottieni(?:mi)?|get|create|generate|grab|copy)\b"
                               rf"[^.;:!?\n]{{0,40}}?{_UNA_CHIAVE.pattern[4:]}")


def ci_manda(testo) -> bool:
    """La frase dice in quale sito lavorare: con l'indirizzo, o «su Render», «da GitHub». «Il login con Google» no."""
    t = str(testo or "")[:600]
    return any("." in t[da:a] or _LI_DENTRO.search(t[:da]) or _DA_UN_SITO.search(t[:da]) for da, a, _nome, _url in _nominati(t))


def chiave_da_un_sito(testo) -> bool:
    """«Crea una chiave API su OpenRouter», «prendi il token da GitHub e mettilo su Netlify»: si fa nel sito, e non scrivendo del codice."""
    t = str(testo or "")[:600]
    return bool(da_e_a(t)) or bool(_FAMMI_UNA_CHIAVE.search(t)) and ci_manda(t)


_SALVA = re.compile(r"^(?:save|salva|guardar|enregistrer|speichern|salvar)\b.{0,40}$")   # «Save, rebuild, and deploy» (render.com)
_LA_METTE = re.compile(r"^(?:yes, )?(?:add|aggiungi|create|crea|set|imposta|insert|inserisci|update|aggiorna|confirm|conferma|submit|invia|apply|applica|connect|collega|continue|continua|done|fatto|ok|deploy)\b.{0,32}$")
_UNA_IN_PIU = re.compile(r"\b(?:another|more|new|row|import|altr[aei]|altro|nuov[ao]|riga|importa)\b")   # «Add another» apre una riga vuota sotto, e la chiave non e' ancora salvata


def la_salva(nomi: list[str]) -> int:
    """Premuto dopo aver incollato una chiave, quel pulsante la salva? 2 = «Save», 1 = «Add secret», 0 = no."""
    if any(_UNA_IN_PIU.search(n) or COL_SUO.search(n) for n in nomi):
        return 0
    return 2 if any(_SALVA.match(n) for n in nomi) else int(any(_LA_METTE.match(n) for n in nomi))


# Certi indirizzi portano dritti al proprio conto: chi vuole solo vedere i prezzi si troverebbe davanti l'accesso.
_SENZA_CONTO = {"https://www.spotify.com/it/account/overview/": "https://www.spotify.com/it/premium/"}


def casa_giusta(url: str, obiettivo: str) -> str:
    if re.match(r"(?i)https?://(?:[a-z]{2,3}\.|www\.)?wikipedia\.org/?$", url or "") and (sigla := in_che_lingua(obiettivo)[0]):   # ogni lingua ha il suo indirizzo
        return f"https://{sigla}.wikipedia.org/"
    una = strada(obiettivo) if url in _SENZA_CONTO else None
    return _SENZA_CONTO[url] if url in _SENZA_CONTO and una and not una.accesso and una.nome != "registrarsi" else url


def di_chi(url) -> str:
    """Il nome del sito di un indirizzo, se e' uno di questi."""
    casa = lambda u: re.sub(r"(?i)^https?://(?:www\.)?", "", str(u)).split("/")[0].split(":")[0].lower()  # noqa: E731
    return next((nome for nome, u in _SITI.values() if casa(u) == casa(url)), "")


# ------------------------------------------------------------------ chi si spaccia per un altro
_SERIE = frozenset("com it org net eu edu gov int".split())
_REGALATE = frozenset("tk ml ga cf gq pw cc ws to la nu su cx io ai me co tv".split())   # hanno due lettere come un Paese, ma le prende chiunque (o sono di moda fra chi programma: per una banca non contano)
_ESCA = re.compile(r"log-?in|sign-?in|acced|access|entra|area-?(?:client|riserv)|client[ei]|secur|sicur|verific|verify|support|assist|account|help|rimbors|refund|premi|promo|offert|bonus|conferm|aggiorn|sblocc|blocc|avvis|alert|sms|conto|carta|pagament|(?:^|-)(?:it|online|web|info|app|id)(?:-|$)")
_SOLDI_E_STATO = re.compile(r"\b(?:banc\w+|bank\w*|poste\w*|cart[ae]|cont[oi]|credit\w*|pay\w*|pagament\w+|assicura\w+|insurance|inps|inail|agenzia|entrate|ministero|comune|regione|questura|spid|finanz\w+|prestit\w+|invest\w+|crypto\w*|trading|wallet)\b")
# Indirizzi veri che non si chiamano come il sito principale.
_ANCHE_LORO = frozenset("""posteitaliane.it postepay.it postemobile.it posteassicura.it unipolsai.it microsoftonline.com microsoft365.com amazonaws.com amazoncognito.com media-amazon.com amazonpay.com googleusercontent.com paypal-community.com paypal.me
paypalobjects.com intesasanpaoloassicurazioni.com intesasanpaoloprivatebanking.it intesasanpaoloprivatebanking.com unicreditgroup.eu bnpparibas.it vodafone.com netflixstudios.com aruba.it arubapec.it facebookmail.com instagram-brand.com""".split())


def _seria(fine: str) -> bool:
    ultima = fine.rsplit(".", 1)[-1]
    return ultima in _SERIE or len(ultima) == 2 and ultima not in _REGALATE


def _spezza(url) -> tuple[str, str, bool]:
    """«https://accesso.poste-it.web.app/x» → («poste-it», «web.app», True): il nome scelto da chi l'ha fatto, quello che viene dopo, e se li' dentro un sito se lo fa chiunque."""
    dove = rischi.casa(url)
    nome, _, fine = dove.partition(".")
    if "/" in dove:   # sites.google.com/view/poste
        return dove.rsplit("/", 1)[-1], dove.split("/")[0], True
    if nome in rischi.ENTI and fine.count("."):   # comune.latina.it
        altro, _, fine = fine.partition(".")
        nome = f"{nome}{altro}"
    return nome, fine, fine in rischi.DI_TUTTI


def sito_buono(url, nome) -> bool:
    """Quel sito, uscito da una ricerca, e' di chi ha nominato l'utente? Nel suo indirizzo ci sono solo parole del nome («bancaverdolini.it»), e finisce come quelli seri. «bancaverdolini.online»,
    «banca-verdolini-clienti.com», «bancaverdolini.altervista.org» no: con una password o dei soldi di mezzo, nel dubbio si chiede."""
    etichetta, fine, di_tutti = _spezza(url)
    parole = sorted({p for p in re.findall(r"[a-z0-9]{2,}", piano(str(nome).removesuffix(" sito ufficiale"))) if p not in ("il", "lo", "la", "le", "gli", "di", "da", "del", "dei", "della", "delle", "dello", "degli", "al", "in", "su", "spa", "srl")}, key=len, reverse=True)
    resto, trovate = etichetta.replace("-", ""), 0
    for p in parole:
        if p in resto:
            resto, trovate = resto.replace(p, " ", 1), trovate + 1
    return bool(parole) and not di_tutti and _seria(fine) and 2 * trovate >= len(parole) and "".join(resto.split()) in ("", "it", "italia", "spa", "srl", "gruppo", "group")


def delicato(testo) -> bool:
    """Si parla di soldi, o di un ente: li' un sito sbagliato costa caro."""
    return bool(_SOLDI_E_STATO.search(piano(testo)))


@functools.lru_cache(maxsize=1)
def _marchi() -> tuple[dict, list]:
    """Il nome dentro l'indirizzo -> come si scrive; e i nomi di banche, poste e uffici, come li mette un titolo."""
    di, titoli, soldi = {}, [], False
    for modi, (nome, url) in _SITI.items():
        etichetta = _spezza(url)[0]
        if len(etichetta) > 3 and etichetta not in ("office", "wordpress", "render", "notion", "trello", "steam", "sella", "conte", "prima", "wise", "compass", "render", "slack", "zoom", "live", "verti", "directa", "generali"):
            di.setdefault(etichetta, nome)
        if delicato(f"{modi} {nome}") or nome in ("Intesa Sanpaolo", "UniCredit", "Fineco", "Nexi", "BPER Banca", "Credem", "INPS", "ING", "BNL", "American Express", "HYPE", "N26", "Widiba", "Revolut", "Satispay", "Coinbase", "Binance"):
            titoli.append((piano(nome), nome))
    return di, titoli


def finge(url, *titoli) -> str:
    """Quella pagina si presenta come un sito che si conosce, e il suo indirizzo non e' il loro: di chi porta il nome. "" = niente di strano. Si guarda prima di far scrivere una password o una carta."""
    ospite, (etichetta, fine, di_tutti) = rischi.casa(url), _spezza(url)
    if not ospite or ospite in _ANCHE_LORO or re.fullmatch(r"[\d.]+|localhost|.*\.(?:localhost|local|test)", ospite) or rischi.ci_si_fida(ospite):
        return ""
    marchi, dei_soldi = _marchi()
    veri = {rischi.casa(u) for _n, u in _SITI.values()}
    if ospite in veri:
        return ""
    if "xn--" in ospite:   # «рoste.it» con una lettera di un altro alfabeto
        return next((" ".join(str(t).split())[:40] for t in titoli if str(t or "").strip()), ospite)
    intero = piano(re.sub(r"(?i)^https?://", "", str(url))).split("/")[0].split("@")[-1]
    for marchio, nome in marchi.items():
        pezzi = etichetta.split("-")
        dentro = marchio in pezzi or len(marchio) > 5 and (etichetta.startswith(marchio) or etichetta.endswith(marchio))
        if etichetta == marchio and _seria(fine) and not di_tutti:   # amazon.de, ikea.fr
            return ""
        if re.search(rf"(?:^|\.){marchio}\.(?:it|com|org|net|eu)\.", intero) or dentro and (di_tutti or not _seria(fine) or _ESCA.search(etichetta.replace(marchio, "-"))):
            return nome
    return next((nome for t in titoli for detto, nome in dei_soldi if re.match(rf"{re.escape(detto)}\b", piano(t))), "")


# ------------------------------------------------------------------ le strade di solito
# Le porte: da qui passa quasi tutto. Sono cercate nel nome intero di un pulsante (gia' «piano»), mai in una frase lunga.
_ACCOUNT = (r"(?:(?:il |la |i |le |vai (?:al|all') ?)?(?:mio|mia|miei|tuo|tua|my|your|mi|mon|ma|mein|minha|meu|tu) )?(?:account|profilo|profile|perfil|profil|compte|konto|conta|cuenta|area (?:personale|clienti|utente|riservata)|"
            r"myaccount|account (?:e|&|and) (?:liste|lists).{0,24})|(?:open |apri )?(?:(?:il )?menu )?(?:utente|user|account|profilo|profile)(?: menu)?|(?:foto|immagine) (?:del )?profilo|"
            r"(?:ciao|hello|hi|bentornat[oa]|bonjour|hola)[, ].{1,24}|avatar")
_IMPOSTAZIONI = (r"(?:(?:le (?:tue |mie )?|vai (?:alle|a) )?(?:impostazioni|preferenze)|settings|preferences|ajustes|configuraciones?|configuracoes|parametres|einstellungen)(?: (?:dell'?|del |di |of |de |du |do )?(?:account|profilo|generali|utente|"
                 r"e privacy|(?:and|&) privacy|progetto|project))?|(?:account|user|profile|project|workspace|organization) settings|gestisci (?:il (?:tuo )?|l'?)?(?:account|profilo)(?: .{2,20})?|manage (?:your )?(?:account|profile)(?: .{2,20})?")
_SICUREZZA = r"(?:(?:accesso|login|password|sign-?in|privacy) (?:e|&|and) )?(?:sicurezza|security|seguridad|securite|sicherheit|seguranca)(?: (?:e|&|and) (?:privacy|accesso|login|sign-?in))?(?: dell'account)?"
_GESTISCE = r"(?:gestisci |gestione |modifica |aggiorna |manage |update |edit )?(?:(?:il |la |i |le |dei |delle |del |your |my )?(?:mi[oa] |miei |mie |tu[oa] |tuoi |tue )?)"
# Dove stanno le carte, con un nome che lo dice; e le pagine dei soldi in genere.
_LE_CARTE = (rf"{_GESTISCE}(?:(?:metod[oi]|modalita|dati|informazion[ei]|info|dettagli|strument[oi]|opzion[ei]|impostazion[ei]|preferenze) (?:di |dei |del |sui |sul |per i |per il )?pagament[oi]|"
             r"cart[ae](?: (?:salvat|registrat|collegat|memorizzat|associat)[ae]| di (?:credito|debito|pagamento)(?: .{2,20})?| e (?:cont[oi]|pagamenti|metodi di pagamento))|carte|payment (?:methods?|options?|info(?:rmation)?|details|settings|preferences)|(?:saved |credit |debit |payment |saved payment )cards?|cards(?: (?:on file|and .{3,20}))?|"
             r"wallet|portafoglio|metodos? de pago|moyens? de paiement|zahlungs(?:arten|methoden?|mittel)|formas? de pagamento)")
_SOLDI = (rf"{_GESTISCE}(?:pagament[oi](?: e .{{3,20}})?|payments?(?: (?:&|and) .{{3,20}})?|billing(?: (?:&|and) .{{3,20}})?|billing (?:info(?:rmation)?|details|settings)|fatturazione(?: e .{{3,20}})?|facturacion|facturation|abrechnung|zahlung(?!s?(?:arten|method|mittel))\w*|faturamento)")
_PAGAMENTI = rf"(?:{_LE_CARTE}|{_SOLDI})"
_PIANO = r"(?:(?:il (?:mio|tuo) |my |your )?(?:abbonament[oi]|subscriptions?|membership|piano|plan|plans?|suscripcion|abonnement|abo|assinatura)(?: (?:e|&|and) .{3,24})?|(?:gestisci|manage) (?:(?:l'|il |the )?(?:tuo )?)?(?:abbonamento|subscription|membership|plan|piano|prime))"
_DATI_PERSONALI = (r"(?:(?:i (?:miei|tuoi) |le (?:mie|tue) |my |your |modifica (?:i |le )?(?:tuoi |tue )?|gestisci (?:i )?|edit )?(?:dati|informazioni|info|dettagli)(?: (?:personali|anagrafici|del profilo|dell'account|account|di contatto|utente))|(?:i (?:miei|tuoi) )dati|anagrafica|"
                   r"personal (?:info(?:rmation)?|details|data)|(?:profile|account|contact) (?:info(?:rmation)?|details)|modifica (?:il )?(?:tuo )?profilo|edit (?:your )?profile)")
_EMAIL_E_PASSWORD = r"(?:(?:e-?mail|nome utente|username|telefono|accesso|credenziali|sicurezza) (?:e|ed|&|and) password|password (?:e|ed|&|and) .{3,20}|(?:dati|credenziali|impostazioni) di accesso|login (?:details|info\w*|settings)|accesso all'account)"
_ORDINI = r"(?:(?:i (?:miei|tuoi) |my |your )?(?:ordini|orders|acquisti|purchases|pedidos|commandes|bestellungen)(?: (?:e|&|and) .{3,14})?|resi (?:e|&) ordini|returns? (?:&|and) orders|storico (?:degli )?ordini|order history)"


_RESI = r"(?:cambi|sostituzioni|resi|reso|rimborsi|returns?|refunds?|exchanges?|devoluciones|reembolsos|retours|remboursements|rucksendung(?:en)?|ruckgaben?|erstattungen|devolucoes)"   # «Cambi e resi», «Returns & Refunds»
_DAVANTI = r"(?:(?:open|apri|vai a[li]?|vai alle|vai all'|go to|show|mostra|vedi|visualizza|see|view|toggle|abrir|ouvrir|offnen) ?)?(?:(?:tutt[ie]|all) )?(?:(?:the|your|il|lo|la|le|i|gli|tuo|tue|tuoi) )*"   # «Open settings», «Vai alle impostazioni», «Tutte le fatture»
PORTA = re.compile(rf"^{_DAVANTI}(?:{_ACCOUNT}|{_IMPOSTAZIONI})$")
_PORTE = {_ACCOUNT: "nome o foto dell'account", _IMPOSTAZIONI: "impostazioni", _SICUREZZA: "sicurezza", _PAGAMENTI: "pagamenti e fatture", _SOLDI: "pagamenti e fatture", _PIANO: "abbonamento", _ORDINI: "ordini"}


SI_GUARDA = frozenset(("spedizione", "prezzi", "treni in ritardo", "cookie"))   # dette in qualunque modo («seguire un pacco») vogliono dire averla davanti
# Le cose che si cambiano scegliendo da un elenco: le parole che le dicono, e la frase della nuvoletta (guida.FRASI).
SI_SCEGLIE = {"lingua": (r"\b(?:lingu[ae]|languages?|idiomas?|langues?|sprachen?)\b", "scegli la lingua"), "valuta": (r"\b(?:valut[ae]|monet[ae]|currency|moneda|devise|wahrung|prezzi)\b", "scegli la valuta"),
              "tema scuro": (r"\b(?:tem[ai]|modalita|aspetto|color[ei]|sfondo|theme|mode|appearance)\b", "scegli il tema")}
# Un pulsante che dice solo «Italiano» o «IT» e' quello che apre l'elenco delle lingue; tante cose cosi' sono l'elenco.
UNA_LINGUA = re.compile(r"(?:italian[oa]?|english|inglese|deutsch|tedesco|german|francais|francese|french|espanol|castellano|spagnolo|spanish|portugues|portoghese|nederlands|polski|romana|cestina|magyar|svenska|norsk|dansk|suomi|turkce|catala|hrvatski|slovencina|slovenscina|gaeilge|it|en|de|fr|es|pt|nl)"
                        r"(?: ?\(?(?:[a-z]{2}|uk|us|usa|brasil|portugal|europeo|latam|latinoamerica|united kingdom|united states|international)\)?)?")
# Come lo dice lui, e come lo scrive il sito.
VALORI = (("inglese|english", "english|inglese"), ("italian[oa]?", "italiano|italian"), ("francese|french", "francais|francese|french"), ("tedesco|german", "deutsch|tedesco|german"), ("spagnolo|spanish", "espanol|castellano|spagnolo|spanish"), ("portoghese|portuguese", "portugues|portoghese|portuguese"),
          ("euro", "eur|euro"), (r"dollar[oi](?! \w+an)|usd", r"usd|us dollars?|dollar[oi] (?:statunitens|american|usa)\w*"), (r"sterlin\w+|gbp|pounds?", r"gbp|sterlin\w+|pounds? sterling"), (r"franch\w+|chf", r"chf|franc\w* svizzer\w+|swiss francs?"), ("yen|jpy", "jpy|yen"),
          (r"scur\w+|ner[oa]|dark|notte", r"scur\w+|dark|notte|night"), (r"chiar\w+|bianc\w+|light", r"chiar\w+|light"))
APRE_LE_LINGUE = re.compile(r"\b(?:lingua|language|idioma|langue|sprache)\b")
_SIGLE = ("en", "it", "fr", "de", "es", "pt")   # delle prime sei righe di VALORI


def in_che_lingua(obiettivo) -> tuple[str, str]:
    """«mettere YouTube in inglese» -> ("en", "inglese"). ("", "") = non e' una lingua di queste, o non l'ha detta."""
    if not (una := strada(obiettivo)) or una.nome != "lingua":
        return "", ""
    return next(((sigla, m[0]) for (parola, _r), sigla in zip(VALORI, _SIGLE) if (m := re.search(rf"\b(?:{parola})\b", piano(obiettivo)))), ("", ""))


def pagina_in(sigla: str, url) -> bool:
    """L'indirizzo dice che la pagina e' in quella lingua: «en.wikipedia.org», «/en-gb/», «?hl=en»."""
    return bool(sigla) and bool(re.search(rf"^https?://{sigla}\.|^https?://[^/?#]+/(?:[^?#]*/)?(?:{sigla}(?:[-_][a-z]{{2,4}})?|[a-z]{{2}}[-_]{sigla})(?:[/?#]|$)|\.{sigla}(?:-[a-z]{{2}})?\.html|[?&](?:hl|lang|lng|locale|language|lingua|l)={sigla}\b", str(url or "").lower()))


_DA_VEDERE = SI_GUARDA | frozenset(("prezzi", "fatture", "ordini", "notifiche", "dispositivi collegati", "privacy", "assistenza", "carrello", "treni in ritardo", "lingua", "recensioni"))   # dette senza un verbo («le fatture») basta arrivarci davanti


class Strada:
    """chiede: come si riconosce nella richiesta. livelli: dal piu' vicino al piu' lontano. accesso: bisogna essere entrati. via: la strada a parole, per l'AI."""
    __slots__ = ("nome", "chiede", "livelli", "accesso", "delicata", "da_vedere", "via")

    def __init__(self, nome: str, chiede: str, *livelli: str, accesso: bool = True, delicata: bool = False):
        self.nome, self.accesso, self.delicata, self.da_vedere = nome, accesso, delicata, nome in _DA_VEDERE
        self.chiede = re.compile(chiede)
        self.livelli = tuple(re.compile(rf"^{_DAVANTI}(?:{x})$") for x in livelli)
        self.via = " → ".join([detta for x in reversed(livelli) if (detta := _PORTE.get(x))] + [nome]) if livelli else ""


_CAMBIA = r"(?:cambia|cambiare|modifica|aggiorna|gestisci|imposta|change|update|edit|manage|cambiar|modificar|modifier|changer|andern|bearbeiten|alterar|editar)"
_AGGIUNGI = r"(?:aggiungi|nuov[oa]|add|new|inserisci|agregar|anadir|ajouter|hinzufugen|adicionar)"
_CREA = r"(?:crea(?:re)?|nuov[oa]|genera(?:te)?|new|create|add|aggiungi|generer|creer|erstellen|criar|crear|nueva?)"
# «Prenotare la carta d'identita'» sul sito del Comune finiva nella strada dei pagamenti (27/12/2026).
_NON_PER_PAGARE = (r" (?:d'? ?|di |dell[ao'] ?|del |dei |delle )?(?:identita|imbarco|soggiorno|circolazione|docente|cultura|giovani|servizi|merito|studente|esercito|credito cooperativo|regione|stagionale)\b| (?:fedelta|geografica|sanitaria|acquisti|intestata|regalo|igienica|verde|vantaggi|"
                   r"soci[oa]?|punti|studenti|giovani|famiglia|dedicata|elettronica|nazionale|europea|bianca|stagnella|forno|da parati|velina|sim)\b")

# «Le spese di spedizione», «l'indirizzo di spedizione»: non e' seguire un pacco, ne' spedirlo.
_NON_IL_PREZZO = r"^(?!.*\b(?:cost[aoi]\w*|prezz\w+|tariff\w+|spese|indirizz\w+)\b).*?"

# Chi vuole togliere non preme «Aggiungi», chi vuole disdire non preme «Abbonati», chi deve spostare un appuntamento non ne prenota un altro.
_DISFA = r"(?:cancell|elimin|togli|toglier|rimuov|annull|disd|disattiv|disabilit|scolleg|smett|interromp|disiscriv|remov|delet|cancel|unsubscrib|disabl|turn off)\w*"
_TOGLIE = re.compile(rf"(?:non (?:voglio|vorrei) (?:piu )?\w+|non ricev\w+|{_DISFA})\b")
_CAMBIA_QUELLO = re.compile(r"(?:spost|rimand|anticip|posticip|modific|cambi|chang|reschedul)\w*\b.{0,30}\b(?:appuntament|prenotazion|visit|vol[oi]\b|viaggi|bigliett|annunc|post\b|ordin|booking|reservation|appointment|flight)")
_FA_NUOVO = re.compile(r"(?:vai alla pagina: )?(?:\+ ?)?(?:aggiung\w*|inserisci|inserimento|crea|nuov[oa]|promuov\w*|prenota|acquista(?: di nuovo)?|compra|condividi|pubblica|firma|segui|abbonati|iscriviti|registrati|attiva|abilita|add|new|create|book|buy|share|promote|subscribe|join|enable)\b")
_ANCHE_TOGLIERE = re.compile(rf"\b(?:{_DISFA}|gestis\w+|gestione|modific\w+|manag\w+|edit|spost\w+)\b")


# I gesti, a gruppi: chi vuole vedere un documento non lo vuole firmare.
_GESTI = tuple(re.compile(rf"\b(?:{x})") for x in (
    r"(?:elimin|cancell|rimuov|togl|annull|disdi|disdet|disattiv|disiscriv|chiud|delet|remov|cancel\b|clos)\w*",
    r"(?:cambi|modific|aggiorn|caric|aggiung|inseri|sostitu|mett|impost|rinomin|cre[ao]\b|creare|nuov[oa]|pubblic|chang|edit|updat|upload|add\b|new\b)\w*",
    r"(?:scaric|esport|salv|stamp|copi[ao]|ottien|ottener|download|export|save|print)\w*",
    r"(?:invi|mand|sped|condivid|inoltr|trasmett|send|share|forward)\w*",
    r"(?:firm|sign\b(?! ?(?:in|up|out)))\w*",
    r"(?:compr|acquist|ordina\b|ordinare|pag[ao]\b|pagare|pagament|prenota\b|prenotare|rinnov|ricaric|promuov|buy\b|pay\b|book\b|order now)\w*",
    r"(?:blocc|sblocc|segnal|sospend|block|report)\w*"))


def fa_altro(obiettivo, nomi: list[str]) -> bool:
    """Un pulsante che comincia con un gesto diverso da quello che vuole: non si propone nemmeno per provare."""
    o = piano(obiettivo)
    vuole = {i for i, r in enumerate(_GESTI) if r.search(o)}
    fa = [{i for i, r in enumerate(_GESTI) if r.match(re.sub(r"^(?:vai alla pagina: |\+ ?)", "", n))} for n in nomi if n]
    return bool(fa) and all(fa) and not any(x & vuole for x in fa)


# «Modifica», «Rimuovi», «Scarica», uno in ogni riga: che cosa vuole fare, e che cosa fa quel pulsante.
_NELLE_RIGHE = tuple((re.compile(rf"\b(?:{vuole})\w*"), [re.compile(rf"(?:{fa})(?: (?:questo|questa|tutto|ora|this))?") for fa in fanno]) for vuole, *fanno in (
    (r"cambi|modific|aggiorn|corregg|sistem|chang|edit|updat", r"cambia|modifica|aggiorna|change|edit|update|matita|pencil|bearbeiten|modifier|editar", r"gestisci|manage|scegli|seleziona|passa a .{2,20}|choose|select"),
    (r"togl|tolg|elimin|cancell|rimuov|lev(?:a|are)\b|scolleg|disconnett|remov|delet|disdi|annull", r"rimuovi|elimina|cancella|togli|scollega|disconnetti|esci|annulla|disdici|remove|delete|disconnect|sign out|log out|cancel|cestino|trash|entfernen|supprimer|eliminar"),
    (r"scaric|download|stamp|esport", r"scarica|scarica (?:il )?pdf|pdf|download|stampa|esporta", r"apri|vedi|visualizza|dettagli|open|view"), (r"tracci|rintracci|segu|track|vede.{0,20}(?:pacc|spedizion|consegn)|a che punto|dov", r"traccia|segui|rintraccia|track|traccia (?:il )?(?:pacco|spedizione|ordine)|segui (?:la )?spedizione", r"dettagli|vedi dettagli|details"),
    (r"vede|guard|legg|apr(?:ire|o)\b|control|see|view|open|check", r"dettagli|vedi|apri|visualizza|mostra|leggi|vedi dettagli|details|view|open|show|see"), (r"sped|invi|mand|condivid|share|send", r"invia|condividi|share|send"), (r"us(?:are|o)\b|scegli|sceglier|impost|predefinit|use|select|choose", r"usa|scegli|seleziona|imposta come predefinit[oa]|usa questo|use|select|choose"),
    (r"paga|pagare|pay", r"paga|paga ora|pay|pay now"), (r"ricompr|riordin|di nuovo", r"ricompra|riordina|acquista di nuovo|ordina di nuovo|compra di nuovo|buy again|reorder"), (r"re(?:so|stitu)|rimbors|return|refund", r"restituisci|richiedi (?:un )?reso|effettua (?:un )?reso|reso|return|rimborso"),
))
# La riga giusta, quando sul sito si chiama con un'altra parola: «cambiare il numero di telefono» e' la riga «Cellulare».
_LA_SUA_RIGA = {"numero di telefono": r"telefono|cellulare|numero|phone|mobile", "email": r"e-?mail|posta elettronica", "password": r"password", "indirizzo di casa": r"casa|indirizzo|residenza|domicilio|spedizione|consegna|address|home", "foto del profilo": r"foto|immagine|avatar|photo|picture",
                "spedizione": r"ordine|spedizione|pacco|consegna|order|shipment|parcel", "ordini": r"ordine|spedizione|pacco|consegna|order", "annullare un ordine": r"ordine|acquisto|order",
                "metodo di pagamento": r"cart[ae]|visa|mastercard|maestro|paypal|amex|american express|iban|conto|scade|card", "verifica in due passaggi": r"(?:due|2) (?:passaggi|fattori|step)|two.?(?:factor|step)|2fa", "abbonamento": r"piano|abbonamento|plan|subscription"}


def nelle_righe(obiettivo, nomi: list[str]) -> int | None:
    """Quel pulsante, da solo, dice soltanto il gesto che vuole lui: «Modifica», per chi vuole cambiare. Di che cosa, lo dice la riga dove sta. 0 = proprio quel gesto, 1 = uno che ci porta («Dettagli», per chi segue un pacco). None = no."""
    o = piano(obiettivo)
    return min((quanto for vuole, fanno in _NELLE_RIGHE if vuole.search(o) for quanto, fa in enumerate(fanno) if any(fa.fullmatch(piano(n)) for n in nomi)), default=None)


def la_sua_riga(strada: str, riga) -> bool:
    return strada in _LA_SUA_RIGA and bool(re.search(rf"\b(?:{_LA_SUA_RIGA[strada]})\b", piano(riga)))


# «Annullare un ordine» e «Elimina account»: tutti e due tolgono, ma due cose diverse. «Annulla iscrizione» puo' essere quella della newsletter, della palestra o del sito.
_CHE_COSA = tuple(re.compile(rf"\b(?:{x})\b") for x in (
    r"account|profil[oi]|profile|utenza|iscrizione|conto|registrazione|konto|compte|cuenta|conta", r"ordin[ei]|acquist[oi]|articol[oi]|spedizion[ei]|consegn[ae]|orders?|purchases?|items?", r"prenotazion[ei]|appuntament[oi]|vol[oi]|visit[ae]|bigliett[oi]|viaggi[oi]?|camera|soggiorn[oi]|bookings?|reservations?|appointments?|flights?|trips?|tickets?",
    r"abbonament[oi]|iscrizion[ei]|pian[oi]|rinnov[oi]|prova|contratt[oi]|disdetta|subscriptions?|membership|plan|trial", r"cart[ae]|metod[oi] di pagamento|bancomat|cards?|payment methods?", r"indirizz[oi]|address(?:es)?", r"recension[ei]|reviews?|comment[oi]", r"messaggi[oi]?|chat|conversazion[ei]|messages?",
    r"foto|immagin[ei]|avatar|video|photos?|pictures?|images?", r"annunci[oi]?|ads?|listing", r"cronologia|history", r"dispositiv[oi]|devices?|computer|telefon[oi]|televisore", r"newsletter|iscrizione|email|e-?mail|comunicazioni", r"file|document[oi]|cartell[ae]|files?|folders?", r"bonific[oi]|pagament[oi]|transfer|payments?", r"progett[oi]|projects?|repository", r"post|storia|storie|stories"))


def altra_cosa(obiettivo, nomi: list[str]) -> bool:
    """Toglie, ma un'altra cosa: «Elimina account», per chi vuole annullare un ordine."""
    o = piano(obiettivo)
    vuole = {i for i, x in enumerate(_CHE_COSA) if x.search(o)}
    dette = [{i for i, x in enumerate(_CHE_COSA) if x.search(piano(n))} for n in nomi if n]
    return bool(vuole) and any(dette) and not any(d & vuole for d in dette)


# «Scollega tutti», e lui vuole scollegare un dispositivo; «Svuota carrello», per togliere un prodotto.
_TUTTI = re.compile(r"\b(?:tutt[ieao]|ogni|all|everything|everywhere|todos|todas|todo|tous|toutes|alles?)\b")
_LEVA_TUTTO = re.compile(r"^(?:si,? )?(?:svuot|empty|clear\b|(?:scolleg|disconnett|esci|elimin|cancell|rimuov|togli|annull|disattiv|blocc|disiscriv|revoc|remov|delet|clear|sign out|log out|disconnect|cancel|unsubscrib|block|turn off|disabl|supprim|losch|borrar)\w*\b.*\b(?:tutt[ieao]|ogni|all|everything|everywhere|todos|todas|todo|tous|toutes|alles?)\b)")
_UNO_SOLO = re.compile(r"^\S+ (?:(?:solo |soltanto |only )?(?:un|una|uno|one|an?|questo|questa|quel|quello|quella|this|that)\b|(?:un|quest|quell)'|(?:il |lo |la |l'|the |my )(?:mi[oa] |vecchi[oa] |ultim[oa] |old |last )?(?:dispositivo|televisore|tv|telefono|cellulare|computer|pc|tablet|messaggio|mail|email|foto|carta|indirizzo|ordine|prodotto|articolo|file|contatto|utente|commento|post|recensione|sessione|app|video|canzone|playlist|"
                        r"membro|evento|appuntamento|device|message|photo|card|address|order|item|contact|comment|review|session)\b)")


def per_tutti(obiettivo, nomi: list[str]) -> bool:
    """Quel pulsante lo fa per tutti insieme, e lui ne vuole uno solo?"""
    o = piano(obiettivo)
    return bool(_UNO_SOLO.match(o) and not _TUTTI.search(o) and any(_LEVA_TUTTO.match(x) for x in nomi))


def contrario(obiettivo, nomi: list[str]) -> bool:
    """Quel pulsante fa il contrario di quello che vuole? «Promuovi annuncio» per chi lo vuole cancellare (subito.it, 27/12/2026). «Prenota o disdici» no."""
    return _contrario(str(obiettivo or ""), tuple(nomi))


@functools.lru_cache(maxsize=2048)
def _contrario(obiettivo: str, nomi: tuple[str, ...]) -> bool:
    o = piano(obiettivo)
    return bool(_TOGLIE.match(o) or _CAMBIA_QUELLO.match(o)) and any(_FA_NUOVO.match(n) and not _ANCHE_TOGLIERE.search(n) for n in nomi) or guida_versi.opposto(o, nomi) is not None


# Disdire, spostare o rivedere una prenotazione: e' gia' presa, e «Prenota» ne farebbe un'altra.
_GIA_PRESA = (r"(?:annull|cancell|disd|elimin|modific|spost|cambi|rimand|anticip|posticip|cancel|chang|reschedul)\w*\b.{0,34}\b(?:prenotazion[ei]|appuntament[oi]|visit[ae]\b(?! (?:a|al|alla|guidata))|camera|soggiorno|vol[oi]|viaggi[oi]?|bookings?|reservations?|appointments?|flight|trip)\b|"
              r"\b(?:ved[eo]|controll|gest|trov|recuper|manag|view|see|find)\w* (?:la |il |le |i |una |my |the )?(?:mi[oa] |miei |mie )?(?:prenotazion[ei]|appuntamento|bookings?|reservations?|appointments?)\b|"
              r"\b(?:le mie|i miei|la mia|il mio|my) (?:prenotazion[ei]|appuntament[oi]|viagg[oi]|bookings?|reservations?|trips?|appointments?)\b")

# «Uscire dal gruppo», «da una chiamata», «dallo schermo intero»: non e' uscire dal proprio account.
_NON_DA = (r"(?! (?:(?:da|dal|dallo|dalla|dai|dalle|dagli)\b|dall')\s?(?:(?:un[ao']?|quest[oa']?|quel(?:l[oa'])?|mi[oa]|nostr[oa]|tutti|tutte)\s?)?(?:[ie] |il |le )?(?:grupp\w+|canal\w+|server|chiamat\w+|videochiamat\w+|riunion\w+|conferenz\w+|conversazion\w+|chat|team|squadr\w+|organizzazion\w+|famiglia|list\w+|newsletter|"
           r"mailing|community|comunit\w+|event\w+|partit\w+|gioc\w+|schermo|modalit\w+|cors[oi]|class[ei]|programma\w*|progett\w+|spazi\w*|workspace|pian[oi]|abbonament\w+|offert\w+|contratt\w+|bozz\w+|cart\w+|pagina|finestra|scheda|menu|anteprima|prova|elenc\w+|tavol\w+|stanz\w+)\b)")
# «Aggiornare la scadenza della carta»: e' sempre quella, non una nuova.
LA_STESSA_CARTA = re.compile(r"(?:aggiorn|modific|corregg|cambi|rinnov|updat|edit|chang)\w* (?:i |la |il |l'? ?|the |my )*(?:dat[ia]|scadenza|numero|intestatari\w+|cvv|expir\w+|details|info\w*)\b")
# La carta stessa e' un pulsante: «Visa •••• 4242», «Mastercard che termina con 5555».
UNA_CARTA = re.compile(r"\b(?:visa|mastercard|maestro|amex|american express|postepay|paypal|satispay|bancomat|carta|card|diners|v ?pay)\b.{0,40}(?:[•*·.x]{2,} ?\d{2,4}|\d{4})\b|\b(?:termina|finisce|scade|ending|expires)\b.{0,12}\d")
STRADE = (
    Strada("password dimenticata", r"(?:dimenticat|non (?:mi )?ricord|pers[oa]|recuper|reimpost|resett|forgot|reset|olvid|oubli|vergess|esquec).{0,30}(?:password|contrasena|mot de passe|passwort|senha)|(?:password|contrasena|passwort|senha).{0,20}(?:dimenticat|persa|forgot|olvidad|vergess)",
           r"(?:hai |ho )?(?:dimenticat[oa]|scordat[oa]|smarrit[oa]).{0,24}|password dimenticata.{0,3}|recupera(?: la)? password|reimposta(?: la)? password|non ricordi.{0,24}|(?:i )?forgot(?: (?:your|my))? (?:password|details).{0,3}|forgot.{0,14}|"
           r"reset (?:your )?password|need help.{0,14}|(?:has |hai )?olvidad[oa].{0,24}|mot de passe oublie.{0,3}|passwort vergessen.{0,3}|esquec(?:eu|i).{0,24}|problemi (?:di|con l'?) ?accesso|serve aiuto.{0,3}", accesso=False),
    Strada("password", r"password|contrasena|mot de passe|passwort|senha|parola d'ordine",
           rf"(?:{_CAMBIA}|reimposta|reset)(?: (?:la |la tua |your |the |my |tu |votre |o |a )?)?(?:password|contrasena|mot de passe|passwort|senha)|(?:password|passwort|contrasena|senha)(?: (?:{_CAMBIA}|andern))?|password e (?:sicurezza|accesso)|change",
           rf"{_EMAIL_E_PASSWORD}|{_SICUREZZA}", _DATI_PERSONALI, _IMPOSTAZIONI, _ACCOUNT),
    Strada("verifica in due passaggi", r"(?:due|2) (?:passaggi|fattori|step)|doppi[ao] (?:verifica|fattore|autenticazione)|2fa|mfa|two.?(?:factor|step)|autenticator|dos pasos|deux (?:etapes|facteurs)|zwei.?(?:faktor|schritt)|duas etapas",
           r"(?:attiva|abilita|configura|imposta|inizia|enable|turn on|set up|setup|activar|activer|aktivieren|ativar)(?: (?:la |l'?)?(?:verifica|autenticazione|2fa|two.{0,24}|2-step.{0,20}).{0,30})?",
           r"(?:verifica|autenticazione|accesso) (?:in|a) (?:due|2|piu) (?:passaggi|fattori)|two.?(?:factor|step)(?: (?:authentication|verification|sign-?in))?(?: \(2fa\))?|2fa|2-step verification|multi-?factor(?: authentication)?|mfa|"
           r"verificacion en dos pasos|validation en deux etapes|(?:zwei|2)-?(?:faktor|schritt).{0,24}|verificacao em duas etapas", _SICUREZZA, _IMPOSTAZIONI, _ACCOUNT),
    Strada("chiave api", r"\b(?:chiav[ei]|key|keys|token|clave|cle|schlussel|chave)\b.{0,14}\bapi\b|\bapi\b.{0,10}\b(?:key|keys|token|chiav[ei])\b|\bapi ?key|chiave (?:segreta|di accesso|per i programmi)|\baccess tokens?\b",
           rf"(?:\+ ?)?{_CREA}(?: (?:una |un |a |new |nuova |your |first )*)?(?:(?:secret |segreta |api |personal |access )*(?:key|chiave(?: api)?|token)(?: api)?)",
           r"(?:le (?:mie|tue) |your |my )?(?:api ?keys?|chiavi(?: api)?|keys|tokens?|(?:personal )?access tokens?|api tokens?|secret keys?|credentials|credenziali|claves(?: api)?|cles(?: api)?)(?: (?:&|and) .{3,14})?",
           r"api|developers?|sviluppatori|developer settings|desarrolladores|per sviluppatori", _IMPOSTAZIONI, r"console|dashboard|go to (?:console|dashboard)|vai alla (?:console|dashboard)", _ACCOUNT),
    Strada("variabili d'ambiente", r"\bvariabil[ei] d'? ?ambiente\b|\benv(?:ironment)? ?var\w*|\bconfig vars?\b",
           rf"(?:\+ ?)?(?:{_CREA}|set|edit|modifica)(?: (?:an? |new |un |una |another |the |le )*)?(?:(?:environment |env |config |project |repository |shared )*(?:variables?|vars?|secrets?)|variabil[ei](?: d'ambiente)?|segret[oi])(?: (?:manually|a mano))?",
           r"(?:environment|(?:environment |env |config )?(?:variables?|vars?)|(?:variables? (?:&|and) )?secrets?(?: (?:&|and) variables?)?|variabili(?: d'ambiente)?)(?: \(?\d+\)?)?",
           _IMPOSTAZIONI),
    Strada("foto del profilo", r"(?:foto|immagine|picture|photo|avatar|imagen|image|bild)\b.{0,14}\b(?:profil\w*|account|perfil)|\bavatar\b|profile (?:picture|photo)",
           r"(?:cambia|modifica|aggiungi|carica|aggiorna|change|update|edit|upload|add)(?: (?:la |una |your |the )*)?(?:foto|immagine|avatar|photo|picture|image)(?: (?:del )?(?:profilo|profile))?",
           rf"(?:modifica|edit|personalizza|customi[sz]e)(?: (?:il |your |tuo )*)?(?:profilo|profile)|{_DATI_PERSONALI}", _ACCOUNT, _IMPOSTAZIONI),
    Strada("elimina account", r"(?:elimin|cancell|chiud|disattiv|delet|clos|deactivat|remov|borr|supprim|losch|exclu)\w*.{0,24}\b(?:account|profilo|conto|cuenta|compte|konto|conta|iscrizione(?! (?:alla|dalla|a|al) ))\b|^(?:cancellar|eliminar|toglier)(?:mi|si|ci)$",
           r"(?:elimina|cancella|chiudi|disattiva|delete|close|deactivate|remove)(?: (?:definitivamente |il |l'?|my |your |the |tuo |mio )*)?(?:account|profilo|profile|conto).{0,24}|(?:disattivazione|eliminazione|chiusura) (?:o eliminazione |dell'?)?account|account ownership and control",
           r"(?:dati|data) (?:e|&|and) privacy|privacy(?: (?:e|&|and) (?:dati|data|sicurezza|security))?|(?:informazioni|dati) personali|personal (?:info|details).{0,14}|gestione (?:dell')?account|account management|advanced|avanzate", _IMPOSTAZIONI, _ACCOUNT, delicata=True),
    Strada("disdici abbonamento", r"\b(?:non|evit(?:are|o)(?: di)?|smett(?:ere|o)(?: di)?|don'?t|stop) (?:\w+ ){0,3}?(?:rinnov|pag|renew|voglio|serv)\w*.{0,24}\b(?:abbonament\w*|piano|subscription|membership|prime)\b|\b(?:evit|blocc|ferm|togl|elimin|rimuov|chiud)\w*.{0,20}\b(?:abbonament\w*|rinnovo)\b|\bdisd(?:ire|ico|ice|irl[aoei]|etta|ici)\b(?!.{0,16}\b(?:prenotazion|appuntament|ordin|visit|volo|hotel|camera|viaggi|corso|lezion|incontr|riunion|booking|appointment))|(?:disdi|annull|cancell|termin|interromp|sospend|disattiv|cancel|stop|unsubscrib|resili|kundig)\w*.{0,34}\b(?:abbonament\w*|rinnovo|piano|prova gratuita|prime|subscription|membership|plan|trial|suscripcion|abonnement|abo|assinatura)\b",
           r"(?:disdici|annulla|cancella|termina|interrompi|disattiva|cancel|end|stop)(?: (?:l'?|il |la |your |my |the |mio |tuo )*)?(?:abbonamento|iscrizione|piano|rinnovo(?: automatico)?|subscription|membership|plan|trial|prova.{0,14}|auto-?renew\w*|prime).{0,24}|disdici|cancel",
           _PIANO, _SOLDI, _IMPOSTAZIONI, _ACCOUNT, delicata=True),
    Strada("bloccare la carta", r"\bblocc\w+ (?:subito )?(?:la |una |il |le )?(?:mi[ao]? )?(?:cart[ae]\b(?! d'? ?identita)|bancomat|postepay|carta di credito)|\b(?:perso|smarrit\w|rubat\w)\b.{0,20}\b(?:cart[ae]|bancomat|postepay)\b|\bblock (?:my |the )?card\b",
           r"(?:blocca|bloccare|blocco|sospendi|sospendere)(?: (?:la |una |il |delle |della |le )?(?:tua |tue |mia )?(?:cart[ae]|bancomat|postepay).{0,24})|(?:furto|smarrimento)(?: (?:e|o|/) (?:furto|smarrimento))?(?: .{2,24})?|cart[ae] (?:smarrit|rubat|pers)\w.{0,20}|block (?:your |my |a )?card|lost (?:or|and) stolen.{0,14}|numer[io] (?:utili|di emergenza|per il blocco).{0,20}",
           r"(?:centro |vai all'?)?(?:assistenza|aiuto|supporto)(?: (?:clienti|e .{3,14}))?|contatti|help|support|serve aiuto.{0,3}", _ACCOUNT, accesso=False),
    Strada("metodo di pagamento", rf"(?:(?:metod\w*|modalita|dati|strument\w*) di pagamento|\bcart[ae] (?:di credito|di debito|salvat\w|registrat\w|collegat\w)|\b(?:le|mie|tutte le) carte\b(?!{_NON_PER_PAGARE}| (?:d'|da |fedel|regalo|punti))|\bcarta\b(?!{_NON_PER_PAGARE})|payment method|credit card|(?<!identity )(?<!id )(?<!sim )(?<!gift )(?<!boarding )(?<!loyalty )(?<!business )\bcard\b|iban|metodo de pago|moyen de paiement|zahlungs\w+)",
           rf"(?!gestisci|manage)(?:{_AGGIUNGI}|{_CAMBIA})(?: (?:un |un' ?|una |a |an |the |il |la |tuo |tua |your |altr[oa] |nuov[oa] |new |another )*)?(?:(?:metodo|modalita)(?: di pagamento)?|carta(?: .{{2,20}})?|payment method|(?:credit |debit )?card|payment)", _LE_CARTE, _SOLDI, _PIANO, _IMPOSTAZIONI, _ACCOUNT),
    Strada("bollo auto", r"^(?!.*\b(?:fattur|ricevut|rimbors|esenzion|esent|restitu)).*?(?:\bbollo\b(?=.{0,20}\b(?:auto|macchina|moto|scooter|furgone|camper|veicolo|aci)\b)|\b(?:calcol|pag|verific|controll|rinnov|vede|sapere)\w*(?: (?:quanto|se|il|del|dell'|importo|di|costa|ho|pagato|scaduto|l'))* bollo\b(?! (?:virtual|su|sul|per|telematic))|\btass[ae] automobilistic[ahe]+\b)",
           r"bollo\.aci\.it|bollonet(?:\W.{2,40})?|(?:calcol[ao]?|calcolare|paga|pagare|pagamento|verifica|controlla|rinnova)(?: (?:e|o) (?:calcol[ao]?|calcolare|paga|pagare|pagamento|verifica))?(?: (?:il|del|dell'|la|tuo|importo|l'importo|online|della))* ?(?:bollo|tassa automobilistica)(?: .{2,30})?",
           r"bollo(?: auto(?:mobil\w+)?)?(?: (?:e|online) ?.{0,24})?|tass[ae] automobilistic[ahe]+", r"aci\W?gov(?:\W.{2,44})?", r"servizi(?: (?:online|per (?:i |il tuo )?veicol[oi]))?", accesso=False),
    Strada("fatture", r"^(?!(?:emett|cre(?:are|a|o)\b|fare\b|compil|scriv)\w* .{0,14}\bfattur|.*\bdetra[zi]\w*).*?\b(?:(?:vede|control|consult|trov|guard|storico|cronologia|elenco)\w* (?:i |dei |tutti i |miei |ultimi |gli ultimi )*pagamenti\b(?! (?:di|del|con|in)\b)|fattur\w+|bollett\w+|ricevut\w+|invoices?|receipts?|bills?|facturas?|factures?|rechnung\w*|faturas?)\b",
           r"(?:le (?:mie|tue) |i (?:miei|tuoi) |my |your |vedi (?:le |tutte le )?|vai alle )?(?:fatture|bollette|ricevute|bollette e pagamenti|fatture e pagamenti|invoices|receipts|bills|billing history|payment history|documenti(?: fiscali)?|storico (?:pagamenti|fatture|bollette)|"
           r"(?:cronologia|storico|elenco|riepilogo) (?:di |dei |delle |degli )?(?:pagament[oi]|fatturazione|fatture|bollette|acquisti|addebiti|transazioni)|transazioni|facturas|factures|rechnungen|faturas)(?: (?:e|&|and) .{3,20})?", _SOLDI, _ORDINI, _ACCOUNT, _IMPOSTAZIONI),
    Strada("reso o rimborso", r"\b(?:reso|resi|restitu\w+|rimbors\w+|return|refund|devol\w+|rembours\w+|rucksend\w*|reembols\w+)\b",
           r"(?:effettua|richiedi|fai|avvia|inizia|gestisci|crea|registra|prenota|organizza|start|make|create|begin)(?: (?:(?:un|il|la|una|a|your|tuo|tua|nuovo|new) )*)?(?:reso|rimborso|restituzione|return|refund)|restituisci(?: .{2,30})?|return(?: (?:or replace )?items?)?|(?:request|get) (?:a )?refund|"
           r"reso o sostituzione.{0,20}", rf"{_RESI}(?: (?:e|&|and|y|et|und) {_RESI})?|(?:come )?(?:restituire|fare un reso|effettuare un reso)(?: .{{2,30}})?|(?:politica|condizioni) (?:di|dei|sui|per i) (?:res[oi]|rimbors[oi])", _ORDINI, _ACCOUNT, r"assistenza|aiuto|help|support|servizio clienti"),
    Strada("check-in", r"\bcheck-?\s?in\b|cart[ae] d'imbarco|boarding pass",
           r"(?:fai(?: il)? |effettua(?: il)? |vai al |inizia(?: il)? )?(?:online |web )?check-?\s?in(?: online| ora| now)?|(?:scarica (?:la |le )?|le (?:mie|tue) )?cart[ae] d'imbarco|boarding pass(?:es)?",
           r"(?:i (?:miei|tuoi) |le (?:mie|tue) |my |your |gestisci (?:la |le |il )?(?:tua |tue |tuo )?|manage )?(?:viaggi|viaggio|prenotazion[ei]|voli|trips?|bookings?|reservations?|flights?)", accesso=False),
    Strada("autolettura", r"\bautolettur\w*\b|\blettur\w* (?:del |della |dell'|di |dei )?(?:gas|luce|acqua|contator[ei]|metano|energia)\b|\b(?:comunic|mand|invi|inser|trasmett|registr)\w* (?:la |le |una |l')?(?:mi[ao] |mie )?lettur[ae]\b(?! (?:del |della |di )?(?:libro|testo|giornale))|\bmeter reading\b",
           r"(?:(?:invia|invio|comunica|comunicazione|inserisci|inserimento|manda|trasmetti|fai|effettua|registra|gestisci)(?: (?:della|dell'|la|l'|le|una))?(?: ?tua| ?tue)? ?(?:auto)?lettur[ae](?: .{2,30})?|autolettur[ae](?: .{2,30})?|(?:approfondisci|vai a(?:ll')?) ?autolettura|(?:submit|send|enter) (?:a |your )?meter reading)",
           r"(?:come (?:si fa|fare|comunicare|inviare|inserire)|quando (?:fare|comunicare|inviare)) (?:l'|la )?(?:auto)?lettura.{0,24}|letture(?: (?:e|dei) .{3,20})?|consumi(?: (?:e|&) .{3,20})?|contator[ei]", r"(?:(?:le|i) (?:mie|tue|miei|tuoi) )?(?:forniture|utenze|contratti|servizi online|area clienti)", _ACCOUNT, accesso=False),
    Strada("treni in ritardo", r"\btren[oi]\b.{0,30}\b(?:ritard|tempo reale)|\britard\w*.{0,30}\btren[oi]\b|\binfotraffico\b|circolazione (?:dei treni|ferroviaria)|\btrain\b.{0,14}\b(?:status|delay\w*)",
           r"infotraffico|infomobilita|viaggiatreno|circolazione(?: (?:ferroviaria|dei treni|treni))?(?: .{2,20})?|(?:stato|andamento|situazione) (?:del(?:la)? |dei )?(?:treno|treni|circolazione)|(?:ritardi|treni) (?:dei treni|in tempo reale)|"
           r"(?:cerca|segui|monitora|controlla)(?: il)?(?: tuo)? treno|(?:live )?train (?:status|running information)|arrivi e partenze|partenze e arrivi", r"(?:informazioni|info)(?: (?:e|di|sul|per) .{3,24})?|in viaggio", accesso=False),
    Strada("mettere un annuncio", r"\b(?:mett|inser|pubblic|cre|aggiung|post|far)\w* (?:un |il mio |l'|dei )?(?:nuov[oi] )?annunci?o?\b|\bmett\w+ in vendita\b|\bvendere (?:un[oa']?|il mio|la mia|i miei|le mie|dei|delle|degli|qualcosa)\b(?!.{0,12}\b(?:azion|titol|quot|crypto|bitcoin|cas[ae]\b))|\bpost an ad\b",
           r"(?:pubblica|inserisci|crea|metti|aggiungi|nuovo)(?: (?:un |il tuo |il |l')?(?:nuovo )?)?annuncio(?: (?:gratis|gratuit\w+|ora|subito|online))?|(?:inizia|comincia)(?: (?:ora|subito|a vendere))?|metti in vendita|post (?:an |your )?ad|start selling", r"vend(?:i|ere|ilo)(?: .{2,20})?|sell(?: .{2,20})?", accesso=False),
    Strada("spedire", rf"{_NON_IL_PREZZO}(?:\b(?:sped(?:ire|isc\w+)|(?:invi|mand)(?:are|o))\b.{{0,22}}\b(?:pacc(?:o|hi|hetto)|raccomandata|lettera|busta)\b|\bfare una spedizione\b|\bprenot\w+ (?:il |un )?(?:ritiro|corriere)\b)",
           r"sped(?:isci|ire)(?: .{2,24})?|(?:invia|manda) (?:un |una )?(?:pacco|raccomandata|lettera)(?: .{2,20})?|(?:nuova|crea (?:una )?) ?spedizione|prenota (?:il |un )?ritiro|ship(?: now| a package)?|send (?:a )?(?:parcel|package)", r"spedizioni?|pacchi|servizi", accesso=False),
    Strada("buoni", r"\b(?:codic[ei] (?:sconto|promo\w*|regalo|coupon)|buon[oi] (?:regalo|sconto|acquisto)|gift ?cards?|coupons?|voucher|cart[ae] regalo|discount code|promo code)\b",
           r"(?:(?:hai|usa|inserisci|aggiungi|applica|riscatta|ho|use|enter|add|apply|redeem|have) (?:un[oa]? |il |la |a |il tuo |your )?)?(?:codic[ei] (?:sconto|promo\w*|regalo|coupon)|buon[oi](?: (?:regalo|sconto|acquisto))?|gift ?cards?|coupons?|vouchers?|cart[ae] regalo|promo code|discount code)(?: (?:e|o|&|and|or) .{3,24})?.{0,3}|riscatta.{0,20}|redeem.{0,14}",
           r"(?:vai al |il mio |go to |view )?(?:carrello|cart|basket|bag)(?: .{1,14})?", _PAGAMENTI, _ACCOUNT, accesso=False),
    Strada("spedizione", rf"{_NON_IL_PREZZO}(?:\b(?:segu|tracci|rintracci|cerc|controll|vede|trov|sapere)\w* .{{0,22}}\b(?:spedizion\w+|pacc(?:o|hi|hetto)|raccomandata|lettera)\b|\btrack(?:ing)?\b|\bdov.{{0,3}}(?:e|sta|si trova) (?:il |la )?(?:mi[oa] )?(?:pacco|spedizione)|codice (?:di )?spedizione|a che punto (?:e|sta) .{{0,12}}(?:pacco|spedizione|ordine))",
           r"(?:traccia|rintraccia|track)|(?:cerca|segui|traccia|rintraccia|trova|controlla)(?: (?:la |il |le |una |un |i )?(?:tua |tuo |tue |tuoi |mia |mio )?(?:spedizion[ei]|pacc(?:o|hi)|ordine|consegn[ae]))(?: .{2,24})?|(?:ricerca|tracciamento|tracciatura|stato)(?: (?:della |delle |di )?)?spedizion[ei]|"
           r"track(?: (?:your |a |my |an )?(?:package|parcel|shipment|order|item))|tracking|dove (?:e|si trova) (?:il )?(?:mio |tuo )?(?:pacco|ordine)", _ORDINI, r"spedizioni?|spedire(?: .{2,16})?", accesso=False),
    Strada("annullare un ordine", r"\b(?:annull|cancell|disd|elimin|cancel)\w*\b.{0,24}\b(?:ordin[ei]|acquist[oi]|orders?)\b",
           r"(?:annulla|cancella|elimina|richiedi (?:l')?annullamento|cancel)(?: (?:l'|gli |il |un |questo |your |the |my )?(?:ordin[ei]|articol[oi]|acquist[oi]|orders?|items?)(?: .{2,20})?)?|annullamento (?:dell')?ordine", _ORDINI, _ACCOUNT, delicata=True),
    Strada("ordini", rf"{_NON_IL_PREZZO}\b(?:ordin[ei]|orders?|acquisti|spedizion\w+|pacc\w+|consegn\w+|tracking|pedidos?|commandes?|bestellung\w*)\b", r"(?:traccia|segui|track)(?!.* (?:su|on|@) ?(?:x|twitter|facebook|instagram|youtube|pinterest|tiktok|linkedin|threads|whatsapp|telegram)\b)(?!(?:ci|teci)\b)(?: .{2,24})?", _ORDINI, _ACCOUNT),
    Strada("email", r"^(?!.*\b(?:mand|invi|scriv|cerc|legg|recuper|archivi|inoltr|rispond|stamp|filtr|organizz|cartell|etichett|spam|pubblicitari|promozional|allegat|mittent|blocc|elimin|cancell|send|reply|write|read|search|forward)\w*).*?\b(?:(?:e-?)?mail|indirizzo (?:di )?(?:posta|e-?mail)|correo|courriel)\b",
           rf"{_CAMBIA}(?: (?:l'?|il |la |your |the |my |indirizzo )*)?(?:e-?mail|email address|indirizzo e-?mail|correo)|e-?mail(?: address)?|indirizzo e-?mail", _EMAIL_E_PASSWORD, r"(?:informazioni|dati|info) (?:personali|di contatto|account)|personal (?:info(?:rmation)?|details)|contact info(?:rmation)?|dettagli (?:dell')?account|account details",
           _SICUREZZA, _IMPOSTAZIONI, _ACCOUNT),
    Strada("numero di telefono", r"^(?!.*\b(?:scolleg|disconnett|ricaric|piano|offert|tariff|credito|bollett|segreteri|sim\b|vend|compr|acquist|traffic|appuntament|chiam|parl|ripar|assistenza|dal telefono|sul telefono)\w*).*?\b(?:numero (?:di |del )?(?:mio )?(?:telefono|cellulare)|(?<!\bsul )(?<!\bdal )(?<!\bper il )(?<!\bun )(?<!\bnel )(?<!\bcol )(?:telefono|cellulare)|(?<!\bon the )(?<!\bon my )(?<!\ba )phone(?: number)?|telefon\w*(?<!telefono)|telefone)\b",
           rf"(?:{_CAMBIA}|{_AGGIUNGI})(?: (?:il |un |your |a |the |my |numero )*)?(?:telefono|cellulare|phone(?: number)?|numero(?: di telefono)?)|telefono|(?:numero (?:di )?)?(?:telefono|cellulare)|phone(?: number)?s?|mobile", r"(?:informazioni|dati|info) (?:personali|di contatto|account)|personal (?:info(?:rmation)?|details)|contact info(?:rmation)?",
           _SICUREZZA, _IMPOSTAZIONI, _ACCOUNT),
    Strada("indirizzo di casa", r"^(?!(?:trov|cerc|sape|ved|scopr)\w*).*?\b(?:indirizz\w+(?! (?:(?:del |della |dell'|dello )(?!casa|consegna|spedizione|residenza|fatturazione|domicilio|account)|di un|ip\b|web\b|internet\b))|address(?:es)?|direccion\w*|adresse\w*|enderec\w+)\b", rf"(?:{_AGGIUNGI}|{_CAMBIA})(?: (?:un |l'?|il |your |an |the |my )*)?(?:indirizzo|address)(?: .{{2,20}})?", r"(?:i (?:miei|tuoi) |my |your )?(?:indirizzi|addresses|rubrica(?: indirizzi)?|address book)(?: .{2,20})?|(?:dati|informazioni) personali",
           _ACCOUNT, _IMPOSTAZIONI),
    Strada("notifiche", r"\b(?:notific\w+|notification\w*|avvisi|benachrichtigung\w*|notificac\w+)\b", r"(?:impostazioni (?:delle )?)?notifiche(?: (?:e|&) .{3,20})?|notifications?(?: settings| preferences)?|notificaciones|benachrichtigungen|notificacoes", _IMPOSTAZIONI, _ACCOUNT),
    Strada("newsletter", r"\b(?:newsletter|disiscriv\w+|unsubscrib\w+|(?:(?:e-?)?mail|posta|messaggi)(?: \w+)? (?:pubblicitari\w|promozional\w)|pubblicit\w+ (?:via|per|nella|sulla) (?:e-?mail|posta)|comunicazioni commerciali|marketing)\b",
           r"(?:disiscriviti|annulla (?:l'?)?iscrizione|cancella iscrizione|unsubscribe(?: .{2,20})?|(?:gestisci |le tue )?(?:preferenze|preferences)(?: di)? (?:comunicazione|email|e-mail|marketing)|email preferences|communication preferences|comunicazioni(?: .{3,20})?|newsletter)",
           r"notifiche|notifications", _IMPOSTAZIONI, _ACCOUNT, accesso=False),
    Strada("dispositivi collegati", r"\b(?:dispositiv\w+ (?:collegat|conness|attiv)\w*|tutti i dispositiv\w+|sessioni|devices?|sessions?|chi (?:usa|e' entrato))\b|\b(?:scolleg|disconnett|rimuov|tog(?:li|lier)|elimin)\w* (?:un |il |la |lo |uno? |quel |il mio |i |le |la mia |un'|l'|un altro |il vecchio |my |a )?(?:vecchi[oa] )?(?:dispositiv|computer|pc\b|telefon|cellular|smartphone|tablet|televis|tv\b|console)|"
           r"\bdov\w+ (?:sono|ho fatto|ho) (?:(?:ancora )?(?:collegat|conness|entrat|loggat|(?:l')?accesso))",
           r"(?:esci|disconnetti|scollega|sign out|log out)(?: (?:da |of |from )?(?:tutti|all).{0,24})", r"(?:i (?:miei|tuoi) |my |your |gestisci (?:i )?|manage )?(?:dispositivi|devices|sessioni(?: attive)?|(?:active )?sessions)(?: .{3,24})?|dove hai effettuato l'?accesso|where you're logged in|accesso (?:e dispositivi)", _SICUREZZA, _IMPOSTAZIONI, _ACCOUNT),
    Strada("dati personali", r"^(?:cambi|modific|aggiorn|corregg|sistem|mett|aggiung|inser|chang|edit|updat)\w* (?!.*\b(?:azienda|societa|progett\w+|grupp\w+|file|cartell\w+|rete|wi-?fi|sito|dominio|canale|pagina|squadra|team|chat|repository|utente)\b).{0,16}\b(?:nome|cognome|(?:data|luogo) di nascita|sesso|genere|codice fiscale|dati (?:personali|anagrafici)|informazioni personali|(?:first |last |my )name|birth ?da(?:y|te)|date of birth)\b",
           r"(?:cambia|modifica|aggiorna|change|edit|update)(?: (?:il |la |i |le |your |my )?(?:tuo |tua |tuoi )?)?(?:nome(?: e cognome)?|cognome|data di nascita|dati(?: personali)?|name|birthday)", _DATI_PERSONALI, _ACCOUNT, _IMPOSTAZIONI),
    Strada("abbonamento", r"\b(?:cambi|modific|pass|aggiorn|gest|upgrad|chang|manag|switch)\w* (?:a |al |ad |di |il |la |l'|un |to |my |the )*(?:mio |altro |nuovo )?(?:piano|abbonament\w+|tariffa|plan|subscription)\b|\b(?:quando|che giorno) .{0,20}(?:rinnov|scad)\w*.{0,20}|\b(?:vede|control|sape)\w* (?:.{0,14} )?(?:abbonamento|rinnovo|scadenza del piano)\b",
           r"(?:cambia|modifica|gestisci|aggiorna|passa a|change|manage|upgrade|switch)(?: (?:il |l'|la |your |my |to )?(?:tuo |tua |mio )?)?(?:piano|abbonamento|tariffa|plan|subscription)(?: .{2,20})?|passa a .{2,20}|upgrade", _PIANO, _SOLDI, _ACCOUNT, _IMPOSTAZIONI),
    Strada("cookie", r"\bcookies?\b", r"(?:(?:gestisci|modifica|cambia|rivedi|personalizza|scegli|manage|change|review)(?: (?:i |le |il |la |tuoi |tue |your |my )*)?)?(?:(?:preferenze|impostazioni|consenso|scelte|gestione|centro preferenze)(?: (?:sui |dei |ai |su |relative ai )?)|le tue scelte sui )?cookies?(?: (?:preferences|settings|policy))?|(?:rivedi|gestisci) (?:il )?consenso|privacy settings",
           r"privacy(?: (?:e|&|and) .{3,14})?|impostazioni (?:sulla |della )?privacy|(?:informativa|politica|policy) (?:sulla |sui |dei )?(?:privacy|cookies?)|cookie policy", _IMPOSTAZIONI, _ACCOUNT, accesso=False),
    Strada("recensioni", r"\b(?:recension\w+|recensi\w+|reviews?)\b", r"(?:(?:scrivi|lascia|aggiungi|pubblica|invia|inserisci|write|leave|add|submit)(?: (?:una |la tua |la |a |your )?)(?:recensione|valutazione|review)(?: .{2,24})?|recensisci(?: .{2,24})?|valuta (?:il |l'|la |questo |questa ).{2,24})",
           r"(?:(?:le (?:mie|tue|nostre) |my |your |vedi (?:le |tutte le )?|leggi (?:le )?|tutte le )?(?:recensioni|valutazioni|reviews?|ratings?)(?: (?:e|&|and|dei|degli) .{3,20})?(?: \W?[\d.,]+\W?)?)", _ORDINI, _ACCOUNT, accesso=False),
    Strada("ricomprare", r"\b(?:ricompr\w+|riordin\w+|riacquist\w+|(?:compr|acquist|ordin)\w+ (?:di nuovo|ancora|un'altra volta)|buy (?:it )?again|reorder)\b", r"(?:ricompra|riordina|riacquista|acquista di nuovo|ordina di nuovo|compra di nuovo|buy (?:it )?again|reorder|order again)(?: .{2,20})?", _ORDINI, _ACCOUNT),
    Strada("valuta", r"\b(?:valuta|currency|moneda|devise|wahrung)\b|\bprezzi in (?:euro|dollari|sterline|franchi)\b",
           r"prezzi in .{2,24}|(?:cambia (?:la )?|scegli (?:la )?|seleziona (?:la )?(?:tua )?)?valuta(?::? ?.{2,24})?|(?:change |select (?:your )?)?currency(?::? ?.{2,24})?|(?:eur|usd|gbp|chf|jpy)(?: ?[€$£¥])?|[€$£¥]|euro|moneda|devise|wahrung",
           r"(?:lingua|paese|regione|language|country)(?: .{1,24})?|(?:italiano|english|it|en) ?[|/·-] ?(?:eur|usd|gbp|€|\$|£)", accesso=False),
    Strada("prezzi", r"^(?:vedere |sapere |trovare |confrontare )?(?:quanto costa(?:no)?(?: (?:l'?)?abbonamento)?|(?:i |le |gli )?(?:prezzi|piani|tariffe|abbonamenti|costi)|pricing|(?:the )?(?:prices|plans))$",
           r"(?:vedi |scopri |guarda |confronta |visualizza |consulta |esplora |see |view |compare |explore )?(?:i |le |gli |tutti i |tutte le |our |all )?(?:nostri |nostre )?(?:prezzi|piani|tariffe|abbonamenti|pricing|plans?|precios|planes|tarifs|preise|precos)(?: (?:e|&|and|per) .{3,18})?|(?:plans?|piani) (?:&|and|e) (?:pricing|prezzi)|premium",
           accesso=False),
    Strada("lingua", r"^(?!.*(?:sottotitol|audio|doppiagg|subtitle)).*?\b(?:lingua|language|idioma|langue|sprache)\b|^(?:mett|cambi|pass|impost)\w* (?!.*(?:sottotitol|audio|doppiagg)).{0,24}\bin (?:inglese|italiano|francese|tedesco|spagnolo|portoghese)\b", r"(?:cambia |scegli |seleziona |imposta |change |select |choose )?(?:la |your )?(?:(?:site|app|display) )?(?:lingua|language|idioma|langue|sprache)(?: (?:del |dell'?|of )?(?:sito|site|app|attuale|corrente|current|di visualizzazione|dell'interfaccia))?(?: ?[:(–-] ?.{2,24}| (?:e|&|and|di|/) .{3,24})?|(?:italiano|english|deutsch|francais|espanol|portugues)(?: ?\(?[a-z]{2}\)?)?|it|en", r"(?:lingua e area geografica|language (?:&|and) region|display|aspetto)", _IMPOSTAZIONI, _ACCOUNT, accesso=False),
    Strada("tema scuro", r"\b(?:tema|modalita (?:scura|notte|chiara)|dark ?mode|theme|sfondo (?:scuro|nero)|aspetto)\b", r"(?:attiva (?:il |la )?|passa a(?:l|lla)? |usa (?:il |la )?|imposta (?:il |la )?)?(?:tema|aspetto|appearance|theme|dark(?: mode| theme)?|light(?: mode| theme)?|modalita (?:scura|chiara|notte)|scuro)(?::? .{2,24})?|toggle (?:theme|dark mode)", r"display(?: .{3,20})?|generali|general", _IMPOSTAZIONI, _ACCOUNT, accesso=False),
    Strada("scarica i dati", r"(?:scaric|esport|download|export)\w*.{0,20}\b(?:(?:i (?:miei|propri) )?dati|copia dei dati|my data|account data)\b", r"(?:scarica|esporta|richiedi|download|export|request)(?: (?:i |una copia (?:dei )?|your |a copy of (?:your )?)*)(?:tuoi )?(?:dati|data|informazioni|information)(?: .{2,20})?",
           r"(?:dati|data) (?:e|&|and) privacy|privacy(?: (?:e|&|and) .{3,14})?|le tue informazioni.{0,14}", _IMPOSTAZIONI, _ACCOUNT),
    Strada("privacy", r"\bprivacy\b|chi (?:puo vedere|vede)", r"privacy(?: (?:e|&|and) .{3,14})?|impostazioni (?:sulla |della )?privacy|privacy settings", _IMPOSTAZIONI, _ACCOUNT),
    Strada("registrarsi", r"\b(?:registr(?!o\b|i\b|azion[ei] (?:audio|video|vocal|dell)|(?:are|a|o) (?:un[ao']?|il|la|lo|l'|le|i|gli|mi[oa]|quest\w)(?!\w| ?(?:nuov[oa] |mi[oa] |altr[oa] )?(?:account|profilo|utente|utenza)))\w+|iscriv\w+|iscrizione|creare? (?:un |il |l'?)?(?:nuovo )?(?:account|profilo|utenza)|creazione (?:dell'?|di un )?account|(?:aprire|fare|farmi|farsi|farci) (?:un |il |l')?(?:nuovo )?(?:account|conto|profilo)|non (?:ho|abbiamo) (?:ancora |piu )?(?:un |l')?(?:account|profilo)|non sono (?:ancora )?(?:registrat|iscritt)\w*|sign ?up|register|create an account|(?:don't|do not) have an account|no tengo (?:una )?cuenta|pas de compte|registo(?! de)|registar\w*|s'inscrire|registrieren)\b",
           r"(?:registrati|iscriviti|registrazione|crea(?: (?:un |il tuo )?(?:nuovo )?)?(?:account|profilo)|non hai (?:un |ancora un )?account.{0,20}|apri (?:un |il )?(?:conto|account)|nuovo (?:cliente|utente).{0,14}|sign ?up(?: .{2,20})?|register(?: now)?|create (?:an |your |new )?account|"
           r"join(?: .{2,14})?|get started(?: .{2,14})?|start (?:for free|free trial|now)|inizia(?: (?:ora|gratis|subito))?|prova gratis|crear cuenta|registrarse|s'inscrire|creer un compte|registrieren|konto erstellen|cadastr\w+|criar conta)(?: (?:gratis|free|ora|now))?", accesso=False),
    Strada("uscire", rf"\b(?:(?:uscire|esco){_NON_DA}|disconnett(?:ermi|ersi|erci|iti|o|ere(?= (?:da|dal|dall'|il mio account|l'account|il mio profilo|il profilo)(?!\w)|\W*$)){_NON_DA}|scolleg(?:armi|arsi|arci|ati)\b|scollegare (?:il mio |l'|il )?(?:account|profilo)\b|log ?out|sign ?out|cerrar sesion|deconnexion|abmelden|sair)\b", r"(?:esci|disconnetti(?:ti)?|log ?out|sign ?out|cerrar sesion|(?:se )?deconnexion|se deconnecter|abmelden|sair|terminar sessao)(?: .{2,20})?", _ACCOUNT, _IMPOSTAZIONI),
    Strada("entrare", r"\b(?:entrare|entro|acced\w+|fare (?:il )?login|log ?in|sign ?in|loggar\w+|iniciar sesion|se connecter|anmelden|einloggen)\b", accesso=True),
    Strada("assistenza", r"\b(?:assistenza|servizio clienti|supporto|parlare con (?:un )?(?:operatore|qualcuno|una persona)|operatore|contatt(?:are|arl[oaie]|arvi)\b(?! (?:un[oa']?|il|la|l'|lo|i|gli)? ?(?:vendit|host|propriet|acquirent|compratore|inserzionist|recruiter|person))|help ?desk|customer service|support|soporte|kundenservice)\b",
           r"(?:contattaci|contatti|contatta(?: .{2,20})?|contact(?: us| support)?|chatta con (?:noi|un operatore)|chat(?: .{2,14})?|parla con .{2,20}|chiamaci|scrivici|invia (?:una )?richiesta|contacto|nous contacter|kontakt|contato)",
           r"(?:centro |vai all'?)?(?:assistenza|aiuto|supporto)(?: (?:clienti|e .{3,14}))?|(?:serve|hai bisogno di) aiuto.{0,3}|help(?: cent(?:er|re))?|(?:customer )?(?:support|service)|servizio clienti|ayuda|aide|hilfe|ajuda|faq", accesso=False),
    Strada("carrello", r"\b(?:carrello|cart|basket|carrito|panier|warenkorb|carrinho)\b", r"(?:aggiungi al |vai al |il mio |go to |view |add to )?(?:carrello|cart|basket|carrito|panier|warenkorb|carrinho)(?: .{1,14})?", accesso=False),
    Strada("scaricare", r"\b(?:scaric\w+|install(?:a\w*|i|o|ing)?|download|descargar|telecharger|herunterladen|baixar)\b", r"(?:scarica|downloads?|descargar|telecharger|herunterladen|baixar|installa(?! app)|install|aggiungi a chrome|add to chrome|ottieni(?! (?:(?:il|lo|la|i|gli|le|un|una|dei|delle|maggiori|piu|altre|altri|subito) |l'|un')*(?:suggeriment|aiut|assist|support|informaz|dettagl|preventiv|scont|rimbors|indicaz|consigl|offert|prezz|vantagg|punti|premi))(?: l'app)?|get (?:the )?app)(?: .{2,50})?|(?:(?:get it (?:on|from)|available on(?: the)?|disponibile (?:su|nel|sul)|ora su) )?(?:google play|(?:mac )?app store|microsoft store)", r"(?:scarica(?:menti)?|app|installa app)(?: .{2,14})?", accesso=False),
    Strada("prenotazioni", rf"\b{_GIA_PRESA}",
           r"(?:disdici|annulla|cancella|modifica|sposta|cambia|gestisci|rimanda|cancel|manage|change|modify)(?: (?:e|o|/) (?:disdici|annulla|cancella|modifica|sposta|gestisci))?(?: (?:la |il |l'|le |i |un |una |your |my |the )?(?:tua |tue |tuo |tuoi |mia |mie )?(?:prenotazion[ei]|appuntament[oi]|visit[ae]|viaggi[oi]?|vol[oi]|bigliett[oi]|soggiorn[oi]|bookings?|reservations?|trips?|appointments?|flights?))(?: .{2,24})?",
           r"(?:(?:le|i) (?:mie|tue|miei|tuoi) |my |your )?(?:prenotazioni|appuntamenti|viaggi|visite|biglietti|soggiorni|bookings|reservations|trips|appointments)(?: (?:e|&|and) .{3,20})?|(?:recupera|cerca|trova|vedi|visualizza)(?: (?:la |il |le )?(?:tua |tuo |tue |mia )?)(?:prenotazion[ei]|appuntament[oi]|visit[ae])(?: .{2,20})?", _ACCOUNT, delicata=True),
    Strada("prenotare", r"\b(?:prenot\w+|book|booking|reserv\w+|buchen)\b", r"(?:prenota|book|reserve|reservar|buchen|reserver)(?: .{2,24})?|prenotazioni|verifica disponibilita|cerca disponibilita", accesso=False),
    Strada("condividere", r"\b(?:condivid\w+|share|compartir|partager|teilen|compartilhar)\b", r"(?:condividi|share|compartir|partager|teilen|freigeben|compartilhar)(?: .{2,20})?", accesso=False),
)

_tutto = lambda x: re.compile(rf"^{_DAVANTI}(?:{x})$")  # noqa: E731
# Dove si legge quello che voleva vedere, quando la pagina si chiama in un altro modo: «quale carta sto usando» sta in «Portafoglio». La seconda («Pagamenti») vale solo se li' la prima non c'e'.
LI_SI_VEDE = {"metodo di pagamento": (_tutto(_LE_CARTE), _tutto(_SOLDI)), "abbonamento": (_tutto(_PIANO), _tutto(_SOLDI)), "fatture": (next(s for s in STRADE if s.nome == "fatture").livelli[0], _tutto(_SOLDI)),
              "ordini": (_tutto(_ORDINI), None), **{x: (_tutto(rf"{_DATI_PERSONALI}|{_EMAIL_E_PASSWORD}"), None) for x in ("email", "numero di telefono", "dati personali")}}

# ------------------------------------------------------------------ un viaggio: da dove, e per dove
_UN_MEZZO = re.compile(r"\b(?:bigliett[oi]|tickets?|tren[oi]|frecci\w+|intercity|autobus|bus|pullman|corrier[ae]|vol[oi]|aere[oi]|traghett[oi]|nav[ei]|aliscaf[oi]|viaggi[oi]?|passaggi[oi]?|trains?|flights?|buses|coach|ferry|ferries|trip)\b", _I)
_NON_E_UN_POSTO = frozenset("il lo la le i gli un una uno due tre quattro cinque l d me te noi voi lui lei loro domani dopodomani oggi stasera stamattina favore piacere bambini disabili lavoro studio andare arrivare tornare partire prenotare comprare vedere fare essere esserci stare restare passare raggiungere trovarmi trovarci cani animali gruppi studenti giovani anziani "
                            "the a an my me us two three today tomorrow tonight go travel work kids casa sola solo quanto quando questo questa mio mia suo sua che chi natale capodanno pasqua ferragosto epifania weekend settimana mese anno scuola vacanza vacanze "
                            "lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre monday tuesday wednesday thursday friday saturday sunday "   # «prenota il treno per sabato» (28/12/2026)
                            "storico storica verde natura notte notturno espresso regionale veloce diretto turistico panoramico low last minute cost".split())   # «Treno Storico Verdolini»
_FINISCE_LI = frozenset("domani dopodomani oggi stasera stamattina domenica lunedi martedi mercoledi giovedi venerdi sabato il la lo le i gli alle per con su sul sulla nel nella andata solo e che a da verso dal dalla fino in on at with and from to for tomorrow today tonight next this di del dei ed o".split())
_IN_MEZZO_AL_NOME = frozenset("di del della dello dei delle sul sulla in d".split())


def _posto(parole: list[str]) -> str:
    """Il nome di una citta' in testa a quelle parole: «Roma domani» → «Roma», «la Sardegna» → «Sardegna», «San Benedetto del Tronto» tutto. "" = non e' un posto."""
    if len(parole) > 1 and parole[0] in ("il", "la", "lo", "le", "i", "gli") and parole[1][:1].isupper():
        parole = parole[1:]
    if len(parole) > 1 and parole[0] in ("La", "Le", "Il") and parole[1][:1].isupper():   # «La Spezia», «Il Cairo»: fa parte del nome
        return " ".join((parole[0], _posto(parole[1:]) or parole[1].strip(" .,;:!?")))
    if parole and (m := re.match(r"[^\W\d_]+['’]", parole[0])) and parole[0][m.end():][:1].isupper() and not m[0][0].isupper():   # «l'Elba»; «L'Aquila» si chiama cosi'
        parole = [parole[0][m.end():], *parole[1:]]
    if not parole or piano(parole[0]).strip(".,;:!?'’") in _NON_E_UN_POSTO or not re.match(r"[^\W\d_]{2}|[A-Z]['’][A-Z]", parole[0]) or re.match(r"[^\W\d_]+['’][a-zà-ÿ]", parole[0]) or _UN_MEZZO.match(parole[0]):
        return ""
    presi, maiuscole = [parole[0]], parole[0][:1].isupper()
    for i, p in enumerate(parole[1:5], 1):
        if re.search(r"[,.;:!?]$", presi[-1]):
            break
        poi = parole[i + 1] if i + 1 < len(parole) else ""
        if p[:1].isupper() or maiuscole and piano(p) in _IN_MEZZO_AL_NOME and poi[:1].isupper() or not maiuscole and p[:1].isalpha() and piano(p).strip(".,;:!?") not in _FINISCE_LI and i < 3:
            presi.append(p)
        else:
            break
    return " ".join(presi).strip(" .,;:!?")


def viaggio(testo) -> tuple[str, str] | None:
    """«Cercare un autobus per Roma» → ("", "Roma"); «un treno da Milano a Bari» → ("Milano", "Bari"). None = non e' un viaggio, o non dice per dove."""
    t = " ".join(str(testo or "").split())
    if not (m := _UN_MEZZO.search(t)):
        return None
    if due := re.match(r"\s+([A-ZÀ-Ý][^\W\d_]+(?: [A-ZÀ-Ý][^\W\d_]+)?)\s*[-–—/]\s*([A-ZÀ-Ý][^\W\d_]+(?: [A-ZÀ-Ý][^\W\d_]+)?)|\s+([A-ZÀ-Ý][^\W\d_]{2,}) ([A-ZÀ-Ý][^\W\d_]{2,})\b(?! [A-ZÀ-Ý])", t[m.end():]):   # «il treno Milano-Roma»
        if not {piano(x) for x in f"{due[1] or due[3]} {due[2] or due[4]}".split()} & _NON_E_UN_POSTO:
            return due[1] or due[3], due[2] or due[4]
    dove = lambda regola: next((x for p in re.finditer(rf"(?i)(?<![\w'’-])(?<!tavolo )(?<!cena )(?<!pranzo )(?P<p>{regola})\s+", t) if (x := _posto(t[p.end():].split())) and (piano(p["p"]) not in ("a", "ad") or x[0].isupper())), "")   # «a buon prezzo», «a che ora»: dopo «a» un posto ha la maiuscola. «Un tavolo da Gino» non e' da dove si parte  # noqa: E731
    verso = dove("per|verso|fino a|a|ad|to")
    return (dove("da|from"), verso) if verso else None


# Come si chiamano i due campi, nei siti di viaggi.
DA_DOVE = re.compile(r"^(?:da|da dove(?: (?:parti|vuoi partire))?|parti da|parto da|partenza(?: da)?|(?:luogo|citta|stazione|aeroporto|fermata|porto) di partenza|origine|from(?: where)?|where from|leaving from|flying from|departure(?: (?:from|station|airport|city|port))?|origin|desde|de|depart|von|abfahrt\w*|abflug\w*)\b(?! .{26})")
A_DOVE = re.compile(r"^(?:a|per|verso|a dove|verso dove|arrivo(?: a)?|arrivi a|destinazione|(?:luogo|citta|stazione|aeroporto|fermata|porto) di (?:arrivo|destinazione)|dove (?:vuoi|vai|andiamo|desideri)(?: .{2,20})?|to(?: where)?|where to|going to|flying to|destination|arrival(?: (?:at|station|airport|city|port))?|hacia|a donde|vers|arrivee|nach|ziel\w*|ankunft\w*)\b(?! .{26})")


_SOLO_VERBI = frozenset(re.findall(r"[a-z]{4,}", " ".join((_CAMBIA, _AGGIUNGI, _CREA, _DAVANTI)))) | {"cambia", "attiva", "disattiva", "abilita", "scegli", "vedi", "scopri", "guarda", "tutti", "tutte", "nostri", "nostre", "select", "choose", "confronta", "visualizza", "consulta", "esplora", "compare", "explore", "degli", "della", "serve", "invia", "options", "votre",
                                                                                                           "effettua", "effettuare", "richiedi", "avvia", "inizia", "organizza", "start", "begin", "nuovo", "items", "request", "replace", "politica"}


def parole_dei_menu(s: Strada | None) -> list[str]:
    """Come si chiamano le porte di quella strada, dalla piu' vicina: servono al PC per trovarle nei menu chiusi di un sito che ha mille voci (inps.it, 27/12/2026)."""
    return list(dict.fromkeys(p for x in (s.livelli if s else ()) for p in re.findall(r"[a-z]{5,}", x.pattern.removeprefix(f"^{_DAVANTI}")) if p not in _SOLO_VERBI))


def di_nome(nome: str) -> Strada:
    return next(s for s in STRADE if s.nome == nome)



# Queste si fanno di sicuro in un sito, anche se non dice quale. Le parole da sole ingannano: «riparare il telefono», «scrivere una mail di lavoro», «la disdetta dell'affitto», «imparare una lingua».
_MUTA = r"\b(?:cambi|modific|aggiorn|aggiung|mett|impost|attiv|disattiv|togl|rimuov|elimin|cancell|verific|conferm|spegn|blocc|gest|chang|updat|edit|add|remov|delet|turn|mud|alter)\w*"
_CERTA = re.compile("|".join((
    r"password|parola d'ordine|contrasena|mot de passe|passwort|\bsenha\b", r"(?:due|2) (?:passaggi|fattori|step)|\b[2m]fa\b|two.?(?:factor|step)|dos pasos", r"\bchiav[ei]\b.{0,14}\bapi\b|\bapi\b.{0,10}\b(?:key|token|chiav)|access token",
    r"(?:foto|immagine|picture|photo|avatar)\b.{0,14}\b(?:profil|account)|\bavatar\b|profile (?:picture|photo)", r"\baccount\b", r"\b(?:elimin|cancell|disattiv|modific|cre|acced|entr)\w* .{0,14}\b(?:mio |nostro )?profilo$",
    r"\b(?:abbonament\w*|subscription|membership|prova gratuita|free trial|suscripcion)\b(?!.{0,30}\b(?:palestra|affitto|tren[oi]|autobus|bus|metro|giornale|rivista|piscina|teatro|stadio|parcheggio)\b)", r"metod\w* di pagamento|payment method|metodo de pago",
    _MUTA + r" .{0,14}(?:carta di credito|credit card)", r"\b(?:scaric|trov|ved|recuper|guard|consult|download|find|see|get|view)\w* .{0,14}\b(?:fattur|bollett|ricevut|invoice|receipt)", r"\b(?:fare|chieder\w*|richieder\w*|avvi\w+|inizi\w+) (?:un |il )?reso\b",
    r"\b(?:tracci|segu|ved|controll|trov|annull|track|cancel)\w* .{0,16}\b(?:ordin[ei]|spedizion|pacc[oh]|orders?\b)", _MUTA + r" .{0,18}\b(?:e-?mail|indirizzo (?:di )?posta|correo)\b(?!.{0,4}\b(?:di|a|per|da)\b)", _MUTA + r" .{0,14}\bnumero di (?:telefono|cellulare)$",
    _MUTA + r" .{0,14}\bindirizzo (?:di )?(?:spedizione|consegna|fatturazione)", r"\b(?:togl|disattiv|attiv|spegn|silenzi|blocc|turn|disabl|enabl|mut)\w* .{0,14}\bnotific", r"\bdisiscriv|unsubscrib|\b(?:annull|cancell|togl|disattiv)\w* .{0,22}\b(?:newsletter|email promozional)",
    r"dispositiv\w+ (?:collegat|conness)|tutti i dispositiv", r"\b(?:cambi|mett|impost|pass|chang|switch)\w* .{0,14}\b(?:lingua|language|idioma|italiano)$", r"\btema (?:scuro|chiaro|notte)|modalita (?:scura|notte|chiara)|dark ?mode|sfondo (?:scuro|nero)|\bcambi\w* (?:il )?tema$",
    r"\b(?:scaric|esport|download|export)\w* .{0,14}\b(?:i (?:miei|propri) dati|my data)", r"impostazioni .{0,14}privacy|chi puo vedere", r"\b(?:registrar(?:mi|si|ci)|registrazione|iscriver(?:mi|si|ci)|iscrizione)$|sign ?up|registrarse|s'inscrire",
    r"\bdisconnett|log ?out|sign ?out|cerrar sesion|abmelden", r"\blog ?in\b|\bsign ?in\b|^(?:entrare|accedere)$|\b(?:entrare|acced\w+) .{0,20}\b(?:conto|sito|area (?:clienti|personale|riservata))\b|iniciar sesion|se connecter|anmelden|einloggen",
    r"\b(?:contatt|parl|chiam|scriv)\w* .{0,14}\b(?:assistenza|servizio clienti|operatore)\b")), re.I)


def certa(obiettivo: str) -> bool:
    """Si fa di sicuro in un sito, anche se non ha detto quale: si puo' chiedere «su quale sito?»."""
    return bool(_CERTA.search(piano(obiettivo)))


def strada(obiettivo) -> Strada | None:
    t = piano(obiettivo)
    return next((s for s in STRADE if s.chiede.search(t)), None)


ACCEDI = re.compile(r"^(?:accedi|entra|login|log in|log-in|sign in|sign-in|signin|accesso|area (?:riservata|clienti|personale|utente)|my ?account|iniciar sesion|inicia sesion|acceder|se connecter|connexion|s'identifier|anmelden|einloggen|entrar|fazer login|iniciar sessao|"
                    r"ciao, accedi.{0,24}|hello, sign in.{0,24}|accedi(?: .{2,24})|(?:log|sign) in(?: .{2,24}))$")
ESCI = re.compile(rf"^(?:esci{_NON_DA}|disconnetti(?:ti)?|log ?out|sign ?out|cerrar sesion|deconnexion|se deconnecter|abmelden|sair)(?: .{2,20})?$")
E_ACCESSO = re.compile(r"(?:log-?_?in|sign-?_?in|signin|accedi|accesso|/auth|oauth|connexion|anmeld|entrar|identifier|/ap/|sso)\b")
COL_SUO = re.compile(r"\b(?:google|apple|facebook|microsoft|github|spid|cie|sso|passkey|amazon|twitter|linkedin)\b")   # «Continua con Google»
MANDA_IL_MODULO = re.compile(r"^(?:salva(?: .{2,20})?|conferma(?: .{2,20})?|continua|avanti|prosegui|procedi|invia(?: .{2,24})?|manda(?: .{2,24})?|pubblica(?: .{2,20})?|aggiorna(?: .{2,20})?|applica|fine|fatto|ok|accedi|entra|registrati|iscriviti|crea(?: .{2,24})?|cambia(?: .{2,20})?|modifica(?: .{2,20})?|verifica|save(?: .{2,20})?|confirm(?: .{2,20})?|continue|next|submit(?: .{2,20})?|send(?: .{2,20})?|publish|update(?: .{2,20})?|apply|done|"
                             r"sign in|log in|sign up|create(?: .{2,24})?|change(?: .{2,20})?|verify|guardar|confirmar|continuar|siguiente|enviar|enregistrer|confirmer|continuer|suivant|envoyer|valider|speichern|bestatigen|weiter|senden|salvar|proximo)(?: (?:le )?(?:modifiche|changes|password|e continua))?$")

# Dentro a un modulo gia' aperto («Nuovo indirizzo»), anche questi. L'iscrizione e l'accesso no: sono di un altro modulo.
MANDA_QUESTO = re.compile(r"^(?:(?:salva|conferma|aggiungi|inserisci|applica|aggiorna|cambia|modifica|crea|invia|manda|pubblica|imposta|registra|add|save|confirm|apply|update|change|create|submit|send|publish|set|guardar|enregistrer|speichern|salvar)(?: .{2,28})?|continua|avanti|prosegui|procedi|ok|fatto|fine|verifica|continue|next|done|verify|continuar|suivant|weiter)$")
_FACOLTATIVO = re.compile(r"\b(?:facoltativ\w|opzional\w|optional|opcional|facultatif|se (?:lo |la )?(?:vuoi|desideri))\b")


def facoltativo(nomi: list[str]) -> bool:
    return any(_FACOLTATIVO.search(n) for n in nomi)


# ------------------------------------------------------------------ che cosa vuol dire (dall'inglese)
_INGLESE = {
    "billing": "pagamenti e fatture", "billing & usage": "pagamenti e consumi", "settings": "impostazioni", "account settings": "impostazioni dell'account", "project settings": "impostazioni del progetto", "general": "generali", "security": "sicurezza",
    "log in": "accedi", "login": "accedi", "sign in": "accedi", "sign up": "registrati", "register": "registrati", "join": "iscriviti", "create account": "crea un account", "create an account": "crea un account", "profile": "profilo", "preferences": "preferenze",
    "api keys": "chiavi per usarlo da altri programmi", "keys": "chiavi", "create key": "crea una chiave", "create api key": "crea una chiave", "create new secret key": "crea una chiave nuova", "new key": "chiave nuova", "tokens": "chiavi di accesso", "access tokens": "chiavi di accesso",
    "orders": "ordini", "your orders": "i tuoi ordini", "returns & orders": "resi e ordini", "help": "aiuto", "support": "assistenza", "contact us": "contattaci", "download": "scarica", "upload": "carica", "save": "salva", "save changes": "salva le modifiche",
    "submit": "invia", "send": "manda", "next": "avanti", "continue": "continua", "confirm": "conferma", "cancel": "annulla", "delete": "elimina", "remove": "togli", "edit": "modifica", "search": "cerca", "cart": "carrello", "add to cart": "metti nel carrello", "checkout": "vai alla cassa",
    "workspace": "area di lavoro", "dashboard": "pannello principale", "members": "persone", "team": "squadra", "invite": "invita", "plans": "piani", "pricing": "prezzi", "upgrade": "passa al piano superiore", "usage": "consumi", "subscription": "abbonamento", "subscriptions": "abbonamenti",
    "manage subscription": "gestisci l'abbonamento", "cancel subscription": "disdici l'abbonamento", "cancel membership": "disdici l'abbonamento", "payment methods": "metodi di pagamento", "payment method": "metodo di pagamento", "add payment method": "aggiungi un metodo di pagamento", "invoices": "fatture",
    "notifications": "notifiche", "language": "lingua", "theme": "tema", "appearance": "aspetto", "integrations": "collegamenti con altri servizi", "developers": "per chi programma", "developer settings": "impostazioni per chi programma", "new": "nuovo", "new project": "nuovo progetto", "create": "crea",
    "create project": "crea un progetto", "add": "aggiungi", "back": "indietro", "close": "chiudi", "more": "altro", "learn more": "per saperne di più", "get started": "inizia", "overview": "panoramica", "services": "servizi", "environment": "impostazioni del programma", "environment variables": "variabili del programma",
    "deploy": "metti online", "manual deploy": "metti online a mano", "logs": "registro", "domains": "indirizzi del sito", "custom domains": "indirizzi tuoi", "manage": "gestisci", "manage account": "gestisci l'account", "change password": "cambia la password", "change plan": "cambia piano", "update password": "aggiorna la password",
    "forgot password": "password dimenticata", "forgot password?": "password dimenticata", "log out": "esci", "logout": "esci", "sign out": "esci", "addresses": "indirizzi", "wish list": "lista dei desideri", "track package": "segui il pacco", "verify": "verifica", "skip": "salta", "skip for now": "salta per ora", "allow": "consenti",
    "accept": "accetta", "decline": "rifiuta", "reject": "rifiuta", "reject all": "rifiuta tutto", "do not consent": "rifiuta", "do not accept": "rifiuta", "necessary only": "solo quelli indispensabili", "only necessary": "solo quelli indispensabili", "accept all": "accetta tutto", "consent": "accetta", "manage options": "scegli tu quali", "enable": "attiva", "disable": "disattiva", "copy": "copia", "share": "condividi", "export": "esporta", "import": "importa", "view all": "vedi tutto", "see all": "vedi tutto", "show more": "mostra altro", "details": "dettagli", "history": "cronologia", "activity": "attività",
    "personal info": "informazioni personali", "data & privacy": "dati e privacy", "devices": "dispositivi", "sessions": "accessi aperti", "two-factor authentication": "verifica in due passaggi", "2-step verification": "verifica in due passaggi", "enable 2fa": "attiva la verifica in due passaggi", "public": "pubblico",
    "private": "privato", "repositories": "archivi dei progetti", "new repository": "nuovo progetto", "pull requests": "modifiche proposte", "issues": "segnalazioni", "branch": "ramo", "advanced": "avanzate", "finish": "fine", "done": "fatto", "try again": "riprova", "resend code": "rimanda il codice", "publish": "pubblica",
    "customers": "clienti", "products": "prodotti", "payments": "pagamenti", "reports": "resoconti", "home": "pagina iniziale", "menu": "menu", "email address": "indirizzo email", "username": "nome utente", "first name": "nome", "last name": "cognome", "full name": "nome e cognome", "phone number": "numero di telefono",
    "company": "azienda", "company name": "nome dell'azienda", "address": "indirizzo", "city": "città", "country": "paese", "zip code": "CAP", "postal code": "CAP", "date of birth": "data di nascita", "message": "messaggio", "name": "nome", "description": "descrizione", "title": "titolo", "subject": "oggetto",
}
_UGUALI = {"menu", "account", "email", "password", "team"}


def in_italiano(nome) -> str:
    """«Billing» → «pagamenti e fatture». "" = non e' una di quelle parole, o si capisce gia'."""
    n = re.sub(r"^[^\w]+|[^\w?]+$", "", piano(nome))
    return "" if n in _UGUALI else _INGLESE.get(n) or _INGLESE.get(n.rstrip("?")) or ""


# ------------------------------------------------------------------ un'icona senza scritte: come la chiama una persona
# Frasi intere, perche' ogni lingua le dice a modo suo: le raccoglie scripts/estrai_frasi.py.
ICONE = (
    (r"impostazion|settings?|preferen|gear|\bcog\b|ajustes|einstellung|parametres", "Clicca l'icona delle impostazioni"),
    (r"notific|\bbell\b|avvisi|alerts?", "Clicca l'icona delle notifiche"),
    (r"account|profil|\buser|utente|avatar|perfil|konto|compte|\baccedi\b|\b(?:log|sign) ?in\b", "Clicca l'icona del tuo account"),
    (r"carrello|\bcart\b|basket|\bbag\b|panier|carrito", "Clicca l'icona del carrello"),
    (r"^(?:cerca|search|ricerca|buscar|suche|recherche)|lente|magnif", "Clicca l'icona per cercare"),
    (r"\bmenu\b|hamburger|navigation|navigazione|sidebar|barra laterale", "Clicca l'icona del menu"),
    (r"aiuto|\bhelp\b|support|assistenza|^\?$", "Clicca l'icona dell'aiuto"),
    (r"chiudi|\bclose\b|dismiss|^[x×✕✖]$", "Clicca la × per chiudere"),
    (r"modifica|\bedit\b|pencil|rename|rinomina", "Clicca l'icona per modificare"),
    (r"elimina|delete|trash|cestino|remove|rimuovi", "Clicca l'icona del cestino"),
    (r"condividi|\bshare\b", "Clicca l'icona per condividere"),
    (r"scarica|download", "Clicca l'icona per scaricare"),
    (r"allega|attach|upload|carica", "Clicca l'icona per caricare un file"),
    (r"aggiungi|\badd\b|\bnew\b|nuov[oa]|create|\bcrea\b|^\+$|\bplus\b", "Clicca il + per aggiungere"),
    (r"^(?:altro|altre opzioni)$|\bmore\b|options|opzioni|kebab|ellipsis|azioni|actions", "Clicca i puntini con le altre opzioni"),
    (r"^home\b|pagina iniziale", "Clicca l'icona della casa"),
    (r"lingua|language|globe", "Clicca l'icona della lingua"),
    (r"prefer?iti|favou?rit|wish|cuore|heart|mi piace", "Clicca l'icona dei preferiti"),
    (r"^(?:invia|send|manda)\b", "Clicca l'icona per mandare"),
    (r"\bcopia\b|\bcopy\b", "Clicca l'icona per copiare"),
    (r"indietro|\bback\b|precedente|previous", "Clicca la freccia per tornare indietro"),
    (r"calendar", "Clicca l'icona del calendario"),
    (r"messagg|\bchat\b|inbox|\bposta\b", "Clicca l'icona dei messaggi"),
)


@functools.lru_cache(maxsize=1)
def _icone() -> tuple:
    return tuple((re.compile(r), detto) for r, detto in ICONE)


def icona(nome) -> str:
    """Un pulsante col solo disegno: «Clicca l'icona delle impostazioni». "" = non si sa che cosa e'."""
    n = piano(nome)
    return next((detto for r, detto in _icone() if r.search(n)), "") if 0 < len(n) <= 60 and len(n.split()) <= 6 else ""   # «Accedi per usufruire dei servizi del Comune» e' il marchio in cima, non l'icona dell'account
