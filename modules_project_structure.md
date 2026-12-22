# 📦 Modules & Project Structure dalam Rust — Beginner to Advanced

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Cargo & Projek](cargo.md), [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - bezakan `mod` (mencipta module) daripada `use` (memendekkan laluan)
> - pecahkan kod kepada fail dan elak fail yatim yang tidak dikompil
> - jaga janji sebuah jenis dengan medan private dan `pub(crate)`
> - asingkan `lib.rs` daripada `main.rs` dan reka API dengan `pub use`
> - baca dan betulkan 5 ralat module yang paling biasa
>
> ➡️ **Seterusnya:** [Collections: Peta Besar](collection.md) · 🔗 **Berkaitan:** [Cargo & Projek](cargo.md), [Struktur Aplikasi](struktur_aplikasi.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `mod`, `pub`, `use`, memecahkan kod kepada fail, dan pembahagian `lib.rs`/`main.rs`.
> Dependency, features dan workspace → [Cargo](cargo.md); lapisan handler/db/model sebuah aplikasi →
> [Struktur Aplikasi](struktur_aplikasi.md); menulis ujian → [Unit Testing](unit_testing.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows (laluan fail ditunjukkan dengan `/`).

---

## 🎬 Senario: Ujian yang Tidak Pernah Dijalankan

Pelanggan mengadu diskaun 10% bagi barang RM10.00 hanya menolak 10 sen. Pelik, kerana ujiannya ada:

**`src/diskaun.rs`**

```rust,noplayground
pub fn diskaun(sen: i64, peratus: i64) -> i64 {
    sen - peratus // salah: sepatutnya peratus daripada sen
}

#[test]
fn sepuluh_peratus() {
    assert_eq!(diskaun(1000, 10), 900);
}
```

dan `cargo test` hijau:

```text
running 1 test
test harga::jumlah_betul ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

**Satu** ujian. `sepuluh_peratus` tiada dalam senarai, dan tiada amaran. Inilah fail yang lain:

**`src/main.rs`**

```rust,ignore
mod harga;

fn main() {
    println!("{}", harga::jumlah(3, 250));
}
```

**`src/harga.rs`**

```rust,noplayground
pub fn jumlah(unit: i64, sen: i64) -> i64 {
    unit * sen
}

#[test]
fn jumlah_betul() {
    assert_eq!(jumlah(3, 250), 750);
}
```

Tiada `mod diskaun;`. Bagi compiler, fail itu **tidak wujud**. Kami mencuba menulis `ini bukan Rust langsung {{{` ke dalam sebuah
fail lain di `src/`: `cargo build` masih berjaya. Tambah satu baris `mod diskaun;`, dan kebenaran keluar:

```text
test diskaun::sepuluh_peratus ... FAILED
assertion `left == right` failed
  left: 990
 right: 900
```

Dua fakta memandu seluruh bab ini:

1. **Pokok module datang daripada `mod`, bukan daripada folder.**
2. **Privasi mengikut module, bukan mengikut fail atau jenis.**

## 🤔 Fikir Dulu

1. Fail `src/auth.rs` perlu menggunakan `src/log.rs`. Apakah yang ditulis dalam `auth.rs`: `mod log;` atau `use crate::log;`?
2. Struct dan `main` berada dalam fail yang sama, tanpa `mod`. Bolehkah `main` mengubah medan struct yang tiada `pub`?
3. Module anak mahu memanggil fungsi private milik induknya. Dibenarkan? Dan sebaliknya?
4. `mod model;` ditulis dalam `lib.rs` **dan** `main.rs`. Berapa jenis `Pekerja` yang wujud?

<details>
<summary>💡 Petunjuk</summary>

1. `use`. `mod` mencipta, `use` memendekkan: lihat [Bab 3](#bab-3-use--import--paths-) dan [Ralat 1](#ralat-1-e0583--mod-digunakan-sebagai-import).
2. Boleh. Module yang sama: lihat [Bab 2](#bab-2-pub--kawalan-privasi-).
3. Anak nampak induk; induk tidak nampak anak.
4. Dua, dan ia tidak serasi: lihat [Bab 7](#perangkap-mod-yang-sama-dua-kali).
</details>

## 🗺️ Visual: Folder Bukan Pokok

```text
 CAKERA                      KOD                          POKOK MODULE
 src/
 ├── main.rs                 mod auth;                    crate
 │                           mod log;                     ├── auth
 ├── log.rs                                               │   ├── semak   (private)
 ├── auth.rs                 mod semak;                   │   └── sesi    (private)
 ├── auth/                   mod sesi;                    └── log
 │   ├── semak.rs
 │   └── sesi.rs
 └── diskaun.rs              (tiada siapa menyebutnya)     ✗ tidak dikompil
```

## 🧾 Analogi: Pejabat

- **`mod`** — membina bilik dan meletakkannya pada pelan lantai. Dibuat **sekali**.
- **`use`** — nota di meja anda: "bila saya sebut Sesi, maksud saya bilik Auth, laci Sesi". Setiap meja ada notanya sendiri.
- **`pub`** — pintu yang boleh dibuka dari luar. Tetapi pintu bilik **di dalam** bilik berkunci tetap tidak tercapai.
- **Staf dalam bilik kecil** boleh melihat bilik besar di sekelilingnya. Orang di bilik besar tidak nampak isi laci bilik kecil.
- **`pub use`** — kaunter depan. Pelawat tidak perlu tahu di tingkat mana kerja itu dibuat.

---

## Peta Pembelajaran

```text
Bab 1  → mod Asas dan laluan (crate, self, super)
Bab 2  → pub dan medan private
Bab 3  → use dan pub use
Bab 4  → Split ke Fail Berbeza
Bab 5  → Fasad: sembunyikan susunan dalam
Bab 6  → pub(crate), pub(super), pub(in path)
Bab 7  → Library vs Binary, dan perangkap `mod` berganda
Bab 8  → Workspace
Bab 9  → Module bersyarat (cfg)
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Pecahkan Satu Fail
```

---

# BAB 1: mod Asas — Inline Modules 📦

## mod dalam Satu Fail

Module tidak memerlukan fail sendiri. `mod nama { … }` sudah memadai:

```rust
mod kuil {
    fn rahsia() -> &'static str {
        "hanya kuil dan anak-anaknya"
    }

    pub fn awam() -> &'static str {
        "sesiapa yang nampak kuil"
    }

    pub mod bilik {
        pub fn masuk() {
            // Anak nampak SEMUA milik leluhurnya, termasuk yang private
            println!("dari bilik: {}", super::rahsia());
        }
    }
}

fn main() {
    println!("{}", kuil::awam());
    kuil::bilik::masuk();
    // kuil::rahsia(); // E0603: private
}
```

Output:

```text
sesiapa yang nampak kuil
dari bilik: hanya kuil dan anak-anaknya
```

Semua item **private secara lalai**. Private bermaksud: boleh dilihat oleh module itu **dan semua keturunannya**. Sebab itu
`bilik` boleh memanggil `rahsia`, tetapi `main` tidak.

## Laluan: `crate`, `self`, `super`

```rust
mod sistem {
    pub mod pengguna {
        pub struct Pengguna {
            pub nama: String,
        }

        pub fn baru(nama: &str) -> Pengguna {
            Pengguna { nama: nama.into() }
        }

        pub fn daftar(nama: &str) -> Option<Pengguna> {
            // tiga cara menunjuk dari sini
            let sah = super::keselamatan::semak(nama); // naik ke sistem, turun semula
            let sah_juga = crate::sistem::keselamatan::semak(nama); // dari punca crate
            (sah && sah_juga).then(|| self::baru(nama)) // module ini sendiri
        }
    }

    pub mod keselamatan {
        pub fn semak(nama: &str) -> bool {
            !nama.trim().is_empty()
        }
    }
}

fn main() {
    let p = sistem::pengguna::daftar("Aina");
    println!("{:?}", p.map(|p| p.nama));
    println!("{}", sistem::pengguna::daftar("  ").is_none());
    println!("{}", module_path!());
}
```

Output:

```text
Some("Aina")
true
m02_laluan
```

| Laluan | Bermula dari | Guna bila |
|---|---|---|
| `crate::a::b` | punca crate | lalai yang selamat: tidak berubah bila fail ini dipindahkan |
| `super::b` | module induk | adik-beradik yang sentiasa bergerak bersama; `mod tests` |
| `self::b` | module ini | jarang perlu; berguna dalam `use self::…` |
| `b::c` | module ini, atau crate luar | module anak, atau `serde::…` |

---

# BAB 2: pub — Kawalan Privasi 🔐

## Medan Private Menjaga Janji

```rust
mod tetapan {
    pub struct Tetapan {
        pub hos: String,
        port: u16, // private kepada module `tetapan`
    }

    impl Tetapan {
        pub fn baru(hos: &str, port: u16) -> Option<Self> {
            (port != 0).then(|| Tetapan { hos: hos.into(), port })
        }

        pub fn port(&self) -> u16 {
            self.port
        }
    }

    // Bukan method, tetapi module yang sama: boleh sentuh `port`
    pub fn naikkan(t: &mut Tetapan) {
        t.port = t.port.saturating_add(1);
    }
}

fn main() {
    let mut t = tetapan::Tetapan::baru("localhost", 8080).expect("port sah");
    t.hos = "example.com".into();
    tetapan::naikkan(&mut t);
    println!("{}:{}", t.hos, t.port());
    println!("{}", tetapan::Tetapan::baru("x", 0).is_none());
}
```

Output:

```text
example.com:8081
true
```

- `port` hanya boleh dicipta melalui `baru`, jadi di luar module, port **pasti** bukan 0.
- `naikkan` bukan method, tetapi ia berada dalam module `tetapan`, jadi ia boleh menyentuh `port`. **Sempadannya ialah module, bukan
  `impl`.**
- Akibatnya: jika struct dan `main` berada dalam module yang sama, medan private tidak melindungi apa-apa. (Versi lama bab ini
  mendakwa sebaliknya.) Makmal di bawah bermula dengan kesilapan ini.

| Item | Kelakuan |
|---|---|
| `pub struct` | medan masih private; setiap satu perlu `pub` sendiri |
| `pub enum` | semua varian dan medannya turut `pub`; tidak boleh disembunyikan satu-satu |
| `pub fn` dalam `mod` private | hanya sejauh mana `mod` itu boleh dicapai |

## 🧠 Brain Teaser #1

Kod ini compile. Jika anda menambah C dan D ke dalam `main`, yang mana ditolak?

```rust
mod peti {
    pub struct Rahsia(i32);

    pub fn buat() -> Rahsia {
        Rahsia(42)
    }

    pub fn baca(r: &Rahsia) -> i32 {
        r.0
    }
}

fn main() {
    let r = peti::buat(); // A
    println!("{}", peti::baca(&r)); // B
}
```

```rust,ignore
println!("{}", r.0);          // C
let x = peti::Rahsia(99);     // D
```

<details>
<summary>👀 Jawapan</summary>

**Kedua-duanya.** A dan B mencetak `42`.

- C: E0616, medan `0` private.
- D: E0603, *tuple struct constructor `Rahsia` is private*. Tuple struct dengan medan private tiada constructor awam.

`Rahsia` boleh dipegang, dihantar dan dipulangkan, tetapi tidak boleh dibuka atau dipalsukan. Ini dipanggil *opaque type*.
</details>

---

# BAB 3: use — Import & Paths 📥

## use Asas

`use` tidak memuatkan apa-apa. Ia hanya memberi nama pendek kepada sesuatu yang **sudah ada** dalam pokok:

```rust
use std::collections::{BTreeMap, HashSet as Set}; // banyak sekali gus; `as` menukar nama
use std::fmt::{self, Display}; // module fmt DAN trait Display

struct Senarai(BTreeMap<u32, String>);

impl Display for Senarai {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        for (id, nama) in &self.0 {
            write!(f, "{id}={nama} ")?;
        }
        Ok(())
    }
}

fn main() {
    println!("{}", Senarai(BTreeMap::from([(2, "Badrul".into()), (1, "Aina".into())])));
    println!("{}", Set::from([1, 1, 2]).len());
}
```

Output:

```text
1=Aina 2=Badrul 
2
```

**Konvensyen:** import **jenis** terus (`use std::collections::HashMap`), tetapi import **module** bagi fungsi (`use crate::log;` kemudian
`log::catat(..)`), supaya pembaca tahu asalnya. Elakkan `use x::*` kecuali dalam `mod tests` dan prelude: dua glob yang membawa
nama yang sama memberi E0659.

## `use` Tidak Diwarisi

```rust
use std::collections::BTreeMap;

mod stok {
    // `use` di atas TIDAK diwarisi. Setiap module mengimport sendiri.
    use std::collections::BTreeMap;

    pub fn baru() -> BTreeMap<&'static str, u32> {
        BTreeMap::from([("pen", 3)])
    }
}

fn main() {
    let s: BTreeMap<&str, u32> = stok::baru();
    println!("{s:?}");
}
```

Output:

```text
{"pen": 3}
```

Setiap module, termasuk `mod tests`, bermula dengan senarai nama yang kosong (selain prelude std seperti `Vec`, `Option`). Sebab itu ujian
menulis `use super::*;`.

Trait pun begitu: method trait hanya kelihatan jika trait itu di-`use`. Lihat
[Orphan Rule › Ralat 3](orphan_rule.md#ralat-3-e0599--extension-trait-tidak-dalam-skop).

## 🧠 Brain Teaser #2

`util` berada di punca crate. Fungsi yang mana ditolak?

```rust,compile_fail,E0433
mod util {
    pub fn f() {}
}

mod a {
    pub fn g() {
        util::f(); // A
    }
}

mod b {
    pub fn g() {
        crate::util::f(); // B
    }
}

mod c {
    use super::util;
    pub fn g() {
        util::f(); // C
    }
}

fn main() {
    a::g();
    b::g();
    c::g();
}
```

<details>
<summary>👀 Jawapan</summary>

**A** sahaja (E0433). `util::f()` dicari dalam module `a`, dan `a` tiada `util`. B bermula dari punca; C mengimport melalui `super`.

Laluan relatif bermula dari **module semasa**, bukan dari punca.
</details>

---

# BAB 4: Split ke Fail Berbeza 📁

## Peraturan: `mod nama;` Mencari Satu Fail

`mod nama;` (dengan `;`) bermaksud "isi module ini ada dalam fail". Tempatnya bergantung pada **siapa** yang menulisnya:

| Ditulis dalam | `mod sesi;` mencari |
|---|---|
| `src/main.rs` atau `src/lib.rs` | `src/sesi.rs` atau `src/sesi/mod.rs` |
| `src/auth.rs` | `src/auth/sesi.rs` atau `src/auth/sesi/mod.rs` |

Tiada `include` seperti PHP: `mod` ditulis **sekali**, oleh induk. Yang lain menggunakan `use`.

## Struktur Fail Asas

**`src/main.rs`**

```rust,ignore
mod auth; // src/auth.rs
mod log; // src/log.rs

fn main() {
    match auth::log_masuk("aina", "kata-laluan-panjang") {
        Some(sesi) => println!("sesi {} untuk {}", sesi.id(), sesi.pengguna),
        None => println!("ditolak"),
    }
    println!("{}", auth::log_masuk("badrul", "pendek").is_some());
}
```

**`src/log.rs`**

```rust,noplayground
pub fn catat(mesej: &str) {
    println!("[log] {mesej}");
}
```

**`src/auth.rs`**

```rust,ignore
mod semak; // src/auth/semak.rs — private: hanya auth yang tahu
mod sesi; // src/auth/sesi.rs

pub use sesi::Sesi; // luar menulis auth::Sesi, tidak perlu tahu tentang fail sesi.rs

pub fn log_masuk(nama: &str, kata_laluan: &str) -> Option<Sesi> {
    if !semak::cukup_panjang(kata_laluan) {
        crate::log::catat(&format!("{nama} ditolak"));
        return None;
    }
    Some(Sesi::baru(nama))
}
```

**`src/auth/semak.rs`**

```rust,noplayground
const MINIMUM: usize = 12;

pub fn cukup_panjang(kata_laluan: &str) -> bool {
    kata_laluan.chars().count() >= MINIMUM
}
```

**`src/auth/sesi.rs`**

```rust,ignore
use crate::log; // `mod log;` ada dalam main.rs; di sini hanya `use`

pub struct Sesi {
    pub pengguna: String,
    id: u32,
}

impl Sesi {
    // pub(super): hanya auth boleh membuka sesi
    pub(super) fn baru(pengguna: &str) -> Self {
        log::catat(&format!("sesi dibuka: {pengguna}"));
        Sesi { pengguna: pengguna.into(), id: 1 }
    }

    pub fn id(&self) -> u32 {
        self.id
    }
}
```

Output:

```text
[log] sesi dibuka: aina
sesi 1 untuk aina
[log] badrul ditolak
false
```

- Dalam `auth/semak.rs` tiada `mod semak { }`: fail itu **ialah** isi module.
- `semak` private, jadi `main` tidak boleh memanggil `auth::semak::…` walaupun fungsinya `pub`.
- `sesi.rs` menulis `use crate::log`, bukan `mod log;`.

## mod.rs vs fail.rs

`src/auth.rs` + `src/auth/` (sejak Rust 2018) dan `src/auth/mod.rs` bermaksud perkara yang sama. Cara pertama mengelakkan sepuluh tab editor
bernama `mod.rs`. Pilih satu gaya bagi seluruh projek. Jika kedua-duanya wujud untuk module yang sama:

```text
error[E0761]: file for module `auth` found at both "src/auth.rs" and "src/auth/mod.rs"
  = help: delete or rename one of them to remove the ambiguity
```

---

# BAB 5: Struktur Folder Lanjutan 🗂️

## Fasad: `pub use` untuk Menyembunyikan Susunan

```rust
mod model {
    mod pekerja {
        pub struct Pekerja {
            pub nama: String,
        }
    }
    mod lokasi {
        pub struct Koordinat(pub f64, pub f64);
    }

    // Fasad: susunan dalam boleh berubah tanpa memecahkan pemanggil
    pub use lokasi::Koordinat;
    pub use pekerja::Pekerja;
}

use model::{Koordinat, Pekerja};

fn main() {
    let p = Pekerja { nama: "Aina".into() };
    let Koordinat(lat, lon) = Koordinat(1.5, 2.5);
    println!("{} @ {lat},{lon}", p.nama);
}
```

Output:

```text
Aina @ 1.5,2.5
```

`main` tidak tahu `pekerja` dan `lokasi` wujud. Esok kedua-duanya boleh digabungkan, dan `main` tidak berubah.

**Bila fasad tertinggal satu nama.** Projek mini dalam versi lama bab ini ada 16 fail Rust, dan setiap fail kelihatan betul.
`models/mod.rs` menulis `pub use kehadiran::Kehadiran;` tetapi terlupa `Koordinat`. Hasilnya, projek itu tidak pernah compile:

```text
error[E0432]: unresolved import `crate::models::Koordinat`
 --> src/handlers/kehadiran.rs:3:32
  |
3 | use crate::models::{Kehadiran, Koordinat};
  |                                ^^^^^^^^^ no `Koordinat` in `models`
  |
  = help: consider importing this struct instead:
          crate::models::kehadiran::Koordinat
```

Bug module hidup di **sempadan** antara fail. Membaca satu fail tidak menunjukkannya; `cargo check` menunjukkannya.

## Prelude

Library besar kadang-kadang menyediakan `pub mod prelude { pub use crate::{A, B, C}; }` supaya pengguna menulis satu baris `use nama::prelude::*;`.
Untuk aplikasi sendiri, import biasa lebih jelas: pembaca nampak dari mana setiap nama datang.

## Ikut Lapisan atau Ikut Ciri?

```text
ikut lapisan               ikut ciri
src/                       src/
├── handlers/pekerja.rs    ├── pekerja.rs      (fasad)
├── db/pekerja.rs          ├── pekerja/handler.rs
└── models/pekerja.rs      ├── pekerja/db.rs
                           └── pekerja/model.rs
```

"Ikut ciri" membolehkan lebih banyak perkara kekal private, kerana semua kod pekerja berada di bawah satu module. "Ikut lapisan" lebih biasa
dalam tutorial web. Contoh penuh bagi API, web app dan CLI: [Struktur Aplikasi](struktur_aplikasi.md).

## 🧠 Brain Teaser #3

Cari tiga masalah dalam projek ini:

```text
src/
├── lib.rs           mod models;  mod db;
├── main.rs          mod db;  use kedai::cari;
├── db.rs
├── gps.rs           #[test] fn jarak() { … }
├── models.rs        pub struct Produk { … }
└── models/
    └── mod.rs       mod produk;
```

<details>
<summary>👀 Jawapan</summary>

1. `models.rs` **dan** `models/mod.rs`: E0761.
2. `gps.rs` tidak disebut oleh sesiapa: tidak dikompil, ujiannya tidak dijalankan, tiada amaran.
3. `mod db;` dalam `lib.rs` dan `main.rs`: module itu dikompil dua kali, sebagai dua set jenis berlainan
   ([Bab 7](#perangkap-mod-yang-sama-dua-kali)).
</details>

---

# BAB 6: pub(crate), pub(super), pub(in path) 🎯

```rust
mod bank {
    pub mod akaun {
        pub(super) fn buka() -> &'static str {
            "bank dan semua di bawahnya"
        }

        pub(in crate::bank) fn audit() -> &'static str {
            "sama seperti pub(super) di sini, tetapi ditulis penuh"
        }

        pub(crate) fn baki() -> &'static str {
            "di mana-mana dalam crate"
        }
    }

    pub mod kaunter {
        pub fn layan() {
            // kaunter ialah ADIK-BERADIK akaun, dan ia di bawah bank: dibenarkan
            println!("{}", super::akaun::buka());
            println!("{}", super::akaun::audit());
        }
    }
}

fn main() {
    bank::kaunter::layan();
    println!("{}", bank::akaun::baki());
    // bank::akaun::buka(); // E0603: main bukan di bawah bank
}
```

Output:

```text
bank dan semua di bawahnya
sama seperti pub(super) di sini, tetapi ditulis penuh
di mana-mana dalam crate
```

| Tulis | Kelihatan kepada |
|---|---|
| (tiada) | module ini dan keturunannya |
| `pub(super)` | induk **dan semua di bawah induk**, termasuk adik-beradik |
| `pub(in crate::a)` | `a` dan semua di bawahnya; `a` mesti leluhur |
| `pub(crate)` | seluruh crate |
| `pub` | sesiapa yang boleh mencapai laluannya |

## `pub(crate)` Mengekalkan Amaran

Dalam library, `pub` bermaksud "orang luar mungkin menggunakannya", jadi compiler tidak boleh mengatakan ia tidak digunakan:

```rust,noplayground
// src/lib.rs
pub mod dalam {
    pub fn a() {}            // tiada amaran
    pub(crate) fn b() {}     // amaran: function `b` is never used
    fn c() {}                // amaran: function `c` is never used
}
mod sulit {
    pub fn d() {}            // amaran: `sulit` private, jadi luar tidak boleh sampai
}
```

Tulis `pub` hanya untuk API yang anda **mahu** menyokongnya. Yang lain `pub(crate)`, dan kod mati akan dilaporkan.

---

# BAB 7: Crate — Library vs Binary 📚

## Binary Crate vs Library Crate

```text
             BINARY                              LIBRARY
 punca       src/main.rs, src/bin/*.rs           src/lib.rs
 jalankan    cargo run --bin nama                tidak; digunakan oleh crate lain
 bilangan    seberapa banyak                     paling banyak SATU bagi setiap package
 diuji oleh  mod tests di dalamnya sahaja        mod tests, tests/, doc test, benches/
```

Satu package boleh ada kedua-duanya. `main.rs` dan `lib.rs` ialah **dua crate berasingan**, dan `main.rs` menggunakan library itu dengan
namanya, seperti crate luar.

## Projek dengan Kedua-duanya

Letakkan logik dalam library. `main.rs` cuma memanggilnya. `Cargo.toml` hanya perlu `name = "gaji"`; Cargo menemui `lib.rs`, `main.rs`,
`src/bin/` dan `tests/` sendiri.

**`src/lib.rs`**

```rust,ignore
mod kira; // private: butiran dalaman
pub mod model;

pub use kira::bersih;

pub fn run() {
    let p = model::Pekerja { nama: "Aina".into(), gaji_sen: 500_000 };
    println!("{}: {} sen", p.nama, bersih(&p));
}
```

**`src/model.rs`**

```rust,noplayground
pub struct Pekerja {
    pub nama: String,
    pub gaji_sen: i64,
}
```

**`src/kira.rs`**

```rust,ignore
use crate::model::Pekerja;

const PERATUS_CARUMAN: i64 = 11;

fn caruman(sen: i64) -> i64 {
    sen * PERATUS_CARUMAN / 100
}

pub fn bersih(p: &Pekerja) -> i64 {
    p.gaji_sen - caruman(p.gaji_sen)
}

#[cfg(test)]
mod tests {
    use super::*; // module anak: nampak `caruman` yang private

    #[test]
    fn caruman_sebelas_peratus() {
        assert_eq!(caruman(10_000), 1_100);
    }
}
```

**`src/main.rs`**

```rust,ignore
fn main() {
    gaji::run();
}
```

**`src/bin/senarai.rs`**

```rust,ignore
use gaji::model::Pekerja;

fn main() {
    for (nama, gaji_sen) in [("Badrul", 300_000), ("Chong", 420_000)] {
        let p = Pekerja { nama: nama.into(), gaji_sen };
        println!("{} → {}", p.nama, gaji::bersih(&p));
    }
}
```

**`tests/awam.rs`**

```rust,ignore
// Crate berasingan: hanya nampak apa yang `pub` dari punca crate
use gaji::{bersih, model::Pekerja};

#[test]
fn gaji_bersih() {
    let p = Pekerja { nama: "X".into(), gaji_sen: 10_000 };
    assert_eq!(bersih(&p), 8_900);
}
```

```text
$ cargo run --bin gaji
Aina: 445000 sen
$ cargo run --bin senarai
Badrul → 267000
Chong → 373800
$ cargo run
error: `cargo run` could not determine which binary to run. Use the `--bin` option to specify a binary, or the `default-run` manifest key.
```

- `lib.rs` menulis `mod` dan memilih API. `kira` private; hanya `bersih` keluar melalui `pub use`.
- `main.rs` dan `bin/senarai.rs` berkongsi logik yang sama tanpa menyalin.
- Nama package dengan sengkang (`gaji-api`) menjadi garis bawah dalam kod: `gaji_api::…`.

## Tests dalam Modules

| | `mod tests` dalam fail | `tests/*.rs` |
|---|---|---|
| Kedudukan | module **anak** | **crate berasingan** |
| Nampak | semua, termasuk `caruman` yang private | hanya `pub` dari punca library |
| Perlukan `lib.rs` | tidak | ya |

Projek yang semuanya dalam `main.rs` tidak boleh diuji dari `tests/`. Cara menulis ujian yang baik: [Unit Testing](unit_testing.md).

## Perangkap: `mod` yang Sama Dua Kali

Projek yang sama, tetapi seseorang menulis `mod model;` dalam `main.rs` juga:

```rust,ignore
mod model; // SALAH: model sudah menjadi sebahagian daripada library

use model::Pekerja;

fn main() {
    let p = Pekerja { nama: "Aina".into(), gaji_sen: 500_000 };
    println!("{}", gaji::bersih(&p));
}
```

```text
error[E0308]: mismatched types
 --> src/main.rs:7:33
  |
7 |     println!("{}", gaji::bersih(&p));
  |                    ------------ ^^ expected `gaji::model::Pekerja`, found `model::Pekerja`
  |                    |
  |                    arguments to this function are incorrect
  |
note: there are multiple different versions of crate `gaji` in the dependency graph
 --> src/model.rs:1:1
  |
1 | pub struct Pekerja {
  | ^^^^^^^^^^^^^^^^^^ this is the expected type
  |
 ::: src/model.rs:1:1
  |
1 | pub struct Pekerja {
  | ------------------ this is the found type
  = help: you can use `cargo tree` to explore your dependency tree
note: function defined here
 --> src/kira.rs:9:8
  |
9 | pub fn bersih(p: &Pekerja) -> i64 {
  |        ^^^^^^
```

Fail yang sama dikompil **dua kali**: sekali sebagai `gaji::model`, sekali sebagai `model` milik binary. Dua jenis yang serupa huruf demi huruf,
tetapi berlainan. Betulkan: buang `mod model;` dan tulis `use gaji::model::Pekerja;`. **Panduan:** jika `lib.rs` wujud, `main.rs` tidak patut ada
`mod`.

---

# BAB 8: Workspace — Projek Besar 🏢

> **Rujukan canonical:** [Cargo — Bahagian 7: Workspace](cargo.md#bahagian-7-workspace-) menerangkan apa yang dikongsi workspace
> (`Cargo.lock`, `target/`), `[workspace.dependencies]`, `[workspace.lints]`, `resolver` dan semua perintah `-p`/`--workspace`. Bab ini hanya
> melihat workspace dari sudut **module**.

## Crate = Satu Punca Module

```text
kedai/                          ← satu workspace, satu Cargo.lock
├── Cargo.toml                  ← [workspace] members = [...]
└── crates/
    ├── kedai-teras/src/lib.rs  ← crate 1: punca module sendiri
    ├── kedai-api/src/main.rs   ← crate 2: guna kedai_teras::… melalui dependency
    └── kedai-cli/src/main.rs   ← crate 3
```

- Setiap crate ada **punca module sendiri** dan hierarki `mod` sendiri.
- `mod` tidak boleh menembusi sempadan crate. `kedai-api` mesti menambah `kedai-teras` dalam `Cargo.toml` dan menulis `use kedai_teras::…`.
- `pub(crate)` berhenti di sempadan crate. Itulah sempadan yang paling kuat.
- `mod`, `pub` dan `use` menyusun kod **dalam** satu crate; workspace menyusun **banyak crate** dalam satu repo.

## 🧠 Brain Teaser #4

Anda ada `auth-lib`, `api-server` dan `cli-tool`; dua yang terakhir menggunakan yang pertama. Module, atau workspace?

<details>
<summary>👀 Jawapan</summary>

**Workspace** dengan tiga crate jika kedua-dua program dikeluarkan berasingan, atau dependency-nya sangat berbeza (CLI tidak perlu Axum).

Jika ketiga-tiganya sentiasa dikeluarkan bersama, **satu package** dengan `lib.rs` + `src/bin/api.rs` + `src/bin/cli.rs` lebih mudah. Mula dengan
module; pecah kepada crate bila ada sebab.
</details>

---

# BAB 9: Module Bersyarat 🔀

`#[cfg(..)]` pada `mod` membuang keseluruhan module daripada binaan:

```rust
// Dua badan, satu nama: hanya satu yang wujud bagi setiap binaan
#[cfg(windows)]
mod platform {
    pub const BARIS: &str = "\r\n";
}

#[cfg(not(windows))]
mod platform {
    pub const BARIS: &str = "\n";
}

fn main() {
    println!("{}", platform::BARIS.len());
}
```

Output:

```text
2
```

Bentuk yang sama digunakan untuk ujian (`#[cfg(test)] mod tests`) dan untuk feature Cargo:

```rust,ignore
#[cfg(feature = "cache")]
pub mod cache; // tanpa feature ini, src/cache.rs tidak dikompil langsung
```

Seperti fail yatim dalam Senario, kod yang dibuang oleh `cfg` tidak diperiksa sepenuhnya. Jalankan `cargo check --all-features` (dan
`--no-default-features`) dalam CI. Mengisytiharkan feature dan dependency pilihan: [Cargo — Bahagian 2](cargo.md#bahagian-2-cargotoml--fail-konfigurasi-).

---

# 🔬 Di Bawah Tabir

1. **Compiler bermula dengan satu fail.** Cargo memberi `rustc` satu punca (`src/main.rs` atau `src/lib.rs`). Dari situ `rustc` mengikut setiap `mod x;`.
   Ia tidak pernah menyenaraikan isi folder `src/`. Itulah sebabnya fail yatim senyap.
2. **Unit kompilasi ialah crate, bukan fail.** Module dalam satu crate boleh saling merujuk, dan susunan fail tidak penting. Antara crate, dependency
   tidak boleh berkitar.
3. **Module tiada kos semasa berjalan.** `pub` dan `mod` disemak semasa compile, kemudian hilang.
4. **Privasi bukan keselamatan.** Ia melindungi janji kod daripada kesilapan pengaturcara. Nilai rahsia dalam medan private tetap berada dalam memori
   dan boleh tercetak melalui `Debug`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0583 — `mod` digunakan sebagai import

```rust,compile_fail,E0583
mod util {
    pub fn catat(mesej: &str) {
        println!("[log] {mesej}");
    }
}

mod auth {
    mod util; // niat: "saya mahu guna util"

    pub fn log_masuk() {
        util::catat("masuk");
    }
}

fn main() {
    auth::log_masuk();
}
```

```text
error[E0583]: file not found for module `util`
 --> src/main.rs:8:5
  |
8 |     mod util; // niat: "saya mahu guna util"
  |     ^^^^^^^^^
  |
  = help: to create the module `util`, create file "src/auth/util.rs" or "src/auth/util/mod.rs"
  = note: if there is a `mod util` elsewhere in the crate already, import it with `use crate::...` instead
```

Compiler mencari `src/auth/util.rs`, kerana `mod util;` di dalam `auth` bermaksud "auth ada **anak** bernama util". Notanya tepat: tulis
`use crate::util;`. Jangan cipta fail yang diminta tanpa berfikir: anda akan mendapat dua `util`.

## Ralat 2: E0603 — fungsi private

```rust,compile_fail,E0603
mod harga {
    pub mod cukai {
        fn kira(sen: i64) -> i64 {
            sen * 6 / 100
        }
    }
}

fn main() {
    println!("{}", harga::cukai::kira(1000));
}
```

```text
error[E0603]: function `kira` is private
  --> src/main.rs:10:34
   |
10 |     println!("{}", harga::cukai::kira(1000));
   |                                  ^^^^ private function
   |
note: the function `kira` is defined here
  --> src/main.rs:3:9
   |
 3 |         fn kira(sen: i64) -> i64 {
   |         ^^^^^^^^^^^^^^^^^^^^^^^^
```

`pub mod` di sepanjang laluan tidak cukup; item terakhir pun perlu kelihatan. Tanya dahulu: patutkah ia `pub`, `pub(crate)`, atau patutkah ada fungsi
lain yang lebih tepat untuk dipanggil?

## Ralat 3: E0616 — medan private

```rust,compile_fail,E0616
mod akaun {
    pub struct Akaun {
        baki_sen: i64,
    }

    impl Akaun {
        pub fn baru() -> Self {
            Akaun { baki_sen: 0 }
        }
    }
}

fn main() {
    let mut a = akaun::Akaun::baru();
    a.baki_sen -= 1_000;
}
```

```text
error[E0616]: field `baki_sen` of struct `Akaun` is private
  --> src/main.rs:15:7
   |
15 |     a.baki_sen -= 1_000;
   |       ^^^^^^^^ private field
```

Ini privasi sedang **bekerja**. Menambah `pub` pada `baki_sen` mendiamkan ralat dan membuang janjinya. Tambah method yang memeriksa, seperti dalam makmal.

## Ralat 4: E0433 — `use` tidak sampai ke module anak

```rust,compile_fail,E0433
use std::collections::HashMap;

mod stok {
    pub fn jenis() -> usize {
        let mut peta = HashMap::new();
        peta.insert("pen", 3);
        peta.len()
    }
}

fn main() {
    let luar = HashMap::from([(1, "a")]);
    println!("{} {}", stok::jenis(), luar.len());
}
```

```text
error[E0433]: cannot find type `HashMap` in this scope
 --> src/main.rs:5:24
  |
5 |         let mut peta = HashMap::new();
  |                        ^^^^^^^ use of undeclared type `HashMap`
  |
help: consider importing one of these structs
  |
4 +     use crate::HashMap;
  |
4 +     use std::collections::HashMap;
  |
```

Tambah `use std::collections::HashMap;` **di dalam** `mod stok`. Cadangan pertama (`use crate::HashMap`) juga berfungsi, tetapi mengikat `stok` kepada import
di punca crate; pilih yang kedua.

## Ralat 5: E0364 — `pub use` lebih luas daripada itemnya

```rust,compile_fail,E0364
mod wang {
    pub(crate) fn format_sen(sen: i64) -> String {
        format!("RM{}.{:02}", sen / 100, sen % 100)
    }
}

pub use wang::format_sen;

fn main() {
    println!("{}", format_sen(1050));
}
```

```text
error[E0364]: `format_sen` is only public within the crate, and cannot be re-exported outside
 --> src/main.rs:7:9
  |
7 | pub use wang::format_sen;
  |         ^^^^^^^^^^^^^^^^
  |
note: consider marking `format_sen` as `pub` in the imported module
 --> src/main.rs:7:9
  |
7 | pub use wang::format_sen;
  |         ^^^^^^^^^^^^^^^^
```

`pub use` tidak boleh memberi lebih daripada yang item itu benarkan. Jadikan `format_sen` `pub` jika ia sebahagian daripada API, atau tulis
`pub(crate) use wang::format_sen;` jika tidak.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Yang berlaku (diuji) |
|---|---|
| Fail dalam `src/` tidak disebut oleh `mod` | Tidak dikompil; tiada ralat, tiada amaran, ujiannya tidak dijalankan |
| `auth.rs` dan `auth/mod.rs` kedua-duanya ada | E0761 |
| `use std::fmt::Result;` dan `use std::io::Result;` | E0252. Import module (`fmt::Result`, `io::Result`) atau guna `as` |
| `use std::fmt::Display;` dan `trait Display {}` sendiri | E0255 |
| Dua glob membawa nama yang sama, dan nama itu digunakan | E0659: *ambiguous* |
| `pub fn f() -> P` dengan `struct P` private | Amaran `private_interfaces`; pemanggil di luar module ditolak: *type `P` is private* |
| `cargo run` dengan dua binary | Cargo minta `--bin nama` |

---

# 🏗️ Makmal: Pecahkan Satu Fail

Program di bawah berjalan, tetapi semuanya berada dalam satu module, jadi tiada apa-apa yang benar-benar private. Seseorang mengambil jalan pintas, dan
baki menjadi negatif. Pecahkan ia kepada library + binary, dan biarkan **compiler** menunjukkan jalan pintas itu.

## Kod Permulaan

`cargo new tabung`, kemudian ganti `src/main.rs`:

```rust
//! Makmal: Tabung — semuanya dalam satu fail, iaitu satu module.

use std::collections::BTreeMap;
use std::fmt;

// ── ralat ──────────────────────────────────────────────
#[derive(Debug, PartialEq)]
enum Ralat {
    TiadaAkaun(u32),
    BakiTidakCukup { baki_sen: i64 },
    JumlahTidakSah(i64),
}

impl fmt::Display for Ralat {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Ralat::TiadaAkaun(id) => write!(f, "akaun {id} tiada"),
            Ralat::BakiTidakCukup { baki_sen } => write!(f, "baki tidak cukup ({})", rm(*baki_sen)),
            Ralat::JumlahTidakSah(sen) => write!(f, "jumlah tidak sah: {sen} sen"),
        }
    }
}

// ── wang ───────────────────────────────────────────────
fn rm(sen: i64) -> String {
    let tanda = if sen < 0 { "-" } else { "" };
    let sen = sen.unsigned_abs();
    format!("{tanda}RM{}.{:02}", sen / 100, sen % 100)
}

// ── sejarah ────────────────────────────────────────────
#[derive(Default)]
struct Sejarah {
    perubahan: Vec<i64>,
}

impl Sejarah {
    fn rekod(&mut self, sen: i64) {
        self.perubahan.push(sen);
    }

    fn jumlah(&self) -> i64 {
        self.perubahan.iter().sum()
    }
}

// ── akaun ──────────────────────────────────────────────
/// Janji: baki tidak pernah negatif, dan sentiasa sama dengan jumlah sejarah.
#[derive(Default)]
struct Akaun {
    baki_sen: i64,
    sejarah: Sejarah,
}

impl Akaun {
    fn baki_sen(&self) -> i64 {
        self.baki_sen
    }

    fn sepadan(&self) -> bool {
        self.baki_sen == self.sejarah.jumlah()
    }

    fn masuk(&mut self, sen: i64) -> Result<(), Ralat> {
        if sen <= 0 {
            return Err(Ralat::JumlahTidakSah(sen));
        }
        self.baki_sen += sen;
        self.sejarah.rekod(sen);
        Ok(())
    }

    fn keluar(&mut self, sen: i64) -> Result<(), Ralat> {
        if sen <= 0 {
            return Err(Ralat::JumlahTidakSah(sen));
        }
        if sen > self.baki_sen {
            return Err(Ralat::BakiTidakCukup { baki_sen: self.baki_sen });
        }
        self.baki_sen -= sen;
        self.sejarah.rekod(-sen);
        Ok(())
    }
}

// ── bank ───────────────────────────────────────────────
#[derive(Default)]
struct Bank {
    akaun: BTreeMap<u32, Akaun>,
}

impl Bank {
    fn buka(&mut self, id: u32) {
        self.akaun.entry(id).or_default();
    }

    fn akaun(&self, id: u32) -> Result<&Akaun, Ralat> {
        self.akaun.get(&id).ok_or(Ralat::TiadaAkaun(id))
    }

    fn akaun_mut(&mut self, id: u32) -> Result<&mut Akaun, Ralat> {
        self.akaun.get_mut(&id).ok_or(Ralat::TiadaAkaun(id))
    }

    fn pindah(&mut self, dari: u32, ke: u32, sen: i64) -> Result<(), Ralat> {
        self.akaun(ke)?; // semak dahulu, supaya wang tidak keluar tanpa destinasi
        self.akaun_mut(dari)?.keluar(sen)?;
        self.akaun_mut(ke)?.masuk(sen)
    }
}

// ── program ────────────────────────────────────────────
fn main() -> Result<(), Ralat> {
    let mut bank = Bank::default();
    bank.buka(1);
    bank.buka(2);
    bank.akaun_mut(1)?.masuk(50_000)?;
    bank.pindah(1, 2, 1_500)?;

    // Caj tahunan RM20: "cepat sahaja, tolak terus"
    for id in [1, 2] {
        bank.akaun_mut(id)?.baki_sen -= 2_000;
    }

    if let Err(e) = bank.pindah(1, 9, 100) {
        println!("pindah gagal: {e}");
    }
    for (id, a) in &bank.akaun {
        println!("akaun {id}: {} sepadan={}", rm(a.baki_sen()), a.sepadan());
    }
    Ok(())
}
```

Output sekarang (akaun 2 negatif, dan baki tidak sepadan dengan sejarah):

```text
pindah gagal: akaun 9 tiada
akaun 1: RM465.00 sepadan=false
akaun 2: -RM5.00 sepadan=false
```

Ujian penerimaan. Simpan sebagai `tests/awam.rs`; ia belum compile, kerana belum ada library:

**`tests/awam.rs`**

```rust,ignore
use tabung::{Akaun, Bank, Ralat}; // fasad: bukan tabung::bank::Bank

fn bank_dengan(baki: &[(u32, i64)]) -> Bank {
    let mut bank = Bank::default();
    for &(id, sen) in baki {
        bank.buka(id);
        bank.akaun_mut(id).unwrap().masuk(sen).unwrap();
    }
    bank
}

#[test]
fn pindah_mengekalkan_jumlah() {
    let mut bank = bank_dengan(&[(1, 5_000), (2, 100)]);
    bank.pindah(1, 2, 700).unwrap();
    let baki: Vec<i64> = bank.semua().map(|(_, a)| a.baki_sen()).collect();
    assert_eq!(baki, [4_300, 800]);
    assert!(bank.semua().all(|(_, a): (u32, &Akaun)| a.sepadan()));
}

#[test]
fn destinasi_tiada_wang_tidak_hilang() {
    let mut bank = bank_dengan(&[(1, 5_000)]);
    assert_eq!(bank.pindah(1, 9, 700), Err(Ralat::TiadaAkaun(9)));
    assert_eq!(bank.akaun(1).unwrap().baki_sen(), 5_000);
}

#[test]
fn mesej_ralat_untuk_manusia() {
    let mut bank = bank_dengan(&[(1, 150)]);
    let e = bank.akaun_mut(1).unwrap().keluar(200).unwrap_err();
    assert_eq!(e.to_string(), "baki tidak cukup (RM1.50)");
}
```

## Tugasan

1. **Library + binary nipis.** Pindahkan semuanya ke `src/lib.rs`, dengan `pub fn run() -> Result<(), Ralat>`. `main.rs` tinggal satu panggilan.
2. **Pecahkan kepada fail**, satu bagi setiap bahagian: `ralat.rs`, `wang.rs`, `akaun.rs`, `akaun/sejarah.rs`, `bank.rs`. Compiler kini menolak
   `baki_sen -= 2_000` (E0616). Betulkan melalui method, bukan dengan `pub`.
3. **Sempitkan.** `rm` → `pub(crate)`. `Sejarah` → `pub(super)`. Medan kekal private. `run` masih perlu mengulangi akaun: beri `Bank` satu method
   `semua()`.
4. **Fasad.** `mod` semuanya private dalam `lib.rs`; hanya `Akaun`, `Bank`, `Ralat` dan `run` keluar. `tests/awam.rs` mesti lulus tanpa diubah.

**Output yang dijangka:**

```text
caj akaun 2 gagal: baki tidak cukup (RM15.00)
pindah gagal: akaun 9 tiada
akaun 1: RM465.00 sepadan=true
akaun 2: RM15.00 sepadan=true
```

<details>
<summary>💡 Petunjuk 1 — susunan kerja</summary>

Pindahkan **satu** bahagian, jalankan `cargo check`, baca ralat, kemudian baru yang seterusnya. Kebanyakan ralat ialah `use` yang tertinggal (E0425, E0433) atau
`pub` yang tertinggal (E0603, E0616, E0624).
</details>

<details>
<summary>💡 Petunjuk 2 — di mana `mod sejarah;`?</summary>

Dalam `akaun.rs`, kerana failnya `src/akaun/sejarah.rs`. `lib.rs` tidak menyebutnya langsung.
</details>

<details>
<summary>💡 Petunjuk 3 — caj tahunan</summary>

`keluar(2_000)` memulangkan `Err` bagi akaun 2. Itu bukan sebab untuk menghentikan `run`: cetak mesejnya dan teruskan. Jangan guna `?` di situ.
</details>

<details>
<summary>✅ Penyelesaian</summary>

**`src/main.rs`**

```rust,ignore
fn main() -> Result<(), tabung::Ralat> {
    tabung::run()
}
```

**`src/lib.rs`**

```rust,ignore
//! Tabung: akaun yang bakinya tidak boleh diubah dari luar.

mod akaun;
mod bank;
mod ralat;
mod wang;

pub use akaun::Akaun;
pub use bank::Bank;
pub use ralat::Ralat;

use wang::rm;

pub fn run() -> Result<(), Ralat> {
    let mut bank = Bank::default();
    bank.buka(1);
    bank.buka(2);
    bank.akaun_mut(1)?.masuk(50_000)?;
    bank.pindah(1, 2, 1_500)?;

    // Caj tahunan RM20
    for id in [1, 2] {
        if let Err(e) = bank.akaun_mut(id)?.keluar(2_000) {
            println!("caj akaun {id} gagal: {e}");
        }
    }

    if let Err(e) = bank.pindah(1, 9, 100) {
        println!("pindah gagal: {e}");
    }
    for (id, a) in bank.semua() {
        println!("akaun {id}: {} sepadan={}", rm(a.baki_sen()), a.sepadan());
    }
    Ok(())
}
```

**`src/ralat.rs`**

```rust,ignore
use std::fmt;

use crate::wang::rm;

#[derive(Debug, PartialEq)]
pub enum Ralat {
    TiadaAkaun(u32),
    BakiTidakCukup { baki_sen: i64 },
    JumlahTidakSah(i64),
}

impl fmt::Display for Ralat {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Ralat::TiadaAkaun(id) => write!(f, "akaun {id} tiada"),
            Ralat::BakiTidakCukup { baki_sen } => write!(f, "baki tidak cukup ({})", rm(*baki_sen)),
            Ralat::JumlahTidakSah(sen) => write!(f, "jumlah tidak sah: {sen} sen"),
        }
    }
}
```

**`src/wang.rs`**

```rust,noplayground
pub(crate) fn rm(sen: i64) -> String {
    let tanda = if sen < 0 { "-" } else { "" };
    let sen = sen.unsigned_abs();
    format!("{tanda}RM{}.{:02}", sen / 100, sen % 100)
}
```

**`src/akaun.rs`**

```rust,ignore
mod sejarah;

use crate::ralat::Ralat;
use sejarah::Sejarah;

/// Janji: baki tidak pernah negatif, dan sentiasa sama dengan jumlah sejarah.
///
/// ```
/// let mut bank = tabung::Bank::default();
/// bank.buka(1);
/// bank.akaun_mut(1)?.masuk(500)?;
/// # Ok::<(), tabung::Ralat>(())
/// ```
///
/// Baki tidak boleh disentuh terus:
///
/// ```compile_fail,E0616
/// let mut bank = tabung::Bank::default();
/// bank.buka(1);
/// bank.akaun_mut(1)?.baki_sen = 500;
/// # Ok::<(), tabung::Ralat>(())
/// ```
#[derive(Default)]
pub struct Akaun {
    baki_sen: i64,
    sejarah: Sejarah,
}

impl Akaun {
    pub fn baki_sen(&self) -> i64 {
        self.baki_sen
    }

    pub fn sepadan(&self) -> bool {
        self.baki_sen == self.sejarah.jumlah()
    }

    pub fn masuk(&mut self, sen: i64) -> Result<(), Ralat> {
        if sen <= 0 {
            return Err(Ralat::JumlahTidakSah(sen));
        }
        self.baki_sen += sen;
        self.sejarah.rekod(sen);
        Ok(())
    }

    pub fn keluar(&mut self, sen: i64) -> Result<(), Ralat> {
        if sen <= 0 {
            return Err(Ralat::JumlahTidakSah(sen));
        }
        if sen > self.baki_sen {
            return Err(Ralat::BakiTidakCukup { baki_sen: self.baki_sen });
        }
        self.baki_sen -= sen;
        self.sejarah.rekod(-sen);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keluar_yang_gagal_tidak_mengubah_apa_apa() {
        let mut a = Akaun::default();
        a.masuk(1_000).unwrap();
        assert_eq!(a.keluar(1_001), Err(Ralat::BakiTidakCukup { baki_sen: 1_000 }));
        assert_eq!(a.keluar(-5), Err(Ralat::JumlahTidakSah(-5)));
        assert_eq!(a.sejarah.jumlah(), 1_000); // private: hanya module anak nampak
    }
}
```

**`src/akaun/sejarah.rs`**

```rust,ignore
#[derive(Default)]
pub(super) struct Sejarah {
    perubahan: Vec<i64>,
}

impl Sejarah {
    pub(super) fn rekod(&mut self, sen: i64) {
        self.perubahan.push(sen);
    }

    pub(super) fn jumlah(&self) -> i64 {
        self.perubahan.iter().sum()
    }
}
```

**`src/bank.rs`**

```rust,ignore
use std::collections::BTreeMap;

use crate::akaun::Akaun;
use crate::ralat::Ralat;

#[derive(Default)]
pub struct Bank {
    akaun: BTreeMap<u32, Akaun>,
}

impl Bank {
    pub fn buka(&mut self, id: u32) {
        self.akaun.entry(id).or_default();
    }

    pub fn akaun(&self, id: u32) -> Result<&Akaun, Ralat> {
        self.akaun.get(&id).ok_or(Ralat::TiadaAkaun(id))
    }

    pub fn akaun_mut(&mut self, id: u32) -> Result<&mut Akaun, Ralat> {
        self.akaun.get_mut(&id).ok_or(Ralat::TiadaAkaun(id))
    }

    pub fn semua(&self) -> impl Iterator<Item = (u32, &Akaun)> {
        self.akaun.iter().map(|(&id, a)| (id, a))
    }

    pub fn pindah(&mut self, dari: u32, ke: u32, sen: i64) -> Result<(), Ralat> {
        self.akaun(ke)?; // semak dahulu, supaya wang tidak keluar tanpa destinasi
        self.akaun_mut(dari)?.keluar(sen)?;
        self.akaun_mut(ke)?.masuk(sen)
    }
}
```

`cargo test` → 1 ujian unit, 3 ujian integrasi dan 2 doc test, semuanya lulus.

**Kenapa begini:**

- Logik `masuk`, `keluar` dan `pindah` tidak berubah satu baris pun. Yang berubah hanyalah **siapa yang boleh menyentuh apa**.
- Doc test `compile_fail` membuktikan bahawa medan itu private: jika seseorang menulis `pub baki_sen`, ujian itu gagal. (Pada Rust stable, kod `E0616` di situ
  tidak diperiksa; ia hanya memastikan kod itu gagal compile. Sebab itu ada kembarnya yang mesti **berjaya**.)
- `a.sejarah.jumlah()` hanya boleh diuji dari `mod tests`, bukan dari `tests/`.
</details>

## 🏆 Cabaran

1. Tambah `src/bin/baki.rs` yang mencipta dua akaun dan mencetak bakinya menggunakan **hanya** `tabung::…`. Nama apa yang anda dapati tertinggal dalam fasad?
2. Janji `Akaun` dijaga, tetapi `*bank.akaun_mut(1)? = Akaun::default();` memadamkan akaun dari luar, dan ia compile. Ubah API `Bank` supaya ini mustahil.
3. Buang `mod wang;` daripada `lib.rs`. Kemudian buang `mod tests` daripada `akaun.rs`. Yang mana memberi ralat, dan yang mana senyap?
4. Pecahkan `tabung` kepada workspace: `tabung-teras` dan `tabung-cli`. Apa jadi kepada setiap `pub(crate)`?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

**`src/bin/baki.rs`**

```rust,ignore
use tabung::{Bank, Ralat};

fn main() -> Result<(), Ralat> {
    let mut bank = Bank::default();
    for (id, sen) in [(1, 12_000), (2, 3_450)] {
        bank.buka(id);
        bank.akaun_mut(id)?.masuk(sen)?;
    }
    for (id, a) in bank.semua() {
        println!("akaun {id}: {}", tabung::rm(a.baki_sen()));
    }
    Ok(())
}
```

Yang tertinggal ialah **`rm`**. Akaun, bank dan ralat semuanya boleh dicapai, tetapi baki keluar sebagai `i64`, dan tiada cara untuk mencetaknya seperti program asal:

```text
error[E0603]: function `rm` is private
```

Dua perubahan membukanya: `pub fn rm` dalam `wang.rs`, dan `pub use wang::rm;` dalam `lib.rs` (menggantikan `use wang::rm;`). Jika hanya `lib.rs` ditukar, anda mendapat [E0364](#ralat-5-e0364--pub-use-lebih-luas-daripada-itemnya).

```text
$ cargo run --bin baki
akaun 1: RM120.00
akaun 2: RM34.50
```

`--bin` kini wajib, kerana ada dua binary. `cargo run` tanpanya memberi ralat, melainkan anda menulis `default-run = "tabung"` dalam `[package]`.

</details>

<details><summary>Jawapan 2</summary>

Masalahnya ialah `&mut Akaun` yang keluar dari `Bank`. Sesiapa yang memegang `&mut T` boleh menggantikan **keseluruhan** `T`, dan medan private tidak menghalangnya. Jadi jangan serahkan `&mut` langsung. Dalam `bank.rs`, buang `pub` daripada `akaun_mut`, dan beri dua operasi:

```rust,ignore
    fn akaun_mut(&mut self, id: u32) -> Result<&mut Akaun, Ralat> {
        self.akaun.get_mut(&id).ok_or(Ralat::TiadaAkaun(id))
    }

    pub fn masuk(&mut self, id: u32, sen: i64) -> Result<(), Ralat> {
        self.akaun_mut(id)?.masuk(sen)
    }

    pub fn keluar(&mut self, id: u32, sen: i64) -> Result<(), Ralat> {
        self.akaun_mut(id)?.keluar(sen)
    }
```

Semua pemanggil luar bertukar daripada `bank.akaun_mut(id)?.masuk(sen)` kepada `bank.masuk(id, sen)`: `run`, `src/bin/baki.rs`, `tests/awam.rs`, dan doc test. Kini:

```text
error[E0624]: method `akaun_mut` is private
```

Membuang `Default` daripada `Akaun` tidak mencukupi. Dengan `&mut` dari dua `Bank`, `std::mem::swap` masih boleh menukar dua akaun tanpa mencipta satu pun.

Doc test `compile_fail` dalam `akaun.rs` menggunakan `akaun_mut`. Ia **kekal hijau**, tetapi atas sebab yang salah: kini `akaun_mut` yang ditolak, bukan medan itu. Tukar badannya supaya ia menguji medan semula:

```rust,ignore
/// ```compile_fail,E0616
/// let mut bank = tabung::Bank::default();
/// bank.buka(1);
/// bank.akaun(1)?.baki_sen = 500;
/// # Ok::<(), tabung::Ralat>(())
/// ```
```

</details>

<details><summary>Jawapan 3</summary>

**`mod wang;` memberi ralat**, kerana dua fail lain menggunakannya:

```text
error[E0432]: unresolved import `wang`
error[E0432]: unresolved import `crate::wang`
```

**`mod tests` senyap.** `cargo test` masih hijau. Yang berubah hanyalah bilangannya: ujian unit turun daripada 1 kepada 0.

Compiler hanya mengadu tentang nama yang **digunakan** tetapi tiada. Tiada siapa memanggil `tests`, jadi tiada siapa merinduinya. Hal yang sama berlaku jika ujian itu berada dalam fail sendiri dan baris `mod tests;` yang hilang: fail itu masih ada dalam folder, tetapi tidak dikompil.

Sebab itu, selepas memindahkan ujian, bandingkan **bilangan** ujian dengan sebelumnya. Warna hijau sahaja tidak cukup.

</details>

<details><summary>Jawapan 4</summary>

```text
tabung/
├── Cargo.toml              [workspace], resolver = "3"
├── tabung-teras/           library
│   ├── src/                lib.rs, akaun.rs, akaun/sejarah.rs, bank.rs, ralat.rs, wang.rs
│   └── tests/awam.rs
└── tabung-cli/             binary
    └── src/main.rs         badan run()
```

```bash
cargo new tabung-teras --lib --vcs none
cargo new tabung-cli --vcs none
cargo add tabung-teras --path tabung-teras -p tabung-cli
```

Setiap `pub(crate)` masih compile, tetapi maksudnya **menyempit**: "crate" kini `tabung-teras` sahaja. Hanya satu item dalam makmal ini yang terkesan, iaitu `rm`. `run` berpindah ke `tabung-cli` kerana ia mencetak, dan ia memerlukan `rm`:

```text
error[E0432]: unresolved import `tabung_teras::rm`
```

Jadi `rm` mesti menjadi `pub` dan masuk ke dalam fasad, seperti jawapan 1. `ralat.rs` masih menggunakannya melalui `crate::wang::rm` tanpa perubahan. `pub(super)` pada `Sejarah` juga tidak terkesan.

```rust,ignore
use tabung_teras::{Bank, Ralat, rm};

fn main() -> Result<(), Ralat> {
    let mut bank = Bank::default();
    // … selebihnya sama seperti badan `run`
```

Itulah gunanya pecahan ini: compiler memaksa anda memutuskan apa yang benar-benar awam. Jika `run` dibiarkan dalam `tabung-teras`, tiada satu pun `pub(crate)` perlu berubah, tetapi library itu terus mencetak ke skrin.

Nama crate juga berubah. Tukar `tabung::` kepada `tabung_teras::` dalam `tests/awam.rs` dan **kedua-dua** doc test. Yang `compile_fail` tidak akan mengingatkan anda: dengan nama crate yang salah, ia tetap gagal compile, jadi ia tetap hijau.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `main.rs` ada `mod log;` dan `mod auth;`. Dalam `src/auth.rs`, bagaimana menggunakan `log`?

- A) `mod log;`  B) `use crate::log;`  C) `use log;`  D) `include!("log.rs")`

<details><summary>Jawapan</summary>

**B.** A mencari `src/auth/log.rs`. C mencari `log` dalam module semasa atau crate luar bernama `log`. D menyalin teks fail itu, jadi anda mendapat item kedua
yang berasingan.
</details>

**2. Compile atau tidak?**

```rust
mod induk {
    fn sulit() -> i32 {
        7
    }

    pub mod anak {
        pub fn intai() -> i32 {
            super::sulit()
        }
    }
}

fn main() {
    println!("{}", induk::anak::intai());
}
```

<details><summary>Jawapan</summary>

**Compile**, mencetak `7`. Anak nampak item private leluhurnya. `main` sendiri tidak boleh memanggil `induk::sulit()`.
</details>

**3. Compile atau tidak?**

```rust,compile_fail,E0451
mod tetapan {
    pub struct Tetapan {
        pub hos: String,
        port: u16,
    }

    pub fn port(t: &Tetapan) -> u16 {
        t.port
    }
}

fn main() {
    let t = tetapan::Tetapan { hos: "x".into(), port: 0 };
    println!("{} {}", t.hos, tetapan::port(&t));
}
```

<details><summary>Jawapan</summary>

**Tidak** (E0451). Satu medan private sudah cukup untuk menghalang struct literal dari luar. Inilah yang memaksa semua orang melalui `baru()`.
</details>

**4. Cari bug.** Rakan anda menambah `src/cukai.rs` dengan lima ujian. CI hijau, tetapi laporan menunjukkan bilangan ujian yang sama seperti semalam.

<details><summary>Jawapan</summary>

`mod cukai;` tertinggal. Perhatikan **bilangan** ujian, bukan hanya warnanya.
</details>

**5. Terangkan.** Kenapa `main.rs` nipis dan logik dalam `lib.rs`?

<details><summary>Jawapan</summary>

`tests/`, doc test, `benches/` dan binary lain hanya boleh menggunakan **library**. Logik dalam `main.rs` tidak boleh dicapai oleh mereka, dan menulis `mod` yang sama
di kedua-dua tempat mencipta jenis berganda.
</details>

**6. Senario.** Anda memindahkan `parser::json::Pembaca` ke `parser::format::json::Pembaca` dalam library. Lima projek yang menggunakannya rosak. Apa yang patut
dibuat dari awal?

<details><summary>Jawapan</summary>

Fasad: `mod parser;` private, dengan `pub use parser::json::Pembaca;` di `lib.rs`. Pengguna menulis `nama::Pembaca`, dan susunan dalam bebas berubah. (Untuk sekarang,
kekalkan laluan lama dengan `pub use` juga.)
</details>

---

# 📌 Intipati

- Fail tidak wujud sehingga ada `mod`. Tiada amaran; perhatikan bilangan ujian.
- `mod` sekali, oleh induk. `use` di mana-mana yang perlu, dan ia tidak diwarisi.
- Private = module ini dan keturunannya. Struct dan `main` dalam module yang sama → tiada perlindungan.
- `pub` pada struct tidak membuka medannya. Biarkan medan private, dan beri method.
- `pub(crate)` sebagai lalai dalam library; `pub` hanya untuk API.
- `pub use` di punca = API. Susunan fail = butiran dalaman.
- `lib.rs` wujud → `main.rs` tanpa `mod`.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Cargo & Projek](cargo.md) | Dependency, features, workspace |
| [Struktur Aplikasi](struktur_aplikasi.md) | Susunan penuh API, web app dan CLI |
| [Unit Testing](unit_testing.md) | Unit, integration dan doc test |
| [Struct & Enum](struct_enum.md) | Constructor dan medan private |
| [Destructuring](destructuring.md) | Pattern `..` bila medan private |
| [Benchmarking](benchmarking.md) | `benches/` juga perlukan `lib.rs` |

---

# 📋 Rujukan Pantas — Modules Cheat Sheet

```text
mod a { .. }              module dalam fail ini
mod a;                    module dalam a.rs atau a/mod.rs
use crate::a::B;          nama pendek, dari punca crate
use super::*;             semua milik induk (biasa dalam mod tests)
use a::{self, B, C as D}; module, item, dan nama lain
pub use a::B;             eksport semula (fasad)
pub(crate) use a::B;      eksport semula dalam crate sahaja
```

| Saya nampak… | Semak… |
|---|---|
| E0583 *file not found for module* | Niat anda `use`, bukan `mod`? Fail di folder yang betul? |
| E0432 *unresolved import* | Laluan bermula dengan `crate::`? Fasad tertinggal nama? |
| E0433 *cannot find …* | `use` di dalam module **ini**? |
| E0603 / E0616 | Patutkah ia `pub(crate)`, atau patutkah ada method? |
| E0308 dengan dua nama yang sama | `mod` ditulis dalam `lib.rs` dan `main.rs`? |
| Ujian tidak muncul | `mod` tertinggal? `cargo test -- --list` |

---

*Folder untuk manusia, `mod` untuk compiler, `pub` untuk janji.* 🦀
