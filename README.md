# MemeRadar — Indonesian meme-coin research agent

MemeRadar is a Bahasa Indonesia meme-coin research agent powered by live
CoinMarketCap data. It closes a simple agent loop: a user asks about a coin,
MemeRadar resolves the symbol and fetches live CMC market data, explains the
facts in plain Indonesian, rolls the strongest movers into a daily momentum
digest, and keeps watching a local watchlist for threshold-breaking moves.
Every number comes from the CMC API; the optional language layer only rewrites
facts and never invents prices.

Built for **Build with CMC: API Hackathon Round 2** (DoraHacks ×
CoinMarketCap), track **AI Agents and Automation**.

- Demo video: https://youtu.be/dEwNp0prRio
- DoraHacks BUIDL: https://dorahacks.io/build/52958
- Real API evidence: [`docs/sample-api-response.json`](docs/sample-api-response.json)

## Features

1. **Live quote Q&A** — `quote PEPE` returns price, 1h/24h/7d moves, 24h
   volume, market cap, and CMC rank, explained in Indonesian. Unlisted coins
   are answered honestly as not listed on CMC; listed coins without price data
   say so instead of fabricating a number.
2. **Momentum digest** — combines top gainers/losers with trending coins and
   ranks them with a transparent momentum score (24h move + 1h move + capped
   volume/market-cap heat), presented as “what you missed today in memecoins.”
3. **Watchlist alerts** — checks a local JSON watchlist against live quotes and
   alerts when the absolute 24h move crosses the configured threshold
   (default 30%). The code fallback watchlist is `GANG`, `BANANAS31`, and
   `STONKS`; this repository’s demo `watchlist.json` tracks `BANANAS31`,
   `RITUAL`, and `GANG` at a 30% threshold.
4. **Tier-aware degradation** — Startup-tier endpoints are used when available;
   on a Basic key the digest falls back to listings-based sorting and labels
   the result honestly. Responses are cached for 60 seconds.

## Screenshots

Terminal screenshots rendered from real live runs on 2 Dec 2026 (WITA evening,
Startup tier):

![Live quote Q&A for PEPE and BANANAS31](docs/screenshots/quote-qa.png)

*Live quote Q&A: PEPE and BANANAS31 answered from CMC data.*

![Momentum digest](docs/screenshots/digest.png)

*Momentum digest: top movers ranked by the transparent momentum score.*

![Watchlist alert for RITUAL](docs/screenshots/watchlist-alert.png)

*Watchlist alert: RITUAL crossed the 30% 24h threshold.*

## CoinMarketCap endpoints used

| Endpoint | Purpose | Tier |
|---|---|---|
| `GET /v1/cryptocurrency/map` | Resolve symbol/name to a CMC ID | Basic+ |
| `GET /v3/cryptocurrency/quotes/latest` | Price, volume, market cap, 1h/24h/7d changes | Basic+ |
| `GET /v3/cryptocurrency/listings/latest` | Rankings and Basic-tier momentum fallback | Basic+ |
| `GET /v1/cryptocurrency/trending/gainers-losers` | Top 24h gainers/losers for the digest | Startup+ |
| `GET /v1/cryptocurrency/trending/latest` | Trending coins for the digest | Startup+ |
| `GET /v1/cryptocurrency/listings/new` | Newly listed coins | Startup+ |

## Run it

Requirements: Python 3.10+. The application and tests use only the Python
standard library (plus this repository’s local modules); there are no pip
dependencies to install.

```bash
cp .env.example .env   # set CMC_API_KEY; never commit .env
python3 main.py quote PEPE
python3 main.py digest
python3 main.py watch
python3 main.py --mock digest   # recorded data, no API key needed
```

`GROQ_API_KEY` is optional. Without it, MemeRadar uses its deterministic
Indonesian template; with it, Groq `gpt-oss-120b` may rewrite the same facts
into friendlier Indonesian.

## Tests

```bash
python3 tests/test_scorer.py
python3 tests/test_client_explainer.py
```

The suite covers momentum ordering and alert thresholds, v3 list-shaped
`data`/`quote` parsing using the real response in
[`docs/sample-api-response.json`](docs/sample-api-response.json), `/map`
unknown-symbol handling, and explainer None-safety for listed tokens with no
price data.

## What the CMC API made possible — and what got in the way

The API made the whole loop practical: `/map` turns a casual symbol into a
stable CMC ID, v3 quotes provide every metric the explanation needs in one
call, and the gainers/trending endpoints give the digest a real momentum
signal instead of a static list. The friction was mostly shape and tier
handling: v3 returns `data` and `quote` as lists and reports `error_code` as
the string `"0"`; `/map` rejects unknown symbols with an invalid-value error
rather than an empty result; and trending endpoints are Startup-tier, so the
agent needs a clearly labelled Basic fallback. Small DEX-only memes may also
be absent from CMC or listed without price data — MemeRadar treats both as
honest “no live data” cases rather than filling gaps with invented numbers.

---

## Bahasa Indonesia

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
python3 tests/test_client_explainer.py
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
