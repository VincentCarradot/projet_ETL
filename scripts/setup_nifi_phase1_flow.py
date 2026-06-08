from __future__ import annotations

import argparse
import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


ROOT_GROUP_ID = "root"
MAIN_GROUP_NAME = "Phase I - Traduction sources films vers XML"

STANDARD_BUNDLE = {"group": "org.apache.nifi", "artifact": "nifi-standard-nar", "version": "2.6.0"}
UPDATE_ATTRIBUTE_BUNDLE = {"group": "org.apache.nifi", "artifact": "nifi-update-attribute-nar", "version": "2.6.0"}


class NifiClient:
    def __init__(self, base_url: str, username: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.ctx = ssl._create_unverified_context()
        self.token = self._login(username, password)

    def _login(self, username: str, password: str) -> str:
        data = urllib.parse.urlencode({"username": username, "password": password}).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/access/token",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with urllib.request.urlopen(request, context=self.ctx, timeout=30) as response:
            return response.read().decode("utf-8")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Authorization": f"Bearer {self.token}"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, context=self.ctx, timeout=60) as response:
                payload = response.read().decode("utf-8")
                return json.loads(payload) if payload else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"NiFi API error {exc.code} on {method} {path}: {detail}") from exc


def flow(client: NifiClient, group_id: str) -> dict[str, Any]:
    if group_id == ROOT_GROUP_ID:
        return client.request("GET", "/flow/process-groups/root")
    return client.request("GET", f"/flow/process-groups/{group_id}")


def group_children(client: NifiClient, group_id: str) -> dict[str, Any]:
    return flow(client, group_id)["processGroupFlow"]["flow"]


def find_group(client: NifiClient, parent_id: str, name: str) -> dict[str, Any] | None:
    for group in group_children(client, parent_id).get("processGroups", []):
        if group["component"]["name"] == name:
            return group
    return None


def ensure_group(client: NifiClient, parent_id: str, name: str, x: float, y: float) -> str:
    existing = find_group(client, parent_id, name)
    if existing:
        return existing["id"]
    body = {
        "revision": {"clientId": "codex", "version": 0},
        "component": {"name": name, "position": {"x": x, "y": y}},
    }
    return client.request("POST", f"/process-groups/{parent_id}/process-groups", body)["id"]


def find_processor(client: NifiClient, group_id: str, name: str) -> dict[str, Any] | None:
    for processor in group_children(client, group_id).get("processors", []):
        if processor["component"]["name"] == name:
            return processor
    return None


def create_processor(client: NifiClient, group_id: str, name: str, processor_type: str, bundle: dict[str, str], x: float, y: float) -> dict[str, Any]:
    body = {
        "revision": {"clientId": "codex", "version": 0},
        "component": {
            "type": processor_type,
            "bundle": bundle,
            "name": name,
            "position": {"x": x, "y": y},
        },
    }
    return client.request("POST", f"/process-groups/{group_id}/processors", body)


def update_processor(
    client: NifiClient,
    entity: dict[str, Any],
    properties: dict[str, Any],
    auto_terminated: list[str] | None = None,
    scheduling_period: str | None = None,
) -> dict[str, Any]:
    component = entity["component"]
    config = {"properties": properties}
    if auto_terminated is not None:
        config["autoTerminatedRelationships"] = auto_terminated
    if scheduling_period is not None:
        config["schedulingPeriod"] = scheduling_period
    body = {
        "revision": entity["revision"],
        "component": {
            "id": entity["id"],
            "name": component["name"],
            "position": component["position"],
            "config": config,
        },
    }
    return client.request("PUT", f"/processors/{entity['id']}", body)


def ensure_processor(
    client: NifiClient,
    group_id: str,
    name: str,
    processor_type: str,
    bundle: dict[str, str],
    x: float,
    y: float,
    properties: dict[str, Any],
    auto_terminated: list[str] | None = None,
    scheduling_period: str | None = None,
) -> str:
    entity = find_processor(client, group_id, name)
    if entity is None:
        entity = create_processor(client, group_id, name, processor_type, bundle, x, y)
    entity = update_processor(client, entity, properties, auto_terminated, scheduling_period)
    return entity["id"]


def existing_connection(client: NifiClient, group_id: str, source_id: str, destination_id: str, relationship: str) -> bool:
    for connection in group_children(client, group_id).get("connections", []):
        component = connection["component"]
        if (
            component["source"]["id"] == source_id
            and component["destination"]["id"] == destination_id
            and relationship in component.get("selectedRelationships", [])
        ):
            return True
    return False


def ensure_connection(client: NifiClient, group_id: str, source_id: str, destination_id: str, relationship: str) -> None:
    if existing_connection(client, group_id, source_id, destination_id, relationship):
        return
    body = {
        "revision": {"clientId": "codex", "version": 0},
        "component": {
            "source": {"id": source_id, "groupId": group_id, "type": "PROCESSOR"},
            "destination": {"id": destination_id, "groupId": group_id, "type": "PROCESSOR"},
            "selectedRelationships": [relationship],
        },
    }
    client.request("POST", f"/process-groups/{group_id}/connections", body)


def create_source_branch(client: NifiClient, group_id: str, source: str, input_filename: str, output_filename: str) -> None:
    get_file = ensure_processor(
        client,
        group_id,
        f"Get {input_filename}",
        "org.apache.nifi.processors.standard.GetFile",
        STANDARD_BUNDLE,
        0,
        0,
        {
            "Input Directory": "/opt/nifi/project/data/sources",
            "File Filter": input_filename,
            "Batch Size": "1",
            "Keep Source File": "true",
            "Recurse Subdirectories": "false",
            "Polling Interval": "60 sec",
            "Ignore Hidden Files": "true",
            "Minimum File Age": "0 sec",
            "Minimum File Size": "0 B",
        },
    )
    update_attribute = ensure_processor(
        client,
        group_id,
        f"Set {source} attributes",
        "org.apache.nifi.processors.attributes.UpdateAttribute",
        UPDATE_ATTRIBUTE_BUNDLE,
        360,
        0,
        {
            "Store State": "Do not store state",
            "canonical-value-lookup-cache-size": "100",
            "filename": output_filename,
            "source.name": source,
        },
    )
    execute = ensure_processor(
        client,
        group_id,
        f"Convert {source} to integrated XML",
        "org.apache.nifi.processors.standard.ExecuteStreamCommand",
        STANDARD_BUNDLE,
        720,
        0,
        {
            "Working Directory": "/opt/nifi/project",
            "Command Path": "python3",
            "argumentsStrategy": "Command Arguments Property",
            "Command Arguments": f"scripts/nifi_convert_to_xml.py;--source;{source}",
            "Argument Delimiter": ";",
            "Ignore STDIN": "false",
            "Output Destination Attribute": None,
            "Max Attribute Length": "256",
            "Output MIME Type": "application/xml",
        },
        ["original", "nonzero status"],
    )
    put_file = ensure_processor(
        client,
        group_id,
        f"Write {output_filename}",
        "org.apache.nifi.processors.standard.PutFile",
        STANDARD_BUNDLE,
        1080,
        0,
        {
            "Directory": "/opt/nifi/project/data/nifi_xml",
            "Conflict Resolution Strategy": "replace",
            "Create Missing Directories": "true",
        },
        ["success", "failure"],
    )

    ensure_connection(client, group_id, get_file, update_attribute, "success")
    ensure_connection(client, group_id, update_attribute, execute, "success")
    ensure_connection(client, group_id, execute, put_file, "output stream")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the Phase I NiFi process groups and processors.")
    parser.add_argument("--url", default="https://localhost:8443/nifi-api")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default="ProjetNiFi2026!")
    args = parser.parse_args()

    client = NifiClient(args.url, args.username, args.password)
    root_id = flow(client, ROOT_GROUP_ID)["processGroupFlow"]["id"]
    main_group_id = ensure_group(client, root_id, MAIN_GROUP_NAME, 520, 20)

    branches = [
        ("IMDb CSV to XML", "imdb", "source_imdb.csv", "source_imdb.xml", 0, 0),
        ("TMDb JSON to XML", "tmdb", "source_tmdb.json", "source_tmdb.xml", 0, 260),
        ("Wikidata JSON to XML", "wikidata", "source_wikidata.json", "source_wikidata.xml", 0, 520),
    ]
    for group_name, source, input_filename, output_filename, x, y in branches:
        subgroup_id = ensure_group(client, main_group_id, group_name, x, y)
        create_source_branch(client, subgroup_id, source, input_filename, output_filename)
        print(f"Ready: {group_name}")

    print(f"Phase I process group ready: {MAIN_GROUP_NAME}")


if __name__ == "__main__":
    main()
