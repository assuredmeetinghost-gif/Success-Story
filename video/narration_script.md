# Meridian: narration script (final)

Spoken over the video `meridian_story.mp4` (3:17). Each line is one on-screen build step; timestamps are when the voice starts.


## Slide 1: Title

- `0:00` Meridian stopped guessing demand, and got its sales back. This is the story of a 25-week turnaround in demand forecasting, built together with Meridian's merchandising teams.

## Slide 2: 1 · The problem

- `0:14` When we started, Meridian wasn't really forecasting demand. It was guessing.
- `0:19` Forecast accuracy was just 51%.
- `0:23` Nearly one in four products, 23% of SKUs, was out of stock every single week.
- `0:30` That cost Meridian AED 14.2 million in lost sales in just 12 months.
- `0:36` Empty shelves looked like a supply problem. They weren't. The real problem was how demand was being forecast.

## Slide 3: 2 · The diagnosis

- `0:44` Here's how we proved it.
- `0:46` First, we sized the risk: what those weekly stock-outs were costing in lost sales.
- `0:52` Then we tested the obvious explanation. Supply against orders was 99.6%, so what was ordered was arriving. The problem was the orders themselves.
- `1:03` Next, we tested the forecasts behind those orders against actual sales. That's where the gap was.
- `1:10` The root cause was feeler-based re-ordering. Salespeople placed orders on gut feel, with no sales history, no seasonal patterns, and systems that weren't connected.

## Slide 4: 3 · The solution

- `1:22` So we replaced gut feel with a comprehensive demand-forecasting tool built on SAP, with the potential to reach 96% accuracy.
- `1:33` It starts with Meridian's own SAP data: sales, stock and orders.
- `1:38` It analyses sales history and adjusts for seasonal variation.
- `1:44` It also handles new products. Even with no sales history, they can be forecast and brought into the supply chain.
- `1:52` Finally, it recommends orders. Fast-moving, low-risk items move through quickly. High-cost, high-risk or unusual orders go to a person. Reviewing only those exceptions will cut ordering effort by about 75%.
- `2:07` We deployed in phases. First we diagnosed the problem, then we designed the model and linked it to SAP.
- `2:15` We didn't ask Meridian to bet 42 stores on a promise. We proved the gains in six stores first.
- `2:22` Then we rolled out to all 42. End to end, the model was implemented, fine-tuned and stabilised in 25 weeks, on schedule and without disruption.
- `2:33` That took strong backing from the Head of Supply Chain, the General Manager and the store teams.

## Slide 5: 4 · The impact

- `2:40` So, what does this mean for Meridian?
- `2:43` Forecast accuracy has climbed from 51% to 84% in the last six months. The trend points to 90% in the next six months, and 96% over the long term.
- `2:56` Meridian has already recovered AED 11.3 million in the first two quarters. Building on that, the potential is about AED 175 million in added revenue over five years.
- `3:11` Meridian stopped guessing demand. Now it knows.

## What changed from your transcript

- **Fixed transcription errors**: "Stockholm situation" → stock-out, "meridium" → Meridian, "feeler based the audience system" → feeler-based re-ordering, and similar.
- **Supply against order: 99.6%**, as on slide 3. The transcript says "96", so please confirm which is right.
- **Removed the repetition** you flagged yourself ("we should not repeat"). Slide 2 states the conclusion, and slide 3 now *proves* it without restating it.
- **Added the impact slide**, which the transcript never reaches: AED 11.3M recovered so far and a *potential* AED 175M over five years.
- **Kept your claims that aren't on the slides**: ~75% less ordering effort, and credit to the Head of Supply Chain, the GM and the store teams.
- **Removed anything unsupported**, e.g. "from day one" and "straight through".

## Rebuild

`source/build.py` turns `deck.pptx` + `source/script.json` into the video. It renders each build step with LibreOffice, voices it with Kokoro TTS (open source, run locally), and assembles it with ffmpeg. Edit `script.json` and rerun to change wording, timing or voice (e.g. `python build.py bm_george 1.0 out`).
