# 08 - Known Limitations

1. The dashboard does not provide clinical validation or diagnostic capability.
2. ACCEPTED is disabled; only backend QUALIFIED and REJECTED semantics are used.
3. Collagen output is a colour/stain-associated estimate, not absolute collagen mass.
4. Entropy and TTA/ensemble values are uncertainty indicators, not calibrated probabilities of error.
5. Physical areas remain unavailable without valid calibration.
6. Compartment measurements remain unavailable without supported reference masks or a validated compartment model.
7. Molecular data are supplied separately and are not inferred from histology.
8. WSI tile-coordinate maps are diagnostic; per-tile processing completion timing is not fabricated.
9. Tile and WSI metadata may scale with tile count; not all WSI memory usage is bounded.
10. The live browser screenshot evidence is a presentation verification and not clinical or scientific validation.
