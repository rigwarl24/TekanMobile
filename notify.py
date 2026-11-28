"""Уведомления владельцу о новых заказах в WhatsApp.

Включается переменными в .env (см. .env.example). Если WHATSAPP_PROVIDER не задан, уведомления выключены.
Ошибки отправки никогда не ломают оформление заказа: они пишутся в лог.

Поддерживаются два способа:
  callmebot — самый простой: бесплатный сервис CallMeBot, сообщения приходят на ваш личный номер WhatsApp.
              Неофициальный, подходит для старта. Активация: https://www.callmebot.com/blog/free-api-whatsapp-messages/
  cloud     — официальный WhatsApp Business Cloud API от Meta. Надёжнее, но нужен бизнес-аккаунт Meta и,
              для сообщений вам первыми, утверждённый шаблон сообщения (WA_CLOUD_TEMPLATE).
"""
import json
import logging
import os
import threading
import urllib.error
import urllib.parse
import urllib.request

import config

log = logging.getLogger("tekanmobile.notify")
TIMEOUT = 10


def provider():
    return os.environ.get("WHATSAPP_PROVIDER", "").strip().lower()


def enabled():
    return provider() in ("callmebot", "cloud")


def digits(s):
    return "".join(ch for ch in (s or "") if ch.isdigit())


def wa_number(phone):
    """Телефон клиента → номер для ссылки wa.me (цифры с кодом страны)."""
    d = digits(phone)
    if d.startswith("00"):
        d = d[2:]
    elif d.startswith("0"):          # местный формат 0533…, 0392… → +90…
        d = "90" + d[1:]
    return d


def _http(req):
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return True, f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")[:300]
        return False, f"HTTP {e.code}: {body}"
    except Exception as e:                     # сеть недоступна, таймаут и т.д.
        return False, f"{type(e).__name__}: {e}"


def send_whatsapp(text):
    """Отправить текст владельцу. Возвращает (успех, пояснение)."""
    prov, to = provider(), digits(os.environ.get("WHATSAPP_PHONE", ""))
    if prov not in ("callmebot", "cloud"):
        return False, "WHATSAPP_PROVIDER не задан в .env"
    if not to:
        return False, "WHATSAPP_PHONE не задан в .env (номер получателя, только цифры с кодом страны)"
    if prov == "callmebot":
        key = os.environ.get("CALLMEBOT_APIKEY", "")
        if not key:
            return False, "CALLMEBOT_APIKEY не задан в .env"
        q = urllib.parse.urlencode({"phone": "+" + to, "text": text, "apikey": key})
        return _http(urllib.request.Request("https://api.callmebot.com/whatsapp.php?" + q))
    token, pid = os.environ.get("WA_CLOUD_TOKEN", ""), os.environ.get("WA_CLOUD_PHONE_ID", "")
    if not token or not pid:
        return False, "WA_CLOUD_TOKEN и WA_CLOUD_PHONE_ID не заданы в .env"
    template = os.environ.get("WA_CLOUD_TEMPLATE", "")
    if template:     # шаблон с одной переменной {{1}} в тексте
        payload = {"messaging_product": "whatsapp", "to": to, "type": "template",
                   "template": {"name": template, "language": {"code": os.environ.get("WA_CLOUD_LANG", "tr")},
                                "components": [{"type": "body", "parameters": [{"type": "text", "text": text.replace("\n", " · ")[:1000]}]}]}}
    else:            # обычный текст: WhatsApp доставит его, только если вы писали на номер бизнеса за последние 24 часа
        payload = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}}
    req = urllib.request.Request(f"https://graph.facebook.com/v20.0/{pid}/messages", data=json.dumps(payload).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    return _http(req)


def order_text(order, lang=None):
    lang = lang or os.environ.get("NOTIFY_LANG", "tr")
    tr = lang == "tr"
    lines = [f"🛒 {'Yeni sipariş' if tr else 'New order'} №{order.id}",
             f"{order.name} · {order.phone}",
             (f"{'Kurye' if tr else 'Courier'}: {order.city}, {order.address}" if order.delivery == "courier"
              else ("Mağazadan teslim" if tr else "Store pickup"))]
    for i in order.items:
        lines.append(f"• {i.name}{' (' + i.options + ')' if i.options else ''} × {i.qty}")
    lines.append(f"{'Toplam' if tr else 'Total'}: {order.total} {config.CURRENCY}")
    if order.comment:
        lines.append(f"{'Not' if tr else 'Note'}: {order.comment}")
    lines.append(f"{config.SITE_URL}/{config.ADMIN_PATH}/?order={order.id}")
    return "\n".join(lines)


def notify_new_order(app, order_id):
    """Отправить уведомление в фоне, чтобы клиент не ждал ответа WhatsApp."""
    if not enabled():
        return

    def work():
        with app.app_context():
            from models import Order, db
            order = db.session.get(Order, order_id)
            if not order:
                return
            ok, info = send_whatsapp(order_text(order))
            (log.info if ok else log.warning)("WhatsApp-уведомление о заказе %s: %s %s", order_id, "ok" if ok else "ОШИБКА", info)

    threading.Thread(target=work, daemon=True).start()


def customer_link(order, lang):
    """Ссылка wa.me с готовым сообщением клиенту (открывается WhatsApp владельца)."""
    if lang == "tr":
        msg = f"Merhaba {order.name}, TekanMobile'dan {order.id} numaralı siparişiniz hakkında yazıyoruz."
    else:
        msg = f"Hello {order.name}, this is TekanMobile about your order №{order.id}."
    return f"https://wa.me/{wa_number(order.phone)}?text={urllib.parse.quote(msg)}"
