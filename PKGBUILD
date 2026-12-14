# Maintainer: nobus-1967
pkgname=ru-wordle-gtk4
pkgver=1.0.0
pkgrel=1
pkgdesc="Native GTK4/Libadwaita Russian Wordle game"
arch=('any')
url="https://github.com/nobus-1967"
license=('MIT')
depends=('python' 'python-gobject' 'gtk4' 'libadwaita')
source=(
    "ru-wordle.py"
    "words_start.txt"
    "words_full.txt"
    "ru-wordle.svg"
)
sha256sums=('09ac952dfa4627dccbe8976ebf5d7c52e522b8cdaf1a326747abaed3e40f12bb'
            'ac3107664488d1b7a780682b4772a0335870352d62493298f2873a9342423ced'
            '41250e22ec40202fef4133ad232017e29cef7f1b968ab507d3ef6eb1c0fe06cb'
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
Comment=Russian Wordle desktop game
Exec=/usr/bin/ru-wordle
Icon=ru-wordle
Categories=Game;LogicGame;
StartupWMClass=RuWordle
Terminal=false
EOF
}
