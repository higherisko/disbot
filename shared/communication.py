import asyncio

class Server():
    def __init__(self, ip, port, tcp_handler):
        self.tcp_handler = tcp_handler #a function that handles tcp
        self.ip = ip
        self.port = port

    async def start_server(self):
        self.tcp_server = await asyncio.start_server(self.tcp_receive, "0.0.0.0", self.port)

    async def tcp_send(self, message: str, count=3) -> int:
        # returns an int whether the server responded or not
        # 0=success, -1=timeout (either connection or response), -2=error, any other comes from the server
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(self.ip, self.port), 5)

            writer.write((message + "\n").encode())
            await writer.drain()

            reply = ""

            if count == 0: return 0 # doesnt wait for response
            while not reply.split("&&")[0].split("#>")[0]==message.split("#>")[0]:
                data = await asyncio.wait_for(reader.read(1024), count)
                reply = data.decode().strip()
                count -= 1

            return int(reply.split("&&")[1])
        except asyncio.TimeoutError:
            print("Timeout")
            return -1
        except Exception as e:
            print(e)
            return -2

    async def tcp_receive(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        data = await reader.read(1024)
        message = data.decode().strip()

        handle = await self.tcp_handler(message)
        if len(message.split("&&")) == 1:
            writer.write(f"{message.split("#>")[0]}&&{handle}\n".encode()) # sends back message with return code
        if handle != -1:
            await writer.drain()
        writer.close()
        await writer.wait_closed()