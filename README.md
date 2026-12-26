# Twiggy Genie
Food ordering from any MCP client or from Genie, Twiggy's web agent.

- Live app: https://twiggy-dusky.vercel.app
- API docs: https://twiggy-dusky.vercel.app/docs
- MCP (Streamable HTTP): https://twiggy-dusky.vercel.app/mcp

## Get a test token
    POST /api/eval/token
    {"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}
Use the returned token as `Authorization: Bearer <token>` in your MCP client.

## Tools
search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order

## Run locally
    pip install -r requirements.txt
Put MONGO_URL, LLM_API_KEY and LLM_MODEL in `.env`, then:

    python -m app.seed
    uvicorn app.main:app --reload
    python -m pytest
    Tests: pip install -r requirements-dev.txt, then python -m pytest

## Evals
    python evals/run_evals.py https://twiggy-dusky.vercel.app
Run between 10:00 and 23:00 IST, when restaurants are open. It saves progress and resumes.

<!--results-->
| Metric | Value |
|---|---|
| Intents run | 31 |
| Task success | 23/31 |
| Constraint violations | 3 |
| Average tool calls | 2.2 |
| Average latency (s) | 9.8 |
| Tokens in / out | 99191 / 21516 |
| Models used | openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b |
| Cost | free plan, $0 |
<!--end-->
Results were recorded before the empty-reply retry was added. Known issues: the model can still substitute a different dish, and sometimes asks an extra question. The 30-minute delivery and spice requests are not checked by the script. "Spice House 7" is not in the dataset, so intent 6 did not test injection.

## Assumptions and limits
- Delivery ETA is prep time plus straight-line travel at 20 km/h, from the city centre if no location is set.
- Order status is simulated from elapsed time (delivered after 10 minutes).
- One restaurant per cart.
- The LLM runs on a free plan with tight rate limits.
- No preference memory, pushed live tracking or group orders.
- Bonus: Hinglish, and voice input and output (Chrome).
