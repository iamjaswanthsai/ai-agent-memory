"""
AI Agent Core.

Implements the Think → Act → Observe → Remember loop using
Google Gemini with function calling capabilities.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Generator

import google.generativeai as genai

from backend.config import settings
from backend.memory.semantic import semantic_memory
from backend.memory.episodic import episodic_memory
from backend.memory.extractor import extract_and_store_facts
from backend.tools.registry import TOOL_DEFINITIONS, execute_tool

logger = logging.getLogger(__name__)
genai.configure(api_key=settings.GEMINI_API_KEY)

SYSTEM_PROMPT = """You are an intelligent AI assistant with persistent memory and tool access.

## Your Capabilities
- **Web Search**: Search the internet for current information
- **Calculator**: Evaluate mathematical expressions
- **Code Execution**: Run Python code for data processing

## Your Memory
You have access to long-term memory that persists across conversations.
{memory_context}

## Guidelines
1. Be helpful, accurate, and thorough in your responses.
2. Use tools when they would help provide better answers — don't just guess.
3. When you learn something about the user (name, preferences, projects), it will be remembered.
4. If you're uncertain, say so. Don't hallucinate facts.
5. Show your reasoning when solving complex problems.
6. Be conversational but professional.
"""

# Build Gemini tool declarations
GEMINI_TOOLS = []
for tool_def in TOOL_DEFINITIONS:
    GEMINI_TOOLS.append(genai.protos.Tool(
        function_declarations=[
            genai.protos.FunctionDeclaration(
                name=tool_def["name"],
                description=tool_def["description"],
                parameters=genai.protos.Schema(
                    type=genai.protos.Type.OBJECT,
                    properties={
                        k: genai.protos.Schema(
                            type=genai.protos.Type.STRING,
                            description=v.get("description", ""),
                        )
                        for k, v in tool_def["parameters"]["properties"].items()
                    },
                    required=tool_def["parameters"].get("required", []),
                ),
            )
        ]
    ))


class Agent:
    """
    AI Agent with memory and tool use.

    Implements the Think → Act → Observe → Remember cycle.
    """

    MAX_TOOL_CALLS = 5  # Prevent infinite loops

    def __init__(self, session_id: str = None):
        self.session_id = session_id or str(uuid.uuid4())
        self._reasoning_steps: list[dict] = []

        # Ensure session exists
        episodic_memory.create_session(self.session_id)

    def _build_system_prompt(self, query: str) -> str:
        """Build system prompt with relevant memory context."""
        # Search semantic memory for relevant facts
        relevant_facts = semantic_memory.search(query, top_k=5)

        if relevant_facts:
            memory_lines = ["Here are relevant things you remember about the user:"]
            for f in relevant_facts:
                memory_lines.append(f"- {f['fact']} (category: {f['metadata'].get('category', 'general')})")
            memory_context = "\n".join(memory_lines)
        else:
            memory_context = "You don't have any stored memories about this user yet."

        return SYSTEM_PROMPT.format(memory_context=memory_context)

    def _build_chat_history(self) -> list[dict]:
        """Build chat history from episodic memory."""
        messages = episodic_memory.get_messages(self.session_id, limit=20)
        history = []
        for msg in messages:
            if msg["role"] in ("user", "model"):
                history.append({
                    "role": msg["role"],
                    "parts": [msg["content"]],
                })
        return history

    def chat(self, user_message: str) -> dict:
        """
        Process a user message through the agent pipeline.

        Returns dict with:
        - answer: str
        - reasoning_steps: list of think/act/observe steps
        - tools_used: list of tool names
        - facts_extracted: list of new facts stored
        """
        self._reasoning_steps = []
        tools_used = []

        # Build context
        system_prompt = self._build_system_prompt(user_message)
        chat_history = self._build_chat_history()

        # Save user message to episodic memory
        episodic_memory.add_message(self.session_id, "user", user_message)

        # Create the model with tools
        model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=system_prompt,
            tools=GEMINI_TOOLS,
        )

        # Start chat with history
        chat = model.start_chat(history=chat_history)

        # Send message and handle tool calls
        response = chat.send_message(user_message)
        tool_call_count = 0

        while tool_call_count < self.MAX_TOOL_CALLS:
            # Check if the model wants to call a tool
            candidate = response.candidates[0]
            parts = candidate.content.parts

            has_function_call = any(
                hasattr(part, 'function_call') and part.function_call.name
                for part in parts
            )

            if not has_function_call:
                break

            # Process function calls
            function_responses = []
            for part in parts:
                if hasattr(part, 'function_call') and part.function_call.name:
                    fc = part.function_call
                    tool_name = fc.name
                    arguments = dict(fc.args) if fc.args else {}

                    # Log reasoning step: ACT
                    self._reasoning_steps.append({
                        "type": "act",
                        "tool": tool_name,
                        "arguments": arguments,
                    })

                    # Execute tool
                    result = execute_tool(tool_name, arguments)
                    tools_used.append(tool_name)

                    # Log reasoning step: OBSERVE
                    self._reasoning_steps.append({
                        "type": "observe",
                        "tool": tool_name,
                        "result": result[:500],  # Truncate for display
                    })

                    function_responses.append(
                        genai.protos.Part(function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response={"result": result},
                        ))
                    )

                    tool_call_count += 1

            # Send tool results back to the model
            response = chat.send_message(function_responses)

        # Extract final answer
        answer = response.text if response.text else "I wasn't able to generate a response."

        # Log reasoning step: THINK (final)
        self._reasoning_steps.insert(0, {
            "type": "think",
            "content": f"Processing query: '{user_message[:100]}'",
        })

        # Save assistant response to episodic memory
        episodic_memory.add_message(
            self.session_id, "model", answer,
            tool_calls=tools_used,
            reasoning=json.dumps(self._reasoning_steps),
        )

        # REMEMBER: Extract and store new facts
        messages = episodic_memory.get_messages(self.session_id, limit=10)
        facts = extract_and_store_facts(messages)

        # Generate session title from first exchange
        if len(chat_history) == 0:
            title = user_message[:50] + ("..." if len(user_message) > 50 else "")
            episodic_memory.update_session_title(self.session_id, title)

        return {
            "answer": answer,
            "session_id": self.session_id,
            "reasoning_steps": self._reasoning_steps,
            "tools_used": list(set(tools_used)),
            "facts_extracted": facts,
        }
