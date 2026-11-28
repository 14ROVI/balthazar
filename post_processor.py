from db import Database
from ai_engine import GeminiAnalyst
from domain.post import Post
from alert import AlertSender
import asyncio

from heuristics import should_process_post

# How many LLM triage calls can run at once.
TRIAGE_WORKERS = 8
# Posts that passed the heuristics and are waiting for the LLM. When full,
# new candidates are dropped so a burst can't grow memory without limit.
MAX_PENDING_TRIAGE = 500


class PostProcessor:
    def __init__(self, analyst: GeminiAnalyst, queue: asyncio.Queue[Post]) -> None:
        self.analyst = analyst
        self.queue = queue
        self.alerter = AlertSender()
        self.candidates: asyncio.Queue[Post] = asyncio.Queue(maxsize=MAX_PENDING_TRIAGE)

    async def process_queue(self):
        async with asyncio.TaskGroup() as tg:
            for _ in range(TRIAGE_WORKERS):
                tg.create_task(self._triage_worker())
            tg.create_task(self._filter_loop())

    async def _filter_loop(self):
        # Heuristics are cheap, so one loop keeps up with the firehose.
        while True:
            post = await self.queue.get()
            if not should_process_post(post):
                continue
            try:
                self.candidates.put_nowait(post)
            except asyncio.QueueFull:
                print(f"[Processor] Triage backlog full, dropping: {post.url}")

    async def _triage_worker(self):
        while True:
            post = await self.candidates.get()
            try:
                if await self.analyst.should_notify_about_post(post):
                    await self.alerter.send_alert(post)
            except Exception as e:
                print(f"[Processor] Error handling {post.url}: {e}")
