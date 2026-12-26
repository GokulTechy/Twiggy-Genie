# Twiggy Genie — Architecture Documentation

## 1. System Overview

```mermaid
flowchart LR
    U["User (Web UI)"] --> FE["React + Vite + Tailwind + Three.js Frontend"]
    EXT["External AI Assistant / MCP Inspector"] -->|Streamable HTTP + Bearer| MCP["Remote MCP Server (/mcp)"]
    FE -->|REST + Bearer / SSE| API["FastAPI Commerce API"]
    FE -->|SSE Chat + Bearer| AI["Gemini AI Agent (gemini-3.5-flash-lite)"]
    AI -->|"Exact 8 MCP Tools"| TOOL["Shared Tool Execution Layer"]
    MCP -->|"Exact 8 MCP Tools"| TOOL
    TOOL --> SVC["Domain Services (Safety, Hours, Cart, Order, Group, Auth)"]
    API --> SVC
    SVC --> DB[("Relational DB (SQLite Dev / PostgreSQL Prod)")]
    SVC --> W["Open-Meteo Live Weather API"]
```

## 2. Data Model

| Table | Purpose | Key Columns & Constraints |
|---|---|---|
| `users` | Auth, profile & dietary rules | `id`, `email` (unique), `password_hash` (PBKDF2), `token_hash` (HMAC-SHA256 unique), `address`, `diet`, `allergens` (JSON), `city`, `budget` |
| `restaurants` | Official dataset (`R001`–`R120`) | `id` (PK), `name`, `description` (untrusted), `city`, `cuisine`, `rating`, `opening_hours`, `is_open`, `delivery_information` (`lat`/`lng`) |
| `dishes` | Official dataset (`D0001`–`D3000`) | `id` (PK), `restaurant_id` (FK), `name`, `price`, `dietary_type`, `is_jain_friendly`, `allergens` (JSON), `preparation_time_minutes`, `raw_metadata` (`spice_level`) |
| `carts` / `cart_items` | Per-user single-restaurant cart | `user_id` (unique FK), `restaurant_id`, `(cart_id, dish_id)` unique |
| `orders` / `order_items` | Immutable order snapshots | `id`, `user_id` (FK), `status` (`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` / `CANCELLED`), `eta_minutes`, `delivery_address`, `high_value_confirmed` |
| `order_confirmations` | Anti-replay checkout tokens | `id`, `user_id`, `cart_snapshot_hash` (SHA-256), `total_amount`, `requires_high_value_confirmation`, `expires_at`, `used_at`, `invalidated_at` |
| `group_carts` / `group_cart_items` | Shareable collaborative cart | `join_code` (`TWG-XXXX`), `host_user_id`, `restaurant_id`, `member_name`, `member_diet`, `member_allergens` |

## 3. Secure Order Confirmation Workflow

```mermaid
sequenceDiagram
    actor User
    participant Agent as Genie AI / Frontend
    participant MCP as Exact 8 MCP Tools
    participant DB as Relational Database

    User->>Agent: Add dishes to cart
    Agent->>MCP: add_to_cart(dish_id, qty)
    MCP->>DB: Validate open now (IST), diet, allergens, single restaurant
    User->>Agent: Preview order
    Agent->>MCP: preview_order()
    MCP->>DB: Save SHA-256 snapshot hash + confirmation_id + TTL
    MCP-->>Agent: Summary + Haversine ETA + high_value flag (> ₹2,000)
    Agent-->>User: Ask for explicit confirmation
    User->>Agent: Explicitly confirms
    Agent->>MCP: place_order(confirmation_id, high_value_confirmed)
    MCP->>DB: Atomic verify (owner, unused, unexpired, hash, total, open now, safety)
    MCP-->>Agent: Order PLACED (+ live SSE push to chat)
```

## 4. Exact Eight MCP Tools

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## 5. Key Trade-Offs & Design Decisions

- **Code-enforced `confirmation_id` vs prompt-only confirmation:** Storing snapshot-bound single-use tokens in SQL adds one extra table and DB lookup, but guarantees neither LLM hallucinations nor prompt injections can place unconfirmed, replayed, tampered, or high-value (`> ₹2,000`) orders.
- **SQLite locally / PostgreSQL in production:** SQLAlchemy ORM keeps local setup zero-config while deploying cleanly to managed PostgreSQL via `DATABASE_URL` (`render.yaml`).
- **Incremental `add_to_cart`:** Keeps the exact 8-tool MCP contract without adding an extra `update_cart_item` tool; tool descriptions and system rules explicitly clarify incremental quantity semantics (`"make it two"` when 1 is in cart → `quantity=1`).
- **In-memory SSE broadcaster & weather cache:** Keeps latency low with zero Redis/broker overhead for single-instance deployment; trade-off is that multi-worker scaling would swap the queue for Redis pub/sub.
- **Browser-native Web Speech API & SVG delivery animation:** Zero extra API keys or heavy video files; works smoothly across desktop and mobile with `prefers-reduced-motion` support.
