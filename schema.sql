-- TekanMobile: схема MySQL / MariaDB (utf8mb4). Создаётся автоматически командой `flask init-db`,
-- этот файл нужен, если хотите создать таблицы вручную (например, через phpMyAdmin → Импорт).
CREATE DATABASE IF NOT EXISTS tekanmobile CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tekanmobile;

CREATE TABLE banners (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	position INTEGER NOT NULL, 
	active BOOL NOT NULL, 
	image VARCHAR(200),
	image_mobile VARCHAR(200),
	theme VARCHAR(10) NOT NULL,
	icon VARCHAR(30) NOT NULL, 
	link VARCHAR(255) NOT NULL, 
	tag_tr VARCHAR(100) NOT NULL, 
	tag_en VARCHAR(100) NOT NULL, 
	title_tr VARCHAR(200) NOT NULL, 
	title_en VARCHAR(200) NOT NULL, 
	text_tr VARCHAR(400) NOT NULL, 
	text_en VARCHAR(400) NOT NULL, 
	cta_tr VARCHAR(60) NOT NULL, 
	cta_en VARCHAR(60) NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE categories (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	slug VARCHAR(50) NOT NULL, 
	name_tr VARCHAR(100) NOT NULL, 
	name_en VARCHAR(100) NOT NULL, 
	icon VARCHAR(30) NOT NULL, 
	position INTEGER NOT NULL, 
	parent_id INTEGER, 
	image VARCHAR(200), 
	PRIMARY KEY (id), 
	UNIQUE (slug), 
	FOREIGN KEY(parent_id) REFERENCES categories (id)
);

CREATE INDEX ix_categories_parent_id ON categories (parent_id);

CREATE TABLE login_attempts (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	ip VARCHAR(64) NOT NULL, 
	email VARCHAR(190) NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_login_attempts_email ON login_attempts (email);

CREATE INDEX ix_login_attempts_ip ON login_attempts (ip);

CREATE INDEX ix_login_attempts_created_at ON login_attempts (created_at);

CREATE TABLE settings (
	`key` VARCHAR(60) NOT NULL, 
	value_tr TEXT NOT NULL, 
	value_en TEXT NOT NULL, 
	PRIMARY KEY (`key`)
);

CREATE TABLE subscribers (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	email VARCHAR(190) NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(190) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	created_at DATETIME, 
	is_admin BOOL NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

CREATE TABLE orders (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER, 
	name VARCHAR(100) NOT NULL, 
	phone VARCHAR(40) NOT NULL, 
	city VARCHAR(80) NOT NULL, 
	address VARCHAR(255) NOT NULL, 
	comment VARCHAR(500) NOT NULL, 
	delivery VARCHAR(20) NOT NULL, 
	total INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_orders_user_id ON orders (user_id);

CREATE TABLE products (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	category_id INTEGER NOT NULL, 
	brand VARCHAR(60) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	description_tr TEXT NOT NULL, 
	description_en TEXT NOT NULL, 
	price INTEGER NOT NULL, 
	old_price INTEGER, 
	stock INTEGER NOT NULL, 
	badge VARCHAR(10) NOT NULL, 
	rating FLOAT NOT NULL, 
	reviews INTEGER NOT NULL, 
	image VARCHAR(200), 
	icon VARCHAR(30) NOT NULL, 
	color VARCHAR(9) NOT NULL, 
	specs_tr TEXT NOT NULL, 
	specs_en TEXT NOT NULL, 
	options_tr TEXT NOT NULL, 
	options_en TEXT NOT NULL, 
	colors_tr TEXT NOT NULL, 
	colors_en TEXT NOT NULL, 
	search_text TEXT NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(category_id) REFERENCES categories (id)
);

CREATE INDEX ix_products_category_id ON products (category_id);

CREATE INDEX ix_products_brand ON products (brand);

CREATE TABLE home_items (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	section VARCHAR(10) NOT NULL, 
	product_id INTEGER NOT NULL, 
	position INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_home_section_product UNIQUE (section, product_id), 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
);

CREATE INDEX ix_home_items_section ON home_items (section);

CREATE TABLE order_items (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	options VARCHAR(200) NOT NULL, 
	variant_id INTEGER, 
	price INTEGER NOT NULL, 
	qty INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES orders (id) ON DELETE CASCADE, 
	FOREIGN KEY(product_id) REFERENCES products (id)
);

CREATE INDEX ix_order_items_order_id ON order_items (order_id);

CREATE TABLE product_images (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	product_id INTEGER NOT NULL, 
	filename VARCHAR(200) NOT NULL, 
	position INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
);

CREATE INDEX ix_product_images_product_id ON product_images (product_id);

CREATE TABLE product_variants (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	product_id INTEGER NOT NULL, 
	position INTEGER NOT NULL, 
	name_tr VARCHAR(80) NOT NULL, 
	name_en VARCHAR(80) NOT NULL, 
	price INTEGER NOT NULL, 
	old_price INTEGER, 
	stock INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
);

CREATE INDEX ix_product_variants_product_id ON product_variants (product_id);

CREATE TABLE wishlist (
	user_id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	created_at DATETIME, 
	PRIMARY KEY (user_id, product_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE
);
