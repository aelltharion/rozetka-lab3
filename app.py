"""Навчальний XML-експорт для ROZETKA. Python 3.10+, без зовнішніх бібліотек."""
import argparse
import html
import os
import sqlite3
import ssl
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv('DB_PATH', str(ROOT / 'shop.db')))


def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    return db


def init_db():
    """Створює таблиці та наповнює порожню базу тестовими товарами."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
        if db.execute('SELECT COUNT(*) FROM products').fetchone()[0] == 0:
            db.executescript((ROOT / 'seed.sql').read_text(encoding='utf-8'))


def get_catalog():
    """Зчитує категорії, товари та характеристики з бази даних."""
    with closing(connect()) as db:
        db.execute('BEGIN')
        categories = db.execute('SELECT * FROM categories ORDER BY id').fetchall()
        products = db.execute('SELECT * FROM products ORDER BY id').fetchall()
        params = db.execute('SELECT * FROM product_params ORDER BY product_id, name').fetchall()
    return categories, products, params


def generate_xml(base_url):
    """Формує актуальний XML на основі даних SQLite."""
    categories, products, params = get_catalog()
    catalog = ET.Element('yml_catalog', date=datetime.now().strftime('%Y-%m-%d %H:%M'))
    shop = ET.SubElement(catalog, 'shop')
    ET.SubElement(shop, 'name').text = 'DemoTech Shop'
    ET.SubElement(shop, 'company').text = 'DemoTech (навчальний магазин)'
    ET.SubElement(shop, 'url').text = base_url + '/'
    currencies = ET.SubElement(shop, 'currencies')
    ET.SubElement(currencies, 'currency', id='UAH', rate='1')
    category_list = ET.SubElement(shop, 'categories')
    for category in categories:
        ET.SubElement(category_list, 'category', id=str(category['id'])).text = category['name']
    offers = ET.SubElement(shop, 'offers')
    for product in products:
        offer = ET.SubElement(offers, 'offer', id=str(product['id']),
                              available='true' if product['stock_quantity'] > 0 else 'false')
        fields = {
            'price': product['price'], 'currencyId': 'UAH',
            'categoryId': product['category_id'],
            'picture': base_url + '/static/images/' + product['image'],
            'vendor': product['vendor'], 'article': product['article'],
            'stock_quantity': product['stock_quantity'],
            'name': product['name'], 'name_ua': product['name_ua'],
            'description': product['description'], 'description_ua': product['description_ua'],
        }
        for tag, value in fields.items():
            ET.SubElement(offer, tag).text = str(value)
        for param in params:
            if param['product_id'] == product['id']:
                ET.SubElement(offer, 'param', name=param['name']).text = param['value']
    ET.indent(catalog, space='  ')
    return ET.tostring(catalog, encoding='utf-8', xml_declaration=True)


def catalog_html():
    categories, products, _ = get_catalog()
    names = {c['id']: c['name'] for c in categories}
    rows = ''.join(f"<tr><td>{p['id']}</td><td>{html.escape(p['name_ua'])}</td>"
                   f"<td>{html.escape(names[p['category_id']])}</td><td>{p['price']} грн</td>"
                   f"<td>{p['stock_quantity']}</td></tr>" for p in products)
    return f'''<!doctype html><html lang="uk"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DemoTech — XML експорт</title><style>body{{font:16px system-ui;max-width:1050px;margin:40px auto;padding:0 20px;color:#182c29;background:#f5f8f7}}table{{border-collapse:collapse;width:100%;background:white}}th,td{{text-align:left;padding:12px;border-bottom:1px solid #dbe5e1}}th{{background:#e0ece8}}a{{color:#14634c}}.table{{overflow:auto}}</style>
<h1>DemoTech Shop</h1><p>Лабораторна робота №3 · Варіант ROZETKA · Навчальні дані</p>
<p><a href="/myapp/export/">Відкрити XML-прайс-лист</a></p><p>Товарів у базі: {len(products)}</p>
<div class="table"><table><thead><tr><th>ID</th><th>Назва</th><th>Категорія</th><th>Ціна</th><th>Залишок</th></tr></thead><tbody>{rows}</tbody></table></div></html>'''.encode('utf-8')


class Handler(BaseHTTPRequestHandler):
    def respond(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/':
            self.respond(catalog_html(), 'text/html; charset=utf-8')
        elif path in ('/myapp/export/', '/export/', '/export.xml'):
            self.respond(generate_xml(self.server.base_url), 'application/xml; charset=utf-8')
        elif path == '/health':
            self.respond(b'OK', 'text/plain')
        elif path.startswith('/static/images/'):
            filename = path.removeprefix('/static/images/')
            if filename == Path(filename).name and filename.endswith('.jpg'):
                file = ROOT / 'static' / 'images' / filename
                if file.is_file():
                    self.respond(file.read_bytes(), 'image/jpeg')
                    return
            self.respond(b'Not found', 'text/plain', 404)
        else:
            self.respond(b'Not found', 'text/plain', 404)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=int(os.getenv('PORT', '5000')))
    parser.add_argument('--cert', help='PEM certificate for local HTTPS')
    parser.add_argument('--key', help='PEM private key for local HTTPS')
    args = parser.parse_args()
    if bool(args.cert) != bool(args.key):
        parser.error('Specify both --cert and --key')
    init_db()
    server = ThreadingHTTPServer(('0.0.0.0', args.port), Handler)
    if args.cert:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(args.cert, args.key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
    scheme = 'https' if args.cert else 'http'
    server.base_url = (os.getenv('PUBLIC_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL')
                       or f'{scheme}://localhost:{args.port}').rstrip('/')
    print(f'Server: {server.base_url}/myapp/export/', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
