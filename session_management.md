# 🍪 Session Management — Login Kekal dengan `tower-sessions`

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Axum Guide](axum_guide.md), [Web Security](web_security.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara cookie, sesi pelayan dan JWT
> - pasang `tower-sessions` dengan flag cookie yang betul
> - laksana login dengan `cycle_id` dan logout dengan `flush`
> - kawal tamat tempoh `OnInactivity` dan pilih store production (Redis)
> - uji aliran login tanpa rangkaian dengan `oneshot`
>
> ➡️ **Seterusnya:** [Audit Trail & Logging](audit_trail_logging.md) · 🔗 **Berkaitan:** [Web Security](web_security.md), [Redis Integration](redis_integration.md), [Askama Templating](askama_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: sesi pelayan (*server-side session*) dalam Axum dengan
> `tower-sessions`, flag cookie sesi, login dan logout yang selamat (termasuk *session
> fixation*), tamat tempoh, dan store production (Redis). Hash kata laluan, CSRF dan RBAC
> ada dalam [Web Security](web_security.md); JWT untuk API ada di sana juga.
>
> Versi yang diuji: axum 0.8, tower-sessions 0.15, tower-sessions-redis-store 0.17 (fred 10),
> rustc 1.100.1. Aplikasi axum 0.7: lihat [nota versi](#-nota-versi-aplikasi-axum-07) di Bab 6.

---

## 🎬 Senario: Portal Staf

Anda membina portal staf dengan Axum dan Askama. Pengguna log masuk sekali, kemudian
melawat banyak halaman tanpa perlu log masuk semula. Selepas pelancaran, laporan berikut
masuk:

```text
1. "Saya klik Log Keluar, tetapi butang Back masih menunjukkan profil saya — dan muat semula berjaya!"
2. "Saya sedang membaca laporan panjang selama 40 minit, kemudian tiba-tiba dilog keluar."
3. "Bila saya log masuk ke aplikasi cuti di port 4000, saya terkeluar dari portal di port 3000."
4. Juruaudit: "Seseorang boleh menanam ID sesi pada pelayar mangsa sebelum mangsa log masuk."
5. Selepas restart pelayan, semua pengguna terkeluar.
```

Setiap laporan itu berpunca daripada satu keputusan tentang sesi. Bab ini menerangkan
setiap satu, dan menunjukkan output sebenar daripada Router Axum yang diuji tanpa rangkaian.

## 🤔 Fikir Dulu

1. Apa sebenarnya yang disimpan dalam cookie sesi: nama pengguna, atau sesuatu yang lain?
2. Kenapa ID sesi patut **ditukar** sebaik sahaja pengguna log masuk?
3. Cookie untuk `localhost:3000` dan `localhost:4000`: adakah pelayar menyimpannya berasingan?
4. Pengguna yang hanya **membaca** halaman selama 40 minit: adakah tempoh sesi 30 minit
   "tidak aktif" dilanjutkan?

---

## 🗺️ Visual: Satu Permintaan dengan Sesi

```text
Pelayar                      SessionManagerLayer                 Store (Memory / Redis)
───────                      ───────────────────                 ──────────────────────
GET /profil
Cookie: portal_sid=Xk3…  ──► baca ID daripada cookie
                             Session diletak dalam permintaan
                                     │
                             handler: session.get("pengguna") ──► muat rekod Xk3…  (malas:
                                     │                       ◄── { pengguna: {...} }  hanya
                                     ▼                                                bila diguna)
                             respons handler
                             sesi DIUBAH?  ── ya ──────────► simpan rekod ──► Set-Cookie
                                     │  tidak → tiada apa-apa ditulis
                             sesi KOSONG dan ada cookie? → buang cookie
◄── 200 OK
```

Login dan logout yang betul:

```text
LOGIN   sahkan kata laluan → session.cycle_id() → session.insert("pengguna", …) → Set-Cookie: ID BARU
LOGOUT  session.flush()    → rekod dipadam di store → Set-Cookie: portal_sid=; Max-Age=0
```

## 🧥 Analogi: Kaunter Simpan Beg

Di muzium, anda serahkan beg di kaunter dan menerima **tiket bernombor**. Beg kekal di rak
kaunter (store). Anda hanya membawa tiket (cookie). Setiap kali anda kembali, petugas melihat
nombor tiket dan mengambil beg anda.

- Tiket tidak mengandungi isi beg. Orang yang mencuri tiket boleh mengambil beg itu, jadi
  tiket mesti disorok daripada JavaScript (`HttpOnly`) dan hanya dihantar melalui HTTPS (`Secure`).
- Bila anda menjadi ahli VIP (log masuk), petugas memberi **tiket baru** dan memusnahkan yang
  lama. Kalau tidak, sesiapa yang sempat menyalin tiket lama anda kini pemegang tiket VIP
  (*session fixation*).
- Bila anda pulang (logout), beg dikeluarkan dan tiket dibatalkan.
- JWT pula seperti **surat bertandatangan** yang anda bawa sendiri: kaunter tidak perlu rak,
  tetapi surat yang sudah dikeluarkan sukar dibatalkan sebelum tarikh luputnya.

---

## Peta Pembelajaran

```text
Bab 1  → Cookie, sesi pelayan atau JWT?
Bab 2  → tower-sessions asas: Session, MemoryStore, SessionManagerLayer
Bab 3  → Flag cookie: HttpOnly, Secure, SameSite, nama dan path
Bab 4  → Login dan logout yang betul: cycle_id, flush, apa yang disimpan
Bab 5  → Tamat tempoh: OnInactivity, dan kenapa membaca tidak melanjutkannya
Bab 6  → Store production: Redis (dan nota versi axum 0.7)
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 ralat
🏗️     → Makmal: Login, Profil, Logout — Diuji Tanpa Rangkaian
```

---

# BAB 1: Cookie, Sesi Pelayan atau JWT? ⚖️

| | Cookie biasa | Sesi pelayan (bab ini) | JWT |
|---|---|---|---|
| Di mana data disimpan | Pelayar | **Pelayan** (store); pelayar hanya pegang ID | Dalam token yang dibawa pelanggan |
| Saiz | Kecil (~4 KB) | Tiada had praktikal | Membesar dengan setiap claim |
| Batalkan serta-merta (logout, sekat akaun) | — | ✔ Padam rekod | ❌ Sah sehingga `exp`, kecuali ada senarai sekatan |
| Perlu store | Tidak | Ya (Memory, Redis, DB) | Tidak (kecuali untuk sekatan) |
| Sesuai untuk | Pilihan UI (bahasa, tema) | **Aplikasi web dengan halaman HTML** (Askama) | API untuk aplikasi mudah alih atau antara servis |
| Risiko utama | Diubah oleh pengguna | ID dicuri, fixation, CSRF | Token dicuri, tidak boleh dibatalkan |

**Peraturan praktikal:** aplikasi web yang memaparkan HTML → sesi pelayan. API tanpa
pelayar → token. JWT: [Web Security › JWT Authentication](web_security.md#jwt-authentication).

---

# BAB 2: `tower-sessions` Asas 🧱

```toml
[dependencies]
axum = "0.8"
tokio = { version = "1", features = ["full"] }
tower-sessions = "0.15"
serde = { version = "1", features = ["derive"] }
```

Tiga bahagian:

- **`SessionManagerLayer`** — middleware Tower: baca cookie, muat dan simpan sesi.
- **Store** — tempat rekod disimpan. `MemoryStore` untuk pembangunan dan ujian; Redis untuk
  production (Bab 6).
- **`Session`** — extractor dalam handler: `get`, `insert`, `remove`, `cycle_id`, `flush`.

```rust
use axum::{Router, routing::get};
use tower_sessions::{MemoryStore, Session, SessionManagerLayer};

async fn kiraan(session: Session) -> String {
    // get::<T> mengembalikan Result<Option<T>>: ralat store, atau tiada nilai
    let n: u32 = session.get("n").await.unwrap_or(None).unwrap_or(0);
    // Nilai mesti Serialize; ia disimpan dalam rekod sesi di store
    session.insert("n", n + 1).await.ok();
    format!("Anda telah melawat halaman ini {} kali", n + 1)
}

#[tokio::main]
async fn main() {
    let lapisan_sesi = SessionManagerLayer::new(MemoryStore::default())
        .with_secure(false); // HTTP biasa semasa pembangunan; lihat Bab 3

    let app = Router::new().route("/", get(kiraan)).layer(lapisan_sesi);

    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    println!("Buka http://127.0.0.1:3000 dan muat semula beberapa kali");
    axum::serve(listener, app).await.unwrap();
}
```

Perkara yang perlu diperhati:

- Semua operasi sesi `async` dan mengembalikan `Result`, kerana store sebenar (Redis, DB)
  boleh gagal. `unwrap_or`/`ok()` di atas hanya untuk ringkas; lihat makmal untuk cara
  mengendalikannya dengan betul.
- Pelawat yang belum disimpan apa-apa dalam sesinya **tidak** mendapat cookie, dan tiada
  rekod dibuat. Sesi hanya wujud selepas `insert` pertama.
- `.layer(...)` mesti dipasang pada Router yang mengandungi handler itu. Tanpanya, extractor
  `Session` gagal dengan 500 (Ralat 1).

---

# BAB 3: Flag Cookie 🚩

Nilai lalai `SessionManagerLayer::new` dalam tower-sessions 0.15 (dibaca daripada kod
sumber `SessionConfig::default`):

| Tetapan | Lalai | Maksud | Cadangan |
|---|---|---|---|
| `with_name` | `"id"` | Nama cookie | **Nama unik per aplikasi**, cth. `portal_sid` (lihat di bawah) |
| `with_http_only` | `true` | JavaScript tidak boleh membaca cookie | Kekalkan `true` |
| `with_secure` | `true` | Cookie hanya dihantar melalui HTTPS | `true` di production; `false` hanya untuk HTTP tempatan |
| `with_same_site` | `Strict` | Bila cookie dihantar dari tapak lain | `Lax` biasanya lebih sesuai (lihat di bawah) |
| `with_expiry` | `None` (tiada `Max-Age`) | Cookie hilang bila pelayar ditutup | `Expiry::OnInactivity(...)` (Bab 5) |
| `with_path` | `"/"` | Laluan yang menerima cookie | Laluan asas aplikasi kalau berkongsi domain |

Set-Cookie sebenar daripada makmal (`with_name("demo_sid")`, `with_secure(false)`,
`SameSite::Lax`, `OnInactivity` 30 minit):

```text
Set-Cookie: demo_sid=<id>; HttpOnly; SameSite=Lax; Path=/; Max-Age=1800
```

Tiada `Secure` kerana makmal menggunakan `with_secure(false)`. Di production, atribut itu mesti ada.

**Kenapa nama unik?** Pelayar mengasingkan cookie mengikut **domain dan path, bukan port**
(RFC 6265). Dua aplikasi di `localhost:3000` dan `localhost:4000` yang kedua-duanya
menggunakan nama lalai `id` akan menimpa cookie satu sama lain. Itulah laporan 3 dalam senario.
Perkara yang sama berlaku untuk beberapa aplikasi di bawah satu domain di belakang reverse
proxy. Guna nama unik, dan `with_path` kalau setiap aplikasi ada laluan asasnya sendiri.

**`Strict` vs `Lax`:**

- `Strict`: cookie tidak dihantar langsung bila pengguna datang dari tapak lain, termasuk
  bila mengklik pautan dalam e-mel. Pengguna kelihatan "terkeluar" pada halaman pertama.
- `Lax`: cookie dihantar untuk navigasi biasa (klik pautan, GET), tetapi tidak untuk `POST`
  dari tapak lain. Ini lapisan pertama pertahanan CSRF, **bukan** pengganti token CSRF:
  [Web Security › CSRF](web_security.md#bahagian-7-csrf-protection-).

**`HttpOnly` dan XSS.** `HttpOnly` menghalang skrip yang disuntik daripada **membaca** ID
sesi, tetapi skrip itu masih boleh menghantar permintaan dari halaman anda dengan cookie
mangsa. Pertahanan sebenar ialah mencegah XSS: [Web Security › XSS](web_security.md#bahagian-6-xss-prevention-).

---

# BAB 4: Login dan Logout yang Betul 🔑

```rust,ignore
async fn login(session: Session, Form(borang): Form<BorangLogin>) -> Result<Redirect, StatusCode> {
    let pengguna = sahkan_kata_laluan(&borang).await?;           // Argon2: Web Security › Bahagian 2
    session.cycle_id().await.map_err(ralat_dalaman)?;            // 1. ID BARU
    session.insert("pengguna", PenggunaSesi { id: pengguna.id, nama: pengguna.nama })
        .await.map_err(ralat_dalaman)?;                          // 2. simpan identiti sahaja
    Ok(Redirect::to("/profil"))
}

async fn logout(session: Session) -> Result<Redirect, StatusCode> {
    session.flush().await.map_err(ralat_dalaman)?;               // padam rekod + buang cookie
    Ok(Redirect::to("/"))
}
```

## `cycle_id()` dan Session Fixation

*Session fixation*: penyerang memperoleh ID sesi yang sah (contohnya dengan melawat laman anda
sebagai pelawat), kemudian memaksa pelayar mangsa menggunakan ID itu. Syaratnya: sesi sebelum
login itu mesti **wujud di store**, iaitu aplikasi menyimpan sesuatu untuk pelawat tanpa nama
(token CSRF, troli, mesej flash, atau kaunter `lawatan` dalam makmal). ID yang tidak dikenali
store tidak diguna semula. Kebanyakan aplikasi sebenar memang menyimpan token CSRF sebelum login,
jadi panggil `cycle_id()` setiap kali login, tanpa pengecualian. Bila mangsa log masuk
dan pelayan **mengekalkan** ID yang sama, penyerang kini memegang sesi yang sudah log masuk.

`cycle_id()` menjana ID baru dan memadam rekod lama di store. Output sebenar makmal, di mana
cookie A ialah cookie pelawat sebelum login dan cookie B ialah cookie selepas login:

```text
Dengan cycle_id():
   ID sesi bertukar selepas login? true
6. /profil dengan cookie LAMA  → 401 Unauthorized

Tanpa cycle_id() (baris itu dibuang):
   ID sesi bertukar selepas login? false
6. /profil dengan cookie LAMA  → 200 OK
```

Tanpa `cycle_id()`, cookie yang wujud **sebelum** login kini membuka profil pengguna.

## Apa yang Disimpan dalam Sesi

**Sesi menyatakan SIAPA; pangkalan data menyatakan SAMA ADA dia masih dibenarkan.**

- Simpan ID pengguna (dan mungkin nama untuk paparan). Jangan simpan kata laluan, hash
  kata laluan, atau senarai kebenaran yang panjang.
- Semak status akaun dan peranan daripada DB pada setiap permintaan yang memerlukannya
  (atau dengan cache yang pendek). Kalau peranan disalin ke dalam sesi semasa login, menyekat
  akaun atau membuang peranan admin tidak berkesan sehingga sesi itu tamat.
- `tower-sessions` tidak boleh mencari "semua sesi milik pengguna 7". Untuk "log keluar
  daripada semua peranti" atau selepas tukar kata laluan, simpan nombor versi sesi dalam
  jadual pengguna, salin ke sesi semasa login, dan tolak permintaan bila kedua-duanya berbeza.

## Logout: `flush()`

`flush()` mengosongkan data, memadam rekod di store, dan menghantar cookie pemadam. Output
sebenar makmal (tarikh `Expires` diganti kerana ia berubah setiap hari):

```text
7. logout                      → 303 See Other
   Set-Cookie: demo_sid=; Path=/; Max-Age=0; Expires=<setahun lalu>
8. /profil selepas logout      → 401 Unauthorized
```

Langkah 8 menggunakan cookie lama yang disalin sebelum logout: ia ditolak kerana rekodnya
sudah tiada di store. Hanya membuang cookie di pelayar (tanpa memadam rekod) tidak cukup.

**Laporan 1 dalam senario** (butang Back) berpunca daripada cache pelayar, bukan sesi: halaman
lama dipaparkan daripada cache tanpa permintaan baru. Muat semula yang "berjaya" bermakna sesi
tidak dipadam. Untuk halaman sulit, hantar juga `Cache-Control: no-store`
([Web Security › Security Headers](web_security.md#bahagian-9-security-headers-)).

---

# BAB 5: Tamat Tempoh ⏳

```rust,ignore
use tower_sessions::{Expiry, cookie::time::{Duration, OffsetDateTime}};

Expiry::OnSessionEnd                          // cookie hilang bila pelayar ditutup
Expiry::OnInactivity(Duration::minutes(30))   // tamat 30 minit selepas sesi terakhir DIUBAH
Expiry::AtDateTime(OffsetDateTime::now_utc() + Duration::hours(8))  // tamat pada masa tetap
```

Dengan `OnSessionEnd` (atau tanpa `with_expiry` langsung), cookie hilang bila pelayar ditutup,
tetapi **rekod di store** diberi tempoh tetap 2 minggu (`DEFAULT_DURATION` dalam kod sumber
tower-sessions-core 0.15). Rekod itu kekal di Redis selama itu, dan cookie yang disalin
sebelum pelayar ditutup masih sah sepanjang tempoh tersebut. Untuk aplikasi dalaman, tetapkan
`OnInactivity` secara eksplisit.

**Perangkap: membaca sesi tidak melanjutkan `OnInactivity`.** Tempoh dikira dari kali terakhir
sesi **disimpan**, dan sesi hanya disimpan bila ia diubah. Ujian sebenar: tamat 2 saat,
`login` pada t=0, kemudian hanya membaca setiap 1.5 saat:

```text
with_always_save(false): t=1.5s Some("aminah") t=3s None t=4.5s None
with_always_save(true): t=1.5s Some("aminah") t=3s Some("aminah") t=4.5s Some("aminah")
```

Itulah laporan 2 dalam senario: pengguna yang hanya membaca selama 40 minit dilog keluar
pada minit ke-30. Dua penyelesaian:

| Cara | Kesan | Kos |
|---|---|---|
| `.with_always_save(true)` | Setiap permintaan menyimpan sesi dan melanjutkan tempoh | Satu tulisan ke store pada **setiap** permintaan, termasuk aset dan polling |
| Middleware "keep-alive" | Tulis cap masa ke sesi, tetapi paling kerap sekali setiap beberapa minit (cth. tempoh ÷ 12), dan langkau laluan polling | Sedikit kod; jauh lebih sedikit tulisan |

Langkau laluan polling latar belakang (contohnya `/api/notifikasi` setiap 30 saat) supaya tab
yang terbiar tidak mengekalkan sesi selama-lamanya.

---

# BAB 6: Store Production — Redis 🗄️

`MemoryStore` menyimpan sesi dalam memori proses:

- Semua sesi hilang bila pelayan dimulakan semula (laporan 5 dalam senario).
- Tidak dikongsi antara beberapa instans aplikasi di belakang load balancer.

Untuk production, guna store luaran. Redis sesuai kerana rekod tamat sendiri (TTL):

```toml
[dependencies]
tower-sessions = "0.15"
tower-sessions-redis-store = "0.17"   # membawa fred 10
```

```rust,no_run
use axum::{Router, routing::get};
use tower_sessions::{Expiry, Session, SessionManagerLayer, cookie::time::Duration};
use tower_sessions_redis_store::{
    RedisStore,
    fred::prelude::{ClientLike, Config, Pool},
};

async fn laman(session: Session) -> String {
    let n: u32 = session.get("n").await.ok().flatten().unwrap_or(0);
    let _ = session.insert("n", n + 1).await;
    format!("lawatan ke-{}", n + 1)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // DB index sendiri (/3) supaya data sesi tidak bercampur dengan aplikasi lain.
    let config = Config::from_url("redis://127.0.0.1:6379/3")?;
    let pool = Pool::new(config, None, None, None, 4)?;
    let _sambungan = pool.connect();
    pool.wait_for_connect().await?;

    let lapisan_sesi = SessionManagerLayer::new(RedisStore::new(pool))
        .with_name("portal_sid")
        .with_secure(true)
        .with_expiry(Expiry::OnInactivity(Duration::minutes(30)));

    let app = Router::new().route("/", get(laman)).layer(lapisan_sesi);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(listener, app).await?;
    Ok(())
}
```

Apa yang disimpan di Redis (dibaca daripada kod sumber redis-store 0.17):

- **Kunci** = ID sesi itu sendiri, **tanpa awalan**. Guna DB index atau instans Redis
  sendiri untuk sesi, supaya `FLUSHDB` atau skrip pembersihan aplikasi lain tidak memadamnya.
- **Nilai** = rekod sesi dalam format MessagePack (`rmp-serde`), bukan JSON.
- **Tamat** = `EXAT` (cap masa Unix) mengikut tempoh sesi, jadi Redis membuang rekod lama sendiri.

Tetapan sambungan Redis (timeout, reconnect, saiz pool) dan corak cache ada dalam
[Redis Integration](redis_integration.md).

## 📌 Nota Versi: Aplikasi axum 0.7

`tower-sessions` 0.14 ke atas memerlukan axum 0.8 (axum-core 0.5). Aplikasi yang masih
menggunakan axum 0.7:

```toml
axum = "0.7"
tower-sessions = "0.13"
tower-sessions-redis-store = "0.15"   # BUKAN 0.14 — lihat di bawah
```

- **redis-store 0.14 gagal dibina pada Rust 1.100 ke atas** dengan
  ``error[E0277]: the trait bound `!: FromRedis` is not satisfied`` di dalam kod crate itu
  (perubahan *never type fallback*). Rust versi lebih awal hanya memberi amaran
  *future incompatibility*. redis-store 0.15 membetulkannya tanpa perlu naik ke axum 0.8.
- 0.15 membawa fred 10, yang menukar beberapa nama: `RedisPool` → `Pool`,
  `RedisConfig` → `Config`, `RedisError` → `Error`, dan `ping`/`expire` menerima argumen
  tambahan `None`.
- Format data sesi di Redis tidak berubah antara 0.14 dan 0.15, jadi pengguna tidak terkeluar
  selepas naik taraf.
- Selepas `cargo update`, semak `cargo tree -i tower-sessions-core`: mesti ada **satu** versi
  sahaja.

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

Dibaca daripada kod sumber tower-sessions 0.15 dan disahkan dengan ujian dalam bab ini.

| Bila | Apa berlaku |
|---|---|
| **Permintaan masuk** | Layer membaca cookie, mem-parse ID (base64 URL-safe), dan meletakkan `Session` dalam permintaan. Rekod **belum** dimuat |
| **`session.get/insert` pertama** | Rekod dimuat dari store (sekali setiap permintaan) |
| **Respons keluar, sesi diubah** | Rekod disimpan, kemudian `Set-Cookie` dihantar dengan `Max-Age` baru |
| **Respons keluar, tidak diubah** | Tiada tulisan, tiada `Set-Cookie` (kecuali `with_always_save(true)`) |
| **Respons 5xx** | Perubahan sesi **tidak** disimpan, walaupun handler sudah memanggil `insert` |
| **Sesi kosong tetapi ada cookie** | Cookie pemadam dihantar |
| **`cycle_id()`** | ID baru dijana; rekod dengan ID lama dipadam dari store |
| **`flush()`** | Data dikosongkan, rekod dipadam, cookie pemadam dihantar |

Butiran yang patut anda tahu:

1. **ID sesi ialah 128 bit rawak** (`i128` daripada `rand`), dikod sebagai base64 URL-safe
   tanpa padding. Cukup besar sehingga meneka ID orang lain tidak praktikal.
2. **Respons 5xx membuang perubahan sesi.** Ujian sebenar: handler yang memanggil
   `insert` kemudian memulangkan 500:

   ```text
   /gagal  → 500 Internal Server Error | Set-Cookie ada? false
   /ok     → 200 OK | Set-Cookie ada? true
   ```

   Ini biasanya yang anda mahu (tiada keadaan separuh siap), tetapi jangan bergantung pada
   sesi untuk mengingati langkah yang gagal.
3. **Pemuatan malas.** Handler yang tidak menyentuh sesi tidak menyebabkan bacaan store
   langsung, jadi memasang layer pada seluruh Router tidak membebankan laluan statik.
4. **Satu rekod, satu kunci.** Data sesi disimpan sebagai satu rekod. Dua permintaan serentak
   daripada pengguna yang sama yang kedua-duanya mengubah sesi boleh saling menimpa (tulisan
   terakhir menang). Jangan guna sesi sebagai kaunter yang kritikal.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output di bawah ialah output sebenar dengan rustc 1.100.1, edition 2024, pada Windows. Laluan
ke kod sumber crate dalam registri Cargo dipendekkan kepada `<registry>`.

## Ralat 1: layer tidak dipasang — 500 semasa runtime

Kod ini compile tanpa amaran:

```rust
use axum::{Router, body::Body, http::Request, routing::get};
use tower::ServiceExt;
use tower_sessions::Session;

async fn laman(session: Session) -> String {
    let n: u32 = session.get("n").await.unwrap().unwrap_or(0);
    format!("n = {n}")
}

#[tokio::main]
async fn main() {
    let app = Router::new().route("/", get(laman)); // ❌ tiada SessionManagerLayer
    let res = app.oneshot(Request::get("/").body(Body::empty()).unwrap()).await.unwrap();
    let status = res.status();
    let badan = axum::body::to_bytes(res.into_body(), usize::MAX).await.unwrap();
    println!("{status} {}", String::from_utf8_lossy(&badan));
}
```

Output sebenar:

```text
500 Internal Server Error Can't extract session. Is `SessionManagerLayer` enabled?
```

**Betulkan:** `.layer(SessionManagerLayer::new(store))` pada Router yang mengandungi handler
itu. Ingat bahawa `.layer` hanya membungkus laluan yang sudah ditambah **sebelum** panggilan
itu; laluan yang ditambah selepasnya tidak mendapat sesi.

## Ralat 2: E0277 — nilai sesi tidak `Serialize`

```rust,compile_fail,E0277
use tower_sessions::Session;

struct Troli {
    item: Vec<String>,
}

async fn simpan_troli(session: Session) {
    let troli = Troli { item: vec!["beras".into()] };
    session.insert("troli", troli).await.unwrap();
}

fn main() {
    let _ = simpan_troli;
}
```

Ralat pertama (compiler mengulang ralat yang sama dua kali lagi untuk bahagian lain baris
itu; dipotong):

```text
error[E0277]: the trait bound `Troli: serde::Serialize` is not satisfied
   --> src\bin\e_serialize.rs:9:29
    |
  9 |     session.insert("troli", troli).await.unwrap();
    |             ------          ^^^^^ unsatisfied trait bound
    |             |
    |             required by a bound introduced by this call
    |
help: the trait `serde_core::ser::Serialize` is not implemented for `Troli`
   --> src\bin\e_serialize.rs:3:1
    |
  3 | struct Troli {
    | ^^^^^^^^^^^^
    = note: for local types consider adding `#[derive(serde::Serialize)]` to your `Troli` type
    = note: for types from other crates check whether the crate offers a `serde` feature flag
    = help: the following other types implement trait `serde_core::ser::Serialize`:
              &'a T
              &'a mut T
              ()
              (T,)
              (T0, T1)
              (T0, T1, T2)
              (T0, T1, T2, T3)
              (T0, T1, T2, T3, T4)
            and 171 others
note: required by a bound in `tower_sessions::Session::insert`
   --> <registry>\tower-sessions-core-0.15.0\src\session.rs:171:55
    |
 69 | impl Session {
...
171 |     pub async fn insert(&self, key: &str, value: impl Serialize) -> Result<()> {
    |                                                       ^^^^^^^^^ required by this bound in `Session::insert`
```

**Kenapa:** rekod sesi diserialkan sebelum disimpan di store. **Betulkan:** ikut nota
compiler, `#[derive(Serialize, Deserialize)]` (Deserialize diperlukan untuk `get`):

```rust
use serde::{Deserialize, Serialize};
use tower_sessions::Session;

#[derive(Serialize, Deserialize)]
struct Troli {
    item: Vec<String>,
}

async fn simpan_troli(session: Session) {
    let troli = Troli { item: vec!["beras".into()] };
    session.insert("troli", troli).await.unwrap();
}

fn main() {
    let _ = simpan_troli;
}
```

## Ralat 3: E0277 — `?` tidak boleh menukar ralat sesi kepada `StatusCode`

```rust,compile_fail,E0277
use axum::http::StatusCode;
use tower_sessions::Session;

async fn profil(session: Session) -> Result<String, StatusCode> {
    let nama: Option<String> = session.get("nama").await?;
    nama.ok_or(StatusCode::UNAUTHORIZED)
}

fn main() {
    let _ = profil;
}
```

```text
error[E0277]: `?` couldn't convert the error to `StatusCode`
   --> src\bin\e_question.rs:5:57
    |
  5 |     let nama: Option<String> = session.get("nama").await?;
    |                                -------------------------^ the trait `From<tower_sessions::session::Error>` is not implemented for `StatusCode`
    |                                |
    |                                this can't be annotated with `?` because it has type `Result<_, tower_sessions::session::Error>`
    |
    = note: the question mark operation (`?`) implicitly performs a conversion on the error value using the `From` trait
help: the trait `From<tower_sessions::session::Error>` is not implemented for `StatusCode`
      but trait `From<&StatusCode>` is implemented for it
   --> <registry>\http-1.6.0\src\status.rs:266:1
    |
266 | impl From<&StatusCode> for StatusCode {
    | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    = help: for that trait implementation, expected `&StatusCode`, found `tower_sessions::session::Error`
```

**Betulkan:** tukar ralat secara eksplisit. Ralat store ialah masalah pelayan (500), bukan
"belum log masuk" (401):

```rust
use axum::http::StatusCode;
use tower_sessions::Session;

fn ralat_dalaman<E>(_: E) -> StatusCode {
    StatusCode::INTERNAL_SERVER_ERROR
}

async fn profil(session: Session) -> Result<String, StatusCode> {
    let nama: Option<String> = session.get("nama").await.map_err(ralat_dalaman)?;
    nama.ok_or(StatusCode::UNAUTHORIZED)
}

fn main() {
    let _ = profil;
}
```

Dalam aplikasi sebenar, `impl From<tower_sessions::session::Error> for AppError` dalam jenis
ralat aplikasi anda membolehkan `?` terus ([Axum Guide](axum_guide.md)).

## Ralat 4: terlupa `.await` — amaran, dan tiada apa-apa disimpan

```rust
use tower_sessions::Session;

async fn tandakan(session: Session) {
    session.insert("dilihat", true);
}

fn main() {
    let _ = tandakan;
}
```

```text
warning: unused implementer of `Future` that must be used
 --> src\bin\e_await.rs:4:5
  |
4 |     session.insert("dilihat", true);
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = note: futures do nothing unless you `.await` or poll them
  = note: `#[warn(unused_must_use)]` (part of `#[warn(unused)]`) on by default
```

**Kenapa:** ini hanya **amaran**, jadi kod berjalan, tetapi `insert` tidak pernah dilaksanakan
([Async › future itu malas](async.md)). **Betulkan:** `session.insert("dilihat", true).await`,
dan kendalikan `Result`-nya. Anggap amaran `unused_must_use` sebagai ralat
(`#![deny(unused_must_use)]` atau `cargo clippy -- -D warnings` dalam CI).

## Ralat 5: login tanpa `cycle_id()` — session fixation

Tiada ralat compile, dan semua ujian "login berjaya" lulus. Masalahnya hanya kelihatan bila
anda menguji cookie **lama** selepas login (Bab 4):

```text
   ID sesi bertukar selepas login? false
6. /profil dengan cookie LAMA  → 200 OK
```

**Betulkan:** panggil `session.cycle_id().await` sebelum menyimpan identiti pengguna, dan
tambah ujian yang memastikan cookie lama ditolak selepas login (seperti langkah 6 makmal).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …guna nama cookie lalai `id` untuk dua aplikasi pada hos yang sama | Cookie saling menimpa; pengguna terkeluar bila bertukar aplikasi | `with_name("<app>_sid")` unik |
| …`with_secure(false)` di production | Cookie dihantar melalui HTTP biasa; boleh dihidu | `true` di production (ikut config, [Configuration Management](config_management.md)) |
| …`SameSite::Strict` untuk portal yang dipautkan dari e-mel | Klik pautan → kelihatan terkeluar pada halaman pertama | `Lax` + token CSRF |
| …hanya membaca sesi dengan `OnInactivity` | Sesi tamat walaupun pengguna aktif membaca | Keep-alive berjadual, atau `with_always_save(true)` |
| …simpan peranan dalam sesi semasa login | Buang peranan admin tidak berkesan sehingga sesi tamat | Simpan ID; semak peranan dari DB |
| …guna `MemoryStore` di production | Semua pengguna terkeluar setiap restart; tidak dikongsi antara instans | Redis atau store DB |
| …kongsi DB Redis dengan aplikasi lain | `FLUSHDB` aplikasi lain memadam semua sesi | DB index atau instans sendiri |
| …logout dengan hanya membuang cookie di pelayar | Cookie yang disalin sebelum itu masih sah | `session.flush()` |
| …handler memulangkan 500 selepas `insert` | Perubahan sesi dibuang | Jangan bergantung pada sesi untuk keadaan langkah yang gagal |

---

# 🏗️ Makmal: Login, Profil, Logout — Diuji Tanpa Rangkaian

> 🎯 **Objektif:** laksana login (dengan `cycle_id`), profil yang memerlukan sesi, dan logout
> (dengan `flush`). Uji semuanya dengan `tower::ServiceExt::oneshot`, yang menghantar
> permintaan terus ke Router tanpa membuka port.

```toml
[dependencies]
axum = "0.8"
tokio = { version = "1", features = ["full"] }
tower = { version = "0.5", features = ["util"] }
tower-sessions = "0.15"
serde = { version = "1", features = ["derive"] }
```

**Kod permulaan.** Pemandu ujian (`hantar`, `pecah`, `sorok_tarikh`, `main`) sudah lengkap.
Program compile, tetapi panic di langkah 1 sehingga setiap `todo!()` diganti.

```rust
use axum::{
    Form, Router,
    body::Body,
    http::{Request, StatusCode, header},
    response::Redirect,
    routing::{get, post},
};
use serde::{Deserialize, Serialize};
use tower::ServiceExt; // .oneshot()
use tower_sessions::{
    Expiry, MemoryStore, Session, SessionManagerLayer,
    cookie::{SameSite, time::Duration},
};

const KUNCI_PENGGUNA: &str = "pengguna";

#[derive(Serialize, Deserialize)]
struct PenggunaSesi {
    id: u32,
    nama: String,
}

#[derive(Deserialize)]
struct BorangLogin {
    nama: String,
    kata_laluan: String,
}

fn ralat_dalaman<E>(_: E) -> StatusCode {
    StatusCode::INTERNAL_SERVER_ERROR
}

async fn laman_utama(session: Session) -> Result<String, StatusCode> {
    // Pelawat tanpa nama pun dapat sesi bila kita menyimpan sesuatu.
    let lawatan: u32 = session.get("lawatan").await.map_err(ralat_dalaman)?.unwrap_or(0);
    session.insert("lawatan", lawatan + 1).await.map_err(ralat_dalaman)?;
    Ok(format!("lawatan ke-{}", lawatan + 1))
}

async fn login(session: Session, Form(borang): Form<BorangLogin>) -> Result<Redirect, StatusCode> {
    // Tugasan 2: nama "aminah" + kata laluan "betul" sahaja yang diterima (DEMO);
    // tukar ID sesi, simpan PenggunaSesi { id: 7, nama }, redirect ke /profil.
    let _ = (session, borang.nama, borang.kata_laluan);
    todo!()
}

async fn profil(session: Session) -> Result<String, StatusCode> {
    // Tugasan 1: baca PenggunaSesi; tiada → 401; ada → "Hai, {nama} (id {id})"
    let _: Option<PenggunaSesi> = None;
    let _ = (session, KUNCI_PENGGUNA);
    todo!()
}

async fn logout(session: Session) -> Result<Redirect, StatusCode> {
    // Tugasan 3: padam sesi sepenuhnya, redirect ke /
    let _ = session;
    todo!()
}

fn app() -> Router {
    let lapisan_sesi = SessionManagerLayer::new(MemoryStore::default())
        .with_name("demo_sid")
        .with_secure(false) // ujian ini guna HTTP biasa; production: true
        .with_same_site(SameSite::Lax)
        .with_expiry(Expiry::OnInactivity(Duration::minutes(30)));

    Router::new()
        .route("/", get(laman_utama))
        .route("/login", post(login))
        .route("/profil", get(profil))
        .route("/logout", post(logout))
        .layer(lapisan_sesi)
}

// ── Pemandu ujian: hantar permintaan terus ke Router, tanpa rangkaian ──────────

async fn hantar(app: &Router, kaedah: &str, laluan: &str, kuki: Option<&str>, badan: &str)
    -> (StatusCode, Option<String>, String)
{
    let mut req = Request::builder().method(kaedah).uri(laluan);
    if let Some(k) = kuki {
        req = req.header(header::COOKIE, k);
    }
    if !badan.is_empty() {
        req = req.header(header::CONTENT_TYPE, "application/x-www-form-urlencoded");
    }
    let res = app.clone().oneshot(req.body(Body::from(badan.to_string())).unwrap()).await.unwrap();
    let status = res.status();
    let set_cookie = res
        .headers()
        .get(header::SET_COOKIE)
        .map(|v| v.to_str().unwrap().to_string());
    let bytes = axum::body::to_bytes(res.into_body(), usize::MAX).await.unwrap();
    (status, set_cookie, String::from_utf8_lossy(&bytes).into_owned())
}

/// "demo_sid=AbC...; HttpOnly; ..." → ("demo_sid=AbC...", "demo_sid=<id>; HttpOnly; ...")
fn pecah(set_cookie: &str) -> (String, String) {
    let pasangan = set_cookie.split(';').next().unwrap().to_string();
    let (_, nilai) = pasangan.split_once('=').unwrap();
    (pasangan.clone(), set_cookie.replacen(nilai, "<id>", 1))
}

/// Tarikh Expires berubah setiap hari; sorok supaya output boleh dibandingkan.
fn sorok_tarikh(set_cookie: &str) -> String {
    match set_cookie.split_once("Expires=") {
        Some((awal, _)) => format!("{awal}Expires=<setahun lalu>"),
        None => set_cookie.to_string(),
    }
}

#[tokio::main]
async fn main() {
    let app = app();

    let (s, _, _) = hantar(&app, "GET", "/profil", None, "").await;
    println!("1. /profil tanpa cookie        → {s}");

    let (s, sc, b) = hantar(&app, "GET", "/", None, "").await;
    let (kuki_a, papar) = pecah(&sc.unwrap());
    println!("2. / (pelawat tanpa nama)      → {s} {b:?}");
    println!("   Set-Cookie: {papar}");

    let (s, _, _) = hantar(&app, "POST", "/login", Some(&kuki_a), "nama=aminah&kata_laluan=salah").await;
    println!("3. login kata laluan salah     → {s}");

    let (s, sc, _) = hantar(&app, "POST", "/login", Some(&kuki_a), "nama=aminah&kata_laluan=betul").await;
    let (kuki_b, papar) = pecah(&sc.unwrap());
    println!("4. login betul                 → {s}");
    println!("   Set-Cookie: {papar}");
    println!("   ID sesi bertukar selepas login? {}", kuki_a != kuki_b);

    let (s, _, b) = hantar(&app, "GET", "/profil", Some(&kuki_b), "").await;
    println!("5. /profil dengan cookie baru  → {s} {b:?}");

    let (s, _, _) = hantar(&app, "GET", "/profil", Some(&kuki_a), "").await;
    println!("6. /profil dengan cookie LAMA  → {s}");

    let (s, sc, _) = hantar(&app, "POST", "/logout", Some(&kuki_b), "").await;
    println!("7. logout                      → {s}");
    println!("   Set-Cookie: {}", sorok_tarikh(&sc.unwrap()));

    let (s, _, _) = hantar(&app, "GET", "/profil", Some(&kuki_b), "").await;
    println!("8. /profil selepas logout      → {s}");
}
```

**Tugasan:**

1. `profil`: `session.get::<PenggunaSesi>(KUNCI_PENGGUNA)`. Ralat store → 500; tiada → 401.
2. `login`: semak nama dan kata laluan (401 kalau salah), `cycle_id()`, `insert`, kemudian
   `Redirect::to("/profil")` (303).
3. `logout`: `flush()`, kemudian `Redirect::to("/")`.
4. **Eksperimen:** selepas semua lulus, buang baris `cycle_id()` dan jalankan semula.
   Bandingkan langkah 4 dan 6, kemudian pulihkan baris itu.

**Output yang dijangka:**

```text
1. /profil tanpa cookie        → 401 Unauthorized
2. / (pelawat tanpa nama)      → 200 OK "lawatan ke-1"
   Set-Cookie: demo_sid=<id>; HttpOnly; SameSite=Lax; Path=/; Max-Age=1800
3. login kata laluan salah     → 401 Unauthorized
4. login betul                 → 303 See Other
   Set-Cookie: demo_sid=<id>; HttpOnly; SameSite=Lax; Path=/; Max-Age=1800
   ID sesi bertukar selepas login? true
5. /profil dengan cookie baru  → 200 OK "Hai, aminah (id 7)"
6. /profil dengan cookie LAMA  → 401 Unauthorized
7. logout                      → 303 See Other
   Set-Cookie: demo_sid=; Path=/; Max-Age=0; Expires=<setahun lalu>
8. /profil selepas logout      → 401 Unauthorized
```

<details>
<summary>💡 Petunjuk 1 — profil</summary>

`session.get(KUNCI_PENGGUNA).await` memberi `Result<Option<PenggunaSesi>, _>`. Guna
`.map_err(ralat_dalaman)?` untuk lapisan `Result`, kemudian `.ok_or(StatusCode::UNAUTHORIZED)?`
untuk lapisan `Option`.
</details>

<details>
<summary>💡 Petunjuk 2 — kenapa langkah 6 penting</summary>

Langkah 6 menghantar cookie **sebelum** login. Ia sepatutnya ditolak kerana `cycle_id()`
memadam rekod lama di store. Kalau langkah 6 memberi 200, sesiapa yang mengetahui ID itu
sebelum login kini log masuk sebagai aminah.
</details>

<details>
<summary>✅ Penyelesaian — tiga handler</summary>

```rust,ignore
async fn login(session: Session, Form(borang): Form<BorangLogin>) -> Result<Redirect, StatusCode> {
    // DEMO SAHAJA. Aplikasi sebenar: cari pengguna dalam DB dan sahkan hash Argon2.
    if borang.nama != "aminah" || borang.kata_laluan != "betul" {
        return Err(StatusCode::UNAUTHORIZED);
    }
    session.cycle_id().await.map_err(ralat_dalaman)?; // ID baru: halang session fixation
    let pengguna = PenggunaSesi { id: 7, nama: borang.nama };
    session.insert(KUNCI_PENGGUNA, pengguna).await.map_err(ralat_dalaman)?;
    Ok(Redirect::to("/profil"))
}

async fn profil(session: Session) -> Result<String, StatusCode> {
    let pengguna: PenggunaSesi = session
        .get(KUNCI_PENGGUNA)
        .await
        .map_err(ralat_dalaman)?
        .ok_or(StatusCode::UNAUTHORIZED)?;
    Ok(format!("Hai, {} (id {})", pengguna.nama, pengguna.id))
}

async fn logout(session: Session) -> Result<Redirect, StatusCode> {
    session.flush().await.map_err(ralat_dalaman)?; // padam rekod + buang cookie
    Ok(Redirect::to("/"))
}
```

Ganti tiga handler dalam kod permulaan dengan versi ini; bahagian lain tidak berubah.

**Kenapa begini:**

- `cycle_id()` sebelum `insert`: identiti pengguna hanya pernah wujud di bawah ID baru.
- Ralat store → 500, tiada sesi → 401: pengguna tidak dilog keluar secara senyap bila Redis
  bermasalah, dan masalah itu kelihatan dalam log.
- Kata laluan salah tidak mengubah sesi, jadi tiada `Set-Cookie` dan tiada rekod baru.
- `flush()` memadam rekod di store; cookie yang disalin sebelum logout (langkah 8) ditolak.
</details>

## 🏆 Cabaran

1. **Peranan dari DB.** Tambah `HashMap<u32, bool>` "akaun aktif" dalam state. `profil`
   memulangkan 403 kalau akaun disekat, walaupun sesi masih sah. Uji dengan menyekat akaun
   **selepas** login.
2. **Keep-alive.** Tulis middleware yang menulis cap masa `dilihat` ke sesi paling kerap
   sekali setiap 5 minit, dan langkau laluan `/api/notifikasi`.
3. **Redis.** Ganti `MemoryStore` dengan `RedisStore` (Bab 6), log masuk, kemudian lihat kunci
   dengan `redis-cli -n 3 --scan` dan `redis-cli -n 3 TTL <id>` (DB 3, seperti URL dalam Bab 6). Mulakan
   semula aplikasi dan sahkan anda masih log masuk.
4. **Log keluar semua peranti.** Laksana nombor versi sesi seperti dalam Bab 4.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
use axum::extract::State;
use std::{collections::HashMap, sync::{Arc, RwLock}};

type Aktif = Arc<RwLock<HashMap<u32, bool>>>;

async fn profil(State(aktif): State<Aktif>, session: Session) -> Result<String, StatusCode> {
    let pengguna: PenggunaSesi = session
        .get(KUNCI_PENGGUNA)
        .await
        .map_err(ralat_dalaman)?
        .ok_or(StatusCode::UNAUTHORIZED)?;
    // Tiada rekod = tidak dibenarkan
    if !aktif.read().unwrap().get(&pengguna.id).copied().unwrap_or(false) {
        return Err(StatusCode::FORBIDDEN);
    }
    Ok(format!("Hai, {} (id {})", pengguna.nama, pengguna.id))
}
```

`app` kini menerima `aktif: Aktif`, dan memanggil `.with_state(aktif)` di hujung.

```rust,ignore
#[tokio::test]
async fn akaun_disekat_selepas_login() {
    let aktif = Aktif::default();
    aktif.write().unwrap().insert(7, true);
    let app = app(aktif.clone());
    let (_, sc, _) = hantar(&app, "POST", "/login", None, "nama=aminah&kata_laluan=betul").await;
    let (kuki, _) = pecah(&sc.unwrap());
    assert_eq!(hantar(&app, "GET", "/profil", Some(&kuki), "").await.0, StatusCode::OK);
    aktif.write().unwrap().insert(7, false); // pentadbir menyekat
    assert_eq!(hantar(&app, "GET", "/profil", Some(&kuki), "").await.0, StatusCode::FORBIDDEN);
}
```

Sesi menyatakan **siapa**. Jadual menyatakan **sama ada** dia masih dibenarkan. Jika `aktif` disalin ke dalam sesi semasa login, ujian kedua itu memberi 200 sehingga sesi tamat.

401 bermaksud "log masuk dahulu". 403 bermaksud "kami tahu siapa anda, dan jawapannya tidak". Semak juga `aktif` dalam `login`. Apabila lebih daripada satu handler memerlukannya, pindahkan semakan ini ke dalam extractor supaya tiada handler yang terlupa.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
use axum::{middleware::{Next, from_fn}, response::Response};
use tower_sessions::cookie::time::OffsetDateTime;

const SELANG_SAAT: i64 = 5 * 60;

async fn kekalkan(session: Session, req: Request<Body>, next: Next) -> Response {
    if req.uri().path() != "/api/notifikasi" {
        let log_masuk = matches!(session.get_value(KUNCI_PENGGUNA).await, Ok(Some(_)));
        let dilihat: i64 = session.get("dilihat").await.ok().flatten().unwrap_or(0);
        let kini = OffsetDateTime::now_utc().unix_timestamp();
        if log_masuk && kini - dilihat >= SELANG_SAAT {
            let _ = session.insert("dilihat", kini).await;
        }
    }
    next.run(req).await
}
```

```rust,ignore
        .layer(from_fn(kekalkan)) // di dalam
        .layer(lapisan_sesi)      // di luar: sesi mesti wujud dahulu
```

- Tulisan itu mengubah sesi, jadi ia disimpan, dan `OnInactivity` bermula semula. Permintaan lain dalam lima minit itu hanya membaca.
- Hanya sesi yang sudah log masuk ditulis. Jika tidak, setiap bot yang melawat mendapat satu rekod dalam store.
- Ia berjalan **sebelum** `next.run`. Kami mencuba yang sebaliknya, tanpa semakan log masuk: selepas `/logout` mengosongkan sesi dengan `flush()`, middleware menulis `dilihat` semula ke dalamnya, dan pengguna menerima cookie sesi baharu.
- Selang mesti jauh lebih pendek daripada tempoh sesi. Dengan selang 5 minit dan tempoh 30 minit, pengguna yang terakhir membuka halaman pada minit ke-4 dikeluarkan pada minit ke-30, bukan ke-34. Perbezaan sekecil itu boleh diterima.

Cara mengujinya: respons yang menyimpan sesi membawa `Set-Cookie`. Permintaan pertama selepas login mesti membawanya, permintaan kedua dan `/api/notifikasi` tidak.

</details>

<details><summary>Jawapan 3</summary>

Tukar `app()` kepada `app(pool: Pool)`, dan `MemoryStore::default()` kepada `RedisStore::new(pool)`. Kemudian `main` yang sebenar, seperti dalam [BAB 6](#bab-6-store-production--redis-):

```rust,ignore
use tower_sessions_redis_store::{RedisStore, fred::prelude::{ClientLike, Config, Pool}};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let pool = Pool::new(Config::from_url("redis://127.0.0.1:6379/3")?, None, None, None, 4)?;
    pool.connect();
    pool.wait_for_connect().await?;
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(listener, app(pool)).await?;
    Ok(())
}
```

```bash
curl -c kuki.txt -d 'nama=aminah&kata_laluan=betul' http://127.0.0.1:3000/login
redis-cli -n 3 --scan          # satu baris: ID sesi
redis-cli -n 3 TTL <id>        # 1800, kemudian menurun
# Ctrl+C, kemudian cargo run semula
curl -b kuki.txt http://127.0.0.1:3000/profil
```

```text
Hai, aminah (id 7)
```

`-n 3` diperlukan, kerana URL itu memilih DB 3. Tanpanya, `redis-cli` melihat DB 0 dan tidak menunjukkan apa-apa.

Dengan `MemoryStore`, permintaan terakhir itu memberi 401: cookie masih ada, tetapi rekodnya mati bersama proses. Perhatikan juga bahawa kunci dalam Redis **ialah** nilai cookie. Sesiapa yang boleh membaca Redis itu boleh menjadi mana-mana pengguna, jadi jangan dedahkannya kepada rangkaian.

`with_secure(false)` hanya untuk ujian HTTP ini. Dalam production, `true`.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
type Versi = Arc<RwLock<HashMap<u32, u32>>>; // sebenar: lajur `versi_sesi` dalam jadual pengguna

#[derive(Serialize, Deserialize)]
struct PenggunaSesi {
    id: u32,
    nama: String,
    #[serde(default)] // sesi lama tiada medan ini: menjadi 0
    versi: u32,
}

async fn pengguna_semasa(session: &Session, versi: &Versi) -> Result<PenggunaSesi, StatusCode> {
    let p: Option<PenggunaSesi> = session.get(KUNCI_PENGGUNA).await.map_err(ralat_dalaman)?;
    let p = p.ok_or(StatusCode::UNAUTHORIZED)?;
    if versi.read().unwrap().get(&p.id) != Some(&p.versi) {
        return Err(StatusCode::UNAUTHORIZED);
    }
    Ok(p)
}

async fn logout_semua(State(versi): State<Versi>, session: Session) -> Result<Redirect, StatusCode> {
    let p = pengguna_semasa(&session, &versi).await?;
    *versi.write().unwrap().entry(p.id).or_insert(1) += 1;
    session.flush().await.map_err(ralat_dalaman)?;
    Ok(Redirect::to("/"))
}
```

`profil` memanggil `pengguna_semasa`. `login` menyalin versi semasa ke dalam sesi: `let v = *versi.write().unwrap().entry(7).or_insert(1);`. Dalam SQL, kenaikan itu ialah `UPDATE pengguna SET versi_sesi = versi_sesi + 1 WHERE id = ?`.

- Versi bermula daripada 1. Dengan `#[serde(default)]`, sesi yang dibuat sebelum ciri ini mempunyai versi 0, jadi pemiliknya diminta log masuk semula. Tanpa atribut itu, `get` gagal dan mereka menerima 500 sehingga cookie mereka tamat.
- Naikkan versi juga apabila kata laluan ditukar, dan apabila pentadbir menyekat akaun.
- Sesi peranti lain masih wujud dalam store sehingga tamat, tetapi tidak lagi membuka apa-apa.
- Untuk "keluar dari peranti **lain** sahaja", jangan `flush`: tulis semula `PenggunaSesi` dengan versi baharu ke dalam sesi ini.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Apa yang disimpan dalam cookie sesi `tower-sessions`?

- A) Data sesi dalam JSON  B) Data sesi yang ditandatangani  C) ID sesi rawak sahaja  D) ID pengguna

<details><summary>Jawapan</summary>

**C.** Data kekal di store. Cookie hanya membawa ID 128 bit yang dikod base64. (B ialah cara
kerja sesi berasaskan cookie dalam sesetengah rangka kerja lain; JWT juga begitu.)
</details>

**2. Pilihan berganda.** Dua aplikasi di `http://localhost:3000` dan `http://localhost:4000`
kedua-duanya menggunakan nama cookie lalai. Apa berlaku?

- A) Pelayar mengasingkan ikut port; tiada masalah
- B) Cookie saling menimpa kerana cookie tidak diasingkan mengikut port
- C) Pelayar menolak cookie kedua
- D) Hanya berlaku dengan HTTPS

<details><summary>Jawapan</summary>

**B.** Cookie diasingkan ikut domain dan path, bukan port (RFC 6265). Guna `with_name` yang unik.
</details>

**3. Ramal output.** Dengan `Expiry::OnInactivity(Duration::seconds(2))` dan
`with_always_save(false)`, pengguna log masuk pada t=0, kemudian **hanya membaca** sesi pada
t=1.5s dan t=3s. Apa yang dilihat pada t=3s?

<details><summary>Jawapan (output sebenar)</summary>

```text
with_always_save(false): t=1.5s Some("aminah") t=3s None t=4.5s None
```

Bacaan pada t=1.5s tidak menyimpan sesi, jadi tempoh tidak dilanjutkan; sesi tamat pada t=2s.
</details>

**4. Cari bug.** Pengguna melaporkan: selepas admin membuang peranan "pengurus" mereka, mereka
masih boleh meluluskan cuti sehingga esok. Kod login:

```rust,ignore
session.cycle_id().await?;
session.insert("pengguna", PenggunaSesi {
    id: pengguna.id,
    peranan: pengguna.peranan.clone(),   // ["staf", "pengurus"]
}).await?;
```

<details><summary>Jawapan</summary>

Peranan disalin ke dalam sesi semasa login, jadi perubahan dalam DB tidak dilihat sehingga
sesi tamat. Simpan ID sahaja, dan semak peranan dari DB pada setiap permintaan yang memerlukannya
(dengan cache pendek kalau perlu). Sesi menyatakan **siapa**; DB menyatakan **sama ada** dia
dibenarkan.
</details>

**5. Terangkan.** Kenapa login tanpa `cycle_id()` berbahaya walaupun ID sesi 128 bit dan
mustahil diteka?

<details><summary>Jawapan</summary>

Penyerang tidak perlu meneka. Dia mendapat ID yang sah dengan melawat laman sebagai pelawat
(ID itu sah kerana aplikasi menyimpan sesuatu untuk pelawat, contohnya token CSRF),
kemudian menanam ID itu pada pelayar mangsa (contohnya melalui subdomain yang dikawalnya atau
pepijat lain). Bila mangsa log masuk dan ID tidak bertukar, ID yang diketahui penyerang kini
sesi yang sudah log masuk. `cycle_id()` memastikan identiti hanya disimpan di bawah ID baru
yang tidak pernah diketahui sesiapa.
</details>

**6. Senario.** Aplikasi anda dijalankan dalam dua instans di belakang load balancer dengan
`MemoryStore`. Pengguna melaporkan mereka "kadang-kadang" terkeluar. Kenapa, dan apa
penyelesaiannya?

<details><summary>Jawapan</summary>

Setiap instans mempunyai memori sendiri. Sesi yang dicipta oleh instans A tidak wujud di
instans B, jadi bila load balancer menghantar permintaan ke B, pengguna kelihatan belum log
masuk. Guna store yang dikongsi (Redis atau DB). *Sticky session* pada load balancer hanya
menyembunyikan masalah itu, dan semua sesi tetap hilang bila instans dimulakan semula.
</details>

---

# 📌 Intipati

- Sesi pelayan: cookie membawa **ID rawak sahaja**; data kekal di store. Sesuai untuk aplikasi
  web HTML. JWT lebih sesuai untuk API tanpa pelayar.
- `SessionManagerLayer` + store + extractor `Session`. Semua operasi `async` dan boleh gagal;
  tukar ralat store kepada 500, bukan 401.
- Flag: `HttpOnly`, `Secure` di production, `SameSite=Lax` (lapisan pertama sahaja; masih
  perlukan token CSRF), dan **nama cookie unik** kerana cookie tidak diasingkan mengikut port.
- Login: sahkan kata laluan → `cycle_id()` → simpan **ID** pengguna. Logout: `flush()`.
- `OnInactivity` hanya dilanjutkan bila sesi **disimpan**; membaca sahaja tidak cukup.
- Sesi tidak disimpan bila respons 5xx.
- `MemoryStore` untuk ujian; Redis (DB index sendiri) untuk production.
- axum 0.7: tower-sessions 0.13 + redis-store **0.15** (0.14 gagal pada Rust 1.100 ke atas).

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Web Security](web_security.md) | Hash kata laluan (Argon2), CSRF, XSS, RBAC, JWT |
| [Axum Guide](axum_guide.md) | Router, extractor, layer, jenis ralat aplikasi |
| [Redis Integration](redis_integration.md) | Sambungan Redis, timeout, corak cache dan rate limit |
| [Configuration Management](config_management.md) | `with_secure` dan nama cookie daripada config persekitaran |
| [Askama Templating](askama_guide.md) | Memaparkan nama pengguna daripada sesi dalam template |
| [Async/Await Asas](async.md) | Kenapa `insert` tanpa `.await` tidak berbuat apa-apa |

---

# 📋 Rujukan Pantas — tower-sessions 0.15

```text
PASANG
  SessionManagerLayer::new(store)
      .with_name("<app>_sid")                          // lalai "id"
      .with_secure(is_production)                      // lalai true
      .with_http_only(true)                            // lalai true
      .with_same_site(SameSite::Lax)                   // lalai Strict
      .with_expiry(Expiry::OnInactivity(Duration::minutes(30)))   // lalai: tiada
      .with_path("/")                                  // lalai "/"
      .with_always_save(false)                         // true = simpan setiap permintaan
  Router::new().route(...).layer(lapisan_sesi)         // layer SELEPAS route

HANDLER (semua async, semua Result)
  session.get::<T>("k").await       → Result<Option<T>>    (T: Deserialize)
  session.insert("k", nilai).await  → Result<()>           (nilai: Serialize)
  session.remove::<T>("k").await    → Result<Option<T>>
  session.cycle_id().await          → ID baru, rekod lama dipadam   ← LOGIN
  session.flush().await             → kosong + padam + buang cookie ← LOGOUT

STORE
  MemoryStore::default()            ujian / pembangunan sahaja
  RedisStore::new(fred::Pool)       production; kunci = ID, nilai MessagePack, EXAT

VERSI
  axum 0.8 → tower-sessions 0.15 + tower-sessions-redis-store 0.17 (fred 10)
  axum 0.7 → tower-sessions 0.13 + tower-sessions-redis-store 0.15 (bukan 0.14)
```
