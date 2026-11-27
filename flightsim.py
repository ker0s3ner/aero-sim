import pygame
import sys
import math
import random
import pickle
from collections import deque

pygame.init()
WIDTH, HEIGHT = 1600, 1000
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (230, 230, 230)
DARKGRAY = (100, 100, 100)
BLUE = (0, 120, 255)
GREEN = (0, 200, 0)
RED = (200, 0, 0)
YELLOW = (255, 200, 0)
ORANGE = (255, 120, 0)
PURPLE = (180, 0, 255)
CYAN = (0, 255, 255)
GRID_COLOR = (210, 210, 210)
LIGHT_BLUE = (173, 216, 230)
DARK_BLUE = (0, 50, 100)

FONT = pygame.font.SysFont("consolas", 20)
FONT_SMALL = pygame.font.SysFont("consolas", 16)
FONT_BIG = pygame.font.SysFont("consolas", 28)
FONT_TINY = pygame.font.SysFont("consolas", 12)

GRID_SIZE = 20

def draw_text(surf, text, pos, font=FONT, color=BLACK):
    surf.blit(font.render(text, True, color), pos)

def clamp(x, a, b):
    return max(a, min(b, x))

def aspect_ratio(span, area):
    return span**2 / area if area > 0 else 0

def calc_air_density(temp, pressure):
    return (pressure * 100) / (287.05 * (temp + 273.15))

def rotate_3d_point(point, angles):
    """Rotate a 3D point by given angles (x, y, z rotations in radians)"""
    x, y, z = point
    rx, ry, rz = angles

    # Rotation around X-axis
    cos_rx, sin_rx = math.cos(rx), math.sin(rx)
    y_new = y * cos_rx - z * sin_rx
    z_new = y * sin_rx + z * cos_rx
    y, z = y_new, z_new

    # Rotation around Y-axis
    cos_ry, sin_ry = math.cos(ry), math.sin(ry)
    x_new = x * cos_ry + z * sin_ry
    z_new = -x * sin_ry + z * cos_ry
    x, z = x_new, z_new

    # Rotation around Z-axis
    cos_rz, sin_rz = math.cos(rz), math.sin(rz)
    x_new = x * cos_rz - y * sin_rz
    y_new = x * sin_rz + y * cos_rz
    x, y = x_new, y_new

    return (x, y, z)

def project_3d_to_2d(point, camera_distance=500):
    """Project 3D point to 2D screen coordinates"""
    x, y, z = point
    if z + camera_distance <= 0:
        return None

    scale = camera_distance / (z + camera_distance)
    screen_x = x * scale
    screen_y = y * scale
    return (screen_x, screen_y)

class Aircraft:
    def __init__(self, name, geometry, params):
        self.name = name
        self.geometry = geometry
        self.params = params.copy()
        self.color = random.choice([BLUE, GREEN, RED, ORANGE, PURPLE, CYAN])
        self.last_profile = None
        self.simulations = []
        self.wind_resistance = random.uniform(0.8, 1.2)  # Wind variation factor

    def clone(self):
        return Aircraft(self.name, [p for p in self.geometry], self.params.copy())

    def summary(self):
        if self.simulations:
            distances = [sim['distance'] for sim in self.simulations]
            heights = [sim['max_height'] for sim in self.simulations]
            mean_dist = sum(distances) / len(distances)
            std_dist = (sum((d - mean_dist) ** 2 for d in distances) / len(distances)) ** 0.5
            mean_height = sum(heights) / len(heights)
            std_height = (sum((h - mean_height) ** 2 for h in heights) / len(heights)) ** 0.5
            dist_str = f"{mean_dist:.1f} ± {std_dist:.2f} m"
            height_str = f"{mean_height:.1f} ± {std_height:.2f} m"
        else:
            dist_str = height_str = "-"
        return [
            self.name,
            dist_str,
            height_str,
            f"{self.params['span']:.2f} m",
            f"{self.params['area']:.2f} m²",
            f"{self.params['AR']:.2f}"
        ]

class InputBox:
    def __init__(self, rect, text, label, units):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.active = False
        self.label = label
        self.units = units

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_RETURN:
                self.active = False
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.unicode.isdigit() or event.unicode in ".-":
                new_text = self.text + event.unicode
                try:
                    val = float(new_text)
                    if abs(val) > 1e100:
                        return
                except:
                    return
                self.text = new_text

    def draw(self, surf):
        pygame.draw.rect(surf, YELLOW if self.active else WHITE, self.rect)
        pygame.draw.rect(surf, DARKGRAY, self.rect, 2)
        draw_text(surf, f"{self.label}", (self.rect.x - 100, self.rect.y + 3), FONT_SMALL)
        draw_text(surf, self.units, (self.rect.right + 5, self.rect.y + 3), FONT_SMALL)
        draw_text(surf, self.text, (self.rect.x + 5, self.rect.y + 3), FONT_SMALL)

    def get(self):
        try:
            return float(self.text)
        except:
            return 0.0

class Button:
    def __init__(self, rect, text, color, textcol=BLACK):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color
        self.textcol = textcol
        self.hover = False

    def draw(self, surf):
        col = tuple(min(255, c + 30) if self.hover else c for c in self.color)
        pygame.draw.rect(surf, col, self.rect, border_radius=6)
        pygame.draw.rect(surf, BLACK, self.rect, 2, border_radius=6)
        draw_text(surf, self.text, (self.rect.x + 10, self.rect.y + 7), FONT_SMALL, self.textcol)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            return self.rect.collidepoint(event.pos)
        return False

class FlightProfile3D:
    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        self.rotation_x = -0.3  # Initial viewing angle
        self.rotation_y = 0.2
        self.rotation_z = 0
        self.scale = 1.0
        self.view_mode = "3D"  # "3D", "Top", "Side", "Front"
        self.show_grid = True
        self.show_vectors = True
        self.animation_time = 0
        self.hovered_point = None

    def set_view_mode(self, mode):
        self.view_mode = mode
        if mode == "Top":
            self.rotation_x = -math.pi/2
            self.rotation_y = 0
            self.rotation_z = 0
        elif mode == "Side":
            self.rotation_x = 0
            self.rotation_y = 0
            self.rotation_z = 0
        elif mode == "Front":
            self.rotation_x = 0
            self.rotation_y = math.pi/2
            self.rotation_z = 0
        elif mode == "3D":
            self.rotation_x = -0.3
            self.rotation_y = 0.2
            self.rotation_z = 0

    def draw_3d_grid(self, surf, center, scale_factor):
        """Draw 3D grid for reference"""
        if not self.show_grid:
            return

        grid_size = 50
        grid_range = 200

        # Draw grid lines
        for i in range(-grid_range, grid_range + 1, grid_size):
            # X-direction lines
            start_3d = (i, -grid_range, 0)
            end_3d = (i, grid_range, 0)

            start_rot = rotate_3d_point(start_3d, (self.rotation_x, self.rotation_y, self.rotation_z))
            end_rot = rotate_3d_point(end_3d, (self.rotation_x, self.rotation_y, self.rotation_z))

            start_2d = project_3d_to_2d(start_rot)
            end_2d = project_3d_to_2d(end_rot)

            if start_2d and end_2d:
                start_screen = (center[0] + start_2d[0] * scale_factor, center[1] - start_2d[1] * scale_factor)
                end_screen = (center[0] + end_2d[0] * scale_factor, center[1] - end_2d[1] * scale_factor)
                pygame.draw.line(surf, GRID_COLOR, start_screen, end_screen, 1)

            # Y-direction lines
            start_3d = (-grid_range, i, 0)
            end_3d = (grid_range, i, 0)

            start_rot = rotate_3d_point(start_3d, (self.rotation_x, self.rotation_y, self.rotation_z))
            end_rot = rotate_3d_point(end_3d, (self.rotation_x, self.rotation_y, self.rotation_z))

            start_2d = project_3d_to_2d(start_rot)
            end_2d = project_3d_to_2d(end_rot)

            if start_2d and end_2d:
                start_screen = (center[0] + start_2d[0] * scale_factor,
                              center[1] - start_2d[1] * scale_factor)
                end_screen = (center[0] + end_2d[0] * scale_factor,
                            center[1] - end_2d[1] * scale_factor)
                pygame.draw.line(surf, GRID_COLOR, start_screen, end_screen, 1)

    def draw_flight_path_3d(self, surf, profile, color, center, scale_factor):
        """Draw 3D flight path with wind effects"""
        if not profile or len(profile) < 2:
            return

        points_2d = []

        for i, point in enumerate(profile):
            # Add some horizontal drift for realism (wind effect)
            wind_drift = math.sin(point['time'] * 0.5) * 2 + random.uniform(-0.5, 0.5)

            x_3d = point['distance']
            y_3d = wind_drift  # Horizontal drift
            z_3d = point['altitude']

            # Rotate the 3D point
            rotated = rotate_3d_point((x_3d, y_3d, z_3d), (self.rotation_x, self.rotation_y, self.rotation_z))

            # Project to 2D
            projected = project_3d_to_2d(rotated)

            if projected:
                screen_x = center[0] + projected[0] * scale_factor
                screen_y = center[1] - projected[1] * scale_factor
                points_2d.append((screen_x, screen_y, point))

        # Draw the flight path
        if len(points_2d) > 1:
            pygame.draw.lines(surf, color, False, [(p[0], p[1]) for p in points_2d], 3)

            # Draw aircraft position markers
            for i, point in enumerate(points_2d[::max(1, len(points_2d)//20)]):  # Every 20th point
                pygame.draw.circle(surf, color, (int(point[0]), int(point[1])), 3)

        # Draw velocity vectors if enabled
        if self.show_vectors and len(profile) > 1:
            self.draw_velocity_vectors(surf, profile, color, center, scale_factor)

    def draw_velocity_vectors(self, surf, profile, color, center, scale_factor):
        """Draw velocity vectors along the flight path"""
        for i in range(0, len(profile), max(1, len(profile)//10)):  # Every 10th point
            point = profile[i]

            # Calculate velocity components
            if i < len(profile) - 1:
                next_point = profile[i + 1]
                dt = next_point['time'] - point['time']
                if dt > 0:
                    vx = (next_point['distance'] - point['distance']) / dt
                    vy = 0  # Lateral velocity (simplified)
                    vz = (next_point['altitude'] - point['altitude']) / dt

                    # Scale velocity for visualization
                    v_scale = 0.1

                    # Vector start point
                    start_3d = (point['distance'], 0, point['altitude'])
                    end_3d = (point['distance'] + vx * v_scale,
                             vy * v_scale,
                             point['altitude'] + vz * v_scale)

                    # Rotate and project
                    start_rot = rotate_3d_point(start_3d, (self.rotation_x, self.rotation_y, self.rotation_z))
                    end_rot = rotate_3d_point(end_3d, (self.rotation_x, self.rotation_y, self.rotation_z))

                    start_2d = project_3d_to_2d(start_rot)
                    end_2d = project_3d_to_2d(end_rot)

                    if start_2d and end_2d:
                        start_screen = (center[0] + start_2d[0] * scale_factor,
                                      center[1] - start_2d[1] * scale_factor)
                        end_screen = (center[0] + end_2d[0] * scale_factor,
                                    center[1] - end_2d[1] * scale_factor)

                        # Draw velocity vector
                        pygame.draw.line(surf, YELLOW, start_screen, end_screen, 2)

                        # Draw arrowhead
                        dx = end_screen[0] - start_screen[0]
                        dy = end_screen[1] - start_screen[1]
                        if dx != 0 or dy != 0:
                            length = math.sqrt(dx*dx + dy*dy)
                            if length > 5:
                                dx /= length
                                dy /= length
                                arrow_size = 5
                                arrow1 = (end_screen[0] - arrow_size * (dx + dy),
                                         end_screen[1] - arrow_size * (dy - dx))
                                arrow2 = (end_screen[0] - arrow_size * (dx - dy),
                                         end_screen[1] - arrow_size * (dy + dx))
                                pygame.draw.polygon(surf, YELLOW, [end_screen, arrow1, arrow2])

    def draw(self, surf, aircrafts):
        x, y, w, h = self.rect

        # Clear the area
        pygame.draw.rect(surf, WHITE, self.rect)
        pygame.draw.rect(surf, BLACK, self.rect, 2)

        # Update animation
        self.animation_time += 0.02

        # Center point for 3D projection
        center = (x + w // 2, y + h // 2)

        # Dynamic scale based on data
        max_distance = 1
        max_altitude = 1

        for aircraft in aircrafts:
            if aircraft.last_profile and aircraft.last_profile['profile']:
                profile = aircraft.last_profile['profile']
                if profile:
                    max_distance = max(max_distance, max(p['distance'] for p in profile))
                    max_altitude = max(max_altitude, max(p['altitude'] for p in profile))

        scale_factor = min(w, h) / (2 * max(max_distance, max_altitude)) * self.scale

        # Draw 3D grid
        self.draw_3d_grid(surf, center, scale_factor)

        # Draw coordinate axes
        self.draw_coordinate_axes(surf, center, scale_factor)

        # Draw flight paths for all aircrafts
        colors = [RED, BLUE, GREEN, ORANGE, PURPLE, CYAN]
        legend_y = y + 20

        for i, aircraft in enumerate(aircrafts):
            if aircraft.last_profile and aircraft.last_profile['profile']:
                color = colors[i % len(colors)]
                self.draw_flight_path_3d(surf, aircraft.last_profile['profile'],
                                       color, center, scale_factor)

                # Draw legend
                pygame.draw.circle(surf, color, (x + 20, legend_y), 5)
                draw_text(surf, f"{aircraft.name} ({aircraft.last_profile['distance']:.1f}m)",
                         (x + 35, legend_y - 8), FONT_TINY, color)
                legend_y += 20

        # Draw view mode and controls info
        draw_text(surf, f"View: {self.view_mode}", (x + 10, y + h - 60), FONT_SMALL, BLACK)
        draw_text(surf, "Mouse: Rotate | Scroll: Zoom", (x + 10, y + h - 40), FONT_TINY, DARKGRAY)
        draw_text(surf, "Keys: T=Top, S=Side, F=Front, 3=3D", (x + 10, y + h - 20), FONT_TINY, DARKGRAY)

        # Display hovered point information
        if self.hovered_point:
            point = self.hovered_point
            info_text = f"Distance: {point['distance']:.2f}m, Altitude: {point['altitude']:.2f}m, Speed: {point['total_velocity']:.2f}m/s"
            draw_text(surf, info_text, (x + 10, y + h - 80), FONT_SMALL, BLACK)

    def draw_coordinate_axes(self, surf, center, scale_factor):
        """Draw 3D coordinate axes"""
        axis_length = 100

        # X-axis (red)
        start_3d = (0, 0, 0)
        end_3d = (axis_length, 0, 0)

        start_rot = rotate_3d_point(start_3d, (self.rotation_x, self.rotation_y, self.rotation_z))
        end_rot = rotate_3d_point(end_3d, (self.rotation_x, self.rotation_y, self.rotation_z))

        start_2d = project_3d_to_2d(start_rot)
        end_2d = project_3d_to_2d(end_rot)

        if start_2d and end_2d:
            start_screen = (center[0] + start_2d[0] * scale_factor, center[1] - start_2d[1] * scale_factor)
            end_screen = (center[0] + end_2d[0] * scale_factor, center[1] - end_2d[1] * scale_factor)
            pygame.draw.line(surf, RED, start_screen, end_screen, 3)
            draw_text(surf, "X (Distance)", end_screen, FONT_TINY, RED)

        # Y-axis (green)
        end_3d = (0, axis_length, 0)
        end_rot = rotate_3d_point(end_3d, (self.rotation_x, self.rotation_y, self.rotation_z))
        end_2d = project_3d_to_2d(end_rot)

        if start_2d and end_2d:
            end_screen = (center[0] + end_2d[0] * scale_factor, center[1] - end_2d[1] * scale_factor)
            pygame.draw.line(surf, GREEN, start_screen, end_screen, 3)
            draw_text(surf, "Y (Lateral)", end_screen, FONT_TINY, GREEN)

        # Z-axis (blue)
        end_3d = (0, 0, axis_length)
        end_rot = rotate_3d_point(end_3d, (self.rotation_x, self.rotation_y, self.rotation_z))
        end_2d = project_3d_to_2d(end_rot)

        if start_2d and end_2d:
            end_screen = (center[0] + end_2d[0] * scale_factor, center[1] - end_2d[1] * scale_factor)
            pygame.draw.line(surf, BLUE, start_screen, end_screen, 3)
            draw_text(surf, "Z (Altitude)", end_screen, FONT_TINY, BLUE)

    def handle_event(self, event):
        """Handle mouse and keyboard events for 3D view control"""
        if event.type == pygame.MOUSEMOTION:
            if pygame.mouse.get_pressed()[0] and self.rect.collidepoint(event.pos):
                # Rotate view with mouse drag
                dx, dy = event.rel
                self.rotation_y += dx * 0.01
                self.rotation_x += dy * 0.01
                return True

        elif event.type == pygame.MOUSEWHEEL:
            if self.rect.collidepoint(pygame.mouse.get_pos()):
                # Zoom with mouse wheel
                self.scale = clamp(self.scale + event.y * 0.1, 0.1, 5.0)
                return True

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                # Check if any point is hovered
                self.hovered_point = self.check_hovered_point(event.pos)
                return True

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_t:
                self.set_view_mode("Top")
                return True
            elif event.key == pygame.K_s and not (pygame.key.get_pressed()[pygame.K_LCTRL] or pygame.key.get_pressed()[pygame.K_RCTRL]):
                self.set_view_mode("Side")
                return True
            elif event.key == pygame.K_f:
                self.set_view_mode("Front")
                return True
            elif event.key == pygame.K_3:
                self.set_view_mode("3D")
                return True
            elif event.key == pygame.K_g:
                self.show_grid = not self.show_grid
                return True
            elif event.key == pygame.K_v:
                self.show_vectors = not self.show_vectors
                return True

        return False

    def check_hovered_point(self, mouse_pos):
        """Check if mouse is hovering over any point on the flight path"""
        if not self.rect.collidepoint(mouse_pos):
            return None

        center = (self.rect.x + self.rect.width // 2, self.rect.y + self.rect.height // 2)
        scale_factor = min(self.rect.width, self.rect.height) / (2 * max(1, 1)) * self.scale

        for aircraft in [self.selected_aircraft]:
            if aircraft.last_profile and aircraft.last_profile['profile']:
                profile = aircraft.last_profile['profile']
                for point in profile:
                    x_3d = point['distance']
                    y_3d = math.sin(point['time'] * 0.5) * 2 + random.uniform(-0.5, 0.5)
                    z_3d = point['altitude']

                    rotated = rotate_3d_point((x_3d, y_3d, z_3d), (self.rotation_x, self.rotation_y, self.rotation_z))
                    projected = project_3d_to_2d(rotated)

                    if projected:
                        screen_x = center[0] + projected[0] * scale_factor
                        screen_y = center[1] - projected[1] * scale_factor
                        if math.sqrt((mouse_pos[0] - screen_x) ** 2 + (mouse_pos[1] - screen_y) ** 2) < 10:
                            return point

        return None

class SimulatorApp:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Enhanced Paper Airplane Simulator with 3D Flight Profiles")
        self.clock = pygame.time.Clock()
        self.running = True

        # Sample aircrafts with more realistic parameters
        self.aircrafts = []

        self.user_aircraft = Aircraft("CAD Design",
                                      [(-50, 0), (0, -70), (50, 0), (0, 25)],
                                      {'mass': 0.016, 'area': 0.009, 'span': 0.14, 'AR': 2.2, 'CL': 1.0, 'CD': 0.045, 'velocity': 8, 'angle': 12})

        self.selected_aircraft = self.user_aircraft
        self.compare_list = []

        # Enhanced 3D flight profile display
        self.flight_profile_3d = FlightProfile3D((350, 60, 800, 500))

        # UI Controls
        self.buttons = [
            Button((35, 180, 120, 32), "Simulate", BLUE, WHITE),
            Button((35, 220, 120, 32), "Multi-Sim", GREEN, WHITE),
            Button((35, 260, 120, 32), "Compare All", ORANGE, WHITE),
            Button((35, 300, 120, 32), "Reset View", RED, WHITE),
            Button((35, 340, 120, 32), "CAD", PURPLE, WHITE),
            Button((35, 380, 120, 32), "Parameters", GRAY, BLACK),
        ]

        # View control buttons
        self.view_buttons = [
            Button((1200, 60, 80, 30), "3D View", BLUE, WHITE),
            Button((1290, 60, 80, 30), "Top View", GREEN, WHITE),
            Button((1200, 100, 80, 30), "Side View", ORANGE, WHITE),
            Button((1290, 100, 80, 30), "Front View", RED, WHITE),
        ]

        # Parameter inputs
        self.inputs = [
            InputBox((60, 60, 60, 28), "0.015", "Mass:", "kg"),
            InputBox((60, 95, 60, 28), "8", "Velocity:", "m/s"),
            InputBox((60, 130, 60, 28), "12", "Angle:", "°"),
            InputBox((200, 60, 60, 28), "20", "Temperature:", "°C"),
            InputBox((200, 95, 60, 28), "1013.25", "Pressure:", "hPa"),
            InputBox((200, 130, 60, 28), "5", "Wind Speed:", "m/s"),
        ]

        self.menu_open = False
        self.editing = False
        self.edit_idx = None
        self.dragging = False

    def simulate_flight_realistic(self, aircraft, params, env):
        """Enhanced flight simulation with more realistic physics"""
        g = 9.81
        dt = 0.005  # Higher resolution
        air_density = calc_air_density(env['temp'], env['pressure'])
        wind_speed = env.get('wind_speed', 0)

        # Initial conditions with some randomness for realism
        angle_rad = math.radians(params['angle'] + random.uniform(-2, 2))  # Launch angle variation
        initial_speed = params['velocity'] * random.uniform(0.9, 1.1)  # Speed variation

        vx = initial_speed * math.cos(angle_rad)
        vy = initial_speed * math.sin(angle_rad)
        vz = random.uniform(-0.5, 0.5)  # Small lateral component

        x, y, z = 0, 2.0, 0  # Start at 2m height
        t = 0
        profile = []
        max_height = y

        # Simulation loop
        while y >= 0 and t < 60 and x < 2000:  # Extended limits
            v_total = math.sqrt(vx*vx + vy*vy + vz*vz)

            if v_total < 0.1:
                break

            # Wind effects
            wind_factor = 1 + 0.1 * math.sin(t * 0.5) * wind_speed / 10
            effective_vx = vx + wind_speed * wind_factor

            # Angle of attack calculation
            velocity_angle = math.atan2(vy, effective_vx)
            angle_of_attack = angle_rad - velocity_angle

            # Aerodynamic coefficients with angle of attack dependency
            CL = params['CL'] * (1 + 0.1 * math.sin(angle_of_attack))
            CD = params['CD'] * (1 + 0.5 * abs(angle_of_attack))

            # Dynamic pressure
            dynamic_pressure = 0.5 * air_density * v_total * v_total

            # Forces
            L = dynamic_pressure * params['area'] * CL
            D = dynamic_pressure * params['area'] * CD

            # Force components
            if v_total > 0:
                # Lift (perpendicular to velocity)
                Lx = -L * vy / v_total
                Ly = L * effective_vx / v_total
                Lz = 0

                # Drag (opposite to velocity)
                Dx = -D * effective_vx / v_total
                Dz = -D * vz / v_total
            else:
                Lx = Ly = Lz = Dx = Dz = 0

            # Weight
            W = params['mass'] * g

            # Total forces
            Fx = Lx + Dx
            Fy = Ly - W
            Fz = Lz + Dz

            # Accelerations
            ax = Fx / params['mass']
            ay = Fy / params['mass']
            az = Fz / params['mass']

            # Update velocities
            vx += ax * dt
            vy += ay * dt
            vz += az * dt

            # Update positions
            x += vx * dt
            y += vy * dt
            z += vz * dt

            # Air resistance effect on overall motion
            air_resistance_factor = 0.998 * aircraft.wind_resistance
            vx *= air_resistance_factor
            vy *= air_resistance_factor
            vz *= air_resistance_factor

            # Record data point
            if len(profile) == 0 or t - profile[-1]['time'] >= 0.1:  # Record every 0.1 seconds
                max_height = max(max_height, y)
                profile.append({
                    'time': t,
                    'distance': x,
                    'altitude': y,
                    'lateral': z,
                    'velocity_x': vx,
                    'velocity_y': vy,
                    'velocity_z': vz,
                    'total_velocity': v_total,
                    'angle_of_attack': math.degrees(angle_of_attack),
                    'lift': L,
                    'drag': D
                })

            t += dt

        # Calculate final statistics
        final_distance = x if profile else 0
        flight_time = t

        return {
            'distance': final_distance,
            'flight_time': flight_time,
            'max_height': max_height,
            'profile': profile,
            'final_velocity': math.sqrt(vx*vx + vy*vy + vz*vz) if profile else 0
        }

    def run_simulation(self, aircraft, n_runs=1):
        """Run multiple simulations and collect statistics"""
        results = []
        for _ in range(n_runs):
            env = {
                'temp': self.inputs[3].get(),
                'pressure': self.inputs[4].get(),
                'wind_speed': self.inputs[5].get()
            }
            params = {
                'mass': self.inputs[0].get() or aircraft.params['mass'],
                'velocity': self.inputs[1].get() or aircraft.params['velocity'],
                'angle': self.inputs[2].get() or aircraft.params['angle'],
                'area': aircraft.params['area'],
                'span': aircraft.params['span'],
                'AR': aircraft.params['AR'],
                'CL': aircraft.params['CL'],
                'CD': aircraft.params['CD']
            }
            result = self.simulate_flight_realistic(aircraft, params, env)
            results.append(result)
            aircraft.simulations.append(result)

        # Store the last simulation as the profile to display
        if results:
            aircraft.last_profile = results[-1]

        return results

    def draw_aircraft_editor(self, surf):
        """Draw the aircraft design editor"""
        editor_rect = pygame.Rect(180, 580, 400, 350)
        pygame.draw.rect(surf, WHITE, editor_rect)
        pygame.draw.rect(surf, BLACK, editor_rect, 2)

        draw_text(surf, "CAD Editor", (190, 590), FONT, BLACK)

        if self.editing and self.selected_aircraft:
            # Draw editable aircraft shape
            center_x, center_y = 380, 730
            scale = 2.0

            # Draw aircraft outline
            points = []
            for i, (px, py) in enumerate(self.selected_aircraft.geometry):
                x = center_x + px * scale
                y = center_y + py * scale
                points.append((x, y))

                # Draw control points
                color = RED if i == self.edit_idx else BLUE
                pygame.draw.circle(surf, color, (int(x), int(y)), 6)
                draw_text(surf, str(i), (int(x) + 10, int(y) - 10), FONT_TINY, color)

            if len(points) >= 3:
                pygame.draw.polygon(surf, LIGHT_BLUE, points, 0)
                pygame.draw.polygon(surf, self.selected_aircraft.color, points, 2)

            # Instructions
            draw_text(surf, "Click and drag points to edit shape", (190, 620), FONT_SMALL, DARKGRAY)
            draw_text(surf, "Press E to toggle edit mode", (190, 640), FONT_SMALL, DARKGRAY)
        else:
            # Display aircraft info
            if self.selected_aircraft:
                y_pos = 620
                info_lines = [
                    f"Name: {self.selected_aircraft.name}",
                    f"Mass: {self.selected_aircraft.params['mass']:.3f} kg",
                    f"Wing Area: {self.selected_aircraft.params['area']:.4f} m²",
                    f"Wingspan: {self.selected_aircraft.params['span']:.3f} m",
                    f"Aspect Ratio: {self.selected_aircraft.params['AR']:.2f}",
                    f"Lift Coeff: {self.selected_aircraft.params['CL']:.2f}",
                    f"Drag Coeff: {self.selected_aircraft.params['CD']:.3f}"
                ]

                for line in info_lines:
                    draw_text(surf, line, (190, y_pos), FONT_SMALL, BLACK)
                    y_pos += 20

            draw_text(surf, "Press E to enter edit mode", (190, 800), FONT_SMALL, DARKGRAY)

    def draw_comparison_table(self, surf):
        """Draw comparison table for all aircraft"""
        table_rect = pygame.Rect(1200, 580, 380, 350)
        pygame.draw.rect(surf, WHITE, table_rect)
        pygame.draw.rect(surf, BLACK, table_rect, 2)

        draw_text(surf, "Aircraft Comparison", (1210, 590), FONT, BLACK)

        # Table headers
        headers = ["Aircraft", "Distance", "Max Height", "Wingspan", "Area", "AR"]
        header_y = 620
        col_widths = [80, 70, 70, 60, 50, 40]
        col_x = 1210

        for i, header in enumerate(headers):
            draw_text(surf, header, (col_x, header_y), FONT_TINY, BLACK)
            col_x += col_widths[i]

        # Draw separator line
        pygame.draw.line(surf, BLACK, (1210, header_y + 15), (1570, header_y + 15), 1)

        # Table data
        all_aircraft = self.aircrafts + [self.selected_aircraft] if self.selected_aircraft not in self.aircrafts else self.aircrafts

        row_y = header_y + 25
        for aircraft in all_aircraft[:12]:  # Limit to 12 rows
            summary = aircraft.summary()
            col_x = 1210

            for i, value in enumerate(summary):
                color = aircraft.color if i == 0 else BLACK
                text = value[:12] + "..." if len(str(value)) > 15 else str(value)
                draw_text(surf, text, (col_x, row_y), FONT_TINY, color)
                col_x += col_widths[i]

            row_y += 18
            if row_y > 900:  # Prevent overflow
                break

    def draw_environmental_controls(self, surf):
        """Draw environmental parameter controls"""
        env_rect = pygame.Rect(600, 580, 580, 350)
        pygame.draw.rect(surf, WHITE, env_rect)
        pygame.draw.rect(surf, BLACK, env_rect, 2)

        draw_text(surf, "Environmental Parameters & Flight Data", (610, 590), FONT, BLACK)

        # Real-time flight data display
        if self.selected_aircraft and self.selected_aircraft.last_profile:
            profile = self.selected_aircraft.last_profile
            data_y = 620

            flight_data = [
                f"Last Flight Distance: {profile['distance']:.2f} m",
                f"Flight Time: {profile['flight_time']:.2f} s",
                f"Max Altitude: {profile['max_height']:.2f} m",
                f"Final Velocity: {profile['final_velocity']:.2f} m/s",
                f"Data Points: {len(profile['profile'])} samples"
            ]

            for line in flight_data:
                draw_text(surf, line, (610, data_y), FONT_SMALL, BLACK)
                data_y += 25

        # Wind analysis
        if self.selected_aircraft and len(self.selected_aircraft.simulations) > 1:
            distances = [sim['distance'] for sim in self.selected_aircraft.simulations[-10:]]  # Last 10 runs
            avg_distance = sum(distances) / len(distances)
            std_dev = (sum((d - avg_distance) ** 2 for d in distances) / len(distances)) ** 0.5

            draw_text(surf, f"Consistency (σ): {std_dev:.2f} m", (610, 750), FONT_SMALL, DARKGRAY)
            draw_text(surf, f"Avg Distance: {avg_distance:.2f} m", (610, 770), FONT_SMALL, DARKGRAY)

        # Performance tips
        tips_y = 800
        tips = [
            "• Higher aspect ratio = better glide efficiency",
            "• Lower mass = longer flight time",
            "• Optimal launch angle: 10-15 degrees",
            "• Wind affects lateral stability"
        ]

        for tip in tips:
            draw_text(surf, tip, (610, tips_y), FONT_TINY, DARKGRAY)
            tips_y += 15

    def handle_aircraft_editor_events(self, event):
        """Handle events for the aircraft editor"""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_e:
                self.editing = not self.editing
                self.edit_idx = None
                return True

        if self.editing and self.selected_aircraft:
            editor_rect = pygame.Rect(180, 580, 400, 350)
            if editor_rect.collidepoint(pygame.mouse.get_pos()):
                center_x, center_y = 380, 730
                scale = 2.0

                if event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = event.pos
                    # Check if clicking on a control point
                    for i, (px, py) in enumerate(self.selected_aircraft.geometry):
                        x = center_x + px * scale
                        y = center_y + py * scale
                        if abs(mx - x) < 10 and abs(my - y) < 10:
                            self.edit_idx = i
                            self.dragging = True
                            return True

                elif event.type == pygame.MOUSEBUTTONUP:
                    self.dragging = False
                    if self.edit_idx is not None:
                        # Recalculate aircraft parameters
                        self.update_aircraft_parameters()
                    return True

                elif event.type == pygame.MOUSEMOTION and self.dragging and self.edit_idx is not None:
                    mx, my = event.pos
                    # Update the geometry point
                    new_x = (mx - center_x) / scale
                    new_y = (my - center_y) / scale
                    self.selected_aircraft.geometry[self.edit_idx] = (new_x, new_y)
                    return True

        return False

    def update_aircraft_parameters(self):
        """Update aircraft parameters based on geometry"""
        if not self.selected_aircraft:
            return

        # Simple parameter estimation based on geometry
        geometry = self.selected_aircraft.geometry

        # Calculate approximate wingspan (max x distance)
        x_coords = [p[0] for p in geometry]
        span = (max(x_coords) - min(x_coords)) / 1000  # Convert to meters

        # Calculate approximate area using shoelace formula
        n = len(geometry)
        area = 0
        for i in range(n):
            j = (i + 1) % n
            area += geometry[i][0] * geometry[j][1]
            area -= geometry[j][0] * geometry[i][1]
        area = abs(area) / 2000000  # Convert to m² and scale

        # Update parameters
        self.selected_aircraft.params['span'] = max(0.05, span)
        self.selected_aircraft.params['area'] = max(0.001, area)
        self.selected_aircraft.params['AR'] = (span ** 2) / area if area > 0 else 1.0

    def run(self):
        """Main application loop"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                # Handle 3D flight profile events
                if self.flight_profile_3d.handle_event(event):
                    continue

                # Handle aircraft editor events
                if self.handle_aircraft_editor_events(event):
                    continue

                # Handle UI inputs
                for inp in self.inputs:
                    inp.handle_event(event)

                # Handle button clicks
                for i, button in enumerate(self.buttons):
                    if button.handle_event(event):
                        if i == 0:  # Simulate
                            self.run_simulation(self.selected_aircraft, 1)
                        elif i == 1:  # Multi-Sim
                            self.run_simulation(self.selected_aircraft, 10)
                        elif i == 2:  # Compare All
                            for aircraft in self.aircrafts + [self.user_aircraft]:
                                self.run_simulation(aircraft, 5)
                        elif i == 3:  # Reset View
                            self.flight_profile_3d.rotation_x = -0.3
                            self.flight_profile_3d.rotation_y = 0.2
                            self.flight_profile_3d.scale = 1.0
                        elif i == 4:  # CAD
                            self.selected_aircraft = self.user_aircraft
                        elif i == 5:  # Parameters
                            self.menu_open = not self.menu_open

                # Handle view control buttons
                for i, button in enumerate(self.view_buttons):
                    if button.handle_event(event):
                        views = ["3D", "Top", "Side", "Front"]
                        self.flight_profile_3d.set_view_mode(views[i])

            # Clear screen
            self.screen.fill(WHITE)

            # Draw main UI elements
            draw_text(self.screen, "Enhanced Paper Airplane Flight Simulator", (50, 20), FONT_BIG, BLACK)

            # Draw input controls
            for inp in self.inputs:
                inp.draw(self.screen)

            # Draw buttons
            for button in self.buttons:
                button.draw(self.screen)

            # Draw view control buttons
            for button in self.view_buttons:
                button.draw(self.screen)

            # Draw 3D flight profile
            aircraft_list = [self.selected_aircraft] if self.selected_aircraft.last_profile else []
            if len([a for a in self.aircrafts + [self.user_aircraft] if a.last_profile]) > 1:
                aircraft_list = [a for a in self.aircrafts + [self.user_aircraft] if a.last_profile]

            self.flight_profile_3d.draw(self.screen, aircraft_list)

            # Draw additional UI panels
            self.draw_aircraft_editor(self.screen)
            self.draw_comparison_table(self.screen)
            self.draw_environmental_controls(self.screen)

            # Draw current aircraft selection indicator
            if self.selected_aircraft:
                draw_text(self.screen, f"Selected: {self.selected_aircraft.name}",
                         (200, 540), FONT, self.selected_aircraft.color)

            # Draw instructions
            instructions = [
                "Controls: Mouse drag in 3D view to rotate, scroll to zoom",
                "Keyboard: T=Top view, S=Side view, F=Front view, 3=3D view, G=Grid, V=Vectors",
                "Editor: E=Edit mode, drag control points to modify aircraft shape"
            ]

            y_pos = 950
            for instruction in instructions:
                draw_text(self.screen, instruction, (50, y_pos), FONT_TINY, DARKGRAY)
                y_pos += 15

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    app = SimulatorApp()
    app.run()
