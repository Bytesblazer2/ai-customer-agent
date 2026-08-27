Render deployment notes

This file describes how to deploy the app on Render as a Web Service.

Required repository files (added):
- agent.py            : Flask app that exposes / and /chat
- requirements.txt    : Python dependencies
- Procfile            : Render start command using Gunicorn
- Dockerfile          : Optional Docker build

Environment variables to set in Render:
- MODEL : (optional) model id for the Agent SDK (default: gemini-2.5-flash)
- PORT  : Render sets this automatically; Gunicorn binds to $PORT
- LOG_LEVEL : (optional) INFO, DEBUG, etc.
- Any API keys required by google.adk or other SDKs (add them as secure env vars)
- AGENT_TIMEOUT : (optional) per-request timeout in seconds (default: 15)
- MAX_WORKERS : (optional) threadpool max workers (default: 4)

Start command (Render Web Service):
- Using Gunicorn (recommended):
  gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 8 --timeout 120 "agent:app"

Health check:
- Configure Render Health Check to GET / (the root endpoint returns 200 when ready)

Notes and recommendations:
- Use Render's secrets/env vars for API keys; do not commit secrets to the repo.
- The code serializes access to the Agent instance with a lock; if your Agent implementation is thread-safe, you can remove the lock for higher throughput.
- For production, prefer multiple Gunicorn worker processes rather than a single process with many threads.
- Monitor logs in Render's dashboard for import errors (missing dependencies) or runtime errors (auth/keys).

Local testing:
1. Create a virtualenv and install requirements:
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
2. Run locally with gunicorn:
   PORT=8080 gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 "agent:app"
3. Test endpoints:
   curl http://127.0.0.1:8080/
   curl -X POST -H "Content-Type: application/json" -d '{"message":"Hello"}' http://127.0.0.1:8080/chat

If you want, I can also open a PR with these changes or further pin exact dependency versions after you verify the correct pip package names for google-adk and langchain-community.
