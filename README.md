# 10-K report fetcher

## Description
This project contains CLI script for downloading latest 10-K reports for provided list of CIK from https://sec.gov.
The purpose is to demonstrate my skills for a job interview.

## Installation
Project uses `uv` for a package management so:
0. Install `uv` (https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)
1. `uv sync --locked`

## Usage
1. Lookup CIK for required companies 
2. Paste them into `./cik_list` file
3. `uv run main.py ./cik_list <output_dir_path>`

## Tech Stack
See `pyproject.toml`
