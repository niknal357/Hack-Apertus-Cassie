"""The css.ch crawl (pages/ and pdfs/ under the knowledge folder) is not in the repository. Scripts that read it
call `need_crawl` first, so a missing crawl stops them with one clear sentence instead of empty results."""
from pathlib import Path


def has_crawl(kb: str | Path) -> bool:
    return any((Path(kb) / "pages").glob("*/*"))


def need_crawl(kb: str | Path) -> None:
    if not has_crawl(kb):
        raise SystemExit(f"This needs a local crawl of css.ch in {Path(kb) / 'pages'}, which is not in the repository. "
                         "Build it first: see knowledge/css-website/README.md, 'Rebuilding the crawl'.")
