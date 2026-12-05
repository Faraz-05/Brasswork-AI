
import hashlib
import json
import os
from pathlib import Path

from src.schemas import Draft


def create_input_fingerprint(input_dir):
    """Create a fingerprint of the original input files."""

    input_dir = Path(input_dir)

    hasher = hashlib.sha256()

    for filename in [
        "applications.jsonl",
        "areas.json"
    ]:
        file_path = input_dir / filename

        hasher.update(filename.encode("utf-8"))
        hasher.update(file_path.read_bytes())

    return hasher.hexdigest()


def load_existing_drafts(file_path):
    """Load previously generated and schema-valid drafts."""

    file_path = Path(file_path)

    drafts = {}

    if not file_path.exists():
        return drafts

    with file_path.open(
        "r", encoding="utf-8"
    ) as file:

        for line_number, line in enumerate(
            file, start=1
        ):

            if not line.strip():
                continue

            try:

                raw = json.loads(line)

                draft = Draft.model_validate(
                    raw
                ).model_dump()

                drafts[
                    draft["application_id"]
                ] = draft

            except ValueError:

                print(
                    f"Warning: Ignoring invalid draft "
                    f"at line {line_number}"
                )

    return drafts


def save_checkpoint(drafts, file_path):
    """Atomically save the latest draft collection."""

    file_path = Path(file_path)

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = file_path.with_suffix(
        file_path.suffix + ".tmp"
    )

    with temp_path.open(
        "w", encoding="utf-8"
    ) as file:

        for draft in drafts.values():

            validated = Draft.model_validate(
                draft
            ).model_dump()

            file.write(
                json.dumps(
                    validated,
                    ensure_ascii=False
                ) + "\n"
            )

        file.flush()
        os.fsync(file.fileno())

    os.replace(temp_path, file_path)


def save_metadata(file_path, metadata):
    """Save checkpoint metadata atomically."""

    file_path = Path(file_path)

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = file_path.with_suffix(
        file_path.suffix + ".tmp"
    )

    with temp_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=2
        )

        file.flush()
        os.fsync(file.fileno())

    os.replace(temp_path, file_path)


def load_metadata(file_path):
    """Load checkpoint metadata."""

    file_path = Path(file_path)

    if not file_path.exists():
        return None

    with file_path.open(
        "r", encoding="utf-8"
    ) as file:

        return json.load(file)
