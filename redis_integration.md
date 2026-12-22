# 🔴 Redis Integration dalam Rust — Panduan Lengkap

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md), [Serde (JSON/TOML)](serde.md)
>
> 🎯 **Anda akan boleh:**
> - sambung ke Redis dan guna string, hash, list, set dan sorted set dengan jenis Rust yang betul
> - urus TTL, connection pool (deadpool-redis) dan pub/sub tanpa kehilangan mesej
> - pilih antara pipeline, MULTI/EXEC, WATCH dan skrip Lua, dan tahu MULTI tiada rollback
> - bina cache-aside dengan pembatalan, sesi dan had kadar yang tidak kehilangan TTL
> - uji lapisan cache terhadap Redis sebenar dan baca 5 ralat yang paling biasa
>
> ➡️ **Seterusnya:** [Configuration Management](config_management.md) · 🔗 **Berkaitan:** [Axum Guide](axum_guide.md), [Web Security](web_security.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk klien Redis dalam Rust: jenis data, TTL, connection pool,
> pub/sub, pipeline, transaksi, skrip Lua dan corak cache-aside. Sesi pengguna dalam Axum
> (`tower-sessions` + Redis) ada dalam [Session Management](session_management.md#bab-6-store-production--redis-);
> polisi had kadar (proxy, `X-Forwarded-For`, kunci akaun) dalam [Web Security](web_security.md#bahagian-8-rate-limiting--brute-force-).
>
> 📌 **Versi:** crate `redis` 1.x (diuji 1.8.5), `deadpool-redis` 0.23, axum 0.8, rustc 1.100.1 edition 2024.
> Pelayan: semua output dalam bab ini daripada **Redis 8.12.2**. Makmal perlukan **Redis 7.0+** (`EXPIRE … NX`);
> `SET … GET`, `GETDEL` dan `GETEX` perlukan 6.2+. Masih guna axum 0.7? Lihat jadual perbezaan dalam
> [Axum Guide](axum_guide.md#hello-world-minimum).

---

## 🎬 Senario: Cache yang Membekukan Sistem

Pasukan anda menambah Redis pada aplikasi pekerja untuk mempercepat halaman profil, mengehadkan
log masuk, dan memindahkan baki cuti antara pekerja. Dua minggu kemudian, semakan insiden mencatat:

```text
1. Satu permintaan "pindah baki" tidak pernah selesai; CPU satu teras 100%. Baki pengirim
   tidak cukup — dan kod transaksi terus mencuba semula tanpa henti.
2. Seorang pengguna disekat daripada log masuk SELAMA-LAMANYA. Kunci had kadarnya tiada TTL:
   proses mati di antara INCR dan EXPIRE.
3. Profil memaparkan gaji lama selama 5 minit selepas dikemas kini.
4. Redis "beku" 2 saat setiap kali halaman pentadbir dibuka: ia memanggil KEYS *.
5. Notifikasi pertama selepas restart hilang: ia di-PUBLISH sebelum pelanggan selesai SUBSCRIBE.
```

Setiap satu ialah salah faham tentang cara Redis berfungsi, bukan pepijat dalam Redis. Bab ini
menunjukkan semuanya dengan output sebenar dan membetulkannya, kemudian anda membina lapisan cache
yang diuji terhadap Redis sebenar dalam makmal.

## 🤔 Fikir Dulu

1. `INCR` dan `EXPIRE` ialah dua arahan. Apa jadi kalau aplikasi mati selepas yang pertama?
2. Dalam `MULTI … EXEC`, kalau arahan kedua gagal, adakah arahan pertama dibatalkan?
3. Selepas mengemas kini pangkalan data, patutkah anda **mengemas kini** cache atau **memadamnya**?
4. Redis memproses arahan satu demi satu. Apa kesannya kepada `KEYS *` pada sejuta kunci?

## 🗺️ Visual: Satu Pelayan, Satu Barisan Arahan

```text
 Aplikasi (banyak task)                      Redis (SATU thread pelaksana arahan)
 ──────────────────────                      ────────────────────────────────────
 task A ── GET cache:pekerja:7 ──┐
 task B ── INCR had:10.0.0.7  ───┼── TCP ──► [ GET ][ INCR ][ SET ][ KEYS * ........ ][ GET ]
 task C ── SET sesi:… EX 1800 ───┘                                 ▲
                                                                   └─ satu arahan lambat =
                                                                      SEMUA klien menunggu

 Tanpa pipeline: 3 arahan = 3 perjalanan pergi-balik     ──►◄── ──►◄── ──►◄──
 Dengan pipeline: 3 arahan = 1 perjalanan pergi-balik    ───►►►◄◄◄───

 Cache-aside:   baca → [cache?] ── ada ──► pulang
                          └─ tiada ──► baca DB ──► SET … EX 300 ──► pulang
                tulis → tulis DB ──► DEL kunci cache
```

## 🧾 Analogi: Papan Kenyataan dengan Seorang Kerani

Redis ialah papan kenyataan di kaunter, dijaga oleh **seorang** kerani yang sangat pantas. Setiap
arahan ("tampal nota ini", "tambah satu pada kaunter itu") dibuat sepenuhnya sebelum arahan berikutnya,
jadi tiada dua orang menulis pada nota yang sama serentak. Tetapi kalau seseorang meminta "senaraikan
SEMUA nota di papan" (`KEYS *`), semua orang lain beratur menunggu. Nota boleh ada **tarikh luput**
(TTL); kerani membuangnya sendiri. Dan papan ini bukan arkib: rekod rasmi tetap dalam fail
(pangkalan data); papan hanya salinan pantas.

---

## Kenapa Redis?

```text
Redis = Remote Dictionary Server — stor struktur data dalam memori

Guna kes utama:
  ✔ Caching          — simpan hasil query DB yang mahal (dengan TTL)
  ✔ Session store    — data sesi pengguna (lihat Session Management)
  ✔ Rate limiting    — kaunter atomik per IP / pengguna
  ✔ Pub/Sub          — mesej masa nyata (tanpa simpanan!)
  ✔ Queue / Streams  — kerja latar belakang (LIST, atau STREAM untuk mesej tahan lama)
  ✔ Leaderboard      — sorted set
  ✔ Kunci teragih    — SET NX EX

Redis vs Memcached:
  Redis     → struktur data, persistence pilihan (RDB/AOF), pub/sub, skrip Lua
  Memcached → string sahaja, lebih ringkas
```

---

## Peta Pembelajaran

```text
Bahagian 1  → Setup & Sambungan Asas
Bahagian 2  → String
Bahagian 3  → Hash, List, Set, Sorted Set
Bahagian 4  → TTL & Expiry
Bahagian 5  → Connection Pool dengan deadpool-redis (dan Axum)
Bahagian 6  → Async
Bahagian 7  → Pub/Sub
Bahagian 8  → Pipeline, Transaksi & Lua
Bahagian 9  → Corak: Cache, Session, Rate Limit
🔬          → Di Bawah Tabir
🧪          → Dari Salah ke Betul: 5 Ralat
🏗️          → Makmal: Lapisan Cache Pekerja
```

---

# BAHAGIAN 1: Setup & Sambungan Asas 🔌

## Pasang Redis

```bash
# Docker (paling mudah, semua OS) — versi terkini
docker run -d --name redis-dev -p 127.0.0.1:6379:6379 redis:8

# Ubuntu/Debian (apt) — semak versi: Ubuntu 24.04 memberi 7.0.15
sudo apt install redis-server
sudo systemctl start redis-server

# macOS
brew install redis
brew services start redis

# Windows: tiada binari rasmi Redis untuk Windows → guna Docker atau WSL (Ubuntu)

# Sahkan
redis-cli ping                          # → PONG
redis-cli info server | grep redis_version
```

> Pilihan tanpa `sudo` dan Docker (contohnya dalam WSL) ada dalam
> [Makmal › Sediakan Redis untuk Ujian](#sediakan-redis-untuk-ujian).

## Cargo.toml

```toml
[dependencies]
redis = { version = "1", features = ["tokio-comp", "connection-manager"] }
deadpool-redis = "0.23"     # pool; eksport semula crate redis sebagai deadpool_redis::redis
tokio = { version = "1", features = ["full"] }
serde = { version = "1", features = ["derive"] }
serde_json = "1"
thiserror = "2"
```

> Satu versi `redis` sahaja dalam projek: `deadpool-redis` 0.23 bergantung pada `redis` 1.x. Kalau
> `Cargo.lock` mengandungi dua versi `redis`, jenis seperti `RedisError` daripada kedua-duanya **berbeza**
> dan tidak boleh ditukar. Semak dengan `cargo tree -d -i redis`, atau guna `deadpool_redis::redis`.

> ⚠️ **Penting (redis 1.x + Rust 1.100+):** bila anda memanggil arahan Redis tetapi **mengabaikan**
> nilai pulangannya, compiler tidak tahu jenis apa yang perlu dihasilkan dan memberi E0277 pada `!`
> ([Ralat 1](#ralat-1-e0277--fromredisvalue-tidak-dilaksanakan-untuk-)). Beritahu jenisnya:
>
> ```rust,ignore
> conn.set("kunci", "nilai")?;               // ❌ E0277 pada Rust 1.100+
> let _: () = conn.set("kunci", "nilai")?;   // ✔ () = "saya tak perlukan nilai ini"
> let n: i64 = conn.incr("kiraan", 1)?;      // ✔ nilai digunakan, jenis jelas
> ```
>
> Perubahan API lain dari redis 0.2x: `get_async_connection()` → `get_multiplexed_async_connection()`,
> pub/sub → `client.get_async_pubsub()`, `cmd(..).execute()` → `.exec()`, `getdel` → `get_del`,
> `expireat` → `expire_at`, `incrby`/`decrby` → `incr`/`decr`.

---

## Sambungan Asas

```rust
use redis::{Client, Commands, RedisResult};

fn main() -> RedisResult<()> {
    // ── Sambungan synchronous ─────────────────────────────────

    // Cara 1: Guna URL
    let klien = Client::open("redis://127.0.0.1:6379")?;
    let mut sambungan = klien.get_connection()?;

    println!("Sambungan berjaya!");

    // SET dan GET asas
    let _: () = sambungan.set("kunci", "nilai")?;
    let nilai: String = sambungan.get("kunci")?;
    println!("Dapat: {}", nilai);

    // ── Berbagai format URL ───────────────────────────────────
    // redis://127.0.0.1:6379          → standard
    // redis://127.0.0.1:6379/1        → database 1 (default 0)
    // redis://:katalaluan@127.0.0.1   → dengan kata laluan
    // redis://pengguna:laluan@host:port/db
    // rediss://127.0.0.1              → Redis dengan TLS

    // ── Dengan kata laluan ────────────────────────────────────
    // let klien = Client::open("redis://:rahsia123@127.0.0.1:6379")?;

    // ── Test sambungan ────────────────────────────────────────
    let pong: String = redis::cmd("PING").query(&mut sambungan)?;
    println!("Ping → {}", pong); // PONG

    let _: () = sambungan.del("kunci")?;

    Ok(())
}
```

Output:

```text
Sambungan berjaya!
Dapat: nilai
Ping → PONG
```

`Client::open` hanya menyemak format URL; sambungan TCP dibuat oleh `get_connection()`. URL lain:
`redis://127.0.0.1:6379/1` (pangkalan data 1), `redis://:katalaluan@host:6379`,
`redis://pengguna:katalaluan@host:6379` (ACL, Redis 6+), `rediss://host:6380` (TLS — perlukan feature
TLS crate `redis`). Simpan URL yang mengandungi kata laluan dalam config rahsia, bukan dalam kod
([Configuration Management](config_management.md)).

---

## 🧠 Brain Teaser #1

Apakah perbezaan antara `Connection`, `MultiplexedConnection`, `ConnectionManager` dan pool `deadpool-redis`?

<details>
<summary>👀 Jawapan</summary>

```text
Connection (sync)
  - satu sambungan TCP, menyekat thread semasa menunggu jawapan
  - sesuai untuk skrip, CLI, ujian

MultiplexedConnection (async)            client.get_multiplexed_async_connection().await?
  - SATU sambungan TCP dikongsi banyak task; permintaan disalurkan berturutan
  - Clone murah; TIDAK menyambung semula sendiri

ConnectionManager (async, feature "connection-manager")   ConnectionManager::new(client).await?
  - MultiplexedConnection + sambung semula automatik di latar belakang
  - #[derive(Clone)] — kongsi satu dalam AppState; memadai untuk GET/SET/INCR biasa

deadpool-redis Pool
  - beberapa sambungan berasingan; setiap pool.get() memberi SATU sambungan eksklusif
  - perlu bila keadaan terikat pada sambungan: WATCH/MULTI, arahan menyekat (BLPOP),
    SELECT, CLIENT SETNAME — pada sambungan multiplexed yang dikongsi, WATCH satu task
    boleh terganggu oleh arahan task lain
  - had bilangan sambungan + masa menunggu yang boleh dikawal

Analogi:
  Connection         = kereta sendiri, sekali jalan
  MultiplexedConn    = satu bas, ramai penumpang, tiada pemandu ganti
  ConnectionManager  = bas yang syarikatnya hantar bas ganti bila rosak
  Pool               = barisan teksi: setiap orang dapat teksi sendiri seketika
```
</details>

---

# BAHAGIAN 2: String Operations 📝

## Operasi String Asas

```rust
use redis::{Client, Commands, RedisResult, SetOptions};

fn demo_string(conn: &mut redis::Connection) -> RedisResult<()> {
    // ── SET dan GET ───────────────────────────────────────────
    let _: () = conn.set("nama", "Ali Ahmad")?;
    let _: () = conn.set("umur", 25i32)?;
    let _: () = conn.set("suhu", 31.5f64)?; // Redis simpan semua sebagai teks

    let nama: String = conn.get("nama")?;
    let umur: i32 = conn.get("umur")?;
    let suhu: f64 = conn.get("suhu")?;
    println!("{}, {}, {}", nama, umur, suhu);

    // Kunci tiada → guna Option, bukan String
    let tiada: Option<String> = conn.get("kunci_tiada")?;
    println!("Tiada: {:?}", tiada);

    // ── SET dengan tamat tempoh ───────────────────────────────
    let _: () = conn.set_ex("token", "abc123", 3600)?; // EX: saat
    let _: () = conn.pset_ex("cache", "data", 30_000)?; // PX: milisaat

    // ── SET NX: hanya jika belum wujud ────────────────────────
    let baru: bool = conn.set_nx("sekali", "pertama")?;
    let lagi: bool = conn.set_nx("sekali", "kedua")?;
    let nilai: String = conn.get("sekali")?;
    println!("Set baru: {}, set lagi: {}, nilai: {}", baru, lagi, nilai);

    // ── SET ... GET: tukar nilai, dapat nilai lama (ganti GETSET) ──
    let lama: Option<String> =
        conn.set_options("nama", "Siti Hawa", SetOptions::default().get(true))?;
    println!("Lama: {:?}", lama);

    // ── GETDEL: ambil dan padam ───────────────────────────────
    let diambil: Option<String> = conn.get_del("sekali")?;
    let selepas: Option<String> = conn.get("sekali")?;
    println!("Diambil: {:?}, selepas: {:?}", diambil, selepas);

    // ── Nombor: INCR/DECR atomik di pelayan ───────────────────
    let _: () = conn.set("kiraan", 0i64)?;
    let _: i64 = conn.incr("kiraan", 1i64)?;
    let k: i64 = conn.incr("kiraan", 5i64)?; // INCRBY memulangkan nilai baru
    let k2: i64 = conn.decr("kiraan", 3i64)?;
    println!("Kiraan: {} → {}", k, k2);

    // ── Teks ──────────────────────────────────────────────────
    let _: () = conn.set("mesej", "Hello")?;
    let panjang: i64 = conn.append("mesej", ", World!")?; // APPEND pulang panjang baru
    let mesej: String = conn.get("mesej")?;
    println!("{} ({} aksara)", mesej, panjang);

    let _: () = conn.del(&["nama", "umur", "suhu", "token", "cache", "kiraan", "mesej"])?;
    Ok(())
}

fn main() -> RedisResult<()> {
    let klien = Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_connection()?;
    demo_string(&mut conn)
}
```

Output:

```text
Ali Ahmad, 25, 31.5
Tiada: None
Set baru: true, set lagi: false, nilai: pertama
Lama: Some("Ali Ahmad")
Diambil: Some("pertama"), selepas: None
Kiraan: 6 → 3
Hello, World! (13 aksara)
```

Perhatikan:

- Redis menyimpan **bait**; `31.5f64` disimpan sebagai teks `"31.5"` dan ditukar semula oleh `FromRedisValue`.
  Untuk wang, simpan **integer sen** (`i64`), bukan `f64`.
- `INCR`/`INCRBY`/`DECRBY` memulangkan nilai **baru** dan atomik di pelayan: dua klien serentak tidak
  akan kehilangan kiraan (berbanding `GET` → tambah dalam Rust → `SET`).
- `GETSET` (`conn.getset`) lapuk sejak Redis 6.2; guna `SET … GET` (`set_options` dengan `.get(true)`).

---

# BAHAGIAN 3: Hash, List, Set, Sorted Set 🗃️

## Hash — Macam Struct dalam Redis

```rust
use redis::Commands;
use std::collections::HashMap;

fn demo_hash(conn: &mut redis::Connection) -> redis::RedisResult<()> {
    // Hash = satu kunci, banyak medan → sesuai untuk satu objek
    let _: () = conn.hset("pekerja:1", "nama", "Ali Ahmad")?;
    let _: () = conn.hset("pekerja:1", "bahagian", "ICT")?;
    let _: () = conn.hset("pekerja:1", "jawatan", "Pegawai IT")?;

    // hset_multiple menghantar HMSET (lapuk sejak Redis 4, masih berfungsi)
    let _: () = conn.hset_multiple("pekerja:2", &[("nama", "Siti Hawa"), ("bahagian", "HR")])?;

    let nama: String = conn.hget("pekerja:1", "nama")?;
    println!("Nama: {}", nama);

    // HMGET → tuple, ikut susunan medan yang diminta (hget hanya terima SATU medan)
    let (n, b): (String, String) = conn.hmget("pekerja:2", &["nama", "bahagian"])?;
    println!("{} / {}", n, b);

    // HGETALL → HashMap: TIADA susunan tetap
    let semua: HashMap<String, String> = conn.hgetall("pekerja:1")?;
    println!("Medan: {}, jawatan: {}", semua.len(), semua["jawatan"]);

    let ada: bool = conn.hexists("pekerja:1", "nama")?;
    let _: () = conn.hdel("pekerja:1", "jawatan")?;
    let bilangan: i64 = conn.hlen("pekerja:1")?;
    println!("Ada 'nama': {}, medan selepas HDEL: {}", ada, bilangan);

    // HINCRBY: kaunter dalam hash
    let _: i64 = conn.hincr("kiraan:hari", "login", 1i64)?;
    let login: i64 = conn.hincr("kiraan:hari", "login", 1i64)?;
    println!("Login hari ini: {}", login);

    let _: () = conn.del(&["pekerja:1", "pekerja:2", "kiraan:hari"])?;
    Ok(())
}

fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_connection()?;
    demo_hash(&mut conn)
}
```

Output:

```text
Nama: Ali Ahmad
Siti Hawa / HR
Medan: 3, jawatan: Pegawai IT
Ada 'nama': true, medan selepas HDEL: 2
Login hari ini: 2
```

> Dalam redis 1.x, `hget` hanya menerima **satu** medan. `conn.hget("k", &["a", "b"])` gagal compile
> dengan E0277 ``the trait bound `[&str; 2]: ToSingleRedisArg` is not satisfied`` — guna `hmget`.

Hash vs JSON dalam string: hash membolehkan membaca/menukar satu medan (`HGET`, `HINCRBY`) tanpa
membaca seluruh objek, tetapi semua nilai ialah teks rata. JSON dalam string (seperti cache-aside di
Bahagian 9) sesuai untuk objek bersarang yang sentiasa dibaca sekali gus.

## List, Set & Sorted Set

```rust
use redis::Commands;
use std::num::NonZeroUsize;

fn demo_list_set(conn: &mut redis::Connection) -> redis::RedisResult<()> {
    // ── LIST: bersusun, boleh duplikat (queue, sejarah) ───────
    let _: () = conn.rpush("barisan", &["pertama", "kedua", "ketiga"])?;
    let _: () = conn.lpush("barisan", "sebelum_pertama")?;
    let senarai: Vec<String> = conn.lrange("barisan", 0, -1)?;
    println!("List: {:?}", senarai);

    let depan: Option<String> = conn.lpop("barisan", None)?;
    let belakang: Vec<String> = conn.rpop("barisan", NonZeroUsize::new(2))?; // RPOP dengan COUNT
    let baki: i64 = conn.llen("barisan")?;
    println!("LPOP: {:?}, RPOP 2: {:?}, baki: {}", depan, belakang, baki);

    // ── SET: tiada susunan, tiada duplikat ────────────────────
    let ditambah: i64 = conn.sadd("tag:artikel1", &["rust", "programming", "rust"])?;
    println!("SADD 3 nilai → {} ditambah (duplikat diabaikan)", ditambah);
    let _: () = conn.sadd("tag:artikel2", &["rust", "async"])?;

    let ada: bool = conn.sismember("tag:artikel1", "rust")?;
    let mut gabung: Vec<String> = conn.sunion(&["tag:artikel1", "tag:artikel2"])?;
    gabung.sort(); // susunan dari Redis tidak dijamin → isih sendiri
    let sama: Vec<String> = conn.sinter(&["tag:artikel1", "tag:artikel2"])?;
    println!("Ada 'rust': {}, union: {:?}, inter: {:?}", ada, gabung, sama);

    // ── SORTED SET: setiap ahli ada skor ──────────────────────
    let _: () = conn.zadd_multiple(
        "papan",
        &[(85.5, "Ali"), (92.0, "Siti"), (78.3, "Amin"), (95.1, "Zara")],
    )?;
    let atas: Vec<(String, f64)> = conn.zrevrange_withscores("papan", 0, 2)?;
    for (i, (nama, skor)) in atas.iter().enumerate() {
        println!("  {}. {} — {:.1}", i + 1, nama, skor);
    }
    let skor: f64 = conn.zscore("papan", "Siti")?;
    let kedudukan: Option<i64> = conn.zrevrank("papan", "Siti")?;
    println!("Siti: skor {}, kedudukan {:?} (dari 0)", skor, kedudukan);

    let _: () = conn.del(&["barisan", "tag:artikel1", "tag:artikel2", "papan"])?;
    Ok(())
}

fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_connection()?;
    demo_list_set(&mut conn)
}
```

Output:

```text
List: ["sebelum_pertama", "pertama", "kedua", "ketiga"]
LPOP: Some("sebelum_pertama"), RPOP 2: ["ketiga", "kedua"], baki: 1
SADD 3 nilai → 2 ditambah (duplikat diabaikan)
Ada 'rust': true, union: ["async", "programming", "rust"], inter: ["rust"]
  1. Zara — 95.1
  2. Siti — 92.0
  3. Ali — 85.5
Siti: skor 92, kedudukan Some(1) (dari 0)
```

- `SMEMBERS`, `SUNION`, `SINTER` dan `HGETALL` **tiada susunan tetap**. Kalau susunan penting, isih
  dalam Rust atau guna sorted set.
- `RPOP` dengan `COUNT` memulangkan senarai; tanpa `COUNT` (`None`) satu nilai (`Option<String>`).
- `ZREVRANGE` masih berfungsi tetapi lapuk sejak Redis 6.2 (`ZRANGE … REV`); `zscore` dipapar `92`
  kerana `f64` 92.0 dicetak dengan `{}`.

---

# BAHAGIAN 4: TTL & Expiry ⏰

## Urus Masa Tamat

```rust
use redis::Commands;
use std::thread;
use std::time::Duration;

fn demo_ttl(conn: &mut redis::Connection) -> redis::RedisResult<()> {
    let _: () = conn.set_ex("token_akses", "abc123", 3600)?; // 1 jam
    let _: () = conn.pset_ex("otp", "123456", 300_000)?; // 5 minit (ms)
    let ttl: i64 = conn.ttl("token_akses")?;
    let pttl: i64 = conn.pttl("otp")?;
    println!("TTL token: {} s, PTTL OTP: {} ms", ttl, pttl);

    // -1 = wujud tapi kekal, -2 = tidak wujud
    let _: () = conn.set("tanpa_ttl", "nilai")?;
    let kekal: i64 = conn.ttl("tanpa_ttl")?;
    let tiada: i64 = conn.ttl("kunci_tiada")?;
    println!("Kekal: {}, tiada: {}", kekal, tiada);

    let _: () = conn.expire("tanpa_ttl", 60)?;
    let selepas: i64 = conn.ttl("tanpa_ttl")?;
    let _: () = conn.persist("tanpa_ttl")?; // buang TTL
    let semula: i64 = conn.ttl("tanpa_ttl")?;
    println!("Selepas EXPIRE: {}, selepas PERSIST: {}", selepas, semula);

    // SET biasa pada kunci yang ada TTL → TTL HILANG
    let _: () = conn.set("token_akses", "abc999")?;
    let hilang: i64 = conn.ttl("token_akses")?;
    println!("TTL token selepas SET semula: {}", hilang);

    // OTP yang tamat
    let _: () = conn.set_ex("otp_demo", "654321", 1)?;
    thread::sleep(Duration::from_millis(1500));
    let otp: Option<String> = conn.get("otp_demo")?;
    println!("OTP selepas 1.5 s: {:?}", otp);

    let _: () = conn.del(&["token_akses", "otp", "tanpa_ttl"])?;
    Ok(())
}

fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_connection()?;
    demo_ttl(&mut conn)
}
```

Output:

```text
TTL token: 3600 s, PTTL OTP: 299999 ms
Kekal: -1, tiada: -2
Selepas EXPIRE: 60, selepas PERSIST: -1
TTL token selepas SET semula: -1
OTP selepas 1.5 s: None
```

Nilai TTL boleh kurang 1 (contohnya `3599`, `299998`) pada mesin yang perlahan: masa berjalan di
antara arahan. Dua perkara yang selalu mengejutkan:

- **`SET` biasa membuang TTL.** Untuk menukar nilai tetapi mengekalkan TTL, guna `SET … KEEPTTL`
  (Redis 6.0+), atau tetapkan TTL semula.
- **TTL -1 = kekal.** Kunci cache atau had kadar tanpa TTL ialah kebocoran memori atau sekatan kekal
  ([Apa Jadi Kalau](#-apa-jadi-kalau)).

---

# BAHAGIAN 5: Connection Pool dengan deadpool-redis 🏊

## Setup Pool

```rust
use deadpool_redis::{Config, Pool, PoolConfig, Runtime};
use redis::AsyncCommands;

fn buat_pool(url: &str, saiz: usize) -> Pool {
    let mut konfig = Config::from_url(url);
    konfig.pool = Some(PoolConfig::new(saiz)); // maksimum sambungan serentak
    konfig.create_pool(Some(Runtime::Tokio1)).expect("konfigurasi pool tidak sah")
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // create_pool TIDAK menyambung lagi — sambungan dibuat bila pool.get() pertama
    let pool = buat_pool("redis://127.0.0.1:6379", 4);

    let mut conn = pool.get().await?;
    let _: () = conn.del("kiraan:serentak").await?;
    drop(conn); // pulang ke pool

    // 50 task, pool hanya 4 sambungan: task lain MENUNGGU giliran
    let mut tugasan = Vec::new();
    for _ in 0..50 {
        let p = pool.clone(); // Pool = Arc di dalam, klon murah
        tugasan.push(tokio::spawn(async move {
            let mut c = p.get().await?;
            let _: i64 = c.incr("kiraan:serentak", 1).await?;
            Ok::<_, Box<dyn std::error::Error + Send + Sync>>(())
        }));
    }
    for t in tugasan {
        t.await?.map_err(|e| e.to_string())?;
    }

    let mut conn = pool.get().await?;
    let jumlah: i64 = conn.get("kiraan:serentak").await?;
    println!("Jumlah INCR: {}", jumlah);
    let s = pool.status();
    println!("Pool: max {}, dibuka {}, terbiar {}", s.max_size, s.size, s.available);
    let _: () = conn.del("kiraan:serentak").await?;
    Ok(())
}
```

Output:

```text
Jumlah INCR: 50
Pool: max 4, dibuka 4, terbiar 3
```

- 50 task berkongsi 4 sambungan: `pool.get()` **menunggu** bila semua sedang digunakan, jadi pool juga
  menghadkan beban ke atas Redis. `INCR` atomik, jadi jumlahnya tepat 50.
- `dibuka 4, terbiar 3`: satu sambungan sedang dipegang oleh `conn` di `main` ketika `status()` dibaca.
- Sambungan **kembali ke pool bila `drop`** — jangan pegang `conn` merentasi kerja panjang yang tiada
  kaitan dengan Redis.
- `create_pool` tidak menyambung. Kalau Redis tiada, ralat muncul pada `pool.get()` pertama
  ([Ralat 5](#ralat-5-redis-tidak-berjalan)). Untuk gagal awal, `PING` semasa startup.

## Pool dalam Axum App State

```rust
use axum::{Json, Router, extract::State, http::StatusCode, routing::get};
use deadpool_redis::{Config, Pool, Runtime};
use redis::AsyncCommands;
use serde_json::{Value, json};

#[derive(Clone)]
struct AppState {
    redis: Pool,
}

// Ralat Redis → 503 dengan mesej umum; butiran hanya ke log
fn redis_tiada(e: impl std::fmt::Display) -> (StatusCode, &'static str) {
    eprintln!("ralat redis: {e}"); // dalam aplikasi sebenar: tracing::error!
    (StatusCode::SERVICE_UNAVAILABLE, "Perkhidmatan sementara tidak tersedia")
}

async fn kiraan(State(state): State<AppState>) -> Result<Json<Value>, (StatusCode, &'static str)> {
    let mut conn = state.redis.get().await.map_err(redis_tiada)?;
    let n: i64 = conn.incr("kiraan:request", 1).await.map_err(redis_tiada)?;
    Ok(Json(json!({ "kiraan_request": n })))
}

#[tokio::main]
async fn main() {
    let pool = Config::from_url("redis://127.0.0.1:6379")
        .create_pool(Some(Runtime::Tokio1))
        .expect("URL Redis tidak sah");

    let app = Router::new()
        .route("/api/kiraan", get(kiraan))
        .with_state(AppState { redis: pool });

    let pendengar = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    println!("Server pada http://127.0.0.1:3000");
    axum::serve(pendengar, app).await.unwrap();
}
```

Diuji dengan `curl` (Redis berjalan, kemudian salinan pelayan yang menunjuk ke port Redis yang tiada):

```text
GET /api/kiraan → 200 {"kiraan_request":1}
GET /api/kiraan → 200 {"kiraan_request":2}
GET /api/kiraan → 503 Perkhidmatan sementara tidak tersedia      (Redis tiada)
log pelayan:      ralat redis: Error occurred while creating a new object: timed out
```

Kenapa tidak `unwrap()` seperti contoh ringkas biasa? `state.redis.get().await.unwrap()` membuat setiap
permintaan **panic** bila Redis mati sebentar; dan menghantar teks ralat Redis kepada pengguna
mendedahkan butiran dalaman. Pola ralat aplikasi penuh (`IntoResponse` untuk enum ralat) ada dalam
[Axum Guide](axum_guide.md) dan [Error Handling](error_handling.md).

---

# BAHAGIAN 6: Async Redis Operations ⚡

## AsyncCommands trait

```rust
use redis::AsyncCommands;
use deadpool_redis::{Config, Runtime};

#[tokio::main]
async fn main() -> redis::RedisResult<()> {
    let pool = Config::from_url("redis://127.0.0.1:6379")
        .create_pool(Some(Runtime::Tokio1))
        .unwrap();

    let mut conn = pool.get().await.unwrap();

    // AsyncCommands — sama seperti Commands tapi async
    let _: () = conn.set("kunci", "nilai").await?;
    let nilai: String = conn.get("kunci").await?;
    println!("{}", nilai);

    // SET dengan EX
    let _: () = conn.set_ex("token", "abc", 3600u64).await?;

    // Hash
    let _: () = conn.hset("user:1", "nama", "Ali").await?;
    let _: () = conn.hset("user:1", "umur", 25i32).await?;
    let nama: String = conn.hget("user:1", "nama").await?;
    println!("Nama: {}", nama);

    // Increment
    let _: () = conn.incr("kiraan", 1i64).await?;

    // Serentak! Setiap future perlu sambungan SENDIRI dari pool —
    // satu `conn` tidak boleh dipinjam `&mut` oleh 3 future serentak (error E0499).
    let mut c1 = pool.get().await.unwrap();
    let mut c2 = pool.get().await.unwrap();
    let mut c3 = pool.get().await.unwrap();
    let (r1, r2, r3): (String, i64, String) = tokio::join!(
        async { c1.get("kunci").await.unwrap_or_default() },
        async { c2.incr("kiraan", 1i64).await.unwrap_or(0) },
        async { c3.hget("user:1", "nama").await.unwrap_or_default() },
    );
    println!("Serentak: {}, {}, {}", r1, r2, r3);

    // Bersihkan
    let _: () = conn.del("kunci").await?;
    let _: () = conn.del("token").await?;
    let _: () = conn.del("user:1").await?;
    let _: () = conn.del("kiraan").await?;

    Ok(())
}
```

Output:

```text
nilai
Nama: Ali
Serentak: nilai, 2, Ali
```

Dengan **pool**, setiap future serentak perlu sambungan **sendiri** (`c1`, `c2`, `c3`): satu `conn`
tidak boleh dipinjam `&mut` oleh tiga future serentak (E0499). Dengan `MultiplexedConnection` atau
`ConnectionManager`, anda boleh `clone()` sambungan untuk setiap future — semuanya berkongsi satu TCP.

---

# BAHAGIAN 7: Pub/Sub 📣

## Publisher dan Subscriber

```rust
use redis::{Client, Commands, Msg};
use std::sync::mpsc;
use std::thread;

fn main() -> redis::RedisResult<()> {
    let klien = Client::open("redis://127.0.0.1:6379")?;
    let (sedia_tx, sedia_rx) = mpsc::channel();

    // ── Subscriber: sambungan SENDIRI, dalam thread sendiri ───
    let klien_sub = klien.clone();
    let subscriber = thread::spawn(move || -> redis::RedisResult<()> {
        let mut conn = klien_sub.get_connection()?;
        let mut pubsub = conn.as_pubsub();
        pubsub.subscribe(&["berita", "notifikasi"])?;
        sedia_tx.send(()).expect("thread utama sudah tiada"); // isyarat: SUBSCRIBE selesai

        loop {
            let msg: Msg = pubsub.get_message()?;
            let data: String = msg.get_payload()?;
            println!("[{}] {}", msg.get_channel_name(), data);
            if data == "HENTI" {
                return Ok(());
            }
        }
    });

    // ── Publisher: tunggu isyarat, bukan sleep ────────────────
    sedia_rx.recv().expect("subscriber gagal bermula");
    let mut pub_conn = klien.get_connection()?;
    let _: i64 = pub_conn.publish("berita", "Mesyuarat jam 3 petang")?;
    let _: i64 = pub_conn.publish("notifikasi", "5 pekerja baru berdaftar")?;
    let _: i64 = pub_conn.publish("berita", "HENTI")?;

    subscriber.join().expect("thread subscriber panik")
}
```

Output:

```text
[berita] Mesyuarat jam 3 petang
[notifikasi] 5 pekerja baru berdaftar
[berita] HENTI
```

Versi lama contoh ini menunggu `thread::sleep(500ms)` sebelum PUBLISH dan "berharap" pelanggan sudah
sedia. Pub/Sub ialah **tembak dan lupa**: mesej yang diterbitkan sebelum `SUBSCRIBE` selesai hilang
begitu sahaja. `PUBLISH` memulangkan bilangan penerima — tanpa pelanggan:

```text
Penerima: 0
```

Isyarat `mpsc` di atas menggantikan tekaan masa dengan kepastian.

## Async Pub/Sub dengan Tokio

```rust
use futures::StreamExt;
use redis::AsyncCommands;

#[tokio::main]
async fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;

    // 1. Subscribe DAHULU, dalam task utama — bila await selesai, Redis sudah daftar kita
    let mut pubsub = klien.get_async_pubsub().await?;
    pubsub.subscribe("siaran").await?;
    pubsub.psubscribe("bahagian:*").await?; // corak

    // 2. Baru pindahkan strim ke task lain
    let pendengar = tokio::spawn(async move {
        let mut strim = pubsub.into_on_message();
        while let Some(mesej) = strim.next().await {
            let data: String = mesej.get_payload().unwrap_or_default();
            println!("[{}] {}", mesej.get_channel_name(), data);
            if data == "SELESAI" {
                break;
            }
        }
    });

    // 3. Publish guna sambungan LAIN (sambungan pub/sub tidak boleh buat GET/SET)
    let mut conn = klien.get_multiplexed_async_connection().await?;
    for (saluran, teks) in [
        ("siaran", "Mesyuarat jam 3 petang"),
        ("bahagian:ICT", "Server baru dipasang"),
        ("bahagian:HR", "Borang cuti dikemas kini"),
        ("siaran", "SELESAI"),
    ] {
        let penerima: i64 = conn.publish(saluran, teks).await?;
        println!("publish {saluran} → {penerima} penerima");
    }

    pendengar.await.expect("task pendengar panik");
    Ok(())
}
```

Output (baris `publish` dan baris mesej boleh bercampur susunan; set barisnya sama setiap kali):

```text
publish siaran → 1 penerima
[siaran] Mesyuarat jam 3 petang
publish bahagian:ICT → 1 penerima
[bahagian:ICT] Server baru dipasang
publish bahagian:HR → 1 penerima
[bahagian:HR] Borang cuti dikemas kini
publish siaran → 1 penerima
[siaran] SELESAI
```

Kuncinya: `subscribe().await` diselesaikan **dalam task utama** sebelum mana-mana `publish`. Bila await
itu pulang, Redis sudah mendaftarkan pelanggan, jadi mesej pertama tidak hilang.

Perlukan mesej yang **tidak boleh hilang** (pelanggan mati, restart, kerja yang mesti diproses)? Guna
**Redis Streams** (`XADD`, `XREADGROUP`, `XACK`) atau broker mesej — bukan Pub/Sub.

## 🧠 Brain Teaser #2

Apakah masalah menggunakan sambungan yang sama untuk Pub/Sub dan operasi biasa?

<details>
<summary>👀 Jawapan</summary>

```text
Selepas SUBSCRIBE (RESP2), sambungan masuk "mod pub/sub" dan hanya boleh:
  SUBSCRIBE, PSUBSCRIBE, UNSUBSCRIBE, PUNSUBSCRIBE, PING, QUIT
Arahan lain (GET, SET, HSET, ...) ditolak oleh Redis.

Dalam crate redis 1.x, sistem jenis membantu:
  - async: client.get_async_pubsub() memulangkan aio::PubSub — jenis berasingan.
    pubsub.get("kunci") ialah E0599 ("the method `get` exists ... but its trait
    bounds were not satisfied"): kod salah tidak compile.
  - sync: conn.as_pubsub() meminjam `conn` secara &mut selagi `pubsub` hidup,
    jadi `conn.get(..)` dalam tempoh itu ialah E0499.

Penyelesaian: dua sambungan.
  1. sambungan pub/sub khas (dalam task/thread sendiri)
  2. pool / MultiplexedConnection untuk arahan biasa DAN untuk PUBLISH
```
</details>

---

# BAHAGIAN 8: Transactions & Pipelines 🔄

## Pipeline — Hantar Banyak Command Sekaligus

```rust
use redis::{Client, Commands};

fn demo_pipeline(conn: &mut redis::Connection) -> redis::RedisResult<()> {
    // Satu round-trip untuk 4 arahan (TIDAK atomik: klien lain boleh menyelit)
    let hasil: (bool, bool, String, String) = redis::pipe()
        .set("a", "1")
        .set("b", "2")
        .get("a")
        .get("b")
        .query(conn)?;
    println!("Pipeline: {:?}", hasil);

    // Tanpa tuple: setiap jawapan sebagai redis::Value
    let mentah: Vec<redis::Value> = redis::pipe().set("x", 10).incr("x", 5).get("x").query(conn)?;
    println!("Mentah: {:?}", mentah);

    // .ignore() membuang jawapan itu — tuple hanya untuk yang tinggal
    let (nilai,): (String,) = redis::pipe()
        .set("temp", "sementara").ignore()
        .get("temp")
        .query(conn)?;
    println!("Selepas ignore: {}", nilai);

    let _: () = conn.del(&["a", "b", "x", "temp"])?;
    Ok(())
}

#[derive(Debug)]
enum Pindahan {
    Berjaya,
    BakiTidakCukup,
}

/// WATCH + MULTI/EXEC melalui redis::transaction.
/// Closure pulang Ok(None) = "EXEC dibatalkan, cuba lagi" — JANGAN guna untuk "tak cukup baki".
fn pindah(conn: &mut redis::Connection, dari: &str, ke: &str, jumlah: i64) -> redis::RedisResult<Pindahan> {
    redis::transaction(conn, &[dari], |conn, pipe| {
        let baki: i64 = conn.get::<_, Option<i64>>(dari)?.unwrap_or(0); // ralat Redis naik, bukan jadi 0
        if baki < jumlah {
            return Ok(Some(Pindahan::BakiTidakCukup)); // Some → keluar dari gelung
        }
        let selesai: Option<()> = pipe
            .decr(dari, jumlah).ignore()
            .incr(ke, jumlah).ignore()
            .query(conn)?; // None jika kunci WATCH berubah → transaction cuba lagi
        Ok(selesai.map(|()| Pindahan::Berjaya))
    })
}

fn main() -> redis::RedisResult<()> {
    let klien = Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_connection()?;
    demo_pipeline(&mut conn)?;

    let _: () = conn.set("akaun:ali", 50_000i64)?; // sen
    let _: () = conn.set("akaun:siti", 10_000i64)?;
    for jumlah in [20_000, 99_900] {
        let r = pindah(&mut conn, "akaun:ali", "akaun:siti", jumlah)?;
        let (a, s): (i64, i64) = (conn.get("akaun:ali")?, conn.get("akaun:siti")?);
        println!("pindah {jumlah} sen: {r:?} → ali {a}, siti {s}");
    }
    let _: () = conn.del(&["akaun:ali", "akaun:siti"])?;
    Ok(())
}
```

Output:

```text
Pipeline: (true, true, "1", "2")
Mentah: [ok, int(15), bulk-string('"15"')]
Selepas ignore: sementara
pindah 20000 sen: Berjaya → ali 30000, siti 30000
pindah 99900 sen: BakiTidakCukup → ali 30000, siti 30000
```

Tiga alat, tiga jaminan berbeza:

| Alat | Satu round-trip? | Klien lain boleh menyelit? | Batal jika gagal? |
|---|---|---|---|
| `redis::pipe()` | Ya | **Ya** | Tidak |
| `redis::pipe().atomic()` (MULTI/EXEC) | Ya | Tidak | **Tidak** — tiada rollback |
| `redis::transaction` (WATCH + MULTI/EXEC) | Tidak (baca dulu) | Tidak; EXEC dibatalkan jika kunci WATCH berubah, lalu cuba semula | Tidak |
| `redis::Script` (Lua) | Ya | Tidak | Tidak — tetapi anda boleh `return` sebelum menulis |

Dua perangkap dalam `redis::transaction`:

1. **`Ok(None)` dari closure bermaksud "cuba lagi"**, bukan "batal". Sumber crate `redis` 1.8.5:
   `match response { None => { continue; } … }`. Versi lama contoh ini memulangkan `Ok(None)` bila baki
   tidak cukup → gelung tanpa henti ([Apa Jadi Kalau](#-apa-jadi-kalau)). Untuk "batal dengan
   keputusan", pulangkan `Ok(Some(nilai))` seperti `Pindahan::BakiTidakCukup` di atas.
2. **`conn.get(..).unwrap_or(0)` menyembunyikan ralat.** Ralat sambungan atau WRONGTYPE menjadi "baki
   0". Guna `Option<i64>` dan `?`.

### MULTI/EXEC bukan "semua atau tiada"

Arahan dalam `MULTI/EXEC` dilaksanakan **tanpa diselit** oleh klien lain, tetapi kalau satu arahan
gagal semasa `EXEC`, arahan lain **tetap berlaku**. Diuji: `baki = 500`, kemudian
`MULTI; DECRBY baki 100; INCRBY senarai 100 (senarai ialah LIST); INCR baki; EXEC`:

```text
hasil EXEC: Err(Pipeline failure: [(Index 1, error: "WRONGTYPE": Operation against a key holding the wrong kind of value)])
baki selepas: 401
```

Baki menjadi 401: DECRBY dan INCR berjaya walaupun arahan tengah gagal. Untuk "semak dahulu, baru tulis"
yang benar-benar atomik, guna skrip Lua (makmal Tugasan 4) atau WATCH dengan semakan dalam closure.

---

# BAHAGIAN 9: Patterns — Cache, Session, Rate Limit 🎯

## Pattern 1: Cache Aside

```rust
use deadpool_redis::{Config, Pool, Runtime};
use redis::AsyncCommands;
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize, Clone)]
struct DataPekerja {
    id: u32,
    nama: String,
    gaji_sen: i64,
}

type Hasil<T> = Result<T, Box<dyn std::error::Error>>;

async fn baca_db(id: u32) -> DataPekerja {
    tokio::time::sleep(std::time::Duration::from_millis(50)).await; // DB yang lambat
    DataPekerja { id, nama: format!("Pekerja {id}"), gaji_sen: 450_000 }
}

async fn dapatkan_pekerja(pool: &Pool, id: u32) -> Hasil<DataPekerja> {
    let mut conn = pool.get().await?;
    let kunci = format!("cache:pekerja:{id}");

    // 1. Semak cache
    if let Some(json) = conn.get::<_, Option<String>>(&kunci).await? {
        println!("  HIT  {kunci}");
        return Ok(serde_json::from_str(&json)?);
    }

    // 2. MISS → baca DB, 3. simpan dengan TTL
    println!("  MISS {kunci} → baca DB");
    let pekerja = baca_db(id).await;
    let _: () = conn.set_ex(&kunci, serde_json::to_string(&pekerja)?, 300).await?;
    Ok(pekerja)
}

async fn kemaskini_pekerja(pool: &Pool, baru: DataPekerja) -> Hasil<()> {
    // 1. Tulis DB DAHULU (simulasi) ...
    println!("  tulis DB: gaji {} sen", baru.gaji_sen);
    // 2. ... kemudian PADAM cache. Bacaan seterusnya akan MISS dan ambil data baru.
    let mut conn = pool.get().await?;
    let _: () = conn.del(format!("cache:pekerja:{}", baru.id)).await?;
    Ok(())
}

#[tokio::main]
async fn main() -> Hasil<()> {
    let pool = Config::from_url("redis://127.0.0.1:6379").create_pool(Some(Runtime::Tokio1))?;

    let p = dapatkan_pekerja(&pool, 7).await?;
    dapatkan_pekerja(&pool, 7).await?;
    kemaskini_pekerja(&pool, DataPekerja { gaji_sen: 480_000, ..p }).await?;
    dapatkan_pekerja(&pool, 7).await?;

    let mut conn = pool.get().await?;
    let _: () = conn.del("cache:pekerja:7").await?;
    Ok(())
}
```

Output:

```text
  MISS cache:pekerja:7 → baca DB
  HIT  cache:pekerja:7
  tulis DB: gaji 480000 sen
  MISS cache:pekerja:7 → baca DB
```

Peraturan cache-aside:

- **Tulis DB dahulu, kemudian `DEL` cache.** Jangan `SET` cache dengan nilai baru: dua penulis serentak
  boleh meninggalkan nilai yang lebih lama dalam cache. Memadam bermaksud bacaan seterusnya mengambil
  nilai terkini dari DB.
- **Sentiasa TTL.** Walaupun `DEL` terlepas (proses mati di antara tulis DB dan DEL), data lapuk
  hilang sendiri selepas TTL.
- **Cache bukan rekod rasmi.** Data yang hanya disimpan dalam Redis dengan TTL akan **lenyap**. Versi
  lama bab ini mencipta pekerja hanya dalam cache (`SET … EX 300`) — selepas 5 minit pekerja itu tiada.
- **Rempuhan cache (stampede):** bila kunci popular tamat, ratusan permintaan serentak MISS dan
  semuanya membaca DB. Kurangkan dengan TTL berbeza sedikit (jitter), atau satu "kunci kerja"
  `SET lock:… NX EX 5` supaya hanya satu permintaan memuat semula.

## Pattern 2: Session Management

> Corak di bawah menunjukkan apa yang berlaku di sebalik tabir. Untuk aplikasi Axum, guna
> `tower-sessions` dengan `RedisStore`: [Session Management](session_management.md#bab-6-store-production--redis-)
> (flag cookie, `cycle_id` semasa login, `flush` semasa logout, tamat tempoh).

```rust
use redis::AsyncCommands;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

#[derive(Debug, Serialize, Deserialize)]
struct DataSesi {
    id_pengguna: u32,
    nama: String,
    peranan: Vec<String>,
}

const TTL_SESI: u64 = 1800; // 30 minit tanpa aktiviti

async fn buat_sesi(conn: &mut impl AsyncCommands, data: &DataSesi) -> redis::RedisResult<String> {
    let id_sesi = Uuid::new_v4().to_string(); // 122 bit rawak — tidak boleh diteka
    let json = serde_json::to_string(data).expect("DataSesi sentiasa boleh disiri");
    let _: () = conn.set_ex(format!("sesi:{id_sesi}"), json, TTL_SESI).await?;
    Ok(id_sesi)
}

/// Baca sesi dan lanjutkan TTL (tamat tempoh "sliding")
async fn dapatkan_sesi(conn: &mut impl AsyncCommands, id_sesi: &str) -> redis::RedisResult<Option<DataSesi>> {
    let kunci = format!("sesi:{id_sesi}");
    // GETEX = GET + set TTL baru dalam SATU arahan (Redis 6.2+)
    let json: Option<String> = conn.get_ex(&kunci, redis::Expiry::EX(TTL_SESI)).await?;
    Ok(json.and_then(|j| serde_json::from_str(&j).ok()))
}

async fn hapus_sesi(conn: &mut impl AsyncCommands, id_sesi: &str) -> redis::RedisResult<()> {
    let _: () = conn.del(format!("sesi:{id_sesi}")).await?;
    Ok(())
}

#[tokio::main]
async fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_multiplexed_async_connection().await?;

    let data = DataSesi { id_pengguna: 7, nama: "Ali".into(), peranan: vec!["pentadbir".into()] };
    let id = buat_sesi(&mut conn, &data).await?;
    println!("ID sesi: {} aksara", id.len());

    let _: () = conn.expire(format!("sesi:{id}"), 10).await?; // pura-pura hampir tamat
    let sesi = dapatkan_sesi(&mut conn, &id).await?;
    let ttl: i64 = conn.ttl(format!("sesi:{id}")).await?;
    println!("Sesi: {:?}", sesi.map(|s| s.nama));
    println!("TTL selepas dibaca: {} s", ttl);

    hapus_sesi(&mut conn, &id).await?;
    println!("Selepas logout: {:?}", dapatkan_sesi(&mut conn, &id).await?.map(|s| s.nama));
    Ok(())
}
```

Output:

```text
ID sesi: 36 aksara
Sesi: Some("Ali")
TTL selepas dibaca: 1800 s
Selepas logout: None
```

- `GETEX` membaca dan melanjutkan TTL dalam **satu** arahan (tamat tempoh "sliding"). Versi lama
  menggunakan `GET` kemudian `EXPIRE` dengan 1800 tetap, walaupun sesi dicipta dengan TTL lain.
- ID sesi mesti rawak (UUID v4 = 122 bit rawak) dan **ditukar selepas log masuk** (session fixation —
  [Session Management](session_management.md)).

## Pattern 3: Rate Limiting

**Tetingkap tetap** (fixed window) ialah kaunter per tempoh: `INCR had:<ip>`, dan pada kiraan pertama
`EXPIRE had:<ip> 60`. Versi lama bab ini melabelnya "sliding window" — ia bukan: 100 permintaan pada
saat ke-59 dan 100 lagi pada saat ke-61 semuanya dibenarkan.

Perangkap utamanya: `INCR` dan `EXPIRE` sebagai **dua** arahan berasingan. Kalau proses mati di antara
keduanya (deploy, crash, timeout):

```text
kiraan 1, TTL -1
```

Kunci itu tiada TTL dan **tidak akan reset**: selepas `had` permintaan, pengguna disekat selama-lamanya.
Betulkan dengan `INCR` + `EXPIRE … NX` dalam satu `MULTI/EXEC` (Redis 7.0+) — ini Tugasan 3 makmal.

**Token bucket** membenarkan letusan pendek (kapasiti) tetapi mengehadkan kadar purata. Semua logik
dalam Lua supaya baca-kira-tulis atomik:

```rust
use redis::AsyncCommands;

// Token bucket dalam Lua: baca, kira, tulis — SATU langkah atomik di pelayan.
// Masa diambil dari jam Redis (TIME), bukan jam setiap pelayan aplikasi.
const SKRIP_BALDI: &str = r#"
local kapasiti = tonumber(ARGV[1])
local kadar    = tonumber(ARGV[2])          -- token sesaat
local t        = redis.call('TIME')
local sekarang = tonumber(t[1]) + tonumber(t[2]) / 1000000

local data  = redis.call('HMGET', KEYS[1], 'token', 'masa')
local token = tonumber(data[1]) or kapasiti
local lalu  = tonumber(data[2]) or sekarang
token = math.min(kapasiti, token + (sekarang - lalu) * kadar)

local dibenarkan = 0
if token >= 1 then
  token = token - 1
  dibenarkan = 1
end
redis.call('HSET', KEYS[1], 'token', token, 'masa', sekarang)
redis.call('EXPIRE', KEYS[1], math.ceil(kapasiti / kadar) + 1)
return dibenarkan
"#;

async fn ambil_token(
    conn: &mut redis::aio::MultiplexedConnection,
    pengecam: &str,
    kapasiti: u32,
    kadar: f64,
) -> redis::RedisResult<bool> {
    let ok: i64 = redis::Script::new(SKRIP_BALDI)
        .key(format!("baldi:{pengecam}"))
        .arg(kapasiti)
        .arg(kadar)
        .invoke_async(conn)
        .await?;
    Ok(ok == 1)
}

#[tokio::main]
async fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_multiplexed_async_connection().await?;
    let _: () = conn.del("baldi:ali").await?;

    let mut tanda = String::new();
    for _ in 0..5 {
        tanda += if ambil_token(&mut conn, "ali", 3, 2.0).await? { "✔ " } else { "✘ " };
    }
    println!("5 permintaan serta-merta: {}", tanda.trim_end());

    tokio::time::sleep(std::time::Duration::from_millis(600)).await; // 0.6 s × 2/s = 1.2 token
    let lepas = ambil_token(&mut conn, "ali", 3, 2.0).await?;
    println!("Selepas 0.6 s: {}", if lepas { "✔" } else { "✘" });
    let _: () = conn.del("baldi:ali").await?;
    Ok(())
}
```

Output:

```text
5 permintaan serta-merta: ✔ ✔ ✔ ✘ ✘
Selepas 0.6 s: ✔
```

- Masa daripada `redis.call('TIME')`, bukan jam setiap pelayan aplikasi: tiga pelayan dengan jam yang
  berbeza 2 saat akan memberi token percuma atau menyekat tanpa sebab.
- `HSET` dengan banyak medan (Redis 4.0+) menggantikan `HMSET` yang lapuk.
- **Pengecam** ialah bahagian paling sukar: IP sebenar di belakang proxy, dan `X-Forwarded-For` yang
  boleh dipalsukan klien. Lihat [Web Security › Ralat 5](web_security.md#ralat-5-semua-pengguna-mendapat-429-di-belakang-proxy)
  dan [Rate Limiting & Brute Force](web_security.md#bahagian-8-rate-limiting--brute-force-).

---

# 📋 Rujukan Pantas — Redis Cheat Sheet

## Data Structures & Commands

```text
STRING:    SET (EX/PX/NX/XX/GET/KEEPTTL), GET, GETDEL, GETEX, MSET, MGET, INCR(BY), DECR(BY), APPEND
HASH:      HSET (banyak medan), HGET, HMGET, HGETALL, HDEL, HEXISTS, HLEN, HINCRBY
LIST:      LPUSH, RPUSH, LPOP, RPOP (COUNT), LRANGE, LLEN, BLPOP
SET:       SADD, SREM, SMEMBERS, SISMEMBER, SCARD, SUNION, SINTER, SDIFF
ZSET:      ZADD, ZRANGE (REV/BYSCORE), ZSCORE, ZRANK, ZREVRANK, ZCARD, ZREM
GENERIC:   DEL, UNLINK, EXISTS, TYPE, TTL, PTTL, EXPIRE (NX/XX), PERSIST, SCAN
LAPUK:     GETSET → SET … GET;  HMSET → HSET;  ZREVRANGE → ZRANGE … REV
JANGAN dalam produksi: KEYS * (O(N), menyekat) → guna SCAN
```

## Rust Types Mapping

```rust,ignore
// Arahan yang hasilnya diabaikan: nyatakan ()  (Rust 1.100+, Ralat 1)
let _: () = conn.set("kunci", "teks")?;
let _: () = conn.set_ex("kunci", "teks", 60)?;      // TTL 60 s

let s: String = conn.get("kunci")?;                  // ralat kalau kunci TIADA
let opt: Option<String> = conn.get("kunci")?;        // None kalau tiada
let n: i64 = conn.incr("kiraan", 1)?;                // nilai baru
let ok: bool = conn.set_nx("kunci", "v")?;           // true = berjaya ditetapkan
let m: HashMap<String, String> = conn.hgetall("h")?; // tiada susunan
let (a,): (String,) = redis::pipe().set("x", 1).ignore().get("x").query(&mut conn)?;
```

## Connection Pool

```rust,ignore
use deadpool_redis::{Config, Runtime};

let pool = Config::from_url("redis://127.0.0.1:6379")
    .create_pool(Some(Runtime::Tokio1))?;     // belum menyambung

let mut conn = pool.get().await?;             // sambungan eksklusif
// ... guna conn ...
drop(conn);                                    // kembali ke pool
```

## Pattern Penting

```text
Cache Aside:    semak cache → miss → baca DB → SET … EX
Invalidation:   tulis DB → DEL cache (bukan SET)
Write Through:  tulis DB + cache bersama
TTL:            SETIAP kunci cache/had kadar ada TTL
Atomik:         satu arahan > MULTI/EXEC > Lua; MULTI tiada rollback
Kunci teragih:  SET lock:x <token> NX EX 30; lepas dengan Lua (semak token dahulu)
```

## Key Naming Convention

```text
Guna : sebagai pemisah, dan awalan aplikasi bila Redis dikongsi
  app:pekerja:1234              → hash / JSON pekerja 1234
  app:sesi:<uuid>               → data sesi
  app:cache:pekerja:1234        → cache
  app:had:10.0.0.7              → had kadar per IP
  app:lock:laporan_bulanan      → kunci teragih
  app:stat:login:2026-12-22     → statistik harian
```

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

**1. Protokol RESP.** `conn.set("kunci", "nilai")` dihantar sebagai teks ringkas:

```text
*3\r\n$3\r\nSET\r\n$5\r\nkunci\r\n$5\r\nnilai\r\n      →  +OK\r\n
```

Jawapan ditukar ke jenis Rust oleh `FromRedisValue`. Ini sebabnya `let umur: i64 = conn.get("nama")`
ialah ralat **runtime**, bukan compile: compiler tidak tahu apa yang tersimpan dalam Redis
([Ralat 2](#ralat-2-incompatible-type--could-not-convert-from-string)).

**2. Satu thread pelaksana arahan.** Redis menjalankan arahan satu per satu (I/O rangkaian boleh guna
thread lain sejak Redis 6, tetapi pelaksanaan arahan kekal satu thread). Akibatnya:

- setiap arahan tunggal **atomik** — `INCR` tidak pernah kehilangan kiraan;
- arahan O(N) (`KEYS *`, `SMEMBERS` pada set gergasi, `HGETALL` hash besar, skrip Lua yang lama)
  **menyekat semua klien**. `SCAN` memecah kerja kepada banyak panggilan kecil, dengan kos: satu kunci
  boleh muncul lebih sekali, jadi kumpul dalam `HashSet` (makmal Tugasan 5).

**3. Multiplexing.** `MultiplexedConnection` menghantar permintaan banyak task melalui satu TCP dan
memadankan jawapan mengikut susunan. Pantas, tetapi keadaan per-sambungan (`WATCH`, `SELECT`, mod
pub/sub, `BLPOP`) dikongsi semua task — sebab itu transaksi WATCH perlu sambungan eksklusif (pool).

**4. Memori dan persistence.** Lalai `maxmemory-policy noeviction`: bila memori penuh, **tulis ditolak**
dengan ralat. Untuk Redis yang hanya cache, tetapkan `maxmemory` dan `allkeys-lru` (atau `volatile-lru`
kalau hanya kunci ber-TTL boleh dibuang). RDB/AOF menentukan berapa banyak data hilang selepas restart —
satu lagi sebab cache bukan rekod rasmi.

**5. Kenapa `!` dalam E0277?** Bila hasil `conn.set(..)?` tidak digunakan, tiada apa yang menentukan
jenis pulangan generik `RV`. Rust 1.100 (edition 2024) memilih `!` (jenis "tidak pernah"), dan `!` tidak
melaksanakan `FromRedisValue`. Nota compiler sendiri menyebut perubahan algoritma inferens jenis
(issue #148922). `let _: () =` menyelesaikannya.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output sebenar (rustc 1.100.1, edition 2024, Windows; Redis 8.12.2). Laluan registry cargo dipendekkan
kepada `…\redis-1.8.5`.

## Ralat 1: E0277 — `FromRedisValue` tidak dilaksanakan untuk `!`

```rust,compile_fail,E0277
use redis::Commands;

fn main() -> redis::RedisResult<()> {
    let klien = redis::Client::open("redis://127.0.0.1:6379")?;
    let mut conn = klien.get_connection()?;
    conn.set("kunci", "nilai")?;
    Ok(())
}
```

```text
error[E0277]: the trait bound `!: FromRedisValue` is not satisfied
    --> src\bin\e_never.rs:6:10
     |
   6 |     conn.set("kunci", "nilai")?;
     |          ^^^ the trait `FromRedisValue` is not implemented for `!`
     |
     = help: the following other types implement trait `FromRedisValue`:
               ()
               (T,)
               (T1, T2)
               ...
             and 61 others
     = note: this error might have been caused by changes to Rust's type-inference algorithm (see issue #148922 <https://github.com/rust-lang/rust/issues/148922> for more information)
     = help: you might have intended to use the type `()` here instead
note: required by a bound in `redis::Commands::set`
    --> …\redis-1.8.5\src\commands\macros.rs:218:60
```

**Kenapa:** hasil `set` diabaikan, jadi jenis pulangan tidak dapat disimpulkan (Di Bawah Tabir #5).
**Betulkan:** `let _: () = conn.set("kunci", "nilai")?;`

## Ralat 2: Incompatible type — "Could not convert from string."

```rust,ignore
let _: () = conn.set("nama", "Ali Ahmad")?;
let umur: i64 = conn.get("nama")?;
```

```text
Error: Incompatible type - "Could not convert from string." (value was bulk-string('"Ali Ahmad"'))
```

**Kenapa:** kunci wujud, tetapi teksnya bukan nombor. Compiler tidak boleh menyemak kandungan Redis.
**Betulkan:** satu jenis tetap bagi setiap corak kunci (konvensyen nama di atas), dan `Option<T>` untuk
kunci yang mungkin tiada.

## Ralat 3: `.ignore()` — "Array response of wrong dimension"

```rust,ignore
let (_, nilai): ((), String) = redis::pipe()
    .set("temp", "sementara").ignore()
    .get("temp")
    .query(&mut conn)?;
```

```text
Error: Incompatible type - "Array response of wrong dimension" (value was array([bulk-string('"sementara"')]))
```

**Kenapa:** `.ignore()` membuang jawapan `SET` daripada hasil; pelayan memulangkan **satu** elemen,
tetapi tuple meminta dua. **Betulkan:** tuple hanya untuk arahan yang tidak di-`ignore`:
`let (nilai,): (String,) = …` (perhatikan koma — tuple satu elemen).

## Ralat 4: WRONGTYPE

```rust,ignore
let _: () = conn.hset("pekerja:1", "nama", "Ali Ahmad")?;
let nama: Option<String> = conn.get("pekerja:1")?;   // GET pada HASH
```

```text
Error: "WRONGTYPE": Operation against a key holding the wrong kind of value
```

**Kenapa:** setiap kunci ada **satu** jenis (string, hash, list, …) dan arahan mesti sepadan. Kunci
`pekerja:1` sudah ialah hash, jadi `GET` ditolak. **Betulkan:** `HGET`/`HGETALL`, atau awalan berbeza
untuk jenis berbeza (`cache:pekerja:1` untuk JSON string, `pekerja:1` untuk hash). `TYPE pekerja:1`
dalam `redis-cli` menunjukkan jenisnya.

## Ralat 5: Redis tidak berjalan

Makmal dijalankan dengan `REDIS_URL` menunjuk ke port tanpa pelayan:

```text
Error: Pool(Backend(timed out))
```

dan `cargo test`:

```text
Redis tidak dapat dicapai (Error occurred while creating a new object: timed out). Jalankan Redis dahulu, atau tetapkan REDIS_URL.
```

**Kenapa:** `create_pool` tidak menyambung; `pool.get()` pertama yang gagal. Pada Windows ia mengambil
kira-kira 1 saat sebelum `timed out`; pada sistem lain teksnya boleh berbeza (contohnya sambungan
ditolak). **Betulkan:** jalankan Redis ([Sediakan Redis untuk Ujian](#sediakan-redis-untuk-ujian)),
semak `REDIS_URL`, dan `PING` semasa startup supaya aplikasi gagal awal dengan mesej yang jelas.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Yang berlaku (diuji) |
|---|---|
| closure `redis::transaction` memulangkan `Ok(None)` untuk "baki tidak cukup" | Gelung tanpa henti: closure dipanggil sekurang-kurangnya 5 000 kali dalam 5 saat dan tidak pernah selesai (dihentikan oleh `timeout`) |
| satu arahan dalam `MULTI/EXEC` gagal | Arahan lain tetap berlaku: `baki` 500 → 401 (Bahagian 8) |
| proses mati di antara `INCR` dan `EXPIRE` | `TTL` = -1: kunci had kadar kekal, pengguna disekat selama-lamanya |
| `PUBLISH` sebelum pelanggan `SUBSCRIBE` | `PUBLISH` pulang 0; mesej hilang |
| `SET` biasa pada kunci yang ada TTL | TTL hilang (-1): kunci kekal |
| data hanya disimpan dalam cache dengan `EX 300` | Lenyap selepas 5 minit; cache bukan pangkalan data |
| `KEYS *` pada Redis produksi berjuta kunci | Semua klien lain menunggu sehingga ia selesai — guna `SCAN` |
| klien menghantar `X-Forwarded-For` palsu dan had kadar mempercayainya | Setiap permintaan dapat kaunter baru — had kadar tidak berkesan ([Web Security](web_security.md#ralat-5-semua-pengguna-mendapat-429-di-belakang-proxy)) |
| memori Redis penuh dengan polisi lalai `noeviction` | Arahan tulis ditolak dengan ralat; bacaan masih berjalan |

---

# 🏗️ Makmal: Lapisan Cache Pekerja

Bina lapisan Redis untuk aplikasi pekerja: cache-aside dengan pembatalan, had kadar tetingkap tetap
yang **tidak boleh** kehilangan TTL, pindahan baki atomik dengan Lua, dan kiraan kunci dengan `SCAN`.
"Pangkalan data" ialah `HashMap` palsu yang mengira bacaan, supaya ujian boleh membuktikan cache
benar-benar mengelak DB.

Makmal ini **memerlukan Redis sebenar** (tidak seperti makmal CRUD yang guna SQLite dalam memori):
yang diuji ialah tingkah laku pelayan — TTL, atomik, Lua.

## Sediakan Redis untuk Ujian

Pilih satu. Gunakan **Redis pembangunan anda sendiri**, jangan Redis produksi atau Redis yang dikongsi:
ujian mencipta dan memadam kunci.

```bash
# A. Docker (Linux, macOS, Windows) — dipadam bila dihentikan
docker run --rm -d --name redis-makmal -p 127.0.0.1:6379:6379 redis:8
docker stop redis-makmal                 # selesai

# B. Ubuntu / WSL dengan apt (Ubuntu 24.04 → Redis 7.0.15, cukup untuk makmal)
sudo apt install redis-server
sudo systemctl start redis-server        # dalam WSL tanpa systemd: sudo service redis-server start

# C. Bina daripada sumber, TANPA sudo (Linux / WSL; perlukan gcc dan make)
mkdir -p ~/redis-build && cd ~/redis-build
curl -fsSL -o redis-stable.tar.gz https://download.redis.io/redis-stable.tar.gz
tar xzf redis-stable.tar.gz && cd redis-stable && make -j"$(nproc)"
src/redis-server --port 6379 --bind 127.0.0.1 --save "" --appendonly no --daemonize yes
src/redis-cli -p 6379 shutdown nosave    # selesai

# D. macOS
brew install redis && brew services start redis
```

Sahkan, kemudian beritahu makmal alamatnya (lalai `redis://127.0.0.1:6379`):

```bash
redis-cli ping                                   # PONG
redis-cli info server | grep redis_version       # mesti 7.0 atau lebih
export REDIS_URL=redis://127.0.0.1:6379          # PowerShell: $env:REDIS_URL = "redis://127.0.0.1:6379"
```

Dalam WSL2, Redis yang terikat pada `127.0.0.1` di dalam WSL boleh dicapai dari Windows melalui
`127.0.0.1` (penerusan localhost lalai WSL2). Penulis bab ini menjalankan makmal dari Windows terhadap
Redis 8.12.2 yang dibina dengan pilihan C dalam WSL.

Ujian makmal tidak bertembung sesama sendiri atau dengan data lain: setiap ujian guna awalan unik
`ujian:<uuid>:` dan memadam kuncinya sendiri — tiada `FLUSHDB`.

## Cargo.toml

```toml
[dependencies]
redis = { version = "1", features = ["tokio-comp"] }
deadpool-redis = "0.23"
tokio = { version = "1", features = ["full"] }
serde = { version = "1", features = ["derive"] }
serde_json = "1"
thiserror = "2"
uuid = { version = "1", features = ["v4"] }
```

## Kod Permulaan

Simpan sebagai `src/main.rs`. Ia compile tanpa amaran; `cargo run` panik pada `todo!()` pertama.

```rust
//! Makmal: Lapisan Cache Pekerja — perlukan Redis sebenar.
//! Alamat dari pemboleh ubah REDIS_URL (lalai: redis://127.0.0.1:6379).

use deadpool_redis::{Config, Pool, Runtime};
use redis::AsyncCommands;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::sync::Mutex;
use std::sync::atomic::{AtomicU32, Ordering};

// ─── Data ─────────────────────────────────────────────────────

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Pekerja {
    pub id: u32,
    pub nama: String,
    pub gaji_sen: i64, // wang dalam sen (i64), bukan f64
}

/// "Pangkalan data" palsu yang mengira berapa kali ia dibaca.
pub struct PangkalanPalsu {
    data: Mutex<HashMap<u32, Pekerja>>,
    bacaan: AtomicU32,
}

impl PangkalanPalsu {
    pub fn baru(senarai: Vec<Pekerja>) -> Self {
        let data = senarai.into_iter().map(|p| (p.id, p)).collect();
        PangkalanPalsu { data: Mutex::new(data), bacaan: AtomicU32::new(0) }
    }
    pub fn cari(&self, id: u32) -> Option<Pekerja> {
        self.bacaan.fetch_add(1, Ordering::SeqCst);
        self.data.lock().unwrap().get(&id).cloned()
    }
    pub fn simpan(&self, p: Pekerja) {
        self.data.lock().unwrap().insert(p.id, p);
    }
    pub fn bacaan(&self) -> u32 {
        self.bacaan.load(Ordering::SeqCst)
    }
}

#[derive(Debug, PartialEq)]
pub enum Sumber {
    Cache,
    PangkalanData,
}

#[derive(Debug, PartialEq)]
pub struct Keputusan {
    pub dibenarkan: bool,
    pub kiraan: u64,
    pub reset_dalam: i64,
}

#[derive(Debug, PartialEq)]
pub enum Pindahan {
    Berjaya,
    BakiTidakCukup,
}

#[derive(Debug, thiserror::Error)]
pub enum RalatCache {
    #[error("Redis: {0}")]
    Redis(#[from] redis::RedisError),
    #[error("pool: {0}")]
    Pool(#[from] deadpool_redis::PoolError),
    #[error("JSON: {0}")]
    Json(#[from] serde_json::Error),
    #[error("pekerja {0} tidak dijumpai")]
    TidakDijumpai(u32),
}

// ─── Skrip Lua: semak baki + pindah, satu langkah atomik ─────────

const SKRIP_PINDAH: &str = r#"
-- TODO Tugasan 4: baca baki KEYS[1] (tiada = 0). Kurang daripada ARGV[1] → return 0.
-- Cukup → DECRBY KEYS[1], INCRBY KEYS[2], return 1.
return 0
"#;

// ─── Cache ────────────────────────────────────────────────────

pub struct Cache {
    pool: Pool,
    awalan: String, // semua kunci bermula dengan ini, contoh "makmal"
    ttl: u64,       // saat
}

impl Cache {
    pub fn baru(pool: Pool, awalan: &str, ttl: u64) -> Self {
        Cache { pool, awalan: awalan.to_string(), ttl }
    }

    pub fn kunci(&self, bahagian: &str) -> String {
        format!("{}:{}", self.awalan, bahagian)
    }

    /// Tugasan 1: cache-aside — cuba cache, kalau tiada baca DB dan simpan dengan TTL.
    pub async fn dapatkan(
        &self,
        db: &PangkalanPalsu,
        id: u32,
    ) -> Result<(Pekerja, Sumber), RalatCache> {
        // TODO Tugasan 1: cache-aside
        //   kunci = self.kunci("pekerja:{id}")
        //   GET → ada: nyahsiri JSON, pulang Sumber::Cache
        //   tiada: db.cari(id) (None → RalatCache::TidakDijumpai), SET EX self.ttl, pulang Sumber::PangkalanData
        let _ = (db, id, &self.pool, self.ttl);
        todo!()
    }

    /// Tugasan 2: tulis DB DAHULU, kemudian padam (bukan kemas kini) cache.
    pub async fn kemaskini(&self, db: &PangkalanPalsu, p: Pekerja) -> Result<(), RalatCache> {
        // TODO Tugasan 2: tulis DB DAHULU (db.simpan), kemudian DEL kunci cache
        let _ = (db, p);
        todo!()
    }

    /// Tugasan 3: had kadar tetingkap tetap. INCR dan EXPIRE NX dalam SATU MULTI/EXEC,
    /// jadi kunci tidak pernah wujud tanpa TTL.
    pub async fn had_kadar(
        &self,
        pengecam: &str,
        had: u64,
        tetingkap: i64,
    ) -> Result<Keputusan, RalatCache> {
        // TODO Tugasan 3: satu MULTI/EXEC (redis::pipe().atomic()):
        //   INCR kunci, EXPIRE kunci tetingkap NX (.ignore()), TTL kunci
        //   kunci = self.kunci("had:{pengecam}")
        let _ = (pengecam, had, tetingkap);
        todo!()
    }

    /// Tugasan 4: pindah baki (dalam sen) secara atomik dengan skrip Lua.
    pub async fn pindah(&self, dari: &str, ke: &str, jumlah_sen: i64) -> Result<Pindahan, RalatCache> {
        // TODO Tugasan 4: lengkapkan SKRIP_PINDAH, kemudian panggil dengan redis::Script:
        //   KEYS[1] = self.kunci("baki:{dari}"), KEYS[2] = self.kunci("baki:{ke}"), ARGV[1] = jumlah_sen
        //   1 → Pindahan::Berjaya, 0 → Pindahan::BakiTidakCukup
        let _ = (SKRIP_PINDAH, dari, ke, jumlah_sen);
        todo!()
    }

    /// Tugasan 5: kira kunci yang sepadan dengan corak guna SCAN (bukan KEYS).
    /// SCAN boleh memulangkan kunci yang sama lebih sekali, jadi kumpul dalam HashSet.
    pub async fn kira_kunci(&self, corak: &str) -> Result<usize, RalatCache> {
        // TODO Tugasan 5: conn.scan_match(self.kunci(corak)), iter.next_item(),
        //   kumpul dalam std::collections::HashSet (SCAN boleh ulang kunci), pulang bilangan
        let _ = corak;
        todo!()
    }

    /// Diberi: padam semua kunci di bawah awalan ini (untuk mula bersih).
    pub async fn kosongkan(&self) -> Result<(), RalatCache> {
        let mut conn = self.pool.get().await?;
        let kunci: Vec<String> = {
            let mut iter: redis::AsyncIter<String> = conn.scan_match(self.kunci("*")).await?;
            let mut v = Vec::new();
            while let Some(k) = iter.next_item().await {
                v.push(k?);
            }
            v
        };
        if !kunci.is_empty() {
            let _: () = conn.del(&kunci).await?;
        }
        Ok(())
    }

    pub async fn ttl(&self, bahagian: &str) -> Result<i64, RalatCache> {
        let mut conn = self.pool.get().await?;
        Ok(conn.ttl(self.kunci(bahagian)).await?)
    }

    pub async fn set_baki(&self, nama: &str, sen: i64) -> Result<(), RalatCache> {
        let mut conn = self.pool.get().await?;
        let _: () = conn.set(self.kunci(&format!("baki:{nama}")), sen).await?;
        Ok(())
    }

    pub async fn baki(&self, nama: &str) -> Result<i64, RalatCache> {
        let mut conn = self.pool.get().await?;
        let sen: Option<i64> = conn.get(self.kunci(&format!("baki:{nama}"))).await?;
        Ok(sen.unwrap_or(0))
    }
}

// ─── Bantuan ──────────────────────────────────────────────────

pub fn buat_pool() -> Pool {
    let url = std::env::var("REDIS_URL").unwrap_or_else(|_| "redis://127.0.0.1:6379".into());
    Config::from_url(url)
        .create_pool(Some(Runtime::Tokio1))
        .expect("URL Redis tidak sah")
}

fn rm(sen: i64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

fn data_awal() -> Vec<Pekerja> {
    vec![
        Pekerja { id: 1, nama: "Ali Ahmad".into(), gaji_sen: 450_000 },
        Pekerja { id: 2, nama: "Siti Hawa".into(), gaji_sen: 380_000 },
    ]
}

// ─── Demo ─────────────────────────────────────────────────────

#[tokio::main]
async fn main() -> Result<(), RalatCache> {
    let cache = Cache::baru(buat_pool(), "makmal", 300);
    cache.kosongkan().await?;
    let db = PangkalanPalsu::baru(data_awal());

    let (p, s) = cache.dapatkan(&db, 1).await?;
    println!("1. dapatkan(1) → {} dari {:?} (bacaan DB: {})", p.nama, s, db.bacaan());
    let (p, s) = cache.dapatkan(&db, 1).await?;
    println!("2. dapatkan(1) → {} dari {:?} (bacaan DB: {})", p.nama, s, db.bacaan());
    println!("   TTL kunci cache: {} s", cache.ttl("pekerja:1").await?);

    cache.kemaskini(&db, Pekerja { gaji_sen: 480_000, ..p }).await?;
    let (p, s) = cache.dapatkan(&db, 1).await?;
    println!("3. selepas kemaskini → gaji {} dari {:?} (bacaan DB: {})", rm(p.gaji_sen), s, db.bacaan());

    match cache.dapatkan(&db, 99).await {
        Ok(_) => println!("4. dapatkan(99) → ada?!"),
        Err(e) => println!("4. dapatkan(99) → ralat: {e}"),
    }

    let mut tanda = Vec::new();
    let mut reset = 0;
    for _ in 0..5 {
        let k = cache.had_kadar("10.0.0.7", 3, 60).await?;
        tanda.push(if k.dibenarkan { "✔" } else { "✘" });
        reset = k.reset_dalam;
    }
    println!("5. had 3 per 60 s, 5 permintaan → {} (reset dalam {} s)", tanda.join(" "), reset);

    cache.set_baki("ali", 50_000).await?;
    cache.set_baki("siti", 10_000).await?;
    let r = cache.pindah("ali", "siti", 20_000).await?;
    println!("6. pindah {} ali → siti: {:?}; ali {}, siti {}",
        rm(20_000), r, rm(cache.baki("ali").await?), rm(cache.baki("siti").await?));
    let r = cache.pindah("ali", "siti", 99_900).await?;
    println!("7. pindah {} ali → siti: {:?}; ali {}, siti {}",
        rm(99_900), r, rm(cache.baki("ali").await?), rm(cache.baki("siti").await?));

    println!("8. SCAN makmal:pekerja:* → {} kunci", cache.kira_kunci("pekerja:*").await?);

    cache.kosongkan().await?;
    Ok(())
}

// ─── Ujian (perlukan Redis; setiap ujian guna awalan unik) ─────

#[cfg(test)]
mod ujian {
    use super::*;

    /// Awalan unik setiap ujian, dan gagal dengan mesej jelas kalau Redis tiada.
    async fn cache_ujian() -> Cache {
        let pool = buat_pool();
        if let Err(e) = pool.get().await {
            panic!("Redis tidak dapat dicapai ({e}). Jalankan Redis dahulu, atau tetapkan REDIS_URL.");
        }
        let awalan = format!("ujian:{}", uuid::Uuid::new_v4());
        Cache::baru(pool, &awalan, 300)
    }

    #[tokio::test]
    async fn cache_hit_tidak_baca_db() {
        let cache = cache_ujian().await;
        let db = PangkalanPalsu::baru(data_awal());
        assert_eq!(cache.dapatkan(&db, 2).await.unwrap().1, Sumber::PangkalanData);
        assert_eq!(cache.dapatkan(&db, 2).await.unwrap().1, Sumber::Cache);
        assert_eq!(db.bacaan(), 1);
        assert!(cache.ttl("pekerja:2").await.unwrap() > 0);
        cache.kosongkan().await.unwrap();
    }

    #[tokio::test]
    async fn kemaskini_membatalkan_cache() {
        let cache = cache_ujian().await;
        let db = PangkalanPalsu::baru(data_awal());
        let (p, _) = cache.dapatkan(&db, 1).await.unwrap();
        cache.kemaskini(&db, Pekerja { gaji_sen: 1, ..p }).await.unwrap();
        let (baru, sumber) = cache.dapatkan(&db, 1).await.unwrap();
        assert_eq!((baru.gaji_sen, sumber), (1, Sumber::PangkalanData));
        cache.kosongkan().await.unwrap();
    }

    #[tokio::test]
    async fn had_kadar_sentiasa_ada_ttl() {
        let cache = cache_ujian().await;
        for i in 1..=4 {
            let k = cache.had_kadar("ip", 3, 60).await.unwrap();
            assert_eq!(k.dibenarkan, i <= 3);
            assert!(k.reset_dalam > 0 && k.reset_dalam <= 60, "TTL hilang: {}", k.reset_dalam);
        }
        cache.kosongkan().await.unwrap();
    }

    #[tokio::test]
    async fn pindah_tidak_cukup_tidak_mengubah_baki() {
        let cache = cache_ujian().await;
        cache.set_baki("a", 100).await.unwrap();
        assert_eq!(cache.pindah("a", "b", 101).await.unwrap(), Pindahan::BakiTidakCukup);
        assert_eq!((cache.baki("a").await.unwrap(), cache.baki("b").await.unwrap()), (100, 0));
        assert_eq!(cache.pindah("a", "b", 100).await.unwrap(), Pindahan::Berjaya);
        assert_eq!((cache.baki("a").await.unwrap(), cache.baki("b").await.unwrap()), (0, 100));
        cache.kosongkan().await.unwrap();
    }
}
```

## Tugasan

1. **`dapatkan` — cache-aside.** Cuba `GET`; kalau ada, nyahsiri JSON dan pulang `Sumber::Cache`. Kalau
   tiada, baca `db.cari(id)` (`None` → `RalatCache::TidakDijumpai`), simpan JSON dengan `SET … EX self.ttl`,
   pulang `Sumber::PangkalanData`.
2. **`kemaskini` — pembatalan.** Tulis DB **dahulu**, kemudian `DEL` kunci cache.
3. **`had_kadar` — tetingkap tetap tanpa TTL hilang.** Satu `MULTI/EXEC`: `INCR`, `EXPIRE … NX`
   (abaikan hasilnya), `TTL`. Dibenarkan jika `kiraan <= had`.
4. **`pindah` — atomik dengan Lua.** Lengkapkan `SKRIP_PINDAH` (baki tiada = 0; tidak cukup → `0` tanpa
   menulis; cukup → `DECRBY` + `INCRBY`, `1`), kemudian panggil dengan `redis::Script`.
5. **`kira_kunci` — SCAN, bukan KEYS.** `scan_match` + `next_item()`, kumpul dalam `HashSet`.

**Output yang dijangka** (`cargo run` dengan Redis berjalan):

```text
1. dapatkan(1) → Ali Ahmad dari PangkalanData (bacaan DB: 1)
2. dapatkan(1) → Ali Ahmad dari Cache (bacaan DB: 1)
   TTL kunci cache: 300 s
3. selepas kemaskini → gaji RM4800.00 dari PangkalanData (bacaan DB: 2)
4. dapatkan(99) → ralat: pekerja 99 tidak dijumpai
5. had 3 per 60 s, 5 permintaan → ✔ ✔ ✔ ✘ ✘ (reset dalam 60 s)
6. pindah RM200.00 ali → siti: Berjaya; ali RM300.00, siti RM300.00
7. pindah RM999.00 ali → siti: BakiTidakCukup; ali RM300.00, siti RM300.00
8. SCAN makmal:pekerja:* → 1 kunci
```

`TTL` dan `reset dalam` boleh menjadi `299` / `59` pada mesin yang perlahan.

<details>
<summary>💡 Petunjuk 1 — jenis untuk <code>GET</code> cache</summary>

`let simpanan: Option<String> = conn.get(&kunci).await?;` — `Option` kerana kunci mungkin tiada. Ralat
JSON dan Redis naik melalui `?` kerana `RalatCache` ada `#[from]` untuk kedua-duanya.
</details>

<details>
<summary>💡 Petunjuk 2 — arahan tanpa kaedah khas dalam pipeline</summary>

`redis::pipe().atomic().incr(&kunci, 1).cmd("EXPIRE").arg(&kunci).arg(tetingkap).arg("NX").ignore().ttl(&kunci)`
— `.cmd(..)` memulakan arahan baru, `.arg(..)` menambah argumen kepada arahan **terakhir**, dan
`.ignore()` membuang jawapan `EXPIRE`, jadi tuple hasilnya `(u64, i64)`.
</details>

<details>
<summary>💡 Petunjuk 3 — Lua</summary>

`redis.call('GET', KEYS[1])` memulangkan `false` bila kunci tiada, jadi `tonumber(redis.call('GET', KEYS[1]) or '0')`.
Dalam Redis Cluster, semua `KEYS` dalam satu skrip mesti dalam slot yang sama (guna hash tag seperti
`{baki}:ali`); pada pelayan tunggal ini tidak menjadi isu.
</details>

<details>
<summary>✅ Penyelesaian — lima bahagian</summary>

```rust,ignore
    /// Tugasan 1: cache-aside — cuba cache, kalau tiada baca DB dan simpan dengan TTL.
    pub async fn dapatkan(
        &self,
        db: &PangkalanPalsu,
        id: u32,
    ) -> Result<(Pekerja, Sumber), RalatCache> {
        let mut conn = self.pool.get().await?;
        let kunci = self.kunci(&format!("pekerja:{id}"));

        let simpanan: Option<String> = conn.get(&kunci).await?;
        if let Some(json) = simpanan {
            return Ok((serde_json::from_str(&json)?, Sumber::Cache));
        }

        let pekerja = db.cari(id).ok_or(RalatCache::TidakDijumpai(id))?;
        let _: () = conn.set_ex(&kunci, serde_json::to_string(&pekerja)?, self.ttl).await?;
        Ok((pekerja, Sumber::PangkalanData))
    }

    /// Tugasan 2: tulis DB DAHULU, kemudian padam (bukan kemas kini) cache.
    pub async fn kemaskini(&self, db: &PangkalanPalsu, p: Pekerja) -> Result<(), RalatCache> {
        let mut conn = self.pool.get().await?;
        let kunci = self.kunci(&format!("pekerja:{}", p.id));
        db.simpan(p);
        let _: () = conn.del(&kunci).await?;
        Ok(())
    }

    /// Tugasan 3: had kadar tetingkap tetap. INCR dan EXPIRE NX dalam SATU MULTI/EXEC,
    /// jadi kunci tidak pernah wujud tanpa TTL.
    pub async fn had_kadar(
        &self,
        pengecam: &str,
        had: u64,
        tetingkap: i64,
    ) -> Result<Keputusan, RalatCache> {
        let mut conn = self.pool.get().await?;
        let kunci = self.kunci(&format!("had:{pengecam}"));

        let (kiraan, reset_dalam): (u64, i64) = redis::pipe()
            .atomic()
            .incr(&kunci, 1)
            .cmd("EXPIRE").arg(&kunci).arg(tetingkap).arg("NX").ignore()
            .ttl(&kunci)
            .query_async(&mut conn)
            .await?;

        Ok(Keputusan { dibenarkan: kiraan <= had, kiraan, reset_dalam })
    }
```

```rust,ignore
const SKRIP_PINDAH: &str = r#"
local baki = tonumber(redis.call('GET', KEYS[1]) or '0')
local jumlah = tonumber(ARGV[1])
if baki < jumlah then
  return 0
end
redis.call('DECRBY', KEYS[1], jumlah)
redis.call('INCRBY', KEYS[2], jumlah)
return 1
"#;

    /// Tugasan 4: pindah baki (dalam sen) secara atomik dengan skrip Lua.
    pub async fn pindah(&self, dari: &str, ke: &str, jumlah_sen: i64) -> Result<Pindahan, RalatCache> {
        let mut conn = self.pool.get().await?;
        let berjaya: i64 = redis::Script::new(SKRIP_PINDAH)
            .key(self.kunci(&format!("baki:{dari}")))
            .key(self.kunci(&format!("baki:{ke}")))
            .arg(jumlah_sen)
            .invoke_async(&mut conn)
            .await?;
        Ok(if berjaya == 1 { Pindahan::Berjaya } else { Pindahan::BakiTidakCukup })
    }

    /// Tugasan 5: kira kunci yang sepadan dengan corak guna SCAN (bukan KEYS).
    /// SCAN boleh memulangkan kunci yang sama lebih sekali, jadi kumpul dalam HashSet.
    pub async fn kira_kunci(&self, corak: &str) -> Result<usize, RalatCache> {
        let mut conn = self.pool.get().await?;
        let mut iter: redis::AsyncIter<String> = conn.scan_match(self.kunci(corak)).await?;
        let mut unik = std::collections::HashSet::new();
        while let Some(kunci) = iter.next_item().await {
            unik.insert(kunci?);
        }
        Ok(unik.len())
    }
```

Ujian (dalam fail yang sama; perlukan Redis):

```rust,ignore
#[cfg(test)]
mod ujian {
    use super::*;

    /// Awalan unik setiap ujian, dan gagal dengan mesej jelas kalau Redis tiada.
    async fn cache_ujian() -> Cache {
        let pool = buat_pool();
        if let Err(e) = pool.get().await {
            panic!("Redis tidak dapat dicapai ({e}). Jalankan Redis dahulu, atau tetapkan REDIS_URL.");
        }
        let awalan = format!("ujian:{}", uuid::Uuid::new_v4());
        Cache::baru(pool, &awalan, 300)
    }

    #[tokio::test]
    async fn cache_hit_tidak_baca_db() {
        let cache = cache_ujian().await;
        let db = PangkalanPalsu::baru(data_awal());
        assert_eq!(cache.dapatkan(&db, 2).await.unwrap().1, Sumber::PangkalanData);
        assert_eq!(cache.dapatkan(&db, 2).await.unwrap().1, Sumber::Cache);
        assert_eq!(db.bacaan(), 1);
        assert!(cache.ttl("pekerja:2").await.unwrap() > 0);
        cache.kosongkan().await.unwrap();
    }

    #[tokio::test]
    async fn kemaskini_membatalkan_cache() {
        let cache = cache_ujian().await;
        let db = PangkalanPalsu::baru(data_awal());
        let (p, _) = cache.dapatkan(&db, 1).await.unwrap();
        cache.kemaskini(&db, Pekerja { gaji_sen: 1, ..p }).await.unwrap();
        let (baru, sumber) = cache.dapatkan(&db, 1).await.unwrap();
        assert_eq!((baru.gaji_sen, sumber), (1, Sumber::PangkalanData));
        cache.kosongkan().await.unwrap();
    }

    #[tokio::test]
    async fn had_kadar_sentiasa_ada_ttl() {
        let cache = cache_ujian().await;
        for i in 1..=4 {
            let k = cache.had_kadar("ip", 3, 60).await.unwrap();
            assert_eq!(k.dibenarkan, i <= 3);
            assert!(k.reset_dalam > 0 && k.reset_dalam <= 60, "TTL hilang: {}", k.reset_dalam);
        }
        cache.kosongkan().await.unwrap();
    }

    #[tokio::test]
    async fn pindah_tidak_cukup_tidak_mengubah_baki() {
        let cache = cache_ujian().await;
        cache.set_baki("a", 100).await.unwrap();
        assert_eq!(cache.pindah("a", "b", 101).await.unwrap(), Pindahan::BakiTidakCukup);
        assert_eq!((cache.baki("a").await.unwrap(), cache.baki("b").await.unwrap()), (100, 0));
        assert_eq!(cache.pindah("a", "b", 100).await.unwrap(), Pindahan::Berjaya);
        assert_eq!((cache.baki("a").await.unwrap(), cache.baki("b").await.unwrap()), (0, 100));
        cache.kosongkan().await.unwrap();
    }
}
```

`cargo test` → `4 passed`.

**Kenapa begini:**

- `DEL` selepas tulis DB, bukan `SET`: tiada perlumbaan antara dua penulis yang meninggalkan nilai lama.
- `EXPIRE … NX` dalam MULTI yang sama dengan `INCR`: kunci tidak pernah wujud tanpa TTL, dan TTL
  tidak dilanjutkan oleh setiap permintaan (`NX` = hanya jika belum ada TTL).
- Lua untuk "semak baki, kemudian tulis": MULTI tidak boleh membuat keputusan berdasarkan nilai yang
  dibacanya, dan `redis::transaction` perlukan sambungan eksklusif untuk WATCH.
- `HashSet` dalam `SCAN`: SCAN menjamin setiap kunci yang wujud sepanjang imbasan dipulangkan **sekurang-kurangnya**
  sekali, bukan tepat sekali.
- Wang dalam sen (`i64`): `DECRBY`/`INCRBY` integer tepat; `f64` tidak.
</details>

## 🏆 Cabaran

1. **Rempuhan cache.** Dalam `dapatkan`, bila MISS, ambil `SET kunci-kerja NX EX 5`; hanya pemenang
   membaca DB, yang lain tunggu sebentar dan cuba cache semula. Uji dengan 50 task serentak: `db.bacaan()`
   mesti 1.
2. **Kunci teragih yang selamat.** `ambil_kunci(nama, saat)` dengan `SET lock:nama <token> NX EX 30` dan
   `lepas(nama, token)` dengan Lua yang hanya `DEL` jika token sepadan. Kenapa `DEL` terus tidak selamat?
3. **Tetingkap gelongsor.** Had kadar dengan sorted set: `ZADD` masa permintaan, `ZREMRANGEBYSCORE`
   yang lama, `ZCARD` — semuanya dalam Lua.
4. **Leaderboard.** Top 10 dengan `ZRANGE … REV WITHSCORES` dan kedudukan pengguna dengan `ZREVRANK`.
5. **Axum.** Bungkus `Cache` dalam `AppState` dan dedahkan `GET /pekerja/{id}`; pulangkan header
   `X-Cache: HIT|MISS`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Dengan `ambil_kunci` dan `lepas` daripada jawapan 2. Dalam `impl Cache`, ganti `dapatkan` dan tambah dua kaedah:

```rust,ignore
    pub async fn dapatkan(&self, db: &PangkalanPalsu, id: u32) -> Result<(Pekerja, Sumber), RalatCache> {
        let kunci = self.kunci(&format!("pekerja:{id}"));
        let kerja = format!("isi:{id}");
        loop {
            if let Some(p) = self.baca(&kunci).await? {
                return Ok((p, Sumber::Cache));
            }
            let Some(token) = self.ambil_kunci(&kerja, 5).await? else {
                tokio::time::sleep(std::time::Duration::from_millis(20)).await;
                continue; // orang lain sedang mengisi: cuba cache semula
            };
            let hasil = self.isi(db, id, &kunci).await; // tanpa `?`: kunci mesti dilepaskan dahulu
            self.lepas(&kerja, &token).await?;
            return hasil;
        }
    }

    /// Hanya pemenang kunci memanggil ini.
    async fn isi(&self, db: &PangkalanPalsu, id: u32, kunci: &str) -> Result<(Pekerja, Sumber), RalatCache> {
        if let Some(p) = self.baca(kunci).await? {
            return Ok((p, Sumber::Cache)); // pemenang sebelum kita sudah mengisinya
        }
        tokio::time::sleep(std::time::Duration::from_millis(50)).await; // meniru DB sebenar
        let pekerja = db.cari(id).ok_or(RalatCache::TidakDijumpai(id))?;
        let mut conn = self.pool.get().await?;
        let _: () = conn.set_ex(kunci, serde_json::to_string(&pekerja)?, self.ttl).await?;
        Ok((pekerja, Sumber::PangkalanData))
    }

    async fn baca(&self, kunci: &str) -> Result<Option<Pekerja>, RalatCache> {
        let mut conn = self.pool.get().await?;
        let json: Option<String> = conn.get(kunci).await?;
        Ok(json.map(|j| serde_json::from_str(&j)).transpose()?)
    }
```

```rust,ignore
    #[tokio::test(flavor = "multi_thread")]
    async fn lima_puluh_serentak_satu_bacaan() {
        use std::sync::Arc;
        let cache = Arc::new(cache_ujian().await);
        let db = Arc::new(PangkalanPalsu::baru(data_awal()));
        let tugas: Vec<_> = (0..50)
            .map(|_| {
                let (c, d) = (cache.clone(), db.clone());
                tokio::spawn(async move { c.dapatkan(&d, 1).await.unwrap() })
            })
            .collect();
        for t in tugas {
            assert_eq!(t.await.unwrap().0.id, 1);
        }
        assert_eq!(db.bacaan(), 1);
        cache.kosongkan().await.unwrap();
    }
```

Baris 50 ms itu penting. `PangkalanPalsu` menjawab serta-merta, jadi ujian ini lulus walaupun dengan `dapatkan` yang asal: task pertama sudah mengisi cache sebelum yang lain sempat menyambung. Letakkan baris yang sama sebelum `db.cari` dalam versi asal, dan ujian itu gagal: 35 hingga 50 bacaan di komputer kami.

**Bacaan cache kedua, di dalam `isi`, bukan berlebihan.** Satu task boleh melihat MISS, tertidur sebentar, kemudian memenangi kunci **selepas** pemenang pertama selesai dan melepaskannya. Tanpa semakan itu, ia membaca DB sekali lagi: ujian ini gagal dalam kira-kira 10 daripada 60 larian. Ujian yang lulus sekali tidak membuktikan perlumbaan tiada, jadi ulang ia berpuluh-puluh kali.

`EX 5` ialah jaring keselamatan: jika pemenang mati di tengah jalan, yang lain menunggu paling lama lima saat.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
const SKRIP_LEPAS: &str = r#"
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"#;
```

```rust,ignore
    // dalam impl Cache
    /// `Some(token)` jika kunci diperoleh, `None` jika orang lain memegangnya.
    pub async fn ambil_kunci(&self, nama: &str, saat: u64) -> Result<Option<String>, RalatCache> {
        let token = uuid::Uuid::new_v4().to_string();
        let mut conn = self.pool.get().await?;
        let dapat: Option<String> = redis::cmd("SET")
            .arg(self.kunci(&format!("lock:{nama}")))
            .arg(&token)
            .arg("NX").arg("EX").arg(saat)
            .query_async(&mut conn)
            .await?;
        Ok(dapat.map(|_| token))
    }

    /// `false` jika kunci itu bukan milik kita lagi.
    pub async fn lepas(&self, nama: &str, token: &str) -> Result<bool, RalatCache> {
        let mut conn = self.pool.get().await?;
        let dipadam: i64 = redis::Script::new(SKRIP_LEPAS)
            .key(self.kunci(&format!("lock:{nama}")))
            .arg(token)
            .invoke_async(&mut conn)
            .await?;
        Ok(dipadam == 1)
    }
```

`DEL` terus tidak selamat kerana kunci boleh tamat semasa anda masih bekerja:

```text
saat  0  A ambil kunci (EX 30)
saat 30  kerja A belum siap; kunci tamat
saat 31  B ambil kunci
saat 35  A siap, DEL            → kunci B yang dipadam
saat 36  C ambil kunci          → B dan C bekerja serentak
```

`GET` kemudian `DEL` dari Rust pun tidak cukup: kunci boleh tamat **di antara** kedua-duanya. Skrip Lua menjalankan kedua-duanya sebagai satu langkah. Mulai Redis 8.4, `DELEX kunci IFEQ token` membuat perkara yang sama tanpa skrip.

Token tidak menyelesaikan semuanya. Pada saat 31 hingga 35, A dan B masih bekerja serentak. Gunakan kunci ini untuk **mengelakkan kerja berganda**. Jika kerja berganda merosakkan data, seperti dua bayaran, penjaganya mesti berada dalam pangkalan data: `UNIQUE` atau transaksi.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
const SKRIP_GELONGSOR: &str = r#"
local t = redis.call('TIME')
local kini = t[1] * 1000000 + t[2]                    -- mikrosaat, jam Redis
local mula = kini - tonumber(ARGV[1]) * 1000000
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', mula)
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then
  return 0
end
redis.call('ZADD', KEYS[1], kini, ARGV[3])
redis.call('EXPIRE', KEYS[1], ARGV[1])
return 1
"#;
```

```rust,ignore
    pub async fn had_gelongsor(&self, pengecam: &str, had: u64, saat: u64) -> Result<bool, RalatCache> {
        let mut conn = self.pool.get().await?;
        let ok: i64 = redis::Script::new(SKRIP_GELONGSOR)
            .key(self.kunci(&format!("gelongsor:{pengecam}")))
            .arg(saat)
            .arg(had)
            .arg(uuid::Uuid::new_v4().to_string()) // ahli mesti unik
            .invoke_async(&mut conn)
            .await?;
        Ok(ok == 1)
    }
```

Had 3 sesaat, satu permintaan pada 0 s dan dua pada 0.7 s, kemudian tiga lagi pada 1.1 s:

```text
tetingkap tetap    : ✔   ✔ ✔   ✔ ✔ ✔      (5 dalam 0.4 s)
tetingkap gelongsor: ✔   ✔ ✔   ✔ ✘ ✘
```

- Dengan masa sebagai ahli, dua permintaan pada mikrosaat yang sama menjadi **satu** ahli, dan had itu bocor. Sebab itu ada UUID.
- Permintaan yang ditolak tidak direkodkan. Klien yang terus mencuba masih mendapat gilirannya. Jika anda mahu menghukum klien begitu, letakkan `ZADD` sebelum semakan.
- Setiap permintaan yang dibenarkan disimpan. Had 10,000 seminit bermaksud 10,000 ahli bagi setiap klien. Untuk had yang besar, [token bucket](#pattern-3-rate-limiting) hanya menyimpan dua nombor.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
    pub async fn tambah_mata(&self, nama: &str, mata: i64) -> Result<(), RalatCache> {
        let mut conn = self.pool.get().await?;
        let _: () = conn.zincr(self.kunci("mata"), nama, mata).await?;
        Ok(())
    }

    pub async fn sepuluh_teratas(&self) -> Result<Vec<(String, i64)>, RalatCache> {
        let mut conn = self.pool.get().await?;
        Ok(redis::cmd("ZRANGE")
            .arg(self.kunci("mata")).arg(0).arg(9)
            .arg("REV").arg("WITHSCORES")
            .query_async(&mut conn)
            .await?)
    }

    /// 1 = tempat pertama. `None` jika nama itu tiada dalam senarai.
    pub async fn kedudukan(&self, nama: &str) -> Result<Option<u64>, RalatCache> {
        let mut conn = self.pool.get().await?;
        let k: Option<u64> = conn.zrevrank(self.kunci("mata"), nama).await?;
        Ok(k.map(|k| k + 1))
    }
```

- `ZREVRANK` bermula daripada 0, dan memberi *nil* bagi nama yang tiada. Tanpa `Option`, nama yang tiada menjadi ralat jenis.
- Mata yang sama disusun mengikut nama, dan `REV` membalikkan susunan itu juga: dengan 50 mata setiap seorang, `siti` berada di atas `ali`, dan kedudukan mereka 1 dan 2.
- Untuk kedudukan yang dikongsi, kira berapa orang yang **lebih tinggi**: `ZCOUNT mata (50 +inf`, tambah satu. Kedua-duanya mendapat tempat 1.
- Skor ialah `f64`. Integer tepat sehingga 2⁵³, jadi mata selamat, tetapi jangan simpan wang yang besar di sini.

`ZREVRANK` ialah O(log N). Itulah sebabnya sorted set sesuai: mencari kedudukan seorang daripada sejuta pemain dalam SQL bermaksud mengira semua orang di atasnya.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
use axum::{Json, Router, extract::{Path, State}, http::StatusCode, response::{IntoResponse, Response}, routing::get};
use std::sync::Arc;

#[derive(Clone)]
struct AppState {
    cache: Arc<Cache>,
    db: Arc<PangkalanPalsu>,
}

impl IntoResponse for RalatCache {
    fn into_response(self) -> Response {
        if let RalatCache::TidakDijumpai(_) = self {
            return (StatusCode::NOT_FOUND, self.to_string()).into_response();
        }
        eprintln!("cache: {self}"); // butiran ke log sahaja
        (StatusCode::SERVICE_UNAVAILABLE, "Perkhidmatan sementara tidak tersedia").into_response()
    }
}

async fn satu_pekerja(State(s): State<AppState>, Path(id): Path<u32>) -> Result<impl IntoResponse, RalatCache> {
    let (pekerja, sumber) = s.cache.dapatkan(&s.db, id).await?;
    let x_cache = match sumber {
        Sumber::Cache => "HIT",
        Sumber::PangkalanData => "MISS",
    };
    Ok(([("x-cache", x_cache)], Json(pekerja)))
}

fn app(state: AppState) -> Router {
    Router::new().route("/pekerja/{id}", get(satu_pekerja)).with_state(state)
}
```

Dalam `main`: `axum::serve(listener, app(AppState { cache: Arc::new(cache), db: Arc::new(db) }))`.

```text
GET /pekerja/1   → 200, x-cache: MISS
GET /pekerja/1   → 200, x-cache: HIT
GET /pekerja/99  → 404
Redis berhenti   → 503
```

`Arc` diperlukan kerana Axum meng-`clone` state bagi setiap permintaan, dan `PangkalanPalsu` tidak boleh di-`clone`. `Pool` sendiri sudah berkongsi sambungannya.

Baris terakhir itu patut mengganggu anda: DB masih hidup, tetapi laman mati kerana **cache** mati. Cache ialah pecutan, bukan keperluan. Dalam `dapatkan`, anggap ralat Redis sebagai MISS, log ia, dan baca DB. Pastikan DB mampu menanggung semua trafik itu dahulu.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Selepas mengemas kini gaji dalam DB, apa yang patut dibuat pada cache?

- A) `SET` nilai baru  B) `DEL` kunci cache  C) Biarkan, TTL akan uruskan  D) `FLUSHALL`

<details><summary>Jawapan</summary>

**B.** Bacaan seterusnya MISS dan mengambil nilai terkini. A boleh meninggalkan nilai lebih lama bila dua
penulis berlumba; C memaparkan data lapuk sehingga TTL tamat; D membuang cache semua orang.
</details>

**2. Ramal.** `SET baki 500`, `RPUSH senarai x`, kemudian `MULTI; DECRBY baki 100; INCRBY senarai 100; INCR baki; EXEC`.
Berapa `baki`?

<details><summary>Jawapan</summary>

**401.** MULTI/EXEC tiada rollback: `INCRBY` pada LIST gagal (WRONGTYPE), tetapi `DECRBY` dan `INCR` tetap
dilaksanakan (Bahagian 8).
</details>

**3. Cari bug.** Kenapa fungsi ini kadang-kadang tidak pernah pulang?

```rust,ignore
let _: () = redis::transaction(&mut conn, &["baki:ali"], |conn, pipe| {
    let baki: i64 = conn.get("baki:ali").unwrap_or(0);
    if baki < 100 {
        return Ok(None);
    }
    pipe.decr("baki:ali", 100).ignore().query(conn)
})?;
```

<details><summary>Jawapan</summary>

`Ok(None)` bermaksud "EXEC dibatalkan, cuba lagi" — `redis::transaction` memanggil closure semula tanpa
had. Bila baki < 100, ia berpusing selama-lamanya. Pulangkan `Ok(Some(..))` dengan keputusan "tidak
cukup". `unwrap_or(0)` pula menukar ralat Redis kepada baki 0.
</details>

**4. Ramal.** `SET token abc EX 3600`, kemudian `SET token xyz`. Apa `TTL token`?

<details><summary>Jawapan</summary>

**-1.** `SET` tanpa pilihan membuang TTL. Guna `SET token xyz KEEPTTL` atau `EX` sekali lagi.
</details>

**5. Terangkan.** Kenapa `KEYS *` berbahaya dalam produksi, dan apa ganti?

<details><summary>Jawapan</summary>

Redis melaksanakan arahan satu per satu; `KEYS` memeriksa semua kunci dalam satu arahan, jadi semua klien
lain menunggu. `SCAN` dengan kursor memecahkan kerja kepada langkah kecil (dan boleh memulangkan kunci
berulang — guna `HashSet`).
</details>

**6. Senario.** Selepas deploy, notifikasi "sistem dimulakan" tidak pernah sampai, tetapi notifikasi
lain sampai. Kod: `tokio::spawn(langgan())` kemudian terus `publish(...)`. Kenapa?

<details><summary>Jawapan</summary>

Task pelanggan belum selesai `SUBSCRIBE` bila `PUBLISH` pertama dihantar; Pub/Sub tidak menyimpan
mesej, jadi ia hilang (`PUBLISH` pulang 0). `subscribe().await` dahulu dalam task utama, kemudian pindah
strim ke task (Bahagian 7). Untuk mesej yang mesti sampai, guna Streams.
</details>

---

# 📌 Intipati

- Setiap arahan Redis atomik; **gabungan** arahan tidak — guna satu arahan, MULTI/EXEC, atau Lua.
- MULTI/EXEC = tanpa selitan, **bukan** rollback. `redis::transaction` + `Ok(None)` = cuba lagi, bukan batal.
- Setiap kunci cache dan had kadar mesti ada TTL; `SET` biasa membuang TTL.
- Cache-aside: baca cache → MISS → DB → `SET … EX`; tulis DB → `DEL` cache. Cache bukan rekod rasmi.
- `let _: () =` untuk hasil yang diabaikan (E0277 pada `!`); jenis Redis disemak pada **runtime**.
- Pub/Sub tidak menyimpan mesej: `subscribe().await` sebelum `publish`; Streams untuk ketahanan.
- `SCAN`, bukan `KEYS`. Wang dalam sen `i64`.
- Pool untuk sambungan eksklusif (WATCH, BLPOP); `ConnectionManager` (Clone) untuk arahan biasa yang dikongsi.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Async/Await Asas](async.md) | `tokio::spawn`, `join!`, task |
| [Serde](serde.md) | JSON untuk nilai cache |
| [Session Management](session_management.md) | `tower-sessions` + Redis store |
| [Web Security](web_security.md) | Had kadar, IP di belakang proxy, brute force |
| [Axum Guide](axum_guide.md) | `State`, ralat sebagai respons |
| [Configuration Management](config_management.md) | `REDIS_URL` dan rahsia |
| [Drop & Lifecycle](drop_lifecycle.md) | Sambungan kembali ke pool bila `drop` |

---

*Redis + Rust: kaunter atomik, TTL di mana-mana, dan cache yang tahu ia hanya salinan.* 🦀
