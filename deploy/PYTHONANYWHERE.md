# Демо-версия на PythonAnywhere (бесплатно)

Сайт будет по адресу `https://ЛОГИН.pythonanywhere.com` и работает круглосуточно, без вашего компьютера.
Везде ниже замените **ЛОГИН** на ваш логин PythonAnywhere.

Подготовленные файлы (папка `Downloads\tekanmobile12\demo_upload\`):
* `tekanmobile_demo.zip` — код сайта и загруженные фото (слайды, товары);
* `tekanmobile.sql` — ваша база: товары, категории, слайды, настройки, администратор.

---

## 1. Регистрация
1. https://www.pythonanywhere.com → **Pricing & signup** → **Create a Beginner account** (бесплатно).
2. Логин попадёт в адрес сайта, выберите понятный, например `tekanmobile` → `tekanmobile.pythonanywhere.com`.
3. Подтвердите e-mail.

## 2. База данных
1. Вкладка **Databases**.
2. **MySQL password**: придумайте пароль **только из латинских букв и цифр** (без символов `@ : / $ #`), запишите его. Нажмите *Set MySQL password*.
3. **Create a database**: имя `tekanmobile` → *Create*. Полное имя базы будет `ЛОГИН$tekanmobile`.
4. Запишите **Database host address**: `ЛОГИН.mysql.pythonanywhere-services.com`.

## 3. Загрузка файлов
Вкладка **Files** → кнопка **Upload a file** → загрузите оба файла `tekanmobile_demo.zip` и `tekanmobile.sql`
(они окажутся в `/home/ЛОГИН/`).

## 4. Установка (консоль)
Вкладка **Consoles** → **Bash**. Вставляйте команды по одной (вставка в консоль: Ctrl+Shift+V или правая кнопка мыши).

```bash
unzip -q tekanmobile_demo.zip -d tekanmobile
cd tekanmobile
python3.13 -m venv ~/.virtualenvs/tekan
source ~/.virtualenvs/tekan/bin/activate
pip install -r requirements.txt
```
(установка займёт 1–3 минуты)

Загрузить базу (спросит MySQL-пароль из шага 2, при вводе символы не видны — это нормально):
```bash
mysql -u ЛОГИН -h ЛОГИН.mysql.pythonanywhere-services.com -p 'ЛОГИН$tekanmobile' < ~/tekanmobile.sql
```

Создать файл настроек. Сначала сгенерируйте секретный ключ и скопируйте результат:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```
Откройте редактор:
```bash
nano .env
```
Вставьте (замените ЛОГИН, ПАРОЛЬ_MYSQL, КЛЮЧ и придумайте свой адрес админки вместо `yonetim-k7x2`):
```
DATABASE_URL='mysql+pymysql://ЛОГИН:ПАРОЛЬ_MYSQL@ЛОГИН.mysql.pythonanywhere-services.com/ЛОГИН$tekanmobile?charset=utf8mb4'
SECRET_KEY=КЛЮЧ
SESSION_COOKIE_SECURE=1
ADMIN_PATH=yonetim-k7x2
SITE_URL=https://ЛОГИН.pythonanywhere.com
BEHIND_PROXY=1
NOINDEX=1
```
Сохранить: **Ctrl+O**, Enter, выйти: **Ctrl+X**.

Проверить подключение и задать **новый сложный пароль** вашему администратору (на сайт может зайти кто угодно, локальный пароль не подходит):
```bash
export FLASK_APP=app.py
flask upgrade-db
flask create-admin ваш@email "Ваше имя"
```
`flask upgrade-db` должен написать «Готово…». Если ошибка `Access denied` — проверьте ЛОГИН и пароль в `.env`.

Если владелец хочет посмотреть админку, создайте ему отдельный вход:
```bash
flask create-admin его@email "Имя владельца"
```

## 5. Сайт (вкладка Web)
1. **Add a new web app** → *Next* → выберите **Manual configuration** (не «Flask»!) → **Python 3.13** → *Next*.
2. Раздел **Virtualenv**: впишите `/home/ЛОГИН/.virtualenvs/tekan` и нажмите галочку.
3. Раздел **Code** → ссылка **WSGI configuration file** → удалите всё содержимое и вставьте текст из
   `deploy/pythonanywhere_wsgi.py` (замените ЛОГИН) → **Save**.
4. Раздел **Static files** → *Enter URL* `/static/` и *Enter path* `/home/ЛОГИН/tekanmobile/static`.
5. Раздел **Security** → включите **Force HTTPS**.
6. Наверху зелёная кнопка **Reload** → откройте `https://ЛОГИН.pythonanywhere.com`.

Админка: `https://ЛОГИН.pythonanywhere.com/yonetim-k7x2/` (ваш ADMIN_PATH).

## Если что-то не работает
* Вкладка **Web** → **Error log** (внизу страницы): последняя строка — причина ошибки.
* После любых изменений файлов или `.env` нажимайте **Reload** на вкладке Web.

## Важно про бесплатный тариф
* Раз в 3 месяца PythonAnywhere просит продлить сайт: вкладка **Web** → кнопка **Run until 3 months from today**.
  Об этом приходит письмо; если не нажать, сайт выключится (данные сохранятся).
* Уведомления в WhatsApp на бесплатном тарифе не работают (внешние сервисы закрыты). Заказы видны в админке.
* `NOINDEX=1` закрывает демо от Google. На настоящем сайте эту строку уберите.

## Обновить демо после изменений
На компьютере попросите собрать новый архив, загрузите его во **Files** и в консоли:
```bash
cd ~ && unzip -oq tekanmobile_demo.zip -d tekanmobile
```
затем **Reload** на вкладке Web. Файл `.env` и база при этом не меняются.
