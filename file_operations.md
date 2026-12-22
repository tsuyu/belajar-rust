# 📁 File Operations: Fail Bukan Milik Anda Seorang

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Error Handling](error_handling.md)
>
> 🎯 **Anda akan boleh:**
> - bina laluan dengan `Path` dan `PathBuf`, dan kenal tiga perangkapnya
> - baca fail kecil dan besar, dengan ralat yang menyebut nama fail
> - pilih `write`, `append` atau `create_new` dengan sebab
> - ganti fail tanpa sesiapa nampak kandungan separuh
> - urus direktori dengan `read_dir` dan `walkdir`
> - elak semak-kemudian-guna, dan nama fail yang jahat
> - baca dan betulkan 5 ralat fail dan laluan
> - tahu apa yang berbeza antara Windows dan Linux
>
> ➡️ **Seterusnya:** [Serde (JSON/TOML)](serde.md) · 🔗 **Berkaitan:** [Drop & Lifecycle](drop_lifecycle.md), [CSV Manipulation](csv_manipulation.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi laluan (`Path`), membaca dan menulis fail, tulisan atom, direktori, dan nama fail yang datang daripada pengguna.
> `flush` semasa drop, guard dan fail kunci → [Drop & Lifecycle](drop_lifecycle.md#bab-5-file-handle--bila-ia-ditutup-). JSON dan TOML → [Serde](serde.md). CSV → [CSV](csv_manipulation.md). Folder sementara dalam ujian → [Unit Testing](unit_testing.md#pembersihan-yang-tetap-berjalan).
>
> Output daripada rustc 1.100.1, edition 2024. Setiap program dijalankan pada Windows 11 dan pada Ubuntu dalam WSL; di mana hasilnya berbeza, bab ini menyatakannya. Masa diukur pada satu PC. Pada Windows, larian yang sama kadang-kadang dua kali lebih lambat, jadi bab ini memberi julat. **Nombor anda akan berbeza.** Ralat ialah petikan.
>
> ⚠️ Contoh di sini menulis dan memadam fail dalam direktori kerja. Jalankannya dalam `cargo new` yang kosong.

---

## 🎬 Senario: Laman Rosak, Tetapi Hanya Semasa Admin Menekan Simpan

Laman anda membaca `tetapan.txt` pada setiap permintaan. Admin menukar satu tetapan dan menekan Simpan. Pada saat yang sama, beberapa pelawat mendapat ralat. Admin muat semula laman itu, dan semuanya baik.

Inilah yang berlaku, diperlahankan:

```rust
use std::fs::{self, File};
use std::io::{self, Write};

fn main() -> io::Result<()> {
    fs::write("tetapan.txt", "mod=biasa\n")?;

    // Admin menekan Simpan
    let mut fail = File::create("tetapan.txt")?;
    println!("pelawat nampak: {:?}", fs::read_to_string("tetapan.txt")?); // tepat di sini
    fail.write_all(b"mod=senggara\n")?;
    println!("selepas itu:    {:?}", fs::read_to_string("tetapan.txt")?);

    fs::remove_file("tetapan.txt")
}
```

```text
pelawat nampak: ""
selepas itu:    "mod=senggara\n"
```

`File::create` **mengosongkan** fail lama dahulu. Kandungan baharu datang kemudian. Di antaranya, fail itu wujud, boleh dibaca, dan kosong.

`fs::write` melakukan perkara yang sama dalam satu baris. Kami membiarkan satu thread menulis fail 160 KB berulang kali, dan satu thread lain membacanya 2000 kali. Pada Windows, antara satu perempat dan dua pertiga bacaan mendapat fail kosong. Pada Ubuntu, hampir semuanya kosong atau separuh siap.

Tiada satu pun baris yang salah. Yang salah ialah satu andaian: *"tiada siapa menyentuh fail ini kecuali saya."*

> 🐘 **Dari PHP:** `file_put_contents` juga mengosongkan fail dahulu.

Pemboleh ubah milik program anda. Fail tidak. Proses lain, pengguna, pentadbir dan kegagalan elektrik semuanya boleh masuk di antara dua baris anda. Bab ini mengajar cara menulis kod yang tahan perkara itu.

## 🤔 Fikir Dulu

1. `Path::new("muat_naik").join(nama)`, dan `nama` datang daripada borang. Bolehkah hasilnya berada di luar `muat_naik`?
2. `if laluan.exists() { fs::remove_file(laluan)? }`. Bilakah ia gagal dengan "fail tidak dijumpai"?
3. Anda membuka satu fail, kemudian orang lain menggantinya. Apa yang anda baca?

<details>
<summary>💡 Jawapan</summary>

1. Ya, dengan mudah. [Bab 1](#tiga-perangkap-laluan) dan [Bab 6](#nama-fail-daripada-pengguna).
2. Apabila orang lain memadamnya di antara `exists` dan `remove_file`. [Bab 6](#bab-6-semak-kemudian-guna-).
3. Fail **lama**, sehingga anda menutupnya. [Di Bawah Tabir](#nama-dan-fail-ialah-dua-perkara).
</details>

## 🗺️ Visual: Dua Cara Menyimpan

```text
 fs::write                               tulis, kemudian tukar nama

 tetapan.txt  [ lama            ]        tetapan.txt  [ lama            ]
      │ kosongkan                             │         .tetapan.tmp [ separuh…  ]
 tetapan.txt  [                 ]  ◀─ 😱      │         .tetapan.tmp [ baharu    ]
      │ tulis                                 │ rename
 tetapan.txt  [ separuh…        ]  ◀─ 😱      ▼
      │                                  tetapan.txt  [ baharu          ]
 tetapan.txt  [ baharu          ]
                                         pembaca nampak yang lama atau yang baharu
```

## 📌 Analogi: Papan Notis Pejabat

| Papan notis | Fail |
|---|---|
| Koyakkan notis lama, kemudian mula menulis yang baharu **di papan** | `fs::write` |
| Tulis di meja, kemudian tukar kertas itu sekali gus | tulis fail sementara, kemudian `rename` |
| Orang yang sudah memegang salinan lama terus membacanya | fail yang sudah dibuka |
| "Ruang itu kosong tadi, jadi saya boleh menampal di situ" | `exists()` kemudian `create()` |
| "Tampal notis saya di bilik pengarah" | nama fail `../../rahsia` |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Di mana fail itu? (`Path`) |
| 2 | Bagaimana membacanya, dan apa yang boleh gagal? |
| 3 | Bagaimana menulisnya dengan laju? |
| 4 | Bagaimana menulisnya dengan **selamat**? |
| 5 | Bagaimana dengan seluruh folder? |
| 6 | Bagaimana jika dunia berubah, atau pengguna berniat jahat? |
| 7–8 | Kebenaran, fail sementara, async |

---

# BAB 1: Path & PathBuf — Alamat, Bukan Teks 🗺️

| | Meminjam | Memiliki |
|---|---|---|
| Teks | `&str` | `String` |
| Laluan | `&Path` | `PathBuf` |

Simpan `PathBuf` dalam struct. Terima `&Path` dalam fungsi, atau `impl AsRef<Path>` supaya pemanggil boleh memberi `"nota.txt"` terus.

```rust
use std::path::{Path, PathBuf};

fn main() {
    let folder = PathBuf::from("laporan");
    let fail = folder.join("jan.tar.gz"); // `/` atau `\`, ikut sistem

    println!("{:?}", fail.parent());
    println!("{:?}", fail.file_name());
    println!("{:?}", fail.file_stem());
    println!("{:?}", fail.extension());

    let nama = Path::new("jan.tar.gz");
    println!("{}", nama.with_extension("tmp").display()); // MENGGANTI .gz
    println!("{}", nama.with_added_extension("tmp").display()); // menambah
}
```

```text
Some("laporan")
Some("jan.tar.gz")
Some("jan.tar")
Some("gz")
jan.tar.tmp
jan.tar.gz.tmp
```

Perhatikan dua baris terakhir. `with_extension("tmp")` memberi nama yang sama kepada `data.csv` dan `data.json`. Dua kerja yang memakai "fail sementara" itu akan menulis di atas satu sama lain.

Laluan relatif bermula dari **direktori kerja**, bukan dari folder program: [Deployment](deployment.md#laluan-fail-direktori-exe-bukan-direktori-kerja).

## Tiga Perangkap Laluan

```rust
use std::path::{Path, PathBuf};

fn main() {
    let peti = Path::new("peti");

    // 1. join dengan laluan mutlak MEMBUANG asasnya
    println!("{}", peti.join("/etc/passwd").display());

    // 2. starts_with membandingkan komponen. Ia tidak memahami `..`
    println!("{}", Path::new("peti/../rahsia.txt").starts_with("peti"));

    // 3. components() membuang `.`, tetapi BUKAN `..`
    let kemas: PathBuf = Path::new("a/./b/../c").components().collect();
    println!("{}", kemas == Path::new("a/b/../c"));
}
```

```text
/etc/passwd
true
true
```

Clippy memberi amaran tentang yang pertama, tetapi hanya apabila laluan itu ditulis terus dalam kod. Yang datang daripada pengguna tidak kelihatan kepadanya.

`..` tidak boleh dikira daripada teks sahaja: jika `b` ialah symlink, `b/..` mungkin berada di tempat yang lain sama sekali. Untuk jawapan sebenar, tanya sistem fail dengan `fs::canonicalize`. Fail itu mesti wujud.

Pada Windows ada satu lagi: `Path::new("/etc/passwd").is_absolute()` ialah `false`, kerana tiada huruf pemacu. `join` tetap membuang asasnya. Jadi semakan `is_absolute()` sahaja tidak melindungi anda.

## Nama yang Bukan Teks

Pada Linux, nama fail ialah sebarang bait kecuali `/` dan sifar. Ia tidak semestinya UTF-8. Sebab itu `file_name()` memulangkan `OsStr`, bukan `str`.

Kami mencipta fail bernama `r`, bait `0xFF`, `.t` pada Ubuntu:

| Cara | Hasil | Guna untuk |
|---|---|---|
| `nama.to_str()` | `None` | apabila anda perlu tahu |
| `nama.to_string_lossy()` | `"r�.t"` | paparan dan log |
| `laluan.display()` | `r�.t` | paparan dan log |
| `fs::read("r�.t")` | `NotFound` | |

`lossy` bermaksud **ada yang hilang**. Buka fail dengan `PathBuf` yang asal. Jangan tukar kepada `String` dan kembali semula.

---

# BAB 2: Baca Fail 📖

| Keperluan | Guna | Memori |
|---|---|---|
| Fail teks yang kecil | `fs::read_to_string(p)?` | seluruh fail |
| Fail binari yang kecil | `fs::read(p)?` | seluruh fail |
| Baris demi baris, fail besar | `BufReader::new(File::open(p)?).lines()` | satu baris |
| Salin terus ke tempat lain | `io::copy(&mut baca, &mut tulis)?` | satu buffer kecil |

"Kecil" bermaksud *anda tahu saiznya*. Fail yang dimuat naik oleh pengguna tidak kecil sehingga anda menyemaknya.

Untuk fail 1.9 MB, `read_to_string` kemudian `.lines()` lebih laju daripada `BufReader::lines()` (3 hingga 5 ms lawan 19 hingga 42 ms pada Windows), kerana ia tidak membuat satu `String` bagi setiap baris. `BufReader` menang pada memori, bukan pada masa.

## Ralat Tidak Menyebut Nama Fail

```rust
use std::fs;
use std::io::{self, ErrorKind};
use std::path::Path;

fn baca(laluan: &Path) -> io::Result<String> {
    fs::read_to_string(laluan)
        .map_err(|e| io::Error::new(e.kind(), format!("{}: {e}", laluan.display())))
}

fn main() {
    let laluan = Path::new("tetapan.toml");

    let asal = fs::read_to_string(laluan).unwrap_err();
    println!("asal menyebut nama?  {}", asal.to_string().contains("tetapan"));

    let kaya = baca(laluan).unwrap_err();
    println!("baca() menyebutnya?  {}", kaya.to_string().contains("tetapan"));
    println!("jenis masih boleh dipadankan: {}", kaya.kind() == ErrorKind::NotFound);
}
```

```text
asal menyebut nama?  false
baca() menyebutnya?  true
jenis masih boleh dipadankan: true
```

`io::Error` hanya berkata `No such file or directory (os error 2)`. Pada pukul 3 pagi, soalan pertama ialah *fail yang mana?* Tambah nama itu sekali, di fungsi yang tahu. Dalam aplikasi, `anyhow` dengan `.with_context(…)` melakukan perkara yang sama: [Error Handling](error_handling.md).

Padankan `e.kind()`, bukan teksnya. Teksnya berbeza mengikut sistem, dan kadang-kadang jenisnya juga:

| Perbuatan | Windows | Linux |
|---|---|---|
| baca fail yang tiada | `NotFound` | `NotFound` |
| baca **folder** sebagai fail | `PermissionDenied` | `IsADirectory` |
| `create_new` pada fail yang ada | `AlreadyExists` | `AlreadyExists` |
| baca teks yang bukan UTF-8 | `InvalidData` | `InvalidData` |

## Baris Demi Baris

```rust
use std::fs::{self, File};
use std::io::{self, BufRead, BufReader};

fn main() -> io::Result<()> {
    fs::write("jualan.txt", "Aina 100\r\nBadrul 250\n\nChong 75")?;

    let mut jumlah = 0;
    for (i, baris) in BufReader::new(File::open("jualan.txt")?).lines().enumerate() {
        let baris = baris?; // setiap bacaan boleh gagal
        match baris.split_once(' ') {
            Some((_, n)) => jumlah += n.parse::<u32>().unwrap_or(0),
            None => println!("baris {} dilangkau: {baris:?}", i + 1),
        }
    }
    println!("jumlah: {jumlah}");
    fs::remove_file("jualan.txt")
}
```

```text
baris 3 dilangkau: ""
jumlah: 425
```

`lines()` membuang `\n` dan juga `\r\n`, jadi fail daripada Windows dan Linux sama sahaja. Baris terakhir tidak memerlukan `\n`.

> ⚠️ **Jangan tulis `.lines().filter_map(Result::ok)`.** Ia membuang ralat, dan ia boleh berpusing **selama-lamanya**. Pada Linux, kami membuka satu folder sebagai fail: `lines()` memberi `Err(IsADirectory)` berulang kali, tanpa henti. Clippy memberi amaran tentangnya. Guna `?`.

Bukan UTF-8? `lines()` memulangkan `InvalidData`. Baca bait dengan `.split(b'\n')`, dan putuskan sendiri. Fail daripada Excel atau Notepad mungkin bermula dengan BOM (`\u{feff}`), dan baris pertama anda tidak akan sepadan: `isi.trim_start_matches('\u{feff}')`.

---

# BAB 3: Tulis Fail ✍️

Satu soalan menentukan segalanya: **apa jadi kepada kandungan yang sudah ada?**

| Cara | Fail tiada | Fail sudah ada |
|---|---|---|
| `fs::write(p, isi)` | cipta | **kosongkan**, kemudian tulis |
| `File::create(p)` | cipta | **kosongkan** |
| `File::create_new(p)` | cipta | `Err(AlreadyExists)` |
| `File::open(p)` | `Err(NotFound)` | baca sahaja |
| `OpenOptions::new().append(true).create(true)` | cipta | tambah di hujung |
| `OpenOptions::new().write(true)` | `Err(NotFound)` | tulis **di atas** yang lama |

Baris terakhir ialah perangkap:

```rust
use std::fs::{self, OpenOptions};
use std::io::{self, Write};

fn main() -> io::Result<()> {
    fs::write("nota.txt", "kandungan panjang")?;
    let mut fail = OpenOptions::new().write(true).open("nota.txt")?;
    fail.write_all(b"XY")?;
    println!("write:  {}", fs::read_to_string("nota.txt")?);

    let mut log = OpenOptions::new().append(true).create(true).open("nota.txt")?;
    log.write_all(b" +1")?;
    println!("append: {}", fs::read_to_string("nota.txt")?);

    let bercanggah = OpenOptions::new().append(true).truncate(true).open("nota.txt");
    println!("{:?}", bercanggah.map_err(|e| e.kind()).err());
    fs::remove_file("nota.txt")
}
```

```text
write:  XYndungan panjang
append: XYndungan panjang +1
Some(InvalidInput)
```

`append` bersama `truncate` tidak masuk akal, jadi `open` memulangkan `InvalidInput`. Clippy menolaknya lebih awal lagi.

Untuk log, sentiasa `append`. Setiap tulisan pergi ke hujung fail, walaupun proses lain juga sedang menambah atau anda sudah memanggil `seek`.

Tetapi "setiap tulisan" bukan "setiap baris". Lapan thread, setiap satu dengan `File` sendiri, menambah 1000 baris ke log yang sama:

| Cara | Baris rosak daripada 8000 |
|---|---|
| `writeln!(log, "orang {t} baris {i} siap")` | **kira-kira 6300 hingga 8000** |
| `writeln!` melalui `BufWriter` | 4 hingga 14 |
| `log.write_all(format!("…\n").as_bytes())` | 0 |

`writeln!` menghantar satu baris dalam beberapa kepingan (lihat bahagian seterusnya), dan kepingan orang lain masuk di antaranya. Bina **seluruh baris** dahulu, kemudian hantar dengan satu `write_all`. Untuk log aplikasi, crate `tracing` lebih sesuai.

## BufReader & BufWriter: Kurangkan Perjalanan

`File` tidak mempunyai buffer. Setiap `write` ialah satu perjalanan ke sistem operasi. Mari kita kira:

```rust
use std::io::{self, BufWriter, Write};

#[derive(Default)]
struct Pengira {
    panggilan: usize,
    bait: usize,
}

impl Write for Pengira {
    fn write(&mut self, data: &[u8]) -> io::Result<usize> {
        self.panggilan += 1;
        self.bait += data.len();
        Ok(data.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

fn main() -> io::Result<()> {
    let mut terus = Pengira::default();
    for i in 0..1000 {
        writeln!(terus, "baris {i}: data")?;
    }

    let mut dikumpul = BufWriter::new(Pengira::default());
    for i in 0..1000 {
        writeln!(dikumpul, "baris {i}: data")?;
    }
    dikumpul.flush()?;

    println!("terus:     {} panggilan, {} bait", terus.panggilan, terus.bait);
    let p = dikumpul.get_ref();
    println!("BufWriter: {} panggilan, {} bait", p.panggilan, p.bait);
    Ok(())
}
```

```text
terus:     3000 panggilan, 15890 bait
BufWriter: 2 panggilan, 15890 bait
```

Satu `writeln!` ialah **tiga** tulisan: teks sebelum `{i}`, nombornya, dan teks selepasnya. Dengan fail sebenar dan 100,000 baris:

| | Windows | Ubuntu (WSL) |
|---|---|---|
| `writeln!` terus ke `File` | 1300 hingga 2900 ms | 158 ms |
| melalui `BufWriter` | 8 hingga 24 ms | 5 ms |

Membaca juga sama. `serde_json::from_reader(File::open(p)?)` nampak cekap, tetapi ia meminta sedikit demi sedikit. Untuk 50,000 rekod pada Windows: **2.7 hingga 5.9 saat**. Dengan `BufReader::new(…)` di sekelilingnya: 10 hingga 20 ms. Dengan `read_to_string` dan `from_str`: 6 hingga 15 ms.

Jika anda sudah mempunyai seluruh kandungan dalam satu `String`, `fs::write` sudah cukup. Tiada apa yang perlu dikumpul.

Selepas tulisan terakhir, panggil `flush()?` sendiri. Jika tidak, ralat terakhir hilang semasa drop: [Drop & Lifecycle](drop_lifecycle.md#bab-5-file-handle--bila-ia-ditutup-).

---

# BAB 4: Tulis Fail Selamat — Atomic Write 🔐

Pembaikan untuk Senario: jangan sentuh fail sebenar sehingga penggantinya siap.

```rust
use std::fs::{self, File};
use std::io::{self, Write};
use std::path::Path;
use std::process;

fn tulis_atom(sasaran: &Path, isi: &[u8]) -> io::Result<()> {
    // 1. Folder yang SAMA, nama yang unik
    let sementara = sasaran.with_added_extension(format!("{}.tmp", process::id()));
    let mut fail = File::create_new(&sementara)?; // gagal di sini? Fail itu milik orang lain

    let hasil = fail
        .write_all(isi) // 2. tulis semuanya
        .and_then(|()| fail.sync_all()) // 3. sampai ke cakera SEBELUM namanya bertukar
        .and_then(|()| fs::rename(&sementara, sasaran)); // 4. tukar sekali gus

    if hasil.is_err() {
        let _ = fs::remove_file(&sementara); // ralat asal lebih penting
    }
    hasil
}

fn main() -> io::Result<()> {
    let sasaran = Path::new("tetapan.txt");
    tulis_atom(sasaran, b"mod=biasa\n")?;
    tulis_atom(sasaran, b"mod=senggara\n")?; // menggantikan yang lama
    println!("{:?}", fs::read_to_string(sasaran)?);
    let sisa = fs::read_dir(".")?.flatten().filter(|e| e.path().extension().is_some_and(|x| x == "tmp"));
    println!("sisa .tmp: {}", sisa.count());
    fs::remove_file(sasaran)
}
```

```text
"mod=senggara\n"
sisa .tmp: 0
```

Setiap langkah ada sebabnya:

| Langkah | Jika ditinggalkan |
|---|---|
| Folder yang **sama** | `/tmp` mungkin cakera lain: `rename` gagal dengan `CrossesDevices` |
| Nama yang unik, `create_new` | dua proses menulis ke dalam fail sementara yang sama |
| `sync_all` sebelum `rename` | jika elektrik terputus, nama baharu mungkin menunjuk kepada data yang belum sampai |
| Padam apabila gagal, **selepas** `create_new` berjaya | folder dipenuhi `.tmp`; atau anda memadam fail sementara orang lain |

Nama di atas unik bagi setiap **proses**. Jika dua thread dalam proses yang sama menulis fail yang sama, tambah satu kaunter, seperti dalam [Makmal](#-makmal-peti-dokumen). Atau serahkan semuanya kepada crate `tempfile`:

```rust
use std::io::{self, Write};
use std::path::Path;

fn tulis_atom(sasaran: &Path, isi: &[u8]) -> io::Result<()> {
    let folder = match sasaran.parent() {
        Some(p) if !p.as_os_str().is_empty() => p,
        _ => Path::new("."),
    };
    let mut fail = tempfile::NamedTempFile::new_in(folder)?; // nama rawak; dipadam semasa drop
    fail.write_all(isi)?;
    fail.as_file().sync_all()?;
    fail.persist(sasaran)?; // rename
    Ok(())
}

fn main() -> io::Result<()> {
    tulis_atom(Path::new("tetapan.txt"), b"mod=biasa\n")?;
    println!("{:?}", std::fs::read_to_string("tetapan.txt")?);
    std::fs::remove_file("tetapan.txt")
}
```

```text
"mod=biasa\n"
```

## Adakah Ia Benar-benar Atom?

Ujian Senario yang sama, 2000 bacaan semasa fail ditukar tanpa henti:

| | Kosong atau separuh | `NotFound` |
|---|---|---|
| `fs::write`, Windows | 545 hingga 1286 | 0 |
| `fs::write`, Ubuntu (WSL) | kira-kira 1950 | 0 |
| tulis dan `rename`, Ubuntu (WSL) | **0** | 0 |
| tulis dan `rename`, Windows | **0** | 0 hingga 618 |

Pembaca tidak pernah nampak kandungan separuh. Tetapi pada Windows, pembaca kadang-kadang diberitahu fail itu tiada, tepat semasa ia ditukar. Ujian ini jauh lebih ganas daripada admin yang menekan Simpan. Untuk fail 800 bait, ia tidak berlaku langsung. Namun jika pembaca anda pada Windows tidak boleh gagal, cuba semula apabila mendapat `NotFound`: tidur beberapa milisaat setiap kali, dan berhenti selepas satu had masa. Mencuba semula tanpa jeda tidak mencukupi; kami pernah memerlukan 711 cubaan.

> `rename` **menggantikan** sasaran yang sudah ada, pada Linux dan pada Windows. Jangan padam sasaran dahulu "supaya selamat". Itu mencipta semula tempoh tanpa fail yang anda cuba elakkan.

## Apa yang Bertukar Sekali

`rename` memberi nama itu kepada **fail yang baharu**. Ciri fail lama tidak dibawa bersama. Hasil ujian kami:

| Fail lama | Selepas `rename` |
|---|---|
| kebenaran `600` (Linux) | `644`, iaitu lalai fail baharu |
| symlink ke `asal.txt` | fail biasa; `asal.txt` tidak berubah |
| hard link | dipisahkan; nama yang satu lagi masih kandungan lama |

Yang pertama berbahaya untuk fail rahsia. Cipta fail sementara itu dengan kebenaran yang betul **dari awal** ([Bab 7](#bab-7-metadata--kebenaran-)). `tempfile` memilih arah yang selamat: `600`. Jika pelayan web mesti membaca fail itu, tetapkan kebenarannya sebelum `persist`.

Selepas `rename`, adakah **nama** itu juga tahan elektrik terputus? Pada Linux, itu memerlukan satu langkah lagi: `File::open(folder)?.sync_all()?`. Pada Windows, membuka folder begitu memberi `PermissionDenied`. Kami tidak menguji elektrik terputus. Apa yang pasti: jika **program** anda mati di mana-mana baris, pembaca mendapat fail lama atau fail baharu, sentiasa lengkap. Paling teruk, satu `.tmp` tertinggal.

Dan jika dua proses membaca, mengubah, dan menulis semula fail yang sama, tulisan atom tidak cukup: yang terakhir menang, dan perubahan yang satu lagi hilang. Anda memerlukan [kunci](drop_lifecycle.md#fail-kunci-satu-proses-sahaja), atau pangkalan data.

---

# BAB 5: Direktori 📂

```rust
use std::path::{Path, PathBuf};
use std::{fs, io};

fn cari(folder: &Path, sambungan: &str, hasil: &mut Vec<PathBuf>) -> io::Result<()> {
    for entri in fs::read_dir(folder)? {
        let entri = entri?;
        let jenis = entri.file_type()?; // tidak mengikut symlink
        if jenis.is_dir() {
            cari(&entri.path(), sambungan, hasil)?;
        } else if entri.path().extension().is_some_and(|e| e == sambungan) {
            hasil.push(entri.path());
        }
    }
    Ok(())
}

fn main() -> io::Result<()> {
    fs::create_dir("projek")?; // gagal jika sudah ada
    fs::create_dir_all("projek/src/db")?;
    for nama in ["src/main.rs", "src/db/mod.rs", "README.md"] {
        fs::write(Path::new("projek").join(nama), "")?;
    }

    let mut hasil = Vec::new();
    cari(Path::new("projek"), "rs", &mut hasil)?;
    hasil.sort(); // read_dir tidak menjanjikan susunan
    for p in &hasil {
        println!("{:?}", p.file_name());
    }
    fs::remove_dir_all("projek")
}
```

```text
Some("mod.rs")
Some("main.rs")
```

- **Susunan `read_dir` tidak dijanjikan.** Pada Windows kami mendapat susunan abjad. Pada Ubuntu, `Z a 10 b 9 c`. Kod yang terlupa `sort` lulus pada satu dan gagal pada yang lain.
- **`entri.file_type()` tidak mengikut symlink; `path.is_dir()` mengikut.** Dengan `is_dir()`, symlink yang menunjuk ke folder atasnya membawa anda berpusing.
- `create_dir` gagal jika folder sudah ada. `create_dir_all` tidak, dan ia mencipta semua peringkat.
- `remove_dir_all` tidak bertanya. Jangan sekali-kali beri ia laluan yang dibina daripada input pengguna.

## walkdir

Crate `walkdir` melakukan rekursi itu, dengan had kedalaman, susunan dan ralat yang menyebut laluannya:

```rust
use std::error::Error;
use std::fs;
use walkdir::{DirEntry, WalkDir};

fn tersembunyi(e: &DirEntry) -> bool {
    e.depth() > 0 && e.file_name().to_string_lossy().starts_with('.')
}

fn main() -> Result<(), Box<dyn Error>> {
    fs::create_dir("contoh")?; // gagal jika sudah ada: jangan sentuh folder orang
    for folder in ["contoh/src", "contoh/.cache/a"] {
        fs::create_dir_all(folder)?;
    }
    for fail in ["contoh/README.md", "contoh/src/main.rs", "contoh/.cache/a/1"] {
        fs::write(fail, "")?;
    }

    // filter_entry: folder yang ditolak tidak dimasuki langsung
    for entri in WalkDir::new("contoh").sort_by_file_name().into_iter().filter_entry(|e| !tersembunyi(e)) {
        let entri = entri?;
        println!("{}{}", "  ".repeat(entri.depth()), entri.file_name().to_string_lossy());
    }

    Ok(fs::remove_dir_all("contoh")?)
}
```

```text
contoh
  README.md
  src
    main.rs
```

Perhatikan `e.depth() > 0`. Tanpanya, `WalkDir::new(".")` pula menolak **dirinya sendiri**, kerana nama `.` bermula dengan titik. Hasilnya sifar fail, dan tiada ralat.

Crate `glob` pula menerima `src/**/*.rs`. Ia **tidak** menerima `*.{txt,md}`: pada ujian kami, corak itu memulangkan senarai kosong tanpa ralat.
---

# BAB 6: Semak Kemudian Guna 🕳️

`exists()` memberitahu anda tentang **masa lalu**. Pada baris seterusnya, jawapannya mungkin sudah salah. Lebih baik lakukan sahaja, dan baca ralatnya:

```rust
use std::io::{self, ErrorKind};
use std::path::Path;
use std::fs;

/// `true` jika fail itu ada.
fn padam_jika_ada(laluan: &Path) -> io::Result<bool> {
    match fs::remove_file(laluan) {
        Ok(()) => Ok(true),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(false),
        Err(e) => Err(e),
    }
}

fn main() -> io::Result<()> {
    let laluan = Path::new("cache.txt");
    fs::write(laluan, "x")?;
    println!("{}", padam_jika_ada(laluan)?);
    println!("{}", padam_jika_ada(laluan)?);
    Ok(())
}
```

```text
true
false
```

| Jangan | Buat |
|---|---|
| `if exists { remove_file }` | `remove_file`, terima `NotFound` |
| `if !exists { create }` | `File::create_new`, terima `AlreadyExists` |
| `if !exists { create_dir }` | `create_dir_all` |
| `if exists { read }` | `read`, terima `NotFound` |

`exists()` juga memulangkan `false` apabila ia **tidak dapat tahu**, contohnya kerana anda tiada kebenaran. Jika anda benar-benar perlu bertanya, `fs::exists(p)?` memulangkan `Result<bool>`.

## Nama Fail daripada Pengguna

Pengguna memuat naik fail, dan memberitahu anda namanya. Kami mencuba beberapa nama:

| Nama | Apa yang berlaku |
|---|---|
| `../rahsia.txt` | keluar dari folder |
| `/etc/passwd`, `C:\x` | `join` membuang folder anda |
| `NUL` (Windows) | tulisan **berjaya**, dan datanya hilang |
| `CON`, `COM1` (Windows) | pada PC kami, membacanya **menggantung** program |
| `resit.` (Windows) | menjadi `resit`, dan menimpa fail itu |
| `a.txt:b` (Windows) | tersembunyi di dalam `a.txt`; tidak kelihatan dalam folder |
| `Nota.txt` dan `nota.txt` | dua fail pada Linux; biasanya satu pada Windows |

Tiga pertahanan, daripada yang paling kuat:

1. **Jangan guna nama itu langsung.** Jana nama sendiri (nombor ID atau UUID). Simpan nama asal dalam pangkalan data, sebagai teks untuk dipaparkan.
2. **Senarai dibenarkan.** Terima huruf, nombor, `.`, `_`, `-` sahaja; tolak yang lain. Lihat [Web Security](web_security.md#sanitize-input), dan Makmal di bawah.
3. **Semak hasilnya** dengan `canonicalize`, untuk fail yang sudah wujud:

```rust
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::fs;

fn dalam_folder(asas: &Path, nama: &str) -> io::Result<PathBuf> {
    let asas = fs::canonicalize(asas)?;
    let sebenar = fs::canonicalize(asas.join(nama))?; // `..` dan symlink diselesaikan
    if sebenar.starts_with(&asas) {
        Ok(sebenar)
    } else {
        Err(ErrorKind::PermissionDenied.into())
    }
}

fn main() -> io::Result<()> {
    fs::create_dir("awam")?;
    fs::write("awam/menu.txt", "nasi lemak")?;
    fs::write("rahsia.txt", "kata laluan")?;

    for nama in ["menu.txt", "../rahsia.txt", "tiada.txt"] {
        println!("{nama}: {:?}", dalam_folder(Path::new("awam"), nama).map(|_| "ok").map_err(|e| e.kind()));
    }

    fs::remove_dir_all("awam")?;
    fs::remove_file("rahsia.txt")
}
```

```text
menu.txt: Ok("ok")
../rahsia.txt: Err(PermissionDenied)
tiada.txt: Err(NotFound)
```

`canonicalize` pada **kedua-dua** belah. Pada Windows ia menambah awalan `\\?\`, jadi membandingkannya dengan laluan biasa sentiasa gagal.

Ia masih "semak kemudian guna". Jika orang jahat boleh mencipta symlink di dalam folder itu, mereka boleh menukarnya selepas semakan. Pertahanan 1 tidak mempunyai masalah itu.

---

# BAB 7: Metadata & Kebenaran 📊

```rust
use std::{fs, io};

fn main() -> io::Result<()> {
    fs::write("laporan.txt", "RM 250")?;
    let meta = fs::metadata("laporan.txt")?;
    println!("{} bait, fail: {}, baca sahaja: {}", meta.len(), meta.is_file(), meta.permissions().readonly());

    // Jam boleh diundurkan, jadi elapsed() memulangkan Result
    let umur = meta.modified()?.elapsed().unwrap_or_default();
    println!("lama (>30 hari): {}", umur.as_secs() > 30 * 86_400);
    fs::remove_file("laporan.txt")
}
```

```text
6 bait, fail: true, baca sahaja: false
lama (>30 hari): false
```

`fs::metadata` mengikut symlink. `fs::symlink_metadata` memberitahu tentang symlink itu sendiri.

Pada Linux, tetapkan kebenaran **semasa** mencipta fail rahsia, bukan selepasnya:

```rust,ignore
use std::fs::{OpenOptions, Permissions};
use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};

// Sejak saat pertama, hanya pemiliknya boleh membaca
let fail = OpenOptions::new().write(true).create_new(true).mode(0o600).open("kunci.pem")?;

// Fail yang sudah ada
std::fs::set_permissions("skrip.sh", Permissions::from_mode(0o755))?;
```

> ⚠️ `set_readonly(false)` pada Linux memberi kebenaran menulis kepada **semua orang**: `444` menjadi `666` dalam ujian kami. Clippy memberi amaran. Guna `from_mode`.

---

# BAB 8: Fail Sementara & Async ⚡

| Keperluan | Guna | Dipadam |
|---|---|---|
| Ruang kerja, tiada nama diperlukan | `tempfile::tempfile()?` | apabila ditutup |
| Fail yang akan menjadi fail sebenar | `NamedTempFile::new_in(folder)?`, kemudian `persist` | semasa drop, jika tidak di-`persist` |
| Folder untuk banyak fail | `tempfile::tempdir()?` | semasa drop, termasuk isinya |

`NamedTempFile` dan `tempdir` bergantung pada `Drop`. `process::exit` dan proses yang dibunuh meninggalkan sisa: [Drop & Lifecycle](drop_lifecycle.md#bab-10-bila-drop-tidak-berjalan-).

## tokio::fs

`tokio::fs` mempunyai fungsi yang sama nama, dengan `.await`. Contoh asas: [Async](async.md#bacatulis-fail-secara-async). Dua perkara yang mengejutkan orang:

**1. Ia tidak lebih laju.** Di sebaliknya, `std::fs` berjalan pada thread lain. Setiap panggilan membayar perjalanan itu. Membaca 5000 fail kecil, satu demi satu (tanpa mengira bacaan pertama):

| | Windows | Ubuntu (WSL) |
|---|---|---|
| `std::fs::read` | 320 hingga 1150 ms | 19 ms |
| `tokio::fs::read(…).await` | 480 hingga 1820 ms | 345 ms |
| satu `spawn_blocking` untuk semuanya | 320 hingga 1130 ms | 19 ms |

Ia wujud supaya permintaan lain tidak terhenti sementara cakera bekerja. Untuk satu fail, guna `tokio::fs`. Untuk beribu fail, bungkus **seluruh gelung** dalam `spawn_blocking`.

**2. `write_all` belum bermaksud siap.** Kami menulis dengan `tokio::fs::File`, membiarkannya di-drop, dan terus membaca fail itu. Daripada 200 percubaan, kandungannya belum lengkap dalam 196 hingga 200 pada Ubuntu, dan 0 hingga 23 pada Windows. Dengan `flush`, sifar pada kedua-duanya:

```rust,ignore
let mut fail = tokio::fs::File::create("laporan.txt").await?;
fail.write_all(isi).await?;
fail.flush().await?; // wajib
```

---

# 🔬 Di Bawah Tabir

## Perjalanan Satu Baris

```text
 writeln!(buf, …)     buf.flush()?            fail.sync_all()?
      │                    │                        │
      ▼                    ▼                        ▼
 ┌───────────┐       ┌───────────────┐        ┌───────────┐
 │ BufWriter │ ────▶ │ sistem operasi│ ─────▶ │  cakera   │
 │ (program) │       │ (page cache)  │        │           │
 └───────────┘       └───────────────┘        └───────────┘
 hilang jika          selamat jika program     selamat jika
 program mati         mati; program lain       elektrik terputus
                      sudah boleh membacanya
```

`flush` **tidak** menulis ke cakera. Ia menyerahkan data kepada sistem operasi. Untuk kebanyakan fail, itu cukup.

## Nama dan Fail ialah Dua Perkara

Direktori ialah senarai: *nama → fail*. `File` memegang **fail** itu, bukan namanya:

```rust
use std::fs::{self, File};
use std::io::{self, Read};

fn main() -> io::Result<()> {
    fs::write("harga.txt", "RM10")?;
    let mut sudah_dibuka = File::open("harga.txt")?;

    fs::write("harga.tmp", "RM12")?;
    fs::rename("harga.tmp", "harga.txt")?; // nama itu kini menunjuk fail lain

    let mut lama = String::new();
    sudah_dibuka.read_to_string(&mut lama)?;
    println!("yang sudah dibuka: {lama}");
    println!("dibuka sekarang:   {}", fs::read_to_string("harga.txt")?);
    fs::remove_file("harga.txt")
}
```

```text
yang sudah dibuka: RM10
dibuka sekarang:   RM12
```

Inilah sebabnya tulisan atom berfungsi. Pembaca yang sudah bermula menghabiskan fail lama. Pembaca baharu mendapat fail baharu. Tiada sesiapa mendapat campuran.

Ia juga menerangkan kes log yang "tidak mahu mengecil" di Linux: jika fail log dipadam sementara servis masih membukanya, servis itu terus menulis ke fail yang tiada nama, dan ruang cakera tidak kembali sehingga ia ditutup.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Mencetak Laluan dengan `{}`

```rust,compile_fail,E0277
use std::path::PathBuf;

fn main() {
    let folder = PathBuf::from("laporan");
    println!("Simpan ke {folder}");
}
```

```text
error[E0277]: `PathBuf` doesn't implement `std::fmt::Display`
 --> src/main.rs:5:25
  |
5 |     println!("Simpan ke {folder}");
  |                         ^^^^^^^^ `PathBuf` cannot be formatted with the default formatter; call `.display()` on it
  |
  = help: the trait `std::fmt::Display` is not implemented for `PathBuf`
  = note: call `.display()` or `.to_string_lossy()` to safely print paths, as they may contain non-Unicode data
```

**Baca:** laluan mungkin bukan UTF-8. Rust mahu anda memilih untuk kehilangan maklumat itu, bukan melakukannya secara senyap.

**Betulkan:** `folder.display()` untuk manusia, `{folder:?}` untuk log.

## Ralat 2: `writeln!` Tanpa `Write`

```rust,compile_fail,E0599
use std::fs::File;

fn main() -> std::io::Result<()> {
    let mut fail = File::create("nota.txt")?;
    writeln!(fail, "satu")?;
    Ok(())
}
```

```text
error[E0599]: cannot write into `File`
   --> src/main.rs:5:14
    |
  5 |     writeln!(fail, "satu")?;
    |              ^^^^
help: trait `Write` which provides `write_fmt` is implemented but not in scope; perhaps you want to import it
    |
  1 + use std::io::Write;
```

**Baca:** `File` memang boleh ditulis, tetapi kaedahnya datang daripada trait `Write`. Trait mesti di-`use` dahulu.

**Betulkan:** `use std::io::Write;`. Untuk `.lines()`, traitnya ialah `BufRead`.

## Ralat 3: Terlupa Setiap Baris ialah `Result`

```rust,compile_fail,E0599
use std::fs::File;
use std::io::{BufRead, BufReader};

fn main() -> std::io::Result<()> {
    let fail = BufReader::new(File::open("nota.txt")?);
    for baris in fail.lines() {
        println!("{}", baris.trim());
    }
    Ok(())
}
```

```text
error[E0599]: no method named `trim` found for enum `Result<T, E>` in the current scope
    --> src/main.rs:7:30
     |
   7 |         println!("{}", baris.trim());
     |                              ^^^^ method not found in `Result<String, std::io::Error>`
help: use the `?` operator to extract the `String` value, propagating a `Result::Err` value to the caller
     |
   7 |         println!("{}", baris?.trim());
     |                             +
```

**Baca:** fail dibaca sedikit demi sedikit, jadi cakera boleh gagal pada baris ke-900.

**Betulkan:** `let baris = baris?;` pada permulaan gelung.

## Ralat 4: Membandingkan Sambungan dengan `&str`

```rust,compile_fail,E0308
use std::fs;

fn main() -> std::io::Result<()> {
    for entri in fs::read_dir(".")? {
        let entri = entri?;
        if entri.path().extension() == Some("csv") {
            println!("{:?}", entri.path());
        }
    }
    Ok(())
}
```

```text
error[E0308]: mismatched types
   --> src/main.rs:6:45
    |
  6 |         if entri.path().extension() == Some("csv") {
    |                                        ---- ^^^^^ expected `&OsStr`, found `&str`
    = note: expected reference `&OsStr`
               found reference `&'static str`
```

**Betulkan:** `.extension().is_some_and(|e| e == "csv")`. `OsStr` boleh dibandingkan dengan `str`; `Option<&OsStr>` dengan `Option<&str>` tidak.

Jangan ambil jalan pintas `laluan.ends_with(".csv")`. Ia compile, dan sentiasa `false` untuk `jan.csv`: `Path::ends_with` membandingkan **komponen penuh**, bukan huruf.

## Ralat 5: Memulangkan `&Path` daripada `join`

```rust,compile_fail,E0515
use std::path::Path;

fn fail_data(nama: &str) -> &Path {
    let penuh = Path::new("data").join(nama);
    penuh.as_path()
}

fn main() {
    println!("{}", fail_data("a.txt").display());
}
```

```text
error[E0515]: cannot return value referencing local variable `penuh`
 --> src/main.rs:5:5
  |
5 |     penuh.as_path()
  |     -----^^^^^^^^^^
  |     |
  |     returns a value referencing data owned by the current function
  |     `penuh` is borrowed here
```

**Baca:** `join` mencipta `PathBuf` baharu. Ia di-drop di hujung fungsi, dan rujukan itu akan menunjuk ke tempat kosong.

**Betulkan:** pulangkan `PathBuf`. Peraturan yang sama seperti `String` dan `&str`.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Maka… |
|---|---|
| …saya menyalin fail ke atas dirinya sendiri, `fs::copy(p, p)`? | Pada Ubuntu, fail itu menjadi **kosong**, dan `copy` memulangkan `Ok(0)`. Pada Windows, ralat. |
| …saya menyalin folder ke dalam subfoldernya sendiri? | Salinan itu menyalin dirinya, tanpa henti. Bandingkan laluan `canonicalize` dahulu. |
| …dua program membuka fail yang sama untuk menulis? | Kedua-duanya berjaya. Tiada kunci secara lalai. |
| …`rename` merentas cakera? | `Err(CrossesDevices)` pada Linux. Salin, kemudian padam. |
| …cakera penuh di tengah `fs::write`? | `Err`, dan fail lama sudah tiada. Dengan tulisan atom, fail lama kekal. |
| …saya tidak memanggil `close`? | Tiada `close`. `File` ditutup apabila di-drop. |

---

# 🏗️ Makmal: Peti Dokumen

Pekerja menyimpan dokumen dalam satu peti: simpan, ganti, baca, senaraikan. Kod ini compile, dan berfungsi apabila anda mencubanya seorang diri. Pemeriksanya mencuba enam perkara yang berlaku dalam dunia sebenar.

## Kod Permulaan

`cargo new peti`, kemudian `src/main.rs`. Tiada crate diperlukan. Semuanya berlaku dalam folder sementara, dan dibersihkan sendiri.

```rust
//! Peti dokumen: simpan, ganti, baca, senaraikan.

use std::fs::{self, File};
use std::io::{self, ErrorKind, Read};
use std::path::{Path, PathBuf};
use std::sync::Barrier;
use std::{env, process, thread};

struct Peti {
    folder: PathBuf,
}

impl Peti {
    fn buka(folder: &Path) -> io::Result<Self> {
        fs::create_dir_all(folder)?;
        Ok(Peti { folder: folder.to_path_buf() })
    }

    /// Alamat sebenar bagi satu nama. Nama datang daripada pengguna.
    fn laluan(&self, nama: &str) -> io::Result<PathBuf> {
        Ok(self.folder.join(nama))
    }

    /// Dokumen baharu. Nama yang sudah dipakai mesti ditolak.
    fn simpan(&self, nama: &str, isi: &str) -> io::Result<()> {
        fs::write(self.laluan(nama)?, isi)
    }

    /// Ganti kandungan. Jika `sumber` gagal, dokumen lama mesti kekal.
    fn ganti(&self, nama: &str, mut sumber: impl Read) -> io::Result<()> {
        let mut fail = File::create(self.laluan(nama)?)?;
        io::copy(&mut sumber, &mut fail)?;
        Ok(())
    }

    fn baca(&self, nama: &str) -> io::Result<String> {
        fs::read_to_string(self.laluan(nama)?)
    }

    /// Nama semua dokumen, ikut abjad.
    fn senarai(&self) -> io::Result<Vec<String>> {
        let mut semua = Vec::new();
        if let Ok(isi_folder) = fs::read_dir(&self.folder) {
            for entri in isi_folder.flatten() {
                semua.push(entri.file_name().to_string_lossy().into_owned());
            }
        }
        Ok(semua)
    }
}

// ─── Pemeriksa: jangan ubah ───────────────────────────────────

/// Talian terputus: sumber yang gagal selepas beberapa bait.
struct TalianPutus;

impl Read for TalianPutus {
    fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
        Err(ErrorKind::ConnectionReset.into())
    }
}

/// Lapan orang menyimpan nama yang sama serentak. Berapa yang diberitahu "berjaya"?
fn berebut(peti: &Peti, nama: &str) -> usize {
    let mula = Barrier::new(8);
    let cuba = || {
        mula.wait();
        peti.simpan(nama, "RM10").is_ok()
    };
    thread::scope(|s| {
        let orang: Vec<_> = (0..8).map(|_| s.spawn(cuba)).collect();
        orang.into_iter().map(|o| o.join()).filter(|r| matches!(r, Ok(true))).count()
    })
}

fn periksa(asas: &Path) -> io::Result<Vec<(&'static str, bool)>> {
    let peti = Peti::buka(&asas.join("peti"))?;
    let mutlak = asas.join("curi2.txt");
    let jahat = ["", "../curi.txt", "a/../../curi.txt", mutlak.to_str().unwrap_or("/"), "nota.txt:rahsia", "NUL", "a."];
    let semua_ditolak = jahat.iter().all(|nama| peti.simpan(nama, "x").is_err());
    let di_luar = asas.join("curi.txt").exists() || mutlak.exists();

    let bersih = Peti::buka(&asas.join("bersih"))?;
    let satu_pemenang = (0..50).filter(|i| berebut(&bersih, &format!("resit-{i:02}.txt")) == 1).count() == 50;
    for i in 5..50 {
        let _ = fs::remove_file(bersih.folder.join(format!("resit-{i:02}.txt")));
    }

    bersih.simpan("alamat.txt", "Jalan Lama")?;
    let gagal = bersih.ganti("alamat.txt", "Jalan B".as_bytes().chain(TalianPutus)).is_err();
    let kekal = bersih.baca("alamat.txt")? == "Jalan Lama";
    let tiada_sisa = fs::read_dir(&bersih.folder)?.count() == 6; // alamat dan lima resit
    bersih.ganti("alamat.txt", "Jalan Baharu".as_bytes())?;
    let bertukar = bersih.baca("alamat.txt")? == "Jalan Baharu";

    fs::create_dir(asas.join("bersih").join("arkib"))?;
    let senarai = bersih.senarai()?;
    let jangkaan = ["alamat.txt", "resit-00.txt", "resit-01.txt", "resit-02.txt", "resit-03.txt", "resit-04.txt"];

    let ralat = bersih.baca("tiada.txt").map_err(|e| e.to_string());
    let hilang = Peti::buka(&asas.join("hilang"))?;
    fs::remove_dir(&hilang.folder)?;

    Ok(vec![
        ("nama jahat ditolak", semua_ditolak && !di_luar),
        ("lapan orang, satu resit", satu_pemenang),
        ("talian putus: dokumen lama kekal", gagal && kekal && tiada_sisa && bertukar),
        ("senarai: dokumen sahaja, ikut abjad", senarai == jangkaan),
        ("ralat menyebut nama fail", ralat.is_err_and(|e| e.contains("tiada.txt"))),
        ("folder hilang ialah ralat", hilang.senarai().is_err()),
    ])
}

fn main() -> io::Result<()> {
    let asas = env::temp_dir().join(format!("peti-dokumen-{}", process::id()));
    fs::create_dir_all(&asas)?;
    let keputusan = periksa(&asas);
    fs::remove_dir_all(&asas)?; // sebelum `?`, supaya sentiasa dibersihkan

    let keputusan = keputusan?;
    for (nama, lulus) in &keputusan {
        println!("[{}] {nama}", if *lulus { "x" } else { " " });
    }
    println!("{}/{} lulus", keputusan.iter().filter(|(_, l)| *l).count(), keputusan.len());
    Ok(())
}
```

```text
[ ] nama jahat ditolak
[ ] lapan orang, satu resit
[ ] talian putus: dokumen lama kekal
[ ] senarai: dokumen sahaja, ikut abjad
[ ] ralat menyebut nama fail
[ ] folder hilang ialah ralat
0/6 lulus
```

## Tugasan

Ubah `impl Peti` sahaja. Tambah fungsi pembantu jika perlu. Jangan ubah pemeriksa.

1. **Nama jahat.** `laluan()` mesti menolak nama yang boleh keluar dari peti, atau yang istimewa pada Windows. Lihat [jadual Bab 6](#nama-fail-daripada-pengguna).
2. **Lapan orang, satu resit.** `simpan` mesti berjaya untuk **tepat seorang**. Cuba `if laluan.exists()` dahulu dan lihat apa yang berlaku.
3. **Talian putus.** `ganti` yang gagal di tengah jalan mesti meninggalkan dokumen lama, dan **tiada sisa** dalam folder.
4. **Senarai.** Fail sahaja, ikut abjad.
5. **Ralat yang berguna.** Ralat `baca` mesti menyebut nama fail.
6. **Folder hilang** bukan "sifar dokumen".

<details>
<summary>💡 Petunjuk 1: siapa dahulu?</summary>

`exists()` dan `write()` ialah dua langkah. Bab 3 mempunyai satu fungsi yang menyemak dan mencipta dalam satu langkah.
</details>

<details>
<summary>💡 Petunjuk 2: ganti</summary>

`io::copy` ke fail sementara dalam folder yang sama. `rename` hanya jika semuanya `Ok`. Jika ada `Err` selepas fail sementara itu dicipta, padam fail sementara itu, dan pulangkan ralat **asal**. Dua thread mungkin mengganti nama yang sama serentak, jadi nama sementara memerlukan nombor yang unik.
</details>

<details>
<summary>💡 Petunjuk 3: senarai</summary>

Tiga perkara menyembunyikan ralat dalam kod permulaan: `if let Ok`, `.flatten()`, dan `to_string_lossy`. Jika nama fail sementara bermula dengan `.`, dan `laluan()` menolak nama yang bermula dengan `.`, satu fungsi `nama_sah` boleh menapis kedua-duanya.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Tambah `Write` pada `use std::io::{…}`, dan `use std::sync::atomic::{AtomicU64, Ordering::Relaxed};`. Kemudian gantikan `impl Peti`:

```rust,ignore
static NOMBOR: AtomicU64 = AtomicU64::new(0);

fn nama_sah(nama: &str) -> bool {
    !nama.is_empty()
        && !nama.starts_with('.')
        && !nama.ends_with('.') // Windows membuang titik terakhir
        && !nama_peranti(nama)
        && nama.chars().all(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-'))
}

/// Pada Windows, `NUL` ialah peranti: tulisan "berjaya", dan hilang.
fn nama_peranti(nama: &str) -> bool {
    let dasar = nama.split('.').next().unwrap_or(nama).to_ascii_uppercase();
    matches!(dasar.as_str(), "CON" | "PRN" | "AUX" | "NUL")
        || matches!(dasar.as_bytes(), [b'C', b'O', b'M', b'0'..=b'9'] | [b'L', b'P', b'T', b'0'..=b'9'])
}

fn dengan_nama(e: io::Error, laluan: &Path) -> io::Error {
    io::Error::new(e.kind(), format!("{}: {e}", laluan.display()))
}

impl Peti {
    fn buka(folder: &Path) -> io::Result<Self> {
        fs::create_dir_all(folder)?;
        Ok(Peti { folder: folder.to_path_buf() })
    }

    /// Alamat sebenar bagi satu nama. Nama datang daripada pengguna.
    fn laluan(&self, nama: &str) -> io::Result<PathBuf> {
        if !nama_sah(nama) {
            return Err(io::Error::new(ErrorKind::InvalidInput, format!("nama ditolak: {nama:?}")));
        }
        Ok(self.folder.join(nama))
    }

    /// Dokumen baharu. Nama yang sudah dipakai mesti ditolak.
    fn simpan(&self, nama: &str, isi: &str) -> io::Result<()> {
        let laluan = self.laluan(nama)?;
        // create_new: semak dan cipta dalam SATU langkah
        let mut fail = File::create_new(&laluan).map_err(|e| dengan_nama(e, &laluan))?;
        let hasil = fail.write_all(isi.as_bytes());
        if hasil.is_err() {
            let _ = fs::remove_file(&laluan); // jangan tinggalkan resit separuh
        }
        hasil
    }

    /// Ganti kandungan. Jika `sumber` gagal, dokumen lama mesti kekal.
    fn ganti(&self, nama: &str, mut sumber: impl Read) -> io::Result<()> {
        let sasaran = self.laluan(nama)?;
        let n = NOMBOR.fetch_add(1, Relaxed);
        let sementara = self.folder.join(format!(".{nama}.{}-{n}.tmp", process::id()));

        let mut fail = File::create_new(&sementara)?;
        let hasil = io::copy(&mut sumber, &mut fail)
            .and_then(|_| fail.sync_all())
            .and_then(|()| fs::rename(&sementara, &sasaran));
        if hasil.is_err() {
            let _ = fs::remove_file(&sementara); // ralat asal lebih penting
        }
        hasil
    }

    fn baca(&self, nama: &str) -> io::Result<String> {
        let laluan = self.laluan(nama)?;
        fs::read_to_string(&laluan).map_err(|e| dengan_nama(e, &laluan))
    }

    /// Nama semua dokumen, ikut abjad.
    fn senarai(&self) -> io::Result<Vec<String>> {
        let mut semua = Vec::new();
        for entri in fs::read_dir(&self.folder).map_err(|e| dengan_nama(e, &self.folder))? {
            let entri = entri?;
            // Nama yang bukan UTF-8 atau tidak sah bukan milik peti ini
            if let Ok(nama) = entri.file_name().into_string()
                && nama_sah(&nama)
                && entri.file_type()?.is_file()
            {
                semua.push(nama);
            }
        }
        semua.sort();
        Ok(semua)
    }
}
```

```text
[x] nama jahat ditolak
[x] lapan orang, satu resit
[x] talian putus: dokumen lama kekal
[x] senarai: dokumen sahaja, ikut abjad
[x] ralat menyebut nama fail
[x] folder hilang ialah ralat
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **`if exists()` kelihatan betul.** Ia lulus jika anda mencuba sendiri. Dengan lapan thread yang bermula serentak, ia gagal dalam semua 20 larian kami, pada Windows dan pada Ubuntu.
- **Terlupa `sort()` lulus pada Windows** dalam ujian kami, dan gagal pada Ubuntu. Uji pada sistem yang akan menjalankannya.
- Pembaca masih boleh nampak dokumen **baharu** yang separuh ditulis semasa `simpan`. `create_new` memilih seorang pemenang, tetapi tulisannya tidak atom. `NamedTempFile::persist_noclobber` memberi kedua-duanya.
- `Nota.txt` dan `nota.txt` masih dua nama bagi peti ini, dan biasanya satu fail pada Windows.

## 🏆 Cabaran

1. Tambah `padam(nama)`, yang memulangkan sama ada dokumen itu memang ada.
2. Hadkan saiz dokumen kepada 1 MB, tanpa membaca semuanya ke memori. (`Read::take`)
3. `cargo add tempfile`, dan tukar `simpan` kepada `persist_noclobber`. Pemeriksa mesti masih memberi 6/6.
4. Cari dokumen **pendua**. Saiz yang sama bukan bukti: bandingkan saiz dahulu, kemudian kandungannya.
5. Pusingan log: apabila `app.log` melebihi 1 MB, namakan semula kepada `app.1.log`, dan simpan tiga yang terbaharu.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust,ignore
    /// `true` jika dokumen itu ada.
    fn padam(&self, nama: &str) -> io::Result<bool> {
        let laluan = self.laluan(nama)?;
        match fs::remove_file(&laluan) {
            Ok(()) => Ok(true),
            Err(e) if e.kind() == ErrorKind::NotFound => {
                // NotFound juga bermaksud FOLDER itu hilang
                fs::metadata(&self.folder).map_err(|e| dengan_nama(e, &self.folder))?;
                Ok(false)
            }
            Err(e) => Err(dengan_nama(e, &laluan)),
        }
    }
```

Bentuknya sama dengan [`padam_jika_ada`](#bab-6-semak-kemudian-guna-): padam dahulu, kemudian baca ralatnya. Semakan folder itu mengikut tugasan 6. Tanpanya, peti yang hilang menjawab "tiada dokumen begitu" bagi setiap nama.

`true` bermaksud dokumen itu **ada**, bukan "hanya saya yang memadamnya". Kami memadam satu fail dengan lapan thread serentak, 500 kali:

| | Berapa thread mendapat `Ok` |
|---|---|
| Ubuntu (WSL) | tepat satu, setiap kali |
| Windows | satu hingga **lapan**; ada juga yang mendapat ralat selain `NotFound` |

Jika tepat seorang mesti menang, contohnya untuk menebus baucar, jangan bergantung pada `remove_file`. Gunakan `create_new`, `Mutex` atau pangkalan data.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
const HAD: u64 = 1024 * 1024;

fn terlalu_besar() -> io::Error {
    io::Error::new(ErrorKind::FileTooLarge, format!("dokumen melebihi {HAD} bait"))
}
```

Dalam `ganti`, ubah dua baris pertama `hasil` (dan `mut sumber` menjadi `sumber`):

```rust,ignore
        let hasil = io::copy(&mut sumber.take(HAD + 1), &mut fail)
            .and_then(|n| if n > HAD { Err(terlalu_besar()) } else { fail.sync_all() })
            .and_then(|()| fs::rename(&sementara, &sasaran));
```

Dalam `simpan`, sebelum `create_new`:

```rust,ignore
        if isi.len() as u64 > HAD {
            return Err(terlalu_besar());
        }
```

`+ 1` itu yang membezakannya. `take(HAD)` tidak memberi ralat apabila had dicapai: ia berpura-pura fail sudah tamat. Dokumen 5 MB akan disimpan sebagai 1 MB pertama, dan `ganti` memulangkan `Ok`. Dengan satu bait lebih, "tepat 1 MB" dan "lebih daripada 1 MB" boleh dibezakan. Fail sementara dipadam oleh kod yang sedia ada.

</details>

<details><summary>Jawapan 3</summary>

```rust,ignore
    fn simpan(&self, nama: &str, isi: &str) -> io::Result<()> {
        let laluan = self.laluan(nama)?;
        let mut fail = tempfile::NamedTempFile::new_in(&self.folder)?;
        fail.write_all(isi.as_bytes())?;
        fail.as_file().sync_all()?;
        fail.persist_noclobber(&laluan).map_err(|e| dengan_nama(e.error, &laluan))?;
        Ok(())
    }
```

6/6, dalam semua 20 larian kami. `persist_noclobber` menamakan semula fail itu **hanya jika** nama itu belum dipakai, jadi pemenang masih seorang. Kini nama itu muncul bersama kandungan yang lengkap.

Tiada kod pembersihan diperlukan: setiap `?` men-drop `NamedTempFile`, dan drop memadamnya. Nama sementaranya bermula dengan `.tmp`, jadi `nama_sah` sudah menyembunyikannya daripada `senarai`. Jika **program** dimatikan di tengah jalan, drop tidak berjalan, dan satu `.tmp` tertinggal.

</details>

<details><summary>Jawapan 4</summary>

Dengan `use std::collections::BTreeMap;`:

```rust,ignore
    /// Kumpulan dokumen yang kandungannya sama, bait demi bait.
    fn pendua(&self) -> io::Result<Vec<Vec<String>>> {
        let mut ikut_saiz: BTreeMap<u64, Vec<String>> = BTreeMap::new();
        for nama in self.senarai()? {
            let saiz = fs::metadata(self.laluan(&nama)?)?.len();
            ikut_saiz.entry(saiz).or_default().push(nama);
        }
        let mut semua = vec![];
        for calon in ikut_saiz.into_values().filter(|c| c.len() > 1) {
            let mut ikut_isi: BTreeMap<Vec<u8>, Vec<String>> = BTreeMap::new();
            for nama in calon {
                ikut_isi.entry(fs::read(self.laluan(&nama)?)?).or_default().push(nama);
            }
            semua.extend(ikut_isi.into_values().filter(|k| k.len() > 1));
        }
        Ok(semua)
    }
```

Saiz datang daripada metadata, tanpa membaca kandungan. Fail yang saiznya unik tidak pernah dibuka, dan itu biasanya kebanyakan fail.

Kandungan menjadi kunci map, jadi tiga fail yang sama terkumpul sekali, bukan tiga pasangan. Ia juga bermakna semua fail yang sama saiz berada dalam memori serentak. Dengan had 1 MB daripada jawapan 2, itu munasabah. Bagi fail besar, gunakan hash kriptografi seperti SHA-256 sebagai kunci, dibaca sekeping demi sekeping.

</details>

<details><summary>Jawapan 5</summary>

```rust,ignore
use std::fs::{self, OpenOptions};
use std::io::{self, ErrorKind, Write};
use std::path::Path;

const HAD: u64 = 1024 * 1024;
const SIMPAN: u32 = 3;

fn pusing(folder: &Path) -> io::Result<()> {
    let nama = |n: u32| folder.join(if n == 0 { "app.log".into() } else { format!("app.{n}.log") });
    match fs::metadata(nama(0)) {
        Ok(m) if m.len() > HAD => {}
        Err(e) if e.kind() != ErrorKind::NotFound => return Err(e),
        _ => return Ok(()), // kecil, atau belum wujud
    }
    for n in (0..SIMPAN).rev() {
        // 2 → 3, 1 → 2, app.log → 1. Yang ke-3 lama ditimpa
        match fs::rename(nama(n), nama(n + 1)) {
            Err(e) if e.kind() != ErrorKind::NotFound => return Err(e),
            _ => {}
        }
    }
    Ok(())
}

fn catat(folder: &Path, mesej: &str) -> io::Result<()> {
    pusing(folder)?;
    let mut fail = OpenOptions::new().append(true).create(true).open(folder.join("app.log"))?;
    fail.write_all(format!("{mesej}\n").as_bytes())
}
```

- **Mula dari nombor terbesar.** Jika `app.log` → `app.1.log` dahulu, `app.1.log` yang lama hilang.
- **Buka semula fail selepas pusingan.** Pemegang yang masih terbuka mengikut **fail**, bukan nama. Dalam ujian kami, ia terus menulis ke `app.1.log`. Sebab itu `catat` membuka fail setiap kali.
- Dua thread boleh memusing serentak, dan satu log hilang. Letakkan `catat` di belakang satu `Mutex`. Bagi beberapa **proses**, serahkan kerja ini kepada `logrotate` atau journald: [Audit Trail & Logging](audit_trail_logging.md#bab-4-ke-mana-log-pergi-).

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Banyak permintaan web menulis ke satu fail log. Cara mana?

- A) `fs::write`  B) `OpenOptions` dengan `write(true)`  C) `OpenOptions` dengan `append(true).create(true)`  D) `read_to_string`, tambah, `fs::write`

<details><summary>Jawapan</summary>

**C.** A memadam log. B menulis di atas permulaannya. D kehilangan baris apabila dua permintaan membaca serentak. Dengan C pun, hantar seluruh baris dalam **satu** `write_all`.
</details>

**2. Ramal output.**

```rust,ignore
let p = Path::new("jan.tar.gz");
println!("{:?} {:?}", p.extension(), p.file_stem());
println!("{}", Path::new("peti").join("/tmp/x").display());
```

<details><summary>Jawapan</summary>

`Some("gz") Some("jan.tar")`, kemudian `/tmp/x`. Laluan mutlak membuang asasnya.
</details>

**3. Cari bug.** `let baris: Vec<String> = BufReader::new(f).lines().flatten().collect();`

<details><summary>Jawapan</summary>

`flatten` membuang setiap `Err`. Data hilang tanpa sesiapa tahu, dan jika ralat itu berulang, gelung tidak berhenti. Guna `.collect::<io::Result<Vec<String>>>()?`.
</details>

**4. Betulkan.** Program menyimpan `stok.json` ke `/tmp/stok.json`, kemudian `rename` ke `/data/stok.json`. Pada pelayan, ia gagal dengan `CrossesDevices`.

<details><summary>Jawapan</summary>

`/tmp` dan `/data` ialah sistem fail yang berbeza. Cipta fail sementara di `/data`. Menukar `rename` kepada `copy` menghilangkan ralat itu, dan juga sifat atomnya.
</details>

**5. Terangkan.** Kenapa `File::create_new` lebih selamat daripada `exists` diikuti `create`?

<details><summary>Jawapan</summary>

Sistem operasi menyemak dan mencipta dalam satu langkah, jadi tiada celah untuk orang lain. Hanya seorang mendapat `Ok`.
</details>

**6. Senario.** Rakan anda mahu menyimpan muat naik di `uploads/{nama_asal}`, "supaya senang dicari". Apa cadangan anda?

<details><summary>Jawapan</summary>

Jana nama sendiri, seperti `uploads/8f3a….pdf`, dan simpan nama asal dalam pangkalan data. Ia menyelesaikan `..`, nama Windows yang istimewa, dan dua orang dengan `resume.pdf`, sekali gus. Mencari melalui pangkalan data juga lebih senang.
</details>

---

# 📌 Intipati

- Fail dikongsi dengan dunia. Apa-apa boleh berubah di antara dua baris.
- `fs::write` mengosongkan dahulu. Untuk fail yang penting: tulis fail sementara di folder yang **sama**, `sync_all`, kemudian `rename`.
- Lakukan, dan padankan ralatnya. Jangan tanya `exists()` dahulu.
- `create_new` memilih seorang pemenang.
- Nama daripada pengguna ialah data, bukan laluan. Jana nama sendiri.
- `File` tiada buffer: guna `BufReader` dan `BufWriter`, dan `flush()?` pada akhirnya.
- Tambah nama fail pada setiap `io::Error`.
- Uji pada sistem operasi yang akan menjalankannya. Beberapa perkara dalam bab ini hanya gagal pada satu daripadanya.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Serde](serde.md) | **Seterusnya:** menukar kandungan fail kepada struct |
| [CSV](csv_manipulation.md) | Fail jadual |
| [Drop & Lifecycle](drop_lifecycle.md) | `flush`, guard, fail kunci |
| [Data Race](data_race_detection.md#race-di-luar-program) | Semak-kemudian-guna di tempat lain |
| [Web Security](web_security.md) | Input pengguna secara umum |
| [Error Handling](error_handling.md) | Konteks pada ralat |

---

# 📋 Rujukan Pantas: File Operations

| Mahu | Tulis |
|---|---|
| baca teks | `fs::read_to_string(p)?` |
| baca baris | `for b in BufReader::new(File::open(p)?).lines() { let b = b?; }` |
| tulis (kosongkan dahulu) | `fs::write(p, isi)?` |
| tulis atom | `NamedTempFile::new_in(folder)?`, tulis, `sync_all`, `persist(p)?` |
| tambah pada log | `OpenOptions::new().append(true).create(true).open(p)?`, satu `write_all` setiap baris |
| cipta, gagal jika ada | `File::create_new(p)?` |
| banyak tulisan kecil | `BufWriter::new(f)`, kemudian `flush()?` |
| salin, pindah, padam | `fs::copy`, `fs::rename`, `fs::remove_file` |
| folder | `fs::create_dir_all`, `fs::read_dir`, `fs::remove_dir_all` |
| seluruh pokok | `WalkDir::new(p)` |
| wujudkah? | `fs::exists(p)?` |
| sambungan ialah csv? | `p.extension().is_some_and(\|e\| e == "csv")` |
| lompat dalam fail | `f.seek(SeekFrom::Start(n))?`, `f.rewind()?` |
| laluan sebenar | `fs::canonicalize(p)?` |

---

*Admin menekan Simpan lagi. Pada saat itu juga, seorang pelawat membuka laman. Dia mendapat tetapan lama, dan tidak perasan apa-apa.* 🦀
