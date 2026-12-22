# 🧱 Asas Bahasa — Pembolehubah, Jenis, Fungsi & Aliran Kawalan

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Head First Rust (Lawatan Pantas)](head-first.md), [Tooling: Editor, fmt, clippy](tooling.md)
>
> 🎯 **Anda akan boleh:**
> - guna `let`, `mut`, shadowing dan `const` dengan sengaja
> - pilih jenis integer, float, `bool`, `char`, tuple dan array yang sesuai, dan kawal overflow
> - tulis fungsi dan bezakan statement dengan expression
> - guna `if`, `loop`, `while`, `for` dan label loop
> - baca dan betulkan 5 ralat asas yang paling biasa
>
> ➡️ **Seterusnya:** [Ownership](ownership.md) · 🔗 **Berkaitan:** [Nombor Besar & Overflow](large_numbers.md), [Type Conversions](type_conversions.md), [Match & Pattern Matching](match_advanced.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: `let`, `mut`, shadowing, `const`/`static`, jenis
> skalar (integer, float, `bool`, `char`), tuple dan array, fungsi, *statement* vs
> *expression*, serta `if`, `loop`, `while` dan `for`. Lawatan pantas ada dalam
> [Head First Rust](head-first.md); bab ini pergi lebih dalam dan menunjukkan ralat sebenar.

---

## 🎬 Senario: Kalkulator Bil Elektrik

Pejabat anda mahu alat kecil untuk menganggar bil elektrik bulanan. Tarifnya bertingkat
(kadar di bawah ialah **rekaan untuk latihan**, bukan tarif sebenar):

```text
kWj pertama 1–200      22 sen sekWj
kWj 201–300            33 sen sekWj
kWj 301–600            52 sen sekWj
kWj melebihi 600       55 sen sekWj
Caj minimum            RM3.00
```

Untuk menulisnya, anda perlu:

- simpan nilai yang **tidak berubah** (kadar, had blok) dan nilai yang **berubah** (baki kWj);
- pilih jenis nombor: wang dalam sen (integer) atau ringgit (perpuluhan)?
- pecahkan kerja kepada fungsi kecil (`kira_bil`, `format_rm`, `kategori`);
- buat keputusan (`if`) dan ulang kerja untuk setiap bacaan meter (`for`).

Semua itu ialah isi bab ini. Di hujung bab, anda akan membina kalkulator ini dalam makmal.

## 🤔 Fikir Dulu

Cuba jawab sebelum membaca. Jawapannya ada dalam bab ini.

1. `let jumlah = 0;` kemudian `jumlah = 10;`. Adakah ini compile? Dalam PHP, ia tiada masalah.
2. Bolehkah `if` memulangkan nilai, seperti `let status = if lulus { "A" } else { "B" };`?
3. `let stok: u8 = 250;` kemudian tambah 10. Apa jadi? Adakah jawapannya sama dalam
   `cargo run` dan `cargo run --release`?
4. Kenapa `fn luas(p: u32, l: u32) -> u32 { p * l; }` gagal, sedangkan tanpa `;` ia betul?

---

## 📦 Visual: Pembolehubah, `mut` dan Shadowing

```text
let x = 5;              ┌───────────┐
                        │ x │   5   │  🔒 terkunci: x = 6; → ralat E0384
                        └───────────┘

let mut y = 5;          ┌───────────┐
y = 6;                  │ y │ 5 → 6 │  🔓 boleh tukar nilai (jenis kekal sama)
                        └───────────┘

let z = "12";           ┌────────────┐
let z: u32 = 12;        │ z │ "12"   │  ← kotak lama (tidak boleh dicapai lagi)
                        └────────────┘
                        ┌────────────┐
                        │ z │ 12     │  ← kotak BARU, nama sama, jenis boleh berbeza
                        └────────────┘
```

**Statement vs expression:**

```text
EXPRESSION menghasilkan nilai:      5 + 3     if a { 1 } else { 2 }     { let t = 2; t * t }
STATEMENT tidak menghasilkan nilai: let x = 5;     x + 1;   ← ";" buang nilai, hasilnya ()

fn kuasa_dua(n: u32) -> u32 {
    n * n        ← tiada ";" → inilah nilai pulangan fungsi
}
```

## 🗃️ Analogi: Kotak Berlabel di Stor

- `let` = anda letak barang dalam kotak dan **lekat label**. Secara lalai kotak itu
  **berkunci**: anda boleh lihat isinya, tetapi tidak boleh menukarnya.
- `let mut` = kotak **tanpa kunci**. Anda boleh tukar isi, tetapi hanya dengan barang yang
  sama jenis (kotak kasut hanya untuk kasut).
- **Shadowing** = anda ambil kotak baru dan lekat label yang **sama**. Kotak lama masih
  di stor sehingga hujung skop, tetapi tiada siapa boleh mencapainya melalui label itu lagi.
- `const` = harga yang dicetak pada katalog: sama di mana-mana, ditentukan sebelum kedai dibuka.

---

## Peta Pembelajaran

```text
Bab 1  → Pembolehubah: let, mut, shadowing, const, static
Bab 2  → Jenis Skalar: integer, float, bool, char (dan overflow)
Bab 3  → Jenis Majmuk: tuple dan array
Bab 4  → Fungsi: parameter, pulangan, statement vs expression
Bab 5  → Aliran Kawalan: if, loop, while, for, label
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 ralat paling biasa
🏗️     → Makmal: Kalkulator Bil Elektrik
```

---

# BAB 1: Pembolehubah 📌

## `let` dan `mut`

```rust
fn main() {
    let kadar = 22;            // tidak boleh ditukar (immutable)
    let mut baki_kwj = 450;    // boleh ditukar (mutable)

    baki_kwj -= 200;           // OK kerana `mut`
    println!("kadar = {kadar}, baki = {baki_kwj}");
}
```

Output:

```text
kadar = 22, baki = 250
```

**Kenapa immutable secara lalai?** Bila anda membaca kod, `let` tanpa `mut` ialah janji:
nilai ini tidak akan berubah. Anda tidak perlu menjejak setiap baris untuk tahu nilainya.
Compiler juga memberi amaran kalau anda tulis `mut` tetapi tidak pernah mengubahnya.

**Inferens jenis.** Compiler meneka jenis daripada nilai dan cara ia digunakan. Integer
tanpa petunjuk lain menjadi `i32`; perpuluhan menjadi `f64`. Tulis jenis bila anda mahu
jenis lain, atau bila compiler tidak dapat meneka:

```rust
fn main() {
    let umur: u8 = 30;
    let harga = 1_250_u32;          // akhiran jenis; `_` hanya untuk mudah dibaca
    let nombor: u32 = "42".parse().unwrap();  // parse perlukan jenis sasaran
    println!("{umur} {harga} {nombor}");
}
```

## Shadowing

Shadowing ialah mengisytihar pembolehubah **baru** dengan nama yang sama:

```rust
fn main() {
    let input = "  450 ";            // &str daripada pengguna
    let input = input.trim();        // masih &str, tanpa ruang
    let input: u32 = input.parse().unwrap();  // kini u32 — jenis BERBEZA, nama sama

    println!("{}", input + 50);
}
```

Output:

```text
500
```

**Shadowing vs `mut`:**

| | `let mut x` lalu `x = …` | `let x = …` sekali lagi (shadowing) |
|---|---|---|
| Jenis boleh berubah? | ❌ Tidak | ✔ Ya |
| Pembolehubah baru? | Tidak, nilai lama ditimpa | Ya, yang lama hanya tersorok |
| Selepas itu boleh ubah? | Ya | Tidak, kecuali ditulis `let mut` |
| Guna bila | Nilai berubah dalam loop atau dari masa ke masa | Langkah transformasi (`trim` → `parse`) |

Shadowing juga ikut skop. Pembolehubah dalam blok `{ }` hanya menyorok yang luar sehingga
hujung blok itu (lihat soalan 3 dalam [Semak Kefahaman](#-semak-kefahaman)).

## `const` dan `static`

```rust
const CAJ_MINIMUM_SEN: u32 = 300;          // jenis WAJIB ditulis
const SAAT_SEHARI: u32 = 24 * 60 * 60;     // dikira semasa compile

static NAMA_APLIKASI: &str = "Kalkulator Bil";

fn main() {
    println!("{NAMA_APLIKASI}: minimum {CAJ_MINIMUM_SEN} sen, {SAAT_SEHARI} saat sehari");
}
```

| | `let` | `const` | `static` |
|---|---|---|---|
| Bila nilai diketahui | Semasa runtime | Semasa compile | Semasa compile |
| Jenis wajib ditulis | Tidak | Ya | Ya |
| Skop | Blok | Mana-mana (boleh di luar fungsi) | Mana-mana |
| Konvensyen nama | `snake_case` | `SCREAMING_SNAKE_CASE` | `SCREAMING_SNAKE_CASE` |
| Alamat memori | Dalam stack fungsi | Tiada alamat tetap: nilai disalin ke setiap tempat ia digunakan | Satu alamat tetap sepanjang program |

**Peraturan praktikal:** guna `const` untuk nilai tetap. `static` jarang diperlukan oleh
pemula; ia penting bila anda perlukan satu lokasi memori sepanjang hayat program (contohnya
`static` dengan `LazyLock`, dalam [Interior Mutability](interior_mutability.md)).

## 🧠 Brain Teaser #1

Yang mana compile?

```rust,compile_fail,E0308,noplayground
// A
let a = 5;
let a = a + 1;

// B
let mut b = 5;
b = "lima";

// C
let c;
c = 10;
println!("{c}");
```

<details>
<summary>👀 Jawapan</summary>

- **A compile.** Shadowing: `a` kedua ialah pembolehubah baru bernilai 6.
- **B gagal (E0308).** `mut` membenarkan nilai berubah, bukan jenis. `b` ialah integer.
- **C compile.** Pembolehubah boleh diisytihar dahulu dan diberi nilai kemudian, asalkan
  ia diberi nilai **tepat sekali** sebelum digunakan pada setiap laluan kod. Kalau ada
  laluan yang terlepas, anda dapat E0381 (lihat [Ralat 5](#ralat-5-e0381--pembolehubah-mungkin-belum-diberi-nilai)).
</details>

---

# BAB 2: Jenis Skalar 🔢

## Integer

```text
Saiz      Bertanda (boleh negatif)       Tidak bertanda (0 ke atas)
8-bit     i8    -128 … 127                u8    0 … 255
16-bit    i16   -32_768 … 32_767          u16   0 … 65_535
32-bit    i32   ±2.1 bilion  (lalai)      u32   0 … 4.29 bilion
64-bit    i64   ±9.2 × 10^18              u64   0 … 1.8 × 10^19
128-bit   i128                            u128
saiz CPU  isize                           usize  ← indeks dan panjang koleksi
```

Pilihan biasa:

- **Kiraan, ID, kuantiti** → `u32` atau `u64`.
- **Indeks dan panjang** (`v.len()`, `v[i]`) → `usize`. Rust tidak menukar jenis secara
  automatik, jadi indeks mesti `usize`.
- **Nilai yang boleh negatif** → `i32` atau `i64`.
- **Wang** → integer dalam **sen** (`u64`/`i64`), bukan `f64`. Sebabnya dalam
  [Currency Handling](currency_handling_rust.md).

Cara menulis literal:

```rust
fn main() {
    let sejuta = 1_000_000;    // garis bawah diabaikan
    let heks = 0xff;           // 255
    let binari = 0b1010;       // 10
    let oktal = 0o17;          // 15
    let bait = b'A';           // u8 bernilai 65
    println!("{sejuta} {heks} {binari} {oktal} {bait}");
}
```

Output:

```text
1000000 255 10 15 65
```

## Overflow: Bila Nombor Melebihi Had

```rust,should_panic
fn main() {
    let mut stok: u8 = 250;
    for _ in 0..10 {
        stok += 1;
    }
    println!("Stok: {stok}");
}
```

Output sebenar dengan `cargo run` (build debug). Contoh ini dijalankan sebagai fail
`src\bin\p1.rs` dalam projek ujian, maka nama fail itu dalam mesej. Nombor dalam kurungan
ialah ID thread, dan berbeza setiap kali:

```text
thread 'main' (75148) panicked at src\bin\p1.rs:4:9:
attempt to add with overflow
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

Kod yang **sama** dengan `cargo run --release`:

```text
Stok: 4
```

Build release mematikan semakan overflow secara lalai (`overflow-checks = false` dalam
profile release), jadi nilai **berbalik** (*wrap*): 255 + 1 = 0, dan seterusnya sampai 4.
Tiada panic dan tiada amaran. Jangan bergantung pada mana-mana tingkah laku itu. Nyatakan
apa yang anda mahu:

```rust
fn main() {
    let stok: u8 = 250;
    println!("{:?}", stok.checked_add(10));    // None   — gagal dengan jelas
    println!("{}", stok.wrapping_add(10));     // 4      — memang mahu berbalik
    println!("{}", stok.saturating_add(10));   // 255    — berhenti di had
    println!("{}", u8::MAX);                   // 255
}
```

Pendalaman (jenis besar, `i128`, crate nombor besar): [Nombor Besar & Overflow](large_numbers.md).

## Float

```rust
fn main() {
    println!("{}", 7 / 2);          // 3    — pembahagian integer membuang baki
    println!("{}", -7 / 2);         // -3   — dipotong ke arah sifar
    println!("{}", -7 % 2);         // -1   — baki ikut tanda yang dibahagi
    println!("{}", 7.0 / 2.0);      // 3.5
    println!("{}", 1.0_f64 / 0.0);  // inf  — float TIDAK panic bila dibahagi sifar
    println!("{}", 0.1 + 0.2);      // 0.30000000000000004
    println!("{}", 0.1 + 0.2 == 0.3);  // false
}
```

Output sebenar:

```text
3
-3
-1
3.5
inf
0.30000000000000004
false
```

- `f64` ialah lalai dan pilihan biasa. `f32` hanya bila memori sangat terhad.
- Float ialah anggaran binari. Jangan bandingkan dengan `==`, dan jangan guna untuk wang.
- **Integer** dibahagi sifar akan panic. **Float** dibahagi sifar memberi `inf` atau `NaN`.

## `bool` dan `char`

```rust
fn main() {
    let aktif: bool = true;
    let gred: char = 'A';           // petikan TUNGGAL = char
    let emoji = '🦀';               // char ialah satu aksara Unicode, bukan satu bait
    let teks = "A";                 // petikan BERGANDA = &str (teks)

    println!("{aktif} {gred} {emoji} {teks}");
    println!("char = {} bait", std::mem::size_of::<char>());
}
```

Output:

```text
true A 🦀 A
char = 4 bait
```

`char` sentiasa 4 bait kerana ia boleh menyimpan mana-mana aksara Unicode. Dalam teks
(`String`/`&str`), aksara disimpan sebagai UTF-8 (1–4 bait). Sebab itu `s.len()` mengira
bait, bukan aksara. Lihat [String vs &str](strings.md).

## Menukar Jenis dengan `as`

```rust
fn main() {
    let n: i32 = 300;
    let negatif: i32 = -1;
    println!("{}", n as u8);          // 44  — 300 tidak muat dalam u8, bit atas dibuang
    println!("{}", negatif as u32);   // 4294967295
    println!("{}", 3.99_f64 as u32);  // 3   — float ke integer dipotong ke arah sifar
    println!("{}", 300.7_f64 as u8);  // 255 — float di luar julat: tepu di had
    println!("{}", f64::NAN as u32);  // 0
}
```

`as` tidak pernah gagal, dan hasilnya boleh salah secara senyap: integer ke integer membuang
bit atas; float ke integer dipotong ke arah sifar dan tepu pada had jenis (NaN menjadi 0). Untuk penukaran yang mungkin tidak
muat, guna `u8::try_from(n)`, yang memulangkan `Result`. Pendalaman:
[Type Conversions](type_conversions.md).

---

# BAB 3: Jenis Majmuk 🧩

## Tuple

Tuple mengumpul beberapa nilai, boleh berlainan jenis, dengan saiz tetap:

```rust
fn main() {
    let bacaan: (&str, u32, bool) = ("Rumah A", 450, true);

    println!("{} guna {} kWj", bacaan.0, bacaan.1);    // akses ikut kedudukan

    let (nama, kwj, aktif) = bacaan;                    // pecahkan (destructure)
    println!("{nama}: {kwj} kWj, aktif = {aktif}");

    let kosong = ();                                    // "unit": tuple kosong
    println!("{kosong:?}");
}
```

Output:

```text
Rumah A guna 450 kWj
Rumah A: 450 kWj, aktif = true
()
```

`()` (unit) ialah nilai bagi "tiada apa-apa". Fungsi tanpa jenis pulangan sebenarnya
memulangkan `()`. Anda akan nampak `()` dalam mesej ralat.

## Array

Array menyimpan nilai **sama jenis** dengan **panjang tetap** yang diketahui semasa compile:

```rust
fn main() {
    let bacaan: [u32; 4] = [150, 200, 250, 450];
    let sifar = [0; 5];                 // [0, 0, 0, 0, 0]

    println!("pertama = {}, panjang = {}", bacaan[0], bacaan.len());
    println!("{sifar:?}");

    for kwj in bacaan {
        print!("{kwj} ");
    }
    println!();
}
```

Output:

```text
pertama = 150, panjang = 4
[0, 0, 0, 0, 0]
150 200 250 450 
```

Panjang adalah sebahagian daripada jenis: `[u32; 4]` dan `[u32; 5]` ialah jenis berbeza.
Perlukan senarai yang boleh bertambah? Guna `Vec<T>` ([Vector](vector.md)). Perbandingan
penuh: [Array](array.md).

**Indeks di luar julat.** Kalau indeks ialah pemalar yang compiler boleh nampak, ia ditolak
semasa `cargo build` / `cargo run`:

```rust,ignore
fn main() {
    let markah = [80, 65, 92];
    println!("{}", markah[3]);
}
```

```text
error: this operation will panic at runtime
 --> src\bin\p3.rs:3:20
  |
3 |     println!("{}", markah[3]);
  |                    ^^^^^^^^^ index out of bounds: the length is 3 but the index is 3
  |
  = note: `#[deny(unconditional_panic)]` on by default
```

⚠️ `cargo check` **tidak** melaporkan ralat ini (diuji pada rustc 1.100.1). Lint
`unconditional_panic` berjalan pada peringkat penjanaan kod, yang dilangkau oleh `cargo check`.
Jadi kod yang "lulus check" masih boleh gagal semasa build.

Kalau indeks datang semasa runtime (contohnya parameter fungsi), program panic. Ia
**tidak** membaca memori di luar array seperti dalam C (output di bawah daripada fail
`src\bin\p2.rs`):

```rust,should_panic
fn ambil(markah: [u32; 3], i: usize) -> u32 {
    markah[i]
}

fn main() {
    let markah = [80, 65, 92];
    println!("{}", ambil(markah, 3));
}
```

```text
thread 'main' (32428) panicked at src\bin\p2.rs:2:5:
index out of bounds: the len is 3 but the index is 3
```

Untuk indeks yang mungkin tidak sah, guna `markah.get(i)`, yang memulangkan `Option`
([Option & Result](option_result.md)).

---

# BAB 4: Fungsi 🔧

## Parameter dan Nilai Pulangan

```rust
fn format_rm(sen: u32) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

fn luas(panjang: u32, lebar: u32) -> u32 {
    panjang * lebar          // expression terakhir tanpa ";" = nilai pulangan
}

fn cetak_tajuk(tajuk: &str) {   // tiada "->" = memulangkan ()
    println!("== {tajuk} ==");
}

fn main() {
    cetak_tajuk("Bil");
    println!("{}", format_rm(6050));
    println!("{}", luas(3, 4));
}
```

Output:

```text
== Bil ==
RM60.50
12
```

Peraturan:

- **Setiap parameter wajib ada jenis.** Rust tidak meneka jenis parameter fungsi.
- **Jenis pulangan** ditulis selepas `->`. Tiada `->` bermakna `()`.
- **Nama fungsi** guna `snake_case`.
- Susunan tidak penting: `main` boleh memanggil fungsi yang ditulis di bawahnya.

## Statement vs Expression

Ini perbezaan paling penting bagi pengguna PHP atau JavaScript. Dalam Rust, hampir semua
benda ialah **expression** (menghasilkan nilai), termasuk blok `{ }` dan `if`:

```rust
fn main() {
    let luas = {
        let panjang = 3;
        let lebar = 4;
        panjang * lebar       // nilai blok
    };
    println!("{luas}");       // 12
}
```

Meletakkan `;` selepas sesuatu expression menjadikannya **statement**: nilainya dibuang,
dan hasilnya `()`. Sebab itu `;` yang tersalah letak pada baris terakhir fungsi menjadi
ralat E0308 (lihat [Ralat 4](#ralat-4-e0308--titik-koma-pada-baris-terakhir-fungsi)).

## Pulang Awal dengan `return`

```rust
fn kadar_diskaun(umur: u32) -> u32 {
    if umur >= 60 {
        return 50;            // keluar awal
    }
    if umur < 12 {
        return 30;
    }
    0                         // kes biasa: expression terakhir
}

fn main() {
    println!("{} {} {}", kadar_diskaun(65), kadar_diskaun(8), kadar_diskaun(30));
}
```

Output:

```text
50 30 0
```

Gaya Rust: guna `return` untuk keluar **awal**; nilai biasa di hujung ditulis tanpa `return`.

---

# BAB 5: Aliran Kawalan 🔀

## `if` / `else if` / `else`

```rust
fn kategori(kwj: u32) -> &'static str {
    if kwj == 0 {
        "tiada guna"
    } else if kwj <= 200 {
        "rendah"
    } else if kwj <= 600 {
        "sederhana"
    } else {
        "tinggi"
    }
}

fn main() {
    for kwj in [0, 150, 450, 800] {
        println!("{kwj}: {}", kategori(kwj));
    }
}
```

Output:

```text
0: tiada guna
150: rendah
450: sederhana
800: tinggi
```

- Syarat **mesti** `bool`. Rust tidak menganggap `0`, `""` atau senarai kosong sebagai
  `false` ([Ralat 2](#ralat-2-e0308--syarat-if-bukan-bool)).
- Tiada kurungan `( )` diperlukan di sekeliling syarat.
- `if` ialah expression: `let x = if a { 1 } else { 2 };`. Semua cabang mesti
  menghasilkan jenis yang **sama** ([Ralat 3](#ralat-3-e0308--cabang-if-dan-else-berlainan-jenis)).
- Untuk banyak cabang berdasarkan satu nilai, `match` biasanya lebih kemas:
  [Match & Pattern Matching](match_advanced.md).

## `loop` — Ulang Sehingga `break`

```rust
fn main() {
    let mut cubaan = 0;
    let hasil = loop {
        cubaan += 1;
        if cubaan * cubaan > 50 {
            break cubaan;          // `break` boleh membawa nilai keluar
        }
    };
    println!("Nombor pertama dengan kuasa dua > 50: {hasil}");
}
```

Output:

```text
Nombor pertama dengan kuasa dua > 50: 8
```

## `while` — Ulang Selagi Syarat Benar

```rust
fn main() {
    let mut baki = 450;
    let mut blok = 0;
    while baki > 0 {
        let guna = if baki > 200 { 200 } else { baki };
        baki -= guna;
        blok += 1;
        println!("blok {blok}: {guna} kWj, baki {baki}");
    }
}
```

Output:

```text
blok 1: 200 kWj, baki 250
blok 2: 200 kWj, baki 50
blok 3: 50 kWj, baki 0
```

## `for` — Lalu Setiap Item

```rust
fn main() {
    for i in 1..4 {            // 1, 2, 3        (hujung TIDAK termasuk)
        print!("{i} ");
    }
    println!();

    for i in 1..=4 {           // 1, 2, 3, 4     (hujung termasuk)
        print!("{i} ");
    }
    println!();

    for i in (1..=3).rev() {   // 3, 2, 1
        print!("{i} ");
    }
    println!();

    let bulan = ["Jan", "Feb", "Mac"];
    for (i, b) in bulan.iter().enumerate() {
        print!("{}:{b} ", i + 1);
    }
    println!();
}
```

Output:

```text
1 2 3 
1 2 3 4 
3 2 1 
1:Jan 2:Feb 3:Mac 
```

`for` ialah loop yang paling kerap digunakan dalam Rust. Ia tidak perlukan indeks manual,
jadi tiada risiko *off-by-one* atau indeks di luar julat. Gunakan `for` untuk koleksi dan
julat, `while` bila syarat berhenti bukan "habis item", dan `loop` bila anda berhenti dari
tengah-tengah badan loop.

## `continue`, `break` dan Label Loop

```rust
fn main() {
    let rumah = [[120, 130, 0], [200, 999_999, 180], [90, 95, 100]];

    'semua: for (r, bulan) in rumah.iter().enumerate() {
        for kwj in bulan {
            if *kwj == 0 {
                println!("rumah {r}: bacaan kosong, langkau");
                continue;              // ke bulan seterusnya (loop dalam)
            }
            if *kwj > 100_000 {
                println!("rumah {r}: meter rosak, hentikan semua");
                break 'semua;          // keluar dari loop LUAR
            }
            println!("rumah {r}: {kwj} kWj");
        }
    }
}
```

Output:

```text
rumah 0: 120 kWj
rumah 0: 130 kWj
rumah 0: bacaan kosong, langkau
rumah 1: 200 kWj
rumah 1: meter rosak, hentikan semua
```

Label ditulis `'nama:` sebelum loop. `break 'nama` dan `continue 'nama` merujuk loop
tersebut, bukan loop paling dalam.

---

# 🔬 Di Bawah Tabir: Apa Compiler Sebenarnya Buat

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | Semak setiap pembolehubah diberi nilai sebelum digunakan pada **setiap** laluan (E0381) dan tidak diberi nilai dua kali tanpa `mut` (E0384) |
| **Masa compile** | Inferens jenis, kemudian semak setiap operasi. Tiada penukaran automatik antara `i32`, `u32`, `usize` atau `f64` |
| **Masa compile** | Nilai `const` dikira dan disalin ke setiap tempat ia digunakan |
| **Masa compile** (hanya `cargo build`, bukan `cargo check`) | Lint `unconditional_panic` menolak operasi yang **pasti** panic (indeks pemalar di luar julat, bahagi dengan sifar yang diketahui) |
| **Masa runtime** | Pembolehubah tempatan duduk dalam *stack frame* fungsi. Tiada kos runtime untuk `mut` atau shadowing |
| **Masa runtime** | Setiap `a[i]` disemak dengan panjang array (optimizer membuangnya bila boleh membuktikan `i` sah). Gagal → panic, bukan bacaan memori sembarangan |
| **Masa runtime** | Overflow integer: panic dalam debug, berbalik dalam release (boleh ditukar dengan `overflow-checks` dalam `[profile]`) |

Butiran yang patut anda tahu:

1. **Shadowing bukan mutasi.** `let x = x + 1;` membina pembolehubah baru. Yang lama tidak
   lagi boleh dicapai, tetapi ia **tidak** di-drop pada saat itu; ia kekal sehingga hujung
   skop. Bezanya penting untuk nilai yang ada `Drop` (lihat [Drop & Lifecycle](drop_lifecycle.md)).
2. **`loop` tanpa `break` berjenis `!` ("tidak pernah pulang").** Sebab itu fungsi yang
   berakhir dengan `loop { … }` tanpa `break` boleh mengisytihar apa-apa jenis pulangan.
3. **Semakan E0381 tidak menilai syarat.** Compiler melihat *bentuk* laluan kod, bukan
   nilai. `let ahli = true; if ahli { x = 10; }` tetap dianggap mungkin tidak memberi nilai
   kepada `x` (lihat Ralat 5).
4. **`usize` mengikut saiz CPU:** 8 bait pada sistem 64-bit. Indeks dan panjang guna
   `usize` supaya boleh mengalamatkan seluruh memori.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Paling Biasa

Setiap output di bawah ialah **output sebenar** `cargo build` dengan rustc 1.100.1, edition
2024, pada Windows. Setiap contoh dibina sebagai fail `src\bin\…` dalam projek ujian; nama
fail dalam output ialah fail itu. Baca dari bawah ke atas: `^^^` ialah tempat ralat, garis
`---` ialah punca atau konteks.

## Ralat 1: E0384 — tukar nilai pembolehubah immutable

```rust,compile_fail,E0384
fn main() {
    let jumlah = 0;
    println!("Mula: {jumlah}");
    jumlah = 10;
    println!("Akhir: {jumlah}");
}
```

```text
error[E0384]: cannot assign twice to immutable variable `jumlah`
 --> src\bin\e1.rs:4:5
  |
2 |     let jumlah = 0;
  |         ------ first assignment to `jumlah`
3 |     println!("Mula: {jumlah}");
4 |     jumlah = 10;
  |     ^^^^^^^^^^^ cannot assign twice to immutable variable
  |
help: consider making this binding mutable
  |
2 |     let mut jumlah = 0;
  |         +++
```

**Betulkan:** kalau nilai memang perlu berubah, ikut cadangan compiler (`let mut`). Kalau
anda sebenarnya mahukan nilai baru dengan makna lain, shadowing (`let jumlah = 10;`) juga
sah.

```rust
fn main() {
    let mut jumlah = 0;
    println!("Mula: {jumlah}");
    jumlah = 10;
    println!("Akhir: {jumlah}");
}
```

## Ralat 2: E0308 — syarat `if` bukan `bool`

```rust,compile_fail,E0308
fn main() {
    let baki = 3;
    if baki {
        println!("Masih ada baki");
    }
}
```

```text
error[E0308]: mismatched types
 --> src\bin\e2.rs:3:8
  |
3 |     if baki {
  |        ^^^^ expected `bool`, found integer
```

**Kenapa:** PHP dan JavaScript menganggap `3` sebagai "benar". Rust tidak: syarat mesti
`bool`. Tulis perbandingan yang anda maksudkan.

```rust
fn main() {
    let baki = 3;
    if baki > 0 {
        println!("Masih ada baki");
    }
}
```

## Ralat 3: E0308 — cabang `if` dan `else` berlainan jenis

```rust,compile_fail,E0308
fn main() {
    let markah = 72;
    let status = if markah >= 50 { "lulus" } else { 0 };
    println!("{status}");
}
```

```text
error[E0308]: `if` and `else` have incompatible types
 --> src\bin\e3.rs:3:53
  |
3 |     let status = if markah >= 50 { "lulus" } else { 0 };
  |                                    -------          ^ expected `&str`, found integer
  |                                    |
  |                                    expected because of this
```

**Kenapa:** `status` mesti ada satu jenis sahaja. Cabang pertama menentukannya (`&str`),
jadi cabang lain mesti sama.

```rust
fn main() {
    let markah = 72;
    let status = if markah >= 50 { "lulus" } else { "gagal" };
    println!("{status}");
}
```

Kalau "tiada nilai" memang satu kemungkinan, gunakan `Option` ([Option & Result](option_result.md)).

## Ralat 4: E0308 — titik koma pada baris terakhir fungsi

```rust,compile_fail,E0308
fn luas(panjang: u32, lebar: u32) -> u32 {
    panjang * lebar;
}

fn main() {
    println!("Luas: {}", luas(3, 4));
}
```

```text
error[E0308]: mismatched types
 --> src\bin\e4.rs:1:38
  |
1 | fn luas(panjang: u32, lebar: u32) -> u32 {
  |    ----                              ^^^ expected `u32`, found `()`
  |    |
  |    implicitly returns `()` as its body has no tail or `return` expression
2 |     panjang * lebar;
  |                    - help: remove this semicolon to return this value
```

**Kenapa:** `;` menukar expression kepada statement, jadi badan fungsi tiada nilai
terakhir dan memulangkan `()`. Buang titik koma itu:

```rust
fn luas(panjang: u32, lebar: u32) -> u32 {
    panjang * lebar
}

fn main() {
    println!("Luas: {}", luas(3, 4));
}
```

## Ralat 5: E0381 — pembolehubah mungkin belum diberi nilai

```rust,compile_fail,E0381
fn main() {
    let diskaun: u32;
    let ahli = true;
    if ahli {
        diskaun = 10;
    }
    println!("Diskaun: {diskaun}%");
}
```

```text
error[E0381]: used binding `diskaun` is possibly-uninitialized
 --> src\bin\e5.rs:7:25
  |
2 |     let diskaun: u32;
  |         ------- binding declared here but left uninitialized
3 |     let ahli = true;
4 |     if ahli {
  |        ---- if this `if` condition is `false`, `diskaun` is not initialized
5 |         diskaun = 10;
6 |     }
  |      - an `else` arm might be missing here, initializing `diskaun`
7 |     println!("Diskaun: {diskaun}%");
  |                         ^^^^^^^ `diskaun` used here but it is possibly-uninitialized
  |
  = note: when checking initialization, the compiler describes possible control-flow paths without evaluating whether branch conditions can actually have the values shown
```

**Kenapa:** walaupun `ahli` jelas `true`, compiler hanya melihat bentuk laluan kod (lihat
nota terakhir dalam mesej). Laluan tanpa `else` tidak memberi nilai. Cara paling bersih:
jadikan `if` satu expression, supaya setiap cabang **wajib** menghasilkan nilai.

```rust
fn main() {
    let ahli = true;
    let diskaun: u32 = if ahli { 10 } else { 0 };
    println!("Diskaun: {diskaun}%");
}
```

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …tambah melebihi had integer (`u8` 255 + 1) | Debug: panic `attempt to add with overflow`. Release: berbalik senyap (lihat Bab 2) | `checked_add` / `saturating_add` / `wrapping_add` ikut niat |
| …bahagi **integer** dengan sifar | Panic semasa runtime; ralat semasa `cargo build` (bukan `cargo check`) kalau compiler nampak pembahagi ialah sifar | Semak pembahagi dahulu, atau `checked_div` |
| …bahagi **float** dengan sifar | Tiada panic: `inf`, `-inf` atau `NaN` merebak senyap | Semak sebelum membahagi |
| …`300 as u8` melalui pembolehubah `i32` | Dapat 44 — bit atas dibuang tanpa amaran | `u8::try_from(n)` |
| …indeks array di luar julat | Panic (runtime) atau ralat compile (indeks pemalar) | `for` atas item, atau `.get(i)` |
| …tulis `let mut` tetapi tidak pernah mengubah | Compile, dengan amaran `variable does not need to be mutable` | Buang `mut` |
| …isytihar pembolehubah tetapi tidak menggunakannya | Amaran `unused variable` | Buang, atau namakan `_x` kalau memang sengaja |
| …guna `f64` untuk wang | `0.1 + 0.2 != 0.3`; jumlah bil boleh lari satu sen | Integer dalam sen ([Currency Handling](currency_handling_rust.md)) |

---

# 🏗️ Makmal: Kalkulator Bil Elektrik

> 🎯 **Objektif:** guna `const`, fungsi dengan jenis pulangan, `if` sebagai expression,
> `for` atas array tuple, dan integer (sen) untuk wang.

**Tarif (rekaan):** 200 kWj pertama 22 sen, 201–300 kWj 33 sen, 301–600 kWj 52 sen,
lebih 600 kWj 55 sen. Caj minimum RM3.00.

**Kod permulaan.** Kod ini compile (setiap `todo!()` ialah tempat kosong untuk anda isi),
tetapi akan panic bila dijalankan sehingga semua `todo!()` diganti.

```rust
const BLOK_1: u32 = 200; // had atas blok, dalam kWj
const BLOK_2: u32 = 300;
const BLOK_3: u32 = 600;
const KADAR_1: u32 = 22; // sen sekWj (kadar rekaan)
const KADAR_2: u32 = 33;
const KADAR_3: u32 = 52;
const KADAR_4: u32 = 55;
const CAJ_MINIMUM: u32 = 300; // sen

/// Bil dalam SEN untuk penggunaan `kwj`.
fn kira_bil(kwj: u32) -> u32 {
    // Tugasan 1
    let _ = (kwj, BLOK_1, BLOK_2, BLOK_3, KADAR_1, KADAR_2, KADAR_3, KADAR_4, CAJ_MINIMUM);
    todo!()
}

/// 6050 → "RM60.50"
fn format_rm(sen: u32) -> String {
    // Tugasan 2
    let _ = sen;
    todo!()
}

/// "tiada guna" (0), "rendah" (≤ 200), "sederhana" (≤ 600), "tinggi" (> 600)
fn kategori(kwj: u32) -> &'static str {
    // Tugasan 3
    let _ = kwj;
    todo!()
}

fn main() {
    let bacaan = [0, 150, 200, 250, 450, 800];
    // Tugasan 4: ganti loop ini dengan jadual berformat dan jumlah semua bil
    for kwj in bacaan {
        println!("{kwj} {} {}", kategori(kwj), format_rm(kira_bil(kwj)));
    }
}
```

**Tugasan:**

1. `kira_bil`: kira bil secara bertingkat. Simpan blok sebagai array tuple
   `[(saiz_blok, kadar); 3]`, lalu guna `for` dan pembolehubah `mut baki`. Baki selepas
   600 kWj dikenakan `KADAR_4`. Kenakan caj minimum di hujung.
2. `format_rm`: guna `/` dan `%` dengan 100, dan `{:02}` supaya 5 sen dipapar `05`.
3. `kategori`: rantai `if` / `else if` / `else` sebagai expression.
4. `main`: buang baris contoh, kemudian `for` atas `bacaan`, cetak satu baris setiap
   bacaan, dan kira jumlah dengan `let mut jumlah_semua`.

**Output yang dijangka:**

```text
   kWj  Kategori           Bil
     0  tiada guna      RM3.00
   150  rendah         RM33.00
   200  rendah         RM44.00
   250  sederhana      RM60.50
   450  sederhana     RM155.00
   800  tinggi        RM343.00
Jumlah semua bil: RM638.50
```

<details>
<summary>💡 Petunjuk 1 — kira_bil</summary>

Untuk setiap blok, berapa kWj yang "masuk" ke blok itu? Yang lebih kecil antara `baki`
dan `saiz`. Tulis sebagai expression: `let guna = if baki < saiz { baki } else { saiz };`.
Saiz blok kedua ialah `BLOK_2 - BLOK_1`, bukan `BLOK_2`.
</details>

<details>
<summary>💡 Petunjuk 2 — jadual</summary>

`{:>6}` menjajar ke kanan dalam 6 aksara; `{:<11}` menjajar ke kiri dalam 11 aksara.
Tajuk dicetak dengan format yang sama: `println!("{:>6}  {:<11} {:>10}", "kWj", "Kategori", "Bil");`
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
const BLOK_1: u32 = 200;
const BLOK_2: u32 = 300;
const BLOK_3: u32 = 600;
const KADAR_1: u32 = 22;
const KADAR_2: u32 = 33;
const KADAR_3: u32 = 52;
const KADAR_4: u32 = 55;
const CAJ_MINIMUM: u32 = 300;

fn kira_bil(kwj: u32) -> u32 {
    let blok = [
        (BLOK_1, KADAR_1),
        (BLOK_2 - BLOK_1, KADAR_2),
        (BLOK_3 - BLOK_2, KADAR_3),
    ];

    let mut baki = kwj;
    let mut jumlah = 0;
    for (saiz, kadar) in blok {
        let guna = if baki < saiz { baki } else { saiz };
        jumlah += guna * kadar;
        baki -= guna;
    }
    jumlah += baki * KADAR_4;

    if jumlah < CAJ_MINIMUM { CAJ_MINIMUM } else { jumlah }
}

fn format_rm(sen: u32) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

fn kategori(kwj: u32) -> &'static str {
    if kwj == 0 {
        "tiada guna"
    } else if kwj <= BLOK_1 {
        "rendah"
    } else if kwj <= BLOK_3 {
        "sederhana"
    } else {
        "tinggi"
    }
}

fn main() {
    let bacaan = [0, 150, 200, 250, 450, 800];
    let mut jumlah_semua = 0;

    println!("{:>6}  {:<11} {:>10}", "kWj", "Kategori", "Bil");
    for kwj in bacaan {
        let bil = kira_bil(kwj);
        jumlah_semua += bil;
        println!("{:>6}  {:<11} {:>10}", kwj, kategori(kwj), format_rm(bil));
    }
    println!("Jumlah semua bil: {}", format_rm(jumlah_semua));
}
```

**Kenapa begini:**

- Kadar dan had blok ialah `const`: nilai tetap, ada nama, satu tempat untuk diubah.
- Wang dalam sen (`u32`), jadi tiada ralat pembundaran float.
- `if` sebagai expression (`guna`, caj minimum, `kategori`) mengelak pembolehubah
  sementara yang mungkin belum diberi nilai.
- `for (saiz, kadar) in blok` memecahkan tuple terus dalam loop.
- `u32` cukup untuk bacaan biasa, tetapi `baki * KADAR_4` melebihi had `u32` bila
  penggunaan melepasi kira-kira 78 juta kWj (4 294 967 295 / 55). Lihat Cabaran 3.
</details>

## 🏆 Cabaran

1. **SST.** Kenakan cukai 8% hanya atas bahagian bil untuk kWj melebihi 600. Bundarkan
   ke sen terdekat dengan aritmetik integer (petunjuk: `(x * 8 + 50) / 100`).
2. **Bacaan meter.** Gantikan `bacaan` dengan pasangan `(awal, akhir)`. Kalau `akhir < awal`,
   cetak amaran dan `continue` ke bacaan seterusnya.
3. **Had integer.** Apa jadi kalau `kira_bil(100_000_000)` dalam build debug dan release?
   Cuba dahulu, kemudian betulkan dengan `u64` atau `checked_mul`.

   <details><summary>Apa yang berlaku (output sebenar, rustc 1.100.1)</summary>

   Debug panic pada baris `jumlah += baki * KADAR_4;` dengan mesej
   `attempt to multiply with overflow`. Release pula **tidak** panic, tetapi mencetak
   `RM12050230.04`, sedangkan jawapan betul ialah `RM54999903.00`. Bil yang salah secara
   senyap lebih bahaya daripada panic.
   </details>
4. **Label loop.** Proses beberapa rumah × 12 bulan dalam loop bersarang, dan hentikan
   semua pemprosesan dengan `break 'label` bila jumpa bacaan meter rosak.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
const KADAR_SST: u32 = 8; // peratus

/// Cukai atas bahagian bil untuk kWj melebihi 600, dalam sen.
fn kira_sst(kwj: u32) -> u32 {
    if kwj <= BLOK_3 {
        0
    } else {
        let bahagian = (kwj - BLOK_3) * KADAR_4;
        (bahagian * KADAR_SST + 50) / 100
    }
}
```

Dalam `main`: `let bil = kira_bil(kwj) + kira_sst(kwj);`. Untuk 800 kWj, bahagian yang dicukai ialah 200 × 55 = 11000 sen, cukainya 880 sen, dan bilnya menjadi RM351.80.

Kenapa `+ 50`? Pembahagian integer membuang bakinya. Untuk 602 kWj, cukainya 8.80 sen. `880 / 100` memberi 8, tetapi `(880 + 50) / 100` memberi 9.

`if` itu juga perlu. Tanpanya, `kwj - BLOK_3` untuk 150 kWj menjadi negatif, dan `u32` tidak boleh menyimpannya. Darab dengan 8 pula melimpah lebih awal daripada bil itu sendiri, pada kira-kira 9.8 juta kWj: gabungkan dengan Jawapan 3.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
fn main() {
    let bacaan = [(1000, 1150), (1150, 1400), (1400, 1390), (1390, 2190)];
    let mut jumlah_semua = 0;

    for (awal, akhir) in bacaan {
        if akhir < awal {
            println!("AMARAN: bacaan akhir {akhir} kurang daripada {awal}, dilangkau");
            continue;
        }
        let kwj = akhir - awal; // selamat: akhir >= awal
        let bil = kira_bil(kwj);
        jumlah_semua += bil;
        println!("{:>6}  {:<11} {:>10}", kwj, kategori(kwj), format_rm(bil));
    }
    println!("Jumlah semua bil: {}", format_rm(jumlah_semua));
}
```

```text
   150  rendah         RM33.00
   250  sederhana      RM60.50
AMARAN: bacaan akhir 1390 kurang daripada 1400, dilangkau
   800  tinggi        RM343.00
Jumlah semua bil: RM436.50
```

Semakan itu mesti datang **sebelum** penolakan. `1390 - 1400` untuk `u32` panic dalam debug, dan menjadi nombor yang sangat besar dalam release.

</details>

<details><summary>Jawapan 3</summary>

Tukar setiap `u32` dalam penyelesaian makmal kepada `u64`: semua `const`, parameter, dan jenis pulangan. Badan fungsi tidak berubah.

```rust,ignore
const KADAR_4: u64 = 55; // begitu juga BLOK_*, KADAR_* dan CAJ_MINIMUM

fn kira_bil(kwj: u64) -> u64 {
    // … sama …
}
```

Kini `format_rm(kira_bil(100_000_000))` memberi `RM54999903.00` dalam debug **dan** release. Anda tidak boleh menukar separuh sahaja: Rust tidak mencampurkan `u32` dengan `u64`, dan memberi E0308 (atau E0277 pada `*`) di tempat yang tertinggal.

`u64` menolak had itu jauh ke atas, tetapi tidak membuangnya. Jika `kwj` datang daripada pengguna, `baki.checked_mul(KADAR_4)` memberi `None` dan bukan jawapan yang salah. Cara mengendalikan `None` ada dalam [Option & Result](option_result.md).

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
const HAD_WARAS: u32 = 100_000; // lebih daripada ini, meternya rosak

fn main() {
    let rumah = [
        [150; 12], // 150 kWj setiap bulan
        [210, 220, 205, 230, 999_999, 215, 210, 220, 205, 230, 240, 215],
        [90; 12],
    ];

    'semua: for (r, tahun) in rumah.iter().enumerate() {
        let mut jumlah = 0;
        for (b, kwj) in tahun.iter().enumerate() {
            if *kwj > HAD_WARAS {
                println!("rumah {}, bulan {}: meter rosak ({kwj}), henti", r + 1, b + 1);
                break 'semua;
            }
            jumlah += kira_bil(*kwj);
        }
        println!("rumah {}: {} setahun", r + 1, format_rm(jumlah));
    }
}
```

```text
rumah 1: RM396.00 setahun
rumah 2, bulan 5: meter rosak (999999), henti
```

`break` tanpa label hanya keluar dari gelung bulan. Baris `rumah 2: … setahun` kemudian akan dicetak dengan empat bulan sahaja, dan ia kelihatan seperti jumlah yang sah. Rumah 3 juga akan diproses.

Untuk melangkau rumah yang rosak dan meneruskan dengan rumah seterusnya, tulis `continue 'semua;`.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana **gagal** compile?

- A) `let x = 5; let x = "lima";`
- B) `let mut y = 5; y = 6;`
- C) `let mut z = 5; z = "lima";`
- D) `let w; w = 5;`

<details><summary>Jawapan</summary>

**C.** `mut` membenarkan nilai berubah, bukan jenis (E0308). A ialah shadowing (pembolehubah
baru, jenis boleh berbeza). D sah kerana `w` diberi nilai tepat sekali sebelum digunakan.
</details>

**2. Pilihan berganda.** Dengan tetapan lalai, apa berlaku bila `u8` melebihi 255 dalam
`cargo build --release`?

- A) Panic  B) Ralat compile  C) Nilai berbalik ke 0 dan ke atas tanpa amaran  D) Nilai kekal 255

<details><summary>Jawapan</summary>

**C.** Release mematikan `overflow-checks`. Dalam debug, jawapannya A. D ialah tingkah laku
`saturating_add`, bukan lalai.
</details>

**3. Ramal output.**

```rust
fn main() {
    let x = 5;
    let x = x * 2;
    {
        let x = x + 1;
        println!("dalam: {x}");
    }
    println!("luar: {x}");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
dalam: 11
luar: 10
```

`x` dalam blok menyorok `x` luar hanya sehingga `}`. Selepas blok, `x` luar (10) kelihatan
semula. Tiada nilai yang "berubah".
</details>

**4. Ramal output.**

```rust
fn main() {
    let mut n = 1;
    let hasil = loop {
        n *= 3;
        if n > 50 {
            break n - 1;
        }
    };
    println!("{hasil} {n}");
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
80 81
```

`n` menjadi 3, 9, 27, 81. Pada 81, syarat benar dan `break` membawa keluar `81 - 1`.
</details>

**5. Cari bug.** Purata markah `[80, 70, 90, 60]` sepatutnya 75, tetapi fungsi ini
memulangkan 60. Kenapa? Ada dua masalah.

```rust
fn purata(markah: [u32; 4]) -> u32 {
    let mut jumlah = 0;
    for i in 0..3 {
        jumlah += markah[i];
    }
    jumlah / 4
}

fn main() {
    println!("{}", purata([80, 70, 90, 60]));
}
```

<details><summary>Jawapan</summary>

1. `0..3` tidak termasuk 3, jadi markah terakhir (60) tidak dikira: (80 + 70 + 90) / 4 = 60.
   Lalu terus atas item, supaya tiada indeks untuk tersilap.
2. Pembahagian integer membuang baki: purata `[80, 70, 90, 65]` akan menjadi 76, bukan 76.25.

```rust
fn purata(markah: [u32; 4]) -> f64 {
    let mut jumlah = 0;
    for m in markah {
        jumlah += m;
    }
    jumlah as f64 / markah.len() as f64
}

fn main() {
    println!("{}", purata([80, 70, 90, 60]));
}
```

Output: `75`.
</details>

**6. Terangkan ralat.** Dalam Ralat 5, `ahli` ialah `true`, jadi `diskaun` pasti diberi
nilai. Kenapa compiler tetap menolak?

<details><summary>Jawapan</summary>

Semakan inisialisasi melihat **laluan** kod, bukan nilai. Bagi compiler, `if` tanpa
`else` mempunyai laluan yang tidak memberi nilai kepada `diskaun`. Mesej ralat itu sendiri
menyatakannya: *"the compiler describes possible control-flow paths without evaluating
whether branch conditions can actually have the values shown"*. Betulkan dengan
`let diskaun = if ahli { 10 } else { 0 };`.
</details>

**7. Senario.** Pilih jenis untuk setiap medan dalam sistem pelajar: umur, kedudukan dalam
senarai (`v[i]`), yuran, purata markah, status aktif, gred huruf.

<details><summary>Jawapan</summary>

| Medan | Jenis | Sebab |
|---|---|---|
| Umur | `u8` | 0–255 cukup, tidak negatif |
| Kedudukan dalam senarai | `usize` | Indeks dan panjang dalam Rust ialah `usize` |
| Yuran | `u64` dalam sen | Wang: integer, bukan float |
| Purata markah | `f64` | Ada perpuluhan; tidak digunakan untuk wang |
| Status aktif | `bool` | Dua keadaan sahaja |
| Gred huruf | `char` | Satu aksara: `'A'` |
</details>

---

# 📌 Intipati

- Pembolehubah **immutable** secara lalai. Tambah `mut` hanya bila nilai benar-benar berubah.
- **Shadowing** membina pembolehubah baru dengan nama sama, dan jenisnya boleh berbeza.
  `mut` mengubah nilai, tetapi jenis kekal.
- `const` untuk nilai tetap yang diketahui semasa compile; jenisnya wajib ditulis.
- Pilih jenis integer dengan sengaja: `usize` untuk indeks, integer sen untuk wang. Tiada
  penukaran jenis automatik; `as` memotong secara senyap.
- Overflow: panic dalam debug, berbalik dalam release. Guna `checked_`/`saturating_`/`wrapping_`.
- Hampir semua benda ialah **expression**. `;` membuang nilai. Baris terakhir fungsi tanpa
  `;` ialah nilai pulangan.
- Syarat `if` mesti `bool`, dan semua cabang `if` yang menghasilkan nilai mesti sama jenis.
- `for` atas item ialah loop lalai; `loop` boleh `break` dengan nilai; label membolehkan
  `break` dari loop luar.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Ownership](ownership.md) | Langkah seterusnya: apa berlaku bila pembolehubah diberi kepada pembolehubah atau fungsi lain |
| [String vs &str](strings.md) | Teks: kenapa `len()` mengira bait, dan bila guna `String` |
| [Nombor Besar & Overflow](large_numbers.md) | Semua jenis integer, `i128`, crate nombor besar dan perpuluhan |
| [Type Conversions](type_conversions.md) | `as`, `From`, `TryFrom`, `parse` |
| [Array](array.md) dan [Vector](vector.md) | Koleksi panjang tetap vs boleh bertambah |
| [Match & Pattern Matching](match_advanced.md) | Pengganti `if`/`else if` yang panjang |
| [Currency Handling](currency_handling_rust.md) | Kenapa wang disimpan sebagai integer |
| [Head First Rust](head-first.md) | Lawatan pantas semua konsep utama |

---

# 📋 Rujukan Pantas — Asas Bahasa

```text
PEMBOLEHUBAH
  let x = 5;                 immutable, jenis diteka (i32)
  let mut x = 5;             boleh ubah nilai, jenis tetap
  let x: u8 = 5;             tulis jenis
  let x = x + 1;             shadowing (pembolehubah baru)
  const MAKS: u32 = 100;     pemalar compile-time, jenis wajib
  static NAMA: &str = "..."; satu alamat tetap sepanjang program

JENIS
  i8 i16 i32 i64 i128 isize    u8 u16 u32 u64 u128 usize
  f32 f64 (lalai)    bool    char ('A', 4 bait)    &str ("teks")
  (a, b, c)  tuple → t.0, let (a, b, c) = t;     ()  unit
  [T; N]     array → [0; 5], a[i], a.len(), a.get(i)

FUNGSI
  fn nama(a: u32, b: &str) -> u32 { a * 2 }   ← tiada ";" = nilai pulangan
  return x;                                    ← keluar awal

ALIRAN KAWALAN
  if a > 0 { .. } else if a < 0 { .. } else { .. }
  let x = if syarat { 1 } else { 2 };          ← cabang sama jenis
  loop { .. break nilai; }
  while syarat { .. }
  for x in koleksi { .. }    for i in 0..n { .. }    for i in 0..=n { .. }
  for (i, x) in v.iter().enumerate() { .. }
  'luar: for .. { for .. { break 'luar; } }
  continue;   continue 'luar;

OVERFLOW
  a.checked_add(b)  → Option     a.saturating_add(b) → had
  a.wrapping_add(b) → berbalik   u8::try_from(n)     → Result
```
