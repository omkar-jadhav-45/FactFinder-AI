from .summarize import extractive_summary, synthesize_with_llm
from .utils import chunk_text


class Toolset:
    async def summarize(self, chunks, use_llm=False, question=None, language="english", style: str | None = None, history=None, brand_voice=None):
        if use_llm and question:
            return await synthesize_with_llm(chunks, question, language=language, style=style, history=history or [], brand_voice=brand_voice)
        else:
            return extractive_summary(chunks, language=language)

    def chunk(self, text, max_len=900):
        return chunk_text(text, max_len=max_len)

    async def plan(self, context, question):
        # Use LLM to plan next steps (future: tool-calling)
        from .llm import llm_chat
        prompt = (
            f"You are an agent. Given the context below, plan the next step to answer the question.\n"
            f"Context: {context}\nQuestion: {question}\nPlan:"
        )
        messages = [
            {"role": "system", "content": "You are a helpful agent that plans research steps."},
            {"role": "user", "content": prompt},
        ]
        return await llm_chat(messages)

    async def tool_call(self, tool_name, input_text):
        # Placeholder for future tool-calling via LLM
        return f"Tool {tool_name} called with input: {input_text}"
