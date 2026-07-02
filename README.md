# 10-K report fetcher

## Description
This project contains CLI script for downloading latest 10-K reports for provided list of CIK from https://sec.gov.
The purpose is to demonstrate my skills for a job interview.

## Installation
Project uses `uv` for a package management so:
1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)
2. `uv sync`

## Usage
1. Lookup CIK for required companies on [sec.gov](https://www.sec.gov/search-filings)
2. Paste them into `./cik_list` file 1 CIK per line (only numbers, can be with or without leading zeros) or use existing in this repo file
3. `uv run main.py ./cik_list <output_dir_path>`
4. Output dir after script's execution:
![output dir](/images/output_dir.png)

## Tech Stack
See `pyproject.toml`
