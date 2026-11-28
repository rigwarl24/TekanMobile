"""Админка: слайдер, товары на главной, настройки сайта."""
import re

from flask import flash, redirect, render_template, request, url_for

import config
import notify
import settings as site_settings
from admin import admin_required, bp, remove_image, save_image
from admin_i18n import A
from models import Banner, HomeItem, Product, Setting, db

SECTIONS = [("hit", "sec_hit"), ("new", "sec_new"), ("sale", "sec_sale")]
SECTION_LIMIT = 10


# ───────── слайдер: слайд = фото + ссылка ─────────
def _clean_link(raw):
    """Ссылка слайда: путь внутри сайта (catalog/phones) или полный адрес http(s). Иначе None."""
    link = (raw or "").strip()[:255]
    if not link or re.fullmatch(r"https?://[^\s<>\"']+", link) or re.fullmatch(r"[A-Za-z0-9/_\-.?=&%#+]+", link):
        return link
    return None                     # «javascript:…», пробелы, кавычки и т.п. не принимаем


@bp.route("/banners")
@admin_required
def banners():
    return render_template("admin/banners.html", items=Banner.query.order_by(Banner.position, Banner.id).all())


@bp.post("/banners/add")
@admin_required
def banner_add():
    link = _clean_link(request.form.get("link"))
    if link is None:
        flash(A("e_link"), "error")
        return redirect(url_for("admin.banners"))
    files = request.files
    if not (files.get("image") and files["image"].filename and files.get("image_mobile") and files["image_mobile"].filename):
        flash(A("e_slide_two_photos"), "error")
        return redirect(url_for("admin.banners"))
    image = image_mobile = None
    try:
        image = save_image(files.get("image"), dest=config.BANNER_DIR, max_px=2000)
        image_mobile = save_image(files.get("image_mobile"), dest=config.BANNER_DIR, max_px=1200)
    except ValueError as e:
        remove_image(image, config.BANNER_DIR)
        flash(str(e), "error")
        return redirect(url_for("admin.banners"))
    pos = (db.session.query(db.func.max(Banner.position)).scalar() or 0) + 1
    db.session.add(Banner(position=pos, image=image, image_mobile=image_mobile, link=link, active=True))
    db.session.commit()
    flash(A("f_slide_added"), "ok")
    return redirect(url_for("admin.banners"))


@bp.post("/banners/<int:bid>/save")
@admin_required
def banner_save(bid):
    """Изменить ссылку слайда и (необязательно) заменить фото для компьютера и/или телефона."""
    b = db.get_or_404(Banner, bid)
    link = _clean_link(request.form.get("link"))
    if link is None:
        flash(A("e_link"), "error")
        return redirect(url_for("admin.banners") + f"#b{b.id}")
    image = image_mobile = None
    try:
        image = save_image(request.files.get("image"), dest=config.BANNER_DIR, max_px=2000)
        image_mobile = save_image(request.files.get("image_mobile"), dest=config.BANNER_DIR, max_px=1200)
    except ValueError as e:
        remove_image(image, config.BANNER_DIR)
        flash(str(e), "error")
        return redirect(url_for("admin.banners") + f"#b{b.id}")
    if image:
        remove_image(b.image, config.BANNER_DIR)
        b.image = image
    if image_mobile:
        remove_image(b.image_mobile, config.BANNER_DIR)
        b.image_mobile = image_mobile
    b.link = link
    db.session.commit()
    flash(A("f_slide_saved"), "ok")
    return redirect(url_for("admin.banners") + f"#b{b.id}")


@bp.post("/banners/<int:bid>/delete")
@admin_required
def banner_delete(bid):
    b = db.get_or_404(Banner, bid)
    remove_image(b.image, config.BANNER_DIR)
    remove_image(b.image_mobile, config.BANNER_DIR)
    db.session.delete(b)
    db.session.commit()
    flash(A("f_slide_deleted"), "ok")
    return redirect(url_for("admin.banners"))


@bp.post("/banners/<int:bid>/toggle")
@admin_required
def banner_toggle(bid):
    b = db.get_or_404(Banner, bid)
    b.active = not b.active
    db.session.commit()
    flash(A("f_slide_shown") if b.active else A("f_slide_hidden"), "ok")
    return redirect(url_for("admin.banners") + f"#b{b.id}")


def _move(items, obj, direction):
    """Поменять объект местами с соседом, позиции пересчитываются подряд."""
    for i, x in enumerate(items):
        x.position = i
    i = items.index(obj)
    j = i - 1 if direction == "up" else i + 1
    if 0 <= j < len(items):
        items[i].position, items[j].position = items[j].position, items[i].position
    db.session.commit()


@bp.post("/banners/<int:bid>/move")
@admin_required
def banner_move(bid):
    b = db.get_or_404(Banner, bid)
    _move(Banner.query.order_by(Banner.position, Banner.id).all(), b, request.form.get("dir"))
    return redirect(url_for("admin.banners") + f"#b{b.id}")


# ───────── товары на главной: Хиты продаж, Новинки, Скидки ─────────
def _init_key(section):
    return f"home_init_{section}"


def section_initialized(section):
    """Список блока уже настраивался в админке (тогда пустой блок на сайте остаётся пустым)."""
    return db.session.get(Setting, _init_key(section)) is not None


def _ensure_lists():
    """При первом открытии страницы автоматический подбор блоков превращается в обычный список,
    чтобы администратор видел ровно те товары, что показаны на сайте, и мог их менять."""
    from app import auto_queries
    auto = None
    changed = False
    for key, _ in SECTIONS:
        if section_initialized(key):
            continue
        if not HomeItem.query.filter_by(section=key).count():
            auto = auto or auto_queries()
            for i, p in enumerate(auto[key].limit(5).all()):
                db.session.add(HomeItem(section=key, product_id=p.id, position=i))
        db.session.add(Setting(key=_init_key(key), value_tr="1", value_en=""))
        changed = True
    if changed:
        db.session.commit()


@bp.route("/home")
@admin_required
def home():
    _ensure_lists()
    products = Product.query.order_by(Product.name).all()
    sections = []
    for key, title in SECTIONS:
        rows = [r for r in HomeItem.query.filter_by(section=key).order_by(HomeItem.position, HomeItem.id) if r.product]
        taken = {r.product_id for r in rows}
        sections.append({"key": key, "title": title, "rows": rows,
                         "candidates": [p for p in products if p.id not in taken]})
    return render_template("admin/home.html", sections=sections, products=products, limit=SECTION_LIMIT)


def _section_back(section):
    return redirect(url_for("admin.home") + "#" + (section or ""))


@bp.post("/home/add")
@admin_required
def home_add():
    section, pid = request.form.get("section"), request.form.get("product_id", type=int)
    if section not in dict(SECTIONS) or not pid or not db.session.get(Product, pid):
        flash(A("e_choose_product"), "error")
    elif HomeItem.query.filter_by(section=section).count() >= SECTION_LIMIT:
        flash(A("e_section_full", n=SECTION_LIMIT), "error")
    elif HomeItem.query.filter_by(section=section, product_id=pid).first():
        flash(A("e_already_in_section"), "info")
    else:
        pos = (db.session.query(db.func.max(HomeItem.position)).filter_by(section=section).scalar() or 0) + 1
        db.session.add(HomeItem(section=section, product_id=pid, position=pos))
        db.session.commit()
        flash(A("f_section_added"), "ok")
    return _section_back(section)


@bp.post("/home/<int:hid>/replace")
@admin_required
def home_replace(hid):
    """Заменить товар в этой строке блока на другой (место в списке сохраняется)."""
    h = db.get_or_404(HomeItem, hid)
    pid = request.form.get("product_id", type=int)
    if not pid or not db.session.get(Product, pid):
        flash(A("e_choose_product"), "error")
    elif pid != h.product_id and HomeItem.query.filter_by(section=h.section, product_id=pid).first():
        flash(A("e_already_in_section"), "info")
    else:
        h.product_id = pid
        db.session.commit()
        flash(A("f_section_replaced"), "ok")
    return _section_back(h.section)


@bp.post("/home/<int:hid>/remove")
@admin_required
def home_remove(hid):
    h = db.get_or_404(HomeItem, hid)
    section = h.section
    db.session.delete(h)
    db.session.commit()
    flash(A("f_section_removed"), "ok")
    return _section_back(section)


@bp.post("/home/<int:hid>/move")
@admin_required
def home_move(hid):
    h = db.get_or_404(HomeItem, hid)
    items = HomeItem.query.filter_by(section=h.section).order_by(HomeItem.position, HomeItem.id).all()
    _move(items, h, request.form.get("dir"))
    return _section_back(h.section)


# ───────── настройки сайта ─────────
@bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        site_settings.save_form(request.form)
        flash(A("f_settings_saved"), "ok")
        return redirect(url_for("admin.settings"))
    rows = site_settings.load_rows()
    vals = {}
    for key, (_, _, kind, _) in site_settings.ALL.items():
        r = rows.get(key)
        if kind in ("two", "twotext"):
            vals[key] = ((r.value_tr if r and r.value_tr else site_settings.default(key, 0)),
                         (r.value_en if r and r.value_en else site_settings.default(key, 1)))
        else:
            vals[key] = (r.value_tr if r and r.value_tr else site_settings.default(key, 0), "")
    return render_template("admin/settings.html", groups=site_settings.FIELDS, vals=vals,
                           wa_on=notify.enabled(), wa_provider=notify.provider())


@bp.post("/settings/test-whatsapp")
@admin_required
def test_whatsapp():
    ok, info = notify.send_whatsapp("✅ TekanMobile: test mesajı / test message")
    flash((A("f_wa_sent") if ok else A("f_wa_failed")) + info, "ok" if ok else "error")
    return redirect(url_for("admin.settings"))
