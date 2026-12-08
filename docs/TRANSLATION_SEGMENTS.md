# Phase 3C — bounded local translation

Long text blocks are divided at paragraph, sentence or whitespace boundaries, preserving source slices exactly. Common fenced code, inline code, math and pipe-table lines are protected against internal splitting. Overlong indivisible regions fail instead of silently truncating. This is a conservative character budget (default 1800 characters and 700 characters of preceding translated context), not a measured model tokenizer or a full Markdown parser. Some unusual markup can require manual source editing or a larger configured limit. Model output is joined as paragraphs; exact typographic layout is not promised.

All segments must succeed; partial block results are not published as successful. Successful primary local segment requests can reuse the existing cache. Selected-block retry bypasses cache reads. Cancellation is checked between requests; an in-flight model request may finish. Context is bounded and updated within blocks and across paragraphs/pages; it is not semantic chapter retrieval. Local Ollama remains the default with cloud disabled by default.

Checkpoint identity includes the new budgets and engine revision. Real model benchmark and air-gap acceptance remain outstanding. Export adapters are a separate step.
