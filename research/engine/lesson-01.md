# C++ lesson 1: the real entry point

Read [official main.cpp](https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/src/main.cpp) lines 35–49 in your submodule. It initializes attack and position data, builds the command-line object and UCI engine, initializes tuning options, and enters the command loop.

- `namespace`: a named scope for declarations.
- `::`: scope resolution, e.g. Attacks::init.
- `auto`: compiler deduces a type from the initializer.
- `std::make_unique<T>`: creates an object owned by a unique_ptr; destruction is automatic.
- `std::move`: casts to an rvalue so a receiving constructor can move resources; it does not itself move data.
- `->`: accesses a member through a pointer-like object.
- `return 0`: successful process exit.

Exercise: locate UCIEngine::loop in src/uci.cpp. Trace a position command, go command and bestmove callback. Identify where parsing ends and chess computation begins. Keep notes without editing upstream code.

Question for E001: what is the smallest independently testable change to candidate selection that preserves analytical search results? Answer only after recording E000.
