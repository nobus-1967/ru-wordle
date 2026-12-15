# Maintainer: Anatoly Shcherbina <avshcherbina@gmail.com>

pkgname=ru-wordle-gtk4
pkgver=1.0.1
pkgrel=2
pkgdesc="Native GTK4/Libadwaita Russian Wordle game"
arch=('any')
url="https://github.com/nobus-1967/ru-wordle"
license=('MIT')
depends=('python' 'python-gobject' 'gtk4' 'libadwaita')
BUILDDIR="$startdir/.build"
SRCDEST="$startdir/src"
source=(
    "$startdir/src/ru-wordle.py"
    "$startdir/src/words_start.txt"
    "$startdir/src/words_full.txt"
    "$startdir/src/ru-wordle.svg"
)
sha256sums=('7f5de0b44739f465e9af3572c65006fab31d310e416f10c6f299d433f96b8db9'
            '10f98f73d0e7d09febe09905fcf3e524de22eb859c743fde560ec6243158aebb'
            '2e0815823ae3456e8bd03585b7aa80a354ef9369bd91546ae21d2a723cb0e7c3'
            'a3970491ed85e6f175e92ddf47979bae164854b9e05d99bb60e588adfbdda076')

package() {
    install -Dm755 "$srcdir/ru-wordle.py" "$pkgdir/usr/share/ru-wordle/ru-wordle.py"
    install -Dm644 "$srcdir/words_start.txt" "$pkgdir/usr/share/ru-wordle/words_start.txt"
    install -Dm644 "$srcdir/words_full.txt" "$pkgdir/usr/share/ru-wordle/words_full.txt"

    install -d "$pkgdir/usr/bin"
    ln -s /usr/share/ru-wordle/ru-wordle.py "$pkgdir/usr/bin/ru-wordle"

    install -Dm644 "$srcdir/ru-wordle.svg" \
        "$pkgdir/usr/share/icons/hicolor/scalable/apps/ru-wordle.svg"

    install -Dm644 /dev/stdin "$pkgdir/usr/share/applications/ru-wordle.desktop" << 'EOF'
[Desktop Entry]
Type=Application
Name=Wordle
Name[ru]=Wordle
Comment=Russian Wordle game
Comment[ru]=Русская версия Wordle
Exec=/usr/bin/ru-wordle
Icon=ru-wordle
Categories=Game;LogicGame;
StartupWMClass=ru.wordle.RuWordle
Terminal=false
EOF
}
