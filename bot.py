import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import random
import os
from supabase import create_client, Client
from dotenv import load_dotenv

# Configuración inicial
load_dotenv()
url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # Sincroniza los comandos de barra (Slash Commands)
        await self.tree.sync()
        print(f"Comandos sincronizados para {self.user}")

bot = MyBot()

# --- COMANDOS ---

@bot.tree.command(name="agregar", description="Agrega una actividad a la lista")
@app_commands.describe(categoria="Ver, Jugar u Otros", actividad="Nombre de la actividad")
async def agregar(interaction: discord.Interaction, categoria: str, actividad: str):
    cat = categoria.lower()
    if cat not in ["ver", "jugar", "otros"]:
        await interaction.response.send_message("❌ Categoría inválida. Usa: Ver, Jugar u Otros.", ephemeral=True)
        return

    data = {"actividad": actividad, "categoria": cat, "usuario": interaction.user.name}
    supabase.table("actividades").insert(data).execute()
    await interaction.response.send_message(f"✅ Se agregó **{actividad}** a la categoría **{cat}**.")

@bot.tree.command(name="lista", description="Muestra todas las actividades guardadas")
async def lista(interaction: discord.Interaction):
    res = supabase.table("actividades").select("*").execute()
    items = res.data
    
    if not items:
        await interaction.response.send_message("La lista está vacía. ¡Agreguen algo!")
        return

    msg = "**📋 Lista de Actividades:**\n"
    for i in items:
        msg += f"• [{i['categoria'].upper()}] {i['actividad']} (ID: {i['id']})\n"
    
    await interaction.response.send_message(msg)

@bot.tree.command(name="borrar", description="Elimina una actividad por su ID")
async def borrar(interaction: discord.Interaction, id: int):
    supabase.table("actividades").delete().eq("id", id).execute()
    await interaction.response.send_message(f"🗑️ Actividad con ID {id} eliminada.")

@bot.tree.command(name="ruleta", description="Gira la ruleta para decidir qué hacer")
async def ruleta(interaction: discord.Interaction):
    res = supabase.table("actividades").select("*").execute()
    items = res.data

    if not items:
        await interaction.response.send_message("No hay actividades para girar la ruleta.")
        return

    await interaction.response.send_message("🎡 ¡Girando la ruleta!")
    msg = await interaction.original_response()

    # Efecto visual de "giro"
    frames = ["🔍 Seleccionando...", "🎲 ¿Qué será?", "✨ Casi listo...", "🌀 ¡YA CASI!"]
    for _ in range(3):
        for frame in frames:
            await msg.edit(content=f"🎡 **{frame}**")
            await asyncio.sleep(0.4)

    elegido = random.choice(items)
    emoji = "📺" if elegido['categoria'] == "ver" else "🎮" if elegido['categoria'] == "jugar" else "🌟"
    
    await msg.edit(content=f"🎉 **¡Decidido!**\nVamos a: **{elegido['actividad']}** {emoji}\nCategoría: `{elegido['categoria'].upper()}`")

bot.run(os.environ.get("DISCORD_TOKEN"))