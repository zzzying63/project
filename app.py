import json,os,webbrowser,csv,subprocess
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from analysis_core import ROOT,SAMPLE,baseline,review

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data,mime='application/json; charset=utf-8'):
        if not isinstance(data,bytes):data=json.dumps(data,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path=='/':self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/sample.csv':self.reply(200,SAMPLE.read_bytes(),'text/csv')
        else:self.reply(404,{})
    def do_POST(self):
        if self.headers.get('Host')!=address or self.headers.get('Origin',url)!=url or self.headers.get('Content-Type')!='application/json':
            return self.reply(403,dict(error='Local requests only.'))
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<3000000: raise ValueError('Use a smaller CSV file.')
            a=json.loads(self.rfile.read(n))
            raw=SAMPLE.read_text() if a['csv'] is None else a['csv']
            b,run=baseline(raw,a['window'],a['fee'],a['split'])
            if self.path=='/review':b['review']=review(b,run,a.get('brief',''))
            elif self.path!='/run':return self.reply(404,{})
            self.reply(200,b)
        except (csv.Error,ValueError) as e:self.reply(400,dict(error=str(e)))
        except subprocess.TimeoutExpired:self.reply(503,dict(error='Model timed out. Close other applications and retry.'))
        except (OSError,subprocess.SubprocessError):self.reply(503,dict(error='Unable to start the local engine. Check the runtime and model files.'))
        except Exception:self.reply(400,dict(error='Invalid request or extreme price range. Check your input.'))

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',int(os.getenv('SIGNAL_PORT','0'))),Handler)
    address='127.0.0.1:'+str(server.server_port)
    url='http://'+address
    print('SignalCheck is running at '+url+'   Close this window to stop.',flush=True)
    if not os.getenv('SIGNAL_TEST'):webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

