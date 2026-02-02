import os

from .utils import parse_optional_int

PDF_PATH = os.getenv("PDF_PATH", "form.pdf")
OUTPUT_PDF_PATH = os.getenv("OUTPUT_PDF_PATH", "form_replaced.pdf")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
REPLACEMENT_INSTRUCTIONS = os.getenv(
    "REPLACEMENT_INSTRUCTIONS",
    "Use the context to replace the line with the best-fitting value or wording. "
    "If the context is not relevant or no change is needed, return the original "
    "line unchanged.",
)

RAGIE_BASE_URL = "https://api.ragie.ai"
RAGIE_API_KEY = ""
RAGIE_TOP_K = int(os.environ.get("RAGIE_TOP_K", "50"))
RAGIE_RERANK = os.environ.get("RAGIE_RERANK", "true").lower() == "true"
OPENAI_API_KEY = ""

MAX_PAGES = int(os.getenv("MAX_PAGES", "0"))  # 0 means no limit
MAX_LINES = int(os.getenv("MAX_LINES", "0"))  # 0 means no limit
REQUEST_TIMEOUT_SECONDS = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "45"))
PRINT_LINE_BEFORE_AFTER = os.getenv("PRINT_LINE_BEFORE_AFTER", "true").lower() == "true"

LINE_RANGE_START_RAW = os.environ.get("LINE_RANGE_START", "6").strip()
LINE_RANGE_END_RAW = os.environ.get("LINE_RANGE_END", "15").strip()
LINE_RANGE_START = parse_optional_int(LINE_RANGE_START_RAW)
LINE_RANGE_END = parse_optional_int(LINE_RANGE_END_RAW)
