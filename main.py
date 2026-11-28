import asyncio

from rss import RssFetcher
from trance import AntiBot
from ai_engine import GeminiAnalyst
from mastodon_listener import MastodonClient
from bluesky import BlueskyClient
from post_processor import PostProcessor

FETCH_INTERVAL = 5 * 60

async def fetcher_loop(fetcher: RssFetcher):
    while True:
        try:
            await fetcher.fetch_updates()
        except Exception as e:
            print(f"[Fetcher Error]: {e}")    
        await asyncio.sleep(FETCH_INTERVAL)


async def main():
    async with AntiBot() as antibot:
        queue = asyncio.Queue()
        # database = Database()
        analyst = GeminiAnalyst()

        # rss_client = RssFetcher(database, antibot, queue)
        mastodon_client = MastodonClient(queue)
        bluesky_client = BlueskyClient(queue)
    
        processor = PostProcessor(analyst, queue)
    
        tasks = [
            # asyncio.create_task(fetcher_loop(rss_client)),
            asyncio.create_task(bluesky_client.listen()),
            asyncio.create_task(processor.process_queue()),
            asyncio.create_task(mastodon_client.listen()),
        ]
        
        await asyncio.gather(*tasks)

if __name__ == "__main__":
    print("Starting Balthazar...")
    asyncio.run(main())