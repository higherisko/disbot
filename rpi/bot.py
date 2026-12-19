import dotenv
import os
import asyncio

import wakeonlan

import discord
from discord.ext import commands, tasks

dotenv.load_dotenv()

class myClient(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.all())
        self.serverConnected = False

    # returns an int whether the server responded or not
    # 0=success, -1=timeout (either connection or response), -2=error, any other comes from the server
    async def tcp_send(self, message: str, count=3) -> int:
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(os.getenv("SERVER_IP"), os.getenv("SERVER_PORT")), 5)

            writer.write((message + "\n").encode())
            await writer.drain()

            reply = ""

            if count == 0: return 0 # doesnt wait for response
            while not reply.split("&&")[0]==message:
                data = await asyncio.wait_for(reader.read(1024), count)
                reply = data.decode().strip()
                count -= 1

            return reply.split("&&")[1]
        except asyncio.TimeoutError:
            return -1
        except Exception as e:
            print(e)
            return -2


    async def handle_tcp(self, message: str) -> int:
        if message == "online":
            self.serverConnected = True
            print("Server announced online, switching to server")
            return 0
        elif message == "offline":
            self.serverConnected = False
            print("Server announced offline, switching to rpi")
            return 0
        return 404

    async def tcp_receive(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        data = await reader.read(1024)
        message = data.decode().strip()

        if len(message.split("&&")) == 1:
            writer.write(f"{message}&&{await self.handle_tcp(message)}\n".encode()) # sends back message with return code
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    @tasks.loop(seconds=30)
    async def server_ping(self):
        if not self.serverConnected:
            return

        print("Pinging")
        if await self.tcp_send("ping", 10)==0:
            return

        self.serverConnected = False
        print("No pingback, switching back to rpi")

    @server_ping.before_loop
    async def before_ping(self):
        await self.wait_until_ready()
    
    async def setup_hook(self):
        self.tcp_server = await asyncio.start_server(self.tcp_receive, "0.0.0.0", os.getenv("SERVER_PORT"))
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