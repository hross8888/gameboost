import asyncio
import contextlib
from collections.abc import Awaitable, Callable

from loguru import logger


class Task:
    def __init__(self, name: str, func: Callable[[], Awaitable[None]]) -> None:
        self.name = name
        self.func = func
        self.task = asyncio.create_task(self._run())

    async def _run(self) -> None:
        try:
            await self.func()
        except asyncio.CancelledError:
            logger.info(f"[{self.name}] Cancelled")
        except Exception:
            logger.exception(f"[{self.name}] Упал")

    def failed(self) -> bool:
        return self.task.done() and self.task.exception() is not None

    async def a_cancel(self) -> None:
        if not self.task.done():
            self.task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self.task


class TaskManager:
    def __init__(self) -> None:
        self._task_funcs: dict[str, Callable[[], Awaitable[None]]] = {}
        self._tasks: dict[str, Task] = {}
        self._stop = asyncio.Event()
        self._runner_task: asyncio.Task | None = None

    def register(self, name: str, func: Callable[[], Awaitable[None]]) -> None:
        logger.debug(f"[TaskManager] регистрируем задачу {name}")
        self._task_funcs[name] = func

    async def _runner(self) -> None:
        while not self._stop.is_set():
            for name, func in self._task_funcs.items():
                task = self._tasks.get(name)
                if task is None or task.task.done():
                    if task and task.failed():
                        logger.warning(f"[TaskManager] Перезапуск задачи {name}")
                    self._tasks[name] = Task(name, func)
            await asyncio.sleep(1)

    async def start(self) -> None:
        self._runner_task = asyncio.create_task(self._runner())

    async def aclose(self) -> None:
        self._stop.set()

        if self._runner_task:
            self._runner_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._runner_task

        await asyncio.gather(
            *(task.a_cancel() for task in self._tasks.values()),
            return_exceptions=True,
        )