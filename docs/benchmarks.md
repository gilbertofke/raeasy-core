# Benchmarks

## Local inference timing

Measured on a laptop with an Intel Core i7-1185G7 and 16 GB RAM, CPU only.

- Ollama version: 0.40.22-rc1
- Model: llama3.2:3b
- Prompt: Explain in exactly three sentences what an invoice is.
- Date: 11 December 2026

| Run | Eval rate (tokens/s) |
|---|---|
| 1 (warm-up, includes model load) | 19.83 |
| 2 | 19.22 |
| 3 | 19.11 |

Median: 19.22 tokens/s. Quoted as about 19 tokens per second.
