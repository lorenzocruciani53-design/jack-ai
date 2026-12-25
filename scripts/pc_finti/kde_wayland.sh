# Una scrivania KDE Plasma vera su Wayland, senza monitor (li finge lei: SCHERMI=1 o 2, SCALA=1.5 per tutto piu' grande, come sui portatili); poi parte la prova (PROVA, se non e' prova.py).
# Dove si mettono le finestre, dov'e' il mouse e chi ha il permesso di muoverlo lo decide KDE, come sui PC veri.
if [ "$1" != dentro ]; then   # prima l'ambiente, poi il suo D-Bus: quello che si accende da solo deve trovarlo gia' giusto
  mkdir -p uscita; unset DISPLAY WAYLAND_DISPLAY
  export XDG_RUNTIME_DIR=/tmp/stanza-$(id -u); mkdir -m 700 -p $XDG_RUNTIME_DIR; mkdir -p /tmp/.X11-unix 2>/dev/null
  export KDE_SESSION_VERSION=$(kwin_wayland --version | grep -o '[0-9]*' | head -1)
  export LANG=C.UTF-8 LANGUAGE=it XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true XDG_MENU_PREFIX=plasma- LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=wayland
  exec dbus-run-session -- bash "$0" dentro
fi
mkdir -p ~/.local/share/applications   # la scheda che il programma di Jack si mette da solo: da li' KDE sa come si chiama chi gli chiede il permesso
printf '[Desktop Entry]\nType=Application\nName=Jack\nExec=/usr/bin/true\n' > ~/.local/share/applications/jack.desktop
mkdir -p ~/.config; printf '[Layout]\nLayoutList=it\nUse=true\n' > ~/.config/kxkbrc
kwin_wayland --version
(pipewire & sleep 1; wireplumber) > uscita/pipewire.txt 2>&1 &
X=--xwayland; [ $KDE_SESSION_VERSION = 5 ] && X=   # quello di Ubuntu 24.04 senza una scheda grafica cade, e KWin 5 resta fermo ad aspettarlo
kwin_wayland --virtual --width 1920 --height 1080 --output-count ${SCHERMI:-1} $X --no-lockscreen --socket wayland-0 > uscita/kwin.txt 2>&1 &
for i in $(seq 60); do sleep 0.5; [ -S $XDG_RUNTIME_DIR/wayland-0 ] && break; done
sleep 3
export WAYLAND_DISPLAY=wayland-0; [ -n "$X" ] && export DISPLAY=:$(ls /tmp/.X11-unix 2>/dev/null | sed -n 's/^X//p' | head -1)
XAUTHORITY=$(ls $XDG_RUNTIME_DIR/xauth_* 2>/dev/null | head -1); export XAUTHORITY
dbus-update-activation-environment WAYLAND_DISPLAY DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE KDE_FULL_SESSION KDE_SESSION_VERSION QT_QPA_PLATFORM LANG LANGUAGE XDG_RUNTIME_DIR > /dev/null 2>&1
pkill -f 'libexec/xdg-desktop-portal|lib/xdg-desktop-portal'   # chi si e' acceso prima dello schermo non lo vede: riparte da solo alla prima domanda
if [ "${SCALA:-1}" != 1 ]; then   # come dalle impostazioni dello schermo: l'opzione di KWin da sola non basta
  for i in $(seq ${SCHERMI:-1}); do kscreen-doctor output.$i.scale.$SCALA; done
  sleep 1; kscreen-doctor -o | grep -i "scale\|geometry"
fi
plasmashell > uscita/plasmashell.txt 2>&1 &
sleep 6
[ -n "$SENZA_PERMESSO" ] || python3 -X utf8 -u scripts/pc_finti/kde_permesso.py
python3 -X utf8 -u scripts/pc_finti/${PROVA:-prova.py}; esito=$?
echo "--- KWin dice:"; grep -iv "avahi\|NetworkManager\|upower\|bluez\|keysym\|xkbcomp\|keycode" uscita/kwin.txt | sort | uniq -c | sort -rn | head -25 | cut -c1-260
exit $esito
