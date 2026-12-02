"""Resource budgets are independent of interface compatibility."""


def configured_budgets(config):
    budgets = config['resource']['budgets'].copy()
    if config['performance']['enabled']:
        budgets.setdefault('object_growth_percent', config['performance']['tolerance_percent'])
    return {key:value for key,value in budgets.items() if value is not None}


def growth(before, after):
    if before is None or after is None:
        return None, None
    delta = after - before
    return delta, 100 * delta / before if before else None


def violation(before, after, minimum, limit):
    delta, percent = growth(before, after)
    return delta is not None and delta > 0 and delta >= minimum and (percent is None or percent > limit)


def resource_gate(a, b, config, repository=None):
    budgets = configured_budgets(config) if 'performance' in config['analysis']['modes'] else {}
    violations = 0
    if 'object_growth_percent' in budgets:
        sides = [{obj['path']:obj.get('size') for obj in manifest['elf_objects']} for manifest in (a,b)]
        pairs = ((p['baseline_object'],p['candidate_object']) for p in repository['elf_pairs']
                 if p['safe_pair']) if repository else ((path,path) for path in sides[0].keys() & sides[1].keys())
        violations = sum(violation(sides[0].get(left),sides[1].get(right),config['resource']['min_delta_bytes'],
                                   budgets['object_growth_percent']) for left,right in pairs)
    return {'gate':'FAIL' if violations else 'PASS' if budgets else 'NOT_CONFIGURED',
            'budgets':budgets,'violation_counts':{'object_growth_percent':violations} if 'object_growth_percent' in budgets else {}}
