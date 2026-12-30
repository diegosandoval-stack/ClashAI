# Clash Royale playing models on hubs, release pages and papers (checked 2026-12-30)

## 1. Is there any policy stronger or newer than CRYPtonite v0.6 (2026-12-30) or Mastermind v1 (2026-12-27)?

### Takeaway
No published measurement puts any model above CRYPtonite (only v0.5 has been measured) or Mastermind v1, and nothing newer than CRYPtonite v0.6 turned up. The one new hub find is willyy5/GolemSmash (MIT, ONNX, last file 2026-12-25): a one-deck Golem specialist with no published strength numbers.

### Cited Findings
- TowerBench (updated Dec 29, game 17.456) generalist ratings: CRYPtonite v0.5 1812 (1936W/464L, 80.7%), Mastermind v1 1760 (3387/973, 77.7%), Ss-babaaini 1697 (3450/1350, 71.9%), then a large gap to Kylmaro 1346. CRYPtonite v0.6 is not listed — [TowerBench](https://ofthevalley.cc/towerbench/)
- Head-to-head in the Dec 29 snapshot: CRYPtonite v0.5 wins 57% vs Mastermind and 64% vs Ss-babaaini; Mastermind wins 56% vs Ss-babaaini — [TowerBench snapshot JSON](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)
- CRYPtonite v0.6 is dated 2026-12-30 and described only as "v0.5 trained further"; the card gives no strength figure. File 69,237,845 bytes, 20M parameters — [CRYPtonite card](https://huggingface.co/crip-torium/CRYPtonite)
- TowerBench compares bots only with bots: "we do not make bots play against humans", and it does not evaluate closed-source bots — [TowerBench FAQ](https://ofthevalley.cc/towerbench/faq.html)
- The static HTML of TowerBench contains a hidden "PREVIEW / Not real results" banner element (`data-preview hidden`). It is not shown in a browser; a text extractor will pick it up and may wrongly flag the whole leaderboard — [TowerBench page source](https://ofthevalley.cc/towerbench/)
- Hugging Face uploads in the last 30 days relevant to CR: CRYPtonite (12-28/30), crip-torium/cryp_replays_v17 (12-25), willyy5/GolemSmash (12-09 to 12-25), PBatch23888/clashroyale detectors (11-28 to 12-09), azygod/clashformer-v2 (12-07/08), axiomgitt graveyard (12-07), beeahk/buttercup (12-05/06), JANOWN and zeus911 detectors (12-21, 12-27) — [HF tag clash-royale](https://huggingface.co/api/models?filter=clash-royale&sort=lastModified&direction=-1&full=true), [HF search royale](https://huggingface.co/api/models?search=royale&sort=lastModified&direction=-1&limit=100)
- No CR playing policy found on Kaggle Models (0 results for "clash royale"), ModelScope (only art LoRAs and a voice model) or Zenodo (no models) — [Kaggle models API](https://www.kaggle.com/api/v1/models/list?search=clash+royale), [ModelScope](https://www.modelscope.cn/models?name=clash), [Zenodo](https://zenodo.org/api/records?q=%22clash%20royale%22&sort=mostrecent)

### Inferences
- v0.6 is probably at least as strong as v0.5, but that is the author's implicit claim only. It needs a local paired tournament before being called the best.
- "Best on TowerBench" means best among open bots inside crforge at level 16 with a public-information adapter, not best in the real game.

### Gaps
- No measurement of CRYPtonite v0.6 or GolemSmash anywhere.
- OpenI (openi.pcl.ac.cn) could not be searched (connection closed by the proxy). GitHub issues/Discord of TowerBench (pending submissions) were not read.
- Hugging Face search matches repo names, so a CR model with an unrelated name and no tag could be missed.

## 2. Every downloadable playing policy found (date, size, architecture, license, claim, input, trust)

### Takeaway
The strong ones all speak crforge "schema 4" (observations int32[7024] + mask bool[2307]) and are simulator-only. Trust is highest for ONNX releases (CRYPtonite, Ss-babaaini, GolemSmash); .pt releases must be loaded with weights_only=True, and SF-Net is recovered commercial code.

### Cited Findings

**A. New on Hugging Face: willyy5/GolemSmash (MIT)** — [repo](https://huggingface.co/willyy5/GolemSmash)
Downloaded to `/tmp/claude-0/s/277241033944/scratchpad/candidatos/golemsmash/` and inspected statically (never run). SHA-256 matches the card.

| File | Upload | Bytes | Params (counted) | Level | Outputs | SHA-256 |
|---|---|---|---|---|---|---|
| model.onnx (v1) | 12-09 | 34,350,426 | 8,527,023 | 11 (data 16.635.8) | first_logp, tile_logp, value | 8553771c…4031514 |
| golemsmash_v2.onnx | 12-11 | 36,429,723 | 8,925,857 | 16 | + win_logit | c18d6988…26d95c |
| golemsmash.onnx | 12-14 | 36,429,723 | 8,925,857 | 16 | + win_logit | 6f101240…1a72159 |
| golemsmash_s90.onnx (v3) | 12-25 | 71,802,838 | 17,799,454 | 16 (17.456.261210) | first_logp, tile_logp | 36f75c62…6da6 |

- Input: observations int32[batch,7024], masks bool[batch,2307]; output first_logp[7], tile_logp[4,576] (crforge schema 4). Standard ONNX domain only, no external data, no memory input (stateless). Weight shapes show a 288-wide transformer with 288→864 blocks plus small 64-channel convolutions (local inspection of the files from [repo](https://huggingface.co/willyy5/GolemSmash)).
- Deck it is specialised on: Golem, Hero Mini P.E.K.K.A, Phoenix, Bomber, Fireball, Evo Zap, Evo Elite Barbarians, Night Witch. The card says "Strong Golem specialist"; v1 "also plays all 200 decks". No win rate or rating is given — [README](https://huggingface.co/willyy5/GolemSmash/raw/main/README.md)
- v2 and golemsmash.onnx metadata declare `crforge.fair_contract: human_public_only_no_queue123_no_attack_load_ms`; model.onnx and s90 do not carry that field (ONNX metadata of the downloaded files).
- **Hidden router in golemsmash_s90.onnx** (found by graph inspection, not mentioned in the card): the file is two separate ~8.9M networks inside an ONNX `If` node. The gate reads observation positions 28–35 (`enemy_seen`), compares the opponent's revealed cards against an embedded table of 17 eight-card decks, and picks one branch if (≥4 cards seen and ≤0.5 mismatches) or (≥6 seen and ≤1.5 mismatches), else the other. Three of the 17 decks match TowerBench pool decks card for card (Bridge Spam, Royal Hogs, Minion Giant), others partially. Neither branch is a copy of v2 (only 3 of 84 weight tensors identical) — [file](https://huggingface.co/willyy5/GolemSmash/resolve/main/golemsmash_s90.onnx), [TowerBench decks](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)
- The adapter bot.py rescales HP/levels to the model's training level; default temperature 0.25; reads as plain numpy/onnxruntime code with a sha256 check (read, not executed) — [bot.py](https://huggingface.co/willyy5/GolemSmash/raw/main/bot.py)
- TowerBench lists "GolemSmash v2" as the upstream of Ss-babaaini (which the project already uses) — [TowerBench](https://ofthevalley.cc/towerbench/)

**B. Ranked on TowerBench (rating / params / license / release date as listed there)** — source for all rows: [TowerBench](https://ofthevalley.cc/towerbench/); download URLs and SHA-256 for some in the [snapshot JSON](https://ofthevalley.cc/towerbench/snapshots/17.456.261213/latest.json)

| Model | Rating | W/L | Params | License | Date | Where / format | Trust note |
|---|---|---|---|---|---|---|---|
| CRYPtonite v0.5 (v0.6 unranked) | 1812 | 1936/464 | 17.1M listed (card says 20M) | CC BY-NC 4.0 | 12-28 | [HF](https://huggingface.co/crip-torium/CRYPtonite), ONNX 69.2 MB | ONNX; weights only, no training code. Already known |
| Mastermind v1 | 1760 | 3387/973 | 19.4M | AGPL-3.0 | 12-27 | [GitHub](https://github.com/Mr-Badass2/mastermind-v1), .pt 77,502,779 B | weights_only-safe per author. Already in project |
| Ss-babaaini | 1697 | 3450/1350 | 8.9M | CC BY-NC 4.0 | 12-25 | [GitHub](https://github.com/Ssbban/CR-General-Model), ONNX | Already in project |
| Kylmaro (Plan C u280) | 1346 | 2393/1567 | 13.3M | MIT | 12-21 | [GitHub release](https://github.com/kylmaroclash/kylmaro-ai), .pt | pickle format |
| Plan C EntityV2 | 1300 | 1841/1389 | 13.3M | MIT | 12-21 | [GitHub release](https://github.com/Superbaaaaber/Attention-is-all-you-in-ClashRoyale-need), .pt | 106.8M PPO steps; author reports 52.8% over 2,400 games vs an 89.04M-step Plan C twin |
| cr-rl PPO 724M | 1209 | 4506/4442 | 35.4M | MIT | 10-31 | [GitHub](https://github.com/Superbaaaaber/cr-rl-public), .pt | Snapshot marks the reference "withdrawn" (weights URL returned 404 on 12-29) |
| RoyaleFish v275 | 1104 | 1264/1427 | 17.5M | Apache-2.0 | 11-26 | [GitHub](https://github.com/fabiospalla9-tech/RoyaleFish), .pt | fine-tune of FirstLight |
| SF-Net | 1052 | 2558/4431 | 26.0M | none stated | 11-29 | [GitHub release](https://github.com/FreeMoneyHyb/clash-ai-leaked), .bin 104,083,071 B | recovered from a commercial bot; legal risk |
| RoyaleFish v3634 (Minion Giant) | 1050 | 2278/3216 | 12.8M | Apache-2.0 | 11-26 | same RoyaleFish repo | 12.67M models had a no-command-delay training bug (author note 11-24) |
| FirstLight Everlight | 1047 | 1242/1456 | 17.5M | Apache-2.0 | 10-31 | [GitHub yes-delay branch](https://github.com/Jaasssoooonnnnn/FirstLight_CR/tree/yes-delay) | known project, checkpoints in repo |
| Buttercup | 990 | 2177/4421 | 32.6M | Other | 12-05 | [HF](https://huggingface.co/beeahk/buttercup-clash-royale-ai-model), .pt | already known |
| RoyaleFish v1881 | 942 | 898/1435 | 17.5M | Apache-2.0 | 11-16 | RoyaleFish repo | |
| Light Probe v7 | 926 | 866/1444 | 17.5M | MIT | 12-07 | [GitHub](https://github.com/axiomgitt/Light-Probe-Clash-Royale); weights [HF](https://huggingface.co/axiomgitt/clash-royale-graveyard-ai) | app can optionally upload battles to telemetry.ofthevalley.cc (off by default) |
| RoyaleFish 12M | 907 | 1914/4771 | 12.8M | Apache-2.0 | 11-24 | RoyaleFish repo | |
| ClashFormer v4 | 649 | 891/5779 | 26.8M | Apache-2.0 | 12-08 | [HF](https://huggingface.co/azygod/clashformer-v2) | already known |
| Q7 | 546 | 319/1827 | 39.1M | GPL-3.0 | 12-19 | [GitHub](https://github.com/Saulildo/clash-royale-ai-ppo) | |

**C. Other downloadable policies (weak or unmeasured)**
- Cochon123: ~20 behaviour-cloning repos (2026-08-08 to 08-11) plus consolidated `clash-royale-ai-artifacts` (snapshot 10-16/11-01). Latest "v9" is marked experimental/not promoted: card accuracy 56.23%, card+cell 12.76%, offline only, no game win rate. .pt/.pkl files; winner predictor and style discriminator are not policies — [artifacts](https://huggingface.co/Cochon123/clash-royale-ai-artifacts)
- Jyler/clashbot-d1-ft-joint-tac (2026-11-09; safetensors 1,174,451,706 B; base LiquidAI d1-omni-600M; LFM Open License v1.0): text re-ranker choosing among 4 candidate plays; 4-way accuracy 0.507 (chance 0.25, placement prior 0.384) on 766 lines from 27 pro games. Not downloaded (>200 MB); uses trust_remote_code — [card](https://huggingface.co/Jyler/clashbot-d1-ft-joint-tac)
- Proxv/clash-royale-ai-checkpoints (2026-11-07 to 11-09; npz 6.6 MB; no card or license): self-play in its own toy simulator, final Elo 1243 (best 1306), win rate 0.25 vs its scripted defensive bot. Ignore — [training_progress.json](https://huggingface.co/Proxv/clash-royale-ai-checkpoints/raw/main/training_progress.json)
- timtruthful/hog26-ppo (GitHub, 2026-12-18; ONNX + .pt; Apache-2.0): Hog 2.6 self-play; 114-76 vs its own older checkpoint; "Earlier versions also lost all four recorded games against a human" — [README](https://github.com/timtruthful/hog26-ppo)
- ReyRiordan/Clash-Royale-Agent: ~376k-parameter DQN with weights in `models/`, plays the real game from screenshots at Arena 1; see section 3 — [repo](https://github.com/ReyRiordan/Clash-Royale-Agent)
- Hexraei/CrownZero: 1,742,593-parameter checkpoint, MIT, 87.5% (21/24) vs scripted bots in its own sim — [repo](https://github.com/Hexraei/CrownZero)

**D. How the closed/paid side works (from the SF-Net recovery)**
- The repo states it recovered a commercial bot (clashais.com). Its free model is SF-Net: 25,995,538 parameters, transformer width 384, 8 heads, 6 spatial layers + 6 temporal layers over the last 96 moments, decoder over 18×32 tiles, imitation-learning trained (step 286,555, EMA weights). Paid mode uses a server ("paid-key model client") and sends a heartbeat with battle state and account ID — [repo README](https://github.com/FreeMoneyHyb/clash-ai-leaked)

### Inferences
- GolemSmash s90 is worth testing only if we want to play that Golem deck. The deck-recognition router looks tuned to a fixed set of opponent decks, so its results against a familiar benchmark pool may not carry over to other opponents.
- Since Ss-babaaini is listed as derived from GolemSmash v2 (8.9M, same input contract), v2 is unlikely to add much to the current ensemble outside the Golem deck.
- .onnx releases are data-only and the safest to load; .pt releases should only be loaded with `torch.load(weights_only=True)`.

### Gaps
- Exact byte sizes and licenses of several GitHub .pt files were not checked (binary GitHub downloads for other repos are not enabled in this session).
- Could not directly compare GolemSmash v2 weights with Ss-babaaini to verify the "upstream" relation (same reason).
- ethan-mcgee/clash-ai (PPO Piggies EQ, 96.3% vs its baseline) — did not confirm that weights are published — [repo](https://github.com/ethan-mcgee/clash-ai)
- Aminiwow/aminiformer explicitly does not publish trained weights — [repo](https://github.com/Aminiwow/aminiformer)

## 3. Papers/preprints and any strength against real human players

### Takeaway
No peer-reviewed paper or preprint reports a Clash Royale agent's win rate against human players. The only positive human result found is an informal course project (5 wins vs humans at Arena 1); the strong open models make no human claim at all.

### Cited Findings
- arXiv 2504.04783 (Wu et al., 2025), "Playing Non-Embedded Card-Based Games with Reinforcement Learning": offline RL from screen input, beats built-in AI opponents only; code at wty-yy/katacr — [arXiv](https://arxiv.org/abs/2504.04783)
- arXiv 2012.12186 (IEEE Trans. Games 2022), oracle-planner imitation: evaluated in a Clash Royale environment against other agents, not humans — [arXiv](https://arxiv.org/abs/2012.12186)
- IJCAI 2019, "Playing Card-Based RTS Games with Deep Reinforcement Learning": evaluated against rule-based opponents — [IJCAI](https://www.ijcai.org/proceedings/2019/631)
- arXiv 2605.21868 (2026-05): deck-switching recommendation from 926,334 match records; not a playing agent — [arXiv](https://arxiv.org/abs/2605.21868)
- The arXiv query for the exact phrase "clash royale" returned only 4 entries (the two above with CR agents/analysis plus a network-traffic paper); OpenReview search showed no CR agent beyond the IJCAI 2019 and oracle-planner papers — [arXiv query](https://export.arxiv.org/api/query?search_query=all:%22clash+royale%22&sortBy=submittedDate), [OpenReview](https://api2.openreview.net/notes/search?term=clash%20royale)
- Course project (not peer reviewed): agent "won 7 matches in a row (2 against ... Trainer George bot and 5 against real human players with higher-level cards)", Arena 1 — [ReyRiordan README](https://github.com/ReyRiordan/Clash-Royale-Agent)
- itzik123/ClashRoyaleAi: "The agent isn't strong yet and doesn't beat competent human players" — [README](https://github.com/itzik123/ClashRoyaleAi)
- cr-rl author (translated): results are simulator-only; the human-imitation baseline it beats predicts the human card ~65% of the time, so one cannot say the model is stronger than humans — [README](https://github.com/Superbaaaaber/cr-rl-public)
- TowerBench technical report: "nothing in this framework estimates win rates against human players"; validated on 20,160 simulator games; one fixed card list per archetype — [report PDF](https://ofthevalley.cc/assets/papers/towerbench-eval.pdf)

### Inferences
- Any statement that CRYPtonite/Mastermind beat good human players is unsupported by public evidence. Only our own controlled friendly/training matches could measure it.

### Gaps
- Theses in university repositories were only covered by general web search; none surfaced.
- No Chinese-language paper with human evaluation was found.

## 4. Newer large human replay datasets usable for fine-tuning

### Takeaway
The important new one is crip-torium/cryp_replays_v17 (99,928 top-ladder battles, 14–25 Dec 2026, with seeds and card order, exact re-simulation in crforge, about 0.3 GB). It is newer than IL_Replay_1115 and in the right format for crforge-based models.

### Cited Findings
| Dataset | Size | Dates | License | Notes |
|---|---|---|---|---|
| [crip-torium/cryp_replays_v17](https://huggingface.co/datasets/crip-torium/cryp_replays_v17) | 99,928 battles, 7,143,468 moves, ~0.33 GB | battles 12-14 to 12-25; uploaded 12-25 | Apache-2.0 for the compilation (game content is Supercell's) | Ranked, nearly all Ultimate Champion; decks, levels, forms, tick and position of every play, random seed, opening hand and card order, result and tower HP. Only battles crforge replays exactly. Train 89,934 / test 9,994. No unit positions (re-simulate) |
| [ljj-tts/IL_Replay](https://huggingface.co/datasets/ljj-tts/IL_Replay) | 252,238 replays, 17,836,160 actions, 1.89 GB | uploaded 10-04; battle dates removed | none declared | Identical file hashes and manifest to VanguardX101/IL_Replay (already known): a duplicate, not new data |
| [azygod/clash-royale-aligned-replays](https://huggingface.co/datasets/azygod/clash-royale-aligned-replays) | 1,920,703 transitions from 28,800 matches, 272 MB | 12-07 | Apache-2.0 | Derived from IL_Replay_1115, re-simulated in a C++ approximation (adapted from itzik123), own observation format; not new human data |
| [Cochon123/clash-royale-replays](https://huggingface.co/datasets/Cochon123/clash-royale-replays) | 15,420 raw replays; full snapshot 534 MB (65,907 files) | captures 2025-2026; snapshot 11-01 (folder also has 10-16/24/25 archives) | MIT (with RoyaleAPI/Supercell terms) | RoyaleAPI HTML; contains player tags/usernames |
| [josefbednar/alphaclash-replays](https://huggingface.co/datasets/josefbednar/alphaclash-replays) | ~11,000 manifest rows of Royale TV screen videos (720x1600, 4x), ~415 GB storage | 07-28 to 08-29 | "other / game-footage", research | Video, not action logs; decks and winner in sidecars |
| [chrisrca/clash-royale-tv-replays](https://huggingface.co/datasets/chrisrca/clash-royale-tv-replays) | frames ~10 fps, 540x960, ~1.88 TB storage | 2025-11 to 12 | MIT | Frames only, no action labels; mirrored by Chutdedededede |
| [jackmangione/clash-royale-matchups-june2026](https://www.kaggle.com/datasets/jackmangione/clash-royale-matchups-june2026) | ~170M matchups, 6.1 GB | 06-2026 | CC BY-NC-SA 4.0 | Winner/loser cards only; no plays, not usable to fine-tune a policy |

### Inferences
- For fine-tuning our crforge-format models, cryp_replays_v17 is the best candidate: newest balance data, exact replays, held-out test split. Its limitation (12 days, top ladder, game version 17) matters if our opponents are casual players.
- Player-name privacy: cryp_replays_v17 and IL_Replay are anonymized; Cochon123 raw captures are not.

### Gaps
- Whether the CRYPtonite author trained on cryp_replays_v17 is not stated (the card only says the network was trained from zero).
- raymond9326 (1.56 GB CSV) and CrabGuyy (104 MB) look like match-result tables without plays; their contents were not opened.

## 5. Better screen detectors (brief)

### Takeaway
The only new, data-only detector set is PBatch23888/clashroyale (MIT, ONNX, ClashRoyaleBuildABot): small and easy to try, but no accuracy figures were seen. The JANOWN, SudhishNeel and zeus911 detector repos are the same files.

### Cited Findings
- PBatch23888/clashroyale (2026-11-28 to 12-09, MIT): `units_tiles.onnx` (16.3 MB; MobileNetV4; 110 unit classes x 2 sides on a half-tile grid with foot offsets; trained on synthetic frames + KataCR data), `card_embedder.onnx` (1.2 MB, 183 card art vectors), OCR for tower HP, timer, elixir. All uint8 NHWC — [card](https://huggingface.co/PBatch23888/clashroyale)
- Downloaded units_tiles.onnx (sha256 65600908…7d3c67; input [1,480,352,3], outputs tile_probs [1,220,64,36] and foot_offsets [1,2,64,36]) and card_embedder.onnx (54e92ad9…9bb9e4) to `/tmp/claude-0/s/277241033944/scratchpad/candidatos/buildabot_detectores/`; statically inspected only. The card states a 489x368 input, the file takes 480x352 (mismatch) — [repo](https://huggingface.co/PBatch23888/clashroyale)
- zeus911/clash-royale-detector (12-27) v10/best.pt has the same LFS hash (d0e19e80…) as JANOWN and SudhishNeel — [zeus911 tree](https://huggingface.co/api/models/zeus911/clash-royale-detector/tree/main/v10), [JANOWN tree](https://huggingface.co/api/models/JANOWN/clash-royale-detector/tree/main/v10)
- ModelScope has isLinXu/rf100-vl-clashroyalechardetector (a dataset, 2025-04) — [ModelScope](https://www.modelscope.cn/datasets/isLinXu/rf100-vl-clashroyalechardetector)

### Inferences
- The BuildABot detector's output (unit class per tile with foot position) is close to what a simulator-mirroring pipeline needs; compare it on our own recorded frames before adopting.

### Gaps
- No mAP or real-screen accuracy published for these detectors in what was read; no comparison against our current detector was run.
