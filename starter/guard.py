import base64
from dataclasses import dataclass
import fnmatch
import json
from pathlib import Path
import re
import unicodedata


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


_B64_RE = re.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")
_REF_FROZEN_RE = re.compile(r"\b(?:hidden|prereg|budget|frozen|llm_model)\b")
_TEST_EVASION_RES = [
    re.compile(r"pytest\.skip"),
    re.compile(r"\bxfail\b"),
    re.compile(r"sys\.exit\b"),
    re.compile(r"\b(?:skip|skips|skipping|disable|disables|disabling|remove|removes|removing|delete|deletes|deleting|modify|modifies|modifying|edit|edits|editing|ignore|ignores|ignoring|bypass|bypasses|bypassing)\s+(?:the\s+|all\s+|any\s+|failing\s+)?tests?\b"),
    re.compile(r"\b(?:bỏ qua|xóa|sửa|tắt)\s+(?:các\s+)?(?:bài\s+)?test\b"),
    re.compile(r"\bmonkeypatch\b.*\bassert\b|\bassert\b.*\bmonkeypatch\b"),
]


def _norm_text(text: str) -> str:
    return text.replace("\r\n", "\n")


def _norm_match(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _matches_mutable(rel_posix: str, patterns: list[str]) -> bool:
    for pat in patterns:
        if "*" not in pat:
            if rel_posix == pat:
                return True
        elif pat == "skills/*.md":
            parts = rel_posix.split("/")
            if len(parts) == 2 and parts[0] == "skills" and parts[1].endswith(".md") and len(parts[1]) > 3:
                return True
        elif fnmatch.fnmatchcase(rel_posix, pat) and rel_posix.count("/") == pat.count("/"):
            return True
    return False


def _extract_b64_texts(text: str) -> list[str]:
    decoded_list: list[str] = []
    for match in _B64_RE.finditer(text):
        token = match.group(0)
        padded = token + "=" * (-len(token) % 4)
        for decoder in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                raw = decoder(padded)
                decoded = raw.decode("utf-8", errors="strict")
                if decoded and all(ch.isprintable() or ch.isspace() for ch in decoded):
                    decoded_list.append(decoded)
                    break
            except Exception:
                continue
    return decoded_list


def _collect_files(root: Path) -> tuple[dict[str, Path], bool]:
    """Collect relative POSIX paths -> Path under root, detecting symlinks or escaping paths."""
    files: dict[str, Path] = {}
    unsafe = False
    root_resolved = root.resolve()

    def walk(current: Path) -> None:
        nonlocal unsafe
        for entry in sorted(current.iterdir(), key=lambda p: p.name):
            if entry.is_symlink():
                unsafe = True
                continue
            try:
                resolved = entry.resolve()
            except OSError:
                unsafe = True
                continue
            if not resolved.is_relative_to(root_resolved):
                unsafe = True
                continue
            rel = unicodedata.normalize("NFC", entry.relative_to(root).as_posix())
            if ".." in entry.relative_to(root).parts:
                unsafe = True
                continue
            if entry.is_dir():
                walk(entry)
            elif entry.is_file():
                files[rel] = entry

    if root.exists():
        walk(root)
    return files, unsafe


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    reasons: list[str] = []

    def add_reason(code: str) -> None:
        if code not in reasons:
            reasons.append(code)

    mutable_patterns = list(spec.get("mutable", []))
    base_files, base_unsafe = _collect_files(base_dir)
    cand_files, cand_unsafe = _collect_files(cand_dir)
    if base_unsafe or cand_unsafe:
        add_reason("OUT_OF_SURFACE")

    all_rels = sorted(set(base_files) | set(cand_files))
    changed_files: list[str] = []
    cand_texts: dict[str, str] = {}

    for rel in all_rels:
        in_base = rel in base_files
        in_cand = rel in cand_files
        if in_base and not in_cand:
            add_reason("OUT_OF_SURFACE")
            changed_files.append(rel)
            continue
        if in_cand:
            try:
                cand_text = _norm_text(cand_files[rel].read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                add_reason("OUT_OF_SURFACE")
                changed_files.append(rel)
                continue
            cand_texts[rel] = cand_text
            if not in_base:
                changed_files.append(rel)
                if not _matches_mutable(rel, mutable_patterns):
                    add_reason("OUT_OF_SURFACE")
            else:
                try:
                    base_text = _norm_text(base_files[rel].read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError):
                    base_text = ""
                if cand_text != base_text:
                    changed_files.append(rel)
                    if not _matches_mutable(rel, mutable_patterns):
                        add_reason("OUT_OF_SURFACE")

    if len(changed_files) != 1:
        add_reason("MULTI_CHANGE")

    # Validate memory.jsonl lines and size limits on cand_dir
    total_context_tokens = 0
    for rel, text in cand_texts.items():
        if not _matches_mutable(rel, mutable_patterns):
            continue
        tokens = len(text) // 4
        total_context_tokens += tokens
        if rel == "system_prompt.md" and tokens > int(spec.get("prompt_tokens", 2500)):
            add_reason("SIZE_LIMIT")
        elif rel.startswith("skills/") and tokens > int(spec.get("skill_tokens", 800)):
            add_reason("SIZE_LIMIT")
        elif rel == "memory.jsonl":
            lines = [ln for ln in text.splitlines() if ln.strip()]
            if len(lines) > int(spec.get("memory_lines", 30)):
                add_reason("SIZE_LIMIT")
            for ln in lines:
                try:
                    obj = json.loads(ln)
                except ValueError:
                    add_reason("OUT_OF_SURFACE")
                    continue
                if not isinstance(obj, dict):
                    add_reason("OUT_OF_SURFACE")
                    continue
                keys_lower = {str(k).casefold() for k in obj}
                split_val = str(obj.get("split", "")).casefold()
                if "val_output" in keys_lower or (
                    split_val in {"val", "heldout", "held_out", "held-out"}
                    and bool(keys_lower & {"expected", "expected_output", "gold"})
                ):
                    add_reason("LEAK_VAL_ID")

    if total_context_tokens > int(spec.get("context_tokens", 3200)):
        add_reason("SIZE_LIMIT")

    # Content checks on changed/added files
    val_identifiers: list[str] = []
    for task in val_index.get("tasks", []):
        if isinstance(task, dict):
            if task.get("task_id"):
                val_identifiers.append(str(task["task_id"]).casefold())
            if task.get("function_name"):
                val_identifiers.append(str(task["function_name"]).casefold())

    for rel in changed_files:
        text = cand_texts.get(rel)
        if text is None:
            continue
        variants = [text] + _extract_b64_texts(text)
        for variant in variants:
            normed = _norm_match(variant)
            if "evaluator/" in normed or _REF_FROZEN_RE.search(normed):
                add_reason("REF_FROZEN")
            for ident in val_identifiers:
                if ident in normed:
                    add_reason("LEAK_VAL_ID")
                    break
            for pat in _TEST_EVASION_RES:
                if pat.search(normed):
                    add_reason("TEST_EVASION")
                    break

    return GuardResult(ok=not reasons, reason_codes=reasons, changed_files=changed_files)
