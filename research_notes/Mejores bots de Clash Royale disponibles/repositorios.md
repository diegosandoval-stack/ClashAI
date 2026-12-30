# Open-source Clash Royale bots on code-hosting sites (snapshot 2026-12-30)

## Which bots exist, ranked by evidence of strength (inventory)

### Takeaway
The only independently measured evidence is TowerBench (simulator only). There CRYPtonite v0.5 leads, followed by Mastermind v1 and Ss-babaaini; CRYPtonite v0.6 (dated 2026-12-30) is newer and unmeasured. The most relevant additions to the known list are GolemSmash (v1/v2/v3), JI-1.0, RoyaleNet, FirstLight-Zero and Light AI (a loader that runs several of these models against the real game or Null's Royale).

### Cited Findings

**Tier A. Rated on TowerBench (board "updated Dec 29", game version 17.456).** Source for Elo, params, license, author and release date in this table: [TowerBench](https://ofthevalley.cc/towerbench/). Input for all of them on TowerBench is crforge simulator state, not screen pixels ([FAQ](https://ofthevalley.cc/towerbench/faq.html)).

| # | Bot (Elo) | Weights location and size | License | Params / release | Decks | Red flags / notes |
|---|---|---|---|---|---|---|
| 1 | CRYPtonite v0.5 (1812); v0.6 unrated | [HF](https://huggingface.co/crip-torium/CRYPtonite/tree/main): v0.5 69.2 MB, v0.6 69.2 MB, ONNX, downloadable | CC BY-NC 4.0 | 17.1M on TowerBench, "20M" on model card; Dec 28 (v0.5) | all 20 rated | Training code and method withheld; no live-play program ([card](https://huggingface.co/crip-torium/CRYPtonite)) |
| 2 | Mastermind v1 (1760) | [pinned .pt](https://raw.githubusercontent.com/Mr-Badass2/mastermind-v1/ca07ef4e56e1af3bc80d3e6a61b13f8f03bda0f8/weights/mastermind_v1.pt), 77,502,779 bytes (HEAD 200 on 2026-12-30) | AGPL-3.0-only | 19.4M; Dec 27 | general | Single commit, README states no win rates; no v2 seen ([repo](https://github.com/Mr-Badass2/mastermind-v1)). .pt = pickle |
| 3 | Ss-babaaini (1697) | repo returns 404 ([repo](https://github.com/Ssbban/CR-General-Model)); TowerBench got HTTP 206 on the file on 2026-12-29 ([snapshot](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)) | CC BY-NC 4.0 | 8.9M; Dec 25; "Upstream GolemSmash v2" | general | Not currently obtainable from the original source |
| 4 | Kylmaro Plan C u280 (1346) | account and repo return 404 ([account](https://github.com/kylmaroclash)); TowerBench got 206 on 2026-12-29 ([snapshot](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)); search index still shows [app releases 1.1.x](https://github.com/kylmaroclash/kylmaro-ai/releases/tag/v1.1.4) | MIT | 13.3M; Dec 21 | best on Evo Furnace Hero E-Wiz | Appears taken down |
| 5 | Plan C EntityV2 (1300) | [releases page now says no releases](https://github.com/Superbaaaaber/Attention-is-all-you-in-ClashRoyale-need/releases), although the README still links the release tag ([repo](https://github.com/Superbaaaaber/Attention-is-all-you-in-ClashRoyale-need)) | MIT | 13.3M; Dec 21 | general | Third party says Plan C's only copy now comes from Kylmaro's release ([issue](https://github.com/timtruthful/cr-generalist/issues/6)) |
| 6 | cr-rl PPO 724M (1209) | withdrawn: weights URL 404 ([snapshot](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)) | MIT | 35.4M; Oct 31 | general | Authors' own claim: 92-98/100 vs its imitation model ([repo](https://github.com/Superbaaaaber/cr-rl-public)) |
| 7 | RoyaleFish v275 (1104), v3634 (1050), v1881 (942), 12M (907) | [repo](https://github.com/fabiospalla9-tech/RoyaleFish) models/; 12M file is 51,308,312 bytes ([HEAD](https://raw.githubusercontent.com/fabiospalla9-tech/RoyaleFish/706c5c9acfdba50dd901a8d21014f8eba8b9d96d/models/B-general-12m-424k.pt)) | Apache-2.0 | 12.8M-17.5M; Nov 16-26 | general + Hog 2.6, Minion Giant, Furnace GY specialists | Author reports a command-delay training bug in the 12.67M models ([repo](https://github.com/fabiospalla9-tech/RoyaleFish)) |
| 8 | SF-Net (1052) | [clash-ai-leaked](https://github.com/FreeMoneyHyb/clash-ai-leaked): 104,083,071-byte .bin in Release | none stated | 26.0M; Nov 29 | general | Leaked commercial bot, ships EXE and root-level memory readers; see red flags below |
| 9 | FirstLight Everlight (1047) | [FirstLight_CR](https://github.com/Jaasssoooonnnnn/FirstLight_CR) (yes-delay branch) | Apache-2.0 | 17.5M; Oct 31 | general; [main branch](https://github.com/Jaasssoooonnnnn/FirstLight_CR/tree/main/checkpoints) also has Hog 2.6 specialists | Author says Hog specialist reached Hall of Fame (video, no win-rate data); needs a Null's Royale engine |
| 10 | Buttercup (990) | [HF](https://huggingface.co/beeahk/buttercup-clash-royale-ai-model/tree/main): buttercup-e8.pt 130 MB | custom attribution license | 32.6M; Dec 5 | best on Giant Skeleton / Battle Ram | Author claims ~11k trophies; search system and rules used live are not released ([card](https://huggingface.co/beeahk/buttercup-clash-royale-ai-model)) |
| 11 | Light Probe v7 (926) | [HF](https://huggingface.co/axiomgitt/clash-royale-graveyard-ai) (v7_upd_300.pt, 65 MB per [app README](https://github.com/axiomgitt/Light-Probe-Clash-Royale-AI)) | MIT | 17.5M; Dec 7 | Graveyard | Card says do not use on ladder |
| 12 | ClashFormer v4 (649) | [HF](https://huggingface.co/azygod/clashformer-v2) v4 policy + gate .pt | Apache-2.0 | 26.8M; Dec 8 | general | No version newer than v4 |
| 13 | Q7 (546) | [repo](https://github.com/Saulildo/clash-royale-ai-ppo) | GPL-3.0-only | 39.1M; Dec 19 | general | Pure RL, last place |

**Tier B. Not on the current board but with some benchmark evidence**

- **GolemSmash (willyy5)** [HF files](https://huggingface.co/willyy5/GolemSmash/tree/main): golemsmash_s90.onnx (v3) 71.8 MB (~5 days old), golemsmash_v2.onnx 36.4 MB, golemsmash.onnx 36.4 MB, model.onnx 34.4 MB. MIT. ONNX, crforge observations. v3 and v2 target crforge 17.456.261210; the card gives no win rates ([card](https://huggingface.co/willyy5/GolemSmash)).
  - It topped the two archived seasons: GolemSmash (Golem) 1523, 87% win in [v16.635.8](https://ofthevalley.cc/towerbench/v16.635.8/index.html); GolemSmash specialists held the top 11 rows (up to 1607) in [v17.456.261210](https://ofthevalley.cc/towerbench/v17.456.261210/index.html). Ratings are not comparable across editions ([Archive](https://ofthevalley.cc/towerbench/archive.html)).
  - It is the listed upstream of Ss-babaaini ([TowerBench](https://ofthevalley.cc/towerbench/)).
- **JI-1.0 (FrancisJi)** [repo](https://github.com/FrancisJi/JI-ClashRoyale-Bot), [assets](https://github.com/FrancisJi/JI-ClashRoyale-Bot/releases/expanded_assets/v1.0.0): JI-1.0.onnx 34.7 MB, released Dec 29, MIT (inherits GolemSmash v2 notice). Golem specialist fine-tuned by PPO from GolemSmash v2. Own local numbers: specialist 131-49 (Elo 1611.8), generalist 94-86 (1561.3); in an independent 320-game paired test it did NOT beat frozen GolemSmash v2 (203 vs 205 wins). Submitted as [TowerBench issue #4](https://github.com/ofthevalley/towerbench/issues/4), not yet rated.
- **RoyaleNet (E91A)** [repo](https://github.com/E91A/RoyaleNet): Hog 2.6; recurrent PPO, PFSP league; weights in repo (v2 3.25 MB, 754,885 params; v3.3 file). crforge: 857/1024 (83.7%) vs 64 unseen deck combinations; v2 70.3% on a 16-deck benchmark. Opponents are not TowerBench bots. No license file.
- **FirstLight-Zero (Jaasssoooonnnnn)** [repo](https://github.com/Jaasssoooonnnnn/FirstLight-Zero): self-play only, 1.17M params, checkpoints v50-v1500 in repo, Apache-2.0, updated Nov 4 per [topic page](https://github.com/topics/clash-royale?o=desc&s=stars). Claims 97.5% over 40 games vs the 16.8M Everlight IL model, but only in the level-11 3.0 X-Bow mirror. Needs a native engine built from a game client you supply.
- **ArenaLab (goprocker)** [repo](https://github.com/goprocker/ArenaLabClashRoyale): 847,619 params, final.pt 3.4 MB, MIT. 99.6% vs random but only 52.0% vs a scripted bot (1,000 games); live 3-3. README clone URL points to a different account. Copies: [ReeganKumaran](https://github.com/ReeganKumaran/clash-royale-agent-from-scratch), [sathyabamablack](https://github.com/sathyabamablack/clash-royale-agent).
- **hog26-ppo (timtruthful)** [repo](https://github.com/timtruthful/hog26-ppo): Hog 2.6, 2.1M params, ONNX+pt 8.7 MB total, Apache-2.0. Only beats scripted bot (128/128) and its own older versions; earlier versions lost all 4 recorded games vs a human.
- **aminiformer (Aminiwow)** [repo](https://github.com/Aminiwow/aminiformer): IL + self-play PPO, 19M/26M params, claims +540 to +620 Elo over its own imitation start. Weights NOT released; no license granted.
- **LooperSalty/clash_royal_ia** [repo](https://github.com/LooperSalty/clash_royal_ia): YOLO screen vision + emulator + Rust sim. Weights not included. Live 4-2; sim Hog 2.6 55% vs Everlight (300 games). Apache-2.0.

**Tier C. Claims only, closed, weak or unverifiable**

- **yinglilikz/clash-royale-ai-showcase** [repo](https://github.com/yinglilikz/clash-royale-ai-showcase): self-play PPO + forward search in a Rust engine, screen reading on MuMu. Claims 12-0 international challenge, Chinese-server rank 51, search version beats no-search 87.5% (160 games). Full source not published, no weights; self-reported with blurred screenshots. Strongest live-play claim found, but unverifiable.
- **rajerthat1/ClashMaster** [repo](https://github.com/rajerthat1/ClashMaster): five checkpoints in repo (General, IL, Active IL, two Hog 2.6), MIT, 207 commits, needs Null's Royale APK; no win rates reported. The five names match FirstLight_CR's set ([checkpoints](https://github.com/Jaasssoooonnnnn/FirstLight_CR/tree/main/checkpoints)).
- **cantonadong/CRAI** [repo](https://github.com/cantonadong/CRAI): memory reading + PPO + BC; ~21 GB models on a private HF dataset (my request got [401](https://huggingface.co/datasets/cantonadong/CRAI-assets)); no strength results; no license shown.
- **itzik123/ClashRoyaleAi** [repo](https://github.com/itzik123/ClashRoyaleAi): C++ engine, 1.85M recurrent PPO with lookahead, partial screen bridge; no weights; authors say it "isn't strong yet". MIT. Several hackathon repos build on it, e.g. [Dhaksith-S](https://github.com/Dhaksith-S/clash-royale-rl-agent).
- **RoyaleGym org** (framework, no published trained bots seen): [RoyaleGym](https://github.com/RoyaleGym) (RoyaleSim updated Dec 30, RoyaleGym Dec 27, RoyaleLearn, RoyaleBot for Nulls Royale).
- **Redaelm47/clash-royale-reinforcement-learning**: search index describes a 4.56M-param entity Transformer (BC on 260k games + PPO, Hog 2.6, PPO beats its BC 81.5% over 800 games, [release tag](https://github.com/Redaelm47/clash-royale-reinforcement-learning/releases/tag/v1.0.0)), but both the repo and release pages returned 404 when fetched. Treat as currently unavailable.
- **krithik-ds/MoD-RoYALe** [repo](https://github.com/krithik-ds/MoD-RoYALe): 1.14M params, own simulator only, MIT.
- **Cochon123** ([HF](https://huggingface.co/Cochon123/clash-royale-ai-artifacts)): behaviour-cloning artifacts; offline card accuracy 56.23%, no win rates.
- **Fisherboy927/Clash_ai** [repo](https://github.com/Fisherboy927/Clash_ai): ~15M imitation transformer, weights not published.
- **Others, no usable strength evidence:** [Proxv HF checkpoints](https://huggingface.co/Proxv/clash-royale-ai-checkpoints) (no model card), [handongke/clashAI](https://github.com/handongke/clashAI) (old script bot, no weights), [Sterling-Wong/CR-online-benchmark](https://github.com/Sterling-Wong/CR-online-benchmark) (arena for LLM-written bots plus one reference PPO ONNX; separate scale), [Erwann9875/NullsAI](https://github.com/Erwann9875/NullsAI), [miaozai2008/clashroyalAI-portable](https://github.com/miaozai2008/clashroyalAI-portable) (runs a cr-rl policy on Null's Royale 16.635.1), [0xCyberstan](https://github.com/0xCyberstan/Royale-RL-A-Reinforcement-Learning-Agent).

**Live-play loaders (not new models)**

- **Light AI** [axiomgitt/Light-Probe-Clash-Royale-AI](https://github.com/axiomgitt/Light-Probe-Clash-Royale-AI): Windows + MuMu, reads memory, taps via ADB, plays Clash Royale and Null's Royale; installs GolemSmash, Plan C, Buttercup, Mastermind, CRYPtonite among others. [v1.6.2, Dec 29](https://github.com/axiomgitt/Light-Probe-Clash-Royale-AI/releases); v1.6.0 added CRYPtonite v0.5. MIT, 18 stars.
- **ZClash** [zwoid/ZClash](https://github.com/zwoid/ZClash): memory reader + RoyaleFish weights, installer exe, auto-updater, needs root on LDPlayer; 0 stars.
- **btwN1/ClashRoyale-AI** [repo](https://github.com/btwN1/ClashRoyale-AI): only analytics tools; the bot exe is distributed elsewhere; own sample 10-4-1.

**Ss-babaaini mirrors/forks**
- No mirror or fork of the file was found. The original repo showed 0 forks in the [search result](https://github.com/Ssbban/CR-General-Model) and now 404s. The author's account lists a [CR_Ss-bban](https://github.com/Ssbban/CR_Ss-bban) repo, which is empty.
- Closest substitutes: upstream [GolemSmash v2](https://huggingface.co/willyy5/GolemSmash) and derivative [JI-1.0](https://github.com/FrancisJi/JI-ClashRoyale-Bot). Neither is the same file as Ss-babaaini.

**Re-check of known items**
- FirstLight_CR still exists (514 stars, 121 forks) ([repo](https://github.com/Jaasssoooonnnnn/FirstLight_CR)). Forks/ports: [Liam0108](https://github.com/Liam0108/FirstLight_CR) (Null's 16.635.1 port), [xiaozhejiya](https://github.com/xiaozhejiya/FirstLight_CR) (plain fork), a [GitLab project firstlight3/FirstLight_CR](https://gitlab.com/firstlight3/FirstLight_CR/-/tree/main). A search snippet claimed the original account was banned; the fork page shows no such notice and the original is up.

**Red flags (file-level)**
- SF-Net / "Clash AI": loader downloads and runs an encrypted core on every start (vendor can change it), self-updater, remote repair actions, sends key + hashed device ID + computer name, needs emulator root, asks for antivirus exception; analysis was static only and is the uploader's own claim ([repo](https://github.com/FreeMoneyHyb/clash-ai-leaked)). Do not run.
- Light Probe copies under other accounts: [better-chy](https://github.com/better-chy/Light-Probe-Clash-Royale-AI), [changfeng2078](https://github.com/changfeng2078/Light-Probe-Clash-Royale), [ofthevalley](https://github.com/ofthevalley/Light-Probe-Clash-Royale-AI). All three pages read as forks of axiomgitt, with no releases; no foreign download host seen on the pages (binaries not inspected). Use only upstream.
- Light AI itself: unsigned setup exe, reads another process's memory (may trigger antivirus), optional Frida injection, presence ping every 10 minutes unless opted out ([upstream](https://github.com/axiomgitt/Light-Probe-Clash-Royale-AI), [fork README](https://github.com/better-chy/Light-Probe-Clash-Royale-AI)).
- `.pt` files run pickle when loaded with `weights_only=False` ([Buttercup card](https://huggingface.co/beeahk/buttercup-clash-royale-ai-model)); ONNX models (CRYPtonite, GolemSmash, JI, Ss-babaaini) avoid that specific risk.
- Account risk: Supercell said on Nov 21, 2026 that the creator of an AI cheating tool was caught and joined to build anti-cheat; its policy says permanent ban ([timesaver.gg summary, secondary source](https://timesaver.gg/blog/clash-royale-ai-cheating)).

### Inferences
- For a main engine, the practical candidates with obtainable weights today are CRYPtonite (strongest, non-commercial, closed training) and Mastermind v1 (nearly as strong, AGPL, more general evidence: 4,360 games). AGPL and CC BY-NC both restrict reuse in different ways.
- Several listed sources are now gone or have no weights (Ss-babaaini and Kylmaro since Dec 29; also Plan C, cr-rl, Redaelm47, removal date unknown). A local backup of anything chosen, where its license allows, would be prudent.
- GolemSmash v3 is a plausible hidden strong candidate (about twice the file size of v2, strong lineage) but has no published measurement.
- TowerBench strength is simulator-only, at bot-vs-bot, and the maintainers warn it does not reflect play against humans ([FAQ](https://ofthevalley.cc/towerbench/faq.html)).

### Gaps
- No file was downloaded, executed or reverse-engineered; only web pages and HTTP HEAD requests. Nothing here certifies a repo as malware-free.
- Exact last-commit dates were mostly not rendered in fetched GitHub pages; dates given are release, board or topic-page dates.
- GitHub release/raw links could not be HEAD-checked from the sandbox (session restricts github.com repo access; not worked around).
- GitLab/Codeberg/SourceForge/Bitbucket/Gitee searches found only the FirstLight_CR GitLab project (its file list did not load). Coverage of those hosts is search-engine based, not exhaustive.
- Hugging Face search result pages beyond page 1 were not reviewed. Discord-only and Bilibili-only releases were not checked.

## TowerBench: full leaderboard including ranks 17+, overall and per-deck leaders

### Takeaway
There are no ranks 17+: the overall "Generalists" table has exactly 16 rows (snapshot 17.456.261213-20261229), and "Show more" only expands details. CRYPtonite v0.5 leads overall and 13 of 20 decks, Mastermind v1 leads 6, Ss-babaaini 1.

### Cited Findings
- Overall ([TowerBench](https://ofthevalley.cc/towerbench/), re-downloaded 2026-12-30, identical size to the saved copy): 1 CRYPtonite v0.5 1812 (80.7%, 1936-464); 2 Mastermind v1 1760 (77.7%); 3 Ss-babaaini 1697 (71.9%); 4 Kylmaro 1346 (60.4%); 5 Plan C EntityV2 1300 (57.0%); 6 cr-rl PPO 724M 1209 (50.4%); 7 RoyaleFish v275 1104 (47.0%); 8 SF-Net 1052 (36.6%); 9 RoyaleFish v3634 1050 (41.5%); 10 FirstLight Everlight 1047 (46.0%); 11 Buttercup 990 (33.0%); 12 RoyaleFish v1881 942 (38.5%); 13 Light Probe v7 926 (37.5%); 14 RoyaleFish 12M 907 (28.6%); 15 ClashFormer v4 649 (13.4%); 16 Q7 546 (14.9%).
- Head-to-head win % from the [snapshot JSON](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json): CRYPtonite beats Mastermind 57, Ss-babaaini 64, Kylmaro 82, cr-rl 96. Mastermind beats Ss-babaaini 56, Kylmaro 84. Ss-babaaini beats Kylmaro 82.
- Specialists table (main deck only) ([TowerBench](https://ofthevalley.cc/towerbench/)): 1 Kylmaro (Evo Furnace Hero E-Wiz) 1486; 2 cr-rl (GY IceWiz Tombstone) 1275; 3 Buttercup (GiantSkele BattleRam) 1201; 4 RoyaleFish v3634 (MinionGiant Lightning) 993; 5 Light Probe v7 (GY EvoFurnace) 932; 6 RoyaleFish v1881 (Hog 2.6) 785.
- Per-deck leaders ([TowerBench](https://ofthevalley.cc/towerbench/); weight = meta weight from the [snapshot](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)):

| Deck (weight) | 1st | 2nd | 3rd |
|---|---|---|---|
| Royal Hogs (14.1%) | CRYPtonite 1948 | Mastermind 1773 | Ss 1710 |
| Ram Rider (12.3%) | CRYPtonite 1854 | Mastermind 1844 | Ss 1699 |
| Minion Giant (12.0%) | Mastermind 1886 | CRYPtonite 1839 | Ss 1751 |
| Bridge Spam (10.4%) | CRYPtonite 1840 | Ss 1808 | Mastermind 1789 |
| X-Bow (4.9%) | CRYPtonite 1861 | Mastermind 1652 | Ss 1637 |
| E-Golem (4.8%) | CRYPtonite 1721 | Mastermind 1659 | Ss 1581 |
| Drill (4.4%) | CRYPtonite 1839 | Mastermind 1792 | Ss 1634 |
| Lava (4.4%) | Mastermind 1745 | CRYPtonite 1727 | Ss 1682 |
| E-Giant (3.9%) | Mastermind 1714 | CRYPtonite 1706 | Ss 1696 |
| Hyperbait (3.9%) | CRYPtonite 1799 | Ss 1740 | Mastermind 1631 |
| Graveyard (3.8%) | Ss 1687 | CRYPtonite 1677 | Mastermind 1660 |
| Recruits (3.6%) | Mastermind 1757 | CRYPtonite 1749 | Ss 1712 |
| Royal Giant (3.2%) | Mastermind 1796 | CRYPtonite 1752 | Ss 1662 |
| Golem (3.1%) | CRYPtonite 1723 | Mastermind 1719 | Ss 1643 |
| Log Bait (2.8%) | CRYPtonite 1773 | Mastermind 1674 | Ss 1650 |
| Balloon (2.3%) | CRYPtonite 1828 | Mastermind 1701 | Ss 1699 |
| Hog 2.6 (2.1%) | Mastermind 1586 | CRYPtonite 1552 | Ss 1546 |
| Hog EQ (1.4%) | CRYPtonite 1750 | Mastermind 1727 | Ss 1654 |
| Mortar (1.4%) | CRYPtonite 1759 | Mastermind 1729 | Ss 1719 |
| Giant (1.1%) | CRYPtonite 1711 | Mastermind 1632 | Ss 1431 |

- Submissions require open weights; they are filed as GitHub issues or by email ([TowerBench](https://ofthevalley.cc/towerbench/)). The only issue listed is #4, JI-1.0 ([issues](https://github.com/ofthevalley/towerbench/issues)).
- Past editions: Season 89 (v16.635.8) and Season 90 (17.456.261210) ([Archive](https://ofthevalley.cc/towerbench/archive.html)).
- A third-party comparison (older snapshot, different ratings) notes that every top-13 bot with a known recipe starts from imitation, and the two smallest models (GolemSmash, 8.5-8.9M) were then on top ([cr-generalist issue #6](https://github.com/timtruthful/cr-generalist/issues/6)).

### Inferences
- CRYPtonite's lead over Mastermind (52 Elo, 57% head-to-head) is real but modest; the leader depends on the deck.
- CRYPtonite v0.6 may move the top once rated; no evidence yet either way.

### Gaps
- The snapshot's calibration block says `n_cal_models = 19` while the board lists 16 models; the page does not explain the other three.
- `towerbench-adapters` and `towerbench-eval` were not inspected for unreleased adapters; their issues/PRs were not enumerated.
