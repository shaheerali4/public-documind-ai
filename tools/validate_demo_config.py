"""Validate a DocuMind AI public demo JSON configuration."""

import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "sample-config.schema.json"


class DuplicateConfigKey(ValueError):
    pass


def require_unique_keys(pairs):
    config = {}
    for key, value in pairs:
        if key in config:
            raise DuplicateConfigKey
        config[key] = value
    return config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", help="Path to the public demo JSON configuration, or - for stdin")
    args = parser.parse_args()

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        if args.config == "-":
            contents = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            contents = Path(args.config).read_text(encoding="utf-8-sig")
        config = json.loads(contents, object_pairs_hook=require_unique_keys)
    except DuplicateConfigKey:
        print("Invalid JSON: a config key appears more than once.", file=sys.stderr)
        return 1
    except json.JSONDecodeError as error:
        print(f"Invalid JSON at line {error.lineno}, column {error.colno}.", file=sys.stderr)
        return 1
    except (OSError, UnicodeError):
        print("Could not read the config as UTF-8.", file=sys.stderr)
        return 1

    errors = list(Draft202012Validator(schema).iter_errors(config))
    if errors:
        messages = []
        for error in errors:
            if error.validator == "required":
                missing = [name for name in error.validator_value if name not in error.instance]
                messages.append(f"Add the required fields {', '.join(missing)}.")
            else:
                # Schema error messages can include input values.
                messages.append(f"{error.json_path}: failed the {error.validator} schema rule.")
        for message in dict.fromkeys(messages):
            print(message, file=sys.stderr)
        return 1

    print("Demo configuration is valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
