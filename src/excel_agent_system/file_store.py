from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from .state import FileArtifact


def persist_upload(uploaded_file, destination_dir: Path) -> FileArtifact:
    destination_dir.mkdir(parents=True, exist_ok=True)
    artifact_id = str(uuid4())
    target_path = destination_dir / f"{artifact_id}_{uploaded_file.name}"

    target_path.write_bytes(uploaded_file.getbuffer())

    return FileArtifact(
        artifact_id=artifact_id,
        name=uploaded_file.name,
        path=target_path,
        source="upload",
        mime_type=getattr(uploaded_file, "type", "application/octet-stream"),
    )

