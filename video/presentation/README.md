# Meridian: recorded presentation (5:05)

`Meridian_Presentation.mp4`: your five slides, presented. Click builds and a laser pointer follow the talk. Voice only, no music. The captions are an optional track, off by default, with the same text in `Meridian_Presentation.srt`. The video is delivered separately and is not stored in this public repo.

## The talk (timestamp = when the line starts)


### Slide 1 · Title

- `0:01` Hello everyone, and thank you for your time.
- `0:04` Today I'd like to take you through the status of the demand forecasting initiative we've been leading at Meridian.
- `0:12` In short, Meridian has stopped guessing demand. Over the next few minutes, I'll show you how we got there, and what it means for the business.
- `0:22` This was a 25-week programme, built together with Meridian's own teams.

### Slide 2 · The problem

- `0:27` Let's start with where Meridian was.
- `0:30` Put simply, demand wasn't being forecast. It was being guessed. And three numbers show what that meant for the business.
- `0:39` First, forecast accuracy was just 51%.
- `0:43` Second, close to 23% of products were out of stock every week. That's nearly one in four.
- `0:50` And third, Meridian lost AED 14.2 million in sales over twelve months.
- `0:57` Now, when shelves are empty, the natural assumption is that it's a supply problem.
- `1:03` As you can see at the bottom of the slide, it wasn't. The problem was demand forecasting, and the re-ordering that depended on it.

### Slide 3 · The diagnosis

- `1:13` So how did we reach that conclusion? We worked through it in four steps.
- `1:18` First, we estimated the risk: what those empty shelves were costing in lost sales.
- `1:24` Second, we tested the obvious explanation. If supply were the problem, orders would be arriving short.
- `1:32` They weren't. Supply against orders was 99.6%. Almost everything Meridian ordered arrived.
- `1:41` Third, we compared the forecasts behind those orders with actual sales. That's where we found the gap: the 51% you saw on the previous slide.
- `1:52` And fourth, the root cause: feeler-based re-ordering.
- `1:56` Orders were placed without sales history, without seasonal patterns, and on systems that weren't connected to each other.
- `2:05` I want to be clear: this was a process problem, not a people problem. The teams simply had nothing better than instinct to work with.

### Slide 4 · The solution

- `2:16` That brings me to the solution: we replaced instinct with evidence.
- `2:20` We built a comprehensive demand forecasting tool on SAP, with the potential to reach 96% accuracy.
- `2:29` The top row shows what the tool does. It starts with Meridian's own SAP data: sales, stock, and orders.
- `2:37` It studies the sales history.
- `2:40` It adjusts for seasonal variation.
- `2:42` And it handles new products, even when there's no history to go on, so they can be forecast and brought into the supply chain.
- `2:52` Finally, it recommends the order. Fast-moving, low-risk items move quickly through. Higher-cost or higher-risk items, and unusual orders, go to a person for approval.
- `3:05` Because people only review the exceptions, we expect ordering effort to fall by about 75%.
- `3:13` The bottom row shows how we deployed it. We diagnosed the root cause, then designed the model and its link to SAP.
- `3:22` Next, we piloted the tool in six stores.
- `3:25` And then we rolled it out across 42 stores.
- `3:29` In 25 weeks, the model was implemented, fine-tuned, and stabilized, on schedule, and without any hiccups.
- `3:38` And I'd like to thank the people who made that possible: the Head of Supply Chain, the General Manager, and the field and retail teams.

### Slide 5 · The impact

- `3:49` So, what does this mean for Meridian?
- `3:53` On the left is forecast accuracy. We started at 51%. Through the pilot and the rollout, it climbed steadily, and today it stands at 84%.
- `4:05` That's an improvement of 33 points in about six months.
- `4:09` And the trend clearly shows it can go higher, to 96% or above.
- `4:15` On the right, you can see what that could be worth. At that level of accuracy, the potential added revenue is about AED 35 million a year.
- `4:25` Over five years, assuming the rest of the business holds steady, that is a potential AED 175 million, the number you see in the headline.
- `4:38` So, to sum up. The problem was demand forecasting, not supply. The tool is now in place across 42 stores. Accuracy stands at 84%, with the potential to reach 96%.
- `4:53` As I said at the start, Meridian has stopped guessing demand.
- `4:58` And that's where the initiative stands today.
- `5:02` Thank you.

## How it is built

`story.json` holds the talk: each line, the click builds and laser moves it triggers (anchored to spoken words), and the pause after it. `gen_vo.py` voices each line (Supertonic 3, run locally) and keeps only takes Whisper hears word-for-word. `make_tl.py` builds the timeline. `present.html` shows the slides with fade builds and a hand-like laser pointer. `render.js` renders 30 fps frames, and `assemble.py` masters the voice (-16 LUFS, light room tone) and muxes an H.264/AAC MP4 with captions off by default.
