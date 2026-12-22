# 📦 Serde: Jenis Anda ialah Senarai Semak

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Derive](derive_guide.md), [Error Handling](error_handling.md)
>
> 🎯 **Anda akan boleh:**
> - tukar JSON dan TOML kepada struct, dan sebaliknya
> - ramal data yang diterima **tanpa ralat**, dan menutupnya apabila perlu
> - pilih antara ketat dan bertolak ansur dengan sebab
> - tulis "salah satu daripada" sebagai enum bertag
> - letakkan peraturan nilai dalam jenis dengan `try_from`
> - asingkan bentuk storan daripada bentuk jawapan
> - beri ralat yang menyebut tempatnya
> - baca dan betulkan 5 ralat serde
>
> ➡️ **Seterusnya:** [CSV Manipulation](csv_manipulation.md) · 🔗 **Berkaitan:** [CSV Manipulation](csv_manipulation.md), [Axum Guide](axum_guide.md), [Configuration Management](config_management.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi `serde`: JSON dan TOML kepada struct, dan sebaliknya.
> `null` dan medan yang tiada → [Null vs Rust](null_vs_rust.md#json-tiada-atau-null). ID besar dalam JSON → [Nombor Besar](large_numbers.md). Wang → [Currency](currency_handling_rust.md). Tarikh → [DateTime](datetime_timezone.md). CSV → [CSV](csv_manipulation.md). `.env`, rahsia dan lapisan tetapan → [Config](config_management.md). JSON dalam handler → [axum](axum_guide.md).
>
> Output daripada rustc 1.100.1, edition 2024, `serde` 1.0.230, `serde_json` 1.0.157 dan `toml` 1.2.3. Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: Had 50 MB yang Tidak Pernah Berlaku

Pelanggan merungut: muat naik 20 MB ditolak. Anda membuka `tetapan.toml`, menaikkan had kepada 50, dan memulakan semula pelayan. Tiada ralat. Log bersih.

Pelanggan merungut lagi.

```rust
use serde::Deserialize;

#[derive(Deserialize)]
#[serde(default)]
struct Tetapan {
    port: u16,
    had_mb: u32,
}

impl Default for Tetapan {
    fn default() -> Self {
        Tetapan { port: 8080, had_mb: 5 }
    }
}

fn main() {
    let fail = "port = 8080\nhad_mbb = 50\n"; // isi tetapan.toml

    let t: Tetapan = toml::from_str(fail).expect("tetapan.toml mesti sah");
    println!("port {}, had muat naik {} MB", t.port, t.had_mb);
}
```

```text
port 8080, had muat naik 5 MB
```

Nampak? `had_mbb`, dengan dua `b`. Serde tidak mengenali kunci itu, jadi ia mengabaikannya. `had_mb` pula tiada dalam fail, jadi ia mendapat nilai lalai. Kedua-duanya ialah tingkah laku yang **didokumenkan**.

Satu perkataan menukar ceritanya:

```rust
use serde::Deserialize;

#[derive(Deserialize)]
#[serde(default, deny_unknown_fields)] // ← di sini
struct Tetapan {
    port: u16,
    had_mb: u32,
}

impl Default for Tetapan {
    fn default() -> Self {
        Tetapan { port: 8080, had_mb: 5 }
    }
}

fn main() {
    match toml::from_str::<Tetapan>("port = 8080\nhad_mbb = 50\n") {
        Ok(t) => println!("port {}, had {}", t.port, t.had_mb),
        Err(e) => println!("{e}"),
    }
}
```

```text
TOML parse error at line 2, column 1
  |
2 | had_mbb = 50
  | ^^^^^^^
unknown field `had_mbb`, expected `port` or `had_mb`
```

Baris, lajur, dan ejaan yang betul.

Serde tidak meneka niat anda. **Ia menyemak apa yang jenis anda tulis, dan tidak lebih.** Bab ini tentang menulis jenis yang menyemak apa yang anda maksudkan.

> 🐘 **Dari PHP:** `json_decode($teks, true)` menerima apa-apa JSON yang sah, dan anda menyemak `$data['had_mb'] ?? 5` di seluruh kod. Serde menyemak sekali, di pintu masuk. Tetapi `?? 5` dan `#[serde(default)]` menyembunyikan salah ejaan dengan cara yang sama.

## 🤔 Fikir Dulu

1. `struct Pesanan { nota: Option<String> }`. JSON-nya `{"notaa": "pagi"}`. Ralat, atau tidak?
2. Medan `kata_laluan` ditanda `#[serde(skip)]` supaya tidak bocor. Apa nilainya selepas struct itu dibaca semula daripada JSON?
3. `f64::NAN` ditulis sebagai JSON. Apa yang keluar?

<details>
<summary>💡 Jawapan</summary>

1. Tiada ralat. `nota` menjadi `None`. [Bab 2](#diterima-tanpa-bising).
2. `""`, walaupun JSON itu mengandungi kata laluan. [Bab 6](#rahsia-dua-jenis-bukan-satu-attribute).
3. `null`, tanpa ralat. [Bab 6](#nilai-yang-berubah-semasa-keluar).
</details>

## 🗺️ Visual: Dua Pihak yang Tidak Saling Kenal

```text
   jenis anda                  model data serde               format

 struct Pesanan  ──Serialize──►  "struct, 2 medan"  ──►  serde_json  ──►  {"id":7,…}
 enum Bayaran                    "nombor u32"             toml
 Vec, Option     ◄─Deserialize─  "teks", "senarai"  ◄──  serde_json  ◄──  {"id":7,…}
```

`serde` tidak tahu apa itu JSON. `serde_json` tidak tahu apa itu `Pesanan`. Mereka bertemu di tengah. Sebab itu satu `derive` berfungsi untuk JSON, TOML dan format lain.

## 📌 Analogi: Pegawai Kaunter

| Pegawai kaunter | Serde |
|---|---|
| Menyemak borang mengikut **senarai semak** anda | jenis dan attribute anda |
| Ruang wajib yang kosong: borang ditolak | `missing field` |
| Ruang "jika ada" yang kosong: diterima | `Option`, `#[serde(default)]` |
| Lampiran yang tiada dalam senarai: dibuang ke dalam tong, tanpa memberitahu | medan yang tidak dikenali |
| "Tolak borang yang ada lampiran tambahan" | `deny_unknown_fields` |
| "Umur 300?" "Ruang itu nombor, dan 300 ialah nombor." | anda belum menulis peraturannya: `try_from` |

Pegawai itu tidak malas. Dia mengikut arahan.

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana ia bermula? |
| 2 | Masuk: apa yang ditolak, dan apa yang diterima **tanpa bising**? |
| 3 | Bagaimana jika nama dan bentuknya berbeza? |
| 4 | Bagaimana menulis "salah satu daripada ini"? |
| 5 | Bagaimana menolak nilai yang tidak masuk akal? |
| 6 | Keluar: apa yang tidak sepatutnya keluar? |
| 7 | Bagaimana dengan fail tetapan? |
| 8 | Bagaimana jika semua itu tidak cukup? |

---

# BAB 1: Satu Derive, Dua Arah 🔁

```bash
cargo add serde --features derive
cargo add serde_json toml
```

Tanpa `--features derive`, `#[derive(Serialize)]` tidak wujud.

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
struct Pesanan {
    id: u32,
    pelanggan: String,
    barang: Vec<String>,
    nota: Option<String>,
}

fn main() -> Result<(), serde_json::Error> {
    let p = Pesanan { id: 7, pelanggan: "Siti".into(), barang: vec!["kopi".into(), "roti".into()], nota: None };

    let teks = serde_json::to_string(&p)?;
    println!("{teks}");

    let balik: Pesanan = serde_json::from_str(&teks)?;
    println!("{balik:?}");

    println!("{}", serde_json::to_string_pretty(&balik.barang)?);
    Ok(())
}
```

```text
{"id":7,"pelanggan":"Siti","barang":["kopi","roti"],"nota":null}
Pesanan { id: 7, pelanggan: "Siti", barang: ["kopi", "roti"], nota: None }
[
  "kopi",
  "roti"
]
```

`from_str` perlu tahu jenis sasaran. Beritahu melalui `let balik: Pesanan`, melalui `from_str::<Pesanan>`, atau melalui jenis pulangan fungsi.

| Data anda | Fungsi |
|---|---|
| `&str` | `serde_json::from_str` |
| `&[u8]` (badan HTTP) | `serde_json::from_slice` |
| fail atau soket | `serde_json::from_reader(BufReader::new(f))` |
| ke `String` | `to_string`, `to_string_pretty` |
| ke fail | `to_writer(BufWriter::new(f), &p)`, kemudian `flush()` |

Jangan lupa `BufReader`. Tanpanya, `from_reader` meminta satu bait setiap kali. [File Operations](file_operations.md#bufreader--bufwriter-kurangkan-perjalanan) mengukur harganya.

Untuk satu struct, anda jarang memerlukan kedua-dua derive. Badan permintaan hanya memerlukan `Deserialize`. Jawapan hanya memerlukan `Serialize`. [Bab 6](#rahsia-dua-jenis-bukan-satu-attribute) menunjukkan kenapa itu penting.

---

# BAB 2: Masuk — Apa yang Ditolak 🚪

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Barang {
    kuantiti: u8,
}

fn main() {
    let cubaan = [
        r#"{"kuantiti": 3}"#,
        r#"{"kuantiti": 300}"#,
        r#"{"kuantiti": "3"}"#,
        r#"{"kuantiti": 3.0}"#,
        r#"{"kuantiti": null}"#,
        r#"{"kuantti": 3}"#,
        r#"{"kuantiti": 3, "kuantiti": 4}"#,
        r#"{"kuantiti": 3,}"#,
        r#"{"kuantiti": 3"#,
        "",
    ];
    for teks in cubaan {
        match serde_json::from_str::<Barang>(teks) {
            Ok(b) => println!("ok     {}", b.kuantiti),
            Err(e) => println!("{:<6} {e}", format!("{:?}", e.classify())),
        }
    }
}
```

```text
ok     3
Data   invalid value: integer `300`, expected u8 at line 1 column 16
Data   invalid type: string "3", expected u8 at line 1 column 16
Data   invalid type: floating point `3.0`, expected u8 at line 1 column 16
Data   invalid type: null, expected u8 at line 1 column 17
Data   missing field `kuantiti` at line 1 column 14
Data   duplicate field `kuantiti` at line 1 column 26
Syntax trailing comma at line 1 column 16
Eof    EOF while parsing an object at line 1 column 14
Eof    EOF while parsing a value at line 1 column 0
```

| `classify()` | Maksud | Siapa salah? |
|---|---|---|
| `Syntax` | bukan JSON | penghantar, atau fail rosak |
| `Eof` | JSON terputus di tengah | talian, atau fail separuh ditulis |
| `Data` | JSON sah, tetapi bukan bentuk anda | penghantar, atau **jenis anda** |
| `Io` | `from_reader` gagal membaca | cakera atau rangkaian |

Baris `""` ialah yang paling kerap mengelirukan orang. `EOF while parsing a value at line 1 column 0` hampir selalu bermaksud badan permintaan atau failnya **kosong**.

Teks `"3"` tidak menjadi nombor, dan `3.0` tidak menjadi `u8`. Arah sebaliknya lebih longgar: `3` diterima untuk medan `f64`.

## Di Mana Ralatnya?

"line 1 column 58" kurang membantu dalam JSON satu baris. `serde_path_to_error` memberi laluannya:

```rust
use serde::Deserialize;

#[derive(Deserialize)]
struct Kedai {
    pesanan: Vec<Pesanan>,
}

#[derive(Deserialize)]
struct Pesanan {
    barang: Vec<Barang>,
}

#[derive(Deserialize)]
struct Barang {
    kod: String,
}

fn baca(teks: &str) -> Result<Kedai, String> {
    let mut d = serde_json::Deserializer::from_str(teks);
    let kedai = serde_path_to_error::deserialize(&mut d).map_err(|e| e.to_string())?;
    d.end().map_err(|e| e.to_string())?; // tiada sampah selepas JSON
    Ok(kedai)
}

fn main() {
    let teks = r#"{"pesanan":[{"barang":[{"kod":"A1"}]},{"barang":[{"kod":"B1"},{"kod":22}]}]}"#;

    println!("{}", serde_json::from_str::<Kedai>(teks).err().unwrap());
    println!("{}", baca(teks).err().unwrap());
    println!("{}", baca(r#"{"pesanan":[]} sampah"#).err().unwrap());

    let sah = baca(r#"{"pesanan":[{"barang":[{"kod":"A1"}]}]}"#).unwrap();
    println!("{}", sah.pesanan[0].barang[0].kod);
}
```

```text
invalid type: integer `22`, expected a string at line 1 column 71
pesanan[1].barang[1].kod: invalid type: integer `22`, expected a string at line 1 column 71
trailing characters at line 1 column 16
A1
```

`d.end()` perlu ditulis sendiri. `from_str` melakukannya untuk anda. `Deserializer` tidak.

## Diterima Tanpa Bising

Senarai yang lebih penting. Semua ini memberi `Ok`:

| Data | Jenis anda | Hasil | Penawar |
|---|---|---|---|
| kunci yang tidak dikenali | mana-mana struct | diabaikan | `deny_unknown_fields` |
| `Option` yang salah eja, `{"notaa": …}` | `nota: Option<String>` | `None` | `deny_unknown_fields` |
| medan lain yang salah eja | `#[serde(default)]` | nilai lalai | `deny_unknown_fields` |
| `[]` (PHP: `json_encode([])`) | struct dengan `#[serde(default)]` | semua nilai lalai | semak di pihak penghantar |
| `[3]` | `struct Barang { kuantiti: u8 }` | `kuantiti` = 3 | jarang penting |
| `{"a":1,"a":2}` | `serde_json::Value` | yang terakhir menang | guna struct, yang menolaknya |
| sebarang nilai | medan `#[serde(skip)]` | nilai `Default` | [Bab 6](#rahsia-dua-jenis-bukan-satu-attribute) |
| kunci tambahan pada varian tanpa medan, `{"jenis":"tunai","no":"4242"}` | enum `tag`, **walaupun** dengan `deny_unknown_fields` | diabaikan | tulis varian itu sebagai `Tunai {}` |
| jenis yang salah | `#[serde(flatten)]` pada `Option<T>` | `None` | [Bab 3](#flatten) |
| varian pertama gagal | `#[serde(untagged)]` | varian lain | [Bab 4](#untagged-meneka-ikut-susunan) |

Baris `[]` mengejutkan ramai orang yang datang dari PHP. Array PHP yang kosong menjadi `[]`, bukan `{}`. Struct yang ada `#[serde(default)]` menerimanya. Struct biasa menolaknya dengan `invalid length 0`.

## Bila Perlu Ketat?

`deny_unknown_fields` bukan untuk semua tempat.

| Siapa menulis data itu? | Ketat? | Sebab |
|---|---|---|
| manusia: `tetapan.toml` | **ya** | salah ejaan ialah ralat yang paling biasa |
| pelayar atau aplikasi anda | terpulang | ketat menangkap bug, tetapi klien baharu mesti menunggu pelayan baharu |
| API orang lain | **tidak** | mereka akan menambah medan tanpa memberitahu anda |
| storan anda sendiri | **tidak** | versi lama mesti boleh membaca rekod versi baharu jika anda perlu berundur |

---

# BAB 3: Nama dan Bentuk yang Berbeza 🏷️

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct Pelanggan {
    nama_penuh: String,

    #[serde(alias = "noTel")] // nama lama, masih diterima
    telefon: String,

    #[serde(rename = "type")] // `type` ialah kata kunci Rust
    jenis: String,

    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    label: Vec<String>,
}

fn main() -> Result<(), serde_json::Error> {
    let lama = r#"{"namaPenuh":"Siti","noTel":"012","type":"runcit"}"#;
    let p: Pelanggan = serde_json::from_str(lama)?;
    println!("{p:?}");
    println!("{}", serde_json::to_string(&p)?);
    Ok(())
}
```

```text
Pelanggan { nama_penuh: "Siti", telefon: "012", jenis: "runcit", label: [] }
{"namaPenuh":"Siti","telefon":"012","type":"runcit"}
```

`alias` hanya untuk **masuk**: klien lama yang *menghantar* `noTel` terus berfungsi. Yang keluar ialah nama baharu, jadi klien lama yang *membaca* `noTel` akan rosak. Untuk mereka, tukar nama secara berperingkat: terima kedua-dua nama dahulu, dan tukar nama yang keluar hanya selepas semua pembaca dikemas kini.

| Attribute | Pada | Kesan |
|---|---|---|
| `rename_all = "camelCase"` | struct | semua medan (pada enum: [varian](#rename_all-pada-enum-menamakan-varian)). Juga `kebab-case`, `PascalCase`, `SCREAMING_SNAKE_CASE` |
| `rename = "x"` | medan, varian | satu nama, dua arah |
| `alias = "x"` | medan, varian | nama tambahan, masuk sahaja |
| `default` | medan | tiada → `Default::default()` |
| `default = "fungsi"` | medan | tiada → `fungsi()` |
| `default` | struct | tiada → medan daripada `Default` **struct itu** |
| `skip_serializing_if = "f"` | medan | tidak ditulis apabila `f(&nilai)` ialah `true` |
| `deny_unknown_fields` | struct, enum | kunci asing ialah ralat ([kecuali pada varian tanpa medan](#diterima-tanpa-bising)) |
| `flatten` | medan | medan dalamannya naik satu aras |

## `default`: Lalai Siapa?

```rust
use serde::Deserialize;

#[derive(Deserialize)]
struct A {
    #[serde(default)]
    had_mb: u32,
}

#[derive(Deserialize)]
struct B {
    #[serde(default = "lima")]
    had_mb: u32,
}

fn lima() -> u32 {
    5
}

fn main() -> Result<(), toml::de::Error> {
    println!("A: {}", toml::from_str::<A>("")?.had_mb);
    println!("B: {}", toml::from_str::<B>("")?.had_mb);
    Ok(())
}
```

```text
A: 0
B: 5
```

`#[serde(default)]` pada medan memberi lalai **jenis** itu: 0, `""`, `false`. Had muat naik 0 MB menolak semua orang. Untuk beberapa medan, tulis `impl Default` pada struct, dan letakkan `#[serde(default)]` pada struct itu, seperti dalam senario.

## Attribute Salah Eja Ditangkap

```rust,compile_fail
use serde::Deserialize;

#[derive(Deserialize)]
struct Tetapan {
    #[serde(defualt)]
    had_mb: u32,
}

fn main() {
    println!("{}", toml::from_str::<Tetapan>("").unwrap().had_mb);
}
```

```text
error: unknown serde field attribute `defualt`
 --> src\main.rs:5:13
  |
5 |     #[serde(defualt)]
  |             ^^^^^^^
```

Attribute ialah kod, jadi pengkompil menyemaknya. Kunci dalam `tetapan.toml` ialah **data**. Hanya `deny_unknown_fields` menyemaknya.

## `flatten`

`flatten` menaikkan medan sebuah struct ke aras luar. Dengan map, ia menangkap semua kunci yang tinggal:

```rust
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;

#[derive(Serialize, Deserialize)]
struct Rekod {
    nama: String,
    #[serde(flatten)]
    lain: BTreeMap<String, Value>,
}

#[derive(Deserialize)]
struct Alamat {
    poskod: u32,
}

#[derive(Deserialize)]
struct Hantar {
    #[serde(flatten)]
    alamat: Option<Alamat>,
}

fn main() -> Result<(), serde_json::Error> {
    let r: Rekod = serde_json::from_str(r#"{"nama":"Ali","telefon":"012","umur":30}"#)?;
    println!("{} + {:?}", r.nama, r.lain.keys().collect::<Vec<_>>());
    println!("{}", serde_json::to_string(&r)?); // tiada yang hilang

    // Poskod ialah teks, bukan nombor. Ke mana ralatnya?
    for teks in [r#"{"poskod":31400}"#, r#"{"poskod":"31400"}"#] {
        let h: Hantar = serde_json::from_str(teks)?;
        println!("{:?}", h.alamat.map(|a| a.poskod));
    }
    Ok(())
}
```

```text
Ali + ["telefon", "umur"]
{"nama":"Ali","telefon":"012","umur":30}
Some(31400)
None
```

Dua perangkap:

- **`flatten` pada `Option` menelan ralat.** Poskod yang salah jenis menjadi "tiada alamat".
- **`flatten` tidak disokong bersama `deny_unknown_fields`**, di luar atau di dalam. Dokumentasi serde menyatakannya. Tiada ralat compile: dalam ujian kami, `deny_unknown_fields` pada struct dalaman langsung tidak berkesan.

---

# BAB 4: Enum — Salah Satu daripada Ini 🔀

JSON tiada enum. Serde memberi empat cara menulisnya:

```rust
use serde::Serialize;

#[derive(Serialize)]
enum Luaran {
    Tunai,
    Kad { akhir: String },
}

#[derive(Serialize)]
#[serde(tag = "jenis")]
enum Dalaman {
    Tunai,
    Kad { akhir: String },
}

#[derive(Serialize)]
#[serde(tag = "jenis", content = "data")]
enum Bersebelahan {
    Tunai,
    Kad { akhir: String },
}

#[derive(Serialize)]
#[serde(untagged)]
enum TanpaTag {
    Tunai,
    Kad { akhir: String },
}

fn main() -> Result<(), serde_json::Error> {
    let akhir = || "4242".to_string();
    println!("{}", serde_json::to_string(&[Luaran::Tunai, Luaran::Kad { akhir: akhir() }])?);
    println!("{}", serde_json::to_string(&[Dalaman::Tunai, Dalaman::Kad { akhir: akhir() }])?);
    println!("{}", serde_json::to_string(&[Bersebelahan::Tunai, Bersebelahan::Kad { akhir: akhir() }])?);
    println!("{}", serde_json::to_string(&[TanpaTag::Tunai, TanpaTag::Kad { akhir: akhir() }])?);
    Ok(())
}
```

```text
["Tunai",{"Kad":{"akhir":"4242"}}]
[{"jenis":"Tunai"},{"jenis":"Kad","akhir":"4242"}]
[{"jenis":"Tunai"},{"jenis":"Kad","data":{"akhir":"4242"}}]
[null,{"akhir":"4242"}]
```

| Bentuk | Bila | Had |
|---|---|---|
| luaran (lalai) | dua program Rust bercakap sesama sendiri | bentuk yang janggal bagi JavaScript |
| `tag = "jenis"` | **API JSON biasa** | lihat di bawah |
| `tag` + `content` | varian membawa teks, nombor atau senarai | satu aras tambahan |
| `untagged` | data orang lain, yang memang tiada tag | [meneka](#untagged-meneka-ikut-susunan) |

Had bagi `tag = "jenis"`:

| Varian | Hasil |
|---|---|
| `Tunai`, `Kad { akhir: String }` | berfungsi |
| `Kad(MaklumatKad)`, dengan `MaklumatKad` sebuah struct | berfungsi: medannya duduk di sebelah tag |
| `Kad(String, u32)` | [tidak compile](#ralat-4-varian-tuple-dalam-enum-bertag) |
| `Kad(String)` | compile, dan gagal **semasa berjalan**: `cannot serialize tagged newtype variant` |

Baris terakhir ialah perangkapnya. Tulis satu ujian yang menukar setiap varian kepada JSON.

Kenapa enum, dan bukan struct dengan `jenis: String` dan dua `Option`? Kerana struct itu menerima `{"jenis":"kad"}` tanpa nombor, dan `{"jenis":"bitcoin"}`. Enum menolak kedua-duanya, dan `match` anda tidak memerlukan cabang "mustahil berlaku".

## `rename_all` pada Enum Menamakan Varian

```rust
use serde::Serialize;

#[derive(Serialize)]
#[serde(tag = "jenis", rename_all = "camelCase")]
enum A {
    KadKredit { no_akhir: String },
}

#[derive(Serialize)]
#[serde(tag = "jenis", rename_all = "camelCase", rename_all_fields = "camelCase")]
enum B {
    KadKredit { no_akhir: String },
}

fn main() -> Result<(), serde_json::Error> {
    println!("{}", serde_json::to_string(&A::KadKredit { no_akhir: "4242".into() })?);
    println!("{}", serde_json::to_string(&B::KadKredit { no_akhir: "4242".into() })?);
    Ok(())
}
```

```text
{"jenis":"kadKredit","no_akhir":"4242"}
{"jenis":"kadKredit","noAkhir":"4242"}
```

Pada struct, `rename_all` menukar medan. Pada enum, ia menukar varian sahaja. Medan di dalam varian memerlukan `rename_all_fields`.

## `untagged` Meneka Ikut Susunan

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(untagged)]
enum Orang {
    Lengkap { nama: String, umur: u8 },
    Ringkas { nama: String },
}

fn main() {
    for teks in [
        r#"{"nama":"Siti","umur":30}"#,
        r#"{"nama":"Siti","umur":300}"#,
        r#"{"umur":30}"#,
    ] {
        match serde_json::from_str::<Orang>(teks) {
            Ok(Orang::Lengkap { nama, umur }) => println!("lengkap: {nama}, {umur}"),
            Ok(Orang::Ringkas { nama }) => println!("ringkas: {nama}"),
            Err(e) => println!("{e}"),
        }
    }
}
```

```text
lengkap: Siti, 30
ringkas: Siti
data did not match any variant of untagged enum Orang
```

Serde mencuba setiap varian dari atas, dan mengambil yang **pertama** berjaya. Umur 300 tidak muat dalam `u8`, jadi varian pertama gagal, dan varian kedua mengabaikan `umur`. Ralat menjadi data yang salah.

Apabila semuanya gagal, mesejnya tidak menyebut sebabnya. `#[serde(untagged, expecting = "nombor atau teks")]` sekurang-kurangnya memberi ayat anda sendiri.

## Nilai yang Belum Anda Kenal

Rakan niaga menambah status `"dipulangkan"`. Satu nilai baharu tidak sepatutnya menjatuhkan seluruh senarai:

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Status {
    DalamProses,
    Dihantar,
    #[serde(other)]
    BelumDikenali,
}

fn main() -> Result<(), serde_json::Error> {
    let semua: Vec<Status> = serde_json::from_str(r#"["dalam_proses","dihantar","dipulangkan"]"#)?;
    println!("{semua:?}");
    Ok(())
}
```

```text
[DalamProses, Dihantar, BelumDikenali]
```

Harganya: teks asal hilang. Jika anda perlu menyimpannya semula, jangan guna `other`.

---

# BAB 5: Nilai yang Tidak Masuk Akal 🛂

`u8` menerima 0 hingga 255. Perniagaan anda mungkin menerima 1 hingga 99. Peraturan itu perlu tinggal dalam **jenis**, supaya tiada sesiapa boleh terlupa memanggil `validate()`:

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
#[serde(try_from = "u32")]
struct Kuantiti(u32);

impl TryFrom<u32> for Kuantiti {
    type Error = String;

    fn try_from(n: u32) -> Result<Self, String> {
        match n {
            1..=99 => Ok(Kuantiti(n)),
            _ => Err(format!("kuantiti {n}, sepatutnya 1 hingga 99")),
        }
    }
}

#[derive(Debug, Serialize, Deserialize)]
struct Pesanan {
    kuantiti: Kuantiti,
}

fn main() -> Result<(), serde_json::Error> {
    let p: Pesanan = serde_json::from_str(r#"{"kuantiti": 3}"#)?;
    println!("{p:?} → {}", serde_json::to_string(&p)?);

    println!("{}", serde_json::from_str::<Pesanan>(r#"{"kuantiti": 0}"#).unwrap_err());
    println!("{}", toml::from_str::<Pesanan>("kuantiti = 500").unwrap_err());
    Ok(())
}
```

```text
Pesanan { kuantiti: Kuantiti(3) } → {"kuantiti":3}
kuantiti 0, sepatutnya 1 hingga 99 at line 1 column 15
TOML parse error at line 1, column 12
  |
1 | kuantiti = 500
  |            ^^^
kuantiti 500, sepatutnya 1 hingga 99
```

Serde membaca `u32` dahulu, kemudian memanggil `try_from`. Semakan anda muncul sebagai ralat serde biasa, dengan tempatnya. Semasa keluar, struct dengan satu medan tanpa nama ditulis sebagai nilainya sahaja: `3`, bukan `[3]`.

Letakkan `Kuantiti` dalam modulnya sendiri, dengan medan yang peribadi. Jika tidak, kod lain masih boleh menulis `Kuantiti(500)`. [Type Conversions](type_conversions.md) menerangkannya.

## Peraturan Antara Dua Medan

Teknik yang sama, dengan satu struct "mentah":

```rust
use serde::Deserialize;

#[derive(Deserialize)]
struct JulatMentah {
    mula: u32,
    tamat: u32,
}

#[derive(Debug, Deserialize)]
#[serde(try_from = "JulatMentah")]
struct Julat {
    mula: u32,
    tamat: u32,
}

impl TryFrom<JulatMentah> for Julat {
    type Error = String;

    fn try_from(j: JulatMentah) -> Result<Self, String> {
        if j.mula >= j.tamat {
            return Err(format!("mula ({}) mesti sebelum tamat ({})", j.mula, j.tamat));
        }
        Ok(Julat { mula: j.mula, tamat: j.tamat })
    }
}

fn main() {
    for teks in [r#"{"mula":9,"tamat":17}"#, r#"{"mula":17,"tamat":9}"#] {
        match serde_json::from_str::<Julat>(teks) {
            Ok(j) => println!("{} jam", j.tamat - j.mula), // tidak boleh melimpah
            Err(e) => println!("{e}"),
        }
    }
}
```

```text
8 jam
mula (17) mesti sebelum tamat (9)
```

> ⚠️ Serde berhenti pada ralat **pertama**. Untuk borang yang menunjukkan semua ralat sekali gus, baca struct mentah dahulu, kemudian kumpulkan ralatnya sendiri.

---

# BAB 6: Keluar — Apa yang Tidak Sepatutnya Keluar 📤

`#[derive(Serialize)]` menulis **setiap** medan. Medan yang anda tambah esok pun sama.

## Rahsia: Dua Jenis, Bukan Satu Attribute

```rust
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
struct Pengguna {
    nama: String,
    #[serde(skip)]
    hash: String,
}

fn main() -> Result<(), serde_json::Error> {
    let p = Pengguna { nama: "Siti".into(), hash: "$argon2id$x".into() };
    let teks = serde_json::to_string(&p)?;
    println!("{teks}");

    // Disimpan dalam cache, kemudian dibaca semula
    let balik: Pengguna = serde_json::from_str(&teks)?;
    println!("hash selepas dibaca semula: {:?}", balik.hash);
    Ok(())
}
```

```text
{"nama":"Siti"}
hash selepas dibaca semula: ""
```

Tiada kebocoran. Tetapi hash itu juga hilang, tanpa ralat, dan Siti tidak boleh log masuk lagi.

`skip` ialah jawapan bagi satu arah, dipakai pada dua arah. `skip_serializing` membaiki arah masuk sahaja: `Pengguna` masih tidak boleh disimpan. Masalah sebenar ialah satu struct melakukan dua kerja. Pisahkan:

```rust,ignore
#[derive(Serialize, Deserialize)]
struct Pengguna { nama: String, hash: String }   // storan kita

#[derive(Serialize)]
struct PenggunaAwam<'a> { nama: &'a str }        // jawapan kepada pelayar
```

Medan baharu dalam `Pengguna` kini **tidak** keluar sehingga anda menambahnya pada `PenggunaAwam`. Terlupa bermaksud maklumat kurang, bukan maklumat bocor.

`Debug` ialah pintu kedua. `println!("{p:?}")` dalam log masih mencetak hash. [Config](config_management.md) menunjukkan cara menyembunyikan rahsia daripada `Debug`.

## Nilai yang Berubah Semasa Keluar

```rust
use std::collections::{BTreeMap, HashMap};

fn main() {
    println!("{}", serde_json::to_string(&[1.5, f64::NAN, f64::INFINITY]).unwrap());
    println!("{}", serde_json::from_str::<f64>("null").unwrap_err());

    // Kunci objek JSON mesti teks. Nombor ditukar, tuple tidak boleh.
    println!("{}", serde_json::to_string(&BTreeMap::from([(1, "a")])).unwrap());
    println!("{}", serde_json::to_string(&HashMap::from([((1, 2), "a")])).unwrap_err());

    // Vec<u8> ialah senarai nombor, bukan teks
    println!("{}", serde_json::to_string(&b"RM5".to_vec()).unwrap());
}
```

```text
[1.5,null,null]
invalid type: null, expected f64 at line 1 column 4
{"1":"a"}
key must be a string
[82,77,53]
```

- **NaN dan tak terhingga menjadi `null`**, dan `null` tidak boleh dibaca semula sebagai `f64`. Semak `is_finite()` sebelum menghantar.
- **`HashMap` tiada susunan tetap.** JSON yang sama boleh keluar dengan susunan kunci yang berbeza pada larian seterusnya. Guna `BTreeMap` jika anda membandingkan teksnya, mengira tandatangannya, atau menyimpannya dalam git.
- **Wang bukan `f64`.** Hantar sen sebagai integer, atau perpuluhan sebagai teks: [Currency](currency_handling_rust.md).
- **ID melebihi 2⁵³** rosak dalam JavaScript: [Nombor Besar](large_numbers.md).

---

# BAB 7: Fail Tetapan ⚙️

## TOML — Konfigurasi

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Tetapan {
    nama: String,
    pelayan: Pelayan,
    #[serde(default)]
    cermin: Vec<Cermin>,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)] // setiap struct memerlukannya sendiri
struct Pelayan {
    port: u16,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct Cermin {
    hos: String,
}

const BAIK: &str = r#"
nama = "Kedai"

[pelayan]
port = 8080

[[cermin]]
hos = "satu.example.com"

[[cermin]]
hos = "dua.example.com"
"#;

const TERSALAH_TEMPAT: &str = r#"
[pelayan]
port = 8080
nama = "Kedai"
"#;

fn main() {
    let t: Tetapan = toml::from_str(BAIK).unwrap();
    let hos: Vec<_> = t.cermin.iter().map(|c| c.hos.as_str()).collect();
    println!("{} di port {}, cermin {hos:?}\n", t.nama, t.pelayan.port);

    println!("{}", toml::from_str::<Tetapan>(&BAIK.replace("8080", "\"8080\"")).unwrap_err());
    println!("{}", toml::from_str::<Tetapan>(TERSALAH_TEMPAT).unwrap_err());
}
```

```text
Kedai di port 8080, cermin ["satu.example.com", "dua.example.com"]

TOML parse error at line 5, column 8
  |
5 | port = "8080"
  |        ^^^^^^
invalid type: string "8080", expected u16

TOML parse error at line 4, column 1
  |
4 | nama = "Kedai"
  | ^^^^
unknown field `nama`, expected `port`
```

Ralat terakhir ialah perangkap TOML yang paling biasa. `nama` duduk **selepas** `[pelayan]`, jadi ia milik `pelayan`. Kunci aras atas mesti datang sebelum tajuk `[…]` yang pertama. Tanpa `deny_unknown_fields`, anda hanya mendapat `missing field nama`, yang menunjuk ke permulaan fail dan bukan ke baris itu.

Amalan untuk fail tetapan:

1. `deny_unknown_fields` pada **setiap** struct. Ia tidak diwarisi.
2. Baca sekali semasa mula, dan **berhenti** jika salah. Jangan `unwrap_or_default()`: ia menukar fail yang rosak kepada tetapan lalai.
3. Sebut nama fail dalam ralat. `toml` hanya nampak teks.
4. Kata laluan tidak duduk dalam fail yang masuk git: [Config](config_management.md).

## Format Lain

| Format | Crate | Nota |
|---|---|---|
| JSON | `serde_json` | API, storan |
| TOML | `toml` | tetapan. Tiada `null`: `None` tidak ditulis |
| YAML | `serde-saphyr` | `serde_yaml` sudah ditanda *deprecated* |
| CSV | `csv` | [bab sendiri](csv_manipulation.md) |
| binari | `postcard` | `bincode` tidak lagi diselenggara, dan versi 3.0.0 sengaja tidak compile |

---

# BAB 8: Apabila Derive Tidak Cukup 🔧

Cuba dahulu mengikut susunan ini: attribute, kemudian `try_from`, kemudian modul `with`. `impl Deserialize` dengan `Visitor` sendiri jarang diperlukan.

## Modul `with`

Sistem lama menghantar `"Y"` dan `"T"` sebagai ganti `true` dan `false`:

```rust
use serde::{Deserialize, Serialize};

mod ya_tidak {
    use serde::{Deserialize, Deserializer, Serializer, de::Error};

    pub fn serialize<S: Serializer>(nilai: &bool, s: S) -> Result<S::Ok, S::Error> {
        s.serialize_str(if *nilai { "Y" } else { "T" })
    }

    pub fn deserialize<'de, D: Deserializer<'de>>(d: D) -> Result<bool, D::Error> {
        match String::deserialize(d)?.as_str() {
            "Y" => Ok(true),
            "T" => Ok(false),
            lain => Err(D::Error::custom(format!("{lain:?}, sepatutnya \"Y\" atau \"T\""))),
        }
    }
}

#[derive(Debug, Serialize, Deserialize)]
struct Ahli {
    #[serde(with = "ya_tidak")]
    aktif: bool,
}

fn main() -> Result<(), serde_json::Error> {
    let a: Ahli = serde_json::from_str(r#"{"aktif":"Y"}"#)?;
    println!("{a:?} → {}", serde_json::to_string(&a)?);
    println!("{}", serde_json::from_str::<Ahli>(r#"{"aktif":"ya"}"#).unwrap_err());
    Ok(())
}
```

```text
Ahli { aktif: true } → {"aktif":"Y"}
"ya", sepatutnya "Y" atau "T" at line 1 column 14
```

`with` juga berguna bagi jenis daripada crate lain yang tidak menyokong serde: [Orphan Rule](orphan_rule.md).

> ⚠️ `Option` dengan `with` atau `deserialize_with` menjadi medan **wajib**. Tambah `default` untuk mendapatkan semula tingkah laku biasa.

## `Value`: Bentuk yang Tidak Diketahui

```rust
use serde_json::{Value, json};

fn main() -> Result<(), serde_json::Error> {
    let v: Value = serde_json::from_str(r#"{"pengguna":{"nama":"Siti","tel":["012","013"]}}"#)?;

    println!("{:?}", v.pointer("/pengguna/tel/1").and_then(Value::as_str));
    println!("{}", v["pengguna"]["nama"]); // masih ada tanda petik
    println!("{}", v["penguna"]["nama"]); // salah eja: tiada panic, tiada ralat

    println!("{}", json!({ "ok": true, "jumlah": 2 }));
    Ok(())
}
```

```text
Some("013")
"Siti"
null
{"jumlah":2,"ok":true}
```

`v["penguna"]` memberi `Value::Null`. `get()` memberi `None`, yang lebih jujur. `Value` sesuai apabila bentuknya memang tidak diketahui. Jika anda tahu medannya, tulis struct. Untuk menjelajah `Value` secara rekursif, lihat [Array Techniques](array_techniques.md).

## Meminjam daripada Teks

Medan `&str` boleh menunjuk terus ke dalam JSON, tanpa salinan. Tetapi tidak selalu:

```rust
use serde::Deserialize;
use std::borrow::Cow;

#[derive(Deserialize)]
struct Pinjam<'a> {
    nota: &'a str,
}

#[derive(Deserialize)]
struct Fleksibel<'a> {
    #[serde(borrow)]
    nota: Cow<'a, str>,
}

fn main() {
    for teks in [r#"{"nota":"pagi"}"#, r#"{"nota":"pagi\nesok"}"#] {
        match serde_json::from_str::<Pinjam>(teks) {
            Ok(p) => println!("&str: {:?}", p.nota),
            Err(e) => println!("&str: {e}"),
        }
        let f: Fleksibel = serde_json::from_str(teks).unwrap();
        println!("Cow:  {:?}, dipinjam: {}", f.nota, matches!(f.nota, Cow::Borrowed(_)));
    }
}
```

```text
&str: "pagi"
Cow:  "pagi", dipinjam: true
&str: invalid type: string "pagi\nesok", expected a borrowed string at line 1 column 20
Cow:  "pagi\nesok", dipinjam: false
```

`\n` dalam JSON ialah dua aksara. Dalam memori ia satu. Teks itu tidak wujud di mana-mana untuk dipinjam, jadi `&str` gagal **semasa berjalan**. `Cow` meminjam apabila boleh, dan menyalin apabila perlu. Tanpa `#[serde(borrow)]`, `Cow` sentiasa menyalin.

Mula dengan `String`. Tukar hanya selepas anda mengukur.

---

# 🔬 Di Bawah Tabir

## Apa yang Derive Tulis

`#[derive(Deserialize)]` menulis satu `Visitor`: objek yang tahu cara mengisi struct anda. Dipendekkan:

```text
visit_map  (format memberi objek)              visit_seq  (format memberi senarai)
  kuantiti = kosong                              kuantiti = item pertama
  bagi setiap kunci:                                 tiada? → "invalid length 0"
    "kuantiti" → sudah ada? "duplicate field"
                 belum?     baca u8
    lain       → abaikan   ◄── deny_unknown_fields menukar baris ini
  kosong lagi? → "missing field `kuantiti`"  ◄── default menukar baris ini
```

Tiga misteri selesai:

- `visit_seq` wujud untuk format yang tidak menulis nama medan. Sebab itulah `[3]` diterima sebagai struct.
- `deny_unknown_fields` dan `default` masing-masing menukar **satu** cabang. Salah ejaan melalui kedua-dua cabang itu.
- `Option` ialah kes khas: apabila kosong, ia menjadi `None`. Dengan `deserialize_with`, serde tidak lagi tahu bahawa `None` boleh diterima, jadi medan itu menjadi wajib.

Semua ini dijana semasa compile, bagi setiap jenis dan setiap format. Tiada *reflection* semasa berjalan. Harganya ialah masa compile dan saiz binari.

## Kenapa Sesetengah Ralat Hilang Tempatnya

`tag = "jenis"` mempunyai masalah: tag itu mungkin datang **terakhir**. Serde menyimpan medan lain dalam memori, mencari tag, kemudian mengisi varian daripada simpanan itu. Simpanan itu tidak ingat baris dan lajur:

```rust
use serde::Deserialize;

#[derive(Debug, Deserialize)]
#[serde(tag = "jenis")]
enum Bayaran {
    Kad { bulan: u8 },
}

fn main() {
    for teks in [r#"{"bulan":12,"jenis":"Kad"}"#, r#"{"jenis":"Kad","bulan":"Dis"}"#] {
        match serde_json::from_str::<Bayaran>(teks) {
            Ok(Bayaran::Kad { bulan }) => println!("bulan {bulan}"),
            Err(e) => println!("{e}"),
        }
    }
}
```

```text
bulan 12
invalid type: string "Dis", expected u8
```

Jika enum itu ialah medan dalam struct lain, ada baris dan lajur, tetapi ia menunjuk ke tempat **selepas** objek itu, bukan ke `bulan`. `serde_path_to_error` pun berhenti pada nama medan luar.

`flatten` dan `untagged` juga menyimpan dahulu. Dengan bentuk-bentuk ini, sebut sendiri rekod mana yang gagal.

## Harga `Value`

Kami mengira peruntukan memori semasa membaca 1000 rekod kecil (55 KB, tiga medan, dua daripadanya teks):

| Sasaran | Peruntukan | Jumlah diminta |
|---|---|---|
| `Vec<Value>` di dalam `Value` | 6009 | 716 KB |
| `Vec<struct>` dengan `String` | 2009 | 135 KB |
| `Vec<struct>` dengan `Cow` yang dipinjam | 9 | 111 KB |

`Value` menyimpan **nama medan** sekali lagi bagi setiap rekod. Struct tidak: nama medannya ialah kod.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Jenis di Dalam Terlupa Derive

```rust,compile_fail,E0277
use serde::Serialize;

struct Alamat {
    bandar: String,
}

#[derive(Serialize)]
struct Pekerja {
    nama: String,
    alamat: Alamat,
}

fn main() {
    let p = Pekerja { nama: "Siti".into(), alamat: Alamat { bandar: "Ipoh".into() } };
    println!("{}", serde_json::to_string(&p).unwrap());
}
```

```text
error[E0277]: the trait bound `Alamat: serde::Serialize` is not satisfied
    --> src\main.rs:7:10
     |
   7 | #[derive(Serialize)]
     |          ^^^^^^^^^ unsatisfied trait bound
help: the trait `Serialize` is not implemented for `Alamat`
     = note: for local types consider adding `#[derive(serde::Serialize)]` to your `Alamat` type
     = note: for types from other crates check whether the crate offers a `serde` feature flag
```

**Kenapa:** derive pada `Pekerja` tidak menurun ke `Alamat`.

**Betulkan:** `#[derive(Serialize)]` pada `Alamat`. Jika jenis itu daripada crate lain, cari feature `serde` crate itu: `cargo add uuid --features serde`.

## Ralat 2: Jenis Sasaran Tidak Diketahui

```rust,compile_fail,E0283
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Barang {
    kod: String,
}

fn main() {
    let b = serde_json::from_str(r#"{"kod":"A1"}"#).unwrap();
    println!("{b:?}");
}
```

```text
error[E0283]: type annotations needed
    --> src\main.rs:9:9
     |
   9 |     let b = serde_json::from_str(r#"{"kod":"A1"}"#).unwrap();
     |         ^   --------------------------------------- type must be known at this point
```

**Kenapa:** `Barang` wujud, tetapi tiada baris yang mengatakan anda mahukannya.

**Betulkan:** `let b: Barang = …`.

## Ralat 3: Enum Tanpa Lalai

```rust,compile_fail,E0277
use serde::Deserialize;

#[derive(Debug, Deserialize)]
enum Tahap {
    Rendah,
    Tinggi,
}

#[derive(Debug, Deserialize)]
struct Tetapan {
    #[serde(default)]
    tahap: Tahap,
}

fn main() {
    println!("{:?}", toml::from_str::<Tetapan>(""));
}
```

```text
error[E0277]: the trait bound `Tahap: Default` is not satisfied
  --> src\main.rs:11:5
   |
11 |     #[serde(default)]
   |     ^ the trait `Default` is not implemented for `Tahap`
help: consider annotating `Tahap` with `#[derive(Default)]`
```

**Kenapa:** `#[serde(default)]` memanggil `Default::default()`. Enum tidak mempunyai lalai yang jelas.

**Betulkan:** `#[derive(Default)]` pada `Tahap`, dan `#[default]` pada satu varian. Pilih yang paling **selamat**, bukan yang paling kerap.

## Ralat 4: Varian Tuple dalam Enum Bertag

```rust,compile_fail
use serde::Serialize;

#[derive(Serialize)]
#[serde(tag = "jenis")]
enum Bayaran {
    Tunai,
    Kad(String, u32),
}

fn main() {
    println!("{}", serde_json::to_string(&Bayaran::Kad("4242".into(), 12)).unwrap());
    println!("{}", serde_json::to_string(&Bayaran::Tunai).unwrap());
}
```

```text
error: #[serde(tag = "...")] cannot be used with tuple variants
 --> src\main.rs:7:5
  |
7 |     Kad(String, u32),
  |     ^^^^^^^^^^^^^^^^
```

**Kenapa:** tag duduk di sebelah medan lain dalam objek yang sama. Medan tuple tiada nama, jadi tiada kunci untuknya.

**Betulkan:** beri nama: `Kad { akhir: String, bulan: u32 }`. Atau tambah `content = "data"`.

## Ralat 5: Meminjam daripada Fail

```rust,compile_fail
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Barang<'a> {
    kod: &'a str,
}

fn main() {
    let fail = std::io::Cursor::new(r#"{"kod":"A1"}"#); // berpura-pura menjadi fail
    let b: Barang = serde_json::from_reader(fail).unwrap();
    println!("{b:?}");
}
```

```text
error: implementation of `Deserialize` is not general enough
  --> src\main.rs:10:21
   |
10 |     let b: Barang = serde_json::from_reader(fail).unwrap();
   |                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ implementation of `Deserialize` is not general enough
   = note: `Barang<'_>` must implement `Deserialize<'0>`, for any lifetime `'0`...
   = note: ...but `Barang<'_>` actually implements `Deserialize<'1>`, for some specific lifetime `'1`
```

**Kenapa:** `from_reader` membaca sedikit demi sedikit, dan membuang apa yang sudah dibaca. Tiada teks penuh untuk dipinjam. Fungsi generik yang menulis `T: DeserializeOwned` meminta perkara yang sama: jenis yang tidak meminjam.

**Betulkan:** `kod: String`. Atau baca seluruh fail ke dalam `String` dahulu, kemudian `from_str`.

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …JSON ada komen `//`? | Ralat. JSON tiada komen. TOML ada: `#`. |
| …fail bermula dengan BOM (Notepad lama)? | `serde_json` menolak: `expected value at line 1 column 1`. `toml` menerimanya. |
| …JSON bersarang terlalu dalam? | `recursion limit exceeded`. Had lalai melindungi stack anda. |
| …saya tukar nama medan struct? | Data lama berhenti dibaca. `alias` dengan nama lama membaikinya. Pembaca lama bagi data **baharu** masih rosak. |
| …saya tambah medan baharu? | Rekod lama gagal dengan `missing field`. Beri `Option` atau `default`. |
| …versi lama membaca rekod baharu, kemudian menyimpannya? | Medan baharu **hilang**. Bertolak ansur bukan bermakna memelihara. |
| …tag tidak dikenali? | ``unknown variant `Z`, expected `A` ``, melainkan ada `#[serde(other)]`. |
| …saya perlukan `Serialize` dan `try_from`? | Derive kedua-duanya. `into = "Mentah"` hanya perlu jika bentuk keluar berbeza daripada struct anda, dan jenis itu mesti `Clone`. |

---

# 🏗️ Makmal: Kaunter Kedai

Sebuah kedai membaca `tetapan.toml`, menerima pesanan JSON, dan menjawab dengan JSON. Kod ini compile, tiada amaran, dan menerima semua data yang betul. Ia juga menerima banyak data yang salah.

## Kod Permulaan

`cargo new kedai`, kemudian:

```bash
cargo add serde --features derive
cargo add serde_json toml
```

`src/main.rs`:

```rust
//! Kedai: tetapan TOML masuk, pesanan JSON masuk, jawapan JSON keluar.

use serde::{Deserialize, Serialize};

// ─── tetapan.toml ─────────────────────────────────────────────

#[derive(Debug, Default, Deserialize)]
#[serde(default)]
struct Tetapan {
    port: u16,
    had_mb: u32,
}

fn baca_tetapan(teks: &str) -> Result<Tetapan, String> {
    toml::from_str(teks).map_err(|e| e.to_string())
}

// ─── Pesanan daripada pelayar ─────────────────────────────────

#[derive(Debug, Serialize, Deserialize)]
struct Pesanan {
    kuantiti: u32,
    bayaran: Bayaran,
}

/// "tunai", "kad" (dengan no_akhir), atau "fpx" (dengan bank)
#[derive(Debug, Serialize, Deserialize)]
struct Bayaran {
    jenis: String,
    no_akhir: Option<String>,
    bank: Option<String>,
}

fn terima(teks: &str) -> Result<Pesanan, String> {
    serde_json::from_str(teks).map_err(|e| e.to_string())
}

// ─── Pengguna: disimpan, dan ditunjukkan ──────────────────────

#[derive(Debug, Serialize, Deserialize)]
struct Pengguna {
    nama: String,
    hash: String,
    peranan: Peranan,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Peranan {
    Pelanggan,
    Admin,
}

/// Rekod untuk storan kita sendiri.
fn simpan(p: &Pengguna) -> Result<String, String> {
    serde_json::to_string(p).map_err(|e| e.to_string())
}

fn muat(teks: &str) -> Result<Pengguna, String> {
    serde_json::from_str(teks).map_err(|e| e.to_string())
}

/// Jawapan kepada pelayar.
fn jawab(p: &Pengguna) -> Result<String, String> {
    serde_json::to_string(p).map_err(|e| e.to_string())
}

// ─── Pemeriksa: jangan ubah ───────────────────────────────────

fn ditolak<T>(hasil: Result<T, String>, sebut: &str) -> bool {
    hasil.is_err_and(|e| e.contains(sebut))
}

/// Dibaca, ditulis semula, dan masih sama?
fn pusing_balik(teks: &str) -> bool {
    let Ok(pesanan) = terima(teks) else { return false };
    let keluar = serde_json::to_value(&pesanan).ok();
    keluar.is_some() && keluar == serde_json::from_str(teks).ok()
}

fn main() {
    let ejaan = baca_tetapan("port = 9000\nhad_mbb = 50");
    let separuh = baca_tetapan("had_mb = 50");

    let tunai = r#"{"kuantiti":2,"bayaran":{"jenis":"tunai"}}"#;
    let kad = r#"{"kuantiti":1,"bayaran":{"jenis":"kad","no_akhir":"4242"}}"#;
    let fpx = r#"{"kuantiti":99,"bayaran":{"jenis":"fpx","bank":"Bank Contoh"}}"#;
    let sah = [tunai, kad, fpx].iter().all(|p| pusing_balik(p));
    let kad_kosong = terima(&kad.replace(r#","no_akhir":"4242""#, ""));
    let beli = |n: u32| terima(&tunai.replace(":2,", &format!(":{n},")));
    let bitcoin = terima(&tunai.replace("tunai", "bitcoin"));

    let siti = r#"{"nama":"Siti","hash":"$argon2id$x","peranan":"admin"}"#;
    let bocor = muat(siti).and_then(|p| jawab(&p)).map_or(true, |j| j.contains("hash") || j.contains("argon"));
    let dikenali = muat(siti).and_then(|p| jawab(&p)).is_ok_and(|j| j.contains("Siti") && j.contains("admin"));
    let kekal = muat(siti).and_then(|p| simpan(&p)).is_ok_and(|s| s.contains("$argon2id$x"));

    let lama = muat(r#"{"nama":"Ali","hash":"h"}"#);
    let baharu = muat(r#"{"nama":"Ali","hash":"h","peranan":"pelanggan","telefon":"012"}"#);

    let semakan = [
        ("tetapan: ejaan salah ditolak", ditolak(ejaan, "had_mbb")),
        ("tetapan: medan yang tiada mendapat lalai kedai", separuh.is_ok_and(|t| t.port == 8080 && t.had_mb == 50)),
        ("bayaran: kad mesti ada nombor", sah && ditolak(kad_kosong, "no_akhir") && ditolak(bitcoin, "bitcoin")),
        ("kuantiti: 1 hingga 99", beli(1).is_ok() && beli(99).is_ok() && beli(0).is_err() && beli(100).is_err()),
        ("hash disimpan, tetapi tidak dihantar", kekal && dikenali && !bocor),
        ("rekod lama dan baharu masih dibaca", baharu.is_ok() && lama.is_ok_and(|p| matches!(p.peranan, Peranan::Pelanggan))),
    ];
    for (nama, lulus) in &semakan {
        println!("[{}] {nama}", if *lulus { "x" } else { " " });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, l)| *l).count(), semakan.len());
}
```

```text
[ ] tetapan: ejaan salah ditolak
[ ] tetapan: medan yang tiada mendapat lalai kedai
[ ] bayaran: kad mesti ada nombor
[ ] kuantiti: 1 hingga 99
[ ] hash disimpan, tetapi tidak dihantar
[ ] rekod lama dan baharu masih dibaca
0/6 lulus
```

## Tugasan

Ubah jenis, attribute dan `jawab()`, dan tambah `impl` atau jenis baharu jika perlu. Jangan ubah pemeriksa. Semakan boleh diselesaikan dalam mana-mana susunan.

1. **Ejaan salah.** `had_mbb` mesti menjadi ralat.
2. **Lalai kedai.** Medan yang tiada mendapat port 8080 dan had 5 MB, bukan 0.
3. **Bayaran.** Kad tanpa `no_akhir`, dan jenis yang tidak dikenali, mesti ditolak. JSON yang sah mesti keluar **sama** seperti ia masuk.
4. **Kuantiti.** 1 hingga 99 sahaja.
5. **Hash.** `simpan` mesti mengekalkannya. `jawab` mesti tidak menghantarnya.
6. **Rekod lama dan baharu.** Rekod tanpa `peranan` ialah pelanggan. Rekod dengan medan yang belum anda kenal masih dibaca.

<details>
<summary>💡 Petunjuk 1: bayaran</summary>

`skip_serializing_if = "Option::is_none"` membaiki JSON yang keluar. Adakah ia menolak kad tanpa nombor? Fikirkan jenis yang **tidak boleh** mewakili kad tanpa nombor. [Bab 4](#bab-4-enum--salah-satu-daripada-ini-).
</details>

<details>
<summary>💡 Petunjuk 2: hash</summary>

`#[serde(skip)]` dan `#[serde(skip_serializing)]` kedua-duanya gagal, kerana `simpan` dan `jawab` menggunakan struct yang sama.
</details>

<details>
<summary>💡 Petunjuk 3: tugasan 1 dan 6 kelihatan bercanggah</summary>

Siapa yang menulis setiap fail itu? [Jadual Bab 2](#bila-perlu-ketat).
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara `use serde::…` dan pemeriksa:

```rust,ignore
// ─── tetapan.toml ─────────────────────────────────────────────

#[derive(Debug, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct Tetapan {
    port: u16,
    had_mb: u32,
}

/// Nilai lalai kedai. `derive(Default)` akan memberi port 0.
impl Default for Tetapan {
    fn default() -> Self {
        Tetapan { port: 8080, had_mb: 5 }
    }
}

fn baca_tetapan(teks: &str) -> Result<Tetapan, String> {
    toml::from_str(teks).map_err(|e| e.to_string())
}

// ─── Pesanan daripada pelayar ─────────────────────────────────

#[derive(Debug, Serialize, Deserialize)]
struct Pesanan {
    kuantiti: Kuantiti,
    bayaran: Bayaran,
}

/// 1 hingga 99. Satu-satunya jalan masuk daripada JSON ialah `try_from`.
#[derive(Debug, Serialize, Deserialize)]
#[serde(try_from = "u32")]
struct Kuantiti(u32);

impl TryFrom<u32> for Kuantiti {
    type Error = String;

    fn try_from(n: u32) -> Result<Self, String> {
        match n {
            1..=99 => Ok(Kuantiti(n)),
            _ => Err(format!("kuantiti {n}, sepatutnya 1 hingga 99")),
        }
    }
}

/// Setiap cara bayaran membawa medannya sendiri. `Kad` tanpa nombor tidak wujud.
#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "jenis", rename_all = "snake_case")]
enum Bayaran {
    Tunai,
    Kad { no_akhir: String },
    Fpx { bank: String },
}

fn terima(teks: &str) -> Result<Pesanan, String> {
    serde_json::from_str(teks).map_err(|e| e.to_string())
}

// ─── Pengguna: disimpan, dan ditunjukkan ──────────────────────

/// Bentuk dalam storan. Tiada `deny_unknown_fields`: versi baharu mungkin menambah medan.
#[derive(Debug, Serialize, Deserialize)]
struct Pengguna {
    nama: String,
    hash: String,
    #[serde(default)]
    peranan: Peranan,
}

#[derive(Debug, Default, Clone, Copy, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Peranan {
    #[default] // rekod lama mendapat kuasa yang paling sedikit
    Pelanggan,
    Admin,
}

/// Bentuk untuk pelayar. `hash` tiada di sini, jadi `jawab` tidak boleh menghantarnya.
#[derive(Debug, Serialize)]
struct PenggunaAwam<'a> {
    nama: &'a str,
    peranan: Peranan,
}

/// Rekod untuk storan kita sendiri.
fn simpan(p: &Pengguna) -> Result<String, String> {
    serde_json::to_string(p).map_err(|e| e.to_string())
}

fn muat(teks: &str) -> Result<Pengguna, String> {
    serde_json::from_str(teks).map_err(|e| e.to_string())
}

/// Jawapan kepada pelayar.
fn jawab(p: &Pengguna) -> Result<String, String> {
    let awam = PenggunaAwam { nama: &p.nama, peranan: p.peranan };
    serde_json::to_string(&awam).map_err(|e| e.to_string())
}
```

```text
[x] tetapan: ejaan salah ditolak
[x] tetapan: medan yang tiada mendapat lalai kedai
[x] bayaran: kad mesti ada nombor
[x] kuantiti: 1 hingga 99
[x] hash disimpan, tetapi tidak dihantar
[x] rekod lama dan baharu masih dibaca
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Tiada satu pun `if` untuk menyemak bayaran.** Jenisnya melakukannya. Hanya `Kuantiti` memerlukan kod, kerana "1 hingga 99" bukan sesuatu yang `u32` tahu.
- **Peranan lalai ialah `Pelanggan`.** Jika lalainya `Admin`, setiap rekod lama mendapat kuasa penuh, dan pemeriksa anda mungkin tidak bertanya.
- **`{"jenis":"tunai","no_akhir":"4242"}` masih diterima**, dan nombornya dibuang. `deny_unknown_fields` pada `Bayaran` sahaja **tidak** cukup: serde tidak menyemak kunci lain bagi varian tanpa medan. Tulis juga varian itu sebagai `Tunai {}`. JSON-nya tetap sama.
- **Bertolak ansur, tetapi pelupa.** `muat` kemudian `simpan` pada rekod baharu membuang `telefon`. Cabaran 1 membaikinya.

## 🏆 Cabaran

1. Pelihara medan yang tidak dikenali dalam `Pengguna`, supaya `muat` kemudian `simpan` tidak membuang apa-apa. (`flatten`)
2. Tambah `#[serde(tag = "versi")]` pada rekod storan, dengan `V1` dan `V2`, dan satu `From<V1> for V2`.
3. Buat `terima` menyebut laluan medan yang salah, seperti `bayaran.no_akhir`. Apa yang berlaku apabila enum itu bertag?
4. Baca `tetapan.toml` daripada cakera. Ralat mesti menyebut nama fail, dan fail yang tiada mesti dibezakan daripada fail yang rosak.
5. Tulis satu ujian yang membaca, menulis dan membaca semula setiap varian `Bayaran`.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Tambah satu medan pada `Pengguna`, dengan `use std::collections::BTreeMap;`:

```rust,ignore
#[derive(Debug, Serialize, Deserialize)]
struct Pengguna {
    nama: String,
    hash: String,
    #[serde(default)]
    peranan: Peranan,
    /// Medan yang belum dikenali. Disimpan semula, tidak pernah dihantar.
    #[serde(flatten)]
    lain: BTreeMap<String, serde_json::Value>,
}
```

```rust,ignore
    #[test]
    fn medan_asing_kekal_dalam_storan_sahaja() {
        let p = muat(r#"{"nama":"Ali","hash":"h","peranan":"pelanggan","telefon":"012"}"#).unwrap();
        assert!(simpan(&p).unwrap().contains(r#""telefon":"012""#));
        assert!(!jawab(&p).unwrap().contains("telefon"));
    }
```

`jawab` tidak perlu disentuh. `PenggunaAwam` memilih medannya sendiri, jadi `telefon` tidak bocor. Jika `jawab` masih menghantar `Pengguna` terus, `flatten` akan menghantar **semua** yang tidak dikenali kepada pelayar.

</details>

<details><summary>Jawapan 2</summary>

Andaikan V2 menambah `aktif`, yang wajib. Kod lain hanya melihat bentuk terbaharu, iaitu `Pengguna`:

```rust,ignore
#[derive(Serialize, Deserialize)]
#[serde(tag = "versi")]
enum Rekod {
    V1(PenggunaV1),
    V2(Pengguna),
}

#[derive(Serialize, Deserialize)]
struct PenggunaV1 {
    nama: String,
    hash: String,
    #[serde(default)]
    peranan: Peranan,
}

/// Versi 2.
#[derive(Debug, Clone, Serialize, Deserialize)]
struct Pengguna {
    nama: String,
    hash: String,
    peranan: Peranan,
    aktif: bool,
}

impl From<PenggunaV1> for Pengguna {
    fn from(l: PenggunaV1) -> Self {
        Pengguna { nama: l.nama, hash: l.hash, peranan: l.peranan, aktif: true }
    }
}

fn simpan(p: &Pengguna) -> Result<String, String> {
    serde_json::to_string(&Rekod::V2(p.clone())).map_err(|e| e.to_string())
}

fn muat(teks: &str) -> Result<Pengguna, String> {
    let mut nilai: serde_json::Value = serde_json::from_str(teks).map_err(|e| e.to_string())?;
    if let Some(medan) = nilai.as_object_mut() {
        medan.entry("versi").or_insert("V1".into()); // ditulis sebelum versi wujud
    }
    match serde_json::from_value(nilai).map_err(|e| e.to_string())? {
        Rekod::V1(lama) => Ok(lama.into()),
        Rekod::V2(p) => Ok(p),
    }
}
```

Dua baris dengan `entry` itu mudah terlupa. Tanpanya, setiap rekod yang sudah ada dalam storan ditolak dengan `missing field versi`, kerana ia ditulis sebelum tag itu wujud. Pemeriksa kekal 6/6.

`muat` menerima V1 dan V2, tetapi `simpan` hanya menulis V2. Rekod lama bertukar sendiri kali seterusnya ia disimpan. `V3` nanti memerlukan satu `From<Pengguna…>` lagi, bukan `if` di seluruh program.

</details>

<details><summary>Jawapan 3</summary>

`cargo add serde_path_to_error`, kemudian:

```rust,ignore
fn terima(teks: &str) -> Result<Pesanan, String> {
    let mut d = serde_json::Deserializer::from_str(teks);
    let pesanan = serde_path_to_error::deserialize(&mut d).map_err(|e| e.to_string())?;
    d.end().map_err(|e| e.to_string())?;
    Ok(pesanan)
}
```

Dengan `{"kuantiti":1,"bayaran":{"jenis":"kad","no_akhir":4242}}` (nombor, bukan teks), hasilnya mengecewakan:

```text
bayaran: invalid type: integer `4242`, expected a string at line 1 column 56
```

Laluan berhenti di `bayaran`. Untuk mencari tag, serde menyimpan seluruh objek itu dahulu, dan membacanya semula di luar pandangan `serde_path_to_error`. Medan mana yang salah? Tiada siapa menyebutnya.

Baca melalui struct biasa, dan tukar kepada enum selepas itu. JSON yang **keluar** masih mengikut `tag`:

```rust,ignore
#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "jenis", rename_all = "snake_case", try_from = "BayaranMentah")]
enum Bayaran {
    Tunai,
    Kad { no_akhir: String },
    Fpx { bank: String },
}

#[derive(Deserialize)]
struct BayaranMentah {
    jenis: String,
    no_akhir: Option<String>,
    bank: Option<String>,
}

impl TryFrom<BayaranMentah> for Bayaran {
    type Error = String;

    fn try_from(b: BayaranMentah) -> Result<Self, String> {
        match b.jenis.as_str() {
            "tunai" => Ok(Bayaran::Tunai),
            "kad" => Ok(Bayaran::Kad { no_akhir: b.no_akhir.ok_or("kad memerlukan no_akhir")? }),
            "fpx" => Ok(Bayaran::Fpx { bank: b.bank.ok_or("fpx memerlukan bank")? }),
            lain => Err(format!("jenis bayaran tidak dikenali: {lain:?}")),
        }
    }
}
```

```text
bayaran.no_akhir: invalid type: integer `4242`, expected a string at line 1 column 54
bayaran: kad memerlukan no_akhir at line 1 column 40
```

Medan yang **tiada** masih dilaporkan pada induknya: tiada tempat dalam JSON untuk ditunjuk. Sebab itu mesejnya menyebut `no_akhir` sendiri.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
use std::{fmt, fs, io, path::{Path, PathBuf}};

#[derive(Debug)]
enum RalatTetapan {
    Tiada(PathBuf),
    Baca(PathBuf, io::Error), // ada, tetapi tidak boleh dibaca: kebenaran, bukan UTF-8, folder
    Rosak(PathBuf, String),
}

impl fmt::Display for RalatTetapan {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            RalatTetapan::Tiada(p) => write!(f, "{} tiada", p.display()),
            RalatTetapan::Baca(p, e) => write!(f, "{} tidak boleh dibaca: {e}", p.display()),
            RalatTetapan::Rosak(p, e) => write!(f, "{} rosak:\n{e}", p.display()),
        }
    }
}

fn baca_fail(laluan: &Path) -> Result<Tetapan, RalatTetapan> {
    let teks = fs::read_to_string(laluan).map_err(|e| match e.kind() {
        io::ErrorKind::NotFound => RalatTetapan::Tiada(laluan.into()),
        _ => RalatTetapan::Baca(laluan.into(), e),
    })?;
    baca_tetapan(&teks).map_err(|e| RalatTetapan::Rosak(laluan.into(), e))
}
```

Kini pemanggil boleh memilih. Satu dasar yang munasabah: fail yang tiada mendapat lalai kedai, dan yang lain menghentikan program.

```rust,ignore
let tetapan = match baca_fail(Path::new("tetapan.toml")) {
    Err(RalatTetapan::Tiada(p)) => {
        eprintln!("{} tiada, lalai digunakan", p.display());
        Tetapan::default()
    }
    lain => lain.map_err(|e| e.to_string())?,
};
```

Jangan gabungkan kedua-duanya. Fail yang rosak bermakna seseorang **cuba** menetapkan sesuatu, dan lalai akan menyembunyikan kesilapannya.

</details>

<details><summary>Jawapan 5</summary>

Tambah `PartialEq` pada derive `Bayaran`, kemudian:

```rust,ignore
    #[test]
    fn setiap_bayaran_pusing_balik() {
        let kes = [
            (r#"{"jenis":"tunai"}"#, Bayaran::Tunai),
            (r#"{"jenis":"kad","no_akhir":"4242"}"#, Bayaran::Kad { no_akhir: "4242".into() }),
            (r#"{"jenis":"fpx","bank":"Bank Contoh"}"#, Bayaran::Fpx { bank: "Bank Contoh".into() }),
        ];
        for (teks, jangkaan) in kes {
            // Varian baharu tidak compile di sini. Tambah ia dalam `kes` juga.
            match &jangkaan {
                Bayaran::Tunai | Bayaran::Kad { .. } | Bayaran::Fpx { .. } => {}
            }
            let dibaca: Bayaran = serde_json::from_str(teks).unwrap();
            assert_eq!(dibaca, jangkaan);
            let ditulis = serde_json::to_string(&dibaca).unwrap();
            assert_eq!(ditulis, teks);
            assert_eq!(serde_json::from_str::<Bayaran>(&ditulis).unwrap(), jangkaan);
        }
    }
```

Teks JSON ditulis dengan tangan, dan itu bahagian yang penting. Ujian yang hanya menulis kemudian membaca semula tetap lulus jika anda menukar `rename_all`: kedua-dua arah bertukar bersama, sedangkan JSON pelanggan tidak.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `tetapan.toml` ditulis oleh pentadbir. Apakah gabungan yang paling selamat?

- A) `#[serde(default)]`  B) semua medan `Option`  C) `#[serde(default, deny_unknown_fields)]`  D) baca sebagai `toml::Table`

<details><summary>Jawapan</summary>

**C.** Medan yang tiada mendapat lalai, dan salah ejaan menjadi ralat. A dan B menyembunyikan salah ejaan. D memindahkan semua semakan kepada anda.
</details>

**2. Ramal output.**

```rust,ignore
#[derive(Serialize)]
#[serde(tag = "jenis", rename_all = "snake_case")]
enum E { BayarTunai, BayarKad { no_akhir: u16 } }

println!("{}", serde_json::to_string(&E::BayarKad { no_akhir: 42 }).unwrap());
```

<details><summary>Jawapan</summary>

`{"jenis":"bayar_kad","no_akhir":42}`. `rename_all` menukar nama varian. Nama medan kebetulan sudah `snake_case`.
</details>

**3. Cari bug.** `let t: Tetapan = toml::from_str(&teks).unwrap_or_default();`

<details><summary>Jawapan</summary>

Satu tanda petik yang tertinggal, dan **semua** tetapan kembali kepada lalai, tanpa ralat. Berhenti dengan mesej, atau kekalkan tetapan lama yang sah.
</details>

**4. Betulkan.** Rakan niaga menambah medan pada API mereka, dan program anda berhenti dengan `unknown field`.

<details><summary>Jawapan</summary>

Buang `deny_unknown_fields` daripada struct itu. Ia untuk data yang ditulis oleh manusia dan disemak oleh anda, bukan untuk API yang berkembang tanpa anda.
</details>

**5. Terangkan.** Kenapa umur 300 boleh "berjaya" dengan enum `untagged`?

<details><summary>Jawapan</summary>

Varian yang mempunyai `umur: u8` gagal. Serde mencuba varian seterusnya, yang tidak menyebut `umur`, dan kunci asing diabaikan.
</details>

**6. Senario.** Rakan anda menambah `#[derive(Serialize)]` pada struct `Pengguna` dari pangkalan data, dan menghantarnya terus sebagai jawapan API. "Hash-nya sudah ditanda `skip`." Apa jawapan anda?

<details><summary>Jawapan</summary>

Hari ini ia selamat. Medan rahsia yang ditambah bulan depan akan keluar melainkan seseorang ingat untuk menandanya. Dengan jenis jawapan yang berasingan, medan baharu tidak keluar sehingga seseorang memilihnya.
</details>

---

# 📌 Intipati

- Serde menyemak apa yang jenis anda tulis, dan tidak lebih. `Ok` bukan bermakna betul.
- `Option` dan `default` menyembunyikan salah ejaan. `deny_unknown_fields` mendedahkannya.
- Ketat untuk tetapan yang ditulis manusia. Bertolak ansur untuk API orang lain dan rekod sendiri.
- "Salah satu daripada" ialah enum dengan `tag`, bukan struct yang penuh dengan `Option`.
- Peraturan perniagaan tinggal dalam jenis, melalui `try_from`.
- Bentuk storan dan bentuk jawapan ialah dua jenis.
- Lalai mesti pilihan yang paling selamat.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [CSV](csv_manipulation.md) | **Seterusnya:** `serde` yang sama, untuk jadual |
| [Config](config_management.md) | `.env`, rahsia, dan lapisan tetapan |
| [Null vs Rust](null_vs_rust.md#json-tiada-atau-null) | PATCH: "tiada" berbanding `null` |
| [Type Conversions](type_conversions.md) | `TryFrom` dan medan peribadi |
| [axum](axum_guide.md) | `Json<T>` dan kod status bagi ralatnya |
| [Derive Guide](derive_guide.md) | derive lain |

---

# 📋 Rujukan Pantas: Serde

| Mahu | Tulis |
|---|---|
| teks → struct | `serde_json::from_str::<T>(&teks)?` |
| struct → teks | `serde_json::to_string(&t)?` |
| TOML → struct | `toml::from_str::<T>(&teks)?` |
| `namaPenuh` dalam JSON | `#[serde(rename_all = "camelCase")]` |
| sama, di dalam varian enum | `#[serde(rename_all_fields = "camelCase")]` |
| terima nama lama | `#[serde(alias = "nama_lama")]` |
| medan boleh tiada | `Option<T>`, atau `#[serde(default)]` |
| lalai sendiri | `#[serde(default = "fungsi")]`, atau `impl Default` pada struct |
| tolak kunci asing | `#[serde(deny_unknown_fields)]` |
| jangan tulis `None` | `#[serde(skip_serializing_if = "Option::is_none")]` |
| enum dalam API | `#[serde(tag = "jenis", rename_all = "snake_case")]` |
| varian yang belum dikenali | `#[serde(other)]` |
| semak nilai | `#[serde(try_from = "Mentah")]` |
| format ganjil | `#[serde(with = "modul")]` |
| kunci yang tinggal | `#[serde(flatten)] lain: BTreeMap<String, Value>` |
| laluan ralat | `serde_path_to_error::deserialize(&mut d)?`, kemudian `d.end()?` |

---

*Pentadbir menaip `had_mbb` sekali lagi. Kali ini pelayan enggan naik, dan menunjuk tepat ke huruf itu. Dia memadam satu `b`.* 🦀
