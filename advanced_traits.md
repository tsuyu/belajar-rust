# 🎭 Advanced Traits — Operator, Supertrait & Trait std

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - laksana operator overloading yang bermakna untuk jenis sendiri (`Add`, `Mul<i64>`, `Sum`)
> - guna supertrait dan fully qualified syntax untuk menyelesaikan pertembungan nama
> - pastikan `Hash`, `PartialEq` dan `Ord` konsisten
>
> ➡️ **Seterusnya:** [Orphan Rule](orphan_rule.md) · 🔗 **Berkaitan:** [Trait System](trait_system.md), [Design Patterns](design_patterns.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: operator overloading (`std::ops`), perbandingan
> (`PartialEq`/`Eq`/`PartialOrd`/`Ord`), `Index`/`Deref`, supertrait, fully qualified
> syntax, dan jelajah trait penting dalam `std`.
>
> 🧭 **Prasyarat:** asas trait (definisi, default method, associated type, trait bound,
> blanket impl, `dyn Trait`, dyn compatibility, `impl Trait`, RPITIT, GAT) diterangkan
> sekali sahaja dalam [Trait System](trait_system.md). Sealed trait: [Orphan Rule](orphan_rule.md#sealed-trait--hadkan-siapa-boleh-implement).

---

## Peta Pembelajaran

```text
Ulang kaji → Asas trait (pautan ke Trait System)
Bab 4  → Operator Overloading (std::ops)
Bab 6  → Supertraits & Fully Qualified Syntax
Bab 9  → Trait Penting dalam Standard Library
🏗️     → Makmal: Jenis Wang dengan Operator & Supertrait
📌     → Intipati · 🔗 Sambung Pengetahuan
```

---

# Ulang Kaji: Asas Trait 🌱

| Topik | Di mana |
|---|---|
| Takrif trait, implement, default method | [Trait System › Bab 1](trait_system.md#bab-1-trait-asas--default-methods-) |
| Trait bound, `where`, banyak bound | [Trait System › Bab 3](trait_system.md#bab-3-trait-bounds--t-trait-) |
| Associated type vs parameter generic (contoh `Iterator`) | [Trait System › Bab 2](trait_system.md#bab-2-associated-types-vs-generic-parameters-) |
| Static vs dynamic dispatch, `dyn Trait`, `impl Trait` | [Trait System › Bab 5](trait_system.md#bab-5-static-dispatch-vs-dynamic-dispatch-) |
| Dyn compatibility (dahulu "object safety") | [Trait System › Bab 6](trait_system.md#bab-6-object-safety-), [Ralat E0038](trait_system.md#ralat-2-e0038--trait-tidak-dyn-compatible) |
| Blanket impl (contoh `ToString`) | [Trait System › Bab 4](trait_system.md#bab-4-blanket-implementations-) |
| RPITIT, GAT | [Trait System › Bab 9](trait_system.md#bab-9-advanced-trait-patterns-) |
| Sealed trait | [Orphan Rule](orphan_rule.md#sealed-trait--hadkan-siapa-boleh-implement) |

---

# BAB 4: Operator Overloading (std::ops) ➕

## Implement Add, Sub, Mul

```rust
use std::ops::{Add, Sub, Mul, Neg};
use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq)]
struct Vektor2D {
    x: f64,
    y: f64,
}

impl Vektor2D {
    fn baru(x: f64, y: f64) -> Self { Vektor2D { x, y } }
    fn magnitud(&self) -> f64 { (self.x*self.x + self.y*self.y).sqrt() }
    fn normal(&self) -> Self {
        let m = self.magnitud();
        Vektor2D { x: self.x/m, y: self.y/m }
    }
    fn titik(&self, lain: &Self) -> f64 { self.x*lain.x + self.y*lain.y }
}

// v1 + v2
impl Add for Vektor2D {
    type Output = Self;
    fn add(self, lain: Self) -> Self {
        Vektor2D { x: self.x + lain.x, y: self.y + lain.y }
    }
}

// v1 - v2
impl Sub for Vektor2D {
    type Output = Self;
    fn sub(self, lain: Self) -> Self {
        Vektor2D { x: self.x - lain.x, y: self.y - lain.y }
    }
}

// v * scalar
impl Mul<f64> for Vektor2D {
    type Output = Self;
    fn mul(self, skalar: f64) -> Self {
        Vektor2D { x: self.x * skalar, y: self.y * skalar }
    }
}

// scalar * v (kedua arah!)
impl Mul<Vektor2D> for f64 {
    type Output = Vektor2D;
    fn mul(self, v: Vektor2D) -> Vektor2D {
        Vektor2D { x: self * v.x, y: self * v.y }
    }
}

// -v (negasi)
impl Neg for Vektor2D {
    type Output = Self;
    fn neg(self) -> Self {
        Vektor2D { x: -self.x, y: -self.y }
    }
}

impl fmt::Display for Vektor2D {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "({:.2}, {:.2})", self.x, self.y)
    }
}

fn main() {
    let v1 = Vektor2D::baru(3.0, 4.0);
    let v2 = Vektor2D::baru(1.0, 2.0);

    println!("v1 = {}", v1);
    println!("v2 = {}", v2);
    println!("v1 + v2 = {}", v1 + v2);
    println!("v1 - v2 = {}", v1 - v2);
    println!("v1 * 2  = {}", v1 * 2.0);
    println!("3 * v2  = {}", 3.0 * v2);
    println!("-v1     = {}", -v1);
    println!("|v1|    = {:.2}", v1.magnitud()); // 5.00
    println!("v1·v2   = {:.2}", v1.titik(&v2));  // 11.00
}
```

---

## Index, IndexMut, Deref

```rust
use std::ops::{Index, IndexMut, Deref, DerefMut};

// Grid 2D yang boleh akses dengan grid[baris][lajur]
struct Grid {
    data:  Vec<Vec<f64>>,
    baris: usize,
    lajur: usize,
}

impl Grid {
    fn baru(baris: usize, lajur: usize, nilai: f64) -> Self {
        Grid {
            data:  vec![vec![nilai; lajur]; baris],
            baris,
            lajur,
        }
    }
}

impl Index<usize> for Grid {
    type Output = Vec<f64>;
    fn index(&self, i: usize) -> &Vec<f64> {
        &self.data[i]
    }
}

impl IndexMut<usize> for Grid {
    fn index_mut(&mut self, i: usize) -> &mut Vec<f64> {
        &mut self.data[i]
    }
}

// Newtype pattern dengan Deref
// ⚠️ AMARAN: Deref di sini untuk DEMO sahaja. Dokumentasi std::ops::Deref dan
// Rust API Guidelines (C-DEREF) menasihatkan Deref hanya untuk smart pointer,
// bukan untuk meniru "pewarisan". DerefMut pula membolehkan pemanggil memintas
// sebarang syarat (invariant) yang newtype anda sepatutnya jaga. Dalam kod
// sebenar, delegasi method yang perlu secara eksplisit (lihat contoh Wang dalam
// Makmal), atau sediakan `fn as_slice(&self) -> &[i32]`.
struct NomborsVec(Vec<i32>);

impl Deref for NomborsVec {
    type Target = Vec<i32>;
    fn deref(&self) -> &Vec<i32> { &self.0 }
}

impl DerefMut for NomborsVec {
    fn deref_mut(&mut self) -> &mut Vec<i32> { &mut self.0 }
}

fn main() {
    let mut grid = Grid::baru(3, 3, 0.0);
    grid[0][0] = 1.0;
    grid[1][1] = 5.0;
    grid[2][2] = 9.0;

    for baris in 0..3 {
        println!("{:?}", &grid[baris]);
    }

    // NomborsVec guna semua Vec methods melalui Deref!
    let mut v = NomborsVec(vec![1, 2, 3]);
    v.push(4);           // Vec::push melalui DerefMut
    println!("{}", v.len()); // Vec::len melalui Deref
    println!("{:?}", *v);   // [1, 2, 3, 4]
}
```

---

## PartialEq, Eq, PartialOrd, Ord

```rust
use std::cmp::Ordering;

#[derive(Debug, Clone)]
struct Nilai {
    nombor:  i32,
    label:   String,
}

// Implement PartialEq — samarata berdasarkan nombor sahaja
impl PartialEq for Nilai {
    fn eq(&self, lain: &Self) -> bool {
        self.nombor == lain.nombor
    }
}

impl Eq for Nilai {}  // Marker trait — tiada method

// Implement PartialOrd
impl PartialOrd for Nilai {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain))
    }
}

// Implement Ord — sort berdasarkan nombor
impl Ord for Nilai {
    fn cmp(&self, lain: &Self) -> Ordering {
        self.nombor.cmp(&lain.nombor)
    }
}

fn main() {
    let mut senarai = vec![
        Nilai { nombor: 30, label: "tiga puluh".into() },
        Nilai { nombor: 10, label: "sepuluh".into() },
        Nilai { nombor: 20, label: "dua puluh".into() },
    ];

    senarai.sort();  // guna Ord
    for v in &senarai {
        println!("{}: {}", v.nombor, v.label);
    }

    let a = Nilai { nombor: 5, label: "A".into() };
    let b = Nilai { nombor: 5, label: "B".into() };
    println!("a == b? {}", a == b); // true (sama nombor!)
    println!("a < b?  {}", a < b);  // false
}
```

---

# Bab 5: dyn Trait → Trait System 🎭

Static vs dynamic dispatch, trait object dalam struct, dan syarat dyn compatibility:
[Trait System › Bab 5–6](trait_system.md#bab-5-static-dispatch-vs-dynamic-dispatch-). (Peringatan:
`dyn Trait` bukan satu-satunya cara menyimpan pelbagai jenis — `enum` selalunya lebih
mudah dan lebih laju bila senarai jenis tetap.)

---

# BAB 6: Supertraits & Inheritance 🏗️

## Supertrait — Trait yang Bergantung pada Trait Lain

```rust
use std::fmt;

// Display memerlukan fmt::Display
// Debug memerlukan fmt::Debug
// Huraikan memerlukan KEDUA-DUANYA
trait Huraikan: fmt::Display + fmt::Debug {
    fn hurai_penuh(&self) -> String {
        format!("Display: {} | Debug: {:?}", self, self)
    }
}

#[derive(Debug)]
struct Item {
    id:   u32,
    nama: String,
}

impl fmt::Display for Item {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Item#{} ({})", self.id, self.nama)
    }
}

// Mesti implement Display + Debug sebelum boleh implement Huraikan
impl Huraikan for Item {
    // hurai_penuh() ada default implementation
}

fn papar_huraian<T: Huraikan>(item: &T) {
    println!("{}", item.hurai_penuh());
}

fn main() {
    let item = Item { id: 1, nama: "Beras".into() };
    papar_huraian(&item);
    // Display: Item#1 (Beras) | Debug: Item { id: 1, nama: "Beras" }
}
```

---

## Fully Qualified Syntax — Selesai Kekeliruan

```rust
trait A {
    fn kaedah(&self) -> String;
}

trait B {
    fn kaedah(&self) -> String;
}

struct S;

impl A for S {
    fn kaedah(&self) -> String { "Dari A".into() }
}

impl B for S {
    fn kaedah(&self) -> String { "Dari B".into() }
}

impl S {
    fn kaedah(&self) -> String { "Dari S terus".into() }
}

fn main() {
    let s = S;

    // s.kaedah() TIDAK ambiguous: method inherent (dalam `impl S`) sentiasa
    // menang, jadi ia mencetak "Dari S terus". Kekeliruan berlaku bila HANYA
    // trait yang ada method sama nama (ralat E0034 — lihat Makmal).
    println!("{}", s.kaedah());      // Dari S terus

    // Fully qualified syntax
    println!("{}", S::kaedah(&s));   // Dari S terus (method struct)
    println!("{}", A::kaedah(&s));   // Dari A
    println!("{}", B::kaedah(&s));   // Dari B

    // Format lain:
    println!("{}", <S as A>::kaedah(&s)); // Dari A
    println!("{}", <S as B>::kaedah(&s)); // Dari B
}
```

---

## 🧠 Brain Teaser #3

Bagaimana keluarkan nilai `42` dari kod ini?

```rust
trait Nilai {
    fn nilai() -> i32;
}

struct A;
struct B;

impl Nilai for A {
    fn nilai() -> i32 { 10 }
}

impl Nilai for B {
    fn nilai() -> i32 { 32 }
}

fn main() {
    // Dapatkan 42 (A::nilai() + B::nilai())
    // Tanpa menulis nombor 42 terus!
}
```

<details>
<summary>👀 Jawapan</summary>

```rust,ignore
fn main() {
    let hasil = <A as Nilai>::nilai() + <B as Nilai>::nilai();
    println!("{}", hasil); // 42

    // Atau:
    println!("{}", A::nilai() + B::nilai()); // 42
}
```

`nilai` ialah associated function (bukan method — tiada `&self`). Guna `Type::kaedah()` atau `<Type as Trait>::kaedah()`.
</details>

---

# Bab 7–8: Blanket Impl, impl Trait, RPITIT → Trait System 🌐

Diterangkan sekali sahaja dalam [Trait System › Bab 4](trait_system.md#bab-4-blanket-implementations-)
(blanket impl, termasuk `ToString`) dan [Bab 9](trait_system.md#bab-9-advanced-trait-patterns-)
(`impl Trait` dalam trait / RPITIT, GAT). Sealed trait:
[Orphan Rule](orphan_rule.md#sealed-trait--hadkan-siapa-boleh-implement).

---

# BAB 9: Standard Library Traits Penting 📚

## From, Into, TryFrom, TryInto

```rust
// TryFrom dan TryInto sudah dalam prelude sejak edition 2021: tiada `use` diperlukan.

// From<T> — convert dari T, tidak boleh gagal
#[derive(Debug)]
struct Meter(f64);

#[derive(Debug)]
struct Kilometer(f64);

impl From<Meter> for Kilometer {
    fn from(m: Meter) -> Self {
        Kilometer(m.0 / 1000.0)
    }
}

// Bila implement From, Into adalah automatik!
// impl Into<Kilometer> for Meter  ← tidak perlu implement manual

// TryFrom<T> — convert yang mungkin gagal
#[derive(Debug)]
struct AngkaPositif(u32);

impl TryFrom<i32> for AngkaPositif {
    type Error = String;

    fn try_from(nilai: i32) -> Result<Self, Self::Error> {
        if nilai < 0 {
            Err(format!("{} adalah negatif!", nilai))
        } else {
            Ok(AngkaPositif(nilai as u32))
        }
    }
}

fn main() {
    // From
    let jarak_m = Meter(1500.0);
    let jarak_km = Kilometer::from(jarak_m);
    println!("{:?}", jarak_km); // Kilometer(1.5)

    // Into (automatik dari From)
    let m2 = Meter(2000.0);
    let km2: Kilometer = m2.into(); // guna Into yang auto-generated
    println!("{:?}", km2); // Kilometer(2.0)

    // TryFrom
    println!("{:?}", AngkaPositif::try_from(42));  // Ok(AngkaPositif(42))
    println!("{:?}", AngkaPositif::try_from(-5));  // Err("...")

    // TryInto (auto dari TryFrom)
    let hasil: Result<AngkaPositif, _> = 10i32.try_into();
    println!("{:?}", hasil);  // Ok(AngkaPositif(10))
}
```

---

## Clone, Copy, Drop

```rust
// Clone — buat salinan explicit
#[derive(Debug, Clone)]
struct DataBesar {
    data: Vec<i32>,
    nama: String,
}

// Copy — salinan implisit (salin bit). Hanya jika semua field Copy dan tiada Drop
#[derive(Debug, Clone, Copy)]
struct Titik { x: f32, y: f32 }

// Drop — cleanup semasa destruksi
struct Sambungan {
    host: String,
}

impl Drop for Sambungan {
    fn drop(&mut self) {
        println!("Tutup sambungan ke {}", self.host);
    }
}

fn main() {
    // Clone — explicit copy
    let d1 = DataBesar { data: vec![1,2,3], nama: "asal".into() };
    let d2 = d1.clone(); // explicit clone
    println!("{:?}", d1); // d1 masih valid!
    println!("{:?}", d2);

    // Copy — implicit copy
    let t1 = Titik { x: 1.0, y: 2.0 };
    let t2 = t1; // copy (bukan move) kerana Copy trait
    println!("{:?}", t1); // t1 masih valid!
    println!("{:?}", t2);

    // Drop
    {
        let _s = Sambungan { host: "localhost".into() };
        println!("Dalam scope");
    } // ← drop() dipanggil di sini!
    println!("Selepas scope");
}
```

---

## Display & Debug

```rust
use std::fmt;

struct Matrik {
    a: f64, b: f64,
    c: f64, d: f64,
}

// Debug — untuk programmer, guna {:?}
impl fmt::Debug for Matrik {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Matrik")
            .field("a", &self.a)
            .field("b", &self.b)
            .field("c", &self.c)
            .field("d", &self.d)
            .finish()
    }
}

// Display — untuk pengguna, guna {}
impl fmt::Display for Matrik {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "┌{:6.2} {:6.2}┐\n└{:6.2} {:6.2}┘",
            self.a, self.b, self.c, self.d)
    }
}

fn main() {
    let m = Matrik { a: 1.0, b: 2.0, c: 3.0, d: 4.0 };

    println!("Debug:   {:?}", m);
    println!("Pretty:  {:#?}", m);
    println!("Display:\n{}", m);
}
```

---

## Default, Hash, PartialEq

```rust
use std::collections::HashMap;
use std::hash::{Hash, Hasher};

// Default — nilai lalai
#[derive(Debug)]
struct Konfigurasi {
    host:     String,
    port:     u16,
    debug:    bool,
    max_conn: u32,
}

impl Default for Konfigurasi {
    fn default() -> Self {
        Konfigurasi {
            host:     "localhost".into(),
            port:     8080,
            debug:    false,
            max_conn: 100,
        }
    }
}

// Custom Hash + PartialEq — kedua-duanya berdasarkan id SAHAJA.
// Peraturan: jika a == b, maka hash(a) == hash(b). Carian HashMap perlukan
// hash yang SAMA dan == yang benar. Kalau PartialEq di-derive (banding id DAN
// nama), carian dengan nama berbeza akan pulangkan None walaupun hash sama.
#[derive(Debug)]
struct Pengguna {
    id:   u32,
    nama: String,
}

impl PartialEq for Pengguna {
    fn eq(&self, lain: &Self) -> bool {
        self.id == lain.id
    }
}
impl Eq for Pengguna {}

impl Hash for Pengguna {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.id.hash(state); // hanya hash id, ignore nama
    }
}

fn main() {
    // Default
    let cfg = Konfigurasi::default();
    println!("{:?}", cfg);

    // Guna default dengan sebahagian override
    let cfg2 = Konfigurasi {
        port: 3000,
        debug: true,
        ..Konfigurasi::default()  // baki guna default
    };
    println!("Port: {}, Debug: {}", cfg2.port, cfg2.debug);

    // Hash dalam HashMap
    let mut direktori: HashMap<Pengguna, String> = HashMap::new();
    let u = Pengguna { id: 1, nama: "Ali".into() };
    direktori.insert(u, "ICT".into());

    // Cari dengan struct lain yang sama id
    let cari = Pengguna { id: 1, nama: "Ali Berbeza".into() };
    println!("{:?}", direktori.get(&cari)); // Some("ICT") — hash sama DAN == (id sama)
}
```

---

# 🏗️ Makmal: Jenis Wang dengan Operator & Supertrait

> 🎯 **Objektif:** jadikan jenis `Wang` terasa seperti nombor biasa (`+`, `-`, `* kuantiti`,
> `+=`, `.sum()`, `<`), tetapi **selamat**: anda tidak boleh `Wang * Wang` atau
> mencampurkan wang dengan `i64` biasa secara tidak sengaja.

**Kod permulaan.** Ia compile, tetapi akan *panic* sehingga lima `todo!()` diganti.

```rust
use std::fmt;
use std::iter::Sum;
use std::ops::{Add, AddAssign, Mul, Neg, Sub};

/// Wang dalam sen (integer). Lihat bab Currency Handling.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Default)]
struct Wang {
    sen: i64,
}

impl Wang {
    fn rm(ringgit: i64, sen: i64) -> Self {
        Wang { sen: ringgit * 100 + sen }
    }
}

// ─── Operator overloading ────────────────────────────────────────
impl Add for Wang {
    type Output = Wang;
    fn add(self, lain: Wang) -> Wang {
        todo!("Tugasan 1")
    }
}

impl Sub for Wang {
    type Output = Wang;
    fn sub(self, lain: Wang) -> Wang {
        Wang { sen: self.sen - lain.sen }
    }
}

/// Wang × kuantiti (bukan Wang × Wang — itu tiada makna!)
impl Mul<i64> for Wang {
    type Output = Wang;
    fn mul(self, kuantiti: i64) -> Wang {
        todo!("Tugasan 1")
    }
}

impl Neg for Wang {
    type Output = Wang;
    fn neg(self) -> Wang {
        Wang { sen: -self.sen }
    }
}

impl AddAssign for Wang {
    fn add_assign(&mut self, lain: Wang) {
        self.sen += lain.sen;
    }
}

/// Membolehkan `iter().sum::<Wang>()`
impl Sum for Wang {
    fn sum<I: Iterator<Item = Wang>>(iter: I) -> Wang {
        todo!("Tugasan 2")
    }
}

impl fmt::Display for Wang {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        todo!("Tugasan 3")
    }
}

// ─── Supertrait: setiap Berharga mesti boleh di-Display ───────────
trait Berharga: fmt::Display {
    fn harga(&self) -> Wang;

    // Default method boleh guna Display (dari supertrait) dan harga()
    fn label(&self) -> String {
        todo!("Tugasan 4")
    }
}

struct Barang {
    nama: &'static str,
    harga: Wang,
}

impl fmt::Display for Barang {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.nama)
    }
}

impl Berharga for Barang {
    fn harga(&self) -> Wang {
        self.harga
    }
}

// ─── Dua trait, nama method sama → fully qualified syntax ────────
trait Cukai {
    fn kira(&self) -> Wang;
}
trait Penghantaran {
    fn kira(&self) -> Wang;
}

impl Cukai for Barang {
    fn kira(&self) -> Wang {
        Wang { sen: self.harga.sen * 6 / 100 } // SST 6%
    }
}
impl Penghantaran for Barang {
    fn kira(&self) -> Wang {
        Wang::rm(5, 0) // kadar rata
    }
}

fn main() {
    let beras = Barang { nama: "Beras 5kg", harga: Wang::rm(12, 90) };
    let minyak = Barang { nama: "Minyak 1L", harga: Wang::rm(6, 50) };

    println!("{}", beras.label());
    println!("{}", minyak.label());

    let troli = [beras.harga * 2, minyak.harga * 3];
    let jumlah: Wang = troli.iter().copied().sum();
    println!("Jumlah troli: {jumlah}");

    let mut baki = Wang::rm(50, 0);
    baki += -jumlah;
    println!("Baki selepas bayar: {baki}");
    println!("Hutang? {}", baki < Wang::default());

    // beras.kira() → ralat: dua trait ada kira(). Nyatakan yang mana:
    println!("Cukai beras: {}", Cukai::kira(&beras));
    println!("Hantar beras: {}", <Barang as Penghantaran>::kira(&beras));

    println!("Lebih mahal: {}", if beras.harga > minyak.harga { beras.nama } else { minyak.nama });
    println!("Beza: {}", minyak.harga - beras.harga);
}
```

**Tugasan:**

1. `Add` dan `Mul<i64>`: kenapa ada `impl Mul<i64> for Wang` tetapi **tiada**
   `impl Mul<Wang> for Wang`?
2. `Sum`: lipat (`fold`) iterator bermula dari `Wang::default()`.
3. `Display`: format `RM12.90`, dan `-RM6.40` untuk nilai negatif.
4. Default method `label` dalam supertrait `Berharga: Display`: guna `self` (melalui
   `Display`) dan `self.harga()`.
5. Dalam `main`, tukar `Cukai::kira(&beras)` kepada `beras.kira()`. Ralat apa yang
   muncul, dan kenapa `Penghantaran::kira` tidak menyelesaikan masalah yang sama untuk
   cukai?
6. **Soalan:** cukai beras ialah 77 sen, bukan 77.4. Dari mana pembundaran itu, dan apa
   yang patut dibuat dalam sistem sebenar?

**Tingkah laku dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
Beras 5kg — RM12.90
Minyak 1L — RM6.50
Jumlah troli: RM45.30
Baki selepas bayar: RM4.70
Hutang? false
Cukai beras: RM0.77
Hantar beras: RM5.00
Lebih mahal: Beras 5kg
Beza: -RM6.40
```

<details>
<summary>💡 Petunjuk</summary>

- `Wang { sen: self.sen + lain.sen }` dan `Wang { sen: self.sen * kuantiti }`.
- `iter.fold(Wang::default(), |a, b| a + b)` — `+` di sini guna `Add` anda sendiri.
- `let abs = self.sen.abs(); write!(f, "{tanda}RM{}.{:02}", abs / 100, abs % 100)`
- `format!("{} — {}", self, self.harga())`
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::fmt;
use std::iter::Sum;
use std::ops::{Add, AddAssign, Mul, Neg, Sub};

/// Wang dalam sen (integer). Lihat bab Currency Handling.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Default)]
struct Wang {
    sen: i64,
}

impl Wang {
    fn rm(ringgit: i64, sen: i64) -> Self {
        Wang { sen: ringgit * 100 + sen }
    }
}

// ─── Operator overloading ────────────────────────────────────────
impl Add for Wang {
    type Output = Wang;
    fn add(self, lain: Wang) -> Wang {
        Wang { sen: self.sen + lain.sen }
    }
}

impl Sub for Wang {
    type Output = Wang;
    fn sub(self, lain: Wang) -> Wang {
        Wang { sen: self.sen - lain.sen }
    }
}

/// Wang × kuantiti (bukan Wang × Wang — itu tiada makna!)
impl Mul<i64> for Wang {
    type Output = Wang;
    fn mul(self, kuantiti: i64) -> Wang {
        Wang { sen: self.sen * kuantiti }
    }
}

impl Neg for Wang {
    type Output = Wang;
    fn neg(self) -> Wang {
        Wang { sen: -self.sen }
    }
}

impl AddAssign for Wang {
    fn add_assign(&mut self, lain: Wang) {
        self.sen += lain.sen;
    }
}

/// Membolehkan `iter().sum::<Wang>()`
impl Sum for Wang {
    fn sum<I: Iterator<Item = Wang>>(iter: I) -> Wang {
        iter.fold(Wang::default(), |a, b| a + b)
    }
}

impl fmt::Display for Wang {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let tanda = if self.sen < 0 { "-" } else { "" };
        let abs = self.sen.abs();
        write!(f, "{tanda}RM{}.{:02}", abs / 100, abs % 100)
    }
}

// ─── Supertrait: setiap Berharga mesti boleh di-Display ───────────
trait Berharga: fmt::Display {
    fn harga(&self) -> Wang;

    // Default method boleh guna Display (dari supertrait) dan harga()
    fn label(&self) -> String {
        format!("{} — {}", self, self.harga())
    }
}

struct Barang {
    nama: &'static str,
    harga: Wang,
}

impl fmt::Display for Barang {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.nama)
    }
}

impl Berharga for Barang {
    fn harga(&self) -> Wang {
        self.harga
    }
}

// ─── Dua trait, nama method sama → fully qualified syntax ────────
trait Cukai {
    fn kira(&self) -> Wang;
}
trait Penghantaran {
    fn kira(&self) -> Wang;
}

impl Cukai for Barang {
    fn kira(&self) -> Wang {
        Wang { sen: self.harga.sen * 6 / 100 } // SST 6%
    }
}
impl Penghantaran for Barang {
    fn kira(&self) -> Wang {
        Wang::rm(5, 0) // kadar rata
    }
}

fn main() {
    let beras = Barang { nama: "Beras 5kg", harga: Wang::rm(12, 90) };
    let minyak = Barang { nama: "Minyak 1L", harga: Wang::rm(6, 50) };

    println!("{}", beras.label());
    println!("{}", minyak.label());

    let troli = [beras.harga * 2, minyak.harga * 3];
    let jumlah: Wang = troli.iter().copied().sum();
    println!("Jumlah troli: {jumlah}");

    let mut baki = Wang::rm(50, 0);
    baki += -jumlah;
    println!("Baki selepas bayar: {baki}");
    println!("Hutang? {}", baki < Wang::default());

    // beras.kira() → ralat: dua trait ada kira(). Nyatakan yang mana:
    println!("Cukai beras: {}", Cukai::kira(&beras));
    println!("Hantar beras: {}", <Barang as Penghantaran>::kira(&beras));

    println!("Lebih mahal: {}", if beras.harga > minyak.harga { beras.nama } else { minyak.nama });
    println!("Beza: {}", minyak.harga - beras.harga);
}
```

**Jawapan:**

1. "RM12.90 × RM6.50" tiada makna dalam dunia sebenar. Dengan hanya melaksanakan
   `Mul<i64>`, compiler menolak `Wang * Wang`: jenis menjaga logik perniagaan.
5. Ralat sebenar (dipendekkan):

   ```text
   error[E0034]: multiple applicable items in scope
      |
   131 |     println!("Cukai beras: {}", beras.kira());
       |                                       ^^^^ multiple `kira` found
       |
   note: candidate #1 is defined in an impl of the trait `Cukai` for the type `Barang`
   note: candidate #2 is defined in an impl of the trait `Penghantaran` for the type `Barang`
   help: disambiguate the method for candidate #1
       |
   131 +     println!("Cukai beras: {}", Cukai::kira(&beras));
   ```

   Dua trait dalam skop sama-sama ada `kira`, jadi `beras.kira()` tidak tahu yang mana.
   `Cukai::kira(&beras)` atau `<Barang as Cukai>::kira(&beras)` menamakannya dengan jelas.
6. Pembahagian integer (`1290 * 6 / 100`) membuang baki, jadi ia sentiasa membundar ke
   bawah. Sistem sebenar perlu peraturan pembundaran yang jelas (contoh pembundaran 5 sen
   Malaysia, atau bundar separuh ke atas): lihat
   [Currency Handling](currency_handling_rust.md).
</details>

---

# 📌 Intipati

- Operator dalam Rust ialah trait dalam `std::ops`: `a + b` memanggil `Add::add(a, b)`.
  Laksanakan hanya operasi yang **bermakna** untuk jenis anda.
- `PartialEq`/`PartialOrd` untuk `==` dan `<`; `Eq`/`Ord` menambah jaminan susunan penuh
  (perlu untuk `.sort()` dan `BTreeMap`). `f64` hanya `Partial*`.
- `Hash` dan `PartialEq` mesti konsisten: `a == b` ⇒ `hash(a) == hash(b)`.
- Supertrait (`trait Berharga: Display`) membolehkan default method menggunakan kebolehan
  trait induk.
- Method inherent menang atas method trait. Bila dua **trait** bertembung, guna
  `Trait::method(&x)` atau `<Jenis as Trait>::method(&x)`.
- `Deref` untuk smart pointer, bukan untuk meniru pewarisan.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Trait System](trait_system.md) | Asas trait, dispatch, dyn compatibility |
| [Type Conversions](type_conversions.md) | `From`, `Into`, `TryFrom`, `FromStr` dengan terperinci |
| [Derive](derive_guide.md) | Trait yang boleh di-derive dan bila menulisnya sendiri |
| [Currency Handling](currency_handling_rust.md) | Jenis wang yang lebih lengkap: mata wang, pembundaran |
| [Orphan Rule](orphan_rule.md) | Bila anda tak boleh `impl Add` untuk jenis orang lain |
| [Smart Pointers](smart_pointers.md) | Kegunaan `Deref` yang betul |

---

# 📋 Rujukan Pantas — Advanced Traits Cheat Sheet

## Definisi & Implementasi

```rust,ignore
// Define trait
trait NamaTrait {
    fn required(&self) -> String;                    // mesti implement
    fn dengan_default(&self) -> i32 { 0 }            // optional override
    fn guna_lain(&self) -> String { self.required() } // guna method lain
}

// Implement
impl NamaTrait for MyStruct { fn required(&self) -> String { .. } }

// Trait bounds
fn f<T: TraitA + TraitB>(x: T) { .. }
fn f<T>(x: T) where T: TraitA + TraitB { .. }
fn f(x: &impl TraitA) { .. }         // input position
fn f() -> impl TraitA { .. }         // output position
```

## Associated Types vs Generics

```
Associated type:   Satu implementation per type
                   → Iterator (Item), Deref (Target)

Generic param:     Banyak implementation per type
                   → From<T>, Into<T>, PartialEq<Rhs>, Add<Rhs>
                     (Add ada parameter generic Rhs, DAN associated type Output)
```

## Trait Objects

```rust,ignore
// Static dispatch (compile-time, laju)
fn f<T: Trait>(x: &T)
fn f(x: &impl Trait)

// Dynamic dispatch (runtime, fleksibel)
fn f(x: &dyn Trait)
Box<dyn Trait>
Vec<Box<dyn Trait>>

// Dyn compatibility (dahulu "object safety"): senarai penuh dalam
// Trait System › Brain Teaser #1. Ringkas:
// ✔ method dengan receiver, pulangan bukan Self
// ✗ pulangan Self, method generic, async fn / -> impl Trait
//   (kecuali dengan `where Self: Sized`)
```

## Operator Overloading

```rust,ignore
std::ops::Add     → a + b
std::ops::Sub     → a - b
std::ops::Mul     → a * b
std::ops::Div     → a / b
std::ops::Rem     → a % b
std::ops::Neg     → -a
std::ops::Index   → a[i]
std::ops::Deref   → *a
// Fn/FnMut/FnOnce → a() — dilaksanakan oleh closure; TIDAK boleh
//   dilaksanakan sendiri pada Rust stabil (perlukan feature fn_traits)
```

## Standard Traits Penting

```
Display     → {}        untuk output ke pengguna
Debug       → {:?}      untuk debugging
Clone       → .clone()  salinan eksplisit (tak semestinya "deep": Rc::clone
                        hanya naikkan kiraan rujukan)
Copy        → implicit  salinan bit (semua field Copy, tiada Drop)
Default     → ::default() nilai lalai
From/Into   → lossless  conversion
TryFrom/TryInto → fallible conversion
Hash        → dalam HashMap/HashSet
PartialEq/Eq → == dan !=
PartialOrd/Ord → <, >, <=, >=
Iterator    → for loop, .map(), .filter()
Deref       → * dan auto-deref
Drop        → destructor
Send        → boleh hantar merentasi thread
Sync        → boleh share reference merentasi thread
```

---

## 🏆 Cabaran Akhir

Cuba bina salah satu:

1. **Builder Pattern** — trait `Builder` dengan associated type `Product`
2. **State Machine** — trait `State` dengan `transition()` return `Box<dyn State>`
3. **Serializer** — trait `Serializable` yang boleh convert ke JSON/TOML/CSV
4. **Command Pattern** — trait `Command` dengan `execute()` dan `undo()`
5. **Visitor Pattern** — trait `Visitor` untuk traverse AST tanpa ubah struct

---

*Advanced Traits in Rust — dari trait asas hingga blanket implementations dan plugin system. Selamat belajar!* 🦀
