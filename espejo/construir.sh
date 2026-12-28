#!/bin/sh
# Compila el tablero espejo con el código de CR-Kata-v2. Uso: sh espejo/construir.sh CARPETA_DE_CR_KATA
# Con g++ 13 y 14 el compilador se rompe en battle_world.cpp; con clang 18 va bien.
set -eu
K="$1/sim"; AQUI="$(cd "$(dirname "$0")" && pwd)"; O="$AQUI/obj"; CXX="${CXX:-clang++-18}"
F="-std=c++17 -O3 -march=x86-64-v3 -ffp-contract=off -fPIC -pthread -w -I$K/include -I$K/src"
mkdir -p "$O"
for m in expr_filter data_tables pathfinding_grid pathfinding_move combat_target match_deploy projectile_area \
         actions_batch_a actions_batch_b parity_trace official_replay battle_world; do
    [ -f "$O/$m.o" ] || "$CXX" $F -c "$K/src/$m.cpp" -o "$O/$m.o"
done
"$CXX" $F -DCRSIM_V2_BUILD_DLL=1 -c "$AQUI/espejo.cpp" -o "$O/espejo.o"
"$CXX" -shared -pthread "$O"/*.o -o "$AQUI/libespejo.so"
echo "Listo: $AQUI/libespejo.so"
