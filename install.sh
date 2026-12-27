#!/usr/bin/env bash
# Local installer for ru-wordle (installs from src/).
set -euo pipefail

APP_NAME="ru-wordle"
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_SOURCE="$PROJECT_DIR/src/ru-wordle.py"
ICON_SOURCE="$PROJECT_DIR/src/ru-wordle.svg"
DICT_START_SOURCE="$PROJECT_DIR/src/dict_start.txt"
DICT_MIDDLE_SOURCE="$PROJECT_DIR/src/dict_middle.txt"
DICT_BIG_SOURCE="$PROJECT_DIR/src/dict_big.txt"

BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="$HOME/.local/share/ru-wordle"
ICON_DIR="$HOME/.local/share/icons"
DESKTOP_DIR="$HOME/.local/share/applications"

BIN_LINK="$BIN_DIR/$APP_NAME"
APP_TARGET="$APP_DIR/ru-wordle.py"
ICON_TARGET="$ICON_DIR/ru-wordle.svg"
DICT_START_TARGET="$APP_DIR/dict_start.txt"
DICT_MIDDLE_TARGET="$APP_DIR/dict_middle.txt"
DICT_BIG_TARGET="$APP_DIR/dict_big.txt"
DESKTOP_FILE="$DESKTOP_DIR/ru-wordle.desktop"

usage() {
    printf 'Usage: %s [--install|-i|--uninstall|-u|--help]\n' "$0"
}

require_sources() {
    local source
    DICT_PROOF_SOURCE="$PROJECT_DIR/src/dict_proof.txt"
    for source in "$APP_SOURCE" "$ICON_SOURCE" "$DICT_START_SOURCE" "$DICT_MIDDLE_SOURCE" "$DICT_BIG_SOURCE" "$DICT_PROOF_SOURCE"; do
        if [[ ! -f "$source" ]]; then
            printf 'Missing required file: %s\n' "$source" >&2
            exit 1
        fi
    done
}

install_app() {
    require_sources
    mkdir -p "$BIN_DIR" "$APP_DIR" "$ICON_DIR" "$DESKTOP_DIR"

    install -m 755 "$APP_SOURCE" "$APP_TARGET"
    install -m 644 "$ICON_SOURCE" "$ICON_TARGET"
    install -m 644 "$DICT_START_SOURCE" "$DICT_START_TARGET"
    install -m 644 "$DICT_MIDDLE_SOURCE" "$DICT_MIDDLE_TARGET"
    install -m 644 "$DICT_BIG_SOURCE" "$DICT_BIG_TARGET"
    install -m 644 "$DICT_PROOF_SOURCE" "$APP_DIR/dict_proof.txt"

    ln -sfn "$APP_TARGET" "$BIN_LINK"

    cat > "$DESKTOP_FILE" <<'EOF'
[Desktop Entry]
Type=Application
Name=Wordle
Name[ru]=Wordle
Comment=Russian Wordle game
Comment[ru]=Русская версия Wordle
Exec=ru-wordle
Icon=ru-wordle
Categories=Game;LogicGame;
StartupWMClass=ru.wordle.RuWordle
Terminal=false
EOF

    printf 'Installed %s:\n' "$APP_NAME"
    printf '  app:      %s\n' "$APP_TARGET"
    printf '  link:     %s\n' "$BIN_LINK"
    printf '  icon:     %s\n' "$ICON_TARGET"
    printf '  dicts:    %s\n' "$APP_DIR"
    printf '  launcher: %s\n' "$DESKTOP_FILE"
}

uninstall_app() {
    rm -f "$BIN_LINK" \
          "$APP_TARGET" \
          "$ICON_TARGET" \
          "$DICT_START_TARGET" \
          "$DICT_MIDDLE_TARGET" \
          "$DICT_BIG_TARGET" \
          "$APP_DIR/dict_proof.txt" \
          "$DESKTOP_FILE"

    printf 'Removed %s files (launcher, link, app, icon, dictionaries).\n' "$APP_NAME"
    printf 'Configuration and statistics in %s were preserved.\n' "$APP_DIR"
}

case "${1:---install}" in
    --install|-i)
        install_app
        ;;
    --uninstall|-u)
        uninstall_app
        ;;
    -h|--help|help)
        usage
        ;;
    *)
        printf 'Unknown command: %s\n' "$1" >&2
        usage >&2
        exit 1
        ;;
esac
