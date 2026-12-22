# 🧪 Unit Testing: Ujian yang Boleh Merah

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Modules & Struktur Projek](modules_project_structure.md), [Error Handling](error_handling.md)
>
> 🎯 **Anda akan boleh:**
> - buktikan sesuatu ujian boleh merah dengan merosakkan kod secara sengaja
> - tulis assertion yang menunjukkan nilai, kes dan baris yang gagal
> - uji kedua-dua belah sempadan, dan varian ralat yang tepat
> - elak ujian yang saling mengganggu melalui `static`, fail atau env
> - tulis integration test, termasuk untuk program sebenar, dan doc test
> - ganti emel, jam dan rangkaian dengan closure, fake atau `mockall`
> - kenal pasti ujian async yang hijau tanpa menjalankan apa-apa
> - baca dan betulkan 5 ralat ujian
>
> ➡️ **Seterusnya:** [Benchmarking & Profiling](benchmarking.md) · 🔗 **Berkaitan:** [Cargo & Projek](cargo.md), [Debugging & Baca Error Compiler](debugging_guide.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi menulis ujian: assertion, fixture, ujian async, integration test, doc test, pengganti (*test double*), dan cara tahu sama ada ujian anda sendiri berguna.
> Perintah `cargo test` dan benderanya → [Cargo](cargo.md#bahagian-5-tests-dengan-cargo-). Ujian yang tidak berjalan kerana `mod` tertinggal, dan siapa nampak apa → [Modules](modules_project_structure.md#tests-dalam-modules). Menukar aduan kepada ujian → [Debugging](debugging_guide.md#tulis-ujian-yang-gagal-dahulu).
>
> Semua output daripada `cargo test`, dengan `--test-threads=1`, rustc 1.100.1, edition 2024, Windows 64-bit. Yang dibuang: baris Cargo, masa, ID thread, nota `RUST_BACKTRACE`, senarai `failures:` di hujung, dan kumpulan ujian lain yang kosong. Ralat compiler ialah petikan. Tanpa `--test-threads=1`, susunan baris anda mungkin berbeza.

---

## 🎬 Senario: Hijau, dan Salah

Iklan kedai berkata: *penghantaran percuma untuk pesanan RM100 ke atas*. Kodnya ada ujian, dan ujiannya hijau:

```rust
/// Pesanan RM100 ke atas: percuma. Selainnya RM8.
pub fn penghantaran(jumlah_sen: u32) -> u32 {
    if jumlah_sen > 10_000 { 0 } else { 800 }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pesanan_besar_percuma() {
        assert_eq!(penghantaran(15_000), 0);
    }

    #[test]
    fn pesanan_kecil_berbayar() {
        assert_eq!(penghantaran(5_000), 800);
    }
}
```

```text
running 2 tests
test tests::pesanan_besar_percuma ... ok
test tests::pesanan_kecil_berbayar ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Kemudian seorang pelanggan membeli barang tepat RM100.00, dan dicaj RM8.

`>` sepatutnya `>=`. Itu mudah. Soalan yang lebih penting: kenapa ujian diam? Tukar `>` kepada `>=`, dan jalankan semula. Masih hijau. Kedua-dua ujian itu **tidak boleh membezakan** kod yang betul daripada kod yang salah.

Ujian ini boleh:

```rust
/// Pesanan RM100 ke atas: percuma. Selainnya RM8.
pub fn penghantaran(jumlah_sen: u32) -> u32 {
    if jumlah_sen > 10_000 { 0 } else { 800 }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn percuma_bermula_tepat_seratus_ringgit() {
        assert_eq!(penghantaran(9_999), 800);
        assert_eq!(penghantaran(10_000), 0);
    }
}
```

```text
running 1 test
test tests::percuma_bermula_tepat_seratus_ringgit ... FAILED

failures:

---- tests::percuma_bermula_tepat_seratus_ringgit stdout ----

thread 'tests::percuma_bermula_tepat_seratus_ringgit' (…) panicked at src\lib.rs:13:9:
assertion `left == right` failed
  left: 800
 right: 0

test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

Merah. Bagus. **Ujian hijau hanya bernilai jika ia boleh menjadi merah.** Seluruh bab ini tentang ayat itu.

## 🤔 Fikir Dulu

1. Anda menaip `cargo test dendaa`, tersilap satu huruf. Merah atau hijau?
2. `assert!(baca_hari("400").is_err());` lulus. Apa yang anda tahu tentang ralat itu?
3. Dua ujian menulis ke `data.csv` yang sama. Kenapa ia gagal hanya sekali-sekala?

<details>
<summary>💡 Jawapan</summary>

1. Hijau. Sifar ujian berjalan, dan sifar gagal. [Bahagian 2](#bahagian-2-organisasi-test-).
2. Hanya bahawa ada ralat. Mungkin sebab yang salah. [Bahagian 5](#bahagian-5-test-dengan-error-result-).
3. Ujian berjalan serentak dalam thread yang berlainan. [Bahagian 4](#bahagian-4-setup--teardown-).
</details>

## 🗺️ Visual: Enam Petak

```text
                   kod BETUL          kod SALAH
               ┌──────────────────┬──────────────────┐
  ujian kuat   │  hijau           │  MERAH  ◄── inilah yang anda bayar
               ├──────────────────┼──────────────────┤
  ujian lemah  │  hijau           │  hijau  ◄── senario tadi
               ├──────────────────┼──────────────────┤
  ujian rapuh  │  kadang merah    │  merah, dan tiada siapa percaya
               └──────────────────┴──────────────────┘
```

`cargo test` hanya menunjukkan warna. Ia tidak memberitahu baris mana yang anda berada. Anda perlu mencarinya sendiri.

## 🚨 Analogi: Pengesan Asap

| Pengesan asap | Ujian |
|---|---|
| Lampu hijau berkelip | `test result: ok` |
| Bateri sudah dicabut, lampu masih hijau | Ujian tanpa assertion yang bermakna |
| Tekan butang "uji" | Rosakkan kod sebentar, dan lihat ujian merah |
| Berbunyi setiap kali anda membakar roti | Ujian yang bergantung pada masa atau susunan |
| Akhirnya anda cabut baterinya | `#[ignore]` |
| Satu di dapur, satu di bilik tidur | Unit test dan integration test |

---

## Peta Pembelajaran

| Bahagian | Soalan |
|---|---|
| 1–2 | Bagaimana menulis ujian, dan di mana meletakkannya? |
| 3–4 | Bagaimana mengelakkan ulangan, dan mengelakkan ujian saling mengganggu? |
| 5–6 | Ralat, panic, dan async |
| 7–8 | Menguji dari luar: `tests/` dan contoh dalam dokumentasi |
| 9 | Emel, jam, dan pelayan yang tidak boleh dipanggil dalam ujian |
| 10 | Siapa menguji ujian anda? |

---

# BAHAGIAN 1: Test Asas & Assertions 🧪

Ujian ialah fungsi dengan `#[test]`, tanpa parameter. Ia **gagal jika panic** (atau memulangkan `Err`), dan lulus jika tidak. Itu sahaja peraturannya. `assert!` dan rakan-rakannya hanyalah cara yang kemas untuk panic.

Mesej kegagalan akan dibaca oleh orang yang tidak ingat kod ini, mungkin anda. Bandingkan tiga bentuk:

```rust
pub fn baca_umur(teks: &str) -> Result<u8, String> {
    teks.parse().map_err(|_| format!("bukan umur: {teks}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_bisu() {
        assert!(baca_umur("300") == Ok(30));
    }

    #[test]
    fn b_menunjukkan_nilai() {
        assert_eq!(baca_umur("300"), Ok(30));
    }

    #[test]
    fn c_corak() {
        let hasil = baca_umur("300");
        assert!(matches!(hasil, Ok(18..)), "dapat {hasil:?}");
    }
}
```

```text
running 3 tests
test tests::a_bisu ... FAILED
test tests::b_menunjukkan_nilai ... FAILED
test tests::c_corak ... FAILED

failures:

---- tests::a_bisu stdout ----

thread 'tests::a_bisu' (…) panicked at src\lib.rs:11:9:
assertion failed: baca_umur("300") == Ok(30)

---- tests::b_menunjukkan_nilai stdout ----

thread 'tests::b_menunjukkan_nilai' (…) panicked at src\lib.rs:16:9:
assertion `left == right` failed
  left: Err("bukan umur: 300")
 right: Ok(30)

---- tests::c_corak stdout ----

thread 'tests::c_corak' (…) panicked at src\lib.rs:22:9:
dapat Err("bukan umur: 300")

test result: FAILED. 0 passed; 3 failed; 0 ignored; 0 measured; 0 filtered out
```

| Mahu periksa | Tulis |
|---|---|
| nilai tepat | `assert_eq!(hasil, jangkaan)` |
| nilai tidak sama | `assert_ne!(a, b)` |
| syarat | `assert!(syarat, "mesej dengan {nilai:?}")` |
| corak | `assert!(matches!(x, Corak), "dapat {x:?}")`, atau `std::assert_matches!(x, Corak)` (diuji pada 1.100.1) |
| wang | nombor bulat dalam sen, dan `assert_eq!` |
| `f64` daripada pengiraan | `assert!((hasil - 0.9).abs() < 1e-9, "dapat {hasil}")` |

`(0.1 + 0.2) * 3.0` ialah `0.9000000000000001`, jadi `assert_eq!(…, 0.9)` gagal. Itu bukan masalah ujian. Ia memberitahu anda bahawa `f64` jenis yang salah untuk wang.

## 🧠 Brain Teaser #1

`diskaun` belum ditulis pun. Berapa ujian yang merah?

```rust
/// Diskaun 10%.
pub fn diskaun(sen: u32) -> u32 {
    sen // TODO
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tidak_melebihi_asal() {
        assert!(diskaun(1_000) <= 1_000);
    }

    #[test]
    fn semua_harga_turun() {
        let harga: Vec<u32> = Vec::new(); // TODO: muat senarai harga
        for h in harga {
            assert!(diskaun(h) < h);
        }
    }

    #[test]
    fn dalam_thread() {
        std::thread::spawn(|| assert_eq!(diskaun(1_000), 900));
    }
}
```

<details>
<summary>👀 Jawapan</summary>

```text
running 3 tests
test tests::dalam_thread ... ok
test tests::semua_harga_turun ... ok
test tests::tidak_melebihi_asal ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Tiada. Yang pertama terlalu longgar. Yang kedua mengulang sifar kali. Yang ketiga panic dalam thread lain yang tidak pernah ditunggu: `join().unwrap()` atau `thread::scope` akan membawanya pulang. Ketiga-tiganya nampak seperti ujian semasa code review.
</details>

---

# BAHAGIAN 2: Organisasi Test 📁

| Tempat | Nampak | Guna untuk |
|---|---|---|
| `mod tests` dalam fail yang sama | semua, termasuk yang private | logik kecil, kes sempadan |
| `tests/*.rs` | hanya `pub` | aliran penuh, seperti pengguna crate anda |
| contoh dalam `///` | hanya `pub` | dokumentasi yang tidak boleh berbohong |

`#[cfg(test)]` bermaksud module itu tidak dikompil dalam `cargo build`. Kosnya sifar dalam program sebenar. Kesan sampingannya: `cargo check` biasa juga tidak melihatnya. Guna `cargo check --tests` atau `cargo clippy --all-targets`.

**Nama ujian ialah ayat.** `percuma_bermula_tepat_seratus_ringgit` sudah menerangkan kegagalan sebelum anda membuka fail. `test_1` tidak. Awalan `test_` tidak perlu: outputnya sudah bermula dengan `test tests::`.

> ⚠️ Penapis yang tersilap eja ialah hijau. `cargo test dendaa` pada projek dengan lima ujian:
>
> ```text
> running 0 tests
> test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 5 filtered out
> ```
>
> Kod keluarnya 0. Dalam skrip CI, baca bilangan ujian, bukan hanya warnanya.

---

# BAHAGIAN 3: Test Helpers & Fixtures 🛠️

Sepuluh ujian, sepuluh `Pekerja { … }` dengan enam medan? Pembaca tidak tahu medan mana yang penting. Tiga alat untuk itu:

```rust
#[derive(Debug, Clone, PartialEq)]
pub struct Pekerja {
    pub nama: String,
    pub gaji_sen: u32,
    pub aktif: bool,
}

/// Bonus RM500 untuk pekerja aktif bergaji bawah RM5,000.
pub fn bonus(p: &Pekerja) -> u32 {
    if p.aktif && p.gaji_sen <= 500_000 { 50_000 } else { 0 }
}

#[cfg(test)]
mod tests {
    use super::*;

    // 1. Contoh yang sah. Setiap ujian hanya menyebut apa yang berbeza.
    fn contoh() -> Pekerja {
        Pekerja { nama: "Aina".into(), gaji_sen: 300_000, aktif: true }
    }

    // 2. Assertion sendiri. Kegagalan dilaporkan di baris pemanggil.
    #[track_caller]
    fn semak(p: Pekerja, jangkaan: u32) {
        assert_eq!(bonus(&p), jangkaan, "untuk {p:?}");
    }

    #[test]
    fn tidak_aktif_tiada_bonus() {
        semak(Pekerja { aktif: false, ..contoh() }, 0);
    }

    // 3. Jadual. Satu baris, satu kes.
    #[test]
    fn had_gaji() {
        for (gaji_sen, jangkaan) in [(499_999, 50_000), (500_000, 0), (500_001, 0)] {
            semak(Pekerja { gaji_sen, ..contoh() }, jangkaan);
        }
    }
}
```

```text
running 2 tests
test tests::had_gaji ... FAILED
test tests::tidak_aktif_tiada_bonus ... ok

failures:

---- tests::had_gaji stdout ----

thread 'tests::had_gaji' (…) panicked at src\lib.rs:37:13:
assertion `left == right` failed: untuk Pekerja { nama: "Aina", gaji_sen: 500000, aktif: true }
  left: 50000
 right: 0

test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

Jadual itu menemui sempadan yang salah, dan mesejnya memberitahu **kes yang mana**. Tanpa `"untuk {p:?}"`, anda hanya nampak `50000` dan `0`. Tanpa `#[track_caller]`, setiap kegagalan menunjuk ke dalam `semak`, bukan ke ujian yang memanggilnya.

Jadual berhenti pada kes pertama yang gagal. Jika anda mahu semua kes dilaporkan, tulis ujian yang berasingan, atau guna crate seperti `rstest`.

---

# BAHAGIAN 4: Setup & Teardown 🔄

Tiada `@Before` atau `setUp`. Persediaan ialah pemanggilan fungsi. Pembersihan ialah `Drop`.

## Ujian Berkongsi Satu Proses

```rust
use std::sync::atomic::{AtomicU32, Ordering::SeqCst};

static NOMBOR: AtomicU32 = AtomicU32::new(0);

pub fn resit_baharu() -> u32 {
    NOMBOR.fetch_add(1, SeqCst) + 1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resit_pertama_ialah_satu() {
        assert_eq!(resit_baharu(), 1);
    }

    #[test]
    fn resit_bertambah() {
        assert_eq!(resit_baharu(), 1);
        assert_eq!(resit_baharu(), 2);
    }
}
```

```text
running 2 tests
test tests::resit_bertambah ... ok
test tests::resit_pertama_ialah_satu ... FAILED

failures:

---- tests::resit_pertama_ialah_satu stdout ----

thread 'tests::resit_pertama_ialah_satu' (…) panicked at src\lib.rs:15:9:
assertion `left == right` failed
  left: 3
 right: 1

test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

Setiap ujian lulus apabila dijalankan bersendirian. Bersama-sama, sekurang-kurangnya satu mesti gagal, kerana `NOMBOR` milik kedua-duanya. Perhatikan: output ini sudah menggunakan `--test-threads=1`. **Satu thread tidak membersihkan keadaan yang dikongsi.** Ia hanya membuat kegagalan itu konsisten. Pembaikan sebenar ialah tidak berkongsi: jadikan kaunter itu medan dalam `struct`, dan beri setiap ujian miliknya sendiri.

| Dikongsi oleh semua ujian | Ganti dengan |
|---|---|
| `static` yang berubah | nilai yang dihantar masuk |
| pemboleh ubah persekitaran (`set_var` ialah `unsafe` dalam edition 2024) | closure pencari: [Config](config_management.md) |
| fail dengan nama tetap | folder sementara, satu setiap ujian |
| jadual pangkalan data | transaksi yang di-rollback, atau skema sendiri |
| jam sistem | masa sebagai parameter: [Bahagian 9](#bahagian-9-mocking--test-doubles-) |

## Pembersihan yang Tetap Berjalan

`teardown()` di baris terakhir **tidak berjalan** apabila assertion di atasnya gagal, iaitu tepat ketika anda memerlukannya. `Drop` tetap berjalan semasa panic. Untuk fail, crate `tempfile` sudah menulisnya:

```rust
use std::path::Path;
use std::{fs, io};

pub fn simpan(folder: &Path, isi: &str) -> io::Result<()> {
    fs::write(folder.join("laporan.csv"), isi)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn laporan_ditulis() -> io::Result<()> {
        let folder = tempfile::tempdir()?; // unik; dipadam semasa drop
        simpan(folder.path(), "Aina,3000")?;
        assert_eq!(fs::read_to_string(folder.path().join("laporan.csv"))?, "Aina,3000");
        Ok(())
    }
}
```

```text
running 1 test
test tests::laporan_ditulis ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

`cargo add --dev tempfile`. Perhatikan `simpan` menerima folder, dan tidak menentukannya sendiri. Kod yang menulis ke `/tmp/laporan.csv` tidak selamat diuji serentak, dan biasanya gagal pada Windows (folder itu tidak wujud). Guard sendiri: [Drop & Lifecycle](drop_lifecycle.md#bab-8-guard-pattern-).

---

# BAHAGIAN 5: Test dengan Error (Result) 🚨

```rust
#[derive(Debug, PartialEq)]
pub enum Ralat {
    Kosong,
    BukanNombor,
    MelebihiHad(u32),
}

/// Kuantiti, paling banyak 99.
pub fn kuantiti(teks: &str) -> Result<u32, Ralat> {
    if teks.is_empty() {
        return Err(Ralat::Kosong);
    }
    let n = teks.parse().map_err(|_| Ralat::BukanNombor)?;
    if n > 99 { Err(Ralat::MelebihiHad(n)) } else { Ok(n) }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_ada_ralat() {
        assert!(kuantiti("seratus").is_err()); // mahu menguji had 99
    }

    #[test]
    fn b_ralat_yang_betul() {
        assert_eq!(kuantiti("100"), Err(Ralat::MelebihiHad(100)));
    }

    #[test]
    fn c_dengan_tanda_soal() -> Result<(), Ralat> {
        assert_eq!(kuantiti("9")? + kuantiti("1")?, 10);
        Ok(())
    }

    #[test]
    #[should_panic]
    fn d_mana_mana_panic() {
        let had: u32 = "99 unit".parse().unwrap(); // tersilap di sini
        assert!(kuantiti("100").unwrap() <= had);
    }

    #[test]
    #[should_panic(expected = "MelebihiHad")]
    fn e_panic_yang_dijangka() {
        let had: u32 = "99 unit".parse().unwrap();
        assert!(kuantiti("100").unwrap() <= had);
    }
}
```

```text
running 5 tests
test tests::a_ada_ralat ... ok
test tests::b_ralat_yang_betul ... ok
test tests::c_dengan_tanda_soal ... ok
test tests::d_mana_mana_panic - should panic ... ok
test tests::e_panic_yang_dijangka - should panic ... FAILED

failures:

---- tests::e_panic_yang_dijangka stdout ----

thread 'tests::e_panic_yang_dijangka' (…) panicked at src\lib.rs:47:42:
called `Result::unwrap()` on an `Err` value: ParseIntError { kind: InvalidDigit }
note: panic did not contain expected string
      panic message: "called `Result::unwrap()` on an `Err` value: ParseIntError { kind: InvalidDigit }"
 expected substring: "MelebihiHad"

test result: FAILED. 4 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

`a` dan `d` hijau atas sebab yang salah. `a` tidak pernah sampai ke had 99. `d` panic pada baris persediaannya sendiri. `e` menulis kesilapan yang sama, dan `expected` menangkapnya.

- **Bandingkan varian**, bukan `is_err()`. Untuk itu, ralat anda perlu `#[derive(Debug, PartialEq)]`. Jika tidak boleh (contohnya ia mengandungi `io::Error`), guna `matches!`.
- **`should_panic` sentiasa dengan `expected`.** Ia substring, jadi pilih bahagian yang tidak mudah berubah.
- **`-> Result`** menjadikan persediaan yang panjang kemas. Kelemahannya: kegagalan melalui `?` tidak menunjukkan nombor baris. `unwrap()` menunjukkannya.

---

# BAHAGIAN 6: Async Tests ⚡

```toml
[dev-dependencies]
tokio = { version = "1", features = ["full", "test-util"] }
```

`#[tokio::test]` memberi setiap ujian runtime sendiri. Tiga ujian ini hijau, dan hanya satu daripadanya jujur:

```rust
use std::time::Duration;

pub async fn peringatan() -> &'static str {
    tokio::time::sleep(Duration::from_secs(3600)).await;
    "sudah sejam"
}

pub async fn semak_pelayan() {
    panic!("pelayan mati");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test(start_paused = true)]
    async fn sejam_dalam_sekelip_mata() {
        let mula = tokio::time::Instant::now();
        assert_eq!(peringatan().await, "sudah sejam");
        assert_eq!(mula.elapsed(), Duration::from_secs(3600));
    }

    #[tokio::test]
    async fn task_yang_tidak_ditunggu() {
        tokio::spawn(semak_pelayan());
    }

    #[tokio::test]
    async fn terlupa_await() {
        let _ = semak_pelayan();
    }
}
```

```text
running 3 tests
test tests::sejam_dalam_sekelip_mata ... ok
test tests::task_yang_tidak_ditunggu ... ok
test tests::terlupa_await ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

- `start_paused` menggunakan jam palsu Tokio. Apabila semua task menunggu, jam itu melompat ke hadapan. Ia tidak mempengaruhi `std::time::Instant`.
- Task yang di-*spawn* mungkin belum sempat berjalan apabila ujian tamat. Jika sempat pun, panicnya tinggal dalam `JoinHandle`. Tulis `handle.await.unwrap()`.
- Tanpa `let _ =`, compiler memberi amaran tentang `.await` yang tertinggal. Dengan `let _ =`, compiler diam, tetapi `cargo clippy --all-targets` memberi amaran (`let_underscore_future`). Tambah `-- -D warnings` dalam CI supaya amaran itu menjadi merah. Tanpa `--all-targets`, clippy tidak membaca kod ujian.

`sleep(200ms)` "supaya task sempat siap" ialah ujian rapuh. Tunggu isyarat, bukan masa. Contohnya, mock async, dan runtime multi-thread: [Async Rust Guide](async_rust_guide.md#bab-9-testing-async-rust-).

---

# BAHAGIAN 7: Integration Tests 🔗

Setiap fail dalam `tests/` ialah **crate berasingan** yang menggunakan library anda dari luar. Projek kecil ini, `potong`, ada library, program, dan dua cara mengujinya:

**`src/lib.rs`**

```rust,noplayground
pub fn ringkas(teks: &str, had: usize) -> String {
    if teks.chars().count() <= had {
        return teks.to_string();
    }
    teks.chars().take(had).chain(['…']).collect()
}
```

**`src/main.rs`**

```rust,ignore
fn main() {
    let Some(teks) = std::env::args().nth(1) else {
        eprintln!("guna: potong <teks>");
        std::process::exit(2);
    };
    println!("{}", potong::ringkas(&teks, 5));
}
```

**`tests/common/mod.rs`**

```rust,ignore
use std::process::{Command, Output};

/// Jalankan program sebenar yang baru dibina oleh Cargo.
pub fn jalankan(hujah: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_potong")).args(hujah).output().unwrap()
}
```

**`tests/cli.rs`**

```rust,ignore
mod common;

#[test]
fn library_dari_luar() {
    assert_eq!(potong::ringkas("beras", 5), "beras");
    assert_eq!(potong::ringkas("berasa", 5), "beras…");
}

#[test]
fn tanpa_hujah_keluar_dengan_kod_2() {
    let hasil = common::jalankan(&[]);
    assert_eq!(hasil.status.code(), Some(2));
    assert!(hasil.stdout.is_empty());
    assert!(String::from_utf8_lossy(&hasil.stderr).contains("guna:"));
}
```

`cargo test --test cli`:

```text
running 2 tests
test library_dari_luar ... ok
test tanpa_hujah_keluar_dengan_kod_2 ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

- **`tests/common/mod.rs`**, bukan `tests/common.rs`. Yang kedua dianggap fail ujian sendiri, dan muncul sebagai `running 0 tests`.
- **`CARGO_BIN_EXE_<nama>`** diisi oleh Cargo semasa compile. Anda menguji kod keluar dan stderr yang sebenar.
- **`#[cfg(test)]` dalam library tidak dilihat dari sini** ([Ralat 4](#ralat-4-pembantu-cfgtest-dipanggil-dari-tests)). Library itu dikompil seperti biasa.
- Kod dalam `main.rs` tidak boleh diimport. Pindahkan logik ke `lib.rs`: [Modules](modules_project_structure.md#bab-7-crate--library-vs-binary-).

---

# BAHAGIAN 8: Doc Tests 📖

Contoh dalam `///` dikompil dan dijalankan, setiap satu dalam prosesnya sendiri:

```rust
/// Denda dalam sen, daripada bilangan hari lewat.
///
/// ```
/// use perpustakaan::denda;
///
/// assert_eq!(denda("4")?, 80);
/// # Ok::<(), std::num::ParseIntError>(())
/// ```
///
/// Teks yang bukan nombor ialah ralat:
///
/// ```should_panic
/// perpustakaan::denda("empat").unwrap();
/// ```
///
/// Hari mesti teks:
///
/// ```compile_fail,E0308
/// perpustakaan::denda(4);
/// ```
pub fn denda(hari: &str) -> Result<u32, std::num::ParseIntError> {
    Ok(hari.parse::<u32>()? * 20)
}
```

```text
running 2 tests
test src\lib.rs - denda (line 12) - should panic ... ok
test src\lib.rs - denda (line 3) ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

(Contoh `compile_fail` berjalan dalam kumpulan berasingan di bawahnya, dan lulus juga.)

| Tulis | Kesan |
|---|---|
| ` ``` ` | compile dan jalankan |
| ` ```no_run ` | compile sahaja: rangkaian, fail, gelung selamanya |
| ` ```should_panic ` | mesti panic |
| ` ```compile_fail,E0308 ` | mesti gagal compile. Pada stable, kodnya **tidak** diperiksa: `E0277` di sini pun hijau |
| ` ```ignore ` | langsung tidak diperiksa. Pilihan terakhir |
| ` ```text ` | bukan Rust |
| baris yang bermula dengan `# ` | dijalankan, tetapi disembunyikan dalam dokumentasi |

Contoh itu perlu `use` nama crate anda, seperti pengguna sebenar ([Ralat 5](#ralat-5-doc-test-tanpa-use)). Doc test hanya untuk library, dan `cargo test --all-targets` melangkaunya: [Cargo](cargo.md#doc-tests).

---

# BAHAGIAN 9: Mocking & Test Doubles 🎭

Ujian tidak patut menghantar emel sebenar, atau menunggu hari Isnin. Kod yang boleh diuji **menerima** dunia luar sebagai hujah. Selalunya, closure sudah cukup:

```rust
use std::time::{Duration, SystemTime};

/// Cuba sehingga 3 kali. Pulangkan nombor rujukan, atau ralat terakhir.
pub fn bayar(
    sen: u32,
    mut caj: impl FnMut(u32) -> Result<String, String>,
) -> Result<String, String> {
    let mut hasil = caj(sen);
    for _ in 0..2 {
        if hasil.is_ok() {
            break;
        }
        hasil = caj(sen);
    }
    hasil
}

/// Kod OTP sah selama 5 minit.
pub fn otp_sah(dicipta: SystemTime, sekarang: SystemTime) -> bool {
    sekarang.duration_since(dicipta).is_ok_and(|umur| umur <= Duration::from_secs(300))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn berhenti_selepas_berjaya() {
        let mut panggilan = Vec::new();
        let mut jawapan = [Err("sibuk".into()), Ok("RUJ-7".into())].into_iter();

        let hasil = bayar(500, |sen| {
            panggilan.push(sen);
            jawapan.next().expect("dipanggil terlalu banyak kali")
        });

        assert_eq!(hasil, Ok("RUJ-7".into()));
        assert_eq!(panggilan, [500, 500]);
    }

    #[test]
    fn menyerah_selepas_tiga_kali() {
        let mut kali = 0;
        let hasil = bayar(500, |_| {
            kali += 1;
            Err(format!("gagal {kali}"))
        });
        assert_eq!(hasil, Err("gagal 3".into()));
    }

    #[test]
    fn otp_tamat_selepas_lima_minit() {
        let dicipta = SystemTime::UNIX_EPOCH;
        assert!(otp_sah(dicipta, dicipta + Duration::from_secs(300)));
        assert!(!otp_sah(dicipta, dicipta + Duration::from_secs(301)));
    }
}
```

```text
running 3 tests
test tests::berhenti_selepas_berjaya ... ok
test tests::menyerah_selepas_tiga_kali ... ok
test tests::otp_tamat_selepas_lima_minit ... ok

test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

`otp_sah` menerima `sekarang`. Program sebenar memberi `SystemTime::now()`. Ujian memberi apa sahaja, dan tidak pernah tidur.

| Nama | Buat apa | Contoh di atas |
|---|---|---|
| *stub* | memberi jawapan tetap | `Err("gagal …")` |
| *spy* | mengingati bagaimana ia dipanggil | `panggilan` |
| *fake* | versi kecil yang benar-benar berfungsi | `HashMap` sebagai pangkalan data |
| *mock* | gagal sendiri jika jangkaan tidak dipenuhi | `mockall`, di bawah |

Apabila ada beberapa method yang berkaitan, guna trait: `struct Servis<R: Repositori>`. Lihat [makmal](#-makmal-perpustakaan-yang-sentiasa-hijau) dan [CRUD Diuji Tanpa MySQL](crud.md#-makmal-crud-diuji-tanpa-mysql).

## Dengan Crate `mockall`

`cargo add --dev mockall`. Ia menjana `MockPos` daripada trait:

```rust
#[cfg_attr(test, mockall::automock)]
pub trait Pos {
    fn hantar(&self, kepada: &str) -> bool;
}

pub fn alukan(pos: &impl Pos, emel: &str) -> bool {
    emel.contains('@') && pos.hantar(emel)
}

#[cfg(test)]
mod tests {
    use super::*;
    use mockall::predicate::eq;

    #[test]
    fn emel_dihantar_sekali() {
        let mut pos = MockPos::new();
        pos.expect_hantar().with(eq("a@example.com")).times(1).return_const(true);
        assert!(alukan(&pos, "a@example.com"));
    }

    #[test]
    fn alamat_rosak_tidak_dihantar() {
        let mut pos = MockPos::new();
        pos.expect_hantar().times(0);
        assert!(!alukan(&pos, "bukan emel"));
    }
}
```

```text
running 2 tests
test tests::alamat_rosak_tidak_dihantar ... ok
test tests::emel_dihantar_sekali ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Jangkaan `times(1)` disemak apabila mock itu di-drop. Berhati-hati: ujian yang menyenaraikan setiap panggilan mengikat kod kepada **cara** ia dibuat. Refactor yang betul pun menjadi merah. Periksa hasil dahulu, dan panggilan hanya apabila panggilan itu sendiri hasilnya (emel, bayaran).

---

# BAHAGIAN 10: Ujian untuk Ujian Anda 🔬

## Rosakkan Kod dengan Sengaja

Itulah butang "uji" pada pengesan asap. Ubah **satu** benda dalam kod, jalankan `cargo test`, dan pulihkan:

| Ubah | Jika masih hijau, anda tiada ujian untuk… |
|---|---|
| `>` ↔ `>=` | sempadan |
| `+` → `-`, `&&` → `\|\|` | gabungan syarat |
| nilai tetap: `800` → `801` | nilai sebenar |
| buang satu baris | kesan baris itu |
| `Err(A)` → `Err(B)` | sebab ralat |
| badan fungsi → nilai lalai | fungsi itu langsung |

Setiap perubahan itu dipanggil **mutan**. Mutan yang terselamat menunjukkan baris yang boleh rosak tanpa sesiapa tahu. Alat seperti `cargo-mutants` membuatnya secara automatik (tidak diuji dalam buku ini).

Liputan kod (*coverage*) tidak menjawab soalan ini. Dalam senario kita, **setiap baris** `penghantaran` dijalankan oleh ujian. Tiada satu pun ujian melihat sempadannya.

## Periksa Sifat, Bukan Contoh

Anda memilih contoh yang anda terfikir. Bug tinggal dalam contoh yang anda tidak terfikir. `proptest` mencipta input rawak, dan anda menulis apa yang **sentiasa** benar:

```rust
/// Paling banyak `had` aksara dari permulaan teks.
pub fn awal(teks: &str, had: usize) -> &str {
    match teks.char_indices().nth(had) {
        Some((i, _)) => &teks[..i],
        None => teks,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    proptest! {
        #[test]
        fn awal_yang_betul(teks in ".{0,20}", had in 0usize..25) {
            let hasil = awal(&teks, had);
            prop_assert!(teks.starts_with(hasil));
            prop_assert_eq!(hasil.chars().count(), had.min(teks.chars().count()));
        }
    }
}
```

```text
running 1 test
test tests::awal_yang_betul ... ok

test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Satu ujian, 256 kes setiap larian. Ganti badannya dengan `&teks[..had.min(teks.len())]`, dan `proptest` menemui aksara berbilang bait yang memecahkannya. Ia kemudian mengecilkan kes itu, dan menyimpannya dalam `proptest-regressions/`. Commit folder itu.

Sifat yang baik: pergi dan balik (`baca(tulis(x)) == x`), jumlah yang kekal, hasil yang tersusun, sama dengan versi mudah yang perlahan.

## TDD: Merah, Hijau, Kemas

1. **Merah.** Tulis ujian. Lihat ia gagal, **dengan mesej yang anda jangka**.
2. **Hijau.** Kod paling mudah yang meluluskannya.
3. **Kemas.** Ubah struktur. Ujian kekal hijau.

Langkah 1 bukan upacara. Ia satu-satunya masa anda pasti ujian itu boleh merah. Jika anda menulis ujian selepas kod, rosakkan kod itu sebentar untuk mendapat bukti yang sama.

---

# 🔬 Di Bawah Tabir

**`cargo test` membina program lain.** `rustc --test` menghidupkan `cfg(test)`, mengumpul setiap `#[test]`, dan menulis `main` untuk anda. Bagi module dengan empat ujian (kembangan sebenar, dipendekkan):

```text
pub static a: test::TestDescAndFn = … name: "tests::a", should_panic: No, testfn: || assert_test_result(a()) …

#[rustc_main]
pub fn main() -> test::ExitCode {
    test::test_main_env_args(&[&a, &b, &c, &d])
}
```

Jadi ujian ialah satu **senarai**, dan hasilnya fail `.exe` biasa. Itulah yang ditunjukkan oleh baris `Running unittests src\lib.rs (…)`. Anda boleh menjalankan fail itu terus, dengan `--list` atau nama ujian. Setiap fail dalam `tests/` pula menjadi satu lagi program, dengan `main` sendiri.

**Setiap ujian mendapat thread sendiri.** Panic berhenti di situ, dan harness mencatat `FAILED`. Sebab itu ujian lain diteruskan. Selepas semuanya selesai, satu kegagalan sudah cukup untuk kod keluar 101, dan itulah yang dibaca oleh CI.

**Output ditangkap di `println!`, bukan di terminal.**

```rust
#[cfg(test)]
mod tests {
    use std::io::Write;

    #[test]
    fn mencetak() {
        println!("melalui println!");
        writeln!(std::io::stdout(), "terus ke stdout").unwrap();
    }
}
```

`cargo test -- --test-threads=1`:

```text
running 1 test
test tests::mencetak ... terus ke stdout
ok
```

Ujian itu lulus, jadi baris `println!` disimpan dan tidak ditunjukkan. `stdout()` menulis terus, dan menyelit di tengah laporan. Jika log aplikasi anda bersepah di tengah output ujian, inilah puncanya. `tracing-subscriber` menyediakan `with_test_writer()` untuk hal ini.

**Doc test: compile bersama, jalan berasingan.** Dalam edition 2024, rustdoc menggabungkan contoh-contoh menjadi satu program supaya compile lebih cepat (`merged doctests compilation took …`). Setiap contoh masih dijalankan dalam **proses** sendiri: dalam ujian kami, tiga contoh memberi tiga ID proses. Contoh yang tidak boleh digabungkan ditanda ` ```standalone_crate `.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Kelima-lima ini hanya muncul dengan `cargo test`. `cargo build` tidak melihatnya.

## Ralat 1: `assert_eq!` pada Jenis Sendiri

```rust,ignore
pub struct Hari(pub u32);

#[test]
fn sama() {
    assert_eq!(Hari(1), Hari(1));
}
```

```text
error[E0369]: binary operation `==` cannot be applied to type `Hari`
5 |     assert_eq!(Hari(1), Hari(1));
note: an implementation of `PartialEq` might be missing for `Hari`
error[E0277]: `Hari` doesn't implement `Debug`
```

**Kenapa:** `assert_eq!` perlu membandingkan (`PartialEq`), dan mencetak kedua-duanya jika gagal (`Debug`). **Betulkan:** `#[derive(Debug, PartialEq)]`. Untuk jenis yang bukan milik anda, bandingkan medannya, atau guna `matches!`.

## Ralat 2: `async fn` dengan `#[test]`

```rust,ignore
#[test]
async fn muat() {
    assert_eq!(1 + 1, 2);
}
```

```text
error: async functions cannot be used for tests
2 |   async fn muat() {
  |  _`async` because of this
```

**Kenapa:** `async fn` memulangkan future, dan tiada runtime untuk menjalankannya. **Betulkan:** `#[tokio::test]`.

## Ralat 3: `should_panic` yang Memulangkan `Result`

```rust,ignore
#[test]
#[should_panic]
fn ditolak() -> Result<(), String> {
    Err("had dilebihi".into())
}
```

```text
error: functions using `#[should_panic]` must return `()`
```

**Kenapa:** `Err` bukan panic, jadi maksudnya kabur. **Betulkan:** simpan hasilnya, dan bandingkan: `assert_eq!(f(), Err("had dilebihi".into()));`. Ini lebih tepat juga.

## Ralat 4: Pembantu `#[cfg(test)]` Dipanggil dari `tests/`

**`src/lib.rs`**

```rust,ignore
#[cfg(test)]
pub fn contoh() -> u32 {
    5
}
```

**`tests/luar.rs`**

```rust,ignore
use pembantu::contoh;

#[test]
fn guna() {
    assert_eq!(contoh(), 5);
}
```

```text
error[E0432]: unresolved import `pembantu::contoh`
  |            no `contoh` in the root
note: found an item that was configured out
1 | #[cfg(test)]
  |       ---- the item is gated here
```

**Kenapa:** `cfg(test)` hanya hidup semasa library itu sendiri diuji. Bagi `tests/`, library dikompil seperti untuk pengguna. **Betulkan:** letak pembantu itu dalam `tests/common/mod.rs`.

## Ralat 5: Doc Test Tanpa `use`

```rust,ignore
/// ```
/// assert_eq!(denda(4), 80);
/// ```
pub fn denda(hari: u32) -> u32 {
    hari * 20
}
```

```text
error[E0425]: cannot find function `denda` in this scope
2 | assert_eq!(denda(4), 80);
  |            ^^^^^ not found in this scope
Couldn't compile the test.
```

**Kenapa:** contoh itu ialah program lain. Ia tidak berada di dalam module anda. **Betulkan:** `use nama_crate::denda;`. Pembaca dokumentasi pun memerlukan baris itu.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …ujian bergantung pada ujian lain berjalan dahulu? | Tiada jaminan susunan. Ia berjalan serentak. |
| …saya mahu melihat `println!`? | Hanya ujian yang gagal menunjukkannya. `cargo test -- --nocapture` menunjukkan semua. |
| …`cargo test -- -v`? | `error: Unrecognized option: 'v'`. Selepas `--`, bendera itu milik program ujian, bukan Cargo. |
| …ujian membaca `data/contoh.csv`? | Folder kerjanya ialah punca package, tidak kira dari mana anda memanggil Cargo. |
| …ujian mengambil masa seminit? | `#[ignore = "lambat"]`, dan `cargo test -- --include-ignored` dalam CI. Tanpa langkah CI itu, ia tidak pernah berjalan. |
| …satu assertion gagal? | Ujian itu berhenti di situ. Ujian lain diteruskan. |
| …`#[bench]`? | Nightly sahaja. Folder `benches/` dengan `criterion` berjalan di stable: [Benchmarking](benchmarking.md). |

---

# 🏗️ Makmal: Perpustakaan yang Sentiasa Hijau

Kaunter pulangan perpustakaan ada lima fungsi dan lima ujian. Semuanya hijau. Ada **lima pepijat**, satu dalam setiap fungsi.

Makmal ini terbalik. Anda bukan mencari pepijat dengan membaca kod. Anda membaiki **ujian** sehingga pepijat itu tidak boleh bersembunyi.

## Kod Permulaan

`cargo new --lib pulangan`, kemudian ganti `src/lib.rs`:

```rust
//! Kaunter pulangan perpustakaan. Semua wang dalam sen.

#[derive(Debug, PartialEq)]
pub enum Ralat {
    Kosong,
    BukanNombor,
    TerlaluLama(u32),
}

#[derive(Debug, Clone, PartialEq)]
pub struct Peminjam {
    pub nama: String,
    pub emel: String,
    pub hari_lewat: u32,
}

/// Bilangan hari lewat daripada borang. Lebih daripada 365 hari: `TerlaluLama`.
pub fn baca_hari(teks: &str) -> Result<u32, Ralat> {
    let teks = teks.trim();
    if teks.is_empty() {
        return Err(Ralat::Kosong);
    }
    let hari = teks.parse::<u8>().map_err(|_| Ralat::BukanNombor)?.into();
    if hari > 365 {
        return Err(Ralat::TerlaluLama(hari));
    }
    Ok(hari)
}

/// Sehingga 3 hari lewat: percuma. Lebih daripada itu: 20 sen bagi setiap hari lewat,
/// termasuk tiga hari pertama.
pub fn denda(hari: u32) -> u32 {
    if hari < 3 { 0 } else { hari * 20 }
}

/// Yuran proses buku hilang: RM5.00.
const YURAN_PROSES: u32 = 50;

/// Bayaran buku hilang: harga buku campur yuran proses.
pub fn buku_hilang(harga: u32) -> u32 {
    harga + YURAN_PROSES
}

/// `n` peminjam yang paling lewat, yang paling lama dahulu.
pub fn paling_lewat(senarai: &[Peminjam], n: usize) -> Vec<Peminjam> {
    let mut susun = senarai.to_vec();
    susun.sort_by_key(|p| p.hari_lewat);
    susun.truncate(n);
    susun
}

pub trait Pos {
    fn hantar(&mut self, kepada: &str, mesej: &str) -> Result<(), String>;
}

/// Hantar peringatan ke emel setiap peminjam yang lewat. Pulangkan bilangan yang berjaya.
pub fn ingatkan(senarai: &[Peminjam], pos: &mut impl Pos) -> usize {
    senarai
        .iter()
        .filter(|p| p.hari_lewat > 0)
        .filter(|p| pos.hantar(&p.nama, &format!("Lewat {} hari", p.hari_lewat)).is_ok())
        .count()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn peminjam(nama: &str, hari_lewat: u32) -> Peminjam {
        Peminjam { nama: nama.into(), emel: format!("{nama}@example.com"), hari_lewat }
    }

    #[test]
    fn hari_terlalu_lama_ditolak() {
        assert!(baca_hari("400").is_err());
    }

    #[test]
    fn denda_selepas_tempoh_percuma() {
        assert_eq!(denda(1), 0);
        assert_eq!(denda(10), 200);
    }

    #[test]
    fn buku_hilang_campur_yuran() {
        assert_eq!(buku_hilang(3000), 3000 + YURAN_PROSES);
    }

    #[test]
    fn paling_lewat_di_atas() {
        let senarai = [peminjam("aina", 9), peminjam("badrul", 2), peminjam("chong", 30)];
        let atas = paling_lewat(&senarai, 1);
        for dua in atas.windows(2) {
            assert!(dua[0].hari_lewat >= dua[1].hari_lewat);
        }
    }

    struct PosPalsu;

    impl Pos for PosPalsu {
        fn hantar(&mut self, _kepada: &str, _mesej: &str) -> Result<(), String> {
            Ok(())
        }
    }

    #[test]
    fn yang_lewat_diingatkan() {
        let senarai = [peminjam("aina", 9), peminjam("badrul", 0)];
        assert_eq!(ingatkan(&senarai, &mut PosPalsu), 1);
    }
}
```

`cargo test`:

```text
running 5 tests
test tests::buku_hilang_campur_yuran ... ok
test tests::denda_selepas_tempoh_percuma ... ok
test tests::hari_terlalu_lama_ditolak ... ok
test tests::paling_lewat_di_atas ... ok
test tests::yang_lewat_diingatkan ... ok
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Di bawahnya, Cargo juga mencetak `Doc-tests pulangan` dengan `running 0 tests`. Kali ini itu memang betul: crate ini belum ada doc test.

## Langkah 1: Hijau → Merah

Ubah **ujian sahaja**. Jangan sentuh kod di atas `#[cfg(test)]`, walaupun anda sudah nampak pepijatnya. Kebenaran ialah ulasan `///`.

1. **`hari_terlalu_lama_ditolak`**: ditolak atas sebab apa?
2. **`denda_selepas_tempoh_percuma`**: di mana sempadannya?
3. **`buku_hilang_campur_yuran`**: jangkaan itu datang dari mana?
4. **`paling_lewat_di_atas`**: berapa kali gelung itu berpusing?
5. **`yang_lewat_diingatkan`**: surat itu sampai kepada siapa?

**Output yang dijangka:** kelima-limanya merah.

```text
running 5 tests
test tests::buku_hilang_campur_yuran ... FAILED
test tests::denda_selepas_tempoh_percuma ... FAILED
test tests::hari_terlalu_lama_ditolak ... FAILED
test tests::paling_lewat_di_atas ... FAILED
test tests::yang_lewat_diingatkan ... FAILED
test result: FAILED. 0 passed; 5 failed; 0 ignored; 0 measured; 0 filtered out
```

## Langkah 2: Merah → Hijau

Sekarang betulkan **kod sahaja**, satu fungsi pada satu masa. Setiap pembaikan patut menghijaukan tepat satu ujian. Akhirnya:

```text
running 5 tests
test tests::buku_hilang_campur_yuran ... ok
test tests::denda_selepas_tempoh_percuma ... ok
test tests::hari_terlalu_lama_ditolak ... ok
test tests::paling_lewat_di_atas ... ok
test tests::yang_lewat_diingatkan ... ok
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Output yang sama seperti permulaan. Itulah maksud makmal ini: warna sahaja tidak menceritakan apa-apa.

## Langkah 3: Tekan Butang Uji

Buat setiap perubahan ini pada kod yang sudah betul, satu demi satu, dan pulihkan. Ujian anda mesti merah setiap kali:

| Tukar | Kepada |
|---|---|
| `hari > 365` | `hari >= 365` |
| `hari * 20` | `(hari - 3) * 20` |
| `susun.truncate(n);` | *(buang baris itu)* |
| `hari_lewat > 0` | `hari_lewat > 1` |
| `.is_ok())` | `.is_err())` |

<details>
<summary>💡 Petunjuk 1 — hari</summary>

[Bahagian 5](#bahagian-5-test-dengan-error-result-): bandingkan varian. Uji kedua-dua belah sempadan: nilai terakhir yang diterima, dan yang pertama ditolak.
</details>

<details>
<summary>💡 Petunjuk 2 — denda</summary>

"Sehingga 3 hari" bermaksud hari ke-3 masih percuma. Hari 1 dan 10 berada jauh dari sempadan itu.
</details>

<details>
<summary>💡 Petunjuk 3 — buku hilang</summary>

Jika `YURAN_PROSES` salah, jangkaan anda salah dengan cara yang sama. Kira RM30 + RM5 dengan tangan.
</details>

<details>
<summary>💡 Petunjuk 4 — paling lewat</summary>

`windows(2)` pada senarai satu elemen tidak memberi apa-apa. Bandingkan keseluruhan hasil dengan `assert_eq!`.
</details>

<details>
<summary>💡 Petunjuk 5 — pos</summary>

`PosPalsu` membuang kedua-dua hujahnya. Beri ia `Vec<(String, String)>`. Kemudian buat ia menolak satu alamat: apa yang patut dikira?
</details>

<details>
<summary>✅ Penyelesaian</summary>

**Ujian** (`peminjam` kekal):

```rust,ignore
#[test]
fn hari_terlalu_lama_ditolak() {
    assert_eq!(baca_hari("365"), Ok(365));
    assert_eq!(baca_hari("366"), Err(Ralat::TerlaluLama(366)));
}

#[test]
fn denda_selepas_tempoh_percuma() {
    assert_eq!(denda(3), 0); // hari percuma terakhir
    assert_eq!(denda(4), 80); // hari berbayar pertama
}

#[test]
fn buku_hilang_campur_yuran() {
    assert_eq!(buku_hilang(3000), 3500); // dikira dengan tangan: RM30 + RM5
}

#[test]
fn paling_lewat_di_atas() {
    let senarai = [peminjam("aina", 9), peminjam("badrul", 2), peminjam("chong", 30)];
    assert_eq!(paling_lewat(&senarai, 2), [peminjam("chong", 30), peminjam("aina", 9)]);
}

/// Mengingati setiap surat, dan menolak alamat yang mengandungi "rosak".
#[derive(Default)]
struct PosPalsu {
    surat: Vec<(String, String)>,
}

impl Pos for PosPalsu {
    fn hantar(&mut self, kepada: &str, mesej: &str) -> Result<(), String> {
        self.surat.push((kepada.into(), mesej.into()));
        if kepada.contains("rosak") { Err("alamat ditolak".into()) } else { Ok(()) }
    }
}

#[test]
fn yang_lewat_diingatkan() {
    let senarai = [peminjam("aina", 9), peminjam("badrul", 0), peminjam("chong", 1), peminjam("rosak", 4)];
    let mut pos = PosPalsu::default();

    let berjaya = ingatkan(&senarai, &mut pos);

    assert_eq!(berjaya, 2);
    assert_eq!(
        pos.surat,
        [
            ("aina@example.com".to_string(), "Lewat 9 hari".to_string()),
            ("chong@example.com".to_string(), "Lewat 1 hari".to_string()),
            ("rosak@example.com".to_string(), "Lewat 4 hari".to_string()),
        ]
    );
}
```

**Kod**, lima perubahan:

| Fungsi | Salah | Betul |
|---|---|---|
| `baca_hari` | `parse::<u8>().map_err(\|_\| Ralat::BukanNombor)?.into();` | `parse::<u32>().map_err(\|_\| Ralat::BukanNombor)?;` |
| `denda` | `if hari < 3 {` | `if hari <= 3 {` |
| `buku_hilang` | `YURAN_PROSES: u32 = 50;` | `YURAN_PROSES: u32 = 500;` |
| `paling_lewat` | `susun.sort_by_key(\|p\| p.hari_lewat);` | `susun.sort_by_key(\|p\| std::cmp::Reverse(p.hari_lewat));` |
| `ingatkan` | `pos.hantar(&p.nama,` | `pos.hantar(&p.emel,` |

**Kenapa begini:**

- **`baca_hari`** menggunakan `u8`, yang berhenti pada 255. `"400"` memang ditolak, sebagai `BukanNombor`. `"300"`, yang sah, turut ditolak. `is_err()` tidak dapat membezakannya.
- **Jangkaan ditulis sebagai nombor, bukan formula.** Ujian yang mengira jawapan dengan cara yang sama seperti kod hanya membuktikan kod itu sama dengan dirinya.
- **Dua surat berjaya dan satu ditolak.** Versi pertama penyelesaian ini ada satu berjaya dan satu ditolak. Mutan `.is_ok()` → `.is_err()` terselamat, kerana kedua-duanya mengira 1. Mutasi menemui lubang dalam ujian **kami**.
- **Sekurang-kurangnya dua mutan masih hidup.** Buang `.trim()`, atau tukar `Ralat::Kosong` kepada `BukanNombor`: semua ujian kekal hijau. Itu Cabaran 1.
</details>

## 🏆 Cabaran

1. Bunuh dua mutan yang masih hidup itu. Berapa ujian yang anda perlukan?
2. Ubah lagi kod yang betul dengan cara anda sendiri. Cari satu mutan yang belum disebut di sini dan masih hidup.
3. Dua peminjam lewat 9 hari. Siapa dahulu? Tulis keputusan itu dalam `///`, kemudian dalam ujian.
4. Tulis `proptest` untuk `paling_lewat`: hasilnya tersusun, panjangnya `n` atau kurang, dan tiada peminjam yang tertinggal lebih lewat daripada yang dipilih.
5. Tambah doc test untuk `denda` yang menunjukkan hari ke-3 dan hari ke-4.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Satu. Teks yang hanya mengandungi ruang melalui kedua-dua baris itu:

```rust,ignore
#[test]
fn ruang_sahaja_dikira_kosong() {
    assert_eq!(baca_hari("  "), Err(Ralat::Kosong));
}
```

- Tanpa `.trim()`, `"  "` tidak kosong, jadi ia sampai ke `parse` dan menjadi `BukanNombor`. Merah.
- Dengan `Kosong` ditukar kepada `BukanNombor`, varian yang dibandingkan berbeza. Merah.

`baca_hari("")` hanya membunuh yang kedua, kerana teks kosong tidak memerlukan `trim`.

Masih ada satu lubang kecil: tukar `.trim()` kepada `.trim_start()`, dan ujian ini kekal hijau. `assert_eq!(baca_hari(" 7 "), Ok(7));` menutupnya.

</details>

<details><summary>Jawapan 2</summary>

Satu yang kami temui: ganti `hari * 20` dengan `80`. Semua ujian kekal hijau, termasuk ujian dalam jawapan 1. Orang yang lewat 30 hari kini membayar 80 sen.

Puncanya ialah penyelesaian makmal itu sendiri. Ia menguji kedua-dua belah sempadan, `denda(3)` dan `denda(4)`, tetapi membuang `denda(10)`. Satu titik berbayar tidak dapat membezakan formula daripada nilai tetap. Kembalikan titik kedua:

```rust,ignore
    assert_eq!(denda(10), 200); // jauh dari sempadan: formula, bukan nilai tetap
```

Dua lagi yang hidup:

| Tukar | Kepada | Bunuh dengan |
|---|---|---|
| `map_err(\|_\| Ralat::BukanNombor)` | `map_err(\|_\| Ralat::Kosong)` | `assert_eq!(baca_hari("tiga"), Err(Ralat::BukanNombor));` |
| `hari_lewat > 0` | `hari_lewat != 0` | tidak boleh dibunuh |

Yang terakhir ialah *mutan setara*. `hari_lewat` ialah `u32`, jadi kedua-dua syarat itu sama untuk setiap nilai. Ia bukan lubang dalam ujian anda, dan anda boleh mengabaikannya.

</details>

<details><summary>Jawapan 3</summary>

Keputusan kami: ikut susunan asal senarai. Orang yang lebih awal dalam senarai tidak dianiaya oleh ejaan namanya, dan `sort_by_key` sudah melakukannya, kerana ia *stable*: item yang sama kuncinya tidak bertukar tempat.

```rust,ignore
/// `n` peminjam yang paling lewat, yang paling lama dahulu.
/// Jika sama lewat, yang lebih awal dalam `senarai` didahulukan.
```

```rust,ignore
#[test]
fn sama_lewat_ikut_susunan_asal() {
    let senarai = [peminjam("zaki", 9), peminjam("aina", 9), peminjam("mei", 9)];
    assert_eq!(paling_lewat(&senarai, 2), [peminjam("zaki", 9), peminjam("aina", 9)]);
}
```

Nama itu sengaja **tidak** mengikut abjad. Jika tidak, ujian ini juga lulus bagi kod yang menyusun mengikut nama.

Kodnya tidak berubah, tetapi janji itu kini boleh pecah dengan jelas. Contohnya, `sort_by_key(|p| p.hari_lewat)` diikuti `susun.reverse()` memberi susunan hari yang betul, tetapi menterbalikkan orang yang sama lewat. Ujian ini menangkapnya.

Had ujian ini: menukar `sort_by_key` kepada `sort_unstable_by_key` **tidak** menjadikannya merah. Bagi senarai pendek, kedua-duanya memberi hasil yang sama. Di komputer kami bezanya muncul pada 50 orang, tetapi belum pada 30. Untuk menangkapnya, uji senarai 100 orang dengan beberapa hari yang berulang.

</details>

<details><summary>Jawapan 4</summary>

`cargo add --dev proptest`, kemudian di dalam `mod tests`:

```rust,ignore
use proptest::prelude::*;

proptest! {
    #[test]
    fn paling_lewat_sentiasa_betul(hari in prop::collection::vec(0u32..6, 0..12), n in 0usize..15) {
        // nama unik, supaya setiap orang boleh dikenali
        let senarai: Vec<_> = hari.iter().enumerate().map(|(i, &h)| peminjam(&format!("p{i}"), h)).collect();

        let atas = paling_lewat(&senarai, n);

        prop_assert!(atas.windows(2).all(|dua| dua[0].hari_lewat >= dua[1].hari_lewat));
        prop_assert_eq!(atas.len(), n.min(senarai.len()));

        let tertinggal: Vec<_> = senarai.iter().filter(|p| !atas.contains(p)).collect();
        let paling_kurang = atas.last().map_or(u32::MAX, |p| p.hari_lewat);
        prop_assert!(tertinggal.iter().all(|p| p.hari_lewat <= paling_kurang));
        prop_assert_eq!(tertinggal.len() + atas.len(), senarai.len());
    }
}
```

Dua perkara lebih ketat daripada soalan:

- **"`n` atau kurang" terlalu longgar.** Fungsi yang sentiasa memulangkan `vec![]` memenuhinya, dan memenuhi dua sifat yang lain juga. Panjang yang tepat ialah `n.min(senarai.len())`.
- **Baris terakhir** memastikan setiap orang dikira sekali. Tanpanya, fungsi yang mengulang orang paling lewat `n` kali akan lulus.

`0u32..6` sengaja sempit, supaya banyak orang mempunyai hari yang sama. Dengan julat `u32` penuh, kes seri hampir tidak pernah muncul.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
/// Sehingga 3 hari lewat: percuma. Lebih daripada itu: 20 sen bagi setiap hari lewat,
/// termasuk tiga hari pertama.
///
/// ```
/// use pulangan::denda;
///
/// assert_eq!(denda(3), 0);  // hari terakhir yang percuma
/// assert_eq!(denda(4), 80); // 4 hari × 20 sen, bukan 1 hari
/// ```
pub fn denda(hari: u32) -> u32 {
```

```text
   Doc-tests pulangan
running 1 test
test src\lib.rs - denda (line 33) ... ok
```

"Termasuk tiga hari pertama" mudah disalah baca. Nombor 80 menjelaskannya, dan `cargo test` memastikan ia kekal benar. Ingat bahawa `cargo test --all-targets` [melangkau doc test](#bahagian-8-doc-tests-).

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `assert_eq!(cukai(10_000), 10_000 * KADAR / 100);`. Apa masalahnya?

- A) Tiada  B) Jangkaan patut di sebelah kiri  C) `KADAR` yang salah tidak dikesan  D) Perlu `f64`

<details><summary>Jawapan</summary>

**C.** Kod dan ujian menggunakan nilai yang sama. Tulis `600`, dan ulasan "6% daripada RM100". Susunan kiri dan kanan hanyalah gaya.
</details>

**2. Ramal output.** Berapa yang lulus?

```rust
pub fn bahagi(a: i32, b: i32) -> i32 {
    a / b
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[should_panic(expected = "divide by zero")]
    fn a() {
        bahagi(1, 0);
    }

    #[test]
    #[should_panic(expected = "zero")]
    fn b() {
        bahagi(0, 1);
    }

    #[test]
    fn c() {
        assert_eq!(bahagi(7, 2), 3);
    }
}
```

<details><summary>Jawapan</summary>

Dua: `a` dan `c`. `b` tidak panic langsung, jadi ia gagal: `test did not panic as expected`. Pembahagian integer membuang baki, jadi 7 / 2 ialah 3.
</details>

**3. Cari bug.** `#[test] fn t() { let p = "ujian.db"; cipta(p); assert!(kira(p) > 0); std::fs::remove_file(p).unwrap(); }`

<details><summary>Jawapan</summary>

Tiga. Nama tetap berlanggar dengan ujian lain. `remove_file` tidak berjalan jika assertion gagal, jadi larian seterusnya bermula dengan fail lama. Dan `> 0` terlalu longgar: berapa yang sebenarnya dijangka? Guna `tempfile::tempdir()` dan `assert_eq!`.
</details>

**4. Betulkan.** Ujian ini kadang-kadang gagal dalam CI: `tokio::spawn(kerja(tx)); sleep(Duration::from_millis(100)).await; assert!(rx.try_recv().is_ok());`

<details><summary>Jawapan</summary>

Ia berharap 100 ms cukup. Tunggu mesej itu sendiri: `assert!(rx.recv().await.is_some())` untuk channel `mpsc` Tokio. Balut dengan `timeout` supaya kegagalan tidak menjadi tergantung.
</details>

**5. Terangkan.** Rakan anda bangga dengan liputan 100%. Kenapa itu belum cukup?

<details><summary>Jawapan</summary>

Liputan mengira baris yang **dijalankan**, bukan baris yang **diperiksa**. Kekalkan setiap panggilan tetapi buang semua semakannya, dan liputannya masih 100%. Liputan rendah menunjukkan apa yang pasti belum diuji. Liputan tinggi tidak membuktikan sebaliknya.
</details>

**6. Senario.** Anda menerima projek tanpa ujian, dan perlu mengubah satu fungsi 200 baris. Dari mana bermula?

<details><summary>Jawapan</summary>

Tulis ujian yang merekodkan kelakuan **sekarang**, termasuk yang pelik, melalui antara muka luarnya. Rosakkan fungsi itu sebentar untuk memastikan ujian itu merah. Baru ubah. Jika anda jumpa pepijat lama, betulkan dalam commit yang berasingan.
</details>

---

# 📌 Intipati

- Ujian hijau hanya bernilai jika ia boleh merah. Buktikan: rosakkan kod sebentar.
- Uji **kedua-dua belah** sempadan.
- Tulis jangkaan sebagai nilai, bukan sebagai formula yang sama.
- Bandingkan varian ralat. `should_panic` perlu `expected`.
- Ujian berkongsi satu proses. Jangan kongsi `static`, fail, atau env.
- Terima jam, emel dan rangkaian sebagai hujah.
- Baca bilangan ujian, bukan hanya warnanya.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Benchmarking](benchmarking.md) | **Seterusnya:** kod itu betul. Adakah ia laju? |
| [Debugging](debugging_guide.md) | Menukar aduan kepada ujian yang gagal |
| [Cargo](cargo.md) | Apa yang dijalankan oleh setiap bentuk `cargo test` |
| [Drop & Lifecycle](drop_lifecycle.md) | Pembersihan yang berjalan walaupun ujian panic |
| [Async Rust Guide](async_rust_guide.md) | Mock async, jam palsu, runtime multi-thread |
| [CRUD](crud.md) | Fake repository untuk aplikasi web |

---

# 📋 Rujukan Pantas: Ujian

| Mahu | Tulis |
|---|---|
| ujian biasa | `#[test] fn nama_yang_jelas() { … }` |
| nilai | `assert_eq!(hasil, jangkaan, "untuk {kes:?}")` |
| corak | `assert!(matches!(x, Err(Ralat::Had(_))), "dapat {x:?}")` |
| panic | `#[should_panic(expected = "sebahagian mesej")]` |
| persediaan dengan `?` | `fn t() -> Result<(), Box<dyn Error>>` |
| pembantu yang menunjuk baris pemanggil | `#[track_caller] fn semak(…)` |
| variasi satu medan | `Pekerja { aktif: false, ..contoh() }` |
| folder sementara | `let d = tempfile::tempdir()?;` |
| async | `#[tokio::test]`, dengan `start_paused = true` untuk masa |
| program sebenar | `Command::new(env!("CARGO_BIN_EXE_nama"))` |
| lambat | `#[ignore = "sebab"]`, dan `--include-ignored` dalam CI |
| satu ujian tepat | `cargo test tests::nama -- --exact` |

---

*Pelanggan RM100.00 mendapat penghantaran percumanya. Bulan depan seseorang menukar `>=` kembali kepada `>`, dan kali ini CI yang mengadu.* 🦀
