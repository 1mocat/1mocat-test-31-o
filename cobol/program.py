from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_records(path: Path, size: int) -> list[bytes]:
    """Read a sequential fixed-width COBOL file without adding line endings."""
    raw = path.read_bytes()
    return [raw[offset : offset + size] for offset in range(0, len(raw), size)]


def write_records(path: Path, records: list[bytes]) -> None:
    path.write_bytes(b"".join(records))


def main() -> None:
    input_path = ROOT / "src" / "INPUT.DAT"
    input_record = input_path.read_bytes()
    if not input_record:
        print("Error: Input file is empty")
        return

    # The COBOL record is 22 bytes (4 + 4 + 4 + 10). Accept a short final
    # record too, as the supplied fixture omits leading zeroes in its amount.
    input_record = input_record.ljust(22, b" ")
    buyer_id = input_record[0:4]
    seller_id = input_record[4:8]
    book_id = input_record[8:12]
    amount_text = input_record[12:22].strip()
    try:
        amount = int(amount_text or b"0")
    except ValueError:
        print("Transaction failed due to validation errors")
        return

    accounts_path = ROOT / "data" / "ACCOUNTS.DAT"
    books_path = ROOT / "data" / "BOOKS.DAT"
    transactions_path = ROOT / "data" / "TRANSACTIONS.DAT"
    accounts = read_records(accounts_path, 34)
    books = read_records(books_path, 28)

    buyer_found = any(record[0:4] == buyer_id for record in accounts)
    seller_found = any(record[0:4] == seller_id for record in accounts)
    matching_books = [record for record in books if record[0:4] == book_id]
    book_found = bool(matching_books)
    valid_owner = any(record[24:28] == seller_id for record in matching_books)

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    updated_accounts = []
    for record in accounts:
        account_id = record[0:4]
        if account_id == buyer_id or account_id == seller_id:
            balance = int(record[24:34])
            if account_id == buyer_id:
                balance -= amount
            if account_id == seller_id:
                balance += amount
            # PIC 9(10) stores ten decimal digits.
            balance %= 10**10
            record = record[:24] + f"{balance:010d}".encode("ascii")
        updated_accounts.append(record)
    write_records(accounts_path, updated_accounts)

    updated_books = []
    for record in books:
        if record[0:4] == book_id:
            record = record[:24] + buyer_id
        updated_books.append(record)
    write_records(books_path, updated_books)

    transaction = (
        book_id
        + f"{amount % (10**10):010d}".encode("ascii")
        + seller_id
        + buyer_id
    )
    with transactions_path.open("ab") as output:
        output.write(transaction)
    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
