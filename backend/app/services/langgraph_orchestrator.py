import asyncio

class OrchestrationState:
    def __init__(self, query, max_steps=4, max_pages=8):
        self.query = query
        self.max_steps = max_steps
        self.max_pages = max_pages
        self.steps = []  # List of step dicts
        self.evidence = []  # List of (citation_id, chunk)
        self.citations = []
        self.finished = False
        self.answer = None
        self.error = None
        self.step_count = 0

class LangGraphOrchestrator:
    def __init__(self, retriever, tools):
        self.retriever = retriever
        self.tools = tools

    async def run(self, query, max_steps=4, max_pages=8, use_llm=False, user_id=None, session_id=None, language="english", style="balanced", brand_voice=None, history=None):
        state = OrchestrationState(query, max_steps, max_pages)
        history = history or []
        try:
            # Step 1: Retrieve docs
            docs = await self.retriever.retrieve(query, max_pages=max_pages, user_id=user_id, session_id=session_id, language=language)
            state.citations = docs
            
            if not docs:
                # LLM-only fallback: try to generate a helpful answer without web evidence
                try:
                    try:
                        fallback_answer = await self.tools.summarize([], use_llm=use_llm or True, question=query, language=language, style=style, history=history, brand_voice=brand_voice)
                    except TypeError:
                        fallback_answer = await self.tools.summarize([], use_llm=use_llm or True, question=query, language=language)
                except Exception as _:
                    fallback_answer = 'No information could be found for your query. Please try rephrasing your question.'
                state.steps.append({'step': 1, 'evidence_count': 0, 'plan': 'No search results found. Generated LLM direct answer.'})
                state.answer = fallback_answer
                state.error = None
                state.finished = True
                return self._build_result(state)
            
            # Step 2: Fetch all pages once (not in a loop)
            fetch_tasks = [self.retriever.fetch_content(doc['url'], language=language) for doc in docs]
            pages = await asyncio.gather(*fetch_tasks, return_exceptions=True)
            
            # Step 3: Extract and chunk all evidence
            all_evidence = []
            successful_fetches = 0
            for i, (doc, page) in enumerate(zip(docs, pages), start=1):
                if isinstance(page, Exception):
                    # Log the exception but continue with other pages
                    print(f"Failed to fetch {doc['url']}: {page}")
                    continue
                if not page or not page.strip():
                    print(f"Empty content from {doc['url']}")
                    continue
                    
                successful_fetches += 1
                chunks = self.tools.chunk(page)
                for ch in chunks:
                    all_evidence.append((i, ch))
            
            # Check if we got any evidence at all; if not, attempt LLM-only fallback
            if not all_evidence:
                state.steps.append({'step': 1, 'evidence_count': 0, 'plan': 'Fetched pages but failed to extract readable content. Using LLM-only fallback.'})
                try:
                    try:
                        state.answer = await self.tools.summarize([], use_llm=use_llm or True, question=query, language=language, style=style, history=history, brand_voice=brand_voice)
                    except TypeError:
                        state.answer = await self.tools.summarize([], use_llm=use_llm or True, question=query, language=language)
                    state.error = None
                except Exception as _:
                    state.error = f'Could not extract content from any of the {len(docs)} search results.'
                    state.answer = 'Unable to extract readable content from the search results. This may be due to access restrictions, JavaScript-heavy pages, or network issues. Please try a different query.'
                state.finished = True
                return self._build_result(state)
            
            # Step 4: Multi-step processing (if needed for expansion or refinement)
            state.evidence = all_evidence
            state.steps.append({
                'step': 1, 
                'evidence_count': len(all_evidence), 
                'plan': f'Retrieved and processed {successful_fetches} pages with {len(all_evidence)} chunks'
            })
            
            # If we want multi-step refinement, we could add more steps here
            # For now, we have all the evidence we need
            
            # Step 5: Summarize
            if state.evidence:
                # Prefer passing style; if summarize doesn't accept it (e.g., monkeypatched in tests), fall back
                try:
                    state.answer = await self.tools.summarize(state.evidence, use_llm=use_llm, question=query, language=language, style=style, history=history, brand_voice=brand_voice)
                except TypeError:
                    state.answer = await self.tools.summarize(state.evidence, use_llm=use_llm, question=query, language=language)
            else:
                state.answer = 'No answer could be generated from the available evidence.'
            
            state.finished = True
        except Exception as e:
            state.error = str(e)
            state.error = str(e)
            state.answer = f'An error occurred during research: {str(e)}'
            state.finished = True
        
        # Return state as dict
        return self._build_result(state)
    
    def _build_result(self, state):
        """Convert orchestration state to result dictionary"""
        return {
            'answer': state.answer or 'No answer generated.',
            'citations': [
                {'id': i+1, 'title': doc['title'], 'url': doc['url'], 'snippet': doc['snippet']}
                for i, doc in enumerate(state.citations)
            ],
            'chunks': [{'citation_id': cid, 'text': txt} for cid, txt in state.evidence[:20]],
            'query': state.query,
            'steps': state.steps,
            'error': state.error
        }
