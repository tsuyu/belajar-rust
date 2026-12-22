# ⏱️ Benchmarking & Profiling — Ukur Dahulu, Baru Ubah

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 2 · Pertengahan** · ⏱️ ±2.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Cargo & Projek](cargo.md), [Unit Testing](unit_testing.md)
>
> 🎯 **Anda akan boleh:**
> - ukur prestasi dengan betul: build release, `black_box`, ulangan dan statistik
> - tulis dan baca benchmark `criterion` dan `divan`
> - asingkan persediaan dan drop daripada operasi yang diukur
> - pilih struktur data berdasarkan ukuran, bukan Big-O sahaja
> - cari hot path dengan profiler
>
> ➡️ **Seterusnya:** [Advanced Traits](advanced_traits.md) · 🔗 **Berkaitan:** [Clone dalam Hot Path (Ukur & Refactor)](clone_bottleneck_refactor.md), [Cargo & Projek](cargo.md), [Chaining & Idiomatic](chaining_idiomatic.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: mengukur prestasi kod Rust dengan betul (build release,
> `black_box`, statistik), benchmark mikro dengan `criterion` dan `divan`, mengukur seluruh
> program, dan mencari di mana masa dihabiskan dengan profiler. Mengira **alokasi** (bukan
> masa) ada dalam [Clone dalam Hot Path](clone_bottleneck_refactor.md); profil Cargo dalam
> [Cargo](cargo.md#bahagian-6-cargo-profiles-).
>
> Semua angka masa dalam bab ini daripada **mesin penulis: Intel Core i7-14700, 32 GB RAM,
> Windows 11, rustc 1.100.1**. Angka anda akan berbeza; yang patut sama ialah **bentuknya**
> (mana yang lebih laju, dan bagaimana ia berubah bila data membesar).

---

## 🎬 Senario: Tiga Pendapat, Tiada Ukuran

Dalam semakan kod, tiga rakan sekerja memberi nasihat:

```text
Ali    "Tukar Vec kepada HashSet untuk senarai 20 peranan admin. HashSet O(1), mesti lebih laju."
Siti   "Jangan guna iterator. Saya ukur: loop for jauh lebih laju." (Dia ukur dengan `cargo run`.)
Amin   "Fungsi baru saya mengira 1 bilion nombor dalam 100 nanosaat. Rust memang laju!"
```

Ketiga-tiganya salah, dan bab ini menunjukkan sebabnya dengan ukuran sebenar:

- Untuk 8 hingga 64 elemen, `Vec::contains` **lebih laju** daripada `HashSet` (Bab 2).
- Ukuran dalam build debug tidak bermakna untuk production (Bab 1).
- 100 nanosaat untuk 1 bilion operasi bermakna compiler tidak melakukan kerja itu langsung (Bab 1).

## 🤔 Fikir Dulu

1. Kalau satu fungsi mengambil 5 ns, bolehkah `Instant::now()` sebelum dan selepas satu
   panggilan mengukurnya dengan tepat?
2. Kenapa `cargo run` dan `cargo run --release` boleh memberi masa yang berbeza 10 kali ganda?
3. Apa yang compiler boleh buat dengan gelung yang hasilnya boleh dikira dengan formula?
4. Kalau benchmark anda perlu menyalin data sebelum setiap ulangan, adakah salinan itu
   sebahagian daripada masa yang diukur?

---

## 🗺️ Visual: Alat Mana untuk Soalan Mana

```text
SOALAN                                         ALAT
───────────────────────────────────────────    ───────────────────────────────────────────────
"Fungsi A atau B lebih laju?" (ns – ms)        criterion / divan   (benchmark mikro, statistik)
"Program saya ambil berapa lama?" (ms – min)   hyperfine           (jalankan seluruh program)
"DI MANA masa dihabiskan?"                     profiler: samply, cargo-flamegraph, perf
"Berapa banyak alokasi?"                       pengira alokasi (Clone dalam Hot Path)
"Lebih kurang berapa lama?" (kasar)            Instant::now()  — hanya untuk kerja yang panjang

APA YANG DIUKUR DALAM SATU ULANGAN BENCHMARK
  ┌─────────────┬──────────────────────┬─────────────┐
  │ persediaan  │ RUTIN (yang anda     │ drop hasil  │
  │ (cth clone) │ mahu ukur)           │ / input     │
  └─────────────┴──────────────────────┴─────────────┘
   iter:              ✔ semua yang ditulis dalam closure diukur
   iter_batched:      persediaan TIDAK diukur;  drop input DIUKUR
   iter_batched_ref:  persediaan TIDAK diukur;  drop input TIDAK diukur
```

## ⚖️ Analogi: Menimbang Sebutir Beras

Anda mahu tahu berat sebutir beras, tetapi penimbang dapur hanya tepat hingga 1 gram. Menimbang
sebutir sekali tidak berguna. Cara betul: timbang 10 000 butir, bahagi dengan 10 000, ulang
beberapa kali, dan pastikan anda tidak menimbang mangkuk sekali. Itulah yang criterion buat:

- **Ulang berjuta kali** kerana satu panggilan lebih pendek daripada ketepatan jam.
- **Ulang beberapa sampel** dan kira julat keyakinan, kerana setiap timbangan berbeza sedikit.
- **Asingkan mangkuk** (persediaan data) daripada beras (kod yang diukur).

Dan pastikan beras benar-benar ada di atas penimbang: kalau compiler membuang kerja yang anda
mahu ukur, anda sedang menimbang penimbang kosong.

---

## Peta Pembelajaran

```text
Bab 1  → Peraturan asas: release, black_box, ulang
Bab 2  → criterion: setup, membaca output, kumpulan dan input
Bab 3  → Persediaan dan drop: iter, iter_batched, iter_batched_ref
Bab 4  → divan: alternatif yang lebih ringkas
Bab 5  → Mengukur seluruh program: hyperfine
Bab 6  → Profiling: di mana masa dihabiskan
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 kesilapan benchmark
🏗️     → Makmal: Ukur Sebelum Pilih
```

---

# BAB 1: Peraturan Asas 📏

## Peraturan 1: Ukur Build Release

```rust
use std::time::Instant;

fn main() {
    let data: Vec<u64> = (0..10_000_000).collect();

    let mula = Instant::now();
    let jumlah: u64 = data.iter().filter(|&&n| n % 3 == 0).map(|&n| n * 2).sum();
    let masa = mula.elapsed();

    println!("jumlah = {jumlah}, masa = {masa:?}");
}
```

Output sebenar (dua larian setiap satu):

```text
cargo run            jumlah = 33333336666666, masa = 87.2832ms
                     jumlah = 33333336666666, masa = 98.0939ms
cargo run --release  jumlah = 33333336666666, masa = 8.2905ms
                     jumlah = 33333336666666, masa = 8.215ms
```

Kira-kira **10 kali ganda**. Build debug tidak melakukan *inlining*, jadi setiap `filter`,
`map` dan closure ialah panggilan fungsi sebenar. Ukuran debug tidak memberitahu apa-apa
tentang production. (`cargo bench` menggunakan profil `bench`, yang mewarisi `release`, jadi
peraturan ini dipenuhi secara automatik dengan criterion dan divan.)

### Siti: loop `for` atau iterator?

Kod yang sama dengan loop `for` manual:

```rust,noplayground
fn iterator(data: &[u64]) -> u64 {
    data.iter().filter(|&&n| n % 3 == 0).map(|&n| n * 2).sum()
}

fn gelung(data: &[u64]) -> u64 {
    let mut jumlah = 0u64;
    for &n in data {
        if n % 3 == 0 {
            jumlah += n * 2;
        }
    }
    jumlah
}
```

Hasil sebenar, setiap kaedah dijalankan dua kali:

```text
KAEDAH                                          iterator          loop for
debug, Instant, terbaik daripada 10 (10 juta)   96 / 105 ms       62 / 63 ms     ← loop lebih laju
release, Instant sekali dalam main (10 juta)    8.5 / 8.5 ms      18.1 / 16.7 ms
release, Instant, terbaik daripada 10 (10 juta) 8.2 / 8.1 ms      8.2 / 8.1 ms
release, criterion (1 juta)                     696 / 716 µs      978 / 976 µs
release, criterion (10 juta)                    8.78 / 8.61 ms    10.76 / 10.75 ms
```

Apa yang jadual ini katakan:

- **Siti betul tentang build debug:** di situ loop memang lebih laju. Tetapi build debug tidak
  di-deploy.
- **Dalam release, untuk kod ini, iterator lebih laju** (kira-kira 20–30% menurut criterion).
  Jangan jadikan itu peraturan umum; untuk kod lain hasilnya mungkin sama atau terbalik. Ukuran
  tidak menerangkan **kenapa**; untuk itu anda perlu membaca kod mesin yang dijana (contohnya
  dengan Compiler Explorer).
- **Tiga cara mengukur dengan `Instant` memberi tiga jawapan:** loop 2× lebih perlahan, sama,
  dan (criterion) 20–30% lebih perlahan. Ukuran tangan sangat dipengaruhi susunan, cache dan
  di mana kod diletakkan. Itulah sebabnya bab ini menggunakan criterion.

## Peraturan 2: Pastikan Kerja Benar-Benar Berlaku (`black_box`)

```rust
use std::hint::black_box;
use std::time::Instant;

fn main() {
    let n: u64 = 1_000_000_000;

    // A: compiler nampak keseluruhan gelung, dan boleh mengira jawapan tanpa melaluinya
    let mula = Instant::now();
    let mut jumlah = 0u64;
    for i in 0..n {
        jumlah = jumlah.wrapping_add(i);
    }
    println!("A tanpa black_box : {jumlah} dalam {:?}", mula.elapsed());

    // B: black_box menghalang compiler daripada "mengetahui" nilai i
    let mula = Instant::now();
    let mut jumlah = 0u64;
    for i in 0..n {
        jumlah = jumlah.wrapping_add(black_box(i));
    }
    println!("B dengan black_box: {jumlah} dalam {:?}", mula.elapsed());
}
```

Output sebenar dengan `cargo run --release` (dua larian):

```text
A tanpa black_box : 499999999500000000 dalam 100ns
B dengan black_box: 499999999500000000 dalam 546.4582ms
A tanpa black_box : 499999999500000000 dalam 100ns
B dengan black_box: 499999999500000000 dalam 540.1093ms
```

Jawapan kedua-duanya sama, tetapi A "siap" dalam 100 ns: optimizer menggantikan gelung itu
dengan formula. Itulah fungsi "1 bilion nombor dalam 100 nanosaat" dalam senario.

`std::hint::black_box(x)` memulangkan `x`, tetapi compiler diminta menganggap nilai itu boleh
digunakan dengan apa-apa cara, jadi ia tidak boleh membuat andaian tentangnya. Dokumentasi `std`
menyatakan ia hanya *best-effort*: cukup untuk benchmark, tetapi jangan bergantung padanya untuk
ketepatan program. Dalam criterion, bungkus **input** dengan `black_box`; nilai pulangan closure
`b.iter(...)` sudah dibungkus oleh criterion sendiri.

## Peraturan 3: Ulang, dan Lihat Julat

Satu ukuran tidak cukup. CPU menukar frekuensi, program lain berjalan, cache sejuk pada larian
pertama. Benchmark yang betul memanaskan kod dahulu, mengulang banyak kali, dan melaporkan julat,
bukan satu nombor. `Instant::now()` hanya sesuai untuk kerja yang panjang (milisaat ke atas),
dan sebagai anggaran kasar.

---

# BAB 2: criterion 📊

```toml
[dev-dependencies]
criterion = "0.8"

[[bench]]
name = "keahlian"      # fail benches/keahlian.rs
harness = false        # WAJIB: criterion menyediakan main sendiri (Ralat 1)
```

Kod yang diukur mesti boleh dicapai dari `benches/`, iaitu dalam **library crate** (`src/lib.rs`).
Fungsi dalam `src/main.rs` tidak boleh diimport (Ralat 2):

```rust,noplayground
// src/lib.rs
use std::collections::HashSet;

/// Carian linear: lalu setiap elemen.
pub fn ada_vec(senarai: &[u32], x: u32) -> bool {
    senarai.contains(&x)
}

/// Carian binari: senarai MESTI sudah tersusun.
pub fn ada_tersusun(senarai: &[u32], x: u32) -> bool {
    senarai.binary_search(&x).is_ok()
}

/// Carian hash.
pub fn ada_set(set: &HashSet<u32>, x: u32) -> bool {
    set.contains(&x)
}
```

Benchmark paling ringkas:

```rust,ignore
// benches/satu.rs
use std::hint::black_box;
use criterion::{Criterion, criterion_group, criterion_main};

fn bench(c: &mut Criterion) {
    let senarai: Vec<u32> = (0..1_000).map(|i| i * 7).collect();
    c.bench_function("vec_contains_1000", |b| {
        b.iter(|| benchproj::ada_vec(black_box(&senarai), black_box(6_993)))
    });
}

criterion_group!(benches, bench);
criterion_main!(benches);
```

Jalankan dengan `cargo bench`. Untuk menjalankan sebahagian sahaja, beri penapis: semua
benchmark yang namanya **mengandungi** teks itu akan dijalankan (`cargo bench -- hashset/1000`
juga menjalankan `hashset/100000`).

## Membaca Output criterion

Output sebenar, larian kedua bagi satu benchmark:

```text
Gnuplot not found, using plotters backend
Benchmarking keahlian/hashset/1000: Warming up for 1.0000 s
Benchmarking keahlian/hashset/1000: Collecting 100 samples in estimated 2.0000 s (169M iterations)
Benchmarking keahlian/hashset/1000: Analyzing
keahlian/hashset/1000   time:   [11.848 ns 11.921 ns 11.995 ns]
                        change: [−0.5346% +0.2277% +0.9877%] (p = 0.57 > 0.05)
                        No change in performance detected.
Found 6 outliers among 100 measurements (6.00%)
  4 (4.00%) high mild
  2 (2.00%) high severe
```

| Baris | Maksud |
|---|---|
| `Warming up` | Kod dijalankan dahulu supaya cache dan peramal cabang "panas" |
| `100 samples ... (169M iterations)` | 100 sampel, setiap satu mengandungi banyak ulangan; jumlahnya 169 juta panggilan |
| `time: [11.848 ns 11.921 ns 11.995 ns]` | Anggaran masa satu panggilan: **nilai tengah ialah anggaran terbaik**; dua lagi ialah batas bawah dan atas julat keyakinan 95% |
| `change: [... ]` dan `p = 0.57` | Berbanding larian sebelumnya (disimpan dalam `target/criterion/`). p > 0.05 bermakna tiada perubahan yang signifikan |
| `Change within noise threshold` | Perubahan signifikan secara statistik (p < 0.05), tetapi julat keyakinan perubahan tidak berada **sepenuhnya** di luar ±1% (ambang lalai), jadi dianggap hingar. Contoh sebenar: `change: [−1.66% −1.06% −0.45%]`: anggaran −1.06%, tetapi batas atas −0.45% masih dalam ±1% |
| `outliers` | Sampel yang luar biasa (gangguan OS, program lain). Sedikit adalah normal |
| `Gnuplot not found` | Hanya mengenai graf; ukuran tidak terjejas |

**Bandingkan dengan versi lama:** `cargo bench --bench keahlian -- --save-baseline sebelum`,
ubah kod, kemudian `cargo bench --bench keahlian -- --baseline sebelum`. Tanpa `--bench`, ujian
dalam `src/lib.rs` turut menerima pilihan itu dan berhenti dengan `Unrecognized option`.

## Kumpulan dan Input: Lihat Bentuknya

Satu saiz input jarang cukup. `benchmark_group` dan `BenchmarkId` mengukur beberapa
pelaksanaan pada beberapa saiz:

```rust,ignore
// benches/keahlian.rs
use std::collections::HashSet;
use std::hint::black_box;
use std::time::Duration;

use benchproj::{ada_set, ada_tersusun, ada_vec};
use criterion::{BenchmarkId, Criterion, criterion_group, criterion_main};

fn keahlian(c: &mut Criterion) {
    let mut kumpulan = c.benchmark_group("keahlian");
    kumpulan.warm_up_time(Duration::from_secs(1));
    kumpulan.measurement_time(Duration::from_secs(2));

    for n in [8u32, 64, 1_000, 100_000] {
        let senarai: Vec<u32> = (0..n).map(|i| i * 7).collect(); // tersusun
        let set: HashSet<u32> = senarai.iter().copied().collect();
        let cari = (n - 1) * 7; // elemen terakhir: kes terburuk untuk carian linear

        kumpulan.bench_with_input(BenchmarkId::new("vec_contains", n), &n, |b, _| {
            b.iter(|| ada_vec(black_box(&senarai), black_box(cari)))
        });
        kumpulan.bench_with_input(BenchmarkId::new("binary_search", n), &n, |b, _| {
            b.iter(|| ada_tersusun(black_box(&senarai), black_box(cari)))
        });
        kumpulan.bench_with_input(BenchmarkId::new("hashset", n), &n, |b, _| {
            b.iter(|| ada_set(black_box(&set), black_box(cari)))
        });
    }
    kumpulan.finish();
}

criterion_group!(benches, keahlian);
criterion_main!(benches);
```

Hasil sebenar (anggaran tengah; masa pemanasan dan pengukuran dipendekkan kepada 1 s dan 2 s
daripada lalai 3 s dan 5 s supaya cepat):

```text
n          vec_contains   binary_search   hashset
8              6.98 ns         4.38 ns    11.73 ns
64             6.79 ns         8.57 ns    11.73 ns
1 000         95.79 ns        16.40 ns    11.79 ns
100 000        9.41 µs        33.38 ns    12.04 ns
```

Apa yang jadual ini katakan:

- **`HashSet` tetap ~12 ns** tidak kira saiz: kos mengira hash (SipHash secara lalai) dibayar
  setiap kali.
- **`Vec::contains` untuk 8 dan 64 elemen ~7 ns, lebih laju daripada `HashSet`.** Data
  bersebelahan dalam memori dan perbandingan ringkas (yang boleh di-vectorize) mengalahkan
  pengiraan hash. Nasihat Ali dalam senario (20 peranan) akan memperlahankan kod.
- **Pada 1 000 elemen, carian linear sudah 8 kali lebih perlahan**, dan pada 100 000, 780 kali.
- **`binary_search`** membesar perlahan (logaritma), tetapi memerlukan senarai tersusun.

Big-O memberitahu bentuk lengkung untuk data besar. Hanya ukuran memberitahu di mana lengkung
bersilang untuk data **anda**.

---

# BAB 3: Persediaan dan Drop 🧹

Sesetengah operasi mengubah input (`sort`, `pop`), jadi setiap ulangan perlukan salinan baru.
Di mana salinan itu dibuat menentukan apa yang diukur:

```rust,ignore
// benches/susun.rs (sebahagian)
// ❌ clone diukur bersama operasi
k.bench_function("pop_clone_dalam", |b| {
    b.iter(|| {
        let mut v = black_box(&data).clone();
        v.pop()
    })
});
// clone di luar masa; tetapi Vec di-drop DI DALAM rutin, jadi dealokasi diukur
k.bench_function("pop_batched", |b| {
    b.iter_batched(|| data.clone(), |mut v| v.pop(), BatchSize::SmallInput)
});
// ✔ clone DAN drop di luar masa yang diukur
k.bench_function("pop_batched_ref", |b| {
    b.iter_batched_ref(|| data.clone(), |v| v.pop(), BatchSize::SmallInput)
});
// rujukan: kos clone sahaja
k.bench_function("clone_sahaja", |b| b.iter(|| black_box(&data).clone()));
```

Hasil sebenar (daripada dua larian), `data` ialah `Vec<u32>` dengan 10 000 elemen:

```text
pop_clone_dalam    1.72 µs     ← hampir semuanya kos clone
pop_batched        1.37 µs     ← kos dealokasi Vec 40 KB masih diukur
pop_batched_ref    9.84 ns     ← kos pop sebenar
clone_sahaja       1.81 µs
sort_unstable, clone dalam    156.05 µs
sort_unstable, iter_batched   151.73 µs
```

Dua pengajaran:

1. Untuk operasi **murah** (`pop`), persediaan dan drop boleh menjadi 99% daripada masa yang
   diukur. Ukuran 1.72 µs itu tentang `clone`, bukan `pop`.
2. Untuk operasi **mahal** (menyusun 10 000 elemen, ~150 µs), clone 1.8 µs hampir tidak
   kelihatan, dan perbezaan dua baris terakhir berada dalam lingkungan hingar. Ukur
   persediaan secara berasingan (`clone_sahaja`) untuk tahu sama ada ia penting.

Panduan criterion sendiri (dokumentasi `Bencher`): persediaan yang tidak patut diukur →
`iter_batched` atau `iter_batched_ref`; kalau drop input juga tidak patut diukur →
`iter_batched_ref`.

---

# BAB 4: divan 🛋️

`divan` memberi API berasaskan atribut yang lebih ringkas dan output dalam bentuk jadual:

```toml
[dev-dependencies]
divan = "0.1.21"

[[bench]]
name = "keahlian_divan"
harness = false
```

```rust,ignore
// benches/keahlian_divan.rs
use std::collections::HashSet;
use std::hint::black_box;

use benchproj::{ada_set, ada_tersusun, ada_vec};
use divan::Bencher;

fn main() {
    divan::main();
}

fn data(n: u32) -> (Vec<u32>, u32) {
    ((0..n).map(|i| i * 7).collect(), (n - 1) * 7)
}

#[divan::bench(args = [8, 64, 1_000, 100_000])]
fn vec_contains(bencher: Bencher, n: u32) {
    let (senarai, cari) = data(n);
    bencher.bench(|| ada_vec(black_box(&senarai), black_box(cari)));
}

#[divan::bench(args = [8, 64, 1_000, 100_000])]
fn binary_search(bencher: Bencher, n: u32) {
    let (senarai, cari) = data(n);
    bencher.bench(|| ada_tersusun(black_box(&senarai), black_box(cari)));
}

#[divan::bench(args = [8, 64, 1_000, 100_000])]
fn hashset(bencher: Bencher, n: u32) {
    let (senarai, cari) = data(n);
    let set: HashSet<u32> = senarai.into_iter().collect();
    bencher.bench(|| ada_set(black_box(&set), black_box(cari)));
}
```

Output sebenar `cargo bench --bench keahlian_divan`:

```text
Timer precision: 100 ns
keahlian_divan    fastest       │ slowest       │ median        │ mean          │ samples │ iters
├─ binary_search                │               │               │               │         │
│  ├─ 8           5.179 ns      │ 8.353 ns      │ 5.228 ns      │ 5.239 ns      │ 100     │ 204800
│  ├─ 64          10.11 ns      │ 15.58 ns      │ 10.2 ns       │ 10.26 ns      │ 100     │ 102400
│  ├─ 1000        17.92 ns      │ 30.91 ns      │ 18.02 ns      │ 18.15 ns      │ 100     │ 102400
│  ╰─ 100000      34.52 ns      │ 56.59 ns      │ 34.72 ns      │ 35.01 ns      │ 100     │ 51200
├─ hashset                      │               │               │               │         │
│  ├─ 8           12.55 ns      │ 18.9 ns       │ 12.65 ns      │ 12.69 ns      │ 100     │ 102400
│  ├─ 64          12.55 ns      │ 12.74 ns      │ 12.65 ns      │ 12.62 ns      │ 100     │ 102400
│  ├─ 1000        12.55 ns      │ 12.74 ns      │ 12.65 ns      │ 12.61 ns      │ 100     │ 102400
│  ╰─ 100000      13.33 ns      │ 22.31 ns      │ 13.43 ns      │ 13.52 ns      │ 100     │ 102400
╰─ vec_contains                 │               │               │               │         │
   ├─ 8           7.426 ns      │ 11.13 ns      │ 7.474 ns      │ 7.52 ns       │ 100     │ 204800
   ├─ 64          7.572 ns      │ 10.3 ns       │ 7.621 ns      │ 7.643 ns      │ 100     │ 204800
   ├─ 1000        92.72 ns      │ 136.4 ns      │ 94.29 ns      │ 94.72 ns      │ 100     │ 12800
   ╰─ 100000      9.099 µs      │ 24.49 µs      │ 9.199 µs      │ 9.626 µs      │ 100     │ 100
```

Bentuknya sama seperti criterion (nilai mutlak berbeza sedikit kerana cara pengukuran berbeza).

| | criterion | divan |
|---|---|---|
| Gaya | Fungsi + makro `criterion_group!` | Atribut `#[divan::bench]` |
| Perbandingan dengan larian lepas | ✔ Automatik, dengan ujian statistik | Tidak secara automatik |
| Graf HTML | ✔ (feature `html_reports`) | Tiada |
| Output | Satu blok per benchmark | Satu jadual |
| Pilih bila | Mahu mengesan regresi antara versi | Mahu cepat membandingkan beberapa pilihan |

---

# BAB 5: Mengukur Seluruh Program — hyperfine 🏁

Untuk soalan "berapa lama program saya ambil?" (contohnya alat CLI yang memproses fail),
gunakan `hyperfine`, yang menjalankan arahan berulang kali dan melaporkan statistik. Fakta di
bawah daripada README hyperfine (dibaca 2026-12-18); alat ini tidak dijalankan dalam buku ini.

```text
cargo install --locked hyperfine          (Windows juga: winget install hyperfine)

hyperfine --warmup 3 './target/release/laporan data.csv'
hyperfine './laporan-v1 data.csv' './laporan-v2 data.csv'     # arahan pertama = rujukan
```

- `--warmup N` menjalankan program N kali dahulu (cache fail panas).
- Beberapa arahan dibandingkan dengan arahan pertama.
- Di Windows, ukuran memori puncak belum disokong.

---

# BAB 6: Profiling — Di Mana Masa Dihabiskan 🔍

Benchmark menjawab "berapa laju". Profiler menjawab "**di mana**": ia mengambil sampel tindanan
panggilan beribu kali sesaat, kemudian menunjukkan fungsi mana yang paling kerap kelihatan.
Sentiasa profil **sebelum** mengoptimumkan; tekaan tentang hot path selalunya salah.

**Simbol debug dalam build optimum.** Supaya profiler boleh menunjukkan nama fungsi dan baris,
bina dengan profil khas:

```toml
# Cargo.toml (atau ~/.cargo/config.toml)
[profile.profiling]
inherits = "release"
debug = true
```

```text
cargo build --profile profiling      → target/profiling/<program>
```

Alat yang biasa (fakta daripada README masing-masing, dibaca 2026-12-18; tidak dijalankan dalam
buku ini):

| Alat | OS | Pasang | Guna | Hasil |
|---|---|---|---|---|
| **samply** | Linux, macOS, Windows | `cargo install --locked samply` | `samply record ./target/profiling/app` | Dibuka dalam Firefox Profiler di pelayar |
| **cargo-flamegraph** | Termasuk Windows (pustaka blondie terbina dalam, atau dtrace kalau dipasang) | `cargo install flamegraph` | `cargo flamegraph --bin app` | Fail `flamegraph.svg` |
| **perf** | Linux | Pakej sistem | `perf record` / `perf report` | Laporan teks |

README cargo-flamegraph mencadangkan `debug = true` dalam `[profile.release]` (atau
`CARGO_PROFILE_RELEASE_DEBUG=true`) untuk simbol. Membaca flamegraph: **lebar** setiap kotak =
peratus masa; kotak di atas dipanggil oleh kotak di bawahnya. Cari kotak lebar yang tidak
dijangka, contohnya `alloc` atau `clone` dalam gelung
([Clone dalam Hot Path](clone_bottleneck_refactor.md)).

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

Lalai criterion 0.8.2 dibaca daripada kod sumbernya:

| Langkah | Apa berlaku | Lalai |
|---|---|---|
| Pemanasan | Rutin dijalankan berulang kali; criterion menganggar berapa lama satu ulangan | `warm_up_time` 3 s |
| Pengumpulan | Sampel dengan bilangan ulangan yang meningkat; masa setiap sampel dicatat | `sample_size` 100, `measurement_time` 5 s |
| Analisis | Regresi linear (masa vs bilangan ulangan) dan *bootstrap* untuk julat keyakinan | `nresamples` 100 000 |
| Perbandingan | Ujian statistik berbanding data dalam `target/criterion/` | `significance_level` 0.05, `noise_threshold` 0.01 (1%) |

Kenapa angka berubah antara larian dan mesin:

1. **Frekuensi CPU.** CPU moden menaikkan dan menurunkan kelajuan ikut suhu dan beban. Mod
   bateri pada laptop boleh menggandakan masa.
2. **Cache.** Data yang muat dalam cache L1/L2 (beberapa ratus KB) jauh lebih laju daripada data
   yang perlu dibaca dari RAM. Sebab itu `Vec` kecil sangat laju, dan sebab itu saiz input
   benchmark patut menyerupai saiz sebenar.
3. **Program lain.** Pelayar, antivirus dan kemas kini latar belakang mencuri masa CPU; itulah
   *outliers*.
4. **Susun atur kod.** Perubahan kecil di tempat lain boleh mengubah penjajaran kod dalam
   memori dan prestasi beberapa peratus. Jangan terlalu percaya perubahan di bawah ~2–3%.

`black_box` tidak "melambatkan" kod; ia hanya menghalang compiler daripada menggunakan
pengetahuan tentang nilai itu. Kos tambahannya biasanya satu atau dua arahan (simpan ke dan baca
dari memori), yang boleh diabaikan kecuali untuk operasi sependek beberapa nanosaat.

---

# 🧪 Dari Salah ke Betul: 5 Kesilapan Benchmark

Semua output di bawah ialah output sebenar dengan rustc 1.100.1 pada Windows 11.

## Ralat 1: tiada `harness = false` — benchmark tidak pernah berjalan

```toml
[[bench]]
name = "keahlian"
# harness = false   ← terlupa
```

Tiada ralat compile. `cargo bench` mencetak:

```text
running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Kenapa:** tanpa `harness = false`, Cargo membina fail itu dengan pemandu ujian terbina dalam,
yang mencari fungsi `#[bench]`/`#[test]`; `main` yang dijana oleh `criterion_main!` tidak
dipanggil. Kejayaan palsu ini lebih bahaya daripada ralat. **Betulkan:** `harness = false` untuk
setiap `[[bench]]` criterion dan divan.

## Ralat 2: E0432 — benchmark tidak boleh mengimport fungsi dari `main.rs`

Crate `benchbin` yang hanya ada `src/main.rs`, dengan `benches/cukai.rs` mengandungi
`use benchbin::kira_cukai;`:

```text
error[E0432]: unresolved import `benchbin`
 --> benches\cukai.rs:3:5
  |
3 | use benchbin::kira_cukai;
  |     ^^^^^^^^ use of unresolved module or unlinked crate `benchbin`
  |
  = help: if you wanted to use a crate named `benchbin`, use `cargo add benchbin` to add it to your `Cargo.toml`
```

**Kenapa:** `benches/` (dan `tests/`) ialah crate berasingan yang hanya boleh menggunakan
**library** projek anda. Crate yang hanya ada binari tiada library untuk diimport. **Betulkan:**
pindahkan logik ke `src/lib.rs` dan biarkan `main.rs` nipis (`fn main() { app::run() }`).
Ini juga memudahkan ujian integrasi ([Modules & Struktur Projek](modules_project_structure.md)).

## Ralat 3: `criterion::black_box` — amaran *deprecated*

```rust,ignore
use criterion::{Criterion, black_box, criterion_group, criterion_main};
```

```text
warning: use of deprecated function `criterion::black_box`: use `std::hint::black_box()` instead
 --> benches\lama.rs:1:28
  |
1 | use criterion::{Criterion, black_box, criterion_group, criterion_main};
  |                            ^^^^^^^^^
  |
  = note: `#[warn(deprecated)]` on by default
```

**Kenapa:** banyak tutorial lama menggunakan `criterion::black_box`. Sejak `std::hint::black_box`
stabil (Rust 1.66.0, menurut atribut `#[stable]` dalam kod sumber `core`), criterion mengesyorkan
versi `std`. **Betulkan:** `use std::hint::black_box;`.

## Ralat 4: kerja dibuang oleh optimizer

Bab 1, versi A: gelung 1 bilion ulangan "siap" dalam 100 ns. Simptomnya: masa yang mustahil
pendek, atau masa yang tidak berubah bila saiz input dinaikkan. **Betulkan:** bungkus input
dengan `black_box`, dan pastikan hasil digunakan (dipulangkan dari closure `b.iter`, atau
dihantar ke `black_box`).

## Ralat 5: mengukur persediaan dan drop, bukan operasi

Bab 3: `pop` diukur sebagai 1.72 µs, padahal kosnya 9.84 ns. **Betulkan:** `iter_batched_ref`
untuk input yang perlu disediakan semula setiap ulangan, dan ukur persediaan secara berasingan.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …ukur dengan `cargo run` (debug) | Kira-kira 10× lebih perlahan dalam ujian Bab 1, dan kesimpulan boleh terbalik: loop lebih laju dalam debug, iterator lebih laju dalam release untuk kod Bab 1 | `--release`, atau `cargo bench` |
| …ukur satu panggilan dengan `Instant` | Ketepatan jam (100 ns di sini, menurut divan) lebih besar daripada kos fungsi | criterion/divan, yang mengulang berjuta kali |
| …percaya Big-O tanpa ukuran | `HashSet` dipilih untuk 20 elemen, walaupun `Vec` lebih laju | Ukur pada saiz data sebenar |
| …benchmark dengan input pemalar tanpa `black_box` | Compiler boleh mengira hasil semasa compile | `black_box(input)` |
| …bandingkan angka antara dua mesin | Perbezaan CPU, cache, OS; angka tidak boleh dibandingkan | Bandingkan pada mesin yang sama, dalam larian yang sama |
| …benchmark semasa laptop guna bateri atau pelayar memainkan video | Hingar besar, banyak *outliers* | Mesin senyap, kuasa AC, tutup aplikasi berat |
| …mengoptimumkan tanpa profiling | Masa dihabiskan pada kod yang hanya 1% daripada jumlah | Profil dahulu, ukur sebelum dan selepas |
| …kira alokasi dengan benchmark masa | Masa berubah-ubah; bilangan alokasi tidak | Pengira alokasi ([Clone dalam Hot Path](clone_bottleneck_refactor.md)) |

---

# 🏗️ Makmal: Ukur Sebelum Pilih

> 🎯 **Objektif:** tulis benchmark criterion untuk tiga cara menyemak keahlian (`Vec`,
> `Vec` tersusun + `binary_search`, `HashSet`), cari titik silang pada mesin anda, dan gunakan
> hasilnya untuk membuat keputusan.

**Persediaan.** Projek library baru:

```text
cargo new --lib benchproj
cd benchproj
cargo add --dev criterion@0.8
```

Tambah dalam `Cargo.toml`:

```toml
[[bench]]
name = "keahlian"
harness = false
```

Salin tiga fungsi `ada_vec`, `ada_tersusun` dan `ada_set` dari Bab 2 ke `src/lib.rs`.

**Kod permulaan** `benches/keahlian.rs` (compile; setiap `todo!()` panic bila dijalankan):

```rust,ignore
use std::collections::HashSet;
use std::hint::black_box;
use std::time::Duration;

use benchproj::{ada_set, ada_tersusun, ada_vec};
use criterion::{BenchmarkId, Criterion, criterion_group, criterion_main};

fn keahlian(c: &mut Criterion) {
    let mut kumpulan = c.benchmark_group("keahlian");
    kumpulan.warm_up_time(Duration::from_secs(1));
    kumpulan.measurement_time(Duration::from_secs(2));

    for n in [8u32, 64, 1_000, 100_000] {
        let senarai: Vec<u32> = (0..n).map(|i| i * 7).collect(); // tersusun
        let set: HashSet<u32> = senarai.iter().copied().collect();
        let cari = (n - 1) * 7;

        // Tugasan 1: tiga benchmark, satu untuk setiap fungsi, dengan BenchmarkId::new(nama, n)
        kumpulan.bench_with_input(BenchmarkId::new("vec_contains", n), &n, |b, _| {
            b.iter(|| -> bool { todo!() })
        });
        let _ = (&set, cari, ada_vec, ada_tersusun, ada_set, black_box::<u32>);
    }
    kumpulan.finish();
}

criterion_group!(benches, keahlian);
criterion_main!(benches);
```

**Tugasan:**

1. Lengkapkan tiga benchmark. Bungkus **kedua-dua** input dengan `black_box`.
2. Jalankan `cargo bench` dan isi jadual: 4 saiz × 3 pelaksanaan.
3. Pada mesin anda, pada saiz berapa `HashSet` mula mengalahkan `Vec::contains`?
4. Ubah `cari` kepada nilai yang **tiada** dalam senarai (contohnya `n * 7 + 1`). Apa yang
   berubah untuk `vec_contains`? Kenapa?
5. **Keputusan:** pilih struktur untuk (a) 15 peranan pengguna yang disemak pada setiap permintaan,
   (b) 200 000 ID pekerja yang disemak semasa import fail.

**Output yang dijangka.** Angka anda akan berbeza. Yang patut sama ialah bentuknya: `hashset`
hampir tetap; `vec_contains` hampir tetap untuk saiz kecil, kemudian naik selari dengan `n`;
`binary_search` naik perlahan. Angka mesin penulis (i7-14700):

```text
keahlian/vec_contains/8        time: [6.9490 ns 6.9789 ns 7.0153 ns]
keahlian/binary_search/8       time: [4.3714 ns 4.3821 ns 4.3935 ns]
keahlian/hashset/8             time: [11.703 ns 11.734 ns 11.769 ns]
keahlian/vec_contains/64       time: [6.7388 ns 6.7929 ns 6.8998 ns]
keahlian/binary_search/64      time: [8.5461 ns 8.5744 ns 8.6057 ns]
keahlian/hashset/64            time: [11.703 ns 11.734 ns 11.767 ns]
keahlian/vec_contains/1000     time: [95.344 ns 95.786 ns 96.280 ns]
keahlian/binary_search/1000    time: [16.298 ns 16.399 ns 16.513 ns]
keahlian/hashset/1000          time: [11.735 ns 11.791 ns 11.860 ns]
keahlian/vec_contains/100000   time: [9.3561 µs 9.4066 µs 9.4613 µs]
keahlian/binary_search/100000  time: [33.143 ns 33.377 ns 33.626 ns]
keahlian/hashset/100000        time: [11.980 ns 12.042 ns 12.104 ns]
```

(criterion mencetak nama yang panjang pada baris tersendiri; jarak di atas dirapatkan supaya
mudah dibaca.)

<details>
<summary>💡 Petunjuk — Tugasan 4</summary>

Elemen yang tiada memaksa carian linear melalui **semua** elemen sebelum menjawab `false`. Elemen
terakhir pun begitu, jadi hasilnya hampir sama. Cuba juga elemen **pertama** (`cari = 0`): di situ
`Vec::contains` berhenti serta-merta. Angka sebenar mesin penulis untuk `vec_contains`:

```text
n          terakhir     tiada        pertama
8           6.98 ns      7.23 ns     1.94 ns
64          6.79 ns      6.91 ns     2.69 ns
1 000      95.79 ns     94.69 ns     2.66 ns
100 000     9.41 µs      9.26 µs     2.67 ns
```

Kes purata bergantung pada di mana elemen yang dicari biasanya berada. Benchmark dengan satu nilai
`cari` sahaja boleh memberi gambaran yang terlalu baik atau terlalu buruk.
</details>

<details>
<summary>✅ Penyelesaian — Tugasan 1</summary>

Fail lengkap ialah `benches/keahlian.rs` dalam Bab 2. Tiga panggilan dalam gelung:

```rust,ignore
kumpulan.bench_with_input(BenchmarkId::new("vec_contains", n), &n, |b, _| {
    b.iter(|| ada_vec(black_box(&senarai), black_box(cari)))
});
kumpulan.bench_with_input(BenchmarkId::new("binary_search", n), &n, |b, _| {
    b.iter(|| ada_tersusun(black_box(&senarai), black_box(cari)))
});
kumpulan.bench_with_input(BenchmarkId::new("hashset", n), &n, |b, _| {
    b.iter(|| ada_set(black_box(&set), black_box(cari)))
});
```

**Jawapan Tugasan 3 (mesin penulis):** antara 64 dan 1 000 elemen. Pada 64, `Vec` 6.8 ns lawan
`HashSet` 11.7 ns; pada 1 000, `Vec` 95.8 ns lawan 11.8 ns. Untuk mencari titik tepat, tambah
saiz di antaranya (128, 256, 512).

**Jawapan Tugasan 5:**

- (a) 15 peranan → `Vec` (atau array). Lebih laju pada saiz ini, lebih sedikit memori, dan
  susunan terpelihara.
- (b) 200 000 ID → `HashSet` (atau `Vec` tersusun + `binary_search` kalau senarai dibina sekali
  dan dibaca berkali-kali; memori lebih kecil daripada `HashSet`).

**Kenapa begini:**

- Kedua-dua input dibungkus `black_box`, jadi compiler tidak boleh mengira jawapan lebih awal
  (contohnya mengetahui bahawa `cari` ialah elemen terakhir).
- `senarai`, `set` dan `cari` disediakan **di luar** closure `b.iter`, jadi pembinaan data tidak diukur.
- Satu kumpulan dengan `BenchmarkId` memberi jadual yang boleh dibandingkan, bukan satu nombor.
</details>

## 🏆 Cabaran

1. **Hasher lebih laju.** Tambah `rustc_hash::FxHashSet` dan bandingkan dengan `HashSet` lalai.
   (FxHash lebih laju, tetapi tidak tahan serangan *hash flooding*: jangan guna untuk kunci
   daripada pengguna luar.)
2. **Array tetap.** Untuk `n = 8`, bandingkan `[u32; 8]` dengan `Vec<u32>`.
3. **Baseline.** Simpan baseline, tukar `ada_vec` kepada gelung `for` manual, dan bandingkan.
   Adakah criterion mengesan perubahan?
4. **Profil.** Bina projek makmal dengan `--profile profiling` dan jalankan di bawah samply atau
   cargo-flamegraph. Fungsi mana yang paling lebar?

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

`cargo add --dev rustc-hash`. `FxHashSet<u32>` sebenarnya `HashSet<u32, FxBuildHasher>`, jadi `ada_set` perlu menerima apa-apa hasher:

```rust,ignore
use std::hash::BuildHasher;

pub fn ada_set<S: BuildHasher>(set: &HashSet<u32, S>, x: u32) -> bool {
    set.contains(&x)
}
```

```rust,ignore
        let fx: rustc_hash::FxHashSet<u32> = senarai.iter().copied().collect();
        kumpulan.bench_with_input(BenchmarkId::new("fxhash", n), &n, |b, _| {
            b.iter(|| ada_set(black_box(&fx), black_box(cari)))
        });
```

Di komputer kami, ketiga-tiganya diukur dalam larian yang sama:

| n | `Vec::contains` | `HashSet` lalai | `FxHashSet` |
|---|---|---|---|
| 8 | 7.3 ns | 13.8 ns | 2.9 ns |
| 64 | 6.7 ns | 14.0 ns | 3.1 ns |
| 1 000 | 97 ns | 14.5 ns | 2.9 ns |
| 100 000 | 9.4 µs | 13.9 ns | 2.9 ns |

Kedua-dua set tidak bergantung pada `n`. Bezanya hampir semuanya kos mengira hash. Dengan hasher yang murah, set menang walaupun pada 8 elemen, jadi titik silang dalam Tugasan 3 hilang.

Itu bukan sebab untuk menukar semuanya. Jimatnya kira-kira 11 ns setiap carian, dan hanya penting jika anda mencari berjuta kali. ID dalaman: boleh. Kunci daripada borang atau URL: kekalkan hasher lalai.

</details>

<details><summary>Jawapan 2</summary>

Menghantar array kepada `ada_vec` tidak menguji apa-apa: ia menjadi `&[u32]`, dan kod yang sama berjalan. Panjangnya mesti berada dalam **jenis**:

```rust,ignore
pub fn ada_array(senarai: &[u32; 8], x: u32) -> bool {
    senarai.contains(&x)
}
```

```rust,ignore
    let a: [u32; 8] = std::array::from_fn(|i| i as u32 * 7);
    let v = a.to_vec();
    kumpulan.bench_function("vec", |b| b.iter(|| ada_vec(black_box(&v), black_box(49))));
    kumpulan.bench_function("array_slice", |b| b.iter(|| ada_vec(black_box(&a), black_box(49))));
    kumpulan.bench_function("array", |b| b.iter(|| ada_array(black_box(&a), black_box(49))));
```

| Ukuran, di komputer kami | Masa |
|---|---|
| `Vec` melalui `&[u32]` | 7.0 ns |
| array melalui `&[u32]` | 7.1 ns |
| array melalui `&[u32; 8]` | 1.7 ns |
| `vec![black_box(7u32); 8]`, termasuk membuangnya | 61 ns |
| `[black_box(7u32); 8]` | 10 ns |

Data dalam `Vec` tidak lebih perlahan untuk dibaca. Yang membantu ialah compiler **tahu** panjangnya 8, jadi tiada gelung dan tiada semakan panjang: empat nilai pertama dibandingkan serentak, dan baki empat satu demi satu. Kos `Vec` yang sebenar ialah peruntukan memori semasa ia dibina.

Jika senarai itu dibina sekali semasa program bermula, perbezaan ini tidak akan kelihatan. Guna array apabila panjangnya memang tetap, kerana itu fakta tentang data anda.

</details>

<details><summary>Jawapan 3</summary>

```bash
cargo bench --bench keahlian -- vec_contains --save-baseline sebelum
# tukar ada_vec
cargo bench --bench keahlian -- vec_contains --baseline sebelum
```

`--bench keahlian` perlu. Tanpanya, Cargo turut menjalankan ujian dalam `src/lib.rs`, dan ia berhenti dengan `error: Unrecognized option: 'save-baseline'`.

```rust,ignore
pub fn ada_vec(senarai: &[u32], x: u32) -> bool {
    for &y in senarai {
        if y == x {
            return true;
        }
    }
    false
}
```

Ya, criterion mengesannya, dan perubahan itu besar. Di komputer kami:

| n | `contains` | gelung `for` | `change` | Keputusan criterion |
|---|---|---|---|---|
| 8 | 7.2 ns | 4.9 ns | −34% | `Performance has improved.` |
| 64 | 7.0 ns | 38.7 ns | +462% | `Performance has regressed.` |
| 1 000 | 97 ns | 503 ns | +404% | `Performance has regressed.` |
| 100 000 | 9.3 µs | 48.7 µs | +423% | `Performance has regressed.` |

Kod sumber std menunjukkan sebabnya. Untuk nombor, `contains` membandingkan 16 elemen `u32` sekali gus, tanpa berhenti di tengah kumpulan, supaya compiler boleh menggunakan SIMD. Gelung kita boleh keluar pada **setiap** elemen, jadi compiler mesti menyemaknya satu demi satu. Pada 8 elemen, tiada kumpulan 16 yang penuh, jadi SIMD tidak membantu, dan gelung yang ringkas menang.

Jalankan perbandingan sekali **tanpa** mengubah kod juga. Kami mendapat `−5.3%, Performance has improved` pada n = 8, walaupun tiada apa-apa berubah. Pada benchmark beberapa nanosaat, jangan percaya perubahan sekecil itu. Lima kali ganda, boleh.

</details>

<details><summary>Jawapan 4</summary>

Projek ini ialah library, jadi yang diprofil ialah program benchmark itu sendiri. Selepas `[profile.profiling]` ditambah ([Bab 6](#bab-6-profiling--di-mana-masa-dihabiskan-)):

```bash
cargo bench --bench keahlian --profile profiling --no-run
#   Executable benches\keahlian.rs (…\keahlian-….exe)
samply record <laluan itu> --bench --profile-time 5 vec_contains/100000
samply record <laluan itu> --bench --profile-time 5 hashset/100000
```

`--profile-time 5` menjalankan benchmark itu selama 5 saat **tanpa** analisis statistik. Tanpanya, kerja criterion sendiri akan memenuhi graf anda.

Kami menjalankan program itu, tetapi bukan profiler, jadi lebar sebenar mesti anda lihat sendiri. Kami menyemak kod mesin yang dihasilkan untuk mengetahui nama yang patut dicari:

| Benchmark | Cari |
|---|---|
| `vec_contains/100000` | `benchproj::ada_vec`, hampir seluruh lebar. Setiap panggilan mengimbas 100,000 elemen |
| `hashset/100000` | `benchproj::ada_set`. SipHash sudah disalin (*inline*) ke dalamnya, jadi buka baris kodnya untuk melihat berapa banyak masa pergi kepada pengiraan hash |
| `binary_search/100000` | `benchproj::ada_tersusun` |

Nama itu berubah mengikut kod. Selepas `ada_set` dijadikan generik (cabaran 1), ia hilang: isinya disalin ke dalam `Bencher::iter`, dan `BuildHasher::hash_one` pula muncul sebagai fungsi tersendiri. Jadi jika `Bencher::iter` kelihatan lebar, itu bukan semestinya kos criterion.

Jika yang paling lebar ialah sesuatu yang tidak anda jangka, itulah hasil yang berguna. Jika ia tepat seperti jangkaan, anda sudah tahu di mana untuk mula.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** Output criterion `time: [11.848 ns 11.921 ns 11.995 ns]`. Nombor
mana anggaran terbaik?

- A) 11.848  B) 11.921  C) 11.995  D) Purata ketiga-tiganya

<details><summary>Jawapan</summary>

**B.** Nilai tengah ialah anggaran; dua lagi ialah batas julat keyakinan.
</details>

**2. Pilihan berganda.** `cargo bench` mencetak `running 0 tests ... 0 passed`. Punca paling mungkin?

- A) Tiada fail dalam `benches/`  B) `harness = false` tertinggal  C) Build debug  D) Tiada `black_box`

<details><summary>Jawapan</summary>

**B** (Ralat 1). Pemandu ujian terbina dalam berjalan dan tidak menjumpai apa-apa ujian.
</details>

**3. Ramal output.** Gelung ini dibina dengan `--release`. Kira-kira berapa masa yang dicetak?

```rust,ignore
let mula = Instant::now();
let mut j = 0u64;
for i in 0..1_000_000_000u64 { j = j.wrapping_add(i); }
println!("{j} {:?}", mula.elapsed());
```

<details><summary>Jawapan (output sebenar, Bab 1)</summary>

Lebih kurang 100 ns. Optimizer menggantikan gelung dengan formula, jadi tiada 1 bilion ulangan
berlaku. Dengan `black_box(i)`, masa sebenar ~540 ms.
</details>

**4. Cari bug.** Benchmark ini melaporkan `insert` ke dalam `HashMap` mengambil 40 µs. Kenapa
angka itu mengelirukan?

```rust,ignore
c.bench_function("insert", |b| {
    b.iter(|| {
        let mut peta = peta_besar.clone();   // 10 000 entri
        peta.insert(black_box(99_999), black_box(1));
        peta
    })
});
```

<details><summary>Jawapan</summary>

Yang diukur ialah `clone` 10 000 entri (dan drop peta yang dipulangkan), bukan satu `insert`.
Guna `b.iter_batched_ref(|| peta_besar.clone(), |peta| peta.insert(...), BatchSize::SmallInput)`,
dan ukur `clone` sahaja secara berasingan untuk perbandingan.
</details>

**5. Terangkan.** Kenapa `Vec::contains` pada 8 elemen lebih laju daripada `HashSet::contains`,
walaupun O(n) lawan O(1)?

<details><summary>Jawapan</summary>

Big-O mengabaikan pemalar. `HashSet` membayar kos mengira hash (SipHash) pada setiap carian, kira-
kira 12 ns di sini. `Vec` 8 elemen duduk bersebelahan dalam cache dan perbandingannya boleh
di-vectorize, kira-kira 7 ns. Lengkung bersilang di antara 64 dan 1 000 elemen pada mesin penulis.
</details>

**6. Senario.** Seorang rakan mahu menulis semula modul laporan dalam gaya "laju" kerana "rasa
lambat". Apa langkah anda?

<details><summary>Jawapan</summary>

1. Ukur seluruh operasi dahulu (`hyperfine` atau masa dalam log) supaya ada angka "sebelum".
2. Profil (samply/flamegraph) untuk melihat di mana masa sebenarnya dihabiskan: selalunya I/O, DB
   atau alokasi, bukan kod yang disangka.
3. Tulis benchmark criterion untuk hot path itu, ubah satu perkara, ukur semula.
4. Simpan perubahan hanya kalau angka membuktikan ia lebih laju, dan kodnya masih boleh dibaca.
</details>

---

# 📌 Intipati

- **Ukur build release.** Debug ~10× lebih perlahan dalam ujian bab ini, dan boleh memberi
  kesimpulan terbalik (loop lebih laju dalam debug, iterator dalam release). `cargo bench` sudah guna profil release.
- **`std::hint::black_box`** pada input, dan pastikan hasil digunakan. Masa yang mustahil pendek
  bermakna kerja telah dibuang.
- **criterion** untuk benchmark mikro dengan statistik dan perbandingan antara larian; **divan**
  untuk perbandingan cepat dalam jadual. Kedua-duanya perlukan `harness = false` dan kod dalam `lib.rs`.
- Baca anggaran **tengah** dan julatnya; abaikan perubahan dalam lingkungan hingar.
- Asingkan **persediaan dan drop** daripada operasi: `iter_batched` / `iter_batched_ref`.
- **Big-O tidak menggantikan ukuran:** `Vec` mengalahkan `HashSet` untuk koleksi kecil.
- **Profil sebelum mengoptimumkan** (samply, cargo-flamegraph, perf) dengan `debug = true` dalam
  profil optimum.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Clone dalam Hot Path](clone_bottleneck_refactor.md) | Mengira alokasi dengan allocator tersuai |
| [Cargo](cargo.md) | Profil `release`, `bench` dan profil khas |
| [Chaining & Idiomatic](chaining_idiomatic.md) | Iterator vs loop: kenapa sama laju dalam release |
| [HashSet](hashsets.md) dan [Vector](vector.md) | Struktur yang dibandingkan dalam makmal |
| [Unit Testing](unit_testing.md) | `tests/` dan `benches/` sama-sama perlukan kod dalam library |
| [Modules & Struktur Projek](modules_project_structure.md) | Memisahkan `lib.rs` dan `main.rs` |

---

# 📋 Rujukan Pantas — Benchmarking

```text
PERATURAN
  release (cargo bench sudah)   black_box(input)   ulang + statistik   saiz data sebenar

CRITERION 0.8
  [dev-dependencies] criterion = "0.8"      [[bench]] name = "x"  harness = false
  use std::hint::black_box;                 (bukan criterion::black_box — deprecated)
  c.bench_function("nama", |b| b.iter(|| f(black_box(x))));
  let mut g = c.benchmark_group("kumpulan");
  g.bench_with_input(BenchmarkId::new("pelaksanaan", n), &n, |b, &n| ...);
  g.finish();
  b.iter_batched(|| sedia(), |input| f(input), BatchSize::SmallInput)    // drop diukur
  b.iter_batched_ref(|| sedia(), |input| f(input), BatchSize::SmallInput) // drop tidak diukur
  cargo bench                  cargo bench -- penapis
  cargo bench --bench NAMA -- --save-baseline lama      … -- --baseline lama
  lalai: warm-up 3 s, ukur 5 s, 100 sampel, p < 0.05, hingar 1%

DIVAN 0.1
  fn main() { divan::main(); }
  #[divan::bench(args = [8, 64, 1000])] fn f(bencher: divan::Bencher, n: u32) {
      bencher.bench(|| kerja(black_box(n)));
  }

SELURUH PROGRAM / PROFILING
  hyperfine --warmup 3 'arahan'           [profile.profiling] inherits="release" debug=true
  samply record ./target/profiling/app    cargo flamegraph --bin app    perf record (Linux)
```
