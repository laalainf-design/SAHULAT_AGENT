# app.py - Sahulat Agent: the Streamlit interface (run with: streamlit run app.py)
import html
import os
import re
import sqlite3
import uuid

import pandas as pd
import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

st.set_page_config(page_title="Sahulat Agent", page_icon="🟢", layout="wide")

# On Streamlit Cloud the key lives in "Secrets"; copy it to an environment variable.
try:
    if "GROQ_API_KEY" in st.secrets:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
    if "GROQ_MODEL" in st.secrets:
        os.environ["GROQ_MODEL"] = st.secrets["GROQ_MODEL"]
except Exception:
    pass  # no secrets file locally: the .env file is used instead

try:
    from agent import graph
    from db import DB_PATH, save_message
except Exception as e:  # e.g. missing GROQ_API_KEY
    st.error(f"Setup problem: {e}\n\nCheck that GROQ_API_KEY is set in your .env file (or Streamlit Secrets).")
    st.stop()

# ------------------------------------------------------------------ styling
st.markdown("""
<style>
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.2rem; max-width: 1250px;}
.hero {background: linear-gradient(120deg,#0F766E 0%,#14B8A6 60%,#5EEAD4 100%); color: white;
       padding: 22px 28px; border-radius: 18px; margin-bottom: 14px;
       box-shadow: 0 8px 24px rgba(15,118,110,.25);}
.hero h1 {margin: 0; font-size: 2rem; color: white;}
.hero p {margin: 4px 0 0 0; opacity: .95; font-size: 1.02rem;}
.pill {display:inline-block; background: rgba(255,255,255,.2); border-radius: 999px;
       padding: 2px 12px; margin: 10px 6px 0 0; font-size: .8rem;}
.card {background: white; border: 1px solid #E3EAE8; border-radius: 14px; padding: 12px 14px; margin-bottom: 10px;
       box-shadow: 0 2px 8px rgba(0,0,0,.04);}
.card .t {font-weight: 700; color:#0F766E;}
.card code {font-size: .78rem; white-space: pre-wrap; word-break: break-word;}
.badge-ok {background:#DCFCE7; color:#166534; border-radius:8px; padding:1px 8px; font-size:.75rem; font-weight:600;}
.badge-bad {background:#FEE2E2; color:#991B1B; border-radius:8px; padding:1px 8px; font-size:.75rem; font-weight:600;}
.approve {background:#FFFBEB; border:2px solid #F59E0B; border-radius:14px; padding:14px 16px; margin:8px 0;}
.approve h4 {margin:0 0 6px 0; color:#B45309;}
.stat {background:white; border:1px solid #E3EAE8; border-radius:12px; padding:8px 10px; text-align:center;}
.stat b {display:block; font-size:1.4rem; color:#0F766E;}
.stat span {font-size:.72rem; color:#5B7470;}
div[data-testid="stChatMessage"] {background: white; border:1px solid #E3EAE8; border-radius:14px;}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ helpers
EXAMPLES = [
    ("❄️ AC repair in DHA", "I need an AC repair in DHA. My name is Ayesha."),
    ("🇵🇰 Roman Urdu", "Mujhe kal Clifton mein electrician chahiye, mera naam Sara hai."),
    ("🧾 Plumber didn't come", "My plumber did not come. Booking B001995. I want a refund."),
    ("📜 Refund policy", "What is your cancellation and refund policy?"),
]


def valid_input(text: str):
    """Check bad input BEFORE calling the LLM (saves time and money)."""
    text = (text or "").strip()
    if not text:
        return False, "Please type a message first."
    if len(text) > 500:
        return False, "Your message is too long (max 500 characters). Please shorten it."
    if not re.search(r"[A-Za-z؀-ۿ]", text):
        return False, "I could not understand that. Please write your request in words, e.g. 'AC repair in DHA'."
    return True, ""


def run_graph(graph_input, config):
    """Run the agent. If the AI service fails, show a friendly message instead of crashing."""
    try:
        result = graph.invoke(graph_input, config)
        last = result["messages"][-1]
        if isinstance(last, AIMessage) and last.content:
            save_message(config["configurable"]["thread_id"], "agent", last.content)
        return True
    except Exception as e:
        save_message(config["configurable"]["thread_id"], "error", str(e)[:300])
        st.session_state.notice = ("The AI service did not respond (network, limit or key problem). "
                                   "Please try again in a moment.")
        return False


def read_table(sql):
    try:
        with sqlite3.connect(DB_PATH) as con:
            return pd.read_sql_query(sql, con)
    except Exception:
        return pd.DataFrame()


def count(table):
    df = read_table(f"SELECT COUNT(*) AS n FROM {table}")
    return int(df["n"][0]) if not df.empty else 0


def badge(content: str):
    ok = "'ok': True" in content
    return '<span class="badge-ok">success</span>' if ok else '<span class="badge-bad">handled error</span>'


# ------------------------------------------------------------------ state
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "queued" not in st.session_state:
    st.session_state.queued = None
if "notice" not in st.session_state:
    st.session_state.notice = None

config = {"configurable": {"thread_id": st.session_state.thread_id}}
snapshot = graph.get_state(config)
messages = snapshot.values.get("messages", []) if snapshot.values else []
pending = bool(snapshot.next)          # True when the graph is paused waiting for approval

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### 🟢 Sahulat")
    st.caption("One app for everyday services")
    if st.button("➕ New chat", width="stretch"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.notice = None
        st.rerun()
    st.markdown("**Try an example**")
    for label, text in EXAMPLES:
        if st.button(label, width="stretch", disabled=pending):
            st.session_state.queued = text
            st.rerun()
    st.markdown("---")
    st.markdown("**Live database**")
    c1, c2 = st.columns(2)
    c1.markdown(f'<div class="stat"><b>{count("bookings")}</b><span>bookings</span></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="stat"><b>{count("tickets")}</b><span>tickets</span></div>', unsafe_allow_html=True)
    c3, c4 = st.columns(2)
    c3.markdown(f'<div class="stat"><b>{count("tool_calls")}</b><span>tool calls</span></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="stat"><b>{count("messages")}</b><span>messages</span></div>', unsafe_allow_html=True)
    st.markdown("---")
    st.caption("🗣️ English · اردو · Roman Urdu\n\n🛡️ Bookings and tickets need your approval.")

# ------------------------------------------------------------------ hero
st.markdown("""
<div class="hero">
  <h1>Sahulat Agent</h1>
  <p>Book a provider or get support. Just tell me what you need.</p>
  <p dir="rtl" style="font-size:1.1rem;margin-top:2px">گھر کی ہر ضرورت، ایک ایپ میں</p>
  <span class="pill">🔧 Real tool calls</span><span class="pill">🛡️ Human approval</span>
  <span class="pill">🗂️ Saved history</span><span class="pill">🌐 Urdu · Roman Urdu · English</span>
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ handle new input (before drawing)
typed = st.chat_input("Type here, e.g. 'AC repair in DHA' or 'mera refund chahiye'...", disabled=pending)
prompt = st.session_state.queued or typed
st.session_state.queued = None

if prompt:
    st.session_state.notice = None
    ok, why = valid_input(prompt)
    if not ok:
        st.session_state.notice = why
    else:
        save_message(st.session_state.thread_id, "user", prompt)
        with st.spinner("Agent is working..."):
            run_graph({"messages": [HumanMessage(prompt)]}, config)
        st.rerun()

# ------------------------------------------------------------------ tabs
tab_chat, tab_hist, tab_arch = st.tabs(["💬 Chat", "🗂️ History", "🧩 Architecture"])

with tab_chat:
    left, right = st.columns([3, 2], gap="large")

    with left:
        if not messages:
            st.markdown("""<div class="card"><div class="t">👋 Assalam o Alaikum!</div>
            I can <b>book providers</b> (AC repair, plumber, doctor, tutor...) and <b>solve support problems</b>
            (refunds, late providers, overcharging). Pick an example on the left or type your own request.</div>""",
                        unsafe_allow_html=True)
        for m in messages:
            if isinstance(m, HumanMessage):
                with st.chat_message("user", avatar="🧑"):
                    st.write(m.content)
            elif isinstance(m, AIMessage) and m.content:
                with st.chat_message("assistant", avatar="🟢"):
                    st.markdown(m.content)

        if st.session_state.notice:
            st.warning(st.session_state.notice, icon="⚠️")

        if pending:   # the graph is paused before a sensitive tool: ask the customer
            calls = messages[-1].tool_calls
            for c in calls:
                args = "<br>".join(f"<b>{html.escape(str(k))}:</b> {html.escape(str(v))}" for k, v in c["args"].items())
                action = "Confirm this booking?" if c["name"] == "create_booking" else "Open this support ticket?"
                st.markdown(f'<div class="approve"><h4>🛡️ {action}</h4>{args}</div>', unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            if b1.button("✅ Approve", width="stretch", type="primary"):
                save_message(st.session_state.thread_id, "approval", "approved " + ", ".join(c["name"] for c in calls))
                with st.spinner("Saving..."):
                    run_graph(None, config)
                st.rerun()
            if b2.button("❌ Reject", width="stretch"):
                save_message(st.session_state.thread_id, "approval", "rejected " + ", ".join(c["name"] for c in calls))
                no = [ToolMessage(content="Customer rejected this action.", tool_call_id=c["id"]) for c in calls]
                graph.update_state(config, {"messages": no}, as_node="sensitive_tools")
                with st.spinner("Updating..."):
                    run_graph(None, config)
                st.rerun()

    with right:
        st.markdown("#### 🔍 Agent trace")
        st.caption("Every tool the agent used for this chat, with inputs and results.")
        steps = 0
        for m in messages:
            if isinstance(m, AIMessage) and m.tool_calls:
                for c in m.tool_calls:
                    steps += 1
                    args = html.escape(str(c["args"]))
                    st.markdown(f'<div class="card"><span class="t">{steps}. 🔧 {c["name"]}</span><br>'
                                f'<code>{args}</code></div>', unsafe_allow_html=True)
            elif isinstance(m, ToolMessage):
                text = str(m.content)
                short = html.escape(text[:260] + ("..." if len(text) > 260 else ""))
                st.markdown(f'<div class="card">↳ result {badge(text)}<br><code>{short}</code></div>',
                            unsafe_allow_html=True)
        if steps == 0:
            st.info("No tool calls yet. Ask for a booking or support and watch the agent work.")

with tab_hist:
    st.markdown("#### Saved bookings")
    st.dataframe(read_table("SELECT id, customer_name, provider_id, slot, status, time FROM bookings ORDER BY id DESC"),
                 width="stretch", hide_index=True)
    st.markdown("#### Support tickets")
    st.dataframe(read_table("SELECT id, booking_id, issue, priority, status, time FROM tickets ORDER BY id DESC"),
                 width="stretch", hide_index=True)
    st.markdown("#### Tool call log")
    st.dataframe(read_table("SELECT id, tool, args, ok, time FROM tool_calls ORDER BY id DESC LIMIT 100"),
                 width="stretch", hide_index=True)
    st.markdown("#### Conversation log (inputs and results)")
    st.dataframe(read_table("SELECT id, role, text, time FROM messages ORDER BY id DESC LIMIT 100"),
                 width="stretch", hide_index=True)

ARCH = """
digraph G {
  rankdir=LR; bgcolor="transparent"; nodesep=0.35; ranksep=0.5;
  node [shape=box, style="rounded,filled", fillcolor="#E6F4F1", color="#0F766E", fontname="Helvetica", fontsize=11];
  edge [color="#5B7470", fontname="Helvetica", fontsize=9];
  U [label="Customer", shape=oval, fillcolor="#FFFFFF"];
  UI [label="Streamlit UI"];
  V [label="Input check", shape=diamond, fillcolor="#FFF7E0", color="#F59E0B"];
  G [label="LangGraph agent", fillcolor="#BFE9E2"];
  L [label="Groq LLM\n(tool calling)", fillcolor="#FFFFFF"];
  S [label="Safe tools\nsearch_providers, get_slots\nsearch_policy, lookup_booking"];
  A [label="Human approval", shape=diamond, fillcolor="#FFF7E0", color="#F59E0B"];
  W [label="Sensitive tools\ncreate_booking, create_ticket"];
  D [label="Sahulat data\nCSV, XLSX, FAQ", shape=cylinder, fillcolor="#FFFFFF"];
  DB [label="SQLite\nbookings, tickets,\ntool_calls, messages", shape=cylinder, fillcolor="#FFFFFF"];
  T [label="tickets.csv", shape=note, fillcolor="#FFFFFF"];
  E [label="Friendly error\nmessage", fillcolor="#FEE2E2", color="#991B1B"];
  U -> UI; UI -> V; V -> UI [label="bad input", style=dashed];
  V -> G [label="ok"]; G -> L [dir=both];
  G -> S; S -> D; S -> DB [label="log"];
  G -> A; A -> W [label="approved"]; A -> G [label="rejected", style=dashed];
  W -> DB; W -> T;
  G -> E [label="API failure", style=dashed]; E -> UI [style=dashed];
}
"""
with tab_arch:
    st.markdown("#### System architecture")
    st.graphviz_chart(ARCH, width="stretch")
    st.markdown("#### LangGraph flow (auto-generated from the code)")
    st.code(graph.get_graph().draw_mermaid(), language="text")