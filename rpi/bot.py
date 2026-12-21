import dotenv
import os
import asyncio
import json
from pathlib import Path
import hashlib

import shared.communication as comms

import wakeonlan
import subprocess

import discord
from discord.ext import commands, tasks

dotenv.load_dotenv(Path(__file__).resolve().parent.parent / ".env")

class myClient(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.all())
        self.serverConnected = False
    
    async def handle_tcp(self, message: str) -> int:
        match message.split("#>")[0]:
            case "online":
                self.serverConnected = True
                print("Server announced online, asking for commands")
                await self.tcp_server.tcp_send("cmdreq", 0)
                return 0
            case "offline":
                self.serverConnected = False
                print("Server announced offline")
                return -1
            case "cmdresp":
                print("Server sent over commands")
                await server_commands(message.split("#>")[1])
                return 0
                
        return 404

    @tasks.loop(seconds=30)
    async def server_ping(self):
        if not self.serverConnected:
            return

        if await self.tcp_server.tcp_send("ping", 10) == 0:
            return

        self.serverConnected = False
        print("No pingback, switching back to rpi")

    @server_ping.before_loop
    async def before_ping(self):
        await self.wait_until_ready()
    
    async def setup_hook(self):
        self.tcp_server = comms.Server(os.getenv("SERVER_IP"), os.getenv("PORT"), self.handle_tcp)
        await self.tcp_server.start_server()
        self.server_ping.start()

        for i in client.guilds:
                client.tree.clear_commands(guild=i)

client = myClient()

nacitavam_emoji = client.get_emoji(1584134284376015011)

# COMMANDS

@client.tree.command(name="start", description="Zapaj serbel")
async def start(interaction : discord.Interaction):
    await interaction.response.defer()
    msg: discord.Message = await interaction.followup.send("<a:nacitavam:1584134284376015011>")

    if client.serverConnected:
        await interaction.followup.send("<a:nacitavam:1584134284376015011> Šerbel aktivovany, prevzdavam mu kontrolu nad tymto rámusom.")
        if await client.tcp_server.tcp_send(f"startcmd#>{msg.channel.id}|{msg.id}") != 0:
                await msg.edit(content="😡 Zas musí byť špeciálny ten kokot nejde no")
        return
    
    await msg.edit(content="<a:nacitavam:1584134284376015011> pindžújem serveru")

    if subprocess.run(["ping","-c","1",os.getenv("SERVER_IP")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        await msg.edit(content="<a:nacitavam:1584134284376015011> servera zaaplikovany, nuži bot nije, okúsim ho..")
        await client.tcp_server.tcp_send("askonline")
        if await wait_for_server(5) != 0:
            await msg.edit(content="😡 Asi sa pokazel skript kontaktujte vila ja na to nervy nemam uš")
            return
        await msg.edit(content="<a:nacitavam:1584134284376015011> Šerbel aktivovany, prevzdavam mu kontrolu nad tymto rámusom.")

    if await client.tcp_server.tcp_send(f"startcmd#>{msg.channel.id}|{msg.id}") != 0:
        await msg.edit(content="😡 Zas musí byť špeciálny ten kokot nejde no")
        


# SERVER PROCESSING

async def wait_for_server(sec) -> int:
    for i in range(sec/5):
        if client.serverConnected:
            return 0
        await asyncio.sleep(5)
    return 1

# COMMAND PROCESSING

async def sync_commands():
    local_data = [
        {
            "name": cmd.name,
            "description": cmd.description,
        }
        for cmd in sorted(client.tree.get_commands(), key=lambda c: c.name)
    ]

    current_hash = hashlib.sha256(
        json.dumps(local_data, sort_keys=True).encode()
    ).hexdigest()

    path = Path(".synced_hash")
    if path.exists() and path.read_text().strip() == current_hash:
        return

    print("Syncing commands")

    await client.tree.sync()
    
    path.write_text(current_hash)

async def server_commands(jstr: str):
    command_list = json.loads(jstr)

    for i in command_list:
        client.tree.add_command(discord.app_commands.Command(name=i["name"], description=i["description"], callback=no_server_response), override=True)

    await sync_commands()

async def no_server_response(interaction: discord.Interaction):
        if not client.serverConnected:
            await interaction.response.send_message("Najprv zapni server s /start aby si mohol pouzit tento komand")

client.run(os.getenv("BOT_TOKEN"))