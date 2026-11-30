# Meridian: animated 5-minute story video

`Meridian_Story_Animated_5min.mp4` (5:02, 1080p, H.264 High + AAC, captions built in). The video is delivered separately and is not stored in this public repo.

## Narration (timestamp = when the line starts)


### Opening

- `0:01` Store after store. Shelf after shelf. And every re-order, a decision.
- `0:08` At Meridian, those decisions were being made by feel, not by data.
- `0:14` This is the story of how Meridian stopped guessing demand.
- `0:18` A 25-week turnaround, built together with Meridian's own teams.

### 1 · The problem

- `0:25` Guessing had a price. Three numbers show just how high.
- `0:30` First, forecast accuracy. Just 51%.
- `0:36` Second, availability. Every week, close to 23% of products were out of stock. Nearly one in four.
- `0:45` And third, the cost. AED 14.2 million in lost sales. In just twelve months.
- `0:54` Empty shelves looked like a supply problem. That was the obvious suspect.
- `1:01` It was the wrong one. The real problem was demand forecasting, and the re-ordering built on it.

### 2 · The diagnosis

- `1:11` How did we know? We worked it through in four steps.
- `1:16` First, we sized the risk: what those empty shelves were costing in lost sales.
- `1:22` Then we tested the obvious explanation. If supply were the problem, orders would be arriving short.
- `1:30` They weren't. Supply against orders stood at 99.6%. Almost everything Meridian ordered arrived.
- `1:40` That left one suspect: the orders themselves. Next, we compared the forecasts behind them with actual sales. That is where the gap was.
- `1:51` And what was the root cause?
- `1:55` Feeler-based re-ordering. There was no science behind the orders. They were placed on systems that were not connected, without sales history, and without seasonal patterns.
- `2:08` The problem was the process, not the people. It gave the teams nothing better than instinct.

### 3 · The solution

- `2:17` So we replaced instinct with evidence. We built a comprehensive demand forecasting tool on SAP, with the potential to reach 96% accuracy.
- `2:30` It starts with Meridian's own SAP data: sales, stock, and orders.
- `2:36` It studies the sales history.
- `2:39` It adjusts for seasonal variation.
- `2:41` And for new products, with no history to go on, it can still forecast demand, and bring them into the supply chain.
- `2:50` Then it recommends the order. Fast-moving, low-risk items move quickly through. Higher-cost or higher-risk items, and unusual orders, go to a person for approval.
- `3:03` Because people review only the exceptions, ordering effort is expected to fall by about 75%.
- `3:13` We did not switch it on overnight. We diagnosed the root cause, then designed the model and its link to SAP.
- `3:23` Next, we piloted the tool in six stores.
- `3:27` Then we rolled it out to all 42.
- `3:31` In 25 weeks, the model was implemented, fine-tuned, and stabilized. It was delivered on the timeline we committed to, without a hitch.
- `3:42` It was a truly coordinated effort, and only possible because of the people behind it. The Head of Supply Chain. The General Manager. And the field and retail teams.

### 4 · The impact

- `3:58` So, what does this mean for Meridian?
- `4:02` Forecast accuracy started at 51%. Through the pilot and the rollout, it climbed, step by step. Today, it stands at 84%.
- `4:14` That is a jump of 33 points, in just six months.
- `4:20` And the trend clearly shows it can go higher: to 96%, or above.
- `4:27` At that level, the potential added revenue is about 35 million a year.
- `4:34` Over five years, assuming the rest of the business holds steady, that is a potential AED 175 million.

### Close

- `4:46` From 51%, to 84%. From instinct, to evidence.
- `4:53` Meridian stopped guessing demand.
- `4:56` Now,
- `4:58` it knows.

## How it is built

1. `story.json`: narration beats, each with the animation cues it triggers (`name@word^preroll` anchors a cue to a spoken word) and the pause after it.
2. `gen_vo.py`: voices each beat with Supertonic 3 (open-source TTS, voice 6, run locally), best-of-N with adaptive pacing. Each take is checked with Whisper (words, numbers, pace, no hitch inside numbers).
3. `make_tl.py`: timeline of beats, scenes and cues.
4. `index.html`: the five slides rebuilt in HTML/SVG (same text, colours, chart data, icons; Space Grotesk + Inter), animated as a pure function of time.
5. `render.js`: Playwright renders every frame at 30 fps. `music.py` synthesises a quiet ambient bed. `assemble.py` mixes, ducks the music under the voice, normalises to -16 LUFS, writes captions and muxes the MP4s.
