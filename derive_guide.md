# 🔧 Derive dalam Rust — Trait Standard Tanpa Boilerplate

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - guna `#[derive]` untuk Debug, Clone/Copy, PartialEq/Eq, PartialOrd/Ord, Hash dan Default
> - tulis Display, Default, Ord atau Hash manual bila derive tidak cukup
> - baca dan betulkan 5 ralat derive yang paling biasa
>
> ➡️ **Seterusnya:** [Type Conversions](type_conversions.md) · 🔗 **Berkaitan:** [Trait System](trait_system.md), [Serde (JSON/TOML)](serde.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk `#[derive(...)]` pada trait standard Rust:
> `Debug`, `Clone`, `Copy`, `PartialEq`/`Eq`, `PartialOrd`/`Ord`, `Hash` dan
> `Default`; cara derive menjana `impl`; serta bila anda perlu menulis impl manual.
>
> Trait itu sendiri, associated type dan dispatch ada dalam
> [Trait System](trait_system.md). Atribut serde ada dalam [Serde](serde.md);
> `thiserror` dan rantaian ralat dalam [Error Handling](error_handling.md);
> `From`/`Into`/`TryFrom` dalam [Type Conversions](type_conversions.md); `macro_rules!`
> dan jenis proc macro yang lain dalam [Macros Deklaratif](macros_declarative.md); `Copy`/`Clone`
> dari sudut ownership dalam [Move, Copy & Clone](move_vs_copy.md); dan `Hash`/`Eq`
> sebagai kunci koleksi dalam [HashMap](hashmap.md) serta [HashSet](hashsets.md).

---

## 🎬 Senario: Katalog yang Terlalu "Pintar"

Anda membina CLI katalog produk untuk sebuah kedai kecil. Setiap produk mempunyai
kod, nama, harga dalam sen, dan kategori:

```text
Produk { kod: "P001", nama: "Kopi", harga_sen: 1250, kategori: Makanan }
```

Rakan sepasukan mencadangkan satu baris ajaib:

```text
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
```

Anda tampal baris itu pada semua jenis. Beberapa minit kemudian, projek tidak
compile dan tingkah laku program pula salah:

- `Copy` ditolak kerana `Produk` mempunyai `String` — data heap tidak boleh disalin
  secara bitwise.
- `#[derive(Ord)]` menyusun produk mengikut **kod** dahulu, bukan harga, kerana
  derive membandingkan field mengikut urutan deklarasi.
- `#[derive(Default)]` memberi `kod: ""`, `nama: ""` dan `harga_sen: 0` — nilai
  lalai yang tidak masuk akal untuk katalog.
- `#[derive(Debug)]` mencetak token API ke log kerana anda letakkan token dalam
  struct yang sama.
- Selepas anda menulis `PartialEq` manual berdasarkan `kod` sahaja, `Hash` yang
  masih di-derive daripada semua field menyebabkan carian `HashMap` gagal walaupun
  `a == b` bernilai `true`.

Menjelang hujung bab ini, anda akan boleh:

- menerangkan apa yang `#[derive(...)]` jana dan mengapa ia bergantung pada field;
- memilih derive yang betul untuk `Debug`, `Clone`/`Copy`, kesamaan, susunan,
  `Hash` dan `Default`;
- mengenal pasti bila derive tidak cukup dan menulis `Display`, `Ord`, `Hash`
  atau `Debug` secara manual;
- membaca ralat derive seperti E0204 dan E0277; dan
- membina **Katalog Produk** dalam makmal — jenis data dengan derive standard,
  susunan harga tersuai, `HashSet` untuk deduplikasi, dan `Debug` yang menyorok
  rahsia.

## 🤔 Fikir Dulu

Cuba jawab dalam kepala sebelum membaca. Jawapan ada dalam bab ini dan dalam
bahagian runtuhan yang ditunjukkan.

1. `#[derive(Debug)]` hanya satu baris. Apakah kod yang sebenarnya dijana oleh
   baris itu, dan mengapa ia gagal jika satu field tiada `Debug`?
2. Mengapa `Copy` memerlukan `Clone`, dan mengapa `String` tidak boleh menjadi
   `Copy` walaupun ia boleh di-`clone()`?
3. `#[derive(PartialOrd, Ord)]` menyusun field mengikut urutan deklarasi. Jika anda
   mahu susunan harga menurun, mengapa derive tidak cukup?
4. Bolehkah `#[derive(Hash)]` bersama `PartialEq` manual yang hanya membandingkan
   `kod`? Kod mungkin compile, tetapi apa yang berlaku pada `HashMap`?
5. Mengapa `Debug` boleh di-derive tetapi `Display` tidak? Apa pula yang berlaku
   apabila anda menulis `#[derive(Default)]` pada enum?

<details>
<summary>💡 Petunjuk</summary>

1. Derive ialah proc macro yang menghasilkan `impl Debug for Jenis { ... }`.
   Setiap field dipanggil melalui `Debug`; jika satu field tiada `Debug`, seluruh
   impl tidak sah. Lihat BAHAGIAN 1 dan 🔬 Di Bawah Tabir.
2. `Copy: Clone` ialah supertrait: setiap jenis `Copy` mesti `Clone`. `String`
   memiliki penimbal heap dan mempunyai `Drop`; menyalin bitwise akan menyebabkan
   double free. Lihat BAHAGIAN 2.
3. Derive membandingkan field pertama, kemudian kedua, dan seterusnya. Untuk
   susunan harga menurun, tulis `Ord`/`PartialOrd` manual. Lihat BAHAGIAN 3.
4. `HashMap` mencari ikut hash dahulu, kemudian `Eq`. Jika `a == b` tetapi
   `hash(a) != hash(b)`, kunci yang sama boleh berada dalam bucket berbeza dan
   carian gagal. Compiler tidak menyemak kontrak ini. Lihat BAHAGIAN 4.
5. `Debug` mempunyai format standard yang boleh dijana; `Display` memerlukan
   keputusan format untuk manusia. `Default` pada enum memerlukan satu varian
   ditanda `#[default]`. Lihat BAHAGIAN 1 dan BAHAGIAN 5.
</details>

## 🗺️ Visual: Satu Baris, Banyak Impl

```text
#[derive(Debug, Clone, PartialEq)]
struct Produk {
    kod: String,
    harga_sen: u32,
}
        │
        ▼
compiler memanggil derive macro (masa kompil, bukan runtime)
        │
        ├── impl Debug for Produk {
        │       fn fmt(&self, f: &mut Formatter) -> fmt::Result { ... }
        │   }
        ├── impl Clone for Produk {
        │       fn clone(&self) -> Produk { ... }
        │   }
        └── impl PartialEq for Produk {
                fn eq(&self, lain: &Produk) -> bool { ... }
            }
```

```text
HIERARKI TRAIT YANG SERING TERLIHAT

  Copy ──requires──▶ Clone
  Eq   ──requires──▶ PartialEq
  Ord  ──requires──▶ Eq + PartialOrd
  Hash ──must agree with──▶ Eq/PartialEq   (compiler TIDAK semak)
  Default ──field-wise──▶ setiap field mesti Default

SUSUNAN DERIVE

  #[derive(PartialOrd, Ord)]
  struct Item { keutamaan: u8, nama: String }

  compare keutamaan dahulu ──▶ jika sama, compare nama
  (bukan: compare nama dahulu, kemudian keutamaan)
```

## 🚗 Analogi: Set Cop Derive

| Konsep | Analogi | Dalam Rust |
|---|---|---|
| `#[derive(Debug)]` | Label teknikal pada kotak: kandungan, jenis, lokasi | `{:?}`, `{:#?}`, `dbg!` |
| `Display` manual | Papan tanda untuk pelanggan: "Kopi — RM12.50" | `impl fmt::Display` |
| `Clone` | Fotokopi dokumen: salinan baharu, data berasingan | `.clone()` |
| `Copy` | Karbon copy: salinan bitwise, murah, tiada ownership baharu | assignment tanpa move |
| `PartialEq`/`Eq` | Peraturan "sama atau tidak" | `==`, `!=`, kunci koleksi |
| `PartialOrd`/`Ord` | Peraturan menyusun fail | `<`, `>`, `.sort()` |
| `Hash` | Nombor indeks kabinet fail | `HashMap`, `HashSet` |
| `Default` | Borang kosong yang telah diisi nilai standard | `Jenis::default()` |
| Custom derive | Cop buatan sendiri untuk keperluan khusus | proc macro `#[proc_macro_derive]` |

> 🔍 Analogi ini membantu intuisi, tetapi derive bukan "sihir runtime". Ia
> menghasilkan kod Rust biasa pada masa kompil. Jika anda mahu melihat kod itu,
> gunakan `cargo expand` (crate `cargo-expand`) atau baca dokumentasi derive.

## Peta Pembelajaran

```text
Bahagian 1  → Debug & Display: dua penonton, dua format
Bahagian 2  → Clone & Copy: salinan eksplisit vs salinan tersirat
Bahagian 3  → PartialEq, Eq, PartialOrd, Ord: kesamaan dan susunan
Bahagian 4  → Hash: kunci koleksi dan kontrak Hash/Eq
Bahagian 5  → Default: nilai lalai yang munasabah
Bahagian 6  → From & Into: penukaran jenis tanpa derive standard
Bahagian 7  → serde: Serialize & Deserialize
Bahagian 8  → thiserror::Error: ralat dengan Display + source
Bahagian 9  → clap, strum, typed-builder, derivative
Bahagian 10 → Custom Derive: proc macro sendiri
🔬          → Di Bawah Tabir: apa yang derive jana
🧪          → Dari Salah ke Betul: 5 ralat derive sebenar
❓          → Apa Jadi Kalau…?
🏗️          → Makmal: Katalog Produk (+ 🏆 Cabaran)
✅          → Semak Kefahaman · 📌 Intipati · 🔗 Sambung Pengetahuan · 📋 Rujukan Pantas
```

## Apa Itu Derive?

`#[derive(...)]` ialah atribut yang meminta compiler menjalankan **derive macro**.
Derive macro membaca definisi struct/enum anda dan menghasilkan blok `impl` biasa.
Tiada refleksi dan tiada kos runtime; semuanya berlaku pada masa kompil.

```rust
#[derive(Debug, Clone, PartialEq)]
struct Pekerja {
    nama: String,
    gaji: u32,
}

fn main() {
    let a = Pekerja { nama: "Ali".into(), gaji: 4500 };
    let b = a.clone();

    println!("{a:?}");
    println!("{}", a == b);
}
```

```text
Pekerja { nama: "Ali", gaji: 4500 }
true
```

Tanpa derive, anda perlu menulis `impl Debug`, `impl Clone` dan `impl PartialEq`
secara manual. Derive menjimatkan boilerplate, tetapi ia hanya berfungsi apabila
**setiap field** memenuhi syarat trait tersebut. Jika satu field tiada `Debug`,
keseluruhan `#[derive(Debug)]` gagal — bukan hanya field itu.

Tiga perkara yang perlu diingat:

- **Derive melihat sintaks, bukan nilai.** Ia tidak tahu "harga 0 tidak munasabah";
  ia hanya menghasilkan `Default` yang memanggil `Default` setiap field.
- **Derive tidak boleh mencipta format baharu.** `Debug` ada format standard;
  `Display` memerlukan keputusan anda.
- **Sesetengah trait tiada derive standard.** `From`, `Into`, `Display`, `Drop`
  dan trait domain anda ditulis manual (atau melalui crate pihak ketiga).

---

# BAHAGIAN 1: Debug & Display 🖨️

## Debug — Untuk Programmer

```rust
// #[derive(Debug)] → auto-implement Debug trait
// Membolehkan: {:?} dan {:#?} formatting
// Membolehkan: dbg!() macro

#[derive(Debug)]
struct Pekerja {
    nama: String,
    id: u32,
    gaji: f64,
    aktif: bool,
}

#[derive(Debug)]
enum StatusKehadiran {
    Hadir,
    Tidak { sebab: String },
    Cuti { hari: u32 },
}

// Nested struct — semua field mesti implement Debug!
#[derive(Debug)]
struct Jabatan {
    nama: String,
    ketua: Pekerja,          // Pekerja sudah ada Debug ✔
    ahli: Vec<Pekerja>,      // Vec<T> ada Debug kalau T ada Debug ✔
    status: StatusKehadiran, // StatusKehadiran ada Debug ✔
}

fn main() {
    let p = Pekerja {
        nama: "Ali Ahmad".into(),
        id: 1001,
        gaji: 4500.0,
        aktif: true,
    };
    let s = StatusKehadiran::Tidak {
        sebab: "sakit".into(),
    };
    let jabatan = Jabatan {
        nama: "ICT".into(),
        ketua: Pekerja {
            nama: "Siti".into(),
            id: 1002,
            gaji: 6000.0,
            aktif: true,
        },
        ahli: vec![p],
        status: s,
    };

    // {:?} — compact, satu baris
    println!("{:?}", jabatan.ketua);

    // {:#?} — pretty print, multi-line
    println!("{:#?}", jabatan.ketua);

    // dbg! — cetak nilai + nama pemboleh ubah + lokasi fail:baris
    dbg!(&jabatan.status);
}
```

```text
Pekerja { nama: "Siti", id: 1002, gaji: 6000.0, aktif: true }
Pekerja {
    nama: "Siti",
    id: 1002,
    gaji: 6000.0,
    aktif: true,
}
[src/main.rs:58:5] &jabatan.status = Tidak {
    sebab: "sakit",
}
```

`Debug` sesuai untuk log, ujian dan diagnostik. Ia tidak semestinya format yang
anda mahu tunjukkan kepada pengguna. Untuk itu, gunakan `Display`.

## Display — Untuk Pengguna

```rust
// Display TIDAK boleh derive — kena implement manual!
// Sebab: Rust tidak tahu FORMAT yang anda nak
// (berbeza dari Debug yang ada format standard)

use std::fmt;

#[derive(Debug)]
struct Ringgit(f64);

impl fmt::Display for Ringgit {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "RM{:.2}", self.0)
    }
}

#[derive(Debug)]
struct TitikGPS {
    lat: f64,
    lon: f64,
}

impl fmt::Display for TitikGPS {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "({:.6}°N, {:.6}°E)", self.lat, self.lon)
    }
}

fn main() {
    let harga = Ringgit(49.90);
    println!("{}", harga);   // RM49.90   ← Display (mesra pengguna)
    println!("{:?}", harga); // Ringgit(49.9) ← Debug (untuk programmer)

    let lokasi = TitikGPS {
        lat: 6.0538,
        lon: 102.2503,
    };
    println!("{}", lokasi);  // (6.053800°N, 102.250300°E)
    println!("{:?}", lokasi); // TitikGPS { lat: 6.0538, lon: 102.2503 }
}
```

```text
RM49.90
Ringgit(49.9)
(6.053800°N, 102.250300°E)
TitikGPS { lat: 6.0538, lon: 102.2503 }
```

| Ciri | `Debug` | `Display` |
|---|---|---|
| Boleh derive? | Ya | Tidak (standard library) |
| Format | Standard, untuk diagnostik | Anda tentukan |
| Specifier | `{:?}`, `{:#?}` | `{}` |
| `dbg!` | Ya | Tidak |
| Contoh | `Pekerja { nama: "Ali" }` | `Ali (RM4500.00)` |

## 🧠 Brain Teaser #1

Kenapa kod ini tidak compile?

```rust,compile_fail,E0277
struct TanpaDebug;

#[derive(Debug)]
struct Rekod {
    nama: String,
    data: TanpaDebug,
}

fn main() {}
```

<details>
<summary>👀 Jawapan</summary>

`#[derive(Debug)]` menjana kod yang memanggil `Debug` untuk **setiap** field.
`TanpaDebug` tidak melaksanakan `Debug`, jadi keseluruhan impl `Debug for Rekod`
tidak sah. Compiler menunjukkan field yang bermasalah dan mencadangkan
`#[derive(Debug)]` pada `TanpaDebug`.

Nota: jangan andaikan jenis standard tertentu tiada `Debug` — sesetengah jenis
seperti `MutexGuard` kini mempunyai `Debug`. Cara paling selamat ialah cuba compile
atau semak dokumentasi. Contoh yang jelas ialah jenis anda sendiri yang belum
menerima `#[derive(Debug)]`.

**Penyelesaian 1 — derive pada field:**

```rust
#[derive(Debug)]
struct TanpaDebug;

#[derive(Debug)]
struct Rekod {
    nama: String,
    data: TanpaDebug,
}

fn main() {
    let r = Rekod {
        nama: "laporan".into(),
        data: TanpaDebug,
    };
    println!("{r:?}");
}
```

```text
Rekod { nama: "laporan", data: TanpaDebug }
```

**Penyelesaian 2 — impl Debug manual untuk menyorok atau menggantikan field:**

```rust
use std::fmt;

struct TanpaDebug;

struct Rekod {
    nama: String,
    data: TanpaDebug,
}

impl fmt::Debug for Rekod {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Rekod")
            .field("nama", &self.nama)
            .field("data", &"<tiada Debug>")
            .finish()
    }
}

fn main() {
    let r = Rekod {
        nama: "laporan".into(),
        data: TanpaDebug,
    };
    println!("{r:?}");
}
```

```text
Rekod { nama: "laporan", data: "<tiada Debug>" }
```

**Peraturan:** `#[derive(Debug)]` berfungsi **hanya jika semua field implement
Debug**. Jika tidak, sama ada derive pada field itu, atau tulis `impl Debug`
manual dan kawal apa yang dipaparkan.

</details>

---

# BAHAGIAN 2: Clone & Copy 🧬

## Clone — Explicit Deep Copy

```rust
// #[derive(Clone)] → implement Clone trait
// Membolehkan: .clone() untuk buat salinan penuh

#[derive(Debug, Clone)]
struct Konfigurasi {
    host: String,      // String implement Clone ✔
    port: u16,         // u16 implement Clone ✔
    pilihan: Vec<String>, // Vec<String> implement Clone ✔
}

#[derive(Debug, Clone)]
struct Sambungan {
    config: Konfigurasi, // Konfigurasi kita ada Clone ✔
    id: u32,
}

fn main() {
    let cfg = Konfigurasi {
        host: "localhost".into(),
        port: 8080,
        pilihan: vec!["ssl".into(), "timeout=30".into()],
    };

    let mut cfg2 = cfg.clone(); // salinan penuh — data berasingan!
    cfg2.pilihan.push("debug".into());

    println!("cfg  : {:?}", cfg.pilihan);
    println!("cfg2 : {:?}", cfg2.pilihan);
    println!("host sama? {}", cfg.host == cfg2.host);

    let sambungan = Sambungan {
        config: cfg,
        id: 1,
    };
    println!("{sambungan:?}");
}
```

```text
cfg  : ["ssl", "timeout=30"]
cfg2 : ["ssl", "timeout=30", "debug"]
host sama? true
Sambungan { config: Konfigurasi { host: "localhost", port: 8080, pilihan: ["ssl", "timeout=30"] }, id: 1 }
```

`Clone` ialah salinan **eksplisit**. Anda memanggil `.clone()` dan menerima nilai
baharu. Untuk jenis yang memiliki heap (`String`, `Vec<T>`), salinan itu biasanya
mengalokasikan memori baharu dan menyalin kandungan. Itulah sebabnya `clone()`
boleh menjadi mahal dalam gelung panas.

> 📝 `#[derive(Clone)]` memerlukan setiap field melaksanakan `Clone`. Untuk jenis
> generik, derive menambah bound yang sepadan (lihat 🔬 Di Bawah Tabir).

## Copy — Implicit Automatic Copy

```rust
// #[derive(Copy, Clone)] → implement Copy trait
// Copy mesti disertai Clone!
// Membolehkan: assignment auto-copy (tiada move)
// Syarat: SEMUA field mesti Copy, dan jenis itu tiada Drop.
// (Jenis yang memiliki heap, seperti String/Vec, ada Drop, jadi tak boleh Copy.)

// ✔ Boleh derive Copy — semua field adalah Copy types
#[derive(Debug, Clone, Copy)]
struct Titik {
    x: f64, // f64 implement Copy ✔
    y: f64, // f64 implement Copy ✔
}

#[derive(Debug, Clone, Copy)]
struct Warna {
    r: u8, // u8 implement Copy ✔
    g: u8,
    b: u8,
}

fn luas_lingkaran(_pusat: Titik, r: f64) -> f64 {
    std::f64::consts::PI * r * r
}

fn main() {
    let t1 = Titik { x: 3.0, y: 4.0 };
    let t2 = t1;          // COPY — bukan move!
    println!("{:?}", t1); // ✔ t1 masih valid (Copy type)
    println!("{:?}", t2);

    luas_lingkaran(t1, 5.0); // t1 di-copy ke fungsi
    println!("{:?}", t1);    // ✔ t1 masih valid!

    let w = Warna { r: 255, g: 128, b: 0 };
    let w2 = w;
    println!("{:?} {:?}", w, w2);
}
```

```text
Titik { x: 3.0, y: 4.0 }
Titik { x: 3.0, y: 4.0 }
Titik { x: 3.0, y: 4.0 }
Warna { r: 255, g: 128, b: 0 } Warna { r: 255, g: 128, b: 0 }
```

`Copy` bermaksud nilai boleh disalin **secara bitwise** tanpa logik tambahan.
Apabila anda menulis `let t2 = t1;`, `t1` tidak dianggap dipindahkan; kedua-duanya
kekal sah. Itulah sebabnya `Copy` hanya dibenarkan untuk jenis tanpa pemilikan
heap dan tanpa `Drop`.

`Copy` bukan pilihan lalai. Anda mesti menulis `#[derive(Copy, Clone)]` (atau
`impl Copy` manual bersama `impl Clone`). `Copy: Clone` ialah supertrait, jadi
`#[derive(Copy)]` tanpa `Clone` tidak cukup — anda akan lihat ralat itu dalam
BAHAGIAN 🧪.

## Copy vs Clone — Perbandingan

```text
                Copy                    Clone
────────────────────────────────────────────────────────
Cara kerja      Implicit (auto)         Explicit (.clone())
Kos             Sangat murah (memcopy)  Mungkin mahal (heap alloc)
Bila berlaku    Bila assign/pass         Bila panggil .clone()
Data            Stack sahaja            Stack + Heap
Contoh          i32, f64, bool, &T      String, Vec<T>
Constraint      Semua field Copy        Semua field Clone
Dengan apa      Copy + Clone            Clone sahaja
Drop            Tidak dibenarkan        Dibenarkan
```

> ⚠️ Jangan derive `Copy` pada jenis yang memiliki sumber seperti `String`,
> `Vec<T>`, `File` atau `MutexGuard`. Walaupun kod itu compile, ia akan melanggar
> model ownership dan boleh menyebabkan double free. Compiler menghalangnya
> melalui syarat `Copy` dan `Drop`.

---

# BAHAGIAN 3: PartialEq, Eq, PartialOrd, Ord ⚖️

## PartialEq & Eq — Kesamaan

```rust
// #[derive(PartialEq)] → membolehkan == dan !=
// #[derive(Eq)]        → Eq ⊃ PartialEq (untuk HashMap key, total equality)

#[derive(Debug, Clone, PartialEq)]
struct PenggunaId {
    id: u32,
    nama: String,
}

#[derive(Debug, PartialEq)]
enum Status {
    Aktif,
    Tidak,
    Pending,
}

fn main() {
    let u1 = PenggunaId { id: 1, nama: "Ali".into() };
    let u2 = PenggunaId { id: 1, nama: "Ali".into() };
    let u3 = PenggunaId { id: 2, nama: "Siti".into() };

    println!("{}", u1 == u2); // true  — semua field sama
    println!("{}", u1 == u3); // false — id berbeza
    println!("{}", u1 != u3); // true

    // PartialEq dalam match/if
    let s = Status::Aktif;
    if s == Status::Aktif {
        println!("Aktif!");
    }

    // Kenapa PartialEq bukan terus Eq?
    // f64 implement PartialEq tapi BUKAN Eq
    // kerana: f64::NAN != f64::NAN  (NaN tidak sama dengan NaN!)
    let nan = f64::NAN;
    println!("{}", nan == nan); // false! (NaN != NaN)

    // Eq = total equality (a == a sentiasa true)
    // PartialEq = partial equality (a == a mungkin tidak true — untuk NaN)

    // Kalau nak guna sebagai HashMap key — perlu Eq!
    use std::collections::HashMap;

    #[derive(Debug, PartialEq, Eq, Hash)]
    struct Key {
        id: u32,
    }

    let mut map = HashMap::new();
    map.insert(Key { id: 1 }, "satu");
    println!("{:?}", map.get(&Key { id: 1 }));
}
```

```text
true
false
true
Aktif!
false
Some("satu")
```

`PartialEq` ialah janji "boleh dibandingkan untuk kesamaan". `Eq` ialah penanda
bahawa kesamaan itu **total**: setiap nilai sama dengan dirinya sendiri dan
perbandingan tidak menghasilkan `None`. `f64` hanya `PartialEq` kerana `NaN`;
`i32`, `String`, `&str` dan enum biasa boleh `Eq`.

`HashMap` memerlukan `Eq` (dan `Hash`) kerana ia perlu menjamin kunci yang sama
sentiasa dijumpai. `PartialEq` sahaja tidak cukup untuk kunci koleksi.

## PartialOrd & Ord — Perbandingan

```rust
// #[derive(PartialOrd)] → membolehkan <, >, <=, >=
// #[derive(Ord)]        → membolehkan .sort(), .max(), .min()

// Perlu ada PartialEq untuk PartialOrd
// Perlu ada Eq untuk Ord

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Versi {
    major: u32,
    minor: u32,
    patch: u32,
}

fn main() {
    let v1 = Versi { major: 1, minor: 0, patch: 0 };
    let v2 = Versi { major: 1, minor: 2, patch: 0 };
    let v3 = Versi { major: 2, minor: 0, patch: 0 };

    // Comparison — ikut urutan field dalam struct!
    println!("{}", v1 < v2);  // true  (1.0.0 < 1.2.0)
    println!("{}", v2 < v3);  // true  (1.2.0 < 2.0.0)
    println!("{}", v1 <= v1); // true

    // Sort Vec — perlu Ord!
    let mut versi = vec![v3.clone(), v1.clone(), v2.clone()];
    versi.sort();
    println!("{:?}", versi);

    // Max dan Min
    let terbaru = versi.iter().max().unwrap();
    println!("Terbaru: {:?}", terbaru);

    // PERHATIAN: #[derive(PartialOrd)] bandingkan field MENGIKUT URUTAN!
    // Field pertama dibandingkan dulu, kemudian kedua, dst.
    // Kalau nak order berbeza → implement manual!
}
```

```text
true
true
true
[Versi { major: 1, minor: 0, patch: 0 }, Versi { major: 1, minor: 2, patch: 0 }, Versi { major: 2, minor: 0, patch: 0 }]
Terbaru: Versi { major: 2, minor: 0, patch: 0 }
```

`PartialOrd` membenarkan perbandingan yang mungkin tidak lengkap (contohnya `f64`
dengan `NaN`). `Ord` menjanjikan susunan total dan konsisten dengan `Eq`. Anda
memerlukan `Ord` untuk `.sort()`, `BTreeMap`, `BinaryHeap` dan operasi yang
memerlukan susunan penuh.

> ⚠️ Anda tidak boleh derive `Ord` pada struct yang mempunyai field `f64`, kerana
> `f64` bukan `Ord`. Gunakan `PartialOrd` sahaja, atau tukar kepada integer
> (contohnya sen), atau tulis `Ord` manual dengan peraturan `NaN` yang jelas.

## Custom Ordering

```rust
use std::cmp::Ordering;

#[derive(Debug, Eq, PartialEq, Clone)]
struct Pekerja {
    nama: String,
    gaji: u32,
    skor: u32,
}

// Sort mengikut gaji (descending), kemudian nama (ascending)
impl Ord for Pekerja {
    fn cmp(&self, lain: &Self) -> Ordering {
        lain.gaji
            .cmp(&self.gaji) // lain.gaji vs self.gaji = descending
            .then_with(|| self.nama.cmp(&lain.nama))
            .then_with(|| self.skor.cmp(&lain.skor))
    }
}

impl PartialOrd for Pekerja {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain))
    }
}

fn main() {
    let mut pekerja = vec![
        Pekerja { nama: "Ali".into(), gaji: 4500, skor: 85 },
        Pekerja { nama: "Siti".into(), gaji: 6000, skor: 92 },
        Pekerja { nama: "Amin".into(), gaji: 3800, skor: 78 },
        Pekerja { nama: "Aisyah".into(), gaji: 4500, skor: 88 },
    ];

    pekerja.sort(); // sort mengikut gaji descending, tie-break nama
    for p in &pekerja {
        println!("{}: RM{} (skor {})", p.nama, p.gaji, p.skor);
    }

    // sort_by untuk order berbeza tanpa implement Ord
    pekerja.sort_by_key(|p| p.skor); // sort by skor ascending
    pekerja.sort_by(|a, b| b.skor.cmp(&a.skor)); // sort by skor descending
}
```

```text
Siti: RM6000 (skor 92)
Aisyah: RM4500 (skor 88)
Ali: RM4500 (skor 85)
Amin: RM3800 (skor 78)
```

Perhatikan tie-break: `Ali` dan `Aisyah` sama gaji, jadi `nama` menentukan susunan.
Tanpa tie-break, `Ord` akan mengembalikan `Equal` untuk dua pekerja yang berbeza,
yang melanggar kontrak `Eq`/`Ord`. Setiap perbandingan manual perlu konsisten
dengan `PartialEq`: jika `a == b` maka `cmp(a, b) == Equal`; jika `a != b` maka
`cmp` tidak boleh `Equal`.

## 🧠 Brain Teaser #2

Apakah hasil sort ini, dan kenapa?

```rust
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
struct Item {
    keutamaan: u8,
    nama: String,
}

fn main() {
    let mut items = vec![
        Item { keutamaan: 3, nama: "Zara".into() },
        Item { keutamaan: 1, nama: "Mia".into() },
        Item { keutamaan: 3, nama: "Ali".into() },
        Item { keutamaan: 1, nama: "Bob".into() },
        Item { keutamaan: 2, nama: "Siti".into() },
    ];

    items.sort();
    for i in &items {
        println!("{:?}", i);
    }
}
```

<details>
<summary>👀 Jawapan</summary>

Output:

```text
Item { keutamaan: 1, nama: "Bob" }
Item { keutamaan: 1, nama: "Mia" }
Item { keutamaan: 2, nama: "Siti" }
Item { keutamaan: 3, nama: "Ali" }
Item { keutamaan: 3, nama: "Zara" }
```

**Kenapa?** `#[derive(Ord)]` bandingkan field **mengikut urutan deklarasi** dalam
struct:

1. Bandingkan `keutamaan` dahulu.
2. Kalau `keutamaan` sama, bandingkan `nama` (susunan abjad).

Jadi `keutamaan: 1, nama: "Bob"` < `keutamaan: 1, nama: "Mia"` kerana
`"Bob" < "Mia"`. Jika anda mahu sort mengikut `keutamaan` sahaja (abaikan `nama`),
tulis `Ord` manual atau gunakan `sort_by_key(|i| i.keutamaan)`.

</details>

---

# BAHAGIAN 4: Hash 🔑

## Hash — Untuk HashMap & HashSet

```rust
use std::collections::{HashMap, HashSet};

// #[derive(Hash)] → membolehkan guna sebagai key dalam HashMap/HashSet
// Perlu juga: PartialEq + Eq

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct PengecamPekerja {
    no_pekerja: String,
    bahagian: String,
}

// Enum pun boleh derive Hash!
#[derive(Debug, PartialEq, Eq, Hash, Clone)]
enum Bahagian {
    ICT,
    HR,
    Kewangan,
    Pertanian,
}

fn main() {
    // Guna sebagai HashMap key
    let mut direktori: HashMap<PengecamPekerja, String> = HashMap::new();

    direktori.insert(
        PengecamPekerja {
            no_pekerja: "P001".into(),
            bahagian: "ICT".into(),
        },
        "Ali Ahmad".into(),
    );
    direktori.insert(
        PengecamPekerja {
            no_pekerja: "P002".into(),
            bahagian: "HR".into(),
        },
        "Siti Hawa".into(),
    );

    // Cari
    let kunci = PengecamPekerja {
        no_pekerja: "P001".into(),
        bahagian: "ICT".into(),
    };
    println!("{:?}", direktori.get(&kunci)); // Some("Ali Ahmad")

    // Guna dalam HashSet
    let mut bahagian_set: HashSet<Bahagian> = HashSet::new();
    bahagian_set.insert(Bahagian::ICT);
    bahagian_set.insert(Bahagian::HR);
    bahagian_set.insert(Bahagian::ICT); // duplikat — diabaikan!
    println!("{}", bahagian_set.len()); // 2

    // PERATURAN PENTING:
    // Jika a == b, maka hash(a) == hash(b) MESTI benar!
    // (tapi hash(a) == hash(b) tidak bermakna a == b — collision boleh berlaku)
    // Bila implement PartialEq manual, Hash pun mesti manual!
}
```

```text
Some("Ali Ahmad")
2
```

`Hash` menukar nilai kepada nombor hash yang digunakan oleh `HashMap`/`HashSet`.
Kontraknya:

```text
a == b  ⇒  hash(a) == hash(b)
```

Arah sebaliknya **tidak** benar: dua nilai berbeza boleh mempunyai hash yang sama
(hash collision). `HashMap` mengendalikan collision dengan membandingkan `Eq`
dalam bucket. Tetapi jika `a == b` dan hash berbeza, `HashMap` tidak akan mencari
bucket yang betul dan carian gagal.

`#[derive(Hash)]` boleh compile tanpa `Eq`/`PartialEq`, tetapi `HashMap` dan
`HashSet` memerlukan ketiga-tiganya untuk kunci yang betul. Compiler tidak
menyemak konsistensi `Hash` dengan `PartialEq` manual anda.

## Custom Hash — Bila Nak Hash Sebahagian Field

```rust
use std::collections::HashMap;
use std::hash::{Hash, Hasher};

// Hash hanya berdasarkan 'id', bukan 'nama'
#[derive(Debug)]
struct Pengguna {
    id: u32,
    nama: String, // nama boleh berubah, id tidak
}

// PartialEq berdasarkan id sahaja
impl PartialEq for Pengguna {
    fn eq(&self, lain: &Self) -> bool {
        self.id == lain.id
    }
}
impl Eq for Pengguna {}

// Hash berdasarkan id sahaja — MESTI konsisten dengan PartialEq!
impl Hash for Pengguna {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.id.hash(state); // hanya hash id
        // tidak hash nama — sebab PartialEq hanya guna id
    }
}

fn main() {
    let p1 = Pengguna {
        id: 1,
        nama: "Ali".into(),
    };
    let p2 = Pengguna {
        id: 1,
        nama: "Ali Ahmad".into(),
    }; // nama berbeza!

    // p1 == p2 kerana id sama
    println!("{}", p1 == p2); // true

    let mut map: HashMap<Pengguna, String> = HashMap::new();
    map.insert(p1, "Jabatan ICT".into());

    // Cari dengan p2 (id sama, nama berbeza) — BERJAYA!
    let cari = Pengguna {
        id: 1,
        nama: "nama tidak penting".into(),
    };
    println!("{:?}", map.get(&cari)); // Some("Jabatan ICT")
}
```

```text
true
Some("Jabatan ICT")
```

Jika anda menulis `PartialEq` manual berdasarkan `id` tetapi membiarkan
`#[derive(Hash)]` menghash `id` **dan** `nama`, `p1 == p2` masih `true`, tetapi
hash mereka berbeza. `HashMap` mungkin meletakkan `p1` dalam bucket A dan mencari
`p2` dalam bucket B; carian mengembalikan `None` walaupun kunci "sama". Itulah
sebab `PartialEq`, `Eq` dan `Hash` mesti ditulis bersama apabila anda menukar
peraturan kesamaan.

> 📝 Jika anda hanya perlu menyembunyikan field daripada `Debug`, jangan ubah
> `PartialEq`/`Hash`. Gunakan `Debug` manual atau `derivative` (BAHAGIAN 9).
> Perubahan pada `Eq`/`Hash` mengubah maksud kunci koleksi.

---

# BAHAGIAN 5: Default 📋

## Default — Nilai Lalai

```rust
// #[derive(Default)] → implement Default trait
// Membolehkan: Type::default() atau Default::default()
// Semua field mesti implement Default!

// Default values:
// bool → false
// integer → 0
// float → 0.0
// String → ""
// Vec → vec![]
// Option → None
// () → ()

#[derive(Debug, Default)]
struct Tetapan {
    debug: bool,           // false
    log_level: u8,         // 0
    nama_server: String,   // ""
    pilihan: Vec<String>,  // []
    tamat_saat: Option<u32>, // None
}

fn main() {
    // Cara 1: ::default()
    let t = Tetapan::default();
    println!("{:#?}", t);

    // Cara 2: Struct update syntax — guna default untuk field yang tidak dinyatakan
    let t2 = Tetapan {
        debug: true,
        log_level: 2,
        ..Tetapan::default() // baki guna default
    };
    println!("{:#?}", t2);

    // Dalam fungsi yang mungkin tiada parameter
    fn buat_dengan_pilihan(tetapan: Option<Tetapan>) -> Tetapan {
        tetapan.unwrap_or_default() // guna default kalau None!
    }

    let t3 = buat_dengan_pilihan(None);
    println!("{:?}", t3.debug); // false
}
```

```text
Tetapan {
    debug: false,
    log_level: 0,
    nama_server: "",
    pilihan: [],
    tamat_saat: None,
}
Tetapan {
    debug: true,
    log_level: 2,
    nama_server: "",
    pilihan: [],
    tamat_saat: None,
}
false
```

`#[derive(Default)]` menghasilkan nilai lalai **field demi field**. Ia tidak
memahami domain anda. Untuk `Tetapan`, `log_level: 0` mungkin bermakna "senyap"
dan `nama_server: ""` mungkin tidak sah. Jika nilai lalai perniagaan berbeza,
tulis `impl Default` manual.

## Custom Default

```rust
// Kalau nilai default bukan 0/false/"", implement manual!

#[derive(Debug)]
struct KonfigServer {
    host: String,
    port: u16,
    workers: u32,
    debug: bool,
}

impl Default for KonfigServer {
    fn default() -> Self {
        KonfigServer {
            host: "0.0.0.0".into(), // bukan ""
            port: 8080,              // bukan 0
            workers: 4,              // bukan 0
            debug: false,
        }
    }
}

fn main() {
    let cfg = KonfigServer::default();
    println!("{}:{}", cfg.host, cfg.port); // 0.0.0.0:8080

    // Override sebahagian
    let cfg_dev = KonfigServer {
        debug: true,
        port: 3000,
        ..KonfigServer::default()
    };
    println!(
        "{}:{} debug={}",
        cfg_dev.host, cfg_dev.port, cfg_dev.debug
    );
    // 0.0.0.0:3000 debug=true
}
```

```text
0.0.0.0:8080
0.0.0.0:3000 debug=true
```

## Default pada Enum

Sejak Rust 1.62, enum boleh derive `Default` jika satu varian unit ditanda
`#[default]`:

```rust
#[derive(Debug, Default, PartialEq, Eq)]
enum Kategori {
    #[default]
    Umum,
    Makanan,
    Elektronik,
}

fn main() {
    println!("{:?}", Kategori::default());
    assert_eq!(Kategori::default(), Kategori::Umum);
}
```

```text
Umum
```

Hanya satu varian boleh `#[default]`, dan varian itu mesti unit (tiada field).
Untuk enum dengan data, tulis `impl Default` manual supaya anda memilih nilai
field yang munasabah.

---

# BAHAGIAN 6: From & Into 🔄

## From — Conversion

```rust
// From TIDAK boleh derive secara standard.
// Perlu implement manual.
// TAPI, bila implement From<A> for B,
// Rust AUTO-derive Into<B> for A!

#[derive(Debug)]
struct Meter(f64);

#[derive(Debug)]
struct Kilometer(f64);

// Implement From — dapat Into percuma!
impl From<Meter> for Kilometer {
    fn from(m: Meter) -> Self {
        Kilometer(m.0 / 1000.0)
    }
}

impl From<Kilometer> for Meter {
    fn from(k: Kilometer) -> Self {
        Meter(k.0 * 1000.0)
    }
}

fn main() {
    let m = Meter(1500.0);

    // Guna From
    let km = Kilometer::from(Meter(1500.0));
    println!("{:?}", km); // Kilometer(1.5)

    // Guna Into (auto-derived!)
    let km2: Kilometer = Meter(2000.0).into();
    println!("{:?}", km2); // Kilometer(2.0)

    // Arah sebaliknya juga berfungsi
    let m2: Meter = Kilometer(3.0).into();
    println!("{:?}", m2); // Meter(3000.0)
}
```

```text
Kilometer(1.5)
Kilometer(2.0)
Meter(3000.0)
```

`From` dan `Into` bukan derive standard. Anda menulis `impl From<A> for B`, dan
standard library menyediakan blanket impl:

```text
impl<T, U> Into<U> for T
where
    U: From<T>,
```

Sebab itu anda tidak perlu menulis `impl Into<Kilometer> for Meter` apabila
`Kilometer: From<Meter>` sudah wujud. Jika penukaran boleh gagal, gunakan
`TryFrom`/`TryInto` dan pulangkan `Result`. Butiran penuh ada dalam
[Type Conversions](type_conversions.md).

---

# BAHAGIAN 7: serde — Serialize & Deserialize 📦

## serde::Serialize & Deserialize

```toml
# Cargo.toml
[dependencies]
serde      = { version = "1", features = ["derive"] }
serde_json = "1"
```

```rust
use serde::{Deserialize, Serialize};

// #[derive(Serialize)]   → boleh convert ke JSON/TOML/dll
// #[derive(Deserialize)] → boleh convert dari JSON/TOML/dll

#[derive(Debug, Serialize, Deserialize, Clone, PartialEq)]
struct Pekerja {
    id: u32,
    nama: String,
    gaji: f64,
    aktif: bool,

    // Optional field
    emel: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
enum StatusPekerja {
    Tetap,
    Kontrak,
    Percubaan,
}

// Dengan serde attributes
#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")] // field jadi camelCase dalam JSON
struct PekerjaAPI {
    nama_penuh: String,    // → "namaPenuh"
    no_kakitangan: String, // → "noKakitangan"
    tarikh_lahir: String,  // → "tarikhLahir"

    #[serde(skip_serializing_if = "Option::is_none")]
    no_telefon: Option<String>, // skip kalau None dalam JSON

    #[serde(default)]
    aktif: bool, // default false kalau tiada dalam JSON

    #[serde(rename = "dept")] // guna nama "dept" dalam JSON
    bahagian: String,
}

fn main() {
    let p = Pekerja {
        id: 1,
        nama: "Ali Ahmad".into(),
        gaji: 4500.0,
        aktif: true,
        emel: Some("ali@email.com".into()),
    };

    // Serialize → JSON
    let json = serde_json::to_string_pretty(&p).unwrap();
    println!("{}", json);

    // Deserialize ← JSON
    let json_input = r#"{
        "id": 2,
        "nama": "Siti Hawa",
        "gaji": 3800.0,
        "aktif": false,
        "emel": null
    }"#;

    let p2: Pekerja = serde_json::from_str(json_input).unwrap();
    println!("{:?}", p2);

    // Serialize ← struct dengan attributes
    let api = PekerjaAPI {
        nama_penuh: "Ali Ahmad".into(),
        no_kakitangan: "P001".into(),
        tarikh_lahir: "1990-01-15".into(),
        no_telefon: None, // akan di-skip dalam JSON
        aktif: true,
        bahagian: "ICT".into(),
    };

    println!("{}", serde_json::to_string_pretty(&api).unwrap());

    let _ = StatusPekerja::Tetap;
}
```

```text
{
  "id": 1,
  "nama": "Ali Ahmad",
  "gaji": 4500.0,
  "aktif": true,
  "emel": "ali@email.com"
}
Pekerja { id: 2, nama: "Siti Hawa", gaji: 3800.0, aktif: false, emel: None }
{
  "namaPenuh": "Ali Ahmad",
  "noKakitangan": "P001",
  "tarikhLahir": "1990-01-15",
  "aktif": true,
  "dept": "ICT"
}
```

Perhatikan `no_telefon` tidak muncul kerana nilainya `None` dan
`skip_serializing_if = "Option::is_none"`. Jika `no_telefon` diisi `Some("...")`,
ia akan diserialisasi sebagai `"noTelefon"` kerana `rename_all = "camelCase"`
(attribute `skip_serializing_if` tidak mengubah namanya).

`#[serde(...)]` ialah **helper attribute** yang didaftarkan oleh derive macro
serde. Atribut itu tidak bermakna tanpa `#[derive(Serialize)]` atau
`#[derive(Deserialize)]` yang sepadan. Untuk pilihan lanjutan seperti
`flatten`, `deny_unknown_fields`, enum tagging dan TOML, lihat [Serde](serde.md).

> ⚠️ `#[serde(default)]` menggunakan `Default` untuk field yang tiada dalam input.
> Pastikan nilai lalai itu munasabah; `#[serde(default)]` pada `bool` memberi
> `false` walaupun anda mungkin mahu `true` secara lalai.

---

# BAHAGIAN 8: thiserror::Error 🚨

## thiserror — Custom Error Types

```toml
[dependencies]
thiserror = "2"
```

```rust
use thiserror::Error;

// #[derive(Error)] → implement std::error::Error + Display

#[allow(dead_code)]
#[derive(Debug, Error)]
enum AppError {
    // #[error("...")] → Display message
    #[error("Fail tidak dijumpai: {laluan}")]
    FailTidakJumpai { laluan: String },

    // #[from] → implement From<io::Error> for AppError
    // Membolehkan ? operator auto-convert!
    #[error("IO error: {0}")]
    Io(#[from] std::io::Error),

    // Boleh ada multiple from
    #[error("Parse error: {0}")]
    Parse(#[from] std::num::ParseIntError),

    // Custom dengan data
    #[error("Nilai {nilai} luar julat [{min}, {max}]")]
    LuarJulat {
        nilai: i32,
        min: i32,
        max: i32,
    },

    // Dengan source error (chained errors)
    #[error("Konfigurasi tidak sah")]
    KonfigTidakSah {
        #[source] // mark sebagai punca (accessible via .source())
        punca: Box<dyn std::error::Error + Send + Sync>,
    },

    // Transparent — delegate Display dan Source ke inner error
    #[error(transparent)]
    Lain(#[from] Box<dyn std::error::Error + Send + Sync>),
}

fn baca_port(path: &str) -> Result<u16, AppError> {
    let kandungan = std::fs::read_to_string(path)?; // io::Error → AppError::Io
    let port: u32 = kandungan.trim().parse()?;      // ParseIntError → AppError::Parse

    if !(1..=65535).contains(&port) {
        return Err(AppError::LuarJulat {
            nilai: port as i32,
            min: 1,
            max: 65535,
        });
    }

    Ok(port as u16)
}

fn main() {
    match baca_port("port.txt") {
        Ok(p) => println!("Port: {}", p),
        Err(AppError::Io(e)) => println!("IO: {}", e),
        Err(AppError::Parse(e)) => println!("Parse: {}", e),
        Err(AppError::LuarJulat { nilai, min, max }) => {
            println!("Luar julat: {} ({}~{})", nilai, min, max)
        }
        Err(AppError::FailTidakJumpai { laluan }) => {
            println!("Fail tiada: {}", laluan)
        }
        Err(e) => println!("Ralat lain: {}", e),
    }
}
```

`#[derive(Error)]` menghasilkan `impl Display` daripada atribut `#[error("...")]`
dan `impl std::error::Error` dengan `source()` yang betul. Ia tidak menghasilkan
`From` secara automatik kecuali anda menanda field dengan `#[from]`.

- `#[error("...")]` — format mesej `Display`; boleh merujuk field.
- `#[from]` — menghasilkan `impl From<Sumber> for AppError` dan menandakan field
  sebagai source. Ini membolehkan `?` menukar ralat secara automatik.
- `#[source]` — tandakan field sebagai punca tanpa menghasilkan `From`.
- `#[error(transparent)]` — gunakan `Display` dan `source()` jenis dalam terus.

Jika anda tidak memerlukan `thiserror`, anda boleh menulis `impl Display` dan
`impl std::error::Error` manual. Perbandingan penuh `thiserror` vs `anyhow` vs
jenis manual ada dalam [Error Handling](error_handling.md).

---

# BAHAGIAN 9: Derive Lain yang Popular 🌟

## clap — CLI Argument Parsing

```toml
[dependencies]
clap = { version = "4", features = ["derive"] }
```

```rust
use clap::Parser;

// #[derive(Parser)] → auto-parse command line arguments!
#[derive(Parser, Debug)]
#[command(name = "katalog-cli")]
#[command(about = "Alat CLI katalog produk")]
struct CliArgs {
    #[arg(short = 'H', long)] // bukan `-h`: itu milik `--help`, dan clap panic (binaan debug)
    host: String,

    #[arg(short, long, default_value_t = 8080)]
    port: u16,

    #[arg(short, long)]
    debug: bool,

    #[arg(short, long, value_name = "FILE")]
    konfigurasi: Option<std::path::PathBuf>,
}

fn main() {
    let args = CliArgs::parse();
    println!("Sambung ke {}:{}", args.host, args.port);
    if args.debug {
        println!("Debug mode aktif");
    }
    if let Some(path) = args.konfigurasi {
        println!("Konfigurasi: {}", path.display());
    }
}

// Guna:
// cargo run -- --host localhost --port 3000 --debug
// cargo run -- -H localhost -p 3000 -d
// cargo run -- --help  ← auto-generated help!
```

`#[arg(...)]`, `#[command(...)]` dan `#[derive(Parser)]` ialah kerjasama derive
clap. Clap juga menyediakan `#[derive(Args)]` untuk subcommand args dan
`#[derive(Subcommand)]` untuk enum subcommand. Lihat dokumentasi clap untuk
versi 4.

## strum — Enum Utilities

```toml
[dependencies]
strum        = "0.27"
strum_macros = "0.27"
```

```rust
use std::str::FromStr;
use strum::{Display, EnumIter, EnumString, IntoEnumIterator};
use strum_macros::EnumIs;

#[derive(Debug, EnumIter, EnumString, Display, PartialEq, EnumIs)]
enum Bahagian {
    #[strum(serialize = "ict", serialize = "ICT")]
    ICT,
    #[strum(serialize = "hr", serialize = "HR")]
    HR,
    #[strum(serialize = "kewangan")]
    Kewangan,
}

fn main() {
    // EnumIter — iterate semua variants!
    for b in Bahagian::iter() {
        println!("{}", b);
    }

    // EnumString — parse dari string!
    let b = Bahagian::from_str("ict").unwrap();
    println!("{:?}", b); // ICT

    // Display — to_string() auto!
    let s = Bahagian::ICT.to_string();
    println!("{}", s); // ICT

    // EnumIs — auto-generate is_xxx() methods!
    let bah = Bahagian::ICT;
    println!("{}", bah.is_ict()); // true
    println!("{}", bah.is_hr());  // false
}
```

```text
ICT
HR
kewangan
ICT
ICT
true
false
```

Perhatikan `Display` di sini ialah derive strum, bukan `std::fmt::Display`
standard. Anda perlu `use strum::Display;` dan menulis `#[derive(Display)]` pada
enum. Untuk enum dengan data, semak sama ada strum boleh menjana format yang anda
mahu; jika tidak, tulis `impl fmt::Display` manual.

## builder_derive / typed-builder

```toml
[dependencies]
typed-builder = "0.21"
```

```rust
use typed_builder::TypedBuilder;

// #[derive(TypedBuilder)] → type-safe builder pattern!
#[derive(Debug, TypedBuilder)]
struct Pesanan {
    id: u32,
    item: String,

    #[builder(default = 1)]
    kuantiti: u32, // default value

    #[builder(default, setter(strip_option))]
    nota: Option<String>, // optional field

    #[builder(setter(transform = |s: &str| s.to_uppercase()))]
    kod: String, // transform input
}

fn main() {
    let pesanan = Pesanan::builder()
        .id(1001)
        .item("Beras 5kg".into())
        .kuantiti(3)
        .nota("Urgent".into()) // setter(strip_option) — tidak perlu Some(...)
        .kod("abc-123")        // auto uppercase → "ABC-123"
        .build();

    println!("{:#?}", pesanan);
    println!(
        "{} {} {} {:?} {}",
        pesanan.id, pesanan.item, pesanan.kuantiti, pesanan.nota, pesanan.kod
    );
}
```

```text
Pesanan {
    id: 1001,
    item: "Beras 5kg",
    kuantiti: 3,
    nota: Some(
        "Urgent",
    ),
    kod: "ABC-123",
}
1001 Beras 5kg 3 Some("Urgent") ABC-123
```

`typed-builder` menjana jenis builder peringkat demi peringkat pada masa kompil:
field wajib mesti diisi mengikut urutan yang ditentukan, manakala field dengan
`default` boleh dilangkau. Atribut `#[builder(...)]` hanya bermakna dengan
`#[derive(TypedBuilder)]`.

## derivative — Conditional Derives

```toml
[dependencies]
derivative = "2"
```

```rust
use derivative::Derivative;

// Guna bila field tertentu tidak implement trait standard
// atau nak customize behavior derive

#[allow(dead_code)]
#[derive(Derivative)]
#[derivative(Debug, Clone, PartialEq)]
struct Sambungan {
    host: String,
    port: u16,

    // Skip field ini dalam Debug output (sensitive!)
    #[derivative(Debug = "ignore")]
    kata_laluan: String,

    // Field ini tidak affect equality comparison atau Debug output
    #[derivative(PartialEq = "ignore", Debug = "ignore")]
    masa_cipta: std::time::Instant,
}

fn main() {
    let s = Sambungan {
        host: "localhost".into(),
        port: 5432,
        kata_laluan: "rahsia123".into(),
        masa_cipta: std::time::Instant::now(),
    };

    // Debug output tidak tunjuk kata_laluan atau masa_cipta!
    println!("{:?}", s);
    // Sambungan { host: "localhost", port: 5432 }
}
```

```text
Sambungan { host: "localhost", port: 5432 }
```

`derivative` berguna apabila anda mahu mengekalkan derive standard tetapi
mengecualikan field tertentu. Untuk kes yang lebih kompleks (contohnya `Ord`
tersuai atau `Hash` berdasarkan subset field), tulis `impl` manual supaya
kontraknya jelas dan boleh diuji.

---

# BAHAGIAN 10: Custom Derive 🔨

> Sebelum ini: [Macros Deklaratif — BAB 10: Procedural Macro](macros_declarative.md#bab-10-procedural-macro-)
> membandingkan `macro_rules!` dengan tiga jenis proc macro (derive, attribute,
> function-like). Bahagian ini fokus kepada custom derive.

## Buat Derive Macro Sendiri

```toml
# Cargo.toml untuk proc macro crate
[lib]
proc-macro = true

[dependencies]
proc-macro2 = "1"
quote       = "1"
syn         = { version = "2", features = ["full"] }
```

```rust,ignore
// src/lib.rs — dalam PROC MACRO CRATE (berasingan!)

use proc_macro::TokenStream;
use quote::quote;
use syn::{parse_macro_input, DeriveInput};

// Buat derive macro bernama "Ringkasan"
#[proc_macro_derive(Ringkasan)]
pub fn derive_ringkasan(input: TokenStream) -> TokenStream {
    // Parse input sebagai Rust struct/enum
    let input = parse_macro_input!(input as DeriveInput);
    let nama = &input.ident; // nama struct

    // Generate kod
    let expanded = quote! {
        impl #nama {
            pub fn ringkasan(&self) -> String {
                format!("[{}] {:?}", stringify!(#nama), self)
            }
        }
    };

    TokenStream::from(expanded)
}
```

```rust,ignore
// Dalam crate lain yang guna macro kita:
use my_derive_crate::Ringkasan;

#[derive(Debug, Ringkasan)] // guna derive macro kita!
struct Laporan {
    tajuk: String,
    halaman: u32,
}

fn main() {
    let lap = Laporan {
        tajuk: "Laporan 2024".into(),
        halaman: 50,
    };
    println!("{}", lap.ringkasan());
    // [Laporan] Laporan { tajuk: "Laporan 2024", halaman: 50 }
}
```

Custom derive ialah **proc macro crate berasingan** dengan `proc-macro = true`.
Crate biasa tidak boleh mentakrifkan proc macro dan menggunakannya dalam crate
yang sama. Aliran kerjanya:

1. Compiler membaca `#[derive(Ringkasan)]` pada `Laporan`.
2. Compiler memanggil `derive_ringkasan` dengan token definisi struct.
3. `syn` menghuraikan token kepada `DeriveInput`.
4. `quote!` membina token kod baharu.
5. Compiler memasang kod yang dijana ke dalam crate pengguna.

Jika anda mahu derive menerima helper attribute seperti
`#[ringkasan(singkat)]`, daftarkannya:

```rust,ignore
#[proc_macro_derive(Ringkasan, attributes(ringkasan))]
pub fn derive_ringkasan(input: TokenStream) -> TokenStream {
    // ...
}
```

Kemudian `syn` perlu membaca atribut tersebut daripada setiap field. Untuk
corak penuh (termasuk `syn::Fields`, `parse_quote!` dan ralat dengan span yang
betul), lihat dokumentasi [`syn`](https://docs.rs/syn).

> ⚠️ Jangan tulis `#[derive(Debug)]` dalam kod yang dijana oleh derive `Debug`
> anda sendiri. Lakukan sebaliknya: hasilkan `impl` secara manual atau gunakan
> helper yang tidak berulang. Derive macro hanya melihat sintaks; ia tidak
> menjalankan type checking semasa menghasilkan token.

## Bila Tulis Manual vs Derive?

```text
Guna DERIVE bila:
  ✔ Behaviour standard adalah mencukupi
  ✔ Semua field implement trait berkenaan
  ✔ Tiada logik khas diperlukan
  ✔ Anda mahu kontrak standard (contohnya Debug, Clone, PartialEq, Hash)

Tulis MANUAL bila:
  ✔ Ada field sensitif yang nak skip (kata laluan dalam Debug)
  ✔ Nak format Display yang khas (bukan default Debug output)
  ✔ Nak equality berdasarkan subset field sahaja
  ✔ Nak ordering yang berbeza dari urutan field
  ✔ Ada field yang tidak implement trait berkenaan
  ✔ Nak hash berdasarkan subset field
  ✔ Ada logik validasi dalam Default
  ✔ Nak Clone/PartialEq/Ord yang konsisten dengan peraturan perniagaan
```

Jangan lupa: apabila anda menukar `PartialEq` menjadi manual, semak `Eq`,
`Hash`, `PartialOrd` dan `Ord` juga. Derive yang tinggal daripada versi lama
mungkin masih compile tetapi melanggar kontrak.

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **Masa kompil** | `#[derive(Trait)]` memanggil derive macro; macro membaca token item |
| **Masa kompil** | Macro menghasilkan `impl Trait for Jenis { ... }` sebagai kod Rust biasa |
| **Masa kompil** | Setiap field dalam impl yang dijana mesti memenuhi trait berkenaan |
| **Masa kompil** | Untuk jenis generik, derive menambah bound pada parameter jenis yang terlibat |
| **Masa kompil** | `syn`/`quote` ialah crate biasa yang memudahkan penulisan proc macro |
| **Masa runtime** | Tiada refleksi dan tiada pemanggilan derive macro; hanya kod `impl` biasa |
| **Masa runtime** | `HashMap` menggunakan `Hash` + `Eq`; `sort` menggunakan `Ord`; `{}` menggunakan `Display` |

## 1. Derive Ialah Proc Macro

`#[derive(Debug, Clone, PartialEq)]` bukan ciri khas compiler untuk setiap
trait. Ia memanggil derive macro yang menghasilkan kod. Anda boleh melihat
hasilnya dengan `cargo expand`:

```text
#[derive(Debug, Clone, PartialEq)]
struct Produk {
    kod: String,
    harga_sen: u32,
}

// kira-kira menghasilkan:
impl core::fmt::Debug for Produk {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_struct("Produk")
            .field("kod", &self.kod)
            .field("harga_sen", &self.harga_sen)
            .finish()
    }
}

impl Clone for Produk {
    fn clone(&self) -> Produk {
        Produk {
            kod: self.kod.clone(),
            harga_sen: self.harga_sen.clone(),
        }
    }
}

impl PartialEq for Produk {
    fn eq(&self, lain: &Self) -> bool {
        self.kod == lain.kod && self.harga_sen == lain.harga_sen
    }
}
```

Kod sebenar yang dijana oleh derive standard boleh berbeza dari segi butiran
(contohnya `Clone` menggunakan `clone()` pada setiap field, dan beberapa derive
menggunakan pembantu dalaman), tetapi bentuknya ialah `impl` biasa. Sebab itu
anda boleh menulis `impl` yang sama secara manual.

## 2. Bound Field demi Field

Untuk jenis generik, derive menambah bound supaya setiap field boleh digunakan:

```rust
#[derive(Debug, Clone, PartialEq)]
struct Kotak<T> {
    isi: T,
}

fn main() {
    let a = Kotak {
        isi: String::from("hai"),
    };
    let b = a.clone();

    println!("{a:?}");
    println!("{}", a == b);
}
```

```text
Kotak { isi: "hai" }
true
```

Secara konsep, derive menghasilkan:

```text
impl<T: Debug> Debug for Kotak<T> { ... }
impl<T: Clone> Clone for Kotak<T> { ... }
impl<T: PartialEq> PartialEq for Kotak<T> { ... }
```

Setiap trait mempunyai syarat sendiri:

| Trait | Syarat field | Syarat tambahan |
|---|---|---|
| `Debug` | Semua field `Debug` | — |
| `Clone` | Semua field `Clone` | — |
| `Copy` | Semua field `Copy` | Jenis mesti `Clone` dan tiada `Drop` |
| `PartialEq` | Semua field `PartialEq` | — |
| `Eq` | Semua field `Eq` | Jenis mesti `PartialEq` |
| `PartialOrd` | Semua field `PartialOrd` | Jenis mesti `PartialEq` |
| `Ord` | Semua field `Ord` | Jenis mesti `Eq` + `PartialOrd` |
| `Hash` | Semua field `Hash` | Koleksi juga perlukan `Eq` + `PartialEq` |
| `Default` | Semua field `Default` | Enum perlu satu varian `#[default]` |

Syarat "jenis mesti..." datang daripada supertrait: `Copy: Clone`,
`Eq: PartialEq`, `Ord: Eq + PartialOrd`. Compiler akan melaporkan E0277 jika
supertrait itu tiada.

## 3. Susunan Field dan Varian

`#[derive(PartialOrd)]` dan `#[derive(Ord)]` membandingkan field mengikut
**urutan deklarasi**:

```rust
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
struct Item {
    keutamaan: u8,
    nama: String,
}

fn main() {
    let a = Item { keutamaan: 1, nama: "Zara".into() };
    let b = Item { keutamaan: 1, nama: "Ali".into() };

    // keutamaan sama, jadi nama menentukan: "Ali" < "Zara"
    println!("{}", a > b);
}
```

```text
true
```

Untuk enum, susunan varian dalam deklarasi menentukan susunan:

```rust
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Tahap {
    Rendah,
    Sederhana,
    Tinggi,
}

fn main() {
    println!("{}", Tahap::Rendah < Tahap::Tinggi);
    let mut senarai = vec![Tahap::Tinggi, Tahap::Rendah, Tahap::Sederhana];
    senarai.sort();
    println!("{:?}", senarai);
}
```

```text
true
[Rendah, Sederhana, Tinggi]
```

Untuk enum dengan data, varian dibandingkan mengikut susunan deklarasi dahulu;
jika varian sama, field dibandingkan mengikut urutan. Jika anda mahu susunan
berdasarkan nilai (contohnya harga), tulis `Ord` manual.

## 4. Kontrak yang Compiler Tidak Semak

Compiler menyemak **jenis** (adakah field melaksanakan trait?), tetapi tidak
menyemak **makna**:

- **Hash/Eq:** `a == b` mesti menghasilkan `hash(a) == hash(b)`. Compiler tidak
  membandingkan hasil hash.
- **Ord/Eq:** `cmp(a, b) == Equal` mesti sama dengan `a == b`; `cmp` mesti
  transitif dan antisimetri. Compiler tidak menguji ini.
- **Clone/Copy:** `Copy` mesti menyalin nilai tanpa kesan sampingan; `Clone`
  mesti menghasilkan salinan yang bebas secukupnya. Compiler hanya menyemak
  supertrait dan `Drop`.
- **Debug:** derive mencetak **semua** field. Jika ada token atau kata laluan,
  jangan derive `Debug` pada struct itu; tulis `impl Debug` manual atau gunakan
  jenis pembungkus yang menyorok nilai.
- **Default:** derive hanya memanggil `Default` setiap field. Makna "port 0" atau
  "nama kosong" tidak diketahui compiler.

Ujian unit ialah cara terbaik untuk mengunci kontrak ini. Contohnya, uji
`HashSet` membuang duplikat, uji susunan `Ord`, dan uji output `Debug` tidak
mengandungi rahsia.

## 5. Helper Attributes dan Keterlihatan

Derive macro boleh mendaftarkan helper attribute:

```text
#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Contoh { nama_penuh: String }
```

`#[serde(...)]` hanya dikenali kerana derive `Serialize`/`Deserialize`
mendaftarkannya. Begitu juga `#[error(...)]` untuk `thiserror`,
`#[command(...)]`/`#[arg(...)]` untuk clap, `#[builder(...)]` untuk
typed-builder, dan `#[derivative(...)]` untuk derivative. Tanpa derive yang
sepadan, helper attribute itu biasanya menjadi ralat "cannot find attribute".

Custom derive juga tertakluk kepada peraturan keterlihatan biasa:

- Macro mesti diimport ke dalam skop (`use my_derive_crate::Ringkasan;`).
- Kod yang dijana mesti boleh mengakses jenis dan field yang dirujuk. Jika
  derive berada dalam crate lain, ia hanya melihat token yang diberikan oleh
  compiler, bukan item peribadi crate pengguna secara ajaib.
- Untuk jenis generik, macro mesti menambah bound yang betul; jika tidak,
  pengguna akan mendapat E0277 walaupun jenis konkrit mereka melaksanakan trait.

---

# 🧪 Dari Salah ke Betul: 5 Ralat Derive

Output ralat compile di bawah ialah **output sebenar** `cargo check` dengan
rustc 1.100.1, edition 2024, pada Windows. Setiap contoh diambil daripada fail
`src\bin\...` dalam projek ujian `derive_scratch`; laluan mesin pengguna tidak
dipaparkan.

Cara membaca diagnostik derive:

```text
error[E0277]: jenis/trait yang tidak memenuhi syarat
 --> src\bin\fail.rs:6:5                 ← field atau jenis yang bermasalah
  |
3 | #[derive(Debug)]                    ← derive yang menghasilkan impl
  |          ----- in this derive macro expansion
6 |     data: TanpaDebug,
  |     ^^^^^^^^^^^^^^^^ the trait `Debug` is not implemented for `TanpaDebug`
  |
help: consider annotating `TanpaDebug` with `#[derive(Debug)]`
```

Dalam mesej derive, cari tiga perkara:

1. **Trait yang diminta** — contohnya `Debug`, `Clone`, `Default`, `PartialOrd`.
2. **Lokasi** — adakah ia field dalam struct anda, atau definisi jenis yang
   digunakan sebagai field?
3. **Cadangan compiler** — biasanya "derive trait itu pada jenis X" atau
   "tambah bound pada parameter generik".

Untuk penerangan lanjut: `rustc --explain E0277`, `--explain E0204`, dan
sebagainya.

## Ralat 1: E0277 — field tiada `Debug`

```rust,compile_fail,E0277
struct TanpaDebug;

#[derive(Debug)]
struct Rekod {
    nama: String,
    data: TanpaDebug,
}

fn main() {}
```

```text
error[E0277]: `TanpaDebug` doesn't implement `Debug`
 --> src\bin\e_debug.rs:6:5
  |
3 | #[derive(Debug)]
  |          ----- in this derive macro expansion
...
6 |     data: TanpaDebug,
  |     ^^^^^^^^^^^^^^^^ the trait `Debug` is not implemented for `TanpaDebug`
  |
help: consider annotating `TanpaDebug` with `#[derive(Debug)]`
  |
1 + #[derive(Debug)]
2 | struct TanpaDebug;
  |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `derive_scratch` (bin "e_debug") due to 1 previous error
```

**Kenapa:** `#[derive(Debug)]` pada `Rekod` menjana kod yang memanggil
`Debug::fmt` untuk `self.data`. `TanpaDebug` tidak melaksanakan `Debug`, jadi
impl yang dijana tidak sah. Perhatikan diagnostic menunjuk **field** `data`,
bukan struct `Rekod` secara keseluruhan.

**Betulkan:** tambah `#[derive(Debug)]` pada `TanpaDebug`, atau tulis `impl
Debug for Rekod` manual jika anda tidak mahu field itu dipaparkan.

```rust
#[derive(Debug)]
struct TanpaDebug;

#[derive(Debug)]
struct Rekod {
    nama: String,
    data: TanpaDebug,
}

fn main() {
    let r = Rekod {
        nama: "laporan".into(),
        data: TanpaDebug,
    };
    println!("{r:?}");
}
```

```text
Rekod { nama: "laporan", data: TanpaDebug }
```

**Prinsip:** derive tidak boleh "skip" field secara automatik. Setiap field
mesti memenuhi trait, atau anda mesti mengawal `impl` sendiri.

## Ralat 2: E0204 — `Copy` pada field `String`

```rust,compile_fail,E0204
#[derive(Clone, Copy)]
struct Nama {
    nama: String,
}

fn main() {}
```

```text
error[E0204]: the trait `Copy` cannot be implemented for this type
 --> src\bin\e_copy_field.rs:2:8
  |
1 | #[derive(Clone, Copy)]
  |                 ---- in this derive macro expansion
2 | struct Nama {
  |        ^^^^
3 |     nama: String,
  |     ------------ this field does not implement `Copy`

For more information about this error, try `rustc --explain E0204`.
error: could not compile `derive_scratch` (bin "e_copy_field") due to 1 previous error
```

**Kenapa:** `String` memiliki penimbal heap. Menyalin nilai `String` secara
bitwise akan menghasilkan dua pemilik penimbal yang sama, dan kedua-duanya akan
cuba membebaskan memori yang sama. Oleh itu `String` melaksanakan `Clone`
(salinan eksplisit) tetapi bukan `Copy`. Compiler menunjukkan field `nama`
sebagai punca.

**Betulkan:** jika jenis itu memang nilai kecil tanpa pemilikan heap, gunakan
field yang `Copy` seperti integer:

```rust
#[derive(Debug, Clone, Copy)]
struct Titik {
    x: i32,
    y: i32,
}

fn main() {
    let t1 = Titik { x: 3, y: 4 };
    let t2 = t1;
    println!("{:?} {:?}", t1, t2);
}
```

```text
Titik { x: 3, y: 4 } Titik { x: 3, y: 4 }
```

Jika jenis perlu menyimpan `String`, kekalkan `Clone` sahaja dan panggil
`.clone()` secara eksplisit. Jangan cuba "membaiki" dengan `unsafe` atau
`#[allow]`.

**Prinsip:** `Copy` ialah janji bahawa nilai boleh disalin bitwise dengan
selamat. Jenis yang memiliki heap atau melaksanakan `Drop` tidak boleh memberi
janji itu.

## Ralat 3: E0277 — `Copy` tanpa `Clone`

```rust,compile_fail,E0277
#[derive(Copy)]
struct Titik {
    x: i32,
    y: i32,
}

fn main() {}
```

```text
error[E0277]: the trait bound `Titik: Clone` is not satisfied
   --> src\bin\e_copy_noclone.rs:2:8
    |
  1 | #[derive(Copy)]
    |          ---- in this derive macro expansion
  2 | struct Titik {
    |        ^^^^^ the trait `Clone` is not implemented for `Titik`
    |
note: required by a bound in `Copy`
   --> ...\lib\rustlib\src\rust\library\core\src\marker.rs:454:17
    |
454 | pub trait Copy: Clone {
    |                 ^^^^^ required by this bound in `Copy`
help: consider annotating `Titik` with `#[derive(Clone)]`
    |
  2 + #[derive(Clone)]
  3 | struct Titik {
    |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `derive_scratch` (bin "e_copy_noclone") due to 1 previous error
```

**Kenapa:** definisi standard ialah `pub trait Copy: Clone`, jadi `Copy`
mempunyai supertrait `Clone`. Walaupun semua field `Titik` ialah `i32` yang
`Copy`, `Titik` sendiri belum melaksanakan `Clone`. Compiler mencadangkan
`#[derive(Clone)]`.

**Betulkan:** derive `Clone` bersama `Copy`:

```rust
#[derive(Debug, Clone, Copy)]
struct Titik {
    x: i32,
    y: i32,
}

fn main() {
    let t = Titik { x: 3, y: 4 };
    let salinan = t;
    println!("{:?} {:?}", t, salinan);
}
```

```text
Titik { x: 3, y: 4 } Titik { x: 3, y: 4 }
```

**Prinsip:** baca senarai supertrait: `Copy: Clone`, `Eq: PartialEq`,
`Ord: Eq + PartialOrd`. Jika anda mahu trait bawah, anda mesti melaksanakan
supertraitnya juga.

## Ralat 4: E0277 — `Eq` tanpa `PartialEq`

```rust,compile_fail,E0277
#[derive(Eq)]
struct Kunci {
    id: u32,
}

fn main() {}
```

```text
error[E0277]: can't compare `Kunci` with `Kunci`
   --> src\bin\e_eq.rs:2:8
    |
  1 | #[derive(Eq)]
    |          -- in this derive macro expansion
  2 | struct Kunci {
    |        ^^^^^ no implementation for `Kunci == Kunci`
    |
    = help: the trait `PartialEq` is not implemented for `Kunci`
note: required by a bound in `Eq`
   --> ...\lib\rustlib\src\rust\library\core\src\cmp.rs:353:21
    |
353 | pub const trait Eq: [const] PartialEq<Self> + PointeeSized {
    |                     ^^^^^^^^^^^^^^^^^^^^^^^ required by this bound in `Eq`
help: consider annotating `Kunci` with `#[derive(PartialEq)]`
    |
  2 + #[derive(PartialEq)]
  3 | struct Kunci {
    |

For more information about this error, try `rustc --explain E0277`.
error: could not compile `derive_scratch` (bin "e_eq") due to 1 previous error
```

**Kenapa:** `Eq: PartialEq` mewarisi keperluan `==`. `#[derive(Eq)]` hanya
menghasilkan `impl Eq for Kunci {}`; ia tidak menghasilkan `PartialEq`. Oleh
itu `Kunci` tiada operasi `==` dan `Eq` tidak boleh dilaksanakan.

**Betulkan:** derive `PartialEq` dahulu:

```rust
#[derive(Debug, PartialEq, Eq)]
struct Kunci {
    id: u32,
}

fn main() {
    let a = Kunci { id: 1 };
    let b = Kunci { id: 1 };
    println!("{}", a == b);
}
```

```text
true
```

Jika anda perlu `Eq` untuk kunci `HashMap`, anda juga perlu `Hash`:

```rust
use std::collections::HashMap;

#[derive(Debug, PartialEq, Eq, Hash)]
struct Kunci {
    id: u32,
}

fn main() {
    let mut map = HashMap::new();
    map.insert(Kunci { id: 1 }, "satu");
    println!("{:?}", map.get(&Kunci { id: 1 }));
}
```

```text
Some("satu")
```

**Prinsip:** `Eq` bukan "lebih kuat daripada `PartialEq`" dalam erti kata ia
menggantikan `PartialEq`. Ia **memerlukan** `PartialEq` dan menambah janji
bahawa kesamaan itu total.

## Ralat 5: E0277 — field tiada `Default`

```rust,compile_fail,E0277
#[derive(Default)]
struct Tetapan {
    nama: String,
    masa: std::time::Instant,
}

fn main() {}
```

```text
error[E0277]: the trait bound `Instant: Default` is not satisfied
 --> src\bin\e_default.rs:4:5
  |
1 | #[derive(Default)]
  |          ------- in this derive macro expansion
...
4 |     masa: std::time::Instant,
  |     ^^^^^^^^^^^^^^^^^^^^^^^^ the trait `Default` is not implemented for `Instant`

For more information about this error, try `rustc --explain E0277`.
error: could not compile `derive_scratch` (bin "e_default") due to 1 previous error
```

**Kenapa:** `#[derive(Default)]` memanggil `Default::default()` untuk setiap
field. `std::time::Instant` sengaja tidak melaksanakan `Default` kerana tiada
nilai "masa lalai" yang bermakna. Field `nama` (`String`) berfungsi (default
`""`), tetapi `masa` gagal.

**Betulkan:** pilih jenis yang mempunyai `Default`, atau bungkus dalam `Option`:

```rust
#[derive(Debug, Default)]
struct Tetapan {
    nama: String,
    masa: Option<std::time::Instant>,
}

fn main() {
    let t = Tetapan::default();
    println!("{t:?}");
}
```

```text
Tetapan { nama: "", masa: None }
```

Jika anda benar-benar memerlukan `Instant` semasa nilai lalai dicipta, tulis
`impl Default` manual:

```rust
#[derive(Debug)]
struct Tetapan {
    nama: String,
    masa: std::time::Instant,
}

impl Default for Tetapan {
    fn default() -> Self {
        Self {
            nama: String::new(),
            masa: std::time::Instant::now(),
        }
    }
}

fn main() {
    let t = Tetapan::default();
    println!("nama kosong: {}", t.nama.is_empty());
}
```

```text
nama kosong: true
```

**Prinsip:** derive `Default` hanya semantic "field-wise". Jika anda mahu
nilai lalai tertentu, tulis `impl Default` manual dan uji nilainya.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …derive `Debug` pada struct yang ada field tanpa `Debug` | E0277: `the trait Debug is not implemented for Jenis` | Derive `Debug` pada jenis field itu, atau tulis `impl Debug` manual |
| …derive `Copy` pada struct yang ada `String`/`Vec` | E0204: field tidak melaksanakan `Copy` | Kekalkan `Clone` sahaja dan panggil `.clone()` |
| …derive `Copy` tanpa `Clone` | E0277: `Jenis: Clone` tidak dipenuhi | Tulis `#[derive(Clone, Copy)]` |
| …derive `Eq` tanpa `PartialEq` | E0277: tidak boleh bandingkan `Jenis == Jenis` | Tulis `#[derive(PartialEq, Eq)]` |
| …derive `Ord` tanpa `Eq`/`PartialOrd` | E0277: `Jenis: Eq` atau `PartialOrd` tidak dipenuhi | Tulis `#[derive(PartialEq, Eq, PartialOrd, Ord)]` |
| …derive `Ord` pada struct dengan field `f64` | E0277: `f64: Ord` tidak dipenuhi | Gunakan integer (sen), `total_cmp` manual, atau `PartialOrd` sahaja |
| …derive `Default` pada struct dengan `Instant`/jenis tanpa `Default` | E0277: `Instant: Default` tidak dipenuhi | Bungkus `Option<Instant>`, atau tulis `impl Default` manual |
| …derive `Default` pada enum tanpa `#[default]` | E0277/ralat: tiada varian lalai | Tanda satu varian unit dengan `#[default]`, atau tulis `impl Default` |
| …derive `Hash` tetapi tulis `PartialEq` manual untuk subset field | Kod compile; carian `HashMap` boleh gagal | Tulis `Hash` manual untuk field yang sama, atau kekalkan derive pada kedua-duanya |
| …derive `Debug` pada struct yang menyimpan token/kata laluan | Token tercetak dalam log | Tulis `impl Debug` manual atau gunakan `derivative(Debug = "ignore")` |
| …andaikan `#[derive(Clone)]` sentiasa murah | `String`/`Vec` menyalin heap; boleh lambat dalam gelung | Guna pinjaman `&T`, `Rc`/`Arc` jika sesuai, atau ukur dahulu |
| …andaikan `#[derive(Default)]` memberi nilai perniagaan | Semua field dapat nilai lalai jenis (`0`, `""`, `false`) | Tulis `impl Default` manual untuk nilai domain |
| …ubah field atau tambah field baharu | Derive lama mungkin masih compile tetapi maksud `Eq`/`Ord`/`Hash` berubah | Semak semula kontrak dan ujian selepas perubahan |
| …ingin `Display` untuk struct | Tiada derive standard `Display` | Tulis `impl fmt::Display` manual |

---

# 🏗️ Makmal: Katalog Produk

> 🎯 **Objektif:** bina katalog produk `std`-only yang menggunakan derive
> standard untuk `Debug`, `Clone`, `Copy`, `PartialEq`, `Eq`, `PartialOrd`,
> `Ord`, `Hash` dan `Default`, serta impl manual untuk `Display`, `Ord`
> tersuai, `Default` perniagaan dan `Debug` yang menyorok rahsia.
> Hanya `std`; tiada crate luar.

**Kontrak:**

| Bahagian | Peraturan |
|---|---|
| `Kategori` | Enum unit `Umum`, `Makanan`, `Elektronik`; derive `Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default`; `Umum` ditanda `#[default]` |
| `Produk` | Struct dengan `kod: String`, `nama: String`, `harga_sen: u32`, `kategori: Kategori`; derive `Debug, Clone, PartialEq, Eq, Hash` |
| `Display for Produk` | Format tepat `Nama [Kod] RM{dolar}.{sen:02}`; contoh `Kopi [P001] RM12.50` |
| `Ord`/`PartialOrd` untuk `Produk` | Susun `harga_sen` **menurun**; tie-break `nama` menaik, kemudian `kod`, kemudian `kategori` |
| `TetapanKatalog` | Struct `mata_wang: String`, `had_stok: u32`, `kategori_lalai: Kategori`; derive `Debug, Clone, PartialEq`; `Default` manual memberi `"MYR"`, `10`, `Kategori::Umum` |
| `Rahsia` | Struct `pengguna: String`, `token: String`; `Debug` manual memaparkan `<disorok>` untuk `token` dan tidak pernah mencetak nilai token |
| `Katalog` | Struct `produk: HashMap<String, Produk>`; `baru()` kosong; `tambah(Produk) -> Option<Produk>` ikut `kod`; `cari(&str) -> Option<&Produk>`; `senarai() -> Vec<&Produk>` tersusun; `jumlah_nilai_sen() -> u32` |
| `produk_unik(&[Produk])` | Guna `HashSet<Produk>` untuk buang duplikat, kemudian susun dengan `Ord` |
| Ujian | Tujuh ujian dalam `#[cfg(test)] mod tests`; `cargo test` mesti lulus |

**Kod permulaan.** Kod ini compile (dengan amaran `dead_code`), tetapi akan
panic apabila dijalankan kerana `todo!()` belum diganti. `produk_unik`
memulangkan senarai kosong sebagai tempat letak.

```rust
#![allow(dead_code)]

use std::collections::HashMap;
use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
enum Kategori {
    #[default]
    Umum,
    Makanan,
    Elektronik,
}

#[derive(Debug, Clone)]
struct Produk {
    kod: String,
    nama: String,
    harga_sen: u32,
    kategori: Kategori,
}

impl fmt::Display for Produk {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        // Tugasan 2: format "Nama [Kod] RM12.50"
        let _ = (self, f);
        todo!()
    }
}

#[derive(Debug, Clone, PartialEq)]
struct TetapanKatalog {
    mata_wang: String,
    had_stok: u32,
    kategori_lalai: Kategori,
}

impl Default for TetapanKatalog {
    fn default() -> Self {
        // Tugasan 4: MYR, 10, Kategori::Umum
        todo!()
    }
}

struct Rahsia {
    pengguna: String,
    token: String,
}

impl fmt::Debug for Rahsia {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        // Tugasan 4: tunjuk pengguna, sorok token
        let _ = (self, f);
        todo!()
    }
}

#[derive(Debug, Default)]
struct Katalog {
    produk: HashMap<String, Produk>,
}

impl Katalog {
    fn baru() -> Self {
        Self::default()
    }

    fn tambah(&mut self, p: Produk) -> Option<Produk> {
        // Tugasan 3: masukkan ikut kod, pulangkan nilai lama
        let _ = p;
        todo!()
    }

    fn cari(&self, kod: &str) -> Option<&Produk> {
        // Tugasan 3: cari ikut kod
        let _ = kod;
        todo!()
    }

    fn senarai(&self) -> Vec<&Produk> {
        // Tugasan 3: kumpul dan susun ikut Ord Produk
        todo!()
    }

    fn jumlah_nilai_sen(&self) -> u32 {
        // Tugasan 3: jumlah harga semua produk
        todo!()
    }
}

fn produk_unik(senarai: &[Produk]) -> Vec<Produk> {
    // Tugasan 3: guna HashSet, kemudian susun
    let _ = senarai;
    Vec::new()
}

fn main() {
    let mut katalog = Katalog::baru();
    katalog.tambah(Produk {
        kod: "P001".into(),
        nama: "Kopi".into(),
        harga_sen: 1250,
        kategori: Kategori::Makanan,
    });
    katalog.tambah(Produk {
        kod: "P002".into(),
        nama: "Teh".into(),
        harga_sen: 800,
        kategori: Kategori::Makanan,
    });
    katalog.tambah(Produk {
        kod: "P003".into(),
        nama: "Kabel USB".into(),
        harga_sen: 2500,
        kategori: Kategori::Elektronik,
    });
    katalog.tambah(Produk {
        kod: "P004".into(),
        nama: "Beras".into(),
        harga_sen: 3200,
        kategori: Kategori::Makanan,
    });

    println!("== Katalog ==");
    for p in katalog.senarai() {
        println!("{}", p);
    }
    println!(
        "Jumlah nilai: RM{}.{:02}",
        katalog.jumlah_nilai_sen() / 100,
        katalog.jumlah_nilai_sen() % 100
    );
    match katalog.cari("P002") {
        Some(p) => println!("Cari P002: {}", p),
        None => println!("Cari P002: tiada"),
    }
    match katalog.cari("P999") {
        Some(p) => println!("Cari P999: {}", p),
        None => println!("Cari P999: tiada"),
    }

    println!("\n== Unik ==");
    let contoh = vec![
        Produk {
            kod: "P001".into(),
            nama: "Kopi".into(),
            harga_sen: 1250,
            kategori: Kategori::Makanan,
        },
        Produk {
            kod: "P002".into(),
            nama: "Teh".into(),
            harga_sen: 800,
            kategori: Kategori::Makanan,
        },
        Produk {
            kod: "P001".into(),
            nama: "Kopi".into(),
            harga_sen: 1250,
            kategori: Kategori::Makanan,
        },
    ];
    let unik = produk_unik(&contoh);
    println!("{} produk unik", unik.len());
    for p in &unik {
        println!("{}", p);
    }

    println!("\n== Default & Debug ==");
    let tetapan = TetapanKatalog::default();
    println!("{:?}", tetapan);
    let rahsia = Rahsia {
        pengguna: "ali".into(),
        token: "token-rahsia-123".into(),
    };
    println!("{:?}", rahsia);
}
```

**Tugasan:**

1. Tambah derive `PartialEq, Eq, Hash` pada `Produk`. Mengapa `HashSet` dalam
   `produk_unik` memerlukan ketiga-tiganya? Mengapa `Produk` tidak boleh
   ditambah `Copy`?
2. Isi `impl fmt::Display for Produk` supaya output tepat `Nama [Kod] RM12.50`.
   Jangan gunakan floating-point untuk wang; gunakan `harga_sen / 100` dan
   `harga_sen % 100`.
3. Tulis `impl Ord` dan `impl PartialOrd` untuk `Produk` mengikut kontrak:
   harga menurun, kemudian `nama`, `kod`, `kategori`. Kenapa `derive(Ord)` tidak
   boleh digunakan jika kita mahu susunan harga dahulu? Isi `Katalog::tambah`,
   `cari`, `senarai`, `jumlah_nilai_sen` dan `produk_unik`.
4. Isi `impl Default for TetapanKatalog` dan `impl fmt::Debug for Rahsia`.
   Mengapa `#[derive(Default)]` tidak sesuai untuk `TetapanKatalog`, dan mengapa
   `#[derive(Debug)]` tidak selamat untuk `Rahsia`?
5. Tulis tujuh ujian dalam `#[cfg(test)] mod tests`: `Kategori::default`;
   `HashSet` membuang duplikat; output `Display`; susunan harga; nilai
   `TetapanKatalog::default`; `Debug` `Rahsia` tidak membocorkan token; carian
   dan jumlah `Katalog`.

**Output yang dijangka** (output sebenar penyelesaian; sama setiap larian):

```text
== Katalog ==
Beras [P004] RM32.00
Kabel USB [P003] RM25.00
Kopi [P001] RM12.50
Teh [P002] RM8.00
Jumlah nilai: RM77.50
Cari P002: Teh [P002] RM8.00
Cari P999: tiada

== Unik ==
2 produk unik
Kopi [P001] RM12.50
Teh [P002] RM8.00

== Default & Debug ==
TetapanKatalog { mata_wang: "MYR", had_stok: 10, kategori_lalai: Umum }
Rahsia { pengguna: "ali", token: "<disorok>" }
```

<details>
<summary>💡 Petunjuk 1 — derive dan `Display`</summary>

```rust,ignore
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct Produk {
    kod: String,
    nama: String,
    harga_sen: u32,
    kategori: Kategori,
}

impl fmt::Display for Produk {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{} [{}] RM{}.{:02}",
            self.nama,
            self.kod,
            self.harga_sen / 100,
            self.harga_sen % 100
        )
    }
}
```

`HashSet<Produk>` memerlukan `Hash` untuk memilih bucket dan `Eq` untuk mengesan
duplikat. `Produk` mempunyai `String`/`Vec`-like heap data, jadi ia tidak boleh
`Copy`; `Clone` sudah cukup untuk salinan eksplisit.
</details>

<details>
<summary>💡 Petunjuk 2 — `Ord` dan `PartialOrd` manual</summary>

```rust,ignore
use std::cmp::Ordering;

impl Ord for Produk {
    fn cmp(&self, lain: &Self) -> Ordering {
        lain.harga_sen
            .cmp(&self.harga_sen)
            .then_with(|| self.nama.cmp(&lain.nama))
            .then_with(|| self.kod.cmp(&lain.kod))
            .then_with(|| self.kategori.cmp(&lain.kategori))
    }
}

impl PartialOrd for Produk {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain))
    }
}
```

`then_with` hanya dijalankan apabila perbandingan sebelumnya `Equal`. Susunan
field dalam `cmp` ialah peraturan perniagaan, bukan susunan deklarasi struct.
</details>

<details>
<summary>💡 Petunjuk 3 — `Katalog` dan `produk_unik`</summary>

```rust,ignore
impl Katalog {
    fn baru() -> Self {
        Self::default()
    }

    fn tambah(&mut self, p: Produk) -> Option<Produk> {
        self.produk.insert(p.kod.clone(), p)
    }

    fn cari(&self, kod: &str) -> Option<&Produk> {
        self.produk.get(kod)
    }

    fn senarai(&self) -> Vec<&Produk> {
        let mut v: Vec<&Produk> = self.produk.values().collect();
        v.sort();
        v
    }

    fn jumlah_nilai_sen(&self) -> u32 {
        self.produk.values().map(|p| p.harga_sen).sum()
    }
}

fn produk_unik(senarai: &[Produk]) -> Vec<Produk> {
    let set: HashSet<Produk> = senarai.iter().cloned().collect();
    let mut v: Vec<Produk> = set.into_iter().collect();
    v.sort();
    v
}
```

`HashMap<String, Produk>` menggunakan `kod` sebagai kunci carian. `Produk`
sendiri juga boleh menjadi kunci `HashSet` kerana ia melaksanakan `Hash + Eq`.
</details>

<details>
<summary>💡 Petunjuk 4 — `Default` dan `Debug` manual</summary>

```rust,ignore
impl Default for TetapanKatalog {
    fn default() -> Self {
        Self {
            mata_wang: String::from("MYR"),
            had_stok: 10,
            kategori_lalai: Kategori::Umum,
        }
    }
}

impl fmt::Debug for Rahsia {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Rahsia")
            .field("pengguna", &self.pengguna)
            .field("token", &"<disorok>")
            .finish()
    }
}
```

`#[derive(Default)]` akan memberi `mata_wang: ""`, `had_stok: 0` dan
`kategori_lalai: Umum` — nilai yang tidak sesuai untuk tetapan katalog.
`#[derive(Debug)]` pada `Rahsia` akan mencetak `token` penuh ke log.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust
#![allow(dead_code)]

use std::cmp::Ordering;
use std::collections::{HashMap, HashSet};
use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
enum Kategori {
    #[default]
    Umum,
    Makanan,
    Elektronik,
}

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct Produk {
    kod: String,
    nama: String,
    harga_sen: u32,
    kategori: Kategori,
}

impl fmt::Display for Produk {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{} [{}] RM{}.{:02}",
            self.nama,
            self.kod,
            self.harga_sen / 100,
            self.harga_sen % 100
        )
    }
}

impl Ord for Produk {
    fn cmp(&self, lain: &Self) -> Ordering {
        lain.harga_sen
            .cmp(&self.harga_sen)
            .then_with(|| self.nama.cmp(&lain.nama))
            .then_with(|| self.kod.cmp(&lain.kod))
            .then_with(|| self.kategori.cmp(&lain.kategori))
    }
}

impl PartialOrd for Produk {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain))
    }
}

#[derive(Debug, Clone, PartialEq)]
struct TetapanKatalog {
    mata_wang: String,
    had_stok: u32,
    kategori_lalai: Kategori,
}

impl Default for TetapanKatalog {
    fn default() -> Self {
        Self {
            mata_wang: String::from("MYR"),
            had_stok: 10,
            kategori_lalai: Kategori::Umum,
        }
    }
}

struct Rahsia {
    pengguna: String,
    token: String,
}

impl fmt::Debug for Rahsia {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Rahsia")
            .field("pengguna", &self.pengguna)
            .field("token", &"<disorok>")
            .finish()
    }
}

#[derive(Debug, Default)]
struct Katalog {
    produk: HashMap<String, Produk>,
}

impl Katalog {
    fn baru() -> Self {
        Self::default()
    }

    fn tambah(&mut self, p: Produk) -> Option<Produk> {
        self.produk.insert(p.kod.clone(), p)
    }

    fn cari(&self, kod: &str) -> Option<&Produk> {
        self.produk.get(kod)
    }

    fn senarai(&self) -> Vec<&Produk> {
        let mut v: Vec<&Produk> = self.produk.values().collect();
        v.sort();
        v
    }

    fn jumlah_nilai_sen(&self) -> u32 {
        self.produk.values().map(|p| p.harga_sen).sum()
    }
}

fn produk_unik(senarai: &[Produk]) -> Vec<Produk> {
    let set: HashSet<Produk> = senarai.iter().cloned().collect();
    let mut v: Vec<Produk> = set.into_iter().collect();
    v.sort();
    v
}

fn main() {
    let mut katalog = Katalog::baru();
    katalog.tambah(Produk {
        kod: "P001".into(),
        nama: "Kopi".into(),
        harga_sen: 1250,
        kategori: Kategori::Makanan,
    });
    katalog.tambah(Produk {
        kod: "P002".into(),
        nama: "Teh".into(),
        harga_sen: 800,
        kategori: Kategori::Makanan,
    });
    katalog.tambah(Produk {
        kod: "P003".into(),
        nama: "Kabel USB".into(),
        harga_sen: 2500,
        kategori: Kategori::Elektronik,
    });
    katalog.tambah(Produk {
        kod: "P004".into(),
        nama: "Beras".into(),
        harga_sen: 3200,
        kategori: Kategori::Makanan,
    });

    println!("== Katalog ==");
    for p in katalog.senarai() {
        println!("{p}");
    }
    println!(
        "Jumlah nilai: RM{}.{:02}",
        katalog.jumlah_nilai_sen() / 100,
        katalog.jumlah_nilai_sen() % 100
    );
    match katalog.cari("P002") {
        Some(p) => println!("Cari P002: {p}"),
        None => println!("Cari P002: tiada"),
    }
    match katalog.cari("P999") {
        Some(p) => println!("Cari P999: {p}"),
        None => println!("Cari P999: tiada"),
    }

    println!("\n== Unik ==");
    let contoh = vec![
        Produk {
            kod: "P001".into(),
            nama: "Kopi".into(),
            harga_sen: 1250,
            kategori: Kategori::Makanan,
        },
        Produk {
            kod: "P002".into(),
            nama: "Teh".into(),
            harga_sen: 800,
            kategori: Kategori::Makanan,
        },
        Produk {
            kod: "P001".into(),
            nama: "Kopi".into(),
            harga_sen: 1250,
            kategori: Kategori::Makanan,
        },
    ];
    let unik = produk_unik(&contoh);
    println!("{} produk unik", unik.len());
    for p in &unik {
        println!("{p}");
    }

    println!("\n== Default & Debug ==");
    let tetapan = TetapanKatalog::default();
    println!("{tetapan:?}");
    let rahsia = Rahsia {
        pengguna: "ali".into(),
        token: "token-rahsia-123".into(),
    };
    println!("{rahsia:?}");
}

#[cfg(test)]
mod tests {
    use super::*;

    fn produk(kod: &str, nama: &str, harga_sen: u32) -> Produk {
        Produk {
            kod: kod.into(),
            nama: nama.into(),
            harga_sen,
            kategori: Kategori::Makanan,
        }
    }

    #[test]
    fn kategori_lalai_adalah_umum() {
        assert_eq!(Kategori::default(), Kategori::Umum);
    }

    #[test]
    fn hashset_membuang_produk_sama() {
        let a = produk("P001", "Kopi", 1250);
        let b = a.clone();
        let set: HashSet<Produk> = [a, b].into_iter().collect();
        assert_eq!(set.len(), 1);
    }

    #[test]
    fn display_produk() {
        let p = produk("P001", "Kopi", 1250);
        assert_eq!(p.to_string(), "Kopi [P001] RM12.50");
    }

    #[test]
    fn susunan_harga_menurun() {
        let mut senarai = vec![
            produk("P001", "Kopi", 1250),
            produk("P003", "Kabel USB", 2500),
            produk("P002", "Teh", 800),
        ];
        senarai.sort();
        assert_eq!(
            senarai.iter().map(|p| p.kod.as_str()).collect::<Vec<_>>(),
            vec!["P003", "P001", "P002"]
        );
    }

    #[test]
    fn default_tetapan_bukan_sifar() {
        let t = TetapanKatalog::default();
        assert_eq!(t.mata_wang, "MYR");
        assert_eq!(t.had_stok, 10);
        assert_eq!(t.kategori_lalai, Kategori::Umum);
    }

    #[test]
    fn debug_rahsia_tidak_bocorkan_token() {
        let r = Rahsia {
            pengguna: "ali".into(),
            token: "token-rahsia-123".into(),
        };
        let teks = format!("{r:?}");
        assert!(teks.contains("<disorok>"));
        assert!(!teks.contains("token-rahsia-123"));
    }

    #[test]
    fn katalog_cari_dan_jumlah() {
        let mut k = Katalog::baru();
        k.tambah(produk("P001", "Kopi", 1250));
        k.tambah(produk("P002", "Teh", 800));
        assert_eq!(k.cari("P002").map(|p| p.nama.as_str()), Some("Teh"));
        assert_eq!(k.cari("P999"), None);
        assert_eq!(k.jumlah_nilai_sen(), 2050);
    }
}
```

</details>

`cargo test` menghasilkan `test result: ok. 7 passed; 0 failed; 0 ignored`.

**Kenapa begini:**

- **Derive `Hash + Eq` pada `Produk`** membolehkan `HashSet<Produk>` mengesan
  duplikat. `Hash` memilih bucket; `Eq` membandingkan nilai dalam bucket. `Copy`
  tidak boleh digunakan kerana `Produk` memiliki `String`.
- **`Ord` manual menyusun harga menurun.** `#[derive(Ord)]` akan membandingkan
  `kod` dahulu kerana ia field pertama. `then_with` memberi tie-break yang
  konsisten dengan `PartialEq` derive (semua field), jadi kontrak `Ord` dipatuhi.
- **`PartialOrd` mengembalikan `Some(self.cmp(lain))`** kerana susunan `Produk`
  adalah total. Jangan lupa pasangan ini; `Ord` tanpa `PartialOrd` tidak sah.
- **`Display` manual** memformat wang dalam sen tanpa floating-point. `Debug`
  derive pada `Produk` kekal untuk log pembangun, tetapi `Display` ialah format
  untuk pengguna.
- **`Default` manual** memberi nilai perniagaan (`MYR`, `10`), bukan sifar.
  `Kategori` boleh derive `Default` kerana `Umum` ditanda `#[default]`.
- **`Debug` manual untuk `Rahsia`** menyorok token. Ini menunjukkan bahawa
  derive tidak sesuai apabila output perlu menapis field sensitif.
- **`Katalog` menggunakan `HashMap<String, Produk>`** dengan `kod` sebagai kunci;
  `senarai()` mengumpul nilai dan mengisih mengikut `Ord` produk supaya output
  deterministik walaupun susunan dalaman `HashMap` tidak tetap.

## 🏆 Cabaran

1. **Kunci ikut `kod` sahaja.** Tukar `Produk` supaya `PartialEq`, `Eq` dan
   `Hash` manual hanya membandingkan `kod`. Uji `HashMap<Produk, u32>` dengan
   produk yang sama `kod` tetapi `nama`/`harga_sen` berbeza. Terangkan mengapa
   derive `Hash` bersama `PartialEq` manual akan melanggar kontrak.
2. **Enum data dan `Default`.** Tambah `enum StatusStok { Tersedia(u32), Habis }`
   dengan derive `Debug, Clone, PartialEq, Eq`. Tulis `impl Default` yang
   memulangkan `Habis`, dan method `boleh_jual(&self) -> bool`. Uji kedua-dua
   varian.
3. **Harga `f64`.** Tukar `harga_sen` kepada `harga: f64`. Terangkan mengapa
   `#[derive(Ord)]` gagal. Tulis `Ord` manual menggunakan `total_cmp` (atau
   tukar semula kepada integer sen) dan uji nilai `0.1 + 0.2` dengan teliti.
4. **Serde.** Tambah `#[derive(Serialize, Deserialize)]` pada `Produk` dan
   `Kategori` (crate `serde` + `serde_json`). Uji round-trip JSON dan cuba
   `#[serde(deny_unknown_fields)]`. Mengapa field `Option` lebih sesuai daripada
   field wajib untuk input API yang mungkin tiada?
5. **Laporan audit.** Bina `struct LogAudit { masa: Instant, pengguna: String, token: String }`.
   Tulis `Debug` manual yang mencetak `pengguna` dan `<disorok>`, serta `PartialEq`
   yang mengabaikan `masa` dan `token`. Tulis ujian yang membuktikan rahsia tidak
   pernah muncul dalam output dan dua log dengan masa berbeza dianggap sama.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Buang `PartialEq, Eq, Hash` daripada derive `Produk`, kemudian:

```rust,ignore
use std::hash::{Hash, Hasher};

impl PartialEq for Produk {
    fn eq(&self, lain: &Self) -> bool {
        self.kod == lain.kod
    }
}

impl Eq for Produk {}

impl Hash for Produk {
    fn hash<H: Hasher>(&self, h: &mut H) {
        self.kod.hash(h);
    }
}
```

```rust,ignore
    #[test]
    fn kunci_ikut_kod() {
        let mut stok: HashMap<Produk, u32> = HashMap::new();
        stok.insert(produk("P001", "Kopi", 1250), 5);
        stok.insert(produk("P001", "Kopi O", 1400), 9); // kod sama
        assert_eq!(stok.len(), 1);
        let (kunci, bilangan) = stok.iter().next().unwrap();
        assert_eq!((kunci.nama.as_str(), *bilangan), ("Kopi", 9));
    }
```

Lihat baris terakhir: nilai diganti, tetapi **kunci lama kekal**. Peta itu masih menyebut "Kopi".

Kontraknya: jika `a == b`, hash mereka mesti sama. Derive `Hash` memasukkan `nama` dan `harga_sen`, jadi dua produk yang "sama" mendapat hash berbeza dan biasanya jatuh ke bucket berbeza. `HashMap` akan menyimpan kedua-duanya. Tiada ralat dan tiada panic. Clippy menangkapnya: `derived_hash_with_manual_eq`.

`Ord` dalam makmal kini turut melanggar kontraknya: ia berkata dua produk dengan kod sama tetapi harga berbeza **tidak** `Equal`. Pindahkan susunan harga keluar daripada `Ord`: jadikan `cmp` membandingkan `kod` sahaja, dan namakan susunan itu.

```rust,ignore
fn harga_menurun(a: &Produk, b: &Produk) -> Ordering {
    b.harga_sen.cmp(&a.harga_sen).then_with(|| a.nama.cmp(&b.nama)).then_with(|| a.kod.cmp(&b.kod))
}
```

`senarai` menggunakan `v.sort_by(|a, b| harga_menurun(a, b))`; `produk_unik` dan ujian susunan menggunakan `sort_by(harga_menurun)`.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
#[derive(Debug, Clone, PartialEq, Eq)]
enum StatusStok {
    Tersedia(u32),
    Habis,
}

impl Default for StatusStok {
    fn default() -> Self {
        StatusStok::Habis
    }
}

impl StatusStok {
    fn boleh_jual(&self) -> bool {
        matches!(self, StatusStok::Tersedia(n) if *n > 0)
    }
}
```

```rust,ignore
    #[test]
    fn status_stok() {
        assert_eq!(StatusStok::default(), StatusStok::Habis);
        assert!(StatusStok::Tersedia(3).boleh_jual());
        assert!(!StatusStok::Tersedia(0).boleh_jual());
        assert!(!StatusStok::Habis.boleh_jual());
    }
```

`Tersedia(0)` masih boleh dibina, jadi `boleh_jual` mesti menyemak nombornya. Untuk menjadikannya mustahil, guna `Tersedia(NonZeroU32)`.

`impl Default` itu boleh diganti dengan `#[default]` di atas `Habis` dan `Default` dalam derive; clippy pun mencadangkannya (`derivable_impls`). `#[default]` hanya sah pada varian unit. Jika lalainya `Tersedia(10)`, impl manual diperlukan.

</details>

<details><summary>Jawapan 3</summary>

`#[derive(Ord)]` memerlukan setiap medan `Ord`, dan `f64` tidak: `NaN` tidak lebih kecil, tidak lebih besar, dan tidak sama dengan apa-apa. `#[derive(Eq)]` dan `#[derive(Hash)]` pada `Produk` turut gagal, atas sebab yang sama.

```rust
use std::cmp::Ordering;

#[derive(Debug, Clone, Copy)]
struct Harga(f64);

impl Ord for Harga {
    fn cmp(&self, lain: &Self) -> Ordering {
        self.0.total_cmp(&lain.0)
    }
}

impl PartialOrd for Harga {
    fn partial_cmp(&self, lain: &Self) -> Option<Ordering> {
        Some(self.cmp(lain))
    }
}

impl PartialEq for Harga {
    fn eq(&self, lain: &Self) -> bool {
        self.cmp(lain) == Ordering::Equal // bukan derive: mesti sepadan dengan cmp
    }
}

impl Eq for Harga {}

fn main() {
    let mut h = [Harga(2.5), Harga(f64::NAN), Harga(0.8)];
    h.sort(); // tiada panic
    assert_eq!(h, [Harga(0.8), Harga(2.5), Harga(f64::NAN)]);

    assert!(Harga(0.1 + 0.2) != Harga(0.3)); // 0.30000000000000004
    assert_eq!(10 + 20, 30); // sen
}
```

`PartialEq` tidak di-derive kerana ia tidak bersetuju dengan `total_cmp`: bagi derive, `NaN != NaN` dan `-0.0 == 0.0`.

Baris kedua terakhir ialah sebab sebenar untuk kembali kepada sen. `Ord` yang betul membolehkan anda **menyusun** `f64`, tetapi dua harga yang sepatutnya sama masih berbeza. `HashSet`, `==` dan jumlah semuanya terkesan. Untuk wang, kekalkan `harga_sen: u32`: [Currency Handling](currency_handling_rust.md).

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
use serde::{Deserialize, Serialize};

// tambah Serialize, Deserialize pada derive Kategori dan Produk
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Produk {
    kod: String,
    nama: String,
    harga_sen: u32,
    kategori: Kategori,
    catatan: Option<String>,
}
```

```rust,ignore
    #[test]
    fn json_pergi_balik() {
        let json = r#"{"kod":"P001","nama":"Kopi","harga_sen":1250,"kategori":"Makanan"}"#;
        let p: Produk = serde_json::from_str(json).unwrap();
        assert_eq!(p.catatan, None); // tiada dalam input, dan itu sah

        let semula: Produk = serde_json::from_str(&serde_json::to_string(&p).unwrap()).unwrap();
        assert_eq!(p, semula);

        let silap = json.replace("nama", "nma");
        let ralat = serde_json::from_str::<Produk>(&silap).unwrap_err().to_string();
        assert!(ralat.starts_with("unknown field `nma`, expected one of `kod`, `nama`"));
    }
```

Tambah `catatan: None` di setiap tempat `Produk { … }` dibina.

- Medan `Option` yang tiada dalam JSON menjadi `None`. Medan wajib yang tiada memberi ``missing field `nama` ``, dan **seluruh** permintaan ditolak. Jadi `Option` ialah untuk maklumat yang pemanggil memang boleh tinggalkan, bukan cara mengelakkan ralat bagi medan yang anda perlukan.
- Tanpa `deny_unknown_fields`, medan yang salah eja diabaikan. Itu berbahaya pada medan `Option`: `"cattan"` diterima, dan `catatan` senyap-senyap menjadi `None`.
- `deny_unknown_fields` juga menolak pelanggan yang lebih baharu daripada pelayan anda. Guna ia untuk fail tetapan dan API dalaman. Selebihnya: [Serde](serde.md).

</details>

<details><summary>Jawapan 5</summary>

```rust
use std::fmt;
use std::time::Instant;

struct LogAudit {
    masa: Instant,
    pengguna: String,
    token: String,
}

impl fmt::Debug for LogAudit {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let LogAudit { masa: _, pengguna, token: _ } = self;
        f.debug_struct("LogAudit")
            .field("pengguna", pengguna)
            .field("token", &"<disorok>")
            .finish_non_exhaustive() // ".." menandakan ada medan yang tidak dipaparkan
    }
}

impl PartialEq for LogAudit {
    fn eq(&self, lain: &Self) -> bool {
        self.pengguna == lain.pengguna
    }
}

fn main() {
    let a = LogAudit { masa: Instant::now(), pengguna: "ali".into(), token: "rahsia-123".into() };
    let kemudian = a.masa + std::time::Duration::from_secs(60);
    let b = LogAudit { masa: kemudian, pengguna: "ali".into(), token: "rahsia-456".into() };

    assert_eq!(format!("{a:?}"), r#"LogAudit { pengguna: "ali", token: "<disorok>", .. }"#);
    for teks in [format!("{a:?}"), format!("{a:#?}"), format!("{:?}", Some(&a))] {
        assert!(!teks.contains("rahsia-123"));
    }
    assert!(a.masa != b.masa && a == b);
}
```

Dalam projek anda, pindahkan isi `main` ke dalam dua `#[test]`. Ujian itu memeriksa `{:#?}` dan `Some(&a)` juga, kerana log sebenar jarang mencetak struct itu secara terus.

`let LogAudit { … } = self` tanpa `..` membuat compiler berhenti apabila medan baharu ditambah (E0027). Seseorang mesti memutuskan sama ada medan itu rahsia.

Berhati-hati dengan `PartialEq` begini: `==` kini bermaksud "pengguna yang sama", bukan "log yang sama". Ia sesuai untuk ujian. Untuk kod biasa, method bernama seperti `pengguna_sama(&self, lain)` lebih jelas.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Apakah yang sebenarnya berlaku apabila anda menulis
`#[derive(Clone)]` pada struct?

- A) Rust menggunakan refleksi runtime untuk menyalin field
- B) Proc macro derive pada masa kompil menjana `impl Clone for Struct` yang
  memanggil `clone()` pada setiap field
- C) Compiler menukar struct kepada jenis `Copy` secara automatik
- D) Rust menjana `impl Display` untuk struct itu

<details><summary>Jawapan</summary>

**B.** `#[derive(Clone)]` ialah derive macro yang menghasilkan `impl Clone`
biasa. Tiada refleksi runtime. Ia tidak menjadikan jenis itu `Copy` (anda mesti
derive `Copy` secara berasingan dan memenuhi syaratnya), dan ia tidak
menghasilkan `Display`.

</details>

**2. Pilihan berganda.** Struct `Kunci { id: u32 }` perlu digunakan sebagai kunci
`HashMap` **dan** disusun dengan `.sort()`. Senarai derive mana yang paling
sesuai?

- A) `#[derive(Debug, PartialEq, Eq, Hash)]`
- B) `#[derive(Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]`
- C) `#[derive(Ord, Hash)]`
- D) `#[derive(Copy)]`

<details><summary>Jawapan</summary>

**B.** `HashMap` memerlukan `Hash + Eq` (dan `Eq` memerlukan `PartialEq`);
`.sort()` memerlukan `Ord` (yang memerlukan `Eq + PartialOrd`). A tiada `Ord`;
C melanggar supertrait; D tidak memberi `Eq`/`Hash`/`Ord` dan juga tidak
memenuhi `Clone`.

</details>

**3. Ramal output.** Apa yang dicetak?

```rust
#[derive(Debug, PartialEq, Eq, PartialOrd, Ord)]
struct Rekod {
    kod: u8,
    nama: &'static str,
}

fn main() {
    let mut v = vec![
        Rekod { kod: 2, nama: "B" },
        Rekod { kod: 1, nama: "Z" },
        Rekod { kod: 1, nama: "A" },
    ];
    v.sort();
    for r in v {
        println!("{} {}", r.kod, r.nama);
    }
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
1 A
1 Z
2 B
```

`#[derive(Ord)]` membandingkan `kod` dahulu (field pertama), kemudian `nama`.
Untuk `kod: 1`, `"A" < "Z"`, jadi `1 A` sebelum `1 Z`. Selepas itu `kod: 2`
berada di hujung.

</details>

**4. Ramal output + terangkan.** Apa output program ini, dan apa yang berubah
jika `PartialEq` ditulis manual berdasarkan `id` sahaja tanpa mengubah `Hash`?

```rust
use std::collections::HashSet;

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct Kunci {
    id: u32,
    nama: String,
}

fn main() {
    let a = Kunci { id: 1, nama: "Ali".into() };
    let b = Kunci { id: 1, nama: "Ali".into() };
    let c = Kunci { id: 1, nama: "Siti".into() };

    let set: HashSet<_> = [a, b, c].into_iter().collect();
    println!("{}", set.len());
}
```

<details><summary>Jawapan (output sebenar)</summary>

```text
2
```

`a` dan `b` sama untuk semua field, jadi hash sama dan `Eq` true; `HashSet`
menyimpan satu sahaja. `c` mempunyai `nama` berbeza, jadi walaupun `id` sama,
`c != a` dan ia disimpan sebagai elemen kedua. Output `2`.

Jika `PartialEq` manual hanya membandingkan `id`, maka `c == a` menjadi `true`.
Tetapi `#[derive(Hash)]` masih menghash `id` dan `nama`, jadi `hash(c)` mungkin
berbeza daripada `hash(a)`. Ini melanggar kontrak `a == b ⇒ hash(a) == hash(b)`:
`HashSet` boleh menyimpan kedua-duanya walaupun ia sepatutnya "sama", atau
carian `HashMap` boleh gagal. Pembetulan: tulis `Hash` manual yang hanya
menghash `id` (BAHAGIAN 4).

</details>

**5. Cari bug.** Kenapa kod ini tidak compile? Betulkan dengan perubahan
minimum.

```rust,compile_fail,E0277,noplayground
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Pekerja {
    nama: String,
    gaji: f64,
}

fn main() {
    let mut pekerja = vec![
        Pekerja { nama: "Ali".into(), gaji: 4500.0 },
        Pekerja { nama: "Siti".into(), gaji: 6000.0 },
    ];
    pekerja.sort();
}
```

<details><summary>Jawapan</summary>

`f64` melaksanakan `PartialEq` dan `PartialOrd`, tetapi **bukan** `Eq` atau
`Ord` (kerana `NaN`). Oleh itu derive `Eq` dan `Ord` pada `Pekerja` gagal.
Anda akan melihat E0277 yang menyebut `f64: Eq` atau `f64: Ord` tidak dipenuhi.

Pembetulan minimum untuk kes wang: simpan dalam integer sen (`u32`) dan derive
semua:

```rust
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Pekerja {
    nama: String,
    gaji_sen: u32,
}

fn main() {
    let mut pekerja = vec![
        Pekerja { nama: "Ali".into(), gaji_sen: 450_000 },
        Pekerja { nama: "Siti".into(), gaji_sen: 600_000 },
    ];
    pekerja.sort();
    println!("{:?}", pekerja);
}
```

Jika anda benar-benar perlu `f64`, jangan derive `Eq`/`Ord`; implement
`PartialOrd` manual dengan `partial_cmp` dan gunakan `sort_by` dengan
`total_cmp`, atau kekalkan `PartialEq`/`PartialOrd` sahaja. Jangan menulis
`impl Eq for Pekerja {}` jika kesamaan anda masih boleh melanggar hukum `Eq`
akibat `NaN`.

</details>

**6. Terangkan.** Mengapa `#[derive(Default)]` pada `struct Konfig { port: u16 }`
memberi `port: 0`, dan mengapa `#[derive(Debug)]` boleh menjadi masalah
keselamatan? Bagaimana anda membaiki kedua-duanya?

<details><summary>Jawapan</summary>

`#[derive(Default)]` memanggil `Default::default()` untuk setiap field. Untuk
`u16`, nilai lalai ialah `0`. Derive tidak tahu bahawa `port: 0` tidak sah;
ia hanya mengikut trait `Default` bagi `u16`.

`#[derive(Debug)]` mencetak **semua** field, termasuk `String` yang mungkin
mengandungi token atau kata laluan. Jika struct itu masuk ke log, rahsia bocor.

Pembetulan:

- Tulis `impl Default for Konfig` manual yang memulangkan `port: 8080` (atau
  nilai perniagaan lain).
- Tulis `impl fmt::Debug` manual yang menggantikan field sensitif dengan
  `"<disorok>"`, atau gunakan `derivative` dengan `Debug = "ignore"`.
- Jangan letak rahsia dalam struct yang di-derive `Debug`; bungkus dalam jenis
  khas yang tidak mendedahkan nilai.

</details>

**7. Reka bentuk.** Anda mempunyai `struct Pesanan { id: u32, item: String,
harga_sen: u32, status: Status }`. Anda perlu: (a) menyimpannya dalam `HashMap`
dengan `id` sebagai kunci, (b) menyusun senarai mengikut harga menurun,
(c) serialize ke JSON, (d) mencetak untuk pengguna tanpa field sensitif
(tiada rahsia dalam contoh ini, tetapi luahkan prinsipnya). Derive/impl mana yang
anda pilih?

<details><summary>Jawapan</summary>

- **(a) Kunci `HashMap`:** `#[derive(Debug, Clone, PartialEq, Eq, Hash)]` pada
  `Pesanan` dan `Status` (jika `Status` ialah enum unit/data yang semua field
  `Hash + Eq`). Jika kunci hanya `id`, pertimbangkan `HashMap<u32, Pesanan>`
  supaya tidak bergantung pada `Hash` semua field, atau tulis `PartialEq`/`Eq`/
  `Hash` manual berdasarkan `id` dan uji kontraknya.
- **(b) Susun harga menurun:** `#[derive(PartialEq, Eq)]` untuk kesamaan, kemudian
  `impl Ord`/`PartialOrd` manual dengan `harga_sen` descending dan tie-break
  `id`/`nama`. `#[derive(Ord)]` akan menyusun `id` dahulu jika `id` field
  pertama.
- **(c) JSON:** `#[derive(serde::Serialize, serde::Deserialize)]` pada `Pesanan`
  dan `Status`; guna `#[serde(rename_all = "camelCase")]` jika kontrak API
  memerlukan. Pastikan `Status` juga serde.
- **(d) Paparan pengguna:** `impl fmt::Display` manual untuk format yang sesuai
  (contohnya `"Pesanan #1 — Beras RM32.00"`). `Debug` derive hanya untuk log
  pembangun; jika ada rahsia, tulis `Debug` manual dan jangan `derive(Debug)`
  pada struct yang memuatkannya.

</details>

---

# 📌 Intipati

- **`#[derive(Trait)]` ialah proc macro pada masa kompil.** Ia menghasilkan
  `impl Trait for Jenis` biasa; tiada refleksi atau kos runtime untuk derive itu
  sendiri.
- **Derive bergantung pada field.** `Debug`, `Clone`, `PartialEq`, `PartialOrd`,
  `Hash` dan `Default` memerlukan setiap field melaksanakan trait berkenaan.
  Satu field yang gagal menggagalkan keseluruhan derive.
- **Supertrait mesti dipenuhi.** `Copy: Clone`, `Eq: PartialEq`,
  `Ord: Eq + PartialOrd`. Ini menghasilkan banyak ralat E0277 yang mudah
  dibetulkan dengan menambah derive yang hilang.
- **`PartialEq` vs `Eq`:** `f64` hanya `PartialEq` kerana `NaN`; jenis yang
  menjadi kunci `HashMap`/`HashSet` memerlukan `Eq + Hash` (dan `PartialEq`).
- **`Hash` mesti konsisten dengan `Eq`.** `a == b ⇒ hash(a) == hash(b)`.
  Compiler tidak menyemak kontrak ini; jika anda menulis `PartialEq` manual,
  tulis `Eq` dan `Hash` manual untuk field yang sama.
- **Susunan derive = susunan field.** `#[derive(PartialOrd, Ord)]` membandingkan
  field mengikut urutan deklarasi (dan varian enum mengikut urutan deklarasi).
  Untuk susunan perniagaan, tulis `Ord` manual dan kekalkan konsistensi dengan
  `PartialEq`.
- **`Copy` bukan untuk jenis heap.** `String`, `Vec<T>`, `File` dan jenis dengan
  `Drop` tidak boleh `Copy`. Gunakan `Clone` secara eksplisit dan pertimbangkan
  kos salinan.
- **`Default` derive ialah field-wise.** Ia memberi `0`, `""`, `false`, `None`
  atau `vec![]`; jika nilai perniagaan berbeza, tulis `impl Default` manual.
  Enum boleh derive `Default` dengan satu varian `#[default]` unit.
- **`Display` tidak boleh derive.** Tulis `impl fmt::Display` manual. `Debug`
  boleh derive, tetapi ia mencetak semua field; untuk rahsia, tulis manual atau
  gunakan `derivative`.
- **Helper attributes milik derive.** `#[serde(...)]`, `#[error(...)]`,
  `#[command(...)]`, `#[arg(...)]`, `#[builder(...)]` dan `#[derivative(...)]`
  hanya bermakna dengan derive yang sepadan.
- **Custom derive memerlukan crate proc-macro berasingan.** Guna `syn` dan
  `quote`, dan fahami bahawa macro hanya melihat token, bukan jenis yang telah
  disemak.
- **Baca ralat derive dengan tiga soalan:** trait apa, field/jenis mana, dan
  adakah pembetulan pada jenis field atau pada definisi jenis anda?

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Trait System](trait_system.md) | Trait, supertrait, method, static vs dynamic dispatch; asas kepada semua derive |
| [Struct & Enum](struct_enum.md) | Definisi struct/enum yang menjadi input derive; enum dengan data dan `#[default]` |
| [Generics](generics.md) | Bound pada jenis generik; derive menambah bound seperti `T: Clone` |
| [Move, Copy & Clone](move_vs_copy.md) | `Copy` vs `Clone` dari sudut ownership dan stack/heap |
| [Type Conversions](type_conversions.md) | `From`/`Into`/`TryFrom` manual; tiada derive standard untuk `From` |
| [Serde (JSON/TOML)](serde.md) | `Serialize`/`Deserialize` dan atribut `#[serde(...)]` |
| [Error Handling](error_handling.md) | `thiserror::Error`, `#[from]`, `#[source]`, rantaian ralat |
| [Macros Deklaratif](macros_declarative.md) | `macro_rules!`, `$crate`, dan perbandingan dengan tiga jenis proc macro |
| [HashMap](hashmap.md) | `Hash + Eq` sebagai kunci, collision, Entry API |
| [HashSet](hashsets.md) | Deduplikasi dan operasi set menggunakan `Hash + Eq` |
| [BinaryHeap](binaryheap.md) | Keperluan `Ord` untuk priority queue |
| [Advanced Traits](advanced_traits.md) | Operator overloading, susunan separa (`PartialOrd`), supertrait |
| [Unit Testing](unit_testing.md) | Menguji kontrak derive (`HashSet`, susunan, `Debug` tidak bocor) |
| [Debugging Guide](debugging_guide.md) | Membaca diagnostik E0277/E0204 dan cadangan compiler |

---

# 📋 Rujukan Pantas — Derive Cheat Sheet

## Standard Library Derives

```text
#[derive(Debug)]       format {:?}/{:#?}, dbg!()       perlu semua field Debug
#[derive(Clone)]       .clone() salinan eksplisit      perlu semua field Clone
#[derive(Copy)]        salinan bitwise tersirat        perlu Clone + semua field Copy + tiada Drop
#[derive(PartialEq)]   == dan !=                       perlu semua field PartialEq
#[derive(Eq)]          kesamaan total                  perlu PartialEq + semua field Eq
#[derive(PartialOrd)]  <, >, <=, >=                    perlu PartialEq + semua field PartialOrd
#[derive(Ord)]         .sort(), .max(), .min()         perlu Eq + PartialOrd + semua field Ord
#[derive(Hash)]        kunci HashMap/HashSet           perlu semua field Hash; konsisten dengan Eq
#[derive(Default)]     Jenis::default()                perlu semua field Default
```

## Kombinasi Lazim

```text
Struct data biasa:
  #[derive(Debug, Clone, PartialEq)]

Kunci HashMap/HashSet:
  #[derive(Debug, Clone, PartialEq, Eq, Hash)]

Nilai yang boleh disusun:
  #[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]

Nilai kecil tanpa heap:
  #[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]

Konfigurasi dengan default:
  #[derive(Debug, Clone, PartialEq)]
  impl Default for Konfigurasi { ... }   // nilai perniagaan

Struct API/JSON:
  #[derive(Debug, Clone, Serialize, Deserialize)]

Struct lengkap:
  #[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]

Ralat aplikasi:
  #[derive(Debug, thiserror::Error)]
```

## Crate Lain

```text
serde          #[derive(Serialize, Deserialize)]       JSON/TOML/dll; #[serde(...)]
thiserror      #[derive(Error)]                        Display + Error + #[from] + #[source]
clap           #[derive(Parser)]                       #[command(...)], #[arg(...)]
               #[derive(Args)], #[derive(Subcommand)]
strum          #[derive(EnumIter, EnumString, Display, EnumIs)]
typed-builder  #[derive(TypedBuilder)]                 #[builder(...)]
derivative     #[derive(Derivative)]                   #[derivative(Debug = "ignore")]
```

## Pilih Derive atau Manual?

```text
Guna DERIVE:
  ✔ Semua field melaksanakan trait
  ✔ Perilaku standard adalah betul untuk domain
  ✔ Tiada rahsia yang perlu disembunyikan dalam Debug
  ✔ Susunan field = susunan yang dikehendaki untuk Ord

TULIS MANUAL:
  ✔ Ada field sensitif (Debug)
  ✔ Format pengguna (Display)
  ✔ Kesamaan/Hash berdasarkan subset field (PartialEq/Eq/Hash)
  ✔ Susunan perniagaan berbeza daripada susunan field (Ord)
  ✔ Nilai lalai perniagaan (Default)
  ✔ Ada field yang tidak melaksanakan trait (contoh Instant, MutexGuard)
```

## Peta Ralat Derive

```text
E0277  trait/Fn bound tidak dipenuhi
       → field tiada trait: derive pada jenis field, atau Debug manual
       → supertrait hilang: tambah Clone (untuk Copy), PartialEq (untuk Eq),
         Eq/PartialOrd (untuk Ord)

E0204  trait Copy tidak boleh dilaksanakan
       → ada field bukan Copy (String, Vec, ...) atau jenis ada Drop
       → kekalkan Clone, buang Copy

E0277  Instant: Default atau jenis lain tiada Default
       → bungkus Option<T>, atau tulis impl Default manual

E0277  tidak dapat bandingkan Jenis dengan Jenis (Eq/Ord)
       → tambah PartialEq/Eq/PartialOrd, atau semak field f64

E0277  Hash tidak konsisten (bukan ralat compile)
       → kesan pada runtime: carian HashMap gagal
       → tulis Hash manual untuk field yang sama dengan PartialEq
```

## Golden Rules

```text
✔ Ingat: derive = proc macro → impl biasa, bukan runtime reflection
✔ Setiap field mesti melaksanakan trait yang di-derive
✔ Copy mesti bersama Clone; Eq bersama PartialEq; Ord bersama Eq + PartialOrd
✔ Tulis PartialEq, Eq dan Hash manual sebagai satu set
✔ Pastikan Ord konsisten dengan Eq (a == b ⇔ cmp == Equal)
✔ Tulis Display manual; jangan harap derive
✔ Tulis Debug manual atau derivative untuk field sensitif
✔ Tulis Default manual untuk nilai perniagaan
✔ Guna #[serde(...)], #[error(...)], #[command(...)] hanya dengan derive sepadan
✔ Uji kontrak: HashSet dedup, susunan, output Debug, Default

✘ Jangan derive Copy pada jenis yang memiliki String/Vec/File
✘ Jangan derive Ord pada struct dengan f64
✘ Jangan campur Hash derive dengan PartialEq manual subset field
✘ Jangan letak token/kata laluan dalam struct yang di-derive Debug
✘ Jangan andaikan derive Default memberi nilai domain yang munasabah
✘ Jangan tulis impl Eq/Ord/Hash manual tanpa menguji kontraknya
✘ Jangan cuba guna proc macro dari crate yang sama
```

---

**Seterusnya:** [Type Conversions](type_conversions.md) · [Trait System](trait_system.md)







