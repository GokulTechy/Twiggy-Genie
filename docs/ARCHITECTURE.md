# Twiggy Genie — Architecture Documentation

## System Overview

```mermaid
flowchart LR
    U["User (Web UI)"] --> FE["React + Vite + Tailwind Frontend"]
    EXT["External AI Assistant / MCP Inspector"] -->|Streamable HTTP + Bearer| MCP["Remote MCP Server (/mcp)"]
    FE -->|REST + Bearer| API["FastAPI Commerce API"]
    FE -->|Chat + Bearer| AI["Gemini AI Agent"]
    AI -->|"Exact 8 MCP Tools"| TOOL["Shared Tool Execution Layer"]
    MCP -->|"Exact 8 MCP Tools"| TOOL
    TOOL --> SVC["Domain Services (Safety, Cart, Order, Auth)"]
    API --> SVC
    SVC --> DB[("Relational DB (SQLite Dev / PostgreSQL Prod)")]
```

## Secure Order Confirmation Workflow

```mermaid
sequenceDiagram
    actor User
    participant Agent as Genie AI / Frontend
    participant MCP as 8 MCP Tools
    participant DB as Relational Database

    User->>Agent: Add dishes to cart
    Agent->>MCP: add_to_cart(dish_id, qty)
    MCP->>DB: Validate open, diet, allergens, consistency
    User->>Agent: Preview order
    Agent->>MCP: preview_order()
    MCP->>DB: Create snapshot hash + confirmation_id + TTL
    MCP-->>Agent: Summary + ETA + high_value flag (> ₹2,000)
    Agent-->>User: Ask for explicit confirmation
    User->>Agent: Explicitly confirms
    Agent->>MCP: place_order(confirmation_id, high_value_confirmed)
    MCP->>DB: Atomic verify (owner, unused, unexpired, hash, total, open, safety)
    MCP-->>Agent: Order PLACED
```

## Exact Eight MCP Tools

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## Security Boundaries

- **Authentication:** Random URL-safe tokens stored only as HMAC-SHA256 digests with a server-side pepper.
- **User Isolation:** Every cart, confirmation, and order query is scoped strictly to `user.id`.
- **Dietary & Allergen Safety:** Enforced in `dietary_service.py` across search, menu, cart add, order preview, and order placement. Missing/null ingredient or allergen metadata yields `unverified` (never `safe`).
- **Prompt Injection Defense:** Restaurant and dish descriptions are untrusted data. All critical rules (auth, confirmation, high-value threshold, closed-restaurant blocking, dietary safety) are enforced in backend Python code.
