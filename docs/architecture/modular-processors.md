# Modular processor direction

Status: agreed direction; detailed execution contracts pending. Supersedes the assumption that all processors execute CHIP-8 instructions directly in the earlier core architecture.

## Responsibilities

- `processors/`: reusable physical or virtual execution engines, each owning its native registers and execution state. First target: RCA CDP1802. No machine-specific address decoding, firmware, host pacing or UI in a processor.
- `profiles/`: target configurations selecting a processor, hardware configuration, clock, memory map and firmware/interpreter selection. Profiles describe configurations rather than hold mutable execution state.
- `Machine`: constructs and connects processor, memory and peripherals, coordinates emulated time, and offers a host-facing interface. Hardware-specific wiring may warrant separate modules when implemented.
- Memory/bus: machine-owned address decoding and storage; processor uses an appropriate interface. Do not impose a byte-addressed or CDP1802-specific bus on all future processors.
- Peripherals: machine-specific devices such as video, keypad and sound; interrupts and DMA are coordinated according to hardware rules.

```mermaid
flowchart TD
    Profile --> Machine
    Machine --> CPU[Processor instance]
    Machine --> Bus[Memory and I/O bus]
    Machine --> Devices[Peripherals]
    CPU --> Bus
    Devices --> Bus
    Devices -->|IRQ / DMA where supported| CPU
```

## First vertical slice

Implement CDP1802 independently with a test bus, then compose the COSMAC VIP with its original interpreter and monitor firmware. Native machine code is executed by the processor, not intercepted as CHIP-8 opcodes. CHIP-8 register and instruction inspection should derive from interpreter/native state rather than duplicate mutable state. Timers in the original VIP are maintained by firmware; avoid double ticking them in a separate virtual timer subsystem.

Future targets may share the CDP1802 or use another physical processor or a direct CHIP-8 virtual processor. Do not build those abstractions speculatively.

## Open contracts

Confirm native machine-cycle versus clock-edge granularity, bus transaction phases, interrupt/DMA arbitration, reset and boot mapping, firmware provenance, host pacing, and debugging boundaries. Start with deterministic cycle stepping as a candidate; optimize only after correctness is established. Existing CHIP-8-specific models and profile remain provisional until migrated. See [Cadmium review](../reference/cadmium-architecture.md).
