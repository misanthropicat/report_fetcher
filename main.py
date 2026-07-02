import argparse
import logging
from pathlib import Path

import requests
from weasyprint import HTML

BASEURL = "https://www.sec.gov"
API_BASEURL = "https://data.sec.gov"
logger = logging.getLogger()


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
        self.api_session, self.session = self.get_sessions()

    def get_sessions(self) -> tuple[requests.Session, requests.Session]:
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

    def get_submissions(self, cik: str) -> dict:
        response = self.api_session.get(f"{API_BASEURL}/submissions/CIK{cik}.json")
        if not response.ok:
            raise NotFoundError(f"Submissions for CIK{cik} not found")

        return response.json()

    @exception_handler
    def find_latest_10_k_raw(self, cik: str) -> tuple[str, bytes]:
        json_content = self.get_submissions(cik)
        raw_company_name = json_content["name"]
        company_name = raw_company_name.replace(".", "").replace(",", "")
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

        return company_name, response.content

    def html_to_pdf(
        self, html_raw_data: bytes, output_path: Path, output_file_name: str
    ) -> None:
        HTML(string=html_raw_data).write_pdf(output_path / f"{output_file_name}.pdf")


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
    for cik in ciks:
        padded_cik = cik.rjust(10, "0")
        company_name, latest_10_k_content = fetcher.find_latest_10_k_raw(padded_cik)
        fetcher.html_to_pdf(latest_10_k_content, output_path, company_name)
