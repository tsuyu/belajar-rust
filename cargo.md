# 📦 Cargo — Panduan Lengkap Package Manager Rust

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Mula di sini** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Tooling: Editor, fmt, clippy](tooling.md)
>
> 🎯 **Anda akan boleh:**
> - baca dan tulis `Cargo.toml`, dan terangkan beza syarat versi dengan versi tepat dalam `Cargo.lock`
> - tambah, kemas kini dan siasat dependency (`add`, `update`, `tree -i`)
> - guna feature untuk kod dan dependency pilihan
> - terangkan kenapa binaan dev dan release boleh memberi jawapan berbeza, dan ubah profile dengan selamat
> - bina workspace yang berkongsi versi, lint dan profile
>
> ➡️ **Seterusnya:** [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md) · 🔗 **Berkaitan:** [Modules & Struktur Projek](modules_project_structure.md), [Struktur Aplikasi](struktur_aplikasi.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `Cargo.toml`, `Cargo.lock`, versi, feature, profile, **workspace** dan publish.
> `check`/`fmt`/`clippy` harian → [Tooling](tooling.md); memecah kod kepada fail dan `lib.rs`/`main.rs` →
> [Modules & Struktur Projek](modules_project_structure.md); menulis ujian → [Unit Testing](unit_testing.md); pipeline penuh →
> [Deployment](deployment.md).
>
> Semua output daripada cargo 1.100.1, edition 2024, Windows. Laluan projek dipendekkan kepada `/projek/…` dan ditulis dengan `/`; di Linux dan
> macOS tiada `.exe`. Versi crate dalam output ialah versi pada hari bab ini ditulis (Disember 2026).
>
> 🧭 **Bacaan pertama?** Baca Bahagian 1 hingga 4 dan Bahagian 6, kemudian buat makmal. Bahagian 7, 8 dan 9 boleh ditunggu sehingga anda
> memerlukannya. Kod Rust dalam bab ini sengaja kecil; tidak mengapa jika anda belum faham setiap baris.

---

## 🎬 Senario: Enam Puluh Nasi Lemak

Kedai anda menerima tempahan melalui program kecil ini. Harga disimpan dalam sen.

```rust
fn jumlah(harga_sen: u16, kuantiti: u16) -> u16 {
    harga_sen * kuantiti
}

fn main() {
    // Kuantiti datang daripada baris perintah; 1 kalau tidak diberi
    let kuantiti: u16 = match std::env::args().nth(1) {
        Some(teks) => teks.parse().expect("kuantiti mesti nombor bulat"),
        None => 1,
    };

    let sen = jumlah(1250, kuantiti);
    println!("{kuantiti} nasi lemak: RM{}.{:02}", sen / 100, sen % 100);
}
```

Dua bungkus betul: `cargo run -- 2` mencetak `2 nasi lemak: RM25.00`. Kemudian sebuah pejabat menempah **60**. Jawapan yang betul ialah RM750.00.

Di laptop anda, `cargo run -- 60`:

```text
thread 'main' (12345) panicked at src/main.rs:2:5:
attempt to multiply with overflow
```

Di pelayan, yang dibina dengan `--release`, kod yang **sama**, `cargo run --release -- 60`:

```text
60 nasi lemak: RM94.64
```

Tiada ralat. Tiada amaran. Kedai rugi RM655.36, dan resitnya kelihatan biasa.

Tiada satu baris Rust pun berbeza antara dua binaan itu. Yang berbeza ialah **profile**: satu set tetapan Cargo. `u16` hanya boleh memegang
sehingga 65 535; profile `dev` menyemak had itu, profile `release` tidak. Satu baris dalam `Cargo.toml` mengubahnya:

```toml
[profile.release]
overflow-checks = true
```

Sekarang binaan release juga berhenti dengan panic, dan tidak mencetak harga yang salah. (Pembetulan sebenar ialah jenis yang lebih besar; lihat
[Cabaran](#-cabaran). Tetapi anda mahu **tahu** bila andaian anda salah.)

**`Cargo.toml` bukan kertas kerja. Ia sebahagian daripada program anda.**

## 🤔 Fikir Dulu

1. `serde = "1.0.197"`: adakah Cargo akan memasang tepat 1.0.197?
2. Anda memadam `Cargo.lock`. Projek masih compile. Apa yang mungkin berubah?
3. Anda menulis `[profile.release]` dalam `Cargo.toml` sebuah crate di dalam workspace. Adakah ia dipakai?
4. `cargo test --all-targets` hijau. Adakah semua ujian telah dijalankan?

<details>
<summary>💡 Petunjuk</summary>

1. Tidak: lihat [Cara Baca Versi](#semantic-versioning--cara-baca-versi).
2. Versi dependency: lihat [Cargo.lock](#cargolock--resit-yang-tepat).
3. Tidak, dan Cargo memberi amaran: lihat [Ralat 6](#ralat-6-profile-di-tempat-yang-salah).
4. Belum tentu: lihat [Doc Tests](#doc-tests).
</details>

## 🗺️ Visual: Dari Cargo.toml ke Program

```text
   ANDA TULIS                 CARGO KIRA                    CARGO HASILKAN
 ┌─────────────┐          ┌────────────────┐            ┌──────────────────────┐
 │ Cargo.toml  │ ───────► │  Cargo.lock    │ ─────────► │ target/debug/kedai   │  cargo build
 │  syarat     │ resolver │  versi TEPAT   │  rustc,    │ target/release/kedai │  cargo build --release
 │  "1.0"      │          │  1.0.230       │  satu kali │                      │
 └─────────────┘          └────────────────┘  setiap    └──────────────────────┘
 ┌─────────────┐                  ▲           crate               ▲
 │ src/*.rs    │ ─────────────────┼───────────────────────────────┤
 └─────────────┘             crates.io                      profile + feature
                         (dimuat turun sekali)          (bagaimana, dan bahagian mana)
```

Empat soalan, empat tempat: **apa** yang diperlukan (`Cargo.toml`), **versi mana** (`Cargo.lock`), **bagaimana** dibina (profile), **bahagian mana**
disertakan (feature).

## 🧾 Analogi: Resipi dan Resit

`Cargo.toml` ialah **resipi**: "tepung, apa-apa jenama baik". `Cargo.lock` ialah **resit** daripada kedai: jenama X, 1 kg, nombor kelompok 1.0.230.
Orang yang memasak dengan resipi sahaja mendapat kek yang *serupa*. Orang yang memasak dengan resit mendapat kek yang **sama**. Sebab itu resit
disimpan bersama resipi.

---

## Peta Pembelajaran

```text
Bahagian 1 → Projek baru: binary dan library
Bahagian 2 → Cargo.toml, versi, Cargo.lock, feature
Bahagian 3 → build, run, check
Bahagian 4 → Dependency: tambah, kemas kini, siasat
Bahagian 5 → Ujian: apa yang dijalankan oleh setiap perintah
Bahagian 6 → Profile
Bahagian 7 → Workspace                       (boleh langkau dahulu)
Bahagian 8 → Dokumentasi dan publish         (boleh langkau dahulu)
Bahagian 9 → Alat tambahan dan CI            (boleh langkau dahulu)
🧪         → Dari Salah ke Betul: 6 Ralat
🏗️         → Makmal: Kedai Kopi
```

---

# BAHAGIAN 1: Cargo Basics — Projek Baru 🚀

## Apa Itu Cargo?

Satu alat untuk kerja yang biasanya memerlukan beberapa alat: mengurus pakej, membina, menjalankan ujian, dan menjana dokumentasi.

| Bahasa | Alat yang setara |
|---|---|
| PHP | Composer (+ PHPUnit) |
| Node | npm, yarn, pnpm |
| Python | pip, poetry, uv |
| Java | Maven, Gradle |

Cargo dipasang bersama Rust. Belum ada? Ikut arahan di <https://rustup.rs> (pemasang `.exe` untuk Windows, skrip `sh` untuk Linux dan macOS), kemudian:

```bash
cargo --version
rustup update      # kemas kini Rust dan Cargo
```

## cargo new — Buat Projek Baru

```bash
cargo new kedai           # program (binary): src/main.rs
cargo new kira --lib      # pustaka (library): src/lib.rs
cargo init                # projek dalam folder semasa, bukan folder baru
```

| | Binary | Library |
|---|---|---|
| Fail punca | `src/main.rs` | `src/lib.rs` |
| `cargo run` | ya | tidak; tiada `main` |
| Digunakan oleh | manusia | crate lain, dan ujian |

Satu package boleh mempunyai kedua-duanya. Kenapa itu berguna: [Modules › lib.rs dan main.rs](modules_project_structure.md).

`cargo new` juga mencipta repo Git dan `.gitignore` yang mengandungi `/target`, melainkan anda sudah berada di dalam repo.

## Struktur Projek Standard

```text
kedai/
├── Cargo.toml        ← anda tulis
├── Cargo.lock        ← Cargo tulis; COMMIT
├── .gitignore        ← mengandungi /target
├── src/
│   ├── main.rs       ← binary "kedai"
│   ├── lib.rs        ← library (pilihan)
│   └── bin/
│       └── semak.rs  ← binary kedua, "semak" (pilihan)
├── tests/            ← integration test
├── examples/         ← cargo run --example nama
├── benches/          ← benchmark
└── target/           ← hasil binaan; JANGAN commit, selamat dipadam
```

Cargo mengenali fail-fail ini daripada **tempatnya**. Anda tidak perlu menyenaraikan `src/bin/semak.rs` dalam `Cargo.toml`.

## 🧠 Brain Teaser #1

Rakan anda mengklon repo anda, menjalankan `cargo build`, dan mendapat ralat dalam sebuah dependency. Di mesin anda ia berjaya. Kod sama, Rust sama.
`.gitignore` anda mengandungi `Cargo.lock`. Apa yang berlaku?

<details>
<summary>👀 Jawapan</summary>

Tanpa `Cargo.lock`, Cargo di mesin rakan anda memilih versi **terbaru** yang memenuhi `Cargo.toml` pada hari itu. Anda masih menggunakan versi
beberapa bulan lalu. Buang `Cargo.lock` daripada `.gitignore`, commit fail itu, dan kedua-dua mesin membina versi yang sama.
</details>

---

# BAHAGIAN 2: Cargo.toml — Fail Konfigurasi 📄

## Anatomy Cargo.toml

`cargo new` memberi enam baris. Ini versi yang sedikit lebih lengkap, dan ia sah seadanya:

**`Cargo.toml`**

```toml
[package]
name = "kedai"              # huruf kecil; sengkang dibenarkan
version = "0.1.0"           # MAJOR.MINOR.PATCH
edition = "2024"            # peraturan bahasa, bukan versi compiler
rust-version = "1.90"       # Rust paling lama yang anda sokong (pilihan)

[dependencies]              # masuk ke dalam program
serde_json = "1"

[dev-dependencies]          # ujian, contoh dan benchmark sahaja
tempfile = "3"

[features]                  # suis semasa membina
default = []
resit = []

[profile.release]           # cara cargo build --release membina
overflow-checks = true
```

| Jadual | Soalan yang dijawab | Lagi |
|---|---|---|
| `[package]` | Siapa crate ini? | medan untuk publish: [Bahagian 8](#publish-ke-cratesio) |
| `[dependencies]` | Apa yang diperlukan? | [Bentuk dependency](#bentuk-dependency) |
| `[dev-dependencies]` | Apa yang diperlukan untuk ujian sahaja? | kod biasa dalam `src/` **tidak** boleh menggunakannya |
| `[build-dependencies]` | Apa yang diperlukan oleh `build.rs`? | jarang; skrip yang berjalan sebelum compile |
| `[features]` | Bahagian mana yang pilihan? | [Feature](#feature--suis-semasa-membina) |
| `[profile.*]` | Bagaimana ia dibina? | [Bahagian 6](#bahagian-6-cargo-profiles-) |
| `[workspace]` | Crate mana yang duduk serumah? | [Bahagian 7](#bahagian-7-workspace-) |

**Satu kunci, sekali sahaja.** TOML menolak kunci berulang: `error: duplicate key`. Beza edition 2021 dan 2024: [Tooling › Bab 4](tooling.md).

Nama `kedai-teras` ditulis `kedai_teras` dalam kod Rust, kerana sengkang ialah tolak. Cargo menukarnya sendiri.

## Semantic Versioning — Cara Baca Versi

`MAJOR.MINOR.PATCH`: pecah keserasian, ciri baru, pembetulan. Nombor yang anda tulis ialah **syarat minimum**, bukan versi tepat.

| Anda tulis | Cargo terima | Nama |
|---|---|---|
| `"1"` | ≥1.0.0, <2.0.0 | caret (lalai) |
| `"1.0.197"` | ≥1.0.197, <2.0.0 | caret juga! |
| `"0.8"` | ≥0.8.0, <0.9.0 | caret; bagi `0.x`, nombor kedua bertindak sebagai MAJOR |
| `"~1.2"` | ≥1.2.0, <1.3.0 | tilde |
| `"=1.0.197"` | 1.0.197 sahaja | tepat |
| `">=1.2, <1.5"` | seperti ditulis | julat |

Buktinya, dengan `serde = "1.0.197"` dalam `Cargo.toml`, ini yang masuk ke `Cargo.lock`:

```text
name = "serde"
version = "1.0.230"
```

Dengan `serde = "=1.0.197"`:

```text
name = "serde"
version = "1.0.197"
```

Jarang ada sebab menulis `=`. Ketepatan ialah kerja `Cargo.lock`; `=` hanya menyukarkan crate lain yang memerlukan `serde` yang lebih baru.

## Cargo.lock — Resit yang Tepat

```text
[[package]]
name = "itoa"
version = "1.0.10"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "b1a46d1a171d865aa5f83f92695765caa047a9b4cbae2cbf37dbd613a793fd4c"
```

Selagi fail ini ada, `cargo build` menggunakan versi di dalamnya walaupun ada yang lebih baru. Hanya `cargo update` (atau perubahan pada `Cargo.toml`)
menggerakkannya. Checksum memastikan fail yang dimuat turun ialah fail yang sama.

**Commit atau tidak?** Commit. Itulah kelakuan `cargo new`, untuk binary **dan** library: `.gitignore` yang dijananya hanya mengandungi `/target`.

| Projek | Kesan `Cargo.lock` yang di-commit |
|---|---|
| Aplikasi | Laptop, CI dan pelayan membina versi yang sama |
| Library | CI anda stabil. Pengguna library anda **tidak** terkesan; mereka membaca `Cargo.toml` anda sahaja |

Nasihat lama "jangan commit `Cargo.lock` bagi library" masih banyak di internet. Dokumentasi Cargo sekarang menyerahkannya kepada keperluan anda, dengan commit
sebagai lalai.

## Bentuk Dependency

```toml
[dependencies]
serde_json = "1"                                        # dari crates.io
serde = { version = "1", features = ["derive"] }        # dengan feature
log = { version = "0.4", optional = true }              # hanya jika feature memintanya
json = { package = "serde_json", version = "1" }        # nama lain dalam kod anda
```

```toml
[dependencies]
kira = { path = "../kira" }                                          # folder di komputer anda
alat = { git = "https://example.com/alat.git", tag = "v1.2.0" }      # repo Git; juga branch = atau rev =
```

Bagi Git, gunakan `tag` atau `rev`. `branch` bermaksud "apa sahaja yang ada di hujung branch" setiap kali anda menjalankan `cargo update`.

## Feature — Suis Semasa Membina

Feature memutuskan **kod mana yang dikompil**. Ia bukan tetapan semasa program berjalan; untuk itu, lihat
[Configuration Management](config_management.md).

```rust,noplayground
fn main() {
    println!("Kedai dibuka");

    #[cfg(feature = "salam")]
    println!("Selamat datang!");
}
```

```toml
[features]
default = []          # yang hidup tanpa diminta
salam = []
```

| Perintah | Output |
|---|---|
| `cargo run` | `Kedai dibuka` |
| `cargo run --features salam` | `Kedai dibuka`, `Selamat datang!` |

**Feature + dependency pilihan** ialah kegunaan yang paling biasa. Crate yang berat tidak dikompil melainkan diminta:

**`pilih/Cargo.toml`**

```toml
[package]
name = "pilih"
version = "0.1.0"
edition = "2024"

[features]
default = []
json = ["dep:serde_json"]

[dependencies]
serde_json = { version = "1", optional = true }
```

`cargo tree` menunjukkan `pilih` seorang diri. `cargo tree --features json`:

```text
pilih v0.1.0 (/projek/pilih)
└── serde_json v1.0.157
    ├── itoa v1.0.19
    ├── memchr v2.8.4
    ├── serde_core v1.0.230
    └── zmij v1.0.23
```

**Dua peraturan:**

- Feature **menambah**, tidak membuang. Jika dua crate meminta `serde` dengan feature berlainan, Cargo membina satu `serde` dengan gabungannya. Jangan buat
  feature seperti `tanpa_log`.
- Salah eja `feature = "salm"` dalam kod memberi **amaran** `unexpected cfg condition value`, bukan ralat, dan baris itu hilang dengan senyap daripada
  program. Baca amaran.

---

# BAHAGIAN 3: Build, Run & Check ⚙️

## Perintah Asas

```bash
cargo check                 # semak sahaja; tiada program dihasilkan
cargo build                 # target/debug/kedai
cargo build --release       # target/release/kedai
cargo run                   # build, kemudian jalankan
cargo run -- 60             # 60 dihantar kepada PROGRAM anda
cargo run --bin semak       # pilih binary, jika ada lebih daripada satu
cargo clean                 # padam target/
```

**`--` memisahkan dua pembaca.** Sebelumnya untuk Cargo, selepasnya untuk program anda. Tanpa `--`:

```text
error: unexpected argument '--kuantiti' found

  tip: to pass '--kuantiti' as a value, use '-- --kuantiti'
```

**Hanya yang berubah dikompil semula.** Jalankan `cargo build` dua kali; kali kedua hanya ada baris `Finished`.

## cargo check vs cargo build

| | `cargo check` | `cargo build` |
|---|---|---|
| Jenis, borrow checker, kebanyakan ralat | ya | ya |
| Menjana kod mesin dan memautkannya (*link*) | tidak | ya |
| Menghasilkan program | tidak | ya |
| Bila | setiap kali anda menyimpan fail | bila anda mahu menjalankannya |

`check` lebih cepat kerana ia melangkau langkah yang mahal. Berapa kali lebih cepat bergantung pada projek; ukur dengan `cargo build --timings`, yang
menulis laporan HTML bagi setiap crate.

## Build dengan Features

```bash
cargo build --features "json,resit"
cargo build --all-features
cargo build --no-default-features
cargo build --no-default-features --features json
```

Dalam CI, semak sekurang-kurangnya `--all-features` dan `--no-default-features`. Kod di sebalik feature yang mati tidak diperiksa sepenuhnya.

## Build untuk OS Lain

```bash
rustup target add x86_64-unknown-linux-musl
cargo check --target x86_64-unknown-linux-musl
```

Bagi projek yang semuanya Rust, `check` berjaya tanpa alat tambahan. (Dependency yang membina kod C, seperti `libsqlite3-sys` dengan `bundled`, sudah
gagal di sini kerana ia mencari compiler C bagi OS sasaran.) `build` pula sentiasa memerlukan **linker** bagi OS sasaran. Di Windows tanpa linker itu:

```text
error: linker `cc` not found
```

Cara paling mudah: bina di mesin yang sama OS dengan pelayan, biasanya runner CI. Lihat [Deployment](deployment.md).

## 🧠 Brain Teaser #2

Program anda mengambil 40 saat di laptop. Rakan menjalankan kod yang sama dan siap dalam 2 saat. Sebelum menulis semula algoritma, soalan apa yang anda tanya?

<details>
<summary>👀 Jawapan</summary>

"Anda guna `--release`?" `cargo run` membina tanpa optimasi (`opt-level = 0`). Kelajuan binaan debug tidak memberitahu apa-apa tentang kelajuan sebenar.
Mengukur dengan betul: [Benchmarking](benchmarking.md).
</details>

---

# BAHAGIAN 4: Dependencies — Urus Crates 📚

## cargo add & cargo remove

Kedua-duanya terbina dalam Cargo. Tidak perlu memasang apa-apa.

```bash
cargo add serde --features derive
cargo add serde_json
cargo add tempfile --dev
cargo add log --optional
cargo add kira --path ../kira
cargo remove serde_json
```

`cargo add` memilih versi terbaru dan menunjukkan feature yang ada:

```text
      Adding serde v1.0.230 to dependencies
             Features:
             + derive
             + serde_derive
             + std
             - alloc
             - rc
             - unstable
```

`+` hidup, `-` mati.

**Tidak digunakan?** Cargo sekarang memberitahu anda:

```text
warning: unused dependency `itoa`
 --> Cargo.toml:7:1
  |
7 | itoa = "1"
  | ^^^^^^^^^^
  |
  = note: `cargo::unused_dependencies` is set to `warn` by default
help: consider removing the dependency on `itoa`
```

## cargo update — Bergerak dalam Had

```bash
cargo update                              # semua, dalam had Cargo.toml
cargo update itoa                         # satu crate
cargo update itoa --precise 1.0.10        # ke versi tertentu, juga ke belakang
cargo update --dry-run                    # tunjuk sahaja
```

```text
    Updating itoa v1.0.10 -> v1.0.19
warning: not updating lockfile due to dry run
```

`cargo update` tidak akan melepasi MAJOR. Untuk ke versi 2, ubah `Cargo.toml` (`cargo add nama@2`) dan baca CHANGELOG crate itu.

## cargo tree — Faham Dependency Graph

Dua baris dalam `Cargo.toml` (`serde` dengan `derive`, dan `serde_json`):

```text
pokok v0.1.0 (/projek/pokok)
├── serde v1.0.230
│   ├── serde_core v1.0.230
│   └── serde_derive v1.0.230 (proc-macro)
│       ├── proc-macro2 v1.0.107
│       │   └── unicode-ident v1.0.27
│       ├── quote v1.0.47
│       │   └── proc-macro2 v1.0.107 (*)
│       └── syn v3.0.10
│           ├── proc-macro2 v1.0.107 (*)
│           ├── quote v1.0.47 (*)
│           └── unicode-ident v1.0.27
└── serde_json v1.0.157
    ├── itoa v1.0.19
    ├── memchr v2.8.4
    ├── serde_core v1.0.230
    └── zmij v1.0.23
```

`(*)` bermaksud "sudah ditunjukkan di atas"; ia **bukan** salinan kedua.

"**Siapa** yang membawa `itoa` masuk?" Balikkan pokok dengan `-i`: `cargo tree -i itoa`

```text
itoa v1.0.19
└── serde_json v1.0.157
    └── pokok v0.1.0 (/projek/pokok)
```

"Ada crate dengan **dua versi**?" `cargo tree -d`:

```text
itoa v0.4.8
└── satu v0.1.0 (/projek/dv/satu)

itoa v1.0.19
└── dua v0.1.0 (/projek/dv/dua)
```

Ini sah: 0.4 dan 1 tidak serasi, jadi Cargo membina kedua-duanya. Harganya ialah masa compile, dan jenis daripada satu versi tidak boleh diberi kepada
versi yang lain.

## Cari Crates yang Betul

| Keperluan | Crate | Bab |
|---|---|---|
| JSON, TOML | `serde`, `serde_json` | [Serde](serde.md) |
| Ralat | `thiserror`, `anyhow` | [Error Handling](error_handling.md) |
| Async | `tokio` | [Async](async.md) |
| Web | `axum`, `actix-web` | [Axum](axum_guide.md), [Actix](actix_web_guide.md) |
| Pangkalan data | `sqlx` | [CRUD](crud.md) |
| Log | `tracing`, `log` | [Audit Trail & Logging](audit_trail_logging.md) |
| Tarikh | `chrono` | [Date & Time](datetime_timezone.md) |
| CSV | `csv` | [CSV](csv_manipulation.md) |

Versi sengaja tidak disenaraikan: ia lapuk dengan cepat. Biar `cargo add` memilih, dan baca <https://docs.rs> bagi versi itu.

Sebelum menambah crate, tanya tiga soalan: bila keluaran terakhirnya, berapa banyak dependency yang dibawanya (`cargo tree`), dan **adakah ejaannya
betul**? Crate dengan nama yang hampir sama dengan crate popular pernah digunakan untuk menyebarkan kod jahat, dan `build.rs` atau proc-macro berjalan di
komputer anda **semasa compile**. `cargo info nama` menunjukkan repo dan lesennya.

---

# BAHAGIAN 5: Tests dengan Cargo 🧪

Cara **menulis** ujian ada dalam [Unit Testing](unit_testing.md). Di sini: apa yang dijalankan oleh setiap perintah.

## cargo test

| Perintah | Unit (`src/`) | Integration (`tests/`) | Doc |
|---|---|---|---|
| `cargo test` | ✔ | ✔ | ✔ |
| `cargo test --lib` | ✔ (library) | | |
| `cargo test --bins` | ✔ (binary) | | |
| `cargo test --test luar` | | `tests/luar.rs` | |
| `cargo test --doc` | | | ✔ |
| `cargo test --all-targets` | ✔ | ✔ | **✗** |

```bash
cargo test dua_nasi                # hanya ujian yang namanya mengandungi "dua_nasi"
cargo test -- --nocapture          # tunjuk println! bagi ujian yang lulus juga
cargo test -- --test-threads=1     # satu demi satu
cargo test -- --ignored            # hanya yang bertanda #[ignore]
```

`cargo test --lib` pada projek yang hanya ada `main.rs` gagal: ``error: no library targets found in package `bb` ``. Guna `cargo test` atau `--bins`.

## Doc Tests

Contoh kod dalam ulasan `///` dikompil dan **dijalankan** oleh `cargo test`:

```rust,noplayground
/// Tambah dua nombor.
///
/// ```
/// assert_eq!(alltg::tambah(2, 2), 5);
/// ```
pub fn tambah(a: i32, b: i32) -> i32 {
    a + b
}
```

Dokumentasi ini berbohong. `cargo test --all-targets` lulus, kerana doc test bukan "target". `cargo test` menangkapnya:

```text
test src/lib.rs - tambah (line 3) ... FAILED
```

```text
assertion `left == right` failed
  left: 4
 right: 5
```

**Dalam CI, guna `cargo test`.** Doc test hanya berjalan bagi **library**; contoh dalam ulasan `main.rs` tidak diuji.

---

# BAHAGIAN 6: Cargo Profiles ⚡

## Dua Profile yang Anda Sudah Guna

Profile ialah satu set tetapan compiler. Inilah **lalai** Cargo; anda tidak perlu menulisnya:

| Tetapan | `dev` | `release` | Maksud |
|---|---|---|---|
| `opt-level` | `0` | `3` | tahap optimasi |
| `debug` | `true` | `false` | maklumat untuk debugger dan nombor baris |
| `overflow-checks` | `true` | **`false`** | panic bila nombor melebihi had |
| `debug-assertions` | `true` | `false` | `debug_assert!` dijalankan |
| `incremental` | `true` | `false` | simpan kerja separuh untuk binaan seterusnya |
| `codegen-units` | `256` | `16` | lebih banyak = compile lebih selari, optimasi kurang |
| `lto` | `false` | `false` | optimasi merentas crate |
| `strip` | `"none"` | `"none"` | buang simbol daripada program |
| `panic` | `"unwind"` | `"unwind"` | `"abort"` = berhenti serta-merta |

`cargo test` menggunakan profile `test` (mewarisi `dev`). `cargo bench` menggunakan `bench` (mewarisi `release`).

Senario di awal bab ialah baris ketiga jadual ini.

## Ubah Profile

Tulis **hanya** yang anda ubah:

```toml
[profile.release]
overflow-checks = true      # harga salah lebih teruk daripada program berhenti

[profile.pelayan]           # profile anda sendiri
inherits = "release"
lto = true
codegen-units = 1
strip = true
```

`cargo build --profile pelayan` menulis ke `target/pelayan/`. Program JSON kecil yang sama, di mesin penulis:

| Binaan | Saiz program | Masa binaan pertama |
|---|---|---|
| `cargo build --release` | 207 872 bait | 12.41 s |
| `cargo build --profile pelayan` | 187 392 bait | 17.92 s |

Lebih kecil, tetapi lebih lambat dibina. Angka anda akan berbeza. Bagi program yang mesti laju, ukur dahulu dengan [Benchmarking](benchmarking.md).

`panic = "abort"` mengecilkan program lagi, tetapi satu panic menghentikan **seluruh** proses. Bagi server, itu bermaksud satu permintaan yang rosak
menjatuhkan semua pengguna. Fikir dahulu.

## Override Profile untuk Dependency

Projek anda lambat dalam mod debug kerana satu crate berat? Optimakan crate itu sahaja:

```toml
[profile.dev.package."*"]        # semua dependency, bukan kod anda
opt-level = 2

[profile.dev.package.serde_json] # satu crate
opt-level = 3
```

Binaan pertama lebih lama; selepas itu, kod anda masih cepat dikompil. `panic`, `lto` dan `rpath` tidak boleh ditetapkan bagi satu package.

---

# BAHAGIAN 7: Workspace 🏢

> **Ini halaman canonical untuk workspace.** Bab lain — [Modules & Struktur Projek](modules_project_structure.md#bab-8-workspace--projek-besar-) dan [Struktur Aplikasi](struktur_aplikasi.md#struktur-4-workspace-besar-) — memaut ke sini dan tidak menerangkan semula.

## Apa Itu Workspace?

Beberapa crate dalam satu repo, dengan satu `Cargo.lock` dan satu `target/`.

```text
kedai-besar/
├── Cargo.toml            ← [workspace]; tiada [package]
├── Cargo.lock            ← satu untuk semua
├── target/               ← satu untuk semua
└── crates/
    ├── kedai-teras/      ← library: jenis dan peraturan
    ├── kedai-api/        ← binary, guna kedai-teras
    └── kedai-cli/        ← binary, guna kedai-teras
```

| Dikongsi | Milik setiap crate |
|---|---|
| `Cargo.lock`, `target/`, `[profile.*]` | nama, `src/`, `[dependencies]` |
| **Jika diminta:** versi dependency, lint, medan `[package]` | |

**Bila?** Apabila dua program berkongsi kod, atau satu bahagian perlu dikeluarkan berasingan. Satu program kecil tidak memerlukannya; mulakan dengan module.

## Setup Workspace

Mulakan dengan root sahaja. `cargo new` di dalamnya mendaftarkan crate secara automatik, atau ditangkap oleh corak `crates/*` seperti di sini.

**`kedai-besar/Cargo.toml`**

```toml
[workspace]
resolver = "3"
members = ["crates/*"]

[workspace.package]
version = "0.1.0"
edition = "2024"

[workspace.dependencies]
serde = { version = "1", features = ["derive"] }
serde_json = "1"
kedai-teras = { path = "crates/kedai-teras" }

[workspace.lints.rust]
unused_must_use = "deny"

[workspace.lints.clippy]
unwrap_used = "warn"
```

```bash
cargo new crates/kedai-teras --lib --vcs none
cargo new crates/kedai-api --vcs none
cargo new crates/kedai-cli --vcs none
```

`--vcs none`: jangan cipta repo Git di dalam setiap crate.

**`resolver = "3"`** perlu ditulis kerana root ini tiada `edition` untuk memberitahu Cargo. Tanpanya:

```text
warning: virtual workspace defaulting to `resolver = "1"` despite one or more workspace members being on edition 2024 which implies `resolver = "3"`
```

## Workspace Cargo.toml — Lengkap

Root menulis versi **sekali**. Setiap ahli meminta dengan `workspace = true`:

**`kedai-besar/crates/kedai-teras/Cargo.toml`**

```toml
[package]
name = "kedai-teras"
version.workspace = true
edition.workspace = true

[dependencies]
serde.workspace = true

[lints]
workspace = true
```

**`kedai-besar/crates/kedai-api/Cargo.toml`**

```toml
[package]
name = "kedai-api"
version.workspace = true
edition.workspace = true

[dependencies]
kedai-teras.workspace = true
serde_json.workspace = true

[lints]
workspace = true
```

**`kedai-besar/crates/kedai-cli/Cargo.toml`**

```toml
[package]
name = "kedai-cli"
version.workspace = true
edition.workspace = true

[dependencies]
kedai-teras.workspace = true

[lints]
workspace = true
```

<details>
<summary>📄 Kod Rust bagi ketiga-tiga crate (jika anda mahu mencubanya)</summary>

**`kedai-besar/crates/kedai-teras/src/lib.rs`**

```rust,noplayground
use serde::Serialize;

#[derive(Serialize)]
pub struct Barang {
    pub nama: String,
    pub harga_sen: u32,
}

pub fn contoh() -> Barang {
    Barang {
        nama: String::from("Kopi"),
        harga_sen: 250,
    }
}
```

**`kedai-besar/crates/kedai-api/src/main.rs`**

```rust,ignore
fn main() {
    let barang = kedai_teras::contoh();
    let json = serde_json::to_string(&barang).expect("Barang sentiasa sah sebagai JSON");
    println!("{json}");
}
```

**`kedai-besar/crates/kedai-cli/src/main.rs`**

```rust,ignore
fn main() {
    let barang = kedai_teras::contoh();
    println!("{} — {} sen", barang.nama, barang.harga_sen);
}
```
</details>

**Empat perkara yang sering disalah faham:**

- `[workspace.dependencies]` hanya **senarai harga**. Tiada ahli mendapat apa-apa sehingga ia menulis `serde.workspace = true`.
- `[workspace.lints]` juga begitu: ahli tanpa `[lints] workspace = true` tidak diperiksa.
- `[profile.*]` sebaliknya: ia **mesti** di root, dan terpakai kepada semua ([Ralat 6](#ralat-6-profile-di-tempat-yang-salah)).
- `path` dalam root dikira dari root, bukan dari ahli.

## Perintah Workspace

```bash
cargo run -p kedai-api          # pilih satu crate
cargo test -p kedai-teras
cargo build --workspace         # semua
cargo test --workspace
cargo fmt --all
cargo tree --workspace --depth 1
```

`cargo run -p kedai-api` mencetak `{"nama":"Kopi","harga_sen":250}`, dan `cargo run -p kedai-cli` mencetak `Kopi — 250 sen`.

**`cargo build` tanpa bendera membina apa?** Bergantung pada tempat anda berdiri, dan pada root:

| Dijalankan dari | `cargo build` |
|---|---|
| root yang hanya ada `[workspace]` (*virtual*, seperti di atas) | semua ahli |
| root yang ada `[package]` **dan** `[workspace]` | package root sahaja (dan dependency-nya) |
| folder seorang ahli, contohnya `crates/kedai-cli` | ahli itu sahaja (dan dependency-nya) |

Dalam skrip dan CI, tulis `--workspace` supaya anda tidak perlu mengingatnya.

Dalam satu `cargo build --workspace`, `serde` dikompil sekali sahaja, walaupun dua ahli meminta feature yang berlainan: feature mereka digabungkan. Dua
kekecualian:

- Versi yang tidak serasi dibina berasingan, seperti [`cargo tree -d`](#cargo-tree--faham-dependency-graph) tadi.
- `-p` mengira feature untuk ahli **itu** sahaja. Dalam ujian kami, `cargo build -p dua` (yang meminta `serde` tanpa `derive`) mengkompil `serde` semula,
  walaupun seluruh workspace baru sahaja dibina.

## 🧠 Brain Teaser #3

Anda menambah `anyhow.workspace = true` dalam `kedai-api`, dan sekarang `cargo check -p kedai-cli` pun gagal. Kenapa, dan apa yang tertinggal?

<details>
<summary>👀 Jawapan</summary>

```text
  error inheriting `anyhow` from workspace root manifest's `workspace.dependencies.anyhow`

Caused by:
  `dependency.anyhow` was not found in `workspace.dependencies`
```

`anyhow` belum ada dalam `[workspace.dependencies]` di root. Cargo membaca **semua** `Cargo.toml` ahli sebelum membina apa-apa, jadi satu manifest yang
rosak menghentikan seluruh workspace.
</details>

---

# BAHAGIAN 8: Dokumentasi & Publish 📖

## Buat Dokumentasi

```bash
cargo doc --open                      # projek anda DAN semua dependency, versi tepat
cargo doc --no-deps --open            # projek anda sahaja
cargo doc --document-private-items    # termasuk item yang bukan pub
```

## Tulis Docs yang Baik

```rust,noplayground
//! Kiraan harga untuk kedai.        ← //! menerangkan fail atau crate INI

/// Jumlah harga dalam sen.          ← /// menerangkan item DI BAWAHNYA
///
/// # Panics
///
/// Panic jika jumlah melebihi `u16::MAX`, apabila `overflow-checks` hidup.
///
/// # Examples
///
/// ```
/// assert_eq!(kedai_teras::jumlah(250, 4), 1000);
/// ```
///
/// Lihat juga [`ringgit`].
pub fn jumlah(harga_sen: u16, kuantiti: u16) -> u16 {
    harga_sen * kuantiti
}
```

- Ayat pertama muncul dalam senarai; jadikan ia lengkap dan pendek.
- `# Examples`, `# Errors`, `# Panics` dan `# Safety` ialah tajuk yang lazim. Tulis yang berkenaan sahaja.
- ``[`ringgit`]`` menjadi pautan. `cargo doc` memberi amaran jika sasarannya tiada.
- Contoh dijalankan sebagai [doc test](#doc-tests), jadi ia tidak boleh lapuk dengan senyap.

## Publish ke crates.io

Kebanyakan projek **tidak** perlu diterbitkan. Bagi aplikasi, tulis `publish = false` dalam `[package]` supaya ia tidak boleh diterbitkan secara tidak
sengaja.

Untuk library:

```toml
[package]
name = "kira-harga"
version = "0.1.0"
edition = "2024"
description = "Kiraan harga dalam sen."      # wajib
license = "MIT OR Apache-2.0"                # wajib (atau license-file)
repository = "https://example.com/kira-harga"
readme = "README.md"
```

```bash
cargo package --list        # BACA senarai ini: inilah yang akan menjadi awam
cargo publish --dry-run     # bungkus dan bina, tanpa menghantar
cargo login                 # token daripada crates.io
cargo publish
```

**Baca senarai itu.** Jika `.env` wujud tetapi belum di-commit, Cargo menolak:

```text
error: 1 files in the working directory contain changes that were not yet committed into git:

.env

to proceed despite this and include the uncommitted changes, pass the `--allow-dirty` flag
```

Dua perkara menembusi perlindungan itu: `--allow-dirty`, dan `.env` yang **sudah** di-commit. Dalam kedua-dua keadaan:

```text
.cargo_vcs_info.json
.env
.gitignore
Cargo.lock
Cargo.toml
Cargo.toml.orig
src/lib.rs
```

`.env` akan diterbitkan bersama kata laluannya. ⚠️ Menambahnya ke `.gitignore` **tidak** cukup jika ia sudah di-commit: Git masih menjejakinya, dan ia kekal
dalam senarai. Buang juga daripada Git, kemudian commit:

```bash
git rm --cached .env
```

Fail itu kekal di komputer anda, tetapi versi lamanya masih ada dalam sejarah Git. Rahsia di dalamnya mesti ditukar.

- Versi yang sudah diterbitkan tidak boleh ditimpa. `cargo yank --version 0.1.0` menghalang projek **baru** daripada memilihnya, tetapi kodnya masih boleh
  dimuat turun. Rahsia yang bocor mesti **ditukar**; yank tidak menolong.
- Dependency `path` memerlukan `version` juga, kerana orang lain tiada folder anda: `all dependencies must have a version requirement specified when
  publishing`.
- `include` dan `exclude` serentak? `exclude` diabaikan, dengan amaran.

---

# BAHAGIAN 9: Cargo Tools & Plugins 🔧

## Tools Tambahan

`cargo install nama` membina sebuah **program** dan meletakkannya dalam folder `bin` Cargo. Ia tidak menyentuh `Cargo.toml` anda; untuk itu, `cargo add`.
Ia juga mengabaikan `Cargo.lock` program itu melainkan anda menulis `--locked`.

| Alat | Untuk |
|---|---|
| `cargo-watch`, `bacon` | jalankan `check` setiap kali fail disimpan |
| `cargo-nextest` | menjalankan ujian dengan lebih selari (tidak menjalankan doc test) |
| `cargo-audit` | dependency dengan kelemahan keselamatan yang diketahui |
| `cargo-deny` | lesen, crate terlarang, dan advisory |
| `cargo-edit` | `cargo upgrade`: naikkan versi dalam `Cargo.toml` (`add` dan `remove` sudah terbina) |
| `cargo-expand` | lihat kod yang dijana oleh macro |

```bash
cargo install cargo-audit --locked
cargo audit
```

`fmt` dan `clippy` harian: [Tooling](tooling.md). Flamegraph: [Benchmarking](benchmarking.md).

## rustfmt.toml — Konfigurasi Formatting

Kebanyakan projek tidak memerlukannya. Jika perlu, ini kunci yang stabil:

**`rustfmt.toml`**

```toml
max_width = 110                    # lalai 100
use_field_init_shorthand = true    # Barang { nama } dan bukan Barang { nama: nama }
newline_style = "Unix"
```

Banyak contoh di internet memakai `imports_granularity`, `group_imports` atau `wrap_comments`. Pada Rust stable, semuanya **diabaikan**:

```text
Warning: can't set `imports_granularity = Module`, unstable features are only available in nightly channel.
```

## clippy.toml — Konfigurasi Clippy

`clippy.toml` mengubah **had** sesuatu lint:

**`clippy.toml`**

```toml
too-many-arguments-threshold = 4    # lalai 7
```

```text
warning: this function has too many arguments (5/4)
```

Untuk **menghidupkan atau mematikan** lint, guna `[lints.clippy]` dalam `Cargo.toml`, atau `[workspace.lints.clippy]` seperti dalam Bahagian 7.

## CI/CD dengan Cargo

Lima perintah yang patut lulus sebelum kod digabungkan:

```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]

jobs:
  semak:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: rustup component add rustfmt clippy
      - run: cargo fmt --all --check
      - run: cargo clippy --workspace --all-targets --locked -- -D warnings
      - run: cargo test --workspace --locked
      - run: cargo check --workspace --all-features --locked
      - run: cargo check --workspace --no-default-features --locked
```

- `clippy --all-targets` memeriksa ujian dan contoh juga. `test` pula **tanpa** `--all-targets`, supaya doc test berjalan.
- `--locked` gagal jika `Cargo.lock` tidak sepadan, dan tidak mengubahnya secara senyap.

Cache, matriks OS, artifact dan deploy: [Deployment › Bab 5](deployment.md#bab-5-cicd-).

---

# 🔬 Di Bawah Tabir

1. **Cargo tidak mengkompil.** Ia menjalankan `rustc` sekali bagi setiap crate. `cargo build -v` menunjukkannya (dipendekkan):

   ```text
   Running `rustc --crate-name kedai --edition=2024 src/main.rs --crate-type bin --emit=dep-info,link … -C debuginfo=2 …`
   ```

   Setiap tetapan dalam `Cargo.toml` akhirnya menjadi bendera `rustc`: `edition`, profile (`-C …`), dan feature (`--cfg`).
2. **Resolver** membaca syarat daripada semua `Cargo.toml` dalam graf dan mencari satu set versi yang memuaskan semuanya. Hasilnya ialah `Cargo.lock`. Resolver 3
   (edition 2024) juga mengelak versi yang memerlukan Rust lebih baru daripada `rust-version` anda, jika ada pilihan.
3. **Cap jari.** Bagi setiap crate, Cargo menyimpan cap jari: fail sumber, versi, profile, feature, bendera. Sama? Langkau. Itulah sebabnya binaan kedua pantas, dan
   kenapa menukar feature mengkompil semula.
4. **`check` dan `build` berasingan.** Kedua-duanya menyimpan hasil yang berlainan, jadi `cargo build` pertama selepas `cargo check` masih perlu bekerja.
5. **`#[cfg(feature = "…")]` diputuskan sebelum pemeriksaan jenis.** Kod yang dimatikan tidak wujud dalam program; ia tidak memakan saiz atau masa.

---

# 🧪 Dari Salah ke Betul: 6 Ralat

## Ralat 1: nama jadual salah eja

```toml
[dependancies]
serde = "1"
```

```text
warning: Cargo.toml: unused manifest key: dependancies
warning: `e6` (manifest) generated 1 warning
    Checking e6 v0.1.0 (/projek/e6)
error[E0432]: unresolved import `serde`
 --> src/main.rs:1:5
  |
1 | use serde::Serialize;
  |     ^^^^^ use of unresolved module or unlinked crate `serde`
  |
  = help: if you wanted to use a crate named `serde`, use `cargo add serde` to add it to your `Cargo.toml`
```

**Kenapa:** jadual yang tidak dikenali diabaikan dengan **amaran** sahaja. Ralat merah di bawah menuding ke `main.rs`, tetapi puncanya ialah baris kuning
pertama. **Betulkan:** `[dependencies]`. Atau guna `cargo add` dan jangan menaipnya langsung.

## Ralat 2: feature yang tidak wujud

```toml
[dependencies]
serde = { version = "1", features = ["deriv"] }
```

```text
error: failed to select a version for `serde`.
    ... required by package `e1 v0.1.0 (/projek/e1)`
versions that meet the requirements `^1` are: 1.0.230, 1.0.228, 1.0.227, …

package `e1` depends on `serde` with feature `deriv` but `serde` does not have that feature.
help: there is a feature `derive` with a similar name
```

(Senarai versi yang sebenar beratus-ratus; ia dipotong di sini.) **Kenapa:** baris pertama bercakap tentang *versi*, jadi mudah mengejar benda yang salah. Punca
sebenar ada di **bawah**. **Betulkan:** `derive`. `cargo info serde` menyenaraikan feature.

## Ralat 3: binary mana?

`src/main.rs` dan `src/bin/semak.rs` wujud, dan anda menaip `cargo run`:

```text
error: `cargo run` could not determine which binary to run. Use the `--bin` option to specify a binary, or the `default-run` manifest key.
available binaries: e4, semak
```

**Betulkan:** `cargo run --bin semak`, atau tulis `default-run = "e4"` dalam `[package]`. Dalam workspace, `-p nama` biasanya cukup.

## Ralat 4: di folder yang salah

```text
error: could not find `Cargo.toml` in `/projek/kosong` or any parent directory
```

**Kenapa:** Cargo mencari di folder semasa dan ke **atas**, tidak pernah ke bawah. **Betulkan:** `cd kedai`. Ini sering berlaku sejurus selepas `cargo new`.

## Ralat 5: Cargo.lock tidak sepadan dalam CI

Anda menambah crate, commit `Cargo.toml`, dan terlupa `Cargo.lock`:

```text
error: cannot update the lock file /projek/pokok/Cargo.lock because --locked was passed to prevent this
```

**Kenapa:** `--locked` memang sepatutnya gagal di sini; CI tidak patut memilih versi untuk anda. **Betulkan:** jalankan `cargo check` di laptop, kemudian commit
`Cargo.toml` **dan** `Cargo.lock` bersama. Jangan buang `--locked`.

## Ralat 6: profile di tempat yang salah

`[profile.release] overflow-checks = true` ditulis dalam `kira/Cargo.toml`, sebuah **ahli** workspace. `cargo run --release -- 200`, untuk `200 + 100` dalam `u8`:

```text
warning: profiles for the non root package will be ignored, specify profiles at the workspace root:
package:   /projek/pm/kira/Cargo.toml
workspace: /projek/pm/Cargo.toml
```

```text
44
```

**Kenapa:** satu workspace, satu set profile. Tetapan keselamatan anda ada dalam fail, disemak dalam semakan kod, dan **tidak melakukan apa-apa**.
**Betulkan:** pindahkan ke `Cargo.toml` root; program kini panic seperti yang dimahukan.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`Cargo.lock` dipadam? | Ia dijana semula dengan versi **terbaru** yang dibenarkan. Dalam projek ujian, `itoa` melompat dari 1.0.10 ke 1.0.19. |
| …`target/` dipadam? | Tiada apa yang hilang. Binaan seterusnya bermula dari kosong. Ia boleh menjadi bergigabait dalam projek besar. |
| …`#[cfg(feature = "resit")]` ditulis tanpa `[features]`? | Compile dengan amaran `unexpected cfg condition value`; kod itu tidak pernah disertakan. |
| …dev-dependency digunakan dalam `src/lib.rs`? | E0433 dengan `cargo check`. Ia hanya wujud untuk ujian, contoh dan benchmark. |
| …dua crate memerlukan `itoa` 0.4 dan 1? | Kedua-duanya dibina. `cargo tree -d` menunjukkannya. |
| …projek dinamakan `test`? | `cargo new` menolak: `it conflicts with Rust's built-in test library`. |

---

# 🏗️ Makmal: Kedai Kopi

Program senario tadi akan dipecahkan kepada dua crate, diberi satu feature, dan dibuat selamat dalam binaan release. Kod Rust diberi siap. **Kerja anda ialah
`Cargo.toml` dan perintah.**

```text
kedai-kopi/
├── Cargo.toml          ← langkah 1 dan 5
├── teras/              ← library kedai-teras
└── kaunter/            ← binary kedai-kaunter
    └── Cargo.toml      ← langkah 3 dan 4
```

## Langkah 1 — Root

```bash
mkdir kedai-kopi
cd kedai-kopi
```

**`Cargo.toml`** (dalam `kedai-kopi/`)

```toml
[workspace]
resolver = "3"
```

Kemudian dua crate:

```bash
cargo new teras --lib --name kedai-teras --vcs none
cargo new kaunter --name kedai-kaunter --vcs none
```

Buka semula `Cargo.toml` root. Siapa yang menulis baris ketiga?

```text
members = ["kaunter","teras"]
```

## Langkah 2 — Kod Permulaan

Ganti kedua-dua fail ini:

**`teras/src/lib.rs`**

```rust,noplayground
/// Jumlah harga dalam sen.
///
/// ```
/// assert_eq!(kedai_teras::jumlah(250, 4), 1000);
/// ```
pub fn jumlah(harga_sen: u16, kuantiti: u16) -> u16 {
    harga_sen * kuantiti
}

/// Tukar sen kepada teks ringgit.
///
/// ```
/// assert_eq!(kedai_teras::ringgit(1005), "RM10.05");
/// ```
pub fn ringgit(sen: u16) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dua_nasi_lemak() {
        assert_eq!(ringgit(jumlah(1250, 2)), "RM25.00");
    }
}
```

**`kaunter/src/main.rs`**

```rust,ignore
use kedai_teras::{jumlah, ringgit};

fn main() {
    // Kuantiti datang daripada baris perintah; 1 kalau tidak diberi
    let kuantiti: u16 = match std::env::args().nth(1) {
        Some(teks) => teks.parse().expect("kuantiti mesti nombor bulat"),
        None => 1,
    };

    println!("{kuantiti} nasi lemak: {}", ringgit(jumlah(1250, kuantiti)));

    #[cfg(feature = "resit")]
    println!("Terima kasih. Sila datang lagi!");
}
```

Jalankan. Ia **patut** gagal:

```bash
cargo run -- 2
```

```text
error[E0432]: unresolved import `kedai_teras`
  = help: if you wanted to use a crate named `kedai_teras`, use `cargo add kedai_teras` to add it to your `Cargo.toml`
```

⚠️ Cadangan itu mencari `kedai_teras` di **crates.io**, bukan di folder sebelah, dan gagal: `could not be found in registry index`. Duduk dalam satu workspace
**tidak** bermaksud crate boleh saling menggunakan.

## Langkah 3 — Sambungkan

**Tugasan:** jadikan `kedai-teras` dependency kepada `kedai-kaunter`.

<details>
<summary>💡 Petunjuk</summary>

`cargo add` ada bendera `--path` untuk folder, dan `-p` untuk memilih crate mana yang menerimanya.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```bash
cargo add kedai-teras --path teras -p kedai-kaunter
```

Dalam `kaunter/Cargo.toml`:

```text
kedai-teras = { version = "0.1.0", path = "../teras" }
```

Cargo mengira sendiri `../teras`: laluan dari `kaunter/`, bukan dari root.
</details>

```bash
cargo run -- 2
```

```text
2 nasi lemak: RM25.00
```

Masih ada satu amaran: ``unexpected `cfg` condition value: `resit` ``. Itu langkah seterusnya.

## Langkah 4 — Feature

**Tugasan:** isytiharkan feature `resit`, **mati** secara lalai. Amaran mesti hilang.

<details>
<summary>💡 Petunjuk</summary>

Feature ini tidak menghidupkan apa-apa yang lain, jadi senarainya kosong. Letakkan ia dalam crate yang **menggunakan** `cfg` itu.
</details>

<details>
<summary>✅ Penyelesaian</summary>

**`kaunter/Cargo.toml`**

```toml
[package]
name = "kedai-kaunter"
version = "0.1.0"
edition = "2024"

[dependencies]
kedai-teras = { version = "0.1.0", path = "../teras" }

[features]
resit = []
```
</details>

```bash
cargo run --features resit -- 2
```

```text
2 nasi lemak: RM25.00
Terima kasih. Sila datang lagi!
```

## Langkah 5 — Release yang Jujur

Lihat bug itu dahulu:

```bash
cargo run --release -- 60
```

```text
60 nasi lemak: RM94.64
```

**Tugasan:** buat binaan release berhenti dan tidak mencetak harga yang salah. Fail `Cargo.toml` yang **mana**?

<details>
<summary>💡 Petunjuk</summary>

[Ralat 6](#ralat-6-profile-di-tempat-yang-salah).
</details>

<details>
<summary>✅ Penyelesaian</summary>

**`Cargo.toml`** (root)

```toml
[workspace]
resolver = "3"
members = ["kaunter", "teras"]

[profile.release]
overflow-checks = true
```
</details>

```bash
cargo run --release -- 60
```

```text
panicked at teras/src/lib.rs:7:5:
attempt to multiply with overflow
```

Sempadannya: 52 bungkus (65 000 sen) masih betul, 53 panic.

```bash
cargo run --release -- 52
```

```text
52 nasi lemak: RM650.00
```

## Langkah 6 — Semakan Akhir

```bash
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo tree -p kedai-kaunter
```

```text
test tests::dua_nasi_lemak ... ok
test teras/src/lib.rs - jumlah (line 3) ... ok
test teras/src/lib.rs - ringgit (line 12) ... ok
```

```text
kedai-kaunter v0.1.0 (/projek/kedai-kopi/kaunter)
└── kedai-teras v0.1.0 (/projek/kedai-kopi/teras)
```

Satu unit test, dua doc test, sifar amaran.

**Kenapa begini:**

- `kedai-teras` ialah library, jadi doc test-nya berjalan. Kiraan harga kini boleh dipakai oleh program kedua tanpa disalin.
- `overflow-checks` tidak membetulkan bug itu; ia menukar **jawapan salah yang senyap** kepada **kegagalan yang jelas**. Pembetulan ialah Cabaran 1.
- Harganya ialah satu semakan bagi setiap operasi aritmetik. Bagi program yang mengira wang, itu murah.

## 🏆 Cabaran

1. **Betulkan punca.** Tukar `u16` kepada `u32` dalam kedua-dua crate. `cargo run --release -- 60` mesti mencetak `RM750.00`. Tentang jenis integer:
   [Asas Bahasa](asas_bahasa.md).
2. Hidupkan `resit` secara lalai, kemudian jalankan **tanpa** resit menggunakan `--no-default-features`.
3. Alihkan `version`, `edition` dan `kedai-teras` ke root dengan `[workspace.package]` dan `[workspace.dependencies]`.
4. Tambah profile `pelayan` (Bahagian 6) dan bandingkan saiz program dalam `target/release/` dan `target/pelayan/`.
5. Rosakkan satu doc test. Sahkan `cargo test --all-targets` masih hijau, dan `cargo test` merah.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Tukar setiap `u16` kepada `u32`: empat dalam `teras/src/lib.rs`, satu dalam `kaunter/src/main.rs`.

```rust,ignore
pub fn jumlah(harga_sen: u32, kuantiti: u32) -> u32 {
```

```rust,ignore
    let kuantiti: u32 = match std::env::args().nth(1) {
```

```text
$ cargo run --release -- 60
60 nasi lemak: RM750.00
```

Tukar `teras` dahulu, dan compiler menunjukkan baris yang tinggal dalam `kaunter`: ``expected `u32`, found `u16` ``. Ia mencadangkan `kuantiti.into()`. Itu compile, tetapi kuantiti masih terhad kepada 65 535 kerana `kuantiti` sendiri kekal `u16`.

Kekalkan `overflow-checks = true`. `u32` juga ada had: 3 435 973 bungkus masih betul, dan 3 435 974 panic. Tanpa tetapan itu, ia kembali mencetak harga yang salah.

</details>

<details><summary>Jawapan 2</summary>

Dalam `kaunter/Cargo.toml`:

```toml
[features]
default = ["resit"]
resit = []
```

```text
$ cargo run -- 2
2 nasi lemak: RM25.00
Terima kasih. Sila datang lagi!

$ cargo run --no-default-features -- 2
2 nasi lemak: RM25.00
```

`default` ialah nama khas: Cargo menghidupkannya melainkan anda melarangnya. Bendera Cargo mesti ditulis **sebelum** `--`. Selepas `--`, ia menjadi hujah kepada program anda.

</details>

<details><summary>Jawapan 3</summary>

Bentuknya sama seperti [Bahagian 7](#workspace-cargotoml--lengkap). Root:

```toml
[workspace]
resolver = "3"
members = ["kaunter", "teras"]

[workspace.package]
version = "0.1.0"
edition = "2024"

[workspace.dependencies]
kedai-teras = { path = "teras" }

[profile.release]
overflow-checks = true
```

`kaunter/Cargo.toml` (di atas jawapan 2):

```toml
[package]
name = "kedai-kaunter"
version.workspace = true
edition.workspace = true

[dependencies]
kedai-teras.workspace = true

[features]
default = ["resit"]
resit = []
```

`teras/Cargo.toml` mendapat dua baris `.workspace = true` yang sama di bawah `[package]`.

Perhatikan `path`: dahulu `"../teras"`, kini `"teras"`, kerana ia dikira dari root. Feature kekal dalam `kaunter`, kerana ia milik crate itu sahaja.

Untuk menyemaknya, tukar `version` di root kepada `0.2.0` dan jalankan `cargo tree`. Kedua-dua crate mesti menunjukkan `v0.2.0`.

</details>

<details><summary>Jawapan 4</summary>

Dalam `Cargo.toml` **root**, bukan dalam `kaunter/`:

```toml
[profile.pelayan]
inherits = "release"
lto = true
codegen-units = 1
strip = true
```

```bash
cargo build --release
cargo build --profile pelayan
```

Di komputer kami (Windows, `resit` hidup dalam kedua-duanya):

| Fail | Saiz |
|---|---|
| `target/release/kedai-kaunter.exe` | 140 288 bait |
| `target/pelayan/kedai-kaunter.exe` | 124 416 bait |

Program ini hampir tiada kod sendiri. Sebahagian besar saiznya ialah standard library, jadi bezanya kecil. Bandingkan semula pada projek yang mempunyai banyak dependency sebelum memutuskan sama ada masa binaan tambahan itu berbaloi.

`inherits = "release"` turut membawa `overflow-checks = true` dari Langkah 5, jadi binaan `pelayan` juga berhenti pada harga yang melimpah. Anda tidak perlu menulisnya semula.

</details>

<details><summary>Jawapan 5</summary>

Dalam `teras/src/lib.rs`, tukar jangkaan dalam doc test `ringgit`:

```rust,ignore
/// assert_eq!(kedai_teras::ringgit(1005), "RM10.5");
```

| Perintah | Hasil | Kod keluar |
|---|---|---|
| `cargo test --all-targets` | hijau; doc test tidak disebut langsung | 0 |
| `cargo test` | `ringgit (line 12) ... FAILED` | 101 |

`--all-targets` bermaksud library, binary, `tests/`, `examples/` dan `benches/`. Doc test bukan salah satu daripadanya: `rustdoc` yang membinanya, bukan `rustc --test`. Jika CI anda menggunakan `--all-targets`, tambah satu baris `cargo test --doc --workspace`.

Cara mengesannya tanpa merosakkan apa-apa: cari baris `Doc-tests kedai_teras` dalam output. Jika tiada, ia tidak dijalankan.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `axum = "0.8"`. Versi mana yang **tidak** akan dipilih oleh `cargo update`?

- A) 0.8.1  B) 0.8.9  C) 0.9.0  D) semuanya boleh

<details><summary>Jawapan</summary>

**C.** Bagi `0.x`, nombor kedua dianggap MAJOR: had atasnya <0.9.0.
</details>

**2. Ramal output.** Dalam `Cargo.toml`: `default = ["salam"]`, dan `salam = []`. Kod mencetak `Selamat datang!` di bawah `#[cfg(feature = "salam")]`. Apa yang
dicetak oleh `cargo run --no-default-features --features salam`?

<details><summary>Jawapan</summary>

`Selamat datang!` tetap dicetak. `--no-default-features` mematikan `default`, kemudian `--features salam` menghidupkannya semula secara terus.
</details>

**3. Cari bug.** Kenapa CI ini hijau walaupun contoh dalam README crate dan `///` sudah lapuk?

```yaml
- run: cargo test --all-targets --locked
```

<details><summary>Jawapan</summary>

`--all-targets` tidak menjalankan doc test. Guna `cargo test --locked`. (Contoh dalam `README.md` pula hanya diuji jika ia disertakan ke dalam dokumentasi
crate, contohnya dengan `#![doc = include_str!("../README.md")]`.)
</details>

**4. Betulkan.** Rakan anda menulis ini supaya program "tidak tiba-tiba berubah":

```toml
[dependencies]
serde = "=1.0.197"
serde_json = "=1.0.115"
```

<details><summary>Jawapan</summary>

Tulis `"1"`, dan commit `Cargo.lock`. Lock sudah mengunci versi tepat, termasuk dependency kepada dependency, yang `=` tidak sentuh. `=` pula menghalang
`cargo update` daripada mengambil pembetulan keselamatan.
</details>

**5. Terangkan.** Kenapa `cargo build` boleh membina semua ahli dalam satu workspace, tetapi hanya satu dalam workspace yang lain?

<details><summary>Jawapan</summary>

Root *virtual* (tiada `[package]`) memilih semua ahli. Root yang juga sebuah package memilih dirinya sahaja. `--workspace` menghilangkan perbezaan itu.
</details>

**6. Senario.** Anda menerbitkan `0.1.0` dan baru sedar `.env` ada di dalamnya. Anda menjalankan `cargo yank --version 0.1.0`. Selesai?

<details><summary>Jawapan</summary>

Belum. Yank tidak memadam apa-apa; sesiapa masih boleh memuat turunnya. **Tukar semua rahsia dalam fail itu sekarang.** Kemudian tambah `.env` ke `.gitignore`,
`git rm --cached .env`, commit, semak `cargo package --list`, dan terbitkan versi baru.
</details>

---

# 📌 Intipati

- `Cargo.toml` ialah syarat, `Cargo.lock` ialah versi tepat. Commit kedua-duanya.
- `"1.0.197"` bermaksud "1.0.197 atau lebih baru, di bawah 2.0.0".
- `dev` dan `release` bukan sahaja berbeza kelajuan. `overflow-checks` mati dalam release melainkan anda menghidupkannya.
- Feature menentukan apa yang **dikompil**. Salah eja hanya memberi amaran.
- Baca amaran Cargo sebelum ralat: jadual salah eja dan profile yang diabaikan muncul di situ.
- Workspace: dependency, lint dan medan package mesti **diminta** oleh ahli; profile mesti di **root**.
- CI: `cargo test`, bukan `cargo test --all-targets`. Dan `--locked`.
- `cargo package --list` sebelum publish.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md) | Bab seterusnya |
| [Tooling](tooling.md) | `check`, `fmt`, `clippy`, edition |
| [Modules & Struktur Projek](modules_project_structure.md) | `mod`, `lib.rs` + `main.rs`, `pub(crate)` |
| [Asas Bahasa](asas_bahasa.md) | Integer dan overflow |
| [Unit Testing](unit_testing.md) | Menulis ujian |
| [Benchmarking](benchmarking.md) | Mengukur kesan profile |
| [Struktur Aplikasi](struktur_aplikasi.md) | Workspace dalam aplikasi besar |
| [Deployment](deployment.md) | `--locked`, artifact, CI penuh |

---

# 📋 Rujukan Pantas — Cargo Cheat Sheet

```text
PROJEK
  cargo new nama [--lib]            projek baru
  cargo check | build | run         semak | bina | jalankan
  cargo run -- a b                  hantar a b kepada program
  cargo build --release             target/release/
  cargo clean                       padam target/

DEPENDENCY
  cargo add nama [--features x]     tambah
  cargo add nama --dev              untuk ujian sahaja
  cargo remove nama                 buang
  cargo update [nama]               naik versi dalam had
  cargo tree                        pokok
  cargo tree -i nama                siapa yang membawanya masuk?
  cargo tree -d                     dua versi?
  cargo info nama                   versi, feature, lesen

VERSI
  "1.2"     ≥1.2.0 <2.0.0           "0.8"     ≥0.8.0 <0.9.0
  "~1.2"    ≥1.2.0 <1.3.0           "=1.2.3"  tepat

UJIAN
  cargo test                        unit + integration + doc
  cargo test --doc                  doc sahaja
  cargo test nama                   tapis mengikut nama

WORKSPACE
  -p nama                           satu crate
  --workspace                       semua crate

CI
  cargo fmt --all --check
  cargo clippy --workspace --all-targets --locked -- -D warnings
  cargo test --workspace --locked
```

---

*Baca `Cargo.toml` seperti anda membaca kod. Ia memang kod.* 🦀
