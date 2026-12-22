# 💧 Drop & Resource Lifecycle: Siapa Tutup Pintu, dan Bila?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±4 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Trait System](trait_system.md)
>
> 🎯 **Anda akan boleh:**
> - tunjukkan baris di mana setiap nilai di-drop, termasuk semasa `?` dan panic
> - susun medan struct supaya ia ditutup mengikut turutan yang betul
> - bezakan `let _ =`, `let _nama =`, `drop(x)` dan shadowing
> - pastikan data sampai ke fail dengan `flush`, bukan mengharapkan `Drop`
> - tulis guard yang memulangkan sumber dan membatalkan kerja separuh siap
> - tutup sumber async dengan jelas, dan guna `Drop` sebagai pengawas
> - senaraikan keadaan di mana `Drop` tidak berjalan, dan rancang untuknya
> - baca dan betulkan 5 ralat berkaitan drop
>
> ➡️ **Seterusnya:** [Clone vs Alternatif](clone_vs_alternatives.md) · 🔗 **Berkaitan:** [Smart Pointers](smart_pointers.md), [Multithreading](multithreading.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi trait `Drop`: RAII, susunan drop, `_` lawan `_nama`, guard, ralat yang hilang semasa drop, dan bila `Drop` tidak berjalan.
> Pinjaman yang hidup sepanjang `match` atau gelung → [Interior Mutability](interior_mutability.md#nilai-sementara-dalam-kepala-pernyataan). Deadlock dua kunci dan poisoning → [Multithreading](multithreading.md#deadlock--bahaya). Kitaran `Rc` → [Smart Pointers](smart_pointers.md#bab-6-weakt--elak-reference-cycle-). Pembatalan future → [Async Rust Guide](async_rust_guide.md#bab-7-cancellation--dibatalkan-di-mana-mana-await-).
>
> Semua output daripada rustc 1.100.1, edition 2024, Windows 64-bit. Beberapa mesej compiler hanya menunjukkan baris yang penting.

---

## 🎬 Senario: "Eksport siap", Fail 0 Bait

Setiap malam, satu program menulis fail gaji untuk bank. Malam ini anda menambah `process::exit(0)` di hujungnya, supaya penjadual menerima kod keluar yang jelas:

```rust
use std::fs::File;
use std::io::{BufWriter, Write};
use std::process;

fn main() {
    let laluan = std::env::temp_dir().join("eksport_gaji.csv");
    let fail = File::create(&laluan).expect("tidak dapat mencipta fail");
    let mut penulis = BufWriter::new(fail);
    for (nama, sen) in [("Aina", 310_000), ("Badrul", 285_000)] {
        writeln!(penulis, "{nama},{sen}").expect("tidak dapat menulis");
    }
    println!("eksport siap");
    process::exit(0);
}
```

```text
eksport siap
```

Tiada panic. Tiada amaran compiler. Kod keluar 0, dan penjadual menandakannya hijau. Pagi esok, bank menelefon: `eksport_gaji.csv` bersaiz **0 bait**.

Ke mana perginya dua baris itu? Ia tidak pernah meninggalkan program. `BufWriter` mengumpul data dalam memori, dan menghantar bakinya apabila ia di-drop. `process::exit` menamatkan program di situ juga, jadi hujung `main` tidak pernah sampai, dan `drop` tidak pernah berjalan.

Dua pembaikan: `flush` sendiri, dan biar `main` **pulang** seperti biasa.

```rust
use std::fs::{self, File};
use std::io::{self, BufWriter, Write};
use std::path::Path;

fn eksport(laluan: &Path) -> io::Result<()> {
    let mut penulis = BufWriter::new(File::create(laluan)?);
    for (nama, sen) in [("Aina", 310_000), ("Badrul", 285_000)] {
        writeln!(penulis, "{nama},{sen}")?;
    }
    penulis.flush() // ralat terakhir pun dilaporkan
}

fn main() -> io::Result<()> { // Err → kod keluar 1
    let laluan = std::env::temp_dir().join("eksport_gaji_2.csv");
    eksport(&laluan)?;
    println!("eksport siap, {} bait", fs::metadata(&laluan)?.len());
    fs::remove_file(&laluan)
}
```

```text
eksport siap, 26 bait
```

Perlukan kod keluar selain 0 dan 1? Pulangkan `std::process::ExitCode` daripada `main`. Semua pemboleh ubah tetap di-drop dahulu.

> 🐘 **Dari PHP:** `exit()` dalam PHP masih memanggil `__destruct`. Dalam Rust, `process::exit` tidak.

`drop` ialah baris kod yang **tidak kelihatan**. Bab ini menjawab tiga soalan tentangnya: *di mana* ia berjalan, *apa* yang ia telan, dan *bila* ia langsung tidak berjalan.

## 🤔 Fikir Dulu

1. `BufWriter` menghantar baki datanya semasa drop, dan ketika itu cakera penuh. Siapa yang diberitahu?
2. `let _ = kunci_pintu();` dan `let _k = kunci_pintu();`. Pintu mana yang masih berkunci pada baris seterusnya?
3. Satu struct menyimpan sebuah folder sementara dan satu fail di dalamnya. Yang mana dibersihkan dahulu, dan siapa yang menentukannya?

<details>
<summary>💡 Jawapan</summary>

1. Tiada siapa. `drop` tidak memulangkan apa-apa, jadi ralat itu dibuang. [Bab 5](#bab-5-file-handle--bila-ia-ditutup-).
2. Hanya yang kedua. [Bab 4](#_-vs-_nama--perbezaan-kritikal).
3. Medan yang ditulis dahulu dalam **definisi** struct. [Bab 3](#bab-3-drop-order--siapa-di-drop-dulu-).
</details>

## 🗺️ Visual: Hayat Satu Sumber

```text
  buka            guna              pemilik tamat
   │               │                     │
   ▼               ▼                     ▼
 ──●───────────────●─────────────────────●──►  Drop::drop(&mut self)
   │                                     ▲     kemudian setiap medan
   │                                     │
   │   }  hujung skop ───────────────────┤
   │   return / ? ───────────────────────┤
   │   panic (unwind) ───────────────────┤
   │   drop(x) ──────────────────────────┤
   │   x = nilai_baharu ─────────────────┘  (nilai lama)
   │
   │   dipindahkan ──►  pemilik baharu yang memutuskan
   │
   └── process::exit, abort, mem::forget, static ──►  ✗ tiada drop
```

## 🏨 Analogi: Kad Bilik Hotel

| Rust | Hotel |
|---|---|
| Pemilik | Siapa yang memegang kad bilik |
| `Drop` | Senarai kerja semasa daftar keluar: tutup lampu, pulangkan kad |
| Move | Kad diserahkan kepada orang lain. Dia pula yang mendaftar keluar |
| `let _ = …` | Ambil kad, dan terus letak semula di kaunter |
| `let _k = …` | Kad dalam poket, walaupun anda tidak pernah melihatnya |
| Susunan terbalik | Tutup pintu almari sebelum pintu bilik |
| Ralat dalam `Drop` | Minibar rosak semasa daftar keluar. Tetamu sudah pergi, dan tiada siapa menerima bil |
| `process::exit` | Penggera kebakaran. Semua keluar, tiada siapa mendaftar keluar |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1–2 | Apa itu RAII, dan bagaimana menulis `Drop` sendiri? |
| 3–4 | Baris mana, dan mengikut turutan apa? |
| 5 | Fail: apa yang `drop` telan? |
| 6–7 | Kunci dan sambungan: siapa memegangnya terlalu lama? |
| 8 | Guard yang membatalkan kerja separuh siap |
| 9 | Async: `drop` tidak boleh `.await` |
| 10 | Bila `Drop` tidak berjalan |

---

# BAB 1: RAII — The Core Pattern 🏛️

*Resource Acquisition Is Initialization* ialah nama yang teruk untuk idea yang mudah: **membina nilai = membuka sumber, membuang nilai = menutupnya**. Anda tidak menulis `tutup()` di setiap jalan keluar, kerana compiler yang meletakkannya di situ.

```rust
use std::num::ParseIntError;
use std::panic;

struct Sambungan;

impl Sambungan {
    fn buka() -> Self {
        print!("buka → ");
        Sambungan
    }
}

impl Drop for Sambungan {
    fn drop(&mut self) {
        println!("tutup");
    }
}

fn baca(teks: &str) -> Result<u32, ParseIntError> {
    let _sambungan = Sambungan::buka();
    let n = teks.parse()?; // jalan keluar 1
    if n == 0 {
        panic!("tiada rekod"); // jalan keluar 2
    }
    print!("{n} rekod → ");
    Ok(n) // jalan keluar 3
}

fn main() {
    let a = baca("12").is_ok();
    let b = baca("dua belas").is_ok();
    let c = panic::catch_unwind(|| baca("0")).is_ok();
    println!("{a} {b} {c}");
}
```

```text
buka → 12 rekod → tutup
buka → tutup
buka → tutup
true false false
```

(Mesej panic keluar melalui stderr, jadi ia tidak ditunjukkan di sini.) Tiga jalan keluar, tiga `tutup`, dan tiada satu pun ditulis dalam `baca`.

Peraturannya mengikut [ownership](ownership.md): **pemilik terakhir yang menutup**. Jika nilai dipulangkan atau dipindahkan, tanggungjawab itu ikut bersama.

| | PHP `__destruct` | Rust `Drop` |
|---|---|---|
| Bila | rujukan terakhir hilang | pemilik tamat, dan barisnya boleh dibaca dalam kod |
| Rujukan yang terlupa | objek kekal hidup, senyap | dengan satu pemilik, tidak mungkin; dengan `Rc`, boleh |
| Pemboleh ubah tempatan | dalam ujian saya: `a`, kemudian `b` | `b`, kemudian `a` |
| `exit` | masih dipanggil | tidak dipanggil |

Dalam bahasa dengan garbage collector seperti Java, masa pembersihan tidak dijamin. Sebab itu ia mempunyai `try-with-resources`.

## 🧠 Brain Teaser #1

Berapa kali "DROP" dicetak, dan dalam turutan apa?

```rust
struct Sumber(&'static str);

impl Drop for Sumber {
    fn drop(&mut self) {
        println!("DROP {}", self.0);
    }
}

fn buat() -> Sumber {
    let _sementara = Sumber("sementara");
    let s1 = Sumber("s1");
    println!("hujung buat()");
    s1
}

fn main() {
    let _s2 = buat();
    let _s3 = Sumber("s3");
    println!("hujung main()");
}
```

<details>
<summary>👀 Jawapan</summary>

```text
hujung buat()
DROP sementara
hujung main()
DROP s3
DROP s1
```

Tiga kali. `s1` dipindahkan keluar daripada `buat`, jadi `buat` tidak menutupnya. Ia hidup semula sebagai `_s2`, dan di-drop selepas `_s3` kerana susunan `main` ialah terbalik.
</details>

---

# BAB 2: Drop Trait — Custom Destructor 🔨

Satu method, satu tandatangan. Contoh yang berguna: fail sementara yang memadam dirinya.

```rust
use std::path::{Path, PathBuf};
use std::{env, fs, io};

struct FailSementara {
    laluan: PathBuf,
}

impl FailSementara {
    fn baharu(nama: &str) -> io::Result<Self> {
        let laluan = env::temp_dir().join(nama);
        fs::write(&laluan, "")?;
        Ok(FailSementara { laluan })
    }

    fn laluan(&self) -> &Path {
        &self.laluan
    }
}

impl Drop for FailSementara {
    fn drop(&mut self) {
        if let Err(e) = fs::remove_file(&self.laluan) {
            eprintln!("tidak dapat memadam {}: {e}", self.laluan.display());
        }
    }
}

fn main() -> io::Result<()> {
    let salinan;
    {
        let fail = FailSementara::baharu("belajar_drop.txt")?;
        fs::write(fail.laluan(), "draf")?;
        salinan = fail.laluan().to_path_buf();
        println!("dalam blok: wujud = {}", salinan.exists());
    }
    println!("selepas blok: wujud = {}", salinan.exists());
    Ok(())
}
```

```text
dalam blok: wujud = true
selepas blok: wujud = false
```

| Dalam `drop(&mut self)` | |
|---|---|
| Baca dan ubah medan | ✔ Semua medan masih hidup. Ia di-drop **selepas** `drop` anda tamat |
| `return` awal | ✔ |
| Pindahkan medan keluar | ✗ Anda hanya ada `&mut self`. Jadikan medan itu `Option`, dan guna `take()` ([Bab 7](#connection-pool-raii)) |
| Pulangkan ralat | ✗ Tiada nilai pulangan. Log sahaja |
| `.await` | ✗ [Bab 9](#bab-9-drop-dalam-async--perangkap-tersembunyi-) |
| `drop(self)` | Compile dengan amaran, dan tidak buat apa-apa: `self` hanyalah rujukan |
| `panic!` | Boleh, dan jangan. Jika program **sudah** sedang panic, ia terus abort |

Baris terakhir itu perangkap yang mudah terlepas: `lock().unwrap()` di dalam `Drop`. Panic pertama meracuni `Mutex`, `Drop` berjalan semasa unwind, `unwrap` panic kali kedua, dan proses itu mati tanpa menjalankan `Drop` yang lain.

`x.drop()` pula tidak dibenarkan ([E0040](smart_pointers.md#ralat-5-e0040--memanggil-drop-secara-terus)), kerana compiler akan memanggilnya sekali lagi di hujung skop. Tulis `drop(x)`.

Kebanyakan struct **tidak** memerlukan `impl Drop`. `String`, `Vec` dan `File` di dalamnya sudah tahu menutup diri. Tulis `Drop` hanya apabila ada kerja yang compiler tidak tahu.

---

# BAB 3: Drop Order — Siapa Di-drop Dulu? 📋

```rust
struct J(&'static str);

impl Drop for J {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

struct Borang {
    kepala: J,
    badan: J,
}

impl Drop for Borang {
    fn drop(&mut self) {
        print!("borang({}+{}) ", self.kepala.0, self.badan.0);
    }
}

fn hantar(_p: J, _q: J) {
    let _tempatan = J("tempatan");
}

fn main() {
    {
        let _a = J("a");
        let _b = J("b");
    }
    println!("← pemboleh ubah");

    drop(Borang { badan: J("badan"), kepala: J("kepala") });
    println!("← struct");

    drop(vec![J("v0"), J("v1")]);
    println!("← Vec");

    hantar(J("p"), J("q"));
    println!("← parameter");

    {
        let a = J("a");
        let _b = J("b");
        let _c = a; // `a` berpindah
    }
    println!("← dipindahkan");
}
```

```text
b a ← pemboleh ubah
borang(kepala+badan) kepala badan ← struct
v0 v1 ← Vec
tempatan q p ← parameter
a b ← dipindahkan
```

| Apa | Susunan |
|---|---|
| Pemboleh ubah tempatan | **terbalik**: yang terakhir dibuat, dahulu dibuang |
| Parameter | selepas semua pemboleh ubah tempatan, juga terbalik |
| Struct | `drop` struct itu sendiri, kemudian medan **ikut definisi** |
| Tuple, array, `Vec` | dari elemen pertama |
| Nilai yang dipindahkan | ikut kedudukan pemilik **baharu** |
| `HashMap` | tidak ditetapkan |

Kenapa pemboleh ubah terbalik? Yang dibuat kemudian mungkin meminjam daripada yang dibuat dahulu. Membuang yang lama dahulu akan meninggalkan rujukan yang tergantung.

Medan pula ikut definisi, bukan ikut turutan anda mengisinya. Jadi jika satu medan bergantung pada medan lain, **letakkan yang bergantung di atas**:

```text
struct Eksport {
    fail: File,          // 1. ditutup dahulu
    folder: TempDir,     // 2. baru foldernya dipadam
}
```

Tukar dua baris itu, dan compiler tidak berkata apa-apa. Tambah komen, kerana rakan yang menyusun medan ikut abjad tidak akan tahu.

## Nilai Sementara di Hujung Fungsi

```rust
struct J(&'static str);

impl J {
    fn panjang(&self) -> usize {
        self.0.len()
    }
}

impl Drop for J {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn kira() -> usize {
    let _tempatan = J("tempatan");
    J("sementara").panjang() // tiada `;`
}

fn main() {
    println!("{}", kira());
}
```

```text
sementara tempatan 9
```

Nilai tanpa nama biasanya hidup sehingga `;`. Ungkapan terakhir tiada `;`. Edition 2024 membuangnya **sebelum** pemboleh ubah tempatan. Edition 2021 membuangnya **selepas**: output di atas menjadi `tempatan sementara 9`. Sebab itulah fungsi yang berakhir dengan `kunci.lock().unwrap().len()`, dengan `kunci` pemboleh ubah tempatan, compile dalam 2024 dan ditolak dalam 2021.

---

# BAB 4: Scope & drop() Manual 🎯

## drop() Fungsi — Drop Awal

`drop` ialah fungsi paling pendek dalam std: `pub fn drop<T>(_x: T) {}`. Ia mengambil pemilikan, dan hujung skopnya membuat kerja itu.

```rust
struct J(&'static str);

impl Drop for J {
    fn drop(&mut self) {
        println!("  drop {}", self.0);
    }
}

fn main() {
    let awal = J("awal");
    drop(awal);
    println!("selepas drop(awal)");

    let mut x = J("satu");
    println!("x = {}", x.0);
    x = J("dua"); // nilai lama dibuang di sini
    println!("x = {}", x.0);

    let y = J("lama");
    println!("y = {}", y.0);
    let y = J("baharu"); // y yang lama hanya tersembunyi
    println!("y = {}", y.0);
    println!("hujung main");
}
```

```text
  drop awal
selepas drop(awal)
x = satu
  drop satu
x = dua
y = lama
y = baharu
hujung main
  drop baharu
  drop lama
  drop dua
```

**Menugaskan** nilai baharu membuang yang lama serta-merta. **Shadowing** tidak: `y` yang lama masih hidup, cuma anda tidak boleh menyebutnya lagi. Bagi `String`, itu tidak penting. Bagi kunci, ia penting: lihat [Bab 6](#bab-6-mutex-lock--deadlock-dari-scope-salah-).

`drop(&x)` tidak membuang `x`, kerana yang dibuang ialah rujukan itu. Compiler memberi amaran `dropping_references`.

## _ vs \_nama — Perbezaan Kritikal

```rust
struct Kunci(&'static str);

impl Drop for Kunci {
    fn drop(&mut self) {
        println!("  {} dibuka semula", self.0);
    }
}

fn main() {
    let _ = Kunci("pintu A");
    println!("kerja dengan A");

    let _b = Kunci("pintu B");
    println!("kerja dengan B");
}
```

```text
  pintu A dibuka semula
kerja dengan A
kerja dengan B
  pintu B dibuka semula
```

| Tulis | Guard hidup |
|---|---|
| `let _ = Kunci(…);` | sehingga `;`. Kerja berjalan **tanpa** perlindungan |
| `Kunci(…);` | sama |
| `let _b = Kunci(…);` | sehingga hujung skop. `_` di depan hanya mendiamkan amaran "tidak digunakan" |

Untuk guard anda sendiri, `#[must_use]` pada struct memberi amaran bagi baris kedua. Ia tidak menegur `let _ =`, kerana itu dianggap sengaja. Lint `let_underscore_drop` menegurnya, tetapi ia dimatikan secara lalai. Untuk kunci std, compiler menolaknya terus ([Ralat 4](#ralat-4-let-_-pada-kunci)). Apa yang `_` lakukan dalam pattern lain: [Destructuring](destructuring.md#_-_x-dan--siapa-yang-dilepaskan-bila).

---

# BAB 5: File Handle — Bila Ia Ditutup? 📁

`File` ditutup apabila di-drop. Itu bahagian yang mudah. Yang susah ialah **data** anda:

```rust
use std::io::{self, BufWriter, ErrorKind, Write};

struct CakeraPenuh;

impl Write for CakeraPenuh {
    fn write(&mut self, _: &[u8]) -> io::Result<usize> {
        Err(ErrorKind::StorageFull.into())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

fn harap_drop() -> io::Result<()> {
    let mut w = BufWriter::new(CakeraPenuh);
    writeln!(w, "Aina,310000")?;
    Ok(())
} // drop cuba menulis, gagal, dan diam

fn flush_sendiri() -> io::Result<()> {
    let mut w = BufWriter::new(CakeraPenuh);
    writeln!(w, "Aina,310000")?;
    w.flush()
}

fn main() {
    println!("harap drop:    {:?}", harap_drop().map_err(|e| e.kind()));
    println!("flush sendiri: {:?}", flush_sendiri().map_err(|e| e.kind()));
}
```

```text
harap drop:    Ok(())
flush sendiri: Err(StorageFull)
```

`harap_drop` berkata `Ok` tentang data yang tidak pernah ditulis. `writeln!` berjaya kerana ia hanya menulis ke **buffer**.

| Panggilan | Data selamat sehingga | Ralat |
|---|---|---|
| `writeln!(buf, …)?` | buffer dalam program | hanya jika buffer penuh dan perlu dihantar |
| `buf.flush()?` | sistem operasi: program lain boleh membacanya | dilaporkan |
| `buf.get_ref().sync_all()?`, **selepas** `flush` | cakera: bertahan walaupun elektrik terputus | dilaporkan |
| `drop(buf)` | sistem operasi, **jika** berjaya | **dibuang** |
| `drop(fail)` | tiada data dihantar; `File` tiada buffer sendiri | **dibuang** |

Peraturan: `Drop` ialah jaring keselamatan untuk jalan **gagal**. Dalam jalan **berjaya**, selesaikan sendiri dan periksa hasilnya.

Dua lagi perkara tentang fail:

- **`Vec<File>` memegang semuanya.** Sistem operasi mengehadkan bilangan fail terbuka. Proses satu fail setiap pusingan, dan biar `}` menutupnya.
- **Windows lebih ketat dengan folder.** Dalam ujian saya, folder yang mengandungi fail terbuka tidak boleh dinamakan semula (`Access is denied`). Membaca, menamakan semula dan memadam fail itu sendiri, yang dibuka dengan `File::open`, semuanya berjaya.

---

# BAB 6: Mutex Lock — Deadlock dari Scope Salah ⚠️

`lock()` memberi `MutexGuard`, dan `Drop` guard itu yang membuka kunci. Jadi soalan "bila kunci dilepaskan?" ialah soalan "bila guard di-drop?". `try_lock` boleh memberitahu kita, tanpa tergantung:

```rust
use std::sync::Mutex;

fn main() {
    let baki = Mutex::new(100);
    let terkunci = || baki.try_lock().is_err();

    let n = *baki.lock().unwrap(); // guard sementara, tamat di `;`
    println!("salin {n}:   terkunci = {}", terkunci());

    let n = {
        let mut guard = baki.lock().unwrap();
        *guard += 1;
        *guard
    };
    println!("blok {n}:    terkunci = {}", terkunci());

    let guard = baki.lock().unwrap();
    println!("guard:       terkunci = {}", terkunci());
    drop(guard);
    println!("drop(guard): terkunci = {}", terkunci());

    let nilai = baki.lock().unwrap();
    let nilai = *nilai; // salin nombornya… dan guard?
    println!("shadow {nilai}:  terkunci = {}", terkunci());
}
```

```text
salin 100:   terkunci = false
blok 101:    terkunci = false
guard:       terkunci = true
drop(guard): terkunci = false
shadow 101:  terkunci = true
```

Baris terakhir itu yang menggantung program. `nilai` kini nombor, dan nampak seperti kunci sudah lepas. Guard yang lama hanya disembunyikan. `lock()` seterusnya dalam thread yang sama akan menunggu dirinya sendiri.

Tiga cara yang betul, ikut keutamaan: salin dalam satu baris, blok `{ }`, atau `drop(guard)`.

> `if let`, `match`, `while let` dan `for` memanjangkan hayat guard sementara. Jadualnya dalam [Interior Mutability](interior_mutability.md#nilai-sementara-dalam-kepala-pernyataan), dan ia sama untuk `Mutex`.

## Kerja Perlahan di Luar Kunci

Kunci yang dipegang terlalu lama tidak selalu menggantung program. Selalunya ia hanya menjadikannya perlahan:

```text
❌  let g = pesanan.lock().unwrap();       ✔  let e = pesanan.lock().unwrap().emel.clone();
    hantar_emel(&g.emel);                     hantar_emel(&e);
    // semua thread menunggu pelayan emel      // kunci dipegang beberapa nanosaat
```

Empat thread yang masing-masing tidur 50 ms sambil memegang kunci mengambil kira-kira 200 ms pada PC saya. Dengan tidur itu di luar kunci: kira-kira 50 ms.

## 🧠 Brain Teaser #2

Kedua-dua cabang memerlukan kunci. Adakah ia tergantung? Apa yang dicetak?

```rust
use std::collections::HashMap;
use std::sync::Mutex;

struct Cache {
    data: Mutex<HashMap<String, usize>>,
}

impl Cache {
    fn panjang(&self, kunci: &str) -> usize {
        if let Some(n) = self.data.lock().unwrap().get(kunci) {
            println!("jumpa: terkunci = {}", self.data.try_lock().is_err());
            return *n;
        }
        println!("kira:  terkunci = {}", self.data.try_lock().is_err());
        let n = kunci.chars().count(); // pura-pura perlahan
        self.data.lock().unwrap().insert(kunci.to_string(), n);
        n
    }
}

fn main() {
    let cache = Cache { data: Mutex::default() };
    println!("{} {}", cache.panjang("padi"), cache.panjang("padi"));
}
```

<details>
<summary>👀 Jawapan</summary>

```text
kira:  terkunci = false
jumpa: terkunci = true
4 4
```

Ia tidak tergantung. Guard dalam kepala `if let` ialah nilai sementara, dan ia hidup sehingga `}`, termasuk semasa `return *n`. Menambah `.copied()` tidak mengubahnya. Selepas `}`, ia sudah lepas, jadi `lock()` kedua selamat. Jika anda memanggil `self.data.lock()` **di dalam** badan `if let` itu, barulah ia tergantung.

Yang tinggal ialah pilihan. Dua thread boleh mengira kunci yang sama serentak. `entry(…).or_insert_with(…)` di bawah satu guard mengira sekali sahaja, tetapi semua orang menunggu pengiraan itu. Pilih mengikut mana yang lebih mahal.
</details>

---

# BAB 7: Database Connection — Lifecycle Pool 🗄️

## Connection Pool RAII

Sambungan daripada pool tidak ditutup selepas digunakan. Ia **dipulangkan**. Guard yang membuatnya, dan ia perlu memindahkan sambungan itu keluar daripada dirinya. Itu tugas `Option::take`:

```rust
use std::ops::{Deref, DerefMut};
use std::sync::{Mutex, PoisonError};

struct Sambungan {
    id: u32,
    dalam_transaksi: bool,
    rosak: bool,
}

struct Kolam {
    bebas: Mutex<Vec<Sambungan>>,
}

struct Pinjaman<'a> {
    kolam: &'a Kolam,
    sambungan: Option<Sambungan>, // None hanya selepas drop
}

impl Kolam {
    fn ambil(&self) -> Option<Pinjaman<'_>> {
        let sambungan = self.bebas.lock().unwrap().pop()?;
        Some(Pinjaman { kolam: self, sambungan: Some(sambungan) })
    }
}

impl Deref for Pinjaman<'_> {
    type Target = Sambungan;
    fn deref(&self) -> &Sambungan {
        self.sambungan.as_ref().expect("masih dipinjam")
    }
}

impl DerefMut for Pinjaman<'_> {
    fn deref_mut(&mut self) -> &mut Sambungan {
        self.sambungan.as_mut().expect("masih dipinjam")
    }
}

impl Drop for Pinjaman<'_> {
    fn drop(&mut self) {
        let Some(mut s) = self.sambungan.take() else { return };
        if s.rosak {
            println!("#{} dibuang", s.id);
            return;
        }
        s.dalam_transaksi = false; // pulang dalam keadaan bersih
        println!("#{} pulang", s.id);
        self.kolam.bebas.lock().unwrap_or_else(PoisonError::into_inner).push(s);
    }
}

fn main() {
    let s = |id| Sambungan { id, dalam_transaksi: false, rosak: false };
    let kolam = Kolam { bebas: Mutex::new(vec![s(1)]) };
    {
        let mut a = kolam.ambil().unwrap();
        a.dalam_transaksi = true;
        println!("kolam habis: {}", kolam.ambil().is_none());
    }
    let mut b = kolam.ambil().unwrap();
    println!("#{} dalam transaksi: {}", b.id, b.dalam_transaksi);
    b.rosak = true;
    drop(b);
    println!("kolam habis: {}", kolam.ambil().is_none());
}
```

```text
kolam habis: true
#1 pulang
#1 dalam transaksi: false
#1 dibuang
kolam habis: true
```

Tiga butiran yang sering tertinggal:

- **Bersihkan sebelum memulangkan.** Transaksi yang tergantung akan diwarisi oleh permintaan orang lain.
- **Jangan pulangkan yang rosak.** Pool akan memberikannya sekali lagi.
- **`unwrap_or_else(PoisonError::into_inner)`**, bukan `unwrap()`. Kod ini mungkin berjalan semasa panic.

Pool yang sebenar (`sqlx`, `deadpool`) memulangkan sambungan untuk anda. Untuk transaksi, guna jenis `Transaction` library itu, yang melakukan rollback apabila di-drop tanpa `commit()`, dan bukan `BEGIN` yang ditulis sendiri. Yang tinggal untuk anda ialah **tempoh**: sambungan yang disimpan dalam `let` semasa memanggil API luar tidak boleh digunakan oleh sesiapa. Selesaikan query, `drop(sambungan)`, baru buat kerja perlahan. Penggunaan sebenar: [Redis](redis_integration.md#bahagian-5-connection-pool-dengan-deadpool-redis-).

---

# BAB 8: Guard Pattern 🛡️

Guard pool memulangkan sesuatu. Guard yang lain **membatalkan** sesuatu, melainkan anda berkata kerja itu siap:

```rust
use std::error::Error;
use std::path::{Path, PathBuf};
use std::{env, fs, io};

struct FailBaharu<'a> {
    sasaran: &'a Path,
    sementara: PathBuf,
    siap: bool,
}

impl<'a> FailBaharu<'a> {
    fn mula(sasaran: &'a Path) -> Self {
        FailBaharu { sasaran, sementara: sasaran.with_extension("tmp"), siap: false }
    }

    /// Ganti fail sasaran. Mengambil `self`: tidak boleh dipanggil dua kali.
    fn siap(mut self) -> io::Result<()> {
        fs::rename(&self.sementara, self.sasaran)?;
        self.siap = true;
        Ok(())
    }
}

impl Drop for FailBaharu<'_> {
    fn drop(&mut self) {
        if !self.siap {
            let _ = fs::remove_file(&self.sementara); // mungkin belum wujud
        }
    }
}

fn jana(sasaran: &Path, jumlah: &[&str]) -> Result<(), Box<dyn Error>> {
    let fail = FailBaharu::mula(sasaran);
    let mut isi = String::new();
    for j in jumlah {
        isi += &format!("{j}\n");
        fs::write(&fail.sementara, &isi)?;
        j.parse::<u32>()?; // baris rosak → keluar awal
    }
    fail.siap()?;
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let sasaran = env::temp_dir().join("belajar_guard.csv");
    println!("{:?}", jana(&sasaran, &["100", "200"]).is_ok());
    println!("{:?}", jana(&sasaran, &["300", "tiga"]).is_ok());
    println!("{:?}", fs::read_to_string(&sasaran)?);
    println!("sisa .tmp: {}", sasaran.with_extension("tmp").exists());
    Ok(fs::remove_file(&sasaran)?)
}
```

```text
true
false
"100\n200\n"
sisa .tmp: false
```

Larian kedua gagal di tengah jalan. Fail lama masih utuh, dan tiada sisa. Bentuk yang sama dipakai untuk transaksi, stok yang ditempah, dan bendera "sedang diproses":

1. **Lalainya batal.** Terlupa memanggil `siap()` patut selamat.
2. **`siap(self)` mengambil pemilikan** dan memulangkan `Result`.
3. **Jangan commit dalam `Drop`.** Commit boleh gagal, dan `Drop` tidak boleh memberitahu sesiapa. Ia juga berjalan semasa `?` dan panic, iaitu tepat pada masa anda tidak mahu commit.

## Fail Kunci: Satu Proses Sahaja

Semakan `if !kunci.exists() { cipta }` mempunyai celah: dua proses boleh lulus serentak. Dua cara yang betul:

| Cara | Jika proses dibunuh |
|---|---|
| `File::create_new(laluan)?`, dan padam dalam `Drop` | fail itu **tertinggal**, dan larian seterusnya menyangka ada orang lain |
| `File::create(laluan)?`, kemudian `fail.try_lock()?` | sistem operasi melepaskannya |

Yang kedua lebih selamat apabila proses mati mengejut ([Bab 10](#bab-10-bila-drop-tidak-berjalan-)). Simpan `fail` selagi kunci itu diperlukan: ia terbuka apabila `fail` di-drop. Guard yang mengukur masa: [Smart Pointers](smart_pointers.md#raii-guard-ringkas--scoped-timer).

---

# BAB 9: Drop dalam Async — Perangkap Tersembunyi ⚡

`drop` ialah fungsi biasa. Ia tidak boleh `.await`, jadi ia tidak boleh menghantar "selamat tinggal" melalui rangkaian. Beri jenis anda satu method penutup, dan jadikan `Drop` pengawas:

```rust
use std::time::Duration;
use tokio::time::{sleep, timeout};

struct Sesi {
    id: u32,
    ditutup: bool,
}

impl Sesi {
    fn buka(id: u32) -> Self {
        Sesi { id, ditutup: false }
    }

    async fn tutup(mut self) {
        sleep(Duration::from_millis(5)).await; // beritahu pelayan
        self.ditutup = true;
        println!("#{} ditutup dengan kemas", self.id);
    }
}

impl Drop for Sesi {
    fn drop(&mut self) {
        if !self.ditutup {
            println!("#{} AWAS: dibuang tanpa tutup()", self.id);
        }
    }
}

async fn kerja(id: u32, ms: u64) {
    let sesi = Sesi::buka(id);
    sleep(Duration::from_millis(ms)).await;
    sesi.tutup().await;
}

#[tokio::main]
async fn main() {
    kerja(1, 1).await;
    let hasil = timeout(Duration::from_millis(50), kerja(2, 60_000)).await;
    println!("tamat masa: {}", hasil.is_err());
}
```

```text
#1 ditutup dengan kemas
#2 AWAS: dibuang tanpa tutup()
tamat masa: true
```

`timeout` membatalkan future #2 dengan **membuangnya**. Segala yang hidup pada `.await` itu di-drop, dan baris selepasnya tidak pernah berjalan. `tutup()` pun tidak. `Drop` masih berjalan.

| Mahu | Buat |
|---|---|
| Penutup async | `sesi.tutup().await` dalam jalan berjaya. `Drop` hanya log, atau bersihkan apa yang boleh secara sync |
| Penutup async walaupun dibatalkan | Beri kerja itu kepada task pembersih melalui channel. `tokio::spawn` dalam `Drop` boleh juga, tetapi tanpa jaminan: ia hilang jika runtime sedang ditutup, dan panic jika tiada runtime |
| `block_on` dalam `Drop` | Jangan. Di dalam runtime Tokio, ia panic |
| Hentikan task | `handle.abort()`. Membuang `JoinHandle` **tidak** menghentikannya |
| Guard `std::sync::Mutex` merentasi `.await` | Lepaskan dahulu. `tokio::spawn` menolaknya kerana future itu bukan `Send` ([Async › Ralat 4](async.md#ralat-4-future-cannot-be-sent-between-threads-safely)) |
| Guard `tokio::sync::Mutex` merentasi `.await` | Dibenarkan, dan itulah gunanya. Semua yang lain tetap menunggu |

---

# BAB 10: Bila Drop Tidak Berjalan 🕳️

```rust
use std::time::Duration;
use std::{mem, thread};

struct J(&'static str);

impl Drop for J {
    fn drop(&mut self) {
        println!("drop {}", self.0);
    }
}

static GLOBAL: J = J("static");

fn main() {
    let _biasa = J("biasa");
    mem::forget(J("forget"));
    Box::leak(Box::new(J("leak")));
    thread::spawn(|| {
        let _t = J("thread");
        thread::sleep(Duration::from_secs(60));
    });
    println!("{} masih ada, hujung main", GLOBAL.0);
}
```

```text
static masih ada, hujung main
drop biasa
```

Lima nilai, satu `drop`.

| Punca | Kenapa |
|---|---|
| `process::exit`, `abort` | proses tamat di baris itu |
| `panic = "abort"` dalam `Cargo.toml` | tiada unwind, jadi tiada `Drop` semasa panic |
| panic kedua semasa unwind | abort |
| dibunuh: Task Manager, `kill -9`, elektrik | tiada kod anda yang berjalan |
| Ctrl+C, `SIGTERM` | sama, melainkan anda menangkapnya: [Graceful Shutdown](deployment.md#graceful-shutdown) |
| `main` tamat dahulu | thread lain dihentikan di tengah jalan. `join` jika kerjanya penting |
| `mem::forget`, `Box::leak`, `ManuallyDrop` | anda yang memintanya |
| kitaran `Rc` | tiada pemilik terakhir |
| `static` | hidup sehingga proses tamat |

Tiada satu pun daripada ini `unsafe`. Kod *safe* tidak boleh menjalankan `Drop` yang sama **dua kali**. Tetapi Rust tidak menjamin `Drop` berjalan.

Jadi rancang untuk kedua-duanya:

- **Data penting:** `flush()?` dan `commit()?` dengan jelas. Jangan biarkan `Drop` yang menyimpannya.
- **Sisa larian lepas:** bersihkan semasa program **bermula**, bukan hanya semasa tamat.
- **Kod keluar:** pulang daripada `main`, bukan `process::exit` dari tengah kod.

---

# 🔬 Di Bawah Tabir

**Siapa memanggil `drop` untuk medan?** Bagi setiap jenis yang perlu dibersihkan, compiler menjana satu fungsi tersembunyi, *drop glue*. Kerjanya: panggil `Drop::drop` anda jika ada, kemudian glue bagi setiap medan.

```rust
use std::mem::{needs_drop, size_of};

struct Log(&'static str);

impl Drop for Log {
    fn drop(&mut self) {
        println!("  tutup {}", self.0);
    }
}

struct Pelayan {
    _akses: Log,
    _ralat: Log,
    _port: u16,
}

impl Drop for Pelayan {
    fn drop(&mut self) {
        println!("  Pelayan::drop");
    }
}

struct Biasa(#[allow(dead_code)] u64);
struct DenganDrop(#[allow(dead_code)] u64);

impl Drop for DenganDrop {
    fn drop(&mut self) {}
}

fn main() {
    println!("{} {}", needs_drop::<Pelayan>(), needs_drop::<u16>());
    println!("{} {}", size_of::<Biasa>(), size_of::<DenganDrop>());
    let _p = Pelayan { _akses: Log("akses"), _ralat: Log("ralat"), _port: 80 };
}
```

```text
true false
8 8
  Pelayan::drop
  tutup akses
  tutup ralat
```

- `drop` anda hanya **langkah pertama** glue itu. Sebab itu semua medan masih hidup di dalamnya, dan anda tidak perlu membersihkannya sendiri.
- `u16` tiada apa-apa untuk dibersihkan, jadi medan `_port` tidak menambah kerja.
- `impl Drop` tidak menambah satu bait pun pada nilai itu. Jika compiler perlu mengingat sama ada sesuatu sudah dipindahkan, *drop flag* disimpan dalam fungsi, bukan dalam struct: [Move vs Copy](move_vs_copy.md#siapa-yang-drop--drop-flag).
- `Box<dyn Trait>` tidak tahu jenis isinya. Alamat glue yang betul ada dalam [vtable](trait_system.md#-di-bawah-tabir-monomorphization-vtable-dan-fat-pointer).

**Bagaimana panic pun membersihkan?** Tiada pencarian ajaib semasa panic. Compiler menulis laluan **kedua** bagi setiap panggilan yang boleh panic. Bagi `fn kerja(f: fn()) { let _l = Log(…); f(); }`, perwakilan dalaman compiler (MIR, `rustc --emit=mir`, rustc 1.100.1, dipendekkan) ialah:

```text
_4 = copy _1() -> [return: bb2, unwind: bb4];     // panggil f()

bb2:           drop(_2) -> …                      // f pulang seperti biasa
bb4 (cleanup): drop(_2) -> [return: bb5, unwind terminate(cleanup)];   // f panic
bb5 (cleanup): resume;                            // teruskan panic ke pemanggil
```

Dua `drop(_2)`, satu bagi setiap laluan, dan hanya satu yang berjalan. `terminate` ialah peraturan dalam [Bab 2](#bab-2-drop-trait--custom-destructor-): panic yang keluar daripada `drop` semasa pembersihan mematikan proses. Dengan `panic = "abort"`, laluan kedua itu tidak diperlukan.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Empat ralat berkaitan sudah ada rumah: [E0040](smart_pointers.md#ralat-5-e0040--memanggil-drop-secara-terus) (`x.drop()`), [E0184](move_vs_copy.md#ralat-2-e0184--copy-bersama-drop) (`Copy` + `Drop`), [E0509](move_vs_copy.md#ralat-3-e0509--memindahkan-medan-keluar-daripada-jenis-yang-ada-drop) (memindahkan medan keluar) dan [E0716](references_lifetimes.md#ralat-3-e0716--temporary-value-dropped-while-borrowed) (nilai sementara). Di sini lima yang lain.

## Ralat 1: Guard yang Hidup Lebih Lama daripada Datanya

```rust,compile_fail,E0597
struct Catat<'a>(&'a String);

impl Drop for Catat<'_> {
    fn drop(&mut self) {
        println!("tamat: {}", self.0);
    }
}

fn main() {
    let catat;
    let nama = String::from("import");
    catat = Catat(&nama);
    println!("mula: {}", catat.0);
}
```

```text
error[E0597]: `nama` does not live long enough
12 |     catat = Catat(&nama);
   |                   ^^^^^ borrowed value does not live long enough
14 | }
   | `nama` dropped here while still borrowed
   | borrow might be used here, when `catat` is dropped and runs the `Drop` code for type `Catat`
   = note: values in a scope are dropped in the opposite order they are defined
```

**Kenapa:** susunan drop terbalik, jadi `nama` dibuang sebelum `catat`. `Drop` untuk `catat` kemudian membaca `nama` yang sudah tiada. **Betulkan:** tukar turutan, `let nama` dahulu. Menariknya, buang `impl Drop` itu dan kod asal compile: tanpa `Drop`, tiada siapa yang membaca `nama` di hujung skop.

## Ralat 2: `drop` Terlalu Awal

```rust,compile_fail,E0505
struct Sambungan {
    baris: Vec<String>,
}

impl Sambungan {
    fn pertama(&self) -> &str {
        &self.baris[0]
    }
}

fn main() {
    let s = Sambungan { baris: vec!["Aina".into()] };
    let nama = s.pertama();
    drop(s); // pulangkan awal
    println!("{nama}");
}
```

```text
error[E0505]: cannot move out of `s` because it is borrowed
13 |     let nama = s.pertama();
   |                - borrow of `s` occurs here
14 |     drop(s); // pulangkan awal
   |          ^ move out of `s` occurs here
15 |     println!("{nama}");
   |                ---- borrow later used here
```

**Kenapa:** `nama` menunjuk ke dalam sambungan itu. **Betulkan:** `s.pertama().to_string()`, kemudian `drop(s)`. Salin keluar apa yang perlu, baru pulangkan.

## Ralat 3: `Drop` untuk Satu Jenis Generik Sahaja

```rust,compile_fail,E0366
struct Kotak<T>(T);

impl Drop for Kotak<String> {
    fn drop(&mut self) {
        println!("tutup {}", self.0);
    }
}

fn main() {
    let _k = Kotak(String::from("a"));
}
```

```text
error[E0366]: `Drop` impls cannot be specialized
3 | impl Drop for Kotak<String> {
  | ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  = note: `String` is not a generic parameter
```

**Kenapa:** setiap `Kotak<T>` mesti mempunyai `Drop` yang sama, atau tiada. **Betulkan:** letak syarat itu pada struct juga, `struct Kotak<T: Display>(T)`, dan tulis `impl<T: Display> Drop for Kotak<T>`. Atau buat struct berasingan untuk `String`.

## Ralat 4: `let _` pada Kunci

```rust,compile_fail
use std::sync::Mutex;

fn main() {
    let baki = Mutex::new(100);
    let _ = baki.lock().unwrap();
    println!("mengira…");
}
```

```text
error: non-binding let on a synchronization lock
5 |     let _ = baki.lock().unwrap();
  |         ^ this lock is not assigned to a binding and is immediately dropped
  = note: `#[deny(let_underscore_lock)]` (part of `#[deny(let_underscore)]`) on by default
```

**Kenapa:** kunci itu terbuka semula sebelum `println!`. Ini lint, bukan ralat bahasa, tetapi ia `deny` secara lalai. **Betulkan:** `let _guard = …`. Lint ini hanya mengenali kunci std. Untuk guard anda sendiri, hidupkan `#![warn(let_underscore_drop)]`; secara lalai, tiada siapa menegur.

## Ralat 5: `async fn drop`

```rust,compile_fail,E0053
struct Sesi;

impl Drop for Sesi {
    async fn drop(&mut self) {
        println!("selamat tinggal");
    }
}

fn main() {
    let _s = Sesi;
}
```

```text
error[E0053]: method `drop` has an incompatible type for trait
  = note: expected signature `fn(&mut Sesi) -> ()`
```

**Kenapa:** `async fn` memulangkan future, dan `Drop` mahu `()`. Tiada siapa yang akan menunggu future itu. **Betulkan:** `async fn tutup(self)` yang dipanggil dengan jelas: [Bab 9](#bab-9-drop-dalam-async--perangkap-tersembunyi-).

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …`v.clear()` pada `Vec<Guard>`? | Semua guard di-drop di situ, dari elemen pertama. `Vec` yang kosong masih hidup. |
| …saya memasukkan kunci yang sama dua kali ke dalam `HashMap`, dan membuang nilai pulangan `insert`? | Nilai lama di-drop pada baris itu. |
| …satu medan sudah dipindahkan keluar daripada struct (tanpa `impl Drop`)? | Medan yang tinggal di-drop di hujung skop. Medan yang berpindah ikut pemilik baharunya. |
| …`Drop` untuk satu elemen `Vec` panic? | Elemen yang lain masih di-drop, kemudian panic itu diteruskan. |
| …saya perlu tahu sama ada `Drop` berjalan kerana panic? | `std::thread::panicking()` memulangkan `true` semasa unwind. |
| …`Arc<Kolam>` ada tiga pemilik? | `Drop` untuk `Kolam` berjalan sekali, dalam thread yang melepaskan pemilik **terakhir**. |

---

# 🏗️ Makmal: Eksport Gaji

Kerja malam itu ditulis semula. Kini ada log langkah, folder sementara, kolam sambungan, transaksi, dan fail untuk bank. Semuanya bergantung pada `Drop`, dan lima tempat silap menggunakannya.

Tiada satu pun panic, dan compiler tidak memberi amaran.

## Kod Permulaan

`cargo new eksport`, kemudian ganti `src/main.rs`:

```rust
use std::cell::RefCell;
use std::collections::BTreeMap;
use std::io::{self, BufWriter, ErrorKind, Write};

/// Diari: setiap buka dan tutup ditulis di sini, mengikut turutan.
#[derive(Default)]
struct Diari(RefCell<Vec<String>>);

impl Diari {
    fn tulis(&self, baris: String) {
        self.0.borrow_mut().push(baris);
    }
}

/// Satu sumber. Pembukaan dan penutupannya direkod.
struct Sumber<'a> {
    nama: &'static str,
    diari: &'a Diari,
}

impl<'a> Sumber<'a> {
    fn buka(nama: &'static str, diari: &'a Diari) -> Self {
        diari.tulis(format!("+{nama}"));
        Sumber { nama, diari }
    }
}

impl Drop for Sumber<'_> {
    fn drop(&mut self) {
        self.diari.tulis(format!("-{}", self.nama));
    }
}

/// Jalankan `kerja` di dalam langkah `nama`: +nama, kerja, -nama.
fn langkah<T>(nama: &'static str, diari: &Diari, kerja: impl FnOnce() -> T) -> T {
    let _ = Sumber::buka(nama, diari);
    kerja()
}

/// Fail di dalam folder sementara. Fail mesti ditutup sebelum folder dibuang.
#[allow(dead_code)] // medan disimpan untuk Drop, bukan untuk dibaca
struct Eksport<'a> {
    folder: Sumber<'a>,
    fail: Sumber<'a>,
}

impl<'a> Eksport<'a> {
    fn buka(diari: &'a Diari) -> Self {
        let folder = Sumber::buka("folder", diari);
        let fail = Sumber::buka("fail", diari);
        Eksport { folder, fail }
    }
}

/// ID sambungan yang sedang bebas.
struct Kolam {
    bebas: RefCell<Vec<u32>>,
}

impl Kolam {
    /// Pinjam satu sambungan untuk `kerja`. Ia sentiasa pulang ke kolam.
    fn guna<T>(&self, kerja: impl FnOnce(u32) -> Result<T, String>) -> Result<T, String> {
        let id = self.bebas.borrow_mut().pop().ok_or("kolam habis")?;
        let hasil = kerja(id)?;
        self.bebas.borrow_mut().push(id);
        Ok(hasil)
    }
}

type Baki = BTreeMap<&'static str, u32>;

/// Perubahan pada `baki` dibatalkan, melainkan `sahkan` dipanggil.
struct Transaksi<'a> {
    baki: &'a mut Baki,
    asal: Baki,
}

impl<'a> Transaksi<'a> {
    fn mula(baki: &'a mut Baki) -> Self {
        let asal = baki.clone();
        Transaksi { baki, asal }
    }

    fn sahkan(self) {}
}

impl Drop for Transaksi<'_> {
    fn drop(&mut self) {
        *self.baki = std::mem::take(&mut self.asal);
    }
}

fn pindah(baki: &mut Baki, dari: &str, ke: &str, sen: u32) -> Result<(), String> {
    let t = Transaksi::mula(baki);
    let ada = t.baki.get_mut(dari).ok_or("pengirim tiada")?;
    *ada = ada.checked_sub(sen).ok_or("baki tidak cukup")?;
    *t.baki.get_mut(ke).ok_or("penerima tiada")? += sen;
    t.sahkan();
    Ok(())
}

/// Tulis semua baris. `Ok` bermaksud semuanya sudah sampai ke `fail`.
fn simpan(fail: impl Write, baris: &[&str]) -> io::Result<()> {
    let mut penulis = BufWriter::new(fail);
    for b in baris {
        writeln!(penulis, "{b}")?;
    }
    Ok(())
}

/// Cakera pura-pura dengan ruang terhad.
struct Cakera {
    ruang: usize,
    isi: Vec<u8>,
}

impl Write for Cakera {
    fn write(&mut self, data: &[u8]) -> io::Result<usize> {
        let n = data.len().min(self.ruang - self.isi.len());
        if n == 0 && !data.is_empty() {
            return Err(ErrorKind::StorageFull.into());
        }
        self.isi.extend_from_slice(&data[..n]);
        Ok(n)
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

fn main() {
    let diari = Diari::default();
    langkah("kira", &diari, || diari.tulis("jumlah".into()));
    println!("1. {}", diari.0.take().join(" "));

    drop(Eksport::buka(&diari));
    println!("2. {}", diari.0.take().join(" "));

    let kolam = Kolam { bebas: RefCell::new(vec![1]) };
    let salah: Result<u32, _> = kolam.guna(|_| Err("SQL salah".into()));
    println!("3. {salah:?}, kemudian {:?}", kolam.guna(|id| Ok(format!("guna #{id}"))));

    let mut baki = Baki::from([("Ali", 100), ("Siti", 0)]);
    let hasil = pindah(&mut baki, "Ali", "Siti", 30);
    println!("4. {hasil:?} {baki:?}");

    let mut cakera = Cakera { ruang: 8, isi: vec![] };
    let hasil = simpan(&mut cakera, &["Ali,70", "Siti,30"]);
    println!("5. {:?}, {} bait di cakera", hasil.map_err(|e| e.kind()), cakera.isi.len());
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::panic::{AssertUnwindSafe, catch_unwind};

    fn baki() -> Baki {
        Baki::from([("Ali", 100), ("Siti", 0)])
    }

    #[test]
    fn kolam_kosong_ialah_ralat() {
        let k = Kolam { bebas: RefCell::new(vec![7]) };
        let hasil = k.guna(|id| {
            assert_eq!(id, 7);
            Ok(k.guna(|_| Ok(())).is_err()) // pinjaman kedua, semasa yang pertama masih dipegang
        });
        assert_eq!((hasil, k.bebas.take()), (Ok(true), vec![7]));
    }

    #[test]
    fn pindah_gagal_dibatalkan() {
        let mut b = baki();
        assert!(pindah(&mut b, "Ali", "Abu", 30).is_err()); // Ali sudah ditolak ketika ini gagal
        assert!(pindah(&mut b, "Ali", "Siti", 101).is_err());
        assert_eq!(b, baki());
    }

    #[test]
    fn cakera_yang_cukup() {
        let mut isi = Vec::new();
        simpan(&mut isi, &["a", "b"]).unwrap();
        assert_eq!(isi, b"a\nb\n");
    }

    #[test]
    fn langkah_membungkus_kerja() {
        let d = Diari::default();
        let hasil = langkah("luar", &d, || langkah("dalam", &d, || 5));
        assert_eq!(hasil, 5);
        assert_eq!(d.0.take(), ["+luar", "+dalam", "-dalam", "-luar"]);
    }

    #[test]
    fn fail_ditutup_sebelum_folder() {
        let d = Diari::default();
        drop(Eksport::buka(&d));
        assert_eq!(d.0.take(), ["+folder", "+fail", "-fail", "-folder"]);
    }

    #[test]
    fn sambungan_sentiasa_pulang() {
        let k = Kolam { bebas: RefCell::new(vec![1]) };
        assert!(k.guna(|_| Err::<(), _>("SQL salah".into())).is_err());
        assert_eq!(*k.bebas.borrow(), [1], "selepas Err");
        let panik = catch_unwind(AssertUnwindSafe(|| k.guna(|_| -> Result<(), _> { panic!("bug") })));
        assert!(panik.is_err());
        assert_eq!(*k.bebas.borrow(), [1], "selepas panic");
    }

    #[test]
    fn pindah_berjaya_kekal() {
        let mut b = baki();
        assert_eq!(pindah(&mut b, "Ali", "Siti", 30), Ok(()));
        assert_eq!(b, Baki::from([("Ali", 70), ("Siti", 30)]));
    }

    #[test]
    fn cakera_penuh_dilaporkan() {
        let mut c = Cakera { ruang: 3, isi: vec![] };
        let e = simpan(&mut c, &["a", "b"]).unwrap_err();
        assert_eq!(e.kind(), ErrorKind::StorageFull);
    }
}
```

`cargo test` sekarang: 3 lulus, 5 gagal. `cargo run`:

```text
1. +kira -kira jumlah
2. +folder +fail -folder -fail
3. Err("SQL salah"), kemudian Err("kolam habis")
4. Ok(()) {"Ali": 100, "Siti": 0}
5. Ok(()), 8 bait di cakera
```

Baca kelima-lima baris itu sebelum meneruskan. Setiap satu menipu.

## Tugasan

`main` dan ujian tidak berubah. Medan dan jenis baharu dibenarkan.

1. **`langkah`**: langkah "kira" tamat sebelum kerjanya bermula.
2. **`Eksport`**: dalam makmal ini, fail mesti ditutup sebelum foldernya dibuang.
3. **`Kolam::guna`**: selepas satu SQL salah, kolam itu habis selama-lamanya. Sambungan mesti pulang juga apabila `kerja` panic.
4. **`Transaksi`**: pindahan itu `Ok`, tetapi RM tidak bergerak.
5. **`simpan`**: cakera hanya memuatkan 8 bait, dan hasilnya `Ok`.

**Output yang dijangka:**

```text
1. +kira jumlah -kira
2. +folder +fail -fail -folder
3. Err("SQL salah"), kemudian Ok("guna #1")
4. Ok(()) {"Ali": 70, "Siti": 30}
5. Err(StorageFull), 8 bait di cakera
```

<details>
<summary>💡 Petunjuk 1 — langkah</summary>

[`_` lawan `_nama`](#_-vs-_nama--perbezaan-kritikal). Satu perkataan.
</details>

<details>
<summary>💡 Petunjuk 2 — Eksport</summary>

Turutan `let` dalam `buka` tidak penting selepas nilai itu masuk ke dalam struct. Apa yang menentukan turutan medan?
</details>

<details>
<summary>💡 Petunjuk 3 — guna</summary>

`?` keluar sebelum `push`. Mengalihkan `push` ke atas `?` menyelesaikan `Err`, tetapi bukan panic. Anda perlukan sesuatu yang berjalan di **setiap** jalan keluar: struct kecil yang memegang `&Kolam` dan `id`.
</details>

<details>
<summary>💡 Petunjuk 4 — Transaksi</summary>

`sahkan(self)` mengambil pemilikan. Apa yang berlaku kepada `self` di hujung fungsi yang kosong itu? `Drop` perlu tahu bahawa kerja itu sudah disahkan.
</details>

<details>
<summary>💡 Petunjuk 5 — simpan</summary>

[Bab 5](#bab-5-file-handle--bila-ia-ditutup-). Siapa yang menulis baki buffer, dan siapa yang mendengar ralatnya?
</details>

<details>
<summary>✅ Penyelesaian</summary>

Lima bahagian yang berubah. Yang lain kekal:

```rust,ignore
/// Jalankan `kerja` di dalam langkah `nama`: +nama, kerja, -nama.
fn langkah<T>(nama: &'static str, diari: &Diari, kerja: impl FnOnce() -> T) -> T {
    let _langkah = Sumber::buka(nama, diari); // hidup sehingga hujung fungsi
    kerja()
}

/// Fail di dalam folder sementara. Fail mesti ditutup sebelum folder dibuang.
#[allow(dead_code)] // medan disimpan untuk Drop, bukan untuk dibaca
struct Eksport<'a> {
    fail: Sumber<'a>, // medan pertama di-drop dahulu
    folder: Sumber<'a>,
}

impl Kolam {
    /// Pinjam satu sambungan untuk `kerja`. Ia sentiasa pulang ke kolam.
    fn guna<T>(&self, kerja: impl FnOnce(u32) -> Result<T, String>) -> Result<T, String> {
        let id = self.bebas.borrow_mut().pop().ok_or("kolam habis")?;
        let pinjaman = Pinjaman { kolam: self, id };
        kerja(pinjaman.id)
    }
}

/// Sambungan yang sedang dipinjam. Ia pulang sendiri.
struct Pinjaman<'a> {
    kolam: &'a Kolam,
    id: u32,
}

impl Drop for Pinjaman<'_> {
    fn drop(&mut self) {
        self.kolam.bebas.borrow_mut().push(self.id);
    }
}

/// Perubahan pada `baki` dibatalkan, melainkan `sahkan` dipanggil.
struct Transaksi<'a> {
    baki: &'a mut Baki,
    asal: Option<Baki>, // None = sudah disahkan
}

impl<'a> Transaksi<'a> {
    fn mula(baki: &'a mut Baki) -> Self {
        let asal = Some(baki.clone());
        Transaksi { baki, asal }
    }

    fn sahkan(mut self) {
        self.asal = None;
    } // Drop masih berjalan di sini, tetapi tiada apa-apa untuk dibatalkan
}

impl Drop for Transaksi<'_> {
    fn drop(&mut self) {
        if let Some(asal) = self.asal.take() {
            *self.baki = asal;
        }
    }
}

/// Tulis semua baris. `Ok` bermaksud semuanya sudah sampai ke `fail`.
fn simpan(fail: impl Write, baris: &[&str]) -> io::Result<()> {
    let mut penulis = BufWriter::new(fail);
    for b in baris {
        writeln!(penulis, "{b}")?;
    }
    penulis.flush() // Drop juga menulis, tetapi ia menelan ralat
}
```

`cargo test` → `8 passed`.

**Kenapa begini:**

- **`Pinjaman`, bukan `push` di dua tempat.** `kerja` ialah kod orang lain. Ia boleh `Err`, dan ia boleh panic. Guard itu tidak peduli yang mana.
- **Medan `Eksport` bertukar tempat, bukan `buka`.** Folder masih dicipta dahulu. Hanya turutan penutupan yang berubah.
- **`Option<Baki>` atau `bool`?** Kedua-duanya betul. Dengan `Option`, "sudah disahkan" dan "ada salinan untuk dipulihkan" tidak boleh bercanggah, dan salinan itu dibebaskan sebaik sahaja ia tidak diperlukan.
- **`mem::forget(self)` dalam `sahkan` juga meluluskan semua ujian.** Ia melangkau `Drop`, dan bersama-samanya, membocorkan `asal` setiap kali pindahan berjaya. Ujian tidak nampak kebocoran memori. Anda perlu nampak.
- **`Drop` untuk `Transaksi` tidak pernah commit.** `pindah` yang keluar melalui `?` selepas menolak baki Ali mesti memulihkannya. Itulah ujian `pindah_gagal_dibatalkan`.
- **`flush` tidak memadam 8 bait yang sudah masuk.** Ralat memberitahu anda bahawa fail itu tidak lengkap. Untuk tidak meninggalkan fail separuh siap, gabungkan dengan guard daripada [Bab 8](#bab-8-guard-pattern-).
</details>

## 🏆 Cabaran

1. `guna` memberi `u32`. Jadikan ia memberi `&mut Sambungan` dengan bendera `rosak`, dan buang sambungan yang rosak dan bukan memulangkannya. Bagaimana kolam tahu ia perlu membuka yang baharu?
2. Tulis `ProgressGuard` yang mencetak `[SIAP]` atau `[GAGAL]`. `thread::panicking()` mengenali panic. Bagaimana pula dengan `Err`?
3. Tulis folder sementara sebenar yang memadam dirinya. Apa yang patut berlaku jika `remove_dir_all` gagal? Beri juga satu method `tutup(self) -> io::Result<()>`.
4. Beri `Transaksi` satu `titik_simpan()`, supaya sebahagian kerja boleh dibatalkan tanpa membatalkan semuanya.
5. Tulis kumpulan thread kecil yang menunggu semua pekerjanya dalam `Drop`. Apa yang berlaku jika seorang pekerja panic, dan `Drop` anda memanggil `join().unwrap()`?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Kolam itu mengira sambungan yang **wujud**, bukan yang bebas sahaja. Sambungan yang rosak mengurangkan kiraan itu, jadi ada ruang untuk membuka yang baharu.

```rust,ignore
use std::cell::Cell;

struct Sambungan {
    id: u32,
    rosak: bool,
}

struct Kolam {
    bebas: RefCell<Vec<Sambungan>>,
    wujud: Cell<u32>, // yang bebas + yang sedang dipinjam
    had: u32,
    id_akhir: Cell<u32>,
}

impl Kolam {
    fn baharu(had: u32) -> Self {
        Kolam { bebas: RefCell::default(), wujud: Cell::new(0), had, id_akhir: Cell::new(0) }
    }

    fn guna<T>(&self, kerja: impl FnOnce(&mut Sambungan) -> Result<T, String>) -> Result<T, String> {
        let bebas = self.bebas.borrow_mut().pop();
        let sambungan = match bebas {
            Some(s) => s,
            None if self.wujud.get() < self.had => self.buka(),
            None => return Err("kolam habis".into()),
        };
        let mut pinjaman = Pinjaman { kolam: self, sambungan: Some(sambungan) };
        kerja(pinjaman.sambungan.as_mut().expect("masih dipinjam"))
    }

    fn buka(&self) -> Sambungan {
        self.wujud.set(self.wujud.get() + 1);
        self.id_akhir.set(self.id_akhir.get() + 1);
        Sambungan { id: self.id_akhir.get(), rosak: false }
    }
}

struct Pinjaman<'a> {
    kolam: &'a Kolam,
    sambungan: Option<Sambungan>, // None hanya selepas drop
}

impl Drop for Pinjaman<'_> {
    fn drop(&mut self) {
        let Some(s) = self.sambungan.take() else { return };
        if s.rosak || std::thread::panicking() {
            self.kolam.wujud.set(self.kolam.wujud.get() - 1);
        } else {
            self.kolam.bebas.borrow_mut().push(s);
        }
    }
}
```

- Yang baharu dibuka oleh `guna` **seterusnya**, bukan oleh `Drop`. Membuka sambungan boleh gagal, dan `Drop` tidak boleh memulangkan ralat.
- `kerja` yang panic mungkin meninggalkan query separuh jalan, jadi sambungan itu dianggap rosak. `Err` biasa ("SQL salah") tidak: sambungannya masih elok.
- `main` dan dua ujian kolam perlu mengikut: `Kolam { bebas: … }` menjadi `Kolam::baharu(1)`, dan `|id|` menjadi `|s|` dengan `s.id`. Sambungan pertama kini sentiasa `#1`, bukan 7. Selepas panic, `bebas` kosong, dan `guna` yang seterusnya mendapat `#2`.

</details>

<details><summary>Jawapan 2</summary>

```rust
struct ProgressGuard {
    nama: &'static str,
    siap: bool,
}

impl ProgressGuard {
    fn mula(nama: &'static str) -> Self {
        ProgressGuard { nama, siap: false }
    }

    fn siap(mut self) {
        self.siap = true;
    }
}

impl Drop for ProgressGuard {
    fn drop(&mut self) {
        let status = if self.siap { "SIAP" } else { "GAGAL" };
        println!("[{status}] {}", self.nama);
    }
}

fn jumlah(nama: &'static str, teks: &str) -> Result<u32, std::num::ParseIntError> {
    let g = ProgressGuard::mula(nama);
    let mut n = 0;
    for t in teks.split(',') {
        n += t.parse::<u32>()?;
    }
    g.siap();
    Ok(n)
}

fn main() {
    assert_eq!(jumlah("Januari", "10,20"), Ok(30));
    assert!(jumlah("Februari", "10,tiga").is_err());
}
```

```text
[SIAP] Januari
[GAGAL] Februari
```

`Drop` tidak dapat melihat `Err`. Bagi `Drop`, `?` ialah `return` biasa, sama seperti berjaya. Jadi terbalikkan soalannya: anggap **gagal**, melainkan kod itu sendiri memanggil `siap()`. Panic turut mendapat `[GAGAL]`, dan `thread::panicking()` hanya diperlukan jika anda mahu membezakan panic daripada `Err`.

</details>

<details><summary>Jawapan 3</summary>

```rust
use std::path::{Path, PathBuf};
use std::{env, fs, io, process};

struct FolderSementara {
    laluan: PathBuf,
    ditutup: bool,
}

impl FolderSementara {
    fn baharu(nama: &str) -> io::Result<Self> {
        let laluan = env::temp_dir().join(format!("{nama}-{}", process::id()));
        fs::create_dir(&laluan)?; // gagal jika sudah wujud: jangan ambil folder orang lain
        Ok(FolderSementara { laluan, ditutup: false })
    }

    fn laluan(&self) -> &Path {
        &self.laluan
    }

    /// Padam sekarang, dan beritahu pemanggil jika gagal.
    fn tutup(mut self) -> io::Result<()> {
        self.ditutup = true; // Drop tidak perlu mencuba lagi
        fs::remove_dir_all(&self.laluan)
    }
}

impl Drop for FolderSementara {
    fn drop(&mut self) {
        if self.ditutup {
            return;
        }
        if let Err(e) = fs::remove_dir_all(&self.laluan) {
            eprintln!("tidak dapat memadam {}: {e}", self.laluan.display());
        }
    }
}

fn main() -> io::Result<()> {
    let f = FolderSementara::baharu("belajar-eksport")?;
    let laluan = f.laluan().to_path_buf();
    fs::write(laluan.join("gaji.csv"), "Ali,70")?;
    drop(f);
    assert!(!laluan.exists());

    let f = FolderSementara::baharu("belajar-eksport")?;
    fs::remove_dir(&laluan)?; // orang lain memadamnya dahulu
    assert!(f.tutup().is_err());
    Ok(())
}
```

Dalam `Drop`, log dan teruskan. Folder yang tertinggal hanya memenuhkan cakera; panic di situ boleh menghentikan seluruh proses jika program sudah sedang panic. Pemanggil yang **perlu** tahu, contohnya kerana folder itu mengandungi data gaji, memanggil `tutup()?`.

Folder juga tertinggal apabila proses dibunuh ([Bab 10](#bab-10-bila-drop-tidak-berjalan-)), jadi bersihkan sisa lama semasa program bermula. Dalam projek sebenar, crate `tempfile` sudah menyediakan semua ini, termasuk `close()` yang memulangkan `Result`.

</details>

<details><summary>Jawapan 4</summary>

```rust,ignore
impl Transaksi<'_> {
    fn titik_simpan(&mut self) -> Transaksi<'_> {
        Transaksi::mula(self.baki)
    }
}
```

Titik simpan ialah transaksi di dalam transaksi, dan guard yang sama sudah tahu caranya:

```rust,ignore
    #[test]
    fn sebahagian_dibatalkan() {
        let mut b = baki();
        let mut t = Transaksi::mula(&mut b);
        t.baki.insert("Ali", 70);
        {
            let s = t.titik_simpan();
            s.baki.insert("Ali", 0);
        } // tiada `sahkan`: kembali ke 70
        let s = t.titik_simpan();
        s.baki.insert("Siti", 30);
        s.sahkan();
        t.sahkan();
        assert_eq!(b, Baki::from([("Ali", 70), ("Siti", 30)]));
    }
```

`s` meminjam `t` dengan `&mut`, jadi compiler menolak `t.sahkan()` selagi `s` masih digunakan. Titik simpan yang sudah disahkan pun turut hilang jika `t` tidak disahkan: `t` menyimpan salinan dari permulaan.

Setiap titik simpan menyalin seluruh `Baki`. Untuk peta yang besar, simpan nilai lama bagi kunci yang berubah sahaja.

</details>

<details><summary>Jawapan 5</summary>

```rust
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::sync::{Arc, Mutex, mpsc};
use std::thread::{self, JoinHandle};

type Kerja = Box<dyn FnOnce() + Send>;

struct Kumpulan {
    hantar: Option<mpsc::Sender<Kerja>>,
    pekerja: Vec<JoinHandle<()>>,
}

impl Kumpulan {
    fn baharu(bilangan: usize) -> Self {
        let (hantar, terima) = mpsc::channel::<Kerja>();
        let terima = Arc::new(Mutex::new(terima));
        let pekerja = (0..bilangan)
            .map(|_| {
                let terima = Arc::clone(&terima);
                thread::spawn(move || {
                    loop {
                        let kerja = terima.lock().unwrap().recv(); // kunci dilepaskan di `;`
                        let Ok(kerja) = kerja else { break };
                        kerja();
                    }
                })
            })
            .collect();
        Kumpulan { hantar: Some(hantar), pekerja }
    }

    fn jalan(&self, kerja: impl FnOnce() + Send + 'static) {
        let hantar = self.hantar.as_ref().expect("wujud sehingga drop");
        hantar.send(Box::new(kerja)).expect("pekerja masih hidup");
    }
}

impl Drop for Kumpulan {
    fn drop(&mut self) {
        drop(self.hantar.take()); // tutup channel dahulu
        for p in self.pekerja.drain(..) {
            if p.join().is_err() {
                eprintln!("seorang pekerja panic");
            }
        }
    }
}

fn main() {
    let siap = Arc::new(AtomicU32::new(0));
    let kumpulan = Kumpulan::baharu(4);
    for _ in 0..100 {
        let siap = Arc::clone(&siap);
        kumpulan.jalan(move || {
            siap.fetch_add(1, Relaxed);
        });
    }
    drop(kumpulan); // menunggu semuanya
    assert_eq!(siap.load(Relaxed), 100);
}
```

Tanpa `self.hantar.take()`, `recv` menunggu kerja seterusnya selama-lamanya, dan `join` menunggu `recv`.

Dengan `join().unwrap()`, seorang pekerja yang panic menyebabkan salah satu daripada dua ini:

- **`Drop` berjalan seperti biasa:** thread utama turut panic, dari dalam `drop`. Pekerja selebihnya tidak ditunggu.
- **`Drop` berjalan semasa thread utama sudah panic:** panic kedua, dan proses itu **abort**. Tiada `Drop` lain yang berjalan.

Sebab itu `Drop` di atas hanya melaporkannya. Jika pemanggil perlu tahu, beri `tunggu(self) -> Result<(), …>`, seperti `tutup` dalam jawapan 3. Pekerja yang panic juga tidak diganti, jadi kumpulan itu mengecil. `catch_unwind(AssertUnwindSafe(kerja))` di dalam gelung mengekalkannya, tetapi `join` kemudian memberi `Ok`: log panic itu di situ.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** `struct Pelayan { log: Log, kolam: Kolam }`. `Drop` untuk `Kolam` menulis ke fail yang ditutup oleh `Drop` untuk `Log`. Apa yang patut dibuat?

- A) Tiada apa-apa  B) Tukar turutan medan  C) `mem::forget(log)`  D) Panggil `self.log.drop()`

<details><summary>Jawapan</summary>

**B.** Medan di-drop ikut definisi, jadi `log` ditutup dahulu. Letak `kolam` di atas. D tidak compile (E0040), dan C membocorkan log itu tanpa menulis bakinya.
</details>

**2. Ramal output.**

```rust
struct J(u32);

impl Drop for J {
    fn drop(&mut self) {
        print!("{} ", self.0);
    }
}

fn main() {
    let _a = J(1);
    let mut b = J(2);
    let _ = J(3);
    if b.0 == 2 {
        b.0 += 10;
    }
    b = J(4);
    let _c = b;
    print!("| ");
}
```

<details><summary>Jawapan</summary>

`3 12 | 4 1`. `J(3)` dibuang serta-merta. `b = J(4)` membuang nilai lama, yang ketika itu sudah 12. Di hujung: `_c` (4), kemudian `_a` (1). `b` sudah dipindahkan, jadi tiada apa-apa untuk dibuang.
</details>

**3. Cari bug.** `fn tulis(p: &Path, s: &str) -> io::Result<()> { let mut w = BufWriter::new(File::create(p)?); w.write_all(s.as_bytes())?; Ok(()) }`

<details><summary>Jawapan</summary>

Tiada `flush`. Jika teks itu muat dalam buffer, `write_all` hanya menulis ke situ. Ralat sebenar daripada cakera muncul semasa drop, lalu dibuang. Ganti `Ok(())` dengan `w.flush()`. Untuk satu tulisan sahaja, `fs::write(p, s)` lebih mudah.
</details>

**4. Betulkan.** `let tetapan = tetapan.lock().unwrap(); let had = tetapan.had; hantar_laporan(had);`. Laporan mengambil masa sepuluh saat, dan semua permintaan lain berhenti.

<details><summary>Jawapan</summary>

Guard `tetapan` hidup sehingga hujung skop. `let had = tetapan.lock().unwrap().had;` melepaskannya di `;`.
</details>

**5. Terangkan.** Kenapa pemboleh ubah di-drop dalam susunan terbalik, tetapi medan struct tidak?

<details><summary>Jawapan</summary>

Pemboleh ubah yang kemudian boleh meminjam daripada yang terdahulu, jadi yang kemudian mesti pergi dahulu. Medan struct yang biasa tidak boleh meminjam medan jirannya, jadi compiler tidak memerlukan susunan terbalik. Bahasa itu menetapkan turutan definisi, dan anda boleh memilihnya.
</details>

**6. Senario.** Rakan anda mencadangkan `commit()` di dalam `Drop`, "supaya tiada siapa terlupa". Apa jawapan anda?

<details><summary>Jawapan</summary>

`Drop` juga berjalan semasa `?` dan panic, jadi kerja separuh siap akan di-commit. Commit yang gagal pula tidak boleh dilaporkan. Terlupa `commit()` patut membatalkan kerja: itu nampak dalam ujian pertama. Commit yang salah hanya nampak dalam data pelanggan.
</details>

---

# 📌 Intipati

- `Drop` berjalan di setiap jalan keluar biasa: `}`, `return`, `?`, panic.
- Pemboleh ubah: terbalik. Medan dan elemen: ikut turutan.
- `let _ =` membuang serta-merta. `let _nama =` memegang.
- Shadowing menyembunyikan guard. Ia tidak melepaskannya.
- `Drop` tidak boleh melaporkan ralat. Dalam jalan berjaya, panggil `flush()?` atau `commit()?`.
- Guard: lalainya batal, dan `siap(self)` mengesahkan.
- `process::exit`, abort dan kitaran `Rc` melangkau `Drop`. Jangan bergantung padanya untuk data yang penting.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Ownership](ownership.md) | Siapa pemiliknya, dan bila ia berpindah |
| [Interior Mutability](interior_mutability.md) | Guard yang hidup terlalu lama dalam `match` dan gelung |
| [Multithreading](multithreading.md) | Deadlock dua kunci, poisoning, `join` |
| [File Operations](file_operations.md) | `BufWriter`, tulisan atom, fail sementara |
| [Async Rust Guide](async_rust_guide.md) | Pembatalan dan graceful shutdown |
| [Unsafe Rust](unsafe_rust.md) | `Drop` untuk memori yang anda urus sendiri |

---

# 📋 Rujukan Pantas: Drop

| Mahu | Tulis |
|---|---|
| buang sekarang | `drop(x);` |
| pegang sehingga hujung skop | `let _guard = …;` |
| ambil nilai, lepaskan kunci | `let n = m.lock().unwrap().n;` |
| hadkan hayat | `let n = { let g = …; g.n };` |
| tentukan susunan medan | susun dalam `struct`, yang bergantung di atas |
| pindahkan medan keluar dalam `Drop` | medan `Option<T>`, dan `self.x.take()` |
| pastikan data sampai | `w.flush()?;`, kemudian `w.get_ref().sync_all()?;` jika perlu tahan elektrik terputus |
| batal secara lalai | medan `siap: bool`, `fn siap(mut self) -> Result<…>` |
| kunci dalam `Drop` | `m.lock().unwrap_or_else(PoisonError::into_inner)` |
| penutup async | `x.tutup().await;`, dan `Drop` yang memberi amaran |
| kod keluar | `fn main() -> ExitCode` |

---

*Malam berikutnya, eksport itu gagal: cakera penuh. Kali ini penjadual menjadi merah, dan bank tidak perlu menelefon.* 🦀
