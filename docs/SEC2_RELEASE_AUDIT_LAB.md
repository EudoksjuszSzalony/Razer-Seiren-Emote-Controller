# SEC 2.0.0 additional release lab evidence

- Runtime predicate probe with real system installation exits 0; a substituted nonexistent registry key exits 1 before installation. Silent prerequisite failure logs and does not display a blocking dialog. This is a simulation, not a clean VM without VC runtime.
- Isolated signed update lab 2.0.0 -> 2.0.1: ephemeral Ed25519 key (never persisted), frozen system-runtime helper with lab-only notification/restart changes, actual installer invocation and manifest/hash checks unchanged. Tampered installer rejected with exit 1 and baseline version unchanged; valid installer returned 0 and installed version 2.0.1. No production key or public release used.
- Frozen opengl32sw.dll contains Mesa 11.2.2 and LLVM 3.6.2 version strings. Mesa archive SHA-256 40e148812388ec7c6d7b6657d5a16e2e8dabba8b97ddfceea5197947647bdfb4 matches upstream release notes. LLVM archive from upstream, SHA-256 f60dc158bfda6822de167e87275848969f0558b3134892ff54fced87e4667b94. Exact Qt historical patches not confirmed. Qt Wiki build instructions now target newer Mesa/LLVM releases; do not claim reproduction of 2016 binaries.
- References: https://docs.mesa3d.org/relnotes/11.2.2.html ; https://wiki.qt.io/MesaLlvmpipe ; https://releases.llvm.org/3.6.2/ .

This is engineering evidence, not legal certification or authorization to publish. The production signed update, true clean-machine test, full corresponding-source and notice review remain release gates.
