import csv
import json
import os
import subprocess
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from analysis_core import (
    providers,
    check_model,
    DEEPSEEK_DEFAULT_MODEL,
    LOCAL_MODEL_NAME,
    ROOT,
    RULES,
    SAMPLE,
    baseline,
    local_model_available,
    review,
)


DATA = {'spy': ROOT/'data/SPY.csv', 'agg': ROOT/'data/AGG.csv', 'spx': SAMPLE}


def input_data(request):
    raw = request.get('csv')
    if raw is not None:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError('Select a non-empty UTF-8 CSV file.')
        return 'custom', raw
    dataset = request.get('dataset', 'spx')
    if dataset == 'custom':
        raise ValueError('Select a CSV file before using custom data.')
    if not isinstance(dataset, str) or dataset not in DATA:
        raise ValueError('Unknown dataset. Choose spy, agg, spx, or import a CSV.')
    return dataset, DATA[dataset].read_bytes().decode('utf-8')


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, mime='application/json; charset=utf-8'):
        if not isinstance(data, bytes):
            data = json.dumps(data, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header(
            'Content-Security-Policy',
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') != address:
            return self.reply(403, dict(error='Local requests only.'))
        if self.path == '/':
            self.reply(200, (ROOT / 'index.html').read_bytes(), 'text/html; charset=utf-8')
        elif self.path in ('/ui.js','/style.css'):
            self.reply(200, (ROOT/self.path[1:]).read_bytes(),
                       'text/javascript; charset=utf-8' if self.path.endswith('js') else 'text/css; charset=utf-8')
        elif self.path in ('/sample.csv','/spy.csv','/agg.csv','/spx.csv'):
            data = DATA.get(self.path[1:-4],SAMPLE)
            self.reply(200, data.read_bytes(), 'text/csv; charset=utf-8')
        elif self.path == '/status':
            self.reply(
                200,
                dict(
                    deepseek_env_key=bool(os.getenv('DEEPSEEK_API_KEY', '').strip()),
                    deepseek_default_model=DEEPSEEK_DEFAULT_MODEL,
                    custom_endpoint=bool(os.getenv('DEEPSEEK_BASE_URL')),
                    local_available=local_model_available(),
                    local_model=LOCAL_MODEL_NAME,
                    rules=RULES,
                    providers={k: dict(label=label, configured=bool(base),
                                       has_key=bool(key and os.getenv(key,'').strip()), model=model,
                                       host=base.split('/')[2].split('@')[-1] if '://' in base else '')
                               for k,(label,base,key,model) in providers().items()},
                ),
            )
        else:
            self.reply(404, {})

    def do_POST(self):
        if (
            self.headers.get('Host') != address
            or self.headers.get('Origin', url) != url
            or self.headers.get('Content-Type') != 'application/json'
        ):
            return self.reply(403, dict(error='Local requests only.'))
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n < 5100000:
                raise ValueError('Use a smaller CSV file.')
            a = json.loads(self.rfile.read(n))
            if self.path == '/check-model':
                return self.reply(200,check_model(a.get('engine','local'),a.get('api_key',''),a.get('model_name','')))
            dataset, raw = input_data(a)
            b, run = baseline(
                raw,
                mode=a.get('mode','fixed'), train=a.get('train',504), step=a.get('step',126),
                basis=a.get('basis','auto'),
                w=a['window'],
                fee=a['fee'],
                split=a['split'],
                rule=a.get('rule', 'sma'),
                fast_w=a.get('fast_window', 20),
            )
            b['dataset']=dataset
            if self.path == '/review':
                if a.get('expected_sha256',b['sha256']) != b['sha256']:
                    raise ValueError('Dataset changed. Reload before running the AI test.')
                b['review'] = review(
                    b,
                    run,
                    brief=a.get('brief', ''),
                    engine=a.get('engine', 'local'),
                    api_key=a.get('api_key', ''),
                    model_name=a.get('model_name', ''),
                )
            elif self.path != '/run':
                return self.reply(404, {})
            self.reply(200, b)
        except (OverflowError, ZeroDivisionError):
            self.reply(400, dict(error='Extreme price changes. Check units and price history.'))
        except (csv.Error, ValueError) as e:
            self.reply(400, dict(error=str(e)))
        except subprocess.TimeoutExpired:
            self.reply(503, dict(error='Model timed out. Close other applications and retry.'))
        except (OSError, subprocess.SubprocessError):
            self.reply(503, dict(error='Unable to start the local engine. Check the runtime and model files.'))
        except Exception:
            self.reply(400, dict(error='Invalid request or extreme price range. Check your input.'))


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', int(os.getenv('SIGNAL_PORT', '0'))), Handler)
    address = '127.0.0.1:' + str(server.server_port)
    url = 'http://' + address
    print('SignalCheck 3.1.1 is running at ' + url + '   Close this window to stop.', flush=True)
    if not os.getenv('SIGNAL_TEST'):
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
