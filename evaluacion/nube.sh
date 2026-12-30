#!/bin/sh
# Deja una máquina nueva de la nube lista para medir: piezas de Python, CR-Kata, las redes y los mazos. Unos 5 minutos; se puede repetir.
#   sh evaluacion/nube.sh && . datos/entorno.sh
#   .venv/bin/python -m evaluacion.variado consejo mastermind --partidas 100 --semilla 800000 --salida runs/x.jsonl
# Las redes van en datos/redes y KATA en datos/cr-kata-v2: fuera de git. No ejecuta código de nadie salvo el de CR-Kata y Mastermind.
set -eu
cd "$(dirname "$0")/.."
AQUI="$(pwd)"; R="$AQUI/datos/redes"; K="$AQUI/datos/cr-kata-v2"
mkdir -p "$R/cryptonite" "$R/mastermind/mastermind/data" "$R/mastermind/weights" "$R/golem" datos/liga/replays runs

baja() {  # destino, url, sha256
    [ -f "$1" ] && echo "$3  $1" | sha256sum -c --quiet - 2>/dev/null && return
    curl -sSfL --retry 5 --retry-all-errors -o "$1" "$2"
    echo "$3  $1" | sha256sum -c --quiet -
}

[ -x .venv/bin/python ] || uv venv -q -p 3.12 .venv
uv pip install -q -p .venv/bin/python torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -q -p .venv/bin/python -r requirements.txt pytest royalesim==0.1.75 polars openvino pyarrow

if [ ! -d "$K/sim" ]; then       # siempre la misma versión: kaggle/libespejo.so va compilada contra ella
    git init -q "$K"
    git -C "$K" fetch -q --depth 1 https://github.com/chen-006/CR-Kata-v2 bb52c374d5b5d785276fb66ab0a1af8fe7d84f11
    GIT_LFS_SKIP_SMUDGE=1 git -C "$K" checkout -q FETCH_HEAD
fi
G=https://github.com/chen-006/CR-Kata-v2/releases/download
baja "$K/weights/enhanced_actor.npz" $G/v1.2.0/enhanced_actor.npz 481a3f3a082368352cbbbbb829aeac351ab31f3057e95e0b6b1c6e5506adfb64
baja "$K/weights/actor_u008100.npz" $G/v1.1.0/actor_u008100.npz f6cdb92923ff4c8d8013bd33b068d7bab02b3f059f8dff25cedc08b87f3b539e
baja "$K/weights/aux_heads_u008100.npz" $G/v1.1.0/aux_heads_u008100.npz 45ccf4bc1cc3cd9eb592af1fd4420db6cdf584e7f04ffad1ec4526b2a3a551c6
# En Kaggle no se compila: va ya hecho en kaggle/ (espejo/construir_kaggle.sh).
if [ -n "${SIN_COMPILAR:-}" ]; then cp kaggle/libespejo.so espejo/libespejo.so; else sh espejo/construir.sh "$K"; fi

M=https://raw.githubusercontent.com/Mr-Badass2/mastermind-v1/ca07ef4e56e1af3bc80d3e6a61b13f8f03bda0f8
for f in bot.py LICENSE mastermind/__init__.py mastermind/encoder.py mastermind/features.py mastermind/history.py mastermind/model.py \
         mastermind/tables.py mastermind/data/tables.json.gz; do
    [ -f "$R/mastermind/$f" ] || curl -sSfL --retry 5 -o "$R/mastermind/$f" "$M/$f"
done
baja "$R/mastermind/weights/mastermind_v1.pt" $M/weights/mastermind_v1.pt b6cdfdbeb722ad5202749f63187d874ef12c1113d7c7d38af689fc4946186514
H=https://huggingface.co
baja "$R/cryptonite/CRYPtonite-v0.6.onnx" $H/crip-torium/CRYPtonite/resolve/6e7163c49c5071b8f0346a6d1e5b0c1f5fc3adb1/CRYPtonite-v0.6.onnx \
    7e237ef08dac2227ea7584c965257794314b90d7a912cd54c4a360ad7abfad08
baja "$R/golem/golemsmash_v2.onnx" $H/willyy5/GolemSmash/resolve/96e7f8c22b3edd16bc37923f167c602011a6be89/golemsmash_v2.onnx \
    c18d6988a061694575f7752b5d85b02efb68a508649cd44c5929c9bf5526d95c

if [ ! -f datos/mazos_liga.json ]; then
    for i in 000000 000001 000002 000003; do
        [ -f datos/liga/replays/part-$i.parquet ] ||
            curl -sSfL --retry 5 -o datos/liga/replays/part-$i.parquet $H/datasets/A1A2CV3/IL_Replay_1115/resolve/main/replays/part-$i.parquet
    done
    .venv/bin/python -m entrenamiento.mazos_liga
fi
# RAPIDO (bfloat16, evaluacion/rapido.py) solo para medir en la nube. En Kaggle no: allí el bot juega en precisión completa.
ATAJO=" RAPIDO=1"; [ -n "${SIN_COMPILAR:-}" ] && ATAJO=""
cat > datos/entorno.sh <<FIN
export KATA=$K CRYPTONITE=$R/cryptonite MASTERMIND=$R/mastermind REDES=$R/golem BABAAINI=$R/golem$ATAJO
FIN
echo "Listo. Antes de medir: . datos/entorno.sh"
