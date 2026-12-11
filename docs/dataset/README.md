# Dataset iklan judi untuk AI adblocker

Pipeline ini menyusun, memvalidasi, membagi dan mengaudit dataset berlabel untuk tiga sinyal:
gambar/banner, teks/DOM, dan hostname. Semuanya Python standar (3.10+), tanpa dependensi tambahan.

Batas yang dijaga kode:

- Tidak ada modul yang mengunjungi domain kandidat. Hanya `fetch` yang memakai jaringan, dan hanya ke
  `raw.githubusercontent.com` dengan commit 40 karakter yang dipin, tanpa mengikuti redirect, dengan batas
  ukuran dan checksum SHA-256.
- Entri blocklist hanya kandidat: validator menolak `gambling_ad=true` atau status `verified` bila buktinya
  `filter_candidate` atau `ocr`.
- Teks dibersihkan dari email, nomor telepon, handle, token dan tautan aktif (diganti `[link:host]`).
- Fixture memakai merek fiktif dan host `.invalid`; gambar digambar sendiri.

## Perintah

```bash
# Unduh daftar yang dipin (ke data/raw, tidak di-commit) dan perbarui dataset/sources.lock.json
python -m adblock_dataset fetch

# Ubah satu daftar menjadi rekaman kandidat tanpa label
python -m adblock_dataset import-candidates --source hagezi-gambling-mini \
  --file data/raw/hagezi-gambling-mini/<commit>/gambling.mini-onlydomains.txt \
  --out data/candidates/hagezi-gambling-mini.jsonl \
  --expect-sha256 <sha256 dari sources.lock.json>

# Hanya domain Indonesia (.id, .co.id, .my.id, ...)
python -m adblock_dataset import-candidates --source hagezi-gambling-full \
  --file data/raw/hagezi-gambling-full/<commit>/gambling-onlydomains.txt \
  --out data/candidates/hagezi-gambling-full.id.jsonl --tld id

# Fixture sintetis (sudah ada di dataset/fixtures)
python -m adblock_dataset fixtures --out dataset/fixtures

# Validasi, audit, split dan evaluasi
python -m adblock_dataset validate dataset/fixtures/records.jsonl --base-dir dataset/fixtures
python -m adblock_dataset audit dataset/fixtures/records.jsonl --base-dir dataset/fixtures --with-split
python -m adblock_dataset split dataset/fixtures/records.jsonl --out data/splits
python -m adblock_dataset evaluate dataset/fixtures/records.jsonl --max-protected-fpr 0
python -m adblock_dataset evaluate data/gold.jsonl --predictions data/model-predictions.jsonl

# Tes
python -m unittest discover -s tests -t .
```

## Rekaman

Field wajib sama dengan panduan: `sample_id`, `source_name`, `source_url`, `source_version`, `collected_at`,
`asset_path`, `page_text`, `hostname`, `ad_candidate`, `gambling_ad`, `label_status`, `label_evidence`,
`bbox`, `split_group`, `license`, `notes`.

Field tambahan (opsional):

| Field | Isi |
|---|---|
| `label` | `non_ad`, `non_gambling_ad`, `gambling_ad`, `uncertain`, atau `null` untuk kandidat |
| `language` | Tag bahasa, mis. `id`, `en` |
| `content_type` | `gambling_ad`, `affiliate_link`, `operator_page`, `news`, `education`, `support`, `discussion`, `other_ad`, `other`, `unknown` |
| `source_kind` | `filter_list`, `dns_blocklist`, `licensed_dataset`, `synthetic_fixture`, `manual_capture` |
| `source_sha256` | Checksum berkas sumber |
| `label_reason` | Alasan label (wajib untuk label hasil tinjauan) |
| `annotations` | `[{"annotator": "...", "label": "..."}]` |
| `transforms` | Langkah preprocessing yang dijalankan |
| `image_size` | `[lebar, tinggi]` aset, untuk cek bbox |

Aturan label yang dicek validator:

- `gambling_ad` → `ad_candidate=true`, `gambling_ad=true`, `label_status=verified`.
- `non_gambling_ad` → `true` / `false` / `verified`; `non_ad` → `false` / `false` / `verified`.
- `uncertain` → `gambling_ad=null`; status boleh `unverified` atau `disputed`.
- Kandidat tanpa label harus `gambling_ad=null` dan tidak boleh `verified`.
- `news`, `education`, `support`, `discussion` tidak boleh berlabel `gambling_ad`.
- `double_review` butuh dua anotator berbeda; perbedaan pendapat otomatis jadi `uncertain` + `disputed`
  (`adblock_dataset.agreement.apply_annotations`).

## Split

`split_group` berisi domain (`domain:contoh.co.id`, memakai eTLD+1 sederhana), kampanye (`campaign:...`) atau
situs. Rekaman dengan teks identik setelah normalisasi digabung ke satu grup walau domainnya berbeda.
Satu grup selalu masuk satu split. `uncertain` dan kandidat tanpa label masuk `excluded`, tidak ikut
training utama.

## Evaluasi false positive

`evaluate` menghitung precision/recall per bahasa, per sumber dan per jenis konten, plus tingkat blokir
pada konten yang dilindungi (berita, edukasi, layanan dukungan, diskusi). Opsi `--max-protected-fpr`
membuat perintah gagal bila batas terlampaui, dan CI memakainya.

Baseline kata kunci di `adblock_dataset/baseline.py` hanya untuk menguji pipeline. Pada 61 fixture
(45 berbahasa Indonesia), mode `naive` memblokir 18 dari 18 konten dilindungi, mode `promo` 0 dari 18
dengan precision 0,94 dan recall 0,81. Yang terlewat adalah promosi dengan ejaan samaran ("S-L-O-T g4c0r",
"J*d1") dan promosi yang tidak menyebut kata judi sama sekali; yang salah blokir adalah iklan bengkel
dengan kata "slot servis". Angka ini dari fixture buatan sendiri, jadi bukan ukuran akurasi nyata.

## Checklist sebelum training

| Checklist panduan | Dicek oleh |
|---|---|
| Sumber dan lisensi tercatat | Field wajib `source_*`, `license`; `sources.json` + `sources.lock.json` |
| Kandidat blocklist bukan label positif | Validator + audit `blocklist_only_positive` |
| Ada negatif iklan non-judi dan non-iklan | Fixture; audit `missing_classes` |
| Label punya bukti dan status | `label_evidence`, `label_status`, `label_reason` |
| Data pribadi, token, parameter dihapus | `sanitize_text`; validator dan audit `personal_data` |
| Split per domain/kampanye | `split.assign_splits` + `leakage` |
| `uncertain` di luar training utama | `excluded` di split |
| Evaluasi false positive berita/edukasi | `evaluate --max-protected-fpr` |

Riset sumber ada di [RESEARCH.md](RESEARCH.md).
