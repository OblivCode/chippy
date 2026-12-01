# COSMAC VIP display-period timing

Status: Reference research for the original VIP interpreter and monitor. No runtime implementation is specified here. Cycle totals below are derived counts requiring comparison against an instrumented VIP emulator before being treated as acceptance values.

## Clock and video period

This target uses the manual's 1,760,900 Hz clock. A CDP1802 machine cycle contains eight clock cycles; a video line contains 14 machine cycles; a field contains 262 lines. One field therefore spans 3,668 machine cycles, or 29,344 clocks (approximately 16.664206 ms). A hardware clock cycle, a CDP1802 machine cycle, and a CHIP-8 instruction are distinct units.

The datasheet also illustrates other oscillator frequencies. They must not be mixed with this target's configured clock. See the [RCA manual](https://storage.googleapis.com/wzukusers/user-34724694/documents/130d458901764787969269f48aeeee2a/VIP_Manual.pdf), printed p. 21 and Appendix G, pp. 85–89.

## Event sequence

| Phase | What happens |
|---|---|
| Interrupt request | Video hardware requests service two scanlines before its display window. Acceptance waits for an eligible native CPU instruction boundary. |
| Interrupt setup | The monitor handler at 0x8146 saves context, increments the random seed, and sets the display-memory pointer. |
| Display transfer | DMA reads eight bytes on each of 128 display scanlines. Monitor instructions between transfers repeat each logical row four times, producing 64×32 graphics. |
| Timer and sound updates | After the display loop, the handler checks delay, then sound; it decrements nonzero counters and controls the sound output. |
| Return | Context is restored and interrupted interpreter execution resumes. |

This sequence comes from the monitor listing and its [instruction-by-instruction analysis](https://laurencescotford.net/2020/07/19/chip-8-on-the-cosmac-vip-interrupts/). It does not imply that a timer tick happens at interrupt request time. Equal event periods do not mean equal phases.

## Derived cycle ledger

Independent count from the monitor instructions at 0x8143–0x816D:

- Setup before 0x8153: 25 machine cycles, including a three-cycle NOP.
- Display loop: 12 two-cycle instructions per logical row, repeated 32 times: 768 machine cycles.
- Tail with both timers zero: 14 machine cycles.
- A nonzero delay timer adds eight; a nonzero sound timer adds four.
- DMA adds 128 × 8 = 1,024 machine cycles.
- Interrupt response adds one separate machine cycle; it is not a handler instruction.

| Delay timer | Sound timer | Handler only | DMA + handler + response | Remaining per field |
|---|---|---:|---:|---:|
| Zero | Zero | 807 | 1,832 | 1,836 |
| Zero | Nonzero | 811 | 1,836 | 1,832 |
| Nonzero | Zero | 815 | 1,840 | 1,828 |
| Nonzero | Nonzero | 819 | 1,844 | 1,824 |

All table counts are **machine cycles**, not clock cycles. The derived service duration is approximately 8.323–8.378 ms. Remaining time is an execution budget, not a guaranteed count of CHIP-8 instructions; native-instruction acceptance latency and CHIP-8 waits also matter. DMA must not be charged twice.

The analysis above agrees with the published handler-only cycle totals. Its summary swaps timer register labels and contains inconsistent time conversions; use delay R8.1 and sound R8.0 from the listing, and recalculate durations using this target's clock. Exact interrupt-request/acceptance offsets remain to verify.

## Drawing and timer phase

DXYN prepares sprite data, enters native IDL, and resumes its display-memory writes after the interrupt handler returns. A request at the field boundary alone does not release drawing immediately. The updated pixels are available for a subsequent scanout. See the [drawing-routine analysis](https://laurencescotford.net/2020/07/19/chip-8-on-the-cosmac-vip-drawing-sprites/).

The monitor's delay and sound updates have sequential instruction phases and conditional costs. The manual identifies their registers and ties their progression to enabled video interrupts (printed pp. 19–20, 33).

## Follow-up verification

- Confirm the cycle ledger and event offsets against an instrumented original monitor/interpreter run.
- Establish display-enable startup phase and the first interrupt after 004B.
- Trace interrupt acceptance during an in-progress CHIP-8 instruction.
- Trace DXYN preparation, IDL, handler return, writes, and the next scanout separately.
- Determine sound transition timing and additional waits, including FX0A, before assigning their execution contracts.

This reference refines the earlier generic timer-first assumption. Chippy's scheduling representation and instruction-level approximation policy require a separate design decision.
