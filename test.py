import discord
import json
import os
import socket
import struct
from discord.ext import commands, tasks
from datetime import datetime
import pytz

# ================= CONFIG LOAD =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(BASE_DIR, "config.json")

with open(config_path) as f:
    config = json.load(f)

TOKEN = config["token"]
DISPLAY_DOMAIN = config["display_domain"]
HOST = config["status_host"]
PORT = config["status_port"]
CHANNEL_ID = config["channel_id"]
LOGO_URL = config["logo_url"]
GIF_URL = config["gif_url"]

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

message_id = None
current_players = []

# ================= VARINT =================
def varint(value):
    out = b""
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out += struct.pack("B", byte | 0x80)
        else:
            out += struct.pack("B", byte)
            break
    return out

# ================= HANDSHAKE PING =================
def ping_server(host, port):
    with socket.create_connection((host, port), timeout=5) as sock:

        protocol_version = 762
        server_address = host.encode()

        # Handshake
        data = (
            varint(protocol_version) +
            varint(len(server_address)) + server_address +
            struct.pack(">H", port) +
            varint(1)
        )

        packet = varint(len(data) + 1) + b"\x00" + data
        sock.sendall(packet)

        # Status request
        sock.sendall(b"\x01\x00")

        def read_varint():
            number = 0
            for i in range(5):
                byte = sock.recv(1)
                if not byte:
                    raise Exception("No response")
                byte = ord(byte)
                number |= (byte & 0x7F) << (7 * i)
                if not byte & 0x80:
                    break
            return number

        read_varint()
        read_varint()
        string_length = read_varint()

        data = b""
        while len(data) < string_length:
            chunk = sock.recv(string_length - len(data))
            if not chunk:
                raise Exception("Connection closed early")
            data += chunk

        return json.loads(data.decode("utf-8"))

# ================= BUTTON =================
class PlayerButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="View Players List",
        style=discord.ButtonStyle.primary,
        custom_id="persistent_players_button"
    )
    async def show_players(self, interaction: discord.Interaction, button: discord.ui.Button):

        await interaction.response.defer(ephemeral=True)

        if not current_players:
            await interaction.followup.send(
                "⚠ No players online.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title="👥 Online Players",
            description="\n".join(current_players),
            color=0x5865f2
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

# ================= READY =================
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

    bot.add_view(PlayerButton())

    if not update_status.is_running():
        update_status.start()

# ================= STATUS LOOP =================
@tasks.loop(seconds=20)
async def update_status():
    global message_id, current_players

    try:
        channel = bot.get_channel(CHANNEL_ID) or await bot.fetch_channel(CHANNEL_ID)
    except:
        return

    try:
        data = ping_server(HOST, PORT)

        players_online = data["players"]["online"]
        max_players = data["players"]["max"]

        if "sample" in data["players"]:
            current_players = [p["name"] for p in data["players"]["sample"]]
        else:
            current_players = []

        # ===== MOTD CHECK FOR MAINTENANCE =====
        motd = ""

        if "description" in data:
            if isinstance(data["description"], dict):
                motd = data["description"].get("text", "").lower()
            else:
                motd = str(data["description"]).lower()

        maintenance = "maintenance" in motd or "whitelist" in motd

        # ===== EMBED =====
        if maintenance:
            embed = discord.Embed(
                title="🟡 Maintenance Mode",
                color=0xffcc00
            )
        else:
            embed = discord.Embed(
                title="🟢 Server Online",
                color=0x43b581
            )

        embed.add_field(
            name="Server Info",
            value=f"**Address:** {DISPLAY_DOMAIN}\n"
                  f"**Players:** {players_online}/{max_players}",
            inline=False
        )

    except Exception as e:
        print("Ping error:", e)

        embed = discord.Embed(
            title="🔴 Server Offline",
            description="Server unreachable",
            color=0xff0000
        )

        current_players = []

    embed.set_thumbnail(url=LOGO_URL)
    embed.set_image(url=GIF_URL)

    ist = pytz.timezone("Asia/Kolkata")

    embed.set_footer(
        text=f"Last updated: {datetime.now(ist).strftime('%H:%M:%S')} IST"
    )

    try:
        if message_id is None:
            msg = await channel.send(embed=embed, view=PlayerButton())
            message_id = msg.id
        else:
            msg = await channel.fetch_message(message_id)
            await msg.edit(embed=embed, view=PlayerButton())
    except:
        message_id = None

bot.run(TOKEN)

