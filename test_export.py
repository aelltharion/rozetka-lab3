"""Перевірка працюючого сервера. Запуск: python test_export.py [URL] [--insecure]."""
import sys
import ssl
import xml.etree.ElementTree as ET
from urllib.request import urlopen

base = next((a.rstrip('/') for a in sys.argv[1:] if not a.startswith('--')), 'http://localhost:5000')
context = ssl._create_unverified_context() if '--insecure' in sys.argv else ssl.create_default_context()
with urlopen(base + '/myapp/export/', context=context) as response:
    assert response.status == 200
    assert response.headers.get_content_type() == 'application/xml'
    root = ET.fromstring(response.read())
    print('HTTP 200; Content-Type: application/xml; XML parsed OK')
assert root.tag == 'yml_catalog' and root.get('date')
shop = root.find('shop')
assert shop.find("currencies/currency[@id='UAH']").get('rate') == '1'
categories = {c.get('id') for c in shop.findall('categories/category')}
offers = shop.findall('offers/offer')
assert len(offers) == 5 and len({o.get('id') for o in offers}) == 5
for offer in offers:
    for tag in ('price','currencyId','categoryId','picture','vendor','stock_quantity','name','name_ua','description','description_ua','param'):
        assert offer.findtext(tag), (offer.get('id'), tag)
    assert offer.findtext('categoryId') in categories
    assert float(offer.findtext('price')) > 0
    stock = int(offer.findtext('stock_quantity'))
    assert stock >= 0 and offer.get('available') == str(stock > 0).lower()
    picture = offer.findtext('picture')
    assert picture.startswith(base + '/')
    with urlopen(picture, context=context) as img:
        assert img.status == 200 and img.headers.get_content_type() == 'image/jpeg'
        assert img.read(2) == b'\xff\xd8'
    print(f"ID={offer.get('id')} price={offer.findtext('price')} stock={stock} available={offer.get('available')}; image OK")
print(f'Categories: {len(categories)}; offers: {len(offers)}; ALL CHECKS PASSED')
