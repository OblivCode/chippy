
import pygame


debug = True


class Screen:
    def __init__(self, scale_factor: int = 10):
        self.scale = scale_factor
        self.display_height = 32
        self.display_width = 64
        # Create display
        self.screen = pygame.display.set_mode((self.display_width *self.scale, self.display_height *self.scale))
        # Configure Colors
        self.on_colour = (255,255,255)  
        self.off_colour = (0,0,0)

    def update(self, buffer: bytes):
        # Iteratre through each display pixel
        for raw_y in range(0, self.display_height):
            y = raw_y * self.scale # Calculate y position

            for raw_x in range(0, self.display_width):
                x = raw_x * self.scale # Calculate x position                    
                # Get pixel position in buffer
                pixel_row = raw_y * self.display_width
                pixel_pos = pixel_row + raw_x
                # Get pixel value
                pixel_value = buffer[pixel_pos] #1 = on, 0 = off
                # Get pixel colour
                pixel_colour = self.on_colour if pixel_value == 1 else self.off_colour
                # Draw pixel
                pygame.draw.rect(self.screen, pixel_colour, [x, y, self.scale, self.scale])

        # Update display
        pygame.display.flip()
    

   
