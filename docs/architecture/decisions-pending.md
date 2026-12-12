# Pending architecture decisions

Cycle-level emulation is the project goal. The existing core architecture describes a provisional instruction-granularity design; it is not a settled cycle-level contract.

Before implementing the runtime, decide:

- Clock versus native machine-cycle granularity, and whether to execute the RCA CDP1802 interpreter or model CHIP-8 effects directly.
- Instruction boundaries, interrupt acceptance, DMA, display scanout, and timer phases.
- Memory mapping, aliasing, ROM protection and unmapped-address behaviour.
- Profile ownership, instruction-set state, and the accuracy boundary for additional variants.

The current profile uses nominal 60 Hz timer/display rates. The reference timing document describes the original hardware period; neither is a final scheduling contract. Preserve the research and resolve these differences in the timing design.
