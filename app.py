from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import List

ALLOWED_ORIGINS = {"http://localhost:8000", "http://127.0.0.1:8000"}

app = FastAPI(title="TeenChat")
app.mount("/", StaticFiles(directory="static", html=True), name="static")

class Hub:
    def __init__(self):
        self.online: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        origin = ws.headers.get("origin")
        if origin and origin not in ALLOWED_ORIGINS:
            await ws.close(code=1008)
            return
        await ws.accept()
        self.online.append(ws)
        await self.broadcast({"type": "info", "text": f"+1 юзер. Онлайн: {len(self.online)}"})

    def disconnect(self, ws: WebSocket):
        if ws in self.online:
            self.online.remove(ws)

    async def broadcast(self, data):
        dead = []
        for ws in self.online:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

hub = Hub()

@app.websocket("/ws")
async def ws_chat(ws: WebSocket):
    try:
        await hub.connect(ws)
        while True:
            msg = await ws.receive_text()
            if len(msg) > 2000:
                msg = msg[:2000]
            await hub.broadcast({"type": "msg", "text": msg})
    except WebSocketDisconnect:
        hub.disconnect(ws)
        await hub.broadcast({"type": "info", "text": f"-1 юзер. Онлайн: {len(hub.online)}"})