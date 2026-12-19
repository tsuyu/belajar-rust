# belajar-rust

Panduan pembelajaran Rust dalam Bahasa Melayu, ditulis dari perspektif programmer (terutamanya yang datang dari PHP). Ada contoh mudah, penjelasan konsep penting seperti ownership dan borrowing, Brain Teaser, serta latihan praktikal untuk faham cara Rust berfikir.

## Sebelum Mula

- **Pasang Rust:** ikut [Head First Rust — Bab 1](head-first.md) (Linux, macOS & Windows).
- **Editor:** VS Code + extension **rust-analyzer** — lihat [Tooling](tooling.md).
- **Versi:** contoh asas ditulis untuk **Rust 1.85+ dengan `edition = "2024"`**. Bab web ditulis untuk axum 0.8, askama 0.16, sqlx 0.9, redis 1.x dan rand 0.10. Crate ini perlukan Rust yang lebih baru (sqlx 0.9 perlukan **Rust 1.94+**), jadi jalankan `rustup update` dahulu. Bab berkaitan ada nota bila API versi lama berbeza.
- **Istilah asing?** Rujuk [Glosari](glosari.md).

## Cara Guna Buku Ini

Setiap bab dibuka dengan **kad maklumat**: tahap, anggaran masa, prasyarat, apa yang anda
akan boleh buat, dan bab seterusnya. Dalam bab, anda akan jumpa:

- 🧠 **Brain Teaser**: berhenti dan fikir dulu sebelum buka jawapan (klik untuk buka).
- 🏗️ **Mini Project**: makmal yang gabungkan konsep bab itu. Semua projek dikumpul dalam [Projek & Makmal](projects.md).
- 🏆 **Cabaran Akhir**: masalah yang perlukan konsep dari beberapa bab.

Satu konsep diterangkan penuh di **satu bab sahaja**. Bab lain memaut ke situ. Tak pasti
konsep sesuatu ada di mana? Lihat [Indeks Topik](topic-index.md).

> 💡 **Tentang kod contoh:** setiap blok lengkap (ada `fn main`) disemak compile dengan
> edition 2024 dan versi crate yang ditunjuk dalam bab. Butang ▶ (Rust Playground) hanya
> berfungsi untuk contoh yang guna `std` dan crate popular. Contoh web, pangkalan data dan
> Redis perlukan projek tempatan dengan `Cargo.toml` bab itu, dan kadang-kadang servis
> yang sedang berjalan (MySQL, Redis). Blok yang sengaja gagal compile ditanda, dan
> serpihan kod tidak boleh dijalankan sendirian.

## Laluan Pembelajaran

Susunan sidebar = laluan yang disyorkan. Tak perlu baca semua bab mengikut turutan:
lompat ke tahap yang sesuai.

| Tahap | Fokus | Mula dengan |
|---|---|---|
| 🧭 **Mula Di Sini** | Setup, Cargo, cara fikir Rust, baca error | [Head First Rust](head-first.md) |
| 🟢 **Tahap 1 · Asas** | Pembolehubah, jenis, fungsi, kawalan aliran, ownership, borrow, string, struct/enum, pattern, module | [Asas Bahasa](asas_bahasa.md), kemudian [Ownership](ownership.md) (**topik paling penting**) |
| 🟡 **Tahap 2 · Pertengahan** | Koleksi, ralat, generics & trait, closure, smart pointer, ujian | [Collections](collection.md) |
| 🔴 **Tahap 3 · Lanjutan** | Advanced trait, macro, unsafe, thread, async | [Advanced Traits](advanced_traits.md) / [Multithreading](multithreading.md) |
| 🌐 **Tahap 4 · Production** | Fail & data, HTTP, Axum, SQLx, Redis, keselamatan, logging | [Axum Guide](axum_guide.md) (selepas [Async](async.md)) |

**Laluan pantas untuk programmer web (PHP):**
[Head First](head-first.md) → [Cara Berfikir Rust](thinking_in_rust_from_php.md) →
[Asas Bahasa](asas_bahasa.md) → [Ownership](ownership.md) → [String vs &str](strings.md) → [Struct & Enum](struct_enum.md) →
[Option & Result](option_result.md) → [Error Handling](error_handling.md) →
[Async](async.md) → [Axum](axum_guide.md) → [CRUD](crud.md) → [Web Security](web_security.md)

> 💡 Bila tersekat dengan error compiler, jalankan `rustc --explain EXXXX`. Compiler Rust ialah guru yang paling sabar.

## Rujukan Pantas

- [Indeks Topik](topic-index.md): konsep → bab canonical
- [Projek & Makmal](projects.md): semua Mini Project mengikut tahap
- [Cheat Sheet PHP → Rust](cheat-sheet.md)
- [Rust Quick Reference](rust_quick_reference.md)
- [Rust Ownership Decision Tree](rust_ownership_tree.md)

## Sumber Luar

- [The Rust Book](https://doc.rust-lang.org/book/): buku rasmi (juga offline: `rustup doc --book`)
- [Rustlings](https://github.com/rust-lang/rustlings): latihan interaktif
- [Rust By Example](https://doc.rust-lang.org/rust-by-example/)
- [Rust Playground](https://play.rust-lang.org): cuba kod dalam browser
