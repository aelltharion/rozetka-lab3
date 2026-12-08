# Лабораторна робота №3 — ROZETKA
Навчальний магазин DemoTech: SQLite → Python HTTP(S) → XML (YML).
Python 3.10+, без pip-залежностей. Демонстраційні товари й ілюстрації, не реальні оголошення.

## Локально (Windows / Linux)
1. Розпакуйте архів, відкрийте папку в VS Code та термінал.
2. `python app.py` (або `py app.py` на Windows).
3. Відкрийте http://localhost:5000/ та http://localhost:5000/myapp/export/.
4. В іншому терміналі виконайте `python test_export.py`.

База shop.db створюється автоматично при першому запуску, schema.sql визначає структуру, seed.sql — початкові записи. Щоб повернути початкові дані, зупиніть сервер, видаліть shop.db та запустіть його знову (це видалить усі зміни).

## HTTPS локально (опційно, OpenSSL)
У Git Bash або іншому терміналі з OpenSSL виконайте:
```
openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 7 -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost'
python app.py --port 5443 --cert cert.pem --key key.pem
```
Відкрийте https://localhost:5443/myapp/export/. Сертифікат самопідписаний, браузер покаже попередження, це лише для локального тесту. В окремому терміналі: `python test_export.py https://localhost:5443 --insecure`. Параметр --insecure використовувати лише для цього локального тесту.

## Хмарне розгортання (Render)
1. Створіть репозиторій GitHub, завантажте файли проєкту (включно з папкою static, schema.sql та seed.sql). Не завантажуйте сертифікати та приватні ключі.
2. У https://dashboard.render.com/ оберіть New → Web Service, підключіть репозиторій.
3. Runtime: Python 3; Build Command: `python --version`; Start Command: `python app.py`; Instance Type: Free. За потреби Health Check Path: `/health`. Натисніть Deploy Web Service. Або використайте готовий render.yaml через New → Blueprint.
4. Після успішного розгортання відкрийте фактичну HTTPS-адресу сервісу та додайте `/myapp/export/`. Render надає HTTPS на своєму проксі; застосунок слухає змінну PORT і використовує RENDER_EXTERNAL_URL для посилань у XML.
5. Запустіть `python test_export.py https://ВАШ-ДОМЕН.onrender.com` (підставте реальну адресу). Не використовуйте --insecure для публічного сервера.

Безкоштовний Render має тимчасову файлову систему: після перезапуску/розгортання зміни SQLite можуть зникнути, база відновлюється з seed.sql. Для постійних даних потрібна зовнішня БД або постійний диск. Безкоштовний сервіс може засинати. Для навчальної демонстрації достатньо. Код не призначений для промислового магазину.

## Перевірки
example.xml — фактичний зразок відповіді локального HTTPS-сервера на порту 5443 (адреси локальні, не публічні).
test_results.txt — фактичні результати тестування HTTPS із самопідписаним сертифікатом та перевірки зміни запису у тимчасовій базі.
Усі п'ять товарів, три категорії, XML, ціни, залишки та зображення пройшли локальну перевірку. Реальна модерація ROZETKA і хмарне розгортання не виконувалися. Для реального імпорту потрібні реальні фотографії, характеристики за вимогами категорії, публічний HTTPS та кабінет продавця.

## Джерела
- https://sellerhelp.rozetka.com.ua/p185-pricelist-requirements.html
- https://render.com/docs/web-services
- https://render.com/docs/free
