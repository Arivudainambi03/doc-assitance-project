# Document Assistant

[![CI](https://github.com/Arivudainambi03/doc-assitance-project/actions/workflows/ci.yml/badge.svg)](https://github.com/Arivudainambi03/doc-assitance-project/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

A terminal assistant, built with [LangGraph](https://langchain-ai.github.io/langgraph/)
and OpenAI models, that answers questions about five sample invoices, contracts
and claims. It can look up a fact, summarize a document, or calculate from its
figures. The document reader accepts registered IDs, not paths to local files.

## Features

- **Intent routing:** a classifier sends each question to a Q&A, summarization
  or calculation agent.
- **Tool use:** document search (keyword, type, amount filters), document reader,
  collection statistics and a safe arithmetic calculator.
- **Safe calculator:** expressions are parsed to an AST and limited to numbers
  and `+ - * /`; names and calls are rejected.
- **Conversation memory:** a LangGraph checkpointer keeps context across turns,
  so follow-ups such as "that invoice" work within a session.
- **Structured outputs:** Pydantic schemas for intents and agent responses.
- **Audit trail:** every tool call is written to `logs/`, and each session to
  `sessions/`.

## Project structure

```text
main.py              interactive CLI (/help, /docs, /quit)
src/
  assistant.py       DocumentAssistant: sessions, workflow invocation, persistence
  agent.py           LangGraph state, nodes and workflow
  prompts.py         system prompts per intent
  schemas.py         Pydantic models (intent, responses, session state)
  retrieval.py       in-memory sample documents and retrieval methods
  tools.py           LangChain tools and the tool-call logger
tests/               offline pytest suite (no API key needed)
logs/, sessions/     example output from a recorded run
```

## Run it (Windows PowerShell)

Use Python 3.11. From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set `OPENAI_API_KEY` in `.env` to your OpenAI API key, then run `python main.py`.
If using a course-issued key, also set `OPENAI_BASE_URL` to the endpoint supplied
with that key. Never commit your credentials. Press Enter to use the demo user.
Use `/docs` to list documents, `/help` for commands, and `/quit` to exit.

## How a turn works

```text
question -> classify intent -> Q&A / summarization / calculation -> update memory -> reply
```

The [graph](./src/agent.py) picks one specialist. Each uses [prompts](./src/prompts.py)
and a [response schema](./src/schemas.py); [tools](./src/tools.py) read the
[sample documents](./src/retrieval.py) or evaluate arithmetic. The
[assistant](./src/assistant.py) uses the session ID as the graph's thread ID.
Checkpoints support follow-ups in the running process; session JSON is a
separate disk record, not a durable graph checkpoint.

### Why the implementation works this way

- **Use the model to choose an expression, not to do arithmetic.** The
  calculator parses up to 256 characters into an abstract syntax tree (AST):
  for `2 + 3`, that tree contains two numbers and an addition. The tool allows
  numeric literals, signs, and `+`, `-`, `*`, `/`; it rejects names and calls
  such as `round(2.5)`. Only after checking the whole tree does it evaluate it
  with built-ins disabled. A successful call returns just the number (`"5"`);
  division by zero and non-finite results produce errors rather than answers.
- **Return state updates, not a rewritten conversation.** A reducer tells
  LangGraph how to combine a node's update with existing `AgentState`.
  `add_messages` adds new messages and replaces a message with the same ID.
  `operator.add` concatenates `actions_taken`: a node returns `["qa_agent"]`
  without having to know which nodes ran before it. Because the checkpoint
  spans turns, adding `[]` does not reset that list for a new question.
- **Separate working memory from the session record.** `InMemorySaver` stores
  checkpoints on the compiled graph, keyed by `thread_id`. Reusing the graph
  and session ID lets a follow-up refer to "that invoice"; a different thread
  does not inherit that history. Restarting the process loses these checkpoints.
  The session JSON on disk is evidence of what happened, not an automatic
  restoration of the graph.
- **Give the model a response contract.** The classifier uses
  `with_structured_output(UserIntent)` so the router can read `intent_type`
  rather than parse prose. Pydantic restricts that field to four labels and
  validates confidence in the inclusive range 0 to 1. Specialists supply
  their own response schema; the memory node requests `summary` and
  `document_ids`. Validation checks shape and bounds, not factual accuracy:
  check facts against the document and numerical results against the tool log.

## Run the tests

The tests cover the retriever, the calculator and the tools. They need no API
key or network access.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Verify the assistant

Run `python main.py` and enter these prompts in one session without restarting:

1. `What are the payment terms on INV-001?`
2. `Summarize CON-001, including the parties, services, and termination terms.`
3. `Read INV-002 and INV-003 and calculate their combined total due.`
4. `Which two invoices did you use for that sum?`

Check the third answer against the invoice totals ($69,300 + $214,500 =
$283,800). The last prompt tests whether the assistant recalls the invoice IDs
without being told them again. A run creates `logs/` (document reads and the
calculator call) and `sessions/` (one JSON file named after the printed session
ID).

## Recorded run

One live session against `gpt-4o` (8 turns, user `arivudainambi`) produced these
records:

- Tool log: [logs/tool_usage_20261130_063917.json](./logs/tool_usage_20261130_063917.json)
  (10 calls: 5 `document_reader`, 4 `document_search`, 1 `calculator`).
- Session: [sessions/6060ddf2-b538-4a90-a69c-4543e95f196e.json](./sessions/6060ddf2-b538-4a90-a69c-4543e95f196e.json).

Prompts are quoted as typed, including typos. Answers are copied from the
session file; long answers are shortened with `...`.

| # | Prompt | Route | Tools | Result |
|---|--------|-------|-------|--------|
| 1 | what are the payement terms on INV-001? | Q&A | `document_reader` | "Net 30 days." |
| 2 | what's the total amount in invoice INV-OO2? | Q&A | `document_reader` | $69,300 (the model read `INV-OO2` as INV-002) |
| 3 | which document have amounts over $50000? | Q&A | `document_search` | INV-002 only (see limitation 1) |
| 4 | show me all insurance claims | Q&A | `document_search` | CLM-001 ($2,450) |
| 5 | find the document mentioning healthcare partners? | Q&A | `document_search` | CON-001 |
| 6 | summaraise all contracts | Summarization | `document_search`, `document_reader` | CON-001 summary |
| 7 | what is 15% of the CON-001 contract value? | Calculation | `calculator` | 27,000 |
| 8 | what is the difference between INV-001 and INV-002? | Q&A | `document_reader` x2 | comparison; INV-001 $22,000 vs INV-002 $69,300 |

### Q&A (turn 1)

```text
Enter Message: what are the payement terms on INV-001?
Assistant: The payment terms on INV-001 are "Net 30 days."
Tool log: document_reader {"doc_id": "INV-001"} -> found, invoice
```

### Summarization (turn 6)

```text
Enter Message: summaraise all contracts
Assistant: Here is a summary of the contract document (ID: CON-001):
  Parties: DocDacity Solutions Inc. (provider), Healthcare Partners LLC (client)
  Services: Document Processing Platform Access, 24/7 Technical Support,
            Monthly Data Analytics Reports, Compliance Monitoring
  Duration: 12 months, $15,000 per month, total contract value $180,000
  Termination: either party may terminate with 60 days written notice
Tool log: document_search {"query": "contracts", "search_type": "type", "doc_type": "contract"} -> 1 result
          document_reader {"doc_id": "CON-001"} -> found, contract
```

### Calculation with the calculator tool (turn 7)

```text
Enter Message: what is 15% of the CON-001 contract value?
Assistant: 15% of the contract value in document CON-001, which is $180,000, amounts to $27,000.
Tool log: calculator {"expression": "0.15 * 180000"} -> 27000.0
```

### Memory across turns

Every turn ran in the same process and session, so the graph checkpoint carried
state forward. After turn 7 the stored `conversation_summary` still described
turns 1 to 6 (INV-001 terms, INV-002 total, the insurance claim, the contract
summary) and added the 15% calculation. `actions_taken` grew across turns
(`classify_intent`, `qa_agent`, `update_memory`, ... `calculation_agent`,
`update_memory`) because of the `operator.add` reducer. This run did not include
an explicit follow-up such as "Which two invoices did you use for that sum?";
the prompt in the verification list above covers it.

## Known limitations seen in the recorded run

1. **Amount search returned nothing in the recorded run (fixed afterwards).**
   In turn 3 the model called `document_search` with `search_type="keyword"`
   and `comparison="over"`. The keyword branch in [tools.py](./src/tools.py)
   ignored the amount arguments, so the call returned 0 results (see the third
   tool log entry) and the answer listed only INV-002 although INV-003
   ($214,500) and CON-001 ($180,000) also exceed $50,000. The branch now routes
   any call with `comparison`, `min_amount` or `max_amount` to the amount
   search, and the same query returns INV-003, CON-001 and INV-002. The
   recorded logs predate this fix. INV-001 has no amount in its metadata, so
   amount filters never match it.
2. **Arithmetic is not always routed to the calculator.** Turn 8 was
   classified as Q&A, so the comparison was answered without a `calculator` call.
   Phrase such requests as "calculate ..." to reach the calculation agent.
3. **`structured_response` can be stale.** For turns 4 and 5 the stored
   structured response repeated the turn 3 question. The CLI prints the final
   message text, which was correct, so the terminal output is unaffected.
4. **Session files grow quickly.** Each saved turn is a snapshot of the whole
   accumulated state, so the 8-turn session file is about 445 KB and only its
   last entry is complete.

## License

Released under the [MIT License](./LICENSE).
