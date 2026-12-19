# 🧬 Generics — Tulis Sekali, Guna untuk Banyak Jenis

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±1.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Struct & Enum](struct_enum.md)
>
> 🎯 **Anda akan boleh:**
> - tulis fungsi, struct dan enum generic
> - guna trait bound dan `where`
> - baca mesej error generic
>
> ➡️ **Seterusnya:** [Trait System](trait_system.md) · 🔗 **Berkaitan:** [Trait System](trait_system.md), [Syntax Tradeoffs](syntax_tradeoffs.md)
<!-- meta:end -->

> Bab pemula sebelum [Trait System](trait_system.md) dan [Advanced Traits](advanced_traits.md).
> Kalau `<T>`, `T: Display` atau `impl Trait` buat anda pening — mula di sini.
> Prasyarat: [Struct & Enum](struct_enum.md) Bab 1, tahu apa itu trait secara ringkas ([Head First](head-first.md) Bab 8).

---

## Peta Pembelajaran

```
Bab 1 → Masalah: kod berulang untuk setiap jenis
Bab 2 → Fungsi generic <T>
Bab 3 → Trait bound: T mesti "boleh buat sesuatu"
Bab 4 → Struct & enum generic (Option<T>, Vec<T> pun generic!)
Bab 5 → impl Trait — cara ringkas
Bab 6 → Membaca mesej error generic
```

---

# BAB 1: Masalah — Kod Berulang 🔁

PHP tidak kisah jenis, jadi satu fungsi boleh terima apa sahaja:

```php
function terbesar(array $senarai) { return max($senarai); }
terbesar([1, 5, 3]);        // int
terbesar([1.5, 0.2]);       // float
```

Rust perlu tahu jenis. Tanpa generics, anda terpaksa tulis berulang kali:

```rust
fn terbesar_i32(senarai: &[i32]) -> i32 {
    let mut besar = senarai[0];
    for &x in senarai {
        if x > besar { besar = x; }
    }
    besar
}

fn terbesar_f64(senarai: &[f64]) -> f64 {
    let mut besar = senarai[0];
    for &x in senarai {
        if x > besar { besar = x; }
    }
    besar
}

fn main() {
    println!("{}", terbesar_i32(&[1, 5, 3]));
    println!("{}", terbesar_f64(&[1.5, 0.2]));
}
```

Dua fungsi, logik **sama**. Generics selesaikan masalah ini.

---

# BAB 2: Fungsi Generic `<T>` 📐

```rust
// T = "sebarang jenis" (nama boleh apa sahaja; T ialah konvensyen)
fn pertama<T>(senarai: &[T]) -> &T {
    &senarai[0]
}

fn main() {
    println!("{}", pertama(&[10, 20, 30]));          // 10   (T = i32)
    println!("{}", pertama(&["a", "b"]));            // a    (T = &str)
    println!("{}", pertama(&[1.5, 2.5]));            // 1.5  (T = f64)
}
```

```
Baca tandatangan:

  fn pertama<T>(senarai: &[T]) -> &T
            ─┬─          ─┬──    ─┬─
             │            │       └── pulangkan pinjaman satu T
             │            └── terima pinjaman senarai T
             └── "fungsi ini ada parameter jenis bernama T"
```

> 📝 **Penting:** Generics Rust **tiada kos runtime**. Compiler buat salinan khusus untuk setiap jenis yang digunakan (`pertama::<i32>`, `pertama::<&str>`, ...). Proses ini dipanggil *monomorphization*.

---

# BAB 3: Trait Bound — "T Mesti Boleh..." 🔗

Cuba buat `terbesar` generic:

```rust,ignore
fn terbesar<T>(senarai: &[T]) -> &T {
    let mut besar = &senarai[0];
    for x in senarai {
        if x > besar { besar = x; } // ❌ error
    }
    besar
}
```

```text
error[E0369]: binary operation `>` cannot be applied to type `&T`
help: consider restricting type parameter `T` with trait `PartialOrd`
  |
1 | fn terbesar<T: std::cmp::PartialOrd>(senarai: &[T]) -> &T {
```

Compiler betul: bukan semua jenis boleh dibandingkan dengan `>`. Kita perlu **janji** bahawa `T` boleh dibanding — itulah *trait bound*:

```rust
fn terbesar<T: PartialOrd>(senarai: &[T]) -> &T {
    let mut besar = &senarai[0];
    for x in senarai {
        if x > besar { besar = x; }
    }
    besar
}

fn main() {
    println!("{}", terbesar(&[1, 5, 3]));          // 5
    println!("{}", terbesar(&[1.5, 0.2]));         // 1.5
    println!("{}", terbesar(&["epal", "zaitun"])); // zaitun
}
```

## Trait Bound yang Selalu Digunakan

| Bound | Maksud | Membolehkan |
|---|---|---|
| `T: Display` | Boleh dicetak untuk pengguna | `println!("{}", x)` |
| `T: Debug` | Boleh dicetak untuk debug | `println!("{:?}", x)` |
| `T: Clone` | Boleh disalin secara eksplisit | `x.clone()` |
| `T: Copy` | Disalin secara automatik (nombor, bool, char) | `let y = x;` tanpa move |
| `T: PartialEq` | Boleh banding sama | `x == y` |
| `T: PartialOrd` | Boleh banding besar/kecil | `x > y` |
| `T: Default` | Ada nilai lalai | `T::default()` |

## Beberapa Bound & `where`

```rust
use std::fmt::{Debug, Display};

// Gabung bound dengan +
fn lapor<T: Display + PartialOrd>(a: T, b: T) {
    if a > b { println!("{} lebih besar", a); }
    else     { println!("{} lebih besar", b); }
}

// Bila bound panjang, guna `where` — lebih mudah dibaca
fn banding<T, U>(t: T, u: U) -> String
where
    T: Display + Clone,
    U: Debug,
{
    format!("{} / {:?}", t, u)
}

fn main() {
    lapor(3, 7);
    println!("{}", banding("Ali", vec![1, 2]));
}
```

---

## 🧠 Brain Teaser #1

Kenapa `cetak_dua(vec![1, 2])` gagal?

```rust,ignore
use std::fmt::Display;

fn cetak_dua<T: Display>(x: T) {
    println!("{} {}", x, x);
}

fn main() {
    cetak_dua(5);           // ✔
    cetak_dua("hai");       // ✔
    cetak_dua(vec![1, 2]);  // ❌ ?
}
```

<details>
<summary>👀 Jawapan</summary>

`Vec<i32>` **tidak** melaksanakan `Display` (Rust tak tahu cara "cantik" untuk papar senarai kepada pengguna). Ia hanya ada `Debug`. Error:

```text
error[E0277]: `Vec<{integer}>` doesn't implement `std::fmt::Display`
```

Betulkan dengan tukar bound ke `T: Debug` dan guna `{:?}`.
</details>

---

# BAB 4: Struct & Enum Generic 📦

Anda **sudah** guna generics setiap hari:

```
Vec<T>          → senarai T          Vec<i32>, Vec<String>
Option<T>       → ada T atau tiada   Option<User>
Result<T, E>    → berjaya T atau ralat E
HashMap<K, V>   → kunci K, nilai V
```

Tulis sendiri:

```rust
// Struct generic
#[derive(Debug)]
struct Kotak<T> {
    isi: T,
}

impl<T> Kotak<T> {
    fn baru(isi: T) -> Self {
        Kotak { isi }
    }
    fn ambil(self) -> T {
        self.isi
    }
}

// Method yang hanya wujud bila T memenuhi syarat
impl<T: std::fmt::Display> Kotak<T> {
    fn papar(&self) {
        println!("📦 [{}]", self.isi);
    }
}

// Dua parameter jenis
#[derive(Debug)]
struct Pasangan<K, V> {
    kunci: K,
    nilai: V,
}

// Enum generic — beginilah Option ditakrifkan dalam std!
#[derive(Debug)]
enum Mungkin<T> {
    Ada(T),
    Tiada,
}

fn main() {
    let a = Kotak::baru(42);
    let b = Kotak::baru("teks");
    a.papar();
    b.papar();
    let nombor: i32 = a.ambil();
    println!("{}", nombor);

    let p = Pasangan { kunci: "umur", nilai: 30 };
    println!("{:?}", p);

    let m: Mungkin<f64> = Mungkin::Ada(3.14);
    let t: Mungkin<f64> = Mungkin::Tiada;
    println!("{:?} {:?}", m, t);
}
```

> 📝 `impl<T> Kotak<T>` dibaca: *"untuk setiap jenis T, berikut method untuk Kotak<T>"*. `<T>` selepas `impl` mengisytiharkan T; `<T>` selepas `Kotak` menggunakannya.

---

# BAB 5: `impl Trait` — Cara Ringkas ✂️

Untuk kes mudah, `impl Trait` lebih senang dibaca daripada `<T: Trait>`:

```rust
use std::fmt::Display;

// Dua tandatangan ini SAMA maksud:
fn cetak_a<T: Display>(x: T) { println!("{}", x); }
fn cetak_b(x: impl Display)   { println!("{}", x); }

// impl Trait sebagai JENIS PULANGAN — "saya pulangkan sesuatu yang boleh iterate i32"
fn genap_sahaja(had: i32) -> impl Iterator<Item = i32> {
    (0..had).filter(|n| n % 2 == 0)
}

fn main() {
    cetak_a(1);
    cetak_b("dua");
    let v: Vec<i32> = genap_sahaja(10).collect();
    println!("{:?}", v); // [0, 2, 4, 6, 8]
}
```

| Gunakan | Bila |
|---|---|
| `x: impl Trait` | Parameter mudah, satu bound |
| `<T: Trait>` | Perlu sebut `T` lebih sekali (contoh: dua parameter jenis SAMA) |
| `where` | Bound panjang atau banyak |
| `-> impl Trait` | Pulangkan iterator/closure tanpa tulis jenis panjang |
| `Box<dyn Trait>` | Senarai campuran jenis berbeza — lihat [Trait System](trait_system.md) Bab 5 |

---

# BAB 6: Membaca Mesej Error Generic 🔎

Error generic nampak menakutkan, tapi coraknya hampir sentiasa sama: **"jenis X tiada trait Y"**.

```text
error[E0277]: the trait bound `Pekerja: Clone` is not satisfied
              ─────────────────────────────────
              jenis `Pekerja` tak laksana trait `Clone`
help: consider annotating `Pekerja` with `#[derive(Clone)]`
```

Langkah:

1. Cari **jenis** dan **trait** dalam mesej (`Pekerja`, `Clone`).
2. Tanya: perlukah jenis ini ada trait itu? Biasanya ya → tambah `#[derive(...)]` (lihat [Derive Guide](derive_guide.md)).
3. Kalau jenis itu bukan milik anda (contoh `Vec`), tukar bound atau cara guna (contoh `Display` → `Debug`).
4. Masih keliru? `rustc --explain E0277` — lihat [Debugging Guide](debugging_guide.md).

---

## 📋 Rujukan Pantas

```
fn f<T>(x: T)                       generic biasa
fn f<T: Display>(x: T)              dengan bound
fn f<T: A + B>(x: T)                beberapa bound
fn f<T>(x: T) where T: A + B        bound dalam where
fn f(x: impl Display)               ringkas
fn f() -> impl Iterator<Item = u8>  pulangkan "sesuatu yang..."
struct S<T> { x: T }                struct generic
impl<T> S<T> { .. }                 method untuk semua T
impl<T: Display> S<T> { .. }        method bersyarat
f::<i32>(..)                        "turbofish" — nyatakan T secara eksplisit
```

## 🏆 Cabaran

1. Tulis `fn terkecil<T: PartialOrd + Copy>(senarai: &[T]) -> Option<T>` yang pulangkan `None` untuk senarai kosong.
2. Tulis `struct Timbunan<T> { item: Vec<T> }` dengan method `tolak`, `ambil` (`Option<T>`), dan `kosong`.
3. Kenapa `fn sama<T>(a: T, b: impl Display)` dan `fn sama<T: Display>(a: T, b: T)` berbeza bila dipanggil `sama(1, "x")`?

**Seterusnya:** [Trait System](trait_system.md) · [Tooling](tooling.md)
