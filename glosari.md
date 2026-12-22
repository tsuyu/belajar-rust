# 📖 Glosari — Istilah Rust (Inggeris ↔ Melayu)

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Rujukan**
>
> 🎯 **Guna halaman ini untuk:**
> - cari maksud istilah Rust (Inggeris ↔ Melayu)
>
> 🔗 **Berkaitan:** [Indeks Topik](topic-index.md), [Special Symbols](special_symbols.md)
<!-- meta:end -->

> Buku ini kekalkan banyak istilah dalam Bahasa Inggeris sebab itulah yang anda akan
> jumpa dalam mesej error, dokumentasi dan Stack Overflow. Gunakan halaman ini bila
> terjumpa istilah yang kurang jelas. Istilah disusun ikut abjad.

| Istilah | Bahasa Melayu (kasar) | Maksud ringkas | Bab utama |
|---|---|---|---|
| **Associated function** | Fungsi berkait | Fungsi dalam `impl` tanpa `self`, dipanggil `Jenis::nama()` (contoh `String::new()`) | [Struct & Enum](struct_enum.md) |
| **Async / await** | Tak segerak | Cara tulis kod yang menunggu I/O tanpa sekat thread | [Async](async.md) |
| **Binding** | Ikatan | Nama yang diikat pada nilai melalui `let` | [Head First](head-first.md) |
| **Borrow** | Pinjam | Guna nilai tanpa ambil pemilikan, melalui `&` atau `&mut` | [Ownership](ownership.md) |
| **Borrow checker** | Pemeriksa pinjaman | Bahagian compiler yang pastikan peraturan pinjaman dipatuhi | [Ownership](ownership.md) |
| **Box** | Kotak | Simpan nilai di heap: `Box<T>` | [Smart Pointers](smart_pointers.md) |
| **Cargo** | — | Pengurus projek & pakej Rust (seperti Composer + build tool) | [Cargo](cargo.md) |
| **Clone** | Salin | Salinan penuh yang eksplisit: `x.clone()` | [Clone vs Alternatives](clone_vs_alternatives.md) |
| **Closure** | Fungsi tanpa nama | `\|x\| x + 1` — boleh tangkap variable sekeliling | [Closures & Iterators](closures_iterators.md) |
| **Collect** | Kumpul | Tukar iterator jadi koleksi (`Vec`, `HashMap`, `String`) | [Closures & Iterators](closures_iterators.md) |
| **Copy** | Salin automatik | Jenis kecil (nombor, `bool`, `char`) yang disalin, bukan dipindah | [Move vs Copy](move_vs_copy.md) |
| **Crate** | Peti / pakej | Satu unit kod Rust — sama ada binary atau library | [Cargo](cargo.md) |
| **Dangling reference** | Rujukan tergantung | Rujukan kepada data yang sudah dibuang — Rust halang semasa compile | [Ownership](ownership.md) |
| **Derive** | Terbit automatik | `#[derive(Debug, Clone)]` — compiler jana pelaksanaan trait | [Derive Guide](derive_guide.md) |
| **Drop** | Buang | Bila pemilik keluar skop, nilai dibuang & memori dibebaskan | [Drop Lifecycle](drop_lifecycle.md) |
| **dyn Trait** | Trait dinamik | Jenis sebenar diketahui semasa runtime (melalui vtable) | [Trait System](trait_system.md) |
| **Edition** | Edisi | Set peraturan bahasa (2015/2018/2021/2024) dalam `Cargo.toml` | [Tooling](tooling.md) |
| **Enum** | Senarai pilihan | Jenis yang nilainya salah satu daripada beberapa varian | [Struct & Enum](struct_enum.md) |
| **Generic** | Generik | Kod dengan parameter jenis `<T>` | [Generics](generics.md) |
| **Heap** | Timbunan | Memori untuk data bersaiz dinamik (`String`, `Vec`) | [Ownership](ownership.md) |
| **Immutable** | Tak boleh ubah | Lalai dalam Rust — perlu `mut` untuk ubah | [Head First](head-first.md) |
| **impl** | Pelaksanaan | Blok yang tambah method pada jenis, atau laksana trait | [Struct & Enum](struct_enum.md) |
| **Interior mutability** | Ubah dari dalam | Ubah data walaupun dipinjam `&` (`RefCell`, `Mutex`) | [Interior Mutability](interior_mutability.md) |
| **Iterator** | Pelelar | Objek yang beri elemen satu demi satu (`.iter()`, `.map()`) | [Closures & Iterators](closures_iterators.md) |
| **Lifetime** | Jangka hayat | Berapa lama rujukan sah: `'a` | [References & Lifetimes](references_lifetimes.md) |
| **Macro** | Makro | Kod yang jana kod; berakhir dengan `!` (`println!`, `vec!`) | [Macros](macros_declarative.md) |
| **Match** | Padan | Semak nilai terhadap corak; mesti meliputi semua kes | [Match Advanced](match_advanced.md) |
| **Method** | Kaedah | Fungsi dengan `self` dipanggil `nilai.nama()` | [Struct & Enum](struct_enum.md) |
| **Module (`mod`)** | Modul | Cara susun kod dalam fail/folder | [Modules](modules_project_structure.md) |
| **Monomorphization** | — | Compiler jana salinan khusus kod generic untuk setiap jenis (tiada kos runtime) | [Generics](generics.md) |
| **Move** | Pindah | Pemilikan berpindah; nama lama tidak sah lagi | [Move vs Copy](move_vs_copy.md) |
| **Mutable (`mut`)** | Boleh ubah | Nilai yang dibenarkan berubah | [Head First](head-first.md) |
| **Option** | Pilihan | `Some(x)` atau `None` — ganti `null` | [Option & Result](option_result.md) |
| **Ownership** | Pemilikan | Setiap nilai ada satu pemilik; dibuang bila pemilik keluar skop | [Ownership](ownership.md) |
| **Panic** | Panik | Program berhenti serta-merta kerana ralat yang tak dijangka | [Error Handling](error_handling.md) |
| **Pattern** | Corak | Bentuk untuk padan/pecah nilai (`Some(x)`, `(a, b)`) | [Destructuring](destructuring.md) |
| **Prelude** | Pramuat | Item std yang di-import automatik (`Vec`, `Option`, `String`...) | — |
| **Reference (`&`)** | Rujukan | Penunjuk selamat kepada nilai yang dipinjam | [References & Lifetimes](references_lifetimes.md) |
| **Result** | Hasil | `Ok(x)` atau `Err(e)` — ganti exception | [Option & Result](option_result.md) |
| **Scope** | Skop | Kawasan `{ ... }` di mana nama sah | [Ownership](ownership.md) |
| **Shadowing** | Bayangan | `let x = ...;` sekali lagi — nama sama, nilai/jenis baru | [Head First](head-first.md) |
| **Slice** | Hirisan | Pinjaman sebahagian koleksi: `&v[1..3]`, `&str` | [References & Lifetimes](references_lifetimes.md), [Vector](vector.md) |
| **Smart pointer** | Penunjuk pintar | Jenis yang berkelakuan seperti rujukan + ciri tambahan (`Box`, `Rc`, `Arc`) | [Smart Pointers](smart_pointers.md) |
| **Stack** | Tindanan | Memori laju untuk data bersaiz tetap | [Ownership](ownership.md) |
| **`&str` (string slice)** | Hirisan string | Pinjaman teks UTF-8 | [Strings](strings.md) |
| **`String`** | — | Teks UTF-8 yang dimiliki & boleh membesar | [Strings](strings.md) |
| **Struct** | Struktur | Himpunan medan bernama (seperti class tanpa method) | [Struct & Enum](struct_enum.md) |
| **Trait** | Sifat | Set kelakuan yang jenis boleh laksanakan (seperti interface) | [Trait System](trait_system.md) |
| **Trait bound** | Syarat trait | `T: Display` — T mesti laksana trait itu | [Generics](generics.md) |
| **Turbofish (`::<>`)** | — | Nyatakan jenis generic secara eksplisit: `parse::<i32>()` | [Cheat Sheet](cheat-sheet.md) |
| **Unsafe** | Tidak selamat | Blok di mana anda janji peraturan dipatuhi tanpa semakan compiler | [Unsafe Rust](unsafe_rust.md) |
| **Unwrap** | Buka | Ambil nilai dari `Option`/`Result` — panic kalau tiada | [Unwrap vs ?](unwrap_vs_question_mark.md) |
| **`?` operator** | — | Pulangkan error ke pemanggil secara automatik | [Unwrap vs ?](unwrap_vs_question_mark.md) |

---

## Simbol yang Selalu Mengelirukan

| Simbol | Dibaca | Contoh |
|---|---|---|
| `&` | "pinjam" / "rujukan kepada" | `&nama` |
| `&mut` | "pinjam untuk ubah" | `&mut senarai` |
| `*` | "ikut rujukan ke nilai" (dereference) | `*n += 1` |
| `::` | "dalam" (laluan) | `String::from`, `std::fs` |
| `!` (hujung nama) | macro | `println!`, `vec!` |
| `?` | "kalau error, pulangkan" | `fail.read()?` |
| `'a` | lifetime bernama `a` | `&'a str` |
| `\|x\|` | parameter closure | `\|x\| x * 2` |
| `=>` | "maka" dalam match | `Some(x) => x` |
| `->` | jenis pulangan | `fn f() -> i32` |
| `..` / `..=` | julat (eksklusif / inklusif) | `0..10`, `1..=5` |
| `_` | "abaikan" / "teka jenis" | `_ => {}`, `Vec<_>` |
| `#[...]` | atribut | `#[derive(Debug)]` |

Senarai penuh: [Special Symbols](special_symbols.md).
