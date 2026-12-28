"""Display labels only; original CSV column names and producer evidence stay intact."""
def labels(config):
    comparison=config.get('comparison',{})
    return {side:comparison.get(side+'_toolchain') if isinstance(comparison.get(side+'_toolchain'),str) and comparison[side+'_toolchain'].strip() and comparison[side+'_toolchain'].lower()!='unknown' else side for side in ('baseline','candidate')}
