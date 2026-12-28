#!/bin/sh
# Compila espejo.dll para Windows desde Linux. Uso: sh espejo/construir_windows.sh CARPETA_DE_CR_KATA
# Necesita clang++-18 y mingw-w64. Sin -femulated-tls, la DLL se rompe al cargarla desde Python.
set -eu
K="$1/sim"; AQUI="$(cd "$(dirname "$0")" && pwd)"; O="$AQUI/obj/win"
CXX="clang++-18 --target=x86_64-w64-mingw32"
F="-std=c++17 -O2 -march=x86-64-v3 -ffp-contract=off -femulated-tls -w -I$K/include -I$K/src"
mkdir -p "$O"
printf '%s\n' expr_filter data_tables pathfinding_grid pathfinding_move combat_target match_deploy projectile_area \
    actions_batch_a actions_batch_b parity_trace official_replay battle_world |
    xargs -P 4 -I{} sh -c "[ -f $O/{}.o ] || $CXX $F -c $K/src/{}.cpp -o $O/{}.o"
$CXX $F -DCRSIM_V2_BUILD_DLL=1 -c "$AQUI/espejo.cpp" -o "$O/espejo.o"
$CXX -shared -static "$O"/*.o -o "$AQUI/espejo.dll" 2>&1 | grep -v "duplicate section" || true
x86_64-w64-mingw32-strip "$AQUI/espejo.dll"
echo "Listo: $AQUI/espejo.dll"
