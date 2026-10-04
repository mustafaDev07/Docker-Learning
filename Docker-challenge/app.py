import os

import redis
from flask import Flask, render_template

app = Flask(__name__)

# Redis connection details come from environment variables,
# with defaults that work with the Compose service name "redis".
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

cache = redis.Redis(host=REDIS_HOST, port=REDIS_PORT)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/count")
def count():
    visits = cache.incr("visits")
    return render_template("count.html", visits=visits)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
