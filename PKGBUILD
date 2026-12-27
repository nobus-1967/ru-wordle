# Maintainer: Anatoly Shcherbina <avshcherbina@gmail.com>

pkgname=ru-wordle-gtk4
pkgver=1.4.0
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
    "$startdir/src/dict_start.txt"
    "$startdir/src/dict_middle.txt"
    "$startdir/src/dict_big.txt"
    "$startdir/src/dict_proof.txt"
    "$startdir/src/ru-wordle.svg"
)
sha256sums=('1ab21b68121028c4f4422b84abb574820bc8cbb1909344256d10670baa70285f'
            'd86e020eaaf2fa75e259a3f7c3822c994e1fbf60d4675301492b0a05b46498c0'
            '2593c4b939a5c372d469d8a53a435d3c84bfa6e7fc3f6dd3f05a46875103f532'
            '207ccc09aacc026487be9f15caae5a50fcf8aee306b3b42d599fb4bb5c146f19'
            'cfd2cbcd49792255431ac8a90fe661b4c282a59ce75f7b77de2e5fc45ee28142'
            'a3970491ed85e6f175e92ddf47979bae164854b9e05d99bb60e588adfbdda076')

package() {
    install -Dm755 "$srcdir/ru-wordle.py" "$pkgdir/usr/share/ru-wordle/ru-wordle.py"
    install -Dm644 "$srcdir/dict_start.txt" "$pkgdir/usr/share/ru-wordle/dict_start.txt"
    install -Dm644 "$srcdir/dict_middle.txt" "$pkgdir/usr/share/ru-wordle/dict_middle.txt"
    install -Dm644 "$srcdir/dict_big.txt" "$pkgdir/usr/share/ru-wordle/dict_big.txt"
    install -Dm644 "$srcdir/dict_proof.txt" "$pkgdir/usr/share/ru-wordle/dict_proof.txt"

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
