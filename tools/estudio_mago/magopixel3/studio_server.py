"""MAGOPIXEL STUDIO servido localmente com AÇÕES REAIS: aprovar / rejeitar vídeo (decisão humana) e importar CSV de métricas.
Escuta só em 127.0.0.1. Cada GET regenera o painel a partir de dados/ (nada em cache).
  python3 studio_server.py [porta]   (padrão 8765)"""
import os, sys, html, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import nucleo as N, studio as S, fabrica as F, analytics as AN

def acoes():
    def aprovar(j):
        i = html.escape(j['id'])
        return (f'<form method="post" action="/aprovar"><input type="hidden" name="id" value="{i}"><button>Aprovar</button></form> '
                f'<form method="post" action="/rejeitar"><input type="hidden" name="id" value="{i}"><input name="motivo" placeholder="motivo" required><button class="r">Rejeitar</button></form>')
    imp = ('<form method="post" action="/importar"><p>Cole o CSV (cabeçalho: ' + html.escape(', '.join(AN.CAMPOS)) + ')</p>'
           '<textarea name="csv" rows="5" style="width:100%" required></textarea><br><button>Importar métricas</button></form>')
    return dict(aprovar=aprovar, video=lambda j: '/video/' + j['id'], importar=imp)

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype='text/html; charset=utf-8'):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path.startswith('/video/'):
            jid = os.path.basename(self.path); j = N.ler(F.job_path(jid))
            if not j or not j.get('video') or not os.path.exists(j['video']): return self._send(404, b'video nao encontrado', 'text/plain')
            with open(j['video'], 'rb') as f: return self._send(200, f.read(), 'video/mp4')
        self._send(200, S.gerar(acoes(), saida=False).encode('utf-8'))
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0)); q = urllib.parse.parse_qs(self.rfile.read(n).decode('utf-8'))
        try:
            if self.path == '/aprovar': F.decidir_humano(q['id'][0], True)
            elif self.path == '/rejeitar': F.decidir_humano(q['id'][0], False, q.get('motivo', [''])[0])
            elif self.path == '/importar':
                p = N.dados('analytics', '_upload.csv'); os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f: f.write(q['csv'][0])
                AN.importar(p)
            else: return self._send(404, b'acao desconhecida', 'text/plain')
        except SystemExit as ex: return self._send(400, f'<p>{html.escape(str(ex))}</p><a href="/">voltar</a>'.encode())
        self.send_response(303); self.send_header('Location', '/'); self.end_headers()

if __name__ == '__main__':
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f'MAGOPIXEL STUDIO em http://127.0.0.1:{porta}'); ThreadingHTTPServer(('127.0.0.1', porta), H).serve_forever()
