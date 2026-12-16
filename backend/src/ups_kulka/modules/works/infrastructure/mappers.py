from ups_kulka.modules.works.domain.entities import Work, WorkImage
from ups_kulka.modules.works.infrastructure.tables import WorkRow


def work_to_domain(row: WorkRow) -> Work:
    images = tuple(
        WorkImage(
            media_id=m.media_id,
            position=m.position,
            url_prefix=m.url_prefix,
            blur_data_url=m.blur_data_url,
            width=m.width,
            height=m.height,
        )
        for m in sorted(row.media, key=lambda item: item.position)
    )
    product_ids = tuple(
        link.product_id for link in sorted(row.product_links, key=lambda item: item.position)
    )
    return Work(
        id=row.id,
        slug=row.slug,
        title=row.title,
        description=row.description,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
        images=images,
        product_ids=product_ids,
    )
