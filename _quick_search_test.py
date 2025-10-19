import asyncio, json
from backend.app.services.search import web_search

async def main():
    res = await web_search('site:example.com test', max_results=3, language='english')
    print(json.dumps(res[:3], indent=2))

if __name__ == '__main__':
    asyncio.run(main())
