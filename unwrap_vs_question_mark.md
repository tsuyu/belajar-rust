# ⚠️ unwrap() vs ?: Siapa yang Memutuskan?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Option & Result](option_result.md)
>
> 🎯 **Anda akan boleh:**
> - putuskan siapa yang patut menangani satu kegagalan: bug, dunia luar, atau satu item
> - tentukan bila `unwrap`/`expect` wajar, dan tulis mesej `expect` yang berguna
> - tambah konteks supaya ralat boleh dibetulkan tanpa membuka kod
> - kenal pasti `?` yang salah: dalam gelung, dan di antara dua perubahan
> - cari ralat yang disenyapkan oleh `unwrap_or`, `.ok()` dan `let _ =`
> - pilih kod keluar, dan strategi ralat bagi setiap lapisan aplikasi
> - baca dan betulkan 5 ralat `?` yang biasa
>
> ➡️ **Seterusnya:** [Error Handling](error_handling.md) · 🔗 **Berkaitan:** [Error Handling](error_handling.md), [Option & Result](option_result.md), [Null vs Rust](null_vs_rust.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi satu soalan: apabila sesuatu gagal, **siapa yang memutuskan**? Bila `unwrap` dan `expect` wajar, bila `?` salah, dan strategi mengikut lapisan.
> Mekanik `?` dan method `Result` → [Option & Result](option_result.md#b4-operator---cara-idiomatik). Jenis ralat sendiri, `thiserror`, `anyhow` dan rantai punca → [Error Handling](error_handling.md).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows. ID thread ditulis `(…)`, dan baris nota `RUST_BACKTRACE` dibuang. Beberapa mesej compiler hanya menunjukkan baris yang penting.

---

## 🎬 Senario: Pembetulan yang Memburukkan Keadaan

Setiap akhir bulan, satu program menghantar slip gaji. Bulan ini, seseorang menaip gaji Chong dengan koma.

```rust,should_panic
fn main() {
    let fail = "Aina;250000\nBadrul;310000\nChong;2,800.00\nDevi;295000\nErna;270000";
    for baris in fail.lines() {
        let (nama, sen) = baris.split_once(';').unwrap();
        let sen: u32 = sen.parse().unwrap();
        println!("slip dihantar: {nama}, {sen} sen");
    }
}
```

```text
slip dihantar: Aina, 250000 sen
slip dihantar: Badrul, 310000 sen

thread 'main' (…) panicked at src\main.rs:5:36:
called `Result::unwrap()` on an `Err` value: ParseIntError { kind: InvalidDigit }
```

Devi dan Erna tidak menerima slip. "`unwrap` itu jahat," kata semua orang. "Guna `?`." Jadi anda menggantikan setiap satu:

```rust
use std::error::Error;

fn main() -> Result<(), Box<dyn Error>> {
    let fail = "Aina;250000\nBadrul;310000\nChong;2,800.00\nDevi;295000\nErna;270000";
    for baris in fail.lines() {
        let (nama, sen) = baris.split_once(';').ok_or("tiada ;")?;
        let sen: u32 = sen.parse()?;
        println!("slip dihantar: {nama}, {sen} sen");
    }
    Ok(())
}
```

```text
slip dihantar: Aina, 250000 sen
slip dihantar: Badrul, 310000 sen

Error: ParseIntError { kind: InvalidDigit }
```

Bandingkan. Devi dan Erna **masih** tidak menerima slip. Dan mesejnya kini **lebih teruk**: `unwrap` sekurang-kurangnya memberitahu baris kod yang gagal. Yang ini tidak memberitahu apa-apa.

`?` tidak menyelesaikan masalah. Ia memindahkannya kepada pemanggil, dan pemanggil `main` ialah tiada siapa. Tiada sesiapa pernah **memutuskan** apa yang patut berlaku apabila satu baris rosak. Inilah keputusannya:

```rust
use std::process::ExitCode;

fn slip(baris: &str) -> Result<(&str, u32), String> {
    let (nama, sen) = baris.split_once(';').ok_or_else(|| format!("{baris:?}: tiada ';'"))?;
    let sen = sen.parse().map_err(|e| format!("gaji {nama} ialah {sen:?}: {e}"))?;
    Ok((nama, sen))
}

fn main() -> ExitCode {
    let fail = "Aina;250000\nBadrul;310000\nChong;2,800.00\nDevi;295000\nErna;270000";
    let mut gagal = 0;
    for (i, baris) in fail.lines().enumerate() {
        match slip(baris) {
            Ok((nama, sen)) => println!("slip dihantar: {nama}, {sen} sen"),
            Err(sebab) => {
                gagal += 1;
                println!("baris {} DILANGKAU: {sebab}", i + 1);
            }
        }
    }
    if gagal == 0 { ExitCode::SUCCESS } else { ExitCode::FAILURE }
}
```

```text
slip dihantar: Aina, 250000 sen
slip dihantar: Badrul, 310000 sen
baris 3 DILANGKAU: gaji Chong ialah "2,800.00": invalid digit found in string
slip dihantar: Devi, 295000 sen
slip dihantar: Erna, 270000 sen
```

Empat slip dihantar. Satu dilaporkan, dengan nama, nilai dan sebabnya. Program keluar dengan kod 1, jadi penjadual tahu ada yang perlu dilihat.

Perhatikan bahawa `?` **masih digunakan**, dalam `slip`. Ia betul di situ: `slip` tidak tahu sama ada satu slip yang rosak patut menghentikan semuanya. `main` tahu.

## 🤔 Fikir Dulu

1. Fungsi anda menemui ralat. Bagaimana anda tahu sama ada ia patut `?`, `match`, atau panic?
2. `"42".parse::<i32>().unwrap()`. Adakah ini kod yang buruk?
3. Satu fungsi menolak baki akaun A, kemudian `?` gagal semasa mencari akaun B. Apa keadaan data anda?

<details>
<summary>💡 Petunjuk</summary>

1. Tanya: siapa boleh **berbuat sesuatu** tentangnya? [Bab 1](#bab-1-siapa-yang-memutuskan-).
2. Tidak. Tiada input yang boleh menggagalkannya. [Bab 2](#bab-2-unwrap-expect-dan-panic-).
3. Duit A sudah ditolak, dan tidak sampai ke mana-mana. `?` tidak membatalkan apa-apa. [Bab 4](#bab-4-bila--salah-).
</details>

## 🗺️ Visual: Keputusan Naik, Bukan Hilang

```text
main / handler     ◄── MEMUTUSKAN: langkau? henti? kod keluar? 404 atau 500?
    ▲                   dan mencatat, SEKALI
    │ ?
khidmat            ◄── MENTERJEMAH: "baris DB tiada" → "pekerja tiada"
    ▲
    │ ? + konteks
parse / DB / fail  ◄── MELAPOR: apa, di mana, nilai apa

unwrap() di mana-mana aras: terus keluar melalui tingkap.
Tiada siapa di atas sempat bertanya.
```

## 🧾 Analogi: Pekerja Baharu di Kaunter

Pelanggan meminta sesuatu yang tidak dijangka.

| Pekerja | Kod |
|---|---|
| Menekan penggera, dan semua orang keluar dari bangunan | `unwrap()` |
| Sama, sambil menjerit sebabnya | `expect("…")` |
| "Saya tanya penyelia." | `?` |
| "Saya tanya penyelia", **dengan nota**: siapa, borang mana, medan mana | `map_err(…)?` |
| Menyelesaikannya di kaunter | `match` |
| Mengangguk, dan membuang borang itu ke dalam tong | `.ok()`, `unwrap_or(0)` |

"Tanya penyelia" ialah jawapan yang baik. Tetapi jika setiap orang berkata begitu, termasuk penyelia, tiada siapa bekerja. Itulah `?` sampai ke `main`.

---

## Peta Pembelajaran

```text
Bab 1  Siapa yang memutuskan?
Bab 2  unwrap(), expect(), dan panic!
Bab 3  ? tanpa konteks
Bab 4  Bila ? salah
Bab 5  Ralat yang disenyapkan
Bab 6  Hujung program
Bab 7  Strategi mengikut lapisan
Bab 8  Audit kod lama
🔬 Di Bawah Tabir · 🧪 5 Ralat · ❓ Apa Jadi Kalau
🏗️ Makmal: Import Bayaran
```

---

# BAB 1: Siapa yang Memutuskan? 🧭

| Apa yang gagal | Contoh | Siapa boleh berbuat sesuatu | Tulis |
|---|---|---|---|
| **Kod anda** (bug) | index yang mustahil, andaian yang dilanggar | pengaturcara, esok | `expect`, `assert!`, `panic!` |
| **Dunia luar** | fail tiada, rangkaian putus, input salah | pemanggil, sekarang | `?` dengan konteks |
| **Satu daripada banyak** | satu baris fail, satu e-mel | gelung itu | `match`: catat, teruskan |
| **Permulaan program** | tetapan rosak, port sudah digunakan | orang yang menjalankannya | berhenti segera, dengan mesej yang jelas |
| **Yang memang tidak penting** | memadam fail sementara | tiada siapa | abaikan, **dan tulis sebabnya** |

Empat soalan, mengikut turutan:

```text
1. Bolehkah ini berlaku tanpa bug dalam kod saya?
      tidak ──► expect("kenapa saya yakin")
2. Adakah fungsi INI tahu apa yang patut dibuat?
      ya ─────► match di sini
3. Bolehkah pemanggil faham ralat ini tanpa membaca kod saya?
      tidak ──► tambah konteks dahulu
4.            ──► ?
```

## Sejauh Mana Panic Merebak?

```rust
use std::thread;

fn main() {
    let kerja = thread::spawn(|| {
        let harga: u32 = "2,50".parse().unwrap();
        harga
    });
    println!("kerja: {}", if kerja.join().is_err() { "panic" } else { "siap" });
    println!("main masih hidup");
}
```

```text
kerja: panic
main masih hidup
```

(Mesej panic thread itu keluar pada stderr.)

| Panic berlaku dalam | Yang mati |
|---|---|
| thread `main` | seluruh program, kod keluar 101 |
| thread lain | thread itu. `join()` memberi `Err`; jika tiada siapa memanggil `join`, tiada siapa tahu |
| handler Axum | sambungan itu sahaja; pelayan terus berjalan |
| sambil memegang `Mutex` | `Mutex` itu "poisoned", dan `lock().unwrap()` **seterusnya** turut panic |
| mana-mana, dengan `panic = "abort"` | seluruh program |

Baris keempat ialah cara satu permintaan yang rosak menjatuhkan setiap permintaan selepasnya yang menggunakan `Mutex` yang sama: [Multithreading](multithreading.md).

---

# BAB 2: unwrap(), expect(), dan panic! 💥

`unwrap` bukan jahat. Ia satu dakwaan: **"ini tidak mungkin gagal, dan jika gagal, kod saya salah."** Soalannya hanya sama ada dakwaan itu benar.

| Tempat | Wajar? | Kenapa |
|---|---|---|
| Ujian | ya | panic **ialah** cara ujian gagal |
| Nilai yang ditulis dalam kod: `"42".parse()`, `Regex::new(r"^\d+$")` | ya | tiada input luar; gagal bermaksud salah taip anda |
| Sudah dibuktikan beberapa baris di atas | ya, dengan `expect` | tetapi lihat jika buktinya boleh menjadi jenis |
| Permulaan program | `expect`, atau `Err` dari `main` | tiada pengguna lagi, dan berhenti awal lebih baik |
| `mutex.lock().unwrap()` | biasanya ya | ia hanya gagal jika thread lain panic **sambil memegang** kunci itu |
| Prototaip | ya, sementara | tandakan dengan `todo!()` atau komen, dan [cari semula](#bab-8-audit-kod-lama-) |
| Input pengguna, fail, rangkaian, pangkalan data | **tidak** | ia akan gagal, dan bukan salah anda |

## Mesej `expect`

`expect` dibaca oleh orang yang sedang membaiki pada pukul dua pagi. Jangan tulis apa yang berlaku. Tulis **kenapa anda yakin ia tidak akan berlaku**:

```rust,should_panic
fn main() {
    let teks = std::fs::read_to_string("templat.html")
        .expect("templat.html sepatutnya dipasang bersama program");
    println!("{teks}");
}
```

```text
thread 'main' (…) panicked at src\main.rs:3:10:
templat.html sepatutnya dipasang bersama program: Os { code: 2, kind: NotFound, message: "The system cannot find the file specified." }
```

| Kurang membantu | Lebih membantu |
|---|---|
| `"gagal baca fail"` | `"templat.html sepatutnya dipasang bersama program"` |
| `"unwrap gagal"` | `"senarai disemak tidak kosong di atas"` |
| `"DATABASE_URL"` | `"DATABASE_URL mesti ditetapkan (lihat README)"` |

`Result::expect` menambah ralat asal di hujung mesej anda. `Option::expect` tiada apa untuk ditambah: mesej anda sahaja.

## Hapuskan `unwrap` dengan Jenis

Sering kali bukti anda boleh diberi kepada compiler:

```rust
fn paling_mahal(harga: &[u32]) -> Option<u32> {
    // Sebelum: if harga.is_empty() { return None; } let mut maks = harga[0];
    let (pertama, baki) = harga.split_first()?;
    let mut maks = *pertama;
    for &h in baki {
        maks = maks.max(h);
    }
    Some(maks)
}

fn main() {
    println!("{:?} {:?}", paling_mahal(&[250, 900, 410]), paling_mahal(&[]));
}
```

```text
Some(900) None
```

(`harga.iter().copied().max()` lebih pendek. Yang penting ialah coraknya: **semakan dan nilai datang bersama**.)

| Bukti yang boleh terpisah | Bukti dalam jenis |
|---|---|
| `if !v.is_empty() { v[0] }` | `if let Some(x) = v.first()` |
| `if m.contains_key(&k) { m[&k] }` | `if let Some(x) = m.get(&k)` |
| `if x.is_some() { x.unwrap() }` | `if let Some(x) = x` |

## `unwrap` yang Gagal Semasa Compile

Dalam `const`, panic berlaku pada masa compile. `unwrap` di sini tidak pernah sampai kepada pengguna:

```rust,compile_fail,E0080
use std::num::NonZeroU32;

const PEKERJA: NonZeroU32 = NonZeroU32::new(0).unwrap();

fn main() {
    println!("{PEKERJA}");
}
```

```text
error[E0080]: evaluation panicked: called `Option::unwrap()` on a `None` value
3 | const PEKERJA: NonZeroU32 = NonZeroU32::new(0).unwrap();
  |                             ^^^^^^^^^^^^^^^^^^^^^^^^^^^ evaluation of `PEKERJA` failed here
```

Dengan `new(4)`, ia compile, dan anda ada bukti bahawa ia bukan sifar.

## 🧠 Brain Teaser #1

Berapa daripada tiga baris ini akan panic?

```rust,should_panic
fn main() {
    let harga: Vec<u32> = vec![];
    let _ = harga[0];
    let _ = harga.first().unwrap();
    let _ = harga.first().expect("menu tidak boleh kosong");
}
```

<details>
<summary>👀 Jawapan</summary>

**Satu.** Program berhenti pada baris pertama; dua lagi tidak pernah dijalankan.

```text
thread 'main' (…) panicked at src\main.rs:3:18:
index out of bounds: the len is 0 but the index is 0
```

Jika dijalankan berasingan, ketiga-tiganya panic, dan ketiga-tiganya menunjukkan baris kod **anda**. Bezanya ialah ayatnya: `index out of bounds: …`, ``called `Option::unwrap()` on a `None` value``, dan `menu tidak boleh kosong`. Hanya yang terakhir memberitahu **andaian** yang dilanggar.
</details>

---

# BAB 3: `?` Tanpa Konteks 🏷️

Senario menunjukkannya: `unwrap` tahu **di mana**, tetapi tidak tahu kenapa ia penting. `?` membawa **sebab**, tetapi melupakan di mana. Tiada nombor baris, tiada nama fail, tiada nilai.

Anda yang mesti menambahnya, dan tempat yang betul ialah tempat terakhir yang masih **tahu**:

```rust
fn sen(teks: &str) -> Result<u32, String> {
    teks.parse().map_err(|e| format!("{teks:?}: {e}")) // tahu nilainya
}

fn baris(teks: &str) -> Result<(u32, u32), String> {
    let (harga, hantar) = teks.split_once(';').ok_or("tiada ';'")?;
    let harga = sen(harga).map_err(|e| format!("harga {e}"))?; // tahu lajurnya
    let hantar = sen(hantar).map_err(|e| format!("penghantaran {e}"))?;
    Ok((harga, hantar))
}

fn jumlah(fail: &str) -> Result<u32, String> {
    let mut jumlah = 0;
    for (i, teks) in fail.lines().enumerate() {
        let (harga, hantar) = baris(teks).map_err(|e| format!("baris {}: {e}", i + 1))?;
        jumlah += harga + hantar;
    }
    Ok(jumlah)
}

fn main() {
    println!("{:?}", jumlah("250;500\n900;500"));
    match jumlah("250;500\n900;RM5") {
        Ok(n) => println!("{n}"),
        Err(e) => println!("{e}"),
    }
}
```

```text
Ok(2150)
baris 2: penghantaran "RM5": invalid digit found in string
```

Setiap aras menambah **satu** perkara yang hanya ia tahu. Tiada yang mengulang.

**Ujian mesej:** bolehkah orang yang menerimanya membetulkan masalah itu **tanpa membuka kod**? `invalid digit found in string`: tidak. `baris 2: penghantaran "RM5": …`: ya.

Perangkap kecil: `map_err(|_| "PORT tidak ditetapkan")` membuang sebab asal. `env::var` juga gagal apabila nilainya **ada** tetapi bukan Unicode, dan mesej itu menjadi palsu. Tangkap `e`, dan masukkannya.

Untuk aplikasi, crate `anyhow` memberi `.with_context(|| …)?`, yang menyimpan setiap aras berasingan. Jangan tulis punca ke dalam mesej **dan** ke dalam rantai: ia dicetak dua kali. Kedua-duanya: [Error Handling](error_handling.md#anyhow--error-handling-mudah).

---

# BAB 4: Bila `?` Salah ⛔

## Dalam Gelung

`?` keluar dari **fungsi**, bukan dari pusingan itu. Dalam gelung, satu item yang rosak menghentikan semua yang selepasnya.

| Kerja | Satu item gagal | Tulis |
|---|---|---|
| Jumlah invois, pemindahan tetapan | hasilnya tidak bermakna tanpa item itu | `?` |
| Hantar e-mel, import baris yang bebas | yang lain masih berguna | `match`, catat, teruskan |
| Sambungan ke pangkalan data putus | item seterusnya pun akan gagal | berhenti |

Baris ketiga selalu dilupakan. "Catat dan teruskan" untuk **semua** ralat akan menghasilkan 40,000 baris log yang sama. Bezakan ralat **item** daripada ralat **persekitaran**.

Dan jangan berhenti pada "teruskan". Item yang dilangkau mesti muncul dalam laporan, dan dalam kod keluar.

## Di Antara Dua Perubahan

`?` keluar serta-merta. Ia **tidak** membatalkan apa yang sudah dibuat di atasnya:

```rust
struct Pawagam {
    kosong: u32,
    baucar: Vec<&'static str>,
}

impl Pawagam {
    fn tempah_salah(&mut self, kod: &str) -> Result<(), String> {
        self.kosong -= 1;
        let i = self.baucar.iter().position(|b| *b == kod).ok_or("baucar tidak sah")?;
        self.baucar.remove(i);
        Ok(())
    }

    fn tempah(&mut self, kod: &str) -> Result<(), String> {
        // Semak: semua yang boleh gagal
        let kosong = self.kosong.checked_sub(1).ok_or("penuh")?;
        let i = self.baucar.iter().position(|b| *b == kod).ok_or("baucar tidak sah")?;
        // Ubah: tiada `?` selepas baris ini
        self.kosong = kosong;
        self.baucar.remove(i);
        Ok(())
    }
}

fn main() {
    let mut p = Pawagam { kosong: 10, baucar: vec!["A1", "B2"] };
    println!("{:?}, kosong: {}", p.tempah_salah("X9"), p.kosong);

    let mut p = Pawagam { kosong: 10, baucar: vec!["A1", "B2"] };
    println!("{:?}, kosong: {}", p.tempah("X9"), p.kosong);
    println!("{:?}, kosong: {}", p.tempah("A1"), p.kosong);
}
```

```text
Err("baucar tidak sah"), kosong: 9
Err("baucar tidak sah"), kosong: 10
Ok(()), kosong: 9
```

Baris pertama: tempahan ditolak, dan kerusi itu tetap hilang. Fungsinya memulangkan `Err` dengan betul. Ujian yang hanya menyemak `is_err()` akan lulus.

**Peraturannya: semak semua, kemudian ubah semua.** Letakkan semua `?` di atas perubahan yang pertama. Jika mustahil (dua jadual dalam pangkalan data), guna transaksi: dengan sqlx, transaksi yang di-drop sebelum `commit()` akan dibatalkan.

## Dalam Closure

`?` keluar dari closure itu, bukan dari fungsi di luarnya. Dalam `for_each`, ia langsung tidak compile ([Ralat 2](#ralat-2--dalam-for_each)). Guna `for`, `try_for_each`, atau `collect::<Result<_, _>>()`.

---

# BAB 5: Ralat yang Disenyapkan 🤐

Ini lebih buruk daripada `unwrap`. Panic sekurang-kurangnya bising.

| Kod | Apa yang hilang | Bila ia wajar |
|---|---|---|
| `.unwrap_or(0)`, `.unwrap_or_default()` | data rosak menjadi sifar yang sah | "tiada" memang bermaksud nilai itu |
| `.ok()` | sebabnya | anda memang hanya mahu tahu ada atau tiada |
| `let _ = f();` | segala-galanya | kegagalan itu tidak mengubah apa-apa; tulis sebabnya |
| `if let Ok(x) = f() { … }` | laluan `Err` | sama |
| `.filter_map(\|x\| x.ok())` | berapa banyak yang dibuang | hampir tidak pernah untuk data pengguna |

## Lalai yang Terlalu Murah Hati

"Jika fail tetapan tiada, guna lalai." Munasabah. Tetapi `unwrap_or_else(|_| lalai)` berkata: "jika **apa-apa** berlaku, guna lalai."

```rust
use std::{fs, io};

fn tetapan(laluan: &str) -> io::Result<String> {
    match fs::read_to_string(laluan) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => Ok("tema = biru".to_string()),
        lain => lain, // berjaya, atau ralat yang sebenar
    }
}

fn main() {
    println!("{:?}", tetapan("tetapan-tiada.txt"));
    println!("ada tetapi tidak boleh dibaca: {}", tetapan(".").is_err());
}
```

```text
Ok("tema = biru")
ada tetapi tidak boleh dibaca: true
```

Fail yang **tiada** ialah pilihan pengguna. Fail yang ada tetapi tidak boleh dibaca ialah masalah, dan pengguna yang menukar temanya semalam mahu tahu.

## 🧠 Brain Teaser #2

Kod ini melepasi semakan. Apa yang akan berlaku pada hari cakera penuh?

```rust,noplayground
fn simpan(laporan: &str) {
    let _ = std::fs::write("laporan.txt", laporan);
    println!("Laporan disimpan.");
}
```

<details>
<summary>👀 Jawapan</summary>

Ia mencetak "Laporan disimpan." Tiada laporan.

Tanpa `let _ =`, compiler memberi amaran `unused_must_use`. Seseorang menyenyapkannya dengan cara yang paling cepat. Pulangkan `io::Result<()>`, dan cetak mesej itu selepas `?`.
</details>

---

# BAB 6: Hujung Program 🚪

Di `main`, tiada lagi penyelia. Apa yang keluar di sini dibaca oleh manusia (stderr) dan oleh mesin (kod keluar).

| `main` | stderr | Kod keluar |
|---|---|---|
| selesai, atau `Ok(())` | | 0 |
| panic | `thread 'main' panicked at …` | 101 |
| `Err(e)` | `Error: ` dan `e` dalam bentuk **`Debug`** | 1 |
| `ExitCode::from(3)` | apa yang anda cetak | 3 |
| `process::exit(3)` | apa yang anda cetak | 3, dan **`Drop` tidak dijalankan** |

Baris ketiga menjelaskan mesej buruk dalam Senario: `main` mencetak `{:?}`, bukan `{}`. Untuk program yang digunakan orang lain, pisahkan kerja daripada paparan:

```rust
use std::process::ExitCode;

fn jalan(hujah: &[&str]) -> Result<u32, String> {
    let [teks] = hujah else {
        return Err("guna: kira <nombor>".to_string());
    };
    let n: u32 = teks.parse().map_err(|e| format!("{teks:?} bukan nombor: {e}"))?;
    Ok(n * 2)
}

fn main() -> ExitCode {
    let hujah = ["12x"]; // dalam program sebenar: std::env::args().skip(1)
    match jalan(&hujah) {
        Ok(n) => {
            println!("{n}");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ralat: {e}");
            ExitCode::FAILURE
        }
    }
}
```

```text
ralat: "12x" bukan nombor: invalid digit found in string
```

Semua logik ada dalam `jalan`, jadi ia boleh diuji tanpa menjalankan program. `main` hanya mencetak dan memilih kod.

**Kod keluar bukan hiasan.** Cron, systemd, CI dan `&&` dalam shell hanya melihat nombor itu. Program yang menolak separuh datanya dan keluar dengan 0 telah **berjaya**, setakat yang sesiapa tahu.

---

# BAB 7: Strategi Mengikut Lapisan 🏛️

| Lapisan | Tugas | Ralatnya bercakap tentang | Jangan |
|---|---|---|---|
| **Bawah** (DB, fail, API) | lapor dengan tepat | sambungan, baris, fail | putuskan status HTTP |
| **Tengah** (khidmat) | terjemah maksud | pekerja, pesanan, kuota | bocorkan `sqlx::Error` sebagai "tiada pekerja" |
| **Atas** (handler, `main`) | putuskan, dan catat | status, mesej pengguna, kod keluar | tunjukkan butiran dalaman |

```rust
use std::fmt;

enum RalatDb {
    Putus(&'static str),
}

impl fmt::Display for RalatDb {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            RalatDb::Putus(pelayan) => write!(f, "{pelayan} tidak menjawab"),
        }
    }
}

enum RalatKhidmat {
    PekerjaTiada(u32),
    PekerjaTidakAktif,
    Db(RalatDb),
}

impl From<RalatDb> for RalatKhidmat {
    fn from(e: RalatDb) -> Self {
        RalatKhidmat::Db(e)
    }
}

struct Pekerja {
    nama: &'static str,
    aktif: bool,
}

// Bawah: "tiada baris" bukan ralat. "Tidak dapat bertanya" ialah ralat.
fn cari(id: u32) -> Result<Option<Pekerja>, RalatDb> {
    match id {
        1 => Ok(Some(Pekerja { nama: "Aina", aktif: true })),
        2 => Ok(Some(Pekerja { nama: "Badrul", aktif: false })),
        3 => Err(RalatDb::Putus("db-01:3306")),
        _ => Ok(None),
    }
}

// Tengah: beri maksud
fn pekerja_aktif(id: u32) -> Result<Pekerja, RalatKhidmat> {
    let p = cari(id)?.ok_or(RalatKhidmat::PekerjaTiada(id))?;
    if !p.aktif {
        return Err(RalatKhidmat::PekerjaTidakAktif);
    }
    Ok(p)
}

// Atas: putuskan, dan catat sekali
fn respons(id: u32) -> (u16, String) {
    match pekerja_aktif(id) {
        Ok(p) => (200, p.nama.to_string()),
        Err(RalatKhidmat::PekerjaTiada(id)) => (404, format!("pekerja {id} tiada")),
        Err(RalatKhidmat::PekerjaTidakAktif) => (403, "akaun tidak aktif".to_string()),
        Err(RalatKhidmat::Db(e)) => {
            println!("  [log] id={id}: {e}");
            (500, "ralat sistem, cuba sebentar lagi".to_string())
        }
    }
}

fn main() {
    for id in [1, 2, 9, 3] {
        println!("{:?}", respons(id));
    }
}
```

```text
(200, "Aina")
(403, "akaun tidak aktif")
(404, "pekerja 9 tiada")
  [log] id=3: db-01:3306 tidak menjawab
(500, "ralat sistem, cuba sebentar lagi")
```

Tiga perkara untuk dilihat:

- **`cari(id)?.ok_or(…)?`**: dua `?`, dua soalan. Yang pertama: dapatkah kita bertanya? Yang kedua: adakah jawapannya "tiada"?
- **Nama pelayan** muncul dalam log, dan tidak pernah dalam respons.
- **Catat sekali, di atas.** Jika setiap lapisan mencatat dan kemudian `?`, satu kegagalan menjadi tiga baris log yang kelihatan seperti tiga masalah.

⚠️ **`From` boleh menterjemah dengan salah.** Bayangkan `RalatDb` mempunyai varian `TiadaBaris`. Maka `cari(id)?` yang ringkas akan menukarnya kepada `RalatKhidmat::Db`, dan pengguna yang tersalah taip ID mendapat **500**. Compile, bersih, dan salah. Gunakan `From` untuk ralat yang maksudnya sentiasa sama; guna `map_err` atau `match` untuk yang lain.

Versi Axum, dengan `impl IntoResponse`: [Axum Guide](axum_guide.md#apperror-dengan-intoresponse).

**Dan library?** Jangan panic kerana input pemanggil, dan jangan mencetak apa-apa. Pulangkan `Result` dengan jenis yang boleh di-`match`. Panic masih wajar apabila andaian **dalaman** anda sendiri dilanggar; dokumentasikan yang lain di bawah tajuk `# Panics`.

---

# BAB 8: Audit Kod Lama 🔍

Clippy boleh mencari `unwrap` untuk anda. Dalam `Cargo.toml`:

```toml
[lints.clippy]
unwrap_used = "warn"
let_underscore_must_use = "warn"
unused_result_ok = "warn"
```

Dan dalam `clippy.toml`, di sebelahnya:

```toml
allow-unwrap-in-tests = true
```

| Kod | Lint |
|---|---|
| `x.parse().unwrap()` | `unwrap_used` |
| `let _ = fs::remove_file(…);` | `let_underscore_must_use` |
| `fs::remove_file(…).ok();` | `unused_result_ok` |
| `x.parse().unwrap_or(0)` | **tiada satu pun daripada tiga ini** |
| `?` di tengah perubahan | **tiada** |

Dua baris terakhir hanya boleh ditemui oleh manusia. Cari dengan `grep -rn "unwrap_or" src/`, dan tanya soalan yang sama setiap kali: *apa yang berlaku apabila data itu rosak?*

Jangan gantikan semua `unwrap` sekali gus. Mulakan dengan yang menyentuh input luar, dan tinggalkan yang memang wajar dengan `expect`.

---

# 🔬 Di Bawah Tabir

| Bila | Apa berlaku |
|---|---|
| **Masa compile** | `unwrap` ialah `match` biasa yang memanggil `panic!` dalam cabang `None`/`Err` |
| **Masa compile** | `unwrap` dan `expect` bertanda `#[track_caller]`: compiler menghantar lokasi **pemanggil** kepadanya. Sebab itu mesej panic menunjukkan baris anda, bukan baris dalam `std` |
| **Masa compile** | `?` menjadi `match` dan `return`, dengan `From::from` di tengahnya. Lokasinya turut dihantar, tetapi jenis ralat `std` seperti `ParseIntError` tidak **menyimpannya**, jadi tiada apa untuk dicetak |
| **Masa runtime** | `Err` dipulangkan seperti nilai biasa. `Drop` pemboleh ubah tempatan dijalankan, tetapi **perubahan pada data lain kekal** |
| **Hujung `main`** | Trait `Termination` menukar hasil `main` kepada kod keluar, dan mencetak `Err` dengan `{:?}` |

Baris kedua dan ketiga itulah Senario: `unwrap` mencetak lokasi, dan ralat yang dibawa oleh `?` tidak. (Jenis ralat anda sendiri boleh menyimpannya, dengan `#[track_caller]` pada `From` dan `std::panic::Location::caller()`.) Tetapi untuk data pengguna, nombor baris **fail** hampir selalu lebih berguna daripada nombor baris kod.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: `?` pada `Option`, dalam fungsi `Result`

```rust,compile_fail,E0277
use std::collections::HashMap;

fn harga(senarai: &HashMap<String, u32>, kod: &str) -> Result<u32, String> {
    let sen = senarai.get(kod)?;
    Ok(*sen)
}

fn main() {
    println!("{:?}", harga(&HashMap::new(), "A1"));
}
```

```text
error[E0277]: the `?` operator can only be used on `Result`s, not `Option`s, in a function that returns `Result`
4 |     let sen = senarai.get(kod)?;
  |                               ^ use `.ok_or(...)?` to provide an error compatible with `Result<u32, String>`
```

**Kenapa:** `None` tiada sebab, dan `Err` memerlukan satu. **Betulkan:** `senarai.get(kod).ok_or_else(|| format!("kod {kod:?} tiada"))?`. Inilah tempat anda memberi sebab itu.

## Ralat 2: `?` dalam `for_each`

```rust,compile_fail,E0277
use std::num::ParseIntError;

fn cetak(teks: &[&str]) -> Result<(), ParseIntError> {
    teks.iter().for_each(|t| {
        let n: i32 = t.parse()?;
        println!("{n}");
    });
    Ok(())
}

fn main() {
    println!("{:?}", cetak(&["1", "x"]));
}
```

```text
error[E0277]: the `?` operator can only be used in a closure that returns `Result` or `Option` (or another type that implements `FromResidual`)
4 |     teks.iter().for_each(|t| {
  |                          --- this function should return `Result` or `Option` to accept `?`
5 |         let n: i32 = t.parse()?;
  |                               ^ cannot use the `?` operator in a closure that returns `()`
```

**Kenapa:** `?` keluar dari closure, dan closure `for_each` memulangkan `()`. **Betulkan:** `for t in teks { … }`. Kini `?` keluar dari `cetak`.

## Ralat 3: closure yang tidak tahu jenis ralatnya

```rust,compile_fail,E0282
fn main() {
    let teks = ["1", "2"];
    let nombor = teks.iter().map(|t| {
        let n: i32 = t.parse()?;
        Ok(n * 2)
    });
    println!("{:?}", nombor.collect::<Vec<_>>());
}
```

```text
error[E0282]: type annotations needed
5 |         Ok(n * 2)
  |         ^^ cannot infer type of the type parameter `E` declared on the enum `Result`
help: consider specifying the generic arguments
5 |         Ok::<i32, E>(n * 2)
  |           ++++++++++
```

**Kenapa:** `?` boleh menukar ralat kepada apa-apa jenis yang ada `From`, jadi compiler tidak tahu yang mana anda mahu. **Betulkan:** `Ok::<i32, std::num::ParseIntError>(n * 2)`. `E` dalam cadangan itu hanya tempat kosong. Lebih baik lagi: letakkan rantai itu dalam fungsi yang memulangkan `Result<Vec<i32>, ParseIntError>`, dan jenisnya diketahui.

## Ralat 4: `Ok(())` yang tertinggal

```rust,compile_fail,E0308
use std::num::ParseIntError;

fn semak(teks: &str) -> Result<(), ParseIntError> {
    let n: i32 = teks.parse()?;
    println!("{n}");
}

fn main() {
    println!("{:?}", semak("5"));
}
```

```text
error[E0308]: mismatched types
3 | fn semak(teks: &str) -> Result<(), ParseIntError> {
  |    -----                ^^^^^^^^^^^^^^^^^^^^^^^^^ expected `Result<(), ParseIntError>`, found `()`
  |    implicitly returns `()` as its body has no tail or `return` expression
```

**Kenapa:** apabila anda menukar fungsi supaya boleh menggunakan `?`, laluan yang berjaya juga mesti memulangkan `Result`. **Betulkan:** `Ok(())` pada baris terakhir.

## Ralat 5: `expect` dengan `format!`

```rust,compile_fail,E0308
fn main() {
    let laluan = "tetapan.txt";
    let teks = std::fs::read_to_string(laluan).expect(format!("{laluan} mesti ada"));
    println!("{teks}");
}
```

```text
error[E0308]: mismatched types
3 |     let teks = std::fs::read_to_string(laluan).expect(format!("{laluan} mesti ada"));
  |                                                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ expected `&str`, found `String`
```

**Kenapa:** `expect` menerima `&str`. `&format!(…)` compile, tetapi membina teks itu walaupun semuanya berjaya (clippy: `expect_fun_call`). **Betulkan:** `.unwrap_or_else(|e| panic!("{laluan} mesti ada: {e}"))`. Dan jika mesejnya memerlukan nilai semasa runtime, tanya semula: betulkah ini bug, atau patutkah ia `Err`?

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`Err(e) => eprintln!("{e}")` dalam `match` yang memberi nilai? | `E0308`: cabang itu memberi `()`. Tambah `return`, `continue`, atau nilai lalai. |
| …saya menukar semua `unwrap()` kepada `expect("")`? | Lint `unwrap_used` diam. Tiada apa yang bertambah baik. |
| …`main` memulangkan `Result<(), String>`? | Mesejnya dicetak dengan tanda petik: `Error: "baris 3 …"`, kerana `Debug`. |
| …saya guna `catch_unwind` supaya panic menjadi `Err`? | Ia wujud untuk sempadan, bukan untuk ralat biasa: [Error Handling](error_handling.md). |
| …thread anda panic dan anda tidak memanggil `join`? | Program terus berjalan tanpa kerja itu. Mesejnya hanya ada di stderr. |
| …`?` dalam ujian? | Boleh: `fn uji() -> Result<(), String>`. `Err` menggagalkan ujian, tetapi tanpa nombor baris. `unwrap` lebih membantu di situ. |

---

# 🏗️ Makmal: Import Bayaran

Setiap malam pukul dua, cron menjalankan program ini. Ia membaca fail pindahan (`dari;ke;sen`) dan mengubah baki akaun. Pagi ini, hanya satu pindahan yang masuk.

Lima fungsi, lima keputusan ralat, dan kelima-limanya salah. Komen setiap fungsi ialah spesifikasinya.

## Kod Permulaan

`cargo new bayaran`, kemudian ganti `src/main.rs`:

```rust
use std::collections::BTreeMap;
use std::fmt;
use std::process::ExitCode;

#[derive(Debug, PartialEq)]
enum Ralat {
    Format(String),
    AkaunTiada(u32),
    BakiKurang(u32),
    JumlahDitolak(i64), // sifar, negatif, atau melebihi had
    Putus, // sambungan ke buku akaun hilang: baris seterusnya pun akan gagal
}

impl fmt::Display for Ralat {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Ralat::Format(sebab) => write!(f, "{sebab}"),
            Ralat::AkaunTiada(id) => write!(f, "akaun {id} tiada"),
            Ralat::BakiKurang(id) => write!(f, "baki akaun {id} tidak cukup"),
            Ralat::JumlahDitolak(sen) => write!(f, "{sen} sen di luar had"),
            Ralat::Putus => write!(f, "sambungan ke buku akaun putus"),
        }
    }
}

struct Pindahan {
    dari: u32,
    ke: u32,
    sen: i64,
}

struct Buku {
    baki: BTreeMap<u32, i64>,
    had: i64,
    putus_selepas: usize, // pura-pura: berapa pindahan sebelum sambungan putus
}

#[derive(Debug, Default)]
struct Laporan {
    berjaya: usize,
    tolak: Vec<(usize, Ralat)>,       // (nombor baris, sebab): baris ini sahaja yang gagal
    terhenti: Option<(usize, Ralat)>, // selebihnya tidak dibaca
}

/// Had satu pindahan, dalam sen. Tiada tetapan → 100000. Tetapan rosak → Err.
fn had(tetapan: Option<&str>) -> Result<i64, String> {
    let sen = tetapan.and_then(|t| t.parse().ok()).unwrap_or(100_000);
    Ok(sen)
}

/// Satu lajur menjadi nombor. Ralatnya menyebut nama lajur dan teks asal.
fn nombor(lajur: &str, teks: &str) -> Result<i64, Ralat> {
    if teks.is_empty() {
        return Err(Ralat::Format(format!("{lajur}: kosong")));
    }
    Ok(teks.parse().unwrap())
}

/// dari;ke;sen
fn baca(baris: &str) -> Result<Pindahan, Ralat> {
    let lajur: Vec<&str> = baris.split(';').collect();
    let [dari, ke, sen] = lajur[..] else {
        return Err(Ralat::Format(format!("{} lajur, sepatutnya 3", lajur.len())));
    };
    let akaun = |nama, teks| {
        u32::try_from(nombor(nama, teks)?)
            .map_err(|_| Ralat::Format(format!("{nama}: {teks:?} bukan nombor akaun")))
    };
    Ok(Pindahan { dari: akaun("dari", dari)?, ke: akaun("ke", ke)?, sen: nombor("sen", sen)? })
}

impl Buku {
    /// Semua, atau tiada langsung: jika Err, tiada baki yang berubah.
    fn pindah(&mut self, p: &Pindahan) -> Result<(), Ralat> {
        if self.putus_selepas == 0 {
            return Err(Ralat::Putus);
        }
        if !(1..=self.had).contains(&p.sen) {
            return Err(Ralat::JumlahDitolak(p.sen));
        }
        let dari = self.baki.get_mut(&p.dari).ok_or(Ralat::AkaunTiada(p.dari))?;
        if *dari < p.sen {
            return Err(Ralat::BakiKurang(p.dari));
        }
        *dari -= p.sen;
        let ke = self.baki.get_mut(&p.ke).ok_or(Ralat::AkaunTiada(p.ke))?;
        *ke += p.sen;
        self.putus_selepas -= 1;
        Ok(())
    }
}

/// Baris yang rosak ditolak, dan selebihnya diteruskan. Sambungan putus menghentikan semuanya.
fn proses(buku: &mut Buku, fail: &str) -> Laporan {
    let mut laporan = Laporan::default();
    for (i, baris) in fail.lines().enumerate() {
        match baca(baris).and_then(|p| buku.pindah(&p)) {
            Ok(()) => laporan.berjaya += 1,
            Err(e) => {
                laporan.terhenti = Some((i + 1, e));
                break;
            }
        }
    }
    laporan
}

/// 0: semua berjaya. 1: ada baris ditolak. 2: terhenti di tengah.
fn kod_keluar(laporan: &Laporan) -> u8 {
    if laporan.terhenti.is_some() { 2 } else { 0 }
}

fn main() -> ExitCode {
    let had = match had(Some("80000")) {
        Ok(sen) => sen,
        Err(sebab) => {
            eprintln!("tetapan: {sebab}");
            return ExitCode::from(2);
        }
    };
    let baki = BTreeMap::from([(1, 50_000), (2, 20_000), (3, 0)]);
    let mut buku = Buku { baki, had, putus_selepas: 1000 };
    let fail = "1;2;5000\n2;3;1,50\n1;9;2500\n3;1;700\n2;3;12000\n1;2;90000";

    let laporan = proses(&mut buku, fail);
    println!("berjaya: {}", laporan.berjaya);
    for (no, sebab) in &laporan.tolak {
        println!("ditolak, baris {no}: {sebab}");
    }
    if let Some((no, sebab)) = &laporan.terhenti {
        println!("TERHENTI pada baris {no}: {sebab}");
    }
    println!("jumlah semua baki: {} sen", buku.baki.values().sum::<i64>());
    let kod = kod_keluar(&laporan);
    println!("kod keluar: {kod}");
    ExitCode::from(kod)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn buku(putus_selepas: usize) -> Buku {
        Buku { baki: BTreeMap::from([(1, 1000), (2, 0)]), had: 5000, putus_selepas }
    }

    #[test]
    fn pindahan_biasa() {
        let mut b = buku(10);
        let l = proses(&mut b, "1;2;300\n2;1;100");
        assert_eq!((l.berjaya, l.tolak.len()), (2, 0));
        assert_eq!(b.baki, BTreeMap::from([(1, 800), (2, 200)]));
        assert_eq!(kod_keluar(&l), 0);
    }

    #[test]
    fn had_dan_lajur() {
        assert_eq!(had(None), Ok(100_000));
        assert_eq!(had(Some("500")), Ok(500));
        assert!(baca("1;2").is_err());
        assert!(baca("1;;5").is_err());
        for sen in [6000, 0, -300] {
            let p = Pindahan { dari: 1, ke: 2, sen };
            assert_eq!(buku(10).pindah(&p), Err(Ralat::JumlahDitolak(sen)));
        }
    }

    #[test]
    fn putus_menghentikan_semuanya() {
        let l = proses(&mut buku(1), "1;2;300\n1;2;300\n1;2;300");
        assert_eq!((l.berjaya, l.tolak.len()), (1, 0));
        assert_eq!(l.terhenti, Some((2, Ralat::Putus)));
        assert_eq!(kod_keluar(&l), 2);
    }

    #[test]
    fn tetapan_rosak_tidak_disenyapkan() {
        let sebab = had(Some("80,000")).unwrap_err();
        assert!(sebab.contains("80,000"), "{sebab}");
    }

    #[test]
    fn ralat_menyebut_lajur_dan_nilai() {
        let sebab = nombor("sen", "1,50").unwrap_err().to_string();
        assert!(sebab.contains("sen") && sebab.contains("1,50"), "{sebab}");
    }

    #[test]
    fn gagal_tidak_mengubah_apa_apa() {
        let mut b = buku(10);
        let p = Pindahan { dari: 1, ke: 9, sen: 300 };
        assert_eq!(b.pindah(&p), Err(Ralat::AkaunTiada(9)));
        assert_eq!(b.baki, BTreeMap::from([(1, 1000), (2, 0)]));
    }

    #[test]
    fn satu_baris_rosak_tidak_menghentikan_yang_lain() {
        let l = proses(&mut buku(10), "1;2;300\n7;2;300\n1;2;300");
        assert_eq!(l.berjaya, 2);
        assert_eq!(l.tolak, [(2, Ralat::AkaunTiada(7))]);
        assert_eq!(l.terhenti, None);
    }

    #[test]
    fn kod_keluar_memberitahu_cron() {
        let tolak = vec![(2, Ralat::AkaunTiada(7))];
        let mut l = Laporan { berjaya: 5, tolak, terhenti: None };
        assert_eq!(kod_keluar(&l), 1);
        l.terhenti = Some((8, Ralat::Putus));
        assert_eq!(kod_keluar(&l), 2);
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run`:

```text
thread 'main' (…) panicked at src\main.rs:56:21:
called `Result::unwrap()` on an `Err` value: ParseIntError { kind: InvalidDigit }
```

Tiada laporan, tiada jumlah, dan tiada nombor baris fail. Hanya nombor baris **kod**.

## Tugasan

Jenis parameter dan hasil tidak berubah.

1. **`nombor`**: pulangkan ralat yang menyebut lajur dan teks asal. Kemudian `cargo run` semula:

   ```text
   berjaya: 1
   TERHENTI pada baris 2: sen: "1,50": invalid digit found in string
   jumlah semua baki: 70000 sen
   kod keluar: 2
   ```

   Mesejnya baik. Tetapi empat baris masih tidak dibaca. Kenal semula?

2. **`proses`**: baris yang rosak ditolak, dan yang lain diteruskan. `Ralat::Putus` tetap menghentikan semuanya. Jalankan sekali lagi:

   ```text
   berjaya: 2
   ditolak, baris 2: sen: "1,50": invalid digit found in string
   ditolak, baris 3: akaun 9 tiada
   ditolak, baris 4: baki akaun 3 tidak cukup
   ditolak, baris 6: 90000 sen di luar had
   jumlah semua baki: 67500 sen
   kod keluar: 0
   ```

   Lihat baris jumlah. Baki asal ialah 70000. **2500 sen telah hilang**, dan tiada satu ralat pun yang menyebutnya.

3. **`pindah`**: jika `Err`, tiada baki yang berubah.
4. **`kod_keluar`**: empat baris ditolak, dan cron diberitahu "0, semuanya baik".
5. **`had`**: tetapan `"80,000"` diterima sebagai 100000, senyap. `cargo run` tidak menunjukkannya, kerana tetapan dalam `main` memang betul. Hanya ujian yang nampak.

**Output yang dijangka:**

```text
berjaya: 2
ditolak, baris 2: sen: "1,50": invalid digit found in string
ditolak, baris 3: akaun 9 tiada
ditolak, baris 4: baki akaun 3 tidak cukup
ditolak, baris 6: 90000 sen di luar had
jumlah semua baki: 70000 sen
kod keluar: 1
```

Cargo menambah `error: process didn't exit successfully: … (exit code: 1)`. Itu **betul**: ada baris yang ditolak, dan anda baru sahaja mengajar program ini untuk mengakuinya.

<details>
<summary>💡 Petunjuk 1 — nombor</summary>

`map_err` menukar `ParseIntError` kepada `Ralat::Format(format!(…))`. `{teks:?}` memberi tanda petik.
</details>

<details>
<summary>💡 Petunjuk 2 — proses</summary>

Dua cabang `Err`. Yang khusus (`Err(Ralat::Putus)`) **sebelum** yang umum (`Err(e)`).
</details>

<details>
<summary>💡 Petunjuk 3 — pindah</summary>

Semak semua, kemudian ubah semua: [Bab 4](#bab-4-bila--salah-). Baca baki `dari` sebagai salinan (`i64` ialah `Copy`), supaya peminjamannya tamat sebelum anda meminjam `ke`.
</details>

<details>
<summary>💡 Petunjuk 4 — kod_keluar</summary>

Tiga hasil. Yang mana disemak dahulu, jika kedua-duanya berlaku?
</details>

<details>
<summary>💡 Petunjuk 5 — had</summary>

"Tiada" dan "rosak" ialah dua perkara. `match tetapan`, dengan `None` dan `Some(t)`.
</details>

<details>
<summary>✅ Penyelesaian</summary>

`pindah` berada dalam `impl Buku`. Yang lain tidak berubah.

```rust,ignore
/// Had satu pindahan, dalam sen. Tiada tetapan → 100000. Tetapan rosak → Err.
fn had(tetapan: Option<&str>) -> Result<i64, String> {
    match tetapan {
        None => Ok(100_000),
        Some(t) => t.parse().map_err(|e| format!("had {t:?}: {e}")),
    }
}

/// Satu lajur menjadi nombor. Ralatnya menyebut nama lajur dan teks asal.
fn nombor(lajur: &str, teks: &str) -> Result<i64, Ralat> {
    if teks.is_empty() {
        return Err(Ralat::Format(format!("{lajur}: kosong")));
    }
    teks.parse().map_err(|e| Ralat::Format(format!("{lajur}: {teks:?}: {e}")))
}

impl Buku {
    /// Semua, atau tiada langsung: jika Err, tiada baki yang berubah.
    fn pindah(&mut self, p: &Pindahan) -> Result<(), Ralat> {
        if self.putus_selepas == 0 {
            return Err(Ralat::Putus);
        }
        if !(1..=self.had).contains(&p.sen) {
            return Err(Ralat::JumlahDitolak(p.sen));
        }
        // Semak dahulu: selagi ada `?`, belum ada yang berubah
        let baki = *self.baki.get(&p.dari).ok_or(Ralat::AkaunTiada(p.dari))?;
        if baki < p.sen {
            return Err(Ralat::BakiKurang(p.dari));
        }
        let ke = self.baki.get_mut(&p.ke).ok_or(Ralat::AkaunTiada(p.ke))?;
        // Ubah: tiada lagi yang boleh gagal
        *ke += p.sen;
        *self.baki.get_mut(&p.dari).expect("akaun dari disemak di atas") -= p.sen;
        self.putus_selepas -= 1;
        Ok(())
    }
}

/// Baris yang rosak ditolak, dan selebihnya diteruskan. Sambungan putus menghentikan semuanya.
fn proses(buku: &mut Buku, fail: &str) -> Laporan {
    let mut laporan = Laporan::default();
    for (i, baris) in fail.lines().enumerate() {
        match baca(baris).and_then(|p| buku.pindah(&p)) {
            Ok(()) => laporan.berjaya += 1,
            Err(Ralat::Putus) => {
                laporan.terhenti = Some((i + 1, Ralat::Putus));
                break;
            }
            Err(e) => laporan.tolak.push((i + 1, e)),
        }
    }
    laporan
}

/// 0: semua berjaya. 1: ada baris ditolak. 2: terhenti di tengah.
fn kod_keluar(laporan: &Laporan) -> u8 {
    if laporan.terhenti.is_some() {
        2
    } else if laporan.tolak.is_empty() {
        0
    } else {
        1
    }
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **Satu `unwrap` dibuang, dan satu `expect` ditambah.** `expect("akaun dari disemak di atas")` ialah dakwaan yang benar: baris pertama dalam `pindah` itu membuktikannya. `unwrap` pada teks daripada fail tidak pernah benar.
- **`baca` tidak berubah langsung.** Ia penuh dengan `?`, dan semuanya betul: ia tidak tahu sama ada satu baris yang rosak penting. `proses` tahu.
- **`Laporan` membawa ketiga-tiga jawapan.** Jika `proses` memulangkan `Err(Putus)`, anda akan kehilangan maklumat tentang pindahan yang **sudah** berjaya.
- ⚠️ **Jangan jalankan semula fail yang sama selepas kod 1 atau 2.** Dua pindahan sudah masuk, dan akan dibayar dua kali. Program sebenar memerlukan nombor rujukan yang unik bagi setiap pindahan, dan pangkalan data dengan transaksi.
- **Cabang `Err(e)` ialah andaian.** Ralat baharu yang ditambah kemudian akan dianggap "satu baris sahaja", walaupun ia sepatutnya menghentikan semuanya. Lihat Cabaran 1.
</details>

## 🏆 Cabaran

1. Buang cabang umum `Err(e)` dalam `proses`: senaraikan setiap varian, atau tulis `fn hentikan(&self) -> bool` pada `Ralat` dengan `match` tanpa `_`. Kemudian tambah varian `CakeraPenuh`. Siapa yang mengingatkan anda sekarang?
2. Tambah lajur rujukan: `ref;dari;ke;sen`. Rujukan yang sudah diproses dilangkau, supaya fail yang sama selamat dijalankan dua kali.
3. Berhenti jika lebih daripada separuh baris ditolak: mungkin fail yang salah. Selepas berapa baris anda mula mengira?
4. Pisahkan `tolak` ke stderr dan ringkasan ke stdout. Apa yang berubah untuk `bayaran > laporan.txt`?
5. Ambil satu projek Rust anda. Hidupkan `unwrap_used`. Bagi setiap amaran, tulis satu perkataan: bug, dunia, item, atau permulaan.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
impl Ralat {
    /// Adakah baris seterusnya pun akan gagal?
    fn hentikan(&self) -> bool {
        match self {
            Ralat::Putus | Ralat::CakeraPenuh => true,
            Ralat::Format(_)
            | Ralat::AkaunTiada(_)
            | Ralat::BakiKurang(_)
            | Ralat::JumlahDitolak(_) => false,
        }
    }
}
```

Dalam `proses`:

```rust,ignore
            Err(e) if e.hentikan() => {
                laporan.terhenti = Some((i + 1, e));
                break;
            }
            Err(e) => laporan.tolak.push((i + 1, e)),
```

Sekarang compiler memberi E0004 pada **dua** tempat apabila `CakeraPenuh` ditambah: `Display`, dan `hentikan`. `Display` memang sudah mengingatkan anda sebelum ini, tetapi ia hanya bertanya "apa mesejnya?". Yang baru ialah soalan "patutkah kita berhenti?". Dahulu soalan itu dijawab senyap: "tidak".

`Err(e)` masih ada di hujung `proses`, tetapi ia tidak lagi membuat keputusan.

</details>

<details><summary>Jawapan 2</summary>

`ref` ialah keyword, jadi medan itu `rujukan`. Tambah:

- `rujukan: String` pada `Pindahan`, dan lajur pertama dalam `baca` (4 lajur; kosong → `Ralat::Format`),
- `diproses: BTreeSet<String>` pada `Buku`,
- `dilangkau: usize` pada `Laporan`.

```rust,ignore
    /// Ok(false): rujukan ini sudah diproses, tiada apa-apa berubah.
    fn pindah(&mut self, p: &Pindahan) -> Result<bool, Ralat> {
        if self.putus_selepas == 0 {
            return Err(Ralat::Putus);
        }
        if self.diproses.contains(&p.rujukan) {
            return Ok(false);
        }
        // … semakan dan perubahan baki: sama seperti penyelesaian …
        self.putus_selepas -= 1;
        self.diproses.insert(p.rujukan.clone());
        Ok(true)
    }
```

Dalam `proses`, `Ok(())` menjadi dua lengan:

```rust,ignore
            Ok(true) => laporan.berjaya += 1,
            Ok(false) => laporan.dilangkau += 1,
```

```rust,ignore
    #[test]
    fn fail_yang_sama_dua_kali() {
        let mut b = buku(10);
        let fail = "A1;1;2;300\nA2;1;2;9000\nA3;1;2;100";
        assert_eq!(proses(&mut b, fail).berjaya, 2);
        let l = proses(&mut b, fail);
        assert_eq!((l.berjaya, l.dilangkau, l.tolak.len()), (0, 2, 1));
        assert_eq!(b.baki, BTreeMap::from([(1, 600), (2, 400)]));
    }
```

- Rujukan disimpan **selepas** pindahan berjaya. `A2` yang ditolak boleh dicuba lagi esok, selepas masalahnya dibetulkan.
- `fail` dalam `main` dan ujian lama perlu lajur rujukan, dan setiap `Pindahan { … }`, `Buku { … }` dan `Laporan { … }` perlu medan baru.
- Cetak `laporan.dilangkau` dalam `main`. Jika tidak, fail yang dijalankan dua kali kelihatan seperti fail yang kosong.
- `BTreeSet` itu hilang apabila program tamat. Dalam sistem sebenar, rujukan ialah lajur `UNIQUE` dalam jadual pindahan, dan ditulis dalam **transaksi yang sama** dengan baki. Jika tidak, program yang mati di antara keduanya akan membayar dua kali.

</details>

<details><summary>Jawapan 3</summary>

Mula mengira selepas 20 baris. Tambah varian `FailMencurigakan` pada `Ralat` (compiler akan meminta mesejnya dalam `Display`), dan:

```rust,ignore
const SAMPEL: usize = 20;
```

Ganti lengan `Err(e)` yang terakhir dalam `proses`:

```rust,ignore
            Err(e) => {
                laporan.tolak.push((i + 1, e));
                if i + 1 >= SAMPEL && laporan.tolak.len() * 2 > i + 1 {
                    laporan.terhenti = Some((i + 1, Ralat::FailMencurigakan));
                    break;
                }
            }
```

Tanpa had minimum, fail dalam makmal ini berhenti pada baris 3: dua daripada tiga sudah ditolak. Beberapa baris pertama terlalu sedikit untuk membuat kesimpulan. Nombor 20 itu pilihan, bukan kiraan. Yang penting, fail yang salah dihentikan pada baris 20, bukan pada baris 50,000.

Akibatnya, fail yang lebih pendek daripada 20 baris tidak pernah dihentikan. Dan pindahan yang sudah masuk sebelum berhenti **kekal**. Jika itu tidak boleh diterima, panggil `baca` pada semua baris dahulu, dan mula memindahkan wang hanya jika kebanyakannya sah. Fail yang salah hampir selalu gagal di situ, sebelum satu sen pun bergerak.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
    for (no, sebab) in &laporan.tolak {
        eprintln!("ditolak, baris {no}: {sebab}");
    }
    if let Some((no, sebab)) = &laporan.terhenti {
        eprintln!("TERHENTI pada baris {no}: {sebab}");
    }
```

`>` hanya mengalihkan stdout. Selepas `bayaran > laporan.txt`, fail itu mengandungi:

```text
berjaya: 2
jumlah semua baki: 70000 sen
kod keluar: 1
```

dan empat baris `ditolak, …` masih muncul di skrin. Dengan `println!`, kesemuanya masuk ke dalam fail, dan orang yang menjalankannya tidak nampak apa-apa.

Untuk memisahkan kedua-duanya: `bayaran > laporan.txt 2> tolak.txt`. Jika kedua-duanya menuju ke fail yang sama (`> semua.txt 2>&1`), setiap baris yang ditolak tetap ada nombor barisnya, jadi ia boleh difahami tanpa bergantung pada susunan.

</details>

<details><summary>Jawapan 5</summary>

Tetapannya ada dalam [Bab 8](#bab-8-audit-kod-lama-). Untuk setiap amaran, tanya "siapa boleh berbuat sesuatu?", seperti dalam [Bab 1](#bab-1-siapa-yang-memutuskan-).

| Kod | Perkataan | Tindakan |
|---|---|---|
| `v.iter().max().unwrap()`, selepas `if v.is_empty() { return … }` | bug | `expect("v tidak kosong: disemak di atas")` |
| `fs::read_to_string(laluan).unwrap()` dalam satu fungsi | dunia | `?`, dengan nama fail dalam ralatnya |
| `baris.parse::<i64>().unwrap()` dalam gelung | item | `match`: catat nombor baris, teruskan |
| `env::var("DATABASE_URL").unwrap()` dalam `main` | permulaan | mesej yang menyebut nama tetapan itu, kemudian keluar |

Cara menilai hasil anda:

- Untuk setiap "bug", anda mesti dapat menulis teks `expect` yang **membuktikan** ia mustahil. Jika ayat itu bermula dengan "sepatutnya", ia sebenarnya "dunia".
- Jika hampir semuanya "bug", semak semula: data daripada pengguna, fail dan rangkaian tidak pernah "bug".
- Mulakan pembetulan dengan "item". Satu `unwrap` di situ membuang semua baris selepasnya.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Fungsi `parse_tarikh(teks)` dalam library anda menerima teks daripada pemanggil. Teks itu salah. Apa yang patut berlaku?

- A) `panic!`  B) `eprintln!`, kemudian pulangkan tarikh hari ini  C) `Err` yang menyebut teks itu  D) `None`

<details><summary>Jawapan</summary>

**C.** Library tidak tahu sama ada ini input pengguna, fail, atau bug pemanggil. D boleh diterima untuk fungsi kecil, tetapi ia membuang sebabnya. B menyembunyikan ralat dan mencetak dalam program orang lain.
</details>

**2. Ramal output.**

```rust
fn kira(teks: &str) -> Result<i32, String> {
    let mut jumlah = 0;
    for t in teks.split(',') {
        println!("{t}");
        jumlah += t.parse::<i32>().map_err(|_| format!("{t:?}?"))?;
    }
    Ok(jumlah)
}

fn main() {
    println!("{:?}", kira("1,x,3"));
}
```

<details><summary>Jawapan</summary>

`1`, `x`, kemudian `Err("\"x\"?")`. `3` tidak pernah dicetak: `?` keluar dari fungsi, bukan dari pusingan.
</details>

**3. Cari bug.** Fungsi ini lulus semakan kod: `kemas_stok(&mut stok, &item)?; hantar_emel(&item)?; Ok(())`. Pengguna melihat "gagal", mencuba sekali lagi, dan stok berkurang dua kali.

<details><summary>Jawapan</summary>

E-mel gagal **selepas** stok berubah, dan `?` tidak membatalkan apa-apa. E-mel bukan sebab untuk menggagalkan tempahan: tangani ralatnya di situ (catat, cuba kemudian), dan pulangkan `Ok`. Semua yang patut menggagalkan mesti berlaku sebelum stok diubah.
</details>

**4. Betulkan.** `let had: u32 = env::var("HAD").ok().and_then(|t| t.parse().ok()).unwrap_or(100);`

<details><summary>Jawapan</summary>

`HAD=1O0` (huruf O) menjadi 100 secara senyap. Bezakan tiada daripada rosak:

`match env::var("HAD") { Err(VarError::NotPresent) => 100, Err(e) => return Err(…), Ok(t) => t.parse().map_err(…)? }`
</details>

**5. Terangkan.** Kenapa `unwrap()` dalam ujian tidak apa-apa, tetapi `unwrap_or_default()` dalam ujian mencurigakan?

<details><summary>Jawapan</summary>

`unwrap` menggagalkan ujian dengan jelas, pada baris yang tepat. `unwrap_or_default` menukar kegagalan kepada `0` atau `""`, dan ujian mungkin lulus atas sebab yang salah.
</details>

**6. Senario.** Log anda menunjukkan setiap ralat pangkalan data tiga kali, dengan ayat yang sedikit berbeza. Pasukan anda menyangka ada tiga masalah. Apa puncanya?

<details><summary>Jawapan</summary>

Setiap lapisan melakukan `log` **dan** `?`. Pilih satu: lapisan bawah dan tengah menambah konteks dan memulangkannya; lapisan atas mencatat sekali.
</details>

---

# 📌 Intipati

- `?` memindahkan keputusan. Ia tidak membuatnya. Seseorang di atas mesti `match`.
- `unwrap`/`expect` ialah dakwaan "ini tidak mungkin gagal". Benar untuk ujian, pemalar, dan yang baru disemak; tidak pernah untuk input luar.
- `?` membawa sebab tanpa tempat. Tambah konteks di aras terakhir yang mengetahuinya.
- Dalam gelung, tanya: ralat **item**, atau ralat **persekitaran**?
- `?` tidak membatalkan apa-apa. Semak semua, kemudian ubah semua.
- Ralat yang senyap lebih buruk daripada panic. Dan kod keluar 0 bermaksud "berjaya".

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Error Handling](error_handling.md) | **Seterusnya:** jenis ralat sendiri, `thiserror`, `anyhow` |
| [Option & Result](option_result.md) | Mekanik `?`, dan semua method |
| [Null vs Rust](null_vs_rust.md) | `unwrap_or(0)` dan maksud "tiada" |
| [Axum Guide](axum_guide.md) | `AppError` dan `IntoResponse` |
| [Debugging](debugging_guide.md) | `RUST_BACKTRACE`, membaca mesej panic |

---

# 📋 Rujukan Pantas: Apabila Sesuatu Gagal

| Keadaan | Tulis |
|---|---|
| mustahil, dan saya boleh buktikan | `.expect("kenapa saya yakin")` |
| pemanggil patut memutuskan | `.map_err(\|e\| format!("{apa}: {e}"))?` |
| `Option` → ralat | `.ok_or_else(\|\| format!("{kod} tiada"))?` |
| satu item daripada banyak | `match f(x) { Ok(..) => .., Err(e) => tolak.push(e) }` |
| semua mesti berjaya | `iter.map(f).collect::<Result<Vec<_>, _>>()?` |
| lalai hanya jika fail tiada | `Err(e) if e.kind() == ErrorKind::NotFound => lalai` |
| sengaja diabaikan | `let _ = f(); // sebabnya` |
| hujung program | `fn main() -> ExitCode`, `eprintln!`, kod bukan 0 |
| sebelum mengubah data | semua `?` di atas perubahan yang pertama |

---

*Chong menerima slipnya pada pukul sepuluh pagi, selepas seseorang membaca "baris 3" dan membetulkan satu nilai. Empat orang yang lain tidak pernah tahu ada masalah.* 🦀
