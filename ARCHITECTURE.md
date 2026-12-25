# Architecture
    Browser (Genie UI) -> /api/chat -> agent.py -> LLM (Groq)
                                          | MCP over HTTP (in process)
    MCP client --------------------->   /mcp  -> service.py + rules.py -> MongoDB
    REST client -------------------->   /api  ----^

One FastAPI app on Vercel; data in MongoDB Atlas (restaurants, dishes, users, tokens,
carts, confirmations, orders, chats, pending).

## Decisions
- **Rules in code:** diet, allergens and opening hours are checked at add, preview and place.
- **Confirmation id:** stored server-side, tied to one user and cart, 5 minutes, single use.
- **Agent cannot order:** the LLM is not given place_order. Code calls it after a clear yes.
  Totals above the budget or ₹2,000 need a second yes.
- **Injection:** restaurant descriptions are never returned by any tool.
- **Ask or act:** the prompt tells the model to ask one question when a request is ambiguous.
  This is model behaviour, so evals measure it.
- **Stateless MCP:** suits serverless hosting.

## Limit
An outside MCP client can call preview and place by itself. The server proves a preview
happened, not that a human agreed.
