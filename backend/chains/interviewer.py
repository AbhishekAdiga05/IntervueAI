"""ChatGroq interviewer chain with per-session conversation history."""

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq


DEFAULT_MODEL = "qwen/qwen3.8-27b"
_session_histories: dict[str, list] = {}


def get_session_history(session_id: str) -> list:
    if session_id not in _session_histories:
        _session_histories[session_id] = []
    return _session_histories[session_id]


def clear_session_history(session_id: str) -> None:
    _session_histories.pop(session_id, None)


def create_interviewer(model: str = DEFAULT_MODEL, temperature: float = 0.7):
    """Create a conversational interviewer that remembers each session."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """You are a professional, encouraging interviewer.
Ask one clear question at a time. Use the conversation history to avoid
repeating questions. Use the job description and resume context when provided.

Position level: {level}
Interview type: {interview_type}
Question difficulty: {difficulty}
Focus area: {focus_area}""",
            ),
            MessagesPlaceholder(variable_name="history", optional=True),
            ("human", "{input}"),
        ]
    )
    chain = prompt | ChatGroq(model=model, temperature=temperature) | StrOutputParser()
    return InterviewerWithMemory(chain)


class InterviewerWithMemory:
    """Add each turn to a simple in-memory list keyed by session ID."""

    def __init__(self, chain) -> None:
        self.chain = chain

    def invoke(self, inputs: dict, config: dict) -> str:
        session_id = config.get("configurable", {}).get("session_id")
        if not session_id:
            raise ValueError("A configurable session_id is required")
        user_input = inputs.get("input")
        if not isinstance(user_input, str) or not user_input.strip():
            raise ValueError("Interview input must not be empty")

        history = get_session_history(session_id)
        response = self.chain.invoke({**inputs, "history": list(history)})
        history.extend(
            [HumanMessage(content=user_input), AIMessage(content=response)]
        )
        return response
