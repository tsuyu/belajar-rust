# 🐛 Debugging dalam Rust — Panduan untuk Programmer Baru

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Mula di sini** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Tooling: Editor, fmt, clippy](tooling.md)
>
> 🎯 **Anda akan boleh:**
> - baca mesej compiler: ralat pertama dahulu, dan bila cadangan tidak patut diikut
> - guna `dbg!`, log dan debugger tanpa mencemari output
> - baca backtrace dan cari rangka yang penting
> - tukar aduan kepada ujian yang gagal, kemudian betulkan
> - cari punca dengan membahagi dua data atau sejarah (`git bisect`)
>
> ➡️ **Seterusnya:** [Asas Bahasa](asas_bahasa.md) · 🔗 **Berkaitan:** [Glosari](glosari.md), [Unit Testing](unit_testing.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi membaca mesej compiler, `dbg!`, backtrace, debugger dan **strategi** mencari bug.
> `check`/`clippy`/`fmt` harian → [Tooling](tooling.md); menulis ujian → [Unit Testing](unit_testing.md); logging production →
> [Audit Trail & Logging](audit_trail_logging.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. Laluan fail ditunjukkan dengan `/`, dan laluan pustaka dipendekkan.
>
> 🧭 **Bacaan pertama?** Baca Tahap 1, 2, 5 dan 7, kemudian buat makmal. Tahap 3 dan 4 boleh langkau dahulu. Tidak mengapa jika beberapa
> perkataan (ownership, trait) masih asing; kembali ke sini selepas Tahap 1 buku ini.

---

## 🎬 Senario: Panduan Debugging yang Tidak Pernah Dijalankan

Versi lama bab ini mengajar debugging, dan mendakwa tiga perkara:

| Dakwaan lama | Bila kami jalankannya |
|---|---|
| Contoh ini "infinite-ish loop!" kerana `len()` berubah | Tamat serta-merta: `[1, 2, 3, 0, 10, 20]` |
| Contoh ini panic pada data besar; cari dengan bisection | **Tidak compile** langsung |
| "Tulis test yang GAGAL dulu", dengan contoh ujian | Semua ujian itu **lulus**; tiada bug di situ |

Semuanya kelihatan munasabah. Tiada siapa menjalankannya. Inilah gelung pertama:

```rust
fn main() {
    let mut v = vec![1, 2, 3];
    for i in 0..v.len() {
        v.push(i * 10);
    }
    println!("{v:?}");
}
```

`0..v.len()` dikira **sekali**, sebelum gelung bermula. Penulisnya *yakin* ia dikira setiap pusingan, dan keyakinan tidak meninggalkan
kesan pada skrin.

**Bug ialah jarak antara apa yang anda jangka dengan apa yang berlaku.** Debugging ialah kerja mengukur jarak itu, bukan meneka. Setiap
alat dalam bab ini hanyalah cara berlainan untuk bertanya kepada program: "apa yang *sebenarnya* berlaku di sini?"

## 🤔 Fikir Dulu

1. Compiler memberi 14 ralat. Yang mana dibetulkan dahulu?
2. Program compile dengan satu amaran, tetapi jumlahnya sentiasa 0. Di mana anda mula mencari?
3. Backtrace ada 10 baris, dan 6 daripadanya bukan kod anda. Baris mana yang penting?
4. Semalam betul, hari ini salah, dan ada 500 commit di antaranya. Berapa kali anda perlu menguji?

<details>
<summary>💡 Petunjuk</summary>

1. Yang **pertama** sahaja, kemudian compile semula: lihat [Satu Kesilapan, Banyak Ralat](#satu-kesilapan-banyak-ralat).
2. Amaran itu: lihat [Amaran Sering Kali Bug](#amaran-sering-kali-bug).
3. Yang pertama dari atas yang menunjuk ke `src/`: lihat [RUST_BACKTRACE](#cargo-run-dengan-rust_backtrace).
4. Lebih kurang 9: lihat [git bisect](#strategi-2-git-bisect--commit-mana).
</details>

## 🗺️ Visual: Empat Tahap Kelantangan

```text
 LANTANG                                                                          SENYAP
 ────────────────────────────────────────────────────────────────────────────────────►
 1. ralat compiler      2. amaran             3. panic                4. jawapan salah
    tidak boleh jalan      boleh jalan,          berhenti, dengan        tiada mesej
                           ada petunjuk          fail dan baris          langsung

 alat: baca ralat 1     baca, jangan          RUST_BACKTRACE          dbg!, ujian,
       --explain        diamkan               rangka src/ pertama     bisection
```

Debugging yang baik menolak bug ke **kiri**: jawapan salah menjadi ujian yang gagal; panic menjadi `Result`; amaran dibaca hari ini.

## 🧾 Analogi: Mekanik

Mekanik yang teruk menukar alat ganti sehingga bunyi itu hilang. Mekanik yang baik bertanya: "bunyi itu bila enjin sejuk, atau bila membelok?"
Setiap soalan **membahagi dua** tempat bug boleh bersembunyi. Menukar tiga perkara serentak menghilangkan jawapannya: jika bunyi hilang, anda
tidak tahu yang mana puncanya.

---

## Peta Panduan Debugging

```text
Tahap 1 → println!, eprintln!, dbg!
Tahap 2 → Baca mesej compiler
Tahap 3 → Logging                        (boleh langkau dahulu)
Tahap 4 → Debugger                       (boleh langkau dahulu)
Tahap 5 → Ujian sebagai alat debug
Tahap 6 → Backtrace dan clippy
Tahap 7 → Strategi: bahagi dua, git bisect, contoh minimum
🧪      → Dari Salah ke Betul: 5 Ralat
🏗️      → Makmal: Resit
```

---

# TAHAP 1: println! & dbg! — Cara Paling Mudah 🖨️

## Dua Saluran: stdout dan stderr

```rust
fn main() {
    let markah = vec![80, 95, 70];
    println!("Bilangan: {}", markah.len()); // untuk pengguna → stdout
    eprintln!("DEBUG markah = {markah:?}"); // untuk anda → stderr
}
```

Kedua-duanya muncul di terminal, tetapi melalui saluran berlainan. `cargo run > hasil.txt` menyimpan hanya:

```text
Bilangan: 3
```

dan `DEBUG markah = [80, 95, 70]` kekal di skrin. Cetak nota debug dengan `eprintln!` supaya ia tidak mencemari output sebenar.

## `{:?}` Menunjukkan yang Tidak Kelihatan

```rust
#[derive(Debug)]
struct Pekerja {
    id: u32,
    nama: String,
}

fn main() {
    let p = Pekerja { id: 1, nama: "Aina".to_string() };
    println!("{p:?}");
    println!("{p:#?}");
    println!("{} {}", p.id, p.nama);

    let dibaca = "Aina\r"; // hujung baris Windows yang tidak dibuang
    println!("{}", dibaca == p.nama);
    println!("{dibaca:?}");
}
```

Output:

```text
Pekerja { id: 1, nama: "Aina" }
Pekerja {
    id: 1,
    nama: "Aina",
}
1 Aina
false
"Aina\r"
```

- `{:?}` satu baris; `{:#?}` berbaris-baris. Kedua-duanya memerlukan `#[derive(Debug)]` pada jenis anda.
- Dua teks yang "sama" tetapi `==` memberi `false`? Cetak dengan `{:?}`: `\r`, `\t` dan ruang di hujung akan kelihatan.

## dbg! — Cara Paling Berguna untuk Debug

```rust
fn main() {
    let harga = 250;
    let kuantiti = 3;

    let jumlah = dbg!(harga * kuantiti) + 100; // dbg! memulangkan nilainya
    println!("{jumlah}");

    let markah = vec![80, 95];
    dbg!(&markah, jumlah > 500);
}
```

Output (`850` ke stdout, selebihnya ke stderr):

```text
[src/main.rs:5:18] harga * kuantiti = 750
850
[src/main.rs:9:5] &markah = [
    80,
    95,
]
[src/main.rs:9:5] jumlah > 500 = true
```

- `dbg!` mencetak fail, baris, lajur, **ungkapan** dan nilainya, kemudian memulangkan nilai itu. Jadi ia boleh diselitkan di tengah kiraan.
- Tulis `dbg!(&x)`, bukan `dbg!(x)`, bagi `String` dan `Vec`: tanpa `&`, `dbg!` mengambil nilai itu
  ([Ralat 1](#ralat-1-e0382--dbg-mengambil-nilai)).
- `dbg!` **masih mencetak dalam `--release`**. Buang sebelum commit; `cargo clippy -- -D clippy::dbg_macro` menangkap yang tertinggal.

## 🧠 Brain Teaser #1

Fungsi ini memanggil dirinya sendiri. Apakah susunan output?

```rust
fn faktorial(n: u64) -> u64 {
    eprintln!("→ faktorial({n})");
    let hasil = if n == 0 { 1 } else { n * faktorial(n - 1) };
    eprintln!("← faktorial({n}) = {hasil}");
    hasil
}

fn main() {
    println!("{}", faktorial(3));
}
```

<details>
<summary>👀 Jawapan</summary>

```text
→ faktorial(3)
→ faktorial(2)
→ faktorial(1)
→ faktorial(0)
← faktorial(0) = 1
← faktorial(1) = 1
← faktorial(2) = 2
← faktorial(3) = 6
6
```

Semua `→` dahulu, kemudian `←` dalam susunan terbalik: setiap panggilan menunggu panggilan di dalamnya selesai. Mencetak **masuk dan keluar** ialah
cara cepat melihat aliran yang tidak anda faham.
</details>

---

# TAHAP 2: Baca Mesej Error Compiler 📖

## Anatomi Error Mesej Rust

```rust,compile_fail,E0308
fn cukai(sen: i64) -> i64 {
    sen * 6 / 100
}

fn main() {
    let harga = "1050";
    println!("{}", cukai(harga));
}
```

```text
error[E0308]: mismatched types
 --> src/main.rs:7:26
  |
7 |     println!("{}", cukai(harga));
  |                    ----- ^^^^^ expected `i64`, found `&str`
  |                    |
  |                    arguments to this function are incorrect
  |
note: function defined here
 --> src/main.rs:1:4
  |
1 | fn cukai(sen: i64) -> i64 {
  |    ^^^^^ --------
```

Baca dalam susunan ini:

1. **Baris pertama**: `E0308`, *mismatched types*. Apa masalahnya.
2. **`-->`**: fail, baris, lajur. Di mana compiler *perasan*.
3. **`^^^^^`**: `expected i64, found &str`. *Expected* = yang dituntut oleh kod di sekelilingnya. *Found* = yang anda beri.
4. **`-----`, `note:`, `help:`**: konteks. Di sini, tandatangan `cukai`.

Tempat compiler perasan **tidak semestinya** tempat kesilapan. Di sini baris 7 ditanda, tetapi yang patut diubah ialah baris 6: `let harga = 1050;`.

`rustc --explain E0308` memberi penjelasan penuh dengan contoh, tanpa internet.

## Satu Kesilapan, Banyak Ralat

Seseorang tersalah taip satu huruf: `Itm`.

```rust,compile_fail,E0425
struct Itm {
    harga: i64,
}

fn mahal(i: &Item) -> bool {
    i.harga > 1000
}

fn main() {
    let a = Item { harga: 500 };
    let b = Item { harga: 1500 };
    println!("{} {}", mahal(&a), mahal(&b));
}
```

Compiler memberi **tiga** ralat, dan tiada satu pun pada baris yang salah:

```text
error[E0425]: cannot find type `Item` in this scope
 --> src/main.rs:5:14
error[E0422]: cannot find struct, variant or union type `Item` in this scope
  --> src/main.rs:10:13
error[E0422]: cannot find struct, variant or union type `Item` in this scope
  --> src/main.rs:11:13
```

Setiap satu ada nota `similarly named struct Itm defined here`, menunjuk baris 1. Cadangannya pula ialah menukar `Item` kepada `Itm` di tiga tempat: ia
compile, dan mengekalkan salah ejaan.

**Kaedah:** tatal ke **atas**, betulkan ralat **pertama**, compile semula. Jangan kerjakan senarai itu satu demi satu; kebanyakannya mungkin hilang sendiri.

## Cadangan Compiler Bukan Perintah

Compiler tahu apa yang *akan compile*. Ia tidak tahu apa yang anda *maksudkan*:

```rust,compile_fail,E0425
fn main() {
    let markah_1 = 80;
    let markah_2 = 95;
    println!("{}", (markah_1 + markah_2 + markah_3) / 3);
}
```

```text
error[E0425]: cannot find value `markah_3` in this scope
 --> src/main.rs:4:43
  |
4 |     println!("{}", (markah_1 + markah_2 + markah_3) / 3);
  |                                           ^^^^^^^^ not found in this scope
  |
help: a local variable with a similar name exists
  |
4 -     println!("{}", (markah_1 + markah_2 + markah_3) / 3);
4 +     println!("{}", (markah_1 + markah_2 + markah_1) / 3);
  |
```

Ikut cadangan itu, dan program mencetak `85`: markah pertama dikira dua kali, dan ralat yang lantang bertukar menjadi jawapan salah yang senyap. Yang
sebenarnya hilang ialah `let markah_3 = …`.

Bagi E0382, cadangan `.clone()` pun begitu: ia compile, tetapi pinjaman `&` selalunya jawapan yang lebih baik. Lihat [Ownership](ownership.md).

## Amaran Sering Kali Bug

Program ini compile dan mencetak `0`. Jumlah sebenar 245.

```rust
fn main() {
    let markah = [80, 95, 70];
    let jumlah = 0;
    for m in markah {
        let jumlah = jumlah + m;
    }
    std::fs::remove_file("laporan-lama.txt");
    println!("{jumlah}");
}
```

```text
warning: unused variable: `jumlah`
 --> src/main.rs:5:13
  |
5 |         let jumlah = jumlah + m;
  |             ^^^^^^ help: if this is intentional, prefix it with an underscore: `_jumlah`
  |
  = note: `#[warn(unused_variables)]` (part of `#[warn(unused)]`) on by default

warning: unused `Result` that must be used
 --> src/main.rs:7:5
  |
7 |     std::fs::remove_file("laporan-lama.txt");
  |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |
  = note: this `Result` may be an `Err` variant, which should be handled
  = note: `#[warn(unused_must_use)]` (part of `#[warn(unused)]`) on by default
help: use `let _ = ...` to ignore the resulting value
  |
7 |     let _ = std::fs::remove_file("laporan-lama.txt");
  |     +++++++
```

- Amaran pertama **ialah** bugnya: `let` di dalam gelung mencipta `jumlah` baru setiap pusingan. Menambah `_` seperti yang dicadangkan hanya menutup mulut
  compiler. Yang betul: `let mut jumlah = 0;` di luar, dan `jumlah += m;` di dalam.
- Amaran kedua: jika fail itu gagal dipadam, tiada siapa akan tahu.

Jangan mulakan dengan `#[allow(unused)]`. Sasarkan **sifar amaran**, supaya amaran baru kelihatan.

## 🧠 Brain Teaser #2

`cargo build` memberi ralat ini. Kurungan mana yang hilang?

```text
error: this file contains an unclosed delimiter
  --> src/main.rs:10:3
   |
 1 | fn tahap(markah: u32) -> &'static str {
   |                                       - unclosed delimiter
...
 4 |     } else {
   |            - this delimiter might not be properly closed...
 5 |         "B"
 6 | }
   | - ...as it matches this but it has different indentation
...
10 | }
   |  ^
```

<details>
<summary>👀 Jawapan</summary>

Kurungan yang menutup `else {`, selepas `"B"` pada baris 5. Fail itu **tamat** pada baris 10, jadi di situlah compiler perasan. Petunjuk sebenar ialah dua
label di tengah: `else {` pada baris 4 dipadankan dengan `}` pada baris 6, tetapi inden mereka tidak sama.

`cargo fmt` tidak dapat membantu selagi kurungan tidak seimbang; inden yang betul semasa menaip membantu.
</details>

---

# TAHAP 3: Logging — Untuk Kod Yang Lebih Serius 📋

`eprintln!` mesti dibuang selepas selesai. Log boleh **kekal**, dan dihidupkan bila perlu.

## log + env_logger

```bash
cargo add log env_logger
```

```rust
use log::{debug, info, warn};

fn purata(markah: &[u32]) -> Option<u32> {
    debug!("markah = {markah:?}");
    if markah.is_empty() {
        warn!("tiada markah");
        return None;
    }
    let mut jumlah = 0;
    for m in markah {
        jumlah += m;
    }
    info!("{} markah dikira", markah.len());
    Some(jumlah / markah.len() as u32)
}

fn main() {
    env_logger::init(); // membaca RUST_LOG
    println!("{:?}", purata(&[80, 90]));
    println!("{:?}", purata(&[]));
}
```

| Jalankan dengan | Output |
|---|---|
| (tiada `RUST_LOG`) | hanya `error!`, jadi tiada log di sini |
| `RUST_LOG=warn` | `warn!` dan `error!` |
| `RUST_LOG=debug` | semua kecuali `trace!` |

Dengan `RUST_LOG=debug`:

```text
[2026-12-22T08:00:00Z DEBUG kelas] markah = [80, 90]
[2026-12-22T08:00:00Z INFO  kelas] 2 markah dikira
Some(85)
[2026-12-22T08:00:00Z DEBUG kelas] markah = []
[2026-12-22T08:00:00Z WARN  kelas] tiada markah
None
```

Menetapkan pemboleh ubah persekitaran berbeza mengikut shell:

```text
Linux, macOS, Git Bash    RUST_LOG=debug cargo run
PowerShell                $env:RUST_LOG = "debug"; cargo run      (kekal sehingga tetingkap ditutup)
cmd                       set RUST_LOG=debug&& cargo run
```

## tracing — Untuk Server dan Async

`tracing` menambah **konteks**: setiap baris membawa nama fungsi dan argumennya. Itu penting bila seratus permintaan bercampur dalam satu log.

```rust
use tracing::{debug, info, instrument};

#[instrument(skip(kata_laluan))] // jangan sekali-kali log rahsia
fn log_masuk(nama: &str, kata_laluan: &str) -> bool {
    debug!(panjang = kata_laluan.len(), "memeriksa");
    let sah = kata_laluan.len() >= 12;
    info!(sah, "selesai");
    sah
}

fn main() {
    tracing_subscriber::fmt()
        .with_max_level(tracing::Level::DEBUG)
        .without_time()
        .init();
    log_masuk("aina", "pendek");
}
```

Output:

```text
DEBUG log_masuk{nama="aina"}: masuk: memeriksa panjang=6
 INFO log_masuk{nama="aina"}: masuk: selesai sah=false
```

`skip(kata_laluan)` wajib: `#[instrument]` merekod **semua** argumen secara lalai. Format JSON, fail log dan penapisan:
[Audit Trail & Logging](audit_trail_logging.md).

---

# TAHAP 4: Debugger — Untuk Bug Yang Susah 🔬

Debugger menghentikan program di tengah jalan dan membiarkan anda melihat semua pembolehubah, tanpa menambah satu pun `dbg!`.

## Cara Paling Mudah: VS Code

1. Pasang extension **rust-analyzer** dan **CodeLLDB**.
2. Klik di sebelah kiri nombor baris untuk meletakkan **breakpoint** (titik merah).
3. Klik **Debug** di atas `fn main` atau di atas mana-mana `#[test]`.

| Kekunci | Tindakan |
|---|---|
| F10 | *Step over*: jalankan baris ini, berhenti di baris seterusnya |
| F11 | *Step into*: masuk ke dalam fungsi yang dipanggil |
| Shift+F11 | *Step out*: habiskan fungsi ini, kembali kepada pemanggil |
| F5 | Teruskan sehingga breakpoint seterusnya |

**Breakpoint bersyarat** (klik kanan pada titik merah) menjimatkan masa bagi gelung panjang: berhenti hanya bila `i == 4312`.

Untuk menghantar argumen atau menetapkan pemboleh ubah persekitaran, buat `.vscode/launch.json`:

```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "type": "lldb",
            "request": "launch",
            "name": "Debug resit",
            "cargo": { "args": ["build", "--bin=resit"] },
            "args": [],
            "env": { "RUST_BACKTRACE": "1" },
            "cwd": "${workspaceFolder}"
        }
    ]
}
```

## Dari Terminal (Linux, macOS)

`rust-gdb` dan `rust-lldb` datang bersama rustup dan memaparkan `Vec` dan `String` dengan lebih mudah dibaca. Kedua-duanya memerlukan `gdb` atau `lldb`
dipasang berasingan. Pada Windows dengan toolchain MSVC (lalai), guna CodeLLDB.

| Nak… | gdb | lldb |
|---|---|---|
| breakpoint | `break main.rs:15` | `b main.rs:15` |
| mula / teruskan | `run` / `continue` | `run` / `continue` |
| langkah / masuk | `next` / `step` | `next` / `step` |
| lihat pembolehubah | `info locals`, `print x` | `frame variable`, `p x` |
| siapa memanggil | `backtrace` | `bt` |

> Debug binaan biasa (`cargo build`), bukan `--release`: optimizer menggabungkan fungsi dan membuang pembolehubah, jadi langkah akan melompat-lompat.

---

# TAHAP 5: Tests sebagai Alat Debug 🧪

## Tulis Ujian yang Gagal Dahulu

Aduan: *"Kerja 10 jam, sepatutnya dibayar 12 jam (kadar berganda selepas 8 jam), tetapi dapat 11."* Jangan sentuh fungsinya lagi. Terjemahkan aduan
kepada ujian:

```rust
fn gaji_lebih_masa(jam: i64, kadar_sen: i64) -> i64 {
    if jam <= 8 {
        jam * kadar_sen
    } else {
        8 * kadar_sen + (jam - 8) * kadar_sen * 3 / 2
    }
}

fn main() {
    println!("{}", gaji_lebih_masa(10, 1000));
}

#[cfg(test)]
mod tests {
    use super::*;

    // Aduan: "kerja 10 jam tetapi dibayar 11 jam, sepatutnya 12 (kadar berganda)"
    #[test]
    fn dua_jam_lebih_dibayar_berganda() {
        assert_eq!(gaji_lebih_masa(10, 1000), 12_000);
    }

    #[test]
    fn hari_biasa() {
        assert_eq!(gaji_lebih_masa(8, 1000), 8_000);
    }
}
```

`cargo test`:

```text
running 2 tests
test tests::hari_biasa ... ok
test tests::dua_jam_lebih_dibayar_berganda ... FAILED

failures:

---- tests::dua_jam_lebih_dibayar_berganda stdout ----

thread 'tests::dua_jam_lebih_dibayar_berganda' (12345) panicked at src/main.rs:20:9:
assertion `left == right` failed
  left: 11000
 right: 12000
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

Sekarang bug itu boleh diulang dalam satu saat. `left` ialah yang pertama ditulis (hasil sebenar), `right` yang kedua (jangkaan). Beza 1000 = satu jam: kadar
lebih masa ialah 1.5 (`* 3 / 2`), bukan 2. Betulkan kepada `* 2`, dan ujian yang sama menjadi pengawal selama-lamanya.

**Jika ujian baru terus lulus, anda belum menemui bugnya.** Itulah kesilapan contoh dalam versi lama bab ini.

`cargo test` menyembunyikan `println!` dan `dbg!` daripada ujian yang lulus. Untuk melihat semuanya: `cargo test nama_ujian -- --nocapture`. Selebihnya:
[Unit Testing](unit_testing.md).

## `assert!` dan `debug_assert!`: Tulis Andaian Anda

```rust
fn purata(markah: &[u32]) -> u32 {
    debug_assert!(!markah.is_empty(), "markah kosong");
    let mut jumlah = 0;
    for m in markah {
        jumlah += m;
    }
    jumlah / markah.len().max(1) as u32
}

fn main() {
    println!("{}", purata(&[80, 90]));
    println!("{}", purata(&[]));
}
```

| Binaan | Baris kedua |
|---|---|
| `cargo run` | panic: `markah kosong` |
| `cargo run --release` | `0` |

`debug_assert!` hilang dalam `--release`. Guna `assert!` untuk syarat yang mesti dijaga di production, dan `Option`/`Result` untuk input yang memang boleh
datang kosong.

---

# TAHAP 6: Cargo Tools — Debug dengan Tools 🔧

## cargo run dengan RUST_BACKTRACE

```rust
fn markah_ke(markah: &[u32], n: usize) -> u32 {
    markah[n]
}

fn terakhir(markah: &[u32]) -> u32 {
    markah_ke(markah, markah.len())
}

fn main() {
    let ujian_1 = [80, 95, 70];
    println!("{}", markah_ke(&ujian_1, 0));
    println!("{}", terakhir(&ujian_1));
}
```

```text
80

thread 'main' (12345) panicked at src/main.rs:2:5:
index out of bounds: the len is 3 but the index is 3
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace
```

Baris 2 hanyalah tempat ia **meletup**. `markah[n]` tidak salah; seseorang memberinya `n` yang salah. Siapa? Jalankan semula dengan backtrace:

```text
Linux, macOS, Git Bash    RUST_BACKTRACE=1 cargo run
PowerShell                $env:RUST_BACKTRACE = 1; cargo run
```

```text
thread 'main' (12345) panicked at src/main.rs:2:5:
index out of bounds: the len is 3 but the index is 3
stack backtrace:
   0: std::panicking::panic_handler
             at …/library/std/src/panicking.rs:676
   1: core::panicking::panic_fmt
             at …/library/core/src/panicking.rs:80
   2: core::panicking::panic_bounds_check
             at …/library/core/src/panicking.rs:271
   3: panik::markah_ke
             at ./src/main.rs:2
   4: panik::terakhir
             at ./src/main.rs:6
   5: panik::main
             at ./src/main.rs:12
   6: core::ops::function::FnOnce::call_once<void (*)(),tuple$<> >
             at …/library/core/src/ops/function.rs:250
note: Some details are omitted, run with `RUST_BACKTRACE=full` for a verbose backtrace.
```

Cara baca:

1. Langkau `std::`, `core::` dan `alloc::` di atas: itu jentera panic.
2. Cari rangka **pertama yang menunjuk ke `src/` anda**: rangka 3, `markah_ke`, baris 2. Tempat letupan.
3. Turun satu demi satu dan tanya "adakah argumen di sini betul?". Rangka 4, `terakhir`, baris 6: `markah.len()`. Itu puncanya; indeks terakhir ialah
   `len() - 1`.

Nombor selepas `'main'` ialah ID thread; ia berubah setiap kali.

**Dalam `--release`**, fungsi kecil digabungkan. Program yang sama menunjukkan `panik::main` sahaja: tiada `markah_ke`, tiada `terakhir`, tiada nombor baris.
Tambah ini supaya backtrace production kembali penuh (diuji):

```toml
[profile.release]
debug = "line-tables-only"
```

## cargo clippy — Bug yang Compile

```rust
fn bayaran(sen: i64, ahli: bool) -> i64 {
    if ahli {
        sen * 90 / 100
    } else {
        sen * 90 / 100
    }
}

fn main() {
    println!("{} {}", bayaran(1000, true), bayaran(1000, false));
}
```

```text
warning: this `if` has identical blocks
 --> src/main.rs:2:13
  |
2 |       if ahli {
  |  _____________^
3 | |         sen * 90 / 100
4 | |     } else {
  | |_____^
  |
note: same as this
 --> src/main.rs:4:12
  |
4 |       } else {
  |  ____________^
5 | |         sen * 90 / 100
6 | |     }
  | |_____^
  = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#if_same_then_else
  = note: `#[warn(clippy::if_same_then_else)]` on by default
```

Compiler berpuas hati; clippy perasan bahawa ahli dan bukan ahli membayar jumlah yang sama. Salin-tampal yang terlupa diubah. Penggunaan harian:
[Tooling](tooling.md).

## Alat Lain

| Alat | Bila |
|---|---|
| `cargo expand` | macro menghasilkan sesuatu yang pelik ([Macros](macros_declarative.md)) |
| `cargo +nightly miri test` | ada `unsafe`, curiga *undefined behavior* ([Unsafe Rust](unsafe_rust.md)) |
| `samply`, flamegraph | betul tetapi **lambat** ([Benchmarking](benchmarking.md)) |

---

# TAHAP 7: Strategi Debug yang Berkesan 🧠

## Kitaran Lima Langkah

```text
 1. ULANG      boleh saya buat ia berlaku lagi, setiap kali?
 2. NYATAKAN   saya jangka ___, saya dapat ___
 3. TEKA       satu punca yang mungkin
 4. UJI        satu pemerhatian yang boleh MEMBUKTIKAN tekaan itu salah
 5. ULANG 3–4  ubah SATU perkara setiap kali; undur jika tidak membantu
```

## Strategi 1: Bahagi Dua (Data)

```rust
fn jumlah(baris: &[&str]) -> i64 {
    let mut jumlah = 0;
    for b in baris {
        let n: i64 = b.parse().unwrap_or(0); // yang gagal dikira 0, dengan senyap
        jumlah += n;
    }
    jumlah
}

fn main() {
    let data = ["10", "20", "30", "4O", "50", "60", "70", "80"];
    // Jangka 360, dapat 320. Bahagian mana?
    println!("semua : {}", jumlah(&data));
    println!("0..4  : {} (jangka 100)", jumlah(&data[0..4]));
    println!("4..8  : {} (jangka 260)", jumlah(&data[4..8]));
    println!("2..4  : {} (jangka 70)", jumlah(&data[2..4]));
    println!("3..4  : {} (jangka 40) → {:?}", jumlah(&data[3..4]), data[3]);
}
```

Output:

```text
semua : 320
0..4  : 60 (jangka 100)
4..8  : 260 (jangka 260)
2..4  : 30 (jangka 70)
3..4  : 0 (jangka 40) → "4O"
```

Lapan baris, tiga pembahagian: `"4O"` dengan huruf O, bukan sifar. Seribu baris memerlukan kira-kira sepuluh. Teknik yang sama berfungsi untuk kod: letak
`dbg!` di **tengah** aliran. Nilai di situ masih betul? Bug di bawahnya. Sudah salah? Di atasnya.

(Punca sebenar ialah `unwrap_or(0)`, yang menukar data rosak menjadi jawapan salah yang senyap.)

## Strategi 2: `git bisect` — Commit Mana?

"Minggu lepas betul." Git boleh mencari commit yang merosakkannya. Tulis ujian yang gagal hari ini dalam fail **baru** (supaya ia kekal bila git bertukar
commit), kemudian:

```text
$ git bisect start HEAD v1.0          # HEAD rosak, v1.0 baik
$ git bisect run cargo test -q --test sempadan
Bisecting: 3 revisions left to test after this (roughly 2 steps)
Bisecting: 1 revision left to test after this (roughly 1 step)
Bisecting: 0 revisions left to test after this (roughly 0 steps)
da20fd9d… is the first bad commit
    versi 6
$ git bisect reset
```

(Dijalankan pada repo contoh dengan lapan commit; baris lain dipotong.) 500 commit memerlukan kira-kira 9 ujian. Pastikan tiada perubahan yang belum
di-commit sebelum bermula, dan jangan lupa `git bisect reset`.

## Strategi 3: Contoh Minimum

Buat projek baru yang kosong, salin **hanya** kod yang menunjukkan bug, dan terus buang baris sehingga bug itu hilang. Baris terakhir yang dibuang ialah
petunjuknya. Hasilnya juga soalan yang baik untuk ditanya kepada orang lain, melalui [Rust Playground](https://play.rust-lang.org/).

## Strategi 4: Terangkan kepada Itik Getah

Terangkan kod anda baris demi baris kepada rakan, atau kepada objek di atas meja: apa yang *sepatutnya* berlaku, dan bagaimana anda **tahu** itu yang
berlaku. Berhenti pada ayat pertama yang bermula dengan "sepatutnya". Di situlah andaian yang belum diuji.

## Bertanya Soalan yang Baik

Sertakan: (1) mesej ralat **penuh** sebagai teks, bukan gambar; (2) contoh minimum; (3) apa yang anda jangka; (4) apa yang anda dapat; (5) apa yang sudah
dicuba. Forum rasmi: [users.rust-lang.org](https://users.rust-lang.org/).

## 🧠 Brain Teaser #3

Program memberi jumlah yang salah. Anda menukar tiga perkara serentak, dan kini ia betul. Apa yang anda **tidak** tahu?

<details>
<summary>👀 Jawapan</summary>

Yang mana satu membetulkannya, sama ada dua yang lain merosakkan sesuatu, dan sama ada bug itu benar-benar difahami atau cuma tersembunyi. Undur ketiga-tiganya,
kemudian masukkan satu demi satu, dengan ujian yang gagal sebagai hakim.
</details>

---

# 🔬 Di Bawah Tabir

1. **`dbg!` ialah macro**, jadi ia melihat **teks** ungkapan anda (`harga * kuantiti`), bukan hanya nilainya. Fungsi biasa tidak boleh.
2. **Panic mencetak mesej, kemudian *unwind***: setiap fungsi ditutup dari dalam ke luar dan nilainya dilepaskan. Backtrace ialah senarai fungsi yang sedang
   terbuka pada saat itu.
3. **Nombor baris disimpan berasingan** daripada kod mesin, sebagai *debug info*. Binaan debug ada semuanya; `--release` secara lalai tiada untuk kod anda.
4. **`cargo check` tidak menangkap semuanya.** Sesetengah semakan, seperti `v[5]` pada array bersaiz 3, hanya berjalan semasa `cargo build`: lihat
   [Asas Bahasa](asas_bahasa.md).

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0382 — `dbg!` mengambil nilai

```rust,compile_fail,E0382
fn main() {
    let nama = String::from("Aina");
    dbg!(nama);
    println!("{nama}");
}
```

```text
error[E0382]: borrow of moved value: `nama`
 --> src/main.rs:4:16
  |
2 |     let nama = String::from("Aina");
  |         ---- move occurs because `nama` has type `String`, which does not implement the `Copy` trait
3 |     dbg!(nama);
  |     ---------- value moved here
4 |     println!("{nama}");
  |                ^^^^ value borrowed here after move
  |
help: consider borrowing instead of transferring ownership
  |
3 |     dbg!(&nama);
  |          +
```

Menambah `dbg!` merosakkan kod yang tadinya compile. Kali ini cadangannya tepat: `dbg!(&nama)`. Biasakan `&` sentiasa.

## Ralat 2: E0277 — jenis tiada `Debug`

```rust,compile_fail,E0277
struct Titik {
    x: i32,
}

fn main() {
    let t = Titik { x: 5 };
    println!("{}", t.x);
    println!("{t:?}");
}
```

```text
error[E0277]: `Titik` doesn't implement `Debug`
 --> src/main.rs:8:15
  |
8 |     println!("{t:?}");
  |               ^^^^^ `Titik` cannot be formatted using `{:?}` because it doesn't implement `Debug`
  |
  = help: the trait `Debug` is not implemented for `Titik`
help: consider annotating `Titik` with `#[derive(Debug)]`
  |
1 + #[derive(Debug)]
2 | struct Titik {
  |
```

Letakkan `#[derive(Debug)]` pada setiap struct dan enum anda dari awal. Kecualikan jenis yang menyimpan rahsia: lihat
[Configuration Management](config_management.md).

## Ralat 3: E0282 — compiler tidak tahu jenisnya

```rust,compile_fail,E0282
fn main() {
    let senarai = Vec::new();
    println!("{}", senarai.len());
}
```

```text
error[E0282]: type annotations needed for `Vec<_>`
 --> src/main.rs:2:9
  |
2 |     let senarai = Vec::new();
  |         ^^^^^^^   ---------- type must be known at this point
  |
help: consider giving `senarai` an explicit type, where the type for type parameter `T` is specified
  |
2 |     let senarai: Vec<T> = Vec::new();
  |                ++++++++
```

`Vec` berisi apa? Tiada satu pun baris yang memberitahu. Tulis `let senarai: Vec<u32> = Vec::new();`. `T` dalam cadangan itu ialah tempat kosong untuk diisi,
bukan untuk disalin. Sering kali ralat ini bermaksud kod itu **belum siap**: sebaik sahaja anda `push` sesuatu, compiler tahu sendiri.

## Ralat 4: kurungan tidak ditutup

```rust,compile_fail
fn tahap(markah: u32) -> &'static str {
    if markah >= 80 {
        "A"
    } else {
        "B"
}

fn main() {
    println!("{}", tahap(90));
}
```

Mesejnya ada dalam [Brain Teaser #2](#-brain-teaser-2). Compiler menunjuk hujung fail; kesilapannya di tengah. Baca label `might not be properly closed`.

## Ralat 5: ujian gagal, dan kiri kanan tertukar

```text
assertion `left == right` failed
  left: 11000
 right: 12000
```

`left` dan `right` hanyalah susunan dalam `assert_eq!(kiri, kanan)`. Rust tidak tahu yang mana jangkaan. Pilih satu susunan (buku ini: **hasil dahulu**, jangkaan
kedua) dan kekalkan, supaya anda tidak "membetulkan" jangkaan yang sebenarnya betul.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Yang berlaku (diuji) |
|---|---|
| `dbg!` tertinggal dalam `--release` | Masih mencetak ke stderr |
| `println!` dalam ujian yang lulus | Tidak dipapar, kecuali dengan `-- --nocapture` |
| `RUST_LOG` tidak ditetapkan | `env_logger` memaparkan `error!` sahaja |
| Array tetap diindeks dengan nombor di luar julat | `cargo build` menolak: *this operation will panic at runtime* |
| `debug_assert!` gagal dalam `--release` | Tidak diperiksa; program teruskan |
| Kod ralat lama `E0412` | Tidak lagi dikeluarkan; jenis yang tidak dijumpai kini `E0425` |

---

# 🏗️ Makmal: Resit

Program ini compile dan berjalan, tetapi ada **empat** bug, satu bagi setiap alat. Jangan betulkan dengan membaca kod sahaja. Bagi setiap bug, isi baris ini
**sebelum** mengubah apa-apa:

| # | Jangka | Dapat | Alat yang menemuinya | Punca |
|---|---|---|---|---|
| 1 | | | | |

## Kod Permulaan

`cargo new resit`, kemudian ganti `src/main.rs`:

```rust
//! Makmal: Resit — compile, berjalan, dan salah.

const PAGI: &str = "pen,3,250\nbuku,2,1200";
const PETANG: &str = "beg,1,8900\n\npayung,1,1100\n";

#[derive(Debug, PartialEq)]
struct Item {
    nama: String,
    kuantiti: i64,
    harga_sen: i64,
}

fn urai(baris: &str) -> Item {
    let bahagian: Vec<&str> = baris.split(',').collect();
    Item {
        nama: bahagian[0].to_string(),
        kuantiti: bahagian[1].parse().unwrap(),
        harga_sen: bahagian[2].parse().unwrap(),
    }
}

fn baca(teks: &str) -> Vec<Item> {
    let mut items = Vec::new();
    for baris in teks.lines() {
        items.push(urai(baris));
    }
    items
}

fn jumlah(items: &[Item]) -> i64 {
    let jumlah = 0;
    for item in items {
        let jumlah = jumlah + item.kuantiti * item.harga_sen;
    }
    jumlah
}

/// 10% bagi belian RM100.00 ke atas.
fn diskaun(sen: i64) -> i64 {
    let peratus = if sen > 10_000 { 10 } else { 0 };
    sen * (peratus / 100)
}

fn rm(sen: i64) -> String {
    format!("RM{}.{:02}", sen / 100, sen % 100)
}

fn cetak(tajuk: &str, teks: &str) {
    let items = baca(teks);
    println!("== {tajuk} ==");
    for item in &items {
        println!("{} x{}", item.nama, item.kuantiti);
    }
    let j = jumlah(&items);
    println!("jumlah  {}", rm(j));
    println!("diskaun {}", rm(diskaun(j)));
}

fn main() {
    cetak("pagi", PAGI);
    cetak("petang", PETANG);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn jumlah_dua_item() {
        assert_eq!(jumlah(&baca("pen,3,250\nbuku,2,1200")), 3_150);
    }

    #[test]
    fn baris_kosong_dilangkau() {
        assert_eq!(baca("pen,3,250\n\nbuku,2,1200\n").len(), 2);
    }

    #[test]
    fn diskaun_rm200() {
        assert_eq!(diskaun(20_000), 2_000);
    }

    #[test]
    fn tiada_diskaun_rm50() {
        assert_eq!(diskaun(5_000), 0);
    }
}
```

Peraturan kedai: 10% diskaun bagi belian **RM100.00 ke atas**. Baris kosong dalam data dibenarkan. `cargo test` sekarang: 1 lulus, 3 gagal.

## Tugasan

1. **Amaran.** Jalankan `cargo build` dan **baca** outputnya. Bug pertama sudah dinamakan di situ.
2. **Panic.** Jalankan dengan `RUST_BACKTRACE=1`. Rangka `src/` mana yang meletup, dan rangka mana yang patut berubah?
3. **Jawapan salah.** `diskaun_rm200` gagal. Selitkan `dbg!` pada setiap bahagian kiraan sehingga anda nampak nombor yang salah. Kemudian buang `dbg!` itu.
4. **Sempadan.** Tiga ujian tadi kini lulus, tetapi resit petang masih salah. Tulis ujian `diskaun_di_sempadan` untuk RM99.99 dan RM100.00, **lihat ia gagal**,
   kemudian betulkan.

**Output yang dijangka:**

```text
== pagi ==
pen x3
buku x2
jumlah  RM31.50
diskaun RM0.00
== petang ==
beg x1
payung x1
jumlah  RM100.00
diskaun RM10.00
```

<details>
<summary>💡 Petunjuk 1 — panic</summary>

`urai` meletup kerana baris yang diterimanya kosong. Patutkah `urai` menerima baris kosong, atau patutkah pemanggilnya melangkaunya?
</details>

<details>
<summary>💡 Petunjuk 2 — `dbg!`</summary>

`sen * dbg!(peratus / 100)` mencetak `peratus / 100 = 0`. Pembahagian integer membuang baki: 10 / 100 ialah 0.
</details>

<details>
<summary>💡 Petunjuk 3 — sempadan</summary>

"RM100 ke atas" termasuk RM100.00. Uji nilai **pada** sempadan dan satu sen di bawahnya.
</details>

<details>
<summary>✅ Penyelesaian</summary>

| # | Jangka | Dapat | Alat | Punca |
|---|---|---|---|---|
| 1 | RM31.50 | RM0.00 | amaran `unused variable: jumlah` | `let` di dalam gelung mencipta pembolehubah baru |
| 2 | resit petang | panic, baris 17 | backtrace: `urai` ← `baca` | baris kosong dihantar kepada `urai` |
| 3 | 2000 | 0 | ujian + `dbg!` | `peratus / 100` dikira dahulu |
| 4 | RM10.00 | RM0.00 | ujian sempadan | `>` sepatutnya `>=` |

Fungsi yang berubah:

```rust,ignore
fn baca(teks: &str) -> Vec<Item> {
    let mut items = Vec::new();
    for baris in teks.lines() {
        if baris.trim().is_empty() {
            continue;
        }
        items.push(urai(baris));
    }
    items
}

fn jumlah(items: &[Item]) -> i64 {
    let mut jumlah = 0;
    for item in items {
        jumlah += item.kuantiti * item.harga_sen;
    }
    jumlah
}

/// 10% bagi belian RM100.00 ke atas.
fn diskaun(sen: i64) -> i64 {
    let peratus = if sen >= 10_000 { 10 } else { 0 };
    sen * peratus / 100
}
```

Ujian baru, di dalam `mod tests`:

```rust,ignore
    #[test]
    fn diskaun_di_sempadan() {
        assert_eq!(diskaun(9_999), 0);
        assert_eq!(diskaun(10_000), 1_000);
    }
```

`cargo test` → `5 passed`, sifar amaran.

**Kenapa begini:**

- Bug 1 dan 3 memberi output yang sama (`RM0.00`). Tanpa ujian berasingan, membetulkan satu kelihatan seperti tidak membantu.
- Darab dahulu, bahagi kemudian: `sen * peratus / 100`.
- `urai` masih `unwrap()`, jadi `"pen,tiga,250"` masih panic. Itu kerja [Error Handling](error_handling.md).
</details>

## 🏆 Cabaran

1. Rosakkan semula satu bug, serahkan kepada rakan, dan minta mereka mengisi jadual itu.
2. Tambah baris `pen,3,2S0`. Panic mana yang keluar, dan adakah mesejnya cukup untuk mencari baris itu dalam fail 5 000 baris? Tukar `unwrap()` kepada
   `expect("…")` yang lebih membantu.
3. Buat repo contoh dengan enam commit, rosakkan satu di tengah, dan cari ia dengan `git bisect run`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Pilih bug 3 atau 4. Kedua-duanya memberi output yang **sama** (`diskaun RM0.00` pada resit petang), jadi rakan anda tidak boleh meneka daripada output sahaja. Beri mereka kod dan peraturan kedai, bukan nama bug itu.

Kunci jawapan, apabila satu bug sahaja dimasukkan semula ke dalam penyelesaian:

| Bug | Resit petang | Ujian yang merah |
|---|---|---|
| 1 | `jumlah  RM0.00` | `jumlah_dua_item` |
| 2 | panic | `baris_kosong_dilangkau` |
| 3 | `diskaun RM0.00` | `diskaun_rm200`, `diskaun_di_sempadan` |
| 4 | `diskaun RM0.00` | `diskaun_di_sempadan` sahaja |

Semak dua ruang dalam jadual mereka:

- **Jangka** mesti nombor yang dikira dengan tangan (RM10.00), bukan "ada diskaun".
- **Punca** mesti menerangkan kenapa, contohnya "10 / 100 ialah 0 dalam integer". "Tambah kurungan" ialah pembetulan, bukan punca.

</details>

<details><summary>Jawapan 2</summary>

Tambah baris itu pada `PAGI`:

```text
thread 'main' (…) panicked at src/main.rs:18:40:
called `Result::unwrap()` on an `Err` value: ParseIntError { kind: InvalidDigit }
```

Tidak cukup. Nombor 18 ialah baris dalam **kod**, iaitu `harga_sen`. Mesej itu tidak menyebut data langsung. Dengan `expect("harga_sen mesti nombor bulat")`:

```text
harga_sen mesti nombor bulat: ParseIntError { kind: InvalidDigit }
```

Kini medannya jelas, tetapi baris data masih tiada. `expect` hanya menerima teks yang tetap. Untuk menyertakan nilai, guna `unwrap_or_else` dengan `panic!`:

```rust,ignore
fn urai(nombor: usize, baris: &str) -> Item {
    let bahagian: Vec<&str> = baris.split(',').collect();
    let angka = |i: usize, medan: &str| -> i64 {
        let teks = bahagian[i];
        teks.parse().unwrap_or_else(|e| panic!("baris {nombor}: {medan} {teks:?}: {e}"))
    };
    Item {
        nama: bahagian[0].to_string(),
        kuantiti: angka(1, "kuantiti"),
        harga_sen: angka(2, "harga_sen"),
    }
}
```

Dalam `baca`, kira baris **sebelum** baris kosong dilangkau. Jika tidak, nombornya tidak sepadan dengan nombor dalam editor:

```rust,ignore
    for (i, baris) in teks.lines().enumerate() {
        if baris.trim().is_empty() {
            continue;
        }
        items.push(urai(i + 1, baris));
    }
```

```text
baris 3: harga_sen "2S0": invalid digit found in string
```

Program itu masih berhenti pada baris pertama yang rosak. Untuk melaporkan semuanya, `urai` patut memulangkan `Result`: lihat [Error Handling](error_handling.md).

</details>

<details><summary>Jawapan 3</summary>

Dalam Git Bash atau Linux. Commit 4 menukar `>=` kepada `>`:

```bash
cargo new --lib kedai
cd kedai
cat > src/lib.rs <<'TAMAT'
/// 10% bagi belian RM100.00 ke atas.
pub fn diskaun(sen: i64) -> i64 {
    if sen >= 10_000 { sen / 10 } else { 0 }
}
TAMAT
cargo generate-lockfile
git add -A
git commit -qm "versi 1"
for n in 2 3 4 5 6; do
    echo "// versi $n" >> src/lib.rs
    if [ $n = 4 ]; then sed -i 's/>=/>/' src/lib.rs; fi
    git commit -qam "versi $n"
done
```

Ujiannya dalam fail baru yang **tidak** di-commit, supaya ia kekal apabila Git bertukar commit:

**`tests/sempadan.rs`**

```rust,ignore
#[test]
fn rm100_dapat_diskaun() {
    assert_eq!(kedai::diskaun(10_000), 1_000);
}
```

```text
$ git bisect start HEAD HEAD~5
$ git bisect run cargo test -q --test sempadan
Bisecting: 2 revisions left to test after this (roughly 1 step)
[8179cb30…] versi 3
Bisecting: 0 revisions left to test after this (roughly 1 step)
[eb6b13e6…] versi 5
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[aba73256…] versi 4
aba73256… is the first bad commit
    versi 4
$ git bisect reset
```

(Baris daripada `cargo test` dipotong.) Tiga larian untuk enam commit: versi 3 baik, versi 5 rosak, versi 4 rosak. Yang tinggal hanya versi 4.

`git bisect run` hanya membaca kod keluar: 0 bermaksud baik, dan 1 hingga 127 bermaksud rosak, kecuali 125, yang bermaksud "langkau commit ini". Commit yang **tidak compile** juga memberi kod bukan sifar, jadi ia akan dituduh. Jika sejarah anda mengandungi commit sebegitu:

```bash
git bisect run sh -c 'cargo build -q || exit 125; cargo test -q --test sempadan'
```

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** 23 ralat compiler selepas satu perubahan kecil. Langkah pertama?

- A) Undur semuanya  B) Betulkan yang terakhir, kerana ia paling dekat di skrin  C) Betulkan yang **pertama**, compile semula  D) Tambah `.clone()`

<details><summary>Jawapan</summary>

**C.** Ralat kemudian sering kali akibat daripada yang pertama.
</details>

**2. Ramal output.** Apa yang ada dalam `hasil.txt` selepas `cargo run > hasil.txt`?

```rust
fn main() {
    let x = dbg!(2 + 3) * 2;
    println!("{x}");
}
```

<details><summary>Jawapan</summary>

`10` sahaja. `dbg!` menulis ke stderr, jadi `[src/main.rs:2:13] 2 + 3 = 5` muncul di skrin.
</details>

**3. Baca backtrace.** Rangka mana yang dilihat dahulu?

```text
   2: core::option::unwrap_failed
   3: kedai::stok::cari
             at ./src/stok.rs:41
   4: kedai::jual
             at ./src/main.rs:18
```

<details><summary>Jawapan</summary>

Rangka 3 (`src/stok.rs:41`): tempat `unwrap()` itu. Kemudian rangka 4, untuk melihat **apa** yang dicari.
</details>

**4. Cari bug.** Kenapa ujian ini tidak membuktikan apa-apa?

```rust,ignore
// Aduan: diskaun ahli tidak dikira
#[test]
fn diskaun_ahli() {
    assert_eq!(bayaran(1000, false), 1000);
}
```

<details><summary>Jawapan</summary>

Ia menguji **bukan** ahli (`false`), jadi ia lulus walaupun bug masih ada. Ujian bagi aduan mesti **gagal** sebelum pembetulan.
</details>

**5. Terangkan.** Kenapa `unused variable` lebih daripada soal kekemasan?

<details><summary>Jawapan</summary>

Anda mengira sesuatu dan tidak menggunakannya. Selalunya itu bermaksud nilai itu patut digunakan di suatu tempat, dan nilai **lain** digunakan sebagai gantinya.
</details>

**6. Senario.** Server panic seminggu sekali. Log hanya ada `panicked at src/laporan.rs:88`. Dua perubahan apa yang anda buat sekarang, sebelum ia berlaku lagi?

<details><summary>Jawapan</summary>

`RUST_BACKTRACE=1` dalam persekitaran servis, dan `debug = "line-tables-only"` dalam profil release, supaya kali seterusnya anda tahu **siapa** yang memanggil
baris 88. Lihat [Deployment](deployment.md).
</details>

---

# 📌 Intipati

- Bug = jangkaan ≠ kenyataan. Nyatakan kedua-duanya sebelum mengubah kod.
- Ralat pertama dahulu. Cadangan compiler menunjukkan apa yang compile, bukan apa yang betul.
- Amaran ialah bug yang belum meletup. Kekalkan sifar.
- `dbg!(&x)`, dan buang sebelum commit.
- Backtrace: rangka `src/` pertama ialah tempat letupan; punca biasanya satu atau dua rangka di bawahnya.
- Ujian yang gagal dahulu, kemudian pembetulan. Ubah satu perkara setiap kali.
- Tidak tahu di mana? Bahagi dua: data, kod, atau sejarah git.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Tooling](tooling.md) | `check`, `clippy`, `fmt`, editor |
| [Asas Bahasa](asas_bahasa.md) | Bab seterusnya: `let`, `mut`, shadowing, overflow |
| [Unit Testing](unit_testing.md) | Menulis dan menyusun ujian |
| [Error Handling](error_handling.md) | Menukar panic kepada `Result` |
| [Audit Trail & Logging](audit_trail_logging.md) | `tracing` di production |
| [Deployment](deployment.md) | Troubleshooting server |

---

# 📋 Rujukan Pantas — Pilih Alat

| Soalan anda | Alat |
|---|---|
| "Apa maksud ralat ini?" | baca ralat **pertama**; `rustc --explain E0308` |
| "Apa nilai ini sekarang?" | `dbg!(&x)` |
| "Teks ini nampak sama, tetapi tidak" | `println!("{x:?}")` |
| "Kenapa ia panic?" | `RUST_BACKTRACE=1` |
| "Betul semalam, salah hari ini" | `git bisect run` |
| "Input mana yang rosak?" | bahagi dua |
| "Bagaimana saya pastikan ia tidak kembali?" | ujian yang gagal dahulu |
| "Nampak betul, tapi pelik" | `cargo clippy` |
| "Perlu lihat langkah demi langkah" | CodeLLDB, breakpoint |
| "Ia di server, bukan di laptop saya" | `tracing` + backtrace |

---

*Jangan percaya apa yang anda fikir kod itu buat. Tanya ia.* 🦀
