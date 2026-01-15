"""Tests for Goodreads CSV parser."""

from pathlib import Path

import pytest

from app.utils.csv_parser import parse_goodreads_csv

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_parse_sample_csv():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content)

    # Sample has 7 to-read books (excludes 2 read + 1 currently-reading)
    assert len(rows) == 7
    assert rows[0].title == "Shop Class as Soulcraft: An Inquiry into the Value of Work"
    assert rows[0].author == "Matthew B. Crawford"


def test_parse_all_shelves():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content, shelf_filter="")

    # All 10 rows (7 to-read + 2 read + 1 currently-reading)
    assert len(rows) == 10


def test_parse_read_shelf():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content, shelf_filter="read")

    assert len(rows) == 2
    titles = [r.title for r in rows]
    assert "Sapiens: A Brief History of Humankind" in titles
    assert "Dune" in titles


def test_page_count_parsed():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content)

    shop_class = next(r for r in rows if "Shop Class" in r.title)
    assert shop_class.page_count == 256


def test_rating_zero_becomes_none():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content)

    # to-read books have rating 0 in Goodreads, which should become None
    assert all(r.rating is None for r in rows)


def test_date_added_parsed():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content)

    shop_class = next(r for r in rows if "Shop Class" in r.title)
    assert shop_class.date_added == "2024/03/15"


def test_book_with_no_pages():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content)

    no_pages = next(r for r in rows if r.title == "A Book with No Pages")
    assert no_pages.page_count is None
    assert no_pages.author == "Unknown Author"


def test_handles_bom():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    bom_content = b"\xef\xbb\xbf" + content
    rows = parse_goodreads_csv(bom_content)

    assert len(rows) == 7
    assert rows[0].title == "Shop Class as Soulcraft: An Inquiry into the Value of Work"


def test_empty_csv_raises():
    with pytest.raises(ValueError, match="empty"):
        parse_goodreads_csv(b"")


def test_missing_columns_raises():
    csv_content = b"Name,Writer\nSome Book,Some Author\n"
    with pytest.raises(ValueError, match="Missing required columns"):
        parse_goodreads_csv(csv_content)


def test_no_shelf_column_includes_all():
    csv_content = b"Title,Author,Number of Pages\nBook One,Author A,200\nBook Two,Author B,300\n"
    rows = parse_goodreads_csv(csv_content)

    # Without Exclusive Shelf column, all rows included
    assert len(rows) == 2


def test_empty_rows_skipped():
    csv_content = b"Title,Author,Exclusive Shelf\n,,to-read\nReal Book,Real Author,to-read\n"
    rows = parse_goodreads_csv(csv_content)

    assert len(rows) == 1
    assert rows[0].title == "Real Book"


def test_title_with_commas():
    content = (FIXTURES_DIR / "goodreads_sample.csv").read_bytes()
    rows = parse_goodreads_csv(content)

    thinking = next(r for r in rows if "Thinking" in r.title)
    assert thinking.title == "Thinking, Fast and Slow"
    assert thinking.author == "Daniel Kahneman"
