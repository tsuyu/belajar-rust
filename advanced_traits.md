# 🎭 Advanced Traits: Operator, Supertrait & Nama yang Bertembung

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - beri `+`, `*`, `+=` dan `sum()` kepada jenis sendiri, dengan `Output` dan jenis kanan yang berbeza
> - guna jenis supaya operasi yang salah tidak compile
> - tentukan bila operator meminjam dan bila ia memakan
> - tulis `Index` dengan enum sebagai kunci
> - guna `PartialOrd` untuk nilai yang tidak semuanya boleh dibandingkan
> - guna supertrait, *upcasting* dan `Any`
> - pilih method yang betul apabila dua nama bertembung
> - baca dan betulkan 5 ralat operator dan supertrait
>
> ➡️ **Seterusnya:** [Orphan Rule](orphan_rule.md) · 🔗 **Berkaitan:** [Trait System](trait_system.md), [Design Patterns](design_patterns.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi operator (`std::ops`), `Index`, susunan separa (`PartialOrd`), supertrait, *upcasting*, dan nama method yang bertembung.
> Asas trait, `dyn`, blanket impl, GAT → [Trait System](trait_system.md). `#[derive]`, `Ord` dan `Hash` manual → [Derive](derive_guide.md). `From`/`TryFrom` → [Type Conversions](type_conversions.md). `Deref` → [Smart Pointers](smart_pointers.md#implement-deref).
>
> Output daripada rustc 1.100.1, edition 2024, Windows 11 64-bit. Program yang lengkap juga dijalankan pada Ubuntu.

---

## 🎬 Senario: Semua Orang Kerja Lebih Masa

Sistem kehadiran mengira kerja lebih masa: apa-apa yang melebihi 8 jam. Pada hujung bulan, semua kakitangan layak dibayar lebih masa, termasuk yang balik awal.

```rust
/// Minit sejak tengah malam.
struct Rekod {
    nama: &'static str,
    masuk: i64,
    keluar: i64,
}

fn lebih_masa(r: &Rekod) -> i64 {
    let kerja = r.keluar - r.masuk;
    if kerja > 8 { kerja - 8 } else { 0 }
}

fn main() {
    let rekod = [
        Rekod { nama: "Aina", masuk: 8 * 60, keluar: 16 * 60 + 30 }, // 8j 30m
        Rekod { nama: "Badrul", masuk: 8 * 60, keluar: 13 * 60 },    // balik awal
    ];
    for r in &rekod {
        println!("{}: lebih masa {}", r.nama, lebih_masa(r));
    }
}
```

```text
Aina: lebih masa 502
Badrul: lebih masa 292
```

`kerja` ialah **minit**. `8` ialah **jam**. Kedua-duanya `i64`, jadi pengkompil tidak nampak apa-apa yang pelik. Ia juga akan menerima `r.keluar + r.masuk`: waktu tambah waktu, yang tidak bermakna langsung.

Nombor tidak tahu apa yang diwakilinya. Jenis tahu:

```rust,compile_fail,E0308
use std::ops::Sub;

#[derive(Clone, Copy)]
struct Masa(i64); // satu titik pada jam

#[derive(PartialEq, PartialOrd)]
struct Tempoh(i64); // jarak antara dua titik

impl Sub for Masa {
    type Output = Tempoh;
    fn sub(self, lain: Masa) -> Tempoh {
        Tempoh(self.0 - lain.0)
    }
}

fn main() {
    let (masuk, keluar) = (Masa(480), Masa(990));
    println!("{}", keluar - masuk > 8);
}
```

```text
error[E0308]: mismatched types
  --> src\main.rs:18:37
   |
18 |     println!("{}", keluar - masuk > 8);
   |                    --------------   ^ expected `Tempoh`, found integer
   |                    |
   |                    expected because this is `Tempoh`
   |
help: try wrapping the expression in `Tempoh`
   |
18 |     println!("{}", keluar - masuk > Tempoh(8));
   |                                     +++++++ +
```

"8 apa?" tanya pengkompil. Itulah kegunaan sebenar *operator overloading*: bukan supaya kod kelihatan pandai, tetapi supaya operasi yang salah **tidak compile**.

> 🐘 **Dari PHP:** PHP tidak membenarkan anda mentakrifkan `+` untuk class sendiri. `DateTime` mempunyai method `diff()` dan `add()`. Rust membenarkannya, melalui trait biasa.

## 🤔 Fikir Dulu

1. Anda menulis `impl Add for Tempoh`. Adakah `jumlah += t` berfungsi?
2. Satu struct mempunyai method `kira` sendiri, dan satu trait juga memberinya `kira`. Yang mana berjalan apabila anda menulis `x.kira()`?
3. `p < q` ialah `false`. Adakah `p >= q` mesti `true`?

<details>
<summary>💡 Jawapan</summary>

1. Tidak. `+=` ialah trait lain. [Ralat 1](#ralat-1-e0368---tidak-datang-bersama-).
2. **Biasanya** yang sendiri. Bukan sentiasa. [Bab 6](#bab-6-nama-yang-sama-).
3. Tidak. [Bab 4](#bab-4-susunan-separa-).
</details>

## 🗺️ Visual: Aljabar Masa

```text
        Masa ──────── Tempoh ────────► Masa
       08:00           8j 30m          16:30

   Masa   − Masa    = Tempoh       ✅
   Masa   + Tempoh  = Masa         ✅
   Tempoh + Tempoh  = Tempoh       ✅
   Tempoh × 5       = Tempoh       ✅
   Tempoh × Kadar   = Sen          ✅  (makmal)

   Masa   + Masa    = ???          ❌  tidak ditulis, jadi tidak compile
   Tempoh > 8       = ???          ❌
```

Setiap ✅ ialah satu `impl`. Setiap ❌ ialah satu `impl` yang **sengaja tidak ditulis**.

## 🔌 Analogi: Plag dan Soket

| Elektrik | Rust |
|---|---|
| Bentuk soket | trait: `Add`, `Index`, `PartialOrd` |
| Plag yang sepadan | `impl Add<Tempoh> for Masa` |
| Plag yang tidak muat | `Masa + Masa` |
| "Hanya untuk alat yang sudah berbumi" | supertrait: `trait Syif: Display` |
| Dua suis berlabel "Lampu" | dua trait dengan method yang sama nama |

Soket yang menerima apa-apa sahaja bukanlah lebih baik. Ia lebih berbahaya.

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana memberi `+`, `*` dan `sum()` kepada jenis sendiri? |
| 2 | Adakah `a + b` memakan `a`? |
| 3 | Bagaimana `jadual[Hari::Isnin]` berfungsi? |
| 4 | Bagaimana jika dua nilai tidak boleh dibandingkan? |
| 5 | Bagaimana satu trait bergantung pada trait lain? |
| 6 | Method yang mana berjalan apabila namanya sama? |
| 7 | Trait `std` yang mana patut saya tulis? |

---

# BAB 1: Operator Overloading ➕

`a + b` ialah cara lain menulis `Add::add(a, b)`. Untuk memberi `+` kepada jenis anda, tulis trait itu:

```rust
use std::iter::Sum;
use std::ops::{Add, AddAssign, Mul, Neg, Sub};

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Masa(i64);

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Default)]
struct Tempoh(i64);

impl Tempoh {
    const fn jam(j: i64) -> Tempoh {
        Tempoh(j * 60)
    }
}

impl Sub for Masa {
    type Output = Tempoh; // hasilnya jenis LAIN
    fn sub(self, lain: Masa) -> Tempoh {
        Tempoh(self.0 - lain.0)
    }
}

impl Add<Tempoh> for Masa { // sebelah kanan jenis LAIN
    type Output = Masa;
    fn add(self, t: Tempoh) -> Masa {
        Masa(self.0 + t.0)
    }
}

impl Add for Tempoh {
    type Output = Tempoh;
    fn add(self, lain: Tempoh) -> Tempoh {
        Tempoh(self.0 + lain.0)
    }
}

impl Neg for Tempoh {
    type Output = Tempoh;
    fn neg(self) -> Tempoh {
        Tempoh(-self.0)
    }
}

impl AddAssign for Tempoh {
    fn add_assign(&mut self, lain: Tempoh) {
        *self = *self + lain; // guna `+` yang sudah ada
    }
}

impl Mul<i64> for Tempoh {
    type Output = Tempoh;
    fn mul(self, n: i64) -> Tempoh {
        Tempoh(self.0 * n)
    }
}

impl Mul<Tempoh> for i64 { // arah sebaliknya: satu impl lagi
    type Output = Tempoh;
    fn mul(self, t: Tempoh) -> Tempoh {
        t * self
    }
}

impl Sum for Tempoh {
    fn sum<I: Iterator<Item = Tempoh>>(iter: I) -> Tempoh {
        iter.fold(Tempoh::default(), |a, b| a + b)
    }
}

impl<'a> Sum<&'a Tempoh> for Tempoh {
    fn sum<I: Iterator<Item = &'a Tempoh>>(iter: I) -> Tempoh {
        iter.copied().sum()
    }
}

fn main() {
    let (masuk, keluar) = (Masa(480), Masa(990));
    let kerja = keluar - masuk;
    println!("kerja {kerja:?}, lebih 8 jam? {}", kerja > Tempoh::jam(8));
    println!("rehat tamat {:?}", masuk + Tempoh::jam(5));

    let mut minggu = 5 * kerja;
    minggu += -Tempoh(30);
    println!("minggu {minggu:?}");

    let hari = [kerja, Tempoh(300), Tempoh::jam(9)];
    let pinjam: Tempoh = hari.iter().sum();
    let milik: Tempoh = hari.into_iter().sum();
    println!("{pinjam:?} {milik:?}");
}
```

```text
kerja Tempoh(510), lebih 8 jam? true
rehat tamat Masa(780)
minggu Tempoh(2520)
Tempoh(1350) Tempoh(1350)
```

Tiga perkara yang boleh dipilih dalam setiap operator:

| Bahagian | Contoh | Maksud |
|---|---|---|
| `impl … for X` | `for Masa` | jenis di **kiri** |
| `Add<Y>` | `Add<Tempoh>` | jenis di **kanan** (lalai: sama dengan kiri) |
| `type Output` | `Tempoh` | jenis hasil |

Kos semasa berjalan tiada: `Masa` dan `Tempoh` masing-masing 8 bait, sama seperti `i64` di dalamnya.

Perhatikan **dua** `Sum`. Dengan satu sahaja, `hari.iter().sum()` atau `hari.into_iter().sum()` akan gagal compile.

## Semua Operator

| Operator | Trait | Tulis apabila |
|---|---|---|
| `a + b`, `a - b` | `Add`, `Sub` | ada makna "tambah" yang tidak perlu diterangkan |
| `a * b`, `a / b`, `a % b` | `Mul`, `Div`, `Rem` | kuantiti, kadar, skala |
| `-a`, `!a` | `Neg`, `Not` | ada lawan yang jelas |
| `a += b`, `a *= b` | `AddAssign`, `MulAssign` | anda sudah menulis `Add`, `Mul` |
| `a \| b`, `a & b`, `a ^ b` | `BitOr`, `BitAnd`, `BitXor` | set dan bendera |
| `a[i]` | `Index`, `IndexMut` | [Bab 3](#bab-3-index-dengan-kunci-sendiri-) |
| `a == b`, `a < b` | `PartialEq`, `PartialOrd` | selalunya `derive`; [Bab 4](#bab-4-susunan-separa-) |
| `*a` | `Deref` | [penunjuk sahaja](smart_pointers.md#implement-deref) |

`&&`, `||` dan `=` tidak boleh ditulis semula. Keutamaan juga tidak berubah: `a + b * c` sentiasa mendarab dahulu.

## Bila Jangan

Pembaca tidak akan membuka definisi `+`. Mereka menganggap ia murah, tidak gagal, dan tidak mengejutkan.

- `pengguna + peranan` untuk memberi kebenaran? Tulis `pengguna.beri(peranan)`.
- `wang_rm + wang_usd` yang panik apabila mata wang berbeza? [Jadikan mata wang itu jenis](currency_handling_rust.md#bab-4-mata-wang-ialah-jenis-), atau pulangkan `Result` daripada method biasa.
- `Sen × Sen`? Tidak bermakna. Jangan tulis.

Pustaka standard mengikut peraturan yang sama. `Instant - Instant` memberi `Duration`, dan `Instant + Instant` tidak compile. Untuk tarikh dan zon waktu sebenar, guna [chrono](datetime_timezone.md); `Masa` dalam bab ini hanyalah contoh.

---

# BAB 2: Operator dan Pemilikan 🤲

Tandatangannya ialah `fn add(self, …)`. **`self`**, bukan `&self`. Untuk jenis `Copy` seperti `Tempoh`, anda tidak akan perasan. Untuk jenis yang memiliki memori, `a + b` **memakan** kedua-duanya ([Ralat 2](#ralat-2-e0382--operator-memakan-operand)).

Untuk jenis begitu, tulis `Add` pada **rujukan** juga:

```rust
use std::ops::Add;

#[derive(Debug, PartialEq)]
struct Senarai(Vec<u32>);

/// Memakan kedua-duanya: guna semula memori sebelah kiri.
impl Add for Senarai {
    type Output = Senarai;
    fn add(mut self, lain: Senarai) -> Senarai {
        self.0.extend(lain.0);
        self
    }
}

/// Meminjam: hasilnya `Vec` baharu.
impl Add for &Senarai {
    type Output = Senarai;
    fn add(self, lain: &Senarai) -> Senarai {
        Senarai(self.0.iter().chain(&lain.0).copied().collect())
    }
}

fn main() {
    let pagi = Senarai(vec![1, 2]);
    let petang = Senarai(vec![3]);

    let semua = &pagi + &petang; // pagi dan petang masih ada
    println!("{pagi:?} {petang:?} {semua:?}");
    println!("{}", pagi + petang == semua); // pagi dan petang habis di sini
}
```

```text
Senarai([1, 2]) Senarai([3]) Senarai([1, 2, 3])
true
```

| Operator | Mengambil |
|---|---|
| `a + b`, `a * b`, `-a` | `a` dan `b` sendiri |
| `a += b` | `&mut a`, dan `b` |
| `a == b`, `a < b` | `&a` dan `&b`: perbandingan tidak pernah memakan |
| `a[i]` | `&a` atau `&mut a`, dan `i` |

Sebab itulah `s1 + &s2` untuk `String` kelihatan pelik: pustaka standard memilih `impl Add<&str> for String`. Kiri dimakan dan memorinya digunakan semula; kanan hanya dibaca.

---

# BAB 3: Index dengan Kunci Sendiri 🗂️

`jadual[1]`: 1 itu Isnin, atau Selasa? Biar enum yang menjawab:

```rust
use std::ops::{Index, IndexMut};

#[derive(Debug, Clone, Copy)]
enum Hari {
    Isnin,
    Selasa,
    Rabu,
}

#[derive(Default)]
struct Jadual {
    jam: [u32; 3],
}

impl Index<Hari> for Jadual {
    type Output = u32;
    fn index(&self, hari: Hari) -> &u32 {
        &self.jam[hari as usize]
    }
}

impl IndexMut<Hari> for Jadual {
    fn index_mut(&mut self, hari: Hari) -> &mut u32 {
        &mut self.jam[hari as usize]
    }
}

fn main() {
    let mut jadual = Jadual::default();
    jadual[Hari::Isnin] = 8;
    jadual[Hari::Rabu] += 4;
    for h in [Hari::Isnin, Hari::Selasa, Hari::Rabu] {
        println!("{h:?}: {}", jadual[h]);
    }
}
```

```text
Isnin: 8
Selasa: 0
Rabu: 4
```

`jadual[7]` kini tidak compile, dan tiada `Hari` yang di luar julat. Jadi `[]` ini tidak boleh panik.

Dua had:

- **`index` mesti memulangkan rujukan**, jadi nilainya mesti sudah **tersimpan** di dalam. Anda tidak boleh mengira nilai baharu dan memulangkannya. Untuk itu, tulis method biasa.
- **`[]` tiada cara untuk berkata "tiada".** Jika kunci mungkin hilang, sediakan `get(…) -> Option<&T>`. `HashMap` membuat keputusan ini dengan tegas: ia mempunyai `Index` (panik jika tiada) tetapi **tiada** `IndexMut`, jadi `peta["a"] = 1` ialah ralat E0594. Guna `insert`.

---

# BAB 4: Susunan Separa ⚖️

`#[derive(PartialOrd, Ord)]` membandingkan medan mengikut urutannya, dan itu selalunya betul. Peraturan menulis `Ord` dan `Hash` dengan tangan ada dalam [Derive](derive_guide.md#custom-ordering). Bab ini tentang soalan yang lain: **bagaimana jika dua nilai tidak boleh disusun langsung?**

Itulah sebabnya `partial_cmp` memulangkan `Option`:

```rust
use std::cmp::Ordering;

/// Dari `mula` hingga sebelum `tamat`, dalam jam.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Tempahan {
    mula: u32,
    tamat: u32,
}

impl PartialOrd for Tempahan {
    fn partial_cmp(&self, lain: &Tempahan) -> Option<Ordering> {
        if self == lain {
            Some(Ordering::Equal)
        } else if self.tamat <= lain.mula {
            Some(Ordering::Less)
        } else if lain.tamat <= self.mula {
            Some(Ordering::Greater)
        } else {
            None // bertindih: bukan sebelum, bukan selepas
        }
    }
}

fn main() {
    let pagi = Tempahan { mula: 8, tamat: 12 };
    let tengah = Tempahan { mula: 11, tamat: 13 };
    let petang = Tempahan { mula: 14, tamat: 17 };

    println!("pagi < petang   {}", pagi < petang);
    println!("pagi < tengah   {}", pagi < tengah);
    println!("pagi >= tengah  {}", pagi >= tengah);
    println!("bertindih?      {}", pagi.partial_cmp(&tengah).is_none());
}
```

```text
pagi < petang   true
pagi < tengah   false
pagi >= tengah  false
bertindih?      true
```

`pagi < tengah` palsu, **dan** `pagi >= tengah` juga palsu. Jadi `!(a < b)` tidak bermaksud `a >= b`.

Anda sudah pernah bertemu jenis begini: `f64`. `NaN` tidak boleh dibandingkan dengan apa-apa, termasuk dirinya:

```rust
fn main() {
    let nan = f64::NAN;
    println!("{} {} {:?}", nan < 1.0, nan >= 1.0, nan.partial_cmp(&1.0));

    let mut suhu = vec![31.5, 28.0, 30.2];
    // suhu.sort();  ← tidak compile: f64 bukan Ord
    suhu.sort_by(f64::total_cmp);
    println!("{suhu:?}");
}
```

```text
false false None
[28.0, 30.2, 31.5]
```

| | `PartialOrd` | `Ord` |
|---|---|---|
| Janji | mungkin tidak boleh dibandingkan | **setiap** pasangan ada jawapan |
| Method | `partial_cmp -> Option<Ordering>` | `cmp -> Ordering` |
| Memberi | `<`, `<=`, `>`, `>=` | `.sort()`, `BTreeMap`, `.max()` |
| Contoh | `f64`, selang masa, "subset" | nombor bulat, teks, `Tempoh` |

Jangan tulis `Ord` untuk `Tempahan`. Anda terpaksa mereka jawapan bagi yang bertindih, dan jawapan itu akan sampai ke tempat yang salah.

## 🧠 Brain Teaser #1

Rakan sekerja menulis `partial_cmp` untuk `Tempahan` sebagai `self.mula.partial_cmp(&lain.mula)`. `PartialEq` pula di-`derive`. Apa yang salah?

<details>
<summary>👀 Jawapan</summary>

Dua perkara. Tempahan 8–12 dan 8–17 memberi `Some(Equal)`, tetapi `==` memberi `false`. Kedua-duanya mesti setuju. Dan 8–12 dikatakan "sebelum" 11–13, walaupun ia bertindih: bilik itu akan ditempah dua kali. Pengkompil tidak menangkap mana-mana satu. Anda akan membetulkannya dalam [makmal](#-makmal-jadual-syif-dengan-operator--supertrait).
</details>

---
# BAB 5: Supertraits 🏗️

`trait Syif: Display` bermaksud: **sesiapa yang mahu menjadi `Syif` mesti sudah `Display`**. Sebagai balasan, method lalai `Syif` boleh menggunakan `{self}`:

```rust
use std::fmt;

trait Syif: fmt::Display {
    fn jam(&self) -> u32;

    fn baris(&self) -> String {
        format!("{self}: {} jam", self.jam()) // {self} datang daripada Display
    }
}

struct Pagi;

impl fmt::Display for Pagi {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Syif pagi")
    }
}

impl Syif for Pagi {
    fn jam(&self) -> u32 {
        8
    }
}

/// `T: Syif` sudah termasuk `Display`.
fn papan<T: Syif>(s: &T) -> String {
    format!("[{s}] {}", s.baris())
}

fn main() {
    println!("{}", papan(&Pagi));
}
```

```text
[Syif pagi] Syif pagi: 8 jam
```

## Bukan Pewarisan

Ia kelihatan seperti `extends`. Ia bukan.

| `class B extends A` (PHP) | `trait B: A` |
|---|---|
| B mendapat kod dan data A | B **menuntut** A. Anda masih menulis `impl A` sendiri. |
| B boleh menimpa method A | tidak boleh. `impl B` tidak menyentuh method A. |
| nama yang sama bermaksud menimpa | nama yang sama bermaksud **bertembung**: E0034 |
| satu induk | seberapa banyak: `trait B: A + C + Send` |

Yang paling hampir dalam PHP ialah `interface B extends A`.

Supertrait juga boleh menghalang `dyn`. `trait Salin: Clone` tidak boleh menjadi `dyn Salin`, kerana `Clone` memerlukan `Sized`: [E0038](trait_system.md#ralat-2-e0038--trait-tidak-dyn-compatible).

## Upcasting: Daripada `dyn Syif` kepada `dyn Display`

Sejak Rust 1.86, trait object boleh ditukar kepada supertrait-nya:

```rust
use std::fmt::{self, Display};

trait Syif: Display {
    fn jam(&self) -> u32;
}

struct Pagi;

impl Display for Pagi {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Syif pagi")
    }
}

impl Syif for Pagi {
    fn jam(&self) -> u32 {
        8
    }
}

/// Fungsi ini tidak tahu tentang Syif.
fn bingkai(d: &dyn Display) -> String {
    format!("| {d} |")
}

fn main() {
    let semua: Vec<Box<dyn Syif>> = vec![Box::new(Pagi)];
    for s in &semua {
        println!("{} {}", bingkai(s.as_ref()), s.jam()); // &dyn Syif → &dyn Display
    }
}
```

```text
| Syif pagi | 8
```

Ia berfungsi untuk `&`, `Box`, `Rc` dan `Arc`. Kod lama yang mempunyai method seperti `fn as_display(&self) -> &dyn Display` tidak lagi memerlukannya.

## Kembali ke Jenis Asal dengan `Any`

`std::any::Any` sebagai supertrait membolehkan anda bertanya "adakah ini sebenarnya `Pagi`?":

```rust
use std::any::Any;

trait Syif: Any {
    fn jam(&self) -> u32;
}

struct Pagi;

impl Syif for Pagi {
    fn jam(&self) -> u32 {
        8
    }
}

fn main() {
    let kotak: Box<dyn Syif> = Box::new(Pagi);
    let pinjam = &kotak;

    let betul: &dyn Any = pinjam.as_ref(); // isi kotak
    let silap: &dyn Any = pinjam; //           kotak itu sendiri!

    println!("betul: {}", betul.is::<Pagi>());
    println!("silap: {}", silap.is::<Pagi>());
    println!("silap ialah kotak: {}", silap.is::<Box<dyn Syif>>());
    println!("{} jam", kotak.jam());
}
```

```text
betul: true
silap: false
silap ialah kotak: true
8 jam
```

> ⚠️ Kedua-dua baris itu compile. `Box<dyn Syif>` juga satu jenis `'static`, jadi ia sendiri ialah `Any`. Lupa `as_ref()`, dan `downcast_ref` menjawab `None` tanpa amaran.

Jika anda kerap memerlukan `downcast_ref`, trait anda kekurangan satu method. Atau jawapannya ialah [enum](struct_enum.md).

## Satu Nama untuk Banyak Bound

Letih menulis `Fn(&str) -> bool + Send + Sync` di merata tempat? Supertrait dan satu blanket impl:

```rust
trait Semakan: Fn(&str) -> bool + Send + Sync {}
impl<T: Fn(&str) -> bool + Send + Sync> Semakan for T {}

fn semua_lulus(nilai: &str, semakan: &[Box<dyn Semakan>]) -> bool {
    semakan.iter().all(|s| s(nilai))
}

fn main() {
    let had = 5;
    let semakan: Vec<Box<dyn Semakan>> = vec![
        Box::new(|s| !s.is_empty()),
        Box::new(move |s| s.len() <= had),
    ];
    println!("{} {}", semua_lulus("teh", &semakan), semua_lulus("kopi o ais", &semakan));
}
```

```text
true false
```

---

# BAB 6: Nama yang Sama 🏷️

Dua trait boleh memberi method yang sama nama kepada satu jenis. Itu dibenarkan. Yang tidak dibenarkan ialah **memanggilnya** tanpa menyatakan yang mana ([Ralat 5](#ralat-5-e0034--dua-method-satu-nama)).

```rust
trait Cetak {
    fn kod(&self) -> String;
}
trait Audit {
    fn kod(&self) -> String;
}

struct Resit(u32);

impl Cetak for Resit {
    fn kod(&self) -> String {
        format!("R-{:04}", self.0)
    }
}
impl Audit for Resit {
    fn kod(&self) -> String {
        format!("audit/{}", self.0)
    }
}

fn main() {
    let r = Resit(7);
    println!("{}", Cetak::kod(&r)); //            nama trait: biasanya cukup
    println!("{}", <Resit as Audit>::kod(&r)); // bentuk penuh
}
```

```text
R-0007
audit/7
```

| Bentuk | Bila |
|---|---|
| `r.kod()` | hanya satu calon |
| `Cetak::kod(&r)` | dua trait, dan ada `self` |
| `<Resit as Cetak>::kod(&r)` | sentiasa berfungsi |
| `<Resit as Trait>::cipta()` | fungsi tanpa `self` |

Yang terakhir itu wajib apabila tiada `self`. `Trait::cipta()` sahaja tidak menyatakan jenis yang mana:

```rust,compile_fail,E0790
trait Awalan {
    fn awalan() -> &'static str;
}

struct Resit;

impl Awalan for Resit {
    fn awalan() -> &'static str {
        "R-"
    }
}

fn main() {
    println!("{}", Awalan::awalan());
}
```

```text
error[E0790]: cannot call associated function on trait without specifying the corresponding `impl` type
  --> src\main.rs:14:20
   |
 2 |     fn awalan() -> &'static str;
   |     ---------------------------- `Awalan::awalan` defined here
...
14 |     println!("{}", Awalan::awalan());
   |                    ^^^^^^^^^^^^^^^^ cannot call associated function of trait
   |
help: use the fully-qualified path to the only available implementation
   |
14 |     println!("{}", <Resit as Awalan>::awalan());
   |                    +++++++++       +
```

## "Method Sendiri Sentiasa Menang"?

Anda akan membaca ini di banyak tempat: method dalam `impl S` (*inherent*) sentiasa mengalahkan method trait. Ia **hampir** benar:

```rust
struct S;

impl S {
    fn a(&self) -> &'static str {
        "sendiri"
    }
    fn b(&self) -> &'static str {
        "sendiri"
    }
}

trait T {
    fn a(&self) -> &'static str;
    fn b(self) -> &'static str; // perhatikan: self, bukan &self
}

impl T for S {
    fn a(&self) -> &'static str {
        "trait"
    }
    fn b(self) -> &'static str {
        "trait"
    }
}

fn generik<X: T>(x: &X) -> &'static str {
    x.a()
}

fn main() {
    let s = S;
    println!("s.a()       {}", s.a());
    println!("generik(&s) {}", generik(&s));
    println!("s.b()       {}", s.b());
    println!("S::b(&S)    {}", S::b(&S));
}
```

```text
s.a()       sendiri
generik(&s) trait
s.b()       trait
S::b(&S)    sendiri
```

- **`s.a()`**: penerima sama, `&self`. Method sendiri menang.
- **`generik(&s)`**: di dalam fungsi generik, pengkompil hanya tahu `X: T`. Method sendiri tidak kelihatan.
- **`s.b()`**: trait menang! Pengkompil mencuba `self` sebelum `&self`, dan hanya trait yang mempunyai `b(self)`. Sebabnya dalam [Di Bawah Tabir](#-di-bawah-tabir-bagaimana-titik-mencari-method).

Baris kedua ialah perangkap yang sebenar. Ia juga berlaku dalam **method lalai** sebuah trait: `self.tempoh()` di dalam trait memanggil `tempoh` milik trait itu, bukan yang anda tulis dalam `impl S`. Makmal mengandungi satu.

**Peraturan mudah:** jangan beri method sendiri nama yang sama dengan method trait, melainkan kedua-duanya memberi jawapan yang sama.

---

# BAB 7: Trait `std` yang Mana? 📚

Anda sudah melihat operatornya. Selebihnya diterangkan penuh di rumah masing-masing:

| Trait | Membolehkan | Cara | Bab |
|---|---|---|---|
| `Debug` | `{:?}` | `derive`, hampir sentiasa | [Derive](derive_guide.md#debug--untuk-programmer) |
| `Display` | `{}`, `.to_string()` | tangan | [Derive](derive_guide.md#display--untuk-pengguna) |
| `Clone`, `Copy` | `.clone()`, salinan automatik | `derive` | [Derive](derive_guide.md#bahagian-2-clone--copy-) |
| `PartialEq`, `Eq` | `==` | `derive` | [Derive](derive_guide.md#partialeq--eq--kesamaan) |
| `Hash` | kunci `HashMap` | `derive`, **mesti setuju** dengan `==` | [Derive](derive_guide.md#custom-hash--bila-nak-hash-sebahagian-field) |
| `PartialOrd`, `Ord` | `<`, `.sort()` | `derive`, atau tangan | [Derive](derive_guide.md#custom-ordering), [Bab 4](#bab-4-susunan-separa-) |
| `Default` | `..Default::default()` | `derive`, atau tangan | [Derive](derive_guide.md#bahagian-5-default-) |
| `From`, `TryFrom` | `.into()`, `?` | tangan | [Type Conversions](type_conversions.md) |
| `FromStr` | `.parse()` | tangan | [Type Conversions](type_conversions.md#fromstr-anda-sendiri) |
| `Iterator`, `FromIterator` | `for`, `.collect()` | tangan | [Closures & Iterators](closures_iterators.md) |
| `Drop` | pembersihan automatik | tangan, jarang | [Drop & Lifecycle](drop_lifecycle.md) |
| `Deref` | `*p`, auto-deref | tangan, penunjuk sahaja | [Smart Pointers](smart_pointers.md#implement-deref) |
| `Send`, `Sync` | merentasi thread | automatik | [Trait System](trait_system.md#bab-7-auto-traits--send--sync-) |

Untuk jenis baharu yang biasa, mulakan dengan `#[derive(Debug, Clone, PartialEq)]`, dan tambah apabila diperlukan.

Mahu menulis `impl Add for Vec<u8>`? Kedua-duanya bukan milik anda: [Orphan Rule](orphan_rule.md).

---

# 🔬 Di Bawah Tabir: Bagaimana Titik Mencari Method

Untuk `s.nama()`, pengkompil membuat senarai jenis penerima yang boleh dicuba, dan berhenti pada yang **pertama** sepadan:

```text
s : S

 langkah   penerima    dicari dahulu         kemudian
 ───────   ────────    ──────────────────    ─────────────────
    1      S           impl S  { fn(self) }  trait { fn(self) }     ← s.b() berhenti di sini
    2      &S          impl S  { fn(&self) } trait { fn(&self) }    ← s.a() berhenti di sini
    3      &mut S      impl S  { fn(&mut) }  trait { fn(&mut) }

 tiada? → nyahrujuk (*s) jika ada Deref, dan ulang dari langkah 1
```

"Method sendiri dahulu" hanya benar **dalam langkah yang sama**. Trait dengan `self` berada dalam langkah 1; method sendiri dengan `&self` berada dalam langkah 2.

Trait hanya dikira jika ia **dalam skop**. Sebab itu menambah satu `use` boleh mengubah method yang dipanggil. Ia jarang berlaku, tetapi amat mengelirukan apabila berlaku.

**Upcasting** pula murah. `&dyn Syif` ialah dua penunjuk: data dan [vtable](trait_system.md#-di-bawah-tabir-monomorphization-vtable-dan-fat-pointer). Penukaran kepada `&dyn Display` mengekalkan penunjuk data, dan menukar penunjuk vtable sahaja.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0368 — `+=` tidak datang bersama `+`

```rust,compile_fail,E0368
use std::ops::Add;

#[derive(Debug, Clone, Copy)]
struct Tempoh(i64);

impl Add for Tempoh {
    type Output = Tempoh;
    fn add(self, lain: Tempoh) -> Tempoh {
        Tempoh(self.0 + lain.0)
    }
}

fn main() {
    let mut jumlah = Tempoh(0);
    jumlah += Tempoh(30);
    println!("{jumlah:?}");
}
```

```text
error[E0368]: binary assignment operation `+=` cannot be applied to type `Tempoh`
   --> src\main.rs:15:5
    |
 15 |     jumlah += Tempoh(30);
    |     ------^^^^^^^^^^^^^^
    |     |
    |     cannot use `+=` on type `Tempoh`
    |
note: an implementation of `AddAssign` might be missing for `Tempoh`
   --> src\main.rs:4:1
    |
  4 | struct Tempoh(i64);
    | ^^^^^^^^^^^^^ must implement `AddAssign`
```

`+=` ialah trait yang berasingan, supaya jenis seperti `String` boleh menambah di tempat tanpa membina yang baharu. Tulis `AddAssign`, atau tulis `jumlah = jumlah + …`:

```rust
use std::ops::AddAssign;

#[derive(Debug, Clone, Copy)]
struct Tempoh(i64);

impl AddAssign for Tempoh {
    fn add_assign(&mut self, lain: Tempoh) {
        self.0 += lain.0;
    }
}

fn main() {
    let mut jumlah = Tempoh(0);
    jumlah += Tempoh(30);
    println!("{jumlah:?}");
}
```

```text
Tempoh(30)
```

## Ralat 2: E0382 — operator memakan operand

```rust,compile_fail,E0382
use std::ops::Add;

#[derive(Debug)]
struct Senarai(Vec<u32>);

impl Add for Senarai {
    type Output = Senarai;
    fn add(mut self, lain: Senarai) -> Senarai {
        self.0.extend(lain.0);
        self
    }
}

fn main() {
    let pagi = Senarai(vec![1]);
    let petang = Senarai(vec![2]);
    let semua = pagi + petang;
    println!("{pagi:?} {semua:?}");
}
```

```text
error[E0382]: borrow of moved value: `pagi`
  --> src\main.rs:18:16
   |
15 |     let pagi = Senarai(vec![1]);
   |         ---- move occurs because `pagi` has type `Senarai`, which does not implement the `Copy` trait
16 |     let petang = Senarai(vec![2]);
17 |     let semua = pagi + petang;
   |                 ------------- `pagi` moved due to usage in operator
18 |     println!("{pagi:?} {semua:?}");
   |                ^^^^ value borrowed here after move
   |
note: if `Senarai` implemented `Clone`, you could clone the value
  --> src\main.rs:4:1
   |
 4 | struct Senarai(Vec<u32>);
   | ^^^^^^^^^^^^^^ consider implementing `Clone` for this type
...
17 |     let semua = pagi + petang;
   |                 ---- you could clone this value
```

"moved due to usage in operator": `pagi` ialah hujah `self`. Jika anda masih memerlukannya, tulis `impl Add for &Senarai` dan panggil `&pagi + &petang`, seperti dalam [Bab 2](#bab-2-operator-dan-pemilikan-).

## Ralat 3: E0277 — `t * 2` berjaya, `2 * t` tidak

```rust,compile_fail,E0277
use std::ops::Mul;

#[derive(Debug, Clone, Copy)]
struct Tempoh(i64);

impl Mul<i64> for Tempoh {
    type Output = Tempoh;
    fn mul(self, n: i64) -> Tempoh {
        Tempoh(self.0 * n)
    }
}

fn main() {
    let t = Tempoh(30);
    println!("{:?}", t * 2);
    println!("{:?}", 2 * t);
}
```

```text
error[E0277]: cannot multiply `{integer}` by `Tempoh`
  --> src\main.rs:16:24
   |
16 |     println!("{:?}", 2 * t);
   |                        ^ no implementation for `{integer} * Tempoh`
   |
   = help: the trait `Mul<Tempoh>` is not implemented for `{integer}`
```

Rust tidak menganggap pendaraban boleh ditukar arah. Untuk matriks, ia memang tidak boleh. Tambah arah yang satu lagi, dan biar ia memanggil yang pertama:

```rust
use std::ops::Mul;

#[derive(Debug, Clone, Copy)]
struct Tempoh(i64);

impl Mul<i64> for Tempoh {
    type Output = Tempoh;
    fn mul(self, n: i64) -> Tempoh {
        Tempoh(self.0 * n)
    }
}

impl Mul<Tempoh> for i64 {
    type Output = Tempoh;
    fn mul(self, t: Tempoh) -> Tempoh {
        t * self
    }
}

fn main() {
    let t = Tempoh(30);
    println!("{:?} {:?}", t * 2, 2 * t);
}
```

```text
Tempoh(60) Tempoh(60)
```

`impl … for i64` dibenarkan walaupun `i64` bukan milik anda, kerana `Mul<Tempoh>` mengandungi jenis anda: [Orphan Rule](orphan_rule.md#kes-yang-dibenarkan-vs-dilarang).

## Ralat 4: E0277 — supertrait belum dipenuhi

```rust,compile_fail,E0277
use std::fmt;

trait Syif: fmt::Display {
    fn jam(&self) -> u32;
}

struct Pagi;

impl Syif for Pagi {
    fn jam(&self) -> u32 {
        8
    }
}

fn main() {
    let s: Box<dyn Syif> = Box::new(Pagi);
    println!("{}", s.jam());
}
```

```text
error[E0277]: `Pagi` doesn't implement `std::fmt::Display`
 --> src\main.rs:9:15
  |
9 | impl Syif for Pagi {
  |               ^^^^ unsatisfied trait bound
  |
help: the trait `std::fmt::Display` is not implemented for `Pagi`
 --> src\main.rs:7:1
  |
7 | struct Pagi;
  | ^^^^^^^^^^^
note: required by a bound in `Syif`
 --> src\main.rs:3:13
  |
3 | trait Syif: fmt::Display {
  |             ^^^^^^^^^^^^ required by this bound in `Syif`
```

Baca dari bawah: `Syif` menuntut `Display` ("required by this bound"), dan `Pagi` belum memilikinya. Pembaikannya ialah satu `impl` lagi, bukan mengubah `impl Syif`:

```rust
use std::fmt;

trait Syif: fmt::Display {
    fn jam(&self) -> u32;
}

struct Pagi;

impl fmt::Display for Pagi {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Syif pagi")
    }
}

impl Syif for Pagi {
    fn jam(&self) -> u32 {
        8
    }
}

fn main() {
    let s: Box<dyn Syif> = Box::new(Pagi);
    println!("{s}: {}", s.jam());
}
```

```text
Syif pagi: 8
```

## Ralat 5: E0034 — dua method, satu nama

```rust,compile_fail,E0034
trait Cetak {
    fn kod(&self) -> String;
}
trait Audit {
    fn kod(&self) -> String;
}

struct Resit(u32);

impl Cetak for Resit {
    fn kod(&self) -> String {
        format!("R-{:04}", self.0)
    }
}
impl Audit for Resit {
    fn kod(&self) -> String {
        format!("audit/{}", self.0)
    }
}

fn main() {
    println!("{}", Resit(7).kod());
}
```

```text
error[E0034]: multiple applicable items in scope
  --> src\main.rs:22:29
   |
22 |     println!("{}", Resit(7).kod());
   |                             ^^^ multiple `kod` found
   |
note: candidate #1 is defined in an impl of the trait `Audit` for the type `Resit`
  --> src\main.rs:16:5
   |
16 |     fn kod(&self) -> String {
   |     ^^^^^^^^^^^^^^^^^^^^^^^
note: candidate #2 is defined in an impl of the trait `Cetak` for the type `Resit`
  --> src\main.rs:11:5
   |
11 |     fn kod(&self) -> String {
   |     ^^^^^^^^^^^^^^^^^^^^^^^
help: disambiguate the method for candidate #1
   |
22 -     println!("{}", Resit(7).kod());
22 +     println!("{}", Audit::kod(&Resit(7)));
   |
help: disambiguate the method for candidate #2
   |
22 -     println!("{}", Resit(7).kod());
22 +     println!("{}", Cetak::kod(&Resit(7)));
   |
```

Kali ini cadangannya tepat: pilih `Cetak::kod(&…)` atau `Audit::kod(&…)`. Kod yang dibetulkan ada dalam [Bab 6](#bab-6-nama-yang-sama-).

Ralat ini boleh muncul **tanpa anda mengubah apa-apa**: crate yang anda guna menambah satu method pada trait-nya. Bentuk penuh `<Resit as Cetak>::kod(&r)` kebal terhadapnya.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …menulis `impl Add for Masa` kerana "lebih lengkap" | `Masa + Masa` compile, dan memberi nombor karut | jangan tulis `impl` itu |
| …hanya menulis `impl Sum for T` | `.iter().sum()` tidak compile | tambah `Sum<&'a T>` |
| …memanggil pangkalan data dalam `add` | pembaca tidak akan menyangkanya | method biasa yang memulangkan `Result` |
| …menulis `if !(a < b)` untuk `f64` | `NaN` masuk ke cabang "lebih besar" | `partial_cmp`, atau tolak `NaN` di pintu masuk |
| …menukar `&Box<dyn T>` kepada `&dyn Any` | `downcast_ref` sentiasa `None` | `kotak.as_ref()` |
| …menulis method dalam `impl S` untuk "menimpa" method lalai trait | trait masih memanggil versinya sendiri | tulis dalam `impl Trait for S` |
| …`impl Deref` supaya struct "mewarisi" | method bocor, dan syarat boleh dipintas | [method biasa](smart_pointers.md#implement-deref) |

---

# 🏗️ Makmal: Jadual Syif dengan Operator & Supertrait

Kod syif yang sudah menggunakan jenis dan operator. Ia compile. Tiada amaran. Dan **setiap** satu daripada enam bahagiannya memberi jawapan yang salah.

Itu had kepada senario tadi: jenis menghalang operasi yang salah, tetapi isi `impl` masih tanggungjawab anda.

## Kod Permulaan

`cargo new syif`, kemudian `src/main.rs`:

```rust
use std::fmt;
use std::ops::{AddAssign, Index, IndexMut, Mul, Sub};

/// Minit sejak Isnin 00:00.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Masa(i64);

/// Beza antara dua `Masa`, dalam minit. Boleh negatif.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Default)]
struct Tempoh(i64);

/// Sen bagi setiap jam.
#[derive(Debug, Clone, Copy)]
struct Kadar(i64);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Sen(i64);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Julat {
    mula: Masa,
    tamat: Masa,
}

#[derive(Debug, Clone, Copy)]
enum Hari { Isnin = 1, Selasa, Rabu, Khamis, Jumaat, Sabtu, Ahad }

/// `jumlah[0]` ialah Isnin, `jumlah[6]` ialah Ahad.
#[derive(Default)]
struct Jadual {
    jumlah: [Tempoh; 7],
}

impl AddAssign for Tempoh {
    fn add_assign(&mut self, lain: Tempoh) {
        self.0 += lain.0;
    }
}

impl Sub for Masa {
    type Output = Tempoh;
    fn sub(self, lain: Masa) -> Tempoh {
        Tempoh((self.0 - lain.0).abs())
    }
}

impl fmt::Display for Tempoh {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}j {}m", self.0 / 60, self.0 % 60)
    }
}

/// Dibundarkan ke sen terdekat, separuh ke atas. Tempoh mesti positif.
impl Mul<Kadar> for Tempoh {
    type Output = Sen;
    fn mul(self, kadar: Kadar) -> Sen {
        Sen(self.0 / 60 * kadar.0)
    }
}

/// Sebelum: `Less`. Selepas: `Greater`. Bertindih: `None`.
impl PartialOrd for Julat {
    fn partial_cmp(&self, lain: &Julat) -> Option<std::cmp::Ordering> {
        self.mula.partial_cmp(&lain.mula)
    }
}

impl Index<Hari> for Jadual {
    type Output = Tempoh;
    fn index(&self, hari: Hari) -> &Tempoh {
        &self.jumlah[hari as usize % 7]
    }
}

impl IndexMut<Hari> for Jadual {
    fn index_mut(&mut self, hari: Hari) -> &mut Tempoh {
        &mut self.jumlah[hari as usize % 7]
    }
}

trait Syif: fmt::Display {
    fn julat(&self) -> Julat;

    fn tempoh(&self) -> Tempoh {
        self.julat().tamat - self.julat().mula
    }

    fn baris(&self) -> String {
        format!("{self}: {}", self.tempoh())
    }
}

struct Siang(Julat);

struct Malam(Julat);

impl fmt::Display for Siang {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Siang")
    }
}

impl fmt::Display for Malam {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Malam")
    }
}

impl Syif for Siang {
    fn julat(&self) -> Julat {
        self.0
    }
}

impl Syif for Malam {
    fn julat(&self) -> Julat {
        self.0
    }
}

impl Malam {
    /// Syif malam ditolak satu jam rehat.
    fn tempoh(&self) -> Tempoh {
        Tempoh((self.0.tamat - self.0.mula).0 - 60)
    }
}

fn jam(hari: Hari, j: i64, m: i64) -> Masa {
    Masa((hari as i64 - 1) * 24 * 60 + j * 60 + m)
}

fn main() {
    use Hari::*;
    let julat = |h, a, b| Julat { mula: jam(h, a, 0), tamat: jam(h, b, 0) };
    let mut lulus = 0;
    let mut semak = |nama: &str, ok: bool, nampak: String| {
        lulus += ok as u32;
        println!("[{}] {nama}: {nampak}", if ok { 'x' } else { ' ' });
    };

    let awal = jam(Isnin, 7, 30) - jam(Isnin, 8, 0);
    let malam = jam(Selasa, 6, 0) - jam(Isnin, 22, 0);
    semak("Masa - Masa", awal == Tempoh(-30) && malam == Tempoh(480), format!("{awal:?}, {malam:?}"));

    let teks = [510, -30, -90].map(|m| Tempoh(m).to_string());
    semak("Display", teks == ["8j 30m", "-0j 30m", "-1j 30m"], format!("{teks:?}"));

    let gaji = [(510, 1200), (59, 1000), (1, 1000), (1, 1010)].map(|(m, k)| (Tempoh(m) * Kadar(k)).0);
    semak("Tempoh * Kadar", gaji == [10200, 983, 17, 17], format!("{gaji:?}"));

    let pagi = julat(Rabu, 8, 12);
    let banding = [julat(Rabu, 12, 17), julat(Rabu, 11, 13), julat(Rabu, 8, 17), julat(Selasa, 8, 12), pagi]
        .map(|lain| pagi.partial_cmp(&lain).map_or(9, |o| o as i8));
    semak("Julat", banding == [-1, 9, 9, 1, 0], format!("{banding:?} (9 = bertindih)"));

    let mut jadual = Jadual::default();
    for (i, h) in [Isnin, Selasa, Rabu, Khamis, Jumaat, Sabtu, Ahad].into_iter().enumerate() {
        jadual[h] += Tempoh(i as i64);
    }
    let susun = jadual.jumlah.map(|t| t.0);
    semak("Jadual[Hari]", susun == [0, 1, 2, 3, 4, 5, 6] && jadual[Ahad] == Tempoh(6), format!("{susun:?}"));

    let siang = Siang(julat(Isnin, 8, 17));
    let malam = Malam(Julat { mula: jam(Isnin, 22, 0), tamat: jam(Selasa, 6, 0) });
    assert_eq!(malam.tempoh(), Tempoh(420)); // sentiasa betul
    let syif: [&dyn Syif; 2] = [&siang, &malam];
    let baris = syif.map(|s| s.baris());
    semak("Syif::baris", baris == ["Siang: 9j 0m", "Malam: 7j 0m"], format!("{baris:?}"));

    println!("{lulus}/6 lulus");
}
```

```text
[ ] Masa - Masa: Tempoh(30), Tempoh(480)
[ ] Display: ["8j 30m", "0j -30m", "-1j -30m"]
[ ] Tempoh * Kadar: [9600, 0, 0, 0]
[ ] Julat: [-1, -1, 0, 1, 0] (9 = bertindih)
[ ] Jadual[Hari]: [6, 0, 1, 2, 3, 4, 5]
[ ] Syif::baris: ["Siang: 9j 0m", "Malam: 8j 0m"]
0/6 lulus
```

## Tugasan

Jangan ubah `main`, `trait Syif` atau struct. Baca komen `///`: ia ialah spesifikasinya.

1. **`Masa - Masa`**: beza boleh negatif. Datang 30 minit awal bukan sama dengan lewat 30 minit.
2. **`Display` untuk `Tempoh`**: `-30` ialah `-0j 30m`, dan `-90` ialah `-1j 30m`.
3. **`Tempoh * Kadar`**: 8j 30m pada RM12.00 sejam ialah RM102.00. Bundar ke sen terdekat, sekali sahaja, di hujung.
4. **`PartialOrd` untuk `Julat`**: bertindih ialah `None`. 8–12 dan 12–17 **tidak** bertindih.
5. **`Jadual[Hari]`**: `jumlah[0]` mesti Isnin.
6. **Syif malam**: `malam.tempoh()` betul (7 jam), tetapi `baris()` berkata 8. Kenapa?

<details>
<summary>💡 Petunjuk 1: tanda negatif</summary>

`-30 / 60` ialah `0`, dan `0` tidak mempunyai tanda. Simpan tanda dahulu, kemudian guna `abs()`.
</details>

<details>
<summary>💡 Petunjuk 2: gaji</summary>

`self.0 / 60 * kadar.0` membuang minit sebelum mendarab. Darab dahulu. Untuk nombor positif, separuh ke atas ialah `(n + 30) / 60`.
</details>

<details>
<summary>💡 Petunjuk 3: syif malam</summary>

`baris` ditulis dalam `trait Syif`. Di situ, `self.tempoh()` ialah `Syif::tempoh`. Ia tidak tahu tentang `impl Malam`: [Bab 6](#method-sendiri-sentiasa-menang).
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan tujuh `impl` ini, dan **padam** `impl Malam`:

```rust,ignore
impl Sub for Masa {
    type Output = Tempoh;
    fn sub(self, lain: Masa) -> Tempoh {
        Tempoh(self.0 - lain.0)
    }
}

impl fmt::Display for Tempoh {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let tanda = if self.0 < 0 { "-" } else { "" };
        let minit = self.0.abs();
        write!(f, "{tanda}{}j {}m", minit / 60, minit % 60)
    }
}

/// Dibundarkan ke sen terdekat, separuh ke atas. Tempoh mesti positif.
impl Mul<Kadar> for Tempoh {
    type Output = Sen;
    fn mul(self, kadar: Kadar) -> Sen {
        Sen((self.0 * kadar.0 + 30) / 60)
    }
}

/// Sebelum: `Less`. Selepas: `Greater`. Bertindih: `None`.
impl PartialOrd for Julat {
    fn partial_cmp(&self, lain: &Julat) -> Option<std::cmp::Ordering> {
        use std::cmp::Ordering::{Equal, Greater, Less};
        if self == lain {
            Some(Equal)
        } else if self.tamat <= lain.mula {
            Some(Less)
        } else if lain.tamat <= self.mula {
            Some(Greater)
        } else {
            None
        }
    }
}

impl Index<Hari> for Jadual {
    type Output = Tempoh;
    fn index(&self, hari: Hari) -> &Tempoh {
        &self.jumlah[hari as usize - 1]
    }
}

impl IndexMut<Hari> for Jadual {
    fn index_mut(&mut self, hari: Hari) -> &mut Tempoh {
        &mut self.jumlah[hari as usize - 1]
    }
}

// … Syif, Siang dan Malam tidak berubah …

impl Syif for Malam {
    fn julat(&self) -> Julat {
        self.0
    }

    /// Syif malam ditolak satu jam rehat.
    fn tempoh(&self) -> Tempoh {
        Tempoh((self.0.tamat - self.0.mula).0 - 60)
    }
}
```

```text
[x] Masa - Masa: Tempoh(-30), Tempoh(480)
[x] Display: ["8j 30m", "-0j 30m", "-1j 30m"]
[x] Tempoh * Kadar: [10200, 983, 17, 17]
[x] Julat: [-1, 9, 9, 1, 0] (9 = bertindih)
[x] Jadual[Hari]: [0, 1, 2, 3, 4, 5, 6]
[x] Syif::baris: ["Siang: 9j 0m", "Malam: 7j 0m"]
6/6 lulus
```
</details>

Dan satu semakan yang tidak boleh ditulis dalam `main`, kerana ia tidak compile. Itulah tujuannya:

```rust,compile_fail,E0369
#[derive(Debug, Clone, Copy)]
struct Masa(i64);

fn main() {
    println!("{:?}", Masa(480) + Masa(990));
}
```

```text
error[E0369]: cannot add `Masa` to `Masa`
  --> src\main.rs:5:32
   |
 5 |     println!("{:?}", Masa(480) + Masa(990));
   |                      --------- ^ --------- Masa
   |                      |
   |                      Masa
   |
note: an implementation of `Add` might be missing for `Masa`
  --> src\main.rs:2:1
   |
 2 | struct Masa(i64);
   | ^^^^^^^^^^^ must implement `Add`
```

## Apa yang Anda Patut Perasan

- **Jenis menjaga pintu, bukan isi bilik.** `Masa + Masa` mustahil, tetapi `(a - b).abs()` tetap boleh ditulis di dalam `sub`.
- **Pepijat Jadual tidak kelihatan jika anda hanya membaca apa yang anda tulis.** `% 7` memetakan setiap hari ke satu slot yang unik, jadi tulis dan baca melalui `[]` sentiasa sepadan. Hanya kod yang membaca array itu terus yang mendapat Ahad di tempat Isnin.
- **Pepijat syif malam lulus `assert_eq!(malam.tempoh(), …)`.** Ujian itu memanggil method sendiri. Laporan memanggil method trait.
- **`Tempoh * Kadar` tiada arah terbalik, tiada `Kadar * Kadar`, dan tiada `Sen * Tempoh`.** Tiada siapa memerlukannya.

## 🏆 Cabaran

1. Tambah `Add<Tempoh> for Masa` dan `Sub<Tempoh> for Masa`. Kemudian tulis `julat.anjak(t: Tempoh) -> Julat`.
2. Tambah `Sum` supaya `jadual.jumlah.iter().sum::<Tempoh>()` berfungsi.
3. Tulis `fn pertindihan(j: &[Julat]) -> Vec<(usize, usize)>` dengan `partial_cmp`. Berapa perbandingan untuk 100 syif? Bolehkah dikurangkan jika senarainya disusun mengikut `mula`?
4. Jadikan `Syif: Any`, dan kira berapa `Malam` dalam `Vec<Box<dyn Syif>>`. Kemudian buang `Any` dan tambah satu method. Yang mana lebih anda suka?
5. `Hari` bermula dengan `Isnin = 1`. Tulis `TryFrom<i64>` untuknya, dan `fn hari(self) -> Hari` untuk `Masa`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Tambah `Add` pada baris `use std::ops`, kemudian:

```rust,ignore
impl Add<Tempoh> for Masa {
    type Output = Masa;
    fn add(self, t: Tempoh) -> Masa {
        Masa(self.0 + t.0)
    }
}

impl Sub<Tempoh> for Masa {
    type Output = Masa;
    fn sub(self, t: Tempoh) -> Masa {
        Masa(self.0 - t.0)
    }
}

impl Julat {
    fn anjak(self, t: Tempoh) -> Julat {
        Julat { mula: self.mula + t, tamat: self.tamat + t }
    }
}
```

`Masa` kini mempunyai dua `Sub`. Jenis di sebelah kanan memilih satu: `Masa - Masa` ialah `Tempoh`, `Masa - Tempoh` ialah `Masa`. `anjak` tidak memerlukan versi "ke belakang", kerana `Tempoh` boleh negatif.

`Masa + Masa` masih ditolak, tetapi ralatnya bertukar daripada E0369 kepada E0308 (``expected `Tempoh`, found `Masa` ``). Compiler kini tahu apa yang boleh ditambah.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
impl<'a> std::iter::Sum<&'a Tempoh> for Tempoh {
    fn sum<I: Iterator<Item = &'a Tempoh>>(iter: I) -> Tempoh {
        Tempoh(iter.map(|t| t.0).sum())
    }
}
```

`.iter()` menghasilkan `&Tempoh`, jadi yang diperlukan ialah `Sum<&Tempoh>`. Jika anda menulis `impl Sum for Tempoh` sahaja, compiler memberi E0277: ``a value of type `Tempoh` cannot be made by summing an iterator over elements of type `&Tempoh` ``. `std` menulis kedua-duanya untuk nombor. Tambah yang kedua hanya apabila ada kod yang menjumlahkan `Tempoh` tanpa `&`.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
fn bertindih(a: &Julat, b: &Julat) -> bool {
    use std::cmp::Ordering::Equal;
    matches!(a.partial_cmp(b), None | Some(Equal))
}

fn pertindihan(j: &[Julat]) -> Vec<(usize, usize)> {
    let mut hasil = Vec::new();
    for a in 0..j.len() {
        for b in a + 1..j.len() {
            if bertindih(&j[a], &j[b]) {
                hasil.push((a, b));
            }
        }
    }
    hasil
}
```

Perangkapnya ialah `Some(Equal)`. Dua syif yang **sama** jelas bertindih, tetapi `partial_cmp` tidak memberi `None` untuknya. Semakan dengan `is_none()` sahaja terlepas syif yang didaftarkan dua kali.

100 syif memerlukan 100 × 99 / 2 = **4950** perbandingan. Jika disusun, gelung dalaman boleh berhenti awal:

```rust,ignore
fn pertindihan_cepat(j: &[Julat]) -> Vec<(usize, usize)> {
    let mut susun: Vec<usize> = (0..j.len()).collect();
    susun.sort_by_key(|&i| (j[i].mula, j[i].tamat));
    let mut hasil = Vec::new();
    for (n, &a) in susun.iter().enumerate() {
        for &b in &susun[n + 1..] {
            if j[a] < j[b] {
                break; // b dan semua selepasnya bermula selepas a tamat
            }
            if bertindih(&j[a], &j[b]) {
                hasil.push((a.min(b), a.max(b)));
            }
        }
    }
    hasil.sort();
    hasil
}
```

Bagi 100 syif yang tidak bertindih, gelung dalaman kini berjalan **99** kali. Jika semuanya bertindih, ia kekal 4950: memang ada 4950 pasangan untuk dilaporkan. Yang disusun ialah indeks, supaya jawapannya masih merujuk kepada kedudukan asal.

</details>

<details><summary>Jawapan 4</summary>

Dengan `Any`, trait hanya berubah pada baris pertamanya:

```rust,ignore
use std::any::Any;

trait Syif: Any + fmt::Display {
    // … method tidak berubah …
}

fn bilangan_malam(syif: &[Box<dyn Syif>]) -> usize {
    syif.iter()
        .filter(|s| {
            let s: &dyn Any = s.as_ref(); // isi kotak, bukan kotaknya
            s.is::<Malam>()
        })
        .count()
}
```

Dengan satu method, tanpa badan lalai:

```rust,ignore
    // dalam trait Syif; `true` dalam impl Malam, `false` dalam impl Siang
    fn malam(&self) -> bool;
```

```rust,ignore
fn bilangan_malam(syif: &[Box<dyn Syif>]) -> usize {
    syif.iter().filter(|s| s.malam()).count()
}
```

Kami memilih method. Bayangkan `struct MalamCuti` ditambah tahun depan. Versi `Any` compile dan mengiranya sebagai bukan malam, tanpa amaran. Versi method tidak compile (E0046) sehingga penulisnya menjawab soalan itu. Sebab itulah `malam` tidak diberi badan lalai.

Versi `Any` juga ada satu perangkap: dalam `for s in syif`, terlupa `as_ref()` tetap compile, dan kiraannya sentiasa 0. Lihat [Bab 5](#kembali-ke-jenis-asal-dengan-any).

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
impl TryFrom<i64> for Hari {
    type Error = String;
    fn try_from(n: i64) -> Result<Hari, String> {
        use Hari::*;
        [Isnin, Selasa, Rabu, Khamis, Jumaat, Sabtu, Ahad]
            .into_iter()
            .find(|h| *h as i64 == n)
            .ok_or_else(|| format!("hari mesti 1 hingga 7, bukan {n}"))
    }
}

impl Masa {
    fn hari(self) -> Hari {
        let n = self.0.div_euclid(24 * 60).rem_euclid(7) + 1;
        Hari::try_from(n).expect("rem_euclid(7) + 1 sentiasa 1 hingga 7")
    }
}
```

`Hari` ke `i64` ialah `as`, kerana ia sentiasa berjaya. Arah sebaliknya boleh gagal, jadi ia `TryFrom`.

`Masa` boleh negatif: `jam(Isnin, 0, 0) - Tempoh(1)` ialah Ahad 23:59. `div_euclid` membundar ke bawah, jadi `Masa(-1)` memberi Ahad. Dengan `/` dan `%` biasa, `-1 / 1440` ialah `0`, dan jawapannya menjadi Isnin.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.**

```rust,noplayground
trait Nilai {
    fn nilai() -> i32;
}
struct A;
struct B;
impl Nilai for A { fn nilai() -> i32 { 10 } }
impl Nilai for B { fn nilai() -> i32 { 32 } }

println!("{}", A::nilai() + <B as Nilai>::nilai());
```

<details><summary>Jawapan</summary>

`42`. `A::nilai()` dan `<A as Nilai>::nilai()` ialah perkara yang sama apabila hanya ada satu calon.
</details>

**2. Pilihan berganda.** Yang mana patut menjadi operator?

- A) `troli + kupon`  B) `Titik - Titik = Vektor`  C) `fail + baris` yang menulis ke cakera  D) `pengguna == kata_laluan`

<details><summary>Jawapan</summary>

**B.** Maknanya jelas, ia murah, dan ia tidak boleh gagal.
</details>

**3. Cari bug.** `fn lebih_mahal(a: f64, b: f64) -> f64 { if a < b { b } else { a } }` dipanggil dengan `a = NAN`.

<details><summary>Jawapan</summary>

`NAN < b` palsu, jadi `NaN` dipulangkan sebagai "lebih mahal". Tolak `NaN` lebih awal, atau guna `a.max(b)` yang mengabaikannya. Untuk wang, jangan guna `f64` langsung.
</details>

**4. Terangkan.** `trait Laporan: Debug`. Kenapa `impl Laporan for X` gagal walaupun badannya kosong?

<details><summary>Jawapan</summary>

`Debug` ialah syarat, bukan hadiah. `X` mesti melaksanakannya dahulu, dengan `derive` atau dengan tangan.
</details>

**5. Betulkan.** `let jumlah: Tempoh = senarai.iter().sum();` gagal, tetapi `impl Sum for Tempoh` sudah ada.

<details><summary>Jawapan</summary>

`iter()` memberi `&Tempoh`. Tambah `impl<'a> Sum<&'a Tempoh> for Tempoh`, atau tulis `senarai.iter().copied().sum()`.
</details>

**6. Senario.** Selepas `cargo update`, kod yang tidak disentuh gagal dengan E0034. Apa yang berlaku, dan bagaimana menghalangnya berulang?

<details><summary>Jawapan</summary>

Satu trait dalam skop mendapat method baharu yang sama nama dengan trait lain. Nyatakan trait-nya pada panggilan itu: `Trait::method(&x)`.
</details>

---

# 📌 Intipati

- Operator ialah trait. Yang anda **tidak** tulis sama penting dengan yang anda tulis.
- `Output` dan jenis di kanan boleh berbeza: `Masa - Masa = Tempoh`.
- `+` tidak memberi `+=`, `2 * t`, atau `sum()`. Setiap satu ialah `impl` sendiri.
- `a + b` memakan. `a < b` meminjam.
- `PartialOrd` boleh menjawab "tidak boleh dibandingkan". `!(a < b)` bukan `a >= b`.
- Supertrait ialah syarat, bukan pewarisan. Sejak 1.86, `dyn B` boleh menjadi `dyn A`.
- Method sendiri menang hanya apabila penerimanya sama. Dalam kod generik dan method lalai, trait yang menang.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Orphan Rule](orphan_rule.md) | **Seterusnya:** jenis atau trait itu bukan milik anda |
| [Trait System](trait_system.md) | `dyn`, blanket impl, associated type |
| [Derive](derive_guide.md) | `Ord`, `Hash` dan `Debug` tanpa menulisnya |
| [Wang](currency_handling_rust.md) | operator pada jenis yang menjaga setiap sen |
| [Tarikh & Zon Waktu](datetime_timezone.md) | `Masa` dan `Tempoh` yang sebenar |
| [Design Patterns](design_patterns.md) | newtype, strategy, command |

---

# 📋 Rujukan Pantas: Advanced Traits

```rust,ignore
impl Add for T            { type Output = T; fn add(self, r: T) -> T }
impl Add<U> for T         { type Output = V; fn add(self, r: U) -> V }
impl Add for &T           { type Output = T; fn add(self, r: &T) -> T }
impl AddAssign for T      { fn add_assign(&mut self, r: T) }
impl Neg for T            { type Output = T; fn neg(self) -> T }
impl Index<K> for T       { type Output = V; fn index(&self, k: K) -> &V }
impl IndexMut<K> for T    { fn index_mut(&mut self, k: K) -> &mut V }
impl Sum for T            { fn sum<I: Iterator<Item = T>>(i: I) -> T }
impl<'a> Sum<&'a T> for T { fn sum<I: Iterator<Item = &'a T>>(i: I) -> T }
impl PartialOrd for T     { fn partial_cmp(&self, r: &T) -> Option<Ordering> }
```

| Saya mahu… | Tulis |
|---|---|
| trait yang memerlukan trait lain | `trait B: A + C { … }` |
| satu nama untuk banyak bound | `trait N: A + B {}` dan `impl<T: A + B> N for T {}` |
| `dyn B` kepada `dyn A` | `let a: &dyn A = b;` |
| jenis asal daripada `Box<dyn B>` | `B: Any`, kemudian `(kotak.as_ref() as &dyn Any).downcast_ref::<T>()` |
| memilih method antara dua trait | `A::f(&x)`, `<X as A>::f(&x)` |
| menyusun `f64` | `v.sort_by(f64::total_cmp)` |

| Ralat | Maksud |
|---|---|
| E0368 | tiada `…Assign` |
| E0369 | tiada operator itu untuk jenis ini |
| E0277 | arah atau jenis kanan belum ditulis, atau supertrait belum dipenuhi |
| E0034 | dua trait, nama sama |
| E0790 | fungsi trait tanpa `self`; nyatakan jenisnya |
| E0594 | ada `Index`, tiada `IndexMut` |

---

*Jenis yang baik bukan yang boleh membuat segala-galanya. Ia yang menolak perkara yang tidak masuk akal.* 🦀
