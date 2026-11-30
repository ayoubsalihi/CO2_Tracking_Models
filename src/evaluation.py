"""Read a fixed dataset and score multiple-choice responses."""

import hashlib
import json
import re
from pathlib import Path


def load_questions(path: Path) -> tuple[list[dict], str]:
    contents = path.read_bytes()
    questions = []
    seen_ids = set()
    for line_number, line in enumerate(contents.decode("utf-8-sig").splitlines(), 1):
        try:
            item = json.loads(line)
            if not isinstance(item, dict):
                raise ValueError("expected an object")
            question_id = item.get("id")
            if not isinstance(question_id, str) or not question_id.strip() or question_id in seen_ids:
                raise ValueError("expected a unique nonempty id")
            question = item.get("question")
            if not isinstance(question, str) or not question.strip():
                raise ValueError("expected nonempty question text")
            answer = item.get("answer")
            if not isinstance(answer, str) or not re.fullmatch("[A-D]", answer):
                raise ValueError("expected an answer of A, B, C, or D")
        except ValueError as error:
            raise ValueError(f"{path}:{line_number}: {error}") from error
        seen_ids.add(question_id)
        questions.append(item)
    if not questions:
        raise ValueError(f"{path} has no questions.")
    return questions, hashlib.sha256(contents).hexdigest()


def score_answer(response: str, expected: str) -> dict:
    match = re.fullmatch(r"([A-D])\.?", response.strip().upper())
    extracted = match[1] if match else None
    return {
        "expected": expected,
        "extracted": extracted,
        "correct": extracted == expected,
        "invalid": extracted is None,
    }
