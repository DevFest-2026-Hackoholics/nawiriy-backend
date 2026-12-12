"""Gestor de conexiones WebSocket para notificar lecturas nuevas en tiempo real.

Cada docente/panel web se conecta a un canal identificado por (aula_id, alias)
y recibe automáticamente el historial inicial al conectarse, más un evento
"nueva_lectura" cada vez que el backend guarda un nuevo registro para ese
estudiante. Pensado para un solo proceso (sin Redis ni colas externas),
suficiente para el alcance del hackathon.
"""
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self._conexiones: dict[tuple[str, str], list[WebSocket]] = defaultdict(list)

    async def conectar(self, aula_id: str, alias: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._conexiones[(aula_id, alias)].append(websocket)

    def desconectar(self, aula_id: str, alias: str, websocket: WebSocket) -> None:
        clave = (aula_id, alias)
        conexiones = self._conexiones.get(clave)
        if conexiones and websocket in conexiones:
            conexiones.remove(websocket)
            if not conexiones:
                del self._conexiones[clave]

    async def emitir(self, aula_id: str, alias: str, payload: dict) -> None:
        clave = (aula_id, alias)
        conexiones = list(self._conexiones.get(clave, []))
        muertas = []
        for ws in conexiones:
            try:
                await ws.send_json(payload)
            except Exception:
                muertas.append(ws)
        for ws in muertas:
            self.desconectar(aula_id, alias, ws)


manager = ConnectionManager()
