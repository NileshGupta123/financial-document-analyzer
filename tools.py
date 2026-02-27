import os
from dotenv import load_dotenv
load_dotenv()

from langchain_community.document_loaders import PyPDFLoader
from crewai.tools import tool


@tool("Read Financial Document")
def read_financial_document(path: str = "data/sample.pdf") -> str:
    """Read and extract text content from a financial PDF document.
    Use this tool to read and analyze the contents of a financial PDF file.
    Args:
        path: Path to the PDF file to read
    Returns:
        The full text content of the PDF document
    """
    if not os.path.exists(path):
        return f"Error: File not found at path '{path}'."

    try:
        loader = PyPDFLoader(file_path=path)
        docs = loader.load()

        if not docs:
            return "Error: No content could be extracted from the PDF."

        full_report = ""
        for i, page in enumerate(docs):
            content = page.page_content
            while "\n\n\n" in content:
                content = content.replace("\n\n\n", "\n\n")
            full_report += f"\n--- Page {i + 1} ---\n{content}\n"

        return full_report.strip() if full_report.strip() else "No readable content found."

    except Exception as e:
        return f"Error reading PDF: {str(e)}"


# Keep class for backward compatibility
class FinancialDocumentTool:
    read_data_tool = read_financial_document