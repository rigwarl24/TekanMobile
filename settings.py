"""Настройки сайта, которые владелец меняет в админке (раздел «Настройки сайта»).

Если значение не задано в базе, используется значение по умолчанию отсюда или из translations.py.
"""
from flask import g

import config
from models import Setting, db
from translations import K, LANGS

# (ключ, подпись в админке, тип, по умолчанию)
# Подпись — ключ текста из admin_i18n.py (панель показывает её на турецком или английском).
# тип: 'one' — одно значение для обоих языков; 'two' — отдельно TR и EN; 'twotext' — длинный текст TR и EN;
#      'int' — число; 'link' — ссылка
FIELDS = [
    ("setg_contacts", [
        ("phone", "set_phone", "one", "+90 392 000 00 00"),
        ("email", "set_email", "one", "info@tekanmobile.com"),
        ("whatsapp", "set_whatsapp", "one", ""),
        ("hours", "set_hours", "two", ("strip_hours",)),
        ("city", "set_city", "two", ("footer_city",)),
    ]),
    ("setg_about", [
        ("address", "set_address", "two", ("addr_default",)),
        ("map_link", "set_map_link", "link", ""),
        ("about_text", "set_about_text", "twotext", ("about_default",)),
        ("delivery_text", "set_delivery_text", "twotext", ("delivery_default",)),
        ("terms_text", "set_terms_text", "twotext", ("terms_default",)),
        ("privacy_text", "set_privacy_text", "twotext", ("privacy_default",)),
    ]),
    ("setg_delivery", [
        ("delivery_price", "set_delivery_price", "int", str(config.DELIVERY_PRICE)),
        ("free_from", "set_free_from", "int", str(config.FREE_DELIVERY_FROM)),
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
