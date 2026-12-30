#!/bin/sh
# El espejo para una máquina Linux más vieja que la de la nube (los cuadernos de Kaggle): kaggle/libespejo.so. Uso, después de construir.sh:
#   sh espejo/construir_kaggle.sh
# Solo hay que rehacerla si cambia espejo.cpp.
set -eu
AQUI="$(cd "$(dirname "$0")" && pwd)"; O="$AQUI/obj"; CXX="${CXX:-clang++-18}"; SALE="$AQUI/../kaggle/libespejo.so"
mkdir -p "$AQUI/../kaggle"
# Las funciones de la nube que Kaggle no tiene: strtol y strtoul con su nombre nuevo (glibc 2.38) y arc4random (2.36, que pide libstdc++).
cat > "$O/viejo.c" <<'FIN'
extern long strtol_de_siempre(const char *, char **, int) __asm__("strtol");
long __isoc23_strtol(const char *s, char **e, int b) { return strtol_de_siempre(s, e, b); }
extern unsigned long strtoul_de_siempre(const char *, char **, int) __asm__("strtoul");
unsigned long __isoc23_strtoul(const char *s, char **e, int b) { return strtoul_de_siempre(s, e, b); }
#include <sys/random.h>
unsigned int arc4random(void) { unsigned int v = 0; if (getrandom(&v, sizeof v, 0) != sizeof v) v = 0; return v; }
FIN
"$CXX" -x c -std=gnu17 -U_GNU_SOURCE -O2 -fPIC -c "$O/viejo.c" -o "$O/viejo.kaggle"
"$CXX" -shared -pthread -static-libstdc++ -static-libgcc "$O"/*.o "$O/viejo.kaggle" -o "$SALE"
strip "$SALE"
echo "Listo: $SALE (pide como mucho $(objdump -T "$SALE" | grep -oE 'GLIBC_[0-9.]+' | sort -uV | tail -1))"
