# 🏗️ Struct & Enum dalam Rust — Beginner to Advanced

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md)
>
> 🎯 **Anda akan boleh:**
> - model data dengan struct, tuple struct dan enum
> - tulis method dalam blok `impl` dan pilih `&self`/`&mut self`/`self`
> - guna enum dengan data dan `match` yang exhaustive
> - baca dan betulkan 5 ralat struct/enum yang paling biasa
>
> ➡️ **Seterusnya:** [Match & Pattern Matching](match_advanced.md) · 🔗 **Berkaitan:** [Option & Result](option_result.md), [Derive](derive_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk struct, tuple struct, unit struct, enum (termasuk enum
> dengan data), blok `impl`/method, derive asas dan susun atur memori struct/enum. `match`
> lanjutan (guard, julat, or-pattern, `@`, match ergonomics) ada dalam
> [Match & Pattern Matching](match_advanced.md); API penuh `Option`/`Result` dan `?` dalam
> [Option & Result](option_result.md); senarai derive dalam [Derive](derive_guide.md); corak
> Builder/type-state dalam [Design Patterns](design_patterns.md).

---

## 🎬 Senario: Status Staf yang Boleh Salah Eja

Sistem HR kecil bermula dengan pemboleh ubah dan `HashMap<String, String>` yang mudah:

```php
$pekerja = [
    'nama'     => 'Ali Ahmad',
    'bahagian' => 'ICT',
    'gred'     => 'Gred44',
    'status'   => 'Tetap',
];
```

Kemudian keperluan bertambah. Sebahagian staf ialah **kontrak** dengan tarikh tamat, sebahagian
sedang **percubaan** dengan bilangan bulan, dan sebahagian sudah **bersara**. Pasukan cuba
menyimpan semuanya sebagai teks:

```text
status: "Tetap"                    → okay
status: "Kontrak 2026-06-30"       → perlu dipecah kemudian
status: "Percubaan 3"              → perlu dipecah kemudian
status: "Kontrk 2026-06-30"        → salah eja… tetapi program tetap jalan!
```

Empat masalah muncul:

1. **Status salah eja diterima.** `match` pada `String` menggunakan `_ => "Tetap"` sebagai
   fallback, jadi `"Kontrk"` dilayan seperti staf tetap. Tiada ralat, tiada amaran.
2. **Medan tertinggal.** Koleksi berasingan untuk `nama`, `bahagian`, `gred` dan `emel`
   membolehkan ada rekod yang tiada `emel` atau salah pasangan `bahagian`.
3. **Perubahan tidak selamat.** Fungsi cuba mengubah gred staf tanpa `mut`, atau cuba
   memulangkan `self.nama` daripada method `&self` lalu memindahkan `String` keluar.
4. **Varian baharu terlupa.** Apabila `Berhenti` ditambah, `match` lama masih ada `_`, jadi
   tiada siapa dipaksa mengemas kini logik.

Penyelesaian Rust bukan "lebih banyak `if`". Kita **bentuk data** supaya keadaan tidak sah
tidak dapat dibina:

- **`struct Staf`** mengumpulkan semua medan sekali gus; tertinggal medan → ralat compile.
- **`enum Status`** dengan data (`Kontrak { tamat }`, `Percubaan { bulan }`) menjadikan setiap
  keadaan eksplisit; ejaan salah bukan nilai `Status`.
- **`impl Staf`** meletakkan tingkah laku bersama data: `&self` membaca, `&mut self` mengubah,
  `mut self` membina secara chaining.
- **`Option<String>`** untuk emel pilihan, **`Result<(), String>`** untuk operasi yang boleh
  gagal seperti tambah nombor pendua atau naik gred staf tidak aktif.
- **`match` exhaustive**: tambah variant baharu → compiler menunjukkan setiap `match` yang
  perlu dikemas kini.

Bab ini membina semua blok itu satu per satu, dan berakhir dengan makmal **Sistem Pengurusan
Staf** yang lengkap.

## 🤔 Fikir Dulu

Jawab sebelum membaca. Jawapan ada dalam bab ini.

1. `let p2 = p1;` untuk `struct Pekerja { nama: String, id: u32 }` — kenapa `p1.nama` tidak
   boleh digunakan selepas itu, sedangkan `p1.id` masih boleh?
2. Kenapa `struct Meter(f64)` lebih selamat daripada `f64` kosong untuk menyimpan jarak?
3. Bolehkah satu nilai `enum Status { Tetap, Kontrak { tamat: String } }` menyimpan `Tetap`
   **dan** `Kontrak` serentak? Kenapa enum dipanggil "jumlah" (sum type)?
4. Method `fn nama(&self) -> String { self.nama }` gagal dengan E0507. Penerima apa yang
   sesuai, dan apa bezanya `&self`, `&mut self` dan `mut self`?

<details>
<summary>💡 Petunjuk</summary>

1. Fikir tentang `Copy` vs move untuk `String`; lihat [Ownership](ownership.md) dan
   [Move vs Copy](move_vs_copy.md).
2. Dua nilai `f64` boleh dicampur tanpa sedar (`Meter` + `f64`); jenis pembungkus menghalang
   campuran unit.
3. Enum menyimpan **satu** tag aktif; payload variant lain tidak wujud serentak. Saiz dan
   niche dibincangkan di [Di Bawah Tabir](#-di-bawah-tabir-susun-atur-struct-enum-dan-niche).
4. `&self` hanya meminjam; `String` tidak `Copy`; lihat jadual penerima dalam
   [BAB 2](#bab-2-struct-methods-dengan-impl-) dan Ralat 3 di bawah.
</details>

---

## 🗺️ Visual: Borang, Tag Aktif dan Penerima Method

```text
STRUCT = PRODUK (semua medan wujud serentak)     ENUM = JUMLAH (satu variant aktif)

struct Staf {                                     enum Status {
    no: String,                                       Tetap,
    nama: String,                                     Kontrak { tamat: String },
    gaji: f64,                                        Percubaan { bulan: u8 },
    status: Status,                                   Bersara,
}                                                 }

Staf dalam memori:                                Status dalam memori:
┌──────────┬──────────────────────┐               ┌──────┬──────────────────────────────┐
│ no       │ String (ptr,len,cap) │──┐            │ tag  │ payload variant terbesar     │
│ nama     │ String (ptr,len,cap) │──┼─▶ heap     │ 0..3 │ (String = ptr + len + cap)   │
│ gaji     │ f64                  │  │            └──────┴──────────────────────────────┘
│ status   │ tag + payload        │  │              Satu nilai: SATU tag sahaja.
└──────────┴──────────────────────┘  │
                                     │            Nilai sah:
                                     │              Status::Tetap
                                     │              Status::Kontrak { tamat: "2026-06-30".into() }
                                     │            Bukan nilai Status:
                                     │              "Kontrk"   ← tiada tag sedemikian
```

```text
PENERIMA METHOD                     CONTOH PANGGILAN              SELEPAS PANGGILAN
fn baca(&self)                      s.baca()                      s masih dimiliki pemanggil
fn ubah(&mut self)                  let mut s = ...; s.ubah()     s masih dimiliki (binding mut)
fn tukar(self) -> Self              let s = s.tukar()             s lama dipindahkan
fn baru(...) -> Self (tiada self)   Staf::baru(...)               associated function, bukan method

Di bawah tabir: method TIDAK menambah medan pada nilai. Ia fungsi yang menerima self
sebagai argumen tersembunyi; setiap nilai Staf kekal hanya dengan medannya.
```

```text
TIGA KEPUTUSAN REKA BENTUK:
  data berkaitan yang sentiasa wujud serentak?  → struct
  satu daripada beberapa kemungkinan?            → enum
  tingkah laku atas nilai?                      → impl { method }

  medan pilihan?                                → Option<T>
  operasi boleh gagal dengan sebab?             → Result<T, E>
```

---

## 📚 Analogi: Borang Staf dan Cop Pilihan

| Dalam Rust | Dalam pejabat | Maksud |
|---|---|---|
| `struct Staf` | Borang dengan ruang bernama | Semua ruangan wujud serentak; borang yang tidak lengkap ditolak |
| Medan struct | Ruangan "Nama", "ID", "Gaji" | Diakses dengan `.`; ubah perlu binding `mut` |
| `tuple struct` | Slip bernombor dengan cop jenis "Meter" | Posisi `.0`, `.1`; nama jenis menghalang campuran unit |
| `unit struct` | Cop kosong "Telah Disemak" | Tiada data; penanda jenis atau pelaksanaan trait |
| `enum` | Cop pilihan: TETAP / KONTRAK / BERSARA | Hanya satu cop boleh dicap pada satu borang |
| Enum dengan data | Cop KONTRAK dengan ruang tarikh | Ruang tambahan hanya wujud untuk pilihan itu |
| `impl` | Manual prosedur di belakang kaunter | Kumpulan method yang menerima borang sebagai `self` |
| `&self` | Pegawai membaca borang tanpa mengambilnya | Pinjam kongsi; pemanggil masih pemilik |
| `&mut self` | Pegawai mengemas kini borang di kaunter | Pinjam eksklusif; pemanggil perlu `let mut` |
| `self` | Borang diserahkan untuk diproses | Pemilikan dipindahkan; sesuai untuk builder |
| `match` exhaustive | Senarai semak semua cop | Jika satu cop tiada prosedur, compiler tolak |
| `Option<T>` | Ruangan "Emel (jika ada)" | Ada nilai atau tiada; bukan `null` |
| `Result<T, E>` | Nota "Diterima / Ditolak: sebab" | Berjaya atau gagal dengan sebab yang boleh dibaca |

Pegawai tidak boleh menulis "Kontrk" pada cop pilihan; cop itu memang tiada dalam bekas cop.
Itulah yang Rust lakukan dengan enum: nilai yang tidak sah sukar dibina, bukan sekadar
diperiksa kemudian.

---

## Peta Pembelajaran

```text
Bab 1  → Struct Asas: borang, medan, mut, update syntax, Debug/Display
Bab 2  → impl: associated function, method &self/&mut self/self, builder chaining
Bab 3  → Tuple Struct & Unit Struct: newtype dan penanda jenis
Bab 4  → Enum Asas: satu daripada beberapa pilihan
Bab 5  → Enum dengan Data: state machine dan payload per variant
Bab 6  → match pada Enum: expression dan exhaustiveness
Bab 7  → Option<T>: jambatan ke Option & Result
Bab 8  → Result<T, E>: jambatan ke Option & Result
Bab 9  → Gabungan Ringkas: struct + enum + Option + Result
🔬     → Di Bawah Tabir: susun atur, saiz, alignment dan niche
🧪     → Dari Salah ke Betul: 5 ralat struct/enum yang biasa
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Sistem Pengurusan Staf
✅     → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan · 📋 Rujukan Pantas
```

---

# BAB 1: Struct Asas 🏗️

## Apa Itu Struct?

```text
Struct = kumpulan data yang ada nama medan.

Macam borang pendaftaran pekerja:
  ┌───────────────────────────────────┐
  │  Borang Pendaftaran Pekerja       │
  ├───────────────────────────────────┤
  │  Nama:     Ali Ahmad              │
  │  ID:       1001                   │
  │  Gaji:     4500.00                │
  │  Aktif:    Ya                     │
  └───────────────────────────────────┘

Dalam Rust:
  struct Pekerja {
      nama:  String,
      id:    u32,
      gaji:  f64,
      aktif: bool,
  }
```

Struct ialah **jenis produk**: semua medan wujud serentak dalam satu nilai. Jika anda datang
dari PHP, fikirkan `struct` sebagai data dan `impl` (Bab 2) sebagai tempat method—bukan `class`
dengan constructor ajaib. Rust tiada `new` terbina; anda tulis fungsi biasa untuk membina nilai.

```rust
struct Pekerja {
    nama:  String,
    id:    u32,
    gaji:  f64,
    aktif: bool,
}

fn main() {
    // Buat nilai — semua medan mesti diisi.
    let pekerja1 = Pekerja {
        nama:  String::from("Ali Ahmad"),
        id:    1001,
        gaji:  4500.0,
        aktif: true,
    };

    // Akses medan dengan .
    println!("Nama: {}", pekerja1.nama);
    println!("ID:   {}", pekerja1.id);
    println!("Gaji: RM{:.2}", pekerja1.gaji);

    // Ubah medan perlu binding mut.
    let mut pekerja2 = Pekerja {
        nama:  String::from("Siti Hawa"),
        id:    1002,
        gaji:  3800.0,
        aktif: true,
    };
    pekerja2.gaji = 4200.0;
    println!("Gaji baru Siti: RM{:.2}", pekerja2.gaji);

    // Struct update syntax — baki medan dari nilai lain.
    let pekerja3 = Pekerja {
        nama: String::from("Amin Razak"),
        id:   1003,
        ..pekerja2 // gaji dan aktif (Copy) disalin dari pekerja2
    };
    println!("{} gaji: RM{:.2}", pekerja3.nama, pekerja3.gaji); // 4200.00
}
```

Beberapa perkara penting:

- **Medan wajib lengkap.** `Pekerja { nama: ..., id: ..., gaji: ... }` tanpa `aktif` gagal
  dengan E0063 (Ralat 1). Guna `..Default::default()` jika jenis derive `Default` (lihat
  [Derive](derive_guide.md#bahagian-5-default-)).
- **Mutability ialah sifat binding.** `let p = ...` tidak boleh mengubah `p.gaji`; `let mut p`
  boleh. Struct itu sendiri tiada "versi mutable" dan "versi immutable".
- **Struct update syntax memindahkan atau menyalin baki medan.** Jika medan baki bukan `Copy`
  (contoh `String`), pemilikan medan itu berpindah ke nilai baharu. Jika anda masih perlu nilai
  lama, klon dahulu atau tukar medan tersebut secara eksplisit. Lihat
  [Move vs Copy](move_vs_copy.md).
- **Struct dengan `String` tidak `Copy`.** `let p2 = p1;` memindahkan `p1`; selepas itu `p1`
  tidak sah (E0382). Ini topik [Ownership](ownership.md), dan Brain Teaser di bawah menguji
  kesan pada medan struct.

---

## Debug & Display untuk Struct

`{:?}` memerlukan trait `Debug`; `{}` memerlukan `Display`. `Debug` boleh di-derive,
`Display` **tidak boleh** di-derive—anda tulis `impl std::fmt::Display` sendiri.

```rust
use std::fmt;

#[derive(Debug, Clone)]
struct Titik {
    x: f64,
    y: f64,
}

impl fmt::Display for Titik {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "({}, {})", self.x, self.y)
    }
}

#[derive(Debug)]
struct Segiempat {
    sudut_kiri_atas: Titik,
    lebar: f64,
    tinggi: f64,
}

fn main() {
    let t = Titik { x: 3.0, y: 4.0 };
    let s = Segiempat {
        sudut_kiri_atas: Titik { x: 0.0, y: 0.0 },
        lebar: 10.0,
        tinggi: 5.0,
    };

    println!("{}", t);      // (3, 4)          ← Display manual
    println!("{:?}", t);    // Titik { x: 3.0, y: 4.0 }
    println!("{:#?}", s);   // Debug pretty-print dengan indent

    let t2 = t.clone();
    println!("Asal: {} Klon: {}", t, t2);
}
```

| Keperluan | Trait | Cara |
|---|---|---|
| Cetak untuk pembangun (`{:?}`, `{:#?}`) | `Debug` | `#[derive(Debug)]` (semua medan mesti `Debug`) |
| Cetak untuk pengguna (`{}`) | `Display` | Tulis `impl fmt::Display` manual |
| Salinan eksplisit `.clone()` | `Clone` | `#[derive(Clone)]` |
| Salinan implicit `let b = a;` | `Copy` | `#[derive(Copy, Clone)]`, hanya jika semua medan `Copy` |
| Perbandingan `==`, `!=` | `PartialEq` | `#[derive(PartialEq)]` (dan `Eq` jika sesuai) |

Senarai penuh derive berangkai (`Default`, `Hash`, `PartialOrd`/`Ord`, `Debug` vs `Display`
dan derive tersuai) ada dalam [Derive](derive_guide.md#bahagian-1-debug--display-). Di sini
cukup ingat: `#[derive(Debug)]` memberi `{:?}`, tetapi tidak memberi `{}`.

---

## 🧠 Brain Teaser #1

Apa yang akan berlaku bila kod ini dijalankan?

```rust,compile_fail,E0382
struct Buku {
    tajuk: String,
    halaman: u32,
}

fn main() {
    let b1 = Buku {
        tajuk: String::from("Rust Programming"),
        halaman: 500,
    };

    let b2 = b1; // apa jadi pada b1?

    println!("{}", b2.tajuk);
    println!("{}", b1.tajuk); // adakah ini OK?
}
```

<details>
<summary>👀 Jawapan</summary>

**Tidak compile!** Ralat E0382: `borrow of moved value: b1`.

`let b2 = b1;` memindahkan pemilikan seluruh struct—termasuk `String` dalam `tajuk`—daripada
`b1` kepada `b2`. Selepas itu `b1` tidak lagi sah, walaupun `b1.halaman` ialah `u32`.

**Penyelesaian:**

```rust,ignore
#[derive(Debug, Clone)]
struct Buku {
    tajuk: String,
    halaman: u32,
}

// Cara 1: klon eksplisit (perlukan #[derive(Clone)])
let b2 = b1.clone();

// Cara 2: pinjam, jangan pindah
let b2 = &b1; // b2: &Buku; b2.tajuk masih boleh dicetak
println!("{}", b1.tajuk); // masih sah kerana b1 hanya dipinjam

// Cara 3: guna b1 dahulu, atau bina semula medan yang diperlukan
```

Ini kesan **ownership** pada struct: struct yang semua medannya `Copy` (contohnya hanya
`u32`/`f64`) boleh disalin secara automatik jika derive `Copy`; struct dengan `String` tidak.
Lihat [Ownership](ownership.md) dan [Move vs Copy](move_vs_copy.md).
</details>

---

# BAB 2: Struct Methods dengan impl 🔧

## Tambah Methods

`impl` meletakkan fungsi yang berkait dengan jenis. Dua bentuk:

- **Associated function** — tiada parameter `self`; dipanggil `Jenis::nama(...)`. Lazimnya
  digunakan sebagai constructor (`Bulatan::baru`).
- **Method** — ada parameter `self` (atau `&self`, `&mut self`); dipanggil `nilai.nama(...)`.

```rust
#[derive(Debug, Clone)]
struct Bulatan {
    radius: f64,
}

// impl block — tempat letak method untuk Bulatan
impl Bulatan {
    // Associated function (tiada self) — "static method" / constructor
    fn baru(radius: f64) -> Bulatan {
        Bulatan { radius }
    }

    // &self — pinjam untuk baca; pemanggil masih pemilik
    fn luas(&self) -> f64 {
        std::f64::consts::PI * self.radius * self.radius
    }

    fn perimeter(&self) -> f64 {
        2.0 * std::f64::consts::PI * self.radius
    }

    // &mut self — pinjam eksklusif untuk ubah; pemanggil perlu let mut
    fn skala(&mut self, faktor: f64) {
        self.radius *= faktor;
    }

    // self — ambil pemilikan; nilai lama dipindahkan ke sini
    fn dengan_radius_baru(self, radius_baru: f64) -> Bulatan {
        Bulatan { radius: radius_baru }
    }

    fn huraian(&self) -> String {
        format!("Bulatan(r={:.2}, luas={:.2})", self.radius, self.luas())
    }
}

fn main() {
    // Panggil associated function dengan ::
    let mut b = Bulatan::baru(5.0);

    println!("{}", b.huraian());
    println!("Luas:      {:.4}", b.luas());
    println!("Perimeter: {:.4}", b.perimeter());

    b.skala(2.0); // radius jadi 10.0
    println!("Selepas skala 2x: {}", b.huraian());

    // Consume dan pulangkan nilai baharu
    let b2 = b.dengan_radius_baru(3.0);
    // b tidak lagi boleh digunakan di sini (moved)
    println!("Bulatan baru: {}", b2.huraian());
}
```

| Penerima | Boleh baca medan? | Boleh ubah medan? | Pemanggil selepas panggilan |
|---|---|---|---|
| `&self` | Ya | Tidak | Masih memiliki nilai; boleh guna semula |
| `&mut self` | Ya | Ya | Masih memiliki nilai; binding perlu `mut` |
| `self` | Ya | Ya (pada nilai yang dimiliki) | Nilai dipindahkan ke method |
| `mut self` | Ya | Ya | Sama seperti `self`; `mut` membolehkan medan diubah di dalam |
| tiada `self` | — | — | Associated function: `Jenis::fungsi(...)` |

Peraturan yang sering menjimatkan masa:

- Jika method hanya membaca, guna `&self`. Jangan minta `&mut self` atau `self` tanpa sebab.
- Jika method mengubah medan, guna `&mut self`, dan pemanggil mesti mempunyai `let mut`.
- Jika method "menggantikan" nilai (builder, `with_...`, `into_...`), guna `self` atau
  `mut self` dan pulangkan `Self`. Pemanggil lama tidak boleh menggunakan nilai yang telah
  dipindahkan.
- Method boleh memanggil method lain pada `self`: `self.luas()` dalam `huraian` di atas.
- `Self` ialah alias untuk nama jenis dalam `impl`; `fn baru(...) -> Self` sama dengan
  `-> Bulatan`.

---

## Method Chaining — Builder Pattern

Dengan `mut self -> Self`, setiap panggilan mengambil nilai, mengubah satu medan, dan
memulangkan nilai itu untuk panggilan seterusnya. Ini asas **builder chaining**:

```rust
#[derive(Debug)]
struct PembuatSQL {
    jadual: String,
    medan: Vec<String>,
    syarat: Vec<String>,
    had: Option<u32>,
}

impl PembuatSQL {
    fn baru(jadual: &str) -> Self {
        PembuatSQL {
            jadual: jadual.to_string(),
            medan: Vec::new(),
            syarat: Vec::new(),
            had: None,
        }
    }

    fn pilih(mut self, medan: &str) -> Self {
        self.medan.push(medan.to_string());
        self
    }

    fn di_mana(mut self, syarat: &str) -> Self {
        self.syarat.push(syarat.to_string());
        self
    }

    fn had(mut self, n: u32) -> Self {
        self.had = Some(n);
        self
    }

    fn bina(&self) -> String {
        let medan = if self.medan.is_empty() {
            "*".to_string()
        } else {
            self.medan.join(", ")
        };

        let mut sql = format!("SELECT {} FROM {}", medan, self.jadual);

        if !self.syarat.is_empty() {
            sql.push_str(" WHERE ");
            sql.push_str(&self.syarat.join(" AND "));
        }

        if let Some(n) = self.had {
            sql.push_str(&format!(" LIMIT {}", n));
        }

        sql
    }
}

fn main() {
    let sql = PembuatSQL::baru("pekerja")
        .pilih("nama")
        .pilih("gaji")
        .di_mana("aktif = true")
        .di_mana("gaji > 3000")
        .had(10)
        .bina();

    println!("{}", sql);
    // SELECT nama, gaji FROM pekerja WHERE aktif = true AND gaji > 3000 LIMIT 10
}
```

Rantaian ini berfungsi kerana setiap method mengambil pemilikan `self` dan memulangkan `Self`;
tiada `&mut` diperlukan dan tiada nilai perantaraan yang perlu disimpan dalam pemboleh ubah.
Corak Builder yang lebih lengkap—type-state (menghalang `bina()` sebelum medan wajib diisi),
validasi yang memulangkan `Result`, dan `Default`—ada dalam
[Design Patterns › Builder Pattern](design_patterns.md#bahagian-1-builder-pattern-).

---

# BAB 3: Tuple Struct & Unit Struct 📦

## Tuple Struct — Struct dengan Posisi

Tuple struct mempunyai nama jenis tetapi medannya diakses mengikut kedudukan (`.0`, `.1`, …).
Gunakannya untuk **newtype**: membungkus satu nilai dengan nama jenis supaya unit atau makna
tidak bercampur.

```rust
struct Meter(f64);
struct Kilogram(f64);
struct Warna(u8, u8, u8); // RGB

impl Meter {
    fn ke_km(&self) -> f64 {
        self.0 / 1000.0
    }

    fn tambah(&self, lain: &Meter) -> Meter {
        Meter(self.0 + lain.0)
    }
}

impl Kilogram {
    fn ke_gram(&self) -> f64 {
        self.0 * 1000.0
    }
}

impl Warna {
    fn html(&self) -> String {
        format!("#{:02X}{:02X}{:02X}", self.0, self.1, self.2)
    }
}

fn main() {
    let jarak = Meter(1500.0);
    let berat = Kilogram(75.0);
    let merah = Warna(255, 0, 0);
    let biru = Warna(0, 0, 255);

    println!("{}m = {}km", jarak.0, jarak.ke_km());
    println!("{}kg = {}g", berat.0, berat.ke_gram());
    println!("Merah: {}", merah.html()); // #FF0000
    println!("Biru:  {}", biru.html());  // #0000FF

    // Destructure tuple struct
    let Meter(nilai) = jarak;
    let Warna(r, g, b) = merah;
    println!("Jarak: {}m, R={} G={} B={}", nilai, r, g, b);

    // Type safety: Meter dan Kilogram ialah jenis berbeza.
    let j1 = Meter(100.0);
    let j2 = Meter(200.0);
    let j3 = j1.tambah(&j2);
    println!("{}m + {}m = {}m", j1.0, j2.0, j3.0);
}
```

Kenapa tidak guna `f64` sahaja? Kerana `Meter(5.0) + Kilogram(3.0)` tidak masuk akal, tetapi
dua `f64` boleh dicampur tanpa amaran. Newtype menjadikan unit sebahagian daripada jenis.
Tuple struct juga berguna untuk membungkus satu nilai demi melaksanakan trait luar (lihat
[Traits](trait_system.md) dan [Type Conversions](type_conversions.md) untuk pembungkus newtype
dan trait `From`).

## Unit Struct — Struct Tanpa Data

Unit struct tiada medan langsung:

```rust
// Unit struct — tiada data, saiz sifar, berguna untuk traits/penanda
struct Pencatat;
struct PencatatSenyap;

trait Log {
    fn log(&self, mesej: &str);
}

impl Log for Pencatat {
    fn log(&self, mesej: &str) {
        println!("[LOG] {}", mesej);
    }
}

impl Log for PencatatSenyap {
    fn log(&self, _mesej: &str) {
        // Tidak buat apa-apa!
    }
}

fn buat_kerja(logger: &dyn Log) {
    logger.log("Mula kerja");
    // buat kerja...
    logger.log("Kerja selesai");
}

fn main() {
    let log = Pencatat;
    let senyap = PencatatSenyap;

    println!("=== Dengan log ===");
    buat_kerja(&log);

    println!("=== Tanpa log ===");
    buat_kerja(&senyap);
}
```

> ℹ️ Contoh ini menggunakan `trait` dan `&dyn Log` sebelum bab trait. Buat masa ini, anggap
> `trait` sebagai kontrak method dan `&dyn Log` sebagai "apa-apa jenis yang melaksanakan
> kontrak itu". Penjelasan penuh ada dalam [Trait System](trait_system.md).

Dua unit struct (`Pencatat` dan `PencatatSenyap`) ialah **jenis berasingan** walaupun kedua-dua
mengambil 0 bait. Unit struct sering menjadi penanda jenis, pelaksanaan trait tanpa keadaan,
atau jenis ralat tanpa data (`struct TiadaAkses;`).

---

# BAB 4: Enum Asas 🎭

## Apa Itu Enum?

```text
Enum = "salah satu daripada beberapa kemungkinan"

Macam status lampu isyarat:
  ┌─────────────────────────────────────┐
  │  enum LampuIsyarat {                │
  │      Merah,    // BERHENTI          │
  │      Kuning,   // BERHATI-HATI      │
  │      Hijau,    // PERGI             │
  │  }                                  │
  └─────────────────────────────────────┘

  Lampu HANYA boleh ada SATU keadaan pada satu masa.
  Tidak mungkin Merah DAN Hijau serentak!
```

Enum ialah **jenis jumlah** (sum type): nilai ialah salah satu daripada variant yang disenaraikan.
Variant asas dipanggil **unit variant** kerana ia tidak membawa data.

```rust
// Define enum
#[derive(Debug, PartialEq)]
enum Hari {
    Isnin,
    Selasa,
    Rabu,
    Khamis,
    Jumaat,
    Sabtu,
    Ahad,
}

impl Hari {
    fn adalah_hujung_minggu(&self) -> bool {
        matches!(self, Hari::Sabtu | Hari::Ahad)
    }

    fn nama(&self) -> &str {
        match self {
            Hari::Isnin => "Isnin",
            Hari::Selasa => "Selasa",
            Hari::Rabu => "Rabu",
            Hari::Khamis => "Khamis",
            Hari::Jumaat => "Jumaat",
            Hari::Sabtu => "Sabtu",
            Hari::Ahad => "Ahad",
        }
    }
}

fn main() {
    let hari_ini = Hari::Rabu;
    println!("Hari: {}", hari_ini.nama());
    println!("Hujung minggu? {}", hari_ini.adalah_hujung_minggu());

    // Perbandingan perlu #[derive(PartialEq)]
    if hari_ini == Hari::Jumaat {
        println!("Yeay! Hari Jumaat!");
    } else {
        println!("Bukan hari Jumaat lagi...");
    }

    // Dalam Vec
    let jadual = vec![Hari::Isnin, Hari::Rabu, Hari::Jumaat];
    for h in &jadual {
        println!("{}", h.nama());
    }
}
```

Perkara yang perlu diingat:

- Variant diakses dengan `Enum::Variant`, contohnya `Hari::Rabu`.
- `==` memerlukan `PartialEq`; `match` tidak memerlukannya kerana compiler memeriksa variant
  secara terus.
- Enum juga boleh mempunyai `impl` dan method seperti struct.
- `matches!(self, Hari::Sabtu | Hari::Ahad)` ialah ringkasan untuk `match` yang memulangkan
  `bool`. Or-pattern `|` diterangkan lebih lanjut dalam
  [Match & Pattern Matching](match_advanced.md).
- `match self` mesti menangani semua variant; lihat Bab 6.

## 🧠 Brain Teaser #2

Tulis enum `ArahKompas` dengan 4 nilai (`Utara`, `Selatan`, `Timur`, `Barat`) dan method
`bertentangan` yang memulangkan arah bertentangan.

<details>
<summary>👀 Jawapan</summary>

```rust
#[derive(Debug, PartialEq)]
enum ArahKompas {
    Utara,
    Selatan,
    Timur,
    Barat,
}

impl ArahKompas {
    fn bertentangan(&self) -> ArahKompas {
        match self {
            ArahKompas::Utara => ArahKompas::Selatan,
            ArahKompas::Selatan => ArahKompas::Utara,
            ArahKompas::Timur => ArahKompas::Barat,
            ArahKompas::Barat => ArahKompas::Timur,
        }
    }
}

fn main() {
    let arah = ArahKompas::Utara;
    let lawan = arah.bertentangan();
    println!("{:?} ↔ {:?}", arah, lawan); // Utara ↔ Selatan
}
```
</details>

---

# BAB 5: Enum dengan Data 💾

## Enum Boleh Simpan Data!

```text
Ini yang membezakan enum Rust dari enum bahasa lain!
Setiap variant boleh ada data berbeza.

enum Mesej {
    Berhenti,                    // tiada data (unit variant)
    Gerak { x: i32, y: i32 },   // struct-like variant
    Tulis(String),               // tuple-like variant
    TukarWarna(u8, u8, u8),      // beberapa nilai posisi
}
```

```rust
#[derive(Debug)]
enum Mesej {
    Berhenti,
    Gerak { x: i32, y: i32 },
    Tulis(String),
    TukarWarna(u8, u8, u8),
}

impl Mesej {
    fn proses(&self) {
        match self {
            Mesej::Berhenti => println!("⏹ Berhenti!"),
            Mesej::Gerak { x, y } => println!("→ Gerak ke ({}, {})", x, y),
            Mesej::Tulis(teks) => println!("✏ Tulis: {}", teks),
            Mesej::TukarWarna(r, g, b) => println!("🎨 Warna: RGB({},{},{})", r, g, b),
        }
    }
}

fn main() {
    let mesej_list = vec![
        Mesej::Gerak { x: 10, y: 20 },
        Mesej::Tulis(String::from("Hello, Rust!")),
        Mesej::TukarWarna(255, 128, 0),
        Mesej::Berhenti,
    ];

    for m in &mesej_list {
        m.proses();
    }
}
```

Setiap variant membawa datanya sendiri; data itu hanya wujud apabila variant tersebut aktif.
Dalam `proses(&self)`, `match self` meminjam enum, jadi `teks` ialah `&String`, `x`/`y` ialah
`&i32`, dan tiada nilai dipindahkan. Ini **match ergonomics**; butiran lanjut ada dalam
[Match & Pattern Matching](match_advanced.md).

## Enum untuk State Machine

Enum dengan data sesuai untuk **state machine**: setiap keadaan membawa maklumat yang
berkaitan dengannya sahaja, dan keadaan yang tidak sah tidak boleh diwakili.

```rust
#[derive(Debug, PartialEq)]
enum StatusPesanan {
    Baru,
    Disahkan { masa_sahkan: String },
    Diproses,
    Dihantar { no_tracking: String },
    Selesai,
    Dibatalkan { sebab: String },
}

impl StatusPesanan {
    fn boleh_batal(&self) -> bool {
        matches!(
            self,
            StatusPesanan::Baru
                | StatusPesanan::Disahkan { .. }
                | StatusPesanan::Diproses
        )
    }

    fn label(&self) -> &str {
        match self {
            StatusPesanan::Baru => "🆕 Baru",
            StatusPesanan::Disahkan { .. } => "✅ Disahkan",
            StatusPesanan::Diproses => "⚙️  Diproses",
            StatusPesanan::Dihantar { .. } => "🚚 Dihantar",
            StatusPesanan::Selesai => "🎉 Selesai",
            StatusPesanan::Dibatalkan { .. } => "❌ Dibatalkan",
        }
    }
}

fn main() {
    let mut status = StatusPesanan::Baru;
    println!("{} — boleh batal: {}", status.label(), status.boleh_batal());

    status = StatusPesanan::Disahkan {
        masa_sahkan: "2024-01-15 10:30".to_string(),
    };
    println!("{} — boleh batal: {}", status.label(), status.boleh_batal());

    status = StatusPesanan::Dihantar {
        no_tracking: "MY123456".to_string(),
    };

    if let StatusPesanan::Dihantar { no_tracking } = &status {
        println!("{} — Track: {}", status.label(), no_tracking);
    }

    println!("Boleh batal lagi? {}", status.boleh_batal()); // false
}
```

Perhatikan:

- `Dihantar { no_tracking }` hanya membawa nombor tracking; tiada medan "sebab batal" yang
  tidak relevan.
- `Dibatalkan { sebab }` membawa sebab; tiada `no_tracking` palsu.
- `match self` dengan pola `StatusPesanan::Dihantar { .. }` mengabaikan data yang tidak perlu;
  `..` bermaksud "medan lain, jika ada".
- `if let` digunakan untuk satu variant sahaja. Untuk semua keadaan `match` lebih jelas.
  Lihat [if let, while let, let else](if_let.md).

> 📚 Pola lanjutan (`if` guard, julat, `@` binding, nested pattern, perbezaan `match x` dan
> `match &x`) ada dalam [Match & Pattern Matching](match_advanced.md). Destructuring penuh
> struktur dan enum ada dalam [Destructuring](destructuring.md).

---

# BAB 6: match dengan Enum 🎯

## match — Lebih Berkuasa dari switch

`match` memadankan satu nilai dengan beberapa **pattern**. Ia expression—nilainya boleh
disimpan dalam `let`, dipulangkan dari fungsi, atau digunakan terus.

```rust
#[derive(Debug)]
enum Bentuk {
    Bulatan(f64),
    Segiempat { lebar: f64, tinggi: f64 },
    Segitiga { tapak: f64, tinggi: f64 },
}

fn kira_luas(b: &Bentuk) -> f64 {
    match b {
        Bentuk::Bulatan(r) => std::f64::consts::PI * r * r,
        Bentuk::Segiempat { lebar, tinggi } => lebar * tinggi,
        Bentuk::Segitiga { tapak, tinggi } => 0.5 * tapak * tinggi,
    }
}

fn label(b: &Bentuk) -> &'static str {
    match b {
        Bentuk::Bulatan(_) => "bulat",
        Bentuk::Segiempat { .. } => "bersegi",
        Bentuk::Segitiga { .. } => "tiga sisi",
    }
}

fn main() {
    let bentuk = vec![
        Bentuk::Bulatan(5.0),
        Bentuk::Segiempat { lebar: 4.0, tinggi: 6.0 },
        Bentuk::Segitiga { tapak: 3.0, tinggi: 8.0 },
    ];

    for b in &bentuk {
        println!("{:?} → luas = {:.2}, {}", b, kira_luas(b), label(b));
    }
}
```

`match` pada enum memaksa anda **membuka** nilai dan memikirkan setiap kemungkinan. Dalam
`kira_luas`, setiap variant mesti mempunyai lengan; jika satu variant tertinggal, compiler
menolak dengan E0004.

## match Exhaustive — Compiler Jaga!

```rust
#[derive(Debug)]
enum Musim {
    Sejuk,
    Panas,
    Hujan,
}

fn pakaian(m: &Musim) -> &'static str {
    match m {
        Musim::Sejuk => "Baju tebal",
        Musim::Panas => "Baju nipis",
        Musim::Hujan => "Payung + jaket",
        // Cuba buang mana-mana lengan di atas:
        // compiler ERROR: non-exhaustive patterns (E0004)
    }
}

fn main() {
    for musim in &[Musim::Sejuk, Musim::Panas, Musim::Hujan] {
        println!("{:?}: {}", musim, pakaian(musim));
    }
}
```

Ini ciri keselamatan Rust: apabila variant baharu ditambah pada `Musim`, setiap `match` yang
tidak mempunyai `_` akan gagal compile sehingga dikemas kini. Wildcard `_` menangkap semua
kes yang belum ditangani:

```rust,ignore
match musim {
    Musim::Sejuk => "Baju tebal",
    Musim::Panas => "Baju nipis",
    _ => "Bawa payung", // menangkap Hujan dan variant MASA DEPAN
}
```

Gunakan `_` hanya apabila anda benar-benar mahu nilai lalai. Jika anda mahu compiler
mengingatkan apabila enum berkembang, senaraikan setiap variant secara eksplisit.

> 📚 Guard (`x if x > 0`), julat (`1..=5`), or-pattern (`A | B`), binding `@`, nested
> destructuring, dan perbezaan `match x` vs `match &x` dalam edition 2024 diterangkan dalam
> [Match & Pattern Matching](match_advanced.md).

## 🧠 Brain Teaser #3

Apa output kod ini? Kenapa `_` **tidak** diperlukan di sini, dan apa yang berlaku jika satu
variant tertinggal?

```rust
enum Syiling { Sen1, Sen5, Sen10, Sen20, Sen50, RM1 }

fn nilai_sen(s: &Syiling) -> u32 {
    match s {
        Syiling::Sen1  => 1,
        Syiling::Sen5  => 5,
        Syiling::Sen10 => 10,
        Syiling::Sen20 => 20,
        Syiling::Sen50 => 50,
        Syiling::RM1   => 100,
    }
}

fn main() {
    let duit = vec![Syiling::RM1, Syiling::Sen50, Syiling::Sen20];
    let jumlah: u32 = duit.iter().map(nilai_sen).sum();
    println!("Jumlah: {} sen", jumlah);
}
```

<details>
<summary>👀 Jawapan</summary>

Output:

```text
Jumlah: 170 sen
```

100 + 50 + 20 = 170 sen.

`_` tidak diperlukan kerana `match` sudah menangani **kesemua enam** variant. Jika `Sen50`
dibuang, compiler akan gagal dengan E0004: `non-exhaustive patterns: Syiling::Sen50 not
covered`. Inilah sebabnya wildcard `_` perlu dielakkan jika anda mahu compiler menunjukkan
semua `match` yang perlu dikemas kini apabila variant baharu ditambah.
</details>

---

# BAB 7: Option\<T\> — Enum untuk "Mungkin Tiada" 🔍

`Option<T>` bukan sihir: ia enum biasa dalam `std`, sama seperti enum yang anda tulis dalam
Bab 4–5:

```rust,noplayground
enum Option<T> {
    Some(T),
    None,
}
```

```rust
fn cari_bahagian(id: u32) -> Option<&'static str> {
    match id {
        1 => Some("ICT"),
        2 => Some("HR"),
        _ => None, // tiada — bukan null, bukan ralat
    }
}

fn main() {
    match cari_bahagian(1) {
        Some(b) => println!("Bahagian: {b}"),
        None => println!("Tidak dijumpai"),
    }

    // Compiler memaksa anda menangani None; buang lengan None → gagal compile.
    println!("{}", cari_bahagian(9).unwrap_or("(tidak dijumpai)"));
}
```

> 📚 Semua cara membaca dan mengubah `Option` (`if let`, `let else`, `map`, `and_then`,
> `ok_or`, `?`…) ada dalam
> [Option & Result › Bahagian A](option_result.md#bahagian-a--optiont-). Kenapa null
> berbahaya: [Null vs Rust](null_vs_rust.md).

## 🧠 Brain Teaser #4

Tulis fungsi `cari_pekerja` yang menerima `&[Pekerja]` dan `id: u32`, lalu memulangkan
`Option<&Pekerja>`. Uji dengan ID yang ada dan tidak ada.

<details>
<summary>👀 Jawapan</summary>

```rust
#[derive(Debug)]
struct Pekerja {
    id: u32,
    nama: String,
}

fn cari_pekerja<'a>(senarai: &'a [Pekerja], id: u32) -> Option<&'a Pekerja> {
    senarai.iter().find(|p| p.id == id)
}

fn main() {
    let pekerja = vec![
        Pekerja { id: 1, nama: "Ali".into() },
        Pekerja { id: 2, nama: "Siti".into() },
        Pekerja { id: 3, nama: "Amin".into() },
    ];

    // Cara 1: match
    match cari_pekerja(&pekerja, 2) {
        Some(p) => println!("Jumpa: {:?}", p),
        None => println!("Tidak jumpa"),
    }

    // Cara 2: if let
    if let Some(p) = cari_pekerja(&pekerja, 1) {
        println!("ID 1: {}", p.nama);
    }

    // Cara 3: map + unwrap_or_else
    println!(
        "{}",
        cari_pekerja(&pekerja, 9)
            .map(|p| p.nama.as_str())
            .unwrap_or("(tidak dijumpai)")
    );
}
```
</details>

---

# BAB 8: Result\<T, E\> — Enum untuk "Berjaya atau Gagal" ⚠️

`Result<T, E>` juga enum biasa: `Ok(T)` untuk berjaya, `Err(E)` untuk gagal **dengan sebab**.
Ralat ialah nilai yang dipulangkan, bukan exception yang "dilontar".

```rust,noplayground
enum Result<T, E> {
    Ok(T),
    Err(E),
}
```

```rust
fn bahagi(a: i32, b: i32) -> Result<i32, String> {
    if b == 0 {
        Err(String::from("tidak boleh bahagi dengan sifar"))
    } else {
        Ok(a / b)
    }
}

fn main() {
    match bahagi(10, 2) {
        Ok(n) => println!("Hasil: {n}"),
        Err(e) => println!("Ralat: {e}"),
    }

    // str::parse memulangkan Result<i32, std::num::ParseIntError>
    println!("{:?}", "42".parse::<i32>());  // Ok(42)
    println!("{:?}", "abc".parse::<i32>()); // Err(ParseIntError { kind: InvalidDigit })
}
```

| | `Option<T>` | `Result<T, E>` |
|---|---|---|
| Soalan | "Ada atau tiada?" | "Berjaya atau gagal, dan kenapa?" |
| Varian | `Some(T)` / `None` | `Ok(T)` / `Err(E)` |
| Contoh | cari dalam senarai, medan pilihan | baca fail, parse, simpan ke DB |

> 📚 Operator `?`, method `map_err`/`and_then`, menukar antara `Option` dan `Result`, serta
> menulis ralat tersuai: [Option & Result › Bahagian B](option_result.md#bahagian-b--resultt-e-).
> Jenis ralat sendiri dan `thiserror`/`anyhow`: [Error Handling](error_handling.md).

## 🧠 Brain Teaser #5

Tukar kod PHP ini ke Rust dengan `Option` dan `Result`:

```php
function bahagi_dan_akar($a, $b) {
    if ($b == 0) {
        return null;  // error!
    }
    $hasil = $a / $b;
    if ($hasil < 0) {
        return null;  // tidak boleh akar negatif
    }
    return sqrt($hasil);
}

$x = bahagi_dan_akar(16, 4);  // 2.0
$y = bahagi_dan_akar(16, 0);  // null
$z = bahagi_dan_akar(-4, 1);  // null
```

<details>
<summary>👀 Jawapan</summary>

```rust
#[derive(Debug)]
enum KiraError {
    BahagiSifar,
    NilaiNegatifTidakBolehAkar,
}

fn bahagi_dan_akar_option(a: f64, b: f64) -> Option<f64> {
    if b == 0.0 { return None; }
    let hasil = a / b;
    if hasil < 0.0 { return None; }
    Some(hasil.sqrt())
}

fn bahagi_dan_akar_result(a: f64, b: f64) -> Result<f64, KiraError> {
    if b == 0.0 { return Err(KiraError::BahagiSifar); }
    let hasil = a / b;
    if hasil < 0.0 { return Err(KiraError::NilaiNegatifTidakBolehAkar); }
    Ok(hasil.sqrt())
}

fn main() {
    // Option version
    println!("{:?}", bahagi_dan_akar_option(16.0, 4.0)); // Some(2.0)
    println!("{:?}", bahagi_dan_akar_option(16.0, 0.0)); // None
    println!("{:?}", bahagi_dan_akar_option(-4.0, 1.0)); // None

    // Result version
    println!("{:?}", bahagi_dan_akar_result(16.0, 4.0)); // Ok(2.0)
    println!("{:?}", bahagi_dan_akar_result(16.0, 0.0)); // Err(BahagiSifar)
    println!("{:?}", bahagi_dan_akar_result(-4.0, 1.0)); // Err(NilaiNegatifTidakBolehAkar)
}
```

Pilih **Result** bila pengguna perlu tahu KENAPA gagal untuk mengendalikannya dengan betul.
Pilih **Option** bila "ada atau tidak ada" sudah cukup maklumat.
</details>

---

# BAB 9: Gabungan Struct + Enum + Option + Result 🔗

Sekarang gabungkan semuanya dalam satu contoh ringkas: struct yang memiliki data, enum
dengan data untuk keadaan, `Option` untuk nota pilihan, dan `Result` untuk operasi yang boleh
gagal. (Sistem staf yang lebih besar dibina dalam makmal selepas bahagian "Di Bawah Tabir".)

```rust
#[derive(Debug, Clone, PartialEq)]
enum StatusPesanan {
    Baru,
    Dihantar { tarikh: String },
    Dibatalkan { sebab: String },
}

#[derive(Debug)]
struct Pesanan {
    id: u32,
    pelanggan: String,
    nota: Option<String>,
    status: StatusPesanan,
}

impl Pesanan {
    fn baru(id: u32, pelanggan: &str) -> Self {
        Pesanan {
            id,
            pelanggan: pelanggan.to_string(),
            nota: None,
            status: StatusPesanan::Baru,
        }
    }

    fn dengan_nota(mut self, nota: &str) -> Self {
        self.nota = Some(nota.to_string());
        self
    }

    fn nota(&self) -> &str {
        self.nota.as_deref().unwrap_or("-")
    }

    fn hantar(&mut self, tarikh: &str) -> Result<(), String> {
        match &self.status {
            StatusPesanan::Baru => {}
            StatusPesanan::Dihantar { .. } => {
                return Err("pesanan sudah dihantar".to_string());
            }
            StatusPesanan::Dibatalkan { .. } => {
                return Err("pesanan telah dibatalkan".to_string());
            }
        }

        self.status = StatusPesanan::Dihantar {
            tarikh: tarikh.to_string(),
        };
        Ok(())
    }
}

fn main() {
    let mut pesanan = Pesanan::baru(101, "Ali Ahmad").dengan_nota("kurang manis");
    println!(
        "Pesanan #{} untuk {} (nota: {})",
        pesanan.id,
        pesanan.pelanggan,
        pesanan.nota()
    );
    println!("Hantar pertama: {:?}", pesanan.hantar("2026-12-18"));
    println!("Hantar kedua: {:?}", pesanan.hantar("2026-12-19"));
    println!("Status akhir: {:?}", pesanan.status);
    println!("Nota: {}", pesanan.nota());
}
```

Output:

```text
Pesanan #101 untuk Ali Ahmad (nota: kurang manis)
Hantar pertama: Ok(())
Hantar kedua: Err("pesanan sudah dihantar")
Status akhir: Dihantar { tarikh: "2026-12-18" }
Nota: kurang manis
```

| Keperluan | Alat |
|---|---|
| Semua data berkaitan sentiasa wujud bersama | `struct Pesanan` |
| Satu daripada beberapa keadaan, dengan data khusus | `enum StatusPesanan` |
| Medan yang mungkin tiada | `Option<String>` |
| Operasi yang boleh gagal dengan sebab | `Result<(), String>` |
| Tingkah laku bersama data | `impl Pesanan` dengan `&self`, `&mut self`, `mut self` |
| Membaca semua keadaan dengan selamat | `match` exhaustive |

---

# 🔬 Di Bawah Tabir: Susun Atur Struct, Enum dan Niche

Struct dan enum ialah jenis **produk** (semua medan wujud serentak) dan **jumlah** (satu
daripada beberapa variant wujud). Di bawah tabir, compiler memilih susun atur bait dan
discriminant (tag) untuk mewakili pilihan itu:

| Aspek | Apa sebenarnya berlaku |
|---|---|
| `struct` (`repr(Rust)`) | Compiler bebas menyusun semula medan dan menambah padding untuk penjajaran (alignment). Tiada jaminan susunan melainkan anda tulis `#[repr(C)]` |
| `#[repr(C)]` | Susunan medan dikekalkan mengikut tertib sumber; berguna untuk FFI dan format binari |
| `enum` dengan data | Disimpan sebagai **tag discriminant** + ruang untuk payload variant terbesar; variant lain berkongsi ruang yang sama |
| Niche optimization | Jika jenis ada corak bit yang tidak sah (contohnya pointer tidak boleh null), Rust boleh menggunakan ruang itu untuk tag `Option`/enum lain. `Option<&T>`, `Option<&str>` dan `Option<Box<T>>` sama saiz dengan `T`/`&str`/`Box<T>` |
| `Option<EnumTanpaData>` | Dalam rustc 1.100.1, `Option<Status>` (3 variant) mengambil 1 bait dengan menggunakan nilai discriminant yang tidak digunakan untuk `None`; ini pemerhatian implementation, bukan jaminan semua enum |
| `enum` vs `struct` | Enum membayar tag + payload terbesar walaupun variant kecil; struct membayar semua medan serentak |
| Method `impl` | Tidak menambah sebarang bait pada nilai; method ialah kod yang menerima `self` sebagai argumen tersembunyi |
| `String` dalam struct | Struct menyimpan `(ptr, len, capacity)` (24 bait); buffer teks di heap dimiliki melalui medan itu dan di-drop bersama struct |
| `#[derive(Debug)]` | Menjana implementasi `Debug` semasa compile; tiada data tambahan disimpan dalam nilai |
| `Drop` pada enum | Hanya payload variant yang **aktif** di-drop; jika variant memiliki `String`, buffer itu di-drop, variant lain tidak disentuh |

Saiz dan offset sebenar (diukur dengan `std::mem::size_of`, `align_of` dan `offset_of!`,
rustc 1.100.1, 64-bit Windows):

```rust
use std::mem::{align_of, offset_of, size_of};

struct Pekerja {
    nama: String,
    id: u32,
    gaji: f64,
    aktif: bool,
}

#[repr(C)]
struct PekerjaC {
    nama: String,
    id: u32,
    gaji: f64,
    aktif: bool,
}

#[derive(Debug)]
enum Status {
    Aktif,
    Cuti,
    Berhenti,
}

enum Bentuk {
    Bulatan(f64),
    Segiempat { lebar: f64, tinggi: f64 },
    Segitiga(f64, f64),
}

enum Mesej {
    Berhenti,
    Tulis(String),
    Gerak { x: i32, y: i32 },
}

struct Kosong;

fn main() {
    println!("Pekerja = {} bait, align {}", size_of::<Pekerja>(), align_of::<Pekerja>());
    println!("PekerjaC = {} bait, align {}", size_of::<PekerjaC>(), align_of::<PekerjaC>());
    println!(
        "offset Pekerja: nama={} id={} gaji={} aktif={}",
        offset_of!(Pekerja, nama),
        offset_of!(Pekerja, id),
        offset_of!(Pekerja, gaji),
        offset_of!(Pekerja, aktif)
    );
    println!(
        "offset PekerjaC: nama={} id={} gaji={} aktif={}",
        offset_of!(PekerjaC, nama),
        offset_of!(PekerjaC, id),
        offset_of!(PekerjaC, gaji),
        offset_of!(PekerjaC, aktif)
    );
    println!(
        "Status = {} bait, Option<Status> = {} bait",
        size_of::<Status>(),
        size_of::<Option<Status>>()
    );
    println!(
        "Bentuk = {} bait, Option<Bentuk> = {} bait",
        size_of::<Bentuk>(),
        size_of::<Option<Bentuk>>()
    );
    println!(
        "Mesej = {} bait, Option<Mesej> = {} bait",
        size_of::<Mesej>(),
        size_of::<Option<Mesej>>()
    );
    println!(
        "&Pekerja = {} bait, Option<&Pekerja> = {} bait",
        size_of::<&Pekerja>(),
        size_of::<Option<&Pekerja>>()
    );
    println!(
        "Box<Pekerja> = {} bait, Option<Box<Pekerja>> = {} bait",
        size_of::<Box<Pekerja>>(),
        size_of::<Option<Box<Pekerja>>>()
    );
    println!(
        "Kosong = {} bait, Result<i32, Status> = {} bait",
        size_of::<Kosong>(),
        size_of::<Result<i32, Status>>()
    );
}
```

Output (amaran `dead_code` bagi variant yang tidak dibina tidak ditunjukkan):

```text
Pekerja = 40 bait, align 8
PekerjaC = 48 bait, align 8
offset Pekerja: nama=0 id=32 gaji=24 aktif=36
offset PekerjaC: nama=0 id=24 gaji=32 aktif=40
Status = 1 bait, Option<Status> = 1 bait
Bentuk = 24 bait, Option<Bentuk> = 24 bait
Mesej = 24 bait, Option<Mesej> = 24 bait
&Pekerja = 8 bait, Option<&Pekerja> = 8 bait
Box<Pekerja> = 8 bait, Option<Box<Pekerja>> = 8 bait
Kosong = 0 bait, Result<i32, Status> = 8 bait
```

Apa yang boleh dibaca daripada output ini:

1. **`repr(Rust)` bukan susunan sumber.** Dalam `Pekerja`, medan sumber ialah `nama, id, gaji,
   aktif`, tetapi compiler meletakkan `gaji` pada offset 24 dan `id` pada offset 32 supaya
   padding berkurang (40 bait). `PekerjaC` dengan `#[repr(C)]` mengekalkan susunan sumber dan
   mengambil 48 bait. Jangan andaikan offset atau saiz `repr(Rust)` untuk fail binari/FFI;
   gunakan format tersirat (contohnya serde) atau `#[repr(C)]` ([Unsafe Rust](unsafe_rust.md)).
2. **Enum membawa tag.** `Status` hanya 1 bait kerana tiada payload; `Bentuk` dan `Mesej` pula
   membawa payload terbesar (16 bait untuk dua `f64`, 24 bait untuk `String`) beserta tag.
   Compiler boleh meletakkan tag dalam padding atau niche; `Mesej` dan `Option<Mesej>` kekal
   24 bait dalam build ini.
3. **Niche memberi ruang percuma.** `Option<&Pekerja>`, `Option<&str>` dan `Option<Box<Pekerja>>`
   tidak memerlukan bait tambahan untuk `None` — nilai null pointer tidak sah untuk reference,
   jadi ia mewakili `None`. `Option<Status>` juga 1 bait dalam build ini, tetapi itu bukan
   kontrak yang dijamin untuk semua enum.
4. **Method tidak mengubah saiz.** `impl` hanya kumpulan fungsi; menambah 20 method tidak
   menambah 20 pointer pada setiap `Staf`. Setiap nilai tetap hanya menyimpan medannya.
   `struct Kosong;` ialah *zero-sized type* (0 bait) tetapi masih jenis berasingan dengan
   method sendiri.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Output di bawah ialah output sebenar `cargo check` dengan rustc 1.100.1, edition 2024, pada
Windows. Setiap contoh ialah fail `src\main.rs` dalam projek ujian.

## Ralat 1: E0063 — missing field dalam struct initializer

```rust,compile_fail,E0063
struct Pekerja {
    nama: String,
    id: u32,
    aktif: bool,
}

fn main() {
    let p = Pekerja {
        nama: String::from("Ali"),
        id: 1001,
    };
    println!("{} {}", p.nama, p.id);
}
```

```text
error[E0063]: missing field `aktif` in initializer of `Pekerja`
 --> src\main.rs:8:13
  |
8 |     let p = Pekerja {
  |             ^^^^^^^ missing `aktif`
```

**Kenapa:** struct literal mesti menyebut **setiap** medan; Rust tidak mengisi nilai lalai
secara automatik. Jika ada medan yang patut mempunyai nilai lalai, derive `Default` dan guna
struct update syntax `..Default::default()` (lihat [Derive › Default](derive_guide.md#bahagian-5-default-)),
atau isi medan itu dengan jelas:

```rust
struct Pekerja {
    nama: String,
    id: u32,
    aktif: bool,
}

fn main() {
    let p = Pekerja {
        nama: String::from("Ali"),
        id: 1001,
        aktif: true,
    };
    println!("{} {} {}", p.nama, p.id, p.aktif);
}
```

## Ralat 2: E0277 — `Pekerja` tidak implement `Debug`

```rust,compile_fail,E0277
struct Pekerja {
    nama: String,
    id: u32,
}

fn main() {
    let p = Pekerja { nama: String::from("Ali"), id: 1001 };
    println!("{:?}", p);
}
```

```text
error[E0277]: `Pekerja` doesn't implement `Debug`
 --> src\main.rs:8:22
  |
8 |     println!("{:?}", p);
  |               ----   ^ `Pekerja` cannot be formatted using `{:?}` because it doesn't implement `Debug`
  |               |
  |               required by this formatting parameter
  |
  = help: the trait `Debug` is not implemented for `Pekerja`
help: consider annotating `Pekerja` with `#[derive(Debug)]`
  |
1 + #[derive(Debug)]
2 | struct Pekerja {
  |
```

**Kenapa:** `{:?}` memerlukan trait `Debug`; struct baharu tidak mempunyai implementasi itu
secara automatik. Tambah `#[derive(Debug)]` di atas definisi struct. `Display` (`{}`) berbeza
dan **tidak** boleh di-derive; ia perlu ditulis dengan `impl std::fmt::Display` dalam
[Derive › Debug & Display](derive_guide.md#bahagian-1-debug--display-).

```rust
#[derive(Debug)]
struct Pekerja {
    nama: String,
    id: u32,
}

fn main() {
    let p = Pekerja { nama: String::from("Ali"), id: 1001 };
    println!("{:?}", p); // Pekerja { nama: "Ali", id: 1001 }
}
```

## Ralat 3: E0507 — cuba pindahkan medan keluar daripada `&self`

```rust,compile_fail,E0507
struct Pekerja {
    nama: String,
}

impl Pekerja {
    fn ambil_nama(&self) -> String {
        self.nama
    }
}

fn main() {
    let p = Pekerja { nama: String::from("Ali") };
    println!("{}", p.ambil_nama());
}
```

```text
error[E0507]: cannot move out of `self.nama` which is behind a shared reference
 --> src\main.rs:7:9
  |
7 |         self.nama
  |         ^^^^^^^^^ move occurs because `self.nama` has type `String`, which does not implement the `Copy` trait
  |
help: consider cloning the value if the performance cost is acceptable
  |
7 |         self.nama.clone()
  |                  ++++++++
```

**Kenapa:** `&self` hanya meminjam struct; pemanggil masih pemilik `p`. Mengembalikan
`self.nama` akan **memindahkan** `String` keluar daripada `p`, yang tidak dibenarkan melalui
shared reference. Jika pemanggil hanya perlu membaca, pulangkan `&str` (elision mengikat output
kepada `&self`; lihat [References & Lifetimes](references_lifetimes.md)):

```rust
struct Pekerja {
    nama: String,
}

impl Pekerja {
    fn ambil_nama(&self) -> &str {
        &self.nama
    }
}

fn main() {
    let p = Pekerja { nama: String::from("Ali") };
    println!("{}", p.ambil_nama());
}
```

Jika pemanggil benar-benar memerlukan `String` yang dimiliki, `self.nama.clone()` betul dari
segi jenis tetapi menyalin heap; timbang dahulu dengan
[Clone vs Alternatives](clone_vs_alternatives.md).

## Ralat 4: E0004 — `match` tidak menyemak semua variant enum

```rust,compile_fail,E0004
#[derive(Debug)]
enum Status {
    Aktif,
    Cuti,
    Berhenti,
}

fn label(s: &Status) -> &'static str {
    match s {
        Status::Aktif => "aktif",
        Status::Cuti => "cuti",
    }
}

fn main() {
    println!("{}", label(&Status::Aktif));
}
```

```text
error[E0004]: non-exhaustive patterns: `&Status::Berhenti` not covered
  --> src\main.rs:9:11
   |
 9 |     match s {
   |           ^ pattern `&Status::Berhenti` not covered
   |
note: `Status` defined here
  --> src\main.rs:2:6
   |
 2 | enum Status {
   |      ^^^^^^
...
 5 |     Berhenti,
   |     -------- not covered
   = note: the matched value is of type `&Status`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
   |
11 ~         Status::Cuti => "cuti",
12 ~         &Status::Berhenti => todo!(),
   |
```

**Kenapa:** `Status` mempunyai tiga variant; `match` mesti menangani kesemuanya. Ini ciri
keselamatan Rust: apabila variant baharu ditambah kemudian, setiap `match` yang tidak
exhaustive akan gagal compile dan tiada kes yang tertinggal secara senyap. Tambah lengan
untuk `Berhenti` (atau elak `_` jika anda mahu compiler mengingatkan anda apabila variant
baharu ditambah):

```rust
#[derive(Debug)]
enum Status {
    Aktif,
    Cuti,
    Berhenti,
}

fn label(s: &Status) -> &'static str {
    match s {
        Status::Aktif => "aktif",
        Status::Cuti => "cuti",
        Status::Berhenti => "berhenti",
    }
}

fn main() {
    println!("{}", label(&Status::Aktif));
}
```

## Ralat 5: E0594 — ubah medan struct tanpa `let mut`

```rust,compile_fail,E0594
struct Pekerja {
    gaji: f64,
}

fn main() {
    let p = Pekerja { gaji: 3000.0 };
    p.gaji = 3500.0;
    println!("{}", p.gaji);
}
```

```text
error[E0594]: cannot assign to `p.gaji`, as `p` is not declared as mutable
 --> src\main.rs:7:5
  |
7 |     p.gaji = 3500.0;
  |     ^^^^^^^^^^^^^^^ cannot assign
  |
help: consider changing this to be mutable
  |
6 |     let mut p = Pekerja { gaji: 3000.0 };
  |         +++
```

**Kenapa:** `mut` ialah sifat **binding** (`let mut p`), bukan sifat jenis `Pekerja`. Tanpa
`mut`, medan tidak boleh diubah walaupun medan itu sendiri bukan `const`. Jika perubahan
berlaku dalam method, method itu pula perlu menerima `&mut self` dan pemanggil perlu
binding `mut`:

```rust
struct Pekerja {
    gaji: f64,
}

impl Pekerja {
    fn naik_gaji(&mut self, tambahan: f64) {
        self.gaji += tambahan;
    }
}

fn main() {
    let mut p = Pekerja { gaji: 3000.0 };
    p.naik_gaji(500.0);
    println!("{}", p.gaji); // 3500
}
```

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …lupa satu medan dalam struct literal | E0063 `missing field` | Isi semua medan atau guna `..Default::default()` jika jenis derive `Default` |
| …tulis `let b = a;` untuk struct yang ada `String` | E0382 jika `a` digunakan kemudian: struct dipindahkan, bukan disalin | Pinjam `&a` atau `a.clone()` jika perlu dua pemilik; lihat [Ownership](ownership.md) |
| …cuba ubah medan pada `let p = ...` | E0594 `cannot assign to p.field, as p is not declared as mutable` | `let mut p = ...`; untuk method, terima `&mut self` |
| …cuba ubah medan melalui method `&self` | E0596 `cannot borrow ... as mutable, as it is behind a & reference` | Tukar penerima method kepada `&mut self` dan binding pemanggil kepada `mut` |
| …lupa `&self` pada method dalam `impl` | E0599 `no method named ... this is an associated function, not a method` | Tambah `&self`/`&mut self`, atau panggil sebagai `Jenis::fungsi(...)` |
| …cuba baca medan `String` dalam method `&self` dengan memulangkannya terus | E0507 cannot move out of field behind shared reference | Pulangkan `&str`/`&String` atau `.clone()` bila pemilikan benar-benar perlu |
| …lupa menangani satu variant enum dalam `match` | E0004 `non-exhaustive patterns` | Tambah lengan untuk setiap variant; elak `_` jika mahu compiler memberitahu apabila enum berkembang |
| …tambah variant baharu pada enum | Semua `match` yang tidak mempunyai `_` gagal compile sehingga dikemas kini | Anggap ini ciri: compiler menyenaraikan setiap tempat yang perlu disemak |
| …cuba `println!("{:?}", p)` tanpa `Debug` | E0277 `Pekerja doesn't implement Debug` | `#[derive(Debug)]`; untuk `{}` tulis `impl Display` manual |
| …cuba `println!("{}", p)` pada struct | E0277 `Pekerja doesn't implement Display` | `Display` tidak boleh di-derive; lihat [Derive › Display](derive_guide.md#bahagian-1-debug--display-) |
| …bandingkan `p1 == p2` tanpa derive | E0369 `binary operation == cannot be applied` | `#[derive(PartialEq)]` (dan `Eq` jika sesuai); semua medan mesti menyokongnya |
| …anggap satu enum boleh menyimpan dua variant serentak | Tidak — nilai enum ialah **satu** variant; keadaan bergabung disimpan dalam variant itu atau medan struct berasingan | Modelkan keadaan dengan satu enum, atau struct dengan medan yang mewakili dimensi berbeza |
| …gunakan `status: String` untuk keadaan terhingga | String boleh mengandungi nilai salah eja; setiap `match` perlukan `_` atau semakan manual | Enum dengan variant tetap; data khusus variant dibawa dalam variant itu |
| …cuba tukar medan enum dengan `match` semasa meminjam `&self` | Match ergonomics memberi rujukan kepada payload; anda tidak dapat memindahkan `String` keluar daripadanya | Pulangkan rujukan (`&str`), atau klon jika perlu; lihat [Match & Pattern Matching](match_advanced.md) |
| …gunakan `Option<T>`/`Result<T,E>` dalam struct atau method | Berfungsi seperti enum biasa; ada method sedia ada dan operator `?` | Rujuk [Option & Result](option_result.md) untuk cara baca, `map`, `and_then`, `?` dan ralat tersuai |

---

# 🏗️ Makmal: Sistem Pengurusan Staf — Struct, Enum dan impl

> 🎯 **Objektif:** bina model data untuk daftar staf menggunakan **struct** (data dimiliki),
> **enum dengan data** (bahagian, gred, status), dan blok **`impl`** (constructor, builder,
> method `&self`, `&mut self`). Program mesti menolak nombor pekerja berulang, hanya menaikkan
> gred staf aktif, dan mencetak laporan yang deterministik. Hanya `std`; tiada crate.
>
> ℹ️ Lab ini menggunakan `Vec`, `Option`, `Result` dan iterator ringkas sebagai alat. Konsep
> penuh mereka ada dalam [Vector](vector.md), [Option & Result](option_result.md) dan
> [Closures & Iterators](closures_iterators.md); fokus di sini ialah cara struct, enum dan
> `impl` menyatukan data dan tingkah laku.

**Peraturan:**

| Bahagian | Peraturan |
|---|---|
| `Bahagian` | Enum `ICT`, `Kewangan`, `Pengurusan`, `Pertanian`; `nama(&self) -> &'static str` memulangkan teks yang sepadan |
| `Gred` | Enum `Gred19`, `Gred29`, `Gred41`, `Gred44` (boleh `Copy`); `gaji_pokok(&self) -> f64` memulangkan 1500.0, 2200.0, 3200.0, 4500.0 |
| `Status` | Enum dengan data: `Tetap`, `Kontrak { tamat: String }`, `Percubaan { bulan: u8 }`, `Bersara`; `label(&self) -> String` menghasilkan teks seperti dalam output |
| `Staf` | Struct dengan medan `no: String`, `nama: String`, `bahagian: Bahagian`, `gred: Gred`, `status: Status`, `emel: Option<String>`; semua data dimiliki |
| `Staf` constructor/builder | `baru(no, nama, bahagian, gred)` menetapkan `status: Status::Tetap` dan `emel: None`; `dengan_emel(mut self, emel)` dan `dengan_status(mut self, status)` mengubah medan lalu memulangkan `self` untuk chaining |
| `gaji_bersih(&self)` | `gaji_pokok` + COLA 2% daripada pokok + elaun perumahan RM300 untuk `Gred41`/`Gred44`, RM150 untuk `Gred19`/`Gred29` |
| `adalah_aktif(&self)` | `false` hanya untuk `Status::Bersara`; `true` untuk status lain |
| `ringkasan(&self)` | Format `[no] nama \| Bahagian \| GredXX \| RMgaji \| label status \| emel`, dengan `emel` `None` menjadi `-` dan gaji dua tempat perpuluhan |
| `DaftarStaf` | Struct dengan `senarai: Vec<Staf>`; `baru()` bermula kosong |
| `tambah(&mut self, staf)` | Pulangkan `Err(String)` jika `no` sudah wujud (`no pekerja '...' sudah wujud`); jika tidak, simpan dan `Ok(())` |
| `cari(&self, no)` | Pulangkan `Option<&Staf>` (elision mengikat rujukan kepada `&self`, bukan senarai luar) |
| `naik_gred(&mut self, no, gred_baru)` | Jika tiada: `Err("staf '...' tidak dijumpai")`; jika `Bersara`: `Err("staf '...' tidak aktif")`; jika aktif: ubah `gred` dan `Ok(())` |
| `jumlah_gaji_aktif(&self)` | Jumlah `gaji_bersih()` bagi staf aktif sahaja |
| `laporan(&self)` | Cetak pemisah, tajuk `DAFTAR STAF AKTIF`, setiap baris `ringkasan()` bagi staf aktif mengikut susunan pendaftaran, bilangan staf aktif dan jumlah gaji bulanan |
| Output | Ikut format dan susunan dalam output dijangka |

**Kod permulaan.** Kod ini compile, tetapi panic apabila dijalankan sehingga setiap `todo!()`
diganti. (Anda perlu menambah `mut` pada parameter `self` builder jika perlu.)

```rust
#[derive(Debug, Clone, PartialEq)]
enum Bahagian {
    ICT,
    Kewangan,
    Pengurusan,
    Pertanian,
}

impl Bahagian {
    fn nama(&self) -> &'static str {
        match self {
            Bahagian::ICT => "ICT",
            Bahagian::Kewangan => "Kewangan",
            Bahagian::Pengurusan => "Pengurusan",
            Bahagian::Pertanian => "Pertanian",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
enum Gred {
    Gred19,
    Gred29,
    Gred41,
    Gred44,
}

impl Gred {
    fn gaji_pokok(&self) -> f64 {
        match self {
            Gred::Gred19 => 1500.0,
            Gred::Gred29 => 2200.0,
            Gred::Gred41 => 3200.0,
            Gred::Gred44 => 4500.0,
        }
    }
}

#[derive(Debug, Clone, PartialEq)]
enum Status {
    Tetap,
    Kontrak { tamat: String },
    Percubaan { bulan: u8 },
    Bersara,
}

impl Status {
    fn label(&self) -> String {
        // Tugasan 2
        todo!()
    }
}

#[derive(Debug, Clone)]
struct Staf {
    no: String,
    nama: String,
    bahagian: Bahagian,
    gred: Gred,
    status: Status,
    emel: Option<String>,
}

impl Staf {
    fn baru(no: &str, nama: &str, bahagian: Bahagian, gred: Gred) -> Self {
        // Tugasan 1
        let _ = (no, nama, bahagian, gred);
        todo!()
    }

    fn dengan_emel(self, emel: &str) -> Self {
        // Tugasan 1: tambah `mut` pada self jika perlu
        let _ = emel;
        todo!()
    }

    fn dengan_status(self, status: Status) -> Self {
        // Tugasan 1: tambah `mut` pada self jika perlu
        let _ = status;
        todo!()
    }

    fn gaji_bersih(&self) -> f64 {
        // Tugasan 3
        todo!()
    }

    fn adalah_aktif(&self) -> bool {
        // Tugasan 2
        todo!()
    }

    fn ringkasan(&self) -> String {
        // Tugasan 4
        todo!()
    }
}

struct DaftarStaf {
    senarai: Vec<Staf>,
}

impl DaftarStaf {
    fn baru() -> Self {
        DaftarStaf { senarai: Vec::new() }
    }

    fn tambah(&mut self, staf: Staf) -> Result<(), String> {
        // Tugasan 5
        let _ = staf;
        todo!()
    }

    fn cari(&self, no: &str) -> Option<&Staf> {
        // Tugasan 5
        let _ = no;
        todo!()
    }

    fn naik_gred(&mut self, no: &str, gred_baru: Gred) -> Result<(), String> {
        // Tugasan 5
        let _ = (no, gred_baru);
        todo!()
    }

    fn jumlah_gaji_aktif(&self) -> f64 {
        // Tugasan 6
        todo!()
    }

    fn laporan(&self) {
        // Tugasan 6
        todo!()
    }
}

fn main() {
    let mut daftar = DaftarStaf::baru();

    let data = vec![
        Staf::baru("BAYU001", "Ali Ahmad", Bahagian::ICT, Gred::Gred44)
            .dengan_emel("ali@example.com"),
        Staf::baru("BAYU002", "Siti Hawa", Bahagian::ICT, Gred::Gred41),
        Staf::baru("BAYU003", "Amin Razak", Bahagian::Kewangan, Gred::Gred29)
            .dengan_status(Status::Kontrak { tamat: "2026-06-30".to_string() }),
        Staf::baru("BAYU004", "Zara Lina", Bahagian::Pengurusan, Gred::Gred19)
            .dengan_status(Status::Percubaan { bulan: 3 })
            .dengan_emel("zara@example.com"),
        Staf::baru("BAYU005", "Razi Malik", Bahagian::Pertanian, Gred::Gred41)
            .dengan_status(Status::Bersara),
    ];

    for s in data {
        if let Err(e) = daftar.tambah(s) {
            println!("Ralat tambah: {e}");
        }
    }

    let duplikat = Staf::baru("BAYU001", "Penipu", Bahagian::ICT, Gred::Gred19);
    if let Err(e) = daftar.tambah(duplikat) {
        println!("Ralat tambah: {e}");
    }

    match daftar.naik_gred("BAYU002", Gred::Gred44) {
        Ok(()) => println!("Naik gred: BAYU002 -> Gred44"),
        Err(e) => println!("Ralat naik gred: {e}"),
    }
    match daftar.naik_gred("BAYU005", Gred::Gred29) {
        Ok(()) => println!("Naik gred: BAYU005 -> Gred29"),
        Err(e) => println!("Ralat naik gred: {e}"),
    }
    match daftar.naik_gred("BAYU999", Gred::Gred44) {
        Ok(()) => println!("Naik gred: BAYU999 -> Gred44"),
        Err(e) => println!("Ralat naik gred: {e}"),
    }

    match daftar.cari("BAYU003") {
        Some(s) => println!("Cari BAYU003: {} ({})", s.nama, s.status.label()),
        None => println!("Cari BAYU003: tidak dijumpai"),
    }
    println!("Cari BAYU999: {:?}", daftar.cari("BAYU999"));
    println!();
    daftar.laporan();
}
```

**Tugasan:**

1. `Staf::baru` membina `Staf` dengan `no` dan `nama` ditukar kepada `String` (`to_string`,
   `into` atau `String::from`), menyimpan `bahagian` dan `gred` yang diberi, `status` lalai
   `Status::Tetap`, dan `emel: None`. Kemudian lengkapkan `dengan_emel` dan `dengan_status`:
   tukar parameter `self` kepada `mut self`, ubah medan berkenaan, dan pulangkan `self`.
2. `Status::label`: `match &self.status`. `Tetap` → `"Tetap"`, `Kontrak { tamat }` →
   `format!("Kontrak hingga {tamat}")`, `Percubaan { bulan }` →
   `format!("Percubaan {bulan} bulan")`, `Bersara` → `"Bersara"`. Jenis pulangan ialah `String`
   supaya semua cabang sepadan. Untuk `adalah_aktif`, `matches!(&self.status, Status::Bersara)`
   memberi `true` untuk `Bersara`; balikkan dengan `!`.
3. `gaji_bersih`: ambil `let pokok = self.gred.gaji_pokok();`, kira `cola = pokok * 0.02`, dan
   gunakan `match self.gred` untuk elaun (`Gred41 | Gred44 => 300.0`, `Gred19 | Gred29 => 150.0`).
   Pulangkan `pokok + cola + elaun`.
4. `ringkasan`: ambil `let emel = self.emel.as_deref().unwrap_or("-");` dan bina `format!`
   dengan medan dalam urutan peraturan. Untuk `Gred`, `{:?}` menghasilkan `Gred44` dan untuk gaji
   guna `{:.2}`.
5. `tambah`: semak pendua dengan `self.senarai.iter().any(|s| s.no == staf.no)` sebelum
   `push`. Jika pendua, pulangkan `Err(format!("no pekerja '{}' sudah wujud", staf.no))`.
   `cari`: `self.senarai.iter().find(|s| s.no == no)`; lifetime output diikat kepada `&self` oleh
   elision. `naik_gred`: cari dengan `iter_mut().find(...)`; `Some(s) if s.adalah_aktif()` ubah
   `s.gred = gred_baru`, `Some(_)` pulangkan ralat tidak aktif, `None` ralat tidak dijumpai.
6. `jumlah_gaji_aktif`: tapis `s.adalah_aktif()` dan jumlahkan `s.gaji_bersih()`.
   `laporan`: cetak pemisah `"=".repeat(68)`, `"DAFTAR STAF AKTIF"`, pemisah lagi, baris
   `ringkasan()` bagi staf aktif, pemisah `"-".repeat(68)`, kiraan aktif, dan jumlah gaji dengan
   `{:.2}`.

**Output yang dijangka:** (Hasil sebenar `cargo run`; gaji Gred44 = RM4890.00, Gred29 =
RM2394.00, Gred19 = RM1680.00. `BAYU005` ialah `Bersara` jadi tidak aktif dan tidak muncul
dalam senarai, walaupun statusnya kekal.)

```text
Ralat tambah: no pekerja 'BAYU001' sudah wujud
Naik gred: BAYU002 -> Gred44
Ralat naik gred: staf 'BAYU005' tidak aktif
Ralat naik gred: staf 'BAYU999' tidak dijumpai
Cari BAYU003: Amin Razak (Kontrak hingga 2026-06-30)
Cari BAYU999: None

====================================================================
DAFTAR STAF AKTIF
====================================================================
[BAYU001] Ali Ahmad | ICT | Gred44 | RM4890.00 | Tetap | ali@example.com
[BAYU002] Siti Hawa | ICT | Gred44 | RM4890.00 | Tetap | -
[BAYU003] Amin Razak | Kewangan | Gred29 | RM2394.00 | Kontrak hingga 2026-06-30 | -
[BAYU004] Zara Lina | Pengurusan | Gred19 | RM1680.00 | Percubaan 3 bulan | zara@example.com
--------------------------------------------------------------------
Jumlah staf aktif: 4
Jumlah gaji bulanan: RM13854.00
```

<details>
<summary>💡 Petunjuk 1 — `&self`, `&mut self` dan `mut self`</summary>

Method `&self` hanya meminjam nilai, jadi ia boleh membaca medan dan memanggil method lain
yang juga `&self`, tetapi tidak boleh mengubah medan atau memindahkan `String` keluar.
`&mut self` meminjam secara eksklusif untuk mengubah medan; pemanggil mesti mempunyai binding
`let mut`. `mut self` **mengambil pemilikan** nilai: builder menggunakan ini untuk mengubah
medan dann memulangkan `self`, jadi rantaian `Staf::baru(...).dengan_emel(...).dengan_status(...)`
berfungsi tanpa `&mut`. Selepas `self` diambil, pemanggil asal tidak boleh menggunakan nilai itu
lagi kecuali nilai yang dipulangkan disimpan.

Untuk `Status::label`, gunakan `match &self.status` supaya anda tidak cuba memindahkan `String`
daripada `tamat` keluar daripada `&self`. Dengan match ergonomics, corak `Status::Kontrak { tamat }`
pada `&self.status` mengikat `tamat: &String`; `format!` boleh meminjamnya.

</details>

<details>
<summary>💡 Petunjuk 2 — pinjaman dalam `DaftarStaf` dan format laporan</summary>

- `fn cari(&self, no: &str) -> Option<&Staf>`: Peraturan elision mengikat `&Staf` kepada `&self`,
  bukan kepada `no`. Jangan tulis `Option<&'a Staf>` tanpa keperluan; satu input `&self` sudah
  cukup.
- `naik_gred` memerlukan `iter_mut()` dan corak guard:
  ```rust,ignore
  match self.senarai.iter_mut().find(|s| s.no == no) {
      Some(s) if s.adalah_aktif() => { s.gred = gred_baru; Ok(()) }
      Some(_) => Err(format!("staf '{no}' tidak aktif")),
      None => Err(format!("staf '{no}' tidak dijumpai")),
  }
  ```
- `laporan` tidak perlu `HashMap` atau sorting untuk output ini; tapis `self.senarai.iter()`
  dengan `s.adalah_aktif()` dan cetak dalam susunan asal. `jumlah_gaji_aktif` boleh menggunakan
  `.iter().filter(...).map(...).sum()`.
- Untuk `emel`, `self.emel.as_deref()` memberi `Option<&str>`; `unwrap_or("-")` mengelak
  pemindahan `String` daripada `self.emel`.

</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
#[derive(Debug, Clone, PartialEq)]
enum Bahagian {
    ICT,
    Kewangan,
    Pengurusan,
    Pertanian,
}

impl Bahagian {
    fn nama(&self) -> &'static str {
        match self {
            Bahagian::ICT => "ICT",
            Bahagian::Kewangan => "Kewangan",
            Bahagian::Pengurusan => "Pengurusan",
            Bahagian::Pertanian => "Pertanian",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
enum Gred {
    Gred19,
    Gred29,
    Gred41,
    Gred44,
}

impl Gred {
    fn gaji_pokok(&self) -> f64 {
        match self {
            Gred::Gred19 => 1500.0,
            Gred::Gred29 => 2200.0,
            Gred::Gred41 => 3200.0,
            Gred::Gred44 => 4500.0,
        }
    }
}

#[derive(Debug, Clone, PartialEq)]
enum Status {
    Tetap,
    Kontrak { tamat: String },
    Percubaan { bulan: u8 },
    Bersara,
}

impl Status {
    fn label(&self) -> String {
        match self {
            Status::Tetap => "Tetap".to_string(),
            Status::Kontrak { tamat } => format!("Kontrak hingga {tamat}"),
            Status::Percubaan { bulan } => format!("Percubaan {bulan} bulan"),
            Status::Bersara => "Bersara".to_string(),
        }
    }
}

#[derive(Debug, Clone)]
struct Staf {
    no: String,
    nama: String,
    bahagian: Bahagian,
    gred: Gred,
    status: Status,
    emel: Option<String>,
}

impl Staf {
    fn baru(no: &str, nama: &str, bahagian: Bahagian, gred: Gred) -> Self {
        Staf {
            no: no.to_string(),
            nama: nama.to_string(),
            bahagian,
            gred,
            status: Status::Tetap,
            emel: None,
        }
    }

    fn dengan_emel(mut self, emel: &str) -> Self {
        self.emel = Some(emel.to_string());
        self
    }

    fn dengan_status(mut self, status: Status) -> Self {
        self.status = status;
        self
    }

    fn gaji_bersih(&self) -> f64 {
        let pokok = self.gred.gaji_pokok();
        let cola = pokok * 0.02;
        let elaun = match self.gred {
            Gred::Gred41 | Gred::Gred44 => 300.0,
            Gred::Gred19 | Gred::Gred29 => 150.0,
        };
        pokok + cola + elaun
    }

    fn adalah_aktif(&self) -> bool {
        !matches!(&self.status, Status::Bersara)
    }

    fn ringkasan(&self) -> String {
        let emel = self.emel.as_deref().unwrap_or("-");
        format!(
            "[{}] {} | {} | {:?} | RM{:.2} | {} | {}",
            self.no,
            self.nama,
            self.bahagian.nama(),
            self.gred,
            self.gaji_bersih(),
            self.status.label(),
            emel
        )
    }
}

struct DaftarStaf {
    senarai: Vec<Staf>,
}

impl DaftarStaf {
    fn baru() -> Self {
        DaftarStaf { senarai: Vec::new() }
    }

    fn tambah(&mut self, staf: Staf) -> Result<(), String> {
        if self.senarai.iter().any(|s| s.no == staf.no) {
            return Err(format!("no pekerja '{}' sudah wujud", staf.no));
        }
        self.senarai.push(staf);
        Ok(())
    }

    fn cari(&self, no: &str) -> Option<&Staf> {
        self.senarai.iter().find(|s| s.no == no)
    }

    fn naik_gred(&mut self, no: &str, gred_baru: Gred) -> Result<(), String> {
        match self.senarai.iter_mut().find(|s| s.no == no) {
            Some(s) if s.adalah_aktif() => {
                s.gred = gred_baru;
                Ok(())
            }
            Some(_) => Err(format!("staf '{no}' tidak aktif")),
            None => Err(format!("staf '{no}' tidak dijumpai")),
        }
    }

    fn jumlah_gaji_aktif(&self) -> f64 {
        self.senarai
            .iter()
            .filter(|s| s.adalah_aktif())
            .map(|s| s.gaji_bersih())
            .sum()
    }

    fn laporan(&self) {
        println!("{}", "=".repeat(68));
        println!("DAFTAR STAF AKTIF");
        println!("{}", "=".repeat(68));
        for s in self.senarai.iter().filter(|s| s.adalah_aktif()) {
            println!("{}", s.ringkasan());
        }
        println!("{}", "-".repeat(68));
        println!(
            "Jumlah staf aktif: {}",
            self.senarai.iter().filter(|s| s.adalah_aktif()).count()
        );
        println!("Jumlah gaji bulanan: RM{:.2}", self.jumlah_gaji_aktif());
    }
}

fn main() {
    let mut daftar = DaftarStaf::baru();

    let data = vec![
        Staf::baru("BAYU001", "Ali Ahmad", Bahagian::ICT, Gred::Gred44)
            .dengan_emel("ali@example.com"),
        Staf::baru("BAYU002", "Siti Hawa", Bahagian::ICT, Gred::Gred41),
        Staf::baru("BAYU003", "Amin Razak", Bahagian::Kewangan, Gred::Gred29)
            .dengan_status(Status::Kontrak { tamat: "2026-06-30".to_string() }),
        Staf::baru("BAYU004", "Zara Lina", Bahagian::Pengurusan, Gred::Gred19)
            .dengan_status(Status::Percubaan { bulan: 3 })
            .dengan_emel("zara@example.com"),
        Staf::baru("BAYU005", "Razi Malik", Bahagian::Pertanian, Gred::Gred41)
            .dengan_status(Status::Bersara),
    ];

    for s in data {
        if let Err(e) = daftar.tambah(s) {
            println!("Ralat tambah: {e}");
        }
    }

    let duplikat = Staf::baru("BAYU001", "Penipu", Bahagian::ICT, Gred::Gred19);
    if let Err(e) = daftar.tambah(duplikat) {
        println!("Ralat tambah: {e}");
    }

    match daftar.naik_gred("BAYU002", Gred::Gred44) {
        Ok(()) => println!("Naik gred: BAYU002 -> Gred44"),
        Err(e) => println!("Ralat naik gred: {e}"),
    }
    match daftar.naik_gred("BAYU005", Gred::Gred29) {
        Ok(()) => println!("Naik gred: BAYU005 -> Gred29"),
        Err(e) => println!("Ralat naik gred: {e}"),
    }
    match daftar.naik_gred("BAYU999", Gred::Gred44) {
        Ok(()) => println!("Naik gred: BAYU999 -> Gred44"),
        Err(e) => println!("Ralat naik gred: {e}"),
    }

    match daftar.cari("BAYU003") {
        Some(s) => println!("Cari BAYU003: {} ({})", s.nama, s.status.label()),
        None => println!("Cari BAYU003: tidak dijumpai"),
    }
    println!("Cari BAYU999: {:?}", daftar.cari("BAYU999"));
    println!();
    daftar.laporan();
}

#[cfg(test)]
mod tests {
    use super::*;

    fn contoh(no: &str, gred: Gred) -> Staf {
        Staf::baru(no, "Staf Contoh", Bahagian::ICT, gred)
    }

    #[test]
    fn baru_dan_builder_set_default() {
        let s = contoh("BAYU010", Gred::Gred41);
        assert_eq!(s.no, "BAYU010");
        assert_eq!(s.status, Status::Tetap);
        assert_eq!(s.emel, None);

        let s = s.dengan_emel("staf@example.com").dengan_status(Status::Percubaan { bulan: 6 });
        assert_eq!(s.emel.as_deref(), Some("staf@example.com"));
        assert_eq!(s.status, Status::Percubaan { bulan: 6 });
    }

    #[test]
    fn gaji_mengikut_gred_dan_elaun() {
        assert!((contoh("A", Gred::Gred44).gaji_bersih() - 4890.0).abs() < 1e-9);
        assert!((contoh("B", Gred::Gred41).gaji_bersih() - 3564.0).abs() < 1e-9);
        assert!((contoh("C", Gred::Gred29).gaji_bersih() - 2394.0).abs() < 1e-9);
        assert!((contoh("D", Gred::Gred19).gaji_bersih() - 1680.0).abs() < 1e-9);
    }

    #[test]
    fn status_menentukan_aktif() {
        for status in [
            Status::Tetap,
            Status::Kontrak { tamat: "2026-12-31".into() },
            Status::Percubaan { bulan: 3 },
        ] {
            assert!(contoh("A", Gred::Gred19).dengan_status(status).adalah_aktif());
        }
        assert!(!contoh("B", Gred::Gred19).dengan_status(Status::Bersara).adalah_aktif());
    }

    #[test]
    fn daftar_menolak_no_duplikat() {
        let mut daftar = DaftarStaf::baru();
        assert!(daftar.tambah(contoh("BAYU001", Gred::Gred19)).is_ok());
        let e = daftar.tambah(contoh("BAYU001", Gred::Gred29)).unwrap_err();
        assert!(e.contains("sudah wujud"));
        assert_eq!(daftar.senarai.len(), 1);
    }

    #[test]
    fn naik_gred_hanya_untuk_staf_aktif() {
        let mut daftar = DaftarStaf::baru();
        daftar.tambah(contoh("BAYU001", Gred::Gred19)).unwrap();
        daftar.tambah(contoh("BAYU002", Gred::Gred19).dengan_status(Status::Bersara)).unwrap();

        assert!(daftar.naik_gred("BAYU001", Gred::Gred44).is_ok());
        assert_eq!(daftar.cari("BAYU001").unwrap().gred, Gred::Gred44);
        assert!(daftar.naik_gred("BAYU002", Gred::Gred44).unwrap_err().contains("tidak aktif"));
        assert!(daftar.naik_gred("BAYU999", Gred::Gred44).unwrap_err().contains("tidak dijumpai"));
    }

    #[test]
    fn cari_dan_jumlah_gaji() {
        let mut daftar = DaftarStaf::baru();
        daftar.tambah(contoh("BAYU001", Gred::Gred44)).unwrap();
        daftar.tambah(contoh("BAYU002", Gred::Gred29)).unwrap();
        daftar.tambah(contoh("BAYU003", Gred::Gred19).dengan_status(Status::Bersara)).unwrap();

        assert_eq!(daftar.cari("BAYU002").unwrap().no, "BAYU002");
        assert!(daftar.cari("BAYU404").is_none());
        assert!((daftar.jumlah_gaji_aktif() - (4890.0 + 2394.0)).abs() < 1e-9);
    }
}
```

`cargo run` menghasilkan output di atas; `cargo test` → `test result: ok. 6 passed`.
</details>

## 🏆 Cabaran

1. **Variant baharu.** Tambah `Status::Berhenti { tarikh: String, sebab: String }` pada enum
   `Status`, kemudian betulkan `label` dan `adalah_aktif`. Compiler menunjukkan salah satu
   daripadanya sahaja: yang mana, dan kenapa? Banding dengan menyimpan status dalam `String`.
2. **Ralat tersuai.** Gantikan `Result<(), String>` dalam `tambah` dan `naik_gred`
   dengan enum `DaftarError { NoDuplikat(String), TidakAktif(String), TidakDijumpai(String) }`
   dan laksanakan `Display` untuknya. Method `main` perlu memaparkan ralat melalui `{}`.
   Lihat [Error Handling](error_handling.md) dan [Type Conversions](type_conversions.md).
3. **Zero-copy vs dimiliki.** Ubah `Staf` supaya `no` dan `nama` ialah `&'a str` yang meminjam
   daripada satu buffer input (`struct Staf<'a>`). Berapa banyak perubahan pada signature
   `DaftarStaf` dan `main`? Mengapa `String` lebih mudah untuk data yang perlu hidup melepasi
   buffer input? Rujuk [References & Lifetimes](references_lifetimes.md) dan
   [String vs &str](strings.md).
4. **Saiz dan susun atur.** Ukur `size_of::<Staf>()`, `size_of::<Option<Staf>>()` dan
   `size_of::<Status>()` dengan `std::mem::size_of`. Terangkan mengapa `Option<Staf>` mungkin
   lebih besar daripada `Staf` (atau sama saiz) berdasarkan niche yang dibincangkan di
   [Di Bawah Tabir](#-di-bawah-tabir-susun-atur-struct-enum-dan-niche). Cuba tambah
   `#[repr(C)]` dan bandingkan offset medan dengan `offset_of!`.
5. **Laporan mengikut bahagian.** Tambah method `laporan_mengikut_bahagian(&self)` yang
   mencetak staf aktif dikumpulkan mengikut `Bahagian` tanpa menggunakan `HashMap` (petua:
   `match` pada setiap variant `Bahagian` atau susun `Vec<&Staf>`), kemudian bandingkan dengan
   penyelesaian berasaskan `HashMap` dalam [HashMap](hashmap.md).

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Compiler menunjukkan `label`, kerana `match` di situ menyenaraikan setiap variant:

```text
error[E0004]: non-exhaustive patterns: `&Status::Berhenti { .. }` not covered
```

```rust,ignore
            Status::Berhenti { tarikh, sebab } => format!("Berhenti {tarikh}: {sebab}"),
```

`adalah_aktif` terlepas. `!matches!(&self.status, Status::Bersara)` bermaksud "semua kecuali Bersara", dan variant baharu termasuk dalam "semua". Kod itu compile, dan staf yang sudah berhenti terus muncul dalam laporan aktif serta dikira gajinya. Senaraikan setiap variant di sini juga:

```rust,ignore
    fn adalah_aktif(&self) -> bool {
        match &self.status {
            Status::Tetap | Status::Kontrak { .. } | Status::Percubaan { .. } => true,
            Status::Bersara | Status::Berhenti { .. } => false,
        }
    }
```

`matches!` dan `_` sesuai apabila jawapan untuk variant masa depan memang jelas. Untuk gaji, ia tidak jelas.

Dengan `String`, tiada satu pun tempat ditunjukkan. `"berhenti"`, `"Berhenti"` dan `"behenti"` semuanya sah, dan tarikh serta sebabnya memerlukan medan lain yang boleh kosong.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
use std::fmt;

#[derive(Debug, PartialEq)]
enum DaftarError {
    NoDuplikat(String),
    TidakAktif(String),
    TidakDijumpai(String),
}

impl fmt::Display for DaftarError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            DaftarError::NoDuplikat(no) => write!(f, "no pekerja '{no}' sudah wujud"),
            DaftarError::TidakAktif(no) => write!(f, "staf '{no}' tidak aktif"),
            DaftarError::TidakDijumpai(no) => write!(f, "staf '{no}' tidak dijumpai"),
        }
    }
}

impl std::error::Error for DaftarError {}

impl DaftarStaf {
    fn tambah(&mut self, staf: Staf) -> Result<(), DaftarError> {
        if self.senarai.iter().any(|s| s.no == staf.no) {
            return Err(DaftarError::NoDuplikat(staf.no));
        }
        self.senarai.push(staf);
        Ok(())
    }

    fn naik_gred(&mut self, no: &str, gred_baru: Gred) -> Result<(), DaftarError> {
        match self.senarai.iter_mut().find(|s| s.no == no) {
            Some(s) if s.adalah_aktif() => {
                s.gred = gred_baru;
                Ok(())
            }
            Some(_) => Err(DaftarError::TidakAktif(no.to_string())),
            None => Err(DaftarError::TidakDijumpai(no.to_string())),
        }
    }
}
```

`main` tidak berubah, dan outputnya sama: `{e}` kini memanggil `Display` anda. Tiga `contains(…)` dalam ujian pula tidak lagi compile, dan gantinya lebih kuat. `e.contains("sudah wujud")` memeriksa ejaan mesej; ini memeriksa **sebabnya**:

```rust,ignore
        assert_eq!(e, DaftarError::NoDuplikat("BAYU001".into()));
```

Pemanggil juga boleh `match` pada sebab itu, contohnya untuk memberi HTTP 409 bagi duplikat dan 404 bagi yang tidak dijumpai.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
#[derive(Debug, Clone)]
struct Staf<'a> {
    no: &'a str,
    nama: &'a str,
    // … medan lain sama
}

impl<'a> Staf<'a> {
    fn baru(no: &'a str, nama: &'a str, bahagian: Bahagian, gred: Gred) -> Self {
        Staf { no, nama, bahagian, gred, status: Status::Tetap, emel: None }
    }
    // … method lain tidak berubah
}

struct DaftarStaf<'a> {
    senarai: Vec<Staf<'a>>,
}
```

Dalam `impl<'a> DaftarStaf<'a>`, dua signature berubah: `tambah(&mut self, staf: Staf<'a>)` dan `cari(&self, no: &str) -> Option<&Staf<'a>>`. `main` tidak berubah langsung, dan itu mengelirukan: `"BAYU001"` ialah literal, jadi ia hidup selama program berjalan.

Harganya muncul dengan buffer sebenar:

```rust,ignore
    let teks = String::from("BAYU001,Ali Ahmad\nBAYU002,Siti Hawa"); // contohnya daripada fail
    let mut daftar = DaftarStaf::baru();
    for (no, nama) in teks.lines().filter_map(|b| b.split_once(',')) {
        daftar.tambah(Staf::baru(no, nama, Bahagian::ICT, Gred::Gred19)).unwrap();
    }
    drop(teks); // E0505: masih dipinjam oleh `daftar`
    daftar.laporan();
```

Fungsi `muat(laluan) -> DaftarStaf<'_>` yang membaca fail di dalamnya juga mustahil: `teks` mati di hujung fungsi itu. Daftar staf hidup lebih lama daripada buffer inputnya, jadi `String` ialah pilihan yang betul. Pinjaman sesuai untuk struct yang hidup sekejap, contohnya satu baris CSV yang sedang dibaca.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
    use std::mem::{offset_of, size_of};
    println!("Staf {} Option<Staf> {}", size_of::<Staf>(), size_of::<Option<Staf>>());
    println!("Status {} Option<u64> {}", size_of::<Status>(), size_of::<Option<u64>>());
    println!("bahagian {} status {} emel {}", offset_of!(Staf, bahagian), offset_of!(Staf, status), offset_of!(Staf, emel));
```

rustc 1.100.1, 64-bit Windows:

| | lalai | `#[repr(C)]` pada `Staf` |
|---|---|---|
| `Staf` | 104 | 104 |
| `Option<Staf>` | 104 | 104 |
| offset `no`, `nama` | 0, 24 | 0, 24 |
| offset `bahagian`, `gred` | 96, 97 | 48, 49 |
| offset `status`, `emel` | 72, 48 | 56, 80 |

- **`Option<Staf>` sama saiz.** `Staf` mengandungi `String`, dan kapasiti `String` tidak pernah melebihi `isize::MAX`. Nilai yang mustahil itu menjadi `None`. Tag `Status` (24 bait, sama seperti `String` di dalamnya) disimpan dengan cara yang sama.
- **`Option` menjadi lebih besar jika tiada nilai yang mustahil.** `u64` menggunakan semua coraknya, jadi `Option<u64>` ialah 16 bait.
- **`repr(C)` mengekalkan susunan anda.** Dua medan 1 bait di tengah diikuti 6 bait padding. Susunan lalai menolaknya ke hujung, tetapi 6 bait itu masih diperlukan supaya saiznya gandaan 8. Jadi jumlahnya kebetulan sama di sini. Dalam [Di Bawah Tabir](#-di-bawah-tabir-susun-atur-struct-enum-dan-niche), ia 40 lawan 48.

Nombor lalai boleh berubah dengan versi compiler. Jangan tulis kod yang bergantung padanya.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
impl DaftarStaf {
    fn laporan_mengikut_bahagian(&self) {
        let mut aktif: Vec<&Staf> = self.senarai.iter().filter(|s| s.adalah_aktif()).collect();
        aktif.sort_by_key(|s| s.bahagian.nama());
        for kumpulan in aktif.chunk_by(|a, b| a.bahagian == b.bahagian) {
            println!("{} ({})", kumpulan[0].bahagian.nama(), kumpulan.len());
            for s in kumpulan {
                println!("  {}", s.ringkasan());
            }
        }
    }
}
```

```text
ICT (2)
  [BAYU001] Ali Ahmad | ICT | Gred44 | RM4890.00 | Tetap | ali@example.com
  [BAYU002] Siti Hawa | ICT | Gred44 | RM4890.00 | Tetap | -
Kewangan (1)
  [BAYU003] Amin Razak | Kewangan | Gred29 | RM2394.00 | Kontrak hingga 2026-06-30 | -
Pengurusan (1)
  [BAYU004] Zara Lina | Pengurusan | Gred19 | RM1680.00 | Percubaan 3 bulan | zara@example.com
```

`chunk_by` hanya mengumpulkan yang **bersebelahan**, jadi `sort_by_key` mesti datang dahulu. Hanya pointer yang disusun, bukan `Staf`. Susunan asal di dalam setiap bahagian kekal, kerana `sort_by_key` stabil.

| | Susun + `chunk_by` | `HashMap<&str, Vec<&Staf>>` |
|---|---|---|
| Susunan bahagian | tetap | rawak; kunci perlu disusun sebelum dicetak |
| `Vec` yang dibuat | satu | satu bagi setiap bahagian |
| Sesuai untuk | cetak sekali lalu | mencari satu bahagian berulang kali |

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Penerima method mana perlu digunakan jika method mesti **mengubah**
medan struct pemanggil?

- A) `fn ubah(&self)`  B) `fn ubah(&mut self)`  C) `fn ubah(self)`  D) `fn ubah(mut self)`

<details><summary>Jawapan</summary>

**B.** `&mut self` meminjam pemanggil secara eksklusif untuk tempoh panggilan dan membenarkan
medan diubah; pemanggil perlu `let mut`. `&self` hanya membaca; `self`/`mut self` mengambil
pemilikan, jadi perubahan hanya berlaku pada nilai yang dipindahkan (kecuali nilai itu
dipulangkan dan digunakan semula).

</details>

**2. Ramal output.** Apa yang dicetak?

```rust
#[derive(Debug)]
enum Status {
    Baru,
    Selesai(u32),
}

fn main() {
    let senarai = [Status::Baru, Status::Selesai(3)];
    for s in &senarai {
        match s {
            Status::Baru => println!("baru"),
            Status::Selesai(n) => println!("selesai {n}"),
        }
    }
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
baru
selesai 3
```

`senarai` diiterasi dengan `&`, jadi `s` ialah `&Status`; match ergonomics membolehkan corak
`Status::Baru` dan mengikat `n: &u32` untuk `Status::Selesai(n)`. Tiada pemindahan nilai
berlaku.

</details>

**3. Cari bug.** Kenapa kod ini gagal, dan apakah pembetulan terkecil?

```rust,compile_fail,E0507
struct Pekerja {
    nama: String,
}

impl Pekerja {
    fn nama(&self) -> String {
        self.nama
    }
}

fn main() {
    let p = Pekerja { nama: String::from("Ali") };
    println!("{}", p.nama());
}
```

<details><summary>Jawapan</summary>

E0507: `self.nama` ialah `String` bukan `Copy`, dan `&self` hanya meminjam `p`; memulangkan
`self.nama` akan memindahkan medan keluar daripada nilai yang dipinjam. Pembetulan terkecil:

```rust
struct Pekerja {
    nama: String,
}

impl Pekerja {
    fn nama(&self) -> &str {
        &self.nama
    }
}
```

Jika pemilik baharu benar-benar diperlukan, `fn nama(&self) -> String { self.nama.clone() }`
compile tetapi menyalin buffer; lihat
[Clone vs Alternatives](clone_vs_alternatives.md).

</details>

**4. Cari bug.** Kenapa fungsi `lawan` gagal compile, dan apa yang perlu ditambah?

```rust,compile_fail,E0004
#[derive(Debug)]
enum Arah { Utara, Selatan, Timur, Barat }

fn lawan(a: &Arah) -> Arah {
    match a {
        Arah::Utara => Arah::Selatan,
        Arah::Selatan => Arah::Utara,
        Arah::Timur => Arah::Barat,
    }
}

fn main() {
    let a = Arah::Utara;
    println!("{:?}", lawan(&a));
}
```

<details><summary>Jawapan</summary>

E0004: `match` tidak menangani variant `Arah::Barat`. Tambah lengan
`Arah::Barat => Arah::Timur`. Elak menambah `_ => ...` jika anda mahu compiler terus
mengingatkan apabila variant baharu ditambah pada `Arah`.

```rust
#[derive(Debug)]
enum Arah { Utara, Selatan, Timur, Barat }

fn lawan(a: &Arah) -> Arah {
    match a {
        Arah::Utara => Arah::Selatan,
        Arah::Selatan => Arah::Utara,
        Arah::Timur => Arah::Barat,
        Arah::Barat => Arah::Timur,
    }
}

fn main() {
    let a = Arah::Utara;
    println!("{:?}", lawan(&a));
}
```

</details>

**5. Ramal output.** Adakah kod ini compile? Apa yang dicetak?

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Titik { x: i32, y: i32 }

fn main() {
    let a = Titik { x: 1, y: 2 };
    let mut b = a;
    b.x = 10;
    println!("{:?} {:?}", a, b);
}
```

<details><summary>Jawapan (output sebenar)</summary>

Ya, compile. Output:

```text
Titik { x: 1, y: 2 } Titik { x: 10, y: 2 }
```

`Titik` hanya mengandungi `i32` dan derive `Copy`, jadi `let mut b = a;` **menyalin** nilai;
`a` kekal dengan `x = 1`. Tanpa `Copy`, assignment itu akan memindahkan `a` dan `println!`
kedua akan gagal dengan E0382. Lihat [Move vs Copy](move_vs_copy.md).

</details>

**6. Senario.** Fungsi `baca_staf` membaca fail CSV ke dalam `String` tempatan dan memulangkan
`DaftarStaf`. Untuk versi kedua, anda cuba menukar medan `nama` dalam `Staf` daripada `String`
kepada `&str` supaya tiada salinan dibuat. Adakah ini boleh berfungsi tanpa perubahan lain?
Terangkan.

<details><summary>Jawapan</summary>

Tidak. `String` fail di-drop apabila `baca_staf` tamat, jadi `&str` dalam `DaftarStaf` akan
menunjuk ke buffer yang sudah bebas (compiler menolak dengan ralat lifetime, biasanya E0515
atau E0597). Untuk meminjam, struct perlu parameter lifetime (`struct Staf<'a> { nama: &'a str }`),
`DaftarStaf<'a>` juga mesti membawa `'a`, dan pemanggil mesti memiliki buffer input yang hidup
lebih lama daripada daftar. Jika daftar dipulangkan daripada fungsi yang membaca fail sendiri,
simpan `String` yang dimiliki — seperti dalam makmal. Rujuk
[References & Lifetimes](references_lifetimes.md) dan [String vs &str](strings.md).

</details>

---

# 📌 Intipati

- **Struct** mengumpulkan data bernama; **tuple struct** memberi nama pada kedudukan
  (`Meter(f64)`) untuk keselamatan jenis; **unit struct** (`struct Penanda;`) tiada data dan
  bersaiz 0 bait.
- **`impl`** meletakkan method berasingan daripada definisi data. `&self` membaca, `&mut self`
  mengubah (pemanggil perlu `let mut`), `self` mengambil pemilikan (berguna untuk builder), dan
  associated function tanpa `self` dipanggil `Jenis::fungsi()`.
- **Enum** mewakili satu daripada beberapa kemungkinan. Varian boleh membawa data sendiri
  (`Kontrak { tamat: String }`, `Selesai(u32)`), jadi keadaan tidak sah tidak dapat dibina
  sebagai nilai biasa.
- **`match`** pada enum mesti exhaustive. Jika variant baharu ditambah, compiler menunjukkan
  semua `match` yang perlu dikemas kini; elak `_` jika anda mahu perlindungan itu.
- **Builder chaining** menggunakan `mut self -> Self` untuk mengubah nilai yang dipindahkan
  dan memulangkannya semula. Corak Builder lengkap (type-state, validation) ada dalam
  [Design Patterns](design_patterns.md#bahagian-1-builder-pattern-).
- **Pemilikan** terpakai pada struct dan enum: struct yang mengandungi `String` tidak `Copy`;
  `let b = a;` memindahkan nilai. `#[derive(Clone)]` menyediakan `.clone()` secara eksplisit.
- **Derive**: `Debug` untuk `{:?}`, `Clone`, `Copy`, `PartialEq`/`Eq`, `Default`, `Hash` dan
  lain-lain. `Display` tidak boleh di-derive; tulis `impl std::fmt::Display` manual.
- **Di bawah tabir:** `repr(Rust)` boleh menyusun semula medan dan menambah padding; enum
  menyimpan tag + payload; niche mengoptimumkan `Option<&T>`/`Option<Box<T>>` (dan kadang-kadang
  enum kecil). Jangan bergantung pada susunan bait `repr(Rust)` untuk FFI/binari.
- **Ralat biasa:** E0063 (medan tertinggal), E0277 (`Debug` tiada), E0507 (pindah medan di
  belakang `&self`), E0004 (`match` tidak exhaustive), E0594 (ubah tanpa `let mut`) dan E0599
  (lupa `&self` pada method).

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Ownership](ownership.md) | Move, borrow, `Copy`, `Clone` dan `Drop` untuk nilai struct/enum |
| [Move vs Copy](move_vs_copy.md) | Kenapa struct dengan `String` dipindahkan, dan struktur kecil boleh `Copy` |
| [References & Lifetimes](references_lifetimes.md) | Method `&self`/`&mut self`, elision output, struct ber-lifetime dan `&'a str` |
| [String vs &str](strings.md) | Pilihan antara `String` dimiliki dengan `&str` yang dipinjam untuk medan dan parameter |
| [Match & Pattern Matching](match_advanced.md) | Guard, julat, or-pattern, `@`, destructuring dan match ergonomics |
| [if let, while let, let else](if_let.md) | Membaca satu variant enum tanpa `match` penuh |
| [Destructuring](destructuring.md) | Memecahkan struct, tuple struct dan enum kepada medan/komponen |
| [Option & Result](option_result.md) | Jenis enum `std` untuk "mungkin tiada" dan "berjaya atau gagal" |
| [Generics](generics.md) | Struct/enum generik seperti `struct Kotak<T>` dan `enum Hasil<T, E>` |
| [Trait System](trait_system.md) | `impl Trait for Struct`, trait bound dan method lalai |
| [Derive](derive_guide.md) | `Debug`, `Clone`, `Copy`, `PartialEq`, `Default`, `Hash` dan derive tersuai |
| [Design Patterns](design_patterns.md) | Builder, newtype, type-state dan command menggunakan struct/enum |
| [Modules & Struktur Projek](modules_project_structure.md) | Meletakkan struct/enum dalam module dan mengawal `pub` |
| [Glosari](glosari.md) | Istilah struct, enum, variant, method, associated function dan derive |

---

# 📋 Rujukan Pantas — Struct & Enum Cheat Sheet

## Struct

```rust,ignore
// Definisi
struct Nama { field: Type, field2: Type }

// Buat — semua medan mesti diberi
let s = Nama { field: nilai, field2: nilai };

// Akses dan ubah (perlu binding mut)
let mut s = Nama { field: nilai, field2: nilai };
s.field = nilai_baru;

// Struct update syntax — baki medan dari s1
let s2 = Nama { field: nilai, ..s1 };
// Medan bukan-Copy yang diambil dari s1 akan dipindahkan; jika perlu s1 kemudian, klon dahulu

// Tuple struct — nama baru untuk kedudukan
struct Meter(f64);
let m = Meter(1500.0);
let Meter(nilai) = m;   // destructure
println!("{}", Meter(2.0).0);

// Unit struct — tiada medan, saiz 0
struct Penanda;
let p = Penanda;
```

## impl dan Method

```rust,ignore
impl Nama {
    fn baru(args) -> Self { .. }          // associated function (tiada self)
    fn baca(&self) -> T { .. }            // pinjam immutable
    fn ubah(&mut self, args) { .. }       // pinjam mutable; pemanggil perlu let mut
    fn tukar(self) -> Self { .. }         // consume; sesuai untuk builder/chaining
}

let n = Nama::baru(args);                 // panggil associated function
n.baca();                                 // method
let n = n.tukar();                        // n lama dipindahkan, guna nilai baharu
```

| Penerima | Boleh baca? | Boleh ubah pemanggil? | Pemanggil selepas panggilan |
|---|---|---|---|
| `&self` | Ya | Tidak | Masih memiliki nilai |
| `&mut self` | Ya | Ya | Masih memiliki nilai (binding `mut`) |
| `self` | Ya | Ya (pada nilai yang dimiliki) | Nilai dipindahkan |
| tiada `self` | — | — | Dipanggil `Jenis::fungsi(...)` |

## Enum

```rust,ignore
enum Status {
    Tetap,                          // unit variant
    Kontrak { tamat: String },      // struct-like variant
    Selesai(u32),                   // tuple-like variant
}

let s = Status::Kontrak { tamat: "2026-06-30".into() };

match s {
    Status::Tetap => ..,
    Status::Kontrak { tamat } => ..,   // bind medan
    Status::Selesai(n) => ..,          // bind tuple field
}
```

> ℹ️ `Option<T>` (`Some`/`None`) dan `Result<T, E>` (`Ok`/`Err`) ialah enum `std` biasa.
> Method, operator `?` dan corak penggunaan penuh: [Option & Result](option_result.md).

## Derive Biasa

```rust,ignore
#[derive(Debug)]                 // {:?} dan {:#?}
#[derive(Clone)]                 // .clone() — salinan explicit
#[derive(Copy, Clone)]           // salinan implicit; semua medan mesti Copy
#[derive(PartialEq, Eq)]         // == dan != ; Eq untuk kesamaan penuh
#[derive(PartialOrd, Ord)]       // <, <=, >, >= dan .sort()
#[derive(Hash)]                  // kunci HashMap/HashSet
#[derive(Default)]               // Jenis::default()
// Display TIDAK boleh di-derive — tulis impl std::fmt::Display manual
```

## Bila Guna Apa

```text
Struct        → kumpulkan data berkaitan yang wujud serentak (borang, rekod, konfigurasi)
Tuple struct  → bungkus satu/lebih nilai dengan nama jenis untuk keselamatan (Meter, Warna)
Unit struct   → penanda jenis atau pelaksanaan trait tanpa data
Enum          → satu daripada beberapa keadaan/variant; data khusus ikut variant
impl          → method membaca/mengubah/mengurus nilai struct atau enum
match         → baca semua variant enum secara exhaustive
Option<T>     → "ada atau tiada?"  → [Option & Result](option_result.md)
Result<T, E>  → "berjaya atau gagal, dan kenapa?" → [Option & Result](option_result.md)
```

---

*Struct & Enum dalam Rust — daripada borang mudah hingga enum dengan data, method, susun atur
memori dan sistem pengurusan staf yang lengkap. Selamat belajar!* 🦀
