# 🕗 DateTime & Timezone: Hari Ini, di Mana?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Serde (JSON/TOML)](serde.md)
>
> 🎯 **Anda akan boleh:**
> - pilih antara `DateTime<Utc>`, `NaiveDate` dan masa dinding
> - kira julat satu hari di zon pengguna
> - baca tarikh daripada borang tanpa menerima tahun 26
> - tambah bulan dan kira umur dengan betul
> - kendalikan jam yang dilangkau dan jam yang berulang
> - simpan tarikh dalam JSON dan MySQL
> - tulis fungsi tarikh yang boleh diuji
> - baca dan betulkan 5 ralat `chrono`
>
> ➡️ **Seterusnya:** [Currency Handling](currency_handling_rust.md) · 🔗 **Berkaitan:** [Serde (JSON/TOML)](serde.md), [Audit Trail & Logging](audit_trail_logging.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi tarikh, masa dan zon waktu dengan `chrono`.
> Mengukur berapa lama kod berjalan (`Instant`) → [Benchmarking](benchmarking.md). Tarikh luput token → [Session](session_management.md). `with` dan `try_from` → [Serde](serde.md). Simpan ke pangkalan data → [CRUD](crud.md).
>
> Output daripada rustc 1.100.1, edition 2024, `chrono` 0.4 dan `chrono-tz` 0.10. Contoh menggunakan tarikh tetap, bukan `Utc::now()`, supaya output anda sama. Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: Jualan Jam 1 Pagi

Kedai 24 jam menutup akaunnya setiap malam. Laporan 16 Januari kekurangan tiga jualan. Laporan 15 Januari terlebih tiga. Jumlah bulanan betul, jadi tiada siapa perasan sehingga juruaudit bertanya.

```rust
use chrono::{DateTime, Utc};
use chrono_tz::Asia::Kuala_Lumpur;

fn main() {
    // Disimpan sebagai UTC, seperti yang disarankan semua orang
    let jualan: DateTime<Utc> = "2026-01-15T17:30:00Z".parse().unwrap();

    println!("pelayan kata: {}", jualan.date_naive());
    println!("juruwang kata: {}", jualan.with_timezone(&Kuala_Lumpur).date_naive());
}
```

```text
pelayan kata: 2026-01-15
juruwang kata: 2026-01-16
```

Satu jualan. Satu saat. **Dua tarikh.** Kedua-duanya betul.

`17:30` di UTC ialah `01:30` esoknya di Kuala Lumpur. Setiap jualan antara tengah malam dan 8 pagi masuk ke hari yang salah.

Soalan "hari ini hari apa?" tidak lengkap. Soalan penuhnya ialah **"hari ini hari apa, _di mana_?"** Jenis `chrono` memaksa anda menjawabnya. Bab ini mengajar cara memilih jenis yang betul.

> 🐘 **Dari PHP:** `date('Y-m-d')` mengambil zon daripada `php.ini`, tanpa bertanya. Dalam Rust, zon itu mesti ditulis.

## 🤔 Fikir Dulu

1. Langganan bermula 31 Januari. Bil seterusnya bila? Yang selepas itu?
2. Adakah "24 jam dari sekarang" sama dengan "esok pada jam yang sama"?
3. Pengguna menaip `15/01/26`, dan anda membacanya dengan `%d/%m/%Y`. Tahun berapa?

<details>
<summary>💡 Jawapan</summary>

1. 28 Februari, kemudian **31** Mac. Jika anda mengira dari 28 Februari, anda mendapat 28 Mac. [Bab 5](#bulan-tidak-sama-panjang).
2. Tidak, di negara yang melaraskan jam. [Bab 6](#bab-6-apabila-jam-melompat-).
3. Tahun **26**. Tiada ralat. [Bab 3](#tahun-26).
</details>

## 🗺️ Visual: Satu Saat, Banyak Dinding

```text
                          satu saat
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
   New York              UTC                   Kuala Lumpur
   15 Jan 12:30          15 Jan 17:30          16 Jan 01:30
        └──────── DateTime<Utc> menyimpan INI ──────┘
                 dinding ialah cara memaparkannya

   "16 Januari" sahaja  ──►  NaiveDate: kotak dalam kalendar, tiada saat
```

## 📌 Analogi: Gol di Televisyen

| Siaran bola | `chrono` |
|---|---|
| Gol itu berlaku **sekali** | `DateTime<Utc>` |
| Jam dinding penonton menunjukkan masa berbeza | `with_timezone(&zon)` |
| "Gol jam 3" tanpa menyebut negara | `NaiveDateTime` |
| "Perlawanan akhir pada 19 Julai" dalam kalendar | `NaiveDate` |
| "Mesyuarat setiap Isnin, 9 pagi, di pejabat New York" | `NaiveDateTime` **dan** `Tz` |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Jenis mana? |
| 2 | Bila hari ini bermula dan berakhir? |
| 3 | Bagaimana membaca tarikh daripada manusia? |
| 4 | Bagaimana memaparkannya? |
| 5 | Bagaimana menambah hari, bulan dan umur? |
| 6 | Apa berlaku apabila jam melompat? |
| 7 | Bagaimana menyimpannya dalam JSON dan pangkalan data? |

---

# BAB 1: Pilih Jenis Dahulu 🧭

```bash
cargo add chrono --features serde
cargo add chrono-tz
```

| Soalan | Contoh | Jenis |
|---|---|---|
| **Bila** ia berlaku? | log, bayaran, log masuk, token luput | `DateTime<Utc>` |
| **Tarikh** apa dalam kalendar? | hari lahir, cuti umum, tarikh tamat kad | `NaiveDate` |
| Jam berapa **di dinding** tempat itu, pada masa depan? | mesyuarat, tempahan, jadual bas | `NaiveDateTime` dan `Tz` |
| Paparkan kepada orang di suatu tempat | "16 Jan, 1:30 pagi" | `DateTime<Tz>`, dibuat semasa memaparkan |

`Naive` bermaksud "tidak tahu zon". Itu bukan kecacatan. Hari lahir memang tiada zon.

```rust
use chrono::{DateTime, Datelike, NaiveDate, TimeZone, Timelike, Utc};
use chrono_tz::Asia::Kuala_Lumpur;

fn main() {
    let lahir = NaiveDate::from_ymd_opt(1990, 6, 15).unwrap();
    println!("{lahir}, {:?}", lahir.weekday());

    // Tarikh yang tidak wujud → None, bukan 1 Mac
    println!("{:?}", NaiveDate::from_ymd_opt(2025, 2, 29));

    let di_kl = Kuala_Lumpur.with_ymd_and_hms(2026, 1, 16, 1, 30, 0).unwrap();
    let utc: DateTime<Utc> = di_kl.to_utc();
    println!("{di_kl}");
    println!("{utc}");
    println!("sama? {}", di_kl == utc); // saat yang sama
    println!("jam {} lawan jam {}", di_kl.hour(), utc.hour());
}
```

```text
1990-06-15, Fri
None
2026-01-16 01:30:00 +08
2026-01-15 17:30:00 UTC
sama? true
jam 1 lawan jam 17
```

`==` dan `<` membandingkan **saat**, bukan apa yang ada di dinding. `NaiveDateTime` tidak boleh dibandingkan dengan `DateTime`: [pengkompil menolaknya](#ralat-3-membandingkan-naif-dengan-berzon).

Sekarang ialah `Utc::now()`. Panggil sekali di tepi program, dan hantar nilainya ke dalam:

```rust
use chrono::{DateTime, TimeDelta, Utc};

fn token_sah(tamat: DateTime<Utc>, sekarang: DateTime<Utc>) -> bool {
    sekarang < tamat
}

fn main() {
    let sekarang: DateTime<Utc> = "2026-01-15T09:00:00Z".parse().unwrap(); // sebenar: Utc::now()
    let tamat = sekarang + TimeDelta::minutes(30);
    println!("{}", token_sah(tamat, sekarang));
    println!("{}", token_sah(tamat, sekarang + TimeDelta::minutes(30)));
}
```

```text
true
false
```

Fungsi yang memanggil `Utc::now()` di dalamnya hanya boleh diuji pada hari ini.

---

# BAB 2: Hari Ini, di Mana? 🌏

## `Local` Bergantung pada Mesin

`Local::now()` menggunakan zon **komputer yang menjalankan program**. Pada laptop anda, Kuala Lumpur. Pada pelayan atau dalam Docker, biasanya UTC. Kod yang sama, tarikh yang berbeza.

Dalam program pelayan, namakan zonnya: `Asia::Kuala_Lumpur`, atau baca `"Asia/Kuala_Lumpur"` daripada tetapan dengan `.parse::<chrono_tz::Tz>()`. Singkatan seperti `"MYT"` tidak diterima.

## Julat Sehari untuk Pangkalan Data

"Semua jualan pada 16 Januari" ialah soalan tentang satu **julat saat**:

```rust
use chrono::{DateTime, Days, NaiveDate, NaiveTime, Utc};
use chrono_tz::{Asia::Kuala_Lumpur, Tz};

fn awal_hari(tarikh: NaiveDate, zon: Tz) -> DateTime<Utc> {
    tarikh.and_time(NaiveTime::MIN).and_local_timezone(zon).unwrap().to_utc()
}

fn main() {
    let tarikh = NaiveDate::from_ymd_opt(2026, 1, 16).unwrap();
    let mula = awal_hari(tarikh, Kuala_Lumpur);
    let tamat = awal_hari(tarikh + Days::new(1), Kuala_Lumpur);

    println!("WHERE masa >= '{mula}' AND masa < '{tamat}'");
    let jualan: DateTime<Utc> = "2026-01-15T17:30:00Z".parse().unwrap();
    println!("{}", (mula..tamat).contains(&jualan));
}
```

```text
WHERE masa >= '2026-01-15 16:00:00 UTC' AND masa < '2026-01-16 16:00:00 UTC'
true
```

- **`< esok`, bukan `<= 23:59:59`.** Jualan pada `23:59:59.4` hilang daripada kedua-dua hari dengan cara kedua.
- `.unwrap()` di sini selamat untuk Kuala Lumpur pada masa kini. Sesetengah negara melompat jam **tepat tengah malam**: [Bab 6](#bab-6-apabila-jam-melompat-).

## Malaysia Tidak Selalu +08:00

```rust
use chrono::TimeZone;
use chrono_tz::Asia::Kuala_Lumpur;

fn main() {
    println!("{}", Kuala_Lumpur.with_ymd_and_hms(1975, 6, 1, 8, 0, 0).unwrap());
    println!("{}", Kuala_Lumpur.with_ymd_and_hms(1982, 1, 1, 0, 0, 0).unwrap());
    println!("{:?}", Kuala_Lumpur.with_ymd_and_hms(1981, 12, 31, 23, 45, 0));
}
```

```text
1975-06-01 08:00:00 +0730
1982-01-01 00:00:00 +08
None
```

Sebelum 1982, Semenanjung ialah +07:30. Pada malam 31 Disember 1981, jam melompat dari 23:30 terus ke tengah malam. `23:45` pada malam itu **tidak pernah berlaku**, dan `.unwrap()` akan panik.

Itulah sebabnya zon ialah **nama** (`Asia/Kuala_Lumpur`), bukan nombor. `FixedOffset` +08:00 salah untuk rekod lama, dan salah untuk mana-mana negara yang melaraskan jam.

---

# BAB 3: Baca Tarikh daripada Manusia 🔍

```rust
use chrono::{DateTime, NaiveDate};

fn main() {
    let cuba = |teks: &str, format: &str| match NaiveDate::parse_from_str(teks, format) {
        Ok(t) => println!("{teks:<17} {format:<10} {t}"),
        Err(e) => println!("{teks:<17} {format:<10} ralat: {e}"),
    };
    cuba("2026-01-15", "%Y-%m-%d");
    cuba("5/1/2026", "%d/%m/%Y");
    cuba("31/02/2026", "%d/%m/%Y");
    cuba("15 January 2026", "%d %B %Y");
    cuba("15 Januari 2026", "%d %B %Y");
    cuba("15/01/26", "%d/%m/%Y"); // 😱

    // Mesin kepada mesin: RFC 3339, sentiasa dengan zon
    println!("{:?}", DateTime::parse_from_rfc3339("2026-01-15T08:30:00+08:00"));
    println!("{:?}", DateTime::parse_from_rfc3339("2026-01-15T08:30:00"));
}
```

```text
2026-01-15        %Y-%m-%d   2026-01-15
5/1/2026          %d/%m/%Y   2026-01-05
31/02/2026        %d/%m/%Y   ralat: input is out of range
15 January 2026   %d %B %Y   2026-01-15
15 Januari 2026   %d %B %Y   ralat: input contains invalid characters
15/01/26          %d/%m/%Y   0026-01-15
Ok(2026-01-15T08:30:00+08:00)
Err(ParseError(TooShort))
```

## Tahun 26

`%Y` membaca `26` sebagai tahun 26 Masihi. Tiada ralat. Umur pengguna itu kini 2000 tahun. Semak julat tahun selepas membaca, atau tolak teks yang bukan sepuluh aksara.

`%y` membaca dua digit, dan meneka: `69` ialah 2069 atau 1969? Untuk hari lahir, jangan terima dua digit.

## Tarikh yang Kabur

`03/04/2026` ialah 3 April di Malaysia, dan 4 Mac di Amerika. Tiada kod boleh membezakannya. Jangan cuba beberapa format sehingga satu berjaya jika senarai itu mengandungi `%d/%m/%Y` **dan** `%m/%d/%Y`: susunan senarai itulah yang menentukan jawapannya.

`<input type="date">` dalam HTML sentiasa menghantar `2026-04-03`. Itu penyelesaian yang paling mudah.

| Kod | Maksud | Kod | Maksud |
|---|---|---|---|
| `%Y` | 2026 | `%H` | 00–23 |
| `%m` | 01–12 | `%I` `%p` | 01–12, AM/PM |
| `%d` | 01–31 | `%M` | minit. **Bukan bulan** |
| `%B`, `%b` | January, Jan | `%S` | saat |
| `%A`, `%a` | Friday, Fri | `%:z` | +08:00 |

`%B` dan `%A` sentiasa Inggeris, semasa membaca dan semasa menulis.

---

# BAB 4: Paparkan 📝

```rust
use chrono::{DateTime, Datelike, SecondsFormat, TimeZone, Utc};
use chrono_tz::Asia::Kuala_Lumpur;

const HARI: [&str; 7] = ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu", "Ahad"];
const BULAN: [&str; 12] = [
    "Januari", "Februari", "Mac", "April", "Mei", "Jun", "Julai", "Ogos", "September", "Oktober", "November", "Disember",
];

/// Generik atas zon: pemanggil mesti menukar zon DAHULU.
fn melayu<Z: TimeZone>(t: &DateTime<Z>) -> String {
    let hari = HARI[t.weekday().num_days_from_monday() as usize];
    format!("{hari}, {} {} {}", t.day(), BULAN[t.month0() as usize], t.year())
}

fn main() {
    let saat: DateTime<Utc> = "2026-01-15T17:30:00Z".parse().unwrap();
    let kl = saat.with_timezone(&Kuala_Lumpur);

    println!("{}", melayu(&kl));
    println!("{}", kl.format("%d/%m/%Y %H:%M"));
    println!("{}", kl.format("%H:%M %Z")); // tiada singkatan "MYT"
    println!("{}", saat.to_rfc3339());
    println!("{}", saat.to_rfc3339_opts(SecondsFormat::Secs, true));
}
```

```text
Jumaat, 16 Januari 2026
16/01/2026 01:30
01:30 +08
2026-01-15T17:30:00+00:00
2026-01-15T17:30:00Z
```

- Tukar zon **sebelum** memformat. `melayu(&saat)` compile, dan mencetak hari Khamis.
- Pangkalan data zon tiada singkatan bagi Kuala Lumpur. Tulis `"MYT"` sendiri jika perlu.
- ⚠️ Kod format yang salah, seperti `%Q`, **panik** semasa `to_string()`. Jangan ambil format daripada pengguna.

---

# BAB 5: Kira ➕

| Mahu | Guna |
|---|---|
| 90 minit dari sekarang | `t + TimeDelta::minutes(90)` |
| esok, jam yang sama | `t + Days::new(1)` |
| bulan depan | `t + Months::new(1)` |
| berapa lama | `b - a` → `TimeDelta`, kemudian `.num_minutes()` |
| berapa hari kalendar | `(tarikh_b - tarikh_a).num_days()` |
| umur | `hari_ini.years_since(lahir)` |

`TimeDelta` dahulu bernama `Duration`, dan nama lama masih berfungsi. Ia boleh **negatif**. `std::time::Duration` tidak.

## Bulan Tidak Sama Panjang

```rust
use chrono::{Months, NaiveDate, TimeDelta};

fn main() {
    let mula = NaiveDate::from_ymd_opt(2026, 1, 31).unwrap();

    let berantai = mula + Months::new(1) + Months::new(1);
    let dari_asal = mula + Months::new(2);
    println!("berantai:  {berantai}");
    println!("dari asal: {dari_asal}");
    println!("60 hari:   {}", mula + TimeDelta::days(60));
}
```

```text
berantai:  2026-03-28
dari asal: 2026-03-31
60 hari:   2026-04-01
```

`Months` memotong ke hari terakhir bulan itu: 31 Januari + 1 bulan ialah 28 Februari. Jika anda menyimpan 28 Februari dan mengira dari situ, tarikh asal **hilang selama-lamanya**. Simpan tarikh mula, dan kira `mula + Months::new(n)`.

## Umur

```rust
use chrono::NaiveDate;

fn main() {
    let t = |y, m, d| NaiveDate::from_ymd_opt(y, m, d).unwrap();
    let lahir = t(1990, 6, 15);

    let seminggu_awal = t(2026, 6, 8);
    println!("hari / 365:    {}", (seminggu_awal - lahir).num_days() / 365);
    println!("years_since:   {:?}", seminggu_awal.years_since(lahir));
    println!("belum lahir:   {:?}", t(1990, 1, 1).years_since(lahir));

    let kabisat = t(2004, 2, 29);
    println!("28 Feb 2025:   {:?}", t(2025, 2, 28).years_since(kabisat));
    println!("1 Mac 2025:    {:?}", t(2025, 3, 1).years_since(kabisat));
}
```

```text
hari / 365:    36
years_since:   Some(35)
belum lahir:   None
28 Feb 2025:   Some(20)
1 Mac 2025:    Some(21)
```

Membahagi dengan 365 tersasar satu hari bagi setiap tahun kabisat. Pada umur 36, ia silap lebih seminggu.

Bagi orang yang lahir pada 29 Februari, `chrono` mengira hari jadi pada 1 Mac dalam tahun biasa. Undang-undang setempat mungkin berkata lain. Tanya, jangan andaikan.

## Hari Bekerja

Tiada fungsi sedia ada, kerana jawapannya bergantung pada tempat. Di Kelantan, Terengganu dan Kedah, hujung minggu ialah **Jumaat dan Sabtu**. Cuti umum berbeza mengikut negeri dan tahun. Jadikan kedua-duanya **parameter**, dan simpan senarai cuti sebagai data. [Makmal](#-makmal-kalender-pejabat) menulisnya.

---

# BAB 6: Apabila Jam Melompat 🦘

Banyak negara menggerakkan jam sejam ke hadapan pada musim bunga, dan sejam ke belakang pada musim luruh. Malaysia tidak. Pelanggan, pelayan atau pasukan anda mungkin ya.

```rust
use chrono::{Days, MappedLocalTime, TimeDelta, TimeZone};
use chrono_tz::America::New_York;

fn main() {
    for (bulan, hari, jam) in [(3, 8, 2), (11, 1, 1), (7, 1, 9)] {
        match New_York.with_ymd_and_hms(2026, bulan, hari, jam, 30, 0) {
            MappedLocalTime::None => println!("{hari}/{bulan} {jam}:30 tidak wujud"),
            MappedLocalTime::Ambiguous(a, b) => println!("{hari}/{bulan} {jam}:30 berlaku dua kali: {} dan {}", a.to_utc(), b.to_utc()),
            MappedLocalTime::Single(t) => println!("{hari}/{bulan} {jam}:30 → {}", t.to_utc()),
        }
    }

    let sabtu = New_York.with_ymd_and_hms(2026, 3, 7, 9, 0, 0).unwrap();
    println!("+24 jam:  {}", sabtu + TimeDelta::hours(24));
    println!("+1 hari:  {}", sabtu + Days::new(1));
}
```

```text
8/3 2:30 tidak wujud
1/11 1:30 berlaku dua kali: 2026-11-01 05:30:00 UTC dan 2026-11-01 06:30:00 UTC
1/7 9:30 → 2026-07-01 13:30:00 UTC
+24 jam:  2026-03-08 10:00:00 EDT
+1 hari:  2026-03-08 09:00:00 EDT
```

Dinding ke saat ada **tiga** jawapan: tiada, satu, atau dua. `chrono` memberikan ketiga-tiganya, dan `.unwrap()` panik pada dua daripadanya. Untuk data daripada pengguna, putuskan:

| Kaedah | Jam berulang | Jam dilangkau |
|---|---|---|
| `.single()` | `None` | `None` |
| `.earliest()` | yang pertama | `None` |
| `.latest()` | yang kedua | `None` |

Saat ke dinding (`with_timezone`) sentiasa ada **satu** jawapan. Itu satu lagi sebab untuk menyimpan UTC bagi perkara yang **sudah berlaku**.

## Masa Depan: Jangan Simpan UTC Sahaja

Mesyuarat mingguan "Isnin, 9 pagi, New York". Anda menukarnya kepada UTC (`14:00Z`) dan menyimpannya. Selepas 8 Mac, `14:00Z` ialah **10 pagi** di New York.

Kerajaan juga menukar peraturan zon, kadang-kadang dengan notis beberapa minggu. Untuk janji temu pada masa depan, simpan apa yang orang itu **katakan**: `2026-03-09 09:00` dan `America/New_York`. Kira saatnya apabila perlu.

---

# BAB 7: JSON dan Pangkalan Data 💾

```rust
use chrono::{DateTime, NaiveDate, Utc};
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
struct Kehadiran {
    tarikh: NaiveDate,
    masuk: DateTime<Utc>,
    keluar: Option<DateTime<Utc>>,
    #[serde(with = "chrono::serde::ts_seconds")]
    dicipta: DateTime<Utc>,
}

fn main() -> Result<(), serde_json::Error> {
    // Klien menghantar +08:00. Ia menjadi UTC semasa masuk.
    let k: Kehadiran = serde_json::from_str(
        r#"{"tarikh":"2026-01-15","masuk":"2026-01-15T08:30:00+08:00","keluar":null,"dicipta":1768437000}"#,
    )?;
    println!("{}", serde_json::to_string(&k)?);

    let tanpa_zon = r#"{"tarikh":"2026-01-15","masuk":"2026-01-15T08:30:00","keluar":null,"dicipta":0}"#;
    println!("{}", serde_json::from_str::<Kehadiran>(tanpa_zon).unwrap_err());
    Ok(())
}
```

```text
{"tarikh":"2026-01-15","masuk":"2026-01-15T00:30:00Z","keluar":null,"dicipta":1768437000}
premature end of input at line 1 column 52
```

Ralat kedua itu ialah hadiah. Masa tanpa zon ditolak di pintu masuk, dan bukan diteka. (Mesejnya kurang membantu: `premature end of input` bermaksud "zon tiada".)

| MySQL | Rust | Nota |
|---|---|---|
| `DATE` | `NaiveDate` | |
| `TIMESTAMP` | `DateTime<Utc>` | MySQL menukarnya mengikut zon **sambungan**. Hanya sehingga tahun 2038 |
| `DATETIME` | `NaiveDateTime` | MySQL menyimpan apa yang anda beri, tanpa zon. Tulis dalam nama lajur: `masuk_utc` |

Pilih satu bagi seluruh projek, dan tetapkan zon sambungan kepada UTC. [CRUD](crud.md) menunjukkan sambungannya.

---

# 🔬 Di Bawah Tabir

## Apa yang Disimpan

```rust
use chrono::{DateTime, FixedOffset, NaiveDate, NaiveDateTime, Utc};
use chrono_tz::Tz;

fn main() {
    println!("NaiveDate            {}", size_of::<NaiveDate>());
    println!("Option<NaiveDate>    {}", size_of::<Option<NaiveDate>>());
    println!("NaiveDateTime        {}", size_of::<NaiveDateTime>());
    println!("DateTime<Utc>        {}", size_of::<DateTime<Utc>>());
    println!("DateTime<FixedOffset> {}", size_of::<DateTime<FixedOffset>>());
    println!("DateTime<Tz>         {}", size_of::<DateTime<Tz>>());
}
```

```text
NaiveDate            4
Option<NaiveDate>    4
NaiveDateTime        12
DateTime<Utc>        12
DateTime<FixedOffset> 16
DateTime<Tz>         48
```

Setiap `DateTime` menyimpan **masa UTC**, dan di sebelahnya satu maklumat tentang zon:

```text
DateTime<Utc>          [ 2026-01-15 17:30:00 ]                         zon: 0 bait
DateTime<FixedOffset>  [ 2026-01-15 17:30:00 ][ +28800 saat ]
DateTime<Tz>           [ 2026-01-15 17:30:00 ][ Asia/Kuala_Lumpur, offset, … ]
                         └── == dan < melihat bahagian ini sahaja
```

- `with_timezone` menyalin bahagian UTC, dan hanya menukar labelnya. Sebab itu ia tidak pernah gagal.
- `Utc` ialah struct kosong. Zon itu wujud dalam **jenis**, dan tidak memakan memori. Itulah cara pengkompil menghalang anda daripada mencampurkan zon.
- `Option<NaiveDate>` tidak lebih besar daripada `NaiveDate`: [nilai yang mustahil](option_result.md) digunakan untuk `None`.

## Dari Mana Peraturan Zon Datang?

`chrono-tz` memasukkan pangkalan data zon IANA ke dalam **binari** anda semasa compile. Pelayan tidak perlu memasangnya. Harganya: apabila sesebuah negara menukar peraturan, anda perlu `cargo update` dan membina semula.

`Local` pula bertanya kepada sistem operasi.

> `chrono` ialah yang paling banyak digunakan, dan disokong oleh `sqlx` dan `serde`. `jiff` dan `time` ialah pilihan lain. `jiff` menyimpan zon bersama masa secara lalai.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Kaedah Itu Ada, Tetapi Tidak Dijumpai

```rust,compile_fail,E0599
use chrono::Utc;

fn main() {
    let mula = Utc.with_ymd_and_hms(2026, 1, 15, 9, 0, 0).unwrap();
    println!("{mula}");
}
```

```text
error[E0599]: no method named `with_ymd_and_hms` found for struct `Utc` in the current scope
   --> src\main.rs:4:20
    |
  4 |     let mula = Utc.with_ymd_and_hms(2026, 1, 15, 9, 0, 0).unwrap();
    |                    ^^^^^^^^^^^^^^^^ method not found in `Utc`
    = help: items from traits can only be used if the trait is in scope
help: trait `TimeZone` which provides `with_ymd_and_hms` is implemented but not in scope; perhaps you want to import it
```

**Kenapa:** kaedah itu milik trait `TimeZone`. `.year()` dan `.weekday()` milik `Datelike`. `.hour()` milik `Timelike`.

**Betulkan:** `use chrono::{TimeZone, Utc};`. Pengkompil menyebut nama trait itu di bahagian bawah mesej.

## Ralat 2: `format` Bukan `String`

```rust,compile_fail,E0308
use chrono::{DateTime, Utc};

fn cap(masa: DateTime<Utc>) -> String {
    masa.format("%Y-%m-%d")
}

fn main() {
    println!("{}", cap(Utc::now()));
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:4:5
  |
3 | fn cap(masa: DateTime<Utc>) -> String {
  |                                ------ expected `String` because of return type
4 |     masa.format("%Y-%m-%d")
  |     ^^^^^^^^^^^^^^^^^^^^^^^ expected `String`, found `DelayedFormat<StrftimeItems<'_>>`
```

**Kenapa:** `format` memulangkan sesuatu yang **boleh dicetak**, tanpa membuat `String`. Dalam `println!`, itu menjimatkan satu peruntukan.

**Betulkan:** tambah `.to_string()`.

## Ralat 3: Membandingkan Naif dengan Berzon

```rust,compile_fail,E0308
use chrono::{NaiveDate, Utc};

fn main() {
    let tamat = NaiveDate::from_ymd_opt(2026, 1, 15).unwrap().and_hms_opt(17, 0, 0).unwrap();
    if Utc::now() > tamat {
        println!("lewat");
    }
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:5:21
  |
5 |     if Utc::now() > tamat {
  |                     ^^^^^ expected `DateTime<_>`, found `NaiveDateTime`
  = note: expected struct `DateTime<_>`
             found struct `NaiveDateTime`
```

**Kenapa:** jam 5 petang **di mana**? Pengkompil tidak akan meneka.

**Betulkan:** `tamat.and_local_timezone(Kuala_Lumpur).unwrap()`. Jangan tulis `.and_utc()` hanya untuk mendiamkan ralat ini. Ia compile, dan tersasar 8 jam.

## Ralat 4: Zon yang Salah ke dalam Fungsi

```rust,compile_fail,E0308
use chrono::{DateTime, Local, Utc};

fn simpan(masa: DateTime<Utc>) {
    println!("{masa}");
}

fn main() {
    simpan(Local::now());
}
```

```text
error[E0308]: mismatched types
 --> src\main.rs:8:12
  |
8 |     simpan(Local::now());
  |     ------ ^^^^^^^^^^^^ expected `DateTime<Utc>`, found `DateTime<Local>`
  |     |
  |     arguments to this function are incorrect
  = note: expected struct `DateTime<Utc>`
             found struct `DateTime<Local>`
help: call `Into::into` on this expression to convert `DateTime<Local>` into `DateTime<Utc>`
```

**Betulkan:** `simpan(Local::now().to_utc())`, atau terus `Utc::now()`. Saatnya sama. Hanya labelnya berbeza.

## Ralat 5: Tambah 7… Apa?

```rust,compile_fail,E0277
use chrono::Utc;

fn main() {
    println!("{}", Utc::now() + 7);
}
```

```text
error[E0277]: cannot add `{integer}` to `DateTime<Utc>`
 --> src\main.rs:4:31
  |
4 |     println!("{}", Utc::now() + 7);
  |                               ^ no implementation for `DateTime<Utc> + {integer}`
  |
  = help: the trait `Add<{integer}>` is not implemented for `DateTime<Utc>`
  = help: `DateTime<Tz>` implements trait `Add<Rhs>`:
            Add<Days>
            Add<Duration>
            Add<FixedOffset>
            Add<Months>
            Add<TimeDelta>
```

**Kenapa:** 7 saat, 7 hari atau 7 bulan? Senarai di bawah mesej itu ialah jawapannya.

**Betulkan:** `+ Days::new(7)`.

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …jam pelayan dilaraskan ke belakang semasa saya mengukur masa? | `Utc::now() - mula` boleh negatif. Untuk mengukur tempoh, guna `std::time::Instant`. |
| …saya tukar `TimeDelta` negatif kepada `std::time::Duration`? | `to_std()` memberi `Err`. |
| …saya tambah `std::time::Duration` pada `DateTime`? | Berfungsi. |
| …tarikh itu di luar julat? | `+` panik. `checked_add_days` dan `checked_add_months` memberi `None`. |
| …dua masa berbeza zon, tetapi saat yang sama? | `==` memberi `true`. |
| …saya perlukan awal minggu? | `tarikh.week(Weekday::Mon).first_day()` |
| …pengguna di negara lain? | Simpan nama zon mereka (`"Asia/Tokyo"`) dalam profil. Offset sahaja tidak cukup. |

---

# 🏗️ Makmal: Kalender Pejabat

Enam fungsi kecil. Setiap satu kelihatan betul, dan setiap satu lulus jika anda mencubanya pada hari Selasa pertengahan bulan.

## Kod Permulaan

`cargo new kalender`, `cargo add chrono chrono-tz`, kemudian `src/main.rs`:

```rust
//! Kalender pejabat: enam soalan tentang tarikh.

use chrono::{DateTime, NaiveDate, NaiveDateTime, TimeDelta, Utc, Weekday};
use chrono_tz::{America, Asia, Tz};

/// Dari bila hingga bila (UTC) hari `tarikh` di `zon` itu? `tamat` tidak termasuk.
fn julat_hari(tarikh: NaiveDate, _zon: Tz) -> (DateTime<Utc>, DateTime<Utc>) {
    let mula = tarikh.and_hms_opt(0, 0, 0).unwrap().and_utc();
    let tamat = tarikh.and_hms_opt(23, 59, 59).unwrap().and_utc();
    (mula, tamat)
}

/// `15/01/2026` atau `2026-01-15`.
fn baca_tarikh(teks: &str) -> Option<NaiveDate> {
    NaiveDate::parse_from_str(teks, "%d/%m/%Y")
        .or_else(|_| NaiveDate::parse_from_str(teks, "%Y-%m-%d"))
        .ok()
}

/// Tarikh bil ke-`n` bagi langganan bulanan.
fn bil(mula: NaiveDate, n: u32) -> NaiveDate {
    mula + TimeDelta::days(30 * i64::from(n))
}

/// Umur pada satu tarikh. `None` jika belum lahir.
fn umur(lahir: NaiveDate, pada: NaiveDate) -> Option<u32> {
    let tahun = (pada - lahir).num_days() / 365;
    u32::try_from(tahun).ok()
}

/// Tarikh siap selepas `n` hari bekerja. Hari `mula` tidak dikira.
fn siap(mula: NaiveDate, n: u32, _hujung_minggu: [Weekday; 2], _cuti: &[NaiveDate]) -> NaiveDate {
    mula + TimeDelta::days(i64::from(n))
}

/// Mesyuarat mingguan, pada jam dinding yang sama di `zon` itu.
fn siri(mula: NaiveDateTime, zon: Tz, kali: u32) -> Vec<DateTime<Utc>> {
    let pertama = mula.and_local_timezone(zon).unwrap().to_utc();
    (0..kali).map(|i| pertama + TimeDelta::weeks(i64::from(i))).collect()
}

// ─── Pemeriksa: jangan ubah ───────────────────────────────────

fn t(tahun: i32, bulan: u32, hari: u32) -> NaiveDate {
    NaiveDate::from_ymd_opt(tahun, bulan, hari).expect("tarikh sah")
}

fn utc(teks: &str) -> DateTime<Utc> {
    teks.parse().expect("RFC 3339")
}

fn main() {
    let kl = Asia::Kuala_Lumpur;
    let ny = America::New_York;

    let (mula, tamat) = julat_hari(t(2026, 1, 16), kl);
    let hari = mula == utc("2026-01-15T16:00:00Z") && tamat == utc("2026-01-16T16:00:00Z");
    let (mula, tamat) = julat_hari(t(2026, 3, 8), ny); // jam dilaraskan: hari ini 23 jam
    let hari = hari && (tamat - mula).num_hours() == 23;

    let sah = ["15/01/2026", "2026-01-15", " 15/1/2026 "].iter().all(|s| baca_tarikh(s) == Some(t(2026, 1, 15)));
    let salah = ["15/01/26", "15-01-26", "31/02/2026", "esok", ""].iter().all(|s| baca_tarikh(s).is_none());

    let bulanan: Vec<_> = (0..4).map(|n| bil(t(2026, 1, 31), n)).collect();
    let bulanan = bulanan == [t(2026, 1, 31), t(2026, 2, 28), t(2026, 3, 31), t(2026, 4, 30)];

    let siti = t(1990, 6, 15);
    let umur_betul = umur(siti, t(2026, 6, 14)) == Some(35)
        && (0..60).all(|n| umur(siti, t(1990 + n, 6, 15)) == n.try_into().ok())
        && umur(siti, t(1990, 6, 14)).is_none();

    let jumaat_sabtu = [Weekday::Fri, Weekday::Sat];
    let sabtu_ahad = [Weekday::Sat, Weekday::Sun];
    let khamis = t(2026, 1, 15);
    let kerja = siap(khamis, 1, sabtu_ahad, &[]) == t(2026, 1, 16)
        && siap(khamis, 1, jumaat_sabtu, &[]) == t(2026, 1, 18)
        && siap(khamis, 3, sabtu_ahad, &[t(2026, 1, 19)]) == t(2026, 1, 21);

    let jam9 = |h: NaiveDate| h.and_hms_opt(9, 0, 0).expect("jam sah");
    let mesyuarat = siri(jam9(t(2026, 3, 2)), ny, 2) == [utc("2026-03-02T14:00:00Z"), utc("2026-03-09T13:00:00Z")]
        && siri(jam9(t(2026, 3, 2)), kl, 2) == [utc("2026-03-02T01:00:00Z"), utc("2026-03-09T01:00:00Z")];

    let semakan = [
        ("satu hari, di zon yang betul", hari),
        ("tarikh daripada borang", sah && salah),
        ("bil bulanan pada 31 hari bulan", bulanan),
        ("umur bertambah pada hari jadi", umur_betul),
        ("hari bekerja, hujung minggu dan cuti", kerja),
        ("mesyuarat kekal jam 9 pagi", mesyuarat),
    ];
    for (nama, lulus) in &semakan {
        println!("[{}] {nama}", if *lulus { "x" } else { " " });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, l)| *l).count(), semakan.len());
}
```

```text
[ ] satu hari, di zon yang betul
[ ] tarikh daripada borang
[ ] bil bulanan pada 31 hari bulan
[ ] umur bertambah pada hari jadi
[ ] hari bekerja, hujung minggu dan cuti
[ ] mesyuarat kekal jam 9 pagi
0/6 lulus
```

## Tugasan

Ubah enam fungsi itu, dan `use` di atasnya. Tambah fungsi pembantu jika perlu. Jangan ubah pemeriksa.

1. **`julat_hari`**: tengah malam hingga tengah malam di zon itu. Hari yang jamnya dilaraskan bukan 24 jam.
2. **`baca_tarikh`**: terima dua format. Tolak tahun dua digit.
3. **`bil`**: 31 Januari, 28 Februari, **31** Mac, 30 April.
4. **`umur`**: bertambah tepat pada hari jadi. `None` jika belum lahir.
5. **`siap`**: langkau hujung minggu dan cuti yang diberi.
6. **`siri`**: jam 9 pagi **di dinding**, setiap minggu.

<details>
<summary>💡 Petunjuk 1: bila panjangnya bukan 24 jam?</summary>

Kira dua tengah malam: hari ini, dan esok. Jangan tambah 24 jam. Fungsi pembantu `saat(dinding, zon)` berguna untuk tugasan 1 dan 6.
</details>

<details>
<summary>💡 Petunjuk 2: bil</summary>

`Months::new(n)` dari tarikh **asal**. Gelung yang menambah sebulan setiap kali tersekat pada 28.
</details>

<details>
<summary>💡 Petunjuk 3: siri</summary>

Tambah minggu pada `NaiveDateTime` dahulu. Kemudian tukar setiap satu kepada UTC.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan semuanya di antara baris pertama dan pemeriksa:

```rust,noplayground
use chrono::{DateTime, Datelike, Days, Months, NaiveDate, NaiveDateTime, TimeDelta, Utc, Weekday};
use chrono_tz::{America, Asia, Tz};

/// Jam dinding → satu saat. Jika jam itu dilangkau, ambil sejam kemudian.
fn saat(dinding: NaiveDateTime, zon: Tz) -> DateTime<Utc> {
    dinding
        .and_local_timezone(zon)
        .earliest() // jam yang berulang: ambil yang pertama
        .or_else(|| (dinding + TimeDelta::hours(1)).and_local_timezone(zon).earliest())
        .expect("anjakan jam tidak melebihi sejam")
        .to_utc()
}

/// Dari bila hingga bila (UTC) hari `tarikh` di `zon` itu? `tamat` tidak termasuk.
fn julat_hari(tarikh: NaiveDate, zon: Tz) -> (DateTime<Utc>, DateTime<Utc>) {
    let tengah_malam = |t: NaiveDate| saat(t.and_hms_opt(0, 0, 0).expect("00:00 sah"), zon);
    (tengah_malam(tarikh), tengah_malam(tarikh + Days::new(1)))
}

/// `15/01/2026` atau `2026-01-15`.
fn baca_tarikh(teks: &str) -> Option<NaiveDate> {
    let teks = teks.trim();
    ["%d/%m/%Y", "%Y-%m-%d"]
        .iter()
        .filter_map(|format| NaiveDate::parse_from_str(teks, format).ok())
        .find(|t| (1900..=2100).contains(&t.year())) // `%Y` menerima "26" sebagai tahun 26
}

/// Tarikh bil ke-`n` bagi langganan bulanan.
fn bil(mula: NaiveDate, n: u32) -> NaiveDate {
    mula + Months::new(n) // sentiasa dari tarikh ASAL, bukan dari bil sebelumnya
}

/// Umur pada satu tarikh. `None` jika belum lahir.
fn umur(lahir: NaiveDate, pada: NaiveDate) -> Option<u32> {
    pada.years_since(lahir)
}

/// Tarikh siap selepas `n` hari bekerja. Hari `mula` tidak dikira.
fn siap(mula: NaiveDate, n: u32, hujung_minggu: [Weekday; 2], cuti: &[NaiveDate]) -> NaiveDate {
    let mut hari = mula;
    let mut baki = n;
    while baki > 0 {
        hari = hari + Days::new(1);
        if !hujung_minggu.contains(&hari.weekday()) && !cuti.contains(&hari) {
            baki -= 1;
        }
    }
    hari
}

/// Mesyuarat mingguan, pada jam dinding yang sama di `zon` itu.
fn siri(mula: NaiveDateTime, zon: Tz, kali: u32) -> Vec<DateTime<Utc>> {
    (0..kali).map(|i| saat(mula + Days::new(7 * u64::from(i)), zon)).collect()
}
```

```text
[x] satu hari, di zon yang betul
[x] tarikh daripada borang
[x] bil bulanan pada 31 hari bulan
[x] umur bertambah pada hari jadi
[x] hari bekerja, hujung minggu dan cuti
[x] mesyuarat kekal jam 9 pagi
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Tugasan 1 dan 6 ialah masalah yang sama:** kira di dinding, kemudian tukar ke saat. Kod permulaan melakukannya secara terbalik.
- **Tugasan 3 dan 4 hanya satu baris** dengan fungsi yang betul. Mengira tarikh dengan tangan ialah tanda anda belum mencari dalam dokumentasi.
- **Semua fungsi menerima tarikh sebagai parameter.** Tiada satu pun memanggil `now()`. Sebab itulah pemeriksa boleh wujud.
- Dalam `saat`, `expect` menyatakan satu andaian: anjakan tidak melebihi sejam. Ia benar bagi zon biasa. Pulau yang bertukar sebelah garisan tarikh pernah melangkau **sehari**.

## 🏆 Cabaran

1. Tulis `tempoh_relatif(masa, sekarang) -> String`: "baru sahaja", "5 minit lepas", "2 jam lagi".
2. Kira jam bekerja daripada rekod masuk dan keluar, termasuk syif yang melepasi tengah malam.
3. Cari pertindihan antara mesyuarat. Dua julat `[a, b)` dan `[c, d)` bertindih jika `a < d && c < b`.
4. Baca cuti umum daripada CSV: `tarikh,negeri,nama`. Guna dalam `siap`.
5. Pejabat di Kuala Lumpur, London dan New York mahu bermesyuarat antara 8 pagi dan 8 malam waktu masing-masing. Wujudkah masa itu pada Januari? Pada Julai?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```rust
use chrono::{DateTime, TimeDelta, Utc};

fn tempoh_relatif(masa: DateTime<Utc>, sekarang: DateTime<Utc>) -> String {
    let beza = masa - sekarang;
    let arah = if beza < TimeDelta::zero() { "lepas" } else { "lagi" };
    let (n, unit) = match beza.abs().num_minutes() {
        0 => return "baru sahaja".into(),
        m @ 1..60 => (m, "minit"),
        m @ 60..1440 => (m / 60, "jam"),
        m => (m / 1440, "hari"),
    };
    format!("{n} {unit} {arah}")
}

fn main() {
    let sekarang: DateTime<Utc> = "2026-01-15T12:00:00Z".parse().unwrap();
    let kes = [
        (-59, "baru sahaja"),
        (-60, "1 minit lepas"),
        (-59 * 60 - 59, "59 minit lepas"),
        (-3600, "1 jam lepas"),
        (2 * 3600, "2 jam lagi"),
        (-86_400, "1 hari lepas"),
    ];
    for (saat, jangkaan) in kes {
        assert_eq!(tempoh_relatif(sekarang + TimeDelta::seconds(saat), sekarang), jangkaan);
    }
}
```

`sekarang` ialah parameter, jadi sempadan 59 dan 60 saat boleh diuji dengan tepat. Tanda diambil sebelum `abs()`, kerana selepas itu ia hilang.

"Semalam" tidak boleh ditambah di sini. Jam 11 malam ialah semalam apabila sekarang jam 1 pagi, walaupun bezanya dua jam sahaja. Itu soalan kalendar, dan ia memerlukan zon.

</details>

<details><summary>Jawapan 2</summary>

Tambah `NaiveTime` pada `use chrono::{…}`, dan `use std::cmp::Ordering;`:

```rust,ignore
/// Tempoh satu syif. `tarikh` ialah hari pekerja itu MASUK.
fn tempoh_kerja(tarikh: NaiveDate, masuk: NaiveTime, keluar: NaiveTime, zon: Tz) -> Option<TimeDelta> {
    let tarikh_keluar = match keluar.cmp(&masuk) {
        Ordering::Greater => tarikh,
        Ordering::Less => tarikh + Days::new(1), // melepasi tengah malam
        Ordering::Equal => return None,          // 0 jam, atau 24? Jangan teka
    };
    Some(saat(tarikh_keluar.and_time(keluar), zon) - saat(tarikh.and_time(masuk), zon))
}
```

```rust,ignore
    #[test]
    fn syif_malam() {
        let jam = |j| NaiveTime::from_hms_opt(j, 0, 0).unwrap();
        let kira = |tarikh, zon| tempoh_kerja(tarikh, jam(22), jam(6), zon).unwrap().num_hours();
        assert_eq!(kira(t(2026, 1, 15), Asia::Kuala_Lumpur), 8);
        assert_eq!(kira(t(2026, 3, 7), America::New_York), 7); // jam melompat ke hadapan
        assert_eq!(kira(t(2026, 10, 31), America::New_York), 9); // jam berundur
    }
```

`keluar - masuk` terus daripada `NaiveTime` memberi **tolak** 16 jam bagi syif malam. Dengan `saat`, dua malam yang jamnya dilaraskan juga betul, dan gaji dibayar untuk jam yang sebenarnya dilalui.

Jumlahkan `TimeDelta` dahulu, kemudian tukar kepada jam sekali di hujung. `num_hours()` memotong: sepuluh syif 7 jam 50 minit menjadi 70 jam, bukan 78.

</details>

<details><summary>Jawapan 3</summary>

```rust
use chrono::{DateTime, Utc};

struct Mesyuarat {
    nama: &'static str,
    mula: DateTime<Utc>,
    tamat: DateTime<Utc>, // tidak termasuk. Mesti selepas `mula`
}

fn pertindihan(semua: &[Mesyuarat]) -> Vec<(&str, &str)> {
    let mut ikut_mula: Vec<_> = semua.iter().collect();
    ikut_mula.sort_by_key(|m| m.mula);
    let mut hasil = vec![];
    for (i, a) in ikut_mula.iter().enumerate() {
        // Tersusun: sebaik sahaja satu bermula selepas `a` tamat, semua yang berikutnya juga
        for b in ikut_mula[i + 1..].iter().take_while(|b| b.mula < a.tamat) {
            hasil.push((a.nama, b.nama));
        }
    }
    hasil
}

fn main() {
    let pada = |jam: u32| format!("2026-01-15T{jam:02}:00:00Z").parse().unwrap();
    let m = |nama, mula, tamat| Mesyuarat { nama, mula: pada(mula), tamat: pada(tamat) };
    let semua = [m("bajet", 14, 15), m("bengkel", 9, 17), m("ringkas", 10, 11), m("susulan", 11, 12)];
    assert_eq!(pertindihan(&semua), [("bengkel", "ringkas"), ("bengkel", "susulan"), ("bengkel", "bajet")]);
}
```

"ringkas" tamat jam 11 dan "susulan" bermula jam 11. Ia tidak bertindih, kerana `tamat` tidak termasuk.

- Membandingkan setiap mesyuarat dengan **jirannya** sahaja selepas disusun tidak cukup. "bengkel" dan "bajet" bukan jiran, tetapi bertindih.
- Hanya separuh daripada `a < d && c < b` ditulis. Susunan sudah menjamin separuh lagi.
- Simpan dalam UTC. Dua mesyuarat dari dua zon kemudian boleh dibandingkan terus.

</details>

<details><summary>Jawapan 4</summary>

`cargo add csv`, `cargo add serde --features derive`, kemudian:

```rust,ignore
#[derive(serde::Deserialize)]
struct BarisCuti {
    tarikh: String,
    negeri: String, // "SEMUA" bagi cuti kebangsaan
    nama: String,
}

fn baca_cuti(sumber: impl std::io::Read, negeri: &str) -> Result<Vec<NaiveDate>, String> {
    let mut cuti = vec![];
    for baris in csv::Reader::from_reader(sumber).deserialize() {
        let b: BarisCuti = baris.map_err(|e| e.to_string())?;
        let tarikh = baca_tarikh(&b.tarikh).ok_or_else(|| format!("{}: tarikh tidak sah: {:?}", b.nama, b.tarikh))?;
        if b.negeri == "SEMUA" || b.negeri == negeri {
            cuti.push(tarikh);
        }
    }
    Ok(cuti)
}

fn hujung_minggu(negeri: &str) -> [Weekday; 2] {
    match negeri {
        "Kelantan" | "Terengganu" | "Kedah" => [Weekday::Fri, Weekday::Sat],
        _ => [Weekday::Sat, Weekday::Sun],
    }
}
```

```rust,ignore
    #[test]
    fn siap_ikut_negeri() {
        let fail = "tarikh,negeri,nama\n31/08/2026,SEMUA,Hari Kebangsaan\n2026-09-01,Kelantan,Cuti contoh\n";
        let kira = |negeri| siap(t(2026, 8, 27), 2, hujung_minggu(negeri), &baca_cuti(fail.as_bytes(), negeri).unwrap());
        assert_eq!(kira("Selangor"), t(2026, 9, 1)); // Jumaat, kemudian Selasa
        assert_eq!(kira("Kelantan"), t(2026, 9, 2)); // Ahad, kemudian Rabu
    }
```

`siap` tidak berubah sedikit pun: ia sudah menerima cuti sebagai data. `baca_tarikh` digunakan semula, jadi `31/08/26` ditolak.

Fungsi ini berhenti pada baris rosak yang pertama. Cuti yang hilang senyap-senyap memberi tarikh siap yang salah, dan tiada siapa akan menyemaknya. Negeri yang salah eja masih terlepas. Jadikan `negeri` sebuah `enum` dengan `Deserialize` jika fail itu ditaip oleh manusia.

</details>

<details><summary>Jawapan 5</summary>

**Tidak pada Januari. Pada Julai pun tidak**, kecuali satu saat.

```rust
use chrono::{DateTime, NaiveDate, Utc};
use chrono_tz::{America::New_York, Asia::Kuala_Lumpur, Europe::London, Tz};

/// 8 pagi hingga 8 malam di satu pejabat, dalam UTC.
fn waktu_kerja(tarikh: NaiveDate, zon: Tz) -> (DateTime<Utc>, DateTime<Utc>) {
    let pukul = |jam| tarikh.and_hms_opt(jam, 0, 0).unwrap().and_local_timezone(zon).unwrap().to_utc();
    (pukul(8), pukul(20))
}

/// Minit yang dikongsi oleh ketiga-tiga pejabat. Negatif: jurang di antaranya.
fn dikongsi(tarikh: NaiveDate) -> i64 {
    let kl = waktu_kerja(tarikh, Kuala_Lumpur);
    // Semalam dan esok juga: petang di New York mungkin pagi di Kuala Lumpur
    let sekitar = |zon| [tarikh.pred_opt().unwrap(), tarikh, tarikh.succ_opt().unwrap()].map(|t| waktu_kerja(t, zon));
    let mut terbaik = i64::MIN;
    for london in sekitar(London) {
        for ny in sekitar(New_York) {
            let mula = kl.0.max(london.0).max(ny.0);
            let tamat = kl.1.min(london.1).min(ny.1);
            terbaik = terbaik.max((tamat - mula).num_minutes());
        }
    }
    terbaik
}

fn main() {
    assert_eq!(dikongsi(NaiveDate::from_ymd_opt(2026, 1, 14).unwrap()), -60);
    assert_eq!(dikongsi(NaiveDate::from_ymd_opt(2026, 7, 15).unwrap()), 0);
}
```

| UTC | Kuala Lumpur | London | New York |
|---|---|---|---|
| Januari | 00:00–12:00 | 08:00–20:00 | 13:00–01:00 |
| Julai | 00:00–12:00 | 07:00–19:00 | 12:00–00:00 |

Pada Januari, New York dibuka sejam **selepas** Kuala Lumpur tutup. Pada Julai, jam New York di hadapan sejam, dan kedua-duanya bertemu tepat pada 12:00 UTC: jam 8 malam, 1 tengah hari dan 8 pagi. Julatnya `[mula, tamat)`, jadi `mula == tamat` bermaksud sifar minit. Mesyuarat memerlukan panjang.

Semakan `mula <= tamat` akan menjawab "ya" bagi Julai. Itulah bug sempadan yang patut dicari di sini.

Seseorang mesti berganjak. Jika Kuala Lumpur sanggup sehingga 10 malam, ada satu jam pada Januari (9 hingga 10 malam) dan dua jam pada Julai.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Jenis apa untuk tarikh lahir?

- A) `DateTime<Utc>`  B) `DateTime<Local>`  C) `NaiveDate`  D) `i64` saat sejak 1970

<details><summary>Jawapan</summary>

**C.** Tarikh lahir ialah kotak dalam kalendar. Dengan A, "15 Jun 00:00 di Kuala Lumpur" disimpan sebagai 14 Jun UTC, dan suatu hari seseorang akan memaparkannya begitu.
</details>

**2. Ramal output.**

```rust,ignore
let t: DateTime<Utc> = "2026-12-31T20:00:00Z".parse().unwrap();
println!("{}", t.with_timezone(&Kuala_Lumpur).year());
```

<details><summary>Jawapan</summary>

`2027`. Di Kuala Lumpur, tahun baharu sudah empat jam berlalu.
</details>

**3. Cari bug.** `WHERE masa BETWEEN '2026-01-16 00:00:00' AND '2026-01-16 23:59:59'`, dengan `masa` dalam UTC.

<details><summary>Jawapan</summary>

Dua bug. Julatnya hari UTC, bukan hari Malaysia. Dan pecahan saat selepas `23:59:59` terlepas. Guna `>= mula AND < esok`, dengan kedua-duanya dikira daripada zon.
</details>

**4. Betulkan.** Pelanggan yang melanggan pada 31 Januari dibil pada 28 haribulan sepanjang tahun.

<details><summary>Jawapan</summary>

Kod mengira bil seterusnya daripada bil **sebelumnya**. Simpan tarikh mula dan bilangan bulan: `mula + Months::new(n)`.
</details>

**5. Terangkan.** Kenapa `with_timezone` tidak pernah gagal, tetapi `and_local_timezone` boleh?

<details><summary>Jawapan</summary>

Setiap saat ada tepat satu paparan di setiap zon. Tetapi satu paparan jam mungkin tidak pernah berlaku, atau berlaku dua kali.
</details>

**6. Senario.** Rakan anda mencadangkan `FixedOffset::east_opt(8 * 3600)`, "kerana Malaysia tiada DST, dan kita jimat satu crate". Apa jawapan anda?

<details><summary>Jawapan</summary>

Untuk rekod selepas 1982 di Malaysia, hasilnya sama. Ia salah untuk rekod lama, dan apabila cawangan pertama dibuka di negara lain. Nama zon dalam tetapan membuat perubahan itu satu baris.
</details>

---

# 📌 Intipati

- "Hari ini" memerlukan tempat. Satu saat boleh ada dua tarikh.
- Yang **sudah berlaku**: `DateTime<Utc>`. Kotak kalendar: `NaiveDate`. Janji temu **akan datang**: masa dinding dan nama zon.
- Julat sehari ialah `>= mula` dan `< esok`, dikira di zon pengguna.
- `%Y` menerima `26`. Semak tahun.
- Bulan dikira dari tarikh asal, dan umur dengan `years_since`.
- Dinding ke saat ada tiga jawapan. `unwrap()` hanya tahu satu.
- Hantar `sekarang` sebagai parameter.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Currency Handling](currency_handling_rust.md) | **Seterusnya:** satu lagi nilai yang kelihatan mudah |
| [Serde](serde.md) | tarikh dalam format ganjil, dengan modul `with` |
| [CSV](csv_manipulation.md) | lajur tarikh |
| [CRUD](crud.md) | `sqlx` dan jenis tarikh MySQL |
| [Unit Testing](unit_testing.md) | ujian yang tidak bergantung pada jam |
| [Audit Trail & Logging](audit_trail_logging.md) | cap masa dalam log |

---

# 📋 Rujukan Pantas: DateTime

| Mahu | Tulis |
|---|---|
| sekarang | `Utc::now()` |
| hari ini di KL | `Utc::now().with_timezone(&Kuala_Lumpur).date_naive()` |
| tarikh tertentu | `NaiveDate::from_ymd_opt(2026, 1, 15)` → `Option` |
| dinding → saat | `naif.and_local_timezone(zon).earliest()` |
| baca | `NaiveDate::parse_from_str(s, "%d/%m/%Y")?` |
| baca RFC 3339 | `s.parse::<DateTime<Utc>>()?` |
| tulis untuk mesin | `t.to_rfc3339_opts(SecondsFormat::Secs, true)` |
| tulis untuk manusia | `t.with_timezone(&zon).format("%d/%m/%Y %H:%M")` |
| esok | `t + Days::new(1)` |
| bulan ke-n | `mula + Months::new(n)` |
| umur | `hari_ini.years_since(lahir)` |
| beza | `(b - a).num_minutes()` |
| saat Unix | `t.timestamp()`, `DateTime::from_timestamp(s, 0)` |
| zon daripada teks | `"Asia/Kuala_Lumpur".parse::<Tz>()?` |

---

*Jam 1:30 pagi. Juruwang mengimbas sebotol air. Laporan 16 Januari bertambah satu baris, dan laporan 15 Januari sudah ditutup.* 🦀
