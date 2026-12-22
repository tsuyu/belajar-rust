# ☢️ Unsafe Rust: Janji yang Anda Pegang Sendiri

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Smart Pointers](smart_pointers.md), [References & Lifetimes](references_lifetimes.md)
>
> 🎯 **Anda akan boleh:**
> - nyatakan lima perkara yang dibuka oleh `unsafe`, dan apa yang masih diperiksa
> - guna raw pointer, `NonNull` dan `Box::into_raw` tanpa kebocoran
> - bezakan panic dengan *undefined behavior*, dan kesan UB dengan Miri
> - tulis kontrak `# Safety` dan sebab `// SAFETY:`
> - balut kod unsafe dalam API yang tidak boleh disalahguna
> - panggil C, dan dipanggil oleh PHP, melalui FFI
> - ganti `static mut` dengan atomic, `LazyLock` atau `Mutex`
> - baca dan betulkan 5 ralat `unsafe`
> - pilih alternatif selamat sebelum menulis `unsafe`
>
> ➡️ **Seterusnya:** [Multithreading](multithreading.md) · 🔗 **Berkaitan:** [Data Race Detection](data_race_detection.md), [Type Conversions](type_conversions.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `unsafe`: raw pointer, *undefined behavior*, kontrak keselamatan, FFI, `static mut`, dan cara membungkus semuanya supaya orang lain tidak perlu menulis `unsafe`.
> Data race dan alat mengesannya → [Data Race](data_race_detection.md). `Cell`, `RefCell` dan `Mutex` siap pakai → [Interior Mutability](interior_mutability.md).
>
> Output daripada rustc 1.100.1, edition 2024, Windows 64-bit. Output Miri daripada nightly 1.103.0 (2026-12-21). Ralat ialah petikan. Hasil kod yang mengandungi *undefined behavior* **bukan janji**: PC, versi atau tetapan lain boleh memberi jawapan lain.

---

## 🎬 Senario: Wang yang Muncul Sendiri

Fungsi ini memindahkan wang antara dua akaun dalam satu senarai. Borrow checker enggan memberi dua `&mut` daripada senarai yang sama, jadi pengaturcaranya menggunakan `unsafe`. Indeksnya disemak dengan teliti:

```rust
struct Akaun {
    baki: i64,
    had: i64,
}

#[inline(never)]
fn pindah(dari: &mut Akaun, ke: &mut Akaun, sen: i64) -> bool {
    if dari.baki < sen || ke.baki + sen > ke.had {
        return false;
    }
    dari.baki -= sen;
    ke.baki += sen;
    true
}

/// Pindahkan `sen` antara dua akaun dalam senarai.
fn pindah_indeks(akaun: &mut [Akaun], dari: usize, ke: usize, sen: i64) -> bool {
    assert!(dari < akaun.len() && ke < akaun.len());
    let p = akaun.as_mut_ptr();
    // "Indeks sudah disemak, jadi ini selamat."
    unsafe { pindah(&mut *p.add(dari), &mut *p.add(ke), sen) }
}

fn main() {
    let mut akaun = [Akaun { baki: 1_000, had: 5_000 }, Akaun { baki: 500, had: 5_000 }];
    pindah_indeks(&mut akaun, 0, 0, 100); // akaun 0 kepada akaun 0
    println!("{} {}", akaun[0].baki, akaun[1].baki);
}
```

Seorang pengguna memindahkan RM1 kepada **dirinya sendiri**. Dengan `cargo run`:

```text
1000 500
```

Betul. Semua ujian lulus. Kemudian program itu dihantar ke server dengan `cargo run --release`:

```text
1100 500
```

Baki bertambah 100 sen. Kod yang sama, input yang sama, tanpa ralat dan tanpa amaran.

`&mut` ialah janji: "tiada orang lain melihat data ini". Compiler mempercayainya. Dalam release, ia membaca kedua-dua baki **dahulu**, dan menulisnya kemudian, kerana dua `&mut` tidak mungkin menunjuk ke tempat yang sama. `unsafe` membenarkan pengaturcara itu memecahkan janji tersebut.

Perhatikan siapa yang salah. `main` tidak menulis `unsafe` langsung. Ia memanggil fungsi yang **mendakwa** dirinya selamat.

(`#[inline(never)]` menjadikan `pindah` kecil ini berkelakuan seperti fungsi besar yang dikompil berasingan. Tanpanya, contoh ini kebetulan memberi jawapan yang betul. "Kebetulan" ialah masalahnya.)

## 🤔 Fikir Dulu

1. Di dalam blok `unsafe`, adakah borrow checker dimatikan?
2. Program membaca `null`. Adakah ia pasti crash?
3. Kod `unsafe` anda lulus semua ujian. Apa yang sudah terbukti?

<details>
<summary>💡 Jawapan</summary>

1. Tidak. [Bab 1](#bab-1-lima-kuasa-bukan-semua-kuasa-).
2. Tidak. Dalam satu ujian release kami, ia mencetak `0`. [Bab 3](#bab-3-undefined-behavior-dan-miri-).
3. Bahawa ia memberi jawapan yang betul, pada PC itu, dengan versi compiler itu. Senario tadi pun lulus.
</details>

## 🗺️ Visual: Siapa Memegang Janji

```text
        Rust biasa                             unsafe
 ┌─────────────────────────┐        ┌─────────────────────────────┐
 │ Compiler: "Saya semak." │        │ Compiler: "Saya percaya."   │
 │                         │        │ Anda: "Saya sudah semak."   │
 │ salah ──► ralat compile │        │ salah ──► APA-APA SAHAJA    │
 └─────────────────────────┘        └─────────────────────────────┘

 Peraturannya SAMA di kedua-dua belah. Yang bertukar hanyalah siapa yang menyemak.
```

## 🩺 Analogi: Borang Persetujuan

| Di hospital | Dalam Rust |
|---|---|
| Doktor menerangkan risiko, dan anda menandatangani | `unsafe { … }` |
| Senarai syarat: "sudah berpuasa 8 jam" | bahagian `# Safety` dalam dokumentasi |
| Nota "disahkan berpuasa, jam 7 pagi" | ulasan `// SAFETY:` |
| Menandatangani tidak menghapuskan risiko | `unsafe` tidak menjadikan kod itu betul |
| Pelawat tidak perlu menandatangani apa-apa | pengguna API selamat anda |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1–2 | Apa yang dibuka oleh `unsafe`, dan apa itu raw pointer? |
| 3 | Apa berlaku apabila janji dipecahkan, dan bagaimana mengesannya? |
| 4–5 | Bagaimana menulis janji, dan menyembunyikannya di belakang API selamat? |
| 6 | Memanggil C, dan dipanggil oleh PHP |
| 7–9 | `static mut`, unsafe trait, `transmute`, `union` |
| 10 | Adakah anda benar-benar memerlukannya? |

---

# BAB 1: Lima Kuasa, Bukan Semua Kuasa 🔓

`unsafe` membenarkan lima perkara tambahan:

| Kuasa | Bab |
|---|---|
| Dereference raw pointer: `*p` | 2 |
| Memanggil `unsafe fn` (termasuk kebanyakan fungsi C) | 4, 6 |
| Membaca atau menulis `static mut` | 7 |
| Membaca medan `union` | 9 |
| Menulis `unsafe impl` untuk unsafe trait (di luar blok) | 8 |

Itu sahaja kuasanya. (Edition 2024 juga menggunakan perkataan ini pada dua deklarasi, `unsafe extern` dan `#[unsafe(no_mangle)]`: [Bab 6](#bab-6-ffi-bercakap-dengan-c-dan-php-).) Selebihnya masih diperiksa:

```rust,compile_fail,E0499
fn main() {
    let mut v = vec![1];
    unsafe {
        let a = &mut v;
        let b = &mut v;
        a.push(2);
        b.push(3);
    }
}
```

```text
warning: unnecessary `unsafe` block
 --> src/main.rs:3:5
  |
3 |     unsafe {
  |     ^^^^^^ unnecessary `unsafe` block
error[E0499]: cannot borrow `v` as mutable more than once at a time
 --> src/main.rs:5:17
  |
4 |         let a = &mut v;
  |                 ------ first mutable borrow occurs here
5 |         let b = &mut v;
  |                 ^^^^^^ second mutable borrow occurs here
6 |         a.push(2);
  |         - first borrow later used here
```

Jenis, pemilikan, borrow, dan semakan sempadan `v[i]` tidak berubah. Compiler juga memberitahu bahawa blok itu tidak perlu. **`unsafe` bukan cara mendiamkan borrow checker.** Dalam senario, `&mut *p` berjaya kerana ia datang daripada raw pointer, dan raw pointer tidak dijejaki.

---

# BAB 2: Raw Pointer 🎯

| | `&T` / `&mut T` | `*const T` / `*mut T` |
|---|---|---|
| Boleh null | tidak | ya |
| Boleh menunjuk ke memori yang sudah mati | tidak | ya |
| Ada lifetime | ya | tidak |
| Beberapa penunjuk yang menulis | tidak | dibenarkan |
| Membersihkan memori secara automatik | tidak berkenaan | tidak |
| Boleh dihantar ke thread lain | bergantung pada `T` | tidak, secara lalai |

**Mencipta raw pointer adalah selamat. Menggunakannya tidak.**

```rust
fn main() {
    let mut stok = [10, 20, 30];

    let p = stok.as_mut_ptr(); // selamat: hanya alamat
    // SAFETY: `stok` ada 3 unsur, dan indeks 1 dan 2 berada di dalamnya.
    unsafe {
        *p.add(1) += 5;
        println!("{} {}", *p.add(1), p.add(2).read());
    }

    let x = 7;
    let q = &raw const x; // tanpa mencipta rujukan
    println!("{} {:?}", q.is_null(), stok);
}
```

```text
25 30
false [10, 25, 30]
```

- `p.add(1)` bergerak satu **unsur**, bukan satu bait. Hasilnya mesti kekal dalam memori yang sama.
- `&raw const x` dan `&raw mut x` mencipta raw pointer terus. Anda akan melihat `addr_of!` dalam kod lama.
- Untuk medan struct, `NonNull<T>` ialah `*mut T` yang berjanji tidak null. `Option<NonNull<T>>` sama saiznya dengan satu penunjuk.

## Memberi dan Mengambil Semula Pemilikan

Raw pointer tidak memadam apa-apa. Jika anda mengambil memori keluar daripada `Box`, anda mesti memulangkannya:

```rust
struct Fail(&'static str);

impl Drop for Fail {
    fn drop(&mut self) {
        println!("tutup {}", self.0);
    }
}

fn main() {
    let p = Box::into_raw(Box::new(Fail("a.txt"))); // kini tanggungjawab anda
    println!("masih terbuka");
    // SAFETY: `p` datang daripada `Box::into_raw`, dan ini satu-satunya `from_raw`.
    drop(unsafe { Box::from_raw(p) });
}
```

```text
masih terbuka
tutup a.txt
```

Terlupa `from_raw`: bocor. Bocor membazir, tetapi ia **bukan** *undefined behavior*. Memanggilnya dua kali: memori dibebaskan dua kali, dan itu UB. Pasangan "ambil, dan pulangkan tepat sekali" ini ialah kerja untuk [`Drop`](drop_lifecycle.md).

---

# BAB 3: Undefined Behavior dan Miri 💥

*Undefined behavior* (UB) bermaksud program itu tidak lagi mempunyai maksud. Compiler menganggap ia **tidak akan berlaku**, dan menyusun kod berdasarkan anggapan itu. Ini berbeza daripada panic:

| | Panic | UB |
|---|---|---|
| Contoh | `v[99]` | `*v.as_ptr().add(99)` |
| Apa berlaku | berhenti, dengan mesej | tiada jaminan |
| Data anda | selamat | mungkin sudah rosak |
| Boleh berlaku dalam kod tanpa `unsafe`? | ya | hanya jika ada kod `unsafe` yang salah |

Kami menjalankan beberapa program kecil yang salah, pada PC yang sama:

| Kesilapan | `cargo run` | `cargo run --release` |
|---|---|---|
| Dua `&mut` ke tempat yang sama | jawapan betul | **jawapan salah** |
| Membaca penunjuk null | berhenti dengan mesej | mencetak `0`, atau mati |
| `get_unchecked` di luar julat | berhenti dengan mesej | mencetak sampah |
| Membaca pemboleh ubah yang sudah keluar skop | mencetak nilai lama | mencetak nilai lama |
| `Vec::set_len` tanpa mengisi | rosak kemudian | rosak kemudian |

Baris kedua bergantung pada apa yang compiler nampak. Apabila null itu jelas dalam kod, program mencetak `0`. Apabila kami menyembunyikannya dengan `black_box`, program yang sama mati.

Baris keempat yang paling menakutkan. Ia "berfungsi" di kedua-dua tempat. Semakan dalam debug membantu, tetapi mesejnya sendiri menyatakan ia tidak boleh diharap.

## Yang Mesti Sentiasa Benar

- Penunjuk yang dibaca mesti sah, sejajar (*aligned*), dan menunjuk ke data yang **sudah diisi**.
- `&mut T` mesti satu-satunya jalan ke data itu selagi ia digunakan. Data di belakang `&T` tidak berubah, kecuali di dalam `UnsafeCell`.
- Nilai mesti sah bagi jenisnya: `bool` hanya 0 atau 1, `str` mesti UTF-8, rujukan tidak boleh null.
- Tiada data race.
- Memori dibebaskan sekali, dengan allocator dan saiz yang sama.

## Miri: Penyemak Janji

Miri menjalankan program anda langkah demi langkah, dan menyemak kebanyakan peraturan di atas:

```bash
rustup toolchain install nightly --component miri --component rust-src
cargo +nightly miri run
cargo +nightly miri test
```

Pada senario tadi, yang "betul" dalam debug:

```text
error: Undefined Behavior: trying to retag from <A> for Unique permission at alloc[0x0], but that tag does not exist in the borrow stack for this location
  --> src/main.rs:7:11
   |
 7 | fn pindah(dari: &mut Akaun, ke: &mut Akaun, sen: i64) -> bool {
   |           ^^^^ this error occurs as part of function-entry retag at alloc[0x0..0x10]
help: <A> was created by a SharedReadWrite retag at offsets [0x0..0x10]
  --> src/main.rs:21:21
   |
21 |     unsafe { pindah(&mut *p.add(dari), &mut *p.add(ke), sen) }
   |                     ^^^^^^^^^^^^^^^^^
help: <A> was later invalidated at offsets [0x0..0x10] by a Unique retag
  --> src/main.rs:21:40
   |
21 |     unsafe { pindah(&mut *p.add(dari), &mut *p.add(ke), sen) }
   |                                        ^^^^^^^^^^^^^^^
```

(Miri sebenar menulis nombor, contohnya `<281>` dan `alloc121`. Kami menggantikannya dengan `<A>` dan `alloc` supaya mudah dibaca.)

`<A>` ialah nama `&mut` yang pertama. `&mut` kedua membatalkannya, tepat seperti janji yang dipecahkan.

Had Miri:

- Ia hanya memeriksa laluan yang **dijalankan**. Ujian dengan `dari != ke` tidak akan menemui apa-apa.
- Ia tidak menyemak kandungan `str` semasa `String` dicipta. `from_utf8_unchecked` dengan bait yang salah, diikuti `.len()`, tidak diadu. Aduan muncul hanya apabila teks itu dibaca, contohnya dengan `chars()`.
- Ia jauh lebih perlahan daripada program biasa.
- Ia tidak boleh memanggil library C anda: `can't call foreign function`.
- Peraturannya untuk `&mut` (*Stacked Borrows*) masih eksperimen.

Tiada aduan daripada Miri bermaksud "tiada masalah ditemui", bukan "terbukti selamat".

---

# BAB 4: Kontrak: `unsafe fn` dan `// SAFETY:` 📝

Perkataan `unsafe` ada dua maksud yang bertentangan:

| Tulis | Maksud |
|---|---|
| `unsafe fn f()` | "Ada syarat. **Pemanggil** mesti memenuhinya." |
| `unsafe { f() }` | "Saya sudah membaca syaratnya, dan **saya** memenuhinya." |

```rust
/// Unsur pertama dan terakhir.
///
/// # Safety
///
/// `v` tidak boleh kosong.
unsafe fn hujung(v: &[i32]) -> (i32, i32) {
    // SAFETY: pemanggil berjanji `v` tidak kosong, jadi 0 dan `len - 1` berada dalam julat.
    unsafe { (*v.get_unchecked(0), *v.get_unchecked(v.len() - 1)) }
}

fn julat(v: &[i32]) -> Option<i32> {
    if v.is_empty() {
        return None;
    }
    // SAFETY: `v` tidak kosong, disemak di atas.
    let (awal, akhir) = unsafe { hujung(v) };
    Some(akhir - awal)
}

fn main() {
    println!("{:?} {:?}", julat(&[3, 8, 20]), julat(&[]));
}
```

```text
Some(17) None
```

- `# Safety` memberitahu pemanggil apa yang dijanjikan. `// SAFETY:` memberitahu pembaca **kenapa** janji itu dipenuhi di sini. "Ini selamat" bukan sebab.
- Dalam edition 2024, badan `unsafe fn` bukan blok `unsafe` secara automatik. Tanpa blok di dalamnya, compiler memberi amaran `unsafe_op_in_unsafe_fn`.
- Clippy boleh mewajibkan ulasan itu: `#![warn(clippy::undocumented_unsafe_blocks)]`.

(Di sini `v.first()` dan `v.last()` melakukan kerja yang sama tanpa `unsafe`. Contoh ini hanya untuk melihat bentuknya.)

Contoh sebenar daripada standard library ialah `String::from_utf8_unchecked`. Kontraknya: bait itu mesti UTF-8 yang sah.

```rust
fn heks(data: &[u8]) -> String {
    const DIGIT: &[u8; 16] = b"0123456789abcdef";
    let mut teks = Vec::with_capacity(data.len() * 2);
    for b in data {
        teks.push(DIGIT[usize::from(b >> 4)]);
        teks.push(DIGIT[usize::from(b & 0xf)]);
    }
    // SAFETY: setiap bait datang daripada `DIGIT`, iaitu ASCII. ASCII ialah UTF-8 yang sah.
    unsafe { String::from_utf8_unchecked(teks) }
}

fn main() {
    println!("{}", heks(&[0, 171, 255]));
}
```

```text
00abff
```

Jika janji itu palsu, `String` itu kelihatan biasa. Kerosakannya muncul kemudian, dalam `chars()` atau `find()`, jauh dari puncanya. Mulakan dengan `String::from_utf8(…)`, dan ukur sebelum menukarnya.

---

# BAB 5: API Selamat di Atas Kod Unsafe 🧱

Peraturannya satu ayat: **kod tanpa `unsafe` tidak boleh menyebabkan UB, walau apa pun yang dihantarnya.** Fungsi yang memenuhinya dipanggil *sound*. `pindah_indeks` dalam senario tidak *sound*.

Contoh yang *sound*: membelah satu slice kepada dua.

```rust
fn belah(v: &mut [i32], di: usize) -> (&mut [i32], &mut [i32]) {
    let panjang = v.len();
    assert!(di <= panjang);
    let p = v.as_mut_ptr();
    // SAFETY: `0..di` dan `di..panjang` berada di dalam `v`, dan tidak bertindih.
    // Lifetime hasilnya terikat kepada `v`, jadi pemanggil tidak boleh menyentuh `v` sementara itu.
    unsafe {
        (
            std::slice::from_raw_parts_mut(p, di),
            std::slice::from_raw_parts_mut(p.add(di), panjang - di),
        )
    }
}

fn main() {
    let mut v = [1, 2, 3, 4, 5];
    let (kiri, kanan) = belah(&mut v, 2);
    kiri[0] = 10;
    kanan[0] = 30;
    println!("{v:?}");
}
```

```text
[10, 2, 30, 4, 5]
```

Ini `split_at_mut` daripada standard library. Bandingkan dengan senario: kedua-duanya menyemak sempadan. Hanya yang ini memastikan **tiada pertindihan**. Pembaikan senario ialah:

```rust,ignore
fn pindah_indeks(akaun: &mut [Akaun], dari: usize, ke: usize, sen: i64) -> bool {
    match akaun.get_disjoint_mut([dari, ke]) {
        Ok([dari, ke]) => pindah(dari, ke, sen),
        Err(_) => false, // indeks di luar julat, atau sama
    }
}
```

Tiada `unsafe` langsung. Standard library sudah menulisnya.

## Sempadannya Ialah Module

`// SAFETY:` sering bergantung pada medan: "`len` tidak melebihi `cap`". Mana-mana kod yang boleh mengubah medan itu boleh memecahkannya, **walaupun kod itu tidak menulis `unsafe`**. Sebab itu:

- medan mesti private;
- semua kod dalam module yang sama perlu diperiksa, bukan hanya blok `unsafe`;
- module itu patut kecil.

`UnsafeCell` ialah contoh kecil yang baik. Ia satu-satunya jenis yang membenarkan perubahan di belakang `&`:

```rust
mod sel {
    use std::cell::UnsafeCell;

    pub struct Sel<T> {
        nilai: UnsafeCell<T>,
    }

    impl<T: Copy> Sel<T> {
        pub fn baharu(nilai: T) -> Self {
            Sel { nilai: UnsafeCell::new(nilai) }
        }

        pub fn baca(&self) -> T {
            // SAFETY: `UnsafeCell` bukan `Sync`, jadi hanya satu thread berada di sini.
            // Tiada method memberi rujukan ke dalam, jadi tiada rujukan yang boleh dilanggar.
            unsafe { *self.nilai.get() }
        }

        pub fn tulis(&self, nilai: T) {
            // SAFETY: seperti `baca`.
            unsafe { *self.nilai.get() = nilai }
        }
    }
}

fn main() {
    let s = sel::Sel::baharu(1);
    let (a, b) = (&s, &s);
    a.tulis(5);
    println!("{}", b.baca());
}
```

```text
5
```

Itulah asas `Cell`. Tambah satu method `pub fn pinjam(&self) -> &T`, dan kedua-dua ulasan `SAFETY` menjadi palsu, tanpa satu pun blok `unsafe` lama berubah.

## 🧠 Brain Teaser #1

Penimbal ini pernah menjadi contoh "pembungkus selamat" dalam buku ini. Ia menyemak null, menyemak kapasiti, dan ada `Drop`. Satu baris kod **selamat** masih boleh menyebabkan UB. Yang mana?

```rust
use std::alloc::{Layout, alloc, dealloc, handle_alloc_error};

pub struct Penimbal {
    p: *mut u8,
    len: usize,
    cap: usize,
}

impl Penimbal {
    pub fn baharu(cap: usize) -> Self {
        let layout = Layout::array::<u8>(cap).unwrap();
        let p = unsafe { alloc(layout) };
        if p.is_null() {
            handle_alloc_error(layout);
        }
        Penimbal { p, len: 0, cap }
    }

    pub fn tulis(&mut self, data: &[u8]) -> bool {
        if data.len() > self.cap - self.len {
            return false;
        }
        unsafe { std::ptr::copy_nonoverlapping(data.as_ptr(), self.p.add(self.len), data.len()) };
        self.len += data.len();
        true
    }

    pub fn baca(&self) -> &[u8] {
        unsafe { std::slice::from_raw_parts(self.p, self.len) }
    }
}

impl Drop for Penimbal {
    fn drop(&mut self) {
        if self.cap > 0 {
            unsafe { dealloc(self.p, Layout::array::<u8>(self.cap).unwrap()) };
        }
    }
}

fn main() {
    let mut p = Penimbal::baharu(16);
    println!("{} {:?}", p.tulis(b"teh"), p.baca());
}
```

<details>
<summary>👀 Jawapan</summary>

`Penimbal::baharu(0)`. Dokumentasi `alloc` mempunyai satu syarat dalam `# Safety`: saiz **tidak boleh sifar**. Miri menemuinya serta-merta:

```text
error: Undefined Behavior: creating allocation with size 0
```

`drop` sudah mengendalikan `cap == 0`. `baharu` terlupa. Pengarangnya memikirkan sifar, tetapi hanya sekali. Pembaikan yang lebih baik: `Vec<u8>`. Ia sudah menulis semua ini, tanpa `unsafe` daripada anda.
</details>

---

# BAB 6: FFI: Bercakap dengan C dan PHP 🌐

FFI (*foreign function interface*) ialah memanggil kod bahasa lain. Compiler tidak dapat membaca kod C, jadi ia mempercayai tandatangan yang anda tulis.

## Memanggil Fungsi C

```rust
use std::ffi::{CString, c_char, c_double};

unsafe extern "C" {
    safe fn sqrt(x: c_double) -> c_double; // sah untuk SEMUA nilai: boleh ditanda `safe`
    fn strlen(s: *const c_char) -> usize;
}

fn main() {
    let nama = CString::new("Kedai Ali").unwrap(); // menambah \0 di hujung
    // SAFETY: `nama` ialah teks C yang sah, dan hidup sehingga hujung `main`.
    let panjang = unsafe { strlen(nama.as_ptr()) };
    println!("{} {panjang}", sqrt(9.0));

    println!("{}", CString::new("a\0b").is_err());
}
```

```text
3 9
true
```

- Edition 2024 mewajibkan `unsafe extern "C"`: **menulis tandatangan itu sendiri** ialah satu janji.
- `safe fn` ialah janji yang lebih besar: **setiap** input sah. `abs` daripada C tidak layak, kerana `abs(INT_MIN)` ialah UB dalam C.
- Teks Rust tidak berakhir dengan `\0`. Guna `CString` untuk menghantar, `CStr` untuk menerima, dan `c"teks"` untuk literal.
- Guna `c_int` dan `c_char`, bukan `i32` dan `i8`. `c_char` ialah `u8` pada sesetengah platform, contohnya ARM Linux.

> ⚠️ **Perangkap paling lazim.** `CString::new("abc").unwrap().as_ptr()` disimpan dalam pemboleh ubah: `CString` itu mati pada `;`, dan penunjuk itu menunjuk ke memori yang sudah dibebaskan. Compiler memberi amaran `dangling_pointers_from_temporaries`. Simpan `CString` dalam pemboleh ubahnya sendiri dahulu.

## Menyertakan Fail C Sendiri

`cargo add --build cc`, kemudian empat fail ini. Ia memerlukan compiler C (Build Tools pada Windows, `gcc` atau `clang` pada Linux):

**`Cargo.toml`**

```toml
[package]
name = "kira"
version = "0.1.0"
edition = "2024"

[build-dependencies]
cc = "1"
```

**`build.rs`**

```rust,ignore
fn main() {
    println!("cargo::rerun-if-changed=c/cukai.c");
    cc::Build::new().file("c/cukai.c").compile("cukai");
}
```

**`c/cukai.c`**

```c
double cukai(double jumlah, int peratus) {
    return jumlah * peratus / 100.0;
}
```

**`src/main.rs`**

```rust,ignore
use std::ffi::{c_double, c_int};

unsafe extern "C" {
    fn cukai(jumlah: c_double, peratus: c_int) -> c_double;
}

fn main() {
    // SAFETY: `cukai` hanya mengira. Ia menerima semua nilai.
    println!("{}", unsafe { cukai(250.0, 6) });
}
```

```text
15
```

Tulis `-> c_int` secara tidak sengaja, dan tukar susunan hujahnya. Program itu **masih compile**, dan mencetak nombor sampah. Tiada sesiapa menyemak tandatangan itu dengan fail C. Untuk library sebenar, biarkan `bindgen` menjananya daripada fail `.h`.

## Struct yang Dikongsi

Rust bebas menyusun semula medan. C tidak:

```rust
#[repr(C)]
struct UntukC {
    _a: u8,
    _b: u32,
    _c: u8,
}

struct UntukRust {
    _a: u8,
    _b: u32,
    _c: u8,
}

fn main() {
    println!("{} bait, {} bait", size_of::<UntukC>(), size_of::<UntukRust>());
}
```

```text
12 bait, 8 bait
```

Susunan yang berbeza bermaksud saiz yang berbeza. Tanpa `#[repr(C)]`, C akan membaca medan yang salah.

## Dipanggil oleh PHP

Arah sebaliknya: PHP memanggil fungsi Rust. Tiga fail:

**`Cargo.toml`**

```toml
[package]
name = "kira"
version = "0.1.0"
edition = "2024"

[lib]
crate-type = ["cdylib"]
```

**`src/lib.rs`**

```rust,noplayground
#[unsafe(no_mangle)] // kekalkan nama ini dalam fail .dll / .so
pub extern "C" fn jumlah_kuasa_dua(n: u64) -> u64 {
    (1..=n).map(|x| x * x).sum()
}
```

**`guna.php`**

```php
<?php
$rust = FFI::cdef(
    'uint64_t jumlah_kuasa_dua(uint64_t n);',
    __DIR__ . '/target/release/kira.dll',
);
echo $rust->jumlah_kuasa_dua(1000), PHP_EOL;
```

`cargo build --release`, kemudian `php -d extension=ffi guna.php`:

```text
333833500
```

Pada Linux, failnya `libkira.so`. Bagi permintaan web, tetapan lalai PHP (`ffi.enable=preload`) menyekat `FFI::cdef`, jadi baca dokumentasinya dahulu.

- **Panic tidak boleh melintasi `extern "C"`.** Program dihentikan terus. Tangkap ralat di dalam, dan pulangkan kod.
- Fungsi yang menerima penunjuk daripada C dan membacanya mesti `pub unsafe extern "C" fn`. Semakan `is_null()` sahaja tidak cukup: penunjuk yang bukan null pun boleh salah.
- Siapa yang memperuntukkan memori, dia yang membebaskannya. Jangan `free()` memori Rust dari C.

---

# BAB 7: `static mut`, dan Penggantinya 🌍

`static mut` boleh diubah oleh mana-mana thread, tanpa kunci. Setiap penggunaannya `unsafe`, dan edition 2024 menolak rujukan kepadanya secara lalai ([Ralat 2](#ralat-2-rujukan-kepada-static-mut)). Hampir semua kegunaannya sudah ada pengganti yang selamat:

```rust
use std::collections::HashMap;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{LazyLock, Mutex};

static PELAWAT: AtomicU32 = AtomicU32::new(0);
static KADAR: LazyLock<HashMap<&str, u32>> = LazyLock::new(|| HashMap::from([("SST", 6)]));
static LOG: Mutex<Vec<String>> = Mutex::new(Vec::new());

fn main() {
    PELAWAT.fetch_add(1, Relaxed);
    LOG.lock().unwrap().push("mula".into());
    println!("{} {:?} {:?}", PELAWAT.load(Relaxed), KADAR.get("SST"), LOG.lock().unwrap());
}
```

```text
1 Some(6) ["mula"]
```

| Mahu | Guna |
|---|---|
| kaunter, bendera | `AtomicU32`, `AtomicBool` |
| dikira sekali, dibaca selalu | `LazyLock`, `OnceLock` |
| nilai yang berubah | `Mutex`, `RwLock` |
| satu nilai setiap thread | `thread_local!` |

Perbandingannya: [Interior Mutability](interior_mutability.md).

---

# BAB 8: Unsafe Trait: `Send`, `Sync`, `GlobalAlloc` 🤝

*Unsafe trait* membawa janji yang mesti dipenuhi oleh **pelaksananya**. Kod lain bergantung padanya tanpa menyemak.

| Trait | Janji |
|---|---|
| `Send` | nilai ini selamat dipindahkan ke thread lain |
| `Sync` | `&nilai` selamat dikongsi antara thread |
| `GlobalAlloc` | `alloc` memberi memori yang sah atau null, dan tidak panic |

Compiler memberi `Send` dan `Sync` secara automatik kepada kebanyakan jenis. Raw pointer tidak mendapatnya, jadi struct anda juga tidak. Itu disengajakan: ia meminta anda berfikir.

Ini janji palsu:

```rust,ignore
struct Kaunter(Cell<u32>);
unsafe impl Sync for Kaunter {} // "hanya satu thread pada satu masa, saya rasa"
```

Empat thread, setiap satu menambah 100,000. Satu larian debug kami memberi 126,953, bukan 400,000. Dalam release, ia kebetulan betul. Miri: `Data race detected`. Penggantinya `AtomicU32`. Lihat [Data Race](data_race_detection.md).

**Tulis `unsafe impl Send` hanya apabila** anda boleh menyebut sebabnya, contohnya "library C ini menyatakan setiap sambungan boleh digunakan dari mana-mana thread, satu thread pada satu masa".

## `GlobalAlloc`: Mengira Peruntukan Memori

Allocator ini menghantar setiap permintaan kepada sistem, dan mengiranya dahulu. Kaunter `static` ini sesuai untuk `main` dengan satu thread. Untuk ujian, [Clone dalam Hot Path](clone_bottleneck_refactor.md#jadikan-ia-ujian) menggunakan `thread_local!`, kerana `cargo test` menjalankan ujian serentak:

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::hint::black_box;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

struct Pengira;
static KALI: AtomicUsize = AtomicUsize::new(0);

// SAFETY: semua kerja dihantar kepada `System`, yang memenuhi kontrak. Kaunter tidak
// memperuntukkan memori, dan tidak panic.
unsafe impl GlobalAlloc for Pengira {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        KALI.fetch_add(1, Relaxed);
        // SAFETY: pemanggil memenuhi kontrak `alloc`, dan kita menghantarnya tanpa ubahan.
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, p: *mut u8, layout: Layout) {
        // SAFETY: `p` datang daripada `System.alloc` dengan `layout` yang sama.
        unsafe { System.dealloc(p, layout) }
    }
}

#[global_allocator]
static PERUNTUKAN: Pengira = Pengira;

fn main() {
    let sebelum = KALI.load(Relaxed);
    let a = black_box(String::from("teh"));
    let b = black_box(a.clone());
    let kali = KALI.load(Relaxed) - sebelum;
    println!("{kali} peruntukan untuk {a} dan {b}");
}
```

```text
2 peruntukan untuk teh dan teh
```

---

# BAB 9: `transmute` dan `union` 🔀

`transmute` membaca bit sesuatu nilai sebagai jenis lain. Saiz yang berbeza ialah ralat compile ([Ralat 3](#ralat-3-transmute-antara-saiz-berbeza)). Saiz yang sama **tidak** bermaksud betul: `transmute::<u8, bool>(3)` compile, dan ialah UB.

| Anda mahu | Guna |
|---|---|
| bit `f32` sebagai `u32` | `f.to_bits()`, `f32::from_bits(n)` |
| nombor daripada bait | `u32::from_le_bytes(b)` |
| nombor lebih kecil | `u8::try_from(n)` |
| nombor kepada enum | `match n { 0 => …, _ => … }` |
| slice struct sebagai bait | crate `bytemuck` atau `zerocopy` |

`union` menyimpan beberapa medan di tempat yang **sama**. Ia wujud untuk C:

```rust
#[repr(C)]
union Bit {
    f: f32,
    n: u32,
}

fn main() {
    let b = Bit { f: 1.0 };
    // SAFETY: kedua-dua medan 4 bait dan sudah diisi. Semua corak bit sah bagi `u32`.
    println!("{:#x} {:#x}", unsafe { b.n }, 1.0f32.to_bits());
}
```

```text
0x3f800000 0x3f800000
```

Bahayanya ialah membaca bait yang **belum diisi**. Jika anda menulis medan 4 bait, dan membaca medan 16 bait, 12 bait bakinya tiada nilai. Itu UB. Dalam Rust, `enum` hampir selalu jawapan yang lebih baik.

---

# BAB 10: Sebelum Menulis `unsafe` 🧭

| Sebab | Cuba dahulu |
|---|---|
| "Borrow checker menghalang saya" | `split_at_mut`, `get_disjoint_mut`, `mem::take`, `Cell`, indeks |
| "Saya mahu struktur dengan kitaran" | `Rc` + `Weak`, indeks dalam `Vec`, crate `slotmap` |
| "Semakan sempadan perlahan" | iterator, `chunks_exact`, satu `assert!` di atas gelung. **Ukur.** |
| "Saya mahu pemboleh ubah global" | `LazyLock`, atomic, `Mutex` |
| "Saya mahu memanggil library C" | cari crate yang sudah membungkusnya |

Jika anda masih memerlukannya:

1. Tulis syaratnya dalam ayat biasa **dahulu**.
2. Letak dalam module kecil, dengan medan private.
3. Satu `// SAFETY:` untuk setiap blok, dengan sebab.
4. Uji input yang pelik: kosong, sifar, **sama**, maksimum.
5. Jalankan ujian itu dengan Miri, dan dengan `--release`.

Projek yang tidak memerlukannya langsung boleh menulis `#![forbid(unsafe_code)]` di atas `main.rs` atau `lib.rs`.

---

# 🔬 Di Bawah Tabir

Kenapa wang dalam senario hanya muncul dalam `--release`? Dua fungsi ini membuat kerja yang sama. Yang satu menerima `&mut`, yang satu lagi raw pointer:

```rust,noplayground
pub fn rujukan(a: &mut i64, b: &mut i64) -> i64 {
    *a = 1;
    *b = 2;
    *a
}

/// # Safety
/// `a` dan `b` mesti sah untuk dibaca dan ditulis. Kedua-duanya boleh menunjuk ke tempat yang sama.
pub unsafe fn penunjuk(a: *mut i64, b: *mut i64) -> i64 {
    // SAFETY: dijamin oleh pemanggil.
    unsafe {
        *a = 1;
        *b = 2;
        *a
    }
}
```

Dengan `-O` (x86-64, Windows, rustc 1.100.1; `#[unsafe(no_mangle)]` ditambah pada kedua-duanya supaya namanya kekal, dan ulasan ditambah oleh kami):

```text
rujukan:                          penunjuk:
	movq	$1, (%rcx)                	movq	$1, (%rcx)
	movq	$2, (%rdx)                	movq	$2, (%rdx)
	movl	$1, %eax   ; "mesti 1"    	movq	(%rcx), %rax   ; baca semula
	retq                              	retq
```

`rujukan` tidak membaca `*a` semula. Ia menulis jawapan `1` terus ke dalam kod. Compiler berhak berbuat demikian kerana ia memberitahu LLVM janji anda, dalam satu perkataan (`--emit=llvm-ir`, dipendekkan):

```text
@rujukan (ptr noalias … %a, ptr noalias … %b)
@penunjuk(ptr … %a,         ptr … %b)
```

- **`noalias`** bermaksud "tiada jalan lain ke data ini". Ia datang daripada **jenis** `&mut`. Raw pointer tidak berjanji apa-apa, jadi ia dibaca semula.
- Jika seseorang menghasilkan dua `&mut` ke tempat yang sama, nilai sebenarnya 2 dan `rujukan` menjawab 1. Itulah senario tadi. Dalam binaan debug, pengoptimuman ini tidak dijalankan, jadi jawapannya kelihatan betul.
- **Perkataan `unsafe` sendiri tidak menghasilkan kod.** Ia tidak melajukan dan tidak memperlahankan apa-apa. Yang berubah ialah operasi yang anda pilih: dengan `-O`, `v[i]` ialah perbandingan, lompatan dan bacaan, manakala `get_unchecked(i)` ialah satu bacaan. Perbandingan itulah yang menyelamatkan anda.
- Data di dalam `UnsafeCell` dikecualikan daripada anggapan "tidak berubah": [Interior Mutability](interior_mutability.md#-di-bawah-tabir).

Kod mesin di atas ialah hasil satu versi. Yang tetap ialah peraturannya: compiler **boleh** menggunakan janji itu pada bila-bila masa, dan versi seterusnya mungkin lebih bijak.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Lima kesilapan ini baik: compiler menangkapnya. Yang buruk ialah yang ia tidak tangkap.

## Ralat 1: Tanpa Blok `unsafe`

```rust,compile_fail,E0133
fn main() {
    let x = 5;
    let p = &raw const x;
    println!("{}", *p);
}
```

```text
error[E0133]: dereference of raw pointer is unsafe and requires unsafe block
 --> src/main.rs:4:20
  |
4 |     println!("{}", *p);
  |                    ^^ dereference of raw pointer
```

**Betulkan:** `unsafe { *p }`, **selepas** anda boleh menulis sebabnya. Di sini: `x` masih hidup, dan tidak diubah.

## Ralat 2: Rujukan kepada `static mut`

```rust,compile_fail
static mut KIRA: u32 = 0;

fn main() {
    unsafe {
        KIRA += 1;
        println!("{KIRA}");
    }
}
```

```text
error: creating a shared reference to mutable static
 --> src/main.rs:6:20
  |
6 |         println!("{KIRA}");
  |                    ^^^^ shared reference to mutable static
```

**Kenapa:** `println!` meminjam `KIRA`, dan thread lain boleh mengubahnya ketika itu. Kod edition 2021 yang lama hanya mendapat amaran. **Betulkan:** `static KIRA: AtomicU32`, dengan `KIRA.fetch_add(1, Relaxed)` dan `KIRA.load(Relaxed)`. Tiada `unsafe` diperlukan.

## Ralat 3: `transmute` Antara Saiz Berbeza

```rust,compile_fail,E0512
fn main() {
    let x: u64 = unsafe { std::mem::transmute(1u32) };
    println!("{x}");
}
```

```text
error[E0512]: cannot transmute between types of different sizes, or dependently-sized types
 --> src/main.rs:2:27
  |
2 |     let x: u64 = unsafe { std::mem::transmute(1u32) };
  |                           ^^^^^^^^^^^^^^^^^^^
  |
  = note: source type: `u32` (32 bits)
  = note: target type: `u64` (64 bits)
```

**Betulkan:** `u64::from(1u32)`.

## Ralat 4: Raw Pointer ke Thread Lain

```rust,compile_fail,E0277
struct Sambungan(*mut u8);

fn main() {
    let s = Sambungan(std::ptr::null_mut());
    std::thread::spawn(move || {
        let s = s;
        println!("{}", s.0.is_null());
    });
}
```

```text
error[E0277]: `*mut u8` cannot be sent between threads safely
   --> src/main.rs:5:24
    = help: within `{closure@src/main.rs:5:24: 5:31}`, the trait `Send` is not implemented for `*mut u8`
note: required because it appears within the type `Sambungan`
   --> src/main.rs:1:18
    |
  1 | struct Sambungan(*mut u8);
    |                  ^^^^^^^ required by this field
```

**Kenapa:** compiler tidak tahu siapa lagi memegang penunjuk itu. **Betulkan:** kekalkan `Sambungan` dalam satu thread, dan hantar **kerja** kepadanya melalui channel. `unsafe impl Send` hanya jika dokumentasi library membenarkannya.

## Ralat 5: `extern` Lama dalam Edition 2024

```rust,compile_fail
extern "C" {
    fn abs(n: i32) -> i32;
}

fn main() {
    println!("{}", unsafe { abs(-1) });
}
```

```text
error: extern blocks must be unsafe
 --> src/main.rs:1:1
```

**Betulkan:** `unsafe extern "C" { … }`. Begitu juga `#[no_mangle]`, yang kini ditulis `#[unsafe(no_mangle)]`. `cargo fix --edition` menukar kedua-duanya semasa migrasi.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya bungkus seluruh fungsi dalam `unsafe`? | Ia compile, tetapi pembaca tidak tahu baris mana yang berjanji apa. Satu blok, satu janji. |
| …kod UB itu tidak pernah dijalankan? | Tiada masalah untuk larian itu. UB berlaku apabila program sampai ke situ. |
| …Miri senyap? | Tiada masalah ditemui **pada laluan yang dijalankan**. |
| …memori bocor? | Membazir, tetapi bukan UB. `Box::leak` dan `mem::forget` ialah fungsi selamat. |
| …fungsi `extern "C"` panic? | Program berhenti dengan `panic in a function that cannot unwind`. `catch_unwind` di luar tidak menolong. |
| …crate yang saya guna mengandungi `unsafe`? | Biasa. Standard library juga. Yang penting ialah API-nya *sound*, dan ada orang yang menyemaknya. |
| …saya mahu tahu di mana `unsafe` dalam projek saya? | `grep -rn unsafe src/`. Itulah kelebihannya: tempat untuk disemak boleh dicari. |

---

# 🏗️ Makmal: Pembungkus Stok yang Tidak Boleh Disalahguna

Gudang menggunakan library C untuk stok. Kod yang memanggilnya betul pada hari biasa. Apabila stok itu penuh:

- kod ralat `-1` daripada `stok_tambah` diabaikan;
- `-1` daripada `stok_kira` bermaksud "tiada", tetapi ditambah ke dalam jumlah;
- satu laluan keluar awal terlupa menutup stok.

`mod stok_c` ditulis dalam Rust supaya makmal ini tidak memerlukan compiler C. Bayangkan ia hanya fail `.h`: anda boleh membaca kontraknya, tetapi tidak mengubahnya.

## Kod Permulaan

`cargo new gudang`, kemudian ganti `src/main.rs`:

```rust
//! Laporan stok gudang, melalui library C.

/// Berpura-pura menjadi library C. Jangan ubah. Kontraknya ialah ulasan di atas setiap fungsi.
mod stok_c {
    use std::ffi::{CStr, c_char, c_int};
    use std::sync::atomic::{AtomicI32, Ordering::SeqCst};

    pub struct StokC {
        had: usize,
        rekod: Vec<(Vec<u8>, c_int)>,
    }

    static TERBUKA: AtomicI32 = AtomicI32::new(0);

    /// Null jika `had` bukan positif. Penunjuk itu mesti ditutup tepat sekali.
    pub extern "C" fn stok_buka(had: c_int) -> *mut StokC {
        match usize::try_from(had) {
            Ok(had) if had > 0 => {
                TERBUKA.fetch_add(1, SeqCst);
                Box::into_raw(Box::new(StokC { had, rekod: Vec::new() }))
            }
            _ => std::ptr::null_mut(),
        }
    }

    /// # Safety
    /// `s` datang daripada `stok_buka`, dan belum ditutup.
    pub unsafe extern "C" fn stok_tutup(s: *mut StokC) {
        TERBUKA.fetch_sub(1, SeqCst);
        // SAFETY: janji pemanggil.
        drop(unsafe { Box::from_raw(s) });
    }

    /// 0: berjaya. -1: stok penuh.
    /// # Safety
    /// `s` masih terbuka. `nama` ialah teks C yang sah.
    pub unsafe extern "C" fn stok_tambah(s: *mut StokC, nama: *const c_char, n: c_int) -> c_int {
        // SAFETY: janji pemanggil.
        let (s, nama) = unsafe { (&mut *s, CStr::from_ptr(nama)) };
        if s.rekod.len() == s.had {
            return -1;
        }
        s.rekod.push((nama.to_bytes().to_vec(), n));
        0
    }

    /// Kuantiti barang itu, atau -1 jika tiada.
    /// # Safety
    /// `s` masih terbuka. `nama` ialah teks C yang sah.
    pub unsafe extern "C" fn stok_kira(s: *const StokC, nama: *const c_char) -> c_int {
        // SAFETY: janji pemanggil.
        let (s, nama) = unsafe { (&*s, CStr::from_ptr(nama)) };
        s.rekod.iter().find(|(r, _)| r == nama.to_bytes()).map_or(-1, |(_, n)| *n)
    }

    /// Bilangan stok yang belum ditutup.
    pub extern "C" fn stok_terbuka() -> c_int {
        TERBUKA.load(SeqCst)
    }
}

use stok_c::*;

fn laporan(had: i32) -> i32 {
    unsafe {
        let s = stok_buka(had);
        stok_tambah(s, c"teh".as_ptr(), 10);
        stok_tambah(s, c"kopi".as_ptr(), 5);
        stok_tambah(s, c"gula".as_ptr(), 3);

        let mut jumlah = 0;
        for nama in [c"teh", c"kopi", c"gula"] {
            jumlah += stok_kira(s, nama.as_ptr());
        }
        if jumlah < 18 {
            return jumlah;
        }
        stok_tutup(s);
        jumlah
    }
}

fn main() {
    println!("had 3: {}", laporan(3));
    println!("had 2: {}", laporan(2));
    println!("masih terbuka: {}", stok_terbuka());
}
```

```text
had 3: 18
had 2: 14
masih terbuka: 1
```

Dengan had 2, jumlahnya 14. Jumlah sebenar 15, dan satu barang hilang tanpa sesiapa diberitahu.

## Langkah 1: Buka dan Tutup

Tulis `mod stok` dengan `pub struct Stok`, yang menyimpan `NonNull<StokC>` dalam medan private.

- `Stok::buka(had: i32) -> Result<Stok, Ralat>`: null menjadi `Err(Ralat::HadTidakSah)`.
- `impl Drop for Stok`: tutup tepat sekali.

## Langkah 2: Kod Ralat Menjadi Jenis

- `tambah(&mut self, nama: &str, kuantiti: u32) -> Result<(), Ralat>`. Ralatnya: `Penuh`, `NamaTidakSah` (ada `\0`), `KuantitiTidakSah` (terlalu besar untuk `c_int`).
- `kira(&self, nama: &str) -> Option<u32>`: `-1` menjadi `None`.

## Langkah 3: Pemanggil Tanpa `unsafe`

Ganti `use stok_c::*;`, `laporan` dan `main` dengan:

```rust,ignore
use stok::{Ralat, Stok};

fn laporan(had: i32) -> Result<u32, Ralat> {
    let mut stok = Stok::buka(had)?;
    stok.tambah("teh", 10)?;
    stok.tambah("kopi", 5)?;
    stok.tambah("gula", 3)?;
    Ok(["teh", "kopi", "gula"].iter().filter_map(|nama| stok.kira(nama)).sum())
}

fn main() {
    println!("had 3: {:?}", laporan(3));
    println!("had 2: {:?}", laporan(2));
    println!("had 0: {:?}", laporan(0));
    println!("masih terbuka: {}", stok_c::stok_terbuka());
}
```

**Output yang dijangka:**

```text
had 3: Ok(18)
had 2: Err(Penuh)
had 0: Err(HadTidakSah)
masih terbuka: 0
```

## Langkah 4: Cuba Rosakkannya

Tambah setiap satu ke dalam `main`, kemudian buang semula:

| Tambah | Sepatutnya |
|---|---|
| `let s = Stok::buka(3).unwrap(); drop(s); s.kira("teh");` | tidak compile (E0382) |
| `let s = Stok::buka(3).unwrap(); std::thread::spawn(move \|\| s.kira("teh"));` | tidak compile (E0277) |
| `println!("{:?}", Stok::buka(1).unwrap().tambah("te\0h", 1));` | `Err(NamaTidakSah)` |

Kemudian tambah `#[derive(Clone)]` pada `Stok`, dan `let _salinan = stok.clone();` selepas `buka` dalam `laporan`. Ia compile. Jalankan. Apa yang berlaku, dan siapa yang bersalah?

<details>
<summary>💡 Petunjuk 1 — null</summary>

`NonNull::new(p)` memulangkan `Option<NonNull<T>>`. Itu sudah separuh daripada `buka`. Tukar `None` kepada ralat dengan `ok_or`.
</details>

<details>
<summary>💡 Petunjuk 2 — teks</summary>

`CString::new(nama)` gagal jika ada `\0`. Simpan hasilnya dalam pemboleh ubah **sebelum** `.as_ptr()`, supaya ia masih hidup semasa panggilan C.
</details>

<details>
<summary>💡 Petunjuk 3 — nombor</summary>

`i32::try_from(kuantiti)` untuk masuk. `u32::try_from(n).ok()` untuk keluar: nombor negatif menjadi `None` dengan sendirinya.
</details>

<details>
<summary>💡 Petunjuk 4 — sebab</summary>

Tulis satu ayat di atas `struct Stok`: apa yang sentiasa benar tentang `s`? Setiap `// SAFETY:` merujuk ayat itu.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust,ignore
mod stok {
    use crate::stok_c::{StokC, stok_buka, stok_kira, stok_tambah, stok_tutup};
    use std::ffi::CString;
    use std::ptr::NonNull;

    #[derive(Debug, PartialEq)]
    pub enum Ralat {
        HadTidakSah,
        NamaTidakSah,
        KuantitiTidakSah,
        Penuh,
    }

    /// Invarian: `s` datang daripada `stok_buka`, dan belum ditutup.
    pub struct Stok {
        s: NonNull<StokC>,
    }

    impl Stok {
        pub fn buka(had: i32) -> Result<Stok, Ralat> {
            NonNull::new(stok_buka(had)).map(|s| Stok { s }).ok_or(Ralat::HadTidakSah)
        }

        pub fn tambah(&mut self, nama: &str, kuantiti: u32) -> Result<(), Ralat> {
            let nama = CString::new(nama).map_err(|_| Ralat::NamaTidakSah)?;
            let n = i32::try_from(kuantiti).map_err(|_| Ralat::KuantitiTidakSah)?;
            // SAFETY: `s` masih terbuka (invarian). `nama` hidup sehingga hujung fungsi ini.
            match unsafe { stok_tambah(self.s.as_ptr(), nama.as_ptr(), n) } {
                0 => Ok(()),
                _ => Err(Ralat::Penuh),
            }
        }

        pub fn kira(&self, nama: &str) -> Option<u32> {
            let nama = CString::new(nama).ok()?;
            // SAFETY: seperti `tambah`.
            let n = unsafe { stok_kira(self.s.as_ptr(), nama.as_ptr()) };
            u32::try_from(n).ok() // -1 menjadi None
        }
    }

    impl Drop for Stok {
        fn drop(&mut self) {
            // SAFETY: `s` masih terbuka, dan `drop` hanya berjalan sekali.
            unsafe { stok_tutup(self.s.as_ptr()) };
        }
    }
}
```

**Kenapa begini:**

- **`NonNull`** memindahkan semakan null ke satu tempat. Selepas `buka`, tiada method perlu menyemaknya lagi.
- **`Drop`** menutup stok pada setiap laluan keluar, termasuk `?` dan panic. Itulah laluan yang terlupa tadi.
- **`&mut self` untuk `tambah`** ialah pilihan reka bentuk. `&self` pun *sound* di sini, seperti `Sel` dalam Bab 5, kerana `Stok` tidak boleh dikongsi antara thread. Tetapi `&mut` memberitahu pemanggil bahawa data berubah, dan ia kekal betul jika seseorang menjanjikan `Sync` kemudian.
- **Tiada `unsafe impl Send`.** Kontrak library tidak menyebut thread, jadi kita tidak berjanji.

**Langkah 4, `Clone`:** dua `Stok` memegang penunjuk yang sama, dan kedua-duanya menutupnya. Pada PC kami, program mati dengan kod `0xc0000374` (*heap corruption*). Miri: `encountered a dangling box (use-after-free)`. `#[derive(Clone)]` ialah kod **selamat**, tetapi ia berada di dalam module, dan ia memecahkan invarian "ditutup tepat sekali". Sebab itu yang perlu disemak ialah seluruh module, bukan hanya blok `unsafe`.
</details>

## 🏆 Cabaran

1. Jalankan Miri pada kod permulaan. Kemudian tukar `laporan(2)` kepada `laporan(0)`, dan jalankan lagi. Yang mana hanya membazir, dan yang mana UB?
2. Tambah barang yang sama dua kali. Apa kata `kira`? Adakah itu pepijat dalam pembungkus anda, atau sesuatu untuk ditulis dalam dokumentasi?
3. Tambah `pub fn tutup(self)`. Kenapa badannya boleh kosong?
4. Tulis `stok_c` dalam C sebenar, dengan crate `cc`. Berapa baris dalam `mod stok` yang berubah? (Petunjuk: `stok_buka` menerima semua nombor, jadi ia layak ditulis `pub safe fn`.)
5. Tulis ujian yang membuka 100 stok, dan membuktikan `stok_terbuka()` kembali kepada 0 walaupun satu daripadanya panic.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

| | `laporan(2)` | `laporan(0)` |
|---|---|---|
| Apa berlaku | satu stok tidak ditutup | `stok_buka(0)` memulangkan null, dan `stok_tambah` mencipta `&mut *s` |
| Jenis | bocor: **membazir** | rujukan daripada null: **UB** |
| Miri | program selesai, kemudian Miri mengadu tentang memori yang bocor | `Undefined Behavior`, pada baris `&mut *s` |

Kedua-duanya berakhir dengan ralat dalam Miri, jadi baca jenisnya, bukan warnanya. Kebocoran bukan UB (`mem::forget` ialah fungsi selamat), dan `MIRIFLAGS=-Zmiri-ignore-leaks` mematikan aduan itu. Tiada bendera yang menjadikan `laporan(0)` sah.

Kami tidak menjalankan Miri untuk jawapan ini. Teks yang tepat anda lihat sendiri. Yang kami jalankan ialah `laporan(0)` secara biasa:

- **Debug:** `null reference produced`, dan proses dihentikan. Itu semakan tambahan dalam binaan debug, bukan jaminan.
- **Release:** proses mati dengan kod `0xc0000005` (*access violation*), tanpa sebarang mesej daripada Rust.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
let mut s = Stok::buka(3)?;
s.tambah("teh", 10)?;
s.tambah("teh", 5)?;
println!("{:?}", s.kira("teh")); // Some(10)
```

Lima yang kedua diterima, menggunakan satu tempat daripada `had`, tetapi tidak pernah dikira. Library itu mencari rekod **pertama** yang sepadan.

Bukan pepijat dalam pembungkus: tiada invarian yang pecah, dan pembungkus menyampaikan jawapan library dengan tepat. Tetapi kontrak C tidak menyebut apa-apa tentang nama berulang, jadi pengguna anda tidak akan menjangkanya. Tulis ia:

```rust,ignore
        /// Nama yang sama **tidak** digabungkan. Setiap panggilan menggunakan satu tempat,
        /// dan `kira` membaca rekod yang pertama sahaja. Semak dengan `kira` dahulu.
        pub fn tambah(&mut self, nama: &str, kuantiti: u32) -> Result<(), Ralat> {
```

Menolaknya dengan `Err(Ralat::SudahAda)` juga munasabah. Itu peraturan **anda**, bukan peraturan library, jadi ia masih perlu ditulis. Yang tidak patut dibuat ialah menjumlahkannya secara senyap: library tiada fungsi untuk mengubah rekod lama.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
        /// Tutup sekarang, tanpa menunggu hujung skop.
        pub fn tutup(self) {}
```

`self` tanpa `&` memindahkan `Stok` ke dalam fungsi itu. Apabila fungsi tamat, pemiliknya tamat, dan `Drop` memanggil `stok_tutup`. Ini sama dengan `drop(stok)`, yang badannya juga kosong.

Jika anda menulis `stok_tutup(self.s.as_ptr())` di dalam badannya, stok ditutup **dua kali**: sekali di situ, dan sekali oleh `Drop`.

Pemanggil tidak boleh tersilap: `s.tutup(); s.kira("teh");` tidak compile (E0382).

Badan itu tidak lagi kosong jika penutupan boleh **gagal**. `Drop` tidak boleh memulangkan `Result`, jadi `tutup(self) -> Result<…>` ialah tempat untuk melaporkannya.

</details>

<details><summary>Jawapan 4</summary>

**Sifar** baris dalam `mod stok`. `cargo add --build cc`, dan `build.rs` yang sama seperti dalam [Bab 6](#menyertakan-fail-c-sendiri), dengan `c/stok.c` dan `compile("stok")`.

**`c/stok.c`**

```c
#include <stdlib.h>
#include <string.h>

typedef struct { char *nama; int n; } Rekod;
typedef struct { int had, bil; Rekod *rekod; } StokC;

static volatile long terbuka;
#ifdef _MSC_VER
#include <intrin.h>
#define TAMBAH(p, n) _InterlockedExchangeAdd(p, n)
#else
#define TAMBAH(p, n) __atomic_fetch_add(p, n, __ATOMIC_SEQ_CST)
#endif

StokC *stok_buka(int had) {
    if (had <= 0) return NULL;
    StokC *s = malloc(sizeof *s);
    Rekod *r = calloc(had, sizeof *r);
    if (!s || !r) { free(s); free(r); return NULL; }
    *s = (StokC){ had, 0, r };
    TAMBAH(&terbuka, 1);
    return s;
}

void stok_tutup(StokC *s) {
    for (int i = 0; i < s->bil; i++) free(s->rekod[i].nama);
    free(s->rekod);
    free(s);
    TAMBAH(&terbuka, -1);
}

int stok_tambah(StokC *s, const char *nama, int n) {
    if (s->bil == s->had) return -1;
    size_t saiz = strlen(nama) + 1;
    char *salinan = malloc(saiz);
    if (!salinan) return -1;
    memcpy(salinan, nama, saiz);
    s->rekod[s->bil++] = (Rekod){ salinan, n };
    return 0;
}

int stok_kira(const StokC *s, const char *nama) {
    for (int i = 0; i < s->bil; i++)
        if (strcmp(s->rekod[i].nama, nama) == 0) return s->rekod[i].n;
    return -1;
}

int stok_terbuka(void) { return TAMBAH(&terbuka, 0); }
```

Ganti `mod stok_c`:

```rust,ignore
mod stok_c {
    use std::ffi::{c_char, c_int};

    #[repr(C)]
    pub struct StokC {
        _sulit: [u8; 0], // hanya C tahu isinya
    }

    unsafe extern "C" {
        pub safe fn stok_buka(had: c_int) -> *mut StokC;
        pub fn stok_tutup(s: *mut StokC);
        pub fn stok_tambah(s: *mut StokC, nama: *const c_char, n: c_int) -> c_int;
        pub fn stok_kira(s: *const StokC, nama: *const c_char) -> c_int;
        pub safe fn stok_terbuka() -> c_int;
    }
}
```

Dua janji di sini mudah dipecahkan tanpa disedari:

- **C mesti menyalin `nama`.** `CString` dalam `tambah` mati sebaik sahaja `tambah` tamat. Jika C menyimpan penunjuk itu sahaja, `kira` kemudian membaca memori yang sudah dibebaskan.
- **`safe fn` memerlukan kiraan atomic.** Kod selamat boleh memanggil `stok_buka` dari dua thread, setiap satu dengan stoknya sendiri. Dengan `terbuka++` biasa, itu data race: dalam satu ujian kami dengan lapan thread, 873 stok "masih terbuka" walaupun semuanya sudah ditutup. `volatile` sahaja tidak mencukupi.

Kami menjalankannya dengan MSVC. Cabang `#else` untuk `gcc` dan `clang` tidak diuji.

Miri tidak boleh menjalankan versi ini, kerana ia tidak boleh memanggil library C. Simpan versi Rust untuk ujian.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn semua_ditutup_walaupun_panic() {
        let mut semua: Vec<Stok> = (0..100).map(|_| Stok::buka(1).unwrap()).collect();
        assert_eq!(stok_c::stok_terbuka(), 100);

        let hasil = std::panic::catch_unwind(move || {
            semua[42].tambah("teh", 1).unwrap();
            semua[42].tambah("kopi", 1).unwrap(); // penuh: panic
        });

        assert!(hasil.is_err());
        assert_eq!(stok_c::stok_terbuka(), 0);
    }
}
```

- `move` memindahkan `semua` ke dalam closure, jadi panic berlaku semasa 100 stok masih terbuka. Unwinding men-drop `Vec` itu, dan setiap `Stok` menutup dirinya.
- Semakan `100` berada **di luar** `catch_unwind`. Jika ia di dalam, kegagalannya hanyalah satu lagi panic yang ditangkap, dan ujian tetap hijau.
- Pastikan ujian ini boleh merah: buang `stok_tutup` daripada `Drop`, dan ia gagal dengan `left: 100`, `right: 0`.

`TERBUKA` dikongsi oleh seluruh proses, dan `cargo test` menjalankan ujian serentak. Ujian lain yang membuka `Stok` akan mengganggu kiraan ini ([Ujian Berkongsi Satu Proses](unit_testing.md#ujian-berkongsi-satu-proses)). Kaunter itu milik library, jadi anda tidak boleh memberi setiap ujian kaunternya sendiri. Di sini `cargo test -- --test-threads=1` mencukupi, kerana setiap ujian menutup semua stoknya sebelum ujian seterusnya bermula.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Di dalam blok `unsafe`, yang mana masih diperiksa oleh compiler?

- A) Sama ada raw pointer masih sah  B) Sama ada nilai yang sudah dipindahkan digunakan lagi  C) Sama ada tandatangan `extern` betul  D) Tiada

<details><summary>Jawapan</summary>

**B.** Pemilikan, jenis dan borrow tidak berubah. A dan C ialah janji anda.
</details>

**2. Ramal output.** Adakah ini compile? Adakah ini UB?

```rust
fn main() {
    let p;
    {
        let x = 5;
        p = &raw const x;
    }
    println!("{}", p.is_null());
}
```

<details><summary>Jawapan</summary>

```text
false
```

Ia compile, dan **bukan** UB. Penunjuk itu tergantung, tetapi tiada sesiapa membacanya. `println!("{}", unsafe { *p })` pula ialah UB, walaupun mungkin mencetak 5.
</details>

**3. Cari bug.** `pub fn pertama(v: &[u8]) -> u8 { unsafe { *v.get_unchecked(0) } }`

<details><summary>Jawapan</summary>

`pertama(&[])` ialah UB, dan pemanggilnya tidak menulis `unsafe`. Sama ada pulangkan `Option<u8>` dengan `v.first().copied()`, atau tandakan fungsi itu `unsafe` dengan `# Safety`.
</details>

**4. Betulkan.** `let p = CString::new(nama)?.as_ptr(); unsafe { c_log(p) };`

<details><summary>Jawapan</summary>

`CString` itu mati pada `;` yang pertama. `let teks = CString::new(nama)?; unsafe { c_log(teks.as_ptr()) };`
</details>

**5. Terangkan.** Kenapa `// SAFETY: ini selamat` tidak berguna?

<details><summary>Jawapan</summary>

Ia tidak menyebut syarat, dan tidak menyebut siapa memenuhinya. Orang yang mengubah kod itu tahun depan tidak tahu apa yang tidak boleh diubah. Tulis fakta yang boleh disemak: "`i < v.len()`, disemak dua baris di atas".
</details>

**6. Senario.** Rakan anda menukar `v[i]` kepada `get_unchecked(i)` di 40 tempat, "supaya laju". Apa respons anda?

<details><summary>Jawapan</summary>

Minta ukuran dahulu. Itu 40 janji baharu. Selalunya iterator menghilangkan semakan itu tanpa `unsafe`, dan jika satu tempat benar-benar panas, satu blok dengan satu sebab sudah cukup. Lihat [Benchmarking](benchmarking.md).
</details>

---

# 📌 Intipati

- `unsafe` tidak mematikan peraturan. Ia menukar siapa yang menyemaknya.
- UB tidak bermaksud crash. Ia bermaksud tiada jaminan, dan jawapan yang "betul" dalam debug pun boleh berubah.
- Fungsi selamat mesti *sound*: tiada input daripada kod selamat boleh menyebabkan UB. Uji kosong, sifar, dan **sama**.
- `# Safety` untuk pemanggil, `// SAFETY:` untuk pembaca. Tulis sebab, bukan harapan.
- Sempadan sebenar ialah module dengan medan private.
- Dalam FFI, tandatangan yang anda tulis tidak disemak oleh sesiapa.
- Jalankan Miri. Kemudian cari cara untuk tidak memerlukan `unsafe`.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Multithreading](multithreading.md) | **Seterusnya:** `Send` dan `Sync` dalam kerja sebenar |
| [Data Race](data_race_detection.md) | Mengesan janji `Sync` yang palsu |
| [Interior Mutability](interior_mutability.md) | API selamat di atas `UnsafeCell` |
| [Drop & Lifecycle](drop_lifecycle.md) | Membersihkan memori dan sambungan C |
| [Unit Testing](unit_testing.md) | Ujian yang boleh dijalankan oleh Miri |

---

# 📋 Rujukan Pantas: `unsafe`

| Mahu | Tulis |
|---|---|
| raw pointer | `&raw const x`, `&raw mut x`, `v.as_ptr()` |
| baca, tulis | `unsafe { p.read() }`, `unsafe { p.write(n) }` |
| penunjuk bukan null dalam struct | `NonNull<T>`, `NonNull::new(p)` |
| keluar dan masuk `Box` | `Box::into_raw(b)`, `unsafe { Box::from_raw(p) }` |
| dua `&mut` daripada satu slice | `split_at_mut`, `get_disjoint_mut` |
| syarat untuk pemanggil | `/// # Safety` di atas `unsafe fn` |
| fungsi C | `unsafe extern "C" { fn f(n: c_int); }` |
| teks ke C, dari C | `CString::new(s)?`, `unsafe { CStr::from_ptr(p) }` |
| fungsi Rust untuk C | `#[unsafe(no_mangle)] pub extern "C" fn` |
| susunan medan seperti C | `#[repr(C)]` |
| semak UB | `cargo +nightly miri test` |
| larang dalam projek | `#![forbid(unsafe_code)]` |

---

*Akaun 0 kini tidak boleh memindahkan wang kepada dirinya sendiri. Pembaikannya memadam satu blok `unsafe`, dan tidak memerlukan yang baharu.* 🦀
