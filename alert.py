import aiohttp
import re

from domain.post import Post
from env import WEBHOOK_URL

class AlertSender:
    def __init__(self) -> None:
        self.session = aiohttp.ClientSession()

    async def send_alert(self, post: Post):

        def suppress_urls_in_content(text: str) -> str:
            url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
            return re.sub(url_pattern, r'<\g<0>>', text)

        sanitized_content = suppress_urls_in_content(post.content[:1000])

        content = (
            f"======================================================\n"
            f"**TRIGGERED ALERT!**\n"
            f"======================================================\n"
            f"**Source**: <{post.url}>\n"
            f">>> **Content**: {sanitized_content}"
        )

        try:
            await self.session.post(
                WEBHOOK_URL,
                data={"content": content}
            )
            print(f"Sent alert for post: {post.url}")
        except Exception as e:
            print(f"Error sending alert: {e}")

    async def close(self):
        await self.session.close()