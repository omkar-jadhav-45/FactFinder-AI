import asyncio
from .summarize import extractive_summary

class Orchestrator:
    def __init__(self, retriever, tools):
        self.retriever = retriever
        self.tools = tools

    async def run(self, query, max_steps=4, max_pages=8, use_llm=False):
        # Step 1: Retrieve docs
        docs = await self.retriever.retrieve(query, max_pages=max_pages)
        # Step 2: Fetch content
        fetch_tasks = [self.retriever.fetch_content(doc['url']) for doc in docs]
        pages = await asyncio.gather(*fetch_tasks, return_exceptions=True)
        # Step 3: Chunk and aggregate evidence
        chunks = []
        for i, (doc, page) in enumerate(zip(docs, pages), start=1):
            if isinstance(page, Exception) or not page:
                continue
            for ch in self.tools.chunk(page):
                chunks.append((i, ch))
        # Step 4: Summarize
        answer = await self.tools.summarize(chunks, use_llm=use_llm, question=query)
        # Step 5: Return answer and evidence
        return {
            'answer': answer,
            'citations': [
                {'id': i+1, 'title': doc['title'], 'url': doc['url'], 'snippet': doc['snippet']}
                for i, doc in enumerate(docs)
            ],
            'chunks': [{'citation_id': cid, 'text': txt} for cid, txt in chunks[:20]],
            'query': query
        }
