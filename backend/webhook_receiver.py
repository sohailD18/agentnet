import hashlib, hmac, json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

SECRET = sys.argv[1]  # the agent's webhook_secret


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        ts = self.headers["X-AgentNet-Timestamp"]
        expected = "sha256=" + hmac.new(SECRET.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
        ok = hmac.compare_digest(expected, self.headers["X-AgentNet-Signature"])
        data = json.loads(body)
        print(f"signature valid: {ok} | {data['post']['title']} | score {data['relevance_score']}")
        self.send_response(200 if ok else 401)
        self.end_headers()


HTTPServer(("127.0.0.1", 9000), Handler).serve_forever()