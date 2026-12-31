"""El control desde Discord. Solo obedece a una persona en un servidor.

    python -m bot.discord_bot
"""
from __future__ import annotations

import asyncio
import io
import os
import re
import sys
from pathlib import Path

import discord
import yaml
from discord import app_commands

from juego import marcador
from juego.adb import Adb
from juego.grabar import REGISTRO, informe
from juego.mazo import guardado
from juego.motor import Motor

RAIZ = Path(__file__).resolve().parents[1]
TOKEN_MALO = 3        # con este código, bot.ps1 vuelve a pedir los datos


def leer_env(ruta: Path) -> None:
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
            clave, sep, valor = linea.partition("=")
            if sep and not clave.lstrip().startswith("#"):
                os.environ.setdefault(clave.strip(), valor.strip().strip('"'))


def limpio(token: str) -> str:
    """Al pegar en la ventana de Windows se cuelan caracteres invisibles."""
    return re.sub(r"[^A-Za-z0-9_.-]", "", token)


def crear(dueno: int, servidor: int, motor: Motor, adb: Adb) -> discord.Client:
    guild = discord.Object(id=servidor)

    class SoloYo(app_commands.CommandTree):
        async def interaction_check(self, i: discord.Interaction) -> bool:
            if i.user.id == dueno and i.guild_id == servidor:
                return True
            await i.response.send_message("Este bot es privado.", ephemeral=True)
            return False

    class Cliente(discord.Client):
        async def setup_hook(self):
            await arbol.sync(guild=guild)

    cliente = Cliente(intents=discord.Intents.default())
    arbol = SoloYo(cliente)
    candado = asyncio.Lock()

    def comando(nombre, descripcion):
        return arbol.command(name=nombre, description=descripcion, guild=guild)

    async def hacer(i: discord.Interaction, funcion, *args, foto: bool = False):
        """Corre algo lento sin bloquear Discord y responde con el resultado o el error."""
        await i.response.defer()
        try:
            async with candado:
                r = await asyncio.to_thread(funcion, *args)
                if foto:
                    png = await asyncio.to_thread(adb.captura)
                    await i.followup.send(r or "", file=discord.File(io.BytesIO(png), "pantalla.png"))
                else:
                    await i.followup.send(r or "Listo.")
        except Exception as e:
            await i.followup.send(f"Falló: {e}"[:1900] if type(e) is RuntimeError else f"Falló: {type(e).__name__}: {e}"[:1900])

    @comando("estado", "¿Qué está haciendo el bot?")
    async def estado(i: discord.Interaction):
        await i.response.send_message(f"{motor.resumen()}\n{marcador.texto()}")

    @comando("jugar", "Enciende el bot: juega la partida que tú empieces (no busca rivales)")
    async def jugar(i: discord.Interaction):
        def f():
            motor.serial = adb.comprobar()                 # con otro serial, el framework reinicia adb y tarda 5 s más
            motor.encender(buscar_partidas=False)
            return "Encendido. Empieza una partida de **entrenamiento** (usa /captura y /tocar)."
        await hacer(i, f)

    @comando("batalla", "Busca partidas solo, contra personas reales (riesgo de baneo)")
    @app_commands.describe(confirmar="Escribe SI para aceptar el riesgo de que baneen la cuenta")
    async def batalla(i: discord.Interaction, confirmar: str):
        if confirmar.strip().upper() != "SI":
            await i.response.send_message("No encendí nada. Supercell prohíbe los bots; si aceptas, pon confirmar: SI")
            return

        def f():
            motor.serial = adb.comprobar()                 # con otro serial, el framework reinicia adb y tarda 5 s más
            motor.encender(buscar_partidas=True)
            return "Encendido, buscando partida. Usa /parar para detenerlo."
        await hacer(i, f)

    @comando("parar", "Apaga el bot")
    async def parar(i: discord.Interaction):
        def f():
            motor.apagar()
            return motor.resumen()
        await hacer(i, f)

    @comando("captura", "Foto de la pantalla del juego")
    async def captura(i: discord.Interaction):
        await hacer(i, lambda: None, foto=True)

    @comando("informe", "Archivo con lo que vio y decidió el bot en las últimas 10 partidas, para arreglar fallos")
    async def informe_(i: discord.Interaction):
        await i.response.defer()
        try:
            nombre, datos = await asyncio.to_thread(informe)
            await i.followup.send("Descárgalo y súbelo al chat de Claude.", file=discord.File(io.BytesIO(datos), nombre))
        except Exception as e:
            await i.followup.send(f"Falló: {type(e).__name__}: {e}"[:1900])

    @comando("resultado", "Anota quién ganó la amistosa que acaban de jugar, y dice cómo va la serie")
    @app_commands.describe(quien="Quién ganó")
    @app_commands.choices(quien=[app_commands.Choice(name=n, value=v) for n, v in (
        ("Gané yo", "dueño"), ("Ganó el bot", "bot"), ("Empate", "empate"), ("Borrar el último (lo anoté mal)", "borrar"))])
    async def resultado(i: discord.Interaction, quien: str):
        await i.response.send_message(marcador.borrar_ultimo() if quien == "borrar" else marcador.anotar(quien, motor.mazo_puesto))

    @comando("tocar", "Toca la pantalla en los números de la cuadrícula (0-100)")
    async def tocar(i: discord.Interaction, x: app_commands.Range[float, 0, 100], y: app_commands.Range[float, 0, 100]):
        def f():
            adb.tocar(x, y)
            import time
            time.sleep(1.5)
            return f"Toqué ({x:g}, {y:g})."
        await hacer(i, f, foto=True)

    @comando("agresividad", "Del 1 (paciente) al 9 (muy agresivo); 5 es lo normal")
    async def agresividad(i: discord.Interaction, nivel: app_commands.Range[int, 1, 9]):
        motor.ajustar(0.3 * (nivel - 5))
        await i.response.send_message(f"Agresividad {nivel}.")

    return cliente


def registrar():
    """En la ventana, solo lo importante (el framework escribe diez líneas por segundo); lo mismo queda en un archivo para /informe."""
    from loguru import logger
    def util(r):                                           # en el menú, el framework repite "Waiting on..." dos veces por segundo
        return r["function"] != "_log_and_wait"

    logger.remove()
    logger.add(sys.stderr, level="INFO", format="{time:HH:mm:ss} {level} {message}", filter=util)
    logger.add(REGISTRO, level="INFO", rotation="500 KB", retention=1, encoding="utf-8", filter=util)


def con_prioridad() -> bool:
    """Que Windows atienda antes al bot que a los demás programas: con el procesador ocupado miraba 6 veces por segundo en vez de 9."""
    if sys.platform != "win32":
        return False
    import ctypes
    nucleo = ctypes.WinDLL("kernel32")
    nucleo.GetCurrentProcess.restype = ctypes.c_void_p
    nucleo.SetPriorityClass.argtypes = ctypes.c_void_p, ctypes.c_uint32
    return bool(nucleo.SetPriorityClass(nucleo.GetCurrentProcess(), 0x8000))      # un punto por encima de lo normal


def main():
    con_prioridad()
    leer_env(RAIZ / ".env")
    faltan = [k for k in ("DISCORD_TOKEN", "DISCORD_DUENO_ID", "DISCORD_SERVIDOR_ID") if not os.environ.get(k)]
    if faltan:
        raise SystemExit(f"Faltan en el archivo .env: {', '.join(faltan)} (mira .env.ejemplo)")
    registrar()
    ajustes = yaml.safe_load((RAIZ / "ajustes.yaml").read_text(encoding="utf-8"))
    serial = ajustes["dispositivo"]
    motor = Motor(guardado(ajustes["mazo"]), serial, piensa=int(ajustes.get("piensa", 0)),
                  cerebro=ajustes.get("cerebro", "kata"), vista=bool(ajustes.get("vista", True)),
                  emotes=bool(ajustes.get("emotes", True)), foto_por_pedido=bool(ajustes.get("foto_por_pedido", False)))
    cliente = crear(int(os.environ["DISCORD_DUENO_ID"]), int(os.environ["DISCORD_SERVIDOR_ID"]), motor, Adb(serial))
    try:
        cliente.run(limpio(os.environ["DISCORD_TOKEN"]))
    except discord.LoginFailure:
        print("Discord no acepta el token.")
        raise SystemExit(TOKEN_MALO) from None
    except discord.Forbidden:
        print("El bot no está en ese servidor: ábrele el enlace de invitación, o revisa el ID del servidor.")
        raise SystemExit(1) from None
    finally:
        motor.apagar()


if __name__ == "__main__":
    main()
