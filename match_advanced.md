# 🎯 Advanced Match & Pattern Matching dalam Rust

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - tulis `match` yang exhaustive dengan guard, julat, or-pattern dan binding `@`
> - susun lengan dengan betul dan baca amaran `unreachable_patterns`
> - faham beza `match x` dan `match &x` (match ergonomics edition 2024)
> - baca dan betulkan 6 ralat pattern yang paling biasa
>
> ➡️ **Seterusnya:** [if let, while let, let else](if_let.md) · 🔗 **Berkaitan:** [if let, while let, let else](if_let.md), [Destructuring](destructuring.md)
<!-- meta:end -->

> Panduan lengkap pattern matching: dari asas hingga nested patterns, guards, bindings dan lebih.
> Gaya Head First — visual, hands-on, ada Brain Teaser!

---

## Apa Itu Pattern Matching?

```
Pattern matching = cara Rust "check bentuk" sesuatu nilai.

Macam acuan kek:
  ┌────────────────┐
  │  Nilai: Some(42)│
  └────────────────┘
       ↓ match
  Some(x) → ✔ sesuai! x = 42
  None    → ✘ tidak sesuai

Berbeza dari if/else biasa:
  if/else → check SYARAT (true/false)
  match   → check BENTUK + ekstrak DATA serentak
```

---

## Kenapa Pattern Matching Rust Berkuasa?

```
Bahasa lain:           Rust:
  if val == Some(x) {    match val {
    use(x);                Some(x) => use(x),
  }                        None    => ...,
                         }

Rust match:
  ✔ Exhaustive — compiler paksa semua kes ditangani
  ✔ Destructure — ekstrak nilai terus dalam pattern
  ✔ Guards — tambah syarat extra
  ✔ Bindings — nama bahagian yang matched
  ✔ Nested — pattern dalam pattern
  ✔ Multiple patterns — | untuk OR
  ✔ Range — match julat nilai
```

---

## Peta Pembelajaran

```
Bab 1  → match Asas & Exhaustive
Bab 2–3 → Destructuring (rujukan + latihan susunan lengan)
Bab 4  → Guards — if dalam match
Bab 5  → Binding — @ operator
Bab 6  → Nested Patterns (rujukan)
Bab 7  → if let, while let, let else (rujukan)
Bab 8  → Pattern dalam parameter (rujukan + latihan)
Bab 9  → Pattern Lanjutan
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 6 ralat pattern biasa
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Interpreter Ekspresi
✅     → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: match Asas & Exhaustive 🎪

## Sintaks match

```rust
fn main() {
    let nombor = 7;

    let label = match nombor {
        1        => "satu",
        2        => "dua",
        3 | 4    => "tiga atau empat",   // multiple values dengan |
        5..=9    => "lima hingga sembilan", // range pattern
        10       => "sepuluh",
        _        => "lain-lain",          // wildcard — tangkap semua
    };
    println!("{} → {}", nombor, label);

    // match adalah expression — ada nilai!
    let mutlak = match nombor < 0 {
        true  => -nombor,
        false => nombor,
    };
    println!("|{}| = {}", nombor, mutlak);
}
```

---

## Exhaustive — Semua Kes Mesti Ditangani

```rust,compile_fail,E0004
enum Warna { Merah, Hijau, Biru, Kuning }

fn nama_warna(w: Warna) -> &'static str {
    match w {
        Warna::Merah  => "merah",
        Warna::Hijau  => "hijau",
        Warna::Biru   => "biru",
        // Warna::Kuning  ← hilang!
        // ERROR: non-exhaustive patterns — `Kuning` not covered
    }
}

// ✔ Betul — semua kes ditangani
fn nama_warna_betul(w: Warna) -> &'static str {
    match w {
        Warna::Merah  => "merah",
        Warna::Hijau  => "hijau",
        Warna::Biru   => "biru",
        Warna::Kuning => "kuning",
    }
}

// Atau guna wildcard _ untuk "lain-lain"
fn ada_merah(w: Warna) -> bool {
    match w {
        Warna::Merah => true,
        _            => false,  // semua warna lain
    }
}
```

> 💡 **Kelebihan Exhaustive:** Kalau tambah variant baru ke enum, **semua match tanpa wildcard (`_` atau binding catch-all) akan gagal compile** sehingga anda tambah kes untuk variant baru. Tiada bug tersembunyi!

---

## Match dengan Return Value & Block

```rust
fn main() {
    let gred = 78u32;

    // match dengan block — boleh ada banyak baris
    let komen = match gred {
        90..=100 => {
            println!("Tahniah! Cemerlang!");
            "Lulus dengan cemerlang"
        }
        75..=89 => {
            println!("Bagus! Teruskan usaha.");
            "Lulus dengan baik"
        }
        50..=74 => "Lulus, boleh tingkatkan lagi",
        _       => {
            println!("Perlu belajar lebih keras.");
            "Gagal"
        }
    };

    println!("Gred {}: {}", gred, komen);

    // match dengan unit return (tiada nilai)
    let hari = "Sabtu";
    match hari {
        "Sabtu" | "Ahad" => println!("Hujung minggu!"),
        _                => println!("Hari bekerja"),
    }
}
```

---

## 🧠 Brain Teaser #1

Apa yang compiler complain tentang kod ini?

```rust
enum Status { Aktif, Tidak, Pending, Ditangguh }

fn cerita(s: Status) -> &'static str {
    match s {
        Status::Aktif   => "sedang berjalan",
        Status::Tidak   => "tidak aktif",
        _               => "dalam proses",
    }
}

// Kemudian kita tambah variant baru:
// enum Status { Aktif, Tidak, Pending, Ditangguh, DiSenaraiBantah }
```

<details>
<summary>👀 Jawapan</summary>

**Tiada error** — wildcard `_` menangkap semua variant termasuk `DiSenaraiBantah`.

Ini sebenarnya **bahaya** — variant baru `DiSenaraiBantah` secara senyap jatuh ke kes `"dalam proses"` tanpa kita sedar.

**Cara lebih selamat:** Explicit semua variant, tiada wildcard:
```rust,ignore
fn cerita(s: Status) -> &'static str {
    match s {
        Status::Aktif          => "sedang berjalan",
        Status::Tidak          => "tidak aktif",
        Status::Pending        => "dalam proses",
        Status::Ditangguh      => "ditangguhkan",
        // Status::DiSenaraiBantah  ← compiler akan ERROR di sini!
    }
}
```
Dengan cara ini, tambah variant baru = compiler alert anda untuk tambah kes.
</details>

---

# BAB 2–3: Destructuring dalam Pattern → Destructuring 🧩

Memecah struct, enum, tuple, array dan slice diterangkan sekali sahaja dalam
[Destructuring](destructuring.md):

| Topik | Di mana |
|---|---|
| Struct (termasuk `..` untuk abaikan field) | [Destructuring › Bab 2](destructuring.md#bab-2-destructuring-structs-) |
| Enum, `Option`, `Result` | [Destructuring › Bab 3](destructuring.md#bab-3-destructuring-enums-) |
| Tuple | [Destructuring › Bab 4](destructuring.md#bab-4-destructuring-tuples-) |
| Array dan slice pattern (`[first, .., last]`, `rest @ ..`) | [Destructuring › Bab 5](destructuring.md#bab-5-destructuring-arrays--slices-) |

Latihan di bawah kekal di sini kerana ia tentang **susunan lengan** `match`:

## 🧠 Brain Teaser #2

Apa output kod ini?

```rust
fn analisis(data: &[i32]) -> &str {
    match data {
        [.., last] if *last > 100 => "besar di hujung",
        [first, ..] if *first < 0 => "negatif di depan",
        [x] if *x == 0            => "sifar tunggal",
        []                        => "kosong",
        _                         => "biasa",
    }
}

fn main() {
    println!("{}", analisis(&[]));
    println!("{}", analisis(&[0]));
    println!("{}", analisis(&[-5, 10, 20]));
    println!("{}", analisis(&[10, 20, 200]));
    println!("{}", analisis(&[1, 2, 3]));
}
```

<details>
<summary>👀 Jawapan</summary>

```
kosong
sifar tunggal
negatif di depan
besar di hujung
biasa
```

Perhatikan urutan matching — Rust cuba dari atas ke bawah. `[-5, 10, 20]` memenuhi `[first, ..]` dengan guard `*first < 0`, bukan `_`. `[10, 20, 200]` memenuhi `[.., last]` dengan guard `*last > 100`.
</details>

---

# BAB 4: Guards — if dalam match 🛡️

## Match Guards

```rust
fn main() {
    let num = Some(7);

    // Guard — tambah syarat extra selepas pattern
    match num {
        Some(x) if x < 0  => println!("{} adalah negatif", x),
        Some(x) if x == 0 => println!("Sifar"),
        Some(x) if x > 10 => println!("{} lebih dari 10", x),
        Some(x)            => println!("{} antara 1 dan 10", x),
        None               => println!("Tiada nilai"),
    }

    // Guard dengan binding
    let pasangan = (3, -2);
    match pasangan {
        (x, y) if x == y       => println!("Sama!"),
        (x, y) if x + y == 0   => println!("Jumlah sifar: {} + {}", x, y),
        (x, _) if x % 2 == 0   => println!("x genap: {}", x),
        (x, y)                  => println!("Lain: ({}, {})", x, y),
    }

    // Guard dengan | (multiple patterns + guard)
    let c = 'a';
    match c {
        'a' | 'e' | 'i' | 'o' | 'u' => println!("Vokal kecil"),
        'A' | 'E' | 'I' | 'O' | 'U' => println!("Vokal besar"),
        c if c.is_alphabetic()        => println!("Huruf: {}", c),
        c if c.is_numeric()           => println!("Nombor: {}", c),
        _                             => println!("Lain: {}", c),
    }
}
```

---

## Guards dengan Struct & Complex Conditions

```rust
#[derive(Debug)]
struct Pelajar {
    nama:   String,
    markah: f64,
    hadir:  u32, // hari hadir
}

fn tentukan_keputusan(p: &Pelajar) -> &str {
    match p {
        // Guard periksa berbilang field
        Pelajar { markah, hadir, .. }
            if *markah >= 85.0 && *hadir >= 80  => "Lulus Cemerlang",

        Pelajar { markah, hadir, .. }
            if *markah >= 60.0 && *hadir >= 60  => "Lulus",

        Pelajar { hadir, .. }
            if *hadir < 40                       => "Gagal (hadir rendah)",

        Pelajar { markah, .. }
            if *markah < 40.0                    => "Gagal (markah rendah)",

        _                                         => "Perlu semak semula",
    }
}

fn main() {
    let pelajar = vec![
        Pelajar { nama: "Ali".into(),  markah: 90.0, hadir: 85 },
        Pelajar { nama: "Siti".into(), markah: 70.0, hadir: 65 },
        Pelajar { nama: "Amin".into(), markah: 55.0, hadir: 30 },
        Pelajar { nama: "Zara".into(), markah: 35.0, hadir: 70 },
    ];

    for p in &pelajar {
        println!("{}: {}", p.nama, tentukan_keputusan(p));
    }
}
```

---

## ⚠ Guard Tidak Affect Exhaustiveness

```rust
fn main() {
    let x: i32 = 5;

    // Guards TIDAK dikira untuk exhaustiveness!
    // Kod ini akan ERROR — _ diperlukan walaupun guard cover semua kes
    // match x {
    //     n if n < 0  => println!("negatif"),
    //     n if n >= 0 => println!("tidak negatif"),
    //     // Compiler tidak tahu guard cover semua — perlukan _
    // }

    // ✔ Betul — tambah _ atau kes tanpa guard
    match x {
        n if n < 0  => println!("negatif: {}", n),
        n if n > 0  => println!("positif: {}", n),
        _           => println!("sifar"),
    }
}
```

---

# BAB 5: Binding — @ Operator 🏷️

## @ untuk Bind dan Test Serentak

```rust
fn main() {
    let num = 7;

    // @ — bind nilai ke nama DAN test pattern serentak
    match num {
        n @ 1..=5  => println!("n={} antara 1 dan 5", n),
        n @ 6..=10 => println!("n={} antara 6 dan 10", n),
        n          => println!("n={} di luar julat", n),
    }

    // Tanpa @ — tidak dapat nilai dalam range pattern
    // match num {
    //     1..=5  => println!("antara 1 dan 5 tapi tak tahu nilai!"),
    // }

    // @ dalam enum destructuring
    #[derive(Debug)]
    enum Mesej {
        Nilai(i32),
        Nama(String),
    }

    let m = Mesej::Nilai(42);
    match m {
        Mesej::Nilai(n @ 1..=50)   => println!("Nilai kecil: {}", n),
        Mesej::Nilai(n @ 51..=100) => println!("Nilai besar: {}", n),
        Mesej::Nilai(n)            => println!("Nilai luar: {}", n),
        Mesej::Nama(s)             => println!("Nama: {}", s),
    }
}
```

---

## @ dalam Struct Patterns

```rust
#[derive(Debug)]
struct Titik { x: i32, y: i32 }

fn main() {
    let t = Titik { x: 7, y: 3 };

    match t {
        // Bind seluruh struct DAN destructure
        ref p @ Titik { x, y } if x > 0 && y > 0 => {
            println!("Kuadran pertama: {:?}", p);
            println!("x={}, y={}", x, y);
        }
        Titik { x: x @ 0, y } => {
            println!("Pada paksi Y dengan nilai y={}", y);
        }
        Titik { x, y } => {
            println!("Titik lain: ({}, {})", x, y);
        }
    }

    // @ dalam match nested — sangat berguna!
    let nilai: Option<i32> = Some(15);
    match nilai {
        Some(n @ 10..=20) => println!("Dalam julat 10-20: {}", n),
        Some(n @ 1..=9)   => println!("Kecil: {}", n),
        Some(n)           => println!("Besar: {}", n),
        None              => println!("Tiada"),
    }
}
```

---

## 🧠 Brain Teaser #3

Apakah output dan apakah fungsi `@` dalam pattern ini?

```rust
fn main() {
    let code = Some(404u32);

    let mesej = match code {
        Some(c @ 200..=299) => format!("Berjaya ({})", c),
        Some(c @ 300..=399) => format!("Redirect ({})", c),
        Some(c @ 400..=499) => format!("Client Error ({})", c),
        Some(c @ 500..=599) => format!("Server Error ({})", c),
        Some(c)             => format!("Kod lain: {}", c),
        None                => "Tiada kod".to_string(),
    };

    println!("{}", mesej);
}
```

<details>
<summary>👀 Jawapan</summary>

Output: `Client Error (404)`

`@` membolehkan:
1. **Test** — adakah nilai dalam julat `400..=499`?
2. **Bind** — jika ya, bind nilai tersebut kepada nama `c`

Tanpa `@`, kita boleh check range tapi tidak dapat nilai:
```rust,ignore
400..=499 => format!("Client Error (??)")  // ← tidak ada nilai kod!
```

Dengan `@`:
```rust,ignore
c @ 400..=499 => format!("Client Error ({})", c)  // ← ada nilai kod!
```
</details>

---

# BAB 6: Nested Patterns → Destructuring 🪆

Pattern bersarang (struct dalam enum dalam struct, `Option<Option<T>>`, `Vec<Option<T>>`):
[Destructuring › Bab 6](destructuring.md#bab-6-nested-destructuring-).

---

# BAB 7: if let, while let, let else → if let 🔄

Bentuk ringkas `match` untuk satu kes diterangkan dalam [if let, while let, let else](if_let.md):
[if let](if_let.md#bab-1-if-let-asas-), [if-let chain (Rust 1.88+, edition 2024)](if_let.md#bab-3-if-let-chains--rust-188-edition-2024-),
[while let](if_let.md#bab-4-while-let-), [let else](if_let.md#bab-5-let-else--early-return-pattern-) dan
[panduan memilih antara match / if let / let else](if_let.md#bab-8-if-let-vs-match--bila-pilih-apa-).

---

# BAB 8: Pattern dalam Parameter & `for` → Destructuring 🔧

Pattern dalam parameter fungsi, closure dan gelung `for`:
[Destructuring › Bab 1](destructuring.md#destructuring-dalam-loop) dan [Bab 7](destructuring.md#bab-7-destructuring-dalam-function-parameters-).

## 🧠 Brain Teaser #4

Tulis fungsi menggunakan pattern matching yang terima `Vec<(String, Option<u32>)>` dan return jumlah semua nilai `Some`, abaikan `None`.

<details>
<summary>👀 Jawapan</summary>

```rust
fn jumlah_ada(data: &[(String, Option<u32>)]) -> u32 {
    data.iter()
        .filter_map(|(_, nilai)| *nilai)  // destructure tuple, ambil Some
        .sum()
}

// Atau dengan match eksplisit:
fn jumlah_ada_v2(data: &[(String, Option<u32>)]) -> u32 {
    let mut jumlah = 0;
    for (_, nilai) in data {
        if let Some(n) = nilai {
            jumlah += n;
        }
    }
    jumlah
}

fn main() {
    let data = vec![
        ("Ali".into(),  Some(85)),
        ("Siti".into(), None),
        ("Amin".into(), Some(70)),
        ("Zara".into(), Some(90)),
    ];
    println!("Jumlah: {}", jumlah_ada(&data));   // 245
    println!("Jumlah: {}", jumlah_ada_v2(&data)); // 245
}
```
</details>

---

# BAB 9: Pattern Lanjutan 🎯

## matches! Macro

```rust
fn main() {
    let nilai: Option<i32> = Some(7);

    // matches! — return bool, berguna dalam filter
    println!("{}", matches!(nilai, Some(x) if x > 5)); // true
    println!("{}", matches!(nilai, None));               // false

    // Sangat berguna dalam iterator
    let list = vec![Some(1), None, Some(3), None, Some(5)];
    let ada_nilai: Vec<&Option<i32>> = list.iter()
        .filter(|x| matches!(x, Some(_)))
        .collect();
    println!("{}", ada_nilai.len()); // 3

    // matches! dengan enum
    #[derive(Debug)]
    enum Status { Aktif, Tidak, Pending }
    let statuses = vec![Status::Aktif, Status::Tidak, Status::Pending, Status::Aktif];

    let aktif_count = statuses.iter()
        .filter(|s| matches!(s, Status::Aktif))
        .count();
    println!("Aktif: {}", aktif_count); // 2
}
```

---

## Or-Patterns dalam Struct

```rust
#[derive(Debug)]
enum Token {
    Plus,
    Minus,
    Kali,
    Bahagi,
    Nombor(f64),
    Huruf(String),
}

fn adalah_operator(t: &Token) -> bool {
    matches!(t, Token::Plus | Token::Minus | Token::Kali | Token::Bahagi)
}

fn nilai_nombor(t: &Token) -> Option<f64> {
    match t {
        Token::Nombor(n) => Some(*n),
        _                => None,
    }
}

fn main() {
    let tokens = vec![
        Token::Nombor(3.0),
        Token::Plus,
        Token::Nombor(4.0),
        Token::Kali,
        Token::Nombor(2.0),
    ];

    for t in &tokens {
        if adalah_operator(t) {
            println!("{:?} adalah operator", t);
        } else if let Some(n) = nilai_nombor(t) {
            println!("Nombor: {}", n);
        }
    }
}
```

---

## Refutability → Destructuring

Pattern yang *pasti* sepadan (irrefutable) vs yang *mungkin* gagal (refutable), dan di
mana setiap satu dibenarkan: [Destructuring › Irrefutable vs Refutable](destructuring.md#irrefutable-vs-refutable-patterns).
Ralat sebenar bila tersilap: [Ralat 3 (E0005)](#ralat-3-e0005--pattern-refutable-dalam-let).

---

## Pattern dalam impl & Traits

```rust
use std::fmt;

#[derive(Debug, Clone, PartialEq)]
enum Nilai {
    Int(i64),
    Float(f64),
    Bool(bool),
    Teks(String),
    Senarai(Vec<Nilai>),
    Tiada,
}

impl Nilai {
    fn adalah_truthy(&self) -> bool {
        match self {
            Nilai::Bool(false) | Nilai::Tiada => false,
            Nilai::Int(0)                     => false,
            Nilai::Teks(s) if s.is_empty()    => false,
            Nilai::Senarai(v) if v.is_empty() => false,
            _                                 => true,
        }
    }

    fn jenis(&self) -> &str {
        match self {
            Nilai::Int(_)     => "int",
            Nilai::Float(_)   => "float",
            Nilai::Bool(_)    => "bool",
            Nilai::Teks(_)    => "teks",
            Nilai::Senarai(_) => "senarai",
            Nilai::Tiada      => "tiada",
        }
    }
}

impl fmt::Display for Nilai {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Nilai::Int(n)     => write!(f, "{}", n),
            Nilai::Float(n)   => write!(f, "{:.2}", n),
            Nilai::Bool(b)    => write!(f, "{}", b),
            Nilai::Teks(s)    => write!(f, "\"{}\"", s),
            Nilai::Senarai(v) => {
                write!(f, "[")?;
                for (i, item) in v.iter().enumerate() {
                    if i > 0 { write!(f, ", ")?; }
                    write!(f, "{}", item)?;
                }
                write!(f, "]")
            }
            Nilai::Tiada => write!(f, "tiada"),
        }
    }
}

fn main() {
    let vals = vec![
        Nilai::Int(42),
        Nilai::Float(3.14),
        Nilai::Bool(true),
        Nilai::Teks("hello".into()),
        Nilai::Senarai(vec![Nilai::Int(1), Nilai::Int(2)]),
        Nilai::Tiada,
        Nilai::Int(0),
        Nilai::Bool(false),
    ];

    for v in &vals {
        println!("{} ({}) → truthy: {}", v, v.jenis(), v.adalah_truthy());
    }
}
```

---

# 🔬 Di Bawah Tabir

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Semakan *exhaustiveness*: compiler membuktikan setiap nilai yang mungkin dipadankan oleh sekurang-kurangnya satu lengan. Guard (`if …`) **tidak** dikira (lihat Ralat 2) |
| **Masa compile** | Semakan *reachability*: lengan yang tidak mungkin dicapai diberi amaran `unreachable_patterns` |
| **Masa compile** | *Binding mode*: bila anda match pada reference (`match &x`) dengan pattern bukan-reference, binding menjadi pinjaman secara automatik ("match ergonomics") |
| **Masa runtime** | `match` disusun menjadi perbandingan dan lompatan. Untuk integer atau tag enum yang padat, compiler boleh menjana jadual lompatan (*jump table*) |
| **Masa runtime** | Lengan diuji **mengikut susunan**: lengan pertama yang sepadan (termasuk guard) menang |

Implikasi: menambah varian baru pada enum serta-merta menghasilkan ralat compile di setiap
`match` yang belum menanganinya — kecuali yang menggunakan `_`. Sebab itu `_` pada enum
anda sendiri patut digunakan dengan berhati-hati.

---

# 🧪 Dari Salah ke Betul: 6 Ralat Pattern Biasa

Output di bawah ialah output sebenar `cargo build` (rustc 1.100.1, edition 2024; pada
Windows laluan dipapar `src\main.rs`).

## Ralat 1: E0004 — varian enum baru belum ditangani

```rust,compile_fail,E0004
enum Status {
    Baru,
    Dibayar,
    Dihantar,
    Dibatalkan, // ← varian baru ditambah kemudian
}

fn label(s: &Status) -> &'static str {
    match s {
        Status::Baru => "Menunggu bayaran",
        Status::Dibayar => "Sedang disediakan",
        Status::Dihantar => "Dalam perjalanan",
    }
}

fn main() {
    println!("{}", label(&Status::Dibatalkan));
}
```

```text
error[E0004]: non-exhaustive patterns: `&Status::Dibatalkan` not covered
  --> src/main.rs:9:11
   |
 9 |     match s {
   |           ^ pattern `&Status::Dibatalkan` not covered
   |
note: `Status` defined here
  --> src/main.rs:1:6
   |
 1 | enum Status {
   |      ^^^^^^
...
 5 |     Dibatalkan, // ← varian baru ditambah kemudian
   |     ---------- not covered
   = note: the matched value is of type `&Status`
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
   |
12 ~         Status::Dihantar => "Dalam perjalanan",
13 ~         &Status::Dibatalkan => todo!(),
   |
```

Inilah kekuatan `match`: compiler menjumpai **setiap** tempat yang perlu dikemas kini.
Tambah lengan sebenar (`Status::Dibatalkan => "Dibatalkan"`), bukan `_ => …` yang akan
menelan varian masa depan secara senyap.

## Ralat 2: E0004 — guard tidak dikira untuk exhaustiveness

```rust,compile_fail,E0004
fn kategori(umur: i32) -> &'static str {
    match umur {
        u if u < 18 => "remaja",
        u if u >= 18 => "dewasa",
    }
}

fn main() {
    println!("{}", kategori(20));
}
```

```text
error[E0004]: non-exhaustive patterns: `i32::MIN..=i32::MAX` not covered
 --> src/main.rs:2:11
  |
2 |     match umur {
  |           ^^^^ pattern `i32::MIN..=i32::MAX` not covered
  |
  = note: the matched value is of type `i32`
  = note: match arms with guards don't count towards exhaustivity
help: ensure that all possible cases are being handled by adding a match arm with a wildcard pattern or an explicit pattern as shown
  |
4 ~         u if u >= 18 => "dewasa",
5 ~         i32::MIN..=i32::MAX => todo!(),
  |
```

Kita tahu `u < 18` dan `u >= 18` meliputi semua, tetapi compiler tidak menilai guard.
Gunakan julat (dipadankan oleh compiler), atau jadikan lengan terakhir tanpa guard:

```rust
fn kategori(umur: i32) -> &'static str {
    match umur {
        ..18 => "remaja", // julat eksklusif: stabil sejak Rust 1.80
        18.. => "dewasa",
    }
}

fn main() {
    println!("{}", kategori(20)); // dewasa
}
```

## Ralat 3: E0005 — pattern *refutable* dalam `let`

```rust,compile_fail,E0005
fn main() {
    let input: Option<u32> = "42".parse().ok();
    let Some(n) = input;
    println!("{n}");
}
```

```text
error[E0005]: refutable pattern in local binding
 --> src/main.rs:3:9
  |
3 |     let Some(n) = input;
  |         ^^^^^^^ pattern `None` not covered
  |
  = note: `let` bindings require an "irrefutable pattern", like a `struct` or an `enum` with only one variant
  = note: for more information, visit https://doc.rust-lang.org/book/ch19-02-refutability.html
  = note: the matched value is of type `Option<u32>`
help: you might want to use `let...else` to handle the variant that isn't matched
  |
3 |     let Some(n) = input else { todo!() };
  |                         ++++++++++++++++
```

```rust
fn main() {
    let input: Option<u32> = "42".parse().ok();
    let Some(n) = input else {
        println!("Input bukan nombor");
        return;
    };
    println!("{n}"); // 42
}
```

Butiran `let else`: [if let, while let, let else](if_let.md#bab-5-let-else--early-return-pattern-).

## Ralat 4: amaran — lengan tidak boleh dicapai (dan bug sebenar!)

```rust
fn gred(markah: u32) -> char {
    match markah {
        0..=49 => 'E',
        _ => 'B',
        80..=100 => 'A',
    }
}

fn main() {
    println!("{}", gred(90));
}
```

```text
warning: unreachable pattern
 --> src/main.rs:5:9
  |
4 |         _ => 'B',
  |         - matches any value
5 |         80..=100 => 'A',
  |         ^^^^^^^^ no value can reach this
  |
  = note: `#[warn(unreachable_patterns)]` (part of `#[warn(unused)]`) on by default
```

Program ini compile dan mencetak `B` untuk markah 90 — salah. `_` menangkap semua, jadi
lengan selepasnya tidak pernah diuji. **Amaran ini selalunya bug.** Letak pattern yang
spesifik dahulu, `_` (atau julat terakhir) di hujung.

## Ralat 5: E0382 — `match` memindahkan nilai

```rust,compile_fail,E0382
fn main() {
    let nama: Option<String> = Some(String::from("Aminah"));
    match nama {
        Some(n) => println!("Hai, {n}"),
        None => println!("Tiada nama"),
    }
    println!("{:?}", nama);
}
```

```text
error[E0382]: borrow of partially moved value: `nama`
 --> src/main.rs:7:22
  |
4 |         Some(n) => println!("Hai, {n}"),
  |              - value partially moved here
...
7 |     println!("{:?}", nama);
  |                      ^^^^ value borrowed here after partial move
  |
  = note: partial move occurs because value has type `String`, which does not implement the `Copy` trait
help: borrow this binding in the pattern to avoid moving the value
  |
4 |         Some(ref n) => println!("Hai, {n}"),
  |              +++
```

`match nama` (tanpa `&`) memindahkan `String` ke dalam `n`. Cadangan `ref n` betul, tetapi
cara yang lebih biasa ialah match pada pinjaman:

```rust
fn main() {
    let nama: Option<String> = Some(String::from("Aminah"));
    match &nama {
        Some(n) => println!("Hai, {n}"), // n: &String (match ergonomics)
        None => println!("Tiada nama"),
    }
    println!("{:?}", nama); // nama masih sah
}
```

## Ralat 6: edition 2024 — `ref` dalam pattern yang sudah meminjam

Tetapi jangan campurkan kedua-dua cara:

```rust,compile_fail
fn main() {
    let nama: Option<String> = Some(String::from("Aminah"));
    match &nama {
        Some(ref n) => println!("Hai, {n}"),
        None => println!("Tiada nama"),
    }
}
```

```text
error: cannot explicitly borrow within an implicitly-borrowing pattern
 --> src/main.rs:4:14
  |
4 |         Some(ref n) => println!("Hai, {n}"),
  |              ^^^ explicit `ref` binding modifier not allowed when implicitly borrowing
  |
  = note: for more information, see <https://doc.rust-lang.org/reference/patterns.html#binding-modes>
note: matching on a reference type with a non-reference pattern implicitly borrows the contents
 --> src/main.rs:4:9
  |
4 |         Some(ref n) => println!("Hai, {n}"),
  |         ^^^^^^^^^^^ this non-reference pattern matches on a reference type `&_`
help: remove the unnecessary binding modifier
  |
4 -         Some(ref n) => println!("Hai, {n}"),
4 +         Some(n) => println!("Hai, {n}"),
  |
```

**Prinsip (edition 2024):** match pada **nilai** → guna `ref` jika mahu pinjam (Ralat 5).
Match pada **reference** (`&x`) → binding sudah pinjaman; `ref`, `ref mut` dan `&` dalam
pattern itu kini ralat. Kod lama (edition 2021) yang menulis `Some(ref n)` pada `&x`
perlu dibuang `ref`-nya bila naik ke edition 2024. Ralat ini tiada kod `E`.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …guna `_ =>` pada enum anda sendiri | Varian baru yang ditambah kemudian diam-diam masuk ke `_` | Senaraikan semua varian; biar compiler mengingatkan anda |
| …letak `_` sebelum lengan spesifik | Amaran `unreachable_patterns`, dan logik salah (Ralat 4) | Spesifik dahulu, umum di hujung |
| …bergantung pada guard untuk melengkapkan `match` | E0004 (Ralat 2) | Julat, atau lengan terakhir tanpa guard |
| …`match x` pada `String`/`Vec` yang anda perlukan selepasnya | Nilai dipindahkan (Ralat 5) | `match &x` |
| …tulis `match` hanya untuk satu kes | Berfungsi, tetapi panjang | `if let` / `let else` / `matches!` |

---

# 🏗️ Makmal: Interpreter Ekspresi

> 🎯 **Objektif:** gunakan pattern bersarang, tuple pattern, guard dan `?` untuk menilai
> pokok ekspresi (`Box<Expr>` rekursif).

**Kod permulaan.** Ia compile, tetapi akan *panic* sehingga empat `todo!()` diganti.
(`{ .. }` dalam pattern bermaksud "abaikan field lain".)

```rust
use std::collections::HashMap;
use std::fmt;

// ─── AST (Abstract Syntax Tree) ───────────────────────────────

#[derive(Debug, Clone, PartialEq)]
enum Expr {
    Nombor(f64),
    Pemboleh(String),
    BinaryOp {
        op:    Op,
        kiri:  Box<Expr>,
        kanan: Box<Expr>,
    },
    UnaryOp {
        op:    UnaryOp,
        operan: Box<Expr>,
    },
    If {
        syarat:  Box<Expr>,
        jika_ya: Box<Expr>,
        jika_tidak: Box<Expr>,
    },
    Senarai(Vec<Expr>),
}

#[derive(Debug, Clone, PartialEq)]
enum Op { Tambah, Tolak, Kali, Bahagi, KuasaDua, Mod }

#[derive(Debug, Clone, PartialEq)]
enum UnaryOp { Negatif, Mutlak }

// ─── Nilai Runtime ────────────────────────────────────────────

#[derive(Debug, Clone, PartialEq)]
enum Nilai {
    Nombor(f64),
    Senarai(Vec<Nilai>),
}

impl fmt::Display for Nilai {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Nilai::Nombor(n) => {
                if n.fract() == 0.0 && n.abs() < 1e10 {
                    write!(f, "{}", *n as i64)
                } else {
                    write!(f, "{:.4}", n)
                }
            }
            Nilai::Senarai(v) => {
                write!(f, "[")?;
                for (i, x) in v.iter().enumerate() {
                    if i > 0 { write!(f, ", ")?; }
                    write!(f, "{}", x)?;
                }
                write!(f, "]")
            }
        }
    }
}

// ─── Error ────────────────────────────────────────────────────

#[derive(Debug)]
enum InterpError {
    BahagiBukanSifar,
    PembolehTidakDitemui(String),
    JenisTidakSokong,
}

impl fmt::Display for InterpError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            InterpError::BahagiBukanSifar         => write!(f, "Bahagi dengan sifar!"),
            InterpError::PembolehTidakDitemui(v)  => write!(f, "Pemboleh '{}' tidak wujud", v),
            InterpError::JenisTidakSokong         => write!(f, "Jenis tidak disokong"),
        }
    }
}

// ─── Interpreter ──────────────────────────────────────────────

struct Interpreter {
    persekitaran: HashMap<String, Nilai>,
}

impl Interpreter {
    fn baru() -> Self {
        Interpreter { persekitaran: HashMap::new() }
    }

    fn tetap(&mut self, nama: &str, nilai: Nilai) {
        self.persekitaran.insert(nama.to_string(), nilai);
    }

    fn nilaikan(&self, expr: &Expr) -> Result<Nilai, InterpError> {
        match expr {
            // Nilai literal — terus return
            Expr::Nombor(n) => Ok(Nilai::Nombor(*n)),

            // Pembolehubah — cari dalam persekitaran
            Expr::Pemboleh(nama) => {
                self.persekitaran
                    .get(nama)
                    .cloned()
                    .ok_or_else(|| InterpError::PembolehTidakDitemui(nama.clone()))
            }

            Expr::UnaryOp { .. } => todo!("Tugasan 1"),
            Expr::BinaryOp { .. } => todo!("Tugasan 2"),
            Expr::If { .. } => todo!("Tugasan 3"),
            Expr::Senarai(_) => todo!("Tugasan 4"),
        }
    }
}

// ─── Helper untuk bina Expr ───────────────────────────────────

fn num(n: f64) -> Expr { Expr::Nombor(n) }
fn var(s: &str) -> Expr { Expr::Pemboleh(s.into()) }
fn tambah(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Tambah, kiri: Box::new(a), kanan: Box::new(b) }
}
fn tolak(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Tolak, kiri: Box::new(a), kanan: Box::new(b) }
}
fn kali(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Kali, kiri: Box::new(a), kanan: Box::new(b) }
}
fn bahagi(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Bahagi, kiri: Box::new(a), kanan: Box::new(b) }
}
fn kuasa(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::KuasaDua, kiri: Box::new(a), kanan: Box::new(b) }
}
fn jika(s: Expr, y: Expr, t: Expr) -> Expr {
    Expr::If { syarat: Box::new(s), jika_ya: Box::new(y), jika_tidak: Box::new(t) }
}

// ─── Main ──────────────────────────────────────────────────────

fn main() {
    let mut interp = Interpreter::baru();

    // Tetapkan pembolehubah
    interp.tetap("x",   Nilai::Nombor(10.0));
    interp.tetap("y",   Nilai::Nombor(3.0));
    interp.tetap("pi",  Nilai::Nombor(std::f64::consts::PI));

    let ekspresi: Vec<(&str, Expr)> = vec![
        // 10 + 3
        ("x + y",        tambah(var("x"), var("y"))),
        // (10 + 3) * 2
        ("(x+y) * 2",    kali(tambah(var("x"), var("y")), num(2.0))),
        // 10^2 + 3^2
        ("x² + y²",      tambah(kuasa(var("x"), num(2.0)), kuasa(var("y"), num(2.0)))),
        // if x > 5 then x else y  (guna x - 5 sebagai syarat)
        ("if x>5: x, y", jika(tolak(var("x"), num(5.0)), var("x"), var("y"))),
        // 10 / 3
        ("x / y",        bahagi(var("x"), var("y"))),
        // bahagi dengan sifar
        ("x / 0",        bahagi(var("x"), num(0.0))),
        // pemboleh tidak wujud
        ("z",            var("z")),
        // senarai
        ("[1,2,3]+[4,5]", tambah(
            Expr::Senarai(vec![num(1.0), num(2.0), num(3.0)]),
            Expr::Senarai(vec![num(4.0), num(5.0)]),
        )),
    ];

    println!("{:-<45}", "");
    println!("{:<20} {}", "Ekspresi", "Hasil");
    println!("{:-<45}", "");

    for (label, expr) in &ekspresi {
        match interp.nilaikan(expr) {
            Ok(nilai)  => println!("{:<20} = {}", label, nilai),
            Err(e)     => println!("{:<20} ! {}", label, e),
        }
    }
    println!("{:-<45}", "");
}
```

**Tugasan:**

1. `UnaryOp`: nilaikan `operan` dengan `?`, kemudian `match (op, nilai)` untuk `Negatif`
   dan `Mutlak` pada `Nilai::Nombor`; jenis lain → `JenisTidakSokong`.
2. `BinaryOp`: `match (op, kiri?, kanan?)` dengan satu lengan bagi setiap operasi nombor.
   Bahagi dengan sifar mesti pulangkan `BahagiBukanSifar` — guna **guard**, dan pastikan
   lengan itu datang **sebelum** lengan bahagi biasa. `Tambah` dua `Senarai` → gabung.
3. `If`: syarat bukan sifar → `jika_ya`, sifar → `jika_tidak` (guard lagi).
4. `Senarai`: nilaikan setiap elemen; kumpul `Result<Vec<Nilai>, _>` dengan `collect()`.
5. **Soalan:** apa jadi jika lengan bahagi biasa diletak sebelum lengan "bahagi dengan
   sifar"? Adakah compiler memberi amaran?

**Tingkah laku dijangka** (output sebenar penyelesaian):

```text
---------------------------------------------
Ekspresi             Hasil
---------------------------------------------
x + y                = 13
(x+y) * 2            = 26
x² + y²              = 109
if x>5: x, y         = 10
x / y                = 3.3333
x / 0                ! Bahagi dengan sifar!
z                    ! Pemboleh 'z' tidak wujud
[1,2,3]+[4,5]        = [1, 2, 3, 4, 5]
---------------------------------------------
```

<details>
<summary>💡 Petunjuk</summary>

- `Expr::UnaryOp { op, operan } => match (op, self.nilaikan(operan)?) { … }`
- `(Op::Bahagi, Nilai::Nombor(_), Nilai::Nombor(b)) if b == 0.0 => Err(…)`
- `(Op::Tambah, Nilai::Senarai(mut a), Nilai::Senarai(b)) => { a.extend(b); Ok(Nilai::Senarai(a)) }`
- `elems.iter().map(|e| self.nilaikan(e)).collect::<Result<Vec<_>, _>>()?`
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::collections::HashMap;
use std::fmt;

// ─── AST (Abstract Syntax Tree) ───────────────────────────────

#[derive(Debug, Clone, PartialEq)]
enum Expr {
    Nombor(f64),
    Pemboleh(String),
    BinaryOp {
        op:    Op,
        kiri:  Box<Expr>,
        kanan: Box<Expr>,
    },
    UnaryOp {
        op:    UnaryOp,
        operan: Box<Expr>,
    },
    If {
        syarat:  Box<Expr>,
        jika_ya: Box<Expr>,
        jika_tidak: Box<Expr>,
    },
    Senarai(Vec<Expr>),
}

#[derive(Debug, Clone, PartialEq)]
enum Op { Tambah, Tolak, Kali, Bahagi, KuasaDua, Mod }

#[derive(Debug, Clone, PartialEq)]
enum UnaryOp { Negatif, Mutlak }

// ─── Nilai Runtime ────────────────────────────────────────────

#[derive(Debug, Clone, PartialEq)]
enum Nilai {
    Nombor(f64),
    Senarai(Vec<Nilai>),
}

impl fmt::Display for Nilai {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Nilai::Nombor(n) => {
                if n.fract() == 0.0 && n.abs() < 1e10 {
                    write!(f, "{}", *n as i64)
                } else {
                    write!(f, "{:.4}", n)
                }
            }
            Nilai::Senarai(v) => {
                write!(f, "[")?;
                for (i, x) in v.iter().enumerate() {
                    if i > 0 { write!(f, ", ")?; }
                    write!(f, "{}", x)?;
                }
                write!(f, "]")
            }
        }
    }
}

// ─── Error ────────────────────────────────────────────────────

#[derive(Debug)]
enum InterpError {
    BahagiBukanSifar,
    PembolehTidakDitemui(String),
    JenisTidakSokong,
}

impl fmt::Display for InterpError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            InterpError::BahagiBukanSifar         => write!(f, "Bahagi dengan sifar!"),
            InterpError::PembolehTidakDitemui(v)  => write!(f, "Pemboleh '{}' tidak wujud", v),
            InterpError::JenisTidakSokong         => write!(f, "Jenis tidak disokong"),
        }
    }
}

// ─── Interpreter ──────────────────────────────────────────────

struct Interpreter {
    persekitaran: HashMap<String, Nilai>,
}

impl Interpreter {
    fn baru() -> Self {
        Interpreter { persekitaran: HashMap::new() }
    }

    fn tetap(&mut self, nama: &str, nilai: Nilai) {
        self.persekitaran.insert(nama.to_string(), nilai);
    }

    fn nilaikan(&self, expr: &Expr) -> Result<Nilai, InterpError> {
        match expr {
            // Nilai literal — terus return
            Expr::Nombor(n) => Ok(Nilai::Nombor(*n)),

            // Pembolehubah — cari dalam persekitaran
            Expr::Pemboleh(nama) => {
                self.persekitaran
                    .get(nama)
                    .cloned()
                    .ok_or_else(|| InterpError::PembolehTidakDitemui(nama.clone()))
            }

            // Operasi unary
            Expr::UnaryOp { op, operan } => {
                match (op, self.nilaikan(operan)?) {
                    (UnaryOp::Negatif, Nilai::Nombor(n)) => Ok(Nilai::Nombor(-n)),
                    (UnaryOp::Mutlak,  Nilai::Nombor(n)) => Ok(Nilai::Nombor(n.abs())),
                    _                                     => Err(InterpError::JenisTidakSokong),
                }
            }

            // Operasi binary — nested pattern matching!
            Expr::BinaryOp { op, kiri, kanan } => {
                match (op, self.nilaikan(kiri)?, self.nilaikan(kanan)?) {
                    // Operasi nombor + nombor
                    (Op::Tambah,    Nilai::Nombor(a), Nilai::Nombor(b)) => Ok(Nilai::Nombor(a + b)),
                    (Op::Tolak,     Nilai::Nombor(a), Nilai::Nombor(b)) => Ok(Nilai::Nombor(a - b)),
                    (Op::Kali,      Nilai::Nombor(a), Nilai::Nombor(b)) => Ok(Nilai::Nombor(a * b)),
                    (Op::KuasaDua,  Nilai::Nombor(a), Nilai::Nombor(b)) => Ok(Nilai::Nombor(a.powf(b))),
                    (Op::Mod,       Nilai::Nombor(a), Nilai::Nombor(b)) => Ok(Nilai::Nombor(a % b)),

                    (Op::Bahagi, Nilai::Nombor(_), Nilai::Nombor(b)) if b == 0.0 => {
                        Err(InterpError::BahagiBukanSifar)
                    }
                    (Op::Bahagi,    Nilai::Nombor(a), Nilai::Nombor(b)) => Ok(Nilai::Nombor(a / b)),

                    // Gabung senarai
                    (Op::Tambah, Nilai::Senarai(mut a), Nilai::Senarai(b)) => {
                        a.extend(b);
                        Ok(Nilai::Senarai(a))
                    }

                    _ => Err(InterpError::JenisTidakSokong),
                }
            }

            // If expression
            Expr::If { syarat, jika_ya, jika_tidak } => {
                match self.nilaikan(syarat)? {
                    Nilai::Nombor(n) if n != 0.0 => self.nilaikan(jika_ya),
                    Nilai::Nombor(_)             => self.nilaikan(jika_tidak),
                    _                            => Err(InterpError::JenisTidakSokong),
                }
            }

            // Senarai — nilaikan setiap elemen
            Expr::Senarai(elems) => {
                let hasil: Result<Vec<Nilai>, _> = elems.iter()
                    .map(|e| self.nilaikan(e))
                    .collect();
                Ok(Nilai::Senarai(hasil?))
            }
        }
    }
}

// ─── Helper untuk bina Expr ───────────────────────────────────

fn num(n: f64) -> Expr { Expr::Nombor(n) }
fn var(s: &str) -> Expr { Expr::Pemboleh(s.into()) }
fn tambah(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Tambah, kiri: Box::new(a), kanan: Box::new(b) }
}
fn tolak(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Tolak, kiri: Box::new(a), kanan: Box::new(b) }
}
fn kali(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Kali, kiri: Box::new(a), kanan: Box::new(b) }
}
fn bahagi(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::Bahagi, kiri: Box::new(a), kanan: Box::new(b) }
}
fn kuasa(a: Expr, b: Expr) -> Expr {
    Expr::BinaryOp { op: Op::KuasaDua, kiri: Box::new(a), kanan: Box::new(b) }
}
fn jika(s: Expr, y: Expr, t: Expr) -> Expr {
    Expr::If { syarat: Box::new(s), jika_ya: Box::new(y), jika_tidak: Box::new(t) }
}

// ─── Main ──────────────────────────────────────────────────────

fn main() {
    let mut interp = Interpreter::baru();

    // Tetapkan pembolehubah
    interp.tetap("x",   Nilai::Nombor(10.0));
    interp.tetap("y",   Nilai::Nombor(3.0));
    interp.tetap("pi",  Nilai::Nombor(std::f64::consts::PI));

    let ekspresi: Vec<(&str, Expr)> = vec![
        // 10 + 3
        ("x + y",        tambah(var("x"), var("y"))),
        // (10 + 3) * 2
        ("(x+y) * 2",    kali(tambah(var("x"), var("y")), num(2.0))),
        // 10^2 + 3^2
        ("x² + y²",      tambah(kuasa(var("x"), num(2.0)), kuasa(var("y"), num(2.0)))),
        // if x > 5 then x else y  (guna x - 5 sebagai syarat)
        ("if x>5: x, y", jika(tolak(var("x"), num(5.0)), var("x"), var("y"))),
        // 10 / 3
        ("x / y",        bahagi(var("x"), var("y"))),
        // bahagi dengan sifar
        ("x / 0",        bahagi(var("x"), num(0.0))),
        // pemboleh tidak wujud
        ("z",            var("z")),
        // senarai
        ("[1,2,3]+[4,5]", tambah(
            Expr::Senarai(vec![num(1.0), num(2.0), num(3.0)]),
            Expr::Senarai(vec![num(4.0), num(5.0)]),
        )),
    ];

    println!("{:-<45}", "");
    println!("{:<20} {}", "Ekspresi", "Hasil");
    println!("{:-<45}", "");

    for (label, expr) in &ekspresi {
        match interp.nilaikan(expr) {
            Ok(nilai)  => println!("{:<20} = {}", label, nilai),
            Err(e)     => println!("{:<20} ! {}", label, e),
        }
    }
    println!("{:-<45}", "");
}
```

**Soalan 5:** lengan `(Op::Bahagi, Nombor(a), Nombor(b))` tanpa guard sepadan dengan
semua kes bahagi, jadi lengan sifar tidak pernah dicapai dan `x / 0` pulangkan `inf`.
Compiler **memberi amaran**: guard tidak menyelamatkan lengan yang pattern-nya sudah
diliputi sepenuhnya oleh lengan sebelumnya. Output sebenar (contoh kecil yang sama
bentuk, rustc 1.100.1):

```text
warning: unreachable pattern
 --> src/main.rs:5:9
  |
4 |         (Op::Bahagi, a, b) => Ok(a / b),
  |         ------------------ matches all the relevant values
5 |         (Op::Bahagi, _, b) if b == 0.0 => Err("bahagi dengan sifar".into()),
  |         ^^^^^^^^^^^^^^^^^^ no value can reach this
```

Sebaliknya, lengan *ber-guard* yang datang **dahulu** tidak pernah menyebabkan amaran untuk
lengan selepasnya, kerana compiler tidak tahu sama ada guard itu benar.
</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Apa yang compiler semak pada `match` yang **tiada** lengan `_`?

- A) Tiada apa  B) Setiap nilai mungkin dipadankan (exhaustiveness)  C) Guard sentiasa benar  D) Susunan lengan ikut abjad

<details><summary>Jawapan</summary>

**B.** Guard tidak dinilai; susunan lengan ditentukan oleh anda.
</details>

**2. Pilihan berganda.** `x @ 1..=9` bermaksud:

- A) `x` mestilah 1 atau 9  B) Padankan 1 hingga 9, dan ikat nilainya kepada `x`  C) Bandingkan alamat `x`  D) Sintaks salah

<details><summary>Jawapan</summary>

**B.** `@` mengikat nilai sambil menguji pattern di sebelah kanannya.
</details>

**3. Pilihan berganda.** Dalam edition 2024, `match &opt { Some(ref s) => … }`:

- A) OK  B) Ralat: `ref` tidak dibenarkan bila pattern sudah meminjam secara implisit  C) Amaran sahaja  D) Memindahkan `s`

<details><summary>Jawapan</summary>

**B.** Lihat [Ralat 6](#ralat-6-edition-2024--ref-dalam-pattern-yang-sudah-meminjam).
</details>

**4. Ramal output.**

```rust
fn huraikan(n: i32) -> String {
    match n {
        0 => "sifar".to_string(),
        x @ 1..=9 => format!("satu digit ({x})"),
        x if x % 2 == 0 => format!("genap ({x})"),
        x @ (11 | 13 | 17) => format!("perdana kecil ({x})"),
        _ => "lain-lain".to_string(),
    }
}

fn main() {
    for n in [0, 7, 12, 13, 15, -4] {
        println!("{n}: {}", huraikan(n));
    }
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
0: sifar
7: satu digit (7)
12: genap (12)
13: perdana kecil (13)
15: lain-lain
-4: genap (-4)
```

Lengan diuji mengikut susunan. `-4` tidak sepadan dengan `0` atau `1..=9`, tetapi guard
`x % 2 == 0` benar (`-4 % 2 == 0`), jadi ia "genap". `13` gagal guard genap, kemudian
sepadan dengan or-pattern `11 | 13 | 17`.
</details>

**5. Cari bug.** Lihat [Ralat 4](#ralat-4-amaran--lengan-tidak-boleh-dicapai-dan-bug-sebenar):
kod compile, tetapi `gred(90)` pulangkan `'B'`. Betulkan susunannya.

<details><summary>Jawapan</summary>

```rust
fn gred(markah: u32) -> char {
    match markah {
        80..=100 => 'A',
        0..=49 => 'E',
        _ => 'B',
    }
}

fn main() {
    println!("{}", gred(90)); // A
}
```
</details>

**6. Terangkan ralat compiler.** Kenapa `let Some(n) = input;` ditolak (E0005), tetapi
`let (a, b) = (1, 2);` diterima?

<details><summary>Jawapan</summary>

`let` memerlukan pattern **irrefutable** — pattern yang pasti sepadan. Tuple `(a, b)`
sentiasa sepadan dengan tuple dua elemen. `Some(n)` mungkin gagal (nilai mungkin `None`).
Untuk pattern refutable, guna `if let`, `let else` atau `match`.
</details>

**7. Senario.** Enum `Status` pesanan anda digunakan dalam 30 `match` di seluruh kod.
Pasukan mahu menambah `Dikembalikan`. Bagaimana anda pastikan tiada `match` terlepas?

<details><summary>Jawapan</summary>

Jangan guna `_` dalam `match` pada `Status`. Selepas menambah varian, `cargo check`
memberi E0004 di setiap tempat yang belum dikemas kini (Ralat 1). Untuk enum awam dalam
library yang *mahu* membenarkan varian baru tanpa memecahkan pengguna, gunakan
`#[non_exhaustive]` — pengguna luar kemudian diwajibkan menulis `_`.
</details>

---

# 📌 Intipati

- `match` mesti exhaustive; compiler membuktikannya. Guard tidak dikira.
- Lengan diuji mengikut susunan: spesifik dahulu, umum di hujung. Amaran
  `unreachable_patterns` selalunya bug.
- `x @ pattern` mengikat sambil menguji; `A | B` = or-pattern; `..=`, `..` = julat.
- `match x` memindahkan; `match &x` meminjam. Dalam edition 2024, jangan tulis `ref` pada
  pattern yang sudah meminjam secara implisit.
- Elakkan `_` pada enum anda sendiri supaya varian baru dikesan oleh compiler.
- Satu kes sahaja? `if let`, `let else` atau `matches!`.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [if let, while let, let else](if_let.md) | Bentuk ringkas `match` untuk satu kes, dan if-let chain |
| [Destructuring](destructuring.md) | Memecah struct, enum, tuple, array dan slice; pattern dalam parameter |
| [Struct & Enum](struct_enum.md) | Enum yang dipadankan |
| [Option & Result](option_result.md) | `match` pada `Option`/`Result` |
| [Ownership](ownership.md) | Kenapa `match x` memindahkan dan `match &x` meminjam |

---

# 📋 Rujukan Pantas — Pattern Matching Cheat Sheet

## Semua Pattern

```rust,ignore
// Literal
match x { 1 => .., "hello" => .., true => .. }

// Range
match x { 1..=5 => .., 'a'..='z' => .. }

// Wildcard
match x { _ => .. }       // tangkap semua, ignore nilai
match x { _x => .. }      // tangkap semua DAN bind (nilai dipindah/dipegang)
match x { _ => .. }       // tangkap semua TANPA bind: `let _ = guard;` drop serta-merta,
                          // `let _g = guard;` kekal hidup hingga hujung skop

// Variable binding
match x { n => println!("{}", n) }

// Tuple
match (a, b) { (1, 2) => .., (x, y) => .. }

// Struct
match p { Point { x, y } => .., Point { x: 0, .. } => .. }

// Enum
match e { Some(x) => .., None => .. }
match e { Ok(v) => .., Err(e) => .. }

// OR pattern
match x { 1 | 2 | 3 => .., 'a' | 'b' => .. }

// Guard
match x { n if n > 0 => .., _ => .. }

// @ binding
match x { n @ 1..=5 => println!("{}", n) }

// Slice
match s { [] => .., [x] => .., [x, ..] => .., [x, .., z] => .., [a, rest @ ..] => .. }

// Reference
match &x { &n => .. }     // hanya jika jenis x ialah Copy; jika tidak → E0507
match x  { ref n => .. }  // bind by reference tanpa move
```

## Shorthand Patterns

```rust,ignore
// if let
if let Some(x) = opt { .. }
if let Ok(v) = res { .. }
if let Enum::Variant(data) = val { .. }

// if let chain (Rust 1.88+, edition 2024 sahaja)
if let Some(x) = opt && x > 5 { .. }

// while let
while let Some(x) = iter.next() { .. }
while let Ok(msg) = rx.recv() { .. }

// let else
let Some(x) = opt else { return; };
let Ok(v) = parse() else { return Err(...); };

// matches! macro
matches!(val, Some(x) if x > 0)
matches!(val, Ok(_) | Err(_))
```

## Peraturan Pattern

```
Irrefutable  → sentiasa match → boleh guna dalam let, param fungsi/closure, for
Refutable    → mungkin tidak match → mesti dalam if let, while let, let … else, match

Exhaustive   → compiler check semua kes dalam match
Guards       → tidak dikira untuk exhaustiveness
Wildcard _   → irrefutable, catch-all
```

---

## 🏆 Cabaran Akhir

Cuba bina salah satu:

1. **JSON Parser Mini** — parse string JSON ringkas guna pattern matching pada chars
2. **Calculator dengan Precedence** — eval `3 + 4 * 2` guna AST + pattern matching
3. **State Machine** — traffic light dengan enum + match exhaustive
4. **Command Parser** — parse arahan CLI `add item`, `remove 3`, `list all`
5. **Type Checker Mini** — semak type ekspresi sebelum evaluate

---

*Advanced Match in Rust — dari `match` asas hingga nested patterns dan interpreter penuh. Selamat belajar!* 🦀
