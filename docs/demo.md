# 90-second demo

[Watch the captioned dashboard walkthrough](media/evalforge-demo.gif)

| Time | Screen | Narration |
| --- | --- | --- |
| 0:00–0:12 | Empty workspace | “EvalForge evaluates prompt changes against a versioned, synthetic dataset. Load demo records two local Atlas Replay runs.” |
| 0:12–0:34 | Comparison and outcomes | “The baseline passes 15 of 20 tasks. Three answers fail and two time out, so success is 75%. The candidate passes 13, or 65%. The chart shows recorded simulated latency.” |
| 0:34–0:54 | TR-03 | “The baseline identifies the Turkish reservation request correctly. The candidate returns the change-request label. The text rule marks it as a regression.” |
| 0:54–1:10 | TR-08 | “The second case asks whether the workshop is online. The candidate fixture changes the correct information label to the same incorrect label.” |
| 1:10–1:30 | Run history and exports | “SQLite retains both runs. The dashboard can download the pair or an individual run in JSON or CSV. Atlas pricing is unknown. Orbit's prices and all telemetry are illustrative.” |

Start the app from the README and select **Load demo** to reproduce the walkthrough. The screenshots use live local dashboard states from Chromium and replay fixtures.
