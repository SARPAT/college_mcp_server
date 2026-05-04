import sys
from db import init_db, get_uploader_by_key, insert_uploader


def validate_upload_key(api_key: str):
    return get_uploader_by_key(api_key)


def add_uploader(name: str, roll_no: str, section: str):
    init_db()
    uploader_id, raw_key = insert_uploader(name, roll_no, section)
    print(f"Uploader '{name}' registered with ID: {uploader_id}")
    print(f"API Key (store this securely — it will not be shown again): {raw_key}")
    return uploader_id, raw_key


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python auth.py <name> <roll_no> <section>")
        sys.exit(1)
    add_uploader(sys.argv[1], sys.argv[2], sys.argv[3])
