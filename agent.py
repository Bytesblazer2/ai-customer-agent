import os
from flask import Flask, request, jsonify
from google.adk import Agent
from google.adk.tools.langchain_tool import LangchainTool
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

# Initialize tools
wikipedia_wrapper = WikipediaAPIWrapper(top_k_results=2, doc_content_chars_max=1000)
search_tool = LangchainTool(tool=WikipediaQueryRun(api_wrapper=wikipedia_wrapper))

SYSTEM_INSTRUCTION = """
You are an expert customer support agent. 
Answer customer questions accurately, politely, and concisely.
"""

# Instantiate the Agent
agent = Agent(
    name="CustomerSupportAgent",
    model=os.getenv("MODEL", "gemini-2.5-flash"),
    instruction=SYSTEM_INSTRUCTION,
    tools=[search_tool]
)

# Set up Flask server
app = Flask(__name__)

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"status": "Customer Support Agent is live!"}), 200

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json() or {}
    user_message = data.get("message", "Hello")
    response = agent.run(user_message)
    return jsonify({"response": str(response)}), 200

if __name__ == "__main__":
    # Safely get the PORT environment variable or fall back to 8080
    port_env = os.getenv("PORT", "8080")
    try:
        port = int(port_env)
    except ValueError:
        port = 8080
        
    app.run(host="0.0.0.0", port=port)
