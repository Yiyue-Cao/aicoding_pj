#!/usr/bin/env python3
"""Watch an actual run on localhost. Only the bundled synthetic packet is used."""
import argparse
import json
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
from ticktrace.workflow import ROOT, execute, publish, read
from ticktrace.render import render


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",choices=("local","replay","codex"),default="local")
    parser.add_argument("--no-open",action="store_true",help="Print a loopback link instead of opening it")
    args=parser.parse_args()
    run_id=secrets.token_hex(6)
    directory=ROOT/"runs"/("watch-"+run_id)
    stream=[]
    lock=threading.Lock()
    def emit(row):
        with lock:
            stream.append(row)
    def run():
        try:
            result=execute(read(ROOT/"examples/session.json"),directory,args.engine,progress=emit)
            publish(directory,result,*render(result))
            print("Saved",directory/"index.html",flush=True)
            emit({"stage":"finished","count":result["closed"],"net":result["net"]})
        except Exception as error:
            print("Run stopped.",error,file=sys.stderr)
            emit({"stage":"error","error":str(error)[:400]})

    watch=(ROOT/"web/watch.html").read_text(encoding="utf8").replace("__ENGINE__",args.engine)
    prefix="/"+run_id+"/"
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):
            pass
        def do_GET(self):
            if self.headers.get("Host")!="127.0.0.1:"+str(self.server.server_port):
                return self.send_error(403)
            content_type="text/html"
            if self.path==prefix:
                data=watch.encode()
            elif self.path==prefix+"feed":
                with lock:
                    data=json.dumps(stream).encode()
                content_type="application/json"
            elif self.path==prefix+"report" and (directory/"index.html").is_file():
                data=(directory/"index.html").read_bytes()
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Type",content_type+"; charset=utf-8")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        url="http://127.0.0.1:"+str(server.server_port)+prefix
        print(url,flush=True)
        print("Running",args.engine,"on synthetic data. Press Ctrl+C to close this viewer.",flush=True)
        if not args.no_open:
            webbrowser.open(url)
        threading.Thread(target=run,daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
