"""Конвертер базы SQLite → Excel.
Запуск: python3 tools/export_excel.py   → data/sosedi.xlsx
Нужен openpyxl: pip install openpyxl"""
import pathlib, sqlite3, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = {
    'users': ['ID', 'Логин', 'Общежитие', 'Дата регистрации'],
    'logins': ['ID', 'Логин', 'Событие', 'Общежитие', 'Язык', 'IP', 'Дата и время'],
}
QUERY = {
    'users': 'SELECT id, login, dorm, created_at FROM users ORDER BY id',
    'logins': '''SELECT l.id, u.login, l.event, l.dorm, l.lang, l.ip, l.created_at
                 FROM logins l JOIN users u ON u.id = l.user_id ORDER BY l.id''',
}
TITLE = {'users': 'Пользователи', 'logins': 'Входы'}


def build_workbook(db_path, out_path):
    con = sqlite3.connect(db_path)
    wb = Workbook()
    wb.remove(wb.active)
    for table in ('users', 'logins'):
        ws = wb.create_sheet(TITLE[table])
        ws.append(HEAD[table])
        for c in ws[1]:
            c.font = Font(bold=True, color='FFFFFF')
            c.fill = PatternFill('solid', fgColor='2F6FDE')
        for row in con.execute(QUERY[table]):
            ws.append(list(row))
        for i, col in enumerate(ws.columns, 1):
            width = max(len(str(c.value or '')) for c in col)
            ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 10), 50)
        ws.freeze_panes = 'A2'
        ws.auto_filter.ref = ws.dimensions
    con.close()
    pathlib.Path(out_path).parent.mkdir(exist_ok=True)
    wb.save(out_path)
    return out_path


if __name__ == '__main__':
    db = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data' / 'sosedi.db'
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'data' / 'sosedi.xlsx'
    if not db.exists():
        sys.exit(f'Нет базы {db} — сначала запустите server.py и войдите на сайт')
    print('Готово:', build_workbook(db, out))
