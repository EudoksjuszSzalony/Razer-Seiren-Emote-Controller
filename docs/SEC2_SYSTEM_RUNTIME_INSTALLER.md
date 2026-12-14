# System-runtime installation candidate

The stable Studio builder now requires `-SystemVCRuntime` for installer generation and an explicitly checksum-pinned source notice archive. This is a conservative candidate, not release approval. The x64 runtime requirement is 14.52.37025 or later (tested baseline, not a proven minimal compatible version). Setup stops if the prerequisite is missing; obtain it separately from Microsoft. Known obsolete app-local VC DLL paths are removed during installation in this mode.

An isolated audit installer was compiled and installed successfully. It contained 341 source notices, zero app-local VC runtime DLLs, passed all four installed offscreen smoke scales and updater `--help`. Signed upgrade, absent-prerequisite testing on a clean VM, source correspondence and release approval remain pending. A candidate archive must be regenerated for the final source revision.
