import os
from google.adk import Agent
from google.adk.tools.langchain_tool import LangchainTool
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

wikipedia_wrapper = WikipediaAPIWrapper(top_k_results=2, doc_content_chars_max=1000)
search_tool = LangchainTool(tool=WikipediaQueryRun(api_wrapper=wikipedia_wrapper))

SYSTEM_INSTRUCTION = """
You are an expert customer support agent. 
Answer customer questions accurately, politely, and concisely.
"""

agent = Agent(
    name="CustomerSupportAgent",
    model=os.getenv("MODEL", "gemini-2.5-flash"),
    instruction=SYSTEM_INSTRUCTION,
    tools=[search_tool]
)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    agent.run_server(host="0.0.0.0", port=port)
