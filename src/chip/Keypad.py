import pygame
from chip.State import State

# Map modern QWERTY keyboard to the standard 16-key hexadecimal Chip-8 keypad:
#
# Chip-8 Keypad:          Modern Keyboard:
# 1  2  3  C              1  2  3  4
# 4  5  6  D       --->   Q  W  E  R
# 7  8  9  E              A  S  D  F
# A  0  B  F              Z  X  C  V

KEY_MAP: dict[int, int] = {
    pygame.K_1: 0x1,
    pygame.K_2: 0x2,
    pygame.K_3: 0x3,
    pygame.K_4: 0xC,
    pygame.K_q: 0x4,
    pygame.K_w: 0x5,
    pygame.K_e: 0x6,
    pygame.K_r: 0xD,
    pygame.K_a: 0x7,
    pygame.K_s: 0x8,
    pygame.K_d: 0x9,
    pygame.K_f: 0xE,
    pygame.K_z: 0xA,
    pygame.K_x: 0x0,
    pygame.K_c: 0xB,
    pygame.K_v: 0xF,
}


def handle_key_event(event: pygame.event.Event, state: State) -> None:
    """Updates state.keypad in-place based on KEYDOWN / KEYUP events."""
    if event.type == pygame.KEYDOWN:
        if event.key in KEY_MAP:
            state.keypad[KEY_MAP[event.key]] = 1
    elif event.type == pygame.KEYUP:
        if event.key in KEY_MAP:
            state.keypad[KEY_MAP[event.key]] = 0
