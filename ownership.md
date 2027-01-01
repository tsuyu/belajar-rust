# 🔑 Ownership dalam Rust — Topik PALING PENTING

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Asas Bahasa](asas_bahasa.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan 3 peraturan ownership dan kenapa Rust tidak perlukan GC
> - bezakan move, copy dan clone
> - pinjam data dengan `&` dan `&mut` tanpa melanggar peraturan borrow
>
> ➡️ **Seterusnya:** [Move vs Copy (Pendalaman)](move_vs_copy.md) · 🔗 **Berkaitan:** [References & Lifetimes](references_lifetimes.md), [Rust Ownership Decision Tree](rust_ownership_tree.md), [Clone vs Alternatif](clone_vs_alternatives.md)
<!-- meta:end -->

> Faham ini = faham Rust. Tidak faham ini = semua susah.
> Bab ini rumah **canonical** untuk: stack vs heap, 3 peraturan ownership, move, Copy,
> clone, borrow (`&` dan `&mut`) dan dangling reference. Bab lain memaut ke sini.

---

## 🎬 Senario: Siapa Yang Kemas Meja?

Anda sedang bina sistem kedai runcit. Ada satu troli pelanggan (sebuah `Vec<String>`),
dan tiga fungsi yang perlu sentuh troli itu:

```text
papar_troli(troli)      → baca sahaja, tunjuk di skrin
tambah_item(troli, x)   → UBAH troli
simpan_pesanan(troli)   → hantar ke pangkalan data, lepas itu troli tak diperlukan lagi
```

Troli itu duduk dalam memori **heap**. Satu hari nanti memori itu mesti dipulangkan.
Soalannya:

- Siapa yang patut pulangkan memori troli? `simpan_pesanan`? `main`? Semua?
- Apa jadi kalau `simpan_pesanan` dah buang troli, tapi `papar_troli` masih cuba baca?
- Apa jadi kalau `tambah_item` sedang ubah troli **sementara** `papar_troli` sedang membacanya?

Dalam C, ketiga-tiga masalah ini ialah bug sebenar (*use-after-free*, *double free*,
data rosak). Dalam PHP atau Java, runtime (garbage collector) jaga sebahagiannya, dengan
kos prestasi. **Rust jawab ketiga-tiganya semasa compile**, dengan satu set peraturan
yang dipanggil *ownership*.

## 🤔 Fikir Dulu

Cuba jawab dalam kepala sebelum membaca. Jawapan ada dalam bab ini.

1. Kalau dua pemboleh ubah tunjuk ke data heap yang **sama**, dan kedua-duanya
   "bertanggungjawab" bebaskan data itu, apa akan berlaku?
2. Kenapa `let y = x;` dengan `i32` membiarkan `x` boleh diguna lagi, tetapi dengan
   `String` tidak?
3. Patutkah satu fungsi dibenarkan membaca data sementara fungsi lain sedang mengubahnya?

<details>
<summary>💡 Petunjuk</summary>

1. Memori yang sama dibebaskan dua kali (*double free*). Lihat [Bab 2](#peraturan-2-move-bila-assign-baru).
2. Bukan sebab "stack vs heap" semata-mata: ia tentang trait `Copy`. Lihat [Bab 4](#apa-itu-copy).
3. Lihat [Peraturan Borrow](#peraturan-borrow) dan [Kenapa Hanya Satu &mut?](#kenapa-hanya-satu-mut).
</details>

---

## Kenapa Ownership Wujud?

```text
Masalah memori dalam bahasa lain:

C/C++:                         Java/Python/PHP:
  char* p = malloc(100);         String s = "hello";
  free(p);                       // GC handle memory
  *p = 'x'; ← USE AFTER FREE!   // Selamat, tapi ada kos runtime
  // Program crash! 💥           // (GC / reference counting)

Rust penyelesaian:
  Ownership system = selamat DAN tiada GC!
  Compiler semak peraturan memori semasa compile.
  Tiada kos runtime tambahan untuk semakan ini.
```

| Pendekatan | Siapa bebaskan memori? | Bila? | Kos runtime | Bug yang biasa |
|---|---|---|---|---|
| Manual (C, C++) | Programmer (`free`, `delete`) | Bila programmer ingat | Tiada | Use-after-free, double free, leak |
| Garbage collector (Java, Go; PHP guna reference counting + pengumpul kitaran) | Runtime | Bila runtime putuskan | Ada (jeda GC atau kiraan rujukan) | Leak melalui rujukan yang terlupa, `null` |
| **Ownership (Rust)** | Compiler sisipkan `drop` | Tepat bila owner keluar skop | Tiada tambahan | Ditolak semasa compile |

> ⚠️ **Had yang jujur:** ownership menjamin keselamatan memori (*memory safety*), bukan
> "tiada leak langsung". Anda masih boleh bocorkan memori secara sengaja
> (`std::mem::forget`, `Box::leak`) atau tanpa sengaja melalui kitaran `Rc`. Lihat
> [Smart Pointers › Weak](smart_pointers.md#bab-6-weakt--elak-reference-cycle-).

---

## 🚗 Analogi: Kunci Kereta

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| **Owner** | Orang yang pegang kunci kereta | `let s = String::from("x");` |
| **Move** | Serah kunci kepada orang lain: anda tiada kunci lagi | `let t = s;` |
| **Borrow `&`** | Orang lain tumpang lihat atau naik sebagai penumpang. Ramai boleh serentak | `&s` |
| **Borrow `&mut`** | Pinjamkan kunci untuk dipandu. Selagi dipinjam, anda sendiri tak boleh guna | `&mut s` |
| **Drop** | Pemegang kunci terakhir pergi, kereta dihantar ke skrap | `}` (hujung skop) |
| **Copy** | Nombor plat ditulis atas kertas: salin sebanyak mana pun, tiada siapa rugi | `i32`, `bool`, `char` |
| **Clone** | Beli kereta kedua yang sama model: mahal, tapi kini dua kereta berasingan | `.clone()` |

> 🔍 Analogi ini tak sempurna: dalam dunia sebenar, orang "tunggu giliran" untuk pinjam
> kunci. Dalam Rust, **tiada siapa tunggu**: compiler terus tolak program yang cuba
> pinjam `&mut` dua kali serentak.

---

## Tiga Peraturan Ownership

Peraturan ini terjemahan daripada *The Rust Programming Language*, bab 4.1
("Each value in Rust has an owner. There can only be one owner at a time. When the
owner goes out of scope, the value will be dropped."):

```text
┌─────────────────────────────────────────────────────┐
│  PERATURAN 1:                                       │
│  Setiap nilai ada owner (pemilik).                  │
│                                                     │
│  PERATURAN 2:                                       │
│  Hanya boleh ada SATU owner pada satu-satu masa.    │
│                                                     │
│  PERATURAN 3:                                       │
│  Apabila owner keluar skop, nilai di-DROP (bebas).  │
└─────────────────────────────────────────────────────┘
```

---

## Peta Pembelajaran

```text
Bab 1  → Memory Asas — Stack vs Heap
Bab 2  → Ownership Rules (3 Peraturan)
Bab 3  → Move — Pindah Ownership
Bab 4  → Copy — Salin Terus
Bab 5  → Clone — Salin Explicit
Bab 6  → Ownership dalam Fungsi
Bab 7  → Borrow — Pinjam dengan &
Bab 8  → Mutable Borrow — &mut
Bab 9  → Dangling Reference
🔬     → Di Bawah Tabir: apa compiler sebenarnya buat
🧪     → Dari Salah ke Betul: 5 error ownership paling biasa
❓     → Apa Jadi Kalau…?
🏗️     → Makmal: Sistem Inventori Kedai
🏆     → Cabaran · ✅ Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan
```

---

# BAB 1: Memory Asas — Stack vs Heap 🏗️

## Stack vs Heap — Perbezaan Kritikal

```text
STACK (Tumpukan):
  ┌─────────┐  ← top
  │  c = 3  │
  │  b = 2  │
  │  a = 1  │
  └─────────┘  ← bottom

  ✔ Sangat LAJU — push/pop O(1)
  ✔ Saiz setiap nilai mesti DIKETAHUI semasa compile
  ✔ Auto-cleanup apabila fungsi tamat
  ✗ Saiz terhad: beberapa MB sahaja (contohnya 8 MB untuk thread
    utama di Linux, 1 MB di Windows, 2 MB untuk thread yang
    di-spawn oleh Rust secara default)

HEAP (Timbunan):
  ┌──────────────────────────────┐
  │  [tidak tersusun]            │
  │  data "Hello" ada di sini    │
  │  data vec [1,2,3] ada di sini│
  │  ...                         │
  └──────────────────────────────┘

  ✔ Saiz FLEKSIBEL — boleh tumbuh semasa runtime
  ✔ Boleh simpan data besar
  ✗ Lebih LAMBAT (perlu allocate/deallocate)
  ✗ Mesti dibebaskan bila tidak dipakai — inilah kerja ownership!
```

```rust
fn main() {
    // Stack — saiz tetap, auto manage
    let a: i32 = 5;         // 4 bytes dalam stack
    let b: f64 = 3.14;      // 8 bytes dalam stack
    let c: bool = true;     // 1 byte dalam stack
    let arr: [i32; 3] = [1, 2, 3]; // 12 bytes dalam stack

    // Heap — saiz dinamik, Rust urus melalui ownership
    let s = String::from("hello"); // kandungan dalam heap
    //      ↑ dalam stack: (ptr, len, cap) = 24 bytes pada sistem 64-bit
    //                                       ↓
    //      dalam heap: [ h | e | l | l | o ] = 5 bytes

    let v = vec![1, 2, 3];  // sama — metadata di stack, elemen di heap

    println!("{} {} {} {:?}", a, b, c, arr);
    println!("{}", s);
    println!("{:?}", v);
}
```

---

## Visualisasi String dalam Memori

```text
let s = String::from("hello");

Stack                 Heap
┌──────────────┐     ┌───────────────────┐
│ ptr  ─────────────▶│ h │ e │ l │ l │ o │
│ len  = 5     │     └───────────────────┘
│ cap  = 5     │       index: 0  1  2  3  4
└──────────────┘

ptr = alamat dalam heap
len = berapa bait sedang digunakan (5)
cap = berapa bait yang sudah di-allocate (5)
```

---

## 🧠 Brain Teaser #1

Antara jenis ini, mana yang disimpan dalam stack dan mana dalam heap?

```rust
let a: i32 = 42;
let b: &str = "hello";    // string literal
let c: String = String::from("world"); // owned string
let d: f64 = 3.14;
let e: Vec<i32> = vec![1, 2, 3];
let f: [i32; 5] = [0; 5]; // fixed array
```

<details>
<summary>👀 Jawapan</summary>

```text
Stack SAHAJA:
  a: i32        → 4 bytes dalam stack
  d: f64        → 8 bytes dalam stack
  f: [i32; 5]   → 20 bytes dalam stack (saiz tetap, tahu semasa compile)

Stack + data dalam binari program (bukan heap):
  b: &str       → "fat pointer" 16 bytes dalam stack (ptr + len, pada 64-bit)
                  data "hello" tersimpan dalam binari program — bukan heap!
                  sebab itu jenisnya &'static str

Stack + Heap:
  c: String     → (ptr, len, cap) 24 bytes dalam stack, "world" dalam heap
  e: Vec<i32>   → (ptr, len, cap) 24 bytes dalam stack, [1,2,3] dalam heap
```

**Insight penting:** `&str` (string literal) vs `String` (owned string):
- `"hello"` → data dalam binari, tidak boleh diubah
- `String::from("hello")` → data dalam heap, boleh diubah

Nak kira saiz sendiri? `std::mem::size_of::<&str>()` pulangkan `16` pada sistem 64-bit.
Pecahan penuh setiap jenis ada dalam [Move vs Copy › Brain Teaser #1](move_vs_copy.md#-brain-teaser-1).
</details>

---

# BAB 2: Ownership Rules (3 Peraturan) 📏

## Peraturan 1: Satu Owner

```rust
fn main() {
    // Setiap nilai ada owner
    let s = String::from("hello"); // 's' adalah owner

    // Hanya 's' yang bertanggungjawab untuk bebaskan data ini
    println!("{s}");
}
// 's' keluar skop → data "hello" di-DROP (bebas) SECARA AUTOMATIK
// Tiada memory leak! Tiada free manual!
```

---

## Peraturan 2: Move Bila Assign Baru

```rust
fn main() {
    let s1 = String::from("hello");
    let s2 = s1;  // ← MOVE! ownership pindah ke s2

    // s1 TIDAK LAGI SAH!
    // println!("{}", s1); // ← ERROR E0382: value used after move

    println!("{}", s2); // ✔ s2 adalah owner baru
}
```

```text
Sebelum move:             Selepas let s2 = s1:
s1 owns "hello"           s1 = TIDAK SAH (☠)
                          s2 owns "hello"

Stack    Heap             Stack    Heap
┌────┐  ┌─────┐          ┌────┐  ┌─────┐
│ s1 │─▶│hello│          │ s1 │☠ │hello│
└────┘  └─────┘          └────┘  └─────┘
                          ┌────┐     ▲
                          │ s2 │─────┘
                          └────┘

Kenapa? Kalau KEDUA-DUA s1 dan s2 sah, siapa yang akan
bebaskan "hello"? Dua kali bebas = double free bug! 💥
Rust selesaikan ini dengan Move.
```

---

## Peraturan 3: Drop Apabila Keluar Skop

```rust
fn main() {
    let s1 = String::from("A"); // s1 lahir

    {
        let s2 = String::from("B"); // s2 lahir
        let s3 = String::from("C"); // s3 lahir
        println!("{} {} {}", s1, s2, s3);
    } // ← s3 drop DULU, kemudian s2 (terbalik dari urutan cipta)
      //   "B" dan "C" dibebaskan dari heap

    println!("{}", s1); // s1 masih hidup
} // ← s1 drop, "A" dibebaskan dari heap
```

```text
Timeline:
  s1 lahir →──────────────────────────────→ s1 drop
  s2 lahir →──────────────→ s2 drop
  s3 lahir →──────→ s3 drop

Urutan drop: s3 → s2 → s1 (terbalik dari urutan cipta)
```

---

## 🧠 Brain Teaser #2

Berapa kali "hello" dibebaskan dalam kod ini?

```rust
fn main() {
    let s1 = String::from("hello");
    let s2 = s1;
    let s3 = s2;
    // s1, s2, s3 semua keluar skop di sini
}
```

<details>
<summary>👀 Jawapan</summary>

**Satu kali sahaja!**

- `s1` di-move ke `s2` → s1 tidak sah, s2 adalah owner
- `s2` di-move ke `s3` → s2 tidak sah, s3 adalah owner
- Hanya `s3` yang keluar skop sebagai owner yang sah
- `s3` drop → "hello" dibebaskan SEKALI sahaja

Ini yang Rust cegah! Dalam bahasa tanpa GC dan tanpa ownership:
- s1, s2, s3 semua tunjuk ke "hello"
- Kalau ketiga-tiganya cuba bebaskan → **double free bug!** 💥
</details>

---

# BAB 3: Move — Pindah Ownership 🏃

## Move dalam Pelbagai Situasi

```rust
fn main() {
    // Situasi 1: Assign ke variable lain
    let a = String::from("satu");
    let b = a;          // a MOVED ke b
    // println!("{}", a); // ← ERROR!
    println!("{}", b);  // ✔

    // Situasi 2: Masuk Vec
    let s = String::from("dua");
    let mut v = Vec::new();
    v.push(s);          // s MOVED ke dalam v
    // println!("{}", s); // ← ERROR! s sudah dalam v
    println!("{:?}", v);

    // Situasi 3: Dalam struct
    let teks = String::from("tiga");
    let wrapper = Pembungkus { nilai: teks }; // teks MOVED ke struct
    // println!("{}", teks); // ← ERROR!
    println!("{}", wrapper.nilai);

    // Situasi 4: Return dari fungsi (move keluar)
    let hasil = buat_string(); // ownership dari fungsi ke main
    println!("{}", hasil);
}

struct Pembungkus { nilai: String }

fn buat_string() -> String {
    let s = String::from("empat");
    s  // ownership pindah ke caller — s tidak di-drop!
}
```

---

## Move dalam Match & if let

```rust
fn main() {
    let opt = Some(String::from("hello"));

    // Match CONSUME option (move)
    match opt {
        Some(s) => println!("Ada: {}", s), // s MOVED dari opt
        None    => println!("Tiada"),
    }
    // opt tidak boleh diguna sekarang (moved dalam match arm)
    // println!("{:?}", opt); // ← ERROR!

    // Kalau nak guna opt selepas match, guna &:
    let opt2 = Some(String::from("world"));
    match &opt2 {        // borrow, tidak move!
        Some(s) => println!("Ada: {}", s), // s = &String, tidak move
        None    => println!("Tiada"),
    }
    println!("{:?}", opt2); // ✔ opt2 masih sah!
}
```

---

## Move Semantics — Visualisasi Lengkap

```text
fn ambil_ownership(s: String) { // s dapat ownership
    println!("{}", s);
}                                // s keluar skop → data heap di-drop

fn pulangkan_ownership(s: String) -> String {
    s  // pulangkan ownership ke caller
}

fn main() {
    let s1 = String::from("hello");

    ambil_ownership(s1);        // s1 MOVED ke fungsi
    // println!("{}", s1);      // ← ERROR! s1 dah tiada

    let s2 = String::from("world");
    let s3 = pulangkan_ownership(s2); // s2 MOVED ke fungsi
                                       // kemudian MOVED balik ke s3
    println!("{}", s3); // ✔ s3 adalah owner
}
```

---

# BAB 4: Copy — Salin Terus ✂️

## Apa Itu Copy?

```text
SALAH FAHAM BIASA:
  "Copy untuk data dalam stack, Move untuk data dalam heap."

YANG BETUL:
  Copy ialah TRAIT (sifat) yang sesuatu jenis PILIH untuk ada.
  Jenis boleh jadi Copy hanya jika:
    ✔ semua field/elemennya juga Copy, dan
    ✔ ia TIDAK ada Drop (tiada kerja pembersihan bila dibuang)

  Jenis Copy dalam std:
    - integer:   i8 … i128, isize, u8 … u128, usize
    - float:     f32, f64
    - bool, char
    - &T         (reference kongsi: pointer disalin, bukan data)
    - tuple dan array, JIKA semua elemen Copy

  Jenis yang BUKAN Copy (jadi ia di-MOVE):
    - String, Vec<T>, Box<T>, HashMap…  (ada heap yang perlu dibebaskan → ada Drop)
    - &mut T                            (mesti unik, tak boleh ada dua)
    - struct/enum ANDA SENDIRI, secara default — walaupun isinya
      hanya i32! — sehingga anda tulis #[derive(Clone, Copy)]

Stack vs heap menerangkan KENAPA String tidak boleh Copy (salin bit
= dua pointer ke heap yang sama = double free). Tetapi peraturannya
sendiri ialah trait Copy, bukan lokasi data.
```

```rust
fn main() {
    // Copy types — assign buat SALINAN, kedua-dua sah
    let x = 5i32;
    let y = x;          // COPY! x masih sah
    println!("{} {}", x, y);  // ✔ kedua-dua OK!

    let t1 = (1, 2, 3);  // tuple of i32 — Copy
    let t2 = t1;          // COPY
    println!("{:?} {:?}", t1, t2);  // ✔

    // Bukan Copy (String)
    let s1 = String::from("hello");
    let s2 = s1;        // MOVE! s1 tidak sah
    // println!("{}", s1); // ← ERROR!
    println!("{}", s2); // ✔

    // Struct anda sendiri: MOVE secara default, walaupun hanya ada i32
    struct Markah { nilai: i32 }
    let m1 = Markah { nilai: 90 };
    let m2 = m1;        // MOVE (Markah tidak derive Copy)
    // println!("{}", m1.nilai); // ← ERROR E0382!
    println!("{}", m2.nilai);
}
```

---

## Copy vs Move — Perbandingan Terus

```text
COPY TYPES (contoh: i32):

  let x = 5;
  let y = x;

  Stack:
  ┌───┐   ┌───┐
  │ 5 │   │ 5 │    ← dua salinan, bebas!
  └───┘   └───┘
    x       y      (kedua-dua sah)

MOVE TYPES (contoh: String):

  let s1 = String::from("hi");
  let s2 = s1;

  Stack:   Heap:
  ┌────┐
  │ s1 │ ☠ (tidak sah)
  └────┘
  ┌────┐  ┌────┐
  │ s2 │─▶│ hi │  ← hanya s2 yang sah
  └────┘  └────┘

  Dalam KEDUA-DUA kes, mesin salin bit bahagian stack.
  Bezanya: selepas move, compiler LARANG anda guna s1.
```

---

## Custom Type dengan Copy

```rust
// Implement Copy untuk struct — hanya kalau semua field Copy!
#[derive(Debug, Clone, Copy)]
struct Titik {
    x: f64,  // f64 adalah Copy
    y: f64,  // f64 adalah Copy
}

// TIDAK boleh Copy jika ada String atau Vec!
// #[derive(Clone, Copy)]  // ← ERROR E0204 jika ada String
// struct TidakBolehCopy {
//     x: f64,
//     nama: String,  // String bukan Copy!
// }

fn cetak_titik(t: Titik) {  // ambil Titik (Copy)
    println!("({}, {})", t.x, t.y);
}

fn main() {
    let t1 = Titik { x: 3.0, y: 4.0 };
    let t2 = t1;          // COPY kerana Titik implement Copy
    println!("{:?}", t1); // ✔ t1 masih sah!
    println!("{:?}", t2);

    cetak_titik(t1);       // COPY ke fungsi
    println!("{:?}", t1); // ✔ t1 masih sah!
}
```

> 📚 Bila patut (dan tidak patut) derive `Copy` untuk jenis sendiri: lihat
> [Move vs Copy › Copy Trait](move_vs_copy.md#bab-6-copy-trait--implement-sendiri-).

---

## 🧠 Brain Teaser #3

Adakah kod ini compile? Kenapa?

```rust,compile_fail,E0382
fn main() {
    let a = (1, 2.0, true);     // A
    let b = a;
    println!("{:?} {:?}", a, b);

    let c = (1, String::from("x")); // B
    let d = c;
    println!("{:?} {:?}", c, d);

    let e = [1, 2, 3, 4, 5];   // C
    let f = e;
    println!("{:?} {:?}", e, f);
}
```

<details>
<summary>👀 Jawapan</summary>

- **A** — ✔ OK. `(i32, f64, bool)` semua Copy → tuple pun Copy. `a` dan `b` kedua-duanya sah.

- **B** — ❌ Error E0382. `(i32, String)` mengandungi `String` yang bukan Copy → tuple pun bukan Copy → MOVE. `c` tidak sah selepas `let d = c`.

- **C** — ✔ OK. `[i32; 5]` ialah array dengan elemen Copy → array pun Copy.

**Peraturan:** tuple/array adalah Copy hanya jika SEMUA elemennya Copy.
</details>

---

# BAB 5: Clone — Salin Explicit 🧬

## Bila Perlu Clone

```rust
fn main() {
    let s1 = String::from("hello");

    // Nak guna s1 tapi juga nak buat s2 yang bebas?
    // Guna clone() — buat salinan PENUH (deep copy)
    let s2 = s1.clone();

    println!("s1 = {}", s1); // ✔ s1 masih sah
    println!("s2 = {}", s2); // ✔ s2 adalah salinan bebas

    // Apa yang berlaku dalam memori:
    // s1.clone() = allocate heap baru, salin semua kandungan
    // s1 dan s2 ada data BERASINGAN dalam heap (walaupun isinya sama)
}
```

```text
Selepas clone():

  Stack    Heap A        Heap B
  ┌────┐  ┌──────┐     ┌──────┐
  │ s1 │─▶│hello │     │hello │◀─┌────┐
  └────┘  └──────┘     └──────┘  │ s2 │
                                  └────┘

  Dua salinan dalam heap — bebas untuk di-drop secara berasingan!
```

---

## Clone vs Copy — Perbezaan Utama

```text
COPY:
  - Implisit (automatik bila assign atau hantar ke fungsi)
  - Hanya untuk jenis yang implement Copy (salin bit sahaja)
  - Murah: salin beberapa bait
  - Tidak boleh customize (selalu salinan bit)

CLONE:
  - Explicit (perlu panggil .clone())
  - Untuk mana-mana jenis yang implement Clone
  - Mungkin MAHAL (contoh String: allocate heap baru + salin kandungan)
  - Boleh customize (impl Clone for JenisSaya)

Peraturan mudah:
  Copy  = "murah, automatik, salin bit"
  Clone = "mungkin mahal, anda yang minta"
```

```rust
fn main() {
    // Clone Vec
    let v1 = vec![1, 2, 3, 4, 5];
    let v2 = v1.clone();
    println!("{:?}", v1); // ✔
    println!("{:?}", v2); // ✔ salinan bebas

    // Clone nested struct
    #[derive(Debug, Clone)]
    struct Rekod {
        nama: String,
        data: Vec<i32>,
    }

    let r1 = Rekod {
        nama: "Ali".into(),
        data: vec![1, 2, 3],
    };
    let r2 = r1.clone(); // DEEP clone — semua field di-clone
    println!("{:?}", r1);
    println!("{:?}", r2);

    // Clone ada kos. Kalau hanya perlu baca, guna & (borrow).
}
```

> 📚 Bila clone memang jawapan yang betul, dan apa alternatifnya (`&`, `Arc`, `Cow`,
> move): [Clone vs Alternatif](clone_vs_alternatives.md).

---

# BAB 6: Ownership dalam Fungsi 🔧

## Fungsi Ambil Ownership

```rust
fn main() {
    let s = String::from("hello");

    ambil(s);              // s MOVED ke dalam fungsi
    // println!("{}", s);  // ← ERROR! s dah tidak sah

    let x = 5;
    salin(x);              // x COPIED ke dalam fungsi
    println!("{}", x);     // ✔ x masih sah (Copy type!)
}

fn ambil(teks: String) {    // teks dapat ownership
    println!("{}", teks);
} // teks keluar skop → data di-DROP di sini!

fn salin(nombor: i32) {     // nombor dapat salinan
    println!("{}", nombor);
} // nombor keluar skop → tiada apa perlu dibebaskan
```

---

## Pulangkan Ownership

```rust
fn main() {
    let s1 = String::from("hello");

    // Cara BURUK — terpaksa pulang ownership kalau nak guna lagi
    let s2 = pulangkan(s1);
    println!("{}", s2); // ✔

    // Cara yang lebih baik — guna borrowing (&)
    // lihat Bab 7!
}

fn pulangkan(s: String) -> String {
    println!("Dalam fungsi: {}", s);
    s  // pulangkan ownership — s tidak di-drop!
}

// Ini sangat verbose... bayangkan untuk 3 variable!
fn verbose(s1: String, s2: String, s3: String) -> (String, String, String) {
    // Kena return semua tiga untuk caller boleh guna semula
    (s1, s2, s3) // sangat terseksa!
}

// Penyelesaian yang betul — borrowing!
fn lebih_baik(s1: &str, s2: &str, s3: &str) {
    println!("{} {} {}", s1, s2, s3);
    // Caller tidak perlu ambil balik — kita hanya pinjam!
}
```

---

## Pola Ownership Biasa

```rust
fn main() {
    // Pola 1: Consume dan return (transform)
    let s = String::from("hello");
    let s = transform(s);          // s "lahir semula" dengan nilai baru
    println!("{}", s);             // "HELLO"

    // Pola 2: Borrow untuk baca
    let s2 = String::from("world");
    let panjang = kira_panjang(&s2); // pinjam, tidak ambil ownership
    println!("{} ada {} aksara", s2, panjang); // s2 masih sah!

    // Pola 3: Mutable borrow untuk ubah
    let mut s3 = String::from("hi");
    tambah_seru(&mut s3);           // pinjam untuk ubah
    println!("{}", s3);             // "hi!!!"  s3 masih sah!
}

fn transform(s: String) -> String {
    s.to_uppercase()  // consume s, return baru
}

fn kira_panjang(s: &str) -> usize {
    s.len()  // pinjam sahaja
}

fn tambah_seru(s: &mut String) {
    s.push_str("!!!");  // ubah melalui mutable reference
}
```

| Fungsi perlu… | Ambil parameter | Contoh |
|---|---|---|
| Baca sahaja | `&T` (atau `&str`, `&[T]`) | `fn papar(t: &[String])` |
| Ubah data caller | `&mut T` | `fn tambah(t: &mut Vec<String>, x: String)` |
| Simpan atau habiskan data | `T` (ambil ownership) | `fn simpan_pesanan(t: Vec<String>)` |

Inilah jawapan kepada [senario troli](#-senario-siapa-yang-kemas-meja) di awal bab.

---

# BAB 7: Borrow — Pinjam dengan & 📖

## Konsep Borrow

```text
OWNERSHIP = anda ada buku, anda bertanggungjawab.
BORROW    = anda pinjam buku dari perpustakaan.
            anda boleh BACA tapi perpustakaan masih pemiliknya.
            bila pinjaman habis, buku kembali ke perpustakaan.

let s = String::from("hello"); // s = owner
let r = &s;                    // r = borrow dari s
//      ↑
//  & = "reference to" = pinjam!
```

```rust
fn main() {
    let s1 = String::from("hello");
    let r1 = &s1;       // r1 pinjam s1
    let r2 = &s1;       // r2 pinjam s1 (boleh banyak &!)
    let r3 = &s1;       // r3 pinjam s1 (boleh banyak &!)

    println!("{} {} {}", r1, r2, r3); // ✔

    println!("{}", s1); // ✔ s1 masih owner dan sah!
    // r1, r2, r3 selesai (guna terakhir di println atas)

    // Guna dalam fungsi — terima &str: boleh terima &String DAN literal
    fn hitung_vokal(s: &str) -> usize {
        s.chars().filter(|c| "aeiouAEIOU".contains(*c)).count()
    }

    let vokal = hitung_vokal(&s1);
    println!("{} ada {} vokal", s1, vokal); // ✔ s1 masih sah!
}
```

> 💡 Kenapa `&str` dan bukan `&String`? `&str` terima kedua-dua `&String` dan string
> literal, jadi fungsi lebih fleksibel. Lihat [String vs &str](strings.md).

---

## Peraturan Borrow

```text
PERATURAN BORROW:

  Pada satu-satu masa, SAMA ADA:
    ┌──────────────────────────────────────┐
    │  Banyak & (shared/immutable borrow)  │
    │         ATAU                         │
    │  Tepat SATU &mut (mutable borrow)    │
    │  (tiada & lain boleh wujud serentak) │
    └──────────────────────────────────────┘

  DAN: reference tidak boleh hidup lebih lama daripada
       data yang dipinjam (lihat Bab 9).

KENAPA?
  Banyak pembaca  = OK (tiada siapa ubah data)
  Satu penulis    = OK (dia seorang yang pegang data)
  Pembaca + penulis serentak = BAHAYA
    (pembaca mungkin nampak data separuh diubah, atau
     data yang sudah dipindah ke tempat lain)
```

```rust
fn main() {
    let mut s = String::from("hello");

    // ✔ Banyak immutable borrow serentak — OK
    let r1 = &s;
    let r2 = &s;
    println!("{} {}", r1, r2); // r1, r2 selesai di sini

    // ✔ Selepas immutable borrow selesai, mutable borrow OK
    let r3 = &mut s;
    r3.push_str(" world");
    println!("{}", r3); // r3 selesai

    // ✔ Selepas mutable borrow selesai, boleh guna owner semula
    println!("{}", s);

    // ❌ TIDAK BOLEH — immutable + mutable serentak (E0502)
    // let r4 = &s;
    // let r5 = &mut s;  // ERROR! r4 masih aktif
    // println!("{} {}", r4, r5);
}
```

---

## Non-Lexical Lifetimes (NLL) — sejak Rust 2018

```rust
fn main() {
    let mut s = String::from("hello");

    let r1 = &s;          // immutable borrow mula
    println!("{}", r1);   // GUNA TERAKHIR r1 ← borrow berakhir di sini!
    // (bukan di hujung skop seperti Rust sebelum 2018)

    let r2 = &mut s;      // ✔ OK! r1 sudah selesai
    r2.push_str(" world");
    println!("{}", r2);

    // Inilah NLL (Non-Lexical Lifetimes):
    // borrow berakhir pada GUNA TERAKHIR, bukan pada hujung skop {}.
    // Diperkenalkan dengan edition 2018 (Rust 1.31); kini untuk semua edition.
}
```

---

## 🧠 Brain Teaser #4

Adakah kod ini compile?

```rust,compile_fail,E0502
fn main() {
    let mut v = vec![1, 2, 3];
    let r = &v[0]; // borrow elemen pertama

    v.push(4);     // cuba tambah elemen
    println!("{}", r); // guna r
}
```

<details>
<summary>👀 Jawapan</summary>

**Tidak compile!** (E0502)

Masalahnya halus: `v.push(4)` memerlukan `&mut v`. Tapi `r = &v[0]` masih pinjaman aktif ke dalam `v`.

```text
r = &v[0]   ← borrow immutable (ke dalam Vec)
v.push(4)   ← Vec perlu &mut self, dan mungkin REALLOCATE memori!
              Kalau reallocate, r akan tunjuk ke memori LAMA yang sudah dibebaskan!
println!(r) ← DANGLING REFERENCE! 💥
```

Rust cegah ini untuk lindungi anda daripada bug *iterator invalidation* yang biasa dalam C++.

**Penyelesaian:**
```rust
let mut v = vec![1, 2, 3];
let first = v[0]; // COPY nilai (i32 adalah Copy), bukan reference!
v.push(4);
println!("{}", first); // ✔ first adalah i32, bukan reference ke v
```

Atau:
```rust
let mut v = vec![1, 2, 3];
v.push(4);           // push dulu
let r = &v[0];       // borrow selepas push
println!("{}", r);   // ✔
```
</details>

---

# BAB 8: Mutable Borrow — &mut 🖊️

## &mut — Borrow untuk Ubah

```rust
fn main() {
    let mut s = String::from("hello");

    ubah(&mut s);           // hantar mutable reference
    println!("{}", s);      // "hello, world"  ← s berubah!

    // Mutable reference boleh UBAH nilai
    let mut x = 5;
    let rx = &mut x;
    *rx += 10;              // * = dereference — akses nilai sebenar
    println!("{}", x);      // 15

    // Ubah Vec melalui reference
    let mut v = vec![1, 2, 3];
    let rv = &mut v;
    rv.push(4);             // ubah melalui reference (auto-deref untuk method)
    println!("{:?}", v);    // [1, 2, 3, 4]
}

fn ubah(s: &mut String) {
    s.push_str(", world");  // ubah data melalui reference
}
```

---

## Hanya SATU &mut pada Satu Masa

```rust
fn main() {
    let mut s = String::from("hello");

    // ✔ Satu &mut — OK
    let r1 = &mut s;
    println!("{}", r1);  // r1 selesai

    // ✔ &mut baru selepas yang lama selesai — OK
    let r2 = &mut s;
    println!("{}", r2);

    // ❌ DUA &mut serentak — ERROR E0499!
    // let r3 = &mut s;
    // let r4 = &mut s;
    // println!("{} {}", r3, r4);

    // ❌ & dan &mut serentak — ERROR E0502!
    // let r5 = &s;
    // let r6 = &mut s;
    // println!("{} {}", r5, r6);
}
```

---

## Kenapa Hanya Satu &mut?

Peraturan ini penting walaupun program anda **hanya ada satu thread**. Bayangkan Rust
benarkan dua `&mut` ke `Vec` yang sama:

```text
let mut troli = vec!["beras", "gula"];   // kapasiti, katakan, 2

let a = &mut troli;        // a tunjuk ke Vec
let b = &mut troli;        // (andaikan dibenarkan) b juga tunjuk ke Vec

let pertama = &b[0];       // pertama tunjuk ke elemen dalam buffer heap
a.push("tepung");          // buffer penuh → Vec ALLOCATE buffer baru,
                           // salin elemen, BEBASKAN buffer lama
println!("{pertama}");     // pertama tunjuk ke buffer LAMA yang sudah bebas 💥

Dengan satu &mut sahaja, keadaan ini mustahil: selagi `a` boleh
mengubah troli, tiada reference lain ke troli boleh wujud.
```

Rust panggil prinsip ini **aliasing XOR mutation**: data boleh *dikongsi* (banyak `&`)
**atau** *diubah* (satu `&mut`), tetapi tidak kedua-duanya pada masa yang sama.

- Ini semakan **masa compile**. Tiada lock, tiada thread yang "menunggu giliran":
  compiler terus tolak program yang melanggar.
- Prinsip yang sama juga yang membuatkan kod berbilang thread selamat (tiada *data
  race*). Untuk berkongsi data yang boleh diubah antara thread, anda perlukan alat
  runtime seperti `Mutex`. Lihat [Multithreading](multithreading.md) dan
  [Data Race Detection › Send & Sync](data_race_detection.md#bab-1-garanti-compiler--send--sync-).

---

# BAB 9: Dangling Reference 💀

## Apa Itu Dangling Reference?

```text
Dangling Reference = reference yang tunjuk ke memori yang SUDAH BEBAS.

Dalam C++:
  int* p;
  {
      int x = 5;
      p = &x;         // p tunjuk ke x
  }                   // x dimusnahkan di sini!
  *p = 10;            // 💥 undefined behaviour — p tunjuk ke sampah!

Rust CEGAH ini semasa compile.
Tidak boleh ada dangling reference dalam safe Rust.
```

---

## Contoh Dangling — Rust Tangkap!

```rust
// ❌ TIDAK COMPILE — dangling reference (lihat E0106/E0515 di bahagian ❓)
// fn buat_dangling() -> &String {
//     let s = String::from("hello");
//     &s   // return reference ke s
// }        // ← s di-DROP di sini! Reference tunjuk ke TIADA!

// ✔ Betul — return owned String
fn buat_string() -> String {
    let s = String::from("hello");
    s  // move ownership keluar — s tidak di-drop!
}

// ✔ Betul — reference datang dari luar, jadi data itu hidup lebih lama
fn panjang(s: &str) -> usize {
    s.len()
}

fn main() {
    let s = buat_string();
    println!("{}", s);

    let p = panjang(&s);
    println!("{}", p);
}
```

---

## Dangling dengan Skop

```rust,compile_fail,E0597
fn main() {
    let r;
    {
        let x = 5;
        r = &x;     // r pinjam x…
    }               // …tetapi x di-drop di sini
    println!("{r}"); // ERROR E0597: r cuba guna x yang sudah tiada
}
```

> 🔍 **Perhatian:** kalau baris `println!` itu dibuang, kod ini **compile**! Sebabnya
> NLL: pinjaman `r` hanya dikira hidup sehingga guna terakhir. Tanpa guna selepas
> blok, tiada dangling yang berlaku. Ralat hanya muncul bila reference benar-benar
> diguna selepas data mati. Output penuh compiler ada di
> [Error 5](#error-5-e0597--x-does-not-live-long-enough).

```rust
fn main() {
    // ✔ Betul — r dan x dalam skop yang sama
    let x = 5;
    let r = &x;
    println!("{}", r); // ✔ x masih hidup
}
```

---

## Visualisasi Lifetime

```text
fn main() {            ← skop main mula
    let r;             ← r lahir (tapi tiada nilai lagi)
    {
        let x = 5;     ← x lahir
        r = &x;        ← r cuba tunjuk ke x
    }                  ← x MATI di sini!
    println!("{}", r); ← r cuba guna memori yang dah mati!
                          COMPILER: TIDAK BOLEH! 🛑
}

Lifetime r:  ├─────────────────────────────────────────┤
Lifetime x:       ├──────────┤
                  ↑          ↑
                  x lahir    x mati

r cuba hidup lebih lama dari x = DANGLING!
Rust tangkap ini semasa compile, bukan runtime.
```

Menulis lifetime secara eksplisit (`'a`) dibincang dalam
[References & Lifetimes](references_lifetimes.md#bab-4-lifetime-annotations-asas-).

---

## Contoh Praktikal: Iterator Invalidation

```rust
fn main() {
    let mut v = vec![1, 2, 3, 4, 5];

    // ✔ OK — iterate immutably
    for x in &v {
        println!("{}", x);
    }

    // ❌ TIDAK BOLEH — ubah sambil iterate (E0502)
    // for x in &v {
    //     if *x == 3 {
    //         v.push(10); // ERROR! v sedang dipinjam oleh for loop
    //     }
    // }

    // ✔ Penyelesaian — kumpul dulu, kemudian ubah
    let tambah: Vec<i32> = v.iter()
        .filter(|&&x| x == 3)
        .map(|&x| x + 10)
        .collect();

    v.extend(tambah);
    println!("{:?}", v); // [1, 2, 3, 4, 5, 13]
}
```

---

# 🔬 Di Bawah Tabir: Apa Compiler Sebenarnya Buat

Semua peraturan di atas dikuatkuasakan oleh compiler. Inilah yang berlaku, dan bila:

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Semak setiap move: guna nilai selepas di-move → ralat E0382 |
| **Masa compile** | *Borrow checker* semak setiap `&`/`&mut` sebagai "pinjaman" yang hidup dari dicipta hingga guna terakhir. Pinjaman yang bercanggah → ralat |
| **Masa compile** | Tentukan di mana `drop` perlu dipanggil untuk setiap owner yang masih sah |
| **Masa runtime** | Move dan Copy = salin bit bahagian stack (selalunya dibuang terus oleh optimizer) |
| **Masa runtime** | Panggil `drop` di hujung skop: contohnya `String` bebaskan buffer heap-nya |
| **Masa runtime** | Reference = pointer biasa. **Tiada** kiraan rujukan, **tiada** GC |

Butiran yang patut anda tahu:

1. **Move bukan operasi khas.** `let s2 = s1;` hanya salin 24 bait (ptr, len, cap) dan
   compiler tandakan `s1` sebagai tidak sah. Tiada kod runtime yang "padam" `s1`.
   Pendalaman: [Move vs Copy › Di Sebalik Tabir](move_vs_copy.md#bab-4-apa-yang-berlaku-di-sebalik-tabir-).
2. **Drop flag.** Kalau move berlaku dalam cabang (`if`), compiler tak tahu semasa
   compile sama ada nilai masih perlu di-drop. Ia simpan satu "drop flag" kecil dalam
   stack dan semak flag itu di hujung skop.
3. **Borrow checker berjalan atas MIR**, perwakilan dalaman compiler yang lebih ringkas
   daripada kod sumber. Itulah yang membolehkan NLL: compiler nampak tepat di mana
   setiap reference kali terakhir digunakan.
4. **Implikasi prestasi:**
   - Move dan Copy berkos `size_of::<T>()` bait. Untuk `String`, itu 24 bait, tak kira
     sepanjang mana teksnya.
   - Move struct yang sangat besar (contohnya `[u8; 1_000_000]`) bermakna salin 1 MB.
     Kalau itu berlaku dalam *hot path*, letak data dalam `Box` supaya yang dipindah
     hanya pointer.
   - `clone()` pada `String`/`Vec` = allocate baru + salin semua kandungan.

---

# 🧪 Dari Salah ke Betul: 5 Error Ownership Paling Biasa

Setiap output di bawah ialah **output sebenar** `cargo build` dengan rustc 1.100.1 dan
edition 2024 (pada Windows, laluan dipapar sebagai `src\main.rs`). Cara membaca:

```text
error[E0382]: borrow of moved value: `nama`   ← kod ralat + ringkasan
 --> src/main.rs:8:32                          ← fail:baris:lajur
  |
7 |     simpan(nama);
  |            ---- value moved here           ← garis "-" = punca / konteks
8 |     println!("…{nama}!");
  |                 ^^^^ value borrowed here…  ← garis "^" = tempat ralat
```

Baca dari **bawah ke atas**: `^^^` tunjuk di mana ralat dikesan, garis `---` di atasnya
tunjuk kenapa. Untuk penerangan penuh mana-mana kod: `rustc --explain E0382`.

## Error 1: E0382 — borrow of moved value

```rust,compile_fail,E0382
fn simpan(nama: String) {
    println!("Simpan {nama} ke pangkalan data");
}

fn main() {
    let nama = String::from("Aminah");
    simpan(nama);
    println!("Selamat datang, {nama}!");
}
```

```text
error[E0382]: borrow of moved value: `nama`
 --> src/main.rs:8:32
  |
6 |     let nama = String::from("Aminah");
  |         ---- move occurs because `nama` has type `String`, which does not implement the `Copy` trait
7 |     simpan(nama);
  |            ---- value moved here
8 |     println!("Selamat datang, {nama}!");
  |                                ^^^^ value borrowed here after move
  |
note: consider changing this parameter type in function `simpan` to borrow instead if owning the value isn't necessary
 --> src/main.rs:1:17
  |
1 | fn simpan(nama: String) {
  |    ------       ^^^^^^ this parameter takes ownership of the value
  |    |
  |    in this function
help: consider cloning the value if the performance cost is acceptable
  |
7 |     simpan(nama.clone());
  |                ++++++++
```

**Kenapa:** `simpan` ambil `String` (ownership). Selepas panggilan, `nama` sudah milik
fungsi itu, dan sudah di-drop di hujung fungsi.

**Compiler beri dua cadangan.** Yang pertama (`note`) biasanya lebih baik: kalau `simpan`
hanya membaca, ia patut pinjam.

```rust
fn simpan(nama: &str) {
    println!("Simpan {nama} ke pangkalan data");
}

fn main() {
    let nama = String::from("Aminah");
    simpan(&nama);
    println!("Selamat datang, {nama}!");
}
```

**Prinsip:** fungsi yang hanya membaca patut ambil `&T`/`&str`. Guna `.clone()` hanya
bila fungsi benar-benar perlukan salinan sendiri.

## Error 2: E0502 — mutable borrow semasa immutable borrow masih aktif

```rust,compile_fail,E0502
fn main() {
    let mut senarai = vec![String::from("beras"), String::from("gula")];
    let pertama = &senarai[0];
    senarai.push(String::from("tepung"));
    println!("Item pertama: {pertama}");
}
```

```text
error[E0502]: cannot borrow `senarai` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:5
  |
3 |     let pertama = &senarai[0];
  |                    ------- immutable borrow occurs here
4 |     senarai.push(String::from("tepung"));
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
5 |     println!("Item pertama: {pertama}");
  |                              ------- immutable borrow later used here
```

**Kenapa:** tiga baris ralat ini menceritakan kisah lengkap: pinjaman dibuat (baris 3),
pinjaman bercanggah (baris 4), pinjaman pertama masih diguna (baris 5). `push` boleh
pindahkan buffer, jadi `pertama` mungkin jadi dangling.

```rust
fn main() {
    let mut senarai = vec![String::from("beras"), String::from("gula")];
    senarai.push(String::from("tepung"));  // ubah DULU
    let pertama = &senarai[0];             // pinjam SELEPAS itu
    println!("Item pertama: {pertama}");
}
```

**Prinsip:** susun kod supaya fasa "ubah" dan fasa "baca" tidak bertindih.

## Error 3: E0499 — dua `&mut` serentak

```rust,compile_fail,E0499
fn main() {
    let mut baki = 100;
    let a = &mut baki;
    let b = &mut baki;
    *a -= 30;
    *b -= 50;
    println!("{baki}");
}
```

```text
error[E0499]: cannot borrow `baki` as mutable more than once at a time
 --> src/main.rs:4:13
  |
3 |     let a = &mut baki;
  |             --------- first mutable borrow occurs here
4 |     let b = &mut baki;
  |             ^^^^^^^^^ second mutable borrow occurs here
5 |     *a -= 30;
  |     -------- first borrow later used here
```

```rust
fn main() {
    let mut baki = 100;
    {
        let a = &mut baki;
        *a -= 30;
    } // pinjaman a tamat
    let b = &mut baki;
    *b -= 50;
    println!("{baki}"); // 20
}
```

Blok `{ }` itu menjelaskan niat, tetapi tidak wajib di sini: tanpa blok pun pinjaman `a` tamat selepas
`*a -= 30;`, iaitu guna terakhirnya.

**Prinsip:** satu penulis pada satu masa. Selalunya anda tak perlukan dua reference
langsung: tulis `baki -= 30; baki -= 50;` terus.

## Error 4: E0505 — move semasa masih dipinjam

```rust,compile_fail,E0505
fn main() {
    let nama = String::from("Ali");
    let r = &nama;
    let dipindah = nama;
    println!("{r} {dipindah}");
}
```

```text
error[E0505]: cannot move out of `nama` because it is borrowed
 --> src/main.rs:4:20
  |
2 |     let nama = String::from("Ali");
  |         ---- binding `nama` declared here
3 |     let r = &nama;
  |             ----- borrow of `nama` occurs here
4 |     let dipindah = nama;
  |                    ^^^^ move out of `nama` occurs here
5 |     println!("{r} {dipindah}");
  |                - borrow later used here
  |
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let r = &nama.clone();
  |                  ++++++++
```

**Kenapa:** anda tak boleh serah kunci kereta (move) sementara orang lain masih naik
kereta itu (borrow).

```rust
fn main() {
    let nama = String::from("Ali");
    let r = &nama;
    println!("{r}");      // guna pinjaman sampai habis…
    let dipindah = nama;  // …kemudian baru move
    println!("{dipindah}");
}
```

**Prinsip:** pinjaman mesti tamat sebelum owner boleh di-move.

## Error 5: E0597 — `x` does not live long enough

Kod: lihat [Dangling dengan Skop](#dangling-dengan-skop) di Bab 9.

```text
error[E0597]: `x` does not live long enough
 --> src/main.rs:5:13
  |
4 |         let x = 5;
  |             - binding `x` declared here
5 |         r = &x;
  |             ^^ borrowed value does not live long enough
6 |     }
  |     - `x` dropped here while still borrowed
7 |     println!("{r}");
  |                - borrow later used here
```

**Prinsip:** data mesti hidup sekurang-kurangnya selama reference ke atasnya. Alihkan
data ke skop yang lebih luas, atau pindahkan ownership (contohnya pulangkan `String`
dan bukan `&String`).

## Lima Soalan Sebelum Menulis `.clone()`

Lima ralat di atas berkongsi satu cara fikir. Bila borrow checker menolak kod anda, tanya mengikut
urutan ini:

| # | Soalan | Di mana jawapannya | Tindakan biasa |
|---|---|---|---|
| 1 | Siapa **owner** data ini? | Baris `let` atau parameter yang memegang nilai itu | Fungsi hanya membaca? Ambil `&T` (Error 1) |
| 2 | Siapa yang sedang **meminjam**? | Baris ralat `borrow occurs here` | Kenal pasti dua pihak yang bercanggah |
| 3 | Pinjaman itu **masih digunakan**? | Baris ralat `later used here` | Kalau tiada guna selepas itu, pinjaman sudah tamat |
| 4 | Boleh **tamatkan lebih awal**? | Guna terakhir pinjaman itu | Baca dahulu, atau ambil nilai `Copy` seperti `len()` |
| 5 | Boleh **susun semula**, atau pindahkan ownership? | Urutan baris dan skop | Ubah dahulu, pinjam kemudian (Error 2) |

Kalau selepas soalan 5 anda masih perlukan **dua nilai yang bebas**, `.clone()` ialah jawapan yang betul.

Cuba pada kod ini:

```rust,compile_fail,E0502
fn main() {
    let mut status = String::from("Draf");
    let asal = &status;
    status.push_str(" (disemak)");
    println!("{asal} → {status}");
}
```

```text
error[E0502]: cannot borrow `status` as mutable because it is also borrowed as immutable
 --> src/main.rs:4:5
  |
3 |     let asal = &status;
  |                ------- immutable borrow occurs here
4 |     status.push_str(" (disemak)");
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
5 |     println!("{asal} → {status}");
  |                ---- immutable borrow later used here
```

Ada tiga pembetulan yang compile, tetapi maksudnya **tidak sama**:

```rust
fn main() {
    // A: baca dahulu, kemudian ubah
    let mut status = String::from("Draf");
    let asal = &status;
    println!("A: {asal}"); // guna terakhir: pinjaman tamat
    status.push_str(" (disemak)");

    // B: ubah dahulu, kemudian pinjam
    let mut status = String::from("Draf");
    status.push_str(" (disemak)");
    let asal = &status;
    println!("B: {asal}");

    // C: simpan salinan nilai lama
    let mut status = String::from("Draf");
    let asal = status.clone();
    status.push_str(" (disemak)");
    println!("C: {asal} → {status}");
}
```

```text
A: Draf
B: Draf (disemak)
C: Draf → Draf (disemak)
```

- **A** betul kalau anda hanya perlukan nilai **lama**, dan boleh menggunakannya sebelum perubahan.
- **B** betul kalau anda hanya perlukan nilai **baharu**. Perhatikan: nama `asal` kini menipu. Kod itu
  compile, tetapi mencetak nilai yang salah kalau anda mahukan yang lama.
- **C** betul kalau kedua-dua nilai diperlukan **serentak selepas** perubahan. Di sini clone bukan jalan
  pintas: program memang memerlukan dua teks.

Jadi compiler membuktikan kod itu **selamat**, bukan bahawa ia mencetak apa yang anda maksudkan. Selepas
membetulkan ralat pinjaman, semak outputnya juga.

> ⚠️ **Soalan 3 ada satu pengecualian.** `&T` biasa tamat pada guna terakhirnya. Tetapi nilai yang
> memegang pinjaman **dan** ada kod `Drop`, seperti `RefMut` dan `MutexGuard`, memegangnya sehingga
> nilai itu di-drop, biasanya di hujung skop. Di situlah blok `{ }` atau `drop(x)` benar-benar
> diperlukan: [Interior Mutability › Pinjaman yang Hidup Terlalu Lama](interior_mutability.md#bab-3-pinjaman-yang-hidup-terlalu-lama-).

Clone dalam gelung, atau pada data besar? Teruskan dengan
[carta keputusan Clone vs Alternatif](clone_vs_alternatives.md#bab-9-decision-flowchart-).

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …tambah `.clone()` setiap kali borrow checker merungut | Compile dan betul, tetapi setiap clone = alokasi + salinan. Dalam loop, ini boleh jadi bottleneck | Ubah tandatangan fungsi kepada `&T`. Lihat [Clone vs Alternatif](clone_vs_alternatives.md) |
| …buat fungsi ambil `String` walaupun hanya membaca | Caller terpaksa clone atau hilang ownership | Ambil `&str` |
| …ikut cadangan compiler untuk E0106 secara membuta tuli | Lihat di bawah: ralat berpindah ke E0515 | Pulangkan nilai owned |
| …balut semua dalam `Rc<RefCell<T>>` supaya "senang" | Compile, tetapi semakan pindah ke runtime: ada kos kiraan rujukan dan boleh **panic** semasa runtime | Guna hanya bila benar-benar perlu banyak owner. Lihat [Smart Pointers](smart_pointers.md) |
| …pindahkan struct 1 MB berkali-kali | Setiap move = salin 1 MB | `Box` data besar, atau pinjam |

<details>
<summary>🔎 Perangkap E0106 → E0515: bila cadangan compiler bukan jawapannya</summary>

Fungsi ini cuba pulangkan reference ke `String` yang baru dicipta di dalamnya:

```rust,compile_fail,E0106
fn nama_penuh(depan: &str, belakang: &str) -> &String {
    let penuh = format!("{depan} {belakang}");
    &penuh
}

fn main() {
    println!("{}", nama_penuh("Siti", "Aisyah"));
}
```

```text
error[E0106]: missing lifetime specifier
 --> src/main.rs:1:47
  |
1 | fn nama_penuh(depan: &str, belakang: &str) -> &String {
  |                      ----            ----     ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but the signature does not say whether it is borrowed from `depan` or `belakang`
help: consider introducing a named lifetime parameter
  |
1 | fn nama_penuh<'a>(depan: &'a str, belakang: &'a str) -> &'a String {
  |              ++++         ++                 ++          ++
```

Ikut cadangan itu, dan anda dapat ralat **baharu**:

```rust,compile_fail,E0515
fn nama_penuh<'a>(depan: &'a str, belakang: &'a str) -> &'a String {
    let penuh = format!("{depan} {belakang}");
    &penuh
}

fn main() {
    println!("{}", nama_penuh("Siti", "Aisyah"));
}
```

```text
error[E0515]: cannot return reference to local variable `penuh`
 --> src/main.rs:3:5
  |
3 |     &penuh
  |     ^^^^^^ returns a reference to data owned by the current function
```

**Pengajaran:** compiler hanya nampak "jenis pulangan ada reference tanpa lifetime".
Masalah sebenar ialah *reka bentuk*: `penuh` dicipta dalam fungsi, jadi ia mati di
hujung fungsi. Tiada lifetime yang boleh selamatkannya. Pulangkan ownership:

```rust
fn nama_penuh(depan: &str, belakang: &str) -> String {
    format!("{depan} {belakang}")
}

fn main() {
    println!("{}", nama_penuh("Siti", "Aisyah"));
}
```
</details>

---

# 🏗️ Makmal: Sistem Inventori Kedai

> 🎯 **Objektif:** pilih jenis *receiver* (`&self`, `&mut self`) dan jenis pulangan
> (`&T`, `T`, `Option<&T>`, `Option<T>`) yang betul untuk setiap operasi, dan terangkan
> kenapa.

**Kod permulaan.** Kod ini compile (setiap `todo!()` ialah tempat kosong yang anda isi),
tetapi akan *panic* bila dijalankan sehingga semua `todo!()` diganti.

```rust
use std::collections::HashMap;

/// Wang disimpan dalam SEN (integer), bukan f64. Lihat bab Currency Handling.
fn rm(sen: u64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

#[derive(Debug, Clone)]
struct Produk {
    id:        u32,
    nama:      String,
    harga_sen: u64,
    stok:      u32,
    kategori:  String,
}

impl Produk {
    fn baru(id: u32, nama: &str, harga_sen: u64, stok: u32, kategori: &str) -> Self {
        Produk { id, nama: nama.into(), harga_sen, stok, kategori: kategori.into() }
    }

    fn ringkasan(&self) -> String {
        format!("[{}] {} — {} (stok: {})", self.id, self.nama, rm(self.harga_sen), self.stok)
    }

    fn nilai_stok(&self) -> u64 {
        self.harga_sen * self.stok as u64
    }
}

struct Inventori {
    produk: HashMap<u32, Produk>,
    id_seterusnya: u32,
}

impl Inventori {
    fn baru() -> Self {
        Inventori { produk: HashMap::new(), id_seterusnya: 1 }
    }

    // Tugasan 1
    fn tambah(&mut self, nama: &str, harga_sen: u64, stok: u32, kategori: &str) -> u32 {
        todo!()
    }

    // Tugasan 2
    fn cari(&self, id: u32) -> Option<&Produk> {
        todo!()
    }

    // Tugasan 3
    fn kemaskini_stok(&mut self, id: u32, stok_baru: u32) -> bool {
        todo!()
    }

    // Tugasan 4
    fn buang(&mut self, id: u32) -> Option<Produk> {
        todo!()
    }

    // Tugasan 5
    fn ikut_kategori(&self, kategori: &str) -> Vec<&Produk> {
        todo!()
    }

    // Tugasan 6
    fn nilai_total(&self) -> u64 {
        todo!()
    }
}

fn main() {
    let mut inv = Inventori::baru();
    let beras  = inv.tambah("Beras 5kg", 1290,  50, "Makanan");
    let minyak = inv.tambah("Minyak 1L",  650,  30, "Makanan");
    let sabun  = inv.tambah("Sabun Mandi", 250, 100, "Kebersihan");
    let pensil = inv.tambah("Pensil 2B",  120, 200, "Alat Tulis");

    if let Some(p) = inv.cari(beras) {
        println!("Jumpa: {}", p.ringkasan());
    }
    inv.kemaskini_stok(sabun, 150);
    if let Some(produk) = inv.buang(pensil) {
        println!("Dibuang: {}", produk.nama);
    }
    for p in inv.ikut_kategori("Makanan") {
        println!("{}", p.ringkasan());
    }
    let _ = minyak;
    println!("Nilai inventori: {}", rm(inv.nilai_total()));
}
```

**Tugasan:**

1. `tambah`: cipta `Produk`, masukkan ke dalam `HashMap`, cetak
   `  ✔ Tambah: <nama> (ID: <id>)`, pulangkan id baru. Selepas `insert`, siapa owner
   `Produk` itu?
2. `cari`: pulangkan **pinjaman**. Kenapa `Option<&Produk>` dan bukan `Option<Produk>`?
3. `kemaskini_stok`: guna `get_mut`, cetak `  ✔ Stok <nama>: <lama> → <baru>`.
   Pulangkan `false` jika id tiada.
4. `buang`: pindahkan produk **keluar** daripada inventori kepada caller.
5. `ikut_kategori`: pulangkan `Vec` pinjaman, disusun ikut id (susunan `HashMap` tidak
   tetap).
6. `nilai_total`: jumlah `nilai_stok()` semua produk.
7. **Bonus:** tulis sendiri `termahal`, yang mencari produk dengan harga tertinggi. Tentukan
   receiver dan jenis pulangannya. Kemudian tulis struct `Transaksi` yang **memegang**
   `&mut Inventori`, dengan method `jual`.

**Tingkah laku dijangka.** Bila semua `todo!()` diganti dengan betul, `main` di atas
mencetak (output sebenar):

```text
  ✔ Tambah: Beras 5kg (ID: 1)
  ✔ Tambah: Minyak 1L (ID: 2)
  ✔ Tambah: Sabun Mandi (ID: 3)
  ✔ Tambah: Pensil 2B (ID: 4)
Jumpa: [1] Beras 5kg — RM12.90 (stok: 50)
  ✔ Stok Sabun Mandi: 100 → 150
Dibuang: Pensil 2B
[1] Beras 5kg — RM12.90 (stok: 50)
[2] Minyak 1L — RM6.50 (stok: 30)
Nilai inventori: RM1215.00
```

<details>
<summary>💡 Petunjuk</summary>

- `HashMap::insert(k, v)` ambil `v` mengikut nilai: itu satu **move**.
- `HashMap::get(&k)` pulangkan `Option<&V>`, `get_mut(&k)` pulangkan `Option<&mut V>`,
  `remove(&k)` pulangkan `Option<V>`. Perhatikan jenis pulangan setiap satu: ia sudah
  menjawab soalan ownership untuk anda.
- `self.produk.values()` beri iterator `&Produk`. `.filter(...).collect()` ke
  `Vec<&Produk>`, kemudian `sort_by_key(|p| p.id)`.
- Wang dalam sen: `u64`. Jangan guna `f64` untuk wang.
</details>

<details>
<summary>✅ Penyelesaian penuh (termasuk bonus Transaksi)</summary>

```rust
use std::collections::HashMap;

// ─── Types ────────────────────────────────────────────────────

/// Wang disimpan dalam SEN (integer), bukan f64.
/// Sebab: lihat bab Currency Handling.
fn rm(sen: u64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

#[derive(Debug, Clone)]
struct Produk {
    id:        u32,
    nama:      String,
    harga_sen: u64,
    stok:      u32,
    kategori:  String,
}

impl Produk {
    fn baru(id: u32, nama: &str, harga_sen: u64, stok: u32, kategori: &str) -> Self {
        Produk {
            id,
            nama:     nama.into(),    // &str → String (Produk kini OWNER teks ini)
            harga_sen,
            stok,
            kategori: kategori.into(),
        }
    }

    // &self — baca sahaja, tidak ambil ownership
    fn ringkasan(&self) -> String {
        format!("[{}] {} — {} (stok: {})", self.id, self.nama, rm(self.harga_sen), self.stok)
    }

    // Pulangkan u64 (Copy) — tiada isu ownership
    fn nilai_stok(&self) -> u64 {
        self.harga_sen * self.stok as u64
    }
}

// ─── Inventori ────────────────────────────────────────────────

struct Inventori {
    produk: HashMap<u32, Produk>,
    id_seterusnya: u32,
}

impl Inventori {
    fn baru() -> Self {
        Inventori { produk: HashMap::new(), id_seterusnya: 1 }
    }

    // &mut self — ubah inventori
    fn tambah(&mut self, nama: &str, harga_sen: u64, stok: u32, kategori: &str) -> u32 {
        let id = self.id_seterusnya;
        self.id_seterusnya += 1;
        let p = Produk::baru(id, nama, harga_sen, stok, kategori);
        self.produk.insert(id, p); // p MOVED ke dalam HashMap
        println!("  ✔ Tambah: {} (ID: {})", nama, id);
        id // u32 ialah Copy
    }

    // &self — pulangkan PINJAMAN ke produk, bukan salinan
    fn cari(&self, id: u32) -> Option<&Produk> {
        self.produk.get(&id)
    }

    // &mut self — ubah stok melalui &mut Produk
    fn kemaskini_stok(&mut self, id: u32, stok_baru: u32) -> bool {
        match self.produk.get_mut(&id) {
            Some(p) => {
                println!("  ✔ Stok {}: {} → {}", p.nama, p.stok, stok_baru);
                p.stok = stok_baru;
                true
            }
            None => {
                println!("  ✘ ID {} tidak dijumpai", id);
                false
            }
        }
    }

    // &mut self — MOVE produk KELUAR dari HashMap kepada caller
    fn buang(&mut self, id: u32) -> Option<Produk> {
        self.produk.remove(&id)
    }

    // &self — Vec pinjaman; data kekal dalam self.produk
    fn ikut_kategori(&self, kategori: &str) -> Vec<&Produk> {
        let mut senarai: Vec<&Produk> = self.produk.values()
            .filter(|p| p.kategori == kategori)
            .collect();
        senarai.sort_by_key(|p| p.id); // HashMap tiada susunan tetap
        senarai
    }

    // &self — kira, pulangkan u64 (Copy)
    fn nilai_total(&self) -> u64 {
        self.produk.values().map(|p| p.nilai_stok()).sum()
    }

    // &self — CLONE: caller dapat salinan bebas (mahal, guna bila perlu)
    fn eksport_semua(&self) -> Vec<Produk> {
        self.produk.values().cloned().collect()
    }
}

// ─── Bonus: struct yang MEMEGANG pinjaman ─────────────────────
// 'a ialah lifetime: "Transaksi tidak boleh hidup lebih lama daripada
// Inventori yang dipinjamnya". Diterangkan penuh dalam bab
// References & Lifetimes (Bab 6). Buat masa ini, baca sahaja maksudnya.

struct Transaksi<'a> {
    inventori: &'a mut Inventori, // mutable borrow disimpan dalam struct
    rekod: Vec<String>,
}

impl<'a> Transaksi<'a> {
    fn baru(inventori: &'a mut Inventori) -> Self {
        Transaksi { inventori, rekod: Vec::new() }
    }

    fn jual(&mut self, id: u32, kuantiti: u32) -> bool {
        match self.inventori.produk.get_mut(&id) {
            Some(p) if p.stok >= kuantiti => {
                p.stok -= kuantiti;
                let mesej = format!("JUAL: {} x{} @ {}", p.nama, kuantiti, rm(p.harga_sen));
                println!("  ✔ {}", mesej);
                self.rekod.push(mesej); // mesej MOVED ke dalam Vec (tiada clone perlu)
                true
            }
            Some(p) => {
                println!("  ✘ Stok {} tidak cukup (ada: {}, minta: {})", p.nama, p.stok, kuantiti);
                false
            }
            None => {
                println!("  ✘ Produk ID {} tidak dijumpai", id);
                false
            }
        }
    }

    // Pulangkan slice pinjaman, bukan Vec baru
    fn rekod(&self) -> &[String] {
        &self.rekod
    }
}

// ─── Main ──────────────────────────────────────────────────────

fn main() {
    let mut inv = Inventori::baru();

    println!("=== Tambah Produk ===");
    let beras  = inv.tambah("Beras 5kg",    1290,  50, "Makanan");
    let minyak = inv.tambah("Minyak 1L",     650,  30, "Makanan");
    let sabun  = inv.tambah("Sabun Mandi",   250, 100, "Kebersihan");
    let pensil = inv.tambah("Pensil 2B",     120, 200, "Alat Tulis");

    println!("\n=== Cari (borrow) ===");
    if let Some(p) = inv.cari(beras) {
        println!("  Jumpa: {}", p.ringkasan());
    }

    println!("\n=== Kemaskini stok (&mut) ===");
    inv.kemaskini_stok(sabun, 150);

    println!("\n=== Buang (move keluar) ===");
    if let Some(produk) = inv.buang(pensil) {
        // `produk` kini milik kita sepenuhnya
        println!("  Dibuang: {} (nilai stok {})", produk.nama, rm(produk.nilai_stok()));
    } // `produk` di-drop di sini

    println!("\n=== Kategori Makanan (Vec<&Produk>) ===");
    for p in inv.ikut_kategori("Makanan") {
        println!("  {}", p.ringkasan());
    }

    println!("\n=== Transaksi (struct pegang &mut) ===");
    {
        let mut tx = Transaksi::baru(&mut inv);
        tx.jual(beras, 5);
        tx.jual(minyak, 10);
        tx.jual(minyak, 30);
        println!("  Rekod: {} transaksi", tx.rekod().len());
    } // tx di-drop → pinjaman &mut inv tamat

    println!("\n=== Eksport (clone) ===");
    let salinan = inv.eksport_semua();
    println!("  {} produk disalin", salinan.len());

    println!("\nNilai inventori: {}", rm(inv.nilai_total()));
}
```

**Output penyelesaian penuh** (`main` yang lebih panjang ini juga menjual melalui
`Transaksi`, jadi nilai akhirnya berbeza):

```text
=== Tambah Produk ===
  ✔ Tambah: Beras 5kg (ID: 1)
  ✔ Tambah: Minyak 1L (ID: 2)
  ✔ Tambah: Sabun Mandi (ID: 3)
  ✔ Tambah: Pensil 2B (ID: 4)

=== Cari (borrow) ===
  Jumpa: [1] Beras 5kg — RM12.90 (stok: 50)

=== Kemaskini stok (&mut) ===
  ✔ Stok Sabun Mandi: 100 → 150

=== Buang (move keluar) ===
  Dibuang: Pensil 2B (nilai stok RM240.00)

=== Kategori Makanan (Vec<&Produk>) ===
  [1] Beras 5kg — RM12.90 (stok: 50)
  [2] Minyak 1L — RM6.50 (stok: 30)

=== Transaksi (struct pegang &mut) ===
  ✔ JUAL: Beras 5kg x5 @ RM12.90
  ✔ JUAL: Minyak 1L x10 @ RM6.50
  ✘ Stok Minyak 1L tidak cukup (ada: 20, minta: 30)
  Rekod: 2 transaksi

=== Eksport (clone) ===
  3 produk disalin

Nilai inventori: RM1085.50
```

**Jawapan soalan tugasan:**

1. Selepas `insert`, `HashMap` (dalam `self.produk`) ialah owner `Produk`.
2. `Option<Produk>` bermaksud memindahkan produk keluar dari inventori (atau clone).
   Caller hanya mahu melihat, jadi pinjaman cukup dan tiada kos.
3. Bonus `termahal`: `&self` (baca sahaja), pulangkan `Option<&Produk>` (mungkin
   inventori kosong; pinjam, bukan salin):
   `self.produk.values().max_by_key(|p| p.harga_sen)`.
</details>

---

## 🏆 Cabaran Akhir

Gabungkan ownership dengan apa yang anda tahu setakat ini. Gunakan compiler sebagai guru
pertama anda, dan jawapan di bawah sebagai yang kedua.

1. **Text Buffer:** struct dengan `String` dalaman. Method `tambah(&mut self, &str)`,
   `panjang(&self) -> usize`, dan `selesai(self) -> String` yang *menghabiskan* buffer
   dan pulangkan teksnya. Cuba guna buffer selepas `selesai()`: apa kata compiler?
2. **Stack Calculator:** `Vec<f64>` sebagai stack. `push`, `pop` (pulangkan
   `Option<f64>`), dan operasi `+ - * /` yang pop dua nilai dan push hasilnya.
3. **Cache:** `HashMap<String, Vec<u8>>` dengan `dapat(&self, kunci: &str) ->
   Option<&[u8]>` dan `simpan(&mut self, kunci: String, data: Vec<u8>)`. Kenapa
   `dapat` terima `&str` sedangkan kunci jenisnya `String`?
4. ⭐ **Graph:** `HashMap<String, Vec<String>>` sebagai senarai jiran, dan BFS yang hanya
   meminjam graph. (Selepas [Collections](collection.md).)
5. ⭐ **Event System:** `Vec<Box<dyn Fn()>>` untuk pendengar acara. (Selepas
   [Closures](closures_iterators.md) dan [Trait System](trait_system.md).)

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust
struct TextBuffer {
    teks: String,
}

impl TextBuffer {
    fn baru() -> Self {
        TextBuffer { teks: String::new() }
    }

    fn tambah(&mut self, s: &str) {
        self.teks.push_str(s);
    }

    fn panjang(&self) -> usize {
        self.teks.len() // bait, bukan aksara
    }

    fn selesai(self) -> String {
        self.teks // move keluar: tiada salinan
    }
}

fn main() {
    let mut b = TextBuffer::baru();
    b.tambah("Nasi ");
    b.tambah("lemak");
    assert_eq!(b.panjang(), 10);
    assert_eq!(b.selesai(), "Nasi lemak");
}
```

Tambah `b.tambah("!")` selepas `selesai()`, dan compiler berkata:

```text
error[E0382]: borrow of moved value: `b`
…
note: `TextBuffer::selesai` takes ownership of the receiver `self`, which moves `b`
```

`selesai(self)` mengambil pemilikan. "Jangan guna buffer yang sudah selesai" kini diperiksa semasa compile, tanpa medan `sudah_selesai: bool`.

</details>

<details><summary>Jawapan 2</summary>

```rust
struct Kalkulator {
    stack: Vec<f64>,
}

impl Kalkulator {
    fn push(&mut self, n: f64) {
        self.stack.push(n);
    }

    fn pop(&mut self) -> Option<f64> {
        self.stack.pop()
    }

    /// `false`, dan stack tidak berubah, jika operasi tidak dikenali atau nilai tidak cukup.
    fn kira(&mut self, op: char) -> bool {
        let [.., a, b] = self.stack[..] else {
            return false;
        };
        let hasil = match op {
            '+' => a + b,
            '-' => a - b,
            '*' => a * b,
            '/' => a / b,
            _ => return false,
        };
        self.stack.truncate(self.stack.len() - 2);
        self.push(hasil);
        true
    }
}

fn main() {
    let mut k = Kalkulator { stack: vec![] };
    k.push(10.0);
    k.push(4.0);
    assert!(k.kira('-'));
    assert!(!k.kira('+')); // satu nilai sahaja
    assert_eq!(k.pop(), Some(6.0)); // dan nilai itu masih ada
}
```

Nilai yang paling atas ialah operan **kanan**: `10 4 -` ialah `10 - 4`. Cara yang nampak lebih mudah, `let b = self.pop()?; let a = self.pop()?;`, menghilangkan `b` apabila `a` tiada. Di sini kedua-duanya dibaca dahulu (`f64` ialah `Copy`), dan hanya dibuang apabila hasilnya sudah ada.

`4.0 / 0.0` tidak panic: untuk `f64`, hasilnya `inf`.

</details>

<details><summary>Jawapan 3</summary>

```rust
use std::collections::HashMap;

struct Cache {
    isi: HashMap<String, Vec<u8>>,
}

impl Cache {
    fn dapat(&self, kunci: &str) -> Option<&[u8]> {
        self.isi.get(kunci).map(|data| data.as_slice())
    }

    fn simpan(&mut self, kunci: String, data: Vec<u8>) {
        self.isi.insert(kunci, data);
    }
}

fn main() {
    let mut c = Cache { isi: HashMap::new() };
    c.simpan(String::from("logo"), vec![1, 2, 3]);
    assert_eq!(c.dapat("logo"), Some(&[1, 2, 3][..]));
    assert_eq!(c.dapat("ikon"), None);
}
```

`simpan` mesti **memiliki** kunci itu, kerana `HashMap` akan menyimpannya. `dapat` hanya membandingkan, jadi pinjaman sudah cukup. Dengan `kunci: &String`, setiap carian memaksa pemanggil membuat `String` baharu, walaupun mereka hanya ada `"logo"`.

`HashMap::get` menerima `&str` kerana `String` melaksanakan `Borrow<str>`, yang menjanjikan hash dan perbandingan yang sama bagi kedua-dua bentuk.

</details>

<details><summary>Jawapan 4</summary>

```rust
use std::collections::{HashMap, HashSet, VecDeque};

type Graph = HashMap<String, Vec<String>>;

/// Semua nod yang boleh dicapai dari `mula`, yang terdekat dahulu.
fn bfs<'a>(graph: &'a Graph, mula: &str) -> Vec<&'a str> {
    let Some((mula, _)) = graph.get_key_value(mula) else {
        return Vec::new();
    };
    let mut dilihat = HashSet::from([mula.as_str()]);
    let mut giliran = VecDeque::from([mula.as_str()]);
    let mut turutan = Vec::new();
    while let Some(nod) = giliran.pop_front() {
        turutan.push(nod);
        for jiran in graph.get(nod).into_iter().flatten() {
            if dilihat.insert(jiran) {
                giliran.push_back(jiran);
            }
        }
    }
    turutan
}

fn main() {
    let laluan = [("A", vec!["B", "C"]), ("B", vec!["D"]), ("C", vec!["D"]), ("D", vec!["A"])];
    let graph: Graph = laluan
        .into_iter()
        .map(|(nod, jiran)| (nod.to_string(), jiran.into_iter().map(String::from).collect()))
        .collect();
    assert_eq!(bfs(&graph, "A"), ["A", "B", "C", "D"]);
    assert!(bfs(&graph, "Z").is_empty());
}
```

- Tiada satu `String` pun disalin. Giliran, set, dan hasilnya semua memegang `&str` ke dalam `graph`, dan `'a` memberitahu compiler perkara itu: ubah `graph` semasa hasil masih digunakan, dan anda mendapat E0502.
- `get_key_value` menukar `mula` milik pemanggil kepada kunci yang ada **di dalam** graph. Dengan itu hasilnya tidak bergantung pada hayat `mula`.
- `insert` memulangkan `false` jika nod itu sudah dilihat. Tanpa `dilihat`, kitaran `D → A` tidak akan tamat. Mencari laluan, bukan sekadar nod: [Queue Operations](queue_operations.md#bab-5-bfs-laluan-paling-sedikit-langkah-).

</details>

<details><summary>Jawapan 5</summary>

```rust
use std::cell::Cell;
use std::rc::Rc;

struct Acara {
    pendengar: Vec<Box<dyn Fn()>>,
}

impl Acara {
    fn daftar(&mut self, f: impl Fn() + 'static) {
        self.pendengar.push(Box::new(f));
    }

    fn cetus(&self) {
        for f in &self.pendengar {
            f();
        }
    }
}

fn main() {
    let kiraan = Rc::new(Cell::new(0));
    let mut acara = Acara { pendengar: vec![] };

    let k = Rc::clone(&kiraan);
    acara.daftar(move || k.set(k.get() + 1));
    acara.daftar(|| println!("jualan baharu"));

    acara.cetus();
    acara.cetus();
    assert_eq!(kiraan.get(), 2);
}
```

- `Box<dyn Fn()>`: setiap closure mempunyai jenis dan saiz sendiri, jadi `Vec` hanya boleh memegangnya melalui pointer.
- `move` diperlukan kerana `Acara` menyimpan closure itu lebih lama daripada baris yang menciptanya. `Box<dyn Fn()>` bermaksud `Box<dyn Fn() + 'static>`: closure yang meminjam pembolehubah tempatan ditolak.
- `Fn` tidak boleh mengubah nilai yang ditangkapnya secara terus. Sebab itu kiraan memakai `Cell` ([Interior Mutability](interior_mutability.md)). Pilihan lain ialah `Vec<Box<dyn FnMut()>>` dengan `cetus(&mut self)`.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Selepas `let a = String::from("x"); let b = a;`, apa berlaku
pada data heap `"x"`?

- A) Disalin ke lokasi heap baru untuk `b`
- B) `a` dan `b` berkongsi data itu, dan kedua-duanya sah
- C) `b` jadi owner; `a` tidak sah; tiada salinan heap dibuat
- D) Data dibebaskan, `b` dapat salinan baru

<details><summary>Jawapan</summary>

**C.** Move hanya salin (ptr, len, cap) di stack. Heap tidak disentuh. A ialah apa yang
`clone()` buat.
</details>

**2. Pilihan berganda.** Jenis mana yang `Copy`?

- A) `String`  B) `Vec<i32>`  C) `(i32, bool)`  D) `&mut i32`

<details><summary>Jawapan</summary>

**C.** Semua elemen tuple itu Copy. `&mut i32` bukan Copy kerana ia mesti unik.
</details>

**3. Pilihan berganda.** Dalam Rust moden, bila pinjaman `r` tamat?

- A) Di hujung blok `{}`  B) Pada guna terakhir `r`  C) Bila owner di-drop  D) Bila fungsi pulang

<details><summary>Jawapan</summary>

**B**, kerana NLL (sejak Rust 2018).
</details>

**4. Ramal output.** `Drop` ialah kod yang dijalankan bila nilai di-drop (dibincang
penuh dalam [Drop & Lifecycle](drop_lifecycle.md)). Apa yang dicetak?

```rust
struct Bising(&'static str);

impl Drop for Bising {
    fn drop(&mut self) {
        println!("drop {}", self.0);
    }
}

fn main() {
    let _a = Bising("a");
    let b = Bising("b");
    {
        let _c = Bising("c");
        println!("dalam blok");
    }
    let _d = b;
    println!("hujung main");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
dalam blok
drop c
hujung main
drop b
drop a
```

`_c` di-drop di hujung blok dalam. `b` di-move ke `_d`, jadi nilai "b" di-drop bila
`_d` keluar skop. `_d` dicipta selepas `_a`, maka ia di-drop dulu (terbalik dari urutan
cipta).
</details>

**5. Cari bug.** Kod ini compile tanpa ralat, tetapi outputnya `[100, 250]`, bukan
`[106, 265]`. Kenapa?

```rust
fn tambah_cukai(mut harga: Vec<u32>) {
    for h in harga.iter_mut() {
        *h = *h * 106 / 100;
    }
}

fn main() {
    let harga = vec![100, 250];
    tambah_cukai(harga.clone());
    println!("{:?}", harga); // dijangka [106, 265]
}
```

<details><summary>Jawapan</summary>

`.clone()` ditambah untuk "senyapkan" ralat E0382. Fungsi kini mengubah **salinan**,
dan salinan itu di-drop di hujung fungsi. Fungsi yang patut mengubah data caller mesti
ambil `&mut`:

```rust
fn tambah_cukai(harga: &mut [u32]) {
    for h in harga.iter_mut() {
        *h = *h * 106 / 100;
    }
}

fn main() {
    let mut harga = vec![100, 250];
    tambah_cukai(&mut harga);
    println!("{:?}", harga); // [106, 265]
}
```
</details>

**6. Terangkan ralat compiler.** Kenapa kod ini gagal, dan apakah tiga cara
membetulkannya?

```rust,compile_fail,E0507
fn main() {
    let pelanggan = vec![String::from("Ali"), String::from("Bala")];
    let pertama = pelanggan[0];
    println!("{pertama}");
}
```

```text
error[E0507]: cannot move out of index of `Vec<String>`
 --> src/main.rs:3:19
  |
3 |     let pertama = pelanggan[0];
  |                   ^^^^^^^^^^^^ move occurs because value has type `String`, which does not implement the `Copy` trait
  |
help: consider borrowing here
  |
3 |     let pertama = &pelanggan[0];
  |                   +
help: consider cloning the value if the performance cost is acceptable
  |
3 |     let pertama = pelanggan[0].clone();
  |                               ++++++++
```

<details><summary>Jawapan</summary>

Kalau Rust benarkan move keluar dari indeks, `Vec` akan ada "lubang" di indeks 0, dan
`Vec` akan cuba drop `String` itu sekali lagi nanti. Jadi indeks hanya boleh dipinjam
atau disalin.

1. **Pinjam:** `let pertama = &pelanggan[0];` (paling murah; pilihan biasa)
2. **Clone:** `let pertama = pelanggan[0].clone();` (bila perlu salinan sendiri)
3. **Keluarkan dari Vec:** `let pertama = pelanggan.remove(0);` atau
   `swap_remove(0)` (perlu `let mut pelanggan`; `Vec` kini tiada elemen itu)
</details>

**7. Senario.** Rakan sepasukan tulis `fn log_mesej(m: String)` dan memanggilnya 10 000
kali dalam loop dengan `log_mesej(mesej.clone())`. Apa cadangan anda?

<details><summary>Jawapan</summary>

Tukar kepada `fn log_mesej(m: &str)` dan panggil `log_mesej(&mesej)`. Fungsi log hanya
membaca, jadi 10 000 alokasi + salinan itu tidak perlu langsung.
</details>

**8. Cari bug.** Kod asal ditolak dengan E0502, jadi seseorang memindahkan baris `let lama`. Kini ia
compile. Apa yang dicetak, dan apa yang silap?

```rust
fn main() {
    let mut harga = vec![10, 20];
    harga[0] = 15;
    let lama = &harga[0];
    println!("harga lama: {lama}");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
harga lama: 15
```

Ralat pinjaman hilang, tetapi `lama` kini meminjam nilai yang **baharu**. Clone tidak perlu, kerana
`i32` ialah `Copy`. Ambil nilainya sebelum perubahan: `let lama = harga[0];`, kemudian `harga[0] = 15;`.
Lihat [Lima Soalan](#lima-soalan-sebelum-menulis-clone).
</details>

---

# 📌 Intipati

- Setiap nilai ada **owner**, dan hanya **satu** pada satu masa. Bila owner keluar skop,
  nilai **di-drop**. Tiada GC.
- **Move** memindahkan tanggungjawab; yang asal tidak sah lagi. Kosnya hanya salin
  bahagian stack.
- **Copy** ialah trait yang dipilih oleh jenis, bukan "semua data di stack". Struct
  anda di-move secara default.
- **Clone** ialah salinan yang anda minta secara eksplisit, dan mungkin mahal.
- Pinjam dengan `&` (ramai pembaca) **atau** `&mut` (seorang penulis), bukan kedua-duanya
  serentak. Pinjaman tamat pada **guna terakhir** (NLL).
- Reference tidak boleh hidup lebih lama daripada data yang dipinjam.
- Semua ini disemak **semasa compile**. Reference dalam binari hanyalah pointer biasa.
- Bila compiler merungut, jawab [lima soalan](#lima-soalan-sebelum-menulis-clone) sebelum menambah
  `.clone()`, dan semak output selepas membetulkannya. **Pinjam secara lalai; clone dengan sengaja.**

# 🔗 Sambung Pengetahuan

| Bab | Kaitan dengan ownership |
|---|---|
| [Move vs Copy (Pendalaman)](move_vs_copy.md) | Partial move, move dalam closure dan struct, bila derive `Copy` |
| [References & Lifetimes](references_lifetimes.md) | Slice, dan menulis lifetime `'a` bila compiler tak dapat meneka |
| [String vs &str](strings.md) | Pasangan owned/borrowed yang paling kerap anda guna |
| [Smart Pointers](smart_pointers.md) | Bila satu owner tidak cukup: `Box`, `Rc`, `Arc` |
| [Interior Mutability](interior_mutability.md) | Mengubah data melalui `&`, dengan semakan dipindah ke runtime |
| [Drop & Lifecycle](drop_lifecycle.md) | RAII: fail, lock dan sambungan dibebaskan oleh drop |
| [Clone vs Alternatif](clone_vs_alternatives.md) | Cara mengelak clone yang tidak perlu |
| [Multithreading](multithreading.md) | Ownership merentas thread: `move` closure, `Send`, `Sync` |
| [Rust Ownership Decision Tree](rust_ownership_tree.md) | Carta memilih borrow, `Rc` atau `Arc` |

---

# 📋 Rujukan Pantas — Ownership Cheat Sheet

## Tiga Peraturan

```text
1. Setiap nilai ada owner
2. Hanya boleh ada SATU owner pada satu masa (move = tukar owner)
3. Apabila owner keluar skop → nilai di-DROP (auto bebas)
```

## Move vs Copy

```text
MOVE (jenis yang TIDAK implement Copy):
  String, Vec<T>, Box<T>, HashMap, &mut T, struct/enum anda (default)
  let a = String::from("x");
  let b = a;      // a MOVED ke b, a tidak sah
  fungsi(b);      // b MOVED ke fungsi, b tidak sah

COPY (jenis yang implement Copy):
  i32, f64, bool, char, &T, [T; N] (jika T Copy), tuple (jika semua Copy)
  let x = 5;
  let y = x;      // COPY! x masih sah
  fungsi(x);      // COPY ke fungsi, x masih sah
```

## Borrowing

```text
& (shared/immutable borrow):
  let r = &s;           // baca sahaja
  fn f(s: &str)         // terima reference
  Boleh ada banyak & serentak!

&mut (mutable borrow):
  let r = &mut s;       // baca dan tulis
  fn f(s: &mut String)  // terima mutable reference
  Hanya SATU &mut pada satu masa, dan tiada & lain serentak!
```

## Peraturan Borrow

```text
BOLEH:    banyak &T serentak
BOLEH:    satu &mut T (tiada & lain)
TIDAK:    &T + &mut T serentak        (E0502)
TIDAK:    dua &mut T serentak          (E0499)
TIDAK:    move semasa dipinjam         (E0505)
TIDAK:    reference outlive data       (E0597, E0515)
```

## Clone

```text
.clone()  → salinan penuh; untuk String/Vec = alokasi heap baru
          → guna bila benar-benar perlu salinan sendiri
          → kalau hanya perlu baca, guna &
```

## Cara Fikir

```text
"Siapa yang bertanggungjawab untuk bebaskan data ini?"
  → Owner!

"Nak guna data tapi tak nak ambil tanggungjawab?"
  → Borrow dengan &

"Nak ubah data orang lain?"
  → Mutable borrow dengan &mut

"Nak ada salinan sendiri yang bebas?"
  → Clone (mungkin mahal) atau guna jenis Copy

Borrow checker merungut? Tanya mengikut urutan:
  1. Siapa owner?                 4. Boleh tamatkan pinjaman lebih awal?
  2. Siapa sedang meminjam?       5. Boleh susun semula / pindahkan ownership?
  3. Pinjaman masih digunakan?    → Masih perlu dua nilai bebas? Baru .clone()
```

---

*Ownership — inti pati Rust. Faham ini = faham segalanya.* 🦀
