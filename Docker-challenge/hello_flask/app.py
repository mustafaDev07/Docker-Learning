import os

import redis
from flask import Flask

app = Flask(__name__)

# Read connection details from environment variables.
# Defaults work with the Compose service name "redis".
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

cache = redis.Redis(host=REDIS_HOST, port=REDIS_PORT)


@app.route("/")
def home():
    return "Welcome to the CoderCo Containers Challenge!"


@app.route("/count")
def count():
    visits = cache.incr("visits")
    return f"This page has been visited {visits} times."


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
