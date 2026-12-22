# 🧩 Orphan Rule dalam Rust — Panduan Lengkap

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan orphan rule dan coherence, dan kenapa setiap crate boleh disemak seorang diri
> - tentukan sama ada sesuatu impl dibenarkan (termasuk RFC 2451 dan jenis fundamental)
> - atasi dengan newtype, trait sendiri, extension trait, blanket impl atau feature crate
> - baca dan betulkan 5 ralat: E0117, E0119, E0210, dan dua kes E0599
>
> ➡️ **Seterusnya:** [Macros Deklaratif](macros_declarative.md) · 🔗 **Berkaitan:** [Advanced Traits](advanced_traits.md), [Design Patterns](design_patterns.md)
<!-- meta:end -->

> "Kenapa saya tidak boleh implement trait untuk type orang lain?"
> Faham Orphan Rule, kenapa ia wujud, dan cara kerja sekeliling dengan betul.

---

## 🎬 Senario: API yang Mahu Memaparkan UUID

Anda membina API pekerja. Setiap pekerja ada `uuid::Uuid` sebagai ID, dan API memulangkan
JSON. Anda mahu `Uuid` diserialkan sebagai teks biasa, jadi anda menulis impl ini dalam crate
anda sendiri:

```rust,compile_fail,E0117
use serde::Serialize;
use uuid::Uuid;

impl Serialize for Uuid {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: serde::Serializer,
    {
        serializer.serialize_str(&self.to_string())
    }
}

fn main() {}
```

Output sebenar (rustc 1.100.1, projek dengan `uuid` **tanpa** feature `serde`):

```text
error[E0117]: only traits defined in the current crate can be implemented for types defined outside of the crate
 --> src\bin\e0117.rs:4:1
  |
4 | impl Serialize for Uuid {
  | ^^^^^^^^^^^^^^^^^^^----
  |                    |
  |                    `Uuid` is not defined in the current crate
  |
  = note: impl doesn't have any local type before any uncovered type parameters
  = note: for more information see https://doc.rust-lang.org/reference/items/implementations.html#orphan-rules
  = note: define and implement a trait or new type instead
```

`Serialize` milik crate `serde`, `Uuid` milik crate `uuid`. Kod anda tidak memiliki kedua-duanya.
Selamat datang ke **orphan rule**. Dalam kes ini, penyelesaian paling mudah sudah tersedia:
`uuid = { version = "1", features = ["serde"] }` (Bab 9). Tetapi bila tiada feature sebegitu,
anda perlukan teknik dalam bab ini.

## 🤔 Fikir Dulu

1. Kalau Rust membenarkan impl di atas, dan crate lain dalam projek yang sama juga menulis
   `impl Serialize for Uuid` dengan format berbeza, impl mana yang patut dipilih?
2. Bolehkah anda menulis `impl Display for Vec<Pekerja>`, di mana `Pekerja` ialah struct anda?
3. Kalau anda membalut `Vec<String>` dalam `struct Senarai(Vec<String>)`, berapa bait memori tambahan
   yang digunakan?
4. Anda menulis trait `TeksExt` dengan method `huruf_awal()` untuk `str`. Kenapa fail lain dalam
   projek yang sama tidak dapat memanggil `"abc".huruf_awal()`?

---

## Apa Itu Orphan Rule?

```
DEFINISI:

  Untuk implement trait T untuk type S,
  SEKURANG-KURANGNYA SATU daripada ini mesti MILIK CRATE ANDA:
    - Trait T, ATAU
    - Type S

  Kalau KEDUA-DUANYA dari crate luar → DILARANG!
  (Ini dipanggil "orphan implementation")

KEDUDUKANNYA:
  Orphan rule ialah SEPARUH daripada "coherence". Separuh lagi ialah
  semakan pertindihan (overlap check, ralat E0119).

FORMULA MUDAH:
  ✔ impl MyTrait   for ExternalType  → OK (trait kita)
  ✔ impl ExternalTrait for MyType    → OK (type kita)
  ✔ impl MyTrait   for MyType        → OK (kedua-dua kita)
  ✔ impl ExternalTrait<MyType> for ExternalType → OK! (RFC 2451:
       jenis tempatan sebagai parameter trait sudah cukup —
       contoh `impl From<MyType> for Vec<i32>`)
  ✘ impl ExternalTrait for ExternalType → DILARANG (E0117)
```

## 🗺️ Visual: Bolehkah Saya Tulis Impl Ini?

```text
impl  TRAIT  for  JENIS
        │           │
        ▼           ▼
 Trait milik crate saya? ──── ya ──────────────────────────────► ✔ BOLEH (trait sendiri, Bab 4–6)
        │ tidak
        ▼
 Jenis milik crate saya? ──── ya ──────────────────────────────► ✔ BOLEH (impl Display for Pekerja)
        │ tidak
        ▼
 Ada jenis TEMPATAN sebagai parameter, sebelum
 parameter generik yang "terdedah"?           ── ya ──────────► ✔ BOLEH (impl From<Pekerja> for Vec<i32>)
        │ tidak
        ▼
 ✘ E0117 / E0210  →  pilih: newtype (Bab 3) · trait sendiri (Bab 4) · extension trait (Bab 5)
                             · feature crate luar (Bab 9)
```

## 🏠 Analogi: Ubah Suai Rumah dan Kontraktor

- **Rumah anda (jenis anda):** anda boleh panggil mana-mana kontraktor (mana-mana trait, termasuk
  `Display` dan `Serialize`) untuk mengubah suainya.
- **Kontraktor anda sendiri (trait anda):** anda boleh hantar dia ke mana-mana rumah, termasuk rumah
  orang lain (`impl TraitSaya for Vec<T>`), kerana kerjanya hanya dikenali oleh anda.
- **Kontraktor orang lain ke rumah orang lain:** dilarang. Kalau dua pemilik tanah berbeza sama-sama
  menghantar kontraktor `Display` untuk mengecat rumah `Vec` dengan warna berbeza, rumah itu tidak
  boleh dicat dua warna. Itulah *coherence*.
- **Newtype:** anda membina **bilik tambahan milik anda** yang membalut rumah orang lain. Kini anda
  pemiliknya, jadi mana-mana kontraktor boleh bekerja di situ, dan saiznya sama seperti rumah asal.

---

## Peta Pembelajaran

```
Bab 1 → Kenapa Orphan Rule Wujud?
Bab 2 → Memahami Batasan Penuh
Bab 3 → Cara Kerja Sekeliling #1: Newtype Pattern
Bab 4 → Cara Kerja Sekeliling #2: Local Trait
Bab 5 → Cara Kerja Sekeliling #3: Extension Trait
Bab 6 → Cara Kerja Sekeliling #4: Blanket Impl
Bab 7 → Fundamental Coherence
Bab 8 → Contoh Real-World
Bab 9 → Pattern Lanjutan
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 ralat
🏗️     → Makmal: Pustaka Pembalut
```

---

# BAB 1: Kenapa Orphan Rule Wujud? 🛡️

## Masalah Tanpa Orphan Rule

```
Bayangkan Orphan Rule tidak wujud...

  Crate A:              Crate B:
  impl Display          impl Display
  for Vec<String>       for Vec<String>  ← siapa yang compiler pilih?!
  { ... }               { ... }

  Program anda guna KEDUA-DUA Crate A dan B.
  Compiler tidak tahu mana satu impl nak guna!
  → AMBIGUITI! 💥

Ini dipanggil "Coherence Problem":
  Tanpa Orphan Rule, trait impls boleh BERTINDIH
  dan compiler tidak boleh buat keputusan yang konsisten.
```

---

## Orphan Rule Jaga "Global Coherence"

```
Dengan Orphan Rule:

  Untuk setiap pasangan (Trait, Type),
  hanya boleh ada SATU implementation yang sah
  di seluruh ekosistem Rust.

  Crate serde:   → impl Serialize for String  (serde punya String? Tidak,
                                                tapi serde punya Serialize ✔)
  Crate uuid:    → impl Serialize for Uuid    (uuid punya Uuid ✔)
  Crate anda:    → impl Serialize for MyType  (anda punya MyType ✔)

  TIADA KONFLIK! Compiler tahu mana satu untuk setiap type.

Peraturan memastikan:
  ✔ Setiap (Trait, Type) ada paling banyak SATU impl
  ✔ Tiada "impl yang orphan" — selalu ada crate yang bertanggungjawab
  ✔ Downstream crates tidak boleh "break" upstream crates
  ✔ Ekosistem crate saling serasi
```

---

## 🧠 Brain Teaser #1

Tanpa Orphan Rule, apa yang akan berlaku dengan kod ini?

```rust,ignore
// crate-a (library):
impl std::fmt::Display for std::vec::Vec<i32> {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        write!(f, "LIST: {:?}", self)
    }
}

// crate-b (library):
impl std::fmt::Display for std::vec::Vec<i32> {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        write!(f, "ARRAY: {:?}", self)
    }
}

// program anda — guna kedua-dua:
use crate_a;
use crate_b;

fn main() {
    let v = vec![1, 2, 3];
    println!("{}", v); // Output apa? "LIST" atau "ARRAY"?
}
```

<details>
<summary>👀 Jawapan</summary>

**Ini adalah "impl conflict"** — program tidak akan compile (ralat E0119). Rust tiada konsep "urutan import" untuk memilih impl, jadi tanpa orphan rule, menambah satu crate boleh memecahkan kod yang dahulu compile.

Dalam ekosistem yang besar dengan ribuan crates, ini adalah **mimpi ngeri**:
- Program yang sama boleh berkelakuan berbeza bergantung pada crates mana yang di-import
- Upgrade sesuatu crate boleh mengubah behaviour crate lain secara senyap
- Debug menjadi hampir mustahil

Orphan Rule **mencegah ini sepenuhnya** pada peringkat compile time — bukan runtime!
</details>

---

# BAB 2: Memahami Batasan Penuh 🔍

## Kes yang Dibenarkan vs Dilarang

```rust
// Andaikan:
//   ExternalTrait  = serde::Serialize   (dari crate luar)
//   ExternalType   = std::vec::Vec<T>   (dari crate luar)
//   LocalTrait     = trait kita sendiri
//   LocalType      = struct kita sendiri

// ✔ DIBENARKAN: Trait kita, Type luar
trait LocalTrait { fn buat(&self) -> String; }

impl LocalTrait for Vec<i32> {
    fn buat(&self) -> String { format!("{:?}", self) }
}

// ✔ DIBENARKAN: Trait luar, Type kita
use std::fmt;

struct MyPoint(f64, f64);

impl fmt::Display for MyPoint {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "({}, {})", self.0, self.1)
    }
}

// ✔ DIBENARKAN: Kedua-dua milik kita
impl LocalTrait for MyPoint {
    fn buat(&self) -> String { self.to_string() }
}

// ❌ DILARANG: Kedua-dua dari luar
// impl fmt::Display for Vec<i32> { ... }  // ERROR!
// impl serde::Serialize for uuid::Uuid { ... } // ERROR!
```

---

## Generic Types — Lebih Kompleks

```rust
use std::fmt;

// Ada kes yang lebih halus dengan generics...

// ❌ DILARANG: T adalah parameter, kedua-dua trait dan outer type dari luar
// impl<T> fmt::Display for Vec<T> { ... } // ERROR!

// ✔ DIBENARKAN: Kalau ada LOCAL type terlibat
struct MyWrapper<T>(T);

impl<T: fmt::Debug> fmt::Display for MyWrapper<T> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "Wrapped({:?})", self.0)
    }
}

// ✔ DIBENARKAN: Local trait untuk external generic
trait MyIter {
    fn my_first(&self) -> Option<&i32>;
}

impl MyIter for Vec<i32> {
    fn my_first(&self) -> Option<&i32> {
        self.first()
    }
}

// Peraturan sebenar (RFC 2451 — "re-rebalancing coherence"):
// Untuk impl<P..> Trait<T1..Tn> for T0, impl dibenarkan jika:
//   1. Trait adalah lokal, ATAU
//   2. Sekurang-kurangnya satu Ti (T0, T1, ...) ialah jenis lokal, DAN
//      tiada parameter generik "uncovered" (P yang berdiri sendiri, bukan
//      di dalam jenis lain seperti Vec<P>) muncul SEBELUM Ti itu.
// Contoh: impl<T> From<T> for Vec<Local>  → E0210 (T uncovered dahulu)
//         impl<T> From<Local> for Vec<T>  → OK
```

---

## "Fundamental" Types — Pengecualian Khas

```rust
// Beberapa types dalam std adalah "fundamental" (#[fundamental]) dan
// mendapat pengecualian khas:
//   &T, &mut T, Box<T>, Pin<P>

// ✔ Ini DIBENARKAN kerana & dan Box adalah "fundamental":
use std::fmt;

struct MyType;

impl fmt::Display for &MyType {      // & adalah fundamental
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "ref MyType")
    }
}

impl fmt::Display for Box<MyType> {  // Box adalah fundamental
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "boxed MyType")
    }
}

// Sebab: #[fundamental] menjadikan &Local dan Box<Local> dikira sebagai
// jenis lokal dalam semakan coherence.
// AWAS: impl Display for &MyType hanya compile kerana MyType sendiri TIADA
// Display. Jika MyType melaksanakan Display, ia bertembung (E0119) dengan
// impl<T: Display> Display for &T dalam core.
```

---

# BAB 3: Cara Kerja Sekeliling #1: Newtype Pattern 🎁

## Penyelesaian Klasik — Bungkus Type Luar

```
MASALAH:
  Nak implement serde::Serialize untuk uuid::Uuid
  (kedua-dua dari crate luar → Orphan Rule halang)

PENYELESAIAN — Newtype Pattern:
  Bungkus uuid::Uuid dalam struct kita sendiri!
  Sekarang struct itu adalah LOCAL TYPE → boleh implement!
```

```rust
use serde::{Serialize, Deserialize, Serializer, Deserializer};
use uuid::Uuid;

// ─── Newtype Wrapper ──────────────────────────────────────────

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct MyUuid(Uuid);  // ← struct KITA yang bungkus Uuid orang lain

impl MyUuid {
    fn new() -> Self {
        MyUuid(Uuid::new_v4())
    }

    fn inner(&self) -> &Uuid {
        &self.0
    }
}

// Sekarang boleh implement Serialize untuk MyUuid! (MyUuid adalah LOCAL)
impl Serialize for MyUuid {
    fn serialize<S: Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&self.0.to_string())
    }
}

impl<'de> Deserialize<'de> for MyUuid {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        let s = String::deserialize(d)?;
        Uuid::parse_str(&s)
            .map(MyUuid)
            .map_err(serde::de::Error::custom)
    }
}

// Boleh implement Display juga!
impl std::fmt::Display for MyUuid {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        write!(f, "{}", self.0)
    }
}

// ⚠️ Deref di sini untuk DEMO. Rust API Guidelines (C-DEREF) menasihatkan
// Deref hanya untuk smart pointer: ia "membocorkan" semua method jenis dalam
// dan boleh memintas syarat (invariant) newtype. Dalam kod sebenar, delegasi
// method yang perlu secara eksplisit. (Lihat juga Advanced Traits › Bab 4.)
// Deref untuk akses mudah ke Uuid methods
impl std::ops::Deref for MyUuid {
    type Target = Uuid;
    fn deref(&self) -> &Uuid { &self.0 }
}

fn main() {
    let id = MyUuid::new();
    let json = serde_json::to_string(&id).unwrap();
    println!("JSON: {}", json); // "550e8400-e29b-41d4-a716-..."

    let id2: MyUuid = serde_json::from_str(&json).unwrap();
    println!("Parse: {}", id2);

    // Deref membolehkan guna Uuid methods terus
    println!("Version: {:?}", id.get_version());
}
```

---

## Newtype dengan From/Into untuk Kemudahan

```rust
use std::fmt;

// Newtype untuk Vec<String> — nak implement Display
struct StringList(Vec<String>);

impl From<Vec<String>> for StringList {
    fn from(v: Vec<String>) -> Self {
        StringList(v)
    }
}

impl From<StringList> for Vec<String> {
    fn from(s: StringList) -> Vec<String> {
        s.0
    }
}

impl fmt::Display for StringList {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "[{}]", self.0.join(", "))
    }
}

// Wrapper untuk HashMap dengan custom ordering
use std::collections::HashMap;

struct SortedMap(HashMap<String, i32>);

impl fmt::Display for SortedMap {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let mut pairs: Vec<(&String, &i32)> = self.0.iter().collect();
        pairs.sort_by_key(|(k, _)| k.as_str());
        write!(f, "{{")?;
        for (i, (k, v)) in pairs.iter().enumerate() {
            if i > 0 { write!(f, ", ")?; }
            write!(f, "{}: {}", k, v)?;
        }
        write!(f, "}}")
    }
}

fn main() {
    let senarai: StringList = vec![
        "Ali".to_string(),
        "Siti".to_string(),
        "Amin".to_string(),
    ].into();

    println!("{}", senarai); // [Ali, Siti, Amin]

    let mut map = HashMap::new();
    map.insert("z-item".to_string(), 3);
    map.insert("a-item".to_string(), 1);
    map.insert("m-item".to_string(), 2);

    let sorted = SortedMap(map);
    println!("{}", sorted); // {a-item: 1, m-item: 2, z-item: 3}
}
```

---

## Kelemahan Newtype

```rust
// Masalah Newtype: Perlu expose SEMUA methods yang nak digunakan

struct MyVec<T>(Vec<T>);

impl<T> MyVec<T> {
    // Terpaksa implement SETIAP method yang nak guna
    fn push(&mut self, item: T)    { self.0.push(item) }
    fn len(&self) -> usize         { self.0.len() }
    fn is_empty(&self) -> bool     { self.0.is_empty() }
    fn iter(&self) -> std::slice::Iter<'_, T> { self.0.iter() }
    // ... dan seterusnya — ini sangat membosankan!
}

// "Penyelesaian": Deref → auto-expose semua methods.
// ⚠️ Mudah, tetapi bercanggah dengan C-DEREF (lihat amaran di atas):
// DerefMut khususnya membenarkan pemanggil memintas syarat newtype.
use std::ops::{Deref, DerefMut};

struct BetterVec<T>(Vec<T>);

impl<T> Deref for BetterVec<T> {
    type Target = Vec<T>;
    fn deref(&self) -> &Vec<T> { &self.0 }
}

impl<T> DerefMut for BetterVec<T> {
    fn deref_mut(&mut self) -> &mut Vec<T> { &mut self.0 }
}

fn main() {
    let mut v = BetterVec(vec![1, 2, 3]);
    v.push(4);      // ← Vec::push via Deref!
    v.sort();       // ← Vec::sort via Deref!
    println!("{}", v.len()); // ← Vec::len via Deref!
    println!("{:?}", *v);    // deref explicit
}
```

---

# BAB 4: Cara Kerja Sekeliling #2: Local Trait 📋

## Buat Trait Sendiri

Trait **milik anda** boleh dilaksanakan untuk apa-apa jenis: jenis anda, jenis `std`, jenis crate
lain, malah secara generik. Gunakan ini bila anda mahu **satu antara muka** yang dikongsi oleh
beberapa jenis, contohnya untuk log audit:

```rust
use std::collections::HashMap;

// Trait SENDIRI: "boleh diringkaskan untuk log audit".
// Kerana trait ini milik kita, kita boleh implement untuk jenis kita DAN jenis luar.
trait RingkasanAudit {
    fn ringkasan_audit(&self) -> String;
}

struct Pekerja {
    nama: String,
    gred: u8,
}

impl RingkasanAudit for Pekerja {
    // jenis kita
    fn ringkasan_audit(&self) -> String {
        format!("Pekerja {} (gred {})", self.nama, self.gred)
    }
}

impl RingkasanAudit for HashMap<String, String> {
    // jenis luar (std) — dibenarkan kerana TRAIT milik kita
    fn ringkasan_audit(&self) -> String {
        let mut kunci: Vec<&String> = self.keys().collect();
        kunci.sort();
        format!("{} medan berubah: {:?}", self.len(), kunci)
    }
}

impl<T: RingkasanAudit> RingkasanAudit for Vec<T> {
    // jenis luar generik
    fn ringkasan_audit(&self) -> String {
        format!("{} rekod", self.len())
    }
}

fn log_audit(item: &impl RingkasanAudit) {
    println!("[AUDIT] {}", item.ringkasan_audit());
}

fn main() {
    let p = Pekerja { nama: "Aminah".into(), gred: 41 };
    log_audit(&p);

    let mut ubah = HashMap::new();
    ubah.insert("emel".to_string(), "baru@example.com".to_string());
    ubah.insert("alamat".to_string(), "Kota Bharu".to_string());
    log_audit(&ubah);

    log_audit(&vec![p]);
}
```

Output sebenar:

```text
[AUDIT] Pekerja Aminah (gred 41)
[AUDIT] 2 medan berubah: ["alamat", "emel"]
[AUDIT] 1 rekod
```

**Trait sendiri vs extension trait (Bab 5):** kedua-duanya trait tempatan. Bezanya tujuan. Trait
sendiri seperti `RingkasanAudit` ialah **antara muka** yang digunakan melalui generik
(`&impl RingkasanAudit`). Extension trait (`XxxExt`) hanya cara **menambah method** pada satu
jenis luar supaya boleh dipanggil dengan sintaks titik.

---

## 🧠 Brain Teaser #2

Apakah perbezaan antara Newtype Pattern dan Local Trait?

<details>
<summary>👀 Jawapan</summary>

```
Newtype Pattern:
  Bungkus external type dalam struct baru.
  Guna bila: Nak implement EXTERNAL TRAIT untuk external type.
  Trade-off: Perlu unwrap/wrap type bila hantar ke fungsi yang jangka
             original type. Perlu Deref kalau nak expose methods.

  struct MyUuid(Uuid);
  impl Serialize for MyUuid { ... }  // ← Serialize adalah external

Local Trait:
  Buat TRAIT SENDIRI yang extend external type.
  Guna bila: Nak tambah BEHAVIOR BARU ke external type.
  Trade-off: Caller perlu `use YourCrate::YourTrait` untuk akses
             methods baru. Tidak berfungsi untuk standard traits
             macam Display, Serialize, dll.

  trait MyExt { fn buat_sesuatu(&self); }
  impl MyExt for Vec<i32> { ... }  // ← Vec adalah external

BILA GUNA APA:
  Nak Display, Serialize, Hash, dll. untuk external type?
    → Newtype Pattern (sebab traits ini sudah defined)

  Nak tambah method khas untuk external type?
    → Local Trait (lebih flexible, tiada wrapping overhead)
```
</details>

---

# BAB 5: Cara Kerja Sekeliling #3: Extension Trait 🔌

## Pattern Extension Trait yang Idiomatik

```rust
// Extension Trait = Local Trait yang "extend" external type
// Pattern ini sangat popular dalam ekosistem Rust!

// Contoh: itertools crate extend Iterator dengan methods baru
// Contoh: tokio extend standard types dengan async methods

// Mari buat extension trait untuk Iterator

trait IteratorExt: Iterator {
    // Kira dan return (count, sum) serentak
    fn kira_dan_jumlah(self) -> (usize, Self::Item)
    where
        Self: Sized,
        // Sum: untuk dapat nilai "sifar" permulaan; Add: supaya boleh `sum + item`
        Self::Item: std::iter::Sum + std::ops::Add<Output = Self::Item> + Copy,
    {
        let mut count = 0;
        let mut sum: Self::Item = std::iter::empty::<Self::Item>().sum(); // sifar
        for item in self {
            count += 1;
            sum = sum + item;
        }
        (count, sum)
    }

    // Chunk iterator ke Vec<Vec<T>>
    fn chunks_of(self, saiz: usize) -> Vec<Vec<Self::Item>>
    where
        Self: Sized,
    {
        let mut hasil = Vec::new();
        let mut chunk = Vec::new();
        for item in self {
            chunk.push(item);
            if chunk.len() == saiz {
                hasil.push(chunk);
                chunk = Vec::new();
            }
        }
        if !chunk.is_empty() {
            hasil.push(chunk);
        }
        hasil
    }

    // Filter dan count dalam satu pass
    fn kira_yang(self, predicate: impl Fn(&Self::Item) -> bool) -> usize
    where
        Self: Sized,
    {
        self.filter(|x| predicate(x)).count()
    }
}

// Implement untuk SEMUA Iterator (blanket implementation)
impl<I: Iterator> IteratorExt for I {}

fn main() {
    let nombor = vec![1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

    // Guna extension methods baru
    let chunks = nombor.iter().cloned().chunks_of(3);
    println!("{:?}", chunks);
    // [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10]]

    let bilangan_genap = nombor.iter().kira_yang(|&&n| n % 2 == 0);
    println!("Genap: {}", bilangan_genap); // 5

    // Caller perlu import trait untuk guna methods baru
    // use my_crate::IteratorExt;  ← ini perlu dalam kod mereka
}
```

---

## ResultExt — Extension untuk Result

```rust
// Extend Result dengan methods berguna

trait ResultExt<T, E> {
    fn log_err(self, konteks: &str) -> Self where E: std::fmt::Display;
    fn ok_atau_log(self, konteks: &str) -> Option<T> where E: std::fmt::Display;
    fn map_err_ke_string(self) -> Result<T, String> where E: std::fmt::Display;
}

impl<T, E: std::fmt::Display> ResultExt<T, E> for Result<T, E> {
    fn log_err(self, konteks: &str) -> Self {
        if let Err(ref e) = self {
            eprintln!("[ERROR] {}: {}", konteks, e);
        }
        self
    }

    fn ok_atau_log(self, konteks: &str) -> Option<T> {
        match self {
            Ok(val) => Some(val),
            Err(e)  => {
                eprintln!("[WARN] {}: {}", konteks, e);
                None
            }
        }
    }

    fn map_err_ke_string(self) -> Result<T, String> {
        self.map_err(|e| e.to_string())
    }
}

fn main() {
    // log_err — log bila ada error, teruskan Result
    let r: Result<i32, _> = "abc".parse::<i32>()
        .log_err("Parse port"); // log error, teruskan Err

    // ok_atau_log — convert ke Option, log kalau Err
    let nilai = "42".parse::<i32>()
        .ok_atau_log("Parse nombor"); // Some(42), tiada log

    let tiada = "xyz".parse::<i32>()
        .ok_atau_log("Parse lagi"); // None, log error

    println!("{:?}", r);    // Err(...)
    println!("{:?}", nilai); // Some(42)
    println!("{:?}", tiada); // None
}
```

---

# BAB 6: Cara Kerja Sekeliling #4: Blanket Impl 🌐

> Asas blanket impl (sintaks, bound, contoh `std`) ada di rumah canonical:
> [Trait System › BAB 4: Blanket Implementations](trait_system.md#bab-4-blanket-implementations-).
> Bab ini fokus pada sudut orphan rule: blanket impl hanya dibenarkan untuk trait **anda sendiri**.

## Implement untuk Semua Types yang Memenuhi Syarat

```rust
// Blanket impl = implement trait untuk SEMUA types yang satisfy bounds

trait Ringkas {
    fn ringkas(&self) -> String;
}

// Implement untuk SEMUA types yang ada Display
impl<T: std::fmt::Display> Ringkas for T {
    fn ringkas(&self) -> String {
        let s = format!("{}", self);
        // Kira aksara, bukan bait: &s[..17] panic pada aksara berbilang bait
        if s.chars().count() > 20 {
            let potong: String = s.chars().take(17).collect();
            format!("{potong}...")
        } else {
            s
        }
    }
}

// Kini SEMUA type yang implement Display
// secara automatik dapat .ringkas() !
fn main() {
    println!("{}", 42i32.ringkas());           // "42"
    println!("{}", 3.14f64.ringkas());          // "3.14"
    println!("{}", "Hello, world!".ringkas());  // "Hello, world!"
    println!("{}", "Ini adalah teks yang sangat panjang sekali".ringkas());
    // "Ini adalah teks y..." (17 aksara pertama + "...")
}
```

---

## Blanket Impl dalam Standard Library

```rust
// std library sendiri guna blanket impl secara meluas!

// Contoh 1: ToString — auto-derived dari Display
// impl<T: fmt::Display> ToString for T { ... }
// → Semua type yang ada Display boleh .to_string()

// Contoh 2: Into dari From
// impl<T, U> Into<U> for T where U: From<T> { ... }
// → Implement From → dapat Into secara automatik!

// Kita boleh buat serupa:
trait Muat {
    fn muat_dari(sumber: &str) -> Option<Self> where Self: Sized;
}

trait MuatMudah: Muat {
    fn muat_atau_default(sumber: &str) -> Self where Self: Default {
        Self::muat_dari(sumber).unwrap_or_default()
    }
}

// Blanket: SEMUA type yang implement Muat dapat MuatMudah
impl<T: Muat + Default> MuatMudah for T {}

// Buat dua types yang implement Muat
#[derive(Debug, Default)]
struct NilaiInt(i32);

#[derive(Debug, Default)]
struct NilaiBool(bool);

impl Muat for NilaiInt {
    fn muat_dari(s: &str) -> Option<Self> {
        s.parse::<i32>().ok().map(NilaiInt)
    }
}

impl Muat for NilaiBool {
    fn muat_dari(s: &str) -> Option<Self> {
        match s.to_lowercase().as_str() {
            "true" | "1" | "ya" => Some(NilaiBool(true)),
            "false" | "0" | "tidak" => Some(NilaiBool(false)),
            _ => None,
        }
    }
}

fn main() {
    // Kedua-dua dapat MuatMudah secara automatik!
    let n = NilaiInt::muat_atau_default("42");
    println!("{:?}", n); // NilaiInt(42)

    let n2 = NilaiInt::muat_atau_default("bukan nombor");
    println!("{:?}", n2); // NilaiInt(0) ← default

    let b = NilaiBool::muat_atau_default("ya");
    println!("{:?}", b); // NilaiBool(true)
}
```

---

# BAB 7: Fundamental Coherence & Edge Cases 🎯

## Kes Rumit: Generic Parameters

```rust
// Peraturan yang lebih tepat:
// Impl dibenarkan kalau LOCAL TYPE "covers" type parameter

// ✔ OK: Local type covers T
struct Wrapper<T>(T);

impl<T: std::fmt::Display> std::fmt::Debug for Wrapper<T> {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        write!(f, "Wrapper({})", self.0)
    }
}

// ✔ OK: Trait dari local crate, T adalah uncovered
trait MyTrait<T> { fn laksana(&self, x: T); }
impl<T> MyTrait<T> for Vec<T>
where T: Clone
{
    fn laksana(&self, _x: T) { }
}

// ❌ DILARANG: External trait, external type, T tidak covered
// impl<T> std::fmt::Display for Vec<T>
// where T: std::fmt::Display
// { ... } // ERROR!

// Kenapa dilarang? Di sini T SEBENARNYA "covered" (ia di dalam Vec<T>).
// Masalahnya: tiada jenis LOKAL langsung — Display dan Vec kedua-duanya
// dari std — jadi ia E0117. (Ralat "uncovered" ialah E0210, contohnya
// impl<T> Display for T, di mana T berdiri sendiri.)
```

---

## Negative Impls & Auto Traits (Advanced)

```rust
// Rust ada "auto traits" — Send, Sync, Unpin, UnwindSafe
// Ini di-implement secara automatik kalau semua fields implement

// TIDAK perlu implement manual (auto-derived):
struct SafeType {
    data: i32,     // i32: Send + Sync
    name: String,  // String: Send + Sync
}
// SafeType auto-implement Send + Sync!

// Kalau ada field yang TIDAK Send/Sync:
use std::rc::Rc;
struct NotSafe {
    data: Rc<i32>,  // Rc TIDAK Send/Sync!
}
// NotSafe auto NOT Send + NOT Sync!

// `unsafe impl Send` ialah opt-IN (berjanji jenis ini selamat dihantar),
// bukan opt-out. Untuk i32 ia tidak perlu (sudah Send). Opt-out stabil:
// tambah PhantomData<*const ()> — `impl !Send` (negative impl) masih unstable.
struct ManualOverride(i32);

// unsafe kerana kita jamin ia selamat tapi compiler tidak boleh verify
unsafe impl Send for ManualOverride {}
unsafe impl Sync for ManualOverride {}

// Negative impl (nightly Rust):
// impl !Send for MyType {}  // Explicitly NOT Send
```

---

## Overlapping Impls — Bila Dua Impl Conflict

Semakan pertindihan (separuh lagi coherence): dua impl yang boleh terpakai pada jenis yang
sama ditolak dengan E0119. Contoh sebenar dan pilihan penyelesaian:
[Ralat 2 (E0119)](#ralat-2-e0119--dua-impl-bertindih).

---

# BAB 8: Contoh Real-World 🌍

## Serde + External Types

```rust
use serde::{Serialize, Deserialize};

// MASALAH: Nak serialize chrono::DateTime ke format custom
// chrono punya DateTime, serde punya Serialize → Orphan!

// PENYELESAIAN: Modul dengan serialize/deserialize functions
// (pattern popular dalam ecosystem Rust)

mod datetime_format {
    use chrono::{DateTime, NaiveDateTime, Utc};
    use serde::{Serializer, Deserializer, Deserialize};

    const FORMAT: &str = "%Y-%m-%dT%H:%M:%S%.3fZ";

    pub fn serialize<S: Serializer>(
        dt: &DateTime<Utc>,
        s: S,
    ) -> Result<S::Ok, S::Error> {
        s.serialize_str(&dt.format(FORMAT).to_string())
    }

    pub fn deserialize<'de, D: Deserializer<'de>>(
        d: D,
    ) -> Result<DateTime<Utc>, D::Error> {
        let s = String::deserialize(d)?;
        NaiveDateTime::parse_from_str(&s, FORMAT)
            .map(|naive| naive.and_utc())
            .map_err(serde::de::Error::custom)
    }
}

#[derive(Debug, Serialize, Deserialize)]
struct Peristiwa {
    nama: String,
    #[serde(with = "datetime_format")]
    masa: chrono::DateTime<chrono::Utc>,
}
```

---

## Display untuk Vec — Newtype Solution

```rust
use std::fmt;

// MASALAH: Vec<T> tiada Display — nak format cantik
// Vec adalah external, Display adalah external → Orphan!

// PENYELESAIAN 1: Newtype
struct PaparVec<T>(Vec<T>);

impl<T: fmt::Display> fmt::Display for PaparVec<T> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "[")?;
        for (i, item) in self.0.iter().enumerate() {
            if i > 0 { write!(f, ", ")?; }
            write!(f, "{}", item)?;
        }
        write!(f, "]")
    }
}

// PENYELESAIAN 2: Helper function. (Newtype sendiri TIADA kos runtime;
// fungsi ini malah membuat alokasi Vec<String> + String, manakala
// newtype di atas menulis terus ke formatter. Bezanya kos ERGONOMIK.)
fn format_vec<T: fmt::Display>(v: &[T]) -> String {
    let items: Vec<String> = v.iter().map(|x| x.to_string()).collect();
    format!("[{}]", items.join(", "))
}

fn main() {
    let nombor = vec![1, 2, 3, 4, 5];
    let nama = vec!["Ali", "Siti", "Amin"];

    // Newtype approach
    println!("{}", PaparVec(nombor.clone())); // [1, 2, 3, 4, 5]
    println!("{}", PaparVec(nama.clone()));   // [Ali, Siti, Amin]

    // Helper function approach
    println!("{}", format_vec(&nombor));      // [1, 2, 3, 4, 5]
    println!("{}", format_vec(&nama));        // [Ali, Siti, Amin]
}
```

---

## Axum + Custom Response Type

```rust
// MASALAH: Nak impl axum::response::IntoResponse
// untuk types dari crate lain

use axum::response::{IntoResponse, Response};
use axum::http::StatusCode;
use axum::Json;

// ❌ TIDAK BOLEH: axum trait + external type
// impl IntoResponse for serde_json::Value { ... } // Error!

// ✔ PENYELESAIAN: Newtype wrapper
struct JsonResponse(serde_json::Value);

impl IntoResponse for JsonResponse {
    fn into_response(self) -> Response {
        Json(self.0).into_response()
    }
}

// Atau lebih praktikal — buat ApiResponse sendiri
#[derive(serde::Serialize)]
struct ApiResponse<T: serde::Serialize> {
    berjaya: bool,
    data: Option<T>,
    mesej: Option<String>,
}

impl<T: serde::Serialize> IntoResponse for ApiResponse<T> {
    fn into_response(self) -> Response {
        let status = if self.berjaya {
            StatusCode::OK
        } else {
            StatusCode::BAD_REQUEST
        };
        (status, Json(self)).into_response()
    }
}
```

---

# BAB 9: Pattern Lanjutan 🎯

## Sealed Trait — Hadkan Siapa Boleh Implement

```rust
// Sealed Trait = trait yang menggunakan PRIVASI MODUL (bukan orphan rule)
// untuk HADKAN crate lain daripada melaksanakannya!

// Buat inner sealed trait yang private
mod sealed {
    pub trait Sealed {}

    // Hanya implement untuk types yang kita izinkan
    impl Sealed for i32 {}
    impl Sealed for f64 {}
    impl Sealed for String {}
    impl Sealed for bool {}
}

// Public trait yang depend on Sealed
// Orang luar TIDAK BOLEH implement ini kerana mereka
// tidak boleh implement sealed::Sealed (private module!)
pub trait NilaiSelamat: sealed::Sealed {
    fn ke_json_value(&self) -> String;
}

impl NilaiSelamat for i32 {
    fn ke_json_value(&self) -> String { self.to_string() }
}

impl NilaiSelamat for f64 {
    fn ke_json_value(&self) -> String { self.to_string() }
}

impl NilaiSelamat for String {
    fn ke_json_value(&self) -> String { format!("\"{}\"", self) }
}

impl NilaiSelamat for bool {
    fn ke_json_value(&self) -> String { self.to_string() }
}

// Pengguna library boleh GUNA trait, tapi tidak boleh IMPLEMENT!
// Ini berguna untuk:
//   - API yang nak control jenis apa yang boleh digunakan
//   - Prevent future-compatibility breaks
//   - Type-state pattern

fn main() {
    fn papar_json(val: &impl NilaiSelamat) {
        println!("{}", val.ke_json_value());
    }

    papar_json(&42i32);          // 42
    papar_json(&3.14f64);        // 3.14
    papar_json(&"hello".to_string()); // "hello"

    // struct Asing;
    // impl NilaiSelamat for Asing {}  // ← ERROR! Tidak boleh implement
}
```

---

## Workaround Melalui Cargo Features

```toml
# Cara sebenar yang digunakan oleh crates popular!
# uuid crate sendiri ada feature untuk serde:

[dependencies]
uuid = { version = "1", features = ["v4", "serde"] }
#                                          ^^^
#                         Ini enable impl Serialize/Deserialize
#                         dalam uuid crate sendiri!

chrono = { version = "0.4", features = ["serde"] }
# Sama! chrono sendiri implement Serialize apabila feature "serde" aktif.
```

```rust
// Bagaimana uuid buat ini:
// (dalam uuid/src/lib.rs)

#[cfg(feature = "serde")]
impl serde::Serialize for Uuid {
    // Boleh! Sebab ini DALAM CRATE uuid sendiri
    // uuid punya Uuid → boleh implement external trait serde::Serialize
    fn serialize<S>(&self, s: S) -> Result<S::Ok, S::Error>
    where S: serde::Serializer
    {
        s.serialize_str(&self.to_string())
    }
}

// Pelajaran: Kalau anda library author, expose feature flags
// untuk integrasi dengan crates lain!
```

---

## 🧠 Brain Teaser #3

Apakah yang berlaku di sini, dan bagaimana betulkan?

```rust,compile_fail,E0117
// crate saya: my-utils
use std::fmt;
use chrono::{Datelike, NaiveDate};

// Saya nak semua NaiveDate boleh print dengan format Malaysia
// Tapi ini Orphan Rule violation...

impl fmt::Display for NaiveDate {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{}/{}/{}", self.day(), self.month(), self.year())
    }
}

fn main() {
    let tarikh = NaiveDate::from_ymd_opt(2024, 1, 15).unwrap();
    println!("{}", tarikh);
}
```

<details>
<summary>👀 Jawapan</summary>

**Masalah:** `fmt::Display` dari std dan `NaiveDate` dari chrono — kedua-dua external, Orphan Rule halang.
Output sebenar:

```text
error[E0117]: only traits defined in the current crate can be implemented for types defined outside of the crate
 --> src\bin\e_teaser3.rs:4:1
  |
4 | impl fmt::Display for NaiveDate {
  | ^^^^^^^^^^^^^^^^^^^^^^---------
  |                       |
  |                       `NaiveDate` is not defined in the current crate
  |
  = note: impl doesn't have any local type before any uncovered type parameters
  = note: for more information see https://doc.rust-lang.org/reference/items/implementations.html#orphan-rules
  = note: define and implement a trait or new type instead
```

Lagipun `NaiveDate` sudah ada `Display` sendiri dalam chrono, jadi walaupun orphan rule tiada,
impl kedua akan bertindih (E0119).

**4 cara penyelesaian:**

```rust
// ── Cara 1: Newtype ──────────────────────────────────────────
use chrono::{Datelike, NaiveDate}; // Datelike: untuk .day(), .month(), .year()
use std::fmt;

struct TarikhMalaysia(NaiveDate);

impl fmt::Display for TarikhMalaysia {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{}/{}/{}", self.0.day(), self.0.month(), self.0.year())
    }
}

let t = TarikhMalaysia(NaiveDate::from_ymd_opt(2024, 1, 15).unwrap());
println!("{}", t); // 15/1/2024

// ── Cara 2: Helper function ─────────────────────────────────
fn format_tarikh(d: &NaiveDate) -> String {
    format!("{}/{}/{}", d.day(), d.month(), d.year())
}

let t = NaiveDate::from_ymd_opt(2024, 1, 15).unwrap();
println!("{}", format_tarikh(&t)); // 15/1/2024

// ── Cara 3: Extension Trait ─────────────────────────────────
trait TarikhExt {
    fn format_malaysia(&self) -> String;
}

impl TarikhExt for NaiveDate {
    fn format_malaysia(&self) -> String {
        format!("{}/{}/{}", self.day(), self.month(), self.year())
    }
}

println!("{}", t.format_malaysia()); // 15/1/2024

// ── Cara 4: chrono format (paling mudah!) ─────────────────
println!("{}", t.format("%d/%m/%Y")); // 15/01/2024
// chrono dah ada format() — selalu check docs dulu!
```
</details>

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Masa compile, setiap crate** | Compiler menyemak setiap `impl` dengan maklumat crate itu dan crate yang **digunakannya** sahaja. Ia tidak tahu crate lain yang akan digabungkan nanti |
| **Masa compile** | Orphan rule menjamin tiada dua crate yang tidak saling mengenali boleh menulis impl untuk pasangan (trait, jenis) yang sama. Semakan pertindihan (E0119) menjamin tiada dua impl bertindih **dalam** satu crate dan crate di atasnya |
| **Masa compile** | Method extension trait hanya ditemui kalau trait itu dalam skop (`use`). Ia bukan method sebenar jenis itu |
| **Masa runtime** | Tiada apa-apa. Newtype tiada kos memori atau kelajuan; method trait dipanggil terus (static dispatch) melainkan melalui `dyn` |

Butiran yang patut anda tahu:

1. **Kenapa "kedua-dua crate" tidak cukup diperiksa bersama?** Crate dibina secara berasingan dan
   di-cache. Kalau pertindihan hanya dikesan semasa menggabungkan, menambah crate baru ke projek
   boleh memecahkan kod yang sudah lama berfungsi. Orphan rule membuatkan setiap crate boleh disemak
   **seorang diri**.
2. **Peraturan sebenar (RFC 2451):** `impl<P1..Pn> Trait<T1..Tn> for T0` dibenarkan kalau trait itu
   tempatan, **atau** sekurang-kurangnya satu daripada `T0..Tn` ialah jenis tempatan, dan tiada
   parameter generik "terdedah" (contohnya `T` yang berdiri sendiri) **sebelum** jenis tempatan pertama.
   Sebab itu `impl From<NoPekerja> for String` sah, tetapi `impl<T: Ringkas> Display for T` ialah E0210.
3. **Jenis "fundamental":** `&T`, `&mut T`, `Box<T>` dan `Pin<P>` dianggap "telus". `impl Display for
   Box<JenisSaya>` dibenarkan seolah-olah ia `JenisSaya`. `Vec<T>` bukan fundamental, jadi
   `impl Display for Vec<JenisSaya>` tetap E0117.
4. **Newtype tiada kos saiz.** Diukur dengan `size_of` (64-bit): `Vec<String>` 24 bait,
   `struct Senarai(Vec<String>)` 24 bait; `u64` 8 bait, `struct Id(u64)` 8 bait. Tambah
   `#[repr(transparent)]` kalau anda perlukan jaminan susun atur sama untuk FFI atau `transmute`.
5. **Menambah impl dalam library ialah perubahan yang boleh memecahkan pengguna.** Kalau crate `uuid`
   menambah `impl Serialize for Uuid` (tanpa feature), sesiapa yang menggunakan newtype atau trait
   sendiri tidak terjejas; itulah sebabnya ekosistem memilih *feature flag* untuk impl antara crate.

---

# 🧪 Dari Salah ke Betul: Ralat Orphan Rule & Coherence

Output sebenar `cargo build` (rustc 1.100.1, edition 2024; pada Windows laluan dipapar
`src\main.rs` atau `src\bin\…`).

## Ralat 1: E0117 — trait luar untuk jenis luar

```rust,compile_fail,E0117
use std::fmt;

impl fmt::Display for Vec<u32> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{} item", self.len())
    }
}

fn main() {
    println!("{}", vec![1290u32, 650]);
}
```

```text
error[E0117]: only traits defined in the current crate can be implemented for types defined outside of the crate
 --> src/main.rs:3:1
  |
3 | impl fmt::Display for Vec<u32> {
  | ^^^^^^^^^^^^^^^^^^^^^^--------
  |                       |
  |                       `Vec` is not defined in the current crate
  |
  = note: impl doesn't have any local type before any uncovered type parameters
  = note: for more information see https://doc.rust-lang.org/reference/items/implementations.html#orphan-rules
  = note: define and implement a trait or new type instead
```

`note` terakhir memberi dua jalan keluar: trait sendiri, atau **newtype**. Newtype
membalut jenis luar dalam jenis tempatan — dan tiada kos saiz (diukur: `Vec<u32>` dan
`struct S(Vec<u32>)` kedua-duanya 24 bait):

```rust
use std::fmt;

/// Newtype: jenis TEMPATAN yang membalut Vec<u32> (jenis luar)
struct SenaraiHarga(Vec<u32>);

impl fmt::Display for SenaraiHarga {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let jumlah: u32 = self.0.iter().sum();
        write!(f, "{} item, jumlah RM{}.{:02}", self.0.len(), jumlah / 100, jumlah % 100)
    }
}

fn main() {
    println!("{}", SenaraiHarga(vec![1290, 650]));
}
```

Output sebenar: `2 item, jumlah RM19.40`

## Ralat 2: E0119 — dua impl bertindih

```rust,compile_fail,E0119
trait Label {
    fn label(&self) -> String;
}

impl<T: std::fmt::Display> Label for T {
    fn label(&self) -> String {
        format!("[{self}]")
    }
}

impl Label for i32 {
    fn label(&self) -> String {
        format!("#{self}")
    }
}

fn main() {
    println!("{}", 5.label());
}
```

```text
error[E0119]: conflicting implementations of trait `Label` for type `i32`
  --> src/main.rs:11:1
   |
 5 | impl<T: std::fmt::Display> Label for T {
   | -------------------------------------- first implementation here
...
11 | impl Label for i32 {
   | ^^^^^^^^^^^^^^^^^^ conflicting implementation for `i32`
```

Blanket impl sudah meliputi `i32` (kerana `i32: Display`). Rust stabil tidak membenarkan
"pengkhususan" (*specialization* masih unstable), jadi tiada impl kedua untuk jenis yang
sama. Pilihan: buang blanket impl dan tulis impl untuk setiap jenis, atau balut `i32` dalam
newtype yang mempunyai impl sendiri.

## Ralat 3: E0599 — extension trait tidak dalam skop

```rust,compile_fail,E0599
mod alat {
    pub trait TeksExt {
        fn huruf_awal(&self) -> String;
    }

    impl TeksExt for str {
        fn huruf_awal(&self) -> String {
            self.split_whitespace().filter_map(|k| k.chars().next()).collect()
        }
    }
}

fn main() {
    println!("{}", "Lembaga Kemajuan Pertanian".huruf_awal());
}
```

```text
error[E0599]: no method named `huruf_awal` found for reference `&'static str` in the current scope
  --> src\bin\e0599_scope.rs:14:49
   |
14 |     println!("{}", "Lembaga Kemajuan Pertanian".huruf_awal());
   |                                                 ^^^^^^^^^^ method not found in `&'static str`
   |
   = help: items from traits can only be used if the trait is in scope
help: trait `TeksExt` which provides `huruf_awal` is implemented but not in scope; perhaps you want to import it
   |
 1 + use crate::alat::TeksExt;
   |
```

**Kenapa:** method extension trait bukan sebahagian daripada `str`; ia hanya kelihatan bila trait itu
diimport. **Betulkan:** `use crate::alat::TeksExt;`. Library biasanya menyediakan modul `prelude`
(`use mylib::prelude::*;`) supaya pengguna tidak perlu mengimport setiap trait satu demi satu.

## Ralat 4: E0210 — parameter generik "terdedah"

```rust,compile_fail,E0210
use std::fmt;

trait Ringkas {}

impl<T: Ringkas> fmt::Display for T {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "(ringkas)")
    }
}

fn main() {}
```

```text
error[E0210]: type parameter `T` must be used as an argument to some local type (e.g., `MyStruct<T>`)
 --> src\bin\e0210.rs:5:6
  |
5 | impl<T: Ringkas> fmt::Display for T {
  |      ^ uncovered type parameter
  |
  = note: implementing a foreign trait is only possible if at least one of the types for which it is implemented is local
  = note: only traits defined in the current crate can be implemented for a type parameter
```

**Kenapa:** `T` boleh menjadi **apa-apa** jenis, termasuk jenis crate lain yang mungkin sudah ada
`Display`. Walaupun `Ringkas` milik anda, sempadan trait tidak menjadikan `T` tempatan.
**Betulkan:** balut dalam jenis tempatan (`struct Papar<T>(T); impl<T: Ringkas> Display for Papar<T>`),
atau berikan `Ringkas` method `fn ringkas(&self) -> String` dan biarkan pemanggil menggunakannya.

## Ralat 5: E0599 — newtype "kehilangan" method jenis dalamannya

```rust,compile_fail,E0599
struct Senarai(Vec<String>);

fn main() {
    let s = Senarai(vec!["Ali".into(), "Siti".into()]);
    println!("{}", s.len());
}
```

```text
error[E0599]: no method named `len` found for struct `Senarai` in the current scope
 --> src\bin\e0599_newtype.rs:5:22
  |
1 | struct Senarai(Vec<String>);
  | -------------- method `len` not found for this struct
...
5 |     println!("{}", s.len());
  |                      ^^^ method not found in `Senarai`
  |
  = help: items from traits can only be used if the trait is implemented and in scope
  = note: the following trait defines an item `len`, perhaps you need to implement it:
          candidate #1: `ExactSizeIterator`
help: one of the expressions' fields has a method of the same name
  |
5 |     println!("{}", s.0.len());
  |                      ++
```

**Kenapa:** newtype ialah jenis **baru**; ia tidak mewarisi method `Vec`. Itulah kos ergonomik newtype.
**Betulkan:** dedahkan hanya method yang anda perlukan (`pub fn len(&self) -> usize { self.0.len() }`),
seperti dalam makmal. `impl Deref<Target = Vec<String>>` juga berfungsi, tetapi Rust API Guidelines
(C-DEREF) mengesyorkan `Deref` hanya untuk smart pointer: ia mendedahkan **semua** method `Vec`,
termasuk yang mungkin melanggar peraturan newtype anda.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …`impl Display for Vec<T>` (trait std, jenis std) | E0117 | Newtype `Senarai<T>` atau fungsi pembantu |
| …`impl Display for Vec<JenisSaya>` | Tetap E0117: `Vec` bukan jenis fundamental | Newtype |
| …`impl Display for Box<JenisSaya>` | Dibenarkan: `Box` fundamental | Biasanya lebih baik `impl Display for JenisSaya` sahaja |
| …lupa `use` extension trait | E0599 dengan cadangan import | `use crate::...::TeksExt;` atau modul `prelude` |
| …`impl<T: TraitSaya> Display for T` | E0210 | Balut `T` dalam jenis tempatan |
| …blanket impl dan impl khusus untuk jenis yang sama | E0119 | Satu impl sahaja, atau newtype |
| …`write!(f, "{}", self)` dalam `Display` newtype | Compile; **rekursi tanpa henti** semasa runtime (Semak Kefahaman soalan 4) | `self.0` |
| …`Deref` pada newtype supaya "dapat semua method" | Semua method jenis dalaman terdedah; peraturan newtype boleh dipintas | Dedahkan method yang perlu sahaja |
| …crate luar ada feature `serde` | Tiada masalah orphan: aktifkan feature itu | `features = ["serde"]` |

---

# 🏗️ Makmal: Pustaka Pembalut

> 🎯 **Objektif:** guna empat teknik bab ini dalam satu fail: **newtype** untuk trait luar pada jenis
> luar, **trait luar dengan jenis tempatan sebagai parameter** (RFC 2451), **extension trait** pada
> `str`, dan **extension trait + blanket impl** untuk semua iterator. Hanya `std`.

| Bahagian | Teknik | Kenapa dibenarkan |
|---|---|---|
| `Senarai<T>` + `Display` | Newtype | `Senarai` milik anda |
| `impl From<NoPekerja> for String` | Jenis tempatan sebagai parameter trait | `NoPekerja` tempatan, tiada parameter terdedah sebelumnya |
| `TeksExt for str` | Extension trait | Trait milik anda |
| `StatistikExt for I: Iterator<Item = u32>` | Extension trait + blanket impl | Trait milik anda |

**Kod permulaan.** Compile tanpa amaran; panic pada Tugasan 1 sehingga setiap `todo!()` diganti.

```rust
use std::fmt;

// ── 1. Newtype: trait luar (Display) untuk jenis luar (Vec) ─────────
/// Senarai yang dipapar dalam bahasa biasa: "Ali, Siti dan Amin".
pub struct Senarai<T>(pub Vec<T>);

impl<T: fmt::Display> fmt::Display for Senarai<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        // Tugasan 1: (tiada) / satu / "A, B dan C" — petunjuk: match self.0.as_slice()
        let _ = f;
        todo!()
    }
}

impl<T> From<Vec<T>> for Senarai<T> {
    fn from(v: Vec<T>) -> Self {
        Senarai(v)
    }
}

impl<T> Senarai<T> {
    /// Dedahkan hanya method yang perlu (bukan Deref ke Vec).
    pub fn len(&self) -> usize {
        self.0.len()
    }
}

// ── 2. Trait luar dengan jenis TEMPATAN sebagai parameter (RFC 2451) ─
pub struct NoPekerja(pub u32);

impl From<NoPekerja> for String {
    fn from(n: NoPekerja) -> String {
        // Tugasan 2: "PKJ-0042"
        let _ = n.0;
        todo!()
    }
}

// ── 3. Extension trait pada jenis luar (str) ───────────────────────
pub trait TeksExt {
    /// "lembaga kemajuan pertanian" → "LKP"
    fn huruf_awal(&self) -> String;
    /// "900115-10-1234" → Some("******-**-1234"); None kalau bukan 12 digit
    fn topeng_ic(&self) -> Option<String>;
}

impl TeksExt for str {
    fn huruf_awal(&self) -> String {
        // Tugasan 3a
        todo!()
    }

    fn topeng_ic(&self) -> Option<String> {
        // Tugasan 3b
        todo!()
    }
}

// ── 4. Extension trait + blanket impl untuk SEMUA iterator u32 ─────
pub trait StatistikExt: Iterator<Item = u32> + Sized {
    /// (min, max, purata); None kalau tiada nilai
    fn ringkasan(self) -> Option<(u32, u32, f64)> {
        // Tugasan 4: satu laluan; None kalau kosong
        todo!()
    }
}

impl<I: Iterator<Item = u32>> StatistikExt for I {}

fn main() {
    let pasukan: Senarai<&str> = vec!["Ali", "Siti", "Amin"].into();
    println!("Pasukan: {pasukan} ({} orang)", pasukan.len());
    println!("Seorang: {}", Senarai(vec!["Aminah"]));
    println!("Kosong: {}", Senarai::<&str>(vec![]));

    let kod: String = NoPekerja(42).into();
    println!("No pekerja: {kod}");

    println!("Singkatan: {}", "lembaga kemajuan pertanian".huruf_awal());
    println!("IC: {:?}", "900115-10-1234".topeng_ic());
    println!("IC salah: {:?}", "12345".topeng_ic());

    let markah: Vec<u32> = vec![78, 92, 45, 88, 61];
    match markah.iter().copied().ringkasan() {
        Some((min, max, purata)) => println!("Markah: min {min}, max {max}, purata {purata:.1}"),
        None => println!("Tiada markah"),
    }
    println!("Julat 1..=10: {:?}", (1..=10).ringkasan());
    println!("Kosong: {:?}", Vec::<u32>::new().into_iter().ringkasan());
}
```

**Tugasan:**

1. `Display for Senarai<T>`: `(tiada)` untuk kosong, nama sahaja untuk satu, `A, B dan C` untuk lebih.
   `match self.0.as_slice()` dengan corak `[]`, `[satu]`, `[awal @ .., akhir]`.
2. `From<NoPekerja> for String`: `format!("PKJ-{:04}", n.0)`.
3. `TeksExt`: (a) huruf pertama setiap perkataan, huruf besar; (b) topeng IC: hanya digit dikira,
   mesti 12 digit, papar `******-**-` diikuti 4 digit terakhir.
4. `StatistikExt::ringkasan`: satu laluan sahaja (`for x in self`), pulangkan `None` kalau kosong.

**Output yang dijangka:**

```text
Pasukan: Ali, Siti dan Amin (3 orang)
Seorang: Aminah
Kosong: (tiada)
No pekerja: PKJ-0042
Singkatan: LKP
IC: Some("******-**-1234")
IC salah: None
Markah: min 45, max 92, purata 72.8
Julat 1..=10: Some((1, 10, 5.5))
Kosong: None
```

<details>
<summary>💡 Petunjuk 1 — kenapa `.flat_map(char::to_uppercase)`?</summary>

`char::to_uppercase` memulangkan **iterator**, bukan satu `char`: sesetengah huruf menjadi lebih
daripada satu aksara bila dibesarkan (contohnya `ß` → `SS`). `flat_map` meratakan semuanya.
</details>

<details>
<summary>💡 Petunjuk 2 — kenapa `topeng_ic` tidak memotong `&self[..6]`?</summary>

Memotong `str` dengan indeks bait akan panic kalau indeks itu jatuh di tengah aksara berbilang bait
([String vs &str](strings.md)). Kumpul digit ke `Vec<char>` dahulu, kemudian ambil hirisan
daripada vektor itu.
</details>

<details>
<summary>✅ Penyelesaian — lima badan fungsi</summary>

```rust,ignore
fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
    match self.0.as_slice() {
        [] => write!(f, "(tiada)"),
        [satu] => write!(f, "{satu}"),
        [awal @ .., akhir] => {
            for (i, x) in awal.iter().enumerate() {
                if i > 0 {
                    write!(f, ", ")?;
                }
                write!(f, "{x}")?;
            }
            write!(f, " dan {akhir}")
        }
    }
}

fn from(n: NoPekerja) -> String {
    format!("PKJ-{:04}", n.0)
}

fn huruf_awal(&self) -> String {
    self.split_whitespace()
        .filter_map(|kata| kata.chars().next())
        .flat_map(char::to_uppercase)
        .collect()
}

fn topeng_ic(&self) -> Option<String> {
    let digit: Vec<char> = self.chars().filter(|c| c.is_ascii_digit()).collect();
    if digit.len() != 12 {
        return None;
    }
    let akhir: String = digit[8..].iter().collect();
    Some(format!("******-**-{akhir}"))
}

fn ringkasan(self) -> Option<(u32, u32, f64)> {
    let (mut bil, mut jumlah, mut min, mut max) = (0u32, 0u64, u32::MAX, 0u32);
    for x in self {
        bil += 1;
        jumlah += x as u64;
        min = min.min(x);
        max = max.max(x);
    }
    if bil == 0 {
        None
    } else {
        Some((min, max, jumlah as f64 / bil as f64))
    }
}
```

Ujian (letak di hujung fail, jalankan dengan `cargo test`):

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn senarai_bahasa_biasa() {
        assert_eq!(Senarai(vec!["A", "B", "C"]).to_string(), "A, B dan C");
        assert_eq!(Senarai(vec!["A", "B"]).to_string(), "A dan B");
        assert_eq!(Senarai::<i32>(vec![]).to_string(), "(tiada)");
    }

    #[test]
    fn ic_ditopeng() {
        assert_eq!("900115101234".topeng_ic().as_deref(), Some("******-**-1234"));
        assert_eq!("9001".topeng_ic(), None);
    }

    #[test]
    fn ringkasan_kosong() {
        assert_eq!(std::iter::empty::<u32>().ringkasan(), None);
    }
}
```

`cargo test` → `3 passed`.

**Kenapa begini:**

- `Senarai` mendedahkan `len()` sahaja, bukan `Deref`, jadi pengguna tidak boleh memanggil `push`
  dan memintas cara paparannya.
- `From<NoPekerja> for String` membolehkan `let kod: String = NoPekerja(42).into();` tanpa newtype
  untuk `String`, kerana jenis tempatan muncul sebagai parameter trait.
- Blanket impl `impl<I: Iterator<Item = u32>> StatistikExt for I {}` memberi `ringkasan()` kepada
  `Vec::iter().copied()`, julat `1..=10`, dan iterator lain tanpa menulis impl satu demi satu.
- `ringkasan` menggunakan `u64` untuk jumlah supaya tidak melimpah walaupun banyak nilai `u32`.
</details>

## 🏆 Cabaran

1. **Newtype untuk `IpAddr`** — serde sudah menyerialkan `IpAddr` sebagai teks `"192.168.1.1"`. Tulis
   newtype yang menopeng bahagian akhirnya, `"192.168.1.x"`, kemudian bandingkan dengan
   `#[serde(with = ...)]` (Bab 8).
2. **Sealed trait** — buat trait `DapatDisimpan` yang hanya boleh dilaksanakan untuk `i64`, `String`
   dan `bool` (Bab 9), dan buktikan crate lain tidak boleh menambahnya.
3. **`OptionExt`** — tambah `.atau_ralat(mesej)` pada `Option<T>` yang memulangkan
   `Result<T, String>`.
4. **Modul prelude** — pindahkan `TeksExt` dan `StatistikExt` ke `mod pustaka` dengan
   `pub mod prelude { pub use super::{TeksExt, StatistikExt}; }`, dan import dengan satu baris.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Orphan rule menghalang anda mengubah bentuk JSON bagi `IpAddr`: jenis itu milik `std`, `Serialize` milik serde, dan serde sudah menulis impl-nya. Newtype memberi anda bentuk kedua:

```rust
use serde::{Serialize, Serializer};
use std::net::IpAddr;

fn topeng(ip: &IpAddr) -> String {
    match ip {
        IpAddr::V4(v4) => {
            let [a, b, c, _] = v4.octets();
            format!("{a}.{b}.{c}.x")
        }
        IpAddr::V6(v6) => {
            let [a, b, c, ..] = v6.segments();
            format!("{a:x}:{b:x}:{c:x}::x")
        }
    }
}

struct IpTopeng(IpAddr);

impl Serialize for IpTopeng {
    fn serialize<S: Serializer>(&self, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&topeng(&self.0))
    }
}

mod ip_topeng {
    pub fn serialize<S: serde::Serializer>(ip: &std::net::IpAddr, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(&super::topeng(ip))
    }
}

#[derive(Serialize)]
struct Log {
    asal: IpAddr,
    #[serde(with = "ip_topeng")]
    satu: IpAddr,
    banyak: Vec<IpTopeng>,
}

fn main() {
    let ip: IpAddr = "203.0.113.7".parse().unwrap();
    let log = Log { asal: ip, satu: ip, banyak: vec![IpTopeng(ip), IpTopeng("2001:db8:1::7".parse().unwrap())] };
    assert_eq!(
        serde_json::to_string(&log).unwrap(),
        r#"{"asal":"203.0.113.7","satu":"203.0.113.x","banyak":["203.0.113.x","2001:db8:1::x"]}"#
    );
}
```

| | Newtype | `with` |
|---|---|---|
| Jenis medan | `IpTopeng`; perlu `.0` untuk method `IpAddr` | kekal `IpAddr` |
| `Vec`, `Option`, `HashMap` | berfungsi | tidak: fungsi itu hanya menerima `&IpAddr` (E0308) |
| Terlupa | compiler menolak `IpAddr` di tempat `IpTopeng` | senyap: IP penuh keluar |

Baris terakhir penting untuk data sensitif, jadi di sini kami memilih newtype. `with` sesuai untuk satu dua medan yang hanya perlu format lain.

</details>

<details><summary>Jawapan 2</summary>

**`simpanan/src/lib.rs`**

```rust,ignore
mod tertutup {
    pub trait Tertutup {}
    impl Tertutup for i64 {}
    impl Tertutup for String {}
    impl Tertutup for bool {}
}

/// Hanya `i64`, `String` dan `bool`.
///
/// ```compile_fail
/// struct Wang(i64);
/// impl simpanan::DapatDisimpan for Wang {
///     fn ke_teks(&self) -> String { self.0.to_string() }
/// }
/// ```
pub trait DapatDisimpan: tertutup::Tertutup {
    fn ke_teks(&self) -> String;
}

impl DapatDisimpan for i64 {
    fn ke_teks(&self) -> String { self.to_string() }
}
impl DapatDisimpan for String {
    fn ke_teks(&self) -> String { self.clone() }
}
impl DapatDisimpan for bool {
    fn ke_teks(&self) -> String { if *self { "1" } else { "0" }.to_string() }
}
```

Buktinya ialah blok `compile_fail` itu. `cargo test` menjalankan setiap contoh dalam `///` sebagai **crate lain**, dan ujian itu lulus hanya jika contoh itu gagal compile. Ujian dalam `mod tests` tidak membuktikan apa-apa, kerana ia berada dalam crate yang sama.

`compile_fail` lulus bagi **apa-apa** ralat, termasuk salah eja. Jadi uji ujian itu: buang `: tertutup::Tertutup`, dan ia mesti gagal.

Dari crate lain, kedua-dua jalan tertutup:

```text
error[E0277]: the trait bound `Wang: simpanan::tertutup::Tertutup` is not satisfied
error[E0603]: module `tertutup` is private
```

Yang pertama untuk `impl DapatDisimpan for Wang`. Yang kedua jika ia cuba `impl simpanan::tertutup::Tertutup for Wang` dahulu.

</details>

<details><summary>Jawapan 3</summary>

```rust
trait OptionExt<T> {
    fn atau_ralat(self, mesej: impl Into<String>) -> Result<T, String>;
}

impl<T> OptionExt<T> for Option<T> {
    fn atau_ralat(self, mesej: impl Into<String>) -> Result<T, String> {
        self.ok_or_else(|| mesej.into())
    }
}

fn umur(borang: &[(&str, &str)]) -> Result<u32, String> {
    let (_, teks) = borang.iter().find(|(k, _)| *k == "umur").atau_ralat("umur tiada")?;
    teks.parse().ok().atau_ralat(format!("umur tidak sah: {teks}"))
}

fn main() {
    assert_eq!(umur(&[("umur", "42")]), Ok(42));
    assert_eq!(umur(&[]), Err("umur tiada".to_string()));
    assert_eq!(umur(&[("umur", "dua")]), Err("umur tidak sah: dua".to_string()));
}
```

`ok_or_else` menukar `&str` kepada `String` hanya apabila nilainya `None`. Tetapi `format!(…)` di tempat panggilan tetap dijalankan setiap kali, termasuk apabila tiada ralat. Jika ia berada dalam gelung yang panas, guna `ok_or_else(|| format!(…))` terus.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
mod pustaka {
    pub mod prelude {
        pub use super::{StatistikExt, TeksExt};
    }

    // … TeksExt, StatistikExt dan impl-nya, tanpa perubahan …
}

use pustaka::prelude::*;
```

`main` dan ujian tidak berubah: `use super::*` dalam `mod tests` membawa masuk apa yang di-`use` oleh fail itu juga.

Buang baris `use` itu, dan setiap panggilan gagal dengan E0599: method extension trait hanya wujud apabila trait-nya dalam skop. Itulah tujuan prelude: satu baris bagi semua trait yang pengguna perlukan. Letakkan **trait** sahaja di dalamnya. Nama biasa seperti `Ralat` atau `Senarai` yang datang melalui `*` sukar dijejaki asalnya.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Dalam crate anda (`Pekerja` ialah struct anda), impl mana yang **ditolak**?

- A) `impl Display for Pekerja`
- B) `impl From<Pekerja> for String`
- C) `impl TraitSaya for Vec<String>`
- D) `impl Display for Vec<Pekerja>`

<details><summary>Jawapan</summary>

**D** (E0117). `Display` dan `Vec` milik `std`; `Pekerja` di dalam `Vec` tidak menjadikan `Vec`
tempatan, kerana `Vec` bukan jenis fundamental. A: jenis tempatan. B: jenis tempatan sebagai
parameter trait (RFC 2451). C: trait tempatan.
</details>

**2. Pilihan berganda.** Kenapa orphan rule wujud?

- A) Supaya kod lebih laju
- B) Supaya setiap pasangan (trait, jenis) ada paling banyak satu impl dalam seluruh program, dan
  menambah crate tidak boleh memecahkan kod sedia ada
- C) Supaya trait std tidak boleh digunakan oleh crate luar
- D) Kerana Rust tiada inheritance

<details><summary>Jawapan</summary>

**B.** Ia sebahagian daripada *coherence*. Ia tiada kaitan dengan kelajuan (A), dan trait std boleh
dilaksanakan untuk jenis anda sendiri (C).
</details>

**3. Ramal.** Fail `main.rs` memanggil `"abc".huruf_awal()`, dan `TeksExt` ditakrif dalam `mod alat`
yang sama crate, tetapi `main.rs` tiada `use`. Compile?

<details><summary>Jawapan</summary>

Tidak. E0599 (Ralat 3), dengan cadangan compiler `use crate::alat::TeksExt;`. Method trait hanya
kelihatan bila trait itu dalam skop.
</details>

**4. Cari bug.** Kod ini compile (hanya dengan amaran "field `0` is never read"). Apa yang berlaku
semasa ia dijalankan?

```rust,no_run,noplayground
use std::fmt;

struct Kod(u32);

impl fmt::Display for Kod {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "PKJ-{}", self) // ❌
    }
}

fn main() {
    println!("{}", Kod(7));
}
```

<details><summary>Jawapan (output sebenar)</summary>

`{}` pada `self` memanggil `Display` untuk `Kod` sekali lagi, tanpa henti:

```text
PKJ-PKJ-PKJ-PKJ-PKJ-PKJ-PKJ-PKJ-… (beribu kali)
thread 'main' (40904) has overflowed its stack
```

Amaran "field `0` is never read" ialah petunjuknya: medan yang sepatutnya dipaparkan tidak pernah
dibaca. Betulkan: `write!(f, "PKJ-{:04}", self.0)`.
</details>

**5. Terangkan.** Kenapa `impl<T: Ringkas> Display for T` ditolak walaupun `Ringkas` milik anda?

<details><summary>Jawapan</summary>

Kerana yang menentukan ialah **jenis** di sebelah kanan `for`, bukan sempadan trait. `T` boleh menjadi
mana-mana jenis, termasuk jenis crate lain yang sudah ada `Display`, atau yang kemudian melaksanakan
`Ringkas`. Compiler tidak dapat menjamin tiada pertindihan, jadi ia memberi E0210 (Ralat 4).
</details>

**6. Senario.** Pilih teknik untuk setiap keperluan: (a) serialkan `uuid::Uuid` dalam JSON;
(b) paparkan `Vec<Pekerja>` sebagai `Ali, Siti dan Amin`; (c) tambah `.ke_slug()` pada semua teks;
(d) hanya jenis yang anda pilih boleh melaksanakan trait `Pemacu` dalam library anda.

<details><summary>Jawapan</summary>

(a) Aktifkan feature `serde` dalam `uuid`. (b) Newtype `Senarai<Pekerja>` dengan `Display`.
(c) Extension trait pada `str`. (d) Sealed trait (Bab 9).
</details>

---

# 📌 Intipati

- Anda boleh `impl Trait for Jenis` hanya jika **trait atau jenis** itu ditakrif dalam
  crate anda (dengan beberapa kes khas untuk parameter generik — lihat Bab 2).
- Tujuannya *coherence*: setiap pasangan (trait, jenis) ada paling banyak satu impl di
  seluruh program, jadi menambah crate baru tidak boleh memecahkan kod anda.
- Jalan keluar: **newtype** (tiada kos saiz, tetapi kos ergonomik), **trait sendiri**,
  **extension trait** (perlu `use`), **jenis tempatan sebagai parameter trait** (RFC 2451), atau
  **feature** dalam crate luar.
- Parameter generik yang terdedah (`impl<T> Display for T`) ialah E0210, walaupun sempadannya trait anda.
- Blanket impl dan impl khusus untuk jenis yang sama bertindih (E0119); specialization
  masih unstable.
- Sealed trait menggunakan peraturan privasi modul untuk menghalang crate lain
  melaksanakan trait anda.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Trait System](trait_system.md) | Blanket impl, dyn compatibility, coherence dalam Di Bawah Tabir |
| [Advanced Traits](advanced_traits.md) | Operator overloading pada newtype anda |
| [Design Patterns › Newtype](design_patterns.md#bahagian-5-newtype-pattern-) | Newtype untuk keselamatan jenis (bukan hanya untuk orphan rule) |
| [Serde](serde.md) | Feature `serde` dalam crate luar sebagai penyelesaian orphan rule |
| [Closures & Iterators](closures_iterators.md) | Iterator yang dilanjutkan dengan blanket impl |
| [Idiomatic Rust](idiomatic_rust.md) | Konvensyen nama `XxxExt`, C-DEREF |

---

# 📋 Rujukan Pantas — Orphan Rule Cheat Sheet

## Formula Mudah

```
✔ BOLEH: impl LocalTrait               for ExternalType
✔ BOLEH: impl ExternalTrait            for LocalType
✔ BOLEH: impl ExternalTrait<LocalType> for ExternalType   (RFC 2451)
✘ TIDAK: impl ExternalTrait            for ExternalType   (E0117)
```

## Penyelesaian Mengikut Senario

```
SENARIO                              PENYELESAIAN
──────────────────────────────────────────────────────────────
Nak Display/Debug untuk external     Newtype Pattern
  type?
Nak Serialize/Deserialize untuk      Newtype atau #[serde(with)]
  external type?
Nak tambah methods baru ke           Extension Trait (Local Trait)
  external type?
Nak extend Iterator/Result/Option?   Extension Trait + Blanket Impl
Nak restrict siapa boleh implement?  Sealed Trait
Kongsi fungsi tanpa traits?          Helper functions
Library author nak sokong serde?     Cargo feature + cfg attribute
```

## Tiga Pendekatan Utama

```rust,ignore
// 1. NEWTYPE PATTERN
struct MyExt(ExternalType);
impl ExternalTrait for MyExt { ... }
// Pro: boleh implement external traits, TIADA kos runtime
// Con: kos ergonomik — wrap/unwrap, perlu expose methods
//      (guna #[repr(transparent)] jika perlu ABI sama untuk FFI/transmute)

// 2. LOCAL TRAIT (EXTENSION TRAIT)
trait MyTrait { fn tambah_method(&self); }
impl MyTrait for ExternalType { ... }
// Pro: ergonomic, tiada wrapping
// Con: caller perlu `use MyTrait`, tidak boleh implement external traits

// 3. HELPER FUNCTION
fn helper(x: &ExternalType) -> String { ... }
// Pro: paling mudah
// Con: tidak boleh chain method, kurang ergonomic
```

---

*Orphan Rule bukan musuh — ia adalah penjaga ekosistem Rust yang sihat.*
*Faham batasannya, dan anda akan menulis kod yang lebih baik.* 🦀
