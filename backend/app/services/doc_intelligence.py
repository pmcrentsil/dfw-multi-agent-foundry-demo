from __future__ import annotations

from pathlib import Path
from typing import Any

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential

from app.config import DOCUMENT_INTELLIGENCE_ENDPOINT, DOCUMENT_INTELLIGENCE_KEY


class DocumentIntelligenceService:
    """Uses Azure Document Intelligence to extract text, lines, and tables.

    The demo uses prebuilt-layout because it works well for PDFs, scanned reports,
    screenshots, and general operational documents.
    """

    def __init__(self) -> None:
        self.is_configured = bool(DOCUMENT_INTELLIGENCE_ENDPOINT and DOCUMENT_INTELLIGENCE_KEY)
        self.client = None
        if self.is_configured:
            self.client = DocumentIntelligenceClient(
                endpoint=DOCUMENT_INTELLIGENCE_ENDPOINT,
                credential=AzureKeyCredential(DOCUMENT_INTELLIGENCE_KEY),
            )

    def analyze_document(self, file_path: str | Path) -> dict[str, Any]:
        if not self.client:
            raise RuntimeError("Document Intelligence is not configured.")

        file_path = Path(file_path)
        with file_path.open("rb") as document:
            poller = self.client.begin_analyze_document(
                model_id="prebuilt-layout",
                body=document,
            )
            result = poller.result()

        lines: list[str] = []
        tables: list[list[list[str]]] = []

        for page in result.pages or []:
            for line in page.lines or []:
                lines.append(line.content)

        for table in result.tables or []:
            table_grid: dict[tuple[int, int], str] = {}
            max_row = 0
            max_col = 0
            for cell in table.cells:
                table_grid[(cell.row_index, cell.column_index)] = cell.content
                max_row = max(max_row, cell.row_index)
                max_col = max(max_col, cell.column_index)

            rows = []
            for r in range(max_row + 1):
                row = []
                for c in range(max_col + 1):
                    row.append(table_grid.get((r, c), ""))
                rows.append(row)
            tables.append(rows)

        return {
            "source_file": str(file_path),
            "pages": len(result.pages or []),
            "lines": lines,
            "text": "\n".join(lines),
            "tables": tables,
        }
