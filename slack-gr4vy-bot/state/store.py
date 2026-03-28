import json
import os
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta


@dataclass
class PendingApproval:
    approval_id: str
    channel_id: str
    thread_ts: str
    original_ts: str
    question: str
    answer: str
    sources: list[str]
    is_best_effort: bool
    created_at: str  # ISO 8601


class StateStore:
    def __init__(self, file_path: str):
        self._lock = threading.Lock()
        self._store: dict[str, PendingApproval] = {}
        self._file_path = file_path
        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        self._load()

    def create(
        self,
        channel_id: str,
        thread_ts: str,
        original_ts: str,
        question: str,
        answer: str,
        sources: list[str],
        is_best_effort: bool = False,
    ) -> str:
        approval_id = str(uuid.uuid4())
        with self._lock:
            self._store[approval_id] = PendingApproval(
                approval_id=approval_id,
                channel_id=channel_id,
                thread_ts=thread_ts,
                original_ts=original_ts,
                question=question,
                answer=answer,
                sources=sources,
                is_best_effort=is_best_effort,
                created_at=datetime.utcnow().isoformat(),
            )
            self._persist()
        return approval_id

    def get(self, approval_id: str) -> PendingApproval | None:
        return self._store.get(approval_id)

    def update_answer(self, approval_id: str, new_answer: str) -> bool:
        with self._lock:
            entry = self._store.get(approval_id)
            if not entry:
                return False
            self._store[approval_id] = PendingApproval(**{**asdict(entry), "answer": new_answer})
            self._persist()
        return True

    def delete(self, approval_id: str):
        with self._lock:
            self._store.pop(approval_id, None)
            self._persist()

    def _persist(self):
        with open(self._file_path, "w") as f:
            json.dump({k: asdict(v) for k, v in self._store.items()}, f, indent=2)

    def _load(self):
        try:
            with open(self._file_path) as f:
                data = json.load(f)
            cutoff = datetime.utcnow() - timedelta(days=7)
            self._store = {
                k: PendingApproval(**v)
                for k, v in data.items()
                if datetime.fromisoformat(v["created_at"]) > cutoff
            }
        except (FileNotFoundError, json.JSONDecodeError):
            pass
