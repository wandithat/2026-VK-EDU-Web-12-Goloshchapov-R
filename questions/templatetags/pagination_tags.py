from django import template

register = template.Library()

@register.simple_tag
def compact_page_numbers(page, radius=2):
    total = page.paginator.num_pages
    current = page.number
    visible = {1, total}
    visible.update(range(max(1, current-radius), min(total, current+radius)+1))
    result = []
    previous = None
    for number in sorted(visible):
        if previous is not None and number - previous > 1:
            result.append('ellipsis')
        result.append(number)
        previous = number
    return result
