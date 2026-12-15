# Maintainer: Anatoly Shcherbina <avshcherbina@gmail.com>

pkgname=ru-wordle-gtk4
pkgver=1.0.1
pkgrel=1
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
            '258be38775ca840337e1135e1c9bc83048138dd20dc431e2d5d3ac0f4bb90c17'
            'c2ef514481cf8a8db7826c633b4d643aacc73c32fc22bae2ade1c6f31b69d279'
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
