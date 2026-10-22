from pathlib import Path
from chip import State, cycle, handle_key_event
from screen import Screen
import pygame, sys, time


def main():
    # 1. Determine ROM path (CLI argument or fallback)
    if len(sys.argv) > 1:
        rom_path = Path(sys.argv[1])
    else:
        raise ValueError("No ROM specified. Use: uv run python src/main.py <path_to_rom.ch8>")

    if not rom_path.is_file():
        raise ValueError(f"Error: ROM file not found at '{rom_path}'")

    # 2. Initialize Pygame & Screen
    pygame.init()
    scale = 12
    screen = Screen(scale_factor=scale)

    # 3. Initialize State & Load Fontset + ROM
    state = State()
    state.loadFontset()
    state.loadROM(rom_path)

    # 4. Main Game Loop Setup
    # CPU timing - CHIP-8 specs
    CPU_FREQ = 600 # 600 Hz CPU clock
    cpu_cycle_interval = 1.0 / CPU_FREQ # delay between cycles. 1/600 = 0.0016... seconds or 1.6ms
    last_cpu_cycle_time = time.perf_counter() # keeps track of when the last cpu cycle ran

    # timing for display updates
    REFRESH_RATE = 60

    clock = pygame.time.Clock()
    running = True

    print(f"Running Chippy at {CPU_FREQ}Hz")

    while running:
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type in (pygame.KEYDOWN, pygame.KEYUP):
                handle_key_event(event, state)

        now = time.perf_counter()
        # CPU Cycle
        if last_cpu_cycle_time < now:
            # compute how many cycles have passed since last cpu cycle 
            cycles = int((now - last_cpu_cycle_time) / cpu_cycle_interval)
            # run the cycles
            for _ in range(cycles):
                cycle(state)
            # update the last cpu cycle time 
            last_cpu_cycle_time += (cycles * cpu_cycle_interval)
            
        # Display cycle
        screen.update(state.display_memory)

        # Set loop speed to display refresh rate
        clock.tick(REFRESH_RATE)


    pygame.quit()


if __name__ == '__main__':
    main()
