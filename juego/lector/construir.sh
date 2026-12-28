#!/bin/sh
# Compila lo que corre dentro del celular: el lector de pantalla y los toques. Necesita javac, el android.jar de Android 13 o más y d8 (build-tools de Google).
# Uso: sh juego/lector/construir.sh RUTA/android.jar RUTA/d8
set -e
AQUI=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -r "$T"' EXIT
javac --release 11 -cp "$1" -d "$T" "$AQUI/JpegServer.java" "$AQUI/Toques.java"
"$2" --min-api 33 --lib "$1" --output "$T/lector.jar" "$T"/*.class
cp "$T/lector.jar" "$AQUI/lector.jar"; ls -la "$AQUI/lector.jar"
