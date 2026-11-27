#pragma once

#include <cstdint>
#include <vector>

namespace aerosim {

struct AircraftParameters {
    double mass_kg{0.016};
    double area_m2{0.009};
    double span_m{0.14};
    double aspect_ratio{2.2};
    double lift_coefficient{1.0};
    double drag_coefficient{0.045};
    double launch_speed_mps{8.0};
    double launch_angle_degrees{12.0};
};

struct Environment {
    double temperature_c{20.0};
    double pressure_hpa{1013.25};
    double wind_speed_mps{5.0};
};

struct FlightPoint {
    double time_s{};
    double distance_m{};
    double altitude_m{};
    double lateral_m{};
    double velocity_x_mps{};
    double velocity_y_mps{};
    double velocity_z_mps{};
    double total_velocity_mps{};
    double angle_of_attack_degrees{};
    double lift_n{};
    double drag_n{};
};

struct FlightResult {
    double distance_m{};
    double flight_time_s{};
    double max_height_m{};
    double final_velocity_mps{};
    std::vector<FlightPoint> profile;
};

// Runs one flight using the same force model as the original Pygame app.
// Supplying a seed makes launch variation repeatable for comparisons.
FlightResult simulate_flight(
    const AircraftParameters& aircraft,
    const Environment& environment,
    double wind_resistance = 1.0,
    std::uint64_t random_seed = 0);

double air_density_kg_m3(double temperature_c, double pressure_hpa);

}  // namespace aerosim
