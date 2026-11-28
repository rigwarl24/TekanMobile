"""Админ-панель: /admin или свой адрес из ADMIN_PATH (доступна только пользователям с is_admin=1, создаются командой flask create-admin).

Язык панели (турецкий или английский) выбирает сам администратор переключателем TR | EN, выбор хранится в cookie.
Все тексты панели: admin_i18n.py.
"""
import json
import os
import re
import secrets
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import urlparse

from PIL import Image, ImageOps, UnidentifiedImageError

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

import config
import notify
import textutil
from admin_i18n import A, ADMIN_LANGS
from models import Category, Order, OrderItem, Product, ProductImage, ProductVariant, Subscriber, User, db

Image.MAX_IMAGE_PIXELS = 40_000_000     # защита от «бомб» (огромных картинок)

bp = Blueprint("admin", __name__, url_prefix="/" + config.ADMIN_PATH)

# подписи берутся из admin_i18n.py по ключу (второй элемент)
STATUSES = [("new", "st_new"), ("confirmed", "st_confirmed"), ("shipped", "st_shipped"),
            ("done", "st_done"), ("cancelled", "st_cancelled")]
STATUS_KEYS = dict(STATUSES)
BADGES = [("", "badge_none"), ("new", "badge_new"), ("hit", "badge_hit")]
ICONS = [("phone", "ic_phone"), ("laptop", "ic_laptop"), ("tablet", "ic_tablet"), ("watch", "ic_watch"), ("buds", "ic_buds"),
         ("head", "ic_head"), ("speaker", "ic_speaker"), ("charger", "ic_charger"), ("case", "ic_case"), ("bank", "ic_bank"),
         ("gamepad", "ic_gamepad"), ("home", "ic_home"), ("sparkle", "ic_sparkle"), ("camera", "ic_camera"), ("monitor", "ic_monitor"),
         ("keyboard", "ic_keyboard"), ("tv", "ic_tv"), ("vacuum", "ic_vacuum"), ("dryer", "ic_dryer"), ("drone", "ic_drone")]
RESERVED_SLUGS = {"all", "sale", "new", "best"}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
ORDERS_PER_PAGE = 20


# ───────── язык панели ─────────
@bp.before_request
def admin_lang():
    """Язык панели из cookie admin_lang (по умолчанию турецкий). Он же влияет на формат цен и названия категорий."""
    lang = request.cookies.get("admin_lang")
    g.lang = lang if lang in ADMIN_LANGS else "tr"


@bp.context_processor
def admin_globals():
    return dict(a=A, alang=g.lang, admin_langs=ADMIN_LANGS)


@bp.route("/lang/<code>")
def set_lang(code):
    if code not in ADMIN_LANGS:
        abort(404)
    resp = redirect(_back(url_for("admin.dashboard")))
    resp.set_cookie("admin_lang", code, max_age=60 * 60 * 24 * 365, samesite="Lax", httponly=True)
    return resp


def _back(default):
    """Адрес возврата только внутри сайта."""
    target = request.args.get("next") or request.form.get("next") or ""
    u = urlparse(target)
    if target.startswith("/") and not target.startswith("//") and not u.netloc and not u.scheme:
        return target
    return default


def admin_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not g.user:
            return redirect(url_for("login", next=request.path))
        if not g.user.is_admin:
            abort(404)
        return view(*a, **kw)
    return wrapped


# ───────── разбор текстовых полей формы ─────────
def parse_specs(text):
    """Строки «Название: значение» → [[название, значение], ...]"""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if ":" not in line:
            raise ValueError(A("e_specs_colon", line=line))
        k, v = line.split(":", 1)
        out.append([k.strip(), v.strip()])
    return out


def parse_options(text):
    """Строки «Название: вариант1, вариант2» → {название: [варианты]}"""
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if ":" not in line:
            raise ValueError(A("e_options_colon", line=line))
        k, v = line.split(":", 1)
        vals = [x.strip() for x in v.split(",") if x.strip()]
        if not k.strip() or not vals:
            raise ValueError(A("e_options_incomplete", line=line))
        out[k.strip()] = vals
    return out


def parse_colors(text):
    """Строки «Название: #aabbcc» → [[название, #aabbcc], ...]"""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        k, _, v = line.rpartition(":")
        if not k.strip() or not HEX_RE.match(v.strip()):
            raise ValueError(A("e_colors_format", line=line))
        out.append([k.strip(), v.strip()])
    return out


def fmt_specs(raw): return "\n".join(f"{k}: {v}" for k, v in json.loads(raw))
def fmt_options(raw): return "\n".join(f"{k}: {', '.join(v)}" for k, v in json.loads(raw).items())
def fmt_colors(raw): return "\n".join(f"{k}: {v}" for k, v in json.loads(raw))


# ───────── загрузка фото ─────────
def save_image(file, dest=None, max_px=1200):
    """Проверить, уменьшить и сохранить фото как WEBP со случайным именем. Возвращает имя файла."""
    dest = dest or config.UPLOAD_DIR
    if not file or not file.filename:
        return None
    try:
        img = Image.open(file.stream)
        fmt = img.format
        img.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise ValueError(A("e_img_not_image"))
    if fmt not in ("JPEG", "PNG", "WEBP"):
        raise ValueError(A("e_img_format"))
    img = ImageOps.exif_transpose(img)
    img.thumbnail((max_px, max_px))
    img = img.convert("RGBA" if (img.mode == "P" or "A" in img.mode) else "RGB")
    name = f"{secrets.token_hex(8)}.webp"
    os.makedirs(dest, exist_ok=True)
    img.save(os.path.join(dest, name), "WEBP", quality=85, method=4)
    return name


def remove_image(name, dest=None):
    if not name or os.path.basename(name) != name:
        return
    path = os.path.join(dest or config.UPLOAD_DIR, name)
    if os.path.isfile(path):
        os.remove(path)


@bp.after_request
def admin_headers(resp):
    resp.headers["Cache-Control"] = "no-store"          # страницы админки не сохраняются в кэше браузера
    resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resp


# ───────── обзор: счётчики и заказы ─────────
@bp.route("/")
@admin_required
def dashboard():
    week = datetime.utcnow() - timedelta(days=7)
    customers = User.query.filter(User.is_admin.is_(False))
    stats = [
        ("stat_products", Product.query.filter(Product.created_at >= week).count(), Product.query.count()),
        ("stat_orders", Order.query.filter(Order.created_at >= week).count(), Order.query.count()),
        ("stat_subscribers", Subscriber.query.filter(Subscriber.created_at >= week).count(), Subscriber.query.count()),
        ("stat_customers", customers.filter(User.created_at >= week).count(), customers.count()),
    ]
    st = request.args.get("status", "")
    oid = request.args.get("order", type=int)
    q = Order.query
    if oid:                                   # ссылка из WhatsApp-уведомления: один заказ
        q = q.filter(Order.id == oid)
    elif st in STATUS_KEYS:
        q = q.filter_by(status=st)
    pag = q.order_by(Order.id.desc()).paginate(page=max(1, request.args.get("page", 1, type=int) or 1),
                                               per_page=ORDERS_PER_PAGE, error_out=False)
    counts = dict(db.session.query(Order.status, db.func.count(Order.id)).group_by(Order.status).all())
    emails = {u.id: u.email for u in User.query.filter(User.id.in_({o.user_id for o in pag.items if o.user_id}))} if pag.items else {}
    wa = {o.id: (notify.customer_link(o, "tr"), notify.customer_link(o, "en")) for o in pag.items}
    return render_template("admin/index.html", stats=stats, pag=pag, statuses=STATUSES, status_keys=STATUS_KEYS,
                           current=st, single=oid, counts=counts, emails=emails, wa=wa)


@bp.post("/orders/<int:oid>/status")
@admin_required
def order_status(oid):
    o = db.get_or_404(Order, oid)
    new = request.form.get("status")
    if new in STATUS_KEYS and new != o.status:
        o.status = new
        db.session.commit()
        flash(A("f_order_status", id=o.id, status=A(STATUS_KEYS[new])), "ok")
    return redirect(_back(url_for("admin.dashboard")) + f"#o{o.id}")


# ───────── товары ─────────
def product_search(q):
    """Поиск как на сайте: без учёта регистра и турецких букв, по названию, бренду, категории и вариантам.
    Также находит товар по артикулу (TM-00012) или номеру (12)."""
    query = Product.query
    m = re.fullmatch(r"(?:tm-?)?0*(\d{1,7})", q.strip().lower())
    toks = textutil.tokens(q)
    if not toks:
        return query.filter(db.false()) if q else query
    cond = db.and_(*[Product.search_text.like(textutil.like_escape(t), escape="\\") for t in toks])
    if m:
        cond = db.or_(cond, Product.id == int(m.group(1)))
    return query.filter(cond)


PRODUCT_SORTS = {"new": ("sort_new", (Product.created_at.desc(), Product.id.desc())),
                 "old": ("sort_old", (Product.created_at.asc(), Product.id.asc())),
                 "price_asc": ("sort_price_asc", (Product.price.asc(), Product.id.desc())),
                 "price_desc": ("sort_price_desc", (Product.price.desc(), Product.id.desc())),
                 "name": ("sort_name", (Product.name.asc(),))}


@bp.route("/products")
@admin_required
def products():
    """Все товары карточками. Поиск, фильтр по категории (основная = вместе с подкатегориями) и сортировка."""
    q = request.args.get("q", "").strip()[:80]
    sort = request.args.get("sort", "new")
    if sort not in PRODUCT_SORTS:
        sort = "new"
    cat_id = request.args.get("cat", type=int)
    cat = db.session.get(Category, cat_id) if cat_id else None
    query = product_search(q)
    if cat:
        query = query.filter(Product.category_id.in_(cat.tree_ids))
    items = query.order_by(*PRODUCT_SORTS[sort][1]).all()
    return render_template("admin/products.html", items=items, q=q, sort=sort, sorts=PRODUCT_SORTS, cat=cat,
                           cats=category_list(), total=Product.query.count(), filtered=bool(q or cat))


def product_values(p):
    return {
        "name": p.name, "brand": p.brand, "category_id": str(p.category_id), "price": str(p.price),
        "old_price": str(p.old_price or ""), "in_stock": "1" if p.stock > 0 else "", "badge": p.badge, "rating": str(p.rating),
        "reviews": str(p.reviews), "icon": p.icon, "color": p.color,
        "description_tr": p.description_tr, "description_en": p.description_en,
        "specs_tr": fmt_specs(p.specs_tr), "specs_en": fmt_specs(p.specs_en),
        "options_tr": fmt_options(p.options_tr), "options_en": fmt_options(p.options_en),
        "colors_tr": fmt_colors(p.colors_tr), "colors_en": fmt_colors(p.colors_en),
    }


EMPTY_PRODUCT = {"name": "", "brand": "", "category_id": "", "price": "", "old_price": "", "in_stock": "1", "badge": "",
                 "rating": "0", "reviews": "0", "icon": "phone", "color": "#8d8f94", "description_tr": "", "description_en": "",
                 "specs_tr": "", "specs_en": "", "options_tr": "", "options_en": "", "colors_tr": "", "colors_en": ""}
MAX_IMAGES = 8
VARIANT_ROWS = 6


def pad_rows(rows):
    """Добавить пустые строки в таблицу вариантов: минимум 6 строк и 2 свободные."""
    rows = list(rows)
    target = max(VARIANT_ROWS, len(rows) + 2)
    while len(rows) < target:
        rows.append({"id": "", "name_tr": "", "name_en": "", "price": "", "old_price": "", "avail": True})
    return rows


def variant_rows(p):
    return pad_rows({"id": v.id, "name_tr": v.name_tr, "name_en": v.name_en, "price": v.price,
                     "old_price": v.old_price or "", "avail": v.stock > 0} for v in (p.variants if p else []))


def parse_variants(form):
    """Строки вариантов из формы → (список словарей, ошибки). Пустые строки пропускаются.
    Наличие хранится в поле stock: 1 = в наличии, 0 = нет (количество не ведётся)."""
    out, errors = [], []
    cols = [form.getlist(k) for k in ("v_id", "v_name_tr", "v_name_en", "v_price", "v_old", "v_avail")]
    for n, (vid, ntr, nen, pr, old, av) in enumerate(zip(*cols), 1):
        ntr, nen, pr, old = ntr.strip(), nen.strip(), pr.strip(), old.strip()
        if not (ntr or nen or pr or old):
            continue
        try:
            price = int(pr)
            oldp = int(old) if old else None
            if price < 1 or not ntr:
                raise ValueError
        except ValueError:
            errors.append(A("e_variant_row", n=n))
            continue
        if oldp is not None and oldp <= price:
            errors.append(A("e_variant_old", n=n))
            continue
        out.append({"id": int(vid) if vid.isdigit() else None, "name_tr": ntr[:80], "name_en": (nen or ntr)[:80],
                    "price": price, "old_price": oldp, "stock": 1 if av == "1" else 0})
    return out, errors


@bp.route("/products/new", methods=["GET", "POST"])
@bp.route("/products/<int:pid>/edit", methods=["GET", "POST"])
@admin_required
def product_form(pid=None):
    p = db.get_or_404(Product, pid) if pid else None
    f = product_values(p) if p else dict(EMPTY_PRODUCT)
    vrows = variant_rows(p)
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in EMPTY_PRODUCT}
        errors, data = [], {}
        variants, verr = parse_variants(request.form)
        errors += verr
        vrows = pad_rows({"id": i["id"] or "", "name_tr": i["name_tr"], "name_en": i["name_en"], "price": i["price"],
                          "old_price": i["old_price"] or "", "avail": i["stock"] > 0} for i in variants)
        if variants:
            cheapest = min(variants, key=lambda v: v["price"])
            data["price"], data["old_price"] = cheapest["price"], cheapest["old_price"]
            data["stock"] = 1 if any(v["stock"] for v in variants) else 0
        else:
            try:
                data["price"] = int(f["price"])
                if data["price"] < 1: raise ValueError
            except ValueError:
                errors.append(A("e_price"))
            try:
                data["old_price"] = int(f["old_price"]) if f["old_price"] else None
                if data["old_price"] is not None and data.get("price") and data["old_price"] <= data["price"]:
                    errors.append(A("e_old_price_gt"))
            except ValueError:
                errors.append(A("e_old_price_num"))
            data["stock"] = 1 if f["in_stock"] == "1" else 0
        try:
            data["reviews"] = max(0, int(f["reviews"] or 0))
            data["rating"] = min(5.0, max(0.0, float(f["rating"].replace(",", ".") or 0)))
        except ValueError:
            errors.append(A("e_rating"))
        if len(f["name"]) < 2: errors.append(A("e_name"))
        if not f["brand"]: errors.append(A("e_brand"))
        cat = db.session.get(Category, int(f["category_id"])) if f["category_id"].isdigit() else None
        if not cat: errors.append(A("e_category"))
        if f["badge"] not in [b[0] for b in BADGES]: f["badge"] = ""
        if f["icon"] not in [i[0] for i in ICONS]: f["icon"] = "phone"
        if not HEX_RE.match(f["color"]): errors.append(A("e_icon_color"))
        try:
            data["specs_tr"], data["specs_en"] = parse_specs(f["specs_tr"]), parse_specs(f["specs_en"])
            data["options_tr"], data["options_en"] = parse_options(f["options_tr"]), parse_options(f["options_en"])
            data["colors_tr"], data["colors_en"] = parse_colors(f["colors_tr"]), parse_colors(f["colors_en"])
        except ValueError as e:
            errors.append(str(e))

        # фото: удаляемые, порядок, новые
        del_ids = {int(x) for x in request.form.getlist("img_del") if x.isdigit()}
        kept = [i for i in (p.images if p else []) if i.id not in del_ids]
        uploads = [u for u in request.files.getlist("images") if u and u.filename]
        if len(kept) + len(uploads) > MAX_IMAGES:
            errors.append(A("e_too_many_photos", max=MAX_IMAGES, kept=len(kept), new=len(uploads)))
            uploads = []
        new_files = []
        if not errors:
            try:
                for u in uploads:
                    new_files.append(save_image(u))
            except ValueError as e:
                errors.append(str(e))
        if errors:
            for e in errors: flash(e, "error")
            for n in new_files: remove_image(n)
        else:
            if p is None:
                p = Product()
                db.session.add(p)
            p.name, p.brand, p.category = f["name"][:200], f["brand"][:60], cat
            p.price, p.old_price, p.stock = data["price"], data["old_price"], data["stock"]
            p.badge = f["badge"]
            p.rating, p.reviews, p.icon, p.color = data["rating"], data["reviews"], f["icon"], f["color"]
            p.description_tr, p.description_en = f["description_tr"], f["description_en"]
            for k in ("specs", "options", "colors"):
                for l in ("tr", "en"):
                    setattr(p, f"{k}_{l}", json.dumps(data[f"{k}_{l}"], ensure_ascii=False))

            # варианты: обновляем существующие, добавляем новые, убираем пропавшие
            existing = {v.id: v for v in p.variants}
            keep_ids = set()
            for pos, v in enumerate(variants):
                row = existing.get(v["id"])
                if row is None:
                    row = ProductVariant()
                    p.variants.append(row)
                row.position, row.name_tr, row.name_en = pos, v["name_tr"], v["name_en"]
                row.price, row.old_price, row.stock = v["price"], v["old_price"], v["stock"]
                keep_ids.add(row.id)
            for vid, row in existing.items():
                if vid not in keep_ids:
                    p.variants.remove(row)

            # фото
            removed_files = []
            if p.image and not p.images:               # старое одиночное фото → галерея
                p.images.append(ProductImage(filename=p.image, position=0))
                p.image = None
            for im in list(p.images):
                if im.id in del_ids:
                    removed_files.append(im.filename)
                    p.images.remove(im)
                else:
                    try:
                        im.position = int(request.form.get(f"img_pos_{im.id}", im.position))
                    except ValueError:
                        pass
            base = max([i.position for i in p.images] + [0]) + 1
            for k, name in enumerate(new_files):
                p.images.append(ProductImage(filename=name, position=base + k))
            db.session.flush()
            p.sync_from_variants()
            p.reindex()
            db.session.commit()
            for n in removed_files: remove_image(n)
            flash(A("f_product_saved"), "ok")
            return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html", p=p, f=f, cats=category_list(),
                           badges=BADGES, icons=ICONS, vrows=vrows, max_images=MAX_IMAGES)


@bp.post("/products/<int:pid>/delete")
@admin_required
def product_delete(pid):
    p = db.get_or_404(Product, pid)
    files = [i.filename for i in p.images] + ([p.image] if p.image else [])

    def unlist():
        """Товар есть в заказах: не удаляем (заказы ссылаются на него), а снимаем с продажи."""
        p = db.session.get(Product, pid)
        p.stock = 0
        for v in p.variants:
            v.stock = 0
        db.session.commit()
        flash(A("f_product_in_orders"), "info")

    # проверяем явно: SQLite не следит за связями сам, MySQL ответил бы IntegrityError
    if OrderItem.query.filter_by(product_id=pid).first():
        unlist()
        return redirect(_back(url_for("admin.products")))
    try:
        db.session.delete(p)
        db.session.commit()
        for n in files: remove_image(n)
        flash(A("f_product_deleted"), "ok")
    except IntegrityError:
        db.session.rollback()
        unlist()
    return redirect(_back(url_for("admin.products")))


# ───────── категории ─────────
def category_list():
    """Категории деревом: основная, затем её подкатегории. Возвращает [(категория, уровень)]."""
    tops = Category.query.filter(Category.parent_id.is_(None)).order_by(Category.position, Category.id).all()
    out = []
    for t in tops:
        out.append((t, 0))
        out += [(c, 1) for c in t.children]
    return out


@bp.route("/categories")
@admin_required
def categories():
    cats = category_list()
    counts = {c.id: Product.query.filter_by(category_id=c.id).count() for c, _ in cats}
    tops = [c for c, lvl in cats if lvl == 0]
    return render_template("admin/categories.html", cats=cats, counts=counts, icons=ICONS, tops=tops)


@bp.post("/categories/save")
@admin_required
def category_save():
    cid = request.form.get("id", type=int)
    c = db.get_or_404(Category, cid) if cid else None
    name_tr, name_en = request.form.get("name_tr", "").strip(), request.form.get("name_en", "").strip()
    icon = request.form.get("icon", "phone")
    pos = request.form.get("position", 0, type=int)
    if not name_tr or not name_en:
        flash(A("e_cat_names"), "error")
        return redirect(url_for("admin.categories"))
    # родитель: только основная категория (два уровня), не сама категория и не та, у которой есть подкатегории
    parent_id = request.form.get("parent_id", type=int)
    parent = db.session.get(Category, parent_id) if parent_id else None
    if parent and (parent.parent_id or (c and parent.id == c.id) or (c and c.children)):
        flash(A("e_cat_parent"), "error")
        return redirect(url_for("admin.categories"))
    new_img = None
    try:
        new_img = save_image(request.files.get("image"), config.CATEGORY_DIR, 160)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("admin.categories"))
    if c is None:
        slug = request.form.get("slug", "").strip().lower()
        if not re.match(r"^[a-z0-9-]{2,50}$", slug) or slug in RESERVED_SLUGS:
            remove_image(new_img, config.CATEGORY_DIR)
            flash(A("e_cat_slug"), "error")
            return redirect(url_for("admin.categories"))
        if Category.query.filter_by(slug=slug).first():
            remove_image(new_img, config.CATEGORY_DIR)
            flash(A("e_cat_slug_taken"), "error")
            return redirect(url_for("admin.categories"))
        c = Category(slug=slug)
        db.session.add(c)
    c.name_tr, c.name_en, c.position = name_tr[:100], name_en[:100], pos
    c.icon = icon if icon in [i[0] for i in ICONS] else "phone"
    c.parent = parent
    if new_img or request.form.get("image_del"):
        remove_image(c.image, config.CATEGORY_DIR)
        c.image = new_img
    db.session.flush()
    for prod in Product.query.filter_by(category_id=c.id):      # поиск учитывает название категории
        prod.reindex()
    db.session.commit()
    flash(A("f_cat_saved"), "ok")
    return redirect(url_for("admin.categories"))


@bp.post("/categories/<int:cid>/delete")
@admin_required
def category_delete(cid):
    c = db.get_or_404(Category, cid)
    if Product.query.filter_by(category_id=c.id).count():
        flash(A("e_cat_has_products"), "error")
    elif c.children:
        flash(A("e_cat_has_children"), "error")
    else:
        remove_image(c.image, config.CATEGORY_DIR)
        db.session.delete(c)
        db.session.commit()
        flash(A("f_cat_deleted"), "ok")
    return redirect(url_for("admin.categories"))


import admin_site  # noqa: E402,F401  (слайдер, товары на главной, настройки)
