import os
import discord
from discord.ext import commands
from discord import app_commands
from flask import Flask
from threading import Thread

# --- ID CONFIGURATI ---
WELCOME_CHANNEL_ID = 1575931261497774082
AUTO_ROLE_ID = 1577353497027022858

# --- KEEP ALIVE (PER RENDER) ---
app = Flask('')

@app.route('/')
def home():
    return "Nexora Bot is online!"

def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()

# --- CONFIGURAZIONE BOT NEXORA ---
class NexoraBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        self.add_view(TicketView())
        self.add_view(CloseTicketView())
        await self.tree.sync()
        print(f"Comandi slash sincronizzati per {self.user}")

bot = NexoraBot()

# --- SISTEMA TICKET ---
class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Chiudi Ticket", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="nexora_close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Chiusura del ticket in corso...", ephemeral=True)
        await interaction.channel.delete()

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Apri Ticket", style=discord.ButtonStyle.primary, emoji="📩", custom_id="nexora_open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        channel = await guild.create_text_channel(name=f"ticket-{interaction.user.name}", overwrites=overwrites)
        
        embed = discord.Embed(
            title="Nexora Supporto",
            description=f"Ciao {interaction.user.mention}, lo staff ti risponderà al più presto.\nDescrivi qui il tuo problema.",
            color=discord.Color.blue()
        )
        await channel.send(embed=embed, view=CloseTicketView())
        await interaction.response.send_message(f"Ticket creato: {channel.mention}", ephemeral=True)

# --- EVENTI ---
@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game(name="Nexora | /help"))
    print(f"Nexora connesso come {bot.user}")

@bot.event
async def on_member_join(member):
    # 1. Assegna il ruolo automatico @User
    role = member.guild.get_role(AUTO_ROLE_ID)
    if role:
        try:
            await member.add_roles(role)
        except discord.Forbidden:
            print("Errore permessi: sposta il ruolo di Nexora sopra il ruolo @User nelle impostazioni del server!")

    # 2. Invia il messaggio di benvenuto nel canale specificato
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title=f"👋 Benvenuto su {member.guild.name}!",
            description=f"Ciao {member.mention}, benvenuto nel server!\nSei il membro **#{member.guild.member_count}**.",
            color=discord.Color.from_rgb(88, 101, 242)
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text="Powered by Nexora")
        await channel.send(content=f"{member.mention}", embed=embed)

# --- COMANDI PREFISSO (!) ---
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

@bot.tree.command(name="ticket-panel", description="Invia il pannello per aprire i ticket")
@app_commands.checks.has_permissions(administrator=True)
async def ticket_panel(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🎫 Centro Supporto Nexora",
        description="Hai bisogno di aiuto o vuoi fare un acquisto?\nClicca il pulsante qui sotto per aprire un ticket privato con lo staff.",
        color=discord.Color.blue()
    )
    embed.set_footer(text="Nexora System")
    await interaction.channel.send(embed=embed, view=TicketView())
    await interaction.response.send_message("Pannello ticket inviato!", ephemeral=True)

@bot.tree.command(name="clear", description="Elimina un numero specificato di messaggi")
@app_commands.checks.has_permissions(manage_messages=True)
async def clear(interaction: discord.Interaction, quantita: int):
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=quantita)
    await interaction.followup.send(f"🧹 Eliminati **{len(deleted)}** messaggi.")

# --- AVVIO ---
if __name__ == "__main__":
    keep_alive()
    TOKEN = os.environ.get("TOKEN")
    if not TOKEN:
        print("ERRORE: Variabile d'ambiente TOKEN non trovata!")
    else:
        bot.run(TOKEN)
