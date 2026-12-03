"""E3 producers (REVISION_PROTOCOL.md Section 8.1): unmodified third-party library calls.

One module per library. Each module exposes produce(fault_class, arm, source, out_image, out_mask,
partner_mask=None), which writes the candidate image and mask files and returns a path-free record
of the operation (library calls, explicit target grid or crop, versions, candidate hashes).
The fault and its correct-usage control use the same code path and differ only in the misuse.
"""
