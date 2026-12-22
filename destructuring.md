# 🔓 Destructuring dalam Rust — Beginner to Advanced

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Match & Pattern Matching](match_advanced.md), [if let, while let, let else](if_let.md)
>
> 🎯 **Anda akan boleh:**
> - pecahkan struct, enum, tuple, array dan slice, termasuk yang bersarang
> - destructure dalam parameter fungsi, closure dan `for`, dan tahu ke mana perginya `&`
> - guna pattern tanpa `..` supaya compiler menegur bila medan baru ditambah
> - bezakan `_`, `_x` dan `..`, dan bila nilai dilepaskan
> - baca dan betulkan 5 ralat destructuring yang paling biasa
>
> ➡️ **Seterusnya:** [Modules & Struktur Projek](modules_project_structure.md) · 🔗 **Berkaitan:** [Move vs Copy (Pendalaman)](move_vs_copy.md), [Struct & Enum](struct_enum.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk memecah struct, enum, tuple, array dan slice; pattern dalam parameter, closure
> dan `for`; pattern reference; `_` dan `..`; dan refutability. `match`, guard, `@` dan `matches!` →
> [Match & Pattern Matching](match_advanced.md); `if let`, `while let`, `let else` → [if let](if_let.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows.

---

## 🎬 Senario: Kolam Satu Jadi Sepuluh

Pangkalan data ujian hanya membenarkan satu sambungan, jadi anda menulis `pool_max = 1`. Aplikasi membuka
**sepuluh**. Tiada ralat, tiada amaran. Anda mencuba nilai lain:

```text
pool_max = 1        → aplikasi guna 10
port = "8080"       → aplikasi guna 3000
ttl = 300 # saat    → aplikasi guna 60
nama = "            → panic: byte range starts at 1 but ends at 0
```

(Ini kelakuan sebenar pembaca tetapan dalam versi lama bab ini.) `parse_nilai` membaca `1` sebagai `Bool(true)`.
Kemudian fungsi ini membuka nilainya:

```rust,ignore
fn sebagai_nombor(&self) -> Option<f64> {
    match self {
        NilaiConfig::Nombor(n) => Some(*n),
        _ => None, // "bukan nombor" kini kelihatan sama seperti "tiada"
    }
}
// … dan pemanggilnya: self.nombor("pool_max").unwrap_or(10.0)
```

Satu `_` membuang fakta yang paling penting: nilainya **ada**, cuma jenisnya salah. Destructuring bukan sekadar cara
pendek mengambil medan. Setiap pattern juga menyatakan apa yang anda **buang**, dan bab ini tentang kedua-duanya.

## 🤔 Fikir Dulu

1. `let Tetapan { port, pool_max } = t;` — apa berlaku apabila rakan anda menambah medan ketiga?
2. `let _ = buka_fail();` dan `let _f = buka_fail();` — bilakah fail ditutup bagi setiap satu?
3. `let (lebar, tinggi) = saiz();` — jika `saiz` memulangkan `(tinggi, lebar)`, siapa yang akan perasan?
4. `s.starts_with('"') && s.ends_with('"')` — teks apa yang lulus ujian ini tetapi tidak berpetikan dengan betul?

<details>
<summary>💡 Petunjuk</summary>

1. Gagal compile, dan itu bagus: lihat [Tanpa `..`](#tanpa--compiler-sebagai-senarai-semak).
2. Serta-merta, dan di hujung skop: lihat [`_`, `_x` dan `..`](#_-_x-dan--siapa-yang-dilepaskan-bila).
3. Tiada sesiapa jika kedua-duanya jenis yang sama: lihat [Bab 4](#bab-4-destructuring-tuples-).
4. Satu petikan sahaja: `"`. Lihat [makmal](#-makmal-pembaca-fail-tetapan).
</details>

## 🗺️ Visual: Pattern ialah Cermin Nilai

```text
 bina     Pengguna { nama: "Aina", alamat: Alamat { bandar: "Shah Alam", negeri: "Selangor" } }
                       │                              │                           │
 pecah    Pengguna { nama,         alamat: Alamat { bandar,                       .. } }
                       ▼                              ▼                           ▼
                  nama = "Aina"           bandar = "Shah Alam"               dibuang

 _      satu kedudukan dibuang         (a, _, c)
 ..     sebanyak mana pun dibuang      (a, ..)   [a, .., z]   Struct { a, .. }
 x: y   ambil medan x, namakan y       Titik { x: lebar, .. }
 x: 0   UJI medan x, jangan ambil      Titik { x: 0, y }
```

## 🧾 Analogi: Membuka Bungkusan

- **Struct** — kotak dengan **label** pada setiap petak. Susunan tidak penting; label yang dikira.
- **Tuple** — kotak dengan petak bernombor. Dua petak yang serupa mudah tertukar.
- **Enum** — kotak yang mesti dilihat dahulu **jenisnya** sebelum isinya boleh diambil.
- **Slice** — barisan yang tidak diketahui panjangnya. Tanya panjang dahulu: `[]`, `[x]`, `[x, ..]`.
- **`..`** — "yang lain, buang sahaja". Mudah, sehingga suatu hari ada benda penting di dalamnya.

---

## Peta Pembelajaran

```text
Bab 1  → Variables Asas, tugasan, loop
Bab 2  → Structs, dan kenapa `..` patut disengajakan
Bab 3  → Enums
Bab 4  → Tuples (dan perangkap tertukar), newtype
Bab 5  → Arrays & Slices
Bab 6  → Nested Destructuring
Bab 7  → Function Parameters & Closures
Bab 8  → References, Box, String
Bab 9  → `_` lawan `_x`, refutability, shadowing
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Pembaca Fail Tetapan
```

---

# BAB 1: Destructuring Variables Asas 🌱

## Let Binding Asas

```rust
fn min_max(v: &[i32]) -> Option<(i32, i32)> {
    let (&pertama, baki) = v.split_first()?;
    let (mut min, mut max) = (pertama, pertama);
    for &x in baki {
        min = min.min(x);
        max = max.max(x);
    }
    Some((min, max))
}

fn main() {
    let (a, b, c) = (1, 2, 3);
    println!("{a} {b} {c}");

    let (pertama, _, ketiga) = ("Ali", "tidak perlu", "Siti"); // _ = satu kedudukan
    let (kepala, .., ekor) = (1, 2, 3, 4, 5); // .. = sebanyak mana pun
    println!("{pertama} {ketiga} {kepala} {ekor}");

    println!("{:?} {:?}", min_max(&[3, 1, 4, 1, 5]), min_max(&[]));
}
```

Output:

```text
1 2 3
Ali Siti 1 5
Some((1, 5)) None
```

`min_max` memulangkan `Option` kerana slice kosong tiada minimum. `v[0]` di situ akan panic.

## Tugasan: `(a, b) = …` Tanpa `let`

Pattern juga boleh berada di sebelah kiri `=` **tanpa** `let`. Beza satu perkataan itu besar:

```rust
fn main() {
    // Tugasan (tanpa `let`): nilai lama ditukar
    let (mut a, mut b) = (0, 1);
    for _ in 0..10 {
        (a, b) = (b, a + b);
    }
    println!("tanpa let: {a}");

    // Dengan `let`: pembolehubah BARU yang mati di hujung setiap pusingan
    let (a, b) = (0, 1);
    for _ in 0..10 {
        let (a, b) = (b, a + b);
        let _ = (a, b);
    }
    println!("dengan let: {a} {b}");

    // `_` dan `..` juga sah dalam tugasan
    let mut baki;
    (_, baki) = (1, 99);
    println!("{baki}");
    [baki, ..] = [7, 8, 9];
    println!("{baki}");
}
```

Output:

```text
tanpa let: 55
dengan let: 0 1
99
7
```

`(a, b) = (b, a + b)` menilai seluruh sebelah kanan dahulu, kemudian barulah menukar kedua-duanya, jadi tiada
pembolehubah sementara. Dengan `let`, setiap pusingan mencipta `a` dan `b` **baru** yang mati serta-merta. Kedua-duanya
compile.

## Destructuring dalam Loop

`for PATTERN in iterator`: pattern itu mesti sentiasa sepadan (irrefutable).

```rust
fn main() {
    let pasangan = vec![(1, "satu"), (2, "dua")];
    for (nombor, perkataan) in &pasangan {
        println!("{nombor} = {perkataan}"); // nombor: &i32, perkataan: &&str
    }

    for (i, nama) in ["epal", "mangga"].iter().enumerate() {
        println!("[{i}] {nama}");
    }

    // Tuple dalam tuple: enumerate() membalut item zip()
    let nama = ["Aina", "Badrul"];
    let markah = [90, 75];
    for (i, (n, m)) in nama.iter().zip(markah).enumerate() {
        println!("{}. {n}: {m}", i + 1);
    }

    let mut stok = vec![("pen", 3), ("buku", 0)];
    for (_, bilangan) in &mut stok {
        *bilangan += 10;
    }
    println!("{stok:?}");
}
```

Output:

```text
1 = satu
2 = dua
[0] epal
[1] mangga
1. Aina: 90
2. Badrul: 75
[("pen", 13), ("buku", 10)]
```

Bentuk pattern mengikut bentuk item: `enumerate()` memberi `(i, item)`, dan jika item itu sendiri tuple daripada `zip`,
tulis `(i, (n, m))`.

## 🧠 Brain Teaser #1

Apa output kod ini?

```rust
fn main() {
    let ((a, b), (c, d)) = ((1, 2), (3, 4));
    let (x, y, ..) = (10, 20, 30, 40, 50);
    let (.., z) = (100, 200, 300);

    println!("{a} {b} {c} {d} {x} {y} {z}");
}
```

<details>
<summary>👀 Jawapan</summary>

`1 2 3 4 10 20 300`

- Pattern bersarang mengikut bentuk nilai: `((a, b), (c, d))`.
- `(x, y, ..)` membuang baki; `(.., z)` mengambil yang terakhir.
</details>

---

# BAB 2: Destructuring Structs 🏗️

## Struct Asas

```rust
struct Pekerja {
    nama: String,
    gaji_sen: i64,
    bahagian: String,
    aktif: bool,
}

fn main() {
    let p = Pekerja {
        nama: "Aina".into(),
        gaji_sen: 500_000,
        bahagian: "ICT".into(),
        aktif: true,
    };

    // Ikut NAMA medan, bukan kedudukan. `medan: nama_baru` untuk menukar nama.
    let Pekerja { bahagian, nama: siapa, .. } = &p;
    println!("{siapa} di {bahagian}");

    // Pinjam (&p) tadi, jadi p masih utuh. Kali ini pindahkan semuanya keluar:
    let Pekerja { nama, gaji_sen, bahagian, aktif } = p;
    println!("{nama} {} {bahagian} {aktif}", gaji_sen / 100);
}
```

Output:

```text
Aina di ICT
Aina 5000 ICT true
```

`= &p` meminjam: setiap nama menjadi reference dan `p` kekal utuh. `= p` memindahkan medan bukan `Copy` keluar. Jika
hanya **sebahagian** medan dipindahkan, medan lain masih boleh dibaca tetapi `p` sebagai satu keseluruhan tidak: itu
[partial move](move_vs_copy.md).

## Destructure Struct dalam match

Medan boleh **diuji** dengan literal dan **diambil** dengan nama, dalam pattern yang sama:

```rust
struct Titik {
    x: i32,
    y: i32,
}

fn kedudukan(t: &Titik) -> String {
    match t {
        Titik { x: 0, y: 0 } => "asal".into(), // literal: uji nilai medan
        Titik { x: 0, y } => format!("paksi y, y={y}"), // uji x, ambil y
        Titik { x, y: 0 } => format!("paksi x, x={x}"),
        Titik { x, y } => format!("({x}, {y})"),
    }
}

struct Segiempat {
    atas_kiri: (i32, i32),
    bawah_kanan: (i32, i32),
}

impl Segiempat {
    fn luas(&self) -> i32 {
        // Tuple di dalam struct, dibuka dalam satu `let`
        let Segiempat { atas_kiri: (x1, y1), bawah_kanan: (x2, y2) } = self;
        (x2 - x1).abs() * (y2 - y1).abs()
    }
}

fn main() {
    for (x, y) in [(0, 0), (0, 5), (3, 0), (2, 4)] {
        println!("{}", kedudukan(&Titik { x, y }));
    }
    let s = Segiempat { atas_kiri: (1, 1), bawah_kanan: (4, 3) };
    println!("luas {}", s.luas());
}
```

Output:

```text
asal
paksi y, y=5
paksi x, x=3
(2, 4)
luas 6
```

## Tanpa `..`: Compiler sebagai Senarai Semak

`..` bermaksud "abaikan medan lain, **termasuk yang belum wujud**". Dalam fungsi yang sepatutnya mengendalikan
**semua** medan (papar, simpan, banding, salin), tinggalkan `..`:

```rust
struct Tetapan {
    port: u16,
    pool_max: u32,
    kata_laluan: String,
}

/// Tiada `..`: tambah medan baru, dan fungsi INI gagal compile sehingga anda memutuskan.
fn papar(t: &Tetapan) -> String {
    let Tetapan { port, pool_max, kata_laluan: _ } = t; // sengaja tidak dipapar
    format!("port={port} pool_max={pool_max}")
}

fn main() {
    let t = Tetapan { port: 8080, pool_max: 1, kata_laluan: "rahsia".into() };
    println!("{}", papar(&t));
    println!("panjang kata laluan: {}", t.kata_laluan.len());
}
```

Output:

```text
port=8080 pool_max=1
panjang kata laluan: 6
```

`kata_laluan: _` merekodkan keputusan: medan ini dilihat dan sengaja tidak dipapar. Tambah medan `had_masa` esok, dan
compiler menunjuk terus ke `papar` ([Ralat 1](#ralat-1-e0027--medan-baru-tidak-disebut)). Dengan `..`, atau dengan
`t.port` satu demi satu, tiada siapa memberitahu anda.

| Situasi | Pilih |
|---|---|
| Perlu satu dua medan sahaja | `{ nama, .. }` |
| Fungsi mesti meliputi **setiap** medan | tanpa `..`, dan `medan: _` untuk yang sengaja dibuang |

## 🧠 Brain Teaser #2

Apa output kod ini? Hati-hati: `x` muncul dua kali.

```rust
struct A {
    x: i32,
    y: i32,
    z: i32,
}

fn main() {
    let a = A { x: 1, y: 2, z: 3 };

    let A { x, .. } = a; // Baris 1
    let A { x: p, y: q, .. } = A { x: 10, y: 20, z: 30 }; // Baris 2
    let A { z, x, .. } = A { x: 5, y: 6, z: 7 }; // Baris 3

    println!("{x} {p} {q} {z}");
}
```

<details>
<summary>👀 Jawapan</summary>

`5 10 20 7`

- Baris 2: `x: p` mengambil medan `x` ke dalam nama `p`. Tiada pembolehubah `x` dicipta.
- Baris 3: `z` dan `x` diambil ikut **nama**, jadi susunan `{ z, x, .. }` tidak penting. `x` ini **menutupi** (shadow)
  `x` daripada Baris 1, jadi yang dicetak ialah 5, bukan 1.

Compiler memberi petunjuk: `unused variable: x` pada Baris 1. (Jawapan dalam versi lama bab ini pun terkena perangkap
ini.)
</details>

---

# BAB 3: Destructuring Enums 🎭

Varian mesti dikenal pasti dahulu sebelum datanya boleh diambil, jadi enum biasanya dibuka dengan `match`, `if let`
atau `let else`, bukan `let` biasa.

```rust
enum Bentuk {
    Bulatan(f64),
    Segiempat { lebar: f64, tinggi: f64 },
    Titik,
}

impl Bentuk {
    fn luas(&self) -> f64 {
        match self {
            Bentuk::Bulatan(r) => std::f64::consts::PI * r * r, // ikut kedudukan
            Bentuk::Segiempat { lebar, tinggi } => lebar * tinggi, // ikut nama
            Bentuk::Titik => 0.0,                               // tiada data
        }
    }

    fn nama(&self) -> &'static str {
        match self {
            Bentuk::Bulatan(..) => "Bulatan", // data diabaikan, varian tetap diuji
            Bentuk::Segiempat { .. } => "Segiempat",
            Bentuk::Titik => "Titik",
        }
    }
}

fn main() {
    let semua = [
        Bentuk::Bulatan(5.0),
        Bentuk::Segiempat { lebar: 4.0, tinggi: 6.0 },
        Bentuk::Titik,
    ];
    for b in &semua {
        println!("{}: {:.2}", b.nama(), b.luas());
    }

    // Beberapa lapisan sekali gus: Result → tuple
    let r: Result<(i32, &str), String> = Ok((42, "berjaya"));
    if let Ok((kod, mesej)) = &r {
        println!("{kod} {mesej}");
    }
}
```

Output:

```text
Bulatan: 78.54
Segiempat: 24.00
Titik: 0.00
42 berjaya
```

- `Bulatan(..)` dan `Segiempat { .. }` membuang **data** tetapi masih menguji **varian**. Itu berbeza daripada `_`, yang
  menerima varian apa pun, termasuk varian yang belum wujud.
- Bagi `Option` dan `Result`, method seperti `map`, `flatten` dan `transpose` selalunya lebih pendek daripada membuka
  sendiri: lihat [Option & Result](option_result.md).

---

# BAB 4: Destructuring Tuples 📦

## Perangkap: Dua Medan Sejenis

Tuple dipadankan ikut **kedudukan**. Jika dua kedudukan sama jenisnya, tertukar tetap compile:

```rust
// Dua u32: compiler tidak tahu yang mana satu
fn had_tuple() -> (u32, u32) {
    (30, 5) // (had_masa, cuba_semula)
}

struct Had {
    had_masa: u32,
    cuba_semula: u32,
}

fn had_struct() -> Had {
    Had { had_masa: 30, cuba_semula: 5 }
}

fn main() {
    let (cuba_semula, had_masa) = had_tuple(); // terbalik, dan tetap compile
    println!("tuple : had_masa={had_masa} cuba_semula={cuba_semula}");

    let Had { cuba_semula, had_masa } = had_struct(); // susunan tidak penting
    println!("struct: had_masa={had_masa} cuba_semula={cuba_semula}");
}
```

Output:

```text
tuple : had_masa=5 cuba_semula=30
struct: had_masa=30 cuba_semula=5
```

Nama pembolehubah di pihak pemanggil hanyalah nama; compiler tidak membandingkannya dengan apa-apa. **Panduan:** tuple
untuk pasangan yang jelas (`(indeks, nilai)`, `(min, max)`); struct sebaik sahaja dua medan sejenis boleh dikelirukan.

## Tuple Struct — Newtype Pattern

Newtype memberi jenis sendiri kepada nilai biasa, jadi `Emel` tidak boleh ditukar dengan `String` lain. Pattern
membukanya semula, terus dalam parameter:

```rust
use std::fmt;

struct Emel(String);

#[derive(Clone, Copy)]
struct Sen(i64);

impl fmt::Display for Sen {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Sen(jumlah) = self;
        write!(f, "RM{}.{:02}", jumlah / 100, jumlah % 100)
    }
}

fn tambah(Sen(a): Sen, Sen(b): Sen) -> Sen {
    Sen(a + b)
}

fn hantar(Emel(alamat): &Emel, mesej: &str) {
    println!("'{mesej}' → {alamat}");
}

fn main() {
    hantar(&Emel("ali@example.com".into()), "Helo");
    println!("{}", tambah(Sen(1550), Sen(805)));
}
```

Output:

```text
'Helo' → ali@example.com
RM23.55
```

Wang disimpan sebagai sen (`i64`), bukan `f64`: tiada ralat pembundaran binari.

---

# BAB 5: Destructuring Arrays & Slices 🔢

## Fixed Array Destructuring

```rust
fn main() {
    // Saiz array sebahagian daripada jenis, jadi `let` biasa memadai
    let [a, b, c] = [10, 20, 30];
    println!("{a} {b} {c}");

    let [[p, q], [r, s]] = [[1, 2], [3, 4]];
    println!("penentu: {}", p * s - q * r);

    let [pertama, .., akhir] = [5, 3, 8, 1, 9];
    println!("{pertama} {akhir}");

    // `baki @ ..` pada array memberi ARRAY, bukan slice
    let [kepala, baki @ ..] = [1, 2, 3, 4];
    let baki: [i32; 3] = baki;
    println!("{kepala} {baki:?}");
}
```

Output:

```text
10 20 30
penentu: -2
5 9
1 [2, 3, 4]
```

## Slice Patterns

Panjang slice hanya diketahui semasa program berjalan, jadi `match` mesti meliputi **semua** panjang:

```rust
fn huraikan(data: &[i32]) -> String {
    match data {
        [] => "kosong".into(),
        [x] => format!("satu: {x}"),
        [a, b] => format!("dua: {a}, {b}"),
        [kepala, badan @ .., ekor] => format!("{kepala} | {badan:?} | {ekor}"),
    }
}

fn jumlah(data: &[i32]) -> i32 {
    match data {
        [] => 0,
        [kepala, baki @ ..] => kepala + jumlah(baki),
    }
}

fn laksana(baris: &str) -> String {
    let bahagian: Vec<&str> = baris.split_whitespace().collect();
    match bahagian.as_slice() {
        [] => "tiada arahan".into(),
        ["senarai"] => "papar semua".into(),
        ["tambah", nama] => format!("tambah {nama}"),
        ["tukar", lama, baru] => format!("{lama} → {baru}"),
        [arahan @ ("tambah" | "tukar" | "senarai"), ..] => format!("{arahan}: bilangan hujah salah"),
        [arahan, ..] => format!("tidak kenal '{arahan}'"),
    }
}

fn main() {
    for d in [&[][..], &[42], &[1, 2], &[10, 20, 30, 40]] {
        println!("{}", huraikan(d));
    }
    println!("jumlah {}", jumlah(&[1, 2, 3, 4]));
    for b in ["senarai", "tambah pen", "tukar pen pensel", "tambah", "padam x", ""] {
        println!("{b:?}: {}", laksana(b));
    }
}
```

Output:

```text
kosong
satu: 42
dua: 1, 2
10 | [20, 30] | 40
jumlah 10
"senarai": papar semua
"tambah pen": tambah pen
"tukar pen pensel": pen → pensel
"tambah": tambah: bilangan hujah salah
"padam x": tidak kenal 'padam'
"": tiada arahan
```

- `badan @ ..` pada slice memberi `&[T]`: pinjaman, tiada salinan.
- `..` hanya boleh muncul **sekali** dalam satu slice pattern. Dua kali, dan compiler tidak tahu di mana sempadannya.
- Lengan `["tambah", nama]` menguji panjang **dan** isi. Lengan di bawahnya menangkap `tambah` yang salah bilangan
  hujahnya, supaya mesej ralatnya tepat.
- `jumlah` rekursif di sini untuk menunjukkan `[kepala, baki @ ..]`. Untuk data besar guna `iter().sum()`: setiap panggilan
  memakan stack.

## 🧠 Brain Teaser #3

Berapa baris yang dicetak, dan apa isinya?

```rust
fn main() {
    let v = vec![10, 20, 30, 40, 50];

    if let [a, b, baki @ ..] = v.as_slice() {
        println!("a={a} b={b} baki={baki:?}");
    }
    if let [.., kedua_akhir, _] = v.as_slice() {
        println!("{kedua_akhir}");
    }
    if let [a, b, c] = v.as_slice() {
        println!("{a} {b} {c}");
    }
}
```

<details>
<summary>👀 Jawapan</summary>

Dua baris:

```text
a=10 b=20 baki=[30, 40, 50]
40
```

`[.., kedua_akhir, _]` mengira dari **belakang**. `[a, b, c]` tanpa `..` hanya sepadan dengan panjang **tepat** 3, jadi
`if let` ketiga gagal, dan gagal dengan senyap.
</details>

---

# BAB 6: Nested Destructuring 🪆

Pattern boleh mengandungi pattern. Satu lengan boleh menuntut "ada hubungan, jenisnya pos, dan segera":

```rust
struct Alamat {
    bandar: String,
    negeri: String,
}

enum Hubungan {
    Emel(String),
    Pos { alamat: Alamat, segera: bool },
}

struct Pengguna {
    nama: String,
    hubungan: Option<Hubungan>,
}

fn label(p: &Pengguna) -> String {
    match p {
        Pengguna { nama, hubungan: Some(Hubungan::Emel(e)) } => format!("{nama} <{e}>"),
        Pengguna {
            nama,
            hubungan: Some(Hubungan::Pos { alamat: Alamat { bandar, negeri }, segera: true }),
        } => format!("SEGERA {nama}, {bandar}, {negeri}"),
        Pengguna { nama, hubungan: Some(Hubungan::Pos { alamat, .. }) } => {
            format!("{nama}, {}", alamat.bandar) // berhenti di lapisan yang diperlukan
        }
        Pengguna { nama, hubungan: None } => format!("{nama}: tiada hubungan"),
    }
}

fn main() {
    let shah_alam = || Alamat { bandar: "Shah Alam".into(), negeri: "Selangor".into() };
    let semua = [
        ("Aina", Some(Hubungan::Emel("aina@example.com".into()))),
        ("Badrul", Some(Hubungan::Pos { alamat: shah_alam(), segera: true })),
        ("Chong", Some(Hubungan::Pos { alamat: shah_alam(), segera: false })),
        ("Devi", None),
    ];
    for (nama, hubungan) in semua {
        println!("{}", label(&Pengguna { nama: nama.into(), hubungan }));
    }
}
```

Output:

```text
Aina <aina@example.com>
SEGERA Badrul, Shah Alam, Selangor
Chong, Shah Alam
Devi: tiada hubungan
```

**Berhenti bila cukup.** Lengan ketiga mengikat `alamat` sahaja dan menulis `alamat.bandar`. Tiga lapisan dalam satu
pattern masih boleh dibaca; lima tidak. Bila terlalu dalam, ikat lapisan tengah atau pindahkan ke fungsi sendiri.

---

# BAB 7: Destructuring dalam Function Parameters 🔧

## Direct Parameter Destructuring

```rust
struct Pesakit {
    nama: String,
    berat_kg: f64,
    tinggi_m: f64,
}

fn tambah((x1, y1): (i32, i32), (x2, y2): (i32, i32)) -> (i32, i32) {
    (x1 + x2, y1 + y2)
}

fn bmi(Pesakit { berat_kg, tinggi_m, .. }: &Pesakit) -> f64 {
    berat_kg / (tinggi_m * tinggi_m)
}

// Array dalam parameter: saiz diperiksa semasa compile
fn ke_teks([a, b, c, d]: [u8; 4]) -> String {
    format!("{a}.{b}.{c}.{d}")
}

fn main() {
    println!("{:?}", tambah((1, 2), (3, 4)));
    let p = Pesakit { nama: "Aina".into(), berat_kg: 60.0, tinggi_m: 1.6 };
    println!("{}: {:.1}", p.nama, bmi(&p));
    println!("{}", ke_teks([127, 0, 0, 1]));
}
```

Output:

```text
(4, 6)
Aina: 23.4
127.0.0.1
```

Pattern dalam parameter mesti irrefutable. `fn f(Some(x): Option<i32>)` ditolak dengan E0005. Enum perlu `match` di dalam
badan fungsi.

## Destructure dalam Closures

```rust
struct Item {
    id: u32,
    harga_sen: i64,
}

fn main() {
    let barang = [
        Item { id: 1, harga_sen: 1050 },
        Item { id: 2, harga_sen: 500 },
        Item { id: 3, harga_sen: 2000 },
    ];

    let jumlah: i64 = barang.iter().map(|Item { harga_sen, .. }| harga_sen).sum();
    // filter memberi &&Item: pattern membuka kedua-dua lapisan & sendiri
    let mahal: Vec<u32> = barang
        .iter()
        .filter(|Item { harga_sen, .. }| *harga_sen > 800)
        .map(|Item { id, .. }| *id)
        .collect();
    println!("{jumlah} {mahal:?}");

    // `|&(k, v)|` menyalin: sah kerana kedua-duanya Copy
    let mata = [("a", 3), ("b", 7), ("a", 4)];
    let a: i32 = mata.iter().filter(|&&(k, _)| k == "a").map(|&(_, v)| v).sum();
    println!("{a}");
}
```

Output:

```text
3550 [1, 3]
7
```

Kiraan `&` mengikut iterator:

| Kod | Item yang closure terima | Pattern |
|---|---|---|
| `.iter().map(..)` | `&(K, V)` | `\|(k, v)\|` → `&K`, `&V` |
| `.iter().map(..)`, kedua-duanya `Copy` | `&(K, V)` | `\|&(k, v)\|` → `K`, `V` |
| `.iter().filter(..)` | `&&(K, V)` | `\|(k, v)\|` atau `\|&&(k, v)\|` |
| `.into_iter().map(..)` | `(K, V)` | `\|(k, v)\|` → `K`, `V` |

## 🧠 Brain Teaser #4

Tulis `stat` yang menerima `&[(String, Vec<f64>)]` dan memulangkan `(nama, min, max)` bagi setiap yang **ada** nilai.
Gunakan destructuring untuk setiap langkah, dan jangan panic pada `Vec` kosong.

<details>
<summary>👀 Jawapan</summary>

```rust
fn stat(data: &[(String, Vec<f64>)]) -> Vec<(&str, f64, f64)> {
    data.iter()
        .filter_map(|(nama, nilai)| {
            let [pertama, baki @ ..] = nilai.as_slice() else {
                return None; // tiada nilai, tiada min/max
            };
            let (min, max) = baki
                .iter()
                .fold((*pertama, *pertama), |(min, max), &v| (min.min(v), max.max(v)));
            Some((nama.as_str(), min, max))
        })
        .collect()
}

fn main() {
    let data = [
        ("Matematik".to_string(), vec![85.0, 90.0, 78.0]),
        ("Kosong".to_string(), vec![]),
        ("Sains".to_string(), vec![70.0]),
    ];
    for (nama, min, max) in stat(&data) {
        println!("{nama}: {min} – {max}");
    }
}
```

Output:

```text
Matematik: 78 – 90
Sains: 70 – 70
```

`let [pertama, baki @ ..] = … else` mengendalikan `Vec` kosong dan mengambil nilai pertama dalam satu langkah. Nama
dipinjam (`&str`), jadi tiada `clone()`.
</details>

---

# BAB 8: Destructuring dengan References 🔗

## Ke Mana Perginya `&`?

Bila pattern biasa bertemu **reference**, `&` ditolak masuk ke setiap binding (*match ergonomics*):

```rust
fn jenis<T>(_: &T) -> &'static str {
    std::any::type_name::<T>()
}

fn main() {
    let p = (1_i32, 2.5_f64);

    let (a, b) = p; // nilai → nilai
    println!("p       : {} {}", jenis(&a), jenis(&b));
    let (a, b) = &p; // & masuk ke dalam setiap binding
    println!("&p      : {} {}", jenis(&a), jenis(&b));
    let &(a, b) = &p; // `&` dalam pattern membuka reference, isinya disalin
    println!("&(..)   : {} {}", jenis(&a), jenis(&b));
    let (ref a, b) = p; // ref: pinjam SATU medan sahaja
    println!("ref a   : {} {}", jenis(&a), jenis(&b));

    let mut kedudukan = (10, 20);
    let (x, y) = &mut kedudukan; // dua pinjaman mutable ke medan berlainan
    std::mem::swap(x, y);
    *x += 1;
    println!("{kedudukan:?}");
}
```

Output:

```text
p       : i32 f64
&p      : &i32 &f64
&(..)   : i32 f64
ref a   : &i32 f64
(21, 10)
```

```text
 let (a, b)  =  p          a: i32     b: f64       pindah / salin
 let (a, b)  = &p          a: &i32    b: &f64      pinjam semua
 let &(a, b) = &p          a: i32     b: f64       buka &, salin (mesti Copy)
 let (ref a, b) = p        a: &i32    b: f64       pinjam satu, salin satu
```

`let (x, y) = &mut kedudukan` memberi **dua** `&mut` serentak. Borrow checker membenarkannya kerana medannya berlainan.

> ⚠️ **Edition 2024:** di dalam pattern yang sudah meminjam (`let (..) = &p`), menulis `ref`, `mut` atau `&` lagi ialah ralat:
> `let (mut a, b) = &p;` → "cannot mutably bind by value within an implicitly-borrowing pattern". Lihat
> [Match › Ralat 6](match_advanced.md#ralat-6-edition-2024--ref-dalam-pattern-yang-sudah-meminjam).

## Pattern Tidak Melakukan Deref

Panggilan method membuka `Box`, `String` dan `Vec` secara automatik. Pattern **tidak**. Buka sendiri dahulu:

```rust
enum Senarai {
    Sambung(i32, Box<Senarai>),
    Tamat,
}

use Senarai::{Sambung, Tamat};

fn jumlah(s: &Senarai) -> i32 {
    match s {
        // `baki` ialah &Box<Senarai>; panggilan fungsi yang melakukan deref, bukan pattern
        Sambung(n, baki) => n + jumlah(baki),
        Tamat => 0,
    }
}

fn main() {
    let kotak = Box::new((1, String::from("isi")));
    let (n, teks) = *kotak; // `*` dahulu; Box membenarkan isinya dipindah keluar
    println!("{n} {teks}");

    let arahan = String::from("mula");
    match arahan.as_str() {
        "mula" => println!("bermula"),
        _ => println!("?"),
    }

    println!("{}", jumlah(&Sambung(1, Box::new(Sambung(2, Box::new(Tamat))))));
}
```

Output:

```text
1 isi
bermula
3
```

| Anda ada | Tulis | Supaya pattern melihat |
|---|---|---|
| `Vec<T>` | `v.as_slice()` atau `&v[..]` | `&[T]` |
| `String` | `s.as_str()` | `&str` |
| `Box<(A, B)>` | `*kotak` (pindah) atau `&*kotak` (pinjam) | `(A, B)` |

---

# BAB 9: Pattern Lanjutan & Edge Cases 🎯

## `_`, `_x` dan `..`: Siapa yang Dilepaskan, Bila?

`_` bukan pembolehubah. Ia tidak mengikat, jadi ia tidak **memegang** apa-apa. Di sini setiap `Kunci` mencetak apabila
dilepaskan:

```rust
struct Kunci(&'static str);

impl Drop for Kunci {
    fn drop(&mut self) {
        println!("  lepas {}", self.0);
    }
}

fn main() {
    let _ = Kunci("A");
    println!("selepas `let _ = ..`");

    let _b = Kunci("B");
    println!("selepas `let _b = ..`");

    let c = Kunci("C");
    let _ = c; // tidak memindahkan apa-apa
    println!("c masih boleh digunakan: {}", c.0);

    let (_, e) = (Kunci("D"), Kunci("E"));
    println!("selepas `let (_, e) = ..`, e = {}", e.0);

    println!("hujung main");
}
```

Output:

```text
  lepas A
selepas `let _ = ..`
selepas `let _b = ..`
c masih boleh digunakan: C
  lepas D
selepas `let (_, e) = ..`, e = E
hujung main
  lepas E
  lepas C
  lepas B
```

| Kod | Nilai dilepaskan |
|---|---|
| `let _ = Kunci("A");` | **Serta-merta**, di hujung pernyataan |
| `let _b = Kunci("B");` | Di hujung skop (`_` di hadapan hanya mendiamkan amaran) |
| `let _ = c;` | **Tiada apa-apa berlaku**: `c` tidak dipindahkan |
| `let (_, e) = (D, E);` | D di hujung pernyataan, E di hujung skop |

Ini penting untuk apa-apa yang melakukan kerja semasa `Drop`: guard lock, fail sementara, span log. Bagi lock, compiler
menangkapnya: `let _ = m.lock();` ditolak oleh lint `let_underscore_lock`. Bagi jenis anda sendiri, tiada siapa menegur.

## Irrefutable vs Refutable Patterns

**Irrefutable** = tidak mungkin gagal, jadi `let`, `for` dan parameter menerimanya. **Refutable** = mungkin gagal, jadi perlu
`if let`, `let else` atau `match`.

```rust
struct Titik {
    x: i32,
    y: i32,
}

fn port(s: &str) -> Option<u16> {
    // Pattern bersarang yang refutable: Ok, DAN sekurang-kurangnya 1
    let Ok(p @ 1..) = s.parse::<u16>() else {
        return None;
    };
    Some(p)
}

fn main() {
    // Irrefutable: tiada nilai jenis ini yang boleh gagal
    let (a, b) = (1, 2);
    let [p, q] = [3, 4];
    let Titik { x, y } = Titik { x: 5, y: 6 };
    let Ok(n) = Ok::<i32, std::convert::Infallible>(7); // Err mustahil wujud
    println!("{a}{b}{p}{q}{x}{y}{n}");

    println!("{:?} {:?} {:?}", port("8080"), port("0"), port("abc"));
}
```

Output:

```text
1234567
Some(8080) None None
```

| Pattern | Jenis | |
|---|---|---|
| `(a, b)`, `Titik { x, .. }`, `Sen(n)` | tuple, struct | irrefutable |
| `[a, b, c]` | `[T; 3]` | irrefutable: saiz dalam jenis |
| `[a, b, c]` | `&[T]` | refutable: panjang tidak diketahui |
| `Some(x)`, `Ok(x)`, `1..=5` | enum, julat | refutable |
| `Ok(x)` | `Result<T, Infallible>` | irrefutable: `Err` mustahil |

`Ok(p @ 1..)` menguji dua perkara dalam satu pattern: teks itu `u16` yang sah, dan bukan `0`. Pattern refutable dalam `let` biasa
memberi E0005: lihat [Match › Ralat 3](match_advanced.md#ralat-3-e0005--pattern-refutable-dalam-let).

## Nama dalam Pattern Mencipta, Bukan Membandingkan

```rust
const HAD: i32 = 10;

fn semak(n: i32) -> &'static str {
    match n {
        HAD => "sama dengan had", // const: dibandingkan
        _ => "lain",
    }
}

fn main() {
    let y = Some(10);
    if let Some(y) = y {
        println!("dalam: {y}"); // y baru, menutupi y luar
    }
    println!("luar : {y:?}");

    println!("{} / {}", semak(10), semak(3));
}
```

Output:

```text
dalam: 10
luar : Some(10)
sama dengan had / lain
```

`if let Some(y) = y` mencipta `y` baru; yang luar tidak berubah. Pengecualiannya `const` (dan varian enum): `HAD`
**dibandingkan**. Jika nama `const` itu tersalah eja, ia menjadi pembolehubah baru yang menerima semua nilai: lihat
[Match › Ralat 4](match_advanced.md#ralat-4-amaran--lengan-tidak-boleh-dicapai-dan-bug-sebenar).

---

# 🔬 Di Bawah Tabir

1. **Pattern ialah ujian + salinan.** Compiler menukar pattern kepada pemeriksaan (tag enum, panjang slice, literal) dan
   kemudian membaca medan pada offset yang sudah diketahui. Destructuring sendiri tidak memperuntukkan heap;
   `badan @ ..` pada slice hanyalah pointer dan panjang baru.
2. **Pindah berlaku per binding.** `let Pekerja { nama, .. } = p` memindahkan `nama` sahaja. Medan di bawah `..` kekal dalam `p`
   dan dilepaskan bersama `p`.
3. **`Drop` menghalang pembongkaran.** Jenis yang implement `Drop` tidak boleh dipecahkan dengan memindahkan medannya
   (E0509), kerana `drop` memerlukan nilai yang utuh. Pinjam (`= &k`) masih dibenarkan. Lihat
   [Move vs Copy](move_vs_copy.md).
4. **Panjang yang diuji ialah panjang yang dijamin.** Dalam lengan `[a, .., z]`, slice pasti ada sekurang-kurangnya **dua**
   elemen; `a` dan `z` tidak mungkin elemen yang sama. Makmal di bawah bergantung pada jaminan ini.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0027 — medan baru tidak disebut

```rust,compile_fail,E0027
struct Tetapan {
    port: u16,
    pool_max: u32,
    had_masa: u32, // medan baru
}

fn papar(t: &Tetapan) -> String {
    let Tetapan { port, pool_max } = t;
    format!("port={port} pool_max={pool_max}")
}

fn main() {
    println!("{}", papar(&Tetapan { port: 80, pool_max: 1, had_masa: 30 }));
}
```

```text
error[E0027]: pattern does not mention field `had_masa`
 --> src/main.rs:8:9
  |
8 |     let Tetapan { port, pool_max } = t;
  |         ^^^^^^^^^^^^^^^^^^^^^^^^^^ missing field `had_masa`
  |
help: include the missing field in the pattern
  |
8 |     let Tetapan { port, pool_max, had_masa } = t;
  |                                 ++++++++++
help: if you don't care about this missing field, you can explicitly ignore it
  |
8 |     let Tetapan { port, pool_max, had_masa: _ } = t;
  |                                 +++++++++++++
help: or always ignore missing fields here
  |
8 |     let Tetapan { port, pool_max, .. } = t;
  |                                 ++++
```

Ralat yang **anda mahukan**. Compiler menawarkan tiga jalan: guna medan itu, abaikan dengan sedar (`had_masa: _`), atau
`..`. Yang ketiga mematikan penggera ini selama-lamanya.

## Ralat 2: E0023 — bilangan medan varian salah

```rust,compile_fail,E0023
enum Arahan {
    Pindah(i32, i32, i32), // z baru ditambah
    Henti,
}

fn main() {
    for a in [Arahan::Pindah(1, 2, 3), Arahan::Henti] {
        match a {
            Arahan::Pindah(x, y) => println!("{x},{y}"),
            Arahan::Henti => println!("henti"),
        }
    }
}
```

```text
error[E0023]: this pattern has 2 fields, but the corresponding tuple variant has 3 fields
 --> src/main.rs:9:28
  |
2 |     Pindah(i32, i32, i32), // z baru ditambah
  |            ---  ---  --- tuple variant has 3 fields
...
9 |             Arahan::Pindah(x, y) => println!("{x},{y}"),
  |                            ^  ^ expected 3 fields, found 2
  |
help: use `_` to explicitly ignore each field
  |
9 |             Arahan::Pindah(x, y, _) => println!("{x},{y}"),
  |                                +++
```

`Pindah(x, y, _)` membuang z sahaja; `Pindah(x, y, ..)` membuang z dan apa-apa selepasnya. Jika varian sudah ada tiga
medan sejenis, pertimbangkan varian bernama: `Pindah { x, y, z }`.

## Ralat 3: E0527 — array tidak sama panjang

```rust,compile_fail,E0527
fn main() {
    let ip = [192, 168, 1, 10];
    let [a, b, c] = ip;
    println!("{a}.{b}.{c}");
}
```

```text
error[E0527]: pattern requires 3 elements but array has 4
 --> src/main.rs:3:9
  |
3 |     let [a, b, c] = ip;
  |         ^^^^^^^^^ expected 4 elements
```

Saiz array sebahagian daripada jenis, jadi kesilapan ini ditangkap sebelum program berjalan. Guna `[a, b, c, _]` atau
`[a, b, ..]`.

## Ralat 4: E0529 — slice pattern pada `Vec`

```rust,compile_fail,E0529
fn main() {
    let bahagian: Vec<&str> = "tambah 10".split(' ').collect();
    match bahagian {
        [arahan, nilai] => println!("{arahan} → {nilai}"),
        _ => println!("format salah"),
    }
}
```

```text
error[E0529]: expected an array or slice, found `Vec<&str>`
 --> src/main.rs:4:9
  |
4 |         [arahan, nilai] => println!("{arahan} → {nilai}"),
  |         ^^^^^^^^^^^^^^^ pattern cannot match with input type `Vec<&str>`
  |
help: consider slicing here
  |
3 |     match bahagian[..] {
  |                   ++++
```

`Vec` ialah struct, bukan slice. Cadangan compiler (`bahagian[..]`) berjaya di sini kerana `&str` ialah `Copy`; dengan
`Vec<String>` ia memberi E0508 pula. `bahagian.as_slice()` berjaya untuk kedua-duanya.

## Ralat 5: E0507 — `&` dalam pattern memindahkan isinya

```rust,compile_fail,E0507
fn main() {
    let staf = vec![(1, String::from("Aina")), (2, String::from("Badrul"))];
    for &(id, nama) in &staf {
        println!("{id}: {nama}");
    }
}
```

```text
error[E0507]: cannot move out of a shared reference
 --> src/main.rs:3:24
  |
3 |     for &(id, nama) in &staf {
  |               ----     ^^^^^
  |               |
  |               data moved here because `nama` has type `String`, which does not implement the `Copy` trait
  |
help: consider borrowing the pattern binding
  |
3 |     for &(id, ref nama) in &staf {
  |               +++
```

`&(id, nama)` membuka reference dan cuba mengambil `String` itu **keluar** daripada `staf`. Yang paling mudah: buang `&`,
tulis `for (id, nama) in &staf`, dan biarkan `&` masuk ke setiap binding.

## Versi Betul

```rust
struct Tetapan {
    port: u16,
    pool_max: u32,
    had_masa: u32,
}

fn main() {
    // 1. E0027: putuskan untuk setiap medan
    let t = Tetapan { port: 80, pool_max: 1, had_masa: 30 };
    let Tetapan { port, pool_max, had_masa } = &t;
    println!("port={port} pool_max={pool_max} had_masa={had_masa}");

    // 3. E0527: `..` untuk baki
    let [a, b, ..] = [192, 168, 1, 10];
    println!("{a}.{b}");

    // 4. E0529: slice, bukan Vec
    let bahagian: Vec<&str> = "tambah 10".split(' ').collect();
    match bahagian.as_slice() {
        [arahan, nilai] => println!("{arahan} → {nilai}"),
        _ => println!("format salah"),
    }

    // 5. E0507: buang `&` daripada pattern
    let staf = vec![(1, String::from("Aina")), (2, String::from("Badrul"))];
    for (id, nama) in &staf {
        println!("{id}: {nama}");
    }

    // Vec → array dengan saiz pasti
    let Ok([x, y, z]) = <[i32; 3]>::try_from(vec![1, 2, 3]) else {
        panic!("bukan tiga item");
    };
    println!("{}", x + y + z);
}
```

Output:

```text
port=80 pool_max=1 had_masa=30
192.168
tambah → 10
1: Aina
2: Badrul
6
```

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Yang berlaku (diuji) |
|---|---|
| `Titik { x, z, .. }` tetapi tiada medan `z` | E0026, dengan cadangan nama yang hampir |
| `let (a, a) = (1, 2)` | E0416: nama yang sama dua kali dalam satu pattern |
| `E::A(x) \| E::B(y)` | E0408: setiap pilihan mesti mengikat nama yang sama |
| `[.., x, ..]` | Ralat: `..` hanya sekali bagi setiap slice pattern |
| `let (a, b) = (1, 2, 3)` | E0308: tuple 3 elemen lawan 2. Tambah `..` |
| `(a, b) = (b, a)` tanpa `mut` | E0384: tugasan memerlukan `let (mut a, mut b)` |
| Struct ada medan private dari modul lain | E0451 jika medan itu disebut; tulis `..` |
| `let (x, y) = kotak` dengan `Box<(A, B)>` | E0308; guna `*kotak` |

---

# 🏗️ Makmal: Pembaca Fail Tetapan

Bina semula pembaca daripada Senario, dengan satu janji: **tiada nilai ditukar senyap**. `1` ialah nombor. Jenis yang salah
ialah ralat, bukan lalai. (Config daripada environment dan mengumpul ralat: [Configuration Management](config_management.md).)

## Kod Permulaan

Simpan sebagai `src/main.rs`. Ia compile tanpa amaran; `cargo run` panic pada `todo!()` pertama. Baca `muat` dan
`Tetapan::daripada` dahulu: kedua-duanya sudah siap dan penuh dengan pattern bersarang.

```rust
//! Makmal: Pembaca Fail Tetapan — tiada nilai ditukar atau hilang senyap.
#![allow(unused)] // buang baris ini selepas semua tugasan siap

use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

#[derive(Debug, Clone, PartialEq)]
enum Nilai {
    Nombor(i64),
    Bool(bool),
    Teks(String),
    Senarai(Vec<Nilai>),
}

#[derive(Debug, PartialEq)]
enum Rosak {
    BukanKunciNilai,
    NilaiTidakSah(String),
    KunciBerulang(String),
}

#[derive(Debug, PartialEq)]
enum Salah {
    Tiada(&'static str),
    Jenis { kunci: &'static str, dapat: Nilai },
    Julat { kunci: &'static str, nilai: i64 },
}

#[derive(Debug, PartialEq)]
struct Tetapan {
    nama: String,
    port: u16,
    pool_max: u32,
    kata_laluan: String,
}

type Peta = BTreeMap<String, Nilai>;

impl fmt::Display for Nilai {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Nilai::Nombor(n) => write!(f, "{n}"),
            Nilai::Bool(b) => write!(f, "{b}"),
            Nilai::Teks(t) => write!(f, "{t:?}"),
            Nilai::Senarai(v) => {
                let isi: Vec<String> = v.iter().map(|n| n.to_string()).collect();
                write!(f, "[{}]", isi.join(", "))
            }
        }
    }
}

/// Baca semua baris. Baris rosak dilaporkan bersama nombornya.
fn muat(teks: &str) -> (Peta, Vec<(usize, Rosak)>) {
    let (mut peta, mut rosak) = (Peta::new(), Vec::new());
    for (i, baris) in teks.lines().enumerate() {
        let baris = baris.trim();
        if baris.is_empty() || baris.starts_with('#') {
            continue;
        }
        let masalah = match baris.split_once('=').map(|(k, n)| (k.trim(), urai_nilai(n))) {
            None | Some(("", _)) => Rosak::BukanKunciNilai,
            Some((kunci, None)) => Rosak::NilaiTidakSah(kunci.into()),
            Some((kunci, Some(_))) if peta.contains_key(kunci) => Rosak::KunciBerulang(kunci.into()),
            Some((kunci, Some(nilai))) => {
                peta.insert(kunci.into(), nilai);
                continue;
            }
        };
        rosak.push((i + 1, masalah));
    }
    (peta, rosak)
}

impl Tetapan {
    fn daripada(peta: &Peta) -> Result<Self, Salah> {
        let n = nombor(peta, "port", 3000)?;
        let Ok(port @ 1..) = u16::try_from(n) else {
            return Err(Salah::Julat { kunci: "port", nilai: n });
        };
        let n = nombor(peta, "pool_max", 10)?;
        let Ok(pool_max @ 1..) = u32::try_from(n) else {
            return Err(Salah::Julat { kunci: "pool_max", nilai: n });
        };
        Ok(Tetapan {
            nama: teks(peta, "nama")?,
            port,
            pool_max,
            kata_laluan: teks(peta, "kata_laluan")?,
        })
    }
}

/// Tugasan 1: satu nilai → `Nilai`, atau `None` jika bentuknya tidak dikenali.
fn urai_nilai(teks: &str) -> Option<Nilai> {
    todo!("tugasan 1")
}

/// Tugasan 2a: tiada → lalai; nombor → nombor; jenis lain → ralat, BUKAN lalai.
fn nombor(peta: &Peta, kunci: &'static str, lalai: i64) -> Result<i64, Salah> {
    todo!("tugasan 2a")
}

/// Tugasan 2b: medan wajib. Tiada → `Salah::Tiada`.
fn teks(peta: &Peta, kunci: &'static str) -> Result<String, Salah> {
    todo!("tugasan 2b")
}

/// Tugasan 3: satu baris untuk log. Kata laluan tidak boleh keluar, medan baru tidak boleh terlupa.
fn papar(t: &Tetapan) -> String {
    todo!("tugasan 3")
}

/// Tugasan 4: `+` ditambah, `-` dibuang, `~` berubah; ikut abjad.
fn beza(lama: &Peta, baru: &Peta) -> Vec<String> {
    todo!("tugasan 4")
}

const FAIL: &str = r#"# tetapan servis
nama = "Servis Contoh"
port = 8080
pool_max = 1
kata_laluan = "rahsia"
peranan = ["admin", "audit"]
had_masa = 300 # saat
debug true
port = 9090
tajuk = "
"#;

fn main() {
    let (peta, rosak) = muat(FAIL);
    for (baris, masalah) in &rosak {
        println!("baris {baris}: {masalah:?}");
    }
    match Tetapan::daripada(&peta) {
        Ok(t) => println!("{}", papar(&t)),
        Err(e) => println!("ralat: {e:?}"),
    }

    let (salah, _) = muat("port = \"8080\"");
    println!("{:?}", Tetapan::daripada(&salah));

    let (lama, _) = muat("pool_max = 1\ndebug = true\nperanan = [\"admin\"]");
    let (baru, _) = muat("pool_max = 5\ndebug = true\nhad_masa = 30");
    for b in beza(&lama, &baru) {
        println!("{b}");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn satu_ialah_nombor_dan_petikan_tunggal_ditolak() {
        assert_eq!(urai_nilai(" 1 "), Some(Nilai::Nombor(1)));
        assert_eq!(urai_nilai("true"), Some(Nilai::Bool(true)));
        assert_eq!(urai_nilai("\"\""), Some(Nilai::Teks(String::new())));
        for buruk in ["\"", "", "inf", "300 # saat", "\"a\" x \"b\""] {
            assert_eq!(urai_nilai(buruk), None, "{buruk}");
        }
    }

    #[test]
    fn senarai_kosong_dan_item_rosak() {
        assert_eq!(urai_nilai("[ ]"), Some(Nilai::Senarai(vec![])));
        assert_eq!(
            urai_nilai("[1, \"é\"]"),
            Some(Nilai::Senarai(vec![Nilai::Nombor(1), Nilai::Teks("é".into())]))
        );
        assert_eq!(urai_nilai("[\"a,b\"]"), None); // ditolak, bukan dipecah dua
    }

    #[test]
    fn lalai_hanya_bila_kunci_tiada() {
        let (peta, _) = muat("pool_max = 1\nport = \"8080\"\nnama = 5");
        assert_eq!(nombor(&peta, "pool_max", 10), Ok(1));
        assert_eq!(nombor(&peta, "had_masa", 30), Ok(30));
        let dapat = Nilai::Teks("8080".into());
        assert_eq!(nombor(&peta, "port", 3000), Err(Salah::Jenis { kunci: "port", dapat }));
        assert_eq!(teks(&peta, "kata_laluan"), Err(Salah::Tiada("kata_laluan")));
        assert!(matches!(teks(&peta, "nama"), Err(Salah::Jenis { kunci: "nama", .. })));
    }

    #[test]
    fn papar_tidak_membocorkan_rahsia() {
        let t = Tetapan {
            nama: "S".into(),
            port: 80,
            pool_max: 1,
            kata_laluan: "rahsia".into(),
        };
        assert_eq!(papar(&t), "S: port=80 pool_max=1 kata_laluan=***");
    }

    #[test]
    fn beza_tiga_jenis_perubahan() {
        let (lama, _) = muat("a = 1\nb = 2\nc = 3");
        let (baru, _) = muat("b = 2\nc = 4\nd = 5");
        assert_eq!(beza(&lama, &baru), ["- a = 1", "~ c: 3 → 4", "+ d = 5"]);
    }
}
```

## Tugasan

1. **`urai_nilai`** (slice pattern pada bait) — `match teks.trim().as_bytes()`. Petikan tunggal `"`, teks tanpa petikan, dan
   komen di hujung nilai mesti menjadi `None`. `["a,b"]` belum disokong: **tolak**, jangan pecahkan kepada dua.
2. **`nombor` dan `teks`** — tiga keadaan, tiga lengan: tiada, jenis betul, jenis salah.
3. **`papar`** — buka `Tetapan` **tanpa** `..`. Kata laluan dipapar sebagai `***`.
4. **`beza`** — `match` pada tuple `(lama.get(k), baru.get(k))`. Tulis semua empat gabungan, tanpa `_`.

**Output yang dijangka:**

```text
baris 7: NilaiTidakSah("had_masa")
baris 8: BukanKunciNilai
baris 9: KunciBerulang("port")
baris 10: NilaiTidakSah("tajuk")
Servis Contoh: port=8080 pool_max=1 kata_laluan=***
Err(Jenis { kunci: "port", dapat: Teks("8080") })
+ had_masa = 30
- peranan = ["admin"]
~ pool_max: 1 → 5
```

<details>
<summary>💡 Petunjuk 1 — petikan dengan selamat</summary>

`[b'"', dalam @ .., b'"']` memerlukan **dua** bait yang berlainan, jadi `"` sahaja tidak sepadan. Di dalam lengan itu,
`teks[1..teks.len() - 1]` tidak mungkin panic: panjangnya sudah dijamin, dan petikan ialah satu bait dalam UTF-8.
</details>

<details>
<summary>💡 Petunjuk 2 — senarai</summary>

`"".split(',')` memberi **satu** item kosong, bukan sifar. Tangani `[]` dalam lengannya sendiri. Untuk yang lain,
`.map(urai_nilai).collect::<Option<Vec<_>>>()` menjadi `None` sebaik sahaja satu item rosak.
</details>

<details>
<summary>💡 Petunjuk 3 — `beza`</summary>

Kumpul kunci kedua-dua peta dalam `BTreeSet` (unik dan tersusun), kemudian `filter_map`. Lengan `(Some(a), Some(b)) if a != b`
mesti berada sebelum `(Some(_), Some(_))`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan lima fungsi `todo!()`:

```rust,ignore
/// Tugasan 1: satu nilai → `Nilai`, atau `None` jika bentuknya tidak dikenali.
fn urai_nilai(teks: &str) -> Option<Nilai> {
    let teks = teks.trim();
    match teks.as_bytes() {
        b"true" => Some(Nilai::Bool(true)),
        b"false" => Some(Nilai::Bool(false)),
        // Dua petikan BERLAINAN: slice mesti sekurang-kurangnya 2 bait, jadi [1..len-1] selamat
        [b'"', dalam @ .., b'"'] if !dalam.contains(&b'"') => {
            Some(Nilai::Teks(teks[1..teks.len() - 1].to_string()))
        }
        [b'[', dalam @ .., b']'] if dalam.trim_ascii().is_empty() => Some(Nilai::Senarai(vec![])),
        [b'[', .., b']'] => teks[1..teks.len() - 1]
            .split(',')
            .map(urai_nilai)
            .collect::<Option<Vec<_>>>()
            .map(Nilai::Senarai),
        _ => teks.parse().ok().map(Nilai::Nombor),
    }
}

/// Tugasan 2a: tiada → lalai; nombor → nombor; jenis lain → ralat, BUKAN lalai.
fn nombor(peta: &Peta, kunci: &'static str, lalai: i64) -> Result<i64, Salah> {
    match peta.get(kunci) {
        None => Ok(lalai),
        Some(Nilai::Nombor(n)) => Ok(*n),
        Some(lain) => Err(Salah::Jenis { kunci, dapat: lain.clone() }),
    }
}

/// Tugasan 2b: medan wajib. Tiada → `Salah::Tiada`.
fn teks(peta: &Peta, kunci: &'static str) -> Result<String, Salah> {
    match peta.get(kunci) {
        None => Err(Salah::Tiada(kunci)),
        Some(Nilai::Teks(t)) => Ok(t.clone()),
        Some(lain) => Err(Salah::Jenis { kunci, dapat: lain.clone() }),
    }
}

/// Tugasan 3: satu baris untuk log. Kata laluan tidak boleh keluar, medan baru tidak boleh terlupa.
fn papar(t: &Tetapan) -> String {
    let Tetapan { nama, port, pool_max, kata_laluan: _ } = t;
    format!("{nama}: port={port} pool_max={pool_max} kata_laluan=***")
}

/// Tugasan 4: `+` ditambah, `-` dibuang, `~` berubah; ikut abjad.
fn beza(lama: &Peta, baru: &Peta) -> Vec<String> {
    let kunci: BTreeSet<&String> = lama.keys().chain(baru.keys()).collect();
    kunci
        .into_iter()
        .filter_map(|k| match (lama.get(k), baru.get(k)) {
            (None, Some(b)) => Some(format!("+ {k} = {b}")),
            (Some(a), None) => Some(format!("- {k} = {a}")),
            (Some(a), Some(b)) if a != b => Some(format!("~ {k}: {a} → {b}")),
            (Some(_), Some(_)) | (None, None) => None,
        })
        .collect()
}
```

Buang `#![allow(unused)]`, kemudian `cargo test` → `5 passed` (ujian sudah ada dalam kod permulaan).

**Kenapa begini:**

- `Some(lain) => Err(..)` ialah pembetulan bagi seluruh Senario. Versi lama menulis `_ => None` di tempat yang sama.
- `urai_nilai` menolak `inf` kerana nilainya `i64`. Versi lama guna `f64`, jadi `nama = inf` menjadi nombor infiniti.
- Dalam `beza`, `(None, None)` mustahil kerana setiap kunci datang daripada salah satu peta. Ia tetap ditulis: lebih baik
  daripada `_` yang turut menelan gabungan lain.
</details>

## 🏆 Cabaran

1. Tambah medan `had_masa: u32` pada `Tetapan`. Compiler menunjuk **dua** tempat dalam kod (E0063 dan E0027) dan satu lagi dalam
   ujian. Kemudian tukar `papar` kepada `{ nama, port, pool_max, .. }` dan cuba lagi. Penggera mana yang hilang?
2. `beza` akan mencetak kata laluan jika ia berubah. Tambah satu lengan supaya hasilnya `~ kata_laluan: ***`, dan satu ujian.
3. Sokong koma di dalam petikan: `["a,b", "c"]` → dua item.
4. **Protokol binari:** `fn urai(paket: &[u8]) -> Option<(u8, &[u8])>` untuk paket `[jenis, panjang, isi…]`, dengan
   `[jenis, panjang, isi @ ..]` dan guard yang memastikan `isi.len()` sama dengan `panjang`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

E0027 dalam `papar`. E0063 dalam `Tetapan::daripada` kekal, kerana membina struct memerlukan semua medan. Tetapi sebaik sahaja anda membetulkannya:

```rust,ignore
        let n = nombor(peta, "had_masa", 30)?;
        let Ok(had_masa) = u32::try_from(n) else {
            return Err(Salah::Julat { kunci: "had_masa", nilai: n });
        };
        Ok(Tetapan {
            nama: teks(peta, "nama")?,
            port,
            pool_max,
            kata_laluan: teks(peta, "kata_laluan")?,
            had_masa,
        })
```

program itu compile, dan baris log diam-diam tidak menyebut `had_masa`. Tiada siapa bertanya: patutkah medan ini dipaparkan, atau ia rahsia? Tanpa `..`, soalan itu ditanya setiap kali struct berubah:

```rust,ignore
fn papar(t: &Tetapan) -> String {
    let Tetapan { nama, port, pool_max, kata_laluan: _, had_masa } = t;
    format!("{nama}: port={port} pool_max={pool_max} had_masa={had_masa} kata_laluan=***")
}
```

Ujian `papar_tidak_membocorkan_rahsia` perlu dikemas kini juga: medan baru itu, dan teks yang dijangka.

</details>

<details><summary>Jawapan 2</summary>

Lengan ini mesti yang **pertama**:

```rust,ignore
        .filter_map(|k| match (lama.get(k), baru.get(k)) {
            (a, b) if k.as_str() == "kata_laluan" => (a != b).then(|| format!("~ {k}: ***")),
            (None, Some(b)) => Some(format!("+ {k} = {b}")),
```

```rust,ignore
    #[test]
    fn beza_tidak_membocorkan_rahsia() {
        let (lama, _) = muat("kata_laluan = \"lama123\"");
        let (baru, _) = muat("kata_laluan = \"baru456\"");
        assert_eq!(beza(&lama, &baru), ["~ kata_laluan: ***"]);
        assert_eq!(beza(&Peta::new(), &baru), ["~ kata_laluan: ***"]); // ditambah
        assert_eq!(beza(&lama, &Peta::new()), ["~ kata_laluan: ***"]); // dibuang
        assert!(beza(&lama, &lama).is_empty());
    }
```

Jika lengan itu diletakkan pada `(Some(a), Some(b))` sahaja, kata laluan yang **ditambah** atau **dibuang** masih dicetak penuh oleh dua lengan di atasnya.

Ada satu lagi kebocoran: `kata_laluan = 12345` tanpa petikan memberi `Salah::Jenis { dapat: Nombor(12345), .. }`, dan `main` mencetaknya. Bagi kunci rahsia, jangan bawa nilainya dalam ralat.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
/// Pisah pada koma, kecuali koma di dalam petikan.
fn pisah(teks: &str) -> impl Iterator<Item = &str> {
    let mut dalam_petikan = false;
    teks.split(move |c| {
        dalam_petikan ^= c == '"'; // setiap petikan membuka atau menutup
        c == ',' && !dalam_petikan
    })
}
```

Dalam `urai_nilai`, lengan senarai menggunakannya:

```rust,ignore
        [b'[', .., b']'] => pisah(&teks[1..teks.len() - 1])
            .map(urai_nilai)
            .collect::<Option<Vec<_>>>()
            .map(Nilai::Senarai),
```

`["a,b", "c"]` kini dua item. Ujian `senarai_kosong_dan_item_rosak` akan gagal pada baris terakhirnya, dan itu betul: peraturannya sudah berubah. Gantikan baris itu:

```rust,ignore
        let t = |s: &str| Nilai::Teks(s.into());
        assert_eq!(urai_nilai("[\"a,b\", \"c\"]"), Some(Nilai::Senarai(vec![t("a,b"), t("c")])));
        assert_eq!(urai_nilai("[\"a,b, \"c\"]"), None); // petikan tidak ditutup
```

Satu `bool` memadai kerana format ini tidak menyokong `\"` di dalam teks. Jika anda memerlukannya, guna crate `toml`.

</details>

<details><summary>Jawapan 4</summary>

```rust
fn urai(paket: &[u8]) -> Option<(u8, &[u8])> {
    match paket {
        [jenis, panjang, isi @ ..] if isi.len() == usize::from(*panjang) => Some((*jenis, isi)),
        _ => None,
    }
}

fn main() {
    assert_eq!(urai(&[7, 3, b'a', b'b', b'c']), Some((7, &b"abc"[..])));
    assert_eq!(urai(&[7, 0]), Some((7, &[][..]))); // isi kosong sah
    assert_eq!(urai(&[7, 3, b'a']), None); // terpotong
    assert_eq!(urai(&[7, 1, b'a', b'b']), None); // ada baki
    assert_eq!(urai(&[7]), None);
    assert_eq!(urai(&[]), None);
}
```

`panjang` datang daripada pengirim, jadi ia hanya satu dakwaan. Guard itu membandingkannya dengan apa yang benar-benar sampai, dan tiada `paket[2..2 + n]` yang boleh panic.

Besarkan `panjang` kepada `usize`, bukan `isi.len() as u8`: isi sepanjang 256 bait akan menjadi 0, dan paket yang rosak itu diterima.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `simpan(&Pekerja)` mesti menulis setiap medan ke pangkalan data. Pattern terbaik?

- A) `let Pekerja { nama, gaji, .. } = p`  B) `let Pekerja { nama, gaji, bahagian } = p`  C) `p.nama`, `p.gaji`, `p.bahagian`

<details><summary>Jawapan</summary>

**B.** Medan baru menjadi E0027 di sini. Dengan A dan C, medan baru tidak pernah disimpan dan tiada siapa diberitahu.
</details>

**2. Ramal output.**

```rust
struct Fail(&'static str);

impl Drop for Fail {
    fn drop(&mut self) {
        print!("tutup-{} ", self.0);
    }
}

fn main() {
    let _ = Fail("a");
    let _b = Fail("b");
    print!("kerja ");
}
```

<details><summary>Jawapan</summary>

`tutup-a kerja tutup-b`. `let _` melepaskan serta-merta; `let _b` memegang hingga hujung `main`.
</details>

**3. Compile atau tidak?**

```rust
fn main() {
    let mut p = (1, 2);
    let (x, y) = &mut p;
    std::mem::swap(x, y);
    println!("{p:?}");
}
```

<details><summary>Jawapan</summary>

**Compile**, mencetak `(2, 1)`. Satu pinjaman `&mut p` dipecahkan kepada dua `&mut i32` ke medan yang berlainan.
</details>

**4. Cari bug.** Fungsi ini sentiasa memulangkan 0.

```rust,noplayground
fn fibonacci(n: u32) -> u64 {
    let (a, b) = (0, 1);
    for _ in 0..n {
        let (a, b) = (b, a + b);
    }
    a
}
```

<details><summary>Jawapan</summary>

`let` di dalam gelung mencipta pasangan baru. Tulis `let (mut a, mut b) = (0, 1);` di luar dan `(a, b) = (b, a + b);` di
dalam. Amaran `unused variable` pada baris itu ialah petunjuknya.
</details>

**5. Terangkan.** Kenapa `[b'"', .., b'"']` lebih selamat daripada `starts_with('"') && ends_with('"')`?

<details><summary>Jawapan</summary>

Kedua-dua ujian teks itu boleh dipenuhi oleh aksara yang **sama** (`"`), lalu `[1..len-1]` menjadi `[1..0]` dan panic. Slice
pattern menuntut dua kedudukan berlainan, jadi panjang minimum 2 dijamin.
</details>

**6. Senario.** Selepas import, lebar dan tinggi semua gambar tertukar. Kod: `let (lebar, tinggi) = baca_saiz(&fail);`. Compiler
tidak berkata apa-apa. Apa puncanya, dan bagaimana mencegahnya?

<details><summary>Jawapan</summary>

`baca_saiz` memulangkan `(tinggi, lebar)`: dua `u32`, dipadankan ikut kedudukan. Pulangkan `Saiz { lebar, tinggi }`, yang
dipadankan ikut nama.
</details>

---

# 📌 Intipati

- Pattern mencerminkan bentuk nilai: apa yang boleh dibina, boleh dipecahkan.
- Setiap `_` dan `..` ialah keputusan untuk **membuang**. Pastikan ia disengajakan.
- Tinggalkan `..` bila fungsi mesti meliputi setiap medan; compiler akan mengingatkan anda nanti.
- Struct ikut nama, tuple ikut kedudukan. Dua medan sejenis → struct.
- `let _ = x()` melepaskan serta-merta; `let _x = x()` memegang hingga hujung skop.
- `= &nilai` meminjam setiap bahagian. Pattern tidak membuka `Vec`, `String` atau `Box` sendiri.
- Slice pattern menguji **panjang** dan isi sekali gus, jadi indeks di dalam lengannya selamat.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Match & Pattern Matching](match_advanced.md) | Guard, `@`, or-pattern, exhaustiveness |
| [if let, while let, let else](if_let.md) | Pattern refutable dalam aliran kawalan |
| [Move vs Copy](move_vs_copy.md) | Partial move, E0509 |
| [Struct & Enum](struct_enum.md) | Mereka jenis yang dipecahkan di sini |
| [Configuration Management](config_management.md) | Tetapan daripada environment, ralat dikumpul |
| [Modules & Struktur Projek](modules_project_structure.md) | Bab seterusnya; medan private dan `..` |

---

# 📋 Rujukan Pantas — Destructuring Cheat Sheet

```rust,ignore
let (a, _, c) = t;                 let (x, .., z) = t;          // tuple
(a, b) = (b, a);                                                // tugasan, tanpa let
let Titik { x, y: tinggi } = t;    let Titik { x, .. } = &t;    // struct
let Sen(n) = s;                                                 // newtype
let [a, b, c] = [1, 2, 3];                                      // array: saiz pasti

match slice { [] => .., [x] => .., [h, baki @ ..] => .., }      // slice
match e { E::A(x, ..) => .., E::B { medan, .. } => .., E::C => .., }

fn f((x, y): (i32, i32), Titik { x: tx, .. }: &Titik) { .. }    // parameter
v.iter().map(|(k, v)| ..)          v.iter().map(|&(k, v)| ..)   // pinjam / salin (Copy)
let (Some(a), Some(b)) = (x, y) else { return };                // refutable
```

| Nak… | Tulis |
|---|---|
| Ambil satu dua medan | `let S { a, .. } = &s;` |
| Dipaksa semak setiap medan | `let S { a, b, c: _ } = &s;` |
| Tukar dua nilai | `(a, b) = (b, a);` |
| `Vec` kepada tepat N item | `let Ok([a, b]) = <[T; 2]>::try_from(v) else { .. };` |
| Pegang guard hingga hujung skop | `let _guard = ..;`, bukan `let _ = ..;` |

---

*Pattern yang baik menamakan apa yang diambil, dan mengaku apa yang dibuang.* 🦀
