# İstanbul Üniversitesi Mezun Takip Sistemi
## Alumni Tracking System

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.9%20%7C%203.10%20%7C%203.11-blue?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-D71F00?style=flat&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=flat&logo=docker&logoColor=white)](https://www.docker.com/)
[![Live Demo](https://img.shields.io/badge/Live-Render-164B35?style=flat&logo=render&logoColor=white)](https://alumni-6nbk.onrender.com)

Bu proje, **İstanbul Üniversitesi Web Programlama** dersi kapsamında geliştirilmekte olan **Mezun Takip Sistemi**'nin (*Alumni Tracking System*) web uygulaması ve REST API platformudur.

---

## 🌐 Live

Uygulama **Render** üzerinde canlı olarak çalışmaktadır:

- **Canlı Web Uygulaması:** [https://alumni-6nbk.onrender.com](https://alumni-6nbk.onrender.com)
- **Swagger UI (API Dokümantasyonu):** [https://alumni-6nbk.onrender.com/docs](https://alumni-6nbk.onrender.com/docs)
- **Sağlık Kontrolü (Health Check):** [https://alumni-6nbk.onrender.com/api/health](https://alumni-6nbk.onrender.com/api/health)

> [!NOTE]
> Render ücretsiz planında uygulama uzun süre istek almadığında uyku moduna geçebilir; ilk açılışta yanıt vermesi 30–50 saniye sürebilir.

---

## 📌 İçindekiler
1. [Proje Hakkında](#-proje-hakkında)
2. [Teknoloji Yığını](#-teknoloji-yığını)
3. [Katmanlı Mimari (Layered Architecture)](#-katmanlı-mimari-layered-architecture)
4. [MVC Architecture](#-mvc-architecture)
5. [Kullanıcı Modeli & Bellek İçi CRUD Servisi](#-kullanıcı-modeli--bellek-içi-crud-servisi)
6. [User Controllers (UserController & ApiUserController)](#-user-controllers-usercontroller--apiusercontroller)
7. [View Katmanı & Tam Web Kullanıcı CRUD İşlemleri (View Layer)](#-view-katmanı--tam-web-kullanıcı-crud-işlemleri-view-layer)
8. [Veri Tasarımı Dokümantasyonu (add.md)](#-veri-tasarımı-dokümantasyonu-addmd)
9. [Project Directory Structure](#-project-directory-structure)
10. [Uç Noktalar (Endpoints) & Swagger UI](#-uç-noktalar-endpoints--swagger-ui)
11. [Kimlik Doğrulama ve Güvenlik Mimarisi (Authentication & Security)](#-kimlik-doğrulama-ve-güvenlik-mimarisi-authentication--security)
12. [Dış Servisler – E-posta / Mailing Servisi (Outbound Mailing Service)](#-dış-servisler--e-posta--mailing-servisi-outbound-mailing-service)
13. [Yerel Kurulum ve Çalıştırma](#-yerel-kurulum-ve-çalıştırma)
14. [Docker ve Docker Compose ile Çalıştırma](#-docker-ve-docker-compose-ile-çalıştırma)
15. [Gelecek Aşamalar (Roadmap)](#-gelecek-aşamalar-roadmap)
16. [Database Migrations (Alembic)](#database-migrations-alembic)
17. [Factory and Seed](#factory-and-seed)
18. [CRUD Interfaces with Database Connection](#crud-interfaces-with-database-connection)
19. [Job Postings Validation & REST API](#job-postings-validation--rest-api)
20. [Observability & Error Handling](#observability--error-handling)
21. [Automated Test Results](#automated-test-results)

---

## 📖 Proje Hakkında

İstanbul Üniversitesi Mezun Takip Sistemi; mezunlar, halen eğitim gören öğrenciler ve üniversite yönetimi arasında sürdürülebilir bir bağ kurmayı amaçlar.

### Bu Aşamadaki Temel Özellikler
- **Özgün ve Modern Web Arayüzü:** İstanbul Üniversitesi kurumsal renklerine (Lacivert `#0f2744` & Altın Sarısı `#d97706`) uygun, mobil uyumlu ve temiz Jinja2 + CSS/JS arayüzü.
- **Açılış Sayfası (`/`):** Proje tanıtımı, temel modül kartları, canlı test konsolu ve hızlı bağlantılar.
- **Hakkında Sayfası (`/about`):** Ders ve proje kapsamı, katmanlı mimarinin detayları ve teknoloji tablosu.
- **Etkileşimli Swagger API Dokümantasyonu (`/docs`):** FastAPI'nin otomatik oluşturduğu OpenAPI arayüzü.
- **Alternatif Dokümantasyon (`/redoc`):** ReDoc formatında API spesifikasyonu.
- **Etkileşimli Test Paneli:** Ana sayfadan doğrudan uç noktaları test edebileceğiniz yerleşik konsol.

---

## 🛠 Teknoloji Yığını

| Alan | Teknoloji | Versiyon / Standart | Açıklama |
| :--- | :--- | :--- | :--- |
| **Backend Framework** | [FastAPI](https://fastapi.tiangolo.com) | `^0.110.0` | Yüksek performanslı asenkron Python web çatısı |
| **ASGI Web Sunucusu** | [Uvicorn](https://www.uvicorn.org) | `^0.28.0` | Hızlı ve güvenilir ASGI HTTP sunucusu |
| **Şablon Motoru** | [Jinja2](https://palletsprojects.com/p/jinja/) | `^3.1.3` | Sunucu taraflı HTML oluşturma motoru |
| **Veritabanı** | [PostgreSQL](https://www.postgresql.org) | `16-alpine` | Kurumsal seviye ilişkisel veritabanı (Compose ile hazır) |
| **ORM** | [SQLAlchemy](https://www.sqlalchemy.org) | `^2.0.28` | Tip güvenli veritabanı modelleme ve sorgu motoru |
| **Veri Doğrulama** | [Pydantic v2](https://docs.pydantic.dev/) | `^2.6.0` | Şema modelleme ve tip denetimi |
| **Konteynerizasyon** | [Docker & Compose](https://www.docker.com/) | v3.8 | Taşınabilir ve izole çalışma ortamı |

---

## 🏛 Katmanlı Mimari (Layered Architecture)

İstanbul Üniversitesi Mezun Takip Sistemi, sorumlulukların ayrılması (*Separation of Concerns*) ilkesine göre yapılandırılmış modüler bir **Katmanlı Mimari (Layered Architecture)** üzerine kuruludur. Aşağıdaki mimari dokümantasyon, kod tabanında (`app/`, `alembic/`, `scripts/`) **fiilen uygulanan** modülleri, katman sınırlarını, veri erişim yaklaşımını ve gerçek istek akışını yansıtmaktadır.

> [!NOTE]
> **Repository Katmanı Durumu:**
> Bu projede şu an için ayrı bir **Repository katmanı (`app/repositories/`) bulunmamaktadır**. Veritabanı okuma/yazma işlemleri doğrudan SQLAlchemy ORM oturumları (`app/core/database.py` → `get_db_session()` / `get_db()`) aracılığıyla **Service katmanı** (`AnnouncementService`, `RegistrationService`, `AuthService`, `AdminService`), **Middleware katmanı** (`AuthenticationMiddleware`) ve bazı **API/Web rota modülleri** (`job_posting_routes.py`, `application_routes.py`, `application_nested_routes.py`, `nested_routes.py`, `job_web_routes.py`, `web_routes.py`) içinde yürütülmektedir. Ek olarak `UserService` ve `SessionService` bellek içi (*in-memory*) sözlük yapıları kullanmaktadır.

### 🗺️ Sistem Mimarisi Diyagramı (Mermaid)

```mermaid
flowchart TD
    Client["Client / Browser / API Consumer"]

    subgraph MW["Security and Middleware Layer (app/core/)"]
        direction TB
        CSRF["1. CSRFProtectionMiddleware (Origin/Referer & CSRF Token)"]
        AuthMW["2. AuthenticationMiddleware (Session Verify, DB Role Sync, Route Guard)"]
        ReqLog["3. RequestLoggingMiddleware (UTC Timestamp, Status, Duration ms)"]
        CSRF --> AuthMW --> ReqLog
    end

    subgraph Routing["API / Routing & Controller Layer"]
        direction TB
        WebAPI["Web & Admin Routes (web_routes, job_web_routes, admin_routes)"]
        RestAPI["REST API Routes (user, announcement, job_posting, application, nested, health, test)"]
        Deps["Auth Dependencies (app/core/dependencies.py: get_current_user, require_role)"]
        Ctrls["Controllers (app/controllers/: UserController, ApiUserController, AnnouncementController, ApiAnnouncementController)"]
        WebAPI --> Deps
        RestAPI --> Deps
        WebAPI --> Ctrls
        RestAPI --> Ctrls
    end

    subgraph Schemas["Schema / Validation Layer (app/schemas/)"]
        PydSchemas["Pydantic v2 DTOs (auth, login, user, announcement, job_posting, test schemas)"]
    end

    subgraph Presentation["Presentation Layer (app/templates/ & app/static/)"]
        JinjaWeb["Jinja2 HTML Templates (base, index, dashboard, admin/*, users/*, announcements/*, job_postings/*, applications/*, 403/404/500)"]
        JinjaMail["Jinja2 Email Templates (app/templates/emails/: base_email, welcome, notification)"]
        StaticAssets["Static Assets (app/static/css, app/static/js)"]
    end

    subgraph Services["Service Layer (app/services/)"]
        direction TB
        CoreSvc["Domain & Auth Services (RegistrationService, AuthService, SessionService, AdminService, AnnouncementService, UserService, CalculatorService)"]
        MailSvc["Outbound Service (EmailService - SMTP / STARTTLS / SSL)"]
    end

    subgraph ModelsData["Model / Domain & Data Access Layer (No Repository Layer)"]
        direction TB
        ORM["SQLAlchemy ORM Models (UserDB, AnnouncementDB, JobPostingDB, ApplicationDB)"]
        Domain["Pydantic Domain Models (User, Announcement, JobPosting)"]
        DBCore["Database Session Manager (app/core/database.py: get_db_session, get_db, Base)"]
        MemStore["In-Memory Stores (UserService._users, SessionService._sessions)"]
        Alembic["Migrations & Seeding (alembic/, app/factories/, app/seeds/, scripts/)"]
    end

    subgraph Infra["Infrastructure & Configuration Layer (app/core/ & app/main.py)"]
        Config["Settings & Env Vars (app/core/config.py)"]
        Logging["Logging Config (app/core/logging_config.py -> logs/error.log)"]
        ExcHandlers["Global Exception Handlers (app/core/exceptions.py -> 404/403/500)"]
        Crypto["Password Hashing & CSRF Crypto (app/core/security.py, app/core/csrf.py)"]
    end

    PG[("PostgreSQL 16 / SQLite Test DB")]
    SMTP["External SMTP Server (Optional in Dev/Test)"]

    Client --> CSRF
    ReqLog --> WebAPI
    ReqLog --> RestAPI
    RestAPI --> PydSchemas
    WebAPI --> JinjaWeb
    WebAPI --> StaticAssets
    WebAPI --> CoreSvc
    Ctrls --> CoreSvc
    CoreSvc --> PydSchemas
    CoreSvc --> MailSvc
    MailSvc --> JinjaMail
    MailSvc --> SMTP

    CoreSvc --> ORM
    CoreSvc --> Domain
    CoreSvc --> DBCore
    CoreSvc --> MemStore
    WebAPI --> DBCore
    RestAPI --> DBCore
    AuthMW --> DBCore
    AuthMW --> CoreSvc
    DBCore --> PG
    Alembic --> PG

    CoreSvc --> Crypto
    MailSvc --> Config
    DBCore --> Config
    ExcHandlers --> JinjaWeb
    ExcHandlers --> Logging
```

---

### 🧩 Uygulama Katmanları ve Sorumlulukları

#### 1. Presentation Layer (Sunum Katmanı)
- **Konum:** `app/templates/`, `app/templates/emails/`, `app/static/`
- **Sorumluluklar:**
  - Sunucu taraflı (*server-side rendered*) Jinja2 HTML arayüzlerini üretir: genel sayfalar (`base.html`, `index.html`, `about.html`), kimlik doğrulama sayfaları (`login.html`, `register.html`), role özel kullanıcı paneli (`dashboard.html`), mezun/kullanıcı görünümleri (`users/`), duyuru sayfaları (`announcements/`), iş ilanları ve başvurular (`job_postings/`, `applications/`), yönetici paneli (`admin/*`) ve hata sayfaları (`403.html`, `404.html`, `500.html`).
  - E-posta bildirimleri için yeniden kullanılabilir HTML ve düz metin Jinja2 şablonlarını (`app/templates/emails/base_email.html`, `welcome.html`, `welcome.txt`, `notification.html`, `notification.txt`) barındırır.
  - CSS ve istemci taraflı JavaScript dosyalarını (`app/static/css/`, `app/static/js/`) `/static` yolu üzerinden sunar.
  - `base.html` üzerinden `request.state.user` durumuna bağlı dinamik ve role duyarlı navigasyon menüsünü render eder.

#### 2. API / Routing Layer & Controller Coordination (Yönlendirme ve Controller Katmanı)
- **Konum:** `app/api/` (11 rota modülü) ve `app/controllers/` (4 controller sınıfı)
- **Sorumluluklar:**
  - **Web & Admin Rotaları (`app/api/web_routes.py`, `job_web_routes.py`, `admin_routes.py`):** HTML sayfalarını, form gönderimlerini, içerik pazarlığını (HTML vs. JSON), yönlendirmeleri (`303 See Other`) ve çerez atama/silme işlemlerini yönetir.
  - **REST API Rotaları (`app/api/user_routes.py`, `announcement_routes.py`, `job_posting_routes.py`, `application_routes.py`, `nested_routes.py`, `application_nested_routes.py`, `health_routes.py`, `test_routes.py`):** JSON tabanlı CRUD ve sistem sağlık/test uç noktalarını sunar, FastAPI bağımlılıklarıyla (`get_current_user`, `require_role`) rol ve kaynak sahipliği kontrollerini uygular.
  - **Controller Koordinasyonu (`app/controllers/user_controller.py`, `api_user_controller.py`, `announcement_controller.py`, `api_announcement_controller.py`):** Kullanıcı ve duyuru rotaları ile ilgili servis katmanı arasında sunum/API yanıt zarflarını standartlaştıran delegasyon katmanı olarak görev yapar.

#### 3. Service Layer (İş Mantığı ve Dış Servisler Katmanı)
- **Konum:** `app/services/`
- **Sorumluluklar:**
  - `RegistrationService` (`registration_service.py`): Kayıt doğrulama, e-posta benzersizliği kontrolü, parola karma (PBKDF2), varsayılan `alumnus` rol ataması, PostgreSQL + `UserService` çift katmanlı yazım ve bloklamayan hoş geldiniz e-postası tetiklemesi.
  - `AuthService` (`auth_service.py`): Kimlik bilgilerini `UserDB` üzerinde doğrular, sabit zamanlı parola denetimi yapar ve `SessionService` üzerinden oturum oluşturur.
  - `SessionService` (`session_service.py`): HMAC-SHA256 imzalı sunucu taraflı oturum belirteçleri, süre takibi, oturum bazlı CSRF token üretimi ve oturum sonlandırma.
  - `AdminService` (`admin_service.py`): Gerçek zamanlı sistem istatistikleri, kullanıcı arama/filtreleme/sayfalama, rol yönetimi, kendi hesabını silme ve son yönetici koruma kalkanları, iş ilanı/başvuru/duyuru yönetim işlemleri ve yönetici terfi (`promote_user_to_admin`).
  - `AnnouncementService` (`announcement_service.py`): PostgreSQL destekli duyuru CRUD iş mantığı ve Pydantic doğrulaması.
  - `UserService` (`user_service.py`): Bellek içi (`Dict[int, User]`) kullanıcı CRUD servisi.
  - `CalculatorService` (`calculator_service.py`): Katmanlı mimari test uç noktası için hesaplama servisi.
  - `EmailService` (`email_service.py`): Harici SMTP sunucularına düz metin, HTML ve Jinja2 şablonlu e-posta gönderimi yapan yeniden kullanılabilir dış servis (*outbound service*).

#### 4. Data Access Layer (Veri Erişim Katmanı)
- **Konum:** `app/core/database.py`, `alembic/`, `app/factories/`, `app/seeds/`, `scripts/`
- **Sorumluluklar:**
  - **Oturum ve Motor Yönetimi (`app/core/database.py`):** SQLAlchemy motorunu (`get_engine`) tembel (*lazy*) olarak başlatır; PostgreSQL (`pool_pre_ping=True`) ve test ortamlarında otomatik in-memory SQLite (`StaticPool`) geçişini yönetir. Transaksiyonel `get_db_session()` bağlam yöneticisini (`commit` / `rollback` / `close`) ve FastAPI için `get_db()` bağımlılığını sağlar.
  - **Repository Katmanı Yoktur:** Projede ayrı bir `app/repositories/` katmanı **uygulanmamıştır**. SQLAlchemy sorguları:
    - Servislerde (`AnnouncementService`, `RegistrationService`, `AuthService`, `AdminService`),
    - Ara yazılımda (`AuthenticationMiddleware` içinde anlık `UserDB` rol senkronizasyonu),
    - Ve doğrudan belirli rota modüllerinde (`job_posting_routes.py`, `application_routes.py`, `application_nested_routes.py`, `nested_routes.py`, `job_web_routes.py`, `web_routes.py` dashboard sorguları) çalıştırılır.
  - **Bellek İçi Veri Erişimi:** `UserService._users` ve `SessionService._sessions` süreç içi Python sözlükleriyle çalışır.
  - **Şema Göçleri ve Veri Besleme:** `alembic/versions/` veritabanı migrasyonlarını, `app/factories/announcement_factory.py` örnek veri üretimini, `app/seeds/announcement_seed.py` ve `scripts/seed_job_postings.py` idempotent veri beslemeyi, `scripts/bootstrap_admin.py` ise ilk yönetici terfisini yürütür.

#### 5. Model / Domain Layer (Model ve Alan Katmanı)
- **Konum:** `app/models/`
- **Sorumluluklar:**
  - **SQLAlchemy ORM Modelleri:** Veritabanı tablolarını, sütun kısıtlarını ve ilişkilerini tanımlar:
    - `UserDB` (`user_db.py` → `users` tablosu)
    - `AnnouncementDB` (`announcement.py` → `announcements` tablosu, `users.id` yabancı anahtarı)
    - `JobPostingDB` (`job_posting.py` → `job_postings` tablosu)
    - `ApplicationDB` (`application.py` → `applications` tablosu, `users.id` ve `job_postings.id` yabancı anahtarları)
  - **Pydantic Alan Modelleri:** Veritabanından bağımsız veya ORM dönüştürmeli (`from_attributes=True`) varlık modellerini tanımlar: `User` (`user.py`), `Announcement` (`announcement.py`), `JobPosting` (`job_posting.py`).

#### 6. Schema / Validation Layer (Şema ve Doğrulama Katmanı)
- **Konum:** `app/schemas/` (ve `app/api/application_routes.py` içindeki satır içi şemalar)
- **Sorumluluklar:**
  - Pydantic v2 kullanarak API ve servis girdi/çıktı sözleşmelerini (DTO) doğrular, hata durumlarında otomatik `HTTP 422` üretir ve OpenAPI/Swagger şemalarını besler:
    - `auth_schemas.py` (`UserRegisterRequest` — parola karmaşıklığı ve doğrulama kuralları)
    - `login_schemas.py` (`UserLoginRequest`)
    - `user_schemas.py` (`UserCreateRequest`, `UserUpdateRequest`, `UserPatchRequest`, `UserApiResponse`, `UserListApiResponse`, `UserDeleteApiResponse`)
    - `announcement_schemas.py` (Duyuru CRUD istek/yanıt zarfları)
    - `job_posting_schemas.py` (Başlık max 120 karakter, `city` → `location` çözümlemesi ve CRUD yanıtları)
    - `test_schemas.py` (`HelloResponse`, `SumResponse`)
    - `application_routes.py` içi `ApplicationCreateRequest` ve `ApplicationUpdateRequest`.

#### 7. Infrastructure / Configuration Layer (Altyapı ve Yapılandırma Katmanı)
- **Konum:** `app/main.py`, `app/core/config.py`, `app/core/logging_config.py`, `app/core/exceptions.py`, `app/core/database.py`
- **Sorumluluklar:**
  - **Uygulama Başlatma (`app/main.py`):** FastAPI örneğini oluşturur, ara yazılımları, global hata yakalayıcıları, `/static` dosya sunumunu ve tüm 11 router'ı kaydeder.
  - **Merkezi Yapılandırma (`app/core/config.py`):** `pydantic-settings` (`Settings`) ile ortam değişkenlerini ve `.env` dosyasını okur; üretim ortamında `SECRET_KEY` güvenlik doğrulaması yapar; veritabanı URL çözümlemesini ve SMTP e-posta ayarlarını sağlar.
  - **Günlükleme (`app/core/logging_config.py`):** Standart çıktıya (`INFO`) ve `logs/error.log` dosyasına (`ERROR` / `CRITICAL` tam stack trace ile) kayıt yapan handler'ları yapılandırır.
  - **Global Hata Yönetimi (`app/core/exceptions.py`):** Web istekleri için kurumsal HTML (`403.html`, `404.html`, `500.html`), API istekleri için güvenli JSON hata zarfları döndürür; dahili izleri istemciye asla sızdırmaz.

#### 8. Security and Middleware Layer (Güvenlik ve Ara Yazılım Katmanı)
- **Konum:** `app/core/csrf_middleware.py`, `app/core/csrf.py`, `app/core/auth_middleware.py`, `app/core/middleware.py`, `app/core/security.py`, `app/core/dependencies.py`
- **Sorumluluklar:**
  - **CSRF Savunması (`csrf_middleware.py`, `csrf.py`):** Durum değiştiren isteklerde `Origin`/`Referer` kontrolü, `/login` için HMAC imzalı süreli form token'ı ve oturum çerezli isteklerde Synchronizer CSRF token doğrulaması.
  - **Merkezi Kimlik Doğrulama (`auth_middleware.py`):** Çerez veya `Authorization: Bearer` belirtecini `SessionService` ile doğrular, her istekte `UserDB` üzerinden güncel rolü senkronize ederek `request.state.user`'a bağlar, korumalı GET ve yazma rotalarını zorunlu kılar ve `/admin*` yollarında yönetici rolünü denetler.
  - **HTTP İstek Günlükleme (`middleware.py`):** Her isteğin UTC zaman damgasını, metodunu, yolunu, durum kodunu ve milisaniye süresini `app.middleware.request` logger'ına yazar.
  - **Kriptografik Yardımcılar (`security.py`):** Harici bağımlılık olmadan 100.000 iterasyonlu tuzlu PBKDF2-HMAC-SHA256 parola karma ve sabit zamanlı doğrulama.
  - **Rota Bağımlılıkları (`dependencies.py`):** `get_current_user_optional`, `get_current_user` ve `require_role(...)` ile bildirimsel yetkilendirme.

---

### 🔄 İstek Akışı (Request Flow Through the Layers)

Starlette/FastAPI `app.add_middleware(...)` çağrılarını **LIFO (son eklenen en dışta)** sırasıyla sardığı için gelen bir HTTP isteği şu sırayla işlenir:

1. **İstemci İsteği:** Tarayıcı veya API istemcisi HTTP isteğini Uvicorn ASGI sunucusuna iletir.
2. **`CSRFProtectionMiddleware` (En Dış Katman):** Güvenli metotları (`GET`, `HEAD`, `OPTIONS`, `TRACE`) doğrudan geçirir. `POST`/`PUT`/`PATCH`/`DELETE` isteklerinde `Origin`/`Referer` başlıklarını ve ilgili CSRF token'ını doğrular; geçersizse `403 Forbidden` döner.
3. **`AuthenticationMiddleware`:** `session_id` çerezini veya `Bearer` başlığını çözer, `SessionService` imzasını doğrular ve `UserDB` sorgusuyla güncel kullanıcı rolünü `request.state.user`'a yükler. Korumalı rotada oturum yoksa web istemcisini `303` ile `/login`'e yönlendirir, API istemcisine `401 JSON` döner; `/admin*` için `admin` rolü yoksa `403` döner.
4. **`RequestLoggingMiddleware`:** Zamanlayıcıyı başlatır, isteği FastAPI yönlendiricisine aktarır ve yanıt üretildiğinde durum kodu ile süreyi (`ms`) loglar.
5. **FastAPI Router, Bağımlılıklar & Şema Doğrulama:** İlgili rota (`app/api/*`) eşleşir; `Depends(get_current_user)` / `Depends(require_role(...))` yetki kontrolü ve Pydantic şema doğrulaması (`app/schemas/*`) çalışır.
6. **Controller / Service İşleme:**
   - Kullanıcı ve duyuru rotaları isteği `app/controllers/*` üzerinden `UserService` veya `AnnouncementService`'e delege eder.
   - Kayıt, giriş, çıkış ve yönetim rotaları doğrudan `RegistrationService`, `AuthService`, `SessionService`, `AdminService` ve gerektiğinde `EmailService`'i çağırır.
   - İş ilanı ve başvuru rotaları doğrudan `get_db_session()` ile SQLAlchemy ORM modellerini sorgular.
7. **Veri Erişimi & Dış Servisler:** `get_db_session()` PostgreSQL (veya testte SQLite) üzerinde transaksiyonu yürütür; e-posta gönderimi gerekiyorsa `EmailService` Jinja2 şablonunu render edip SMTP bağlantısıyla (veya yapılandırılmamışsa güvenle atlayarak) teslimatı tamamlar.
8. **Yanıt Oluşturma & Hata Yakalama:** Web rotaları `app/templates/` ile HTML sayfası, API rotaları Pydantic/JSON yanıtı döndürür. Yakalanmayan istisnalar veya `403`/`404` hataları `app/core/exceptions.py` tarafından güvenli HTML/JSON yanıtına çevrilip `logs/error.log`'a kaydedilir.

---

### 🔗 Katman Bağımlılıkları ve Etkileşim Matrisi

| Katman | Doğrudan Bağımlı Olduğu Katmanlar | Etkileşim / Mimari Notlar |
| :--- | :--- | :--- |
| **Security & Middleware (`app/core/*middleware*`, `dependencies.py`)** | Infrastructure (`config`, `database`), Service (`SessionService`), Model (`UserDB`), Presentation (`403.html`) | Gelen her isteği keser; `AuthenticationMiddleware` bayat rol riskini önlemek için `UserDB` ile doğrudan senkronize olur. |
| **API / Routing (`app/api/*`)** | Security (`dependencies`), Schema (`app/schemas/*`), Controller (`app/controllers/*`), Service (`app/services/*`), Presentation (`Jinja2Templates`), Data Access (`get_db_session` + ORM) | Kullanıcı ve duyuru rotaları Controller kullanır; Admin/Auth rotaları Service çağırır; Job Posting & Application rotaları doğrudan SQLAlchemy oturumu kullanır. |
| **Controller (`app/controllers/*`)** | Service (`UserService`, `AnnouncementService`) | İş mantığını veya veri saklamayı tekrarlamaz; yanıtları Web veya REST API formatına dönüştürür. |
| **Service (`app/services/*`)** | Data Access (`get_db_session`), Model (`app/models/*`), Schema (`auth_schemas`, `login_schemas`), Infrastructure (`config`, `security`, `csrf`), Presentation (`app/templates/emails/` — yalnızca `EmailService`) | İş kurallarını, parola karmayı, oturum yönetimini, yönetici kalkanlarını ve SMTP e-posta gönderimini kapsüller. |
| **Schema / Validation (`app/schemas/*`)** | Yalnızca Pydantic (standart kütüphane) | Üst katmanlardan bağımsız saf veri sözleşmeleridir. |
| **Model / Domain (`app/models/*`)** | Infrastructure (`Base` in `database.py`), Pydantic | ORM tablo tanımları ve alan modelleri; servislere veya rotalara bağımlı değildir. |
| **Data Access (`app/core/database.py`, `alembic/`, `seeds/`, `factories/`)** | Infrastructure (`config.py`), Model (`app/models/*`) | Ayrı bir Repository katmanı yoktur; veritabanı motoru ve oturum yaşam döngüsü merkezi olarak sağlanır. |
| **Presentation (`app/templates/`, `app/static/`)** | Rotalardan ve `EmailService`'ten aktarılan bağlam (*context*) verisi | İş mantığı veya veritabanı sorgusu içermez; Jinja2 autoescaping ile güvenli render sağlar. |

---

## 🏛 MVC Architecture

Bu proje, modern ve asenkron Python web çatısı olan **FastAPI** ile geliştirilmiştir. FastAPI, Django veya Ruby on Rails gibi geleneksel monolitik MVC (Model-View-Controller) kalıplarını zorunlu kılmak yerine, esnek, modüler ve yüksek performanslı bir **Katmanlı Mimari (Layered Architecture)** yaklaşımını benimser.

Bununla birlikte, sorumlulukların ayrılması (*Separation of Concerns*) prensibi doğrultusunda, projedeki klasör ve dosya yapısı klasik MVC mimarisinin temel kavramlarıyla doğrudan eşleştirilebilir:

### 🧩 MVC Bileşenlerinin Proje Yapısıyla İlişkisi

- **Model (`app/models/`):**  
  Veri modellerini ve veritabanı şemalarını temsil eder. SQLAlchemy ORM modelleri (`AnnouncementDB`) ve Pydantic veri modelleri (`User`, `Announcement`) bu klasör altında tanımlanır. Verinin yapısını, tabloları, sütunları, kısıtlamaları ve ilişkileri yöneten kalıcılık (persistence) katmanıdır. Ayrıntılı veri tasarımı, alan tipleri, varlık ilişkileri ve veritabanı kalıcılık stratejisi için kök dizindeki [Veri Tasarımı Dokümantasyonu (add.md)](add.md) belgesini inceleyebilirsiniz.
- **View (`app/templates/` ve `app/static/`):**  
  Kullanıcıya sunulan arayüz ve sunum katmanıdır. `app/templates/` altındaki Jinja2 HTML şablonları (`index.html`, `about.html`, `base.html`) dinamik web sayfalarını üretir; `app/static/` altındaki CSS ve JavaScript dosyaları ise arayüz stilini ve istemci taraflı etkileşimleri sağlar. REST API uç noktalarında ise istemciye döndürülen standart JSON formatı veri sunum katmanı (View) olarak işlev görür.
- **Controller (`app/controllers/`) & API Routes (`app/api/`):**  
  İstemciden gelen HTTP isteklerini (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) karşılayan, rota parametrelerini ve gövde verilerini (Pydantic şemaları) doğrulayan ve isteği uygun controller katmanına yönlendiren kontrol katmanıdır (`web_routes.py` -> `UserController`, `user_routes.py` -> `ApiUserController`, `test_routes.py`, `health_routes.py`). Rotalar doğrudan servis katmanına erişmez; tüm işlemler controller sınıfları üzerinden delege edilir.
- **Service Layer (`app/services/`):**  
  İş mantığının (Business Logic) yürütüldüğü katmandır. Rotaların (controller) hafif ve temiz kalmasını sağlayarak hesaplama, doğrulama ve iş kurallarını bağımsız olarak yürütür (örneğin `CalculatorService`, `UserService`).
- **Core / Configuration (`app/core/`):**  
  Uygulamanın merkezi ortam yapılandırmalarını (`config.py`) ve SQLAlchemy motoru ile veritabanı oturum yönetimini (`database.py`) barındıran altyapı katmanıdır.
- **Application Entry Point (`app/main.py`):**  
  FastAPI uygulamasını başlatan, ara yazılımları (middleware) ve statik dosya dizinini bağlayan, tüm API router'larını uygulamaya dahil eden ana giriş noktasıdır.

> [!NOTE]
> **Controller ve Rota Entegrasyonu (Route-to-Controller Delegation):**  
> `app/api/web_routes.py` altındaki web rotaları `UserController`'a, `app/api/user_routes.py` altındaki REST API rotaları ise `ApiUserController`'a bağlanmıştır. Rotalar doğrudan `UserService` ile temas kurmaz; tüm veri akışı ilgili controller sınıfı üzerinden yürütülür.

---

## 👤 Kullanıcı Modeli & Bellek İçi CRUD Servisi

Katmanlı mimarinin Model ve Service katmanlarını somutlaştırmak üzere bir **User Modeli** ve veritabanı bağımsız çalışan bir **Bellek İçi CRUD Servisi** hayata geçirilmiştir.

### 1. User Modeli (`app/models/user.py`)
FastAPI ve Pydantic v2 mimarisine uygun olarak `User` varlık modeli oluşturulmuştur. Temel mezun/kullanıcı bilgilerini temsil eden alanlar şunlardır:
- `id`: Benzersiz kullanıcı kimliği (`Optional[int]`, servis tarafından otomatik olarak atanır).
- `name`: Kullanıcı / mezun adı soyadı (`str`, zorunlu alan).
- `email`: Kullanıcı e-posta adresi (`str`, zorunlu alan).
- `department`: Mezun olunan veya kayıtlı olunan bölüm (`str`, zorunlu alan).
- `graduation_year`: Mezuniyet yılı (`int`, 1900-2100 aralığında geçerli).

### 2. Bellek İçi CRUD Servisi (`app/services/user_service.py`)
Kullanıcılar üzerinde temel CRUD işlemlerini gerçekleştiren `UserService` sınıfı ve fonksiyonel kısayolları tanımlanmıştır:
- `create_user(...)`: Yeni bir kullanıcı oluşturur, otomatik artan `id` değeri atar ve belleğe kaydeder.
- `get_user(user_id)`: Belirtilen `id` değerine sahip kullanıcıyı getirir (bulunamazsa `None`).
- `get_users()`: Bellekteki tüm kullanıcıları liste halinde döndürür.
- `update_user(user_id, ...)`: Belirtilen kullanıcının alanlarını günceller (bulunamazsa `None`).
- `delete_user(user_id)`: Belirtilen kullanıcıyı bellekten siler (başarılıysa `True`, bulunamazsa `False`).

Kullanıcı verileri geçici olarak bellek içinde basit bir Python veri yapısında (`Dict[int, User]`) saklanmaktadır.

### 3. Veritabanı Durumu & Gelecek Aşamalar
> [!NOTE]
> **Henüz Veritabanı Bağlantısı Kullanılmamaktadır:**  
> Bu aşamada PostgreSQL veya SQLAlchemy üzerinden herhangi bir veritabanı bağlantısı kurulmamış ve veritabanı işlemi gerçekleştirilmemiştir. Model ve servis tamamen bağımsız ve bellek içi (in-memory) çalışacak şekilde tasarlanmıştır.  
> Gerçek veritabanı entegrasyonu (PostgreSQL tabloları, Alembic migrasyonları ve SQLAlchemy ORM kalıcılığı) projenin sonraki aşamalarında eklenecektir.

---

## 🎮 User Controllers (UserController & ApiUserController)

MVC mimarisinde Controller bileşeni, kullanıcı/istemci isteklerini karşılayarak iş mantığı ve model katmanıyla aradaki koordinasyonu sağlar. Bu aşamada kullanıcı işlemleri için sorumlulukları net olarak ayrılmış iki farklı controller sınıfı hayata geçirilmiştir:

### 1. UserController (`app/controllers/user_controller.py`)
Genel ve web arayüzüne yönelik kullanıcı işlemlerini yöneten controller katmanıdır:
- **Sorumluluk Alanı:** Web/Jinja2 şablon sunumuna yönelik iş akışları, web portalı kullanıcı koordinasyonu.
- **CRUD Metotları:**
  - `create_user(...)`: Yeni kullanıcı oluşturur, web durum ve sonuç sözlüğü döner (`{"success": True, "message": "...", "user": ...}`).
  - `get_user(user_id)`: Tekil kullanıcıyı sorgular (`{"success": True, "user": ...}`). Bulunamazsa `success=False` döner.
  - `get_users()`: Tüm kullanıcıları web arayüzü listelemesine uygun olarak döner (`{"success": True, "users": [...], "count": N}`).
  - `update_user(user_id, ...)`: Kullanıcı bilgilerini günceller ve güncel sonucu döner.
  - `delete_user(user_id)`: Kullanıcıyı siler ve başarı durumunu döner.

### 2. ApiUserController (`app/controllers/api_user_controller.py`)
REST API istemcilerine (mobil uygulamalar, harici servisler veya AJAX/fetch istekleri) yönelik kullanıcı işlemlerini yöneten controller katmanıdır:
- **Sorumluluk Alanı:** JSON tabanlı RESTful API uç noktaları için girdi/çıktı biçimlendirmesi ve durum yönetimi.
- **CRUD Metotları:**
  - `create_user(...)`: API standardında serileştirilmiş JSON çıktısı döner (`{"status": "success", "data": {...}, "message": "..."}`).
  - `get_user(user_id)`: İlgili kullanıcıyı serileştirilmiş veriyle döner (`{"status": "success", "data": {...}}`); bulunamazsa hata durumunu raporlar (`{"status": "error", ...}`).
  - `get_users()`: Tüm kullanıcıları serileştirilmiş liste olarak döner (`{"status": "success", "data": [...], "count": N}`).
  - `update_user(user_id, ...)`: Kullanıcıyı günceller ve güncellenmiş API veri nesnesini döner.
  - `delete_user(user_id)`: Kullanıcıyı siler ve API başarı/hata durumunu döner.

### 3. Controller ve UserService İşbirliği (Delegation Pattern)
- **Mantık Tekrarının Önlenmesi:** Her iki controller sınıfı da veritabanı veya bellek içi veri saklama mantığını kendi içerisinde **kesinlikle tekrarlamaz**.
- **Servis Katmanına Delegasyon:** Tüm CRUD işlemleri, veri saklama ve model doğrulama adımları için doğrudan `UserService` (`app/services/user_service.py`) çağrılır.
- **Rotaların Bağımsızlığı:** HTTP rota dosyaları (`app/api/user_routes.py` ve `app/api/web_routes.py`) doğrudan `UserService`'e erişmez; istekleri controller sınıflarına (`UserController` ve `ApiUserController`) devreder.
- **Bağımsızlık & Test Edilebilirlik:** Controller'lar saf Python sınıfları olarak tasarlanmıştır ve herhangi bir veritabanı bağlantısı gerektirmeksizin birim testlerle (`tests/test_user_controller.py` ve `tests/test_api_user_controller.py`) tamamen doğrulanmıştır.

### 4. Rota ve Controller Bağlantıları (Route to Controller Mapping)

FastAPI rota modülleri, ilgili controller sınıflarına bağlanarak katmanlar arası ayrım tam olarak sağlanmıştır:

| Rota (Route) | HTTP Metodu | Sorumlu Controller | Çağrılan Metot | Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `GET` | `UserController` | `get_users()` | Ana sayfa (Landing Page) arayüzü ve mezun listesi |
| `/about` | `GET` | - | - | Proje hakkında sayfası |
| `/users` | `GET` | `UserController` | `get_users()` | Web arayüzü kullanıcı listeleme (Listings / Read) |
| `/users` | `POST` | `UserController` | `create_user()` | Web arayüzü form ile kullanıcı oluşturma (Creating / Create) |
| `/users/{id}` | `GET` | `UserController` | `get_user(id)` | Web arayüzü kullanıcı detay sayfası (Read Single) |
| `/users/{id}/edit` | `GET` | `UserController` | `get_user(id)` | Web arayüzü kullanıcı düzenleme formu sayfası |
| `/users/{id}/edit` | `POST` | `UserController` | `update_user(id, ...)` | Web formu ile kullanıcı güncelleme (Update) |
| `/users/{id}` | `PUT` | `UserController` | `update_user(id, ...)` | Web kullanıcı güncelleme (PUT / JSON & Form) |
| `/users/{id}/delete` | `POST` | `UserController` | `delete_user(id)` | Web formu ile kullanıcı silme (Delete) |
| `/users/{id}` | `DELETE` | `UserController` | `delete_user(id)` | Web kullanıcı silme (DELETE) |
| `/api/users` | `GET` | `ApiUserController` | `get_users()` | REST API: Tüm kullanıcıları listeleme |
| `/api/users` | `POST` | `ApiUserController` | `create_user(...)` | REST API: Yeni kullanıcı oluşturma (201 Created) |
| `/api/users/{id}` | `GET` | `ApiUserController` | `get_user(id)` | REST API: ID ile tekil kullanıcı sorgulama |
| `/api/users/{id}` | `PUT` | `ApiUserController` | `update_user(id, ...)` | REST API: Kullanıcı tam güncelleme |
| `/api/users/{id}` | `PATCH` | `ApiUserController` | `update_user(id, ...)` | REST API: Kullanıcı kısmi güncelleme |
| `/api/users/{id}` | `DELETE` | `ApiUserController` | `delete_user(id)` | REST API: Kullanıcı silme |

### 5. Pydantic İstek/Yanıt Şemaları (`app/schemas/user_schemas.py`)
REST API uç noktalarında tip güvenliği ve otomatik OpenAPI/Swagger dokümantasyonu için özel Pydantic şemaları tanımlanmıştır:
- `UserCreateRequest`: Yeni kullanıcı kaydı için zorunlu alanlar (`name`, `email`, `department`, `graduation_year`).
- `UserUpdateRequest`: PUT uç noktası için tam güncelleme şeması.
- `UserPatchRequest`: PATCH uç noktası için tüm alanların opsiyonel olduğu kısmi güncelleme şeması.
- `UserResponseData`: API yanıtlarında kullanıcı verisinin serileştirilmiş biçimi.
- `UserApiResponse`: Tekil kullanıcı işlemleri için standart JSON zarfı (`status`, `message`, `data`).
- `UserListApiResponse`: Çoklu kullanıcı sorguları için liste zarfı (`status`, `message`, `data`, `count`).
- `UserDeleteApiResponse`: Silme işlemi yanıt şeması (`status`, `message`).

### 6. Bellek İçi Saklama & Veritabanı Durumu
> [!NOTE]
> Proje bu aşamada halen **in-memory (bellek içi)** veri saklama yapısını (`Dict[int, User]`) kullanmaya devam etmektedir. PostgreSQL veya SQLAlchemy veritabanı bağlantısı henüz eklenmemiştir ve sonraki aşamalarda entegre edilecektir.

---

## 🖥 View Katmanı & Tam Web Kullanıcı CRUD İşlemleri (View Layer)

MVC mimarisinin **View (Görünüm)** katmanı, sunucu tarafında oluşturulan (server-side rendered) Jinja2 HTML şablonları (`app/templates/`) ve statik varlıklar (CSS/JS) ile hayata geçirilmiştir. Kullanıcıların doğrudan tarayıcı üzerinden mezunları listeleyebileceği, tekil mezun profilini inceleyebileceği, yeni mezun ekleyebileceği, mevcut bilgileri güncelleyebileceği ve mezun kaydını silebileceği tam kapsamlı **Web User CRUD akışı** tamamlanmıştır.

### 🔄 Mimari Veri ve Kontrol Akışı (Web Route ➔ UserController ➔ UserService ➔ Jinja2 View)
Sorumlulukların ayrılması (*Separation of Concerns*) prensibine tam bağlı kalınarak rotalar doğrudan servis veya model ile iletişim kurmaz; tüm web CRUD işlemleri şu hiyerarşik akışı izler:

```
İstemci / Tarayıcı (Browser)
       │ (1. HTTP İsteği: GET, POST, PUT, DELETE)
       ▼
1. Web Rotaları Katmanı [app/api/web_routes.py]
       │ (2. İstek parametrelerini, URL değişkenlerini veya form verilerini ayrıştırır)
       ▼
2. Controller Katmanı [UserController - app/controllers/user_controller.py]
       │ (3. İşlemi servis katmanına delege eder)
       ▼
3. İş Mantığı / Servis Katmanı [UserService - app/services/user_service.py]
       │ (4. Bellek içi veriyi işler ve sonucu Controller'a döner)
       ▲ (5. Controller standart sonucu Web Rotasına aktarır)
       ▼
4. View / Sunum Katmanı [Jinja2 Templates - app/templates/users/*.html]
       │ (6. Context verisi ve durum mesajlarıyla HTML şablonunu oluşturur)
       ▼
İstemciye Yanıt (Render Edilmiş HTML Sayfası veya JSON)
```

### 📊 Web User CRUD İşlem Tablosu

| Operasyon (CRUD) | HTTP Metodu | Rota (Route) | Sorumlu Controller | View / Şablon | Açıklama |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CREATE** | `POST` | `/users` | `UserController.create_user()` | `users/list.html` | Form veya JSON ile yeni mezun kaydı oluşturur, başarı mesajıyla listeyi gösterir. |
| **READ (List)** | `GET` | `/users` | `UserController.get_users()` | `users/list.html` | Tüm mezunları tablo halinde listeler; detay, düzenle ve sil butonları sunar. |
| **READ (Single)** | `GET` | `/users/{id}` | `UserController.get_user()` | `users/detail.html` | Tekil mezun profil kartını görüntüler; düzenle, sil ve listeye dön bağlantıları içerir. |
| **UPDATE (Form)** | `GET` | `/users/{id}/edit` | `UserController.get_user()` | `users/edit.html` | Mevcut mezun bilgileriyle önceden doldurulmuş düzenleme formunu sunar (Yoksa 404). |
| **UPDATE (Submit)** | `POST` / `PUT` | `/users/{id}/edit`<br>`/users/{id}` | `UserController.update_user()` | `users/detail.html`<br>`users/edit.html` | Güncellenen bilgileri kaydeder; başarılıysa detay sayfasına, hata durumunda düzenleme formuna döner. |
| **DELETE** | `POST` / `DELETE` | `/users/{id}/delete`<br>`/users/{id}` | `UserController.delete_user()` | `users/list.html` | Mezun kaydını siler ve başarı mesajıyla güncel listeyi gösterir (Yoksa 404). |

---

### 📋 CRUD Operasyonlarının Detaylı İşleyişi

#### 1. CREATE ➔ Yeni Mezun Kaydı Oluşturma (`POST /users`)
- **Sorumlu Rota:** `app/api/web_routes.py` -> `create_web_user()`
- **Sorumlu Controller:** `UserController.create_user(payload)`
- **Kullanılan Şablon (View):** `app/templates/users/list.html`
- **Form Alanları:** `name` (Zorunlu metin), `email` (Zorunlu e-posta), `department` (Zorunlu bölüm), `graduation_year` (1900-2100 arası sayı).
- **İşleyiş:**
  - Form verileri (`application/x-www-form-urlencoded`) veya JSON yükü ayrıştırılır.
  - `graduation_year` tamsayıya çevrilerek `UserController.create_user(...)` çağrılır.
  - **Başarılı Durumda:** Yeni kullanıcı oluşturulur, güncel kullanıcı listesi ve yeşil başarı bildirimi (`success_message: "Kullanıcı başarıyla oluşturuldu."`) ile liste sayfası render edilir (HTTP 200).
  - **Doğrulama Hatasında:** Girdi eksik veya geçersizse kırmızı hata kutusu (`error_message`) ile liste sayfası ve form durumu render edilir (HTTP 400).
  - **JSON İstemcisi Desteği:** İstemci `Accept: application/json` talep ederse standart `201 Created` JSON çıktısı döner.

#### 2. READ (List) ➔ Mezunları Listeleme (`GET /users`)
- **Sorumlu Rota:** `app/api/web_routes.py` -> `get_web_users()`
- **Sorumlu Controller:** `UserController.get_users()`
- **Kullanılan Şablon (View):** `app/templates/users/list.html`
- **İşleyiş:**
  - `UserController.get_users()` çağrılarak bellekte saklanan tüm kullanıcılar alınır.
  - Alınan liste `users/list.html` Jinja2 şablonuna context verisi olarak aktarılır.
  - Sayfada mezunların **ID**, **Ad Soyad**, **E-posta**, **Bölüm** ve **Mezuniyet Yılı** bilgileri responsive bir tabloda listelenir.
  - Tablodaki her kayıt için **İncele (`/users/{id}`)**, **Düzenle (`/users/{id}/edit`)** ve **Sil (`/users/{id}/delete`)** aksiyon butonları yer alır.
  - Henüz hiç kullanıcı eklenmemişse **"No users found"** boş durum mesajı görüntülenir.

#### 3. READ (Single) ➔ Tekil Mezun Profil Detayı (`GET /users/{id}`)
- **Sorumlu Rota:** `app/api/web_routes.py` -> `get_web_user(id)`
- **Sorumlu Controller:** `UserController.get_user(id)`
- **Kullanılan Şablon (View):** `app/templates/users/detail.html`
- **İşleyiş:**
  - `UserController.get_user(id)` ile kullanıcı sorgulanır.
  - **Kullanıcı Mevcutsa:** Kullanıcının tüm bilgileri kart biçiminde sunulur. Sayfa üzerinde **Düzenle (`/users/{id}/edit`)**, doğrudan onaylı **Sil (`/users/{id}/delete`)** formu ve **Mezunlar Listesine Dön (`/users`)** bağlantısı bulunur (HTTP 200).
  - **Kullanıcı Bulunamazsa:** Şablon içerisinde "Kullanıcı Bulunamadı" hata mesajı gösterilir ve HTTP 404 durum kodu döndürülür.

#### 4. UPDATE ➔ Mezun Bilgilerini Güncelleme
- **Form Sayfası:** `GET /users/{id}/edit`
  - **Sorumlu Controller:** `UserController.get_user(id)`
  - **Kullanılan Şablon (View):** `app/templates/users/edit.html`
  - Mevcut mezunun güncel verileri form alanlarına önceden doldurulmuş (`value="{{ user.name }}"` vb.) olarak getirilir. Kullanıcı bulunamazsa 404 hata şablonu render edilir.
- **Form Gönderimi:** `POST /users/{id}/edit` veya `PUT /users/{id}`
  - **Sorumlu Controller:** `UserController.update_user(id, ...)`
  - Form verileri ayrıştırılır ve `UserController.update_user(id, ...)` çağrılır.
  - **Başarılı Durumda:** Güncellenen kullanıcı verisiyle `users/detail.html` şablonu render edilir ve "Kullanıcı başarıyla güncellendi." bildirim kutusu gösterilir (HTTP 200).
  - **Doğrulama Hatasında:** Geçersiz girdi varsa (örn. graduation_year < 1900), kullanıcının girdiği veriler formda korunarak `users/edit.html` şablonu hata mesajıyla render edilir (HTTP 400).
  - **Kullanıcı Bulunamazsa:** 404 durum kodu ve kullanıcı bulunamadı mesajı döndürülür.

#### 5. DELETE ➔ Mezun Kaydını Silme
- **Tarayıcı Form Rotası:** `POST /users/{id}/delete`
  - HTML formlarının `DELETE` metodunu doğrudan desteklememesi nedeniyle standart browser-friendly silme rotasıdır. Form submit edildiğinde `confirm('Bu kullanıcıyı silmek istediğinize emin misiniz?')` onayı alınır.
  - **Sorumlu Controller:** `UserController.delete_user(id)`
  - **Kullanılan Şablon (View):** `app/templates/users/list.html`
  - **Başarılı Durumda:** Kullanıcı bellekten silinir ve liste sayfasına dönülerek "Kullanıcı #{id} başarıyla silindi." başarı mesajı gösterilir (HTTP 200).
  - **Kullanıcı Bulunamazsa:** Liste şablonunda hata mesajı gösterilir (HTTP 404).
- **HTTP DELETE Rotası:** `DELETE /users/{id}`
  - AJAX/Fetch ve API istekleri için doğrudan `DELETE` HTTP metodu desteklenir.

---

## 🗄 Veri Tasarımı Dokümantasyonu (add.md)

Projenin güncel veri tasarımı, varlık modelleri (entities), alan tipleri, kısıtlamaları, ilişkileri ve kalıcılık stratejileri kök dizindeki [`add.md`](add.md) dosyasında kapsamlı olarak belgelenmiştir.

👉 **Detaylı Rapor ve Şema:** **[Veri Tasarımı Dokümanı (add.md)](add.md)**

### 📌 Öne Çıkan Başlıklar
- **Veritabanı Kalıcı Modelleri (PostgreSQL):** SQLAlchemy ORM ile tanımlanan `AnnouncementDB` (`announcements` tablosu; `id`, `title`, `content`, `created_by`). Docker Compose ortamında `postgres_data` volume kullanılarak konteynerler silinip baştan başlatılsa bile verilerin korunması ("The Forgetting Test") doğrulanmıştır.
- **Bellek İçi Modeller (RAM / In-Memory):** Pydantic v2 tabanlı `User` modeli. `UserService` ile bellek içinde (`Dict[int, User]`) saklanır; ilişkisel veritabanı tablosu bulunmamaktadır.
- **İlişkiler ve Kısıtlar:** Duyurulardaki `created_by` alanı kavramsal olarak kullanıcı kimliğini temsil eder; `users` tablosu henüz veritabanında yer almadığından PostgreSQL seviyesinde `FOREIGN KEY` kısıtlaması bulunmamaktadır.
- **Varlık-İlişki Diyagramı:** Gerçek tablo ve uygulama varlık yapısını görselleştiren [Mermaid ER Diyagramı](add.md#4-entity-relationship-er-diagram).

---

## 📂 Project Directory Structure

Projede yer alan gerçek dizin ve dosya yapısı aşağıda gösterilmektedir:

```
alumni-tracking-system/
├── app/
│   ├── __init__.py                # Uygulama paket modülü belirteci
│   ├── main.py                    # FastAPI uygulama örneği ve router kayıtları (Giriş Noktası)
│   ├── api/                       # HTTP rotaları ve uç noktalar
│   │   ├── __init__.py
│   │   ├── health_routes.py       # Sistem sağlık kontrolü rotası (/api/health)
│   │   ├── test_routes.py         # Test ve hesaplama uç noktaları (/hello, /sum)
│   │   ├── user_routes.py         # REST API kullanıcı CRUD rotaları (ApiUserController)
│   │   └── web_routes.py          # Web sayfaları ve arayüz rotaları (UserController)
│   ├── controllers/               # Controller Katmanı: MVC Controller sınıfları
│   │   ├── __init__.py            # Controller paket belirteci ve export listesi
│   │   ├── api_user_controller.py # REST API kullanıcı CRUD controller'ı
│   │   └── user_controller.py     # Web/Genel kullanıcı CRUD controller'ı
│   ├── core/                      # Temel konfigürasyon ve veritabanı altyapısı
│   │   ├── __init__.py
│   │   ├── config.py              # Pydantic BaseSettings ortam ayarları
│   │   └── database.py            # SQLAlchemy engine, SessionLocal ve get_db oturum yönetimi
│   ├── models/                    # Model Katmanı: Veri modelleri
│   │   ├── __init__.py            # Modeller paket belirteci ve export listesi
│   │   └── user.py                # Pydantic User (Mezun/Kullanıcı) modeli
│   ├── schemas/                   # Pydantic veri modelleri ve DTO (Data Transfer Object) şemaları
│   │   ├── __init__.py            # Şemalar paket belirteci ve export listesi
│   │   ├── test_schemas.py        # Test uç noktaları için girdi/çıktı doğrulama şemaları
│   │   └── user_schemas.py        # User CRUD API istek/yanıt Pydantic şemaları
│   ├── services/                  # İş Mantığı Katmanı (Business Logic / Service Layer)
│   │   ├── __init__.py            # Servisler paket belirteci ve export listesi
│   │   ├── calculator_service.py  # Örnek hesaplama iş mantığı servisi
│   │   └── user_service.py        # Bellek içi User CRUD servisi
│   ├── static/                    # View Katmanı: Statik varlıklar
│   │   ├── css/
│   │   │   └── style.css          # Özel responsive CSS stil dosyası
│   │   └── js/
│   │       └── main.js            # İstemci taraflı etkileşim ve test konsolu betiği
│   └── templates/                 # View Katmanı: Jinja2 HTML şablonları
│       ├── base.html              # Ortak düzen iskeleti (header, navbar, footer)
│       ├── index.html             # Ana açılış sayfası (Landing Page)
│       ├── about.html             # Proje hakkında sayfası
│       └── users/                 # Kullanıcı yönetimi View şablonları
│           ├── list.html          # Kullanıcı listeleme ve ekleme formu View şablonu
│           ├── detail.html        # Tekil kullanıcı profil detay View şablonu
│           └── edit.html          # Kullanıcı düzenleme/güncelleme formu View şablonu
├── tests/                         # Birim ve entegrasyon test paketi
│   ├── __init__.py                # Test paketi belirteci
│   ├── test_api_user_controller.py # ApiUserController REST API CRUD birim testleri
│   ├── test_routes.py             # Route-to-controller ve HTTP uç nokta entegrasyon testleri
│   ├── test_user_controller.py    # UserController web CRUD birim testleri
│   └── test_user_service.py       # User modeli ve bellek içi CRUD servisi birim testleri
├── add.md                         # Güncel Veri Tasarımı Dokümantasyonu (ERD, modeller, kalıcılık)
├── Dockerfile                     # Python 3.11 konteyner ortam tanımı
├── docker-compose.yml             # Web ve PostgreSQL servislerinin orkestrasyonu
├── requirements.txt               # Proje bağımlılıkları listesi
├── .env.example                   # Ortam değişkenleri örnek şablonu
├── .gitignore                     # Git sürüm kontrolü hariç tutma kuralları
└── README.md                      # Proje dokümantasyonu ve mimari kılavuz
```

### 📁 Klasör ve Dosyaların Görevleri

#### 1. Ana Uygulama Klasörü (`app/`)
- **`app/api/` (HTTP Rotaları):**  
  HTTP isteklerini yakalayan ve yönlendiren uç noktaları barındırır.
  - **`app/api/web_routes.py`:** Jinja2 şablon motorunu kullanarak tarayıcıya HTML sayfalarını (`/` açılış sayfası, `/about` hakkında sayfası, `/users` mezunlar listesi, `/users/{id}` kullanıcı detayı, `/users/{id}/edit` kullanıcı düzenleme formu) sunar ve tüm `/users` web rotalarını `UserController` üzerinden yönetir.
  - **`app/api/test_routes.py`:** Katmanlı mimari işleyişini, Pydantic doğrulamasını ve servis katmanı entegrasyonunu doğrulamak için `/hello`, `/hello/{name}` ve `/sum/{a}/{b}` test uç noktalarını barındırır.
  - **`app/api/health_routes.py`:** Sistemin ve sunucunun ayakta olduğunu denetleyen `/api/health` sağlık kontrolü GET endpoint'ini (`{"status": "ok"}`) sunar.
  - **`app/api/user_routes.py`:** Kullanıcı REST API CRUD işlemlerini (`/api/users`, `/api/users/{id}`) `ApiUserController` üzerinden yönetir, Pydantic şemaları ile istek ve yanıtları doğrular.
- **`app/controllers/` (Controller Katmanı - MVC Controllers):**  
  Sunum/API katmanı ile servis katmanı arasındaki koordinasyonu sağlayan controller sınıflarını barındırır.
  - **`app/controllers/user_controller.py`:** Web ve genel sunum katmanına yönelik kullanıcı CRUD işlemlerini yönetir (`create_user`, `get_user`, `get_users`, `update_user`, `delete_user`).
  - **`app/controllers/api_user_controller.py`:** REST API istemcilerine yönelik kullanıcı CRUD işlemlerini yönetir ve standart JSON yanıtlarını üretir.
- **`app/core/` (Core / Configuration):**  
  Uygulamanın temel ayarlarını ve veritabanı altyapısını yönetir.
  - **`app/core/config.py`:** Pydantic `BaseSettings` ile `.env` dosyasından ve ortam değişkenlerinden uygulama adı, sürüm, port ve veritabanı URL'si gibi yapılandırmaları okur.
  - **`app/core/database.py`:** SQLAlchemy veritabanı motorunu (`create_engine`), oturum fabrikasını (`sessionmaker`) ve FastAPI bağımlılık enjeksiyonunda kullanılan `get_db` fonksiyonunu tanımlar.
- **`app/models/` (Model Katmanı):**  
  Veri modellerini barındırır.
  - **`app/models/user.py`:** Temel mezun/kullanıcı varlığını temsil eden Pydantic modelidir (`id`, `name`, `email`, `department`, `graduation_year`).
- **`app/schemas/` (Data Transfer Objects / Pydantic Schemas):**  
  İstek ve yanıt verilerinin tiplerini, doğrulamalarını ve OpenAPI şemalarını belirleyen Pydantic modellerini içerir (`test_schemas.py` ve `user_schemas.py`).
- **`app/services/` (Service Layer / Business Logic):**  
  İş mantığının yürütüldüğü servis sınıflarını barındırır.
  - **`app/services/calculator_service.py`:** Örnek hesaplama iş mantığını yürütür.
  - **`app/services/user_service.py`:** Bellek içinde geçici olarak saklanan kullanıcılar üzerinde `create_user`, `get_user`, `get_users`, `update_user` ve `delete_user` CRUD işlemlerini gerçekleştirir.
- **`app/static/` (View / Statik Dosyalar):**  
  Arayüzün görsel tasarımını sağlayan CSS stillerini (`css/style.css`) ve sayfa içi dinamik özellikleri yöneten JavaScript dosyalarını (`js/main.js`) barındırır.
- **`app/templates/` (View / Jinja2 Şablonları):**  
  Sunucu taraflı render edilen HTML şablonlarını barındırır:
  - `base.html`: Ortak düzen iskeleti (navigasyon menüsü, footer, genel stiller).
  - `index.html`: Modern ana açılış sayfası (Landing Page).
  - `about.html`: Proje ve katmanlı mimari hakkında sayfası.
  - `users/list.html`: Kullanıcı listesini (`GET /users`) görüntüleyen ve yeni kullanıcı oluşturma formunu (`POST /users`) barındıran View şablonu.
  - `users/detail.html`: Tekil mezun/kullanıcı profil kartı ve detaylarını (`GET /users/{id}`) sunan View şablonu.
  - `users/edit.html`: Önceden doldurulmuş kullanıcı güncelleme formunu (`GET /users/{id}/edit`) barındıran View şablonu.

#### 2. Uygulama Giriş Noktası (`app/main.py`)
- **`app/main.py`:**  
  FastAPI uygulamasının ana giriş noktasıdır.
  - `FastAPI(...)` örneğini oluşturur ve OpenAPI/Swagger başlıklarını, açıklamalarını ve etiketlerini (`openapi_tags`) yapılandırır,
  - `/static` dizinini `StaticFiles` ile uygulamaya bağlar (`app.mount("/static", ...)`),
  - Tüm router'ları (`web_router`, `test_router`, `health_router`, `user_router`) `app.include_router(...)` fonksiyonu ile merkezi olarak uygulamaya dahil eder,
  - Doğrudan çalıştırıldığında Uvicorn ASGI sunucusunu başlatır.

#### 3. Test Paketi (`tests/`)
- **`tests/test_routes.py`:** Doğrudan ASGI istekleri ile `user_routes.py`, `web_routes.py`, `health_routes.py` ve `test_routes.py` rotalarının controller bağlantılarını, HTTP durum kodlarını ve JSON yanıtlarını test eder.
- **`tests/test_user_controller.py`:** `UserController` sınıfının web odaklı 5 temel CRUD fonksiyonunu (`create_user`, `get_user`, `get_users`, `update_user`, `delete_user`) ve `UserService` delegasyonunu test eder.
- **`tests/test_api_user_controller.py`:** `ApiUserController` sınıfının REST API formatındaki 5 temel CRUD fonksiyonunu ve serileştirilmiş çıktılarını test eder.
- **`tests/test_user_service.py`:** `User` modelinin Pydantic doğrulamalarını ve `UserService` bellek içi CRUD işlemlerini test eder.
*(Tüm testler harici veritabanı gerektirmeksizin `python -m unittest discover -s tests` ile çalıştırılabilir).*

#### 4. Kök Dizin Yapılandırma Dosyaları
- **`add.md`:** Projenin güncel veri tasarımını, PostgreSQL tablolarını, bellek içi modellerini ve Mermaid ER diyagramını açıklayan [Veri Tasarımı Dokümantasyonu](add.md).
- **`Dockerfile`:** Uygulamanın Python 3.11 tabanlı konteyner ortamında çalışması için gereken adımları tanımlar.
- **`docker-compose.yml`:** FastAPI web uygulaması ile PostgreSQL 16 veritabanı konteynerini birlikte başlatan orkestrasyon dosyasıdır.
- **`requirements.txt`:** FastAPI, Uvicorn, SQLAlchemy, Pydantic, Jinja2 vb. bağımlılıkları listeler.
- **`.env.example`:** Ortam değişkenleri için örnek konfigürasyon şablonudur.
- **`.gitignore`:** `venv/`, `__pycache__/`, `.env` gibi Git tarafından takip edilmemesi gereken dosya ve dizinleri tanımlar.
- **`README.md`:** Projenin mimarisini, dizin yapısını, kurulum ve çalıştırma adımlarını açıklayan kapsamlı kılavuzdur.

---

## 🚀 Uç Noktalar (Endpoints) & Swagger UI

FastAPI, OpenAPI 3.1 standardını kullanarak etkileşimli API dokümantasyonunu otomatik olarak üretir:
- **Swagger UI:** `http://127.0.0.1:8000/docs` adresinden erişilebilir. Swagger UI, FastAPI tarafından otomatik olarak sağlanmaktadır. Bu arayüz üzerinden tüm uç noktalar tarayıcı üzerinden doğrudan test edilebilir, şemalar ve HTTP durum kodları incelenebilir.
- **ReDoc:** `http://127.0.0.1:8000/redoc` adresinden erişilebilen alternatif API dokümantasyonudur.

### 🏷️ Swagger OpenAPI Etiket Grupları (Tags)
OpenAPI dokümantasyonunda uç noktalar mantıksal gruplara ayrılmıştır:
1. **Users (`ApiUserController`):** REST API CRUD uç noktaları (`/api/users`, `/api/users/{id}`). İstek ve yanıtlar Pydantic modelleri (`UserCreateRequest`, `UserUpdateRequest`, `UserPatchRequest`, `UserApiResponse` vb.) ile tip güvenli olarak doğrulanır ve belgelenir.
2. **Web Pages (`UserController`):** HTML şablonları (`/`, `/about`) ve web arayüzü kullanıcı CRUD rotaları (`/users`, `/users/{id}`).
3. **Health:** Sistemin çalışır durumda olduğunu teyit eden `/api/health` uç noktası.
4. **Test Endpoints:** Temel katmanlı mimari test rotaları (`/hello`, `/hello/{name}`, `/sum/{a}/{b}`).

### 📋 Uç Nokta Listesi

| Metot | Yol (Path) | Etiket (Tag) | Sorumlu Controller | Açıklama | Başarılı Yanıt Kodu & Tipi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | Web Pages | `UserController` | Modern Açılış Sayfası (Landing Page) | `200 OK` (HTML) |
| `GET` | `/about` | Web Pages | - | Proje & Mimari Hakkında Sayfası | `200 OK` (HTML) |
| `GET` | `/users` | Web Pages | `UserController` | Web Mezunlar Listesi Sayfası (Listings / Read) | `200 OK` (HTML) |
| `POST` | `/users` | Web Pages | `UserController` | Web Formu ile Kullanıcı Oluşturma (Creating / Create) | `200 OK` (HTML) |
| `GET` | `/users/{id}` | Web Pages | `UserController` | Web Kullanıcı Profil Detay Sayfası (Read Single) | `200 OK` (HTML) / `404` |
| `GET` | `/users/{id}/edit` | Web Pages | `UserController` | Web Kullanıcı Düzenleme Formu (Update Form) | `200 OK` (HTML) / `404` |
| `POST` | `/users/{id}/edit` | Web Pages | `UserController` | Web Formu ile Kullanıcı Güncelleme (Update Submit) | `200 OK` (HTML) / `400` / `404` |
| `PUT` | `/users/{id}` | Web Pages | `UserController` | Web Kullanıcı Güncelleme (PUT) | `200 OK` (JSON / HTML) / `404` |
| `POST` | `/users/{id}/delete` | Web Pages | `UserController` | Web Formu ile Kullanıcı Silme (Delete Form) | `200 OK` (HTML) / `404` |
| `DELETE` | `/users/{id}` | Web Pages | `UserController` | Web Kullanıcı Silme (DELETE) | `200 OK` (JSON / HTML) / `404` |
| `GET` | `/docs` | - | - | Swagger UI Dokümantasyonu (FastAPI otomatik sağlar) | `200 OK` (Swagger UI) |
| `GET` | `/redoc` | - | - | ReDoc API Dokümantasyonu | `200 OK` (ReDoc) |
| `GET` | `/api/health` | Health | - | Servis sağlık durum kontrolü | `200 OK` (`{"status": "ok"}`) |
| `GET` | `/api/users` | Users | `ApiUserController` | Tüm kullanıcıları listeler | `200 OK` (`UserListApiResponse`) |
| `POST` | `/api/users` | Users | `ApiUserController` | Yeni kullanıcı oluşturur | `201 Created` (`UserApiResponse`) |
| `GET` | `/api/users/{id}` | Users | `ApiUserController` | ID ile tekil kullanıcı getirir (Yoksa 404) | `200 OK` / `404 Not Found` |
| `PUT` | `/api/users/{id}` | Users | `ApiUserController` | Kullanıcıyı tam günceller (Yoksa 404) | `200 OK` / `404 Not Found` |
| `PATCH` | `/api/users/{id}` | Users | `ApiUserController` | Kullanıcıyı kısmi günceller (Yoksa 404) | `200 OK` / `404 Not Found` |
| `DELETE` | `/api/users/{id}` | Users | `ApiUserController` | Kullanıcıyı siler (Yoksa 404) | `200 OK` / `404 Not Found` |
| `GET` | `/hello` | Test Endpoints | - | Genel selamlama mesajı | `200 OK` (`{"message": "Hello, World!"}`) |
| `GET` | `/hello/{name}` | Test Endpoints | - | İsme özel kişiselleştirilmiş selamlama | `200 OK` (`{"message": "Hello, ..."}`) |
| `GET` | `/sum/{a}/{b}` | Test Endpoints | - | İki sayının toplamını hesaplar | `200 OK` (`SumResponse`) |

---

## 🔐 Kimlik Doğrulama ve Güvenlik Mimarisi (Authentication & Security)

İstanbul Üniversitesi Mezun Takip Sistemi, modern web güvenliği standartlarına ve OWASP ilkelerine tam uyumlu, kurumsal seviyede bir kimlik doğrulama ve yetkilendirme mimarisine sahiptir.

> [!IMPORTANT]
> **Mimari Güvenlik Standardı:**
> Bu sistem; **sunucu taraflı kriptografik imzalı oturumlar (signed server-side sessions)** ve **PostgreSQL veritabanı rol senkronizasyonu** kullanmaktadır. Sistem **OAuth2** veya **stateless JWT değildir**. Oturum anahtarları `token:signature` formatında HMAC-SHA256 ile imzalanır ve gelen her istekte veritabanındaki güncel kullanıcı rolleri ile anlık olarak doğrulanır.

```
[ Tarayıcı / İstemci ]
        │  Cookie: alumni_session=<token:signature> (veya Auth: Bearer)
        ▼
[ CSRFMiddleware ] ──▶ Origin & Referer doğrulaması, Synchronizer Token kontrolü
        │
        ▼
[ AuthenticationMiddleware ]
        ├── 1. Oturum İmza & Süre Doğrulaması (SessionService)
        ├── 2. PostgreSQL UserDB ile Anlık Rol Senkronizasyonu (Stale Role Önleme)
        ├── 3. request.state.user = {user_id, role, name, email, ...} Bağlama
        └── 4. Rota İzin Kontrolü (Genel GET açık, Özel GET ve Write istekleri korumalı)
        │
        ▼
[ API / View Controllers & Templates ] (Dinamik gezinme, profil & role özel sayfalar)
```

---

### 1. Desteklenen Kullanıcı Rolleri (Supported User Roles)

Sistemde 4 temel kullanıcı rolü tanımlanmıştır. Yetkiler ve sayfa içerikleri rol bazında tam yalıtılmıştır:

| Rol | Rol Kodu | Tanım & Kapsam | İzin Verilen İşlemler & Erişim Sınırları |
| :--- | :--- | :--- | :--- |
| **Sistem Yöneticisi** | `admin` | Platformun tam yetkili yöneticisi | Tüm kullanıcıları görüntüleme, arama, filtreleme, rol atama/değiştirme, ilan yönetimi, tüm aday başvurularını onaylama/reddetme, duyuru yönetimi ve `/admin` paneline tam erişim. Kendi hesabını silmeye ve son yöneticiyi silme/yetkisini almaya karşı korumalıdır. |
| **Akademisyen** | `academician` | Öğretim üyesi / görevlisi | Kendi duyurularını yayınlama, düzenleme ve silme; duyuru yönetimi kısayolları; mezun rehberini inceleme; kariyer ilanlarını takip etme. Başvuru yapamaz veya admin paneline erişemez. |
| **Mezun** | `alumnus` | Üniversite mezunu | Kendi profilini görüntüleme ve düzenleme, kariyer ilanlarını inceleme, ilanlara doğrudan başvuru yapma, başvuru geçmişini takip etme (`/applications`), üniversite duyurularını okuma, mezunlar rehberinde listelenme. |
| **Öğrenci** | `student` | Üniversitede aktif öğrenci | Kendi profilini ve akademik durumunu görüntüleme/düzenleme, staj ve iş ilanlarını inceleme, başvuru yapma ve durumunu takip etme (`/applications`), kampüs duyurularını okuma, mezun rehberini inceleme. |

---

### 2. Kayıt Süreci (Registration Process)

Kullanıcı kaydı web arayüzü (`/register`) veya REST API (`POST /api/register`) üzerinden gerçekleştirilebilir:
- **Doğrulama Kuralları:** Ad Soyad (min 2 karakter), geçerli e-posta formatı, bölüm/fakülte, mezuniyet yılı ve parola karmaşıklığı denetlenir.
- **Parola Karmaşıklık Standartları:** Parolanın en az 8 karakter uzunluğunda olması; en az bir büyük harf (`A-Z`), bir küçük harf (`a-z`), bir rakam (`0-9`) ve bir özel karakter (`!@#$%^&*...`) içermesi zorunludur.
- **Varsayılan Rol Ataması:** Açık kayıt formu üzerinden kaydolan her hesap varsayılan olarak `alumnus` rolünü alır. Güvenlik gereği harici kayıt formu üzerinden yönetici (`admin`) veya akademisyen (`academician`) hesabı oluşturulamaz.

---

### 3. Giriş ve Çıkış İşlemleri (Login and Logout Endpoints)

- **Giriş (Login):**
  - Web Arayüzü: `GET /login`, `POST /login` (URL-encoded form, CSRF token zorunlu)
  - REST API: `POST /api/login` (JSON payload)
  - Parola doğrulamasında sabit zamanlı karşılaştırma kullanılır (zamanlama saldırılarına karşı korumalı).
  - Başarılı girişte istemciye güvenli `alumni_session` oturum çerezi atanır ve tarayıcı `/dashboard` sayfasına yönlendirilir (HTTP 303).
- **Çıkış (Logout):**
  - Web Arayüzü: `POST /logout` (CSRF korumalı form butonu)
  - REST API: `POST /api/logout`
  - Sunucu tarafındaki oturum kaydı (`SessionService`) anında silinerek geçersiz kılınır.
  - İstemcideki oturum çerezi `Max-Age=0` ve `Expires=Thu, 01 Jan 1970 00:00:00 GMT` bayraklarıyla anında ve güvenle temizlenir. Kullanıcı ana sayfaya (`/`) yönlendirilir.

---

### 4. Oturum Yönetimi ve Çerez Güvenliği (Session Management & Cookie Security)

Oturumlar `app/services/session_service.py` üzerinden yönetilir:
- **Kriptografik İmza:** Oturum belirteçleri `token:signature` formatındadır. İmza, sunucu tarafında tutulan `SECRET_KEY` kullanılarak HMAC-SHA256 ile hesaplanır. İstemci tarafında değiştirilmiş, süresi dolmuş veya sahte imzalı belirteçler anında reddedilir.
- **Güvenli Çerez Ayarları:**
  - `HttpOnly=True`: JavaScript'in `document.cookie` üzerinden oturum çerezine erişmesini engeller (XSS hırsızlığına karşı tam koruma).
  - `SameSite=Lax`: Siteler arası isteklerde çerezin yetkisiz gönderimini engeller (CSRF savunması).
  - `Secure`: Canlı ortamda (`ENVIRONMENT=production`) çerezin sadece HTTPS üzerinden iletilmesini sağlar.
  - `Path=/`: Çerezin tüm uygulama rotalarında geçerli olmasını sağlar.
  - `Max-Age=86400`: Varsayılan oturum ömrü 24 saattir (`SESSION_EXPIRE_SECONDS`).
- **Veritabanı Destekli Rol Senkronizasyonu:** Her istekte `AuthenticationMiddleware`, PostgreSQL `UserDB` tablosundan kullanıcının en güncel rol ve durumunu çeker. Kullanıcı silinmişse oturum anında feshedilir; rolü değiştirilmişse oturum anında güncellenir. İstemci taraflı rol manipülasyonu kesinlikle imkansızdır.

---

### 5. Parola Karma Yaklaşımı (Password Hashing)

- Sistemde parolalar asla düz metin (plaintext) olarak tutulmaz, günlüklere yazdırılmaz veya API yanıtlarında döndürülmez.
- `app/core/security.py` içerisinde `passlib.context.CryptContext` kullanılarak `pbkdf2_sha256` algoritması ile güçlü ve benzersiz rastgele tuzlar (salt) eşliğinde karma üretilir.
- Parola doğrulaması `verify_password` fonksiyonuyla sabit zamanlı olarak yürütülür.

---

### 6. Merkezi Kimlik Doğrulama Ara Yazılımı (Authentication Middleware)

`app/core/auth_middleware.py` dosyasında bulunan `AuthenticationMiddleware`, gelen her HTTP isteğinde çalışır:
1. **İstek Başlatma:** `request.state.user = None` olarak başlatılır.
2. **Kimlik Tespiti:** Çerezdeki `alumni_session` veya `Authorization: Bearer <token>` başlığı çözümlenir. İmzası doğrulanmış oturumun bilgileri PostgreSQL'den tazelenerek `request.state.user` nesnesine bağlanır.
3. **Merkezi Rota Koruma İlkeleri:**
   - **Genel Okuma Rotaları (Public GET):** `/`, `/about`, `/jobs`, `/announcements`, `/users` ve statik dosyalar kimlik doğrulamasız görüntülenebilir.
   - **Özel Okuma Rotaları (Protected GET):** `/dashboard`, `/admin`, `/applications`, `/users/{id}/edit`, `/announcements/{id}/edit` rotaları geçerli oturum zorunludur.
   - **Durum Değiştiren Yazma İşlemleri (State-Changing Write):** `/login`, `/register`, `/logout` hariç tüm `POST`, `PUT`, `PATCH`, `DELETE` işlemleri kimlik doğrulaması gerektirir.
4. **Yanıt Tipi Uyumu:**
   - Web tarayıcı isteklerinde: Oturumu olmayan kullanıcı HTTP 303 ile `/login?notice=...` adresine yönlendirilir.
   - API isteklerinde (`/api/*` veya `Accept: application/json`): HTTP 401 JSON (`{"status": "error", "detail": "Oturum açmanız gerekiyor."}`) yanıtı verilir.

---

### 7. Rol Tabanlı Yetkilendirme (RBAC) & Kaynak Sahipliği

- **Bildirimsel Rota Muhafazaları:** FastAPI bağımlılıkları (`Depends(require_role("admin"))` veya `Depends(require_role(["academician", "admin"]))`) ile hassas endpoint'ler korunur.
- **Kaynak Sahipliği Güvenceleri:**
  - Kullanıcı Profil Düzenleme (`_check_web_user_permission`): Bir kullanıcı yalnızca kendi profilini düzenleyebilir (`user_id == target_user_id`). Yalnızca sistem yöneticileri diğer profilleri düzenleyebilir veya silebilir.
  - Duyuru Düzenleme (`_check_web_announcement_permission`): Akademisyenler yalnızca kendilerinin oluşturduğu duyuruları güncelleyebilir veya silebilir (`created_by == user_id`).
  - İş Başvuruları (`/applications`): Öğrenciler ve mezunlar yalnızca kendi başvuru kayıtlarını görebilir; yöneticiler tüm başvuruları inceleyebilir.

---

### 8. Siteler Arası İstek Sahteciliği Savunması (CSRF Protection)

`app/core/csrf_middleware.py` ve `app/core/csrf.py` ile çok katmanlı CSRF savunması uygulanmıştır:
- **Senkronizör Belirteç Deseni (Synchronizer Token Pattern):** Her kullanıcı oturumuna özel, tahmin edilemez bir `csrf_token` üretilir.
- **Form Koruması:** Web arayüzündeki tüm durum değiştiren HTML formları (`<input type="hidden" name="csrf_token" ...>`) bu belirteci içermek zorundadır.
- **Origin ve Referer Doğrulaması:** Çerez kimlik doğrulamalı state-changing isteklerde istemcinin gönderdiği `Origin` ve `Referer` başlıkları sunucu alan adı ile uyuşmak zorundadır.
- **API Ayrımı:** `Authorization: Bearer <token>` başlığı taşıyan API çağrıları CSRF denetiminden muaftır; çünkü web tarayıcıları üçüncü taraf sitelerden yapılan çapraz isteklerde bu başlığı otomatik olarak eklemez.

---

### 9. Dinamik ve Role Duyarlı Gezinme Menüsü (Dynamic Navigation)

`app/templates/base.html` gezinme çubuğu, `request.state.user` nesnesine bağlı olarak anlık ve dinamik olarak değişir:

| Menü Bağlantısı | Misafir (Guest) | Mezun (Alumnus) | Öğrenci (Student) | Akademisyen (Academician) | Yönetici (Admin) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Ana Sayfa (`/`)** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Giriş Yap (`/login`)** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Kayıt Ol (`/register`)** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Profil / Panel (`/dashboard`)** | ❌ | ✅ | ✅ | ✅ | ✅ |
| **Kariyer İlanları (`/jobs`)** | ❌ | ✅ | ✅ | ✅ | ✅ |
| **Duyurular (`/announcements`)** | ❌ | ✅ | ✅ | ✅ | ✅ |
| **Başvurularım (`/applications`)** | ❌ | ✅ | ✅ | ❌ | ✅ (*Başvurular*) |
| **Mezunlar Rehberi (`/users`)** | ❌ | ✅ | ✅ (*Mezun Rehberi*) | ✅ | ✅ |
| **Duyuru Yönetimi** | ❌ | ❌ | ❌ | ✅ | ❌ (*Admin Paneli*) |
| **Yönetim Paneli (`/admin`)** | ❌ | ❌ | ❌ | ❌ | ✅ |
| **Çıkış Yap (`/logout`)** | ❌ | ✅ | ✅ | ✅ | ✅ |

Mobil hamburger menü toggle butonu ve Apple HIG arayüz tasarımı tüm ekran boyutlarında kusursuz çalışır.

---

### 10. Kullanıcı Rolüne Özel Sayfalar ve Deneyimler (Role-Specific Pages)

Kullanıcı `/dashboard` paneline giriş yaptığında rolüne göre özelleştirilmiş bir kontrol merkezi ile karşılaşır:
- **Mezun (`alumnus`):** Kişisel profil bilgileri (Bölüm, Mezuniyet Yılı), başvuru geçmişi (başvuru durumu rozetleri ile), öne çıkan iş fırsatları, güncel üniversite duyuruları ve profil düzenleme kısayolu.
- **Öğrenci (`student`):** Kişisel ve akademik durum bilgileri (Bölüm, Öğrenci Statüsü), staj ve kariyer ilanları, başvuru geçmişi ve kampüs duyuruları.
- **Akademisyen (`academician`):** Kişisel akademik profil, bizzat yayınladığı duyuruların listesi ve doğrudan düzenleme bağlantıları, yeni duyuru oluşturma kısayolu ve üniversite genel duyuruları.
- **Yönetici (`admin`):** Yönetim paneline doğrudan geçiş afişi (`/admin`), gerçek zamanlı sistem istatistikleri (kullanıcı sayıları, ilanlar, başvurular, duyurular) ve yönetim kısayolları.
- **Hassas Veri Gizliliği:** Parola karmaları, oturum gizli anahtarları veya dahili sistem sırları şablonlara veya yanıtlara asla aktarılmaz.
- **Profil Ayrıcalıkları:** `/users/{id}` sayfasında "Düzenle" ve "Sil" aksiyon butonları yalnızca profil sahibine veya yöneticilere gösterilir.

---

### 11. Yönetim Paneli ve Güvenlik Muhafazaları (Admin Panel Safeguards)

Yalnızca `admin` rolündeki kullanıcıların erişebildiği `/admin` paneli; gerçek zamanlı metrikler, kullanıcı yönetimi, iş ilanları, aday başvuruları ve duyuru yönetimini sunar.

**Uygulanan Güvenlik Kalkanları:**
- **Kendi Hesabını Silme Koruması (Self-Deletion Protection):** Oturumu açık olan yönetici, kendi kullanıcı hesabını silemez (`HTTP 400 Bad Request`).
- **Son Yönetici Koruması (Last Admin Protection):** Sistemde tek bir yönetici kaldığında, bu yöneticinin silinmesi veya rolünün düşürülmesi engellenir.
- **Hassas Veri Yalıtımı:** Parola karma değerleri ve oturum sırları yönetim şablonlarında veya bağlamlarında asla yer almaz.

---

### 12. İlk Yönetici Hesabı Kurulumu (Initial Admin Account Setup)

Sistem kurulumunda ilk yönetici rolünün güvenli ve denetlenebilir bir şekilde atanması için `scripts/bootstrap_admin.py` aracı geliştirilmiştir.

> [!NOTE]
> Bu script **otomatik olarak yeni bir hesap oluşturmaz** veya parola üretmez. Önce yetkilendirilmek istenen kullanıcının web arayüzünden (`/register`) veya API'den normal bir şekilde kaydolması gerekir. Script, veritabanında **mevcut olan kayıtlı kullanıcıyı** `admin` rolüne terfi ettirir; kullanıcının parolasını veya kişisel bilgilerini asla değiştirmez.

**Çalıştırma Komutu:**
```bash
python scripts/bootstrap_admin.py --email berentn05@gmail.com
```

**Güvenlik ve Davranış Özellikleri:**
- **Güvenli & Tekrarlanabilir (Idempotent):** Birden fazla kez çalıştırıldığında hata vermez; kullanıcı zaten yönetici ise durumu bildirir.
- **Kullanıcı Yoksa Güvenli Red:** Belirtilen e-posta veritabanında bulunamazsa işlem yapmaz ve önce `/register` üzerinden kayıt olunması gerektiğini bildirir.
- **Parolayı ve Bilgileri Korur:** Kullanıcının mevcut karma parolasını ve kişisel bilgilerini kesinlikle değiştirmez.

---

### 13. Gerekli Ortam Değişkenleri (Environment Variables)

Uygulamanın güvenli çalışması için `.env` dosyasında yapılandırılması gereken değişkenler:

| Değişken | Örnek / Varsayılan Değer | Zorunlu mu? | Açıklama |
| :--- | :--- | :---: | :--- |
| `SECRET_KEY` | *(Rastgele en az 32 karakter)* | **Evet (Prod)** | Oturum imzaları ve CSRF token üretimi için kriptografik gizli anahtar. Asla repoya eklenmemelidir. |
| `DATABASE_URL` | `postgresql://alumni_user:alumni_password@localhost:5432/alumni_db` | **Evet** | PostgreSQL veritabanı bağlantı adresi. Testlerde in-memory SQLite kullanılabilir. |
| `ENVIRONMENT` | `development` / `production` | Hayır | `production` modunda `Secure` (HTTPS) çerez bayrağı aktif hale gelir. |
| `SESSION_COOKIE_NAME` | `alumni_session` | Hayır | Oturum çerezi adı. |
| `SESSION_EXPIRE_SECONDS` | `86400` | Hayır | Oturum geçerlilik süresi (varsayılan 24 saat). |

---

### 14. Kimlik Doğrulama İlgili Uç Noktalar Tablosu

| Metot | Yol (Path) | Erişim Düzeyi | Sorumlu Modül | Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/register` | Herkese Açık | `web_routes.py` | Web kullanıcı kayıt formu |
| `POST` | `/register` | Herkese Açık | `web_routes.py` | Kayıt formu gönderimi (CSRF korumalı) |
| `POST` | `/api/register` | Herkese Açık | `web_routes.py` | REST API JSON kullanıcı kaydı |
| `GET` | `/login` | Herkese Açık | `web_routes.py` | Web kullanıcı giriş sayfası |
| `POST` | `/login` | Herkese Açık | `web_routes.py` | Giriş formu gönderimi (CSRF korumalı) |
| `POST` | `/api/login` | Herkese Açık | `web_routes.py` | REST API JSON kimlik doğrulama |
| `POST` | `/logout` | Oturum Sahibi | `web_routes.py` | Web çıkış işlemi (CSRF korumalı form) |
| `POST` | `/api/logout` | Oturum Sahibi | `web_routes.py` | REST API oturum kapatma |
| `GET` | `/dashboard` | Oturum Sahibi | `web_routes.py` | Rol bazlı kişiselleştirilmiş kullanıcı paneli |
| `GET` | `/api/me` | Oturum Sahibi | `web_routes.py` | Oturumu açık kullanıcının profil bilgisi |
| `GET` | `/applications` | Oturum Sahibi | `job_web_routes.py` | Kullanıcının kendi başvuruları (veya Admin için tümü) |
| `GET` | `/admin` | Yalnızca Admin | `admin_routes.py` | Yönetici paneli ana sayfası |
| `GET` | `/admin/users` | Yalnızca Admin | `admin_routes.py` | Kullanıcı ve rol yönetimi |
| `POST` | `/admin/users/{id}/role` | Yalnızca Admin | `admin_routes.py` | Kullanıcı rolü değiştirme |
| `POST` | `/admin/users/{id}/delete`| Yalnızca Admin | `admin_routes.py` | Kullanıcı silme (Korumalı) |

---

## 📧 Dış Servisler – E-posta / Mailing Servisi (Outbound Mailing Service)

Sistem, harici SMTP sunucuları aracılığıyla düz metin (*plain-text*), HTML ve Jinja2 şablonlu e-posta göndermek için yeniden kullanılabilir bir **Mailing Servisi** (`app/services/email_service.py`) içerir. Ek bir üçüncü parti paket gerektirmeden Python standart kütüphanesi (`smtplib`, `ssl`, `email.message.EmailMessage`) ve projedeki mevcut **Jinja2** motoru üzerine inşa edilmiştir.

### 1. Bileşenler ve Mimari Yerleşim
- **Servis Modülü (`app/services/email_service.py`):** `EmailService`, `SMTPConfig`, `EmailResult`, `EmailDeliveryError` ve `EmailTestRateLimiter` sınıfları ile modül düzeyinde yardımcı fonksiyonlar (`send_email`, `send_templated_email`, `send_welcome_email`, `send_notification_email`, `send_test_email`).
- **Yapılandırma (`app/core/config.py`):** Tüm SMTP değişkenlerini ortam değişkenlerinden / `.env` dosyasından okuyan `Settings` alanları (eksik veya geçersiz SMTP değerlerinde uygulamanın açılışını çökertmeyen güvenli doğrulayıcılarla).
- **E-posta Şablonları (`app/templates/emails/`):**
  - `base_email.html`: İstanbul Üniversitesi kurumsal renkleriyle (`#0f2744` & `#d97706`) satır içi CSS destekli temel HTML şablonu.
  - `welcome.html` & `welcome.txt`: Yeni kullanıcı kaydı hoş geldiniz / kayıt onay şablonları.
  - `notification.html` & `notification.txt`: Gelecekteki bildirim akışları (duyurular, başvuru güncellemeleri vb.) için genel amaçlı şablonlar.
  - `test_email.html` & `test_email.txt`: Yönetici paneli SMTP testi için benzersiz test kimliği (`TEST-...`) ve UTC zaman damgası içeren HTML/düz metin şablonları.
- **Yönetici Test Arayüzü (`app/api/admin_routes.py`, `app/templates/admin/email_test.html`):** Yalnızca `admin` rolünün erişebildiği `GET /admin/email-test` ve `POST /admin/email-test` uç noktaları.
- **İş Akışı Entegrasyonu (`app/services/registration_service.py`):** Yeni bir kullanıcı başarıyla kaydedildikten sonra `EmailService.send_welcome_email(user_dict)` bloklamayan (*non-blocking*) biçimde çağrılır. SMTP yapılandırılmamışsa veya geçici hata verirse kayıt işlemi kesintiye uğramaz ve kimlik doğrulama akışı değişmez.

### 2. SMTP Ortam Değişkenleri (Environment Variables)

Tüm e-posta ayarları ortam değişkenlerinden okunur; kod içinde hiçbir kimlik bilgisi sabitlenmez (*hardcode* edilmez). Örnek şablon için `.env.example` dosyasına bakabilirsiniz.

| Değişken | Varsayılan Değer | Zorunlu mu? | Açıklama |
| :--- | :--- | :---: | :--- |
| `MAIL_ENABLED` | `True` | Hayır | E-posta gönderimini genel olarak açar/kapatır (`False` ise tüm gönderimler güvenle atlanır). |
| `SMTP_HOST` | `None` | Gönderim için | SMTP sunucu adresi (örn. Mailtrap için `sandbox.smtp.mailtrap.io` veya diğer SMTP sağlayıcıları). Boşsa uygulama hatasız çalışır ve gönderimleri atlar. |
| `SMTP_PORT` | `587` | Hayır | SMTP bağlantı noktası (Mailtrap Sandbox için `2525` veya `587`; implicit SSL için `465`). |
| `SMTP_USERNAME` | `None` | Hayır | SMTP kimlik doğrulama kullanıcı adı. **Asla repoya eklenmez veya UI'da gösterilmez.** |
| `SMTP_PASSWORD` | `None` | Hayır | SMTP parolası / uygulama şifresi. **Asla kod içine, şablonlara veya loglara yazılmaz.** |
| `SMTP_FROM_EMAIL` | `None` | Gönderim için | Gönderici e-posta adresi (örn. `noreply@example.com`). Boşsa gönderimler atlanır. |
| `SMTP_FROM_NAME` | `İstanbul Üniversitesi Mezun Takip Sistemi` | Hayır | E-posta `From` başlığında görünen gönderici adı. |
| `SMTP_USE_TLS` | `True` | Hayır | Bağlantıyı `STARTTLS` ile şifreler (`SMTP_USE_SSL=False` iken). |
| `SMTP_USE_SSL` | `False` | Hayır | Doğrudan `SMTP_SSL` (örtük SSL/TLS, genellikle port 465) bağlantısı kullanır. |
| `SMTP_TIMEOUT` | `10` | Hayır | SMTP bağlantı zaman aşımı süresi (saniye). |
| `EMAIL_TEST_COOLDOWN_SECONDS` | `10` | Hayır | Yönetici test e-postası gönderimleri arasındaki minimum bekleme süresi (saniye). |

### 3. Mailtrap Email Testing (Sandbox) Kurulumu

Sistem, mevcut `EmailService` ve `SMTPConfig` altyapısı üzerinden **Mailtrap Email Testing (Sandbox)** ile doğrudan uyumludur ve aynı zamanda diğer tüm standart SMTP sağlayıcılarıyla (Gmail, Office365, AWS SES, Postmark, MailHog vb.) çalışmaya devam eder.

> [!IMPORTANT]
> **Mailtrap Sandbox Davranışı:**
> Mailtrap Email Testing bir **Sandbox gelen kutusu** kullanır. Başarılı bir SMTP gönderimi mesajın gerçek bir dış alıcının e-posta kutusuna ulaştığı anlamına **gelmez**; gönderilen tüm e-postalar Mailtrap kontrol panelindeki Sandbox gelen kutusunda güvenle yakalanır ve incelenir.

#### Adım Adım Mailtrap Kurulumu
1. [Mailtrap](https://mailtrap.io/) hesabınıza giriş yapın ve **Email Testing → Inboxes** bölümünden bir Sandbox gelen kutusu seçin (veya oluşturun).
2. Gelen kutusunun **SMTP Settings** sekmesinden `Host`, `Port`, `Username` ve `Password` bilgilerini alın.
3. Kök dizindeki `.env` dosyanıza (asla Git'e eklemeyin) aşağıdaki değişkenleri kendi değerlerinizle ekleyin:

```env
MAIL_ENABLED=True
SMTP_HOST=sandbox.smtp.mailtrap.io
SMTP_PORT=2525
SMTP_USERNAME=your_mailtrap_username
SMTP_PASSWORD=your_mailtrap_password
SMTP_FROM_EMAIL=noreply@example.com
SMTP_FROM_NAME="Istanbul University Alumni Tracking System"
SMTP_USE_TLS=True
SMTP_USE_SSL=False
SMTP_TIMEOUT=10
```

4. Uygulamayı yeniden başlatın (`uvicorn app.main:app --reload` veya `docker compose up --build`).
5. Yönetici hesabıyla `/admin/email-test` sayfasına girerek bağlantıyı doğrulayın ve iletilen mesajı Mailtrap Sandbox gelen kutusunda kontrol edin.

### 4. Yönetici Paneli E-posta Test Aracı (`/admin/email-test`)

Yalnızca `admin` rolüne sahip yöneticilerin erişebildiği `/admin/email-test` sayfası üzerinden canlı SMTP doğrulaması yapılabilir:
- **Erişim Denetimi:** `AuthenticationMiddleware` ve `Depends(require_role("admin"))` ile korunur; oturumu olmayan kullanıcılar `/login`'e yönlendirilir (`303` / API'de `401`), yönetici olmayan roller (`alumnus`, `student`, `academician`) `403 Forbidden` alır.
- **Güvenli Durum Özeti:** Sayfa yüklendiğinde hiçbir e-posta otomatik gönderilmez. Yalnızca hassas olmayan durum bilgileri (`MAIL_ENABLED`, yapılandırma tamamlanma durumu, `SMTP_HOST`, `SMTP_PORT`, gönderici adresi, TLS/SSL modu, kimlik doğrulamanın tanımlı olup olmadığı ve Mailtrap Sandbox uyarısı) gösterilir; **kullanıcı adı, parola ve gizli anahtarlar asla görüntülenmez**.
- **CSRF & Alıcı Doğrulaması:** Form, oturuma bağlı Synchronizer CSRF token taşır; alıcı e-posta formatı ve CR/LF enjeksiyon koruması sunucu tarafında doğrulanır.
- **Hız Sınırı (Rate Limiting):** Yanlışlıkla art arda gönderimi önlemek için yönetici başına minimum bekleme süresi (`EMAIL_TEST_COOLDOWN_SECONDS`, varsayılan 10 sn) ve 5 dakikalık pencere sınırı (en fazla 5 gönderim) uygulanır; aşım durumunda `HTTP 429 Too Many Requests` ve `Retry-After` başlığı döndürülür.
- **Tanımlanabilir Test Mesajı:** `Alumni Tracking System - Test Email` konu başlığıyla, hem HTML hem düz metin gövde, UTC tarih/saat ve benzersiz test kimliği (`TEST-...`) ile gönderilir; sonuç arayüzde **Başarılı / Atlandı / Başarısız / Hız Sınırı** olarak net biçimde raporlanır.

### 5. Geliştirme, Test ve Güvenlik İlkeleri
- **SMTP Olmadan Çalışma:** `SMTP_HOST`, `SMTP_PORT` veya `SMTP_FROM_EMAIL` eksik ya da geçersizse uygulama sorunsuz açılır ve çalışır; `EmailService` ağ bağlantısı açmadan `EmailResult(success=False, skipped=True, ...)` döndürür.
- **Testlerde Gerçek E-posta Gönderilmez:** Otomatik test ortamında (`APP_ENV=test`, `TESTING=true` veya `unittest` çalışırken) varsayılan `Settings` tabanlı gönderimler otomatik olarak bastırılır (`suppress_send=True`). Birim testleri (`tests/test_email_service.py` ve `tests/test_admin_email_test.py`) tamamen mock'lanmış `smtplib.SMTP` / `smtplib.SMTP_SSL` bağlantıları kullanır.
- **Sırların Korunması ve Hata Yönetimi:** `SMTPConfig.__repr__` parolayı `***` olarak maskeler; `app.services.email` logger'ı hata kayıtlarında parolayı asla yazmaz. CR/LF başlık enjeksiyonu denetlenir; Jinja2 HTML şablonları `autoescape` ile XSS'e karşı korunur.
- **Zarif Hata Yönetimi:** `SMTPAuthenticationError`, `SMTPRecipientsRefused`, `SMTPConnectError`, `SMTPException`, `TimeoutError` ve `OSError` yakalanır, loglanır ve varsayılan olarak `EmailResult(success=False, skipped=False, error=...)` döndürülür. İstisna fırlatılması istenen durumlarda `raise_on_error=True` ile `EmailDeliveryError` alınabilir.

### 6. Kullanım Örnekleri

#### Düz Metin veya HTML E-posta Gönderimi
```python
from app.services.email_service import EmailService

# Düz metin (Plain-text)
result = EmailService.send_email(
    to_email="mezun@example.com",
    subject="Duyuru Bilgilendirmesi",
    text_body="Merhaba, yeni kariyer ilanları portalda yayımlandı.",
)

# Multipart (Plain-text + HTML)
result = EmailService.send_email(
    to_email=["mezun1@example.com", "mezun2@example.com"],
    cc="koordinator@example.com",
    subject="Mezunlar Buluşması",
    text_body="İstanbul Üniversitesi Mezunlar Buluşmasına davetlisiniz.",
    html_body="<h2>Mezunlar Buluşması</h2><p>Etkinliğimize davetlisiniz.</p>",
)
```

#### Jinja2 Şablonlu E-posta ve Bildirim Yardımcıları
```python
from app.services.email_service import EmailService

# Kayıt onay / hoş geldiniz e-postası
EmailService.send_welcome_email(
    user={
        "name": "Ayşe Yılmaz",
        "email": "ayse@example.com",
        "department": "Bilgisayar Mühendisliği",
        "graduation_year": 2024,
    },
    login_url="https://alumni.istanbul.edu.tr/login",
)

# Genel bildirim şablonu (diğer modüller tarafından yeniden kullanılabilir)
EmailService.send_notification_email(
    to_email="ogrenci@example.com",
    subject="Başvuru Durumu Güncellendi",
    title="İş Başvurunuz İncelendi",
    message="Başvurunuzun durumu güncellendi. Detaylar için panele göz atabilirsiniz.",
    recipient_name="Ali Kaya",
    action_url="https://alumni.istanbul.edu.tr/applications",
    action_text="Başvurularımı Görüntüle",
)
```

---

## 💻 Yerel Kurulum ve Çalıştırma

### 1. Gereksinimler
- Python 3.9 veya daha güncel bir sürüm
- `pip` paket yöneticisi

### 2. Depoyu Hazırlama & Sanal Ortam (Virtual Environment)
Terminalinizde proje dizinine gelin:

```bash
cd alumni-tracking-system
```

Python sanal ortamı oluşturun ve aktif edin:

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Bağımlılıkları Yükleme
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Uygulamayı Başlatma
Uvicorn ile uygulamayı canlı yeniden yükleme (`--reload`) modunda başlatın:

```bash
uvicorn app.main:app --reload --port 8000
```

Uygulama başarıyla başlatıldığında aşağıdaki adresleri tarayıcınızda açabilirsiniz:
- **Açılış Sayfası (Landing Page):** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Hakkında Sayfası:** [http://127.0.0.1:8000/about](http://127.0.0.1:8000/about)
- **Swagger API Dokümantasyonu:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) (FastAPI tarafından otomatik olarak sağlanır)
- **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 🐳 Docker ve Docker Compose ile Çalıştırma

Sisteminizde Docker ve Docker Compose yüklü ise, uygulamayı ve PostgreSQL veritabanını tek bir komutla ayağa kaldırabilirsiniz:

```bash
docker compose up --build
```

Arka planda (detached modda) çalıştırmak için:
```bash
docker compose up -d --build
```

Durdurmak için:
```bash
docker compose down
```

---

## 🔮 Gelecek Aşamalar (Roadmap)

- [x] **Aşama 1 (Tamamlandı):** Katmanlı mimari iskeleti, HTML/CSS arayüzü, Swagger dokümantasyonu, test uç noktaları ve Docker konfigürasyonu.
- [x] **Aşama 2 (Tamamlandı):** PostgreSQL üzerinde Kullanıcı, İş İlanları, Başvurular ve Duyurular tablolarının SQLAlchemy modelleri ile tanımlanması ve Alembic migrasyonları.
- [x] **Aşama 3 (Tamamlandı):** Kriptografik imzalı sunucu oturumları (signed sessions), CSRF savunması, kimlik doğrulama ara yazılımı, role özel sayfalar ve kullanıcı rolleri (Öğrenci, Mezun, Akademisyen, Admin).
- [ ] **Aşama 4:** Gelişmiş mezun arama, filtreleme, kariyer geçmişi ekleme ve mentorluk modülleri.
- [ ] **Aşama 5:** Veri analitiği ve üniversite mezun istihdam raporları paneli.

---

**Geliştirici:** İstanbul Üniversitesi Web Programlama Dersi Öğrencisi  
**Telif Hakkı:** &copy; 2026 İstanbul Üniversitesi. Tüm hakları saklıdır.

## Database Migrations (Alembic)

This project uses Alembic to manage PostgreSQL database schema changes.

### Apply migrations

After configuring the database connection and starting PostgreSQL:

    docker compose exec web alembic upgrade head

### Check migration status

    docker compose exec web alembic current

### Create a new migration

After updating the SQLAlchemy models:

    docker compose exec web alembic revision --autogenerate -m "describe change"

Review generated migrations before applying them.

### Existing databases

If the announcements table already exists, verify its schema before using
`alembic stamp head`. This records the migration without recreating the table.

For a fresh database, use `alembic upgrade head` instead.

### Run tests

    ./venv/bin/python -m unittest discover -s tests -t . -q

## Factory and Seed

This project includes an Announcement Factory and a database seeder.

### Generate sample announcements

The factory generates sample announcement data without saving it to the database.

    ./venv/bin/python -c "from app.factories.announcement_factory import AnnouncementFactory; print(AnnouncementFactory.create_batch(5))"

### Seed the database

After configuring PostgreSQL and applying Alembic migrations:

    ./venv/bin/python -m app.seeds.announcement_seed

The seed command inserts five sample announcements if they do not already exist.
Running it again skips announcements with matching titles.

Existing announcements are not deleted.

### Run tests

    ./venv/bin/python -m unittest discover -s tests -t . -q

## CRUD Interfaces with Database Connection

The Announcement CRUD interfaces are connected to PostgreSQL through SQLAlchemy.

### Architecture

- API routes: app/api/announcement_routes.py
- Controller: app/controllers/api_announcement_controller.py
- Service: app/services/announcement_service.py
- ORM model: app/models/announcement.py
- Database connection: app/core/database.py

### Supported Announcement Operations

- Create: POST /api/announcements
- Read all: GET /api/announcements
- Read one: GET /api/announcements/{id}
- Update: PUT /api/announcements/{id}
- Partial update: PATCH /api/announcements/{id}
- Delete: DELETE /api/announcements/{id}

Announcement data is stored persistently in PostgreSQL.

### Verification

The unified test suite passed all 145 tests.

## Job Postings Validation & REST API

Job postings are validated via Pydantic v2 schemas and backed by PostgreSQL through SQLAlchemy ORM.

### Validation Rules

- **`title`**: Required, string, minimum 1 character, maximum 120 characters (`min_length=1, max_length=120`). Exceeding 120 characters triggers HTTP 422 Unprocessable Entity.
- **`company_name`**: Required, string, minimum 1 character (`min_length=1`). Missing or empty value triggers HTTP 422.
- **`location` / `city`**: Optional string. If `city` is supplied without `location`, the schema automatically resolves `city` to `location`.
- **`description`**: Optional string. Defaults to `""` in the database to maintain full compatibility with non-null table constraints.
- **`employment_type`**: Optional string (e.g. `Full-time`, `Internship`, `Hybrid`, `Remote`).

### Job Postings Endpoints

- **List Job Postings:** `GET /api/job-postings`
- **Create Job Posting:** `POST /api/job-postings` (Returns `201 Created` on success, `422` on validation error)
- **Get Job Posting:** `GET /api/job-postings/{id}` (Returns `404` if not found)
- **Update Job Posting (PUT):** `PUT /api/job-postings/{id}` (Full update with validation)
- **Patch Job Posting (PATCH):** `PATCH /api/job-postings/{id}` (Partial update with validation)
- **Delete Job Posting:** `DELETE /api/job-postings/{id}` (Returns `200 OK` on deletion)

### Web Interface & Applications

- **View Job Postings:** `GET /jobs`
- **Apply for a Job:** `GET /jobs/{job_id}/apply`
- **Submit Application:** `POST /jobs/{job_id}/apply`
- **View Submitted Applications:** `GET /applications`

### Application REST API

- `GET /api/applications`
- `POST /api/applications`
- `GET /api/applications/{id}`
- `PATCH /api/applications/{id}`
- `DELETE /api/applications/{id}`
- `GET /api/users/{user_id}/applications`
- `GET /api/job-postings/{job_posting_id}/applications`

---

## Observability & Error Handling

### 1. HTTP Request Logging Middleware

The system includes an ASGI middleware (`RequestLoggingMiddleware` in `app/core/middleware.py`) that logs every HTTP transaction with:
- **Timestamp:** UTC ISO format (`YYYY-MM-DD HH:MM:SS UTC`)
- **Method:** `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, etc.
- **Path:** Request URL path (e.g. `/api/job-postings`)
- **Response Status:** HTTP status code (e.g. `200`, `201`, `404`, `422`, `500`)
- **Duration:** Request processing time in milliseconds (e.g. `1.54ms`)

Log output is formatted and streamed via standard Python logging.

### 2. Safe Global 5xx Exception Handling

Unexpected server-side errors are caught by `global_exception_handler` (`app/core/exceptions.py`):
- **Server-side Security:** Full error stack traces and internal diagnostics are written to `logs/error.log` via Python logging (`exc_info=True`).
- **Client-side Shielding:** Users never receive sensitive tracebacks, database credentials, or internal file paths.
- **Response Format:**
  - **API Requests (`/api/*` or JSON clients):** Clean JSON with status code `500`:
    ```json
    {
      "status": "error",
      "message": "Internal Server Error",
      "detail": "An unexpected error occurred. Please contact system administrator if this persists."
    }
    ```
  - **Browser Requests:** Branded HTML `500.html` page with status code `500`.

### 3. Custom 404 Handling

The application distinguishes between browser and API requests on 404 Not Found:
- **Browser Routes:** Renders a styled, responsive `404.html` page (in Istanbul University navy `#0f2744` and gold `#d97706` theme) with navigation links to Home, Job Postings, and Announcements.
- **API Routes (`/api/*` or JSON clients):** Returns a structured JSON 404 envelope:
  ```json
  {
    "status": "error",
    "message": "Resource not found",
    "detail": "Not Found"
  }
  ```

### 4. Error Logging & Git Configuration

- Error logs are written to `logs/error.log` using Python `logging.FileHandler`.
- `.gitignore` includes `logs/` and `*.log` to guarantee that runtime logs are never committed to the repository.

### 5. Optional Sentry Integration (FastAPI + Privacy Scrubbing)

The application supports optional error monitoring via the official Sentry Python SDK (`sentry-sdk[fastapi]`) configured in `app/core/sentry.py` and initialized in `app/main.py`:

| Environment Variable | Default | Description |
| :--- | :--- | :--- |
| `SENTRY_DSN` | *(unset)* | Sentry project DSN. When unset or empty, Sentry is completely disabled (zero overhead). |
| `SENTRY_ENVIRONMENT` | `APP_ENV` | Logical environment tag reported to Sentry (e.g., `development`, `staging`, `production`). |
| `SENTRY_TRACES_SAMPLE_RATE` | `0.0` | Performance tracing sample rate (`0.0` to `1.0`). Disabled by default. |
| `SENTRY_RELEASE` | `alumni-tracking-system@<version>` | Release identifier attached to events. |

**Privacy & Data Scrubbing Guarantees:**
- `send_default_pii=False` is strictly enforced on `sentry_sdk.init(...)`.
- A recursive `before_send` hook (`sentry_before_send` in `app/core/sentry.py`) removes `event["user"]`, `request.cookies`, and redacts (`[Filtered]`) sensitive headers (`Authorization`, `Cookie`, `Set-Cookie`), request payloads, query parameters (`?token=...`), breadcrumbs, extra context, and exception stack-frame local variables containing passwords, session tokens, CSRF tokens, verification/reset tokens, SMTP credentials (`SMTP_USERNAME`, `SMTP_PASSWORD`), `SECRET_KEY`, or email addresses.
- Automated tests never send network events to Sentry.

### 6. Email Verification & Password Reset Security

- **Email Verification (Stage 1):**
  - Newly registered accounts (`POST /register`, `POST /api/register`) are stored with `is_verified=False` and receive an HTML + plain-text verification email containing a single-use, expiring verification link (`GET /verify-email?token=...`, `POST /api/verify-email`).
  - Only SHA-256 token hashes are stored in PostgreSQL (`email_verification_tokens`); raw tokens are never stored or logged.
  - Unverified accounts are blocked from logging in (`HTTP 403`) and blocked at middleware level (`AuthenticationMiddleware`) from accessing authenticated features, while pre-existing accounts and admin accounts remain preserved.
  - Users can request a fresh link via `GET/POST /resend-verification` or `POST /api/resend-verification` (CSRF-protected web form, rate-limited, generic anti-enumeration response).
- **Password Reset (Stage 2):**
  - Users can request a reset link via `GET/POST /forgot-password` or `POST /api/forgot-password` (CSRF-protected web form, IP + email rate limiting with `HTTP 429` & `Retry-After`, generic anti-enumeration response).
  - Passwords are **never** emailed; only a single-use, expiring reset link (`GET/POST /reset-password`, `POST /api/reset-password`) is sent via `EmailService` (Mailtrap-compatible SMTP).
  - Consuming a reset token immediately invalidates the token, invalidates sibling unused tokens, updates the PBKDF2-HMAC-SHA256 password hash, and revokes all active sessions for that user.
- **Configuration (`.env`):**
  - `APP_BASE_URL=http://localhost:8000` (trusted base URL for email links; prevents Host header injection)
  - `EMAIL_VERIFICATION_TOKEN_EXPIRE_MINUTES=1440` (24 hours)
  - `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=30` (30 minutes)

---

## Automated Test Results

Run all test suites including job posting validation, middleware logging, 404 and 5xx behavior:

```bash
./venv/bin/python -m unittest discover -s tests -t . -q
```

**Result:**
```
Ran 145 tests in 0.324s

OK
```
All 145 tests passed successfully with 0 failures and 0 regressions.

---

## Postman-Ready Negative Test Examples

Use the following negative test scenarios in Postman or cURL to verify input validation, 404 routing, and safe 5xx handling:

### 1. Job Posting Validation: Title Exceeds 120 Characters (HTTP 422)

**Endpoint:** `POST http://localhost:8000/api/job-postings`  
**Headers:** `Content-Type: application/json`

**Request Body:**
```json
{
  "title": "Senior Staff Principal Solutions Architect Leading Enterprise Distributed Systems Cloud Infrastructure Automation And Security Engineering Operations",
  "company_name": "Tech Corp"
}
```

**Expected Response (HTTP 422 Unprocessable Entity):**
```json
{
  "detail": [
    {
      "type": "string_too_long",
      "loc": ["body", "title"],
      "msg": "String should have at most 120 characters",
      "input": "Senior Staff Principal Solutions Architect Leading Enterprise Distributed Systems Cloud Infrastructure Automation And Security Engineering Operations",
      "ctx": {"max_length": 120}
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:8000/api/job-postings \
  -H "Content-Type: application/json" \
  -d '{"title": "Senior Staff Principal Solutions Architect Leading Enterprise Distributed Systems Cloud Infrastructure Automation And Security Engineering Operations", "company_name": "Tech Corp"}'
```

---

### 2. Job Posting Validation: Missing Title (HTTP 422)

**Endpoint:** `POST http://localhost:8000/api/job-postings`  
**Headers:** `Content-Type: application/json`

**Request Body:**
```json
{
  "company_name": "TechCorp"
}
```

**Expected Response (HTTP 422 Unprocessable Entity):**
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "title"],
      "msg": "Field required"
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:8000/api/job-postings \
  -H "Content-Type: application/json" \
  -d '{"company_name": "TechCorp"}'
```

---

### 3. Job Posting Validation: Missing Company Name (HTTP 422)

**Endpoint:** `POST http://localhost:8000/api/job-postings`  
**Headers:** `Content-Type: application/json`

**Request Body:**
```json
{
  "title": "Backend Developer"
}
```

**Expected Response (HTTP 422 Unprocessable Entity):**
```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "company_name"],
      "msg": "Field required"
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:8000/api/job-postings \
  -H "Content-Type: application/json" \
  -d '{"title": "Backend Developer"}'
```

---

### 4. Custom 404 for API Route (HTTP 404 JSON)

**Endpoint:** `GET http://localhost:8000/api/nonexistent-endpoint`  
**Headers:** `Accept: application/json`

**Expected Response (HTTP 404 Not Found):**
```json
{
  "status": "error",
  "message": "Resource not found",
  "detail": "Not Found"
}
```

**cURL:**
```bash
curl -X GET http://localhost:8000/api/nonexistent-endpoint \
  -H "Accept: application/json"
```

---

### 5. Custom 404 for Browser Route (HTTP 404 HTML)

**Endpoint:** `GET http://localhost:8000/sayfa-bulunamadi-ornek`  
**Headers:** `Accept: text/html`

**Expected Response (HTTP 404 Not Found):**
HTML page rendering the custom Istanbul University 404 template (`404.html`) with header, brand logo, navigation buttons, and status code 404.

**cURL:**
```bash
curl -i -X GET http://localhost:8000/sayfa-bulunamadi-ornek \
  -H "Accept: text/html"
```

---

### 6. Safe 5xx Server Error Simulation (HTTP 500 JSON)

**Endpoint:** `GET http://localhost:8000/api/test/error-500`  
**Headers:** `Accept: application/json`

**Expected Response (HTTP 500 Internal Server Error):**
```json
{
  "status": "error",
  "message": "Internal Server Error",
  "detail": "An unexpected error occurred. Please contact system administrator if this persists."
}
```
*Note: The actual stack trace is recorded safely on the server in `logs/error.log` without exposing sensitive details to the client.*

**cURL:**
```bash
curl -X GET http://localhost:8000/api/test/error-500 \
  -H "Accept: application/json"
```
## Brand Guidelines

For information about the project's brand identity, colors, typography, and visual guidelines, see [Brand Guidelines](brand.md).

For information about the design system, design tokens, and UI specifications, see [Design Guidelines](design.md).
