"""Safe caption rendering for social posts (specs/022-social-integrations)."""

DEFAULT_PRODUCT_CAPTION_TEMPLATE = (
    "🎈 {name}\n💰 Ціна: {price}\n\n{description}\n\nЗамовити на сайті: {url}"
)
DEFAULT_WORK_CAPTION_TEMPLATE = (
    "✨ Наша робота: {name}\n\n{description}\n\nБільше робіт на сайті: {url}"
)


def format_price_uah(price_kopecks: int | None) -> str:
    if price_kopecks is None:
        return ""
    uah = price_kopecks // 100
    kop = price_kopecks % 100
    if kop:
        return f"{uah} грн {kop:02d} коп"
    return f"{uah} грн"


def render_caption(
    template: str,
    *,
    is_product: bool,
    name: str,
    description: str,
    url: str,
    price_kopecks: int | None = None,
) -> str:
    """Substitute known placeholders safely without Python format-string evaluation."""
    clean_template = template.strip()
    if not clean_template:
        clean_template = (
            DEFAULT_PRODUCT_CAPTION_TEMPLATE if is_product else DEFAULT_WORK_CAPTION_TEMPLATE
        )
    replacements = {
        "{name}": name.strip(),
        "{price}": format_price_uah(price_kopecks),
        "{description}": description.strip(),
        "{url}": url.strip(),
    }
    rendered = clean_template
    for token, value in replacements.items():
        rendered = rendered.replace(token, value)
    # Collapse excessive empty lines left when description/price is empty.
    lines = [line.rstrip() for line in rendered.splitlines()]
    compact: list[str] = []
    for line in lines:
        if not line and (not compact or not compact[-1]):
            continue
        compact.append(line)
    return "\n".join(compact).strip()
