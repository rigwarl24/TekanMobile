"""Тексты интерфейса сайта на двух языках.

Формат:  'ключ': ('турецкий', 'английский'),
Так нельзя забыть перевод: у каждого ключа обязательно две версии.
В шаблонах:  {{ t('add_to_cart') }}    с параметрами:  {{ t('pcs', n=12) }}
Чтобы поменять любой текст на сайте, найдите ключ здесь и отредактируйте.
"""

LANGS = ("tr", "en")
DEFAULT_LANG = "tr"

K = {
    # ── шапка, меню, подвал ──
    "site_title": ("TekanMobile — Kuzey Kıbrıs'ta teknoloji mağazası", "TekanMobile — electronics store in Northern Cyprus"),
    "site_desc": ("Akıllı telefon, dizüstü bilgisayar, tablet ve aksesuarlar garantiyle. Kuzey Kıbrıs'ın her yerine teslimat.",
                  "Smartphones, laptops, tablets and accessories with warranty. Delivery across Northern Cyprus."),
    "strip_delivery": ("📍 Lefkoşa · Girne · Gazimağusa — Kuzey Kıbrıs'ın her yerine teslimat", "📍 Lefkoşa · Girne · Gazimağusa — delivery across Northern Cyprus"),
    "strip_hours": ("Pzt–Cmt 09:00–19:00", "Mon–Sat 09:00–19:00"),
    "home": ("Ana sayfa", "Home"),
    "home_aria": ("TekanMobile — ana sayfa", "TekanMobile — home"),
    "search": ("Ara", "Search"),
    "search_placeholder": ("Ara: iPhone, Samsung, kulaklık…", "Search: iPhone, Samsung, headphones…"),
    "account_nav": ("Hesap", "Account"),
    "sign_in": ("Giriş", "Log in"),
    "wishlist": ("Favoriler", "Wishlist"),
    "cart": ("Sepet", "Cart"),
    "categories": ("Kategoriler", "Categories"),
    "nav_new": ("Yeni ürünler", "New arrivals"),
    "nav_sale": ("İndirimler %", "Sale %"),
    "footer_about": ("Akıllı telefon, dizüstü bilgisayar ve aksesuarlar garantiyle. Kuzey Kıbrıs'ta teknoloji mağazası.",
                     "Smartphones, laptops and accessories with warranty. An electronics store in Northern Cyprus."),
    "footer_shop": ("Mağaza", "Shop"),
    "footer_customers": ("Müşteriler için", "For customers"),
    "footer_contacts": ("İletişim", "Contact"),
    "footer_city": ("Lefkoşa, Kuzey Kıbrıs", "Lefkoşa, Northern Cyprus"),
    "my_orders": ("Siparişlerim", "My orders"),
    "rights": ("© 2026 TekanMobile. Tüm hakları saklıdır.", "© 2026 TekanMobile. All rights reserved."),
    "prices_in": ("Fiyatlar {cur} cinsindendir", "Prices are in {cur}"),
    "language": ("Dil", "Language"),

    # ── главная ──
    "hero_aria": ("Kampanyalar", "Promotions"),
    "s1_tag": ("Yeni · iPhone 16 Pro", "New · iPhone 16 Pro"),
    "s1_h": ("Titanyum. Hız. Yeni nesil kamera.", "Titanium. Speed. Next-level camera."),
    "s1_p": ("Lefkoşa ve Girne'de stokta. 2 yıl garanti ve 12 aya kadar taksit.", "In stock in Lefkoşa and Girne. 2-year warranty and up to 12 months installments."),
    "s1_cta": ("Telefonlara bak", "Shop smartphones"),
    "s2_tag": ("%20'ye varan indirim", "Up to 20% off"),
    "s2_h": ("Okul ve iş için tabletler ve dizüstü bilgisayarlar", "Tablets and laptops for study and work"),
    "s2_p": ("MacBook, IdeaPad, iPad ve Galaxy Tab özel fiyatlarla.", "MacBook, IdeaPad, iPad and Galaxy Tab at special prices."),
    "s2_cta": ("Dizüstü seç", "Choose a laptop"),
    "s3_tag": ("Kablosuz ses", "Wireless sound"),
    "s3_h": ("AirPods, Sony, JBL tek adreste", "AirPods, Sony, JBL in one place"),
    "s3_p": ("Gürültü engellemeli kulaklık ve hoparlörler. {free} TL üzeri ücretsiz teslimat.", "Noise-cancelling headphones and speakers. Free delivery over {free} TL."),
    "s3_cta": ("Ses ürünleri", "Browse audio"),
    "perk1_t": ("Hızlı teslimat", "Fast delivery"), "perk1_d": ("Kuzey Kıbrıs'ın her yerine", "Across Northern Cyprus"),
    "perk2_t": ("Resmi garanti", "Official warranty"), "perk2_d": ("24 aya kadar", "Up to 24 months"),
    "perk3_t": ("Taksit", "Installments"), "perk3_d": ("12 aya kadar", "Up to 12 months"),
    "perk4_t": ("Destek", "Support"), "perk4_d": ("WhatsApp ve telefon", "WhatsApp and phone"),
    "best_sellers": ("Çok satanlar", "Best sellers"),
    "all_products_arrow": ("Tüm ürünler →", "All products →"),
    "all_sale_arrow": ("Tüm indirimler →", "All deals →"),
    "all_new_arrow": ("Tüm yeni ürünler →", "All new arrivals →"),
    "no_products_yet": ("Henüz ürün yok.", "No products yet."),
    "promo1_h": ("Takas: eski telefonunuz değerlendirilsin", "Trade-in: get credit for your old phone"),
    "promo1_p": ("Ücretsiz değerlendirme, yeni cihazda 15.000 TL'ye kadar indirim.", "Free appraisal and up to 15,000 TL off a new device."),
    "promo1_cta": ("Daha fazla bilgi", "Learn more"),
    "promo2_h": ("6 ay %0 taksit", "0% installments for 6 months"),
    "promo2_p": ("Dizüstü ve tabletlerde. Başvuru 10 dakika.", "On laptops and tablets. Application takes 10 minutes."),
    "promo2_cta": ("Ürünleri seç", "Choose a product"),
    "deals": ("İndirimler", "Deals"),
    "new_arrivals": ("Yeni ürünler", "New arrivals"),
    "brands": ("Markalar", "Brands"),
    "news_h": ("İndirim ve yeniliklerden e-postayla haberdar olun", "Get deals and news by email"),
    "news_p": ("Haftada bir, spam yok.", "Once a week, no spam."),
    "your_email": ("E-posta adresiniz", "Your email"),
    "subscribe": ("Abone ol", "Subscribe"),

    # ── карточка товара и каталог ──
    "badge_new": ("Yeni", "New"),
    "add_to_cart": ("Sepete ekle", "Add to cart"),
    "out_of_stock": ("Stokta yok", "Out of stock"),
    "wish_add": ("Favorilere ekle", "Add to wishlist"),
    "wish_remove": ("Favorilerden çıkar", "Remove from wishlist"),
    "rating": ("Puan", "Rating"),
    "pcs": ("{n} ürün", "{n} items"),
    "sort": ("Sıralama", "Sort by"),
    "sort_pop": ("Popülerliğe göre", "Popularity"),
    "sort_asc": ("Önce en ucuz", "Price: low to high"),
    "sort_desc": ("Önce en pahalı", "Price: high to low"),
    "sort_new": ("En yeniler", "Newest"),
    "show": ("Göster", "Apply"),
    "nothing_found": ("Hiçbir şey bulunamadı. Başka bir arama deneyin veya", "Nothing found. Try a different search or"),
    "open_catalog": ("tüm kataloğu açın", "browse the full catalog"),
    "pages": ("Sayfalar", "Pages"),
    "title_all": ("Tüm ürünler", "All products"),
    "title_sale": ("İndirimler", "Deals"),
    "title_new": ("Yeni ürünler", "New arrivals"),
    "results_for": ("Sonuçlar: «{q}»", "Results for “{q}”"),
    "search_crumb": ("Arama", "Search"),

    # ── страница товара ──
    "reviews_n": ("{n} yorum", "{n} reviews"),
    "sku": ("Ürün kodu", "SKU"),
    "brand": ("Marka", "Brand"),
    "model": ("Model", "Model"),
    "in_stock": ("Stokta", "In stock"),
    "installment": ("Taksit: ayda {amount} × 12", "Installments: {amount} per month × 12"),
    "color": ("Renk", "Color"),
    "qty": ("Adet", "Quantity"),
    "buy_now": ("Hemen al", "Buy now"),
    "in_wishlist": ("Favorilerde", "In your wishlist"),
    "deliv1": ("Kuzey Kıbrıs'ın her yerine 1–2 günde teslimat. {free} TL üzeri ücretsiz.", "Delivery across Northern Cyprus in 1–2 days. Free over {free} TL."),
    "deliv2": ("Mağazadan teslim: Lefkoşa, Girne, Gazimağusa.", "Store pickup: Lefkoşa, Girne, Gazimağusa."),
    "deliv3": ("Resmi garanti: {w}.", "Official warranty: {w}."),
    "default_warranty": ("12 ay", "12 months"),
    "tab_specs": ("Özellikler", "Specifications"),
    "tab_desc": ("Açıklama", "Description"),
    "tab_reviews": ("Yorumlar ({n})", "Reviews ({n})"),
    "desc_extra": ("Online sipariş verin veya mağazamıza gelin: Kuzey Kıbrıs'ın her yerine teslimat, ödeme teslimatta.",
                   "Order online or visit our store: delivery across Northern Cyprus, payment on delivery."),
    "reviews_stub": ("Müşteri yorumları burada görünecek.", "Customer reviews will appear here."),
    "similar": ("Benzer ürünler", "Similar products"),

    # ── корзина и заказ ──
    "cart_title": ("Sepet", "Cart"),
    "cart_empty": ("Sepetiniz boş.", "Your cart is empty."),
    "go_catalog": ("Kataloğa git", "Go to catalog"),
    "per_unit": ("{price} / adet", "{price} each"),
    "less": ("Azalt", "Decrease"), "more": ("Artır", "Increase"),
    "remove": ("Kaldır", "Remove"),
    "your_order": ("Siparişiniz", "Your order"),
    "items": ("Ürünler", "Items"),
    "delivery": ("Teslimat", "Delivery"),
    "free": ("ücretsiz", "free"),
    "from_price": ("{price}'den", "from {price}"),
    "till_free": ("Ücretsiz teslimata kalan: {amount}", "Left until free delivery: {amount}"),
    "checkout": ("Siparişi tamamla", "Checkout"),
    "continue_shopping": ("Alışverişe devam et", "Continue shopping"),
    "checkout_title": ("Sipariş", "Order"),
    "full_name": ("Ad Soyad", "Full name"),
    "phone": ("Telefon (WhatsApp)", "Phone (WhatsApp)"),
    "receive": ("Teslim şekli", "Delivery method"),
    "courier": ("Kurye", "Courier"),
    "pickup": ("Mağazadan teslim (ücretsiz)", "Store pickup (free)"),
    "courier_note": ("Kurye: {price}, {free} TL üzeri ücretsiz. Mağazadan tesliminde şehir ve adres gerekmez.",
                     "Courier: {price}, free over {free} TL. City and address are not needed for store pickup."),
    "city": ("Şehir", "City"),
    "address": ("Adres", "Address"),
    "comment": ("Sipariş notu", "Order notes"),
    "pay_note": ("Ödeme teslimatta: nakit veya kart.", "Payment on delivery: cash or card."),
    "confirm_order": ("Siparişi onayla", "Place order"),
    "courier_delivery": ("Kurye teslimatı", "Courier delivery"),
    "total_note": ("Teslim şekline göre toplam tutar onay sayfasında görünecek.", "The final total for your delivery method is shown on the confirmation page."),
    "order_title": ("Sipariş №{id}", "Order №{id}"),
    "order_accepted": ("Teşekkürler! {id} numaralı sipariş alındı", "Thank you! Order №{id} has been received"),
    "we_will_call": ("Siparişi onaylamak için {phone} numarasından sizinle iletişime geçeceğiz.", "We will contact you at {phone} to confirm your order."),
    "total": ("Toplam", "Total"),
    "courier_to": ("Kurye: {city}, {address}", "Courier: {city}, {address}"),
    "pickup_short": ("Mağazadan teslim", "Store pickup"),
    "back_home": ("Ana sayfaya dön", "Back to home"),

    # ── аккаунт ──
    "login_title": ("Giriş yap", "Log in"),
    "email": ("E-posta", "Email"),
    "password": ("Şifre", "Password"),
    "no_account": ("Hesabınız yok mu?", "No account yet?"),
    "register_link": ("Kayıt olun", "Sign up"),
    "register_title": ("Kayıt ol", "Sign up"),
    "password8": ("Şifre (en az 8 karakter)", "Password (at least 8 characters)"),
    "create_account": ("Hesap oluştur", "Create account"),
    "have_account": ("Zaten hesabınız var mı?", "Already have an account?"),
    "login_link": ("Giriş yapın", "Log in"),
    "hello": ("Merhaba, {name}", "Hello, {name}"),
    "logout": ("Çıkış yap", "Log out"),
    "orders_h": ("Siparişlerim", "My orders"),
    "order_n_date": ("Sipariş №{id}", "Order №{id}"),
    "date_from": ("{date} tarihli", "from {date}"),
    "no_orders": ("Henüz sipariş yok.", "No orders yet."),
    "st_new": ("Yeni", "New"), "st_confirmed": ("Onaylandı", "Confirmed"), "st_shipped": ("Kargoya verildi", "Shipped"),
    "st_done": ("Tamamlandı", "Completed"), "st_cancelled": ("İptal edildi", "Cancelled"),
    "wishlist_empty": ("Burada henüz bir şey yok. Ürünü kaydetmek için kalbe dokunun.", "Nothing here yet. Tap the heart on a product to save it."),

    # ── ошибки и уведомления ──
    "err_404": ("Sayfa bulunamadı.", "Page not found."),
    "err_400": ("Geçersiz istek.", "Bad request."),
    "csrf_expired": ("Oturum süresi doldu. Sayfayı yenileyip tekrar deneyin.", "Your session has expired. Refresh the page and try again."),
    "to_home": ("Ana sayfaya", "To home"),
    "f_login_required": ("Devam etmek için giriş yapın.", "Please log in to continue."),
    "f_out_of_stock": ("Ürün stokta yok.", "This item is out of stock."),
    "f_added_cart": ("«{name}» sepete eklendi.", "“{name}” was added to your cart."),
    "f_wish_added": ("Favorilere eklendi.", "Added to your wishlist."),
    "f_wish_removed": ("Favorilerden çıkarıldı.", "Removed from your wishlist."),
    "f_cart_empty": ("Sepet boş.", "Your cart is empty."),
    "f_need_name": ("Adınızı yazın.", "Please enter your name."),
    "f_need_phone": ("Telefon numaranızı yazın.", "Please enter your phone number."),
    "f_need_address": ("Şehir ve teslimat adresini yazın.", "Please enter the city and delivery address."),
    "f_stock_left": ("«{name}» şu anda stokta yok. Lütfen sepetten çıkarın.", "“{name}” is currently out of stock. Please remove it from the cart."),
    "f_welcome": ("Hoş geldiniz, {name}!", "Welcome, {name}!"),
    "f_bad_login": ("E-posta veya şifre hatalı.", "Wrong email or password."),
    "f_bad_email": ("Geçersiz e-posta adresi.", "Invalid email address."),
    "f_short_pw": ("Şifre en az 8 karakter olmalı.", "The password must be at least 8 characters."),
    "f_email_taken": ("Bu e-posta ile zaten bir hesap var.", "An account with this email already exists."),
    "f_acc_created": ("Hesap oluşturuldu. Hoş geldiniz!", "Account created. Welcome!"),
    "f_logged_out": ("Çıkış yaptınız.", "You have been logged out."),
    "f_subscribed": ("Bültene abone oldunuz.", "You are subscribed to the newsletter."),
    "f_too_many": ("Çok fazla hatalı deneme. Lütfen {n} dakika sonra tekrar deneyin.", "Too many failed attempts. Please try again in {n} minutes."),
    "wa_chat": ("WhatsApp ile yazın", "Chat on WhatsApp"),
    "wa_hello": ("Merhaba, TekanMobile'dan bilgi almak istiyorum.", "Hello, I would like some information from TekanMobile."),

    # ── варианты, фильтры, заказ после входа ──
    "f_choose_variant": ("Lütfen önce bir seçenek (bellek) seçin.", "Please choose an option (memory) first."),
    "variant_legend": ("Yapılandırma", "Configuration"),
    "price_from": ("Başlangıç", "From"),
    "choose_option": ("Seçenek seç", "Choose option"),
    "order_login_note": ("Sipariş vermek için hesabınıza giriş yapmanız gerekir. Sepetiniz korunur.", "You need to log in to place an order. Your cart is kept."),
    "checkout_login": ("Giriş yap ve sipariş ver", "Log in and order"),
    "last_left": ("Son {n} adet", "Only {n} left"),
    "filters": ("Filtreler", "Filters"),
    "all_brands": ("Tüm markalar", "All brands"),
    "all_cats": ("Tüm kategoriler", "All categories"),
    "category": ("Kategori", "Category"),
    "price_range": ("Fiyat, TL", "Price, TL"),
    "price_min": ("En az", "Min"),
    "price_max": ("En çok", "Max"),
    "only_in_stock": ("Sadece stokta olanlar", "In stock only"),
    "reset": ("Sıfırla", "Reset"),
    "pay_on_delivery": ("Ödeme teslimatta veya mağazada: nakit veya kart. Online ödeme yoktur.", "Payment on delivery or in store: cash or card. There is no online payment."),
    # ── страница «О нас» ──
    "about_link": ("Hakkımızda", "About us"),
    "terms_link": ("Satış koşulları", "Terms of sale"),
    "privacy_link": ("Gizlilik politikası", "Privacy policy"),
    "about_title": ("Hakkımızda, koşullar ve gizlilik", "About us, terms and privacy"),
    "sec_about": ("Mağazamız", "Our store"),
    "sec_contact": ("Adres ve iletişim", "Address and contact"),
    "sec_delivery": ("Teslimat ve ödeme", "Delivery and payment"),
    "sec_terms": ("Satış koşulları", "Terms of sale"),
    "sec_privacy": ("Gizlilik politikası", "Privacy policy"),
    "address_lbl": ("Adres", "Address"),
    "hours_lbl": ("Çalışma saatleri", "Opening hours"),
    "open_map": ("Haritada aç", "Open on map"),
    "on_this_page": ("Bu sayfada", "On this page"),
    "addr_default": ("Lefkoşa, Kuzey Kıbrıs (tam adresi yönetim panelinden ekleyin)", "Lefkoşa, Northern Cyprus (add the full address in the admin panel)"),
    "about_default": (
        "TekanMobile, Kuzey Kıbrıs'ta akıllı telefon, tablet, dizüstü bilgisayar ve aksesuar satan bir teknoloji mağazasıdır.\n"
        "Tüm ürünler orijinaldir ve garantilidir. Siparişinizi internetten verir, kapınıza getirtir veya mağazamızdan teslim alırsınız.",
        "TekanMobile is a technology store in Northern Cyprus selling smartphones, tablets, laptops and accessories.\n"
        "All products are original and covered by warranty. Place your order online and get it delivered, or pick it up from our store."),
    "delivery_default": (
        "## Sipariş\n"
        "Sipariş vermek için hesabınıza giriş yapmanız gerekir. Siparişte teslimat adresiniz ve telefon numaranız istenir; mağazamız sizi arayarak siparişi onaylar.\n"
        "## Ödeme\n"
        "Online ödeme yoktur. Ödeme, ürünü teslim alırken veya mağazada nakit ya da kartla yapılır.\n"
        "## Teslimat\n"
        "- Kuryeyle teslimat: ücret ve ücretsiz teslimat sınırı ürün sayfasında ve sepette gösterilir.\n"
        "- Mağazadan teslim: ücretsizdir, adres gerekmez.",
        "## Ordering\n"
        "You need to be logged in to place an order. We ask for your delivery address and phone number, and the store calls you to confirm the order.\n"
        "## Payment\n"
        "There is no online payment. You pay by cash or card when you receive the product or in the store.\n"
        "## Delivery\n"
        "- Courier delivery: the fee and the free-delivery threshold are shown on the product page and in the cart.\n"
        "- Store pickup: free, no address needed."),
    "terms_default": (
        "## 1. Satıcı\n"
        "Satıcı, bu sayfadaki adres ve iletişim bölümünde belirtilen TekanMobile mağazasıdır.\n"
        "## 2. Fiyatlar ve stok\n"
        "Fiyatlar TL cinsindendir. Fiyat seçilen bellek seçeneğine göre değişebilir. Stok tek depodan karşılanır; stok bittiğinde mağaza sizinle iletişime geçer.\n"
        "## 3. Sipariş ve onay\n"
        "Sipariş, mağazanın onayıyla kesinleşir. Mağaza, stok veya fiyat hatası durumunda siparişi iptal etme hakkını saklı tutar.\n"
        "## 4. Teslimat\n"
        "Ürün, belirtilen adrese kuryeyle veya mağazadan teslim edilir. Teslimatta paketi kontrol etmenizi öneririz.\n"
        "## 5. Cayma ve iade\n"
        "Ürünü teslim aldıktan sonra 14 gün içinde, kullanılmamış ve orijinal ambalajında iade edebilirsiniz. Açılmış ve kullanılmış cihazlarda garanti koşulları geçerlidir.\n"
        "## 6. Garanti\n"
        "Ürünler üretici veya ithalatçı garantisi kapsamındadır; süre ürün sayfasında belirtilir. Arıza durumunda mağazamıza başvurun.",
        "## 1. Seller\n"
        "The seller is the TekanMobile store at the address given in the address and contact section of this page.\n"
        "## 2. Prices and stock\n"
        "Prices are in TL. The price depends on the selected memory option. Stock comes from a single warehouse; if an item runs out, the store will contact you.\n"
        "## 3. Orders and confirmation\n"
        "An order is final once the store confirms it. The store may cancel an order in case of a stock or price error.\n"
        "## 4. Delivery\n"
        "The product is delivered to the given address by courier or picked up in the store. We recommend checking the package on delivery.\n"
        "## 5. Withdrawal and returns\n"
        "You may return an unused product in its original packaging within 14 days of receiving it. Opened and used devices are covered by the warranty terms.\n"
        "## 6. Warranty\n"
        "Products are covered by the manufacturer's or importer's warranty; the period is shown on the product page. In case of a fault, contact our store."),
    "privacy_default": (
        "## Hangi bilgileri topluyoruz\n"
        "Hesap açarken ad, e-posta adresi ve şifre (şifre yalnızca şifrelenmiş olarak saklanır). Sipariş verirken telefon numarası ve teslimat adresi.\n"
        "## Bilgileri neden kullanıyoruz\n"
        "Yalnızca siparişinizi onaylamak, teslim etmek ve sizinle iletişim kurmak için. Bülten için e-posta adresinizi yalnızca siz abone olursanız kullanırız.\n"
        "## Paylaşım\n"
        "Bilgileriniz üçüncü kişilere satılmaz. Yalnızca teslimat için gerekli olduğunda ve yasal zorunluluk halinde paylaşılabilir.\n"
        "## Çerezler\n"
        "Sitede yalnızca sepetiniz, oturumunuz ve dil seçiminiz için gerekli çerezler kullanılır; reklam veya izleme çerezi yoktur.\n"
        "## Haklarınız\n"
        "Verilerinizin silinmesini veya düzeltilmesini istemek için mağazamıza e-posta ile veya telefonla başvurabilirsiniz.",
        "## What we collect\n"
        "When you create an account: your name, email address and password (the password is stored only in encrypted form). When you order: your phone number and delivery address.\n"
        "## Why we use it\n"
        "Only to confirm and deliver your order and to contact you. We use your email for the newsletter only if you subscribe.\n"
        "## Sharing\n"
        "Your data is not sold to third parties. It may be shared only when needed for delivery or required by law.\n"
        "## Cookies\n"
        "The site uses only the cookies needed for your cart, your session and your language choice; there are no advertising or tracking cookies.\n"
        "## Your rights\n"
        "To ask for your data to be corrected or deleted, contact our store by email or phone."),
    # ── меню категорий ──
    "nav_categories_btn": ("Kategoriler", "Categories"),
    "nav_best": ("Çok satanlar", "Best sellers"),
    "nav_stores": ("Mağazalarımız", "Our stores"),
    "title_best": ("Çok satanlar", "Best sellers"),
    "menu_close": ("Menüyü kapat", "Close menu"),
    "menu": ("Menü", "Menu"),
    "view_all_in": ("Tümünü gör: {name}", "View all: {name}"),
    "subcats": ("Alt kategoriler", "Subcategories"),
}
