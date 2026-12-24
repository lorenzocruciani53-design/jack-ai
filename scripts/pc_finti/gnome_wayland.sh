# Una scrivania GNOME vera su Wayland, senza monitor (li finge lei: SCHERMI=1 o 2), con dentro l'estensione di Jack; poi parte la prova.
# La lancia pc-finti.yml. Dove si mettono le finestre e dov'e' il mouse lo decide GNOME, come sui PC veri.
if [ "$1" != dentro ]; then   # prima l'ambiente, poi il suo D-Bus: quello che si accende da solo deve trovarlo gia' giusto
  mkdir -p uscita; unset DISPLAY
  export XDG_RUNTIME_DIR=/tmp/stanza; mkdir -m 700 -p $XDG_RUNTIME_DIR
  export LANG=C.UTF-8 LANGUAGE=it XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=ubuntu:GNOME LIBGL_ALWAYS_SOFTWARE=1 GNOME_SHELL_SESSION_MODE=user
  exec dbus-run-session -- bash "$0" dentro
fi
gsettings set org.gnome.desktop.input-sources sources "[('xkb','it')]"
gsettings set org.gnome.shell welcome-dialog-last-shown-version '99'
python -X utf8 -c "from app import linux_gnome as G; print('estensione messa:', G.metti(), 'GNOME', G.versione_gnome(), 'pronta:', G.pronta())"
DUE=""; [ "$SCHERMI" = 2 ] && DUE="--virtual-monitor 1920x1080"
gnome-shell --headless --wayland --virtual-monitor 1920x1080 $DUE > uscita/gnome.txt 2>&1 &
for i in $(seq 60); do sleep 0.5; [ -S $XDG_RUNTIME_DIR/wayland-0 ] && break; done
sleep 4
export WAYLAND_DISPLAY=wayland-0 DISPLAY=:0 XAUTHORITY=$(ls -d $XDG_RUNTIME_DIR/.mutter-Xwaylandauth* | head -1)
python -X utf8 -u scripts/pc_finti/prova.py; esito=$?
echo "--- GNOME dice:"; grep -iv "avahi\|NetworkManager\|geoclue\|upower\|bluez\|keysym\|xkbcomp\|keycode" uscita/gnome.txt | tail -20 | cut -c1-300
exit $esito
