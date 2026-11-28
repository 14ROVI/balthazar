from domain.post import Post
from typing import List

import asyncio
import orjson
import websockets

BLUESKY_WEBSOCKET = "wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post"

def extract_links(data) -> List[str]:
    links = []
    
    try:
        facets = data["commit"]["record"]["facets"]
    except:
        return []
    
    for facet in facets:
        for feature in facet["features"]:
            if feature["$type"] == "app.bsky.richtext.facet#link":
                links.append(feature["uri"])
                
    return links

class BlueskyClient:
    def __init__(self, queue: asyncio.Queue[Post]) -> None:
        self.queue = queue
        
    async def listen(self):
        # websockets.connect used as an async iterator reconnects with
        # exponential backoff whenever the connection drops.
        async for websocket in websockets.connect(BLUESKY_WEBSOCKET):
            try:
                async for message in websocket:
                    post = self._to_post(message)
                    if post is not None:
                        await self.queue.put(post)
            except websockets.ConnectionClosed as e:
                print(f"[Bluesky] Connection closed ({e}), reconnecting...")

    def _to_post(self, message: str | bytes) -> Post | None:
        try:
            data = orjson.loads(message)
            commit = data["commit"]
            if commit["operation"] != "create":
                return None
            if "reply" in commit["record"]:
                return None

            did = data["did"]
            return Post(
                f"https://bsky.app/profile/{did}/post/{commit['rkey']}",
                did,
                commit["record"]["text"],
                extract_links(data)
            )
        except (orjson.JSONDecodeError, KeyError, TypeError):
            return None


async def main():
    queue = asyncio.Queue()
    bluesky = BlueskyClient(queue)
    await bluesky.listen()

if __name__ == "__main__":
    asyncio.run(main())
