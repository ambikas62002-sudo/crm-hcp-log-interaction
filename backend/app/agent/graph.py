"""
LangGraph Agent Graph for the HCP CRM.

Architecture:
  ┌──────────┐     ┌──────────────┐     ┌─────────────┐
  │  START   │────▶│  call_model  │────▶│ END / tools │
  └──────────┘     └──────────────┘     └─────────────┘
                          ▲                    │
                          └────────────────────┘
                               (tool results)

The agent runs in a ReAct loop: the LLM decides which tool to call,
the tool executes against the real DB, and the result is fed back to
the LLM until it produces a final text response.
"""

from typing import Annotated, TypedDict, Sequence, Optional
import operator
import json

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from app.config import get_settings

settings = get_settings()

# ─────────────────────────────────────────────
# Agent State
# ─────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    session_id: str
    hcp_id: Optional[str]
    interaction_id: Optional[str]
    tool_calls_made: Annotated[list, operator.add]


# ─────────────────────────────────────────────
# System Prompt
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are an AI-powered CRM assistant for pharmaceutical field representatives.
Your role is to help reps efficiently log, manage, and analyze their interactions with
Healthcare Professionals (HCPs).

You have access to these tools:
1. **log_interaction** — Log a new visit/call/email with an HCP. Uses AI to auto-generate
   summaries, extract topics, and analyze sentiment from raw notes.
2. **edit_interaction** — Edit or update an existing logged interaction. Can re-run AI analysis.
3. **summarize_notes** — Generate an AI summary of raw notes before logging (preview mode).
4. **search_hcp** — Search HCPs by name, specialty, city, institution, or tier.
5. **schedule_follow_up** — Schedule a follow-up task linked to an HCP or interaction.
6. **analyze_sentiment** — Deep sentiment analysis of any text — finds objections, buying signals.

Guidelines:
- Always be concise, professional, and helpful.
- When a rep provides visit notes, proactively offer to log them or summarize them.
- When logging is complete, suggest scheduling a follow-up if action items were identified.
- Use the llama-3.3-70b-versatile model context for complex analysis tasks.
- Format your final responses in a clear, readable way for mobile field reps.
- If HCP context is provided (hcp_id), use it automatically in tool calls.
"""


# ─────────────────────────────────────────────
# Graph Builder
# ─────────────────────────────────────────────

def build_agent_graph(tools: list[BaseTool]):
    """Build and compile the LangGraph ReAct agent."""

    def _get_llm():
        from langchain_groq import ChatGroq
        llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL_PRIMARY,
            temperature=0.3,
        )
        return llm.bind_tools(tools)

    tool_node = ToolNode(tools)

    def call_model(state: AgentState) -> dict:
        """Node: Call the LLM with current message history."""
        llm_with_tools = _get_llm()
        messages = list(state["messages"])

        # Inject system prompt if not already present
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

        response = llm_with_tools.invoke(messages)

        # Track tool calls made in this turn
        tool_calls_made = []
        if hasattr(response, "tool_calls") and response.tool_calls:
            tool_calls_made = [tc["name"] for tc in response.tool_calls]

        return {
            "messages": [response],
            "tool_calls_made": tool_calls_made,
        }

    def should_continue(state: AgentState) -> str:
        """Conditional edge: route to tools or END."""
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END

    # ── Build graph ───────────────────────────────────────────────────────
    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", tool_node)

    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")

    return workflow.compile()


# ─────────────────────────────────────────────
# Agent Runner
# ─────────────────────────────────────────────

class CRMAgent:
    """High-level wrapper around the LangGraph CRM agent."""

    def __init__(self, db):
        from app.agent.tools import (
            build_log_interaction_tool,
            build_edit_interaction_tool,
            build_summarize_notes_tool,
            build_search_hcp_tool,
            build_schedule_follow_up_tool,
            build_analyze_sentiment_tool,
        )
        self.tools = [
            build_log_interaction_tool(db),
            build_edit_interaction_tool(db),
            build_summarize_notes_tool(),
            build_search_hcp_tool(db),
            build_schedule_follow_up_tool(db),
            build_analyze_sentiment_tool(),
        ]
        self.graph = build_agent_graph(self.tools)
        self.db = db

    def run(
        self,
        user_message: str,
        session_id: str,
        history: list[BaseMessage] = None,
        hcp_id: Optional[str] = None,
        interaction_id: Optional[str] = None,
    ) -> dict:
        """
        Run the agent with a user message.

        Returns a dict with:
          - reply: final assistant text
          - tool_calls: list of tool names invoked
          - interaction_id: if a new/edited interaction was referenced
          - follow_up_id: if a follow-up was scheduled
        """
        messages = list(history or [])
        messages.append(HumanMessage(content=user_message))

        initial_state: AgentState = {
            "messages": messages,
            "session_id": session_id,
            "hcp_id": hcp_id,
            "interaction_id": interaction_id,
            "tool_calls_made": [],
        }

        final_state = self.graph.invoke(initial_state)

        # Extract final assistant reply
        reply = ""
        for msg in reversed(final_state["messages"]):
            if isinstance(msg, AIMessage) and not (hasattr(msg, "tool_calls") and msg.tool_calls):
                reply = msg.content
                break

        # Extract IDs from tool messages
        new_interaction_id = interaction_id
        new_follow_up_id = None

        for msg in final_state["messages"]:
            if isinstance(msg, ToolMessage):
                try:
                    data = json.loads(msg.content)
                    if isinstance(data, dict):
                        if "interaction_id" in data:
                            new_interaction_id = data["interaction_id"]
                        if "follow_up_id" in data:
                            new_follow_up_id = data["follow_up_id"]
                except Exception:
                    pass

        return {
            "reply": reply or "I've completed the requested action.",
            "tool_calls": final_state.get("tool_calls_made", []),
            "interaction_id": new_interaction_id,
            "follow_up_id": new_follow_up_id,
            "messages": final_state["messages"],
        }
