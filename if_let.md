# 🔍 if let dalam Rust — Beginner to Advanced

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 1 · Asas** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Match & Pattern Matching](match_advanced.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara `match`, `if let`, `while let` dan `let else`
> - guna if-let chain (edition 2024) dan tahu bila ia menyembunyikan sebab kegagalan
> - elak kes yang hilang senyap: `while let Some(Ok(x))` dan `if let` tanpa `else`
> - elak lock tersangkut kerana skop temporari dalam `while let`
> - baca dan betulkan 5 ralat `if let` yang paling biasa
>
> ➡️ **Seterusnya:** [Destructuring](destructuring.md) · 🔗 **Berkaitan:** [Match & Pattern Matching](match_advanced.md), [Option & Result](option_result.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `if let`, if-let chain, `while let` dan `let else`. Sintaks pattern itu
> sendiri (guard, `@`, julat, or-pattern) ada dalam [Match & Pattern Matching](match_advanced.md); memecahkan
> struct, tuple dan slice dalam [Destructuring](destructuring.md).
>
> Semua output daripada rustc 1.100.1, edition 2024 (kecuali dinyatakan), Windows.

---

## 🎬 Senario: Lapan Log Tanpa Nama

Pengurai log pasukan anda sudah berbulan-bulan berjalan. Hari ini seseorang meminta ringkasan ikut modul,
dan inilah hasilnya untuk 13 baris log:

```text
=== IKUT MODUL ===
            : 8 log (0 ralat)      ← modul apa ini?
  api       : 1 log (0 ralat)
  db        : 2 log (2 ralat)
  gps       : 1 log (0 ralat)
  server    : 1 log (1 ralat)
```

Tiada panic, tiada `Err`. Log menulis `INFO` dan `WARN` dengan **dua** ruang selepasnya supaya sejajar dengan
`ERROR`, dan kod memotong pada setiap satu ruang. "Modul" menjadi teks kosong, `Some("")` sepadan dengan
`Some(x)`, dan semuanya diteruskan. Semakan lanjut menemui dua lagi:

```text
"[t] ERROR db: gagal [E:500"   → kod 50        (kurungan tutup hilang: digit terakhir dipotong)
"[t] ERROR db: gagal [E:"      → panic: byte range starts at 9 but ends at 8
```

(Ini kod sebenar daripada versi lama bab ini.) Puncanya sama: kes yang **tidak sepadan** tidak difikirkan.
`if let` memudahkan anda mengabaikan kes itu. `let else` memaksa anda menjawabnya. Bab ini tentang memilih
dengan sedar.

## 🤔 Fikir Dulu

1. `if let Some(x) = opt { … }` tanpa `else`: apa berlaku bila `None`? Siapa yang akan tahu?
2. `while let Some(Ok(n)) = it.next()`: gelung ini tamat bila data habis, atau bila data **rosak**?
3. Dalam `while let Some(x) = m.lock().unwrap().pop() { … }`, bilakah lock dilepaskan?
4. Selepas `let Some(x) = opt else { return };`, di manakah `x` boleh digunakan?

<details>
<summary>💡 Petunjuk</summary>

1. Tiada apa-apa, dan tiada siapa. Kadang-kadang itu betul; kadang-kadang itu bug.
2. Kedua-duanya: lihat [Perangkap: Pattern Gagal ≠ Data Habis](#perangkap-pattern-gagal--data-habis).
3. Selepas badan gelung: lihat [Skop Temporari](#-skop-temporari-dalam-while-let-dan-if-let).
4. Sepanjang baki fungsi: lihat [Bab 5](#bab-5-let-else--early-return-pattern-).
</details>

## 🗺️ Visual: Empat Bentuk, Satu Pattern

```text
                          nilai ── sepadan dengan pattern? ──┐
                                                             │
              ya                                             │ tidak
 ─────────────────────────────────────────────────────────── ┼ ──────────────────────────────────
 match        lengan itu berjalan                            │ lengan LAIN — compiler paksa semua ada
 if let       blok { x hidup di sini }                       │ `else`, atau senyap jika tiada `else`
 while let    badan gelung, kemudian uji semula              │ gelung TAMAT
 let else     teruskan; x hidup hingga hujung skop           │ blok else MESTI keluar (return/break/…)
```

## 🧾 Analogi: Pengawal di Pintu

- **`if let`** — pengawal yang membuka pintu untuk pemegang pas dan **tidak berkata apa-apa** kepada yang lain.
- **`let else`** — pengawal yang menghantar pulang sesiapa tanpa pas. Sesiapa yang melepasi pintu **pasti** ada
  pas, jadi tiada siapa di dalam perlu memeriksanya lagi.
- **`while let`** — pengawal yang melayan barisan sehingga orang pertama tanpa pas, kemudian **menutup
  kaunter**, walaupun di belakangnya masih ramai yang ada pas.
- **`match`** — kaunter dengan laluan bertanda untuk **setiap** jenis pelawat.

---

## Apa Itu if let?

`if let` ialah `match` yang hanya peduli **satu** pattern:

```text
match nilai {                       if let Some(x) = nilai {
    Some(x) => println!("{x}"),         println!("{x}");
    _ => {}                         }
}
```

Kedua-duanya sama. Yang di kanan membuang baris `_ => {}`, dan bersamanya **peringatan** bahawa ada kes lain.

## Peta Pembelajaran

```text
Bab 1  → if let Asas
Bab 2  → if let dengan else & else if
Bab 3  → if let Chains (Rust 1.88+, edition 2024)
Bab 4  → while let (dan perangkapnya)
Bab 5  → let else — Early Return Pattern
Bab 6  → if let dengan Enums
Bab 7  → if let dalam Struct Methods
Bab 8  → if let vs match — Bila Pilih Apa
Bab 9  → Skop temporari, async
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 Ralat
🏗️     → Makmal: Pengurai Log
```

---

# BAB 1: if let Asas 🌱

## Sintaks Asas

```rust
enum Bayaran {
    Tunai,
    Kad { empat_digit: u16 },
    Pindahan(String),
}

fn main() {
    // Option
    let baki: Option<i64> = Some(4_550); // sen
    if let Some(sen) = baki {
        println!("baki: RM{}.{:02}", sen / 100, sen % 100);
    }

    // Result: hanya peduli kejayaan
    if let Ok(n) = "42".parse::<i32>() {
        println!("nombor: {n}");
    }

    // Enum sendiri: pattern membuka medan sekali gus
    for b in [Bayaran::Tunai, Bayaran::Kad { empat_digit: 1234 }, Bayaran::Pindahan("REF-9".into())] {
        if let Bayaran::Kad { empat_digit } = b {
            println!("kad berakhir {empat_digit}");
        } else if let Bayaran::Pindahan(rujukan) = b {
            println!("pindahan {rujukan}");
        } else {
            println!("tunai");
        }
    }
}
```

Output:

```text
baki: RM45.50
nombor: 42
tunai
kad berakhir 1234
pindahan REF-9
```

Baca `if let Some(sen) = baki` sebagai "**jika** `baki` berbentuk `Some(…)`, namakan isinya `sen`". Pattern di
**kiri**, nilai di **kanan**: terbalik daripada `if x == 5` yang biasa.

## 🧠 Brain Teaser #1

Apa output kod ini, dan kenapa?

```rust
fn main() {
    let a: Option<i32> = Some(0);
    let b: Option<i32> = None;
    let c: Option<i32> = Some(-5);

    if let Some(n) = a {
        println!("A: {}", n);
    }

    if let Some(n) = b {
        println!("B: {}", n);
    }

    if let Some(n) = c {
        if n > 0 {
            println!("C positif: {}", n);
        }
    }

    println!("Selesai");
}
```

<details>
<summary>👀 Jawapan</summary>

```text
A: 0
Selesai
```

- `Some(0)` sepadan dengan `Some(n)`: `if let` memeriksa **bentuk**, bukan sama ada nilainya "benar". Ini bukan
  PHP atau JavaScript.
- `None` tidak sepadan: blok dilangkau.
- `Some(-5)` sepadan, tetapi `n > 0` palsu. Kedua-dua semakan boleh digabung: `if let Some(n) = c && n > 0`
  ([Bab 3](#bab-3-if-let-chains--rust-188-edition-2024-)).
</details>

---

# BAB 2: if let dengan else & else if 🔀

## if let sebagai Expression

```rust
fn gred(markah: Option<u32>) -> &'static str {
    // `if let` ialah expression: setiap cabang memulangkan nilai
    if let Some(90..=100) = markah {
        "cemerlang"
    } else if let Some(m) = markah {
        if m >= 40 { "lulus" } else { "gagal" }
    } else {
        "tidak hadir"
    }
}

fn main() {
    for m in [Some(95), Some(60), Some(12), None] {
        println!("{:?} → {}", m, gred(m));
    }
}
```

Output:

```text
Some(95) → cemerlang
Some(60) → lulus
Some(12) → gagal
None → tidak hadir
```

- Susunan penting: `Some(90..=100)` mesti diuji **sebelum** `Some(m)`.
- Perlukan nilai `Err` dalam cabang gagal? `else` biasa tidak memberinya. Guna `match`, atau
  `else if let Err(e) = …`.

## 🧠 Brain Teaser #2

Tulis semula dengan `if let`. Adakah ia lebih baik?

```rust
fn main() {
    let nilai: Option<i32> = Some(42);

    match nilai {
        Some(n) if n > 0 => println!("Positif: {}", n),
        Some(n) => println!("Tidak positif: {}", n),
        None => println!("Tiada"),
    }
}
```

<details>
<summary>👀 Jawapan</summary>

```rust
fn main() {
    let nilai: Option<i32> = Some(42);

    if let Some(n) = nilai {
        if n > 0 {
            println!("Positif: {}", n);
        } else {
            println!("Tidak positif: {}", n);
        }
    } else {
        println!("Tiada");
    }
}
```

Betul, tetapi **tidak** lebih baik: tiga kes yang semuanya penting ialah kerja `match`. Tiga baris menjadi
sembilan, dan compiler tidak lagi menyemak bahawa semua kes diliputi.
</details>

---

# BAB 3: if let Chains — Rust 1.88+ (edition 2024) ⛓️

> ⚠️ **Syarat:** `if let … && let …` stabil sejak **Rust 1.88** dan **hanya untuk edition 2024**. Dengan
> `edition = "2021"` dalam `Cargo.toml`, compiler berkata:
>
> ```text
> error: let chains are only allowed in Rust 2024 or later
> ```
>
> Naikkan edition (`cargo fix --edition`, kemudian tukar `Cargo.toml`), atau guna bentuk bersarang.

## Masalah: Nested if let

```rust
// ❌ Nested if let — susah dibaca, "pyramid of doom"
fn proses_lama(a: Option<i32>, b: Option<i32>, c: Option<i32>) {
    if let Some(x) = a {
        if let Some(y) = b {
            if let Some(z) = c {
                println!("{} + {} + {} = {}", x, y, z, x+y+z);
            }
        }
    }
}

// ✔ if let chain — satu baris, bersih!
fn proses_baru(a: Option<i32>, b: Option<i32>, c: Option<i32>) {
    if let Some(x) = a
        && let Some(y) = b
        && let Some(z) = c
    {
        println!("{} + {} + {} = {}", x, y, z, x+y+z);
    }
}

fn main() {
    proses_lama(Some(1), Some(2), Some(3));  // 1 + 2 + 3 = 6
    proses_baru(Some(1), Some(2), Some(3));  // 1 + 2 + 3 = 6

    proses_lama(Some(1), None, Some(3));     // tiada output
    proses_baru(Some(1), None, Some(3));     // tiada output
}
```

Output:

```text
1 + 2 + 3 = 6
1 + 2 + 3 = 6
```

## Chain dengan Syarat Biasa

```rust
struct Pengguna {
    nama: String,
    emel: Option<String>,
    umur: Option<u8>,
}

fn boleh_daftar(p: &Pengguna) -> Option<&str> {
    // Kiri ke kanan; berhenti pada syarat pertama yang gagal.
    // `emel` dan `umur` boleh terus diguna dalam syarat berikutnya.
    if let Some(emel) = &p.emel
        && emel.contains('@')
        && let Some(umur) = p.umur
        && umur >= 18
    {
        Some(emel)
    } else {
        None
    }
}

fn main() {
    let senarai = [
        Pengguna { nama: "Ali".into(), emel: Some("ali@example.com".into()), umur: Some(25) },
        Pengguna { nama: "Siti".into(), emel: Some("siti@example.com".into()), umur: Some(16) },
        Pengguna { nama: "Amin".into(), emel: None, umur: Some(40) },
    ];
    for p in &senarai {
        println!("{}: {:?}", p.nama, boleh_daftar(p));
    }
}
```

Output:

```text
Ali: Some("ali@example.com")
Siti: None
Amin: None
```

- Dinilai **kiri ke kanan** dan berhenti pada kegagalan pertama. Ungkapan berikutnya tidak dijalankan langsung.
- Nama yang diikat (`emel`, `umur`) boleh digunakan dalam syarat selepasnya dan dalam blok, tetapi **tidak**
  dalam `else`: di situ anda tidak tahu syarat mana yang gagal.
- Hanya `&&`. `||` tidak dibenarkan ([Ralat 4](#ralat-4--dalam-chain)).
- Chain menyembunyikan **sebab** kegagalan. Kalau pengguna perlu tahu "umur tidak cukup" lawan "tiada emel", guna
  beberapa `let else`.

---

# BAB 4: while let 🔄

## while let Asas

```rust
fn main() {
    // Pop hingga kosong — `for` tidak boleh, kerana kita menambah semasa berjalan
    let mut kerja = vec![3];
    while let Some(n) = kerja.pop() {
        print!("{n} ");
        if n > 0 {
            kerja.push(n - 1);
        }
    }
    println!("→ selesai, kosong? {}", kerja.is_empty());

    // Ambil beberapa elemen setiap pusingan dari iterator yang sama
    let mut it = ["nama", "Ali", "bahagian", "ICT"].into_iter();
    while let Some(kunci) = it.next()
        && let Some(nilai) = it.next()
    {
        println!("{kunci} = {nilai}");
    }
}
```

Output:

```text
3 2 1 0 → selesai, kosong? true
nama = Ali
bahagian = ICT
```

## while let dengan Channel

```rust
use std::sync::mpsc;
use std::thread;

fn main() {
    let (tx, rx) = mpsc::channel::<String>();

    // Spawn thread untuk hantar mesej
    thread::spawn(move || {
        for i in 1..=5 {
            tx.send(format!("Mesej #{}", i)).unwrap();
        }
        // tx drop di sini — channel ditutup
    });

    // Terima sehingga channel ditutup
    while let Ok(mesej) = rx.recv() {
        println!("Terima: {}", mesej);
    }
    println!("Channel ditutup, semua mesej diterima!");
}
```

Output:

```text
Terima: Mesej #1
Terima: Mesej #2
Terima: Mesej #3
Terima: Mesej #4
Terima: Mesej #5
Channel ditutup, semua mesej diterima!
```

`recv()` memulangkan `Err` bila semua penghantar sudah di-drop, jadi gelung tamat dengan sendirinya. (Untuk
`Receiver`, `for mesej in rx` melakukan perkara yang sama.)

## Perangkap: Pattern Gagal ≠ Data Habis

```rust
fn main() {
    let baris = ["10", "20", "x", "40"];

    // ❌ Pattern gagal pada "x" → gelung TAMAT, 40 tidak pernah dibaca
    let mut it = baris.iter().map(|s| s.parse::<i32>());
    let mut jumlah = 0;
    while let Some(Ok(n)) = it.next() {
        jumlah += n;
    }
    println!("while let Some(Ok(n)): {jumlah}");

    // ✔ Pisahkan "habis" daripada "rosak"
    let mut jumlah = 0;
    let mut rosak = 0;
    for hasil in baris.iter().map(|s| s.parse::<i32>()) {
        match hasil {
            Ok(n) => jumlah += n,
            Err(_) => rosak += 1,
        }
    }
    println!("for + match: {jumlah}, rosak {rosak}");
}
```

Output:

```text
while let Some(Ok(n)): 30
for + match: 70, rosak 1
```

`while let` tamat pada pattern **pertama** yang gagal, tanpa memberitahu sebabnya. Dengan `Some(Ok(n))`, satu
baris rosak di tengah fail membuang semua baris selepasnya. Ini kerap berlaku dengan `reader.lines()`, yang
memberi `Result<String>`.

## 🧠 Brain Teaser #3

Apa perbezaan antara dua gelung ini?

```rust
let v = vec![1, 2, 3, 4, 5];

// Cara A:
for x in &v {
    println!("{}", x);
}

// Cara B:
let mut iter = v.iter();
while let Some(x) = iter.next() {
    println!("{}", x);
}
```

<details>
<summary>👀 Jawapan</summary>

Outputnya sama, dan **A** ialah pilihan yang betul (clippy menegur B: `while_let_on_iterator`). Guna `while let`
hanya bila `for` tidak boleh:

- koleksi berubah semasa gelung (`pop()`, kemudian `push()`);
- mahu memanggil `iter.next()` lagi **di dalam** badan gelung;
- sumbernya bukan iterator (`rx.recv()`, `barisan.pop_front()`).
</details>

---

# BAB 5: let else — Early Return Pattern ↩️

## Masalah yang let else Selesaikan

```rust
// ❌ Tanpa let else — perlu nested if let atau match
fn proses_lama(input: Option<&str>) -> Result<i32, String> {
    if let Some(s) = input {
        if let Ok(n) = s.parse::<i32>() {
            if n > 0 {
                return Ok(n * 2);
            } else {
                return Err("Perlu nombor positif".into());
            }
        } else {
            return Err(format!("'{}' bukan nombor", s));
        }
    } else {
        return Err("Input tiada".into());
    }
}

// ✔ Dengan let else — linear, mudah dibaca
fn proses_baru(input: Option<&str>) -> Result<i32, String> {
    let Some(s) = input else {
        return Err("Input tiada".into());
    };

    let Ok(n) = s.parse::<i32>() else {
        return Err(format!("'{}' bukan nombor", s));
    };

    if n <= 0 {
        return Err("Perlu nombor positif".into());
    }

    Ok(n * 2)
}

fn main() {
    for input in [None, Some("abc"), Some("-5"), Some("21")] {
        assert_eq!(proses_lama(input), proses_baru(input)); // tingkah laku sama
    }
    println!("{:?}", proses_baru(None));              // Err("Input tiada")
    println!("{:?}", proses_baru(Some("abc")));       // Err("'abc' bukan nombor")
    println!("{:?}", proses_baru(Some("-5")));        // Err("Perlu nombor positif")
    println!("{:?}", proses_baru(Some("21")));        // Ok(42)
}
```

Output:

```text
Err("Input tiada")
Err("'abc' bukan nombor")
Err("Perlu nombor positif")
Ok(42)
```

Versi baru dibaca dari atas ke bawah: setiap baris menghapuskan satu kemungkinan, dan "laluan gembira" tidak
pernah masuk ke dalam.

## let else — Pelbagai Konteks

```rust
fn emel(id: u32) -> Option<&'static str> {
    let pengguna = [(1, "ali@example.com"), (2, "siti@example.com")];
    let Some((_, emel)) = pengguna.into_iter().find(|(uid, _)| *uid == id) else {
        return None;
    };
    Some(emel) // `emel` hidup di luar blok, tidak seperti `if let`
}

fn main() {
    println!("{:?} {:?}", emel(1), emel(9));

    // `continue` juga diverge: langkau item yang rosak, teruskan gelung
    let mut jumlah = 0;
    for s in ["10", "abc", "30"] {
        let Ok(n) = s.parse::<i32>() else {
            println!("langkau {s:?}");
            continue;
        };
        jumlah += n;
    }
    println!("jumlah: {jumlah}");
}
```

Output:

```text
Some("ali@example.com") None
langkau "abc"
jumlah: 40
```

Blok `else` mesti **diverge**: `return`, `break`, `continue`, `panic!`, `std::process::exit`, atau mana-mana fungsi
yang memulangkan `!`.

## let else vs if let — Perbandingan

| | `if let` | `let else` | `?` |
|---|---|---|---|
| Nama hidup di | Dalam blok sahaja | Baki skop | Baki skop |
| Bila tidak sepadan | Senyap, atau `else` | **Mesti** keluar | Pulangkan `None`/`Err` itu sendiri |
| Guna bila | Kerja tambahan pilihan | Prasyarat, dengan ralat anda sendiri | Ralat asal sudah memadai |

Menggunakan nama `if let` di luar bloknya memberi E0425 "cannot find value `sen` in this scope". Itu petanda anda
sebenarnya mahukan `let else`.

## 🧠 Brain Teaser #4

`let Some(x) = opt else { return None; };` di dalam fungsi yang memulangkan `Option`. Ada cara lebih pendek?

<details>
<summary>👀 Jawapan</summary>

`let x = opt?;`. Begitu juga `let Ok(n) = r else { return Err(e_baru) }` boleh menjadi `r.map_err(|_| e_baru)?`. Pilih
`let else` bila pattern lebih rumit daripada `Some`/`Ok`, atau bila mahu `continue`/`break`. Lihat
[unwrap vs ?](unwrap_vs_question_mark.md).
</details>

---

# BAB 6: if let dengan Enums Kompleks 🎭

## Enum Bersarang & matches!

```rust
enum Respons {
    Berjaya { kod: u16, data: Option<String> },
    Ralat { kod: u16, cuba_lagi: bool },
}

fn main() {
    let senarai = [
        Respons::Berjaya { kod: 200, data: Some("42 rekod".into()) },
        Respons::Berjaya { kod: 204, data: None },
        Respons::Ralat { kod: 503, cuba_lagi: true },
        Respons::Ralat { kod: 404, cuba_lagi: false },
    ];

    for r in &senarai {
        // Literal, `Some(..)` bersarang dan julat boleh digabung dalam satu pattern
        if let Respons::Berjaya { kod: 200, data: Some(d) } = r {
            println!("200: {d}");
        } else if let Respons::Ralat { kod: kod @ 500..=599, cuba_lagi: true } = r {
            println!("{kod}: cuba lagi nanti");
        }
    }

    // Hanya perlukan ya/tidak? `matches!` lebih ringkas daripada `if let`
    let gagal = senarai.iter().filter(|r| matches!(r, Respons::Ralat { .. })).count();
    let kod: Vec<u16> = senarai
        .iter()
        .map(|r| match r {
            Respons::Berjaya { kod, .. } | Respons::Ralat { kod, .. } => *kod,
        })
        .collect();
    println!("gagal: {gagal}, semua kod: {kod:?}");
}
```

Output:

```text
200: 42 rekod
503: cuba lagi nanti
gagal: 2, semua kod: [200, 204, 503, 404]
```

`kod: 200, data: Some(d)` menguji nilai dan struktur bersarang serentak. `204` dan `404` dilangkau di sini **dengan
sengaja**. Kalau setiap varian perlukan tindakan, `match`.

---

# BAB 7: if let dalam Struct Methods 🔧

## Medan Pilihan (`Option`) dalam Struct

```rust
struct Dompet {
    baki_sen: i64,
    had_sen: Option<i64>, // None = tiada had
}

#[derive(Debug, PartialEq)]
enum Tolak {
    LebihHad(i64),
    BakiTidakCukup,
}

impl Dompet {
    fn belanja(&mut self, sen: i64) -> Result<i64, Tolak> {
        if let Some(had) = self.had_sen
            && sen > had
        {
            return Err(Tolak::LebihHad(had));
        }
        if sen > self.baki_sen {
            return Err(Tolak::BakiTidakCukup);
        }
        self.baki_sen -= sen;
        Ok(self.baki_sen)
    }
}

fn main() {
    let mut d = Dompet { baki_sen: 10_000, had_sen: Some(5_000) };
    println!("{:?}", d.belanja(3_000));
    println!("{:?}", d.belanja(6_000));
    d.had_sen = None;
    println!("{:?}", d.belanja(9_000));
}
```

Output:

```text
Ok(7000)
Err(LebihHad(5000))
Err(BakiTidakCukup)
```

`Option<i64>` sebagai "tiada had" lebih selamat daripada nilai ajaib seperti `0` atau `-1`: `if let` memaksa anda
membukanya sebelum membandingkan. `self.had_sen` boleh dibaca terus kerana `Option<i64>` ialah `Copy`; untuk
`Option<String>` guna `&self.medan` ([Move vs Copy](move_vs_copy.md)).

---

# BAB 8: if let vs match — Bila Pilih Apa? ⚖️

## Panduan Pilih

```text
Perlu tahu ya/tidak sahaja?                    → matches!(x, PATTERN)
Lebih daripada satu kes ada tindakan?          → match
Kes lain bermaksud "tidak boleh teruskan"?     → let else  (atau ?)
Kes lain benar-benar tidak penting?            → if let
Ulang selagi sepadan?                          → while let (semak: rosak ≠ habis)
```

```rust
enum Peranan {
    Admin,
    Editor,
    Tetamu,
}

// match: varian baru akan memaksa compiler menegur anda (E0004)
fn label(p: &Peranan) -> &'static str {
    match p {
        Peranan::Admin => "pentadbir",
        Peranan::Editor => "penyunting",
        Peranan::Tetamu => "tetamu",
    }
}

// matches!: soalan ya/tidak
fn boleh_sunting(p: &Peranan) -> bool {
    matches!(p, Peranan::Admin | Peranan::Editor)
}

fn main() {
    for p in [Peranan::Admin, Peranan::Editor, Peranan::Tetamu] {
        // if let: tindakan untuk satu kes sahaja
        if let Peranan::Admin = p {
            println!("(rekod akses pentadbir)");
        }
        println!("{} → sunting? {}", label(&p), boleh_sunting(&p));
    }
}
```

Output:

```text
(rekod akses pentadbir)
pentadbir → sunting? true
penyunting → sunting? true
tetamu → sunting? false
```

Tambah varian `Pelawat` pada `Peranan`: `label` gagal compile (E0004) dan memaksa anda membuat keputusan. `if let`
dan `matches!` terus compile, dan `Pelawat` senyap-senyap tidak boleh menyunting. Untuk enum milik anda yang akan
berkembang, `match` tanpa `_` ialah jaring keselamatan.

---

# BAB 9: Pattern Lanjutan dengan if let 🎯

`@`, julat dan pattern bersarang berfungsi sama seperti dalam `match`:
[Match › Binding @](match_advanced.md#bab-5-binding---operator-),
[Destructuring › Nested](destructuring.md#bab-6-nested-destructuring-).

## ⚠️ Skop Temporari dalam `while let` dan `if let`

Nilai sementara yang dicipta dalam ungkapan selepas `=`, contohnya `MutexGuard` daripada `lock()`, hidup lebih
lama daripada yang disangka:

```rust
use std::sync::Mutex;

fn main() {
    let m = Mutex::new(vec![1, 2]);

    // Guard dari lock() hidup sepanjang BADAN gelung
    while let Some(x) = m.lock().unwrap().pop() {
        println!("while let: x={x}, lock dipegang? {}", m.try_lock().is_err());
    }

    // Edition 2024: guard di-drop sebelum `else`
    if let Some(x) = m.lock().unwrap().first().copied() {
        println!("x={x}");
    } else {
        println!("else     : lock dipegang? {}", m.try_lock().is_err());
    }

    // ✔ Ambil nilai dahulu; guard mati di hujung penyata `let`
    m.lock().unwrap().push(3);
    loop {
        let item = m.lock().unwrap().pop();
        let Some(x) = item else { break };
        println!("loop     : x={x}, lock dipegang? {}", m.try_lock().is_err());
    }
}
```

Output:

```text
while let: x=2, lock dipegang? true
while let: x=1, lock dipegang? true
else     : lock dipegang? false
loop     : x=3, lock dipegang? false
```

- **`while let`**: guard hidup sepanjang badan. Thread lain menunggu selama itu, dan `lock()` semula di dalam badan
  tersangkut selama-lamanya (diuji; dokumentasi std membenarkan deadlock **atau** panic).
- **`if let` … `else`**: bergantung pada edition. Kod `else` yang sama, dua edition:

  ```text
  edition 2021: else: lock dipegang? true
  edition 2024: else: lock dipegang? false
  ```

- **Ambil nilai dahulu** (`let item = m.lock().unwrap().pop();`) betul dalam semua edition.

## if let dalam Async Code

```rust
async fn ambil(id: u32) -> Option<String> {
    if id > 0 { Some(format!("data {id}")) } else { None }
}

#[tokio::main]
async fn main() {
    for id in [1, 0] {
        // `.await` boleh berada dalam ungkapan `if let` dan `let else`
        let Some(data) = ambil(id).await else {
            println!("id {id}: tiada data");
            continue;
        };
        println!("id {id}: {data}");
    }
}
```

Output:

```text
id 1: data 1
id 0: tiada data
```

Amaran di atas lebih penting dalam async: guard yang masih hidup merentasi `.await` menahan task lain
([Async/Await Asas › Mutex](async.md#bab-6-mutex--shared-state-)).

## 🧠 Brain Teaser #5 (Advanced)

Tulis `filter_dan_transform(Vec<Option<&str>>) -> Vec<i32>` yang melangkau `None` dan teks bukan nombor, dan
mendarab selebihnya dengan 2. Cuba dengan `let else`, kemudian dengan iterator.

<details>
<summary>👀 Jawapan</summary>

```rust
fn filter_dan_transform(data: Vec<Option<&str>>) -> Vec<i32> {
    let mut hasil = Vec::new();
    let mut iter  = data.into_iter();

    while let Some(item) = iter.next() {
        // Skip None
        let Some(s) = item else { continue; };

        // Skip yang tidak boleh parse
        let Ok(n) = s.trim().parse::<i32>() else { continue; };

        hasil.push(n * 2);
    }
    hasil
}

// Cara lebih idiomatik dengan iterator:
fn filter_dan_transform_v2(data: Vec<Option<&str>>) -> Vec<i32> {
    data.into_iter()
        .filter_map(|opt| {
            let s = opt?;                    // None → skip
            s.trim().parse::<i32>().ok()     // parse gagal → skip
        })
        .map(|n| n * 2)
        .collect()
}

fn main() {
    let input = vec![Some("5"), None, Some("abc"), Some("10"), Some(" 3 "), None];
    println!("{:?}", filter_dan_transform(input.clone()));   // [10, 20, 6]
    println!("{:?}", filter_dan_transform_v2(input));        // [10, 20, 6]
}
```

Output:

```text
[10, 20, 6]
[10, 20, 6]
```
</details>

---

# 🔬 Di Bawah Tabir

**Satu soalan, tiga ejaan.** Kami mengkompil tiga fungsi ini dengan `-O` (x86-64, Windows, rustc 1.100.1):

```rust,noplayground
pub fn guna_if_let(x: Option<u32>) -> u32 {
    if let Some(n) = x { n + 1 } else { 0 }
}

pub fn guna_match(x: Option<u32>) -> u32 {
    match x {
        Some(n) => n + 1,
        None => 0,
    }
}

pub fn guna_let_else(x: Option<u32>) -> u32 {
    let Some(n) = x else { return 0 };
    n + 1
}
```

```text
guna_if_let:
	incl	%edx            ; n + 1
	xorl	%eax, %eax      ; 0
	testb	$1, %cl         ; Some?
	cmovnel	%edx, %eax      ; jika ya, ambil n + 1
	retq

guna_let_else = guna_if_let
guna_match = guna_if_let
```

(Ulasan ditambah oleh kami. Untuk mencubanya sendiri, letak `#[unsafe(no_mangle)]` di atas setiap fungsi. Tanpanya, fungsi sekecil ini tidak muncul dalam assembly sebuah library.) Tiga nama, satu fungsi. Malah tiada lompatan: kedua-dua jawapan disediakan, kemudian satu dipilih. Pilih bentuk yang paling mudah dibaca, bukan yang "paling laju".

**`while let` menilai semula ungkapannya.** Bagi `while let Some(n) = v.pop() { j += n; }`, MIR (dipendekkan) ialah satu bulatan:

```text
bb1: _3 = Vec::<u32>::pop(copy _1)            ← setiap pusingan bermula di SINI
bb2: _4 = discriminant(_3);
     switchInt(move _4) -> [1: bb3, 0: bb5]   ← 1 = Some, 0 = None
bb3: _5 = copy ((_3 as Some).0: u32); …       ← badan
     goto -> bb1
bb5: … return
```

Anak panah kembali ke `bb1`, iaitu ke **ungkapan** itu, bukan ke badan. Dua perkara dalam bab ini datang dari situ:

- `while let Some(x) = v.iter().next()` tidak pernah tamat, kerana `v.iter()` dibina semula setiap pusingan.
- Nilai sementara dalam ungkapan itu (guard daripada `lock()`) dibuat setiap pusingan, dan hidup sepanjang badan: [Skop Temporari](#-skop-temporari-dalam-while-let-dan-if-let).

"Kod mesin yang sama" berlaku untuk nilai biasa seperti di atas. Jika ungkapan itu mencipta guard, `if let … else` dan `match` melepaskannya pada **masa yang berbeza** dalam edition 2024, jadi kedua-duanya tidak boleh ditukar ganti tanpa berfikir.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0308 — `Some` pada `Result`

```rust,compile_fail,E0308
fn main() {
    if let Some(n) = "42".parse::<i32>() {
        println!("{n}");
    }
}
```

```text
error[E0308]: mismatched types
 --> e7_type.rs:2:12
  |
2 |     if let Some(n) = "42".parse::<i32>() {
  |            ^^^^^^^   ------------------- this expression has type `Result<i32, ParseIntError>`
  |            |
  |            expected `Result<i32, ParseIntError>`, found `Option<_>`
  |
  = note: expected enum `Result<i32, ParseIntError>`
             found enum `Option<_>`
```

**Kenapa:** `parse()` memulangkan `Result`, dan pattern mesti sejenis dengan nilai. **Betulkan:** `Ok(n)`, atau
`.ok()` jika anda sengaja membuang ralatnya.

## Ralat 2: E0425 — tertinggal `let`

```rust,compile_fail,E0425
fn main() {
    let baki: Option<i64> = Some(500);
    if Some(sen) = baki {
        println!("{sen}");
    }
}
```

```text
error[E0425]: cannot find value `sen` in this scope
 --> e6_nolet.rs:3:13
  |
3 |     if Some(sen) = baki {
  |             ^^^ not found in this scope
  |
help: you might have meant to use pattern matching
  |
3 |     if let Some(sen) = baki {
  |        +++

error[E0425]: cannot find value `sen` in this scope
 --> e6_nolet.rs:4:20
  |
4 |         println!("{sen}");
  |                    ^^^ not found in this scope

error[E0308]: mismatched types
 --> e6_nolet.rs:3:8
  |
3 |     if Some(sen) = baki {
  |        ^^^^^^^^^^^^^^^^ expected `bool`, found `()`
  |
help: consider adding `let`
  |
3 |     if let Some(sen) = baki {
  |        +++
```

**Kenapa:** tanpa `let`, ia menjadi **penugasan** `Some(sen) = baki`, yang memerlukan `sen` sedia ada. Tiga ralat, satu
punca; baris `help` pertama sudah memberi jawapannya. **Betulkan:** `if let Some(sen) = baki`.

## Ralat 3: E0308 — `else` yang tidak keluar

```rust,compile_fail,E0308
fn ambil_port(config: &str) -> u16 {
    let Some((_, nilai)) = config.split_once('=') else {
        println!("Tiada '=' dalam config");
    };
    nilai.trim().parse().unwrap_or(8080)
}

fn main() {
    println!("{}", ambil_port("port=3000"));
}
```

```text
error[E0308]: `else` clause of `let...else` does not diverge
 --> e1_diverge.rs:2:56
  |
2 |       let Some((_, nilai)) = config.split_once('=') else {
  |  ________________________________________________________^
3 | |         println!("Tiada '=' dalam config");
4 | |     };
  | |_____^ expected `!`, found `()`
  |
  = note:   expected type `!`
          found unit type `()`
  = help: try adding a diverging expression, such as `return` or `panic!(..)`
  = help: ...or use `match` instead of `let...else`
```

**Kenapa:** selepas `let else`, `nilai` **mesti** ada. Kalau `else` tamat seperti biasa, tiada nilai untuk diberi.
`expected !` bermaksud "blok yang tidak pernah tamat". **Betulkan:** `return 8080;` di hujung blok.

## Ralat 4: `||` dalam chain

```rust,compile_fail
fn main() {
    let emel: Option<&str> = None;
    let telefon: Option<&str> = Some("012-3456789");
    if let Some(x) = emel || let Some(x) = telefon {
        println!("hubungi: {x}");
    }
}
```

```text
error: `||` operators are not supported in let chain conditions
 --> e3_atau.rs:4:27
  |
4 |     if let Some(x) = emel || let Some(x) = telefon {
  |                           ^^
```

**Kenapa:** dalam `A || B`, compiler tidak dapat menjamin `x` yang mana satu wujud. **Betulkan:** gabungkan **nilai**
(`emel.or(telefon)`), atau or-pattern bila nilainya satu: `if let A(x) | B(x) = nilai`.

## Ralat 5: amaran — `if let` yang sentiasa benar

Kod ini **compile** dan membenarkan akaun yang digantung masuk:

```rust
#[derive(Debug, PartialEq)]
enum Status {
    Aktif,
    Digantung,
}

fn main() {
    let status = Status::Digantung;
    if let aktif = status {
        println!("dibenarkan masuk: {aktif:?}");
    }
    let _ = Status::Aktif;
}
```

```text
warning: irrefutable `if let` pattern
 --> e5_irrefutable.rs:9:8
  |
9 |     if let aktif = status {
  |        ^^^^^^^^^^^^^^^^^^
  |
  = note: this pattern will always match, so the `if let` is useless
  = help: consider replacing the `if let` with a `let`
  = note: `#[warn(irrefutable_let_patterns)]` on by default
```

Bila dijalankan: `dibenarkan masuk: Digantung`.

**Kenapa:** `aktif` (huruf kecil) bukan varian; ia **nama baru** yang menerima apa sahaja. Hanya satu amaran berdiri
di antara anda dan bug kebenaran. **Betulkan:** `Status::Aktif`. Jadikan amaran ini ralat dalam CI dengan
`cargo clippy -- -D warnings`.

Pembetulan Ralat 2, 4 dan 5 dalam satu program:

```rust
#[derive(PartialEq)]
enum Status {
    Aktif,
    Digantung,
}

fn main() {
    // Ralat 2 & 4: `let` ditulis, dan "atau" dibuat pada Option, bukan pada pattern
    let emel: Option<&str> = None;
    let telefon: Option<&str> = Some("012-3456789");
    if let Some(x) = emel.or(telefon) {
        println!("hubungi: {x}");
    }

    // Ralat 5: sebut varian penuh, atau bandingkan dengan ==
    for status in [Status::Aktif, Status::Digantung] {
        if let Status::Aktif = status {
            println!("dibenarkan masuk");
        } else {
            println!("ditolak");
        }
        assert_eq!(status == Status::Aktif, matches!(status, Status::Aktif));
    }
}
```

Output:

```text
hubungi: 012-3456789
dibenarkan masuk
ditolak
```

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Yang berlaku (diuji) |
|---|---|
| `if let` gagal dan tiada `else` | Tiada apa-apa; program teruskan. Tiada amaran |
| `while let Some(x) = v.iter().next()` | Gelung tanpa henti: iterator **baru** setiap pusingan. Cipta `it` di luar gelung |
| `while let Err(e) = cuba()` tanpa kaunter | Gelung tanpa henti jika `cuba()` tidak pernah berjaya. Hadkan percubaan |
| Syarat pertama chain gagal | Ungkapan seterusnya tidak dijalankan (short-circuit) |
| `lock()` lagi di dalam badan `while let Some(x) = m.lock()…` | Program tergantung |
| `else { tamat("…") }` dengan `fn tamat(..) -> !` | Sah: fungsi `!` dikira diverge |
| `if let Some(x) = x { … }` | Shadowing: `x` di dalam ialah isinya; `x` di luar kekal `Option` |

---

# 🏗️ Makmal: Pengurai Log

Bina semula pengurai daripada Senario, dengan satu janji: **tiada baris hilang senyap**. Setiap baris sama ada
menjadi `Entri`, sengaja dilangkau (kosong, komen `#`), atau dilaporkan sebagai rosak bersama nombor barisnya.

## Kod Permulaan

Simpan sebagai `src/main.rs`. Ia compile tanpa amaran; `cargo run` panic pada `todo!()` pertama.

```rust
//! Makmal: Pengurai Log — tiada baris hilang senyap.
#![allow(dead_code)] // buang baris ini selepas semua tugasan siap

#[derive(Debug, Clone, Copy, PartialEq)]
enum Tahap {
    Info,
    Warn,
    Error,
}

#[derive(Debug, PartialEq)]
struct Entri {
    masa: String,
    tahap: Tahap,
    modul: String,
    mesej: String,
    kod: Option<u32>,
}

#[derive(Debug, PartialEq)]
enum Rosak {
    TiadaMasa,
    TahapTidakDikenali(String),
    TiadaModul,
}

/// Diberi.
fn tahap(teks: &str) -> Option<Tahap> {
    match teks {
        "INFO" => Some(Tahap::Info),
        "WARN" => Some(Tahap::Warn),
        "ERROR" => Some(Tahap::Error),
        _ => None,
    }
}

/// Tugasan 1 (if-let chain): "gagal [E:500]" → ("gagal", Some(500)).
/// Selain bentuk itu, pulangkan mesej asal dan None.
fn pisah_kod(mesej: &str) -> (&str, Option<u32>) {
    // TODO: strip_suffix(']') && rsplit_once("[E:") && parse()
    let _ = mesej;
    todo!()
}

/// Tugasan 2 (let else): "[masa] TAHAP modul: mesej" → Entri.
fn urai(baris: &str) -> Result<Entri, Rosak> {
    // TODO: satu `let ... else { return Err(..) }` bagi setiap bahagian: masa, tahap, modul
    let _ = baris;
    todo!()
}

/// Tugasan 3: urai semua baris. Langkau baris kosong dan komen '#'.
/// Baris rosak dikumpul bersama nombor barisnya (mula dari 1).
fn muat(teks: &str) -> (Vec<Entri>, Vec<(usize, Rosak)>) {
    // TODO: teks.lines().enumerate(); baris rosak TIDAK boleh hilang
    let _ = teks;
    todo!()
}

/// Tugasan 4 (while let): ringkaskan entri BERTURUTAN daripada modul yang sama.
/// db, db, api, db → [("db", 2), ("api", 1), ("db", 1)]
fn kelompok(entri: &[Entri]) -> Vec<(&str, usize)> {
    // TODO: entri.iter().peekable(), while let, next_if
    let _ = entri;
    todo!()
}

const LOG: &str = "\
## log contoh
[08:00:01] INFO  server: Pelayan dimulakan
[08:00:05] INFO  db: Sambungan berjaya
[10:00:00] ERROR db: Sambungan tamat masa [E:500]
[10:00:01] ERROR db: Cuba semula gagal [E:5x3]

10:00:02 INFO db: tiada kurungan
[10:00:05] NOTIS db: Sambungan dipulihkan
[11:45:30] WARN  auth: Log masuk gagal
";

fn main() {
    let (entri, rosak) = muat(LOG);

    println!("== {} entri ==", entri.len());
    for e in &entri {
        print!("{} {:?} {}: {}", e.masa, e.tahap, e.modul, e.mesej);
        if let Some(kod) = e.kod {
            print!(" (kod {kod})");
        }
        println!();
    }

    println!("== {} rosak ==", rosak.len());
    for (baris, sebab) in &rosak {
        println!("baris {baris}: {sebab:?}");
    }

    println!("== kelompok ==\n{:?}", kelompok(&entri));

    let ralat = entri.iter().filter(|e| matches!(e.tahap, Tahap::Error)).count();
    println!("ralat: {ralat}");
}

#[cfg(test)]
mod ujian {
    use super::*;

    #[test]
    fn dua_ruang_tidak_mengosongkan_modul() {
        let e = urai("[08:00] INFO  server: Mula").unwrap();
        assert_eq!((e.modul.as_str(), e.mesej.as_str(), e.kod), ("server", "Mula", None));
    }

    #[test]
    fn kod_ganjil_tidak_panic() {
        assert_eq!(pisah_kod("gagal [E:500]"), ("gagal", Some(500)));
        for pelik in ["gagal [E:500", "gagal [E:", "gagal [E:]", "[E:abc]", "]", ""] {
            assert_eq!(pisah_kod(pelik), (pelik, None));
        }
    }

    #[test]
    fn setiap_baris_dikira() {
        let (entri, rosak) = muat("\n# komen\n[1] INFO a: x\n] INFO b: y\n[2] LOG c: z\n[3] WARN tiada");
        assert_eq!(entri.len(), 1);
        assert_eq!(rosak, [
            (4, Rosak::TiadaMasa),
            (5, Rosak::TahapTidakDikenali("LOG".into())),
            (6, Rosak::TiadaModul),
        ]);
    }

    #[test]
    fn kelompok_hanya_yang_berturutan() {
        let (entri, _) = muat("[1] INFO db: a\n[2] INFO db: b\n[3] INFO api: c\n[4] INFO db: d");
        assert_eq!(kelompok(&entri), [("db", 2), ("api", 1), ("db", 1)]);
        assert_eq!(kelompok(&[]), []);
    }
}
```

## Tugasan

1. **`pisah_kod`** (if-let chain) — tiga syarat dalam satu chain. Kurungan yang hilang atau kod bukan nombor
   memulangkan mesej asal, bukan panic dan bukan `50`.
2. **`urai`** (`let else`) — satu `let … else` bagi setiap bahagian, setiap satu dengan `Rosak` tersendiri. Dua ruang
   selepas `INFO` tidak boleh mengosongkan modul.
3. **`muat`** — kumpul yang baik dan yang rosak. Patutkah ini `if let` atau `match`?
4. **`kelompok`** (`while let`) — kira entri berturutan daripada modul yang sama. Kenapa `for` menyukarkan?

**Output yang dijangka:**

```text
== 5 entri ==
08:00:01 Info server: Pelayan dimulakan
08:00:05 Info db: Sambungan berjaya
10:00:00 Error db: Sambungan tamat masa (kod 500)
10:00:01 Error db: Cuba semula gagal [E:5x3]
11:45:30 Warn auth: Log masuk gagal
== 2 rosak ==
baris 7: TiadaMasa
baris 8: TahapTidakDikenali("NOTIS")
== kelompok ==
[("server", 1), ("db", 3), ("auth", 1)]
ralat: 2
```

<details>
<summary>💡 Petunjuk 1 — memotong tanpa indeks</summary>

Elakkan `&s[a..b]` sepenuhnya: itulah punca panic versi lama. `strip_prefix`, `strip_suffix`, `split_once` dan
`rsplit_once` memulangkan `Option`, jadi "tidak jumpa" menjadi `None`, bukan indeks yang salah.
</details>

<details>
<summary>💡 Petunjuk 2 — dua syarat dalam satu <code>let else</code></summary>

`baris.strip_prefix('[').and_then(|b| b.split_once(']'))` memberi `Option<(masa, baki)>`. Untuk ruang berganda, `trim()`
**selepas** memotong pada `:`.
</details>

<details>
<summary>💡 Petunjuk 3 — <code>next_if</code></summary>

`let mut it = entri.iter().peekable();` kemudian `it.next_if(|x| x.modul == e.modul)` mengambil elemen seterusnya
**hanya** jika sepadan, dan meninggalkannya jika tidak.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust,ignore
/// Tugasan 1 (if-let chain): "gagal [E:500]" → ("gagal", Some(500)).
/// Selain bentuk itu, pulangkan mesej asal dan None.
fn pisah_kod(mesej: &str) -> (&str, Option<u32>) {
    if let Some(isi) = mesej.strip_suffix(']')
        && let Some((teks, kod)) = isi.rsplit_once("[E:")
        && let Ok(kod) = kod.parse()
    {
        (teks.trim_end(), Some(kod))
    } else {
        (mesej, None)
    }
}

/// Tugasan 2 (let else): "[masa] TAHAP modul: mesej" → Entri.
fn urai(baris: &str) -> Result<Entri, Rosak> {
    let Some((masa, baki)) = baris.strip_prefix('[').and_then(|b| b.split_once(']')) else {
        return Err(Rosak::TiadaMasa);
    };
    let (teks_tahap, baki) = baki.trim_start().split_once(' ').unwrap_or((baki.trim(), ""));
    let Some(tahap) = tahap(teks_tahap) else {
        return Err(Rosak::TahapTidakDikenali(teks_tahap.to_string()));
    };
    let Some((modul, mesej)) = baki.split_once(':') else {
        return Err(Rosak::TiadaModul);
    };
    let (mesej, kod) = pisah_kod(mesej.trim());
    Ok(Entri {
        masa: masa.to_string(),
        tahap,
        modul: modul.trim().to_string(),
        mesej: mesej.to_string(),
        kod,
    })
}

/// Tugasan 3: urai semua baris. Langkau baris kosong dan komen '#'.
/// Baris rosak dikumpul bersama nombor barisnya (mula dari 1).
fn muat(teks: &str) -> (Vec<Entri>, Vec<(usize, Rosak)>) {
    let mut entri = Vec::new();
    let mut rosak = Vec::new();
    for (i, baris) in teks.lines().enumerate() {
        let baris = baris.trim();
        if baris.is_empty() || baris.starts_with('#') {
            continue;
        }
        match urai(baris) {
            Ok(e) => entri.push(e),
            Err(r) => rosak.push((i + 1, r)),
        }
    }
    (entri, rosak)
}

/// Tugasan 4 (while let): ringkaskan entri BERTURUTAN daripada modul yang sama.
/// db, db, api, db → [("db", 2), ("api", 1), ("db", 1)]
fn kelompok(entri: &[Entri]) -> Vec<(&str, usize)> {
    let mut hasil = Vec::new();
    let mut it = entri.iter().peekable();
    while let Some(e) = it.next() {
        let mut n = 1;
        while it.next_if(|x| x.modul == e.modul).is_some() {
            n += 1;
        }
        hasil.push((e.modul.as_str(), n));
    }
    hasil
}
```

Buang `#![allow(dead_code)]`, kemudian `cargo test` → `4 passed` (ujian sudah ada dalam kod permulaan).

**Kenapa begini:**

- `muat` menggunakan `match`, bukan `if let Ok(e)`: kedua-dua hasil ada tindakan. Dengan `if let`, baris 7 dan 8 akan
  lenyap, dan kita kembali kepada Senario.
- `[E:5x3]` kekal dalam mesej. Data pelik yang **kelihatan** lebih baik daripada `None` yang senyap.
- `while let` + `next_if`: badan gelung perlu memajukan iterator yang sama, sesuatu yang `for` tidak benarkan.
</details>

## 🏆 Cabaran

1. Tambah varian `Tahap::Fatal`. Compiler **tidak** menunjukkan satu ralat pun, cuma amaran `dead_code`. Kenapa? Cari
   dua tempat yang mesti anda ubah sendiri, dan tulis semula satu daripadanya supaya compiler menegur lain kali.
2. **Cuba semula:** `cuba_hingga(maks, f)` dengan `while let Err(e) = f()` dan had percubaan. Pulangkan ralat terakhir.
3. **Fail sebenar:** baca dengan `BufReader::lines()`. Baris yang gagal dibaca (`Err`) mesti dilaporkan, bukan
   menamatkan gelung.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Dua tempat itu menerima varian baru tanpa bertanya:

- `_ => None` dalam `tahap`: `"FATAL"` terus dilaporkan sebagai `TahapTidakDikenali`.
- `matches!(e.tahap, Tahap::Error)` dalam `main`: `Fatal` tidak dikira sebagai ralat.

Yang pertama tidak boleh dibuat exhaustive, kerana `match` itu melihat `&str`, dan teks boleh jadi apa sahaja. Tambah `"FATAL" => Some(Tahap::Fatal)` sendiri. Yang kedua boleh:

```rust,ignore
impl Tahap {
    fn ialah_ralat(self) -> bool {
        match self {
            Tahap::Error | Tahap::Fatal => true,
            Tahap::Info | Tahap::Warn => false,
        }
    }
}
```

Dalam `main`: `.filter(|e| e.tahap.ialah_ralat())`. Varian seterusnya akan memberi E0004 di sini.

Amaran `dead_code` bukan pengganti. Ia hilang sebaik sahaja `tahap` membina `Fatal`, walaupun kiraan ralat masih salah.

</details>

<details><summary>Jawapan 2</summary>

```rust
fn cuba_hingga<E>(maks: u32, mut f: impl FnMut() -> Result<(), E>) -> Result<(), E> {
    let mut percubaan = 1;
    while let Err(e) = f() {
        if percubaan >= maks {
            return Err(e);
        }
        percubaan += 1;
    }
    Ok(())
}

fn main() {
    let mut kali = 0;
    let hasil = cuba_hingga(5, || {
        kali += 1;
        if kali < 3 { Err(format!("gagal #{kali}")) } else { Ok(()) }
    });
    assert_eq!((hasil, kali), (Ok(()), 3)); // berhenti sebaik sahaja berjaya

    let mut kali = 0;
    let hasil = cuba_hingga(3, || {
        kali += 1;
        Err::<(), _>(format!("gagal #{kali}"))
    });
    assert_eq!((hasil, kali), (Err("gagal #3".to_string()), 3));
}
```

- `f` ialah `FnMut`, kerana operasi yang dicuba semula biasanya mengubah sesuatu.
- `maks` 0 tetap mencuba sekali. Tanpa percubaan, tiada ralat terakhir untuk dipulangkan.
- `while let Err(e)` membuang nilai `Ok`, jadi bentuk ini hanya sesuai untuk `Result<(), E>`. Untuk `Result<T, E>`, guna `loop` dengan `match`, dan `Ok(x) => return Ok(x)`.
- Untuk rangkaian, tambah jeda antara percubaan: [Retry dengan Backoff](async.md#retry-dengan-backoff).

</details>

<details><summary>Jawapan 3</summary>

Tambah `GagalDibaca(std::io::ErrorKind)` pada `Rosak`. `io::Error` sendiri tiada `PartialEq`, tetapi `ErrorKind` ada.

```rust,ignore
use std::io::{BufRead, ErrorKind};

fn muat_dari(sumber: impl BufRead) -> (Vec<Entri>, Vec<(usize, Rosak)>) {
    let mut entri = Vec::new();
    let mut rosak = Vec::new();
    for (i, baris) in sumber.lines().enumerate() {
        let baris = match baris {
            Ok(b) => b,
            Err(e) => {
                rosak.push((i + 1, Rosak::GagalDibaca(e.kind())));
                if e.kind() == ErrorKind::InvalidData {
                    continue; // bukan UTF-8: baris seterusnya masih boleh dibaca
                }
                break; // cakera atau rangkaian: ralat yang sama boleh berulang tanpa henti
            }
        };
        let baris = baris.trim();
        if baris.is_empty() || baris.starts_with('#') {
            continue;
        }
        match urai(baris) {
            Ok(e) => entri.push(e),
            Err(r) => rosak.push((i + 1, r)),
        }
    }
    (entri, rosak)
}

fn muat(teks: &str) -> (Vec<Entri>, Vec<(usize, Rosak)>) {
    muat_dari(teks.as_bytes())
}
```

```rust,ignore
    #[test]
    fn baris_bukan_utf8_dilaporkan() {
        let (entri, rosak) = muat_dari(&b"[1] INFO a: x\n\xff\xfe\n[2] INFO b: y\n"[..]);
        assert_eq!(entri.len(), 2);
        assert_eq!(rosak, [(2, Rosak::GagalDibaca(ErrorKind::InvalidData))]);
    }
```

Untuk fail: `muat_dari(BufReader::new(File::open("servis.log")?))`. `&[u8]` juga `BufRead`, jadi ujian tidak memerlukan fail, dan ujian lama terus menguji kod yang sama melalui `muat`.

`break` itu tidak senyap: sebabnya sudah masuk ke dalam `rosak`. Tanpanya, sumber yang sentiasa gagal memberi `Err` selama-lamanya, dan `rosak` membesar sehingga memori habis.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Fungsi perlu berhenti dengan `Err` jika `id` ialah `None`, dan guna `id` pada 20 baris
seterusnya. Pilihan terbaik?

- A) `if let Some(id) = id { … 20 baris … }`  B) `let Some(id) = id else { return Err(..) };`  C) `id.unwrap()`  D) `matches!`

<details><summary>Jawapan</summary>

**B** (atau `id.ok_or(..)?`). A memasukkan seluruh fungsi ke dalam blok; C panic; D tidak memberi nilainya.
</details>

**2. Ramal output.**

```rust
fn main() {
    let x = Some(5);
    if let Some(x) = x
        && x > 3
    {
        println!("{x}");
    }
    println!("{x:?}");
}
```

<details><summary>Jawapan</summary>

`5`, kemudian `Some(5)`. `x` di dalam menutupi (shadow) `x` di luar dan hanya hidup dalam chain dan bloknya.
</details>

**3. Compile atau tidak?**

```rust
fn tamat(sebab: &str) -> ! {
    println!("tamat: {sebab}");
    std::process::exit(2)
}

fn main() {
    let port: Option<u16> = None;
    let Some(p) = port else { tamat("tiada port") };
    println!("{p}");
}
```

<details><summary>Jawapan</summary>

**Compile.** `tamat` memulangkan `!`, jadi blok `else` diverge. Program mencetak `tamat: tiada port` dan keluar dengan
kod 2.
</details>

**4. Cari bug.** Kerja yang gagal patut dimasukkan semula ke barisan. Program tergantung.

```rust,ignore
while let Some(id) = barisan.lock().unwrap().pop() {
    if !proses(id) {
        barisan.lock().unwrap().push(id);
    }
}
```

<details><summary>Jawapan</summary>

Guard daripada `lock()` pertama masih hidup dalam badan gelung, jadi `lock()` kedua menunggu dirinya sendiri. Betulkan:
`loop { let item = barisan.lock().unwrap().pop(); let Some(id) = item else { break }; … }`. (Dan hadkan percubaan, kalau
tidak kerja yang sentiasa gagal berpusing selama-lamanya.)
</details>

**5. Terangkan.** Kenapa `if let` pada enum milik sendiri boleh menjadi lebih berbahaya daripada `match`?

<details><summary>Jawapan</summary>

`match` tanpa `_` gagal compile bila varian baru ditambah. `if let` menganggap semua varian baru "tidak penting", tanpa
bertanya.
</details>

**6. Senario.** Import CSV melaporkan "berjaya", tetapi hanya 312 daripada 5 000 baris masuk. Kod:
`while let Some(Ok(r)) = rekod.next() { simpan(r); }`. Apa berlaku?

<details><summary>Jawapan</summary>

Baris 313 rosak (`Some(Err(_))`). Pattern gagal, gelung tamat, dan kod selepasnya menganggap data sudah habis. Guna
`for hasil in rekod` dengan `match`, dan kira yang rosak.
</details>

---

# 📌 Intipati

- `if let` = satu kes, yang lain **senyap**. Pastikan senyap itu disengajakan.
- `let else` = prasyarat. Nama hidup selepasnya; `else` mesti keluar.
- `while let` tamat pada pattern pertama yang gagal: `Some(Ok(x))` menyamakan "rosak" dengan "habis".
- Chain (`&&`, edition 2024) menggantikan `if let` bersarang; tiada `||`.
- `match` bila lebih daripada satu kes ada tindakan, atau enum akan berkembang.
- Guard `lock()` dalam `while let` hidup sepanjang badan gelung. Ambil nilai dahulu.
- Varian mesti ditulis penuh: `if let aktif = status` sentiasa benar.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Match & Pattern Matching](match_advanced.md) | Sintaks pattern, exhaustiveness |
| [Destructuring](destructuring.md) | Bab seterusnya: struct, tuple, slice dalam pattern |
| [Option & Result](option_result.md) | `map`, `and_then`, `ok_or` sebagai ganti `if let` |
| [unwrap vs ?](unwrap_vs_question_mark.md) | `?` sebagai ganti `let else` |
| [Error Handling](error_handling.md) | Enum ralat seperti `Rosak` |

---

# 📋 Rujukan Pantas — if let Cheat Sheet

```rust,ignore
if let PATTERN = NILAI { .. } else { .. }
if let P1 = v1 && let P2 = v2 && SYARAT { .. }     // edition 2024
while let PATTERN = NILAI { .. }                    // tamat bila tidak sepadan
let PATTERN = NILAI else { return };                // else mesti diverge
matches!(NILAI, PATTERN)                            // bool

if let Some(x @ 1..=10) = opt { .. }                // @ dengan julat
if let Enum::A(x) | Enum::B(x) = val { .. }         // or-pattern
if let [pertama, .., akhir] = slice { .. }          // slice
```

| Daripada | Kepada |
|---|---|
| `match v { Some(x) => f(x), _ => {} }` | `if let Some(x) = v { f(x) }` |
| `if let Some(x) = a { if let Some(y) = b { .. } }` | `if let Some(x) = a && let Some(y) = b { .. }` |
| `if let Some(x) = v { ..banyak.. } else { return }` | `let Some(x) = v else { return };` |
| `match r { Ok(v) => .., Err(e) => .. }` | **Kekalkan**: `if let Ok(v) … else` menghilangkan `e` |

---

*`if let` ringkas kerana ia membuang satu kes. Pastikan anda tahu kes yang mana.* 🦀
