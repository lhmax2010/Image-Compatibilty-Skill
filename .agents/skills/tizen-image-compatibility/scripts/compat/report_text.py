"""Presentation of collected values. Machine report writers keep their original types."""
import html
from textwrap import indent


def readable(value):
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            detail = readable(item)
            if isinstance(item, (dict, list)) and item:
                lines.append(f'{key}:\n' + indent(detail, '  '))
            else:
                lines.append(f'{key}: {detail}')
        return '\n'.join(lines) or 'None recorded'
    if isinstance(value, (list, tuple)):
        return '\n'.join('- ' + readable(item) for item in value) or 'None recorded'
    if value is None:
        return 'Not recorded'
    return str(value)


def markdown_text(value):
    # Quotes are ordinary text in Markdown. Escape HTML metacharacters only.
    from .agent_view import bounded
    return html.escape(readable(bounded(value)), quote=False).replace('`','&#96;')


def html_text(value):
    return html.escape(readable(value))


def runtime_observations(runtime):
    """Describe verified mixed closures separately from incomplete inspections."""
    rows = [('Transitions', ', '.join(f'{key}: {count:,}' for key, count in runtime['transitions'].items())
             or 'None observed')]
    for key, label in [('MIXED_CXX_RUNTIME','Mixed C++ runtimes'), ('MIXED_UNWINDER','Mixed unwinders')]:
        counts = runtime['mixed'][key]
        rows.append((label, f"baseline {counts['baseline']:,}, candidate {counts['candidate']:,} "
                            f"({counts['already_on_baseline']:,} already on baseline)"))
    scopes = {'RPM_AVAILABLE_SET':'RPM available set', 'IMAGE_AVAILABLE_SET':'image available set',
              'STATIC_LOADER_ENVIRONMENT':'static loader environment'}
    scope = runtime['scope']
    label = 'Closure coverage'
    if scope in scopes:
        label += f' ({scopes[scope]})'
    parts = []
    for side in ('baseline', 'candidate'):
        counts = runtime['closure'][side]
        side_label = side
        if scope == 'MIXED_SCOPES':
            side_label += ' (' + scopes[counts['scope']] + ')'
        parts.append(f"{side_label} {counts['verified']:,} verified / {counts['incomplete']:,} incomplete "
                     f"of {counts['objects']:,}")
    rows.append((label, '; '.join(parts)))
    return rows
