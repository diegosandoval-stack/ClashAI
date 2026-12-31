# ClashAI

Bot de Clash Royale para practicar en amistosas, controlado desde PowerShell. Uso personal.

**Estado:** fase 1. Probado en un simulador; la primera prueba con el juego real está en marcha.

En Windows: `emulador.ps1` instala y abre el Android; `bot.ps1` instala, actualiza y enciende el bot:

- `bot.ps1 jugar`: el bot de siempre, con cualquier mazo. `bot.ps1 jugar hog`: el especialista, solo con Hog 2.6.
- `bot.ps1`, sin nada más: un menú para elegir con qué bot jugar, preparar las fotos o apagar. La tecla P para el bot y vuelve al menú.
- `bot.ps1 parar`: lo apaga.

El especialista es [riccont/crai](https://github.com/riccont/crai) (AGPL-3.0), afinado de [Mastermind v1](https://github.com/Mr-Badass2/mastermind-v1).

- [Plan por fases](docs/PLAN.md)
- [Revisión del prototipo y las referencias](docs/REVISION.md)
- [Manual del prototipo](docs/manual-prototipo.md)

Ve y toca la pantalla gracias a [ClashRoyaleBuildABot](https://github.com/Pbatch/ClashRoyaleBuildABot) (MIT).
Supercell prohíbe los bots: usa una cuenta que no te importe perder. Proyecto no afiliado a Supercell.
