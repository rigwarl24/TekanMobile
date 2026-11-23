"""Админ-панель: /admin или свой адрес из ADMIN_PATH (доступна только пользователям с is_admin=1, создаются командой flask create-admin)."""
import json
import os
import re
import secrets
from functools import wraps

from PIL import Image, ImageOps, UnidentifiedImageError

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

import config
from models import Category, Order, Product, ProductImage, ProductVariant, Subscriber, User, db

Image.MAX_IMAGE_PIXELS = 40_000_000     # защита от «бомб» (огромных картинок)

bp = Blueprint("admin", __name__, url_prefix="/" + config.ADMIN_PATH)

STATUSES = [("new", "Новый"), ("confirmed", "Подтверждён"), ("shipped", "Отправлен"),
            ("done", "Выполнен"), ("cancelled", "Отменён")]
STATUS_LABEL = dict(STATUSES)
BADGES = [("", "нет"), ("new", "Новинка"), ("hit", "Хит")]
ICONS = [("phone", "Телефон"), ("laptop", "Ноутбук"), ("tablet", "Планшет"), ("watch", "Часы"), ("buds", "Наушники-вкладыши"),
         ("head", "Наушники"), ("speaker", "Колонка"), ("charger", "Зарядка"), ("case", "Чехол"), ("bank", "Powerbank"),
         ("gamepad", "Геймпад"), ("home", "Умный дом"), ("sparkle", "Красота"), ("camera", "Камера"), ("monitor", "Монитор"),
         ("keyboard", "Клавиатура"), ("tv", "Телевизор"), ("vacuum", "Робот-пылесос"), ("dryer", "Фен"), ("drone", "Дрон")]
RESERVED_SLUGS = {"all", "sale", "new", "best"}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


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
            raise ValueError(f"Характеристики: в строке «{line}» нужно двоеточие «Название: значение».")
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
            raise ValueError(f"Варианты: в строке «{line}» нужно «Название: вариант1, вариант2».")
        k, v = line.split(":", 1)
        vals = [x.strip() for x in v.split(",") if x.strip()]
        if not k.strip() or not vals:
            raise ValueError(f"Варианты: строка «{line}» заполнена неполностью.")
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
            raise ValueError(f"Цвета: строка «{line}» должна быть вида «Графит: #3a3d44».")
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
        raise ValueError("Фото: файл не похож на изображение (нужен JPG, PNG или WEBP).")
    if fmt not in ("JPEG", "PNG", "WEBP"):
        raise ValueError("Фото: разрешены только JPG, PNG и WEBP.")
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


# ───────── обзор ─────────
@bp.route("/")
@admin_required
def dashboard():
    stats = {
        "new_orders": Order.query.filter_by(status="new").count(),
        "orders": Order.query.count(),
        "products": Product.query.count(),
        "users": User.query.count(),
        "subscribers": Subscriber.query.count(),
    }
    low = Product.query.filter(Product.stock <= 3).order_by(Product.stock).limit(10).all()
    latest = Order.query.order_by(Order.id.desc()).limit(5).all()
    return render_template("admin/index.html", stats=stats, low=low, latest=latest, status_label=STATUS_LABEL)


# ───────── товары ─────────
@bp.route("/products")
@admin_required
def products():
    q = request.args.get("q", "").strip()[:80]
    query = Product.query
    if q:
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.filter(Product.name.like(like, escape="\\"))
    return render_template("admin/products.html", items=query.order_by(Product.id.desc()).all(), q=q)


def product_values(p):
    return {
        "name": p.name, "brand": p.brand, "category_id": str(p.category_id), "price": str(p.price),
        "old_price": str(p.old_price or ""), "stock": str(p.stock), "badge": p.badge, "rating": str(p.rating),
        "reviews": str(p.reviews), "icon": p.icon, "color": p.color,
        "description_tr": p.description_tr, "description_en": p.description_en,
        "specs_tr": fmt_specs(p.specs_tr), "specs_en": fmt_specs(p.specs_en),
        "options_tr": fmt_options(p.options_tr), "options_en": fmt_options(p.options_en),
        "colors_tr": fmt_colors(p.colors_tr), "colors_en": fmt_colors(p.colors_en),
    }


EMPTY_PRODUCT = {"name": "", "brand": "", "category_id": "", "price": "", "old_price": "", "stock": "10", "badge": "",
                 "rating": "0", "reviews": "0", "icon": "phone", "color": "#8d8f94", "description_tr": "", "description_en": "",
                 "specs_tr": "", "specs_en": "", "options_tr": "", "options_en": "", "colors_tr": "", "colors_en": ""}
MAX_IMAGES = 8
VARIANT_ROWS = 6


def pad_rows(rows):
    """Добавить пустые строки в таблицу вариантов: минимум 6 строк и 2 свободные."""
    rows = list(rows)
    target = max(VARIANT_ROWS, len(rows) + 2)
    while len(rows) < target:
        rows.append({"id": "", "name_tr": "", "name_en": "", "price": "", "old_price": "", "stock": ""})
    return rows


def variant_rows(p):
    return pad_rows({"id": v.id, "name_tr": v.name_tr, "name_en": v.name_en, "price": v.price,
                     "old_price": v.old_price or "", "stock": v.stock} for v in (p.variants if p else []))


def parse_variants(form):
    """Строки вариантов из формы → (список словарей, ошибки). Пустые строки пропускаются."""
    out, errors = [], []
    cols = [form.getlist(k) for k in ("v_id", "v_name_tr", "v_name_en", "v_price", "v_old", "v_stock")]
    for n, (vid, ntr, nen, pr, old, st) in enumerate(zip(*cols), 1):
        ntr, nen, pr, old, st = ntr.strip(), nen.strip(), pr.strip(), old.strip(), st.strip()
        if not (ntr or nen or pr or old or st):
            continue
        try:
            price = int(pr)
            oldp = int(old) if old else None
            stock = max(0, int(st or 0))
            if price < 1 or not ntr:
                raise ValueError
        except ValueError:
            errors.append(f"Варианты, строка {n}: нужны название и цена (целое число больше нуля); старая цена и остаток — числа.")
            continue
        if oldp is not None and oldp <= price:
            errors.append(f"Варианты, строка {n}: старая цена должна быть больше цены (или оставьте пустой).")
            continue
        out.append({"id": int(vid) if vid.isdigit() else None, "name_tr": ntr[:80], "name_en": (nen or ntr)[:80],
                    "price": price, "old_price": oldp, "stock": stock})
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
        vrows = [{"id": i["id"] or "", "name_tr": i["name_tr"], "name_en": i["name_en"], "price": i["price"],
                  "old_price": i["old_price"] or "", "stock": i["stock"]} for i in variants]
        vrows = pad_rows(vrows)
        if variants:
            cheapest = min(variants, key=lambda v: v["price"])
            data["price"], data["old_price"], data["stock"] = cheapest["price"], cheapest["old_price"], sum(v["stock"] for v in variants)
        else:
            try:
                data["price"] = int(f["price"])
                if data["price"] < 1: raise ValueError
            except ValueError:
                errors.append("Цена: введите целое число больше нуля (или заполните таблицу вариантов).")
            try:
                data["old_price"] = int(f["old_price"]) if f["old_price"] else None
                if data["old_price"] is not None and data.get("price") and data["old_price"] <= data["price"]:
                    errors.append("Старая цена должна быть больше текущей (или оставьте поле пустым).")
            except ValueError:
                errors.append("Старая цена: введите целое число или оставьте пустым.")
            try:
                data["stock"] = max(0, int(f["stock"] or 0))
            except ValueError:
                errors.append("Остаток должен быть числом.")
        try:
            data["reviews"] = max(0, int(f["reviews"] or 0))
            data["rating"] = min(5.0, max(0.0, float(f["rating"].replace(",", ".") or 0)))
        except ValueError:
            errors.append("Рейтинг и число отзывов должны быть числами.")
        if len(f["name"]) < 2: errors.append("Укажите название.")
        if not f["brand"]: errors.append("Укажите бренд.")
        cat = db.session.get(Category, int(f["category_id"])) if f["category_id"].isdigit() else None
        if not cat: errors.append("Выберите категорию.")
        if f["badge"] not in [b[0] for b in BADGES]: f["badge"] = ""
        if f["icon"] not in [i[0] for i in ICONS]: f["icon"] = "phone"
        if not HEX_RE.match(f["color"]): errors.append("Цвет значка: формат #aabbcc.")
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
            errors.append(f"Фото: не больше {MAX_IMAGES} на товар (сейчас {len(kept)} + новых {len(uploads)}).")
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
            flash("Товар сохранён.", "ok")
            return redirect(url_for("admin.products"))
    return render_template("admin/product_form.html", p=p, f=f, cats=category_list(),
                           badges=BADGES, icons=ICONS, vrows=vrows, max_images=MAX_IMAGES)


@bp.post("/products/<int:pid>/delete")
@admin_required
def product_delete(pid):
    p = db.get_or_404(Product, pid)
    files = [i.filename for i in p.images] + ([p.image] if p.image else [])
    try:
        db.session.delete(p)
        db.session.commit()
        for n in files: remove_image(n)
        flash("Товар удалён.", "ok")
    except IntegrityError:
        db.session.rollback()
        p = db.session.get(Product, pid)
        p.stock = 0
        for v in p.variants:
            v.stock = 0
        db.session.commit()
        flash("Товар есть в заказах, поэтому удалить его нельзя. Остаток обнулён, показывается «Нет в наличии».", "info")
    return redirect(url_for("admin.products"))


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
        flash("Укажите название на турецком и английском.", "error")
        return redirect(url_for("admin.categories"))
    # родитель: только основная категория (два уровня), не сама категория и не та, у которой есть подкатегории
    parent_id = request.form.get("parent_id", type=int)
    parent = db.session.get(Category, parent_id) if parent_id else None
    if parent and (parent.parent_id or (c and parent.id == c.id) or (c and c.children)):
        flash("Подкатегорией можно сделать только категорию без своих подкатегорий, а родителем только основную категорию.", "error")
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
            flash("Адрес (slug): 2–50 символов, латиница, цифры и дефис; слова all, sale, new, best заняты.", "error")
            return redirect(url_for("admin.categories"))
        if Category.query.filter_by(slug=slug).first():
            remove_image(new_img, config.CATEGORY_DIR)
            flash("Категория с таким адресом уже есть.", "error")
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
    flash("Категория сохранена.", "ok")
    return redirect(url_for("admin.categories"))


@bp.post("/categories/<int:cid>/delete")
@admin_required
def category_delete(cid):
    c = db.get_or_404(Category, cid)
    if Product.query.filter_by(category_id=c.id).count():
        flash("В категории есть товары: сначала перенесите или удалите их.", "error")
    elif c.children:
        flash("У категории есть подкатегории: сначала удалите или перенесите их.", "error")
    else:
        remove_image(c.image, config.CATEGORY_DIR)
        db.session.delete(c)
        db.session.commit()
        flash("Категория удалена.", "ok")
    return redirect(url_for("admin.categories"))


# ───────── заказы ─────────
@bp.route("/orders")
@admin_required
def orders():
    st = request.args.get("status", "")
    q = Order.query
    if st in STATUS_LABEL:
        q = q.filter_by(status=st)
    return render_template("admin/orders.html", items=q.order_by(Order.id.desc()).limit(200).all(),
                           statuses=STATUSES, status_label=STATUS_LABEL, current=st)


@bp.route("/orders/<int:oid>")
@admin_required
def order(oid):
    o = db.get_or_404(Order, oid)
    import notify
    return render_template("admin/order.html", o=o, statuses=STATUSES, status_label=STATUS_LABEL,
                           wa_tr=notify.customer_link(o, "tr"), wa_en=notify.customer_link(o, "en"))


@bp.post("/orders/<int:oid>/status")
@admin_required
def order_status(oid):
    o = db.get_or_404(Order, oid)
    new = request.form.get("status")
    if new not in STATUS_LABEL or new == o.status:
        return redirect(url_for("admin.order", oid=oid))
    # при отмене возвращаем товары на склад, при «разотмене» снова списываем
    def move(i, sign):
        v = next((x for x in i.product.variants if x.id == i.variant_id), None) if i.product else None
        if v:
            v.stock = max(0, v.stock + sign * i.qty)
            i.product.sync_from_variants()
        elif i.product:
            i.product.stock = max(0, i.product.stock + sign * i.qty)
    if new == "cancelled" and o.status != "cancelled":
        for i in o.items: move(i, +1)
    elif o.status == "cancelled":
        for i in o.items: move(i, -1)
    o.status = new
    db.session.commit()
    flash(f"Статус заказа №{o.id}: {STATUS_LABEL[new]}.", "ok")
    return redirect(url_for("admin.order", oid=oid))


import admin_site  # noqa: E402,F401  (слайдер, товары на главной, настройки)
