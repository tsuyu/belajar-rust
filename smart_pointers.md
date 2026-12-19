# 🧠 Smart Pointers dalam Rust — Beginner to Advanced

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara `Box`, `Rc`, `Arc` dan `Weak` berdasarkan bilangan pemilik dan thread
> - putuskan kitaran `Rc` dengan `Weak` dan kesan kebocoran
> - faham `Cow`, `Deref` dan `Drop`
> - baca dan betulkan 5 ralat smart pointer yang paling biasa
>
> ➡️ **Seterusnya:** [Interior Mutability](interior_mutability.md) · 🔗 **Berkaitan:** [Interior Mutability](interior_mutability.md), [Rust Ownership Decision Tree](rust_ownership_tree.md)
<!-- meta:end -->

> Panduan lengkap Box, Rc, Arc, RefCell, Cell, Weak dan lebih lagi.
> Gaya Head First — visual, hands-on, ada Brain Teaser!

---

## Apa Itu Smart Pointer?

```
Pointer biasa (raw pointer):
  ┌─────┐          ┌──────────┐
  │ ptr │─────────▶│  data    │
  └─────┘          └──────────┘
  Tunjuk ke alamat. Tiada info lain. Boleh dangling!

Smart Pointer (contoh Box, Rc):
  ┌───────┐    ┌─────────────────────────────┐
  │  ptr  │───▶│ [kiraan rujukan, untuk Rc]  │
  └───────┘    │  data                       │
               └─────────────────────────────┘
  Ada ownership. Auto-cleanup! (Box hanya simpan pointer; Rc/Arc
  simpan kiraan rujukan dalam blok heap, bukan dalam pointer.)
```

Smart pointer adalah struct yang **berkelakuan seperti pointer** tapi ada keupayaan tambahan — seperti mengira rujukan, membolehkan mutability dalaman, atau memastikan thread-safety.

---

## Senarai Smart Pointers Rust

```
┌──────────────────┬────────────────────────────────────────────┐
│  Smart Pointer   │  Kegunaan Utama                            │
├──────────────────┼────────────────────────────────────────────┤
│  Box<T>          │  Heap allocation, recursive types          │
│  Rc<T>           │  Multiple owners, single-thread            │
│  Arc<T>          │  Multiple owners, multi-thread             │
│  Weak<T>         │  Non-owning reference (elak cycle)         │
│  Cow<T>          │  Clone-on-write (lazy clone)               │
└──────────────────┴────────────────────────────────────────────┘
```

> `Cell`, `RefCell`, `Mutex` dan `RwLock` bukan smart pointer (ia *bekas* untuk interior
> mutability; guard mereka — `Ref`, `RefMut`, `MutexGuard` — yang berkelakuan seperti
> pointer). Mereka dibincang dalam [Interior Mutability](interior_mutability.md).

---

## Peta Pembelajaran

```
Bab 1  → Box<T> — Heap Allocation
Bab 2  → Rc<T> — Reference Counting
Bab 3  → Arc<T> — Atomic Reference Counting
Bab 4–5 → RefCell & Cell (rujukan ke Interior Mutability)
Bab 6  → Weak<T> — Elak Reference Cycle
Bab 7  → Gabungan (ringkasan)
Bab 8  → Cow<T> — Clone on Write
Bab 9  → Custom Smart Pointer
🔬 Di Bawah Tabir · 🧪 Dari Salah ke Betul · ❓ Apa Jadi Kalau
🏗️     → Makmal: Graf Berarah
✅     → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: Box\<T\> — Heap Allocation 📦

## Apa Itu Box?

```
Tanpa Box (stack):              Dengan Box (heap):

  Stack                           Stack        Heap
  ┌─────────────┐                 ┌───────┐    ┌─────────────┐
  │  data: 42   │                 │  ptr  │───▶│  data: 42   │
  └─────────────┘                 └───────┘    └─────────────┘
  Data terus dalam stack          Box dalam stack, data dalam heap
  Saiz mesti tahu masa compile    Saiz Box tetap = 8 bytes (pointer, 64-bit, T bersaiz tetap)
```

```rust
fn main() {
    // Cara paling mudah — bungkus nilai dalam heap
    let b = Box::new(5);
    println!("b = {}", b);       // 5 — dereference automatik!
    println!("b = {}", *b);      // 5 — explicit dereference

    // Box<T> implement Deref — boleh guna macam T biasa
    let s = Box::new(String::from("hello"));
    println!("len = {}", s.len()); // guna method String terus!

    // Box di-drop bila keluar scope — data dalam heap dibersihkan
    {
        let _x = Box::new(vec![1, 2, 3]);
    } // _x di-drop di sini, heap memory dibebaskan

    // Memindah ownership keluar dari Box
    let boxed = Box::new(String::from("Rust"));
    let s: String = *boxed; // dereference dan move keluar
    println!("{}", s);      // "Rust"
}
```

---

## Bila Perlu Box?

### 1. Recursive Types (Paling Penting!)

```rust
// ❌ TIDAK COMPILE — saiz tak terhingga!
// enum List {
//     Cons(i32, List),   // List mengandungi List!
//     Nil,
// }

// ✔ OK — Box ada saiz tetap (pointer = 8 bytes)
#[derive(Debug)]
enum List {
    Cons(i32, Box<List>),
    Nil,
}

use List::{Cons, Nil};

fn main() {
    // Bina senarai: 1 → 2 → 3 → Nil
    let senarai = Cons(1,
        Box::new(Cons(2,
            Box::new(Cons(3,
                Box::new(Nil))))));

    println!("{:?}", senarai);
}
```

```
Memory layout:
  Stack          Heap
  ┌────────┐    ┌─────────────────┐
  │ Cons   │───▶│ 1 │ ptr ────────┼──▶ ┌─────────────────┐
  └────────┘    └─────────────────┘    │ 2 │ ptr ─────────┼──▶ ┌──────────┐
                                       └─────────────────┘    │ 3 │ Nil  │
                                                               └──────────┘
```

### 2. Trait Objects (Dynamic Dispatch)

```rust
trait Bunyi {
    fn bunyi(&self) -> &str;
}

struct Kucing;
struct Anjing;
struct Ikan;

impl Bunyi for Kucing { fn bunyi(&self) -> &str { "Meow" } }
impl Bunyi for Anjing { fn bunyi(&self) -> &str { "Woof" } }
impl Bunyi for Ikan   { fn bunyi(&self) -> &str { "..." } }

fn main() {
    // Box<dyn Trait> — simpan pelbagai type dalam satu Vec!
    let haiwan: Vec<Box<dyn Bunyi>> = vec![
        Box::new(Kucing),
        Box::new(Anjing),
        Box::new(Ikan),
        Box::new(Kucing),
    ];

    for h in &haiwan {
        println!("{}", h.bunyi()); // dynamic dispatch
    }

    // Tanpa Box, tidak boleh kerana saiz berbeza:
    // let v: Vec<dyn Bunyi> = vec![...]; // ← ERROR! saiz tidak tetap
}
```

### 3. Pindah Data Besar ke Heap

```rust
fn main() {
    // Data besar — elak copy di stack
    let data_besar = Box::new([0u8; 1_000_000]); // 1MB dalam heap
    // Passing ke fungsi — hanya pointer (8 bytes) yang dipindah!
    proses(data_besar);
}

fn proses(_data: Box<[u8; 1_000_000]>) {
    println!("Proses data...");
}
```

---

## 🧠 Brain Teaser #1

Kenapa kod ini perlu `Box`?

```rust
enum Pokok {
    Daun(i32),
    Nod(Box<Pokok>, i32, Box<Pokok>), // kiri, nilai, kanan
}
```

<details>
<summary>👀 Jawapan</summary>

Tanpa `Box`, `Pokok` akan mengandungi `Pokok` secara langsung dalam dirinya — ini bermakna saiznya tak terhingga (`sizeof(Pokok) = sizeof(Pokok) + ...`).

`Box<Pokok>` mempunyai saiz tetap (8 bait pada 64-bit — saiz pointer), tidak kira seberapa besar pokok yang ada dalam heap. (`Box<dyn Trait>` dan `Box<[T]>` pula 16 bait: fat pointer.)

```
Dengan Box:
  size_of::<Pokok>() = 24 bait (diukur)  ← tetap!
  (8 + 4 + 8 = 20, tetapi dibundarkan ke gandaan alignment 8 → 24)

Tanpa Box:
  sizeof(Pokok::Nod) = sizeof(Pokok) + 4 + sizeof(Pokok)
                     = ∞  ← GAGAL compile!
```
</details>

---

# BAB 2: Rc\<T\> — Reference Counting 🔢

## Apa Itu Rc?

```
Ownership biasa — SATU owner:
  let a = String::from("hello");
  let b = a;    // a tidak valid lagi!

Rc<T> — BANYAK owner, reference count:
  let a = Rc::new(String::from("hello"));
  let b = Rc::clone(&a);  // tambah count → 2
  let c = Rc::clone(&a);  // tambah count → 3

  ┌───┐    ┌─────────────────────────────┐
  │ a │───▶│  strong_count: 3            │
  └───┘    │  data: "hello"              │
  ┌───┐    │                             │
  │ b │───▶│                             │
  └───┘    └─────────────────────────────┘
  ┌───┐
  │ c │───▶ (sama allocation)
  └───┘

  drop(b) → count: 2
  drop(c) → count: 1
  drop(a) → count: 0 → data dibersihkan!
```

```rust
use std::rc::Rc;

fn main() {
    let a = Rc::new(String::from("hello"));
    println!("Count selepas buat a: {}", Rc::strong_count(&a)); // 1

    let b = Rc::clone(&a); // BUKAN deep clone! Hanya tambah count
    println!("Count selepas clone b: {}", Rc::strong_count(&a)); // 2

    {
        let c = Rc::clone(&a);
        println!("Count dalam scope: {}", Rc::strong_count(&a)); // 3
        // c di-drop di sini
    }

    println!("Count selepas c drop: {}", Rc::strong_count(&a)); // 2

    // a dan b kongsi DATA YANG SAMA — bukan copy!
    println!("a: {}", a); // "hello"
    println!("b: {}", b); // "hello"
    println!("Sama? {}", Rc::ptr_eq(&a, &b)); // true — sama pointer!

    // ⚠ Rc biasanya hanya beri &T! a.push_str(" world") → ERROR E0596
    // (Pengecualian: Rc::get_mut bila hanya ada satu Rc, dan Rc::make_mut
    //  yang clone data jika dikongsi. Untuk ubah data dikongsi: RefCell.)
}
```

---

## Rc dalam Struktur Data

```rust
use std::rc::Rc;

#[derive(Debug)]
struct Nod {
    nilai: i32,
    kiri:  Option<Rc<Nod>>,
    kanan: Option<Rc<Nod>>,
}

fn main() {
    // Buat nod yang dikongsi oleh beberapa pokok
    let dikongsi = Rc::new(Nod { nilai: 5, kiri: None, kanan: None });

    let pokok1 = Rc::new(Nod {
        nilai: 10,
        kiri:  Some(Rc::clone(&dikongsi)),
        kanan: None,
    });

    let pokok2 = Rc::new(Nod {
        nilai: 20,
        kiri:  Some(Rc::clone(&dikongsi)),
        kanan: None,
    });

    // `dikongsi` (nod nilai=5) ada dalam DUA pokok serentak!
    println!("Count dikongsi: {}", Rc::strong_count(&dikongsi)); // 3
    println!("Pokok1 kiri: {:?}", pokok1.kiri.as_ref().map(|n| n.nilai)); // Some(5)
    println!("Pokok2 kiri: {:?}", pokok2.kiri.as_ref().map(|n| n.nilai)); // Some(5)
}
```

---

## ⚠ Rc Tidak Thread-Safe!

```rust,ignore
use std::rc::Rc;

// ❌ TIDAK COMPILE — Rc tidak boleh hantar merentasi thread
// fn main() {
//     let a = Rc::new(5);
//     std::thread::spawn(move || {
//         println!("{}", a); // ERROR: Rc cannot be sent between threads
//     });
// }

// ✔ Guna Arc untuk multi-thread (lihat Bab 3)
```

---

# BAB 3: Arc\<T\> — Atomic Reference Counting ⚛️

## Arc = Rc + Thread Safe

```
Rc<T>  → Reference count pakai operasi biasa → cepat, single-thread sahaja
Arc<T> → Reference count pakai atomic ops    → sedikit lambat, multi-thread OK
         (tetapi Arc<T> hanya Send/Sync bila T: Send + Sync — jadi
          Arc<RefCell<T>> tetap tidak boleh merentas thread)

Guna Arc bila:
  ✔ Data dikongsi antara threads
  ✔ Guna dengan tokio::spawn, std::thread::spawn
  ✔ Async programming

Guna Rc bila:
  ✔ Single-thread (GUI, game loop, parser)
  ✔ Nak lebih laju (tiada atomic overhead)
```

```rust
use std::sync::Arc;
use std::thread;

fn main() {
    let data = Arc::new(vec![1, 2, 3, 4, 5]);
    let mut handles = vec![];

    for i in 0..3 {
        let data_clone = Arc::clone(&data); // tambah count, hantar ke thread
        let handle = thread::spawn(move || {
            println!("Thread {}: {:?}", i, data_clone);
            println!("Thread {} count: {}", i, Arc::strong_count(&data_clone));
        });
        handles.push(handle);
    }

    for h in handles { h.join().unwrap(); }

    println!("Main count: {}", Arc::strong_count(&data)); // 1 (semua thread habis)
    println!("Data: {:?}", data);
}
```

---

## Arc dengan Mutex untuk Mutable Shared State

> Butiran `Mutex` (deadlock, poisoning, bila guna `RwLock`):
> [Interior Mutability › Mutex](interior_mutability.md#bab-5-mutext--thread-safe-mutability-).

```rust
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    // Arc<Mutex<T>> — pattern standard untuk shared mutable state
    let kaunter = Arc::new(Mutex::new(0u32));
    let mut handles = vec![];

    for _ in 0..10 {
        let k = Arc::clone(&kaunter);
        handles.push(thread::spawn(move || {
            let mut guard = k.lock().unwrap(); // ambil lock
            *guard += 1;
        })); // guard di-drop → lock dilepas
    }

    for h in handles { h.join().unwrap(); }

    println!("Kaunter: {}", *kaunter.lock().unwrap()); // 10
}
```

---

## 🧠 Brain Teaser #2

Bila nak guna `Rc<T>` dan bila `Arc<T>`?

```rust
// Senario A: Parser HTML dalam satu thread
// Senario B: Download manager dengan thread pool
// Senario C: Game loop dengan shared game state, single-thread
// Senario D: Web server yang handle banyak request serentak
```

<details>
<summary>👀 Jawapan</summary>

```
A. Parser HTML → Rc<T>
   Satu thread, tiada perlu atomic ops

B. Download manager → Arc<T>
   Thread pool = banyak thread kongsi data

C. Game loop single-thread → Rc<T>
   Single-thread, lebih laju, tiada overhead atomic

D. Web server → Arc<T>
   Banyak request = banyak thread/task serentak
```

**Peraturan mudah:**
- `std::thread::spawn` atau `tokio::spawn` terlibat? → `Arc<T>`
- Semua dalam satu thread? → `Rc<T>` (lebih laju)

Compiler akan beritahu kalau salah! Rc tidak implement `Send` + `Sync`.
</details>

---

# BAB 4–5: RefCell & Cell → Interior Mutability 🔄

`Rc` dan `Arc` hanya beri `&T`. Untuk **mengubah** data yang dikongsi, letak bekas interior
mutability di dalamnya. Diterangkan sekali sahaja dalam [Interior Mutability](interior_mutability.md):

| Perlu | Bekas | Di mana |
|---|---|---|
| Nilai kecil, satu thread (`get` perlukan `Copy`; `set`/`replace`/`take` untuk semua T) | `Cell<T>` | [Bab 1](interior_mutability.md#bab-1-cellt--paling-ringan-) |
| Pinjam `&`/`&mut` dengan semakan runtime, satu thread | `RefCell<T>` | [Bab 2–3](interior_mutability.md#bab-2-refcellt--runtime-borrow-check-) |
| Banyak pemilik + ubah, satu thread | `Rc<RefCell<T>>` | [Bab 4](interior_mutability.md#bab-4-rcrefcellt--shared-mutable-data-) |
| Banyak pemilik + ubah, banyak thread | `Arc<Mutex<T>>` / `Arc<RwLock<T>>` | [Bab 5–6](interior_mutability.md#bab-5-mutext--thread-safe-mutability-) |

Mesej panic sebenar bila peraturan `RefCell` dilanggar: [Ralat 4](#ralat-4-panic-runtime--refcell-sudah-dipinjam).

---

# BAB 6: Weak\<T\> — Elak Reference Cycle 🔗

## Masalah: Reference Cycle dengan Rc

```
Reference Cycle — memory leak!

  ┌──────────────────┐     ┌──────────────────┐
  │  Rc A            │────▶│  Rc B            │
  │  count = 1       │     │  count = 1       │
  │  data: ...       │     │  data: ...       │
  │  next → B ───────┼────▶│  next → A ───────┼──┐
  └──────────────────┘     └──────────────────┘  │
         ▲                                        │
         └────────────────────────────────────────┘

  Drop A: count A: 1→0? Tidak! B masih pegang Rc ke A
  Drop B: count B: 1→0? Tidak! A masih pegang Rc ke B
  MEMORY LEAK! Kedua-dua tidak pernah di-drop.
```

```rust
use std::rc::{Rc, Weak};
use std::cell::RefCell;

#[derive(Debug)]
struct Nod {
    nilai:  i32,
    parent: RefCell<Weak<Nod>>,  // Weak — tidak tambah count!
    anak:   RefCell<Vec<Rc<Nod>>>,
}

impl Nod {
    fn baru(nilai: i32) -> Rc<Self> {
        Rc::new(Nod {
            nilai,
            parent: RefCell::new(Weak::new()),
            anak:   RefCell::new(vec![]),
        })
    }
}

fn main() {
    let ibu = Nod::baru(10);
    let anak = Nod::baru(20);

    // Sambung anak ke ibu
    *anak.parent.borrow_mut() = Rc::downgrade(&ibu); // Weak! (tulis terus ke dalam RefCell)
    ibu.anak.borrow_mut().push(Rc::clone(&anak));

    println!("Ibu strong count: {}", Rc::strong_count(&ibu)); // 1
    println!("Anak strong count: {}", Rc::strong_count(&anak)); // 2

    // Weak — perlu upgrade untuk guna
    if let Some(p) = anak.parent.borrow().upgrade() {
        println!("Parent nilai: {}", p.nilai); // 10
    }

    drop(ibu);
    // Selepas drop ibu, Weak ke ibu jadi None
    println!("Parent masih ada? {}",
        anak.parent.borrow().upgrade().is_some()); // false!
}
```

---

## Strong vs Weak Count

```rust
use std::rc::{Rc, Weak};

fn main() {
    let strong = Rc::new("data penting");

    let weak1: Weak<&str> = Rc::downgrade(&strong); // tidak tambah strong count
    let weak2: Weak<&str> = Rc::downgrade(&strong);

    println!("Strong: {}", Rc::strong_count(&strong)); // 1
    println!("Weak:   {}", Rc::weak_count(&strong));   // 2

    // Upgrade weak → Option<Rc<T>>
    println!("weak1 valid: {}", weak1.upgrade().is_some()); // true

    drop(strong); // strong count → 0: nilai di-drop (blok heap kekal
                  // sehingga weak count juga 0)

    // Selepas strong drop, weak tidak valid lagi
    println!("weak1 valid: {}", weak1.upgrade().is_some()); // false!
    println!("weak2 valid: {}", weak2.upgrade().is_some()); // false!
}
```

---

## 🧠 Brain Teaser #3

Apakah masalah kod ini dan bagaimana perbaiki?

```rust
use std::rc::Rc;
use std::cell::RefCell;

struct Nod {
    nilai: i32,
    seterusnya: Option<Rc<RefCell<Nod>>>,
}

fn main() {
    let a = Rc::new(RefCell::new(Nod { nilai: 1, seterusnya: None }));
    let b = Rc::new(RefCell::new(Nod { nilai: 2, seterusnya: None }));

    // Buat cycle!
    a.borrow_mut().seterusnya = Some(Rc::clone(&b));
    b.borrow_mut().seterusnya = Some(Rc::clone(&a)); // ← masalah!
}
```

<details>
<summary>👀 Jawapan</summary>

**Masalah:** Reference cycle! `a` → `b` → `a` → ... Bila `a` dan `b` drop, strong count tidak pernah jadi 0 → **memory leak**.

**Penyelesaian:** Guna `Weak<T>` untuk pointer yang "kembali":

```rust
use std::rc::{Rc, Weak};
use std::cell::RefCell;

struct Nod {
    nilai: i32,
    seterusnya: Option<Weak<RefCell<Nod>>>, // Weak, bukan Rc!
}

fn main() {
    let a = Rc::new(RefCell::new(Nod { nilai: 1, seterusnya: None }));
    let b = Rc::new(RefCell::new(Nod { nilai: 2, seterusnya: None }));

    a.borrow_mut().seterusnya = Some(Rc::downgrade(&b));
    b.borrow_mut().seterusnya = Some(Rc::downgrade(&a)); // Weak!

    // Tiada cycle! Drop berfungsi dengan betul.
    // (Di sini kedua-dua pautan Weak kerana kedua-dua nod sudah dimiliki
    //  oleh pembolehubah a dan b. Dalam struktur sebenar seperti senarai
    //  berganda atau pokok, pautan "ke depan/ke anak" ialah Rc dan hanya
    //  pautan "ke belakang/ke induk" ialah Weak — lihat Makmal.)
    println!("a count: {}", Rc::strong_count(&a)); // 1
    println!("b count: {}", Rc::strong_count(&b)); // 1
}
```
</details>

---

# BAB 7: Gabungan — Ringkasan 💪

| Kombinasi | Maksud | Butiran |
|---|---|---|
| `Rc<RefCell<T>>` | Kongsi + ubah, satu thread | [Interior Mutability › Bab 4](interior_mutability.md#bab-4-rcrefcellt--shared-mutable-data-) |
| `Arc<Mutex<T>>` | Kongsi + ubah, banyak thread | [Interior Mutability › Bab 5](interior_mutability.md#bab-5-mutext--thread-safe-mutability-) |
| `Arc<RwLock<T>>` | Banyak pembaca / satu penulis | [Interior Mutability › Bab 6](interior_mutability.md#bab-6-rwlockt--readerswriter-lock-) |
| `Rc<T>` + `Weak<T>` | Pokok/graf tanpa kitaran | [Bab 6](#bab-6-weakt--elak-reference-cycle-), [Makmal](#-makmal-graf-berarah-dengan-rc-dan-weak) |

---

# BAB 8: Cow\<T\> — Clone on Write 🐄

## Apa Itu Cow?

```
Cow = Clone on Write

  Masalah: Fungsi terima &str, mungkin perlu modify, mungkin tidak.
  Kalau modify → perlu allocate String baru (kos tinggi!)
  Kalau tidak modify → buang-buang clone String

  Cow<str> = lazily clone sahaja bila perlu!

  Cow::Borrowed(&str)  → guna reference, tiada allocation
  Cow::Owned(String)   → guna owned String, ada allocation
```

```rust
use std::borrow::Cow;

fn elak_pemindahan_huruf(s: &str) -> Cow<'_, str> {
    if s.chars().any(|c| !c.is_alphanumeric() && c != ' ') {
        // Perlu ubah — kena clone
        let bersih: String = s.chars()
            .filter(|c| c.is_alphanumeric() || *c == ' ')
            .collect();
        Cow::Owned(bersih) // allocation berlaku di sini
    } else {
        // Tiada perlu ubah — guna reference terus!
        Cow::Borrowed(s)   // tiada allocation!
    }
}

fn main() {
    let biasa  = "hello world";
    let kotor  = "hello, world! (rust)";

    let r1 = elak_pemindahan_huruf(biasa);
    let r2 = elak_pemindahan_huruf(kotor);

    println!("{}", r1); // "hello world"  — Borrowed (no alloc)
    println!("{}", r2); // "hello world rust" — Owned (alloc sekali sahaja)

    // Semak jenis
    println!("r1 owned? {}", matches!(r1, Cow::Owned(_)));    // false
    println!("r2 owned? {}", matches!(r2, Cow::Owned(_)));    // true

    // Cow dalam function signature — terima &str atau String
    fn papar(s: Cow<str>) {
        println!("Papar: {}", s);
    }

    papar(Cow::Borrowed("dari &str"));           // tiada clone
    papar(Cow::Owned(String::from("dari String"))); // owned
    papar("literal".into());                     // auto-convert
}
```

---

## Cow dalam Struct

```rust
use std::borrow::Cow;

// Struct yang efisien — data boleh borrowed atau owned
#[derive(Debug)]
struct Konfigurasi<'a> {
    nama:    Cow<'a, str>,
    versi:   Cow<'a, str>,
    port:    u16,
}

impl<'a> Konfigurasi<'a> {
    fn dari_env() -> Self {
        Konfigurasi {
            nama:  Cow::Borrowed("MyApp"),   // string literal — no alloc!
            versi: Cow::Borrowed("1.0.0"),   // string literal — no alloc!
            port:  8080,
        }
    }

    fn dengan_nama_custom(nama: String) -> Self {
        Konfigurasi {
            nama:  Cow::Owned(nama),         // owned String
            versi: Cow::Borrowed("1.0.0"),
            port:  8080,
        }
    }
}

fn main() {
    let cfg1 = Konfigurasi::dari_env();
    let cfg2 = Konfigurasi::dengan_nama_custom("CustomApp".to_string());

    println!("{:?}", cfg1);
    println!("{:?}", cfg2);
}
```

---

## 🧠 Brain Teaser #4

Bila nak guna `Cow<str>` berbanding `String` atau `&str`?

<details>
<summary>👀 Jawapan</summary>

```
&str          → Bila sentiasa borrowed, tiada perlu own
String        → Bila sentiasa owned, atau perlu modify
Cow<str>      → Bila KADANG-KADANG perlu modify, kadang tidak

Contoh penggunaan Cow yang baik:

1. Fungsi sanitize/escape:
   → Input mungkin OK (return &str terus)
   → Input mungkin ada karakter khas (return String baru)

2. Config yang biasanya static tapi kadang dynamic:
   → Default value: Cow::Borrowed("default")
   → Custom value:  Cow::Owned(nilai_dari_env)

3. Serialization/Deserialization:
   → serde boleh deserialize Cow<str> sebagai Borrowed (tiada alokasi),
     tetapi hanya dengan atribut #[serde(borrow)] pada field itu;
     tanpanya Cow sentiasa jadi Owned

Peraturan mudah:
  "Aku perlu return string, tapi tak tahu sama ada
   perlu allocate atau tidak" → Cow<str>
```
</details>

---

# BAB 9: Custom Smart Pointer 🔨

## Implement Deref

```rust
use std::ops::Deref;

struct KotakKu<T>(T);

impl<T> KotakKu<T> {
    fn baru(x: T) -> Self {
        KotakKu(x)
    }
}

impl<T> Deref for KotakKu<T> {
    type Target = T;

    fn deref(&self) -> &T {
        &self.0 // return reference ke data dalam
    }
}

fn main() {
    let k = KotakKu::baru(5);

    // Boleh dereference macam pointer biasa
    println!("{}", *k);  // 5

    // Deref coercion — &KotakKu<String> → &String → &str
    let s = KotakKu::baru(String::from("hello"));
    println!("Len: {}", s.len()); // method String boleh guna terus!

    // Fungsi yang terima &str boleh terima &KotakKu<String>
    fn cetak_str(s: &str) { println!("{}", s); }
    cetak_str(&s); // deref coercion berlaku: &KotakKu<String> → &str
}
```

---

## Implement Drop

```rust
struct ResourcePenting {
    nama: String,
}

impl ResourcePenting {
    fn baru(nama: &str) -> Self {
        println!("  [+] Buat resource: {}", nama);
        ResourcePenting { nama: nama.to_string() }
    }
}

impl Drop for ResourcePenting {
    fn drop(&mut self) {
        // Dipanggil auto bila keluar scope
        println!("  [-] Bebaskan resource: {}", self.nama);
        // Tutup fail, lepas lock, cleanup, dll.
    }
}

fn main() {
    println!("Mula");
    let r1 = ResourcePenting::baru("Database Connection");
    {
        let r2 = ResourcePenting::baru("File Handle");
        let r3 = ResourcePenting::baru("Network Socket");
        println!("Dalam scope dalam");
    } // r3 drop dulu (LIFO!), kemudian r2
    println!("Keluar scope dalam");

    // drop(r1) awal — boleh drop manual
    drop(r1);
    println!("Selepas drop manual r1");
    println!("Tamat");
}
```

**Output:**
```
Mula
  [+] Buat resource: Database Connection
  [+] Buat resource: File Handle
  [+] Buat resource: Network Socket
Dalam scope dalam
  [-] Bebaskan resource: Network Socket  ← LIFO
  [-] Bebaskan resource: File Handle
Keluar scope dalam
  [-] Bebaskan resource: Database Connection ← drop manual
Selepas drop manual r1
Tamat
```

---

## RAII Guard Ringkas — Scoped Timer

> Ini bukan smart pointer (tiada `Deref`), tetapi *guard* RAII: `Drop` yang melakukan kerja
> bila skop tamat. Corak yang sama digunakan oleh `MutexGuard`.

```rust
use std::time::Instant;

struct ScopedTimer {
    label: String,
    mula:  Instant,
}

impl ScopedTimer {
    fn baru(label: &str) -> Self {
        println!("⏱  [{}] mula", label);
        ScopedTimer {
            label: label.to_string(),
            mula:  Instant::now(),
        }
    }
}

impl Drop for ScopedTimer {
    fn drop(&mut self) {
        println!("⏱  [{}] tamat: {}μs",
            self.label,
            self.mula.elapsed().as_micros());
    }
}

fn operasi_mahal() {
    let _timer = ScopedTimer::baru("operasi_mahal");
    // Simulate kerja
    std::thread::sleep(std::time::Duration::from_millis(10));
    // _timer auto-drop bila fungsi tamat → cetak masa
}

fn main() {
    operasi_mahal();
    {
        let _t = ScopedTimer::baru("scope kecil");
        let _x: Vec<i32> = (0..1000).collect();
    }
}
```

---

# 🔬 Di Bawah Tabir: Saiz dan Susun Atur

Diukur dengan `std::mem::size_of` (sistem 64-bit, rustc 1.100.1):

| Jenis | Saiz pointer | Kenapa |
|---|---|---|
| `Box<u64>` | 8 | Satu pointer ke heap |
| `Box<dyn Display>` | 16 | Fat pointer: data + vtable |
| `Box<[u8]>` | 16 | Fat pointer: data + panjang |
| `Rc<u64>`, `Arc<u64>` | 8 | Satu pointer ke blok heap yang menyimpan **kiraan strong + kiraan weak + nilai** |
| `Option<Rc<u64>>` | 8 | Pointer tidak pernah null, jadi `None` percuma |

Apa yang berlaku semasa runtime:

| Operasi | Kos |
|---|---|
| `Box::new(x)` | Satu alokasi; `drop` membebaskannya |
| `Rc::clone(&rc)` | Naikkan kiraan strong (operasi biasa) |
| `Arc::clone(&arc)` | Naikkan kiraan strong secara **atomik** (lebih mahal sedikit; selamat antara thread) |
| Kiraan strong jadi 0 | Nilai di-drop. Blok heap dibebaskan bila kiraan weak juga 0 |
| `Weak::upgrade()` | Semak kiraan strong > 0; pulangkan `Option<Rc<T>>` |

`Rc`/`Arc` **tidak** mengesan kitaran. Dua `Rc` yang saling menunjuk tidak pernah sampai
kiraan 0 — memori bocor dan `Drop` tidak pernah berjalan (lihat soalan 5). Itu sebab `Weak`
wujud.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Smart Pointer Biasa

Output di bawah ialah output sebenar (rustc 1.100.1, edition 2024; pada Windows laluan
dipapar `src\main.rs`; laluan ke sumber `std` dipendekkan).

## Ralat 1: E0072 — jenis rekursif tanpa indirection

```rust,compile_fail,E0072
enum Kategori {
    Daun(String),
    Cabang(String, Kategori),
}

fn main() {
    let _k = Kategori::Daun(String::from("Beras"));
}
```

```text
error[E0072]: recursive type `Kategori` has infinite size
 --> src/main.rs:1:1
  |
1 | enum Kategori {
  | ^^^^^^^^^^^^^
2 |     Daun(String),
3 |     Cabang(String, Kategori),
  |                    -------- recursive without indirection
  |
help: insert some indirection (e.g., a `Box`, `Rc`, or `&`) to break the cycle
  |
3 |     Cabang(String, Box<Kategori>),
  |                    ++++        +
```

Compiler perlu tahu saiz setiap jenis. `Kategori` yang mengandungi `Kategori` akan bersaiz
tak terhingga. `Box` saiznya tetap (8 bait), jadi ia memutuskan rekursi:

```rust
enum Kategori {
    Daun(String),
    Cabang(String, Box<Kategori>),
}

fn main() {
    let k = Kategori::Cabang("Makanan".into(), Box::new(Kategori::Daun("Beras".into())));
    if let Kategori::Cabang(nama, anak) = &k {
        if let Kategori::Daun(d) = anak.as_ref() {
            println!("{nama} > {d}"); // Makanan > Beras
        }
    }
}
```

## Ralat 2: E0596 — cuba ubah data dalam `Rc`

```rust,compile_fail,E0596
use std::rc::Rc;

fn main() {
    let troli = Rc::new(vec![String::from("beras")]);
    let troli2 = Rc::clone(&troli);
    troli2.push(String::from("gula"));
    println!("{:?}", troli);
}
```

```text
error[E0596]: cannot borrow data in an `Rc` as mutable
 --> src/main.rs:6:5
  |
6 |     troli2.push(String::from("gula"));
  |     ^^^^^^ cannot borrow as mutable
  |
  = help: trait `DerefMut` is required to modify through a dereference, but it is not implemented for `Rc<Vec<String>>`
```

`Rc` = banyak pemilik, jadi tiada siapa boleh dapat `&mut` (itu akan melanggar
"aliasing XOR mutation"). Untuk berkongsi **dan** mengubah dalam satu thread, letak
`RefCell` di dalam: `Rc<RefCell<Vec<String>>>`. Butiran:
[Interior Mutability › Rc\<RefCell\<T\>\>](interior_mutability.md#bab-4-rcrefcellt--shared-mutable-data-).

## Ralat 3: E0277 — `Rc` dihantar ke thread lain

```rust,compile_fail,E0277
use std::rc::Rc;
use std::thread;

fn main() {
    let harga = Rc::new(vec![1290, 650]);
    let salinan = Rc::clone(&harga);
    let h = thread::spawn(move || {
        println!("{:?}", salinan);
    });
    h.join().unwrap();
}
```

```text
error[E0277]: `Rc<Vec<i32>>` cannot be sent between threads safely
   --> src/main.rs:7:27
    |
  7 |       let h = thread::spawn(move || {
    |               ------------- ^------
    |               |             |
    |  _____________|_____________within this `{closure@src/main.rs:7:27: 7:34}`
    | |             |
    | |             required by a bound introduced by this call
  8 | |         println!("{:?}", salinan);
  9 | |     });
    | |_____^ `Rc<Vec<i32>>` cannot be sent between threads safely
    |
    = help: within `{closure@src/main.rs:7:27: 7:34}`, the trait `Send` is not implemented for `Rc<Vec<i32>>`
note: required because `salinan` is used within this closure
   --> src/main.rs:8:26
    |
  8 |         println!("{:?}", salinan);
    |                          ^^^^^^^
note: required by a bound in `spawn`
   --> …/std/src/thread/functions.rs:128:8
    |
125 | pub fn spawn<F, T>(f: F) -> JoinHandle<T>
...
128 |     F: Send + 'static,
    |        ^^^^ required by this bound in `spawn`
```

Kiraan rujukan `Rc` bukan atomik: dua thread yang menaikkannya serentak boleh merosakkan
kiraan. Compiler menghalangnya melalui `Send`. Gantikan `Rc` dengan `Arc`:

```rust
use std::sync::Arc;
use std::thread;

fn main() {
    let harga = Arc::new(vec![1290, 650]);
    let salinan = Arc::clone(&harga);
    let h = thread::spawn(move || {
        println!("{:?}", salinan); // [1290, 650]
    });
    h.join().unwrap();
}
```

## Ralat 4: panic runtime — `RefCell` sudah dipinjam

Kod ini **compile**, kerana `RefCell` memindahkan semakan pinjaman ke runtime:

```rust
use std::cell::RefCell;

fn main() {
    let troli = RefCell::new(vec![String::from("beras")]);
    let baca = troli.borrow();
    troli.borrow_mut().push(String::from("gula"));
    println!("{:?}", baca);
}
```

```text
thread 'main' (…) panicked at src/main.rs:6:11:
RefCell already borrowed
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

(Nombor dalam kurungan ialah ID thread, dan berbeza setiap larian.) `baca` masih hidup
semasa `borrow_mut()`. Inilah harga `RefCell`: peraturan pinjaman yang sama, tetapi
dilanggar = **panic**, bukan ralat compile. Tamatkan pinjaman lebih awal, atau guna
`try_borrow_mut()` yang memulangkan `Result`.

## Ralat 5: E0040 — memanggil `.drop()` secara terus

```rust,compile_fail,E0040
struct Sambungan;

impl Drop for Sambungan {
    fn drop(&mut self) {
        println!("Sambungan ditutup");
    }
}

fn main() {
    let s = Sambungan;
    s.drop();
}
```

```text
error[E0040]: explicit use of destructor method
  --> src/main.rs:11:7
   |
11 |     s.drop();
   |       ^^^^ explicit destructor calls not allowed
   |
help: consider using `drop` function
   |
11 -     s.drop();
11 +     drop(s);
   |
```

`Drop::drop` dipanggil oleh compiler sahaja (sekali). Untuk drop awal, guna fungsi
`std::mem::drop(s)` — ia mengambil ownership, jadi `s` tidak boleh digunakan lagi.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …guna `Rc<RefCell<T>>` di mana-mana "supaya senang" | Semakan pinjaman di runtime (panic), kod sukar diikuti | Reka ownership yang jelas; guna kombinasi ini hanya bila benar-benar ada banyak pemilik |
| …guna `Arc` dalam program satu thread | Kos atomik tanpa faedah | `Rc` |
| …buat dua `Rc` yang saling menunjuk | Kebocoran memori; `Drop` tidak berjalan | Satu arah `Weak` (contoh anak → induk) |
| …`Box` setiap nilai kecil | Alokasi heap tanpa sebab | Simpan terus di stack; `Box` untuk jenis rekursif, `dyn Trait`, atau data sangat besar |
| …panggil `Weak::upgrade().unwrap()` | Panic jika nilai sudah di-drop | `if let Some(rc) = weak.upgrade()` |

---

# 🏗️ Makmal: Graf Berarah dengan `Rc` dan `Weak`

> 🎯 **Objektif:** bina graf di mana `Graf` memiliki nod (`Rc`), tepi menunjuk ke nod
> lain tanpa memiliki (`Weak`), dan tepi boleh ditambah melalui `&self` (`RefCell`).

**Kod permulaan.** Ia compile, tetapi akan *panic* sehingga tiga `todo!()` diganti.

```rust
use std::rc::{Rc, Weak};
use std::cell::RefCell;
use std::collections::HashMap;
use std::fmt;

// ─── Node Graf ────────────────────────────────────────────────

#[derive(Debug)]
struct Nod {
    id:      u32,
    label:   String,
    tepi:    RefCell<Vec<Tepi>>,  // boleh tambah tepi tanpa &mut
}

#[derive(Debug, Clone)]
struct Tepi {
    ke:     Weak<Nod>,   // Weak — elak cycle!
    berat:  f64,
}

impl Nod {
    fn baru(id: u32, label: &str) -> Rc<Self> {
        Rc::new(Nod {
            id,
            label:  label.to_string(),
            tepi:   RefCell::new(vec![]),
        })
    }

    fn sambung(&self, ke: &Rc<Nod>, berat: f64) {
        todo!("Tugasan 1")
    }

    fn jiran(&self) -> Vec<(String, f64)> {
        todo!("Tugasan 2")
    }
}

// ─── Graf ─────────────────────────────────────────────────────

struct Graf {
    nod: HashMap<u32, Rc<Nod>>,
    id_seterusnya: u32,
}

impl Graf {
    fn baru() -> Self {
        Graf { nod: HashMap::new(), id_seterusnya: 1 }
    }

    fn tambah_nod(&mut self, label: &str) -> u32 {
        let id = self.id_seterusnya;
        self.id_seterusnya += 1;
        self.nod.insert(id, Nod::baru(id, label));
        println!("  + Nod [{}] '{}'", id, label);
        id
    }

    fn sambung(&self, dari_id: u32, ke_id: u32, berat: f64) {
        if let (Some(dari), Some(ke)) = (self.nod.get(&dari_id), self.nod.get(&ke_id)) {
            dari.sambung(ke, berat);
            println!("  → Tepi [{}]──{:.1}──▶[{}]",
                dari.label, berat, ke.label);
        }
    }

    fn cari_nod(&self, id: u32) -> Option<&Rc<Nod>> {
        self.nod.get(&id)
    }

    // BFS — cari laluan terpendek (bilangan tepi)
    fn bfs(&self, mula_id: u32, tamat_id: u32) -> Option<Vec<String>> {
        todo!("Tugasan 3")
    }

    fn papar(&self) {
        println!("\n{}", "─".repeat(40));
        println!("Graf ({} nod):", self.nod.len());
        let mut ids: Vec<u32> = self.nod.keys().copied().collect();
        ids.sort();
        for id in ids {
            if let Some(nod) = self.nod.get(&id) {
                let jiran = nod.jiran();
                if jiran.is_empty() {
                    println!("  [{}] {} → (tiada tepi keluar)", id, nod.label);
                } else {
                    print!("  [{}] {} → ", id, nod.label);
                    for (label, berat) in &jiran {
                        print!("{}({:.1}) ", label, berat);
                    }
                    println!();
                }
            }
        }
        println!("{}", "─".repeat(40));
    }
}

// ─── Main ──────────────────────────────────────────────────────

fn main() {
    let mut g = Graf::baru();

    println!("=== Bina Graf ===");
    let kl  = g.tambah_nod("KL");
    let pg  = g.tambah_nod("Penang");
    let jb  = g.tambah_nod("JB");
    let kch = g.tambah_nod("Kuching");
    let sb  = g.tambah_nod("Sabah");
    let iph = g.tambah_nod("Ipoh");

    println!("\n=== Tambah Tepi (jarak km) ===");
    g.sambung(kl,  pg,  330.0);
    g.sambung(kl,  jb,  330.0);
    g.sambung(kl,  iph, 200.0);
    g.sambung(pg,  kl,  330.0);
    g.sambung(pg,  iph, 160.0);
    g.sambung(iph, kl,  200.0);
    g.sambung(iph, pg,  160.0);
    g.sambung(jb,  kl,  330.0);
    g.sambung(kch, sb,  900.0); // Malaysia Timur — tiada sambungan terus ke Semenanjung

    g.papar();

    println!("\n=== Cari Laluan (BFS) ===");
    for (dari, ke) in [(kl, jb), (pg, jb), (kch, pg), (kl, sb)] {
        let nama_dari = &g.nod[&dari].label;
        let nama_ke   = &g.nod[&ke].label;
        match g.bfs(dari, ke) {
            Some(laluan) => println!("  {} → {}: {:?}", nama_dari, nama_ke, laluan),
            None         => println!("  {} → {}: Tiada laluan!", nama_dari, nama_ke),
        }
    }

    println!("\n=== Semak Weak Reference ===");
    let kl_nod = g.cari_nod(kl).unwrap();
    let weak_kl: Weak<Nod> = Rc::downgrade(kl_nod);
    println!("KL strong count: {}", Rc::strong_count(kl_nod));
    println!("KL weak   count: {}", Rc::weak_count(kl_nod));
    println!("Weak valid: {}", weak_kl.upgrade().is_some()); // true

    // Drop seluruh graf
    drop(g);
    println!("Selepas drop graf:");
    println!("Weak valid: {}", weak_kl.upgrade().is_some()); // false!
}
```

**Tugasan:**

1. `Nod::sambung`: tambah `Tepi` ke `self.tepi` (perlukan `borrow_mut`). Simpan `ke`
   sebagai `Weak` dengan `Rc::downgrade`.
2. `Nod::jiran`: senaraikan `(label, berat)` jiran yang masih wujud (`upgrade()`).
3. `Graf::bfs`: carian luas-dahulu dengan `VecDeque` dan `HashSet` nod yang dilawati;
   pulangkan laluan label pertama yang dijumpai.
4. **Soalan:** kenapa tepi guna `Weak` dan bukan `Rc`? Apa yang berlaku pada output
   "Semak Weak Reference" jika anda menukarnya kepada `Rc`?

**Tingkah laku dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
=== Bina Graf ===
  + Nod [1] 'KL'
  + Nod [2] 'Penang'
  + Nod [3] 'JB'
  + Nod [4] 'Kuching'
  + Nod [5] 'Sabah'
  + Nod [6] 'Ipoh'

=== Tambah Tepi (jarak km) ===
  → Tepi [KL]──330.0──▶[Penang]
  → Tepi [KL]──330.0──▶[JB]
  → Tepi [KL]──200.0──▶[Ipoh]
  → Tepi [Penang]──330.0──▶[KL]
  → Tepi [Penang]──160.0──▶[Ipoh]
  → Tepi [Ipoh]──200.0──▶[KL]
  → Tepi [Ipoh]──160.0──▶[Penang]
  → Tepi [JB]──330.0──▶[KL]
  → Tepi [Kuching]──900.0──▶[Sabah]

────────────────────────────────────────
Graf (6 nod):
  [1] KL → Penang(330.0) JB(330.0) Ipoh(200.0) 
  [2] Penang → KL(330.0) Ipoh(160.0) 
  [3] JB → KL(330.0) 
  [4] Kuching → Sabah(900.0) 
  [5] Sabah → (tiada tepi keluar)
  [6] Ipoh → KL(200.0) Penang(160.0) 
────────────────────────────────────────

=== Cari Laluan (BFS) ===
  KL → JB: ["KL", "JB"]
  Penang → JB: ["Penang", "KL", "JB"]
  Kuching → Penang: Tiada laluan!
  KL → Sabah: Tiada laluan!

=== Semak Weak Reference ===
KL strong count: 1
KL weak   count: 4
Weak valid: true
Selepas drop graf:
Weak valid: false
```

<details>
<summary>💡 Petunjuk</summary>

- `self.tepi.borrow_mut().push(Tepi { ke: Rc::downgrade(ke), berat })`
- `.filter_map(|t| t.ke.upgrade().map(|nod| (nod.label.clone(), t.berat)))`
- BFS: masukkan `(id, laluan)` ke `VecDeque`; bila `id == tamat_id`, pulangkan laluan.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
use std::rc::{Rc, Weak};
use std::cell::RefCell;
use std::collections::HashMap;
use std::fmt;

// ─── Node Graf ────────────────────────────────────────────────

#[derive(Debug)]
struct Nod {
    id:      u32,
    label:   String,
    tepi:    RefCell<Vec<Tepi>>,  // boleh tambah tepi tanpa &mut
}

#[derive(Debug, Clone)]
struct Tepi {
    ke:     Weak<Nod>,   // Weak — elak cycle!
    berat:  f64,
}

impl Nod {
    fn baru(id: u32, label: &str) -> Rc<Self> {
        Rc::new(Nod {
            id,
            label:  label.to_string(),
            tepi:   RefCell::new(vec![]),
        })
    }

    fn sambung(&self, ke: &Rc<Nod>, berat: f64) {
        self.tepi.borrow_mut().push(Tepi {
            ke:    Rc::downgrade(ke), // tukar ke Weak
            berat,
        });
    }

    fn jiran(&self) -> Vec<(String, f64)> {
        self.tepi.borrow().iter()
            .filter_map(|t| {
                t.ke.upgrade().map(|nod| (nod.label.clone(), t.berat))
            })
            .collect()
    }
}

// ─── Graf ─────────────────────────────────────────────────────

struct Graf {
    nod: HashMap<u32, Rc<Nod>>,
    id_seterusnya: u32,
}

impl Graf {
    fn baru() -> Self {
        Graf { nod: HashMap::new(), id_seterusnya: 1 }
    }

    fn tambah_nod(&mut self, label: &str) -> u32 {
        let id = self.id_seterusnya;
        self.id_seterusnya += 1;
        self.nod.insert(id, Nod::baru(id, label));
        println!("  + Nod [{}] '{}'", id, label);
        id
    }

    fn sambung(&self, dari_id: u32, ke_id: u32, berat: f64) {
        if let (Some(dari), Some(ke)) = (self.nod.get(&dari_id), self.nod.get(&ke_id)) {
            dari.sambung(ke, berat);
            println!("  → Tepi [{}]──{:.1}──▶[{}]",
                dari.label, berat, ke.label);
        }
    }

    fn cari_nod(&self, id: u32) -> Option<&Rc<Nod>> {
        self.nod.get(&id)
    }

    // BFS — cari laluan terpendek (bilangan tepi)
    fn bfs(&self, mula_id: u32, tamat_id: u32) -> Option<Vec<String>> {
        use std::collections::VecDeque;

        let mut antrian: VecDeque<(u32, Vec<String>)> = VecDeque::new();
        let mut dilawat = std::collections::HashSet::new();

        if let Some(nod) = self.nod.get(&mula_id) {
            antrian.push_back((mula_id, vec![nod.label.clone()]));
            dilawat.insert(mula_id);
        }

        while let Some((semasa_id, laluan)) = antrian.pop_front() {
            if semasa_id == tamat_id {
                return Some(laluan);
            }

            if let Some(nod) = self.nod.get(&semasa_id) {
                for tepi in nod.tepi.borrow().iter() {
                    if let Some(jiran) = tepi.ke.upgrade() {
                        if !dilawat.contains(&jiran.id) {
                            dilawat.insert(jiran.id);
                            let mut laluan_baru = laluan.clone();
                            laluan_baru.push(jiran.label.clone());
                            antrian.push_back((jiran.id, laluan_baru));
                        }
                    }
                }
            }
        }
        None
    }

    fn papar(&self) {
        println!("\n{}", "─".repeat(40));
        println!("Graf ({} nod):", self.nod.len());
        let mut ids: Vec<u32> = self.nod.keys().copied().collect();
        ids.sort();
        for id in ids {
            if let Some(nod) = self.nod.get(&id) {
                let jiran = nod.jiran();
                if jiran.is_empty() {
                    println!("  [{}] {} → (tiada tepi keluar)", id, nod.label);
                } else {
                    print!("  [{}] {} → ", id, nod.label);
                    for (label, berat) in &jiran {
                        print!("{}({:.1}) ", label, berat);
                    }
                    println!();
                }
            }
        }
        println!("{}", "─".repeat(40));
    }
}

// ─── Main ──────────────────────────────────────────────────────

fn main() {
    let mut g = Graf::baru();

    println!("=== Bina Graf ===");
    let kl  = g.tambah_nod("KL");
    let pg  = g.tambah_nod("Penang");
    let jb  = g.tambah_nod("JB");
    let kch = g.tambah_nod("Kuching");
    let sb  = g.tambah_nod("Sabah");
    let iph = g.tambah_nod("Ipoh");

    println!("\n=== Tambah Tepi (jarak km) ===");
    g.sambung(kl,  pg,  330.0);
    g.sambung(kl,  jb,  330.0);
    g.sambung(kl,  iph, 200.0);
    g.sambung(pg,  kl,  330.0);
    g.sambung(pg,  iph, 160.0);
    g.sambung(iph, kl,  200.0);
    g.sambung(iph, pg,  160.0);
    g.sambung(jb,  kl,  330.0);
    g.sambung(kch, sb,  900.0); // Malaysia Timur — tiada sambungan terus ke Semenanjung

    g.papar();

    println!("\n=== Cari Laluan (BFS) ===");
    for (dari, ke) in [(kl, jb), (pg, jb), (kch, pg), (kl, sb)] {
        let nama_dari = &g.nod[&dari].label;
        let nama_ke   = &g.nod[&ke].label;
        match g.bfs(dari, ke) {
            Some(laluan) => println!("  {} → {}: {:?}", nama_dari, nama_ke, laluan),
            None         => println!("  {} → {}: Tiada laluan!", nama_dari, nama_ke),
        }
    }

    println!("\n=== Semak Weak Reference ===");
    let kl_nod = g.cari_nod(kl).unwrap();
    let weak_kl: Weak<Nod> = Rc::downgrade(kl_nod);
    println!("KL strong count: {}", Rc::strong_count(kl_nod));
    println!("KL weak   count: {}", Rc::weak_count(kl_nod));
    println!("Weak valid: {}", weak_kl.upgrade().is_some()); // true

    // Drop seluruh graf
    drop(g);
    println!("Selepas drop graf:");
    println!("Weak valid: {}", weak_kl.upgrade().is_some()); // false!
}
```

**Soalan 4:** Penang → KL dan KL → Penang membentuk kitaran. Dengan `Rc` pada tepi, nod
saling memiliki dan kiraan strong tidak pernah jatuh ke 0 bila `Graf` di-drop: memori
bocor, dan baris terakhir akan mencetak `Weak valid: true` kerana KL masih hidup. Dengan
`Weak`, hanya `Graf` yang memiliki nod.
</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Bila anda **mesti** guna `Box`?

- A) Untuk setiap struct  B) Untuk jenis rekursif seperti `enum Pokok { Nod(Box<Pokok>) }`  C) Untuk `i32`  D) Untuk mempercepat kod

<details><summary>Jawapan</summary>

**B.** (Juga untuk `dyn Trait` yang dimiliki, dan memindahkan data besar ke heap.)
</details>

**2. Pilihan berganda.** `Rc<T>` vs `Arc<T>`:

- A) `Arc` untuk satu thread  B) `Arc` guna kiraan atomik dan boleh dikongsi antara thread  C) Sama sahaja  D) `Rc` lebih selamat

<details><summary>Jawapan</summary>

**B.** `Arc<T>` ialah `Send + Sync` bila `T: Send + Sync`.
</details>

**3. Pilihan berganda.** Saiz `Box<dyn Display>` pada 64-bit?

- A) 8  B) 16  C) 24  D) Bergantung pada jenis sebenar

<details><summary>Jawapan</summary>

**B.** Fat pointer: data + vtable (diukur).
</details>

**4. Ramal output.**

```rust
use std::rc::Rc;

fn main() {
    let a = Rc::new(String::from("beras"));
    println!("{}", Rc::strong_count(&a));
    {
        let b = Rc::clone(&a);
        let c = a.clone();
        println!("{}", Rc::strong_count(&b));
        drop(c);
        println!("{}", Rc::strong_count(&a));
    }
    println!("{}", Rc::strong_count(&a));
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
1
3
2
1
```

`b` dan `c` menaikkan kiraan kepada 3; `drop(c)` menurunkannya ke 2; `b` di-drop di
hujung blok, jadi kembali 1.
</details>

**5. Cari bug.** Program ini compile dan mencetak `strong A = 2, strong B = 2` dan
`hujung main` — tetapi `drop A` / `drop B` **tidak pernah** dicetak. Kenapa?

```rust
use std::cell::RefCell;
use std::rc::Rc;

struct Nod {
    nama: &'static str,
    jiran: RefCell<Option<Rc<Nod>>>,
}

impl Drop for Nod {
    fn drop(&mut self) {
        println!("drop {}", self.nama);
    }
}

fn main() {
    let a = Rc::new(Nod { nama: "A", jiran: RefCell::new(None) });
    let b = Rc::new(Nod { nama: "B", jiran: RefCell::new(Some(Rc::clone(&a))) });
    *a.jiran.borrow_mut() = Some(Rc::clone(&b)); // A → B → A : kitaran!
    println!("strong A = {}, strong B = {}", Rc::strong_count(&a), Rc::strong_count(&b));
    println!("hujung main");
}
```

<details><summary>Jawapan</summary>

A dan B saling memegang `Rc` (kitaran). Di hujung `main`, `a` dan `b` di-drop, tetapi
kiraan setiap nod hanya jatuh ke 1, kerana nod yang satu lagi masih memegangnya. Kiraan
tidak pernah sampai 0: kebocoran memori, dan `Drop` tidak berjalan. Putuskan kitaran
dengan `Weak`:

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Nod {
    nama: &'static str,
    jiran: RefCell<Option<Weak<Nod>>>, // Weak: tidak menambah strong count
}

impl Drop for Nod {
    fn drop(&mut self) {
        println!("drop {}", self.nama);
    }
}

fn main() {
    let a = Rc::new(Nod { nama: "A", jiran: RefCell::new(None) });
    let b = Rc::new(Nod { nama: "B", jiran: RefCell::new(Some(Rc::downgrade(&a))) });
    *a.jiran.borrow_mut() = Some(Rc::downgrade(&b));
    println!("strong A = {}, strong B = {}", Rc::strong_count(&a), Rc::strong_count(&b));
    if let Some(j) = a.jiran.borrow().as_ref().and_then(|w| w.upgrade()) {
        println!("jiran A = {}", j.nama);
    }
    println!("hujung main");
}
```

Output sebenar:

```text
strong A = 1, strong B = 1
jiran A = B
hujung main
drop B
drop A
```
</details>

**6. Terangkan ralat compiler.** Dalam [Ralat 3](#ralat-3-e0277--rc-dihantar-ke-thread-lain),
apakah hubungan antara "bukan atomik" dan `Send`?

<details><summary>Jawapan</summary>

`Rc::clone` menaikkan kiraan dengan operasi baca-ubah-tulis biasa. Jika dua thread buat
serentak, satu kemas kini boleh hilang, dan nilai di-drop terlalu awal (use-after-free).
Oleh itu `Rc` sengaja tidak melaksanakan `Send`, dan `thread::spawn` menuntut `Send`.
</details>

**7. Senario.** Anda membina pokok kategori produk: setiap kategori ada senarai anak, dan
setiap anak perlu tahu induknya. Jenis apa untuk "anak" dan untuk "induk"?

<details><summary>Jawapan</summary>

Anak: `Vec<Rc<Kategori>>` (induk memiliki anak). Induk: `RefCell<Weak<Kategori>>` (anak
merujuk induk tanpa memiliki, supaya tiada kitaran). `RefCell` kerana induk ditetapkan
selepas nod dicipta.
</details>

---

# 📌 Intipati

- `Box<T>`: satu pemilik, data di heap. Untuk jenis rekursif, `dyn Trait`, data besar.
- `Rc<T>`: banyak pemilik dalam satu thread. `Arc<T>`: banyak pemilik antara thread.
- `Rc`/`Arc` hanya beri akses `&T`. Untuk mengubah: `RefCell`/`Mutex` di dalam.
- Kitaran `Rc` = kebocoran. Putuskan dengan `Weak`; `upgrade()` pulangkan `Option`.
- `Cow`: pinjam bila boleh, salin bila perlu ubah.
- `Deref` untuk jenis yang benar-benar "pointer"; `Drop` untuk pembersihan; panggil
  `drop(x)`, bukan `x.drop()`.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Interior Mutability](interior_mutability.md) | `Cell`, `RefCell`, `Mutex`, `RwLock`, `OnceLock`, `LazyLock` |
| [Ownership](ownership.md) | Satu pemilik — dan bila ia tidak cukup |
| [Drop & Lifecycle](drop_lifecycle.md) | RAII, susunan drop, guard |
| [Multithreading](multithreading.md) | `Arc<Mutex<T>>` antara thread |
| [Clone vs Alternatif](clone_vs_alternatives.md) | `Arc` dan `Cow` sebagai ganti clone |
| [Rust Ownership Decision Tree](rust_ownership_tree.md) | Carta memilih borrow, `Rc` atau `Arc` |

---

# 📋 Rujukan Pantas — Smart Pointers Cheat Sheet

## Pilih Smart Pointer Yang Tepat

```
Soal diri anda:

Nak heap allocation / recursive type?
  └── Box<T>

Nak banyak owner?
  ├── Single-thread? → Rc<T>
  └── Multi-thread?  → Arc<T>

Nak mutate melalui immutable reference?
  ├── Copy type, simple?       → Cell<T>
  ├── Non-copy / perlu &mut?   → RefCell<T>    (single-thread)
  └── Thread-safe mutable?     → Mutex<T>      (multi-thread)

Nak elak reference cycle?
  └── Weak<T>  (atau Arc::downgrade untuk Arc)

Nak clone hanya bila perlu?
  └── Cow<T>

Nak shared + mutable:
  ├── Single-thread: Rc<RefCell<T>>
  └── Multi-thread:  Arc<Mutex<T>>
```

## Ringkasan Big-O & Overhead

```
┌──────────────────┬─────────────────────────────────────────┐
│  Smart Pointer   │  Overhead                               │
├──────────────────┼─────────────────────────────────────────┤
│  Box<T>          │  Satu pointer (8 bait; dyn/slice: 16)   │
│  Rc<T>           │  Pointer 8 bait; heap + 2 counter (16)  │
│  Arc<T>          │  Seperti Rc, counter atomik             │
│  RefCell<T>      │  Satu borrow counter                    │
│  Cell<T>         │  Hampir tiada (wrapper sahaja)          │
│  Weak<T>         │  Pointer + tiada ownership              │
│  Mutex<T>        │  Kunci futex/SRWLOCK + poison flag      │
│  Cow<T>          │  Enum overhead (Borrowed/Owned)         │
└──────────────────┴─────────────────────────────────────────┘
```

## Kaedah Penting

```rust,ignore
// Box
Box::new(val)              // allocate dalam heap
*boxed                     // dereference / move keluar

// Rc / Arc
Rc::new(val)               // buat smart pointer
Rc::clone(&ptr)            // tambah strong count
Rc::strong_count(&ptr)     // berapa strong reference
Rc::weak_count(&ptr)       // berapa weak reference
Rc::downgrade(&ptr)        // dapat Weak<T>
Rc::ptr_eq(&a, &b)         // adakah tunjuk ke sama?

// Weak
weak.upgrade()             // Option<Rc<T>> — None jika dah drop

// RefCell
refcell.borrow()           // Ref<T> — immutable
refcell.borrow_mut()       // RefMut<T> — mutable
refcell.try_borrow()       // Result<Ref<T>, _>
refcell.try_borrow_mut()   // Result<RefMut<T>, _>

// Cell
cell.get()                 // dapat salinan (Copy sahaja)
cell.set(val)              // tukar nilai
cell.update(|x| x + 1)    // ubah berdasarkan nilai lama

// Cow
Cow::Borrowed(&val)        // dari reference
Cow::Owned(val)            // dari owned value
cow.into_owned()           // dapat owned value (clone jika perlu)
cow.to_mut()               // &mut T (clone jika perlu)
```

---

## 🏆 Cabaran Akhir

Cuba bina salah satu:

1. **Observer Pattern** — `Rc<RefCell<>>` untuk subject dan observers
2. **Thread Pool** — `Arc<Mutex<VecDeque<Job>>>` sebagai work queue
3. **Cache LRU** — `HashMap` + `Weak` references untuk nilai yang boleh expire
4. **DOM Tree** — parent-child dengan `Rc` (parent → child) dan `Weak` (child → parent)
5. **Plugin System** — `Box<dyn Trait>` untuk pelbagai jenis plugin

---

*Smart Pointers in Rust — dari `Box<T>` hingga `Rc<RefCell<Weak<T>>>`. Selamat belajar!* 🦀
