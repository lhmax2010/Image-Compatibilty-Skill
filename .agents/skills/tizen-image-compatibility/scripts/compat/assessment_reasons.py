"""Presentation evidence requests. Unknown codes never get a guessed diagnosis."""

# scope, concrete input/tool/evidence request. This is not an acceptance policy.
REASONS = {
    'BEHAVIOR_NOT_VERIFIED': ('RUNTIME_ONLY', 'Authorized target behavior tests are not recorded.'),
    'RUNTIME_EVIDENCE_MISSING': ('RUNTIME_ONLY', 'Authorized target execution evidence is not recorded.'),
    'DWARF_ABI_UNAVAILABLE': ('STATIC', 'Provide matching debuginfo to compare DWARF type/layout.'),
    'DWARF_EVIDENCE_MISSING': ('STATIC', 'Provide matching debuginfo to compare DWARF type/layout.'),
    'FILESYSTEM_EVIDENCE_MISSING': ('STATIC', 'Provide complete file inventories and mode, ownership, link and content evidence for both images.'),
    'GNU_UNIQUE_DROPPED': ('STATIC', 'Provide an owner review of GNU UNIQUE identity and interposition requirements.'),
    'CONTRACT_UNVERIFIED': ('STATIC', 'Provide the declared contract and owner-reviewed consumer expectations for the named check.'),
    'COMMANDS_EVIDENCE_MISSING': ('STATIC', 'Provide command inventories and documented argument/exit contracts for both images.'),
    'PACKAGES_EVIDENCE_MISSING': ('STATIC', 'Provide the installed package database or a verified same-build repository, with scope identified.'),
    'SERVICES_EVIDENCE_MISSING': ('STATIC', 'Provide unit files, service configuration and declared startup contracts for both images.'),
    'HARDWARE_EVIDENCE_MISSING': ('STATIC', 'Provide the relevant hardware interface/configuration inventory and platform requirements.'),
    'SECURITY_EVIDENCE_MISSING': ('STATIC', 'Provide the recorded permissions, security policy and preserved security metadata.'),
    'ELF_METADATA_UNVERIFIED': ('STATIC', 'Provide complete ELF headers, attributes and collector diagnostics.'),
    'NETWORK_EVIDENCE_MISSING': ('STATIC', 'Provide network configuration and protocol/interface contracts for both images.'),
    'COMPILER_RUNTIME_EVIDENCE_MISSING': ('STATIC', 'Provide C++/unwinder dependencies, symbol inventories and provider closure evidence.'),
    'EMBEDDED_CXX_RUNTIME_CHANGED': ('STATIC', 'Provide link provenance and symbol-definition evidence for the embedded C++ runtime candidates.'),
    'EMBEDDED_UNWINDER_CHANGED': ('STATIC', 'Provide link provenance and unwind-provider symbol-definition evidence.'),
    'DEFAULT_VERSION_CHANGED': ('STATIC', 'Provide versioned exports and affected consumers default-version requirements.'),
    'HEADERS_EVIDENCE_MISSING': ('STATIC', 'Provide matching public headers, include paths and declaration evidence.'),
    'HEADERS_INVENTORY_UNAVAILABLE': ('STATIC', 'Provide the requested matching header inventory.'),
    'PUBLIC_HEADER_NOT_OBSERVED': ('STATIC', 'Provide the requested public header and its include closure.'),
    'ANALYSIS_DETAIL_BUDGET_EXCEEDED': ('STATIC', 'Review the named detail-limit diagnostics and provide bounded supporting analysis evidence.'),
    'ANALYSIS_STAGE_TIMEOUT': ('STATIC', 'Review the timed-out check and provide its completed analysis evidence.'),
    'LOADER_ENV_MISSING': ('STATIC', 'Provide the target interpreter, library search paths and loader cache/configuration.'),
    'LOADER_EVIDENCE_MISSING': ('STATIC', 'Provide target loader configuration and per-consumer resolution evidence.'),
    'RELOCATION_SYMBOL_OR_ADDEND_UNPARSED': ('STATIC', 'Provide matching relocation-tool output with resolved symbol/addend records.'),
    'ABI_CONTRACT_NOT_VERIFIED': ('STATIC', 'Provide the exported ABI contract and representative consumer/type requirements.'),
    'API_INVENTORY_UNAVAILABLE': ('STATIC', 'Provide the requested API declarations or matching header inventory.'),
    'IPC_INVENTORY_UNAVAILABLE': ('STATIC', 'Provide the requested D-Bus/IPC interface declarations and configuration.'),
    'KERNEL_INVENTORY_UNAVAILABLE': ('STATIC', 'Kernel configuration was not recorded; provide /boot/config or the matching kernel configuration input.'),
    'KERNEL_CONFIGURATION_UNAVAILABLE': ('STATIC', 'Kernel configuration was not recorded; provide the matching kernel configuration input.'),
    'RELRO_REDUCED': ('STATIC', 'Provide segment/page geometry and an owner review of required RELRO protection.'),
    'RELRO_REMOVED': ('STATIC', 'Provide segment geometry and the required RELRO protection contract.'),
    'DT_NEEDED_CHANGED': ('STATIC', 'Provide loader search configuration and the affected consumers dependency closures.'),
    'DYNAMIC_FLAGS_RISK': ('STATIC', 'Provide loader support/configuration evidence for the changed dynamic flags.'),
    'CONSUMER_INVENTORY_INCOMPLETE': ('STATIC', 'Provide a complete consumer ELF/import inventory and its collector diagnostics.'),
    'EXPORT_INVENTORY_INCOMPLETE': ('STATIC', 'Provide complete export inventories on both sides and the failed collector diagnostics.'),
    'UNVERSIONED_SYMBOL_NOT_IN_CLOSURE': ('STATIC', 'Provide the consumers loader search paths and complete provider export inventories.'),
    'TLS_MODEL_CHANGED': ('STATIC', 'Provide TLS relocation records and the target loader TLS support evidence.'),
    'COLLECTION_INCOMPLETE': ('STATIC', 'Provide the missing original inputs and successful collector output for the named check.'),
}

RUNTIME_ONLY_CODES = frozenset(code for code,(scope,_) in REASONS.items() if scope == 'RUNTIME_ONLY')

def needed(code,checks=()):
    if code in REASONS:
        return REASONS[code][1]
    return 'See check '+', '.join(sorted(set(checks)) or ['not recorded'])+'.'
