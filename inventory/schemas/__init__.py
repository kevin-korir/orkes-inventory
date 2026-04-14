import re
from importlib import resources
from pathlib import Path

import yaml
from conductor.client.http.models import SchemaDef, SchemaType
from conductor.client.schema_client import SchemaClient

_globals_file = "00_globals.yaml"
_global_defs = {}
_loaded_schemas = []
_seen_schema_keys = {}

for path in resources.files(__name__).iterdir():
    if path.is_file() and path.suffix.lower() in (".yaml", ".yml"):
        if path.name == _globals_file:
            continue
        if not _global_defs:
            with Path(path).parent.joinpath(_globals_file).open("r") as f:
                obj = yaml.safe_load(f)
                assert isinstance(obj, dict), "Global definitions is not a valid schema."
            for key, value in obj.items():
                _global_defs[key] = value
        with path.open("r") as file:
            obj = yaml.safe_load(file)
            name, data = list(obj.items())[0]
            # Duplicate key check
            if name in _seen_schema_keys:
                raise Exception(
                    f"Duplicate schema key '{name}' found in files: "
                    f"{_seen_schema_keys[name]} and {path.name}"
                )
            _seen_schema_keys[name] = path.name
            assert isinstance(data, dict), f"Schema file {path} does not contain a valid schema."
            yaml_str = yaml.dump(data)
            for match in re.finditer(r"\$ref: '#/\$defs/(\w+)'", yaml_str):
                if not match:
                    continue
                ref_key = match.group(1)
                # Check if reference exists in local $defs otherwise enforce global $defs
                if ref_key not in data.get("$defs", {}):
                    assert ref_key in _global_defs, (
                        f"Reference '{ref_key}' not found in global definitions."
                    )
                    print(f"Adding {ref_key} to local $defs from global definitions.")
                    data.setdefault("$defs", {})[ref_key] = _global_defs[ref_key]
            schema = SchemaDef(
                name=name,
                type=SchemaType.JSON,
                version=1,
                data=data,
            )
            _loaded_schemas.append(schema)

_loaded_schemas.sort(key=lambda x: x.name)


def register_schemas(schema_client: SchemaClient):
    for schema in _loaded_schemas:
        print(f"Registering schema: {schema.name}/{schema.version}")
        schema_client.register_schema(schema)


def delete_schemas(schema_client: SchemaClient):
    for schema in _loaded_schemas:
        print(f"Deleting schema: {schema.name}/{schema.version}")
        try:
            schema_client.delete_schema(schema.name, schema.version)
        except Exception as e:
            print(f"Failed to delete schema {schema.name}/{schema.version}: {e}")


def delete_all_schemas(schema_client: SchemaClient):
    schemas = schema_client.get_all_schemas()
    for schema in schemas:
        print(f"Deleting schema: {schema.name}/{schema.version}")
        try:
            schema_client.delete_schema(schema.name, schema.version)
        except Exception as e:
            print(f"Failed to delete schema {schema.name}/{schema.version}: {e}")


# Report any loaded schemas that are not used by any workflow
def unused_schemas_check(workflow_schemas: list[str], task_schemas: list[str]):
    all_schema_names = set(get_loaded_schema_names())
    used_schema_names = set().union(workflow_schemas, task_schemas)
    unused_schema_names = sorted(all_schema_names - used_schema_names)

    if unused_schema_names:
        raise RuntimeError(
            f"Unused schemas ({len(unused_schema_names)}): \n" + ",\n".join(unused_schema_names)
        )
    else:
        print("All loaded schemas are referenced by at least one workflow.")


def get_loaded_schema_names() -> list[str]:
    return [s.name for s in _loaded_schemas]
