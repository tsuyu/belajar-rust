# 🛠️ Tooling — Setup Editor & Alat Wajib untuk Pemula

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Mula di sini** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Head First Rust (Lawatan Pantas)](head-first.md)
>
> 🎯 **Anda akan boleh:**
> - urus versi Rust dengan `rustup`, dan sediakan VS Code + rust-analyzer
> - terangkan apa yang `fmt`, `check`, `clippy` dan `test` tangkap, dan apa yang terlepas
> - nilai cadangan clippy sebelum menerimanya, dan guna `--fix` dengan selamat
> - naikkan projek dari edition 2021 ke 2024
>
> ➡️ **Seterusnya:** [Cargo & Projek](cargo.md) · 🔗 **Berkaitan:** [Cargo & Projek](cargo.md), [Debugging & Baca Error Compiler](debugging_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `rustup`, editor, `cargo check`/`fmt`/`clippy` harian, dan **edition**.
> Dependency, profile, `rustfmt.toml`, `clippy.toml` dan CI → [Cargo](cargo.md); membaca mesej ralat dan mencari bug →
> [Debugging](debugging_guide.md); memasang Rust → [Head First › Setup](head-first.md#setup).
>
> Semua output daripada rustc 1.100.1, edition 2024 (kecuali dinyatakan), Windows. Laluan ditulis dengan `/`, dan laluan projek dipendekkan kepada
> `/projek/…`. **Kecuali Bab 2:** langkah editor diambil daripada dokumentasi rust-analyzer dan tidak dijalankan untuk bab ini.
>
> 🧭 Kod Rust di sini sengaja kecil. Tidak mengapa jika anda belum faham setiap baris; yang penting ialah **apa yang alat itu katakan**.

---

## 🎬 Senario: Kira Detik yang Senyap

Papan tanda kedai sepatutnya mengira 3, 2, 1, kemudian `Buka!`:

```rust
fn main() {
    println!("Kedai dibuka dalam:");
    for i in 3..0 {
        println!("{i}...");
    }
    println!("Buka!");
}
```

`cargo run`: compile tanpa ralat dan tanpa satu amaran pun.

```text
Kedai dibuka dalam:
Buka!
```

Ke mana perginya 3, 2, 1? Compiler tidak berkata apa-apa, kerana kod ini **sah**. Julat `3..0` bermaksud "dari 3, naik, sehingga sebelum 0", dan itu
kosong. Sekarang tanya alat yang lain, `cargo clippy`:

```text
error: this range is empty so it will yield no values
 --> src/main.rs:3:14
  |
3 |     for i in 3..0 {
  |              ^^^^
  |
  = help: for further information visit https://rust-lang.github.io/rust-clippy/rust-1.100.0/index.html#reversed_empty_ranges
  = note: `#[deny(clippy::reversed_empty_ranges)]` on by default
help: consider using the following if you are attempting to iterate over this range in reverse
  |
3 -     for i in 3..0 {
3 +     for i in (0..3).rev() {
  |
```

Baris yang tepat, sebab yang tepat. Tetapi ikut cadangannya bulat-bulat, dan papan tanda itu mencetak:

```text
2...
1...
0...
```

Clippy tahu julat itu kosong. Ia tidak tahu bahawa anda mahu 3, 2, 1. Itu kerja anda:

```rust
fn main() {
    println!("Kedai dibuka dalam:");
    for i in (1..=3).rev() {
        println!("{i}...");
    }
    println!("Buka!");
}
```

**Alat menemui tempatnya. Anda memutuskan maksudnya.** (Lagi tentang ini: [Cadangan Compiler Bukan Perintah](debugging_guide.md#cadangan-compiler-bukan-perintah).)

## 🤔 Fikir Dulu

1. Kod anda compile tanpa amaran. Adakah ia betul?
2. `cargo fmt` tidak mengubah apa-apa dan memberi ralat. Apa yang mungkin salah?
3. Clippy boleh membetulkan kod secara automatik. Kenapa ia enggan jika anda belum commit?
4. Rakan anda guna edition 2021, anda guna 2024. Bolehkah projek anda memakai crate rakan anda?

<details>
<summary>💡 Petunjuk</summary>

1. Belum tentu; senario di atas buktinya.
2. Kod itu tidak boleh dibaca: lihat [Ralat 1](#ralat-1-cargo-fmt-enggan-memformat).
3. Supaya anda boleh mengundur: lihat [Ralat 2](#ralat-2-clippy---fix-enggan-bekerja).
4. Boleh: lihat [Bab 4](#bab-4-edition--2021-vs-2024-).
</details>

## 🗺️ Visual: Empat Penapis

```text
   kod anda
      │
      ▼
 ┌──────────────┐  "adakah gayanya seragam?"        kurungan, jarak, baris
 │  cargo fmt   │  ──────────────────────────►      MENGUBAH fail anda
 └──────┬───────┘
        ▼
 ┌──────────────┐  "adakah ia sah?"                 jenis, ownership, nama
 │ cargo check  │  ──────────────────────────►      ralat merah
 └──────┬───────┘
        ▼
 ┌──────────────┐  "adakah ia munasabah?"           3..0, tukar yang tidak menukar
 │ cargo clippy │  ──────────────────────────►      nasihat, kadang-kadang ralat
 └──────┬───────┘
        ▼
 ┌──────────────┐  "adakah ia BETUL?"               3, 2, 1
 │ cargo test   │  ──────────────────────────►      hanya anda yang tahu jawapannya
 └──────────────┘
```

Setiap penapis menangkap apa yang terlepas daripada penapis di atasnya. Tiada satu pun yang menggantikan yang terakhir.

## 🧾 Analogi: Menghantar Surat

`fmt` ialah **penaip**: ia mengemaskan jarak dan perenggan, tanpa membaca isi. `check` ialah **penyemak tatabahasa**: ayat ini tidak sah. `clippy` ialah **rakan
sekerja berpengalaman**: "ayat ini sah, tetapi saya rasa ini bukan maksud kamu". `test` ialah **penerima**: hanya dia yang boleh mengesahkan surat itu
mencapai tujuannya.

---

## Peta Pembelajaran

```text
Bab 1 → Urus versi Rust
Bab 2 → Editor
Bab 3 → Tiga perintah harian
Bab 4 → Edition dan naik taraf
Bab 5 → Tempat mencari jawapan
Bab 6 → Rutin harian
🧪    → Dari Salah ke Betul: 5 Ralat
🏗️    → Makmal: Tukar Syif
```

---

# BAB 1: rustup — Urus Versi Rust 🔄

`rustup` ialah pengurus versi. Ia yang memasang `rustc` (compiler), `cargo`, `clippy` dan `rustfmt`, dan menyimpan setiap versi berasingan.

```bash
rustup update            # naik ke Rust stable terkini
rustup check             # ada versi baru? (tanpa memasang)
rustup show              # versi apa yang dipasang dan aktif
rustc --version
```

Rust mengeluarkan versi baru **setiap 6 minggu**. Kod yang compile hari ini dijangka terus compile pada versi stable seterusnya, jadi naik taraf biasanya
tidak menyakitkan. "Biasanya" bukan "sentiasa": versi baru kadangkala menambah amaran, dan sesekali sebuah **crate** lama perlu dikemas kini bersama.
Jalankan ujian selepas naik taraf.

## Lebih daripada Satu Versi

Sebuah projek lama memerlukan Rust 1.92, yang lain memakai versi terkini:

```bash
rustup toolchain install 1.92
cargo +1.92 check            # sekali ini sahaja
```

```text
cargo 1.92.0 (344c4567c 2025-10-21)
```

Untuk menetapkannya bagi **semua orang** yang membuka projek itu, letakkan fail ini di sebelah `Cargo.toml`:

**`rust-toolchain.toml`**

```toml
[toolchain]
channel = "1.92"
```

Di dalam folder itu, `rustc --version` memberi 1.92.0. Keluar satu folder, dan ia kembali ke 1.100.1.

## Dokumentasi Tanpa Internet

```bash
rustup doc --std             # dokumentasi standard library
rustup doc --book            # buku rasmi "The Rust Programming Language"
rustup doc --edition-guide   # apa yang berubah bagi setiap edition
rustup doc --clippy          # dokumentasi Clippy
```

---

# BAB 2: Editor — VS Code + rust-analyzer 🧑‍💻

1. Pasang **VS Code**.
2. Pasang extension **rust-analyzer** (ID: `rust-lang.rust-analyzer`). Jika extension lama bernama "Rust" (`rust-lang.rust`) ada, buang; ia tidak lagi
   diselenggara dan boleh bercanggah.
3. Buka **folder** yang mengandungi `Cargo.toml`, bukan satu fail `.rs`.

Extension itu mengurus program pelayannya sendiri dan mungkin meminta kebenaran untuk memuat turunnya. Anda **tidak** perlu menjalankan
`rustup component add rust-analyzer`.

| Ciri | Kenapa berguna |
|---|---|
| **Inlay hints**: jenis dalam teks kelabu | Anda nampak `let v` itu jenis apa tanpa menulisnya |
| Hover | Dokumentasi dan tandatangan |
| `Ctrl+.` (Quick Fix) | Tambah `use`, isi medan yang tertinggal |
| `F12` (Go to Definition) | Lompat ke kod sumber, termasuk kod standard library |
| ▶ **Run** di atas `fn main` dan `#[test]` | Jalankan satu ujian sahaja |

**Garis merah datang dari dua tempat.** rust-analyzer mengesan sebahagian masalah sendiri, tetapi **kebanyakan** ralat dan amaran datang daripada
`cargo check`, yang dijalankannya apabila anda **menyimpan** fail. Jadi:

- Tiada garis merah semasa menaip **tidak** bermaksud tiada ralat. Simpan dahulu.
- Terminal ialah kata putus. Jika editor dan `cargo check` tidak sependapat, percaya `cargo check`.

Tetapan yang disyorkan:

**`.vscode/settings.json`**

```json
{
    "[rust]": {
        "editor.defaultFormatter": "rust-lang.rust-analyzer",
        "editor.formatOnSave": true
    },
    "rust-analyzer.check.command": "clippy"
}
```

Baris terakhir menukar `check` kepada `clippy` setiap kali anda menyimpan. Senario tadi akan bergaris merah sebaik sahaja anda menyimpan.

Debugger dalam VS Code: [Debugging › Tahap 4](debugging_guide.md).

---

# BAB 3: Trio Harian — check, fmt, clippy ✅

## `cargo check` — Semak Tanpa Build Penuh

Menyemak segala yang compiler semak, tetapi tidak menghasilkan program. Berapa lebih cepat? Projek kecil dengan `serde`, `serde_json` dan `regex`, di mesin
penulis (Intel Core i7-14700, Windows 11):

| | `cargo check` | `cargo build` | Nisbah |
|---|---|---|---|
| Kali pertama, dari kosong | 7.5 s | 8.7 s | 1.2× |
| Selepas mengubah satu baris (median 5) | 0.34 s | 1.31 s | 3.9× |

Kali pertama hampir sama, kerana kedua-duanya perlu memproses semua dependency. Faedahnya datang **setiap kali selepas itu**, iaitu ratusan kali sehari.
Angka anda akan berbeza.

Guna `check` semasa menulis; `cargo run` bila anda mahu melihat hasilnya.

## `cargo fmt` — Format Kod Automatik

Sebelum:

```rust,noplayground
fn main(){let x=5;let nama="Siti";
if x>3{println!("{} {}",nama,x);}}
```

Selepas `cargo fmt`:

```rust
fn main() {
    let x = 5;
    let nama = "Siti";
    if x > 3 {
        println!("{} {}", nama, x);
    }
}
```

`fmt` mengubah **rupa** sahaja, tidak pernah maksudnya. Hampir semua projek Rust memakai tetapan lalai, jadi kod orang lain terus kelihatan biasa.
`cargo fmt --check` tidak mengubah fail; ia gagal jika ada yang belum diformat. Itu untuk CI.

## `cargo clippy` — "Cikgu" yang Semak Gaya & Bug

Clippy ialah compiler yang sama dengan ratusan semakan tambahan (*lint*). Ia berjalan di atas `check`, jadi anda tidak perlu menjalankan kedua-duanya.

```rust
fn panjang(s: &String) -> usize {
    s.len()
}

fn main() {
    let v = vec![1, 2, 3];
    if v.len() == 0 {
        println!("kosong");
    }
    let s = String::from("hai");
    println!("{}", panjang(&s));
}
```

Tiga amaran (dipendekkan):

```text
warning: writing `&String` instead of `&str` involves a new object where a slice will do
 --> src/main.rs:1:15

warning: length comparison to zero
 --> src/main.rs:7:8
  |
7 |     if v.len() == 0 {
  |        ^^^^^^^^^^^^ help: using `is_empty` is clearer and more explicit: `v.is_empty()`

warning: useless use of `vec!`
 --> src/main.rs:6:13
  |
6 |     let v = vec![1, 2, 3];
  |             ^^^^^^^^^^^^^ help: you can use an array directly: `[1, 2, 3]`
```

**Dua tahap:**

| Tahap | Contoh | Kesan |
|---|---|---|
| `warn` | `len_zero`, `useless_vec` | nasihat; `cargo clippy` tetap berjaya |
| `deny` | `reversed_empty_ranges` dalam senario | hampir pasti bug; `cargo clippy` **gagal** |

`cargo clippy -- -D warnings` menaikkan semua amaran kepada ralat. Guna itu dalam CI.

Setiap mesej ada pautan `#nama_lint` yang menerangkan **kenapa**. Baca satu sehari; itu kursus Rust percuma. Lihat juga [Idiomatic Rust](idiomatic_rust.md).

## `clippy --fix` — Betulkan Automatik

```bash
cargo clippy --fix
```

Ia mengubah **hanya** yang ia yakin selamat. Tiga perkara yang mengejutkan:

- Ia enggan jika ada perubahan yang belum di-commit ([Ralat 2](#ralat-2-clippy---fix-enggan-bekerja)).
- Ia **tidak** membetulkan semuanya, dan masih berakhir dengan `Finished`, walaupun masih ada lint `deny`. Sentiasa jalankan `cargo clippy` **sekali lagi**.
- Satu pembetulan boleh mendedahkan masalah lain. Anda akan melihatnya dalam [makmal](#-makmal-tukar-syif).

## Bila Clippy Salah

Kadangkala anda memang mahu kod itu begitu. Senyapkan **satu** lint, di **satu** tempat, dengan sebab:

```rust
#[expect(clippy::len_zero, reason = "sepadan dengan spesifikasi: panjang == 0")]
fn kosong(v: &[i32]) -> bool {
    v.len() == 0
}

fn main() {
    println!("{}", kosong(&[]));
}
```

`#[expect]` lebih baik daripada `#[allow]`: apabila kod itu dibetulkan kelak, clippy memberitahu bahawa pengecualian itu tidak diperlukan lagi
(`this lint expectation is unfulfilled`).

## 🧠 Brain Teaser #1

`cargo clippy` bersih. `cargo test` bersih, tetapi anda tiada satu ujian pun. Berapa banyak yang anda tahu tentang program anda?

<details>
<summary>👀 Jawapan</summary>

Bahawa ia sah, dan tidak mengandungi pola yang Clippy kenali. Anda **tidak** tahu sama ada ia betul. `for i in (0..3).rev()` juga lulus Clippy dengan bersih, dan
ia mencetak nombor yang salah. Menulis ujian: [Unit Testing](unit_testing.md).
</details>

---

# BAB 4: Edition — 2021 vs 2024 📅

`edition` dalam `Cargo.toml` memilih **set peraturan bahasa**. Ia bukan versi compiler: Rust 1.100 boleh membina projek edition 2015.

```toml
[package]
name = "projek-saya"
version = "0.1.0"
edition = "2024"
```

Kenapa ia wujud? Kadangkala bahasa memerlukan perubahan yang akan memecahkan kod lama, contohnya kata kunci baru. Perubahan itu diletakkan di sebalik edition, dan
setiap projek memilih bila ia mahu berpindah.

| Edition | Sejak | Antara perubahannya |
|---|---|---|
| 2015 | 1.0 | asal |
| 2018 | 1.31 | sistem module baru; `async` dan `await` menjadi kata kunci |
| 2021 | 1.56 | closure menangkap medan berasingan; `TryFrom` dan `TryInto` dalam prelude |
| **2024** | **1.85** | rantai `if let … && …` (perlu Rust **1.88+** juga); `gen` menjadi kata kunci; `std::env::set_var` memerlukan `unsafe`; `extern` memerlukan `unsafe` |

- **Crate dengan edition berlainan boleh bercampur.** Edition hanya mengubah cara kod crate **itu** dibaca.
- `cargo new` memilih edition terbaru. Buku ini memakai 2024.
- Contoh dari internet gagal dengan `let chains are only allowed in Rust 2024 or later`? Semak `edition` anda ([Ralat 4](#ralat-4-rantai-if-let-dalam-edition-2021)).

## Naik Taraf Edition

Urutan ini penting:

```bash
cargo fix --edition
```

Kemudian ubah `edition = "2024"` dalam `Cargo.toml` **sendiri**, dan:

```bash
cargo test
cargo fmt
```

`cargo fix --edition` menulis semula kod supaya sah dalam **kedua-dua** edition. Contohnya, dalam projek 2021:

```rust,ignore
fn main() {
    let gen = 3;
    std::env::set_var("KEDAI", "buka");
    println!("{gen} {}", std::env::var("KEDAI").unwrap());
}
```

menjadi:

```rust,ignore
fn main() {
    let r#gen = 3;
    // FIXME: Audit that the environment access only happens in single-threaded code.
    unsafe { std::env::set_var("KEDAI", "buka") };
    println!("{gen} {}", std::env::var("KEDAI").unwrap());
}
```

Baca `FIXME` itu. Alat menjadikan kod **sah**; ia menyerahkan soalan **selamat atau tidak** kepada anda. (Jawapannya: [Configuration Management](config_management.md).)

---

# BAB 5: Baca Error & Cari Dokumentasi 📖

| Soalan | Tempat |
|---|---|
| "Apa maksud E0382?" | `rustc --explain E0382` |
| "Method apa yang ada pada `Vec`?" | `rustup doc --std`, atau <https://doc.rust-lang.org/std/> |
| "Bagaimana crate ini digunakan?" | `cargo doc --open`: tepat bagi versi dalam projek **anda** |
| "Crate itu, sebelum saya memasangnya?" | <https://docs.rs> dan <https://crates.io> |
| "Bolehkah saya cuba lima baris ini?" | <https://play.rust-lang.org> |
| "Apa maksud perkataan ini?" | [Glosari](glosari.md) |

Cara membaca mesej compiler, langkah demi langkah: [Debugging › Tahap 2](debugging_guide.md#tahap-2-baca-mesej-error-compiler-). Menambah crate:
[Cargo › Bahagian 4](cargo.md#bahagian-4-dependencies--urus-crates-).

---

# BAB 6: Rutin Harian yang Disyorkan 🔁

| Bila | Perintah |
|---|---|
| Setiap kali menyimpan | editor melakukannya, atau `cargo check` |
| Sebelum commit | `cargo fmt`, `cargo clippy`, `cargo test` |
| Sekali-sekala | `rustup update`, kemudian `cargo test` |

Dalam bash, zsh dan PowerShell 7, satu baris sudah cukup; `&&` berhenti pada kegagalan pertama:

```bash
cargo fmt && cargo clippy -- -D warnings && cargo test
```

Windows PowerShell 5.1 (yang datang bersama Windows) menolak `&&`: `The token '&&' is not a valid statement separator in this version.` Jalankan tiga perintah itu satu
demi satu, atau pasang PowerShell 7.

---

# 🔬 Di Bawah Tabir

1. **`cargo` dan `rustc` yang anda taip ialah pembalut.** `cargo`, `rustc` dan alat Rust lain dalam `~/.cargo/bin` ialah penunjuk jalan
   milik `rustup` (program daripada `cargo install` juga tinggal di folder itu). Penunjuk jalan itu melihat `+1.92`, kemudian
   `rust-toolchain.toml`, kemudian lalai anda, dan menjalankan `rustc` yang sebenar dalam `~/.rustup/toolchains/…`. `rustup which rustc` menunjukkannya.
2. **`cargo fmt` memanggil `rustfmt`; `cargo clippy` memanggil `clippy-driver`.** Mana-mana program bernama `cargo-xyz` dalam `PATH` boleh dipanggil dengan `cargo xyz`.
3. **`clippy-driver` ialah `rustc` dengan lint tambahan.** Sebab itu mesejnya serupa, dan sebab itu setiap versi Rust membawa versi Clippy yang sepadan. Naik taraf Rust
   boleh membawa amaran baru untuk kod yang tidak berubah.
4. **`rustc` biasa mengabaikan `clippy::…`.** `#[expect(clippy::len_zero)]` tidak mengganggu `cargo check` atau `cargo build`.
5. **rust-analyzer ialah program berasingan** yang bercakap dengan editor melalui *Language Server Protocol*. Editor lain (Neovim, Helix, Zed) boleh menggunakan
   program yang sama.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: `cargo fmt` enggan memformat

```rust,ignore
fn main() { let x = ; }
```

```text
error: expected expression, found `;`
 --> /projek/fmtx/src/main.rs:1:21
  |
1 | fn main() { let x = ; }
  |                     ^ expected expression
```

**Kenapa:** `rustfmt` perlu membaca struktur kod sebelum menyusunnya. Fail tidak diubah. **Betulkan** ralat sintaks dahulu, kemudian format. Jika *format on save*
tiba-tiba "tidak berfungsi", inilah sebab yang paling biasa.

## Ralat 2: `clippy --fix` enggan bekerja

```text
error: the working directory of this package has uncommitted changes, and `cargo fix` can potentially perform destructive changes; if you'd like to suppress this error pass `--allow-dirty`, or commit the changes to these files:

  * src/ (dirty)
```

**Kenapa:** jika pembetulan automatik merosakkan sesuatu, Git ialah jalan pulang anda. **Betulkan:** commit dahulu, jalankan `--fix`, kemudian baca `git diff`. Bagi projek
tanpa Git, mesejnya `no VCS found for this package`; `--allow-no-vcs` melangkauinya.

## Ralat 3: nama yang menjadi kata kunci

Kod edition 2021 disalin ke projek edition 2024:

```rust,compile_fail
fn main() {
    let gen = 3;
    println!("{gen}");
}
```

```text
error: expected identifier, found reserved keyword `gen`
 --> src/main.rs:2:9
  |
2 |     let gen = 3;
  |         ^^^ expected identifier, found reserved keyword
  |
help: escape `gen` to use it as an identifier
  |
2 |     let r#gen = 3;
  |         ++
```

(Compiler juga memberi ralat kedua, E0425, pada baris `println!`; ia hilang dengan pembetulan yang sama.) **Betulkan:** beri nama yang lebih jelas (`generasi`). `r#gen` berguna apabila nama itu datang daripada kod orang lain.

## Ralat 4: rantai `if let` dalam edition 2021

```rust,ignore
fn main() {
    let a = Some(3);
    if let Some(x) = a && x > 2 {
        println!("{x}");
    }
}
```

```text
error: let chains are only allowed in Rust 2024 or later
 --> src/main.rs:3:8
  |
3 |     if let Some(x) = a && x > 2 {
  |        ^^^^^^^^^^^^^^^
```

**Kenapa:** kod ini betul; `edition` projek anda yang lama. **Betulkan:** [naik taraf edition](#naik-taraf-edition) (dan pastikan Rust 1.88 atau lebih baru), atau
guna dua `if` bersarang. Lagi:
[if let](if_let.md).

## Ralat 5: CI merah, laptop hijau

Di laptop, `cargo clippy` memberi satu amaran dan berjaya. Dalam CI, `cargo clippy -- -D warnings`:

```text
  = note: `-D clippy::useless-vec` implied by `-D warnings`
  = help: to override `-D warnings` add `#[allow(clippy::useless_vec)]`
```

**Kenapa:** arahan yang berlainan. **Betulkan:** jalankan arahan CI yang sama sebelum push, dan betulkan amaran itu; jangan terus menambah `#[allow]`. Jika kedua-dua arahan
sudah sama, bandingkan `rustc --version`: Clippy yang lebih baru ada lint yang lebih banyak.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`Blocking waiting for file lock on build directory` muncul? | Bukan ralat. Cargo lain sedang bekerja dalam projek yang sama, selalunya rust-analyzer. Tunggu. |
| …`link.exe not found` (Windows)? | Visual Studio Build Tools belum dipasang: [Head First › Setup](head-first.md#setup). |
| …terminal kata `cargo` tidak dijumpai selepas memasang? | `PATH` belum dimuat semula. Tutup dan buka terminal, termasuk VS Code. |
| …saya buka satu fail `.rs` sahaja dalam VS Code? | rust-analyzer tidak menemui `Cargo.toml`, jadi banyak ciri mati. Buka foldernya. |
| …saya ubah `edition` tanpa `cargo fix --edition`? | Kod kecil sering terus berjaya. Jika tidak, ralatnya seperti Ralat 3. |
| …saya jalankan `cargo clippy`, kemudian `cargo check`? | Hanya mengulang kerja. Clippy sudah melaporkan semua yang `check` laporkan. |

---

# 🏗️ Makmal: Tukar Syif

Program ini mencetak syif barista, selepas Aina dan Badrul **bertukar**. Ia ditulis dalam edition 2021, dengan tergesa-gesa. Setiap alat dalam bab ini akan
menemui satu perkara yang berbeza. Jangan betulkan apa-apa sebelum alat itu menyebutnya.

## Langkah 1 — Projek

```bash
cargo new syif --edition 2021
cd syif
```

Ganti `src/main.rs`:

**`src/main.rs`**

```rust,ignore
fn main(){
let mut pagi = "Aina"; let mut petang = "Badrul";
  let gen = 3; // generasi mesin kopi

    // Tukar syif
    pagi = petang;
        petang = pagi;
    println!("Pagi: {pagi}, petang: {petang}");

    let menu = vec!["kopi", "teh"];
    if menu.len() == 0 { println!("Menu kosong"); }
    println!("Mesin generasi {gen}, {} minuman", menuu.len());
}
```

## Langkah 2 — `check`: adakah ia sah?

```bash
cargo check
```

```text
error[E0425]: cannot find value `menuu` in this scope
  --> src/main.rs:12:50
help: a local variable with a similar name exists
```

Betulkan ejaan itu (`menu`), dan **hanya** itu. Kemudian format:

```bash
cargo fmt
```

<details>
<summary>📄 Rupa fail selepas langkah ini</summary>

**`src/main.rs`**

```rust,ignore
fn main() {
    let mut pagi = "Aina";
    let mut petang = "Badrul";
    let gen = 3; // generasi mesin kopi

    // Tukar syif
    pagi = petang;
    petang = pagi;
    println!("Pagi: {pagi}, petang: {petang}");

    let menu = vec!["kopi", "teh"];
    if menu.len() == 0 {
        println!("Menu kosong");
    }
    println!("Mesin generasi {gen}, {} minuman", menu.len());
}
```
</details>

## Langkah 3 — Jalankan

```bash
cargo run
```

```text
Pagi: Badrul, petang: Badrul
Mesin generasi 3, 2 minuman
```

Aina hilang. Compiler memberi satu petunjuk kabur: ``value assigned to `pagi` is never read``. Sebelum meneruskan, cuba terangkan kenapa kedua-duanya Badrul.

## Langkah 4 — `clippy`: adakah ia munasabah?

```bash
cargo clippy
```

```text
error: this looks like you are trying to swap `pagi` and `petang`
 --> src/main.rs:7:5
7 | /     pagi = petang;
8 | |     petang = pagi;
  | |_________________^ help: try: `std::mem::swap(&mut pagi, &mut petang)`
```

Clippy menyebut **niat** anda. Ia juga memberi amaran `length comparison to zero` dan ``useless use of `vec!` ``.

## Langkah 5 — `--fix`, dengan jalan pulang

`cargo clippy --fix` sekarang akan enggan (Ralat 2). Commit dahulu:

```bash
git add -A
git commit -m "Sebelum clippy fix"
cargo clippy --fix
git diff
```

(Git belum disediakan? Guna `cargo clippy --fix --allow-dirty`, dan simpan salinan fail itu.)

```text
-    let menu = vec!["kopi", "teh"];
-    if menu.len() == 0 {
+    let menu = ["kopi", "teh"];
+    if menu.is_empty() {
```

Ia berakhir dengan `Finished`. Selesai? Jalankan sekali lagi:

```bash
cargo clippy
```

```text
error: this looks like you are trying to swap `pagi` and `petang`
warning: this expression always evaluates to false
```

Bug tukar syif masih ada, dan satu amaran **baru** muncul.

## Langkah 6 — Giliran Anda

**Tugasan:** betulkan yang tinggal. Sasaran: `cargo clippy -- -D warnings` berjaya, dan syif benar-benar bertukar.

<details>
<summary>💡 Petunjuk 1 — tukar</summary>

Selepas `pagi = petang;`, nilai asal `pagi` sudah hilang. Clippy sudah menulis pembetulannya untuk anda. Kali ini, adakah cadangannya sepadan dengan niat anda?
</details>

<details>
<summary>💡 Petunjuk 2 — "always evaluates to false"</summary>

Array `["kopi", "teh"]` sentiasa ada dua item. Jika sesuatu semakan tidak mungkin benar, adakah ia patut wujud?
</details>

<details>
<summary>✅ Penyelesaian</summary>

**`src/main.rs`**

```rust,ignore
fn main() {
    let mut pagi = "Aina";
    let mut petang = "Badrul";
    let gen = 3; // generasi mesin kopi

    // Tukar syif
    std::mem::swap(&mut pagi, &mut petang);
    println!("Pagi: {pagi}, petang: {petang}");

    let menu = ["kopi", "teh"];
    println!("Mesin generasi {gen}, {} minuman", menu.len());
}
```

**Kenapa begini:**

- `swap` menukar kedua-dua nilai serentak, jadi tiada yang hilang. `&mut` bermaksud "pinjam untuk diubah"; lihat [Ownership](ownership.md).
- Semakan `is_empty` dibuang, bukan disenyapkan. Jika menu kelak dibaca daripada fail, ia menjadi `Vec` dan semakan itu berguna semula.
</details>

```bash
cargo clippy -- -D warnings
cargo run
```

```text
Pagi: Badrul, petang: Aina
Mesin generasi 3, 2 minuman
```

## Langkah 7 — Naik ke Edition 2024

```bash
git commit -am "Betulkan tukar syif"
cargo fix --edition
git diff
```

```text
-    let gen = 3; // generasi mesin kopi
+    let r#gen = 3; // generasi mesin kopi
```

(Tanpa Git: `cargo fix --edition --allow-dirty`.)

**Tugasan:** tukar `edition` kepada `"2024"`, dan gantikan `r#gen` dengan nama yang lebih jelas.

<details>
<summary>✅ Penyelesaian</summary>

**`Cargo.toml`**

```toml
[package]
name = "syif"
version = "0.1.0"
edition = "2024"

[dependencies]
```

**`src/main.rs`**

```rust
fn main() {
    let mut pagi = "Aina";
    let mut petang = "Badrul";
    let generasi = 3; // mesin kopi

    // Tukar syif
    std::mem::swap(&mut pagi, &mut petang);
    println!("Pagi: {pagi}, petang: {petang}");

    let menu = ["kopi", "teh"];
    println!("Mesin generasi {generasi}, {} minuman", menu.len());
}
```
</details>

```bash
cargo fmt --check
cargo clippy -- -D warnings
cargo run
```

```text
Pagi: Badrul, petang: Aina
Mesin generasi 3, 2 minuman
```

**Siapa menemui apa?**

| Masalah | Alat |
|---|---|
| `menuu` | `check` |
| susunan bersepah | `fmt` |
| syif tidak bertukar | mata anda, kemudian `clippy` |
| `vec!` dan `len() == 0` | `clippy --fix` |
| semakan yang mustahil | `clippy`, selepas `--fix` |
| `gen` | `cargo fix --edition` |

## 🏆 Cabaran

1. Tukar menggunakan tuple: `(pagi, petang) = (petang, pagi);`. Adakah clippy berpuas hati? Yang mana lebih mudah dibaca?
2. Tulis satu ujian yang akan menangkap bug syif itu **tanpa** Clippy. Mulakan dengan memindahkan pertukaran ke dalam sebuah fungsi.
3. Tetapkan `"rust-analyzer.check.command": "clippy"`, tampal kod senario, simpan, dan lihat garis merahnya.
4. Jalankan `cargo clippy` pada projek lama anda. Pilih satu lint, baca pautannya, dan terangkan sebabnya dengan ayat anda sendiri.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
    // Tukar syif
    (pagi, petang) = (petang, pagi);
```

Ya. `cargo clippy -- -D warnings` lulus, dan outputnya sama: `Pagi: Badrul, petang: Aina`. Bahagian kanan dibaca **habis** dahulu, kemudian barulah kedua-dua pemboleh ubah diisi. Tiada nilai yang hilang di tengah jalan.

Bagi dua teks seperti ini, tuple lebih mudah dibaca: ia tidak memerlukan `&mut`, dan mata nampak terus apa yang bertukar. Guna `std::mem::swap` apabila anda hanya memegang `&mut` kepada nilai itu. Nilai yang bukan `Copy`, seperti `String`, tidak boleh dipindahkan keluar melalui `&mut`.

</details>

<details><summary>Jawapan 2</summary>

```rust
type Nama = &'static str; // teks yang ditulis terus dalam kod

fn tukar_syif(pagi: Nama, petang: Nama) -> (Nama, Nama) {
    (petang, pagi)
}

fn main() {
    let (pagi, petang) = tukar_syif("Aina", "Badrul");
    println!("Pagi: {pagi}, petang: {petang}");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn kedua_dua_nama_bertukar() {
        assert_eq!(tukar_syif("Aina", "Badrul"), ("Badrul", "Aina"));
    }
}
```

Sekarang letakkan semula bug asal di dalam fungsi itu (`mut pagi`, `mut petang`, kemudian `pagi = petang; petang = pagi; (pagi, petang)`). `cargo test`:

```text
assertion `left == right` failed
  left: ("Badrul", "Badrul")
 right: ("Badrul", "Aina")
```

Dua nama yang **berbeza** dan pemeriksaan pada **kedua-dua** hasil ialah kuncinya. Ujian yang hanya memeriksa `pagi` akan lulus: `pagi` memang betul walaupun ada bug.

Jika anda menukar `Nama` kepada `String`, compiler menangkap bug itu tanpa ujian: `use of moved value` (E0382). `&str` ialah `Copy`, jadi menggunakannya dua kali memang sah.

Dalam `main`, kiraan dan `println!` bercampur, jadi ujian tiada apa-apa untuk dibandingkan. Itulah sebab langkah pertama ialah fungsi yang **memulangkan** nilai.

</details>

<details><summary>Jawapan 3</summary>

Letakkan tetapan itu dalam `.vscode/settings.json`, seperti dalam [Bab 2](#bab-2-editor--vs-code--rust-analyzer-), kemudian **simpan** fail `.rs` itu. Garis merah muncul di bawah `3..0`:

```text
this range is empty so it will yield no values
```

Mesej itu datang daripada Clippy. (Kami mengesahkannya dengan `cargo clippy` dalam terminal, bukan dalam editor.) `cargo check` pada kod yang sama tidak berkata apa-apa, jadi tanpa tetapan ini editor anda akan senyap.

Jika tiada apa-apa muncul:

- Fail itu belum disimpan. Clippy berjalan semasa menyimpan, bukan semasa menaip.
- Folder yang dibuka bukan folder yang mengandungi `Cargo.toml`.
- Jalankan `cargo clippy` dalam terminal. Jika ralat itu ada di situ tetapi tiada dalam editor, masalahnya ialah tetapan editor, bukan kod.

</details>

<details><summary>Jawapan 4</summary>

Jawapannya bergantung pada projek anda. Mulakan dengan lint yang paling kerap (Git Bash, Linux atau macOS):

```bash
cargo clippy 2>&1 | grep -o 'index.html#[a-z_]*' | sort | uniq -c | sort -rn
```

Penerangan anda cukup baik jika ia menjawab tiga soalan **tanpa** menyalin teks Clippy:

1. Apa yang boleh **rosak**, atau apa yang sukar dibaca, jika kod itu dibiarkan?
2. Kenapa cadangan itu mengelakkannya?
3. Bilakah kod asal sebenarnya betul?

Contohnya, untuk gelung ini:

```rust,ignore
    for i in 0..harga.len() {
        println!("{}", harga[i]);
    }
```

```text
warning: the loop variable `i` is only used to index `harga`
help: consider using an iterator
```

"`i` tidak bermakna apa-apa di sini; saya cuma mahu setiap harga. Dengan nombor, saya boleh tersilap julat (`1..`, `..=`) dan program panic. `for h in &harga` tidak boleh tersilap julat. Nombor itu wajar jika saya juga memerlukan kedudukannya, dan untuk itu ada `.iter().enumerate()`."

Jika anda tidak dapat menjawab soalan 1, jangan ubah kod itu lagi. Baca contoh dalam pautan lint itu dahulu.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Alat mana yang **mengubah** fail anda tanpa bendera tambahan?

- A) `cargo check`  B) `cargo fmt`  C) `cargo clippy`  D) `cargo test`

<details><summary>Jawapan</summary>

**B.** Clippy hanya mengubah fail dengan `--fix`.
</details>

**2. Ramal output.**

```rust
fn main() {
    for i in (0..3).rev() {
        print!("{i} ");
    }
    println!();
}
```

<details><summary>Jawapan</summary>

`2 1 0`. `0..3` ialah 0, 1, 2; `.rev()` membalikkannya. Untuk 3 2 1, tulis `(1..=3).rev()`.
</details>

**3. Cari bug.** Skrip pra-commit ini membiarkan bug `deny` terlepas. Kenapa?

```bash
cargo clippy --fix --allow-dirty
git commit -am "Kemas"
```

<details><summary>Jawapan</summary>

`--fix` berakhir dengan jaya walaupun masih ada lint yang tidak dibetulkannya. Tambah `cargo clippy -- -D warnings` selepasnya, dan berhenti jika ia gagal. Skrip itu juga
meng-commit pembetulan automatik yang tidak dibaca sesiapa.
</details>

**4. Terangkan.** Kenapa menukar edition tidak memaksa semua crate yang anda guna untuk turut bertukar?

<details><summary>Jawapan</summary>

Edition mengubah cara kod sumber **satu crate** dibaca. Selepas dibaca, crate daripada edition berlainan boleh digunakan bersama. Setiap crate berpindah bila ia bersedia.
</details>

**5. Betulkan.** Rakan anda bosan dengan amaran dan menulis `#![allow(clippy::all)]` di baris pertama `main.rs`.

<details><summary>Jawapan</summary>

Itu juga menyenyapkan `reversed_empty_ranges` dan `almost_swapped`, iaitu bug sebenar. Senyapkan satu lint di satu tempat: `#[expect(clippy::nama, reason = "…")]`.
</details>

**6. Senario.** VS Code tidak menunjukkan garis merah, tetapi `cargo run` gagal dengan E0382. Dua perkara apa yang anda semak?

<details><summary>Jawapan</summary>

Pertama, sudahkah fail itu **disimpan**? Kebanyakan ralat datang daripada `cargo check` semasa menyimpan. Kedua, adakah VS Code membuka **folder** yang ada `Cargo.toml`?
Sementara itu, percaya terminal.
</details>

---

# 📌 Intipati

- `fmt` = rupa, `check` = sah, `clippy` = munasabah, `test` = betul. Empat soalan berlainan.
- Kod yang compile tanpa amaran masih boleh salah: `3..0`.
- Baca cadangan sebelum menerimanya. `(0..3).rev()` ialah 2, 1, 0.
- Commit sebelum `--fix`, baca `git diff`, kemudian jalankan clippy sekali lagi.
- Kebanyakan garis merah dalam editor muncul selepas anda **menyimpan**.
- Edition ialah pilihan setiap crate. `cargo fix --edition` dahulu, tukar `Cargo.toml` kemudian.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Cargo & Projek](cargo.md) | Bab seterusnya: dependency, profile, workspace, CI |
| [Debugging & Baca Error](debugging_guide.md) | Membaca mesej compiler, `dbg!`, backtrace |
| [Unit Testing](unit_testing.md) | Penapis keempat |
| [Idiomatic Rust](idiomatic_rust.md) | Kenapa Clippy menyukai bentuk tertentu |
| [if let](if_let.md) | Rantai `if let` dalam edition 2024 |
| [Glosari](glosari.md) | Istilah |

---

# 📋 Rujukan Pantas

```text
VERSI
  rustup update                     naik ke stable terkini
  rustup show                       versi yang dipasang dan aktif
  cargo +1.92 check                 guna versi lain, sekali sahaja
  rustup doc --std                  dokumentasi tanpa internet

HARIAN
  cargo check                       sah?
  cargo fmt                         kemas
  cargo clippy                      munasabah?
  cargo test                        betul?

SEBELUM COMMIT / CI
  cargo fmt --check                 gagal jika belum diformat
  cargo clippy -- -D warnings       amaran menjadi ralat

PEMBETULAN AUTOMATIK (commit dahulu)
  cargo clippy --fix                kemudian: git diff, cargo clippy
  cargo fix --edition               kemudian: tukar edition dalam Cargo.toml

RALAT
  rustc --explain E0382             penjelasan penuh
```

---

*Compiler menyemak kod anda. Clippy menyemak niat anda. Anda menyemak kedua-duanya.* 🦀
