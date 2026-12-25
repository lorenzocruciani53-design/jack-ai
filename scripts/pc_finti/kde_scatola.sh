# KDE Plasma dentro una scatola (docker): l'ultimo con archlinux, quello di Ubuntu 26.04, o il 5.27 di Ubuntu 24.04. Mette i programmi, crea una persona e accende la scrivania (kde_wayland.sh).
set -e
if command -v pacman > /dev/null; then
  pacman -Syu --noconfirm --needed kwin plasma-workspace plasma-desktop xdg-desktop-portal xdg-desktop-portal-kde xdg-desktop-portal-gtk spectacle kwrite kcalc dolphin kdialog qt6-wayland python python-pip python-gobject python-cairo python-pyqt6 \
    gtk3 gtk4 libadwaita at-spi2-core xorg-xwayland ttf-dejavu pipewire wireplumber tesseract tesseract-data-ita tesseract-data-eng xterm tk git sudo which > /tmp/pezzi.txt 2>&1 || { tail -20 /tmp/pezzi.txt; exit 1; }
else
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq > /dev/null 2>&1 || true
  apt-get install -y -q --no-install-recommends kwin-wayland plasma-workspace plasma-desktop xdg-desktop-portal xdg-desktop-portal-kde xdg-desktop-portal-gtk kde-spectacle kwrite kcalc dolphin kdialog qt6-wayland python3 python3-pip python3-gi python3-gi-cairo \
    python3-pyqt6 python3-tk gir1.2-gtk-3.0 gir1.2-gtk-4.0 gir1.2-adw-1 at-spi2-core dbus-user-session dbus-x11 xwayland fonts-dejavu pipewire wireplumber tesseract-ocr tesseract-ocr-ita xterm git procps > /tmp/pezzi.txt 2>&1 \
    || { tail -20 /tmp/pezzi.txt; exit 1; }
fi
# i programmi di prima, fatti con Qt 5: dove non ci sono piu' se ne fa a meno
if command -v pacman > /dev/null; then pacman -S --noconfirm --needed python-pyqt5 qt5-wayland > /tmp/vecchi.txt 2>&1 || tail -2 /tmp/vecchi.txt
else apt-get install -y -q --no-install-recommends python3-pyqt5 qtwayland5 > /tmp/vecchi.txt 2>&1 || tail -2 /tmp/vecchi.txt; fi
python3 -m pip install --quiet --break-system-packages --root-user-action=ignore mss==10.2.0 pillow==13.0.0 python-xlib==0.33 jeepney==0.9.0 websockets==15.0.1 pypdf==7.4.2 cryptography
useradd -m marta; mkdir -p uscita /tmp/.X11-unix; chmod 1777 /tmp/.X11-unix; chown -R marta .
runuser -u marta -- env HOME=/home/marta PROVA="$PROVA" PARTE="$PARTE" CHE="$CHE" SOLO="$SOLO" SCHERMI="$SCHERMI" SCALA="$SCALA" SENZA_PERMESSO="$SENZA_PERMESSO" GITHUB_ACTIONS="$GITHUB_ACTIONS" bash scripts/pc_finti/kde_wayland.sh
