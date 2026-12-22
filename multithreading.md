# 🧵 Multithreading: Siapa Menunggu Siapa?

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 3 · Lanjutan** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Ownership](ownership.md), [Smart Pointers](smart_pointers.md), [Closures & Iterators](closures_iterators.md)
>
> 🎯 **Anda akan boleh:**
> - mulakan, tunggu dan namakan thread, dan kesan apabila ia panic
> - pilih antara `thread::scope` dengan `spawn` + `Arc`
> - lepaskan kunci sebelum bekerja, dan kunci sekali sahaja di hujung
> - putuskan apa yang patut dibuat dengan `Mutex` yang beracun
> - elakkan deadlock dua kunci dengan satu turutan
> - bahagi kerja antara pekerja tanpa kehilangan satu pun
> - guna `Condvar` dan `Barrier` dengan betul
> - baca dan betulkan 5 ralat thread
> - tentukan bila Rayon, bila async, dan bila satu thread sudah cukup
>
> ➡️ **Seterusnya:** [Data Race Detection](data_race_detection.md) · 🔗 **Berkaitan:** [Async/Await Asas](async.md), [Interior Mutability](interior_mutability.md)
<!-- meta:end -->

> Bab ini rumah **canonical** bagi thread OS: memulakan dan menunggunya, panic di dalamnya, `thread::scope`, *poisoning*, deadlock dua kunci, membahagi kerja melalui channel, `Condvar`, dan Rayon.
> Bila guard dilepaskan → [Interior Mutability](interior_mutability.md#nilai-sementara-dalam-kepala-pernyataan) dan [Drop & Lifecycle](drop_lifecycle.md#bab-6-mutex-lock--deadlock-dari-scope-salah-). `sync_channel` dan giliran penuh → [Queue](queue_operations.md#bab-6-antara-thread-). Data race dan alat mengesannya → [Data Race](data_race_detection.md). Atomic → [Atomic & Cache](atomic_cache.md).
>
> Output daripada rustc 1.100.1, edition 2024. Masa diukur pada PC Windows dengan 28 CPU logik, jadi nombor anda akan berbeza. Ralat ialah petikan. Mesej panic pergi ke stderr dan tidak ditunjukkan dalam output.

---

## 🎬 Senario: Empat Pekerja, Laju Seorang

Lapan resit perlu dicetak. Setiap satu mengambil 100 ms. Dengan seorang pekerja: 800 ms. Pengaturcara menambah tiga pekerja lagi, dan semuanya mengambil kerja daripada satu giliran:

```rust
use std::sync::{Mutex, mpsc};
use std::thread;
use std::time::{Duration, Instant};

fn cetak_resit(_nombor: u32) {
    thread::sleep(Duration::from_millis(100)); // pencetak yang perlahan
}

fn main() {
    let mula = Instant::now();
    let (tx, rx) = mpsc::channel();
    for nombor in 1..=8 {
        tx.send(nombor).unwrap();
    }
    drop(tx); // tiada lagi kerja
    let rx = Mutex::new(rx);

    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                while let Ok(nombor) = rx.lock().unwrap().recv() {
                    cetak_resit(nombor);
                }
            });
        }
    });
    println!("kira-kira {} ms", mula.elapsed().as_millis() / 100 * 100);
}
```

Empat pekerja sepatutnya siap dalam 200 ms:

```text
kira-kira 800 ms
```

Tiada ralat, tiada amaran, dan setiap resit dicetak. Hanya jam yang tahu. Puncanya satu baris:

```text
while let Ok(nombor) = rx.lock().unwrap().recv() {
                       └── guard ini hidup sehingga `}` di hujung badan gelung
```

Pekerja pertama mengambil resit dan **masih memegang kunci** semasa mencetaknya. Tiga yang lain beratur di luar. Tukar kepada ini:

```rust,ignore
loop {
    let Ok(nombor) = rx.lock().unwrap().recv() else { break }; // guard tamat di `;`
    cetak_resit(nombor);
}
```

```text
kira-kira 200 ms
```

Rust menghalang *data race* semasa compile. Ia **tidak** menghalang thread daripada menunggu terlalu lama, menunggu selama-lamanya, atau mati tanpa disedari. Bab ini tentang tiga perkara itu.

## 🤔 Fikir Dulu

1. Satu thread panic. Adakah program berhenti?
2. Bolehkah program Rust yang compile tergantung selama-lamanya?
3. Anda ada 28 CPU. Adakah 28 thread 28 kali lebih laju?

<details>
<summary>💡 Jawapan</summary>

1. Biasanya tidak, kecuali thread itu `main`. Dalam `thread::scope`, panic yang tidak di-`join` sampai kepada pemanggil. Dengan `spawn`, selalunya tiada sesiapa perasan. [Bab 2](#bab-2-nilai-dan-panic-).
2. Ya, dengan mudah. [Deadlock](#deadlock--bahaya).
3. Tidak. Dalam ukuran kami, 10 kali. Untuk kerja yang kecil, lebih **perlahan**. [Bab 10](#bab-10-berapa-thread-).
</details>

## 🗺️ Visual: Kunci di Tangan Siapa

```text
 while let …lock()…            loop { let … = …lock()…; }

 P1 ██████▶                    P1 █░░░░░█░░░░░
 P2       ██████▶              P2  █░░░░░█░░░░░
 P3             ██████▶        P3   █░░░░░█░░░░░
 P4                   ██████▶  P4    █░░░░░█░░░░░

 █ memegang kunci    ░ bekerja tanpa kunci
```

## 🍳 Analogi: Dapur Restoran

| Dapur | Rust |
|---|---|
| Tukang masak | thread |
| Papan pesanan | channel |
| Satu pisau yang baik | `Mutex` |
| Tukang masak membawa pisau semasa menunggu nasi masak | guard yang hidup terlalu lama |
| Dua tukang masak, masing-masing memegang satu alat yang diperlukan oleh yang lain | deadlock |
| Tukang masak pengsan di stor, dan tiada orang memeriksa | panic tanpa `join` |

---

## Peta Pembelajaran

| Bab | Soalan |
|---|---|
| 1–2 | Siapa menunggu thread, dan apa jadi apabila ia panic? |
| 3–4 | Bagaimana data masuk ke dalam thread? |
| 5–6 | Bagaimana beberapa thread mengubah data yang sama? |
| 7–8 | Bagaimana mereka menghantar kerja dan isyarat? |
| 9–10 | Bila tidak menulis semua ini sendiri, dan berapa thread? |

---

# BAB 1: Mula dan Tunggu 🧵

```rust
use std::thread;

fn main() {
    let anak = thread::spawn(|| (1..=1_000_000u64).sum::<u64>());
    println!("main boleh buat kerja lain di sini");

    let jumlah = anak.join().unwrap(); // tunggu, dan ambil hasilnya
    println!("{jumlah}");
}
```

```text
main boleh buat kerja lain di sini
500000500000
```

`spawn` memulakan satu thread sistem operasi dan terus kembali. Turutan antara dua thread **tidak dijanjikan**. Hanya `join` yang menjanjikan sesuatu: selepas ia kembali, thread itu sudah tamat.

**Tanpa `join`, thread itu mungkin tidak sempat siap.** Apabila `main` tamat, seluruh program tamat:

```rust
use std::thread;
use std::time::Duration;

fn main() {
    thread::spawn(|| {
        thread::sleep(Duration::from_millis(500));
        println!("emel dihantar"); // tidak pernah sampai ke sini
    });
    println!("main tamat");
}
```

```text
main tamat
```

`thread::Builder` memberi nama dan saiz stack. **Beri nama.** Nama itu muncul dalam mesej panic, dan `thread '<unnamed>' (54048) panicked at …` tidak membantu pada jam 3 pagi:

```rust
use std::thread;

fn main() {
    let h = thread::Builder::new()
        .name("resit-1".into())
        .spawn(|| thread::current().name().map(str::to_string))
        .expect("sistem operasi enggan memberi thread");
    println!("{:?}", h.join().unwrap());
}
```

```text
Some("resit-1")
```

`Builder::spawn` memulangkan `Err` jika sistem operasi enggan; `thread::spawn` pula panic. Stack lalai bagi thread yang di-`spawn` ialah 2 MiB. Stack `main` pula ditentukan oleh sistem operasi: biasanya 8 MiB pada Linux, dan 1 MiB pada Windows. Jadi rekursi yang selamat di satu tempat boleh melimpah di tempat lain, dan limpahan stack mematikan **seluruh program**, bukan thread itu sahaja.

---

# BAB 2: Nilai dan Panic ↩️

`join()` memulangkan `Result`. `Err` bermaksud thread itu panic:

```rust
use std::thread;

fn main() {
    let kerja = ["12", "x", "30"].map(|teks| thread::spawn(move || teks.parse::<i32>().unwrap()));

    for (i, h) in kerja.into_iter().enumerate() {
        match h.join() {
            Ok(n) => println!("{i}: {n}"),
            Err(_) => println!("{i}: thread panic"),
        }
    }
    println!("main masih hidup");
}
```

```text
0: 12
1: thread panic
2: 30
main masih hidup
```

| Siapa panic | Kesan |
|---|---|
| thread daripada `thread::spawn` | hanya thread itu mati. Anda tahu **jika** anda memanggil `join` dan melihat `Err` |
| thread dalam `thread::scope`, tanpa `join` | `scope` sendiri panic: `a scoped thread panicked` |
| `main` | program tamat, bersama semua thread |
| mana-mana, dengan `panic = "abort"` | program tamat |

Baris pertama itulah yang bahaya. `let _ = h.join();` membuang satu-satunya berita kematian. Mesej panic masih ditulis ke stderr, tetapi program terus berjalan, dan tamat dengan kod 0.

Tiga pilihan yang jujur:

- `h.join().unwrap()`: jatuh bersama. Lalai yang baik untuk program kecil.
- Pulangkan `Result` dari dalam thread. Kegagalan yang dijangka bukan panic.
- `catch_unwind` di sekeliling **satu kerja**, supaya pekerja itu hidup untuk kerja seterusnya. Anda akan menulisnya dalam [Makmal](#-makmal-dokumen-yang-hilang).

---

# BAB 3: Data Masuk ke Dalam Thread 🏠

`thread::spawn` tidak tahu bila thread itu tamat. Jadi closure-nya mesti `'static`: ia mesti **memiliki** semua yang ia guna. Itulah kerja `move`:

```rust
use std::thread;

fn main() {
    let nama = String::from("Ali");
    let umur = 30;
    let h = thread::spawn(move || format!("{nama}, {umur}"));
    println!("{} | {umur}", h.join().unwrap()); // `umur` disalin (Copy); `nama` sudah berpindah
}
```

```text
Ali, 30 | 30
```

## Pinjam Sahaja: `thread::scope`

Selalunya thread tamat **sebelum** fungsi anda tamat. `thread::scope` menjanjikan itu, jadi thread di dalamnya boleh meminjam, termasuk `&mut`:

```rust
use std::thread;

fn main() {
    let mut harga = vec![100, 250, 400, 50];
    let cukai = 6;

    thread::scope(|s| {
        for bahagian in harga.chunks_mut(2) {
            s.spawn(move || {
                for h in bahagian {
                    *h += *h * cukai / 100;
                }
            });
        }
    }); // semua thread sudah tamat di sini

    println!("{harga:?}");
}
```

```text
[106, 265, 424, 53]
```

Tiada `Arc`, tiada `Mutex`, tiada `clone`. Dua thread menulis ke dalam `Vec` yang sama, dan compiler tahu bahagiannya tidak bertindih.

| | `thread::spawn` | `thread::scope` |
|---|---|---|
| Boleh meminjam pemboleh ubah tempatan | tidak | ya |
| Boleh hidup lebih lama daripada fungsi | ya | tidak |
| Terlupa `join` | thread mungkin terputus | ditunggu secara automatik |
| Guna untuk | kerja latar yang panjang | membahagi satu kerja |

**Mulakan dengan `scope`.** Pilih `spawn` apabila thread itu memang perlu terus hidup.

---

# BAB 4: Arc: Berkongsi Tanpa Tarikh Tamat 🔗

Apabila thread hidup lebih lama daripada fungsi yang menciptanya, tiada siapa boleh dipinjam. `Arc` memberi setiap thread hak milik bersama ke atas **satu** data:

```rust
use std::sync::Arc;
use std::thread;

fn main() {
    let tetapan = Arc::new(vec!["localhost", "5432"]);

    let mut pekerja = Vec::new();
    for i in 0..3 {
        let tetapan = Arc::clone(&tetapan); // satu klon untuk setiap thread, SEBELUM `move`
        pekerja.push(thread::spawn(move || format!("pekerja {i} -> {}", tetapan[0])));
    }
    for h in pekerja {
        println!("{}", h.join().unwrap());
    }
    println!("pemilik: {}", Arc::strong_count(&tetapan));
}
```

```text
pekerja 0 -> localhost
pekerja 1 -> localhost
pekerja 2 -> localhost
pemilik: 1
```

`Arc::clone` menyalin penunjuk dan menambah satu kiraan. Datanya tidak disalin. Isi `Arc` boleh dibaca sahaja; untuk mengubahnya, letak `Mutex` di dalam. Asas `Rc` dan `Arc`: [Smart Pointers](smart_pointers.md).

## Siapa Boleh Menyeberang

Compiler menyemak dua trait. `Send`: nilai boleh **dipindahkan** ke thread lain. `Sync`: `&nilai` boleh **dikongsi**.

| Jenis | Pindah (`Send`) | Kongsi (`Sync`) | Ganti dengan |
|---|---|---|---|
| `i32`, `String`, `Vec<i32>` | ya | ya | |
| `Rc<T>` | tidak | tidak | `Arc<T>` |
| `Cell<i32>`, `RefCell<i32>` | ya | tidak | atomic, `Mutex` |
| `Mutex<i32>` | ya | ya | |
| `MutexGuard<i32>` | tidak | ya | lepaskan, kunci semula di sana |
| `mpsc::Receiver<i32>` | ya | tidak | `Mutex<Receiver<i32>>` |

Anda jarang menulis `Send` atau `Sync`. Anda hanya membaca ralatnya. Ceritanya yang penuh: [Data Race](data_race_detection.md#bab-1-garanti-compiler--send--sync-).

---

# BAB 5: Mutex — Thread-Safe Mutability 🔒

`Mutex<T>` membenarkan satu thread pada satu masa. `lock()` menunggu giliran, dan guard yang di-drop membuka kunci.

Soalan pertama bukan "di mana saya letak kunci?" tetapi "**bolehkah saya mengunci kurang kerap?**"

```rust
use std::sync::Mutex;
use std::thread;

fn main() {
    let jumlah = Mutex::new(0u64);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                let mut separa = 0; // milik thread ini sahaja
                for n in 1..=1_000_000 {
                    separa += n;
                }
                *jumlah.lock().unwrap() += separa; // satu kunci, bukan sejuta
            });
        }
    });
    println!("{}", jumlah.into_inner().unwrap());
}
```

```text
2000002000000
```

| 4 thread, sejuta tambahan setiap satu, `--release` | Masa |
|---|---|
| mengunci untuk **setiap** tambahan | kira-kira 590 ms |
| satu thread, tanpa kunci | kira-kira 2 ms |
| setiap thread mengira sendiri, satu kunci di hujung | kira-kira 1 ms |

Versi pertama menggunakan empat CPU untuk menjadi beratus kali lebih perlahan daripada satu. (Apabila PC itu sibuk, bezanya masih melebihi 60 kali.)

## Mutex Poisoning

Thread ini panic **di tengah-tengah** satu perubahan:

```rust
use std::sync::Mutex;
use std::thread;

struct Akaun {
    ali: i64,
    siti: i64,
}

fn semak_had(sen: i64) {
    assert!(sen <= 20, "melebihi had harian");
}

fn main() {
    let akaun = Mutex::new(Akaun { ali: 100, siti: 100 });

    let hasil = thread::scope(|s| {
        s.spawn(|| {
            let mut a = akaun.lock().unwrap();
            a.ali -= 30;
            semak_had(30); // panic di sini
            a.siti += 30;
        })
        .join()
    });
    println!("thread panic: {}", hasil.is_err());

    match akaun.lock() {
        Ok(a) => println!("jumlah {}", a.ali + a.siti),
        Err(racun) => {
            let a = racun.into_inner(); // guard itu masih ada di dalam ralat
            println!("beracun: ali {}, siti {}, jumlah {}", a.ali, a.siti, a.ali + a.siti);
        }
    }
}
```

```text
thread panic: true
beracun: ali 70, siti 100, jumlah 170
```

RM0.30 hilang. `Mutex` tahu pemegangnya panic, jadi ia ditanda *poisoned*, dan **setiap** `lock()` selepas itu memberi `Err`. Itu amaran: "data ini mungkin separuh siap". (`Err` itu **masih memegang kunci**. Memanggil `lock()` sekali lagi semasa `racun` hidup bermaksud mengunci dua kali dalam satu thread: pada PC kami, ia tergantung.)

Dalam pelayan web, itu juga bermaksud satu permintaan yang rosak menjatuhkan setiap permintaan berikutnya yang memanggil `.lock().unwrap()` pada kunci yang sama. Pilih dengan sedar:

| Data di dalam | Tindakan |
|---|---|
| boleh separuh siap (dua baki, dua senarai) | `.lock().unwrap()`: berhenti, jangan teruskan dengan data yang salah |
| sah selepas setiap baris (kaunter, cache) | `.lock().unwrap_or_else(PoisonError::into_inner)` |
| boleh dibina semula | bina semula, kemudian `clear_poison()` |

Dan yang terbaik: **jangan panic sambil memegang kunci.** Panggil `semak_had` sebelum `lock()`. (Selepas `lock()` tetapi sebelum menyentuh `ali`, datanya selamat, tetapi kunci itu tetap beracun.) `RwLock` hanya beracun apabila **penulis** panic, bukan pembaca.

## Deadlock — Bahaya!

Dua thread memerlukan dua kunci, dalam turutan yang bertentangan. Program sebenar akan tergantung. `try_lock` membolehkan kita melihatnya tanpa tergantung:

```rust
use std::sync::{Barrier, Mutex};
use std::thread;

fn main() {
    let (ali, siti) = (Mutex::new(1000), Mutex::new(1000));
    let serentak = Barrier::new(2);

    let cuba = |pertama: &Mutex<i64>, kedua: &Mutex<i64>| {
        let _g = pertama.lock().unwrap();
        serentak.wait(); // kini setiap thread memegang satu kunci
        let dapat = kedua.try_lock().is_ok(); // `lock()` di sini tidak akan kembali
        serentak.wait(); // jangan lepaskan sebelum yang lain mencuba
        dapat
    };

    thread::scope(|s| {
        let a = s.spawn(|| cuba(&ali, &siti)); // Ali bayar Siti
        let b = s.spawn(|| cuba(&siti, &ali)); // Siti bayar Ali
        println!("{} {}", a.join().unwrap(), b.join().unwrap());
    });
}
```

```text
false false
```

```text
 thread A: pegang ali  ──► mahu siti ─┐
                                      ├── tiada siapa akan melepaskan dahulu
 thread B: pegang siti ──► mahu ali  ─┘
```

Compiler tidak mengesannya. Ujian anda mungkin juga tidak, kerana ia memerlukan masa yang malang.

**Pembaikan: semua orang mengunci dalam turutan yang sama.** Di sini, akaun dengan indeks yang lebih kecil dahulu, tanpa mengira arah wang:

```rust
use std::sync::Mutex;
use std::thread;

fn pindah(akaun: &[Mutex<i64>], dari: usize, ke: usize, sen: i64) -> bool {
    if dari == ke {
        return false; // mengunci kunci yang sama dua kali
    }
    let kecil = akaun[dari.min(ke)].lock().unwrap();
    let besar = akaun[dari.max(ke)].lock().unwrap();
    let (mut dari, mut ke) = if dari < ke { (kecil, besar) } else { (besar, kecil) };

    if *dari < sen {
        return false;
    }
    *dari -= sen;
    *ke += sen;
    true
}

fn main() {
    let akaun = [Mutex::new(1000), Mutex::new(1000)];
    thread::scope(|s| {
        s.spawn(|| (0..100_000).for_each(|_| _ = pindah(&akaun, 0, 1, 1)));
        s.spawn(|| (0..100_000).for_each(|_| _ = pindah(&akaun, 1, 0, 1)));
    });
    let jumlah: i64 = akaun.iter().map(|a| *a.lock().unwrap()).sum();
    println!("{jumlah} {}", pindah(&akaun, 0, 0, 5));
}
```

```text
2000 false
```

Buang `if dari == ke`, dan baris terakhir tergantung pada PC kami: satu thread cukup untuk deadlock. (Std tidak menjanjikan sama ada mengunci dua kali akan tergantung atau panic.) (Anda pernah melihat akaun yang membayar dirinya sendiri dalam [Unsafe Rust](unsafe_rust.md).)

| Cara mengelak | Nota |
|---|---|
| satu kunci untuk data yang berubah bersama | paling mudah. Cuba ini dahulu |
| turutan yang tetap | tulis turutannya dalam ulasan |
| jangan panggil kod orang lain sambil memegang kunci | anda tidak tahu apa yang dikuncinya |
| `try_lock`, lepaskan semuanya, cuba semula | `Mutex` std tiada versi "tunggu paling lama 5 saat" |

---

# BAB 6: RwLock — Many Readers, One Writer 📖

`RwLock` membenarkan banyak `read()` serentak, atau satu `write()`. Asasnya: [Interior Mutability](interior_mutability.md#bab-6-rwlockt--readerswriter-lock-).

"Banyak baca" belum cukup sebagai sebab. Kami mengukur **pembaca sahaja**, tanpa seorang penulis pun, dengan `--release`:

| Pembaca | `Mutex` | `RwLock` |
|---|---|---|
| 1 thread, bacaan singkat | 6 ms | 6 ms |
| 8 thread, bacaan singkat | kira-kira 320 ms | kira-kira 350 ms |
| 28 thread, bacaan singkat | kira-kira 1.0 s | kira-kira 1.4 s |
| 8 thread, setiap bacaan memegang kunci 1 ms | 133 ms | 16 ms |

(Tiga baris pertama: 200,000 bacaan setiap thread. Baris terakhir: 10.)

`RwLock` menang hanya apabila setiap pembaca **memegang kunci agak lama**. Untuk bacaan singkat ia tidak lebih laju, kerana setiap `read()` pun mengubah satu kiraan yang dikongsi oleh semua pembaca. Satu ukuran pertama kami memberi keputusan yang bertentangan, dan hanya ulangan yang membetulkannya. Ukur kod anda sendiri, lebih daripada sekali.

## RwLock Pattern — Cache

Baca dahulu. Jika tiada, ambil kunci menulis, dan **semak semula**:

```rust
use std::collections::HashMap;
use std::sync::RwLock;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::thread;

#[derive(Default)]
struct Cache {
    data: RwLock<HashMap<u32, String>>,
    kira: AtomicU32, // berapa kali kita benar-benar ke pangkalan data
}

impl Cache {
    fn nama(&self, id: u32) -> String {
        if let Some(nama) = self.data.read().unwrap().get(&id) {
            return nama.clone();
        } // kunci membaca dilepaskan di sini

        let mut data = self.data.write().unwrap();
        // Thread lain mungkin sudah mengisinya sementara kita menunggu.
        data.entry(id).or_insert_with(|| self.ambil_dari_db(id)).clone()
    }

    fn ambil_dari_db(&self, id: u32) -> String {
        self.kira.fetch_add(1, Relaxed);
        format!("pekerja-{id}")
    }
}

fn main() {
    let cache = Cache::default();
    thread::scope(|s| {
        for _ in 0..8 {
            s.spawn(|| cache.nama(7));
        }
    });
    println!("{} {}", cache.nama(7), cache.kira.load(Relaxed));
}
```

```text
pekerja-7 1
```

Lapan thread, satu perjalanan ke pangkalan data. `insert` terus tanpa `entry` boleh menjadikannya lapan. Harganya: semua orang menunggu semasa `ambil_dari_db`, termasuk pembaca `id` lain. Jika kerja itu perlahan, kira di luar kunci dan terima bahawa ia mungkin dikira dua kali.

---

# BAB 7: Channels — Komunikasi Antara Thread 📬

Daripada mengunci data bersama, **hantar** data itu. Pemiliknya bertukar, jadi tiada apa yang perlu dikunci. Asas `channel`, `sync_channel` dan giliran penuh ada dalam [Queue](queue_operations.md#bab-6-antara-thread-).

Banyak penghantar, satu penerima:

```rust
use std::sync::mpsc;
use std::thread;

fn main() {
    let (tx, rx) = mpsc::channel();
    for cawangan in ["Utara", "Selatan", "Timur"] {
        let tx = tx.clone();
        thread::spawn(move || tx.send((cawangan, cawangan.len())).unwrap());
    }
    drop(tx); // tanpa ini, gelung di bawah tidak akan tamat

    let mut jualan: Vec<_> = rx.iter().collect(); // turutan sampai: tidak dijanjikan
    jualan.sort();
    println!("{jualan:?}");
}
```

```text
[("Selatan", 7), ("Timur", 5), ("Utara", 5)]
```

`rx.iter()` tamat hanya apabila **setiap** `tx` sudah di-drop, termasuk yang asal.

## Channel untuk Work Distribution

Arah sebaliknya, satu giliran dan banyak pekerja, tidak datang siap. `Receiver` tidak boleh diklon. Kongsi satu di belakang `Mutex`, seperti Senario, tetapi lepaskan kunci sebelum bekerja:

```rust
use std::sync::{Mutex, mpsc};
use std::thread;

fn main() {
    let (tx, rx) = mpsc::sync_channel::<u32>(4); // paling banyak 4 menunggu
    let rx = Mutex::new(rx);

    let jumlah: u32 = thread::scope(|s| {
        let pekerja: Vec<_> = (0..3)
            .map(|_| {
                s.spawn(|| {
                    let mut jumlah = 0;
                    loop {
                        let Ok(n) = rx.lock().unwrap().recv() else { break };
                        jumlah += n * n; // kerja, tanpa kunci
                    }
                    jumlah
                })
            })
            .collect();

        for n in 1..=100 {
            tx.send(n).unwrap();
        }
        drop(tx); // "tiada lagi kerja"
        pekerja.into_iter().map(|p| p.join().unwrap()).sum()
    });
    println!("{jumlah}");
}
```

```text
338350
```

> ⚠️ **Perangkap.** `rx` dimiliki oleh `main`, bukan pekerja. Jika ketiga-tiga pekerja mati, `rx` masih hidup, jadi `send` tidak memberi `Err`. Ia menunggu ruang selama-lamanya. Sebab itu satu kerja yang panic tidak boleh dibiarkan membunuh pekerjanya.

**Adakah semua kerja sudah diketahui sejak awal?** Anda tidak memerlukan channel. `Mutex<Iterator>` ialah giliran juga: `giliran.lock().unwrap().next()`. Anda akan menggunakannya dalam Makmal. Untuk beberapa penerima tanpa `Mutex`, atau menunggu dua channel serentak, ada crate `crossbeam-channel`.

## Satu Pemilik, Banyak Peminta

Sesetengah benda patut disentuh oleh **satu** thread sahaja: satu sambungan, satu fail, satu library C. Biar satu thread memilikinya, dan hantar permintaan bersama tempat untuk menjawab:

```rust
use std::sync::mpsc::{self, Sender};
use std::thread;

enum Arahan {
    Tambah(u32),
    Baki(Sender<u32>), // "jawab di sini"
}

fn main() {
    let (tx, rx) = mpsc::channel();
    let pemilik = thread::spawn(move || {
        let mut stok = 0; // tiada Mutex: hanya thread ini menyentuhnya
        for arahan in rx {
            match arahan {
                Arahan::Tambah(n) => stok += n,
                Arahan::Baki(balas) => _ = balas.send(stok), // peminta mungkin sudah pergi
            }
        }
    });

    tx.send(Arahan::Tambah(5)).unwrap();
    tx.send(Arahan::Tambah(3)).unwrap();
    let (balas, jawapan) = mpsc::channel();
    tx.send(Arahan::Baki(balas)).unwrap();
    println!("{}", jawapan.recv().unwrap());

    drop(tx);
    pemilik.join().unwrap();
}
```

```text
8
```

---

# BAB 8: Condvar & Barrier 🚧

## Condvar: Tidur Sehingga Syarat Benar

Giliran keutamaan tidak boleh menggunakan channel, kerana channel memberi yang **pertama**, bukan yang **terpenting**. Kita memerlukan `Mutex<BinaryHeap>`. Tetapi apa yang pekerja buat apabila ia kosong? Gelung `lock` tanpa henti membakar satu CPU. `Condvar` membolehkannya tidur:

```rust
use std::collections::BinaryHeap;
use std::sync::{Condvar, Mutex};
use std::thread;

#[derive(Default)]
struct Giliran {
    dalam: Mutex<Dalam>,
    berubah: Condvar,
}

#[derive(Default)]
struct Dalam {
    kerja: BinaryHeap<(u8, &'static str)>,
    tutup: bool,
}

impl Giliran {
    fn ambil(&self) -> Option<&'static str> {
        let dalam = self.dalam.lock().unwrap();
        // Lepaskan kunci, tidur, bangun, kunci semula, semak semula.
        let mut dalam =
            self.berubah.wait_while(dalam, |d| d.kerja.is_empty() && !d.tutup).unwrap();
        dalam.kerja.pop().map(|(_, nama)| nama)
    }
}

fn main() {
    let giliran = Giliran::default();
    thread::scope(|s| {
        let pekerja = s.spawn(|| {
            let mut siap = Vec::new();
            while let Some(nama) = giliran.ambil() {
                siap.push(nama);
            }
            siap
        });

        let mut dalam = giliran.dalam.lock().unwrap();
        dalam.kerja.extend([(1, "arkib"), (9, "bayar gaji"), (5, "laporan")]);
        dalam.tutup = true;
        drop(dalam);
        giliran.berubah.notify_all();

        println!("{:?}", pekerja.join().unwrap());
    });
}
```

```text
["bayar gaji", "laporan", "arkib"]
```

Dua peraturan:

1. **Simpan syaratnya dalam `Mutex`.** `notify` tidak diingati. Jika tiada sesiapa sedang tidur, ia hilang. Syarat dalam `Mutex` kekal.
2. **Guna `wait_while`, bukan `wait` sekali.** Thread boleh terbangun tanpa sebab, atau kerjanya sudah diambil orang lain.

(`while let Some(nama) = giliran.ambil()` di sini selamat. Guard itu tamat di dalam `ambil`, dan yang keluar hanyalah `Option`.)

## Barrier: Tunggu Semua Sampai

```rust
use std::sync::Barrier;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
use std::thread;

fn main() {
    let jumlah = AtomicU32::new(0);
    let garisan = Barrier::new(3);

    let nampak: Vec<u32> = thread::scope(|s| {
        let h: Vec<_> = [10, 20, 30]
            .map(|n| {
                let (jumlah, garisan) = (&jumlah, &garisan);
                s.spawn(move || {
                    jumlah.fetch_add(n, Relaxed); // fasa 1
                    garisan.wait(); // tiada sesiapa lalu sebelum ketiga-tiganya sampai
                    jumlah.load(Relaxed) // fasa 2: semua nampak jumlah penuh
                })
            })
            .into();
        h.into_iter().map(|h| h.join().unwrap()).collect()
    });
    println!("{nampak:?}");
}
```

```text
[60, 60, 60]
```

Jika satu daripada tiga thread itu panic sebelum `wait`, dua yang lain menunggu selama-lamanya. Selalunya dua `thread::scope` berturut-turut lebih mudah, dan melakukan kerja yang sama.

Untuk satu nombor atau bendera, `AtomicU32` tidak memerlukan kunci: [Atomic & Cache](atomic_cache.md).

---

# BAB 9: Thread Pool & Rayon 🏊

Mencipta satu thread mengambil kira-kira 0.14 ms pada PC kami. Untuk kerja yang banyak dan kecil, gunakan semula thread yang sama: itu *thread pool*. Gelung dalam [Bab 7](#channel-untuk-work-distribution) sudah menjadi satu. Yang masih kurang:

| Pool sendiri mesti | Jika tidak |
|---|---|
| melepaskan kunci sebelum bekerja | semua pekerja selaju seorang |
| menangkap panic bagi setiap kerja | pekerja hilang satu demi satu |
| melaporkan kerja yang gagal | hasil kurang, dan tiada sesiapa tahu |
| ditutup dengan `drop(tx)` dan `join` | kerja terakhir terputus |

Untuk **membahagi pengiraan**, jangan tulis sendiri. Rayon sudah membuatnya:

```toml
[dependencies]
rayon = "1"
```

```rust
use rayon::prelude::*;

fn prima(n: u64) -> bool {
    n > 1 && (2..).take_while(|i| i * i <= n).all(|i| !n.is_multiple_of(i))
}

fn main() {
    let bilangan = (0..200_000u64).into_par_iter().filter(|&n| prima(n)).count();
    println!("{bilangan}");

    let harga = [100, 250, 400];
    let dengan_cukai: Vec<u32> = harga.par_iter().map(|h| h * 106 / 100).collect();
    println!("{dengan_cukai:?}"); // turutan dikekalkan
}
```

```text
17984
[106, 265, 424]
```

`iter()` menjadi `par_iter()`. Rayon menggunakan satu pool untuk seluruh program, dan apabila satu thread habis kerjanya, ia **mencuri** sebahagian daripada yang lain. Panic di dalam sampai kepada pemanggil.

- Jangan letak kerja yang **menunggu** (rangkaian, `sleep`, `lock` yang lama) di dalamnya. Ia menyekat pool yang dikongsi oleh semua orang.
- `reduce` boleh menggabungkan mengikut kumpulan yang berbeza setiap kali. Untuk `f64`, digit terakhir jumlah boleh berubah antara larian.

---

# BAB 10: Berapa Thread? 📏

Mengira nombor prima di bawah 2 juta, `--release`, 28 CPU logik. Julat dibahagi sama besar antara thread:

| Thread | Masa | Kali lebih laju |
|---|---|---|
| 1 | 532 ms | 1 |
| 2 | 329 ms | 1.6 |
| 4 | 177 ms | 3.0 |
| 8 | 93 ms | 5.7 |
| 28 | 51 ms | 10.5 |
| 56 | 48 ms | 11 |
| Rayon | 40 ms | 13 |

Dua thread tidak memberi dua kali. Julat yang **sama besar** bukan kerja yang **sama banyak**: nombor besar lebih lama disemak. Dengan 4 thread, bahagian pertama siap dalam 77 ms dan yang terakhir dalam 175 ms. Tiga thread menunggu yang keempat. Rayon mengelaknya dengan mencuri kerja.

Rayon pun tidak sampai 28 kali. PC ini mempunyai 20 teras sebenar untuk 28 CPU logik. Dua CPU logik yang berkongsi satu teras tidak memberi kerja dua kali ganda.

Dan untuk kerja yang kecil, menjumlahkan 1000 nombor:

| Cara | Masa |
|---|---|
| `iter().sum()` | 0.3 µs |
| `par_iter().sum()` | 138 µs |
| 4 thread dengan `scope` | 434 µs |

Beratus kali **lebih perlahan**. Kerja itu mesti lebih besar daripada kos mengagihkannya.

| Kerja anda | Guna |
|---|---|
| pengiraan ke atas koleksi yang besar | Rayon |
| beberapa kerja berat yang berbeza | `thread::scope` |
| satu kerja latar sepanjang hayat program | `thread::spawn` + channel |
| beribu-ribu sambungan yang kebanyakannya menunggu | [Async](async.md) |
| kerja CPU yang berat dalam pelayan async | `spawn_blocking`, atau Rayon |
| selesai dalam 1 ms | satu thread |

`thread::available_parallelism()` memberi bilangan CPU yang boleh digunakan. Ia titik mula, bukan jawapan. Ukur dengan `--release`: [Benchmarking](benchmarking.md).

> **Dari PHP.** Dalam PHP-FPM, setiap permintaan mempunyai memorinya sendiri dan bermula kosong. Dalam pelayan Rust, semua permintaan berkongsi **satu** proses. Cache dalam memori menjadi mudah, tetapi kunci yang dipegang oleh satu permintaan ditunggu oleh yang lain.

---

# 🔬 Di Bawah Tabir

- **Thread** ialah thread sistem operasi, dengan stacknya sendiri. Sistem operasi memilih siapa berjalan dan bila. Std tiada cara untuk mematikan thread dari luar; ia mesti tamat sendiri.
- **`Mutex` yang bebas** dikunci dengan satu operasi atomic, tanpa memanggil sistem operasi. Yang mahal ialah **persaingan**: thread yang kalah mungkin ditidurkan dan dibangunkan semula.
- **`thread::scope`** menunggu semua thread sebelum ia kembali, walaupun badannya panic. Janji itulah yang menjadikan pinjaman selamat.
- **`Send` dan `Sync`** tiada kod langsung. Ia hanya tanda yang dibaca oleh compiler.

---

# 🧪 Dari Salah ke Betul: 5 Ralat

Lima ralat ini muncul sebaik sahaja data mula dikongsi. Setiap satu menghalang pepijat yang hanya akan kelihatan sekali-sekala semasa program berjalan. (E0373, `may outlive borrowed value`, ada dalam [Clone vs Alternatif](clone_vs_alternatives.md#ralat-2-e0373--thread-meminjam-data-tempatan).)

## Ralat 1: `Rc` ke Thread Lain

```rust,compile_fail,E0277
use std::rc::Rc;
use std::thread;

fn main() {
    let kadar = Rc::new(vec![6, 8]);
    let k = Rc::clone(&kadar);
    thread::spawn(move || println!("{k:?}")).join().unwrap();
}
```

```text
error[E0277]: `Rc<Vec<i32>>` cannot be sent between threads safely
   --> src/main.rs:7:19
    = help: within `{closure@src/main.rs:7:19: 7:26}`, the trait `Send` is not implemented for `Rc<Vec<i32>>`
note: required because `k` is used within this closure
   --> src/main.rs:7:38
    |
  7 |     thread::spawn(move || println!("{k:?}")).join().unwrap();
    |                                      ^
```

**Kenapa:** `Rc` mengira pemilik dengan nombor biasa. Dua thread boleh merosakkan kiraan itu. **Betulkan:** `Arc`.

## Ralat 2: `RefCell` di Dalam `Arc`

```rust,compile_fail,E0277
use std::cell::RefCell;
use std::sync::Arc;
use std::thread;

fn main() {
    let log = Arc::new(RefCell::new(vec!["mula"]));
    let l = Arc::clone(&log);
    thread::spawn(move || l.borrow_mut().push("tamat")).join().unwrap();
}
```

```text
error[E0277]: `RefCell<Vec<&str>>` cannot be shared between threads safely
   --> src/main.rs:8:19
    = help: the trait `Sync` is not implemented for `RefCell<Vec<&str>>`
    = note: if you want to do aliasing and mutation between multiple threads, use `std::sync::RwLock` instead
    = note: required for `Arc<RefCell<Vec<&str>>>` to implement `Send`
```

**Kenapa:** `Arc` selamat untuk berkongsi **pemilikan**. Ia tidak menjadikan isinya selamat. **Betulkan:** `Arc<Mutex<Vec<_>>>`. Cadangan compiler ialah `RwLock`; untuk log yang hanya ditulis, `Mutex` sudah cukup.

## Ralat 3: Mengubah Isi `Arc`

```rust,compile_fail,E0596
use std::sync::Arc;

fn main() {
    let stok = Arc::new(vec![5]);
    stok.push(6);
}
```

```text
error[E0596]: cannot borrow data in an `Arc` as mutable
 --> src/main.rs:5:5
  |
5 |     stok.push(6);
  |     ^^^^ cannot borrow as mutable
  |
  = help: trait `DerefMut` is required to modify through a dereference, but it is not implemented for `Arc<Vec<i32>>`
```

**Betulkan:** `Arc::new(Mutex::new(vec![5]))`, kemudian `stok.lock().unwrap().push(6)`. Jika belum ada klon lain, siapkan `Vec` itu dahulu, baru masukkan ke dalam `Arc`.

## Ralat 4: `&self` ke Dalam `spawn`

```rust,compile_fail,E0521
use std::thread;

struct Pelayan {
    nama: String,
}

impl Pelayan {
    fn mula(&self) {
        thread::spawn(move || println!("{}", self.nama));
    }
}

fn main() {
    Pelayan { nama: "api".into() }.mula();
}
```

```text
error[E0521]: borrowed data escapes outside of method
   --> src/main.rs:9:9
    |
  8 |     fn mula(&self) {
    |             -----
    |             |
    |             `self` is only valid in the method body
    |             let's call the lifetime of this reference `'1`
  9 |         thread::spawn(move || println!("{}", self.nama));
    |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    |         |
    |         `self` escapes the method body here
    |         argument requires that `'1` must outlive `'static`
```

**Kenapa:** `move` memindahkan `self`, tetapi `self` ialah **rujukan**. Memindahkan rujukan tidak memberi anda pemiliknya. **Betulkan:** ambil hanya yang perlu, `let nama = self.nama.clone();`, atau `fn mula(self: Arc<Self>)`, atau `thread::scope`.

## Ralat 5: Dua Penulis Dalam Satu `scope`

```rust,compile_fail,E0499
use std::thread;

fn main() {
    let mut stok = vec![5];
    thread::scope(|s| {
        s.spawn(|| stok.push(6));
        s.spawn(|| stok.push(7));
    });
    println!("{stok:?}");
}
```

```text
error[E0499]: cannot borrow `stok` as mutable more than once at a time
   --> src/main.rs:7:17
  6 |         s.spawn(|| stok.push(6));
    |         ------------------------
    |         |       |  |
    |         |       |  first borrow occurs due to use of `stok` in closure
    |         |       first mutable borrow occurs here
    |         argument requires that `stok` is borrowed for `'1`
  7 |         s.spawn(|| stok.push(7));
    |                 ^^ ---- second borrow occurs due to use of `stok` in closure
    |                 |
    |                 second mutable borrow occurs here
```

**Kenapa:** inilah data race, ditangkap sebelum program wujud. **Betulkan:** `Mutex`, atau `chunks_mut` jika setiap thread mempunyai bahagiannya sendiri, atau pulangkan hasil melalui `join`.

---

# ❓ Apa Jadi Kalau…?

| Kalau… | Jawapan |
|---|---|
| …saya terlupa `drop(tx)`? | `for x in rx` menunggu selama-lamanya. |
| …semua pekerja mati, dan saya memanggil `send` pada `sync_channel`? | Jika `rx` masih hidup di tempat lain, `send` menunggu selama-lamanya apabila penuh. |
| …saya `join` thread yang memerlukan kunci yang saya pegang? | Deadlock. Lepaskan guard sebelum `join`. |
| …saya mahu menghentikan thread dari luar? | Tidak boleh. Beri ia bendera `AtomicBool` atau tutup channelnya, dan biar ia menyemak. |
| …thread itu tersekat dalam panggilan rangkaian? | Tetapkan *timeout* pada panggilan itu. Bendera tidak akan dibaca. |
| …saya guna `std::thread::sleep` dalam `async fn`? | Ia menyekat seluruh thread Tokio: [Async](async.md). |
| …saya memegang `MutexGuard` merentasi `.await`? | `tokio::spawn` menolaknya, kerana guard bukan `Send`. |
| …`println!` daripada banyak thread bercampur? | Setiap `println!` utuh, tetapi turutannya tidak dijanjikan. |

---

# 🏗️ Makmal: Dokumen yang Hilang

Sistem ini mengira perkataan dalam lapan dokumen, dengan empat pekerja. Laporannya nampak biasa, dan program tamat dengan kod 0. Kerani pula berkata angkanya terlalu kecil.

`analisis` datang daripada library orang lain. Anda tidak boleh mengubahnya, dan ia kadangkala panic.

## Kod Permulaan

`cargo new dokumen`, kemudian ganti `src/main.rs`:

```rust
//! Kira perkataan dalam lapan dokumen, dengan empat pekerja.

use std::sync::{Arc, Mutex, mpsc};
use std::thread;
use std::time::{Duration, Instant};

struct Dokumen {
    id: u32,
    tajuk: &'static str,
    isi: &'static str,
}

/// Bilangan perkataan. Datang daripada library orang lain: jangan ubah.
fn analisis(dok: &Dokumen) -> usize {
    thread::sleep(Duration::from_millis(100)); // berpura-pura berat
    let _ringkas = &dok.tajuk[..10]; // panic jika bait 10 berada di tengah aksara
    dok.isi.split_whitespace().count()
}

fn dokumen() -> Vec<Dokumen> {
    let dok = |id, tajuk, isi| Dokumen { id, tajuk, isi };
    vec![
        dok(1, "Laporan Tahunan", "hasil padi naik tahun ini"),
        dok(2, "Panduan Benih", "pilih benih yang baik"),
        dok(3, "Resit Kafé", "teh dua kopi satu"),
        dok(4, "Minit Mesyuarat", "mesyuarat bermula jam sembilan pagi"),
        dok(5, "Senarai Baja", "baja sampai hari isnin"),
        dok(6, "Jadual Air", "air dibuka setiap pagi"),
        dok(7, "Rekod Hujan", "hujan lebat tiga hari"),
        dok(8, "Pelan Ladang", "ladang utara ditanam dahulu"),
    ]
}

fn proses(dokumen: Vec<Dokumen>, pekerja: usize) -> Vec<(u32, usize)> {
    let (tx, rx) = mpsc::channel::<Dokumen>();
    let rx = Arc::new(Mutex::new(rx));
    let hasil = Arc::new(Mutex::new(Vec::new()));

    let mut kumpulan = Vec::new();
    for _ in 0..pekerja {
        let (rx, hasil) = (Arc::clone(&rx), Arc::clone(&hasil));
        kumpulan.push(thread::spawn(move || {
            while let Ok(dok) = rx.lock().unwrap().recv() {
                let kata = analisis(&dok);
                hasil.lock().unwrap().push((dok.id, kata));
            }
        }));
    }

    for dok in dokumen {
        let _ = tx.send(dok);
    }
    drop(tx);
    for p in kumpulan {
        let _ = p.join();
    }

    let mut hasil = std::mem::take(&mut *hasil.lock().unwrap());
    hasil.sort();
    hasil
}

fn main() {
    let mula = Instant::now();
    let hasil = proses(dokumen(), 4);
    let kata: usize = hasil.iter().map(|(_, kata)| kata).sum();
    println!("{} dokumen, {kata} perkataan", hasil.len());
    println!("kira-kira {} ms", mula.elapsed().as_millis() / 100 * 100);
}
```

```text
2 dokumen, 9 perkataan
kira-kira 300 ms
```

Lapan dokumen masuk. Dua dilaporkan. Dalam stderr ada empat mesej panic: satu daripada `analisis`, dan tiga `PoisonError`. Sebelum meneruskan, teka: kenapa **tiga pekerja yang sihat** turut mati?

## Langkah 1: Lepaskan Kunci

Ubah gelung pekerja supaya kunci dilepaskan **sebelum** `analisis`. Tujuh dokumen kini siap:

```text
7 dokumen, 30 perkataan
kira-kira 300 ms
```

## Langkah 2: Kira yang Mati

`let _ = p.join();` membuang berita kematian. Kira berapa `join()` yang memberi `Err`, dan cetak `pekerja mati: N`:

```text
pekerja mati: 1
7 dokumen, 30 perkataan
kira-kira 300 ms
```

Seorang pekerja mati bersama dokumen 3. Tiga yang tinggal menyiapkan bakinya, jadi masanya masih 300 ms.

## Langkah 3: Pekerja yang Tidak Mati

Tulis `fn analisis_selamat(dok: &Dokumen) -> Result<usize, String>` dengan `std::panic::catch_unwind`. Kini `proses` memulangkan `Vec<(u32, Result<usize, String>)>`, satu entri bagi **setiap** dokumen. Ganti `main` dengan:

```rust,ignore
fn main() {
    let mula = Instant::now();
    let hasil = proses(dokumen(), 4);

    let mut kata = 0;
    for (id, h) in &hasil {
        match h {
            Ok(n) => kata += n,
            Err(sebab) => println!("dokumen {id} gagal: {sebab}"),
        }
    }
    println!("{} dokumen, {kata} perkataan", hasil.len());
    println!("kira-kira {} ms", mula.elapsed().as_millis() / 100 * 100);
}
```

```text
pekerja mati: 0
dokumen 3 gagal: end byte index 10 is not a char boundary; it is inside 'é' (bytes 9..11 of string)
8 dokumen, 30 perkataan
kira-kira 200 ms
```

## Langkah 4: Buang yang Tidak Perlu

Semua dokumen sudah diketahui sejak awal, dan semua pekerja tamat sebelum `proses` tamat. Jadi:

- `thread::scope`, dan `proses(dokumen: &[Dokumen], …)`: tiada `Arc`, tiada pemindahan.
- `Mutex::new(dokumen.iter())` menggantikan channel.
- Setiap pekerja mengumpul `Vec` sendiri dan memulangkannya melalui `join`: tiada `Mutex` untuk hasil.

Dalam `main`, tukar kepada `proses(&dokumen(), 4)`. **Output yang dijangka:**

```text
dokumen 3 gagal: end byte index 10 is not a char boundary; it is inside 'é' (bytes 9..11 of string)
8 dokumen, 30 perkataan
kira-kira 200 ms
```

<details>
<summary>💡 Petunjuk 1 — tiga yang sihat</summary>

Siapa memegang kunci `rx` semasa `analisis` panic? Apa jadi kepada `Mutex` yang pemegangnya panic?
</details>

<details>
<summary>💡 Petunjuk 2 — gelung</summary>

`loop { let Ok(dok) = … else { break }; … }`. Guard sementara dalam `let … else` tamat di `;`.
</details>

<details>
<summary>💡 Petunjuk 3 — mesej panic</summary>

`catch_unwind(|| analisis(dok))` memberi `Err(e)`, dan `e` ialah `Box<dyn Any + Send>`. Mesejnya sama ada `String` atau `&'static str`. Cuba `downcast_ref` untuk kedua-duanya.
</details>

<details>
<summary>💡 Petunjuk 4 — giliran</summary>

`giliran.lock().unwrap().next()` memberi `Option<&Dokumen>`. `None` bermaksud tiada lagi kerja.
</details>

<details>
<summary>✅ Penyelesaian</summary>

**Langkah 1**, di dalam `spawn`:

```rust,ignore
            loop {
                let Ok(dok) = rx.lock().unwrap().recv() else { break };
                let kata = analisis(&dok);
                hasil.lock().unwrap().push((dok.id, kata));
            }
```

**Langkah 2**, menggantikan gelung `join`:

```rust,ignore
    let mati = kumpulan.into_iter().map(|p| p.join()).filter(Result::is_err).count();
    println!("pekerja mati: {mati}");
```

**Langkah 3**, dengan `use std::panic::catch_unwind;`. Dalam `proses`, panggil `analisis_selamat`, dan susun dengan `sort_by_key(|(id, _)| *id)`:

```rust,ignore
fn analisis_selamat(dok: &Dokumen) -> Result<usize, String> {
    catch_unwind(|| analisis(dok)).map_err(|e| {
        let teks = e.downcast_ref::<String>().map(String::as_str);
        teks.or(e.downcast_ref::<&str>().copied()).unwrap_or("panic").to_string()
    })
}
```

**Langkah 4**, dengan `use std::sync::Mutex;` sahaja:

```rust,ignore
fn proses(dokumen: &[Dokumen], pekerja: usize) -> Vec<(u32, Result<usize, String>)> {
    let giliran = Mutex::new(dokumen.iter());

    let mut hasil: Vec<_> = thread::scope(|s| {
        let kumpulan: Vec<_> = (0..pekerja)
            .map(|_| {
                s.spawn(|| {
                    let mut hasil = Vec::new(); // milik pekerja ini sahaja
                    loop {
                        let Some(dok) = giliran.lock().unwrap().next() else { break };
                        hasil.push((dok.id, analisis_selamat(dok)));
                    }
                    hasil
                })
            })
            .collect();
        kumpulan.into_iter().flat_map(|p| p.join().expect("pekerja mati")).collect()
    });
    hasil.sort_by_key(|(id, _)| *id);
    hasil
}
```

**Kenapa begini:**

- **Satu guard, dua penyakit.** `while let` memegang kunci semasa `analisis`. Itu menjadikannya perlahan, **dan** menjadikan panic itu meracuni `rx`. Setiap pekerja lain kemudian panic pada `.lock().unwrap()`.
- **Kenapa ia senyap.** `proses` masih memegang `Arc` asal bagi `rx`, jadi `tx.send` tetap `Ok` walaupun semua pekerja sudah mati. `let _ =` pada `send` dan `join` membuang bukti yang tinggal.
- **`Result` bagi setiap dokumen** ialah pembaikan sebenar. Bilangan hasil kini sama dengan bilangan dokumen, selagi ada sekurang-kurangnya seorang pekerja (Cabaran 1).
- **`.expect("pekerja mati")`** menggantikan `let _ =`. Jika satu pekerja masih mati atas sebab lain, kita mahu tahu.
- **`catch_unwind` bukan `try/catch`.** Ia untuk sempadan seperti ini: kod orang lain, dan pekerja yang mesti terus hidup. Mesej panic masih ditulis ke stderr. Untuk kod anda sendiri, pulangkan `Result`.
</details>

## 🏆 Cabaran

1. Panggil `proses(&dokumen(), 0)`. Apa yang dicetak? Kenapa itu lebih buruk daripada panic, dan bagaimana anda menghalangnya?
2. Pada Langkah 1, tukar kepada 2 pekerja, dan tukar tajuk dokumen 5 kepada `Resit Kafé`. Berapa dokumen siap?
3. Tulis semula `proses` dengan Rayon. Adakah anda masih memerlukan `sort_by_key`?
4. Tambah `[profile.dev]` dengan `panic = "abort"` dalam `Cargo.toml`, dan jalankan penyelesaian anda. Apa yang berubah?
5. Satu dokumen menyebabkan `analisis` tidak pernah tamat. Apa yang `proses` boleh buat, dan apa yang ia tidak boleh buat?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

```text
0 dokumen, 0 perkataan
kira-kira 0 ms
```

Tiada pekerja, jadi tiada kerja, dan kod keluar ialah 0. Panic akan menghentikan program dan memberitahu anda. Laporan ini kelihatan seperti hari yang tiada dokumen, dan seseorang akan mempercayainya.

Jadikan sifar mustahil:

```rust,ignore
use std::num::NonZeroUsize;

fn proses(dokumen: &[Dokumen], pekerja: NonZeroUsize) -> Vec<(u32, Result<usize, String>)> {
```

Di dalamnya, `(0..pekerja.get())`. Dalam `main`:

```rust,ignore
    let pekerja = thread::available_parallelism().unwrap_or(NonZeroUsize::MIN);
    let hasil = proses(&dokumen(), pekerja);
```

`proses(&dokumen(), 0)` kini ralat compile. `available_parallelism` sudah memulangkan `NonZeroUsize`, jadi tiada penukaran diperlukan. Jika nombor itu datang daripada fail konfigurasi, `"0".parse::<NonZeroUsize>()` memberi `Err` semasa program bermula.

</details>

<details><summary>Jawapan 2</summary>

**Tiga**, daripada lapan:

```text
pekerja mati: 2
3 dokumen, 14 perkataan
kira-kira 300 ms
```

Kedua-dua pekerja menyiapkan dokumen 1 dan 2. Seorang mati pada dokumen 3 sementara seorang lagi menyiapkan dokumen 4, kemudian dia mati pada dokumen 5. Dokumen 6, 7 dan 8 masih dalam channel, dan tiada siapa yang tinggal untuk mengambilnya.

Melepaskan kunci lebih awal menghentikan *poisoning*, tetapi setiap dokumen yang rosak masih membunuh seorang pekerja. Bilangan pekerja menjadi bilangan dokumen rosak yang anda mampu. Dengan empat pekerja, bug yang sama hanya menunggu dokumen rosak yang keempat. Sebab itu Langkah 3 menjadikan panic satu `Err`, bukan satu kematian.

</details>

<details><summary>Jawapan 3</summary>

`cargo add rayon`:

```rust,ignore
use rayon::prelude::*;

fn proses(dokumen: &[Dokumen]) -> Vec<(u32, Result<usize, String>)> {
    dokumen.par_iter().map(|dok| (dok.id, analisis_selamat(dok))).collect()
}
```

`sort_by_key` tidak lagi diperlukan **di sini**. `collect` mengekalkan susunan **input**, walaupun item siap mengikut susunan lain. Dokumen kita sudah tersusun mengikut `id`. Jika input tidak tersusun dan anda mahukan susunan `id`, anda masih perlu menyusunnya.

- `analisis_selamat` masih diperlukan. Tanpanya, panic daripada satu dokumen sampai kepada pemanggil, dan tujuh hasil yang lain hilang.
- Parameter `pekerja` hilang. Rayon menggunakan satu pool bagi seluruh program, sebesar bilangan CPU, jadi masalah dalam cabaran 1 turut hilang.
- `analisis` di sini hanya tidur. Jika kerja sebenar anda juga menunggu (fail, rangkaian), ia menduduki thread pool yang dikongsi itu. Rayon untuk mengira, bukan untuk menunggu.

</details>

<details><summary>Jawapan 4</summary>

Program mati pada dokumen 3, sebelum mencetak apa-apa laporan. Mesej panic masih muncul, kemudian Cargo melaporkan (Windows):

```text
error: process didn't exit successfully: `…\dokumen.exe` (exit code: 0xc0000409, STATUS_STACK_BUFFER_OVERRUN)
```

Nama itu mengelirukan: tiada buffer yang melimpah. Begitulah Windows melaporkan `abort`. Di Linux, program yang sama berakhir dengan `Aborted (core dumped)` daripada shell, dan kod keluar 134.

Dengan `abort`, panic tidak membuka stack. `catch_unwind` tiada apa-apa untuk ditangkap, `join` tidak sempat memberi `Err`, dan tiada `Drop` yang berjalan. Seluruh proses mati, bukan satu thread sahaja.

`cargo test` pula **tetap lulus**, kerana ia mengabaikan tetapan ini. Ujian untuk `analisis_selamat` akan hijau sementara program sebenar mati. Jika program anda bergantung pada `catch_unwind` (Tokio dan Rayon juga menangkap panic dengan cara ini), jangan tetapkan `panic = "abort"`, dan tulis sebabnya dalam `Cargo.toml`.

</details>

<details><summary>Jawapan 5</summary>

`proses` boleh **berhenti menunggu**. Ia tidak boleh **menghentikan** thread itu.

Beri `Dokumen` `#[derive(Clone)]`, tambah `mpsc` pada `use std::sync`, dan panggil fungsi ini daripada pekerja sebagai `analisis_berhad(dok.clone(), Duration::from_millis(500))`:

```rust,ignore
fn analisis_berhad(dok: Dokumen, had: Duration) -> Result<usize, String> {
    let (tx, rx) = mpsc::channel();
    thread::spawn(move || {
        let _ = tx.send(analisis_selamat(&dok)); // penerima mungkin sudah berhenti menunggu
    });
    rx.recv_timeout(had).unwrap_or_else(|_| Err(format!("tidak siap dalam {} ms", had.as_millis())))
}
```

```text
dokumen 3 gagal: end byte index 10 is not a char boundary; it is inside 'é' (bytes 9..11 of string)
dokumen 5 gagal: tidak siap dalam 500 ms
8 dokumen, 26 perkataan
```

- `thread::spawn`, bukan `s.spawn`. `thread::scope` mesti menunggu semua thread di dalamnya, jadi ia sendiri akan tergantung. Sebab itu juga dokumen itu di-`clone`: thread yang ditinggalkan mungkin hidup lebih lama daripada senarai asal.
- Thread yang ditinggalkan **masih berjalan**, dan mungkin masih membakar satu CPU, sehingga program tamat. Sepuluh dokumen begini bermaksud sepuluh thread.
- Rust tidak menyediakan cara untuk membunuh thread. Thread itu mungkin sedang memegang kunci, dan tiada siapa akan melepaskannya.

Jika ia mesti benar-benar dihentikan, jalankan `analisis` dalam **proses** lain, dan panggil `Child::kill` apabila masanya tamat. Jika kod itu milik anda, lebih mudah: semak satu `AtomicBool` di dalam gelungnya, dan keluar sendiri.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Yang mana dihalang oleh compiler Rust?

- A) Deadlock  B) Data race dalam kod tanpa `unsafe`  C) Thread yang panic tanpa disedari  D) Kunci yang dipegang terlalu lama

<details><summary>Jawapan</summary>

**B.** Yang lain compile dengan senang hati.
</details>

**2. Ramal output.** Apa yang pasti, dan apa yang tidak?

```rust,ignore
let a = thread::spawn(|| println!("A"));
let b = thread::spawn(|| println!("B"));
a.join().unwrap();
b.join().unwrap();
println!("C");
```

<details><summary>Jawapan</summary>

`C` sentiasa terakhir. `A` dan `B` boleh datang dalam mana-mana turutan. `a.join()` dahulu tidak bermaksud `A` berjalan dahulu; ia hanya bermaksud kita **menunggu** `a` dahulu.
</details>

**3. Cari bug.** `for p in pekerja { let _ = p.join(); } println!("semua berjaya");`

<details><summary>Jawapan</summary>

Ia mencetak "semua berjaya" walaupun setiap pekerja panic. Guna `.unwrap()`, atau kira `Err`.
</details>

**4. Betulkan.** Fungsi ini kadangkala menggantung pelayan: `let a = self.stok.lock().unwrap(); let b = self.harga.lock().unwrap();`. Di tempat lain, `harga` dikunci dahulu.

<details><summary>Jawapan</summary>

Turutan kunci bertentangan: deadlock. Pilih satu turutan untuk seluruh program dan tulis dalam ulasan, atau letak `stok` dan `harga` dalam **satu** `Mutex` jika ia sentiasa berubah bersama.
</details>

**5. Terangkan.** Kenapa `Condvar` memerlukan `wait_while`, bukan satu `wait`?

<details><summary>Jawapan</summary>

Thread boleh terbangun tanpa `notify`, atau thread lain sudah mengambil kerja itu. Selain itu, `notify` yang datang **sebelum** `wait` tidak diingati. `wait_while` menyemak syarat sebelum tidur dan setiap kali bangun.
</details>

**6. Senario.** Rakan anda menukar `iter()` kepada `par_iter()` pada senarai 50 item dalam setiap permintaan web, "supaya laju". Apa respons anda?

<details><summary>Jawapan</summary>

Mungkin lebih perlahan: kos mengagihkan boleh melebihi kerja itu. Pelayan pula sudah menggunakan CPU lain untuk permintaan lain. Ukur dahulu. Jika setiap item menunggu pangkalan data, Rayon ialah alat yang salah: gunakan async, atau satu query yang lebih baik.
</details>

---

# 📌 Intipati

- Compiler menghalang data race. Ia tidak menghalang menunggu, tergantung, atau mati senyap.
- Thread yang panic hanya diketahui oleh orang yang memanggil `join` dan membaca `Err`.
- Mulakan dengan `thread::scope`. `Arc` hanya apabila thread hidup lebih lama daripada fungsi.
- Lepaskan kunci sebelum bekerja. Mengira sendiri dan menggabungkan di hujung mengalahkan mengunci setiap kali.
- *Poisoning* bermaksud "data mungkin separuh siap". Pilih tindakan mengikut data, bukan tabiat.
- Dua kunci: satu turutan, untuk semua orang.
- Lebih banyak thread tidak semestinya lebih laju. Ukur.

# 🔗 Sambung Pengetahuan

| Bab | Bila |
|---|---|
| [Data Race](data_race_detection.md) | **Seterusnya:** race yang compiler tidak nampak, dan alat untuk mencarinya |
| [Atomic & Cache](atomic_cache.md) | Berkongsi satu nombor tanpa kunci |
| [Async](async.md) | Beribu-ribu tugas yang menunggu |
| [Queue](queue_operations.md) | Giliran berhad, dan apa dibuat apabila penuh |
| [Unwrap lawan `?`](unwrap_vs_question_mark.md) | Bila panic itu betul |

---

# 📋 Rujukan Pantas: Thread

| Mahu | Tulis |
|---|---|
| jalankan, tunggu, ambil hasil | `thread::spawn(move \|\| …).join()` |
| pinjam data tempatan | `thread::scope(\|s\| { s.spawn(\|\| …); })` |
| bahagi `Vec` untuk ditulis | `v.chunks_mut(n)` |
| nama thread | `thread::Builder::new().name(…).spawn(…)` |
| kongsi untuk dibaca | `Arc<T>` |
| kongsi untuk diubah | `Arc<Mutex<T>>`, atau `&Mutex<T>` dalam `scope` |
| cuba kunci tanpa menunggu | `m.try_lock()` |
| terima kunci beracun | `.lock().unwrap_or_else(PoisonError::into_inner)` |
| hantar kerja, dengan had | `mpsc::sync_channel(n)` |
| beberapa pekerja, satu giliran | `let Ok(x) = rx.lock().unwrap().recv() else { break };` |
| tidur sehingga syarat benar | `cv.wait_while(guard, \|d\| belum(d))` |
| tunggu N thread sampai | `Barrier::new(n)` |
| tangkap panic satu kerja | `std::panic::catch_unwind(\|\| …)` |
| pengiraan selari | `v.par_iter()` (Rayon) |
| bilangan CPU | `thread::available_parallelism()` |

---

*Empat pekerja kini benar-benar empat. Dan apabila seorang jatuh, ada orang yang tahu.* 🦀
