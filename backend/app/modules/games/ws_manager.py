"""Менеджер WebSocket-кімнат, пер-кімнатних блокувань і фонових таймерів."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder


class RoomConnectionManager:
    """Керує активними WebSocket-підключеннями, блокуваннями та таймерами кімнат."""

    def __init__(self) -> None:
        self._rooms: dict[UUID, dict[UUID, set[WebSocket]]] = defaultdict(
            lambda: defaultdict(set)
        )
        self._room_locks: dict[UUID, asyncio.Lock] = {}
        self._timer_tasks: dict[UUID, asyncio.Task[None]] = {}

    def get_room_lock(self, game_id: UUID) -> asyncio.Lock:
        """Повертає або створює asyncio.Lock для синхронізації дій у кімнаті."""
        lock = self._room_locks.get(game_id)
        if lock is None:
            lock = asyncio.Lock()
            self._room_locks[game_id] = lock
        return lock

    async def connect(self, game_id: UUID, user_id: UUID, websocket: WebSocket) -> None:
        """Реєструє вже прийняте WebSocket-з'єднання користувача в кімнаті."""
        self._rooms[game_id][user_id].add(websocket)

    def disconnect(self, game_id: UUID, user_id: UUID, websocket: WebSocket) -> bool:
        """Видаляє WebSocket-з'єднання з кімнати.

        Повертає True, якщо у користувача більше не залишилося активних сокетів у кімнаті.
        """
        room = self._rooms.get(game_id)
        if room is None:
            return True

        user_sockets = room.get(user_id)
        if user_sockets is not None:
            user_sockets.discard(websocket)
            if not user_sockets:
                del room[user_id]

        if not room:
            del self._rooms[game_id]
            return True

        return user_id not in room

    def is_user_connected(self, game_id: UUID, user_id: UUID | None) -> bool:
        """Перевіряє, чи має користувач хоча б одне активне з'єднання в кімнаті."""
        if user_id is None:
            return False
        room = self._rooms.get(game_id)
        if room is None:
            return False
        return bool(room.get(user_id))

    def get_connected_players(
        self,
        game_id: UUID,
        white_player_id: UUID | None,
        black_player_id: UUID | None,
    ) -> dict[str, bool]:
        """Повертає статус онлайн-присутності обох гравців у кімнаті."""
        return {
            "white": self.is_user_connected(game_id, white_player_id),
            "black": self.is_user_connected(game_id, black_player_id),
        }

    async def send_personal(self, websocket: WebSocket, payload: dict[str, Any]) -> None:
        """Надсилає JSON-повідомлення конкретному WebSocket-клієнту."""
        encoded = jsonable_encoder(payload)
        await websocket.send_json(encoded)

    async def broadcast(
        self,
        game_id: UUID,
        payload: dict[str, Any],
        *,
        exclude_user_id: UUID | None = None,
    ) -> None:
        """Розсилає JSON-подію всім підключеним учасникам кімнати."""
        room = self._rooms.get(game_id)
        if not room:
            return

        encoded = jsonable_encoder(payload)
        targets: list[tuple[UUID, WebSocket]] = []
        for uid, sockets in list(room.items()):
            if exclude_user_id is not None and uid == exclude_user_id:
                continue
            for ws in list(sockets):
                targets.append((uid, ws))

        for uid, ws in targets:
            try:
                await ws.send_json(encoded)
            except Exception:
                # Видаляємо зіпсоване з'єднання, не перериваючи доставку іншим клієнтам
                self.disconnect(game_id, uid, ws)

    def schedule_timeout(
        self,
        game_id: UUID,
        delay_ms: int,
        on_timeout: Callable[[UUID], Awaitable[None]],
    ) -> None:
        """Планує фонове спрацювання таймера кімнати через delay_ms мілісекунд."""
        self.cancel_timeout(game_id)
        delay_seconds = max(0.0, delay_ms / 1000.0)

        async def _timer_runner() -> None:
            try:
                await asyncio.sleep(delay_seconds)
                await on_timeout(game_id)
            except asyncio.CancelledError:
                return

        task = asyncio.create_task(_timer_runner())
        self._timer_tasks[game_id] = task

        def _cleanup(done_task: asyncio.Task[None]) -> None:
            if self._timer_tasks.get(game_id) is done_task:
                self._timer_tasks.pop(game_id, None)

        task.add_done_callback(_cleanup)

    def cancel_timeout(self, game_id: UUID) -> None:
        """Скасовує заплановану фонову задачу таймера для вказаної кімнати."""
        task = self._timer_tasks.pop(game_id, None)
        if task is not None and not task.done():
            task.cancel()

    async def shutdown(self) -> None:
        """Скасовує всі активні фонові таймери та очищує стан менеджера."""
        tasks = list(self._timer_tasks.values())
        self._timer_tasks.clear()
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._rooms.clear()
        self._room_locks.clear()


# Спільний екземпляр менеджера WebSocket-кімнат для застосунку
ws_manager = RoomConnectionManager()
