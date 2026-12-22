# 🎭 Trait System Rust — Lebih dari Sekadar Interface

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Generics](generics.md)
>
> 🎯 **Anda akan boleh:**
> - tulis dan implement trait sendiri, termasuk pada jenis sedia ada
> - pilih antara static dispatch (generics) dan dynamic dispatch (`dyn`) berdasarkan kos sebenar
> - faham associated type, blanket impl dan dyn compatibility
> - baca dan betulkan 5 ralat trait yang paling biasa
>
> ➡️ **Seterusnya:** [Derive](derive_guide.md) · 🔗 **Berkaitan:** [Advanced Traits](advanced_traits.md), [Orphan Rule](orphan_rule.md)
<!-- meta:end -->

> "Trait bukan sekadar interface. Ia adalah kontrak, constraint,
>  kapabiliti, dan asas seluruh generic system Rust."
> Bab ini rumah **canonical** untuk: definisi trait dan default method, associated type,
> trait bound dan `where`, blanket impl, static vs dynamic dispatch (`impl Trait`,
> `dyn Trait`), dyn compatibility ("object safety"), auto trait dan marker trait,
> `PhantomData`, GAT dan `impl Trait` dalam trait.
>
> 🧭 **Bab berkaitan:** asas generics → [Generics](generics.md) · operator overloading,
> supertrait, fully qualified syntax → [Advanced Traits](advanced_traits.md) · orphan
> rule, newtype, sealed trait → [Orphan Rule](orphan_rule.md) · `#[derive]` →
> [Derive](derive_guide.md).

---

## 🎬 Senario: Satu Troli, Banyak Jenis Barang

Kedai anda menjual tiga jenis benda yang sangat berbeza:

```text
Barang fizikal  → ada berat, perlu dihantar
Langganan       → bayaran bulanan, tiada penghantaran
Baucar hadiah   → nilai tetap, boleh dipindah milik
```

Tetapi troli perlu melakukan perkara yang **sama** pada semuanya: kira harga, papar
label, jumlahkan. Dua soalan reka bentuk muncul:

1. Bagaimana menulis **satu** fungsi `jumlah()` yang berfungsi untuk ketiga-tiga jenis,
   tanpa menyalin kod?
2. Bagaimana menyimpan ketiga-tiga jenis dalam **satu** `Vec`, sedangkan Rust mahu setiap
   elemen `Vec` berjenis sama?

Jawapan kedua-duanya ialah *trait* — dengan dua cara yang berbeza kosnya: generics
(static dispatch) dan `dyn Trait` (dynamic dispatch).

## 🤔 Fikir Dulu

1. Dalam PHP, `interface` hanya boleh dilaksanakan oleh class yang anda tulis. Bolehkah
   anda menambah "kebolehan" baru pada jenis `i32` atau `String`?
2. Fungsi generic `fn jumlah<T: Berharga>(…)` dipanggil dengan tiga jenis berbeza. Berapa
   salinan fungsi itu wujud dalam binari?
3. Kenapa sesetengah trait tidak boleh dijadikan `dyn Trait`?

<details>
<summary>💡 Petunjuk</summary>

1. Boleh, untuk trait yang anda takrifkan sendiri (tertakluk pada orphan rule). Lihat [Bab 1](#bab-1-trait-asas--default-methods-).
2. Tiga: compiler menjana satu salinan bagi setiap jenis (monomorphization). Lihat [Bab 5](#bab-5-static-dispatch-vs-dynamic-dispatch-).
3. Kerana `dyn Trait` memerlukan vtable, dan sesetengah method tidak boleh dimasukkan ke
   dalam vtable. Lihat [Ralat 2 (E0038)](#ralat-2-e0038--trait-tidak-dyn-compatible).
</details>

## 🪪 Analogi: Lesen dan Kelayakan

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| **Trait** | Jenis lesen (contoh: lesen memandu) — senarai kebolehan yang dijanjikan | `trait Memandu { fn pandu(&self); }` |
| **impl Trait for X** | Seseorang lulus ujian dan mendapat lesen itu | `impl Memandu for Ali { … }` |
| **Trait bound** | Iklan kerja: "Mesti ada lesen memandu" | `fn upah<T: Memandu>(p: T)` |
| **Static dispatch** | Syarikat tahu tepat siapa pemandunya semasa membuat jadual | generics / `impl Trait` |
| **Dynamic dispatch** | "Pemandu bertugas hari ini" — tak tahu siapa, tapi pasti berlesen; nombor telefonnya dicari dalam senarai (vtable) | `Box<dyn Memandu>` |
| **Blanket impl** | "Sesiapa yang ada lesen kereta automatik layak dapat pas parkir" | `impl<T: Memandu> PasParkir for T` |
| **Default method** | Prosedur standard dalam buku panduan, boleh diubah suai | `fn salam(&self) { … }` dalam trait |

---

## Trait vs Interface — Perbezaan Fundamental

```
Java/PHP Interface:
  interface Printable {
      void print();  // kontrak sahaja
  }

  class Dokumen implements Printable {
      public void print() { ... }
  }
  // ↑ Hanya polymorphism runtime (vtable)
  // ↑ Tidak boleh implement untuk class yang SUDAH WUJUD
  // ↑ Tidak ada static dispatch
  // ↑ Tidak ada blanket implementations
  // ↑ Tidak ada associated types

Rust Trait — JAUH lebih berkuasa:
  trait Papar {
      fn papar(&self);              // method
      fn format(&self) -> String {  // default implementation!
          format!("Default: {:?}", self as *const _)
      }
  }

  // 1. Implement untuk type LUAR (selagi ikut orphan rule)
  // 2. Blanket impl — impl sekali untuk SEMUA types yang qualify
  // 3. Trait bounds — constraint pada generics
  // 4. Associated types — type yang berkaitan
  // 5. Static dispatch (monomorphization) — TIADA runtime overhead!
  // 6. Dynamic dispatch (dyn Trait) — polymorphism bila perlu
  // 7. Auto traits (Send, Sync) — property yang auto-derived
  // 8. Marker traits — trait tanpa method
```

---

## Peta Pembelajaran

```
Bab 1  → Trait Asas & Default Methods
Bab 2  → Associated Types vs Generic Parameters
Bab 3  → Trait Bounds — T: Trait
Bab 4  → Blanket Implementations
Bab 5  → Static Dispatch vs Dynamic Dispatch
Bab 6  → Object Safety
Bab 7  → Auto Traits — Send & Sync
Bab 8  → Marker Traits
Bab 9  → Advanced Trait Patterns
🔬     → Di Bawah Tabir: monomorphization, vtable, fat pointer
🧪     → Dari Salah ke Betul: 5 ralat trait biasa
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Plugin System & Type-Safe Builder
✅     → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: Trait Asas & Default Methods 🧱

## Lebih dari Interface Biasa

```rust
use std::fmt;

// ── Trait dengan default method ───────────────────────────────
trait BolehPapar {
    // Method yang MESTI diimplementasi
    fn nama(&self) -> &str;

    // Method dengan DEFAULT implementation!
    // Implementor BOLEH override, tapi tidak PERLU
    fn salam(&self) -> String {
        format!("Halo, saya {}!", self.nama())
    }

    fn ringkasan(&self) -> String {
        format!("[{}]", self.nama())
    }
}

struct Pekerja { nama: String, id: u32 }
struct Robot   { kod:  String }

impl BolehPapar for Pekerja {
    fn nama(&self) -> &str { &self.nama }
    // Guna default salam() dan ringkasan()
}

impl BolehPapar for Robot {
    fn nama(&self) -> &str { &self.kod }
    // Override ringkasan sahaja
    fn ringkasan(&self) -> String {
        format!("[ROBOT:{}]", self.kod)
    }
}

fn main() {
    let p = Pekerja { nama: "Ali".into(), id: 1 };
    let r = Robot   { kod: "R2D2".into() };

    println!("{}", p.salam());     // Halo, saya Ali!
    println!("{}", r.salam());     // Halo, saya R2D2!
    println!("{}", p.ringkasan()); // [Ali]     ← default
    println!("{}", r.ringkasan()); // [ROBOT:R2D2] ← override
}
```

---

## Associated Functions & Constants dalam Trait

```rust
trait Bina {
    // Associated constant
    const VERSI: &'static str;
    const MAX_SAIZ: usize = 1000; // dengan default!

    // Constructor (associated function — tiada self)
    fn baru() -> Self;
    fn dengan_nama(nama: &str) -> Self;

    // Instance method
    fn nama(&self) -> &str;

    // Consuming method
    fn ke_string(self) -> String where Self: Sized;
}

struct Rekod {
    nama: String,
    data: Vec<u8>,
}

impl Bina for Rekod {
    const VERSI: &'static str = "1.0";
    const MAX_SAIZ: usize = 500; // override default

    fn baru() -> Self {
        Rekod { nama: "tiada nama".into(), data: Vec::new() }
    }

    fn dengan_nama(nama: &str) -> Self {
        Rekod { nama: nama.into(), data: Vec::new() }
    }

    fn nama(&self) -> &str { &self.nama }

    fn ke_string(self) -> String {
        format!("Rekod({}, {} bytes)", self.nama, self.data.len())
    }
}

fn main() {
    // Guna trait methods
    let r1 = Rekod::baru();
    let r2 = Rekod::dengan_nama("Laporan");

    println!("Versi:   {}", Rekod::VERSI);     // 1.0
    println!("Max:     {}", Rekod::MAX_SAIZ);  // 500 (override)
    println!("Nama:    {}", r2.nama());
    println!("String:  {}", r2.ke_string());
}
```

---

## 🧠 Brain Teaser #1

Method mana yang menghalang trait ini dijadikan `dyn Contoh`?

```rust
trait Contoh {
    fn a(&self) -> String;
    fn b(self) -> String;
    fn c() -> Self;
    fn d(&self) -> Box<Self>;
}
```

<details>
<summary>👀 Jawapan</summary>

```text
a(&self)            → ✔ boleh dipanggil melalui dyn (masuk vtable)
b(self)             → ✔ trait KEKAL dyn compatible; cuma b() tidak boleh dipanggil
                       melalui dyn (contoh dalam std: FnOnce::call_once(self))
c() -> Self         → ✘ tiada receiver: tiada objek untuk mencari vtable
d(&self) -> Box<Self> → ✘ Self dalam jenis pulangan: saiznya tidak diketahui melalui dyn
```

Jadi `c` dan `d` yang menghalang. Betulkan dengan `where Self: Sized` pada kedua-duanya:
method itu dikecualikan daripada vtable, masih boleh dipanggil pada jenis konkrit.

**Syarat dyn compatibility** (Reference menamakannya "dyn compatible"; istilah lama:
*object safe*). Trait boleh jadi `dyn Trait` hanya jika:

- semua supertrait juga dyn compatible, dan **bukan** `Sized` sebagai supertrait;
- tiada associated const, tiada GAT;
- setiap method sama ada:
  - boleh di-dispatch: ada receiver (`&self`, `&mut self`, `self: Box<Self>`,
    `Rc<Self>`, `Arc<Self>`, `Pin<P>`), tiada parameter jenis generic, tiada `Self`
    selain pada receiver, dan bukan `async fn` / tidak pulangkan `impl Trait`; **atau**
  - dikecualikan secara eksplisit dengan `where Self: Sized`.

Ralat sebenar bila syarat dilanggar: [Ralat 2 (E0038)](#ralat-2-e0038--trait-tidak-dyn-compatible).
</details>

---

# BAB 2: Associated Types vs Generic Parameters 🔀

## Bila Guna Mana?

```rust
// ── Associated Type ─────────────────────────────────────────
// Setiap implementor ada SATU jenis output sahaja
// Lebih ergonomic — tidak perlu specify pada setiap guna

trait Iterator {
    type Item;    // ← associated type
    fn next(&mut self) -> Option<Self::Item>;
}

// Bila guna: trait mempunyai SATU jenis yang berkaitan
// Contoh: Iterator ada satu Item type sahaja

struct Counter { nilai: u32 }

impl Iterator for Counter {
    type Item = u32;    // ditetapkan di sini
    fn next(&mut self) -> Option<u32> {
        if self.nilai < 5 {
            self.nilai += 1;
            Some(self.nilai)
        } else {
            None
        }
    }
}

// ── Generic Parameter ────────────────────────────────────────
// Boleh ada BANYAK implementasi untuk type yang sama
// Perlu specify setiap kali guna

trait Tukar<T> {    // ← generic parameter
    fn tukar(&self) -> T;
}

// SATU struct boleh implement untuk BANYAK T!
struct Suhu(f64);

impl Tukar<f64> for Suhu {
    fn tukar(&self) -> f64 { self.0 }
}

impl Tukar<String> for Suhu {
    fn tukar(&self) -> String { format!("{:.1}°C", self.0) }
}

impl Tukar<u32> for Suhu {
    fn tukar(&self) -> u32 { self.0 as u32 }
}

fn main() {
    let s = Suhu(36.6);

    // Dengan associated type — jelas tanpa annotation
    let mut c = Counter { nilai: 0 };
    while let Some(v) = c.next() { print!("{} ", v); }
    println!();

    // Dengan generic — perlu annotation
    let f: f64    = s.tukar();
    let st: String = s.tukar();
    let n: u32    = s.tukar();
    println!("{} {} {}", f, st, n);
}
```

---

## Associated Types Lanjutan

```rust
use std::ops::Add;

// ── Add trait — contoh dari std ──────────────────────────────
// trait Add<Rhs = Self> {
//     type Output;
//     fn add(self, rhs: Rhs) -> Self::Output;
// }

#[derive(Debug, Clone, Copy)]
struct Vektor2D { x: f64, y: f64 }

impl Add for Vektor2D {
    type Output = Vektor2D;
    fn add(self, lain: Vektor2D) -> Vektor2D {
        Vektor2D { x: self.x + lain.x, y: self.y + lain.y }
    }
}

impl Add<f64> for Vektor2D {    // Rhs = f64 (bukan Self!)
    type Output = Vektor2D;
    fn add(self, skalar: f64) -> Vektor2D {
        Vektor2D { x: self.x + skalar, y: self.y + skalar }
    }
}

fn main() {
    let v1 = Vektor2D { x: 1.0, y: 2.0 };
    let v2 = Vektor2D { x: 3.0, y: 4.0 };

    let v3 = v1 + v2;           // Vektor + Vektor
    let v4 = v1 + 10.0;         // Vektor + f64

    println!("{:?}", v3); // Vektor2D { x: 4.0, y: 6.0 }
    println!("{:?}", v4); // Vektor2D { x: 11.0, y: 12.0 }
}
```

---

# BAB 3: Trait Bounds — T: Trait 🔗

## Pelbagai Cara Tulis Bounds

```rust
use std::fmt::{Debug, Display};

// ── Cara 1: Inline bounds ─────────────────────────────────────
fn cetak_debug<T: Debug>(x: &T) {
    println!("{:?}", x);
}

// ── Cara 2: Multiple bounds ───────────────────────────────────
fn cetak_semua<T: Debug + Display + Clone>(x: &T) {
    println!("Display: {}", x);
    println!("Debug:   {:?}", x);
    let _ = x.clone();
}

// ── Cara 3: Where clause (lebih readable untuk complex bounds) ─
fn proses<T, U>(t: &T, u: &U) -> String
where
    T: Debug + Display + Clone,
    U: Debug + PartialOrd + Default,
{
    format!("{} dan {:?}", t, u)
}

// ── Cara 4: impl Trait (argument position) ───────────────────
fn cetak_display(x: impl Display) {
    println!("{}", x);
}
// Sama seperti fn cetak_display<T: Display>(x: T)
// Tapi lebih ringkas, tiada nama type

// ── Cara 5: impl Trait (return position) ─────────────────────
fn buat_iterator() -> impl Iterator<Item = i32> {
    vec![1, 2, 3].into_iter()
    // Concrete type disembunyikan! Caller hanya nampak Iterator<Item=i32>
}

// ── Cara 6: Bound pada struct ─────────────────────────────────
struct Pembalut<T: Display> {
    nilai: T,
}

impl<T: Display + Debug> Pembalut<T> {
    fn papar(&self) {
        println!("Display: {}", self.nilai);
        println!("Debug:   {:?}", self.nilai);
    }
}

// ── Cara 7: Bound pada method sahaja (bukan struct) ───────────
struct Bekas<T> {
    nilai: T,
    // T tidak perlu implement apa-apa di sini
}

impl<T> Bekas<T> {
    fn baru(nilai: T) -> Self { Bekas { nilai } }

    // Hanya method ini yang perlu T: Display
    fn papar(&self) where T: Display {
        println!("{}", self.nilai);
    }

    // Hanya method ini yang perlu T: Clone
    fn salin(&self) -> T where T: Clone {
        self.nilai.clone()
    }
}

fn main() {
    let b = Bekas::baru(42i32);
    b.papar();              // 42 (i32: Display ✔)

    let b2 = Bekas::baru(vec![1, 2, 3]);
    // b2.papar();          // ERROR: Vec tidak implement Display
    let _ = b2.salin();     // OK: Vec: Clone ✔
}
```

---

## Higher-Ranked Trait Bounds (HRTB)

```rust
// HRTB — for<'a> — "untuk SEMUA lifetime 'a"
// Nota: `F: Fn(&str) -> usize` SUDAH bermaksud ini (elision menjana for<'a>
// secara automatik). Ditulis eksplisit di bawah untuk menunjukkan maknanya;
// anda hanya perlu menulis for<'a> sendiri bila elision tidak dapat
// menyatakan bound itu (contohnya bound pada jenis yang bukan closure).

// Contoh: fungsi yang terima closure yang borrow dari parameter
fn guna_ref<F>(fungsi: F)
where
    F: for<'a> Fn(&'a str) -> usize  // ← HRTB!
{
    let s = String::from("hello");
    let n = fungsi(&s);
    println!("Panjang: {}", n);
}

fn main() {
    guna_ref(|s| s.len());  // bekerja untuk sebarang &str

    // Tanpa HRTB, perlu specify lifetime konkrit:
    // fn guna_ref<'b, F: Fn(&'b str) -> usize>(fungsi: F, s: &'b str)
    // Ini terlalu restrictive — fungsi terikat pada 'b sahaja
}
```

---

# BAB 4: Blanket Implementations 🌐

## Implement Sekali untuk Semua

```rust
use std::fmt;

// ── Blanket impl dari std — contoh sebenar ────────────────────

// 1. ToString untuk semua type yang ada Display
//    impl<T: fmt::Display + ?Sized> ToString for T { ... }
//    Kesan: 42u32.to_string(), true.to_string(), dll

// 2. Into dari From
//    impl<T, U> Into<U> for T where U: From<T> { ... }
//    Kesan: implement From<A> for B → dapat Into<B> for A percuma!

// 3. IntoIterator untuk SEMUA Iterator
//    impl<I: Iterator> IntoIterator for I { ... }
//    Kesan: mana-mana iterator boleh terus digunakan dalam `for`.
//    (IntoIterator untuk Vec dan array pula impl KONKRIT, bukan blanket.)

// ── Tulis blanket impl sendiri ───────────────────────────────

trait Ringkas {
    fn ringkas(&self, panjang: usize) -> String;
}

// Blanket impl: Semua T yang ada Display dapat Ringkas!
impl<T: fmt::Display> Ringkas for T {
    fn ringkas(&self, panjang: usize) -> String {
        let penuh = self.to_string();
        // Kira AKSARA, bukan bait: &penuh[..n] akan panic jika n jatuh di
        // tengah aksara berbilang bait (contoh "é" atau emoji)
        if penuh.chars().count() <= panjang {
            penuh
        } else {
            let potong: String = penuh.chars().take(panjang).collect();
            format!("{potong}...")
        }
    }
}

// Sekarang SEMUA type yang ada Display ada .ringkas()!
fn main() {
    println!("{}", 42i32.ringkas(5));                    // "42"
    println!("{}", 3.14f64.ringkas(4));                  // "3.14"
    println!("{}", "Teks yang panjang sekali".ringkas(10)); // "Teks yang ..." (aksara ke-10 ialah ruang)
    println!("{}", true.ringkas(3));                     // "tru..."
}
```

---

## Blanket Impl yang Lebih Kompleks

```rust
use std::fmt;

// ── Supertrait ────────────────────────────────────────────────
// Trait yang memerlukan trait lain (inheritance-like)

trait Entiti: fmt::Debug + fmt::Display + Clone {
    fn id(&self) -> u64;
    fn nama(&self) -> &str;

    // Default method yang bergantung pada supertraits
    fn maklumat(&self) -> String {
        format!("ID: {}, Nama: {}, Debug: {:?}", self.id(), self.nama(), self)
    }
}

// ── Blanket impl untuk Entiti ─────────────────────────────────
// Mana-mana Entiti boleh di-print dengan format khas
trait EntitiCetak: Entiti {
    fn cetak_kad(&self) {
        println!("┌{}┐", "─".repeat(30));
        println!("│ ID:   {:>24} │", self.id());
        println!("│ Nama: {:>24} │", self.nama());
        println!("└{}┘", "─".repeat(30));
    }
}

// Blanket: SEMUA Entiti dapat EntitiCetak percuma!
impl<T: Entiti> EntitiCetak for T {}

// ── Contoh implementasi ───────────────────────────────────────
#[derive(Debug, Clone)]
struct PekerjaData {
    id:   u64,
    nama: String,
}

impl fmt::Display for PekerjaData {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Pekerja({}: {})", self.id, self.nama)
    }
}

impl Entiti for PekerjaData {
    fn id(&self) -> u64 { self.id }
    fn nama(&self) -> &str { &self.nama }
}

// PekerjaData kini SECARA AUTOMATIK dapat EntitiCetak!

fn main() {
    let p = PekerjaData { id: 1001, nama: "Ali Ahmad".into() };
    p.cetak_kad();   // auto dari blanket impl!
    println!("{}", p.maklumat());
}
```

---

## 🧠 Brain Teaser #2

Kenapa kod ini tidak compile, dan bagaimana betulkan?

```rust,compile_fail
trait A {
    fn kaedah(&self) -> String;
}

trait B {
    fn kaedah(&self) -> String;
}

struct Foo;

impl A for Foo {
    fn kaedah(&self) -> String { "A".into() }
}

impl B for Foo {
    fn kaedah(&self) -> String { "B".into() }
}

fn main() {
    let f = Foo;
    println!("{}", f.kaedah()); // ← ERROR! Ambiguous!
}
```

<details>
<summary>👀 Jawapan</summary>

```rust,ignore
// ERROR: multiple applicable items in scope
// Rust tidak tahu nak guna A::kaedah atau B::kaedah!

// PENYELESAIAN: Fully Qualified Syntax (FQS)

fn main() {
    let f = Foo;

    // Cara 1: Fully Qualified Syntax
    println!("{}", <Foo as A>::kaedah(&f));  // "A"
    println!("{}", <Foo as B>::kaedah(&f));  // "B"

    // Cara 2: Cast ke trait object dulu
    let a_ref: &dyn A = &f;
    println!("{}", a_ref.kaedah());  // "A"

    let b_ref: &dyn B = &f;
    println!("{}", b_ref.kaedah());  // "B"
}

// Fully Qualified Syntax juga berguna untuk:
// 1. Panggil method trait yang tersembunyi oleh method struct sendiri
// 2. Panggil associated functions dengan ambiguity
// 3. Explicit tentukan trait mana yang hendak digunakan

struct Counter { nilai: u32 }

impl Counter {
    fn method(&self) -> String { "struct method".into() }
}

trait MyTrait {
    fn method(&self) -> String;
}

impl MyTrait for Counter {
    fn method(&self) -> String { "trait method".into() }
}

fn demo() {
    let c = Counter { nilai: 0 };
    println!("{}", c.method());                           // struct method (default)
    println!("{}", <Counter as MyTrait>::method(&c));    // trait method (explicit)
}
```
</details>

---

# BAB 5: Static Dispatch vs Dynamic Dispatch ⚡

## Monomorphization vs vtable

```rust
use std::fmt::Display;

// ── Static Dispatch (impl Trait / generics) ───────────────────
// Compile-time: Rust generate kod berasingan untuk setiap type
// TIADA runtime overhead — paling laju!

fn cetak_static<T: Display>(x: &T) {
    println!("{}", x);
}
// Compiler generate:
//   fn cetak_static_i32(x: &i32)    { println!("{}", x); }
//   fn cetak_static_f64(x: &f64)    { println!("{}", x); }
//   fn cetak_static_str(x: &&str)   { println!("{}", x); }
// (monomorphization)

// ── Dynamic Dispatch (dyn Trait) ──────────────────────────────
// Runtime: guna vtable (pointer ke implementation)
// Ada overhead (pointer indirection) tapi lebih flexible

fn cetak_dynamic(x: &dyn Display) {
    println!("{}", x);
}
// Satu fungsi sahaja — guna vtable pointer untuk dispatch

// ── Perbandingan ──────────────────────────────────────────────
fn main() {
    let n = 42i32;
    let f = 3.14f64;
    let s = "hello";

    // Static — resolve pada compile time
    cetak_static(&n);
    cetak_static(&f);
    cetak_static(&s);

    // Dynamic — resolve pada runtime
    cetak_dynamic(&n);
    cetak_dynamic(&f);
    cetak_dynamic(&s);

    // PALING KETARA dalam koleksi!

    // ✔ Static — Vec hanya satu type
    let nombor: Vec<i32> = vec![1, 2, 3];
    for n in &nombor { cetak_static(n); }

    // ✔ Dynamic — Vec dengan pelbagai type (perlu Box atau &)
    let campur: Vec<Box<dyn Display>> = vec![
        Box::new(1i32),
        Box::new(3.14f64),
        Box::new("hello"),
    ];
    for item in &campur { cetak_dynamic(item.as_ref()); }
}
```

---

## Return impl Trait vs dyn Trait

```rust
use std::fmt::Display;

// ── impl Trait dalam return position ─────────────────────────
// ✔ Zero overhead — concrete type diketahui compile time
// ✗ Hanya SATU concrete type boleh direturn!

fn buat_genap(n: u32) -> impl Iterator<Item = u32> {
    (0..n).filter(|x| x % 2 == 0)
    // Concrete type: Filter<Range<u32>, {closure}>
}

// ── dyn Trait dalam return position ──────────────────────────
// ✔ Boleh return type yang BERBEZA
// ✗ Ada overhead (heap allocation dengan Box)

fn buat_iterator(pakai_genap: bool) -> Box<dyn Iterator<Item = u32>> {
    if pakai_genap {
        Box::new((0..10).filter(|x| x % 2 == 0))
    } else {
        Box::new((0..10).filter(|x| x % 2 != 0))
        // Type berbeza! Perlu dyn
    }
}

// ── Bila guna mana? ───────────────────────────────────────────
// impl Trait → default choice, bila type sama
// dyn Trait  → bila perlu runtime polymorphism (plugin, callbacks)

fn main() {
    // impl Trait
    for n in buat_genap(10) { print!("{} ", n); }
    println!();

    // dyn Trait
    for n in buat_iterator(true)  { print!("{} ", n); }
    println!();
    for n in buat_iterator(false) { print!("{} ", n); }
    println!();
}
```

---

# BAB 6: Object Safety 🔐

## Bila Trait Boleh Jadi dyn Trait

```rust
// Object-safe trait (boleh jadi dyn Trait):
trait ObjekSelamat {
    fn kaedah(&self) -> String;
    fn kaedah_mut(&mut self) -> String;
    fn kaedah_box(self: Box<Self>) -> String; // Box<Self> OK!

    // Method dengan where Self: Sized di-exclude dari vtable
    fn guna_hanya_konkrit(&self) where Self: Sized {
        // Boleh ada di sini, tapi tidak accessible dari dyn Trait
    }
}

// TIDAK object-safe — ada Self dalam return type
trait TidakSelamat {
    fn klon(&self) -> Self;          // ← Self sebagai return type
    fn buat() -> Self;               // ← associated function
    fn bandingkan<T>(&self, lain: T); // ← generic method
}

// Cara buat Clone-like yang object-safe
trait KlonSelamat {
    fn klon_kotak(&self) -> Box<dyn KlonSelamat>;  // OK!
}

// Contoh guna
fn guna_trait_objek(x: &dyn ObjekSelamat) {
    println!("{}", x.kaedah());
    // x.guna_hanya_konkrit(); // ERROR! Tidak accessible dari dyn
}
```

---

# BAB 7: Auto Traits — Send & Sync 🚀

## Property yang Dicipta Secara Automatik

```rust
use std::sync::{Arc, Mutex};
use std::thread;
use std::cell::RefCell;
use std::rc::Rc;

// ── Send — selamat untuk HANTAR ke thread lain ───────────────
// Auto-derived kalau semua field adalah Send

struct DataSelamat {
    nama:   String,    // String: Send ✔
    kiraan: u32,       // u32: Send ✔
}
// DataSelamat auto: Send ✔

struct DataTidakSelamat {
    ptr: *mut i32,     // raw pointer: TIDAK Send ✗
}
// DataTidakSelamat auto: !Send

// ── Sync — selamat untuk SHARE antara thread (via &T) ────────
// T: Sync ⟺ &T: Send

// Arc<T> adalah Send + Sync kalau T: Send + Sync
// Rc<T> adalah BUKAN Send atau Sync (tiada atomic reference counting)
// RefCell<T> adalah Send tapi BUKAN Sync
// Mutex<T> adalah Send + Sync kalau T: Send

fn demo_send_sync() {
    // ✔ String: Send — boleh hantar ke thread
    let s = String::from("hello");
    thread::spawn(move || println!("{}", s)).join().unwrap();

    // ✔ Arc<T>: Send + Sync — boleh share
    let shared = Arc::new(Mutex::new(0i32));
    let klon = Arc::clone(&shared);
    thread::spawn(move || {
        *klon.lock().unwrap() += 1;
    }).join().unwrap();

    // ❌ Rc<T>: BUKAN Send — compile error!
    // let rc = Rc::new(42);
    // thread::spawn(move || println!("{}", rc)); // ERROR!

    // ❌ RefCell<T>: BUKAN Sync — tidak boleh dikongsi melalui & antara thread
    // let rf = RefCell::new(42);
    // thread::scope(|s| {
    //     s.spawn(|| *rf.borrow());  // ERROR E0277: `RefCell<i32>` cannot be
    // });                            // shared between threads safely
    // (Dengan thread::spawn biasa, ralat 'static muncul dahulu, jadi
    //  thread::scope digunakan di sini untuk menunjukkan ralat Sync.)
}

// ── Implement manual (UNSAFE!) ────────────────────────────────
// Hanya bila anda TAHU ia selamat tapi compiler tidak tahu

struct CustomPtr(*mut i32);

// UNSAFE: kita jamin tidak ada data race
unsafe impl Send for CustomPtr {}
unsafe impl Sync for CustomPtr {}

// ── Menjadikan jenis BUKAN Send/Sync ─────────────────────────
// Sintaks `impl !Send for T {}` (negative impl) masih UNSTABLE
// (#![feature(negative_impls)]). Cara stabil: tambah field PhantomData
// kepada jenis yang sendiri bukan Send/Sync.
use std::marker::PhantomData;

struct TidakBolehHantar {
    _tidak_send: PhantomData<*mut u8>, // raw pointer → !Send, !Sync
}
// TidakBolehHantar auto !Send, !Sync kerana *mut u8
```

---

## PhantomData — Ghost Type Parameters

```rust
use std::marker::PhantomData;

// PhantomData<T> — "pura-pura" ada T tapi tidak simpan apa-apa
// Guna untuk:
// 1. Bawa lifetime
// 2. Bawa variance
// 3. Elak Send/Sync (seperti di atas)
// 4. Type-state pattern

// ── Type-state pattern dengan PhantomData ────────────────────
struct Dikunci;
struct Dibuka;

struct Kunci<Keadaan> {
    kunci_rahsia: u32,
    _keadaan:     PhantomData<Keadaan>,
}

impl Kunci<Dikunci> {
    fn baru(kunci: u32) -> Self {
        Kunci { kunci_rahsia: kunci, _keadaan: PhantomData }
    }

    fn buka(self, kata_laluan: u32) -> Option<Kunci<Dibuka>> {
        if self.kunci_rahsia == kata_laluan {
            Some(Kunci { kunci_rahsia: self.kunci_rahsia, _keadaan: PhantomData })
        } else {
            None
        }
    }
}

impl Kunci<Dibuka> {
    fn guna(&self) -> String {
        "Kunci sedang digunakan!".into()
    }

    fn kunci_semula(self) -> Kunci<Dikunci> {
        Kunci { kunci_rahsia: self.kunci_rahsia, _keadaan: PhantomData }
    }
}

fn main() {
    let kunci = Kunci::<Dikunci>::baru(1234);
    // kunci.guna(); // ERROR! Kunci masih dikunci!

    if let Some(dibuka) = kunci.buka(1234) {
        println!("{}", dibuka.guna()); // OK!
        let _semula = dibuka.kunci_semula();
        // _semula.guna(); // ERROR! Dikunci semula!
    }
}
```

---

# BAB 8: Marker Traits 🏷️

## Trait Tanpa Method

```rust
// Marker trait = trait tanpa method
// Digunakan sebagai "label" atau "constraint"

// ── Dari std ──────────────────────────────────────────────────
// Copy   → boleh copy bitwise
// Send   → boleh hantar ke thread lain
// Sync   → boleh share antara thread
// Sized  → saiz diketahui pada compile time
// Unpin  → boleh dipindah selepas Pin

// ── Tulis marker trait sendiri ───────────────────────────────
// Untuk type-level tagging

trait DataSensitif {}
trait DataAwam {}

struct IC(String);
struct Nama(String);

impl DataSensitif for IC {}    // IC adalah data sensitif
impl DataAwam for Nama {}      // Nama adalah data awam

// Fungsi yang hanya terima data awam
fn log_data<T: DataAwam + std::fmt::Debug>(data: &T) {
    println!("Log: {:?}", data);
}

// Fungsi yang hanya terima data sensitif — perlu extra care
fn proses_sensitif<T: DataSensitif>(data: &T) {
    println!("Proses data sensitif...");
    // Tidak log! Tidak print ke console!
}

// ── Sealed trait menggunakan marker ──────────────────────────
mod sealed {
    pub trait Tertutup {}
    impl Tertutup for i32  {}
    impl Tertutup for f64  {}
    impl Tertutup for bool {}
    // Orang luar tidak boleh implement Tertutup!
}

// Mesti `pub`: sealing hanya bermakna untuk CRATE LAIN. Dalam crate yang
// sama, sesiapa pun boleh melaksanakan sealed::Tertutup.
pub trait BolehKira: sealed::Tertutup {
    fn kira(&self) -> f64;
}

impl BolehKira for i32  { fn kira(&self) -> f64 { *self as f64 } }
impl BolehKira for f64  { fn kira(&self) -> f64 { *self } }
impl BolehKira for bool { fn kira(&self) -> f64 { if *self { 1.0 } else { 0.0 } } }

// Crate lain yang guna library ini tidak boleh implement BolehKira untuk
// jenis mereka: mereka tidak dapat menamakan sealed::Tertutup.
// Penerangan penuh: Orphan Rule › Sealed Trait.
```

---

# BAB 9: Advanced Trait Patterns 🎯

## Trait Composition

```rust
use std::fmt;

// ── Supertrait — inheritance-like ────────────────────────────
trait Haiwan: fmt::Display + fmt::Debug {
    fn nama(&self) -> &str;
    fn bunyi(&self) -> &str;
    fn bergerak(&self) -> String {
        format!("{} bergerak", self.nama())
    }
}

trait HaiwanPeliharaan: Haiwan {
    fn pemilik(&self) -> &str;
    fn penuh_kasih(&self) -> String {
        format!("{} milik {} membuat bunyi {}", self.nama(), self.pemilik(), self.bunyi())
    }
}

// ── Conditional implementation ────────────────────────────────
use std::ops::Add;

#[derive(Debug, Clone, Copy)]
struct Kotak<T> { lebar: T, tinggi: T }

// Luas hanya boleh dikira kalau T boleh didarab dan ditambah
impl<T: Add<Output = T> + std::ops::Mul<Output = T> + Copy> Kotak<T> {
    fn luas(&self) -> T {
        self.lebar * self.tinggi
    }
}

// Papar hanya kalau T: Display
impl<T: fmt::Display> fmt::Display for Kotak<T> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Kotak({}×{})", self.lebar, self.tinggi)
    }
}

fn main() {
    let k = Kotak { lebar: 5, tinggi: 3 };
    println!("Luas: {}", k.luas());  // 15
    println!("{}", k);               // Kotak(5×3)

    let kf = Kotak { lebar: 2.5f64, tinggi: 4.0 };
    println!("Luas: {}", kf.luas()); // 10  (Display untuk f64 tidak cetak ".0"; {:?} cetak 10.0)
}
```

---

## GAT — Generic Associated Types (Rust 1.65+)

```rust
// Generic Associated Types — associated types yang boleh ada generics!

trait Koleksi {
    // GAT: Iter<'a> adalah associated type dengan lifetime parameter
    type Iter<'a> where Self: 'a;

    fn iter(&self) -> Self::Iter<'_>;
    fn masuk(&mut self, nilai: i32);
}

struct Timbunan(Vec<i32>);

impl Koleksi for Timbunan {
    type Iter<'a> = std::slice::Iter<'a, i32>;

    fn iter(&self) -> std::slice::Iter<'_, i32> {
        self.0.iter()
    }

    fn masuk(&mut self, nilai: i32) {
        self.0.push(nilai);
    }
}

fn main() {
    let mut t = Timbunan(vec![]);
    t.masuk(1);
    t.masuk(2);
    t.masuk(3);

    for n in t.iter() {
        print!("{} ", n);
    }
    println!();
}
```

---

## Impl Trait dalam Trait (RPITIT — Rust 1.75+)

```rust
use std::fmt;

// Return Position impl Trait in Trait
// Sebelum ini, tidak boleh guna impl Trait dalam trait!

trait Pemproses {
    // Sekarang boleh!
    fn proses(&self) -> impl Iterator<Item = i32>;
    fn transformasi(&self, n: i32) -> impl fmt::Display;
}

struct PembahagianDua;

impl Pemproses for PembahagianDua {
    fn proses(&self) -> impl Iterator<Item = i32> {
        (1..=10).filter(|n| n % 2 == 0)
    }

    fn transformasi(&self, n: i32) -> impl fmt::Display {
        n * n  // return i32 yang impl Display
    }
}

fn main() {
    let p = PembahagianDua;
    for n in p.proses() { print!("{} ", n); }
    println!();
    println!("{}", p.transformasi(5));
}
```

> ⚠️ Trait yang ada method RPITIT (`-> impl Trait`) atau `async fn` **tidak** dyn
> compatible: setiap jenis memulangkan jenis berbeza, jadi tiada tandatangan tunggal untuk
> vtable. Perlukan `dyn`? Pulangkan `Box<dyn Iterator<Item = i32>>` (atau
> `Pin<Box<dyn Future>>`) sebagai ganti.

---

# 🔬 Di Bawah Tabir: Monomorphization, vtable dan Fat Pointer

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Fungsi generic `fn f<T: Trait>(x: T)` disalin **sekali bagi setiap jenis** yang digunakan (*monomorphization*). Setiap salinan boleh di-inline dan dioptimumkan untuk jenis itu |
| **Masa compile** | Untuk setiap pasangan (jenis, trait) yang dijadikan `dyn`, compiler membina satu **vtable**: jadual pointer kepada method, ditambah maklumat saiz, alignment dan fungsi drop |
| **Masa compile** | *Coherence*: compiler memastikan setiap pasangan (trait, jenis) ada paling banyak satu `impl` (lihat [Orphan Rule](orphan_rule.md)) |
| **Masa runtime** | `&dyn Trait` / `Box<dyn Trait>` ialah **fat pointer**: pointer ke data + pointer ke vtable. Diukur: `&String` 8 bait, `&dyn Display` 16 bait, `Box<dyn Display>` 16 bait (64-bit) |
| **Masa runtime** | Panggilan method melalui `dyn` = baca alamat dari vtable, kemudian panggil. Biasanya tidak boleh di-inline |

| | Static dispatch (generics, `impl Trait`) | Dynamic dispatch (`dyn Trait`) |
|---|---|---|
| Bila jenis diketahui | Masa compile | Masa runtime |
| Saiz binari | Satu salinan setiap jenis | Satu salinan + vtable |
| Inlining | Ya | Biasanya tidak |
| Koleksi pelbagai jenis (`Vec`) | Tidak | Ya |
| Syarat pada trait | Tiada | Trait mesti *dyn compatible* |

Panduan: guna generics secara lalai; guna `dyn` bila anda **memerlukan** jenis berbeza
dalam satu koleksi, plugin yang dipilih semasa runtime, atau untuk mengecilkan saiz binari.
Jangan teka prestasinya: ukur jika ia penting.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Trait Biasa

Output di bawah ialah output sebenar `cargo build` (rustc 1.100.1, edition 2024; pada
Windows laluan dipapar `src\main.rs`).

## Ralat 1: E0277 — jenis tidak memenuhi trait bound

```rust,compile_fail,E0277
use std::fmt::Display;

struct Produk {
    nama: String,
}

fn cetak_label<T: Display>(item: T) {
    println!("[{item}]");
}

fn main() {
    let p = Produk { nama: String::from("Beras 5kg") };
    cetak_label(p);
}
```

```text
error[E0277]: `Produk` doesn't implement `std::fmt::Display`
  --> src/main.rs:13:17
   |
13 |     cetak_label(p);
   |     ----------- ^ unsatisfied trait bound
   |     |
   |     required by a bound introduced by this call
   |
help: the trait `std::fmt::Display` is not implemented for `Produk`
  --> src/main.rs:3:1
   |
 3 | struct Produk {
   | ^^^^^^^^^^^^^
note: required by a bound in `cetak_label`
  --> src/main.rs:7:19
   |
 7 | fn cetak_label<T: Display>(item: T) {
   |                   ^^^^^^^ required by this bound in `cetak_label`
```

Baca dari bawah: `note` menunjuk **bound** yang menuntut `Display`; `help` menunjuk jenis
yang tidak memenuhinya. `Display` tidak boleh di-`derive` (ia untuk paparan kepada
pengguna, jadi anda yang menentukan formatnya):

```rust
use std::fmt::{self, Display};

struct Produk {
    nama: String,
}

impl Display for Produk {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.nama)
    }
}

fn cetak_label<T: Display>(item: T) {
    println!("[{item}]");
}

fn main() {
    let p = Produk { nama: String::from("Beras 5kg") };
    cetak_label(p); // [Beras 5kg]
}
```

## Ralat 2: E0038 — trait tidak dyn compatible

```rust,compile_fail,E0038
trait Bentuk {
    fn luas(&self) -> f64;
    fn salin(&self) -> Self;
}

struct Bulatan {
    j: f64,
}

impl Bentuk for Bulatan {
    fn luas(&self) -> f64 { 3.14159 * self.j * self.j }
    fn salin(&self) -> Self { Bulatan { j: self.j } }
}

fn main() {
    let bentuk: Vec<Box<dyn Bentuk>> = vec![Box::new(Bulatan { j: 1.0 })];
    println!("{}", bentuk[0].luas());
}
```

```text
error[E0038]: the trait `Bentuk` is not dyn compatible
  --> src/main.rs:16:29
   |
16 |     let bentuk: Vec<Box<dyn Bentuk>> = vec![Box::new(Bulatan { j: 1.0 })];
   |                             ^^^^^^ `Bentuk` is not dyn compatible
   |
note: for a trait to be dyn compatible it needs to allow building a vtable
      for more information, visit <https://doc.rust-lang.org/reference/items/traits.html#dyn-compatibility>
  --> src/main.rs:3:24
   |
 1 | trait Bentuk {
   |       ------ this trait is not dyn compatible...
 2 |     fn luas(&self) -> f64;
 3 |     fn salin(&self) -> Self;
   |                        ^^^^ ...because method `salin` references the `Self` type in its return type
   = help: consider moving `salin` to another trait
   = help: only type `Bulatan` implements `Bentuk`; consider using it directly instead.
```

**Kenapa:** melalui `dyn Bentuk`, compiler tidak tahu jenis sebenar, jadi tidak tahu saiz
`Self` yang perlu dipulangkan. (Istilah lama untuk "dyn compatible" ialah *object safe*.)
Selain cadangan compiler, anda boleh kecualikan method itu daripada vtable dengan
`where Self: Sized`:

```rust
trait Bentuk {
    fn luas(&self) -> f64;
    fn salin(&self) -> Self
    where
        Self: Sized; // tidak tersedia melalui dyn, tetapi trait kini dyn compatible
}

struct Bulatan {
    j: f64,
}

impl Bentuk for Bulatan {
    fn luas(&self) -> f64 { 3.14159 * self.j * self.j }
    fn salin(&self) -> Self { Bulatan { j: self.j } }
}

fn main() {
    let bentuk: Vec<Box<dyn Bentuk>> = vec![Box::new(Bulatan { j: 1.0 })];
    println!("{}", bentuk[0].luas()); // 3.14159
    let b2 = Bulatan { j: 2.0 }.salin(); // masih boleh pada jenis konkrit
    println!("{}", b2.luas());
}
```

## Ralat 3: E0599 — trait wujud tetapi tidak dalam skop

```rust,compile_fail,E0599
mod harga {
    pub trait Diskaun {
        fn selepas_diskaun(&self, peratus: u32) -> u32;
    }
    impl Diskaun for u32 {
        fn selepas_diskaun(&self, peratus: u32) -> u32 {
            self * (100 - peratus) / 100
        }
    }
}

fn main() {
    let harga_sen: u32 = 1290;
    println!("{}", harga_sen.selepas_diskaun(10));
}
```

```text
error[E0599]: no method named `selepas_diskaun` found for type `u32` in the current scope
  --> src/main.rs:14:30
   |
 3 |         fn selepas_diskaun(&self, peratus: u32) -> u32;
   |            --------------- the method is available for `u32` here
...
14 |     println!("{}", harga_sen.selepas_diskaun(10));
   |                              ^^^^^^^^^^^^^^^ method not found in `u32`
   |
   = help: items from traits can only be used if the trait is in scope
help: trait `Diskaun` which provides `selepas_diskaun` is implemented but not in scope; perhaps you want to import it
   |
 1 + use crate::harga::Diskaun;
   |
```

**Prinsip:** method trait hanya boleh dipanggil bila trait itu di-`use`. Inilah sebab anda
menulis `use std::io::Write;` sebelum `write_all`, atau `use std::fmt::Write;` sebelum
`write!` pada `String`. Cadangan compiler di sini tepat: tambah
`use crate::harga::Diskaun;`.

## Ralat 4: E0782 — trait digunakan sebagai jenis tanpa `dyn`

```rust,compile_fail,E0782
trait Papar {
    fn papar(&self) -> String;
}

struct Notis;

impl Papar for Notis {
    fn papar(&self) -> String { String::from("Kedai tutup jam 10 malam") }
}

fn main() {
    let item: Box<Papar> = Box::new(Notis);
    println!("{}", item.papar());
}
```

```text
error[E0782]: expected a type, found a trait
  --> src/main.rs:12:19
   |
12 |     let item: Box<Papar> = Box::new(Notis);
   |                   ^^^^^
   |
help: you can add the `dyn` keyword if you want a trait object
   |
12 |     let item: Box<dyn Papar> = Box::new(Notis);
   |                   +++
```

Sejak edition 2021, `dyn` wajib supaya jelas di mana dynamic dispatch berlaku. (Kod lama
dari edition 2015/2018 mungkin masih menulis `Box<Papar>`.)

## Ralat 5: E0599 — type-state builder menolak objek yang belum lengkap

Dalam [Makmal](#-makmal-plugin-system--type-safe-builder), builder hanya ada method
`bina()` bila **ketiga-tiga** field sudah diset. Terlupa `.penerima(...)`:

```text
error[E0599]: no method named `bina` found for struct `PembinaPesan<SudahAda, SudahAda, BelumAda>` in the current scope
   --> src/main.rs:178:10
    |
 80 | struct PembinaPesan<Tajuk, Kandungan, Penerima> {
    | ----------------------------------------------- method `bina` not found for this struct
...
175 |     let pesan = PembinaPesan::baru()
176 |         .tajuk("Laporan Bulanan")
177 |         .kandungan("Kehadiran 95% bulan ini")
178 |         .bina(); // terlupa .penerima(...)
    |          ^^^^ method not found in `PembinaPesan<SudahAda, SudahAda, BelumAda>`
    |
    = note: the method was found for `PembinaPesan<SudahAda, SudahAda, SudahAda>`
```

Ini ralat yang **dikehendaki**: jenis `PembinaPesan<SudahAda, SudahAda, BelumAda>` itu
sendiri memberitahu field mana yang belum diset. Kesilapan yang dalam bahasa lain hanya
dikesan semasa runtime (atau tidak langsung) kini ralat compile.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …guna `Box<dyn Trait>` di mana-mana "supaya fleksibel" | Setiap panggilan melalui vtable, alokasi heap untuk setiap objek | Generics secara lalai; `dyn` bila perlu koleksi pelbagai jenis |
| …buat fungsi generic dengan 10 jenis berbeza | 10 salinan dalam binari (lebih besar, compile lebih lama) | Biasanya tiada masalah; kalau binari terlalu besar, pertimbangkan `dyn` |
| …guna `Deref` untuk meniru "pewarisan" | Method jenis dalam "terpancar" ke luar secara mengelirukan | Komposisi + delegasi eksplisit, atau trait |
| …derive `PartialOrd`/`Ord` pada struct | Field dibanding **mengikut susunan deklarasi** (lihat soalan 5) | Tulis `sort_by` / `impl Ord` sendiri jika susunan lain dikehendaki |
| …tambah method baru (tanpa default) pada trait awam dalam library | Semua `impl` pengguna rosak | Beri default method, atau guna [sealed trait](orphan_rule.md#sealed-trait--hadkan-siapa-boleh-implement) |

---

# 🏗️ Makmal: Plugin System & Type-Safe Builder

> 🎯 **Objektif:** guna `dyn Trait` untuk koleksi pelbagai jenis (plugin), dan generics +
> `PhantomData` untuk membuat kesilapan menjadi ralat compile (builder).

**Kod permulaan.** Ia compile, tetapi akan *panic* sehingga enam `todo!()` diganti.

```rust
use std::collections::HashMap;

// ─── BAHAGIAN 1: Plugin System (dyn Trait) ───────────────────

trait Plugin: std::fmt::Debug {
    fn nama(&self) -> &str;
    fn versi(&self) -> &str;
    fn laksana(&self, input: &str) -> String;
    fn boleh_guna(&self, _konteks: &HashMap<String, String>) -> bool {
        true // default: sentiasa boleh guna
    }
}

// Plugins yang berbeza
#[derive(Debug)]
struct PluginBesarkan;

impl Plugin for PluginBesarkan {
    fn nama(&self) -> &str    { "Besarkan" }
    fn versi(&self) -> &str   { "1.0" }
    fn laksana(&self, input: &str) -> String { input.to_uppercase() }
}

#[derive(Debug)]
struct PluginBalik;

impl Plugin for PluginBalik {
    fn nama(&self) -> &str    { "Balik" }
    fn versi(&self) -> &str   { "1.0" }
    fn laksana(&self, input: &str) -> String {
        todo!("Tugasan 1")
    }
}

#[derive(Debug)]
struct PluginHitung { huruf: char }

impl Plugin for PluginHitung {
    fn nama(&self) -> &str    { "Hitung" }
    fn versi(&self) -> &str   { "1.0" }
    fn laksana(&self, input: &str) -> String {
        todo!("Tugasan 1")
    }
}

struct RegistriPlugin {
    plugins: Vec<Box<dyn Plugin>>,
}

impl RegistriPlugin {
    fn baru() -> Self { RegistriPlugin { plugins: Vec::new() } }

    fn daftar(&mut self, plugin: Box<dyn Plugin>) {
        println!("Plugin '{}' v{} didaftarkan", plugin.nama(), plugin.versi());
        self.plugins.push(plugin);
    }

    fn laksana_semua(&self, input: &str) -> Vec<(String, String)> {
        todo!("Tugasan 2")
    }

    fn cari(&self, nama: &str) -> Option<&dyn Plugin> {
        todo!("Tugasan 2")
    }
}

// ─── BAHAGIAN 2: Type-Safe Builder (generics + PhantomData) ─

use std::marker::PhantomData;

// State types
struct BelumAda;
struct SudahAda;

struct PembinaPesan<Tajuk, Kandungan, Penerima> {
    tajuk:     Option<String>,
    kandungan: Option<String>,
    penerima:  Option<String>,
    _t: PhantomData<(Tajuk, Kandungan, Penerima)>,
}

impl PembinaPesan<BelumAda, BelumAda, BelumAda> {
    fn baru() -> Self {
        PembinaPesan {
            tajuk: None, kandungan: None, penerima: None,
            _t: PhantomData,
        }
    }
}

impl<K, P> PembinaPesan<BelumAda, K, P> {
    fn tajuk(self, tajuk: &str)
        -> PembinaPesan<SudahAda, K, P>
    {
        PembinaPesan {
            tajuk:     Some(tajuk.into()),
            kandungan: self.kandungan,
            penerima:  self.penerima,
            _t:        PhantomData,
        }
    }
}

impl<T, P> PembinaPesan<T, BelumAda, P> {
    fn kandungan(self, kandungan: &str)
        -> PembinaPesan<T, SudahAda, P>
    {
        PembinaPesan {
            tajuk:     self.tajuk,
            kandungan: Some(kandungan.into()),
            penerima:  self.penerima,
            _t:        PhantomData,
        }
    }
}

impl<T, K> PembinaPesan<T, K, BelumAda> {
    fn penerima(self, penerima: &str)
        -> PembinaPesan<T, K, SudahAda>
    {
        todo!("Tugasan 3")
    }
}

// Hanya boleh build bila SEMUA field sudah diset!
impl PembinaPesan<SudahAda, SudahAda, SudahAda> {
    fn bina(self) -> Pesan {
        todo!("Tugasan 3")
    }
}

#[derive(Debug)]
struct Pesan {
    tajuk:     String,
    kandungan: String,
    penerima:  String,
}

// ─── Demo ─────────────────────────────────────────────────────

fn main() {
    println!("=== Plugin System ===\n");

    let mut reg = RegistriPlugin::baru();
    reg.daftar(Box::new(PluginBesarkan));
    reg.daftar(Box::new(PluginBalik));
    reg.daftar(Box::new(PluginHitung { huruf: 'a' }));

    println!("\nLaksana semua plugin pada 'halo dunia':");
    for (nama, hasil) in reg.laksana_semua("halo dunia") {
        println!("  {:10} → {}", nama, hasil);
    }

    if let Some(plugin) = reg.cari("Balik") {
        println!("\nPlugin Balik: {}", plugin.laksana("Rust"));
    }

    println!("\n=== Type-Safe Builder ===\n");

    // Mesti set semua field — compiler enforce!
    let pesan = PembinaPesan::baru()
        .tajuk("Laporan Bulanan")
        .kandungan("Kehadiran 95% bulan ini")
        .penerima("ketua@example.com")
        .bina();         // Hanya boleh panggil bila semua set!

    println!("{:#?}", pesan);

    // Ini tidak akan compile!
    // let tidak_lengkap = PembinaPesan::baru()
    //     .tajuk("Tanpa kandungan")
    //     .bina(); // ERROR: tidak ada method bina() untuk keadaan ini!
}
```

**Tugasan:**

1. **Plugin:** `PluginBalik::laksana` pulangkan input terbalik; `PluginHitung::laksana`
   pulangkan `"<huruf>: <n> kali dalam '<input>'"`.
2. **Registri:** `laksana_semua` pulangkan `(nama, hasil)` untuk setiap plugin, ikut
   susunan daftar; `cari` pulangkan `Option<&dyn Plugin>`. (Petunjuk: `Box::as_ref`.)
3. **Builder:** tulis peralihan `penerima` (`BelumAda` → `SudahAda`) dan `bina()`.
   Kemudian cuba buang `.penerima(...)` dalam `main`: ralat apa yang anda dapat?
4. **Soalan:** kenapa `RegistriPlugin` menyimpan `Vec<Box<dyn Plugin>>` dan bukan
   `Vec<T>`? Kenapa `bina()` boleh `unwrap()` tanpa risiko panic?

**Tingkah laku dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
=== Plugin System ===

Plugin 'Besarkan' v1.0 didaftarkan
Plugin 'Balik' v1.0 didaftarkan
Plugin 'Hitung' v1.0 didaftarkan

Laksana semua plugin pada 'halo dunia':
  Besarkan   → HALO DUNIA
  Balik      → ainud olah
  Hitung     → a: 2 kali dalam 'halo dunia'

Plugin Balik: tsuR

=== Type-Safe Builder ===

Pesan {
    tajuk: "Laporan Bulanan",
    kandungan: "Kehadiran 95% bulan ini",
    penerima: "ketua@example.com",
}
```

<details>
<summary>💡 Petunjuk</summary>

- Terbalik: `input.chars().rev().collect()`.
- `self.plugins.iter().map(|p| (p.nama().to_string(), p.laksana(input))).collect()`
- `self.plugins.iter().find(|p| p.nama() == nama).map(|p| p.as_ref())`
- `penerima` sama bentuk dengan `tajuk` dan `kandungan`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::collections::HashMap;

// ─── BAHAGIAN 1: Plugin System (dyn Trait) ───────────────────

trait Plugin: std::fmt::Debug {
    fn nama(&self) -> &str;
    fn versi(&self) -> &str;
    fn laksana(&self, input: &str) -> String;
    fn boleh_guna(&self, _konteks: &HashMap<String, String>) -> bool {
        true // default: sentiasa boleh guna
    }
}

// Plugins yang berbeza
#[derive(Debug)]
struct PluginBesarkan;

impl Plugin for PluginBesarkan {
    fn nama(&self) -> &str    { "Besarkan" }
    fn versi(&self) -> &str   { "1.0" }
    fn laksana(&self, input: &str) -> String { input.to_uppercase() }
}

#[derive(Debug)]
struct PluginBalik;

impl Plugin for PluginBalik {
    fn nama(&self) -> &str    { "Balik" }
    fn versi(&self) -> &str   { "1.0" }
    fn laksana(&self, input: &str) -> String {
        input.chars().rev().collect()
    }
}

#[derive(Debug)]
struct PluginHitung { huruf: char }

impl Plugin for PluginHitung {
    fn nama(&self) -> &str    { "Hitung" }
    fn versi(&self) -> &str   { "1.0" }
    fn laksana(&self, input: &str) -> String {
        let kiraan = input.chars().filter(|&c| c == self.huruf).count();
        format!("{}: {} kali dalam '{}'", self.huruf, kiraan, input)
    }
}

struct RegistriPlugin {
    plugins: Vec<Box<dyn Plugin>>,
}

impl RegistriPlugin {
    fn baru() -> Self { RegistriPlugin { plugins: Vec::new() } }

    fn daftar(&mut self, plugin: Box<dyn Plugin>) {
        println!("Plugin '{}' v{} didaftarkan", plugin.nama(), plugin.versi());
        self.plugins.push(plugin);
    }

    fn laksana_semua(&self, input: &str) -> Vec<(String, String)> {
        self.plugins.iter()
            .map(|p| (p.nama().to_string(), p.laksana(input)))
            .collect()
    }

    fn cari(&self, nama: &str) -> Option<&dyn Plugin> {
        self.plugins.iter()
            .find(|p| p.nama() == nama)
            .map(|p| p.as_ref())
    }
}

// ─── BAHAGIAN 2: Type-Safe Builder (generics + PhantomData) ─

use std::marker::PhantomData;

// State types
struct BelumAda;
struct SudahAda;

struct PembinaPesan<Tajuk, Kandungan, Penerima> {
    tajuk:     Option<String>,
    kandungan: Option<String>,
    penerima:  Option<String>,
    _t: PhantomData<(Tajuk, Kandungan, Penerima)>,
}

impl PembinaPesan<BelumAda, BelumAda, BelumAda> {
    fn baru() -> Self {
        PembinaPesan {
            tajuk: None, kandungan: None, penerima: None,
            _t: PhantomData,
        }
    }
}

impl<K, P> PembinaPesan<BelumAda, K, P> {
    fn tajuk(self, tajuk: &str)
        -> PembinaPesan<SudahAda, K, P>
    {
        PembinaPesan {
            tajuk:     Some(tajuk.into()),
            kandungan: self.kandungan,
            penerima:  self.penerima,
            _t:        PhantomData,
        }
    }
}

impl<T, P> PembinaPesan<T, BelumAda, P> {
    fn kandungan(self, kandungan: &str)
        -> PembinaPesan<T, SudahAda, P>
    {
        PembinaPesan {
            tajuk:     self.tajuk,
            kandungan: Some(kandungan.into()),
            penerima:  self.penerima,
            _t:        PhantomData,
        }
    }
}

impl<T, K> PembinaPesan<T, K, BelumAda> {
    fn penerima(self, penerima: &str)
        -> PembinaPesan<T, K, SudahAda>
    {
        PembinaPesan {
            tajuk:     self.tajuk,
            kandungan: self.kandungan,
            penerima:  Some(penerima.into()),
            _t:        PhantomData,
        }
    }
}

// Hanya boleh build bila SEMUA field sudah diset!
impl PembinaPesan<SudahAda, SudahAda, SudahAda> {
    fn bina(self) -> Pesan {
        Pesan {
            tajuk:     self.tajuk.unwrap(),
            kandungan: self.kandungan.unwrap(),
            penerima:  self.penerima.unwrap(),
        }
    }
}

#[derive(Debug)]
struct Pesan {
    tajuk:     String,
    kandungan: String,
    penerima:  String,
}

// ─── Demo ─────────────────────────────────────────────────────

fn main() {
    println!("=== Plugin System ===\n");

    let mut reg = RegistriPlugin::baru();
    reg.daftar(Box::new(PluginBesarkan));
    reg.daftar(Box::new(PluginBalik));
    reg.daftar(Box::new(PluginHitung { huruf: 'a' }));

    println!("\nLaksana semua plugin pada 'halo dunia':");
    for (nama, hasil) in reg.laksana_semua("halo dunia") {
        println!("  {:10} → {}", nama, hasil);
    }

    if let Some(plugin) = reg.cari("Balik") {
        println!("\nPlugin Balik: {}", plugin.laksana("Rust"));
    }

    println!("\n=== Type-Safe Builder ===\n");

    // Mesti set semua field — compiler enforce!
    let pesan = PembinaPesan::baru()
        .tajuk("Laporan Bulanan")
        .kandungan("Kehadiran 95% bulan ini")
        .penerima("ketua@example.com")
        .bina();         // Hanya boleh panggil bila semua set!

    println!("{:#?}", pesan);

    // Ini tidak akan compile!
    // let tidak_lengkap = PembinaPesan::baru()
    //     .tajuk("Tanpa kandungan")
    //     .bina(); // ERROR: tidak ada method bina() untuk keadaan ini!
}
```

**Jawapan soalan 4:**

- `Vec<T>` hanya boleh menyimpan **satu** jenis. Plugin berlainan jenis struct, jadi perlu
  `Box<dyn Plugin>` (saiz tetap: fat pointer 16 bait) sebagai elemen yang seragam.
- `bina()` hanya wujud untuk `PembinaPesan<SudahAda, SudahAda, SudahAda>`, dan satu-satunya
  cara mencapai jenis itu ialah melalui ketiga-tiga setter, yang mengisi `Some(...)`.
  Jadi `unwrap()` tidak mungkin gagal — compiler sudah membuktikannya.
</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Anda mahu `Vec` yang mengandungi `Bulatan`, `Segiempat` dan
`Segitiga`, semuanya `impl Bentuk`. Jenis elemen?

- A) `Vec<impl Bentuk>`  B) `Vec<Box<dyn Bentuk>>`  C) `Vec<T> where T: Bentuk`  D) `Vec<Bentuk>`

<details><summary>Jawapan</summary>

**B.** A dan C tetap satu jenis konkrit; D bukan jenis (ralat E0782).
</details>

**2. Pilihan berganda.** Method mana yang menjadikan trait **tidak** dyn compatible?

- A) `fn nama(&self) -> String`  B) `fn salin(&self) -> Self`
- C) `fn baru() -> Self where Self: Sized`  D) `fn log(&self, x: &dyn std::fmt::Debug)`

<details><summary>Jawapan</summary>

**B.** `Self` dalam jenis pulangan tanpa `where Self: Sized`. C dikecualikan daripada
vtable oleh `where Self: Sized`.
</details>

**3. Pilihan berganda.** Saiz `&dyn Display` pada sistem 64-bit?

- A) 8 bait  B) 16 bait  C) 24 bait  D) Bergantung pada jenis sebenar

<details><summary>Jawapan</summary>

**B.** Pointer data + pointer vtable (diukur).
</details>

**4. Ramal output.**

```rust
trait Salam {
    fn nama(&self) -> String;
    fn salam(&self) -> String {
        format!("Hai, {}", self.nama())
    }
}

struct Ali;
struct Siti;

impl Salam for Ali {
    fn nama(&self) -> String { "Ali".into() }
}

impl Salam for Siti {
    fn nama(&self) -> String { "Siti".into() }
    fn salam(&self) -> String {
        format!("Assalamualaikum, {}", self.nama())
    }
}

fn main() {
    let semua: Vec<Box<dyn Salam>> = vec![Box::new(Ali), Box::new(Siti)];
    for s in &semua {
        println!("{}", s.salam());
    }
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
Hai, Ali
Assalamualaikum, Siti
```

`Ali` guna default method; `Siti` menggantinya. Melalui `dyn Salam`, vtable setiap jenis
menunjuk ke versi `salam()` yang betul.
</details>

**5. Cari bug.** Program dijangka menyusun calon dengan markah tertinggi dahulu. Output
sebenar ialah `Chong 88`, `Bala 95`, `Aminah 72`. Kenapa?

```rust
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
struct Calon {
    nama: String,
    markah: u32,
}

fn main() {
    let mut calon = vec![
        Calon { nama: "Aminah".into(), markah: 72 },
        Calon { nama: "Bala".into(), markah: 95 },
        Calon { nama: "Chong".into(), markah: 88 },
    ];
    calon.sort();
    calon.reverse(); // markah tertinggi dahulu?
    for c in &calon {
        println!("{} {}", c.nama, c.markah);
    }
}
```

<details><summary>Jawapan</summary>

`#[derive(PartialOrd, Ord)]` membanding field **mengikut susunan deklarasi**: `nama`
dahulu, kemudian `markah`. Jadi `sort()` menyusun ikut abjad, dan `reverse()` hanya
membalikkannya. Nyatakan kunci susunan secara eksplisit:

```rust
#[derive(Debug)]
struct Calon {
    nama: String,
    markah: u32,
}

fn main() {
    let mut calon = vec![
        Calon { nama: "Aminah".into(), markah: 72 },
        Calon { nama: "Bala".into(), markah: 95 },
        Calon { nama: "Chong".into(), markah: 88 },
    ];
    // Nyatakan kunci susunan secara eksplisit: markah menurun
    calon.sort_by(|a, b| b.markah.cmp(&a.markah));
    for c in &calon {
        println!("{} {}", c.nama, c.markah);
    }
}
```

Output sebenar: `Bala 95`, `Chong 88`, `Aminah 72`.
</details>

**6. Terangkan ralat compiler.** Dalam [Ralat 2](#ralat-2-e0038--trait-tidak-dyn-compatible),
kenapa `fn salin(&self) -> Self` menghalang vtable, sedangkan `fn luas(&self) -> f64` tidak?

<details><summary>Jawapan</summary>

Setiap entri vtable mesti satu fungsi dengan tandatangan yang sama untuk semua jenis.
`luas` sentiasa pulangkan `f64` (8 bait). `salin` pulangkan `Self`, yang saiznya
berbeza bagi setiap jenis dan tidak diketahui melalui `dyn` — jadi tiada tandatangan
tunggal untuk vtable.
</details>

**7. Senario.** Aplikasi anda memuat "pembekal pembayaran" (FPX, kad, e-dompet) mengikut
konfigurasi semasa runtime. Fungsi lain dalam gelung pengiraan cukai dipanggil sejuta kali
dengan jenis yang diketahui. Generics atau `dyn` untuk setiap kes?

<details><summary>Jawapan</summary>

Pembekal pembayaran: `Box<dyn PembekalBayaran>` — jenisnya hanya diketahui semasa runtime.
Gelung cukai: generics — jenis diketahui semasa compile, dan monomorphization membolehkan
inlining.
</details>

---

# 📌 Intipati

- Trait = kontrak kebolehan. Anda boleh melaksanakan trait anda pada jenis sedia ada,
  termasuk `i32` dan `String` (tertakluk pada orphan rule).
- Generics/`impl Trait` = static dispatch: disalin bagi setiap jenis, boleh di-inline.
- `dyn Trait` = dynamic dispatch: fat pointer + vtable, membolehkan koleksi pelbagai jenis.
- Trait mesti *dyn compatible* untuk `dyn`: tiada `Self` dalam pulangan atau method
  generic, kecuali dengan `where Self: Sized`.
- Method trait hanya boleh dipanggil bila trait di-`use`.
- `derive(PartialOrd, Ord)` ikut susunan field. `Display` tidak boleh di-derive.
- Type-state + `PhantomData` menukar kesilapan penggunaan kepada ralat compile.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Generics](generics.md) | Asas `<T>` dan trait bound |
| [Advanced Traits](advanced_traits.md) | Operator overloading, supertrait, fully qualified syntax |
| [Orphan Rule](orphan_rule.md) | Coherence, newtype, extension trait, sealed trait |
| [Derive](derive_guide.md) | Trait yang boleh dijana secara automatik |
| [Smart Pointers](smart_pointers.md) | `Box<dyn Trait>`, `Rc<dyn Trait>` |
| [Data Race Detection › Send & Sync](data_race_detection.md#bab-1-garanti-compiler--send--sync-) | Auto trait dalam konteks thread |
| [Design Patterns](design_patterns.md) | Strategy, type state dan builder menggunakan trait |

---

# 📋 Rujukan Pantas — Trait System Cheat Sheet

## Definisi & Syntax

```rust,ignore
// Basic trait
trait NamaTrait {
    fn method(&self) -> ReturnType;
    fn method_default(&self) -> String {
        "default".into()  // boleh override
    }
}

// Trait dengan bounds (supertrait)
trait Lanjutan: Debug + Display + Clone {
    fn lebih(&self);
}

// Implement
impl NamaTrait for MyType {
    fn method(&self) -> ReturnType { ... }
}

// Blanket impl
impl<T: Display> NamaTrait for T { ... }

// Bounds dalam fungsi
fn f<T: Trait1 + Trait2>(x: T) { ... }
fn f<T>(x: T) where T: Trait1 + Trait2 { ... }
fn f(x: impl Trait) { ... }       // argument position
fn f() -> impl Trait { ... }      // return position
fn f(x: &dyn Trait) { ... }      // dynamic dispatch
```

## Trait Penting dari std

```
fmt::Display     → {} format, auto-generate toString
fmt::Debug       → {:?} format, #[derive(Debug)]
Clone            → .clone(), #[derive(Clone)]
Copy             → auto-copy bitwise, #[derive(Copy)]
PartialEq        → == dan != (Eq: tambah jaminan kesamaan penuh)
PartialOrd       → <, >, <=, >=
Ord              → susunan penuh: perlu untuk .sort(), BTreeMap
                   (f64 hanya PartialEq/PartialOrd kerana NaN — guna
                    .sort_by(f64::total_cmp))
Hash             → untuk HashMap/HashSet key
Default          → ::default(), #[derive(Default)]
From / Into      → type conversion
Iterator         → for loops, .map(), .filter(), ...
Add/Sub/Mul/Div  → operator overloading
Deref            → * operator, coercions
Drop             → destructor
Send + Sync      → thread safety (auto traits)
```

## Auto Traits

```
Send:  selamat untuk HANTAR ke thread lain
Sync:  selamat untuk SHARE (&T) antara thread (T: Sync ↔ &T: Send)

Auto-derived KECUALI ada field yang:
  *const T, *mut T → !Send, !Sync
  Rc<T>            → !Send, !Sync
  RefCell<T>       → !Sync (tapi Send kalau T: Send)
  UnsafeCell<T>    → !Sync

Manual override (UNSAFE!):
  unsafe impl Send for MyType {}
  unsafe impl Sync for MyType {}
```

## Static vs Dynamic Dispatch

```
impl Trait / generics  → Static (compile-time, zero overhead)
dyn Trait              → Dynamic (runtime vtable, overhead)

Guna static bila:  performance kritikal, type diketahui compile time
Guna dynamic bila: plugin system, koleksi pelbagai type, runtime decision
```

---

## 🏆 Cabaran Akhir

Cuba implement salah satu:

1. **Custom Iterator** — implement `Iterator` dengan `map`, `filter`, `take` chains
2. **Type-state Machine** — guna PhantomData untuk enforce state transitions (TCP connection: Closed → Listening → Connected → Closed)
3. **"Trait alias"** — gabungkan beberapa trait (T: Debug + Display + Clone + PartialEq). Sintaks `trait X = …;` masih unstable; guna supertrait + blanket impl: `trait X: Debug + Display {}` dan `impl<T: Debug + Display> X for T {}`
4. **Strategy Pattern** — guna `dyn Trait` untuk tukar algorithm pada runtime
5. **Derive Macro** — tulis proc macro yang auto-implement trait untuk struct

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Baki pinjaman selepas setiap bulan. Anda hanya menulis `next`:

```rust
struct Baki {
    sen: u32,
    bayar: u32,
}

impl Iterator for Baki {
    type Item = u32;

    fn next(&mut self) -> Option<u32> {
        if self.sen == 0 {
            return None;
        }
        self.sen = self.sen.saturating_sub(self.bayar);
        Some(self.sen)
    }
}

fn main() {
    let pinjaman = || Baki { sen: 1000, bayar: 300 };
    assert_eq!(pinjaman().collect::<Vec<_>>(), [700, 400, 100, 0]);

    let teks: Vec<String> = pinjaman()
        .filter(|sen| sen % 200 == 0)
        .map(|sen| format!("RM{}", sen / 100))
        .take(1)
        .collect();
    assert_eq!(teks, ["RM4"]);

    // Tiada bayaran: baki tidak pernah habis
    let tersekat = Baki { sen: 1000, bayar: 0 };
    assert_eq!(tersekat.take(3).collect::<Vec<_>>(), [1000, 1000, 1000]);
}
```

`map`, `filter` dan `take` ialah **default method** dalam `trait Iterator`, dibina atas `next`. Itulah [Bab 1](#lebih-dari-interface-biasa) dalam `std`: laksanakan satu method, dapat puluhan. Bahagian terakhir berhenti kerana `take` tidak meminta item keempat. Dengan `collect` sahaja, program itu tidak akan tamat.

Contoh lain: [Design Patterns](design_patterns.md#custom-iterator).

</details>

<details><summary>Jawapan 2</summary>

```rust
use std::marker::PhantomData;

struct Closed;
struct Listening;
struct Connected;

struct Tcp<K> {
    port: u16,
    dihantar: usize,
    _keadaan: PhantomData<K>,
}

impl<K> Tcp<K> {
    /// Satu-satunya tempat keadaan ditukar. Tidak `pub`.
    fn ke<B>(self) -> Tcp<B> {
        Tcp { port: self.port, dihantar: self.dihantar, _keadaan: PhantomData }
    }
}

impl Tcp<Closed> {
    fn baru(port: u16) -> Self {
        Tcp { port, dihantar: 0, _keadaan: PhantomData }
    }
    fn dengar(self) -> Tcp<Listening> { self.ke() }
}

impl Tcp<Listening> {
    fn terima(self) -> Tcp<Connected> { self.ke() }
}

impl Tcp<Connected> {
    fn hantar(&mut self, data: &[u8]) { self.dihantar += data.len(); }
    fn tutup(self) -> Tcp<Closed> { self.ke() }
}

fn main() {
    let mut s = Tcp::baru(8080).dengar().terima();
    s.hantar(b"helo");
    let s = s.tutup();
    assert_eq!((s.port, s.dihantar), (8080, 4));
    assert_eq!(size_of::<Tcp<Connected>>(), size_of::<(u16, usize)>()); // keadaan: 0 bait
}
```

Panggil `hantar` sebelum `terima`, dan compiler menolaknya:

```text
error[E0599]: no method named `hantar` found for struct `Tcp<Listening>` in the current scope
  …
  = note: the method was found for
          - `Tcp<Connected>`
```

Setiap peralihan mengambil `self`, bukan `&self`. Selepas `tutup`, sambungan lama sudah berpindah dan tidak boleh digunakan lagi (E0382). `ke` membuang salinan struct yang berulang dalam [contoh Kunci](#phantomdata--ghost-type-parameters), dan kekal private kerana ia boleh melompat ke mana-mana keadaan.

</details>

<details><summary>Jawapan 3</summary>

```rust
use std::fmt::{Debug, Display};

trait Nilai: Debug + Display + Clone + PartialEq {}
impl<T: Debug + Display + Clone + PartialEq> Nilai for T {}

/// Kemas kini `lama`, dan pulangkan catatan jika nilainya berubah.
fn kemas_kini<T: Nilai>(lama: &mut T, baharu: &T) -> Option<String> {
    if lama == baharu {
        return None;
    }
    let catatan = format!("{lama} -> {baharu} ({baharu:?})");
    *lama = baharu.clone();
    Some(catatan)
}

fn main() {
    let mut nama = String::from("Ali");
    let baharu = String::from("Siti");
    assert_eq!(kemas_kini(&mut nama, &baharu).as_deref(), Some("Ali -> Siti (\"Siti\")"));
    assert_eq!(kemas_kini(&mut nama, &baharu), None);
    assert_eq!(kemas_kini(&mut 1, &2).as_deref(), Some("1 -> 2 (2)"));
}
```

Supertrait memberi fungsi itu keempat-empat kebolehan. Blanket impl pula memberi `Nilai` kepada setiap jenis yang layak, jadi tiada siapa perlu menulis `impl Nilai for …`.

Satu had: `dyn Nilai` tidak boleh wujud (E0038), kerana `Clone` memerlukan `Sized` dan `PartialEq` menyebut `Self` sebagai parameter. Jika anda mahu menyimpannya dalam `Box<dyn …>`, gabungkan trait yang dyn compatible sahaja: [Advanced Traits](advanced_traits.md#satu-nama-untuk-banyak-bound).

</details>

<details><summary>Jawapan 4</summary>

Kaedah penghantaran datang daripada fail tetapan, jadi compiler tidak mungkin tahu yang mana satu:

```rust
trait Penghantaran {
    fn kos_sen(&self, gram: u32) -> u32;
}

struct Pos;
struct Kurier { asas: u32, setiap_kg: u32 }

impl Penghantaran for Pos {
    fn kos_sen(&self, gram: u32) -> u32 {
        if gram <= 500 { 400 } else { 700 }
    }
}

impl Penghantaran for Kurier {
    fn kos_sen(&self, gram: u32) -> u32 {
        self.asas + gram.div_ceil(1000) * self.setiap_kg
    }
}

fn pilih(tetapan: &str) -> Option<Box<dyn Penghantaran>> {
    match tetapan {
        "pos" => Some(Box::new(Pos)),
        "kurier" => Some(Box::new(Kurier { asas: 600, setiap_kg: 200 })),
        _ => None,
    }
}

fn main() {
    let kos = |nama: &str| pilih(nama).map(|p| p.kos_sen(1200));
    assert_eq!(kos("pos"), Some(700));
    assert_eq!(kos("kurier"), Some(1000));
    assert_eq!(kos("merpati"), None);
}
```

Dua cabang `match` itu menghasilkan jenis yang berbeza, jadi `impl Penghantaran` tidak boleh menjadi jenis pulangan `pilih`. `Box<dyn …>` menyatukannya. Untuk menambah kaedah baharu, tambah satu `impl` dan satu cabang; kod yang memanggil `kos_sen` tidak disentuh.

Trait dengan satu method sahaja boleh diganti dengan `Box<dyn Fn(u32) -> u32>`. Pilih trait apabila strategi itu ada nama, tetapan, atau method kedua. Versi yang menukar strategi pada objek yang sama: [Design Patterns](design_patterns.md#trait-sebagai-strategy).

</details>

<details><summary>Jawapan 5</summary>

[Derive Guide](derive_guide.md#buat-derive-macro-sendiri) sudah membina derive yang menambah method biasa. Di sini derive itu melaksanakan **trait**, membaca nama medan, dan menyokong struct generic. Ia satu workspace dengan dua crate:

```toml
# Cargo.toml
[workspace]
members = ["medan", "medan_derive"]
resolver = "3"

# medan_derive/Cargo.toml: [lib] proc-macro = true, dengan syn = "2" dan quote = "1"
# medan/Cargo.toml:        medan_derive = { path = "../medan_derive" }
```

**`medan_derive/src/lib.rs`**

```rust,ignore
use proc_macro::TokenStream;
use quote::quote;
use syn::{Data, DeriveInput, Error, Fields, parse_macro_input};

#[proc_macro_derive(Medan)]
pub fn derive_medan(input: TokenStream) -> TokenStream {
    let input = parse_macro_input!(input as DeriveInput);
    let jenis = &input.ident;
    let medan = match &input.data {
        Data::Struct(s) if matches!(s.fields, Fields::Named(_)) => {
            s.fields.iter().filter_map(|f| f.ident.as_ref()).map(|n| n.to_string())
        }
        _ => {
            return Error::new_spanned(jenis, "Medan hanya untuk struct dengan medan bernama")
                .to_compile_error()
                .into();
        }
    };
    let (untuk, hujah, syarat) = input.generics.split_for_impl();
    quote! {
        impl #untuk ::medan::Medan for #jenis #hujah #syarat {
            const MEDAN: &'static [&'static str] = &[#(#medan),*];
        }
    }
    .into()
}
```

**`medan/src/lib.rs`**

```rust,ignore
pub use medan_derive::Medan; // macro

pub trait Medan {
    const MEDAN: &'static [&'static str];
}
```

**`medan/src/main.rs`**

```rust,ignore
use medan::Medan; // satu nama: trait dan macro

#[allow(dead_code)]
#[derive(Medan)]
struct Pekerja<T: Clone> {
    nama: String,
    kod: T,
}

fn main() {
    println!("{:?}", Pekerja::<u32>::MEDAN); // ["nama", "kod"]
}
```

- Crate proc macro hanya boleh mengeksport macro. Sebab itu trait tinggal dalam `medan`, yang mengeksport semula macro itu, sama seperti `serde` dan `serde_derive`.
- Kod yang dijana menulis `::medan::Medan` kerana ia ditampal dalam crate **pengguna**. Di situ, nama `Medan` mungkin belum di-`use`.
- `split_for_impl` memecahkan `<T: Clone>` kepada tiga bahagian yang diperlukan oleh `impl`. Tanpanya, struct generic gagal.
- Pada enum, pengguna melihat mesej anda sendiri, dan ia menunjuk kepada nama enum itu:

```text
error: Medan hanya untuk struct dengan medan bernama
 --> medan\src\main.rs:4:6
  |
4 | enum Status {
  |      ^^^^^^
```

</details>

---

*Trait system Rust bukan sekadar interface — ia adalah bahasa untuk
 express capability, constraint, dan relationship antara types.*
*Kuasai trait, kuasai generic programming dalam Rust.* 🦀
