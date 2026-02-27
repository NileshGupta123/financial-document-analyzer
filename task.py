from crewai import Task
from agents import financial_analyst, verifier
from tools import FinancialDocumentTool, read_financial_document

analyze_financial_document = Task(
    description=(
        "You are given a financial PDF document. Use the document reading tool to load and parse the file.\n"
        "The user's query is: {query}\n\n"
        "Follow these steps:\n"
        "1. Read the financial document using the available tool.\n"
        "2. Extract key financial data relevant to the query:\n"
        "   - Revenue, net income, EBITDA, profit margins\n"
        "   - Balance sheet highlights (assets, liabilities, equity)\n"
        "   - Cash flow summary (operating, investing, financing)\n"
        "   - Year-over-year or quarter-over-quarter changes\n"
        "   - Forward-looking guidance or management commentary\n"
        "3. Directly answer the user's query using only facts from the document.\n"
        "4. Flag any data gaps or ambiguities that affect the analysis.\n\n"
        "IMPORTANT: Do NOT fabricate data, invent URLs, or speculate beyond the document content."
    ),
    expected_output=(
        "A structured financial analysis report with these sections:\n\n"
        "## Executive Summary\n"
        "2-3 sentence overview of the document and its key findings.\n\n"
        "## Key Financial Metrics\n"
        "Clearly listed figures extracted from the document (revenues, margins, growth rates, EPS, etc.).\n\n"
        "## Direct Answer to Query\n"
        "A focused, evidence-based response to the user's specific question.\n\n"
        "## Notable Observations\n"
        "Significant trends, highlights, or anomalies found in the data.\n\n"
        "## Data Limitations\n"
        "Any gaps or ambiguities in the document that affect the analysis.\n\n"
        "All claims must reference specific figures or sections from the document."
    ),
    agent=financial_analyst,
    tools=[read_financial_document],
    async_execution=False,
)

investment_analysis = Task(
    description=(
        "Based on the financial document analysis, provide a structured investment perspective.\n"
        "User query context: {query}\n\n"
        "Steps:\n"
        "1. Review the financial metrics extracted from the document.\n"
        "2. Assess financial health using standard performance indicators.\n"
        "3. Identify investment strengths supported by the data.\n"
        "4. Identify investment weaknesses or red flags.\n"
        "5. Provide a balanced investment perspective.\n\n"
        "Base all points strictly on document data. Do not speculate beyond what is shown."
    ),
    expected_output=(
        "## Financial Health Summary\n"
        "Assessment of the company's overall financial position.\n\n"
        "## Investment Strengths\n"
        "Document-supported reasons this company may be of investment interest.\n\n"
        "## Investment Weaknesses / Red Flags\n"
        "Document-supported concerns investors should consider.\n\n"
        "## Key Metrics for Investors\n"
        "Relevant KPIs found in the document.\n\n"
        "## Balanced Conclusion\n"
        "An objective summary based strictly on the data."
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

risk_assessment = Task(
    description=(
        "Perform a systematic risk assessment based on the financial document.\n"
        "User query context: {query}\n\n"
        "Steps:\n"
        "1. Identify financial risk factors:\n"
        "   - Liquidity risk (cash position, current ratio)\n"
        "   - Credit/debt risk (leverage ratios, debt levels)\n"
        "   - Market risk (macro exposure, currency dependence)\n"
        "   - Operational risk (cost structure, margin pressure)\n"
        "2. Assign Low/Medium/High rating to each with justification.\n"
        "3. Highlight management risk disclosures.\n"
        "4. Suggest standard risk mitigation approaches.\n\n"
        "Base all ratings on document evidence only."
    ),
    expected_output=(
        "## Risk Overview\n"
        "Brief summary of the company's overall risk profile.\n\n"
        "## Risk Categories\n"
        "- Liquidity Risk: [Low/Medium/High] — justification\n"
        "- Debt/Credit Risk: [Low/Medium/High] — justification\n"
        "- Market/Macro Risk: [Low/Medium/High] — justification\n"
        "- Operational Risk: [Low/Medium/High] — justification\n\n"
        "## Management Risk Disclosures\n"
        "Risks the company itself highlighted.\n\n"
        "## Risk Mitigation Suggestions\n"
        "Standard strategies for the identified risks."
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)

verification = Task(
    description=(
        "Verify whether the uploaded file is a valid financial document.\n\n"
        "Steps:\n"
        "1. Use the document reading tool to load and inspect the file.\n"
        "2. Check for financial content: monetary figures, financial statements, financial terminology.\n"
        "3. Confirm document type and suitability for analysis.\n"
        "4. If NOT a financial document, state this clearly.\n\n"
        "Do not assume — inspect it and report honestly."
    ),
    expected_output=(
        "## Document Type\n"
        "What type of document this appears to be.\n\n"
        "## Financial Content Confirmed\n"
        "Yes/No with specific examples found.\n\n"
        "## Suitability for Analysis\n"
        "Whether this document is suitable for financial analysis.\n\n"
        "## Summary\n"
        "1-2 sentences on what the document contains and whether analysis should proceed."
    ),
    agent=financial_analyst,
    tools=[FinancialDocumentTool.read_data_tool],
    async_execution=False,
)