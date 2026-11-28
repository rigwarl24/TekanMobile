import os

# Читаем настройки из файла .env рядом с проектом (если установлен python-dotenv)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Подключение к MySQL (драйвер PyMySQL). Пример:
#   export DATABASE_URL="mysql+pymysql://tekan:ПАРОЛЬ@localhost:3306/tekanmobile?charset=utf8mb4"
# Если DATABASE_URL не задан, используется локальный файл SQLite, чтобы можно было запустить сайт сразу.
SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///tekanmobile.db")
SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
SQLALCHEMY_TRACK_MODIFICATIONS = False

# ОБЯЗАТЕЛЬНО задайте свой секретный ключ на сервере: export SECRET_KEY="длинная случайная строка"
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
# На сайте с HTTPS поставьте SESSION_COOKIE_SECURE=1
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE") == "1"

CURRENCY = "TL"
FREE_DELIVERY_FROM = 5000     # бесплатная доставка от суммы, TL
DELIVERY_PRICE = 150          # стоимость курьера, TL
PER_PAGE = 12

# Загрузка фото товаров через админ-панель
MAX_CONTENT_LENGTH = 24 * 1024 * 1024     # не больше 24 МБ на запрос (несколько фото)
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img", "products")
STATUS_KEYS = ('st_new','st_confirmed','st_shipped','st_done','st_cancelled')

CATEGORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img", "categories")
BANNER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img", "banners")

# Адрес админ-панели. Лучше замените на свой секрет, например ADMIN_PATH=yonetim-k7x2 (тогда панель по /yonetim-k7x2)
ADMIN_PATH = os.environ.get("ADMIN_PATH", "admin").strip("/") or "admin"

# Защита от подбора пароля: столько неудачных попыток подряд блокируют вход на LOGIN_LOCK_MINUTES минут
LOGIN_MAX_FAILS = 5
LOGIN_LOCK_MINUTES = 15

# Если сайт стоит за nginx/прокси, поставьте BEHIND_PROXY=1, чтобы видеть настоящий IP посетителя
BEHIND_PROXY = os.environ.get("BEHIND_PROXY") == "1"

# Демо-версия: NOINDEX=1 запрещает поисковикам индексировать сайт (заголовок X-Robots-Tag и robots.txt)
NOINDEX = os.environ.get("NOINDEX") == "1"

# Публичный адрес сайта (для ссылок в уведомлениях), например https://tekanmobile.com
SITE_URL = os.environ.get("SITE_URL", "http://127.0.0.1:5000").rstrip("/")
