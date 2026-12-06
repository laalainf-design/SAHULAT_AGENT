# chat_cli.py - talk to the agent in the terminal (UI comes later)
import uuid
from langchain_core.messages import HumanMessage, ToolMessage
from agent import graph

config = {"configurable": {"thread_id": str(uuid.uuid4())}}   # one thread = one conversation

while True:
    text = input("\nYou: ")
    if text.lower() in ("exit", "quit"):
        break
    result = graph.invoke({"messages": [HumanMessage(text)]}, config)

    state = graph.get_state(config)
    while state.next:                                   # the graph paused: approval needed
        calls = state.values["messages"][-1].tool_calls
        for c in calls:
            print(f"\n[APPROVAL NEEDED] {c['name']} {c['args']}")
        if input("Approve? (y/n): ").lower() == "y":
            result = graph.invoke(None, config)         # continue and run the tool
        else:                                           # tell the LLM the customer said no
            no = [ToolMessage(content="Customer rejected this action.", tool_call_id=c["id"]) for c in calls]
            graph.update_state(config, {"messages": no}, as_node="sensitive_tools")
            result = graph.invoke(None, config)
        state = graph.get_state(config)

    for m in result["messages"]:                        # show the tool calls made in this turn
        for c in getattr(m, "tool_calls", []) or []:
            print(f"  [tool call] {c['name']} {c['args']}")
    print("Agent:", result["messages"][-1].content)