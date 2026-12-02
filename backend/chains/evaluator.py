# chains/evaluator.py
from typing import List, Literal, Optional

from langchain_core.exceptions import OutputParserException
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

class AnswerFeedback(BaseModel):
    """Structured feedback for a single answer."""

    score: int = Field(
        description="Score from 1-10 (1=poor, 10=excellent)",
        ge=1,
        le=10
    )
    understanding: str = Field(
        description="Assessment of conceptual understanding"
    )
    communication: str = Field(
        description="How well they explained their answer"
    )
    strengths: List[str] = Field(
        description="Specific things the candidate did well"
    )
    improvements: List[str] = Field(
        description="Specific areas to improve"
    )
    follow_up_question: Optional[str] = Field(
        description="A follow-up question to probe deeper",
        default=None
    )

class InterviewReportDetails(BaseModel):
    """Narrative and skill breakdown for the final interview report."""

    recommendation: Literal["hire", "maybe", "no_hire"] = Field(
        description="hire / maybe / no_hire"
    )
    summary: str = Field(
        description="2-3 sentence overall assessment"
    )
    technical_skills: int = Field(ge=1, le=10)
    communication_skills: int = Field(ge=1, le=10)
    problem_solving: int = Field(ge=1, le=10)
    strengths: List[str]
    areas_to_improve: List[str]
    suggested_topics_to_study: List[str]


class InterviewReport(InterviewReportDetails):
    """Final report with an overall score computed from answer scores."""

    overall_score: int = Field(ge=1, le=10)


def create_evaluator_simple():
    """Use with_structured_output for cleaner code."""

    llm = ChatGroq(model="qwen/qwen3.8-27b", temperature=0.3)

    # Automatically handles the output parsing
    structured_llm = llm.with_structured_output(AnswerFeedback)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert interview evaluator.
Evaluate the candidate's answer to the given question.
Be specific and constructive in your feedback.

Question: {question}
Position level: {level}"""),
        ("human", "{answer}")
    ])

    chain = prompt | structured_llm

    return chain


# chains/evaluator.py (continued)
def create_report_generator():
    """Generate report details; Python calculates the overall score."""

    llm = ChatGroq(model="qwen/qwen3.8-27b", temperature=0.3)
    structured_llm = llm.with_structured_output(InterviewReportDetails)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are generating a final interview evaluation report.

Based on the interview transcript below, provide a comprehensive assessment.
Be fair, specific, and constructive.

Position: {position}
Level: {level}
Interview type: {interview_type}
"""),
        ("human", """Interview transcript:
{transcript}

Individual question scores: {scores}
Computed overall score: {overall_score}/10

Generate the report details. Make the recommendation consistent with the
computed overall score, and do not recalculate or change that score.""")
    ])

    return prompt | structured_llm

def safe_evaluate(evaluator, question, answer, level):
    """Evaluate with error handling."""
    try:
        return evaluator.invoke({
            "question": question,
            "level": level,
            "answer": answer
        })
    except OutputParserException:
        # Return a default feedback
        return AnswerFeedback(
            score=5,
            understanding="Could not evaluate - please try again",
            communication="N/A",
            strengths=["Answer was received"],
            improvements=["Please provide more detail"]
        )
