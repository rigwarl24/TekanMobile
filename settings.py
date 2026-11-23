"""Настройки сайта, которые владелец меняет в админке (раздел «Настройки сайта»).

Если значение не задано в базе, используется значение по умолчанию отсюда или из translations.py.
"""
from flask import g

import config
from models import Setting, db
from translations import K, LANGS

# (ключ, подпись в админке, тип, по умолчанию)
# тип: 'one' — одно значение для обоих языков; 'two' — отдельно TR и EN; 'twotext' — длинный текст TR и EN;
#      'int' — число; 'link' — ссылка
FIELDS = [
    ("Контакты", [
        ("phone", "Телефон", "one", "+90 392 000 00 00"),
        ("email", "E-mail", "one", "info@tekanmobile.com"),
        ("whatsapp", "WhatsApp магазина (только цифры, с кодом страны, например 905331112233). Включает кнопку «Напишите нам»", "one", ""),
        ("hours", "Часы работы", "two", ("strip_hours",)),
        ("city", "Город и страна в подвале сайта", "two", ("footer_city",)),
    ]),
    ("Страница «О нас»: адрес и тексты (разметка: пустая строка — новый абзац, «## » — подзаголовок, «- » — пункт списка)", [
        ("address", "Адрес магазина", "two", ("addr_default",)),
        ("map_link", "Ссылка на карту (Google Maps, необязательно)", "link", ""),
        ("about_text", "О магазине", "twotext", ("about_default",)),
        ("delivery_text", "Доставка и оплата", "twotext", ("delivery_default",)),
        ("terms_text", "Условия продажи", "twotext", ("terms_default",)),
        ("privacy_text", "Политика конфиденциальности", "twotext", ("privacy_default",)),
    ]),
    ("Доставка", [
        ("delivery_price", "Стоимость курьера, TL", "int", str(config.DELIVERY_PRICE)),
        ("free_from", "Бесплатная доставка от суммы, TL", "int", str(config.FREE_DELIVERY_FROM)),
    ]),
    ("Промо-блок 1 (под «Хитами продаж»)", [
        ("promo1_h", "Заголовок", "two", ("promo1_h",)),
        ("promo1_p", "Текст", "two", ("promo1_p",)),
        ("promo1_cta", "Текст кнопки", "two", ("promo1_cta",)),
        ("promo1_link", "Ссылка кнопки (например catalog/phones или https://…)", "link", "catalog/phones"),
    ]),
    ("Промо-блок 2", [
        ("promo2_h", "Заголовок", "two", ("promo2_h",)),
        ("promo2_p", "Текст", "two", ("promo2_p",)),
        ("promo2_cta", "Текст кнопки", "two", ("promo2_cta",)),
        ("promo2_link", "Ссылка кнопки", "link", "catalog/laptops"),
    ]),
]
ALL = {f[0]: f for _, fields in FIELDS for f in fields}


def default(key, lang_idx):
    d = ALL[key][3]
    if isinstance(d, tuple):                  # ключ из translations.py
        return K[d[0]][lang_idx]
    return d


def load_rows():
    return {r.key: r for r in Setting.query.all()}


def load_shop(lang):
    """Словарь настроек на текущем языке для шаблонов: shop.phone, shop.free_from ..."""
    rows = load_rows()
    li = LANGS.index(lang)
    out = {}
    for key, (_, _, kind, _) in ALL.items():
        row = rows.get(key)
        if kind in ("two", "twotext"):
            val = (getattr(row, f"value_{lang}", "") if row else "") or (row.value_tr if row else "") or default(key, li)
        else:
            val = (row.value_tr if row else "") or default(key, 0)
        if kind == "int":
            try:
                val = int(val)
            except ValueError:
                val = int(default(key, 0))
        out[key] = val
    return out


def save_form(form):
    """Сохранить значения из формы админки."""
    for key, (_, _, kind, _) in ALL.items():
        if kind in ("two", "twotext"):
            tr, en = form.get(key + "_tr", "").strip(), form.get(key + "_en", "").strip()
        else:
            tr, en = form.get(key, "").strip(), ""
        if kind == "int":
            tr = "".join(ch for ch in tr if ch.isdigit())
        if key == "map_link" and not tr.lower().startswith(("https://", "http://")):
            tr = ""                       # ссылка на карту только http(s), иначе не сохраняем
        if key == "whatsapp":
            tr = "".join(ch for ch in tr if ch.isdigit())
        row = db.session.get(Setting, key)
        if row is None:
            row = Setting(key=key)
            db.session.add(row)
        row.value_tr, row.value_en = tr[:12000], en[:12000]
    db.session.commit()
