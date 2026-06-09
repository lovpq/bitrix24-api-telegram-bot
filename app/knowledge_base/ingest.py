"""Подготовка базы знаний: клон документации Bitrix24 и сбор Markdown-файлов.

Источник — открытый репозиторий официальной документации Bitrix24 REST API:
https://github.com/bitrix-tools/b24-rest-docs (раздел api-reference/).

Документации ~2376 .md-файлов, но Yandex AI Studio допускает не более 500 файлов
на один поисковый индекс. Поэтому мелкие файлы ОБЪЕДИНЯЮТСЯ в укрупнённые документы
(каждый исходник предваряется заголовком с его путём — для сохранения контекста и
источника). Так в индекс попадает ВЕСЬ контент, оставаясь в пределах лимита.
"""
from __future__ import annotations

import logging
import math
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

REPO_URL = "https://github.com/bitrix-tools/b24-rest-docs.git"
REPO_DIR = Path(__file__).resolve().parents[2] / "b24-rest-docs"
# Индексируем основной справочник по API.
DOCS_SUBDIR = "api-reference"
# Каталог с объединёнными документами (готовятся к загрузке в индекс).
COMBINED_DIR = Path(__file__).resolve().parents[2] / "kb_combined"
# Жёсткий лимит Yandex AI Studio — 500 файлов на индекс; берём с запасом.
MAX_INDEX_FILES = 450


def ensure_repo() -> Path:
    """Склонировать репозиторий документации (если ещё не склонирован)."""
    if REPO_DIR.exists():
        logger.info("Репозиторий документации уже на месте: %s", REPO_DIR)
        return REPO_DIR

    logger.info("Клонирую %s -> %s", REPO_URL, REPO_DIR)
    subprocess.run(
        ["git", "clone", "--depth", "1", REPO_URL, str(REPO_DIR)],
        check=True,
    )
    return REPO_DIR


def build_combined_documents(max_files: int = MAX_INDEX_FILES) -> list[Path]:
    """Объединить .md-файлы api-reference в <= max_files укрупнённых документов.

    Файлы сортируются по пути (соседние относятся к одному разделу) и упаковываются
    группами в объединённые .md. Возвращает список путей к объединённым документам.
    """
    max_files = max(1, min(max_files, 499))

    root = REPO_DIR / DOCS_SUBDIR
    if not root.exists():
        raise FileNotFoundError(
            f"Не найден каталог {root}. Сначала вызовите ensure_repo()."
        )

    md_files = sorted(p for p in root.rglob("*.md") if p.is_file())
    total = len(md_files)
    if total == 0:
        return []

    # Сколько исходных файлов класть в один объединённый документ.
    group_size = math.ceil(total / max_files)

    COMBINED_DIR.mkdir(exist_ok=True)
    for old in COMBINED_DIR.glob("*.md"):
        old.unlink()

    combined: list[Path] = []
    for idx, start in enumerate(range(0, total, group_size)):
        chunk = md_files[start : start + group_size]
        parts: list[str] = []
        for src in chunk:
            rel = src.relative_to(root)
            text = src.read_text(encoding="utf-8", errors="ignore")
            parts.append(f"\n\n===== Документ: {rel} =====\n\n{text}")
        out = COMBINED_DIR / f"kb_{idx:04d}.md"
        out.write_text("".join(parts), encoding="utf-8")
        combined.append(out)

    logger.info(
        "Объединил %s .md-файлов в %s документов (лимит индекса %s).",
        total,
        len(combined),
        max_files,
    )
    return combined
