# 🦀 Head First Rust — Lawatan Pantas

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Mula di sini** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 🎯 **Anda akan boleh:**
> - pasang Rust, dan jalankan program pertama dengan `cargo`
> - baca satu mesej ralat: apa, di mana, yang mana, dan cadangannya
> - kenal konsep utama (`mut`, `struct`, `enum`, `match`, pinjaman, `Option`, `Result`, trait) apabila anda nampak ia dalam kod
> - betulkan app Todo yang compile tetapi masih ada empat bug
>
> ➡️ **Seterusnya:** [Tooling: Editor, fmt, clippy](tooling.md) · 🔗 **Berkaitan:** [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md), [Ownership](ownership.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi satu perkara sahaja: **memasang Rust dan menjalankan program pertama**. Selebihnya ialah **lawatan**: setiap konsep utama
> muncul sekali, dalam contoh kecil, dengan pautan ke bab yang menerangkannya dengan penuh. Tidak perlu faham semuanya hari ini.
>
> Semua kod dan output di sini dijalankan dengan rustc 1.100.1, edition 2024, pada Windows. Laluan fail ditulis dengan `/`. **Kecuali langkah pemasangan:**
> ia diambil daripada dokumentasi rasmi Rust (Disember 2026) dan tidak dijalankan semula untuk bab ini.

---

## 🎬 Senario: Hari Pertama, Ditolak

Anda mahu satu program kecil: senarai kerja. Anda sudah biasa dengan bahasa lain, jadi anda menulis ini:

```rust,compile_fail,E0596
fn main() {
    let senarai = vec!["Beli susu"];
    senarai.push("Bayar bil");
    println!("{senarai:?}");
}
```

Lima baris, dan Rust menolaknya:

```text
error[E0596]: cannot borrow `senarai` as mutable, as it is not declared as mutable
 --> src/main.rs:3:5
  |
3 |     senarai.push("Bayar bil");
  |     ^^^^^^^ cannot borrow as mutable
  |
help: consider changing this to be mutable
  |
2 |     let mut senarai = vec!["Beli susu"];
  |         +++
```

Ramai orang berhenti di sini dan membuat kesimpulan "Rust susah". Baca sekali lagi, perlahan-lahan. Mesej itu memberi **empat** perkara:

1. **Apa:** senarai ini tidak diisytiharkan sebagai boleh diubah.
2. **Di mana:** `src/main.rs`, baris 3, lajur 5.
3. **Yang mana:** `^^^^^^^` menunjuk ke `senarai`.
4. **Cara membetulkannya:** tambah `mut` di baris 2. Tanda `+++` menunjukkan tempatnya.

Ikut nasihatnya. Satu perkataan:

```rust
fn main() {
    let mut senarai = vec!["Beli susu"];
    senarai.push("Bayar bil");
    println!("{senarai:?}");
}
```

```text
["Beli susu", "Bayar bil"]
```

**Compiler ialah rakan sekerja yang membaca kod anda sebelum pengguna menjumpai kesilapannya.** Kemahiran pertama dalam Rust bukan sintaks. Ia membaca mesej itu.

## 🤔 Fikir Dulu

Teka dahulu. Jawapannya ada dalam bab ini.

1. Kenapa sebuah bahasa mahu nilai **tidak** boleh diubah, melainkan anda memintanya?
2. Anda memberi senarai kepada sebuah fungsi. Siapa yang memilikinya selepas itu?
3. Pengguna menaip `selesai abc`, sedangkan program menunggu nombor. Apa yang patut berlaku?

<details>
<summary>💡 Petunjuk</summary>

1. Supaya pembaca kod tahu apa yang perlu diawasi: [Bab 2](#bab-2-nama-dan-nilai-).
2. Bergantung kepada cara anda memberinya: [Bab 6](#bab-6-ownership-siapa-yang-memegangnya-).
3. Bukan senyap. [Bab 7](#bab-7-mungkin-tiada-mungkin-gagal-) dan makmal.
</details>

## 🗺️ Visual: Dari Kod ke Program

```text
   anda menulis            cargo run                          hasilnya
 ┌──────────────┐      ┌───────────────┐   tiada ralat   ┌──────────────────┐
 │ src/main.rs  │ ───► │   compiler    │ ──────────────► │ program (binary) │ ──► berjalan
 └──────────────┘      │   memeriksa   │                 └──────────────────┘
        ▲              └───────┬───────┘
        │                      │ ada ralat
        │                      ▼
        └────────── apa, di mana, cadangan          (tiada program; tiada apa berjalan)
```

Selagi ada ralat, tiada program baru. Itu bermaksud banyak kesilapan ditemui di meja anda, bukan di tangan pengguna. **Bukan semua:** compiler tidak tahu jika anda
mengira diskaun dengan salah.

## 🧾 Analogi: Senarai Semak Juruterbang

Juruterbang menyemak senarai sebelum berlepas, setiap kali, walaupun penerbangan itu rutin. Ia terasa lambat di landasan. Tetapi masalah bahan api lebih murah
ditemui di landasan daripada di udara. Compiler Rust ialah senarai semak itu, dan ia tidak pernah melangkau satu baris.

---

## 📖 Cara Guna Bab Ini

- **Taip sendiri.** Kesilapan menaip ialah sebahagian daripada pelajaran.
- **Rosakkan kod.** Buang satu `mut` atau satu `;`, dan baca apa yang compiler katakan.
- **Jangan berhenti pada satu Bab.** Jika Bab 6 masih kabur, teruskan. Ia ada [bab penuh](ownership.md).

```text
Bab 1  → Pasang, dan program pertama
Bab 2  → Nama dan nilai
Bab 3  → Fungsi dan aliran
Bab 4  → struct dan enum
Bab 5  → Koleksi: Vec dan HashMap
Bab 6  → Ownership: siapa yang memegangnya?
Bab 7  → Mungkin tiada, mungkin gagal
Bab 8  → Trait: janji yang dikongsi
🧪     → 4 Ralat Hari Pertama
🏗️     → Makmal: Todo CLI
```

Contoh-contohnya bersambung: satu program senarai kerja yang membesar, sehingga ia menjadi app sebenar dalam makmal.

---

# BAB 1: Pasang, dan Program Pertama 🦀

## Setup

**Belum boleh memasang apa-apa?** Buka [Rust Playground](https://play.rust-lang.org) dalam pelayar. Ia cukup untuk Bab 2 hingga 8.

**Linux dan macOS:**

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

Rust juga memerlukan *linker*, yang datang bersama compiler C. Selalunya anda sudah memilikinya. Jika tidak: `xcode-select --install` (macOS), atau pakej
`build-essential` (Ubuntu dan Debian).

**Windows:**

1. Muat turun dan jalankan `rustup-init.exe` daripada <https://rustup.rs>, atau `winget install Rustlang.Rustup`.
2. Rust memerlukan alat binaan C++ daripada Microsoft. Jika tiada, `rustup-init.exe` menawarkan untuk memasangnya. Ini muat turun yang **besar**, jadi sediakan masa.
   - Yang ditawarkan ialah **Visual Studio Community**: percuma untuk individu, pendidikan dan sumber terbuka, tetapi **tidak** untuk semua organisasi. Di pejabat, tanya
     bahagian IT edisi yang mana patut digunakan.
   - Tiada tawaran (contohnya melalui `winget`), dan kemudian `link.exe not found`? Pasang sendiri daripada Microsoft, dengan *workload*
     **"Desktop development with C++"**.

**Semua sistem:** tutup dan buka semula terminal, supaya `PATH` dikemas kini. Kemudian semak:

```bash
rustc --version
cargo --version
```

Jika dua nombor versi keluar, anda sudah bersedia. `rustc` ialah compiler; `cargo` ialah alat yang anda gunakan setiap hari.

> 🛠️ **Editor:** VS Code dengan extension **rust-analyzer**. Ia menunjukkan jenis setiap nilai semasa anda menaip, dan kebanyakan ralat **apabila anda menyimpan fail**.
> Langkah penuh: [Tooling](tooling.md).

## Program Pertama

```bash
cargo new senarai_kerja
cd senarai_kerja
cargo run
```

Baris terakhir daripada `cargo run`:

```text
Hello, world!
```

`cargo new` sudah menulis program itu untuk anda:

```text
senarai_kerja/
├── Cargo.toml        nama projek, edition, dan pustaka yang digunakan
└── src/
    └── main.rs       kod anda
```

Buka `src/main.rs`, dan ganti isinya:

```rust
fn main() {
    let nama = "Ali";
    let umur = 25;
    println!("Hello, Rust! 🦀");
    println!("Nama saya {nama}, umur {umur}.");
    println!("Tahun depan: {}", umur + 1);
}
```

```text
Hello, Rust! 🦀
Nama saya Ali, umur 25.
Tahun depan: 26
```

- Program bermula di `fn main()`.
- `{nama}` dalam teks diganti dengan nilai. Untuk pengiraan, tulis `{}` dan letak pengiraan itu selepas koma.
- `println!` ada tanda `!` kerana ia **macro**, bukan fungsi biasa. Buat masa ini, ingat sahaja tandanya.

Lagi tentang `Cargo.toml`: [Cargo](cargo.md).

---

# BAB 2: Nama dan Nilai 📦

`let` **mengikat** satu nama kepada satu nilai (*binding*). Ikatan itu **immutable**, tidak boleh diubah, melainkan anda menulis `mut` (**mutable**):

```rust
fn main() {
    let tajuk = "Beli susu"; // tetap
    let mut baki = 3; // boleh berubah
    baki -= 1;
    println!("{tajuk}: {baki} lagi");

    let ruang = "   "; // teks
    let ruang = ruang.len(); // shadowing: nama sama, ikatan BARU, kini nombor
    println!("{ruang}");
}
```

```text
Beli susu: 2 lagi
3
```

**Kenapa tetap ialah lalai?** Apabila anda nampak `mut`, anda tahu nilai itu akan berubah di bawah. Apabila tiada, anda boleh berhenti memikirkannya.

Menulis `let` sekali lagi ialah **shadowing**: ikatan baru menutup yang lama. Jenisnya boleh berlainan; dengan `mut`, tidak boleh.

Rust meneka jenis kebanyakan nilai. Anda boleh menulisnya sendiri, seperti `let umur: u32 = 25;`:

| Jenis | Untuk apa | Contoh |
|---|---|---|
| `i32`, `i64` | nombor bulat, boleh negatif | `-5` |
| `u32`, `usize` | nombor bulat, tidak negatif; `usize` untuk kiraan dan kedudukan | `42` |
| `f64` | nombor perpuluhan (bukan untuk wang) | `3.5` |
| `bool` | ya atau tidak | `true` |
| `char` | satu aksara | `'x'`, `'🦀'` |
| `&str` | teks yang dipinjam, seperti teks yang ditulis terus dalam kod | `"Ali"` |
| `String` | teks yang anda miliki, dan boleh membesar | `String::from("Ali")` |

Dua jenis teks itu mengelirukan semua orang pada minggu pertama. Buat masa ini: **tulis `&str` untuk membaca, `String` untuk menyimpan.** Lagi:
[Asas Bahasa](asas_bahasa.md), [String vs &str](strings.md).

---

# BAB 3: Fungsi dan Aliran 🔀

```rust
fn tanda(siap: bool) -> char {
    if siap { 'x' } else { ' ' }
}

fn main() {
    println!("[{}] Beli susu", tanda(true));

    for nombor in 1..=3 {
        println!("Kerja {nombor}");
    }

    let mut baki = 2;
    while baki > 0 {
        println!("Baki {baki}");
        baki -= 1;
    }
}
```

```text
[x] Beli susu
Kerja 1
Kerja 2
Kerja 3
Baki 2
Baki 1
```

Tiga perkara yang mungkin baru bagi anda:

- **Jenis parameter wajib ditulis.** `siap: bool` masuk, `-> char` keluar.
- **Tiada `return`.** Baris terakhir **tanpa `;`** ialah nilai yang dipulangkan. `if` juga menghasilkan nilai.
- **`1..=3`** termasuk 3. `1..3` berhenti sebelum 3.

Ada juga `loop`, yang berulang sehingga anda menulis `break`. Makmal menggunakannya. Lagi: [Asas Bahasa](asas_bahasa.md).

## 🧠 Brain Teaser #1

Berapa kali `Baki` dicetak jika `1..=3` di atas ditukar kepada `1..3`?

<details>
<summary>👀 Jawapan</summary>

Dua kali, sama seperti tadi. Julat itu milik gelung `for`; `while` mempunyai kiraan sendiri. Yang berkurang ialah baris `Kerja`, menjadi dua.
</details>

---

# BAB 4: struct dan enum 🏗️

Satu kerja bukan sekadar teks: ia ada nombor, tajuk, dan status. **`struct`** mengumpulkan benda yang **wujud bersama**. **`enum`** menyenaraikan **salah satu daripada**
beberapa pilihan:

```rust
struct Kerja {
    id: usize,
    tajuk: String,
    siap: bool,
}

impl Kerja {
    fn baris(&self) -> String {
        let tanda = if self.siap { 'x' } else { ' ' };
        format!("[{tanda}] {} {}", self.id, self.tajuk)
    }
}

enum Arahan {
    Tambah(String), // membawa tajuk
    Selesai(usize), // membawa nombor kerja
    Keluar,
}

fn terangkan(a: &Arahan) -> String {
    match a {
        Arahan::Tambah(tajuk) => format!("tambah {tajuk:?}"),
        Arahan::Selesai(id) => format!("tandakan kerja {id}"),
        Arahan::Keluar => String::from("berhenti"),
    }
}

fn main() {
    let k = Kerja { id: 1, tajuk: String::from("Beli susu"), siap: false };
    println!("{}", k.baris());

    for a in [Arahan::Tambah(String::from("Bayar bil")), Arahan::Selesai(1), Arahan::Keluar] {
        println!("{}", terangkan(&a));
    }
}
```

```text
[ ] 1 Beli susu
tambah "Bayar bil"
tandakan kerja 1
berhenti
```

- `impl` memberi `struct` itu fungsinya sendiri. `&self` bermaksud "kerja yang sedang ditanya, dibaca sahaja".
- `match` memilih cabang mengikut bentuk nilai, dan mengeluarkan isinya (`tajuk`, `id`).
- **`match` mesti lengkap.** Tambah `Papar` kepada `Arahan` tanpa menambah cabangnya, dan program tidak compile (`E0004`). Compiler menyenaraikan tempat yang anda terlupa.

Lagi: [Struct & Enum](struct_enum.md), [Match](match_advanced.md).

---

# BAB 5: Koleksi 📚

**`Vec`** ialah senarai yang boleh membesar. **`HashMap`** mencari nilai melalui kunci:

```rust
use std::collections::HashMap;

fn main() {
    let mut kerja = vec!["Beli susu", "Bayar bil"];
    kerja.push("Hantar borang");
    for k in &kerja {
        println!("- {k}");
    }
    println!("{} kerja, yang pertama: {}", kerja.len(), kerja[0]);

    let mut minit = HashMap::new();
    minit.insert("Beli susu", 20);
    minit.insert("Bayar bil", 5);
    println!("Bayar bil: {} minit", minit["Bayar bil"]);
}
```

```text
- Beli susu
- Bayar bil
- Hantar borang
3 kerja, yang pertama: Beli susu
Bayar bil: 5 minit
```

- Kiraan bermula dari `0`.
- `kerja[9]` dan `minit["tiada"]` **panic**: program berhenti dengan mesej. Apabila sesuatu mungkin tiada, guna `.get(…)` ([Bab 7](#bab-7-mungkin-tiada-mungkin-gagal-)).
- `HashMap` tidak menjanjikan susunan. Jangan bergantung padanya.

Lagi: [Vec](vector.md), [HashMap](hashmap.md).

---

# BAB 6: Ownership: Siapa yang Memegangnya? 🏠

Ini idea yang menjadikan Rust berbeza. Setiap nilai mempunyai **satu pemilik**. Apabila pemilik itu tamat, nilainya dibersihkan, tanpa *garbage collector* dan tanpa anda
membebaskan ingatan sendiri.

Bayangkan sebuah buku. Anda boleh **memberinya**, atau **meminjamkannya**:

```rust,compile_fail,E0382
fn cetak(senarai: Vec<String>) {
    println!("{} kerja", senarai.len());
}

fn main() {
    let senarai = vec![String::from("Beli susu")];
    cetak(senarai);
    println!("{senarai:?}");
}
```

```text
error[E0382]: borrow of moved value: `senarai`
7 |     cetak(senarai);
  |           ------- value moved here
8 |     println!("{senarai:?}");
  |                ^^^^^^^ value borrowed here after move
```

`cetak(senarai)` **memberi** senarai itu. `main` tidak lagi memilikinya. `cetak` hanya mahu membaca, jadi pinjamkan sahaja, dengan `&`:

```rust
fn cetak(senarai: &[String]) {
    println!("{} kerja", senarai.len());
}

fn tambah(senarai: &mut Vec<String>, tajuk: &str) {
    senarai.push(String::from(tajuk));
}

fn main() {
    let mut senarai = vec![String::from("Beli susu")];
    cetak(&senarai); // pinjam untuk membaca
    tambah(&mut senarai, "Bayar bil"); // pinjam untuk mengubah
    println!("{senarai:?}"); // masih milik main
}
```

```text
1 kerja
["Beli susu", "Bayar bil"]
```

| Anda tulis | Maksud |
|---|---|
| `cetak(senarai)` | **beri**; anda tidak memilikinya lagi (nombor, `bool` dan `char` disalin sahaja) |
| `cetak(&senarai)` | **pinjamkan** untuk dibaca |
| `tambah(&mut senarai, …)` | **pinjamkan** untuk diubah |
| `cetak(senarai.clone())` | beri **salinan penuh** (jika fungsi itu mengambil `Vec<String>`) |

**Peraturan pinjaman:** pada satu masa, sama ada **banyak pembaca** (`&`), atau **satu penulis** (`&mut`). Tidak kedua-duanya. (`&[String]` bermaksud "pinjam sederet `String`"; ia menerima `&senarai`.)

Jangan risau jika ini belum melekat. Hampir semua orang memerlukan beberapa hari. Bab penuh: [Ownership](ownership.md).

---

# BAB 7: Mungkin Tiada, Mungkin Gagal ⚠️

Kod Rust biasa tidak menggunakan `null` atau exception. Kedua-dua keadaan itu ditulis dalam **jenis**:

- `Option<T>`: `Some(nilai)` atau `None`. Mungkin tiada.
- `Result<T, E>`: `Ok(nilai)` atau `Err(sebab)`. Mungkin gagal.

```rust
fn cari(senarai: &[&str], nombor: usize) -> Option<String> {
    let tajuk = senarai.get(nombor)?; // tiada? pulangkan None sekarang
    Some(format!("Jumpa: {tajuk}"))
}

fn baca_nombor(teks: &str) -> Result<usize, String> {
    match teks.parse() {
        Ok(n) => Ok(n),
        Err(_) => Err(format!("{teks:?} bukan nombor")),
    }
}

fn main() {
    let senarai = ["Beli susu", "Bayar bil"];
    println!("{:?}", cari(&senarai, 1));
    println!("{:?}", cari(&senarai, 9));

    for teks in ["1", "abc"] {
        match baca_nombor(teks) {
            Ok(n) => println!("nombor {n}"),
            Err(sebab) => println!("ditolak: {sebab}"),
        }
    }
}
```

```text
Some("Jumpa: Bayar bil")
None
nombor 1
ditolak: "abc" bukan nombor
```

- Anda tidak boleh menggunakan nilai di dalamnya tanpa membukanya dahulu. Itulah sebabnya "terlupa menyemak" menjadi ralat compile.
- **`?`** bermaksud: jika `None` atau `Err`, pulangkan ia sekarang; jika tidak, beri saya isinya.
- `.unwrap()` membuka tanpa menyemak, dan **panic** jika tiada. Sesuai untuk percubaan, bukan untuk input pengguna.

Lagi: [Option & Result](option_result.md), [Error Handling](error_handling.md).

---

# BAB 8: Trait: Janji yang Dikongsi 🎭

**Trait** menyenaraikan apa yang sesuatu jenis **boleh buat**. Fungsi kemudian menerima apa-apa yang menepati janji itu:

```rust
trait Papar {
    fn baris(&self) -> String;
}

struct Kerja {
    tajuk: String,
}

struct Nota {
    isi: String,
}

impl Papar for Kerja {
    fn baris(&self) -> String {
        format!("[ ] {}", self.tajuk)
    }
}

impl Papar for Nota {
    fn baris(&self) -> String {
        format!("📝 {}", self.isi)
    }
}

fn cetak(benda: &impl Papar) {
    println!("{}", benda.baris());
}

fn main() {
    cetak(&Kerja { tajuk: String::from("Beli susu") });
    cetak(&Nota { isi: String::from("Kedai tutup jam 6") });
}
```

```text
[ ] Beli susu
📝 Kedai tutup jam 6
```

Anda sudah menggunakan trait tanpa menyedarinya: `{:?}` berfungsi kerana jenis itu menepati trait `Debug`. Menulis `#[derive(Debug)]` di atas `struct` anda meminta compiler
menulis janji itu untuk anda. Lagi: [Trait System](trait_system.md).

---
# 🔬 Di Bawah Tabir

1. **`cargo run` ialah dua langkah:** `cargo build` (memanggil `rustc`), kemudian menjalankan hasilnya. Jika kod tidak berubah, langkah pertama dilangkau.
2. **Hasilnya fail biasa.** Ia berada dalam `target/debug/`. Komputer lain dengan sistem yang sama boleh menjalankannya tanpa memasang Rust
   (di Windows, ia mungkin memerlukan *Visual C++ Redistributable*).
3. **`target/` boleh dipadam bila-bila masa.** `cargo clean` membuangnya; binaan seterusnya lebih lambat. Jangan masukkannya ke dalam Git.
4. **Semakan jenis dan pinjaman berlaku semasa compile.** Peraturan Bab 6 tidak menambah kerja semasa program berjalan.
5. **Binaan biasa ialah binaan *debug*:** cepat dibina, perlahan berjalan. Sebelum mengukur kelajuan, guna `cargo run --release`.

---

# 🧪 Dari Salah ke Betul: 4 Ralat Hari Pertama

## Ralat 1: folder yang salah

```text
error: could not find `Cargo.toml` in `/projek` or any parent directory
```

**Kenapa:** `cargo` dijalankan di luar projek. Selalunya anda terlupa `cd` selepas `cargo new`. **Betulkan:** `cd senarai_kerja`, dan cuba semula.

## Ralat 2: `println` tanpa `!`

```rust,compile_fail,E0423
fn main() {
    println("Hello, Rust!");
}
```

```text
error[E0423]: cannot find function `println` in this scope
 --> src/main.rs:2:5
  |
2 |     println("Hello, Rust!");
  |     ^^^^^^^ not found in this scope
  |
  = note: a macro named `println` exists in another namespace
help: use `!` to invoke the macro
  |
2 |     println!("Hello, Rust!");
  |            +
```

**Betulkan:** `println!`. Perhatikan `note` itu: compiler sudah meneka apa yang anda maksudkan.

## Ralat 3: `;` yang tertinggal

```rust,compile_fail
fn main() {
    let kerja = "Beli susu"
    println!("{kerja}");
}
```

```text
error: expected `;`, found `println`
 --> src/main.rs:2:28
  |
2 |     let kerja = "Beli susu"
  |                            ^ help: add `;` here
3 |     println!("{kerja}");
  |     ------- unexpected token
```

**Kenapa:** compiler hanya menyedarinya apabila membaca baris 3, tetapi `^` menunjuk ke tempat yang perlu dibetulkan, di baris 2. Baca tanda itu, bukan nama yang disebut.

## Ralat 4: teks bukan nombor

```rust,compile_fail,E0308
fn main() {
    let input = "3";
    let id: u32 = input;
    println!("{id}");
}
```

```text
error[E0308]: mismatched types
 --> src/main.rs:3:19
  |
3 |     let id: u32 = input;
  |             ---   ^^^^^ expected `u32`, found `&str`
  |             |
  |             expected due to this
```

**Kenapa:** `"3"` ialah teks. Rust tidak menukarnya secara senyap. *Expected* ialah apa yang diminta; *found* ialah apa yang anda beri. **Betulkan:** `input.parse()`, dan kendalikan
`Result`-nya ([Bab 7](#bab-7-mungkin-tiada-mungkin-gagal-)).

**Ralat lain minggu pertama:**

| Kod | Maksud | Bab |
|---|---|---|
| `E0384` | menukar nilai tanpa `mut` | [Asas Bahasa](asas_bahasa.md) |
| `E0308`, `found ()` | `;` pada baris terakhir fungsi | [Asas Bahasa](asas_bahasa.md) |
| `E0425` | nama yang salah eja | [Debugging](debugging_guide.md) |
| `E0382` | nilai sudah diberi kepada yang lain | [Ownership](ownership.md) |
| `E0502` | mengubah sesuatu yang masih dibaca | [Ownership](ownership.md) |

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …ada 12 ralat sekali gus? | Betulkan yang **pertama**, dan jalankan semula. Yang lain selalunya kesan daripadanya. |
| …saya dapat `warning`, bukan `error`? | Program tetap berjalan. Baca juga; ia sering menunjukkan bug, seperti nilai yang tidak pernah digunakan. |
| …saya tidak faham satu kod ralat? | `rustc --explain E0596` memberi penjelasan dengan contoh. |
| …program tidak berhenti? | `Ctrl+C`. |
| …`link.exe not found` (Windows)? | Alat binaan C++ belum dipasang: [Setup](#setup). |
| …compile terasa lambat? | Binaan pertama paling lambat. Untuk semakan tanpa binaan, guna `cargo check`: [Tooling](tooling.md). |

---

# 🏗️ Makmal: Todo CLI

Hampir semua Bab, dalam satu program yang berbual dengan anda di terminal.

## Kod Permulaan

`cargo new todo`, kemudian ganti `src/main.rs`. Ia compile tanpa amaran, dan nampak berfungsi:

```rust
use std::io::{self, Write};

#[derive(Debug, PartialEq)]
enum Arahan {
    Tambah(String),
    Selesai(usize),
    Papar,
    Keluar,
}

struct Kerja {
    id: usize,
    tajuk: String,
    siap: bool,
}

/// Teks yang ditaip menjadi Arahan, atau sebab ia ditolak.
fn baca_arahan(teks: &str) -> Result<Arahan, String> {
    // "tambah Beli susu" -> ("tambah", "Beli susu")
    let (kata, baki) = match teks.trim().split_once(' ') {
        Some((kata, baki)) => (kata, baki.trim()),
        None => (teks.trim(), ""),
    };
    match kata {
        "tambah" => Ok(Arahan::Tambah(baki.to_string())),
        "selesai" => Ok(Arahan::Selesai(baki.parse().unwrap_or(0))),
        "papar" => Ok(Arahan::Papar),
        "keluar" => Ok(Arahan::Keluar),
        _ => Err(format!("arahan tidak dikenali: {kata:?}")),
    }
}

/// Tandakan kerja sebagai siap. `false` jika tiada kerja dengan nombor itu.
fn tanda_siap(senarai: &mut [Kerja], id: usize) -> bool {
    for k in senarai {
        if k.id == id {
            return true;
        }
    }
    false
}

fn main() -> io::Result<()> {
    let mut senarai: Vec<Kerja> = Vec::new();
    println!("Arahan: tambah <tajuk> | selesai <nombor> | papar | keluar");

    loop {
        print!("> ");
        io::stdout().flush()?; // paparkan "> " sekarang, sebelum menunggu
        let mut teks = String::new();
        io::stdin().read_line(&mut teks)?;

        match baca_arahan(&teks) {
            Ok(Arahan::Tambah(tajuk)) => {
                let id = senarai.len() + 1;
                println!("Ditambah: {id} {tajuk}");
                senarai.push(Kerja { id, tajuk, siap: false });
            }
            Ok(Arahan::Selesai(id)) => {
                if tanda_siap(&mut senarai, id) {
                    println!("Siap: {id}");
                } else {
                    println!("Tiada kerja nombor {id}");
                }
            }
            Ok(Arahan::Papar) => {
                for k in &senarai {
                    let tanda = if k.siap { 'x' } else { ' ' };
                    println!("[{tanda}] {} {}", k.id, k.tajuk);
                }
            }
            Ok(Arahan::Keluar) => break,
            Err(sebab) => println!("Ditolak: {sebab}"),
        }
    }
    println!("Jumpa lagi!");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tambah_dibaca() {
        assert_eq!(baca_arahan("tambah Beli susu\n"), Ok(Arahan::Tambah("Beli susu".to_string())));
    }

    #[test]
    fn selesai_dibaca() {
        assert_eq!(baca_arahan("selesai  2"), Ok(Arahan::Selesai(2)));
    }

    #[test]
    fn nombor_tiada_dalam_senarai() {
        assert!(!tanda_siap(&mut [], 1));
    }

    #[test]
    fn tambah_tanpa_tajuk_ditolak() {
        assert_eq!(baca_arahan("tambah"), Err("tambah: tajuk tiada".to_string()));
    }

    #[test]
    fn selesai_bukan_nombor_ditolak() {
        assert_eq!(baca_arahan("selesai abc"), Err("selesai: \"abc\" bukan nombor".to_string()));
    }

    #[test]
    fn kerja_benar_benar_ditanda() {
        let mut senarai = [Kerja { id: 1, tajuk: "Beli susu".to_string(), siap: false }];
        assert!(tanda_siap(&mut senarai, 1));
        assert!(senarai[0].siap);
    }
}
```

Bahagian `mod tests` ialah ujian yang sudah siap ditulis; anda tidak perlu mengubahnya. `cargo test` menjalankannya. Sekarang: **3 lulus, 3 gagal.**

## Tugasan

Cuba dahulu dengan `cargo run`: `tambah Beli susu`, `selesai 1`, `papar`. Program kata `Siap: 1`. Betulkah?

1. **`tanda_siap` menipu.** Ia menjawab `true` tanpa menandakan apa-apa.
2. **`selesai abc`** dijawab dengan "Tiada kerja nombor 0". Siapa yang menaip 0? Tolak dengan sebab yang betul.
3. **`tambah`** tanpa tajuk mencipta kerja kosong. Tolak.
4. **Program yang tidak mahu berhenti.** Jalankan `echo papar | cargo run`. Kini input datang daripada arahan lain, bukan papan kekunci, dan ia **tamat** selepas satu baris. Bersedia menekan
   `Ctrl+C`. Kemudian betulkan `main`, supaya arahan yang sama berakhir dengan `Jumpa lagi!`. (Ini tiada ujian; semak dengan tangan.)

**Output yang dijangka** (yang selepas `>` ialah apa yang anda taip):

```text
Arahan: tambah <tajuk> | selesai <nombor> | papar | keluar
> tambah Beli susu
Ditambah: 1 Beli susu
> tambah Bayar bil
Ditambah: 2 Bayar bil
> tambah
Ditolak: tambah: tajuk tiada
> selesai abc
Ditolak: selesai: "abc" bukan nombor
> selesai 9
Tiada kerja nombor 9
> selesai 1
Siap: 1
> papar
[x] 1 Beli susu
[ ] 2 Bayar bil
> keluar
Jumpa lagi!
```

<details>
<summary>💡 Petunjuk 1 — tanda_siap</summary>

Sebelum `return true;`, tukar medan itu: `k.siap = …;`. Ia dibenarkan kerana senarai itu dipinjam dengan `&mut`.
</details>

<details>
<summary>💡 Petunjuk 2 — selesai</summary>

`unwrap_or(0)` membuang ralat. `baki.parse()` memberi `Result`: guna `match` dengan `Ok(id)` dan `Err(_)`, seperti `baca_nombor` dalam Bab 7.
</details>

<details>
<summary>💡 Petunjuk 3 — tambah</summary>

`baki.is_empty()` memberi `bool`. `if … { Err(…) } else { Ok(…) }` ialah satu nilai, jadi ia boleh menjadi cabang `match`.
</details>

<details>
<summary>💡 Petunjuk 4 — input tamat</summary>

`read_line` memulangkan bilangan bait yang dibaca. Enter kosong memberi sekurang-kurangnya 1 (baris baru itu sendiri). Input yang tamat memberi `0`, dan akan terus memberi `0` setiap kali ditanya.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Dua cabang dalam `baca_arahan`:

```rust,ignore
        "tambah" => {
            if baki.is_empty() {
                Err("tambah: tajuk tiada".to_string())
            } else {
                Ok(Arahan::Tambah(baki.to_string()))
            }
        }
        "selesai" => match baki.parse() {
            Ok(id) => Ok(Arahan::Selesai(id)),
            Err(_) => Err(format!("selesai: {baki:?} bukan nombor")),
        },
```

Satu baris dalam `tanda_siap`:

```rust,ignore
        if k.id == id {
            k.siap = true;
            return true;
        }
```

Dan dalam `main`:

```rust,ignore
        if io::stdin().read_line(&mut teks)? == 0 {
            println!();
            break; // input tamat
        }
```

`cargo test` → `6 passed`.

**Kenapa begini:**

- Compiler menerima **keempat-empat** bug itu. Jenisnya betul; maksudnya salah. Itu sebabnya ujian wujud.
- `baca_arahan` tidak mencetak dan tidak membaca papan kekunci. Ia mengambil teks dan memulangkan nilai, jadi ia mudah diuji.
- Bug keempat ialah gelung tanpa henti: paip yang sudah tamat memberi teks kosong, yang "ditolak", selama-lamanya. Anda tidak akan menemuinya dengan papan kekunci;
  ia muncul apabila skrip atau program lain menjalankan app anda.
</details>

## 🏆 Cabaran

1. `papar` pada senarai kosong tidak mencetak apa-apa. Beri mesej.
2. Tambah arahan `tolong`, yang memaparkan senarai arahan. Mulakan dengan `enum`, dan biarkan compiler memberitahu anda apa lagi yang perlu diubah.
3. Tambah arahan `buang <nombor>`. Selepas itu `id = senarai.len() + 1` boleh memberi dua kerja nombor yang sama. Kenapa? Betulkan.
4. Bina program lain dari kosong: buku telefon (nama dan nombor), atau kalkulator yang menolak pembahagian dengan sifar.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
            Ok(Arahan::Papar) => {
                if senarai.is_empty() {
                    println!("Tiada kerja lagi. Cuba: tambah Beli susu");
                }
                for k in &senarai {
                    let tanda = if k.siap { 'x' } else { ' ' };
                    println!("[{tanda}] {} {}", k.id, k.tajuk);
                }
            }
```

Tiada `else` diperlukan: gelung `for` pada senarai kosong memang tidak berjalan. Program yang senyap membuat orang tertanya sama ada ia rosak, jadi beritahu mereka, dan tunjukkan langkah seterusnya.

</details>

<details><summary>Jawapan 2</summary>

Tambah `Tolong,` dalam `enum Arahan`, kemudian `cargo run`:

```text
error[E0004]: non-exhaustive patterns: `Ok(Arahan::Tolong)` not covered
```

Compiler menunjuk kepada `match` dalam `main`. Tambah cabangnya:

```rust,ignore
            Ok(Arahan::Tolong) => papar_tolong(),
```

```rust,ignore
fn papar_tolong() {
    println!("Arahan: tambah <tajuk> | selesai <nombor> | papar | tolong | keluar");
}
```

Kini ia compile, tetapi `tolong` masih dijawab "arahan tidak dikenali". Tempat kedua ialah `baca_arahan`, dan di situ compiler hanya memberi amaran: ``variant `Tolong` is never constructed``. `match` itu memeriksa **teks**, dan cabang `_` sudah menerima semua teks yang lain. Tambah:

```rust,ignore
        "tolong" => Ok(Arahan::Tolong),
```

Panggil `papar_tolong()` pada permulaan `main` juga, menggantikan `println!` yang lama, supaya senarai arahan ditulis di satu tempat sahaja.

</details>

<details><summary>Jawapan 3</summary>

Tambah tiga kerja: nombornya 1, 2, 3. Buang nombor 1. Tinggal dua kerja, jadi kerja seterusnya mendapat 2 + 1 = **3**, nombor yang sudah dipakai. `len()` mengira kerja yang ada sekarang, bukan kerja yang pernah ada.

Simpan nombor seterusnya sendiri, dan jangan sekali-kali mengurangkannya. Di atas `loop`:

```rust,ignore
    let mut id_seterusnya = 1;
```

Dua cabang dalam `main`:

```rust,ignore
            Ok(Arahan::Tambah(tajuk)) => {
                let id = id_seterusnya;
                id_seterusnya += 1;
                println!("Ditambah: {id} {tajuk}");
                senarai.push(Kerja { id, tajuk, siap: false });
            }
            Ok(Arahan::Buang(id)) => {
                if buang(&mut senarai, id) {
                    println!("Dibuang: {id}");
                } else {
                    println!("Tiada kerja nombor {id}");
                }
            }
```

Tambah `Buang(usize),` dalam `enum`, cabang `"buang"` dalam `baca_arahan` (sama seperti `"selesai"`), `buang <nombor>` dalam senarai arahan jawapan 2, dan fungsi ini:

```rust,ignore
/// Buang kerja daripada senarai. `false` jika tiada kerja dengan nombor itu.
fn buang(senarai: &mut Vec<Kerja>, id: usize) -> bool {
    for i in 0..senarai.len() {
        if senarai[i].id == id {
            senarai.remove(i); // buang item pada kedudukan i
            return true; // berhenti: senarai sudah lebih pendek
        }
    }
    false
}
```

`tanda_siap` menerima `&mut [Kerja]`, tetapi `buang` memerlukan `&mut Vec<Kerja>`: yang pertama boleh mengubah isi, hanya yang kedua boleh mengubah **panjang**.

</details>

<details><summary>Jawapan 4</summary>

Mulakan dengan bahagian yang tidak membaca papan kekunci, supaya ia mudah diuji. Untuk kalkulator:

```rust
fn kira(a: f64, tanda: char, b: f64) -> Result<f64, String> {
    match tanda {
        '+' => Ok(a + b),
        '-' => Ok(a - b),
        '*' => Ok(a * b),
        '/' => {
            if b == 0.0 {
                Err("tidak boleh bahagi dengan sifar".to_string())
            } else {
                Ok(a / b)
            }
        }
        _ => Err(format!("tanda tidak dikenali: {tanda}")),
    }
}

fn main() {
    assert_eq!(kira(10.0, '/', 4.0), Ok(2.5));
    assert!(kira(10.0, '/', 0.0).is_err());
    assert!(kira(10.0, '?', 4.0).is_err());
}
```

Semakan sifar itu perlu ditulis sendiri. Pembahagian `f64` dengan sifar tidak panic: ia memberi `inf`. (Untuk nombor bulat, ia panic.)

Kemudian salin `loop` dan `read_line` daripada makmal, dan ganti `baca_arahan` dengan fungsi yang memulangkan `Result<(f64, char, f64), String>`.

Untuk buku telefon, `HashMap<String, String>` memegang nama dan nombor. Guna `String` untuk nombor telefon, bukan `u32`: `012…` akan kehilangan sifar di depannya.

Apa pun yang anda pilih, semak dengan empat soalan daripada makmal ini:

1. Input kosong, input salah, dan nama yang tiada: adakah setiap satu mendapat sebab yang betul?
2. Adakah ia berhenti apabila input tamat (`echo papar | cargo run`)?
3. Adakah `unwrap()` tinggal pada apa-apa yang ditaip pengguna?
4. Bolehkah anda menulis satu `#[test]` tanpa menaip apa-apa?

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `let x = 5; x = 10;` memberi:

- A) `x` menjadi 10  B) ralat semasa program berjalan  C) ralat compile  D) amaran sahaja

<details><summary>Jawapan</summary>

**C** (`E0384`). Tiada `mut`, jadi tiada program yang terhasil.
</details>

**2. Ramal output.**

```rust
fn main() {
    let x = 5;
    let y = x + 3;
    let x = y * 2;
    println!("{x} {y}");
}
```

<details><summary>Jawapan</summary>

`16 8`. `let x` yang kedua ialah shadowing: ikatan baru, dikira daripada `y`.
</details>

**3. Cari bug.** Fungsi ini sepatutnya memulangkan jumlah, tetapi tidak compile: `fn jumlah(a: i32, b: i32) -> i32 { a + b; }`

<details><summary>Jawapan</summary>

Buang `;` selepas `a + b`. Dengan `;`, nilainya dibuang dan fungsi itu tidak memulangkan apa-apa.
</details>

**4. Betulkan.** `cetak(senarai);` diikuti `println!("{senarai:?}");` memberi `E0382`. Fungsi `cetak` hanya membaca.

<details><summary>Jawapan</summary>

Pinjamkan: tukar parameter `cetak` kepada `&[String]`, dan panggil `cetak(&senarai)`. `.clone()` juga compile, tetapi menyalin segala-galanya tanpa sebab.
</details>

**5. Terangkan.** Apa bezanya `Option` dengan `Result`? Beri satu contoh setiap satu daripada makmal atau Bab 7.

<details><summary>Jawapan</summary>

`Option`: mungkin **tiada**, dan itu biasa, seperti mencari kedudukan 9 dalam senarai dua kerja. `Result`: mungkin **gagal**, dan ada sebabnya, seperti `"abc"` yang bukan nombor.
</details>

**6. Senario.** Rakan anda berkata: "Rust compile, jadi program saya betul." Apa jawapan anda?

<details><summary>Jawapan</summary>

Compile bermaksud satu kelas kesilapan tiada, bukan semuanya. Makmal ini compile tanpa satu amaran pun dengan empat bug di dalamnya.
</details>

---

# 📌 Intipati

- Baca ralat dalam empat bahagian: apa, di mana, yang mana, cadangan. Betulkan yang pertama dahulu.
- `let` tetap; `let mut` boleh berubah.
- Baris terakhir tanpa `;` ialah nilai yang dipulangkan.
- `struct` untuk "bersama", `enum` untuk "salah satu", `match` mesti lengkap.
- Beri, atau pinjam dengan `&`. Banyak pembaca, atau satu penulis.
- `Option` untuk mungkin tiada, `Result` untuk mungkin gagal.
- Compile bukan bermaksud betul. Uji.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Tooling](tooling.md) | **Seterusnya:** editor, `fmt`, `clippy` |
| [Cara Berfikir Rust (dari PHP)](thinking_in_rust_from_php.md) | Jika anda datang daripada PHP |
| [Cheat Sheet (PHP → Rust)](cheat-sheet.md) | "Apa setaranya dalam Rust?" |
| [Debugging & Baca Error](debugging_guide.md) | Apabila mesej ralat lebih panjang daripada kod |
| [Asas Bahasa](asas_bahasa.md) | Bab 2 dan 3, dengan terperinci |
| [Glosari](glosari.md) | Istilah dan simbol: `&`, `?`, `::`, `=>` |

Sumber luar: [The Rust Book](https://doc.rust-lang.org/book/), [Rustlings](https://github.com/rust-lang/rustlings), [Rust By Example](https://doc.rust-lang.org/rust-by-example/).

---

*Program pertama anda ditolak kerana satu perkataan. Program kedua compile dengan empat bug. Kedua-duanya pelajaran yang sama: baca, kemudian uji.* 🦀
