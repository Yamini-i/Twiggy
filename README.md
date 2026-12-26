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

## Evals
    python evals/run_evals.py https://twiggy-dusky.vercel.app
Run between 10:00 and 23:00 IST, when restaurants are open. It saves progress and resumes.

<!--results-->
| Metric | Value |
|---|---|
| Intents run | 14 |
| Task success | 13/14 |
| Constraint violations | 0 |
| Average tool calls | 2.6 |
| Average latency (s) | 10.5 |
| Tokens in / out | 50530 / 6371 |
| Cost | free plan, $0 |
<!--end-->

## Assumptions and limits
- Delivery ETA is prep time plus straight-line travel at 20 km/h, from the city centre if no location is set.
- Order status is simulated from elapsed time (delivered after 10 minutes).
- One restaurant per cart.
- The LLM runs on a free plan with tight rate limits.
- No preference memory, pushed live tracking or group orders.
- Bonus: Hinglish, and voice input and output (Chrome).
