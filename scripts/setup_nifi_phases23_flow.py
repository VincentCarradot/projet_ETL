from __future__ import annotations

import argparse

from setup_nifi_phase1_flow import (
    NifiClient,
    STANDARD_BUNDLE,
    UPDATE_ATTRIBUTE_BUNDLE,
    ensure_connection,
    ensure_group,
    ensure_processor,
    flow,
)


def create_command_processor(
    client: NifiClient,
    group_id: str,
    name: str,
    arguments: str,
    x: float,
    y: float,
) -> str:
    return ensure_processor(
        client,
        group_id,
        name,
        "org.apache.nifi.processors.standard.ExecuteStreamCommand",
        STANDARD_BUNDLE,
        x,
        y,
        {
            "Working Directory": "/opt/nifi/project",
            "Command Path": "python3",
            "argumentsStrategy": "Command Arguments Property",
            "Command Arguments": arguments,
            "Argument Delimiter": ";",
            "Ignore STDIN": "true",
            "Output Destination Attribute": None,
            "Max Attribute Length": "256",
            "Output MIME Type": "text/plain",
        },
        ["original", "nonzero status"],
    )


def create_pipeline(
    client: NifiClient,
    group_id: str,
    phase: str,
    commands: list[tuple[str, str]],
    log_filename: str,
) -> None:
    trigger = ensure_processor(
        client,
        group_id,
        f"Trigger {phase}",
        "org.apache.nifi.processors.standard.GenerateFlowFile",
        STANDARD_BUNDLE,
        0,
        0,
        {
            "File Size": "0 B",
            "Batch Size": "1",
            "Data Format": "Text",
            "Unique FlowFiles": "false",
            "Custom Text": f"{phase} execution started",
            "Character Set": "UTF-8",
        },
        scheduling_period="1 day",
    )

    previous = trigger
    x = 360
    for name, arguments in commands:
        processor_id = create_command_processor(client, group_id, name, arguments, x, 0)
        ensure_connection(client, group_id, previous, processor_id, "success" if previous == trigger else "output stream")
        previous = processor_id
        x += 360

    attributes = ensure_processor(
        client,
        group_id,
        f"Set {phase} log filename",
        "org.apache.nifi.processors.attributes.UpdateAttribute",
        UPDATE_ATTRIBUTE_BUNDLE,
        x,
        0,
        {
            "Store State": "Do not store state",
            "canonical-value-lookup-cache-size": "100",
            "filename": log_filename,
        },
    )
    output = ensure_processor(
        client,
        group_id,
        f"Write {phase} execution log",
        "org.apache.nifi.processors.standard.PutFile",
        STANDARD_BUNDLE,
        x + 360,
        0,
        {
            "Directory": "/opt/nifi/project/data/nifi_runs",
            "Conflict Resolution Strategy": "replace",
            "Create Missing Directories": "true",
        },
        ["success", "failure"],
    )
    ensure_connection(client, group_id, previous, attributes, "output stream")
    ensure_connection(client, group_id, attributes, output, "success")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create NiFi process groups for Phases II and III.")
    parser.add_argument("--url", default="https://localhost:8443/nifi-api")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default="ProjetNiFi2026!")
    args = parser.parse_args()

    client = NifiClient(args.url, args.username, args.password)
    root_id = flow(client, "root")["processGroupFlow"]["id"]

    phase2_id = ensure_group(client, root_id, "Phase II - Resolution identite films", 520, 360)
    create_pipeline(
        client,
        phase2_id,
        "Phase II",
        [
            ("Resolve movie identities", "scripts/resolve_identity.py"),
            ("Create identity labeling sample", "scripts/create_labeling_sample.py"),
        ],
        "phase2_execution.log",
    )

    phase3_id = ensure_group(client, root_id, "Phase III - Fusion donnees films", 520, 700)
    create_pipeline(
        client,
        phase3_id,
        "Phase III",
        [
            ("Fuse movie records", "scripts/fuse_movies.py"),
            ("Create fusion evaluation sample", "scripts/create_fusion_evaluation_sample.py"),
        ],
        "phase3_execution.log",
    )

    print("Ready: Phase II - Resolution identite films")
    print("Ready: Phase III - Fusion donnees films")


if __name__ == "__main__":
    main()

