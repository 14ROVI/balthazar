from db import Database
from ai_engine import GeminiAnalyst
from domain.post import Post
from alert import AlertSender
import asyncio

from heuristics import should_process_post


class PostProcessor:
    def __init__(self, analyst: GeminiAnalyst, queue: asyncio.Queue[Post]) -> None:
        self.analyst = analyst
        self.queue = queue
        self.alerter = AlertSender()
        
    async def process_queue(self):
        while post := await self.queue.get():
            if should_process_post(post):
                if await self.analyst.should_notify_about_post(post):
                    await self.alerter.send_alert(post)
