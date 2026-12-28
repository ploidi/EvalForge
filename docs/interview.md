# Technical interview preparation

## One-minute answer

**How can excluding failed calls change the ranking?**

“If I drop failed calls, I'm measuring correctness conditional on obtaining a response. That can change the ranking. In EvalForge's replay, the baseline passes 15 of the 20 scheduled cases, or 75%. If I remove just the two timeouts, it looks like 83.3%. Suppose a second system completes all 20 cases and passes 16. It has 80% task success and serves users better on this dataset, but the filtered calculation would put the first system ahead. I keep all scheduled cases in task success and publish a separate call error rate with counts for timeouts and provider errors. That lets me discuss response quality and reliability using the same sample. The demo uses synthetic fixtures, so the numbers validate the metric and the regression detector.”

## Questions and answers

**How do you make runs reproducible?**

Version the dataset, prompt, replay file and scoring behavior. Match fixtures using both input fingerprints. Build the engine record without timestamps or UUIDs. Persist those separately so two identical executions can coexist in history.

**How do you compare two runs fairly?**

Keep the provider fixed in a prompt-only experiment and use identical cases and scoring semantics. Join by stable case ID. Report overall movement alongside pass-to-non-pass and non-pass-to-pass counts so offsetting changes are visible.

**Why are accuracy and format compliance separate?**

A JSON response can contain the correct values with an unexpected key. Downstream consumers can reject it even though its content is correct. The run reports both and requires both to pass.

**Why is an unknown cost distinct from zero?**

Zero is a known value. Missing prices or token counts prevent a complete estimate. EvalForge retains unknown values and publishes measurement coverage rather than filling gaps with zeros.

**What happens when a provider fails partway through a run?**

A timeout or ordinary provider exception produces a case record and the run continues. SQLite writes the completed snapshot in one transaction. This local design has no resume checkpoint for an interrupted process.

**How would you add a real provider?**

Implement the async adapter interface. Normalize its response, usage, measured latency and error status. Use a server-side secret, an explicit deadline, a configured spend cap and reviewable pricing metadata. Validate mappings with stubbed SDK tests first.

**Where does the evaluator fall short?**

Text matching cannot judge paraphrases or ambiguous requests. The curated dataset is small. A follow-up could use blinded human review, broader language coverage and an approved fixed budget for measuring real providers.

## Live walkthrough

Show the regression acceptance test, then open TR-03 in the dashboard. Explain why the baseline timeout calls count toward 20, and why the latency chart and illustrative rates cannot be used to rank real providers.
