# Token usage and cost — scored1

Generated from the usage ledgers of the listed runs only. 

Counting rules: a *call* is one provider request (retries and failed requests included). A cache hit is not a call; its tokens are shown as *replayed* (taken from the originating call in these ledgers). Tokens are provider-reported; calls without reported usage are counted as *unknown*, never as zero. Cost uses only explicitly supplied, verified prices.

## Run `scored1` (purpose: scored)

| model | role | calls | ok | failed | retries | cache hits | input tokens | output tokens | total | calls w/o usage | p50 latency s | p95 latency s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b | agent | 220 | 124 | 96 | 0 | 16 | 242305 | 47401 | 289706 | 95 | 0.959 | 1.944 |
| groq:qwen/qwen3.8-27b | agent | 190 | 77 | 113 | 15 | 11 | 178080 | 19892 | 197972 | 113 | 0.239 | 1.544 |
| nvidia/nemotron-3-ultra-550b-a55b | agent | 37 | 37 | 0 | 0 | 47 | 46545 | 13163 | 59708 | 0 | 8.094 | 11.941 |
| nvidia/nemotron-3.5-super-vl-120b-a12b | agent | 3017 | 1661 | 1356 | 1223 | 3420 | 2006626 | 446645 | 2453271 | 1315 | 1.788 | 7.085 |

## Totals across the listed runs

| model | role | calls | input tokens | output tokens | total tokens | calls w/o usage | replayed (cache) input/output | cache hits w/o origin | est. cost USD |
|---|---|---|---|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b | agent | 220 | 242305 | 47401 | 289706 | 95 | unknown | 7 | not established (no verified price) |
| groq:qwen/qwen3.8-27b | agent | 190 | 178080 | 19892 | 197972 | 113 | 30283/3947 | 0 | not established (no verified price) |
| nvidia/nemotron-3-ultra-550b-a55b | agent | 37 | 46545 | 13163 | 59708 | 0 | 53038/19643 | 0 | not established (no verified price) |
| nvidia/nemotron-3.5-super-vl-120b-a12b | agent | 3017 | 2006626 | 446645 | 2453271 | 1315 | unknown | 1515 | not established (no verified price) |

- Requests in the run: **500**
- Model calls: **3464** (6.93 per request)
- Input tokens: **2473556**; output tokens: **527101**; total: **3000657** (6001 per request, reported calls only)
- Calls with unknown usage: **1523** (excluded from token totals, not counted as zero)
- Cache hits whose originating call is not in these ledgers: **1522** (their production cost happened in another run; reported as unknown, not zero)
- Estimated total cost: **not established**

No per-token price for the provider endpoint was verified for this account, so no monetary estimate is given. Free or trial access is not reported as zero cost.
