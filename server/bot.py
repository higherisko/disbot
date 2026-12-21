import dotenv
import os
import asyncio
import json
from pathlib import Path

import shared.communication as comms

import discord
from discord.ext import commands, tasks

dotenv.load_dotenv(Path(__file__).resolve().parent.parent / ".env")

class myClient(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.all())
        self.serverConnected = False
    
    async def handle_tcp(self, message: str) -> int:
        match message.split("#>")[0]:
            case "ping":
                return 0
            case "askonline":
                print("RPI asked if online")
                await self.tcp_server.tcp_send("online")
                return 0
            case "cmdreq":
                print("RPI asked for commands")
                cmd_data = [
                    {
                        "name": cmd.name,
                        "description": cmd.description,
                    }
                    for cmd in self.tree.get_commands()
                ]
                await self.tcp_server.tcp_send(f"cmdresp#>{json.dumps(cmd_data)}\n", 0)
                return 0
            case "startcmd":
                print("RPI handed over the start command")
                try:
                    content = message.split("#>")[1].split("|")
                    msg = await client.get_channel(int(content[0])).fetch_message(int(content[1]))
                    asyncio.create_task(start(msg))
                except Exception:
                    return 1
                return 0
        return 404
    
    async def setup_hook(self):
        self.tcp_server = comms.Server(os.getenv("RPI_IP"), os.getenv("PORT"), self.handle_tcp)
        await self.tcp_server.start_server()
        await self.tcp_server.tcp_send("online")

    async def close(self):
        await self.tcp_server.tcp_send("offline", 0)
        await super().close()

client = myClient()

@client.tree.command(name="ping", description="skus ci ide serbel")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("pong")

# COMMAND PROCESSING

async def start(msg: discord.Message):
    await msg.edit(content="<a:nacitavam:1584134284376015011> Ahoj, ja som šerbel, už to mám pod kontrolou JA")

client.run(os.getenv("BOT_TOKEN"))