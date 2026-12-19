# 🛠️ Tooling — Setup Editor & Alat Wajib untuk Pemula

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Mula di sini** · ⏱️ ±45 minit (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Head First Rust (Lawatan Pantas)](head-first.md)
>
> 🎯 **Anda akan boleh:**
> - setup VS Code + rust-analyzer
> - guna `cargo check`, `cargo fmt` dan `cargo clippy` setiap hari
> - faham beza edition 2021 dan 2024
>
> ➡️ **Seterusnya:** [Cargo & Projek](cargo.md) · 🔗 **Berkaitan:** [Cargo & Projek](cargo.md), [Debugging & Baca Error Compiler](debugging_guide.md)
<!-- meta:end -->

> Alat yang betul jimat berjam-jam. Bab ini tunjuk setup minimum yang
> semua pembangun Rust guna setiap hari: **rustup, rust-analyzer, cargo fmt, cargo clippy**.
> Baca selepas [Head First](head-first.md) Bab 1 (setup asas).

---

## Peta Pembelajaran

```
Bab 1 → rustup — urus versi Rust
Bab 2 → Editor: VS Code + rust-analyzer
Bab 3 → cargo check, fmt, clippy — trio harian
Bab 4 → Edition (2021 vs 2024) & naik taraf
Bab 5 → Baca error compiler & cari dokumentasi
Bab 6 → Rutin harian yang disyorkan
```

---

# BAB 1: rustup — Urus Versi Rust 🔄

`rustup` dipasang bersama Rust. Ia urus versi compiler (`rustc`), `cargo`, dan komponen lain.

```bash
rustup update                  # naik taraf ke Rust stable terkini (buat setiap beberapa minggu)
rustc --version                # semak versi semasa
rustup component add clippy rustfmt rust-analyzer   # pasang komponen (biasanya sudah ada)
rustup doc --book              # buka "The Rust Book" secara offline!
rustup doc --std               # dokumentasi standard library offline
```

> 📝 Rust keluar versi baru **setiap 6 minggu**. Kod lama tetap compile (Rust jaga keserasian), jadi naik taraf biasanya selamat.

---

# BAB 2: Editor — VS Code + rust-analyzer 🧑‍💻

1. Pasang **VS Code**.
2. Pasang extension **rust-analyzer** (penerbit: *The Rust Programming Language*). Jangan pasang extension lama bernama "Rust" (sudah deprecated).
3. Buka **folder projek** (yang ada `Cargo.toml`), bukan fail tunggal.

Apa yang rust-analyzer beri:

| Ciri | Kenapa berguna untuk pemula |
|---|---|
| **Inlay hints** (jenis kelabu sebelah variable) | Nampak terus `let v = ...` itu jenis apa — sangat membantu faham ownership & iterator |
| Error bergaris merah semasa menaip | Tak perlu tunggu `cargo build` |
| Hover pada fungsi | Papar dokumentasi + tandatangan |
| `Ctrl+.` (Quick Fix) | Auto-import, tambah `mut`, tambah `#[derive]` |
| `F12` (Go to Definition) | Lompat ke kod sumber crate — cara terbaik belajar |
| ▶ Run / Debug atas `fn main` & `#[test]` | Jalankan terus dari editor |

> 💡 Debug dengan breakpoint: pasang juga extension **CodeLLDB** — lihat [Debugging Guide](debugging_guide.md) Tahap 4.

---

# BAB 3: Trio Harian — check, fmt, clippy ✅

## `cargo check` — Semak Tanpa Build Penuh

```bash
cargo check     # 2-10x lebih laju daripada cargo build; hanya semak error
```

Guna `cargo check` semasa menulis kod. Guna `cargo run` / `cargo build` hanya bila mahu jalankan.

## `cargo fmt` — Format Kod Automatik

```bash
cargo fmt              # format semua fail dalam projek
cargo fmt -- --check   # semak sahaja (untuk CI) — gagal kalau belum diformat
```

Tiada perbalahan gaya kod — semua projek Rust guna format yang sama. Dalam VS Code, hidupkan *Format On Save*:

```json
// .vscode/settings.json
{
    "editor.formatOnSave": true,
    "[rust]": { "editor.defaultFormatter": "rust-lang.rust-analyzer" }
}
```

## `cargo clippy` — "Cikgu" yang Semak Gaya & Bug

```bash
cargo clippy                 # cadangan penambahbaikan
cargo clippy --fix           # betulkan automatik yang selamat
cargo clippy -- -D warnings  # jadikan amaran sebagai error (untuk CI)
```

Contoh — kod ini **compile**, tapi clippy beri cadangan:

```rust
fn panjang(s: &String) -> usize {      // clippy: guna &str
    s.len()
}

fn main() {
    let v = vec![1, 2, 3];
    if v.len() == 0 {                  // clippy: guna v.is_empty()
        println!("kosong");
    }
    let s = String::from("hai");
    println!("{}", panjang(&s));
}
```

```text
warning: writing `&String` instead of `&str` involves a new object where a slice will do
 --> src/main.rs:1:15
  |
1 | fn panjang(s: &String) -> usize {
  |               ^^^^^^^ help: change this to: `&str`

warning: length comparison to zero
 --> src/main.rs:7:8
  |
7 |     if v.len() == 0 {
  |        ^^^^^^^^^^^^ help: using `is_empty` is clearer and more explicit: `v.is_empty()`
```

> 💡 **Petua pemula:** Jalankan `cargo clippy` sebelum setiap commit. Setiap amaran ialah pelajaran percuma tentang cara Rust yang idiomatik. Lihat juga [Idiomatic Rust](idiomatic_rust.md).

---

# BAB 4: Edition — 2021 vs 2024 📅

`edition` dalam `Cargo.toml` tentukan **set peraturan bahasa** yang digunakan:

```toml
[package]
name    = "projek-saya"
version = "0.1.0"
edition = "2024"   # projek baru (cargo new) guna 2024 sejak Rust 1.85
```

| Edition | Keluar | Nota |
|---|---|---|
| 2015 | Rust 1.0 | Asal |
| 2018 | 1.31 | `async`/`await` keyword, sistem modul baru |
| 2021 | 1.56 | Closure tangkap medan individu, `TryFrom` dalam prelude |
| **2024** | **1.85** (Feb 2025) | `if let` chain (1.88+), `unsafe extern`, `#[unsafe(no_mangle)]`, `std::env::set_var` jadi `unsafe`, rujukan ke `static mut` ditolak |

Perkara penting:

- Crate dengan edition berbeza **boleh** digunakan bersama — edition hanya kesan kod dalam crate itu sendiri.
- Contoh dalam buku ini ditulis untuk **edition 2024**. Kalau projek anda masih 2021 dan contoh gagal compile, semak sama ada ia guna ciri 2024 (contoh: [if let chain](if_let.md)).

Naik taraf projek lama:

```bash
cargo fix --edition        # betulkan kod supaya serasi dengan edition seterusnya
# kemudian tukar edition = "2024" dalam Cargo.toml
cargo build && cargo test  # pastikan semua lulus
```

---

# BAB 5: Baca Error & Cari Dokumentasi 📖

Compiler Rust ialah guru terbaik anda. Setiap error ada kod `E....`:

```bash
rustc --explain E0382      # penjelasan penuh + contoh untuk error "use of moved value"
```

Tempat cari jawapan:

| Sumber | Untuk |
|---|---|
| `rustup doc --std` atau <https://doc.rust-lang.org/std/> | Semua jenis & method std (`Vec`, `String`, `Option`...) |
| <https://docs.rs/nama-crate> | Dokumentasi mana-mana crate dari crates.io |
| <https://crates.io> | Cari crate & versi terkini |
| `cargo doc --open` | Dokumentasi untuk **semua dependency projek anda**, versi tepat |
| [Rust Playground](https://play.rust-lang.org) | Cuba kod kecil terus dalam browser |

> 💡 `cargo doc --open` paling tepat — ia ikut versi crate dalam `Cargo.lock` anda, bukan versi terkini.

Cara tambah dependency (pilih versi terkini secara automatik):

```bash
cargo add serde --features derive
cargo add tokio --features full
cargo remove nama-crate
```

Panduan lengkap error compiler: [Debugging Guide](debugging_guide.md) Tahap 2.

---

# BAB 6: Rutin Harian yang Disyorkan 🔁

```
Semasa menulis:    rust-analyzer (garis merah) + cargo check
Sebelum run:       cargo run
Sebelum commit:    cargo fmt && cargo clippy && cargo test
Setiap bulan:      rustup update && cargo update
```

Satu baris untuk semua (sesuai sebelum commit):

```bash
cargo fmt && cargo clippy -- -D warnings && cargo test
```

---

## 📋 Rujukan Pantas

```
rustup update                  naik taraf Rust
rustup doc --book              The Rust Book offline
cargo new nama                 projek baru (edition 2024)
cargo check                    semak error (laju)
cargo run                      build + jalan
cargo test                     jalan ujian
cargo fmt                      format kod
cargo clippy                   cadangan & semak bug
cargo add crate                tambah dependency
cargo doc --open               dokumentasi dependency
cargo fix --edition            bantu naik taraf edition
rustc --explain E0382          terang kod error
```

**Seterusnya:** [Glosari](glosari.md) · [Cargo & Projek](cargo.md) · [Debugging Guide](debugging_guide.md)
