# 🔏 Prepared Statement: Selamat, dan Masih Salah (MySQLi → SQLx)

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Async/Await Asas](async.md), [Error Handling](error_handling.md)
>
> 🎯 **Anda akan boleh:**
> - terjemah `prepare`, `bind_param` dan `fetch` MySQLi ke SQLx
> - kenal pasti tempat yang `?` gagal secara senyap: `ORDER BY`, `IN` dan `LIKE`
> - petakan jenis MySQL ke jenis Rust, termasuk `SUM`, `DECIMAL` dan `NULL`
> - elakkan perbezaan `NOW()` dan `||` antara PHP dan Rust pada pangkalan data yang sama
>
> ➡️ **Seterusnya:** [CRUD](crud.md) · 🔗 **Berkaitan:** [CRUD](crud.md), [Web Security](web_security.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi terjemahan `mysqli` ke `sqlx`: apa yang `?` boleh dan tidak boleh gantikan, jenis nilai pada kedua-dua arah, `IN`, sisipan pukal, dan tetapan sambungan yang berbeza daripada PHP.
> Serangan SQL injection dan penapis dinamik → [Web Security](web_security.md). Aplikasi CRUD penuh, `query!` dan migrasi → [CRUD](crud.md). Wang → [Currency](currency_handling_rust.md). Zon masa → [DateTime](datetime_timezone.md).
>
> Output daripada rustc 1.100.1, edition 2024, `sqlx` 0.9. Setiap program dijalankan pada Windows 11 dengan **MySQL 8.4.5** dan **9.7.4**. Tingkah laku PHP diuji dengan PHP 8.3 dan `mysqli` pada pelayan yang sama. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: Selamat, dan Masih Salah

Anda memindahkan sistem staf dari PHP. Setiap query kini menggunakan `?`. Tiada satu pun input yang disambung ke dalam SQL. Juruaudit keselamatan gembira.

Kemudian tiga tiket masuk:

1. "Butang **Susun ikut nama** tidak berbuat apa-apa."
2. "Saya cari `_` dan semua orang keluar."
3. "Saya tanda tiga staf, tetapi hanya seorang dipaparkan."

```rust
use sqlx::MySqlPool;

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;

    let susun: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users ORDER BY ?").bind("name").fetch_all(&pool).await?;
    println!("susun ikut nama : {susun:?}");

    let cari: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users WHERE name LIKE ?").bind("%_%").fetch_all(&pool).await?;
    println!("cari \"_\"        : {cari:?}");

    let tanda: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users WHERE id IN (?)").bind("1,3,5").fetch_all(&pool).await?;
    println!("id 1, 3 dan 5   : {tanda:?}");
    Ok(())
}
```

```text
susun ikut nama : ["Siti", "Amin", "Mei", "Kumar", "A_Test"]
cari "_"        : ["Siti", "Amin", "Mei", "Kumar", "A_Test"]
id 1, 3 dan 5   : ["Siti"]
```

Tiada ralat. Tiada amaran. Tiga jawapan yang salah.

`?` bukan "tempat untuk apa-apa". Ia tempat untuk **satu nilai**. Bab ini tentang akibat ayat itu.

> 🐘 **Dari PHP:** `mysqli` memberi jawapan salah yang sama untuk `ORDER BY ?`. Ini cara MySQL berfungsi, bukan kelemahan `sqlx`.

## 🤔 Fikir Dulu

1. `ORDER BY ?` dengan nilai `"name"`. MySQL menyusun ikut apa?
2. PHP dan Rust memanggil `NOW()` pada pelayan MySQL yang sama, pada saat yang sama. Adakah lajur `DATETIME` akan mengandungi nilai yang sama?
3. `WHERE name = ?`, dan anda bind **nombor** `0`. Berapa baris yang keluar?

<details>
<summary>💡 Jawapan</summary>

1. Ikut **teks** `'name'`, yang sama bagi setiap baris. Jadi tiada susunan. [Bab 2](#bab-2-apa-yang--tidak-boleh-gantikan-).
2. Tidak. Dalam ujian kami, ia berbeza **lapan jam**. [Bab 6](#bab-6-dua-bahasa-satu-pangkalan-data-).
3. **Semuanya.** [Bab 3](#bab-3-nilai-yang-pergi-).
</details>

## 🗺️ Visual: Dua Perjalanan

```text
  sqlx::query("SELECT name FROM users WHERE id = ?").bind(3)

  Rust                                              MySQL
  ────                                              ─────
  1. PREPARE  "SELECT name … WHERE id = ?"   ─────► hurai SQL. Bentuknya kini TETAP:
                                                     jadual, lajur, syarat, susunan
             ◄───── "sedia. saya perlukan 1 nilai"

  2. EXECUTE  [3: INT]                       ─────► letak nilai ke dalam lubang
             ◄───── baris + JENIS setiap lajur       (tidak dihurai sebagai SQL)

  3. sqlx membandingkan jenis lajur dengan jenis Rust
        INT → i32 ✓      DECIMAL → f64 ✗ Err
```

Dua fakta daripada gambar ini menjelaskan hampir semua isi bab:

- Nilai tiba **selepas** SQL dihurai. Jadi ia tidak boleh mengubah bentuk query. Itu sebabnya ia selamat, dan itu juga sebabnya `ORDER BY ?` gagal.
- Jenis disemak pada **kedua-dua** arah, semasa program berjalan.

## 📌 Analogi: Borang Bercetak

| Borang di kaunter | Prepared statement |
|---|---|
| Borang yang sudah dicetak | SQL selepas `PREPARE` |
| Petak kosong | `?` |
| Tulis dalam petak | `.bind(nilai)` |
| Tulis "batalkan borang ini" dalam petak Nama | input jahat: ia hanya menjadi nama yang pelik |
| Tidak boleh menambah petak dengan pen | `IN (?)` tidak menjadi tiga nilai |
| Kerani memulangkan borang jika petak tarikh berisi nama | semakan jenis |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana `prepare`, `bind_param` dan `fetch` ditulis dalam `sqlx`? |
| 2 | Apa yang `?` tidak boleh gantikan? |
| 3 | Apa yang berlaku kepada nilai yang dihantar? |
| 4 | Apa jenis Rust bagi setiap lajur? |
| 5 | Bagaimana menulis banyak baris dengan selamat dan pantas? |
| 6 | Kenapa PHP dan Rust mendapat jawapan berbeza? |

---

## Persediaan

```bash
cargo add sqlx --features mysql,runtime-tokio,tls-rustls
cargo add tokio --features full
```

Buat pangkalan data **khas untuk latihan**, contohnya `latihan`. Jangan gunakan pangkalan data kerja: baris pertama di bawah membuang jadual `users`.

```sql
DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    name    VARCHAR(100) NOT NULL,
    email   VARCHAR(100) NOT NULL UNIQUE,
    jabatan VARCHAR(50)  NULL
);
INSERT INTO users (name, email, jabatan) VALUES
    ('Siti',   'siti@example.com',   'ICT'),
    ('Amin',   'amin@example.com',   'Kewangan'),
    ('Mei',    'mei@example.com',    'ICT'),
    ('Kumar',  'kumar@example.com',  NULL),
    ('A_Test', 'a_test@example.com', 'ICT');
```

```bash
export DATABASE_URL='mysql://buku:kata@127.0.0.1:3306/latihan'      # Bash
$env:DATABASE_URL = 'mysql://buku:kata@127.0.0.1:3306/latihan'      # PowerShell
```

Contoh dalam Bab 5 menambah baris. Jalankan fail SQL itu semula untuk mendapat output yang sama.

> ⚠️ **Kata laluan dengan `@`, `#` atau `/` mesti dikodkan dalam URL.** `mysql://a:p@ss#1@h/db` tidak memberi ralat. `sqlx` membacanya sebagai hos bernama `ss`, tanpa pangkalan data. Tulis `p%40ss%231`, atau elakkan URL: `MySqlConnectOptions::new().host("h").username("a").password("p@ss#1").database("db")`.

---

# BAB 1: Empat Cara Mengambil 🎣

```rust
use sqlx::MySqlPool;

#[derive(sqlx::FromRow)]
struct User {
    id: i32,
    name: String,
    jabatan: Option<String>, // lajur ini boleh NULL
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;

    // Banyak baris
    let ict: Vec<User> = sqlx::query_as("SELECT id, name, jabatan FROM users WHERE jabatan = ? ORDER BY id")
        .bind("ICT")
        .fetch_all(&pool)
        .await?;
    println!("fetch_all      {} orang, pertama {} ({:?})", ict.len(), ict[0].name, ict[0].jabatan);

    // Satu baris yang mungkin tiada
    let tiada: Option<User> = sqlx::query_as("SELECT id, name, jabatan FROM users WHERE id = ?")
        .bind(99)
        .fetch_optional(&pool)
        .await?;
    println!("fetch_optional {:?}", tiada.map(|u| u.id));

    // Satu baris yang MESTI ada
    let ralat = sqlx::query("SELECT id FROM users WHERE id = ?").bind(99).fetch_one(&pool).await.unwrap_err();
    println!("fetch_one      {ralat:?}");

    // Satu nilai sahaja
    let berapa: i64 = sqlx::query_scalar("SELECT COUNT(*) FROM users").fetch_one(&pool).await?;
    println!("query_scalar   {berapa}");
    Ok(())
}
```

```text
fetch_all      3 orang, pertama Siti (Some("ICT"))
fetch_optional None
fetch_one      RowNotFound
query_scalar   5
```

| `mysqli` | `sqlx` |
|---|---|
| `$db->prepare($sql)` | `sqlx::query(sql)`, `query_as` untuk struct, `query_scalar` untuk satu lajur |
| `$stmt->bind_param('si', $a, $b)` | `.bind(a).bind(b)`: jenis datang daripada nilai |
| `$stmt->execute()` | `.execute(&pool).await?` |
| `get_result()->fetch_all()` | `.fetch_all(&pool).await?` |
| `fetch_assoc()` sekali, kemudian semak `null` | `.fetch_optional(&pool).await?` |
| `bind_result($name, $email)` | `#[derive(sqlx::FromRow)]`, dipadankan ikut **nama lajur** |
| `$stmt->insert_id` | `r.last_insert_id()` |
| `$stmt->affected_rows` | `r.rows_affected()`, dengan [satu perbezaan](#bab-5-menulis-) |
| `if (!$stmt) echo $db->error` | `?`. PHP 8.1 ke atas pun melontar *exception* secara lalai |

> ⚠️ **`fetch_one` tidak merungut jika ada banyak baris.** Ia mengambil yang pertama. Jika satu baris sahaja yang masuk akal, biar `WHERE` pada lajur `UNIQUE` yang menjaminnya.

### Set data yang besar

`fetch_all` menyimpan semua baris dalam memori. `fetch` memberi satu baris pada satu masa:

```rust,ignore
use futures::TryStreamExt; // cargo add futures

let mut baris = sqlx::query_as::<_, User>("SELECT id, name, jabatan FROM users").fetch(&pool);
while let Some(u) = baris.try_next().await? {
    println!("{}", u.name);
}
```

Satu sambungan digunakan sehingga gelung selesai. Jangan membuat kerja yang lama di dalamnya.

---

# BAB 2: Apa yang ? Tidak Boleh Gantikan 🚫

| Mahu | Tulis `?` di situ | Yang sebenarnya berlaku |
|---|---|---|
| nilai dalam `WHERE`, `SET`, `VALUES`, `LIMIT` | ✅ | berfungsi |
| nama lajur dalam `ORDER BY` | ❌ | **senyap**, tidak menyusun |
| senarai dalam `IN` | ❌ | **senyap**, satu nilai sahaja |
| nama jadual | ❌ | ralat 1064 |
| `ASC` atau `DESC` | ❌ | ralat 1064 |

Dua baris di tengah lebih bahaya daripada dua yang akhir.

### Nama lajur: senarai yang dibenarkan

Pilih SQL daripada senarai tetap. Input pengguna hanya **memilih**; ia tidak pernah menjadi SQL:

```rust,ignore
let sql = match susun {
    "nama" => "SELECT id, name, jabatan FROM users ORDER BY name, id",
    "email" => "SELECT id, name, jabatan FROM users ORDER BY email",
    _ => "SELECT id, name, jabatan FROM users ORDER BY id",
};
```

### `IN`: satu `?` bagi setiap nilai

```rust
use sqlx::{AssertSqlSafe, MySqlPool};

async fn ikut_id(pool: &MySqlPool, ids: &[i32]) -> Result<Vec<String>, sqlx::Error> {
    if ids.is_empty() {
        return Ok(Vec::new()); // `IN ()` ialah ralat sintaks dalam MySQL
    }
    let tanda = vec!["?"; ids.len()].join(", ");
    let sql = format!("SELECT name FROM users WHERE id IN ({tanda}) ORDER BY id");

    let mut q = sqlx::query_scalar(AssertSqlSafe(sql));
    for id in ids {
        q = q.bind(id);
    }
    q.fetch_all(pool).await
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;
    println!("{:?}", ikut_id(&pool, &[1, 3, 5]).await?);
    println!("{:?}", ikut_id(&pool, &[]).await?);
    Ok(())
}
```

```text
["Siti", "Mei", "A_Test"]
[]
```

`AssertSqlSafe` ialah janji **anda** bahawa teks itu tidak mengandungi input. Di sini ia benar: yang disambung hanyalah `?`. Untuk penapis yang lebih kompleks, `QueryBuilder` dengan `push_bind` melakukan kerja yang sama: [Web Security](web_security.md).

> ⚠️ Edisi lama bab ini mencadangkan crate `sqlx-in`. **Crate itu tidak wujud** di crates.io semasa kami menyemak. Nama yang dicadangkan oleh buku, blog atau AI tetapi belum didaftarkan boleh didaftarkan oleh sesiapa, termasuk penyerang. Semak crates.io sebelum `cargo add`.
>
> Edisi lama juga mencadangkan "tapis dalam Rust selepas `fetch_all`". Itu membawa seluruh jadual merentas rangkaian untuk tiga baris.

### `LIKE`: nilai yang mempunyai bahasa sendiri

`?` menghalang injection. Ia tidak menghalang `%` dan `_`, kerana kedua-duanya memang sebahagian daripada **nilai** corak. Untuk carian teks biasa, *escape* dahulu:

```rust
use sqlx::MySqlPool;

/// Sebarang teks menjadi corak "mengandungi teks ini".
fn mengandungi(teks: &str) -> String {
    // `\` dahulu. Jika tidak, `\` yang baru ditambah akan digandakan
    let teks = teks.replace('\\', r"\\").replace('%', r"\%").replace('_', r"\_");
    format!("%{teks}%")
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;
    for teks in ["a", "_", "%"] {
        let nama: Vec<String> = sqlx::query_scalar("SELECT name FROM users WHERE name LIKE ? ORDER BY id")
            .bind(mengandungi(teks))
            .fetch_all(&pool)
            .await?;
        println!("{teks} → {nama:?}");
    }
    Ok(())
}
```

```text
a → ["Amin", "Kumar", "A_Test"]
_ → ["A_Test"]
% → []
```

`"a"` menemui `Amin` dan `A_Test` juga: *collation* lalai MySQL tidak membezakan huruf besar dan kecil. Perbandingan `==` dalam Rust membezakannya.

---

# BAB 3: Nilai yang Pergi 📤

`bind_param('i', $x)` menukar `$x` kepada integer. `.bind(x)` menghantar `x` **mengikut jenisnya**, dan MySQL yang memutuskan cara membandingkan.

```rust
use sqlx::MySqlPool;

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;

    let nombor: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users WHERE name = ?").bind(0).fetch_all(&pool).await?;
    println!("name = 0        {nombor:?}");

    let teks: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users WHERE id = ?").bind("1abc").fetch_all(&pool).await?;
    println!("id = \"1abc\"     {teks:?}");

    let sama: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users WHERE jabatan = ?").bind(None::<String>).fetch_all(&pool).await?;
    let selamat: Vec<String> =
        sqlx::query_scalar("SELECT name FROM users WHERE jabatan <=> ?").bind(None::<String>).fetch_all(&pool).await?;
    println!("jabatan = NULL  {sama:?}\njabatan <=> NULL {selamat:?}");

    let kurang = sqlx::query("SELECT id FROM users WHERE id = ? OR id = ?").bind(1).fetch_all(&pool).await;
    println!("satu bind, dua ? → Err: {}", kurang.is_err());
    Ok(())
}
```

```text
name = 0        ["Siti", "Amin", "Mei", "Kumar", "A_Test"]
id = "1abc"     ["Siti"]
jabatan = NULL  []
jabatan <=> NULL ["Kumar"]
satu bind, dua ? → Err: true
```

- **`name = 0` memulangkan semua orang.** MySQL menukar setiap nama kepada nombor. `'Siti'` menjadi 0. PHP dengan `'i'` memberi hasil yang sama.
- **`id = "1abc"` menemui id 1.** Jangan bind `id` yang masih `String` dari URL. Gunakan `Path<i32>`, dan teks seperti itu ditolak di pintu.
- **`= NULL` tidak pernah benar.** `<=>` ialah `=` yang memahami `NULL`.
- **Bilangan `?` disemak semasa berjalan**, bukan semasa compile. `query!` menyemaknya semasa compile: [CRUD](crud.md).

Dalam `UPDATE` dan `DELETE`, mod ketat MySQL menolak dua kes pertama dengan ralat 1292. Dalam `SELECT` ia senyap.

Peraturan: **jenis Rust yang anda bind sepadan dengan jenis lajur.** `id: i32` untuk `INT`. `&str` untuk `VARCHAR`.

---
# BAB 4: Nilai yang Kembali 📥

PHP memberi teks atau nombor, dan anda jarang bertanya. `sqlx` bertanya setiap kali.

```rust
use rust_decimal::Decimal;
use sqlx::MySqlPool;

/// Ayat selepas ": " yang terakhir: sebab yang sebenar.
fn sebab<T: std::fmt::Debug>(r: Result<T, sqlx::Error>) -> String {
    match r {
        Ok(v) => format!("Ok({v:?})"),
        Err(e) => format!("Err: {}", e.to_string().split(": ").last().unwrap_or_default()),
    }
}

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;

    let r = sqlx::query_scalar::<_, u64>("SELECT COUNT(*) FROM users").fetch_one(&pool).await;
    println!("COUNT → u64      {}", sebab(r));
    let r = sqlx::query_scalar::<_, i64>("SELECT SUM(id) FROM users").fetch_one(&pool).await;
    println!("SUM → i64        {}", sebab(r));
    let r = sqlx::query_scalar::<_, Decimal>("SELECT SUM(id) FROM users").fetch_one(&pool).await;
    println!("SUM → Decimal    {}", sebab(r));
    let r = sqlx::query_scalar::<_, Decimal>("SELECT SUM(id) FROM users WHERE id > 99").fetch_one(&pool).await;
    println!("SUM tiada baris  {}", sebab(r));
    let r = sqlx::query_scalar::<_, f64>("SELECT CAST(12.50 AS DECIMAL(10,2))").fetch_one(&pool).await;
    println!("DECIMAL → f64    {}", sebab(r));
    let r = sqlx::query_scalar::<_, String>("SELECT jabatan FROM users WHERE id = 4").fetch_one(&pool).await;
    println!("NULL → String    {}", sebab(r));
    Ok(())
}
```

(Perlu `cargo add rust_decimal`, dan ciri `rust_decimal` pada `sqlx`.)

```text
COUNT → u64      Err: mismatched types; Rust type `u64` (as SQL type `BIGINT UNSIGNED`) is not compatible with SQL type `BIGINT`
SUM → i64        Err: mismatched types; Rust type `i64` (as SQL type `BIGINT`) is not compatible with SQL type `DECIMAL`
SUM → Decimal    Ok(15)
SUM tiada baris  Err: unexpected null; try decoding as an `Option`
DECIMAL → f64    Err: mismatched types; Rust type `f64` (as SQL type `DOUBLE`) is not compatible with SQL type `DECIMAL`
NULL → String    Err: unexpected null; try decoding as an `Option`
```

`SUM` bagi lajur integer ialah `DECIMAL`, dan `NULL` jika tiada baris. Dua kejutan dalam satu fungsi. Untuk wang yang disimpan sebagai sen dalam `BIGINT`:

```sql
SELECT CAST(COALESCE(SUM(gaji_sen), 0) AS SIGNED) FROM staf WHERE jabatan = ?
```

### Jadual jenis

Setiap baris diuji dengan membaca satu lajur sebenar:

| MySQL | Rust | Nota |
|---|---|---|
| `TINYINT` … `BIGINT` | `i8` … `i64` | yang lebih besar diterima: `INT` → `i64`. Yang lebih kecil diterima, dan gagal jika nilai tidak muat |
| `… UNSIGNED` | `u8` … `u64` | `INT UNSIGNED` → `i32` **atau** `i64` ialah `Err` |
| `TINYINT(1)`, `BOOLEAN`, `BIT(1)` | `bool` | |
| `FLOAT`, `DOUBLE` | `f32`, `f64` | bukan untuk wang |
| `DECIMAL` | `rust_decimal::Decimal` | ciri `rust_decimal`. `f64` dan `String` ialah `Err` |
| `CHAR`, `VARCHAR`, `TEXT`, `ENUM` | `String` | |
| `BLOB`, `BINARY`, `VARBINARY` | `Vec<u8>` | `String` ialah `Err` |
| `DATE` | `chrono::NaiveDate` | ciri `chrono` |
| `DATETIME` | `chrono::NaiveDateTime` | `DateTime<Utc>` juga **diterima**. [Bab 6](#bab-6-dua-bahasa-satu-pangkalan-data-) |
| `TIMESTAMP` | `chrono::DateTime<Utc>` | `NaiveDateTime` ialah `Err` |
| `TIME` | `chrono::NaiveTime` | `TIME` boleh menyimpan `25:00:00`; itu `Err`. Tempoh: `sqlx::mysql::types::MySqlTime` |
| `YEAR` | `u16` | |
| `JSON` | `serde_json::Value` atau `sqlx::types::Json<T>` | `String` ialah `Err` |
| lajur yang boleh `NULL` | `Option<T>` | tanpanya, program gagal pada baris `NULL` **pertama** |

Semakan ini berlaku semasa baris dibaca. Lajur tanpa `Option` boleh lulus ujian selama setahun, sehingga seseorang mengosongkan medan itu.

---

# BAB 5: Menulis ✍️

```rust
use sqlx::{MySql, MySqlPool, QueryBuilder};

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let pool = MySqlPool::connect(&url).await?;

    let r = sqlx::query("INSERT INTO users (name, email) VALUES (?, ?)")
        .bind("Devi")
        .bind("devi@example.com")
        .execute(&pool)
        .await?;
    println!("id baharu {}", r.last_insert_id());

    // Nilai yang sama: baris itu dijumpai, tetapi tidak berubah
    let r = sqlx::query("UPDATE users SET name = ? WHERE id = ?").bind("Siti").bind(1).execute(&pool).await?;
    println!("rows_affected {}", r.rows_affected());

    // Kekangan UNIQUE ialah semakan yang tidak boleh dipintas oleh dua permintaan serentak
    let dua_kali = sqlx::query("INSERT INTO users (name, email) VALUES (?, ?)")
        .bind("Devi")
        .bind("devi@example.com")
        .execute(&pool)
        .await;
    match dua_kali {
        Err(e) if e.as_database_error().is_some_and(|d| d.is_unique_violation()) => println!("email sudah digunakan"),
        lain => println!("{}", lain?.rows_affected()),
    }

    // Transaksi: `?` yang keluar awal, atau `drop`, menggulung balik
    {
        let mut tx = pool.begin().await?;
        sqlx::query("DELETE FROM users").execute(&mut *tx).await?;
    } // tiada commit
    let n: i64 = sqlx::query_scalar("SELECT COUNT(*) FROM users").fetch_one(&pool).await?;
    println!("selepas transaksi tanpa commit: {n} orang");

    // Sisipan pukal: satu INSERT, banyak baris
    let baharu = [("Farid", "farid@example.com"), ("Gopal", "gopal@example.com"), ("Hana", "hana@example.com")];
    let mut q = QueryBuilder::<MySql>::new("INSERT INTO users (name, email) ");
    q.push_values(baharu, |mut baris, (nama, email)| {
        baris.push_bind(nama).push_bind(email);
    });
    println!("pukal {}", q.build().execute(&pool).await?.rows_affected());
    Ok(())
}
```

```text
id baharu 6
rows_affected 1
email sudah digunakan
selepas transaksi tanpa commit: 6 orang
pukal 3
```

> 🐘 **`rows_affected` ≠ `affected_rows`.** Bagi `UPDATE` yang tidak mengubah apa-apa, `mysqli` memberi 0 dan `sqlx` memberi 1. Kod PHP `if ($stmt->affected_rows === 0) { … "tidak berubah" }` mempunyai maksud lain selepas dipindahkan. Sebabnya: [CRUD](crud.md).

### 1000 baris, tiga cara

Diukur pada komputer kami, build debug, MySQL pada mesin yang sama:

| Cara | Masa | Jika baris ke-500 gagal |
|---|---|---|
| gelung `INSERT` | kira-kira 1.1 s | 499 baris tertinggal |
| gelung di dalam satu transaksi | kira-kira 0.2 s | tiada apa-apa tertinggal |
| satu `INSERT` dengan `push_values` | kira-kira 12 ms | tiada apa-apa tertinggal |

Gelung biasa lambat kerana setiap `INSERT` ialah satu transaksi, dan setiap transaksi menunggu cakera. Merentas rangkaian, jurang antara baris kedua dan ketiga menjadi lebih besar.

Dua had `push_values`:

- **65,535 `?`** bagi satu statement. Dua lajur bermakna 32,767 baris. Pecahkan dengan `chunks`.
- **Senarai kosong.** Build debug panic dengan `No value being pushed`. Build release menghantar SQL yang tidak sah. Semak `is_empty()` dahulu.

---

# BAB 6: Dua Bahasa, Satu Pangkalan Data 🌏

Kebanyakan pemindahan berlaku sedikit demi sedikit. Untuk beberapa bulan, PHP dan Rust menulis ke dalam jadual yang **sama**. Di sinilah perbezaan yang paling mahal.

`sqlx` menetapkan dua perkara pada setiap sambungan yang tidak ditetapkan oleh `mysqli`:

```rust
use sqlx::MySqlPool;
use sqlx::mysql::MySqlConnectOptions;

#[tokio::main]
async fn main() -> Result<(), sqlx::Error> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let biasa: MySqlConnectOptions = url.parse()?;
    let macam_php = biasa.clone().timezone(None::<String>).pipes_as_concat(false);

    for (nama, tetapan) in [("mysqli", macam_php), ("sqlx", biasa)] {
        let pool = MySqlPool::connect_with(tetapan).await?;
        let beza: i64 =
            sqlx::query_scalar("SELECT TIMESTAMPDIFF(HOUR, UTC_TIMESTAMP(), NOW())").fetch_one(&pool).await?;
        let atau: Vec<String> =
            sqlx::query_scalar("SELECT name FROM users WHERE jabatan = 'Kewangan' || name = 'Mei' ORDER BY id")
                .fetch_all(&pool)
                .await?;
        println!("{nama:<6} NOW() = UTC{beza:+}   || → {atau:?}");
    }
    Ok(())
}
```

```text
mysqli NOW() = UTC+8   || → ["Amin", "Mei"]
sqlx   NOW() = UTC+0   || → ["Siti", "Amin", "Mei", "A_Test"]
```

Pelayan kami menggunakan waktu Malaysia. Program ini meniru sambungan `mysqli`; kami mengesahkan kedua-dua hasilnya dengan PHP yang sebenar.

### `NOW()`: lapan jam

`sqlx` menetapkan zon masa sambungan kepada `+00:00`. PHP menggunakan zon pelayan.

| Lajur | PHP menulis `NOW()` pada 22:07 | Rust menulis `NOW()` pada saat yang sama |
|---|---|---|
| `TIMESTAMP` | betul | betul: MySQL menyimpan UTC bagi kedua-duanya |
| `DATETIME` | `22:07` | **`14:07`** |

Lajur `DATETIME` tidak ingat zon. Selepas seminggu, separuh barisnya lewat lapan jam, dan tiada tanda yang mana. Lebih teruk: `DateTime<Utc>` menerima `DATETIME` tanpa ralat. Nilai `22:07` yang ditulis oleh PHP dibaca sebagai 22:07 **UTC**, iaitu 6:07 pagi esok di Kuala Lumpur.

| Keadaan | Buat |
|---|---|
| Jadual baharu | `TIMESTAMP` dan `DateTime<Utc>`, bagi masa sesuatu **berlaku**. Had `TIMESTAMP` ialah Januari 2038, jadi tarikh tamat kontrak atau persaraan memerlukan `DATE` atau `DATETIME` |
| `DATETIME` yang dikongsi dengan PHP dan mengandungi waktu Malaysia | jangan guna `NOW()` dari Rust. Kira waktu Malaysia dengan `chrono-tz`, dan bind `NaiveDateTime` |
| Mahu sambungan menggunakan `+08:00` | `.timezone(Some("+08:00".to_string()))`, **dan** jangan gunakan `DateTime<Utc>` langsung. Dokumentasi `sqlx` memberi amaran bahawa nilainya akan teranjak |

### `||`: atau, atau sambung?

Dalam sambungan `mysqli` lalai, `||` bermaksud `OR`. `sqlx` menghidupkan `PIPES_AS_CONCAT`, dan `||` menjadi **penyambung teks**, seperti dalam SQL piawai. Query yang disalin daripada PHP masih sah, dan memulangkan baris yang lain. Bayangkan ia `DELETE`.

Sebelum memindahkan: cari `||` dan `&&` dalam SQL lama, dan tulis `OR` dan `AND`.

---

# 🔬 Di Bawah Tabir: Apa yang MySQL Nampak

Kami menghidupkan log am MySQL dan menjalankan query yang sama tiga kali pada satu sambungan:

```text
Prepare  SELECT name FROM users WHERE id = ?
Execute  SELECT name FROM users WHERE id = 1
Execute  SELECT name FROM users WHERE id = 2
Execute  SELECT name FROM users WHERE id = 3
```

1. **Satu `Prepare`, tiga `Execute`.** `sqlx` menyimpan statement bagi setiap sambungan, sehingga 100. Anda tidak perlu menyimpan `$stmt` sendiri.
2. **Teks SQL ialah kuncinya.** `IN (?, ?)` dan `IN (?, ?, ?)` ialah dua statement. Jika panjang senarai sentiasa berubah, ia menolak statement lain keluar. `.persistent(false)` tidak menyimpannya.
3. **Log am menunjukkan nilai.** Baris `Execute` mengandungi nilai yang sudah digabungkan, untuk dibaca manusia. Kata laluan dan nombor kad pengenalan boleh berada di situ.
4. **`raw_sql` tidak menyediakan apa-apa.** Ia menghantar teks terus, boleh mengandungi beberapa statement, dan tidak menerima `bind`. Gunakannya untuk skrip tetap anda sendiri sahaja.
5. **`sqlx` hanya menerima `&'static str`.** Teks yang sudah ada dalam kod sumber tidak mungkin datang daripada pengguna. Ralat 1 menunjukkan apa yang berlaku kepada `String`.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: E0277, SQL yang dibina dengan `format!`

```rust,compile_fail,E0277
use sqlx::MySqlPool;

async fn cari(pool: &MySqlPool, nama: &str) -> Result<Vec<(i32, String)>, sqlx::Error> {
    let sql = format!("SELECT id, name FROM users WHERE name = '{nama}'");
    sqlx::query_as(&sql).fetch_all(pool).await
}

fn main() {
    let _ = cari;
}
```

```text
error[E0277]: dynamic SQL strings should be audited for possible injections
   --> src\main.rs:5:20
    |
  5 |     sqlx::query_as(&sql).fetch_all(pool).await
    |     -------------- ^^^^ dynamic SQL string
    |     |
    |     required by a bound introduced by this call
    |
    = help: the trait `SqlSafeStr` is not implemented for `&std::string::String`
    = note: prefer literal SQL strings with bind parameters or `QueryBuilder` to add dynamic data to a query.
            To bypass this error, manually audit for potential injection vulnerabilities and wrap with `AssertSqlSafe()`.
            For details, see the docs for `SqlSafeStr`.
    = note: this trait is only implemented for `&'static str`, not all `&str` like the compiler error may suggest
```

**Betulkan:** `WHERE name = ?` dan `.bind(nama)`. Mesej itu turut menyebut `AssertSqlSafe`. Membalut `sql` ini dengannya akan mengkompil, dan menghidupkan semula injection. Dengan nama `' OR '1'='1`, versi itu memulangkan kelima-lima orang dalam ujian kami.

## Ralat 2: E0277, transaksi yang diberi terus

```rust,compile_fail,E0277
use sqlx::MySqlPool;

async fn padam(pool: &MySqlPool) -> Result<(), sqlx::Error> {
    let mut tx = pool.begin().await?;
    sqlx::query("DELETE FROM users").execute(&mut tx).await?;
    tx.commit().await
}

fn main() {
    let _ = padam;
}
```

```text
error[E0277]: the trait bound `&mut Transaction<'_, MySql>: Executor<'_>` is not satisfied
   --> src\main.rs:5:46
    |
  5 |     sqlx::query("DELETE FROM users").execute(&mut tx).await?;
    |                                      ------- ^^^^^^^ the trait `Executor<'_>` is not implemented for `&mut Transaction<'_, MySql>`
    |                                      |
    |                                      required by a bound introduced by this call
```

**Betulkan:** `execute(&mut *tx)`. `*tx` ialah sambungan di dalam transaksi itu. Jangan "betulkan" dengan `execute(pool)`: ia mengkompil, dan berjalan **di luar** transaksi.

## Ralat 3: E0277 dengan `!`, jenis yang tidak disebut

```rust,compile_fail,E0277
use sqlx::MySqlPool;

async fn kira(pool: &MySqlPool) -> Result<(), sqlx::Error> {
    let n = sqlx::query_scalar("SELECT COUNT(*) FROM users").fetch_one(pool).await?;
    println!("{n}");
    Ok(())
}

fn main() {
    let _ = kira;
}
```

```text
error[E0277]: the trait bound `!: sqlx::Decode<'_, MySql>` is not satisfied
   --> src\main.rs:4:62
    |
  4 |     let n = sqlx::query_scalar("SELECT COUNT(*) FROM users").fetch_one(pool).await?;
    |                                                              ^^^^^^^^^ the trait `sqlx::Decode<'_, MySql>` is not implemented for `!`
    = note: required for `(!,)` to implement `for<'r> FromRow<'r, MySqlRow>`
```

`!` dalam mesej itu bermaksud pengkompil tidak menemui sebarang petunjuk jenis, lalu meneka jenis yang tidak pernah ada nilai. **Betulkan:** `let n: i64 = …`. SQL ialah teks biasa bagi pengkompil, jadi anda yang memberitahunya jenis itu.

## Ralat 4: lajur yang tiada dalam `SELECT`

```text
ColumnNotFound("email")
```

Struct mempunyai medan `email`, tetapi query hanya `SELECT name`. Ia mengkompil, dan gagal pada baris pertama. Jika jadual itu **kosong**, ia tidak gagal. **Betulkan:** senaraikan lajur, dan uji dengan sekurang-kurangnya satu baris. `SELECT *` juga lulus, tetapi membawa lajur yang tidak diperlukan, termasuk hash kata laluan.

## Ralat 5: jenis lajur yang tidak sepadan

```text
mismatched types; Rust type `f64` (as SQL type `DOUBLE`) is not compatible with SQL type `DECIMAL`
```

**Betulkan:** `Decimal`, bukan `CAST(… AS DOUBLE)`. Penukaran itu menghilangkan ralat, dan kemudian sen.

---

# ❓ Apa Jadi Kalau…?

**…saya bind `-1` untuk `LIMIT`?** Ralat 1690. Hadkan nilai itu dalam Rust: `had.clamp(1, 100)`.

**…saya bind input `' OR '1'='1` pada `WHERE name = ?`?** Tiada baris. MySQL mencari orang yang bernama begitu.

**…saya `bind` kemudian mengubah pemboleh ubah itu?** Tiada kesan: nilai sudah dihantar. Dalam PHP, `bind_param` menyimpan **rujukan**, jadi perubahan sebelum `execute()` diambil kira. Gelung PHP yang bergantung padanya mesti dipindahkan dengan `bind` di dalam gelung.

**…saya mahu tahu berapa baris, dan juga barisnya?** `fetch_all` kemudian `.len()`. `COUNT(*)` hanya jika anda tidak memerlukan barisnya.

**…saya guna `INSERT IGNORE` supaya email berulang tidak gagal?** Ia turut mengabaikan ralat lain, dan anda tidak tahu siapa yang tertinggal. Tangani `is_unique_violation()`.

---

# 🏗️ Makmal: Halaman Staf

Enam fungsi yang dipindahkan daripada PHP. Semuanya mengkompil. Semuanya salah.

Pemeriksa menggunakan `CREATE TEMPORARY TABLE`. Hanya sambungan itu yang melihatnya, dan ia hilang apabila program tamat. Jadual sebenar anda tidak disentuh.

## Kod Permulaan

`cargo new halaman-staf`, `cargo add sqlx --features mysql,runtime-tokio,tls-rustls`, `cargo add tokio --features full`, kemudian `src/main.rs`:

```rust
use sqlx::{Connection, MySqlConnection};

type Hasil<T> = Result<T, sqlx::Error>;

/// Nama yang mengandungi `teks`, ikut id.
async fn cari(db: &mut MySqlConnection, teks: &str) -> Hasil<Vec<String>> {
    sqlx::query_scalar("SELECT nama FROM staf WHERE nama LIKE ? ORDER BY id")
        .bind(format!("%{teks}%"))
        .fetch_all(db)
        .await
}

/// Semua nama, disusun ikut `lajur`: "nama" atau "gred". Selainnya: ikut id.
async fn susun(db: &mut MySqlConnection, lajur: &str) -> Hasil<Vec<String>> {
    sqlx::query_scalar("SELECT nama FROM staf ORDER BY ?, id").bind(lajur).fetch_all(db).await
}

/// Nama bagi senarai id, ikut id.
async fn pilihan(db: &mut MySqlConnection, ids: &[i32]) -> Hasil<Vec<String>> {
    let ids: Vec<String> = ids.iter().map(i32::to_string).collect();
    sqlx::query_scalar("SELECT nama FROM staf WHERE id IN (?) ORDER BY id")
        .bind(ids.join(","))
        .fetch_all(db)
        .await
}

/// Nama dalam satu jabatan. `None`: yang belum ditempatkan.
async fn sejabatan(db: &mut MySqlConnection, jabatan: Option<&str>) -> Hasil<Vec<String>> {
    sqlx::query_scalar("SELECT nama FROM staf WHERE jabatan = ? ORDER BY id").bind(jabatan).fetch_all(db).await
}

/// Jumlah gaji satu jabatan, dalam sen. Jabatan kosong: 0.
async fn jumlah_gaji(db: &mut MySqlConnection, jabatan: &str) -> Hasil<i64> {
    sqlx::query_scalar("SELECT SUM(gaji_sen) FROM staf WHERE jabatan = ?").bind(jabatan).fetch_one(db).await
}

/// Tambah semua, atau tiada langsung.
async fn tambah(db: &mut MySqlConnection, baharu: &[(&str, i64)]) -> Hasil<()> {
    for (nama, gaji) in baharu {
        sqlx::query("INSERT INTO staf (nama, gred, gaji_sen) VALUES (?, 'N19', ?)")
            .bind(nama)
            .bind(gaji)
            .execute(&mut *db)
            .await?;
    }
    Ok(())
}

#[tokio::main]
async fn main() -> Hasil<()> {
    let url = std::env::var("DATABASE_URL").expect("DATABASE_URL belum ditetapkan");
    let mut db = MySqlConnection::connect(&url).await?;
    let db = &mut db;
    // TEMPORARY: hanya sambungan ini yang melihatnya, dan ia hilang apabila program tamat
    sqlx::raw_sql(
        r"CREATE TEMPORARY TABLE staf (
              id INT AUTO_INCREMENT PRIMARY KEY,
              nama VARCHAR(50) NOT NULL UNIQUE,
              gred VARCHAR(10) NOT NULL,
              jabatan VARCHAR(20) NULL,
              gaji_sen BIGINT NOT NULL
          );
          INSERT INTO staf (nama, gred, jabatan, gaji_sen) VALUES
              ('Siti', 'F41', 'ICT', 450000), ('Amin', 'N29', 'Kewangan', 280000),
              ('Mei_Ling', 'F29', 'ICT', 310050), ('Kumar', 'N19', NULL, 190000),
              ('Bonus 5%', 'A1', 'Kewangan', 100);",
    )
    .execute(&mut *db)
    .await?;

    let (peratus, garis) = (cari(db, "%").await, cari(db, "_").await);
    let (sebatang, biasa) = (cari(db, "\\").await, cari(db, "i").await);
    let (nama, gred, pelik) = (susun(db, "nama").await, susun(db, "gred").await, susun(db, "gaji_sen DESC").await);
    let (tiga, kosong) = (pilihan(db, &[5, 1, 3]).await, pilihan(db, &[]).await);
    let (ict, tiada) = (sejabatan(db, Some("ICT")).await, sejabatan(db, None).await);
    let (gaji, sifar) = (jumlah_gaji(db, "ICT").await, jumlah_gaji(db, "Arkib").await);
    let gagal = tambah(db, &[("Devi", 200000), ("Farid", 200000), ("Siti", 1)]).await;
    let selepas_gagal = susun(db, "id").await.map(|n| n.len());
    let jadi = tambah(db, &[("Devi", 200000), ("Farid", 200000)]).await;
    let selepas_jadi = susun(db, "id").await.map(|n| n.len());

    let sama = |hasil: &Hasil<Vec<String>>, mahu: &[&str]| hasil.as_ref().is_ok_and(|h| h == mahu);
    let semakan = [
        (
            "cari: % dan _ ialah huruf biasa",
            sama(&peratus, &["Bonus 5%"])
                && sama(&garis, &["Mei_Ling"])
                && sama(&sebatang, &[])
                && sama(&biasa, &["Siti", "Amin", "Mei_Ling"]),
        ),
        (
            "susun: ikut lajur yang dibenarkan sahaja",
            sama(&nama, &["Amin", "Bonus 5%", "Kumar", "Mei_Ling", "Siti"])
                && sama(&gred, &["Bonus 5%", "Mei_Ling", "Siti", "Kumar", "Amin"])
                && sama(&pelik, &["Siti", "Amin", "Mei_Ling", "Kumar", "Bonus 5%"]),
        ),
        ("pilihan: tiga id, dan tiada id", sama(&tiga, &["Siti", "Mei_Ling", "Bonus 5%"]) && sama(&kosong, &[])),
        ("sejabatan: termasuk yang NULL", sama(&ict, &["Siti", "Mei_Ling"]) && sama(&tiada, &["Kumar"])),
        ("jumlah gaji: 760050 dan 0", matches!(gaji, Ok(760050)) && matches!(sifar, Ok(0))),
        (
            "tambah: semua, atau tiada langsung",
            gagal.is_err() && matches!(selepas_gagal, Ok(5)) && jadi.is_ok() && matches!(selepas_jadi, Ok(7)),
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
    Ok(())
}
```

```text
[ ] cari: % dan _ ialah huruf biasa
[ ] susun: ikut lajur yang dibenarkan sahaja
[ ] pilihan: tiga id, dan tiada id
[ ] sejabatan: termasuk yang NULL
[ ] jumlah gaji: 760050 dan 0
[ ] tambah: semua, atau tiada langsung
0/6 lulus
```

## Tugasan

Jangan ubah tandatangan fungsi atau pemeriksa.

1. `cari`: `%`, `_` dan `\` ialah huruf biasa.
2. `susun`: menyusun, dan hanya ikut lajur yang dibenarkan.
3. `pilihan`: semua id, dan senarai kosong bukan ralat.
4. `sejabatan`: `None` menemui yang `NULL`.
5. `jumlah_gaji`: `i64`, dan 0 untuk jabatan yang tiada.
6. `tambah`: semua, atau tiada langsung.

<details>
<summary>💡 Petunjuk 1: dua yang senyap</summary>

`susun` dan `pilihan` tidak memulangkan `Err`. Cetak hasilnya, dan bandingkan dengan jadual dalam [Bab 2](#bab-2-apa-yang--tidak-boleh-gantikan-).
</details>

<details>
<summary>💡 Petunjuk 2: jumlah gaji</summary>

Cetak `Err` itu. Kemudian fikirkan apa yang `SUM` pulangkan apabila tiada baris. Ada dua masalah, dan satu baris SQL membetulkan kedua-duanya.
</details>

<details>
<summary>💡 Petunjuk 3: transaksi</summary>

`let mut tx = db.begin().await?;`, kemudian `.execute(&mut *tx)`. Tiada kod untuk menggulung balik: `drop` melakukannya. Jangan lupa baris terakhir.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Tambah `AssertSqlSafe` pada `use sqlx::{…}`, dan gantikan enam fungsi itu:

```rust,ignore
/// Nama yang mengandungi `teks`, ikut id.
async fn cari(db: &mut MySqlConnection, teks: &str) -> Hasil<Vec<String>> {
    // `\` dahulu. Jika tidak, `\` yang baru ditambah akan digandakan
    let teks = teks.replace('\\', r"\\").replace('%', r"\%").replace('_', r"\_");
    sqlx::query_scalar("SELECT nama FROM staf WHERE nama LIKE ? ORDER BY id")
        .bind(format!("%{teks}%"))
        .fetch_all(db)
        .await
}

/// Semua nama, disusun ikut `lajur`: "nama" atau "gred". Selainnya: ikut id.
async fn susun(db: &mut MySqlConnection, lajur: &str) -> Hasil<Vec<String>> {
    let sql = match lajur {
        "nama" => "SELECT nama FROM staf ORDER BY nama, id",
        "gred" => "SELECT nama FROM staf ORDER BY gred, id",
        _ => "SELECT nama FROM staf ORDER BY id",
    };
    sqlx::query_scalar(sql).fetch_all(db).await
}

/// Nama bagi senarai id, ikut id.
async fn pilihan(db: &mut MySqlConnection, ids: &[i32]) -> Hasil<Vec<String>> {
    if ids.is_empty() {
        return Ok(Vec::new());
    }
    let tanda = vec!["?"; ids.len()].join(", ");
    // Hanya `?` yang disambung ke dalam SQL. Nilai tetap melalui bind
    let sql = format!("SELECT nama FROM staf WHERE id IN ({tanda}) ORDER BY id");
    let mut q = sqlx::query_scalar(AssertSqlSafe(sql));
    for id in ids {
        q = q.bind(id);
    }
    q.fetch_all(db).await
}

/// Nama dalam satu jabatan. `None`: yang belum ditempatkan.
async fn sejabatan(db: &mut MySqlConnection, jabatan: Option<&str>) -> Hasil<Vec<String>> {
    sqlx::query_scalar("SELECT nama FROM staf WHERE jabatan <=> ? ORDER BY id").bind(jabatan).fetch_all(db).await
}

/// Jumlah gaji satu jabatan, dalam sen. Jabatan kosong: 0.
async fn jumlah_gaji(db: &mut MySqlConnection, jabatan: &str) -> Hasil<i64> {
    sqlx::query_scalar("SELECT CAST(COALESCE(SUM(gaji_sen), 0) AS SIGNED) FROM staf WHERE jabatan = ?")
        .bind(jabatan)
        .fetch_one(db)
        .await
}

/// Tambah semua, atau tiada langsung.
async fn tambah(db: &mut MySqlConnection, baharu: &[(&str, i64)]) -> Hasil<()> {
    let mut tx = db.begin().await?;
    for (nama, gaji) in baharu {
        sqlx::query("INSERT INTO staf (nama, gred, gaji_sen) VALUES (?, 'N19', ?)")
            .bind(nama)
            .bind(gaji)
            .execute(&mut *tx)
            .await?; // keluar di sini: `tx` di-drop, dan semuanya digulung balik
    }
    tx.commit().await
}
```

```text
[x] cari: % dan _ ialah huruf biasa
[x] susun: ikut lajur yang dibenarkan sahaja
[x] pilihan: tiga id, dan tiada id
[x] sejabatan: termasuk yang NULL
[x] jumlah gaji: 760050 dan 0
[x] tambah: semua, atau tiada langsung
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Empat daripada enam salah tanpa sebarang `Err`.** `?` memberi keselamatan. Ujian yang memberi jawapan yang betul.
- **Ujian memerlukan data yang menjengkelkan:** nama dengan `_`, jabatan `NULL`, senarai kosong. Dengan `Siti` dan `Amin` sahaja, versi asal `cari` nampak betul.
- **Kedudukan `AssertSqlSafe` mudah disemak.** `grep AssertSqlSafe` memberi senarai penuh tempat yang memerlukan mata kedua.

## 🏆 Cabaran

1. Tambah parameter arah kepada `susun`: `naik` atau `turun`. Berapa banyak SQL yang anda perlu tulis? Bila anda akan beralih kepada `enum`?
2. Tulis `tambah` dengan `QueryBuilder::push_values`. Apa yang perlu berlaku untuk senarai kosong?
3. Tulis `tambah` untuk 100,000 baris, dalam satu transaksi, dengan `chunks`.
4. Tambah `jumlah_semua` yang memulangkan `Vec<(Option<String>, i64)>` bagi setiap jabatan.
5. Cari satu fail PHP lama anda. Senaraikan setiap `NOW()`, `||` dan `affected_rows` di dalamnya.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Enam: tiga lajur (termasuk `id`) darab dua arah.

```rust,ignore
async fn susun(db: &mut MySqlConnection, lajur: &str, arah: &str) -> Hasil<Vec<String>> {
    let sql = match (lajur, arah) {
        ("nama", "turun") => "SELECT nama FROM staf ORDER BY nama DESC, id",
        ("nama", _) => "SELECT nama FROM staf ORDER BY nama, id",
        ("gred", "turun") => "SELECT nama FROM staf ORDER BY gred DESC, id",
        ("gred", _) => "SELECT nama FROM staf ORDER BY gred, id",
        (_, "turun") => "SELECT nama FROM staf ORDER BY id DESC",
        _ => "SELECT nama FROM staf ORDER BY id",
    };
    sqlx::query_scalar(sql).fetch_all(db).await
}
```

Enam masih boleh dibaca. Lajur keempat menjadikannya lapan, dan SQL yang panjang disalin lapan kali. Itulah masanya untuk `enum`, di mana setiap **bahagian** ditulis sekali:

```rust,ignore
#[derive(Clone, Copy)]
enum Lajur { Nama, Gred, Id }

#[derive(Clone, Copy)]
enum Arah { Naik, Turun }

async fn susun_enum(db: &mut MySqlConnection, lajur: Lajur, arah: Arah) -> Hasil<Vec<String>> {
    let lajur = match lajur {
        Lajur::Nama => "nama",
        Lajur::Gred => "gred",
        Lajur::Id => "id",
    };
    let arah = match arah {
        Arah::Naik => "ASC",
        Arah::Turun => "DESC",
    };
    // Kedua-duanya teks tetap dari `match` di atas. Tiada input pengguna
    let sql = format!("SELECT nama FROM staf ORDER BY {lajur} {arah}, id");
    sqlx::query_scalar(AssertSqlSafe(sql)).fetch_all(db).await
}
```

Teks daripada URL ditukar kepada `Lajur` di pintu masuk. `, id` di hujung kekal dalam kedua-dua versi: tanpanya, staf dengan gred yang sama boleh bertukar tempat antara dua permintaan. Setiap panggilan `susun` dalam pemeriksa memerlukan `"naik"` sebagai argumen baharu.

</details>

<details><summary>Jawapan 2</summary>

Tambah `MySql` dan `QueryBuilder` pada `use sqlx::{…}`:

```rust,ignore
async fn tambah(db: &mut MySqlConnection, baharu: &[(&str, i64)]) -> Hasil<()> {
    if baharu.is_empty() {
        return Ok(()); // tiada kerja, dan itu bukan kegagalan
    }
    let mut q = QueryBuilder::<MySql>::new("INSERT INTO staf (nama, gred, gaji_sen) ");
    q.push_values(baharu, |mut baris, (nama, gaji)| {
        baris.push_bind(*nama).push("'N19'").push_bind(*gaji);
    });
    q.build().execute(db).await?;
    Ok(())
}
```

Senarai kosong mesti menjadi `Ok`, seperti gelung asal yang tidak berpusing langsung. Tanpa semakan itu, `push_values` [panic dalam build debug](#1000-baris-tiga-cara), dan build release mendapat ralat 1064 daripada MySQL.

Transaksi tidak lagi diperlukan. Satu `INSERT` ialah satu statement: jika "Siti" berulang, tiada satu baris pun masuk. Pemeriksa kekal 6/6.

</details>

<details><summary>Jawapan 3</summary>

Namakan semula fungsi jawapan 2 kepada `sisip`, dan panggil ia bagi setiap kumpulan:

```rust,ignore
async fn tambah(db: &mut MySqlConnection, baharu: &[(&str, i64)]) -> Hasil<()> {
    let mut tx = db.begin().await?;
    for kumpulan in baharu.chunks(1_000) {
        sisip(&mut tx, kumpulan).await?;
    }
    tx.commit().await
}
```

Transaksi itu wajib semula: kini ada seratus statement. Kami meletakkan satu nama berulang dalam kumpulan **terakhir**. Dengan `tx`, tiada baris tertinggal. Tanpanya, 99,000 baris sudah masuk.

100,000 baris di komputer kami, build release, MySQL pada mesin yang sama, beberapa larian:

| Baris setiap kumpulan | Masa |
|---|---|
| 1 | 15 hingga 23 s |
| 100 | 1.4 hingga 1.5 s |
| 1,000 | 1.2 hingga 1.5 s |
| 10,000 | 1.2 hingga 1.3 s |
| 32,767 (had bagi dua `?`) | 1.3 hingga 1.4 s |

Hampir semua penjimatan datang daripada seratus baris yang pertama. Selepas itu, masa dihabiskan untuk memasukkan baris, bukan untuk perjalanan. Pilih nombor yang jauh daripada had 65,535 `?`: lajur ketiga yang ditambah tahun depan tidak patut memecahkannya.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
/// Jumlah gaji setiap jabatan, dalam sen. `None`: yang belum ditempatkan.
async fn jumlah_semua(db: &mut MySqlConnection) -> Hasil<Vec<(Option<String>, i64)>> {
    sqlx::query_as(
        "SELECT jabatan, CAST(SUM(gaji_sen) AS SIGNED) FROM staf GROUP BY jabatan ORDER BY jabatan",
    )
    .fetch_all(db)
    .await
}
```

```text
[(None, 190000), (Some("ICT"), 760050), (Some("Kewangan"), 280100)]
```

- `CAST` masih perlu: `SUM` ialah `DECIMAL`. `COALESCE` tidak. Setiap kumpulan ada sekurang-kurangnya satu baris, dan `gaji_sen` ialah `NOT NULL`.
- `GROUP BY` mengumpulkan semua `NULL` dalam **satu** kumpulan, walaupun `NULL = NULL` tidak benar dalam `WHERE`.
- Dengan `Vec<(String, i64)>`, query ini gagal sebaik sahaja seorang staf belum ditempatkan. `COALESCE(jabatan, 'Tiada')` mengelakkannya, tetapi "Tiada" kemudian tidak dapat dibezakan daripada jabatan yang benar-benar bernama begitu. Tukar `None` kepada teks semasa memaparkan.

</details>

<details><summary>Jawapan 5</summary>

Cari semuanya sekali gus. `CURDATE` dan `CURRENT_TIMESTAMP` mempunyai masalah zon yang sama seperti `NOW()`:

```bash
grep -rnE 'NOW\(|CURDATE\(|CURRENT_TIMESTAMP|\|\||affected_rows' --include='*.php' .
```

Contoh kecil:

```php
<?php
$stmt = $db->prepare("UPDATE users SET name = ?, dikemas = NOW() WHERE id = ? || email = ?");
$stmt->execute([$nama, $id, $emel]);
if (!$nama || $stmt->affected_rows === 0) {
    echo "Tiada perubahan";
}
```

`grep` memberi baris 2 dan 4. Nilai setiap jumpaan, bukan setiap baris:

| Jumpaan | Soalan | Dalam Rust |
|---|---|---|
| `NOW()`, baris 2 | lajur `dikemas` itu `TIMESTAMP` atau `DATETIME`? | `TIMESTAMP`: kekal. `DATETIME`: [bind waktu Malaysia](#now-lapan-jam) |
| dua palang, baris 2 | di dalam SQL? Ya | tulis `OR`. Jika tidak, ia [menyambung teks](#-atau-atau-sambung) |
| dua palang, baris 4 | di dalam SQL? Tidak, ini PHP | tiada kaitan |
| `affected_rows === 0`, baris 4 | bermaksud "tiada baris" atau "tidak berubah"? | `rows_affected()` hanya menjawab yang pertama |

Senarai anda lengkap apabila setiap jumpaan mempunyai satu keputusan, termasuk "tiada kaitan". SQL yang disambung daripada beberapa pemboleh ubah mudah terlepas daripada `grep`, jadi cari juga `query(` dan `prepare(`, dan baca SQL-nya dengan mata.

</details>

---

# ✅ Semak Kefahaman

**1. Ramal output.** `users` mempunyai lima baris. `SELECT COUNT(*) FROM users WHERE name = ?` dengan `.bind(0)`.

<details><summary>Jawapan</summary>

5. MySQL menukar setiap nama kepada nombor, dan nama tanpa digit di hadapan menjadi 0.
</details>

**2. Pilihan berganda.** Pengguna memilih lajur susunan. Apa yang selamat **dan** betul?

- A) `ORDER BY ?`  B) `format!("ORDER BY {lajur}")` dengan `AssertSqlSafe`  C) `match` kepada SQL tetap  D) buang tanda petik daripada `lajur`

<details><summary>Jawapan</summary>

**C.** A selamat tetapi tidak menyusun. B menyusun tetapi tidak selamat. D masih membenarkan `gaji_sen DESC` atau sebuah *subquery*.
</details>

**3. Cari bug.** `sqlx::query_scalar::<_, i64>("SELECT SUM(kuantiti) FROM pesanan")`.

<details><summary>Jawapan</summary>

`SUM` ialah `DECIMAL`, jadi ia sentiasa `Err`. Selepas `CAST`, ia masih gagal bagi jadual kosong, kerana `NULL`. Tulis `CAST(COALESCE(SUM(kuantiti), 0) AS SIGNED)`.
</details>

**4. Betulkan.** Skrip import memanggil `INSERT` 50,000 kali dan mengambil hampir seminit.

<details><summary>Jawapan</summary>

`push_values` dengan `chunks(1000)`, di dalam satu transaksi. Lebih pantas, dan kegagalan di tengah tidak meninggalkan separuh data.
</details>

**5. Terangkan.** Kenapa `?` tidak boleh menjadi nama jadual?

<details><summary>Jawapan</summary>

MySQL menghurai SQL semasa `PREPARE`, sebelum nilai tiba. Ia perlu tahu jadual dan lajur pada masa itu. Nilai tiba kemudian, dan hanya mengisi lubang.
</details>

**6. Senario.** Laporan "log masuk hari ini" menunjukkan sebahagian staf masuk pada pukul 12 malam. Sistem baharu Rust dilancarkan minggu lepas.

<details><summary>Jawapan</summary>

Rust memanggil `NOW()` pada sambungan UTC, ke dalam `DATETIME` yang diisi oleh PHP dengan waktu Malaysia. Pukul 8 pagi menjadi 00:00. Betulkan penulisannya dahulu, kemudian betulkan baris lama berdasarkan masa pelancaran dan siapa yang menulisnya.
</details>

---

# 📌 Intipati

- `?` menggantikan satu nilai. Bukan lajur, bukan jadual, bukan senarai.
- `ORDER BY ?` dan `IN (?)` gagal **tanpa ralat**.
- *Escape* `\`, `%` dan `_` untuk `LIKE`.
- Bind jenis yang sepadan dengan lajur.
- `SUM` ialah `DECIMAL`, dan `NULL` jika kosong. Lajur `NULL` ialah `Option`.
- Banyak baris: satu transaksi, satu `INSERT`.
- `sqlx` bukan `mysqli`: `NOW()` ialah UTC, `||` ialah sambung, dan `rows_affected` mengira baris yang sepadan.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [CRUD](crud.md) | **Seterusnya:** satu aplikasi penuh, dan `query!` |
| [Web Security](web_security.md) | injection, dan `QueryBuilder` untuk penapis |
| [DateTime](datetime_timezone.md) | waktu Malaysia dengan `chrono-tz` |
| [Currency](currency_handling_rust.md) | sen, `Decimal` dan lajur wang |
| [CSV](csv_manipulation.md) | dari mana 50,000 baris itu datang |
| [Error Handling](error_handling.md) | `sqlx::Error` kepada `AppError` |

---

# 📋 Rujukan Pantas: `mysqli` → `sqlx`

| Mahu | Tulis |
|---|---|
| kolam | `MySqlPool::connect(&url).await?` |
| banyak baris | `sqlx::query_as::<_, T>(sql).bind(x).fetch_all(&pool).await?` |
| mungkin tiada | `.fetch_optional(&pool).await?` |
| satu nilai | `sqlx::query_scalar::<_, i64>(sql).fetch_one(&pool).await?` |
| tulis | `sqlx::query(sql).bind(x).execute(&pool).await?` |
| id baharu | `.last_insert_id()` |
| baris sepadan | `.rows_affected()` |
| transaksi | `let mut tx = pool.begin().await?; … .execute(&mut *tx) … tx.commit().await?` |
| pukal | `QueryBuilder::<MySql>::new("INSERT INTO t (a) ").push_values(…)` |
| `IN` | satu `?` bagi setiap nilai, dan semak senarai kosong |
| `NULL` | `Option<T>`, dan `<=>` untuk membandingkan |
| berulang | `e.as_database_error().is_some_and(\|d\| d.is_unique_violation())` |
| tetapan sambungan | `url.parse::<MySqlConnectOptions>()?.timezone(…).pipes_as_concat(false)` |

---

*Juruaudit bertanya sama ada query itu selamat. Pengguna bertanya sama ada ia betul. Jawab kedua-duanya.* 🦀
