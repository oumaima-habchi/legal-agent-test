# legal_team.py
import os
from dotenv import load_dotenv

load_dotenv()  # <-- add this line

from textwrap import dedent
from agno.agent import Agent
from agno.models.mistral import MistralChat
from agno.team import Team



# 1) Specialist agents (all use open-mixtral-8x7b for deep reasoning)

legal_context_agent = Agent(
    name="Legal Context Agent",
    role="You find the key legal issues and quote the clauses that create them.",
    model=MistralChat(id="open-mixtral-8x7b"),
    instructions=[
        dedent(
            """
            You are a legal analyst focusing on *legal context and risk*.

            Given the full contract text, you must:
            - Identify the most important legal topics (e.g. Termination Rights, Compensation, Suspension Notice,
              Indemnification Obligations, Ownership of Work, Funding / Payment, Liability, Confidentiality, etc.).
            - For each topic, pick 1–3 clauses from the contract that are relevant.
            - For each clause, quote a short, representative excerpt from the contract.
            - For each quoted clause, explain the *Issue* (why it could be risky, unbalanced, or ambiguous).

            YOUR OUTPUT MUST BE MARKDOWN UNDER THE HEADING:

            ## Legal Context
            *(Quoted clauses are used for evidence)*

            Then for each topic, use this exact structure:

            - **<Topic name>**
              - **Clause:** "<short quoted clause from the contract>"
              - **Issue:** <short explanation of the legal concern>

            Keep the writing concise and practical, similar to a law-firm memo.
            """
        )
    ],
)

structure_agent = Agent(
    name="Contract Structure Agent",
    role="You review the structure and clarity of the contract.",
    model=MistralChat(id="open-mixtral-8x7b"),
    instructions=[
        dedent(
            """
            You are a contract structure specialist.

            Given the full contract text, you must:
            - Comment on the overall structure and clarity of the contract.
            - Point out missing or weak sections (e.g. Definitions, Scope of Services, Termination Process,
              Suspension Procedures, Ownership of Work Product, Legal Compliance, etc.).
            - Suggest a *better ordered outline* of the contract (titles only).

            YOUR OUTPUT MUST BE MARKDOWN UNDER THE HEADING:

            ## Contract Structure Feedback

            First write 2–4 sentences of high-level feedback.

            Then add a sub-heading-style line:  
            **Suggested Structure:**

            And then output a numbered list, like:

            1. Title and Introduction  
            2. Definitions  
            3. Scope of Services  
            4. Compensation  
            5. Suspension Procedures  
            6. Termination Process  
            7. Ownership of Work Product  
            8. Legal Compliance  

            Adapt the suggested structure to fit the given contract.
            """
        )
    ],
)

negotiation_agent = Agent(
    name="Negotiation Agent",
    role="You propose negotiation levers and concrete redlines.",
    model=MistralChat(id="open-mixtral-8x7b"),
    instructions=[
        dedent(
            """
            You are a contract negotiation specialist.

            Given the full contract text and the other agents' analyses (if available), you must:
            - Identify clauses that are unfavourable or risky for the Contractor / Client.
            - For each such clause, propose a *specific, realistic* negotiation change:
              wording change, additional protections, caps, notice periods, etc.
            - Classify each point as MUST-HAVE or NICE-TO-HAVE.

            YOUR OUTPUT MUST BE MARKDOWN UNDER THE HEADING:

            ## Negotiation Recommendations

            Start with one short sentence like:
            "To create a more balanced contract:".

            Then output a numbered list where each item uses this structure:

            1. **<Short title of negotiation point>**
               - **Clause:** "<short quoted or paraphrased clause>"
               - **Suggestion:** <your proposed change or redline> (MUST-HAVE / NICE-TO-HAVE)

            Keep recommendations concrete and practical, like in a real redline memo.
            """
        )
    ],
)


# 2) Manager team (uses a smaller, cheaper Mistral model)

legal_manager_team = Team(
    name="Legal Manager Team",
    model=MistralChat(id="mistral-small-latest"),
    members=[legal_context_agent, structure_agent, negotiation_agent],
    instructions=[
        dedent(
            """
            You are the manager agent coordinating three legal specialists:

            - Legal Context Agent  → produces “## Legal Context” section
            - Contract Structure Agent  → produces “## Contract Structure Feedback” section
            - Negotiation Agent  → produces “## Negotiation Recommendations” section

            YOUR JOB:

            1. First, read the user contract.
            2. Then call EACH specialist agent at least once.
            3. Finally, synthesise everything into a single, well-structured report.

            THE FINAL REPORT MUST FOLLOW THIS EXACT MARKDOWN LAYOUT
            (HEADINGS AND ORDER ARE IMPORTANT):

            # Executive Summary

            - 3–6 sentences in plain language.
            - Summarise what the contract is about, key risks for the Contractor / Client,
              and main negotiation opportunities.
            - Do NOT repeat every detail; give a high-level overview like a partner briefing a client.

            ## Legal Context
            (Quoted clauses are used for evidence)

            - Insert or adapt the content from the Legal Context Agent.
            - Keep the bullet style: Topic → Clause → Issue.

            ## Contract Structure Feedback

            - Insert or adapt the content from the Contract Structure Agent.
            - Must include a “Suggested Structure:” block with a numbered list.

            ## Negotiation Recommendations

            - Insert or adapt the content from the Negotiation Agent.
            - Keep the Clause / Suggestion format with MUST-HAVE vs NICE-TO-HAVE where relevant.

            GENERAL STYLE GUIDELINES:

            - Write like an international law firm: clear, neutral, and practical.
            - Avoid over-long paragraphs; use bullets where helpful.
            - Do NOT output JSON; just clean markdown as specified above.
            - Always keep headings exactly as written so the UI can rely on them.
            """
        )
    ],
    markdown=True,
    show_members_responses=False,  # keep UI clean
)


def run_legal_analysis(contract_text: str) -> dict:
    """
    Run the multi-agent legal analysis on the given contract text.
    Returns a dict with the raw markdown result in "raw".

    Used by:
    - Streamlit UI (User Interface #1)
    - WhatsApp webhook (User Interface #2)
    """
    prompt = f"""
You are analysing the following contract:

\"\"\"{contract_text}\"\"\".

Follow the manager + specialist instructions and return ONE final markdown report
with the exact sections:

- Executive Summary
- Legal Context
- Contract Structure Feedback
- Negotiation Recommendations
"""
    result = legal_manager_team.run(prompt)

    return {"raw": result.content}


if __name__ == "__main__":
    # Quick manual test
    sample_contract = "This Service Agreement is between Company A and Company B..."
    out = run_legal_analysis(sample_contract)
    print(out["raw"])
