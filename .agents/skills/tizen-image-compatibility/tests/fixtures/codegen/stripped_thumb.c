/* Synthetic mode-selection fixture. Compile and inspect; never execute it. */
__attribute__((noinline, visibility("default")))
int fixture_add(int value) { return value + 7; }
__attribute__((noinline, visibility("default")))
int fixture_call(int value) { return fixture_add(value) + 3; }
