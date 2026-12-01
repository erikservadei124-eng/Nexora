import os
import threading
import discord
from discord import app_commands
from discord.ext import commands
from flask import Flask

# --- ID CONFIGURATI ---
WELCOME_CHANNEL_ID = 1575931261497774082
AUTO_ROLE_ID = 1577353497027022858

# --- KEEP ALIVE (PER RENDER) ---
web_app = Flask(__name__)

@web_app.route("/")
def home():
    return "Nexora Bot is online!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    web_app.run(host="0.0.0.0", port=port)

def keep_alive():
    t = threading.Thread(target=run_web, daemon=True)
    t.start()

# --- CONFIGURAZIONE BOT NEXORA ---
class NexoraBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        self.add_view(PanelView())
        self.add_view(CloseTicketView())
        await self.tree.sync()
        print(f"Comandi slash sincronizzati per {self.user}")

bot = NexoraBot()

# --- FUNZIONE CREAZIONE TICKET ---
async def crea_ticket(interaction: discord.Interaction, tipo: str, prefisso: str, colore: discord.Color):
    guild = interaction.guild
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True),
    }

    nome_canale = f"{prefisso}-{interaction.user.name}".lower()
    channel = await guild.create_text_channel(name=nome_canale, overwrites=overwrites)

    embed = discord.Embed(
        title=f"Nexora - {tipo}",
        description=f"Ciao {interaction.user.mention}, hai aperto un ticket per **{tipo}**.\nScrivi qui i dettagli, lo staff ti risponderà al più presto.",
        color=colore,
    )
    embed.set_footer(text="Nexora Support System")
    await channel.send(content=f"{interaction.user.mention}", embed=embed, view=CloseTicketView())
    await interaction.response.send_message(f"Ticket **{tipo}** creato: {channel.mention}", ephemeral=True)

# --- SISTEMA TICKET ---
class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Chiudi Ticket", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="nexora_close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Chiusura del ticket in corso...", ephemeral=True)
        await interaction.channel.delete()

class PanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Support", style=discord.ButtonStyle.primary, emoji="🛠️", custom_id="nexora_ticket_support")
    async def support_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await crea_ticket(interaction, tipo="Support", prefisso="support", colore=discord.Color.blue())

    @discord.ui.button(label="Refund Request", style=discord.ButtonStyle.secondary, emoji="💸", custom_id="nexora_ticket_refund")
    async def refund_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await crea_ticket(interaction, tipo="Refund Request", prefisso="refund", colore=discord.Color.gold())

# --- EVENTI ---
@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game(name="Nexora | !panel"))
    print(f"Nexora connesso come {bot.user}")

@bot.event
async def on_member_join(member):
    role = member.guild.get_role(AUTO_ROLE_ID)
    if role:
        try:
            await member.add_roles(role)
        except discord.Forbidden:
            print("Errore permessi: sposta il ruolo di Nexora sopra il ruolo @User nelle impostazioni del server!")

    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title=f"👋 Benvenuto su {member.guild.name}!",
            description=f"Ciao {member.mention}, benvenuto nel server!\nSei il membro **#{member.guild.member_count}**.",
            color=discord.Color.from_rgb(88, 101, 242),
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text="Powered by Nexora")
        await channel.send(content=f"{member.mention}", embed=embed)

# --- COMANDI PREFISSO (!) ---
@bot.command(name="panel")
@commands.has_permissions(administrator=True)
async def panel(ctx):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass

    embed = discord.Embed(
        title="🎫 Nexora Ticket Panel",
        description="Seleziona una categoria qui sotto per aprire un ticket:\n\n• **Support**: assistenza generale, domande o problemi\n• **Refund Request**: richieste di rimborso o ordini",
        color=discord.Color.from_rgb(88, 101, 242),
    )
    embed.set_footer(text="Nexora System")
    await ctx.send(embed=embed, view=PanelView())

@bot.command(name="say")
@commands.has_permissions(administrator=True)
async def say(ctx, *, messaggio: str):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass
    await ctx.send(messaggio)

# --- COMANDI SLASH ---
@bot.tree.command(name="ping", description="Controlla la latenza di Nexora")
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f"🏓 Pong! Latenza: **{latency}ms**", ephemeral=True)

@bot.tree.command(name="clear", description="Elimina un numero specificato di messaggi")
@app_commands.checks.has_permissions(manage_messages=True)
async def clear(interaction: discord.Interaction, quantita: int):
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=quantita)
    await interaction.followup.send(f"🧹 Eliminati **{len(deleted)}** messaggi.")

# --- AVVIO ---
if __name__ == "__main__":
    keep_alive()
    token = os.environ.get("TOKEN")
    if not token:
        print("ERRORE: Variabile d'ambiente TOKEN non trovata!")
    else:
        bot.run(token.strip())
