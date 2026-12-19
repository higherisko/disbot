import dotenv
import os
import asyncio
from pathlib import Path

import shared.communication as comms

import wakeonlan

import discord
from discord.ext import commands, tasks

dotenv.load_dotenv(Path(__file__).resolve().parent.parent / ".env")

class myClient(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.all())
        self.serverConnected = False
    
    async def handle_tcp(self, message: str) -> int:
        match message:
            case "online":
                self.serverConnected = True
                print("Server announced online, switching to server")
                return 0
            case "offline":
                self.serverConnected = False
                print("Server announced offline, switching to rpi")
                return 0
        return 404

    @tasks.loop(seconds=30)
    async def server_ping(self):
        if not self.serverConnected:
            return

        print("Pinging")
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
        await self.tree.sync()
        self.server_ping.start()

client = myClient()

async def wait_for_server() -> int:
    for i in range(10):
        if client.serverConnected:
            return 0
        await asyncio.sleep(10)
    return 1

async def startServer(mc: bool) -> int:
    if not client.serverConnected:
        wakeonlan.wake(os.getenv("SERVER_MAC"))
        if await wait_for_server() == 1:
            return 111

    if mc:
        return await client.tcp_send("startmc")

    return 0

@client.tree.command(name="start", description="Zapaj serbel")
async def start(interaction : discord.Interaction):
    await interaction.response.defer(ephemeral=False)

    res = await startServer(True)
    if res == 0:
        interaction.response.send_message("uspech")
    else:
        interaction.response.send_message("hiba")
    
client.run(os.getenv("BOT_TOKEN"))