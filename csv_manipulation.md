# 📊 CSV: Teks yang Berpura-pura Menjadi Jadual

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Serde (JSON/TOML)](serde.md), [File Operations](file_operations.md)
>
> 🎯 **Anda akan boleh:**
> - baca CSV ke dalam struct tanpa `split(',')`
> - laporkan baris yang rosak dengan nombor barisnya
> - tolak fail yang salah bentuk sebelum membaca data
> - tulis CSV yang boleh dibaca semula
> - kendalikan fail daripada Excel, dan formula yang menyamar
> - cantum dua fail tanpa kehilangan baris
> - proses fail besar dengan memori yang tetap
> - baca dan betulkan 5 ralat `csv`
>
> ➡️ **Seterusnya:** [DateTime & Timezone](datetime_timezone.md) · 🔗 **Berkaitan:** [Serde (JSON/TOML)](serde.md), [File Operations](file_operations.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi CSV: baca, tulis, data kotor, Excel dan fail besar.
> `#[serde(…)]` → [Serde](serde.md). Buka dan simpan fail → [File Operations](file_operations.md). Kumpul dan kira → [HashMap](hashmap.md) dan [Array Techniques](array_techniques.md). Wang → [Currency](currency_handling_rust.md).
>
> Output daripada rustc 1.100.1, edition 2024, `csv` 1.4.0. Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: Dua Orang yang Tidak Dibayar

HR menghantar `gaji.csv`. Program anda membacanya dan mencetak jumlah untuk akaun. Tiada ralat. Akaun membayar.

Esoknya, dua orang datang ke kaunter. Gaji mereka tidak masuk.

```rust
const GAJI: &str = "\
no,nama,gaji
1,Siti,4500.00
2,\"Ahmad, bin Ali\",3500.00
3,Hadi,\"RM 4,200.00\"
4,Zara,3800.00
";

fn main() {
    let gaji: Vec<f64> = GAJI
        .lines()
        .skip(1)
        .filter_map(|baris| baris.split(',').nth(2)?.parse().ok()) // 😱
        .collect();

    println!("{} orang, jumlah RM{:.2}", gaji.len(), gaji.iter().sum::<f64>());
}
```

```text
2 orang, jumlah RM8300.00
```

Empat orang dalam fail. Dua dibayar.

- `split(',')` memotong `"Ahmad, bin Ali"` kepada dua. Medan ketiga kini ialah ` bin Ali"`, bukan gaji.
- `"RM 4,200.00"` sah bagi manusia, dan bukan `f64`.
- `.ok()` membuang kedua-dua ralat itu.

Tiada satu pun baris yang panik. Itulah masalahnya.

CSV kelihatan seperti jadual. Ia sebenarnya **teks**: tiada jenis, tiada janji, dan ditulis oleh orang atau Excel. Bab ini mengajar dua perkara: biar crate `csv` memotong teks itu, dan jangan sesekali membuang baris tanpa memberitahu seseorang.

> 🐘 **Dari PHP:** `explode(',', $baris)` ada bug yang sama. `fgetcsv` ialah jawapan PHP; `csv::Reader` ialah jawapan Rust.

## 🤔 Fikir Dulu

1. Berapa baris teks dalam CSV yang ada satu baris tajuk dan satu rekod?
2. Kolum `emel` disalah eja dalam fail sebagai `email`. Struct anda ada `emel: Option<String>`. Apa yang anda dapat?
3. Anda mengeksport senarai yang kosong dengan `serialize`. Apa isi failnya?

<details>
<summary>💡 Jawapan</summary>

1. Dua, atau lebih. Medan dalam tanda petik boleh mengandungi baris baharu. [Di Bawah Tabir](#mesin-yang-membaca-tanda-petik).
2. `None` bagi semua orang, tanpa ralat. [Bab 3](#lajur-yang-hilang).
3. Tiada apa-apa, malah tiada baris tajuk. [Bab 2](#dua-kejutan-serialize).
</details>

## 🗺️ Visual: Tiga Lapisan

```text
 bait dalam fail         rekod                   struct anda            keputusan

 2,"Ahmad, bin Ali",…    ["2",                   Pekerja {              sah    → simpan
                          "Ahmad, bin Ali",        no: 2,               rosak  → baris 7: sebab
        │                 "3500.00"]               nama, gaji }
        └── csv ────────────┘ └──── serde ──────────┘ └──── anda ──────────┘
     koma, petik, baris     teks → jenis            apa yang patut berlaku
```

Dua lapisan pertama sudah ditulis orang. Lapisan ketiga ialah kerja anda.

## 📌 Analogi: Kaunter Terima Barang

| Gudang | CSV |
|---|---|
| Buka kotak ikut pelekat, bukan ikut agakan | crate `csv`, bukan `split(',')` |
| Semak setiap barang terhadap pesanan | `deserialize` ke dalam struct |
| Barang rosak: catat nombor kotak dan sebabnya | `Err` dengan nombor baris |
| Barang rosak: campak ke tong, tanpa catatan | `.ok()`, `.flatten()` |
| Lori datang tanpa invois: jangan terima langsung | tajuk lajur yang salah |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana membacanya dengan betul? |
| 2 | Bagaimana menulisnya? |
| 3 | Apa yang perlu dibuat dengan baris yang rosak? |
| 4 | Kenapa Excel merosakkan fail saya? |
| 5 | Bagaimana menapis, mengumpul dan mencantum? |
| 6 | Bagaimana dengan fail 5 GB? |

---

# BAB 1: Baca CSV 📖

```bash
cargo add csv
cargo add serde --features derive
```

```rust
use serde::Deserialize;

const DATA: &str = "\
no,nama,gaji,emel
1,\"Ahmad, bin Ali\",3500,ahmad@example.com
2,Siti,4500,
";

#[derive(Debug, Deserialize)]
struct Pekerja {
    no: u32,
    nama: String,
    gaji: u32,
    emel: Option<String>, // medan kosong → None
}

fn main() -> Result<(), csv::Error> {
    // 1. Rekod mentah: senarai teks
    let mut pembaca = csv::Reader::from_reader(DATA.as_bytes());
    println!("{:?}", pembaca.headers()?);
    for rekod in pembaca.records() {
        let rekod = rekod?;
        println!("{} medan, nama = {:?}", rekod.len(), &rekod[1]);
    }

    // 2. Terus ke struct
    let mut pembaca = csv::Reader::from_reader(DATA.as_bytes());
    for pekerja in pembaca.deserialize() {
        let p: Pekerja = pekerja?;
        println!("{} {} RM{} {:?}", p.no, p.nama, p.gaji, p.emel);
    }
    Ok(())
}
```

```text
StringRecord(["no", "nama", "gaji", "emel"])
4 medan, nama = "Ahmad, bin Ali"
4 medan, nama = "Siti"
1 Ahmad, bin Ali RM3500 Some("ahmad@example.com")
2 Siti RM4500 None
```

Dari fail, guna `csv::Reader::from_path("gaji.csv")?`. `csv` sudah mempunyai buffer sendiri. Anda tidak perlu `BufReader`.

| Cara | Bila |
|---|---|
| `deserialize::<Pekerja>()` | anda tahu lajurnya. **Pilihan biasa.** |
| `records()` | lajurnya hanya diketahui semasa berjalan |
| `byte_records()` | anda mahu bait mentah, tanpa semakan UTF-8 |

Struct dipadankan mengikut **nama** lajur. Jika HR mengalihkan lajur `gaji` ke hadapan, kod ini masih betul. `rekod[2]` tidak.

Padanannya tepat: `gaji` tidak sama dengan `Gaji`, dan tidak sama dengan ` gaji`. Untuk tajuk seperti `Gaji Asas`, tulis `#[serde(rename = "Gaji Asas")]`.

| Tetapan `ReaderBuilder` | Kesan |
|---|---|
| `delimiter(b';')`, `delimiter(b'\t')` | pemisah lain |
| `trim(csv::Trim::All)` | buang ruang di tepi tajuk dan medan |
| `has_headers(false)` | baris pertama ialah data. Struct dipadankan ikut **susunan** |
| `comment(Some(b'#'))` | langkau baris yang bermula dengan `#` |
| `flexible(true)` | terima bilangan medan yang berbeza. [Hati-hati](#flexible-menyembunyikan-anjakan) |

---

# BAB 2: Tulis CSV ✍️

```rust
use serde::Serialize;

#[derive(Serialize)]
struct Baris<'a> {
    nama: &'a str,
    nota: &'a str,
    gaji: Option<u32>,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut penulis = csv::Writer::from_writer(vec![]);
    penulis.serialize(Baris { nama: "Ahmad, bin Ali", nota: "kata \"ok\"", gaji: Some(3500) })?;
    penulis.serialize(Baris { nama: "Siti", nota: "baris satu\nbaris dua", gaji: None })?;

    print!("{}", String::from_utf8(penulis.into_inner()?)?);
    Ok(())
}
```

```text
nama,nota,gaji
"Ahmad, bin Ali","kata ""ok""",3500
Siti,"baris satu
baris dua",
```

`csv` menambah tanda petik hanya apabila perlu, dan menggandakan `"` di dalamnya. `format!("{nama},{nota}")` tidak melakukan kedua-duanya.

Untuk fail: `csv::Writer::from_path("laporan.csv")?`, dan **`flush()?`** pada akhirnya. Tanpanya, `Writer` masih menulis semasa drop, tetapi ralat seperti cakera penuh [ditelan](drop_lifecycle.md#bab-5-file-handle--bila-ia-ditutup-).

## Dua Kejutan `serialize`

```rust
use serde::Serialize;

#[derive(Serialize)]
struct Alamat {
    bandar: String,
}

#[derive(Serialize)]
struct Pekerja {
    nama: String,
    alamat: Alamat, // struct di dalam struct
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let kosong: Vec<Pekerja> = vec![];
    let mut penulis = csv::Writer::from_writer(vec![]);
    for p in &kosong {
        penulis.serialize(p)?;
    }
    println!("senarai kosong: {:?}", String::from_utf8(penulis.into_inner()?)?);

    let mut penulis = csv::Writer::from_writer(vec![]);
    let p = Pekerja { nama: "Siti".into(), alamat: Alamat { bandar: "Ipoh".into() } };
    println!("{}", penulis.serialize(p).unwrap_err());
    Ok(())
}
```

```text
senarai kosong: ""
CSV write error: cannot serialize Alamat container inside struct when writing headers from structs
```

1. **Tajuk ditulis bersama rekod pertama.** Tiada rekod, tiada tajuk. Penerima mendapat fail kosong, dan mungkin menyangka eksport gagal. Tulis tajuk sendiri dengan `write_record`, dan guna `has_headers(false)` jika anda masih memanggil `serialize` selepas itu.
2. **Jadual itu rata.** Struct di dalam struct dan `Vec` ditolak **semasa berjalan**. Buat satu struct rata untuk eksport.

## Tambah pada Fail yang Ada

`Writer` baharu tidak tahu fail itu sudah ada tajuk. Tanpa tetapan, tajuk muncul semula di tengah-tengah fail:

```rust
use std::fs::{self, File, OpenOptions};
use std::io;

fn tambah(rekod: (u32, &str)) -> Result<(), Box<dyn std::error::Error>> {
    // create_new berjaya sekali sahaja, jadi hanya seorang menulis tajuk
    let (fail, baharu) = match File::create_new("log.csv") {
        Ok(f) => (f, true),
        Err(e) if e.kind() == io::ErrorKind::AlreadyExists => (OpenOptions::new().append(true).open("log.csv")?, false),
        Err(e) => return Err(e.into()),
    };
    let mut penulis = csv::Writer::from_writer(fail);
    if baharu {
        penulis.write_record(["no", "tindakan"])?;
    }
    penulis.serialize(rekod)?;
    penulis.flush()?;
    Ok(())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    tambah((1, "log masuk"))?;
    tambah((2, "log keluar"))?;
    print!("{}", fs::read_to_string("log.csv")?);
    fs::remove_file("log.csv")?;
    Ok(())
}
```

```text
no,tindakan
1,log masuk
2,log keluar
```

Tuple tiada nama medan, jadi `serialize` tidak menulis tajuk untuknya.

---

# BAB 3: Data Kotor 🧹

## Setiap Baris ialah `Result`

```rust
use serde::Deserialize;

const DATA: &str = "\
no,nama,gaji
1,\"Ali
Ahmad\",3500
2,Siti,TIGA RIBU
3,Zara
4,Hadi,4200
";

#[derive(Deserialize)]
struct Pekerja {
    no: u32,
    nama: String,
    gaji: u32,
}

fn main() {
    let mut pembaca = csv::Reader::from_reader(DATA.as_bytes());
    let mut jumlah = 0;
    let mut ralat = vec![];

    for baris in pembaca.deserialize::<Pekerja>() {
        match baris {
            Ok(p) => {
                println!("sah: {} {:?} RM{}", p.no, p.nama, p.gaji);
                jumlah += p.gaji;
            }
            Err(e) => ralat.push(e),
        }
    }

    println!("jumlah RM{jumlah}, {} baris ditolak:", ralat.len());
    for e in &ralat {
        println!("  {e}");
    }
}
```

```text
sah: 1 "Ali\nAhmad" RM3500
sah: 4 "Hadi" RM4200
jumlah RM7700, 2 baris ditolak:
  CSV deserialize error: record 2 (line: 4, byte: 32): field 2: invalid digit found in string
  CSV error: record 3 (line: 5, byte: 49): found record with 2 fields, but the previous record has 3 fields
```

Pembacaan **diteruskan** selepas ralat, dan setiap ralat tahu barisnya. `line: 4` ialah nombor baris dalam **fail**. `record 2` ialah nombor rekod. Kedua-duanya berbeza kerana nama Ali mengandungi baris baharu. Jadi jangan kira sendiri dengan `enumerate()`: guna `e.position()`.

> ⚠️ `position()` diambil **sebelum** baris kosong dilangkau. `line` kurang satu bagi setiap baris kosong yang dilangkau tepat sebelum rekod itu. Dalam fail daripada Excel, yang setiap barisnya berakhir dengan `\r\n`, ia **sentiasa** kurang satu, kerana `\n` itu belum dibaca. Teks `line: …` dalam mesej ralat crate itu turut tersasar bagi fail begini. `baris_fail` dalam [Makmal](#-makmal-import-gaji) membetulkannya.

`field 2` dikira dari **0**: lajur ketiga.

## Apa yang Perlu Dibuat dengan Ralat?

| Dasar | Kod | Sesuai untuk |
|---|---|---|
| Semua atau tiada | `collect::<Result<Vec<_>, _>>()?` | gaji, pembayaran, import ke pangkalan data |
| Ambil yang sah, **laporkan** yang lain | seperti di atas | muat naik oleh pengguna |
| Berhenti jika terlalu banyak | kira ralat, kemudian berhenti | data luar yang selalu kotor |
| Buang senyap-senyap | `.ok()`, `.flatten()` | **tiada** |

## Lajur yang Hilang

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Pekerja {
    nama: String,
    emel: Option<String>,
}

fn baca(teks: &str) -> Result<Vec<Pekerja>, csv::Error> {
    csv::Reader::from_reader(teks.as_bytes()).deserialize().collect()
}

fn main() {
    // Tajuk salah eja
    for p in baca("nama,email\nSiti,siti@example.com\n").unwrap() {
        println!("{} → {:?}", p.nama, p.emel);
    }
    // Fail Excel dengan `;`
    println!("{:?}", baca("nama;emel\nSiti;siti@example.com\n").map(|v| v.len()).map_err(|e| e.to_string()));
    // Fail kosong
    println!("{:?}", baca("").map(|v| v.len()).map_err(|e| e.to_string()));
}
```

```text
Siti → None
Err("CSV deserialize error: record 1 (line: 2, byte: 10): missing field `nama`")
Ok(0)
```

- **`Option` dengan tajuk yang salah eja** menjadi `None` bagi semua orang.
- **Pemisah yang salah** memberi `missing field`, dan bukan "pemisah salah".
- **Fail kosong** ialah kejayaan dengan sifar rekod.

Ketiga-tiganya masalah **fail**, bukan masalah baris. Semak tajuk sekali, sebelum membaca baris pertama:

```rust
fn semak_tajuk(teks: &str, perlu: &[&str]) -> Result<(), String> {
    let mut pembaca = csv::Reader::from_reader(teks.as_bytes());
    let ada = pembaca.headers().map_err(|e| e.to_string())?;
    match perlu.iter().find(|p| !ada.iter().any(|a| a == **p)) {
        Some(tiada) => Err(format!("lajur `{tiada}` tiada. Yang ada: {ada:?}")),
        None => Ok(()),
    }
}

fn main() {
    println!("{:?}", semak_tajuk("nama,emel\n", &["nama", "emel"]));
    println!("{}", semak_tajuk("nama,email\n", &["nama", "emel"]).unwrap_err());
    println!("{}", semak_tajuk("", &["nama", "emel"]).unwrap_err());
}
```

```text
Ok(())
lajur `emel` tiada. Yang ada: StringRecord(["nama", "email"])
lajur `nama` tiada. Yang ada: StringRecord([])
```

Mesej ini memberitahu pengguna apa yang **ada**. Mereka terus nampak salah ejaannya.

## `flexible` Menyembunyikan Anjakan

Nota tanpa tanda petik, `Siti,cuti, sakit,5`, mempunyai satu medan lebih. Secara lalai, itu ralat. Dengan `flexible(true)`:

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Cuti {
    nama: String,
    nota: String,
    hari: Option<String>,
}

fn main() {
    let data = "nama,nota,hari\nSiti,cuti, sakit,5\n";

    let mut ketat = csv::Reader::from_reader(data.as_bytes());
    println!("{}", ketat.deserialize::<Cuti>().next().unwrap().unwrap_err());

    let mut longgar = csv::ReaderBuilder::new().flexible(true).from_reader(data.as_bytes());
    let c = longgar.deserialize::<Cuti>().next().unwrap().unwrap();
    println!("{} | {} | {:?}", c.nama, c.nota, c.hari);
}
```

```text
CSV error: record 1 (line: 2, byte: 15): found record with 4 fields, but the previous record has 3 fields
Siti | cuti | Some(" sakit")
```

Bilangan hari kini `" sakit"`, dan `5` dibuang. `flexible` sesuai untuk memeriksa fail yang rosak, bukan untuk mengimportnya.

## Wang dalam CSV

`"RM 3,500.00"`, `3500.5` dan `3500` semuanya mungkin muncul dalam satu fail. Buang `RM` dan koma, kemudian darab dengan 100? Dua perangkap:

- `(19.99_f64 * 100.0) as u64` ialah **1998**.
- `3,50` ialah tiga ringgit lima puluh bagi sesetengah negara. Dengan koma dibuang, ia menjadi RM350.

[Makmal](#-makmal-import-gaji) menulis penghurai yang menolak apa yang ia tidak faham. Cara `rust_decimal` ada dalam [Currency](currency_handling_rust.md).

---

# BAB 4: Excel Masuk ke Bilik 📗

Kebanyakan CSV datang daripada Excel, atau akan dibuka di sana. Excel ada pendapatnya sendiri.

| Apa yang berlaku | Kenapa | Apa yang perlu dibuat |
|---|---|---|
| Fail ada `;`, bukan `,` | tetapan wilayah yang menggunakan koma perpuluhan | `delimiter(b';')`. Jangan teka: tanya pengguna, atau baca tajuk |
| `é` menjadi `�`, atau `invalid utf-8` | "CSV" biasa disimpan dalam kod aksara Windows | [baca sebagai bait](#huruf-yang-rosak), atau minta "CSV UTF-8" |
| Tajuk pertama bermula dengan `\u{feff}` | BOM daripada "CSV UTF-8" | tiada: crate `csv` membuangnya |
| `0123456789` menjadi `123456789` | Excel menyangka ia nombor | simpan sebagai `String` dalam Rust, dan jangan "Save" semula dari Excel |
| Nombor kad pengenalan menjadi `8.50101E+11` | sama | sama. Digit yang hilang **tidak boleh** dipulihkan |

Peraturan mudah: jika anda tidak akan menambah atau mendarabnya, ia **bukan nombor**. No. telefon, poskod dan no. akaun ialah `String`.

## Huruf yang Rosak

```rust
fn main() -> Result<(), csv::Error> {
    let fail: &[u8] = b"nama\nRen\xE9e\n"; // Windows-1252

    let mut pembaca = csv::Reader::from_reader(fail);
    println!("records(): {}", pembaca.records().next().unwrap().is_err());

    let (teks, _, _) = encoding_rs::WINDOWS_1252.decode(fail); // tukar semuanya dahulu
    for rekod in csv::Reader::from_reader(teks.as_bytes()).records() {
        println!("{}", &rekod?[0]);
    }
    Ok(())
}
```

```text
records(): true
Renée
```

Bait itu sendiri tidak memberitahu kod aksaranya. `encoding_rs` menukar mengikut apa yang **anda** nyatakan, jadi tanya penghantar. Untuk fail besar, crate `encoding_rs_io` menukar sambil membaca.

## Formula yang Menyamar

Pengguna mendaftar dengan nama `=HYPERLINK("http://jahat.example.com","Klik")`. Anda mengeksport senarai pengguna. Admin membukanya dalam Excel, dan Excel **menjalankannya**. Tanda petik CSV tidak membantu: Excel membuangnya dahulu.

Medan yang bermula dengan `=`, `+`, `-`, `@`, tab atau `\r` mungkin dibaca sebagai formula. OWASP mencadangkan satu tanda petik tunggal di hadapan:

```rust
use std::borrow::Cow;

/// Untuk fail yang akan dibuka MANUSIA dalam Excel. Bukan untuk fail yang dibaca program.
fn untuk_excel(medan: &str) -> Cow<'_, str> {
    if medan.starts_with(['=', '+', '-', '@', '\t', '\r']) {
        Cow::Owned(format!("'{medan}"))
    } else {
        Cow::Borrowed(medan)
    }
}

fn main() {
    for medan in ["Siti", "=1+1", "@SUM(A1)", "-5"] {
        println!("{}", untuk_excel(medan));
    }
}
```

```text
Siti
'=1+1
'@SUM(A1)
'-5
```

Harganya: data itu berubah, dan `-5` menjadi teks. Jadi lakukannya hanya pada medan yang ditaip **pengguna**, dan hanya untuk fail yang dibuka manusia.

---

# BAB 5: Tapis, Kumpul, Cantum 🔎

Sebaik sahaja data berada dalam struct, CSV sudah selesai. Yang tinggal ialah [iterator](closures_iterators.md) dan [HashMap](hashmap.md) biasa.

```rust
use serde::Deserialize;
use std::collections::{BTreeMap, HashMap};

#[derive(Deserialize)]
struct Pekerja {
    nama: String,
    jabatan: u32,
    gaji: u32,
}

#[derive(Deserialize)]
struct Jabatan {
    id: u32,
    nama: String,
}

const PEKERJA: &str = "nama,jabatan,gaji\nSiti,10,4500\nAli,20,3500\nZara,10,3800\nHadi,99,4200\n";
const JABATAN: &str = "id,nama\n10,ICT\n20,Akaun\n";

fn main() -> Result<(), csv::Error> {
    let jabatan: HashMap<u32, String> = csv::Reader::from_reader(JABATAN.as_bytes())
        .deserialize()
        .map(|j| j.map(|j: Jabatan| (j.id, j.nama)))
        .collect::<Result<_, _>>()?;

    let mut jumlah: BTreeMap<&str, u32> = BTreeMap::new(); // BTreeMap: susunan tetap
    let mut yatim = vec![];
    for p in csv::Reader::from_reader(PEKERJA.as_bytes()).deserialize() {
        let p: Pekerja = p?;
        match jabatan.get(&p.jabatan) {
            Some(nama) => *jumlah.entry(nama).or_default() += p.gaji,
            None => yatim.push(p.nama), // jangan `continue` sahaja
        }
    }

    for (nama, gaji) in &jumlah {
        println!("{nama:<6} RM{gaji}");
    }
    println!("jabatan tidak dijumpai: {yatim:?}");
    Ok(())
}
```

```text
Akaun  RM3500
ICT    RM8300
jabatan tidak dijumpai: ["Hadi"]
```

Mencantum dua fail ialah satu `HashMap` dan satu gelung. Baris yang **tiada pasangan** ialah tempat ralat bersembunyi: Hadi akan hilang daripada laporan jika anda hanya menulis `if let Some(…)`.

| Mahu | Lihat |
|---|---|
| kumpul ikut kunci | [HashMap](hashmap.md) |
| tapis, isih, pilih lajur | [Array Techniques](array_techniques.md) |
| 10 teratas daripada fail besar | [BinaryHeap](binaryheap.md) |
| buang pendua | [HashSet](hashsets.md) |

---

# BAB 6: Fail Besar 🌊

`deserialize()` ialah iterator. Ia membaca satu rekod, memberikannya kepada anda, dan melupakannya. Jangan `collect()` melainkan anda perlu semuanya serentak:

```rust
use serde::Deserialize;
use std::io::Read;

#[derive(Deserialize)]
struct Transaksi {
    kategori: String,
    sen: u64,
}

fn jumlah_makanan(sumber: impl Read) -> Result<u64, csv::Error> {
    let mut jumlah = 0;
    for t in csv::Reader::from_reader(sumber).deserialize() {
        let t: Transaksi = t?;
        if t.kategori == "makanan" {
            jumlah += t.sen;
        }
    }
    Ok(jumlah)
}

fn main() -> Result<(), csv::Error> {
    // `impl Read`: fail, soket, atau teks dalam ujian
    println!("{} sen", jumlah_makanan("kategori,sen\nmakanan,1250\ntol,300\nmakanan,800\n".as_bytes())?);
    Ok(())
}
```

```text
2050 sen
```

Kami membaca 100,000 rekod kecil dengan empat cara, dan mengira memori:

| Cara | Memori puncak | Peruntukan |
|---|---|---|
| `collect::<Vec<Transaksi>>()` | 8.1 MB | 100,035 |
| gelung `deserialize()` | 9 KB | 100,019 |
| gelung `records()` | 9 KB | 300,015 |
| `read_record(&mut rekod)`, dan medan `&str` | 9 KB | **19** |

Cara kedua cukup untuk hampir semua kerja: memorinya tidak bertambah dengan saiz fail. Cara keempat menggunakan semula satu rekod, dan struct meminjam daripadanya:

```rust
use serde::Deserialize;

#[derive(Deserialize)]
struct Transaksi<'a> {
    kategori: &'a str, // meminjam daripada `rekod`
    sen: u64,
}

fn main() -> Result<(), csv::Error> {
    let mut pembaca = csv::Reader::from_reader("kategori,sen\nmakanan,1250\ntol,300\n".as_bytes());
    let tajuk = pembaca.headers()?.clone();
    let mut rekod = csv::StringRecord::new();

    while pembaca.read_record(&mut rekod)? {
        let t: Transaksi = rekod.deserialize(Some(&tajuk))?;
        println!("{} {}", t.kategori, t.sen);
    }
    Ok(())
}
```

```text
makanan 1250
tol 300
```

> ⚠️ **Jangan potong fail CSV dengan `lines()` untuk memprosesnya selari.** Baris baharu dalam tanda petik bukan akhir rekod. Baca rekod dengan satu thread, dan hantar **rekod** kepada thread lain.

---

# 🔬 Di Bawah Tabir

## Mesin yang Membaca Tanda Petik

Koma tidak bermaksud apa-apa sehingga anda tahu sama ada anda berada **di dalam** tanda petik. Jadi penghurai CSV perlu mengingat satu perkara, iaitu keadaannya:

```rust
fn pecah(teks: &str) -> Vec<Vec<String>> {
    let (mut rekod, mut medan, mut dalam_petik) = (vec![vec![]], String::new(), false);
    let mut huruf = teks.chars().peekable();

    while let Some(h) = huruf.next() {
        match (dalam_petik, h) {
            (true, '"') if huruf.peek() == Some(&'"') => {
                huruf.next(); // "" di dalam petik ialah satu "
                medan.push('"');
            }
            (_, '"') => dalam_petik = !dalam_petik,
            (false, ',') => rekod.last_mut().unwrap().push(std::mem::take(&mut medan)),
            (false, '\n') => {
                rekod.last_mut().unwrap().push(std::mem::take(&mut medan));
                rekod.push(vec![]);
            }
            (_, biasa) => medan.push(biasa), // termasuk , dan \n di dalam petik
        }
    }
    rekod.pop();
    rekod
}

fn main() {
    for r in pecah("1,\"Ahmad, bin Ali\",\"kata \"\"ok\"\"\"\n2,\"dua\nbaris\",x\n") {
        println!("{r:?}");
    }
}
```

```text
["1", "Ahmad, bin Ali", "kata \"ok\""]
["2", "dua\nbaris", "x"]
```

Itulah idea sepenuhnya. Crate `csv` menambah `\r\n`, bait, buffer dan pemisah lain, dan menggunakan jadual keadaan yang laju. Jangan guna versi mainan ini: ia untuk difahami.

Mesin ini juga menerangkan bencana yang paling pelik. **Satu `"` yang tidak ditutup** membuat mesin itu kekal di dalam petik. Ia menelan semua baris sehingga `"` yang seterusnya, atau hujung fail:

```rust
fn main() {
    let data = "no,nama\n1,\"Ali\n2,Siti\n3,Zara\n"; // " sebelum Ali tidak ditutup
    let rekod: Vec<_> = csv::Reader::from_reader(data.as_bytes()).into_records().collect();
    println!("{} rekod: {:?}", rekod.len(), rekod[0]);
}
```

```text
1 rekod: Ok(StringRecord(["1", "Ali\n2,Siti\n3,Zara\n"]))
```

Tiga orang menjadi satu, tanpa ralat. Itulah sebabnya laporan import mesti menyebut **bilangan** rekod yang diterima. Manusia akan perasan "1 daripada 3".

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Jenis Rekod Tidak Diketahui

```rust,compile_fail,E0283
fn main() {
    let mut pembaca = csv::Reader::from_reader("no\n1\n".as_bytes());
    for baris in pembaca.deserialize() {
        println!("{:?}", baris.unwrap());
    }
}
```

```text
error[E0283]: type annotations needed
    --> src\main.rs:3:26
     |
   3 |     for baris in pembaca.deserialize() {
     |                          ^^^^^^^^^^^ cannot infer type of the type parameter `D` declared on the method `deserialize`
```

**Betulkan:** `pembaca.deserialize::<Pekerja>()`, atau `let p: Pekerja = baris?;` di dalam gelung.

## Ralat 2: Tajuk di Dalam Gelung

```rust,compile_fail,E0499
fn main() {
    let mut pembaca = csv::Reader::from_reader("no\n1\n".as_bytes());
    for rekod in pembaca.records() {
        println!("{:?} {:?}", pembaca.headers(), rekod);
    }
}
```

```text
error[E0499]: cannot borrow `pembaca` as mutable more than once at a time
 --> src\main.rs:4:31
  |
3 |       for rekod in pembaca.records() {
  |       -            -----------------
  |       |            |
  |       |            first mutable borrow occurs here
  |  _____|            first borrow later used here
  | |
4 | |         println!("{:?} {:?}", pembaca.headers(), rekod);
  | |                               ^^^^^^^ second mutable borrow occurs here
5 | |     }
  | |_____- this for loop borrows `pembaca` mutably, preventing mutation within its body
```

**Kenapa:** `headers()` memerlukan `&mut`, kerana ia mungkin perlu membaca baris pertama. Gelung itu sudah memegang `&mut` yang sama.

**Betulkan:** `let tajuk = pembaca.headers()?.clone();` **sebelum** gelung.

## Ralat 3: Menyimpan Pinjaman daripada Rekod

```rust,compile_fail,E0597
fn main() {
    let mut pembaca = csv::Reader::from_reader("nama\nSiti\n".as_bytes());
    let mut nama: Vec<&str> = vec![];
    for rekod in pembaca.records() {
        let rekod = rekod.unwrap();
        nama.push(&rekod[0]);
    }
    println!("{nama:?}");
}
```

```text
error[E0597]: `rekod` does not live long enough
 --> src\main.rs:6:20
  |
3 |     let mut nama: Vec<&str> = vec![];
  |         -------- variable `nama` declared here
4 |     for rekod in pembaca.records() {
5 |         let rekod = rekod.unwrap();
  |             ----- binding `rekod` declared here
6 |         nama.push(&rekod[0]);
  |         ----       ^^^^^ borrowed value does not live long enough
  |         |
  |         borrow later used here
7 |     }
  |     - `rekod` dropped here while still borrowed
  |
  = note: `nama` is a collection that stores borrowed references, but `rekod` does not live long enough to be stored in it
```

**Kenapa:** setiap `rekod` dibuang pada hujung pusingannya, bersama teksnya.

**Betulkan:** `Vec<String>`, dan `nama.push(rekod[0].to_string())`.

## Ralat 4: Teks dan Nombor dalam Satu Array

```rust,compile_fail,E0308
fn main() {
    let mut penulis = csv::Writer::from_writer(vec![]);
    penulis.write_record(["Siti", 25]).unwrap();
    println!("{:?}", penulis.into_inner().unwrap());
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:3:35
  |
3 |     penulis.write_record(["Siti", 25]).unwrap();
  |                                   ^^ expected `&str`, found integer
help: replace the comma with a semicolon to create an array
3 -     penulis.write_record(["Siti", 25]).unwrap();
3 +     penulis.write_record(["Siti"; 25]).unwrap();
```

**Kenapa:** semua elemen array mesti jenis yang sama.

⚠️ Cadangan pengkompil di sini **salah** untuk anda: `["Siti"; 25]` ialah 25 salinan `"Siti"`.

**Betulkan:** `penulis.serialize(("Siti", 25))`. Tuple boleh mencampurkan jenis.

## Ralat 5: `?` dengan Dua Jenis Ralat

```rust,compile_fail,E0277
fn jumlah(teks: &str) -> Result<u32, csv::Error> {
    let mut jumlah = 0;
    for rekod in csv::Reader::from_reader(teks.as_bytes()).records() {
        jumlah += rekod?[0].parse::<u32>()?;
    }
    Ok(jumlah)
}

fn main() {
    println!("{:?}", jumlah("gaji\n10\n"));
}
```

```text
error[E0277]: `?` couldn't convert the error to `csv::Error`
   --> src\main.rs:4:43
    |
  1 | fn jumlah(teks: &str) -> Result<u32, csv::Error> {
    |                          ----------------------- expected `csv::Error` because of this
...
  4 |         jumlah += rekod?[0].parse::<u32>()?;
    |                             --------------^ the trait `From<ParseIntError>` is not implemented for `csv::Error`
    |                             |
    |                             this can't be annotated with `?` because it has type `Result<_, ParseIntError>`
    |
```

**Kenapa:** `parse` memberi `ParseIntError`, dan `csv::Error` tidak boleh dibina daripadanya.

**Betulkan:** biar serde melakukan `parse`: `deserialize::<(u32,)>()`. Ralatnya kemudian ialah `csv::Error`, dan ia tahu nombor baris. Atau tulis enum ralat anda sendiri: [Error Handling](error_handling.md).

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …ada baris kosong dalam fail? | Diabaikan. |
| …medan nombor kosong? | Ralat, melainkan jenisnya `Option`. |
| …medan `Option<u32>` mengandungi satu ruang? | Ralat: `" "` bukan kosong. Guna `trim(Trim::All)`. |
| …medan `f64` mengandungi `NaN` atau `inf`? | **Diterima.** Satu NaN merosakkan setiap jumlah. |
| …dua lajur bernama sama? | `duplicate field`, jika struct anda menggunakannya. |
| …ada lajur tambahan? | Diabaikan, melainkan `#[serde(deny_unknown_fields)]`. |
| …Windows menulis `\r\n`? | Dikendalikan. `\r` tidak masuk ke dalam medan terakhir. |
| …saya perlukan `f64` dua tempat perpuluhan dalam eksport? | `1.0` ditulis sebagai `1.0`. Bentukkan teksnya sendiri: `format!("{:.2}")`. |

---

# 🏗️ Makmal: Import Gaji

HR menghantar fail gaji setiap bulan. Kod ini compile, dan berfungsi untuk fail contoh yang kemas. Pemeriksanya menghantar fail yang HR benar-benar hantar.

## Kod Permulaan

`cargo new gaji`, kemudian:

```bash
cargo add csv
cargo add serde --features derive
```

`src/main.rs`:

```rust
//! Import gaji: fail daripada HR masuk, senarai pekerja keluar.

#[derive(Debug, PartialEq)]
struct Pekerja {
    no: String,
    nama: String,
    sen: u64,
}

#[derive(Debug)]
struct Import {
    sah: Vec<Pekerja>,
    ralat: Vec<(u64, String)>, // (nombor baris dalam fail, sebab)
}

/// `Err` jika fail itu sendiri tidak boleh digunakan.
fn import(teks: &str) -> Result<Import, String> {
    let mut sah = Vec::new();
    for baris in teks.lines().skip(1) {
        let medan: Vec<&str> = baris.split(',').collect();
        let [no, nama, gaji, ..] = medan[..] else { continue };
        let Ok(gaji) = gaji.parse::<f64>() else { continue };
        sah.push(Pekerja { no: no.into(), nama: nama.into(), sen: (gaji * 100.0) as u64 });
    }
    Ok(Import { sah, ralat: vec![] })
}

/// Lajur: no, nama, gaji. Gaji dalam ringgit, dua tempat perpuluhan.
fn eksport(senarai: &[Pekerja]) -> Result<String, String> {
    let mut keluar = String::from("no,nama,gaji\n");
    for p in senarai {
        keluar += &format!("{},{},{}.{:02}\n", p.no, p.nama, p.sen / 100, p.sen % 100);
    }
    Ok(keluar)
}

// ─── Pemeriksa: jangan ubah ───────────────────────────────────

fn sen(gaji: &str) -> Option<u64> {
    let hasil = import(&format!("no,nama,gaji\n1,Ali,\"{gaji}\"\n")).ok()?;
    hasil.sah.first().map(|p| p.sen)
}

fn main() {
    let koma = import("no,nama,gaji\n1,\"Ahmad, bin Ali\",3500\n");
    let koma = koma.is_ok_and(|i| i.sah == [Pekerja { no: "1".into(), nama: "Ahmad, bin Ali".into(), sen: 350_000 }]);

    let betul = [("19.99", 1999), ("RM 3,500.00", 350_000), ("RM1,234,567.8", 123_456_780), ("0.05", 5)];
    let salah = ["TIGA RIBU", "", "-5", "3.500,00", "3,50", "1.234", "NaN", "1e3"];
    let wang = betul.iter().all(|(g, s)| sen(g) == Some(*s)) && salah.iter().all(|g| sen(g).is_none());

    // Nama pertama mengandungi baris baharu, jadi rekod ketiga ada pada baris 5
    let rosak = import("no,nama,gaji\n1,\"Ali\nAhmad\",10\n2,Siti,20\n3,Amin,xx\n4,Zara\n5,Hadi,50\n");
    let rosak = rosak.is_ok_and(|i| {
        let baris: Vec<u64> = i.ralat.iter().map(|r| r.0).collect();
        i.sah.len() == 3 && baris == [5, 6]
    });

    let susunan = import("gaji,jawatan,nama,no\n3800,Kerani,Siti,7\n");
    let susunan = susunan.is_ok_and(|i| i.sah == [Pekerja { no: "7".into(), nama: "Siti".into(), sen: 380_000 }]);

    let bentuk = ["", "no,nama\n1,Ali\n", "no;nama;gaji\n1;Ali;10\n"].iter().all(|f| import(f).is_err());

    let asal = vec![
        Pekerja { no: "007".into(), nama: "Siti \"Hawa\", JB\nCawangan 2".into(), sen: 5 },
        Pekerja { no: "8".into(), nama: "Ali".into(), sen: 123_456 },
    ];
    let balik = eksport(&asal).and_then(|t| import(&t)).is_ok_and(|i| i.sah == asal && i.ralat.is_empty());
    let kosong = eksport(&[]).is_ok_and(|t| t.trim_end() == "no,nama,gaji");

    let semakan = [
        ("nama yang ada koma", koma),
        ("gaji tepat hingga sen", wang),
        ("baris rosak dilaporkan, baris lain selamat", rosak),
        ("lajur ikut nama, bukan kedudukan", susunan),
        ("fail yang salah bentuk ditolak", bentuk),
        ("eksport boleh diimport semula", balik && kosong),
    ];
    for (nama, lulus) in &semakan {
        println!("[{}] {nama}", if *lulus { "x" } else { " " });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, l)| *l).count(), semakan.len());
}
```

```text
[ ] nama yang ada koma
[ ] gaji tepat hingga sen
[ ] baris rosak dilaporkan, baris lain selamat
[ ] lajur ikut nama, bukan kedudukan
[ ] fail yang salah bentuk ditolak
[ ] eksport boleh diimport semula
0/6 lulus
```

## Tugasan

Ubah `import` dan `eksport`. Tambah jenis dan fungsi pembantu. Jangan ubah `Pekerja`, `Import` atau pemeriksa.

1. **Koma dalam nama.** `"Ahmad, bin Ali"` ialah satu orang.
2. **Gaji tepat.** Terima `19.99`, `3500.5` dan `RM 3,500.00`. Tolak apa-apa yang kabur, seperti `3,50` dan `3.500,00`. Simpan sebagai sen, tanpa `f64`.
3. **Baris rosak** masuk ke `ralat`, dengan nombor baris **dalam fail**. Baris lain diteruskan.
4. **Lajur ikut nama.** HR suka menyusun semula lajur, dan menambah lajur baharu.
5. **Fail salah bentuk.** Lajur wajib yang tiada, pemisah yang salah, atau fail kosong memberi `Err`, bukan "0 pekerja".
6. **Pusing balik.** Apa yang dieksport mesti boleh diimport semula. Senarai kosong masih menulis tajuk.

<details>
<summary>💡 Petunjuk 1: siapa membuat apa?</summary>

Tulis struct `Baris` yang mempunyai `#[derive(Deserialize)]`, dan biar `csv` memotong. `Pekerja` kekal seperti sedia ada.
</details>

<details>
<summary>💡 Petunjuk 2: wang</summary>

`struct Wang(u64)` dengan `#[serde(try_from = "String")]`, seperti dalam [Serde](serde.md#bab-5-nilai-yang-tidak-masuk-akal-). Pecahkan pada `.` dahulu, kemudian semak kumpulan di antara koma.
</details>

<details>
<summary>💡 Petunjuk 3: nombor baris</summary>

`enumerate()` memberi nombor rekod. Nama Ali mengandungi baris baharu, jadi ia tersasar. `e.position()` memberi baris dalam fail. Cuba juga fail dengan `\r\n`: apa yang perlu ditambah?
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara baris pertama dan pemeriksa:

```rust,noplayground
use serde::Deserialize;

#[derive(Debug, PartialEq)]
struct Pekerja {
    no: String,
    nama: String,
    sen: u64,
}

#[derive(Debug)]
struct Import {
    sah: Vec<Pekerja>,
    ralat: Vec<(u64, String)>, // (nombor baris dalam fail, sebab)
}

const LAJUR: [&str; 3] = ["no", "nama", "gaji"];

/// Satu baris, seperti yang tertulis dalam fail.
#[derive(Deserialize)]
struct Baris {
    no: String,
    nama: String,
    gaji: Wang,
}

#[derive(Deserialize)]
#[serde(try_from = "String")]
struct Wang(u64);

impl TryFrom<String> for Wang {
    type Error = String;

    /// "3500", "3500.5", "RM 3,500.00". Tiada `f64`, jadi tiada sen yang hilang.
    fn try_from(teks: String) -> Result<Self, String> {
        baca_sen(&teks).map(Wang).ok_or_else(|| format!("bukan jumlah wang: {teks:?}"))
    }
}

fn baca_sen(teks: &str) -> Option<u64> {
    let teks = teks.trim();
    let teks = teks.strip_prefix("RM").unwrap_or(teks).trim_start();
    let (ringgit, sen) = teks.split_once('.').unwrap_or((teks, "00"));

    // Koma hanya sah sebagai pemisah ribu: "3,500", bukan "3,50"
    let kumpulan: Vec<&str> = ringgit.split(',').collect();
    let ribu_sah = kumpulan.len() == 1 || (kumpulan[0].len() <= 3 && kumpulan[1..].iter().all(|k| k.len() == 3));
    let digit = |t: &str| !t.is_empty() && t.bytes().all(|b| b.is_ascii_digit());
    if !ribu_sah || !kumpulan.iter().all(|k| digit(k)) || !digit(sen) || sen.len() > 2 {
        return None;
    }

    let ringgit: u64 = kumpulan.concat().parse().ok()?;
    let sen: u64 = format!("{sen:0<2}").parse().ok()?; // "5" → "50"
    ringgit.checked_mul(100)?.checked_add(sen)
}

/// Nombor baris dalam fail. `line()` diambil sebelum `\n` (daripada `\r\n`) dan baris kosong dilangkau.
fn baris_fail(teks: &str, kedudukan: Option<&csv::Position>) -> u64 {
    let Some(p) = kedudukan else { return 0 };
    let dilangkau = teks.as_bytes()[p.byte() as usize..].iter().take_while(|b| matches!(b, b'\r' | b'\n'));
    p.line() + dilangkau.filter(|b| **b == b'\n').count() as u64
}

/// `Err` jika fail itu sendiri tidak boleh digunakan.
fn import(teks: &str) -> Result<Import, String> {
    let mut pembaca = csv::Reader::from_reader(teks.as_bytes());

    // Lajur yang tiada ialah masalah FAIL, bukan masalah setiap baris
    let kepala = pembaca.headers().map_err(|e| e.to_string())?;
    if let Some(tiada) = LAJUR.iter().find(|l| !kepala.iter().any(|k| k == **l)) {
        return Err(format!("lajur `{tiada}` tiada. Yang ada: {kepala:?}"));
    }

    let mut hasil = Import { sah: vec![], ralat: vec![] };
    for baris in pembaca.deserialize::<Baris>() {
        match baris {
            Ok(b) => hasil.sah.push(Pekerja { no: b.no, nama: b.nama, sen: b.gaji.0 }),
            Err(e) => hasil.ralat.push((baris_fail(teks, e.position()), e.to_string())),
        }
    }
    Ok(hasil)
}

/// Lajur: no, nama, gaji. Gaji dalam ringgit, dua tempat perpuluhan.
fn eksport(senarai: &[Pekerja]) -> Result<String, String> {
    let mut penulis = csv::Writer::from_writer(vec![]);
    penulis.write_record(LAJUR).map_err(|e| e.to_string())?; // walaupun senarai kosong
    for p in senarai {
        let gaji = format!("{}.{:02}", p.sen / 100, p.sen % 100);
        penulis.write_record([&p.no, &p.nama, &gaji]).map_err(|e| e.to_string())?;
    }
    let bait = penulis.into_inner().map_err(|e| e.to_string())?;
    String::from_utf8(bait).map_err(|e| e.to_string())
}
```

```text
[x] nama yang ada koma
[x] gaji tepat hingga sen
[x] baris rosak dilaporkan, baris lain selamat
[x] lajur ikut nama, bukan kedudukan
[x] fail yang salah bentuk ditolak
[x] eksport boleh diimport semula
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **`import` memulangkan dua jenis kegagalan.** `Err` untuk fail, dan `ralat` untuk baris. Pengguna perlu melakukan perkara yang berbeza bagi setiap satu.
- **Kod permulaan tidak pernah panik.** Setiap `else { continue }` ialah gaji seseorang.
- **Penghurai wang lebih panjang daripada pembaca CSV.** Itu biasa. Formatnya mudah; maksudnya sukar.

## 🏆 Cabaran

1. Tolak nombor pekerja yang muncul dua kali. Laporkan **kedua-dua** barisnya.
2. Terima `;` dan `,`. Tentukan pemisah daripada baris tajuk sahaja.
3. Tulis `ralat.csv` dengan lajur `baris`, `sebab` dan `asal`, supaya HR boleh membetulkannya dan menghantar semula.
4. Bandingkan gaji bulan ini dengan bulan lepas: siapa baharu, siapa keluar, dan gaji siapa berubah?
5. Jadikan `import` menerima `impl Read`, dan uji dengan fail satu juta baris. Adakah memorinya bertambah? Kenapa?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`deserialize()` tidak memberi kedudukan bagi baris yang **sah**. Baca rekod dahulu, kemudian tukar kepada `Baris`. Tambah `use std::collections::HashMap;`, dan ganti gelung dalam `import`:

```rust,ignore
    let tajuk = kepala.clone();
    let mut hasil = Import { sah: vec![], ralat: vec![] };
    let mut calon = vec![];
    let mut baris_no: HashMap<String, Vec<u64>> = HashMap::new();
    for rekod in pembaca.records() {
        let dibaca = rekod.and_then(|r| Ok((baris_fail(teks, r.position()), r.deserialize::<Baris>(Some(&tajuk))?)));
        match dibaca {
            Ok((baris, b)) => {
                baris_no.entry(b.no.clone()).or_default().push(baris);
                calon.push((baris, Pekerja { no: b.no, nama: b.nama, sen: b.gaji.0 }));
            }
            Err(e) => hasil.ralat.push((baris_fail(teks, e.position()), e.to_string())),
        }
    }
    for (baris, p) in calon {
        match &baris_no[&p.no][..] {
            [_] => hasil.sah.push(p),
            semua => hasil.ralat.push((baris, format!("no {} muncul pada baris {semua:?}", p.no))),
        }
    }
    hasil.ralat.sort_by_key(|r| r.0);
    Ok(hasil)
```

Fail dengan no `7` pada baris 2, 4 dan 5 memberi tiga ralat, masing-masing `no 7 muncul pada baris [2, 4, 5]`. Tiada seorang pun daripadanya dibayar.

`HashSet` yang menolak kemunculan **kedua** nampak lebih mudah, tetapi ia membayar yang pertama. Program tidak tahu baris mana yang betul. Sebab itu keputusan ditangguhkan sehingga semua baris dibaca.

Baris yang gagal dibaca tidak dikira. Jika salah satu daripada dua baris `7` mempunyai gaji `xx`, yang satu lagi diterima, dan pendua itu hanya muncul selepas HR membetulkan `xx`.

</details>

<details><summary>Jawapan 2</summary>

```rust,ignore
/// Pemisah yang memberi semua lajur wajib. Hanya baris tajuk dibaca.
fn pemisah(teks: &str) -> Option<u8> {
    [b',', b';'].into_iter().find(|&p| {
        let mut pembaca = csv::ReaderBuilder::new().delimiter(p).from_reader(teks.as_bytes());
        pembaca.headers().is_ok_and(|k| LAJUR.iter().all(|l| k.iter().any(|x| x == *l)))
    })
}
```

Baris pertama `import` menjadi:

```rust,ignore
    let mut pembaca =
        csv::ReaderBuilder::new().delimiter(pemisah(teks).unwrap_or(b',')).from_reader(teks.as_bytes());
```

Mengira `;` dan `,` dalam tajuk gagal bagi tajuk seperti `no,nama,gaji,"catatan; ulasan; lain"`. Soalan yang betul ialah pemisah mana yang memberi lajur yang kita perlukan. Jika kedua-duanya gagal, `,` digunakan, dan mesej "lajur tiada" yang lama masih muncul.

Semakan "fail yang salah bentuk ditolak" kini gagal, dan ia memang patut gagal: ia menganggap `no;nama;gaji` salah, sedangkan cabaran ini menerimanya. Buang fail itu daripada `bentuk`.

Fail dengan `;` biasanya menulis `3500,00`. `Wang` menolak setiap baris itu dengan bising, dan itu lebih baik daripada meneka. Terima koma perpuluhan hanya jika HR mengesahkannya.

</details>

<details><summary>Jawapan 3</summary>

Dengan `use std::collections::HashMap;`:

```rust,ignore
/// `ralat.csv`: baris, sebab, dan teks asal baris itu.
fn tulis_ralat(teks: &str, ralat: &[(u64, String)]) -> Result<String, csv::Error> {
    let sebab: HashMap<u64, &str> = ralat.iter().map(|(b, s)| (*b, s.as_str())).collect();
    let mut penulis = csv::Writer::from_writer(vec![]);
    penulis.write_record(["baris", "sebab", "asal"])?;

    // flexible: baris yang kurang medan pun mesti dibaca semula
    let mut pembaca = csv::ReaderBuilder::new().flexible(true).from_reader(teks.as_bytes());
    pembaca.headers()?;
    let mut rekod = csv::StringRecord::new();
    let mut mula = pembaca.position().byte() as usize;
    while pembaca.read_record(&mut rekod)? {
        let akhir = pembaca.position().byte() as usize;
        let baris = baris_fail(teks, rekod.position());
        if let Some(sebab) = sebab.get(&baris) {
            let asal = teks[mula..akhir].trim_matches(['\r', '\n']);
            penulis.write_record([&baris.to_string(), *sebab, asal])?;
        }
        mula = akhir;
    }
    let bait = penulis.into_inner().map_err(|e| e.into_error())?;
    Ok(String::from_utf8(bait).expect("semua medan ialah UTF-8"))
}
```

Ralat hanya menyimpan nombor baris, jadi fail itu dibaca sekali lagi. `teks.lines().nth(baris - 1)` tidak cukup: rekod dengan baris baharu di dalam nama akan terpotong.

`e.to_string()` menyebut `record 2 (line: 4, byte: 32)`, yang tidak bermakna bagi HR. Beri sebab yang pendek dalam `import`:

```rust,ignore
fn sebab(e: &csv::Error) -> String {
    match e.kind() {
        csv::ErrorKind::Deserialize { err, .. } => err.kind().to_string(),
        csv::ErrorKind::UnequalLengths { expected_len, len, .. } => format!("ada {len} medan, sepatutnya {expected_len}"),
        _ => e.to_string(),
    }
}
```

```text
baris,sebab,asal
5,"bukan jumlah wang: ""xx""","3,Amin,xx"
6,"ada 2 medan, sepatutnya 3","4,Zara"
```

HR membetulkan lajur `asal`, dan menyalinnya ke bawah tajuk asal. Jika mereka mahu menghantar semula `ralat.csv` itu terus, tulis `no`, `nama` dan `gaji` sebagai lajur berasingan selepas `sebab`: `import` mencari lajur ikut nama, dan mengabaikan yang lain. Sel yang bermula dengan `=` atau `-` masih [berbahaya dalam Excel](#formula-yang-menyamar).

</details>

<details><summary>Jawapan 4</summary>

Dengan `use std::collections::BTreeMap;`:

```rust,ignore
#[derive(Debug, Default)]
struct Beza<'a> {
    baharu: Vec<&'a Pekerja>,
    keluar: Vec<&'a Pekerja>,
    berubah: Vec<(&'a Pekerja, &'a Pekerja)>, // (bulan lepas, bulan ini)
}

fn banding<'a>(lepas: &'a Import, kini: &'a Import) -> Result<Beza<'a>, String> {
    let rosak = lepas.ralat.len() + kini.ralat.len();
    if rosak > 0 {
        return Err(format!("{rosak} baris rosak. Betulkan dahulu"));
    }
    let mut dahulu: BTreeMap<&str, &Pekerja> = lepas.sah.iter().map(|p| (p.no.as_str(), p)).collect();
    let mut beza = Beza::default();
    for p in &kini.sah {
        match dahulu.remove(p.no.as_str()) {
            None => beza.baharu.push(p),
            Some(l) if l.sen != p.sen => beza.berubah.push((l, p)),
            Some(_) => {}
        }
    }
    beza.keluar = dahulu.into_values().collect(); // yang tidak diambil
    Ok(beza)
}
```

- Padankan dengan `no`, bukan nama. Dua orang boleh bernama Ali, dan nama boleh dieja semula.
- Kenapa menolak fail yang ada ralat? Orang yang gajinya tertulis `xx` bulan ini tiada dalam `sah`, dan akan dilaporkan sebagai **keluar**.
- Ia menganggap setiap `no` unik. Jawapan 1 menjaminnya.

</details>

<details><summary>Jawapan 5</summary>

Kekalkan `import(teks: &str)` untuk pemeriksa, pindahkan kerjanya, dan buang `baris_fail`:

```rust,ignore
fn import(teks: &str) -> Result<Import, String> {
    import_dari(teks.as_bytes())
}

fn import_dari(sumber: impl std::io::Read) -> Result<Import, String> {
    let mut hasil = Import { sah: vec![], ralat: vec![] };
    let ralat = setiap(sumber, |p| hasil.sah.push(p))?;
    hasil.ralat = ralat;
    Ok(hasil)
}

/// Beri setiap pekerja kepada `guna`, kemudian lupakan ia.
fn setiap(sumber: impl std::io::Read, mut guna: impl FnMut(Pekerja)) -> Result<Vec<(u64, String)>, String> {
    let mut pembaca = csv::Reader::from_reader(sumber);
    let kepala = pembaca.headers().map_err(|e| e.to_string())?;
    if let Some(tiada) = LAJUR.iter().find(|l| !kepala.iter().any(|k| k == **l)) {
        return Err(format!("lajur `{tiada}` tiada. Yang ada: {kepala:?}"));
    }
    let mut ralat = vec![];
    for baris in pembaca.deserialize::<Baris>() {
        match baris {
            Ok(b) => guna(Pekerja { no: b.no, nama: b.nama, sen: b.gaji.0 }),
            Err(e) => ralat.push((e.position().map_or(0, |p| p.line()), e.to_string())),
        }
    }
    Ok(ralat)
}
```

Memori puncak di komputer kami, dengan fail yang dibaca melalui `File`:

| Baris (saiz fail) | `import_dari` | `setiap`, menambah jumlah sahaja |
|---|---|---|
| 10,000 (0.3 MB) | 1.5 MB | 9 KB |
| 1,000,000 (31 MB) | 99 MB | 9 KB |

Ya, memori `import_dari` bertambah, tetapi bukan kerana pembacaan. `impl Read` hanya menjamin fail itu tidak perlu dimuatkan sekali gus. `sah: Vec<Pekerja>` masih menyimpan setiap orang. Hanya `setiap` memberi memori yang tetap, dan `ralat` pula masih bertambah jika semua baris rosak.

Harganya: `baris_fail` memerlukan seluruh teks, jadi nombor baris bagi fail `\r\n` kembali kurang satu.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Pengguna memuat naik 500 baris, dan tiga daripadanya rosak. Apakah yang terbaik?

- A) `.flatten()`  B) `unwrap()`  C) simpan 497, dan tunjukkan nombor baris serta sebab bagi tiga yang lain  D) `flexible(true)`

<details><summary>Jawapan</summary>

**C**, atau tolak semuanya dengan senarai ralat yang sama. A menyembunyikan tiga orang. B menjatuhkan pelayan. D menyembunyikan anjakan lajur.
</details>

**2. Ramal output.** `"a,\"b,c\",d".split(',').count()`

<details><summary>Jawapan</summary>

`4`. CSV yang sama mempunyai **3** medan.
</details>

**3. Cari bug.** `#[derive(Deserialize)] struct Ahli { nama: String, telefon: u64 }`

<details><summary>Jawapan</summary>

`0123456789` menjadi `123456789`. Sifar di hadapan hilang. Nombor telefon ialah `String`.
</details>

**4. Betulkan.** Fail log mempunyai baris `no,tindakan` berulang kali di tengah-tengah data.

<details><summary>Jawapan</summary>

Setiap `Writer` baharu menulis tajuk bersama struct pertamanya. Tulis tajuk hanya apabila fail itu baru dicipta, dan guna `has_headers(false)` untuk `Writer`.
</details>

**5. Terangkan.** Kenapa `e.position()` lebih baik daripada `enumerate()`?

<details><summary>Jawapan</summary>

Satu rekod boleh meliputi beberapa baris, dan baris kosong dilangkau. `enumerate()` mengira rekod. Pengguna mencari **baris** dalam editor. Bagi baris kosong dan fail `\r\n`, `position()` masih memerlukan `baris_fail` daripada Makmal.
</details>

**6. Senario.** Program anda mengira jumlah 2 GB CSV, dan mati kerana kehabisan memori. Kodnya: `let semua: Vec<T> = r.deserialize().collect::<Result<_, _>>()?;`

<details><summary>Jawapan</summary>

Ganti `collect` dengan gelung yang menambah jumlah. Memorinya menjadi beberapa kilobait, tanpa mengira saiz fail.
</details>

---

# 📌 Intipati

- CSV ialah teks. Jangan `split(',')`: guna crate `csv`.
- Setiap baris ialah `Result`. Baris yang dibuang mesti dilaporkan, dengan nombor barisnya.
- Semak tajuk sebelum baris pertama. Lajur yang hilang ialah masalah fail.
- Jika anda tidak akan mengiranya, ia `String`: telefon, poskod, no. akaun.
- `serialize` menulis tajuk bersama rekod pertama, dan hanya menerima struct yang rata.
- `deserialize()` ialah strim. Jangan `collect` tanpa sebab.
- Laporkan bilangan yang diterima. Manusia menangkap apa yang program tidak nampak.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [DateTime & Timezone](datetime_timezone.md) | **Seterusnya:** lajur tarikh |
| [Serde](serde.md) | attribute dan `try_from` |
| [Currency](currency_handling_rust.md) | wang dengan `rust_decimal` |
| [HashMap](hashmap.md) | kumpul dan cantum |
| [File Operations](file_operations.md) | simpan laporan tanpa fail separuh siap |
| [Web Security](web_security.md) | muat naik daripada pengguna |

---

# 📋 Rujukan Pantas: CSV

| Mahu | Tulis |
|---|---|
| baca fail | `csv::Reader::from_path(p)?` |
| baca teks atau `Read` | `csv::Reader::from_reader(teks.as_bytes())` |
| ke struct | `for x in r.deserialize::<T>() { let x = x?; }` |
| semua, atau ralat pertama | `r.deserialize().collect::<Result<Vec<T>, _>>()?` |
| nombor baris bagi ralat | `e.position().map(\|p\| p.line())`. Fail `\r\n`: kurang satu |
| tajuk | `r.headers()?.clone()` |
| pemisah `;` | `csv::ReaderBuilder::new().delimiter(b';')` |
| buang ruang | `.trim(csv::Trim::All)` |
| tulis fail | `csv::Writer::from_path(p)?`, dan `flush()?` pada akhirnya |
| tulis ke `String` | `Writer::from_writer(vec![])`, kemudian `String::from_utf8(w.into_inner()?)?` |
| tulis struct | `w.serialize(&x)?` |
| tulis teks | `w.write_record(["a", "b"])?` |
| tanpa tajuk automatik | `csv::WriterBuilder::new().has_headers(false)` |

---

*Bulan depan, HR menghantar fail itu lagi. Program menjawab: "498 diterima. Baris 212: bukan jumlah wang: `TIGA RIBU`." HR membetulkannya sebelum makan tengah hari, dan semua orang dibayar.* 🦀
