<div align="center">
  <a href="https://seiun.io">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.svg" />
      <img alt="星雲希凪 · Seiun Kinagi — Founder of Seiunx Network and Haruki Dev Team" src="./assets/hero-dark.svg" width="100%" />
    </picture>
  </a>
</div>

<br />

**星雲希凪 · Seiun Kinagi** — university student in Guangzhou studying outside computer science. I started by renting VPSes and putting websites online; these days I build community open-source tools for Project SEKAI players and open up the underlying asset, rendering, and data tooling for other developers.

I founded **[Seiunx Network](https://github.com/seiunx-dev)** and **[Haruki Dev Team](https://github.com/Team-Haruki)**. I lead product direction and most of Haruki's system design, and work with teammates on releases and day-to-day operations. I rely heavily on **Claude Code** and **OpenAI Codex** for implementation, testing, debugging, and operations — I set the constraints and trade-offs, decide what ships, and watch how the services behave in production.

<details>
<summary>中文简介</summary>

<br />

我是**星雲希凪（Seiun Kinagi）**，在广州读大学，所学专业与计算机无关。最早从折腾 VPS 和搭网站起步，后来创办了兴趣组织 **Seiunx Network** 和旗下的 **Haruki Dev Team**，和团队一起为 Project SEKAI 社区维护网页工具、Bot 和面向开发者的开源基础库。

我负责产品方向和大部分系统架构设计，日常大量使用 **Claude Code** 与 **OpenAI Codex** 协作完成代码实现、测试、性能排查和部署运维。能独立编写的语言以 **Python** 为主，也会写一些 Go 和 Vue；Rust 服务与底层库主要在 AI 辅助和团队协作下推进。

</details>

### What we build

- **[Haruki Toolbox](https://github.com/Team-Haruki/Haruki-Toolbox)** ([Backend](https://github.com/Team-Haruki/Haruki-Toolbox-Backend)) & **[HarukiBot](https://neo.haruki.seiunx.com)** ([Cloud](https://github.com/Team-Haruki/Haruki-Cloud)) — web tools and chat commands for event rankings, cards, team planning, and synced music playlists ([frontend #237](https://github.com/Team-Haruki/Haruki-Toolbox/pull/237), [backend #200](https://github.com/Team-Haruki/Haruki-Toolbox-Backend/pull/200)), plus browser viewers for 3D costumes ([Haruki-3D](https://github.com/Team-Haruki/Haruki-3D)) and Live2D stories ([live demo](https://team-haruki.github.io/sekai-scenario-player/)).
- **[Event Tracker](https://github.com/Team-Haruki/Haruki-Event-Tracker)** & **[Drawing API](https://github.com/Team-Haruki/Haruki-Drawing-API)** — track how event rankings evolve and render shareable profile, card, and chart images.
- **[unity-rs](https://github.com/seiunx-dev/unity-rs)** & **[cridecoder](https://github.com/seiunx-dev/cridecoder)** — Rust libraries for reading Unity assets (CLI, Python via PyO3, Node-API) and decoding CRI audio/video (`ACB` / `AWB` / `HCA` / `USM`), wired directly into our [asset pipeline](https://github.com/Team-Haruki/Haruki-Sekai-Asset-Updater).
- **Shared developer tooling** — multi-region [Haruki Sekai API](https://github.com/Team-Haruki/Haruki-Sekai-API), [pjsekai-scores-rs](https://github.com/Team-Haruki/pjsekai-scores-rs) (SUS charts with Python & WASM), [deck-service](https://github.com/Team-Haruki/deck-service) (building on community C++ deck-recommendation work), and [ci-templates](https://github.com/seiunx-dev/ci-templates) shared across our repositories.

### Why I check CPU even when a server looks idle

During a busy event, I noticed server CPU climbing well above its usual baseline even though plenty of capacity remained. I asked Claude to help investigate why serving already-cached ranking history was still expensive.

Even on a cache hit, the service was decoding and re-encoding thousands of rows while hitting memory allocator lock contention. After reusing cached JSON arrays and tuning memory allocation, CPU time per request fell from **84 ms to 11.8 ms** (~86% less CPU) in the [hot-cache benchmark](https://github.com/Team-Haruki/Haruki-Event-Tracker/pull/82) (8-CPU isolated benchmark at concurrency 16).

### Languages & community footprint

- **What I write on my own**: **Python** is the language I'm most comfortable writing independently; I also write some **Go** and **Vue**. I work on our Rust services and native bindings with substantial help from AI agents and teammates.
- **Inside our projects**: Rust (`Tokio`, `Axum`, `Skia`, `PyO3`, `NAPI-RS`, `WASM`) for asset pipelines, APIs, tracking, and rendering; Go (`Fiber`, `Ent`, `GORM`, `PostgreSQL`, `Redis`, `Ory`) for backend services; free-threaded Python 3.14t for drawing layouts; TypeScript, Vue 3, Three.js, PixiJS / Live2D, C#, and C++ across web and media tools; Docker Compose, Caddy, Tailscale / WireGuard, and Garage S3 for operations.
- **Open-source footprint**: Two of our libraries (`cridecoder` and `pjsekai-scores-rs`) are used by [Sekai-World's asset updater](https://github.com/Sekai-World/sekai-assets-updater/blob/main/pyproject.toml), alongside merged contributions to [AssetStudioMod](https://github.com/aelurum/AssetStudioMod/pull/113) and [sekai-apphash-updater](https://github.com/Sekai-World/sekai-apphash-updater/pull/1).

<br />

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/stats-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/stats-light.svg" />
    <img alt="GitHub activity and recent public releases across Team-Haruki and seiunx-dev" src="./assets/stats-dark.svg" width="100%" />
  </picture>
</div>

<p align="center">
  <sub>Contributions &amp; PRs reflect my GitHub account; stars, language bytes, and releases aggregate non-fork public repos across <code>MejiroRina</code>, <code>Team-Haruki</code>, and <code>seiunx-dev</code>.</sub>
</p>

<br />

<div align="center">
  <a href="https://seiun.io">seiun.io</a> ·
  <a href="https://haruki.seiunx.com/about">Project Haruki</a> ·
  <a href="https://neo.haruki.seiunx.com">HarukiBot Docs</a> ·
  <a href="https://github.com/Team-Haruki">Team-Haruki</a> ·
  <a href="https://github.com/seiunx-dev">seiunx-dev</a> ·
  <a href="https://discord.com/users/740990994023186624">Discord</a> ·
  <a href="https://space.bilibili.com/12654527">Bilibili</a> ·
  <a href="mailto:seiun@seiun.io">seiun@seiun.io</a>
</div>

<p align="center">
  <sub>Languages: Chinese · Cantonese · Japanese · English &nbsp;·&nbsp; <em>"Pursuing infinite possibilities within a finite life."</em></sub>
</p>
