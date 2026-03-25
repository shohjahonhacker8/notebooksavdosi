# 🗂 ENJOY SHOPPING — Loyiha tuzilishi va ishlash tartibi

## 📁 Loyiha papka tuzilishi

```
antigravity/
├── app.py                  ← 🧠 ASOSIY SERVER (barcha logika shu yerda)
├── init_db.py              ← 🗃 Ma'lumotlar bazasini yaratish
├── database.db             ← 💾 Ma'lumotlar bazasi (SQLite)
├── requirements.txt        ← 📋 Kerakli kutubxonalar
├── manage.py               ← ⚙ Boshqaruv skripti
│
├── templates/              ← 🖥 HTML sahifalar
│   ├── base.html           ← Asosiy shablon (nav, footer, chatbot)
│   ├── index.html          ← Bosh sahifa (mahsulotlar ro'yxati)
│   ├── product.html        ← Mahsulot tafsilotlari
│   ├── cart.html           ← Savatcha
│   ├── checkout.html       ← Buyurtma berish va to'lov
│   ├── order_success.html  ← Buyurtma muvaffaqiyatli
│   ├── order_status.html   ← Buyurtma holati
│   ├── 404.html            ← Sahifa topilmadi
│   └── admin/              ← Admin panel sahifalari
│       ├── base_admin.html ← Admin asosiy shablon
│       ├── login.html      ← Admin login
│       ├── dashboard.html  ← Boshqaruv paneli
│       ├── products.html   ← Mahsulotlar ro'yxati
│       ├── product_form.html ← Mahsulot qo'shish/tahrirlash
│       └── orders.html     ← Buyurtmalar boshqaruvi
│
├── static/                 ← 🎨 Statik fayllar
│   ├── css/
│   │   └── style.css       ← Barcha stillar (dark theme)
│   ├── js/
│   │   └── main.js         ← JavaScript (chatbot, OTP, cart)
│   └── uploads/            ← Yuklangan rasmlar
```

---

## 🔄 ISHLASH TARTIBI — Qadam-baqadam

### 1️⃣ Server ishga tushganda nima bo'ladi?

**Fayl: `app.py` (oxirgi qism)**

```
python app.py  ←  shu buyruq bilan server ishga tushadi
```

1. Flask ilovasi yaratiladi
2. `database.db` mavjudligi tekshiriladi (yo'q bo'lsa `init_db.py` ishga tushadi)
3. Server `http://127.0.0.1:5000` portda tinglashni boshlaydi
4. Har bir kiruvchi so'rov `app.py` dagi routelarga yo'naltiriladi

---

### 2️⃣ Foydalanuvchi bosh sahifani ochganda

**So'rov: `GET /` → `app.py` → `index()` funksiyasi**

```
Brauzer → http://127.0.0.1:5000/
         ↓
    app.py: index() funksiyasi (120-158 qator)
         ↓
    database.db dan mahsulotlar va kategoriyalar o'qiladi
         ↓
    templates/base.html + templates/index.html birlashtirilib HTML hosil bo'ladi
         ↓
    static/css/style.css — dizayn qo'shiladi
    static/js/main.js — interaktivlik qo'shiladi
         ↓
    Brauzerga tayyor sahifa yuboriladi
```

**`index()` nima qiladi:**

- Kategoriyalar ro'yxatini bazadan oladi
- Tanlangan kategoriya bo'lsa filtrlaydi
- Qidiruv so'zi bo'lsa mahsulotlarni qidiradi
- Pagination (sahifalash) qiladi
- Natijani `index.html` ga uzatadi

---

### 3️⃣ Mahsulot sahifasini ochganda

**So'rov: `GET /product/5` → `app.py` → `product_detail()` funksiyasi**

```
Brauzer → /product/5
         ↓
    app.py: product_detail(product_id=5) (160-175 qator)
         ↓
    database.db dan: mahsulot #5 ma'lumotlari + o'xshash mahsulotlar
         ↓
    templates/product.html ga uzatiladi
         ↓
    Foydalanuvchi mahsulot rasmini, narxini, tavsifini ko'radi
```

---

### 4️⃣ Savatchaga qo'shganda

**So'rov: `POST /cart/add` → `app.py` → `cart_add()` funksiyasi**

```
"Savatchaga qo'shish" tugmasi bosiladi
         ↓
    main.js: AJAX fetch() orqali POST so'rov yuboriladi (262-284 qator)
         ↓
    app.py: cart_add() (194-228 qator)
         ↓
    session['cart'] ga mahsulot ID va miqdori saqlanadi
         ↓
    JSON javob qaytadi: {success: true, cart_count: 3}
         ↓
    main.js: savatcha badge raqamini yangilaydi (sahifa yangilanmaydi!)
```

---

### 5️⃣ Buyurtma berganda (Checkout)

**So'rov: `POST /checkout` → `app.py` → `checkout_post()` funksiyasi**

```
1. Foydalanuvchi ma'lumotlarini kiritadi (ism, telefon, manzil)
         ↓
2. To'lov usulini tanlaydi (Karta yoki Naqd)
         ↓
3. Karta bo'lsa → main.js: Luhn algoritmi bilan tekshiradi (336-344 qator)
         ↓
4. "Buyurtma berish" tugmasini bosadi
         ↓
5. main.js: /api/send-otp ga POST so'rov → app.py: send_otp() (713-743 qator)
         ↓
6. Server 6 xonali tasodifiy kod generatsiya qiladi → foydalanuvchiga ko'rsatadi
         ↓
7. Foydalanuvchi kodni kiritadi → main.js: /api/verify-otp ga POST so'rov
         ↓
8. app.py: verify_otp() kodni tekshiradi (745-773 qator)
         ↓
9. Kod to'g'ri → checkout_post() yangi buyurtma database.db ga saqlanadi
         ↓
10. order_success.html sahifasiga yo'naltiriladi
```

---

### 6️⃣ AI Chatbot ishlaganda

**So'rov: `POST /api/ai-chat` → `app.py` → `ai_chat()` funksiyasi**

```
Foydalanuvchi chatbot ga "arzon telefonlar" deb yozadi
         ↓
    main.js: sendAiMessage() funksiyasi (96-111 qator)
         ↓
    fetch('/api/ai-chat', {message: "arzon telefonlar"}) — POST so'rov
         ↓
    app.py: ai_chat() funksiyasi (553-690 qator) — ASOSIY AI LOGIKA:
         ↓
    1. Matnni kichik harfga o'zgartiradi
    2. Intent detection — niyatni aniqlaydi:
       ├── "salom" → Salomlashish javob
       ├── "yetkazish" → FAQ javob
       ├── "mahsulot #5" → ID bo'yicha qidirish
       ├── "iphone va samsung" → Taqqoslash
       ├── "2 million" → Byudjet bo'yicha
       ├── "nechta" → Statistika
       ├── "arzon telefonlar":
       │     ├── "arzon" → is_cheap = True
       │     └── "telefon" → cat_id = 1 (Smartfonlar)
       │           ↓
       │     database.db dan: narx bo'yicha ASC tartibda 6 ta
       │           ↓
       │     JSON qaytaradi: {reply: "...", products: [...]}
       └── ...
         ↓
    main.js: addAiMessage() — javob va mahsulot kartalarini ko'rsatadi (57-85 qator)
```

---

### 7️⃣ Admin panel

**So'rov: `GET /admin` → `app.py` → `admin_dashboard()` funksiyasi**

```
Admin login sahifasi → /admin/login
         ↓
    Login: admin / Parol: admin123
         ↓
    app.py: admin_login() tekshiradi (380-400 qator)
         ↓
    session['admin_logged_in'] = True saqlanadi
         ↓
    /admin/dashboard ga yo'naltiriladi
         ↓
    dashboard.html: statistika ko'rsatiladi

Admin amallari:
    /admin/products      → Mahsulotlar ro'yxati
    /admin/product/add   → Yangi mahsulot qo'shish
    /admin/product/1/edit → Mahsulotni tahrirlash
    /admin/product/1/delete → Mahsulotni o'chirish
    /admin/orders        → Buyurtmalar ro'yxati
    /admin/order/1/status → Buyurtma holatini o'zgartirish
```

---

## 📂 HAR BIR FAYL NIMA QILADI

### 🧠 `app.py` — Asosiy fayl (800+ qator)

| Qator | Funksiya | Vazifasi |
|-------|----------|----------|
| 1-37 | Import va sozlamalar | Flask, SQLite, xavfsizlik kutubxonalari |
| 38-44 | `check_rate_limit()` | So'rovlar sonini cheklash (DDoS himoya) |
| 47-56 | CSRF himoya | Soxta so'rovlardan himoya |
| 61-67 | `add_security_headers()` | Xavfsizlik headerlari (XSS, Clickjacking) |
| 70-73 | `get_db()` | Ma'lumotlar bazasiga ulanish |
| 87-98 | `luhn_check()` | Karta raqamini tekshirish |
| 101-107 | `admin_required()` | Admin autentifikatsiya dekoratori |
| 120-158 | `index()` | Bosh sahifa — mahsulotlar, qidiruv, filter |
| 160-175 | `product_detail()` | Mahsulot tafsilotlari sahifasi |
| 178-258 | Cart funksiyalari | Savatcha: ko'rish, qo'shish, yangilash, o'chirish |
| 261-349 | Checkout | Buyurtma berish va to'lov |
| 380-406 | Admin login/logout | Admin kirish/chiqish |
| 408-550 | Admin CRUD | Mahsulotlar va buyurtmalarni boshqarish |
| 553-690 | `ai_chat()` | AI chatbot — 15+ xususiyat |
| 713-773 | OTP tizimi | SMS tasdiqlash kodni yuborish va tekshirish |
| 777-779 | 404 handler | Sahifa topilmadi |

---

### 🗃 `init_db.py` — Ma'lumotlar bazasi

| Qism | Vazifasi |
|------|----------|
| IMAGES dict | 10 kategoriya uchun 25 tadan Unsplash rasm URL lari |
| PRODUCT_TEMPLATES | Har bir kategoriya uchun mahsulot nomlari va tavsiflari |
| `generate_products()` | 500 ta mahsulot generatsiya qiladi |
| `init_db()` | Jadvallarni yaratadi, admin foydalanuvchi va kategoriyalar qo'shadi |

---

### 🎨 `static/css/style.css` — Dizayn

| Qism | Vazifasi |
|------|----------|
| `:root` | Ranglar va o'zgaruvchilar (dark theme) |
| `.header, .nav` | Bosh sahifa navigatsiyasi |
| `.product-card` | Mahsulot kartalari (hover effekt) |
| `.ai-*` | AI chatbot widgeti dizayni |
| `.otp-*` | OTP modal oynasi |
| `.cart-*` | Savatcha dizayni |
| `.admin-*` | Admin panel dizayni |
| `@media` | Responsive — mobil uchun moslashuv |

---

### ⚡ `static/js/main.js` — JavaScript (420+ qator)

| Qator | Funksiya | Vazifasi |
|-------|----------|----------|
| 16-28 | Secret Admin | Logo 5 marta bosilsa → admin page |
| 30-113 | AI Chatbot | Xabar yuborish, javob olish, typing animation |
| 57-85 | `addAiMessage()` | Chatbot xabar bubble va mahsulot card |
| 115-259 | OTP tizimi | 6 ta input, timer, send/verify |
| 261-284 | AJAX Cart | Sahifa yangilanmasdan savatchaga qo'shish |
| 294-309 | Quantity (+/-) | Miqdor tugmalari |
| 311-322 | Payment toggle | Karta/Naqd tanlov |
| 324-358 | Card validation | Karta raqam formatlash + Luhn + tur aniqlash |
| 379-389 | Phone format | Telefon raqam +998 formatida |
| 411-419 | Scroll animation | Mahsulot kartalari animatsiyasi |

---

### 🖥 `templates/` — HTML sahifalar

| Fayl | Vazifasi |
|------|----------|
| `base.html` | **ASOSIY SHABLON** — navbar, footer, chatbot, OTP modal. Barcha sahifalar shudan meros oladi |
| `index.html` | Bosh sahifa — hero section, kategoriya filter, mahsulotlar grid |
| `product.html` | Mahsulot sahifasi — rasm, tavsif, narx, savatchaga qo'shish, o'xshash mahsulotlar |
| `cart.html` | Savatcha — mahsulotlar ro'yxati, miqdor +/-, jami narx |
| `checkout.html` | Checkout — ism, telefon, manzil, to'lov usuli, karta preview |
| `order_success.html` | Buyurtma muvaffaqiyatli — rahmat xabari |
| `order_status.html` | Buyurtma holati — kuzatish |
| `404.html` | Sahifa topilmadi — xato sahifa |

### Admin sahifalar

| Fayl | Vazifasi |
|------|----------|
| `admin/base_admin.html` | Admin asosiy shablon — sidebar nav |
| `admin/login.html` | Admin kirish formasi |
| `admin/dashboard.html` | Dashboard — statistika (buyurtmalar, mahsulotlar, tushum) |
| `admin/products.html` | Mahsulotlar jadval ko'rinishida |
| `admin/product_form.html` | Mahsulot qo'shish/tahrirlash formasi (rasm yuklash) |
| `admin/orders.html` | Buyurtmalar ro'yxati va statusni o'zgartirish |

---

### 💾 `database.db` — Ma'lumotlar bazasi jadvallari

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   users      │    │  categories  │    │   products   │
├──────────────┤    ├──────────────┤    ├──────────────┤
│ id           │    │ id           │←──→│ id           │
│ username     │    │ name         │    │ name         │
│ password     │    │ icon         │    │ price        │
│ is_admin     │    └──────────────┘    │ description  │
└──────────────┘                        │ category_id  │
                                        │ stock        │
┌──────────────┐    ┌──────────────┐    │ image_url    │
│   orders     │    │ order_items  │    │ image        │
├──────────────┤    ├──────────────┤    └──────────────┘
│ id           │←──→│ id           │
│ customer_name│    │ order_id     │
│ phone        │    │ product_id   │
│ address      │    │ quantity     │
│ total        │    │ price        │
│ payment      │    └──────────────┘
│ status       │
│ created_at   │
└──────────────┘
```

---

## 🔗 XULOSA — Hammasi qanday bog'langan

```
Foydalanuvchi brauzeri
        ↕
   main.js (Frontend logika)
        ↕ (HTTP so'rovlar)
   app.py (Backend logika)
        ↕ (SQL so'rovlar)
   database.db (Ma'lumotlar)
        ↕
   templates/ (HTML sahifalar) + style.css (dizayn)
```

**Asosiy oqim:** Brauzer → JavaScript → Flask (Python) → SQLite → HTML → Brauzer
