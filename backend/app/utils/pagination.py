from math import ceil

from sqlalchemy import func, select

from app.schemas.common import PageMeta


def paginate(db, query, page: int, page_size: int):
    """Run `query` one page at a time. Returns (items, total_count)."""
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    items = db.scalars(query.limit(page_size).offset((page - 1) * page_size)).all()
    return items, total


def build_meta(page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(page=page, page_size=page_size, total=total, pages=max(1, ceil(total / page_size)))
