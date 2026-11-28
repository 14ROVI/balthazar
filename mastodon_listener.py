from mastodon import Mastodon, StreamListener

import asyncio
from domain.post import Post
from html_to_markdown import convert
from bs4 import BeautifulSoup
from env import MASTODON_ACCESS_TOKEN


class MastodonClient:
    def __init__(self, queue: asyncio.Queue[Post]) -> None:
        self.queue = queue
        self.client = Mastodon(
            access_token=MASTODON_ACCESS_TOKEN,
            api_base_url="https://mastodon.social"
        )
        
    async def listen(self):
        # Mastodon.py streams on its own background thread, so the listener
        # needs this event loop to hand posts back to the asyncio queue safely.
        listener = MastodonListener(self.queue, asyncio.get_running_loop())
        # The initial connect is blocking, so run it off the event loop.
        self.stream = await asyncio.to_thread(
            self.client.stream_public,
            listener,
            run_async=True,
            reconnect_async=True
        )


class MastodonListener(StreamListener):
    def __init__(self, queue: asyncio.Queue[Post], loop: asyncio.AbstractEventLoop) -> None:
        super().__init__()
        self.queue = queue
        self.loop = loop
        
    def on_update(self, status):
        content = status["content"]
        
        external_links = []
        soup = BeautifulSoup(content, "html.parser")
        for a in soup.find_all("a", href=True):
            classes = a.get("class") or []
            if "mention" not in classes and "hashtag" not in classes:
                link = a["href"]
                if link not in external_links:
                    external_links.append(link)
            
        post = Post(
            status.uri,
            status["account"]["acct"],
            convert(content),
            external_links
        )

        # asyncio.Queue isn't thread-safe; schedule the put on the loop's thread.
        self.loop.call_soon_threadsafe(self.queue.put_nowait, post)


async def main():
    queue = asyncio.Queue()
    client = MastodonClient(queue)
    await client.listen()
    while True:
        post = await queue.get()
        print(post.url)

if __name__ == "__main__":
    asyncio.run(main())