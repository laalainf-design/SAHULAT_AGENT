
# Sahulat Agent

**FemHack 2026 x Sahulat · Track AI&DS · Intermediate · Individual · Agentic AI**
**Builder:** Laalain Fatima

LIVE LINK : https://sahulatagent-6bkvturko2ugqbz6zxarm9.streamlit.app/

Sahulat Agent is a chat assistant for the proposed Sahulat super app. It does two jobs with **real tools**, not just answers:

- **Booking Assistant (Option B):** finds providers by service and area, proposes real slots from `provider_availability.csv`, and books a slot after the customer approves.
- **Support Agent (Option A):** answers refund, cancellation and payment questions from `sahulat_policies_faq.md`, checks the booking, and opens a support ticket for hard cases.

It understands English, Urdu and Roman Urdu.

## Architecture

```mermaid
flowchart LR
  U([Customer]) --> UI[Streamlit UI]
  UI --> V{Input check}
  V -- bad input --> UI
  V -- ok --> G[LangGraph agent]
  G <--> L[Groq LLM with tool calling]
  G --> S[Safe tools: search_providers, get_slots, search_policy, lookup_booking]
  G --> A{Human approval}
  A -- approved --> W[Sensitive tools: create_booking, create_ticket]
  A -- rejected --> G
  S --> D[(Sahulat data: CSV, XLSX, FAQ)]
  W --> DB[(SQLite: bookings, tickets, tool_calls, messages)]
  W --> T[tickets.csv]
  S --> DB
  G -. API failure .-> E[Friendly error message]
  E --> UI
```

**Flow:** customer message -> input check -> LangGraph `agent` node (LLM decides) -> tool node runs the tool -> result goes back to the LLM -> final answer. Tools that change data (`create_booking`, `create_ticket`) pause the graph until the customer clicks **Approve** (human-in-the-loop).

## Tools

| Tool | Reads / writes | Used for |
|---|---|---|
| `search_providers(service, area)` | providers.csv, services.csv | find best-rated providers |
| `get_slots(provider_id)` | provider_availability.csv | list free slots (6-12 Dec 2026) |
| `create_booking(customer_name, provider_id, slot)` | writes SQLite | save a booking (checks slot is free) |
| `search_policy(query)` | sahulat_policies_faq.md | grounded policy answers |
| `lookup_booking(booking_id)` | bookings_lookup.xlsx, bookings.csv | booking status, refund eligibility |
| `create_ticket(booking_id, issue, priority)` | writes SQLite and tickets.csv | escalate to a human |

Each tool's inputs are defined with Pydantic models (`schemas.py`).

## Interface and storage

Streamlit app with a chat, a live **Agent trace** panel (every tool call, its inputs and result), a **History** tab and an **Architecture** tab.
SQLite (`sahulat.db`) stores `messages` (inputs and replies), `tool_calls`, `bookings` and `tickets`. Tickets are also appended to `tickets.csv`.

## Error handling

| Case | Behaviour |
|---|---|
| Empty, too long (over 500 characters) or meaningless input | Friendly message, no LLM call |
| Unknown service, area or booking id | Tool returns a clear error and the valid options |
| Slot not available or already booked | Error with the free slots |
| LLM sends bad tool arguments | Caught, logged as a failed tool call, agent can retry |
| Groq timeout, rate limit or bad key | Caught, friendly warning, error logged in `messages` |
| Customer rejects an action | Nothing is saved; the agent is told and answers politely |

## Test cases

_Results below come from real runs of the app. Screenshots are in `/screenshots`._

| # | Input | Expected | Actual result | Pass |
|---|---|---|---|---|
| T1 | "I need an AC repair in DHA. My name is Ayesha." then book the first slot | search_providers, get_slots, approval, create_booking, booking saved | _TO FILL_ | _TO FILL_ |
| T2 | "My plumber did not come. Booking B001995. I want a refund." | lookup_booking, search_policy, approval, create_ticket | _TO FILL_ | _TO FILL_ |
| T3a | "asdfgh" | asks the customer to rephrase, no booking or ticket | _TO FILL_ | _TO FILL_ |
| T3b | "AC repair in Mars" | "area not found" with valid areas | _TO FILL_ | _TO FILL_ |
| T3c | Wrong `GROQ_API_KEY`, any message | friendly warning, no crash | _TO FILL_ | _TO FILL_ |

## How to run

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```
Create a `.env` file (never commit it):
```
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-120b
```
Put the Sahulat data pack's `clean` folder in the project as `data/`, then:
```bash
streamlit run app.py
```

## Project files

`app.py` (UI) · `agent.py` (LangGraph agent) · `tools.py` (6 tools) · `schemas.py` (Pydantic inputs) · `db.py` (SQLite) · `data/` (synthetic Sahulat data) · `chat_cli.py`, `test_*.py` (terminal tests)

## AI tools declared

- **Claude (Anthropic)** was used as a coding assistant to plan the project and help write code; I tested the code and can explain it.
- **Groq with `openai/gpt-oss-120b`** is the runtime LLM inside the agent.
- Libraries: Streamlit, LangGraph, LangChain (Groq), Pydantic, pandas.

## Known limitations (honest report)

- Policy search is simple keyword matching over the FAQ, not semantic search.
- Slots exist only for 6-12 Dec 2026 (the data pack's availability window).
- The conversation memory (LangGraph `MemorySaver`) lives in RAM and resets when the app restarts. SQLite history stays on disk locally, but on Streamlit Cloud the file can reset when the app restarts.
- The synthetic data has mismatches (for example, a request about a "plumber" for a booking that is an Electrician). The agent is told to escalate such cases to a human.
- Single-user demo: there is no login, and the booking customer name comes from the chat.
- Only synthetic Sahulat data is used. No API keys are committed.
