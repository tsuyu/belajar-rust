# 🧬 Generics — Tulis Sekali, Guna untuk Banyak Jenis

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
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

> Bab ini rumah **canonical** untuk: parameter jenis (`<T>`, `<K, V>`), trait bound
> (`T: Trait`), klausa `where`, struct/enum/impl generic, `impl Trait` (parameter dan
> pulangan), monomorphization serta membaca ralat generic.
>
> Trait itu sendiri, associated type, static vs dynamic dispatch, object safety dan auto
> traits ada dalam [Trait System](trait_system.md); const generic dalam [Array](array.md);
> penukaran jenis dalam [Type Conversions](type_conversions.md); closure dan iterator dalam
> [Closures & Iterators](closures_iterators.md). Bab ini fokus pada cara menulis kod yang
> berfungsi untuk banyak jenis tanpa mengulang logik dan tanpa mengorbankan semakan jenis.

---

## 🎬 Senario: Satu Fungsi, Tiga Jenis, Satu Bug

Anda membina CLI laporan inventori untuk sebuah kedai. Laporan perlu mencari nilai
tertinggi daripada tiga bentuk data yang berbeza:

```text
harga produk      → i32
berat (kg)        → f64
nama produk       → &str  (tertinggi mengikut susunan abjad)
```

Anda tulis tiga fungsi berasingan: `tertinggi_i32`, `tertinggi_f64`, `tertinggi_str`.
Logiknya sama, tetapi disalin tiga kali. Apabila anda cuba menggantikannya dengan satu
`fn tertinggi<T>(senarai: &[T]) -> &T`, compiler berhenti:

```text
if x > besar {
     ^ no implementation for `&T > &T`
     = help: the trait `PartialOrd` is not implemented for `T`
```

Kemudian anda cuba menulis `struct Kotak<T>` untuk membungkus sebarang nilai, dan rakan
sepasukan memanggil `cetak_dua(vec![1, 2])` — compiler membalas bahawa `Vec<{integer}>`
tidak melaksanakan `Display`. Akhir sekali, anda mahu satu fungsi memulangkan iterator
nombor genap dengan `-> impl Iterator<Item = i32>`, tetapi satu cabang menggunakan
`filter` dan satu cabang menggunakan `map`. Compiler memberitahu kedua-dua cabang itu
mempunyai **jenis konkrit yang berbeza**.

Menjelang hujung bab ini, anda akan boleh:

- menerangkan kenapa generics Rust berbeza daripada fungsi PHP yang menerima apa-apa
  jenis;
- menulis fungsi, struct, enum dan `impl` generic dengan trait bound yang tepat;
- memilih antara `<T: Trait>`, `where`, `impl Trait` dan `dyn Trait`;
- membaca ralat generic seperti E0369, E0277, E0283 dan E0308; dan
- membina `Rak<T>` — struktur data generic dengan method yang hanya tersedia apabila
  jenis `T` memenuhi syarat.

## 🤔 Fikir Dulu

Cuba jawab dalam kepala sebelum membaca. Jawapan ada dalam bab ini dan dalam bahagian
runtuhan yang ditunjukkan.

1. Anda menulis `fn terbesar<T>(senarai: &[T]) -> &T` dan menggunakan `if x > besar`.
   Kenapa compiler tidak boleh terus membenarkannya sedangkan semua jenis yang anda
   rancang (nombor dan `&str`) boleh dibandingkan?
2. `i32` boleh dicetak dengan `{}`. Kenapa `Vec<i32>` tidak boleh dicetak dengan `{}`?
   Buat apa compiler perlukan trait bound pada `T`?
3. Apakah beza `fn f<T: Display>(a: T, b: T)` dengan
   `fn f(a: impl Display, b: impl Display)`? Bolehkah kedua-duanya dipanggil dengan jenis
   argumen yang berbeza?
4. Kenapa fungsi `fn nombor() -> impl Iterator<Item = i32>` tidak boleh memulangkan
   `filter` dalam satu cabang `if` dan `map` dalam cabang `else`, walaupun kedua-duanya
   melaksanakan `Iterator`?
5. Adakah kod generic membuat semakan jenis atau dynamic dispatch pada masa runtime?
   Apakah kos sebenar generics terhadap saiz binari?

<details>
<summary>💡 Petunjuk</summary>

1. Operator `>` hanya wujud untuk jenis yang melaksanakan `PartialOrd`. Compiler perlu
   bukti itu pada **tandatangan fungsi**, bukan pada tapak panggilan. Lihat BAB 3 dan
   Ralat 1.
2. `Display` ialah janji "ada format untuk manusia"; `Vec<T>` hanya melaksanakan `Debug`,
   bukan `Display`. Lihat BAB 3, BAB 4 dan Ralat 2.
3. Yang pertama mempunyai satu parameter jenis `T` (kedua-dua argumen mesti jenis yang sama);
   yang kedua mempunyai dua parameter generik tanpa nama (setiap argumen boleh jenis
   berbeza). Lihat BAB 5.
4. `impl Trait` dalam kedudukan pulangan mewakili **satu** jenis konkrit tersembunyi.
   `filter` dan `map` menghasilkan struct iterator yang berbeza. Lihat BAB 5, Ralat 5 dan
   🔬 Di Bawah Tabir.
5. Tiada semakan jenis runtime dan tiada overhead dispatch untuk generik biasa. Compiler
   menjana salinan konkrit untuk setiap jenis (*monomorphization*); kosnya pada saiz
   binari/masa kompil. Lihat 🔬 Di Bawah Tabir.
</details>

## 🗺️ Visual: Satu Definisi, Banyak Jenis Konkrit

```text
SATU DEFINISI GENERIC
  fn pertama<T>(senarai: &[T]) -> &T
        │
        ├── dipanggil dengan &[i32]     →  pertama::<i32>       (kod khusus)
        ├── dipanggil dengan &[&str]    →  pertama::<&str>      (kod khusus)
        └── dipanggil dengan &[Produk]  →  pertama::<Produk>    (kod khusus)
                                              │
                              compiler semak trait bound pada setiap instantiation

TRAIT BOUND MEMBUKA OPERASI
  fn terbesar<T: PartialOrd>(senarai: &[T]) -> &T
        └── x > besar dibenarkan kerana T: PartialOrd
  fn terbesar<T>(senarai: &[T]) -> &T
        └── error[E0369]: `>` cannot be applied to type `&T`

PULANGAN `impl Trait`
  fn nombor() -> impl Iterator<Item = i32>
        └── satu jenis konkrit tersembunyi; SEMUA cabang `return` mesti jenis yang SAMA
            cabang A: Filter<...>  ─┐
            cabang B: Map<...>     ─┴──► E0308: incompatible types
            penyelesaian: satukan jenis, atau pulangkan Box<dyn Iterator<Item = i32>>
```

## 🚗 Analogi: Acuan dan Resipi

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| Parameter jenis `<T>` | Ruang kosong "bahan: ___" dalam resipi | `fn pertama<T>(...)` |
| Trait bound `T: Display` | Syarat "bahan mesti boleh dipaparkan pada label" | `T: Display` |
| `where` | Senarai syarat yang ditulis di bawah tajuk resipi | `where T: Display + Clone` |
| Struct/enum generic | Kotak yang boleh diisi apa-apa bahan | `struct Kotak<T> { isi: T }` |
| `impl<T>` | Arahan untuk semua kotak | `impl<T> Kotak<T>` |
| `impl<T: Display>` | Arahan tambahan hanya untuk kotak yang labelnya boleh dicetak | `impl<T: Display> Kotak<T>` |
| `impl Trait` (parameter) | "Terima apa-apa bahan yang boleh dipaparkan" | `fn f(x: impl Display)` |
| `impl Trait` (pulangan) | "Saya pulangkan sesuatu yang boleh di-iterate; jenis tepat adalah rahsia saya" | `fn f() -> impl Iterator<Item = i32>` |
| Monomorphization | Dapur menghasilkan versi resipi khusus untuk setiap bahan | salinan `pertama::<i32>`, `pertama::<&str>` |
| Turbofish `::<i32>` | Menulis jenis bahan secara eksplisit pada pesanan | `buat::<String>()` |

> 🔍 Analogi acuan tidak bermaksud Rust menyimpan "objek generik" pada runtime. Sebaliknya,
> compiler menghasilkan kod konkrit untuk setiap gabungan jenis dan menyemak trait bound
> pada masa kompil. Jika anda mahu satu bekas yang boleh menyimpan pelbagai jenis konkrit
> bercampur, itu bidang `Box<dyn Trait>` — lihat [Trait System](trait_system.md).

---

## Peta Pembelajaran

```text
Bab 1   → Masalah: kod berulang untuk setiap jenis
Bab 2   → Fungsi generic <T>: inferens, turbofish, pinjaman
Bab 3   → Trait bound: T mesti "boleh buat sesuatu"; where & associated bound
Bab 4   → Struct & enum generic: impl, method bersyarat, data generic std
Bab 5   → impl Trait: parameter generik tanpa nama & pulangan opaque
Bab 6   → Membaca mesej error generic dengan sistematik
🔬      → Di Bawah Tabir: monomorphization, bound checking, impl Trait vs dyn
🧪      → Dari Salah ke Betul: 5 ralat sebenar
❓      → Apa Jadi Kalau…?
🏗️      → Makmal: Rak Inventori Generik (+ 🏆 Cabaran)
✅      → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan · 📋 Rujukan Pantas
```

---

# BAB 1: Masalah — Kod Berulang 🔁

PHP tidak kisah jenis, jadi satu fungsi boleh menerima apa sahaja:

```php
function terbesar(array $senarai) { return max($senarai); }
terbesar([1, 5, 3]);        // int
terbesar([1.5, 0.2]);       // float
```

Rust perlu tahu jenis setiap nilai. Tanpa generics, anda terpaksa menulis versi
berasingan untuk setiap jenis:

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

Dua fungsi, logik **sama**. Masalahnya bukan sekadar menaip dua kali:

- Pepijat yang dibetulkan dalam satu salinan mudah terlupa dalam salinan lain.
- Apabila anda perlukan `String`, `u64` atau struct `Produk`, anda menambah salinan
  ketiga, keempat dan kelima.
- Setiap salinan boleh menyimpang sedikit demi sedikit (contohnya satu versi mengendalikan
  senarai kosong, satu lagi tidak).

PHP menyelesaikan ini dengan memeriksa/menukar jenis pada runtime. Rust memilih jalan
berbeza: **satu definisi, tetapi setiap penggunaan mesti jelas jenis konkritnya dan
selamat secara jenis pada masa kompil**. Itulah generics.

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

```text
Baca tandatangan:

  fn pertama<T>(senarai: &[T]) -> &T
            ─┬─          ─┬──    ─┬─
             │            │       └── pulangkan pinjaman satu T
             │            └── terima pinjaman senarai T
             └── "fungsi ini ada parameter jenis bernama T"
```

## Cara `T` Ditentukan

Pemanggil biasanya **tidak** perlu menulis `T`. Compiler melihat argumen dan
menyimpulkan jenis konkrit:

- `pertama(&[10, 20, 30])` → `pertama::<i32>`
- `pertama(&["a", "b"])` → `pertama::<&str>`
- `pertama(&[1.5, 2.5])` → `pertama::<f64>`

Namun, setiap panggilan hanya memilih **satu** jenis untuk `T`. Anda tidak boleh
memanggil `pertama` dengan `i32` dan `&str` dalam panggilan yang sama. Jika compiler
tidak mempunyai cukup maklumat untuk menentukan `T`, anda boleh menyatakannya secara
eksplisit dengan sintaks *turbofish*:

```rust
fn buat<T: Default>() -> T {
    T::default()
}

fn main() {
    let a: i32 = buat();          // T disimpulkan daripada anotasi `let`
    let b = buat::<String>();     // T dinyatakan dengan turbofish
    println!("{a} {b:?}");
}
```

## Nama Parameter Jenis

`T` bukan kata kunci; ia hanya konvensyen. Nama lazim:

| Nama | Maksud lazim |
|---|---|
| `T`, `U` | Jenis umum (*type*) |
| `K`, `V` | Kunci dan nilai (contoh `HashMap<K, V>`) |
| `E` | Jenis ralat (contoh `Result<T, E>`) |
| `Item` | Jenis elemen iterator (sering sebagai nama parameter/associated type) |
| `const N: usize` | Nilai const pada peringkat jenis (lihat [Array](array.md)) |

## Pinjaman dan Senarai Kosong

Fungsi `pertama` meminjam `senarai` dan memulangkan rujukan kepada elemen di dalamnya.
Lifetime biasanya tidak perlu ditulis kerana peraturan elision, tetapi maksudnya adalah:
**rujukan yang dipulangkan tidak boleh hidup lebih lama daripada senarai**. Versi ini
juga menganggap senarai tidak kosong; `&senarai[0]` akan panic jika kosong. Versi yang
selamat menggunakan `Option`:

```rust
fn pertama_selamat<T>(senarai: &[T]) -> Option<&T> {
    senarai.first()
}

fn main() {
    println!("{:?}", pertama_selamat(&[10, 20]));
    let kosong: [u8; 0] = [];
    println!("{:?}", pertama_selamat(&kosong));
}
```

> 📝 **Penting:** Generics Rust **tiada kos runtime** untuk dispatch. Compiler membuat
> salinan khusus untuk setiap jenis yang digunakan (`pertama::<i32>`, `pertama::<&str>`,
> ...). Proses ini dipanggil *monomorphization*; butiran dan kos saiz binari ada dalam
> 🔬 Di Bawah Tabir.

---

# BAB 3: Trait Bound — "T Mesti Boleh..." 🔗

Cuba buat `terbesar` generic:

```rust,compile_fail,E0369,noplayground
fn terbesar<T>(senarai: &[T]) -> &T {
    let mut besar = &senarai[0];
    for x in senarai {
        if x > besar { besar = x; } // ❌ E0369: `>` tidak wujud untuk &T
    }
    besar
}
```

Compiler betul: bukan semua jenis boleh dibandingkan dengan `>`. Fungsi generic mesti
sah untuk **semua** jenis `T` yang dibenarkan oleh tandatangannya, bukan hanya jenis yang
anda fikirkan semasa menulis. Kita perlu **janji** bahawa `T` boleh dibanding — itulah
*trait bound*. Lihat output sebenar dalam **Ralat 1** di bahagian 🧪.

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

Trait bound ialah kontrak dua hala:

- **Pemanggil** hanya boleh menggunakan jenis yang melaksanakan trait itu.
- **Badan fungsi** boleh menggunakan operasi yang dijamin oleh trait itu, tanpa perlu
  tahu jenis konkrit.

## Trait Bound yang Selalu Digunakan

| Bound | Maksud | Membolehkan |
|---|---|---|
| `T: Display` | Boleh dicetak untuk pengguna | `println!("{}", x)` |
| `T: Debug` | Boleh dicetak untuk diagnostik | `println!("{:?}", x)` |
| `T: Clone` | Boleh disalin secara eksplisit | `x.clone()` |
| `T: Copy` | Disalin secara automatik (nombor, bool, char) | `let y = x;` tanpa move |
| `T: PartialEq` | Boleh banding sama | `x == y` |
| `T: Eq` | Kesamaan adalah hubungan setara penuh | digunakan sebagai kunci set/map bersama `Hash` |
| `T: PartialOrd` | Boleh banding besar/kecil; ada `None` untuk NaN | `x > y`, `x < y` |
| `T: Ord` | Susunan total | `.sort()`, `BTreeMap` |
| `T: Default` | Ada nilai lalai | `T::default()` |
| `T: Hash` | Boleh di-hash | kunci `HashMap`/`HashSet` |
| `T: Iterator<Item = U>` | Boleh di-iterate, menghasilkan `U` | `for x in iter`, `.next()` |
| `T: IntoIterator` | Boleh ditukar menjadi iterator | `for x in koleksi` |
| `T: FnMut(...)` | Boleh dipanggil berulang kali sambil mengubah state | callback/closure (`map`, `filter`) |
| `T: Send + Sync` | Selamat dihantar/dikongsi antara thread | `thread::spawn`, `Arc<Mutex<T>>` |
| `T: ?Sized` | `T` boleh menjadi jenis tidak bersaiz (slice, `str`, `dyn Trait`) | rujukan `&T`, `Box<T>` |

> 📝 **Jangan tambah bound sesuka hati.** Setiap bound mengecilkan set pemanggil yang
> sah. Tambah hanya trait yang benar-benar digunakan oleh badan fungsi. Jika anda tidak
> memanggil `.clone()`, jangan letak `T: Clone` "untuk berjaga-jaga".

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

`where` bukan jenis sintaks yang berbeza dari segi makna; ia hanya memindahkan senarai
syarat ke bawah tandatangan supaya tanda tangan kekal mudah dibaca. Gunakan `where`
apabila:

- terdapat tiga bound atau lebih;
- bound melibatkan **associated type** (contoh `I::Item: Display`);
- anda mempunyai beberapa parameter jenis dan mahu setiap syarat jelas.

Contoh bound yang menyentuh associated type:

```rust
use std::fmt::Display;

fn cetak_semua<I>(iter: I)
where
    I: IntoIterator,
    I::Item: Display,
{
    for x in iter {
        println!("{x}");
    }
}

fn main() {
    cetak_semua(vec![1, 2, 3]);
    cetak_semua(["a", "b"]);
}
```

```text
1
2
3
a
b
```

Di sini `I: IntoIterator` mengatakan `I` boleh dijadikan iterator, dan `I::Item: Display`
mengatakan **elemen** iterator itu boleh dicetak. Ini lebih tepat daripada meminta
`I: Iterator` jika anda hanya mahu `for x in iter` berfungsi.

---

## 🧠 Brain Teaser #1

Kenapa `cetak_dua(vec![1, 2])` gagal?

```rust,compile_fail,E0277,noplayground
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

`Vec<i32>` **tidak** melaksanakan `Display` (Rust tak tahu cara "cantik" untuk memaparkan
senarai kepada pengguna). Ia hanya ada `Debug`. Output sebenar bermula dengan:

```text
error[E0277]: `Vec<{integer}>` doesn't implement `std::fmt::Display`
```

Betulkan dengan menukar bound kepada `T: Debug` dan guna `{:?}`:

```rust
fn cetak_dua<T: std::fmt::Debug>(x: T) {
    println!("{:?} {:?}", x, x);
}

fn main() {
    cetak_dua(5);
    cetak_dua("hai");
    cetak_dua(vec![1, 2]);
}
```

Notis bahawa `i32` dan `&str` **juga** melaksanakan `Debug`, jadi versi ini masih
berfungsi untuk semua panggilan. Output diagnostik lengkap ada dalam **Ralat 2** di
bahagian 🧪.
</details>

---

# BAB 4: Struct & Enum Generic 📦

Anda **sudah** guna generics setiap hari:

```text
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

// Method khas hanya untuk Kotak<i32>
impl Kotak<i32> {
    fn gandakan(&self) -> i32 {
        self.isi * 2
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
    println!("Dua kali: {}", a.gandakan());
    let nombor: i32 = a.ambil();
    println!("{}", nombor);

    let p = Pasangan { kunci: "umur", nilai: 30 };
    println!("{:?}", p);

    let m: Mungkin<f64> = Mungkin::Ada(3.14);
    let t: Mungkin<f64> = Mungkin::Tiada;
    println!("{:?} {:?}", m, t);
}
```

> 📝 `impl<T> Kotak<T>` dibaca: *"untuk setiap jenis T, berikut method untuk Kotak<T>"*.
> `<T>` selepas `impl` mengisytiharkan T; `<T>` selepas `Kotak` menggunakannya. Tanpa
> `<T>` selepas `impl`, compiler akan menganggap `T` sebagai jenis konkrit yang tidak
> wujud dalam skop.

## Memahami Blok `impl` Generic

Tiga bentuk blok `impl` yang patut anda kenali:

```rust
struct Kotak<T> {
    isi: T,
}

// 1. Untuk SEMUA T
impl<T> Kotak<T> {
    fn baru(isi: T) -> Self { Kotak { isi } }
}

// 2. Hanya untuk T yang melaksanakan Display
impl<T: std::fmt::Display> Kotak<T> {
    fn label(&self) -> String { format!("[{}]", self.isi) }
}

// 3. Hanya untuk satu jenis konkrit
impl Kotak<String> {
    fn panjang(&self) -> usize { self.isi.len() }
}

fn main() {
    let a = Kotak::baru(7);
    let b = Kotak::baru(String::from("hai"));
    println!("{}", a.label());
    println!("{}", b.panjang());
}
```

| Blok | Bila method wujud | Contoh panggilan |
|---|---|---|
| `impl<T> Kotak<T>` | Untuk semua `Kotak<T>` | `Kotak::baru(7)`, `Kotak::baru("x")` |
| `impl<T: Display> Kotak<T>` | Hanya jika `T: Display` | `Kotak::baru(7).label()`; tidak untuk `Kotak::baru(vec![1])` |
| `impl Kotak<String>` | Hanya untuk `Kotak<String>` | `Kotak::baru(String::from("hai")).panjang()` |

Ini berbeza daripada "semua method ada tetapi gagal pada runtime". Jika bound tidak
dipenuhi, **method itu tidak wujud** untuk jenis tersebut dan compiler menolaknya pada
masa kompil. Inilah sebabnya `Kotak::baru(vec![1, 2]).label()` tidak boleh dipanggil:
`Vec<i32>` melaksanakan `Debug`, tetapi bukan `Display`.

## Jenis Generic dalam `std`

| Jenis | Parameter | Guna |
|---|---|---|
| `Vec<T>` | satu jenis elemen | senarai dinamik |
| `Option<T>` | satu jenis nilai | ada/tiada — lihat [Option & Result](option_result.md) |
| `Result<T, E>` | jenis nilai dan jenis ralat | berjaya/gagal — lihat [Error Handling](error_handling.md) |
| `HashMap<K, V>` | kunci dan nilai | peta hash — lihat [HashMap](hashmap.md) |
| `BTreeMap<K, V>` | kunci dan nilai | peta tersusun — lihat [Collections](collection.md) |
| `Rc<T>`, `Arc<T>` | satu jenis pemilik kongsi | pengiraan rujukan — lihat [Smart Pointers](smart_pointers.md) |
| `PhantomData<T>` | satu jenis "hantu" | menandakan parameter jenis — lihat [Trait System](trait_system.md) |
| `[T; N]` | jenis elemen dan `const N: usize` | array bersaiz tetap — lihat [Array](array.md) |

> 📝 Kita juga akan jumpa `impl<T, const N: usize>` apabila membincangkan array tetap
> dalam [Array](array.md). Parameter generic boleh berupa **jenis** (`T`), **lifetime**
> (`'a`) atau **nilai const** (`const N: usize`).

---

## 🧠 Brain Teaser #2

Apa output program ini, dan kenapa `b.papar()` tidak boleh dipanggil?

```rust
#[derive(Debug)]
struct Kotak<T> {
    isi: T,
}

impl<T> Kotak<T> {
    fn baru(isi: T) -> Self {
        Kotak { isi }
    }
}

impl<T: std::fmt::Display> Kotak<T> {
    fn papar(&self) -> String {
        format!("[{}]", self.isi)
    }
}

fn main() {
    let a = Kotak::baru(7);
    let b = Kotak::baru(vec![1, 2]);
    println!("{}", a.papar());
    println!("{:?}", b);
}
```

<details>
<summary>👀 Jawapan</summary>

```text
[7]
Kotak { isi: [1, 2] }
```

- `a` ialah `Kotak<i32>`; `i32: Display`, jadi `a.papar()` wujud dan menghasilkan `[7]`.
- `b` ialah `Kotak<Vec<i32>>`; `Vec<i32>` melaksanakan `Debug` tetapi **tidak**
  `Display`. Jadi `b.papar()` tidak wujud untuk jenis itu. `println!("{:?}", b)`
  berfungsi kerana `Kotak<T>` mempunyai `#[derive(Debug)]` dan `Vec<i32>: Debug`.

Ini bukan had runtime; ia adalah method bersyarat pada peringkat jenis. Jika anda mahu
`b` boleh dipaparkan dengan `{}`, pilih bound yang sesuai (`Debug` + `{:?}`) atau
laksanakan `Display` untuk jenis yang terlibat (tidak boleh untuk `Vec` kerana orphan
rule — lihat [Orphan Rule](orphan_rule.md)).
</details>

---

# BAB 5: `impl Trait` — Cara Ringkas ✂️

Untuk kes mudah, `impl Trait` lebih senang dibaca daripada `<T: Trait>`:

```rust
use std::fmt::Display;

// Dua tandatangan ini SAMA maksud:
fn cetak_a<T: Display>(x: T) { println!("{}", x); }
fn cetak_b(x: impl Display)   { println!("{}", x); }

// impl Trait sebagai JENIS PULANGAN — "saya pulangkan sesuatu yang boleh di-iterate i32"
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

## `impl Trait` sebagai Parameter

`fn cetak_b(x: impl Display)` sebenarnya ialah parameter generic tanpa nama. Compiler
menganggapnya seperti `fn cetak_b<T: Display>(x: T)`. Bezanya:

- Anda tidak boleh menamakan jenis itu di dalam badan fungsi.
- Anda tidak boleh menggunakan turbofish `cetak_b::<i32>(...)`.
- Setiap `impl Trait` parameter ialah parameter generic **berasingan**. Dua parameter
  `a: impl Display, b: impl Display` boleh menerima jenis berbeza.

Gunakan bentuk `<T: Trait>` apabila anda perlu:

- menyebut `T` lebih daripada sekali dalam tandatangan atau badan fungsi;
- memaksa dua argumen mempunyai jenis yang **sama** (`fn f<T: Display>(a: T, b: T)`);
- menggunakan turbofish atau `where` dengan associated type.

## `impl Trait` sebagai Jenis Pulangan

`-> impl Trait` ialah **opaque type**: pemanggil hanya tahu bahawa nilai yang dipulangkan
melaksanakan `Trait` (dan associated type yang dinyatakan), tetapi tidak tahu jenis
konkritnya. Compiler tetap tahu jenis konkrit itu dan tidak menggunakan vtable.

Peraturan penting: **semua laluan `return` mesti menghasilkan jenis konkrit yang sama.**
Ini bermakna fungsi berikut tidak compile:

```rust,compile_fail,E0308,noplayground
fn nombor(naik: bool) -> impl Iterator<Item = i32> {
    if naik {
        (0..5).filter(|n| n % 2 == 0) // jenis: Filter<...>
    } else {
        (0..5).map(|n| n * 2)         // jenis: Map<...> — BERBEZA
    }
}
```

Walaupun `Filter` dan `Map` kedua-duanya melaksanakan `Iterator`, mereka ialah struct
berbeza. Anda perlu memilih salah satu:

1. **Satukan jenis** dalam kedua-dua cabang (contohnya guna `filter_map` atau `chain`
   untuk menghasilkan jenis yang sama).
2. **Pulangkan `Box<dyn Iterator<Item = i32>>`** — membolehkan jenis konkrit berbeza
   di sebalik trait object, dengan kos alokasi heap dan dynamic dispatch.
3. Gunakan `enum` sendiri dengan dua varian yang melaksanakan `Iterator` (jarang perlu).

## Jadual Pilihan

| Gunakan | Bila |
|---|---|
| `x: impl Trait` | Parameter mudah, satu bound, jenis tidak perlu disebut |
| `<T: Trait>` | Perlu sebut `T` lebih sekali (contoh: dua parameter jenis SAMA) |
| `where` | Bound panjang, banyak parameter, atau associated type bound |
| `-> impl Trait` | Pulangkan iterator/closure tanpa tulis jenis panjang; satu jenis konkrit tersembunyi |
| `Box<dyn Trait>` | Senarai campuran jenis berbeza, atau perlu pulangkan cabang `if/else` dengan jenis iterator berbeza — lihat [Trait System](trait_system.md) |
| `impl<T> ...` | Struct/enum/impl generic yang mempunyai parameter jenis |

---

## 🧠 Brain Teaser #3

Antara panggilan A–D, yang mana compile?

```rust,compile_fail,E0308,noplayground
use std::fmt::Display;

fn sama<T: Display>(a: T, b: T) {}
fn bebas(a: impl Display, b: impl Display) {}

fn main() {
    sama(1, 2);        // A
    sama(1, "dua");    // B
    bebas(1, "dua");   // C
    bebas(1, 2);       // D
}
```

<details>
<summary>👀 Jawapan</summary>

**A, C dan D compile; B gagal.**

- **A** `sama(1, 2)` → `T = i32`; kedua-dua argumen sama jenis. ✔
- **B** `sama(1, "dua")` → `T` mesti satu jenis, tetapi argumen pertama `i32` dan kedua
  `&str`. Compiler memberi E0308 *mismatched types*. ✘
- **C** `bebas(1, "dua")` → setiap `impl Display` ialah parameter generic berasingan, jadi
  yang pertama `i32` dan yang kedua `&str`. ✔
- **D** `bebas(1, 2)` → dibenarkan; parameter generic berasingan boleh kebetulan
  diinstantiate dengan jenis yang sama (`i32`). ✔

**Kunci:** `impl Trait` parameter menyembunyikan nama parameter jenis, bukan
menggabungkan semua parameter menjadi satu jenis.
</details>

---

# BAB 6: Membaca Mesej Error Generic 🔎

Error generic nampak menakutkan, tetapi coraknya hampir sentiasa sama:
**"jenis X tiada trait Y"** atau **"jenis tidak dapat disimpulkan"**. Anda tidak perlu
menghafal semua kod ralat; ikut langkah ini:

1. **Cari jenis dan trait dalam mesej.** Contoh:
   - `Vec<{integer}>` tidak melaksanakan `Display`;
   - `Pekerja: Clone` tidak dipenuhi;
   - operator `>` tidak boleh digunakan pada `&T`.
2. **Cari dari mana syarat itu datang.** Diagnostic biasanya menunjukkan:
   - `note: required by a bound in 'cetak_dua'` → bound pada definisi fungsi;
   - `help: consider annotating 'Pekerja' with #[derive(Clone)]` → jenis konkrit
     kekurangan trait;
   - `help: consider restricting type parameter 'T' with trait 'PartialOrd'` → bound
     hilang pada parameter generic.
3. **Tentukan pembetulan yang betul untuk reka bentuk anda:**
   - Fungsi generic perlukan operasi? Tambah bound pada parameter (`T: PartialOrd`).
   - Jenis konkrit anda perlukan trait? `#[derive(Clone)]`, `#[derive(Debug)]`, atau
     `impl` manual (lihat [Derive Guide](derive_guide.md)).
   - Bound terlalu luas untuk apa yang sebenarnya perlu? Tukar `Display` kepada `Debug`
     atau ubah cara cetak.
   - Jenis tidak dapat ditentukan? Beri anotasi jenis atau turbofish.
   - `impl Trait` pulangan mempunyai cabang berbeza? Satukan jenis atau `Box<dyn ...>`.
4. **Jalankan semula dan baca nota seterusnya.** Jangan tampal `#[allow(...)]` atau
   tambah derive secara rawak tanpa memahami jenis/trait yang terlibat.

Peta ralat yang akan anda lihat dalam bahagian 🧪:

| Kod | Mesej ringkas | Punca lazim | Pembetulan |
|---|---|---|---|
| E0369 | `binary operation > cannot be applied to &T` | Bound `PartialOrd` (atau `Ord`) tiada | Tambah `T: PartialOrd` pada fungsi/`where` |
| E0277 | `Vec<{integer}> doesn't implement Display` | Bound `T: Display` terlalu ketat untuk jenis yang dihantar | Guna `Debug`, atau tukar apa yang dicetak |
| E0277 | `the trait bound Pekerja: Clone is not satisfied` | Jenis konkrit tiada `Clone` | `#[derive(Clone)]` atau `impl Clone` |
| E0283 | `type annotations needed` | Compiler tidak tahu jenis `T` yang mana hendak dipilih | Anotasi `let x: i32` atau `buat::<i32>()` |
| E0308 | `if and else have incompatible types` pada `impl Iterator` | Dua cabang memulangkan jenis iterator konkrit berbeza | Satukan jenis atau `Box<dyn Iterator<...>>` |

Jika masih keliru, `rustc --explain E0277` memberi penerangan penuh. Lihat juga
[Debugging Guide](debugging_guide.md) untuk membaca diagnostik dengan lebih sistematik.

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Masa kompil** | Parameter jenis `T` wujud sebagai "nama sementara" dalam definisi generic |
| **Masa kompil** | Badan fungsi disemak terhadap **bound** sahaja; operasi tanpa bound ditolak |
| **Masa kompil** | Setiap tapak panggilan menentukan jenis konkrit dan menyemak bound pada jenis itu |
| **Masa kompil** | Monomorphization menjana salinan kod konkrit untuk setiap jenis yang digunakan |
| **Masa kompil** | `impl Trait` parameter ialah parameter generic tanpa nama; `impl Trait` pulangan ialah opaque type |
| **Masa runtime** | Tiada semakan jenis generic dan tiada vtable untuk kod generic biasa |
| **Masa runtime** | `dyn Trait` menggunakan fat pointer + vtable + dynamic dispatch (berbeza daripada generics) |

## 1. Monomorphization

Fungsi generic bukan "satu fungsi yang menerima apa-apa jenis" pada runtime. Ia adalah
acuan yang compiler gunakan untuk menjana kod khusus. Anggaran mudah:

```text
fn pertama<T>(senarai: &[T]) -> &T { &senarai[0] }

pertama(&[1_i32, 2])       →  salinan khusus untuk i32
pertama(&["a", "b"])       →  salinan khusus untuk &str
pertama(&[Produk, Produk]) →  salinan khusus untuk Produk
```

Kesannya:

- **Tiada kos runtime** untuk semakan jenis atau pemilihan method; panggilan boleh
  di-inline seperti fungsi biasa.
- **Saiz binari/masa kompil bertambah** jika banyak jenis digunakan dengan fungsi
  generic besar — kod yang sama disalin untuk setiap jenis.
- Dalam Rust, proses ini biasanya dipanggil *monomorphization* dan berlaku pada peringkat
  MIR/codegen. Generic dari crate lain memerlukan metadata (MIR/generic IR) supaya
  instantiation boleh berlaku dalam crate pemanggil.

Anda boleh melihat nama jenis konkrit yang dipilih oleh compiler:

```rust
fn nama<T>() -> &'static str {
    std::any::type_name::<T>()
}

fn main() {
    println!("{}", nama::<i32>());
    println!("{}", nama::<String>());
    println!("{}", nama::<Vec<u8>>());
}
```

```text
i32
alloc::string::String
alloc::vec::Vec<u8>
```

Output di atas ialah output sebenar rustc 1.100.1, edition 2024. Nama penuh `alloc::...`
menunjukkan jenis sebenar dalam crate `alloc`; format `type_name` tidak dijamin stabil
antara versi compiler, jadi jangan gunakannya untuk logik program.

## 2. Semakan Bound pada Definisi vs Tapak Panggilan

Dua semakan berasingan berlaku:

1. **Dalam badan fungsi generic:** compiler hanya tahu `T` melaksanakan trait yang
   dinyatakan. Jika badan menggunakan `x > besar`, compiler memerlukan `T: PartialOrd`
   (atau `Ord`). Jika badan memanggil `x.clone()`, compiler memerlukan `T: Clone`.
2. **Pada tapak panggilan:** compiler menentukan jenis konkrit `T` dan menyemak sama ada
   jenis itu melaksanakan semua bound. Jika tidak, anda mendapat E0277/ E0369.

Sebab itu ralat boleh muncul dalam dua bentuk:

- pada **definisi** fungsi ("`>` cannot be applied to type `&T`") — bound kurang pada
  parameter generic;
- pada **panggilan** fungsi ("`Vec<{integer}>` doesn't implement `Display`") — jenis
  konkrit yang dihantar tidak memenuhi bound yang sudah ditulis.

## 3. `impl Trait`: Opaque Type vs Trait Object

| Ciri | `-> impl Trait` | `-> Box<dyn Trait>` |
|---|---|---|
| Jenis konkrit | Satu jenis tersembunyi, ditentukan compiler | Sebarang jenis yang melaksanakan trait, dipilih pada runtime |
| Cabang `if/else` berbeza | Tidak dibenarkan (E0308) | Dibenarkan |
| Dispatch | Statik (monomorphized), tiada vtable | Dinamik melalui vtable |
| Alokasi | Biasanya tiada alokasi tambahan | `Box` mengalokasikan di heap |
| Saiz jenis dalam API | Opaque; pemanggil tidak dapat menamakan jenis | Saiz pointer tetap (`Box`) |
| Koleksi heterogen | Tidak (satu jenis tersembunyi) | Ya (`Vec<Box<dyn Trait>>`) |

Kedua-duanya berguna. Gunakan `impl Trait` untuk "satu jenis yang saya tidak mahu
dedahkan" (contoh iterator/closure). Gunakan `Box<dyn Trait>` apabila anda benar-benar
perlukan kepelbagaian jenis pada runtime atau API yang stabil tanpa mendedahkan jenis
konkrit. Perbandingan penuh ada dalam [Trait System](trait_system.md).

## 4. Parameter Lain: Lifetime, Const, dan `Sized`

- **Lifetime** (`<'a>`) ialah parameter generic yang menyatakan hubungan pinjaman;
  biasanya dielidkan dalam tandatangan biasa. Lihat [References & Lifetimes](references_lifetimes.md).
- **Const generic** (`const N: usize`) membolehkan jenis bergantung pada nilai const,
  contohnya `[T; N]` dan `struct Buffer<T, const N: usize>`. Lihat [Array](array.md).
- Secara lalai, parameter jenis `T` mempunyai bound tersirat `T: Sized`. Itulah sebabnya
  anda menulis `&T`, `&str` atau `Box<T>` apabila tidak mahu saiz jenis diketahui. Untuk
  menerima jenis unsized secara langsung dalam parameter generic, gunakan `T: ?Sized`:

```rust
fn cetak_str<T: std::fmt::Display + ?Sized>(x: &T) {
    println!("{x}");
}

fn main() {
    cetak_str("hai");
    cetak_str(&String::from("dunia"));
}
```

> 📝 `impl Trait` parameter ialah generics statik; `dyn Trait` ialah trait object
> dinamik. Jangan anggap `impl Trait` sebagai "dynamic typing" atau "tanpa semakan
> jenis". Semua semakan masih berlaku pada masa kompil.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Generic

Output ralat compile di bawah ialah **output sebenar** `cargo check` dengan rustc 1.100.1,
edition 2024, pada Windows. Setiap contoh diambil daripada fail `src\bin\...` dalam projek
ujian `gen_scratch`; laluan mesin pengguna tidak dipaparkan.

Cara membaca diagnostik generic:

```text
error[E0277]: ringkasan jenis + trait    ← jenis apa, trait apa
 --> src\bin\fail.rs:10:15                ← di mana masalah dikesan
   |
10 |     panggilan(...);
   |     --------- ^^^^ trait tidak dilaksanakan
   |
note: required by a bound in `fungsi`     ← dari mana bound datang
  --> src\bin\fail.rs:3:17
   |
 3 | fn fungsi<T: Trait>(x: T) {
   |              ^^^^^ required by this bound
```

Untuk penerangan lanjut: `rustc --explain E0277`, `--explain E0369`, dan sebagainya.

## Ralat 1: E0369 — `>` tidak boleh digunakan pada `&T` (tiada bound `PartialOrd`)

```rust,compile_fail,E0369
fn terbesar<T>(senarai: &[T]) -> &T {
    let mut besar = &senarai[0];
    for x in senarai {
        if x > besar {
            besar = x;
        }
    }
    besar
}

fn main() {
    println!("{}", terbesar(&[1, 5, 3]));
}
```

```text
error[E0369]: binary operation `>` cannot be applied to type `&T`
 --> src\bin\e_bound.rs:4:14
  |
4 |         if x > besar {
  |            - ^ ----- &T
  |            |
  |            &T
  |
help: consider restricting type parameter `T` with trait `PartialOrd`
  |
1 | fn terbesar<T: std::cmp::PartialOrd>(senarai: &[T]) -> &T {
  |              ++++++++++++++++++++++

For more information about this error, try `rustc --explain E0369`.
error: could not compile `gen_scratch` (bin "e_bound") due to 1 previous error
```

**Kenapa:** Di dalam fungsi generic, compiler tidak boleh menganggap `T` mempunyai `>`.
Operator `>` ialah sebahagian daripada trait `PartialOrd` (dan `Ord`); tanpa bound itu,
badan fungsi tidak sah untuk semua `T`.

**Betulkan:** tambah bound `PartialOrd` pada parameter jenis. Anda juga boleh menggunakan
`Ord` jika jenis anda mempunyai susunan total (contohnya `i32`, `&str`); `PartialOrd`
adalah syarat minimum untuk `>`.

```rust
fn terbesar<T: PartialOrd>(senarai: &[T]) -> &T {
    let mut besar = &senarai[0];
    for x in senarai {
        if x > besar {
            besar = x;
        }
    }
    besar
}

fn main() {
    println!("{}", terbesar(&[1, 5, 3]));          // 5
    println!("{}", terbesar(&[1.5, 0.2]));         // 1.5
    println!("{}", terbesar(&["epal", "zaitun"])); // zaitun
}
```

```text
5
1.5
zaitun
```

**Prinsip:** setiap operasi dalam badan generic memerlukan trait bound yang sepadan:
`>`/`<` → `PartialOrd`; `+` → `Add`; `==` → `PartialEq`; `.clone()` → `Clone`;
`.to_string()`/`{}` → `Display`. Untuk lebih lanjut, lihat BAB 3 dan
[Advanced Traits](advanced_traits.md) untuk operator overloading.

## Ralat 2: E0277 — `Vec<{integer}>` tidak melaksanakan `Display`

```rust,compile_fail,E0277
use std::fmt::Display;

fn cetak_dua<T: Display>(x: T) {
    println!("{} {}", x, x);
}

fn main() {
    cetak_dua(5);
    cetak_dua("hai");
    cetak_dua(vec![1, 2]);
}
```

```text
error[E0277]: `Vec<{integer}>` doesn't implement `std::fmt::Display`
  --> src\bin\e_display.rs:10:15
   |
10 |     cetak_dua(vec![1, 2]);
   |     --------- ^^^^^^^^^^ the trait `std::fmt::Display` is not implemented for `Vec<{integer}>`
   |     |
   |     required by a bound introduced by this call
   |
note: required by a bound in `cetak_dua`
  --> src\bin\e_display.rs:3:17
   |
 3 | fn cetak_dua<T: Display>(x: T) {
   |                 ^^^^^^^ required by this bound in `cetak_dua`

For more information about this error, try `rustc --explain E0277`.
error: could not compile `gen_scratch` (bin "e_display") due to 1 previous error
```

**Kenapa:** `cetak_dua` meminta `T: Display`, tetapi `Vec<i32>` tidak melaksanakan
`Display`. Vec hanya melaksanakan `Debug`. Compiler menunjukkan dua perkara berguna:
jenis konkrit (`Vec<{integer}>`) tidak mempunyai trait, dan bound itu datang daripada
tandatangan `cetak_dua` pada baris 3.

**Betulkan:** jika fungsi hanya perlu mencetak untuk diagnostik, tukar bound kepada
`Debug` dan guna `{:?}`:

```rust
fn cetak_dua<T: std::fmt::Debug>(x: T) {
    println!("{:?} {:?}", x, x);
}

fn main() {
    cetak_dua(5);
    cetak_dua("hai");
    cetak_dua(vec![1, 2]);
}
```

```text
5 5
"hai" "hai"
[1, 2] [1, 2]
```

Jika anda benar-benar perlu mencetak senarai untuk pengguna, terima slice dan cetak
elemen satu per satu (atau tukar senarai kepada `String` sebelum memanggil fungsi):

```rust
fn cetak_senarai<T: std::fmt::Display>(senarai: &[T]) {
    for (i, item) in senarai.iter().enumerate() {
        if i > 0 { print!(", "); }
        print!("{item}");
    }
    println!();
}

fn main() {
    cetak_senarai(&[1, 2, 3]);
}
```

**Prinsip:** bound bukan hiasan; ia menyatakan operasi yang **benar-benar** diperlukan
oleh badan fungsi. Jangan minta `Display` "kerana semua orang guna `println!`" jika
`Debug` atau `IntoIterator` sudah cukup.

---

## Ralat 3: E0277 — jenis konkrit `Pekerja` tiada `Clone`

```rust,compile_fail,E0277
#[derive(Debug)]
struct Pekerja {
    nama: String,
}

fn salin_dua<T: Clone>(x: T) -> (T, T) {
    (x.clone(), x)
}

fn main() {
    let p = Pekerja {
        nama: String::from("Ali"),
    };
    let (a, b) = salin_dua(p);
    println!("{:?} {:?}", a, b);
}
```

```text
error[E0277]: the trait bound `Pekerja: Clone` is not satisfied
  --> src\bin\e_clone.rs:14:28
   |
14 |     let (a, b) = salin_dua(p);
   |                  --------- ^ the trait `Clone` is not implemented for `Pekerja`
   |                  |
   |                  required by a bound introduced by this call
   |
note: required by a bound in `salin_dua`
  --> src\bin\e_clone.rs:6:17
   |
 6 | fn salin_dua<T: Clone>(x: T) -> (T, T) {
   |                 ^^^^^ required by this bound in `salin_dua`
help: consider annotating `Pekerja` with `#[derive(Clone)]`
   |
 2 + #[derive(Clone)]
 3 | struct Pekerja {
   |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `gen_scratch` (bin "e_clone") due to 1 previous error
```

**Kenapa:** Fungsi `salin_dua` meminta `T: Clone`; `Pekerja` hanya mempunyai `Debug`.
Apabila `salin_dua(p)` dipanggil, compiler cuba membuktikan `Pekerja: Clone` dan gagal.
Notis bahawa diagnostic ini menunjuk **dua tempat**: tapak panggilan (baris 14) dan bound
pada definisi generik (baris 6). Compiler juga mencadangkan pembetulan yang tepat.

**Betulkan:** tambah `Clone` pada jenis konkrit. Anda tidak perlu menukar fungsi generic
kerana API fungsi itu sudah betul.

```rust
#[derive(Debug, Clone)]
struct Pekerja {
    nama: String,
}

fn salin_dua<T: Clone>(x: T) -> (T, T) {
    (x.clone(), x)
}

fn main() {
    let p = Pekerja {
        nama: String::from("Ali"),
    };
    let (a, b) = salin_dua(p);
    println!("{} / {}", a.nama, b.nama);
}
```

```text
Ali / Ali
```

**Prinsip:** apabila mesej berbunyi `the trait bound Jenis: Trait is not satisfied`,
tanya sama ada **jenis konkrit** patut melaksanakan trait itu, atau **fungsi generic**
meminta trait yang tidak perlu. Di sini `Clone` memang diperlukan oleh `x.clone()`, jadi
`#[derive(Clone)]` jawapannya. Lihat [Derive Guide](derive_guide.md).

## Ralat 4: E0283 — compiler tidak tahu jenis `T` yang mana

```rust,compile_fail,E0283
fn buat<T: Default>() -> T {
    T::default()
}

fn main() {
    let x = buat();
    println!("{:?}", x);
}
```

```text
error[E0283]: type annotations needed
 --> src\bin\e_infer.rs:6:9
  |
6 |     let x = buat();
  |         ^   ------ type must be known at this point
  |
  = note: the type must implement `Default`
note: required by a bound in `buat`
 --> src\bin\e_infer.rs:1:12
  |
1 | fn buat<T: Default>() -> T {
  |            ^^^^^^^ required by this bound in `buat`
help: consider giving `x` an explicit type
  |
6 |     let x: /* Type */ = buat();
  |          ++++++++++++

For more information about this error, try `rustc --explain E0283`.
error: could not compile `gen_scratch` (bin "e_infer") due to 1 previous error
```

**Kenapa:** Banyak jenis dalam `std` melaksanakan `Default` (`i32`, `String`, `bool`,
`Vec<T>`, ...). `println!("{:?}", x)` hanya memberitahu compiler bahawa `x` mesti
melaksanakan `Debug`; ia tidak memilih satu jenis konkrit. Jadi `T` kekal tidak jelas
dan compiler meminta anotasi.

**Betulkan:** beri compiler satu petunjuk jenis — sama ada pada pemboleh ubah atau melalui
turbofish:

```rust
fn buat<T: Default>() -> T {
    T::default()
}

fn main() {
    let x: i32 = buat();          // T disimpulkan daripada anotasi
    let y = buat::<String>();     // T dinyatakan dengan turbofish
    println!("{x} {y:?}");
}
```

```text
0 ""
```

**Prinsip:** generics tidak "meneka" jenis secara runtime. Jika tiada konteks yang cukup
untuk inferens, nyatakan jenis secara eksplisit. Ini kerap berlaku dengan
`Default::default()`, `Iterator::collect()`, `str::parse()` dan `Option::None`.

## Ralat 5: E0308 — dua cabang `impl Iterator` mempunyai jenis berbeza

```rust,compile_fail,E0308
fn nombor(naik: bool) -> impl Iterator<Item = i32> {
    if naik {
        (0..5).filter(|n| n % 2 == 0)
    } else {
        (0..5).map(|n| n * 2)
    }
}

fn main() {
    println!("{:?}", nombor(true).collect::<Vec<_>>());
}
```

```text
error[E0308]: `if` and `else` have incompatible types
 --> src\bin\e_opaque.rs:5:9
  |
2 | /     if naik {
3 | |         (0..5).filter(|n| n % 2 == 0)
  | |         -----------------------------
  | |         |             |
  | |         |             the expected closure
  | |         expected because of this
4 | |     } else {
5 | |         (0..5).map(|n| n * 2)
  | |         ^^^^^^^^^^^^^^^^^^^^^ expected `Filter<Range<{integer}>, {closure@...}>`, found `Map<Range<{integer}>, {closure@...}>`
6 | |     }
  | |_____- `if` and `else` have incompatible types
  |
  = note: expected struct `Filter<std::ops::Range<{integer}>, {closure@src\bin\e_opaque.rs:3:23: 3:26}>`
             found struct `Map<std::ops::Range<{integer}>, {closure@src\bin\e_opaque.rs:5:20: 5:23}>`
help: you could change the return type to be a boxed trait object
  |
1 - fn nombor(naik: bool) -> impl Iterator<Item = i32> {
1 + fn nombor(naik: bool) -> Box<dyn Iterator<Item = i32>> {
  |
help: if you change the return type to expect trait objects, box the returned expressions
  |
3 ~         Box::new((0..5).filter(|n| n % 2 == 0))
4 |     } else {
5 ~         Box::new((0..5).map(|n| n * 2))
  |

For more information about this error, try `rustc --explain E0308`.
error: could not compile `gen_scratch` (bin "e_opaque") due to 1 previous error
```

**Kenapa:** `-> impl Iterator<Item = i32>` bermaksud fungsi memulangkan **satu** jenis
konkrit tersembunyi. Compiler memilih jenis cabang pertama (`Filter<Range<...>, ...>`)
sebagai jenis opaque itu, kemudian mendapati cabang `else` menghasilkan `Map<Range<...>,
...>` — struct berbeza. Walaupun kedua-duanya melaksanakan `Iterator`, `impl Trait` tidak
membenarkan dua jenis berbeza sebagai nilai pulangan yang sama.

**Betulkan:** jika anda benar-benar perlukan dua jenis iterator berbeza, gunakan trait
object `Box<dyn Iterator<Item = i32>>` (seperti dicadangkan compiler):

```rust
fn nombor(naik: bool) -> Box<dyn Iterator<Item = i32>> {
    if naik {
        Box::new((0..5).filter(|n| n % 2 == 0))
    } else {
        Box::new((0..5).map(|n| n * 2))
    }
}

fn main() {
    println!("{:?}", nombor(true).collect::<Vec<_>>());
    println!("{:?}", nombor(false).collect::<Vec<_>>());
}
```

```text
[0, 2, 4]
[0, 2, 4, 6, 8]
```

Alternatif tanpa alokasi heap ialah menyatukan kedua-dua cabang kepada satu jenis iterator
(contohnya guna `filter_map` dengan closure yang memeriksa `naik`). Jika anda memilih
`Box<dyn Iterator>`, anda menerima dynamic dispatch dan satu alokasi heap; itu harga
untuk kepelbagaian jenis pada runtime. Lihat [Trait System](trait_system.md) untuk
perbandingan static vs dynamic dispatch.

**Prinsip:** `-> impl Trait` adalah *opaque type*, bukan "apa-apa jenis yang melaksanakan
Trait". Semua laluan `return` mesti menghasilkan satu jenis konkrit yang sama. Gunakan
`Box<dyn Trait>` hanya bila anda benar-benar perlukan lebih daripada satu jenis.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …lupa bound `PartialOrd` semasa guna `>` dalam fungsi generic | E0369: `binary operation > cannot be applied to type &T` | Tambah `T: PartialOrd` (atau `Ord`) pada fungsi/`where` |
| …minta `T: Display` lalu hantar `Vec<i32>` | E0277: `Vec<{integer}>` tidak melaksanakan `Display` | Guna `T: Debug` + `{:?}`, atau cetak elemen satu per satu |
| …hantar struct `Pekerja` kepada fungsi `T: Clone` tanpa `#[derive(Clone)]` | E0277: `the trait bound Pekerja: Clone is not satisfied` | Tambah `#[derive(Clone)]` atau `impl Clone` pada `Pekerja` |
| …panggil `buat()` di mana `T` hanya diketahui sebagai "sesuatu yang Debug" | E0283: `type annotations needed` | Beri anotasi `let x: i32 = buat();` atau guna `buat::<i32>()` |
| …pulangkan `filter` dalam satu cabang dan `map` dalam cabang lain dengan `-> impl Iterator` | E0308: `if` dan `else` mempunyai jenis tidak serasi | Satukan jenis iterator, atau pulangkan `Box<dyn Iterator<Item = ...>>` |
| …andaikan dua parameter `impl Display` mesti jenis yang sama | Setiap `impl Trait` parameter ialah generic berasingan; jenis boleh berbeza | Guna `fn f<T: Display>(a: T, b: T)` untuk memaksa satu jenis |
| …letak `println!("{}", self.isi)` dalam `impl<T> Kotak<T>` tanpa bound | E0277: `T` tidak melaksanakan `Display` | Pindahkan method ke `impl<T: Display> Kotak<T>` |
| …tulis `impl Kotak<T>` tanpa `<T>` selepas `impl` | Compiler tidak mengenali `T`; ia bukan jenis konkrit dalam skop | Tulis `impl<T> Kotak<T>`; `<T>` mengisytiharkan parameter |
| …ingin satu `Vec` menyimpan `i32` dan `String` bercampur menggunakan generic | Generics memilih satu jenis konkrit bagi setiap instantiation | Guna `Vec<Box<dyn Trait>>` (trait object); lihat [Trait System](trait_system.md) |
| …bimbang generic code perlahan pada runtime | Tiada semakan jenis/vtable untuk generics biasa; compiler monomorphize | Kos sebenar ialah saiz binari/masa kompil jika banyak jenis digunakan |
| …panggil `T::default()` tanpa bound `Default` | Compiler menolak: `default` tidak wujud untuk parameter jenis `T` | Tambah `T: Default` atau `where T: Default` |
| …gunakan `T` sebagai jenis yang tidak bersaiz (contoh `str`) | Parameter jenis lalai `Sized`; `T = str` ditolak | Guna `&T`/`&str`, atau `T: ?Sized` dengan rujukan |

---

# 🏗️ Makmal: Rak Inventori Generik

> 🎯 **Objektif:** bina struktur data `Rak<T>` yang boleh menyimpan sebarang jenis, dengan
> method tanpa syarat, method bersyarat (`Display`, `PartialOrd + Copy`, `PartialEq`),
> fungsi generic dengan `where`, dan iterator `impl Trait`.
> Hanya `std`; tiada crate luar.

**Kontrak:**

| Bahagian | Peraturan |
|---|---|
| `Rak<T>` | Struct `pub`/biasa dengan satu medan `item: Vec<T>`; `Rak::baru()` bermula kosong |
| `simpan` | Menambah item ke hujung senarai |
| `bilangan`, `kosong` | Bilangan item dan sama ada rak kosong |
| `muat` | Mengambil item terakhir (LIFO) dan memulangkan `Option<T>`; `None` jika kosong |
| `impl<T: Display>` | `ringkasan()` memulangkan `"Rak (N item): a, b, c"`; `papar()` mencetaknya |
| `impl<T: PartialOrd + Copy>` | `terbesar()`, `terkecil()` memulangkan `Option<T>`; `None` jika kosong |
| `impl<T: PartialEq>` | `mengandungi(&T) -> bool` menyemak kehadiran nilai |
| `label_dua<T, U>` | `where T: Display, U: Debug`; pulangkan `"a / b"` dengan format `"{a} / {b:?}"` |
| `nombor_genap(had)` | `-> impl Iterator<Item = i32>`; menghasilkan `0, 2, 4, ...` kurang daripada `had` |
| Ujian | Tujuh ujian dalam `#[cfg(test)] mod tests`; `cargo test` mesti lulus |

**Kod permulaan.** Kod ini compile (dengan amaran `dead_code`/`unused`), tetapi akan panic
apabila dijalankan kerana `todo!()` belum diganti. `nombor_genap` memulangkan iterator
kosong sebagai tempat letak.

```rust
use std::fmt::{Debug, Display};

#[derive(Debug, Clone, PartialEq)]
struct Produk {
    nama: String,
    harga: u32,
}

impl Display for Produk {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{} (RM{})", self.nama, self.harga)
    }
}

#[derive(Debug)]
struct Rak<T> {
    item: Vec<T>,
}

impl<T> Rak<T> {
    fn baru() -> Self {
        // Tugasan 1: buat Rak kosong
        todo!()
    }

    fn simpan(&mut self, nilai: T) {
        // Tugasan 1: masukkan nilai ke dalam rak
        let _ = nilai;
        todo!()
    }

    fn bilangan(&self) -> usize {
        // Tugasan 1: pulangkan bilangan item
        todo!()
    }

    fn kosong(&self) -> bool {
        // Tugasan 1: pulangkan true bila tiada item
        todo!()
    }

    fn muat(&mut self) -> Option<T> {
        // Tugasan 1: ambil item terakhir (LIFO), atau None
        todo!()
    }
}

impl<T: Display> Rak<T> {
    fn ringkasan(&self) -> String {
        // Tugasan 2: "Rak (N item): a, b, c"
        todo!()
    }

    fn papar(&self) {
        // Tugasan 2: cetak ringkasan
        todo!()
    }
}

impl<T: PartialOrd + Copy> Rak<T> {
    fn terbesar(&self) -> Option<T> {
        // Tugasan 3: pulangkan item terbesar, atau None jika kosong
        todo!()
    }

    fn terkecil(&self) -> Option<T> {
        // Tugasan 3: pulangkan item terkecil, atau None jika kosong
        todo!()
    }
}

impl<T: PartialEq> Rak<T> {
    fn mengandungi(&self, nilai: &T) -> bool {
        // Tugasan 4: semak sama ada nilai wujud dalam rak
        let _ = nilai;
        todo!()
    }
}

fn label_dua<T, U>(a: T, b: U) -> String
where
    T: Display,
    U: Debug,
{
    // Tugasan 5: "a / b" menggunakan format!
    let _ = (a, b);
    todo!()
}

fn nombor_genap(had: i32) -> impl Iterator<Item = i32> {
    // Tugasan 5: pulangkan iterator nombor genap dalam 0..had
    let _ = had;
    std::iter::empty::<i32>()
}

fn main() {
    let mut nombor: Rak<i32> = Rak::baru();
    for n in [12, 7, 25, 7] {
        nombor.simpan(n);
    }
    println!("== Rak<i32> ==");
    nombor.papar();
    println!("Bilangan: {}", nombor.bilangan());
    println!("Terbesar: {:?}", nombor.terbesar());
    println!("Terkecil: {:?}", nombor.terkecil());
    println!("Mengandungi 7: {}", nombor.mengandungi(&7));

    let mut teks: Rak<&str> = Rak::baru();
    for s in ["epal", "zaitun", "anggur"] {
        teks.simpan(s);
    }
    println!("\n== Rak<&str> ==");
    teks.papar();
    println!("Terbesar: {:?}", teks.terbesar());

    let mut produk: Rak<Produk> = Rak::baru();
    produk.simpan(Produk { nama: "Kopi".into(), harga: 12 });
    produk.simpan(Produk { nama: "Teh".into(), harga: 8 });
    println!("\n== Rak<Produk> ==");
    produk.papar();
    println!(
        "Mengandungi Kopi: {}",
        produk.mengandungi(&Produk { nama: "Kopi".into(), harga: 12 })
    );

    println!("\n== impl Trait & where ==");
    let genap: Vec<i32> = nombor_genap(10).collect();
    println!("Genap < 10: {:?}", genap);
    println!("Label: {}", label_dua("stok", vec![1, 2, 3]));

    let mut kosong: Rak<u8> = Rak::baru();
    println!(
        "Kosong: {} | Terbesar: {:?} | Muat: {:?}",
        kosong.kosong(),
        kosong.terbesar(),
        kosong.muat()
    );
    kosong.simpan(9);
    println!(
        "Selepas simpan 9: {} | Muat: {:?} | Kosong: {}",
        kosong.bilangan(),
        kosong.muat(),
        kosong.kosong()
    );
}
```

**Tugasan:**

1. Isi `impl<T> Rak<T>`: `baru`, `simpan`, `bilangan`, `kosong`, `muat`. Perhatikan
   `muat` menggunakan `Vec::pop` yang mengembalikan `Option<T>` — bukan panic.
2. Isi `impl<T: Display> Rak<T>`: bina `ringkasan` dengan mengumpul `to_string()` setiap
   item dan `join(", ")`; `papar` hanya `println!` hasilnya. Mengapa method ini tidak
   boleh berada dalam `impl<T>` biasa?
3. Isi `impl<T: PartialOrd + Copy> Rak<T>`: cari nilai terbesar dan terkecil tanpa
   panic pada rak kosong. Mengapa `Copy` diperlukan di sini, dan bolehkah kita
   mengelakkannya dengan memulangkan `Option<&T>`?
4. Isi `impl<T: PartialEq> Rak<T>`: `mengandungi` menggunakan iterator dan perbandingan
   `==`. Mengapa `Produk` perlu `#[derive(PartialEq)]`?
5. Isi `label_dua` dan `nombor_genap`. Fikirkan: bilakah anda perlu menulis
   `label_dua<T, U>` dengan nama parameter berbanding `fn label_dua(a: impl Display, b:
   impl Debug)`? Mengapa `nombor_genap` boleh memulangkan `impl Iterator` tanpa `Vec` atau
   `Box`?
6. Tulis tujuh ujian dalam `#[cfg(test)] mod tests`: rak kosong; `simpan`/`muat` LIFO;
   terbesar/terkecil `i32`; terbesar `&str`; `mengandungi` dengan `Produk`; `ringkasan`
   dengan `i32`; `label_dua` dan `nombor_genap`.

**Output yang dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
== Rak<i32> ==
Rak (4 item): 12, 7, 25, 7
Bilangan: 4
Terbesar: Some(25)
Terkecil: Some(7)
Mengandungi 7: true

== Rak<&str> ==
Rak (3 item): epal, zaitun, anggur
Terbesar: Some("zaitun")

== Rak<Produk> ==
Rak (2 item): Kopi (RM12), Teh (RM8)
Mengandungi Kopi: true

== impl Trait & where ==
Genap < 10: [0, 2, 4, 6, 8]
Label: stok / [1, 2, 3]
Kosong: true | Terbesar: None | Muat: None
Selepas simpan 9: 1 | Muat: Some(9) | Kosong: true
```

<details>
<summary>💡 Petunjuk 1 — `impl<T> Rak<T>`</summary>

```rust,ignore
fn baru() -> Self {
    Rak { item: Vec::new() }
}

fn simpan(&mut self, nilai: T) {
    self.item.push(nilai);
}

fn bilangan(&self) -> usize {
    self.item.len()
}

fn kosong(&self) -> bool {
    self.item.is_empty()
}

fn muat(&mut self) -> Option<T> {
    self.item.pop()
}
```

`Vec::pop` mengembalikan `Option<T>`: `Some(item)` jika ada, `None` jika kosong. Tiada
panic dan tiada semakan panjang manual.
</details>

<details>
<summary>💡 Petunjuk 2 — method bersyarat `Display` dan `PartialOrd + Copy`</summary>

```rust,ignore
impl<T: Display> Rak<T> {
    fn ringkasan(&self) -> String {
        let isi: Vec<String> = self.item.iter().map(|x| x.to_string()).collect();
        format!("Rak ({} item): {}", self.item.len(), isi.join(", "))
    }
}

impl<T: PartialOrd + Copy> Rak<T> {
    fn terbesar(&self) -> Option<T> {
        let mut iter = self.item.iter().copied();
        let mut besar = iter.next()?; // None jika rak kosong
        for x in iter {
            if x > besar {
                besar = x;
            }
        }
        Some(besar)
    }
}
```

`iter.next()?` menggunakan `?` pada `Option` di dalam fungsi yang memulangkan `Option`;
jika iterator kosong, fungsi terus memulangkan `None`. `copied()` menukar `&T` kepada `T`
dan memerlukan `T: Copy`; itulah sebabnya bound `Copy` ada pada blok `impl` ini.
</details>

<details>
<summary>💡 Petunjuk 3 — `PartialEq`, `where`, iterator dan ujian</summary>

```rust,ignore
impl<T: PartialEq> Rak<T> {
    fn mengandungi(&self, nilai: &T) -> bool {
        self.item.iter().any(|x| x == nilai)
    }
}

fn label_dua<T, U>(a: T, b: U) -> String
where
    T: Display,
    U: Debug,
{
    format!("{a} / {b:?}")
}

fn nombor_genap(had: i32) -> impl Iterator<Item = i32> {
    (0..had).filter(|n| n % 2 == 0)
}
```

Dalam ujian, `Produk` mesti mempunyai `PartialEq` (sudah ada `#[derive(..., PartialEq)]`)
supaya `mengandungi` boleh menggunakan `==`. Untuk `terbesar`/`terkecil`, bandingkan
dengan `assert_eq!(r.terbesar(), Some(25))`; `Option<T>` mempunyai `PartialEq` apabila `T`
mempunyai `PartialEq`. Untuk `nombor_genap`, `collect::<Vec<i32>>()` memaksa iterator
malas dijalankan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::fmt::{Debug, Display};

#[derive(Debug, Clone, PartialEq)]
struct Produk {
    nama: String,
    harga: u32,
}

impl Display for Produk {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{} (RM{})", self.nama, self.harga)
    }
}

#[derive(Debug)]
struct Rak<T> {
    item: Vec<T>,
}

impl<T> Rak<T> {
    fn baru() -> Self {
        Rak { item: Vec::new() }
    }

    fn simpan(&mut self, nilai: T) {
        self.item.push(nilai);
    }

    fn bilangan(&self) -> usize {
        self.item.len()
    }

    fn kosong(&self) -> bool {
        self.item.is_empty()
    }

    fn muat(&mut self) -> Option<T> {
        self.item.pop()
    }
}

impl<T: Display> Rak<T> {
    fn ringkasan(&self) -> String {
        let isi: Vec<String> = self.item.iter().map(|x| x.to_string()).collect();
        format!("Rak ({} item): {}", self.item.len(), isi.join(", "))
    }

    fn papar(&self) {
        println!("{}", self.ringkasan());
    }
}

impl<T: PartialOrd + Copy> Rak<T> {
    fn terbesar(&self) -> Option<T> {
        let mut iter = self.item.iter().copied();
        let mut besar = iter.next()?;
        for x in iter {
            if x > besar {
                besar = x;
            }
        }
        Some(besar)
    }

    fn terkecil(&self) -> Option<T> {
        let mut iter = self.item.iter().copied();
        let mut kecil = iter.next()?;
        for x in iter {
            if x < kecil {
                kecil = x;
            }
        }
        Some(kecil)
    }
}

impl<T: PartialEq> Rak<T> {
    fn mengandungi(&self, nilai: &T) -> bool {
        self.item.iter().any(|x| x == nilai)
    }
}

fn label_dua<T, U>(a: T, b: U) -> String
where
    T: Display,
    U: Debug,
{
    format!("{a} / {b:?}")
}

fn nombor_genap(had: i32) -> impl Iterator<Item = i32> {
    (0..had).filter(|n| n % 2 == 0)
}

fn main() {
    let mut nombor: Rak<i32> = Rak::baru();
    for n in [12, 7, 25, 7] {
        nombor.simpan(n);
    }
    println!("== Rak<i32> ==");
    nombor.papar();
    println!("Bilangan: {}", nombor.bilangan());
    println!("Terbesar: {:?}", nombor.terbesar());
    println!("Terkecil: {:?}", nombor.terkecil());
    println!("Mengandungi 7: {}", nombor.mengandungi(&7));

    let mut teks: Rak<&str> = Rak::baru();
    for s in ["epal", "zaitun", "anggur"] {
        teks.simpan(s);
    }
    println!("\n== Rak<&str> ==");
    teks.papar();
    println!("Terbesar: {:?}", teks.terbesar());

    let mut produk: Rak<Produk> = Rak::baru();
    produk.simpan(Produk { nama: "Kopi".into(), harga: 12 });
    produk.simpan(Produk { nama: "Teh".into(), harga: 8 });
    println!("\n== Rak<Produk> ==");
    produk.papar();
    println!(
        "Mengandungi Kopi: {}",
        produk.mengandungi(&Produk { nama: "Kopi".into(), harga: 12 })
    );

    println!("\n== impl Trait & where ==");
    let genap: Vec<i32> = nombor_genap(10).collect();
    println!("Genap < 10: {:?}", genap);
    println!("Label: {}", label_dua("stok", vec![1, 2, 3]));

    let mut kosong: Rak<u8> = Rak::baru();
    println!(
        "Kosong: {} | Terbesar: {:?} | Muat: {:?}",
        kosong.kosong(),
        kosong.terbesar(),
        kosong.muat()
    );
    kosong.simpan(9);
    println!(
        "Selepas simpan 9: {} | Muat: {:?} | Kosong: {}",
        kosong.bilangan(),
        kosong.muat(),
        kosong.kosong()
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rak_kosong() {
        let mut r: Rak<i32> = Rak::baru();
        assert_eq!(r.bilangan(), 0);
        assert!(r.kosong());
        assert_eq!(r.terbesar(), None);
        assert_eq!(r.terkecil(), None);
        assert_eq!(r.muat(), None);
    }

    #[test]
    fn simpan_dan_muat_lifo() {
        let mut r = Rak::baru();
        r.simpan("a");
        r.simpan("b");
        assert_eq!(r.bilangan(), 2);
        assert_eq!(r.muat(), Some("b"));
        assert_eq!(r.muat(), Some("a"));
        assert!(r.kosong());
    }

    #[test]
    fn terbesar_terkecil_i32() {
        let mut r = Rak::baru();
        for n in [12, 7, 25, 3] {
            r.simpan(n);
        }
        assert_eq!(r.terbesar(), Some(25));
        assert_eq!(r.terkecil(), Some(3));
    }

    #[test]
    fn terbesar_str() {
        let mut r = Rak::baru();
        for s in ["epal", "zaitun", "anggur"] {
            r.simpan(s);
        }
        assert_eq!(r.terbesar(), Some("zaitun"));
    }

    #[test]
    fn mengandungi_dengan_partialeq() {
        let mut r = Rak::baru();
        r.simpan(Produk { nama: "Kopi".into(), harga: 12 });
        assert!(r.mengandungi(&Produk { nama: "Kopi".into(), harga: 12 }));
        assert!(!r.mengandungi(&Produk { nama: "Teh".into(), harga: 8 }));
    }

    #[test]
    fn ringkasan_gunakan_display() {
        let mut r: Rak<i32> = Rak::baru();
        r.simpan(1);
        r.simpan(2);
        assert_eq!(r.ringkasan(), "Rak (2 item): 1, 2");
    }

    #[test]
    fn label_dan_iterator() {
        assert_eq!(label_dua("stok", 3), "stok / 3");
        let genap: Vec<i32> = nombor_genap(10).collect();
        assert_eq!(genap, vec![0, 2, 4, 6, 8]);
    }
}
```

</details>

`cargo test` menghasilkan `test result: ok. 7 passed; 0 failed; 0 ignored`.

**Kenapa begini:**

- **Satu jenis konkrit bagi setiap `Rak<T>`.** `Rak<i32>`, `Rak<&str>` dan `Rak<Produk>`
  menggunakan definisi `Rak<T>` yang sama, tetapi compiler menjana tiga instantiation
  berasingan dengan method yang tersedia mengikut bound masing-masing.
- **Method bersyarat pada blok `impl`.** `ringkasan`/`papar` hanya wujud apabila `T:
  Display`; `terbesar`/`terkecil` hanya wujud apabila `T: PartialOrd + Copy`;
  `mengandungi` hanya memerlukan `T: PartialEq`. Ini menghalang panggilan tidak sah pada
  masa kompil, bukan semasa runtime.
- **`muat` memulangkan `Option<T>`.** `Vec::pop` sudah memberitahu sama ada item wujud;
  memulangkan `Option` memaksa pemanggil mengendalikan rak kosong.
- **`terbesar`/`terkecil` menggunakan `?` pada `Option`.** Di dalam fungsi yang memulangkan
  `Option<T>`, `iter.next()?` memulangkan `None` lebih awal jika rak kosong. Ini corak
  yang sama seperti `Option` dalam [Option & Result](option_result.md).
- **`nombor_genap` memulangkan `impl Iterator`.** Pemanggil boleh menggunakan `.collect()`,
  `.take()`, `.sum()` dan sebagainya tanpa tahu jenis `Filter<Range<i32>, ...>` yang
  sebenarnya. Tiada `Vec` perantara dan tiada alokasi heap; iterator kekal malas.
- **`label_dua` menggunakan dua parameter jenis dan `where`.** `T` dan `U` boleh berbeza;
  `T: Display` digunakan oleh `{}` dan `U: Debug` oleh `{:?}`. Ini menunjukkan bagaimana
  `where` memisahkan syarat daripada tandatangan dan membolehkan setiap parameter
  mempunyai keperluan sendiri.
- **Tujuh ujian mengunci kontrak.** Ujian `rak_kosong` memastikan tiada panic pada rak
  kosong; ujian `simpan_dan_muat_lifo` mengesahkan susunan LIFO; ujian `Produk` menguji
  `PartialEq`; ujian `ringkasan` menguji output `Display`; ujian `label_dan_iterator`
  menguji `where` dan `impl Trait`.

## 🏆 Cabaran

1. **Tanpa `Copy`.** Tulis `fn terbesar_ref(&self) -> Option<&T>` dalam
   `impl<T: PartialOrd> Rak<T>` yang memulangkan rujukan kepada item terbesar. Uji dengan
   `Rak<String>` (String bukan `Copy`). Bandingkan tandatangan dan kegunaannya dengan
   `terbesar()` yang memerlukan `Copy`.
2. **Dua cabang iterator.** Tulis `fn nombor_pilih(naik: bool, had: i32) -> impl
   Iterator<Item = i32>` yang menghasilkan nombor genap jika `naik` true, dan `n * 2`
   jika `naik` false. Anda perlu menyatukan jenis (contohnya `filter_map`) supaya tiada
   `Box`. Kemudian bandingkan dengan versi `Box<dyn Iterator<Item = i32>>` dari Ralat 5.
3. **Const generic.** Tulis `struct Tetap<T, const N: usize> { data: [T; N] }` dengan
   `fn baru(data: [T; N]) -> Self`, `fn panjang(&self) -> usize { N }` dan method
   `fn pertama(&self) -> Option<&T>`. Uji dengan `Tetap::baru([1, 2, 3])`. Kenapa `N`
   boleh digunakan sebagai nilai tanpa disimpan dalam struct? Lihat [Array](array.md).
4. **`FromIterator`.** Laksanakan `impl<T> FromIterator<T> for Rak<T>` supaya anda boleh
   menulis `let r: Rak<i32> = (1..=3).collect();`. Bagaimana `FromIterator` menggunakan
   generic dan trait? Lihat [Trait System](trait_system.md).
5. **Trait bound minimum.** Untuk setiap method dalam `Rak<T>`, tulis jadual trait bound
   paling minimum yang diperlukan. Kemudian cuba panggil setiap method pada `Rak<Vec<u8>>`
   dan `Rak<Produk>`; catat method mana yang wujud dan mana yang tidak, bersama sebabnya.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
impl<T: PartialOrd> Rak<T> {
    fn terbesar_ref(&self) -> Option<&T> {
        self.item.iter().reduce(|besar, x| if x > besar { x } else { besar })
    }
}
```

```rust,ignore
    #[test]
    fn terbesar_ref_string() {
        let mut r: Rak<String> = Rak::baru();
        assert_eq!(r.terbesar_ref(), None);
        for s in ["epal", "zaitun", "anggur"] {
            r.simpan(s.to_string());
        }
        assert_eq!(r.terbesar_ref().map(String::as_str), Some("zaitun"));
        assert_eq!(r.bilangan(), 3); // rak masih lengkap
    }
```

| | `terbesar() -> Option<T>` | `terbesar_ref() -> Option<&T>` |
|---|---|---|
| Bound | `PartialOrd + Copy` | `PartialOrd` |
| `Rak<String>` | ✘ | ✔ |
| Selepas dipanggil | rak bebas digunakan | rak dipinjam selagi hasilnya digunakan |

Baris terakhir ialah harganya: `r.simpan(…)` semasa rujukan itu masih digunakan memberi E0502. `reduce` memberi `None` bagi rak kosong, jadi `?` tidak diperlukan. `iter().max()` tidak sesuai kerana ia menuntut `Ord`, dan `f64` tidak mempunyainya.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
fn nombor_pilih(naik: bool, had: i32) -> impl Iterator<Item = i32> {
    (0..had).filter_map(move |n| {
        if naik { (n % 2 == 0).then_some(n) } else { Some(n * 2) }
    })
}

fn nombor_pilih_box(naik: bool, had: i32) -> Box<dyn Iterator<Item = i32>> {
    if naik {
        Box::new((0..had).filter(|n| n % 2 == 0))
    } else {
        Box::new((0..had).map(|n| n * 2))
    }
}
```

`nombor_pilih(true, 6)` memberi `0, 2, 4`. `nombor_pilih(false, 6)` memberi `0, 2, 4, 6, 8, 10`. Versi `Box` memberi jawapan yang sama.

Dalam versi pertama, `if` berada **di dalam** closure. Hanya ada satu closure, jadi hanya ada satu jenis. `move` perlu kerana `naik` ialah parameter yang hilang apabila fungsi pulang (E0373).

`filter_map` menyemak `naik` bagi setiap nombor, tetapi tiada alokasi dan tiada `dyn`. `Box` menyemaknya sekali, dengan satu alokasi dan satu panggilan vtable bagi setiap `next`. Pilih `filter_map` apabila kedua-dua cabang serupa bentuknya, seperti di sini. Pilih [`Box`](#ralat-5-e0308--dua-cabang-impl-iterator-mempunyai-jenis-berbeza) apabila menggabungkannya menjadikan closure itu sukar dibaca.

</details>

<details><summary>Jawapan 3</summary>

```rust
struct Tetap<T, const N: usize> {
    data: [T; N],
}

impl<T, const N: usize> Tetap<T, N> {
    fn baru(data: [T; N]) -> Self {
        Tetap { data }
    }

    fn panjang(&self) -> usize {
        N
    }

    fn pertama(&self) -> Option<&T> {
        self.data.first()
    }
}

fn main() {
    let t = Tetap::baru([1, 2, 3]);
    assert_eq!((t.panjang(), t.pertama()), (3, Some(&1)));

    let kosong = Tetap::<u8, 0>::baru([]);
    assert_eq!((kosong.panjang(), kosong.pertama()), (0, None));

    assert_eq!(size_of::<Tetap<u8, 3>>(), 3); // tiga u8, tiada tempat untuk N
}
```

`N` ialah sebahagian daripada **jenis**. `Tetap<i32, 3>` dan `Tetap<i32, 4>` ialah dua jenis berbeza, dan compiler menjana satu `panjang` bagi setiap satu. Dalam yang pertama, `N` sudah diganti dengan `3`. Bandingkan dengan `Vec`: panjangnya berubah semasa program berjalan, jadi ia mesti disimpan.

`pertama` memulangkan `Option` kerana `N` boleh jadi 0. Lihat [Array](array.md#bab-6-const-generic--fungsi-untuk-semua-panjang-).

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
impl<T> FromIterator<T> for Rak<T> {
    fn from_iter<I: IntoIterator<Item = T>>(iter: I) -> Self {
        Rak { item: iter.into_iter().collect() }
    }
}
```

```rust,ignore
    #[test]
    fn kumpul_ke_rak() {
        let r: Rak<i32> = (1..=3).collect();
        assert_eq!(r.ringkasan(), "Rak (3 item): 1, 2, 3");
        let r: Rak<&str> = ["epal", "zaitun"].into_iter().collect();
        assert_eq!(r.bilangan(), 2);
    }
```

`collect` hanya menuntut satu bound: `B: FromIterator<Self::Item>`. `B` datang daripada anotasi `let r: Rak<i32>`, dan compiler mencari impl yang sepadan. `Iterator` tidak pernah tahu tentang `Rak`.

Ada dua generic di sini. `T` pada **trait** ialah jenis item; ia parameter supaya satu koleksi boleh dibina daripada beberapa jenis item (`String` boleh dikumpul daripada `char` dan juga `&str`). `I` pada **method** ialah sumbernya: julat, array atau `Vec`, asalkan itemnya `T`.

</details>

<details><summary>Jawapan 5</summary>

| Method | Bound minimum | `Rak<Vec<u8>>` | `Rak<Produk>` |
|---|---|:---:|:---:|
| `baru`, `simpan`, `bilangan`, `kosong`, `muat` | tiada | ✔ | ✔ |
| `ringkasan`, `papar` | `Display` | ✘ | ✔ |
| `mengandungi` | `PartialEq` | ✔ | ✔ |
| `terbesar`, `terkecil` | `PartialOrd + Copy` | ✘ tiada `Copy` | ✘ tiada kedua-duanya |
| `terbesar_ref` (jawapan 1) | `PartialOrd` | ✔ | ✘ |

`Vec<u8>` boleh dibandingkan, tetapi tiada `Display`: compiler tidak tahu bagaimana anda mahu memaparkannya. `Produk` ialah sebaliknya: ia ada `Display` yang ditulis tangan dan `PartialEq`, tetapi tiada `PartialOrd`.

Method yang "tidak wujud" dilaporkan bersama bound yang gagal:

```text
error[E0599]: the method `terbesar` exists for struct `Rak<Produk>`, but its trait bounds were not satisfied
```

`Copy` pada `terbesar` boleh dilonggarkan kepada `Clone`, dengan `iter().cloned()`. Ia kemudian menerima `Vec<u8>`, tetapi menyalin **setiap** item semasa mencari. `terbesar_ref` tidak menyalin apa-apa. Jika pemanggil memerlukan nilai milik sendiri, ia boleh menulis `r.terbesar_ref().cloned()`: satu salinan sahaja.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Apakah maksud `fn cetak<T: Display>(x: T)`?

- A) Fungsi hanya boleh menerima `String`
- B) Setiap panggilan memilih satu jenis konkrit `T` yang mesti melaksanakan `Display`, disemak pada masa kompil
- C) Compiler menyemak `Display` pada masa runtime
- D) `T` boleh menjadi dua jenis berbeza dalam satu panggilan

<details><summary>Jawapan</summary>

**B.** Setiap panggilan menetapkan satu jenis konkrit untuk `T` (panggilan berbeza boleh
menggunakan jenis berbeza, contohnya `cetak(5)` dan `cetak("hai")`), dan compiler
menyemak bound `Display` pada masa kompil. Tiada semakan jenis runtime dan tiada
"dynamic typing".
</details>

**2. Pilihan berganda.** Yang mana memaksa kedua-dua argumen mempunyai **jenis yang sama**
dan boleh dibandingkan dengan `>`?

- A) `fn f(a: impl PartialOrd, b: impl PartialOrd)`
- B) `fn f<T: PartialOrd>(a: T, b: T)`
- C) `fn f<T, U: PartialOrd>(a: T, b: U)`
- D) `fn f<T: PartialOrd>(a: T, b: impl PartialOrd)`

<details><summary>Jawapan</summary>

**B.** Hanya `B` menggunakan satu parameter jenis `T` untuk kedua-dua argumen. DI `A` dan
`D`, setiap `impl PartialOrd` ialah parameter generik berasingan yang boleh berbeza; di
`C`, `T` dan `U` ialah dua parameter berbeza (dan `T` tiada bound langsung).
</details>

**3. Ramal output.** Apa yang dicetak?

```rust
fn cetak<T: std::fmt::Debug>(x: T) -> T {
    println!("{x:?}");
    x
}

fn main() {
    let a = cetak(3.5);
    let b = cetak("ok");
    println!("{a} {b}");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
3.5
"ok"
3.5 ok
```

- `cetak(3.5)` memilih `T = f64`; `{x:?}` mencetak `3.5`.
- `cetak("ok")` memilih `T = &str`; `{x:?}` mencetak `"ok"` **dengan tanda petik** kerana
  `Debug` untuk `&str` memaparkan string sebagai literal Rust.
- `{b}` menggunakan `Display`, jadi ia mencetak `ok` tanpa petik.
- Dua panggilan menggunakan dua instantiation berbeza (`cetak::<f64>` dan
  `cetak::<&str>`), walaupun menggunakan definisi generic yang sama.
</details>

**4. Ramal output + terangkan.** Apa output program ini? Kenapa
`cetak_semua(vec![vec![1, 2]])` tidak compile walaupun `Vec<i32>` mempunyai `Debug`?

```rust
use std::fmt::Display;

fn cetak_semua<I>(iter: I)
where
    I: IntoIterator,
    I::Item: Display,
{
    for x in iter {
        println!("{x}");
    }
}

fn main() {
    cetak_semua(vec![1, 2, 3]);
    cetak_semua(["a", "b"]);
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
1
2
3
a
b
```

Untuk `vec![vec![1, 2]]`, `I` ialah `Vec<Vec<i32>>`, jadi `I::Item` ialah `Vec<i32>`.
Bound `I::Item: Display` meminta `Vec<i32>: Display`, yang **tidak** dipenuhi (walaupun
`Vec<i32>: Debug`). Bound ialah `Display`, bukan "apa-apa trait cetak".

Pembetulan: tukar bound kepada `I::Item: Debug` dan cetak `{x:?}`, atau ratakan iterator
(`iter.into_iter().flatten()`) supaya `Item` ialah `i32`.
</details>

**5. Cari bug.** Kenapa kod ini tidak compile? Betulkan dengan menambah bound yang perlu
dan elakkan panic pada senarai kosong.

```rust,compile_fail,E0369,noplayground
fn terkecil<T>(senarai: &[T]) -> &T {
    let mut kecil = &senarai[0];
    for x in senarai {
        if x < kecil { kecil = x; }
    }
    kecil
}

fn main() {
    println!("{}", terkecil(&[3, 1, 2]));
}
```

<details><summary>Jawapan</summary>

Compiler memberi E0369 kerana `x < kecil` membandingkan dua `&T`, tetapi `T` tiada bound
yang menjamin operator `<`. Tambah `T: PartialOrd`.

Selain itu, `&senarai[0]` panic jika slice kosong. Versi yang selamat memulangkan
`Option<&T>`:

```rust
fn terkecil<T: PartialOrd>(senarai: &[T]) -> Option<&T> {
    let mut iter = senarai.iter();
    let mut kecil = iter.next()?;
    for x in iter {
        if x < kecil {
            kecil = x;
        }
    }
    Some(kecil)
}

fn main() {
    println!("{:?}", terkecil(&[3, 1, 2]));
    let kosong: [i32; 0] = [];
    println!("{:?}", terkecil(&kosong));
}
```

```text
Some(1)
None
```

Notis bahawa `T: PartialOrd` sudah cukup untuk `x < kecil`; `T: Copy` tidak diperlukan
kerana kita membandingkan rujukan, bukan menyalin nilai.
</details>

**6. Terangkan.** Bolehkah anda menulis `let senarai: Vec<impl std::fmt::Debug> = vec![];`
untuk menyimpan campuran `i32` dan `String`? Kenapa tidak, dan apa pilihan yang betul?

<details><summary>Jawapan</summary>

**Tidak.** `impl Trait` mewakili **satu** jenis konkrit tersembunyi; ia bukan jenis
"apa-apa yang melaksanakan Trait". Dalam kedudukan jenis seperti `Vec<impl Debug>`, ia
juga tidak dibenarkan (nested/`impl Trait` di luar parameter/pulangan fungsi). Dua elemen
`i32` dan `String` mempunyai jenis berbeza, jadi `Vec<T>` dengan satu `T` tidak boleh
menyimpannya.

Pilihan:

- `Vec<Box<dyn std::fmt::Debug>>` — trait object, satu jenis pointer, dynamic dispatch,
  alokasi heap; boleh menyimpan pelbagai jenis.
- `enum Nilai { Nombor(i32), Teks(String) }` dengan `impl Debug` — jenis enum tunggal,
  tiada alokasi heap, tetapi varian terhad.
- Guna `String`/format jika hanya perlu teks.

Lihat [Trait System](trait_system.md) untuk static vs dynamic dispatch.
</details>

**7. Terangkan.** Kenapa generics Rust dikatakan "zero-cost abstraction" tetapi masih
boleh menambah saiz binary? Kaitkan jawapan anda dengan `dyn Trait`.

<details><summary>Jawapan</summary>

Generics menggunakan **monomorphization**: compiler menghasilkan salinan kod konkrit untuk
setiap jenis yang digunakan. Tiada semakan jenis runtime, tiada vtable dan tiada
pemilihan method dinamik; setiap panggilan boleh di-inline. Itulah "zero-cost" dari segi
runtime.

Namun, setiap jenis konkrit menambah salinan kod ke dalam binary, dan masa kompil
meningkat kerana compiler perlu menjana semua salinan itu. Sebaliknya, `dyn Trait`
menggunakan satu kod (biasanya melalui rujukan/`Box`) dengan vtable dan dynamic dispatch;
ia mengelakkan code bloat untuk banyak jenis tetapi menambah kos panggilan tidak
langsung, dan sering memerlukan alokasi heap atau rujukan. Pilih berdasarkan sama ada
anda perlukan prestasi statik atau kepelbagaian jenis runtime.
</details>

---

# 📌 Intipati

- **Generics = satu definisi, banyak jenis konkrit.** Compiler memilih `T` bagi setiap
  panggilan dan menyemak semua bound pada masa kompil; ini bukan dynamic typing.
- **Parameter jenis** ditulis `<T>`, `<K, V>`, `<T, U>`, atau `const N: usize`. Setiap
  parameter perlu diisytiharkan pada fungsi, struct, enum dan blok `impl`nya
  (`impl<T> Kotak<T>`).
- **Trait bound** (`T: Display`) memberi badan fungsi akses kepada operasi tertentu dan
  mengecilkan set pemanggil yang sah. Tambah bound **minimum** yang digunakan; jangan
  minta `Clone`, `Copy` atau `Display` "untuk berjaga-jaga".
- **`where`** memisahkan bound panjang atau bound associated type (`I::Item: Display`)
  daripada tandatangan supaya mudah dibaca. `where` tidak mengubah maksud semantik.
- **Method bersyarat:** `impl<T> Kotak<T>` tersedia untuk semua `T`; `impl<T: Display>
  Kotak<T>` hanya menyediakan method apabila `T: Display`; `impl Kotak<i32>` hanya untuk
  satu jenis konkrit. Method yang tidak wujud tidak boleh dipanggil.
- **`impl Trait` sebagai parameter** ialah parameter generic tanpa nama; setiap parameter
  adalah berasingan. Gunakan `<T: Trait>` jika anda perlu menamakan `T`, memaksa jenis
  yang sama untuk dua argumen, atau menggunakan turbofish.
- **`impl Trait` sebagai pulangan** ialah opaque type: satu jenis konkrit tersembunyi.
  Semua laluan `return` mesti jenis yang sama. Untuk cabang `if/else` dengan jenis
  berbeza, gunakan `Box<dyn Trait>` atau satukan jenis.
- **Monomorphization** menjadikan kod generic pantas pada runtime tetapi boleh menambah
  saiz binary dan masa kompil. `dyn Trait` ialah pilihan untuk kepelbagaian jenis runtime
  dengan kos vtable/indirection.
- **Parameter jenis lalai `Sized`.** Gunakan rujukan (`&T`, `&str`), `Box<T>`, atau bound
  `T: ?Sized` untuk jenis tidak bersaiz.
- **Baca ralat generic:** kenal pasti jenis + trait, lihat sama ada bound kurang pada
  definisi atau jenis konkrit tiada trait. E0369 = operator bound; E0277 = trait bound;
  E0283 = jenis tidak dapat diinfer; E0308 pada `impl Iterator` = cabang opaque berbeza.
  Beri anotasi jenis atau turbofish bila `T` tidak dapat ditentukan.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Struct & Enum](struct_enum.md) | Asas struct/enum; sepadan dengan `struct Kotak<T>` dan `enum Mungkin<T>` |
| [Trait System](trait_system.md) | Trait, associated type, static vs dynamic dispatch, object safety, auto traits, `PhantomData` |
| [Advanced Traits](advanced_traits.md) | Operator overloading (`Add`, `Mul`), `PartialOrd`, supertrait |
| [Array](array.md) | Const generic `[T; N]`, `struct Tetap<T, const N: usize>` |
| [Closures & Iterators](closures_iterators.md) | Iterator malas, `impl Iterator` dalam pulangan, trait closure |
| [Option & Result](option_result.md) | Enum generic dalam `std`, `?` pada `Option` dalam fungsi `Option` |
| [Type Conversions](type_conversions.md) | `From`/`Into`/`TryFrom` dan API generic |
| [Error Handling](error_handling.md) | Bound `E: Debug`, `Result<T, E>`, helper retry generic |
| [Derive Guide](derive_guide.md) | `Clone`, `Copy`, `Debug`, `PartialEq`, `PartialOrd`, `Default` untuk memenuhi bound |
| [References & Lifetimes](references_lifetimes.md) | Parameter lifetime bersama parameter jenis dan elision |
| [Syntax Tradeoffs](syntax_tradeoffs.md) | Bila sintaks generic terasa berat; pilihan `impl Trait` vs `dyn Trait` |
| [Debugging Guide](debugging_guide.md) | Membaca diagnostik, nota bound dan cadangan compiler |
| [Orphan Rule](orphan_rule.md) | Had melaksanakan trait luar pada jenis luar (sesuai dengan newtype generic) |

---

# 📋 Rujukan Pantas — Generics Cheat Sheet

## Sintaks

```text
fn f<T>(x: T)                       fungsi generic biasa
fn f<T: Display>(x: T)              dengan satu bound
fn f<T: A + B>(x: T)                beberapa bound
fn f<T>(x: T) where T: A + B        bound dalam where
fn f<T, U>(a: T, b: U)              dua parameter jenis berbeza
fn f(x: impl Display)               parameter generic tanpa nama
fn f(x: impl Display, y: impl Display)  dua parameter berasingan (boleh jenis berbeza)
fn f<T: Display>(x: T)              satu parameter (dua argumen mesti jenis sama)
fn g() -> impl Iterator<Item = u8>  pulangkan satu jenis iterator tersembunyi
fn g() -> Box<dyn Iterator<Item = u8>>  trait object (jenis berbeza dibenarkan)
struct S<T> { x: T }                struct generic
enum E<T, U> { A(T), B(U) }         enum generic
impl<T> S<T> { .. }                 method untuk semua T
impl<T: Display> S<T> { .. }        method hanya bila T: Display
impl S<i32> { .. }                  method hanya untuk S<i32>
struct S<T, const N: usize> { .. }  const generic
f::<i32>(..)                        turbofish: nyatakan T secara eksplisit
fn f<T: ?Sized>(x: &T)              benarkan jenis tidak bersaiz
```

## Bound Lazim

```text
Display     {} / to_string()          Debug       {:?}
Clone       .clone()                  Copy        salinan tersirat
PartialEq   == / !=                   Eq          kesamaan setara penuh
PartialOrd  < / > / <= / >=           Ord         susunan total (.sort(), BTreeMap)
Default     T::default()              Hash        kunci HashMap/HashSet
IntoIterator  for x in koleksi        Iterator    .next(), iterator adapter
Fn/FnMut/FnOnce  callback/closure     Send + Sync selamat merentas thread
Sized       saiz diketahui (lalai)    ?Sized      benarkan unsized (str, slice, dyn)
```

## Pilihan Pantas

| Keperluan | Pilihan |
|---|---|
| Satu logik untuk banyak jenis | Fungsi/struct/enum generic |
| Operasi tertentu dalam fungsi | Trait bound `T: Trait` atau `where` |
| Bound banyak/panjang | `where` |
| Parameter mudah, satu bound | `x: impl Trait` |
| Dua argumen jenis SAMA | `<T: Trait>(a: T, b: T)` |
| Dua argumen boleh jenis berbeza | `a: impl Trait, b: impl Trait` atau `<T, U>` |
| Pulangkan iterator/closure tanpa namakan jenis | `-> impl Trait` |
| Pulangkan cabang dengan jenis berbeza / koleksi heterogen | `Box<dyn Trait>` |
| Jenis `T` tidak dapat diinfer | Anotasi `let x: i32` atau turbofish `f::<i32>()` |

## Peta Ralat

| Kod | Maksud | Tindakan |
|---|---|---|
| E0369 | Operator tiada untuk jenis (`&T`, `T`) | Tambah bound operator (`PartialOrd`, `Add`, `PartialEq`, ...) |
| E0277 | Trait bound tidak dipenuhi | Tambah bound pada definisi, atau derive/impl trait pada jenis konkrit |
| E0283 | Jenis tidak dapat ditentukan | Anotasi jenis atau turbofish |
| E0308 | Jenis tidak sepadan (termasuk cabang `impl Trait`) | Betulkan jenis, satukan cabang, atau `Box<dyn Trait>` |
| E0425 (dahulu E0412) | `T` tidak dikenali (`impl S<T>` tanpa `<T>`) | Tulis `impl<T> S<T>` |
| E0599 | Method/associated function tiada untuk `T` | Biasanya bound trait hilang; tambah bound yang sepadan |

## Golden Rules

```text
✔ Tulis generic bila logik sama untuk banyak jenis
✔ Tambah trait bound MINIMUM yang benar-benar digunakan oleh badan fungsi
✔ Guna where untuk bound panjang atau bound associated type
✔ Guna impl Trait untuk parameter mudah dan pulangan satu iterator
✔ Guna <T: Trait> bila perlu nama T, turbofish atau dua argumen jenis sama
✔ Beri anotasi/turbofish bila compiler tidak dapat menentukan T
✔ Uji dengan beberapa jenis konkrit (i32, &str, struct sendiri)
✔ Ingat monomorphization: laju pada runtime, kos pada saiz binari
✘ Jangan tambah bound "berjaga-jaga" (Clone/Display) tanpa menggunakannya
✘ Jangan anggap Vec<T> melaksanakan Display walaupun T: Display
✘ Jangan pulangkan dua jenis iterator berbeza dengan -> impl Iterator
✘ Jangan letak method Display dalam impl<T> tanpa T: Display
✘ Jangan lupa <T> pada impl<T> Kotak<T>
✘ Jangan guna Vec<impl Trait> untuk koleksi heterogen; guna Box<dyn Trait> atau enum
```

---

**Seterusnya:** [Trait System](trait_system.md) · [Tooling](tooling.md)
