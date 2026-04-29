import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import random
import os
from supabase import create_client, Client
from dotenv import load_dotenv
from flask import Flask
from threading import Thread

# --- CONFIGURACIÓN DE RENDER (KEEP-ALIVE) ---
app = Flask('')

@app.route('/')
def home():
    return "Bot de Actividades Online ✅"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()

# --- CONFIGURACIÓN DEL BOT Y SUPABASE ---
load_dotenv()
url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True  # Necesario para leer comandos
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # Sincroniza los comandos de barra (Slash Commands)
        await self.tree.sync()
        print(f"Comandos sincronizados para {self.user}")

bot = MyBot()

# --- COMANDOS DE DISCORD ---

@bot.tree.command(name="agregar", description="Añade una actividad para los días libres")
@app_commands.describe(categoria="Ver, Jugar u Otros", actividad="Nombre de la actividad")
async def agregar(interaction: discord.Interaction, categoria: str, actividad: str):
    cat = categoria.lower()
    if cat not in ["ver", "jugar", "otros"]:
        await interaction.response.send_message("❌ Categoría inválida. Usa: **Ver**, **Jugar** u **Otros**.", ephemeral=True)
        return

    try:
        data = {"actividad": actividad, "categoria": cat, "usuario": interaction.user.name}
        supabase.table("actividades").insert(data).execute()
        await interaction.response.send_message(f"✅ Se añadió: **{actividad}** en la categoría `{cat.upper()}`")
    except Exception as e:
        await interaction.response.send_message(f"❌ Error al guardar en base de datos: {e}")

@bot.tree.command(name="lista", description="Muestra qué actividades hay guardadas")
async def lista(interaction: discord.Interaction):
    res = supabase.table("actividades").select("*").execute()
    items = res.data
    
    if not items:
        await interaction.response.send_message("La lista está vacía. ¡Agreguen algo con `/agregar`!")
        return

    msg = "**📋 Lista de Actividades:**\n"
    for i in items:
        emoji = "📺" if i['categoria'] == "ver" else "🎮" if i['categoria'] == "jugar" else "🌟"
        msg += f"• {emoji} **{i['actividad']}** (ID: {i['id']})\n"
    
    await interaction.response.send_message(msg)

@bot.tree.command(name="borrar", description="Elimina una actividad usando su ID")
async def borrar(interaction: discord.Interaction, id: int):
    try:
        supabase.table("actividades").delete().eq("id", id).execute()
        await interaction.response.send_message(f"🗑️ Actividad con ID `{id}` eliminada.")
    except Exception as e:
        await interaction.response.send_message(f"❌ No se pudo borrar: {e}")

@bot.tree.command(name="ruleta", description="Deja que el azar decida qué harán")
async def ruleta(interaction: discord.Interaction):
    res = supabase.table("actividades").select("*").execute()
    items = res.data

    if not items:
        await interaction.response.send_message("No hay nada en la lista para girar la ruleta.")
        return

    # Mensaje inicial
    await interaction.response.send_message("🎡 Preparando la ruleta...")
    msg = await interaction.original_response()

    # Efecto de giro
    frames = ["🌀 Girando...", "🎲 Casi...", "🌀 Seleccionando...", "✨ ¡Ya casi!"]
    for _ in range(2):
        for frame in frames:
            await msg.edit(content=f"🎡 **{frame}**")
            await asyncio.sleep(0.4)

    elegido = random.choice(items)
    emoji = "📺" if elegido['categoria'] == "ver" else "🎮" if elegido['categoria'] == "jugar" else "🌟"
    
    await msg.edit(content=f"🎉 **¡Ha salido!**\n\n> {emoji} **{elegido['actividad']}**\nCategoría: `{elegido['categoria'].upper()}`")

# --- LANZAMIENTO ---
if __name__ == "__main__":
    keep_alive()  # Inicia el servidor falso para Render
    token = os.environ.get("DISCORD_TOKEN")
    if token:
        bot.run(token)
    else:
        print("ERROR: No se encontró el DISCORD_TOKEN en las variables de entorno.")