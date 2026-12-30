# Validate a public demo config

From the repository root, install `jsonschema` and run the checker with Python 3.

```sh
python -m pip install jsonschema
python tools/validate_demo_config.py sample-config.json
```

Replace `sample-config.json` with your own demo JSON path to check a copy. The checker accepts UTF-8 files with or without a byte order mark. The command exits with status 1 if the file cannot be read, contains invalid JSON or repeated keys, or fails the schema. Schema errors name missing required fields or show the field path and failed rule. The checker keeps values from the file out of its diagnostics.

Use `-` to check JSON from stdin. This lets you validate generated JSON without first saving it.

```sh
python tools/validate_demo_config.py - < sample-config.json
```

Use this command with fictional demo configuration files. The schema has a fixed set of fields and checks the demo settings. Review any free-text notes before sharing them.
