# 🎨 Askama: HTML yang Diperiksa Pengkompil

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Axum Guide](axum_guide.md)
>
> 🎯 **Anda akan boleh:**
> - terangkan apa yang diperiksa Askama semasa compile, dan apa yang tidak
> - tulis ungkapan, `if`, `for` dan `Option` dalam template
> - kongsi rangka halaman dengan `extends`, `include` dan `macro`
> - tulis penapis sendiri dengan `filter_fn`
> - pilih escape mengikut tempat: teks, atribut, URL, skrip
> - hantar HTML melalui Axum dengan status yang betul
> - baca dan betulkan 5 ralat `derive(Template)`
>
> ➡️ **Seterusnya:** [Prepared Statement (MySQLi → SQLx)](ps.md) · 🔗 **Berkaitan:** [Axum Guide](axum_guide.md), [CRUD](crud.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi Askama: sintaks, warisan, penapis dan escape.
> Handler dan `AppError` → [Axum](axum_guide.md). Borang, simpan dan padam → [CRUD](crud.md). XSS, CSP dan CSRF → [Web Security](web_security.md).
>
> Output daripada rustc 1.100.1, edition 2024, `askama` 0.16. Kebanyakan contoh meletakkan HTML terus dalam `source`, supaya anda boleh menjalankannya dengan satu fail. Projek sebenar menggunakan fail dalam `templates/`: [Bab 4](#bab-4-satu-rangka-banyak-halaman-). Setiap program dijalankan pada Windows 11 dan pada Ubuntu. Ralat pengkompil ialah petikan.

---

## 🎬 Senario: Pautan yang Lulus Semua Ujian

Portal staf membenarkan setiap orang menulis alamat laman web sendiri. Pasukan anda memilih Askama, kerana "kalau template compile, ia betul".

```rust
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = r#"<p>{{ nama }}</p> <a href="{{ laman }}">laman web</a>"#)]
struct Profil {
    nama: String,
    laman: String,
}

fn main() {
    let siti = Profil {
        nama: "<b>Siti</b>".into(),
        laman: "javascript:hantarCookie()".into(),
    };
    println!("{}", siti.render().unwrap());
}
```

```text
<p>&#60;b&#62;Siti&#60;/b&#62;</p> <a href="javascript:hantarCookie()">laman web</a>
```

Ia compile. Nama itu di-escape dengan sempurna. Pautan itu pula menjalankan kod penyerang sebaik sahaja seseorang mengkliknya.

Askama memeriksa **nama medan, jenis, dan sintaks template**. Ia meng-escape untuk **teks HTML**. Ia tidak tahu apa maksud `href`, `onclick` atau `<script>`. Bab ini mengajar apa yang pengkompil jaga, dan apa yang tinggal untuk anda.

> 🐘 **Dari PHP:** dalam PHP biasa, `<?= $nama ?>` tidak di-escape, dan `$nmaa` ialah amaran semasa berjalan. Dalam Blade atau Twig, escape automatik, tetapi salah eja masih muncul semasa berjalan. Askama menangkapnya semasa compile.

## 🤔 Fikir Dulu

1. Anda menulis `{{ nama_penuh }}`, tetapi medan itu bernama `nama`. Bila anda mengetahuinya?
2. `{{ emel }}` dengan `emel: Option<String>`. Apa yang dicetak untuk `None`?
3. Anda mengubah satu huruf dalam `staf.html` di pelayan. Bila pengguna melihatnya?

<details>
<summary>💡 Jawapan</summary>

1. Semasa `cargo build`. [Ralat 1](#ralat-1-medan-yang-tidak-wujud).
2. Tiada apa-apa, kerana ia tidak compile. [Bab 2](#bab-2-apa-yang-boleh-ditulis-).
3. Tidak akan. Template sudah menjadi sebahagian daripada binari. [Di Bawah Tabir](#ke-mana-perginya-fail-html).
</details>

## 🗺️ Visual: Template Menjadi Kod Rust

```text
  semasa compile                                       semasa berjalan
  ──────────────                                       ───────────────
  templates/staf.html ─┐
                       ├─► #[derive(Template)] ─► fn render(…) ─► String ─► Html(…)
  struct HalamanStaf ──┘          │
                                  ├─ medan salah?      ✗ ralat build
                                  ├─ {% endif %} hilang? ✗ ralat build
                                  └─ javascript: dalam href?  … tiada siapa menyemak
```

## 📌 Analogi: Borang Bercetak

| Kaunter | Askama |
|---|---|
| Borang bercetak dengan ruang kosong | template |
| Kerani yang mengisi ruang itu | struct |
| "Ruang 'Poskod' tiada dalam rekod anda" sebelum borang dicetak | ralat semasa compile |
| Kerani menyalin apa yang ditulis, dengan tepat dan kemas | escape |
| Kerani tidak menyemak sama ada alamat itu benar | konteks: tugas anda |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1 | Bagaimana struct menjadi HTML? |
| 2 | Apa yang boleh ditulis di dalam `{{ }}`? |
| 3 | Bagaimana mengulang dan memilih? |
| 4 | Bagaimana berkongsi rangka halaman? |
| 5 | Penapis apa yang ada? |
| 6 | Di mana escape tidak mencukupi? |
| 7 | Bagaimana menghantarnya melalui Axum? |

---

# BAB 1: Struct Ialah Senarai Ruang Kosong 📄

```bash
cargo add askama
```

```rust
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = "<h1>{{ tajuk }}</h1>\n{# nota ini tidak sampai ke pelayar #}\n<p>{{ jumlah }} orang</p>")]
struct Utama<'a> {
    tajuk: &'a str, // pinjam, jika handler masih memegangnya
    jumlah: usize,  // apa-apa yang ada Display
}

fn main() -> askama::Result<()> {
    let html = Utama { tajuk: "R&D", jumlah: 12 }.render()?;
    println!("{html}");
    Ok(())
}
```

```text
<h1>R&#38;D</h1>

<p>12 orang</p>
```

| Dalam `#[template(…)]` | Maksud |
|---|---|
| `path = "staf.html"` | fail dalam folder `templates/`, di sebelah `Cargo.toml` |
| `source = "…"`, `ext = "html"` | teks terus. Sesuai untuk ujian dan serpihan kecil |
| `escape = "none"` | matikan escape. `.txt` sudah begitu secara lalai |

**`ext` menentukan escape.** `.html` meng-escape. `.txt` tidak. Fail bernama `emel.txt` yang kemudian dihantar sebagai HTML ialah lubang.

`<!-- … -->` ialah komen HTML: ia sampai ke pelayar, dan `{{ }}` di dalamnya **masih dijalankan**. Untuk nota sendiri, guna `{# … #}`.

---

# BAB 2: Apa yang Boleh Ditulis 🔣

Di antara `{{` dan `}}`, anda menulis ungkapan. Ia **menyerupai** Rust. Ia bukan Rust sepenuhnya:

```rust
use askama::Template;

#[derive(Template)]
#[template(
    ext = "txt",
    source = r#"
medan:    {{ nama }}
kaedah:   {{ nama.len() }} {{ nama.to_uppercase() }}
kira:     {{ umur + 1 }} {{ skor[0] }}
Option:   {{ emel.as_deref().unwrap_or("(tiada)") }}
self:     {{ format!("{:.1}", self.purata) }}
sendiri:  {{ self.peringkat() }}
"#
)]
struct Contoh {
    nama: String,
    umur: u32,
    skor: Vec<u32>,
    emel: Option<String>,
    purata: f64,
}

impl Contoh {
    fn peringkat(&self) -> &'static str {
        if self.umur >= 60 { "warga emas" } else { "dewasa" }
    }
}

fn main() {
    let c = Contoh { nama: "Siti".into(), umur: 41, skor: vec![90], emel: None, purata: 87.26 };
    print!("{}", c.render().unwrap());
}
```

```text

medan:    Siti
kaedah:   4 SITI
kira:     42 90
Option:   (tiada)
self:     87.3
sendiri:  dewasa
```

| Ditulis | Askama 0.16 |
|---|---|
| `{{ emel }}` untuk `Option` | tidak compile: `Option` tiada `Display` |
| `{{ if aktif { "Ya" } else { "Tidak" } }}` | tidak compile. Guna `{% if %}` |
| `{{ staf.iter().map(\|s\| s.gaji) }}` | tidak compile: tiada *closure* |
| `{{ format!("{:.2}", gaji) }}` | tidak compile. Di dalam makro, tulis `self.gaji` |
| `{{ gaji * 1.06 }}` dengan `gaji: i64` | tidak compile, sama seperti Rust |

Peraturan yang memudahkan semuanya: **template memaparkan, Rust mengira.** Apabila ungkapan menjadi panjang, tulis kaedah pada struct itu. Kaedah boleh diuji. Ungkapan dalam template tidak.

---

# BAB 3: Pilih dan Ulang 🔁

```rust
use askama::Template;

struct Staf {
    nama: &'static str,
    aktif: bool,
    emel: Option<&'static str>,
}

#[derive(Template)]
#[template(
    ext = "html",
    source = r#"<ul>
{%- for s in staf %}
  <li class="{% if loop.index0 % 2 == 0 %}genap{% else %}ganjil{% endif %}">
    {{- loop.index }}. {{ s.nama }}
    {%- if !s.aktif %} (bercuti){% endif %}
    {%- if let Some(e) = s.emel %} {{ e }}{% endif %}
    {%- if loop.last %} ← akhir{% endif -%}
  </li>
{%- else %}
  <li>Tiada staf.</li>
{%- endfor %}
</ul>"#
)]
struct Senarai {
    staf: Vec<Staf>,
}

fn main() {
    let staf = vec![
        Staf { nama: "Siti", aktif: true, emel: Some("siti@example.com") },
        Staf { nama: "Ali", aktif: false, emel: None },
    ];
    println!("{}", Senarai { staf }.render().unwrap());
    println!("{}", Senarai { staf: vec![] }.render().unwrap());
}
```

```text
<ul>
  <li class="genap">1. Siti siti@example.com</li>
  <li class="ganjil">2. Ali (bercuti) ← akhir</li>
</ul>
<ul>
  <li>Tiada staf.</li>
</ul>
```

- `{% for %} … {% else %}` mengendalikan senarai kosong. Tulis ia setiap kali.
- `loop` ada `index` (dari 1), `index0`, `first`, `last` dan `cycle([…])`.
- `{% match x %}{% when Some with (e) %} … {% when None %} … {% endmatch %}` ada untuk enum.
- `{% let jumlah = staf.len() %}` memberi nama kepada satu nilai.
- **Tiada `{% while %}`.** Julat `{% for h in 1..=5 %}` ada.
- `{% for s in staf if s.aktif %}` menapis terus. `loop.index` mengira yang lulus tapisan sahaja.

**Tanda sengkang membuang ruang kosong.** `{%-` memakan ruang dan baris kosong di sebelah kiri. `-%}` memakan di sebelah kanan. HTML tidak kisah tentang ruang, tetapi e-mel teks dan `<pre>` kisah.

---

# BAB 4: Satu Rangka, Banyak Halaman 🏛️

Empat fail dalam `templates/`. Pertama, rangka yang dikongsi, `asas.html`:

```html
<!DOCTYPE html>
<html lang="ms">
<head>
  <meta charset="utf-8">
  <title>{% block tajuk %}Portal Staf{% endblock %}</title>
</head>
<body>
  <nav><a href="/">Utama</a> <a href="/staf">Staf</a></nav>
  <main>
    {%- block isi %}{% endblock %}
  </main>
</body>
</html>
```

`kad.html`: *macro* ialah fungsi yang memulangkan HTML, dengan nilai lalai:

```html
{% macro kad(tajuk, nilai, warna="kelabu") -%}
<div class="kad {{ warna }}"><b>{{ nilai }}</b> {{ tajuk }}</div>
{%- endmacro %}
```

`baris.html`: serpihan biasa:

```html
<li>{{ s.nama }} ({{ s.bahagian }})</li>
```

Dan `staf.html`, halaman yang menggunakan ketiga-tiganya:

```html
{% extends "asas.html" %}
{% import "kad.html" as ui %}

Teks ini di luar blok.

{% block tajuk %}Staf | {{ super() }}{% endblock %}

{% block isi %}
    {{ ui::kad(tajuk="orang", nilai=staf.len()) }}
    {{ ui::kad(tajuk="bercuti", nilai=cuti, warna="merah") }}
    <ul>
    {%- for s in staf %}
      {% include "baris.html" %}
    {%- endfor %}
    </ul>
{%- endblock %}
```

```rust,ignore
use askama::Template;

struct Staf {
    nama: String,
    bahagian: String,
}

#[derive(Template)]
#[template(path = "staf.html")]
struct HalamanStaf {
    staf: Vec<Staf>,
    cuti: usize,
}

fn main() -> askama::Result<()> {
    let halaman = HalamanStaf {
        staf: vec![
            Staf { nama: "Siti".into(), bahagian: "ICT".into() },
            Staf { nama: "Ali".into(), bahagian: "R&D".into() },
        ],
        cuti: 1,
    };
    println!("{}", halaman.render()?);
    Ok(())
}
```

```text
<!DOCTYPE html>
<html lang="ms">
<head>
  <meta charset="utf-8">
  <title>Staf | Portal Staf</title>
</head>
<body>
  <nav><a href="/">Utama</a> <a href="/staf">Staf</a></nav>
  <main>
    <div class="kad kelabu"><b>2</b> orang</div>
    <div class="kad merah"><b>1</b> bercuti</div>
    <ul>
      <li>Siti (ICT)</li>
      <li>Ali (R&#38;D)</li>
    </ul>
  </main>
</body>
</html>
```

| | Bila | Nampak pemboleh ubah halaman? |
|---|---|---|
| `{% extends %}` dan `{% block %}` | rangka luar halaman | ya |
| `{% include "x.html" %}` | serpihan yang dikongsi | ya, semuanya, termasuk `s` dari gelung |
| `{% import %}` dan `{% macro %}` | komponen dengan parameter | tidak. Hanya apa yang dihantar |

- **`Teks ini di luar blok` hilang**, tanpa ralat atau amaran. Dalam halaman yang ada `extends`, hanya kandungan `{% block %}` digunakan.
- `{{ super() }}` memasukkan kandungan blok induk.
- Nama blok yang salah eja **tidak** ditangkap: `{% block kandungn %}` menjadi blok baharu yang tidak pernah dipaparkan. Jika halaman kosong, semak itu dahulu.
- Tulis laluan penuh dari `templates/`, contohnya `bahagian/menu.html`. Askama turut mencari di sebelah fail
  yang memanggil, jadi nama pendek boleh terkena fail lain yang senama.

---

# BAB 5: Penapis 🔍

`{{ nilai|penapis }}`. Senarai yang ada **lebih pendek** daripada Jinja, dan banyak tutorial menyalin senarai Jinja:

| Ada | Contoh | Hasil |
|---|---|---|
| `upper`, `lower`, `capitalize`, `title`, `trim` | `"ali ahmad"\|title` | `Ali Ahmad` |
| `truncate(n)` | `"abcdefgh"\|truncate(3)` | `abc...` |
| `join(", ")` | `[3, 1, 2]\|join(", ")` | `3, 1, 2` |
| `format` | `"{:.1}"\|format(x)` | `1234.6` |
| `fmt` | `x\|fmt("{:.2}")` | `1234.57` |
| `urlencode_strict` | `"a b&c/d"\|urlencode_strict` | `a%20b%26c%2Fd` |
| `linebreaksbr` | `"a\nb"\|linebreaksbr` | `a<br/>b` |
| `json` (ciri `serde_json`) | [Bab 6](#data-untuk-javascript) | |
| `safe` | matikan escape: [Bab 6](#bab-6-escape-bergantung-pada-tempat-) | |

**Tiada** dalam 0.16, walaupun ada dalam Jinja: `round`, `abs`, `length`, `first`, `last`, `sort`, `reverse`, `replace`. Guna Rust: `v.len()`, `v.first()`, atau susun **sebelum** membina struct. `default` juga tidak membuka `Option`: tulis `unwrap_or`.

## Penapis Sendiri

Penapis yang tidak dikenali dicari dalam modul bernama `filters`:

```rust
use askama::Template;

mod filters {
    /// Sen kepada ringgit. Parameter kedua sentiasa `&dyn Values`.
    #[askama::filter_fn]
    pub fn ringgit(sen: &i64, _: &dyn askama::Values) -> askama::Result<String> {
        let tanda = if *sen < 0 { "-" } else { "" };
        let u = sen.unsigned_abs();
        Ok(format!("{tanda}RM{}.{:02}", u / 100, u % 100))
    }

    /// Parameter tambahan datang selepas itu.
    #[askama::filter_fn]
    pub fn jamak(n: &usize, _: &dyn askama::Values, unit: &str) -> askama::Result<String> {
        Ok(if *n == 0 { format!("tiada {unit}") } else { format!("{n} {unit}") })
    }
}

#[derive(Template)]
#[template(ext = "html", source = r#"{{ harga|ringgit }}, {{ stok|jamak("unit") }}, {{ aduan|jamak("aduan") }}"#)]
struct Barang {
    harga: i64,
    stok: usize,
    aduan: usize,
}

fn main() {
    println!("{}", Barang { harga: 1250, stok: 3, aduan: 0 }.render().unwrap());
}
```

```text
RM12.50, 3 unit, tiada aduan
```

Hasil penapis **masih di-escape**. Pemisah ribuan dan pembundaran: [Currency](currency_handling_rust.md). Tarikh dalam zon pengguna: [DateTime](datetime_timezone.md).

---

# BAB 6: Escape Bergantung pada Tempat 🛡️

Escape menukar lima aksara: `<`, `>`, `&`, `"` dan `'`. Itu mencukupi di dua tempat sahaja.

| Tempat | `{{ x }}` selamat? | Buat ini |
|---|---|---|
| `<p>{{ x }}</p>` | ✅ | |
| `<input value="{{ x }}">` | ✅ | **petikan itu wajib** |
| `<input value={{ x }}>` | ❌ `x onfocus=…` menambah atribut | tambah petikan |
| `href="?cari={{ x }}"` | ❌ `&` memulakan parameter baharu | `{{ x\|urlencode_strict }}` |
| `href="{{ url }}"` | ❌ `javascript:` | terima `https://` dan `http://` sahaja, dalam Rust |
| `onclick="f('{{ x }}')"` | ❌ [pelayar menyahkod dahulu](crud.md) | atribut `data-` |
| `<script>let x = "{{ x }}"</script>` | ❌ | atribut `data-` |

```rust
use askama::Template;

#[derive(Template)]
#[template(
    ext = "html",
    source = r#"
teks:      <p>{{ x }}</p>
petikan:   <input value="{{ x }}">
tiada:     <input value={{ x }}>
pautan:    <a href="?cari={{ x|urlencode_strict }}">
safe:      <p>{{ x|safe }}</p>
"#
)]
struct Tempat {
    x: &'static str,
}

fn main() {
    let serangan = r#"" autofocus onfocus=curi() "#;
    print!("{}", Tempat { x: serangan }.render().unwrap());
}
```

```text

teks:      <p>&#34; autofocus onfocus=curi() </p>
petikan:   <input value="&#34; autofocus onfocus=curi() ">
tiada:     <input value=&#34; autofocus onfocus=curi() >
pautan:    <a href="?cari=%22%20autofocus%20onfocus%3Dcuri%28%29%20">
safe:      <p>" autofocus onfocus=curi() </p>
```

Lihat baris `tiada:`. Escape berlaku, tetapi `autofocus` dan `onfocus=curi()` masih menjadi atribut, kerana **ruang** tidak di-escape.

## `safe` Ialah Janji Anda

`{{ x|safe }}` bermaksud "saya sudah memastikan HTML ini selamat". Untuk HTML daripada editor teks atau Markdown, bersihkan dengan `ammonia` **dalam Rust** dahulu. Cari `|safe` dalam setiap semakan kod. Bilangannya patut boleh dikira dengan jari.

## Data untuk JavaScript

Letakkan data dalam atribut `data-`, dan biar fail `.js` membacanya. Cara ini juga berfungsi dengan [CSP](web_security.md) yang melarang skrip sebaris.

```rust
use askama::Template;
use serde::Serialize;

#[derive(Serialize)]
struct Titik {
    bulan: &'static str,
    hadir: u32,
}

#[derive(Template)]
#[template(ext = "html", source = r#"<div id="carta" data-titik="{{ titik|json }}"></div>"#)]
struct Carta {
    titik: Vec<Titik>,
}

fn main() {
    let titik = vec![Titik { bulan: "Jan", hadir: 128 }, Titik { bulan: "<Feb>", hadir: 131 }];
    println!("{}", Carta { titik }.render().unwrap());
}
```

```text
<div id="carta" data-titik="[{&#34;bulan&#34;:&#34;Jan&#34;,&#34;hadir&#34;:128},{&#34;bulan&#34;:&#34;\u003cFeb\u003e&#34;,&#34;hadir&#34;:131}]"></div>
```

```javascript
const titik = JSON.parse(document.getElementById("carta").dataset.titik);
```

`json` memerlukan `askama = { version = "0.16", features = ["serde_json"] }`. Ia juga menukar `<` kepada `\u003c`, jadi teks itu tidak boleh menutup tag.

---

# BAB 7: Hantar ke Pelayar 🌐

`askama_axum` dan `askama_actix` sudah tiada sejak 0.13. Render menjadi `String`, dan balut dengan `Html`:

```rust
use askama::Template;
use axum::body::Body;
use axum::http::{Request, StatusCode, header};
use axum::response::{Html, IntoResponse, Response};
use axum::{Router, routing::get};
use tower::ServiceExt;

/// Satu-satunya tempat template menjadi respons.
fn papar(status: StatusCode, t: impl Template) -> Response {
    match t.render() {
        Ok(html) => (status, Html(html)).into_response(),
        Err(e) => {
            eprintln!("render gagal: {e}"); // butiran ke log, bukan ke pelayar
            (StatusCode::INTERNAL_SERVER_ERROR, "Ralat dalaman").into_response()
        }
    }
}

#[derive(Template)]
#[template(ext = "html", source = "<h1>Selamat datang</h1>")]
struct Utama;

#[derive(Template)]
#[template(ext = "html", source = "<h1>Tiada halaman {{ laluan }}</h1>")]
struct Tiada {
    laluan: String,
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/", get(|| async { papar(StatusCode::OK, Utama) }))
        .fallback(|uri: axum::http::Uri| async move {
            papar(StatusCode::NOT_FOUND, Tiada { laluan: uri.path().to_string() })
        });

    for laluan in ["/", "/abc"] {
        let r = app.clone().oneshot(Request::get(laluan).body(Body::empty()).unwrap()).await.unwrap();
        let jenis = r.headers()[header::CONTENT_TYPE].to_str().unwrap().to_string();
        let status = r.status();
        let isi = axum::body::to_bytes(r.into_body(), 10_000).await.unwrap();
        println!("{status} | {jenis} | {}", String::from_utf8_lossy(&isi));
    }
}
```

```text
200 OK | text/html; charset=utf-8 | <h1>Selamat datang</h1>
404 Not Found | text/html; charset=utf-8 | <h1>Tiada halaman /abc</h1>
```

- **Jika anda memulangkan `String`** dan bukan `Html(String)`, pelayar menerima `text/plain`, dan memaparkan kod HTML itu.
- **Status dan halaman ialah dua perkara.** Halaman "tidak dijumpai" dengan status 200 mengelirukan enjin carian dan pemantauan.
- Dalam aplikasi yang sudah ada `AppError`, tulis `Ok(Html(t.render()?))`: [Axum](axum_guide.md).
- Dalam Actix: `HttpResponse::Ok().content_type("text/html; charset=utf-8").body(t.render()?)`: [Actix Web](actix_web_guide.md).

## Sebahagian Halaman

HTMX dan `fetch` selalunya mahukan satu bahagian sahaja. `blocks` memberi satu kaedah bagi setiap blok:

```rust
use askama::Template;

#[derive(Template)]
#[template(
    ext = "html",
    blocks = ["jadual"],
    source = "<html><h1>Staf</h1>{% block jadual %}<table>{{ n }} baris</table>{% endblock %}</html>"
)]
struct Halaman {
    n: usize,
}

fn main() {
    let h = Halaman { n: 3 };
    println!("{}", h.render().unwrap());
    println!("{}", h.as_jadual().render().unwrap());
}
```

```text
<html><h1>Staf</h1><table>3 baris</table></html>
<table>3 baris</table>
```

---
# 🔬 Di Bawah Tabir

## Kod yang Dijana

`<p>{{ nama }}</p>` menjadi lebih kurang begini:

```rust,ignore
fn render_into(&self, penulis: &mut W) -> askama::Result<()> {
    penulis.write_str("<p>")?;
    escape_html(&self.nama, penulis)?; // terus ke penimbal, tanpa String sementara
    penulis.write_str("</p>")?;
    Ok(())
}
```

- Tiada penghuraian semasa berjalan. Tiada `HashMap` nama pemboleh ubah.
- `render()` membuat satu `String`, dengan saiz permulaan yang dianggar semasa compile.
- `{{ nama }}` menjadi `self.nama`. Tetapi isi makro Rust seperti `format!("{}", nama)` tidak diterjemah. Sebab itulah [`self.` diperlukan di situ](#ralat-5-pemboleh-ubah-di-dalam-format).

## Ke Mana Perginya Fail HTML?

```text
  templates/*.html ──► cargo build ──► portal.exe     (template ada di dalam)
  static/*.css     ──────────────────► perlu disalin ke pelayan
```

Mengubah `templates/staf.html` di pelayan tidak memberi kesan. Ubah, bina semula, dan hantar binari: [Deployment](deployment.md). Cargo tahu fail mana yang digunakan, jadi `cargo run` membina semula apabila template berubah.

Harganya ialah masa compile semasa mengubah reka bentuk. Letak gaya dalam CSS, dan anda akan kurang menyentuh template.

Jika pengguna perlu menyunting template semasa aplikasi berjalan (templat e-mel, misalnya), Askama bukan alatnya. Guna enjin masa larian seperti `minijinja` atau `tera`.

## Kelas Tailwind yang Hilang

`class="bg-{{ warna }}-100"` memberi HTML yang betul, tanpa warna. Tailwind membaca **fail template**, bukan HTML yang siap, dan ia tidak menemui `bg-merah-100` di mana-mana. Tulis nama kelas yang penuh dalam setiap cabang `{% if %}`, atau dalam kaedah Rust yang diimbas oleh Tailwind.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

## Ralat 1: Medan yang Tidak Wujud

```rust,compile_fail,E0609
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = "<p>{{ nama_penuh }}</p>")]
struct Profil {
    nama: String,
}

fn main() {
    println!("{}", Profil { nama: "Siti".into() }.render().unwrap());
}
```

```text
error[E0609]: no field `nama_penuh` on type `&Profil`
 --> src\main.rs:3:10
  |
3 | #[derive(Template)]
  |          ^^^^^^^^ unknown field
```

**Kenapa:** `{{ nama_penuh }}` menjadi `self.nama_penuh`. Mesej menunjuk ke `derive`, dan **tidak** menyebut baris dalam fail HTML. Cari nama itu dalam template.

## Ralat 2: `Option` Tidak Boleh Dipaparkan

```rust,compile_fail,E0599
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = "<p>{{ emel }}</p>")]
struct Profil {
    emel: Option<String>,
}

fn main() {
    println!("{}", Profil { emel: None }.render().unwrap());
}
```

```text
error[E0599]: the method `askama_auto_escape` exists for reference `&&AutoEscaper<'_, Option<String>, Html>`, but its trait bounds were not satisfied
   --> src\main.rs:3:10
    |
  3 | #[derive(Template)]
    |          ^^^^^^^^ method cannot be called on `&&AutoEscaper<'_, Option<String>, Html>` due to unsatisfied trait bounds
598 | pub enum Option<T> {
    | ------------------ doesn't satisfy `Option<String>: HtmlSafe` or `Option<String>: std::fmt::Display`
    = note: the following trait bounds were not satisfied:
            `Option<String>: std::fmt::Display`
```

**Kenapa:** mesejnya panjang, dan bercakap tentang `AutoEscaper`. Intinya: jenis itu tiada `Display`.

**Betulkan:** `{% if let Some(e) = emel %}{{ e }}{% endif %}`, atau `{{ emel.as_deref().unwrap_or("-") }}`.

## Ralat 3: Penapis yang Tiada

```rust,compile_fail,E0433
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = "<p>{{ purata|round }}</p>")]
struct Skor {
    purata: f64,
}

fn main() {
    println!("{}", Skor { purata: 87.25 }.render().unwrap());
}
```

```text
error[E0433]: cannot find module or crate `filters` in this scope
 --> src\main.rs:3:10
  |
3 | #[derive(Template)]
  |          ^^^^^^^^ use of unresolved module or unlinked crate `filters`
  |
  = help: if you wanted to use a crate named `filters`, use `cargo add filters` to add it to your `Cargo.toml`
```

**Kenapa:** `round` tiada, jadi Askama mencari `filters::round`. Cadangan `cargo add filters` **mengelirukan**. Jangan ikut.

**Betulkan:** `{{ "{:.0}"|format(purata) }}`, atau tulis modul `filters`.

## Ralat 4: Tag yang Tidak Ditutup

```rust,compile_fail
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = "{% if aktif %}<b>Aktif</b>")]
struct Status {
    aktif: bool,
}

fn main() {
    println!("{}", Status { aktif: true }.render().unwrap());
}
```

```text
error: expected `endif` to terminate `if` node, found nothing
         --> <source attribute>:1:3
       "if aktif %}<b>Aktif</b>"
 --> src\main.rs:4:35
  |
4 | #[template(ext = "html", source = "{% if aktif %}<b>Aktif</b>")]
  |                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

Kali ini mesejnya memberi **baris dan lajur di dalam template**, kerana Askama sendiri yang menghurainya. Bagi fail, ia menyebut nama fail itu.

## Ralat 5: Pemboleh Ubah di Dalam `format!`

```rust,compile_fail,E0425
use askama::Template;

#[derive(Template)]
#[template(ext = "html", source = r#"<p>{{ format!("{:.2}", purata) }}</p>"#)]
struct Skor {
    purata: f64,
}

fn main() {
    println!("{}", Skor { purata: 87.25 }.render().unwrap());
}
```

```text
error[E0425]: cannot find value `purata` in this scope
 --> src\main.rs:3:10
  |
3 | #[derive(Template)]
  |          ^^^^^^^^
```

**Kenapa:** Askama tidak mengubah isi makro. **Betulkan:** `self.purata`, atau `{{ "{:.2}"|format(purata) }}`.

---

# ❓ Apa Jadi Kalau…?

| Soalan | Jawapan |
|---|---|
| …fail template tidak dijumpai? | Ralat build. Folder `templates/` mesti berada di sebelah `Cargo.toml` crate itu, bukan di akar workspace. |
| …saya perlu mencetak `{{ }}` untuk Vue atau Alpine? | `{% raw %}{{ nama }}{% endraw %}` |
| …`render()` gagal? | Jarang: apabila `Display` atau penapis anda memulangkan ralat. Pulangkan 500, dan log. |
| …HTML mengandungi `&#60;` dan bukan `&lt;`? | Sama bagi pelayar. Ujian yang mencari `&lt;` akan gagal. |
| …saya menulis `{% filter upper %}` di sekeliling `{{ nama }}`? | Nama itu di-escape **dua kali** dalam 0.16. Guna `{{ nama\|upper }}`. |
| …saya mahu halaman ralat untuk setiap status? | Satu template dengan `kod` dan `mesej`, dipanggil dari `AppError`. |

---

# 🏗️ Makmal: Portal Staf

Halaman senarai staf ini compile, dan kelihatan kemas dengan data demo. Kemudian seseorang mendaftar dengan nama yang kreatif.

## Kod Permulaan

`cargo new portal`, `cargo add askama`, kemudian `src/main.rs`:

```rust
use askama::Template;

struct Staf {
    nama: String,
    gaji_sen: i64,
    laman: Option<String>, // ditaip oleh staf itu sendiri
}

#[derive(Template)]
#[template(
    ext = "html",
    source = r#"
<h1>Staf</h1>
<p>Carian: {{ cari|safe }}</p>
<ul>
{%- for s in staf %}
  <li>{{ s.nama }} RM{{ s.gaji_sen }} <a href="{{ s.laman.as_deref().unwrap_or("") }}">laman</a></li>
{%- endfor %}
</ul>
<a href="?cari={{ cari }}&amp;halaman=2">Seterusnya</a>
<script>const carian = "{{ cari }}"; mula(carian);</script>
"#
)]
struct Senarai<'a> {
    cari: &'a str,
    staf: &'a [Staf],
}

fn halaman(cari: &str, staf: &[Staf]) -> String {
    Senarai { cari, staf }.render().unwrap()
}

fn staf(gaji_sen: i64, laman: Option<&str>) -> Vec<Staf> {
    vec![Staf { nama: "Siti".into(), gaji_sen, laman: laman.map(String::from) }]
}

fn main() {
    let ada_pautan = |laman| halaman("", &staf(0, laman)).contains(">laman</a>");
    let serang = halaman(r#""</script><b>ali</b>"#, &staf(0, None));
    let rnd = halaman("R&D ict", &[]);
    let semakan = [
        ("senarai kosong diterangkan", rnd.contains("Tiada staf") && !rnd.contains("<ul") && !serang.contains("Tiada staf")),
        ("carian di-escape", !serang.contains("<b>") && serang.contains("ali")),
        ("carian dalam pautan", rnd.contains("?cari=R%26D%20ict&amp;halaman=2")),
        (
            "pautan laman: web sahaja",
            ada_pautan(Some("https://example.com/siti"))
                && !ada_pautan(None)
                && !ada_pautan(Some("javascript:alert(1)"))
                && !ada_pautan(Some(" JaVaScRiPt:alert(1)//https://")),
        ),
        (
            "tiada data pengguna dalam skrip",
            !rnd.contains("<script>") && rnd.contains(r#"data-carian="R&#38;D ict""#),
        ),
        (
            "gaji dalam ringgit",
            halaman("", &staf(450_000, None)).contains("Siti RM4,500.00")
                && halaman("", &staf(-50, None)).contains("Siti -RM0.50"),
        ),
    ];
    for (nama, ok) in semakan {
        println!("[{}] {nama}", if ok { 'x' } else { ' ' });
    }
    println!("{}/{} lulus", semakan.iter().filter(|(_, ok)| *ok).count(), semakan.len());
}
```

```text
[ ] senarai kosong diterangkan
[ ] carian di-escape
[ ] carian dalam pautan
[ ] pautan laman: web sahaja
[ ] tiada data pengguna dalam skrip
[ ] gaji dalam ringgit
0/6 lulus
```

## Tugasan

Ubah template itu. Tambah `impl Staf` dan `mod filters`. Jangan ubah pemeriksa.

1. Senarai kosong: "Tiada staf dijumpai.", tanpa `<ul>`.
2. Perkataan carian dipaparkan sebagai teks.
3. Pautan "Seterusnya" mengekalkan carian `R&D ict` dengan betul.
4. Pautan laman hanya untuk `https://` dan `http://`. Selain itu, tiada pautan langsung.
5. Data untuk JavaScript berada dalam `data-carian`, dan skripnya ialah fail `/static/staf.js`.
6. `|ringgit`: `450000` menjadi `RM4,500.00`, dan `-50` menjadi `-RM0.50`.

<details>
<summary>💡 Petunjuk 1: pautan laman</summary>

Tulis `fn laman_selamat(&self) -> Option<&str>`. Senaraikan apa yang **dibenarkan**, bukan apa yang dilarang. `JaVaScRiPt:` juga dijalankan oleh pelayar, jadi bandingkan dalam huruf kecil.
</details>

<details>
<summary>💡 Petunjuk 2: pautan halaman</summary>

`{{ cari|urlencode_strict }}` untuk nilai. `&` di antara parameter ditulis `&amp;` dalam HTML.
</details>

<details>
<summary>💡 Petunjuk 3: ringgit</summary>

`#[askama::filter_fn]`, parameter pertama `&i64`, parameter kedua `&dyn askama::Values`. Ambil tanda tolak sebelum membahagi.
</details>

<details>
<summary>✅ Penyelesaian</summary>

Gantikan struct `Senarai` dan template di atasnya:

```rust,ignore
impl Staf {
    /// Hanya pautan web biasa. `javascript:` dan yang lain ditolak.
    fn laman_selamat(&self) -> Option<&str> {
        let laman = self.laman.as_deref()?.trim();
        let kecil = laman.to_ascii_lowercase();
        (kecil.starts_with("https://") || kecil.starts_with("http://")).then_some(laman)
    }
}

mod filters {
    /// 450000 → RM4,500.00
    #[askama::filter_fn]
    pub fn ringgit(sen: &i64, _: &dyn askama::Values) -> askama::Result<String> {
        let tanda = if *sen < 0 { "-" } else { "" };
        let u = sen.unsigned_abs();
        let digit = (u / 100).to_string();
        let mut ribu = String::new();
        for (i, c) in digit.chars().enumerate() {
            if i > 0 && (digit.len() - i).is_multiple_of(3) {
                ribu.push(',');
            }
            ribu.push(c);
        }
        Ok(format!("{tanda}RM{ribu}.{:02}", u % 100))
    }
}

#[derive(Template)]
#[template(
    ext = "html",
    source = r#"
<h1>Staf</h1>
<p>Carian: {{ cari }}</p>
{% if staf.is_empty() -%}
<p>Tiada staf dijumpai.</p>
{%- else -%}
<ul>
{%- for s in staf %}
  <li>{{ s.nama }} {{ s.gaji_sen|ringgit }}
  {%- if let Some(laman) = s.laman_selamat() %} <a href="{{ laman }}">laman</a>{% endif %}</li>
{%- endfor %}
</ul>
{%- endif %}
<a href="?cari={{ cari|urlencode_strict }}&amp;halaman=2">Seterusnya</a>
<script src="/static/staf.js" data-carian="{{ cari }}"></script>
"#
)]
struct Senarai<'a> {
    cari: &'a str,
    staf: &'a [Staf],
}
```

```text
[x] senarai kosong diterangkan
[x] carian di-escape
[x] carian dalam pautan
[x] pautan laman: web sahaja
[x] tiada data pengguna dalam skrip
[x] gaji dalam ringgit
6/6 lulus
```
</details>

## Apa yang Anda Patut Perasan

- **Lima daripada enam pepijat itu compile tanpa amaran.** Pengkompil menjaga nama dan jenis. Anda menjaga maksud.
- **Semakan URL berada dalam Rust**, bukan dalam template. Ia boleh diuji, dan halaman lain boleh menggunakannya.
- **Senarai dibenarkan menang.** Penapis yang mencari `javascript:` akan ketinggalan huruf besar, ruang di depan, dan skema `data:`.
- Ujian ini tidak memerlukan pelayan. `render()` memberi `String`, dan `contains` mencukupi.

## 🏆 Cabaran

1. Pindahkan template itu ke `templates/`, dengan `asas.html` sebagai rangka.
2. Tambah nombor halaman: 1 hingga `n`, halaman semasa tanpa pautan, dan carian kekal.
3. Buat macro `medan(label, nama, nilai, ralat)` untuk borang, dan guna ia tiga kali.
4. Pulangkan hanya jadual apabila permintaan datang daripada HTMX (`HX-Request`), dengan `blocks`.
5. Tulis templat e-mel dalam dua versi: `.html` dan `.txt`, daripada struct data yang sama.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Guna `asas.html` daripada [BAB 4](#bab-4-satu-rangka-banyak-halaman-), dan tambah satu blok untuk skrip, tepat sebelum `</body>`:

```html
  {% block skrip %}{% endblock %}
```

`templates/senarai.html`:

```html
{% extends "asas.html" %}

{% block tajuk %}Staf | {{ super() }}{% endblock %}

{% block isi %}
<h1>Staf</h1>
<p>Carian: {{ cari }}</p>
{% if staf.is_empty() -%}
<p>Tiada staf dijumpai.</p>
{%- else -%}
<ul>
{%- for s in staf %}
  <li>{{ s.nama }} {{ s.gaji_sen|ringgit }}
  {%- if let Some(laman) = s.laman_selamat() %} <a href="{{ laman }}">laman</a>{% endif %}</li>
{%- endfor %}
</ul>
{%- endif %}
<a href="?cari={{ cari|urlencode_strict }}&amp;halaman=2">Seterusnya</a>
{% endblock %}

{% block skrip %}<script src="/static/staf.js" data-carian="{{ cari }}"></script>{% endblock %}
```

Dalam Rust, hanya atribut itu berubah:

```rust,ignore
#[derive(Template)]
#[template(path = "senarai.html")] // jenis fail menentukan escape, jadi `ext` tidak diperlukan
struct Senarai<'a> {
    cari: &'a str,
    staf: &'a [Staf],
}
```

`mod filters` kekal di sebelah struct itu, bukan di sebelah template. Pemeriksa masih memberi 6/6: ia menguji HTML yang keluar, bukan tempat template itu disimpan.

</details>

<details><summary>Jawapan 2</summary>

Di atas jawapan 1. Tambah `semasa: usize` dan `jumlah: usize` pada `Senarai`, dan ganti pautan "Seterusnya":

```html
<nav>
{%- for n in 1..=jumlah %}
  {% if n == semasa -%}
  <b aria-current="page">{{ n }}</b>
  {%- else -%}
  <a href="?cari={{ cari|urlencode_strict }}&amp;halaman={{ n }}">{{ n }}</a>
  {%- endif %}
{%- endfor %}
</nav>
```

Bilangan halaman dikira dalam Rust. Senarai kosong masih mempunyai satu halaman:

```rust,ignore
const SAIZ: usize = 20;

fn bil_halaman(jumlah_staf: usize) -> usize {
    jumlah_staf.div_ceil(SAIZ).max(1)
}
```

Untuk carian `R&D ict` pada halaman 2 daripada 3:

```text
<nav>
  <a href="?cari=R%26D%20ict&amp;halaman=1">1</a>
  <b aria-current="page">2</b>
  <a href="?cari=R%26D%20ict&amp;halaman=3">3</a>
</nav>
```

Tanpa `urlencode_strict`, `&` dalam `R&D` memulakan parameter baharu, dan halaman 2 mencari `R` sahaja. Pemeriksa makmal memanggil `halaman(cari, staf)` tanpa nombor halaman, jadi beri `semasa: 1, jumlah: 2` di situ.

</details>

<details><summary>Jawapan 3</summary>

```rust
use askama::Template;

#[derive(Template)]
#[template(
    ext = "html",
    source = r#"
{%- macro medan(label, nama, nilai, ralat) %}
<label for="{{ nama }}">{{ label }}</label>
<input id="{{ nama }}" name="{{ nama }}" value="{{ nilai }}"{% if ralat.is_some() %} aria-invalid="true"{% endif %}>
{%- if let Some(mesej) = ralat %}
<small>{{ mesej }}</small>
{%- endif %}
{%- endmacro -%}
<form method="post">
{{- medan("Nama", "nama", self.nama, self.ralat_nama) }}
{{- medan("Emel", "emel", self.emel, self.ralat_emel) }}
{{- medan("Laman", "laman", self.laman, None::<&str>) }}
</form>"#
)]
struct Borang<'a> {
    nama: &'a str,
    emel: &'a str,
    laman: &'a str,
    ralat_nama: Option<&'a str>,
    ralat_emel: Option<&'a str>,
}

fn main() {
    let html = Borang {
        nama: r#"Siti "R&D""#,
        emel: "siti@",
        laman: "",
        ralat_nama: None,
        ralat_emel: Some("Emel tidak lengkap"),
    }
    .render()
    .unwrap();
    println!("{html}");
    assert_eq!(html.matches("<label").count(), 3);
    assert_eq!(html.matches("aria-invalid").count(), 1);
    assert!(html.contains("<small>Emel tidak lengkap</small>"));
    assert!(html.contains(r#"value="Siti &#34;R&#38;D&#34;""#));
}
```

**`self.` di situ penting.** Askama mengikat parameter satu demi satu. Apabila ia sampai ke `nilai`, `nama` sudah bermaksud **parameter** `nama`, iaitu `"nama"`. Dengan `medan("Nama", "nama", nama, …)`, kotak itu berisi perkataan `nama` dan bukan `Siti`, tanpa ralat. Kami terkena perangkap ini semasa menulis jawapan ini.

`ralat` yang terlupa dihantar tidak compile: ``missing argument when calling macro `medan`: `ralat` ``. Nilai yang ditaip pengguna di-escape di dalam macro seperti biasa.

Apabila dua halaman memerlukannya, pindahkan macro itu ke `templates/borang.html` dan tulis `{% import "borang.html" as borang %}`: [BAB 4](#bab-4-satu-rangka-banyak-halaman-).

</details>

<details><summary>Jawapan 4</summary>

Di atas jawapan 1. Dalam `senarai.html`, balut bahagian `{% if staf.is_empty() %}` hingga `{% endif %}`:

```html
<div id="jadual">
{%- block jadual %}
…
{%- endblock %}
</div>
```

```rust,ignore
#[template(path = "senarai.html", blocks = ["jadual"])]
```

Kemudian handler Axum, dengan `papar` daripada [BAB 7](#bab-7-hantar-ke-pelayar-):

```rust,ignore
async fn senarai(kepala: HeaderMap, State(staf): State<Arc<Vec<Staf>>>) -> Response {
    let ada = |nama: &str| kepala.contains_key(nama);
    let s = Senarai { cari: "", staf: &staf };
    let serpihan = ada("hx-request") && !ada("hx-boosted") && !ada("hx-history-restore-request");
    let respons = if serpihan { papar(StatusCode::OK, s.as_jadual()) } else { papar(StatusCode::OK, s) };
    ([(header::VARY, "HX-Request, HX-Boosted, HX-History-Restore-Request")], respons).into_response()
}
```

- `Vary` wajib, dan ia mesti menyebut **ketiga-tiga** header yang dibaca oleh kod itu. Satu URL kini memberi dua jawapan. Tanpa `Vary`, cache boleh menghantar serpihan kepada orang yang membuka halaman penuh. Dengan `HX-Request` sahaja, serpihan itu masih boleh sampai kepada pautan `hx-boost`.
- HTMX juga menghantar `HX-Request` bagi pautan `hx-boost` dan apabila ia memulihkan sejarah pelayar. Kedua-duanya memerlukan halaman penuh.
- `<div id="jadual">` berada **di luar** blok. HTMX menggantikan isinya (`hx-target="#jadual"`), jadi serpihan itu tidak sepatutnya membawa `div` yang sama lagi.

</details>

<details><summary>Jawapan 5</summary>

```rust
use askama::Template;

struct Kelulusan<'a> {
    nama: &'a str,
    sebab: &'a str,
    hari: u8,
}

#[derive(Template)]
#[template(ext = "html", source = "<p>Hai {{ k.nama }},</p>\n<p>Cuti {{ k.hari }} hari ({{ k.sebab }}) diluluskan.</p>")]
struct EmelHtml<'a> {
    k: &'a Kelulusan<'a>,
}

#[derive(Template)]
#[template(ext = "txt", source = "Hai {{ k.nama }},\n\nCuti {{ k.hari }} hari ({{ k.sebab }}) diluluskan.\n")]
struct EmelTeks<'a> {
    k: &'a Kelulusan<'a>,
}

fn main() {
    let k = Kelulusan { nama: "Siti", sebab: "kursus R&D", hari: 2 };
    let html = EmelHtml { k: &k }.render().unwrap();
    let teks = EmelTeks { k: &k }.render().unwrap();
    assert!(html.contains("(kursus R&#38;D)"));
    assert!(teks.contains("(kursus R&D)")); // .txt tidak di-escape
}
```

Dalam projek sebenar, tulis `path = "kelulusan.html"` dan `path = "kelulusan.txt"`. Sambungan fail menentukan escape: `.txt` tidak di-escape, dan itu betul, kerana pembaca e-mel teks akan memaparkan `&#38;` seadanya.

Data berada dalam satu struct, jadi medan baharu ditambah sekali. Template yang lupa menggunakannya **tidak** ditangkap oleh compiler, jadi uji bahawa kedua-dua versi mengandungi maklumat yang penting.

Hantar kedua-duanya dalam satu mesej `multipart/alternative`, dengan teks **dahulu** dan HTML terakhir. Pembaca e-mel memilih bahagian terakhir yang ia fahami.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana **tidak** ditangkap semasa compile?

- A) medan salah eja  B) `{% endfor %}` hilang  C) nama `{% block %}` salah eja  D) penapis yang tiada

<details><summary>Jawapan</summary>

**C.** Ia menjadi blok baharu yang tidak dipaparkan.
</details>

**2. Ramal output.** `<!-- {{ nama }} -->` dengan `nama = "Siti"`.

<details><summary>Jawapan</summary>

`<!-- Siti -->`. Komen HTML tidak mematikan Askama, dan sesiapa boleh membacanya dengan "View Source".
</details>

**3. Cari bug.** `<option value={{ bahagian }}>`

<details><summary>Jawapan</summary>

Tiada petikan. `Sumber Manusia` menjadi `value=Sumber`, dan penyerang boleh menambah atribut.
</details>

**4. Betulkan.** `{{ staf.iter().filter(|s| s.aktif).count() }}` tidak compile.

<details><summary>Jawapan</summary>

Tulis `fn aktif(&self) -> usize` pada struct template, kemudian `{{ self.aktif() }}`.
</details>

**5. Terangkan.** Kenapa `include` nampak pemboleh ubah gelung, tetapi `macro` yang diimport tidak?

<details><summary>Jawapan</summary>

`include` menampal fail itu di tempat tersebut. `macro` ialah fungsi: ia hanya tahu parameternya. Itu juga sebab macro lebih mudah digunakan semula.
</details>

**6. Senario.** Pihak pemasaran mahu mengubah teks halaman utama setiap minggu, tanpa pengaturcara. Askama?

<details><summary>Jawapan</summary>

Rangka halaman boleh kekal dalam Askama. Teksnya patut datang daripada pangkalan data, dan dipaparkan dengan `{{ teks }}`. Jika teks itu HTML, bersihkan dengan `ammonia` semasa menyimpan, kemudian `|safe`.
</details>

---

# 📌 Intipati

- Askama memeriksa nama, jenis dan sintaks semasa compile. Ia tidak memeriksa **maksud**.
- Escape sesuai untuk teks, dan untuk atribut **dengan petikan**.
- URL: `urlencode_strict` untuk nilai, dan senarai skema yang dibenarkan untuk alamat penuh.
- Data ke JavaScript melalui `data-…` dan `|json`.
- Template memaparkan. Rust mengira.
- Penapis Askama bukan penapis Jinja.
- Template berada dalam binari. Bina semula untuk mengubahnya.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Prepared Statement](ps.md) | **Seterusnya:** dari mana datangnya data itu |
| [CRUD](crud.md) | borang, ralat pengesahan, dan ubah hala |
| [Axum](axum_guide.md) | handler, state dan `AppError` |
| [Web Security](web_security.md) | CSP, CSRF, dan `ammonia` |
| [Session](session_management.md) | nama pengguna dalam setiap halaman |
| [Macros Declarative](macros_declarative.md) | `macro` Rust, yang berbeza daripada `{% macro %}` |

---

# 📋 Rujukan Pantas: Askama

| Mahu | Tulis |
|---|---|
| papar | `{{ x }}` |
| `Option` | `{% if let Some(v) = x %}{{ v }}{% endif %}` |
| ulang | `{% for s in staf %} … {% else %} kosong {% endfor %}` |
| nombor baris | `{{ loop.index }}` |
| pemboleh ubah | `{% let n = staf.len() %}` |
| rangka | `{% extends "asas.html" %}`, `{% block isi %}…{% endblock %}` |
| serpihan | `{% include "baris.html" %}` |
| komponen | `{% import "kad.html" as ui %}`, `{{ ui::kad(tajuk="x", nilai=1) }}` |
| dua tempat perpuluhan | `{{ "{:.2}"\|format(x) }}` |
| nilai dalam URL | `{{ x\|urlencode_strict }}` |
| data untuk JS | `data-x="{{ x\|json }}"` |
| komen | `{# … #}` |
| buang ruang | `{%- … -%}` |
| Axum | `Html(t.render()?)` |

---

*Template itu compile pada percubaan pertama. Kali ini, anda masih membaca setiap `href`.* 🦀
