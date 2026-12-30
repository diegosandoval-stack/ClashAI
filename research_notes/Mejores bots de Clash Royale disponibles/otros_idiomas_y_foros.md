# Clash Royale game-playing AI/bots on non-English and non-GitHub venues (research date: 2026-12-30)

Reading note: pages were read through a web-fetch tool that summarizes them; quotes marked "title" or "verbatim" are the most literal. Items marked "(search snippet only)" were not opened. No ladder or rank claim in this file was independently verified. Some GitHub repos appear here because they are Chinese-language or were only found through Chinese-language searches.

## Which projects claim strong play against real humans, and how credible are they?

### Takeaway
The strongest claims come from Chinese-language sources and the November 2026 cheating scandal: a CN-server rank-51 system (yinglilikz, source closed), FirstLight CR (self-reported Hall of Fame, code and weights public), and an unidentified commercial-grade cheat tied by players to the account that reached global #1. All are self-reported or community claims.

### Cited Findings

**FirstLight CR (most reproducible claim)**
- Bilibili video "我训练了一个皇室战争AI，它自己打上了名人堂" ("I trained a Clash Royale AI and it reached the Hall of Fame by itself"), uploaded 2026-09-07, about 175,000 views. Uploader says: imitation learning on about 240,000 real-player replays, then PPO self-play; a 2.6 Hog specialist pushed an account into Hall of Fame; fully open source — [Bilibili BV17Zb46JE9h](https://www.bilibili.com/video/BV17Zb46JE9h/)
- Repo (Apache-2.0) includes source, APK build tools, injected probe, battle environment, training code and five checkpoints. It is built on the Null's Royale APK (a private-server client; APK not distributed). No trophy counts, ratings or human benchmarks are given. 514 stars, 121 forks at fetch time — [FirstLight_CR](https://github.com/Jaasssoooonnnnn/FirstLight_CR)
- The training history says the Hall of Fame result is a hands-on author claim, not part of the fixed evaluations — [training_history.md](https://github.com/Jaasssoooonnnnn/FirstLight_CR/blob/main/docs/training_history.md)
- English YouTube version linked from the repo — [YouTube](https://www.youtube.com/watch?v=TpfhzVlXWqw)
- A fork's description says the original author's account was banned and the fork became the original ("因原作者账号被封禁…"), and points back to the original URL (search snippet only) — [xiaozhejiya/FirstLight_CR](https://github.com/xiaozhejiya/FirstLight_CR). The fork page itself, when fetched, showed no ban notice and listed itself as a fork; the original URL still returned content to the fetch tool (possibly cached). Status unresolved.

**yinglilikz/clash-royale-ai-showcase (highest claimed level among projects with a write-up)**
- Screenshots dated 2026-12-26/27 (names blurred): international ladder match, international challenge "12 胜 0 负" (12-0), "国服第 51 名" (CN server rank 51), CN level-7 league 2,335 points. Another alt text gives 2329 for rank 51. No overall win rate vs humans is reported; the 87.5% / 78.5% figures are against its own model variants — [showcase](https://github.com/yinglilikz/clash-royale-ai-showcase)
- Full source is not public ("完整源代码未公开"); only docs and core excerpts. Weight release not mentioned; remote model server is for authorized users only. Dev log covers 2026-12-13 to 12-29 — [showcase](https://github.com/yinglilikz/clash-royale-ai-showcase)

**The global #1 cheating scandal (November 2026)**
- Players claimed an AI-controlled account "Clasher" reached the top of the global leaderboard. On Nov 20 Supercell called AI/third-party cheating a "royal crime"; on Nov 21 it announced the creator of "the most advanced cheating tool" had been caught and agreed to help build anti-cheat. Supercell did not name the person or say whether they ran "Clasher" — [Dexerto](https://www.dexerto.com/gaming/clash-royale-recruits-creator-of-ai-cheating-tool-to-help-catch-cheaters-3430356/), [The Daily Game News](https://thedailygame.news/story/2026-11-22-clash-royale-hires-the-creator-of-its-most-advanced-ai-cheating-tool-to--8123d19d)
- Japanese blog: "Clasher" reached world #1 in mid-November with 2,574 trophies; another flagged account was ranked 20th with 84.4% win rate (vs 54.2% average); streamers reported it repeatedly stopping Hog Rider pushes with zero damage. A paid service called "Clash AI" leaked via Discord around Nov 16-18: plays any deck for the user, crypto only, reported prices from $25/week to $750/month. The article does not link the leak to "Clasher" or to the recruited developer — [garideppa.com](https://www.garideppa.com/entry/clash-royale-ai-cheat)
- A post on X reported a Discord server selling AI trophy-pushing with 450+ members and a 2-hour free trial (search snippet only; page not fetchable) — [PekkachuCr on X](https://x.com/PekkachuCr/status/2121248480563777735)
- Discord topic summary: members believed the top-ladder AI was trained on roughly 200,000 professional matches (rumor; the summary itself warns it may be inaccurate) — [Discord topic](https://discord.com/topics/179670411980570625/1570281954387951788)
- Chinese coverage of the same events: [17173, 2026-12-03](https://news.17173.com/content/12032026/094758578.shtml), [Gamersky repost, 2026-12-04](https://club.gamersky.com/activity/1619735?club=163) — neither gives technical details.
- Mid-December: Supercell launched "Snitch to Get Rich", paying gold for reports of bot accounts that lead to permanent bans; runs to 2027-01-31 (search snippet only) — [Notebookcheck](https://www.notebookcheck.net/Clash-Royale-Snitch-to-Get-Rich-pays-Gold-for-bot-tips.1483043.0.html)
- Supercell's Safe and Fair Play policy bans bots/automation with permanent bans — [timesaver.gg](https://timesaver.gg/blog/clash-royale-ai-cheating)

**Chinese Bilibili videos about other ladder AIs (titles only, no evidence on page)**
- "大型纪录片《AI登顶天梯传奇》，AI冰法大胃袋登顶事件…使用者迅速道歉" (2026-11-10): an AI-run Ice Wizard-type deck topping the ladder, a fairness controversy and a quick apology by the user — [BV1xDWu6YEKC](https://www.bilibili.com/video/BV1xDWu6YEKC/)
- "皇室战争ai？人类对战ai！和能打到全球第一的ai石头人内战…" (2026-11-12): claims an AI Golem deck can reach global #1 — [BV1ydWR6dEbw](https://www.bilibili.com/video/BV1ydWR6dEbw/)
- "力量哥天梯被AI吃6把怒斥SC和某AI开发者结党营私胡作非为" (2026-11-27): a well-known streamer complaining after losing 6 ladder games to AI — [BV17o1nz9E4p](https://www.bilibili.com/video/BV17o1nz9E4p/)
- "皇室战争ai Clasher 紫水晶登顶回放" (replay video of Clasher; seen only as a related video) — referenced on [BV1xDWu6YEKC](https://www.bilibili.com/video/BV1xDWu6YEKC/)

**Projects with no demonstrated human-ladder strength**
- Daybreak CR: described as "国际服名人堂级别" (international-server Hall of Fame level) with no rank, rating or win-rate evidence. Public code; memory readers for live play are private; checkpoints not provided; no license shown; 132 stars — [Jason-XII/daybreak-cr](https://github.com/Jason-XII/daybreak-cr). The same author's engine repo states it derives from FirstLight's reverse engineering and improves it — [clash-royale-battle-engine](https://github.com/Jason-XII/clash-royale-battle-engine)
- CRAI: pipeline "读内存精确学习 → 离线引擎训练（PPO + 人类回放 BC）→ 天梯验证" (memory reading → offline engine training → ladder validation). No ladder results stated. Code public; weights (~21 GB) in a private Hugging Face dataset; no license — [cantonadong/CRAI](https://github.com/cantonadong/CRAI)
- Superbaaaaber cr-rl: publishes PPO weights (MIT) and training code, engine not included; reports no ranks and no human matches — [cr-rl-public](https://github.com/Superbaaaaber/cr-rl-public)
- KataCR (Chinese undergraduate thesis, vision-only, offline RL): video shows wins vs 8000-trophy AI opponents; author reportedly says overall win rate is under 5% (search snippet only) — [BV1xn4y1R7GQ](https://www.bilibili.com/video/BV1xn4y1R7GQ/), code [wty-yy/KataCR](https://github.com/wty-yy/KataCR)
- "没有官方 API，我如何训练自己的皇室战争 AI？" (2026-08-10), a half-year project tagged reverse engineering + deep RL, part of a series including "逆向皇室战争" and a "no human data" RL experiment; page states no results and links no code — [BV1n3uZ6WE5P](https://www.bilibili.com/video/BV1n3uZ6WE5P/)
- Russian: only an older proof-of-concept article on Habr ("Делаем прототип бота для боев в Clash Royale", Scala/Python/CV) surfaced (search snippet only) — [Habr author page](https://habr.com/en/users/Tolsi/articles)

### Inferences
- Credibility ranking for "beats real humans": (1) FirstLight — self-reported but code and weights are public and it is widely viewed, so it can be tested; (2) the unnamed cheat tool — Supercell's own statement shows it was serious, but its link to the #1 account is unconfirmed and nothing is public; (3) yinglilikz — specific screenshots, but cropped/blurred, very recent and closed source; (4) Daybreak, CRAI, others — claims without evidence.
- Trophy counts on Trophy Road are weak evidence: a third-party analysis of 67,045 battles labelled 46% of opponents there as bots and none in Ranked (search snippet only, [timesaver.gg](https://timesaver.gg/blog/clash-royale-bots)). Ranked/Hall of Fame rating against humans is the meaningful metric.
- Using any of these on a live account carries a high ban risk, higher since Nov-Dec 2026 (cheat creator hired, reporting rewards).

### Gaps
- No ladder claim could be verified against public battle logs; no player tags are published in the sources read.
- Who built "Clasher", how it works and which tool the recruited developer made are all unknown.
- A YouTube Short and the Japanese blog mention a flagged rank-20 account called "Vegetable Leaf" (84% win rate). A public repo [vegetableleaf/ClashAI](https://github.com/vegetableleaf/ClashAI) has a matching name, but its page claims only simulator training/evaluation, mentions no ladder play, and no source links the two. Treat as an unverified name coincidence; do not report it as a link.

## How do the strong bots work (architecture, data, screen reading, latency)?

### Takeaway
The serious projects converge on one recipe: reverse-engineered or re-implemented battle engine, re-simulation of ~250k human replays, imitation learning, then PPO self-play against a mix of opponents; some add forward search. Those that describe live state reading lean on memory or device-side readers rather than pure computer vision, and they train or plan around a ~1 s deploy delay.

### Cited Findings

**Training data**
- IL_Replay on Hugging Face: 252,238 replays, 17,836,160 actions, 1.89 GB Parquet, mostly pathOfLegend (Ranked); schema name "royaleapi-replay-parquet.v1" suggests RoyaleAPI origin; no license or collection method stated — [VanguardX101/IL_Replay](https://huggingface.co/datasets/VanguardX101/IL_Replay)

**FirstLight**
- Recurrent actor-critic over card features, entity relations, spatial features and memory; decisions every 5 native ticks; observation built under a "FAIR" (player-visible only) contract — [architecture.md](https://github.com/Jaasssoooonnnnn/FirstLight_CR/blob/main/docs/architecture.md)
- 1,528 concurrent PPO matches, 40-game-second rollout segments, 8 GPUs. Final Hog 2.6 specialist: 89.87% vs original IL, 88.03% vs the General model, but only 59-67% with mixed decks — [training_history.md](https://github.com/Jaasssoooonnnnn/FirstLight_CR/blob/main/docs/training_history.md)
- Lessons: training 100% against a frozen IL opponent gave a misleading 80% win rate (exploiting passivity); mixing self-play with frozen opponents worked; removing card-specific reward shaping improved results; more Hog reward made Hogs come too late; elixir-overflow penalties hurt cheap-deck cycling — [training_history.md](https://github.com/Jaasssoooonnnnn/FirstLight_CR/blob/main/docs/training_history.md)
- The `yes-delay` branch ("Everlight") uses a larger network and models cards taking effect 20 ticks (1 s) after play — [FirstLight_CR](https://github.com/Jaasssoooonnnnn/FirstLight_CR)

**Superbaaaaber**
- Current model: single entity Transformer (width 256, 6 layers, 8 heads), 768-dim LSTM, placement head over a 32x18 grid conditioned on card, value head; 13.3M parameters; PPO 106.8M steps. Beat the previous architecture only 52.8% over 2,400 games — [cr-rl-public](https://github.com/Superbaaaaber/cr-rl-public)
- Previous version: CNN + Transformer + LSTM, about 35M params; about 250k high-level games re-simulated, then league PPO (80% current / 20% past, 505 decks), one RTX 4090 for about two weeks; BC model predicts the human's next card about 65% and position within one cell about 60% — [cr-rl-public](https://github.com/Superbaaaaber/cr-rl-public)
- Decision every 0.25 s; in-game deploy delay about 1 s, trained in without compensation; about 5 ms inference on RTX 3070; opponent hand and elixir estimated; hero abilities are almost never used (unsolved) — [cr-rl-public](https://github.com/Superbaaaaber/cr-rl-public)

**yinglilikz (policy + search)**
- Transformer with 2D RoPE and dilated convolutions, about 15.11M params; policy proposes actions, a Rust engine simulates 12-18 s ahead, a value net picks; background pre-search covers about 80% of plays; opponent prediction trained on about 310k human decisions; stages: IL, search distillation, self-play, specialization — [showcase](https://github.com/yinglilikz/clash-royale-ai-showcase)
- Runs a C (Android NDK) device-side program in an emulator (MuMu, Android 15) that reads match state and writes directly to the touch device; template matching only for menus. Decision cycle 0.5 s; pre-search cut screen-update-to-click from 130-170 ms to about 1 ms; click-to-landing still exceeds 1 s (network confirmation); clicks early when elixir is about to be enough and repeats each click once (un-landed clicks fell from about 4-5% to 1-2%); reaction to charge units median 1.7 s vs 2.0 s in high-level replays — [showcase](https://github.com/yinglilikz/clash-royale-ai-showcase)

**Daybreak**
- Live play installs a native memory reader into the emulator client and logs every frame and model input. Ablations: sampling temperature 0.05-0.25 "far stronger than 1.0"; a 3.4M "medium" model beat the 1.26M default at every step; extra card-stat features helped only at small data (30k games) — [daybreak-cr](https://github.com/Jason-XII/daybreak-cr), [clash-royale-battle-engine](https://github.com/Jason-XII/clash-royale-battle-engine)

**Vision-only route**
- KataCR uses YOLOv8 + OCR with offline RL and is weak in live play (see previous section) — [KataCR](https://github.com/wty-yy/KataCR)
- Chinese CSDN tutorials describe capture → YOLO/template matching → ADB clicks, BC then PPO; generic, no results (search snippet only) — [CSDN](https://blog.csdn.net/weixin_29800471/article/details/164178500)

**Paid bots**
- No paid service page or coverage read for this angle revealed internals of the advanced cheat. Screen-based commercial bots describe running in an emulator without modifying the game (vendor claims, search snippet only) — [clashaibot.com](https://clashaibot.com/how-it-works/), [clashbot.cc](https://clashbot.cc/)

### Inferences
- The yinglilikz page does not say "memory reading"; it says a device-side program reads the state and, for remote use, that the client reads the screen. The mechanism is ambiguous. A ~1 ms update-to-click figure is mostly the effect of pre-computed decisions and should not be read as capture latency.
- A screen-vision bot has a large handicap relative to engine-state or memory-reading bots (noisier state, more latency). Memory reading/injection requires modified or private-server clients and is clearly cheating under Supercell's policy; the transferable, lower-risk ideas are the offline ones: replay data, engine-based IL + PPO, delay modelling, opponent elixir/cycle estimation, pre-computation, low sampling temperature, opponent-pool evaluation.
- Internal win rates against a project's own BC model or scripted bots say little about ladder strength.

### Gaps
- No observation-feature list or parameter count for FirstLight in the page read; no inference latency reported for FirstLight or Daybreak.
- No source explains how the advanced commercial cheat reads state or humanizes timing.

## What did each non-English / non-GitHub venue yield?

### Takeaway
Chinese sources (Bilibili, Chinese game news, Chinese-language repos) were by far the richest; Japanese gave one useful incident write-up; Korean, Russian, Spanish and Portuguese searches gave essentially no original bot projects.

### Cited Findings
- Japanese: one detailed blog on the cheating scandal; no Qiita/Zenn/note.com Clash Royale AI build log surfaced — [garideppa.com](https://www.garideppa.com/entry/clash-royale-ai-cheat)
- Korean: only a short note about an open-source RL simulator surfaced (search snippet only) — [promppy.com](https://www.promppy.com/item/1971711)
- Italian (incidental): a video claiming to have joined the cheat group and watched an AI play (search snippet only) — [YouTube](https://www.youtube.com/watch?v=lCfMUKgWUiY)
- A Chinese personal post titled "皇室战争" about an AI returned HTTP 404 when fetched — [ranchotao.com](https://ranchotao.com/posts/2026/08/clash-royale-ai/)

### Inferences
- The active open-source scene as of late 2026 is Chinese-speaking; searching with Chinese terms finds projects (yinglilikz, Superbaaaaber, Daybreak, CRAI) that English queries under-surface.

### Gaps
- No results surfaced from Gitee, GitCode, Zhihu, 52pojie or Tieba; these were not searched with site-restricted queries, so absence is not proof.
- No Reddit or Hacker News thread was opened directly; Reddit activity is known only second-hand through news and blogs.
- Discord content is only visible as public summaries; nothing was logged into or downloaded.
- Spanish/Portuguese searches found only news-level coverage, no original bot projects.
