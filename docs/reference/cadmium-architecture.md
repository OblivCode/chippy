# Cadmium architecture review

Reference snapshot: [gulrak/cadmium at 77fe529](https://github.com/gulrak/cadmium/tree/77fe529471d704bda7f9947b7619aba44719ff02). This is a static source review, not a timing validation.

- [GenericCpu](https://github.com/gulrak/cadmium/blob/77fe529471d704bda7f9947b7619aba44719ff02/src/emulation/hardware/genericcpu.hpp): common debugging/control interface, including instruction stepping and cycle counters.
- [CDP1802](https://github.com/gulrak/cadmium/blob/77fe529471d704bda7f9947b7619aba44719ff02/src/emulation/hardware/cdp1802.hpp): CPU owns registers, receives a bus interface, and exposes interrupt and DMA operations. Its execution method advances native instructions, not individual clock edges.
- [COSMAC VIP](https://github.com/gulrak/cadmium/blob/77fe529471d704bda7f9947b7619aba44719ff02/src/emulation/cosmacvip.cpp) and [ETI-660](https://github.com/gulrak/cadmium/blob/77fe529471d704bda7f9947b7619aba44719ff02/src/emulation/eti660.cpp): reuse the CPU while supplying machine-specific memory mapping, port callbacks and video devices. VIP recognizes interpreter dispatch boundaries for CHIP-8-level debugging; native execution continues between them.
- [CDP186x](https://github.com/gulrak/cadmium/blob/77fe529471d704bda7f9947b7619aba44719ff02/src/emulation/hardware/cdp186x.cpp): derives raster position from CPU cycles, requests interrupts, and performs DMA reads in groups. VIP steps video before native instruction execution. This is useful precedent, not proof of exact bus-edge ordering.
- [Strict SUPER-CHIP](https://github.com/gulrak/cadmium/blob/77fe529471d704bda7f9947b7619aba44719ff02/src/emulation/schipstrict.cpp): separately models interpreter costs and timed effects in Saturn cycles, demonstrating that high-level and native execution can coexist.

## Implications for Chippy

Adopt the separation of reusable processor, machine-specific address decoding and peripheral wiring, and frontend-facing machine operations. Do not copy the scheduler or assume all processors have byte-addressed memory or CDP1802-style DMA. Keep native and CHIP-8 instruction boundaries distinct. Use Cadmium traces as a comparison source, with primary hardware documentation as the authority. No upstream code is copied.
