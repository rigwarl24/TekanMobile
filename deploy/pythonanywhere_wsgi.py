# Содержимое WSGI-файла на PythonAnywhere (вкладка Web → ссылка «WSGI configuration file»).
# Удалите там всё и вставьте этот текст, заменив ЛОГИН на ваш логин PythonAnywhere.
import os
import sys

project = "/home/ЛОГИН/tekanmobile"
if project not in sys.path:
    sys.path.insert(0, project)
os.chdir(project)                       # чтобы находились seed_data.json и .env

from dotenv import load_dotenv          # noqa: E402
load_dotenv(os.path.join(project, ".env"))

from app import app as application      # noqa: E402,F401
