import os
import sys
import signal
import logging
import asyncio
import concurrent.futures
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
from google.adk import Agent
from google.adk.tools.langchain_tool import LangchainTool
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

# Configure logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("customer-agent")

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

# Threading and executor for timeouts
AGENT_LOCK = threading.Lock()          # serialize access if Agent is not thread-safe
EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=int(os.getenv("MAX_WORKERS", "4")))

# Set up Flask server
app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "Customer Support Agent is live!"}), 200

@app.route("/chat", methods=["POST"])
def chat():
    # Validate JSON
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    user_message = data.get("message")
    if not user_message or not isinstance(user_message, str):
        return jsonify({"error": "Request JSON must include a 'message' string"}), 400

    timeout_seconds = float(os.getenv("AGENT_TIMEOUT", "15"))

    def _run_agent(msg):
        # Ensure Agent.run is executed while holding the lock if it's not thread-safe
        try:
            with AGENT_LOCK:
                result = agent.run(msg)
                if asyncio.iscoroutine(result):
                    return asyncio.run(result)
                return result
        except Exception:
            # Let the outer handler log and respond
            raise

    future = None
    try:
        future = EXECUTOR.submit(_run_agent, user_message)
        result = future.result(timeout=timeout_seconds)
        return jsonify({"response": str(result)}), 200

    except concurrent.futures.TimeoutError:
        logger.exception("Agent call timed out")
        if future and not future.done():
            try:
                future.cancel()
            except Exception:
                logger.debug("Failed to cancel future")
        return jsonify({"error": f"Agent timed out after {timeout_seconds} seconds"}), 504

    except Exception:
        logger.exception("Agent call failed")
        # Do not leak internal exception details to clients
        return jsonify({"error": "Internal server error"}), 500


def _graceful_shutdown(signum, frame):
    logger.info(f"Received signal {signum}; shutting down executor and exiting")
    try:
        EXECUTOR.shutdown(wait=False)
    except Exception:
        logger.exception("Error while shutting down executor")
    try:
        if hasattr(agent, "close"):
            agent.close()
    except Exception:
        logger.debug("Agent cleanup failed or not supported")
    sys.exit(0)

# Register signal handlers for graceful termination (Render sends SIGTERM)
signal.signal(signal.SIGINT, _graceful_shutdown)
signal.signal(signal.SIGTERM, _graceful_shutdown)

if __name__ == "__main__":
    # Local development server only. For production use Gunicorn as documented.
    port = int(os.getenv("PORT", "8080"))
    try:
        app.run(host="0.0.0.0", port=port)
    except KeyboardInterrupt:
        _graceful_shutdown(signal.SIGINT, None)
