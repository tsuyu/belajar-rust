# 🚀 Deployment, CI/CD & Troubleshooting Production

<!-- meta:start (dijana oleh tools/chapter_meta.py; edit data di sana, bukan blok ini) -->
> 🧭 **Tahap 4 · Production** · ⏱️ ±3.5 jam (anggaran, termasuk latihan)
>
> 📋 **Prasyarat:** [Configuration Management](config_management.md), [Axum Guide](axum_guide.md), [Async/Await Asas](async.md)
>
> 🎯 **Anda akan boleh:**
> - bina dan hantar binari release yang betul
> - laksana liveness, readiness dan graceful shutdown
> - jalankan aplikasi sebagai servis systemd atau Windows dengan kebenaran minimum
> - sediakan pipeline CI dan deploy dengan sha256, sandaran dan rollback
> - diagnosis masalah production dari log ke rangkaian
>
> ➡️ **Seterusnya:** [Projek & Makmal](projects.md) · 🔗 **Berkaitan:** [Configuration Management](config_management.md), [Audit Trail & Logging](audit_trail_logging.md), [Struktur Aplikasi](struktur_aplikasi.md)
<!-- meta:end -->

> Bab ini rumah **canonical** untuk: build release, menyediakan aplikasi untuk production
> (health check, graceful shutdown, laluan fail), menjalankannya sebagai servis (systemd dan
> servis Windows), reverse proxy, pipeline CI/CD, urutan deploy dengan rollback, dan
> troubleshooting production. Config dan rahsia ada dalam
> [Configuration Management](config_management.md); log berstruktur dalam
> [Audit Trail & Logging](audit_trail_logging.md).
>
> Semua nama hos, laluan dan port dalam bab ini ialah contoh (`portal`, `/opt/portal`,
> `D:\apps\portal`, `example.com`). Gantikan dengan nilai anda sendiri.

---

## 🎬 Senario: Malam Deploy Pertama

Portal staf anda siap. Malam Jumaat, anda deploy buat kali pertama:

```text
21:00  Salin target/debug/portal.exe ke pelayan. "Berjalan di laptop, mesti OK."
21:05  Halaman lambat. (Itu build debug.)
21:20  Build release, cuba salin ke atas portal.exe: "The process cannot access the file
       because it is being used by another process."
21:25  Hentikan servis, salin, mulakan. Servis mati serta-merta. Log: "static/style.css tidak dijumpai".
       (Servis bermula di direktori lain, bukan direktori exe.)
21:40  Betulkan, mulakan semula: "Only one usage of each socket address ... is normally permitted."
       (Proses lama masih hidup.)
22:10  Berjalan. Setiap restart, pengguna yang sedang menjana laporan mendapat ralat sambungan.
22:30  Versi baru ada pepijat. Tiada salinan versi lama.
```

Setiap baris di atas ialah masalah deploy biasa. Bab ini membina proses yang mengelakkan
semuanya, dan menunjukkan output sebenar setiap satu.

## 🤔 Fikir Dulu

1. Kenapa `cargo build` tanpa `--release` tidak sesuai untuk production?
2. Apa beza "proses hidup" dengan "aplikasi bersedia menerima trafik"?
3. Bila servis dihentikan semasa pengguna sedang menunggu respons, apa yang pengguna lihat?
4. Di Windows, bolehkah anda menimpa `.exe` yang sedang berjalan? Bagaimana pula menamakannya semula?

---

## 🗺️ Visual: Dari Commit ke Production

```text
 git push
    │
    ▼
 ┌──────────── CI ─────────────┐       ┌──────────────── Pelayan ────────────────┐
 │ fmt --check                 │       │ 1. sahkan sha256 fail yang dimuat naik  │
 │ clippy -D warnings          │       │ 2. sandaran: portal.bak-<masa>          │
 │ test                        │       │ 3. henti servis, TUNGGU proses keluar   │
 │ build --release --locked    │──────►│ 4. tukar binari                         │
 │ artifact: exe + static/     │ salin │ 5. mula servis (sentiasa, dalam finally)│
 │           + sha256          │       │ 6. GET 127.0.0.1/sedia                  │
 └─────────────────────────────┘       │    gagal? → pulihkan sandaran (rollback)│
                                       └─────────────────────────────────────────┘
```

## 🏎️ Analogi: Pit Stop Formula 1

Pit stop yang baik dirancang dan dilatih: tayar baru sudah sedia dan diperiksa (artifact dan
sha256), kereta berhenti sepenuhnya sebelum tayar ditanggalkan (tunggu proses keluar), ada
tayar ganti kalau yang baru rosak (sandaran untuk rollback), dan kereta hanya dilepaskan
selepas lampu hijau (health check). Tiada siapa menukar tayar semasa kereta masih bergerak.

---

## Peta Pembelajaran

```text
Bab 1  → Build release dan apa yang perlu dihantar
Bab 2  → Aplikasi sedia production: health check, graceful shutdown, laluan fail
Bab 3  → Jalankan sebagai servis: systemd dan servis Windows
Bab 4  → Reverse proxy dan TLS
Bab 5  → CI/CD: GitHub Actions (dan GitLab)
Bab 6  → Urutan deploy dan rollback
Bab 7  → Troubleshooting production
🔬     → Di Bawah Tabir
🧪     → Dari Salah ke Betul: 5 masalah deploy
🏗️     → Makmal: Pelayan yang Berhenti dengan Sopan
```

---

# BAB 1: Build Release 📦

```text
cargo build              → target/debug/portal      tanpa optimasi, ada semakan overflow, besar
cargo build --release    → target/release/portal    dioptimumkan: inilah yang di-deploy
```

Saiz sebenar makmal bab ini (Axum + Tokio, Windows x86_64, rustc 1.100.1):

```text
debug                                     2 604 032 bait
release                                   1 294 336 bait
release + lto + codegen-units=1 + strip   1 099 264 bait
```

Profil yang digunakan untuk baris terakhir:

```toml
[profile.release]
lto = true            # optimasi merentas crate: binari lebih kecil/laju, build lebih lambat
codegen-units = 1     # lebih banyak optimasi, build lebih lambat
strip = true          # buang simbol debug daripada binari
```

Kelajuan juga berbeza. Build debug boleh jauh lebih perlahan untuk kod yang banyak iterator
dan abstraksi (lihat [Chaining › BAB 8](chaining_idiomatic.md#bab-8-performance-vs-readability-)).
Ukur sendiri dengan alat dalam bab benchmarking dan [Cargo › Profiles](cargo.md#bahagian-6-cargo-profiles-).

**Apa yang perlu dihantar ke pelayan:**

| Hantar | Jangan hantar |
|---|---|
| Binari release | Folder `target/` |
| `static/` (CSS, JS, imej) kalau berubah | Template Askama: sudah di-compile ke dalam binari |
| Migrasi DB, kalau ada | `.env` pembangun; config production diurus di pelayan |

**Build untuk OS pelayan.** Binari Windows (`x86_64-pc-windows-msvc`) tidak berjalan di Linux,
dan sebaliknya. Cara paling mudah ialah membina di runner CI yang sama OS dengan pelayan
(Bab 5). Cross-compile: [Cargo](cargo.md).

**`--locked`** dalam CI dan build production memastikan versi crate sama tepat dengan
`Cargo.lock`. Untuk aplikasi (bukan library), commit `Cargo.lock`.

---

# BAB 2: Aplikasi Sedia Production 🏥

## Liveness vs Readiness

| Endpoint | Soalan | Semak | Siapa guna |
|---|---|---|---|
| `/sihat` (*liveness*) | "Proses hidup dan boleh menjawab?" | Tiada kebergantungan | Pengurus servis / orkestrator: restart kalau gagal |
| `/sedia` (*readiness*) | "Boleh menerima trafik sekarang?" | DB, Redis, kebergantungan penting | Load balancer, skrip deploy: jangan hantar trafik kalau gagal |

Kenapa dua? Kalau DB putus, me-restart aplikasi tidak membantu (DB masih putus), jadi `/sihat`
patut terus 200. Tetapi load balancer patut berhenti menghantar trafik, jadi `/sedia` memberi
503. Output sebenar makmal:

```text
2. /sedia  → HTTP/1.1 200 OK | sedia
3. /sedia  → HTTP/1.1 503 Service Unavailable | DB tidak dapat dihubungi
4. /sihat  → HTTP/1.1 200 OK | hidup
```

Readiness yang sebenar membuat `SELECT 1` ke pool DB dengan timeout pendek. Jangan dedahkan
butiran ralat (nama hos DB, mesej driver) dalam respons; log sahaja.

## Graceful Shutdown

Bila servis dihentikan, pengurus servis menghantar isyarat henti, menunggu tempoh tertentu,
kemudian **membunuh** proses. Di Linux, systemd menghantar SIGTERM. Di Windows, isyaratnya
bergantung pada pembalut servis: dokumentasi Servy (wiki *Shutdown & Teardown*) menyatakan ia
menghantar `CTRL_C_EVENT` (aplikasi console) atau `WM_CLOSE` dahulu, dan memaksa proses tamat
kalau ia tidak keluar dalam `--stopTimeout` (lalai **5 saat**). Semak dokumentasi pembalut anda:
ada yang terus membunuh proses tanpa isyarat. Dalam tempoh itu, aplikasi patut berhenti menerima sambungan baru dan
menyelesaikan permintaan yang sedang berjalan:

```rust,ignore
let listener = tokio::net::TcpListener::bind(&config.alamat).await?;
axum::serve(listener, app)
    .with_graceful_shutdown(isyarat_henti())
    .await?;

async fn isyarat_henti() {
    let ctrl_c = async { tokio::signal::ctrl_c().await.expect("pasang pengendali Ctrl+C") };

    #[cfg(unix)]
    let sigterm = async {
        tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
            .expect("pasang pengendali SIGTERM")
            .recv()
            .await;
    };
    // Windows: pembalut seperti Servy menghantar CTRL_C_EVENT kepada aplikasi console
    // (ditangkap oleh ctrl_c() di atas). Ctrl+Break dan tutup konsol juga dikendalikan.
    #[cfg(windows)]
    let sigterm = async {
        let mut brk = tokio::signal::windows::ctrl_break().expect("pasang pengendali Ctrl+Break");
        let mut close = tokio::signal::windows::ctrl_close().expect("pasang pengendali tutup konsol");
        tokio::select! {
            _ = brk.recv() => {},
            _ = close.recv() => {},
        }
    };

    tokio::select! {
        _ = ctrl_c => {},
        _ = sigterm => {},
    }
    tracing::info!("isyarat henti diterima; menyelesaikan permintaan yang sedang berjalan");
}
```

Fungsi ini disemak compile untuk kedua-dua sasaran: Windows (rustc 1.100.1) dan Linux (cargo
1.100.1 dalam WSL Ubuntu). Crate `windows-service` (Bab 3) pula menerima arahan Stop daripada
Service Control Manager secara terus.

Output sebenar makmal: permintaan `/lambat` (300 ms) sedang berjalan bila isyarat henti dihantar:

```text
[pelayan] isyarat henti diterima: tidak terima sambungan baru
5. /lambat (sedang berjalan semasa henti) → HTTP/1.1 200 OK | laporan siap
6. pelayan berhenti selepas permintaan selesai
7. /sihat selepas henti → gagal sambung: connection refused
```

Tanpa graceful shutdown, proses dibunuh di tengah permintaan, dan klien menerima
`connection reset` (Ralat 3). Pastikan tempoh henti pengurus servis (`TimeoutStopSec` di
systemd, *stop timeout* pembalut servis Windows) lebih panjang daripada permintaan anda yang
paling lama. Asas isyarat dan pembatalan tugas: [Async Rust Lanjutan › Graceful Shutdown](async_rust_guide.md#graceful-shutdown--signal-os).

## Laluan Fail: Direktori Exe, Bukan Direktori Kerja

Laluan relatif seperti `"static"` dibaca berdasarkan **direktori kerja** proses, bukan lokasi
exe. Servis Windows bermula di `C:\Windows\System32` secara lalai; servis systemd bermula di
`/` kecuali `WorkingDirectory=` ditetapkan. Program ujian yang sama, dijalankan dari dua tempat:

```rust
use std::path::PathBuf;

fn main() {
    let kerja = std::env::current_dir().unwrap();
    let exe = std::env::current_exe().unwrap();
    let dir_exe: PathBuf = exe.parent().unwrap().to_path_buf();

    println!("direktori kerja : {}", kerja.file_name().unwrap().to_string_lossy());
    println!("direktori exe   : {}", dir_exe.file_name().unwrap().to_string_lossy());
    println!("static/ ikut direktori kerja wujud? {}", PathBuf::from("static").exists());
    println!("static/ ikut direktori exe wujud?   {}", dir_exe.join("static").exists());
}
```

```text
Dijalankan dari direktori exe:           Dijalankan dari direktori lain (C:\Windows):
direktori kerja : debug                  direktori kerja : Windows
direktori exe   : debug                  direktori exe   : debug
static/ ikut direktori kerja wujud? true static/ ikut direktori kerja wujud? false
static/ ikut direktori exe wujud?   true static/ ikut direktori exe wujud?   true
```

**Betulkan:** tetapkan direktori kerja dalam konfigurasi servis (Bab 3), **dan** bina laluan
aset daripada `current_exe()` atau daripada config, supaya aplikasi tidak bergantung pada cara
ia dimulakan.

## Log ke stdout/stderr

Tulis log ke stdout/stderr (dengan `tracing`), bukan ke fail yang aplikasi urus sendiri.
systemd menghantarnya ke journal; pembalut servis Windows menyimpannya ke fail log dengan
rotasi. Tetapkan `RUST_LOG` dalam env servis, dan `RUST_BACKTRACE=1` supaya panic disertai
jejak tindanan. Format log production: [Audit Trail & Logging](audit_trail_logging.md).

---

# BAB 3: Jalankan sebagai Servis 🛠️

Aplikasi production perlu dimulakan semula sendiri bila pelayan reboot atau bila ia mati,
berjalan dengan akaun yang mempunyai kebenaran minimum, dan menyimpan log.

## Linux: systemd

```ini
# /etc/systemd/system/portal.service
[Unit]
Description=Portal staf (Rust)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=portal
Group=portal
WorkingDirectory=/opt/portal
ExecStart=/opt/portal/portal
EnvironmentFile=/etc/portal/portal.env
Restart=on-failure
RestartSec=5
KillSignal=SIGTERM
TimeoutStopSec=30
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=/var/log/portal

[Install]
WantedBy=multi-user.target
```

Fail ini disahkan dengan `systemd-analyze verify` (systemd 255): tiada ralat arahan. Satu-satunya
aduan ialah `/opt/portal/portal` tidak wujud di mesin ujian.

| Arahan | Kenapa |
|---|---|
| `User=portal` | Akaun khas tanpa kebenaran root. Cipta dengan `useradd --system --no-create-home portal` |
| `WorkingDirectory=` | Laluan relatif (Bab 2) |
| `EnvironmentFile=` | Config dan rahsia; fail itu `chmod 600`, milik root ([Configuration Management](config_management.md)) |
| `Restart=on-failure` | Mula semula bila mati dengan ralat, tetapi tidak selepas `systemctl stop` |
| `TimeoutStopSec=30` | Masa untuk graceful shutdown sebelum SIGKILL |
| `ProtectSystem=strict` + `ReadWritePaths=` | Seluruh sistem fail baca sahaja, kecuali folder yang disenaraikan |

```text
sudo systemctl daemon-reload
sudo systemctl enable --now portal
systemctl status portal
journalctl -u portal -f            # ikuti log
```

## Windows: Servis dengan Pembalut

Exe console biasa (seperti aplikasi Axum) **tidak boleh** didaftarkan terus dengan
`sc.exe create`: Service Control Manager menjangka program yang berkomunikasi dengannya melalui
API servis, dan exe biasa gagal dimulakan dengan ralat 1053 ("The service did not respond to the
start or control request in a timely fashion"). (Tidak diuji dalam buku ini, kerana mengujinya
memerlukan servis didaftarkan.) Dua pilihan:

1. **Pembalut servis** (cadangan): program kecil yang menjadi servis dan menjalankan exe anda
   sebagai proses anak. Contoh: [Servy](https://github.com/aelassas/servy) (sumber terbuka).
   Pembalut juga mengurus log stdout/stderr dengan rotasi, restart bila gagal, dan env var.
2. **Crate `windows-service`**: tulis integrasi API servis dalam aplikasi sendiri. Lebih
   banyak kod, tetapi tiada program tambahan.

Contoh dengan Servy 11.x (PowerShell sebagai Administrator; semak `servy-cli help install` untuk
versi anda):

```powershell
$name = 'portal'                                  # nama servis = akaun NT SERVICE\portal
$exe  = 'D:\apps\portal\portal.exe'
$dir  = Split-Path $exe
$logs = 'D:\logs\portal'
$cli  = 'C:\Program Files\Servy\servy-cli.exe'

New-Item -ItemType Directory -Force $logs | Out-Null
$env:SERVY_ENVIRONMENT_VARIABLES = 'APP_ENV=production;RUST_LOG=info;RUST_BACKTRACE=1'
& $cli install -n $name -p $exe --startupDir $dir `
  --description "Portal staf (Rust)" --startupType Automatic --startTimeout 60 --stopTimeout 30 `
  --stdout "$logs\stdout.log" --stderr "$logs\stderr.log" `
  --enableSizeRotation --rotationSize 10 --maxRotations 10 `
  --user "NT SERVICE\$name" -q
Remove-Item Env:SERVY_ENVIRONMENT_VARIABLES

# Akaun maya wujud sebaik servis dicipta: beri kebenaran MINIMUM sahaja
icacls $dir  /grant "NT SERVICE\${name}:(OI)(CI)RX"    # baca + laksana
icacls $logs /grant "NT SERVICE\${name}:(OI)(CI)M"     # tulis log
sc.exe start $name
sc.exe query $name
```

Perkara penting, tidak kira pembalut mana:

- **Akaun maya `NT SERVICE\<nama>`**, bukan LocalSystem atau Administrator. Kalau aplikasi
  diceroboh, penyerang hanya mendapat kebenaran akaun itu.
- **`--startupDir`** = direktori exe (Bab 2).
- **Stop timeout** lebih panjang daripada permintaan paling lama (graceful shutdown). Lalai
  Servy hanya 5 saat; contoh di atas menetapkan 30.
- **Rotasi log**, supaya cakera tidak penuh.
- Tutup `services.msc` sebelum memasang atau membuang servis: tetingkap itu memegang handle,
  dan servis yang dibuang boleh tersangkut sebagai "marked for deletion".

---

# BAB 4: Reverse Proxy dan TLS 🔐

Biasanya aplikasi Rust tidak menghadap internet terus. Reverse proxy (nginx, IIS, Caddy, atau
load balancer) menerima HTTPS, kemudian meneruskan permintaan ke aplikasi di `127.0.0.1`:

```text
Pelayar ──HTTPS:443──► reverse proxy ──HTTP──► 127.0.0.1:3000 (aplikasi Rust)
                       TLS, sijil, mampatan,
                       had saiz permintaan
```

```nginx
# Contoh nginx (tidak diuji dalam buku ini; sahkan dengan `nginx -t`)
server {
    listen 443 ssl;
    server_name portal.example.com;
    ssl_certificate     /etc/ssl/portal/fullchain.pem;
    ssl_certificate_key /etc/ssl/portal/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host              $host;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }
}
```

- **Bind `127.0.0.1`, bukan `0.0.0.0`**, bila proxy berada di mesin yang sama. Aplikasi tidak
  boleh dicapai terus dari rangkaian, jadi semua trafik melalui proxy.
- **IP klien.** Aplikasi melihat IP proxy. IP sebenar ada dalam `X-Forwarded-For`, tetapi
  header itu boleh dipalsukan oleh klien. Percayai hanya bila permintaan datang dari IP proxy
  anda sendiri (penting untuk rate limit: [Web Security › Rate Limiting](web_security.md#bahagian-8-rate-limiting--brute-force-)).
- **Cookie `Secure`** tetap berfungsi: pelayar bercakap HTTPS dengan proxy, walaupun proxy
  bercakap HTTP dengan aplikasi ([Session Management](session_management.md)).
- **Timeout proxy** lebih panjang daripada permintaan paling lama, atau pengguna menerima 504
  walaupun aplikasi masih bekerja.

---

# BAB 5: CI/CD 🔁

CI (*continuous integration*) menyemak setiap perubahan secara automatik. CD (*continuous
delivery*) menghasilkan artifact yang sedia di-deploy. Deploy ke production biasanya dicetuskan
oleh manusia (butang manual), bukan setiap push.

## GitHub Actions

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  semak:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: rustfmt, clippy
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --all --check
      - run: cargo clippy --all-targets --locked -- -D warnings
      - run: cargo test --locked

  bina:
    needs: semak
    strategy:
      matrix:
        include:
          - os: ubuntu-latest
            exe: portal
          - os: windows-latest
            exe: portal.exe
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: dtolnay/rust-toolchain@stable
      - uses: Swatinem/rust-cache@v2
      - run: cargo build --release --locked
      - name: Kumpul binari, static/ dan sha256
        shell: bash
        run: |
          mkdir dist
          cp "target/release/${{ matrix.exe }}" dist/
          cp -r static dist/
          cd dist && sha256sum "${{ matrix.exe }}" > "${{ matrix.exe }}.sha256"
      - uses: actions/upload-artifact@v4
        with:
          name: portal-${{ matrix.os }}-${{ github.sha }}
          path: dist/
```

YAML ini disahkan sintaksnya (PyYAML 6). Nombor versi action (`@v4`, `@v2`) betul semasa
penulisan; semak versi terkini sebelum digunakan.

| Langkah | Kenapa |
|---|---|
| `fmt --check` | Gaya seragam; tiada perbincangan format dalam semakan kod |
| `clippy -D warnings` | Amaran dianggap ralat, termasuk `unused_must_use` (future yang tidak di-`.await`) |
| `test --locked` | Ujian dengan versi crate yang sama tepat seperti production |
| Matriks OS | Binari Windows dibina di runner Windows, Linux di runner Linux |
| Nama artifact dengan `github.sha` | Setiap binari boleh dikesan ke commit yang tepat |
| `sha256` | Pelayan mengesahkan fail tidak rosak semasa dipindahkan |

Tambahan yang berguna: `cargo audit` atau `cargo deny` untuk kebergantungan yang ada kelemahan
keselamatan diketahui, dan `cargo sqlx prepare --check` kalau anda guna makro `sqlx`.

## GitLab CI

Langkah yang sama dalam `.gitlab-ci.yml`, dengan deploy manual:

```yaml
stages: [semak, bina, deploy]

semak:
  stage: semak
  image: rust:latest
  script:
    - rustup component add rustfmt clippy
    - cargo fmt --all --check
    - cargo clippy --all-targets --locked -- -D warnings
    - cargo test --locked

bina:
  stage: bina
  image: rust:latest
  script:
    - cargo build --release --locked
    - mkdir dist && cp target/release/portal dist/ && cp -r static dist/
    - cd dist && sha256sum portal > portal.sha256
  artifacts:
    paths: [dist/]
    expire_in: 30 days

deploy-production:
  stage: deploy
  when: manual          # butang "play": manusia memutuskan bila
  script:
    - echo "salin dist/ ke pelayan dan jalankan deploy.sh dengan sha256 daripada portal.sha256"
```

Imej `rust:latest` ialah Linux. Untuk binari Windows di GitLab, guna runner Windows sendiri.

---

# BAB 6: Urutan Deploy dan Rollback 🔄

Urutan yang selamat, sama di Linux dan Windows:

```text
1. Muat naik sebagai fail BARU (portal.new / portal.new.exe), bukan terus ke atas yang lama
2. Sahkan sha256 dengan nilai daripada CI
3. Sandaran: portal.bak-<tarikh-masa>
4. Henti servis dan TUNGGU proses lama benar-benar keluar
5. Tukar fail
6. Mula servis — sentiasa, walaupun langkah 4–5 gagal (finally)
7. GET http://127.0.0.1:<port>/sedia
8. Gagal? Henti, pulihkan sandaran, mula semula
9. Jangan sentuh config production di pelayan semasa deploy binari
```

## Linux

```bash
#!/usr/bin/env bash
# deploy.sh <sha256> — jalankan di pelayan Linux sebagai root (atau dengan sudo)
set -euo pipefail

SERVIS=portal
DIR=/opt/portal
BARU="$DIR/portal.new"          # dimuat naik dari artifact CI
PORT=3000
SHA256_DIJANGKA="${1:?beri sha256 daripada artifact CI}"
ts=$(date +%Y%m%d-%H%M%S)

# 1. Sahkan fail yang dimuat naik
echo "${SHA256_DIJANGKA}  ${BARU}" | sha256sum -c -

# 2. Sandaran
cp -p "$DIR/portal" "$DIR/portal.bak-$ts"

# 3. Tukar dengan mv (rename): proses lama terus memegang fail lamanya.
#    (cp terus ke atas binari yang sedang berjalan gagal: "Text file busy")
chmod 755 "$BARU"
mv -f "$BARU" "$DIR/portal"

# 4. Mula semula: systemd hantar SIGTERM, tunggu TimeoutStopSec, kemudian SIGKILL
systemctl restart "$SERVIS"

# 5. Uji kesihatan; gulung balik kalau gagal
sleep 3
if ! curl -fsS --max-time 10 "http://127.0.0.1:$PORT/sedia" >/dev/null; then
    echo "Health check gagal: gulung balik ke portal.bak-$ts" >&2
    cp -p "$DIR/portal.bak-$ts" "$DIR/portal.rollback"
    mv -f "$DIR/portal.rollback" "$DIR/portal"
    systemctl restart "$SERVIS"
    exit 1
fi
echo "Deploy OK"
```

Disahkan dengan `bash -n`. Tingkah laku `cp` vs `mv` diuji di Ubuntu (WSL): `cp` ke atas binari
yang sedang berjalan memberi `cp: cannot create regular file '/tmp/app': Text file busy`,
manakala `mv` berjaya dan proses lama terus berjalan.

## Windows

```powershell
# deploy.ps1 — jalankan di pelayan Windows dalam PowerShell sebagai Administrator
param(
    [string]$Servis = 'portal',
    [string]$Dir    = 'D:\apps\portal',
    [int]   $Port   = 3000,
    [Parameter(Mandatory)] [string]$Sha256    # daripada artifact CI
)
$ErrorActionPreference = 'Stop'
$exe  = Join-Path $Dir 'portal.exe'
$baru = Join-Path $Dir 'portal.new.exe'      # dimuat naik dari artifact CI
$bak  = "$exe.bak-$(Get-Date -Format 'yyyyMMdd-HHmmss')"

function Wait-ProsesKeluar([string]$Laluan, [int]$Saat = 60) {
    # sc.exe stop hanya MEMINTA servis berhenti; exe yang masih berjalan tidak boleh ditimpa
    $tamat = (Get-Date).AddSeconds($Saat)
    while (Get-Process | Where-Object { $_.Path -eq $Laluan }) {
        if ((Get-Date) -gt $tamat) { throw "Proses $Laluan tidak keluar dalam $Saat saat" }
        Start-Sleep -Milliseconds 500
    }
}

# 1. Sahkan fail yang dimuat naik
$hash = (Get-FileHash $baru -Algorithm SHA256).Hash
if ($hash -ne $Sha256.ToUpper()) { throw "sha256 tidak sepadan: $hash" }

# 2. Sandaran
Copy-Item $exe $bak

try {
    # 3. Henti, TUNGGU proses keluar, tukar
    sc.exe stop $Servis | Out-Null
    Wait-ProsesKeluar $exe
    Move-Item $baru $exe -Force
}
finally {
    # 4. Sentiasa mula semula, walaupun langkah 3 gagal
    sc.exe start $Servis | Out-Null
}

# 5. Uji kesihatan; gulung balik kalau gagal
Start-Sleep -Seconds 3
try {
    $r = Invoke-WebRequest "http://127.0.0.1:$Port/sedia" -UseBasicParsing -TimeoutSec 10
    "Deploy OK: HTTP $($r.StatusCode)"
}
catch {
    Write-Warning "Health check gagal: gulung balik ke $bak"
    sc.exe stop $Servis | Out-Null
    Wait-ProsesKeluar $exe
    Copy-Item $bak $exe -Force
    sc.exe start $Servis | Out-Null
    throw
}
```

Disahkan dengan parser PowerShell 7 dan Windows PowerShell 5.1 (tiada ralat sintaks).

**Kenapa tunggu proses keluar?** `sc.exe stop` memulangkan kawalan serta-merta; servis mungkin
masih menjalankan graceful shutdown. Di Windows, exe yang sedang berjalan tidak boleh ditimpa
atau dipadam (Ralat 2).

---

# BAB 7: Troubleshooting Production 🩺

Mula dari luar ke dalam, dan baca log **sebelum** mengubah apa-apa:

```text
1. Log aplikasi (journalctl -u portal / fail stderr pembalut)  ← kebanyakan jawapan di sini
2. Status servis (systemctl status / sc.exe query)
3. Uji dari pelayan sendiri: GET http://127.0.0.1:<port>/sihat dan /sedia
4. Proses dan port: siapa memegang port itu?
5. Baru kemudian: proxy, DNS, firewall
```

| Simptom | Punca biasa | Semak |
|---|---|---|
| Servis mula, kemudian berhenti serta-merta | Config/env hilang, fail tidak dijumpai (direktori kerja), port sudah diguna | Baris terakhir log stderr; aplikasi patut mencetak ralat config yang jelas ([Configuration Management](config_management.md)) |
| `os error 10048` (Windows) / `os error 98` (Linux) | Proses lama masih hidup, atau aplikasi lain di port itu | `netstat -ano \| findstr :3000` (Windows), `ss -ltnp \| grep 3000` (Linux) |
| Proxy memberi 502 | Aplikasi mati, atau port proxy ≠ port aplikasi | Uji `127.0.0.1:<port>` dari pelayan |
| Proxy memberi 504 | Permintaan lebih lama daripada `proxy_read_timeout` | Log aplikasi untuk permintaan lambat |
| `Permission denied` / `Access is denied` | Akaun servis tiada kebenaran pada folder log/data | `icacls <folder>` (Windows), `ls -l` + `ReadWritePaths` (Linux) |
| Panic tanpa jejak tindanan | `RUST_BACKTRACE` tidak ditetapkan dalam env servis | Tambah `RUST_BACKTRACE=1` pada config servis |
| Satu laluan sahaja: klien menerima sambungan terputus, laluan lain OK | Handler panic: Axum menutup sambungan itu, pelayan terus berjalan (dilihat dalam makmal) | Cari `panicked at` dalam log stderr; `tower_http::catch_panic::CatchPanicLayer` menukarnya kepada 500 |
| Lambat di production, laju di laptop | Build debug, atau pool DB terlalu kecil | `cargo build --release`; metrik pool |
| Pengguna terkeluar selepas setiap deploy | Sesi dalam `MemoryStore` | Store Redis ([Session Management](session_management.md)) |
| Masa dalam log/laporan salah 8 jam | Zon waktu: pelayan UTC, kod menganggap waktu tempatan | [DateTime & Timezone](datetime_timezone.md) |

Membaca panic dan jejak tindanan: [Debugging](debugging_guide.md#cargo-run-dengan-rust_backtrace).

---

# 🔬 Di Bawah Tabir: Apa Sebenarnya Berlaku

| Bila | Apa berlaku |
|---|---|
| **`systemctl stop`** | systemd menghantar `KillSignal` (SIGTERM), menunggu `TimeoutStopSec`, kemudian SIGKILL kepada semua proses dalam unit |
| **`sc.exe stop`** | SCM meminta servis berhenti dan **terus pulang**. Pembalut servis menghantar isyarat henti kepada exe anak (Servy: `CTRL_C_EVENT` atau `WM_CLOSE`), dan memaksanya tamat selepas stop timeout |
| **`with_graceful_shutdown`** | Bila future isyarat selesai, Axum berhenti `accept()` sambungan baru, menunggu sambungan sedia ada selesai, kemudian `serve` pulang |
| **Proses dibunuh** | Kernel menutup semua soket; klien yang sedang menunggu menerima `connection reset` |
| **Exe berjalan (Windows)** | Fail exe dipetakan ke memori dan dikunci: tidak boleh ditimpa atau dipadam, tetapi **boleh dinamakan semula** |
| **Binari berjalan (Linux)** | Proses memegang inode. `mv` fail baru menukar nama kepada inode baru; proses lama tidak terjejas. Menulis terus ke fail itu (`cp`) gagal dengan `Text file busy` |

Butiran yang patut anda tahu:

1. **Diuji di Windows 11:** dengan exe sedang berjalan, `Copy-Item` ke atasnya gagal ("being
   used by another process"), `Remove-Item` gagal ("Access ... is denied"), tetapi
   `Rename-Item` berjaya dan proses terus berjalan. Sesetengah skrip deploy menggunakan ini
   (namakan semula yang lama, letak yang baru, kemudian restart) untuk memendekkan masa henti.
2. **`abort()` tugas `axum::serve` tidak memutuskan sambungan sedia ada.** Setiap sambungan
   berjalan dalam tugasnya sendiri; dalam ujian, permintaan `/lambat` masih selesai selepas
   tugas `serve` di-abort. Yang memutuskannya ialah proses itu sendiri tamat (Ralat 3).
   Jangan jadikan `abort()` pengganti graceful shutdown.
3. **Port tidak dibebaskan serta-merta selepas proses lama keluar?** Port *listening* biasanya
   boleh diguna semula sebaik proses keluar. Kalau `AddrInUse` berterusan, ada proses lain
   memegangnya; semak dengan `netstat`/`ss`, jangan sekadar restart berulang kali.

---

# 🧪 Dari Salah ke Betul: 5 Masalah Deploy

Semua output di bawah ialah output sebenar di Windows 11 dengan rustc 1.100.1, kecuali yang
dinyatakan.

## Ralat 1: port sudah diguna (`AddrInUse`)

```rust
#[tokio::main]
async fn main() {
    let _pertama = tokio::net::TcpListener::bind("127.0.0.1:3000").await.unwrap();
    // Instans kedua (cth. servis lama belum berhenti) cuba port yang sama:
    let kedua = tokio::net::TcpListener::bind("127.0.0.1:3000").await;
    match kedua {
        Ok(_) => println!("berjaya (tidak dijangka)"),
        Err(e) => println!("Ralat: {e}\nkind = {:?}", e.kind()),
    }
}
```

```text
Ralat: Only one usage of each socket address (protocol/network address/port) is normally permitted. (os error 10048)
kind = AddrInUse
```

Di Linux, mesej yang sama ialah `Address already in use (os error 98)`.

**Betulkan:** tunggu proses lama benar-benar keluar sebelum memulakan yang baru (Bab 6), dan
semak siapa memegang port. Dalam kod, padankan `e.kind() == ErrorKind::AddrInUse` untuk mencetak
mesej yang jelas ("port 3000 sudah diguna; adakah instans lain masih berjalan?") sebelum keluar.

## Ralat 2: menimpa exe yang sedang berjalan (Windows)

```text
PS> Copy-Item portal.new.exe portal.exe -Force      # semasa portal.exe berjalan
The process cannot access the file '...\portal.exe' because it is being used by another process.

PS> Remove-Item portal.exe
Access to the path '...\portal.exe' is denied.

PS> Rename-Item portal.exe portal.old.exe
(berjaya; proses terus berjalan)
```

(Laluan penuh dipendekkan kepada `...`. Fail ujian bernama `app.exe` dan `app.new.exe`.)

**Betulkan:** henti servis, tunggu proses keluar, kemudian tukar (`deploy.ps1`, Bab 6).

## Ralat 3: dihentikan tanpa graceful shutdown — klien terputus

Pelayan tanpa `with_graceful_shutdown`, dijalankan sebagai proses berasingan:

```rust
use std::time::Duration;
use axum::{Router, routing::get};

#[tokio::main]
async fn main() {
    let app = Router::new().route("/lambat", get(|| async {
        tokio::time::sleep(Duration::from_millis(300)).await;
        "laporan siap"
    }));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    println!("{}", listener.local_addr().unwrap());
    axum::serve(listener, app).await.unwrap();
}
```

Program ujian lain menghantar `GET /lambat`, kemudian membunuh proses pelayan 50 ms kemudian
(seperti pengurus servis selepas stop timeout). Apa yang klien terima:

```text
klien: ralat: An existing connection was forcibly closed by the remote host. (os error 10054) (ConnectionReset)
```

**Betulkan:** `with_graceful_shutdown` (Bab 2 dan makmal), dan stop timeout yang lebih panjang
daripada permintaan paling lama.

## Ralat 4: health check yang menipu

```rust,noplayground
// ❌ Sentiasa 200, walaupun DB putus. Skrip deploy dan load balancer tertipu.
async fn sihat() -> &'static str { "OK" }
```

Skrip deploy dalam Bab 6 "berjaya", tetapi setiap permintaan sebenar gagal kerana DB tidak
dapat dihubungi. **Betulkan:** pisahkan `/sihat` (liveness) dan `/sedia` (readiness yang
menyemak DB), dan skrip deploy menyemak `/sedia` (makmal).

## Ralat 5: laluan relatif dalam servis

Dalam ujian Bab 2, program yang sama mencari `static/` berdasarkan direktori kerja: `true`
bila dijalankan dari direktori exe, `false` bila dijalankan dari direktori lain. Servis tidak
bermula di direktori exe secara lalai, jadi aplikasi yang lulus semua ujian di laptop
memberi 404 untuk semua CSS dan JS di pelayan.

**Betulkan:** `WorkingDirectory=` (systemd) atau `--startupDir` (pembalut Windows), dan laluan
aset daripada `current_exe()` atau config.

---

# ❓ Apa Jadi Kalau…?

| Kalau anda… | Apa berlaku | Lebih baik |
|---|---|---|
| …deploy build debug | Saiz dua kali ganda dalam ujian ini; jauh lebih perlahan untuk kod berat | `cargo build --release --locked` |
| …jalankan servis sebagai Administrator / root | Aplikasi yang diceroboh mendapat seluruh pelayan | Akaun khas (`User=`, `NT SERVICE\<nama>`) dengan kebenaran minimum |
| …bind `0.0.0.0` di belakang proxy | Aplikasi boleh dicapai terus, mengelak TLS dan had proxy | Bind `127.0.0.1` |
| …tiada sandaran sebelum deploy | Rollback bermaksud build semula versi lama dalam keadaan panik | `portal.bak-<masa>` setiap kali |
| …`sc.exe start` tidak dalam `finally` | Langkah tukar gagal → servis kekal berhenti | `try/finally` (Bab 6) |
| …menimpa `.env.production` pelayan semasa deploy | Config production digantikan config lain | Deploy binari sahaja; config diurus berasingan |
| …stop timeout lebih pendek daripada permintaan paling lama | Permintaan dipotong walaupun ada graceful shutdown | Timeout > permintaan paling lama |
| …tiada rotasi log | Cakera penuh; servis lain turut gagal | Rotasi ikut saiz (pembalut) atau journald |
| …deploy setiap push ke `main` terus ke production | Pepijat sampai ke pengguna sebelum sesiapa menyemak | Deploy manual (`when: manual`) selepas CI lulus |

---

# 🏗️ Makmal: Pelayan yang Berhenti dengan Sopan

> 🎯 **Objektif:** laksana `/sihat` (liveness), `/sedia` (readiness) dan graceful shutdown, dan
> buktikan bahawa permintaan yang sedang berjalan selesai sebelum pelayan berhenti. Pelayan
> sebenar dijalankan di `127.0.0.1` dengan port rawak, jadi tiada port tetap diperlukan.

```toml
[dependencies]
axum = "0.8"
tokio = { version = "1", features = ["full"] }
```

**Kod permulaan.** Klien ujian (`get_status`) dan `main` sudah lengkap. Program compile. Sehingga
`todo!()` diganti, langkah 2 dan 3 memberi `sambungan ditutup tanpa respons`: handler yang panic
hanya menutup sambungan itu, dan pelayan terus berjalan. Langkah 5 panic sehingga graceful
shutdown dipasang.

```rust
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

use axum::{Router, extract::State, http::StatusCode, routing::get};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::oneshot;

#[derive(Clone)]
struct AppState {
    db_ok: Arc<AtomicBool>, // dalam aplikasi sebenar: hasil `SELECT 1` ke pool DB
}

/// Liveness: proses hidup dan boleh menjawab.
async fn sihat() -> &'static str {
    "hidup"
}

/// Readiness: bersedia menerima trafik (kebergantungan OK).
async fn sedia(State(state): State<AppState>) -> (StatusCode, &'static str) {
    // Tugasan 1: 200 "sedia" kalau db_ok, selain itu 503 "DB tidak dapat dihubungi"
    let _ = (state.db_ok.load(Ordering::Relaxed), StatusCode::OK);
    todo!()
}

/// Permintaan yang mengambil masa (cth. laporan).
async fn lambat() -> &'static str {
    tokio::time::sleep(Duration::from_millis(300)).await;
    "laporan siap"
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/sihat", get(sihat))
        .route("/sedia", get(sedia))
        .route("/lambat", get(lambat))
        .with_state(state)
}

/// Klien HTTP minimum: hantar GET, pulangkan baris status (atau ralat).
async fn get_status(alamat: std::net::SocketAddr, laluan: &str) -> String {
    let mut s = match TcpStream::connect(alamat).await {
        Ok(s) => s,
        Err(e) => return format!("gagal sambung: {}", e.kind()),
    };
    let req = format!("GET {laluan} HTTP/1.1\r\nHost: ujian\r\nConnection: close\r\n\r\n");
    s.write_all(req.as_bytes()).await.unwrap();
    let mut buf = Vec::new();
    match s.read_to_end(&mut buf).await {
        Ok(0) => "sambungan ditutup tanpa respons".to_string(),
        Ok(_) => {
            let teks = String::from_utf8_lossy(&buf);
            let status = teks.lines().next().unwrap_or("").to_string();
            let badan = teks.split("\r\n\r\n").nth(1).unwrap_or("");
            format!("{status} | {badan}")
        }
        Err(e) => format!("ralat baca: {}", e.kind()),
    }
}

#[tokio::main]
async fn main() {
    let state = AppState { db_ok: Arc::new(AtomicBool::new(true)) };
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap(); // port rawak untuk ujian
    let alamat = listener.local_addr().unwrap();

    // Isyarat henti. Dalam production: Ctrl+C / SIGTERM daripada pengurus servis.
    let (henti_tx, henti_rx) = oneshot::channel::<()>();
    // Tugasan 2: pasang .with_graceful_shutdown(...) yang menunggu henti_rx, dan cetak
    // "[pelayan] isyarat henti diterima: tidak terima sambungan baru" bila ia tiba.
    drop(henti_rx); // buang baris ini bila memasang graceful shutdown
    let pelayan = tokio::spawn(axum::serve(listener, app(state.clone())).into_future());

    println!("1. /sihat  → {}", get_status(alamat, "/sihat").await);
    println!("2. /sedia  → {}", get_status(alamat, "/sedia").await);

    state.db_ok.store(false, Ordering::Relaxed); // DB "putus"
    println!("3. /sedia  → {}", get_status(alamat, "/sedia").await);
    println!("4. /sihat  → {}", get_status(alamat, "/sihat").await);

    // Permintaan panjang sedang berjalan bila isyarat henti dihantar
    let dalam_proses = tokio::spawn(async move { get_status(alamat, "/lambat").await });
    tokio::time::sleep(Duration::from_millis(50)).await;
    henti_tx.send(()).unwrap();

    println!("5. /lambat (sedang berjalan semasa henti) → {}", dalam_proses.await.unwrap());
    pelayan.await.unwrap().unwrap();
    println!("6. pelayan berhenti selepas permintaan selesai");
    println!("7. /sihat selepas henti → {}", get_status(alamat, "/sihat").await);
}
```

**Tugasan:**

1. `sedia`: pulangkan `(StatusCode::OK, "sedia")` atau
   `(StatusCode::SERVICE_UNAVAILABLE, "DB tidak dapat dihubungi")`.
2. Graceful shutdown: buang `drop(henti_rx);` dan bina `pelayan` dengan
   `.with_graceful_shutdown(async { henti_rx.await.ok(); println!(...); })` sebelum
   `.into_future()`.
3. **Fikir:** dalam kod permulaan, kenapa `henti_tx.send(())` panic?

**Output yang dijangka:**

```text
1. /sihat  → HTTP/1.1 200 OK | hidup
2. /sedia  → HTTP/1.1 200 OK | sedia
3. /sedia  → HTTP/1.1 503 Service Unavailable | DB tidak dapat dihubungi
4. /sihat  → HTTP/1.1 200 OK | hidup
[pelayan] isyarat henti diterima: tidak terima sambungan baru
5. /lambat (sedang berjalan semasa henti) → HTTP/1.1 200 OK | laporan siap
6. pelayan berhenti selepas permintaan selesai
7. /sihat selepas henti → gagal sambung: connection refused
```

<details>
<summary>💡 Petunjuk — into_future</summary>

`axum::serve(...)` dan `.with_graceful_shutdown(...)` memulangkan jenis yang melaksanakan
`IntoFuture`, bukan `Future`. `tokio::spawn` perlukan `Future`, sebab itu `.into_future()`
dipanggil di hujung.
</details>

<details>
<summary>✅ Penyelesaian</summary>

```rust,ignore
async fn sedia(State(state): State<AppState>) -> (StatusCode, &'static str) {
    if state.db_ok.load(Ordering::Relaxed) {
        (StatusCode::OK, "sedia")
    } else {
        (StatusCode::SERVICE_UNAVAILABLE, "DB tidak dapat dihubungi")
    }
}
```

Dan dalam `main`, ganti tiga baris Tugasan 2 dengan:

```rust,ignore
    let pelayan = tokio::spawn(
        axum::serve(listener, app(state.clone()))
            .with_graceful_shutdown(async {
                henti_rx.await.ok();
                println!("[pelayan] isyarat henti diterima: tidak terima sambungan baru");
            })
            .into_future(),
    );
```

**Jawapan Tugasan 3:** dalam kod permulaan, `drop(henti_rx)` membuang penerima, jadi `send`
memulangkan `Err` dan `unwrap()` panic. Dalam penyelesaian, penerima hidup di dalam future
shutdown sehingga isyarat tiba.

Perangkap yang ditemui semasa menulis makmal ini: versi awal kod permulaan menulis
`let _ = henti_rx;`. Itu **tidak** membuang penerima. `let _ = <pembolehubah>;` tidak memindah
nilai, jadi penerima kekal hidup sehingga hujung `main`; `send` berjaya, pelayan tanpa graceful
shutdown tidak pernah berhenti, dan program tergantung di langkah 6. Untuk membuang nilai
dengan sengaja, guna `drop(x)`.

**Kenapa begini:**

- `/sihat` tidak menyentuh DB, jadi pengurus servis tidak me-restart aplikasi hanya kerana DB
  putus; `/sedia` pula memberitahu load balancer dan skrip deploy supaya menunggu.
- `with_graceful_shutdown` berhenti menerima sambungan baru (langkah 7), tetapi menunggu
  `/lambat` selesai (langkah 5) sebelum `serve` pulang (langkah 6).
- Dalam production, gantikan `henti_rx` dengan `isyarat_henti()` daripada Bab 2.
</details>

## 🏆 Cabaran

1. **Isyarat sebenar.** Gantikan `oneshot` dengan `isyarat_henti()` (Bab 2), jalankan dengan
   `cargo run`, mulakan permintaan `/lambat` dengan pelayar atau `curl`, kemudian tekan Ctrl+C.
2. **Had masa henti.** Bungkus `pelayan.await` dengan `tokio::time::timeout(Duration::from_secs(10), …)`
   supaya permintaan yang tersangkut tidak menghalang shutdown selama-lamanya.
3. **Readiness sebenar.** Gantikan `AtomicBool` dengan `sqlx::query("SELECT 1")` ke pool DB,
   dengan timeout 2 saat.
4. **Pipeline.** Tambah `ci.yml` (Bab 5) pada projek makmal dan pastikan ia lulus di GitHub.

Cuba dahulu sebelum membuka jawapan. Setiap jawapan ialah satu cara, bukan satu-satunya cara.

<details><summary>Jawapan 1</summary>

Salin `isyarat_henti` daripada [Bab 2](#graceful-shutdown), dan ganti `tracing::info!` dengan `println!` kerana makmal ini tiada `tracing`. Panjangkan `/lambat` kepada 10 saat: 300 ms terlalu singkat untuk menekan Ctrl+C. Kemudian `main` menjadi pelayan biasa:

```rust,ignore
#[tokio::main]
async fn main() {
    let state = AppState { db_ok: Arc::new(AtomicBool::new(true)) };
    let listener = TcpListener::bind("127.0.0.1:3000").await.unwrap();
    println!("http://127.0.0.1:3000 (Ctrl+C untuk berhenti)");
    axum::serve(listener, app(state)).with_graceful_shutdown(isyarat_henti()).await.unwrap();
    println!("pelayan berhenti");
}
```

Mulakan `curl http://127.0.0.1:3000/lambat` dalam terminal kedua, dan tekan Ctrl+C dalam terminal pertama. Semasa ia menunggu, cuba `curl http://127.0.0.1:3000/sihat` dalam terminal ketiga:

```text
terminal 1: isyarat henti diterima; menyelesaikan permintaan yang sedang berjalan
terminal 3: curl: (7) Failed to connect to 127.0.0.1 …
terminal 2: laporan siap
terminal 1: pelayan berhenti
```

Sambungan baharu ditolak serta-merta. Permintaan lama tetap dijawab.

Tekan Ctrl+C **dua kali** semasa menunggu, dan hasilnya bergantung pada sistem. Kami mencuba kedua-duanya:

- **Windows:** proses mati serta-merta, dan `curl` mendapat `Connection was reset`.
- **Linux:** tiada apa-apa berlaku. Tokio mengambil alih isyarat itu selama-lamanya, jadi permintaan yang tersangkut boleh menahan pelayan tanpa had, sehingga pengurus servis membunuhnya.

Kedua-duanya bukan cara berhenti yang baik. Itulah sebab cabaran 2.

</details>

<details><summary>Jawapan 2</summary>

Di atas jawapan 1:

```rust,ignore
    let (henti_tx, henti_rx) = oneshot::channel::<()>();
    let pelayan = tokio::spawn(
        axum::serve(listener, app(state))
            .with_graceful_shutdown(async move {
                isyarat_henti().await;
                henti_tx.send(()).ok();
            })
            .into_future(),
    );

    henti_rx.await.ok(); // tiada had di sini: pelayan boleh hidup berbulan-bulan
    match tokio::time::timeout(Duration::from_secs(10), pelayan).await {
        Ok(hasil) => {
            hasil.unwrap().unwrap();
            println!("semua permintaan selesai");
        }
        Err(_) => println!("10 saat tamat: permintaan yang tinggal diputuskan"),
    }
```

**Jam mesti bermula pada isyarat, bukan pada permulaan.** Dalam makmal, `pelayan.await` berada selepas `henti_tx.send`, jadi `timeout` di situ sahaja sudah betul. Dalam pelayan sebenar, `timeout(10 s, pelayan)` tanpa `henti_rx` mematikan pelayan yang sihat sepuluh saat selepas ia bermula.

`timeout` tidak membunuh task itu. Ia hanya berhenti menunggu. Permintaan yang tinggal diputuskan kerana `main` tamat dan Tokio menutup runtime. Kerja dalam `spawn_blocking` ialah pengecualian: runtime menunggunya. Jika anda menggunakannya, akhiri cabang `Err` dengan `std::process::exit(1)`.

Pilih had yang lebih **pendek** daripada had pengurus servis (`TimeoutStopSec`, `--stopTimeout`). Lalai Servy ialah 5 saat, jadi 10 saat memerlukan `--stopTimeout` yang lebih panjang. Jika tidak, proses dibunuh dahulu, dan baris log itu tidak pernah ditulis.

</details>

<details><summary>Jawapan 3</summary>

`cargo add sqlx --features mysql,runtime-tokio`. `AppState` kini `pool: MySqlPool`, dan:

```rust,ignore
async fn sedia(State(state): State<AppState>) -> (StatusCode, &'static str) {
    let semak = sqlx::query("SELECT 1").execute(&state.pool);
    let sebab = match tokio::time::timeout(Duration::from_secs(2), semak).await {
        Ok(Ok(_)) => return (StatusCode::OK, "sedia"),
        Ok(Err(e)) => e.to_string(),
        Err(_) => "tiada jawapan dalam 2 saat".to_string(),
    };
    eprintln!("/sedia: {sebab}"); // butiran ke log, bukan kepada pemanggil
    (StatusCode::SERVICE_UNAVAILABLE, "DB tidak dapat dihubungi")
}
```

Buat pool dengan `connect_lazy`, supaya aplikasi boleh bermula walaupun DB belum hidup. `/sihat` memberi 200, `/sedia` memberi 503, dan ia pulih sendiri apabila DB kembali.

```rust,ignore
let pool = sqlx::mysql::MySqlPoolOptions::new().connect_lazy(&database_url).expect("URL DB");
```

`timeout` membungkus **kedua-dua** langkah: mengambil sambungan daripada pool, dan menjalankan query. Kami mengukur tiga keadaan:

| Keadaan | Tanpa `timeout` | Dengan `timeout` |
|---|---|---|
| pelayan DB tiada (sambungan ditolak) | 503 selepas 30 s | 503 selepas 2 s |
| semua sambungan sedang digunakan | 503 selepas 30 s | 503 selepas 2 s |
| pool sudah ditutup | 503 serta-merta | 503 serta-merta |

30 saat itu ialah `acquire_timeout` lalai sqlx. Load balancer biasanya berputus asa jauh lebih awal, dan permintaan semakan mula bertimbun.

Keadaan kedua mungkin mengejutkan: DB sihat, tetapi `/sedia` memberi 503. Itu jawapan yang betul. Instans yang tiada sambungan lagi tidak sepatutnya menerima lebih banyak trafik.

</details>

<details><summary>Jawapan 4</summary>

`ci.yml` itu ditulis untuk projek bernama `portal` yang mempunyai folder `static/`. Jalankan langkah yang sama di komputer anda dahulu:

```bash
cargo fmt --all            # tanpa --check: betulkan dahulu
cargo clippy --all-targets --locked -- -D warnings
cargo test --locked
cargo build --release --locked
```

Pada kod makmal, kami menemui empat perkara:

| Semak | Kenapa |
|---|---|
| `cargo fmt --all --check` **gagal** | baris panjang dalam makmal tidak mengikut rustfmt. `cargo fmt` sekali, kemudian commit |
| `cargo test` lulus dengan `running 0 tests` | hijau, tetapi tidak menguji apa-apa. Tambah ujian di bawah |
| `name = "portal"` dalam `Cargo.toml`, dan `static/` dengan sekurang-kurangnya satu fail | job `bina` menyalin `target/release/portal` dan `static`. Git tidak menyimpan folder kosong |
| `Cargo.lock` di-commit | `--locked` gagal tanpanya |

```rust,ignore
#[tokio::test]
async fn tidak_sedia_tanpa_db() {
    let state = AppState { db_ok: Arc::new(AtomicBool::new(false)) };
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let alamat = listener.local_addr().unwrap();
    tokio::spawn(axum::serve(listener, app(state)).into_future());
    assert!(get_status(alamat, "/sedia").await.contains("503"));
    assert!(get_status(alamat, "/sihat").await.contains("200")); // proses masih hidup
}
```

Kemudian push ke branch baharu, buka pull request, dan lihat tab **Actions**. Bahagian ini hanya boleh dilihat di GitHub, dan kami tidak menjalankannya di sini. Semak bahawa `semak` hijau, kedua-dua job `bina` hijau, dan setiap satu mempunyai artifact.

Akhir sekali, **rosakkan** sesuatu: tukar 503 kepada 200 dalam `sedia`, dan push. Pipeline yang tidak pernah anda lihat merah belum terbukti menjaga apa-apa.

</details>

---

# ✅ Semak Kefahaman

**1. Pilihan berganda.** DB production putus selama 5 minit. Endpoint mana yang patut memberi 503?

- A) `/sihat` sahaja  B) `/sedia` sahaja  C) Kedua-duanya  D) Tiada; kedua-duanya 200

<details><summary>Jawapan</summary>

**B.** Restart tidak membaiki DB, jadi liveness kekal 200. Readiness memberi 503 supaya trafik
dan deploy menunggu.
</details>

**2. Pilihan berganda.** Di Windows, `portal.exe` sedang berjalan. Operasi mana yang **berjaya**?

- A) `Copy-Item baru.exe portal.exe -Force`  B) `Remove-Item portal.exe`
- C) `Rename-Item portal.exe portal.old.exe`  D) Tiada

<details><summary>Jawapan</summary>

**C** (diuji di Windows 11). A gagal dengan "being used by another process", B dengan
"Access ... is denied".
</details>

**3. Ramal output.** Dalam makmal, kalau `with_graceful_shutdown` dipasang tetapi baris
`tokio::time::sleep(Duration::from_millis(50))` dibuang (isyarat henti dihantar sebelum
permintaan `/lambat` sempat sampai ke pelayan), apa kemungkinan hasil langkah 5?

<details><summary>Jawapan</summary>

Bergantung pada masa: kalau sambungan belum diterima bila pelayan berhenti `accept()`,
klien mendapat `connection refused` atau sambungan ditutup tanpa respons; kalau sudah diterima,
200. Graceful shutdown hanya melindungi permintaan yang **sudah** diterima. Sebab itu load
balancer patut berhenti menghantar trafik (readiness 503) sebelum proses diberi isyarat henti.
</details>

**4. Cari bug.** Skrip deploy ini kadang-kadang meninggalkan servis dalam keadaan berhenti.
Kenapa?

```powershell
sc.exe stop portal
Start-Sleep -Seconds 2
Move-Item portal.new.exe portal.exe -Force
sc.exe start portal
```

<details><summary>Jawapan</summary>

1. `sc.exe stop` tidak menunggu; 2 saat mungkin tidak cukup untuk graceful shutdown, jadi
   `Move-Item` gagal kerana exe masih berjalan.
2. Tanpa `$ErrorActionPreference = 'Stop'` dan `try/finally`, kegagalan itu tidak dikendalikan,
   dan tiada jaminan `sc.exe start` dijalankan selepas ralat yang menghentikan skrip.

Tunggu proses keluar (`Wait-ProsesKeluar`), dan letak `sc.exe start` dalam `finally`.
</details>

**5. Terangkan.** Kenapa aplikasi yang berjalan dengan betul bila dilancarkan dari terminal
gagal mencari `static/` bila dijalankan sebagai servis?

<details><summary>Jawapan</summary>

Laluan relatif dibaca berdasarkan direktori kerja proses. Dari terminal, anda biasanya berada
di folder projek; servis Windows bermula di `C:\Windows\System32` dan servis systemd di `/`
kecuali ditetapkan. Tetapkan direktori kerja dalam konfigurasi servis, dan bina laluan daripada
`current_exe()` atau config.
</details>

**6. Senario.** Pasukan anda mahu deploy automatik ke production setiap kali push ke `main`,
"supaya cepat". Apa yang patut ada sebelum itu dipertimbangkan?

<details><summary>Jawapan</summary>

CI yang menyemak fmt, clippy dan ujian; artifact dengan sha256 yang boleh dikesan ke commit;
health check readiness yang benar; rollback automatik bila health check gagal; dan graceful
shutdown supaya deploy tidak memutuskan pengguna. Walaupun semua ada, butang manual untuk
production ialah lalai yang lebih selamat untuk pasukan kecil.
</details>

---

# 📌 Intipati

- Deploy **build release** (`--release --locked`), dibina oleh CI pada OS yang sama dengan pelayan.
- Pisahkan **liveness** (`/sihat`, tiada kebergantungan) dan **readiness** (`/sedia`, semak DB).
- **Graceful shutdown** menyelesaikan permintaan yang sedang berjalan; tanpanya klien menerima
  `connection reset`. Stop timeout mesti lebih panjang daripada permintaan paling lama.
- Servis tidak bermula di direktori exe: tetapkan direktori kerja dan jangan bergantung pada
  laluan relatif.
- Jalankan sebagai **akaun khas** dengan kebenaran minimum (systemd `User=`, `NT SERVICE\<nama>`),
  log ke stdout/stderr dengan rotasi.
- Di belakang proxy: bind `127.0.0.1`, TLS di proxy, percayai `X-Forwarded-For` hanya daripada proxy.
- Urutan deploy: muat naik sebagai fail baru → sha256 → sandaran → henti dan **tunggu** →
  tukar → mula (dalam `finally`) → readiness → rollback bila gagal.
- Troubleshooting: log dahulu, kemudian status servis, kemudian `127.0.0.1` dari pelayan.

# 🔗 Sambung Pengetahuan

| Bab | Kaitan |
|---|---|
| [Configuration Management](config_management.md) | Env var servis, rahsia, gagal awal bila config tidak lengkap |
| [Audit Trail & Logging](audit_trail_logging.md) | `tracing`, format JSON, journald |
| [Async Rust Lanjutan](async_rust_guide.md) | Isyarat OS, pembatalan tugas, penutupan yang teratur |
| [Session Management](session_management.md) | Kenapa `MemoryStore` membuat pengguna terkeluar selepas deploy |
| [Web Security](web_security.md) | Rate limit di belakang proxy, header keselamatan |
| [Cargo](cargo.md) | Profil, cross-compile, workspace |
| [Struktur Aplikasi](struktur_aplikasi.md) | Senarai semak sebelum production |

---

# 📋 Rujukan Pantas — Deployment

```text
BUILD
  cargo build --release --locked          [profile.release] lto, codegen-units = 1, strip
  hantar: binari + static/ (kalau berubah)   jangan: target/, .env pembangun

APLIKASI
  /sihat  liveness, tiada kebergantungan      /sedia  readiness, semak DB (503 bila gagal)
  axum::serve(l, app).with_graceful_shutdown(isyarat_henti())
  laluan aset daripada current_exe() atau config     log ke stdout/stderr (tracing)
  env servis: RUST_LOG=info, RUST_BACKTRACE=1

SERVIS
  systemd: User=, WorkingDirectory=, EnvironmentFile=, Restart=on-failure,
           TimeoutStopSec=, ProtectSystem=strict + ReadWritePaths=
  Windows: pembalut (cth. Servy) atau crate windows-service; NT SERVICE\<nama>;
           --startupDir; stop timeout; rotasi log; icacls kebenaran minimum

DEPLOY
  portal.new → sha256 → portal.bak-<masa> → henti + TUNGGU → tukar → mula (finally)
  → GET 127.0.0.1:<port>/sedia → gagal? pulihkan sandaran
  Linux: mv (bukan cp) ke atas binari yang berjalan    Windows: exe berjalan dikunci (rename boleh)

TROUBLESHOOT
  log → status servis → 127.0.0.1 dari pelayan → port (netstat -ano / ss -ltnp) → proxy
  os error 10048 / 98 = port diguna    502 = aplikasi mati/port salah    504 = timeout proxy
```
