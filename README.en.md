<h1 align="center">🍅 Tomato Greenhouse Management System</h1>

<p align="center">
  🇨🇳 <a href="README.md"><b>中文</b></a> · 🇬🇧 <b>English</b>
</p>

<p align="center">
  A single-farm ERP for a <b>1-mu plastic greenhouse of tomatoes</b>: one ledger per crop batch — field work, environment, plant protection, fertigation, harvest, inventory, trials, labor and money, all in one database.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-WAL-003B57?logo=sqlite&logoColor=white">
  <img alt="Vue" src="https://img.shields.io/badge/Vue-3-42B883?logo=vue.js&logoColor=white">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green">
</p>

<p align="center">
  <a href="#-quick-start"><b>Quick start</b></a> ·
  <a href="#-screenshots"><b>Screenshots</b></a> ·
  <a href="#-feature-map"><b>Feature map</b></a> ·
  <a href="docs/device-ingest.md"><b>Sensors</b></a> ·
  <a href="#-tech-stack"><b>Tech stack</b></a>
</p>

![Dashboard](docs/screenshots/en/dashboard.webp)

> **Clone and run — demo data included.** On first start the app auto-loads a bundled demo database, so you can browse real, clickable pages immediately.

---

## ✨ Highlights

- **One ledger per crop batch**: income, expenses, field work, environment, plant protection, harvest, inventory and trials are all grouped by batch; accounting, full-cost and cash P&L are shown side by side.
- **More than bookkeeping**: growing-degree-day (GDD) growth prediction, 50 pests/diseases alerted from greenhouse temperature & humidity, an 85-product pesticide encyclopedia with a calculator, a 73-material / 32-formula fertilizer solver, TOMGRO / TOMSIM model labs, and Mendelian breeding prediction — agronomy baked into the ledger.
- **Single-file database**: SQLite + WAL, no ORM, no middleware. Backup = copy one directory; runs on a small server or an old PC.
- **Mobile first**: all 28 pages have mobile layouts; members can log work and photograph pests from a phone.
- **Security taken seriously**: Cookie sessions + CSRF double-submit, role & farm isolation, path-traversal hardening, atomic inventory deduction, site-level audit trail — guarded by 104 backend tests + 89 frontend tests.

---

## 🚀 Quick start

```bash
git clone https://github.com/chaolima3/tomato-erp.git && cd tomato-erp
./start.sh          # Linux / macOS: install deps → build frontend → 127.0.0.1:8000
       # or
start.bat           # Windows: same
```

Open <http://127.0.0.1:8000> and sign in with the demo accounts:

| Role | Username | Password |
|---|---|---|
| Site admin (owner) | `demo` | `demo1234` |
| Farm member (editor) | `demo_worker` | `demo1234` |

> The demo data is written only to local `backend/data/`, never to the template in the repo.
> For real use, delete `backend/data/tomato.db`, restart, then create a real admin with `create_admin.py`.

**Docker (recommended for production)**:

```bash
cp .env.example .env        # TOMATO_JWT_SECRET is required: openssl rand -hex 32
docker compose up -d --build
```

> Bound to `127.0.0.1` by default; use `--lan` for LAN access. The container runs as uid 10001,
> so run `sudo chown -R 10001:10001 ./data` on first deploy. Full deployment (Caddy automatic
> HTTPS / systemd / backups) in [`deploy/DEPLOY.md`](deploy/DEPLOY.md).

---

## 🖼️ Screenshots

| Dashboard | Expenses |
|---|---|
| ![](docs/screenshots/en/dashboard.webp) | ![](docs/screenshots/en/expenses.webp) |

| Greenhouse environment | Pest & disease alerts |
|---|---|
| ![](docs/screenshots/en/environment.webp) | ![](docs/screenshots/en/pests.webp) |

| Fertilizer recipes | Breeding workbench |
|---|---|
| ![](docs/screenshots/en/fertilizer.webp) | ![](docs/screenshots/en/breeding.webp) |

| Reports | Pesticide calculator |
|---|---|
| ![](docs/screenshots/en/reports.webp) | ![](docs/screenshots/en/spraycalc.webp) |

---

## 🧱 Tech stack

| Layer | Choice |
|---|---|
| Backend | **FastAPI** + **SQLite (WAL)**, pure Python, no ORM, no heavy dependencies |
| Frontend | **Vue 3** + **Vite 7** + **Element Plus** + **Pinia**; the backend serves `frontend/dist` directly |
| Deploy | Multi-stage Docker build (recommended) or bare-metal Caddy + systemd |
| Size | **28 pages / 43 tables / 27 generic CRUD resources**, `PRAGMA user_version = 4` |

---

## 📋 Feature map

> Detailed section-by-section description is in [the Chinese technical docs](README.md). Quick overview:

| Production | Operations |
|---|---|
| Dashboard · My day · This batch · Field tasks | Bookkeeping (expenses / income / credit / payments) |
| Shift scheduling · Greenhouse environment · Handover | Inventory (purchase / usage / moving weighted average cost) |
| Pest alerts + scouting + spraying + pre-harvest interval | Purchase lists · Reports · Yield forecast |
| Pesticide encyclopedia · Calculator · Fertigation · Fertilizer recipes | Market prices · Export/backup · Audit log |
| Breeding workbench · Model lab · Field trials · Plots/beds | |

---

## 🔌 Sensor integration

Any board that can make an HTTP POST can report: `POST /api/device/ingest` with an
`X-Device-Token` header; MQTT is also supported. Copy-paste examples for five boards,
the full field table and error codes are in [`docs/device-ingest.md`](docs/device-ingest.md).

---

## 🧪 Tests & checks

```bash
pip install -r backend/requirements-dev.lock
python -m pytest backend/tests -q          # 104 backend tests (isolated temp DB, never touches production)
npm --prefix frontend run test             # 89 frontend tests
npm run lint && npm run build              # ruff + eslint + vite build
```

CI (`.github/workflows/ci.yml`) runs backend ruff+pytest and frontend lint+build on every push / PR.

---

## 📄 License

Released under the [MIT License](LICENSE).
