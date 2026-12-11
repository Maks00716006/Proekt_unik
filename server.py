"""Сервер «Соседей»: раздаёт сайт и записывает входы в базу SQLite (data/sosedi.db).

Запуск:  python3 server.py        → открыть http://localhost:8000
API:
  POST /api/login        — записать вход (JSON: login, password, dorm, lang, event)
  GET  /api/logins       — все записи в JSON
  GET  /api/export.xlsx  — скачать базу как Excel-файл
"""
import hashlib, json, os, pathlib, sqlite3, datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent
DB_PATH = ROOT / 'data' / 'sosedi.db'
PORT = int(os.environ.get('PORT', 8000))


def db():
    DB_PATH.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.executescript('''
      CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        login TEXT UNIQUE NOT NULL,
        pass_hash TEXT NOT NULL,
        dorm TEXT DEFAULT '',
        created_at TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS logins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        event TEXT NOT NULL,
        dorm TEXT DEFAULT '',
        lang TEXT DEFAULT '',
        ip TEXT DEFAULT '',
        user_agent TEXT DEFAULT '',
        created_at TEXT NOT NULL
      );''')
    return con


def hash_pass(password, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 100_000).hex()
    return f'{salt}${h}'


def now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def record_login(data, ip, ua):
    login = str(data.get('login', '')).strip().lower()
    password = str(data.get('password', ''))
    if not login:
        raise ValueError('login is required')
    dorm, lang = str(data.get('dorm', '')), str(data.get('lang', ''))
    event = str(data.get('event', 'login'))
    with db() as con:
        u = con.execute('SELECT * FROM users WHERE login=?', (login,)).fetchone()
        if u is None:
            con.execute('INSERT INTO users(login, pass_hash, dorm, created_at) VALUES (?,?,?,?)',
                        (login, hash_pass(password), dorm, now()))
            u = con.execute('SELECT * FROM users WHERE login=?', (login,)).fetchone()
            event = 'register' if event == 'login' else event
        elif dorm:
            con.execute('UPDATE users SET dorm=? WHERE id=?', (dorm, u['id']))
        con.execute('INSERT INTO logins(user_id, event, dorm, lang, ip, user_agent, created_at) '
                    'VALUES (?,?,?,?,?,?,?)', (u['id'], event, dorm, lang, ip, ua[:300], now()))


def all_logins():
    with db() as con:
        rows = con.execute('''SELECT l.id, u.login, l.event, l.dorm, l.lang, l.ip, l.created_at
                              FROM logins l JOIN users u ON u.id = l.user_id ORDER BY l.id''')
        return [dict(r) for r in rows]


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != '/api/login':
            return self._json(404, {'error': 'not found'})
        try:
            n = int(self.headers.get('Content-Length', 0))
            data = json.loads(self.rfile.read(n) or b'{}')
            record_login(data, self.client_address[0], self.headers.get('User-Agent', ''))
            self._json(200, {'ok': True})
        except (ValueError, json.JSONDecodeError) as e:
            self._json(400, {'error': str(e)})

    def do_GET(self):
        if self.path == '/api/logins':
            return self._json(200, all_logins())
        if self.path == '/api/export.xlsx':
            from tools.export_excel import build_workbook
            out = ROOT / 'data' / 'sosedi.xlsx'
            build_workbook(DB_PATH, out)
            body = out.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            self.send_header('Content-Disposition', 'attachment; filename="sosedi.xlsx"')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if self.path.startswith('/data/'):  # саму базу наружу не отдаём
            return self._json(403, {'error': 'forbidden'})
        return super().do_GET()


if __name__ == '__main__':
    db().close()
    print(f'Сайт: http://localhost:{PORT}   База: {DB_PATH}')
    ThreadingHTTPServer(('', PORT), Handler).serve_forever()
