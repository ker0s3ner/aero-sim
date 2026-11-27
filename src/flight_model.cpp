#include "aerosim/flight_model.hpp"

#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>

namespace aerosim {
namespace {
constexpr double kGravity = 9.81;
constexpr double kTimeStep = 0.005;
constexpr double kPi = 3.14159265358979323846;
constexpr double kRadiansToDegrees = 180.0 / kPi;

void validate(const AircraftParameters& aircraft, const Environment& environment,
              double wind_resistance) {
    if (aircraft.mass_kg <= 0.0 || aircraft.area_m2 <= 0.0 ||
        aircraft.launch_speed_mps < 0.0 || aircraft.drag_coefficient < 0.0 ||
        !std::isfinite(aircraft.mass_kg) || !std::isfinite(aircraft.area_m2) ||
        !std::isfinite(aircraft.launch_speed_mps) ||
        !std::isfinite(aircraft.launch_angle_degrees) ||
        !std::isfinite(aircraft.lift_coefficient) ||
        !std::isfinite(aircraft.drag_coefficient) ||
        environment.temperature_c <= -273.15 || environment.pressure_hpa <= 0.0 ||
        !std::isfinite(environment.temperature_c) ||
        !std::isfinite(environment.pressure_hpa) ||
        !std::isfinite(environment.wind_speed_mps) ||
        !std::isfinite(wind_resistance) || wind_resistance <= 0.0) {
        throw std::invalid_argument("Flight inputs are outside the supported range");
    }
}
}  // namespace

double air_density_kg_m3(double temperature_c, double pressure_hpa) {
    if (temperature_c <= -273.15 || pressure_hpa <= 0.0 ||
        !std::isfinite(temperature_c) || !std::isfinite(pressure_hpa)) {
        throw std::invalid_argument("Temperature and pressure must be physically valid");
    }
    return (pressure_hpa * 100.0) / (287.05 * (temperature_c + 273.15));
}

FlightResult simulate_flight(const AircraftParameters& aircraft,
                             const Environment& environment,
                             double wind_resistance,
                             std::uint64_t random_seed) {
    validate(aircraft, environment, wind_resistance);
    std::mt19937_64 random(random_seed);
    std::uniform_real_distribution<double> angle_variation(-2.0, 2.0);
    std::uniform_real_distribution<double> speed_variation(0.9, 1.1);
    std::uniform_real_distribution<double> lateral_variation(-0.5, 0.5);

    const double density = air_density_kg_m3(environment.temperature_c,
                                               environment.pressure_hpa);
    const double launch_angle = (aircraft.launch_angle_degrees + angle_variation(random)) * kPi / 180.0;
    const double initial_speed = aircraft.launch_speed_mps * speed_variation(random);
    double vx = initial_speed * std::cos(launch_angle);
    double vy = initial_speed * std::sin(launch_angle);
    double vz = lateral_variation(random);
    double x = 0.0;
    double y = 2.0;
    double z = 0.0;
    double time = 0.0;
    double max_height = y;
    FlightResult result;

    while (y >= 0.0 && time < 60.0 && x < 2000.0) {
        const double speed = std::sqrt(vx * vx + vy * vy + vz * vz);
        if (speed < 0.1) break;

        const double wind_factor = 1.0 + 0.1 * std::sin(time * 0.5) * environment.wind_speed_mps / 10.0;
        const double effective_vx = vx + environment.wind_speed_mps * wind_factor;
        const double velocity_angle = std::atan2(vy, effective_vx);
        const double angle_of_attack = launch_angle - velocity_angle;
        const double lift_coefficient = aircraft.lift_coefficient * (1.0 + 0.1 * std::sin(angle_of_attack));
        const double drag_coefficient = aircraft.drag_coefficient * (1.0 + 0.5 * std::abs(angle_of_attack));
        const double dynamic_pressure = 0.5 * density * speed * speed;
        const double lift = dynamic_pressure * aircraft.area_m2 * lift_coefficient;
        const double drag = dynamic_pressure * aircraft.area_m2 * drag_coefficient;

        const double lift_x = -lift * vy / speed;
        const double lift_y = lift * effective_vx / speed;
        const double drag_x = -drag * effective_vx / speed;
        const double drag_z = -drag * vz / speed;
        const double ax = (lift_x + drag_x) / aircraft.mass_kg;
        const double ay = (lift_y - aircraft.mass_kg * kGravity) / aircraft.mass_kg;
        const double az = drag_z / aircraft.mass_kg;

        vx = (vx + ax * kTimeStep) * 0.998 * wind_resistance;
        vy = (vy + ay * kTimeStep) * 0.998 * wind_resistance;
        vz = (vz + az * kTimeStep) * 0.998 * wind_resistance;
        x += vx * kTimeStep;
        y += vy * kTimeStep;
        z += vz * kTimeStep;

        if (result.profile.empty() || time - result.profile.back().time_s >= 0.1) {
            max_height = std::max(max_height, y);
            result.profile.push_back({time, x, y, z, vx, vy, vz, speed,
                                      angle_of_attack * kRadiansToDegrees, lift, drag});
        }
        time += kTimeStep;
    }

    result.distance_m = result.profile.empty() ? 0.0 : x;
    result.flight_time_s = time;
    result.max_height_m = max_height;
    result.final_velocity_mps = result.profile.empty()
        ? 0.0 : std::sqrt(vx * vx + vy * vy + vz * vz);
    return result;
}
}  // namespace aerosim
