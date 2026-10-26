# Emulation core architecture

## Scope

The core separates machine specifications from runtime execution. A Profile defines a target CHIP-8 variant. A Machine is a running instance configured by one Profile, selected at creation and fixed throughout execution. Multiple machines can use the same profile without sharing mutable execution state.

This document describes the emulation core. UI concerns are outside its scope.

## Components

| Component | Responsibility |
|---|---|
| Profile | Defines state specifications, instruction-set configuration, and timing specifications, including the target hardware clock frequency. |
| Machine | Owns State, Processor, and TPU; coordinates instruction execution and timed events through emulated time. |
| State | Holds mutable machine data, including memory, registers, stack, display data, and timer counters. |
| Processor | Fetches, decodes, and executes one instruction attempt using its configured InstructionSet. |
| InstructionSet | Defines supported instructions, their behaviour, and hardware cycle costs; supports inheritance and overrides. |
| TPU (Time Processing Unit) | Manages timer progression according to the configured timing specifications. |
| ExecutionResult | Reports the instruction attempt's hardware cycle count and any wait condition holding instruction execution. |

## Class model

Attributes shown identify architectural responsibilities rather than an exhaustive field list. “Configured by” describes setup and does not require a component to retain a reference to the entire Profile.

```mermaid
classDiagram
direction TB
    namespace Orchestration {
        class Machine {
            +advance(delta)
        }
    }

    namespace Logic {
        class Processor {
            +instruction_set
            +advance(state) ExecutionResult
        }
        class InstructionSet {
            <<abstract>>
            +decode(opcode)
            +execute(state, instruction) ExecutionResult
        }
        class TPU {
            +advance(state, delta)
        }
    }

    namespace Models {
        class Profile {
            +state_specification
            +instruction_set
            +timing_specification
        }
        class State {
            +memory
            +registers
            +delay_timer
            +sound_timer
        }
        class ExecutionResult {
            +cycle_count
            +wait_condition
        }
    }

    Machine --> Profile : configured by
    State --> Profile : configured by
    Processor --> Profile : configured by
    InstructionSet --> Profile : configured by
    TPU --> Profile : configured by

    Machine *-- State : owns
    Machine *-- Processor : owns
    Machine *-- TPU : owns

    Processor --> InstructionSet : uses
    Processor --> State : reads and modifies
    TPU --> State : reads and modifies
    Processor ..> ExecutionResult : returns
```

The design uses **separation of concerns**: Processor handles instruction execution, TPU handles timer progression, State holds mutable machine data, and Machine coordinates their interaction. This keeps changes focused on the responsibility they affect. The trade-off is that their interfaces and event ordering must be explicit.

Machine uses **composition** to assemble State, Processor, and TPU into a running emulator. These components are owned by each Machine, while Profile describes how they are configured. This allows independent machines to use the same target definition without sharing mutable runtime state.

## Instruction sets

The Processor supplies the execution mechanism, while InstructionSet supplies instruction recognition and behaviour. Profile configures the instruction-set implementation used by Processor; Profile objects do not implement instruction handlers.

This is the **Strategy pattern**: Processor delegates instruction-set behaviour to an interchangeable object through a common interface. The implementation is chosen when the Machine is created and remains fixed during execution. Profiles with identical instruction behaviour can use the same instruction-set implementation without another subclass. The trade-off is an additional interface whose responsibilities must remain distinct from Processor's.

Instruction sets use **inheritance** to share instructions and override or extend them where required. Inheritance follows reusable behaviour; it does not have to reproduce historical lineage. This avoids duplicating common instruction logic, but changes to a parent can affect its descendants. The hierarchy should remain shallow and each target's effective behaviour should be explicit and tested.

## Execution and timing

Machine coordinates instruction execution and timer progression through emulated time. Processor and TPU are peers, with distinct execution and timing responsibilities.

Processor advances one CHIP-8 instruction attempt rather than one hardware clock cycle. InstructionSet defines hardware cycle costs, and ExecutionResult reports the cost of an execution. Profile defines the target clock and timing specifications.

TPU reads and modifies timer state according to those specifications. Machine owns chronological coordination between instruction execution and timed events. Detailed scheduling and time-accounting algorithms belong in the timing design.

## Waiting

A pending ExecutionResult.wait_condition holds instruction execution. Machine manages waiting and resumption. TPU continues advancing timers while instruction execution is held.

## Accuracy boundary

This architecture schedules at instruction granularity using hardware cycle costs. Hardware cycle accounting alone does not guarantee accurate ordering of effects within an instruction. Finer timing, exact component contracts, target specifications, and instruction cost tables are covered by subsequent design and reference documents.
