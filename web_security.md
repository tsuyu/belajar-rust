# 🔒 Strategi Web Security dalam Rust — Panduan Lengkap

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Axum Guide](axum_guide.md)
>
> 🎯 **Anda akan boleh:**
> - hash kata laluan dengan Argon2id dan tetapkan polisi mengikut NIST SP 800-63B rev 4
> - tandatangan dan sahkan JWT dengan jsonwebtoken 12, dan faham batasnya
> - cegah IDOR, SQL injection, XSS dan CSRF (Fetch Metadata + Origin)
> - pasang had kadar yang betul di belakang proxy dan kunci akaun dengan tempoh
> - baca dan betulkan 5 ralat keselamatan yang paling biasa
>
> ➡️ **Seterusnya:** [Session Management](session_management.md) · 🔗 **Berkaitan:** [Axum Guide](axum_guide.md), [Redis Integration](redis_integration.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk keselamatan aplikasi web Rust: JWT, hash kata laluan dan
> polisi kata laluan, RBAC dan IDOR, validasi input, SQL injection, XSS, CSRF, had kadar dan
> header keselamatan. Sesi dan login berasaskan cookie ada dalam
> [Session Management](session_management.md); rahsia dalam config dalam
> [Configuration Management](config_management.md); proxy dan IP klien dalam
> [Deployment](deployment.md).
>
> Fakta polisi dalam bab ini disahkan daripada sumber asal (dibaca 2026-12-22): NIST SP 800-63B
> Revision 4, dan OWASP Cheat Sheets (Password Storage, CSRF Prevention, HTTP Headers). Bahagian
> kunci akaun disemak semula pada 2026-12-30 dengan NIST dan OWASP Authentication Cheat Sheet.

> 📌 **Versi:** Contoh web dalam bab ini guna **axum 0.8** (route `"/{id}"`). Masih guna axum 0.7? Lihat jadual perbezaan dalam [Axum Guide](axum_guide.md#hello-world-minimum).

---

## 🎬 Senario: Audit Keselamatan Portal Staf

Juruaudit keselamatan menyemak portal staf yang ditulis dalam Rust, dan melaporkan:

```text
1. Polisi kata laluan memaksa "huruf besar + digit + simbol", tetapi membenarkan "Pejabat@2026".
2. Selepas 5 percubaan gagal, akaun dikunci SELAMA-LAMANYA — penyerang boleh mengunci akaun pengarah.
3. Had kadar 5 permintaan seminit "untuk setiap IP" — tetapi di belakang reverse proxy,
   semua pengguna berkongsi IP proxy.
4. Borang "Pindah Peruntukan" boleh dihantar dari laman lain semasa pengguna log masuk.
5. Respons masih menghantar X-XSS-Protection: 1; mode=block.
```

Rust menjamin keselamatan **memori**: tiada buffer overflow atau use-after-free dalam kod safe.
Tetapi kelima-lima masalah di atas ialah masalah **logik** dan **konfigurasi**, dan Rust tidak
menghalangnya. Bab ini membetulkan setiap satu, dengan polisi daripada NIST dan OWASP dan dengan
kod yang diuji.

## 🤔 Fikir Dulu

1. Kata laluan mana lebih kuat: `Pejabat@2026` (12 aksara, ada simbol) atau
   `kuda biru makan rumput petang` (29 aksara, huruf kecil sahaja)?
2. Kenapa hash kata laluan sengaja dibuat **perlahan**, sedangkan biasanya kita mahu kod laju?
3. Kalau token JWT ditandatangani dengan rahsia, bolehkah pengguna **membaca** isinya?
4. `SameSite=Lax` sudah dipasang pada cookie sesi. Adakah CSRF sudah selesai?

## 🗺️ Visual: Pertahanan Berlapis

```text
Permintaan ──► [TLS + header keselamatan] ──► [had kadar] ──► [CSRF: Sec-Fetch-Site / Origin]
                    Bahagian 9                 Bahagian 8        Bahagian 7
           ──► [siapa? JWT / sesi] ──► [boleh? RBAC + pemilik rekod] ──► [input sah?]
                 Bahagian 1–2            Bahagian 3                      Bahagian 4
           ──► [SQL berparameter] ──► [output di-escape (Askama), CSP]
                 Bahagian 5             Bahagian 6

Setiap lapisan menganggap lapisan lain MUNGKIN gagal.
```

## 🏦 Analogi: Cawangan Bank

- **Pintu kaca dan papan tanda** (TLS, header): halangan pertama yang terlihat.
- **Pengawal di pintu** (had kadar): tidak menyemak siapa anda, cuma menghalang orang yang sama
  masuk 100 kali seminit.
- **Kaunter semak IC** (autentikasi): siapa anda?
- **Senarai tandatangan berkuasa** (RBAC, pemilik rekod): adakah anda boleh mengeluarkan wang
  **dari akaun ini**?
- **Borang standard** (validasi): borang yang tidak lengkap dipulangkan sebelum diproses.
- **Peti besi dengan kunci masa** (hash Argon2): walaupun pencuri masuk, membuka setiap peti
  mengambil masa yang sengaja lama.

---

## Kenapa Security dalam Rust Lebih Baik?

```text
Bahasa lain — punca kelemahan biasa:
  C/C++:  Buffer overflow, use-after-free, null pointer
  PHP:    SQL injection (tiada parameterized query enforcement)
  Java:   Deserialization attacks, XXE injection
  Node:   Prototype pollution, ReDoS

Rust — perlindungan terbina dalam (untuk kod SAFE; `unsafe` dan FFI boleh memintasnya):
  ✔ Buffer overflow → dihalang (semakan sempadan; panic, bukan baca memori lain)
  ✔ Use-after-free → dihalang (ownership)
  ✔ Null pointer → dihalang (Option<T> bukan null)
  ✔ Data race → dihalang (Send/Sync + borrow checker)
  ⚠ Integer overflow → panic dalam DEBUG, tetapi BERBALIK SENYAP dalam release
                       (lihat Asas Bahasa) — guna checked_* untuk wang dan kuota

TAPI:
  Rust tidak melindungi dari:
  ✗ Logic errors (autorization bypass, IDOR)
  ✗ SQL injection (kalau guna raw query)
  ✗ XSS (kalau tidak escape HTML)
  ✗ CSRF (perlu implement sendiri)
  ✗ Weak cryptography (salah pilih algorithm)
  → Kita perlu address semua ini!
```

---

## Peta Pembelajaran

```
Bahagian 1  → Authentication — JWT & Session
Bahagian 2  → Password Hashing yang Betul
Bahagian 3  → Authorization — RBAC
Bahagian 4  → Input Validation & Sanitization
Bahagian 5  → SQL Injection Prevention
Bahagian 6  → XSS Prevention
Bahagian 7  → CSRF Protection
Bahagian 8  → Rate Limiting & Brute Force
Bahagian 9  → Security Headers
🔬          → Di Bawah Tabir
🧪          → Dari Salah ke Betul: 5 ralat
🏗️          → Makmal: Log Masuk yang Selamat
```

---

# BAHAGIAN 1: Authentication — JWT & Session 🔐

## Cargo.toml untuk Security

```toml
[dependencies]
# JWT — versi 12: WAJIB pilih satu backend kripto (rust_crypto atau aws_lc_rs), lihat Ralat 1
jsonwebtoken = { version = "12", features = ["rust_crypto"] }

# Hash kata laluan — argon2 0.6: hash_password() menjana garam sendiri (feature getrandom lalai)
argon2     = "0.6"
# bcrypt   = "0.19"   # hanya untuk sistem lama (OWASP); hadkan input 72 bait

# Kripto/rawak
rand       = "0.10"
subtle     = "2.6"     # perbandingan masa-tetap (ConstantTimeEq)
hmac       = "0.13"    # token CSRF bertandatangan
sha2       = "0.11"
hex        = "0.4"

# Sesi (lihat Session Management)
tower-sessions = "0.15"

# Validasi (0.21 sudah ada; buku ini masih 0.20 untuk semua bab)
validator = { version = "0.20", features = ["derive"] }

# Had kadar
governor = "0.10"

# Header keselamatan
tower-http = { version = "0.6", features = ["set-header"] }

[profile.dev.package.argon2]
opt-level = 3          # tanpa ini, satu hash ~0.6 s dalam build debug (Di Bawah Tabir)
[profile.dev.package.blake2]
opt-level = 3
```

---

## JWT Authentication

> JWT sesuai untuk API tanpa pelayar. Untuk aplikasi web HTML, sesi pelayan biasanya lebih
> sesuai: [Session Management](session_management.md) (perbandingan dalam Bab 1 bab itu).

```rust
use jsonwebtoken::{Algorithm, DecodingKey, EncodingKey, Header, Validation, decode, encode};
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
struct Claims {
    sub: String, // ID pengguna
    peranan: Vec<String>,
    exp: u64, // tamat (saat Unix) — disemak oleh Validation
}

fn sekarang() -> u64 {
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs()
}

fn main() -> Result<(), jsonwebtoken::errors::Error> {
    // Rahsia: sekurang-kurangnya 32 bait rawak, daripada config (bukan dalam kod sebenar!)
    let rahsia = b"contoh-rahsia-32-bait-untuk-demo!!";
    let kunci_e = EncodingKey::from_secret(rahsia)?; // jsonwebtoken 12: memulangkan Result
    let kunci_d = DecodingKey::from_secret(rahsia)?;
    let sahkan = Validation::new(Algorithm::HS256); // semak alg DAN exp

    let c = Claims { sub: "7".into(), peranan: vec!["kakitangan".into()], exp: sekarang() + 900 };
    let token = encode(&Header::new(Algorithm::HS256), &c, &kunci_e)?;
    let d = decode::<Claims>(&token, &kunci_d, &sahkan)?;
    println!("sah        : sub={} peranan={:?}", d.claims.sub, d.claims.peranan);

    // Penyerang menandatangani payload "admin" dengan kunci SENDIRI, kemudian
    // menyambungnya dengan tandatangan token asal.
    let kunci_penyerang = EncodingKey::from_secret(b"kunci-penyerang-yang-tidak-sah!!!")?;
    let palsu = Claims { sub: "7".into(), peranan: vec!["admin".into()], exp: c.exp };
    let t_palsu = encode(&Header::new(Algorithm::HS256), &palsu, &kunci_penyerang)?;
    let mut b: Vec<&str> = token.split('.').collect();
    b[1] = t_palsu.split('.').nth(1).unwrap();
    let disambung = b.join(".");
    println!("diubah     : {:?}", decode::<Claims>(&disambung, &kunci_d, &sahkan).map(|_| ()).map_err(|e| e.to_string()));
    println!("kunci lain : {:?}", decode::<Claims>(&t_palsu, &kunci_d, &sahkan).map(|_| ()).map_err(|e| e.to_string()));

    let lama = Claims { sub: "7".into(), peranan: vec![], exp: sekarang() - 3600 };
    let t_lama = encode(&Header::new(Algorithm::HS256), &lama, &kunci_e)?;
    println!("tamat      : {:?}", decode::<Claims>(&t_lama, &kunci_d, &sahkan).map(|_| ()).map_err(|e| e.to_string()));

    let rs = Validation::new(Algorithm::RS256);
    println!("alg lain   : {:?}", decode::<Claims>(&token, &kunci_d, &rs).map(|_| ()).map_err(|e| e.to_string()));
    Ok(())
}
```

Output sebenar (jsonwebtoken 12.0.0 dengan `rust_crypto`):

```text
sah        : sub=7 peranan=["kakitangan"]
diubah     : Err("InvalidSignature")
kunci lain : Err("InvalidSignature")
tamat      : Err("ExpiredSignature")
alg lain   : Err("InvalidAlgorithm")
```

Perkara penting:

- **JWT tidak dienkripsi.** Bahagian tengah token hanya Base64: sesiapa yang memegang token boleh
  **membaca** claims. Tandatangan hanya menghalang **pengubahsuaian**. Jangan letak data sulit
  (gaji, no. IC) dalam claims.
- **`Validation::new(Algorithm::HS256)`** menyemak algoritma **dan** `exp`. Jangan bina validasi
  yang menerima apa-apa algoritma daripada header token.
- **jsonwebtoken 12 berbeza daripada tutorial lama (9.x):** `EncodingKey::from_secret` dan
  `DecodingKey::from_secret` kini memulangkan `Result` (Ralat 2), dan backend kripto mesti dipilih
  melalui feature (Ralat 1).

---

## JWT Middleware untuk Axum

```rust,ignore
// src/middleware/auth.rs
use axum::{
    middleware::Next,
    extract::{Request, State},
    response::Response,
    http::{StatusCode, header::AUTHORIZATION},
};
// Claims projek ini ada dua medan lagi berbanding contoh di atas: `jti` (ID token) dan `no_pekerja`
use crate::{state::AppState, error::AppError, auth::jwt::Claims};

pub async fn semak_jwt(
    State(state): State<AppState>,
    mut req: Request,
    next: Next,
) -> Result<Response, AppError> {
    // Ambil token dari header Authorization: Bearer <token>
    let token = req.headers()
        .get(AUTHORIZATION)
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.strip_prefix("Bearer "))
        .ok_or(AppError::TidakDibenarkan)?;

    // Sahkan token
    let claims = state.jwt.sahkan_token(token)
        .map_err(|e| {
            tracing::warn!("Token tidak sah: {}", e);
            AppError::TidakDibenarkan
        })?;

    // Semak blacklist (token yang telah di-revoke)
    if state.redis.ada_dalam_blacklist(&claims.jti).await? {
        tracing::warn!(jti = %claims.jti, "Token dalam blacklist");
        return Err(AppError::TidakDibenarkan);
    }

    // Inject claims ke request extensions
    req.extensions_mut().insert(claims);
    Ok(next.run(req).await)
}

// Extractor untuk guna dalam handlers
pub struct Auth(pub Claims);

// axum 0.8: tiada #[async_trait] (axum 0.7 perlukan #[axum::async_trait])
impl<S> axum::extract::FromRequestParts<S> for Auth
where
    S: Send + Sync,
{
    type Rejection = AppError;

    async fn from_request_parts(
        parts: &mut axum::http::request::Parts,
        _state: &S,
    ) -> Result<Self, Self::Rejection> {
        parts.extensions
            .get::<Claims>()
            .cloned()
            .map(Auth)
            .ok_or(AppError::TidakDibenarkan)
    }
}
```

---

## Token Refresh & Revocation

```rust,ignore
// src/auth/token.rs
use crate::{state::AppState, auth::jwt::Claims};

pub struct TokenPasangan {
    pub akses:   String,   // short-lived (15 minit)
    pub semak:   String,   // long-lived (7 hari)
}

pub async fn jana_token_pasangan(
    state: &AppState,
    pengguna: &Pengguna,
    peranan: Vec<String>,
) -> Result<TokenPasangan, AppError> {
    // Akses token — pendek
    let claims_akses = buat_claims(pengguna, peranan.clone(), 900); // 15 min
    let token_akses = state.jwt.jana_token(&claims_akses)?;

    // Refresh token — panjang, simpan dalam DB
    let claims_semak = buat_claims(pengguna, peranan, 7 * 24 * 3600); // 7 hari
    let token_semak = state.jwt.jana_token(&claims_semak)?;

    // Simpan refresh token dalam DB untuk validation
    sqlx::query!(
        "INSERT INTO refresh_tokens (jti, pengguna_id, tamat_pada)
         VALUES (?, ?, DATE_ADD(NOW(), INTERVAL 7 DAY))",
        claims_semak.jti, pengguna.id
    )
    .execute(&state.db)
    .await?;

    Ok(TokenPasangan { akses: token_akses, semak: token_semak })
}

pub async fn revoke_token(
    state: &AppState,
    jti:   &str,
    tamat_pada: i64, // dari claims.exp
) -> Result<(), AppError> {
    // Tambah ke blacklist Redis (TTL = masa sehingga token expire)
    let ttl = tamat_pada - chrono::Utc::now().timestamp();
    if ttl > 0 {
        state.redis.blacklist_token(jti, ttl as u64).await?;
    }
    Ok(())
}
```

---

## 🧠 Brain Teaser #1

Mengapa menggunakan `HS256` (symmetric) vs `RS256` (asymmetric) untuk JWT?

<details>
<summary>👀 Jawapan</summary>

```
HS256 (HMAC-SHA256) — Symmetric:
  - Satu kunci untuk sign DAN verify
  - Mudah setup
  - Laju
  - ✓ Sesuai untuk: single service, monolith
  - ✗ BAHAYA kalau: semua services kongsi rahsia yang sama
     (kalau satu service compromise, semua token boleh dibuat!)

RS256 (RSA-SHA256) — Asymmetric:
  - Private key untuk SIGN (hanya auth service tahu)
  - Public key untuk VERIFY (boleh kongsi ke semua services)
  - ✓ Sesuai untuk: microservices, multiple services verify
  - ✓ Services lain boleh verify tanpa tahu cara buat token
  - ✗ Lebih lambat (RSA operations lebih berat)
  - ✗ Key management lebih kompleks

ES256 (ECDSA) — Asymmetric:
  - Sama konsep dengan RS256, tetapi kunci dan tandatangan jauh lebih kecil
  - Menandatangani lebih laju daripada RS256; sesuai untuk microservices

PILIHAN PRAKTIKAL:
  Single service          → HS256 (mudah, cukup selamat)
  Microservices           → RS256 atau ES256
  Rahsia mesti dibuat dari:
    BUKAN: "mysecret123"
    YA:    openssl rand -hex 64 → 64 bytes random

Saiz kunci minimum:
  HS256: 256 bits (32 bytes) — MINIMUM
  RS256: 2048 bits — MINIMUM (cadang 4096)
  ES256: 256 bits (selamat!)
```
</details>

---

# BAHAGIAN 2: Password Hashing yang Betul 🔑

## Gunakan Argon2 (Bukan MD5/SHA!)

```rust
use argon2::{
    Algorithm, Argon2, Params, Version,
    password_hash::{PasswordHasher, PasswordVerifier, phc::PasswordHash},
};

// ─── 1. Polisi kata laluan (NIST SP 800-63B rev 4) ───────────────

const PANJANG_MIN: usize = 15; // faktor tunggal: minimum 15 aksara
const PANJANG_MAKS: usize = 128; // NIST: benarkan sekurang-kurangnya 64; had atas mengehadkan kos hash
const SENARAI_SEKAT: [&str; 4] = ["password1234567", "123456789012345", "qwertyuiopasdfg", "selamatdatang123"];

/// Tiada peraturan komposisi (huruf besar/digit/simbol): NIST melarangnya.
fn semak_kata_laluan(kata: &str, nama_pengguna: &str) -> Result<(), &'static str> {
    let aksara = kata.chars().count(); // aksara, bukan bait
    if aksara < PANJANG_MIN {
        return Err("terlalu pendek (minimum 15 aksara)");
    }
    if aksara > PANJANG_MAKS {
        return Err("terlalu panjang (maksimum 128 aksara)");
    }
    let kecil = kata.to_lowercase();
    if SENARAI_SEKAT.contains(&kecil.as_str()) {
        return Err("terlalu biasa atau pernah bocor");
    }
    if kecil.contains(&nama_pengguna.to_lowercase()) {
        return Err("mengandungi nama pengguna");
    }
    Ok(())
}

fn hash(kata: &str) -> String {
    Argon2::default().hash_password(kata.as_bytes()).expect("hash").to_string()
}

fn sahkan(kata: &str, hash_phc: &str) -> bool {
    match PasswordHash::new(hash_phc) {
        Ok(h) => Argon2::default().verify_password(kata.as_bytes(), &h).is_ok(),
        Err(_) => false, // hash rosak dalam DB: anggap gagal, dan log di tempat lain
    }
}

/// Parameter eksplisit (contoh: 46 MiB, t=1 — satu lagi konfigurasi minimum OWASP)
fn hash_dengan_param(kata: &str) -> String {
    let params = Params::new(47_104, 1, 1, None).expect("param sah"); // m (KiB), t, p
    Argon2::new(Algorithm::Argon2id, Version::V0x13, params)
        .hash_password(kata.as_bytes())
        .expect("hash")
        .to_string()
}

fn main() {
    for k in ["Ab1!", "password1234567", "aminah-suka-kopi-panas", "kuda biru makan rumput petang"] {
        println!("{k:<32} → {:?}", semak_kata_laluan(k, "aminah"));
    }
    let h = hash("kuda biru makan rumput petang");
    println!("{}", h.split('$').take(4).collect::<Vec<_>>().join("$"));
    println!("betul: {} | salah: {}", sahkan("kuda biru makan rumput petang", &h), sahkan("salah", &h));
    println!("{}", hash_dengan_param("x").split('$').take(4).collect::<Vec<_>>().join("$"));
}
```

Output sebenar (argon2 0.6.0):

```text
Ab1!                             → Err("terlalu pendek (minimum 15 aksara)")
password1234567                  → Err("terlalu biasa atau pernah bocor")
aminah-suka-kopi-panas           → Err("mengandungi nama pengguna")
kuda biru makan rumput petang    → Ok(())
$argon2id$v=19$m=19456,t=2,p=1
betul: true | salah: false
$argon2id$v=19$m=47104,t=1,p=1
```

**Polisi kata laluan (NIST SP 800-63B Revision 4, seksyen 3.1.1.2):**

| Peraturan | NIST |
|---|---|
| Panjang minimum | **15 aksara** bila kata laluan ialah satu-satunya faktor; minimum 8 bila sebahagian daripada MFA |
| Panjang maksimum | **SHOULD** benarkan sekurang-kurangnya 64 aksara |
| Aksara | **SHOULD** terima semua ASCII boleh cetak, ruang, dan Unicode; setiap *code point* dikira satu aksara |
| Peraturan komposisi (wajib huruf besar/digit/simbol) | **SHALL NOT** dikenakan |
| Tukar berkala | **SHALL NOT** dipaksa (kecuali ada bukti kebocoran) |
| Senarai sekatan | **SHALL** semak terhadap kata laluan biasa, dijangka atau pernah bocor |

Sebab itu `Pejabat@2026` (yang lulus peraturan komposisi lama) lebih lemah daripada
`kuda biru makan rumput petang`. Dalam produksi, senarai sekatan sebenar mengandungi ratusan ribu
kata laluan bocor, bukan empat.

**Parameter Argon2:** `Argon2::default()` dalam argon2 0.6 ialah Argon2id, m = 19 456 KiB (19 MiB),
t = 2, p = 1, iaitu sama dengan konfigurasi minimum yang disyorkan OWASP. OWASP menyenaraikan
beberapa pilihan yang setara kekuatannya (cth. 46 MiB/t=1, 12 MiB/t=3). bcrypt hanya untuk sistem
lama, dan inputnya terhad 72 bait.

---

# BAHAGIAN 3: Authorization — RBAC 🎭

## Role-Based Access Control

```rust
// src/auth/peranan.rs
use std::collections::HashSet;

// Definisikan peranan sistem
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Peranan {
    SuperAdmin,
    Admin,
    Pengurus,
    Kakitangan,
    Tetamu,
}

// Definisikan kebenaran (permissions)
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Kebenaran {
    // Pekerja
    PekerjaLihat,
    PekerjaUbah,
    PekerjaBuat,
    PekerjaHapus,
    PekerjaLihatGaji,

    // Kehadiran
    KehadiranDaftar,
    KehadiranLihat,
    KehadiranUbah,
    KehadiranEksport,

    // Laporan
    LaporanLihat,
    LaporanEksport,
    LaporanJana,

    // Pentadbiran
    PentadbiranPengguna,
    PentadbiranSistem,
}

// Peta peranan → kebenaran
pub fn kebenaran_untuk_peranan(peranan: &Peranan) -> HashSet<Kebenaran> {
    match peranan {
        Peranan::SuperAdmin => {
            // Semua kebenaran
            [
                Kebenaran::PekerjaLihat, Kebenaran::PekerjaUbah,
                Kebenaran::PekerjaBuat, Kebenaran::PekerjaHapus,
                Kebenaran::PekerjaLihatGaji,
                Kebenaran::KehadiranDaftar, Kebenaran::KehadiranLihat,
                Kebenaran::KehadiranUbah, Kebenaran::KehadiranEksport,
                Kebenaran::LaporanLihat, Kebenaran::LaporanEksport,
                Kebenaran::LaporanJana,
                Kebenaran::PentadbiranPengguna, Kebenaran::PentadbiranSistem,
            ].into()
        }
        Peranan::Admin => {
            [
                Kebenaran::PekerjaLihat, Kebenaran::PekerjaUbah,
                Kebenaran::PekerjaBuat, Kebenaran::PekerjaHapus,
                Kebenaran::PekerjaLihatGaji,
                Kebenaran::KehadiranLihat, Kebenaran::KehadiranUbah,
                Kebenaran::KehadiranEksport,
                Kebenaran::LaporanLihat, Kebenaran::LaporanEksport,
                Kebenaran::LaporanJana,
                Kebenaran::PentadbiranPengguna,
            ].into()
        }
        Peranan::Pengurus => {
            [
                Kebenaran::PekerjaLihat,
                Kebenaran::KehadiranLihat, Kebenaran::KehadiranUbah,
                Kebenaran::LaporanLihat, Kebenaran::LaporanEksport,
            ].into()
        }
        Peranan::Kakitangan => {
            [
                Kebenaran::KehadiranDaftar,
                Kebenaran::KehadiranLihat,  // lihat rekod sendiri sahaja
            ].into()
        }
        Peranan::Tetamu => HashSet::new(), // tiada kebenaran
    }
}

pub fn ada_kebenaran(
    peranan_list: &[String],
    kebenaran:    &Kebenaran,
) -> bool {
    peranan_list.iter().any(|p| {
        let peranan = match p.as_str() {
            "super_admin" => Peranan::SuperAdmin,
            "admin"       => Peranan::Admin,
            "pengurus"    => Peranan::Pengurus,
            "kakitangan"  => Peranan::Kakitangan,
            _             => Peranan::Tetamu,
        };
        kebenaran_untuk_peranan(&peranan).contains(kebenaran)
    })
}
```

---

## Authorization Middleware

```rust,ignore
// src/middleware/kebenaran.rs
use axum::{middleware::Next, extract::Request, response::Response};
use crate::{auth::{jwt::Claims, peranan::{Kebenaran, ada_kebenaran}}, error::AppError};

// Macro untuk buat middleware kebenaran
macro_rules! semak_kebenaran {
    ($nama:ident, $kebenaran:expr) => {
        pub async fn $nama(
            req: Request,
            next: Next,
        ) -> Result<Response, AppError> {
            let claims = req.extensions()
                .get::<Claims>()
                .ok_or(AppError::TidakDibenarkan)?;

            if !ada_kebenaran(&claims.peranan, &$kebenaran) {
                tracing::warn!(
                    pengguna = %claims.no_pekerja,
                    kebenaran = ?$kebenaran,
                    "Akses ditolak — kebenaran tidak mencukupi"
                );
                return Err(AppError::Larangan);
            }

            Ok(next.run(req).await)
        }
    };
}

// Jana middleware untuk setiap kebenaran
semak_kebenaran!(boleh_lihat_pekerja,  Kebenaran::PekerjaLihat);
semak_kebenaran!(boleh_ubah_pekerja,   Kebenaran::PekerjaUbah);
semak_kebenaran!(boleh_buat_pekerja,   Kebenaran::PekerjaBuat);
semak_kebenaran!(boleh_hapus_pekerja,  Kebenaran::PekerjaHapus);
semak_kebenaran!(boleh_lihat_gaji,     Kebenaran::PekerjaLihatGaji);
semak_kebenaran!(boleh_eksport,        Kebenaran::KehadiranEksport);
semak_kebenaran!(boleh_admin,          Kebenaran::PentadbiranPengguna);

// IDOR Prevention — pastikan pengguna hanya akses data SENDIRI
pub async fn semak_pemilik_rekod(
    axum::extract::Path(id): axum::extract::Path<u32>,
    req: Request,
    next: Next,
) -> Result<Response, AppError> {
    let claims = req.extensions()
        .get::<Claims>()
        .ok_or(AppError::TidakDibenarkan)?;

    // Admin boleh akses semua
    if ada_kebenaran(&claims.peranan, &Kebenaran::PekerjaLihat) {
        return Ok(next.run(req).await);
    }

    // Pengguna biasa hanya boleh akses rekod sendiri
    let pengguna_id: u32 = claims.sub.parse().unwrap_or(0);
    if pengguna_id != id {
        tracing::warn!(
            pengguna_id, id,
            "IDOR attempt — cuba akses rekod orang lain"
        );
        return Err(AppError::Larangan);
    }

    Ok(next.run(req).await)
}
```

---

# BAHAGIAN 4: Input Validation & Sanitization ✅

## Validation Komprehensif

```rust,ignore
// src/models/input.rs
use validator::{Validate, ValidationError};
use serde::Deserialize;
use regex::Regex;
use std::sync::LazyLock;

#[derive(Debug, Deserialize, Validate)]
pub struct DaftarPengguna {
    #[validate(
        length(min = 6, max = 20, message = "No pekerja 6-20 aksara"),
        regex(path = *REGEX_NO_PEKERJA, message = "Format: PKJ + 3 digit")
    )]
    pub no_pekerja: String,

    #[validate(
        length(min = 2, max = 100),
        custom(function = "sahkan_nama")
    )]
    pub nama: String,

    #[validate(
        email(message = "Format emel tidak sah"),
        length(max = 255)
    )]
    pub emel: String,

    #[validate(
        length(min = 15, max = 128, message = "Kata laluan 15–128 aksara (NIST)"),
        custom(function = "sahkan_kata_laluan")
    )]
    pub kata_laluan: String,

    #[validate(must_match(other = "kata_laluan", message = "Kata laluan tidak sepadan"))]
    pub sahkan_kata_laluan: String,

    #[validate(range(min = 18, max = 70, message = "Umur mesti 18-70 tahun"))]
    pub umur: u8,
}

// Regex patterns — std::sync::LazyLock (Rust 1.80+) ganti lazy_static!
// Regex dikompil SEKALI semasa pertama kali digunakan.
static REGEX_NO_PEKERJA: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^PKJ\d{3}$").unwrap());

static REGEX_NAMA: LazyLock<Regex> =
    // \p{L}: mana-mana huruf Unicode, supaya nama seperti "Nurul 'Ain" dan "Zoë" diterima
    LazyLock::new(|| Regex::new(r"^[\p{L}\s'.-]{2,100}$").unwrap());

// Custom validator
fn sahkan_nama(nama: &str) -> Result<(), ValidationError> {
    if !REGEX_NAMA.is_match(nama) {
        return Err(ValidationError::new("nama_tidak_sah")
            .with_message("Nama hanya boleh ada huruf, ruang, tanda petik, dan sempang".into()));
    }
    Ok(())
}

fn sahkan_kata_laluan(kata_laluan: &str) -> Result<(), ValidationError> {
    // TIADA peraturan komposisi (NIST SHALL NOT). Semak senarai sekatan sahaja.
    const SEKAT: [&str; 2] = ["password1234567", "123456789012345"];
    if SEKAT.contains(&kata_laluan.to_lowercase().as_str()) {
        return Err(ValidationError::new("kata_laluan_biasa")
            .with_message("Kata laluan ini terlalu biasa atau pernah bocor".into()));
    }
    Ok(())
}

// Guna dalam handler
pub async fn daftar(
    Json(body): Json<DaftarPengguna>,
) -> AppResult<impl IntoResponse> {
    // Validate — return 422 kalau tidak sah
    body.validate().map_err(|errors| {
        let mesej: Vec<String> = errors.field_errors()
            .into_iter()
            .flat_map(|(field, errors)| {
                errors.iter().map(move |e| {
                    format!("{}: {}", field, e.message.as_deref().unwrap_or("tidak sah"))
                })
            })
            .collect();
        AppError::InputTidakSah(mesej.join("; "))
    })?;

    // ... teruskan ...
    Ok(())
}
```

---

## Sanitize Input

```rust
// src/utils/sanitize.rs

// Trim dan normalkan ruang
pub fn trim_bersih(input: &str) -> String {
    input.split_whitespace().collect::<Vec<_>>().join(" ")
}

// Escape untuk HTML — HANYA kalau anda membina HTML secara manual.
// Askama sudah melakukannya secara automatik (Bahagian 6).
pub fn escape_html(input: &str) -> String {
    input
        .replace('&', "&amp;") // '&' DAHULU, kalau tidak "&lt;" menjadi "&amp;lt;"
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&#x27;")
}

// Hadkan panjang ikut AKSARA — &input[..maks] boleh panic pada UTF-8 (Ralat 4)
pub fn hadkan_panjang(input: &str, maks_aksara: usize) -> &str {
    match input.char_indices().nth(maks_aksara) {
        Some((i, _)) => &input[..i],
        None => input,
    }
}

// Nama fail daripada pengguna: senarai DIBENARKAN, bukan senarai larangan.
// (Membuang ".." dengan replace() mudah diakali; lebih baik tolak terus.)
pub fn nama_fail_selamat(input: &str) -> Option<String> {
    let ok = !input.is_empty()
        && input.chars().count() <= 100
        && !input.starts_with('.')
        && !input.contains("..")
        && input.chars().all(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-'));
    ok.then(|| input.to_string())
}
```

Untuk nilai dalam URL, guna pengekod URL (cth. `form_urlencoded` dalam crate `url`) dan bukan
`format!` terus.

---

# BAHAGIAN 5: SQL Injection Prevention 💉

## Guna Parameterized Queries Sentiasa

```rust,ignore
// src/db/pekerja.rs

// ✅ SELAMAT — parameterized query
pub async fn cari_pekerja(
    db:    &MySqlPool,
    cari:  &str,
    had:   u32,
) -> AppResult<Vec<Pekerja>> {
    // sqlx query! macro auto-parameterize
    // MUSTAHIL ada SQL injection!
    let hasil = sqlx::query_as!(
        Pekerja,
        "SELECT * FROM pekerja WHERE nama LIKE ? LIMIT ?",
        format!("%{}%", cari),  // selamat daripada SQL injection; TETAPI % dan _ dalam `cari`
                                // masih wildcard LIKE — escape kalau perlu padanan literal
        had
    )
    .fetch_all(db)
    .await?;

    Ok(hasil)
}

// ✅ SELAMAT — guna bind
pub async fn cari_dengan_filter(
    db:     &MySqlPool,
    filter: &FilterPekerja,
) -> AppResult<Vec<Pekerja>> {
    let mut query = sqlx::QueryBuilder::new(
        "SELECT * FROM pekerja WHERE 1=1"
    );

    if let Some(ref nama) = filter.nama {
        query.push(" AND nama LIKE ");
        query.push_bind(format!("%{}%", nama));
    }

    if let Some(ref bahagian) = filter.bahagian {
        query.push(" AND bahagian = ");
        query.push_bind(bahagian);
    }

    if let Some(aktif) = filter.aktif {
        query.push(" AND aktif = ");
        query.push_bind(aktif);
    }

    query.push(" ORDER BY nama LIMIT ");
    query.push_bind(filter.had.unwrap_or(50));

    query.build_query_as::<Pekerja>()
        .fetch_all(db)
        .await
        .map_err(Into::into)
}

// ❌ BERBAHAYA — JANGAN BUAT INI!
pub async fn cari_pekerja_berbahaya(
    db:   &MySqlPool,
    nama: &str,
) -> Result<(), sqlx::Error> {
    // SQL INJECTION VULNERABILITY!
    let query = format!("SELECT * FROM pekerja WHERE nama = '{}'", nama);
    // Input: "'; DROP TABLE pekerja; --" → BENCANA!
    // Nota: sqlx 0.9+ TOLAK baris ini semasa compile ("dynamic SQL strings should be
    // audited") — kecuali dibalut sqlx::AssertSqlSafe(query). Jangan balut untuk "lepas"!
    sqlx::query(sqlx::AssertSqlSafe(query)).execute(db).await?;
    Ok(())
}
```

---

# BAHAGIAN 6: XSS Prevention 🛡️

## Defense terhadap Cross-Site Scripting

```rust,ignore
// src/security/xss.rs
use ammonia::Builder;

// Guna ammonia untuk sanitize HTML (whitelist approach)
pub fn sanitize_html_selamat(html: &str) -> String {
    // Hanya benarkan tags dan attributes yang selamat
    Builder::default()
        .tags(["p", "br", "b", "i", "em", "strong", "ul", "ol", "li",
               "h1", "h2", "h3", "a"].iter().cloned().collect())
        .allowed_classes(std::collections::HashMap::new())
        .clean(html)
        .to_string()
}

// Escape untuk JSON dalam HTML (prevent JSON injection)
pub fn escape_json_dalam_html(input: &str) -> String {
    input
        .replace('<',  "\\u003c")
        .replace('>',  "\\u003e")
        .replace('&',  "\\u0026")
        .replace('\'', "\\u0027")
}

// Content Security Policy header.
// {NONCE} ialah tempat letak: jana nilai rawak BAHARU untuk SETIAP respons, dan letak nilai yang
// sama pada <script nonce="...">. Nonce tetap tidak memberi perlindungan.
pub fn csp_header() -> &'static str {
    "default-src 'self'; \
     script-src 'self' 'nonce-{NONCE}'; \
     style-src 'self' 'unsafe-inline'; \
     img-src 'self' data:; \
     font-src 'self'; \
     connect-src 'self'; \
     frame-ancestors 'none'; \
     base-uri 'self'; \
     form-action 'self'"
}
```

---

## Askama Auto-Escape (Built-in XSS Protection)

```html
<!-- Askama auto-escape HTML oleh default! -->
<!-- templates/profil.html -->

<!-- ✅ SELAMAT — auto-escaped -->
<p>Nama: {{ nama }}</p>
<!-- Kalau nama = "<script>alert('xss')</script>"
     Output: &#60;script&#62;alert(&#39;xss&#39;)&#60;/script&#62; -->

<!-- ⚠️ HATI-HATI — hanya guna untuk trusted content! -->
<div>{{ kandungan_html|safe }}</div>
<!-- Guna HANYA bila kandungan_html sudah di-sanitize dengan ammonia -->
```

---

# BAHAGIAN 7: CSRF Protection 🔄

CSRF: laman lain membuatkan pelayar pengguna menghantar permintaan ke aplikasi anda, **bersama
cookie sesi pengguna**. Ia relevan untuk aplikasi berasaskan cookie; API yang hanya menerima
`Authorization: Bearer` (bukan cookie) tidak terdedah dengan cara yang sama.

## Lapisan Pertama: Fetch Metadata (`Sec-Fetch-Site`)

OWASP CSRF Prevention Cheat Sheet: pelayar moden menghantar `Sec-Fetch-Site`, yang boleh digunakan
untuk "block obvious cross-site requests", dan sandaran kepada semakan `Origin` adalah **wajib**.

```rust
use axum::{
    Router,
    body::Body,
    extract::Request,
    http::{Method, StatusCode, header},
    middleware::{self, Next},
    response::Response,
    routing::post,
};
use tower::ServiceExt;

const ORIGIN_DIBENARKAN: &str = "https://portal.example.com";

/// Lapisan pertama CSRF untuk aplikasi berasaskan cookie sesi.
async fn pengawal_csrf(req: Request, next: Next) -> Result<Response, StatusCode> {
    if matches!(*req.method(), Method::GET | Method::HEAD | Method::OPTIONS) {
        return Ok(next.run(req).await); // kaedah "selamat" tidak boleh mengubah data
    }
    let h = req.headers();
    // 1. Fetch Metadata: pelayar moden menghantar Sec-Fetch-Site secara automatik
    if let Some(site) = h.get("sec-fetch-site").and_then(|v| v.to_str().ok()) {
        return match site {
            "same-origin" | "none" => Ok(next.run(req).await),
            _ => Err(StatusCode::FORBIDDEN), // same-site, cross-site
        };
    }
    // 2. Sandaran wajib: semak Origin
    match h.get(header::ORIGIN).and_then(|v| v.to_str().ok()) {
        Some(asal) if asal == ORIGIN_DIBENARKAN => Ok(next.run(req).await),
        _ => Err(StatusCode::FORBIDDEN),
    }
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/pindah-wang", post(|| async { "dipindahkan" }))
        .layer(middleware::from_fn(pengawal_csrf));

    let kes: [(&str, Option<&str>, Option<&str>); 5] = [
        ("borang laman sendiri", Some("same-origin"), Some(ORIGIN_DIBENARKAN)),
        ("laman penyerang", Some("cross-site"), Some("https://jahat.example.net")),
        ("subdomain lain", Some("same-site"), Some("https://blog.example.com")),
        ("pelayar lama, origin betul", None, Some(ORIGIN_DIBENARKAN)),
        ("pelayar lama, origin asing", None, Some("https://jahat.example.net")),
    ];
    for (nama, site, origin) in kes {
        let mut req = Request::post("/pindah-wang");
        if let Some(s) = site { req = req.header("sec-fetch-site", s); }
        if let Some(o) = origin { req = req.header(header::ORIGIN, o); }
        let res = app.clone().oneshot(req.body(Body::empty()).unwrap()).await.unwrap();
        println!("{nama:<28} → {}", res.status());
    }
}
```

Output sebenar:

```text
borang laman sendiri         → 200 OK
laman penyerang              → 403 Forbidden
subdomain lain               → 403 Forbidden
pelayar lama, origin betul   → 200 OK
pelayar lama, origin asing   → 403 Forbidden
```

`same-site` juga ditolak: subdomain lain di bawah domain yang sama (cth. blog yang diceroboh) tidak
patut boleh menghantar borang ke portal. `SameSite=Lax` pada cookie ialah pertahanan tambahan sahaja;
OWASP menyatakan ia "does not replace a proper CSRF defense in most deployments".

## Lapisan Kedua: Token CSRF

```rust,ignore
// src/security/csrf.rs
use rand::Rng; // rand 0.10: trait asas (dulu RngCore) — beri fill_bytes()
use hex;

// Jana token CSRF yang selamat
pub fn jana_csrf_token() -> String {
    let mut bytes = [0u8; 32];
    // rand::rng() = ThreadRng, CSPRNG yang di-seed dari OS — selamat untuk token
    rand::rng().fill_bytes(&mut bytes);
    hex::encode(bytes)
}

// Middleware CSRF
use axum::{
    middleware::Next,
    extract::Request,
    response::Response,
    http::{Method, header},
};
use tower_sessions::Session;

pub async fn csrf_middleware(
    sesi: Session,
    req: Request,
    next: Next,
) -> Result<Response, AppError> {
    // Hanya semak method yang ubah data
    let kaedah = req.method().clone();
    if matches!(kaedah, Method::GET | Method::HEAD | Method::OPTIONS) {
        return Ok(next.run(req).await);
    }

    // Ambil token dari header
    // Tiada header = tolak terus. unwrap_or("") berbahaya: "" sepadan dengan token sesi yang kosong.
    let token_header = req.headers()
        .get("x-csrf-token")
        .and_then(|v| v.to_str().ok())
        .ok_or(AppError::Larangan)?;

    // Ambil token dari session. Hantar &sesi, BUKAN &req: Body bukan Sync, jadi &Request yang
    // dipegang merentas .await menjadikan future ini bukan Send, dan Axum menolak middleware ini.
    let token_sesi = dapatkan_csrf_dari_sesi(&sesi).await?;

    // Bandingkan menggunakan constant-time comparison!
    if !constant_time_compare(token_header, &token_sesi) {
        tracing::warn!(
            uri = %req.uri(),
            "CSRF token tidak sah"
        );
        return Err(AppError::Larangan);
    }

    Ok(next.run(req).await)
}

// PENTING: perbandingan masa-tetap, supaya masa tindak balas tidak membocorkan berapa banyak
// aksara yang betul. Dalam produksi, guna `subtle::ConstantTimeEq` (crate yang diaudit).
// Semakan panjang di bawah membocorkan PANJANG sahaja — boleh diterima kerana token sentiasa 64 aksara.
fn constant_time_compare(a: &str, b: &str) -> bool {
    use std::iter::zip;
    if a.len() != b.len() { return false; }
    zip(a.bytes(), b.bytes())
        .fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
}

// ⚠️ Double-Submit Cookie NAIF — OWASP: "DISCOURAGED", kerana masih terdedah kepada suntikan
// cookie (cth. dari subdomain). Kalau perlu double-submit, guna versi BERTANDATANGAN: token =
// HMAC(rahsia, id_sesi + nilai_rawak), dan sahkan tandatangan itu, bukan sekadar cookie == header.
pub async fn semak_double_submit(
    req: Request,
    next: Next,
) -> Result<Response, AppError> {
    let kaedah = req.method().clone();
    if matches!(kaedah, Method::GET | Method::HEAD | Method::OPTIONS) {
        return Ok(next.run(req).await);
    }

    // Token dari cookie
    let token_cookie = req.headers()
        .get(header::COOKIE)
        .and_then(|v| v.to_str().ok())
        .and_then(|s| {
            s.split(';')
                .find(|c| c.trim().starts_with("csrf="))
                .map(|c| c.trim().trim_start_matches("csrf=").to_string())
        });

    // Token dari header X-CSRF-Token
    let token_header = req.headers()
        .get("x-csrf-token")
        .and_then(|v| v.to_str().ok())
        .map(|s| s.to_string());

    match (token_cookie, token_header) {
        (Some(c), Some(h)) if constant_time_compare(&c, &h) => {
            Ok(next.run(req).await)
        }
        _ => Err(AppError::Larangan),
    }
}
```

---

# BAHAGIAN 8: Rate Limiting & Brute Force 🚦

## Rate Limiting dengan governor

```rust
use std::net::IpAddr;
use std::num::NonZeroU32;
use governor::{DefaultKeyedRateLimiter, Quota, RateLimiter};

fn main() {
    // 5 permintaan seminit setiap IP (dengan letusan sehingga 5)
    let had: DefaultKeyedRateLimiter<IpAddr> =
        RateLimiter::keyed(Quota::per_minute(NonZeroU32::new(5).unwrap()));
    let ip: IpAddr = "198.51.100.7".parse().unwrap();
    let lain: IpAddr = "203.0.113.9".parse().unwrap();
    let keputusan: Vec<bool> = (0..7).map(|_| had.check_key(&ip).is_ok()).collect();
    println!("IP A, 7 permintaan serta-merta: {keputusan:?}");
    println!("IP B, permintaan pertama      : {}", had.check_key(&lain).is_ok());
}
```

Output sebenar (governor 0.10.4):

```text
IP A, 7 permintaan serta-merta: [true, true, true, true, true, false, false]
IP B, permintaan pertama      : true
```

`Quota::per_minute(5)` membenarkan letusan 5 permintaan, kemudian satu lagi setiap 12 saat. Setiap
kunci (IP) ada baldinya sendiri.

**Dari mana datangnya IP?**

- Aplikasi yang berdiri sendiri: `ConnectInfo<SocketAddr>` (perlukan
  `app.into_make_service_with_connect_info::<SocketAddr>()`).
- **Di belakang reverse proxy:** `ConnectInfo` ialah IP **proxy**, jadi semua pengguna berkongsi satu
  baldi (Ralat 5). Baca IP klien daripada `X-Forwarded-For` / `X-Real-IP`, **tetapi hanya** bila
  sambungan datang daripada IP proxy anda sendiri; header itu boleh dipalsukan oleh sesiapa sahaja.

## Brute Force: Kunci Akaun dengan Tempoh

Had kadar ikut IP tidak cukup untuk log masuk: penyerang boleh mencuba dari banyak IP. Kira juga
percubaan bagi setiap akaun, dengan tiga syarat.

**1. Ada tempoh.** Kunci yang tidak pernah tamat ialah serangan *denial of service* percuma: sesiapa
boleh mengunci akaun pengarah dengan 5 percubaan.

**2. Dua kaunter, bukan satu.** Setiap kaunter menutup lubang kaunter yang lain:

| Kaunter | Kalau ia bersendirian |
|---|---|
| `(nama, IP)`, had 5 | Penyerang dengan 100 IP mendapat 100 × 5 = **500** tekaan pada satu akaun |
| `nama`, had 10 | Satu IP sahaja boleh mengunci akaun mangsa |
| **Kedua-duanya** | 10 tekaan bagi setiap tempoh, dan satu IP berhenti pada 5 |

OWASP menyarankan kaunter diikat pada **akaun**, bukan pada IP sumber, kerana sebab baris pertama itu.
Penyerang yang mencuba **banyak nama** dari satu IP pula ditahan oleh had kadar ikut IP di atas.

**3. Tempah dahulu, baru semak kata laluan.** Satu semakan Argon2 mengambil kira-kira 28 ms. Kalau anda
menyemak kaunter dahulu dan menambahnya **selepas** kata laluan didapati salah, semua permintaan
yang tiba serentak membaca kaunter yang sama:

```rust
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::{Barrier, Mutex};
use std::thread;

const HAD: u32 = 5;

/// 20 permintaan serentak. Pulangkan berapa banyak yang sampai ke semakan kata laluan.
fn serang(tempah_dahulu: bool) -> u32 {
    let kaunter = Mutex::new(0_u32);
    let diuji = AtomicU32::new(0);
    // Pengganti Argon2: semua permintaan masih "menyemak" semasa yang lain tiba
    let semak_hash = Barrier::new(20);

    thread::scope(|s| {
        for _ in 0..20 {
            s.spawn(|| {
                let dibenarkan = {
                    let mut n = kaunter.lock().unwrap();
                    let ok = *n < HAD;
                    if ok && tempah_dahulu {
                        *n += 1; // semak dan tambah di bawah SATU kunci
                    }
                    ok
                };
                if dibenarkan {
                    diuji.fetch_add(1, Ordering::Relaxed);
                }
                semak_hash.wait();
                if dibenarkan && !tempah_dahulu {
                    *kaunter.lock().unwrap() += 1; // terlambat
                }
            });
        }
    });
    diuji.load(Ordering::Relaxed)
}

fn main() {
    println!("semak → hash → tambah : {} daripada 20 tekaan diuji", serang(false));
    println!("tempah → hash         : {} daripada 20 tekaan diuji", serang(true));
}
```

```text
semak → hash → tambah : 20 daripada 20 tekaan diuji
tempah → hash         : 5 daripada 20 tekaan diuji
```

`Mutex` ada dalam kedua-dua versi, jadi ini bukan *data race*. Pepijatnya ialah jurang **antara** dua
kunci. Susunan yang betul dalam handler:

```text
cuba(nama, ip)          → Dikunci? pulangkan 429, jangan sentuh kata laluan
sahkan(kata, hash)      → salah?   pulangkan 401 (cubaan sudah dikira)
rekod_berjaya(nama, ip) → kosongkan kedua-dua kaunter
```

**Harga yang tinggal.** Kaunter akaun bermakna orang luar yang mempunyai dua IP atau lebih masih boleh
mengunci akaun mangsa **untuk sementara**. Sediakan jalan keluar: OWASP mencadangkan "lupa kata laluan"
kekal berfungsi semasa akaun dikunci.

Kunci sementara juga **tidak** memenuhi NIST dengan sendirinya: 10 cubaan setiap 15 minit masih 960
sehari, sedangkan NIST menghadkan kegagalan **berturut-turut** kepada 100 sebelum kata laluan itu
dilumpuhkan. Sistem yang mesti patuh NIST perlukan kaunter ketiga yang disimpan dalam DB.

**Lebih daripada satu instance?** `HashMap` hanya nampak permintaan yang sampai ke prosesnya sendiri.
Simpan kaunter dalam Redis: [Redis Integration › Rate Limiting](redis_integration.md#pattern-3-rate-limiting).
`INCR` mengira cubaan yang ditolak juga, jadi kira `(nama, IP)` dahulu, dan tambah kaunter `nama` hanya
kalau yang pertama lepas. Kalau tidak, satu IP boleh menghabiskan kuota akaun seorang diri.

Pelaksanaan lengkap dan diuji ada dalam [Makmal](#-makmal-log-masuk-yang-selamat) (`PengawalLogMasuk`).

---

# BAHAGIAN 9: Security Headers 🪖

## Middleware Security Headers

```rust
// src/middleware/security_headers.rs
use axum::{
    middleware::Next,
    extract::Request,
    response::Response,
    http::header::{
        self, HeaderName, HeaderValue,
        CONTENT_SECURITY_POLICY,
        X_FRAME_OPTIONS,
        X_CONTENT_TYPE_OPTIONS,
    },
};

pub async fn tambah_security_headers(
    req: Request,
    next: Next,
) -> Response {
    let mut resp = next.run(req).await;
    let headers = resp.headers_mut();

    // ── Prevent Clickjacking ─────────────────────────────────
    headers.insert(
        X_FRAME_OPTIONS,
        HeaderValue::from_static("DENY"),
    );

    // ── Prevent MIME sniffing ────────────────────────────────
    headers.insert(
        X_CONTENT_TYPE_OPTIONS,
        HeaderValue::from_static("nosniff"),
    );

    // ── Referrer Policy ──────────────────────────────────────
    headers.insert(
        HeaderName::from_static("referrer-policy"),
        HeaderValue::from_static("strict-origin-when-cross-origin"),
    );

    // ── HSTS (Hanya untuk HTTPS!) ─────────────────────────────
    // `preload` dan `includeSubDomains` sukar ditarik balik: semua subdomain mesti sedia HTTPS
    // dahulu. Mulakan dengan max-age kecil, kemudian naikkan.
    headers.insert(
        header::STRICT_TRANSPORT_SECURITY,
        HeaderValue::from_static("max-age=31536000; includeSubDomains"),
    );

    // ── Content Security Policy ───────────────────────────────
    headers.insert(
        CONTENT_SECURITY_POLICY,
        HeaderValue::from_static(
            "default-src 'self'; \
             script-src 'self'; \
             style-src 'self' 'unsafe-inline'; \
             img-src 'self' data: https:; \
             font-src 'self'; \
             connect-src 'self'; \
             frame-ancestors 'none'; \
             base-uri 'self'; \
             form-action 'self'; \
             upgrade-insecure-requests"
        ),
    );

    // ── Permissions Policy ───────────────────────────────────
    headers.insert(
        HeaderName::from_static("permissions-policy"),
        HeaderValue::from_static(
            "camera=(), microphone=(), geolocation=(self), \
             payment=(), usb=(), bluetooth=()"
        ),
    );

    // ── Buang server info header ─────────────────────────────
    headers.remove("server");
    headers.remove("x-powered-by");

    // ── Cache-Control untuk data sensitif ────────────────────
    // Pasang pada laluan yang memaparkan data peribadi sahaja; aset statik patut di-cache.
    headers.insert(
        header::CACHE_CONTROL,
        HeaderValue::from_static("no-store"),
    );

    // ── X-XSS-Protection: OWASP — "Do not set this header or explicitly turn it off" ──
    // Penapis XSS lama dalam pelayar boleh MENCIPTA kelemahan. Matikan; CSP ialah pertahanan sebenar.
    headers.insert(
        HeaderName::from_static("x-xss-protection"),
        HeaderValue::from_static("0"),
    );

    resp
}
```

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Mekanisme | Apa berlaku |
|---|---|
| **Argon2id** | Setiap hash mengisi blok memori (19 MiB secara lalai) dan melaluinya `t` kali. Penyerang yang menguji berbilion tekaan perlukan memori itu untuk **setiap** tekaan, jadi GPU dan ASIC kehilangan kelebihannya |
| **Garam** | 16 bait rawak, disimpan dalam rentetan PHC (`$argon2id$v=19$m=…,t=…,p=…$garam$hash`). Dua pengguna dengan kata laluan sama mendapat hash berbeza |
| **Sahkan** | `PasswordHash::new` membaca parameter dan garam daripada rentetan itu, jadi menaikkan parameter kemudian tidak memecahkan hash lama |
| **JWT HS256** | `header.payload.tandatangan`; tandatangan = HMAC-SHA256(rahsia, header.payload). Payload hanya Base64, bukan disulitkan |
| **Sec-Fetch-Site** | Ditetapkan oleh **pelayar**, bukan JavaScript. Laman penyerang tidak boleh memalsukannya untuk permintaan dari pelayar mangsa |

Butiran yang patut anda tahu (semua diukur atau diuji):

1. **Argon2 sangat perlahan dalam build debug.** Satu hash (m = 19 MiB, t = 2): **612 ms** dalam debug,
   **28 ms** dalam release, dan **29 ms** dalam debug selepas `[profile.dev.package.argon2]` dan
   `blake2` diberi `opt-level = 3`. Tanpa tetapan itu, ujian log masuk anda terasa "beku".
2. **Hash yang perlahan ialah ciri, bukan pepijat.** 28 ms untuk pengguna sebenar tidak terasa; untuk
   penyerang, 1 bilion tekaan × 28 ms ≈ 324 hari pada satu teras untuk **satu** hash, berbanding
   SHA-256 yang boleh diuji berbilion kali sesaat pada GPU.
3. **jsonwebtoken 12 tanpa backend compile dengan jayanya**, tetapi panic pada panggilan pertama
   (Ralat 1). Ujian integrasi yang menjana token akan menangkapnya sebelum deploy.
4. **Penapis XSS lama dalam pelayar** (`X-XSS-Protection: 1`) pernah digunakan untuk *membocorkan*
   data, dan pelayar moden telah membuangnya. Sebab itu OWASP menyarankan `0` atau tidak menghantarnya.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output sebenar (rustc 1.100.1, edition 2024, Windows). Laluan ke kod sumber crate dipendekkan kepada
`<registry>`.

## Ralat 1: jsonwebtoken 12 tanpa backend — panic semasa runtime

`Cargo.toml` dengan `jsonwebtoken = "12"` sahaja (tanpa feature). Kod JWT dalam Bahagian 1 compile,
tetapi panic pada `EncodingKey::from_secret`:

```text
thread 'main' (52012) panicked at <registry>\jsonwebtoken-12.0.0\src\crypto\mod.rs:226:21:

Could not automatically determine the process-level CryptoProvider from jsonwebtoken crate features.
Call CryptoProvider::install_default() before this point to select a provider manually, or make sure exactly one of the 'rust_crypto' and 'aws_lc_rs' features is enabled.
See the documentation of the CryptoProvider type for more information.
```

**Betulkan:** `jsonwebtoken = { version = "12", features = ["rust_crypto"] }` (Rust tulen) atau
`["aws_lc_rs"]`. Pilih **satu** sahaja.

## Ralat 2: E0308 — `from_secret` kini memulangkan `Result`

Kod daripada tutorial jsonwebtoken 9.x:

```rust,ignore
let kunci_e = EncodingKey::from_secret(rahsia);
let token = encode(&Header::new(Algorithm::HS256), &c, &kunci_e).unwrap();
```

```text
error[E0308]: mismatched types
   --> src\bin\jwt.rs:23:60
    |
 23 |     let token = encode(&Header::new(Algorithm::HS256), &c, &kunci_e).unwrap();
    |                 ------                                     ^^^^^^^^ expected `&EncodingKey`, found `&Result<EncodingKey, Error>`
    |                 |
    |                 arguments to this function are incorrect
    |
    = note: expected reference `&EncodingKey`
               found reference `&Result<EncodingKey, jsonwebtoken::errors::Error>`
```

**Betulkan:** `let kunci_e = EncodingKey::from_secret(rahsia)?;` Bina kunci **sekali** semasa
startup dan simpan dalam `AppState`, supaya ralat konfigurasi dikesan awal.

## Ralat 3: E0061 — `hash_password` argon2 0.6 tidak lagi menerima garam

Kod daripada tutorial argon2 0.5 (`hash_password(kata, &garam)`):

```text
error[E0061]: this method takes 1 argument but 2 arguments were supplied
   --> src\bin\e_argon_lama.rs:5:34
    |
  5 |     let hash = Argon2::default().hash_password(b"kata-laluan-panjang", garam);
    |                                  ^^^^^^^^^^^^^                         ----- unexpected argument #2 of type `&str`
    |
note: method defined here
   --> <registry>\password-hash-0.6.1\src\lib.rs:107:8
    |
107 |     fn hash_password(&self, password: &[u8]) -> Result<H> {
    |        ^^^^^^^^^^^^^
help: remove the extra argument
```

**Betulkan:** `Argon2::default().hash_password(kata.as_bytes())`. Garam rawak kini dijana di dalamnya,
jadi masalah serasi `rand_core` antara `rand` dan `argon2` dalam versi lama juga hilang.

## Ralat 4: panic — memotong teks ikut bait

```rust,should_panic
fn hadkan_panjang(input: &str, maks: usize) -> &str {
    if input.len() > maks { &input[..maks] } else { input }
}

fn main() {
    println!("{}", hadkan_panjang("Hello, dunia", 5));
    println!("{}", hadkan_panjang("Café ☕ Kota Bharu", 4));
}
```

```text
Hello

thread 'main' (53920) panicked at src\bin\p_potong.rs:2:35:
end byte index 4 is not a char boundary; it is inside 'é' (bytes 3..5 of string)
```

**Kenapa ia isu keselamatan:** input pengguna yang mengandungi huruf beraksen atau emoji boleh
menjatuhkan handler (panic), dan dengan itu memutuskan permintaan, berulang kali. **Betulkan:**
potong ikut aksara (`char_indices`), seperti `hadkan_panjang` dalam Bahagian 4.

## Ralat 5: semua pengguna mendapat 429 di belakang proxy

Tiada ralat compile. Had kadar ikut `ConnectInfo` berfungsi semasa ujian tempatan, tetapi selepas
deploy di belakang nginx, setiap permintaan datang daripada `127.0.0.1`. Dengan governor seperti
Bahagian 8, permintaan ke-6 **daripada sesiapa sahaja** dalam minit yang sama ditolak:

```text
IP A, 7 permintaan serta-merta: [true, true, true, true, true, false, false]
```

(Di belakang proxy, "IP A" ialah IP proxy, iaitu **semua** pengguna.) **Betulkan:** baca IP klien
daripada header yang ditetapkan oleh proxy anda, dan percayai header itu hanya bila alamat sambungan
ialah proxy anda ([Deployment › Reverse Proxy](deployment.md#bab-4-reverse-proxy-dan-tls-)).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …paksa "huruf besar + digit + simbol" | Pengguna memilih `Pejabat@2026`; NIST melarang peraturan ini | Panjang ≥ 15 + senarai sekatan |
| …kira panjang dengan `len()` | Bait, bukan aksara: `"é"` dikira 2 | `chars().count()` (NIST: setiap *code point* = 1) |
| …kunci akaun tanpa tempoh | Sesiapa boleh mengunci akaun mangsa selama-lamanya | Kunci yang tamat sendiri |
| …kira percubaan ikut (nama, IP) sahaja | 100 IP mendapat 500 tekaan pada satu akaun | Tambah kaunter ikut akaun |
| …tambah kaunter selepas kata laluan salah | 20 permintaan serentak, 20 tekaan diuji | Tempah dahulu, baru semak hash |
| …hash dengan SHA-256 | Berbilion tekaan sesaat dengan GPU | Argon2id |
| …letak data sulit dalam JWT | Sesiapa yang memegang token boleh membacanya | ID sahaja; data lain dari DB |
| …terima `alg` daripada header token | Serangan pengeliruan algoritma | `Validation::new(Algorithm::HS256)` |
| …bergantung pada `SameSite` sahaja untuk CSRF | Tidak cukup dalam kebanyakan susunan (OWASP) | Fetch Metadata + Origin, atau token |
| …double-submit cookie naif | Terdedah kepada suntikan cookie (OWASP: DISCOURAGED) | Versi bertandatangan HMAC |
| …`X-XSS-Protection: 1; mode=block` | Boleh mencipta kelemahan dalam pelayar lama | `0`, atau jangan hantar; guna CSP |
| …`format!` input ke dalam SQL | SQL injection (sqlx 0.9 menolaknya kecuali `AssertSqlSafe`) | `query!`/`push_bind` |
| …log kata laluan atau token | Rahsia dalam log, sandaran log, dan sistem pemantauan | Log ID pengguna sahaja |

---

# 🏗️ Makmal: Log Masuk yang Selamat

> 🎯 **Objektif:** laksanakan bahagian log masuk yang paling kerap tersilap: polisi kata laluan NIST,
> pengawal percubaan dengan dua kaunter dan tempoh, nama fail dengan senarai dibenarkan, dan potongan teks yang
> selamat UTF-8. Hash/sahkan Argon2 diberi sebagai rujukan API.

```toml
[dependencies]
argon2 = "0.6"

[profile.dev.package.argon2]
opt-level = 3
[profile.dev.package.blake2]
opt-level = 3
```

**Kod permulaan.** Compile tanpa amaran; panic pada Tugasan 1 sehingga setiap `todo!()` diganti.

```rust
use std::collections::HashMap;

use argon2::{
    Argon2,
    password_hash::{PasswordHasher, PasswordVerifier, phc::PasswordHash},
};

// ─── 1. Polisi kata laluan (NIST SP 800-63B rev 4) ───────────────

const PANJANG_MIN: usize = 15; // faktor tunggal: minimum 15 aksara
const PANJANG_MAKS: usize = 128; // NIST: benarkan sekurang-kurangnya 64; had atas mengehadkan kos hash
const SENARAI_SEKAT: [&str; 4] = ["password1234567", "123456789012345", "qwertyuiopasdfg", "selamatdatang123"];

/// Tiada peraturan komposisi (huruf besar/digit/simbol): NIST melarangnya.
fn semak_kata_laluan(kata: &str, nama_pengguna: &str) -> Result<(), &'static str> {
    // Tugasan 1: panjang (aksara!) 15–128, bukan dalam SENARAI_SEKAT, tidak mengandungi nama pengguna
    let _ = (kata, nama_pengguna, PANJANG_MIN, PANJANG_MAKS, SENARAI_SEKAT);
    todo!()
}

// ─── 2. Hash dan sahkan dengan Argon2id ──────────────────────────

fn hash(kata: &str) -> String {
    Argon2::default().hash_password(kata.as_bytes()).expect("hash").to_string()
}

fn sahkan(kata: &str, hash_phc: &str) -> bool {
    match PasswordHash::new(hash_phc) {
        Ok(h) => Argon2::default().verify_password(kata.as_bytes(), &h).is_ok(),
        Err(_) => false, // hash rosak dalam DB: anggap gagal, dan log di tempat lain
    }
}

// ─── 3. Pengawal log masuk: dua kaunter dengan tempoh ────────────

const HAD_IP: u32 = 5; // setiap (nama, ip)
const HAD_AKAUN: u32 = 10; // setiap nama, dari semua IP
const TEMPOH_SAAT: u64 = 15 * 60;

type Tetingkap = (u32, u64); // (bilangan cubaan, masa cubaan PERTAMA)

#[derive(Default)]
struct PengawalLogMasuk {
    ikut_ip: HashMap<(String, String), Tetingkap>,
    ikut_akaun: HashMap<String, Tetingkap>,
}

#[derive(Debug, PartialEq)]
enum Keputusan {
    Dibenarkan,
    Dikunci { saat_lagi: u64 },
}

/// " Aminah " dan "aminah" ialah akaun yang sama, jadi mesti berkongsi kaunter.
fn normal(nama: &str) -> String {
    nama.trim().to_lowercase()
}

impl PengawalLogMasuk {
    /// Panggil SEBELUM menyemak kata laluan: `Dibenarkan` bermakna cubaan ini sudah dikira.
    fn cuba(&mut self, nama: &str, ip: &str, sekarang: u64) -> Keputusan {
        // Tugasan 2: tetingkap tamat → mula semula; semak KEDUA-DUA kaunter; baru tambah kedua-duanya
        let _ = (normal(nama), ip, sekarang, &self.ikut_ip, &self.ikut_akaun);
        let _ = (HAD_IP, HAD_AKAUN, TEMPOH_SAAT, Keputusan::Dibenarkan, Keputusan::Dikunci { saat_lagi: 0 });
        todo!()
    }

    /// Panggil selepas kata laluan betul.
    fn rekod_berjaya(&mut self, nama: &str, ip: &str) {
        // Tugasan 3: buang rekod daripada KEDUA-DUA kaunter
        let _ = (nama, ip);
        todo!()
    }
}

// ─── 4. Nama fail daripada pengguna: senarai dibenarkan ──────────

fn nama_fail_selamat(input: &str) -> Option<String> {
    // Tugasan 4: senarai DIBENARKAN (huruf/digit ASCII, . _ -), bukan senarai larangan
    let _ = input;
    todo!()
}

// ─── 5. Potong teks ikut aksara (tidak panic pada UTF-8) ─────────

fn potong_selamat(teks: &str, maks_aksara: usize) -> &str {
    // Tugasan 5: potong ikut aksara, bukan bait (petunjuk: char_indices)
    let _ = (teks, maks_aksara);
    todo!()
}

fn main() {
    println!("== Polisi kata laluan (pengguna: aminah)");
    for k in ["Ab1!", "password1234567", "aminah-suka-kopi-panas", "kuda biru makan rumput petang"] {
        println!("  {k:<32} → {:?}", semak_kata_laluan(k, "aminah"));
    }

    println!("== Argon2id");
    let h = hash("kuda biru makan rumput petang");
    let awalan: String = h.split('$').take(4).collect::<Vec<_>>().join("$");
    println!("  awalan hash  : {awalan}$…");
    println!("  hash berbeza setiap kali (garam rawak)? {}", h != hash("kuda biru makan rumput petang"));
    println!("  kata betul   : {}", sahkan("kuda biru makan rumput petang", &h));
    println!("  kata salah   : {}", sahkan("kuda biru makan rumput pagi", &h));

    println!("== Pengawal log masuk (5 setiap IP, 10 setiap akaun, 15 minit)");
    let mut p = PengawalLogMasuk::default();
    for t in [0, 10, 20, 30, 40] {
        p.cuba("aminah", "198.51.100.7", t);
    }
    println!("  t=50s   IP penyerang        : {:?}", p.cuba("aminah", "198.51.100.7", 50));
    println!("  t=50s   IP pengguna         : {:?}", p.cuba("aminah", "203.0.113.9", 50));
    p.rekod_berjaya("aminah", "203.0.113.9");

    let lepas = (1..=100).filter(|n| p.cuba("aminah", &format!("192.0.2.{n}"), 60) == Keputusan::Dibenarkan).count();
    println!("  t=60s   100 IP, satu akaun  : {lepas} cubaan dibenarkan");
    println!("  t=70s   IP pengguna         : {:?}", p.cuba("aminah", "203.0.113.9", 70));
    println!("  t=960s  IP pengguna         : {:?}", p.cuba("aminah", "203.0.113.9", 960));

    println!("== Nama fail");
    for n in ["laporan-2026.pdf", "../../etc/passwd", "....//rahsia", ".env", "gambar saya.png"] {
        println!("  {n:<18} → {:?}", nama_fail_selamat(n));
    }

    println!("== Potong teks");
    println!("  {:?}", potong_selamat("Café ☕ Kota Bharu", 6));
}
```

**Tugasan:**

1. `semak_kata_laluan`: panjang dalam **aksara** antara `PANJANG_MIN` dan `PANJANG_MAKS`; tolak kalau
   ada dalam `SENARAI_SEKAT` (tanpa mengira huruf besar/kecil) atau mengandungi nama pengguna. **Jangan**
   tambah peraturan komposisi.
2. `PengawalLogMasuk::cuba`: ambil rekod `(nama, ip)` dan rekod `nama` (guna `normal`). Tetingkap yang
   berumur `TEMPOH_SAAT` atau lebih bermula semula. Kalau **mana-mana** kaunter sudah sampai hadnya,
   pulangkan `Dikunci` dengan baki saat yang lebih lama, **tanpa** menambah apa-apa. Kalau tidak,
   tambah kedua-duanya dan pulangkan `Dibenarkan`.
3. `rekod_berjaya`: buang rekod daripada kedua-dua kaunter.
4. `nama_fail_selamat`: senarai dibenarkan (huruf/digit ASCII, `.`, `_`, `-`), tiada titik di awal,
   tiada `..`, maksimum 100 aksara.
5. `potong_selamat`: `char_indices().nth(maks_aksara)`.

**Output yang dijangka:**

```text
== Polisi kata laluan (pengguna: aminah)
  Ab1!                             → Err("terlalu pendek (minimum 15 aksara)")
  password1234567                  → Err("terlalu biasa atau pernah bocor")
  aminah-suka-kopi-panas           → Err("mengandungi nama pengguna")
  kuda biru makan rumput petang    → Ok(())
== Argon2id
  awalan hash  : $argon2id$v=19$m=19456,t=2,p=1$…
  hash berbeza setiap kali (garam rawak)? true
  kata betul   : true
  kata salah   : false
== Pengawal log masuk (5 setiap IP, 10 setiap akaun, 15 minit)
  t=50s   IP penyerang        : Dikunci { saat_lagi: 850 }
  t=50s   IP pengguna         : Dibenarkan
  t=60s   100 IP, satu akaun  : 10 cubaan dibenarkan
  t=70s   IP pengguna         : Dikunci { saat_lagi: 890 }
  t=960s  IP pengguna         : Dibenarkan
== Nama fail
  laporan-2026.pdf   → Some("laporan-2026.pdf")
  ../../etc/passwd   → None
  ....//rahsia       → None
  .env               → None
  gambar saya.png    → None
== Potong teks
  "Café ☕"
```

<details>
<summary>💡 Petunjuk 1 — kenapa `saat_lagi: 850`, bukan 890?</summary>

Tetingkap bermula pada cubaan **pertama** (t = 0 s), bukan yang terakhir. Pada t = 50 s, bakinya
900 − 50 = 850 saat. Kalau setiap cubaan memulakan semula jam, penyerang yang terus mengetuk boleh
memastikan akaun mangsa tidak pernah dibuka. Sebab yang sama: cubaan yang ditolak tidak mengubah apa-apa.

Pada t = 70 s, kaunter **akaun** yang menolak. Tetingkapnya bermula pada t = 60 s, kerana
`rekod_berjaya` pada t = 50 s telah mengosongkan yang lama.
</details>

<details>
<summary>💡 Petunjuk 2 — kenapa "gambar saya.png" ditolak?</summary>

Ruang tiada dalam senarai dibenarkan. Itu pilihan reka bentuk: lebih mudah menolak dan meminta
pengguna menamakan semula, atau menjana nama fail sendiri (cth. UUID) dan menyimpan nama asal dalam
DB, daripada cuba "membersihkan" input.
</details>

<details>
<summary>✅ Penyelesaian — lima fungsi</summary>

```rust,ignore
/// Tiada peraturan komposisi (huruf besar/digit/simbol): NIST melarangnya.
fn semak_kata_laluan(kata: &str, nama_pengguna: &str) -> Result<(), &'static str> {
    let aksara = kata.chars().count(); // aksara, bukan bait
    if aksara < PANJANG_MIN {
        return Err("terlalu pendek (minimum 15 aksara)");
    }
    if aksara > PANJANG_MAKS {
        return Err("terlalu panjang (maksimum 128 aksara)");
    }
    let kecil = kata.to_lowercase();
    if SENARAI_SEKAT.contains(&kecil.as_str()) {
        return Err("terlalu biasa atau pernah bocor");
    }
    if kecil.contains(&nama_pengguna.to_lowercase()) {
        return Err("mengandungi nama pengguna");
    }
    Ok(())
}

impl PengawalLogMasuk {
    /// Panggil SEBELUM menyemak kata laluan: `Dibenarkan` bermakna cubaan ini sudah dikira.
    fn cuba(&mut self, nama: &str, ip: &str, sekarang: u64) -> Keputusan {
        let nama = normal(nama);
        let satu_ip = self.ikut_ip.entry((nama.clone(), ip.to_string())).or_default();
        let akaun = self.ikut_akaun.entry(nama).or_default();

        let mut tunggu = 0;
        for (rekod, had) in [(&mut *satu_ip, HAD_IP), (&mut *akaun, HAD_AKAUN)] {
            let berlalu = sekarang.saturating_sub(rekod.1);
            if rekod.0 == 0 || berlalu >= TEMPOH_SAAT {
                *rekod = (0, sekarang); // cubaan pertama, atau tempoh tamat
            } else if rekod.0 >= had {
                tunggu = tunggu.max(TEMPOH_SAAT - berlalu);
            }
        }
        if tunggu > 0 {
            return Keputusan::Dikunci { saat_lagi: tunggu }; // tiada kaunter ditambah
        }
        satu_ip.0 += 1;
        akaun.0 += 1;
        Keputusan::Dibenarkan
    }

    /// Panggil selepas kata laluan betul.
    fn rekod_berjaya(&mut self, nama: &str, ip: &str) {
        let nama = normal(nama);
        self.ikut_akaun.remove(&nama);
        self.ikut_ip.remove(&(nama, ip.to_string()));
    }
}

fn nama_fail_selamat(input: &str) -> Option<String> {
    let ok = !input.is_empty()
        && input.chars().count() <= 100
        && !input.starts_with('.')
        && !input.contains("..")
        && input.chars().all(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-'));
    ok.then(|| input.to_string())
}

fn potong_selamat(teks: &str, maks_aksara: usize) -> &str {
    match teks.char_indices().nth(maks_aksara) {
        Some((i, _)) => &teks[..i],
        None => teks,
    }
}
```

Ujian (letak di hujung fail; jalankan dengan `cargo test`):

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::{Barrier, Mutex};

    #[test]
    fn tiada_peraturan_komposisi() {
        assert!(semak_kata_laluan("semua huruf kecil sahaja ok", "ali").is_ok());
    }

    /// Cuba `n` kali pada masa `t`; pulangkan berapa yang dibenarkan.
    fn ketuk(p: &mut PengawalLogMasuk, ip: &str, n: u32, t: u64) -> usize {
        (0..n).filter(|_| p.cuba("a", ip, t) == Keputusan::Dibenarkan).count()
    }

    #[test]
    fn kunci_tamat_walaupun_terus_diketuk() {
        let mut p = PengawalLogMasuk::default();
        for t in 0..TEMPOH_SAAT {
            p.cuba("a", "ip", t);
        }
        assert_eq!(p.cuba("a", "ip", TEMPOH_SAAT - 1), Keputusan::Dikunci { saat_lagi: 1 });
        assert_eq!(ketuk(&mut p, "ip", 20, TEMPOH_SAAT), 5); // tetingkap baharu, kuota penuh
    }

    #[test]
    fn satu_ip_tidak_mengunci_akaun() {
        let mut p = PengawalLogMasuk::default();
        assert_eq!(ketuk(&mut p, "penyerang", 100, 0), 5);
        assert_eq!(p.cuba("a", "pengguna", 1), Keputusan::Dibenarkan);
    }

    #[test]
    fn banyak_ip_berkongsi_had_akaun() {
        let mut p = PengawalLogMasuk::default();
        let lepas: usize = (0..100).map(|n| ketuk(&mut p, &format!("ip{n}"), 20, 0)).sum();
        assert_eq!(lepas, 10);
    }

    #[test]
    fn dua_puluh_permintaan_serentak() {
        let p = Mutex::new(PengawalLogMasuk::default());
        let semak_hash = Barrier::new(20);
        let lepas = std::thread::scope(|s| {
            let kerja: Vec<_> = (0..20)
                .map(|_| {
                    s.spawn(|| {
                        let k = p.lock().unwrap().cuba("a", "ip", 0); // kunci dilepaskan di sini
                        semak_hash.wait();
                        k == Keputusan::Dibenarkan
                    })
                })
                .collect();
            kerja.into_iter().map(|k| k.join().unwrap()).filter(|&ok| ok).count()
        });
        assert_eq!(lepas, 5);
    }

    #[test]
    fn berjaya_mengosongkan_kedua_dua_kaunter() {
        let mut p = PengawalLogMasuk::default();
        assert_eq!(ketuk(&mut p, "x", 5, 0) + ketuk(&mut p, "y", 5, 0), 10);
        p.rekod_berjaya(" A ", "x"); // nama dinormalkan
        assert_eq!(ketuk(&mut p, "x", 20, 1), 5);
        assert_eq!(ketuk(&mut p, "z", 20, 1), 5);
    }

    #[test]
    fn nama_yang_sama_berkongsi_kaunter() {
        let mut p = PengawalLogMasuk::default();
        assert_eq!(ketuk(&mut p, "ip", 5, 0), 5);
        assert!(matches!(p.cuba(" A ", "ip", 1), Keputusan::Dikunci { .. }));
    }

    #[test]
    fn dua_kaunter_penuh_ambil_yang_lebih_lama() {
        let mut p = PengawalLogMasuk::default();
        assert_eq!(ketuk(&mut p, "x", 5, 0) + ketuk(&mut p, "y", 5, 100), 10);
        // akaun dibuka pada t=900, tetapi (a, y) hanya pada t=1000
        assert_eq!(p.cuba("a", "y", 200), Keputusan::Dikunci { saat_lagi: 800 });
    }

    #[test]
    fn traversal_ditolak() {
        assert_eq!(nama_fail_selamat("....//x"), None);
        assert_eq!(nama_fail_selamat("ok_1.txt").as_deref(), Some("ok_1.txt"));
    }
}
```

`cargo test` → `9 passed`.

**Kenapa begini:**

- Polisi mengikut NIST: panjang dan senarai sekatan, tanpa komposisi.
- Dua kaunter: `(nama, ip)` menghentikan satu IP pada 5, jadi pengguna sebenar dari IP lain masih boleh
  masuk; `nama` menghentikan 100 IP pada 10. Harganya kelihatan pada baris t=70s: serangan dari banyak
  IP mengunci pengguna sebenar juga, tetapi untuk sementara.
- `cuba` menyemak **dan** mengira dalam satu panggilan `&mut self`, jadi tiada jurang untuk permintaan
  serentak. Tiada fungsi `semak` yang berasingan untuk disalah guna.
- Dalam server, letak pengawal dalam `Mutex` dan simpan keputusannya dahulu:
  `let k = p.lock().unwrap().cuba(…);`. `match p.lock().unwrap().cuba(…) { … }` memegang kunci sepanjang
  `match`, jadi semua log masuk beratur di belakang satu semakan Argon2.
- Nama yang tidak wujud pun mencipta rekod, jadi buang rekod yang tamat tempoh secara berkala
  (`retain`), dan hadkan panjang nama sebelum memanggil `cuba`.
- Dua nama yang dianggap sama oleh DB mesti berkongsi kaunter. *Collation* lalai MySQL 8
  (`utf8mb4_0900_ai_ci`) mengabaikan aksen, jadi `áminah` menemui baris `aminah` tetapi mendapat kaunter
  baharu di sini. Cara termudah: tolak nama yang mengandungi aksara di luar set yang anda benarkan
  (cth. ASCII) sebelum memanggil `cuba`.
- Masa dihantar sebagai parameter (`sekarang`), bukan dibaca daripada jam di dalam fungsi, supaya
  ujian boleh menguji "15 minit kemudian" tanpa menunggu.
- Senarai dibenarkan lebih mudah dibuktikan betul daripada senarai larangan.
</details>

## 🏆 Cabaran

1. **TOTP (2FA).** Tambah langkah kod 6 digit selepas kata laluan (crate `totp-rs`), dan kunci juga
   percubaan kod yang gagal.
2. **Senarai sekatan sebenar.** Muat senarai kata laluan bocor daripada fail ke `HashSet` semasa
   startup, dan ukur masa semakan.
3. **Token CSRF bertandatangan.** Laksanakan `HMAC(rahsia, id_sesi + rawak)` dengan crate `hmac` dan
   `sha2`, dan sahkan dengan `subtle::ConstantTimeEq`.
4. **Had kadar di belakang proxy.** Extractor `IpKlien` yang membaca `X-Forwarded-For` hanya bila
   `ConnectInfo` ialah `127.0.0.1`.
5. **Naik taraf parameter.** Selepas berjaya log masuk, kalau parameter dalam hash lama lebih lemah
   daripada semasa, hash semula kata laluan dan simpan.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`cargo add totp-rs`. Kod 6 digit hanya mempunyai sejuta kemungkinan, jadi pengawal percubaan ialah separuh daripada kerja ini:

```rust,ignore
use totp_rs::{Builder, Secret, Totp};

/// Setiap pengguna ada rahsianya sendiri, disimpan dalam DB dan ditunjukkan sekali sebagai kod QR.
fn totp(rahsia_base32: &str) -> Totp {
    let rahsia = Secret::try_from_base32(rahsia_base32).expect("base32");
    Builder::new().with_secret(rahsia).build().expect("rahsia terlalu pendek")
}

/// Panggil HANYA selepas kata laluan betul. `terakhir` = langkah masa terakhir yang diterima (dari DB).
fn semak_kod(
    p_kod: &mut PengawalLogMasuk, totp: &Totp, terakhir: &mut u64, nama: &str, kod: &str, sekarang: u64,
) -> Result<(), &'static str> {
    // `p_kod` ialah pengawal KEDUA, khas untuk kod. Tempah sebelum menyemak.
    if p_kod.cuba(nama, "", sekarang) != Keputusan::Dibenarkan {
        return Err("terlalu banyak percubaan");
    }
    match totp.check(kod, sekarang) {
        Some(langkah) if langkah > *terakhir => {
            *terakhir = langkah;
            p_kod.rekod_berjaya(nama, "");
            Ok(())
        }
        _ => Err("kod salah atau sudah digunakan"), // cubaan sudah dikira
    }
}
```

- **Pengawal sendiri.** Penyerang yang tahu kata laluan boleh mengulang langkah pertama dengan jayanya, dan `rekod_berjaya` membersihkan kaunternya. Dengan kaunter yang dikongsi, ia mendapat percubaan kod tanpa had. Jangan pula kongsi satu pengawal dengan kunci seperti `"aminah#totp"`: sesiapa boleh menaip nama itu pada borang log masuk dan mengunci langkah kod mangsa.
- **Tanpa IP.** Hanya orang yang tahu kata laluan sampai ke langkah ini, jadi orang luar tidak boleh mengunci akaun mangsa. Penyerang yang bertukar IP pula tidak mendapat lima percubaan baharu.
- **Satu kod, sekali guna.** `check` memulangkan nombor langkah masa, dan crate itu tidak mengingatinya untuk anda. Tanpa `langkah > *terakhir`, kod yang dilihat di bahu mangsa masih sah selama kira-kira seminit.
- Di antara dua langkah itu, simpan `menunggu_kod` dalam sesi, **bukan** identiti pengguna. Panggil `cycle_id()` dan simpan identiti hanya selepas `Ok(())`.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
use std::{collections::HashSet, fs, io};

fn muat_sekat(laluan: &str) -> io::Result<HashSet<String>> {
    let teks = String::from_utf8_lossy(&fs::read(laluan)?).to_lowercase();
    let panjang = |k: &&str| k.chars().count() >= PANJANG_MIN;
    Ok(teks.lines().map(str::trim).filter(panjang).map(String::from).collect())
}
```

`semak_kata_laluan` menerima satu parameter lagi, `sekat: &HashSet<String>`, dan semakannya menjadi `if sekat.contains(&kecil)`. Muatkan dalam `main` dan gunakan `?`: aplikasi yang tidak menemui senarainya patut gagal bermula, bukan berjalan tanpa semakan.

Masa satu semakan bagi kata laluan yang **tiada** dalam senarai, di komputer kami (`--release`):

| Baris | Muat | `HashSet` | `Vec` |
|---|---|---|---|
| 10,000 | 27 ms | 20–50 ns | 5–13 µs |
| 1,000,000 | 0.5 s | 24 ns | 6 ms |

Masa `HashSet` hampir tidak berubah apabila senarai membesar 100 kali. Masa `Vec` membesar bersamanya. Berbanding satu hash Argon2 (28 ms), semakan ini percuma.

- Senarai sebenar mengandungi bait yang bukan UTF-8. `from_utf8_lossy` meneruskan, sedangkan `read_to_string` memberi ralat.
- Kata yang lebih pendek daripada 15 aksara dibuang semasa memuat. Ia sudah ditolak oleh semakan panjang, dan membuangnya menjimatkan kebanyakan memori.

</details>

<details><summary>Jawapan 3</summary>

Crate `hmac`, `sha2`, `subtle`, `rand` dan `hex` sudah ada dalam `Cargo.toml` [Bahagian 1](#cargotoml-untuk-security).

```rust,ignore
use hmac::{Hmac, KeyInit, Mac};
use rand::Rng;
use sha2::Sha256;
use subtle::ConstantTimeEq;

fn tanda(rahsia: &[u8], id_sesi: &str, rawak: &str) -> String {
    let mut mac = Hmac::<Sha256>::new_from_slice(rahsia).expect("sebarang panjang diterima");
    mac.update(id_sesi.as_bytes());
    mac.update(b"!"); // pemisah: ("ab", "c") tidak sama dengan ("a", "bc")
    mac.update(rawak.as_bytes());
    hex::encode(mac.finalize().into_bytes())
}

pub fn jana_token(rahsia: &[u8], id_sesi: &str) -> String {
    let mut bait = [0u8; 16];
    rand::rng().fill_bytes(&mut bait);
    let rawak = hex::encode(bait);
    format!("{}.{rawak}", tanda(rahsia, id_sesi, &rawak))
}

pub fn token_sah(rahsia: &[u8], id_sesi: &str, token: &str) -> bool {
    let Some((mac, rawak)) = token.split_once('.') else { return false };
    tanda(rahsia, id_sesi, rawak).as_bytes().ct_eq(mac.as_bytes()).into()
}
```

```rust,ignore
#[test]
fn token_terikat_pada_sesi() {
    let r = b"kunci-ujian-32-bait-atau-lebih-ya";
    let t = jana_token(r, "sesi-A");
    assert!(token_sah(r, "sesi-A", &t));
    assert!(!token_sah(r, "sesi-B", &t)); // token penyerang sendiri tidak berguna
    assert!(!token_sah(b"kunci lain", "sesi-A", &t));
    assert!(!token_sah(r, "sesi-A", &t.replace('.', ".0")));
    assert!(!token_sah(r, "sesi-A", ""));
}
```

Tiada apa-apa perlu disimpan di pelayan: token itu membuktikan dirinya. ID sesi di dalam HMAC ialah bahagian yang penting. Tanpanya, penyerang mengambil token yang sah daripada sesinya **sendiri**, dan menggunakannya terhadap mangsa.

- Rahsia sekurang-kurangnya 32 bait rawak, dari [config](config_management.md#bab-4-rahsia-), dan sama bagi semua instans aplikasi.
- `cycle_id()` menukar ID sesi, jadi borang yang dibuka sebelum log masuk ditolak selepasnya. Jana token yang baharu bagi setiap halaman.
- `KeyInit` ialah import baharu dalam hmac 0.13. Tutorial untuk 0.12 hanya mengimport `Hmac` dan `Mac`.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
use axum::extract::{ConnectInfo, FromRequestParts};
use axum::http::{StatusCode, request::Parts};
use std::net::{IpAddr, SocketAddr};

struct IpKlien(IpAddr);

impl<S: Send + Sync> FromRequestParts<S> for IpKlien {
    type Rejection = StatusCode;

    async fn from_request_parts(bahagian: &mut Parts, _: &S) -> Result<Self, StatusCode> {
        let sambungan = bahagian.extensions.get::<ConnectInfo<SocketAddr>>();
        let ip = sambungan.ok_or(StatusCode::INTERNAL_SERVER_ERROR)?.0.ip().to_canonical();
        if !ip.is_loopback() {
            return Ok(IpKlien(ip)); // bukan proxy kita: abaikan header itu
        }
        let kepala = bahagian.headers.get_all("x-forwarded-for").iter().next_back();
        let terakhir = kepala
            .and_then(|v| v.to_str().ok())
            .and_then(|s| s.rsplit(',').next())
            .and_then(|s| s.trim().parse().ok());
        Ok(IpKlien(terakhir.unwrap_or(ip)))
    }
}
```

**Ambil nilai terakhir, bukan yang pertama.** nginx dengan `$proxy_add_x_forwarded_for` **menambah** IP klien di hujung header yang sudah ada:

```text
Penyerang menghantar : X-Forwarded-For: 1.2.3.4
nginx meneruskan     : X-Forwarded-For: 1.2.3.4, 203.0.113.9
```

Nilai pertama ditulis oleh penyerang. Jika anda menggunakannya, ia menukar nombor itu pada setiap permintaan, dan had kadar anda tidak pernah tercapai. Dengan dua proxy berturutan, nilai yang betul ialah yang kedua dari hujung.

- Jalankan pelayan dengan `app.into_make_service_with_connect_info::<SocketAddr>()`. Tanpanya, `ConnectInfo` tiada dan extractor ini memberi 500.
- Sesetengah proxy menulis `203.0.113.9:51234`. `parse` kepada `IpAddr` gagal, dan semua orang kembali berkongsi `127.0.0.1`. Log nilai yang gagal di-`parse`, dan semak satu permintaan sebenar selepas deploy.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
fn perlu_hash_semula(hash_phc: &str) -> bool {
    let Ok(h) = PasswordHash::new(hash_phc) else { return false };
    let Ok(lama) = argon2::Params::try_from(&h) else { return true };
    let argon = Argon2::default();
    let kini = argon.params();
    (lama.m_cost(), lama.t_cost(), lama.p_cost()) != (kini.m_cost(), kini.t_cost(), kini.p_cost())
}

/// `hash_db` mewakili lajur dalam jadual pengguna.
fn log_masuk(kata: &str, hash_db: &mut String) -> bool {
    if !sahkan(kata, hash_db) {
        return false;
    }
    if perlu_hash_semula(hash_db) {
        *hash_db = hash(kata);
    }
    true
}
```

Log masuk yang berjaya ialah satu-satunya saat anda memegang kata laluan sebenar. Hash lama tidak boleh dinaik taraf tanpanya.

- Kami membandingkan dengan `!=`, bukan "lebih lemah". 46 MiB dengan `t=1` dan 19 MiB dengan `t=2` kedua-duanya diterima OWASP, jadi tiada satu nombor yang menentukan siapa lebih kuat. Peraturan "ikut polisi semasa" lebih mudah diuji.
- `sahkan` membaca parameter daripada hash itu sendiri, jadi hash lama terus berfungsi sehingga pemiliknya log masuk.
- Dalam SQL: `UPDATE pengguna SET hash = ? WHERE id = ? AND hash = ?`, dengan hash lama sebagai syarat. Jika pengguna menukar kata laluannya pada saat yang sama, naik taraf ini tidak menimpanya.
- Jika `UPDATE` itu gagal, log dan teruskan. Pengguna sudah membuktikan dirinya.
- Akaun yang tidak pernah log masuk kekal dengan hash lama. Selepas beberapa bulan, paksa tetapan semula kata laluan bagi akaun itu.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Menurut NIST SP 800-63B rev 4, polisi mana yang **dilarang**?

- A) Minimum 15 aksara  B) Semak senarai kata laluan bocor
- C) Wajib sekurang-kurangnya satu simbol  D) Benarkan sehingga 64 aksara

<details><summary>Jawapan</summary>

**C.** "SHALL NOT impose other composition rules (e.g., requiring mixtures of different character
types)". A, B dan D ialah keperluan atau saranan NIST.
</details>

**2. Pilihan berganda.** Apa yang dilindungi oleh tandatangan JWT?

- A) Kerahsiaan claims  B) Claims tidak diubah  C) Kedua-duanya  D) Tiada

<details><summary>Jawapan</summary>

**B.** Payload hanya Base64; sesiapa boleh membacanya. Tandatangan memastikan ia tidak diubah
(output `diubah : Err("InvalidSignature")`).
</details>

**3. Ramal.** Dengan `Argon2::default()` dalam argon2 0.6, apakah awalan rentetan hash?

<details><summary>Jawapan (output sebenar)</summary>

`$argon2id$v=19$m=19456,t=2,p=1$` — Argon2id, versi 0x13 (19), 19 MiB, 2 laluan, 1 lorong, iaitu
konfigurasi minimum OWASP.
</details>

**4. Cari bug.** Kod ini daripada versi lama bab ini. Apa dua masalahnya?

```rust,ignore
pub struct PenghalangBruteForce {
    cuba:         Arc<dashmap::DashMap<String, u32>>,
    had_cuba:     u32,
    tempoh_kunci: std::time::Duration,
}

impl PenghalangBruteForce {
    pub fn rekod_gagal(&self, nama_pengguna: &str) -> bool {
        let mut rekod = self.cuba.entry(nama_pengguna.to_string()).or_insert(0);
        *rekod += 1;
        *rekod >= self.had_cuba
    }

    pub fn dikunci(&self, nama_pengguna: &str) -> bool {
        self.cuba.get(nama_pengguna).map(|v| *v >= self.had_cuba).unwrap_or(false)
    }
}
```

<details><summary>Jawapan</summary>

1. **`tempoh_kunci` tidak pernah digunakan**, jadi akaun dikunci selama-lamanya selepas `had_cuba`
   kegagalan. (Compiler sendiri memberi amaran bahawa medan itu tidak pernah dibaca.)
2. **`dikunci` dan `rekod_gagal` ialah dua panggilan berasingan**, dengan semakan hash di antaranya.
   20 permintaan serentak semuanya membaca "belum dikunci" sebelum mana-mana satu direkodkan.
   `DashMap` tidak membantu: setiap panggilan selamat, jurang di antaranya tidak. Lihat
   `PengawalLogMasuk::cuba` dalam makmal.

Mengira ikut nama itu sendiri **bukan** pepijat: ia satu-satunya kaunter yang menahan penyerang dengan
banyak IP. Tetapi bersendirian, satu IP boleh mengunci sesiapa, jadi pasangkan dengan kaunter `(nama, IP)`.
</details>

**5. Terangkan.** Kenapa `Sec-Fetch-Site: cross-site` boleh dipercayai untuk menolak CSRF, sedangkan
header `Referer` atau medan borang boleh dipalsukan?

<details><summary>Jawapan</summary>

Header `Sec-Fetch-*` ditetapkan oleh pelayar sendiri, dan JavaScript di laman penyerang tidak boleh
menetapkan atau mengubahnya untuk permintaan yang dihantar dari pelayar mangsa. Untuk pelayar lama yang
tidak menghantarnya, OWASP mewajibkan sandaran kepada semakan `Origin`.
</details>

**6. Senario.** Selepas deploy, semua ujian log masuk lulus tetapi pengguna melaporkan "Terlalu banyak
permintaan" pada waktu pagi. Apa yang anda semak?

<details><summary>Jawapan</summary>

Sumber IP untuk had kadar. Di belakang reverse proxy, `ConnectInfo` ialah IP proxy, jadi semua pengguna
berkongsi satu baldi (Ralat 5). Baca IP klien daripada header proxy yang dipercayai sahaja.
</details>

---

# 📌 Intipati

- Rust menghapuskan kelas pepijat **memori** dalam kod safe; pepijat **logik dan konfigurasi** tetap
  tanggungjawab anda.
- Kata laluan: Argon2id (lalai argon2 0.6 = minimum OWASP), polisi NIST (panjang ≥ 15, senarai
  sekatan, tiada komposisi, tiada tukar berkala).
- JWT: ditandatangani, **tidak** disulitkan; tetapkan algoritma; jsonwebtoken 12 perlukan feature backend.
- RBAC + semakan pemilik rekod (IDOR) pada setiap endpoint.
- CSRF: Fetch Metadata dengan sandaran Origin, kemudian token bertandatangan; `SameSite` sebagai tambahan.
- Had kadar: kenal pasti IP klien sebenar di belakang proxy; kunci akaun **dengan tempoh**, dengan
  dua kaunter (`(nama, IP)` dan nama), dan tempah cubaan **sebelum** menyemak kata laluan.
- Header: CSP, HSTS, `nosniff`, `frame-ancestors`; `X-XSS-Protection: 0`.
- Teks daripada pengguna: potong ikut aksara; nama fail dengan senarai dibenarkan.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Session Management](session_management.md) | Sesi pelayan, `cycle_id`, flag cookie |
| [Axum Guide](axum_guide.md) | Middleware, extractor, `AppError` |
| [Configuration Management](config_management.md) | Rahsia JWT dalam `SecretString` |
| [Askama](askama_guide.md) | Escape HTML automatik |
| [Prepared Statement](ps.md) dan [CRUD](crud.md) | SQL berparameter dengan SQLx |
| [Deployment](deployment.md) | Reverse proxy, IP klien, TLS |
| [Audit Trail & Logging](audit_trail_logging.md) | Log peristiwa keselamatan tanpa rahsia |

---

# 📋 Rujukan Pantas — Security Checklist

## Authentication

```
✔ Argon2id untuk hash kata laluan (bcrypt hanya untuk sistem lama; jangan MD5/SHA)
✔ Polisi NIST: ≥ 15 aksara, senarai sekatan, TIADA peraturan komposisi
✔ JWT dengan rahsia yang kuat (min 256 bit random)
✔ Token expire yang pendek (akses: 15-60 minit)
✔ Refresh token dengan rotation
✔ Token revocation (blacklist dalam Redis)
✔ Constant-time comparison untuk token
✗ JANGAN simpan kata laluan dalam plain text
✗ JANGAN log kata laluan atau token
```

## Authorization

```
✔ RBAC — definisikan peranan dan kebenaran dengan jelas
✔ Semak kebenaran di SETIAP endpoint
✔ IDOR prevention — pengguna hanya boleh akses data sendiri
✔ Principle of least privilege — bagi kebenaran minimum
✗ JANGAN bergantung pada ID dalam URL sahaja
✗ JANGAN bypass auth untuk "internal" endpoints
```

## Input & Output

```
✔ Validate SEMUA input (length, format, range, type)
✔ Parameterized queries untuk SEMUA database operations
✔ Escape HTML output (Askama buat ini automatik)
✔ Sanitize HTML yang trusted dengan ammonia
✔ Hadkan saiz upload fail
✔ Semak MIME type, bukan extension sahaja
✗ JANGAN trust data dari client
✗ JANGAN buat SQL dengan string concatenation
```

## Transport & Headers

```
✔ HTTPS sahaja dalam production
✔ HSTS header
✔ CSP header
✔ X-Frame-Options: DENY
✔ X-Content-Type-Options: nosniff
✔ X-XSS-Protection: 0 (atau jangan hantar)
✔ CSRF: Sec-Fetch-Site + sandaran Origin; token bertandatangan
✔ CORS — hadkan origins yang dibenarkan
✔ Buang header server/x-powered-by
✗ JANGAN cache response sensitif
```

## Rate Limiting

```
✔ Had kadar untuk semua endpoints
✔ Had kadar lebih ketat untuk login/register/reset
✔ Kunci akaun selepas N percubaan gagal — DENGAN tempoh, dua kaunter: (nama, IP) dan nama
✔ Kira percubaan SEBELUM menyemak kata laluan, bukan selepas ia gagal
✔ Di belakang proxy: IP klien daripada header proxy yang dipercayai sahaja
✔ Alert bila had kadar dilampaui
✔ Consider IP allowlist untuk admin endpoints
```

---

*Security bukan feature — ia adalah keperluan asas.*
*Defense in depth: setiap lapisan melindungi lapisan lain.*
*Asumsikan pengguna adalah adversary, data adalah sasaran.* 🦀
