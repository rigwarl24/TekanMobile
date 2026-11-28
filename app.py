import json
import re
import secrets
from functools import wraps
from urllib.parse import urlparse

import click
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from markupsafe import Markup
from datetime import datetime, timedelta
from urllib.parse import quote

from sqlalchemy import func
from werkzeug.middleware.proxy_fix import ProxyFix

import config
import notify
import settings as site_settings
import textutil
from models import (Banner, Category, HomeItem, LoginAttempt, Order, OrderItem, Product,
                    ProductImage, ProductVariant, Subscriber, User, Wishlist, db)
from translations import DEFAULT_LANG, K, LANGS

app = Flask(__name__)
app.config.from_object(config)
if config.BEHIND_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
db.init_app(app)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SORTS = {"pop": ("sort_pop", Product.reviews.desc()),
         "asc": ("sort_asc", Product.price.asc()),
         "desc": ("sort_desc", Product.price.desc()),
         "new": ("sort_new", Product.id.desc())}


# ───────────────────────── язык ─────────────────────────
def T(key, **kw):
    """Текст интерфейса на текущем языке (см. translations.py)."""
    lang = g.get("lang", DEFAULT_LANG)
    text = K[key][LANGS.index(lang)]
    return text.format(**kw) if kw else text


def lr(rule, **kw):
    """Маршрут с языком в начале адреса: /tr/... и /en/..."""
    return app.route("/<any(tr,en):lang>" + rule, **kw)


@app.url_value_preprocessor
def pull_lang(endpoint, values):
    if values and "lang" in values:
        g.lang = values.pop("lang")


@app.url_defaults
def add_lang(endpoint, values):
    if "lang" not in values and g.get("lang") and app.url_map.is_endpoint_expecting(endpoint, "lang"):
        values["lang"] = g.lang


def detect_lang():
    c = request.cookies.get("lang")
    if c in LANGS:
        return c
    return request.accept_languages.best_match(LANGS) or DEFAULT_LANG


def switch_url(lang):
    """Адрес этой же страницы на другом языке."""
    if request.url_rule and "lang" in request.url_rule.arguments:
        args = request.args.to_dict(flat=True)
        return url_for(request.endpoint, lang=lang, **{**(request.view_args or {}), **args})
    return url_for("index", lang=lang)


@app.route("/robots.txt")
def robots_txt():
    """Демо (NOINDEX=1): закрыть весь сайт. Иначе закрыть только корзину и оформление.
    Адрес админки сюда не пишем (он секретный); её страницы и так отдают X-Robots-Tag: noindex."""
    body = "User-agent: *\nDisallow: /\n" if config.NOINDEX else \
        "User-agent: *\nDisallow: /tr/cart\nDisallow: /en/cart\nDisallow: /tr/checkout\nDisallow: /en/checkout\n"
    return app.response_class(body, mimetype="text/plain")


@app.route("/")
def root():
    return redirect(url_for("index", lang=detect_lang()))


# ───────────────────────── безопасность и общие хелперы ─────────────────────────
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


@app.before_request
def protect_and_load_user():
    if "lang" not in g:
        path = request.path
        g.lang = "en" if path.startswith("/en/") or path == "/en" else DEFAULT_LANG
    g.user = None
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
            abort(400, T("csrf_expired"))
    uid = session.get("uid")
    g.user = db.session.get(User, uid) if uid else None


@app.after_request
def after(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    # На сайте нет JavaScript, поэтому запрещаем любые скрипты целиком: это закрывает XSS
    resp.headers.setdefault("Content-Security-Policy",
                            "default-src 'self'; script-src 'none'; object-src 'none'; base-uri 'self'; "
                            "form-action 'self'; frame-ancestors 'none'; img-src 'self' data:; "
                            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com")
    if config.NOINDEX:                      # демо-версия: не попадать в Google
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    if request.url_rule and "lang" in request.url_rule.arguments and request.cookies.get("lang") != g.get("lang"):
        resp.set_cookie("lang", g.lang, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return resp


def safe_next(default="index"):
    """Возврат на предыдущую страницу, только внутри сайта."""
    target = request.form.get("next") or request.args.get("next") or ""
    u = urlparse(target)
    if target and not u.netloc and not u.scheme and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for(default)


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not g.user:
            flash(T("f_login_required"), "info")
            nxt = request.form.get("next") if request.method == "POST" else request.full_path.rstrip("?")
            return redirect(url_for("login", next=nxt or ""))
        return view(*a, **kw)
    return wrapped


def money(n):
    s = f"{int(n):,}"
    s = s.replace(",", ".") if g.get("lang", DEFAULT_LANG) == "tr" else s
    return f"{s} {config.CURRENCY}"


app.jinja_env.filters["money"] = money


def link_url(link):
    """Ссылка из админки: полный адрес http(s) или путь внутри сайта (catalog/phones → /tr/catalog/phones)."""
    link = (link or "").strip()
    if not link:
        return ""
    if link.startswith(("http://", "https://")):
        return link
    return f"/{g.get('lang', DEFAULT_LANG)}/" + link.lstrip("/")


app.jinja_env.filters["link_url"] = link_url

ICONS = {
    "user": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/></svg>'),
    "heart": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M12 20s-8-5-8-11a4.5 4.5 0 0 1 8-2.5A4.5 4.5 0 0 1 20 9c0 6-8 11-8 11z"/></svg>'),
    "cart": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h2l2.4 11h11l2-8H6"/><circle cx="9" cy="20" r="1.5"/><circle cx="17" cy="20" r="1.5"/></svg>'),
    "truck": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M2 6h11v10H2zM13 10h5l3 3v3h-8z"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/></svg>'),
    "shield": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5" stroke-linecap="round"/></svg>'),
    "card": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18"/></svg>'),
    "chat": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/></svg>'),
    "store": Markup('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M4 9l1.5-5h13L20 9v1a2.5 2.5 0 0 1-5 0 2.5 2.5 0 0 1-6 0 2.5 2.5 0 0 1-5 0zM5 12v8h14v-8"/></svg>'),
}


# ───────────────────────── корзина (хранится в сессии) ─────────────────────────
def cart_items():
    return session.get("cart", [])


def cart_lines():
    """Строки корзины. Цена и наличие берутся у варианта (память), если он есть, иначе у товара.
    Поле stock означает только наличие: больше нуля = в наличии (количество не ведётся)."""
    items = cart_items()
    products = {p.id: p for p in Product.query.filter(Product.id.in_([i["pid"] for i in items])).all()} if items else {}
    lines, total = [], 0
    for idx, i in enumerate(items):
        p = products.get(i["pid"])
        if not p:
            continue
        v = next((x for x in p.variants if x.id == i.get("vid")), None)
        if p.variants and v is None:          # вариант удалён из каталога
            continue
        unit = v.price if v else p.price
        stock = v.stock if v else p.stock
        sub = unit * i["qty"]
        total += sub
        lines.append({"idx": idx, "p": p, "v": v, "qty": i["qty"], "unit": unit, "stock": stock,
                      "opt": option_string(p, i.get("sel", []), v), "sub": sub})
    return lines, total


@app.context_processor
def inject_globals():
    wish_ids = set()
    if g.user:
        wish_ids = {w.product_id for w in Wishlist.query.filter_by(user_id=g.user.id)}
    lang = g.get("lang", DEFAULT_LANG)
    shop = site_settings.load_shop(lang)
    wa_link = f"https://wa.me/{shop['whatsapp']}?text={quote(T('wa_hello'))}" if shop["whatsapp"] else ""
    return dict(
        shop=shop, wa_link=wa_link,
        nav_categories=Category.query.filter(Category.parent_id.is_(None)).order_by(Category.position, Category.id).all(),
        cart_count=sum(i["qty"] for i in cart_items()),
        wish_ids=wish_ids, wish_count=len(wish_ids),
        user=g.user, icons=ICONS, csrf_token=csrf_token, config=config,
        current_path=request.full_path.rstrip("?"),
        t=T, lang=lang, langs=LANGS, switch_url=switch_url,
    )


# ───────────────────────── страницы каталога ─────────────────────────
def home_products(section, auto_query, limit=10):
    """Товары блока главной: список из админки. Пока блок ни разу не настраивался в админке, товары подбираются автоматически."""
    rows = HomeItem.query.filter_by(section=section).order_by(HomeItem.position, HomeItem.id).all()
    if rows:
        return [r.product for r in rows if r.product][:limit]
    from admin_site import section_initialized
    return [] if section_initialized(section) else auto_query.limit(5).all()


def auto_queries():
    q = Product.query
    return {"hit": q.order_by(Product.rating.desc(), Product.reviews.desc()),
            "sale": q.filter(Product.old_price.isnot(None)).order_by(Product.id),
            "new": q.filter(Product.badge == "new").order_by(Product.id.desc())}


@lr("/")
def index():
    auto = auto_queries()
    return render_template(
        "index.html",
        # слайд = фото-ссылка, поэтому слайды без фото на сайте не показываются
        slides=Banner.query.filter(Banner.active.is_(True), Banner.image.isnot(None), Banner.image != "")
                           .order_by(Banner.position, Banner.id).all(),
        hits=home_products("hit", auto["hit"]),
        sale=home_products("sale", auto["sale"]),
        new=home_products("new", auto["new"]),
        brands=[b[0] for b in db.session.query(Product.brand).distinct().order_by(Product.brand).limit(6)],
    )


def listing(query, title, crumb, by_category=True, subcats=(), parent=None):
    """Каталог с сортировкой и фильтрами (бренд, цена, наличие, категория). Всё через обычную форму GET."""
    a = request.args
    sort = a.get("sort", "pop")
    if sort not in SORTS:
        sort = "pop"
    page = max(1, a.get("page", 1, type=int) or 1)
    base = query
    flt = {"brand": a.get("brand", "").strip()[:60], "cat": a.get("cat", "").strip()[:50] if by_category else "",
           "min": a.get("min", type=int), "max": a.get("max", type=int), "stock": a.get("stock") == "1"}
    if flt["brand"]:
        query = query.filter(Product.brand == flt["brand"])
    if flt["cat"]:
        query = query.filter(Product.category.has(Category.slug == flt["cat"]))
    if flt["min"] is not None:
        query = query.filter(Product.price >= flt["min"])
    if flt["max"] is not None:
        query = query.filter(Product.price <= flt["max"])
    if flt["stock"]:
        query = query.filter(Product.stock > 0)
    brands = base.order_by(None).with_entities(Product.brand, func.count(Product.id)).group_by(Product.brand).order_by(Product.brand).all()
    cats = []
    if by_category:
        counts = dict(base.order_by(None).with_entities(Product.category_id, func.count(Product.id)).group_by(Product.category_id).all())
        cats = [(c.slug, c.title, counts[c.id]) for c in Category.query.order_by(Category.position) if c.id in counts]
    pag = query.order_by(SORTS[sort][1], Product.id).paginate(page=page, per_page=config.PER_PAGE, error_out=False)
    keep = {k: v for k, v in a.to_dict().items() if k != "page" and v != ""}      # для ссылок пагинации
    active = bool(flt["brand"] or flt["cat"] or flt["min"] is not None or flt["max"] is not None or flt["stock"])
    sorts = [(k, T(v[0])) for k, v in SORTS.items()]
    pages = [(n, url_for(request.endpoint, page=n, **{**keep, **(request.view_args or {})})) for n in range(1, pag.pages + 1)]
    return render_template("catalog.html", pages=pages, pag=pag, title=title, crumb=crumb, parent=parent, sort=sort, sorts=sorts,
                           flt=flt, brands=brands, cats=cats, subcats=subcats, keep=keep, active=active, q=a.get("q", ""))


@lr("/catalog/<slug>")
def catalog(slug):
    if slug == "all":
        return listing(Product.query, T("title_all"), T("title_all"))
    if slug == "sale":
        return listing(Product.query.filter(Product.old_price.isnot(None)), T("title_sale"), T("title_sale"))
    if slug == "new":
        return listing(Product.query.filter(Product.badge == "new"), T("title_new"), T("title_new"))
    if slug == "best":
        return listing(Product.query.filter(Product.badge == "hit"), T("title_best"), T("title_best"))
    cat = Category.query.filter_by(slug=slug).first_or_404()
    # у основной категории показываются товары всех её подкатегорий; фильтр «Категория» позволяет сузить до подкатегории
    # ссылку на родительскую категорию в цепочке «Главная / … » строит шаблон catalog.html
    return listing(Product.query.filter(Product.category_id.in_(cat.tree_ids)), cat.title, cat.title,
                   by_category=bool(cat.children), subcats=cat.children, parent=cat.parent)


@lr("/search")
def search():
    """Поиск без учёта регистра и турецких букв: «sarj» находит «Şarj», «iphone» находит «İPHONE».
    Все слова запроса должны встретиться в названии, бренде, категории или названии варианта."""
    q = request.args.get("q", "").strip()[:80]
    query = Product.query
    toks = textutil.tokens(q)
    if toks:
        for tok in toks:
            query = query.filter(Product.search_text.like(textutil.like_escape(tok), escape="\\"))
    else:
        query = query.filter(db.false())
    return listing(query, T("results_for", q=q), T("search_crumb"))


@lr("/product/<int:pid>")
def product(pid):
    p = db.get_or_404(Product, pid)
    similar = Product.query.filter(Product.category_id == p.category_id, Product.id != p.id).limit(5).all()
    if len(similar) < 5:
        similar += Product.query.filter(Product.category_id != p.category_id).limit(5 - len(similar)).all()
    avail = [v for v in p.variants if v.stock > 0]
    default_vid = (avail[0].id if avail else (p.variants[0].id if p.variants else None))
    return render_template("product.html", p=p, similar=similar, default_vid=default_vid)


# ───────────────────────── корзина ─────────────────────────
def selection(p, form):
    """Выбор покупателя в виде номеров вариантов (не текстом), чтобы корзина переводилась вместе с сайтом."""
    sel = []
    for name, values in p.options.items():
        v = form.get("opt_" + name)
        sel.append(values.index(v) if v in values else 0)
    names = [c[0] for c in p.colors]
    if names:
        c = form.get("color")
        sel.append(names.index(c) if c in names else 0)
    return sel


def option_string(p, sel, v=None):
    parts, i = ([v.name] if v else []), 0
    for name, values in p.options.items():
        idx = sel[i] if i < len(sel) else 0
        parts.append(values[min(idx, len(values) - 1)])
        i += 1
    cols = p.colors
    if cols:
        idx = sel[i] if i < len(sel) else 0
        parts.append(cols[min(idx, len(cols) - 1)][0])
    return " · ".join(parts)


@lr("/cart/add", methods=["POST"])
def cart_add():
    p = db.get_or_404(Product, request.form.get("pid", type=int))
    v = None
    if p.variants:
        vid = request.form.get("variant", type=int)
        v = next((x for x in p.variants if x.id == vid), None)
        if v is None and len(p.variants) == 1:
            v = p.variants[0]
        if v is None:                                   # вариант (память) не выбран: просим выбрать на странице товара
            flash(T("f_choose_variant"), "info")
            return redirect(url_for("product", pid=p.id))
    stock = v.stock if v else p.stock
    if stock < 1:
        flash(T("f_out_of_stock"), "error")
        return redirect(safe_next())
    qty = max(1, min(10, request.form.get("qty", 1, type=int)))
    sel = selection(p, request.form)
    vid = v.id if v else None
    cart = cart_items()
    for i in cart:
        if i["pid"] == p.id and i.get("sel") == sel and i.get("vid") == vid:
            i["qty"] = min(10, i["qty"] + qty)
            break
    else:
        cart.append({"pid": p.id, "vid": vid, "qty": qty, "sel": sel})
    session["cart"] = cart
    flash(T("f_added_cart", name=p.name), "ok")
    if request.form.get("go") == "cart":                # «Купить сейчас»: сразу к оформлению (потребуется вход)
        return redirect(url_for("checkout"))
    return redirect(safe_next())


@lr("/cart")
def cart():
    lines, total = cart_lines()
    return render_template("cart.html", lines=lines, total=total)


@lr("/cart/update", methods=["POST"])
def cart_update():
    idx = request.form.get("idx", type=int)
    delta = request.form.get("delta", 0, type=int)
    cart = cart_items()
    if idx is not None and 0 <= idx < len(cart):
        cart[idx]["qty"] += delta
        if cart[idx]["qty"] < 1:
            cart.pop(idx)
        else:
            cart[idx]["qty"] = min(10, cart[idx]["qty"])
        session["cart"] = cart
    return redirect(url_for("cart"))


@lr("/cart/remove", methods=["POST"])
def cart_remove():
    idx = request.form.get("idx", type=int)
    cart = cart_items()
    if idx is not None and 0 <= idx < len(cart):
        cart.pop(idx)
        session["cart"] = cart
    return redirect(url_for("cart"))


# ───────────────────────── избранное ─────────────────────────
@lr("/wishlist/toggle/<int:pid>", methods=["POST"])
@login_required
def wishlist_toggle(pid):
    p = db.get_or_404(Product, pid)
    row = db.session.get(Wishlist, (g.user.id, p.id))
    if row:
        db.session.delete(row)
        flash(T("f_wish_removed"), "info")
    else:
        db.session.add(Wishlist(user_id=g.user.id, product_id=p.id))
        flash(T("f_wish_added"), "ok")
    db.session.commit()
    return redirect(safe_next())


@lr("/wishlist")
@login_required
def wishlist():
    items = (Product.query.join(Wishlist, Wishlist.product_id == Product.id)
             .filter(Wishlist.user_id == g.user.id).order_by(Wishlist.created_at.desc()).all())
    return render_template("wishlist.html", items=items)


# ───────────────────────── оформление заказа ─────────────────────────
@lr("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """Заказ только для вошедших пользователей. Онлайн-оплаты нет: оплата при получении."""
    lines, subtotal = cart_lines()
    shop = site_settings.load_shop(g.lang)
    if not lines:
        flash(T("f_cart_empty"), "info")
        return redirect(url_for("cart"))
    last = Order.query.filter_by(user_id=g.user.id).order_by(Order.id.desc()).first()
    form = {"name": last.name if last else g.user.name, "phone": last.phone if last else "",
            "city": last.city if last and last.city != "—" else "", "address": last.address if last and last.address != "—" else "",
            "comment": "", "delivery": "courier"}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in form}
        errors = []
        if len(form["name"]) < 2: errors.append(T("f_need_name"))
        if len(re.sub(r"\D", "", form["phone"])) < 7: errors.append(T("f_need_phone"))
        if form["delivery"] not in ("courier", "pickup"): form["delivery"] = "courier"
        if form["delivery"] == "courier" and (not form["city"] or len(form["address"]) < 5):
            errors.append(T("f_need_address"))
        # количество на складе не ведётся: проверяем только, что товар (вариант) всё ещё в наличии
        for l in lines:
            if l["stock"] < 1:
                errors.append(T("f_stock_left", name=l["p"].name + (f" ({l['v'].name})" if l["v"] else "")))
        if errors:
            for e in dict.fromkeys(errors): flash(e, "error")
        else:
            ship = 0 if form["delivery"] == "pickup" or subtotal >= shop["free_from"] else shop["delivery_price"]
            order = Order(user_id=g.user.id, name=form["name"][:100], phone=form["phone"][:40],
                          city=form["city"][:80] or "—", address=form["address"][:255] or "—",
                          comment=form["comment"][:500], delivery=form["delivery"], total=subtotal + ship)
            for l in lines:
                order.items.append(OrderItem(product_id=l["p"].id, variant_id=l["v"].id if l["v"] else None,
                                             name=l["p"].name, options=l["opt"], price=l["unit"], qty=l["qty"]))
            db.session.add(order)
            db.session.commit()
            session["cart"] = []
            notify.notify_new_order(app, order.id)        # WhatsApp владельцу (если включено в .env)
            return redirect(url_for("order_done", oid=order.id))
    ship = 0 if form["delivery"] == "pickup" or subtotal >= shop["free_from"] else shop["delivery_price"]
    return render_template("checkout.html", lines=lines, subtotal=subtotal, ship=ship, form=form)


@lr("/order/<int:oid>")
def order_done(oid):
    o = db.get_or_404(Order, oid)
    if not (g.user and o.user_id == g.user.id):
        abort(404)
    return render_template("order_done.html", o=o)


# ───────────────────────── аккаунт ─────────────────────────
def login_locked(ip, email):
    """Блокировка после серии неудачных попыток: по e-mail и отдельно по IP."""
    since = datetime.utcnow() - timedelta(minutes=config.LOGIN_LOCK_MINUTES)
    q = LoginAttempt.query.filter(LoginAttempt.created_at >= since)
    return (q.filter(LoginAttempt.email == email).count() >= config.LOGIN_MAX_FAILS
            or q.filter(LoginAttempt.ip == ip).count() >= config.LOGIN_MAX_FAILS * 4)


@lr("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()[:190]
        ip = (request.remote_addr or "-")[:64]
        if login_locked(ip, email):
            flash(T("f_too_many", n=config.LOGIN_LOCK_MINUTES), "error")
            return render_template("login.html", next=request.args.get("next", "")), 429
        u = User.query.filter_by(email=email).first()
        if u and u.check_password(request.form.get("password", "")):
            LoginAttempt.query.filter_by(email=email).delete()
            db.session.commit()
            cart = session.get("cart", [])          # корзина гостя сохраняется после входа
            session.clear()
            session["uid"] = u.id
            session["cart"] = cart
            flash(T("f_welcome", name=u.name), "ok")
            return redirect(safe_next())
        db.session.add(LoginAttempt(ip=ip, email=email))
        LoginAttempt.query.filter(LoginAttempt.created_at < datetime.utcnow() - timedelta(days=1)).delete()
        db.session.commit()
        flash(T("f_bad_login"), "error")
    return render_template("login.html", next=request.args.get("next", ""))


@lr("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        errors = []
        if len(name) < 2: errors.append(T("f_need_name"))
        if not EMAIL_RE.match(email): errors.append(T("f_bad_email"))
        if len(pw) < 8: errors.append(T("f_short_pw"))
        if not errors and User.query.filter_by(email=email).first():
            errors.append(T("f_email_taken"))
        if errors:
            for e in errors: flash(e, "error")
        else:
            u = User(name=name[:100], email=email)
            u.set_password(pw)
            db.session.add(u)
            db.session.commit()
            cart = session.get("cart", [])
            session.clear()
            session["uid"] = u.id
            session["cart"] = cart
            flash(T("f_acc_created"), "ok")
            return redirect(safe_next())
    return render_template("register.html", next=request.args.get("next", ""))


@lr("/logout", methods=["POST"])
def logout():
    session.clear()
    flash(T("f_logged_out"), "info")
    return redirect(url_for("index"))


@lr("/account")
@login_required
def account():
    orders = Order.query.filter_by(user_id=g.user.id).order_by(Order.id.desc()).all()
    return render_template("account.html", orders=orders)


@lr("/about")
def about():
    """Одна страница: о магазине, адрес и контакты, доставка и оплата, условия продажи и политика конфиденциальности."""
    return render_template("about.html", paragraphs=textutil.paragraphs)


@lr("/subscribe", methods=["POST"])
def subscribe():
    email = request.form.get("email", "").strip().lower()
    if EMAIL_RE.match(email):
        if not Subscriber.query.filter_by(email=email).first():
            db.session.add(Subscriber(email=email))
            db.session.commit()
        flash(T("f_subscribed"), "ok")
    else:
        flash(T("f_bad_email"), "error")
    return redirect(safe_next())


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, text=T("err_404")), 404


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, text=getattr(e, "description", None) or T("err_400")), 400


@app.errorhandler(413)
def too_large(e):
    return render_template("error.html", code=413, text="File is too large (max 24 MB per upload)."), 413


# ───────────────────────── админ-панель (/admin) ─────────────────────────
from admin import bp as admin_bp  # noqa: E402
app.register_blueprint(admin_bp)


# ───────────────────────── команды: flask init-db / seed / reset-db / create-admin ─────────────────────────
@app.cli.command("init-db")
def init_db():
    """Создать таблицы."""
    db.create_all()
    click.echo("Таблицы созданы.")


def apply_category_tree(items, force=False):
    """Создать недостающие категории из списка (по slug) и расставить родителей.
    Уже существующие категории перестраиваются только при force или если в базе ещё нет ни одной подкатегории
    (первое обновление), чтобы не ломать структуру, настроенную в админке. Возвращает {slug: Category}."""
    has_tree = Category.query.filter(Category.parent_id.isnot(None)).count() > 0
    cats = {c.slug: c for c in Category.query.all()}
    fresh = set()
    for it in items:
        if it["slug"] not in cats:
            cats[it["slug"]] = Category(slug=it["slug"], name_tr=it["name_tr"], name_en=it["name_en"], icon=it["icon"], position=it["position"])
            db.session.add(cats[it["slug"]])
            fresh.add(it["slug"])
    db.session.flush()
    for it in items:
        c = cats[it["slug"]]
        if it["slug"] in fresh or force or not has_tree:
            c.parent_id = cats[it["parent"]].id if it.get("parent") else None
            c.position = it["position"]
            if it["slug"] not in fresh and not force:
                continue
            c.icon = it["icon"]
    db.session.flush()
    return cats


def _add_missing_columns():
    """Добавить в уже существующие таблицы новые столбцы (после обновления кода). Возвращает список добавленных."""
    from sqlalchemy import inspect, text
    insp = inspect(db.engine)
    added = []
    for table, col, ddl in [("products", "search_text", "ALTER TABLE products ADD COLUMN search_text TEXT NULL"),
                            ("order_items", "variant_id", "ALTER TABLE order_items ADD COLUMN variant_id INTEGER NULL"),
                            ("categories", "parent_id", "ALTER TABLE categories ADD COLUMN parent_id INTEGER NULL"),
                            ("categories", "image", "ALTER TABLE categories ADD COLUMN image VARCHAR(200) NULL"),
                            ("banners", "image_mobile", "ALTER TABLE banners ADD COLUMN image_mobile VARCHAR(200) NULL")]:
        if table in insp.get_table_names() and col not in {c["name"] for c in insp.get_columns(table)}:
            db.session.execute(text(ddl))
            added.append(f"{table}.{col}")
    db.session.commit()
    return added


@app.cli.command("upgrade-db")
def upgrade_db():
    """Обновить существующую базу до этой версии: новые таблицы и столбцы, старые фото в галерею, индекс поиска. Данные сохраняются."""
    db.create_all()
    added = _add_missing_columns()
    if Category.query.count():      # меню категорий: новые разделы и подкатегории (существующие slug сохраняются)
        data = json.load(open("seed_data.json", encoding="utf-8"))
        apply_category_tree(data["categories"])
    moved = 0
    for p in Product.query.all():
        if p.image and not p.images:            # старое одиночное фото → первая фотография галереи
            p.images.append(ProductImage(filename=p.image, position=0))
            moved += 1
        p.reindex()
    db.session.commit()
    click.echo(f"Готово. Новые столбцы: {', '.join(added) or 'нет'}; фото перенесено в галерею: {moved}; поиск обновлён.")


@app.cli.command("reindex")
def reindex_cmd():
    """Пересобрать поисковый индекс всех товаров."""
    n = 0
    for p in Product.query.all():
        p.reindex()
        n += 1
    db.session.commit()
    click.echo(f"Проиндексировано товаров: {n}.")


@app.cli.command("reset-db")
@click.confirmation_option(prompt="ВСЕ таблицы и данные будут удалены и созданы заново. Продолжить?")
def reset_db():
    """Удалить и заново создать все таблицы (нужно после обновления структуры)."""
    db.drop_all()
    db.create_all()
    click.echo("База пересоздана. Теперь выполните: flask seed")


@app.cli.command("seed")
def seed():
    """Заполнить базу демо-товарами (только если каталог пуст)."""
    if Product.query.count():
        click.echo("В каталоге уже есть товары, пропускаю.")
        return
    data = json.load(open("seed_data.json", encoding="utf-8"))
    cats = apply_category_tree(data["categories"], force=True)
    dump = lambda v: json.dumps(v, ensure_ascii=False)
    for p in data["products"]:
        prod = Product(
            category=cats[p["category"]], brand=p["brand"], name=p["name"], price=p["price"],
            old_price=p["old_price"], icon=p["icon"], color=p["color"], badge=p["badge"],
            rating=p["rating"], reviews=p["reviews"], stock=p["stock"],
            description_tr=p["description_tr"], description_en=p["description_en"],
            specs_tr=dump(p["specs_tr"]), specs_en=dump(p["specs_en"]),
            options_tr=dump(p["options_tr"]), options_en=dump(p["options_en"]),
            colors_tr=dump(p["colors_tr"]), colors_en=dump(p["colors_en"]))
        for i, v in enumerate(p.get("variants", [])):
            prod.variants.append(ProductVariant(position=i, name_tr=v["name_tr"], name_en=v["name_en"], price=v["price"],
                                                old_price=v.get("old_price"), stock=v["stock"]))
        prod.sync_from_variants()
        db.session.add(prod)
    db.session.flush()
    for prod in Product.query.all():
        prod.reindex()
    db.session.commit()
    click.echo("Готово: добавлены категории и товары.")
    seed_home.callback()


DEFAULT_BANNERS = [
    ("s1", "blue", "phone", "catalog/phones"), ("s2", "purple", "laptop", "catalog/laptops"), ("s3", "green", "buds", "catalog/audio")]


@app.cli.command("seed-home")
def seed_home():
    """Создать 3 стартовых слайда на главной (только если слайдов ещё нет)."""
    if Banner.query.count():
        click.echo("Слайды уже есть, пропускаю.")
        return
    for i, (k, theme, icon, link) in enumerate(DEFAULT_BANNERS):
        b = Banner(position=i, theme=theme, icon=icon, link=link)
        for li, lang in enumerate(LANGS):
            setattr(b, f"tag_{lang}", K[f"{k}_tag"][li])
            setattr(b, f"title_{lang}", K[f"{k}_h"][li])
            setattr(b, f"text_{lang}", K[f"{k}_p"][li].format(free=config.FREE_DELIVERY_FROM))
            setattr(b, f"cta_{lang}", K[f"{k}_cta"][li])
        db.session.add(b)
    db.session.commit()
    click.echo("Готово: добавлены стартовые слайды.")


@app.cli.command("create-admin")
@click.argument("email")
@click.argument("name")
def create_admin(email, name):
    """Создать администратора или, если такой e-mail уже есть, сделать его администратором и сменить пароль."""
    pw = click.prompt("Пароль", hide_input=True, confirmation_prompt=True)
    if len(pw) < 8:
        raise click.ClickException("Пароль слишком короткий: нужно минимум 8 символов.")
    u = User.query.filter_by(email=email.lower()).first()
    created = u is None
    if created:
        u = User(email=email.lower(), name=name)
        db.session.add(u)
    u.is_admin = True
    u.set_password(pw)
    db.session.commit()
    click.echo(("Администратор создан." if created else "Пароль обновлён, пользователь — администратор.")
               + f" Вход: /{config.ADMIN_PATH}/")


if __name__ == "__main__":
    app.run(debug=True)
