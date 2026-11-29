"""Forward-only repair of three historical generator defects.

Append to a new manifest's patch list before sealing its final source hash.
Do not edit the historical patch modules or their sealed manifests.
"""
from __future__ import annotations

import re

STYLE_ID = 'se513WeightStudio'
STYLE_FIXED = 'se513WeightStudioStyle'
BOUNDARIES = (
    ('se478RingHeightStyles', 'se479RimVisibleSideStyles'),
    ('se507ModelToolRailRecovery', 'se509RailReexpand'),
)


def apply(html: str) -> str:
    """Repair only the known generated markup, without changing runtime JS."""
    old = '<style id="' + STYLE_ID + '">'
    new = '<style id="' + STYLE_FIXED + '">'
    if html.count(old) == 1 and html.count(new) == 0:
        html = html.replace(old, new, 1)
    elif html.count(old) != 0 or html.count(new) != 1:
        raise ValueError('Unexpected Weight Studio style identity')
    if '#se513WeightStudio{display:grid;' not in html:
        raise ValueError('Weight Studio selector missing')

    for first_id, next_id in BOUNDARIES:
        first = '<style id="' + first_id + '">'
        following = '<style id="' + next_id + '">'
        if html.count(first) != 1 or html.count(following) != 1:
            raise ValueError('Unexpected stylesheet boundary: ' + first_id)
        a = html.index(first)
        b = html.index(following, a)
        part = html[a:b]
        if part.endswith(r'\n</style>\n'):
            part = part[:-len(r'\n</style>\n')] + '\n</style>\n'
            part = part.replace(first + r'\n', first + '\n', 1)
        elif not part.endswith('\n</style>\n'):
            raise ValueError('Unexpected generated closing style: ' + first_id)
        if part.startswith(first + r'\n'):
            raise ValueError('Literal newline remains in CSS: ' + first_id)
        html = html[:a] + part + html[b:]
    if re.search(r'</style>\\n<style', html):
        raise ValueError('Literal newline remains between styles')
    return html


def _selftest() -> None:
    source = (
        '<style id="se478RingHeightStyles">\\n.a{}\\n</style>\\n'
        '<style id="se479RimVisibleSideStyles">.b{}</style>\n'
        '<style id="se507ModelToolRailRecovery">\\n.c{}\\n</style>\\n'
        '<style id="se509RailReexpand">.d{}</style>\n'
        '<style id="se513WeightStudio">#se513WeightStudio{display:grid;}</style>'
        '<section id="se513WeightStudio"></section>'
        '<script>const literal="\\n";</script>'
    )
    fixed = apply(source)
    assert fixed.count('id="se513WeightStudio"') == 1
    assert fixed.count('id="se513WeightStudioStyle"') == 1
    assert r'</style>\n<style' not in fixed
    assert '<script>const literal="\\n";</script>' in fixed
    assert apply(fixed) == fixed
    for invalid in (source.replace('se479RimVisibleSideStyles', 'unexpected'),
                    source + '<style id="se513WeightStudio">'):
        try:
            apply(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('Unknown source was not rejected')


if __name__ == '__main__':
    _selftest()
    print('UI07 forward stylesheet repair self-test passed')
