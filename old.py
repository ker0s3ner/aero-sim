import pygame
import sys
import math
import json
import os
import numpy as np
from pygame import gfxdraw

# Initialize Pygame
pygame.init()
WIDTH, HEIGHT = 1600, 1000
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("3D Paper Airplane Aerodynamics Simulator")

FONT = pygame.font.SysFont("Arial", 14)
FONT_LARGE = pygame.font.SysFont("Arial", 20)
FONT_SMALL = pygame.font.SysFont("Arial", 12)
CLOCK = pygame.time.Clock()

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (220, 220, 220)
DARK_GRAY = (64, 64, 64)
GREEN = (0, 180, 0)
RED = (200, 0, 0)
BLUE = (0, 120, 200)
DARK_BLUE = (0, 80, 150)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)

# 3D Point class with enhanced rotation capabilities
class Point3D:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

    def rotate_x(self, angle):
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        y = self.y * cos_a - self.z * sin_a
        z = self.y * sin_a + self.z * cos_a
        return Point3D(self.x, y, z)

    def rotate_y(self, angle):
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        x = self.x * cos_a + self.z * sin_a
        z = -self.x * sin_a + self.z * cos_a
        return Point3D(x, self.y, z)

    def rotate_z(self, angle):
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        x = self.x * cos_a - self.y * sin_a
        y = self.x * sin_a + self.y * cos_a
        return Point3D(x, y, self.z)

    def project(self, distance=400, center_x=400, center_y=300):
        if self.z + distance <= 0:
            return (center_x, center_y)
        factor = distance / (self.z + distance)
        x = int(self.x * factor + center_x)
        y = int(self.y * factor + center_y)
        return (x, y)

# Enhanced 3D Aircraft Designer with full rotation control
class Aircraft3DDesigner:
    def __init__(self):
        self.points = [
            Point3D(0, 0, 0),      # Nose
            Point3D(-50, 0, 20),   # Left wing tip
            Point3D(50, 0, 20),    # Right wing tip
            Point3D(-20, 0, 50),   # Left tail
            Point3D(20, 0, 50),    # Right tail
            Point3D(0, 10, 50),    # Vertical tail
        ]

        self.edges = [
            (0, 1), (0, 2), (0, 3), (0, 4), (0, 5),  # From nose
            (1, 3), (2, 4),  # Wing to tail connections
            (3, 4), (3, 5), (4, 5)  # Tail connections
        ]

        self.faces = [
            (0, 1, 3), (0, 2, 4),  # Wing surfaces
            (3, 4, 5)  # Tail surface
        ]

        self.rotation_x = 0
        self.rotation_y = 0
        self.rotation_z = 0

        self.selected_point = -1
        self.dragging = False

    def rotate(self, dx, dy, dz):
        self.rotation_x += dx
        self.rotation_y += dy
        self.rotation_z += dz

    def get_transformed_points(self):
        transformed = []
        for point in self.points:
            p = point.rotate_x(self.rotation_x)
            p = p.rotate_y(self.rotation_y)
            p = p.rotate_z(self.rotation_z)
            transformed.append(p)
        return transformed

    def draw(self, screen, designer_rect):
        center_x = designer_rect.x + designer_rect.width // 2
        center_y = designer_rect.y + designer_rect.height // 2

        transformed = self.get_transformed_points()
        projected = [p.project(400, center_x, center_y) for p in transformed]

        # Draw faces with transparency
        for face in self.faces:
            if len(face) >= 3:
                face_points = [projected[i] for i in face]
                try:
                    # Create surface for alpha blending
                    surf = pygame.Surface((designer_rect.width, designer_rect.height), pygame.SRCALPHA)
                    pygame.gfxdraw.filled_polygon(surf,
                        [(p[0]-designer_rect.x, p[1]-designer_rect.y) for p in face_points],
                        (*LIGHT_GRAY, 100))
                    screen.blit(surf, (designer_rect.x, designer_rect.y))
                    pygame.gfxdraw.polygon(screen, face_points, DARK_GRAY)
                except:
                    pass

        # Draw edges
        for edge in self.edges:
            start, end = projected[edge[0]], projected[edge[1]]
            if (designer_rect.collidepoint(start) or designer_rect.collidepoint(end)):
                pygame.draw.line(screen, BLACK, start, end, 2)

        # Draw points
        for i, point in enumerate(projected):
            if designer_rect.collidepoint(point):
                color = RED if i == self.selected_point else BLUE
                pygame.draw.circle(screen, color, point, 6)
                # Label points
                label = FONT_SMALL.render(f"P{i}", True, BLACK)
                screen.blit(label, (point[0] + 10, point[1] - 10))

        # Draw rotation controls
        self.draw_rotation_controls(screen, designer_rect)

    def draw_rotation_controls(self, screen, designer_rect):
        # Draw rotation indicators
        control_x = designer_rect.x + 10
        control_y = designer_rect.y + 10

        rot_text = FONT_SMALL.render("Rotation Controls:", True, BLACK)
        screen.blit(rot_text, (control_x, control_y))

        rot_x_text = FONT_SMALL.render(f"X: {math.degrees(self.rotation_x):.1f}°", True, BLUE)
        rot_y_text = FONT_SMALL.render(f"Y: {math.degrees(self.rotation_y):.1f}°", True, GREEN)
        rot_z_text = FONT_SMALL.render(f"Z: {math.degrees(self.rotation_z):.1f}°", True, RED)

        screen.blit(rot_x_text, (control_x, control_y + 20))
        screen.blit(rot_y_text, (control_x, control_y + 35))
        screen.blit(rot_z_text, (control_x, control_y + 50))

        # Instructions
        instr_text = FONT_SMALL.render("Drag to rotate, Click points to move", True, GRAY)
        screen.blit(instr_text, (control_x, control_y + 70))
        reset_text = FONT_SMALL.render("Press R to reset rotation", True, GRAY)
        screen.blit(reset_text, (control_x, control_y + 85))

    def handle_click(self, pos, designer_rect):
        center_x = designer_rect.x + designer_rect.width // 2
        center_y = designer_rect.y + designer_rect.height // 2

        transformed = self.get_transformed_points()
        projected = [p.project(400, center_x, center_y) for p in transformed]

        for i, point in enumerate(projected):
            if math.sqrt((point[0] - pos[0])**2 + (point[1] - pos[1])**2) < 15:
                self.selected_point = i
                return True
        return False

    def move_selected_point(self, dx, dy):
        if self.selected_point >= 0:
            # Enhanced 3D movement based on current rotation
            self.points[self.selected_point].x += dx * 0.5
            self.points[self.selected_point].y += dy * 0.5

    def get_aircraft_params(self):
        # Calculate parameters from 3D model
        wing_span = abs(self.points[1].x - self.points[2].x)
        length = max(abs(self.points[0].z - self.points[3].z), 1)
        area = wing_span * length * 0.01

        return {
            'wing_span': wing_span,
            'length': length,
            'area': max(area, 0.01),
            'aspect_ratio': (wing_span**2) / max(area, 0.01)
        }

    def save_design(self, filename):
        data = {
            'points': [(p.x, p.y, p.z) for p in self.points],
            'edges': self.edges,
            'faces': self.faces
        }
        try:
            with open(filename, 'w') as f:
                json.dump(data, f)
            return True
        except:
            return False

    def load_design(self, filename):
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            self.points = [Point3D(x, y, z) for x, y, z in data['points']]
            self.edges = data['edges']
            self.faces = data['faces']
            return True
        except:
            return False

# Preset aircraft designs
PRESETS = {
    'Basic Dart': {
        'points': [(0, 0, 0), (-30, 0, 15), (30, 0, 15), (-15, 0, 40), (15, 0, 40), (0, 8, 45)],
        'edges': [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 3), (2, 4), (3, 4), (3, 5), (4, 5)],
        'faces': [(0, 1, 3), (0, 2, 4), (3, 4, 5)]
    },
    'Wide Glider': {
        'points': [(0, 0, 0), (-60, 0, 20), (60, 0, 20), (-25, 0, 50), (25, 0, 50), (0, 12, 55)],
        'edges': [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 3), (2, 4), (3, 4), (3, 5), (4, 5)],
        'faces': [(0, 1, 3), (0, 2, 4), (3, 4, 5)]
    },
    'Delta Wing': {
        'points': [(0, 0, 0), (-40, 0, 60), (40, 0, 60), (-10, 0, 70), (10, 0, 70), (0, 15, 65)],
        'edges': [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (4, 5)],
        'faces': [(0, 1, 2), (1, 2, 3), (2, 3, 4)]
    },
    'Arrow': {
        'points': [(0, 0, 0), (-25, 0, 10), (25, 0, 10), (-12, 0, 35), (12, 0, 35), (0, 6, 40)],
        'edges': [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 3), (2, 4), (3, 4), (3, 5), (4, 5)],
        'faces': [(0, 1, 3), (0, 2, 4), (3, 4, 5)]
    }
}

# Input box class
class InputBox:
    def __init__(self, x, y, w, h, text='', label='', unit=''):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = GRAY
        self.text = text
        self.txt_surface = FONT.render(text, True, BLACK)
        self.active = False
        self.label = label
        self.unit = unit

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.active = not self.active
            else:
                self.active = False
            self.color = BLUE if self.active else GRAY

        if event.type == pygame.KEYDOWN:
            if self.active:
                if event.key == pygame.K_RETURN:
                    self.active = False
                    self.color = GRAY
                elif event.key == pygame.K_BACKSPACE:
                    self.text = self.text[:-1]
                else:
                    if len(self.text) < 10 and (event.unicode.isdigit() or event.unicode in '.-'):
                        self.text += event.unicode
                self.txt_surface = FONT.render(self.text, True, BLACK)

    def draw(self, screen):
        # Draw label
        label_surface = FONT.render(f"{self.label}:", True, BLACK)
        screen.blit(label_surface, (self.rect.x, self.rect.y - 20))

        # Draw input box
        pygame.draw.rect(screen, WHITE, self.rect)
        pygame.draw.rect(screen, self.color, self.rect, 2)

        # Draw text
        screen.blit(self.txt_surface, (self.rect.x + 5, self.rect.y + 8))

        # Draw unit
        if self.unit:
            unit_surface = FONT_SMALL.render(self.unit, True, GRAY)
            screen.blit(unit_surface, (self.rect.x + self.rect.width + 5, self.rect.y + 10))

    def get_value(self):
        try:
            return float(self.text)
        except:
            return None

# Button class
class Button:
    def __init__(self, x, y, w, h, text, color=GREEN):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.txt_surface = FONT.render(text, True, BLACK)
        self.hover = False

    def draw(self, screen):
        color = tuple(min(255, c + 30) for c in self.color) if self.hover else self.color
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, BLACK, self.rect, 2)
        text_rect = self.txt_surface.get_rect(center=self.rect.center)
        screen.blit(self.txt_surface, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

    def update_hover(self, pos):
        self.hover = self.rect.collidepoint(pos)

# Environmental functions
def air_density(temp_c=20.0, pressure_hpa=1013.25):
    R = 287.05
    temp_k = temp_c + 273.15
    p_pa = pressure_hpa * 100
    return p_pa / (R * temp_k)

# Enhanced simulation
def simulate_flight(aircraft_params, flight_params, air_density_val):
    m = flight_params['mass']
    v0 = flight_params['velocity']
    angle_deg = flight_params['angle']

    A = aircraft_params['area']
    aspect_ratio = aircraft_params['aspect_ratio']

    # Enhanced coefficients based on aircraft geometry
    Cl = 0.3 + (aspect_ratio - 1) * 0.1
    Cd = 0.4 + 0.1 / aspect_ratio

    angle = math.radians(angle_deg)
    g = 9.81
    dt = 0.02

    x, y = 0, 0
    vx = v0 * math.cos(angle)
    vy = v0 * math.sin(angle)

    positions = [(x, y)]
    velocities = [(vx, vy)]
    times = [0]
    t = 0

    max_height = 0
    max_distance = 0

    while y >= 0 and t < 60:
        v = math.sqrt(vx**2 + vy**2)
        if v < 0.1:
            break

        q = 0.5 * air_density_val * v**2
        L = q * A * Cl
        D = q * A * Cd

        ux = vx / v if v > 0 else 0
        uy = vy / v if v > 0 else 0

        # Lift perpendicular to velocity
        lx = -uy
        ly = ux

        ax = (-D * ux + L * lx) / m
        ay = (-D * uy + L * ly) / m - g

        vx += ax * dt
        vy += ay * dt
        x += vx * dt
        y += vy * dt

        positions.append((x, y))
        velocities.append((vx, vy))
        times.append(t)
        t += dt

        max_height = max(max_height, y)
        max_distance = max(max_distance, x)

        if x > 500:
            break

    return positions, velocities, times, max_height, max_distance

# Flight comparison storage
flight_comparisons = []

def add_flight_comparison(name, distance, height, aircraft_params):
    flight_comparisons.append({
        'name': name,
        'distance': distance,
        'height': height,
        'wing_span': aircraft_params['wing_span'],
        'area': aircraft_params['area'],
        'aspect_ratio': aircraft_params['aspect_ratio']
    })

def draw_flight_profile(screen, positions, max_height, max_distance, current_name):
    profile_rect = pygame.Rect(450, 50, 700, 250)
    pygame.draw.rect(screen, WHITE, profile_rect)
    pygame.draw.rect(screen, BLACK, profile_rect, 2)

    # Title
    title = FONT_LARGE.render("Flight Profile", True, DARK_BLUE)
    screen.blit(title, (profile_rect.x + 10, profile_rect.y + 10))

    # Current model name
    model_text = FONT.render(f"Model: {current_name}", True, BLACK)
    screen.blit(model_text, (profile_rect.x + 300, profile_rect.y + 10))

    # Stats
    stats_y = profile_rect.y + 40
    distance_text = FONT.render(f"Max Distance: {max_distance:.1f}m", True, GREEN)
    height_text = FONT.render(f"Max Height: {max_height:.1f}m", True, BLUE)

    screen.blit(distance_text, (profile_rect.x + 10, stats_y))
    screen.blit(height_text, (profile_rect.x + 300, stats_y))

    # Draw trajectory
    if len(positions) > 1:
        trajectory_rect = pygame.Rect(profile_rect.x + 10, profile_rect.y + 70, profile_rect.width - 20, 160)
        pygame.draw.rect(screen, LIGHT_GRAY, trajectory_rect)
        pygame.draw.rect(screen, GRAY, trajectory_rect, 1)

        # Add grid
        for i in range(1, 10):
            x_pos = trajectory_rect.x + i * trajectory_rect.width // 10
            y_pos = trajectory_rect.y + i * trajectory_rect.height // 10
            pygame.draw.line(screen, (200, 200, 200), (x_pos, trajectory_rect.y), (x_pos, trajectory_rect.bottom))
            pygame.draw.line(screen, (200, 200, 200), (trajectory_rect.x, y_pos), (trajectory_rect.right, y_pos))

        if max_distance > 0 and max_height > 0:
            scale_x = trajectory_rect.width / max_distance
            scale_y = trajectory_rect.height / max_height

            prev_point = None
            for x, y in positions[::max(1, len(positions)//100)]:  # Sample points
                screen_x = trajectory_rect.x + x * scale_x
                screen_y = trajectory_rect.bottom - y * scale_y

                if prev_point and trajectory_rect.collidepoint((screen_x, screen_y)):
                    pygame.draw.line(screen, RED, prev_point, (screen_x, screen_y), 3)
                prev_point = (screen_x, screen_y)

def draw_comparison_table(screen):
    table_rect = pygame.Rect(450, 320, 700, 280)
    pygame.draw.rect(screen, WHITE, table_rect)
    pygame.draw.rect(screen, BLACK, table_rect, 2)

    # Title
    title = FONT_LARGE.render("Model Comparison", True, DARK_BLUE)
    screen.blit(title, (table_rect.x + 10, table_rect.y + 10))

    # Headers
    y_offset = 40
    headers = ["Model", "Distance", "Height", "Wing Span", "Area", "A.R."]
    col_widths = [120, 80, 80, 80, 80, 60]
    x_offset = 10

    for i, header in enumerate(headers):
        header_text = FONT.render(header, True, BLACK)
        screen.blit(header_text, (table_rect.x + x_offset, table_rect.y + y_offset))
        x_offset += col_widths[i]

    # Draw separator line
    pygame.draw.line(screen, GRAY,
                    (table_rect.x + 10, table_rect.y + y_offset + 20),
                    (table_rect.x + table_rect.width - 10, table_rect.y + y_offset + 20))

    # Data rows (show last 10 entries)
    y_offset += 30
    for comparison in flight_comparisons[-10:]:
        x_offset = 10
        row_data = [
            comparison['name'][:15],
            f"{comparison['distance']:.1f}m",
            f"{comparison['height']:.1f}m",
            f"{comparison['wing_span']:.1f}",
            f"{comparison['area']:.3f}",
            f"{comparison['aspect_ratio']:.1f}"
        ]

        for i, data in enumerate(row_data):
            text = FONT_SMALL.render(str(data), True, BLACK)
            screen.blit(text, (table_rect.x + x_offset, table_rect.y + y_offset))
            x_offset += col_widths[i]

        y_offset += 22
        if y_offset > 240:
            break

def draw_aerodynamics_visualization(screen, aircraft_params, velocities, air_density_val):
    viz_rect = pygame.Rect(450, 620, 700, 320)
    pygame.draw.rect(screen, WHITE, viz_rect)
    pygame.draw.rect(screen, BLACK, viz_rect, 2)

    # Title
    title = FONT_LARGE.render("Aerodynamics Visualization", True, DARK_BLUE)
    screen.blit(title, (viz_rect.x + 10, viz_rect.y + 10))

    # Current parameters
    y_offset = 40
    area_text = FONT.render(f"Wing Area: {aircraft_params['area']:.3f} m²", True, BLACK)
    aspect_text = FONT.render(f"Aspect Ratio: {aircraft_params['aspect_ratio']:.2f}", True, BLACK)
    density_text = FONT.render(f"Air Density: {air_density_val:.3f} kg/m³", True, BLACK)
    span_text = FONT.render(f"Wing Span: {aircraft_params['wing_span']:.1f}", True, BLACK)

    screen.blit(area_text, (viz_rect.x + 10, viz_rect.y + y_offset))
    screen.blit(aspect_text, (viz_rect.x + 250, viz_rect.y + y_offset))
    screen.blit(density_text, (viz_rect.x + 10, viz_rect.y + y_offset + 20))
    screen.blit(span_text, (viz_rect.x + 250, viz_rect.y + y_offset + 20))

    # Airflow visualization
    if velocities:
        current_vel = velocities[-1] if velocities else (0, 0)
        vel_magnitude = math.sqrt(current_vel[0]**2 + current_vel[1]**2)

        # Draw simplified aircraft profile
        center_x = viz_rect.x + 150
        center_y = viz_rect.y + 150

        # Aircraft body
        aircraft_points = [
            (center_x, center_y),
            (center_x - 30, center_y + 5),
            (center_x - 25, center_y + 15),
            (center_x + 25, center_y + 15),
            (center_x + 30, center_y + 5)
        ]
        pygame.draw.polygon(screen, DARK_GRAY, aircraft_points)

        # Airflow lines with different speeds
        for i in range(8):
            y_pos = center_y + (i - 4) * 25
            line_length = min(vel_magnitude * 15, 120)

            # Color based on velocity
            if vel_magnitude > 10:
                color = RED
            elif vel_magnitude > 6:
                color = ORANGE
            elif vel_magnitude > 3:
                color = YELLOW
            else:
                color = BLUE

            # Flow lines
            start_x = center_x - 200
            end_x = start_x + line_length

            pygame.draw.line(screen, color, (start_x, y_pos), (end_x, y_pos), 3)

            # Arrow heads
            if line_length > 20:
                pygame.draw.polygon(screen, color, [
                    (end_x, y_pos),
                    (end_x - 12, y_pos - 6),
                    (end_x - 12, y_pos + 6)
                ])

        # Velocity and force indicators
        vel_text = FONT.render(f"Velocity: {vel_magnitude:.1f} m/s", True, BLACK)
        screen.blit(vel_text, (viz_rect.x + 350, viz_rect.y + 100))

        # Calculate and display forces
        if vel_magnitude > 0:
            q = 0.5 * air_density_val * vel_magnitude**2
            lift = q * aircraft_params['area'] * 0.3
            drag = q * aircraft_params['area'] * 0.4

            lift_text = FONT.render(f"Lift Force: {lift:.3f} N", True, GREEN)
            drag_text = FONT.render(f"Drag Force: {drag:.3f} N", True, RED)

            screen.blit(lift_text, (viz_rect.x + 350, viz_rect.y + 120))
            screen.blit(drag_text, (viz_rect.x + 350, viz_rect.y + 140))

            # Draw force vectors
            if lift > 0.001:
                # Lift vector (upward)
                lift_scale = min(lift * 1000, 80)
                pygame.draw.line(screen, GREEN,
                               (center_x, center_y),
                               (center_x, center_y - lift_scale), 5)
                pygame.draw.polygon(screen, GREEN, [
                    (center_x, center_y - lift_scale),
                    (center_x - 5, center_y - lift_scale + 10),
                    (center_x + 5, center_y - lift_scale + 10)
                ])

            if drag > 0.001:
                # Drag vector (backward)
                drag_scale = min(drag * 1000, 80)
                pygame.draw.line(screen, RED,
                               (center_x, center_y),
                               (center_x - drag_scale, center_y), 5)
                pygame.draw.polygon(screen, RED, [
                    (center_x - drag_scale, center_y),
                    (center_x - drag_scale + 10, center_y - 5),
                    (center_x - drag_scale + 10, center_y + 5)
                ])

def main():
    # Initialize components
    aircraft = Aircraft3DDesigner()

    # Environmental settings
    air_density_val = air_density()

    # Input controls
    inputs = [
        InputBox(50, 120, 100, 25, '0.015', "Mass", "kg"),
        InputBox(50, 170, 100, 25, '8', "Velocity", "m/s"),
        InputBox(50, 220, 100, 25, '12', "Angle", "°"),
    ]

    # Buttons
    simulate_btn = Button(50, 270, 120, 30, "Simulate", BLUE)
    save_btn = Button(50, 310, 120, 30, "Save Design", GREEN)
    load_btn = Button(50, 350, 120, 30, "Load Design", ORANGE)
    reset_btn = Button(50, 390, 120, 30, "Reset", RED)
    add_comparison_btn = Button(50, 430, 120, 30, "Add to Compare", PURPLE)
    enlarge_btn = Button(50, 470, 120, 30, "Enlarge Designer", CYAN)

    # Preset buttons
    preset_buttons = []
    preset_y = 510
    for i, preset_name in enumerate(PRESETS.keys()):
        btn = Button(50, preset_y + i * 35, 150, 30, preset_name, CYAN)
        preset_buttons.append((btn, preset_name))

    # Environmental controls
    temp_input = InputBox(200, 120, 100, 25, '20', "Temperature", "°C")
    pressure_input = InputBox(200, 170, 100, 25, '1013.25', "Pressure", "hPa")

    # Simulation variables
    positions = []
    velocities = []
    times = []
    max_height = 0
    max_distance = 0
    current_model_name = "Custom Design"

    # Mouse interaction variables
    mouse_drag_start = None
    designer_rect = pygame.Rect(50, 650, 350, 300)
    enlarged_designer = False

    running = True
    while running:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Handle input events
            for input_box in inputs + [temp_input, pressure_input]:
                input_box.handle_event(event)

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    # Check button clicks
                    if simulate_btn.is_clicked(mouse_pos):
                        # Get parameters
                        mass = inputs[0].get_value() or 0.015
                        velocity = inputs[1].get_value() or 8
                        angle = inputs[2].get_value() or 12

                        temp = temp_input.get_value() or 20
                        pressure = pressure_input.get_value() or 1013.25
                        air_density_val = air_density(temp, pressure)

                        flight_params = {
                            'mass': mass,
                            'velocity': velocity,
                            'angle': angle
                        }

                        aircraft_params = aircraft.get_aircraft_params()

                        # Run simulation
                        positions, velocities, times, max_height, max_distance = simulate_flight(
                            aircraft_params, flight_params, air_density_val
                        )

                    elif save_btn.is_clicked(mouse_pos):
                        filename = f"aircraft_design_{len(os.listdir('.'))}.json"
                        if aircraft.save_design(filename):
                            print(f"Design saved as {filename}")

                    elif load_btn.is_clicked(mouse_pos):
                        # Try loading the first available design file
                        for file in os.listdir('.'):
                            if file.startswith('aircraft_design_') and file.endswith('.json'):
                                if aircraft.load_design(file):
                                    print(f"Loaded design from {file}")
                                    current_model_name = file.replace('.json', '')
                                break

                    elif reset_btn.is_clicked(mouse_pos):
                        aircraft.rotation_x = aircraft.rotation_y = aircraft.rotation_z = 0
                        aircraft.selected_point = -1

                    elif add_comparison_btn.is_clicked(mouse_pos):
                        if positions:
                            aircraft_params = aircraft.get_aircraft_params()
                            add_flight_comparison(current_model_name, max_distance, max_height, aircraft_params)

                    elif enlarge_btn.is_clicked(mouse_pos):
                        enlarged_designer = not enlarged_designer
                        if enlarged_designer:
                            designer_rect = pygame.Rect(50, 50, 1000, 800)
                        else:
                            designer_rect = pygame.Rect(50, 650, 350, 300)

                    # Check preset buttons
                    for btn, preset_name in preset_buttons:
                        if btn.is_clicked(mouse_pos):
                            preset = PRESETS[preset_name]
                            aircraft.points = [Point3D(x, y, z) for x, y, z in preset['points']]
                            aircraft.edges = preset['edges']
                            aircraft.faces = preset['faces']
                            current_model_name = preset_name

                    # Check aircraft designer clicks
                    if designer_rect.collidepoint(mouse_pos):
                        if not aircraft.handle_click(mouse_pos, designer_rect):
                            mouse_drag_start = mouse_pos

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    mouse_drag_start = None

            elif event.type == pygame.MOUSEMOTION:
                if mouse_drag_start and designer_rect.collidepoint(mouse_pos):
                    dx = mouse_pos[0] - mouse_drag_start[0]
                    dy = mouse_pos[1] - mouse_drag_start[1]

                    if aircraft.selected_point >= 0:
                        aircraft.move_selected_point(dx * 0.1, dy * 0.1)
                    else:
                        # Rotate aircraft
                        aircraft.rotate(dy * 0.01, dx * 0.01, 0)

                    mouse_drag_start = mouse_pos

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    aircraft.rotation_x = aircraft.rotation_y = aircraft.rotation_z = 0
                elif event.key == pygame.K_x:
                    aircraft.rotate(0.1, 0, 0)
                elif event.key == pygame.K_y:
                    aircraft.rotate(0, 0.1, 0)
                elif event.key == pygame.K_z:
                    aircraft.rotate(0, 0, 0.1)

        # Update button hover states
        simulate_btn.update_hover(mouse_pos)
        save_btn.update_hover(mouse_pos)
        load_btn.update_hover(mouse_pos)
        reset_btn.update_hover(mouse_pos)
        add_comparison_btn.update_hover(mouse_pos)
        enlarge_btn.update_hover(mouse_pos)

        for btn, _ in preset_buttons:
            btn.update_hover(mouse_pos)

        # Clear screen
        screen.fill(WHITE)

        # Draw title
        title_text = FONT_LARGE.render("3D Paper Airplane Aerodynamics Simulator", True, DARK_BLUE)
        screen.blit(title_text, (50, 20))

        # Draw controls section
        controls_title = FONT_LARGE.render("Flight Parameters", True, BLACK)
        screen.blit(controls_title, (50, 80))

        for input_box in inputs:
            input_box.draw(screen)

        # Environmental controls
        env_title = FONT_LARGE.render("Environment", True, BLACK)
        screen.blit(env_title, (200, 80))

        temp_input.draw(screen)
        pressure_input.draw(screen)

        # Current air density display
        temp = temp_input.get_value() or 20
        pressure = pressure_input.get_value() or 1013.25
        current_air_density = air_density(temp, pressure)
        density_text = FONT.render(f"Air Density: {current_air_density:.3f} kg/m³", True, GRAY)
        screen.blit(density_text, (200, 220))

        # Draw buttons
        simulate_btn.draw(screen)
        save_btn.draw(screen)
        load_btn.draw(screen)
        reset_btn.draw(screen)
        add_comparison_btn.draw(screen)
        enlarge_btn.draw(screen)

        # Draw preset buttons
        presets_title = FONT.render("Aircraft Presets:", True, BLACK)
        screen.blit(presets_title, (50, 450))

        for btn, _ in preset_buttons:
            btn.draw(screen)

        # Draw aircraft designer
        pygame.draw.rect(screen, LIGHT_GRAY, designer_rect)
        pygame.draw.rect(screen, BLACK, designer_rect, 2)

        designer_title = FONT.render("3D Aircraft Designer", True, BLACK)
        screen.blit(designer_title, (designer_rect.x, designer_rect.y - 25))

        aircraft.draw(screen, designer_rect)

        # Draw current aircraft parameters
        params = aircraft.get_aircraft_params()
        param_y = designer_rect.y + designer_rect.height + 10
        param_texts = [
            f"Wing Span: {params['wing_span']:.1f}",
            f"Length: {params['length']:.1f}",
            f"Wing Area: {params['area']:.3f} m²",
            f"Aspect Ratio: {params['aspect_ratio']:.2f}"
        ]

        for i, text in enumerate(param_texts):
            param_surface = FONT_SMALL.render(text, True, BLACK)
            screen.blit(param_surface, (designer_rect.x + (i % 2) * 180, param_y + (i // 2) * 15))

        # Draw simulation results
        if positions:
            draw_flight_profile(screen, positions, max_height, max_distance, current_model_name)
            draw_aerodynamics_visualization(screen, params, velocities, current_air_density)

        # Draw comparison table
        draw_comparison_table(screen)

        # Instructions
        instructions = [
            "Instructions:",
            "• Click and drag in 3D designer to rotate aircraft",
            "• Click points to select and move them",
            "• Press R to reset rotation, X/Y/Z keys for axis rotation",
            "• Adjust parameters and click Simulate to test flight",
            "• Use presets for quick aircraft designs",
            "• Add successful flights to comparison table"
        ]

        instr_y = HEIGHT - 150
        for i, instruction in enumerate(instructions):
            color = DARK_BLUE if i == 0 else GRAY
            font = FONT if i == 0 else FONT_SMALL
            instr_text = font.render(instruction, True, color)
            screen.blit(instr_text, (50, instr_y + i * 18))

        pygame.display.flip()
        CLOCK.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()