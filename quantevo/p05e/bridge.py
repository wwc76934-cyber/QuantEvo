"""Runs entirely inside the Pi image, with no network except loopback."""
import json
import os
import signal
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

class Gateway(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        size = int(self.headers['Content-Length'])
        if size>3000000:
            return self.send_error(413)
        req = json.loads(self.rfile.read(size))
        print(json.dumps([self.path,req]),flush=True)
        answer = json.loads(sys.stdin.readline())
        if answer.get('interrupt'):
            os.killpg(proc.pid,signal.SIGKILL)
            return
        if 'fault' in answer:
            return self.send_error(answer['fault'])
        model = self.path=='/v1/chat/completions'
        if model:
            delta = dict(role='assistant')
            if 'name' in answer:
                delta['tool_calls']=[dict(index=0,id=answer['id'],type='function',
                    function=dict(name=answer['name'],arguments=json.dumps(answer['args'],ensure_ascii=False)))]
            else:
                delta['content']=answer['text']
            def chunk(d,end=None):
                return 'data: '+json.dumps(dict(id='fixture',object='chat.completion.chunk',model=req['model'],
                    created=1,choices=[dict(index=0,delta=d,finish_reason=end)]))+'\n\n'
            data = (chunk(delta)+chunk({},'tool_calls' if 'name' in answer else 'stop')+'data: [DONE]\n\n').encode()
        else:
            data = json.dumps(answer).encode()
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream' if model else 'application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__=='__main__':
    home = Path('/tmp/home/.pi/agent')
    home.mkdir(parents=True)
    (home/'models.json').write_bytes(Path('/config/models.json').read_bytes())
    server = HTTPServer(('127.0.0.1',8199),Gateway)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    args = ['pi','--mode','json','--session-dir','/trace/sessions','--provider','qe','--model','local-replay',
            '--tools','read,bash,edit,write','-ns','-nc','--no-mcp','--offline']
    if Path('/config/ext.ts').exists():
        args += ['-e','/config/ext.ts']
    if Path('/trace/sessions').is_dir() and list(Path('/trace/sessions').rglob('*.jsonl')):
        args += ['--continue']
    with open('/trace/events.jsonl','ab') as out:
        proc = subprocess.Popen(args+[Path('/config/prompt').read_text()],stdin=subprocess.DEVNULL,
                                stdout=out,start_new_session=True)
        raise SystemExit(proc.wait())
