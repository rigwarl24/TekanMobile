"""Нормализация текста для поиска: «İPHONE», «iphone», «ıphone» и «Şarj/sarj» считаются одинаковыми."""
import re
import unicodedata

_TR = str.maketrans({"İ": "i", "I": "i", "ı": "i", "Ş": "s", "ş": "s", "Ğ": "g", "ğ": "g",
                     "Ü": "u", "ü": "u", "Ö": "o", "ö": "o", "Ç": "c", "ç": "c"})


def fold(s):
    """Нижний регистр без диакритики, турецкие буквы приводятся к латинским (ı→i, ş→s, ğ→g, ü→u, ö→o, ç→c)."""
    s = (s or "").translate(_TR).lower()
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def tokens(q, limit=6):
    """Слова запроса после нормализации (все должны встретиться в товаре)."""
    return re.findall(r"[a-z0-9]+(?:[.\-+][a-z0-9]+)*", fold(q))[:limit]


def like_escape(tok):
    return "%" + tok.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def paragraphs(text):
    """Простая разметка для юридических страниц: пустая строка делит абзацы, «## » — подзаголовок, «- » — пункты списка."""
    from markupsafe import Markup, escape
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for line in (text or "").replace("\r", "").split("\n"):
        line = line.strip()
        if line.startswith("- "):
            items.append(escape(line[2:]))
            continue
        flush()
        if line.startswith("## "):
            out.append(f"<h4>{escape(line[3:])}</h4>")
        elif line:
            out.append(f"<p>{escape(line)}</p>")
    flush()
    return Markup("".join(out))
