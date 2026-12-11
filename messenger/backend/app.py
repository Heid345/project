import os, socket, time
import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)
HOSTNAME = socket.gethostname() 

def db():
    for _ in range(10):
        try:
            return psycopg2.connect(
                host=os.environ["DB_HOST"], dbname=os.environ["DB_NAME"],
                user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"])
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("DB unavailable")

def init():
    conn = db(); cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS messages(
        id SERIAL PRIMARY KEY, author TEXT NOT NULL,
        text TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now())""")
    conn.commit(); conn.close()

@app.get("/health")
def health():
    return jsonify(status="ok", served_by=HOSTNAME)

@app.get("/messages")
def list_messages():
    conn = db(); cur = conn.cursor()
    cur.execute("SELECT id, author, text, created_at FROM messages ORDER BY id DESC LIMIT 50")
    rows = [dict(id=r[0], author=r[1], text=r[2], created_at=r[3].isoformat()) for r in cur.fetchall()]
    conn.close()
    return jsonify(served_by=HOSTNAME, messages=rows)

@app.post("/messages")
def send_message():
    data = request.get_json(force=True)
    conn = db(); cur = conn.cursor()
    cur.execute("INSERT INTO messages(author, text) VALUES (%s, %s) RETURNING id",
                (data["author"], data["text"]))
    mid = cur.fetchone()[0]; conn.commit(); conn.close()
    return jsonify(id=mid, served_by=HOSTNAME), 201

init()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
