from chip.State import State
import random, time


def cycle(state: State):
    # Fetch opcode
    state.opcode = (state.memory[state.program_counter] << 8) | state.memory[state.program_counter + 1]
    
    # Increment program counter
    state.program_counter += 2

    # Execute opcode
    _executeOpcode(state)

    # Update timers
    elapsed = time.perf_counter() - state.last_timer_tick
    if elapsed >= 1.0 / 60.0: # Only update timers at 60Hz
        if state.delay_timer > 0:
            state.delay_timer -= 1
        if state.sound_timer > 0:
            state.sound_timer -= 1

        # Update timer tick time
        state.last_timer_tick = time.perf_counter()

def _executeOpcode(state: State):
    w = (state.opcode & 0xF000) >> 12
    match w:
        case 0x0: _op0(state)
        case 0x1: _op1(state)
        case 0x2: _op2(state)
        case 0x3: _op3(state)
        case 0x4: _op4(state)
        case 0x5: _op5(state)
        case 0x6: _op6(state)
        case 0x7: _op7(state)
        case 0x8: _op8(state)
        case 0x9: _op9(state)
        case 0xA: _opA(state)
        case 0xB: _opB(state)
        case 0xC: _opC(state)
        case 0xD: _opD(state)
        case 0xE: _opE(state)
        case 0xF: _opF(state)
        case _:
            raise ValueError(f"Unknown opcode: {hex(state.opcode)}")

# Chip-8 opcode handlers
# 0x0
def _subop00E0(state: State):
    """ 
    00E0: CLS - Clears the display.
    """
    state.clearDisplayMemory()

def _subop00EE(state: State):
    """
    00EE: RET - Return from subroutine.
    """
    state.program_counter = state.popStack()

def _op0(state: State):
    kk = state.opcode & 0x00FF
    match kk:
        case 0xE0:
            _subop00E0(state)
        case 0xEE:
            _subop00EE(state)
        case _:
            raise ValueError(f"Unknown 0x0 opcode: {hex(state.opcode)}")

# 0x1
def _subop1nnn(state: State):
    """
    1nnn: JP addr - Jump to the address nnn.
    """
    nnn = state.opcode & 0x0FFF
    state.program_counter = nnn

def _op1(state: State):
    _subop1nnn(state)

# 0x2
def _subop2nnn(state: State):
    """
    2nnn: CALL addr - Call a subroutine at address nnn.
    """
    nnn = state.opcode & 0x0FFF
    state.pushStack(state.program_counter)
    state.program_counter = nnn

def _op2(state: State):
    _subop2nnn(state)

# 0x3
def _subop3xkk(state: State):
    """
    3xkk: SE Vx, byte - Skip next instruction if Vx == kk.
    """
    kk = state.opcode & 0x00FF
    x = (state.opcode & 0x0F00) >> 8
    if state.registers[x] == kk:
        state.program_counter += 2

def _op3(state: State):
    _subop3xkk(state)

# 0x4
def _subop4xkk(state: State):
    """
    4xkk: SNE Vx, byte - Skip next instruction if Vx != kk.
    """
    kk = state.opcode & 0x00FF
    x = (state.opcode & 0x0F00) >> 8
    if state.registers[x] != kk:
        state.program_counter += 2

def _op4(state: State):
    _subop4xkk(state)

# 0x5
def _subop5xy0(state: State):
    """
    5xy0: SE Vx, Vy - Skip next instruction if Vx == Vy.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    if state.registers[x] == state.registers[y]:
        state.program_counter += 2

def _op5(state: State):
    z = state.opcode & 0x000F
    if z != 0x0:
        raise ValueError(f"Unknown 0x5 opcode: {hex(state.opcode)}")
    _subop5xy0(state)

# 0x6
def _subop6xkk(state: State):
    """
    6xkk: LD Vx, byte - Set Vx = kk.
    """
    kk = state.opcode & 0x00FF
    x = (state.opcode & 0x0F00) >> 8
    state.registers[x] = kk

def _op6(state: State):
    _subop6xkk(state)

# 0x7
def _subop7xkk(state: State):
    """
    7xkk: ADD Vx, byte - Set Vx = Vx + kk.
    """
    kk = state.opcode & 0x00FF
    x = (state.opcode & 0x0F00) >> 8
    state.registers[x] = (state.registers[x] + kk) & 0xFF

def _op7(state: State):
    _subop7xkk(state)

# 0x8
def _subop8xy0(state: State):
    """
    8xy0: LD Vx, Vy - Set Vx = Vy.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    state.registers[x] = state.registers[y]

def _subop8xy1(state: State):
    """
    8xy1: OR Vx, Vy - Set Vx = Vx OR Vy.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    state.registers[x] |= state.registers[y]

def _subop8xy2(state: State):
    """
    8xy2: AND Vx, Vy - Set Vx = Vx AND Vy.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    state.registers[x] &= state.registers[y]

def _subop8xy3(state: State):
    """
    8xy3: XOR Vx, Vy - Set Vx = Vx XOR Vy.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    state.registers[x] ^= state.registers[y]

def _subop8xy4(state: State):
    """
    8xy4: ADD Vx, Vy - Set Vx = Vx + Vy, set VF = carry.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    total = state.registers[x] + state.registers[y]
    state.registers[0xF] = 1 if total > 0xFF else 0
    state.registers[x] = total & 0xFF

def _subop8xy5(state: State):
    """
    8xy5: SUB Vx, Vy - Set Vx = Vx - Vy, set VF = NOT borrow.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    state.registers[0xF] = 1 if state.registers[x] >= state.registers[y] else 0
    state.registers[x] = (state.registers[x] - state.registers[y]) & 0xFF

def _subop8xy6(state: State):
    """
    8xy6: SHR Vx - Set Vx = Vx >> 1, set VF = least-significant bit.
    """
    x = (state.opcode & 0x0F00) >> 8
    lsb = state.registers[x] & 0x1
    state.registers[0xF] = lsb
    state.registers[x] >>= 1

def _subop8xy7(state: State):
    """
    8xy7: SUBN Vx, Vy - Set Vx = Vy - Vx, set VF = NOT borrow.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    state.registers[0xF] = 1 if state.registers[y] >= state.registers[x] else 0
    state.registers[x] = (state.registers[y] - state.registers[x]) & 0xFF

def _subop8xyE(state: State):
    """
    8xyE: SHL Vx - Set Vx = Vx << 1, set VF = most-significant bit.
    """
    x = (state.opcode & 0x0F00) >> 8
    msb = (state.registers[x] & 0x80) >> 7
    state.registers[0xF] = msb
    state.registers[x] = (state.registers[x] << 1) & 0xFF

def _op8(state: State):
    z = state.opcode & 0x000F
    match z:
        case 0x0:
            _subop8xy0(state)
        case 0x1:
            _subop8xy1(state)
        case 0x2:
            _subop8xy2(state)
        case 0x3:
            _subop8xy3(state)
        case 0x4:
            _subop8xy4(state)
        case 0x5:
            _subop8xy5(state)
        case 0x6:
            _subop8xy6(state)
        case 0x7:
            _subop8xy7(state)
        case 0xE:
            _subop8xyE(state)
        case _:
            raise ValueError(f"Unknown 0x8 opcode: {hex(state.opcode)}")

# 0x9
def _subop9xy0(state: State):
    """
    9xy0: SNE Vx, Vy - Skip next instruction if Vx != Vy.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    if state.registers[x] != state.registers[y]:
        state.program_counter += 2

def _op9(state: State):
    _subop9xy0(state)

# 0xA
def _subopAnnn(state: State):
    """
    Annn: LD I, addr - Set I = nnn.
    """
    nnn = state.opcode & 0x0FFF
    state.index_register = nnn

def _opA(state: State):
    _subopAnnn(state)

# 0xB
def _subopBnnn(state: State):
    """
    Bnnn: JP V0, addr - Jump to location nnn + V0.
    """
    nnn = state.opcode & 0x0FFF
    state.program_counter = nnn + state.registers[0]

def _opB(state: State):
    _subopBnnn(state)

# 0xC
def _subopCxkk(state: State):
    """
    Cxkk: RND Vx, byte - Set Vx = random byte AND kk.
    """
    kk = state.opcode & 0x00FF
    x = (state.opcode & 0x0F00) >> 8
    state.registers[x] = random.randint(0, 255) & kk

def _opC(state: State):
    _subopCxkk(state)

# 0xD
def _subopDxyn(state: State):
    """
    Dxyn: DRW Vx, Vy, nibble - Display n-byte sprite starting at memory
    location I at (Vx, Vy), set VF = collision.
    """
    x = (state.opcode & 0x0F00) >> 8
    y = (state.opcode & 0x00F0) >> 4
    n = state.opcode & 0x000F

    rows = 32
    cols = 64
    pos_x = state.registers[x] % cols
    pos_y = state.registers[y] % rows

    state.registers[0xF] = 0

    for row_num in range(0, n):
        sprite_byte = state.memory[state.index_register + row_num]
        y_idx = pos_y + row_num
        if y_idx >= rows:
            continue

        for col_num in range(0, 8):
            x_idx = pos_x + col_num
            if x_idx >= cols:
                continue

            sprite_pixel = sprite_byte & (0x80 >> col_num)
            if sprite_pixel != 0:
                screen_idx = y_idx * cols + x_idx
                if state.display_memory[screen_idx] == 1:
                    state.registers[0xF] = 1
                state.display_memory[screen_idx] ^= 0x1

def _opD(state: State):
    _subopDxyn(state)

# 0xE
def _subopEx9E(state: State):
    """
    Ex9E: SKP Vx - Skip next instruction if key with the value of Vx is pressed.
    """
    x = (state.opcode & 0x0F00) >> 8
    if state.keypad[state.registers[x]]:
        state.program_counter += 2

def _subopExA1(state: State):
    """
    ExA1: SKNP Vx - Skip next instruction if key with the value of Vx is not pressed.
    """
    x = (state.opcode & 0x0F00) >> 8
    if not state.keypad[state.registers[x]]:
        state.program_counter += 2

def _opE(state: State):
    kk = state.opcode & 0x00FF
    match kk:
        case 0x9E:
            _subopEx9E(state)
        case 0xA1:
            _subopExA1(state)
        case _:
            raise ValueError(f"Unknown 0xE opcode: {hex(state.opcode)}")

# 0xF
def _subopFx07(state: State):
    """
    Fx07: LD Vx, DT - Set Vx = delay timer value.
    """
    x = (state.opcode & 0x0F00) >> 8
    state.registers[x] = state.delay_timer

def _subopFx0A(state: State):
    """
    Fx0A: LD Vx, K - Wait for a key press, store the value of the key in Vx.
    """
    x = (state.opcode & 0x0F00) >> 8
    for idx in range(0, len(state.keypad)):
        if state.keypad[idx]:
            state.registers[x] = idx
            return
    # No key pressed, re-run this instruction
    state.program_counter -= 2

def _subopFx15(state: State):
    """
    Fx15: LD DT, Vx - Set delay timer = Vx.
    """
    x = (state.opcode & 0x0F00) >> 8
    state.delay_timer = state.registers[x]

def _subopFx18(state: State):
    """
    Fx18: LD ST, Vx - Set sound timer = Vx.
    """
    x = (state.opcode & 0x0F00) >> 8
    state.sound_timer = state.registers[x]

def _subopFx1E(state: State):
    """
    Fx1E: ADD I, Vx - Set I = I + Vx.
    """
    x = (state.opcode & 0x0F00) >> 8
    state.index_register += state.registers[x]

def _subopFx29(state: State):
    """
    Fx29: LD F, Vx - Set I = location of sprite for digit Vx.
    """
    x = (state.opcode & 0x0F00) >> 8
    state.index_register = state.fontset_start_addr + (5 * state.registers[x])

def _subopFx33(state: State):
    """
    Fx33: LD B, Vx - Store BCD representation of Vx in memory locations I, I+1, I+2.
    """
    x = (state.opcode & 0x0F00) >> 8
    value = state.registers[x]
    state.memory[state.index_register + 2] = value % 10
    value //= 10
    state.memory[state.index_register + 1] = value % 10
    value //= 10
    state.memory[state.index_register] = value % 10

def _subopFx55(state: State):
    """
    Fx55: LD [I], Vx - Store registers V0 through Vx in memory starting at I.
    """
    x = (state.opcode & 0x0F00) >> 8
    for idx in range(0, x + 1):
        state.memory[state.index_register + idx] = state.registers[idx]

def _subopFx65(state: State):
    """
    Fx65: LD Vx, [I] - Read registers V0 through Vx from memory starting at I.
    """
    x = (state.opcode & 0x0F00) >> 8
    for idx in range(0, x + 1):
        state.registers[idx] = state.memory[state.index_register + idx]

def _opF(state: State):
    kk = state.opcode & 0x00FF
    match kk:
        case 0x07:
            _subopFx07(state)
        case 0x0A:
            _subopFx0A(state)
        case 0x15:
            _subopFx15(state)
        case 0x18:
            _subopFx18(state)
        case 0x1E:
            _subopFx1E(state)
        case 0x29:
            _subopFx29(state)
        case 0x33:
            _subopFx33(state)
        case 0x55:
            _subopFx55(state)
        case 0x65:
            _subopFx65(state)
        case _:
            raise ValueError(f"Unknown 0xF opcode: {hex(state.opcode)}")
