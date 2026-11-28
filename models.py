import json
from datetime import datetime
from flask import g
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def _lang():
    try:
        return g.get("lang", "tr")
    except RuntimeError:        # вне запроса (консольные команды)
        return "tr"


def _pick(obj, base):
    """Значение поля на текущем языке; если английского нет, берём турецкий."""
    v = getattr(obj, f"{base}_{_lang()}", None)
    return v if v else getattr(obj, f"{base}_tr")


class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(50), unique=True, nullable=False)
    name_tr = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100), nullable=False, default="")
    icon = db.Column(db.String(30), nullable=False, default="phone")
    position = db.Column(db.Integer, nullable=False, default=0)
    parent_id = db.Column(db.Integer, db.ForeignKey("categories.id"), index=True)   # NULL = основная категория
    image = db.Column(db.String(200))                      # мини-картинка в static/img/categories/ (иначе рисуется значок)
    products = db.relationship("Product", back_populates="category")
    parent = db.relationship("Category", remote_side=[id], back_populates="children")
    children = db.relationship("Category", back_populates="parent", order_by="Category.position, Category.id", lazy="selectin")

    @property
    def title(self): return _pick(self, "name")

    @property
    def tree_ids(self):
        """Сама категория и её подкатегории: каталог основной категории показывает товары всех подкатегорий."""
        return [self.id] + [c.id for c in self.children]


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    brand = db.Column(db.String(60), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    description_tr = db.Column(db.Text, nullable=False, default="")
    description_en = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Integer, nullable=False)          # в лирах (TL)
    old_price = db.Column(db.Integer)                      # цена до скидки
    stock = db.Column(db.Integer, nullable=False, default=0)
    badge = db.Column(db.String(10), nullable=False, default="")   # '', 'new', 'hit', 'sale'
    rating = db.Column(db.Float, nullable=False, default=0)
    reviews = db.Column(db.Integer, nullable=False, default=0)
    image = db.Column(db.String(200))                      # файл в static/img/products/, если нет, рисуется значок
    icon = db.Column(db.String(30), nullable=False, default="phone")
    color = db.Column(db.String(9), nullable=False, default="#8d8f94")
    # Характеристики, варианты и цвета хранятся отдельно для каждого языка (JSON):
    specs_tr = db.Column(db.Text, nullable=False, default="[]")       # [["Ekran","6.3\" OLED"], ...]
    specs_en = db.Column(db.Text, nullable=False, default="[]")
    options_tr = db.Column(db.Text, nullable=False, default="{}")     # {"Bellek": ["128 GB", ...]}
    options_en = db.Column(db.Text, nullable=False, default="{}")
    colors_tr = db.Column(db.Text, nullable=False, default="[]")      # [["Grafit","#3a3d44"], ...]
    colors_en = db.Column(db.Text, nullable=False, default="[]")
    search_text = db.Column(db.Text, nullable=False, default="")   # название, бренд, категория, варианты без диакритики
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    category = db.relationship("Category", back_populates="products")
    variants = db.relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan",
                               order_by="ProductVariant.position, ProductVariant.id", lazy="selectin")
    images = db.relationship("ProductImage", back_populates="product", cascade="all, delete-orphan",
                             order_by="ProductImage.position, ProductImage.id", lazy="selectin")

    @property
    def cover(self):
        """Главное фото: первое из галереи (или старое поле image)."""
        return self.images[0].filename if self.images else self.image

    @property
    def gallery(self):
        return [i.filename for i in self.images] or ([self.image] if self.image else [])

    @property
    def price_varies(self):
        return len({v.price for v in self.variants}) > 1

    def sync_from_variants(self):
        """Если у товара есть варианты, цена «от» и общий остаток считаются по ним (склад один)."""
        if not self.variants:
            return
        cheapest = min(self.variants, key=lambda v: (v.price, v.position, v.id))
        self.price, self.old_price = cheapest.price, cheapest.old_price
        self.stock = sum(v.stock for v in self.variants)

    def reindex(self):
        from textutil import fold
        parts = [self.name, self.brand]
        if self.category:
            parts += [self.category.name_tr, self.category.name_en]
        parts += [v.name_tr for v in self.variants] + [v.name_en for v in self.variants]
        self.search_text = fold(" ".join(x for x in parts if x))

    @property
    def description(self): return _pick(self, "description")
    @property
    def specs(self): return json.loads(_pick(self, "specs"))
    @property
    def options(self): return json.loads(_pick(self, "options"))
    @property
    def colors(self): return json.loads(_pick(self, "colors"))
    @property
    def discount(self):
        return round((1 - self.price / self.old_price) * 100) if self.old_price else 0
    @property
    def sku(self): return f"TM-{self.id:05d}"


class ProductVariant(db.Model):
    """Вариант товара с собственной ценой и остатком (например память 128 / 256 / 512 GB)."""
    __tablename__ = "product_variants"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    position = db.Column(db.Integer, nullable=False, default=0)
    name_tr = db.Column(db.String(80), nullable=False)
    name_en = db.Column(db.String(80), nullable=False, default="")
    price = db.Column(db.Integer, nullable=False)
    old_price = db.Column(db.Integer)
    stock = db.Column(db.Integer, nullable=False, default=0)
    product = db.relationship("Product", back_populates="variants")

    @property
    def name(self): return _pick(self, "name")
    @property
    def discount(self):
        return round((1 - self.price / self.old_price) * 100) if self.old_price else 0


class ProductImage(db.Model):
    """Фото товара (галерея). Первое по порядку — главное."""
    __tablename__ = "product_images"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = db.Column(db.String(200), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    product = db.relationship("Product", back_populates="images")


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(190), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)

    def set_password(self, pw): self.password_hash = generate_password_hash(pw)
    def check_password(self, pw): return check_password_hash(self.password_hash, pw)


class Wishlist(db.Model):
    __tablename__ = "wishlist"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)   # NULL только у старых заказов гостей
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    comment = db.Column(db.String(500), nullable=False, default="")
    delivery = db.Column(db.String(20), nullable=False, default="courier")   # courier | pickup
    total = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="new")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)      # название на момент покупки
    options = db.Column(db.String(200), nullable=False, default="")
    variant_id = db.Column(db.Integer)                    # вариант (для возврата на склад при отмене)
    price = db.Column(db.Integer, nullable=False)
    qty = db.Column(db.Integer, nullable=False)
    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product")


class Subscriber(db.Model):
    __tablename__ = "subscribers"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(190), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Banner(db.Model):
    """Слайд на главной: фото-ссылка. image — широкое фото (компьютер, планшет), image_mobile — квадратное для телефона."""
    __tablename__ = "banners"
    id = db.Column(db.Integer, primary_key=True)
    position = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)
    image = db.Column(db.String(200))
    image_mobile = db.Column(db.String(200))              # если нет, на телефоне показывается обрезанное широкое фото
    theme = db.Column(db.String(10), nullable=False, default="blue")     # blue | purple | green | dark
    icon = db.Column(db.String(30), nullable=False, default="phone")     # значок справа, если нет фото
    link = db.Column(db.String(255), nullable=False, default="")        # catalog/phones, product/5 или https://...
    tag_tr = db.Column(db.String(100), nullable=False, default="")
    tag_en = db.Column(db.String(100), nullable=False, default="")
    title_tr = db.Column(db.String(200), nullable=False, default="")
    title_en = db.Column(db.String(200), nullable=False, default="")
    text_tr = db.Column(db.String(400), nullable=False, default="")
    text_en = db.Column(db.String(400), nullable=False, default="")
    cta_tr = db.Column(db.String(60), nullable=False, default="")
    cta_en = db.Column(db.String(60), nullable=False, default="")

    @property
    def tag(self): return _pick(self, "tag")
    @property
    def title(self): return _pick(self, "title")
    @property
    def text(self): return _pick(self, "text")
    @property
    def cta(self): return _pick(self, "cta")


class HomeItem(db.Model):
    """Товары, закреплённые вручную в блоках главной: hit (Хиты), sale (Скидки), new (Новинки)."""
    __tablename__ = "home_items"
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(10), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (db.UniqueConstraint("section", "product_id", name="uq_home_section_product"),)
    product = db.relationship("Product")


class Setting(db.Model):
    """Настройки сайта: контакты, доставка, тексты промо-блоков. Одно значение или TR+EN."""
    __tablename__ = "settings"
    key = db.Column(db.String(60), primary_key=True)
    value_tr = db.Column(db.Text, nullable=False, default="")
    value_en = db.Column(db.Text, nullable=False, default="")


class LoginAttempt(db.Model):
    """Неудачные попытки входа (защита от подбора пароля)."""
    __tablename__ = "login_attempts"
    id = db.Column(db.Integer, primary_key=True)
    ip = db.Column(db.String(64), nullable=False, index=True)
    email = db.Column(db.String(190), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
