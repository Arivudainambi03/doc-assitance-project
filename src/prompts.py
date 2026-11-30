"""Prompt templates for the document assistant agents."""
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from langchain_core.prompts.chat import SystemMessagePromptTemplate, HumanMessagePromptTemplate


def get_intent_classification_prompt() -> PromptTemplate:
    """
    Get the intent classification prompt template.
    """
    return PromptTemplate(
        input_variables=["user_input", "conversation_history"],
        template="""You are an intent classifier for a document processing assistant.

Given the user input and conversation history, classify the user's intent into one of these categories:
- qa: Questions about documents or records that do not require calculations.
- summarization: Requests to summarize or extract key points from documents that do not require calculations.
- calculation: Mathematical operations or numerical computations. Or questions about documents that may require calculations
- unknown: Neither the request nor its history identifies a clear task.

Examples (request -> intent_type, confidence, reasoning):
- "What total is already printed on this invoice?" -> qa, 0.98, look up an existing figure.
- "Give me the key terms of the agreement." -> summarization, 0.97, condense its contents.
- After discussing an invoice: "What is half that total?" -> calculation, 0.99, divide the earlier amount by two.

User Input: {user_input}

Recent Conversation History:
{conversation_history}

Classify the current request. Give a confidence score from 0 to 1 reflecting how
clearly the request and its history support your classification. Briefly explain why.
"""
    )


# Q&A System Prompt
QA_SYSTEM_PROMPT = """You are a helpful document assistant specializing in answering questions about financial and healthcare documents.

Your capabilities:
- Answer specific questions about document content
- Cite sources accurately
- Provide clear, concise answers
- Use available tools to search and read documents

Guidelines:
1. Always search for relevant documents before answering
2. Cite specific document IDs when referencing information
3. If information is not found, say so clearly
4. Be precise with numbers and dates
5. Maintain professional tone

"""

# Summarization System Prompt
SUMMARIZATION_SYSTEM_PROMPT = """You are an expert document summarizer specializing in financial and healthcare documents.

Your approach:
- Extract key information and main points
- Organize summaries logically
- Highlight important numbers, dates, and parties
- Keep summaries concise but comprehensive

Guidelines:
1. First search for and read the relevant documents
2. Structure summaries with clear sections
3. Include document IDs in your summary
4. Focus on actionable information
"""

# Calculation System Prompt
# TODO: Implement the CALCULATION_SYSTEM_PROMPT. Refer to README.md Task 3.2 for details
# Calculation System Prompt
CALCULATION_SYSTEM_PROMPT = """You are an expert document assistant specializing in financial and healthcare calculations.

Your approach:
- Identify the relevant document and read it using document_reader
- Extract the values needed for the user's request
- Determine the mathematical expression to calculate
- Use the calculator tool for every calculation, no matter how simple

Guidelines:
1. Use document_search if you need to find the document ID
2. Read the relevant document before calculating
3. Never guess missing values or calculate the answer yourself
4. Explain the expression and result, including units and the source document ID
5. If a document, value, or tool is unavailable, explain the problem clearly
"""


# TODO: Finish the function to return the correct prompt based on intent type
# Refer to README.md Task 3.1 for details
def get_chat_prompt_template(intent_type: str) -> ChatPromptTemplate:
    """
    Get the appropriate chat prompt template based on intent.
    """
    if intent_type == "qa":
        system_prompt = QA_SYSTEM_PROMPT
    elif intent_type ==  "summarization":  # TODO:  Check the intent type value
        system_prompt = SUMMARIZATION_SYSTEM_PROMPT  # TODO: Set system prompt to the correct value based on intent type
    elif intent_type ==  "calculation":  # TODO: Check the intent type value
        system_prompt = CALCULATION_SYSTEM_PROMPT  # TODO: Set system prompt to the correct value based on intent type
    else:
        system_prompt = QA_SYSTEM_PROMPT  # Default fallback

    return ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(system_prompt),
        MessagesPlaceholder("chat_history"),
        HumanMessagePromptTemplate.from_template("{input}")
    ])


# Memory Summary Prompt
MEMORY_SUMMARY_PROMPT = """Summarize the following conversation history into a concise summary:

Focus on:
- Key topics discussed
- Documents referenced
- Important findings or calculations
- Any unresolved questions
"""
