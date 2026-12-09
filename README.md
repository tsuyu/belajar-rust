# belajar-rust

Panduan pembelajaran Rust dalam Bahasa Melayu, ditulis dari perspektif programmer (terutamanya yang datang dari PHP). Ada contoh mudah, penjelasan konsep penting seperti ownership dan borrowing, Brain Teaser, serta latihan praktikal untuk faham cara Rust berfikir.

## Sebelum Mula

- **Pasang Rust:** ikut [Head First Rust — Bab 1](head-first.md) (Linux, macOS & Windows).
- **Editor:** VS Code + extension **rust-analyzer** — lihat [Tooling](tooling.md).
- **Versi:** contoh asas ditulis untuk **Rust 1.85+ dengan `edition = "2024"`**. Bab web ditulis untuk axum 0.8, askama 0.16, sqlx 0.9, redis 1.x dan rand 0.10. Crate ini perlukan Rust yang lebih baru (sqlx 0.9 perlukan **Rust 1.94+**), jadi jalankan `rustup update` dahulu. Bab berkaitan ada nota bila API versi lama berbeza.
- **Istilah asing?** Rujuk [Glosari](glosari.md).

## Laluan Pembelajaran

Tak perlu baca semua bab mengikut turutan. Ikut laluan yang sesuai dengan tahap anda:

### 🟢 Pemula (minggu 1–3)

1. [Head First Rust](head-first.md): gambaran keseluruhan dan mini projek Todo
2. [Tooling](tooling.md): setup editor, `cargo fmt`, `cargo clippy`
3. [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md)
4. [Ownership](ownership.md), kemudian [Move vs Copy](move_vs_copy.md): **topik paling penting**
5. [String vs &str](strings.md)
6. [Option & Result](option_result.md), kemudian [Unwrap vs ?](unwrap_vs_question_mark.md)
7. [Vector](vector.md) dan [HashMap](hashmap.md)
8. [Struct & Enum](struct_enum.md)
9. [Closures & Iterators](closures_iterators.md)
10. [Debugging Guide](debugging_guide.md): cara baca mesej error compiler

> 💡 Bila tersekat dengan error compiler, jalankan `rustc --explain EXXXX`. Compiler Rust ialah guru yang paling sabar.

### 🟡 Pertengahan

- [References & Lifetimes](references_lifetimes.md), [Generics](generics.md), [Trait System](trait_system.md), [Derive Guide](derive_guide.md)
- [if let](if_let.md), [Destructuring](destructuring.md), [Match Advanced](match_advanced.md)
- [Error Handling](error_handling.md), [Struktur Modul & Projek](modules_project_structure.md), [Unit Testing](unit_testing.md)
- [Smart Pointers](smart_pointers.md), [Clone vs Alternatives](clone_vs_alternatives.md)
- [Cargo & Projek](cargo.md)

### 🔴 Lanjutan

- Concurrency: [Multithreading](multithreading.md), [Async/Await](async.md), [Async Rust Guide](async_rust_guide.md)
- [Advanced Traits](advanced_traits.md), [Interior Mutability](interior_mutability.md), [Macros](macros_declarative.md), [Unsafe Rust](unsafe_rust.md)

### 🌐 Pembangunan Web (selepas tahap Pemula + Async)

1. [Axum Guide](axum_guide.md)
2. [Askama Templating](askama_guide.md)
3. [Prepared Statement (MySQLi → SQLx)](ps.md), kemudian [CRUD](crud.md)
4. [Web Security](web_security.md), [Redis Integration](redis_integration.md)
5. [Struktur Aplikasi](struktur_aplikasi.md): menyusun projek production

## Rujukan Pantas

- [Cheat Sheet PHP → Rust](cheat-sheet.md)
- [Rust Quick Reference](rust_quick_reference.md)
- [Rust Ownership Decision Tree](rust_ownership_tree.md)

## Sumber Luar

- [The Rust Book](https://doc.rust-lang.org/book/): buku rasmi (juga offline: `rustup doc --book`)
- [Rustlings](https://github.com/rust-lang/rustlings): latihan interaktif
- [Rust By Example](https://doc.rust-lang.org/rust-by-example/)
- [Rust Playground](https://play.rust-lang.org): cuba kod dalam browser
