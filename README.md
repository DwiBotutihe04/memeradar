# MemeRadar — agen riset meme-coin Bahasa Indonesia

Tanya apa aja soal koin, dijawab pakai data live CoinMarketCap — plus radar
momentum harian gaya "yang Anda lewatkan hari ini di dunia memecoin".

Dibangun untuk **Build with CMC: API Hackathon Round 2** (DoraHacks ×
CoinMarketCap), track **AI Agents and Automation**.

## Fitur

1. **Tanya-jawab live** — `quote GANG` → harga, gerak 1j/24j/7h, volume,
   market cap, peringkat, dijelaskan Bahasa Indonesia. Angka selalu dari
   API; lapisan penjelasan (Groq `gpt-oss-120b`, opsional) hanya menulis
   ulang fakta, tidak pernah mengarang angka.
2. **Momentum scan / digest harian** — top gainers + trending, diurutkan
   skor momentum transparan (gerak 24j + 1j + heat volume/market-cap).
3. **Alert watchlist** — simpan watchlist lokal, alert kalau gerak 24 jam
   menembus ambang (default 30%).
4. **Jujur soal data** — koin yang tidak ada di CMC dijawab "tidak
   terdaftar di CMC", bukan dikarang.

## Endpoint CMC yang dipakai

| Endpoint | Buat apa | Tier |
|---|---|---|
| `GET /v1/cryptocurrency/map` | simbol → CMC ID | Basic+ |
| `GET /v3/cryptocurrency/quotes/latest` | harga, volume, % 1j/24j/7h | Basic+ |
| `GET /v3/cryptocurrency/listings/latest` | ranking + fallback momentum | Basic+ |
| `GET /v1/cryptocurrency/trending/gainers-losers` | top gainers/losers | Startup+ |
| `GET /v1/cryptocurrency/trending/latest` | koin trending | Startup+ |
| `GET /v1/cryptocurrency/listings/new` | koin baru listing | Startup+ |

Endpoint Startup otomatis jatuh ke fallback Basic (sort listings) kalau key
masih Basic — agent tetap jalan, digest-nya ditandai apa adanya.

## Jalanin

```bash
cp .env.example .env   # isi CMC_API_KEY (jangan pernah commit .env)
python3 main.py quote BTC
python3 main.py digest
python3 main.py watch
python3 main.py --mock digest   # tanpa key: data rekaman
python3 tests/test_scorer.py
```

Respons API di-cache 60 detik per endpoint untuk menghemat kredit dan
menghormati rate limit. Hanya data *latest* yang dipakai (historical
quotes butuh plan berbayar).

## Catatan jujur

- Tier Startup gratis dari event berakhir saat event tutup; setelah itu
  fitur trending/gainers kembali ke fallback Basic dan mode mock tetap jalan.
- Meme kecil yang cuma ada di DEX sering belum terdaftar di CMC core —
  agent menjawab apa adanya, tidak mengarang harga.
- Skor momentum adalah alat urut sederhana, bukan saran investasi.
