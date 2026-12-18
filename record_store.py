"""Shared JSON record storage with atomic replacement."""

import csv
import json
import os
import tempfile
from copy import deepcopy
from typing import Dict, List, Sequence, Union


PathLike = Union[str, os.PathLike]


class RecordConflictError(ValueError):
    """Report that a selected record no longer matches stored data."""


def _matching_records(
    filepath: PathLike,
    index: int,
    expected_record: Dict,
) -> List[Dict]:
    records = read_records(filepath, strict=True)
    if type(index) is not int or index not in range(len(records)):
        raise RecordConflictError("选中的历史记录已变化，请刷新后重试")
    if records[index] != expected_record:
        raise RecordConflictError("选中的历史记录已变化，请刷新后重试")
    return records


def read_records(filepath: PathLike, strict: bool = False) -> List[Dict]:
    """Read a JSON record list, optionally reporting invalid storage."""
    path = os.fspath(filepath)
    try:
        with open(path, "r", encoding="utf-8") as record_file:
            records = json.load(record_file)
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        if strict:
            raise ValueError("Unable to read records from {}: {}".format(path, exc)) from exc
        return []

    if not isinstance(records, list):
        if strict:
            raise ValueError("Records in {} must be a JSON list".format(path))
        return []
    if not all(isinstance(record, dict) for record in records):
        if strict:
            raise ValueError(
                "Records in {} must contain only dictionary objects".format(path)
            )
        return []
    return records


def replace_records(filepath: PathLike, records: List[Dict]) -> None:
    """Atomically replace a JSON record list on disk."""
    if not isinstance(records, list):
        raise ValueError("records must be a list")
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("records must contain only dictionary objects")

    path = os.fspath(filepath)
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    descriptor, temporary_path = tempfile.mkstemp(
        dir=parent,
        prefix=".liuyao_records_",
        suffix=".tmp",
    )

    try:
        temporary_file = os.fdopen(descriptor, "w", encoding="utf-8")
        descriptor = -1
        with temporary_file:
            json.dump(records, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        if descriptor != -1:
            try:
                os.close(descriptor)
            except OSError:
                pass
        try:
            os.unlink(temporary_path)
        except FileNotFoundError:
            pass
        except OSError:
            pass
        raise


def append_record(filepath: PathLike, record: Dict) -> int:
    """Append a copied record atomically and return its original index."""
    if not isinstance(record, dict):
        raise ValueError("record must be a dictionary")

    records = read_records(filepath, strict=True)
    index = len(records)
    records.append(deepcopy(record))
    replace_records(filepath, records)
    return index


def update_record_note(
    filepath: PathLike,
    index: int,
    expected_record: Dict,
    note: str,
) -> Dict:
    """Update one record note after validating its index and snapshot."""
    if not isinstance(note, str):
        raise ValueError("note must be a string")

    records = _matching_records(filepath, index, expected_record)
    records[index] = deepcopy(records[index])
    records[index]["note"] = note
    replace_records(filepath, records)
    return deepcopy(records[index])


def delete_record(
    filepath: PathLike,
    index: int,
    expected_record: Dict,
) -> Dict:
    """Delete one record after validating its index and snapshot."""
    records = _matching_records(filepath, index, expected_record)
    deleted = records.pop(index)
    replace_records(filepath, records)
    return deepcopy(deleted)


def clear_records_file(filepath: PathLike) -> bool:
    """Delete the records file, returning whether the operation succeeded."""
    path = os.fspath(filepath)
    try:
        if os.path.exists(path):
            os.unlink(path)
        return True
    except OSError:
        return False


def backup_records(source: PathLike, destination: PathLike) -> None:
    """Strictly read and atomically copy records to a destination."""
    records = read_records(source, strict=True)
    replace_records(destination, records)


def export_csv(
    filepath: PathLike,
    fieldnames: Sequence[str],
    rows: Sequence[Sequence[str]],
) -> None:
    """Atomically export generic rows as an Excel-compatible UTF-8 CSV."""
    path = os.fspath(filepath)
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    descriptor, temporary_path = tempfile.mkstemp(
        dir=parent,
        prefix=".{}.".format(os.path.basename(path)),
        suffix=".tmp",
    )

    try:
        temporary_file = os.fdopen(
            descriptor,
            "w",
            encoding="utf-8-sig",
            newline="",
        )
        descriptor = -1
        with temporary_file:
            writer = csv.writer(temporary_file)
            writer.writerow(list(fieldnames))
            writer.writerows(rows)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        if descriptor != -1:
            try:
                os.close(descriptor)
            except OSError:
                pass
        try:
            os.unlink(temporary_path)
        except FileNotFoundError:
            pass
        except OSError:
            pass
        raise
