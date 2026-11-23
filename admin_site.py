"""Админка: слайдер, товары на главной, настройки сайта."""
from flask import flash, redirect, render_template, request, url_for

import config
import notify
import settings as site_settings
from admin import ICONS, admin_required, bp, remove_image, save_image
from models import Banner, HomeItem, Product, db

THEMES = [("blue", "Синий"), ("purple", "Фиолетовый"), ("green", "Зелёный"), ("dark", "Тёмный")]
SECTIONS = [("hit", "Хиты продаж"), ("sale", "Скидки"), ("new", "Новинки")]
SECTION_LIMIT = 10
BANNER_FIELDS = ["tag_tr", "tag_en", "title_tr", "title_en", "text_tr", "text_en", "cta_tr", "cta_en", "link"]


# ───────── слайдер ─────────
@bp.route("/banners")
@admin_required
def banners():
    return render_template("admin/banners.html", items=Banner.query.order_by(Banner.position, Banner.id).all())


@bp.route("/banners/new", methods=["GET", "POST"])
@bp.route("/banners/<int:bid>/edit", methods=["GET", "POST"])
@admin_required
def banner_form(bid=None):
    b = db.get_or_404(Banner, bid) if bid else None
    f = {k: getattr(b, k) for k in BANNER_FIELDS} if b else {k: "" for k in BANNER_FIELDS}
    f.update(theme=b.theme if b else "blue", icon=b.icon if b else "phone", active=(b.active if b else True))
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in BANNER_FIELDS}
        f.update(theme=request.form.get("theme", "blue"), icon=request.form.get("icon", "phone"), active=bool(request.form.get("active")))
        errors = []
        if not f["title_tr"] or not f["title_en"]:
            errors.append("Укажите заголовок на турецком и английском.")
        if f["theme"] not in [x[0] for x in THEMES]: f["theme"] = "blue"
        if f["icon"] not in [x[0] for x in ICONS]: f["icon"] = "phone"
        if f["link"] and not (f["link"].startswith(("http://", "https://")) or "://" not in f["link"]):
            errors.append("Ссылка: путь внутри сайта (catalog/phones) или полный адрес https://…")
        new_image = None
        try:
            new_image = save_image(request.files.get("image"), dest=config.BANNER_DIR, max_px=2000)
        except ValueError as e:
            errors.append(str(e))
        if errors:
            for e in errors: flash(e, "error")
            remove_image(new_image, config.BANNER_DIR)
        else:
            if b is None:
                b = Banner(position=(db.session.query(db.func.max(Banner.position)).scalar() or 0) + 1)
                db.session.add(b)
            for k in BANNER_FIELDS:
                setattr(b, k, f[k][:400])
            b.theme, b.icon, b.active = f["theme"], f["icon"], f["active"]
            if new_image:
                remove_image(b.image, config.BANNER_DIR)
                b.image = new_image
            elif request.form.get("remove_image") and b.image:
                remove_image(b.image, config.BANNER_DIR)
                b.image = None
            db.session.commit()
            flash("Слайд сохранён.", "ok")
            return redirect(url_for("admin.banners"))
    return render_template("admin/banner_form.html", b=b, f=f, themes=THEMES, icons=ICONS)


@bp.post("/banners/<int:bid>/delete")
@admin_required
def banner_delete(bid):
    b = db.get_or_404(Banner, bid)
    remove_image(b.image, config.BANNER_DIR)
    db.session.delete(b)
    db.session.commit()
    flash("Слайд удалён.", "ok")
    return redirect(url_for("admin.banners"))


@bp.post("/banners/<int:bid>/toggle")
@admin_required
def banner_toggle(bid):
    b = db.get_or_404(Banner, bid)
    b.active = not b.active
    db.session.commit()
    flash("Слайд включён." if b.active else "Слайд скрыт с сайта.", "ok")
    return redirect(url_for("admin.banners"))


def _move(model, items, obj, direction):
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
    _move(Banner, Banner.query.order_by(Banner.position, Banner.id).all(), b, request.form.get("dir"))
    return redirect(url_for("admin.banners"))


# ───────── товары на главной ─────────
def _auto(section):
    from app import auto_queries
    return auto_queries()[section].limit(5).all()


@bp.route("/home")
@admin_required
def home():
    q = request.args.get("q", "").strip()[:80]
    sections = []
    for key, title in SECTIONS:
        rows = HomeItem.query.filter_by(section=key).order_by(HomeItem.position, HomeItem.id).all()
        taken = [r.product_id for r in rows]
        cand = Product.query
        if taken:
            cand = cand.filter(~Product.id.in_(taken))
        if q:
            like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            cand = cand.filter(Product.name.like(like, escape="\\"))
        sections.append({"key": key, "title": title, "rows": rows,
                         "auto": [] if rows else _auto(key),
                         "candidates": cand.order_by(Product.name).limit(300).all()})
    return render_template("admin/home.html", sections=sections, q=q, limit=SECTION_LIMIT)


@bp.post("/home/add")
@admin_required
def home_add():
    section, pid = request.form.get("section"), request.form.get("product_id", type=int)
    if section not in dict(SECTIONS) or not pid or not db.session.get(Product, pid):
        flash("Выберите товар из списка.", "error")
    elif HomeItem.query.filter_by(section=section).count() >= SECTION_LIMIT:
        flash(f"В блоке не больше {SECTION_LIMIT} товаров. Сначала уберите ненужные.", "error")
    elif HomeItem.query.filter_by(section=section, product_id=pid).first():
        flash("Этот товар уже в блоке.", "info")
    else:
        pos = (db.session.query(db.func.max(HomeItem.position)).filter_by(section=section).scalar() or 0) + 1
        db.session.add(HomeItem(section=section, product_id=pid, position=pos))
        db.session.commit()
        flash("Товар добавлен в блок.", "ok")
    return redirect(url_for("admin.home") + "#" + (section or ""))


@bp.post("/home/<int:hid>/remove")
@admin_required
def home_remove(hid):
    h = db.get_or_404(HomeItem, hid)
    section = h.section
    db.session.delete(h)
    db.session.commit()
    flash("Товар убран из блока.", "ok")
    return redirect(url_for("admin.home") + "#" + section)


@bp.post("/home/<int:hid>/move")
@admin_required
def home_move(hid):
    h = db.get_or_404(HomeItem, hid)
    items = HomeItem.query.filter_by(section=h.section).order_by(HomeItem.position, HomeItem.id).all()
    _move(HomeItem, items, h, request.form.get("dir"))
    return redirect(url_for("admin.home") + "#" + h.section)


@bp.post("/home/<section>/fill-auto")
@admin_required
def home_fill_auto(section):
    if section in dict(SECTIONS) and not HomeItem.query.filter_by(section=section).count():
        for i, p in enumerate(_auto(section)):
            db.session.add(HomeItem(section=section, product_id=p.id, position=i))
        db.session.commit()
        flash("Текущий автоматический список закреплён. Теперь его можно менять.", "ok")
    return redirect(url_for("admin.home") + "#" + section)


@bp.post("/home/<section>/clear")
@admin_required
def home_clear(section):
    if section in dict(SECTIONS):
        HomeItem.query.filter_by(section=section).delete()
        db.session.commit()
        flash("Список очищен: блок снова подбирается автоматически.", "ok")
    return redirect(url_for("admin.home") + "#" + section)


# ───────── настройки сайта ─────────
@bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        site_settings.save_form(request.form)
        flash("Настройки сохранены.", "ok")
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
    flash(("Сообщение отправлено: " if ok else "Не удалось отправить: ") + info, "ok" if ok else "error")
    return redirect(url_for("admin.settings"))
