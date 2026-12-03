from collections import defaultdict
from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections per ride room and public bus feed room."""

    def __init__(self):
        self.ride_rooms: dict[int, list[WebSocket]] = defaultdict(list)
        self.bus_watchers: list[WebSocket] = []

    async def connect_ride(self, ride_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.ride_rooms[ride_id].append(websocket)

    def disconnect_ride(self, ride_id: int, websocket: WebSocket) -> None:
        if websocket in self.ride_rooms[ride_id]:
            self.ride_rooms[ride_id].remove(websocket)

    async def broadcast_ride_update(self, ride_id: int, payload: dict) -> None:
        dead: list[WebSocket] = []
        for ws in self.ride_rooms[ride_id]:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_ride(ride_id, ws)

    async def connect_buses(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.bus_watchers.append(websocket)

    def disconnect_buses(self, websocket: WebSocket) -> None:
        if websocket in self.bus_watchers:
            self.bus_watchers.remove(websocket)

    async def broadcast_bus_updates(self, payload: dict) -> None:
        dead: list[WebSocket] = []
        for ws in self.bus_watchers:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_buses(ws)


ws_manager = ConnectionManager()
