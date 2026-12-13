<div align="center">
  <a href="https://seiun.io">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg" />
      <img alt="Seiun Kinagi — seiun@nebula" src="./assets/hero-dark.svg" width="100%" />
    </picture>
  </a>
</div>

<br />

Founder and lead developer of **[Team-Haruki](https://github.com/Team-Haruki)** and **[seiunx-dev](https://github.com/seiunx-dev)**.  
I design and operate open-source game infrastructure end-to-end: native **Rust** asset & codec libraries (with **PyO3 / NAPI-RS / WASM / C FFI** bindings), high-throughput **Rust / Go / free-threaded Python 3.14t** backends on multi-region **Docker + Ory + Garage S3** infrastructure, and interactive **TypeScript** browser runtimes (**Three.js**, **PixiJS / Live2D**, **Canvas 2D**).

---

### Ecosystem Architecture

```text
[ Game Packages & Upstream Protocols ]
        │  HTTP range reads · MessagePack / Avro · reverse-engineered specs
        ▼
[ Native Asset & Codec Pipelines ]
        │  unity-rs · cridecoder · sekai-apphash · Haruki-Sekai-Asset-Updater · Haruki-3D (exporter)
        ▼
[ Core Services & Compute Layer ]
        │  Haruki-Sekai-API · Haruki-Cloud · Haruki-Toolbox-Backend (Ory OAuth2/OIDC)
        │  Haruki-Event-Tracker · deck-service (Axum → C++ FFI) · Haruki-Drawing-API (Py 3.14t → Rust/Skia)
        ▼
[ Browser Runtimes, Web & Data Mirrors ]
           sekai-scenario-player (Live2D) · Haruki-3D (Three.js) · Haruki-Toolbox · image-edit-kit · 5-region master data
```

---

### Selected Open Source

#### General-Purpose Libraries & Tooling · [`@seiunx-dev`](https://github.com/seiunx-dev)

| Repository | Stack | Overview |
| --- | --- | --- |
| [`unity-rs`](https://github.com/seiunx-dev/unity-rs) | `Rust` `PyO3` `NAPI-RS` | Headless Unity asset reader, inspector & exporter replacing AssetStudio (core crate, CLI, Python, Node-API) |
| [`cridecoder`](https://github.com/seiunx-dev/cridecoder) | `Rust` `Python` | Pure Rust encoder/decoder for CRI Middleware formats (`ACB` / `AWB`, `HCA` audio, `USM` video) with Python bindings |
| [`http-proxy-lb`](https://github.com/seiunx-dev/http-proxy-lb) | `Rust` | High-availability HTTP relay proxy with weighted round-robin, latency-scored routing, priority failover, passive health checks & hot config reload |
| [`image-edit-kit`](https://github.com/seiunx-dev/image-edit-kit) | `TypeScript` `Canvas 2D` | Zero-dependency, non-destructive browser image editor built around replayable geometry, tone, mosaic & annotation ops |
| [`ci-templates`](https://github.com/seiunx-dev/ci-templates) | `GitHub Actions` | 14 reusable `workflow_call` CI/release/Docker workflows + 7 composite actions shared across `Team-Haruki` and `seiunx-dev` |

#### Project SEKAI Infrastructure & Services · [`@Team-Haruki`](https://github.com/Team-Haruki)

| Repository | Stack | Overview |
| --- | --- | --- |
| [`Haruki-Sekai-API`](https://github.com/Team-Haruki/Haruki-Sekai-API) | `Rust` | High-performance multi-region third-party API proxy for Project SEKAI (rewritten in Rust) |
| [`Haruki-Sekai-Asset-Updater`](https://github.com/Team-Haruki/Haruki-Sekai-Asset-Updater) | `Rust` | High-performance game asset extractor & HTTP job exporter (rewritten in Rust) |
| [`Haruki-Toolbox-Backend`](https://github.com/Team-Haruki/Haruki-Toolbox-Backend) · [`Frontend`](https://github.com/Team-Haruki/Haruki-Toolbox) | `Go` `Ory` `Vue 3` `Bun` | User data platform & web portal backed by PostgreSQL, Redis, Ory Kratos / Hydra / Oathkeeper (OAuth2 / OIDC), and webhooks |
| [`Haruki-Cloud`](https://github.com/Team-Haruki/Haruki-Cloud) | `Go` | Core backend powering HarukiBot services and multi-platform IM integrations ([Docs](https://neo.haruki.seiunx.com)) |
| [`Haruki-Drawing-API`](https://github.com/Team-Haruki/Haruki-Drawing-API) | `Python 3.14t` `Rust` `Skia` | High-throughput image rendering service on free-threaded (no-GIL) CPython 3.14t with a native Rust + Skia renderer |
| [`Haruki-Event-Tracker`](https://github.com/Team-Haruki/Haruki-Event-Tracker) | `Rust` | Real-time ranking tracker & query API supporting PostgreSQL / MySQL / SQLite and Redis |
| [`deck-service`](https://github.com/Team-Haruki/deck-service) · [`sekai-deck-recommend-cpp`](https://github.com/Team-Haruki/sekai-deck-recommend-cpp) | `Rust` `Axum` `C++` `FFI` `WASM` | Async Rust/Axum HTTP service bridging via C FFI to a C++ deck recommendation engine (also targeting Python & WebAssembly) |
| [`pjsekai-scores-rs`](https://github.com/Team-Haruki/pjsekai-scores-rs) | `Rust` `Python` `WASM` | `.sus` & custom JSON chart parser with direct SVG / PNG / JPEG rendering and Python / WASM bindings |
| [`sekai-apphash`](https://github.com/Team-Haruki/sekai-apphash) | `Rust` | Extracts app identity & `PlayerSettingConfig` across 5 regions from ~500 MB XAPKs in 2–10 MB via HTTP range reads + `unity-rs` |
| [`Haruki-Nuverse-StructTool`](https://github.com/Team-Haruki/Haruki-Nuverse-StructTool) | `Go` `Avro` `MsgPack` | Restores stripped MessagePack structures for Nuverse regions via custom Avro schemas |

#### Browser Runtimes & Media Pipelines · [`@Team-Haruki`](https://github.com/Team-Haruki)

| Repository | Stack | Overview |
| --- | --- | --- |
| [`sekai-scenario-player`](https://github.com/Team-Haruki/sekai-scenario-player) | `TypeScript` `PixiJS` `Live2D` `Vue` | Embeddable browser replica of the in-game story player reverse-engineered from game binaries ([Live Demo](https://team-haruki.github.io/sekai-scenario-player/)) |
| [`Haruki-3D`](https://github.com/Team-Haruki/Haruki-3D) | `C# (.NET 9)` `TypeScript` `Three.js` | Monorepo pairing an offline Unity AssetBundle exporter (`.msgpack.br`) with a Three.js costume engine and cross-language contract round-trip tests |

> Also maintaining real-time master data mirrors across 5 regions ([`JP`](https://github.com/Team-Haruki/haruki-sekai-master) · [`SC`](https://github.com/Team-Haruki/haruki-sekai-sc-master) · [`TC`](https://github.com/Team-Haruki/haruki-sekai-tc-master) · [`EN`](https://github.com/Team-Haruki/haruki-sekai-en-master) · [`KR`](https://github.com/Team-Haruki/haruki-sekai-kr-master)) and [`sekai-chart-hash`](https://github.com/Team-Haruki/sekai-chart-hash).

---

### Engineering Stack

| Layer | Technologies |
| --- | --- |
| **Systems & Native** | `Rust` · `PyO3` · `NAPI-RS` · `C FFI` · `WebAssembly` · `Skia` · `C# (.NET 9)` · `C++` |
| **Backend & Data** | `Go` · `Rust (Axum)` · `Python 3.14t (no-GIL)` · `PostgreSQL (WAL / Standby)` · `Redis` · `MessagePack / Avro` |
| **Web & Media Runtimes** | `TypeScript` · `Vue 3` · `Bun` · `Three.js` · `PixiJS` · `Live2D` · `Canvas 2D` · `Tailwind CSS` |
| **Infrastructure & Ops** | `Docker Compose` · `Caddy` · `Tailscale / WireGuard` · `Garage (S3)` · `Ory (Kratos / Hydra / Oathkeeper)` · `GitHub Actions` · `Uptime Kuma` |
| **Reverse Eng. & Formats** | `Unity AssetBundle` · `CRI Middleware (ACB / AWB / HCA / USM)` · `HTTP Range Parsing` |

---

### Telemetry & Releases

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/stats-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/stats-light.svg" />
    <img alt="GitHub telemetry and recent public releases" src="./assets/stats-dark.svg" width="100%" />
  </picture>
</div>

---

### Ecosystem & Upstream

- Core Rust libraries (`cridecoder`, `pjsekai-scores-rs`) adopted upstream in [`Sekai-World/sekai-assets-updater`](https://github.com/Sekai-World/sekai-assets-updater).
- Contributed features and tooling fixes to [`aelurum/AssetStudioMod`](https://github.com/aelurum/AssetStudioMod), [`Sekai-World/sekai-apphash-updater`](https://github.com/Sekai-World/sekai-apphash-updater), and [`NeuraXmy/sekai-deck-recommend-cpp`](https://github.com/NeuraXmy/sekai-deck-recommend-cpp).

---

<div align="center">
  <a href="https://seiun.io">Website</a> ·
  <a href="https://github.com/Team-Haruki">Team-Haruki</a> ·
  <a href="https://github.com/seiunx-dev">seiunx-dev</a> ·
  <a href="https://discord.com/users/seiun_kinagi">Discord</a> ·
  <a href="https://space.bilibili.com/12654527">Bilibili</a> ·
  <a href="mailto:seiun@seiun.io">seiun@seiun.io</a>
</div>
