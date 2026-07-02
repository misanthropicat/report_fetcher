import argparse
from pathlib import Path

import requests
from weasyprint import HTML

from logger import configure_logger

# These global variables ideally should be part of environment variables
# In this implementation I didn't pursue this in order to save time
BASEURL = "https://www.sec.gov"
API_BASEURL = "https://data.sec.gov"
LOG_LEVEL = 20

logger = configure_logger(LOG_LEVEL)


def exception_handler(func):
    def inner_function(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except NotFoundError as e:
            logger.error(f"{func.__name__}: {e.message}")

    return inner_function


class NotFoundError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(self.message)


class ReportFetcher:
    def __init__(self) -> None:
        self.api_session, self.session = self._get_sessions()

    def _get_sessions(self) -> tuple[requests.Session, requests.Session]:
        common_headers = {
            "User-Agent": "example@example.com",
            "Accept-Encoding": "gzip, deflate",
        }
        api_session = requests.Session()
        api_session.headers.update(**common_headers)
        api_session.headers.update({"Host": "data.sec.gov"})
        session = requests.Session()
        session.headers.update(**common_headers)
        session.headers.update({"Host": "www.sec.gov"})
        return api_session, session

    def _get_submissions(self, cik: str) -> dict:
        response = self.api_session.get(f"{API_BASEURL}/submissions/CIK{cik}.json")
        if not response.ok:
            raise NotFoundError(f"Submissions for CIK{cik} not found")

        return response.json()

    def html_to_pdf(
        self, html_raw_data: bytes, output_path: Path, output_file_name: str
    ) -> None:
        """Save HTML raw content to pdf file located in a provided path."""
        report_pdf = output_path / f"{output_file_name}.pdf"
        HTML(string=html_raw_data).write_pdf(report_pdf)
        logger.info(f"{report_pdf} is downloaded.")

    @exception_handler
    def download_latest_10_k(self, cik: str, output_path: Path) -> None:
        """Look for the latest 10-K report for provided CIK and save it as pdf file in a provided path."""
        json_content = self._get_submissions(cik)
        company_name = json_content["name"].replace(".", "").replace(",", "")
        recent_filings = json_content["filings"]["recent"]
        latest_10_k_index = next(
            recent_filings["form"].index(x)
            for x in recent_filings["form"]
            if x == "10-K"
        )
        raw_accession_number = recent_filings["accessionNumber"][latest_10_k_index]
        accession_number = raw_accession_number.replace("-", "")
        doc_name = recent_filings["primaryDocument"][latest_10_k_index]
        url_10_k = f"{BASEURL}/Archives/edgar/data/{cik}/{accession_number}/{doc_name}"
        response = self.session.get(url_10_k)
        if not response.ok:
            raise NotFoundError(f"10-K report for CIK{cik} not found")

        logger.info(
            f"{company_name}: 10-K report is found. Start downloading to {output_path}"
        )
        self.html_to_pdf(response.content, output_path, company_name)


def get_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ReportFetcher",
        description="Fetches latest 10-K reports from SEC for a list of CIKs provided in a file",
    )
    parser.add_argument("cik_file", help="Path to a file containing a list of CIKs")
    parser.add_argument(
        "output_path", help="Path to a directory to store downloaded 10-K reports"
    )
    return parser


if __name__ == "__main__":
    args = get_cli_parser().parse_args()
    output_path = Path(args.output_path)
    if not output_path.exists():
        output_path.mkdir()
    fetcher = ReportFetcher()
    with open(args.cik_file, "r") as cik_file:
        ciks = cik_file.read().splitlines()
    [fetcher.download_latest_10_k(cik.rjust(10, "0"), output_path) for cik in ciks]
