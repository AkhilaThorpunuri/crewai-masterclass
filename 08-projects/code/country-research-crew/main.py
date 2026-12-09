"""
Start button: builds the crew and runs it for one country.

Usage (from the repo root):
    .venv\\Scripts\\python 13-simple-crew-agent\\code\\main.py Japan
    .venv\\Scripts\\python 13-simple-crew-agent\\code\\main.py "New Zealand"

Output: 13-simple-crew-agent/code/output/<country>.md
"""

import argparse
import os
import re
import sys
from pathlib import Path

# Turn off CrewAI telemetry before crewai is imported (same as common/config.py).
import logging
import warnings
warnings.filterwarnings("ignore")
logging.getLogger("crewai.llms.base_llm").setLevel(logging.ERROR)

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
# CrewAI prints emoji; the default Windows console encoding can't, so force UTF-8.
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

import atexit
import urllib.error
import urllib.request

try:
    with urllib.request.urlopen("http://localhost:5000/", timeout=1.5):
        pass
    import mlflow

    mlflow.set_tracking_uri("http://localhost:5000/")
    mlflow.set_experiment("crewai-masterclass")
    mlflow.crewai.autolog()
    atexit.register(mlflow.flush_trace_async_logging)
except (urllib.error.URLError, OSError):
    print(
        "[WARNING] MLflow server is not running at http://localhost:5000/ - traces will not be recorded.\n"
        "          Start it in another terminal with:\n"
        "          .venv\\Scripts\\mlflow.exe server --host 127.0.0.1 --port 5000\n",
        file=sys.stderr,
    )

from crewai import Crew, Process

from agent import create_country_researcher
from llm import create_llm
from tasks import create_country_report_task

OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def strip_code_fences(markdown: str) -> str:
    """Some LLMs wrap their answer in ```markdown ... ``` despite being asked not to."""
    match = re.fullmatch(r"\s*```(?:markdown|md)?\s*\n(.*?)\n```\s*", markdown, flags=re.DOTALL)
    return match.group(1) if match else markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Research a country and write a Markdown fact sheet.")
    parser.add_argument("country", help="Country name, e.g. Japan")
    args = parser.parse_args()

    country = args.country.strip()
    output_file = OUTPUT_DIR / f"{re.sub(r'[^A-Za-z0-9]+', '_', country).strip('_').lower()}.md"

    researcher = create_country_researcher(create_llm())
    report_task = create_country_report_task(researcher, output_file)

    crew = Crew(
        agents=[researcher],
        tasks=[report_task],
        process=Process.sequential,
    )
    result = crew.kickoff(inputs={"country": country})

    output_file.write_text(strip_code_fences(result.raw).strip() + "\n", encoding="utf-8")
    print(f"\nSaved: {output_file}")


if __name__ == "__main__":
    main()
