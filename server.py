"""Read-only loopback web player. Serve an allowlist, never a project directory or the network."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import mimetypes
import re
from urllib.parse import urlsplit, parse_qs
import library as lib


def serve(db, port=8765):
    allowed={"/"+r["path"] for r in db.values() if r.get("path")}
    allowed.update({"/index.html","/web/data.js","/web/app.js","/web/synth.js","/web/studio.js","/web/style.css"})
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_file(True)

        def do_HEAD(self):
            self.send_file(False)

        def send_file(self,body):
            if self.headers.get("Host") not in (f"127.0.0.1:{port}",f"localhost:{port}"):
                return self.send_error(403)
            req=urlsplit(self.path)
            name=req.path if req.path!="/" else "/index.html"
            if name=="/api/search":
                params=parse_qs(req.query,max_num_fields=8)
                try:
                    query=params.get("q",[""])[0]
                    result=lib.search(db,query,category=params.get("category",[None])[0],limit=10)
                except ValueError:
                    return self.send_error(400)
                return self.data(json.dumps(result,ensure_ascii=False).encode(),"application/json",body)
            if name=="/offline/ready.js":
                is_full=(lib.ROOT/"offline/ready.js").exists()
                return self.data(b"window.offlineReady="+(b"true" if is_full else b"false"),"text/javascript",body)
            if name not in allowed:
                return self.send_error(404)
            p=(lib.ROOT/name[1:]).resolve()
            if not p.is_relative_to(lib.ROOT) or not p.is_file():
                return self.send_error(404)
            size=p.stat().st_size
            first,last=0,size-1
            header=self.headers.get("Range")
            if header:
                match=re.fullmatch(r"bytes=(\d+)-(\d*)",header)
                if not match:
                    return self.send_error(416)
                first=int(match[1])
                last=min(last,int(match[2]) if match[2] else last)
                if first>last:
                    return self.send_error(416)
            self.send_response(206 if header else 200)
            if header:
                self.send_header("Content-Range",f"bytes {first}-{last}/{size}")
            self.send_header("Accept-Ranges","bytes")
            self.headers_out(mimetypes.guess_type(p)[0] or "application/octet-stream",last-first+1)
            if body:
                try:
                    with p.open("rb") as stream:
                        stream.seek(first)
                        while first<=last:
                            chunk=stream.read(min(65536,last-first+1))
                            if not chunk:break
                            self.wfile.write(chunk)
                            first+=len(chunk)
                except (ConnectionResetError,BrokenPipeError):
                    pass

        def headers_out(self,mime,n):
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(n))
            self.send_header("Cross-Origin-Resource-Policy","same-origin")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
            self.end_headers()

        def data(self,b,mime,body):
            self.send_response(200)
            self.headers_out(mime,len(b))
            if body:self.wfile.write(b)

    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"Curio Sound · http://127.0.0.1:{port}/",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
